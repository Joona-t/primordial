# SPDX-License-Identifier: Apache-2.0
"""Bounded local CLI and local OpenAI-compatible HTTP providers. No paid-API SDK or ambient key."""
from dataclasses import dataclass
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import selectors
import shutil
import signal
import socket
import subprocess
import tempfile
import time
from urllib.parse import urlsplit

from .concurrency import Cancellation
from .frontend import Diagnostic
from .general.checker import resolve_existing
from .runtime import canonical

ENV_ALLOWLIST = frozenset({"HOME", "USER", "LOGNAME", "PATH", "SHELL", "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR", "SYSTEMROOT"})
DEFAULT_OPENAI_HTTP_URL = "http://127.0.0.1:11434/v1/chat/completions"
DEFAULT_OPENAI_HTTP_MODEL = "local"


def subscription_environment():
    # Copy only named benign process configuration; never read or log key values.
    return {key: os.environ[key] for key in ENV_ALLOWLIST if key in os.environ}


@dataclass(frozen=True)
class ProviderResult:
    text: str
    receipt: object = None


class OfflineProvider:
    identity = "extractive-stub-v1"
    supports_idempotency = False
    supports_reconciliation = False

    def derive(self, text, *, cancellation=None, budget=None, schema=None):
        if budget:
            budget.check(cancellation)
        return ProviderResult(text[:240])


def run_bounded(argv, payload, *, cwd, timeout=30, max_output=65536,
                cancellation=None, budget=None, env=None):
    """Run trusted host argv, not a source-provided shell expression.

    stdout+stderr share a hard byte limit. All pipes are nonblocking and serviced
    concurrently; stdin cannot deadlock on a child that refuses to read. Every exit
    kills remaining members of the process group, including detached pipe holders.
    """
    if not argv or any(not isinstance(arg, str) for arg in argv):
        raise Diagnostic("E_PROVIDER_CONFIG", "Provider argv must contain strings")
    if not isinstance(payload, bytes) or len(payload) > 1024 * 1024:
        raise Diagnostic("E_LIMIT", "Provider input exceeds 1 MiB")
    if not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0 or type(max_output) is not int or max_output < 1:
        raise Diagnostic("E_PROVIDER_CONFIG", "Positive process bounds required")
    token = cancellation or Cancellation()
    start = time.monotonic()
    proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            cwd=cwd, env=subscription_environment() if env is None else env,
                            start_new_session=True, close_fds=True)
    selector = selectors.DefaultSelector()
    out, err = bytearray(), bytearray()
    offset = 0
    try:
        for stream, kind, events in ((proc.stdout, "out", selectors.EVENT_READ),
                (proc.stderr, "err", selectors.EVENT_READ), (proc.stdin, "in", selectors.EVENT_WRITE)):
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, events, kind)
        while selector.get_map():
            if token.is_set():
                raise Diagnostic("E_CANCELLED", "Provider subprocess cancelled")
            if budget:
                budget.check(token)
            if time.monotonic() - start >= timeout:
                raise Diagnostic("E_PROVIDER_TIMEOUT", "Provider subprocess timed out")
            for key, _ in selector.select(0.02):
                stream, kind = key.fileobj, key.data
                if kind == "in":
                    if offset == len(payload):
                        selector.unregister(stream)
                        stream.close()
                        continue
                    try:
                        offset += os.write(stream.fileno(), payload[offset:offset + 16384])
                    except BrokenPipeError:
                        selector.unregister(stream)
                        stream.close()
                else:
                    chunk = os.read(stream.fileno(), 16384)
                    if not chunk:
                        selector.unregister(stream)
                        stream.close()
                        continue
                    (out if kind == "out" else err).extend(chunk)
                    if len(out) + len(err) > max_output:
                        raise Diagnostic("E_PROVIDER_OUTPUT", "Provider output limit exceeded")
        remaining = timeout - (time.monotonic() - start)
        if remaining <= 0:
            raise Diagnostic("E_PROVIDER_TIMEOUT", "Provider subprocess timed out")
        # Poll so cancellation remains effective after pipe EOF.
        while proc.poll() is None:
            if token.is_set():
                raise Diagnostic("E_CANCELLED", "Provider subprocess cancelled")
            if budget:
                budget.check(token)
            if time.monotonic() - start >= timeout:
                raise Diagnostic("E_PROVIDER_TIMEOUT", "Provider subprocess timed out")
            time.sleep(0.01)
        if proc.returncode != 0:
            # Do not leak provider stderr (which can include environment details).
            raise Diagnostic("E_PROVIDER_EXIT", f"Provider exited with code {proc.returncode}")
        return bytes(out)
    finally:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()
        selector.close()
        for stream in (proc.stdin, proc.stdout, proc.stderr):
            if stream and not stream.closed:
                stream.close()


