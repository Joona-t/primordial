# bench_scrutiny_r1 — independent validation of VAL-C-BENCH

Lane `bench_scrutiny_r1`, branch `claude/primordial-language-continue`, 2026-10-27 02:26–02:38 local, Claude (validator).
Resumed after an interrupted first attempt. Every observation below comes from commands run in this session: the
earlier attempt's partial logs were deleted, and its two probe scripts (`independent_goldens.py`,
`validator_timing.py`) were re-executed. Product, tests and receipts were read-only; this directory and
`/private/tmp/bench_scrutiny_r1/` are the only places written.

Read as claims: `reports/benchmarks_r1.md`, `benchmarks/report.md`, `benchmarks/report.json`,
`reports/benchmarks_r1/run-1/*`, `design/benchmarks.md`. Binding texts: `ops/contracts/VAL-C-BENCH.md`,
`ops/evaluation-protocol.md` (revision 1), `ops/guides/validation.md`, `ops/guides/validation-cde.md`.

Toolchain observed: Python 3.11.17 (`~/.local/bin/python3.11`), rustc/cargo 1.99.1 (Homebrew), macOS 27.0.1,
Apple M4, 10 cores, `getconf ARG_MAX` = 1048576. `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`
for the shared-cache compiles; `/private/tmp/bench_scrutiny_r1/fresh-target` for the fresh-target compile;
`CARGO_TARGET_DIR=/private/tmp/bench_scrutiny_r1/baseline-target` for the baseline build. Other agents were
building and testing concurrently: load average 5.6–8.6 during the first timing rerun, 2.7–5.0 during the later ones.

## Verdict

| Target | Verdict | Reason |
|---|---|---|
| VAL-C-BENCH | **FAIL** | The harness, statistics, binary identities, goldens, report wording and the baselines' durability all check out independently (details below), but (1) the protocol's three 100 000-element compute cases have no Primordial measurement — correctness fails at the product's 1 MiB host-input boundary, which I confirmed to the byte; (2) the Rust `text` baseline's counters are unchecked wrapping `+=` where the protocol demands checked arithmetic; (3) "measured-kernel" CPU/wall is derived, not measured; (4) the prerequisite VAL-C-PARITY has no validation record I could find. The contract says each missing/incorrect case fails correctness and missing required evidence is not a pass. Nothing is hidden: this is an honest, well-built, incomplete result. |

## Protocol clause-by-clause

