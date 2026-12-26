# SPDX-License-Identifier: AGPL-3.0-or-later
"""Compiled Primordial -> native transports -> durable cross-engine replay."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest

# `unittest discover -s language/tests` puts this directory on sys.path; `-m unittest language.tests.<module>` does not
# (round-4 apply lane: one loader error under the second form), so the sibling helper module is found either way.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_native_transport as support  # noqa: E402

LANGUAGE = Path(__file__).resolve().parents[1]


class NativeTransportIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        support.NativeTransportTests.setUpClass()
        cls.fixture = support.NativeTransportTests.binary

    @classmethod
    def tearDownClass(cls):
        support.NativeTransportTests.tearDownClass()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="primordial-native-transport-integration-")
        self.root = Path(self.tmp.name)
        self.env = dict(os.environ, PYTHONPATH=str(LANGUAGE))

    def tearDown(self):
        self.tmp.cleanup()

    def command(self, argv, code=0, env=None):
        result = subprocess.run(argv, capture_output=True, text=True, timeout=180, env=env or self.env)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def compile(self, source, registry=None):
        binary = source.with_suffix(".bin")
        argv = [sys.executable, "-m", "primordial", "compile", str(source), "--root", str(self.root), "--output", str(binary), "--json"]
        if registry:
            argv += ["--foreign-registry", str(registry)]
        self.command(argv)
        return binary

    def lock(self, source, registry=None):
        """A new durable identity needs a verified lock on both engines (owner decision 2026-10-27); a resume would not."""
        argv = [sys.executable, "-m", "primordial", "lock", str(source), "--root", str(self.root), "--json"]
        if registry:
            argv += ["--foreign-registry", str(registry)]
        self.assertEqual(self.command(argv)["status"], "created")
        return self.root / "primordial.lock"

    def test_four_transports_resume_across_engines_both_directions(self):
        observed_paths = []
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                observed_paths.append(self.requestline.split(" ")[1])
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                raw = json.dumps({"value": request["arguments"][0]}).encode()
                self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
            def log_message(self, *args): pass
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        try:
            script = self.root / "external.py"
            script.write_text('import sys,json\nr=json.load(sys.stdin)\nprint(json.dumps({"value":r["arguments"][0]}))\n')
            base = dict(name="foreign_echo", params=["Text"], result="Text", revision="integration-1")
            entries = [dict(base, transport="rust", argv=[str(self.fixture), "endpoint-json"]),
                dict(base, transport="python", argv=[sys.executable, str(script)]),
                dict(base, transport="mcp", argv=[str(self.fixture), "endpoint-mcp"], tool="echo", parameter_names=["value"]),
                dict(base, transport="http", url=f"http://127.0.0.1:{server.server_port}/a/../b?x=%2F")]
            source = self.root / "foreign.prm"
            source.write_text('module transport; task main(input: Text) -> Text effects [foreign.call] { let value=foreign_echo(input); let stop=checkpoint(); return value; }')
            caps = self.root / "caps.json"; caps.write_text(json.dumps({"grants": {"foreign.call": ["foreign_echo"]}}))
            registry = self.root / "registry.json"
            registry.write_text(json.dumps({"abi": "primordial-foreign-1", "registry": "primordial-registry-2", "entries": [entries[0]]}))
            binary = self.compile(source, registry)
            lock = self.lock(source, registry)
            for entry in entries:
                registry.write_text(json.dumps({"abi": "primordial-foreign-1", "registry": "primordial-registry-2", "entries": [entry]}))
                for native_first in [False, True]:
                    with self.subTest(transport=entry["transport"], native_first=native_first):
                        db = self.root / f'{entry["transport"]}-{native_first}.sqlite'
                        args = ["--store", str(db), "--run-id", "same", "--inputs", json.dumps({"input": "native↔reference🜂"}),
                                "--capabilities", str(caps), "--foreign-registry", str(registry), "--max-calls", "1", "--lock", str(lock), "--json"]
                        reference = [sys.executable, "-m", "primordial", "run", str(source), "--root", str(self.root), *args]
                        native = [str(binary), *args]
                        native_env = dict(self.env, PATH="/nonexistent")
                        first, second = (native, reference) if native_first else (reference, native)
                        first_env, second_env = (native_env, self.env) if native_first else (self.env, native_env)
                        self.assertEqual(self.command(first, env=first_env)["status"], "paused")
                        result = self.command(second, env=second_env)
                        self.assertEqual((result["status"], result["result"]), ("complete", "native↔reference🜂"))
                        with sqlite3.connect(db) as connection:
                            self.assertEqual(connection.execute("select count(*) from g_intents").fetchone()[0], 1)
                            self.assertEqual(connection.execute("select count(*) from g_provider_receipts").fetchone()[0], 1)
            self.assertEqual(observed_paths, ["/a/../b?x=%2F", "/a/../b?x=%2F"])
            # Native v1 refusal occurs before a store is created.
            registry.write_text(json.dumps({"abi": "primordial-foreign-1", "entries": [entries[0]]}))
            absent = self.root / "must-not-create.sqlite"
            error = self.command([str(binary), "--store", str(absent), "--run-id", "old", "--inputs", '{"input":"x"}',
                                  "--capabilities", str(caps), "--foreign-registry", str(registry), "--json"], code=1)
            self.assertEqual(error["diagnostic"]["code"], "E_FOREIGN_VERSION")
            self.assertFalse(absent.exists())
        finally:
            server.shutdown(); server.server_close(); thread.join()

    def test_zero_output_provider_failure_retains_intent(self):
        source = self.root / "provider.prm"
        source.write_text('module provider; task main() -> Artifact<Text> effects [store.read,store.write,model.call] { let a=remember("synthetic"); return derive(a); }')
        binary = self.compile(source)
        lock = self.lock(source)
        db = self.root / "provider.sqlite"
        argv = [str(binary), "--store", str(db), "--run-id", "zero", "--provider", "generic_cli", "--provider-executable", str(self.fixture),
                "--allow", "store.read,store.write,model.call", "--max-output-bytes", "0", "--lock", str(lock), "--json"]
        error = self.command(argv, code=1)
        self.assertEqual(error["diagnostic"]["code"], "E_EFFECT_UNCERTAIN")
        with sqlite3.connect(db) as connection:
            # One intent; the output-limit failure is a provider failure before any response, so the
            # binary re-issued it twice in-process (B2 step 1), journaling two provider-fault markers.
            self.assertEqual(connection.execute("select count(*) from g_intents where address not like '%/retry/%'").fetchone()[0], 1)
            self.assertEqual(connection.execute("select count(*) from g_intents where address like '%/retry/%'").fetchone()[0], 2)
            self.assertEqual(connection.execute("select count(*) from g_provider_receipts").fetchone()[0], 0)
        again = self.command(argv, code=1)
        self.assertEqual(again["diagnostic"]["code"], "E_EFFECT_UNCERTAIN")


if __name__ == "__main__":
    unittest.main()