def _parse_envelope_dict(body):
    if not isinstance(body, dict):
        raise Diagnostic("E_PROVIDER_RESULT", "Provider did not return successful text")
    if body.get("is_error", False) is not False:
        raise Diagnostic("E_PROVIDER_RESULT", "Provider did not return successful text")
    if body.get("error") not in (None, False):
        raise Diagnostic("E_PROVIDER_RESULT", "Provider did not return successful text")
    if body.get("subtype", "success") != "success":
        raise Diagnostic("E_PROVIDER_RESULT", "Provider did not finish successfully")
    result = body.get("result")
    structured = body.get("structured_output")
    if structured is not None and (not isinstance(result, str) or result == ""):
        text = structured if isinstance(structured, str) else canonical(structured)
    elif isinstance(result, str):
        text = result
    elif isinstance(body.get("response"), str):
        text = body["response"]
    else:
        raise Diagnostic("E_PROVIDER_RESULT", "Provider did not return successful text")
    receipt_keys = ("session_id", "thread_id", "usage", "modelUsage", "stats", "model", "subtype")
    receipt = {key: body[key] for key in receipt_keys if key in body}
    return ProviderResult(text, receipt)


def _parse_codex_output(raw):
    try:
        decoded = raw.decode("utf-8")
    except UnicodeError as exc:
        raise Diagnostic("E_PROVIDER_RESULT", "Provider returned malformed or truncated JSON") from exc
    stripped = decoded.strip()
    if not stripped:
        raise Diagnostic("E_PROVIDER_RESULT", "Provider returned malformed or truncated JSON")
    if "\n" not in stripped:
        try:
            single = json.loads(stripped)
        except ValueError as exc:
            raise Diagnostic("E_PROVIDER_RESULT", "Provider returned malformed or truncated JSON") from exc
        if isinstance(single, dict) and any(k in single for k in ("result", "response", "structured_output")):
            return _parse_envelope_dict(single)
    last_text = None
    receipt = {}
    for line in stripped.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except ValueError as exc:
            raise Diagnostic("E_PROVIDER_RESULT", "Provider returned malformed or truncated JSON") from exc
        if not isinstance(event, dict):
            raise Diagnostic("E_PROVIDER_RESULT", "Provider did not return successful text")
        ev_type = event.get("type")
        if ev_type in ("error", "turn.failed") or event.get("is_error", False) is not False:
            raise Diagnostic("E_PROVIDER_RESULT", "Provider did not finish successfully")
        if ev_type == "thread.started" and isinstance(event.get("thread_id"), str):
            receipt["session_id"] = event["thread_id"]
        elif ev_type == "turn.completed" and isinstance(event.get("usage"), dict):
            receipt["usage"] = event["usage"]
        elif ev_type == "item.completed" and isinstance(event.get("item"), dict):
            item = event["item"]
            if item.get("type") in ("agent_message", "message") and isinstance(item.get("text"), str):
                last_text = item["text"]
    if last_text is None:
        raise Diagnostic("E_PROVIDER_RESULT", "Provider did not return successful text")
    return ProviderResult(last_text, receipt)


def _validate_model_tag(model):
    if model is None:
        return None
    if not isinstance(model, str) or not model.strip() or any(c.isspace() or c == ":" for c in model):
        raise Diagnostic("E_PROVIDER_CONFIG", "Invalid provider model identifier")
    return model


