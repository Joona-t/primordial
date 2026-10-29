# Repair receipt: lane `simplicity`, repair round 2

Written by Claude (Fable 5.1) on 2026-10-27 (about 09:45–10:45 local) on `claude/primordial-language-continue`,
in a working tree holding every lane's uncommitted edits (other lanes idle). Input: the four `product_defect: true`
findings N1–N4 of `validation/simplicity_revalidation_r1/report.md`, read as claims and reproduced first. Also read:
`language/AGENTS.md`, `ops/decisions/owner-decisions-2026-10-27.md`, `ops/guides/implementation.md`,
`ops/contracts/VAL-X-SIMPLICITY.md`, `reports/simplicity_repair_1.md`, the latest REMEMBRANCE/VALIDATION sections.
No earlier attempt of this round had written anything (`reports/simplicity_repair_2.md` did not exist).
Worker receipt with self-test evidence; not an independent gate verdict.

Toolchain: `~/.local/bin/python3.11` (3.11) and `.venv/bin/python` (3.15), `PYTHONPATH=~/Documents/primordial/language`;
Homebrew cargo/rustc 1.99.1 with `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`, `--offline
--locked` (one `compile` per reproduction). No network, no paid API, no live trial (`PRIMORDIAL_LIVE_TRIAL` unset), no Lean,
no git write of any kind, no full suite. Scratch left under `/private/tmp/simplicity_repair_2/` (fixtures, lock variants, one
compiled binary, logs). Disk stayed at or above 9.8 GiB free. No new diagnostic code; the registry was not edited
(`test_every_code_the_python_package_raises_is_registered` passed). Home path written as `~` in every file saved under the
repository. Evidence: `reports/simplicity_repair_2/` (before/after outputs of every reproduction, test logs of every file run
on both interpreters).

**One product-tree side effect, disclosed.** To reproduce and then re-verify N4 I created the git-ignored directory
`language/primordial/native_src/target/debug/build/libsqlite3-sys-fake/out/bindgen.rs` by hand (not by running cargo there)
and removed `native_src/target/` with `rm -rf` immediately after each `compile`; `ls -d` confirmed it is gone both times.

## Summary

All four findings are real product defects; all four reproduced exactly as the validator described, and all four are fixed
at root cause with a test each. N1 and N2 have one cause and one fix (the formatter's `(`/`[` emission ignored the spacing
rule every other token honours), and the same cause also spaced `f( [1])` and `( (x))`, which the fix closes too. N3 is a
bound missing from `read_lock`'s entry check; N4 is a hash that counted files the staging copy omits. No assertion, oracle or
contract was weakened; one in-range behaviour changed and is disclosed under Fixed (N3). No validator fixture error was found.

## Reproduced (before any change; `reports/simplicity_repair_2/*before*`)

