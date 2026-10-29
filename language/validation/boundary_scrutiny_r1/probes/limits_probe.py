# SPDX-License-Identifier: Apache-2.0
"""boundary_scrutiny_r1: limits that must NOT have moved, and the symlink-loop fix, through both engines' real CLIs.

artifact.prm: remember(text of exactly 1 MiB / 1 MiB + 1) -> artifact id / E_LIMIT "Text exceeds 1 MiB".
reader.prm:   read_text on a self-referential symlink (loop), a plain file, exactly 1 MiB, 1 MiB + 1.
Usage: python3 limits_probe.py <limits dir> <python interpreters, comma-separated>
"""
import hashlib, json, os, subprocess, sys, pathlib
d = pathlib.Path(sys.argv[1]); pythons = sys.argv[2].split(",")
LANGUAGE = pathlib.Path("~/Documents/primordial/language").expanduser(); HOME = str(pathlib.Path.home())
env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
def aid(text): return "sha256:" + hashlib.sha256(json.dumps({"sources": [], "text": text}, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
expected = {("artifact", "art-exact"): {"status": "complete", "result": {"$opaque": "Artifact<Text>", "id": aid("a" * 1048576)}},
            ("artifact", "art-over"): {"status": "error", "code": "E_LIMIT", "message": "Text exceeds 1 MiB"},
            ("artifact", "art-small"): {"status": "complete", "result": {"$opaque": "Artifact<Text>", "id": aid("a" * 8)}},
            ("reader", "rd-loop"): {"status": "complete", "result": {"tag": "Err", "values": ["E_FILE_READ"]}},
            ("reader", "rd-plain"): {"status": "complete", "result": {"tag": "Ok", "values": ["hello\n"]}},
            ("reader", "rd-exact"): {"status": "complete", "result": {"tag": "Ok", "values": ["e" * 1048576]}},
            ("reader", "rd-over"): {"status": "complete", "result": {"tag": "Err", "values": ["E_LIMIT"]}}}
def norm(stdout):
    o = json.loads(stdout.strip().splitlines()[-1])
    if "diagnostic" in o: return {"status": o["status"], "code": o["diagnostic"]["code"], "message": o["diagnostic"]["message"]}
    r = o.get("result"); 
    if isinstance(r, dict) and "$type" in r: r = {k: v for k, v in r.items() if k != "$type"}
    return {"status": o["status"], "result": r}
def show(v):
    s = json.dumps(v, ensure_ascii=False); return s if len(s) < 160 else s[:120] + "...(%d chars)" % len(s)
results = {}
for prog, inp in expected:
    for engine in ["native"] + pythons:
        tag = engine if engine == "native" else subprocess.run([engine, "-c", "import sys;print(sys.version.split()[0])"], capture_output=True, text=True).stdout.strip()
        store = d / ("%s-%s-%s.sqlite" % (prog, inp, tag.replace("/", "_"))); store.unlink(missing_ok=True)
        if engine == "native":
            cmd = [str(d / ("native-" + prog)), "--json", "--input-file", str(d / (inp + ".json")), "--store", str(store), "--run-id", "r", "--capabilities", str(d / "caps.json")]
        else:
            cmd = [engine, "-m", "primordial", "run", str(d / (prog + ".prm")), "--json", "--input-file", str(d / (inp + ".json")), "--store", str(store), "--run-id", "r", "--capabilities", str(d / "caps.json"), "--lock", str(d / (prog + ".lock"))]
        p = subprocess.run(cmd, cwd=str(LANGUAGE), env=env, capture_output=True, text=True, timeout=600)
        try: got = norm(p.stdout)
        except Exception as e: got = {"unparseable": p.stdout[-200:], "err": str(e)}
        ok = got == expected[(prog, inp)] and p.returncode == (0 if got.get("status") == "complete" else 1) and "Traceback" not in p.stderr
        results[(prog, inp, tag)] = got
        print(json.dumps({"program": prog, "input": inp, "engine": tag, "verdict": "PASS" if ok else "FAIL", "exit": p.returncode, "got": show(got), "stderr": p.stderr[-200:].replace(HOME, "~"), "store_exists": store.exists()}, ensure_ascii=False), flush=True)
# engines agree with each other byte for byte on the normalized result?
for prog, inp in expected:
    vals = {tag: json.dumps(v, sort_keys=True) for (pg, ip, tag), v in results.items() if (pg, ip) == (prog, inp)}
    print(json.dumps({"program": prog, "input": inp, "engines_agree": len(set(vals.values())) == 1}))
