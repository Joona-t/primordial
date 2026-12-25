# SPDX-License-Identifier: Apache-2.0
"""boundary_revalidation_r2 (copied from boundary_revalidation_r1; one change): independent re-measurement of one size per family with the validator's own harness.

Change in this round: an optional sixth argument names the lockfile passed as `--lock` to the Primordial durable candidate,
because today's native binary refuses to mint a new durable run identity without one (E_LOCK_REQUIRED; owner decision
2026-10-27). Attempt 2 of this round ran without it and is kept as rerun/samples-attempt2-durable-without-lock.jsonl.

Fresh process per run, os.wait4 CPU/RSS, alternating order, 3 warm-up pairs then 20 measured pairs, every run
strict-compared with the independently computed golden, fresh SQLite store per durable run (facts checked),
--timing lines parsed. Binaries are hash-checked against the published report before anything runs.
Usage: python3 rerun_timing.py <report.json> <evidence inputs dir> <primordial bin dir> <rust bin dir> <out dir> [durable lockfile]
"""
import hashlib, json, math, os, random, sqlite3, subprocess, sys, time, pathlib, re
report = json.load(open(sys.argv[1])); inputs = pathlib.Path(sys.argv[2]); pbin = pathlib.Path(sys.argv[3]); rbin = pathlib.Path(sys.argv[4]); out = pathlib.Path(sys.argv[5]); out.mkdir(parents=True, exist_ok=True)
LOCK = sys.argv[6] if len(sys.argv) > 6 else None
CASES = ["ints-n100000", "lists-n100000", "text-n100000", "durable-n100"]
CAPS = pathlib.Path("~/Documents/primordial/language/benchmarks/workloads/capabilities.json").expanduser()
WARM, PAIRS = 3, 20
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
cases = {c["id"]: c for c in report["cases"]}
prim = report["candidates"]["primordial"]["workloads"]; rust = report["candidates"]["rust"]["binaries"]
rname = {"ints": "bench-ints", "lists": "bench-lists", "text": "bench-text", "durable": "bench-durable"}
identity = {}
for fam in ("ints", "lists", "text", "durable"):
    identity[fam] = {"primordial": sha(pbin / fam) == prim[fam]["binary_sha256"], "rust": sha(rbin / rname[fam]) == rust[rname[fam]]["sha256"]}
print("binary identity vs published report:", json.dumps(identity)); assert all(all(v.values()) for v in identity.values()), "binaries do not match the published report"
# independent goldens (same implementation as recompute_stats.py)
I64_MIN, I64_MAX = -(2**63), 2**63 - 1
def chk(v):
    if v < I64_MIN or v > I64_MAX: raise OverflowError
    return v
