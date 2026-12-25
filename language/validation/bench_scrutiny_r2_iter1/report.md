# Independent validation: lane `bench_scrutiny_r2_iter1` (VAL-C-BENCH, VAL-C-PARITY, VAL-F-REPRO)

Validator: Claude (Fable 5.1), round 3 of the night session, 2026-10-29 (11:3x–12:0x local). Read-only on the product;
this directory (`language/validation/bench_scrutiny_r2_iter1/`) and `/private/tmp/bench_scrutiny_r2_iter1/` are the only
places written. Written early and extended while the work proceeded; the work log at the end is chronological.

Subject (claims, not evidence): `reports/native_perf_r1_iter1.md` + `reports/native_perf_r1_iter1/`, the published
`benchmarks/report.md` / `report.json` (generated 2026-10-29T09:28:47Z), `design/native-performance.md`, and
`git diff 510e7db -- language/primordial/native_src language/primordial/native_backend.py language/tests` (1 262 diff
lines, all read). Starting tree: HEAD 510e7db plus the native_perf lane's uncommitted work (10 modified files; untracked
receipt, design record, `tests/test_native_perf.py`, five `*_revalidation_r3` validation directories). The computed task
text said "the working tree is clean at the start of this round"; it was not (the lane under validation is uncommitted),
which is the expected state for validating it.

Toolchain: `~/.local/bin/python3.11` (3.11.17), `.venv/bin/python` (3.15.1), cargo/rustc 1.99.1 Homebrew, shared
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` for product builds; my own fresh Cargo
targets under `/private/tmp/bench_scrutiny_r2_iter1/`. Disk free at the end: 11 GiB. Scratch left in place (2.3 GiB).

## Verdict in one line

Published benchmark **4.047x [4.016, 4.080]** compute geomean (from 13.396x) is reproduced to the sample, its pinned
identities are what the current tree builds (39/39 + two fresh roots 4/4) and the gate is an honest FAIL against the
unratified 1.25x (not a product defect); reproducibility holds (wheel, sdist, four binaries identical across two rival
roots); **parity fails on one real semantic divergence introduced by optimization O2**: the new `scalar_list_valid` fast
path in `native_src/src/value.rs:312-352` skips the `depth > 128` check for scalar elements at runtime value depth 129,
so a `list_get`/`list_concat` result that the reference (and the HEAD runtime) refuse with `E_VALUE_LIMIT "Runtime value
nesting exceeds128"` completes on the current runtime. It is reachable only once rustc's `vec!` recursion limit (open
D13) is lifted, and the same lane moved that limit one level lower (programs with type nesting 127 that compiled at HEAD
are now `E_NATIVE_BUILD`). Everything else probed — 153 + 153 adversarial cases, 1 183 fuel/depth-sweep runs, 20
durable store comparisons including cross-engine pause/resume and SIGKILL mid-run — agrees to the byte after one
documented normalization.

## Per-target verdicts

