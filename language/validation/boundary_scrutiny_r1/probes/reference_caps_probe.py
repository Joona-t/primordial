# SPDX-License-Identifier: Apache-2.0
"""Reference CLI configuration-file bound (1 MiB) with a small input file, so the input-file reader cannot mask it."""
import json, os, subprocess, sys, pathlib
probe = pathlib.Path(sys.argv[1]); pythons = sys.argv[2].split(",")
LANGUAGE = pathlib.Path("~/Documents/primordial/language").expanduser(); HOME = str(pathlib.Path.home())
env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
for py in pythons:
    ver = subprocess.run([py, "-c", "import sys;print(sys.version.split()[0])"], capture_output=True, text=True).stdout.strip()
    lock = probe / ("main-%s.lock" % ver)
    for caps in ("caps-1mib.json", "caps-1mib+1.json"):
        store = probe / ("ref-small-%s-%s.sqlite" % (ver, caps)); store.unlink(missing_ok=True)
        p = subprocess.run([py, "-m", "primordial", "run", str(probe / "main.prm"), "--json", "--input-file", str(probe / "small.json"),
                            "--store", str(store), "--run-id", "c", "--capabilities", str(probe / caps), "--lock", str(lock)],
                           cwd=LANGUAGE, env=env, capture_output=True, text=True, timeout=300)
        out = json.loads(p.stdout.strip().splitlines()[-1])
        if "diagnostic" in out: out = {"status": out["status"], "code": out["diagnostic"]["code"], "message": out["diagnostic"]["message"]}
        print(json.dumps({"engine": "reference", "python": ver, "probe": "capabilities-file (small input)", "file": caps, "size": os.path.getsize(probe / caps), "out": out, "exit": p.returncode, "stderr": p.stderr[-200:].replace(HOME, "~"), "store_exists": store.exists()}))