class LocalCLIProvider:
    """Host-configured local JSON CLI adapter (`generic_cli`, `codex`, `gemini`).

    Host argv is trusted; arbitrary executable sandboxing is not claimed.
    Absence of provider receipt lookup leaves uncertain calls uncertain.
    """
    supports_idempotency = False
    supports_reconciliation = False

    def __init__(self, argv, *, identity, timeout=30, max_output=65536,
                 schema_mode="flag", output_mode="envelope"):
        if not isinstance(identity, str) or not identity:
            raise Diagnostic("E_PROVIDER_CONFIG", "Stable adapter identity required")
        self.argv = tuple(argv)
        self.identity = identity
        self.timeout = timeout
        self.max_output = max_output
        self.schema_mode = schema_mode
        self.output_mode = output_mode

    @classmethod
    def generic_cli(cls, executable=None, *, timeout=30, max_output=65536):
        executable = executable or shutil.which("primordial-provider")
        if executable is None:
            raise Diagnostic("E_PROVIDER_CONFIG", "Generic CLI executable is required")
        path = str(resolve_existing(executable))
        argv = (path, "--output-format", "json", "-p")
        h = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        return cls(argv, identity="generic-cli-v1:" + h, timeout=timeout, max_output=max_output,
                   schema_mode="flag", output_mode="envelope")

    @classmethod
    def codex(cls, executable=None, *, model=None, timeout=30, max_output=65536):
        model = _validate_model_tag(model)
        executable = executable or shutil.which("codex")
        if executable is None:
            raise Diagnostic("E_PROVIDER_CONFIG", "Codex CLI is not installed")
        path = str(resolve_existing(executable))
        argv = [path, "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--ephemeral", "--json"]
        if model:
            argv.extend(("-m", model))
        argv.append("-")
        h = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        suffix = f":{model}" if model else ""
        return cls(argv, identity=f"codex-cli-v1:{h}{suffix}", timeout=timeout, max_output=max_output,
                   schema_mode="codex_file", output_mode="codex")

    @classmethod
    def gemini(cls, executable=None, *, model=None, timeout=30, max_output=65536):
        model = _validate_model_tag(model)
        executable = executable or shutil.which("gemini")
        if executable is None:
            raise Diagnostic("E_PROVIDER_CONFIG", "Gemini CLI is not installed")
        path = str(resolve_existing(executable))
        argv = [path]
        if model:
            argv.extend(("-m", model))
        argv.extend(("--output-format", "json", "-p", ""))
        h = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        suffix = f":{model}" if model else ""
        return cls(argv, identity=f"gemini-cli-v1:{h}{suffix}", timeout=timeout, max_output=max_output,
                   schema_mode="prompt", output_mode="envelope")

    def config(self):
        """What a detached worker needs to rebuild this adapter (no secrets: argv, identity, bounds)."""
        return {
            "kind": "cli",
            "argv": list(self.argv),
            "identity": self.identity,
            "timeout": self.timeout,
            "max_output": self.max_output,
            "schema_mode": self.schema_mode,
            "output_mode": self.output_mode,
        }

    def derive(self, text, *, cancellation=None, budget=None, schema=None, env=None):
        if not isinstance(text, str):
            raise Diagnostic("E_PROVIDER_INPUT", "Provider prompt must be Text")
        with tempfile.TemporaryDirectory(prefix="primordial-provider-") as cwd:
            argv = self.argv
            prompt_text = text
            if schema is not None:
                schema_json = json.dumps(schema, sort_keys=True, separators=(",", ":"))
                if self.schema_mode == "codex_file":
                    schema_path = str(Path(cwd) / "schema.json")
                    Path(schema_path).write_text(schema_json, encoding="utf-8")
                    argv = self.argv[:-1] + ("--output-schema", schema_path, self.argv[-1])
                elif self.schema_mode == "prompt":
                    prompt_text = text + "\n\nRespond ONLY with valid JSON conforming to this JSON Schema:\n" + schema_json
                else:
                    argv = self.argv[:-1] + ("--json-schema", schema_json, self.argv[-1])
            raw = run_bounded(argv, prompt_text.encode("utf-8"), cwd=cwd, timeout=self.timeout,
                              max_output=self.max_output, cancellation=cancellation, budget=budget, env=env)
        if self.output_mode == "codex":
            return _parse_codex_output(raw)
        try:
            body = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeError) as exc:
            raise Diagnostic("E_PROVIDER_RESULT", "Provider returned malformed or truncated JSON") from exc
        return _parse_envelope_dict(body)

    def reconcile(self, intent):
        raise Diagnostic("E_RECONCILE_UNSUPPORTED", "Provider has no authoritative receipt lookup; intent remains uncertain")


