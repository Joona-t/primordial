# SPDX-License-Identifier: AGPL-3.0-or-later
"""Dual-engine multi-provider adapter suite (`generic_cli`, `codex`, `gemini`, `openai_http`)
and deterministic L1-L3 guard ensuring no built-in `claude` CLI provider exists in Python or Rust."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))

from primordial.capabilities import Capabilities  # noqa: E402
from primordial.frontend import Diagnostic  # noqa: E402
from primordial.general import load  # noqa: E402
from primordial.general_runtime import execute_general, runtime_intrinsics  # noqa: E402
from primordial.lockfile import lock_from_program, write_lock  # noqa: E402
from primordial.native_backend import compile_program  # noqa: E402
from primordial.providers import (  # noqa: E402
    LocalCLIProvider,
    OpenAIHTTPProvider,
    provider_from_options,
)

TYPED_PROGRAM = """module main;

record Verdict { score: I64, approved: Bool }

task main(q: Text) -> Outcome<Verdict> effects [store.read, store.write, model.call] {
  let prompt = remember(q);
  return derive_typed<Verdict>(prompt);
}
"""


class MultiProviderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="primordial-multi-provider-")
        cls.root = Path(cls.tmp.name)
        cls.env = dict(os.environ, PYTHONPATH=str(LANGUAGE))
        cls.src = cls.root / "verdict.prm"
        cls.src.write_text(TYPED_PROGRAM, encoding="utf-8")
        cls.program = load(cls.src, root=cls.root, intrinsics=runtime_intrinsics())
        cls.lock_path = cls.root / "verdict.lock"
        write_lock(lock_from_program(cls.program, cls.src, cls.root), cls.lock_path)
        cls.binary = None
        if shutil.which("cargo"):
            cls.binary = cls.root / "verdict-bin"
            compile_program(cls.program, cls.binary, entry_path="verdict.prm", notices=False)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def _make_executable(self, name, body):
        script = self.root / name
        script.write_text("#!" + sys.executable + "\n" + body, encoding="utf-8")
        script.chmod(0o755)
        return script

    def test_claude_provider_removed_on_both_engines(self):
        self.assertFalse(hasattr(LocalCLIProvider, "claude"))
        with self.assertRaises(Diagnostic) as ctx:
            provider_from_options({"kind": "claude"})
        self.assertEqual(ctx.exception.code, "E_PROVIDER_CONFIG")
        # Source-level invariant: zero built-in Claude provider symbols in Python or Rust runtime sources.
        for py_path in (LANGUAGE / "primordial").rglob("*.py"):
            txt = py_path.read_text(encoding="utf-8")
            self.assertNotIn("def claude(", txt, str(py_path))
            self.assertNotIn("claude-subscription-cli-v1", txt, str(py_path))
        for rs_path in (LANGUAGE / "primordial" / "native_src" / "src").rglob("*.rs"):
            txt = rs_path.read_text(encoding="utf-8")
            self.assertNotIn("Provider::Claude", txt, str(rs_path))
            self.assertNotIn("fn claude(", txt, str(rs_path))
            self.assertNotIn("claude-subscription-cli-v1", txt, str(rs_path))
        # CLI rejection on Python reference
        ref_proc = subprocess.run(
            [sys.executable, "-m", "primordial", "run", str(self.src), "--root", str(self.root),
             "--lock", str(self.lock_path), "--store", str(self.root / "no-claude-ref.db"),
             "--run-id", "r1", "--allow", "store.read,store.write,model.call",
             "--inputs", '{"q":"hi"}', "--provider", "claude", "--json"],
            capture_output=True, text=True, env=self.env, timeout=30,
        )
        self.assertEqual(ref_proc.returncode, 1)
        self.assertEqual(json.loads(ref_proc.stdout)["diagnostic"]["code"], "E_PROVIDER_CONFIG")
        if self.binary is not None:
            nat_proc = subprocess.run(
                [str(self.binary), "--lock", str(self.lock_path), "--store", str(self.root / "no-claude-nat.db"),
                 "--run-id", "r1", "--allow", "store.read,store.write,model.call",
                 "--inputs", '{"q":"hi"}', "--provider", "claude", "--json"],
                capture_output=True, text=True, env=self.env, timeout=30,
            )
            self.assertEqual(nat_proc.returncode, 1)
            self.assertEqual(json.loads(nat_proc.stdout)["diagnostic"]["code"], "E_PROVIDER_CONFIG")

    def test_generic_cli_unwraps_structured_output_on_both_engines(self):
        shim = self._make_executable("generic-structured.py", """
