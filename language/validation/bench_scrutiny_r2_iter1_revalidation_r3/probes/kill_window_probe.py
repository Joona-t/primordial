# SPDX-License-Identifier: Apache-2.0
"""bench_scrutiny_r2_iter1_revalidation_r3 (copied from validation/bench_scrutiny_r2_iter1_revalidation_r2/probes/kill_window_probe.py, unchanged logic; only this docstring line differs): is the "uncertain intent" state after a SIGKILL reachable on BOTH engines?
durable_probe recorded a native binary killed between an outbox intent and its receipt, after which both engines refuse
to resume with E_EFFECT_UNCERTAIN (identically). This probe kills each engine at a spread of delays on the durable n100
workload and resumes every store on the reference, classifying the outcome: complete (the clean store hash) /
E_EFFECT_UNCERTAIN / other. Parity holds if both engines can reach the uncertain state and every resumed-complete store
equals the clean store.

Usage: python3 kill_window_probe.py <results.json>"""
import json, shutil, signal, sqlite3, subprocess, sys, time
from common import *
out = sys.argv[1]
EV = LANG / "reports" / "native_perf_r1_iter1" / "protocol-run" / "inputs"
dur_prm = LANG / "benchmarks" / "workloads" / "durable.prm"; dur_bin = SCRATCH / "bin" / "durable-probe"; dur_lock = SCRATCH / "locks" / "durable.lock"
CAPS = str(LANG / "benchmarks" / "workloads" / "capabilities.json"); KS = SCRATCH / "kill-window"; shutil.rmtree(KS, ignore_errors=True); KS.mkdir()
def args(store): return ["--input-file", str(EV / "durable-n100.json"), "--fuel", "1000000000000", "--lock", str(dur_lock), "--store", str(store), "--run-id", "bench-run", "--capabilities", CAPS, "--max-calls", "101"]
def store_hash(p):
    j = last_json(cli("store-info", "--store", str(p), "--json").stdout) or {}; return j.get("logical_sha256")
clean = KS / "clean.sqlite"; r = run_ref(dur_prm, args(clean)); clean_norm, _ = normalize(r["stdout"]); clean_hash = store_hash(clean)
def kill_run(cmd, delay):
    p = subprocess.Popen(cmd, cwd=LANG, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True); time.sleep(delay); p.send_signal(signal.SIGKILL); p.communicate(); return p.returncode
def rows(p):
    try:
        db = sqlite3.connect("file:%s?mode=ro" % p, uri=True); n = {t: db.execute("SELECT count(*) FROM %s" % t).fetchone()[0] for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}; db.close(); return n
    except Exception as e: return {"error": type(e).__name__}
results = []
plans = [("native", [str(dur_bin), "--json"], [0.01 + 0.012 * i for i in range(14)]), ("reference", [PY, "-m", "primordial", "run", str(dur_prm), "--json"], [0.10 + 0.03 * i for i in range(14)])]
for victim, base, delays in plans:
    for d in delays:
        s = KS / ("%s-%.3f.sqlite" % (victim, d)); rc = kill_run(base + args(s), d); before = rows(s)
        res = run_ref(dur_prm, args(s)); nz, _ = normalize(res["stdout"]); j = last_json(res["stdout"]) or {}
        code = j.get("diagnostic", {}).get("code") if j.get("status") == "error" else j.get("status")
        h = store_hash(s)
        results.append({"victim": victim, "delay": round(d, 3), "kill_exit": rc, "rows_after_kill": before, "resume_on_reference": code, "resume_message": j.get("diagnostic", {}).get("message"),
                        "resumed_equals_clean": nz == clean_norm and h == clean_hash, "store_hash": h})
        print(victim, round(d, 3), rc, code, "clean" if results[-1]["resumed_equals_clean"] else "-", before, flush=True)
summ = {}
for victim in ("native", "reference"):
    mine = [x for x in results if x["victim"] == victim]
    summ[victim] = {"runs": len(mine), "outcomes": {c: sum(1 for x in mine if x["resume_on_reference"] == c) for c in sorted({str(x["resume_on_reference"]) for x in mine})},
                    "complete_all_equal_clean": all(x["resumed_equals_clean"] for x in mine if x["resume_on_reference"] == "complete"),
                    "uncertain_store_hashes": sorted({x["store_hash"] for x in mine if x["resume_on_reference"] == "E_EFFECT_UNCERTAIN"})}
json.dump({"summary": summ, "clean_hash": clean_hash, "results": results}, open(out, "w"), indent=1)
print(json.dumps(summ, indent=1))
