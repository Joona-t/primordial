# Independent revalidation 1: lane `bench_scrutiny_r2_iter1` (VAL-C-BENCH, VAL-C-PARITY, VAL-F-REPRO)

Validator: Claude (Fable 5.1), round 3 of the night session, 2026-10-29 (started 12:26 local). Revalidation of
`reports/native_perf_r1_iter1_repair_1.md` (repair 1 of the native_perf lane) against my earlier report
`validation/bench_scrutiny_r2_iter1/report.md` (P1 high, P2 medium, O1 low; O2/O3 pre-existing lows). Read-only on the
product; this directory (`language/validation/bench_scrutiny_r2_iter1_revalidation_r1/`) and
`/private/tmp/bench_scrutiny_r2_iter1_revalidation_r1/` are the only places written. Earlier reports are not modified.
Written early and extended as the work proceeds; the work log at the end is chronological.

Subject (claims, not evidence): the repair receipt and `reports/native_perf_r1_iter1_repair_1/`, the republished
`benchmarks/report.md` / `report.json`, `design/native-performance.md` ("Repair 1"), and the lane diff
`git diff 510e7db -- language/primordial/native_src language/primordial/native_backend.py language/tests`.

Tree state at start: HEAD 510e7db + the native_perf lane's uncommitted iteration-1 and repair-1 work (10 modified files;
untracked receipts, design record, `tests/test_native_perf.py`, validation directories). Not a clean tree, as expected
for validating uncommitted work.

