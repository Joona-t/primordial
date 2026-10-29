# Independent revalidation 2: lane `bench_scrutiny_r2_iter1` (VAL-C-BENCH, VAL-C-PARITY, VAL-F-REPRO)

Validator: Claude (Fable 5.1), round 3 of the night session, 2026-10-29 (started 13:10 local). Revalidation of
`reports/native_perf_r1_iter1_repair_2.md` (repair 2 of the native_perf lane: O2 lock code name, O3 host-option
grammar) against my earlier reports `validation/bench_scrutiny_r2_iter1/report.md` and
`validation/bench_scrutiny_r2_iter1_revalidation_r1/report.md`. Read-only on the product; this directory
(`language/validation/bench_scrutiny_r2_iter1_revalidation_r2/`) and `/private/tmp/bench_scrutiny_r2_iter1_revalidation_r2/`
are the only places written. Earlier reports are not modified. Written early and extended as the work proceeds; the work
log at the end is chronological.

Subject (claims, not evidence): the repair-2 receipt and `reports/native_perf_r1_iter1_repair_2/` (repro before/after,
test logs; **no protocol run**), the published `benchmarks/report.md` / `report.json` (mtime 12:23, unchanged since
repair 1), `design/native-performance.md` ("Repair 2"), `design/lockfile.md`, and the lane diff
`git diff 510e7db -- language/primordial/native_src language/primordial/native_backend.py language/tests` plus the
repair's reference-side files (`__main__.py`, `runtime_cli.py`, `lockfile.py`, new `host_options.py`).

Tree state at start: HEAD 510e7db + the lane's uncommitted iteration-1, repair-1 and repair-2 work (16 modified files;
untracked `host_options.py`, receipts, design record, `tests/test_native_perf.py`, validation directories). Not a clean
tree, as expected for validating uncommitted work. The receipt's "Summary", "Verification" and "Shared record snippets"
sections read "(in progress)" at 13:02 (receipt mtime) and still do at the start of this validation.

