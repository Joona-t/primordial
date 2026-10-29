# Repair receipt: native_perf_r1, iteration 1, repair round 1 (2026-10-29)

Lane `native_perf_r1`, repair agent, round 3 of the night session. Branch `claude/primordial-language-continue`,
HEAD 510e7db plus the lane's uncommitted iteration-1 work. Subject: the three product defects the validator recorded in
`validation/bench_scrutiny_r2_iter1/report.md` (P1 high, P2 medium, O1 low). Written early and extended at each step;
an interruption leaves whatever is below complete. Scratch: `/private/tmp/native_perf_r1_repair_1/` (left in place).
Evidence copied into the repository: `reports/native_perf_r1_iter1_repair_1/`. Nothing here is a validator's verdict.

Ledger (CLAUDE.md §6): the Mac mini (`ashley-mini`) did not resolve from this machine at the start of the work, so the
`ledger.py open` check could not run; the entry is queued in `~/.claude/data/ledger-pending.jsonl` ("queued, not
recorded"). The open failures I know apply here and how they are avoided: stale published benchmark identities (the
protocol rerun with `--publish` is the last step after the last native edit), claims of tests that were not run (every
count below is from a log written in this session), home paths in saved text (replaced with `~`).

## Summary

Three defects reproduced through the real CLI and compiled binaries, three fixed at root cause, nothing weakened. **P1**
(high): `value::validate`'s scalar-list fast path is taken only while `depth < 128`, so scalars at runtime depth 129
behind `list_get` / `list_concat` are refused `E_VALUE_LIMIT "Runtime value nesting exceeds128"` at the reference's span;
the validator's 16 edge cases went from 14/16 to **16/16 equal** on binaries from the shipped `compile`. **P2** (medium):
the emitter renders every `Vec` without the `vec!` macro (`rust_vec`: `Vec::from([…])` / `Vec::new()`), so no macro
expansion counts against rustc's recursion limit and the native codegen bound is the checker's: type nesting 127 **and
128** compile (`E_NATIVE_BUILD` before; D13 closed, not just un-widened). **O1** (low): `durable.rs::reserve` takes the
caller's `E_BUDGET` text; the derive path now says `"Durable run model-call budget exhausted"` like the reference, verified
at `--max-calls 0` and `3`. Four new pins in `tests/test_native_perf.py`; the lane's test list plus the new file:
**141/141 OK on Python 3.11.17 and on 3.15.2**. The `value.rs`/`durable.rs` edits move the runtime hash (`f2824fec…` →
`89829b73…`) and the emitter change moves every generated source, so the frozen protocol was rerun with
`--fresh-root-targets --publish` as the last step (result in "Protocol rerun" below). VAL-C-BENCH remains an honest FAIL
against the unratified 1.25x by owner decision; this repair changes no performance mechanism. Unvalidated: every claim
here is the repair agent's.

### Protocol rerun (last step)

