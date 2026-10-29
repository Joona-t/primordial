# SPDX-License-Identifier: Apache-2.0
"""boundary_scrutiny_r1: input-file edge shapes on the native binary, the current reference CLI and a scratch copy of
the reference with the lane's pending main-input-file.patch applied (what will land when __main__.py is switched)."""
import json, os, subprocess, sys, pathlib
probe = pathlib.Path(sys.argv[1]); native = sys.argv[2]; py = sys.argv[3]; patched = sys.argv[4]
LANGUAGE = pathlib.Path("~/Documents/primordial/language").expanduser(); HOME = str(pathlib.Path.home())
def norm(stdout):
    try: o = json.loads(stdout.strip().splitlines()[-1])
    except (ValueError, IndexError): return {"raw": stdout[-200:]}
    if "diagnostic" in o: return {"status": o["status"], "code": o["diagnostic"]["code"], "message": o["diagnostic"]["message"]}
    return {"status": o.get("status"), "value": o.get("value")}
shapes = ["exact16.json", "over16.json", "invalid-utf8.json", "adir", "missing.json", "small.json"]
for shape in shapes:
    f = str(probe / shape); row = {"file": shape}
    for engine in ("native", "reference-current", "reference-patched"):
        if engine == "native": cmd, cwd, env = [native, "--json", "--input-file", f], str(probe), dict(os.environ)
        else:
            env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
            cwd = str(LANGUAGE) if engine == "reference-current" else patched
            cmd = [py, "-m", "primordial", "run", str(probe / "main.prm"), "--json", "--input-file", f]
        p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=300)
        row[engine] = {"out": norm(p.stdout), "exit": p.returncode, "stderr": p.stderr[-120:].replace(HOME, "~")}
    row["native_equals_patched"] = row["native"]["out"] == row["reference-patched"]["out"] and row["native"]["exit"] == row["reference-patched"]["exit"]
    print(json.dumps(row, ensure_ascii=False), flush=True)
