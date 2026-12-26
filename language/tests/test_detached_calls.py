# SPDX-License-Identifier: AGPL-3.0-or-later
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

from primordial.capabilities import Capabilities  # noqa: E402
from primordial.general import check_source, load  # noqa: E402
from primordial.general_runtime import execute_general, inspect_general, runtime_intrinsics  # noqa: E402
from primordial.providers import LocalCLIProvider  # noqa: E402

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
time.sleep(float(knobs.get("delay_first", knobs.get("delay", 0))) if n == 1 else float(knobs.get("delay", 0)))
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
        fake = where / "primordial-provider"
        fake.write_text(FAKE.replace("#!/usr/bin/env python3", "#!" + sys.executable, 1))
        fake.chmod(0o755)
        (where / "knobs.json").write_text(json.dumps(knobs))
        return where

    def argv(self, name, *extra, provider="generic_cli", timeout=5):
        return [sys.executable, "-m", "primordial", "run", str(self.root / "p.prm"), "--root", str(self.root), "--lock", str(self.root / "p.lock"),
                *self.common(name, provider, timeout), *extra]

    def common(self, name, provider, timeout):
        return ["--store", str(self.root / name / "store.sqlite"), "--run-id", "r", "--allow", "store.read,store.write,model.call",
                "--inputs", json.dumps({"q": "hello"}), "--provider", provider, "--detached-calls", "--timeout", str(timeout), "--json"]

    def run_program(self, name, where, *extra, provider="generic_cli", timeout=5, cwd=None, relative_store=False):
        env = dict(self.env, PATH=str(where) + os.pathsep + self.env["PATH"])
        argv = self.argv(name, *extra, provider=provider, timeout=timeout)
        if relative_store:
            # The store as a path relative to `cwd` (the eval passes repo-relative paths).
            i = argv.index("--store")
            argv[i + 1] = os.path.relpath(argv[i + 1], cwd)
        proc = subprocess.run(argv, capture_output=True, text=True, env=env, timeout=60, cwd=cwd)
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
        # Review 5, F1: the restart removes the call's files although it did not start the worker.
        self.assertEqual(sorted(p.name for p in (self.root / "k" / "store.sqlite.calls").iterdir()), ["results.sqlite"])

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

    def test_a_fault_that_could_not_be_reissued_is_retried_at_restart(self):
        # Review 4, F2: a fault row (or a dead worker's claim) at restart takes the normal retry path;
        # it was permanent before, every restart uncertain.
        where = self.provider("f", kill_parent_first=1)
        code, body = self.run_program("f", where, "--max-provider-faults", "0")
        self.assertEqual(code, 1, body)
        self.assertEqual(body["diagnostic"]["code"], "E_EFFECT_UNCERTAIN")
        code, body = self.run_program("f", where, "--max-provider-faults", "0")
        self.assertEqual(code, 0, body)
        self.assertEqual(body["result"], "answer:hello")
        self.assertEqual(len(self.calls(where)), 2)
        state = inspect_general(self.root / "f" / "store.sqlite", "r")
        self.assertEqual([json.loads(r["identity"])["kind"] for r in state["retries"]], ["retry"])
        self.assertEqual(len(state["provider_receipts"]), 1)

    def test_a_timed_out_call_is_reissued_by_the_restart(self):
        # Review 4, F1: the worker reports E_PROVIDER_TIMEOUT on both engines (never its own budget's
        # deadline). `--timeout` is also the run's deadline, so the run that timed out ends there with
        # the intent uncertain, on either engine and on either path; the restart, with a fresh deadline,
        # finds the fault row, takes the retry path (F2) and completes.
        where = self.provider("t", delay_first=3)
        code, body = self.run_program("t", where, timeout=1)
        self.assertEqual(code, 1, body)
        self.assertEqual(body["diagnostic"]["code"], "E_DEADLINE", "charging the marker trips the run deadline (review 5, F2)")
        (address, row), = self.rows("t")
        self.assertEqual(row.get("fault"), "E_PROVIDER_TIMEOUT")
        code, body = self.run_program("t", where, timeout=1)
        self.assertEqual(code, 0, body)
        self.assertEqual(body["result"], "answer:hello")
        self.assertEqual(len(self.calls(where)), 2)
        state = inspect_general(self.root / "t" / "store.sqlite", "r")
        self.assertEqual([json.loads(r["identity"])["kind"] for r in state["retries"]], ["retry"])

    def test_a_claim_held_by_a_foreign_live_process_is_bounded_by_the_timeout(self):
        # Review 4, F4: a pending row whose holder pid is alive but is not a worker (pid reuse) ends
        # the wait at the timeout plus a grace with no call made; once that pid is gone, the restart
        # re-issues the call.
        where = self.provider("u")
        code, body = self.run_program("u", where, timeout=1)
        self.assertEqual(code, 0, body)
        results = self.root / "u" / "store.sqlite.calls" / "results.sqlite"
        sleeper = subprocess.Popen(["sleep", "30"])
        try:
            db = sqlite3.connect(results)
            (address,), = db.execute("SELECT address FROM call_results")
            db.execute("UPDATE call_results SET body=?", (json.dumps({"pending": True, "holder": {"pid": sleeper.pid, "token": "x"}}),))
            db.commit()
            db.close()
            store = sqlite3.connect(self.root / "u" / "store.sqlite")
            store.execute("DELETE FROM g_events WHERE run='r' AND address=?", (address,))
            store.execute("DELETE FROM g_provider_receipts WHERE run='r' AND address=?", (address,))
            store.commit()
            store.close()
            started = time.monotonic()
            code, body = self.run_program("u", where, timeout=1)
            self.assertEqual(code, 1, body)
            self.assertLess(time.monotonic() - started, 6)
            self.assertEqual(len(self.calls(where)), 1, "no call while a live process holds the claim")
        finally:
            sleeper.kill()
            sleeper.wait()
        code, body = self.run_program("u", where, timeout=1)
        self.assertEqual(code, 0, body)
        state = inspect_general(self.root / "u" / "store.sqlite", "r")
        self.assertEqual([json.loads(r["identity"])["kind"] for r in state["retries"]], ["retry"])
        self.assertEqual(len(self.calls(where)), 2)

    def test_a_completed_call_leaves_no_config_or_log_behind(self):
        # Review 4, F7 and F9: the worker is reaped and its files removed once the row is final.
        where = self.provider("c")
        code, body = self.run_program("c", where)
        self.assertEqual(code, 0, body)
        calls = self.root / "c" / "store.sqlite.calls"
        self.assertEqual(sorted(p.name for p in calls.iterdir()), ["results.sqlite"])

    def crash_at(self, name, where, window):
        """Run once with a crash injected at `window` (`after_intent`: before any worker exists;
        `after_response`: the row is read, the commit is not reached)."""
        intrinsics = runtime_intrinsics()
        program = load(str(self.root / "p.prm"), root=str(self.root), intrinsics=intrinsics)

        class Crashed(RuntimeError):
            pass

        def fault(phase, address):
            if phase == window:
                raise Crashed(address)
        try:
            self.in_process(name, where, program, fault)
        except Exception as exc:  # the uncertainty wrapper names the retained intent
            return getattr(exc, "code", type(exc).__name__)
        return "complete"

    def in_process(self, name, where, program=None, fault=None):
        """The reference engine in this process (the matrix's way: a closed host's holder reads as
        dead here, while the test process itself stays alive for a subprocess's probe)."""
        program = program or load(str(self.root / "p.prm"), root=str(self.root), intrinsics=runtime_intrinsics())
        adapter = LocalCLIProvider.generic_cli(executable=str(where / "primordial-provider"), timeout=5)
        caps = Capabilities.unrestricted_names(["store.read", "store.write", "model.call"])
        return execute_general(program, {"q": "hello"}, self.root / name / "store.sqlite", "r", caps, adapter=adapter, fault=fault, detached_calls=True)

    def restart_after_crash(self, name, where):
        return 0, self.in_process(name, where)

    def test_a_crash_between_response_and_commit_costs_nothing_detached(self):
        # The fault-window matrix's `after_response` row: in-process it costs a `retry` marker and a
        # second call (the response died with the process); detached, the restart commits the
        # worker's row with no marker and no call.
        where = self.provider("r")
        (self.root / "r").mkdir(exist_ok=True)
        self.assertEqual(self.crash_at("r", where, "after_response"), "E_EFFECT_UNCERTAIN")
        self.assertEqual(len(self.calls(where)), 1)
        code, body = self.restart_after_crash("r", where)
        self.assertEqual(code, 0, body)
        self.assertEqual(body["result"], "answer:hello")
        self.assertEqual(len(self.calls(where)), 1, "the restart made no call")
        state = inspect_general(self.root / "r" / "store.sqlite", "r")
        self.assertEqual(state["retries"], [])
        self.assertEqual(len(state["provider_receipts"]), 1)

    def test_a_crash_after_the_intent_before_any_worker_is_retried_at_restart(self):
        # The matrix's `after_intent` row: no worker exists yet, so nothing survives the crash and the
        # restart re-issues the call with a `retry` marker, exactly as in-process.
        where = self.provider("i")
        (self.root / "i").mkdir(exist_ok=True)
        # The reference's hook raises the injected crash itself here (outside the uncertainty wrapper, as
        # in the matrix); the binary exits with the injected code.
        self.assertIn(self.crash_at("i", where, "after_intent"), ("E_EFFECT_UNCERTAIN", "Crashed"))
        self.assertEqual(self.calls(where), [], "no worker was started before the crash")
        code, body = self.restart_after_crash("i", where)
        self.assertEqual(code, 0, body)
        self.assertEqual(len(self.calls(where)), 1)
        state = inspect_general(self.root / "i" / "store.sqlite", "r")
        self.assertEqual([json.loads(r["identity"])["kind"] for r in state["retries"]], ["retry"])
        self.assertEqual(len(state["provider_receipts"]), 1)

    def test_a_relative_store_path_still_reaches_the_worker(self):
        # Live run-002 (2026-11-05): the eval hands the runtime a repo-relative --store; the worker
        # runs in the calls directory and was handed that relative path, so it could not read its
        # config (exit 4, no provider call, every attempt uncertain). The directory is absolute now.
        where = self.provider("p")
        code, body = self.run_program("p", where, cwd=str(self.root), relative_store=True)
        self.assertEqual(code, 0, body)
        self.assertEqual(body["result"], "answer:hello")
        self.assertEqual(len(self.calls(where)), 1)

    def test_the_option_needs_a_live_provider(self):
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

    def crash_at(self, name, where, window):
        config = self.root / name / "fault.json"
        config.write_text(json.dumps({"phase": window, "exit_code": 77}))
        proc = subprocess.run(self.argv(name, "--fault-config", str(config)), capture_output=True, text=True, env=self.env, timeout=60)
        return "E_EFFECT_UNCERTAIN" if proc.returncode == 77 else proc.stdout[-200:]

    def restart_after_crash(self, name, where):
        return self.run_program(name, where)

    def argv(self, name, *extra, provider="generic_cli", timeout=5):
        where = self.root / name
        fake = next((p for p in (where / "bin", ) if (p / "primordial-provider").exists()), None)
        executable = ["--provider-executable", str(fake / "primordial-provider")] if fake and provider == "generic_cli" else []
        return [str(self.binary), "--lock", str(self.root / "p.lock"), *self.common(name, provider, timeout), *executable, *extra]


if __name__ == "__main__":
    unittest.main()
