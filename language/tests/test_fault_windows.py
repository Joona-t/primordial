# SPDX-License-Identifier: AGPL-3.0-or-later
"""Fault-window matrix (design/rsi-2026-11-04.md B3, reference half): every journaled host
operation of the general runtime × every phase the runtime can be interrupted at, generated from
the runtime's own tables, each row run as interrupt-then-restart with the expected journal.

A missing window is a missing row, not a missing idea: the kill-during-a-model-call case that
protocol amendment 1 found by hand on 2026-11-01 is the `derive × after_intent` row here. Run
`python3 -m unittest test_fault_windows` for the assertions; `python3 test_fault_windows.py
--table` prints the matrix as Markdown (design/fault-windows.md is that output).

Phases: `before_commit` (the journal row is written, the transaction has not committed),
`after_commit`, and for external calls `after_intent` (the intent is journaled, the call has not
been made: the journal state of a kill during the call), `after_response` (the provider
answered, the receipt is not committed) and `provider_fault` (the provider failed). The
interruption is an exception raised inside the host in this process; a process kill leaves the
same journal, and the restart's holder-liveness check treats a closed host like a dead process.
"""
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

LANGUAGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LANGUAGE))

from primordial.capabilities import Capabilities  # noqa: E402
from primordial.frontend import Diagnostic  # noqa: E402
from primordial.general import check_source  # noqa: E402
from primordial.general_runtime import SIGNATURES, execute_general, inspect_general, runtime_intrinsics  # noqa: E402
from primordial.interop import Registry  # noqa: E402
from primordial.providers import OfflineProvider, ProviderResult  # noqa: E402

FOREIGN_FIXTURE = LANGUAGE / "tests" / "fixtures" / "interop" / "python_endpoint.py"


UNHOOKED = set()


class Interrupted(RuntimeError):
    """The injected interruption: raised by the fault hook, never caught by the runtime as a
    diagnostic unless the runtime wraps that window (derive's after_response does)."""


class Adapter(OfflineProvider):
    identity = "fault-window-fixture-v1"

    def __init__(self, fail_first=False):
        self.calls = 0
        self.fail_first = fail_first

    def derive(self, text, **kw):
        self.calls += 1
        if self.fail_first and self.calls == 1:
            # What a real adapter raises when the subprocess fails (providers.run_bounded).
            raise Diagnostic("E_PROVIDER_EXIT", "Provider exited with code 1")
        return ProviderResult(text.split("\n", 1)[0].upper(), {"fixture": True})


