# Receipt: benchmarks_r1 — equivalent-work Rust benchmark (VAL-C-BENCH)

Lane `benchmarks_r1`, branch `claude/primordial-language-continue`, 2026-10-27, Claude.
Resumed from an interrupted attempt whose partial files (design document, workloads,
goldens, baseline crate, one build log) were kept after being re-verified; the harness,
report writer, measured runs, tests and this receipt were added. Design, decisions and
implementation findings: `design/benchmarks.md`. Binding protocol:
`ops/evaluation-protocol.md` revision 1. Contract: `ops/contracts/VAL-C-BENCH.md`.

## Summary

The frozen protocol now has one canonical harness under `benchmarks/` and one measured
run (`reports/benchmarks_r1/run-1/`, published as `benchmarks/report.md` and
`benchmarks/report.json` with every sample). Of the 30 catalogued cases (16 timed, 14
protocol edge cases), 27 passed correctness for both candidates and the reference
interpreter where it was run; the three 100 000-element compute cases **failed** for the
Primordial candidate at the host input boundary (`E_LIMIT`, input file over 1 MiB in
both engines) and are reported as failed, not timed, not aggregated. Candidate identity
held: all four workload binaries hashed identically from the checkout and two clean
copies of `language/`.

Measured on a machine shared with other agents, the native Primordial binaries used
2.5x–39x the CPU of the Rust baselines on the valid compute cases (geometric mean
**8.65x, 95% interval [8.58, 8.71]**) and 1.2x–10.5x on the durable cases (geometric
mean 2.90x [2.87, 2.93]). **No parity claim is made.** The roadmap figure of 1.25x is
provisional and unratified; the report prints the measured ratios beside it and does
not judge acceptance. The protocol itself asks for honest measurement, not a presumed
win, and that is what this run is.

## Implemented

- `benchmarks/workloads/{ints,lists,text,durable}.prm` + `capabilities.json` (from the
  previous attempt; re-checked with `primordial check` and the reference interpreter
  against the goldens before use). No new syntax, no new intrinsic, no product edit.
- `benchmarks/baseline/` (previous attempt; rebuilt): one crate, four binaries,
  checked arithmetic, same tokenizer, same canonical ASCII-JSON + SHA-256 identity, same
  scoped admission, closure validation, intent-before-call and receipt-with-result
  transactions, `synchronous=FULL`, fresh SQLite. Pinned `serde_json 1.0.150`,
  `rusqlite 0.32.1`, `sha2 0.10.9` from the offline registry; `Cargo.lock` committed.
- `benchmarks/goldens.py` (previous attempt; verified): SplitMix64 inputs seeded 26026,
  independent goldens, protocol edge cases, catalog with per-case input SHA-256.
- `benchmarks/report.py` (new): nearest-rank p50/p95, mean, sample variance, paired
  bootstrap (1000 resamples, seed 26026) per case for CPU/wall/RSS, joint bootstrap
  geometric mean over valid compute cases (durable separately), classification
  (“provisional meaningful difference” only when the interval excludes 1 and the point
  differs by more than 5 %; otherwise “inconclusive”), derived kernel CPU, Markdown and
  JSON writers. The Markdown always states no parity claim and labels 1.25x
  provisional and unratified.
- `benchmarks/run.py` (new, stdlib only): writes inputs and goldens; describes the
  host; `cargo clean -p` + `cargo build --release --offline --locked -v` for the
  baselines (flags captured per binary); copies `language/` to two clean roots and
  compiles every workload from the checkout and both roots with `primordial compile`
  (shared `PRIMORDIAL_CARGO_TARGET_DIR`), comparing `binary_sha256`; verifies every
  case for both candidates (and the reference interpreter on the smallest timed size,
  startup and edge cases) against the goldens, durable stores by direct SQLite
  queries; times valid cases only: fresh process per run, 3 warm-up + 20 measured
  pairs, alternating order, `wait4` CPU and peak RSS, wall clock, 60 s SIGKILL
  watchdog, every run re-verified, RSS over 512 MiB flagged; appends every sample to
  `samples.jsonl` as it happens; `--publish` copies the report.
- `tests/test_benchmarks.py` (new, 19 tests, no Cargo): input determinism and hashes,
  golden overflow/negative/empty/Unicode cases, tokenizer, canonical escaping against
  `json.dumps`, chain ids against the reference runtime, output normalization across
  engine envelopes, store check, `measure` (exit status, RSS, timeout kill), report
  statistics, seeded bootstrap, failed-case exclusion, schema and wording.
- Evidence: `reports/benchmarks_r1/run-1/` (report, every sample, inputs, goldens,
  compile receipts for three roots, baseline build log with rustc lines, harness log,
  kept stdout/stderr of the three failed runs), `tiny-run/` (end-to-end self-test at
  tiny sizes, 2 pairs), `tiny-run-attempt1-killed.log` (first self-test, stopped by me
  after a `%`-format bug surfaced in the unit tests; retained), `probes.md` (hand
  probes that shaped the harness), `baseline-build-verbose.log` (previous attempt).

