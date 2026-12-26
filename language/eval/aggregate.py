# SPDX-License-Identifier: AGPL-3.0-or-later
"""Re-measure every cell of an evidence directory from its recorded calls and supervisor log
(writing `result.v2.json` beside the original, which is never edited) and print the tables of
design/eval-protocol.md §5 as Markdown.

    python3 -m eval.aggregate --evidence language/eval/evidence/run-001 [--remeasure]
"""
import argparse
import json
import statistics
from pathlib import Path

from . import measure, shim, tasks


def cells(evidence):
    for task in sorted(p.name for p in Path(evidence).iterdir() if p.is_dir() and p.name.startswith("T")):
        for arm in ("P", "T", "W", "Y", "D"):
            for rep_dir in sorted((Path(evidence) / task / arm).glob("rep*")):
                yield task, arm, int(rep_dir.name[3:]), rep_dir


def remeasure(evidence):
    for task, arm, rep, run_dir in cells(evidence):
        original = json.loads((run_dir / "result.json").read_text())
        fixture = json.loads((run_dir / "fixture.json").read_text())
        calls = shim.read_calls(run_dir)
        processes = [json.loads(l) for l in (run_dir / "supervisor.jsonl").read_text().splitlines() if l.strip()]
        check = tasks.TASKS[task]["check"](arm, run_dir, fixture, calls)
        result = measure.measures(calls, processes, check, fault_call=original["expected_fault_call"], crash_call=original["expected_crash_call"])
        result.update(task=task, arm=arm, rep=rep, mode=original["mode"], wall=original["wall"], check=check, argv=original["argv"],
                      remeasured_from="result.json", amendment="3")
        (run_dir / "result.v2.json").write_text(json.dumps(result, indent=1, sort_keys=True, default=str) + "\n")


def load(evidence):
    rows = []
    for task, arm, rep, run_dir in cells(evidence):
        path = run_dir / "result.v2.json"
        if not path.exists():
            path = run_dir / "result.json"
        r = json.loads(path.read_text())
        calls = shim.read_calls(run_dir)
        r["_answers"] = [(c.get("item"), c.get("result")) for c in calls if c.get("event") == "call" and c.get("exit") == 0]
        r["_provider_wall"] = sum(float(c.get("wall") or 0) for c in calls)
        r["_tokens_per_call"] = [measure.tokens(c.get("usage")) for c in calls if c.get("event") == "call" and c.get("exit") == 0]
        rows.append(r)
    return rows


def table(rows, key, fmt=str):
    tasks_ = sorted({r["task"] for r in rows}); arms = tuple(x for x in ("P", "T", "W", "Y", "D") if any(r["arm"] == x for r in rows))
    out = ["| Task | " + " | ".join(f"{a} r1 / r2 / r3" for a in arms) + " |", "|---|" + "---|" * len(arms)]
    for t in tasks_:
        cells_ = []
        for a in arms:
            vals = [fmt(r[key]) for r in sorted((x for x in rows if x["task"] == t and x["arm"] == a), key=lambda x: x["rep"])]
            cells_.append(" / ".join(vals))
        out.append(f"| {t} | " + " | ".join(cells_) + " |")
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence", required=True)
    parser.add_argument("--remeasure", action="store_true")
    args = parser.parse_args()
    if args.remeasure:
        remeasure(args.evidence)
    rows = load(args.evidence)
    yes = lambda v: "yes" if v else "NO"
    print("### Task completed\n"); print(table(rows, "completed", yes))
    print("\n### Side effects duplicated\n"); print(table(rows, "side_effects_duplicated"))
    print("\n### Work lost\n"); print(table(rows, "work_lost"))
    print("\n### Tokens spent on recovery\n"); print(table(rows, "tokens_recovery"))
    print("\n### Restarts used\n"); print(table(rows, "restarts"))
    print("\n### Model calls that reached the CLI\n"); print(table(rows, "calls_model"))
    print("\n### Tokens total (all calls, input + output + cache)\n"); print(table(rows, "tokens_total"))
    print("\n### Wall seconds, harness\n"); print(table(rows, "harness_wall_seconds", lambda v: f"{v:.0f}"))
    print("\n### Per arm\n")
    print("| Arm | Cells | Completed | Duplicates | Work lost | Recovery tokens | Total tokens (min / median / max per cell) | Provider wall s | Harness wall s | Restarts |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for a in ("P", "T", "W", "Y", "D"):
        rs = [r for r in rows if r["arm"] == a]
        if not rs:
            continue
        tt = [r["tokens_total"] for r in rs]
        print(f"| {a} | {len(rs)} | {sum(r['completed'] for r in rs)} | {sum(r['side_effects_duplicated'] for r in rs)} | {sum(r['work_lost'] for r in rs)} | "
              f"{sum(r['tokens_recovery'] for r in rs)} | {min(tt)} / {int(statistics.median(tt))} / {max(tt)} | {sum(r['_provider_wall'] for r in rs):.0f} | "
              f"{sum(r['harness_wall_seconds'] for r in rs):.0f} | {sum(r['restarts'] for r in rs)} |")
    failing = [(r["task"], r["arm"], r["rep"], r["failing_check"]) for r in rows if not r["completed"]]
    print("\nNot completed:", failing or "none")
    diags = {(r["task"], r["arm"]): sorted({d.strip()[-160:] for d in r["diagnostics"]}) for r in rows if r["diagnostics"]}
    print("\n### Diagnostics seen (tail of a failing process's stdout, once per task and arm)\n")
    for k, v in sorted(diags.items()):
        for d in v:
            print(f"- {k[0]} {k[1]}: `{d}`")
    print("\n### Answer-format events (answers the shared rules mapped to a fallback)\n")
    for r in rows:
        for item, ans in r["_answers"]:
            if r["task"] == "T5" and tasks.t5_amount_of(ans) == 0 and str(ans).strip() not in ("0", "-0"):
                print(f"- {r['task']} {r['arm']} rep{r['rep']} {item}: {ans!r} parsed as 0")
            if r["task"] == "T1" and tasks.normalise_label(ans, tasks.LABELS) == "unlabelled":
                print(f"- {r['task']} {r['arm']} rep{r['rep']} {item}: {ans!r} unlabelled")
            if r["task"] == "T3" and not any(d in str(ans).lower() for d in tasks.DESTS):
                print(f"- {r['task']} {r['arm']} rep{r['rep']} {item}: {ans!r} fell back to archive")


if __name__ == "__main__":
    main()