Toolchain: `~/.local/bin/python3.11` (3.11.17), `.venv/bin/python` (3.15.x), cargo/rustc 1.99.1 Homebrew, shared
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` for product builds; my own fresh Cargo
targets under `/private/tmp/bench_scrutiny_r2_iter1_revalidation_r1/`. Disk free at start: 10 GiB.

## Verdict in one line

All three defects of my earlier report are **closed** on the current tree through the shipped `compile` path (P1: nest127
`main`/`cat` now `E_VALUE_LIMIT` on both engines, 72/72 + 161/161 edge cases; P2: type nesting 127 **and 128** compile,
D13 closed, no `vec!` in any generated program; O1: `E_BUDGET` text equal at `--max-calls` 3/1/0 and on the foreign
path at `--max-calls 0`), nothing was weakened, the republished benchmark **4.121x [4.080, 4.157]** compute geomean
(from 4.047x [4.016, 4.080]) is reproduced to the sample (183/183 checks) with identities **current** (39/39 against
what the current tree builds; two fresh rival roots 4/4 + wheel + sdist identical), so **VAL-C-PARITY PASS, VAL-F-REPRO
PASS, VAL-C-BENCH FAIL** honestly against the unratified 1.25x (owner decision, not a product defect). No new product
defect found; two pre-existing documented lows (O2 lock code name, O3 argparse argument shapes) remain open and
untouched by the lane.

## Per-target verdicts

| Target | Verdict | Basis (all independently exercised this session) |
|---|---|---|
| **VAL-C-BENCH** | **FAIL** (honest, as the owner directed: 4.121x > 1.25x; every compute case > 2x). Protocol: every clause I can check **PASS**; identities **current** | Published `report.json`/`report.md` byte-identical to `reports/native_perf_r1_iter1_repair_1/protocol-run/` (`pub==ev True`). `probes/recompute_stats.py` (copied, docstring only): **183 ok, 0 problems** (`logs/recompute-stats.log`): 30/30 input hashes, 30/30 goldens equal my own implementation, goldens before timing, 20 measured + 3 warm-up pairs per case strictly alternating, every run ok/under budget/with a timing line, every summary statistic, all 80 paired bootstrap intervals and 4 geometric means reproduced (seed 26026, 1000 resamples), failures list empty, the 12 non-zero exits are the 4 overflow edge cases × 3 engines in the untimed verify phase, `parity_claimed false`, 1.25x "provisional and unratified", loads 6.73 → 3.29 disclosed. `probes/identity_check.py` on the CURRENT tree (shared target compile, `logs/compile-tree-shared-target.log`): **39/39 equal** — ints `b584bcd3…`, lists `9f872693…`, text `778cde61…`, durable `e5a6cbe7…`, IR/closure/generated-source hashes, `runtime_sources_sha256` `89829b73…`, toolchain; Rust baselines rebuilt in my fresh target (`logs/baseline-build.log`, 3.65 s cached deps) hash to the published four; baseline sources/lock/toml 7/7. My own two clean roots with fresh targets (`results/two_roots.json`, root-a under rival `RUSTFLAGS`/`CARGO_INCREMENTAL`): 4/4 agree and equal the pins. `find -newer report.json` over `native_src`, `native_backend.py`, `benchmarks`: only `report.md` (written by `--publish` after the json); mtimes `value.rs`/`durable.rs` 12:07, `native_backend.py` 12:04, `report.json` 12:23 local. Generated Rust of the four workloads emitted by me (`--emit-rust`, hashes equal the published `generated_source_sha256` 4/4) and read: `vec!` 0/0/0/0, `recursion_limit` 0, `unsafe` 0, `as i64` 0, `wrapping_` 0; arithmetic through `execution::binary(BinOp::…)` (ints Add 2 Sub 2 Div 1 Eq 2; lists Add 3 Sub 5 Mul 1 Rem 1 Div 2 Eq 4 Ne 1; text Add 7 Sub 6 Div 3 Eq 9 Gt 1; durable Add 1 Sub 2 Div 1 Eq 2) plus `execution::index`; `Vec::from([…])`/`Vec::new()` 3+4 / 6+7 / 6+8 / 26+13. `execution.rs` diff vs HEAD byte-identical to the one I read in the earlier round (`950b51c1…`), `codec.rs` likewise; baselines, inputs, goldens, `run.py`, `report.py`, workloads unchanged (`git diff 510e7db -- language/benchmarks` touches only `report.*`). **Movement**: compute **4.047 [4.016, 4.080] → 4.121 [4.080, 4.157]** (+1.8%, the intervals meet at 4.080; the receipt says, and I agree, that this is not isolated from host load — I did not re-time); kernel 25.42 → 25.87; durable 2.293 → 2.318; per case ints 2.07/2.38/3.61 → 2.12/2.39/3.60, lists 2.25/3.22/7.27 → 2.22/3.37/7.59, text 3.88/7.93/10.10 → 3.95/8.17/10.21, durable 1.10/1.54/7.11 → 1.11/1.52/7.38. Against the previously published value before the perf lane (boundary repair 3, HEAD 510e7db): 13.396 [13.289, 13.510] → 4.121. The gate FAIL is the owner's standing decision, **not a product defect**. |
| **VAL-C-PARITY** | **PASS** — P1, P2 and O1 closed on shipped-compile binaries; 1 500+ probed behaviours agree; the only inequalities are the two documented pre-existing lows outside the lane's files | Lane tests on 3.11.17: `unittest discover -p 'test_native_*.py'` **59/59 OK** (`logs/tests-native-py3.11.log`, includes the 4 new pins) + `test_general_core` **34/34 OK**; `test_compile_hardening` + `test_reproducibility` + `test_benchmarks` on 3.11: see "Test runs" below; the lane's ten-file list on **Python 3.15.2**: see "Test runs". My adversarial corpus, every case run on both engines through the real CLI / compiled binary and compared byte-for-byte after one normalization (keys sorted; `diagnostic.source` set aside by design): `probes/core_parity.py` **161/161 equal** (`results/core_parity.json`; 153 earlier cases + nest127 and nest128 now compiling: I64 boundaries, truncated `/` `%`, `MIN / -1`, division by zero, list bounds incl. `MIN`/`MAX`/2^62 indices, malformed host numbers, 22 non-ASCII text orderings/separators, 19 `parse_i64` shapes, 12 host-input encodings incl. invalid/overlong UTF-8 and lone surrogates, 22 exact-edge 16 MiB / 1 000 000 limit cases, value nesting 120/125/126/127/128; nest129 `E_LIMIT` at check). **P1 through the shipped path**: `probes/nesting_shipped.py` **72/72 equal** and **72/72 equal to my own expectation computed from the reference rule** (`depth > 128`, elements at `depth + 1`): record fields of type nesting 126/127/128 × leaves I64/Text/Bool (the three scalar branches of the fast path) × scalars/empty-innermost × plain/inner/main/cat — nest127 `main`/`cat` with scalars `E_VALUE_LIMIT "Runtime value nesting exceeds128"` at line 3 col 51 / line 4 col 47 on both; nest128 scalars refused at input on both; empty innermost at 128 completes on plain/inner and is refused at 129 on main/cat on both. **P2**: ns126/127/128 × 3 leaves all `status compiled` (9/9), nest129 `E_LIMIT "Type nesting exceeds 128"` at check. **rust_vec sites** (`probes/rustvec_probe.py`) **34/34 equal**: empty and nested-empty list literals, zero-payload and three-payload union variants, inline generic type arguments of nested list types, `list_get` in/out of bounds on nested lists, 128- and 127-deep list literals with two elements per level, checked overflow at `MAX`, `MAX//2+1` (error) and `MAX//2`, `MIN`, `MIN//2`; source nesting up to the parser bound 256 (parentheses 60..255 compile and agree, 256/257 `E_LIMIT`; calls up to 254; unary minus and nested `if` reach `E_LIMIT` at 200 because the parser counts them twice per level) — every program the checker accepts, rustc now accepts. `probes/sweeps.py` **1 183/1 188**: every `--fuel` 1..152 (deep::mixed) and 1..504 (lists) stops both engines at the same node; `--depth-limit` 1..256 × {complete, `E_RECURSION`} 509/509; the 5 unequal are the documented CLI argument shapes (O3). `probes/durable_probe.py` **23/24**: durable workload at 10 and 100 events into fresh stores, same lock and run id — `store-info` `logical_sha256` and a full dump of all tables identical (`42c8d9bd…`, `3e825443…`); replay of a complete run identical and row-count-stable; checkpoint pause/resume in four engine orders → one paused output, one final output, one paused-store and one final-store hash; **SIGKILL of the reference at 77 events, then resume on native and on reference → both equal the clean 100-event stores** (`3e825443…`; the direction missing last round); **O1**: `--max-calls` 3/1/0 → `E_BUDGET "Durable run model-call budget exhausted"` on both with identical stores (`48392ff2…`, `2c67b369…`, `fa000e6d…`); 7 grant refusals identical, `E_LOCK_REQUIRED`/`E_LOCK_INVALID` identical with no store; the 1 unequal is the documented T7 lock code name (O2). **O1 foreign path** (the receipt says "not exercised"): `probes/foreign_budget_probe.py` **3/3 equal** — a python-transport echo registry compiled, locked and run on both engines: `--max-calls 1` completes `"abcé"` identically; `--max-calls 0` → `E_BUDGET "Durable external-call budget exhausted"` on both (the repair's foreign text is right); `--max-output-bytes 1` → `E_EFFECT_UNCERTAIN "Foreign invocation lacks a committed valid observation; intent retained"` on both. |
| **VAL-F-REPRO** | **PASS** | `probes/two_roots.py` (`results/two_roots.json`, `logs/two-roots.log`): two clean copies of `language/`, each with its own empty Cargo target under `/private/tmp/bench_scrutiny_r2_iter1_revalidation_r1/root-targets/`; root-a built under `RUSTFLAGS=--cap-lints=warn` and `CARGO_INCREMENTAL=1`, root-b clean: ints `b584bcd3e4a7…`, lists `9f87269307c3…`, text `778cde6181ac…`, durable `e5a6cbe7fe33…` identical across roots and equal to the published pins and to the shared-target build; wheel `primordial_language-0.1.0-py3-none-any.whl` `767feeeec8b6…` and normalized sdist `primordial_language-0.1.0.tar.gz` `34309b50e384…` identical across roots (the earlier round's `73af35b6…`/`211a23f0…` differ because the tree's `native_src` and emitter changed, as they must). Rust baselines rebuilt in a fresh target hash to the published four. D11 (`CARGO_INCREMENTAL` family) stays closed. `test_reproducibility` + `test_compile_hardening` + `test_benchmarks` on 3.11: see "Test runs". Tamper/missing-dependency rejection not re-probed this round (covered by `test_reproducibility` and `compile_hardening_revalidation_r3`). |

