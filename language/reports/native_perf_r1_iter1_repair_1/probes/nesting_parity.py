# SPDX-License-Identifier: Apache-2.0
"""native_perf_r1 repair 1: runtime-value nesting edge, reference vs a compiled binary (P1 of bench_scrutiny_r2_iter1).

Runs the validator's nest127/nest128 programs on both engines with the record field nested to its declared depth and
either scalars `[1, 2]` or an empty list innermost, through every entry, and compares exit code and the JSON result after
one normalization (`diagnostic.source` set aside: `primordial-source://…` on the binary vs the file path on the reference,
by design). Usage: python3 nesting_parity.py <label> <nest127-binary> <nest128-binary> <results.json>
"""
import json, pathlib, subprocess, sys
label, bin127, bin128, out = sys.argv[1:5]
LANG = pathlib.Path(__file__).resolve().parents[3]
PY = str(pathlib.Path.home() / ".local" / "bin" / "python3.11")
PROGRAMS = LANG / "validation" / "bench_scrutiny_r2_iter1" / "probes" / "programs"
HOME = str(pathlib.Path.home())
tilde = lambda s: s.replace(HOME, "~") if isinstance(s, str) else s

def nested(depth, leaf):
    v = leaf
    for _ in range(depth - 1):
        v = [v]
    return v

def last_json(stdout):
    lines = [l for l in stdout.splitlines() if l.strip()]
    try:
        return json.loads(lines[-1]) if lines else None
    except ValueError:
        return None

def normalize(obj):
    if isinstance(obj, dict) and isinstance(obj.get("diagnostic"), dict):
        obj = dict(obj); obj["diagnostic"] = {k: v for k, v in obj["diagnostic"].items() if k != "source"}
    return json.dumps(obj, sort_keys=True, ensure_ascii=False) if obj is not None else None

def run(cmd):
    done = subprocess.run(cmd, cwd=LANG, capture_output=True, text=True, timeout=300)
    return done.returncode, normalize(last_json(done.stdout)), tilde(done.stderr[-300:])

records = []
for k, binary, entries in ((127, bin127, ("plain", "inner", "main", "cat")), (128, bin128, ("plain", "inner", "main", "cat"))):
    prm = PROGRAMS / ("nest%d.prm" % k)
    for leaf_name, leaf in (("scalars", [1, 2]), ("empty-innermost", [])):
        inputs = json.dumps({"r": {"$type": "nest%d::R" % k, "fields": {"xs": nested(k, leaf)}}})
        for entry in entries:
            ref = run([PY, "-m", "primordial", "run", str(prm), "--json", "--inputs", inputs, "--entry", entry])
            nat = run([binary, "--json", "--inputs", inputs, "--entry", entry])
            rec = {"id": "nest%d-%s-%s" % (k, leaf_name, entry), "equal": ref[0] == nat[0] and ref[1] is not None and ref[1] == nat[1],
                   "reference": {"exit": ref[0], "normalized": ref[1], "stderr": ref[2]}, "native": {"exit": nat[0], "normalized": nat[1], "stderr": nat[2]}}
            records.append(rec)
            print(rec["id"], "equal" if rec["equal"] else "UNEQUAL", "| REF", ref[0], (ref[1] or ref[2])[:110], "| NAT", nat[0], (nat[1] or nat[2])[:110], flush=True)
summary = {"label": label, "cases": len(records), "equal": sum(r["equal"] for r in records), "unequal": [r["id"] for r in records if not r["equal"]],
           "binaries": {"nest127": tilde(bin127), "nest128": tilde(bin128)}}
json.dump({"summary": summary, "records": records}, open(out, "w"), indent=1, ensure_ascii=False)
print(json.dumps(summary))