# One program per operation family; each journals the operation under test exactly once at an
# address the dry run reveals. `expect` is the completed result; `outbox`, `state`, `messages`
# are the end-state invariants after the restart.
PROGRAMS = {
    "remember": dict(source='module main; task main() -> Text effects [store.write, store.read] { let a = remember("x"); return artifact_text(a); }',
                     effects=["store.write", "store.read"], expect="x"),
    "artifact_text": dict(source='module main; task main() -> Text effects [store.write, store.read] { let a = remember("y"); return artifact_text(a); }',
                          effects=["store.write", "store.read"], expect="y"),
    "derive": dict(source='module main; task main() -> Text effects [store.write, store.read, model.call] { let a = remember("hi"); return artifact_text(derive(a)); }',
                   effects=["store.write", "store.read", "model.call"], expect="HI"),
    "derive_try": dict(source='module main; task main() -> Text effects [store.write, store.read, model.call] { let a = remember("try"); return match derive_try(a) { Ok(b) => artifact_text(b), Err(e) => e }; }',
                       effects=["store.write", "store.read", "model.call"], expect="TRY"),
    "derive_on": dict(source='module main; task main() -> Text effects [store.write, store.read, model.call] { let a = remember("hi"); return artifact_text(derive_on("default", a)); }',
                      effects=["store.write", "store.read", "model.call"], expect="HI"),
    "derive_try_on": dict(source='module main; task main() -> Text effects [store.write, store.read, model.call] { let a = remember("try"); return match derive_try_on("default", a) { Ok(b) => artifact_text(b), Err(e) => e }; }',
                          effects=["store.write", "store.read", "model.call"], expect="TRY"),
    "compact": dict(source='module main; task main() -> Text effects [store.write, store.read] { let a = remember("c"); let r = compact(a); return match recover(r) { Ok(b) => artifact_text(b), Err(e) => e }; }',
                    effects=["store.write", "store.read"], expect="c"),
    "compact_summary": dict(source='module main; task main() -> Bool effects [store.write, store.read] { let a = remember("compacted payload"); let s = compact_summary(a, 9); return text_contains(artifact_text(s), "chars=9/17"); }',
                            effects=["store.write", "store.read"], expect=True),
    "recover": dict(source='module main; task main() -> Text effects [store.write, store.read] { let a = remember("r"); let r = compact(a); return match recover(r) { Ok(b) => artifact_text(b), Err(e) => e }; }',
                    effects=["store.write", "store.read"], expect="r"),
    "recovery_state": dict(source='module main; task main() -> State effects [store.write, store.read] { let a = remember("rs"); let r = compact(a); return recovery_state(r); }',
                           effects=["store.write", "store.read"],
                           expect={"$type": "State", "fields": {
                               "knowledge": {"$type": "Knowledge", "tag": "Known", "values": []},
                               "storage": {"$type": "Storage", "tag": "Recoverable", "values": []},
                               "access": {"$type": "Access", "tag": "Allowed", "values": []},
                           }}),
    "publish": dict(source='module main; task main() -> Text effects [store.write, store.read, outbox.write] { let a = remember("p"); let r = publish(a); return artifact_text(a); }',
                    effects=["store.write", "store.read", "outbox.write"], expect="p", outbox=1),
    "state_put": dict(source='module main; task main() -> I64 effects [state.read, state.write] { let v = state_version("k"); return state_put("k", "v1", v); }',
                      effects=["state.read", "state.write"], expect=1, state=("k", "v1", 1)),
    "state_get": dict(source='module main; task main() -> Text effects [state.read, state.write] { let v = state_put("k", "v2", 0); return match state_get("k") { Ok(t) => t, Err(e) => e }; }',
                      effects=["state.read", "state.write"], expect="v2", state=("k", "v2", 1)),
    "state_observe": dict(source='module main; task main() -> Bool effects [state.read, state.write] { let v = state_put("k", "v4", 0); return state_available(state_observe("k")); }',
                          effects=["state.read", "state.write"], expect=True, state=("k", "v4", 1)),
    "state_version": dict(source='module main; task main() -> I64 effects [state.read, state.write] { let v = state_put("k", "v3", 0); return state_version("k"); }',
                          effects=["state.read", "state.write"], expect=1),
    "mailbox_send": dict(source='module main; task main() -> I64 effects [store.write, store.read, mailbox.read, mailbox.send] { let a = remember("m"); let v = mailbox_version("jobs"); return mailbox_send("jobs", "j1", a, v); }',
                         effects=["store.write", "store.read", "mailbox.read", "mailbox.send"], expect=0, messages=("jobs", 1, 0)),
    "mailbox_receive": dict(source='module main; task main() -> Text effects [store.write, store.read, mailbox.read, mailbox.send, mailbox.receive] { let a = remember("n"); let v = mailbox_version("jobs"); let s = mailbox_send("jobs", "j1", a, v); let w = mailbox_version("jobs"); return match mailbox_receive("jobs", w) { Ok(b) => artifact_text(b), Err(e) => e }; }',
                            effects=["store.write", "store.read", "mailbox.read", "mailbox.send", "mailbox.receive"], expect="n", messages=("jobs", 1, 1)),
    "mailbox_version": dict(source='module main; task main() -> I64 effects [mailbox.read] { return mailbox_version("jobs"); }',
                            effects=["mailbox.read"], expect=0),
    "spawn_derive": dict(source='module main; task main() -> Text effects [store.write, store.read, model.call, task.spawn, task.join] { let a = remember("s"); let c = spawn_derive(a); return match await_derive(c) { Ok(b) => artifact_text(b), Err(e) => e }; }',
                         effects=["store.write", "store.read", "model.call", "task.spawn", "task.join"], expect="S"),
    "await_derive": dict(source='module main; task main() -> Text effects [store.write, store.read, model.call, task.spawn, task.join] { let a = remember("w"); let c = spawn_derive(a); return match await_derive(c) { Ok(b) => artifact_text(b), Err(e) => e }; }',
                         effects=["store.write", "store.read", "model.call", "task.spawn", "task.join"], expect="W"),
    "cancel_child": dict(source='module main; task main() -> Text effects [store.write, store.read, model.call, task.spawn, task.cancel] { let a = remember("z"); let c = spawn_derive(a); let u = cancel_child(c); return "cancelled"; }',
                         effects=["store.write", "store.read", "model.call", "task.spawn", "task.cancel"], expect="cancelled", racy_calls=True),
    "foreign_echo": dict(source='module main; task main(input: Text) -> Text effects [foreign.call] { return foreign_echo(input); }',
                         effects=None, expect="observed:hello", foreign=True),
    # Typed model calls (reference engine first): the fixture adapter upper-cases the prompt, and the
    # prompts are chosen so that the answer validates case-insensitively.
    "derive_i64": dict(source='module main; task main() -> Outcome<I64> effects [store.write, store.read, model.call] { return derive_i64(remember("42")); }',
                       effects=["store.write", "store.read", "model.call"], expect={"$type": "Outcome<I64>", "tag": "Ok", "values": [42]}),
    "derive_bool": dict(source='module main; task main() -> Outcome<Bool> effects [store.write, store.read, model.call] { return derive_bool(remember("true")); }',
                        effects=["store.write", "store.read", "model.call"], expect={"$type": "Outcome<Bool>", "tag": "Ok", "values": [True]}),
    "derive_choice": dict(source='module main; task main() -> Outcome<Text> effects [store.write, store.read, model.call] { return derive_choice(remember("b"), ["a", "b"]); }',
                          effects=["store.write", "store.read", "model.call"], expect={"$type": "Outcome<Text>", "tag": "Ok", "values": ["b"]}),
    "board_seq": dict(source='module main; task main() -> I64 effects [board.read] { return board_seq("b"); }',
                      effects=["board.read"], expect=0),
    "board_observe": dict(source='module main; task main() -> Bool effects [board.read] { return state_available(board_observe("b")); }',
                          effects=["board.read"], expect=False),
}
# Operations the compiled engine does not implement yet (none since the typed-call port, 2026-11-04).
REFERENCE_ONLY = set()
# Journaled-only, never interruptible on their own: checkpoint pauses by design; read_text needs a
# file resource and journals like a local op (covered by the local rows' mechanism).
SKIPPED = {"checkpoint": "pauses the run by design; resume is its test", "read_text": "local read, same path as artifact_text"}