## Left Undone

- The three 100k compute cases have no Primordial measurement: both engines refuse a
  host input file above 1 MiB (1.35 MB for 100k integers at ±2^40, 7.0 MB for 100k text
  records) and the command line cannot carry them either. The protocol's 100k sizes
  are therefore unmeasurable for Primordial as the host boundary stands. I did not
  shrink the values or split the input to dodge it; moving the boundary is an owner
  decision (`ops/decisions/native-input-boundaries.md`).
- The machine was not quiet: other agents built and tested concurrently. CPU figures
  were stable (variance in the table) but wall intervals for `durable-n100` ([0.72,
  3.99]) and `durable-n1000` show contention; nothing was deleted or rerun.
- Separate fresh target directories for the two clean roots were not used (shared
  cache, stated in the report); the baseline crate was built from the checkout only
  (its binary hashes were identical before and after `cargo clean -p`, `d572b4e2…`
  etc., which is reproducibility of one root, not two).
- No profiling or optimization was attempted; the protocol says profile before
  optimizing and that is a separate, later lane. The 512 MiB budget is recorded, not
  enforced. No independent validation has run on this lane.
- The reference interpreter was not timed (by design) and was run only on the smallest
  timed size per family plus startup and edge cases.

## Files Changed

New (no existing file edited; no `language/primordial/*`, no existing test):

- `language/design/benchmarks.md` (previous attempt; appended “Findings while
  implementing”)
- `language/benchmarks/run.py`, `language/benchmarks/report.py`
- `language/benchmarks/report.md`, `language/benchmarks/report.json` (published run-1)
- `language/benchmarks/goldens.py`, `language/benchmarks/workloads/*`,
  `language/benchmarks/baseline/*` (previous attempt, verified, unchanged)
- `language/tests/test_benchmarks.py`
- `language/reports/benchmarks_r1.md` (this receipt), `language/reports/benchmarks_r1/`
  (`run-1/`, `tiny-run/`, `probes.md`, `tiny-run-attempt1-killed.log`,
  `baseline-build-verbose.log` with the home path replaced by `~`)

Scratch left in place under `/private/tmp/benchmarks_r1/` (baseline target 89 MB,
roots, compiled binaries, probe inputs). Disk stayed above 7.7 GiB free.

## Verification