import json, sys
_ = sys.stdin.read()
assert "--json-schema" in sys.argv
print(json.dumps({
    "type": "result",
    "subtype": "success",
    "is_error": False,
    "result": "",
    "structured_output": {"answer": {"score": 97, "approved": True}},
    "usage": {"input_tokens": 12, "output_tokens": 8},
}))
""")
        provider = LocalCLIProvider.generic_cli(str(shim))
        expected_id = "generic-cli-v1:" + hashlib.sha256(shim.read_bytes()).hexdigest()
        self.assertEqual(provider.identity, expected_id)
        db = self.root / "generic-structured.db"
        caps = Capabilities.unrestricted_names(["store.read", "store.write", "model.call"])
        out = execute_general(self.program, {"q": "audit"}, db, "run-gen", caps, adapter=provider)
        self.assertEqual(out["result"], {"$type": "Outcome<main::Verdict>", "tag": "Ok", "values": [{"$type": "main::Verdict", "fields": {"approved": True, "score": 97}}]})
        if self.binary is not None:
            # Cross-engine replay from compiled Rust binary verifies byte-identical adapter identity!
            proc = subprocess.run(
                [str(self.binary), "--lock", str(self.lock_path), "--store", str(db),
                 "--run-id", "run-gen", "--allow", "store.read,store.write,model.call",
                 "--inputs", '{"q":"audit"}', "--provider", "generic_cli",
                 "--provider-executable", str(shim), "--json"],
                capture_output=True, text=True, env=self.env, timeout=30,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["result"], out["result"])

    def test_codex_ndjson_and_output_schema_on_both_engines(self):
        codex_shim = self._make_executable("fake-codex.py", """
import json, pathlib, sys
prompt = sys.stdin.read()
assert sys.argv[1:7] == ["exec", "--skip-git-repo-check", "--sandbox", "read-only", "--ephemeral", "--json"]
assert "--output-schema" in sys.argv
schema_file = pathlib.Path(sys.argv[sys.argv.index("--output-schema") + 1])
schema = json.loads(schema_file.read_text(encoding="utf-8"))
assert "answer" in schema["properties"]
print(json.dumps({"type": "thread.started", "thread_id": "codex-thread-1"}))
print(json.dumps({"type": "item.completed", "item": {"id": "m1", "type": "agent_message", "text": json.dumps({"answer": {"score": 88, "approved": True}})}}))
print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 20, "output_tokens": 10}}))
""")
        provider = LocalCLIProvider.codex(str(codex_shim), model="gpt-5-codex")
        db_ref = self.root / "codex-ref.db"
        caps = Capabilities.unrestricted_names(["store.read", "store.write", "model.call"])
        out_ref = execute_general(self.program, {"q": "check codex"}, db_ref, "run-cdx", caps, adapter=provider)
        self.assertEqual(out_ref["result"], {"$type": "Outcome<main::Verdict>", "tag": "Ok", "values": [{"$type": "main::Verdict", "fields": {"approved": True, "score": 88}}]})
        if self.binary is not None:
            db_nat = self.root / "codex-nat.db"
            proc = subprocess.run(
                [str(self.binary), "--lock", str(self.lock_path), "--store", str(db_nat),
                 "--run-id", "run-cdx", "--allow", "store.read,store.write,model.call",
                 "--inputs", '{"q":"check codex"}', "--provider", "codex",
                 "--provider-executable", str(codex_shim), "--provider-model", "gpt-5-codex", "--json"],
                capture_output=True, text=True, env=self.env, timeout=30,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["result"], out_ref["result"])
            # Cross-engine replay into Python reference makes zero extra calls
            replay = execute_general(self.program, {"q": "check codex"}, db_nat, "run-cdx", caps, adapter=provider)
            self.assertEqual(replay["result"], out_ref["result"])

    def test_gemini_response_envelope_and_schema_prompt_on_both_engines(self):
        gemini_shim = self._make_executable("fake-gemini.py", """