| # | Command (from the repository root, `P=~/.local/bin/python3.11`) | Observed |
|---|---|---|
| N1 | `$P -m primordial fmt /private/tmp/simplicity_repair_2/fmt/unary_minus_paren.prm --check --json`; `fmt` without `--check` | `E_FORMAT`; `return - (x + 1);`. `unary_not_paren.prm`: `return ! (b && true);` |
| N2 | same on `nested_list_literal.prm`, `triple_nested_list_literal.prm` | `E_FORMAT`; `[ [1], [2, 3]]`, `[ [ [1]]]` |
| N1/N2 siblings | `siblings.prm`, `siblings2.prm` (`list_concat<I64>([1], [x])`, `((x))`, `list_len<I64>([1])`) | `list_concat<I64>( [1], [x])`, `( (x))`, `list_len<I64>( [1])` (same cause, not in the validator's list) |
| N3 | `cd /private/tmp/simplicity_repair_2/lock/pkg` (the three-module package of `tests/test_lockfile.py`); `$P -m primordial lock main.prm --json`; rehash variants with `modules.data.bytes` = 2**70, 2**62, 2**40, -1; `$P -m primordial check main.prm --lock <variant>.lock --json` | 2**70: exit 1, no JSON, traceback ending `lockfile.py line 158 ... OverflowError: cannot fit 'int' into an index-sized integer`; 2**62: same with `MemoryError`; 2**40 and -1: `E_LOCK_MISMATCH "Locked module data has changed"` |
| N4 | create `native_src/target/debug/build/libsqlite3-sys-fake/out/bindgen.rs`; `PRIMORDIAL_CARGO_TARGET_DIR=... $P -m primordial compile /private/tmp/simplicity_repair_2/probe.prm --output /private/tmp/simplicity_repair_2/out_n4 --no-notices --json`; `rm -rf native_src/target` | exit 1, `E_NATIVE_RESOURCES "Native runtime resources could not be staged intact"` before cargo ran |

## Fixed

**N1 + N2 (one fix), `primordial/formatter.py`.** `render` emitted `(` and `[` with spacing decided by `callable_end()` /
`operand_end()` alone; every other token goes through `tight_left`, which already knows that a token after a unary operator
or after `(`/`[` is tight. The emission now reads `emit(text, (callable_end() if text == '(' else operand_end() or
callable_end()) or tight_left(text))`. After: `-(x + 1)`, `!(b && true)`, `[[1], [2, 3]]`, `[[[1]]]`, `f([1])`, `((x))` are
all canonical and fixed points (`fmt --check` → `"changed": false`); `-x`, `-f(1)`, `-xs[0]`, `!b`, `2 * -3`, `a < b`, the
glued `>=` case and every shipped source remain as before (`test_shipped_sources_and_documented_examples_are_canonical`
and `test_general_semantic_corpus` passed unchanged). SPEC-v1 already says unary `-`/`!` are tight, so it needed no edit;
`design/editor.md` gained one clause naming the bracket-after-unary/bracket case. Test: `test_canonical_layout_is_the_
documented_one` now also formats a program using all six forms from a spaced spelling to the tight one, checks the fixed
point, and evaluates both spellings to the same value for two inputs.

**N3, `primordial/lockfile.py`.** `read_lock` accepted any non-bool `int` for a module's `bytes`; `verify_lock` then sized a
read by it. No module can exceed the 1 MiB source limit (`frontend.MAX_SOURCE_BYTES`, the same bound the general checker
and parser enforce), so `read_lock` now refuses `bytes` outside `0..=MAX_SOURCE_BYTES` with the existing diagnostic
`E_LOCK_INVALID "Malformed lock entry for <name>"` before any file is opened. After: 2**70, 2**62, 2**40 and -1 all answer
that JSON diagnostic, exit 1, no traceback; the untampered lock still verifies (`checked`). Disclosed behaviour change:
an out-of-range size that used to reach the file read and report `E_LOCK_MISMATCH` (2**40, -1) is now `E_LOCK_INVALID`,
which is the more precise statement (the lock is malformed; no module changed). An in-range wrong size is still
`E_LOCK_MISMATCH` (asserted). README/SPEC-v1 sentences about `E_LOCK_MISMATCH` describe a changed module and stay true;
`design/lockfile.md` item 2 gained the bound. The compiled binary already answered `E_LOCK_INVALID` for 2**70 (serde
`is_u64` fails), so the engines now agree there. Test: `test_bytes_outside_the_source_limit_reject_without_traceback`
(CLI and `read_lock` for the four values, no store created, plus the in-range mismatch).

**N4, `primordial/native_backend.py`.** `runtime_hash` walked `root.rglob('*')` for every `.rs` while the staging
`copytree` ignored `target` and `__pycache__`, so build-script output under `native_src/target/` (what `cargo check` run
there creates) entered the root's digest but not the copy's. Both now use one module constant `STAGING_IGNORE =
('target', '__pycache__')`: `runtime_hash` skips any file whose relative directory path contains one of those names, and
`copytree` uses `shutil.ignore_patterns(*STAGING_IGNORE)`. After: with the fake `target/.../bindgen.rs` in place,
`compile` → `compiled`, and the binary printed `{"status":"complete","value":7}`. Test: `test_runtime_hash_matches_
what_staging_copies` (hash unchanged by `target/**/out/bindgen.rs` and `__pycache__/x.rs`, equal to a copy staged with the
same ignore set, still changed by an edit to `src/lib.rs`).

## Not fixed and why

- `native_src/src/lock.rs` accepts any `i64`/`u64` for `bytes` at its shape check (so `-1` and 2**62 pass integrity on the
  binary, which never reads sources: validator N7, disclosed in README/SPEC-v1). No crash or wrong answer follows from it,
  the file belongs to the native lane and a change would require a rebuild of every compiled fixture, so I left it and record
  it as a schema-looseness observation, not a defect. If the owner wants the entry check identical in both engines, the
  Rust side is a two-line `bytes <= 1_048_576` test in `lock.rs` with a parity case in `test_native_durable`.
- Validator observations N5–N7 and the S-list are owner/docs calls and were not in scope.

## Files Changed

- `language/primordial/formatter.py` (one emission line plus a two-line comment)
- `language/primordial/lockfile.py` (import `MAX_SOURCE_BYTES`; one bound check with comment in `read_lock`)
- `language/primordial/native_backend.py` (`STAGING_IGNORE`; `runtime_hash` filter and docstring; `copytree` ignore)
- `language/tests/test_editor.py` (extension of `test_canonical_layout_is_the_documented_one`)
- `language/tests/test_lockfile.py` (import; new `test_bytes_outside_the_source_limit_reject_without_traceback`)
- `language/tests/test_native_build.py` (imports; new `test_runtime_hash_matches_what_staging_copies`)
- `language/design/lockfile.md` (one clause in item 2), `language/design/editor.md` (one clause)
- New: `language/reports/simplicity_repair_2.md` (this file), `language/reports/simplicity_repair_2/` (evidence)

## Verification (exact commands, repository root, `PYTHONPATH=~/Documents/primordial/language`)

| Command | Result | Log |
|---|---|---|
| `~/.local/bin/python3.11 -m unittest language.tests.test_editor` | 15 tests OK (first run: 1 error in my new fixture, `list_len<List<I64>>(ys)` mistyped; corrected to `list_len<List<List<I64>>>(ys)`, rerun OK; the product was never at fault) | `reports/simplicity_repair_2/test_editor.py311.log` (final run) |
| `.venv/bin/python -m unittest language.tests.test_editor` | 15 OK | `test_editor.py315.log` |
| `~/.local/bin/python3.11 -m unittest language.tests.test_lockfile` | 11 OK | `test_lockfile.py311.log` |
| `.venv/bin/python -m unittest language.tests.test_lockfile` | 11 OK | `test_lockfile.py315.log` |
| `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target ~/.local/bin/python3.11 -m unittest language.tests.test_native_build` | 5 OK (compiles two binaries) | `test_native_build.py311.log` |
| same with `.venv/bin/python` | 5 OK | `test_native_build.py315.log` |
| the four reproduction commands above, rerun on the fixed tree | N1/N2: `"changed": false` for all six fixtures; N3: `E_LOCK_INVALID` JSON for all four variants, untampered `checked`; N4: `compiled`, binary value 7 | `repro_after.log`, `n4_repro_after.log`, `fmt/*.after.out`, `lock/*.after.out` |

Not run: the full suite (integrator), benchmarks, native durable/application tests, the live provider test, Lean.
`validation/simplicity_revalidation_r1/probe_g.py` was not rerun (it runs `cargo check` inside `native_src`); its four
failing rows were reproduced by hand with the same inputs.

## Shared record snippets

For `language/VALIDATION.md` (night-session section, after the simplicity revalidation entry):

> **Simplicity repair round 2 (Claude, `reports/simplicity_repair_2.md`).** The four `product_defect` findings of
> `validation/simplicity_revalidation_r1` reproduced and were fixed at root cause: the formatter now keeps a bracket tight
> after a unary operator or another opening bracket (`-(x + 1)`, `!(b)`, `[[1], [2]]`, `f([1])`, `((x))`; one emission line
> consulted `callable_end()`/`operand_end()` but not `tight_left`); `read_lock` refuses a module `bytes` outside `0..=1 MiB`
> as `E_LOCK_INVALID` before any read (2**70/2**62 had escaped as OverflowError/MemoryError; out-of-range sizes that
> used to be `E_LOCK_MISMATCH` are now `E_LOCK_INVALID`); `runtime_hash` and the staging `copytree` share one ignore set
> (`target`, `__pycache__`), so a `cargo check` run inside `native_src` no longer fails every `compile` with
> `E_NATIVE_RESOURCES`. Tests: `test_editor` 15 OK, `test_lockfile` 11 OK, `test_native_build` 5 OK on 3.11 and 3.15.
> Open: `lock.rs` still accepts any `i64` for `bytes` (binary never reads sources; N7).

For `language/REMEMBRANCE.md` (night-session entry):

> The second simplicity pass found that the formatter had two spacing rules for one question (where may a bracket be
> tight?) and that the lock reader trusted a size it could not possibly need. Both fixes were the removal of a special
> case, not the addition of one: brackets ask the same `tight_left` as every other token, and a lock entry may claim no
> more bytes than a module may hold. The staging hash bug was the same shape, two lists that should have been one.

For `language/BUGS_AND_ITERATIONS.md`:

> 2026-10-27 simplicity_repair_2: formatter `- (x + 1)` / `[ [1], [2]]` (fixed, one emission line); lockfile `bytes`
> 2**70/2**62 traceback (fixed, bounded in `read_lock`); `runtime_hash` counted `native_src/target/**/*.rs` that staging
> drops → `E_NATIVE_RESOURCES` on every compile (fixed, shared `STAGING_IGNORE`). My first test fixture mistyped a generic
> argument and failed once; kept in the receipt.
