# SPDX-License-Identifier: AGPL-3.0-or-later
"""The fault-window matrix of test_fault_windows.py run against the compiled binary (B3, second
half): the same programs, compiled; the same phases, injected with `--fault-config`; the same
restart and replay; provider calls counted by the eval shim in stub mode (`--provider claude
--provider-executable <shim>`), foreign calls by the interop fixture's marker file.

Since the retry port (decision sheet C5, 2026-11-04) every row must match the reference table;
DIVERGENCE is kept as the place to document any future difference and must stay empty.
Skipped when cargo is unavailable; the compile uses the shared target like the other native tests.
"""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

LANGUAGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LANGUAGE))
sys.path.insert(0, str(LANGUAGE / "tests"))

from eval import shim  # noqa: E402
from primordial.general_runtime import inspect_general  # noqa: E402
from test_fault_windows import FOREIGN_FIXTURE, PROGRAMS, REFERENCE_ONLY, SKIPPED, expected, family, rows  # noqa: E402

# Stub-shim answers replace the reference adapter's upper-casing.
NATIVE_EXPECT = {"derive": "stub: hi", "derive_try": "stub: try", "derive_on": "stub: hi", "derive_try_on": "stub: try", "spawn_derive": "stub: s", "await_derive": "stub: w"}  # typed ops: the stub echoes the first line, so the reference's expectation holds

# The binary carries the retry since 2026-11-04: no semantics row may differ from the reference
# table. DIVERGENCE stays empty. INJECTION differs for one row: the reference raises the
# after_response fault inside the child, which await_derive catches as a terminal Err; the binary
# exits the process at that phase, so the restart finds a dead holder and retries, as it would
# after a real kill. Both engines are terminal on a child's provider fault.
DIVERGENCE = {}
INJECTION = {("spawn_derive", "after_response"): {"restart": "complete", "calls": 2}}
EXIT = 70


def cli_result(proc):
    try:
        body = json.loads(proc.stdout)
    except ValueError:
        return ("exit", proc.returncode, proc.stdout[-200:] + proc.stderr[-200:])
    if "error" in body:
        return ("diagnostic", body["error"]["code"])
    if "diagnostic" in body:
        return ("diagnostic", body["diagnostic"]["code"])
    return (body.get("status"), body.get("result"))


