# SPDX-License-Identifier: Apache-2.0
"""Reproduce O2 (lock code name) and O3 (CLI argument shapes) on both engines through the shipped CLI.

Usage: python3.11 repro.py <label>   -> writes <label>.json beside this file (home path written as ~).
Compiles benchmarks/workloads/durable.prm, the validator's pause.prm and deep.prm into the scratch directory, locks
durable and pause, then runs the validator's cases (durable_probe lock-other-programs-lock; sweeps arg-*) plus the
same-family shapes the earlier validators recorded (--timeout / --max-calls text, spellings the reference's int() took).
"""
import json, os, subprocess, sys
from pathlib import Path

LANG = Path(__file__).resolve().parents[3]
PY = sys.executable
SCRATCH = Path("/private/tmp/native_perf_r1_repair_2") / sys.argv[1]
SCRATCH.mkdir(parents=True, exist_ok=True)
ENV = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME"}}
ENV["PYTHONPATH"] = str(LANG)
ENV.setdefault("PRIMORDIAL_CARGO_TARGET_DIR", "/private/tmp/primordial-native-readiness/target")
PROBES = LANG / "validation" / "bench_scrutiny_r2_iter1_revalidation_r1" / "probes" / "programs"
HOME = str(Path.home())

def tilde(text):
    return text.replace(HOME, "~") if isinstance(text, str) else text

def ref(*args):
    done = subprocess.run([PY, "-m", "primordial", *args], capture_output=True, text=True, env=ENV, cwd=LANG, timeout=600)
    return done

def last_json(stdout):
    lines = [l for l in stdout.splitlines() if l.strip()]
    try:
        return json.loads(lines[-1]) if lines else None
    except ValueError:
        return None

def record(done):
    obj = last_json(done.stdout)
    if isinstance(obj, dict) and isinstance(obj.get("diagnostic"), dict):
        obj["diagnostic"].pop("source", None)
    return {"exit": done.returncode, "json": obj, "stderr": tilde(done.stderr[-700:])}

def compile_native(src, name):
    out = SCRATCH / name
    if not out.exists():
        done = ref("compile", str(src), "--json", "--output", str(out), "--no-notices")
        assert done.returncode == 0, done.stdout + done.stderr
    return out

def lock(src, name):
    out = SCRATCH / (name + ".lock")
    if not out.exists():
        done = ref("lock", str(src), "--json", "--output", str(out))
        assert done.returncode == 0, done.stdout + done.stderr
    return out

dur_prm = LANG / "benchmarks" / "workloads" / "durable.prm"
pause_prm = PROBES / "pause.prm"
deep_prm = PROBES / "deep.prm"
caps = str(LANG / "benchmarks" / "workloads" / "capabilities.json")
dur_bin = compile_native(dur_prm, "durable"); pause_bin = compile_native(pause_prm, "pause"); deep_bin = compile_native(deep_prm, "deep")
dur_lock = lock(dur_prm, "durable"); pause_lock = lock(pause_prm, "pause")

results = []
def compare(cid, prm, binary, args, store=None):
    r = ref("run", str(prm), "--json", *args)
    n = subprocess.run([str(binary), "--json", *args], capture_output=True, text=True, env=ENV, timeout=600)
    rec = {"id": cid, "args": [tilde(a) for a in args], "reference": record(r), "native": record(n)}
    rec["equal"] = rec["reference"]["json"] == rec["native"]["json"] and r.returncode == n.returncode
    if store is not None:
        rec["store_created"] = {"ref": Path(store[0]).exists(), "nat": Path(store[1]).exists()}
    results.append(rec)
    print(cid, "equal" if rec["equal"] else "UNEQUAL", json.dumps(rec["reference"]["json"])[:160], "|", json.dumps(rec["native"]["json"])[:160], flush=True)

# O2: durable.prm with pause.prm's lockfile (the validator's lock-other-programs-lock), durable invocation, fresh stores.
sr, sn = SCRATCH / "lock-other-ref.sqlite", SCRATCH / "lock-other-nat.sqlite"
for s in (sr, sn):
    if s.exists(): s.unlink()
