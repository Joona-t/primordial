# SPDX-License-Identifier: AGPL-3.0-or-later
"""v1.3 runtime hardening tests (dual-engine: Python reference + Rust AOT):
  (a) SQLite LIKE wildcard elimination (underscore `_` task/module retry isolation & `foreign_` prefix)
  (b) OS kernel flock lease immunity against PID reuse in `holder_alive` and detached call workers
  (c) Authoritative foreign provider reconciliation (`reconcile_foreign` / `--foreign-adapter`)
"""
import fcntl
import json
import os
from pathlib import Path
import shutil
import signal
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time
import unittest

LANGUAGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LANGUAGE))

from eval import shim  # noqa: E402
from primordial.capabilities import Capabilities  # noqa: E402
from primordial.concurrency import Budget  # noqa: E402
from primordial.frontend import Diagnostic  # noqa: E402
from primordial.general import check_source, load  # noqa: E402
from primordial.general_runtime import (  # noqa: E402
    DurableHost,
    GeneralStore,
    execute_general,
    holder_alive,
    inspect_general,
    reconcile,
    runtime_intrinsics,
    verify_operator_attestation,
)
from primordial.interop import Registry  # noqa: E402
from primordial.lockfile import build_lock, write_lock  # noqa: E402
from primordial.native_backend import compile_program  # noqa: E402
from primordial.providers import OfflineProvider, ProviderResult  # noqa: E402
from primordial.runtime import canonical, digest  # noqa: E402


UNDERSCORE_SOURCE = """module mod_1;

task task_1(q: Text) -> Outcome<I64> effects [store.write, store.read, model.call] {
  return derive_i64(remember(q));
}
"""

DERIVE_SOURCE = """module main;

task main(q: Text) -> Text effects [store.write, store.read, model.call] {
  return artifact_text(derive(remember(q)));
}
"""

FOREIGN_SOURCE = """module main;

task main(item: Text) -> I64 effects [foreign.call] {
  return foreign_charge(item);
}
"""


class ScriptedProvider(OfflineProvider):
    identity = "v13-scripted-provider-v1"

    def __init__(self, answers):
        self.answers = list(answers)
        self.calls = 0

    def derive(self, text, *, cancellation=None, budget=None, schema=None):
        if budget:
            budget.check(cancellation)
        self.calls += 1
        val = self.answers.pop(0)
        return ProviderResult(val, {"fixture": True})


def _make_executable(path: Path, body: str) -> Path:
    path.write_text(body, encoding="utf-8")
    path.chmod(0o700)
    return path


def _kill_proc(proc):
    if proc.poll() is None:
        proc.kill()
        proc.wait(timeout=5)
    for stream in (proc.stdout, proc.stderr, proc.stdin):
        if stream is not None and not stream.closed:
            stream.close()