### Test runs (every count from a log written in this session)

| Run | Interpreter | Result | Log |
|---|---|---|---|
| `unittest discover -s language/tests -p 'test_native_*.py'` (8 files incl. `test_native_perf` with the 4 new pins) | 3.11.17 | **Ran 59, OK** (40.8 s) | `logs/tests-native-py3.11.log` |
| `test_general_core.py` | 3.11.17 | **Ran 34, OK** | `logs/tests-general-core-py3.11.log` |
| `test_compile_hardening` + `test_reproducibility` + `test_benchmarks` | 3.11.17 | **Ran 57, OK** (190.6 s) | `logs/tests-bench-repro-py3.11.log` |
| the receipt's ten-file lane list (`test_native_perf`, `_execution`, `_general_ir`, `_durable`, `_applications`, `_build`, `test_compile_hardening`, `test_reproducibility`, `test_benchmarks`, `test_general_core`) | 3.15.2 (`.venv`) | **Ran 141, OK** (226.8 s) | `logs/tests-lane-list-py3.15.log` |

## Earlier defects: closed or open

| Earlier finding | Repair claim | My check this session | Status |
|---|---|---|---|
| **P1** (high): O2 `scalar_list_valid` fast path skipped the `depth > 128` check for scalar elements at runtime depth 129 (`list_get`/`list_concat` of a record with a 127-deep field completed on native, refused on reference and HEAD native) | guard `depth < 128 &&` at `value.rs:353`; 16/16 edge cases; pinned by `NestingBounds` | Delta of `value.rs` vs the patch I saved last round is exactly the guard + doc comment. Through the **shipped** `compile`: `core_parity` nest127 `main`/`cat` → `E_VALUE_LIMIT` line 3 col 51 / line 4 col 47 on both engines (equal); `nesting_shipped` 72/72 equal across I64/Text/Bool leaves and 72/72 equal to my reference-rule expectation; nest126 all complete, nest128 scalars refused at input, empty innermost at 128 completes. `test_native_perf.NestingBounds` 3/3 ran green in my run. | **CLOSED** |
| **P2** (medium): static `TYPES`/`TYPE_ARGS` tables consumed one `vec!` nesting level; type nesting 127 that compiled at HEAD became `E_NATIVE_BUILD` (D13 widened) | `rust_vec` renders every `Vec` as `Vec::from([…])`/`Vec::new()`; nest127 and nest128 compile; D13 closed | `grep -c 'vec!' native_backend.py`: only the helper docstring; generated sources of the four workloads and of every probe program contain no `vec!` and no `recursion_limit`; ns126/127/128 × 3 leaves compile 9/9; `rv.prm` with a 128-deep two-element-per-level literal plus 127-deep compiles and agrees; source nesting at the parser bound (parens 255, calls 254) compiles and agrees. | **CLOSED** (and D13 with it: codegen bound = checker bound on every shape I tried) |
| **O1** (low): native `E_BUDGET` derive text `external-call` vs reference `model-call` | `reserve(…, exhausted)`; derive `model-call`, foreign `external-call`; derive verified, foreign "aligned by reading, not exercised" | `durable_probe` `--max-calls` 3/1/0: identical `"Durable run model-call budget exhausted"` and identical stores on both; `foreign_budget_probe` `--max-calls 0` on a python-transport registry: identical `"Durable external-call budget exhausted"` on both; control run completes identically. The foreign path is now exercised. | **CLOSED** |
| **O2** (low, pre-existing): another program's lockfile → reference `E_LOCK_ENTRY` vs native `E_LOCK_MISMATCH` | not assigned, `lock.rs` untouched | reproduced (`durable_probe` `lock-other-programs-lock` UNEQUAL, both refuse, no store) | **OPEN** (documented T7, low) |
| **O3** (low, pre-existing): CLI argument shapes (`--fuel NaN`/`1.5`/`-5`, `--depth-limit ten`, duplicate option) argparse rc 2 vs JSON diagnostics | not assigned, `cli.rs`/`__main__.py` untouched | reproduced (`sweeps` 5 unequal, same five ids) | **OPEN** (documented, low) |
| Stale published identities (4 rounds) | rerun with `--publish` last; nothing newer than `protocol-load-before.txt` | current tree and two fresh roots build the pinned four binaries; runtime hash `89829b73…` = pin; generated-source hashes 4/4; `find -newer report.json` only `report.md` | **CLOSED** for this tree state (any later `native_src`/emitter edit re-stales it) |
| VAL-C-BENCH gate FAIL vs 1.25x | still FAIL, 4.121x | reproduced 4.121 [4.080, 4.157]; owner decision stands | **OPEN by owner decision**, not a product defect |
| D11 REPRO (`CARGO_INCREMENTAL` family) | unchanged | root-a `CARGO_INCREMENTAL=1` + `RUSTFLAGS` hash-neutral; 4/4 + wheel + sdist identical | **CLOSED** (re-confirmed) |

