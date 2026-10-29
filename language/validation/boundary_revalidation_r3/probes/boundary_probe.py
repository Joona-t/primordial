# SPDX-License-Identifier: Apache-2.0
"""boundary_revalidation_r3: the 16 MiB host input boundary and host-JSON strictness through both engines' real CLIs.

Usage: python3 boundary_probe.py <probe dir> <language dir> <pythons, comma> <out jsonl>
Every file in manifest.json runs on the native binary and on every reference interpreter; one JSON row per run with the full
stdout object, exit, stderr tail, wall seconds and my verdict against manifest expected values; then an agreement row per file
(status, code, message, value, exit; `diagnostic.source` and E_HOST_IO OS strings reported separately). Then the durable path.
"""
import json, os, pathlib, subprocess, sys, time
probe = pathlib.Path(sys.argv[1]); lang = pathlib.Path(sys.argv[2]); pythons = sys.argv[3].split(","); out = open(sys.argv[4], "w")
HOME = str(pathlib.Path.home()); man = json.load(open(probe / "manifest.json")); expected = man["expected"]
# attempt 1 crashed here: the builder stores three complete-case values as bare integers; normalise (fixture error, kept in logs)
expected = {k: ({"status": "complete", "value": v} if isinstance(v, int) else v) for k, v in expected.items()}
env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
def tilde(s): return s.replace(HOME, "~") if isinstance(s, str) else s
def emit(**row):
    line = json.dumps(row, ensure_ascii=False, sort_keys=True, default=str).replace(HOME, "~"); out.write(line + "\n"); out.flush()
def run(cmd, cwd):
    t = time.perf_counter()
    try: p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired: return {"timeout": True}, -999, "", time.perf_counter() - t
    wall = time.perf_counter() - t
    lines = p.stdout.strip().splitlines()
    try: o = json.loads(lines[-1]) if lines else None
    except ValueError: o = {"raw": p.stdout[-300:]}
    return o, p.returncode, tilde(p.stderr[-300:]), wall
def judge(o, code, exp):
    if exp is None or o is None: return None
    if exp["status"] == "complete": return o.get("status") == "complete" and o.get("value") == exp["value"] and code == 0
    d = o.get("diagnostic") or {}
    ok = o.get("status") == "error" and d.get("code") == exp["code"] and code == 1
    if "message" in exp: ok = ok and d.get("message") == exp["message"]
    return ok
def key(o, code):
    if o is None: return None
    d = o.get("diagnostic") or {}
    return (o.get("status"), d.get("code"), None if d.get("code") == "E_HOST_IO" else d.get("message"), o.get("value"), code)
versions = {py: subprocess.run([py, "-c", "import sys;print(sys.version.split()[0])"], capture_output=True, text=True).stdout.strip() for py in pythons}
files = ["under16.json", "exact16.json", "over16.json", "invalid-utf8.json", "invalid-utf8-big.json", "truncated-utf8-over.json", "over16-link.json",
         "loop.json", "cycle-a.json", "adir", "missing.json", "/dev/zero", "flood-open.json", "flood-pairs.json", "flood-string.json"]
files += sorted(n for n in man["sizes"] if n.startswith("m-")) + sorted(n for n in man["sizes"] if n.startswith("n-"))
for name in ("over16-link.json", "loop.json", "cycle-a.json", "adir", "missing.json", "/dev/zero"):
    expected.setdefault(name, None)
