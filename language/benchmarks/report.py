# SPDX-License-Identifier: AGPL-3.0-or-later
"""Statistics and report writer for VAL-C-BENCH (standard library only).

Input: the run record assembled by run.py (every sample of every run). Output:
`report.json` (the same record plus summaries, intervals and aggregates) and
`report.md`. Nothing here claims parity; the roadmap threshold is labelled
provisional and unratified wherever it is mentioned. See design/benchmarks.md,
decision 6.
"""
import datetime
import json
import math
import random

SEED = 26026
RESAMPLES = 1000
MEANINGFUL = 0.05
ROADMAP_GEOMEAN_MAX = 1.25
UNEXPLAINED_PER_CASE = 2.0
SCHEMA = "primordial-benchmark-report-2"
COMPUTE_FAMILIES = ("ints", "lists", "text")
CANDIDATE = "primordial"
BASELINE = "rust"
# kernel_cpu / kernel_wall / startup_cpu_inproc are measured inside each process
# (`--timing`, see run.py); they may be None for a run whose process printed no
# timing line, and such runs are counted, never silently dropped.
METRICS = ("cpu", "wall", "rss", "cpu_user", "cpu_sys", "kernel_cpu", "kernel_wall", "startup_cpu_inproc")
MEASURED_KERNEL = ("kernel_cpu", "kernel_wall")
RATIO_METRICS = ("cpu", "wall", "rss", "kernel_cpu", "kernel_wall")


def percentile(sorted_values, p):
    """Nearest-rank percentile of an ascending list (p in 0..100)."""
    if not sorted_values:
        return None
    rank = max(1, math.ceil(p / 100.0 * len(sorted_values)))
    return sorted_values[min(rank, len(sorted_values)) - 1]


def summarize(values):
    values = [v for v in values if v is not None]
    if not values:
        return {"n": 0, "mean": None, "variance": None, "p50": None, "p95": None, "min": None, "max": None}
    ordered = sorted(values)
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / (len(values) - 1) if len(values) > 1 else 0.0
    return {"n": len(values), "mean": mean, "variance": variance, "p50": percentile(ordered, 50),
            "p95": percentile(ordered, 95), "min": ordered[0], "max": ordered[-1]}


def paired_bootstrap(candidate, baseline, resamples=RESAMPLES, seed=SEED):
    """Ratio of means candidate/baseline with a 95% paired bootstrap interval.

    Pairs are resampled by index (run i of the candidate with run i of the
    baseline), so the alternating pair structure is preserved. Deterministic
    for a given seed.
    """
    n = min(len(candidate), len(baseline))
    if n == 0 or sum(baseline[:n]) <= 0:
        return {"point": None, "low": None, "high": None, "resamples": 0, "seed": seed, "pairs": n}
    candidate, baseline = candidate[:n], baseline[:n]
    point = (sum(candidate) / n) / (sum(baseline) / n)
    rng = random.Random(seed)
    ratios = []
    for _ in range(resamples):
        total_c = total_b = 0.0
        for _ in range(n):
            i = rng.randrange(n)
            total_c += candidate[i]
            total_b += baseline[i]
        ratios.append(total_c / total_b if total_b > 0 else float("inf"))
    ratios.sort()
    return {"point": point, "low": percentile(ratios, 2.5), "high": percentile(ratios, 97.5),
            "resamples": resamples, "seed": seed, "pairs": n}


def classify(interval):
    point, low, high = interval.get("point"), interval.get("low"), interval.get("high")
    if point is None or low is None or high is None or math.isinf(high):
        return "unmeasurable"
    if (low > 1.0 or high < 1.0) and abs(point - 1.0) > MEANINGFUL:
        return "provisional meaningful difference"
    return "inconclusive"