| Target | Verdict | Basis (all independently exercised this session) |
|---|---|---|
| **VAL-C-BENCH** | **FAIL** (honest, as the owner directed: 4.047x > 1.25x; every compute case > 2x). Protocol: every clause I can check **PASS**; identities **current** (first time in four rounds) | Published `report.json`/`report.md` byte-identical to `reports/native_perf_r1_iter1/protocol-run/` (`4c01c6f7…` / `a23b7b52…`). `probes/recompute_stats.py`: 183 checks ok, 0 problems — 30/30 input hashes, 30/30 goldens equal my own implementation, goldens verified before any timed run (samples.jsonl rows 0–81 are `verify`, 82–817 timed), 20 measured + 3 warm-up pairs per case strictly alternating, every run ok/under budget/with a timing line, every summary statistic, all 80 paired bootstrap intervals and 4 geometric means reproduced (seed 26026, 1000 resamples; an independent 4000-resample bootstrap with another RNG method within ±3% of the point on 9/9 compute cases), failures list empty, the 12 non-zero exits are exactly the 4 overflow edge cases × 3 engines in the untimed verify phase, gate names the geomean and lists all nine compute cases above 2x, `parity_claimed false`, 1.25x "provisional and unratified", load disclosed (7.3 → 4.0). `probes/identity_check.py` on the CURRENT tree: 39/39 equal (four binaries, IR, closure and generated-source hashes, `runtime_sources_sha256` `f2824fec…`, toolchain; baselines rebuilt in my fresh target 4/4, sources/lock/toml 7/7). Two clean roots with fresh targets (`probes/two_roots.py`, root-a under rival `RUSTFLAGS`/`CARGO_INCREMENTAL`): 4/4 agree and equal the pins. No `native_src`/`native_backend.py` file newer than `report.json`. Generated Rust of the four workloads read: checked ops via `execution::binary(BinOp::…)` (ints: Add 2, Sub 2, Div 1, Eq 2, 1 `index`; lists: Add 3, Sub 5, Mul 1, Rem 1, Div 2, Eq 4, Ne 1, 2 `index`; text and durable likewise), no `as i64`/`wrapping_`/`unsafe`/precomputed answers; baselines use `checked_add/mul/sub` and a checked `count()`. Rust baselines, inputs, goldens, `run.py`, `report.py`, `goldens.py`, workloads unchanged vs the HEAD report (binaries, sources, lock, inputs, goldens all equal). Movement vs the previously published value (boundary repair 3, HEAD 510e7db): compute **13.396 [13.289, 13.510] → 4.047 [4.016, 4.080]**, kernel 173.7 → 25.4, durable 2.934 → 2.293; per case ints 2.55/6.08/18.9 → 2.07/2.38/3.61, lists 3.35/12.1/44.2 → 2.25/3.22/7.27, text 13.3/38.8/51.5 → 3.88/7.93/10.10, durable 1.19/1.99/10.7 → 1.10/1.54/7.11. The gate FAIL is the owner's standing decision, **not a product defect**. |
| **VAL-C-PARITY** | **FAIL** — one semantic divergence (P1, high, introduced by the lane) and one acceptance regression (P2, medium, widens open D13); all other 1 500+ probed behaviours agree | Lane tests on 3.11.17: all `tests/test_native_*.py` + `test_general_core.py` **89/89** (`logs/tests-native-py3.11.log` 87 ok + my loader error, `logs/tests-transport-integration-py3.11.log` 2 ok); `test_native_perf`+`execution`+`general_ir`+`durable` on 3.15.1 **38/38**. My adversarial corpus, every case run on both engines through the real CLI / compiled binary and compared after one normalization (keys sorted; `diagnostic.source` set aside: `primordial-source://<closure>/<file>` on the binary vs the file path on the reference, by design): `probes/core_parity.py` **153/153 equal, twice** (I64 boundaries, truncated `/` and `%` on all sign combinations, `MIN / -1`, `MIN % -1`, `-MIN`, division by zero, list bounds incl. `MIN`/`MAX`/2^62 indices and `list_get`, nested lists, 10 malformed host numbers, 22 non-ASCII text orderings/separators (U+FFFF vs U+10000, NFC vs NFD, NUL, bidi, overlapping separators, control chars, U+10FFFF), 19 `parse_i64` shapes, `i64_text` at MIN/MAX, 12 host-input encodings (invalid/overlong UTF-8, lone surrogates, BOM, UTF-16, raw NUL, truncated, empty), 22 exact-edge limit cases (16 Mi scalars / 16 MiB bytes through `text_concat`, `text_join` with mixed 1- and 2-byte scalars, 999 999 / 1 000 000 separators, 999 999 / 1 000 000 / 1 000 001-element lists), value nesting 120/125/126); `probes/sweeps.py` **1 183/1 188**: every `--fuel` 1..152 (deep::mixed) and 1..504 (lists workload) stops both engines at the same node (74 distinct stop spans), `--depth-limit` 1..256 × {n = d-3 complete, n = d-2 `E_RECURSION`} 509/509, default depth at n = 253/254/1000; the 5 unequal are CLI argument shapes outside the lane's diff (below). `probes/durable_probe.py` (run 2) 20/26: durable workload at 10 and 100 events into fresh stores, same lock and run id — `store-info` `logical_sha256` and a full dump of all 11 tables identical (`42c8d9bd…`, `3e825443…`); replay of a complete run identical and row-count-stable; checkpoint pause/resume in four engine orders (nat→nat, ref→ref, nat→ref, ref→nat) → one paused output, one final output, one paused-store hash `fd865150…` and one final-store hash `c89ff862…`; SIGKILL of the binary at 103 events then resume on native and on reference → both equal the clean 500-event stores; SIGKILL of the reference at 121 events (inside a `derive`, intent reserved, no receipt) → both engines refuse identically with `E_EFFECT_UNCERTAIN` and leave identical stores `d35d12b5…` (by design: unknown outcomes block retry); `--max-calls` 3/1/0 → same code `E_BUDGET` and identical stores; 7 grant refusals identical with no store created (or identical stores where the refusal is scoped); `E_LOCK_REQUIRED` and `E_LOCK_INVALID` identical, no store. The 6 "unequal" in that run are 3 × a pre-existing `E_BUDGET` message text difference, 1 × the documented T7 lock code-name difference, and 2 × my criterion expecting completion where both engines correctly refused `E_EFFECT_UNCERTAIN` identically (stores equal). **P1**: `probes/fastpath_edge.py` — the current runtime built by hand (only `#![recursion_limit = "1024"]` prepended to the emitter's own output, `native_src` byte-identical, runtime hash `f2824fec…`) returns `complete` for `list_get<R>([r],0)` and `list_concat<R>([r],[r])` where `r.xs` is a 127-deep list with scalars at depth 129; the reference and the **HEAD-tree binary** (`git archive 510e7db`, fresh target) both answer `E_VALUE_LIMIT "Runtime value nesting exceeds128"` at the same span. 2 of 16 edge cases diverge, exactly the two with scalars at depth 129 under the fast path; `empty-innermost` variants and depth 126 agree. |
| **VAL-F-REPRO** | **PASS** | `probes/two_roots.py`: two clean copies of `language/` (run.py's ignore set), each with its own empty Cargo target; root-a built under `RUSTFLAGS=--cap-lints=warn` and `CARGO_INCREMENTAL=1` (both reported in `cleared_environment`), root-b clean: ints `ba70196d…`, lists `6fbdb9f7…`, text `58e3cfb9…`, durable `21155176…` identical across roots and equal to the published pins and the shared-target build; wheel `primordial_language-0.1.0-py3-none-any.whl` `73af35b6…` and normalized sdist `primordial_language-0.1.0.tar.gz` `211a23f0…` identical across roots (receipt and on-disk hashes agree; the earlier r3 wheel `6f270f1f…` differs because the tree's `native_src` changed, as it must). Rust baselines rebuilt in a fresh target hash to the published four. `test_reproducibility` 6 + `test_compile_hardening` 22 + `test_benchmarks` 29 = **57/57** on 3.11 (`logs/tests-bench-repro-py3.11.log`). D11 (`CARGO_INCREMENTAL` family) stays closed: root-a's `CARGO_INCREMENTAL=1` did not move any hash. Tamper/missing-dependency rejection not re-probed this round (covered by `test_reproducibility` 6/6 and compile_hardening_revalidation_r3). |

