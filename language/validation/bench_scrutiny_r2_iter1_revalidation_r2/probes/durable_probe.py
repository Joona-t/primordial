# SPDX-License-Identifier: Apache-2.0
"""bench_scrutiny_r2_iter1_revalidation_r2 (copied from validation/bench_scrutiny_r2_iter1_revalidation_r1/probes/durable_probe.py, unchanged logic; only this docstring line differs): durable parity (second run: two absent stores count as equal stores; reference kill delays shortened; codes recorded). The benchmark durable workload and a checkpointing program are run by the
reference and by the compiled binary into fresh stores under one verified lockfile; the stores are compared by
`store-info` logical hash and by a full dump of every table. Pause/resume in all four engine orders, SIGKILL
mid-run then resume on the other engine, call-budget exhaustion, grant refusal, and lock refusals.
Usage: python3 durable_probe.py <results.json>"""
import json, os, shutil, signal, sqlite3, subprocess, sys, time, pathlib, hashlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import *
out = sys.argv[1]; records = []; notes = {}; stores = {}
EV = LANG / "reports" / "native_perf_r1_iter1" / "protocol-run" / "inputs"
STORES = SCRATCH / "stores"; shutil.rmtree(STORES, ignore_errors=True); STORES.mkdir(parents=True)
dur_prm = LANG / "benchmarks" / "workloads" / "durable.prm"; dur_bin, dr, _ = compile_native(dur_prm, "durable-probe")
pause_prm = PROGRAMS / "pause.prm"; pause_bin, pr, _ = compile_native(pause_prm, "pause")
notes["compile"] = {"durable": dr.get("binary_sha256"), "pause": pr.get("binary_sha256")}
dur_lock, dl = lock(dur_prm, "durable"); pause_lock, pl = lock(pause_prm, "pause")
notes["locks"] = {"durable": dl, "pause": pl}
CAPS = str(LANG / "benchmarks" / "workloads" / "capabilities.json")
def store_info(path):
    done = cli("store-info", "--store", str(path), "--json"); j = last_json(done.stdout) or {}
    return j.get("logical_sha256"), j
def dump(path):
    db = sqlite3.connect("file:%s?mode=ro" % path, uri=True); rows = {}
    for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
        cols = [c[1] for c in db.execute("PRAGMA table_info(%s)" % t)]
        rows[t] = {"columns": cols, "rows": [list(map(lambda v: v.hex() if isinstance(v, bytes) else v, r)) for r in db.execute("SELECT * FROM %s ORDER BY %s" % (t, ",".join(str(i + 1) for i in range(len(cols)))))]}
    db.close(); return rows