| Clause (ops/evaluation-protocol.md rev 1) | How I checked | Verdict |
|---|---|---|
| Four fixed families; sizes 1k/10k/100k and 10/100/1000 | `goldens.PROTOCOL_SIZES`; 30 cases in `report.json` (16 timed incl. 4 startup, 14 edge) | PASS (catalogue); **FAIL for the three 100k cases** (no Primordial result) |
| Deterministic inputs, seed 26026 | `goldens.SEED == 26026`, SplitMix64; `report.json.seed == 26026`; SHA-256 of all 30 `run-1/inputs/*.json` recomputed, equal to `goldens.json` and `report.json` | PASS |
| Empty / negative / overflow / error cases outside timing | 14 non-timed edge cases; all three candidates ok on them in run-1 | PASS |
| Goldens independently calculated, before timing | My re-implementation (`independent_goldens.py`: regex tokenizer, explicit truncated remainder, `json.dumps` ids) equals all 30 goldens; `run.py` runs `verify_correctness` before `time_cases` | PASS |
| Every input exact; missing/wrong fails that case; no case discarded | 3 failures listed in the report's correctness table and `failures`; kept stdout of the three failed runs read: `E_LIMIT "Host file exceeds 1 MiB"` | PASS (reporting) |
| Rust baselines: identical algorithms and **checked arithmetic** | Read `src/common.rs`, `src/bin/*.rs`; grep `wrapping_|unchecked|saturating_|+=` | **FAIL (minor)**: `text.rs:28-32` `records += 1; tokens += count; scalars += …; matches += 1` are plain `i64 +=`; `Cargo.toml` sets no `overflow-checks`, so in `--release` they wrap silently, while the Primordial workload's `acc.tokens + count` etc. are checked. Unreachable at protocol sizes (max 3 638 188) so no measured effect, but the clause is not met. `ints.rs`/`lists.rs` use `checked_add/mul/sub`. |
| Pinned rustc, edition, `-O`, flags and dependencies recorded | `report.json`: rustc 1.99.1 line, edition 2021, `-C opt-level=3 -C embed-bitcode=no -C strip=debuginfo` per binary, 37 locked dependency versions, `Cargo.lock` SHA-256 | PASS |
| Two clean build roots verify candidate identity | run-1: checkout + root-a + root-b, shared Cargo cache (disclosed). I recompiled all four workloads from my checkout (shared cache) and `ints` from a **separate fresh target directory** (529 MB built from nothing in 23 s): all five hashes equal run-1's | PASS (shared-cache caveat disclosed; closed here for one workload) |
| Baseline identity | Rebuilt `--release --offline --locked -v` into a fresh target dir: four hashes identical to run-1 | PASS |
| Fresh process per run; alternate order; 3 warm-ups then 20 measured pairs | `run.py`: `Popen` + `os.wait4` per run; `order = (C,B) if pair%2==0 else (B,C)`. `recompute_stats.py`: every timed valid case has exactly 20 measured + 3 warm-up samples per candidate, pair indices 0..22, strictly alternating; `samples.jsonl` 680 lines = 82 verify + 78 warm-up + 520 measured; measured CPU series identical between `samples.jsonl` and `report.json` | PASS |
| Startup-only empty-run cost separately | 4 startup cases, 20 pairs each, own table | PASS |
| Report full-process **and measured-kernel** CPU/wall | Full-process present. Kernel CPU is "derived: full-process minus startup p50", labelled so; kernel wall absent | **FAIL (deviation, disclosed)** |
| Peak RSS bytes, p50/p95, all samples, mean/variance | Present per case/candidate; `ru_maxrss` bytes on macOS; nearest-rank percentiles; sample variance. Every published n/mean/variance/p50/p95/min/max recomputed from the raw samples to 1e-9 | PASS |
| 95 % paired bootstrap, 1000 resamples, seed 26026 | Re-implemented by-index resampling with `random.Random(26026)`: every CPU/wall/RSS interval and both geometric-mean intervals reproduced exactly; an independent bootstrap (seed 99, 4000 resamples, `random.choices`) lands within ±0.02 of each published bound | PASS |
| Cache policy stated; fresh writable DB per durable run | Stated; `run_once` unlinks the store before each run | PASS |
| Fixed input files; 60 s timeout; 512 MiB budget, enforcement limits reported | Files under `run-1/inputs`; SIGKILL watchdog; RSS budget recorded, not enforced, stated; 0 timeouts, 0 over budget | PASS |
| Do not aggregate failed cases; geomean over valid compute cases beside each ratio | `aggregates.cases` = the 6 valid compute cases; the 3 failed ids absent; durable aggregated separately; per-case ratios tabled | PASS |
| >5 % with interval excluding 1 → provisional meaningful difference; else inconclusive | `classify()` does exactly this; recomputed classifications agree | PASS |
| Roadmap 1.25x provisional; no unsupported speed claim | `report.md`: "No parity claim is made", "provisional and unratified"; `claims.parity_claimed == false`; 8.65x reported beside the figure, not judged | PASS |
| Model/network wait never counted as speed | No model call anywhere; derive adapter is the in-process stub (disclosed) | PASS (n/a) |
| Published report equals the evidence run | `shasum -a 256`: `benchmarks/report.md` = `run-1/report.md` (`a6b32bd8…`); `report.json` = `run-1/report.json` (`500a86f8…`) | PASS |

## What I ran and what I saw