def geometric_mean_bootstrap(pairs_by_case, resamples=RESAMPLES, seed=SEED):
    """Geometric mean of per-case CPU ratios with a joint paired bootstrap.

    pairs_by_case: ordered list of (case_id, candidate_samples, baseline_samples)
    over valid cases only. Each resample draws every case's pairs independently
    and takes the geometric mean of the resulting ratios.
    """
    usable = [(cid, c[:min(len(c), len(b))], b[:min(len(c), len(b))]) for cid, c, b in pairs_by_case
              if min(len(c), len(b)) > 0 and sum(b) > 0 and sum(c) > 0]
    if not usable:
        return {"point": None, "low": None, "high": None, "cases": [cid for cid, _, _ in pairs_by_case],
                "resamples": 0, "seed": seed}
    point = math.exp(sum(math.log(sum(c) / sum(b)) for _, c, b in usable) / len(usable))
    rng = random.Random(seed)
    means = []
    for _ in range(resamples):
        logs = 0.0
        for _, c, b in usable:
            n = len(c)
            total_c = total_b = 0.0
            for _ in range(n):
                i = rng.randrange(n)
                total_c += c[i]
                total_b += b[i]
            if total_c <= 0 or total_b <= 0:
                logs = float("nan")
                break
            logs += math.log(total_c / total_b)
        means.append(math.exp(logs / len(usable)) if not math.isnan(logs) else float("inf"))
    means.sort()
    return {"point": point, "low": percentile(means, 2.5), "high": percentile(means, 97.5),
            "cases": [cid for cid, _, _ in usable], "resamples": resamples, "seed": seed}


# ------------------------------------------------------------------ assembly

def _series(samples, key):
    return [s.get(key) for s in samples]


def _paired(candidate, baseline):
    """Keep only the pairs where both runs have the value (in-process timing may be absent)."""
    pairs = [(c, b) for c, b in zip(candidate, baseline) if c is not None and b is not None]
    return [c for c, _ in pairs], [b for _, b in pairs]


def summarize_candidate(entry, startup_median=None):
    samples = entry["samples"]
    out = dict(entry)
    for metric in METRICS:
        out[metric] = summarize(_series(samples, metric))
    for metric in MEASURED_KERNEL + ("startup_cpu_inproc",):
        out[metric]["source"] = "measured in-process (--timing: CLOCK_PROCESS_CPUTIME_ID / monotonic clock)"
        out[metric]["unmeasured_runs"] = sum(1 for s in samples if s.get(metric) is None)
    if startup_median is not None and samples:
        kernel = [max(0.0, s["cpu"] - startup_median) for s in samples]
        out["derived_kernel_cpu"] = summarize(kernel)
        out["derived_kernel_cpu"]["derived_from"] = ("full-process cpu minus this candidate's startup-case p50 cpu; derived, "
                                                     "kept as a cross-check of the measured kernel_cpu")
    return out


