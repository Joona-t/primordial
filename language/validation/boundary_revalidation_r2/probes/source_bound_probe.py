# SPDX-License-Identifier: Apache-2.0
"""boundary_revalidation_r2 (copied from boundary_revalidation_r1, unchanged logic): source file bound 1 MiB (unchanged), through `check` on both interpreters and `compile`.

First attempt (limits_probe.py) padded the module with a `//` comment, which Primordial does not have (SPEC: `#` starts a
line comment), so `check` answered E_PARSE "Expected declaration" on the exact-size file: a fixture error, kept in the
log. This probe pads with `#` and re-runs. Usage: python3 source_bound_probe.py <probe dir> <pythons, comma> [compile]
"""
import json, os, subprocess, sys, pathlib
probe = pathlib.Path(sys.argv[1]); pythons = sys.argv[2].split(","); do_compile = len(sys.argv) > 3
LANGUAGE = pathlib.Path("~/Documents/primordial/language").expanduser(); HOME = str(pathlib.Path.home())
env_ref = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
MIB = 1048576
src = b"module main;\ntask main(x:Text)->I64 effects[]{return text_len(x);}\n# "
(probe / "source-exact.prm").write_bytes(src + b"p" * (MIB - len(src) - 1) + b"\n")
(probe / "source-over.prm").write_bytes(src + b"p" * (MIB - len(src)) + b"\n")
assert os.path.getsize(probe / "source-exact.prm") == MIB and os.path.getsize(probe / "source-over.prm") == MIB + 1
def last_json(stdout):
    lines = stdout.strip().splitlines(); return json.loads(lines[-1]) if lines else None
def norm(o):
    if o and "diagnostic" in o: return {"status": o["status"], "code": o["diagnostic"]["code"], "message": o["diagnostic"]["message"]}
    return {"status": o and o.get("status")}
def emit(**row): print(json.dumps({k: (v.replace(HOME, "~") if isinstance(v, str) else v) for k, v in row.items()}, sort_keys=True), flush=True)
for name in ("source-exact.prm", "source-over.prm"):
    exp = {"status": "checked"} if name == "source-exact.prm" else {"status": "error", "code": "E_LIMIT", "message": "Source exceeds 1 MiB"}
    for py in pythons:
        v = subprocess.run([py, "-c", "import sys;print(sys.version.split()[0])"], capture_output=True, text=True).stdout.strip()
        p = subprocess.run([py, "-m", "primordial", "check", str(probe / name), "--json"], cwd=LANGUAGE, env=env_ref, capture_output=True, text=True, timeout=600)
        got = norm(last_json(p.stdout))
        emit(probe="source-bound check", file=name, size=os.path.getsize(probe / name), python=v, got=got, expected=exp, exit=p.returncode, verdict="PASS" if got == exp and p.returncode == (0 if exp["status"] == "checked" else 1) else "FAIL", stderr=p.stderr[-200:])
    if do_compile:
        out = probe / ("bin-" + name)
        if out.exists(): out.unlink()
        p = subprocess.run([pythons[0], "-m", "primordial", "compile", str(probe / name), "--json", "--output", str(out)], cwd=LANGUAGE, env=env_ref, capture_output=True, text=True, timeout=900)
        got = norm(last_json(p.stdout)); exp_c = {"status": "compiled"} if name == "source-exact.prm" else exp
        o = last_json(p.stdout) or {}
        emit(probe="source-bound compile", file=name, got=got, expected=exp_c, exit=p.returncode, binary_sha256=o.get("binary_sha256"), verdict="PASS" if got == exp_c and p.returncode == (0 if name == "source-exact.prm" else 1) else "FAIL", stderr=p.stderr[-200:])