LOCAL_PHASES = ("before_commit", "after_commit")
EXTERNAL_PHASES = ("after_intent", "after_response", "provider_fault", "after_commit")
FOREIGN_PHASES = ("after_intent", "after_response", "after_commit")


def family(op):
    if op == "foreign_echo":
        return "foreign"
    effects = SIGNATURES[op][2]
    if "model.call" in effects:
        return "external"
    return "local"


def phases_for(op):
    return {"local": LOCAL_PHASES, "external": EXTERNAL_PHASES, "foreign": FOREIGN_PHASES}[family(op)]


def expected(op, phase):
    """Expected outcome of the restart and the number of provider calls over both runs."""
    fam = family(op)
    if fam == "foreign":
        if phase in ("after_intent", "after_response"):
            return {"restart": "E_EFFECT_UNCERTAIN", "endpoint_calls": 0 if phase == "after_intent" else 1}
        return {"restart": "complete", "endpoint_calls": 1}
    if fam == "external":
        calls = {"after_intent": 1, "after_response": 2, "provider_fault": 2, "after_commit": 1}[phase]
        if phase == "provider_fault":
            # B2 step 1 (2026-11-04): the provider fault is re-issued in the same process, so the
            # first run already completes, for children too; the restart is a replay.
            return {"restart": "complete", "adapter_calls": 2, "first": "complete"}
        if op == "spawn_derive" and phase == "after_response":
            # An in-process failure after the child's response is recorded by await_derive as a
            # terminal Err; the restart replays it (a process kill in that window is retried: the
            # binary's row shows it).
            return {"restart": "complete", "adapter_calls": 1, "result": "E_EFFECT_UNCERTAIN", "note": "terminal child failure, no retry"}
        return {"restart": "complete", "adapter_calls": calls}
    return {"restart": "complete", "adapter_calls": "dry"}


