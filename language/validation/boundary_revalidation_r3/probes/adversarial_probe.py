# SPDX-License-Identifier: Apache-2.0
"""boundary_revalidation_r3: adversarial pass over the 16 MiB host input boundary, both engines.

Usage: python3 adversarial_probe.py <probe dir> <language dir> <pythons, comma> <out jsonl>
Probes: a FIFO delivering 16 MiB + 1 then EOF and one delivering exactly 16 MiB (bound on bytes read, no stat size);
a durable run on a FIFO that stalls after 8 MiB, store checked during the stall and after SIGTERM (nothing minted);
8 concurrent runs (4 native + 4 reference) on exact16; durable run with a malformed input and a lock (E_INPUT before any
store); inline --inputs strictness; a lockfile minted for another program against the over-limit file (ordering).
"""
import json, os, pathlib, signal, subprocess, sys, threading, time
probe = pathlib.Path(sys.argv[1]); lang = pathlib.Path(sys.argv[2]); pythons = sys.argv[3].split(","); out = open(sys.argv[4], "w")
HOME = str(pathlib.Path.home()); MIB16 = 16 * 1048576
env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
def emit(**row): out.write(json.dumps(row, ensure_ascii=False, sort_keys=True, default=str).replace(HOME, "~") + "\n"); out.flush()
def parse(p):
    lines = p.stdout.strip().splitlines() if isinstance(p.stdout, str) else p.stdout.decode(errors="replace").strip().splitlines()
    try: return json.loads(lines[-1]) if lines else None
    except ValueError: return {"raw": lines[-1][-200:]}
def key(o, code):
    d = (o or {}).get("diagnostic") or {}
    return [(o or {}).get("status"), d.get("code"), d.get("message"), (o or {}).get("value"), code]
versions = {py: subprocess.run([py, "-c", "import sys;print(sys.version.split()[0])"], capture_output=True, text=True).stdout.strip() for py in pythons}
engines = [("native", [str(probe / "main-native"), "--json"], str(probe))] + [("reference-" + versions[py], [py, "-m", "primordial", "run", str(probe / "main.prm"), "--json"], str(lang)) for py in pythons]
payload = lambda n: b'{"x":"' + b"a" * (n - 8) + b'"}'
def feeder(path, data, stall_at=None, stall=0.0):
    def go():
        with open(path, "wb") as f:
            if stall_at is None: f.write(data)
            else:
                f.write(data[:stall_at]); f.flush(); time.sleep(stall); f.write(data[stall_at:])
    t = threading.Thread(target=go, daemon=True); t.start(); return t
# 1. FIFO over / exact
for label, n, exp in (("fifo-over", MIB16 + 1, ["error", "E_LIMIT", "Host input file exceeds 16 MiB", None, 1]), ("fifo-exact", MIB16, ["complete", None, None, MIB16 - 8, 0])):
    for eng, base, cwd in engines:
        fifo = probe / f"{label}-{eng}.fifo"
        if fifo.exists(): fifo.unlink()
        os.mkfifo(fifo); t = feeder(fifo, payload(n))
        p = subprocess.run(base + ["--input-file", str(fifo)], cwd=cwd, env=env, capture_output=True, text=True, timeout=120); t.join()
        k = key(parse(p), p.returncode); emit(probe=label, engine=eng, result=k, verdict=k == exp, stderr=p.stderr[-200:])
