"""Repair-lane probe: run the rebuilt Rust baselines on every run-1 input and compare
with the recorded goldens using a type-strict comparator; check the --timing stderr
line parses and stdout is unchanged by it."""
import json, subprocess, sys, tempfile, os
from pathlib import Path
RUN1 = Path(sys.argv[1]); BIN = Path(sys.argv[2]); CAPS = Path(sys.argv[3])
goldens = json.load(open(RUN1 / "goldens.json"))

def typed(v):
    if isinstance(v, bool): return ("bool", v)
    if isinstance(v, int): return ("int", v)
    if isinstance(v, float): return ("float", v)
    if isinstance(v, str): return ("str", v)
    if v is None: return ("null",)
    if isinstance(v, list): return ("list", tuple(typed(x) for x in v))
    if isinstance(v, dict): return ("dict", tuple(sorted((k, typed(x)) for k, x in v.items())))
    return ("other", repr(v))

def plain(v):
    if isinstance(v, dict):
        if "tag" in v and "values" in v:
            return plain(v["values"][0]) if v["tag"] == "Ok" else {"Err": plain(v["values"][0])}
        return {k: plain(x) for k, x in v.items()}
    if isinstance(v, list): return [plain(x) for x in v]
    return v

bad = 0; timed = 0
with tempfile.TemporaryDirectory() as tmp:
    for case in goldens:
        fam = case["family"]; inp = RUN1 / "inputs" / (case["id"] + ".json")
        cmd = [str(BIN / ("bench-" + fam)), "--json", "--input-file", str(inp), "--timing"]
        if fam == "durable":
            cmd += ["--store", f"{tmp}/{case['id']}.sqlite", "--run-id", "bench", "--capabilities", str(CAPS), "--max-calls", str(case["size"] + 1)]
        p = subprocess.run(cmd, capture_output=True, text=True)
        out = json.loads(p.stdout.strip().splitlines()[-1])
        g = case["golden"]
        if g["status"] == "complete":
            obs = {"status": "complete", "value": plain(out.get("value"))}
            exp = {"status": "complete", "value": g["value"]}
            ok = typed(obs) == typed(exp) and p.returncode == 0
        else:
            ok = out.get("status") == "error" and out["diagnostic"]["code"] == g["code"] and p.returncode == 1
        tl = [l for l in p.stderr.splitlines() if l.startswith('{"timing"')]
        t = json.loads(tl[-1])["timing"] if tl else None
        if g["status"] == "complete":
            ok = ok and t is not None and t["schema"] == "primordial-timing-1" and all(isinstance(t[k], float) for k in ("startup_cpu_seconds", "kernel_cpu_seconds", "kernel_wall_seconds"))
            timed += t is not None
        # stdout must be identical without --timing
        q = subprocess.run([c for c in cmd if c != "--timing"], capture_output=True, text=True) if fam != "durable" else None
        same = (q is None) or (q.stdout == p.stdout and q.stderr == "")
        ok = ok and same
        bad += not ok
        print("%-22s %-5s exit=%d golden=%s timing=%s" % (case["id"], "OK" if ok else "FAIL", p.returncode, g["status"],
              ("cpu=%.6f wall=%.6f startup=%.6f" % (t["kernel_cpu_seconds"], t["kernel_wall_seconds"], t["startup_cpu_seconds"])) if t else "none"))
print("cases=%d failures=%d with_timing=%d" % (len(goldens), bad, timed))
sys.exit(1 if bad else 0)