dur_args = ["--inputs", "{\"events\": []}", "--fuel", "1000000000000", "--lock", str(pause_lock), "--run-id", "bench-run", "--capabilities", caps, "--max-calls", "11"]
r = ref("run", str(dur_prm), "--json", *dur_args, "--store", str(sr))
n = subprocess.run([str(dur_bin), "--json", *dur_args, "--store", str(sn)], capture_output=True, text=True, env=ENV, timeout=600)
rec = {"id": "lock-other-programs-lock", "args": [tilde(a) for a in dur_args], "reference": record(r), "native": record(n), "store_created": {"ref": sr.exists(), "nat": sn.exists()}}
rec["equal"] = rec["reference"]["json"] == rec["native"]["json"] and r.returncode == n.returncode and sr.exists() == sn.exists()
results.append(rec); print(rec["id"], "equal" if rec["equal"] else "UNEQUAL", json.dumps(rec["reference"]["json"])[:200], "|", json.dumps(rec["native"]["json"])[:200], rec["store_created"], flush=True)
# O2 controls: own lock completes identically on a pure program; pause.prm with durable's lock (the mirror case).
compare("lock-own-pure", deep_prm, deep_bin, ["--inputs", "{\"n\": 1}", "--lock", str(lock(deep_prm, "deep"))])
compare("lock-mirror-pause-with-durable-lock", pause_prm, pause_bin, ["--inputs", "{}", "--lock", str(dur_lock)])
# O3: the validator's five argument shapes and the rest of the family.
base = ["--inputs", "{\"n\": 1}"]
for cid, flags in [("depth-0", ["--depth-limit", "0"]), ("depth-257", ["--depth-limit", "257"]), ("depth-neg", ["--depth-limit", "-1"]), ("depth-text", ["--depth-limit", "ten"]),
                   ("fuel-0", ["--fuel", "0"]), ("fuel-neg", ["--fuel", "-5"]), ("fuel-nan", ["--fuel", "NaN"]), ("fuel-float", ["--fuel", "1.5"]), ("fuel-huge", ["--fuel", "99999999999999999999999"]),
                   ("depth-dup", ["--depth-limit", "5", "--depth-limit", "6"]), ("json-dup", ["--json"]), ("inputs-dup", ["--inputs", "{\"n\": 2}"]),
                   ("fuel-plus", ["--fuel", "+5"]), ("fuel-space", ["--fuel", " 5"]), ("fuel-underscore", ["--fuel", "1_0"]), ("fuel-fullwidth", ["--fuel", "５"]), ("fuel-empty", ["--fuel", ""]),
                   ("depth-plus", ["--depth-limit", "+5"]), ("depth-underscore", ["--depth-limit", "1_0"]), ("depth-space", ["--depth-limit", " 5"]), ("depth-huge", ["--depth-limit", "99999999999999999999999"]),
                   ("fuel-nan-and-unknown-entry", ["--entry", "nope", "--fuel", "NaN"])]:
    compare("arg-" + cid, deep_prm, deep_bin, base + flags)
# double faults: a malformed budget spelling beside a typed-input fault (the before run repeated --inputs by mistake)
compare("arg-fuel-nan-and-bad-input", deep_prm, deep_bin, ["--inputs", "{\"n\": \"x\"}", "--fuel", "NaN"])
compare("arg-fuel-0-and-bad-input", deep_prm, deep_bin, ["--inputs", "{\"n\": \"x\"}", "--fuel", "0"])
# durable host budgets on the pause program (no store is created by a refused invocation)
pbase = ["--inputs", "{}", "--lock", str(pause_lock), "--run-id", "pause-run", "--allow", "store.read,store.write,model.call,outbox.write"]
for cid, flags in [("max-calls-text", ["--max-calls", "abc"]), ("max-calls-neg", ["--max-calls", "-1"]), ("max-calls-float", ["--max-calls", "1.5"]), ("max-output-text", ["--max-output-bytes", "x"]),
                   ("timeout-text", ["--timeout", "abc"]), ("timeout-0", ["--timeout", "0"]), ("timeout-nan", ["--timeout", "nan"]), ("timeout-inf", ["--timeout", "inf"]), ("timeout-underscore", ["--timeout", "1_0"]),
                   ("timeout-dot5", ["--timeout", ".5"]), ("max-calls-text-and-bad-caps", ["--max-calls", "abc", "--capabilities", "/nonexistent/caps.json"]),
                   ("max-calls-dup", ["--max-calls", "1", "--max-calls", "2"])]:
    sr, sn = SCRATCH / ("b-%s-ref.sqlite" % cid), SCRATCH / ("b-%s-nat.sqlite" % cid)
    for s in (sr, sn):
        if s.exists(): s.unlink()
    pb = pbase[:-2] if "--capabilities" in flags else pbase  # the before run combined --allow with --capabilities by mistake
    r = ref("run", str(pause_prm), "--json", *pb, "--store", str(sr), *flags)
    n = subprocess.run([str(pause_bin), "--json", *pb, "--store", str(sn), *flags], capture_output=True, text=True, env=ENV, timeout=600)
    rec = {"id": "budget-" + cid, "args": [tilde(a) for a in pb + flags], "reference": record(r), "native": record(n), "store_created": {"ref": sr.exists(), "nat": sn.exists()}}
    rec["equal"] = rec["reference"]["json"] == rec["native"]["json"] and r.returncode == n.returncode and sr.exists() == sn.exists()
    results.append(rec); print(rec["id"], "equal" if rec["equal"] else "UNEQUAL", json.dumps(rec["reference"]["json"])[:160], "|", json.dumps(rec["native"]["json"])[:160], rec["store_created"], flush=True)

summary = {"label": sys.argv[1], "python": sys.version.split()[0], "cases": len(results), "equal": sum(r["equal"] for r in results), "unequal_ids": [r["id"] for r in results if not r["equal"]], "results": results}
(Path(__file__).resolve().parent / (sys.argv[1] + ".json")).write_text(tilde(json.dumps(summary, indent=1, ensure_ascii=False)) + "\n")
print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=1))
