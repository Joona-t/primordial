# SPDX-License-Identifier: Apache-2.0
"""boundary_revalidation_r2: a fresh adversarial pass over the 16 MiB host input boundary, both engines.

Usage: python3 adversarial_probe.py <probe dir (main.prm, native, main-<ver>.lock, exact16.json, over16.json)> <limits dir (reader.lock)> <pythons, comma>
Every expected outcome is computed here. Shapes:
  fifo-over      a named pipe delivering 16 MiB + 1 bytes then EOF   -> E_LIMIT (the bound is bytes read, not stat size)
  fifo-exact     a named pipe delivering exactly 16 MiB then EOF      -> complete 16777208
  stall-durable  durable run (--store/--run-id/--lock) reading a pipe that stalls after 8 MiB: while stalled, no store
                 file may exist (input is read before any store is opened); then the rest arrives -> complete, store exists
  kill-durable   same stall, engine killed with SIGTERM during the stall -> no store file, no partial store
  concurrent     4 native + 4 reference processes on exact16 at once -> all complete 16777208
  lock-vs-limit  over16 with a mismatching lockfile: which refusal comes first, and do the engines agree
  two-inputs     --inputs and --input-file together with over16 -> E_ARGUMENT on both (never reads the file)
  malformed      small JSON shapes both engines must answer without a traceback or a crash, and ideally alike:
                 deep nesting 100k / 1M, 10k-digit integer, NaN, Infinity, 1e999, lone surrogate escape, duplicate key,
                 trailing garbage, two top-level values, a number where Text is expected, null, array top level
"""
import json, os, signal, subprocess, sys, pathlib, threading, time
probe = pathlib.Path(sys.argv[1]); limits = pathlib.Path(sys.argv[2]); pythons = sys.argv[3].split(",")
LANGUAGE = pathlib.Path("~/Documents/primordial/language").expanduser(); HOME = str(pathlib.Path.home())
MIB = 1048576; LIMIT = 16 * MIB; ENV = b'{"x":""}'
native = str(probe / "native"); main = str(probe / "main.prm")
env_ref = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
versions = {py: subprocess.run([py, "-c", "import sys;print(sys.version.split()[0])"], capture_output=True, text=True).stdout.strip() for py in pythons}
adv = probe / "adv"; adv.mkdir(exist_ok=True)
def tilde(s): return s.replace(HOME, "~") if isinstance(s, str) else s
def emit(**row): print(json.dumps({k: tilde(v) for k, v in row.items()}, ensure_ascii=False, sort_keys=True, default=str), flush=True)
def cmd_for(engine, *args):
    if engine == "native": return [native, "--json", *args], str(probe), dict(os.environ)
    return [engine, "-m", "primordial", "run", main, "--json", *args], str(LANGUAGE), env_ref
def tag(engine): return "native" if engine == "native" else versions[engine]
def parse(stdout):
    lines = stdout.strip().splitlines()
    if not lines: return None
    try: return json.loads(lines[-1])
    except ValueError: return {"raw": stdout[-300:]}
def norm(o):
    if not isinstance(o, dict): return o
    if "diagnostic" in o: return {"status": o["status"], "code": o["diagnostic"].get("code"), "message": o["diagnostic"].get("message")}
    return {"status": o.get("status"), "value": o.get("value", o.get("result"))}
def run(engine, *args, timeout=600):
    cmd, cwd, env = cmd_for(engine, *args)
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    return parse(p.stdout), p.returncode, p.stderr
def body(total, pad=b"a"): return ENV[:6] + pad * (total - len(ENV)) + ENV[6:]
engines = ["native"] + pythons

# ---- FIFO shapes: the bound must be judged on bytes read, not on a stat() size ------------------------------
def feed(path, chunks, pause_after=None, pause=0.0):
    """Writer thread: open the pipe (blocks until the reader opens), write chunks, optionally pause after one."""
    def go():
        try:
            with open(path, "wb") as w:
                for i, c in enumerate(chunks):
                    w.write(c); w.flush()
                    if pause_after is not None and i == pause_after: time.sleep(pause)
        except BrokenPipeError:
            pass
        except OSError:
            pass
    t = threading.Thread(target=go, daemon=True); t.start(); return t
for shape, total, exp in (("fifo-over", LIMIT + 1, {"status": "error", "code": "E_LIMIT", "message": "Host input file exceeds 16 MiB"}),
                          ("fifo-exact", LIMIT, {"status": "complete", "value": LIMIT - len(ENV)})):
    data = body(total)
    for engine in engines:
        fifo = adv / ("%s-%s.fifo" % (shape, tag(engine)))
        if fifo.exists(): fifo.unlink()
        os.mkfifo(fifo)
        t = feed(fifo, [data[i:i + MIB] for i in range(0, len(data), MIB)])
        out, code, err = run(engine, "--input-file", str(fifo), timeout=600); t.join(timeout=5)
        got = norm(out)
        emit(probe=shape, engine=tag(engine), bytes_offered=total, got=got, expected=exp, exit=code, stderr=err[-300:],
             verdict="PASS" if got == exp and code == (0 if exp["status"] == "complete" else 1) and "Traceback" not in err else "FAIL")

