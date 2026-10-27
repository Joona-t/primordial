# benchmarks_revalidation_r1 — revalidation of VAL-C-BENCH after `benchmarks_repair_1`

Lane `benchmarks_revalidation_r1`, branch `claude/primordial-language-continue`, 2026-10-27 04:20–04:45 local, Claude
(independent validator). Inputs read as claims: `validation/bench_scrutiny_r1/report.md` (the earlier verdict, not
modified), `reports/benchmarks_repair_1.md` and its evidence directory, `benchmarks/report.md` / `report.json` (still
run-1's), `design/benchmarks.md` "Repair 1". Binding texts: `ops/contracts/VAL-C-BENCH.md`, `ops/evaluation-protocol.md`
revision 1, `ops/guides/validation.md`, `ops/guides/validation-cde.md`. Product, tests and receipts were read-only; the only
places written are this directory and `/private/tmp/benchmarks_revalidation_r1/` (371 MB, left in place; disk stayed
above 16 GiB free). Every observation below comes from commands run in this session; the earlier lane's probe scripts
were reused only after re-pointing them at this lane's binaries and re-executing them.

Toolchain observed: Python 3.11.17 (`~/.local/bin/python3.11`), rustc/cargo 1.99.1 (Homebrew), macOS 27, Apple M4, 10
cores. `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` for native compiles; the Rust
baselines were built into a fresh `CARGO_TARGET_DIR` under this lane's scratch. Other agents were building and testing
concurrently: load average 1.9 at start, 10–12 during the harness's compile and small-case timing phases, 3 at the end.

## Verdict

| Target | Verdict | Reason |
|---|---|---|
| VAL-C-BENCH | **FAIL** (honest, incomplete; three of four earlier defects closed) | The repair closes the comparator hole (type-strict now), the unchecked `text` baseline counters (checked, source-linted, rebuilt binary golden-equal) and the derived-only kernel figure (both candidates now measure kernel CPU and wall in-process; I ran the whole frozen protocol under the repaired harness and reproduced every statistic). What still fails the contract: (1) the three protocol-fixed 100 000-element compute cases have no Primordial measurement — `E_LIMIT` at the 1 MiB host-input boundary, unchanged by design (owner decision), reconfirmed here to the byte; (2) the **published** `benchmarks/report.md`/`report.json` are still run-1's (schema 1, derived kernel only) — the measured-kernel evidence exists only in the repair's tiny run and in this lane's protocol run, not in the published report; (3) the prerequisite VAL-C-PARITY still has no validation record. "Each missing/incorrect case fails correctness" and "missing required evidence is not a pass" leave no other verdict. |

## Earlier defects: closed or open

| # | Earlier finding (`bench_scrutiny_r1`) | Repair claim | What I ran | Status |
|---|---|---|---|---|
| 1 | Three 100k cases unmeasurable: `E_LIMIT "Host file exceeds 1 MiB"` | Not changed; root cause traced; owner decision; scratch trial only | `probes/probe_100k.sh` against this lane's fresh binaries: native `ints/lists/text` on run-1's 100k inputs (1 349 054 / 1 349 080 / 6 993 673 bytes) → `E_LIMIT`, exit 1, all three; Rust `bench-*` complete, golden-equal, exit 0; `--inputs` with the 1.35 MB content → `argument list too long`; reference `primordial run` → `E_LIMIT "Source exceeds 1 MiB"`; validator files of exactly 1 048 576 / 1 048 577 bytes → complete (`95324000000000`) / `E_LIMIT`. Harness run: the three cases fail correctness, are listed under "Failed cases (none hidden)", never timed or aggregated | **OPEN** (by owner decision; honestly reported). Keeps the target at FAIL |
| 2 | Rust `text` baseline counters were wrapping `+=` in a release profile without `overflow-checks` | `common::checked_add` for the four counters, `common::count` (`i64::try_from`) for lengths; source-discipline test; `overflow-checks=true` rejected deliberately | Read `text.rs`, `ints.rs`, `lists.rs`, `durable.rs`, `common.rs`: `records/tokens/scalars/matches` go through `checked_add` (4 calls), lengths through `count`; `lists.rs` uses `checked_mul/checked_sub/checked_add` and `count(mapped.len())`; no `+=`, `wrapping_`, `unchecked_`, `saturating_`, `overflowing_` or `as i64` anywhere in the baseline sources (the only `as` casts are `tv_sec as f64` in the clock). `Cargo.toml` release profile unchanged (`debug=0`, `incremental=false`, no `overflow-checks`); recorded rustc flags carry no `overflow-checks`. Reproduced the wrap demo: `rustc -O` on `i64::MAX += 1` prints `-9223372036854775808` exit 0, debug build panics exit 101. Rebuilt `bench-text` in a fresh target dir = `ea14c96a…` (receipt); all 30 goldens incl. `text-n100000` reproduced by the rebuilt binary (`logs/timing_probe.log`). `tests.test_benchmarks` 25 passed incl. `BaselineSourceTests` | **CLOSED**. Residual: unreachable at protocol sizes, so the fix is verified by source and lint, not by an observed overflow |
| 3 | "Measured-kernel" CPU/wall was derived, kernel wall absent | Opt-in `--timing` in native CLI (`cli.rs`, +42/−2) and the four baselines; one stderr JSON line; harness records per run; report schema 2 with measured kernel CPU/wall, paired ratios, kernel geomeans; derived figure kept, labelled | `probes/timing_probe.py`: all 30 inputs × both candidates, with and without `--timing`: stdout **byte-identical** in all 60 pairs; exit codes unchanged; stderr empty without the flag in all 60; with it, exactly one line on every completed run (27 cases × 2) and **no line** when the kernel fails (`E_OVERFLOW` ×4 cases) or the host refuses before the kernel (`E_LIMIT` ×3); every line has the schema and three finite non-negative numbers; `startup+kernel ≤ wait4 CPU (+1 ms)` and `kernel_wall ≤ process wall` on every run (57/57 completed; the 3 "problems" are the 100k `E_LIMIT` cases). Full protocol run under the repaired harness: 647 of 647 completed candidate runs carry a timing line; the 8 without are the error-golden verify runs; the reference never receives the flag (22 reference runs, 0 lines) and refuses it (`exit 2`, usage). Native: duplicate `--timing` → `E_ARGUMENT`, `--timing yes` → `E_ARGUMENT`. Kernel boundaries read in source: native `Timing::start` at the top of `evaluate` (after `codec::parse_inputs` and `DurableHost::open`), report after `value::validate`+`to_json`, before printing and before `host.finish`; baselines `timing_start` after `read_input` (durable: after store open and run row), `timing_report` after the result value is built. `test_native_execution/build/applications/durable`: 32 passed | **CLOSED for the harness and the engines**; **OPEN for the published report**, which is still run-1 (schema 1, derived only; SHA-256 `a6b32bd8…`/`500a86f8…` unchanged). Caveats below on quantization and the Rust baseline's duplicate-flag tolerance |
| 4 | Harness `normalize()` compared with Python `==` (`true == 1`, `42.0 == 42`) | `typed()`/`strict_equal()` in `run_once` | `probes/strict_probe.py`, 30 shapes (`true`/`false`/`42.0`/`4.2e1`/`-0.0`/`"42"`/`null` for ints, nested float/bool, extra/missing key, list element float/bool, `NaN`/`Infinity`, `first_match` `null` vs `""`, `9.223372036854776e18` vs `2^63−1`, a timing line as the last stdout line): every rejection and acceptance as expected; `-0` (JSON integer) still equals `0`, `$type` stripping and `Ok`-unwrapping unchanged. Harness run: 27/27 valid cases strict-equal on all 655 ok candidate runs | **CLOSED**. Residual (pre-existing, unchanged): `normalize` parses the **last** stdout line, so leading garbage lines are ignored |
| 5 | Small-case ratios load-sensitive | not in scope of the repair | Still observed: at load ≈10 the harness's `ints-n10000` ratio was 5.36 [5.14, 5.60] vs run-1 6.40 [6.28, 6.52]; `lists-n10000` 10.83 vs 13.13; `text-n1000` 12.44 vs 14.31; both candidates' sub-25 ms p50s inflated 10–30 %; `durable-n1000` reproduced (10.40 vs 10.50, overlapping). My independent harness at load 3 gave `ints-n10000` 5.38 [5.15, 5.61], `lists-n10000` 11.62, `text-n10000` 39.18 [38.69, 39.67] (overlaps run-1), `durable-n100` 2.04 | **OPEN, environmental** (not a product defect). Published intervals describe within-session noise only |
| 6 | Baseline admission per-operation (`E_CAPABILITY`, store created before refusal); product refuses up front (`E_PERMISSION`, no store) | not in scope | `probes/probe_durable_adversarial.py a`: unchanged — native `E_PERMISSION`, exit 1, **no store file**, no timing line; baseline `E_CAPABILITY`, exit 1, store with 1 artifact + 1 event, no timing line. `E_CAPABILITY` still absent from `design/editor/diagnostic-codes.json` (138 codes; it is emitted only by the baseline, which is lane code, not product) | **OPEN, low** (equivalence nuance; no timing effect) |
| 7 | Receipt claimed scratch under `/private/tmp/benchmarks_r1/` that did not exist | — | The repair's scratch `/private/tmp/benchmarks_repair_1/` **does** exist (baseline-target, bin, bin2, logs). Run-1's binaries remain rebuilt-not-rehashed; the repaired binaries rebuilt to the receipt's hashes (below) | **CLOSED as a note** for the repair receipt |
| 8 | Two-root identity shares the Cargo cache | disclosed, unchanged | Harness run: checkout + root-a + root-b, shared cache, all 12 hashes identical; I re-hashed every binary file myself (table below) | unchanged, disclosed |

## Protocol clause-by-clause (repaired harness, this lane's full protocol run)

The run: `PRIMORDIAL_CARGO_TARGET_DIR=… python3.11 benchmarks/run.py --out /private/tmp/benchmarks_revalidation_r1/protocol-run --scratch /private/tmp/benchmarks_revalidation_r1/scratch` (defaults: protocol sizes, 3 warm-ups, 20 pairs, 60 s, 2 roots, reference checks on; **no `--publish`**). 04:23:53–04:39:20 local, exit 0. Evidence copied here under `protocol-run/` (`report.md`, `report.json`, `samples.jsonl`, `harness.log`, `goldens.json`, `compile-receipts.json`, `baseline-build.log`; home path replaced by `~`).

| Clause (rev 1) | How I checked | Verdict |
|---|---|---|
| Four families; 1k/10k/100k and 10/100/1000 | 30 cases (16 timed incl. 4 startup, 14 edge); 3 × 100k fail at the host boundary | PASS (catalogue); **FAIL for the three 100k cases** (no Primordial measurement) |
| Deterministic inputs, seed 26026 | `report.json.seed` 26026; `independent_goldens.py` recomputed all 30 input SHA-256 and goldens with a different implementation: `ALL EQUAL` (`logs/independent_goldens.log`); the harness's `goldens.json` equals run-1's by construction (same catalogue) | PASS |
| Edge cases outside timing | 14 non-timed cases, all three candidates ok | PASS |
| Goldens independently computed, before timing | `verify_correctness` precedes `time_cases` in `run.py`; goldens equal my re-implementation | PASS |
| Exact output per case; missing/wrong fails the case; nothing discarded | type-strict comparison now; 3 failures listed, kept stdout/stderr of the failed verifies in `runs/` (6 files); 0 timeouts, 0 over RSS budget; exit codes {0: 665, 1: 15} = 3 failed verifies + 12 error-golden edge runs | PASS (reporting) |
| Rust baselines: identical algorithms, **checked arithmetic** | source read + lint + wrap demo (finding 2 above) | **PASS** (was FAIL) |
| Pinned rustc, edition, `-O`, flags, dependencies | `report.json`: rustc 1.99.1 (58cf8f9c3 2026-10-13), edition 2021, each binary's rustc line has `opt-level=3`, `embed-bitcode=no`, `strip=debuginfo`, no `overflow-checks`; 36 locked dependency versions incl. `libc 0.2.186`; `Cargo.lock` SHA-256 `f5e779b7…` equals the file on disk and the repair's tiny run; `Cargo.lock` differs from the pre-repair copy by exactly one line (`"libc",`) | PASS |
| Two clean build roots verify identity | 3 roots (checkout, root-a, root-b), shared Cargo cache (disclosed); I hashed all 12 files: `ints af81fa95…`, `lists 3ea895c0…`, `text b71e7eba…`, `durable 723bf74b…` in every root, equal to the receipt; runtime sources `1c21b5f5…` (receipt) | PASS (shared-cache caveat disclosed) |
| Baseline identity | Built by the harness into a **fresh** target dir (48 crates compiled from nothing, 4.2 s at load 2): `bench-ints d16181f3…`, `bench-lists b5b92ee2…`, `bench-text ea14c96a…`, `bench-durable f9f52c30…` — all four equal the receipt and the repair's tiny run (`shasum` by me) | PASS |
| Fresh process per run; alternate order; 3 warm-ups + 20 pairs | `recompute_stats2.py`: every timed valid case has exactly 20 measured + 3 warm-up samples per candidate, pair indices 0..22, strictly alternating; `samples.jsonl` 680 lines = 82 verify + 78 warm-up + 520 measured; measured CPU and kernel-CPU series identical between `samples.jsonl` and `report.json` | PASS |
| Startup-only cost separately | 4 startup cases, 20 pairs, own table | PASS |
| Full-process **and measured-kernel** CPU/wall | Full-process (`wait4`) and measured kernel CPU + kernel wall (in-process) per case and candidate; `k` (runs with a timing line) = `n` = 20 for every timed case; derived kernel kept and labelled | **PASS for the harness** (was FAIL); the published report still lacks it |
| Peak RSS, p50/p95, all samples, mean/variance | all present; every summary (cpu, wall, rss, cpu_user, cpu_sys, kernel_cpu, kernel_wall, startup_cpu_inproc, derived_kernel_cpu) recomputed from the raw samples to 1e-9 | PASS |
| 95 % paired bootstrap, 1000 resamples, seed 26026 | every cpu/wall/rss/kernel_cpu/kernel_wall interval and all four geometric means reproduced exactly; an independent bootstrap (seed 99, 4000, `random.choices`) within ±0.03 of each CPU bound | PASS |
| Cache policy; fresh writable DB per durable run | stated; `run_once` unlinks the store before each run | PASS |
| Fixed input files; 60 s timeout; 512 MiB budget with enforcement limits | present; 0 timeouts; 0 over budget; limitation stated | PASS |
| No aggregation of failed cases; geomean over valid compute cases beside each ratio | aggregates cover the 6 valid compute cases; failed ids absent from all four aggregates; durable separate | PASS |
| >5 % with interval excluding 1 → provisional meaningful difference | `classify()` reproduced for every metric | PASS |
| Roadmap 1.25x provisional; no unsupported speed claim | `claims.parity_claimed=false`; "No parity claim is made", "provisional and unratified" present; no home paths in `report.md`/`report.json` | PASS |
| Model/network wait never counted | none; stub adapter | PASS (n/a) |
| Published report equals the evidence run | `benchmarks/report.md`/`report.json` = run-1 (`a6b32bd8…`, `500a86f8…`), schema 1, derived kernel only; the repaired harness has produced no published report | **INCOMPLETE** (lane action pending: rerun and publish) |

## Results of the full protocol run under the repaired harness (not a published report; load 10–12 during the compute-family timing)

Full-process CPU ratios with 95 % intervals, this run vs run-1, plus the new measured-kernel ratios (`logs/recompute_stats2.log`):

| case | CPU ratio (this run) | run-1 | overlap | kernel CPU ratio (measured) | kernel wall ratio | my kernel CPU p50 primordial / rust (s) | derived kernel p50 primordial / rust |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 2.456 [2.351, 2.575] | 2.518 [2.461, 2.576] | yes | 162.4 [144.0, 185.1] | 155.8 | 0.000706 / 0.000004 | 0.00068 / 0.00000 |
| ints-n10000 | 5.358 [5.140, 5.604] | 6.398 [6.276, 6.518] | no | 188.3 [177.6, 195.7] | 189.9 | 0.006789 / 0.000035 | 0.00722 / 0.00025 |
| lists-n1000 | 3.253 [3.116, 3.403] | 3.516 [3.458, 3.572] | no | 218.5 [211.3, 226.4] | 229.5 | 0.00186 / 0.00001 | 0.00234 / 0.00015 |
| lists-n10000 | 10.832 [10.382, 11.276] | 13.132 [12.926, 13.331] | no | 276.7 [268.4, 283.9] | 280.1 | 0.01770 / 0.00006 | 0.01834 / 0.00041 |
| text-n1000 | 12.441 [12.064, 12.827] | 14.312 [14.062, 14.560] | no | 97.1 [94.8, 99.4] | 97.2 | 0.02290 / 0.00023 | 0.02343 / 0.00058 |
| text-n10000 | 37.389 [37.014, 37.826] | 39.210 [38.404, 40.239] | no | 102.9 [101.7, 104.2] | 102.7 | 0.23304 / 0.00224 | 0.23678 / 0.00478 |
| durable-n10 | 1.206 [1.196, 1.218] | 1.179 [1.155, 1.204] | yes | 1.157 [1.144, 1.170] | 1.177 | 0.01454 / 0.01262 | 0.01520 / 0.01306 |
| durable-n100 | 2.054 [2.005, 2.107] | 1.972 [1.951, 1.992] | no | 2.069 [2.018, 2.122] | 1.938 | 0.35589 / 0.17693 | 0.36466 / 0.18180 |
| durable-n1000 | 10.396 [9.923, 10.768] | 10.495 [10.332, 10.636] | yes | 10.445 [9.969, 10.819] | 7.875 | 14.771 / 1.371 | 14.793 / 1.377 |
| startup ×4 (ints/lists/text/durable) | 2.02 / 2.13 / 2.36 / 1.34 | 2.00 / 2.16 / 2.42 / 1.35 | yes ×4 | — | — | ≤ 0.00003 / 0.00000 | — |
| compute geomean | **7.744 [7.622, 7.865]** | 8.645 [8.578, 8.709] | no | **162.6 [158.7, 166.4]** | — | — | — |
| durable geomean | **2.954 [2.903, 3.001]** | 2.901 [2.873, 2.930] | yes | **2.924 [2.875, 2.972]** | — | — | — |

Reading. The run was clean (27/27 valid cases, 0 anomalies) and every number in it is reproducible from its samples.
Two things are new and worth stating plainly: (i) the **measured kernel** shows what the derived figure could not — for
the compute families the Rust kernel is 4–35 µs at 1k–10k integers and 0.2–2.2 ms for text, while the Primordial kernel
is 0.7–233 ms, so the kernel ratio is 97–277x (geomean 163x) where the full-process ratio is 2.5–37x (geomean 7.7x):
small-case full-process ratios are dominated by the ~1.5 ms (Rust) and ~3.5 ms (Primordial) start-up; (ii) the full-process
ratios for sub-25 ms cases came out 7–18 % lower than run-1 with non-overlapping intervals, with both candidates' p50s
inflated 10–30 % — the machine was at load 10–12 during that phase (other agents, plus my own `timing_probe.py`, which
overlapped the 04:30:39–04:30:48 window in which ints/lists/text/durable-n10 were timed; disclosed, not corrected).
`durable-n1000` (15 s per run) reproduced run-1 within 1 %.

Caveat on the measured kernel for tiny Rust kernels: `CLOCK_PROCESS_CPUTIME_ID` on this macOS returns microsecond
granularity (observed values 0.000003, 0.000004, 0.000006 for `ints-n1000`), so a 4 µs kernel is quantized to ±25 %;
the harness reports the samples as taken and the bootstrap interval is accordingly wide (144–185). Interpretation, not a
defect.

### Independent cross-check with the validator's own harness (`probes/validator_timing.py`, load ≈3, 3 + 20 pairs)

Separate measurement code (fresh process, `os.wait4`, alternating order, strict comparison on every run, fresh store per
durable run, kept verification stores inspected) against the same binaries, without `--timing`:

| case | validator harness CPU ratio [95 %, seed 26026] | repaired harness run | overlap | run-1 | overlap | p50 primordial / rust (s) | durable store check |
|---|---|---|---|---|---|---|---|
| ints-n10000 | 5.382 [5.154, 5.615] | 5.358 [5.140, 5.604] | yes | 6.398 | no | 0.01054 / 0.00196 | — |
| lists-n10000 | 11.620 [11.249, 11.962] | 10.832 [10.382, 11.276] | yes | 13.132 | no | 0.02104 / 0.00180 | — |
| text-n10000 | 39.182 [38.694, 39.668] | 37.389 [37.014, 37.826] | no (5 %) | 39.210 [38.404, 40.239] | yes | 0.22902 / 0.00580 | — |
| durable-n100 | 2.040 [2.017, 2.069] | 2.054 [2.005, 2.107] | yes | 1.972 | no | 0.25621 / 0.12637 | facts = golden, 0 hash mismatches, op sequence ok, outbox = golden ids, both engines |

All 4 × 46 runs golden-equal, exit 0, no kills, no RSS over budget. The two harnesses agree with each other (3 of 4
intervals overlap; the `text` difference is 5 % with p50s moving 5 % between a load-10 and a load-3 window); both differ
from run-1 on the load-sensitive small cases in the same direction.

## Adversarial probes of the repaired surfaces

### `--timing` (`logs/timing_probe.log`)
- 60 (case, candidate) pairs: stdout byte-identical with/without the flag; stderr empty without it; one line with it on
  every completed run; none on failed runs. In-process figures consistent with `wait4` on every run (e.g.
  `durable-n1000` primordial: startup 0.008 + kernel 18.46 s vs `wait4` 18.50 s; rust: 0.010 + 2.136 vs 2.147).
- Native CLI: duplicate `--timing` → `E_ARGUMENT`; `--timing yes` → `E_ARGUMENT` (the value is parsed as a stray
  argument); misspelt `--timin` → `E_ARGUMENT`. **Rust baseline accepts a duplicate `--timing` silently** (its
  `options()` re-inserts the key) — an asymmetry of the baseline's argument handling, no measurement effect since the
  harness passes the flag once. `--timing yes` → `E_ARGUMENT` in the baseline too.
- Reference interpreter with `--timing`: argparse usage error, exit 2 — it cannot silently accept the flag, so the
  harness's "never passed to the reference" discipline is also enforced by the reference itself.
- The flag never reaches program inputs (`evaluate` sees `options` only for `--fuel`/`--depth-limit`; `host_options`
  is built from named keys); the timing line goes to stderr and `normalize()` reads stdout only; a timing line planted as
  the last **stdout** line fails strict comparison (`strict_probe`).
- `parse_timing` (`logs/strict_probe.log`): two lines → the last wins; `null` or missing fields → `None` (counted as
  unmeasured); a leading space, a different schema or a non-dict `timing` → ignored and kept as stderr text. It **does**
  accept negative, `NaN` and `Infinity` numeric fields, and `summarize()`/`paired_bootstrap()` would then carry `nan`
  into the report rather than flagging it. Neither engine can emit those: `serde_json` serializes a non-finite `f64` as
  `null` (which the parser treats as unmeasured), and the deltas are monotonic. Latent hardening opportunity only.

### Durable family with `--timing` (`logs/probe_durable_adversarial_*.log`)
| probe | primordial native | rust baseline |
|---|---|---|
| (a) capabilities without `model.call`, n10 | `E_PERMISSION`, exit 1, no store, no timing line | `E_CAPABILITY`, exit 1, store with 1 artifact/1 event, no timing line |
| (a2) `--max-calls 5`, 10 events | `E_BUDGET`, exit 1; 11 artifacts, 26 events, 5 intents/outbox/receipts; no timing line | identical counts; no timing line |
| (b) SIGKILL mid n1000, integrity, rerun same store | killed at 3.0 s: integrity ok, 663 artifacts, 1656 events, 332 intents, **1 intent without receipt**, 0 hash mismatches; rerun → `E_EFFECT_UNCERTAIN`, exit 1, store unchanged, no timing line | killed at 0.6 s with a hot rollback journal: integrity ok, 742 artifacts, 1855 events, 371 intents, 0 pending; rerun → complete in 1.1 s **with a timing line** (kernel 0.878 s CPU, replay included), final store = golden facts, outbox = golden ids |
| (c) one artifact body tampered; rerun / fresh run id | `E_INTEGRITY` / `E_INTEGRITY` | `E_INTEGRITY` / `E_INTEGRITY` |
| (d) fresh n100 store | 5 726 208 bytes, 11 tables, intent identity 48 717–48 732 bytes, `g_intents` 4 919 296 bytes; facts = golden | 434 176 bytes, 6 tables, intent identity 357–358 bytes; facts = golden |

Durability is not weakened by the repair: artifact ids still equal the SHA-256 of their bodies, intents stay
transactional, tampered closures are refused, the uncertain intent blocks retry. The baseline's `E_EFFECT_UNCERTAIN`
branch is still source-inspected, not exercised (my kill did not land in its sub-millisecond window). Note that on a
resumed (replayed) baseline run the kernel figure includes replay; the protocol never times a resumed run.

### Malformed inputs (`logs/probe_malformed.log`)
23 shapes: same `status` and exit code in both candidates for every shape; same diagnostic code in 20/23 (baseline
`E_INPUT_TYPE` vs product `E_INPUT` for missing key / top-level array — vocabulary, unchanged from the earlier lane).
No shape accepted by one engine and refused by the other.

### Tests
- `python3.11 -m unittest tests.test_benchmarks` → **25 passed**, 1.3 s (`logs/unittest-test_benchmarks.log`).
- `python3.11 -m unittest tests.test_native_execution tests.test_native_build tests.test_native_applications
  tests.test_native_durable` → **32 passed**, 19.1 s with a warm shared cache (`logs/native-tests.log`).
- The repair's tiny run recounted from its `samples.jsonl`: 146 runs, 124 ok candidate runs, 116 with a timing line, the
  8 without are the four error-golden overflow cases × 2 candidates; 0 reference timing lines; `startup+kernel ≤ cpu` on
  every run — the receipt's numbers are confirmed.

## Findings (ranked)

1. **Three protocol-fixed cases still unmeasured** (`ints/lists/text-n100000`), `E_LIMIT` at the 1 MiB host-input
   boundary in both engines, exact at 1 048 577 bytes. Unchanged by design; the repair's scratch trial (64 MiB bound)
   shows they complete in ≤ 3 s if the owner moves the bound. Required evidence missing → target FAIL. Product change
   or protocol amendment needed; owner decision.
2. **Published benchmark report is stale relative to the repaired harness**: `benchmarks/report.md`/`report.json` are
   run-1 (schema 1, derived kernel, pre-fix baselines `da021d80…`). The contract's "published report equals the
   evidence run" cannot be re-established until the lane reruns and publishes; this lane's protocol run shows the harness
   is ready for it. Lane action (receipt/report), not product code.
3. **Prerequisite VAL-C-PARITY has no validation record** (`ops/contracts/VAL-C-PARITY.md` exists; no
   `language/validation/*parity*`, no entry in `VALIDATION.md`). Unestablished; a further reason the target cannot pass
   from this lane alone.
4. **Load sensitivity of small-case ratios persists** (environmental): compute full-process ratios moved 7–18 % and the
   compute geomean from 8.65 to 7.74 with non-overlapping intervals at load 10–12. The measured kernel ratios are a
   steadier quantity for the compute families and should be read beside the full-process ones.
5. **Rust baseline tolerates a duplicate `--timing`** where the native CLI refuses it (`E_ARGUMENT`). Harmless to the
   measurement; a one-line tightening in `common::options()`. Low.
6. **`parse_timing` accepts non-finite or negative timing numbers** that would propagate `nan` into summaries. Neither
   engine can emit them. Latent hardening only. Low.
7. Earlier finding 6 (baseline admission per-operation; `E_CAPABILITY` unregistered, baseline-only) unchanged. Low.

## Limits

- VAL-C-PARITY: not established by me; no record found.
- My `timing_probe.py` ran during the harness's compute-family timing window (04:30:39–04:30:48) and the machine was at
  load 10–12 from other agents during the whole compute phase; the durable phase ran at load 6→3. Timings are reported
  as taken; no quiet-machine control exists.
- The three roots of the harness run share the Cargo cache (disclosed by the harness); I did not repeat a
  fresh-target native compile this session (the earlier lane did, for `ints`).
- Overflow of the `text` counters cannot be exercised below the host boundary; closure of finding 2 rests on source
  reading, the lint test and the rebuilt binary's golden equality.
- The baseline's `E_EFFECT_UNCERTAIN` branch was read, not exercised.
- `synchronous=FULL` verified by source only.
- Not done: the whole test suite (integrator), any live/model path, profiling, any product edit, publishing.
- Scratch left under `/private/tmp/benchmarks_revalidation_r1/` (371 MB: baseline target, binaries, roots, probe stores
  including a 165 MB killed-run store); disk stayed above 16 GiB free.

## Files in this directory

- `report.md` (this), `independent_goldens.py` (re-executed), `probes/` (`recompute_stats2.py`, `timing_probe.py`,
  `strict_probe.py`, `probe_durable_adversarial.py`, `probe_100k.sh`, `probe_malformed.py`, `validator_timing.py`;
  executed from `/private/tmp/benchmarks_revalidation_r1/probes/`, copies here with the home path replaced by `~`)
- `logs/*.log` — every output quoted above
- `protocol-run/` — the full protocol run under the repaired harness (`report.md`, `report.json` with every sample,
  `samples.jsonl`, `harness.log`, `goldens.json`, `compile-receipts.json`, `baseline-build.log`)
- `rerun/` — the validator-harness cross-check (`samples.jsonl`, `summary.json`)

## Shared record snippets

### For `language/VALIDATION.md`

```
## 2026-10-27 — Revalidation of VAL-C-BENCH after benchmarks_repair_1 (benchmarks_revalidation_r1, Claude)

Report: `validation/benchmarks_revalidation_r1/report.md`. Verdict **FAIL** (honest, incomplete). Earlier defects
2 (unchecked `text` counters), 3 (derived-only kernel) and 4 (`==` comparator) are **closed**: checked adds verified
by source, lint and a golden-equal rebuilt binary; both candidates measure kernel CPU/wall in-process (`--timing`,
stdout byte-identical, line only on completed kernels); the comparator rejects 30 adversarial shapes. Defect 1 (1 MiB
input bound; 100k cases unmeasurable) is open by owner decision and keeps the target at FAIL; the published
`benchmarks/report.*` is still run-1 (schema 1); VAL-C-PARITY has no validation record.

| Check | Observed |
|---|---|
| Full frozen protocol under the repaired harness (validator's run, not published) | exit 0; 27/30 valid (3 × 100k E_LIMIT); 647/647 completed candidate runs with a timing line; every statistic, interval and all four geomeans reproduced from raw samples; identity agree across 3 roots; 8 binary hashes = receipt |
| Measured kernel | compute geomean kernel CPU ratio 162.6 [158.7, 166.4] vs full-process 7.74 [7.62, 7.87]; durable 2.92 vs 2.95; Rust compute kernels are 4 µs–2.2 ms, so small-case full-process ratios are start-up dominated |
| Distributions vs run-1 | durable-n1000 within 1 %; sub-25 ms cases 7–18 % lower ratios at load 10–12 (both candidates inflated); validator's own harness at load 3 agrees with the repaired harness on 3 of 4 cases |
| Durable adversarial with `--timing` | capability refusal / budget / SIGKILL / tamper behave as before; no timing line on failed runs; integrity ok |
| `tests.test_benchmarks` 25 passed; native execution/build/applications/durable 32 passed |
```

### For `language/REMEMBRANCE.md`

```
### 2026-10-27 — The benchmark's kernel, measured

The revalidation found the three cheap repairs real: counters that cannot wrap, a comparator that knows a boolean from
an integer, and two engines that each report their own kernel time on stderr without changing a byte of stdout. Running
the whole protocol again with the repaired harness taught something the derived figure had hidden: the Rust kernels
for a thousand integers take four microseconds, so the small-case ratios everyone reads are mostly process start-up;
measured kernel to kernel, the compute families stand at about 160x, not 8x. The large finding is unchanged and
honestly so — a mebibyte of input is still the host's ceiling, three protocol cases still have no measurement, and the
published report is still the first run's. The owner's decision, and one republish, stand between the lane and a pass.
```

### For `BUGS_AND_ITERATIONS.md`

```
- benchmarks_revalidation_r1: VAL-C-BENCH still FAIL (honest/incomplete). Repair findings 2–4 closed (checked `text`
  counters; measured in-process kernel CPU/wall via `--timing`; type-strict comparator). Open: 1 MiB `--input-file`
  bound leaves 100k cases unmeasured (owner); published `benchmarks/report.*` still run-1 (schema 1) — rerun+publish
  pending; VAL-C-PARITY unvalidated. Low: baseline accepts duplicate `--timing`; `parse_timing` accepts
  NaN/negative numbers (engines cannot emit them). Full protocol under the repaired harness ran clean in the validator's
  evidence dir: compute geomean 7.74x full-process, 162.6x measured kernel.
```