## Defects found this round

| # | Severity | product_defect | What | Evidence | Fix shape (for the implementer; not applied) |
|---|---|---|---|---|---|
| **P1** | **high** | **true** | **Semantic divergence from O2** (`value.rs` `scalar_list_valid`, lines 312–329, used at line 350): the success-only fast path returns `Ok` for a list of scalars without visiting the elements, so the recursion's `if depth > 128` (line 334) is never evaluated for elements at depth 129. Reference `validate_value` (`general/evaluator.py:45`) and the HEAD native runtime refuse. Observable through `list_get`/`list_concat` results (intrinsic results are validated from depth 0) wrapping a record whose field is a 127-deep list; also through host input decoding? no — `from_json` keeps its own depth check (not probed beyond 126/127: input of the same value is accepted by both engines at depth 128). Currently masked by D13 (the shipped `compile` cannot build such a program), so no shipped binary exhibits it today; it becomes live the moment D13 is fixed, and it is a correctness rule of the runtime regardless. | `results/fastpath_edge.json`: `edge-nest127-scalars-main` REF exit 1 `E_VALUE_LIMIT` line 3 col 51 / NAT exit 0 `complete`; `edge-nest127-scalars-cat` REF `E_VALUE_LIMIT` line 4 col 47 / NAT `complete`; 14/16 other edge cases equal. `logs/head-tree-nest127-run.log`: HEAD binary `8a957852…` → `E_VALUE_LIMIT` on both entries. Hand build: `logs/fastpath-edge.log`, binary `ad705cd2…`, `native_src` runtime hash `f2824fec…` = published. Program `probes/programs/nest127.prm`, input `/private/tmp/bench_scrutiny_r2_iter1/parity/inputs/nest127-scalars.json`. | Take the fast path only when the elements' depth is within the bound (`depth + 1 <= 128`, i.e. guard with `depth < 128`), or check `depth + 1 > 128` before it; add a parity test with scalars at depth 129 (a 127-deep field inside `list_get`), which needs D13 fixed or a hand-built fixture. |
| **P2** | medium | true | **Native code-generation bound regressed by one level** (widens open D13): the static `TYPES`/`TYPE_ARGS` tables (`native_backend.py:400-401`) wrap every type expression in one more `vec![…]`, so a program with a record field of type nesting 127 (checker bound 128) that **compiled at HEAD** is now refused with `E_NATIVE_BUILD` "recursion limit reached while expanding `vec!`" (nest127 and nest128; nest126 still compiles). Honest refusal, nothing written; the reference runs the program. | `logs/nest127-current-compile.log` (rustc text), `results/core_parity.json` notes `nest127_compile`/`nest128_compile` `E_NATIVE_BUILD`, `nest129_check` `E_LIMIT "Type nesting exceeds 128"`; `logs/head-tree-nest-compile.log`: HEAD tree compiles nest126 **and nest127** (`status: compiled`). | Same fix family as D13: emit `#![recursion_limit = "512"]` in the generated crate (moves every binary hash) or render types without nested macros; document the native codegen bound. |

