# SPDX-License-Identifier: Apache-2.0
"""boundary_revalidation_r2 (copied from boundary_revalidation_r1, unchanged logic): the 16 MiB host input boundary through both engines' real CLIs, full JSON compared.

Usage: python3 boundary_probe.py <probe dir> <python interpreters, comma-separated>
The probe dir holds the files from build_probe_files.py, `native` (compiled main.prm) and main-<ver>.lock.
Prints one JSON line per run (engine, file, full stdout JSON, exit, stderr tail, store exists) and, at the end,
one line per file saying whether native and every reference interpreter printed byte-identical stdout JSON.
"""
import json, os, subprocess, sys, pathlib
probe = pathlib.Path(sys.argv[1]); pythons = sys.argv[2].split(",")
LANGUAGE = pathlib.Path("~/Documents/primordial/language").expanduser(); HOME = str(pathlib.Path.home())
manifest = json.load(open(probe / "manifest.json")); expected = manifest["expected_values"]
native = str(probe / "native")
env_ref = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
def tilde(s): return s.replace(HOME, "~") if isinstance(s, str) else s
def run(cmd, cwd, env=None):
    p = subprocess.run(cmd, cwd=cwd, env=env or dict(os.environ), capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
    lines = p.stdout.strip().splitlines()
    try: out = json.loads(lines[-1]) if lines else None
    except ValueError: out = {"raw": p.stdout[-300:]}
    return out, p.returncode, tilde(p.stderr[-400:]), len(lines)
def emit(**row): print(json.dumps({k: tilde(v) for k, v in row.items()}, ensure_ascii=False, sort_keys=True), flush=True)
def expect_for(name):
    size = manifest["sizes"].get(name)
    if name in expected: return {"status": "complete", "value": expected[name]}
    if name in ("over16.json", "over16-ws.json", "over16-multibyte.json", "truncated-utf8-over.json", "/dev/zero", "over16-link.json"):
        return {"status": "error", "code": "E_LIMIT", "message": "Host input file exceeds 16 MiB"}
    if name in ("invalid-utf8.json", "invalid-utf8-big.json"): return {"status": "error", "code": "E_ENCODING", "message": "Input file must be valid UTF-8"}
    if name in ("empty.json", "not-json.json", "bom.json"): return {"status": "error", "code": "E_INPUT", "message": "Inputs must be valid JSON"}
    if name in ("adir", "missing.json"): return {"status": "error", "code": "E_HOST_IO"}
    return None
def judge(out, code, exp):
    if exp is None or out is None: return None
    if exp["status"] == "complete": return out.get("status") == "complete" and out.get("value") == exp["value"] and code == 0
    d = out.get("diagnostic") or {}
    ok = out.get("status") == "error" and d.get("code") == exp["code"] and code == 1
    if "message" in exp: ok = ok and d.get("message") == exp["message"]
    return ok
# a symlink to the over-limit file: the bound follows the link
link = probe / "over16-link.json"
if not link.is_symlink(): link.symlink_to("over16.json")
shapes = ["under16.json", "exact16.json", "over16.json", "over16-ws.json", "exact16-ws.json", "exact16-multibyte.json", "over16-multibyte.json",
          "invalid-utf8.json", "invalid-utf8-big.json", "truncated-utf8-over.json", "bom.json", "empty.json", "not-json.json", "small.json",
          "adir", "missing.json", "over16-link.json", "/dev/zero"]
results = {}
versions = {}
for py in pythons:
    versions[py] = subprocess.run([py, "-c", "import sys;print(sys.version.split()[0])"], capture_output=True, text=True).stdout.strip()
for name in shapes:
    f = name if name.startswith("/") else str(probe / name); exp = expect_for(name)
    out, code, err, nlines = run([native, "--json", "--input-file", f], str(probe))
    results[(name, "native")] = (out, code)
    emit(engine="native", probe="input-file", file=name, size=manifest["sizes"].get(name), out=out, exit=code, stderr=err, stdout_lines=nlines, expected=exp, verdict=judge(out, code, exp))
    for py in pythons:
        out, code, err, nlines = run([py, "-m", "primordial", "run", str(probe / "main.prm"), "--json", "--input-file", f], str(LANGUAGE), env_ref)
        results[(name, versions[py])] = (out, code)
        emit(engine="reference", python=versions[py], probe="input-file", file=name, out=out, exit=code, stderr=err, stdout_lines=nlines, expected=exp, verdict=judge(out, code, exp))
# durable path, both engines, with the lockfile (new identities need --lock on both engines now): refused input leaves no store
for name in ("over16.json", "exact16.json"):
    store = probe / ("native-%s.sqlite" % name); store.unlink(missing_ok=True)
    out, code, err, _ = run([native, "--json", "--input-file", str(probe / name), "--store", str(store), "--run-id", "r1", "--allow", "", "--lock", str(probe / ("main-%s.lock" % versions[pythons[0]]))], str(probe))
    emit(engine="native", probe="input-file+store+lock", file=name, out=out, exit=code, stderr=err, store_exists=store.exists(), verdict=judge(out, code, expect_for(name)) and (store.exists() == (name == "exact16.json")))
    # and without --lock: is the input bound judged before the lock requirement?
    store2 = probe / ("native-nolock-%s.sqlite" % name); store2.unlink(missing_ok=True)
    out, code, err, _ = run([native, "--json", "--input-file", str(probe / name), "--store", str(store2), "--run-id", "r1", "--allow", ""], str(probe))
    emit(engine="native", probe="input-file+store-nolock", file=name, out=out, exit=code, stderr=err, store_exists=store2.exists())
    for py in pythons:
        v = versions[py]; lock = probe / ("main-%s.lock" % v)
        store = probe / ("ref-%s-%s.sqlite" % (v, name)); store.unlink(missing_ok=True)
        out, code, err, _ = run([py, "-m", "primordial", "run", str(probe / "main.prm"), "--json", "--input-file", str(probe / name), "--store", str(store), "--run-id", "r1", "--lock", str(lock)], str(LANGUAGE), env_ref)
        emit(engine="reference", python=v, probe="input-file+store+lock", file=name, out=out, exit=code, stderr=err, store_exists=store.exists(), verdict=judge(out, code, expect_for(name)) and (store.exists() == (name == "exact16.json")))
        store2 = probe / ("ref-nolock-%s-%s.sqlite" % (v, name)); store2.unlink(missing_ok=True)
        out, code, err, _ = run([py, "-m", "primordial", "run", str(probe / "main.prm"), "--json", "--input-file", str(probe / name), "--store", str(store2), "--run-id", "r1"], str(LANGUAGE), env_ref)
        emit(engine="reference", python=v, probe="input-file+store-nolock", file=name, out=out, exit=code, stderr=err, store_exists=store2.exists())
# identical JSON across engines?
print("---- engine agreement on the full stdout JSON object and exit status ----")
for name in shapes:
    rows = {k[1]: results[k] for k in results if k[0] == name}
    nat = rows.pop("native")
    same = {v: (json.dumps(r[0], sort_keys=True) == json.dumps(nat[0], sort_keys=True) and r[1] == nat[1]) for v, r in rows.items()}
    emit(file=name, native_json=nat[0], identical_json_and_exit=same, codes_equal=all((r[0] or {}).get("diagnostic", {}).get("code") == (nat[0] or {}).get("diagnostic", {}).get("code") for r in rows.values()))
