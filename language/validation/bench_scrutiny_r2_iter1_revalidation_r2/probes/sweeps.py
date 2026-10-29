# SPDX-License-Identifier: Apache-2.0
"""bench_scrutiny_r2_iter1_revalidation_r2 (copied from validation/bench_scrutiny_r2_iter1_revalidation_r1/probes/sweeps.py, unchanged logic; only this docstring line differs): fuel and depth sweeps. For a fixed program and input, every --fuel from 1 up to the first
success must stop both engines at the same node (same span in the E_BUDGET diagnostic), and every --depth-limit
1..256 must give the same verdict at n = d-3 (success) and n = d-2 (E_RECURSION) for deep(n) whose deepest frame is
leaf at depth n+3. Also the argument refusals at --depth-limit 0 / 257 and --fuel 0 / -1 / NaN.
Usage: python3 sweeps.py <results.json>"""
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import *
out = sys.argv[1]; records = []; notes = {}
prm = PROGRAMS / "deep.prm"; b, receipt, rc = compile_native(prm, "deep")
notes["compile"] = {"status": receipt.get("status"), "binary_sha256": receipt.get("binary_sha256")}
lists_prm = LANG / "benchmarks" / "workloads" / "lists.prm"; lb, lreceipt, _ = compile_native(lists_prm, "lists-sweep")
notes["compile_lists"] = {"status": lreceipt.get("status"), "binary_sha256": lreceipt.get("binary_sha256")}
def inputs(d): return ["--inputs", json.dumps(d)]
# fuel sweep: deep::mixed(n=2) and lists main on five values
for label, p, bb, inp, extra in (("deep-mixed-n2", prm, b, {"n": 2}, ["--entry", "mixed"]), ("lists-5", lists_prm, lb, {"values": [1, 2, 3, 4, 5, 6]}, [])):
    first_success = None; sweep_equal = 0; sweep_total = 0; codes = {}
    for fuel in range(1, 2000):
        rec = compare("fuel-%s-%d" % (label, fuel), p, bb, inputs(inp) + extra + ["--fuel", str(fuel)])
        records.append(rec); sweep_total += 1; sweep_equal += rec["equal"]
        n = json.loads(rec["reference"]["normalized"]) if rec["reference"]["normalized"] else {}
        code = (n.get("diagnostic") or {}).get("code") if n.get("status") == "error" else n.get("status")
        codes[code] = codes.get(code, 0) + 1
        if n.get("status") == "complete":
            first_success = fuel
            # a few more above the edge
            for extra_fuel in (fuel + 1, fuel + 2, fuel * 10, 10**12):
                r2 = compare("fuel-%s-%d" % (label, extra_fuel), p, bb, inputs(inp) + extra + ["--fuel", str(extra_fuel)]); records.append(r2); sweep_total += 1; sweep_equal += r2["equal"]
            break
    notes["fuel_" + label] = {"first_success_fuel": first_success, "runs": sweep_total, "equal": sweep_equal, "reference_outcomes": codes}
    print("fuel sweep", label, notes["fuel_" + label], flush=True)
# distinct spans along the sweep (every fuel value below the edge should stop at a well-defined node)
spans = {}
for r in records:
    if r["id"].startswith("fuel-deep-mixed") and r["native"]["normalized"]:
        d = json.loads(r["native"]["normalized"]).get("diagnostic") or {}
        if d: spans[(d.get("line"), d.get("column"), d.get("code"))] = spans.get((d.get("line"), d.get("column"), d.get("code")), 0) + 1
notes["fuel_deep_distinct_stop_spans"] = len(spans)
# depth sweep
deq = 0; dtot = 0; outcomes = {}
for d in range(1, 257):
    for n, expect in ((d - 3, "complete"), (d - 2, "E_RECURSION")):
        if n < 0: continue
        rec = compare("depth-%d-n%d" % (d, n), prm, b, inputs({"n": n}) + ["--depth-limit", str(d), "--fuel", "100000000"], note={"expect": expect}); records.append(rec)
        dtot += 1; deq += rec["equal"]
        nn = json.loads(rec["native"]["normalized"]) if rec["native"]["normalized"] else {}
        got = (nn.get("diagnostic") or {}).get("code") if nn.get("status") == "error" else nn.get("status")
        outcomes[(expect, got)] = outcomes.get((expect, got), 0) + 1
        if not rec["equal"]: print("DEPTH UNEQUAL", rec["id"], rec["reference"]["normalized"][:200] if rec["reference"]["normalized"] else rec["reference"], "|", rec["native"]["normalized"][:200] if rec["native"]["normalized"] else rec["native"], flush=True)
notes["depth_sweep"] = {"runs": dtot, "equal": deq, "expected_vs_native": {"%s->%s" % k: v for k, v in outcomes.items()}}
print("depth sweep", notes["depth_sweep"], flush=True)
# a deep recursion without limit flag (default 256) and host-stack independence: n = 300
for n in (250, 253, 254, 300, 1000):
    records.append(compare("depth-default-n%d" % n, prm, b, inputs({"n": n}) + ["--fuel", "100000000"]))
# argument refusals
for cid, flags in [("depth-0", ["--depth-limit", "0"]), ("depth-257", ["--depth-limit", "257"]), ("depth-neg", ["--depth-limit", "-1"]), ("depth-text", ["--depth-limit", "ten"]),
                   ("fuel-0", ["--fuel", "0"]), ("fuel-neg", ["--fuel", "-5"]), ("fuel-nan", ["--fuel", "NaN"]), ("fuel-float", ["--fuel", "1.5"]), ("fuel-huge", ["--fuel", "99999999999999999999999"]),
                   ("depth-dup", ["--depth-limit", "5", "--depth-limit", "6"])]:
    records.append(compare("arg-" + cid, prm, b, inputs({"n": 1}) + flags))
summary = write_results(out, records, {"notes": notes})
print(json.dumps(summary, indent=1, default=str))
