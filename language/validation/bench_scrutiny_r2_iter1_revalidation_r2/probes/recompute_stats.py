# SPDX-License-Identifier: Apache-2.0
"""bench_scrutiny_r2_iter1_revalidation_r2 (copied from validation/bench_scrutiny_r2_iter1_revalidation_r1/probes/recompute_stats.py, unchanged logic; only this docstring line and, in common.py, the scratch path differ): independent recomputation over the published report.json and its evidence directory.

Checks: input file hashes; independently computed goldens (own implementation, not goldens.py); protocol
configuration; per-case sample counts and alternation; every summary statistic; every paired bootstrap interval
(same algorithm, seed 26026) plus an independent bootstrap (different RNG method and seed); geometric means;
gate reasons; derived kernel figures; no home path; 1.25x wording.
Usage: python3 recompute_stats.py <evidence dir> <published dir>
"""
import hashlib, json, math, random, sys, pathlib, collections, re
ev = pathlib.Path(sys.argv[1]); pub = pathlib.Path(sys.argv[2])
report = json.load(open(ev / "report.json"))
problems = []
def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond: problems.append(msg)

# --- published equals evidence
for name in ("report.json", "report.md"):
    a = hashlib.sha256((ev / name).read_bytes()).hexdigest(); b = hashlib.sha256((pub / name).read_bytes()).hexdigest()
    check(a == b, "published %s equals evidence copy (%s)" % (name, a[:16]))
    text = (ev / name).read_text()
    check("/Users/" not in text, "no home path in %s" % name)
md = (ev / "report.md").read_text()
check("VAL-C-BENCH: FAIL" in md, "gate verdict FAIL stated in report.md")
check("provisional and unratified" in md and "No parity claim is made" in md, "1.25x provisional wording and no-parity statement present")
check(report["gate"]["status"] == "FAIL" and report["gate"]["parity_claimed"] is False, "report.json gate FAIL, parity_claimed false")

# --- configuration
cfg = report["configuration"]
check(cfg["pairs"] == 20 and cfg["warmups"] == 3 and cfg["timeout_seconds"] == 60 and cfg["roots"] == 2, "20 pairs, 3 warm-ups, 60 s, 2 roots")
check(cfg["families"] == ["ints", "lists", "text", "durable"] and cfg["reference_checked"] is True and cfg["fresh_root_targets"] is True, "4 families, reference checked, fresh root targets")
check(report["seed"] == 26026 and report["mode"] == "protocol" and cfg["rss_budget_bytes"] == 512 * 1024 * 1024, "seed 26026, protocol mode, 512 MiB budget")
cases = report["cases"]
sizes = collections.defaultdict(set)
for c in cases:
    if c["timed"] and not c.get("startup"): sizes[c["family"]].add(c["size"])
check(sizes == {"ints": {1000, 10000, 100000}, "lists": {1000, 10000, 100000}, "text": {1000, 10000, 100000}, "durable": {10, 100, 1000}}, "protocol sizes incl. 100k: %s" % dict(sizes))
check(len(cases) == 30 and all(c["valid"] for c in cases) and report["failures"] == [], "30 cases, all valid, failures list empty")

# --- inputs and independent goldens
I64_MIN, I64_MAX = -(2**63), 2**63 - 1
def chk(v):
    if v < I64_MIN or v > I64_MAX: raise OverflowError
    return v
def g_ints(vals):
    t = 0
    try:
        for v in vals: t = chk(t + v)
    except OverflowError: return {"status": "error", "code": "E_OVERFLOW"}
    return {"status": "complete", "value": t}
def g_lists(vals):
    try:
        kept = []
        for v in vals:
            # truncated remainder: v % 3 != 0 in both sign conventions iff 3 does not divide v
            if v - 3 * int(v / 3) != 0 if abs(v) < 2**53 else v % 3 != 0:
                kept.append(chk(chk(v * 2) - 1))
        t = 0
        for v in kept: t = chk(t + v)
    except OverflowError: return {"status": "error", "code": "E_OVERFLOW"}
    return {"status": "complete", "value": {"kept": len(kept), "total": t}}