# ---- stalled pipe on the durable path: no store before the input is fully read; SIGTERM during the stall ----
data = body(LIMIT); chunks = [data[:8 * MIB]] + [data[i:i + MIB] for i in range(8 * MIB, LIMIT, MIB)]
lock = str(probe / ("main-%s.lock" % versions[pythons[0]]))
for mode in ("stall-durable", "kill-durable"):
    for engine in engines:
        fifo = adv / ("%s-%s.fifo" % (mode, tag(engine))); store = adv / ("%s-%s.sqlite" % (mode, tag(engine)))
        for p in (fifo, store, pathlib.Path(str(store) + "-journal"), pathlib.Path(str(store) + "-wal")): p.unlink(missing_ok=True)
        os.mkfifo(fifo)
        cmd, cwd, env = cmd_for(engine, "--input-file", str(fifo), "--store", str(store), "--run-id", "r1", "--lock", lock)
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL)
        t = feed(fifo, chunks, pause_after=0, pause=4.0)
        time.sleep(2.5)  # writer has delivered 8 MiB and is stalled; the engine is inside its input read
        store_during = store.exists() or any(adv.glob(store.name + "*"))
        alive_during = proc.poll() is None
        if mode == "kill-durable":
            proc.send_signal(signal.SIGTERM)
        so, se = proc.communicate(timeout=600); t.join(timeout=10)
        got = norm(parse(so)); leftovers = sorted(p.name for p in adv.glob(store.name + "*"))
        if mode == "stall-durable":
            ok = alive_during and not store_during and got == {"status": "complete", "value": LIMIT - len(ENV)} and proc.returncode == 0 and store.exists()
            emit(probe=mode, engine=tag(engine), alive_during_stall=alive_during, store_during_stall=store_during, got=got, exit=proc.returncode, store_after=store.exists(), stderr=se[-300:], verdict="PASS" if ok else "FAIL")
        else:
            ok = alive_during and not store_during and not leftovers and proc.returncode != 0 and "Traceback" not in se
            emit(probe=mode, engine=tag(engine), alive_during_stall=alive_during, store_during_stall=store_during, exit=proc.returncode, stdout=so[-200:], stderr=se[-300:], store_files_after=leftovers, verdict="PASS" if ok else "FAIL")

# ---- concurrency: eight processes on the same 16 MiB file --------------------------------------------------
procs = []
for i in range(4):
    for engine in ("native", pythons[0]):
        cmd, cwd, env = cmd_for(engine, "--input-file", str(probe / "exact16.json"))
        procs.append((tag(engine), subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL)))
results = []
for who, p in procs:
    so, se = p.communicate(timeout=600); got = norm(parse(so)); results.append((who, got, p.returncode))
ok = all(g == {"status": "complete", "value": LIMIT - len(ENV)} and c == 0 for _, g, c in results)
emit(probe="concurrent", runs=len(results), results=[(w, g.get("status") if isinstance(g, dict) else g, c) for w, g, c in results], verdict="PASS" if ok else "FAIL")

# ---- ordering: mismatching lock vs over-limit input; two input options --------------------------------------
wrong_lock = str(limits / "reader.lock")
rows = {}
for engine in engines:
    out, code, err = run(engine, "--input-file", str(probe / "over16.json"), "--lock", wrong_lock)
    rows[tag(engine)] = (norm(out), code)
    emit(probe="lock-vs-limit", engine=tag(engine), got=norm(out), exit=code, stderr=err[-200:])
emit(probe="lock-vs-limit-agreement", engines_agree=len({json.dumps(v, sort_keys=True) for v in rows.values()}) == 1, rows=rows)
rows = {}
for engine in engines:
    out, code, err = run(engine, "--input-file", str(probe / "over16.json"), "--inputs", '{"x":"a"}')
    rows[tag(engine)] = (norm(out), code)
    emit(probe="two-inputs", engine=tag(engine), got=norm(out), exit=code, stderr=err[-200:])
emit(probe="two-inputs-agreement", engines_agree=len({json.dumps(v, sort_keys=True) for v in rows.values()}) == 1, rows=rows)

# ---- malformed small inputs: no traceback, no crash, and do the engines agree? -----------------------------
shapes = {
    "nest-100k": b'{"x":' + b"[" * 100000 + b"]" * 100000 + b"}",
    "nest-1m": b'{"x":' + b"[" * 1000000 + b"]" * 1000000 + b"}",
    "bigint-10k": b'{"x":' + b"1" * 10000 + b"}",
    "bigint-1m": b'{"x":' + b"1" * 1000000 + b"}",
    "nan": b'{"x":NaN}',
    "infinity": b'{"x":Infinity}',
    "neg-infinity": b'{"x":-Infinity}',
    "huge-float": b'{"x":1e999}',
    "lone-surrogate": b'{"x":"\\ud800"}',
    "duplicate-key": b'{"x":"a","x":"b"}',
    "trailing-garbage": b'{"x":"a"} x',
    "two-values": b'{"x":"a"}{"x":"b"}',
    "number-for-text": b'{"x":1}',
    "null-top": b'null',
    "array-top": b'["a"]',
    "missing-x": b'{}',
    "extra-key": b'{"x":"a","y":1}',
    "nul-byte": b'{"x":"a\\u0000b"}',
    "raw-control": b'{"x":"a\x01b"}',
}
for name, raw in shapes.items():
    f = adv / (name + ".json"); f.write_bytes(raw)
    rows = {}
    for engine in engines:
        try:
            out, code, err = run(engine, "--input-file", str(f), timeout=600)
        except subprocess.TimeoutExpired:
            out, code, err = {"timeout": True}, None, ""
        got = norm(out); rows[tag(engine)] = (got, code)
        crashed = code is None or code < 0 or "Traceback" in err or "stack overflow" in err.lower() or "RecursionError" in err or out is None or (isinstance(out, dict) and "raw" in out)
        emit(probe="malformed", shape=name, size=len(raw), engine=tag(engine), got=got, exit=code, stderr=err[-300:], no_crash_no_traceback=not crashed)
    emit(probe="malformed-agreement", shape=name, engines_agree=len({json.dumps(v, sort_keys=True) for v in rows.values()}) == 1,
         codes={k: (v[0].get("code") if isinstance(v[0], dict) else None, v[1]) for k, v in rows.items()})