Observed, pre-existing, outside this lane's diff (recorded so nothing is hidden; each is low):

| # | What | Where it already stands |
|---|---|---|
| O1 | `E_BUDGET` message text differs: reference "Durable run model-call budget exhausted" (`general_runtime.py:339`), native "Durable run external-call budget exhausted" (`durable.rs:583`, unchanged since HEAD). Codes equal, stores byte-identical. | Not in any report I found as this exact text (VALIDATION.md r2 notes "run-id/budget order remain"). product_defect true, low: one-line text alignment. |
| O2 | Another program's lockfile: reference `E_LOCK_ENTRY` "Lockfile was created for entry pause.prm, not durable.prm", native `E_LOCK_MISMATCH` "Closure hash differs from lock" (`lock.rs:88`). Both refuse, no store. | Documented as the T7 "code-name difference" in `validation/durable_policy_revalidation_r2` (VAL-F-LOCK PASS with 5 marks). Open, low. |
| O3 | CLI argument shapes: `--depth-limit ten`, `--fuel NaN`, `--fuel 1.5` → argparse exit 2 with usage on the reference vs `E_BUDGET` JSON on the binary; `--fuel -5` message "Positive fuel and depth1..256 required" vs "Nonnegative integer budgets required"; duplicate `--depth-limit` last-wins (argparse) vs `E_ARGUMENT "Duplicate option"`. | Documented in VALIDATION.md (VAL-E-REPLAY: "argparse rc 2, NaN … remain"). Open, low; `cli.rs`/`__main__.py` untouched by this lane. |