SEP = re.compile("[ \t\n\r\x0b\x0c]+")
def g_text(ids, texts, q):
    s = {"records": 0, "tokens": 0, "scalars": 0, "matches": 0, "first_match": "", "longest": 0}
    for i, t in zip(ids, texts):
        w = [x for x in SEP.split(t) if x]
        s["records"] += 1; s["tokens"] += len(w); s["scalars"] += len(t)
        if q in w:
            s["matches"] += 1
            if not s["first_match"]: s["first_match"] = i
        s["longest"] = max(s["longest"], len(w))
    return {"status": "complete", "value": s}
def aid(text, sources):
    return "sha256:" + hashlib.sha256(json.dumps({"sources": sources, "text": text}, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
def g_durable(events):
    out, box, arts = [], [], set()
    for e in events:
        s = aid(e, []); d = aid(e[:240], [s]); arts |= {s, d}; out.append(d); box.append(e[:240])
    return {"status": "complete", "value": out, "store": {"artifacts": len(arts), "events": 5 * len(events), "intents": len(events), "outbox_texts": box}}
golden_ok = 0
for c in cases:
    raw = (ev / c["input_path"]).read_bytes()
    check(hashlib.sha256(raw).hexdigest() == c["input_sha256"], "input hash %s (%d bytes)" % (c["id"], len(raw)))
    inp = json.loads(raw)
    mine = {"ints": lambda: g_ints(inp["values"]), "lists": lambda: g_lists(inp["values"]), "text": lambda: g_text(inp["ids"], inp["texts"], inp["query"]), "durable": lambda: g_durable(inp["events"])}[c["family"]]()
    same = mine == c["golden"]
    golden_ok += same
    if not same: check(False, "independent golden differs for %s: mine=%s" % (c["id"], json.dumps(mine)[:200]))
check(golden_ok == 30, "independent goldens equal for %d/30 cases" % golden_ok)
check(max(len((ev / c["input_path"]).read_bytes()) for c in cases) < 16 * 1048576, "every input under the 16 MiB host bound (max %d bytes)" % max(len((ev / c["input_path"]).read_bytes()) for c in cases))

# --- statistics
def pct(sorted_values, p):
    rank = max(1, math.ceil(p / 100.0 * len(sorted_values)))
    return sorted_values[min(rank, len(sorted_values)) - 1]
def summ(values):
    values = [v for v in values if v is not None]
    o = sorted(values); mean = sum(values) / len(values)
    var = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
    return {"n": len(values), "mean": mean, "variance": var, "p50": pct(o, 50), "p95": pct(o, 95), "min": o[0], "max": o[-1]}
def boot(c, b, seed=26026, resamples=1000):
    n = len(c); rng = random.Random(seed); ratios = []
    for _ in range(resamples):
        tc = tb = 0.0
        for _ in range(n):
            i = rng.randrange(n); tc += c[i]; tb += b[i]
        ratios.append(tc / tb)
    ratios.sort()
    return (sum(c) / n) / (sum(b) / n), pct(ratios, 2.5), pct(ratios, 97.5)
def boot_indep(c, b, seed=99, resamples=4000):
    n = len(c); rng = random.Random(seed); ratios = []
    for _ in range(resamples):
        idx = rng.choices(range(n), k=n)
        ratios.append(sum(c[i] for i in idx) / sum(b[i] for i in idx))
    ratios.sort()
    return ratios[int(0.025 * resamples)], ratios[int(0.975 * resamples) - 1]
close = lambda a, b, tol=1e-9: a is not None and b is not None and abs(a - b) <= tol * max(1.0, abs(b))
stat_fail = 0; interval_fail = 0; indep_wide = 0
samples_jsonl = [json.loads(l) for l in open(ev / "samples.jsonl")]
startup_p50 = {}
for c in cases:
    if c.get("startup") and c.get("timing"):
        for who in ("primordial", "rust"):
            startup_p50[(c["family"], who)] = summ([s["cpu"] for s in c["timing"][who]["samples"]])["p50"]
compute_pairs, durable_pairs, kcomp, kdur = [], [], [], []
for c in cases:
    t = c.get("timing")
    if not t: continue
    for who in ("primordial", "rust"):
        s = t[who]["samples"]; w = t[who]["warmup_samples"]
        check(len(s) == 20 and len(w) == 3 and [x["pair"] for x in s] == list(range(3, 23)) and [x["pair"] for x in w] == [0, 1, 2], "%s %s: 20 measured pairs 3..22 and 3 warm-ups" % (c["id"], who))
        check(all(x["order"] == (0 if (x["pair"] % 2 == 0) == (who == "primordial") else 1) for x in s + w), "%s %s: alternating order" % (c["id"], who))
        check(all(x["ok"] and not x["timed_out"] and not x["over_rss_budget"] and x["timing_measured"] for x in s + w), "%s %s: every run ok, measured, no timeout, under RSS budget" % (c["id"], who))
        jl = [x["cpu"] for x in samples_jsonl if x["case"] == c["id"] and x["who"] == who and x["tag"].startswith("m")]
        check(jl == [x["cpu"] for x in s], "%s %s: measured CPU series equals samples.jsonl" % (c["id"], who))
        for metric in ("cpu", "wall", "rss", "cpu_user", "cpu_sys", "kernel_cpu", "kernel_wall", "startup_cpu_inproc"):
            mine = summ([x[metric] for x in s]); theirs = t[who][metric]
            if not all(close(mine[k], theirs[k]) for k in ("mean", "variance", "p50", "p95", "min", "max")) or mine["n"] != theirs["n"]:
                stat_fail += 1; check(False, "%s %s %s summary differs" % (c["id"], who, metric))
        if not c.get("startup"):
            mine = summ([max(0.0, x["cpu"] - startup_p50[(c["family"], who)]) for x in s])
            if not close(mine["p50"], t[who]["derived_kernel_cpu"]["p50"]): stat_fail += 1; check(False, "%s %s derived kernel differs" % (c["id"], who))
        for x in s:
            if not (x["startup_cpu_inproc"] + x["kernel_cpu"] <= x["cpu"] + 0.001 and x["kernel_wall"] <= x["wall"]):
                check(False, "%s %s pair %d: in-process timing exceeds wait4 figures" % (c["id"], who, x["pair"]))
    cs, bs = t["primordial"]["samples"], t["rust"]["samples"]
    for metric in ("cpu", "wall", "rss", "kernel_cpu", "kernel_wall"):
        cv = [x[metric] for x in cs]; bv = [x[metric] for x in bs]
        point, lo, hi = boot(cv, bv); r = t["ratio"][metric]
        if not (close(point, r["point"]) and close(lo, r["low"]) and close(hi, r["high"])): interval_fail += 1; check(False, "%s %s interval differs: mine %s" % (c["id"], metric, (point, lo, hi)))
        if metric == "cpu":
            ilo, ihi = boot_indep(cv, bv)
            if abs(ilo - r["low"]) > 0.03 * r["point"] or abs(ihi - r["high"]) > 0.03 * r["point"]: indep_wide += 1; print("note %s independent bootstrap [%.3f, %.3f] vs published [%.3f, %.3f]" % (c["id"], ilo, ihi, r["low"], r["high"]))
    if c["timed"] and not c.get("startup"):
        (compute_pairs if c["family"] in ("ints", "lists", "text") else durable_pairs).append((c["id"], [x["cpu"] for x in cs], [x["cpu"] for x in bs]))
        (kcomp if c["family"] in ("ints", "lists", "text") else kdur).append((c["id"], [x["kernel_cpu"] for x in cs], [x["kernel_cpu"] for x in bs]))
check(stat_fail == 0, "all per-case summaries reproduced (%d differences)" % stat_fail)
check(interval_fail == 0, "all paired bootstrap intervals reproduced (%d differences)" % interval_fail)
print("independent bootstrap (seed 99, 4000, choices) outside +-3%% of the point on %d cases" % indep_wide)
def geo(pairs, seed=26026, resamples=1000):
    point = math.exp(sum(math.log(sum(c) / sum(b)) for _, c, b in pairs) / len(pairs))
    rng = random.Random(seed); means = []
    for _ in range(resamples):
        logs = 0.0
        for _, c, b in pairs:
            n = len(c); tc = tb = 0.0
            for _ in range(n):
                i = rng.randrange(n); tc += c[i]; tb += b[i]
            logs += math.log(tc / tb)
        means.append(math.exp(logs / len(pairs)))
    means.sort()
    return point, pct(means, 2.5), pct(means, 97.5)
for key, pairs in (("compute_geomean_cpu_ratio", compute_pairs), ("durable_geomean_cpu_ratio", durable_pairs), ("compute_geomean_kernel_cpu_ratio", kcomp), ("durable_geomean_kernel_cpu_ratio", kdur)):
    p, lo, hi = geo(pairs); a = report["aggregates"][key]
    check(close(p, a["point"]) and close(lo, a["low"]) and close(hi, a["high"]) and a["cases"] == [i for i, _, _ in pairs], "%s reproduced: %.3f [%.3f, %.3f] over %s" % (key, p, lo, hi, [i for i, _, _ in pairs]))
# plain geomean of per-case point ratios (sanity, not the published statistic)
print("note plain geomean of per-case CPU point ratios: %.3f" % math.exp(sum(math.log(sum(c) / sum(b)) for _, c, b in compute_pairs) / len(compute_pairs)))
# gate reasons
over = ["%s %.2fx" % (c["id"], c["timing"]["ratio"]["cpu"]["point"]) for c in cases if c["timed"] and not c.get("startup") and c["family"] in ("ints", "lists", "text") and c["timing"]["ratio"]["cpu"]["point"] > 2.0]
check(report["gate"]["reasons"][1].endswith(", ".join(over)) and len(over) == 9, "gate lists all nine compute cases above 2x")
check(report["gate"]["reasons"][0].startswith("compute geometric-mean CPU ratio %.3f is above the provisional 1.25x" % report["aggregates"]["compute_geomean_cpu_ratio"]["point"]), "gate names the geometric mean against 1.25x")
# identities
prim = report["candidates"]["primordial"]
check(prim["identity_agrees"] and all(len(set(w["binary_sha256_by_root"].values())) == 1 and len(w["binary_sha256_by_root"]) == 3 for w in prim["workloads"].values()), "binary identity agrees across checkout, root-a, root-b for all 4 workloads")
check(prim["fresh_root_targets"] is True and len({v for k, v in prim["cargo_target_dir_by_root"].items()}) == 3, "three distinct Cargo target dirs (checkout shared cache + 2 fresh)")
rust = report["candidates"]["rust"]
check(all("opt-level=3" in b["rustc_flags"] and "overflow-checks" not in b["rustc_flags"] and "--edition=2021" in b["rustc_flags"] for b in rust["binaries"].values()), "baseline rustc flags: edition 2021, opt-level=3, no overflow-checks")
sj = collections.Counter((x["tag"] == "verify", x["who"]) for x in samples_jsonl)
print("samples.jsonl:", len(samples_jsonl), dict(sj), "exit codes", dict(collections.Counter(x["exit"] for x in samples_jsonl)), "kept_store rows", sum(1 for x in samples_jsonl if "kept_store" in x))
print("load start/end", report["host"]["load_average_start"], report["host"]["load_average_end"])
print("PROBLEMS:", len(problems))
for p in problems: print(" -", p)