Paths relative to `language/` unless absolute. Logs: `validation/bench_scrutiny_r1/logs/` (home path replaced by
`~`). Scripts: `validation/bench_scrutiny_r1/probes/` plus the two top-level `.py` files.

### 1. Baselines rebuilt in a fresh target directory

```
CARGO_TARGET_DIR=/private/tmp/bench_scrutiny_r1/baseline-target cargo build --release --offline --locked -v   (in benchmarks/baseline)
Finished `release` profile [optimized] target(s) in 17.06s
bench-durable 14743c37bcf00a2d9f8590052b69f7cba31e9d607577afe1600f5e4b4f340f30
bench-ints    d572b4e28fcc22e424020d1a13abf75729b2ab9a76e71a9c6aa9e3c373222cc8
bench-lists   af5a6162e49bf3c7fb2268f825046fa16680c7c1f583eb8b8cbcf47303a03d40
bench-text    da021d809c2d49276a663598154ff9268477601a04c9a952f378c3764f1b9ed4
```
All four equal `report.json` and the receipt. The rustc lines in `logs/baseline-build.log` carry
`--edition=2021 -C opt-level=3 -C embed-bitcode=no -C strip=debuginfo`, as in run-1.

### 2. Primordial workloads recompiled: third root and a fresh cache

```
python3.11 -m primordial compile benchmarks/workloads/<f>.prm --json --output /private/tmp/bench_scrutiny_r1/bin/<f>   (shared cache, ~1 s each)
ints    b919ff3e569a0352de9df41c478e5660bca3120f13fd51ba5cc8c13a8dbb9484   closure 9eff99ec…
lists   1fb42ec61aeb9f2a784db41ee5f07c63570b6ed1206f5e273b954f417ddb371f   closure fe6f6309…
text    4c8de0f2ed5881169ccea087b6651ff75143cda6b892fbbd67f3ae56db10d9cf   closure 2f9407a0…
durable e6e572cc9d143fa67a1bdd9c993f3c5734039645972c5e09d287f7c6a312bcb4   closure 23b378b4…
PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/bench_scrutiny_r1/fresh-target … compile ints.prm → b919ff3e…  (529 MB target built from nothing, 23 s)
```
Every hash equals run-1's `binary_sha256`. Note: the receipt says scratch was left under `/private/tmp/benchmarks_r1/`;
that directory **does not exist** now, so run-1's own binaries could not be re-hashed; rebuilding reproduced them.

### 3. Goldens recomputed independently

`python3.11 validation/bench_scrutiny_r1/independent_goldens.py` → 30/30 `golden EQUAL  input-sha ok`, `ALL EQUAL`
(`logs/independent_goldens.log`).

### 4. Lane unit tests

`python3.11 -m unittest tests.test_benchmarks` → `Ran 19 tests in 1.136s  OK` (`logs/unittest-test_benchmarks.log`).
Only this lane's test file; the full suite is the integrator's.

### 5. Statistics and structure recomputed from raw samples (`probes/recompute_stats.py`, `logs/recompute_stats.log`)

680 sample lines; 3 not-ok (the three 100k verification runs, `E_LIMIT`); 0 timeouts; 0 over the RSS budget; exit
codes {0: 665, 1: 15} (3 failed verifies + 12 expected error-golden edge runs across three candidates); every summary,
ratio, interval, classification and both geometric means reproduced; `PROBLEMS: none`.

| case | published CPU ratio [95 %] | independent bootstrap (seed 99, 4000) |
|---|---|---|
| ints-n1000 | 2.518 [2.461, 2.576] | [2.464, 2.572] |
| ints-n10000 | 6.398 [6.276, 6.518] | [6.271, 6.518] |
| lists-n1000 | 3.516 [3.458, 3.572] | [3.465, 3.570] |
| lists-n10000 | 13.132 [12.926, 13.331] | [12.929, 13.326] |
| text-n1000 | 14.312 [14.062, 14.560] | [14.070, 14.582] |
| text-n10000 | 39.210 [38.404, 40.239] | [38.382, 40.224] |
| durable-n10 | 1.179 [1.155, 1.204] | [1.153, 1.205] |
| durable-n100 | 1.972 [1.951, 1.992] | [1.951, 1.991] |
| durable-n1000 | 10.495 [10.332, 10.636] | [10.346, 10.635] |
| compute geomean | 8.6452 [8.5781, 8.7094] | reproduced exactly (seed 26026) |
| durable geomean | 2.9007 [2.8733, 2.9302] | reproduced exactly (seed 26026) |