### Observations this round (none is a product defect I could demonstrate)

- **O4 [unverified as reachable]**: the reference has two output-budget texts, `"Durable output budget exhausted"` on the
  foreign path (`general_runtime.py:312`) and `"Durable run output budget exhausted"` on the derive path (`:362`); the
  native uses the derive wording for both paths (`durable.rs:596`, called from `:654` and `:696`). Same class as O1,
  pre-existing, not in the repair's scope. I tried to observe it: `--max-output-bytes 1` on the foreign echo makes both
  engines answer `E_EFFECT_UNCERTAIN` identically (the budget refusal inside the post-invoke transaction is reported as
  an uncertain effect, intent retained), so no divergent output was produced. Recorded so the next reader of those
  lines does not rediscover it; a one-line alignment if ever reachable.
- The durable probe's SIGKILL of the **native** binary landed inside a transaction at all five delays (hot journal; the
  probe's read-only `events_count` could not open the store and moved on), so the native-kill direction was not
  recorded this round; last round it was (103 events, both resumes equal), and this round the **reference**-kill
  direction, missing last round, was obtained (77 events, both resumes equal). Across the two sessions both directions
  have been seen on the lane's `durable.rs` (journal code unchanged by the repair, only the `reserve` text).

## Protocol clauses (ops/evaluation-protocol.md) against the republished run