def rows():
    for op in SIGNATURES:
        if op in SKIPPED:
            continue
        for phase in phases_for(op):
            yield op, phase, expected(op, phase)
    for phase in FOREIGN_PHASES:
        yield "foreign_echo", phase, expected("foreign_echo", phase)


class Harness:
    def __init__(self, root):
        self.root = Path(root)
        self.marker = self.root / "foreign-calls.log"
        self.registry = Registry([{"name": "foreign_echo", "params": ["Text"], "result": "Text", "revision": "fault-window-v1",
                                   "transport": "python", "argv": [sys.executable, str(FOREIGN_FIXTURE), str(self.marker)]}])

    def program(self, op):
        spec = PROGRAMS[op]
        if spec.get("foreign"):
            return check_source(spec["source"], intrinsics=runtime_intrinsics(self.registry))
        return check_source(spec["source"], intrinsics=runtime_intrinsics())

    def caps(self, op):
        spec = PROGRAMS[op]
        if spec.get("foreign"):
            return Capabilities({"foreign.call": ["foreign_echo"]})
        if any(e.startswith("mailbox.") for e in spec["effects"]):
            grants = {e: (["jobs"] if e.startswith("mailbox.") else ["default"]) for e in spec["effects"]}
            return Capabilities(grants, mailboxes={"jobs": 4})
        return Capabilities.unrestricted_names(spec["effects"])

    def run(self, op, db, run_id, adapter, fault=None):
        spec = PROGRAMS[op]
        kwargs = {"adapter": adapter, "fault": fault}
        if spec.get("foreign"):
            kwargs["foreign_registry"] = self.registry
        inputs = {"input": "hello"} if spec.get("foreign") else {}
        return execute_general(self.program(op), inputs, db, run_id, self.caps(op), **kwargs)

    def address_of(self, op):
        """Dry run on its own store: the journal address of the operation under test."""
        self.dry = getattr(self, "dry", {})
        if op in self.dry:
            return self.dry[op]
        db = self.root / f"dry-{op}.sqlite"
        adapter = Adapter()
        result = self.run(op, db, "dry", adapter)
        self.dry_calls = getattr(self, "dry_calls", {})
        self.dry_calls[op] = adapter.calls
        state = inspect_general(db, "dry")
        addresses = [e["address"] for e in state["events"] if e["op"] == op]
        if not addresses:
            raise AssertionError(f"dry run journaled no {op} event: {[e['op'] for e in state['events']]}")
        self.dry[op] = (addresses[0], result)
        return self.dry[op]

    def endpoint_calls(self):
        return self.marker.read_text().count("python-call") if self.marker.exists() else 0


def fault_at(phase, address, child=False):
    target = address + "/child" if child else address
    want = "after_response" if phase == "provider_fault" else phase

    def fault(current_phase, current_address):
        if current_phase == want and current_address == target:
            fault.reached = True
            if phase != "provider_fault":
                raise Interrupted(f"{phase} at {address}")
    fault.reached = False
    return fault


