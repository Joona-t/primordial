# Receipt — lane `compile_hardening_r1`, repair round 3 (Claude, 2026-10-27, second machine)

Repairs D11 and D12 of `validation/compile_hardening_revalidation_r2/report.md`. Branch
`claude/primordial-language-continue`, working tree only; nothing committed, added, stashed or pushed.
No earlier receipt of this round existed when the lane started. Design recorded in
`design/compile-hardening.md` §7 and a dated section of `design/reproducibility.md`. Evidence under
`reports/compile_hardening_r1_repair_3/` (scripts, logs and JSON produced in this session; the home
directory is written as `~`). Toolchain: `~/.local/bin/python3.11` (3.11.17), `.venv/bin/python`
(3.15.1), `cargo 1.99.1 (5f94df478 2026-08-27) (Homebrew)`, `rustc 1.99.1`, host
`aarch64-apple-darwin`; shared cache `/private/tmp/primordial-native-readiness/target` for the tests
and the D12 compiles; scratch `/private/tmp/compile_hardening_r1_repair_3/` (left in place, one fresh
target of about 700 MB; disk went from 4.4 to 3.7 GiB free and never below the 1 GiB reserve). No
network, no paid API, no live trial, no full-suite run. No new diagnostic code (registry re-read before
and after: valid JSON, untouched by this lane).

## Summary

- **D11 reproduced and fixed at root cause (medium-low).** Cargo lets `CARGO_INCREMENTAL` and
  `build.incremental` (config file or `CARGO_BUILD_INCREMENTAL`) outrank the profile's `incremental`
  key, so the pin repair 1 placed in the manifest and in `--config profile.release.incremental=false`
  had two channels above it. Now both variables are in `CLEARED_VARIABLES` (cleared from every Cargo
  child environment, names recorded under `cleared_environment`, values never) and the program build
  passes `--config build.incremental=false` (`native_backend.BUILD_CONFIG`, `build_config()`), which
  outranks every config file. Hash-neutral: the clean compile is byte-identical before and after
  (`1ba88753…` on runtime sources `d9778146…`), so the baseline does not move and warm caches stay warm.
