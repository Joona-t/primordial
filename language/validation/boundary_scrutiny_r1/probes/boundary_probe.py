# SPDX-License-Identifier: Apache-2.0
"""boundary_scrutiny_r1: drive both engines' real CLIs over files the validator built.

Usage: python3 boundary_probe.py <probe dir> <native binary> <python interpreters, comma-separated>
Prints one JSON line per probe: engine, interpreter, args, stdout JSON (or raw), exit, stderr tail, store exists.
"""
import json, os, subprocess, sys, pathlib

probe = pathlib.Path(sys.argv[1]); native = sys.argv[2]; pythons = sys.argv[3].split(",")
LANGUAGE = pathlib.Path("~/Documents/primordial/language").expanduser()
HOME = str(pathlib.Path.home())
def tilde(s): return s.replace(HOME, "~")
def run(cmd, cwd, strip_pythonpath=False):
    env = {k: v for k, v in os.environ.items() if not (strip_pythonpath and k in ("PYTHONPATH", "PYTHONHOME"))}
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=600, env=env)
    last = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else ""
    try: out = json.loads(last)
    except ValueError: out = {"raw": p.stdout[-300:]}
    if isinstance(out, dict) and "diagnostic" in out: out = {"status": out.get("status"), "diagnostic": {k: out["diagnostic"].get(k) for k in ("code", "message")}}
    if isinstance(out, dict) and "value" in out: out = {k: out[k] for k in out if k in ("status", "value")}
    return out, p.returncode, tilde(p.stderr[-300:])
def emit(**row): print(json.dumps({k: (tilde(v) if isinstance(v, str) else v) for k, v in row.items()}, ensure_ascii=False), flush=True)

inputs = ["under16.json", "exact16.json", "over16.json", "over16-ws.json", "/dev/zero"]
# --- native binary, pure path
for name in inputs:
    f = name if name.startswith("/") else str(probe / name)
    out, code, err = run([native, "--json", "--input-file", f], str(probe))
    emit(engine="native", probe="input-file", file=name, size=(os.path.getsize(f) if not name.startswith("/") else None), out=out, exit=code, stderr=err)
# --- native binary, durable path: refused before any store exists
store = probe / "native-over.sqlite"; store.unlink(missing_ok=True)
out, code, err = run([native, "--json", "--input-file", str(probe / "over16.json"), "--store", str(store), "--run-id", "r1", "--allow", ""], str(probe))
emit(engine="native", probe="input-file+store", file="over16.json", out=out, exit=code, stderr=err, store_exists=store.exists())
store = probe / "native-exact.sqlite"; store.unlink(missing_ok=True)
out, code, err = run([native, "--json", "--input-file", str(probe / "exact16.json"), "--store", str(store), "--run-id", "r1", "--allow", ""], str(probe))
emit(engine="native", probe="input-file+store", file="exact16.json", out=out, exit=code, stderr=err, store_exists=store.exists())
# --- native binary, configuration file bound unchanged (1 MiB)
for caps in ("caps-1mib.json", "caps-1mib+1.json"):
    store = probe / ("native-%s.sqlite" % caps); store.unlink(missing_ok=True)
    out, code, err = run([native, "--json", "--input-file", str(probe / "under16.json"), "--store", str(store), "--run-id", "c", "--capabilities", str(probe / caps)], str(probe))
    emit(engine="native", probe="capabilities-file", file=caps, size=os.path.getsize(probe / caps), out=out, exit=code, stderr=err, store_exists=store.exists())
# --- reference CLI on each interpreter
for py in pythons:
    ver = subprocess.run([py, "-c", "import sys;print(sys.version.split()[0])"], capture_output=True, text=True).stdout.strip()
    for name in inputs:
        f = name if name.startswith("/") else str(probe / name)
        out, code, err = run([py, "-m", "primordial", "run", str(probe / "main.prm"), "--json", "--input-file", f], str(LANGUAGE), True)
        emit(engine="reference", python=ver, probe="input-file", file=name, out=out, exit=code, stderr=err)
    # durable path with a lock (new identity needs --lock): does a refused input leave a store?
    lock = probe / ("main-%s.lock" % ver); lock.unlink(missing_ok=True)
    out, code, err = run([py, "-m", "primordial", "lock", str(probe / "main.prm"), "--json", "--output", str(lock)], str(LANGUAGE), True)
    emit(engine="reference", python=ver, probe="lock", out=out, exit=code, stderr=err)
    for name in ("over16.json", "exact16.json"):
        store = probe / ("ref-%s-%s.sqlite" % (ver, name)); store.unlink(missing_ok=True)
        out, code, err = run([py, "-m", "primordial", "run", str(probe / "main.prm"), "--json", "--input-file", str(probe / name), "--store", str(store), "--run-id", "r1", "--lock", str(lock)], str(LANGUAGE), True)
        emit(engine="reference", python=ver, probe="input-file+store", file=name, out=out, exit=code, stderr=err, store_exists=store.exists())
    # source bound unchanged: 1 MiB exactly accepted, +1 refused (check and run)
    for src in ("source-exact.prm", "source-over.prm"):
        out, code, err = run([py, "-m", "primordial", "check", str(probe / src), "--json"], str(LANGUAGE), True)
        emit(engine="reference", python=ver, probe="source-file check", file=src, size=os.path.getsize(probe / src), out=out, exit=code, stderr=err)
        out, code, err = run([py, "-m", "primordial", "compile", str(probe / src), "--json", "--output", str(probe / ("bin-%s-%s" % (ver, src)))], str(LANGUAGE), True)
        emit(engine="native-compile", python=ver, probe="source-file compile", file=src, out=out, exit=code, stderr=err)
    # configuration bound in the reference (runtime_cli.read_json): 1 MiB exactly / +1
    for caps in ("caps-1mib.json", "caps-1mib+1.json"):
        store = probe / ("ref-%s-%s.sqlite" % (ver, caps)); store.unlink(missing_ok=True)
        out, code, err = run([py, "-m", "primordial", "run", str(probe / "main.prm"), "--json", "--input-file", str(probe / "under16.json"), "--store", str(store), "--run-id", "c", "--capabilities", str(probe / caps), "--lock", str(lock)], str(LANGUAGE), True)
        emit(engine="reference", python=ver, probe="capabilities-file", file=caps, out=out, exit=code, stderr=err, store_exists=store.exists())