### 6. The 100k boundary is genuine product behaviour (`probes/probe_100k.sh`, `logs/probe_100k.log`)

| probe | observed |
|---|---|
| native `ints`/`lists`/`text` on `run-1/inputs/*-n100000.json` (1 349 054 / 1 349 080 / 6 993 673 bytes) | `{"status":"error","diagnostic":{"code":"E_LIMIT","message":"Host file exceeds 1 MiB"}}`, exit 1, all three |
| Rust `bench-*` on the same files | complete, exit 0, equal to the goldens: ints `-192113392586885`; lists `{"kept":66801,"total":-221214364231747}`; text `{"records":100000,"tokens":749093,"scalars":3638188,"matches":19217,"first_match":"rec-000005","longest":12}` |
| native `ints --inputs "$(cat ints-n100000.json)"` | shell: `argument list too long` (ARG_MAX 1 048 576) |
| reference `primordial run ints.prm --input-file ints-n100000.json` | `E_LIMIT "Source exceeds 1 MiB"`, exit 1 |
| validator-made files of exactly 1 048 576 and 1 048 577 bytes | 1 048 576 → complete (`95324000000000`), exit 0; 1 048 577 → `E_LIMIT`, exit 1 (`native_src/src/cli.rs:29`, `__main__.py:19`) |

The three failures are real, reproducible and at the product's host boundary. The protocol's 100k sizes cannot be
measured for Primordial without a product or protocol change (owner decision, `ops/decisions/native-input-boundaries.md`).

### 7. Harness normalizer weak spots (`logs/normalize_probes.log`)

`run.normalize()` compares with Python `==`: a candidate printing `true` equals golden `1`, and `42.0` equals `42`
(both confirmed `True`). Extra record keys do not pass (good); leading non-JSON lines are ignored (last line parsed);
trailing garbage fails. Neither candidate emits bools/floats for integer results, and my reruns used a strict
comparator with no failures, so run-1's correctness stands; this is a latent hidden-pass vector, not an observed one.

### 8. Malformed inputs to both candidates (`probes/probe_malformed.py`, `logs/probe_malformed.log`)

23 shapes (floats, bools, strings, null, missing key, non-JSON, ±2^63 out of range, exponent, `-0`, `NaN`, top-level
array, duplicate key, ids/texts length mismatch, non-text query, unpaired surrogate, NEL/NBSP separators, empty query,
`i64::MIN` through `2v-1`). Every case: same `status` and exit code in Primordial native and the Rust baseline; same
diagnostic code in 20/23 (baseline `E_INPUT_TYPE` vs product `E_INPUT` for missing key / top-level array —
vocabulary, not acceptance). Duplicate key: last wins in both. `i64::MIN` map: `E_OVERFLOW` in both. No shape was
accepted by one engine and refused by the other.

### 9. Durable family: durability not weakened (`probes/probe_durable_adversarial.py`, two logs)