def validate_openai_url(url):
    if not isinstance(url, str) or not url or len(url) > 2048 or any(ord(c) <= 0x20 or ord(c) == 0x7F for c in url):
        raise Diagnostic("E_PROVIDER_CONFIG", "Invalid provider URL")
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password or parts.fragment:
        raise Diagnostic("E_PROVIDER_CONFIG", "Invalid provider URL")
    try:
        port = parts.port
    except ValueError as exc:
        raise Diagnostic("E_PROVIDER_CONFIG", "Invalid provider URL") from exc
    if port is not None and not (1 <= port <= 65535):
        raise Diagnostic("E_PROVIDER_CONFIG", "Invalid provider URL")
    return parts


class OpenAIHTTPProvider:
    """Local OpenAI-compatible HTTP chat-completions adapter (vLLM, Ollama, Forge, llama.cpp).

    Zero API key required or read from environment. Enforces strict input, output, and deadline bounds.
    """
    supports_idempotency = False
    supports_reconciliation = False

    def __init__(self, url=DEFAULT_OPENAI_HTTP_URL, *, model=DEFAULT_OPENAI_HTTP_MODEL,
                 timeout=30, max_output=65536):
        validate_openai_url(url)
        if not isinstance(model, str) or not model.strip() or any(c.isspace() for c in model):
            raise Diagnostic("E_PROVIDER_CONFIG", "Invalid provider model identifier")
        self.url = url
        self.model = model
        self.timeout = timeout
        self.max_output = max_output
        self.identity = f"openai-http-v1:{self.url}:{self.model}"

    def config(self):
        return {
            "kind": "openai_http",
            "url": self.url,
            "model": self.model,
            "timeout": self.timeout,
            "max_output": self.max_output,
        }

    def derive(self, text, *, cancellation=None, budget=None, schema=None, env=None):
        if not isinstance(text, str):
            raise Diagnostic("E_PROVIDER_INPUT", "Provider prompt must be Text")
        encoded_prompt = text.encode("utf-8")
        if len(encoded_prompt) > 1024 * 1024:
            raise Diagnostic("E_LIMIT", "Provider input exceeds 1 MiB")
        if not isinstance(self.timeout, (int, float)) or not math.isfinite(self.timeout) or self.timeout <= 0 or type(self.max_output) is not int or self.max_output < 1:
            raise Diagnostic("E_PROVIDER_CONFIG", "Positive process bounds required")
        token = cancellation or Cancellation()
        if token.is_set():
            raise Diagnostic("E_CANCELLED", "Provider request cancelled")
        if budget:
            budget.check(token)
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": text}],
            "temperature": 0,
            "stream": False,
        }
        if schema is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "primordial_typed",
                    "strict": True,
                    "schema": schema,
                },
            }
        body_bytes = canonical(payload).encode("utf-8")
        parts = validate_openai_url(self.url)
        target_path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
        default_port = 443 if parts.scheme == "https" else 80
        conn_cls = http.client.HTTPSConnection if parts.scheme == "https" else http.client.HTTPConnection
        conn = conn_cls(parts.hostname, parts.port or default_port, timeout=float(self.timeout))
        start = time.monotonic()
        try:
            conn.request(
                "POST",
                target_path,
                body=body_bytes,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "Connection": "close",
                },
            )
            resp = conn.getresponse()
            raw = bytearray()
            while True:
                if token.is_set():
                    raise Diagnostic("E_CANCELLED", "Provider request cancelled")
                if budget:
                    budget.check(token)
                if time.monotonic() - start >= self.timeout:
                    raise Diagnostic("E_PROVIDER_TIMEOUT", "Provider HTTP request timed out")
                chunk = resp.read(16384)
                if not chunk:
                    break
                raw.extend(chunk)
                if len(raw) > self.max_output:
                    raise Diagnostic("E_PROVIDER_OUTPUT", "Provider output limit exceeded")
            if resp.status < 200 or resp.status >= 300:
                raise Diagnostic("E_PROVIDER_EXIT", f"Provider HTTP status {resp.status}")
        except Diagnostic:
            raise
        except (TimeoutError, socket.timeout) as exc:
            raise Diagnostic("E_PROVIDER_TIMEOUT", "Provider HTTP request timed out") from exc
        except (OSError, http.client.HTTPException) as exc:
            if time.monotonic() - start >= self.timeout:
                raise Diagnostic("E_PROVIDER_TIMEOUT", "Provider HTTP request timed out") from exc
            raise Diagnostic("E_PROVIDER_EXIT", "Provider HTTP connection failed") from exc
        finally:
            conn.close()
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeError) as exc:
            raise Diagnostic("E_PROVIDER_RESULT", "Provider returned malformed or truncated JSON") from exc
        if not isinstance(parsed, dict) or parsed.get("error") not in (None, False):
            raise Diagnostic("E_PROVIDER_RESULT", "Provider did not return successful text")
        choices = parsed.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            raise Diagnostic("E_PROVIDER_RESULT", "Provider did not return successful text")
        msg = choices[0].get("message")
        if not isinstance(msg, dict):
            raise Diagnostic("E_PROVIDER_RESULT", "Provider did not return successful text")
        content = msg.get("content")
        if isinstance(content, str):
            out_text = content
        elif msg.get("parsed") is not None:
            p = msg["parsed"]
            out_text = p if isinstance(p, str) else canonical(p)
        else:
            raise Diagnostic("E_PROVIDER_RESULT", "Provider did not return successful text")
        receipt = {k: parsed[k] for k in ("id", "model", "usage") if k in parsed}
        return ProviderResult(out_text, receipt)

    def reconcile(self, intent):
        raise Diagnostic("E_RECONCILE_UNSUPPORTED", "Provider has no authoritative receipt lookup; intent remains uncertain")