SEP = re.compile("[ \t\n\r\x0b\x0c]+")
def aid(text, sources): return "sha256:" + hashlib.sha256(json.dumps({"sources": sources, "text": text}, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
def golden(fam, inp):
    if fam == "ints":
        t = 0
        for v in inp["values"]: t = chk(t + v)
        return t
    if fam == "lists":
        kept = [chk(chk(v * 2) - 1) for v in inp["values"] if v % 3 != 0]; t = 0
        for v in kept: t = chk(t + v)
        return {"kept": len(kept), "total": t}
    if fam == "text":
        s = {"records": 0, "tokens": 0, "scalars": 0, "matches": 0, "first_match": "", "longest": 0}
        for i, t in zip(inp["ids"], inp["texts"]):
            w = [x for x in SEP.split(t) if x]; s["records"] += 1; s["tokens"] += len(w); s["scalars"] += len(t)
            if inp["query"] in w:
                s["matches"] += 1
                if not s["first_match"]: s["first_match"] = i
            s["longest"] = max(s["longest"], len(w))
        return s
    outv, box, arts = [], [], set()
    for e in inp["events"]:
        s = aid(e, []); d = aid(e[:240], [s]); arts |= {s, d}; outv.append(d); box.append(e[:240])
    return outv, {"artifacts": len(arts), "events": 5 * len(inp["events"]), "intents": len(inp["events"]), "outbox_texts": box}
def plain(v):
    if isinstance(v, dict):
        if "$opaque" in v and "id" in v: return v["id"]
        if "$type" in v and "fields" in v: return {k: plain(x) for k, x in v["fields"].items()}
        if "tag" in v and "values" in v and set(v) <= {"$type", "tag", "values"}: return plain(v["values"][0]) if v["tag"] == "Ok" else {"Err": plain(v["values"][0])}
        return {k: plain(x) for k, x in v.items() if k != "$type"}
    if isinstance(v, list): return [plain(x) for x in v]
    return v
def typed(v):
    if isinstance(v, bool): return ("b", v)
    if isinstance(v, int): return ("i", v)
    if isinstance(v, float): return ("f", v)
    if isinstance(v, str): return ("s", v)
    if v is None: return ("n",)
    if isinstance(v, list): return ("l", tuple(typed(x) for x in v))
    return ("d", tuple(sorted((k, typed(x)) for k, x in v.items())))
def measure(cmd, cwd):
    with open(out / "stdout.tmp", "wb") as so, open(out / "stderr.tmp", "wb") as se:
        t0 = time.perf_counter_ns(); p = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.DEVNULL, stdout=so, stderr=se)
        _, status, ru = os.wait4(p.pid, 0); wall = (time.perf_counter_ns() - t0) / 1e9
    timing = None
    for line in (out / "stderr.tmp").read_text().splitlines():
        if line.startswith('{"timing"'): timing = json.loads(line)["timing"]
    return {"cpu": ru.ru_utime + ru.ru_stime, "wall": wall, "rss": ru.ru_maxrss, "exit": os.waitstatus_to_exitcode(status),
            "kernel_cpu": timing and timing["kernel_cpu_seconds"], "kernel_wall": timing and timing["kernel_wall_seconds"], "startup": timing and timing["startup_cpu_seconds"]}, (out / "stdout.tmp").read_bytes()
def run_once(case, who, tag):
    fam = case["family"]; inp = str(inputs / ("%s.json" % case["id"])); store = out / ("%s-%s-%s.sqlite" % (case["id"], who, tag)); store.unlink(missing_ok=True)
    cmd = [str(pbin / fam), "--json", "--input-file", inp, "--fuel", "1000000000000", "--timing"] if who == "primordial" else [str(rbin / rname[fam]), "--json", "--input-file", inp, "--timing"]
    if fam == "durable": cmd += ["--store", str(store), "--run-id", "bench", "--capabilities", str(CAPS), "--max-calls", str(case["size"] + 1)]
    if fam == "durable" and who == "primordial" and LOCK: cmd += ["--lock", LOCK]
    sample, raw = measure(cmd, out)
    o = json.loads(raw.decode().strip().splitlines()[-1]); value = plain(o["result"] if "result" in o else o.get("value"))
    exp = goldens[case["id"]]
    ok = o.get("status") == "complete" and typed(value) == typed(exp[0] if fam == "durable" else exp) and sample["exit"] == 0
    if ok and fam == "durable":
        db = sqlite3.connect("file:%s?mode=ro" % store, uri=True)
        facts = {"artifacts": db.execute("select count(*) from artifacts").fetchone()[0], "events": db.execute("select count(*) from g_events").fetchone()[0], "intents": db.execute("select count(*) from g_intents").fetchone()[0], "outbox_texts": [r[0] for r in db.execute("select text from g_outbox order by rowid")]}
        db.close(); ok = facts == exp[1]
    store.unlink(missing_ok=True); sample.update({"ok": ok, "case": case["id"], "who": who, "tag": tag})
    with open(out / "samples.jsonl", "a") as h: h.write(json.dumps(sample) + "\n")
    return sample
goldens = {}
for cid in CASES:
    c = cases[cid]; inp = json.loads((inputs / ("%s.json" % cid)).read_bytes()); assert hashlib.sha256((inputs / ("%s.json" % cid)).read_bytes()).hexdigest() == c["input_sha256"]
    goldens[cid] = golden(c["family"], inp)
def pct(o, p): return o[min(max(1, math.ceil(p / 100 * len(o))), len(o)) - 1]
def boot(c, b, seed=26026, n_res=1000):
    n = len(c); rng = random.Random(seed); rs = []
    for _ in range(n_res):
        tc = tb = 0.0
        for _ in range(n):
            i = rng.randrange(n); tc += c[i]; tb += b[i]
        rs.append(tc / tb)
    rs.sort(); return (sum(c) / n) / (sum(b) / n), pct(rs, 2.5), pct(rs, 97.5)
print("load at start", os.getloadavg())
summary = {}
for cid in CASES:
    c = cases[cid]; res = {"primordial": [], "rust": []}; bad = 0
    for pair in range(WARM + PAIRS):
        order = ("primordial", "rust") if pair % 2 == 0 else ("rust", "primordial")
        for who in order:
            s = run_once(c, who, ("m%02d" if pair >= WARM else "w%02d") % pair)
            bad += not s["ok"]
            if pair >= WARM: res[who].append(s)
    pub = c["timing"]
    row = {"bad_runs": bad, "load": os.getloadavg()}
    for who in ("primordial", "rust"):
        cpu = sorted(x["cpu"] for x in res[who]); k = sorted(x["kernel_cpu"] for x in res[who])
        row[who] = {"cpu_p50": pct(cpu, 50), "cpu_p95": pct(cpu, 95), "cpu_min": cpu[0], "cpu_max": cpu[-1], "kernel_p50": pct(k, 50), "rss_p50_mib": pct(sorted(x["rss"] for x in res[who]), 50) / 1048576,
                    "published_cpu_p50": pub[who]["cpu"]["p50"], "published_cpu_p95": pub[who]["cpu"]["p95"], "published_kernel_p50": pub[who]["kernel_cpu"]["p50"], "published_rss_p50_mib": pub[who]["rss"]["p50"] / 1048576}
    p, lo, hi = boot([x["cpu"] for x in res["primordial"]], [x["cpu"] for x in res["rust"]]); kp, klo, khi = boot([x["kernel_cpu"] for x in res["primordial"]], [x["kernel_cpu"] for x in res["rust"]])
    pr = pub["ratio"]["cpu"]; pk = pub["ratio"]["kernel_cpu"]
    row["cpu_ratio"] = {"mine": [p, lo, hi], "published": [pr["point"], pr["low"], pr["high"]], "overlap": not (hi < pr["low"] or lo > pr["high"])}
    row["kernel_ratio"] = {"mine": [kp, klo, khi], "published": [pk["point"], pk["low"], pk["high"]], "overlap": not (khi < pk["low"] or klo > pk["high"])}
    summary[cid] = row; print(cid, json.dumps(row), flush=True)
json.dump(summary, open(out / "summary.json", "w"), indent=1)
print("load at end", os.getloadavg())