import json, sys
prompt = sys.stdin.read()
assert "JSON Schema:" in prompt
assert "--output-format" in sys.argv and "json" in sys.argv
print(json.dumps({
    "response": json.dumps({"answer": {"score": 100, "approved": True}}),
    "stats": {"models": {"gemini-2.5-pro": {"tokens": {"total": 42}}}},
}))
""")
        provider = LocalCLIProvider.gemini(str(gemini_shim), model="gemini-2.5-pro")
        db_ref = self.root / "gemini-ref.db"
        caps = Capabilities.unrestricted_names(["store.read", "store.write", "model.call"])
        out_ref = execute_general(self.program, {"q": "check gemini"}, db_ref, "run-gem", caps, adapter=provider)
        self.assertEqual(out_ref["result"], {"$type": "Outcome<main::Verdict>", "tag": "Ok", "values": [{"$type": "main::Verdict", "fields": {"approved": True, "score": 100}}]})
        if self.binary is not None:
            db_nat = self.root / "gemini-nat.db"
            proc = subprocess.run(
                [str(self.binary), "--lock", str(self.lock_path), "--store", str(db_nat),
                 "--run-id", "run-gem", "--allow", "store.read,store.write,model.call",
                 "--inputs", '{"q":"check gemini"}', "--provider", "gemini",
                 "--provider-executable", str(gemini_shim), "--provider-model", "gemini-2.5-pro", "--json"],
                capture_output=True, text=True, env=self.env, timeout=30,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["result"], out_ref["result"])

    def test_openai_http_local_server_cross_engine_and_detached(self):
        requests_seen = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                requests_seen.append((self.path, payload))
                answer = json.dumps({"answer": {"score": 91, "approved": False}})
                body = json.dumps({
                    "id": "chatcmpl-local-1",
                    "model": payload["model"],
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": answer}}],
                    "usage": {"prompt_tokens": 14, "completion_tokens": 9, "total_tokens": 23},
                }).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{server.server_port}/v1/chat/completions"
            provider = OpenAIHTTPProvider(url, model="qwen3-coder-local", timeout=10, max_output=65536)
            caps = Capabilities.unrestricted_names(["store.read", "store.write", "model.call"])
            db_ref = self.root / "http-ref.db"
            out_ref = execute_general(
                self.program, {"q": "http audit"}, db_ref, "run-http",
                caps, adapter=provider, detached_calls=True,
            )
            self.assertEqual(out_ref["result"], {"$type": "Outcome<main::Verdict>", "tag": "Ok", "values": [{"$type": "main::Verdict", "fields": {"approved": False, "score": 91}}]})
            self.assertEqual(len(requests_seen), 1)
            self.assertEqual(requests_seen[0][1]["response_format"]["type"], "json_schema")

            if self.binary is not None:
                # 1. Native cross-engine replay of Python HTTP store makes 0 HTTP calls!
                replay_proc = subprocess.run(
                    [str(self.binary), "--lock", str(self.lock_path), "--store", str(db_ref),
                     "--run-id", "run-http", "--allow", "store.read,store.write,model.call",
                     "--inputs", '{"q":"http audit"}', "--provider", "openai_http",
                     "--provider-url", url, "--provider-model", "qwen3-coder-local", "--json"],
                    capture_output=True, text=True, env=self.env, timeout=30,
                )
                self.assertEqual(replay_proc.returncode, 0, replay_proc.stdout + replay_proc.stderr)
                self.assertEqual(json.loads(replay_proc.stdout)["result"], out_ref["result"])
                self.assertEqual(len(requests_seen), 1, "Native replay must make 0 HTTP calls")

                # 2. Fresh Native detached HTTP call!
                db_nat = self.root / "http-nat.db"
                nat_proc = subprocess.run(
                    [str(self.binary), "--lock", str(self.lock_path), "--store", str(db_nat),
                     "--run-id", "run-http-nat", "--allow", "store.read,store.write,model.call",
                     "--inputs", '{"q":"http audit"}', "--provider", "openai_http",
                     "--provider-url", url, "--provider-model", "qwen3-coder-local",
                     "--detached-calls", "--timeout", "10", "--json"],
                    capture_output=True, text=True, env=self.env, timeout=30,
                )
                self.assertEqual(nat_proc.returncode, 0, nat_proc.stdout + nat_proc.stderr)
                self.assertEqual(json.loads(nat_proc.stdout)["result"], out_ref["result"])
                self.assertEqual(len(requests_seen), 2)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