def provider_from_options(options):
    if not isinstance(options, dict):
        raise Diagnostic("E_PROVIDER_CONFIG", "Invalid provider options")
    kind = options.get("kind", "stub")
    timeout = options.get("timeout", 60.0)
    max_output = options.get("max_output", 1048576)
    executable = options.get("executable")
    model = options.get("model")
    url = options.get("url")
    if kind == "stub":
        if executable is not None or url is not None or model is not None:
            raise Diagnostic("E_PROVIDER_CONFIG", "Stub provider accepts no executable, URL, or model options")
        return OfflineProvider()
    try:
        if kind == "generic_cli":
            if url is not None or model is not None:
                raise Diagnostic("E_PROVIDER_CONFIG", "generic_cli does not accept --provider-url or --provider-model")
            return LocalCLIProvider.generic_cli(executable=executable, timeout=timeout, max_output=max_output)
        if kind == "codex":
            if url is not None:
                raise Diagnostic("E_PROVIDER_CONFIG", "codex provider does not accept --provider-url")
            return LocalCLIProvider.codex(executable=executable, model=model, timeout=timeout, max_output=max_output)
        if kind == "gemini":
            if url is not None:
                raise Diagnostic("E_PROVIDER_CONFIG", "gemini provider does not accept --provider-url")
            return LocalCLIProvider.gemini(executable=executable, model=model, timeout=timeout, max_output=max_output)
        if kind == "openai_http":
            if executable is not None:
                raise Diagnostic("E_PROVIDER_CONFIG", "openai_http provider does not accept --provider-executable")
            return OpenAIHTTPProvider(
                url=url if url is not None else DEFAULT_OPENAI_HTTP_URL,
                model=model if model is not None else DEFAULT_OPENAI_HTTP_MODEL,
                timeout=timeout,
                max_output=max_output,
            )
    except OSError as exc:
        raise Diagnostic("E_PROVIDER_CONFIG", "Executable cannot be resolved") from exc
    raise Diagnostic("E_PROVIDER_CONFIG", "Unknown provider")


def provider_from_config(config):
    if not isinstance(config, dict):
        raise Diagnostic("E_PROVIDER_CONFIG", "Invalid detached provider config")
    kind = config.get("kind")
    if kind == "openai_http":
        return OpenAIHTTPProvider(
            url=config["url"],
            model=config["model"],
            timeout=config["timeout"],
            max_output=config["max_output"],
        )
    if kind in ("cli", None) and "argv" in config:
        return LocalCLIProvider(
            tuple(config["argv"]),
            identity=config["identity"],
            timeout=config["timeout"],
            max_output=config["max_output"],
            schema_mode=config.get("schema_mode", "flag"),
            output_mode=config.get("output_mode", "envelope"),
        )
    return provider_from_options(config)
