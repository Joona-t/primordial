# SPDX-License-Identifier: AGPL-3.0-or-later
"""Real native transport probes; all endpoints are local synthetic fixtures."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))
from primordial.general import check_source
from primordial.general_runtime import execute_general, runtime_intrinsics
from primordial.capabilities import Capabilities
from primordial.frontend import Diagnostic
from primordial.interop import Registry
from primordial.native_backend import target_root, build_lock, reserve


class NativeTransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if shutil.which("cargo") is None:
            raise RuntimeError("Native transport validation requires Cargo; absence is not a skip")
        cls.build = tempfile.TemporaryDirectory(prefix="primordial-native-transport-build-")
        root = Path(cls.build.name)
        (root / "src").mkdir()
        shutil.copyfile(Path(__file__).parent / "fixtures/native_transport_probe.rs", root / "src/main.rs")
        manifest = ('[package]\nname="primordial-native-transport-probe"\nversion="0.1.0"\nedition="2021"\n'
            '[dependencies]\nprimordial-native={path=' + json.dumps(str(LANGUAGE / "primordial/native_src")) + '}\n'
            'serde_json="=1.0.150"\n[profile.dev]\ndebug=0\nincremental=false\n')
        (root / "Cargo.toml").write_text(manifest)
        reserve()
        cls.target = target_root()
        env = dict(os.environ, CARGO_TARGET_DIR=str(cls.target))
        with build_lock():
            built = subprocess.run(["cargo", "build", "--offline", "--manifest-path", str(root / "Cargo.toml")],
                capture_output=True, text=True, env=env, timeout=180)
            if built.returncode:
                raise AssertionError(built.stdout + built.stderr)
            cls.binary = root / "probe"
            shutil.copyfile(cls.target / "debug/primordial-native-transport-probe", cls.binary)
            cls.binary.chmod(0o700)

    @classmethod
    def tearDownClass(cls):
        cls.build.cleanup()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="primordial-native-transport-")
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def probe(self, mode, body, code=None, env=None):
        result = subprocess.run([str(self.binary), mode], input=json.dumps(body), capture_output=True,
                                text=True, timeout=15, env=env)
        parsed = json.loads(result.stdout)
        if code:
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(parsed["error"]["code"], code)
            return parsed
        self.assertEqual(result.returncode, 0, parsed)
        return parsed["ok"]

    def registry(self, entry):
        return {"abi": "primordial-foreign-1", "registry": "primordial-registry-2", "entries": [entry]}

    def entry(self, transport="rust", **kwargs):
        return dict(name="foreign_echo", params=["Text"], result="Text", revision="fixture-1",
                    transport=transport, **kwargs)

    def test_bounded_process_and_cleanup(self):
        self.assertEqual(self.probe("process", {"argv": ["/bin/cat"], "payload": "α🜂"}), "α🜂")
        self.probe("process", {"argv": ["/bin/sh", "-c", "printf '123456789'"], "max_output": 4}, "E_PROVIDER_OUTPUT")
        self.probe("process", {"argv": ["/bin/sh", "-c", "exit 3"]}, "E_PROVIDER_EXIT")
        start = time.monotonic()
        self.probe("process", {"argv": ["/bin/sleep", "5"], "timeout": .1}, "E_PROVIDER_TIMEOUT")
        self.assertLess(time.monotonic() - start, 2)
        self.probe("process", {"argv": ["/bin/sleep", "5"], "cancel_ms": 30}, "E_CANCELLED")
        self.probe("process", {"argv": ["/bin/sleep", "5"], "deadline": .05}, "E_DEADLINE")
        pidfile = self.root / "descendant.pid"
        self.probe("process", {"argv": ["/bin/sh", "-c", 'sleep 20 & echo $! > "$1"; wait', "fixture", str(pidfile)], "timeout": .2}, "E_PROVIDER_TIMEOUT")
        pid = int(pidfile.read_text())
        status = subprocess.run(["ps", "-p", str(pid), "-o", "stat="], capture_output=True, text=True)
        self.assertTrue(status.returncode != 0 or status.stdout.strip().startswith("Z"), status.stdout)

    def test_provider_fixture_and_structured_children(self):
        self.assertEqual(self.probe("provider", {"provider": {"kind": "stub"}, "text": "🜂" * 300})["text"], "🜂" * 240)
        env = dict(os.environ, PRIMORDIAL_TEST_SECRET="synthetic-do-not-forward")
        result = self.probe("provider", {"provider": {"kind": "generic_cli", "executable": str(self.binary), "timeout": 2, "max_output": 4096}, "text": "synthetic"}, env=env)
        self.assertEqual(result["text"], "synthetic")
        self.assertFalse(result["receipt"]["usage"]["unlisted_environment_present"])
        self.assertEqual(result["identity"], "generic-cli-v1:" + hashlib.sha256(self.binary.read_bytes()).hexdigest())
        deep = self.probe("provider", {"provider": {"kind": "generic_cli", "executable": str(self.binary), "timeout": 2, "max_output": 4096}, "text": "synthetic-deep"})
        nested=deep["receipt"]["usage"]["nested"]
        for _ in range(160):nested=nested[0]
        self.assertEqual(nested,"deep")
        self.assertEqual(self.probe("children", {"operation": "join"}), {"value": 7, "consumed_rejected": True})
        self.assertEqual(self.probe("children", {"operation": "shared-budget", "calls": 1}), {"successful": 1, "exhausted": 1, "usage": [1, 0]})
        closed = self.probe("children", {"operation": "close"})
        self.assertTrue(closed["closed"])
        self.assertLess(closed["milliseconds"], 1000)

    def test_registry_canonical_parity_and_v1_refusal(self):
        script = Path(__file__).parent / "fixtures/interop/python_endpoint.py"
        entries = [self.entry(argv=[str(self.binary), "endpoint-json"]),
                   self.entry("mcp", argv=[str(self.binary), "endpoint-mcp"], tool="echo", parameter_names=["value"]),
                   self.entry("python", argv=[sys.executable, str(script)]),
                   self.entry("http", url="http://127.0.0.1:12345/a/../b?x=1", timeout=1.5)]
        entries += [dict(entry,timeout=timeout) for entry in list(entries) for timeout in [1.2975271006731019e-56,2089940768237690.2]]
        for entry in entries:
            with self.subTest(transport=entry["transport"],timeout=entry.get("timeout")):
                result = self.probe("registry", self.registry(entry))
                reference = Registry([entry], version=2)
                self.assertEqual(result["identity"], reference.identity)
                self.assertEqual(result["descriptors"], {k: e.descriptor for k, e in reference.endpoints.items()})
                self.probe("registry", {"abi": "primordial-foreign-1", "entries": [entry]}, "E_FOREIGN_VERSION")
        for url in ["http://127.1/", "http://0x7f000001/", "http://example.com/", "https://user:pass@example.com/", "https://example.com/#fragment"]:
            self.probe("registry", self.registry(self.entry("http", url=url)), "E_FOREIGN_CONFIG")

    def test_native_rust_python_and_mcp_values(self):
        for transport, argv, extra in [
            ("rust", [str(self.binary), "endpoint-json"], {}),
            ("mcp", [str(self.binary), "endpoint-mcp"], {"tool": "echo", "parameter_names": ["value"]}),
        ]:
            entry = self.entry(transport, argv=argv, **extra)
            env = dict(os.environ, PATH="/nonexistent")
            self.assertEqual(self.probe("invoke", {"registry": self.registry(entry), "name": "foreign_echo", "args": ["Unicode🜂"]}, env=env), "Unicode🜂")
        script = self.root / "endpoint.py"
        script.write_text('import sys,json\nr=json.load(sys.stdin)\nprint(json.dumps({"value":r["arguments"][0]}))\n')
        entry = self.entry("python", argv=[sys.executable, str(script)])
        self.assertEqual(self.probe("invoke", {"registry": self.registry(entry), "name": "foreign_echo", "args": ["external Python endpoint"]}), "external Python endpoint")
        bad = self.entry(argv=["/bin/sh", "-c", "printf '{\"value\":1,\"value\":2}'"])
        self.probe("invoke", {"registry": self.registry(bad), "name": "foreign_echo", "args": ["x"]}, "E_FOREIGN_PROTOCOL")
        bad = self.entry(argv=["/bin/sh", "-c", "printf '{\"value\":7}'"])
        self.probe("invoke", {"registry": self.registry(bad), "name": "foreign_echo", "args": ["x"]}, "E_FOREIGN_VALUE")
        for raw, code in [(r'{"value":"\ud800"}', "E_FOREIGN_VALUE"), (r'{"value":"\udfff"}', "E_FOREIGN_VALUE"),
                          ('{"value":NaN}', "E_FOREIGN_PROTOCOL"), ('{"value":Infinity}', "E_FOREIGN_PROTOCOL"), ('{"value":-Infinity}', "E_FOREIGN_PROTOCOL")]:
            bad = self.entry(argv=["/bin/sh", "-c", "printf '%s' '" + raw + "'"])
            self.probe("invoke", {"registry": self.registry(bad), "name": "foreign_echo", "args": ["x"]}, code)

    def test_registered_path_bindings_after_load(self):
        old = self.root / "old.py"
        new = self.root / "new.py"
        old.write_text('print(\'{"value":"old"}\')\n')
        new.write_text('print(\'{"value":"new"}\')\n')
        alias = self.root / "alias.py"
        alias.symlink_to(old)
        entry = self.entry("python", argv=[sys.executable, str(alias)])
        body = {"registry": self.registry(entry), "name": "foreign_echo", "args": ["x"], "alias": str(alias), "target": str(new)}
        self.assertEqual(self.probe("after-load", body), "old")
        alias.unlink(); alias.symlink_to(old)
        entry["dependencies"] = [str(alias)]
        self.probe("after-load", body, "E_FOREIGN_IDENTITY")
        # Even unchanged bytes through a new canonical-path symlink are refused.
        copy = self.root / "copy.py"
        shutil.copyfile(old, copy)
        entry = self.entry("python", argv=[sys.executable, str(old)])
        self.probe("after-load", {"registry": self.registry(entry), "name": "foreign_echo", "args": ["x"], "alias": str(old), "target": str(copy)}, "E_FOREIGN_IDENTITY")

    def test_http_native_worker_exact_path_and_cancellation(self):
        paths = []
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                paths.append(self.requestline.split(" ")[1])
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path == "/slow":
                    time.sleep(.5)
                if self.path == "/redirect":
                    self.send_response(302); self.send_header("Location", "/wrong"); self.end_headers(); return
                if self.path == "/disconnect":
                    self.close_connection = True
                    return
                raw = json.dumps({"value": body["arguments"][0]}).encode()
                self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(raw))); self.end_headers()
                try: self.wfile.write(raw)
                except (BrokenPipeError, ConnectionResetError): pass
            def log_message(self, *args): pass
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True); worker.start()
        try:
            base = "http://127.0.0.1:" + str(server.server_port)
            env = dict(os.environ, PATH="/nonexistent", HTTP_PROXY="http://127.0.0.1:1", HTTPS_PROXY="http://127.0.0.1:1")
            for target in ["/a/../b?x=1", "/a/%2e%2e/b?x=%2F&x=+", "//double//slash?empty=&q=%252F", "/space%20here?unicode=%E2%9C%93"]:
                entry = self.entry("http", url=base + target)
                self.assertEqual(self.probe("invoke", {"registry": self.registry(entry), "name": "foreign_echo", "args": ["native HTTP"]}, env=env), "native HTTP")
                # BaseHTTPRequestHandler collapses a leading // itself; inspect
                # raw requestline to distinguish transport from server rewriting.
                self.assertEqual(paths[-1], target)
            entry = self.entry("http", url=base + "/redirect")
            self.probe("invoke", {"registry": self.registry(entry), "name": "foreign_echo", "args": ["x"]}, "E_PROVIDER_EXIT")
            self.assertNotIn("/wrong", paths)
            entry = self.entry("http", url=base + "/disconnect")
            self.probe("invoke", {"registry": self.registry(entry), "name": "foreign_echo", "args": ["x"]}, "E_PROVIDER_EXIT")
            self.assertEqual(paths.count("/disconnect"), 1)
            entry = self.entry("http", url=base + "/slow")
            start = time.monotonic()
            self.probe("invoke", {"registry": self.registry(entry), "name": "foreign_echo", "args": ["x"], "cancel_ms": 50}, "E_CANCELLED")
            self.assertLess(time.monotonic() - start, .45)
        finally:
            server.shutdown(); server.server_close(); worker.join()

    def test_v1_reference_stability_and_version_mismatch(self):
        entry = self.entry("http", url="http://127.0.0.1:12345/")
        v1 = Registry([entry]); v2 = Registry([entry], version=2)
        expected = dict(entry, scopes={"foreign.call": "foreign_echo"}, timeout=10, max_output=65536, method="POST", abi="primordial-foreign-1")
        paths = [LANGUAGE / "primordial/interop_broker.py", Path(sys.executable).resolve()]
        expected["files"] = {str(p.resolve()): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        self.assertEqual(v1.endpoints["foreign_echo"].descriptor, expected)
        canonical = json.dumps({"foreign_echo": expected}, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        self.assertEqual(v1.identity, hashlib.sha256(canonical.encode()).hexdigest())
        source = 'module main; task main() -> I64 effects [] { let c=checkpoint(); return 7; }'
        p1 = check_source(source, intrinsics=runtime_intrinsics(v1))
        p2 = check_source(source, intrinsics=runtime_intrinsics(v2))
        db = self.root / "identity.sqlite"
        self.assertEqual(execute_general(p1, {}, db, "run", Capabilities({}), foreign_registry=v1)["status"], "paused")
        before = db.read_bytes()
        with self.assertRaises(Diagnostic) as caught:
            execute_general(p2, {}, db, "run", Capabilities({}), foreign_registry=v2)
        self.assertEqual(caught.exception.code, "E_RUN_MISMATCH")
        self.assertEqual(db.read_bytes(), before)
        self.assertEqual(execute_general(p1, {}, db, "run", Capabilities({}), foreign_registry=v1)["result"], 7)


if __name__ == "__main__":
    unittest.main()