| probe | primordial native | rust baseline |
|---|---|---|
| (a) capabilities file without `model.call`, n10 | `E_PERMISSION`, exit 1, **no store file created** | `E_CAPABILITY`, exit 1; store created with 1 artifact + 1 `remember` event before `derive` admission refused |
| (a2) `--max-calls 5`, 10 events | `E_BUDGET`, exit 1; 11 artifacts, 26 events, 5 intents, 5 outbox, 5 provider receipts | `E_BUDGET`, exit 1; identical counts |
| (b) SIGKILL mid n1000 run → `integrity_check` → rerun on the same store | killed at 3.0 s: integrity ok, 641 artifacts, 1601 events, 321 intents, **1 intent without receipt**; rerun → `E_EFFECT_UNCERTAIN`, exit 1, store unchanged | killed at 0.6 s: integrity ok, 702 artifacts, 1752 events, 351 intents, 0 pending; rerun → complete in 1.2 s; final store equals golden facts, outbox artifacts equal golden derived ids |
| (c) one artifact body tampered; rerun same run id / fresh run id | `E_INTEGRITY` / `E_INTEGRITY` | `E_INTEGRITY` / `E_INTEGRITY` |
| (d) fresh n100 store | 5 726 208 bytes; `g_intents` 4 919 296 bytes, intent identity 48 717–48 732 bytes each; `g_runs.identity` 48 243 bytes; 11 tables (adds `g_children`, `g_mailboxes`, `g_messages`, `g_reconciliations`, `g_state`); user_version 2; facts equal golden | 434 176 bytes; `g_intents` 45 056 bytes, intent identity 357–358 bytes; `g_runs.identity` 153 bytes; 6 tables; user_version 2; facts equal golden |

Both keep every artifact id equal to the SHA-256 of its stored body, keep intents transactional, refuse tampered
closures and refuse to retry an uncertain intent (the baseline's pending-intent branch exists in `durable.rs`; my kill
did not land inside its sub-millisecond window, so that branch is source-inspected, not exercised). The baseline is
slightly *less* strict than the product on up-front admission (a). The receipt's structural disclosure (intent identity
embeds the full inputs) is confirmed: 48.7 KB per intent vs 357 bytes; at n1000, 486 407 640 bytes of intents in a
495 382 528-byte store vs 358 890 bytes in 3 969 024.

### 10. Independent paired timing reruns (`validator_timing.py`)