Toolchain: `~/.local/bin/python3.11` (3.11.17), `.venv/bin/python` (3.15.x), cargo/rustc 1.99.1 Homebrew, shared
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` for product builds; my own fresh Cargo
targets under `/private/tmp/bench_scrutiny_r2_iter1_revalidation_r2/`. Disk free at start: 7.6 GiB.

## Verdict in one line

**O2 and O3 are closed** on the current tree through the shipped `compile` path (every entry-path lock shape identical on
both engines, 10/10; every pinned host-option shape identical, `sweeps` 1 188/1 188, `host_grammar_probe` 117/134 with the
17 left itemised below), nothing in the earlier repairs regressed (P1/P2/O1 re-confirmed: 161/161, 72/72, 34/34, 3/3),
two clean roots reproduce the current tree (4 binaries + wheel + sdist identical), **but the published
`benchmarks/report.json`/`report.md` are stale again**: every binary hash, every generated-source hash and
`runtime_sources_sha256` differ from what the current tree builds (12/39 identity checks unequal), the repair-2 receipt's
"Verification"/"Summary"/"Shared record snippets" are unwritten, its evidence has no protocol run, and
`design/native-performance.md` states "the protocol was rerun with `--publish` last", which did not happen. So
**VAL-C-PARITY PASS, VAL-F-REPRO PASS, VAL-C-BENCH FAIL**: FAIL both honestly against the unratified 1.25x (owner
decision, not a defect: the published geomean is still **4.121x [4.080, 4.157]**, unmoved because nothing was re-run) and
on the protocol's identity clause (product defect, high). Two small new lows in the repair's own grammar and two
pre-existing lows are recorded below with product_defect true.

## Per-target verdicts

| Target | Verdict | Basis (all independently exercised this session) |
|---|---|---|
| **VAL-C-BENCH** | **FAIL**: (1) honest gate FAIL by owner decision, 4.121x > 1.25x, unchanged; (2) **protocol violation: published identities stale** (product defect, high) | `report.json` (mtime 12:23:18) is byte-identical to `reports/native_perf_r1_iter1_repair_1/protocol-run/report.json` (`cmp` in `logs/recompute-stats.log`): nothing was republished after repair 2. `probes/recompute_stats.py` over that evidence: **183 ok, 0 problems** (statistics, alternation, goldens, bootstrap, geomeans all reproduce; the *arithmetic* of the published run is sound). `probes/identity_check.py` on the CURRENT tree (`results/identity_check.json`): **27/39 equal, 12 unequal**: for each of ints/lists/text/durable the `binary_sha256` (published `b584bcd3…`/`9f872693…`/`778cde61…`/`e5a6cbe7…` vs built `d0124473…`/`5b01d2fb…`/`0db928bb…`/`d10b0db4…`), the `generated_source_sha256` and `runtime_sources_sha256` (`89829b73…` vs `0d9e59bc…`) differ; IR hashes, closure hashes, toolchain, the four Rust baseline binaries (rebuilt in my fresh target, `logs/baseline-build.log`), baseline sources/lock/toml are equal. Cause, read in the diff: the emitter now writes `main_entry(IR, Some("<entry>.prm"), dispatch)` into every generated program (my `--emit-rust` sources carry `Some("ints.prm")` … `Some("durable.prm")`) and `lock.rs`/`cli.rs` are runtime sources, so every candidate identity moved at 12:56 (file mtimes) while the publish is from 12:23. The receipt's "Files Changed" says the benchmark report was changed "through `run.py --publish` only (see Verification)" and Verification reads "(in progress)"; `reports/native_perf_r1_iter1_repair_2/` has `repro/` and `tests/` but no `protocol-run/`; `design/native-performance.md` ("Repair 2", last paragraph) asserts the rerun happened. `git diff 510e7db -- language/benchmarks` still touches only `report.json`/`report.md` (benchmarks protected). Generated Rust of the four workloads (my emit, `gen/*.rs`): `vec!` 0, `recursion_limit` 0, `unsafe` 0, `as i64` 0, `wrapping_` 0; arithmetic still through `execution::binary(BinOp::…)`. **Movement**: none; the published compute geomean is the repair-1 value 4.121 [4.080, 4.157] (from 4.047 at iteration 1 and 13.396 [13.289, 13.510] at boundary repair 3 / HEAD 510e7db); the current tree has not been timed under the protocol, so the figure the gate should be judged on is **unknown** until `run.py --fresh-root-targets --publish` is rerun. I did not re-time (other lanes' tests were running on the host). |
| **VAL-C-PARITY** | **PASS**: O2 and O3 closed on shipped-compile binaries; P1/P2/O1 still closed; about 1 650 probed behaviours agree; the inequalities left are itemised and none is a language-construct divergence (two new lows in the repair's own grammar recorded as defects) | Lane tests on 3.11.17: `unittest discover -p 'test_native_*.py'` **Ran 68, OK** (`logs/tests-native-py3.11.log`; 9 new pins `LockEntryParity` 5 + `HostOptionGrammar` 4 all `ok`) + `test_general_core` **Ran 34, OK**; `test_compile_hardening`+`test_reproducibility`+`test_benchmarks` **Ran 57, OK** (`logs/tests-bench-repro-py3.11.log`); the receipt's ten-file lane list on 3.15.x **Ran 150, OK** (`logs/tests-lane-list-py3.15.log`). My corpus, every case run on both engines through the real CLI / compiled binary and compared byte-for-byte after one normalization (keys sorted; `diagnostic.source` set aside by design): `core_parity` **161/161**, `sweeps` **1 188/1 188** (last round 1 183: the 5 O3 shapes now equal), `nesting_shipped` **72/72**, `rustvec_probe` **34/34**, `foreign_budget_probe` **3/3**, `durable_probe` **24/26** (`lock-other-programs-lock` now EQUAL, O2; the 2 unequal are the SIGKILL-of-native cases, see below). **O2** (`probes/lock_entry_probe.py`, `results/lock_entry_probe.json`, 20 cases): own lock `complete` 1; other program's lock `E_LOCK_ENTRY "Lockfile was created for entry lk2.prm, not lk1.prm"` word for word on both, exit 1; tampered locks with recomputed `lock_hash`: `entry_path` = 7 / null / list / bool → `E_LOCK_INVALID "Lockfile entry path must be text"` on both (no Traceback); `entry_path` = other text / empty / non-ASCII → `E_LOCK_ENTRY` with identical message on both; `entry` not listed and wrong `closure_hash` identical; the root cases: compile/lock/run all under `--root <parent>` → `complete` on both; a lock written under `--root <parent>` run under the default root → identical `E_LOCK_ENTRY "… programs/lk1.prm, not lk1.prm"`; the rooted binary against the default-root lock → identical `E_LOCK_ENTRY` the other way; the one *designed* inequality: a default-root binary against a parent-rooted lock while the reference runs with `--root <parent>` (reference `complete`, binary `E_LOCK_ENTRY`), exactly what `design/lockfile.md` 2026-10-29 states ("the binary states the compile-time (file, root) pair"). Generated `main` of lk1 carries `,Some("lk1.prm"),dispatch)`. **O3** (`probes/host_grammar_probe.py`, 134 cases, 117 equal): all 16 pinned single-fault shapes, the 4 accepted spellings, the 9 durable shapes, duplicates of `--fuel`/`--depth-limit`/`--json`/`--entry`/`--allow`/`--lock`/`--inputs`, `--json` placed last, bad-then-good and good-then-bad repeats, u64 saturation (`18446744073709551616` runs on both, pure and durable), `+0`/`-0`/`00005`/`0x10`/`1e3`/Arabic-Indic digits/`5`+U+200B/`+ 5`/`++5`/`+-5`/fullwidth/NBSP/U+3000/U+2000/U+0085 (all refused identically), `--depth-limit` at `+256`, `1`, `256`, `-1`, `1.0`, `+`, `-`, ±2^63, `--timeout` grammar (`1e400`, `1e-400`, `.5e1`, `5.`, `INF`, `inf`, `Infinity`, `0x1p3`, `1E3`, `1.`, `.5`, `5e`, `5e+`, `1,5`, `" 5"`, `+5`, `NaN`, `nan`, `0`, `-0`, `1_0`) all identical, every refused durable budget leaves no store on either engine. The 17 unequal: **(i) new, in the repair's grammar, 6 cases**: `\x1c`/`\x1d`/`\x1e`/`\x1f` before a counter (`--fuel "\x1f5"`, `--max-calls "\x1f7"`, `--max-output-bytes "\x1f1"`): Python `str.strip()` removes the C0 separators FS/GS/RS/US, Rust `str::trim()` (Unicode `White_Space`) does not, so the reference accepts and **completes (and on the durable path creates the store)** while the binary answers `E_BUDGET`; `host_options.py:27` `raw = text.strip()` is not `cli.rs:91` `raw.trim()` (defect N1, low). **(ii) new, budget order, 1 case**: `--max-calls abc --timeout abc` → reference names the calls budget (`budget_from_args` evaluates `calls` → `output_bytes` → `seconds`), binary names the deadline (`cli.rs:365-376` judges timeout → output → calls) (defect N2, low). **(iii) documented by the receipt as not fixed: 3 double faults** (`--fuel NaN --entry nope`, `--fuel NaN` + bad input, `--depth-limit ten --entry nope`: reference `E_BUDGET`, binary `E_ENTRY`/`E_INPUT_TYPE`) and **1 OS text** (`E_HOST_IO` message, same code). **(iv) argparse's own refusals, documented open: 3**: `--inputs … --input-file …` (argparse mutual exclusion, exit 2, vs binary `E_ARGUMENT "Use only one input option"`), `--timeout -nan` / `-inf` (argparse reads a `-`-leading value as an option, exit 2, vs `E_BUDGET`). **(v) pre-existing surface difference, not O3: 3**: without `--json` the reference prints `E_ARGUMENT at 0:0: Duplicate option` on stderr (exit 1) while a binary always prints the compact JSON document on stdout (exit 1; the binary has no text mode, also on `complete`); codes and exit statuses agree. **Durable SIGKILL** (`durable_probe` 2 unequal + `probes/kill_window_probe.py`): the native binary killed at 171 journal rows left an outbox intent without a receipt; resume on native and on reference → identical `E_EFFECT_UNCERTAIN "External intent has no receipt; no automatic retry"`, identical store (`989b85b9…`), the designed refusal (AGENTS.md: unknown outcomes block retry), agreed by both engines; `kill_window_probe` kills each engine at 14 delays and resumes on the reference: native 1/14 uncertain, 13/14 complete to the clean store hash `3e825443…`; reference 4/14 uncertain, 10/14 complete to the clean hash. The uncertain window exists on **both** engines and every completed resume equals the clean store. **Pre-existing lock-tamper acceptance (defect N3, low, outside the repair's scope)**: a tampered lock with recomputed `lock_hash` whose module `path` points elsewhere (reference `E_LOCK_INVALID "Lock entry for lk1 points at lk2.prm instead of lk1.prm"`), whose `bytes` is `-1` or `2^40` (reference `E_LOCK_INVALID "Malformed lock entry"`), or whose module `sha256` is wrong (reference `E_LOCK_MISMATCH "Locked module lk1 has changed"`) **runs to `complete` on the binary**; `bytes` = `2^70` refuses on both with different messages (serde parses it as a float, so the canonical hash differs first). The sha case is the documented T3/T9 limit (a binary cannot re-read module bytes); the path and bytes-range checks are static checks the reference makes in `read_lock`/`verify_lock` that `lock.rs` could make without module bytes. The closure hash is intact in every one of these, so the binary still runs the locked program. |
| **VAL-F-REPRO** | **PASS** (one low observation N4 on receipt disclosure) | `probes/two_roots.py` (`results/two_roots.json`, `logs/two-roots.log`): two clean copies of `language/`, each with its own empty Cargo target; root-a under `RUSTFLAGS=--cap-lints=warn` and `CARGO_INCREMENTAL=1`, root-b clean: ints `d0124473…`, lists `5b01d2fb…`, text `0db928bb…`, durable `d10b0db4…` identical across roots **and equal to the shared-target build of the checkout** (3 targets agree); wheel `primordial_language-0.1.0-py3-none-any.whl` `e757c003…` and normalized sdist `primordial_language-0.1.0.tar.gz` `4f924230…` identical across roots (differ from r1's `767feeee…`/`34309b50…` because the tree changed, as they must). Rust baselines rebuilt in a fresh target hash to the published four (4/4). `lock_entry_probe` REPRO notes: the same file compiled from cwd `language/` and from cwd `/` (same default root) → identical binary `785a6ec0…`; compiled with `--root <parent>` → a different binary `bbba5a71…` and a different `generated_source_sha256`, because the embedded entry path is now an identity input, **and the compile receipt has no field recording it** (receipt keys: backend, binary_sha256, cleared_environment, closure_hash, format, generated_source_sha256, ir_sha256, notices, output, path_remap, release_profile, runtime_sources_sha256, rustflags_channel, semantics, status, toolchain). Two operators compiling the same file under different roots get different binaries with receipts that do not say why (N4, low). `test_reproducibility` + `test_compile_hardening` + `test_benchmarks` on 3.11 **Ran 57, OK**. D11 (`CARGO_INCREMENTAL` family) stays closed. Tamper/missing-dependency rejection not re-probed this round (covered by `test_reproducibility`, which ran green). |

### Test runs (every count from a log written in this session)

| Run | Interpreter | Result | Log |
|---|---|---|---|
| `unittest discover -s language/tests -p 'test_native_*.py'` (8 files incl. `test_native_perf` with the 9 new pins) | 3.11.17 | **Ran 68, OK** (43.3 s) | `logs/tests-native-py3.11.log` |
| `test_general_core.py` | 3.11.17 | **Ran 34, OK** | `logs/tests-general-core-py3.11.log` |
| `test_compile_hardening` + `test_reproducibility` + `test_benchmarks` | 3.11.17 | **Ran 57, OK** (166.6 s) | `logs/tests-bench-repro-py3.11.log` |
| the receipt's ten-file lane list (`test_native_perf`, `_execution`, `_general_ir`, `_durable`, `_applications`, `_build`, `test_compile_hardening`, `test_reproducibility`, `test_benchmarks`, `test_general_core`) | 3.15.x (`.venv`) | **Ran 150, OK** (209.6 s) | `logs/tests-lane-list-py3.15.log` |

## Earlier defects: closed or open

| Earlier finding | Repair claim | My check this session | Status |
|---|---|---|---|
| **P1** (high, iteration 1): `scalar_list_valid` fast path skipped the depth check | closed in repair 1 | `value.rs` delta vs my r1 patch: none. `nesting_shipped` 72/72 equal (and equal to the reference-rule expectation), `core_parity` nest127 `main`/`cat` `E_VALUE_LIMIT` on both | **CLOSED** (re-confirmed) |
| **P2** (medium, iteration 1): `vec!` nesting in generated Rust (D13) | closed in repair 1 | `rustvec_probe` 34/34; `vec!` 0 and `recursion_limit` 0 in all four emitted workloads; ns126/127/128 compile | **CLOSED** (re-confirmed) |
| **O1** (low, iteration 1): `E_BUDGET` text derive/foreign | closed in repair 1 | `durable_probe` `--max-calls` 3/1/0 identical; `foreign_budget_probe` 3/3 | **CLOSED** (re-confirmed) |
| **O2** (low, pre-existing): other program's lock → reference `E_LOCK_ENTRY` vs native `E_LOCK_MISMATCH` | repair 2: entry path embedded, `lock.rs` makes the statement | `lock_entry_probe`: 10/10 entry-path shapes identical (other lock, mirror in `durable_probe`, int/null/list/bool/other-text/empty/non-ASCII `entry_path`, root cases); `test_native_perf.LockEntryParity` 5/5 ran green; generated `main` carries `Some("<entry>.prm")`; library build (`None`) keeps the closure statement (pinned, ran green) | **CLOSED** |
| **O3** (low, pre-existing): CLI argument shapes argparse rc 2 vs JSON diagnostics | repair 2: `host_options.py`, `Once`, parse inside the diagnostic boundary | `sweeps` 1 188/1 188 (the 5 shapes now equal); `host_grammar_probe` 117/134: every pinned shape and 60+ unpinned spellings equal. Left: 6 new C0-whitespace cases (N1), 1 budget-order double fault (N2), 3 documented double faults, 3 argparse-own refusals (documented open), 1 OS text (documented), 3 text-mode format (pre-existing, not O3) | **CLOSED for the assigned shapes**; N1/N2 new lows; argparse-own refusals and double faults remain documented open |
| Stale published identities (now the fifth round) | receipt: "through `run.py --publish` only (see Verification)", Verification unwritten; design record: "the protocol was rerun with `--publish` last" | `report.json` mtime 12:23:18 = repair-1 publish, byte-identical to repair-1 evidence; no `protocol-run/` in repair-2 evidence; current tree builds 4 different binaries, 4 different generated sources, a different runtime hash (12/39 unequal) | **OPEN, REOPENED by repair 2** (product defect, high) |
| VAL-C-BENCH gate FAIL vs 1.25x | still FAIL, 4.121x | the published figure is unchanged because nothing was re-run; the current tree's figure is unknown | **OPEN by owner decision**, not a product defect |
| D11 REPRO (`CARGO_INCREMENTAL` family) | unchanged | root-a `CARGO_INCREMENTAL=1` + `RUSTFLAGS` hash-neutral; 4/4 + wheel + sdist identical | **CLOSED** (re-confirmed) |
| O4 (r1 observation, unverified as reachable): reference foreign-path output-budget text | not assigned | not re-probed; `general_runtime.py` and `durable.rs` budget texts unchanged by repair 2 (`durable.rs` delta vs r1: none) | unchanged, [unverified as reachable] |

### New findings this round

| Id | Severity | Where | What | Product defect |
|---|---|---|---|---|
| **N0** | **high** | `benchmarks/report.json`, `report.md`; `reports/native_perf_r1_iter1_repair_2.md`; `design/native-performance.md` ("Repair 2", last paragraph) | Published candidate identities (4 binary hashes, 4 generated-source hashes, `runtime_sources_sha256`) do not equal what the current tree builds; the receipt's Verification/Summary/Shared-record sections are unwritten; the design record claims a republish that did not occur. Protocol: "Pin candidate source/lock/compiler/binary hashes … in each receipt"; "Published identities equal what the CURRENT tree builds" was PASS in r1 and is FAIL now. | **yes**: rerun `run.py --fresh-root-targets --publish` on the current tree (last, after every emitter/runtime edit), complete the receipt, correct or date the design-record sentence |
| **N1** | low | `primordial/host_options.py:27` (`counter`) | `text.strip()` strips `\x1c` to `\x1f`; `cli.rs:91` `trim()` does not: `--fuel "\x1f5"` completes on the reference (durable path: store created) and is `E_BUDGET` on the binary. 6/6 such cases unequal; every other whitespace spelling (NBSP, U+3000, U+2000, U+0085, tab/newline) agrees. | **yes**: strip Rust's `White_Space` set only (an explicit character list to `strip`) and pin one C0 case |
| **N2** | low | `primordial/runtime_cli.py` `budget_from_args` vs `cli.rs:365-376` | Two bad host budgets name different budgets first (`--max-calls abc --timeout abc`: reference `Nonnegative integer budgets required`, binary `Positive deadline required`); same class as the documented double faults but a pure ordering within one function on each side | **yes**: order `deadline` → `output_bytes` → `calls` in `budget_from_args` (or the reverse in `cli.rs`), pin one case |
| **N3** | low (pre-existing, outside the repair's scope) | `native_src/src/lock.rs` (module loop) vs `lockfile.py` `read_lock`/`verify_lock` | A tampered lock (recomputed `lock_hash`) with a wrong module `path`, a negative or over-limit `bytes`, or a wrong module `sha256` is refused by the reference and **accepted and run** by the binary; the closure hash is intact so the right program runs. The sha case is the documented T3/T9 limit; the path and bytes-range checks are static and could be made in `lock.rs` with the reference's words. | **yes** (small): add the static `path == expected` and `0 <= bytes <= MAX_SOURCE_BYTES` checks to `lock.rs`; document the sha case as the remaining limit |
| **N4** | low | `native_backend.compile_program` receipt; `design/lockfile.md` | The embedded entry path is now a binary-identity input (`--root` changes the binary and the generated-source hash) and the compile receipt does not record it | **yes** (one field): record `entry_path` in the compile receipt and in `benchmarks/report.json` candidates |

## Protocol clauses (ops/evaluation-protocol.md) against the published run

| Clause | Finding | Verdict |
|---|---|---|
| Pinned candidate source/lock/compiler/binary hashes and reference hashes in the receipt | pins present in `report.json`, **but they are the repair-1 tree's**; the repair-2 receipt pins nothing and its Verification is unwritten | **FAIL** |
| Published identities equal what the CURRENT tree builds | 27/39: binaries 0/4, generated sources 0/4, runtime hash 0/4; IR/closure/toolchain/baselines equal | **FAIL** |
| Independently calculated goldens primary; reference agreement supplemental | `goldens.json` before runs; `recompute_stats` 30/30 goldens equal my implementation | PASS (unchanged run) |
| Every workload/input exact; nothing discarded | 30/30 valid, `failures: []`, 818 samples, 12 exit-1 runs = overflow edge cases | PASS (unchanged run) |
| Benchmarks/reference protected from optimization edits | `git diff 510e7db -- language/benchmarks` touches only `report.*`; no test assertion changed (`test_compile_hardening` only passes the new `entry_path=` to its library builds, like for like) | PASS |
| Four families, sizes, seed 26026, edge cases outside timing | as before | PASS (unchanged run) |
| Baselines: identical algorithms and checked arithmetic | baseline sources/lock/toml 7/7 = pins; generated Rust (current tree) `execution::binary(BinOp::…)` only, no `wrapping_`/`as i64`/`unsafe` | PASS |
| Pinned rustc, edition, -O; flags recorded | rustc 1.99.1, edition 2021, `-C opt-level=3` | PASS |
| Two clean build roots verify candidate identity | the published run's 3 roots agree *with each other*; my two fresh roots agree with each other and with the checkout, **not with the published pins** | PASS for the run as published, FAIL for currency (see above) |
| Fresh process; alternate order; 3 warm-ups then 20 measured pairs | recomputed | PASS (unchanged run) |
| Startup separately; full-process and kernel CPU/wall; RSS; p50/p95; all samples; mean/variance; bootstrap 1000/26026 | recomputed 183/183 | PASS (unchanged run) |
| Cache policy; fresh DB; 60 s timeout; 512 MiB budget with limitation stated | as before | PASS |
| Geomean over valid compute cases beside each ratio; durable separate | reproduced | PASS |
| >5% with interval excluding 1 provisional; 1.25x provisional; no speed claim | `report.md:5` "No parity claim is made", "provisional and unratified"; gate FAIL stated | PASS |
| Model/network wait never counted | offline stub | PASS |
| Profile before optimization; retain rejected hypotheses | repair 2 is not an optimization; its "Not fixed and why" retains the alternatives | PASS |

## Limits

- I did not re-time any protocol case; the published samples were recomputed, not re-measured, and they belong to the
  repair-1 tree. The current tree's compute geomean is **unknown** until the protocol is rerun. Other lanes' tests ran on
  the host during my session.
- `durable_probe`'s native-kill cases are judged against the clean store by construction, so a kill that lands between an
  intent and its receipt is reported UNEQUAL by that probe; `kill_window_probe` is the control that shows the state is
  reachable on both engines. The exact kill point is timing-dependent and not reproducible on demand.
- N3's sha case is a documented native limit; I did not probe module-file tampering on disk (the binary carries no sources).
- The whole suite was not run (integrator's step). No live provider, no paid API, no network to model providers.
- `probes/common.py`, `core_parity.py`, `sweeps.py`, `durable_probe.py`, `nesting_shipped.py`, `rustvec_probe.py`,
  `foreign_budget_probe.py`, `identity_check.py`, `two_roots.py`, `recompute_stats.py` are my r1 probes copied with the
  docstring line and (in `common.py`) the scratch path changed; `fastpath_edge.py` was not copied (hand build, obsolete
  since repair 1). `lock_entry_probe.py`, `host_grammar_probe.py`, `kill_window_probe.py` are new this round. `recompute_stats.py`
  contains the literal `"/Users/"` as a no-home-path check pattern, not a path. `host_grammar_probe.py` first ran with a
  `5\x00` case that argv cannot carry (`ValueError: embedded null byte`); the case was removed and the probe rerun; the
  first log was overwritten by the rerun.
- `core_parity.py` and the new probes write their generated `.prm` programs into `probes/programs/` (my directory).
- Disk free: 7.6 GiB at start, 4.9 GiB at the lowest point observed (other lanes' temp dirs included); scratch
  `/private/tmp/bench_scrutiny_r2_iter1_revalidation_r2/` left in place.

## Shared record snippets

For the integrator; this lane did not edit the shared records.

**`language/VALIDATION.md`, 2026-10-29 round 3, validator row:**

| bench_scrutiny_r2_iter1_revalidation_r2 (revalidation of native_perf_r1 repair 2) | `validation/bench_scrutiny_r2_iter1_revalidation_r2/report.md` | **O2 and O3 closed** on shipped-compile binaries: every entry-path lock shape identical on both engines (other program's lock `E_LOCK_ENTRY` word for word; non-text `entry_path` `E_LOCK_INVALID` on both; root cases as `design/lockfile.md` states); every pinned host-option shape identical (`sweeps` 1 188/1 188, 117/134 grammar cases). P1/P2/O1 re-confirmed closed (161/161, 72/72, 34/34, 3/3). VAL-C-PARITY **PASS**; VAL-F-REPRO **PASS** (two fresh rival roots: `d0124473…`/`5b01d2fb…`/`0db928bb…`/`d10b0db4…`, wheel `e757c003…`, sdist `4f924230…`); VAL-C-BENCH **FAIL**: the owner's standing 4.121x > 1.25x **and** a protocol defect: `benchmarks/report.*` were not republished after repair 2 (12/39 identities stale: all binary, generated-source and runtime hashes), the repair receipt's Verification is unwritten and `design/native-performance.md` claims a rerun that did not occur. New lows: N1 `host_options.counter` strips `\x1c` to `\x1f` where `cli.rs` does not (6 cases diverge, reference completes); N2 two bad host budgets named in different order; N3 (pre-existing) a tampered lock with wrong module `path`/`bytes`/`sha256` runs on a binary; N4 compile receipt does not record the embedded `entry_path`. Tests: 68 native + 34 core + 57 bench/repro OK on 3.11; lane list 150/150 on 3.15. |

**`BUGS_AND_ITERATIONS.md` (root), 2026-10-29:** "bench_scrutiny_r2_iter1_revalidation_r2: O2 (lock entry statement) and O3
(host-option grammar) verified closed on the current tree through the shipped `compile`; VAL-C-PARITY and VAL-F-REPRO PASS;
VAL-C-BENCH FAIL by owner decision at 4.121x **and** by stale published identities: repair 2 moved the emitter and two
runtime sources after the 12:23 publish and no republish followed (receipt Verification unwritten; design record says
otherwise). Open lows N1 to N4 listed in the report; the uncertain-intent state after SIGKILL is reachable on both engines
(1/14 native, 4/14 reference) and both refuse identically."

**`ops/RESUME.md`, 2026-10-29 round 3 paragraph:** "Revalidation 2 of native_perf: O2/O3 closed, parity and REPRO green,
but `benchmarks/report.*` must be republished from the current tree (`run.py --fresh-root-targets --publish`, last) and the
repair-2 receipt completed before the lane can be recorded; the design record's 'rerun with --publish' sentence is false
as of this tree. The benchmark stands at the repair-1 value 4.121x [4.080, 4.157] against the unratified 1.25x; the
current tree's figure is unknown. Small follow-ups: N1 (C0 whitespace in `host_options.counter`), N2 (budget order),
N3 (static lock checks in `lock.rs`), N4 (`entry_path` in the compile receipt)."

## Work log

- 13:10 Created this directory and the scratch directory. Read AGENTS.md, owner decisions, validation guide, the three
  contracts, the evaluation protocol, the repair-2 receipt, my r1 report. Copied my r1 probes (docstring line and scratch
  path changed only). Delta of the lane diff against the patches saved in r1: `value.rs`, `durable.rs`, `codec.rs`,
  `artifacts.rs`, `execution.rs` unchanged since r1; `native_backend.py` delta = `Emitter(ir, entry_path)` +
  `main_entry(…, Some("…")/None, …)` + `compile_program(..., entry_path=None)`; `lock.rs`, `cli.rs`, `lockfile.py`
  (+3), `__main__.py`, `runtime_cli.py`, new `host_options.py`, `test_compile_hardening.py` (+2 `entry_path=` args).
- 13:12 Lane tests on 3.11: `discover -p 'test_native_*.py'` **Ran 68, OK** (43.3 s; 59 last round + 9 new pins);
  `test_general_core` **Ran 34, OK**.
- 13:13 Four workloads compiled from the current tree (shared target, `--emit-rust`): every binary hash, every
  generated-source hash and `runtime_sources_sha256` differ from the published `report.json` (IR and closure hashes
  equal). **Published identities are stale**; the repair changed the emitter (`main` now passes `Some("<entry>.prm")`)
  and two runtime sources (`lock.rs`, `cli.rs`) after the 12:23 publish and no republish followed.
- 13:14 Probe chain (`core_parity` 161/161, `sweeps` 1 188/1 188, `nesting_shipped` 72/72, `rustvec_probe` 34/34,
  `durable_probe` 24/26, `foreign_budget_probe` 3/3); `two_roots` 4/4 + wheel + sdist identical; baselines rebuilt in a
  fresh target (8.6 s); `recompute_stats` 183 ok / 0 problems; `identity_check` 27/39 (12 stale).
- 13:20 New probes: `lock_entry_probe` 14/20 (6 inequalities itemised: 1 designed root case, 5 pre-existing tamper
  acceptances N3); `host_grammar_probe` first run crashed on a `5\x00` argv case, rerun 117/134 (N1, N2 found).
- 13:25 `kill_window_probe`: native 1/14 uncertain, reference 4/14 uncertain, all completes equal the clean store.
- 13:28 `test_compile_hardening`+`test_reproducibility`+`test_benchmarks` on 3.11 Ran 57 OK; lane list on 3.15.x Ran 150 OK.
- 13:3x Report written; home paths in saved results/logs replaced with `~`.