def _spawn_flock_holder(lock_path: Path):
    """Spawn a subprocess holding LOCK_EX on lock_path; print READY once acquired."""
    code = (
        "import fcntl, os, sys, time\n"
        "fd = os.open(sys.argv[1], os.O_CREAT | os.O_RDWR, 0o600)\n"
        "fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)\n"
        "sys.stdout.write('READY\\n')\n"
        "sys.stdout.flush()\n"
        "time.sleep(60)\n"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", code, str(lock_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    line = proc.stdout.readline().strip()
    if line != "READY":
        err = proc.stderr.read()
        _kill_proc(proc)
        raise RuntimeError(f"flock holder failed to start: {line!r} {err!r}")
    return proc


class V13HardeningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.has_cargo = shutil.which("cargo") is not None
        cls.build_tmp = tempfile.TemporaryDirectory(prefix="primordial-v13-build-")
        cls.build_root = Path(cls.build_tmp.name)
        cls.env = dict(os.environ, PYTHONPATH=str(LANGUAGE))

    @classmethod
    def tearDownClass(cls):
        cls.build_tmp.cleanup()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="primordial-v13-")
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _compile_native(self, name, source, *, registry_path=None):
        if not self.has_cargo:
            self.skipTest("cargo not installed")
        if registry_path is None:
            work = self.build_root / name
            if (work / name).is_file() and (work / f"{name}.lock").is_file():
                return work / name, work / f"{name}.lock"
        else:
            work = self.root / f"build-{name}"
        work.mkdir(parents=True, exist_ok=True)
        src = work / f"{name}.prm"
        src.write_text(source, encoding="utf-8")
        binary = work / name
        lock = work / f"{name}.lock"
        for cmd, out in (("compile", binary), ("lock", lock)):
            argv = [
                sys.executable, "-m", "primordial", cmd, str(src),
                "--root", str(work), "--output", str(out), "--json",
            ]
            if registry_path is not None:
                argv += ["--foreign-registry", str(registry_path)]
            proc = subprocess.run(argv, capture_output=True, text=True, env=self.env, timeout=300)
            self.assertEqual(proc.returncode, 0, f"{cmd} {name}: {proc.stdout}{proc.stderr}")
        return binary, lock

    # ------------------------------------------------------------------
    # (a) SQLite LIKE wildcard bugs
    # ------------------------------------------------------------------

    def test_underscore_task_retry_isolation_python_and_native(self):
        """Underscore `_` in module/task address must NOT match sibling addresses via SQLite LIKE."""
        # --- Python engine: both _journal_marker (invalid-answer) AND _derive crash-restart isolation ---
        program = check_source(UNDERSCORE_SOURCE, intrinsics=runtime_intrinsics())
        caps = Capabilities.unrestricted_names(["store.write", "store.read", "model.call"])
        py_db = self.root / "underscore-py.sqlite"

        # First trigger an uncertain intent at `entry:mod_1::task_1/mod_1:<off>:0` so we know its exact address.
        def crash_after_intent(phase, address):
            if phase == "after_intent":
                raise RuntimeError("crash after intent")

        with self.assertRaises(RuntimeError):
            execute_general(
                program, {"q": "calc"}, py_db, "u1", caps,
                entry="task_1", adapter=ScriptedProvider(["10"]), fault=crash_after_intent,
            )

        state0 = inspect_general(py_db, "u1")
        self.assertEqual(len(state0["intents"]), 1)
        addr = state0["intents"][0]["address"]
        self.assertIn("mod_1", addr)
        self.assertIn("task_1", addr)
        # Sibling retry marker differs ONLY at the `_` characters (`modA1`, `taskA1`), with a LIVE holder!
        # Under buggy `address LIKE ?`, `addr + '/retry/%'` matches `sibling_retry` and sees a LIVE holder!
        sibling_base = addr.replace("_", "A")
        sibling_retry = sibling_base + "/retry/2"
        live_lock = self.root / "sibling-live.lock"
        holder_proc = _spawn_flock_holder(live_lock)
        try:
            conn = sqlite3.connect(py_db)
            sibling_marker = {
                "kind": "invalid-answer",
                "of": sibling_base,
                "attempt": 2,
                "holder": {"pid": holder_proc.pid, "token": "live-sibling", "lock_file": str(live_lock)},
                "reason": "not a single integer",
            }
            conn.execute("INSERT INTO g_intents VALUES (?,?,?)", ("u1", sibling_retry, canonical(sibling_marker)))
            conn.commit()
            conn.close()

            # Restart with 1 invalid answer then valid answer "20":
            # 1) reserve() must NOT see sibling_retry's live holder (must NOT fail E_EFFECT_UNCERTAIN)
            # 2) reserve() must insert `<addr>/retry/2` (attempt 2, NOT 3!)
            # 3) _journal_marker() for invalid answer must insert `<addr>/retry/3` (attempt 3, NOT 4!)
            res = execute_general(
                program, {"q": "calc"}, py_db, "u1", caps,
                entry="task_1", adapter=ScriptedProvider(["not-an-int", "20"]),
            )
            self.assertEqual(res["status"], "complete")
            self.assertEqual(res["result"]["values"], [20])
            state1 = inspect_general(py_db, "u1")
            own_retries = sorted(
                (r["address"], json.loads(r["identity"])["attempt"])
                for r in state1["retries"]
                if r["address"].startswith(addr + "/retry/")
            )
            self.assertEqual(own_retries, [(addr + "/retry/2", 2), (addr + "/retry/3", 3)], state1["retries"])

            # --- Rust AOT engine: exact same underscore isolation test ---
            binary, lock = self._compile_native("underscore_iso", UNDERSCORE_SOURCE)
            nat_dir = self.root / "nat-underscore"
            nat_dir.mkdir()
            nat_db = nat_dir / "store.sqlite"
            bin_shim = shim.generate(
                nat_dir / "shim", mode="stub", fault_call=0, crash_call=0,
                answers=["not-an-int", "20"],
            )
            fault_cfg = nat_dir / "fault.json"
            fault_cfg.write_text(json.dumps({"phase": "after_intent", "exit_code": 42}), encoding="utf-8")
            base_argv = [
                str(binary), "--lock", str(lock), "--entry", "task_1",
                "--store", str(nat_db), "--run-id", "u1",
                "--allow", "store.read,store.write,model.call",
                "--inputs", json.dumps({"q": "calc"}),
                "--provider", "generic_cli", "--provider-executable", str(bin_shim), "--json",
            ]
            crashed = subprocess.run(
                base_argv + ["--fault-config", str(fault_cfg)],
                capture_output=True, text=True, env=self.env, timeout=120,
            )
            self.assertEqual(crashed.returncode, 42, crashed.stdout + crashed.stderr)
            nat_addr = inspect_general(nat_db, "u1")["intents"][0]["address"]
            self.assertEqual(nat_addr, addr)
            conn = sqlite3.connect(nat_db)
            conn.execute("INSERT INTO g_intents VALUES (?,?,?)", ("u1", sibling_retry, canonical(sibling_marker)))
            conn.commit()
            conn.close()

            proc = subprocess.run(base_argv, capture_output=True, text=True, env=self.env, timeout=120)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            body = json.loads(proc.stdout)
            self.assertEqual(body["result"]["values"], [20])
            nat_state = inspect_general(nat_db, "u1")
            nat_own_retries = sorted(
                (r["address"], json.loads(r["identity"])["attempt"])
                for r in nat_state["retries"]
                if r["address"].startswith(nat_addr + "/retry/")
            )
            self.assertEqual(
                nat_own_retries,
                [(nat_addr + "/retry/2", 2), (nat_addr + "/retry/3", 3)],
                nat_state["retries"],
            )
        finally:
            _kill_proc(holder_proc)

    def test_foreign_op_prefix_ignores_wildcard_matches_python_and_native(self):
        """`substr(op, 1, 8) = 'foreign_'` must not match an op like `foreignXfake`."""
        ep_script = _make_executable(
            self.root / "ep_prefix.py",
            "#!/usr/bin/env python3\nimport json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({'value': 7}))\n",
        )
        reg_dict = {
            "abi": "primordial-foreign-1",
            "registry": "primordial-registry-2",
            "entries": [{
                "name": "foreign_charge",
                "params": ["Text"],
                "result": "I64",
                "revision": "v1",
                "transport": "python",
                "argv": [sys.executable, str(ep_script)],
            }],
        }
        reg_path = self.root / "reg_prefix.json"
        reg_path.write_text(json.dumps(reg_dict), encoding="utf-8")
        reg = Registry(reg_dict["entries"], version=2)
        prog = check_source(FOREIGN_SOURCE, intrinsics=runtime_intrinsics(reg))
        caps = Capabilities({"foreign.call": ["foreign_charge"]})

        # Python: run once, inject a non-foreign event with op='foreignXfake', verify replay does NOT fail E_JOURNAL/KeyError.
        py_db = self.root / "prefix-py.sqlite"
        res = execute_general(prog, {"item": "a"}, py_db, "p1", caps, foreign_registry=reg)
        self.assertEqual(res["result"], 7)
        conn = sqlite3.connect(py_db)
        conn.execute(
            "INSERT INTO g_events VALUES (?,?,?,?,?)",
            ("p1", "synthetic:non-foreign", "foreignXfake", "0" * 64, '"not-in-registry"'),
        )
        conn.commit()
        conn.close()
        res_again = execute_general(prog, {"item": "a"}, py_db, "p1", caps, foreign_registry=reg)
        self.assertEqual(res_again["result"], 7)

        # Rust AOT: same check!
        binary, lock = self._compile_native("foreign_prefix", FOREIGN_SOURCE, registry_path=reg_path)
        nat_db = self.root / "prefix-nat.sqlite"
        argv = [
            str(binary), "--lock", str(lock), "--foreign-registry", str(reg_path),
            "--store", str(nat_db), "--run-id", "p1", "--allow", "foreign.call",
            "--inputs", json.dumps({"item": "a"}), "--json",
        ]
        p1 = subprocess.run(argv, capture_output=True, text=True, env=self.env, timeout=120)
        self.assertEqual(p1.returncode, 0, p1.stdout + p1.stderr)
        conn = sqlite3.connect(nat_db)
        conn.execute(
            "INSERT INTO g_events VALUES (?,?,?,?,?)",
            ("p1", "synthetic:non-foreign", "foreignXfake", "0" * 64, '"not-in-registry"'),
        )
        conn.commit()
        conn.close()
        p2 = subprocess.run(argv, capture_output=True, text=True, env=self.env, timeout=120)
        self.assertEqual(p2.returncode, 0, p2.stdout + p2.stderr)
        self.assertEqual(json.loads(p2.stdout)["result"], 7)

    # ------------------------------------------------------------------
    # (b) PID-reuse flock immunity in holder_alive & durable hosts
    # ------------------------------------------------------------------

    def test_holder_alive_flock_semantics_and_legacy_fallback(self):
        """Unit test holder_alive: live PID + unlocked lock_file -> False; held flock -> True -> SIGKILL -> False."""
        # Invalid/malformed/overflow PID guards must remain True (test_typed_derive.py:157).
        for bad in (None, {}, {"pid": -1, "token": "t"}, {"pid": True, "token": "t"},
                    {"pid": 2**31, "token": "t"}, {"pid": 2**31, "token": "t", "lock_file": "/nonexistent"},
                    {"pid": os.getpid(), "token": "t", "lock_file": ""},
                    {"pid": os.getpid(), "token": "t", "lock_file": 123}):
            self.assertTrue(holder_alive(bad), f"malformed holder must stay alive: {bad!r}")

        # Live PID (current process AND another live sleep process) + unlocked lock_file -> False!
        unlocked = self.root / "unlocked.lock"
        unlocked.write_bytes(b"")
        unlocked.chmod(0o600)
        sleeper = subprocess.Popen(["sleep", "30"])
        try:
            self.assertFalse(
                holder_alive({"pid": sleeper.pid, "token": "recycled-1", "lock_file": str(unlocked)}),
                "Recycled live PID with unlocked lock_file must be False",
            )
            self.assertFalse(
                holder_alive({"pid": os.getpid(), "token": "recycled-self", "lock_file": str(unlocked)}),
                "Current process PID with unknown token and unlocked lock_file must be False",
            )
            # Missing lock_file (ENOENT) with live PID MUST fail closed (True) to block
            # single-file `.lock` unlink bypasses; once the process exits it becomes False.
            self.assertTrue(
                holder_alive({"pid": sleeper.pid, "token": "gone", "lock_file": str(self.root / "no-such.lock")}),
            )
            # Legacy holder WITHOUT lock_file falls back to kill(pid, 0).
            self.assertTrue(holder_alive({"pid": sleeper.pid, "token": "legacy"}))
        finally:
            sleeper.kill()
            sleeper.wait()
        self.assertFalse(
            holder_alive({"pid": sleeper.pid, "token": "gone", "lock_file": str(self.root / "no-such.lock")}),
        )
        self.assertFalse(holder_alive({"pid": sleeper.pid, "token": "legacy"}))

        # Live subprocess holding flock -> True; after SIGKILL -> False!
        held_path = self.root / "held.lock"
        proc = _spawn_flock_holder(held_path)
        try:
            holder = {"pid": proc.pid, "token": "active-sub", "lock_file": str(held_path)}
            self.assertTrue(holder_alive(holder), "Subprocess holding flock must be alive")
            os.kill(proc.pid, signal.SIGKILL)
            proc.wait(timeout=5)
            self.assertFalse(holder_alive(holder), "After SIGKILL kernel releases flock -> dead")
            # Even if PID is replaced by a live process PID, unlocked lock_file is STILL False!
            holder_reused = {"pid": os.getpid(), "token": "active-sub", "lock_file": str(held_path)}
            self.assertFalse(holder_alive(holder_reused))
        finally:
            _kill_proc(proc)

    def test_pid_reuse_flock_recovery_python_and_native(self):
        """End-to-end PID-reuse recovery on BOTH Python and Rust AOT, plus lock dir/file mode & cleanup."""
        # --- Python engine ---
        py_dir = self.root / "pid-py"
        py_dir.mkdir()
        py_db = py_dir / "store.sqlite"
        prog = check_source(DERIVE_SOURCE, intrinsics=runtime_intrinsics())
        caps = Capabilities.unrestricted_names(["store.write", "store.read", "model.call"])

        observed_lock = {}

        def check_lock_and_crash(phase, address):
            if phase == "after_intent":
                locks_dir = py_dir / ".primordial_locks"
                self.assertTrue(locks_dir.is_dir())
                self.assertEqual(stat.S_IMODE(locks_dir.stat().st_mode), 0o700)
                files = list(locks_dir.glob("*.lock"))
                self.assertEqual(len(files), 1, files)
                self.assertEqual(stat.S_IMODE(files[0].stat().st_mode), 0o600)
                observed_lock["path"] = files[0]
                raise RuntimeError("crash after intent")

        with self.assertRaises(RuntimeError):
            execute_general(prog, {"q": "hello"}, py_db, "pid1", caps, adapter=ScriptedProvider(["ok"]), fault=check_lock_and_crash)
        # Clean close() in execute_general's finally must unlink the lock file!
        self.assertFalse(observed_lock["path"].exists(), "Clean close() must unlink lock file")

        # Inspect intent holder JSON: must record lock_file.
        conn = sqlite3.connect(py_db)
        addr, raw_intent = conn.execute("SELECT address, identity FROM g_intents WHERE run='pid1'").fetchone()
        intent = json.loads(raw_intent)
        self.assertIn("lock_file", intent["holder"])
        lock_file = Path(intent["holder"]["lock_file"])
        # Simulate SIGKILL leaving an unlocked lock_file on disk + OS recycling PID to a live sleeper process.
        lock_file.write_bytes(b"")
        lock_file.chmod(0o600)
        sleeper = subprocess.Popen(["sleep", "30"])
        try:
            intent["holder"]["pid"] = sleeper.pid
            conn.execute("UPDATE g_intents SET identity=? WHERE run='pid1' AND address=?", (canonical(intent), addr))
            conn.commit()
            conn.close()

            # 1) While a live subprocess holds flock on lock_file, restart MUST refuse with E_EFFECT_UNCERTAIN.
            holder_proc = _spawn_flock_holder(lock_file)
            try:
                with self.assertRaises(Diagnostic) as blocked:
                    execute_general(prog, {"q": "hello"}, py_db, "pid1", caps, adapter=ScriptedProvider(["should-not-run"]))
                self.assertEqual(blocked.exception.code, "E_EFFECT_UNCERTAIN")
                os.kill(holder_proc.pid, signal.SIGKILL)
                holder_proc.wait(timeout=5)
            finally:
                _kill_proc(holder_proc)

            # 2) Now flock is released while sleeper.pid is STILL alive (PID reuse!): restart MUST retry & succeed!
            res = execute_general(prog, {"q": "hello"}, py_db, "pid1", caps, adapter=ScriptedProvider(["recovered-py"]))
            self.assertEqual(res["status"], "complete")
            self.assertEqual(res["result"], "recovered-py")
        finally:
            sleeper.kill()
            sleeper.wait()

        # --- Rust AOT engine ---
        binary, lock = self._compile_native("derive_v13", DERIVE_SOURCE)
        nat_dir = self.root / "pid-nat"
        nat_dir.mkdir()
        nat_db = nat_dir / "store.sqlite"
        fault_cfg = nat_dir / "fault.json"
        fault_cfg.write_text(json.dumps({"phase": "after_intent", "exit_code": 42}), encoding="utf-8")
        base_argv = [
            str(binary), "--lock", str(lock), "--store", str(nat_db), "--run-id", "pid1",
            "--allow", "store.read,store.write,model.call",
            "--inputs", json.dumps({"q": "hello"}), "--json",
        ]
        # Fault calls std::process::exit(42) -> kernel releases flock, lock file stays on disk!
        crashed = subprocess.run(base_argv + ["--fault-config", str(fault_cfg)], capture_output=True, text=True, env=self.env, timeout=120)
        self.assertEqual(crashed.returncode, 42, crashed.stdout + crashed.stderr)

        conn = sqlite3.connect(nat_db)
        addr, raw_intent = conn.execute("SELECT address, identity FROM g_intents WHERE run='pid1'").fetchone()
        intent = json.loads(raw_intent)
        self.assertIn("lock_file", intent["holder"])
        nat_lock_file = Path(intent["holder"]["lock_file"])
        self.assertTrue(nat_lock_file.exists(), "Crash via process::exit leaves stale unlocked lock file on disk")
        self.assertEqual(stat.S_IMODE(nat_lock_file.parent.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(nat_lock_file.stat().st_mode), 0o600)

        sleeper2 = subprocess.Popen(["sleep", "30"])
        try:
            intent["holder"]["pid"] = sleeper2.pid
            conn.execute("UPDATE g_intents SET identity=? WHERE run='pid1' AND address=?", (canonical(intent), addr))
            conn.commit()
            conn.close()

            # 1) Live subprocess holding flock -> Rust AOT must refuse E_EFFECT_UNCERTAIN.
            holder_proc = _spawn_flock_holder(nat_lock_file)
            try:
                blocked = subprocess.run(base_argv, capture_output=True, text=True, env=self.env, timeout=120)
                self.assertEqual(blocked.returncode, 1, blocked.stdout + blocked.stderr)
                self.assertEqual(json.loads(blocked.stdout)["diagnostic"]["code"], "E_EFFECT_UNCERTAIN")
                os.kill(holder_proc.pid, signal.SIGKILL)
                holder_proc.wait(timeout=5)
            finally:
                _kill_proc(holder_proc)

            # 2) Flock released, sleeper2.pid STILL alive (PID reuse!) -> Rust AOT must recover and complete!
            recovered = subprocess.run(base_argv, capture_output=True, text=True, env=self.env, timeout=120)
            self.assertEqual(recovered.returncode, 0, recovered.stdout + recovered.stderr)
            self.assertEqual(json.loads(recovered.stdout)["status"], "complete")
            # New host's own lock file must have been unlinked on clean close(); only the stale crashed one remains.
            remaining_locks = list((nat_dir / ".primordial_locks").glob("*.lock"))
            self.assertEqual(remaining_locks, [nat_lock_file], remaining_locks)
        finally:
            sleeper2.kill()
            sleeper2.wait()

    # ------------------------------------------------------------------
    # (c) Authoritative Foreign Provider Reconciliation (reconcile_foreign)
    # ------------------------------------------------------------------

    def _make_foreign_fixtures(self, workdir: Path):
        workdir.mkdir(parents=True, exist_ok=True)
        calls_log = workdir / "calls.log"
        endpoint_script = _make_executable(
            workdir / "foreign_charge.py",
            (
                "#!/usr/bin/env python3\n"
                "import json, pathlib, sys\n"
                "req = json.load(sys.stdin)\n"
                f"log = pathlib.Path({json.dumps(str(calls_log))})\n"
                "with log.open('a', encoding='utf-8') as f:\n"
                "    f.write(json.dumps(req['arguments']) + '\\n')\n"
                "print(json.dumps({'value': 4200}))\n"
            ),
        )
        reg_dict = {
            "abi": "primordial-foreign-1",
            "registry": "primordial-registry-2",
            "entries": [{
                "name": "foreign_charge",
                "params": ["Text"],
                "result": "I64",
                "revision": "charge-v1",
                "transport": "python",
                "argv": [sys.executable, str(endpoint_script)],
            }],
        }
        reg_path = workdir / "registry.json"
        reg_path.write_text(json.dumps(reg_dict), encoding="utf-8")

        def write_adapter(name: str, mode: str) -> Path:
            script = (
                "#!/usr/bin/env python3\n"
                "import json, sys\n"
                "req = json.load(sys.stdin)\n"
                "intent = req['intent']\n"
                f"mode = {json.dumps(mode)}\n"
                "if mode == 'not_committed':\n"
                "    out = {'status': 'not_committed', 'receipt_id': 'nc-1', 'authority': 'stripe-sim', 'evidence': {'found': False}}\n"
                "elif mode == 'bad_hash':\n"
                "    out = {'status': 'committed', 'receipt_id': 'bad-h-1', 'authority': 'stripe-sim', 'evidence': {'tx': 't1'}, 'input_hash': '0'*64, 'result': 4200}\n"
                "elif mode == 'bad_type':\n"
                "    out = {'status': 'committed', 'receipt_id': 'bad-t-1', 'authority': 'stripe-sim', 'evidence': {'tx': 't1'}, 'input_hash': intent['input_hash'], 'result': 'not-an-i64'}\n"
                "elif mode == 'empty_authority':\n"
                "    out = {'status': 'committed', 'receipt_id': 'bad-a-1', 'authority': '   ', 'evidence': {'tx': 't1'}, 'input_hash': intent['input_hash'], 'result': 4200}\n"
                "elif mode == 'committed':\n"
                "    out = {'status': 'committed', 'receipt_id': 'prov-rcpt-' + req['run_id'], 'authority': 'stripe-ledger-v1', 'evidence': {'ledger_tx': 'tx_991', 'idempotency_key': intent['idempotency_key']}, 'input_hash': intent['input_hash'], 'result': 4200}\n"
                "print(json.dumps(out))\n"
            )
            return _make_executable(workdir / f"adapter_{name}.py", script)

        adapters = {
            m: write_adapter(m, m)
            for m in ("not_committed", "bad_hash", "bad_type", "empty_authority", "committed")
        }
        return calls_log, reg_path, reg_dict, adapters

    def _run_json(self, argv):
        proc = subprocess.run(argv, capture_output=True, text=True, env=self.env, timeout=120)
        body = json.loads(proc.stdout) if proc.stdout.strip() else {}
        return proc.returncode, body, proc.stderr

    def test_foreign_provider_reconciliation_python_and_native(self):
        """Full foreign reconciliation lifecycle on BOTH Python CLI and compiled Rust AOT binary."""
        # --- 1. Python engine via CLI ---
        py_dir = self.root / "reconcile-py"
        calls_log, reg_path, reg_dict, adapters = self._make_foreign_fixtures(py_dir)
        src_path = py_dir / "charge.prm"
        src_path.write_text(FOREIGN_SOURCE, encoding="utf-8")
        lock_path = py_dir / "charge.lock"
        code, body, err = self._run_json([
            sys.executable, "-m", "primordial", "lock", str(src_path),
            "--foreign-registry", str(reg_path), "--output", str(lock_path), "--json",
        ])
        self.assertEqual(code, 0, f"{body}{err}")

        py_db = py_dir / "store.sqlite"
        # Trigger uncertain foreign intent by failing output budget after the external call returns!
        code, body, err = self._run_json([
            sys.executable, "-m", "primordial", "run", str(src_path),
            "--lock", str(lock_path), "--foreign-registry", str(reg_path),
            "--allow", "foreign.call", "--store", str(py_db), "--run-id", "pay-py",
            "--inputs", json.dumps({"item": "sku-1"}), "--max-output-bytes", "1", "--json",
        ])
        self.assertEqual(code, 1, body)
        self.assertEqual(body["diagnostic"]["code"], "E_EFFECT_UNCERTAIN")
        self.assertEqual(len(calls_log.read_text().splitlines()), 1, "external call ran exactly once")

        info = inspect_general(py_db, "pay-py")
        self.assertEqual(len(info["uncertain"]), 1)
        addr = info["uncertain"][0]
        intent = json.loads(info["intents"][0]["identity"])

        # Blind --attest MUST still fail E_RECONCILE_UNSUPPORTED!
        attest_receipt = py_dir / "attest.json"
        attest_receipt.write_text(json.dumps({
            "receipt_id": "att-1",
            "intent": intent,
            "text": "4200",
            "evidence": {
                "kind": "operator-observation",
                "authority": "alice",
                "statement": "saw charge",
                "observed_output_sha256": digest("4200"),
            },
        }), encoding="utf-8")
        code, body, _ = self._run_json([
            sys.executable, "-m", "primordial", "reconcile",
            "--store", str(py_db), "--run-id", "pay-py", "--address", addr,
            "--receipt", str(attest_receipt), "--attest", "--json",
        ])
        self.assertEqual(code, 1, body)
        self.assertEqual(body["diagnostic"]["code"], "E_RECONCILE_UNSUPPORTED")

        # Rejection cases: not_committed, bad_hash, bad_type, empty_authority.
        for mode, expected_code in (
            ("not_committed", "E_RECONCILE_NOT_COMMITTED"),
            ("bad_hash", "E_RECEIPT_IDENTITY"),
            ("bad_type", "E_FOREIGN_VALUE"),
            ("empty_authority", "E_RECEIPT_UNVERIFIED"),
        ):
            code, body, err = self._run_json([
                sys.executable, "-m", "primordial", "reconcile",
                "--store", str(py_db), "--run-id", "pay-py", "--address", addr,
                "--foreign-adapter", str(adapters[mode]),
                "--foreign-registry", str(reg_path), "--json",
            ])
            self.assertEqual(code, 1, f"{mode}: {body}{err}")
            self.assertEqual(body["diagnostic"]["code"], expected_code, f"{mode}: {body}")
            self.assertEqual(inspect_general(py_db, "pay-py")["uncertain"], [addr], f"{mode} must not mutate store")

        # Authoritative committed reconciliation!
        code, body, err = self._run_json([
            sys.executable, "-m", "primordial", "reconcile",
            "--store", str(py_db), "--run-id", "pay-py", "--address", addr,
            "--foreign-adapter", str(adapters["committed"]),
            "--foreign-registry", str(reg_path), "--json",
        ])
        self.assertEqual(code, 0, f"{body}{err}")
        self.assertEqual(body["status"], "reconciled")
        self.assertEqual(body["authority_kind"], "foreign-provider-adapter")
        self.assertTrue(body["provider_verified"])
        self.assertEqual(body["result"], 4200)

        # Verify journal tables atomically populated.
        settled = inspect_general(py_db, "pay-py")
        self.assertEqual(settled["uncertain"], [])
        self.assertEqual(settled["provider_uncertain"], [])
        self.assertEqual(len(settled["events"]), 1)
        self.assertEqual(settled["events"][0]["op"], "foreign_charge")
        self.assertEqual(settled["events"][0]["input_hash"], intent["input_hash"])
        self.assertEqual(len(settled["reconciliations"]), 1)
        rec_ev = json.loads(settled["reconciliations"][0]["evidence"])
        self.assertEqual(rec_ev["authority_kind"], "foreign-provider-adapter")
        self.assertTrue(rec_ev["provider_verified"])
        self.assertEqual(len(settled["provider_receipts"]), 1)

        # Re-reconciling the already-settled intent must fail E_RECEIPT_REUSE.
        code, body, _ = self._run_json([
            sys.executable, "-m", "primordial", "reconcile",
            "--store", str(py_db), "--run-id", "pay-py", "--address", addr,
            "--foreign-adapter", str(adapters["committed"]),
            "--foreign-registry", str(reg_path), "--json",
        ])
        self.assertEqual(code, 1, body)
        self.assertEqual(body["diagnostic"]["code"], "E_RECEIPT_REUSE")

        # Restart the Python run -> replays settled result with 0 duplicate external calls!
        code, body, err = self._run_json([
            sys.executable, "-m", "primordial", "run", str(src_path),
            "--foreign-registry", str(reg_path),
            "--allow", "foreign.call", "--store", str(py_db), "--run-id", "pay-py",
            "--inputs", json.dumps({"item": "sku-1"}), "--json",
        ])
        self.assertEqual(code, 0, f"{body}{err}")
        self.assertEqual(body["status"], "complete")
        self.assertEqual(body["result"], 4200)
        self.assertEqual(len(calls_log.read_text().splitlines()), 1, "Python restart must make 0 duplicate foreign calls")

        # --- 2. Rust AOT binary ---
        nat_dir = self.root / "reconcile-nat"
        nat_calls_log, nat_reg_path, _, nat_adapters = self._make_foreign_fixtures(nat_dir)
        binary, nat_lock = self._compile_native("foreign_reconcile", FOREIGN_SOURCE, registry_path=nat_reg_path)
        nat_db = nat_dir / "store.sqlite"

        # Crash after response via --max-output-bytes 1 -> external call ran once, intent uncertain!
        code, body, err = self._run_json([
            str(binary), "--lock", str(nat_lock), "--foreign-registry", str(nat_reg_path),
            "--allow", "foreign.call", "--store", str(nat_db), "--run-id", "pay-nat",
            "--inputs", json.dumps({"item": "sku-2"}), "--max-output-bytes", "1", "--json",
        ])
        self.assertEqual(code, 1, f"{body}{err}")
        self.assertEqual(body["diagnostic"]["code"], "E_EFFECT_UNCERTAIN")
        self.assertEqual(len(nat_calls_log.read_text().splitlines()), 1, "Native external call ran exactly once")

        nat_info = inspect_general(nat_db, "pay-nat")
        self.assertEqual(len(nat_info["uncertain"]), 1)
        nat_addr = nat_info["uncertain"][0]
        nat_intent = json.loads(nat_info["intents"][0]["identity"])

        # Blind --attest on native binary MUST still fail E_RECONCILE_UNSUPPORTED!
        nat_attest = nat_dir / "attest.json"
        nat_attest.write_text(json.dumps({
            "receipt_id": "att-nat-1",
            "intent": nat_intent,
            "text": "4200",
            "evidence": {
                "kind": "operator-observation",
                "authority": "alice",
                "statement": "saw charge",
                "observed_output_sha256": digest("4200"),
            },
        }), encoding="utf-8")
        code, body, _ = self._run_json([
            str(binary), "reconcile",
            "--store", str(nat_db), "--run-id", "pay-nat", "--address", nat_addr,
            "--receipt", str(nat_attest), "--attest", "--json",
        ])
        self.assertEqual(code, 1, body)
        self.assertEqual(body["diagnostic"]["code"], "E_RECONCILE_UNSUPPORTED")

        # Native rejection cases: not_committed, bad_hash, bad_type, empty_authority.
        for mode, expected_code in (
            ("not_committed", "E_RECONCILE_NOT_COMMITTED"),
            ("bad_hash", "E_RECEIPT_IDENTITY"),
            ("bad_type", "E_FOREIGN_VALUE"),
            ("empty_authority", "E_RECEIPT_UNVERIFIED"),
        ):
            code, body, err = self._run_json([
                str(binary), "reconcile",
                "--store", str(nat_db), "--run-id", "pay-nat", "--address", nat_addr,
                "--foreign-adapter", str(nat_adapters[mode]),
                "--foreign-registry", str(nat_reg_path), "--json",
            ])
            self.assertEqual(code, 1, f"native {mode}: {body}{err}")
            self.assertEqual(body["diagnostic"]["code"], expected_code, f"native {mode}: {body}")
            self.assertEqual(inspect_general(nat_db, "pay-nat")["uncertain"], [nat_addr])

        # Native authoritative committed reconciliation!
        code, body, err = self._run_json([
            str(binary), "reconcile",
            "--store", str(nat_db), "--run-id", "pay-nat", "--address", nat_addr,
            "--foreign-adapter", str(nat_adapters["committed"]),
            "--foreign-registry", str(nat_reg_path), "--json",
        ])
        self.assertEqual(code, 0, f"{body}{err}")
        self.assertEqual(body["status"], "reconciled")
        self.assertEqual(body["authority_kind"], "foreign-provider-adapter")
        self.assertTrue(body["provider_verified"])
        self.assertEqual(body["result"], 4200)

        nat_settled = inspect_general(nat_db, "pay-nat")
        self.assertEqual(nat_settled["uncertain"], [])
        self.assertEqual(nat_settled["provider_uncertain"], [])
        self.assertEqual(len(nat_settled["events"]), 1)
        self.assertEqual(nat_settled["events"][0]["op"], "foreign_charge")
        self.assertEqual(nat_settled["events"][0]["input_hash"], nat_intent["input_hash"])
        self.assertEqual(len(nat_settled["reconciliations"]), 1)
        nat_rec_ev = json.loads(nat_settled["reconciliations"][0]["evidence"])
        self.assertEqual(nat_rec_ev["authority_kind"], "foreign-provider-adapter")
        self.assertTrue(nat_rec_ev["provider_verified"])
        self.assertEqual(len(nat_settled["provider_receipts"]), 1)

        # Native restart -> replays settled result with 0 duplicate external calls!
        code, body, err = self._run_json([
            str(binary), "--foreign-registry", str(nat_reg_path),
            "--allow", "foreign.call", "--store", str(nat_db), "--run-id", "pay-nat",
            "--inputs", json.dumps({"item": "sku-2"}), "--json",
        ])
        self.assertEqual(code, 0, f"{body}{err}")
        self.assertEqual(body["status"], "complete")
        self.assertEqual(body["result"], 4200)
        self.assertEqual(len(nat_calls_log.read_text().splitlines()), 1, "Native restart must make 0 duplicate foreign calls")

        # Cross-run receipt_id reuse must be rejected (E_RECEIPT_REUSE) and cross-engine
        # reconciliation (Rust AOT crash -> Python reconcile -> Rust AOT resume) must work cleanly!
        code, body, err = self._run_json([
            str(binary), "--lock", str(nat_lock), "--foreign-registry", str(nat_reg_path),
            "--allow", "foreign.call", "--store", str(nat_db), "--run-id", "pay-cross",
            "--inputs", json.dumps({"item": "sku-3"}), "--max-output-bytes", "1", "--json",
        ])
        self.assertEqual(code, 1, f"{body}{err}")
        self.assertEqual(body["diagnostic"]["code"], "E_EFFECT_UNCERTAIN")
        self.assertEqual(len(nat_calls_log.read_text().splitlines()), 2)
        cross_addr = inspect_general(nat_db, "pay-cross")["uncertain"][0]
        # Reuse pay-nat's receipt_id -> MUST fail E_RECEIPT_REUSE!
        dup_adapter = _make_executable(
            nat_dir / "adapter_dup.py",
            (
                "#!/usr/bin/env python3\n"
                "import json, sys\n"
                "req = json.load(sys.stdin)\n"
                "print(json.dumps({'status': 'committed', 'receipt_id': 'prov-rcpt-pay-nat', "
                "'authority': 'stripe-ledger-v1', 'evidence': {'dup': True}, "
                "'input_hash': req['intent']['input_hash'], 'result': 4200}))\n"
            ),
        )
        code, body, _ = self._run_json([
            str(binary), "reconcile",
            "--store", str(nat_db), "--run-id", "pay-cross", "--address", cross_addr,
            "--foreign-adapter", str(dup_adapter),
            "--foreign-registry", str(nat_reg_path), "--json",
        ])
        self.assertEqual(code, 1, body)
        self.assertEqual(body["diagnostic"]["code"], "E_RECEIPT_REUSE")

        # Now reconcile the Rust-created intent via Python CLI, and resume in Rust AOT with 0 dupes!
        code, body, err = self._run_json([
            sys.executable, "-m", "primordial", "reconcile",
            "--store", str(nat_db), "--run-id", "pay-cross", "--address", cross_addr,
            "--foreign-adapter", str(nat_adapters["committed"]),
            "--foreign-registry", str(nat_reg_path), "--json",
        ])
        self.assertEqual(code, 0, f"{body}{err}")
        self.assertEqual(body["status"], "reconciled")
        code, body, err = self._run_json([
            str(binary), "--foreign-registry", str(nat_reg_path),
            "--allow", "foreign.call", "--store", str(nat_db), "--run-id", "pay-cross",
            "--inputs", json.dumps({"item": "sku-3"}), "--json",
        ])
        self.assertEqual(code, 0, f"{body}{err}")
        self.assertEqual(body["result"], 4200)
        self.assertEqual(len(nat_calls_log.read_text().splitlines()), 2, "Cross-engine resume must make 0 duplicate calls")

    def test_detached_callworker_flock_lease_python_and_native(self):
        """Detached callworkers (Python & Rust) acquire flock leases in .primordial_locks and unlink on exit."""
        binary, lock = self._compile_native("derive_v13", DERIVE_SOURCE)
        for engine in ("python", "native"):
            with self.subTest(engine=engine):
                d = self.root / f"det-{engine}"
                d.mkdir()
                db = d / "store.sqlite"
                bin_shim = shim.generate(d / "shim", mode="stub", fault_call=0, crash_call=0, answers=["detached-ok"])
                if engine == "python":
                    src = d / "p.prm"
                    src.write_text(DERIVE_SOURCE, encoding="utf-8")
                    py_lock = d / "p.lock"
                    code, body, err = self._run_json([
                        sys.executable, "-m", "primordial", "lock", str(src), "--output", str(py_lock), "--json",
                    ])
                    self.assertEqual(code, 0, f"{body}{err}")
                    argv = [
                        sys.executable, "-m", "primordial", "run", str(src),
                        "--lock", str(py_lock), "--store", str(db), "--run-id", "d1",
                        "--allow", "store.read,store.write,model.call",
                        "--inputs", json.dumps({"q": "hi"}),
                        "--provider", "generic_cli", "--provider-executable", str(bin_shim),
                        "--detached-calls", "--timeout", "10", "--json",
                    ]
                else:
                    argv = [
                        str(binary), "--lock", str(lock), "--store", str(db), "--run-id", "d1",
                        "--allow", "store.read,store.write,model.call",
                        "--inputs", json.dumps({"q": "hi"}),
                        "--provider", "generic_cli", "--provider-executable", str(bin_shim),
                        "--detached-calls", "--timeout", "10", "--json",
                    ]
                code, body, err = self._run_json(argv)
                self.assertEqual(code, 0, f"{engine}: {body}{err}")
                self.assertEqual(body["result"], "detached-ok")
                # Check call_results holder JSON recorded lock_file under <store_parent>/.primordial_locks
                res_db = sqlite3.connect(d / "store.sqlite.calls" / "results.sqlite")
                try:
                    raw_row = res_db.execute("SELECT body FROM call_results").fetchone()[0]
                finally:
                    res_db.close()
                row = json.loads(raw_row)
                self.assertIn("lock_file", row["holder"])
                lock_path = Path(row["holder"]["lock_file"])
                self.assertEqual(lock_path.parent.resolve(), (d / ".primordial_locks").resolve())
                # Both host and callworker exited cleanly -> zero leftover lock files!
                self.assertEqual(list((d / ".primordial_locks").glob("*.lock")), [])


if __name__ == "__main__":
    unittest.main()