## Protocol clauses (ops/evaluation-protocol.md) against the published run

| Clause | Finding | Verdict |
|---|---|---|
| Pinned candidate source/lock/compiler/binary hashes and reference hashes in the receipt | `report.json` candidates: toolchain, `runtime_sources_sha256`, per-workload ir/closure/generated-source/binary hashes by root, baseline rustc flags, Cargo.lock/toml and source hashes | PASS |
| Independently calculated goldens primary; reference agreement supplemental | `goldens.json` computed before runs; my own implementations (ints/lists/text/durable) equal 30/30; reference run on 22 cases as supplemental | PASS |
| Every workload/input exact; missing/timed-out/wrong fails the case; nothing discarded | 30/30 valid, `failures: []`, 818 samples, 0 timeouts, 0 over-RSS, the 12 exit-1 runs are the overflow edge cases whose golden is the error | PASS |
| Benchmarks/reference protected from optimization edits | `git diff 510e7db -- language/benchmarks` touches only `report.json`/`report.md`; `run.py`, `report.py`, `goldens.py`, workloads, baselines unchanged; no test modified (only `test_native_perf.py` added) | PASS |
| Four families 1k/10k/100k and 10/100/1000; seed 26026; empty/negative/overflow cases outside timing | sizes exact; seed 26026; 14 untimed edge cases | PASS |
| Baselines: identical algorithms and checked arithmetic | read `ints.rs`, `lists.rs`, `text.rs`, `common.rs` (`checked_add`, checked `count`), `durable.rs` grep (SHA-256 artifacts, `BEGIN IMMEDIATE`, `synchronous=FULL`); unchanged since HEAD | PASS |
| Pinned rustc, edition, -O; flags and dependencies recorded | rustc 1.99.1, edition 2021, `-C opt-level=3`, no overflow-checks flag; 36 dependencies listed | PASS |
| Two clean build roots verify candidate identity | checkout + root-a + root-b, fresh targets, 3/3 per workload in the report; **my own** two roots 4/4 equal the pins | PASS |
| Fresh process; alternate order; 3 warm-ups then 20 measured pairs | every case: pairs 0–2 warm-up, 3–22 measured, order alternates by pair parity | PASS |
| Startup-only cost separately; full-process and kernel CPU/wall; peak RSS; p50/p95; all samples; mean/variance; 95% paired bootstrap 1000/seed 26026 | all present; recomputed 183/183 | PASS |
| Cache policy; fresh DB per durable run; 60 s timeout; 512 MiB budget with enforcement limitation stated | configuration + 9 limitations | PASS |
| Do not aggregate failed cases; geomean over valid compute cases beside each ratio; durable separate | 9 compute ids, 3 durable, geomeans reproduced | PASS |
| >5% with interval excluding 1 provisional; 1.25x provisional; no speed claim | classification per case; `report.md:5` wording; `parity_claimed false`; gate FAIL stated with reasons | PASS |
| Model/network wait never counted | offline extractive stub; stated | PASS |
| Profile before optimization; retain rejected hypotheses | `profiles/base-*` (10:47) precede `measurements/o1-*` (10:53); receipt retains the wrong first golden check and the mis-predicted O4 gain | PASS (not re-profiled by me) |
| Published identities equal what the CURRENT tree builds | shared target 4/4 binaries + `runtime_sources_sha256`; fresh roots 4/4; no later `native_src` edit | PASS |

## Earlier defects: closed or open

