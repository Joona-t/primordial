# SPDX-License-Identifier: Apache-2.0
"""Detached model calls (`--detached-calls`, 2026-11-05): a worker process that outlives the program
claims the call, runs the provider and writes the response row; the runtime, or the runtime that
restarts after a kill, commits the receipt from that row. Driven through the CLI with a fake
`claude` on PATH that logs every invocation, so the number of provider calls is observed, not
inferred."""
import hashlib
import json
import os
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

LANGUAGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LANGUAGE))

from primordial.general_runtime import inspect_general  # noqa: E402

PROGRAM = 'module main; task main(q: Text) -> Text effects [store.write, store.read, model.call] { return artifact_text(derive(remember(q))); }'
FAKE = '''#!/usr/bin/env python3
import json, os, sys, time
here = os.path.dirname(os.path.abspath(__file__))
prompt = sys.stdin.read()
knobs = json.load(open(os.path.join(here, "knobs.json")))
with open(os.path.join(here, "calls.log"), "a") as log:
    log.write(json.dumps({"pid": os.getpid(), "ppid": os.getppid(), "program_pid": os.environ.get("PRIMORDIAL_PROGRAM_PID")}) + "\\n")
n = sum(1 for _ in open(os.path.join(here, "calls.log")))
if n <= int(knobs.get("kill_parent_first", 0)):
    os.kill(os.getppid(), 9)
time.sleep(float(knobs.get("delay", 0)))
print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "answer:" + prompt.strip()[-5:],
                  "session_id": "fake", "usage": {"input_tokens": 1, "output_tokens": 1}}))
'''


class DetachedCallTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="primordial-detached-")
        self.root = Path(self.tmp.name)
        (self.root / "p.prm").write_text(PROGRAM + "\n")
        self.env = dict(os.environ, PYTHONPATH=str(LANGUAGE))
        locked = subprocess.run([sys.executable, "-m", "primordial", "lock", str(self.root / "p.prm"), "--root", str(self.root),
                                 "--output", str(self.root / "p.lock"), "--json"], capture_output=True, text=True, env=self.env)
        self.assertEqual(locked.returncode, 0, locked.stdout + locked.stderr)

    def tearDown(self):
        self.tmp.cleanup()

    def provider(self, name, **knobs):
        where = self.root / name / "bin"
        where.mkdir(parents=True)
        fake = where / "claude"
        fake.write_text(FAKE.replace("#!/usr/bin/env python3", "#!" + sys.executable, 1))
        fake.chmod(0o755)
        (where / "knobs.json").write_text(json.dumps(knobs))
        return where

    def argv(self, name, *extra, provider="claude"):
        return [sys.executable, "-m", "primordial", "run", str(self.root / "p.prm"), "--root", str(self.root), "--lock", str(self.root / "p.lock"),
                *self.common(name, provider), *extra]

    def common(self, name, provider):
        return ["--store", str(self.root / name / "store.sqlite"), "--run-id", "r", "--allow", "store.read,store.write,model.call",
                "--inputs", json.dumps({"q": "hello"}), "--provider", provider, "--detached-calls", "--timeout", "5", "--json"]

    def run_program(self, name, where, *extra, provider="claude"):
        env = dict(self.env, PATH=str(where) + os.pathsep + self.env["PATH"])
        proc = subprocess.run(self.argv(name, *extra, provider=provider), capture_output=True, text=True, env=env, timeout=60)
        return proc.returncode, json.loads(proc.stdout)

    @staticmethod
    def calls(where):
        log = where / "calls.log"
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def rows(self, name):
        db = sqlite3.connect(self.root / name / "store.sqlite.calls" / "results.sqlite")
        return [(a, json.loads(b)) for a, b in db.execute("SELECT address, body FROM call_results ORDER BY address")]

    def test_a_call_runs_in_a_worker_and_replays_without_one(self):
        where = self.provider("a")
        code, body = self.run_program("a", where)
        self.assertEqual(code, 0, body)
        self.assertEqual(body["result"], "answer:hello")
        calls = self.calls(where)
        self.assertEqual(len(calls), 1)
        self.assertNotEqual(calls[0]["ppid"], None)
        self.assertTrue(calls[0]["program_pid"].isdigit(), "the provider is told the program's pid")
        (address, row), = self.rows("a")
        self.assertEqual(row["text"], "answer:hello")
        self.assertNotEqual(str(row["holder"]["pid"]), calls[0]["program_pid"], "the worker, not the program, holds the call")
        state = inspect_general(self.root / "a" / "store.sqlite", "r")
        self.assertEqual(len(state["provider_receipts"]), 1)
        code, body = self.run_program("a", where)
        self.assertEqual(body["result"], "answer:hello")
        self.assertEqual(len(self.calls(where)), 1, "replay made a call")

    def test_program_killed_mid_call_restarts_with_nothing_lost_and_nothing_duplicated(self):
        where = self.provider("k", delay=1.5)
        env = dict(self.env, PATH=str(where) + os.pathsep + self.env["PATH"])
        proc = subprocess.Popen(self.argv("k"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
        deadline = time.monotonic() + 10
        while not self.calls(where) and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertEqual(len(self.calls(where)), 1, "the worker reached the provider")
        os.kill(proc.pid, signal.SIGKILL)
        proc.wait()
        state = inspect_general(self.root / "k" / "store.sqlite", "r")
        self.assertEqual(state["provider_receipts"], [], "no receipt yet: the call is in flight")
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not any("text" in row for _, row in self.rows("k")):
            time.sleep(0.05)
        (address, row), = self.rows("k")
        self.assertEqual(row["text"], "answer:hello", "the worker finished after the program died")
        code, body = self.run_program("k", where)
        self.assertEqual(code, 0, body)
        self.assertEqual(body["result"], "answer:hello")
        self.assertEqual(len(self.calls(where)), 1, "the restart made no call")
        state = inspect_general(self.root / "k" / "store.sqlite", "r")
        self.assertEqual(state["retries"], [], "no retry marker: the call was not re-issued")
        self.assertEqual(len(state["provider_receipts"]), 1)
        self.assertEqual(state["uncertain"], [])

    def test_worker_killed_mid_call_is_a_provider_fault_and_reissued(self):
        where = self.provider("w", kill_parent_first=1)
        code, body = self.run_program("w", where)
        self.assertEqual(code, 0, body)
        self.assertEqual(body["result"], "answer:hello")
        self.assertEqual(len(self.calls(where)), 2)
        rows = self.rows("w")
        self.assertEqual([a.endswith("/retry/2") for a, _ in rows], [False, True])
        self.assertIn("pending", rows[0][1], "the first worker's claim stays pending; it died")
        state = inspect_general(self.root / "w" / "store.sqlite", "r")
        self.assertEqual([json.loads(r["identity"])["kind"] for r in state["retries"]], ["provider-fault"])
        self.assertEqual(json.loads(state["retries"][0]["identity"])["reason"], "E_PROVIDER_EXIT")

    def test_the_option_needs_the_claude_provider(self):
        where = self.provider("s")
        code, body = self.run_program("s", where, provider="stub")
        self.assertEqual(code, 1)
        self.assertEqual(body["diagnostic"]["code"], "E_ARGUMENT")


@unittest.skipUnless(shutil.which("cargo"), "cargo not installed")
class NativeDetachedCallTests(DetachedCallTests):
    """The same four scenarios on the compiled engine: the worker is the program's own binary in
    worker mode (`--primordial-call-worker`), the fake provider is given by `--provider-executable`."""

    @classmethod
    def setUpClass(cls):
        cls.build = tempfile.TemporaryDirectory(prefix="primordial-detached-native-")
        root = Path(cls.build.name)
        (root / "p.prm").write_text(PROGRAM + "\n")
        env = dict(os.environ, PYTHONPATH=str(LANGUAGE))
        from primordial import native_backend
        runtime = native_backend.runtime_hash(LANGUAGE / "primordial" / "native_src")
        backend = hashlib.sha256((LANGUAGE / "primordial" / "native_backend.py").read_bytes()).hexdigest()
        cache = Path(os.environ.get("PRIMORDIAL_TEST_BINARY_CACHE", Path.home() / ".primordial" / "toolchains" / "test-binary-cache"))
        cache.mkdir(parents=True, exist_ok=True)
        cached = cache / ("detached-" + hashlib.sha256((PROGRAM + runtime + backend).encode("utf-8")).hexdigest()[:16])
        cls.binary = root / "p"
        if cached.exists():
            shutil.copy2(cached, cls.binary)
        else:
            compiled = subprocess.run([sys.executable, "-m", "primordial", "compile", str(root / "p.prm"), "--root", str(root),
                                       "--output", str(cls.binary), "--json"], capture_output=True, text=True, env=env, timeout=600)
            if compiled.returncode:
                raise AssertionError(f"compile: {compiled.stdout}{compiled.stderr}")
            shutil.copy2(cls.binary, cached)

    @classmethod
    def tearDownClass(cls):
        cls.build.cleanup()

    def argv(self, name, *extra, provider="claude"):
        where = self.root / name
        fake = next((p for p in (where / "bin", ) if (p / "claude").exists()), None)
        executable = ["--provider-executable", str(fake / "claude")] if fake and provider == "claude" else []
        return [str(self.binary), "--lock", str(self.root / "p.lock"), *self.common(name, provider), *executable, *extra]


if __name__ == "__main__":
    unittest.main()