| Clause | Finding | Verdict |
|---|---|---|
| Pinned candidate source/lock/compiler/binary hashes and reference hashes in the receipt | `report.json` candidates: toolchain, `runtime_sources_sha256` `89829b73…`, per-workload ir/closure/generated-source/binary hashes by root, baseline rustc flags, Cargo.lock/toml and source hashes | PASS |
| Independently calculated goldens primary; reference agreement supplemental | `goldens.json` before runs; my own implementations equal 30/30; reference run on 22 cases as supplemental | PASS |
| Every workload/input exact; missing/timed-out/wrong fails the case; nothing discarded | 30/30 valid, `failures: []`, 818 samples, 0 timeouts, 0 over-RSS, 12 exit-1 runs = overflow edge cases whose golden is the error | PASS |
| Benchmarks/reference protected from optimization edits | `git diff 510e7db -- language/benchmarks` touches only `report.json`/`report.md`; no test assertion changed (only `test_native_perf.py` added, 4 tests more than last round) | PASS |
| Four families 1k/10k/100k and 10/100/1000; seed 26026; empty/negative/overflow cases outside timing | sizes exact; seed 26026; 14 untimed edge cases | PASS |
| Baselines: identical algorithms and checked arithmetic | baseline sources/lock/toml hash to the published pins (unchanged since HEAD); generated Rust uses `execution::binary(BinOp::…)` only, no `wrapping_`/`as i64`/`unsafe` | PASS |
| Pinned rustc, edition, -O; flags and dependencies recorded | rustc 1.99.1, edition 2021, `-C opt-level=3`, no overflow-checks flag; dependencies listed | PASS |
| Two clean build roots verify candidate identity | checkout + root-a + root-b with fresh targets 3/3 per workload in the report; **my own** two roots 4/4 equal the pins | PASS |
| Fresh process; alternate order; 3 warm-ups then 20 measured pairs | every case: pairs 0–2 warm-up, 3–22 measured, order alternates by pair parity | PASS |
| Startup-only cost separately; full-process and kernel CPU/wall; peak RSS; p50/p95; all samples; mean/variance; 95% paired bootstrap 1000/seed 26026 | all present; recomputed 183/183 | PASS |
| Cache policy; fresh DB per durable run; 60 s timeout; 512 MiB budget with enforcement limitation stated | configuration + limitations section | PASS |
| Do not aggregate failed cases; geomean over valid compute cases beside each ratio; durable separate | 9 compute ids, 3 durable, geomeans reproduced | PASS |
| >5% with interval excluding 1 provisional; 1.25x provisional; no speed claim | classification per case; `report.md:5` "No parity claim is made", 1.25x "provisional and unratified"; gate FAIL with reasons | PASS |
| Model/network wait never counted | offline extractive stub; stated | PASS |
| Profile before optimization; retain rejected hypotheses | iteration-1 profiles retained; the repair's receipt retains its unsplit-`$ARGS` attempt and the rejected `#![recursion_limit]` alternative | PASS (not re-profiled by me) |
| Published identities equal what the CURRENT tree builds | shared target 4/4 binaries + runtime hash + generated sources; fresh roots 4/4; no `native_src`/emitter file newer than `report.json` | PASS |