Separate harness from `run.py`: fresh process per run, `os.wait4` CPU and peak RSS, alternating order, strict output
comparison on every run, fresh store per durable run, kept verification stores inspected (every artifact hash, op
sequence, outbox artifacts vs golden ids). Binaries from sections 1–2 (hash-identical to run-1's). Every one of the
13 cases below: all runs equal to the goldens, exit 0, no kills, no RSS over 512 MiB; durable verification stores
equal the golden facts with 0 hash mismatches.

**Rerun A** — 3 + 20 pairs, load 5.6–8.6 (`rerun/`, `rerun-small.log`):

| case | candidate | my CPU p50 / mean / min–max (s) | run-1 p50 / mean / min–max (s) | mine inside run-1 min–max | RSS p50 mine / run-1 (MiB) |
|---|---|---|---|---|---|
| ints-n10000 | primordial | 0.02002 / 0.01890 / 0.01113–0.02343 | 0.00955 / 0.00956 / 0.00936–0.00993 | 0 % | 8.9 / 8.8 |
| ints-n10000 | rust | 0.00413 / 0.00381 / 0.00167–0.00472 | 0.00148 / 0.00149 / 0.00141–0.00168 | 5 % | 2.4 / 2.4 |
| lists-n10000 | primordial | 0.02345 / 0.02698 / 0.02123–0.04012 | 0.02039 / 0.02041 / 0.02026–0.02067 | 0 % | 10.2 / 10.4 |
| lists-n10000 | rust | 0.00219 / 0.00276 / 0.00171–0.00450 | 0.00155 / 0.00155 / 0.00146–0.00166 | 0 % | 2.5 / 2.5 |
| text-n10000 | primordial | 0.24421 / 0.24563 / 0.23341–0.26542 | 0.23379 / 0.23560 / 0.22995–0.27504 | 100 % | 14.1 / 14.0 |
| text-n10000 | rust | 0.00628 / 0.00634 / 0.00603–0.00703 | 0.00601 / 0.00601 / 0.00573–0.00659 | 95 % | 5.0 / 5.0 |
| durable-n100 | primordial | 0.28488 / 0.28642 / 0.27179–0.32132 | 0.26751 / 0.26796 / 0.26356–0.27723 | 15 % | 15.8 / 15.6 |
| durable-n100 | rust | 0.14266 / 0.14217 / 0.13411–0.16176 | 0.13522 / 0.13589 / 0.13243–0.14020 | 40 % | 4.3 / 4.3 |

| case | my CPU ratio [95 %, seed 26026] | run-1 | overlap | my wall ratio / run-1 |
|---|---|---|---|---|
| ints-n10000 | 4.963 [4.477, 5.452] | 6.398 [6.276, 6.518] | **no** | 3.11 / 4.43 |
| lists-n10000 | 9.766 [8.839, 10.765] | 13.132 [12.926, 13.331] | **no** | 6.86 / 8.66 |
| text-n10000 | 38.730 [38.150, 39.288] | 39.210 [38.404, 40.239] | yes | 32.85 / 33.72 |
| durable-n100 | 2.015 [1.986, 2.046] | 1.972 [1.951, 1.992] | no (points within 2.2 %) | 1.87 / 1.70 |

**Rerun B** — durable-n1000, 1 + 5 pairs (time budget), load falling 5→3 (`rerun-n1000/`):

| candidate | my CPU p50 / mean / min–max (s) | run-1 (20 pairs) | mine inside run-1 range | RSS p50 (MiB) | store bytes |
|---|---|---|---|---|---|
| primordial | 14.927 / 15.008 / 14.667–15.576 | 14.981 / 15.317 / 14.572–17.141 | 100 % | 28.4 | 495 382 528 (486 407 640 in `g_intents`) |
| rust | 1.489 / 1.469 / 1.374–1.504 | 1.431 / 1.459 / 1.350–1.663 | 100 % | 9.2 | 3 969 024 |

CPU ratio 10.214 [9.926, 10.523] vs run-1 10.495 [10.332, 10.636] — overlapping. Wall ratio 8.55 (run-1 6.83).

**Rerun C** — the other sizes and two startup cases, 3 + 20 pairs, load 2.9–5.0 (`rerun-extra/`):

| case | my CPU p50 primordial / rust (s) | run-1 p50 | my CPU ratio [95 %] | run-1 ratio [95 %] | overlap |
|---|---|---|---|---|---|
| ints-n1000 | 0.00354 / 0.00131 | 0.00333 / 0.00130 | 2.703 [2.614, 2.788] | 2.518 [2.461, 2.576] | no (7 %) |
| lists-n1000 | 0.00492 / 0.00137 | 0.00457 / 0.00130 | 3.563 [3.423, 3.694] | 3.516 [3.458, 3.572] | yes |
| text-n1000 | 0.02683 / 0.00195 | 0.02586 / 0.00181 | 13.840 [13.446, 14.205] | 14.312 [14.062, 14.560] | yes |
| durable-n10 | 0.01944 / 0.01594 | 0.01839 / 0.01554 | 1.221 [1.210, 1.232] | 1.179 [1.155, 1.204] | no (3.5 %) |
| ints-startup | 0.00275 / 0.00129 | 0.00255 / 0.00125 | 2.142 [2.039, 2.240] | 2.001 [1.940, 2.060] | yes |
| durable-startup | 0.00452 / 0.00326 | 0.00523 / 0.00380 | 1.370 [1.340, 1.401] | 1.350 [1.320, 1.379] | yes |

**Rerun D** — the two non-overlapping cases of rerun A repeated at load 2.7 (`rerun-repeat/`):

| case | my CPU p50 primordial / rust (s) | run-1 p50 | my CPU ratio [95 %] | run-1 | overlap |
|---|---|---|---|---|---|
| ints-n10000 | 0.00958 / 0.00154 | 0.00955 / 0.00148 | 6.381 [6.179, 6.575] | 6.398 [6.276, 6.518] | yes |
| lists-n10000 | 0.02019 / 0.00154 | 0.02039 / 0.00155 | 13.320 [12.948, 13.732] | 13.132 [12.926, 13.331] | yes |

Reading: run-1's distributions reproduce on this machine when the load is near 3 (reruns B–D: every case within
7 % of run-1's point, 9 of 12 intervals overlapping, the ≥0.2 s cases within 2 %). Under load 6–8 (rerun A) the
sub-25 ms cases inflate 2–3x in *both* candidates and the ratios shift by a quarter with non-overlapping intervals.
The published intervals therefore describe within-session noise only; the receipt's "machine not quiet" caveat is the
right one, and small-case ratios should be read as load-sensitive. Direction and order of magnitude never changed:
Primordial native costs about 2.5–39x the baseline's CPU on compute cases and 1.2–10.5x on durable cases.

## Findings (ranked)

1. **Three protocol-fixed cases unmeasured** (`ints/lists/text-n100000`): `E_LIMIT` at the 1 MiB host-input boundary
   in both engines; `--inputs` cannot carry them either (ARG_MAX 1 MiB). Honestly reported as failed, never aggregated.
   Resolution needs a product change (boundary or chunked input) or a protocol amendment — an owner decision.
   Severity: high for the target (required evidence missing), none for honesty.
2. **Rust `text` baseline uses unchecked `+=` counters** (`benchmarks/baseline/src/bin/text.rs:28-32`) in a release
   profile without `overflow-checks`; the protocol demands checked arithmetic. Unreachable at protocol sizes, no
   measured effect, trivial fix (`checked_add`, or `overflow-checks = true` in `[profile.release]`). Severity: low.
3. **"Measured-kernel" CPU/wall is derived, not measured**; kernel wall absent. Protocol deviation, disclosed.
   Severity: low.
4. **Small-case ratios are load-sensitive**: at load 6–8 the validator's intervals for `ints-n10000` and
   `lists-n10000` did not overlap run-1's (both candidates 2–3x slower); at load 2.7 they reproduced. Published
   intervals understate between-session uncertainty on this shared host. Environmental; a quiet-machine run would
   settle it. Severity: medium for interpretation, not a product defect.
5. **Harness normalizer accepts `true`/`42.0` for golden `1`/`42`** (Python `==`). Latent hidden-pass vector, not
   triggered by either candidate. Severity: low.
6. **Baseline admission is per-operation, the product's is up-front**: with `model.call` ungranted the baseline
   creates the store and performs `remember` before refusing at `derive`; Primordial refuses before creating the
   store. The baseline's `E_CAPABILITY` is not a product code (`E_PERMISSION` is) and is unregistered in
   `design/editor/diagnostic-codes.json`; it is emitted only by the baseline. Equivalence nuance, no timing effect.
   Severity: low.
7. **Receipt claim stale**: "Scratch left in place under `/private/tmp/benchmarks_r1/`" — the directory does not
   exist; run-1's binaries could not be re-hashed from scratch (reproduced by rebuilding). Severity: note.
8. **Two-root identity shared the Cargo cache** (disclosed). Closed here for `ints` with a fresh target directory;
   the other three workloads are shown identical only across shared-cache roots. Severity: note.

## Limits

- **Prerequisite VAL-C-PARITY**: no validation record found (`grep -n parity VALIDATION.md` empty; no
  `language/validation/*parity*`). The contract's `Needs` is unestablished by me — INCOMPLETE, and a further reason
  the target cannot be PASS from this lane alone.
- No quiet-machine control was available; load averages are recorded per rerun above.
- Rerun B (durable-n1000) used 1 + 5 pairs, not 3 + 20.
- The baseline's `E_EFFECT_UNCERTAIN` branch was verified by reading `durable.rs`, not exercised.
- `synchronous=FULL` in both candidates was verified by source (`native_src/src/durable.rs:60`; `bench-durable`
  `main`), not observed at run time.
- The fresh-target identity check covers `ints` only.
- Not done: the full test suite, any live/model path, any profiling, any product edit.
- Scratch left under `/private/tmp/bench_scrutiny_r1/` (1.3 GB: fresh target 529 MB, baseline target, binaries,
  probe and kept stores incl. a 159 MB killed-run store); disk stayed above 24 GiB free.

## Files in this directory

- `report.md` (this), `independent_goldens.py`, `validator_timing.py` (re-executed this session)
- `probes/recompute_stats.py`, `probes/probe_100k.sh`, `probes/probe_malformed.py`, `probes/probe_durable_adversarial.py`
  (copies with the home path replaced by `~`; executed from `/private/tmp/bench_scrutiny_r1/probes/`)
- `logs/*.log` — the outputs quoted above
- `rerun/`, `rerun-small.log` (rerun A); `rerun-n1000/`, `rerun-n1000.log` (B); `rerun-extra/`, `rerun-extra.log` (C);
  `rerun-repeat/`, `rerun-repeat.log` (D) — each with `samples.jsonl` (every run) and `summary.json`

## Shared record snippets

### For `language/VALIDATION.md`

```
## 2026-10-27 — Independent validation of VAL-C-BENCH (bench_scrutiny_r1, Claude)

Report: `validation/bench_scrutiny_r1/report.md`. Verdict **FAIL** (honest, incomplete): harness, statistics,
identities, goldens, wording and baseline durability check out independently; but the three 100k compute cases have
no Primordial measurement (E_LIMIT at the 1 MiB host-input boundary, exact at 1 048 577 bytes), the Rust `text`
baseline's counters are unchecked `+=`, kernel CPU is derived not measured, and VAL-C-PARITY has no validation record.

| Check | Observed |
|---|---|
| Baselines rebuilt in a fresh target dir; 4 workloads recompiled (shared cache) + `ints` from a fresh target | all 8 SHA-256 equal run-1 |
| 30 goldens recomputed with a different implementation | all equal; input hashes equal |
| Every published statistic, interval, classification and geomean recomputed from raw samples | reproduced exactly; 20+3 samples per candidate per case, strict alternation, 0 timeouts, 0 hidden failures |
| Validator paired reruns (3+20 pairs) | at load ~3 all 12 cases within 7 % of run-1 (9/12 intervals overlap; text-n10000 38.7x, durable-n1000 10.2x [1+5 pairs]); at load 6–8 ints/lists-n10000 did not overlap (both candidates 2–3x slower) |
| Malformed inputs (23 shapes) | same status and exit code in both candidates |
| SIGKILL / tamper / capability probes | integrity ok; Primordial refuses the uncertain intent (`E_EFFECT_UNCERTAIN`); baseline resumes by replay; both `E_INTEGRITY` on a tampered artifact |
| `tests/test_benchmarks.py` | 19 passed |
```

### For `language/REMEMBRANCE.md`

```
### 2026-10-27 — Benchmark validated: honest, and short of the protocol

The benchmark lane's arithmetic is right down to the last bootstrap digit, its binaries rebuild to the same hashes
from an empty cache, and its baselines keep durability under a kill. What it cannot do is measure the protocol's
largest sizes: the host refuses any input over a mebibyte, so three cases fail before they start. The validator also
learned that a two-millisecond process is only a stable thing to time on a quiet machine: under heavy load the
small-case ratios moved by a quarter; at load three they came back. Two fixes are cheap (checked counters in the text
baseline; measure kernel time instead of deriving it). The boundary is the owner's call.
```

### For `BUGS_AND_ITERATIONS.md`

```
- bench_scrutiny_r1: VAL-C-BENCH FAIL (honest/incomplete). 100k compute cases unmeasurable for Primordial
  (E_LIMIT, 1 MiB host input, boundary exact); `benchmarks/baseline/src/bin/text.rs` counters are unchecked `+=`
  in release; kernel CPU derived not measured; harness `normalize()` treats `true`/`42.0` as equal to `1`/`42`;
  small-case ratios load-sensitive on the shared machine. No product file changed.
```