def dump_hash(d): return hashlib.sha256(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()
def dur_args(store, n, run_id="bench-run", caps=CAPS, lockfile=dur_lock, max_calls=None, fuel="1000000000000"):
    inp = EV / ("durable-n%d.json" % n)
    return ["--input-file", str(inp), "--fuel", fuel, "--lock", str(lockfile), "--store", str(store), "--run-id", run_id, "--capabilities", caps, "--max-calls", str(max_calls if max_calls is not None else n + 1)]
def record_store(label, path):
    h, info = store_info(path); d = dump(path) if path.exists() else {}
    stores[label] = {"logical_sha256": h, "dump_sha256": dump_hash(d) if d else None, "tables": {t: len(v["rows"]) for t, v in d.items()}, "file": tilde(str(path)), "store_info": {k: info.get(k) for k in ("schema", "format", "declared_semantics", "semantics", "status", "invalid_utf8_hex")}}
    return d
def same_stores(ids):
    hs = {i: stores[i]["logical_sha256"] for i in ids}; ds = {i: stores[i]["dump_sha256"] for i in ids}
    both_absent = all(v is None for v in hs.values())
    return {"logical": hs, "dump": ds, "logical_equal": len(set(hs.values())) == 1 and (both_absent or None not in hs.values()), "dump_equal": len(set(ds.values())) == 1 and (both_absent or None not in ds.values()), "all_stores_absent": both_absent}

# 1. benchmark durable at 10 and 100 events, reference vs native, fresh stores, same lock and run id
for n in (10, 100):
    sr = STORES / ("dur%d-ref.sqlite" % n); sn = STORES / ("dur%d-nat.sqlite" % n)
    ref = run_ref(dur_prm, dur_args(sr, n)); nat = run_native(dur_bin, dur_args(sn, n))
    rn, _ = normalize(ref["stdout"]); nn, _ = normalize(nat["stdout"])
    dref = record_store("dur%d-ref" % n, sr); dnat = record_store("dur%d-nat" % n, sn)
    diff_tables = [t for t in set(dref) | set(dnat) if dref.get(t) != dnat.get(t)]
    rec = {"id": "durable-n%d-fresh" % n, "equal": rn == nn and ref["exit"] == nat["exit"] and not diff_tables and stores["dur%d-ref" % n]["logical_sha256"] == stores["dur%d-nat" % n]["logical_sha256"],
           "reference": {"exit": ref["exit"], "normalized": rn, "seconds": ref["seconds"]}, "native": {"exit": nat["exit"], "normalized": nn, "seconds": nat["seconds"]},
           "stores": same_stores(["dur%d-ref" % n, "dur%d-nat" % n]), "tables_differing": diff_tables}
    records.append(rec); print(rec["id"], "equal" if rec["equal"] else "UNEQUAL", rec["stores"]["logical"], diff_tables, flush=True)
    # replay of a complete run: running again must return the same result without new rows
    ref2 = run_ref(dur_prm, dur_args(sr, n)); nat2 = run_native(dur_bin, dur_args(sn, n))
    r2n, _ = normalize(ref2["stdout"]); n2n, _ = normalize(nat2["stdout"]); record_store("dur%d-ref-replayed" % n, sr); record_store("dur%d-nat-replayed" % n, sn)
    rec2 = {"id": "durable-n%d-replay-complete" % n, "equal": r2n == n2n == rn and ref2["exit"] == nat2["exit"] and stores["dur%d-ref-replayed" % n]["logical_sha256"] == stores["dur%d-ref" % n]["logical_sha256"] == stores["dur%d-nat-replayed" % n]["logical_sha256"],
            "reference": {"exit": ref2["exit"], "normalized": r2n}, "native": {"exit": nat2["exit"], "normalized": n2n}, "stores": same_stores(["dur%d-ref" % n, "dur%d-ref-replayed" % n, "dur%d-nat-replayed" % n])}
    records.append(rec2); print(rec2["id"], "equal" if rec2["equal"] else "UNEQUAL", flush=True)

# 2. pause/resume in four orders (native→native, ref→ref, native→ref, ref→native)
events = {"events": ["first event text é", "second event \U0001f600"]}
def pause_args(store, lockfile=pause_lock, allow="store.read,store.write,model.call,outbox.write", run_id="pause-run"):
    return ["--inputs", json.dumps(events, ensure_ascii=False), "--lock", str(lockfile), "--store", str(store), "--run-id", run_id, "--allow", allow]
orders = {"nat-nat": ("native", "native"), "ref-ref": ("reference", "reference"), "nat-ref": ("native", "reference"), "ref-nat": ("reference", "native")}
for label, (first, second) in orders.items():
    s = STORES / ("pause-%s.sqlite" % label)
    r1 = run_native(pause_bin, pause_args(s)) if first == "native" else run_ref(pause_prm, pause_args(s))
    n1, _ = normalize(r1["stdout"]); record_store("pause-%s-after1" % label, s)
    r2 = run_native(pause_bin, pause_args(s)) if second == "native" else run_ref(pause_prm, pause_args(s))
    n2, _ = normalize(r2["stdout"]); record_store("pause-%s-after2" % label, s)
    r3 = run_native(pause_bin, pause_args(s)) if second == "native" else run_ref(pause_prm, pause_args(s))
    n3, _ = normalize(r3["stdout"]); record_store("pause-%s-after3" % label, s)
    records.append({"id": "pause-" + label, "first": {"engine": first, "exit": r1["exit"], "normalized": n1}, "second": {"engine": second, "exit": r2["exit"], "normalized": n2}, "third_replay": {"exit": r3["exit"], "normalized": n3},
                    "equal": True, "stores": {k: stores["pause-%s-%s" % (label, k)]["logical_sha256"] for k in ("after1", "after2", "after3")}})
    print("pause", label, (n1 or "")[:100], "|", (n2 or "")[:120], flush=True)
agree = same_stores(["pause-%s-after2" % l for l in orders]); agree1 = same_stores(["pause-%s-after1" % l for l in orders])
outs2 = {records[-4 + i]["second"]["normalized"] for i in range(4)}; outs1 = {records[-4 + i]["first"]["normalized"] for i in range(4)}
rec = {"id": "pause-four-orders-agree", "equal": agree["logical_equal"] and agree["dump_equal"] and agree1["logical_equal"] and len(outs2) == 1 and len(outs1) == 1 and all(records[-4 + i]["third_replay"]["normalized"] == records[-4 + i]["second"]["normalized"] for i in range(4)),
       "paused_stores": agree1, "final_stores": agree, "distinct_paused_outputs": list(outs1), "distinct_final_outputs": list(outs2)}
records.append(rec); print(rec["id"], rec["equal"], flush=True)
for r in records[-5:-1]: r["equal"] = rec["equal"]

# 3. SIGKILL the native binary mid-run on durable n100, then resume on the native and on the reference
def run_and_kill(cmd, delay, cwd):
    p = subprocess.Popen(cmd, cwd=cwd, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(delay); p.send_signal(signal.SIGKILL); o, e = p.communicate(); return p.returncode, o[-300:], e[-300:]
def events_count(path):
    try:
        db = sqlite3.connect("file:%s?mode=ro" % path, uri=True); n = db.execute("SELECT count(*) FROM g_events").fetchone()[0]; db.close(); return n
    except Exception as exc: return "err: %s" % exc
kills = []
for victim, cmd_of, delays in (("native", lambda s: [str(dur_bin), "--json"] + dur_args(s, 100), (0.05, 0.08, 0.12, 0.03, 0.2)), ("reference", lambda s: [PY, "-m", "primordial", "run", str(dur_prm), "--json"] + dur_args(s, 100), (0.12, 0.18, 0.08, 0.25, 0.3, 0.06))):
    done = None
    for delay in delays:
        s = STORES / ("kill-%s-%.2f.sqlite" % (victim, delay))
        for f in STORES.glob(s.name + "*"): f.unlink()
        rc, o, e = run_and_kill(cmd_of(s), delay, LANG); cnt = events_count(s)
        kills.append({"victim": victim, "delay": delay, "exit": rc, "g_events_after_kill": cnt, "stdout": o, "stderr": tilde(e)})
        print("kill", victim, delay, rc, cnt, flush=True)
        if isinstance(cnt, int) and 0 < cnt < 500: done = s; break
    if done is None: continue
    for resumer in ("native", "reference"):
        copy = STORES / ("kill-%s-resume-%s.sqlite" % (victim, resumer))
        for f in STORES.glob(done.name + "*"):
            shutil.copy2(f, STORES / f.name.replace(done.name, copy.name))
        r = run_native(dur_bin, dur_args(copy, 100)) if resumer == "native" else run_ref(dur_prm, dur_args(copy, 100))
        nz, _ = normalize(r["stdout"]); record_store("kill-%s-resume-%s" % (victim, resumer), copy)
        clean_norm = [x for x in records if x["id"] == "durable-n100-fresh"][0]["reference"]["normalized"]
        same = same_stores(["dur100-ref", "dur100-nat", "kill-%s-resume-%s" % (victim, resumer)])
        rec = {"id": "kill-%s-then-resume-%s" % (victim, resumer), "equal": nz == clean_norm and r["exit"] == 0 and same["logical_equal"] and same["dump_equal"], "resumed": {"exit": r["exit"], "normalized": nz, "seconds": r["seconds"]}, "stores": same, "killed_at_events": events_count(done)}
        records.append(rec); print(rec["id"], "equal" if rec["equal"] else "UNEQUAL", same["logical"], flush=True)
notes["kills"] = kills

# 4. budget exhaustion at the same point: --max-calls 3 on 10 events (each event derives once)
for mc in (3, 1, 0):
    sr = STORES / ("budget%d-ref.sqlite" % mc); sn = STORES / ("budget%d-nat.sqlite" % mc)
    ref = run_ref(dur_prm, dur_args(sr, 10, max_calls=mc)); nat = run_native(dur_bin, dur_args(sn, 10, max_calls=mc))
    rn, _ = normalize(ref["stdout"]); nn, _ = normalize(nat["stdout"]); record_store("budget%d-ref" % mc, sr); record_store("budget%d-nat" % mc, sn)
    same = same_stores(["budget%d-ref" % mc, "budget%d-nat" % mc])
    rec = {"id": "budget-max-calls-%d" % mc, "codes": [((json.loads(x) or {}).get("diagnostic") or {}).get("code") for x in (rn, nn) if x], "equal": rn == nn and ref["exit"] == nat["exit"] and same["logical_equal"] and same["dump_equal"], "reference": {"exit": ref["exit"], "normalized": rn}, "native": {"exit": nat["exit"], "normalized": nn}, "stores": same}
    records.append(rec); print(rec["id"], "equal" if rec["equal"] else "UNEQUAL", (nn or "")[:200], same["logical"], flush=True)

# 5. grant refusals: a capability file missing outbox.write; --allow without model.call on the pause program
caps_noout = SCRATCH / "caps-no-outbox.json"; caps_noout.write_text(json.dumps({"grants": {"store.read": ["default"], "store.write": ["default"], "model.call": ["default"]}}))
caps_scope = SCRATCH / "caps-other-scope.json"; caps_scope.write_text(json.dumps({"grants": {"store.read": ["default"], "store.write": ["default"], "model.call": ["other"], "outbox.write": ["default"]}}))
caps_empty = SCRATCH / "caps-empty.json"; caps_empty.write_text(json.dumps({"grants": {}}))
caps_bad = SCRATCH / "caps-bad.json"; caps_bad.write_text('{"grants": {"store.read": "default"}}')
for cid, caps in (("no-outbox-write", caps_noout), ("other-scope-model-call", caps_scope), ("empty-grants", caps_empty), ("malformed-grants", caps_bad)):
    sr = STORES / ("grant-%s-ref.sqlite" % cid); sn = STORES / ("grant-%s-nat.sqlite" % cid)
    ref = run_ref(dur_prm, dur_args(sr, 10, caps=str(caps))); nat = run_native(dur_bin, dur_args(sn, 10, caps=str(caps)))
    rn, _ = normalize(ref["stdout"]); nn, _ = normalize(nat["stdout"]); record_store("grant-%s-ref" % cid, sr); record_store("grant-%s-nat" % cid, sn)
    same = same_stores(["grant-%s-ref" % cid, "grant-%s-nat" % cid])
    rec = {"id": "grant-" + cid, "equal": rn == nn and ref["exit"] == nat["exit"] and same["logical_equal"] and same["dump_equal"], "reference": {"exit": ref["exit"], "normalized": rn}, "native": {"exit": nat["exit"], "normalized": nn}, "stores": same, "store_exists": {"ref": sr.exists(), "nat": sn.exists()}}
    records.append(rec); print(rec["id"], "equal" if rec["equal"] else "UNEQUAL", (nn or "")[:200], same["logical"], flush=True)
for cid, allow in (("allow-no-model-call", "store.read,store.write,outbox.write"), ("allow-none", ""), ("allow-unknown", "store.read,store.write,model.call,outbox.write,net.fly")):
    s1 = STORES / ("allow-%s-ref.sqlite" % cid); s2 = STORES / ("allow-%s-nat.sqlite" % cid)
    ref = run_ref(pause_prm, pause_args(s1, allow=allow)); nat = run_native(pause_bin, pause_args(s2, allow=allow))
    rn, _ = normalize(ref["stdout"]); nn, _ = normalize(nat["stdout"]); record_store("allow-%s-ref" % cid, s1); record_store("allow-%s-nat" % cid, s2)
    same = same_stores(["allow-%s-ref" % cid, "allow-%s-nat" % cid])
    rec = {"id": "grant-" + cid, "equal": rn == nn and ref["exit"] == nat["exit"] and same["logical_equal"] and same["dump_equal"], "reference": {"exit": ref["exit"], "normalized": rn}, "native": {"exit": nat["exit"], "normalized": nn}, "stores": same, "store_exists": {"ref": s1.exists(), "nat": s2.exists()}}
    records.append(rec); print(rec["id"], "equal" if rec["equal"] else "UNEQUAL", (nn or "")[:200], same["logical"], flush=True)

# 6. lock refusals: no --lock on a new identity; tampered lock; lock of another program
tampered = SCRATCH / "locks" / "durable-tampered.lock"; text = dur_lock.read_text(); tampered.write_text(text.replace("a", "b", 1) if "a" in text else text + " ")
for cid, extra in (("no-lock", None), ("tampered-lock", tampered), ("other-programs-lock", pause_lock)):
    sr = STORES / ("lock-%s-ref.sqlite" % cid); sn = STORES / ("lock-%s-nat.sqlite" % cid)
    a_ref = dur_args(sr, 10); a_nat = dur_args(sn, 10)
    if extra is None:
        i = a_ref.index("--lock"); del a_ref[i:i + 2]; i = a_nat.index("--lock"); del a_nat[i:i + 2]
    else:
        a_ref[a_ref.index("--lock") + 1] = str(extra); a_nat[a_nat.index("--lock") + 1] = str(extra)
    ref = run_ref(dur_prm, a_ref); nat = run_native(dur_bin, a_nat)
    rn, _ = normalize(ref["stdout"]); nn, _ = normalize(nat["stdout"])
    rec = {"id": "lock-" + cid, "codes": [((json.loads(x) or {}).get("diagnostic") or {}).get("code") for x in (rn, nn) if x], "equal": rn == nn and ref["exit"] == nat["exit"] and sr.exists() == sn.exists(), "reference": {"exit": ref["exit"], "normalized": rn}, "native": {"exit": nat["exit"], "normalized": nn}, "store_created": {"ref": sr.exists(), "nat": sn.exists()}}
    records.append(rec); print(rec["id"], "equal" if rec["equal"] else "UNEQUAL", (nn or "")[:200], rec["store_created"], flush=True)
notes["stores"] = stores
summary = write_results(out, records, {"notes": notes})
print(json.dumps({k: v for k, v in summary.items() if k != "notes"}, indent=1, default=str))
