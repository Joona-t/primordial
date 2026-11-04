# SPDX-License-Identifier: Apache-2.0
"""Bounded local CLI providers. No API client or paid API fallback."""
from dataclasses import dataclass
import hashlib
import json
import os
import math
from pathlib import Path
import selectors
import shutil
import signal
import subprocess
import tempfile
import time
from .frontend import Diagnostic
from .concurrency import Cancellation
from .general.checker import resolve_existing

ENV_ALLOWLIST = frozenset({"HOME", "USER", "LOGNAME", "PATH", "SHELL", "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR", "SYSTEMROOT"})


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
                        selector.unregister(stream); stream.close(); continue
                    try:
                        offset += os.write(stream.fileno(), payload[offset:offset + 16384])
                    except BrokenPipeError:
                        selector.unregister(stream); stream.close()
                else:
                    chunk = os.read(stream.fileno(), 16384)
                    if not chunk:
                        selector.unregister(stream); stream.close(); continue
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


class LocalCLIProvider:
    """Host-configured JSON CLI adapter, useful for bounded local fixtures.

    Host argv is trusted; only the `claude` constructor establishes the documented
    no-tools subscription configuration. Arbitrary executable sandboxing is not
    claimed. Absence of provider receipt lookup leaves uncertain calls uncertain.
    """
    supports_idempotency = False
    supports_reconciliation = False

    def __init__(self, argv, *, identity, timeout=30, max_output=65536):
        if not isinstance(identity, str) or not identity:
            raise Diagnostic("E_PROVIDER_CONFIG", "Stable adapter identity required")
        self.argv = tuple(argv)
        self.identity, self.timeout, self.max_output = identity, timeout, max_output

    @classmethod
    def claude(cls, executable=None, *, timeout=30, max_output=65536):
        executable = executable or shutil.which("claude")
        if executable is None:
            raise Diagnostic("E_PROVIDER_CONFIG", "Claude CLI is not installed")
        path = str(resolve_existing(executable))  # a symlink loop is OSError(ELOOP) on every supported Python
        argv = (path, "--safe-mode", "--restricted", "--tools", "", "--strict-mcp-config",
                "--mcp-config", '{"mcpServers":{}}', "--no-session-persistence", "--output-format", "json", "-p")
        # Bind actual executable bytes and fixed controls; no authentication query.
        h = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        return cls(argv, identity="claude-subscription-cli-v1:" + h, timeout=timeout, max_output=max_output)

    def config(self):
        """What a detached worker needs to rebuild this adapter (no secrets: argv, identity, bounds)."""
        return {"argv": list(self.argv), "identity": self.identity, "timeout": self.timeout, "max_output": self.max_output}

    def derive(self, text, *, cancellation=None, budget=None, schema=None, env=None):
        if not isinstance(text, str):
            raise Diagnostic("E_PROVIDER_INPUT", "Provider prompt must be Text")
        # A typed model call passes its JSON schema (B1, provider-side half, 2026-11-04): the CLI's
        # `--json-schema` constrains the answer and `result` carries the JSON text; the runtime still
        # validates it. The argument is per call and never part of the pinned identity.
        argv = self.argv if schema is None else self.argv[:-1] + ("--json-schema", json.dumps(schema, sort_keys=True), "-p")
        with tempfile.TemporaryDirectory(prefix="primordial-provider-") as cwd:
            raw = run_bounded(argv, text.encode("utf-8"), cwd=cwd, timeout=self.timeout,
                              max_output=self.max_output, cancellation=cancellation, budget=budget, env=env)
        try:
            body = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeError) as exc:
            raise Diagnostic("E_PROVIDER_RESULT", "Provider returned malformed or truncated JSON") from exc
        if not isinstance(body, dict) or not isinstance(body.get("result"), str) or body.get("is_error", False) is not False:
            raise Diagnostic("E_PROVIDER_RESULT", "Provider did not return successful text")
        if body.get("subtype", "success") != "success":
            raise Diagnostic("E_PROVIDER_RESULT", "Provider did not finish successfully")
        # Metadata is observation, not verified truth or an idempotency promise.
        receipt = {key: body[key] for key in ("session_id", "usage", "modelUsage", "subtype") if key in body}
        return ProviderResult(body["result"], receipt)

    def reconcile(self, intent):
        raise Diagnostic("E_RECONCILE_UNSUPPORTED", "Provider has no authoritative receipt lookup; intent remains uncertain")