| Earlier finding | Claimed | My check | Status |
|---|---|---|---|
| Stale published identities (4th occurrence, `boundary_revalidation_r3`: HEAD tree built `bcc18599…` ≠ pinned `42e7cc52…`) | perf receipt: rerun taken last, no later native edit | current tree → `ba70196d…`/`6fbdb9f7…`/`58e3cfb9…`/`21155176…` = pins; runtime hash `f2824fec…` = pin; `find -newer report.json` empty for native sources | **CLOSED** (for this tree state; any later `native_src` edit re-stales it) |
| VAL-C-BENCH gate FAIL, 13.40x vs 1.25x | 4.047x, still FAIL | reproduced 4.047 [4.016, 4.080]; owner decision stands | **OPEN by owner decision**, not a product defect |
| D11 REPRO (`CARGO_INCREMENTAL` family moved the binary) | closed in compile_hardening repair 3; PASS in `compile_hardening_revalidation_r3` | root-a `CARGO_INCREMENTAL=1` + `RUSTFLAGS` cleared and hash-neutral; 4/4 + wheel + sdist identical | **CLOSED** (re-confirmed) |
| D13 native codegen limit at type-argument depth 127–128 (`compile_hardening_revalidation_r3`, low–medium, open) | not addressed by the perf lane | still `E_NATIVE_BUILD`; now also for a record field of nesting 127 that HEAD compiled (P2) | **OPEN, widened by one level** |
| T7 lock code-name difference (`durable_policy_revalidation_r2`) | documented | reproduced (`E_LOCK_ENTRY` vs `E_LOCK_MISMATCH`) | **OPEN** (low, documented) |
| argparse rc 2 / NaN argument shapes (VAL-E-REPLAY r2) | documented | reproduced (O3) | **OPEN** (low, documented) |
| VAL-C-PARITY "no round-2 claim"; `native_revalidation_r1` is the last record | this lane adds `test_native_perf` (5) and claims journal rows identical | 89/89 lane tests; my corpus agrees except P1 | **FAIL this round** on P1 |
| 16 MiB host input, `E_LOCK_REQUIRED`, `E_STORE_SEMANTICS` (round-2 PASSes) | unchanged by the lane | `E_LOCK_REQUIRED` no-store on both engines re-seen; input bound not re-probed (protocol inputs < 16 MiB) | unchanged |

## Limits

- I did not re-time any protocol case; the published samples were recomputed, not re-measured. The machine carried other
  agents' load during my session and the published run (loads 7.3 → 4.0 disclosed in the report).
- The P1 divergence was demonstrated on a hand-built binary (emitter output + one prepended attribute, product sources
  untouched) because the shipped `compile` path refuses the program (D13/P2). No binary produced by `primordial compile`
  from this tree exhibits P1 today; the runtime logic is nevertheless wrong at the edge and the HEAD runtime was right.
- Address-string parity (O1 in the receipt) is covered indirectly: identical `g_events` address columns in every store
  comparison (durable workload at 10/100 events, pause program, kills, budgets) and by `test_native_perf`; I did not
  construct a program with a repeated call site in one activation (the language has no loops, so `n` is 0 everywhere I
  looked).
- `from_json` host-input decoding at depth 129 was not probed (the checker's type bound 128 keeps inputs at ≤128 and
  `from_json` keeps its own depth check); only intrinsic-result validation was shown divergent.
- Reference SIGKILL landed inside a `derive` (uncertain intent); a reference kill between operations was not obtained in
  the two attempts recorded, so "reference killed between ops → native resumes to completion" rests on the native-kill
  direction plus the four-order checkpoint test.
- `durable_probe.py` run 1 (`results/durable_run1.json`) used a criterion that counted two absent stores as unequal and
  reference kill delays that were too long; run 2 fixed both. Run 1 is retained; its substantive outcomes are the same.
- `core_parity.py` and `fastpath_edge.py` run 1 used `"$type": "R"` instead of `nest127::R`, so their nesting cases
  compared only an identical input refusal; both were rerun with the qualified name (run 1 files retained).