## Limits

- I did not re-time any protocol case; the published samples were recomputed, not re-measured. Other agents were
  running on the host during the published run (loads 6.73 → 3.29 disclosed) and during my session (load ~3).
- The +1.8% movement of the compute geomean against iteration 1 is not isolated by me either; the receipt's reasoning
  (`vec!` and `Vec::from([…])` lower to the same box-then-convert) is plausible and unmeasured. [unverified]
- O4 is a source-reading observation; no input I tried produces the divergent text.
- Native-kill direction of the durable resume test not obtained this round (see Observations); reference-kill
  direction obtained.
- The whole suite was not run (integrator's step). No live provider, no paid API, no network to model providers.
- `probes/recompute_stats.py`, `identity_check.py`, `two_roots.py`, `common.py`, `core_parity.py`, `sweeps.py`,
  `durable_probe.py`, `fastpath_edge.py` are my earlier round's probes copied with a docstring line (and, in
  `common.py`, the scratch path) changed; `fastpath_edge.py` (hand build) was copied for completeness but **not run**
  this round, since the shipped path now compiles the programs. `nesting_shipped.py`, `rustvec_probe.py`,
  `foreign_budget_probe.py` are new this round. `recompute_stats.py` contains the literal `"/Users/"` as a
  no-home-path check pattern, not a path.