expected["over16-link.json"] = {"status": "error", "code": "E_LIMIT", "message": "Host input file exceeds 16 MiB"}
expected["/dev/zero"] = expected["over16-link.json"]
for name in ("loop.json", "cycle-a.json", "adir", "missing.json"): expected[name] = {"status": "error", "code": "E_HOST_IO"}
expected["flood-open.json"] = expected["flood-pairs.json"] = {"status": "error", "code": "E_INPUT", "message": "Inputs must be valid JSON"}
expected["flood-string.json"] = {"status": "complete", "value": man["sizes"]["flood-string.json"] - 8}
results = {}; totals = {"runs": 0, "judged": 0, "pass": 0, "fail": 0, "tracebacks": 0}
for name in files:
    prog = "num" if name.startswith("n-") else "main"
    f = name if name.startswith("/") else str(probe / name); exp = expected.get(name)
    o, code, err, wall = run([str(probe / f"{prog}-native"), "--json", "--input-file", f], str(probe))
    v = judge(o, code, exp); results[(name, "native")] = (o, code)
    totals["runs"] += 1; totals["tracebacks"] += ("Traceback" in err or "panicked" in err)
    if v is not None: totals["judged"] += 1; totals["pass" if v else "fail"] += 1
    emit(engine="native", file=name, size=man["sizes"].get(name), out=o, exit=code, stderr=err, wall=round(wall, 3), expected=exp, verdict=v)
    for py in pythons:
        o, code, err, wall = run([py, "-m", "primordial", "run", str(probe / f"{prog}.prm"), "--json", "--input-file", f], str(lang))
        v = judge(o, code, exp); results[(name, versions[py])] = (o, code)
        totals["runs"] += 1; totals["tracebacks"] += ("Traceback" in err)
        if v is not None: totals["judged"] += 1; totals["pass" if v else "fail"] += 1
        emit(engine="reference", python=versions[py], file=name, out=o, exit=code, stderr=err, wall=round(wall, 3), expected=exp, verdict=v)
agree = 0; disagree = []
for name in files:
    rows = {k[1]: results[k] for k in results if k[0] == name}; nat = rows.pop("native")
    same = {v: key(r[0], r[1]) == key(nat[0], nat[1]) for v, r in rows.items()}
    src_same = {v: json.dumps(r[0], sort_keys=True) == json.dumps(nat[0], sort_keys=True) for v, r in rows.items()}
    ok = all(same.values()); agree += ok
    if not ok: disagree.append(name)
    emit(agreement=name, engines_agree=ok, per_python=same, full_json_identical=src_same, native=key(nat[0], nat[1]), reference={v: key(r[0], r[1]) for v, r in rows.items()})
# durable path: over16 with store+lock (no store), exact16 with lock (store), exact16 without lock (E_LOCK_REQUIRED, no store), both engines
durable = []
for name in ("over16.json", "exact16.json"):
    for lock in (True, False):
        st = probe / f"native-{name}-{'lock' if lock else 'nolock'}.sqlite"; st.unlink(missing_ok=True)
        cmd = [str(probe / "main-native"), "--json", "--input-file", str(probe / name), "--store", str(st), "--run-id", "r1", "--allow", ""] + (["--lock", str(probe / "main.lock")] if lock else [])
        o, code, err, wall = run(cmd, str(probe)); durable.append(("native", name, lock, key(o, code), st.exists()))
        emit(engine="native", probe="durable", file=name, lock=lock, out=o, exit=code, stderr=err, store_exists=st.exists())
        for py in pythons:
            st = probe / f"ref-{versions[py]}-{name}-{'lock' if lock else 'nolock'}.sqlite"; st.unlink(missing_ok=True)
            cmd = [py, "-m", "primordial", "run", str(probe / "main.prm"), "--json", "--input-file", str(probe / name), "--store", str(st), "--run-id", "r1"] + (["--lock", str(probe / "main.lock")] if lock else [])
            o, code, err, wall = run(cmd, str(lang)); durable.append((versions[py], name, lock, key(o, code), st.exists()))
            emit(engine="reference", python=versions[py], probe="durable", file=name, lock=lock, out=o, exit=code, stderr=err, store_exists=st.exists())
emit(summary=totals, files=len(files), engines_agree=agree, disagree=disagree, durable=durable)
print(json.dumps({"totals": totals, "files": len(files), "agree": agree, "disagree": disagree}, indent=1))
for d in durable: print("durable", d)
