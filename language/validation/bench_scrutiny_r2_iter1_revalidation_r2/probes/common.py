# SPDX-License-Identifier: Apache-2.0
"""bench_scrutiny_r2_iter1_revalidation_r2 (copied from validation/bench_scrutiny_r2_iter1_revalidation_r1/probes/common.py, unchanged logic; only this docstring line and, in common.py, the scratch path differ): shared helper for the parity probes. Compiles a program natively through the real CLI,
locks it, runs the reference interpreter and the compiled binary with the same arguments and compares the JSON
outputs after one normalization (keys sorted; `diagnostic.source` set aside because the binary reports a
`primordial-source://` URI where the reference reports the file path, by design). Exit codes are compared too."""
import json, os, pathlib, subprocess, sys, time
REPO = pathlib.Path.home() / "Documents" / "primordial"; LANG = REPO / "language"
PY = str(pathlib.Path.home() / ".local" / "bin" / "python3.11")
SCRATCH = pathlib.Path("/private/tmp/bench_scrutiny_r2_iter1_revalidation_r2/parity"); SCRATCH.mkdir(parents=True, exist_ok=True)
HERE = pathlib.Path(__file__).resolve().parent; PROGRAMS = HERE / "programs"
HOME = str(pathlib.Path.home())
tilde = lambda s: s.replace(HOME, "~") if isinstance(s, str) else s
ENV = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME"}}
ENV["PYTHONPATH"] = str(LANG); ENV["PRIMORDIAL_CARGO_TARGET_DIR"] = "/private/tmp/primordial-native-readiness/target"

def cli(*args, cwd=LANG, timeout=600, stdin=None):
    done = subprocess.run([PY, "-m", "primordial", *args], cwd=cwd, env=ENV, capture_output=True, text=True, timeout=timeout, input=stdin)
    return done

def last_json(stdout):
    lines = [l for l in stdout.splitlines() if l.strip()]
    if not lines: return None
    try: return json.loads(lines[-1])
    except ValueError: return None

def check(prm):
    done = cli("check", str(prm), "--json")
    return done.returncode, last_json(done.stdout), done.stderr[-400:]

def compile_native(prm, name):
    out = SCRATCH / "bin" / name; out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists(): out.unlink()
    done = cli("compile", str(prm), "--json", "--output", str(out), "--no-notices", timeout=1800)
    return out, last_json(done.stdout), done.returncode

def lock(prm, name):
    path = SCRATCH / "locks" / (name + ".lock"); path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists(): path.unlink()
    done = cli("lock", str(prm), "--json", "--output", str(path))
    return path, last_json(done.stdout)

def normalize(stdout):
    obj = last_json(stdout)
    if obj is None: return None, None
    source = None
    if isinstance(obj, dict) and isinstance(obj.get("diagnostic"), dict) and "source" in obj["diagnostic"]:
        source = obj["diagnostic"].pop("source")
    return json.dumps(obj, sort_keys=True, ensure_ascii=False), source

def run_ref(prm, args, timeout=600):
    t0 = time.time(); done = cli("run", str(prm), "--json", *args, timeout=timeout)
    return {"exit": done.returncode, "stdout": done.stdout[-4000:], "stderr": done.stderr[-800:], "seconds": round(time.time() - t0, 3)}

def run_native(binary, args, timeout=600, cwd=None):
    t0 = time.time()
    done = subprocess.run([str(binary), "--json", *args], cwd=cwd or LANG, env=ENV, capture_output=True, text=True, timeout=timeout)
    return {"exit": done.returncode, "stdout": done.stdout[-4000:], "stderr": done.stderr[-800:], "seconds": round(time.time() - t0, 3)}

def compare(case_id, prm, binary, args, timeout=600, note=None):
    ref = run_ref(prm, args, timeout); nat = run_native(binary, args, timeout)
    rn, rs = normalize(ref["stdout"]); nn, ns = normalize(nat["stdout"])
    rec = {"id": case_id, "program": prm.name, "args": [tilde(a) if len(a) < 300 else "<%d chars>" % len(a) for a in args],
           "reference": {"exit": ref["exit"], "normalized": rn, "source": rs, "seconds": ref["seconds"], "stderr": tilde(ref["stderr"])},
           "native": {"exit": nat["exit"], "normalized": nn, "source": ns, "seconds": nat["seconds"], "stderr": tilde(nat["stderr"])},
           "equal": rn is not None and rn == nn and ref["exit"] == nat["exit"]}
    if note: rec["note"] = note
    return rec

def write_results(path, records, extra=None):
    summary = {"cases": len(records), "equal": sum(1 for r in records if r["equal"]), "unequal": [r["id"] for r in records if not r["equal"]]}
    if extra: summary.update(extra)
    json.dump({"summary": summary, "records": records}, open(path, "w"), indent=1, ensure_ascii=False, default=str)
    return summary