@unittest.skipUnless(shutil.which("cargo"), "cargo not installed")
class NativeFaultWindowMatrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="primordial-fault-windows-native-")
        cls.root = Path(cls.tmp.name)
        cls.env = dict(os.environ, PYTHONPATH=str(LANGUAGE))
        cls.binaries, cls.locks = {}, {}
        src = cls.root / "src"
        src.mkdir()
        for op, spec in PROGRAMS.items():
            if op in REFERENCE_ONLY:
                continue
            (src / f"{op}.prm").write_text(spec["source"] + "\n")
        cls.marker = cls.root / "foreign-calls.log"
        cls.registry = cls.root / "registry.json"
        cls.registry.write_text(json.dumps({"abi": "primordial-foreign-1", "registry": "primordial-registry-2", "entries": [{
            "name": "foreign_echo", "params": ["Text"], "result": "Text", "revision": "fault-window-v1", "transport": "python",
            "argv": [sys.executable, str(FOREIGN_FIXTURE), str(cls.marker)], "dependencies": [], "timeout": 10, "max_output": 65536}]}))
        # Binaries are cached across runs by the hash of the program, the runtime crate, the backend
        # module and the registry (RSI pass 3: 17 compiles cost 36 s of every suite run); the cache
        # lives under the toolchains home, never in the repository, and a stale key is simply unused.
        from primordial import native_backend
        runtime = native_backend.runtime_hash(LANGUAGE / "primordial" / "native_src")
        backend = hashlib.sha256((LANGUAGE / "primordial" / "native_backend.py").read_bytes()).hexdigest()
        cache = Path(os.environ.get("PRIMORDIAL_TEST_BINARY_CACHE", Path.home() / ".primordial" / "toolchains" / "test-binary-cache"))
        cache.mkdir(parents=True, exist_ok=True)
        for op, spec in PROGRAMS.items():
            if op in REFERENCE_ONLY:
                continue
            extra = ["--foreign-registry", str(cls.registry)] if spec.get("foreign") else []
            registry_part = cls.registry.read_text() if spec.get("foreign") else ""
            key = hashlib.sha256((spec["source"] + runtime + backend + registry_part).encode("utf-8")).hexdigest()
            cached = cache / f"{op}-{key[:16]}"
            if cached.exists():
                shutil.copy2(cached, cls.root / op)
            else:
                compiled = subprocess.run([sys.executable, "-m", "primordial", "compile", str(src / f"{op}.prm"), "--root", str(src),
                                           "--output", str(cls.root / op), "--json", *extra], capture_output=True, text=True, env=cls.env, timeout=600)
                if compiled.returncode:
                    raise AssertionError(f"compile {op}: {compiled.stdout}{compiled.stderr}")
                shutil.copy2(cls.root / op, cached)
            locked = subprocess.run([sys.executable, "-m", "primordial", "lock", str(src / f"{op}.prm"), "--root", str(src),
                                     "--output", str(cls.root / f"{op}.lock"), "--json", *extra], capture_output=True, text=True, env=cls.env)
            if locked.returncode:
                raise AssertionError(f"lock {op}: {locked.stdout}{locked.stderr}")
            cls.binaries[op], cls.locks[op] = cls.root / op, cls.root / f"{op}.lock"

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def caps_file(self, op, where):
        spec = PROGRAMS[op]
        if spec.get("foreign"):
            caps = {"grants": {"foreign.call": ["foreign_echo"]}}
        else:
            caps = {"grants": {e: ["*"] for e in spec["effects"]}}
            if any(e.startswith("mailbox.") for e in spec["effects"]):
                caps["mailboxes"] = {"jobs": 4}
        path = where / "caps.json"
        path.write_text(json.dumps(caps))
        return path

    def run_native(self, op, where, db, run_id, shim_bin, fault=None):
        spec = PROGRAMS[op]
        argv = [str(self.binaries[op]), "--lock", str(self.locks[op]), "--store", str(db), "--run-id", run_id,
                "--capabilities", str(self.caps_file(op, where)), "--inputs", json.dumps({"input": "hello"} if spec.get("foreign") else {}),
                "--provider", "generic_cli", "--provider-executable", str(shim_bin), "--json"]
        if spec.get("foreign"):
            argv += ["--foreign-registry", str(self.registry)]
        if fault:
            path = where / "fault.json"
            path.write_text(json.dumps(fault))
            argv += ["--fault-config", str(path)]
        return subprocess.run(argv, capture_output=True, text=True, env=self.env, timeout=120)

    def address_of(self, op, where, shim_bin):
        db = where / "dry.sqlite"
        proc = self.run_native(op, where, db, "dry", shim_bin)
        outcome = cli_result(proc)
        self.assertEqual(outcome[0], "complete", (op, outcome))
        self.assertEqual(outcome[1], NATIVE_EXPECT.get(op, PROGRAMS[op]["expect"]), (op, outcome))
        events = inspect_general(db, "dry")["events"]
        addresses = [e["address"] for e in events if e["op"] == op]
        self.assertTrue(addresses, (op, [e["op"] for e in events]))
        return addresses[0]

    def test_no_divergence_from_the_reference(self):
        self.assertEqual(DIVERGENCE, {}, "the two engines must agree on every window")

    def test_matrix(self):
        for op, phase, want in rows():
            if op in REFERENCE_ONLY:
                continue
            with self.subTest(op=op, phase=phase):
                self.check_row(op, phase, want)

    def check_row(self, op, phase, want):
        spec = PROGRAMS[op]
        where = self.root / f"{op}-{phase}"
        where.mkdir()
        if self.marker.exists():
            self.marker.unlink()
        kind = "first" if op in ("derive_i64", "derive_bool", "derive_choice") else "text"
        dry_shim = shim.generate(where / "dry-shim", mode="stub", fault_call=0, crash_call=0, stub_kind=kind)
        address = self.address_of(op, where, dry_shim)
        if self.marker.exists():
            self.marker.unlink()
        shim_bin = shim.generate(where / "shim", mode="stub", fault_call=1 if phase == "provider_fault" else 0, crash_call=0, stub_kind=kind)
        db = where / "store.sqlite"
        child = op in ("spawn_derive", "await_derive", "cancel_child") and family(op) == "external"
        target = address + "/child" if child else address
        expect_result = NATIVE_EXPECT.get(op, spec["expect"])
        override = {**INJECTION.get((op, phase), {}), **DIVERGENCE.get((op, phase), {})}
        if (op, phase) in INJECTION:
            want = {k: v for k, v in want.items() if k != "result"}
        # 1. Interrupt.
        fault = None if phase == "provider_fault" else {"phase": phase, "address": target, "exit_code": EXIT}
        first = cli_result(self.run_native(op, where, db, "run", shim_bin, fault=fault))
        if phase == "provider_fault":
            # No process exit is injected: the shim fails the call once and the binary re-issues it
            # in the same process (B2 step 1), so the first run completes.
            self.assertEqual(first, ("complete", expect_result), (op, phase, first))
        elif first[0] == "complete":
            # No hook at this phase for this operation (same rows as the reference: after a local commit).
            self.assertEqual(first, ("complete", want.get("result", expect_result)), (op, phase, first))
        else:
            # The injected exit ends the process whatever the operation; a child cannot catch it.
            self.assertEqual(first[:2], ("exit", EXIT), (op, phase, first))
        # 2. Restart.
        second = cli_result(self.run_native(op, where, db, "run", shim_bin))
        restart = override.get("restart", want["restart"])
        result = override.get("result", want.get("result", expect_result))
        if restart == "complete":
            self.assertEqual(second, ("complete", result), (op, phase, second))
        else:
            self.assertEqual(second, ("diagnostic", restart), (op, phase, second))
        # 3. Invariants and call counts.
        calls = [c for c in shim.read_calls(where / "shim") if c.get("event") != "start"]
        if "calls" in override:
            self.assertEqual(len(calls), override["calls"], (op, phase, [c["event"] for c in calls]))
        elif "adapter_calls" in want and want["adapter_calls"] != "dry" and not spec.get("racy_calls"):
            self.assertEqual(len(calls), want["adapter_calls"], (op, phase, [c["event"] for c in calls]))
        if "endpoint_calls" in want:
            count = self.marker.read_text().count("python-call") if self.marker.exists() else 0
            self.assertEqual(count, want["endpoint_calls"], (op, phase, count))
        con = sqlite3.connect(db)
        try:
            events = con.execute("SELECT address, count(*) FROM g_events WHERE run='run' GROUP BY address").fetchall()
            outbox = con.execute("SELECT count(*) FROM g_outbox WHERE run='run'").fetchone()[0]
            st = con.execute("SELECT key, value, version FROM g_state").fetchall()
            msgs = con.execute("SELECT mailbox, count(*), sum(consumed) FROM g_messages GROUP BY mailbox").fetchall()
        finally:
            con.close()
        self.assertTrue(all(n == 1 for _, n in events), events)
        if not spec.get("racy_calls"):
            kinds = [json.loads(r["identity"])["kind"] for r in inspect_general(db, "run")["retries"]]
            expected_kinds = ["provider-fault"] if phase == "provider_fault" else (["retry"] if phase in ("after_intent", "after_response") and family(op) == "external" else [])
            self.assertEqual(kinds, expected_kinds, (op, phase, kinds))
        if "outbox" in spec:
            self.assertEqual(outbox, spec["outbox"], (op, phase))
        if "state" in spec:
            self.assertEqual(st, [spec["state"]], (op, phase, st))
        if "messages" in spec:
            self.assertEqual([tuple(m) for m in msgs], [spec["messages"]], (op, phase, msgs))
        if restart == "complete":
            before = len([c for c in shim.read_calls(where / "shim") if c.get("event") != "start"])
            third = cli_result(self.run_native(op, where, db, "run", shim_bin))
            self.assertEqual(third, ("complete", result), (op, phase, "replay", third))
            self.assertEqual(len([c for c in shim.read_calls(where / "shim") if c.get("event") != "start"]), before, (op, phase, "replay made a call"))


if __name__ == "__main__":
    unittest.main()
