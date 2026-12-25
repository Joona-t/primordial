# SPDX-License-Identifier: Apache-2.0
"""boundary_revalidation_r2 (copied from boundary_revalidation_r1, unchanged logic): limits that must NOT have moved, and the symlink-loop fix, through both engines' real CLIs.

Usage: python3 limits_probe.py <limits dir> <probe dir (main.prm, native, locks, caps-1mib files, source-*.prm)> <python interpreters, comma-separated>
Builds its own programs and resources (own files, own expected values), compiles them natively (shared Cargo cache),
mints locks, then runs: `remember` text 1 MiB exact / +1; `read_text` on a symlink loop, a plain file, exactly 1 MiB,
1 MiB + 1; host configuration file 1 MiB exact / +1 (main.prm, small input); source file 1 MiB exact / +1 (`check`,
`compile`). Every expected value is computed here, not taken from any receipt.
"""
import hashlib, json, os, subprocess, sys, pathlib
d = pathlib.Path(sys.argv[1]); probe = pathlib.Path(sys.argv[2]); pythons = sys.argv[3].split(",")
LANGUAGE = pathlib.Path("~/Documents/primordial/language").expanduser(); HOME = str(pathlib.Path.home())
env_ref = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
MIB = 1048576
d.mkdir(parents=True, exist_ok=True); res = d / "res"; res.mkdir(exist_ok=True)
(d / "artifact.prm").write_text('module artifact;\n\nfn dbl(t: Text, n: I64) -> Text {\n  return if n == 0 { return t; } else { return dbl(text_join([t, t], ""), n - 1); };\n}\n\ntask main(n: I64, extra: Text) -> Artifact<Text> effects [store.write] {\n  return remember(text_join([dbl("a", n), extra], ""));\n}\n')
(d / "reader.prm").write_text('module reader;\n\ntask main(name: Text) -> Outcome<Text> effects [file.read] {\n  return read_text(name);\n}\n')
json.dump({"grants": {"store.write": ["default"], "file.read": ["loop", "plain", "exact", "over", "chain"]},
           "files": {"loop": "loop", "plain": "plain.txt", "exact": "exact.txt", "over": "over.txt", "chain": "chain-a"}, "root": "res"}, open(d / "caps.json", "w"))
for name, body in {"art-exact": {"n": 20, "extra": ""}, "art-over": {"n": 20, "extra": "b"}, "art-small": {"n": 3, "extra": ""},
                   "rd-loop": {"name": "loop"}, "rd-plain": {"name": "plain"}, "rd-exact": {"name": "exact"}, "rd-over": {"name": "over"}, "rd-chain": {"name": "chain"}}.items():
    (d / (name + ".json")).write_text(json.dumps(body))