# 2. durable run on a stalled FIFO: store absent during the stall; SIGTERM during the stall mints nothing
for eng, base, cwd in engines:
    fifo = probe / f"stall-{eng}.fifo"; store = probe / f"stall-{eng}.sqlite"
    for f in (fifo, store, pathlib.Path(str(store) + "-journal"), pathlib.Path(str(store) + "-wal"), pathlib.Path(str(store) + "-shm")):
        if f.exists() or f.is_symlink(): f.unlink()
    os.mkfifo(fifo); t = feeder(fifo, payload(MIB16), stall_at=8 * 1048576, stall=4.0)
    p = subprocess.Popen(base + ["--input-file", str(fifo), "--store", str(store), "--run-id", "r1", "--lock", str(probe / "main.lock")], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    time.sleep(1.5); during = store.exists(); alive = p.poll() is None
    p.send_signal(signal.SIGTERM); so, se = p.communicate(timeout=60); t.join()
    leftovers = sorted(x.name for x in probe.glob(f"stall-{eng}.sqlite*"))
    emit(probe="stall-kill-durable", engine=eng, alive_during_stall=alive, store_during_stall=during, exit=p.returncode, stdout=so.decode(errors="replace")[-200:], stderr=se.decode(errors="replace")[-200:], store_files_after=leftovers, verdict=(alive and not during and not leftovers))
# 3. concurrency: 4 native + 4 reference (first python) on exact16 at once
procs = []
for i in range(4):
    procs.append(("native", subprocess.Popen(engines[0][1] + ["--input-file", str(probe / "exact16.json")], cwd=engines[0][2], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)))
    procs.append((engines[1][0], subprocess.Popen(engines[1][1] + ["--input-file", str(probe / "exact16.json")], cwd=engines[1][2], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)))
res = []
for eng, p in procs:
    so, se = p.communicate(timeout=300); o = json.loads(so.decode().strip().splitlines()[-1]) if so.strip() else None
    res.append((eng, (o or {}).get("status"), (o or {}).get("value"), p.returncode))
emit(probe="concurrent-8", results=res, verdict=all(r[1] == "complete" and r[2] == MIB16 - 8 and r[3] == 0 for r in res))
# 4. durable run with a malformed input and a lock: E_INPUT before any store exists (both engines), and nest-2048 likewise
for name in ("m-nan.json", "m-nest-2048.json", "m-lone-high-surrogate.json"):
    for eng, base, cwd in engines:
        store = probe / f"malformed-{name}-{eng}.sqlite"; store.unlink(missing_ok=True)
        p = subprocess.run(base + ["--input-file", str(probe / name), "--store", str(store), "--run-id", "r1", "--lock", str(probe / "main.lock")], cwd=cwd, env=env, capture_output=True, text=True, timeout=120)
        k = key(parse(p), p.returncode); emit(probe="malformed-durable", file=name, engine=eng, result=k, store_exists=store.exists(), verdict=k[:3] == ["error", "E_INPUT", "Inputs must be valid JSON"] and not store.exists())
# 5. inline --inputs strictness
for label, text in (("inline-nan", '{"x":NaN}'), ("inline-exp999", '{"x":1e999}'), ("inline-surrogate", '{"x":"\\ud800"}'), ("inline-nest-2049", '{"x":' + "[" * 2048 + "]" * 2048 + "}"), ("inline-ok", '{"x":"héllo"}')):
    rows = {}
    for eng, base, cwd in engines:
        p = subprocess.run(base + ["--inputs", text], cwd=cwd, env=env, capture_output=True, text=True, timeout=120); rows[eng] = key(parse(p), p.returncode)
    emit(probe=label, results=rows, engines_agree=len({json.dumps(v) for v in rows.values()}) == 1)
# 6. lockfile minted for another program (num.lock) against the over-limit file: which is judged first, and do codes agree?
rows = {}
for eng, base, cwd in engines:
    store = probe / f"lockvslimit-{eng}.sqlite"; store.unlink(missing_ok=True)
    p = subprocess.run(base + ["--input-file", str(probe / "over16.json"), "--store", str(store), "--run-id", "r1", "--lock", str(probe / "num.lock")], cwd=cwd, env=env, capture_output=True, text=True, timeout=120)
    rows[eng] = key(parse(p), p.returncode) + [store.exists()]
emit(probe="lock-vs-limit", results=rows, codes_agree=len({v[1] for v in rows.values()}) == 1)
# 7. tampered lockfile (one byte changed) against exact16: refused before any store on both engines
tampered = probe / "main-tampered.lock"; raw = (probe / "main.lock").read_bytes(); tampered.write_bytes(raw.replace(b"c0c0438a", b"c0c0438b") if b"c0c0438a" in raw else raw[:-2] + b"0" + raw[-1:])
rows = {}
for eng, base, cwd in engines:
    store = probe / f"tampered-{eng}.sqlite"; store.unlink(missing_ok=True)
    p = subprocess.run(base + ["--input-file", str(probe / "exact16.json"), "--store", str(store), "--run-id", "r1", "--lock", str(tampered)], cwd=cwd, env=env, capture_output=True, text=True, timeout=120)
    rows[eng] = key(parse(p), p.returncode) + [store.exists()]
emit(probe="tampered-lock", results=rows, no_store_anywhere=not any(v[-1] for v in rows.values()))
print("done")