- `core_parity.py` writes its generated `nest*.prm` programs into `probes/programs/` (my directory), as last round.
- Disk free: 10 GiB at start, 6.8 GiB at the lowest point observed (other lanes' test temp dirs included), scratch
  `/private/tmp/bench_scrutiny_r2_iter1_revalidation_r1/` 1.5 GiB left in place.

## Shared record snippets

For the integrator; this lane did not edit the shared records.

**`language/VALIDATION.md`, 2026-10-29 round 3, validator row:**

| bench_scrutiny_r2_iter1_revalidation_r1 (revalidation of native_perf_r1 repair 1) | `validation/bench_scrutiny_r2_iter1_revalidation_r1/report.md` | **P1, P2, O1 closed** on shipped-compile binaries: nest127 `list_get`/`list_concat` with scalars at depth 129 → `E_VALUE_LIMIT` identical on both engines (72/72 edge cases over I64/Text/Bool leaves, each equal to the reference-rule expectation); type nesting 127 and 128 compile, no `vec!`/`recursion_limit` in any generated program, source nesting to the parser bound compiles (D13 closed); `E_BUDGET` texts identical on the derive path (`--max-calls` 3/1/0) and the foreign path (`--max-calls 0`, python-transport registry). VAL-C-PARITY **PASS** (161/161 core, 1 183/1 188 sweeps — 5 documented CLI shapes, 23/24 durable — 1 documented T7 lock code name, 34/34 rust_vec sites, 3/3 foreign; 59 native + 34 core + 57 bench/repro tests OK on 3.11, lane list 141/141 on 3.15.2); VAL-F-REPRO **PASS** (two fresh rival roots: four binaries `b584bcd3…`/`9f872693…`/`778cde61…`/`e5a6cbe7…`, wheel `767feeee…`, sdist `34309b50…` identical); VAL-C-BENCH **FAIL** (honest: **4.121x [4.080, 4.157]** vs the unratified 1.25x; 183/183 recomputation; identities current 39/39; movement from 4.047 not isolated from load). No new product defect. |

**`BUGS_AND_ITERATIONS.md` (root), 2026-10-29:** "bench_scrutiny_r2_iter1_revalidation_r1 — P1 (fast-path depth guard),
P2 (no `vec!` in generated Rust, D13) and O1 (`E_BUDGET` texts, derive and foreign) verified closed on the current tree
through the shipped `compile`; VAL-C-PARITY and VAL-F-REPRO PASS; VAL-C-BENCH FAIL by owner decision at 4.121x.
Observation O4 (low, unverified as reachable): reference foreign-path output-budget text `Durable output budget
exhausted` (`general_runtime.py:312`) vs the native's single `Durable run output budget exhausted`; both engines answer
`E_EFFECT_UNCERTAIN` identically at `--max-output-bytes 1`, so no divergent output was produced."

**`ops/RESUME.md`, 2026-10-29 round 3 paragraph:** "Revalidation of native_perf repair 1: all three defects closed,
identities current, REPRO green, parity green; the benchmark stands at 4.121x [4.080, 4.157] against the unratified
1.25x (FAIL by owner decision). Remaining open lows are pre-existing and documented (T7 lock code name, argparse argument
shapes); O4 noted. Any later `native_src` or emitter edit re-stales `benchmarks/report.*`: rerun
`run.py --fresh-root-targets --publish` last."

## Work log

- 12:26 Created this directory and the scratch directory. Read the repair receipt, my earlier report, AGENTS.md, owner
  decisions, validation guide, the three contracts, the evaluation protocol. Computed the delta of the lane diff against
  the patches saved during the earlier validation (`/private/tmp/bench_scrutiny_r2_iter1/diff-*.patch`): value.rs delta is
  exactly the `depth < 128 &&` guard plus doc comment; durable.rs delta is `reserve(..., exhausted: &'static str)` with
  the two call-site texts; native_backend.py delta is `rust_vec` replacing six `vec!` sites. No other product file moved.
- 12:27 Launched the lane tests on 3.11 (`discover -p 'test_native_*.py'` → 59 OK; `test_general_core` → 34 OK).
- 12:28 `recompute_stats.py` over `reports/native_perf_r1_iter1_repair_1/protocol-run` + `benchmarks/`: 183 ok, 0 problems; published report.json == evidence copy.
- 12:29 `two_roots.py` (fresh targets, root-a under rival env): 4/4 binaries equal across roots and equal the pins; wheel `767feeee…`, sdist `34309b50…` identical. First launch of the baseline rebuild and tree compile used a relative log path inside a `cd` subshell and did not run (no file written anywhere); relaunched with absolute paths.
- 12:31 Four workloads compiled from the current tree with `--emit-rust` (shared target); baselines rebuilt in a fresh target (3.65 s, cached deps); `identity_check.py` 39/39; emitted sources hash to the published `generated_source_sha256` 4/4 and contain no `vec!`/`recursion_limit`/`unsafe`/`wrapping_`/`as i64`.
- 12:30–12:33 `core_parity.py` 161/161, `sweeps.py` 1 183/1 188 (5 documented CLI shapes), `durable_probe.py` 23/24 (1 documented T7), `nesting_shipped.py` 72/72 (+72/72 vs my expectation), `rustvec_probe.py` 34/34.
- 12:35 Read the reference and native budget texts (`general_runtime.py:296/312/339/362`, `durable.rs:596/622/686`); noted O4; `foreign_budget_probe.py` 3/3 equal (foreign `--max-calls 0` text identical; `--max-output-bytes 1` → identical `E_EFFECT_UNCERTAIN`).
- 12:36 Launched the receipt's ten-file lane list on 3.15.2 (Ran 141, OK, 226.8 s) and `test_compile_hardening`+`test_reproducibility`+`test_benchmarks` on 3.11 (Ran 57, OK, 190.6 s).
- 12:4x Home paths in saved results/logs replaced with `~`; report completed. Disk free at the end: see below.
disk free: 8.3Gi