- Python 3.15 ran only a 38-test native subset; the full lane list on 3.15 is the receipt's claim (137/137), not mine.
- The whole suite was not run (integrator's step). No live provider, no paid API, no network to model providers.
- `probes/recompute_stats.py` and `probes/identity_check.py` are the boundary_revalidation_r3 validator's probes copied
  with a one-line docstring change; their logic was read before use. All other probes are mine.
- `recompute_stats.py` contains the literal string `"/Users/"` as a no-home-path check pattern, not a path.

## Shared record snippets

For the integrator; this lane did not edit the shared records.

**`language/VALIDATION.md`, 2026-10-29 round 3, validator row:**

| bench_scrutiny_r2_iter1 (validator of native_perf_r1 iteration 1) | `validation/bench_scrutiny_r2_iter1/report.md` | VAL-C-BENCH **FAIL** (honest: 4.047x [4.016, 4.080] vs the unratified 1.25x; all protocol clauses PASS; 183/183 recomputation; identities **current** for the first time in four rounds: current tree and two fresh rival roots build the pinned `ba70196d…`/`6fbdb9f7…`/`58e3cfb9…`/`21155176…`, runtime `f2824fec…`); VAL-F-REPRO **PASS** (wheel `73af35b6…`, sdist `211a23f0…`, four binaries identical across two roots, D11 stays closed); VAL-C-PARITY **FAIL** on **P1 (high)**: the O2 `scalar_list_valid` fast path (`value.rs:312-352`) skips the depth-129 check for scalar elements, so `list_get`/`list_concat` results with scalars at runtime depth 129 complete on the native runtime where the reference and the HEAD runtime refuse `E_VALUE_LIMIT "Runtime value nesting exceeds128"` (hand-built binary, product sources untouched); **P2 (medium)**: the static `TYPES`/`TYPE_ARGS` tables consume one `vec!` nesting level, so type nesting 127 that compiled at HEAD is now `E_NATIVE_BUILD` (D13 widened). Everything else agrees: 89/89 lane tests on 3.11, 38/38 subset on 3.15, 306 adversarial cases, 1 183/1 188 fuel/depth-sweep runs (5 documented CLI shapes), 20 durable store comparisons incl. cross-engine pause/resume and SIGKILL mid-run. |

**`BUGS_AND_ITERATIONS.md` (root), 2026-10-29:** "bench_scrutiny_r2_iter1 — P1 (high, open, product_defect): native
`value::validate` fast path for scalar-element lists (native_perf_r1 O2) returns Ok without the `depth > 128` check for
the elements; divergent from the reference at runtime value depth 129 (`list_get<R>([r],0)` with a 127-deep record field
→ native `complete`, reference and HEAD native `E_VALUE_LIMIT`). Masked today by D13. Fix: guard the fast path with
`depth < 128`; add a parity test. P2 (medium, open): static type tables add one `vec!` level, native codegen bound now
126 (was 127 at HEAD) against the checker's 128 (D13 widened). Pre-existing lows observed: `E_BUDGET` message text
differs between engines (`model-call` vs `external-call`), T7 lock code-name difference, argparse argument shapes."

**`ops/RESUME.md`, 2026-10-29 round 3 paragraph:** "The bench scrutiny of native_perf_r1 iteration 1 found the published
4.047x run complete and its identities current, REPRO green, and one real parity defect (P1) in the O2 validation fast
path at value depth 129 plus a one-level regression of the native codegen bound (P2, D13 widened). Repair both before
the next protocol run; the P1 fix is in `native_src` and re-stales `benchmarks/report.*`, so rerun
`run.py --fresh-root-targets --publish` last."

## Work log

- 11:4x Read AGENTS.md, owner decisions, VALIDATION.md/RESUME.md 2026-10-29, validation guide + CDE checklist, the three contracts, evaluation protocol, the receipt, the design record, the published report, the lane diff (1 262 diff lines read in full: value.rs, execution.rs, codec.rs, durable.rs, artifacts.rs, diagnostic.rs, ir.rs, native_backend.py).
- Tree state at start: `git status` shows the perf lane's 10 modified files + untracked receipt/design/test/validation dirs (NOT a clean tree; the lane's work is uncommitted, as expected for validation of it). No `native_src`/`native_backend.py` file is newer than `benchmarks/report.json` (`find -newer`: only `report.md`, written after the json by `--publish`).
- Native test files + `test_general_core` on 3.11.17: `logs/tests-native-py3.11.log` Ran 88, 87 ok + 1 loader error (my invocation: `test_native_transport_integration` imports its sibling by module name); rerun via discovery `logs/tests-transport-integration-py3.11.log` Ran 2, OK. Total 89/89.
- Current tree compiles the four workloads (shared target) to the published binary hashes; `probes/identity_check.py` (copied from boundary_revalidation_r3, docstring only) → 39/39 equal (`results/identity_check_shared_target.json`); baselines rebuilt in `/private/tmp/bench_scrutiny_r2_iter1/baseline-target` hash to the published four (`logs/baseline-build.log`).
- `probes/recompute_stats.py` (copied, docstring only) over `reports/native_perf_r1_iter1/protocol-run` + `benchmarks/`: 183 ok, PROBLEMS 0 (`logs/recompute-stats.log`); published report.json/md byte-identical to the evidence copy (sha256 4c01c6f7… / a23b7b52…).
- `probes/two_roots.py`: two clean copies, fresh Cargo targets, root-a under rival `RUSTFLAGS`/`CARGO_INCREMENTAL`: 4/4 workload binaries agree across roots and equal the published pins; wheel `73af35b6…` and sdist `211a23f0…` identical across roots (`results/two_roots.json`, `logs/two-roots.log`).
- Launched `probes/core_parity.py`, `probes/sweeps.py`, `probes/durable_probe.py` (results under `results/`, logs under `logs/`).
- Core parity run 1: 153/153 equal (`results/core_parity_run1.json`); nest127/nest128 `E_NATIVE_BUILD`, nest129 `E_LIMIT` at `check`.
- Sweeps: 1 188 runs, 1 183 equal; fuel sweep deep::mixed 1..152 and lists 1..504 all equal (74 distinct stop spans); depth 1..256 509/509; 5 unequal = CLI argument shapes (`results/sweeps.json`).
- Durable run 1 (`results/durable_run1.json`, criterion too strict for both-absent stores; reference kill delays too long) → patched and rerun: run 2 20/26 (`results/durable.json`), the 6 explained above.
- `git show 510e7db` of `durable.rs`/`lock.rs` and `general_runtime.py`/`lockfile.py`: O1/O2 texts predate the lane.
- `git archive 510e7db language` → `/private/tmp/bench_scrutiny_r2_iter1/head-tree`, fresh target: HEAD compiles nest126 and nest127 (`logs/head-tree-nest-compile.log`); current tree: nest127 `E_NATIVE_BUILD` rustc `vec!` recursion limit (`logs/nest127-current-compile.log`).
- `probes/fastpath_edge.py`: hand build of the emitter's nest127/nest126 output with `#![recursion_limit = "1024"]` against the current `native_src` (runtime hash `f2824fec…`); run 1 used the unqualified `$type` (retained), run 2 with `nest127::R`: 14/16 equal, **2 divergent** (`main`, `cat` with scalars at depth 129). HEAD-tree nest127 binary on the same inputs: `E_VALUE_LIMIT` (`logs/head-tree-nest127-run.log`).
- Core parity rerun with the qualified type: 153/153 equal (`results/core_parity.json`); `test_benchmarks`+`test_compile_hardening`+`test_reproducibility` 57/57 on 3.11; native subset 38/38 on 3.15.
- Home paths in saved results/logs replaced with `~`; `probes/common.py` derives its paths from `Path.home()`.
- 12:0x Report completed. Disk free 11 GiB. Scratch `/private/tmp/bench_scrutiny_r2_iter1/` (2.3 GiB) left in place.