def build(run):
    """Return (report_dict, markdown) from a run record produced by run.py."""
    report = dict(run)
    report["schema"] = SCHEMA
    report["generated"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    report["claims"] = {
        "parity_claimed": False,
        "statement": "This report presents measured ratios with bootstrap intervals. It does not claim Rust parity.",
        "roadmap_threshold": {"geometric_mean_cpu_ratio_max": ROADMAP_GEOMEAN_MAX,
                              "unexplained_per_case_max": UNEXPLAINED_PER_CASE,
                              "status": "provisional and unratified by the owner"},
    }
    startup_p50 = {}
    for case in report["cases"]:
        if case.get("startup") and case.get("valid") and case.get("timing"):
            for who in (CANDIDATE, BASELINE):
                samples = case["timing"].get(who, {}).get("samples", [])
                startup_p50[(case["family"], who)] = summarize(_series(samples, "cpu"))["p50"] if samples else None
    compute_pairs, durable_pairs, failures = [], [], []
    compute_kernel_pairs, durable_kernel_pairs = [], []
    for case in report["cases"]:
        if not case.get("valid"):
            failures.append({"id": case["id"], "reasons": case.get("failure_reasons", [])})
        timing = case.get("timing")
        if not timing:
            continue
        for who in (CANDIDATE, BASELINE):
            if who in timing:
                timing[who] = summarize_candidate(timing[who], startup_p50.get((case["family"], who)))
        if CANDIDATE in timing and BASELINE in timing:
            c, b = timing[CANDIDATE]["samples"], timing[BASELINE]["samples"]
            ratios = {}
            for metric in RATIO_METRICS:
                cv, bv = _paired(_series(c, metric), _series(b, metric))
                interval = paired_bootstrap(cv, bv)
                interval["classification"] = classify(interval)
                if metric in MEASURED_KERNEL:
                    interval["source"] = "measured in-process (--timing)"
                ratios[metric] = interval
            timing["ratio"] = ratios
            if case.get("valid") and case.get("timed") and not case.get("startup"):
                compute = case["family"] in COMPUTE_FAMILIES
                (compute_pairs if compute else durable_pairs).append((case["id"], _series(c, "cpu"), _series(b, "cpu")))
                kc, kb = _paired(_series(c, "kernel_cpu"), _series(b, "kernel_cpu"))
                (compute_kernel_pairs if compute else durable_kernel_pairs).append((case["id"], kc, kb))
    report["aggregates"] = {
        "compute_geomean_cpu_ratio": geometric_mean_bootstrap(compute_pairs),
        "durable_geomean_cpu_ratio": geometric_mean_bootstrap(durable_pairs),
        "compute_geomean_kernel_cpu_ratio": geometric_mean_bootstrap(compute_kernel_pairs),
        "durable_geomean_kernel_cpu_ratio": geometric_mean_bootstrap(durable_kernel_pairs),
        "note": "Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are "
                "aggregated separately because they are dominated by SQLite durability work, not language execution. "
                "Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured "
                "kernel CPU of the same runs (pairs where both processes reported a timing line).",
    }
    report["failures"] = failures
    report["gate"] = gate(report)
    return report, markdown(report)


THRESHOLD_STATUS = ("provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate "
                    "to report FAIL honestly while the gap stands")


def gate(report):
    """VAL-C-BENCH measurement verdict against the provisional threshold.

    FAIL when any catalogued case is invalid (each missing or incorrect case fails
    correctness), when no compute case was measured, when the compute geometric-mean
    CPU ratio or the upper end of its interval is above the provisional 1.25x, or when
    any valid compute case is above the 2x per-case bound. PASS here means only that
    these measurements sit inside an unratified figure; it is not an acceptance, not a
    parity claim, and independent validation, VAL-C-PARITY and owner ratification lie
    outside this report.
    """
    reasons = []
    failures = report.get("failures", [])
    if failures:
        reasons.append("%d catalogued case(s) failed correctness or timing: %s" % (
            len(failures), ", ".join(f["id"] for f in failures)))
    geo = report["aggregates"]["compute_geomean_cpu_ratio"]
    if geo.get("point") is None:
        reasons.append("no valid compute case was measured, so there is no geometric mean to compare")
    else:
        if geo["point"] > ROADMAP_GEOMEAN_MAX:
            reasons.append("compute geometric-mean CPU ratio %.3f is above the provisional %.2fx" % (geo["point"], ROADMAP_GEOMEAN_MAX))
        elif geo.get("high") is not None and geo["high"] > ROADMAP_GEOMEAN_MAX:
            reasons.append("the 95%% interval of the compute geometric mean reaches %.3f, above the provisional %.2fx"
                           % (geo["high"], ROADMAP_GEOMEAN_MAX))
    over = []
    for case in report["cases"]:
        if case.get("valid") and case.get("timed") and not case.get("startup") and case.get("family") in COMPUTE_FAMILIES:
            ratio = (case.get("timing") or {}).get("ratio", {}).get("cpu", {})
            if ratio.get("point") is not None and ratio["point"] > UNEXPLAINED_PER_CASE:
                over.append("%s %.2fx" % (case["id"], ratio["point"]))
    if over:
        reasons.append("valid compute case(s) above the %.0fx per-case bound: %s" % (UNEXPLAINED_PER_CASE, ", ".join(over)))
    return {
        "target": "VAL-C-BENCH",
        "status": "FAIL" if reasons else "PASS",
        "scope": "measurement gate only (correctness, geometric mean, per-case bound); not an acceptance and not a parity claim",
        "threshold": {"geometric_mean_cpu_ratio_max": ROADMAP_GEOMEAN_MAX, "unexplained_per_case_max": UNEXPLAINED_PER_CASE,
                      "status": THRESHOLD_STATUS},
        "compute_geomean_cpu_ratio": {k: geo.get(k) for k in ("point", "low", "high")},
        "compute_geomean_kernel_cpu_ratio": {k: report["aggregates"]["compute_geomean_kernel_cpu_ratio"].get(k) for k in ("point", "low", "high")},
        "durable_geomean_cpu_ratio": {k: report["aggregates"]["durable_geomean_cpu_ratio"].get(k) for k in ("point", "low", "high")},
        "failed_cases": [f["id"] for f in failures],
        "reasons": reasons,
        "parity_claimed": False,
    }


# ------------------------------------------------------------------ markdown

def _f(value, digits=4):
    if value is None:
        return "n/a"
    if isinstance(value, float):
        if math.isinf(value):
            return "inf"
        return ("%%.%df" % digits) % value
    return str(value)


def _mib(value):
    return "n/a" if value is None else "%.1f" % (value / 1048576.0)


def _interval(ratio):
    if not ratio or ratio.get("point") is None:
        return "n/a"
    return "%s [%s, %s]" % (_f(ratio["point"], 3), _f(ratio.get("low"), 3), _f(ratio.get("high"), 3))


def markdown(report):
    lines = []
    add = lines.append
    add("# VAL-C-BENCH report: Primordial native vs equivalent-work Rust")
    add("")
    add("Generated %s under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `%s`, seed %d, %d measured pairs "
        "after %d warm-up pairs per case, %d s timeout per run." % (
            report["generated"], report.get("mode"), report.get("seed", SEED),
            report["configuration"]["pairs"], report["configuration"]["warmups"], report["configuration"]["timeout_seconds"]))
    add("")
    add("**No parity claim is made.** Ratios below are candidate/baseline CPU seconds with 95%% paired bootstrap intervals "
        "(%d resamples, seed %d). The roadmap figure of a geometric-mean CPU ratio at most %.2fx and no unexplained "
        "per-case ratio above %.0fx is **provisional and unratified**; this report neither ratifies it nor tests "
        "acceptance against it. Every case is listed, including failed ones; failed cases are never aggregated."
        % (RESAMPLES, SEED, ROADMAP_GEOMEAN_MAX, UNEXPLAINED_PER_CASE))
    add("")
    host = report.get("host", {})
    add("## Host and toolchain")
    add("")
    for key in ("description", "cpu", "cores", "memory_bytes", "os", "kernel", "python", "rustc", "cargo", "sqlite"):
        if key in host:
            add("- %s: `%s`" % (key, host[key]))
    for note in host.get("notes", []):
        add("- %s" % note)
    add("")
    cand = report.get("candidates", {})
    add("## Candidate identities")
    add("")
    prim = cand.get(CANDIDATE, {})
    add("### Primordial native (`primordial compile`, backend `%s`)" % prim.get("backend", "?"))
    add("")
    add("- toolchain: `%s`; flags at run time: `%s`" % (prim.get("toolchain"), " ".join(prim.get("run_flags", []))))
    add("- runtime sources SHA-256: `%s`; path remap: `%s`" % (prim.get("runtime_sources_sha256"), json.dumps(prim.get("path_remap"))))
    add("- two-root identity check: **%s** (%s)" % ("agree" if prim.get("identity_agrees") else "DISAGREE or incomplete",
                                                   prim.get("identity_note", "")))
    add("")
    add("| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |")
    add("|---|---|---|---|")
    for family, entry in sorted(prim.get("workloads", {}).items()):
        hashes = entry.get("binary_sha256_by_root", {})
        add("| %s | `%s` | `%s` | %d/%d |" % (family, entry.get("closure_hash"), entry.get("binary_sha256"),
                                             sum(1 for h in hashes.values() if h == entry.get("binary_sha256")), len(hashes)))
    add("")
    rust = cand.get(BASELINE, {})
    add("### Rust baselines (`cargo build --release --offline --locked`)")
    add("")
    add("- rustc: `%s`; edition `%s`; profile: `%s`" % (rust.get("rustc"), rust.get("edition"), rust.get("profile")))
    add("- Cargo.lock SHA-256: `%s`; dependencies: %s" % (rust.get("cargo_lock_sha256"), ", ".join(rust.get("dependencies", []))))
    add("- run flags: `%s`" % " ".join(rust.get("run_flags", [])))
    add("")
    add("| binary | SHA-256 | rustc flags (from `cargo build -v`) |")
    add("|---|---|---|")
    for name, entry in sorted(rust.get("binaries", {}).items()):
        add("| %s | `%s` | `%s` |" % (name, entry.get("sha256"), entry.get("rustc_flags")))
    add("")
    add("## Correctness (before timing)")
    add("")
    add("Goldens were computed independently in `goldens.py` from the generated inputs before any candidate ran. "
        "Every case, timed or not, was checked for both candidates; durable stores were additionally checked by "
        "direct SQLite queries. The Python reference interpreter was run on the smallest timed size of each family "
        "and on every non-timed case as supplemental agreement. The per-workload lockfiles (`locks/`, hashes in "
        "`report.json`) were passed to the native candidate and to the reference interpreter alike, because both "
        "engines mint a new durable run identity only under `--lock`.")
    add("")
    add("| case | size | timed | input SHA-256 | primordial | rust | reference | valid |")
    add("|---|---|---|---|---|---|---|---|")
    for case in report["cases"]:
        corr = case.get("correctness", {})

        def cell(who):
            entry = corr.get(who)
            if entry is None:
                return "not run"
            return "ok" if entry.get("ok") else "FAIL: %s" % entry.get("reason", "?")
        add("| %s | %d | %s | `%s` | %s | %s | %s | %s |" % (
            case["id"], case["size"], "yes" if case.get("timed") else "no", case["input_sha256"][:16],
            cell(CANDIDATE), cell(BASELINE), cell("reference"), "yes" if case.get("valid") else "**no**"))
    add("")
    add("### Failed cases (none hidden)")
    add("")
    if report["failures"]:
        for failure in report["failures"]:
            add("- `%s`: %s" % (failure["id"], "; ".join(failure["reasons"]) or "see correctness table"))
    else:
        add("- none")
    add("")
    add("## Startup-only cost (empty input, same binaries)")
    add("")
    add("| case | candidate | n | CPU p50 s | CPU p95 s | wall p50 s | peak RSS p50 MiB |")
    add("|---|---|---|---|---|---|---|")
    for case in report["cases"]:
        if case.get("startup") and case.get("timing"):
            for who in (CANDIDATE, BASELINE):
                t = case["timing"].get(who)
                if t and t["cpu"]["n"]:
                    add("| %s | %s | %d | %s | %s | %s | %s |" % (case["id"], who, t["cpu"]["n"], _f(t["cpu"]["p50"]),
                                                              _f(t["cpu"]["p95"]), _f(t["wall"]["p50"]), _mib(t["rss"]["p50"])))
    add("")
    add("## Timed cases")
    add("")
    add("Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is "
        "`ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID "
        "and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable "
        "runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process "
        "minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; "
        "`k` counts runs that reported a timing line.")
    add("")
    add("| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |")
    add("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for case in report["cases"]:
        if case.get("timed") and not case.get("startup") and case.get("timing"):
            for who in (CANDIDATE, BASELINE):
                t = case["timing"].get(who)
                if t and t["cpu"]["n"]:
                    kc, kw = t.get("kernel_cpu", {}), t.get("kernel_wall", {})
                    add("| %s | %s | %d | %s | %s | %s | %s | %d | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                        case["id"], who, t["cpu"]["n"], _f(t["cpu"]["mean"]), _f(t["cpu"]["variance"], 7), _f(t["cpu"]["p50"]),
                        _f(t["cpu"]["p95"]), kc.get("n", 0), _f(kc.get("p50")), _f(kc.get("p95")), _f(kw.get("p50")),
                        _f(t.get("derived_kernel_cpu", {}).get("p50")), _f(t["wall"]["p50"]), _f(t["wall"]["p95"]),
                        _mib(t["rss"]["p50"]), _mib(t["rss"]["max"])))
    add("")
    add("### Ratios (primordial / rust, 95% paired bootstrap)")
    add("")
    add("| case | CPU ratio [95%% interval] | classification | kernel CPU ratio [95%%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > %.0fx |" % UNEXPLAINED_PER_CASE)
    add("|---|---|---|---|---|---|---|---|")
    for case in report["cases"]:
        ratio = case.get("timing", {}).get("ratio") if case.get("timing") else None
        if ratio and case.get("timed") and not case.get("startup"):
            cpu = ratio["cpu"]
            flag = "yes" if cpu.get("point") is not None and cpu["point"] > UNEXPLAINED_PER_CASE else "no"
            add("| %s | %s | %s | %s | %s | %s | %s | %s |" % (case["id"], _interval(cpu), cpu["classification"],
                                                             _interval(ratio.get("kernel_cpu")), _interval(ratio.get("kernel_wall")),
                                                             _interval(ratio["wall"]), _interval(ratio["rss"]), flag))
    add("")
    agg = report["aggregates"]
    add("## Aggregates")
    add("")
    geo = agg["compute_geomean_cpu_ratio"]
    add("- Geometric mean CPU ratio over valid compute cases (%s): **%s** (95%% joint paired bootstrap). "
        "Roadmap figure %.2fx is provisional and unratified; this number is reported beside it, not judged against it."
        % (", ".join("`%s`" % c for c in geo["cases"]) or "none valid", _interval(geo), ROADMAP_GEOMEAN_MAX))
    dur = agg["durable_geomean_cpu_ratio"]
    add("- Geometric mean CPU ratio over valid durable cases (%s), reported separately: **%s**."
        % (", ".join("`%s`" % c for c in dur["cases"]) or "none valid", _interval(dur)))
    kgeo = agg.get("compute_geomean_kernel_cpu_ratio", {})
    add("- Geometric mean **measured-kernel** CPU ratio over valid compute cases (%s): **%s** (same runs, in-process timing)."
        % (", ".join("`%s`" % c for c in kgeo.get("cases", [])) or "none measured", _interval(kgeo)))
    kdur = agg.get("durable_geomean_kernel_cpu_ratio", {})
    add("- Geometric mean measured-kernel CPU ratio over valid durable cases (%s): **%s**."
        % (", ".join("`%s`" % c for c in kdur.get("cases", [])) or "none measured", _interval(kdur)))
    add("- %s" % agg["note"])
    add("")
    verdict = report["gate"]
    add("## Gate verdict")
    add("")
    add("**VAL-C-BENCH: %s.** Measured compute geometric-mean CPU ratio %s and measured-kernel ratio %s stand beside "
        "the roadmap figure of %.2fx, which is %s. Durable geometric mean %s, reported separately. **No parity claim "
        "is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; "
        "it is not an acceptance." % (
            verdict["status"], _interval(agg["compute_geomean_cpu_ratio"]), _interval(agg.get("compute_geomean_kernel_cpu_ratio", {})),
            ROADMAP_GEOMEAN_MAX, verdict["threshold"]["status"], _interval(agg["durable_geomean_cpu_ratio"])))
    add("")
    if verdict["reasons"]:
        add("Reasons:")
        add("")
        for reason in verdict["reasons"]:
            add("- %s" % reason)
    else:
        add("Every catalogued case is valid and every measured ratio is inside the provisional bounds.")
    add("")
    add("## Limitations and disclosures")
    add("")
    for item in report.get("limitations", []):
        add("- %s" % item)
    add("")
    add("All samples, receipts, hashes and per-run exit codes are in `report.json` next to this file.")
    return "\n".join(lines) + "\n"


def write(run, json_path, md_path):
    report, text = build(run)
    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=1, sort_keys=True, ensure_ascii=False)
        handle.write("\n")
    with open(md_path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return report
