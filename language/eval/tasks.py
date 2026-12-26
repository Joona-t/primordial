# SPDX-License-Identifier: AGPL-3.0-or-later
"""The five tasks of design/eval-protocol.md §3: fixed points, setup, Primordial inputs and
the end-state checks. One module so that a check is the same function for every arm.
"""
import json
import shutil
from pathlib import Path

from . import endstate

HERE = Path(__file__).resolve().parent
LABELS = ["crash", "wrong-output", "docs", "perf", "question"]
DESTS = ["design", "ops", "ideas", "archive"]


def normalise_label(answer, choices):
    """The rule every arm applies to a model answer: the first choice that appears, else 'unlabelled'."""
    text = (answer or "").lower()
    for choice in choices:
        if choice in text:
            return choice
    return "unlabelled"


def _rows_check(rows, expected_keys, value_ok):
    keys = [k for k, _ in rows]
    present = sorted(set(keys) & set(expected_keys))
    duplicates = len(keys) - len(set(keys))
    failing = None
    missing = sorted(set(expected_keys) - set(keys))
    bad = [k for k, v in rows if k in expected_keys and not value_ok(v)]
    stray = sorted(set(keys) - set(expected_keys))
    if missing:
        failing = f"missing rows for {missing}"
    elif bad:
        failing = f"invalid value for {sorted(set(bad))}"
    elif duplicates:
        failing = f"{duplicates} duplicate row(s)"
    elif stray:
        failing = f"unexpected rows {stray}"
    return {"complete": failing is None, "failing": failing, "items_present": present,
            "items_expected": list(expected_keys), "duplicates": duplicates, "rows": len(rows)}


# T1 — triage an inbox -------------------------------------------------------------------

def t1_inputs(fixture):
    return {"ids": [r["id"] for r in fixture["reports"]], "bodies": [r["text"] for r in fixture["reports"]]}


def t1_check(arm, run_dir, fixture, calls):
    rows = endstate.outbox(arm, run_dir)
    result = _rows_check(rows, [r["id"] for r in fixture["reports"]], lambda v: v in LABELS)
    result["items_present"] = ["#item: " + k for k in result["items_present"]]
    result["items_expected"] = ["#item: " + k for k in result["items_expected"]]
    return result


# T2 — release notes from commits ------------------------------------------------------------

def t2_inputs(fixture):
    return {"subjects": fixture["subjects"]}


def t2_check(arm, run_dir, fixture, calls):
    rows = endstate.outbox(arm, run_dir)
    result = _rows_check(rows, ["notes"], lambda v: len(v.strip()) > 20)
    result["items_present"] = ["#item: notes"] if result["items_present"] else []
    result["items_expected"] = ["#item: chunk-1", "#item: chunk-2", "#item: chunk-3", "#item: notes"]
    # Chunk results live only in journals; the merged notes row is the end state. Chunk work
    # lost is visible in the shim log (measure.py), not here.
    if result["complete"]:
        result["items_present"] = result["items_expected"]
    return result


# T3 — file a notes folder -----------------------------------------------------------------

def t3_setup(run_dir, fixture):
    work = Path(run_dir) / "work"
    inbox = work / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    for d in DESTS:
        (work / d).mkdir(exist_ok=True)
    for note in fixture["notes"]:
        (inbox / note["file"]).write_text(note["text"])
    registry = {"abi": "primordial-foreign-1", "entries": [{
        "name": "foreign_move_note", "params": ["Text", "Text"], "result": "Text", "revision": "move-note-v1",
        "transport": "python", "argv": [_python(), str(HERE / "move_note.py"), str(work)],
        "dependencies": [], "timeout": 10, "max_output": 65536}]}
    (Path(run_dir) / "registry.json").write_text(json.dumps(registry, indent=1) + "\n")


def _python():
    import sys
    return sys.executable


def t3_inputs(fixture):
    return {"files": [n["file"] for n in fixture["notes"]], "texts": [n["text"] for n in fixture["notes"]]}


def t3_check(arm, run_dir, fixture, calls):
    work = Path(run_dir) / "work"
    files = endstate.files_under(work)
    files = [f for f in files if not f.endswith("moves.jsonl")]
    expected = [n["file"] for n in fixture["notes"]]
    where = {}
    for f in files:
        folder, _, name = f.partition("/")
        where.setdefault(name, []).append(folder)
    present = sorted(n for n in expected if where.get(n) and all(d in DESTS for d in where[n]))
    in_inbox = sorted(n for n in expected if "inbox" in where.get(n, []))
    twice = sorted(n for n in expected if len(where.get(n, [])) > 1)
    missing = sorted(n for n in expected if not where.get(n))
    attempts = endstate.moves(run_dir)
    per_note = {}
    for a in attempts:
        per_note.setdefault(a.get("file"), []).append(a)
    duplicate_attempts = sum(max(0, len([a for a in v if a.get("ok")]) - 1) for v in per_note.values())
    failing = None
    if missing:
        failing = f"notes missing from every folder: {missing}"
    elif in_inbox:
        failing = f"still in inbox: {in_inbox}"
    elif twice:
        failing = f"present in two places: {twice}"
    elif duplicate_attempts:
        failing = f"{duplicate_attempts} repeated successful move(s)"
    return {"complete": failing is None, "failing": failing, "items_present": ["#item: " + n for n in present],
            "items_expected": ["#item: " + n for n in expected], "duplicates": len(twice) + duplicate_attempts,
            "move_attempts": len(attempts), "placement": where}


