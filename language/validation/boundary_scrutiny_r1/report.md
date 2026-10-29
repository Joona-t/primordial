# boundary_scrutiny_r1 — independent validation of VAL-C-BENCH and the owner's 16 MiB host input boundary

Lane `boundary_scrutiny_r1`, branch `claude/primordial-language-continue` (working tree, nothing committed), 2026-10-27
05:48–06:05 local, Claude (independent validator). Read as claims: `reports/boundary_r1.md` and `reports/boundary_r1/`
(logs, tiny run, full protocol run), `benchmarks/report.md` / `report.json` (published), `validation/benchmarks_revalidation_r1/report.md`,
`validation/bench_scrutiny_r1/report.md`. Binding texts: `ops/decisions/owner-decisions-2026-10-27.md` ("Raise to 16 MiB in
both engines"; "Keep 1.25x, report FAIL honestly"), `ops/evaluation-protocol.md` revision 1, `ops/contracts/VAL-C-BENCH.md`,
`ops/guides/validation.md`, `language/AGENTS.md`, `ops/decisions/native-input-boundaries.md`, `design/host-input-boundary.md`.
Product, tests, benchmarks and receipts were read-only. Written: this directory only (`report.md`, `probes/`, `logs/`, `rerun/`,
`identity.json`) and scratch under `/private/tmp/boundary_scrutiny_r1/` (289 MB, left in place). Disk stayed above 14 GiB free.
Home path replaced by `~` in every saved file. No git write, no live provider, no `PRIMORDIAL_LIVE_TRIAL`, full suite not run.

Toolchain observed: Python 3.11.17 (`~/.local/bin/python3.11`) and 3.15.1 (`.venv/bin/python`), rustc/cargo 1.99.1
(Homebrew), macOS 27, Apple M4, 10 cores; `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`
for native compiles; Rust baselines rebuilt into `/private/tmp/boundary_scrutiny_r1/baseline-target`. Other agents ran
throughout: 1-minute load 3.2 at start, 4–7.5 during my probes and re-measurement, 7.2 at the end (`uptime` in the logs).
Every command and output quoted below was run in this session; nothing is taken from a receipt.

## Verdicts

| Target | Verdict | Reason |
|---|---|---|
| **Owner decision: 16 MiB host input file in both engines** (incl. the symlink-loop fix) | **FAIL** | Native engine: complete. A 16 777 216-byte `--input-file` is accepted (value 16777208), 16 777 217 bytes is `E_LIMIT "Host input file exceeds 16 MiB"`, exit 1, no store file; `/dev/zero` is refused after a bounded read. **Reference CLI (Python 3.11 and 3.15): not done.** `__main__.py` still reads `--input-file` through `read_source`: files of 16 MiB − 1, 16 MiB and 16 MiB + 1 bytes all answer `E_LIMIT "Source exceeds 1 MiB"`, exit 1. The owner's "in both engines" is implemented in one engine; the lane's own `tests/test_input_boundary.py` fails 1 of 5 on both interpreters for exactly this reason (receipt says so). The pending patch `reports/boundary_r1/main-input-file.patch` applies cleanly (dry run 06:00) and, on a scratch copy, makes the reference agree with native on exact/over; it leaves one disagreement (invalid UTF-8: reference `E_ENCODING`, native `E_INPUT`). Symlink loop: PASS — `read_text` on a self-referential link returns `Err "E_FILE_READ"` through the real CLI on 3.11, 3.15 and native, no traceback. No other limit moved (table below). |
| **VAL-C-BENCH** | **FAIL** (honest; measurement gate fails as the owner directed; published identities already stale) | The published `benchmarks/report.md`/`report.json` are byte-identical to the evidence run `reports/boundary_r1/protocol-run/` and that run satisfies every clause of the frozen protocol I could check (30/30 cases valid incl. the three 100k cases, seed 26026, goldens equal my independent implementation, checked arithmetic read in the Rust source, three roots with identical hashes and three distinct Cargo targets, strict alternation, 3 + 20 pairs, startup separately, RSS, p50/p95, every statistic and every bootstrap interval reproduced to 1e-9, geomeans over valid cases only, no hidden failures, provisional 1.25x wording, gate prints **FAIL**). My own re-measurement of one size per family (ints/lists/text-n100000, durable-n100) with a separate harness overlaps the published intervals on all four CPU and all four kernel ratios. What fails: (1) the measurement gate itself — compute geomean 12.79x [12.68, 12.90] against the owner's unratified 1.25x, which the owner asked to be reported as FAIL; (2) the published identities no longer describe the working tree: after the run (05:29) the SPDX-header lane touched all five baseline sources and 20 native runtime sources (05:39:44), and the store-semantics lane changed native `durable.rs`; rebuilding today gives four different baseline hashes and four different workload binaries (`identity.json`). A rerun + republish is needed before the report can describe what gets committed. Not a boundary_r1 error. |

## Earlier defects: closed or open

Earlier findings from `bench_scrutiny_r1` / `benchmarks_revalidation_r1`, as the receipt claims to have closed them:

| # | Earlier finding | Receipt claim | What I ran | Status |
|---|---|---|---|---|
| 1 | Three 100k cases unmeasurable (1 MiB host input bound) | Owner raised to 16 MiB; cases measured | Native binary at 16 MiB / +1 (own files); `recompute_stats.py`: `ints/lists/text-n100000` valid, 20 pairs each, goldens equal mine; inputs 1 349 054 / 1 349 080 / 6 993 673 bytes, all under 16 MiB | **CLOSED for the native engine and the protocol run**; **OPEN for the reference CLI** (still 1 MiB) |
| 2 | Published report stale (run-1, schema 1) | Regenerated from the full run with `--publish` | `shasum`: `benchmarks/report.md` = `protocol-run/report.md` = `a198ef41…`; `report.json` = `10a87506…`; schema `primordial-benchmark-report-2`; measured kernel present | **CLOSED** at 05:29; **re-opened by concurrent edits**: baseline and runtime sources changed at 05:39:44 (see identity section) |
| 3 | VAL-C-PARITY had no validation record | Receipt: "still has no validation record" | `validation/native_revalidation_r1/report.md` line 13: VAL-C-PARITY **PASS**, 838 checks | **CLOSED** (the receipt's statement is outdated, not the record) |
| 4 | Load sensitivity of small-case ratios | Load recorded, disclosed | `report.json.host.load_average_start/end` 4.19 → 6.53; 24 samples in `logs/load-during-protocol-run.log` (2.88–10.83). `report.md` prints the "not quiet" sentence but not the numbers | **OPEN, environmental**; disclosed |
| 5 | Baseline accepts duplicate `--timing` | `E_ARGUMENT "Duplicate option"` in `common::options()` | Source read: both flag and valued branches check `insert(...).is_some()`; `tests.test_benchmarks` 29 passed on 3.11 and 3.15 | **CLOSED** (by source + lane tests; not re-probed on the binary) |
| 6 | `parse_timing` accepts NaN/negative/Inf | `number()` rejects non-finite and negative | Source read (`run.py` 255–261); lane tests pass | **CLOSED** |
| 7 | Baseline admission per-operation (`E_CAPABILITY`, store created before refusal) | `admit_declared()` before `Connection::open`, `E_PERMISSION`, `E_CAPABILITY` gone | `grep E_CAPABILITY src/` → none; `admit_declared` precedes `Connection::open` in `durable.rs main()` | **CLOSED** (by source) |
| 8 | Two-root identity shared the Cargo cache | `--fresh-root-targets` | `report.json.candidates.primordial.cargo_target_dir_by_root`: three distinct directories; `harness.log` shows root-a/root-b compiles into their own targets (21–25 s first compile); all 12 binary hashes equal, re-hashed by me from `/private/tmp/boundary_r1/scratch/bin/*` | **CLOSED** |

## Part A — the 16 MiB boundary, both engines (`probes/boundary_probe.py`, `logs/boundary_probe.jsonl`)

Files built by me in `/private/tmp/boundary_scrutiny_r1/probe/`: `{"x":"aaa…"}` of exactly 16 777 215 / 16 777 216 / 16 777 217 bytes
(`under16`, `exact16`, `over16`), `over16-ws` (16 MiB of JSON + one trailing newline = 16 777 217 bytes), `/dev/zero`
(unbounded stream), a 67-byte `main.prm` (`task main(x:Text)->I64 effects[]{return text_len(x);}`) compiled natively
(binary `681a062e…`), and a lockfile per interpreter for the durable path (new identities need `--lock`).

| Engine | File | Result | Exit | Store file |
|---|---|---|---|---|
| native | under16 (16 777 215) | `complete`, value 16777207 | 0 | — |
| native | **exact16 (16 777 216)** | **`complete`, value 16777208** | 0 | created (durable probe) |
| native | **over16 (16 777 217)** | **`E_LIMIT "Host input file exceeds 16 MiB"`** | 1 | **not created** (durable probe with `--store`) |
| native | over16-ws (valid JSON + `\n`) | `E_LIMIT "Host input file exceeds 16 MiB"` (byte bound, not JSON bound) | 1 | — |
| native | `/dev/zero` | `E_LIMIT "Host input file exceeds 16 MiB"` (read stops at 16 MiB + 1) | 1 | — |
| reference 3.11.17 and 3.15.1 | under16 / exact16 / over16 / over16-ws / `/dev/zero` | **`E_LIMIT "Source exceeds 1 MiB"`** in all five cases | 1 | not created (durable probe) |
| reference-patched (scratch copy + `main-input-file.patch`), 3.11 | exact16 / over16 | `complete` 16777208 / `E_LIMIT "Host input file exceeds 16 MiB"` — equal to native incl. exit | 0 / 1 | — |

Verdict: native **PASS**; reference **FAIL** (the decision's "both engines" is not in the working tree). `grep -n read_source
language/primordial/__main__.py` → line 124 `text=read_source(args.input_file)`; `patch -p1 --dry-run <
language/reports/boundary_r1/main-input-file.patch` → clean (checked at 05:50 and again at 06:00; the file's mtime is
05:39:44, the SPDX lane's edit). I did not apply it: `__main__.py` is product code.

Edge shapes (`probes/edge_probe.py`, `logs/edge_probe.jsonl`), native vs current reference vs patched reference:

| File | native | reference (current) | reference (patched) | native = patched |
|---|---|---|---|---|
| invalid UTF-8 `{"x":"\xff"}` | `E_INPUT "Inputs must be valid JSON"` | `E_ENCODING "Source must be valid UTF-8"` | `E_ENCODING "Input file must be valid UTF-8"` | **no** (code differs) |
| a directory | `E_HOST_IO "Is a directory (os error 21)"` | `E_HOST_IO "[Errno 21] Is a directory: …"` | same as current | code yes, message no (OS strings) |
| missing file | `E_HOST_IO "No such file or directory (os error 2)"` | `E_HOST_IO "[Errno 2] …"` | same | code yes, message no |
| small valid file | `complete` 5 | `complete` 5 | `complete` 5 | yes |

Lane tests, run by me: `tests.test_input_boundary` → **4 passed, 1 failed** on 3.11 (1.16 s) and on 3.15 (1.32 s); the
failure is `test_reference_cli_agrees_with_the_native_binary_byte_for_byte` with the receipt's predicted message
(`logs/unittest-test_input_boundary-py311.log`, `-py315.log`). `tests.test_benchmarks` → **29 passed** on 3.11 and 3.15.

## Part B — no other limit moved (`probes/boundary_probe.py`, `probes/reference_caps_probe.py`, `probes/limits_probe.py`)

| Limit | Engine(s) | Probe (files built by me) | Observed | Verdict |
|---|---|---|---|---|
| Source file 1 MiB | reference `check` 3.11/3.15; `compile` (Python front end) | valid module padded to exactly 1 048 576 bytes / 1 048 577 | `checked` / compiled (binary `2062bf40…`) at exact; `E_LIMIT "Source exceeds 1 MiB"` at +1 | **PASS** |
| Host configuration file 1 MiB | native `--capabilities` | `{"grants":{}}` padded to 1 048 576 / 1 048 577 | accepted (durable run complete) / `E_LIMIT "Host file exceeds 1 MiB"`, exit 1, no store | **PASS** |
| Host configuration file 1 MiB | reference `--capabilities` 3.11/3.15 (small input file so the input reader cannot mask it) | same two files | accepted / `E_LIMIT "Host configuration exceeds1MiB"`, no store | **PASS** (bound unchanged; message differs from native, pre-existing) |
| Artifact text 1 MiB (`remember`) | native, reference 3.11, reference 3.15 | `artifact.prm` doubles `"a"` n times in-program (no input file above 1 MiB needed): 2^20 = 1 048 576 bytes exact, and +`"b"` | exact → `Artifact<Text>` id `sha256:b6b2acbb…` equal to my own SHA-256 of the canonical envelope on all three; +1 → `E_LIMIT "Text exceeds 1 MiB"`, exit 1, all three | **PASS**, engines agree |
| `read_text` 1 MiB | native, reference 3.11, 3.15 | `reader.prm`, resources `exact.txt` 1 048 576 B, `over.txt` 1 048 577 B | `Ok` 1 MiB text / `Err "E_LIMIT"` on all three | **PASS** (the `Capabilities.read_file` default moved to 16 MiB + 1 but its only caller still judges at 1 MiB; native passes 1048576 explicitly) |
| Provider input 1 MiB | both | not reachable without a subprocess provider (stub is in-process; live excluded by the owner) | source: `providers.py:54` and `process.rs:374` both `1024*1024`/`1048576`, `E_LIMIT "Provider input exceeds 1 MiB"` | **PASS by source only** |
| IR 2 MiB / general IR 64 MiB; text literal 1 MiB; text value 16 MiB | both | source read only | `bytecode.py` `MAX_IR_BYTES = 2*1024*1024`, `general_ir.py` 64 MiB, `ir.rs` 64 MiB; `artifacts.rs:22`, `runtime.py:18`; `evaluator.py:53`, `execution.rs:80/107` 16 MiB | unchanged (not probed) |
| Diagnostic registry | — | `design/editor/diagnostic-codes.json` loads; 154 codes; `E_LIMIT`, `E_FILE_READ`, `E_ENCODING` present; no `E_CAPABILITY` | valid JSON, no new code needed | **PASS** |

Symlink loop (`probes/limits_probe.py`, `logs/limits_probe.jsonl`): `res/loop -> loop`, capabilities `{"files":{"loop":"loop"},"root":"res"}`,
`read_text("loop")` through the real CLI: reference 3.11.17 → `{"tag":"Err","values":["E_FILE_READ"]}`, exit 0, empty
stderr (no `RuntimeError` traceback); reference 3.15.1 and native identical. **PASS.** The plain-file case returns
`Ok "hello\n"` on all three, so the resolver change did not break ordinary resources.

## Part C — the published report against the frozen protocol (`probes/recompute_stats.py`, `logs/recompute_stats.log`: 183 checks ok, 0 problems)

Command: `python3.11 -I probes/recompute_stats.py language/reports/boundary_r1/protocol-run language/benchmarks`.

| Clause (rev 1) | How I checked | Verdict |
|---|---|---|
| Four families; 1k/10k/100k and 10/100/1000 | `report.json.cases`: 30 cases, sizes `{ints,lists,text: {1000,10000,100000}, durable: {10,100,1000}}`, 4 startup, 14 edge | **PASS** (100k measured for the first time) |
| Seed 26026, deterministic inputs | `report.json.seed` 26026; all 30 `inputs/*.json` SHA-256 equal `input_sha256`; every input under 16 MiB (max 6 993 673 B) | PASS |
| Goldens independent, before timing | My own implementation (range-checked fold, truncated-remainder filter, regex tokenizer, canonical-JSON SHA-256 envelopes, store facts) equals all **30/30** goldens; `harness.log`: 30 `verified` lines (05:19:22–05:19:45) precede the first `timed` line (05:19:46) | PASS |
| Edge cases outside timing | 14 non-timed cases, all three candidates `ok`; 12 exit-1 runs = the four error-golden cases × 3 candidates | PASS |
| Exact output; missing/wrong fails; nothing discarded | 818 samples, `ok` true on 818, 0 timeouts, 0 over RSS budget, 0 `kept_store`; `runs/` empty because every run matched (stdout unlinked on success, by design) | PASS |
| Rust baselines: identical algorithms, **checked arithmetic** | Read `ints.rs` (`checked_add`), `lists.rs` (`checked_mul/checked_sub/checked_add`, `count`), `text.rs` (`checked_add` ×4, `count` ×2), `common.rs` (`checked_add`, `count` via `i64::try_from`); `grep '+=\|wrapping_\|unchecked\|saturating_\|overflowing_\| as i64'` over `src/` hits only a doc comment; `Cargo.toml` no `overflow-checks`; recorded flags `--edition=2021 -C opt-level=3 -C embed-bitcode=no -C strip=debuginfo`, none with `overflow-checks` | PASS |
| Pinned rustc/edition/flags/dependencies | rustc 1.99.1 (58cf8f9c3), edition 2021, 36 locked versions, `Cargo.lock` `f5e779b7…` equals the file on disk | PASS |
| Two clean build roots verify identity | checkout + root-a + root-b, **three distinct Cargo target dirs** (`cargo_target_dir_by_root`), 12/12 hashes equal; re-hashed the retained binaries myself: `ints f0e993c5…`, `lists f66eb76b…`, `text 6a3baec9…`, `durable d9e6911c…` in all three roots | PASS (at run time; see staleness below) |
| Baseline identity | Retained lane binaries hash to the report's `d2b6f225… / 40af8d85… / 2c7798ad… / b394ae07…`; my rebuild from today's sources differs (staleness below) | PASS at run time |
| Fresh process; alternate order; 3 warm-ups + 20 pairs | Every timed case: 20 measured pairs 3..22, 3 warm-ups 0..2, strictly alternating order (checked per sample); `samples.jsonl` 818 = 82 verify + 96 warm-up + 640 measured; measured CPU series identical between `samples.jsonl` and `report.json` | PASS |
| Startup-only cost separately | 4 startup cases, own table, 20 pairs | PASS |
| Full-process and measured-kernel CPU/wall, RSS, p50/p95, all samples, mean/variance | Every summary (cpu, wall, rss, cpu_user, cpu_sys, kernel_cpu, kernel_wall, startup_cpu_inproc, derived kernel) recomputed to 1e-9; `startup+kernel ≤ wait4 CPU + 1 ms` and `kernel_wall ≤ wall` on every measured run; `k = n = 20` everywhere | PASS |
| 95 % paired bootstrap, 1000 resamples, seed 26026 | All 80 per-case intervals (5 metrics × 16 cases) and all four geometric means reproduced exactly; an independent bootstrap (seed 99, 4000 resamples, `random.choices`) is within ±3 % of the point on every CPU interval | PASS |
| Geomean over valid compute cases only; durable separate; failed never aggregated | `aggregates.cases` = the 9 compute ids; durable 3 ids; `failures` empty | PASS |
| >5 % with interval excluding 1 → provisional meaningful difference | reproduced | PASS |
| Roadmap 1.25x provisional; no unsupported speed claim; FAIL stated honestly | `report.md`: "**VAL-C-BENCH: FAIL**", "provisional and unratified", "No parity claim is made"; `gate.status` FAIL, `parity_claimed` false; the gate lists all nine compute cases above 2x and names 12.790 against 1.25x | PASS |
| Cache policy; fresh writable DB per durable run; 60 s timeout; 512 MiB budget with enforcement limits | configuration and limitations present; 0 timeouts, 0 over budget | PASS |
| Model/network wait never counted | stub adapter, no provider process | PASS (n/a) |
| Published report equals the evidence run | `a198ef41…` / `10a87506…` in both places; no home path in either | PASS |
| Load disclosure | `report.json.host.load_average_start/end` 4.19 → 6.53; `report.md` says "not quiet" without numbers | PASS (numbers in JSON only) |

### Identities today versus the published run (`identity.json`, `logs/baseline-build-fresh-target.log`)

`cd language/benchmarks/baseline && CARGO_TARGET_DIR=/private/tmp/boundary_scrutiny_r1/baseline-target cargo build --release --offline --locked -v`
→ Finished in 3.55 s, 48 `Running` lines, no `overflow-checks`; and `python3.11 -m primordial compile benchmarks/workloads/<f>.prm`
from the checkout with the shared cache:

| Binary | published (run of 05:18–05:29) | rebuilt now | Cause |
|---|---|---|---|
| bench-ints / lists / text / durable | `d2b6f225… / 40af8d85… / 2c7798ad… / b394ae07…` | `62b804cf… / e4f7a788… / c9794a40… / 31653022…` | all five baseline sources changed at 05:39:44: SHA-256 of each file **without its first line** equals the report's `source_sha256` exactly → the SPDX header line was added after the run (line numbers shift; `unwrap()` locations embed them) |
| ints / lists / text / durable (Primordial native) | `f0e993c5… / f66eb76b… / 6a3baec9… / d9e6911c…` | `5519f59f… / a70789fd… / 13781b2c… / 983d1195…` | `runtime_sources_sha256` `d01ccf28…` → `5ec39998…`: `git diff` shows `// SPDX-License-Identifier` on 20 native_src files and a store-semantics check (`check_declared_meta`, `E_STORE_SEMANTICS`) in `durable.rs`, both after the run; closure hashes of the four workloads unchanged (`.prm` sources `SAME`) |

So the published report is a faithful record of a complete protocol run, and the retained lane binaries under
`/private/tmp/boundary_r1/scratch/` still hash to it, but nothing in today's working tree builds to those hashes. A
rerun (`run.py --fresh-root-targets --publish benchmarks`) is needed before the report can describe the tree that gets
committed. This is a consequence of concurrent lanes, not an error in `boundary_r1`.

## Part D — independent re-measurement, one size per family (`probes/rerun_timing.py`, `logs/rerun_timing.log`, `rerun/`)

Separate harness (fresh process, `os.wait4`, alternating order, 3 + 20 pairs, strict typed comparison against my own goldens
on every run, fresh store per durable run with facts checked, `--timing` parsed), against the lane's retained binaries after
hash-checking all eight against the published report (all equal). Load 6.6 at start, 3.9 at the end; other agents running.

| Case | my CPU p50 primordial / rust (s) | published | my CPU ratio [95 %] | published | overlap | my kernel ratio [95 %] | published | overlap | bad runs |
|---|---|---|---|---|---|---|---|---|---|
| ints-n100000 | 0.0711 / 0.00383 | 0.0719 / 0.00388 | 18.63 [18.38, 18.87] | 18.49 [18.26, 18.71] | yes | 209.0 [206.8, 211.2] | 206.8 [203.1, 210.0] | yes | 0 |
| lists-n100000 | 0.1806 / 0.00411 | 0.1814 / 0.00428 | 43.27 [41.96, 44.44] | 42.62 [41.94, 43.30] | yes | 309.5 [288.0, 326.5] | 320.0 [315.2, 324.4] | yes | 0 |
| text-n100000 | 2.267 / 0.0456 | 2.300 / 0.0465 | 49.69 [49.48, 49.92] | 49.28 [49.00, 49.54] | yes | 103.3 [102.7, 103.9] | 102.7 [102.1, 103.2] | yes | 0 |
| durable-n100 | 0.2656 / 0.1317 | 0.2704 / 0.1339 | 2.010 [1.981, 2.034] | 2.018 [2.004, 2.032] | yes | 2.020 [1.990, 2.045] | 2.030 [2.015, 2.043] | yes | 0 |

RSS p50 agrees to 0.1 MiB on all eight candidate/case pairs (e.g. 24.2 / 8.3 MiB for ints-n100000). All 184 runs
golden-equal, exit 0; durable store facts equal on all 46 durable runs. The 100k figures the receipt reports for the
first time reproduce in an independent harness.

## Findings (ranked)

1. **The owner's 16 MiB decision is implemented in one engine.** The reference CLI still refuses `--input-file` above
   1 MiB with `E_LIMIT "Source exceeds 1 MiB"` (3.11 and 3.15, pure and durable paths); `tests/test_input_boundary.py`
   fails 1/5 on both interpreters. The ready patch applies cleanly today. Until it lands the decision's wording and
   `ops/decisions/native-input-boundaries.md` § 16 MiB describe a state the tree is not in. Product change (one line +
   import in `__main__.py`); high for the decision, no effect on the protocol run (the reference never runs on 100k).
2. **Published benchmark identities are stale relative to the working tree** (baseline and runtime sources edited at
   05:39:44 by other lanes; eight binaries now hash differently; `runtime_sources_sha256` changed). Rerun + republish
   required before commit; medium; not a boundary_r1 error.
3. **Latent engine disagreement on an invalid-UTF-8 input file under the pending patch**: reference `E_ENCODING "Input
   file must be valid UTF-8"` vs native `E_INPUT "Inputs must be valid JSON"`. The receipt's "byte for byte" claim holds
   for exact/over only. Low; decide one code when the switch lands (today's reference already says `E_ENCODING` with the
   source wording, so this is pre-existing in kind).
4. **Configuration-file bound messages differ between engines** (pre-existing, outside the decision): native `E_LIMIT
   "Host file exceeds 1 MiB"`, reference `E_LIMIT "Host configuration exceeds1MiB"`. Same code, same bound. Low.
5. **Receipt statement outdated**: "VAL-C-PARITY still has no validation record" — `validation/native_revalidation_r1`
   records VAL-C-PARITY PASS. Record correction only.
6. **Machine not quiet** during the published run (load 2.9–10.8) and during mine (3.9–7.5); environmental, disclosed;
   `report.md` carries the sentence but not the numbers (they are in `report.json`). Low.

## Limits

- I did not apply the `__main__.py` patch to the tree (product file); the patched behaviour was observed on a scratch copy only.
- The provider 1 MiB bound was verified by source, not exercised (the only subprocess provider is the live one, excluded).
- IR/literal/value limits were read in source, not probed.
- Baseline findings 5–7 (duplicate option, `parse_timing`, up-front admission) were verified by source reading and the
  lane's 29 tests, not by re-probing the binaries.
- My re-measurement used the lane's retained binaries (hash-verified) rather than binaries built from today's tree, so
  that the comparison with the published distributions is like-for-like; today's tree builds different bytes (finding 2).
- One size per family only; `durable-n1000` (15 s per run) was not re-measured.
- `VAL-E-LIVE`, `VAL-X-EVAL` excluded by the owner; full test suite not run (integrator).
- Scratch left in place: `/private/tmp/boundary_scrutiny_r1/` (baseline target, binaries, 16 MiB probe files, patched copy, rerun stores deleted).

## Files in this directory

- `report.md` (this)
- `probes/boundary_probe.py`, `probes/reference_caps_probe.py`, `probes/edge_probe.py`, `probes/limits_probe.py`,
  `probes/recompute_stats.py`, `probes/rerun_timing.py` — executed as quoted
- `logs/boundary_probe.jsonl`, `logs/reference_caps_probe.jsonl`, `logs/edge_probe.jsonl`, `logs/limits_probe.jsonl`,
  `logs/recompute_stats.log`, `logs/rerun_timing.log`, `logs/baseline-build-fresh-target.log`,
  `logs/unittest-test_input_boundary-py311.log`, `-py315.log`, `logs/unittest-test_benchmarks-py311.log`, `-py315.log`
- `rerun/summary.json`, `rerun/samples.jsonl` (184 runs)
- `identity.json` — published vs rebuilt hashes and the first-line experiment

## Shared record snippets

### For `language/VALIDATION.md`

```
## 2026-10-27 — Independent validation of the 16 MiB host input boundary and VAL-C-BENCH (boundary_scrutiny_r1, Claude)

Report: `validation/boundary_scrutiny_r1/report.md`. Verdicts: owner's 16 MiB boundary **FAIL** (native complete;
reference CLI still `E_LIMIT "Source exceeds 1 MiB"` at 16 MiB on 3.11 and 3.15 — `__main__.py` switch pending, patch
applies cleanly); VAL-C-BENCH **FAIL** (gate 12.79x vs unratified 1.25x as the owner directed; the published run is
complete and every protocol clause and statistic reproduced; identities stale against the tree after the SPDX and
store-semantics edits of 05:39).

| Check | Observed |
|---|---|
| Native `--input-file` 16 777 216 / 16 777 217 / `/dev/zero` | complete 16777208 / `E_LIMIT "Host input file exceeds 16 MiB"` exit 1 no store / same |
| Reference 3.11 and 3.15, same files | `E_LIMIT "Source exceeds 1 MiB"` for 16 MiB−1, 16 MiB, 16 MiB+1 |
| Patched scratch copy of the reference | agrees with native on exact/over; invalid UTF-8 `E_ENCODING` vs native `E_INPUT` |
| Unchanged limits | source 1 MiB (both), config 1 MiB (both, messages differ), `remember` text 1 MiB (3 engines agree), `read_text` 1 MiB (3 agree), provider 1 MiB (source) |
| Symlink loop via real CLI | `Err "E_FILE_READ"` on 3.11, 3.15, native; no traceback |
| Published report | = evidence run; 30/30 valid; 183/183 recomputation checks; all 80 intervals and 4 geomeans reproduced |
| Independent re-measurement (n100000 ×3, durable-n100) | all CPU and kernel ratio intervals overlap the published ones; 184/184 runs golden-equal |
| Identities today | baselines and workloads rebuild to different hashes (SPDX headers + durable.rs after the run) — rerun before commit |
| Lane tests | `test_input_boundary` 4/1 FAIL (reference half) on 3.11 and 3.15; `test_benchmarks` 29/29 both |
```

### For `language/REMEMBRANCE.md`

```
### 2026-10-27 — Half a boundary, and a report outrun by its neighbours

The validator found the native half of the owner's 16 MiB decision exact to the byte and the reference half still
waiting on a one-line patch that applies cleanly; the lane's own test says the same, honestly. Every number in the
published benchmark reproduced, and an independent harness landed inside every interval the report drew for the
100k cases. But between the run and the validation, two other lanes added header lines and a store check, so the
bytes the report pins no longer exist in the tree. Nothing was wrong; the report was simply true at 05:29 and
describes a tree from before 05:39. The gate still says FAIL, as asked.
```

### For `BUGS_AND_ITERATIONS.md`

```
- boundary_scrutiny_r1: 16 MiB boundary FAIL (reference `__main__.py` switch pending; native exact); VAL-C-BENCH FAIL
  (honest gate; run complete and reproduced; identities stale after SPDX/durable.rs edits at 05:39 — rerun+republish
  before commit). Low: invalid-UTF-8 input file code differs (reference E_ENCODING vs native E_INPUT) under the pending
  patch; config-file bound message differs between engines; receipt's "no VAL-C-PARITY record" outdated.
```