loop = res / "loop"
if not loop.is_symlink(): loop.symlink_to("loop")
# a two-link cycle as well: chain-a -> chain-b -> chain-a
a, b = res / "chain-a", res / "chain-b"
if not a.is_symlink(): a.symlink_to("chain-b")
if not b.is_symlink(): b.symlink_to("chain-a")
(res / "plain.txt").write_text("hello\n"); (res / "exact.txt").write_bytes(b"e" * MIB); (res / "over.txt").write_bytes(b"e" * (MIB + 1))
assert os.path.getsize(res / "exact.txt") == MIB and os.path.getsize(res / "over.txt") == MIB + 1
def aid(text): return "sha256:" + hashlib.sha256(json.dumps({"sources": [], "text": text}, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
expected = {("artifact", "art-exact"): {"status": "complete", "result": {"$opaque": "Artifact<Text>", "id": aid("a" * MIB)}},
            ("artifact", "art-over"): {"status": "error", "code": "E_LIMIT", "message": "Text exceeds 1 MiB"},
            ("artifact", "art-small"): {"status": "complete", "result": {"$opaque": "Artifact<Text>", "id": aid("a" * 8)}},
            ("reader", "rd-loop"): {"status": "complete", "result": {"tag": "Err", "values": ["E_FILE_READ"]}},
            ("reader", "rd-chain"): {"status": "complete", "result": {"tag": "Err", "values": ["E_FILE_READ"]}},
            ("reader", "rd-plain"): {"status": "complete", "result": {"tag": "Ok", "values": ["hello\n"]}},
            ("reader", "rd-exact"): {"status": "complete", "result": {"tag": "Ok", "values": ["e" * MIB]}},
            ("reader", "rd-over"): {"status": "complete", "result": {"tag": "Err", "values": ["E_LIMIT"]}}}
def tilde(s): return s.replace(HOME, "~") if isinstance(s, str) else s
def emit(**row): print(json.dumps({k: tilde(v) for k, v in row.items()}, ensure_ascii=False, sort_keys=True), flush=True)
def last_json(stdout):
    lines = stdout.strip().splitlines()
    return json.loads(lines[-1]) if lines else None
def norm(o):
    if o is None: return None
    if "diagnostic" in o: return {"status": o["status"], "code": o["diagnostic"]["code"], "message": o["diagnostic"]["message"]}
    r = o.get("result")
    if isinstance(r, dict) and "$type" in r: r = {k: v for k, v in r.items() if k != "$type"}
    return {"status": o["status"], "result": r}
def show(v):
    s = json.dumps(v, ensure_ascii=False); return s if len(s) < 160 else s[:120] + "...(%d chars)" % len(s)
py0 = pythons[0]
versions = {py: subprocess.run([py, "-c", "import sys;print(sys.version.split()[0])"], capture_output=True, text=True).stdout.strip() for py in pythons}
# compile both programs natively and mint one lock per program (lock hash is interpreter-independent)
for prog in ("artifact", "reader"):
    out = d / ("native-" + prog)
    if out.exists(): out.unlink()
    p = subprocess.run([py0, "-m", "primordial", "compile", str(d / (prog + ".prm")), "--json", "--output", str(out)], cwd=LANGUAGE, env=env_ref, capture_output=True, text=True, timeout=900)
    o = last_json(p.stdout); emit(step="compile", program=prog, status=o and o.get("status"), binary_sha256=o and o.get("binary_sha256"), runtime_sources_sha256=o and o.get("runtime_sources_sha256"), exit=p.returncode, stderr=p.stderr[-200:])
    p = subprocess.run([py0, "-m", "primordial", "lock", str(d / (prog + ".prm")), "--json", "--output", str(d / (prog + ".lock"))], cwd=LANGUAGE, env=env_ref, capture_output=True, text=True, timeout=300)
    o = last_json(p.stdout); emit(step="lock", program=prog, status=o and o.get("status"), exit=p.returncode)
results = {}
for prog, inp in expected:
    for engine in ["native"] + pythons:
        tag = "native" if engine == "native" else versions[engine]
        store = d / ("%s-%s-%s.sqlite" % (prog, inp, tag)); store.unlink(missing_ok=True)
        if engine == "native":
            cmd = [str(d / ("native-" + prog)), "--json", "--input-file", str(d / (inp + ".json")), "--store", str(store), "--run-id", "r", "--capabilities", str(d / "caps.json"), "--lock", str(d / (prog + ".lock"))]
        else:
            cmd = [engine, "-m", "primordial", "run", str(d / (prog + ".prm")), "--json", "--input-file", str(d / (inp + ".json")), "--store", str(store), "--run-id", "r", "--capabilities", str(d / "caps.json"), "--lock", str(d / (prog + ".lock"))]
        p = subprocess.run(cmd, cwd=str(LANGUAGE), env=env_ref, capture_output=True, text=True, timeout=900)
        try: got = norm(last_json(p.stdout))
        except Exception as e: got = {"unparseable": p.stdout[-200:], "err": str(e)}
        exp = expected[(prog, inp)]
        ok = got == exp and p.returncode == (0 if got and got.get("status") == "complete" else 1) and "Traceback" not in p.stderr
        results[(prog, inp, tag)] = got
        emit(probe="limits", program=prog, input=inp, engine=tag, verdict="PASS" if ok else "FAIL", exit=p.returncode, got=show(got), expected=show(exp), stderr=p.stderr[-300:], store_exists=store.exists())
for prog, inp in expected:
    vals = {tag: json.dumps(v, sort_keys=True) for (pg, ip, tag), v in results.items() if (pg, ip) == (prog, inp)}
    emit(probe="limits-agreement", program=prog, input=inp, engines_agree=len(set(vals.values())) == 1)
# host configuration bound: main.prm, small input, caps 1 MiB exact / +1, all three engines, with --lock
for caps in ("caps-1mib.json", "caps-1mib+1.json"):
    exp = {"status": "complete", "result": 5} if caps == "caps-1mib.json" else {"status": "error", "code": "E_LIMIT", "message": "Host file exceeds 1 MiB"}
    for engine in ["native"] + pythons:
        tag = "native" if engine == "native" else versions[engine]
        lock = probe / ("main-%s.lock" % versions[py0])
        store = d / ("caps-%s-%s.sqlite" % (caps, tag)); store.unlink(missing_ok=True)
        if engine == "native": cmd = [str(probe / "native"), "--json", "--input-file", str(probe / "small.json"), "--store", str(store), "--run-id", "c", "--capabilities", str(probe / caps), "--lock", str(lock)]
        else: cmd = [engine, "-m", "primordial", "run", str(probe / "main.prm"), "--json", "--input-file", str(probe / "small.json"), "--store", str(store), "--run-id", "c", "--capabilities", str(probe / caps), "--lock", str(lock)]
        p = subprocess.run(cmd, cwd=str(LANGUAGE), env=env_ref, capture_output=True, text=True, timeout=600)
        got = norm(last_json(p.stdout))
        ok = got == exp and p.returncode == (0 if exp["status"] == "complete" else 1) and store.exists() == (exp["status"] == "complete")
        emit(probe="config-bound", file=caps, size=os.path.getsize(probe / caps), engine=tag, verdict="PASS" if ok else "FAIL", got=got, expected=exp, exit=p.returncode, store_exists=store.exists(), stderr=p.stderr[-200:])
# source bound: check (both interpreters) and compile (front end) on 1 MiB exact / +1
for src in ("source-exact.prm", "source-over.prm"):
    exp_check = {"status": "checked"} if src == "source-exact.prm" else {"status": "error", "code": "E_LIMIT", "message": "Source exceeds 1 MiB"}
    for py in pythons:
        p = subprocess.run([py, "-m", "primordial", "check", str(probe / src), "--json"], cwd=str(LANGUAGE), env=env_ref, capture_output=True, text=True, timeout=600)
        o = last_json(p.stdout); got = norm(o) if o and "diagnostic" in o else {"status": o and o.get("status")}
        ok = got == exp_check and p.returncode == (0 if exp_check["status"] == "checked" else 1)
        emit(probe="source-bound check", file=src, size=os.path.getsize(probe / src), python=versions[py], verdict="PASS" if ok else "FAIL", got=got, exit=p.returncode, stderr=p.stderr[-200:])
    outb = d / ("bin-" + src)
    if outb.exists(): outb.unlink()
    p = subprocess.run([py0, "-m", "primordial", "compile", str(probe / src), "--json", "--output", str(outb)], cwd=str(LANGUAGE), env=env_ref, capture_output=True, text=True, timeout=900)
    o = last_json(p.stdout); got = norm(o) if o and "diagnostic" in o else {"status": o and o.get("status")}
    exp_c = {"status": "compiled"} if src == "source-exact.prm" else exp_check
    emit(probe="source-bound compile", file=src, python=versions[py0], verdict="PASS" if (got == exp_c and p.returncode == (0 if src == "source-exact.prm" else 1)) else "FAIL", got=got, exit=p.returncode, stderr=p.stderr[-200:])