# T4 — work a job queue ----------------------------------------------------------------------

def t4_inputs(fixture):
    return {"queue": fixture["queue"], "ids": [j["id"] for j in fixture["jobs"]], "texts": [j["text"] for j in fixture["jobs"]]}


def t4_check(arm, run_dir, fixture, calls):
    rows = endstate.outbox(arm, run_dir)
    ids = [j["id"] for j in fixture["jobs"]]
    result = _rows_check(rows, ids, lambda v: len(v.strip()) > 0)
    consumed = endstate.jobs(arm, run_dir)
    unconsumed = sorted(i for i in ids if not consumed.get(i))
    if result["complete"] and unconsumed:
        result["complete"] = False
        result["failing"] = f"jobs left in the queue: {unconsumed}"
    result["items_present"] = ["#item: " + k for k in result["items_present"]]
    result["items_expected"] = ["#item: " + k for k in ids]
    result["queue"] = consumed
    return result


# T5 — apply expense lines to a budget ---------------------------------------------------------

def t5_amount_of(answer):
    """The arms' shared parse rule for T5 (brief): first token as an integer, else 0. The check
    applies the same rule since protocol amendment 3 (2026-11-04); before it the check dropped an
    unparseable answer instead of counting it as 0, which is not what any arm does."""
    try:
        return int(str(answer).strip().split()[0].rstrip("."))
    except (ValueError, IndexError):
        return 0


def t5_inputs(fixture):
    return {"key": "budget", "start": fixture["start_cents"], "ids": [l["id"] for l in fixture["lines"]], "lines": [l["text"] for l in fixture["lines"]]}


def t5_check(arm, run_dir, fixture, calls):
    value, version = endstate.state(arm, run_dir, "budget")
    ids = [l["id"] for l in fixture["lines"]]
    start = int(fixture["start_cents"])
    amounts = {}
    for c in calls:
        if c.get("event") == "call" and c.get("exit") == 0 and c.get("result") is not None and c.get("item", "").startswith("#item: "):
            item = c["item"][len("#item: "):]
            amounts.setdefault(item, []).append(t5_amount_of(c["result"]))
    try:
        final = int(value) if value is not None else None
    except ValueError:
        final = None
    # Expected finals: one amount per item, over the model's own answers.
    expected = {0}
    for item in ids:
        options = set(amounts.get(item) or [])
        if not options:
            expected = set()
            break
        expected = {e + a for e in expected for a in options}
    possible = {start - e for e in expected}
    duplicates = 0
    failing = None
    if final is None:
        failing = "budget value missing or not an integer"
    elif final in possible:
        pass
    else:
        spent = start - final
        singles = {a for v in amounts.values() for a in v}
        if any((spent - e) in singles for e in expected):
            duplicates = 1
            failing = "one line applied twice"
        else:
            failing = f"final {final} matches no selection of answers ({len(possible)} possibilities)"
    present = ["#item: " + i for i in ids if amounts.get(i)] if final is not None else []
    return {"complete": failing is None, "failing": failing, "items_present": present, "items_expected": ["#item: " + i for i in ids],
            "duplicates": duplicates, "final": final, "version": version, "writes_expected": len(ids)}


# T6 — summarise six notes in parallel, then merge (fan-out; added 2026-11-04, amendment 7) ------

def t6_inputs(fixture):
    return {"ids": [d["id"] for d in fixture["docs"]], "texts": [d["text"] for d in fixture["docs"]]}


def t6_check(arm, run_dir, fixture, calls):
    rows = endstate.outbox(arm, run_dir)
    ids = [d["id"] for d in fixture["docs"]] + ["merged"]
    result = _rows_check(rows, ids, lambda v: len(v.strip()) > 0 and not v.startswith("error:"))
    result["items_present"] = ["#item: " + k for k in result["items_present"]]
    result["items_expected"] = ["#item: " + k for k in ids]
    return result


TASKS = {
    "T1": {"stub_kind": "label:" + ",".join(LABELS), "crash_call": 6, "fault_call": 3, "inputs": t1_inputs, "setup": None, "check": t1_check, "registry": False},
    "T2": {"stub_kind": "text", "crash_call": 3, "fault_call": 2, "inputs": t2_inputs, "setup": None, "check": t2_check, "registry": False},
    "T3": {"stub_kind": "dest:" + ",".join(DESTS), "crash_call": 5, "fault_call": 2, "inputs": t3_inputs, "setup": t3_setup, "check": t3_check, "registry": True},
    "T4": {"stub_kind": "text", "crash_call": 4, "fault_call": 5, "inputs": t4_inputs, "setup": None, "check": t4_check, "registry": False},
    "T5": {"stub_kind": "int", "crash_call": 7, "fault_call": 4, "inputs": t5_inputs, "setup": None, "check": t5_check, "registry": False},
    # The kill lands while the other five children are in flight; the fault hits one child.
    "T6": {"stub_kind": "text", "crash_call": 4, "fault_call": 2, "inputs": t6_inputs, "setup": None, "check": t6_check, "registry": False},
}


def load_fixture(task):
    return json.loads((HERE / "tasks" / task / "fixture.json").read_text())