def end_state(op, db, run_id):
    state = inspect_general(db, run_id)
    con = sqlite3.connect(db)
    try:
        outbox = con.execute("SELECT count(*) FROM g_outbox WHERE run=?", (run_id,)).fetchone()[0]
        st = con.execute("SELECT key, value, version FROM g_state").fetchall()
        msgs = con.execute("SELECT mailbox, count(*), sum(consumed) FROM g_messages GROUP BY mailbox").fetchall()
        events = con.execute("SELECT address, count(*) FROM g_events WHERE run=? GROUP BY address", (run_id,)).fetchall()
    finally:
        con.close()
    return state, outbox, st, msgs, events


class FaultWindowMatrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="primordial-fault-windows-")
        cls.harness = Harness(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_journaled_operation_has_rows(self):
        covered = {op for op, _, _ in rows()}
        self.assertEqual(set(SIGNATURES) - set(SKIPPED) | {"foreign_echo"}, covered)

    def test_matrix(self):
        for op, phase, want in rows():
            with self.subTest(op=op, phase=phase):
                self.check_row(op, phase, want)

    def check_row(self, op, phase, want):
        spec = PROGRAMS[op]
        h = self.harness
        if h.marker.exists():
            h.marker.unlink()
        address, dry_result = h.address_of(op)
        self.assertEqual(dry_result["result"], spec["expect"])
        db = h.root / f"{op}-{phase}.sqlite"
        child = op in ("spawn_derive", "await_derive", "cancel_child") and phase != "after_commit_local"
        adapter = Adapter(fail_first=(phase == "provider_fault"))
        if h.marker.exists():
            h.marker.unlink()
        # 1. Interrupt.
        interrupted_as = None
        fault = fault_at(phase, address, child=child and family(op) == "external")
        try:
            first = h.run(op, db, "run", adapter, fault=fault)
            interrupted_as = ("completed", first["result"])
        except Interrupted:
            interrupted_as = ("interrupted", None)
        except Diagnostic as exc:
            interrupted_as = ("diagnostic", exc.code)
        if not fault.reached and phase != "provider_fault":
            # The runtime has no hook at this phase for this operation (after a local commit the
            # call returns at once); the window is benign and the restart is a replay. Recorded
            # in the table as "not hooked".
            UNHOOKED.add((op, phase))
            self.assertEqual(interrupted_as, ("completed", want.get("result", spec["expect"])), (op, phase, interrupted_as))
        elif "result" in want:
            self.assertEqual(interrupted_as, ("completed", want["result"]), (op, phase, interrupted_as))
        elif want.get("first") == "complete":
            self.assertEqual(interrupted_as, ("completed", spec["expect"]), (op, phase, interrupted_as))
        elif phase == "after_response" and family(op) in ("external", "foreign"):
            self.assertEqual(interrupted_as, ("diagnostic", "E_EFFECT_UNCERTAIN"), interrupted_as)
        else:
            self.assertEqual(interrupted_as[0], "interrupted", (op, phase, interrupted_as))
        # 2. Restart, same command.
        try:
            second = h.run(op, db, "run", adapter)
            restart = ("complete", second["result"])
        except Diagnostic as exc:
            restart = (exc.code, None)
        if want["restart"] == "complete":
            self.assertEqual(restart, ("complete", want.get("result", spec["expect"])), (op, phase, restart))
        else:
            self.assertEqual(restart[0], want["restart"], (op, phase, restart))
        # 3. Invariants.
        state, outbox, st, msgs, events = end_state(op, db, "run")
        self.assertTrue(all(n == 1 for _, n in events), events)
        if "outbox" in spec:
            self.assertEqual(outbox, spec["outbox"], (op, phase, outbox))
        if "state" in spec:
            self.assertEqual(st, [spec["state"]], (op, phase, st))
        if "messages" in spec:
            self.assertEqual([tuple(m) for m in msgs], [spec["messages"]], (op, phase, msgs))
        if "adapter_calls" in want and not spec.get("racy_calls"):
            calls = h.dry_calls[op] if want["adapter_calls"] == "dry" else want["adapter_calls"]
            self.assertEqual(adapter.calls, calls, (op, phase, adapter.calls))
        if "endpoint_calls" in want:
            self.assertEqual(h.endpoint_calls(), want["endpoint_calls"], (op, phase))
        # Marker rows are part of the contract (review finding f): a provider fault leaves exactly
        # one provider-fault marker, every other window leaves none, on both engines.
        if not spec.get("racy_calls"):
            kinds = [json.loads(r["identity"])["kind"] for r in state["retries"]]
            if phase == "provider_fault":
                expected_kinds = ["provider-fault"]
            elif phase in ("after_intent", "after_response") and family(op) == "external" and "result" not in want:
                expected_kinds = ["retry"]  # the restart re-issued the call
            else:
                expected_kinds = []
            self.assertEqual(kinds, expected_kinds, (op, phase, kinds))
        if want["restart"] == "complete" and "result" not in want and not spec.get("racy_calls"):
            # A cancelled child may have journaled its intent before the cancellation landed; that
            # pending intent is expected and harmless, so cancel rows do not assert an empty list.
            self.assertEqual(state["uncertain"], [], (op, phase))
        elif "result" in want:
            self.assertEqual(len(state["uncertain"]), 1, (op, phase, "the child's intent stays uncertain forever"))
            # A third run is a replay: no call, same result.
            before = adapter.calls
            third = h.run(op, db, "run", adapter)
            self.assertEqual(third["result"], want.get("result", spec["expect"]))
            self.assertEqual(adapter.calls, before, (op, phase, "replay made a call"))


SNAPSHOT = LANGUAGE / "design" / "fault-windows.json"


def snapshot_rows():
    """The matrix as data: one record per row, in generation order (the conformance corpus of B3)."""
    out = []
    for op, phase, want in rows():
        out.append({"operation": op, "family": family(op), "phase": phase, "restart": want["restart"],
                    "first_run": want.get("first", "interrupted" if "result" not in want else "completed"),
                    "result": want.get("result"), "calls": want.get("adapter_calls", want.get("endpoint_calls")),
                    "note": want.get("note")})
    return out


class SnapshotTests(unittest.TestCase):
    def test_matrix_matches_the_checked_in_snapshot(self):
        """design/fault-windows.json is the declared set of windows and their expected outcomes. A
        change to a host operation's recovery rule must change the snapshot in the same commit, so
        every semantics change is a visible diff reviewed on purpose. Regenerate with
        `python3 tests/test_fault_windows.py --snapshot` from language/."""
        expected = json.loads(SNAPSHOT.read_text())
        self.assertEqual(snapshot_rows(), expected["rows"],
                         "the generated matrix differs from design/fault-windows.json; if the change is intended, regenerate the snapshot")
        self.assertEqual(sorted(SKIPPED), sorted(expected["not_windows"]))


def table():
    out = ["| Operation | Family | Phase | Restart | Calls over both runs |", "|---|---|---|---|---|"]
    for op, phase, want in rows():
        calls = want.get("adapter_calls", want.get("endpoint_calls", ""))
        calls = "as the uninterrupted run" if calls == "dry" else calls
        note = f" ({want['note']})" if "note" in want else ""
        if (op, phase) in UNHOOKED:
            note += " (not hooked: returns at once after commit, restart replays)"
        out.append(f"| `{op}` | {family(op)} | {phase} | {want['restart']}{note} | {calls} |")
    for op, why in SKIPPED.items():
        out.append(f"| `{op}` | — | — | not a window: {why} | |")
    return "\n".join(out)


if __name__ == "__main__":
    if "--snapshot" in sys.argv:
        SNAPSHOT.write_text(json.dumps({"generated_from": "tests/test_fault_windows.py rows()", "rows": snapshot_rows(),
                                        "not_windows": dict(sorted(SKIPPED.items()))}, indent=1) + "\n")
        print("wrote", SNAPSHOT, len(snapshot_rows()), "rows")
    elif "--table" in sys.argv:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(FaultWindowMatrix)
        unittest.TextTestRunner(stream=open("/dev/null", "w")).run(suite)
        print(table())
    else:
        unittest.main()