From `language/`: `PRIMORDIAL_CARGO_TARGET_DIR=… PYTHONPATH=. python3.11 benchmarks/run.py --out
reports/native_perf_r1_iter1_repair_1/protocol-run --scratch /private/tmp/native_perf_r1_repair_1/protocol-scratch
--fresh-root-targets --publish benchmarks` (12:15–12:23 local, 2026-10-29T10:15:17Z → 10:23:18Z; exit 0;
`protocol-load-before.txt` 6.73 5.82 4.39, `protocol-load-after.txt` 3.29 4.18 4.22; other agents were running on the
host throughout, disclosed in the report). Result (`benchmarks/report.md` / `report.json`, byte-identical to
`reports/native_perf_r1_iter1_repair_1/protocol-run/`, sha256 `a6f5b563…` / `3bb6e5e2…`): **30/30 cases valid, 0 failed,
818 samples**; identity agrees 3/3 (checkout, root-a, root-b with fresh targets) for all four workloads — ints
`b584bcd3e4a7…`, lists `9f87269307c3…`, text `778cde6181ac…`, durable `e5a6cbe7fe33…`; `runtime_sources_sha256`
`89829b73e25fb68568abb023534f18673dc5df81c197a5dedf020687cd1f084b` (the tree's); Rust baselines unchanged
(`62b804cf…`, `e4f7a788…`, `c9794a40…`, `31653022…`). Compute geometric-mean CPU ratio **4.121 [4.080, 4.157]**
(iteration 1 published 4.047 [4.016, 4.080]); measured-kernel 25.868 [25.419, 26.312] (was 25.417 [24.885, 25.897]);
durable 2.318 [2.305, 2.330] (was 2.293 [2.268, 2.321]). Per case: ints 2.12 / 2.39 / 3.60x, lists 2.22 / 3.37 / 7.59x,
text 3.95 / 8.17 / 10.21x. Gate **FAIL** (honest: 4.121 > 1.25x; every compute case > 2x), `parity_claimed false`. The
+1.8% movement of the compute point against iteration 1 (intervals meet at 4.080) is **not isolated**: the two runs had
different host loads and no A/B of `vec!` against `Vec::from([…])` under equal load was taken; both expand to the same
box-then-convert (`<[_]>::into_vec(Box::new([…]))`), and the runtime edits are a comparison in `validate` and a pointer
argument to `reserve`, so no mechanism points at a real change, but that is reasoning, not a measurement. No file under
`primordial/native_src` or `native_backend.py` is newer than `protocol-load-before.txt` (`find -newer`, empty).

## Reproduced

All three, through the real CLI and compiled binaries, before the corresponding edit. Toolchain: `~/.local/bin/python3.11`
(3.11.17), cargo/rustc 1.99.1, `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`.

- **P2** (before any edit): `PYTHONPATH=. python3.11 -m primordial compile
  validation/bench_scrutiny_r2_iter1/probes/programs/nest127.prm --json --output … --no-notices` → exit 1, `status
  error`, `E_NATIVE_BUILD`, rustc "recursion limit reached while expanding `vec!`" (0.7 s; `repro/p2-before-compile.log`).
- **O1** (before any edit): `benchmarks/workloads/durable.prm` compiled through `compile` (`repro/durable-before`), locked
  (`primordial lock … --output repro/durable.lock`, status `created`), then both engines run with the protocol's
  `durable-n10.json`, the same lock, run id `bench-run`, `benchmarks/workloads/capabilities.json` and `--max-calls 0` and
  `--max-calls 3` into fresh stores: reference `E_BUDGET "Durable run model-call budget exhausted"`, binary `E_BUDGET
  "Durable run external-call budget exhausted"`, exit 1 on both at both budgets (`repro/o1-before-mc{0,3}-{ref,nat}.json`).
  My first attempt passed the arguments as one unsplit zsh word (`$ARGS`), so both engines answered "unrecognized
  arguments" / `E_ARGUMENT`; retained as `repro/o1-before-unsplit-args-attempt.log` (the lane receipt records the same
  shell mistake in its step 4), rerun with a shell array.
- **P1** (after the P2 emitter fix, before the `value.rs` edit, so the binary came from the shipped `compile` path and the
  runtime hash was still the published `f2824fec…`): `probes/nesting_parity.py before-p1-fix` over nest127 and nest128 ×
  {scalars `[1, 2]`, empty innermost} × {plain, inner, main, cat}, `--inputs` with the qualified `nest127::R` type:
  **14/16 equal; unequal exactly `nest127-scalars-main` and `nest127-scalars-cat`** — reference exit 1 `E_VALUE_LIMIT
  "Runtime value nesting exceeds128"` line 3 col 51 / line 4 col 47, binary exit 0 `complete`. The eight nest128 cases
  agree (scalars at depth 129 are refused by the input validation on both engines, line/column of the entry; empty
  innermost: `plain`/`inner` complete, `main`/`cat` refused at 129 on both). `repro/p1-before-nesting-parity.{json,log}`.