All commands from `language/` with `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
Python 3.11.17 (`~/.local/bin/python3.11`), rustc/cargo 1.99.1 (Homebrew), macOS 27.0.1,
Apple M4, 10 cores, 16 GiB.

| Check | Command | Observed |
|---|---|---|
| Workloads check | `primordial check benchmarks/workloads/*.prm --json` | 4× `checked`; closure hashes `9eff99ec…`, `fe6f6309…`, `2f9407a0…`, `23b378b4…` |
| Reference vs goldens (hand) | `primordial run … --inputs` tiny cases incl. `[MAX,1]` and a 2-event durable chain | values and `E_OVERFLOW` equal to goldens; chain ids `bff05ed4…`, `ce8ff6d7…`; store 4/10/2 rows, outbox texts in order |
| Unit tests | `python3.11 -m unittest tests.test_benchmarks` | **19 passed**, 1.1 s (first run had 2 errors from the `%` bug, fixed; retained in `tiny-run-attempt1-killed.log` narrative) |
| Tiny end-to-end | `python3.11 benchmarks/run.py --out reports/benchmarks_r1/tiny-run --sizes tiny --pairs 2 --warmups 1 --roots 2` | exit 0; 26 cases all valid; identity agree; report written (flags “not captured” there because the baseline was already built; fixed with `cargo clean -p` before run-1) |
| Full protocol run | `python3.11 benchmarks/run.py --out reports/benchmarks_r1/run-1 --sizes protocol --pairs 20 --warmups 3 --roots 2 --publish benchmarks` | exit 0, 01:39–01:51 local; 30 cases, 27 valid, 3 failed (`ints-n100000`, `lists-n100000`, `text-n100000`: Primordial `E_LIMIT`); 680 process runs logged; every timed case has 20 measured + 3 warm-up samples per candidate; 0 runs over the RSS budget; no timeouts |
| Candidate identity | `run-1/compile-receipts.json` | each workload's `binary_sha256` identical from checkout, root-a, root-b (3/3 ×4); timed binaries `b919ff3e…` (ints), `1fb42ec6…` (lists), `4c8de0f2…` (text), `e6e572cc…` (durable); runtime sources `4f1eb0ed…`; toolchain `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)` |
| Baseline identity | `run-1/baseline-build.log`, `report.json` | `bench-ints d572b4e2…`, `bench-lists af5a6162…`, `bench-text da021d80…`, `bench-durable 14743c37…`; `Cargo.lock` `20e570c8…`; rustc lines with `--edition=2021 -C opt-level=3 -C embed-bitcode=no -C strip=debuginfo` captured per binary |
| Startup-only (p50 CPU s, primordial / rust) | run-1 | ints 0.0025 / 0.0013; lists 0.0028 / 0.0013; text 0.0031 / 0.0013; durable 0.0052 / 0.0038 |
| Compute ratios (CPU, 95 % paired bootstrap) | run-1 | ints-n1000 2.52 [2.46, 2.58]; ints-n10000 6.40 [6.28, 6.52]; lists-n1000 3.52 [3.46, 3.57]; lists-n10000 13.13 [12.93, 13.33]; text-n1000 14.31 [14.06, 14.56]; text-n10000 39.21 [38.40, 40.24]; geometric mean **8.65 [8.58, 8.71]** |
| Durable ratios | run-1 | n10 1.18 [1.16, 1.20]; n100 1.97 [1.95, 1.99]; n1000 10.50 [10.33, 10.64] (15.3 s vs 1.46 s CPU mean); geometric mean 2.90 [2.87, 2.93] |
| Peak RSS (p50, MiB) | run-1 | primordial 7.2–27.0; rust 2.0–9.2 |
| Reference agreement | run-1 | 22 supplemental reference runs, all equal to goldens |
| Home paths in saved text | `grep -r` for the home path over lane files | none after replacing in the retained build log |

Not done: the full test suite (integrator's job); independent validation; any
measurement on a quiet machine.

## Guidance Suggestions

- Decide the host input boundary: the 1 MiB limit on `--input-file` (both engines)
  makes the protocol's 100k sizes unmeasurable; raising it, adding chunked inputs or
  amending the protocol are all owner decisions. The report says which.
- Profile before anything else: `text` is 14–39x and `lists` 13x at 10k; the shipped
  range-recursive `list_concat` is O(n log n) copying and `text_split`/`text_join`
  chains allocate five intermediate lists per record. These are hypotheses from the
  shapes of the numbers, not profiles.
- The durable runtime's intent identity embeds the full run inputs; at 1 000 events
  that is 486 MB of a 495 MB store and most of the 10.5x. Whether an intent should
  carry the inputs or their hash is a semantics decision for the three engines.
- Scratch under `/private/tmp/benchmarks_r1/` can be deleted by the integrator after
  the run is accepted; nothing in the repository depends on it.

## Shared record snippets

### For `language/VALIDATION.md`

```
## 2026-10-27 — Equivalent-work Rust benchmark (VAL-C-BENCH), second machine (Claude)

Receipt: `reports/benchmarks_r1.md`; design: `design/benchmarks.md`; run evidence
`reports/benchmarks_r1/run-1/`, published `benchmarks/report.md` + `report.json`.

| Check | Observed result |
|---|---|
| Harness `benchmarks/run.py`, frozen protocol, 3+20 pairs, alternating, fresh process | exit 0; 30 cases, **27 valid, 3 failed**: `ints/lists/text-n100000` — Primordial `E_LIMIT` (host input file > 1 MiB, both engines); failed cases listed, not timed, not aggregated |
| Candidate identity | 4 workload binaries, identical SHA-256 from checkout + two clean roots; Rust baselines pinned, flags captured |
| Compute CPU ratio (primordial/rust) | 2.5x–39x per case; geometric mean **8.65x [8.58, 8.71]** over 6 valid cases |
| Durable CPU ratio | 1.18x / 1.97x / 10.5x at 10/100/1000 events; geometric mean 2.90x [2.87, 2.93]; Primordial store 495 MB at 1000 events (intent identity embeds full inputs) vs 3.9 MB |
| `tests/test_benchmarks.py` (Python 3.11, no Cargo) | **19 passed**, 1.1 s |

No parity claim; roadmap 1.25x remains provisional and unratified. Limits: other agents
ran concurrently; shared Cargo cache for the two roots; RSS budget recorded, not
enforced; no profiling or optimization; no independent validation yet.
```

### For `language/REMEMBRANCE.md`

```
### 2026-10-27 — Equivalent-work Rust benchmarks

VAL-C-BENCH under the frozen protocol. The harness, goldens and baselines are in
place and the first honest run is in the record: native Primordial costs about 8.6x
the Rust baselines' CPU on the compute families that fit through the host boundary,
and 1.2x to 10.5x on the durable chain, where the intent rows carry the whole run
input. The 100k cases could not be measured at all because both engines refuse an
input file above 1 MiB. None of this ratifies or refutes the 1.25x roadmap figure; it
tells the next hand where to profile first (text and lists at 10k, intents at 1000
events) and which boundary the owner must decide on before the protocol's largest
sizes mean anything.
```

### For `BUGS_AND_ITERATIONS.md`

```
- benchmarks_r1: host input files above 1 MiB are refused by both engines (E_LIMIT),
  so the protocol's 100k compute cases fail correctness for Primordial; durable intent
  identity embeds the complete run inputs (486 MB of a 495 MB store at 1000 events).
  Recorded, not fixed; protocol unchanged.
```