- **D12 reproduced and fixed at root cause (low).** The 128 type bound guarded annotations only
  (`Parser.type_`); a type the checker infers (`let v = [[[…]]]`, a generic call's result) reached the IR
  unbounded and was refused by the native checker alone. Now `Checker.expr` ends by calling
  `parser.check_type_nesting(ty, token)` before it stores the expression's type, so every type that
  reaches the IR is bounded at 128 by the frontend: 129 is `E_LIMIT "Type nesting exceeds 128"` from
  `check`, `run` (both interpreters) and `compile` alike. The validator's alternative, declaring the
  native bound binding for unannotated values, was not taken: `check` would keep accepting programs
  `compile` refuses.
- **Verification:** `test_compile_hardening` 22/22 on 3.11 and 3.15 (20 → 22; one existing test extended),
  `test_native_build` 5/5 on both, `test_native_general_ir` 7/7 and `test_reproducibility` 6/6 on 3.11.
  `test_general_core` has one pre-existing error (34 tests, 1 error) that other lanes' logs show since
  05:19 today and that comes from the parser's source bound, not from this round's change; details under
  Not fixed.
- First test run: two of my own new assertions were wrong about the world (not the product) and were
  corrected with the measurement that showed it; both runs are retained (`test_compile_hardening-py311.log`
  → `-run2.log`).

## Reproduced (before any change)

Environment: `PYTHONPATH=~/Documents/primordial/language`, `~/.local/bin/python3.11` unless stated.

**D11** (`repro_d11.sh`, `repro_d11.log`, `r0..r4.json`; fresh target
`/private/tmp/compile_hardening_r1_repair_3/target`; `y.prm` = `module main; task main()->I64 effects[]{return 7;}`):

| Probe | Observed |
|---|---|
| R0 control, clean environment, cold target | `compiled`, binary **`1ba88753…`**, `cleared []`, `release_profile.incremental false`, runtime `d9778146…` |
| R1 `CARGO_INCREMENTAL=1` | `compiled`, binary **`b31d6288…`**, `cleared []`, `release_profile.incremental false`; `target/release/incremental/{primordial_native-…, primordial_program-…}` appear |
| R2 `CARGO_BUILD_INCREMENTAL=true` | `b31d6288…`, `cleared []` |
| R3 `[build] incremental = true` in `.cargo/config.toml` above the target root | `b31d6288…`, `cleared []` |
| R4 control again | `1ba88753…` (reversible, cache not poisoned) |

Both `r0` and `r1` print `value 7`. The hashes differ from the validator's (`792861da…`/`ed49d4b7…`)
because the runtime sources moved with other lanes' edits since (`5f04b06c…` → `d9778146…`); the
effect is the same.

**D12** (`repro_d12.py`, `repro_d12.log`, `repro_d12_results.json`; program with `fn g<T>`, `fn h`
and `let v = [[[…]]]` unannotated, shared cache for compile):

| Depth | `check` 3.11 / 3.15 | `run` 3.11 / 3.15 | `compile` |
|---|---|---|---|
| 128 | checked | complete, value 1 | compiled, binary written |
| 129 | **checked** | **complete, value 1** | **`E_IR_LIMIT "Type nesting exceeds128"`**, exit 1, nothing written |

## Fixed

### D11 — `language/primordial/native_backend.py`

- `CLEARED_VARIABLES` gains `CARGO_INCREMENTAL|CARGO_BUILD_INCREMENTAL`; the comment above it and the
  `cargo_environment` docstring say why (Cargo's documented precedence over the profile key).
- `BUILD_CONFIG = {'incremental': False}` and `build_config()` → `['--config', 'build.incremental=false']`,
  the same shape as `RELEASE_PROFILE` / `release_profile_config()`; passed to the program build beside
  the profile pins. The checker's debug build is not pinned (its bytes are not part of the result) but
  runs with the same cleared environment. No new result field: `release_profile.incremental: false` is
  now the build's setting, which is what the field claimed.

After the fix (`after_d11.sh`, `after_d11.log`, `a0..a4.json`; same target, warm): A0 control
`1ba88753…` = R0 (hash-neutral); A1 `CARGO_INCREMENTAL=1` → `1ba88753…`, `cleared ['CARGO_INCREMENTAL']`;
A2 `CARGO_BUILD_INCREMENTAL=true` → `1ba88753…`, `cleared ['CARGO_BUILD_INCREMENTAL']`; A3 config file
above the target root → `1ba88753…`, `cleared []` (a config file is not an environment variable:
defeated, not recorded, like D7's profile tables); A4 control `1ba88753…`. `a0` and `a3` print 7. The
two entries under `target/release/incremental/` carry the R1 mtime (12:11 local) and nothing after the
fix touched that directory; the cold-build test below shows it empty.

### D12 — `language/primordial/general/parser.py`, `language/primordial/general/checker.py`

- `parser.check_type_nesting(typ, token)`: a stack walk (no host recursion) that counts like
  `Parser.type_` and like the native checker's `type_` (outer type at depth 0; a node at depth 129 is
  refused) and reports the annotation's own code and message, `E_LIMIT "Type nesting exceeds 128"`, at
  the expression's token. The comment over `MAX_TYPE_NESTING` now names both consumers.
- `Checker.expr`: `check_type_nesting(ty,t)` before `e.typ=ty`. Every `type` field the IR carries is an
  expression's type (bounded here) or a parsed annotation (bounded by `Parser.type_`): declaration
  members, results and explicit type arguments are annotations. One check, one place.

After the fix (`after_d12.py`, `after_d12.log`, `after_d12_results.json`): 128 checks, runs on both
interpreters and compiles; 129 is `E_LIMIT "Type nesting exceeds 128"` from `check`, `run` (3.11 and
3.15) and `compile`, empty stderr, no binary written. Measured order of the bounds for an unannotated
literal (in-process, both interpreters agree): 129–254 brackets hit the type bound at check; from 255
the parser's source bound (256, counted with the enclosing block) fires first with `Source nesting
exceeds 256`, before the checker runs.

### Tests — `language/tests/test_compile_hardening.py` (20 → 22; nothing weakened)

- `test_cargo_environment_clears_incremental_spellings_and_pins_build_incremental` (unit): both spellings
  cleared and named, `CARGO_INCREMENTAL_EXTRA` / `CARGO_BUILD_JOBS` kept, `BUILD_CONFIG` and
  `build_config()` are the one pin, the profile key agrees.
- `test_operator_profile_overrides_do_not_change_the_binary_and_are_recorded` extended: `CARGO_INCREMENTAL=1`
  and `CARGO_BUILD_INCREMENTAL=true` join the variables (cleared, named, same clean hash), `incremental =
  true` joins the `[build]` table of both config files (cwd and above a fresh target root), and after the
  cold build `<target>/release/incremental/` is empty (Cargo creates the directory in every layout; an
  incremental build is what leaves entries in it).
- `test_inferred_type_nesting_is_bounded_like_annotations`: three inferred shapes (bare list literal; an
  at-bound annotated parameter wrapped one more level; a generic `fn w<T>(x:T)->List<T>` whose result is
  one level deeper than its explicit type argument) accepted at 128 and refused at 129 with the
  annotation's code, message and a span; the 129-deep literal refused by `check` and `run` on every
  interpreter found on the host with an empty stderr, the 128-deep one runs to 1; the IR at 128 passes
  the native checker (`primordial verify`); the 256-deep literal hits the source bound first.
- Header docstring extended with round 3.

### Documentation

- `design/compile-hardening.md`: §4 pointer, new §7 (D11 research, decision, measurements, tests; D12
  the same, including the alternative not taken).
- `design/reproducibility.md`: dated section "Incremental compilation (D11), repair round 3".
- `README.md` `compile` paragraph: the two cleared variables and the `build.incremental=false` pin.

## Not fixed and why

- **`test_general_core.test_depth_bound_reached_before_host_stack` (nested=True) errors on 3.11 and 3.15**
  with `GeneralDiagnostic: Source nesting exceeds 256` raised inside `parse()` at `check_source(s)`
  (`test_general_core-py311.log`, `-py315.log`). Not this round's change: the fixture nests 400
  parentheses (`'1+('*400`), the parser's expression bound `MAX_NESTING = 256` from the base lane
  `compile_hardening_r1` (§4) refuses it before the checker runs, and `parse(nested)` alone reproduces
  the same diagnostic with no checker involved (shown in this session). Other lanes' logs record the
  identical error at 05:19 (`reports/durable_policy_r1/test_general_core-py315.log`), 07:05
  (`reports/durable_policy_r1_repair_1/test_general_core-py311.log`) and 11:26
  (`reports/boundary_r1_repair_3/logs/unittest-test_general_core-py311.log`), all before this lane
  started. It is a working-tree conflict between the nesting bound (`compile_hardening_r1`) and the
  host-frame fixture (`native_repair_1`), owned by neither D11 nor D12; `test_general_core.py` and the
  bound are not this round's files, so it is recorded here for the integrator rather than changed.
  Resolving it means either a fixture inside the bound (e.g. 200 levels, which the design's measured
  table shows still exercises the host-frame scaling) or an owner decision on the bound.
- Stated limits unchanged from repairs 1 and 2: `[profile.release.package.<crate>]`, `build-override`
  and `[build] target` tables in config files Cargo reads; `RUSTC`, `RUSTC_WRAPPER`,
  `CARGO_BUILD_RUSTC*`. The incremental config-file spelling is defeated by the pin but, like the
  profile tables, not recorded (a config file is not an environment variable).
- Not run: the full suite (integrator); `test_native_execution.py`, `test_native_applications.py`,
  `test_input_boundary.py`, `test_distribution.py`, `test_editor.py` (no code added). 3.15 was not run
  for `test_native_general_ir` and `test_reproducibility`. Nothing here claims a test passed that was
  not seen passing.

## Files Changed

- `language/primordial/native_backend.py` — D11 (`CLEARED_VARIABLES`, `BUILD_CONFIG`, `build_config()`,
  program build command, comments/docstring).
- `language/primordial/general/parser.py` — D12 (`check_type_nesting`, comment over `MAX_TYPE_NESTING`).
- `language/primordial/general/checker.py` — D12 (import; one call before `e.typ=ty`).
- `language/tests/test_compile_hardening.py` — two new tests, one extended, header.
- `language/design/compile-hardening.md` — §4 pointer, §7. `language/design/reproducibility.md` — dated section.
- `language/README.md` — `compile` paragraph.
- `language/reports/compile_hardening_r1_repair_3.md` (this) and `language/reports/compile_hardening_r1_repair_3/`
  (`repro_d11.sh/.log`, `after_d11.sh/.log`, `r0..r4.json`, `a0..a4.json`, `repro_d12.py/.log`,
  `after_d12.py/.log`, `repro_d12_results.json`, `after_d12_results.json`, `patch_product.py`,
  `patch_tests.py`, `patch_tests_2.py`, `patch_docs.py` (the exact edits), test logs).

Not touched: `diagnostic-codes.json`, the shared record files, `test_general_core.py`, any other lane's files.
The exact product and test edits are the `patch_*.py` scripts in the evidence directory (each old text
had to occur exactly once).

## Verification (exact commands, from `~/Documents/primordial`)

Environment for the tests and D12 compiles: `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target PYTHONPATH=language`.

| Command | Result | Log |
|---|---|---|
| `/private/tmp/compile_hardening_r1_repair_3/repro_d11.sh` (fresh target, before the fix) | D11 reproduced: three spellings → `b31d6288…`, `cleared []` | `repro_d11.log` |
| `~/.local/bin/python3.11 /private/tmp/compile_hardening_r1_repair_3/repro_d12.py` (before the fix) | D12 reproduced: 129 checked/complete on both interpreters, compile `E_IR_LIMIT` | `repro_d12.log` |
| `/private/tmp/compile_hardening_r1_repair_3/after_d11.sh` (after the fix, warm) | one hash `1ba88753…` = control, names recorded | `after_d11.log` |
| `~/.local/bin/python3.11 /private/tmp/compile_hardening_r1_repair_3/after_d12.py` (after the fix) | 129 → `E_LIMIT "Type nesting exceeds 128"` from check, run (3.11, 3.15) and compile | `after_d12.log` |
| `~/.local/bin/python3.11 -m unittest language/tests/test_compile_hardening.py -v` (first run) | 22 tests, **2 failures in my new assertions** (expected the type bound at 256 brackets where the source bound fires first; expected no `release/incremental/` directory where Cargo always creates an empty one) | `test_compile_hardening-py311.log` |
| `.venv/bin/python -m unittest language/tests/test_compile_hardening.py -v` (first run) | same 2 failures | `test_compile_hardening-py315.log` |
| `~/.local/bin/python3.11 -m unittest language/tests/test_compile_hardening.py -v` (after correcting the two assertions) | **22 tests OK**, 67.9 s | `test_compile_hardening-py311-run2.log` |
| `.venv/bin/python -m unittest language/tests/test_compile_hardening.py -v` | **22 tests OK**, 70.3 s | `test_compile_hardening-py315-run2.log` |
| `~/.local/bin/python3.11 -m unittest language/tests/test_native_build.py -v` | 5 tests OK | `test_native_build-py311.log` |
| `.venv/bin/python -m unittest language/tests/test_native_build.py -v` | 5 tests OK | `test_native_build-py315.log` |
| `~/.local/bin/python3.11 -m unittest language/tests/test_native_general_ir.py -v` | 7 tests OK | `test_native_general_ir-py311.log` |
| `~/.local/bin/python3.11 -m unittest language/tests/test_reproducibility.py -v` | **6 tests OK**, 53.5 s | `test_reproducibility-py311.log` |
| `~/.local/bin/python3.11 -m unittest language/tests/test_general_core.py -v` | 34 tests, 1 pre-existing error (see Not fixed) | `test_general_core-py311.log` |
| `.venv/bin/python -m unittest language/tests/test_general_core.py -v` | 34 tests, same 1 error | `test_general_core-py315.log` |
| `python3.11 -c "import json; json.load(open('language/design/editor/diagnostic-codes.json'))"` | valid (unchanged by this lane) | — |
| `python3.11 -c "import ast; ast.parse(...)"` on the four edited `.py` files | syntax ok | — |

## Shared record snippets

For `language/VALIDATION.md` (dated section, by the integrator):

> **2026-10-27 — Repair of `compile_hardening_revalidation_r2` D11/D12 (lane `compile_hardening_r1_repair_3`).**
> D11 reproduced in a fresh target (`CARGO_INCREMENTAL=1`, `CARGO_BUILD_INCREMENTAL=true` and a config-file
> `[build] incremental = true` each turned `1ba88753…` into `b31d6288…` with `cleared []` and
> `release_profile.incremental: false`), then closed: both variables cleared and named, `build.incremental=false`
> pinned through `--config` (outranks config files). Hash-neutral: the clean compile is byte-identical before and
> after; all three spellings now give the control hash and the cold-build `release/incremental/` stays empty.
> D12 reproduced (unannotated `[[[…]]]` 129 deep: `check` and `run` accepted on 3.11 and 3.15, `compile`
> `E_IR_LIMIT`), closed: `Checker.expr` bounds every expression's type with the annotation's 128 bound
> (`parser.check_type_nesting`), so `check`, `run` and `compile` agree (`E_LIMIT "Type nesting exceeds 128"`);
> the IR at 128 passes the native checker; from 255 unannotated brackets the parser's source bound fires first.
> Tests: `test_compile_hardening` 22/22 on 3.11 and 3.15 (20 → 22), `test_native_build` 5/5 both,
> `test_native_general_ir` 7/7 and `test_reproducibility` 6/6 on 3.11. Open, not this lane's: `test_general_core`
> `test_depth_bound_reached_before_host_stack` (nested) errors with `Source nesting exceeds 256` (400-deep fixture
> vs the 256 source bound; present in other lanes' logs since 05:19). Receipt `reports/compile_hardening_r1_repair_3.md`.

For `language/REMEMBRANCE.md`:

> Fourth layer of the same lesson, and the smallest: we had pinned `incremental=false` in two places and
> Cargo still had two words above both of them. The fix was again to say it through the channel nothing
> outranks and to name the spellings we remove; the bytes did not move, which is the quiet confirmation
> that the pin describes what the build already was when nobody was leaning on it. The nesting finding
> was a claim checked on the half of the world the parser could see: "equal to the native checker" was
> true of annotations and false of the types we infer. The bound now lives where every type passes
> through, and the test file carries two corrections of my own first assertions, kept because they
> record what Cargo and the parser actually do rather than what I assumed.

For root `BUGS_AND_ITERATIONS.md`:

> - 2026-10-27 D11 (`compile_hardening_revalidation_r2`): `CARGO_INCREMENTAL` / `CARGO_BUILD_INCREMENTAL` /
>   `[build] incremental` changed the binary with `cleared []` and `release_profile.incremental: false`. Fixed in
>   `native_backend` (both variables cleared and recorded; `--config build.incremental=false`); hash-neutral.
> - 2026-10-27 D12 (`compile_hardening_revalidation_r2`): inferred type nesting > 128 passed `check`/`run`, refused by
>   the native checker at `compile`. Fixed: `Checker.expr` applies `MAX_TYPE_NESTING` to every expression's type.
> - 2026-10-27 open: `test_general_core.test_depth_bound_reached_before_host_stack` (nested=True) errors on the 256
>   source nesting bound (400-deep fixture from `native_repair_1` vs `compile_hardening_r1` §4); needs a fixture
>   inside the bound or an owner decision; not changed by `compile_hardening_r1_repair_3`.

For `ops/STATUS.md` / `ops/RESUME.md` (one line):

> compile_hardening_r1_repair_3: D11 and D12 closed with tests (`test_compile_hardening` 22/22 both interpreters,
> `test_reproducibility` 6/6, `test_native_build` 5/5 both, `test_native_general_ir` 7/7); hash-neutral; one
> pre-existing `test_general_core` error recorded as open (nesting bound vs 400-deep fixture); receipt
> `language/reports/compile_hardening_r1_repair_3.md`.