## Fixed

All three, at the cause named by the validator, with no assertion, oracle, contract, limit or diagnostic code changed and
no new syntax or code. Diagnostic registry untouched (no new codes).

- **P1 — `primordial/native_src/src/value.rs`.** `validate` takes the `scalar_list_valid` fast path only while
  `depth < 128`: the elements sit at `depth + 1`, so at `depth == 128` the unchanged recursion refuses the first element
  with `E_VALUE_LIMIT "Runtime value nesting exceeds128"` at the same span as the reference (`general/evaluator.py:45`),
  and an empty list at that depth still passes on both engines (nothing to refuse). The fast path's doc comment states
  the condition. After the fix: `probes/nesting_parity.py after-fix` **16/16 equal** (`repro/p1-after-nesting-parity.*`),
  on binaries compiled through the shipped `compile` with the new runtime hash `89829b73e25f…`.
- **P2 — `primordial/native_backend.py`.** New helper `rust_vec(items)` renders every `Vec` as `Vec::from([…])` or
  `Vec::new()`; it replaces the six `vec!` sites (`rust_type`, inline type-argument lists in generic functions, list
  literals, union payloads, and the `TYPES` / `TYPE_ARGS` / `NAMES` static tables). The generated program carries no
  macro expansion that counts against rustc's recursion limit, so the native codegen bound is the checker's own: nest127
  **and nest128** (the checker's bound; D13 at HEAD already lost 128) now compile (`status compiled`,
  `repro/after-compile-nest12{7,8}.log`) and answer like the reference on all 16 edge cases; the 128-deep list literal
  in `test_native_perf.NestingBounds` compiles and evaluates to the reference's value. `#![recursion_limit]` was
  rejected as a fix: it keeps the dependency on a macro budget and would need an arithmetic argument about worst-case
  nesting (a 128-deep literal inside a generic call with a 128-deep inline type is about 256 expansions) that a later
  emitter change could silently break. `Vec::from([…])` is the same allocation shape as `vec!` (both box an array and
  convert), so this is not a performance change; the protocol rerun below measures it anyway.
- **O1 — `primordial/native_src/src/durable.rs`.** `reserve` takes the caller's `E_BUDGET` text (`&'static str`):
  the `derive` path passes `"Durable run model-call budget exhausted"` (reference `general_runtime.py:339`), the foreign
  path `"Durable external-call budget exhausted"` (reference `general_runtime.py:296`). After the fix both engines say
  `model-call` at `--max-calls 0` and `3` on the durable workload (`repro/o1-after-mc{0,3}-{ref,nat}.json`). The
  foreign path's text is aligned by reading both sources; it is not exercised here (no foreign registry in the lane's
  tests), stated as such.

New pins in `tests/test_native_perf.py` (4 tests, 2 classes): `NestingBounds` compiles one program with record fields at
type nesting 127 and 128 plus a 128-deep list literal (P2: compiles, generated source has no `vec!` and no
`recursion_limit`), runs scalars at depth 129 behind `list_get` / `list_concat` on the binary and the reference CLI and
requires the identical `E_VALUE_LIMIT` JSON (P1), and requires identical `complete` results for the in-bound shapes plus
identical refusal of a 128-deep field with scalars (depth 129 at input); `BudgetDiagnostics` runs a `remember` + `derive`
program on both engines under one verified lockfile with `--max-calls 0` and requires the identical `E_BUDGET` JSON (O1).
The tests' red state against the pre-fix product is shown by the probe runs above on the same inputs and engines
(`repro/p1-before-*`, `repro/o1-before-*`, `repro/p2-before-compile.log`), not by running the test file against the old
tree (the lane's pre-repair tree is uncommitted and `git checkout`/`stash` are out of bounds for this agent).

## Not fixed and why

- The validator's other pre-existing lows (O2 lock code-name difference `E_LOCK_ENTRY` vs `E_LOCK_MISMATCH`; O3 CLI
  argument shapes, argparse rc 2 vs `E_BUDGET`/`E_ARGUMENT` JSON) were not assigned to this repair and are outside the
  lane's files (`lock.rs`, `cli.rs`, `__main__.py`); unchanged, still open as documented.
- The reference's two budget texts (`Durable run model-call …` vs `Durable external-call …`) are themselves inconsistent
  with each other; unifying them would change the reference's wording (shared oracle) and was not asked; the native now
  mirrors each exactly.
- VAL-C-BENCH stays FAIL by owner decision (1.25x unratified); this repair changes no performance mechanism.

## Files Changed

- `primordial/native_src/src/value.rs:353`: fast-path guard `depth < 128 && scalar_list_valid(…)` and the doc comment
  above `scalar_list_valid`.
- `primordial/native_src/src/durable.rs:568,583,622,686`: `reserve(…, exhausted: &'static str)`,
  `fail("E_BUDGET", exhausted)`; the derive call site passes `"Durable run model-call budget exhausted"`, the foreign call
  site `"Durable external-call budget exhausted"`.
- `primordial/native_backend.py:219` `def rust_vec(items)`; rendered through it at lines 233 (`rust_type`), 293 (inline
  type arguments in generic functions), 320 (list literals), 375 (union payloads), 404–406 (`TYPES`, `TYPE_ARGS`, `NAMES`).
  `grep -c 'vec!'` over the file: only the helper's docstring mentions it.
- `tests/test_native_perf.py`: `NestingBounds` (3 tests), `BudgetDiagnostics` (1 test), helpers `deep_list`,
  `nested_value`, `comparable`.
- `design/native-performance.md`: "Repair 1" section (lane's design record).
- `reports/native_perf_r1_iter1_repair_1.md` (this receipt), `reports/native_perf_r1_iter1_repair_1/` (probe,
  reproduction evidence, test logs, protocol run).
- `benchmarks/report.md`, `benchmarks/report.json`: through `run.py --publish` only (see Verification).
- Not changed: any test assertion, the diagnostic registry, `general_runtime.py`, `general/evaluator.py`, workloads,
  baselines, goldens, `run.py`, the protocol, `Cargo.toml`/`Cargo.lock`, the shared records.

## Verification (exact commands and results; every count from a log written in this session)

Repository root unless noted; `PY311=~/.local/bin/python3.11` (3.11.17), `PY315=.venv/bin/python` (**3.15.2**; the task
text said 3.15.1), `TARGET=PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
`LEAN=PRIMORDIAL_LEAN=/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean`.

1. Reproductions before each fix and re-runs after: the "Reproduced" and "Fixed" sections; evidence under
   `reports/native_perf_r1_iter1_repair_1/repro/` (`binaries-sha256.txt` lists the five compiled binaries).
2. `cargo check --offline --locked --target-dir $TARGET_DIR` in `primordial/native_src` after the `value.rs` /
   `durable.rs` edits: `Finished dev profile` (0.7 s, dependencies cached); no `target/` left inside `native_src`.
3. The lane's nine test files plus `test_native_perf.py`, `$TARGET $LEAN PYTHONPATH=language $PY -m unittest
   language/tests/test_native_perf.py language/tests/test_native_execution.py language/tests/test_native_general_ir.py
   language/tests/test_native_durable.py language/tests/test_native_applications.py language/tests/test_native_build.py
   language/tests/test_compile_hardening.py language/tests/test_reproducibility.py language/tests/test_benchmarks.py
   language/tests/test_general_core.py -v`: **Ran 141 tests, OK on Python 3.11.17** (144.6 s,
   `tests/repair1-py3.11.log`) and **Ran 141 tests, OK on Python 3.15.2** (145.2 s, `tests/repair1-py3.15.log`). 141 =
   the lane's 137 + the 4 new pins (`NestingBounds` 3, `BudgetDiagnostics` 1).
4. Not run: the whole suite (`unittest discover`, the integrator's step), the live provider test, any paid API, any
   network call. `git` was used only for `status`, `log`, `diff`.
5. Protocol rerun, last step after the last native edit: see "Protocol rerun (last step)" under Summary.

## Shared record snippets

For the integrator; this repair did not edit the shared records.

**`language/VALIDATION.md`, 2026-10-29 round 3, repairs row:**

| native_perf_r1 repair 1 | `reports/native_perf_r1_iter1_repair_1.md` | P1 (high): `value::validate` scalar-list fast path guarded by `depth < 128`; validator's 16 nesting edge cases 14/16 → 16/16 equal on shipped-compile binaries. P2 (medium): emitter renders every `Vec` as `Vec::from([…])`/`Vec::new()` (`rust_vec`), no `vec!` in generated programs; type nesting 127 and 128 compile (D13 closed, codegen bound = checker bound). O1 (low): `durable.rs::reserve` takes the caller's `E_BUDGET` text, derive path says `model-call` like the reference. Four new pins in `test_native_perf` (`NestingBounds` 3, `BudgetDiagnostics` 1); lane list + new file **141/141 on 3.11.17 and 3.15.2**. Protocol rerun and republished last: compute geomean **4.121x [4.080, 4.157]** (iteration 1: 4.047 [4.016, 4.080]; movement not isolated, loads differed), kernel 25.87x [25.42, 26.31], durable 2.318x [2.305, 2.330], 30/30 valid, identity 3/3 on all four workloads, runtime `89829b73…`; VAL-C-BENCH still **FAIL** vs the unratified 1.25x. Unvalidated. |

**`language/VALIDATION.md`, VAL-C-BENCH verdict row (append to the "Open after r2" cell's tail):** "Repair 1 of
iteration 1 (`native_perf_r1_iter1_repair_1`) republished 4.121x [4.080, 4.157] compute geomean (25.87x [25.42, 26.31] kernel, 2.318x [2.305, 2.330] durable) from a run
taken after the last `native_src` edit (runtime `89829b73…`, identity 3/3 on all four workloads); still FAIL vs 1.25x;
per-case ints 2.12/2.39/3.60x, lists 2.22/3.37/7.59x, text 3.95/8.17/10.21x. Unvalidated."

**`BUGS_AND_ITERATIONS.md` (root), 2026-10-29:** "native_perf_r1 iter 1 repair 1 — P1 closed (unvalidated): the O2
`scalar_list_valid` fast path never reached the `depth > 128` check for list elements; root cause a success-only fast path
judged at the list's depth instead of the elements'; fixed by taking it only while `depth < 128`; pinned by
`test_native_perf.NestingBounds` (depth-129 scalars behind `list_get`/`list_concat` refused identically on both engines).
P2 closed (unvalidated), and with it D13: nested `vec!` macros in generated Rust counted against rustc's recursion limit
(128), capping type nesting at 126 after the static tables (127 at HEAD) against the checker's 128; fixed by rendering
every `Vec` as `Vec::from([…])`/`Vec::new()` so no macro budget remains; nest127 and nest128 compile. O1 closed
(unvalidated): native `E_BUDGET` text for the derive budget now `model-call` like the reference (`reserve` takes the
caller's text). Retained: a zsh unsplit-`$ARGS` reproduction attempt (same class as the lane's step-4 mistake), kept in
evidence."

**`ops/RESUME.md`, 2026-10-29 round 3 paragraph:** "Repair 1 of the native_perf lane closed the validator's P1 (fast
path depth guard), P2 (no `vec!` in generated Rust; the native codegen bound is now the checker's, D13 closed) and O1
(`E_BUDGET` derive text) and republished the protocol last (compute geomean 4.121x [4.080, 4.157], runtime `89829b73…`, identity 3/3). Any later
`native_src` or emitter edit re-stales `benchmarks/report.*` again: rerun `run.py --fresh-root-targets --publish` last.
The `~/.claude/data/ledger-pending.jsonl` entry for this task is queued (mini unreachable), not recorded."
