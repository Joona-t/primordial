# Independent revalidation — lane `compile_hardening_scrutiny_r1`, round 2 after the D10 repair

Targets: VAL-F-REPRO (revalidation after D6, D7/D8 and now D10), VAL-F-DIAGNOSTICS (registry completeness for Rust-emitted
codes), VAL-C-IR-VALIDATION (nesting bound on both interpreters and on the native checker), plus the compile notices default
named by the owner's decision of 2026-10-27 (`--no-notices`, default bundle location, incomplete bundle reported). Earlier
reports: `validation/compile_hardening_scrutiny_r1/report.md` (D7, D8, D9) and `validation/compile_hardening_revalidation_r1/report.md`
(D10). Receipts read as claims only: `reports/compile_hardening_r1.md`, `reports/compile_hardening_r1_repair_1.md`,
`reports/compile_hardening_r1_repair_2.md` with their evidence directories. Nothing from any receipt's logs is cited as evidence
below; every observation comes from commands run in this session (2026-10-27, 10:44–11:10 local, 08:44–09:10 UTC).

Validator: Claude (Fable 5.1) on macOS arm64 (Darwin 27.0.0). Checkout `~/Documents/primordial`, branch
`claude/primordial-language-continue`, HEAD `8f8b89b`, working tree carrying many lanes' uncommitted edits. The product was
read-only for me; the only paths I created are this directory and `/private/tmp/compile_hardening_scrutiny_r1/revalidation_r2/`
(left in place, about 2.5 GiB with two cold target directories and a 367 MB registry copy; disk fell from 9.8 GiB to about 4.7 GiB
free during the lane tests, never below the 1 GiB reserve). Toolchain: `~/.local/bin/python3.11` = 3.11.17, `.venv/bin/python` =
3.15.1, `cargo 1.99.1 (5f94df478 2026-08-27) (Homebrew)`, `rustc 1.99.1 (58cf8f9c3 2026-10-13)`, host `aarch64-apple-darwin`.
Shared cache `/private/tmp/primordial-native-readiness/target` for warm probes and the lane tests; the two roots and the D10
probes used fresh target directories. No network, no paid API, no live trial, no git commit/add/push/branch change/stash, no
full-suite run; only `test_editor.py`, `test_compile_hardening.py`, `test_native_build.py` and `test_reproducibility.py` were run.
Lean was not needed. Probe scripts, logs and JSON are copied beside this file (home written as `~`).

## Verdicts

| Target | Verdict | Basis (all reproduced here; logs and JSON beside this file) |
|---|---|---|
| VAL-F-REPRO | **FAIL** on the "environment assumptions explicit / truthful result" clause (new D11, below); **D10 closed**, D6 and D7 stay closed, two-root identity holds under heavier variation than before | `two_roots_r2.sh`: one snapshot of the working tree's `language/` (tree hash `bd5d9577…868f`, runtime sources `5f04b06c…`) into two roots. Root A: cwd = root, relative paths, default `CARGO_HOME`, own `TMPDIR`, target `rootA/build/target`, `RUSTFLAGS`, `CARGO_BUILD_RUSTFLAGS` and `CARGO_ENCODED_RUSTFLAGS` each carrying `-Cdebuginfo=2` **and a rival `--remap-path-prefix=<rootA>=/<MARKER>_LEAK`** (three distinct markers), `CARGO_PROFILE_RELEASE_OPT_LEVEL=1`, `CARGO_PROFILE_RELEASE_DEBUG=2`, and `rootA/.cargo/config.toml` (cwd and ancestor of the target root) with rustflags plus a fourth marker in both config channels and `[profile.release] opt-level=1 debug=2 lto=true codegen-units=1 panic="abort" strip="none" split-debuginfo="packed"`. Root B: cwd three directories deeper in another subtree, absolute paths, `CARGO_HOME` = a 367 MB registry copy whose `config.toml` sets rustflags with a marker and `[profile.release] opt-level=1 debug=1 lto="thin" codegen-units=2 strip="symbols" overflow-checks=true`, a cwd `.cargo/config.toml` with `opt-level=0 debug=true`, own `TMPDIR` and target, the three flag variables with different values and markers, `CARGO_TARGET_AARCH64_APPLE_DARWIN_RUSTFLAGS` with a marker, `CARGO_PROFILE_RELEASE_LTO=fat`, `CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1`, `CARGO_PROFILE_RELEASE_PANIC=abort` **and `CARGO_BUILD_TARGET=aarch64-apple-darwin` (the D10 trigger)**. Results: wheel `e0d42fe1…7f91` (243390 B) byte-identical by `cmp`; normalized sdist `7ee7e211…4d5a` (231485 B, content `d38e309d…`) identical by `shasum` and `cmp`; `package-compare` → `identical`; indexer binary `4e288e7d…0e80` (5090272 B) byte-identical by `cmp`, one Mach-O UUID `7CAB42BE-7C9D-3DB4-8150-9ABEC9353A02`; tiny program `1013ea38…2e0e` identical in both roots and equal to the shared-cache and fresh-target builds of the same program; notice bundles (213 files, hash `52f19d9e…784e`) `diff -r` identical across roots and across programs. `cleared_environment` is exactly the sorted names set in each root (A: 5, B: 8, `CARGO_BUILD_TARGET` among B's), `release_profile` the same 11-key table, `rustflags_channel` `CARGO_ENCODED_RUSTFLAGS`; none of the values (`LEAK`, `fat`, `abort`, `cap-lints`, `Cdebuginfo`, `opt-level=`, the triple) occurs in any result JSON. `strings` census of both binaries: 0 occurrences of either root, of `$HOME`, `/Users/`, `/private/tmp`, `/.cargo/registry`, root B's `CARGO_HOME`, **0 of the seven `*_LEAK` markers and the two `CFG*_LEAK` markers** (the rival remaps never reached rustc); 261 `/primordial-build/registry`, 78 `/rustc/`, 43 `/opt/homebrew` (disclosed toolchain prefixes). Bundles: 0 home / tmp / cargo-home / marker strings. Root B's target has no `aarch64-apple-darwin/` directory: the variable was cleared before Cargo saw it. D10 re-probed on a fresh target (section "D10 revalidation"): closed. **New D11:** `CARGO_INCREMENTAL=1`, `CARGO_BUILD_INCREMENTAL=true` and `[build] incremental = true` in a config file above the target root each change the binary (`792861da…` → `ed49d4b7…`, deterministic, cold and warm, on 3.11 and 3.15) while the result reports `cleared_environment: []` and `release_profile.incremental: false`; no document names incremental compilation as an environment input. The two-root identity claim is not falsified by it (both roots had it unset), but the result describes a profile that was not used and the assumption is undisclosed, which the contract and this lane's task ("the compile result must truthfully describe what happened to the environment") both require. Files: `two_roots_r2.log`, `two_roots_compare.log`, `A-*.json`, `B-*.json`, `d10_probe_r2.log`, `incremental_probe_r2.log`, `d10/*.json`. |
| VAL-F-DIAGNOSTICS (Rust-emitted codes; registry) | **PASS** (F2 stays closed) | `registry_scan_r2.py` (run with `python3.11 -I`): registry `primordial-diagnostic-1`, 154 codes, sorted, no duplicate raw keys, every category a non-empty string (six categories). 91 distinct quoted `"E_…"` literals in `primordial/native_src/src/**/*.rs`, **0 unregistered**. Any-literal scan over all 67 `.rs` files under `language/` (target dirs excluded): 96 codes; the only unregistered ones are `E_STORE` in the hand-written Rust benchmark baseline and `E_TEST_MODE`/`E_TEST_PAUSE` in test fixtures (not Primordial diagnostics; unchanged from round 1). Python package: 138 codes, 0 unregistered. Constructor-site scan (`fail`, `fail_at`, `Diagnostic::new`) in `native_src`: 352 sites pass a quoted literal (89 distinct codes, 0 unregistered); the 3 identifier sites were traced by hand again: `cli.rs:80` `config(path, code)` is called with `"E_CONFIG"` (3×) and `"E_FOREIGN_CONFIG"`; `durable.rs:291` `json_decode(text, code, message)` is called with `"E_JOURNAL"` at all 7 sites (two of them multi-line, lines 497 and 1263 read); `durable.rs:871` re-raises a recorded child failure's own code from the journal (pass-through). No `format!` builds a code anywhere in the Rust sources (0 matches). The legacy v0.1 `native/checker.rs` prints `E_IR` through a format string; registered. `test_editor.py` (its registry test scans the Rust sources and requires the 17 IR/panic codes): **15/15 OK** on 3.11 (2.2 s) and 3.15 (2.2 s). Observation unchanged: `E_NATIVE_UNAVAILABLE` is registered but emitted nowhere. Files: `registry_scan_r2.json`, `test_editor-py311.log`, `test_editor-py315.log`. |
| VAL-C-IR-VALIDATION (nesting bound, both interpreters, native checker) | **PASS** (bound explicit and identical everywhere; one low-severity parity gap D12 recorded) | `nesting_probe_r2.py`, seven valid shapes of my own not used before (`-(-(…))`, a `!` spine without parentheses, nested non-generic calls, nested unannotated list literals, alternating `if`/parentheses, right-nested `&&` through parentheses, left-nested indexing on a deep annotated `List<…>` type): binary search for the largest accepted depth on each interpreter, then the boundary diagnostics compared field by field. 3.11.17 and 3.15.1 agree exactly on every shape: largest accepted 127 / 254 / 254 / 254 / 127 / 127 / 128; one past is `E_LIMIT "Source nesting exceeds 256"` (or `"Type nesting exceeds 128"` for the indexing shape) with line, column and span; at 700 and 2000 levels the same explicit code with a span and an **empty stderr** (never a `RecursionError` backstop). Same bounds as round 1. At-bound programs through `compile --emit-ir` on the shared cache (`nesting_native_r2.py`): IR depth of `main` is 129/256/256/129/256 (never above 256); `primordial verify` on each emitted IR → `primordial-ir-1`; the native binary run with `PATH=/nonexistent` and the reference evaluator on 3.11 and 3.15 return the same value for each (-1 / true / 1 / true / 1). Native checker bound through the checker binary Cargo reports (`checker_binary()`, sha256 recorded) and through `verify`: hand-deepened IR accepted at 256, 257 and 513, refused at 514 with `E_IR_LIMIT "Expression resource bound exceeded"`, and at 2000 with `E_IR_SCHEMA "JSON nesting exceeds2048"` (the decoder's bound fires first), both paths identical. The frontend's 256 sits strictly below the checker's 513, so IR from this frontend cannot reach `E_IR_LIMIT` on depth. **D12 (low):** the unannotated shape `let v = [[[…]]]` at 129–254 levels is accepted by `check` and runs on both interpreters (value 1), but `compile` is refused by the native checker with `E_IR_LIMIT "Type nesting exceeds128"` — the frontend's `MAX_TYPE_NESTING` guards annotations only, the inferred type escapes it, and the receipt's "equal to the native checker" holds for annotations only (section "Inferred type nesting"). Honest refusal, no crash, the independent checker caught it; recorded as a defect because the engines disagree on a program `check` accepted. Files: `nesting_probe_r2.log`, `nesting/nesting_results_r2.json`, `nesting_native_r2.log`, `nesting/nesting_native_results_r2.json`, `inferred_type_probe_r2.log`, `nesting/inferred_type_results_r2.json`. |
| Compile notices default (owner decision "Yes, by default"; `--no-notices`) | **PASS** (D9 stays closed) | `notices_probes_r2.sh` through the CLI with no flag: `compile` writes `<output>.notices/` beside the binary for a relative output in a subdirectory (`sub/dir/prog.notices`), an absolute output, a dotted name (`dotted.name.ext.notices`) and a name already ending in `.notices` (`weird.notices.notices`); 213 files, `third-party-notices.json` has `"output": "."`, no `.staging` child, no home or `/private/tmp` path; the recorded `sha256` equals my independent recomputation (sorted relative paths + NUL + bytes) and equals the two-root bundles (`52f19d9e…`), 116 packages, 0 unresolved, status `complete`. `--no-notices`: accepted on 3.11 and 3.15 (exit 0, `"notices": null` in JSON and in the human output, no directory, binary hash unchanged), listed in `compile --help`, accepted before the file argument; with `--no-notices` a pre-existing `<output>.notices` directory is neither claimed nor touched; `--no-notices=0` is refused by argparse with nothing written. A pre-existing bundle directory, file or dangling symlink is refused before any build (`E_HOST_IO "Native output already exists"`, nothing written, `keep.txt` untouched); `--emit-ir` equal to the bundle path is refused (`"Native output paths must be distinct"`). Incomplete bundle reported, not hidden: root B's registry copy with `ahash-0.8.12`'s two license files removed → same binary, `notices.status = incomplete`, `unresolved = 1`, bundle hash `a2c85d42…` (≠ complete) in `--json` and in the human output; the bundle's JSON names `ahash@0.8.12 "no license/notice file found in crate source"` and `THIRD-PARTY-NOTICES.md` says `Status: **incomplete**` with an "Unresolved items" section; exit 0 by the stated design. Concurrency: two compiles of different programs racing on the shared cache give two correct, distinct binaries (42 and 7) and identical bundles; two compiles racing for the same output name: one wins (`compiled`, its own bytes), the other fails `E_HOST_IO "[Errno 17] File exists"` (raw errno text, known observation). Observation unchanged: argparse accepts `--no-notice` as `--no-notices` (honoured, not dropped). Files: `notices_probes_r2.log`, `notices/*.json`, `notices/inc-human.txt`. |

## Earlier defects: closed or open

| Earlier defect | Status | What I observed now |
|---|---|---|
| D6 (`fgates_revalidation_r1`): operator `RUSTFLAGS` defeated `--remap-path-prefix`; `compile --json` reported the remap anyway | **Closed** (stays closed) | Three flag variables in root A and four in root B, each carrying a rival `--remap-path-prefix` with a unique marker, plus rustflags with markers in a cwd/ancestor config (A) and in `$CARGO_HOME/config.toml` (B): one binary hash, 0 marker strings, 0 registry strings, 0 root strings; `cleared_environment` names exactly the variables present and no value. `two_roots_compare.log`. |
| D7 (`compile_hardening_scrutiny_r1`): `CARGO_PROFILE_*` and config-file `[profile.release]` tables changed the binary silently | **Closed** (stays closed) | Two cold roots with two/three profile variables each and `[profile.release]` tables in a cwd config, a config above the target root and `$CARGO_HOME/config.toml` (different values per root) → one indexer hash, names recorded, `release_profile` (11 keys) recorded and equal to the staged manifest's table. Lane test `test_operator_profile_overrides_do_not_change_the_binary_and_are_recorded` seen passing (section "Tests"). The stated limits (per-package and build-override tables) were exercised in round 1 and are unchanged in the design note; not re-run here. |
| D8 (`compile_hardening_scrutiny_r1`): `compile` deleted a `<output>.notices/` directory it did not create | **Closed** (stays closed) | `toctou_r2.py` (round 1's deterministic probe, re-run): holding the build lock so `compile` has passed its pre-build checks, then making `<output>.notices` appear as a directory with `keep.txt` and `sub/more.txt`, a 14-byte file, a symlink to an operator directory holding `precious.txt`, and a dangling symlink. All four: `E_HOST_IO "Notice bundle output already exists"`, exit 1, rival left exactly as created (listing before == after; `precious.txt` intact), binary and `--emit-ir` file removed. `toctou_r2.log`, `toctou_r2.json`. |
| D9 (`compile_hardening_scrutiny_r1`): `--no-notices` unrecognized by the CLI | **Closed** (stays closed) | Accepted on both interpreters, `"notices": null`, no directory, `--help` lists it. `notices_probes_r2.log` §N2. |
| D10 (`compile_hardening_revalidation_r1`): `CARGO_BUILD_TARGET` / `[build] target` made `compile` copy a stale `target/release/primordial-program` and certify it as the new program's; a fresh cache gave a raw `[Errno 2]` | **Closed** | Fresh target (`d10_probe_r2.sh`): C1 with `CARGO_BUILD_TARGET=aarch64-apple-darwin` from the start → `compiled`, 42, `cleared ['CARGO_BUILD_TARGET']`, no per-triple directory, no errno; C2 normal x → `1013ea38…`, byte-identical to C1; **C3 y (7) with the variable → `792861da…`, prints 7, differs from x's bytes**, `cleared ['CARGO_BUILD_TARGET']`; X1 `[build] target = "<host>"` in a config above the target root → y's binary (prints 7, not x's), hash `355d4aec…` (the stated limit: a triple-spelled build hashes differently), per-triple directory created; X2 a decoy copy of x's binary planted at the old assumed path `target/release/primordial-program` while the config is in effect → y's binary again, decoy untouched; X3 two triples → `E_NATIVE_BUILD` (Cargo cannot build the foreign triple), nothing written; X4 a foreign triple alone → `E_NATIVE_BUILD`, nothing written. In root B of the identity run the same variable was set throughout and the indexer still matched root A byte for byte. The repair's claim that the change is hash-neutral is consistent with my observations: the tiny program's clean hash `1013ea38…` equals round 1's fresh-target hash for the same program and runtime sources. |
| F2 (`native_continuation_r1`): 15 Rust-emitted codes unregistered | **Closed** (stays closed) | 91 quoted Rust codes and 89 constructor-site codes, all registered; the three identifier sites trace to registered literals. |

## D10 revalidation and fresh adversarial pass on the artifact-report path

Fresh target `d10/target` (`d10_probe_r2.sh`, `d10_probe_r2.log`, `d10/*.json`), programs `x.prm` (`41+1`) and `y.prm` (`7`):

| Probe | Observed | Reading |
|---|---|---|
| C1 fresh target, `CARGO_BUILD_TARGET=<host>` from the start, compile x | `compiled`, binary `1013ea38…`, `cleared ['CARGO_BUILD_TARGET']`, runs → 42; target holds `debug/ program-build/ release/`, no `aarch64-apple-darwin/` | the variable is cleared before Cargo sees it; the checker build in the same run also found its artifact (no `[Errno 2]`) |
| C2 normal compile of x | `1013ea38…`, `cleared []`; `cmp c1 c2x` identical | variable hash-neutral |
| **C3** compile y with the variable | **`792861da…`, prints 7**, closure `fb8daaab…`, `cleared ['CARGO_BUILD_TARGET']` | **D10 closed**: the new program's bytes, not the previous program's |
| X1 `[build] target = "<host>"` in `d10/.cargo/config.toml` (ancestor of the target root; Cargo runs from `target/program-build`) | `compiled`, **`355d4aec…`**, prints 7, `cleared []`; `target/aarch64-apple-darwin/` appears | not stale (y's bytes), but a different hash with nothing recorded: the **stated limit** of repair 2 (`design/compile-hardening.md` §6, README) |
| X2 decoy: x's binary copied to `target/release/primordial-program` while X1's config is in effect; compile y again | `355d4aec…`, prints 7; decoy still in place, untouched | the backend copies the executable Cargo reports, not the assumed path |
| X3 `[build] target = ["<host>", "x86_64-apple-darwin"]` | exit 1, `E_NATIVE_BUILD` (rustc cannot compile the foreign triple's crates: no std for it), nothing written | never `compiled` with wrong bytes; the two-executable refusal was not reached because the build itself failed first |
| X4 `[build] target = "x86_64-apple-darwin"` | exit 1, `E_NATIVE_BUILD`, nothing written | same; on a host with that std installed this would be the disclosed "foreign binary reported as compiled" limit |
| X5 `CARGO_TERM_QUIET=true` | `compiled`, `792861da…`, prints 7 | the JSON artifact report survives `quiet` |
| X5 `CARGO_TERM_VERBOSE=true CARGO_TERM_PROGRESS_WHEN=always CARGO_TERM_COLOR=always` | exit 1, `E_NATIVE_BUILD "error: \"always\" progress requires a \`width\` key"` | Cargo's own refusal, forwarded; honest error |
| X5 config `[term] quiet = true` + `verbose = true` | exit 1, `E_NATIVE_BUILD "cannot set both term.verbose and term.quiet"` | Cargo's own refusal, forwarded |
| **X6 `CARGO_INCREMENTAL=1`** | **`compiled`, `ed49d4b7…` (≠ `792861da…`), prints 7, `cleared []`, `release_profile.incremental: false`**; `target/release/incremental/primordial_program-…` appears | **new D11** below |
| X6 `CARGO_BUILD_INCREMENTAL=true` | same `ed49d4b7…`, `cleared []` | `build.incremental` outranks the pinned `profile.release.incremental` |
| X7 control (clean environment) | `792861da…` | the cache was not poisoned; the change is reversible |

`incremental_probe_r2.sh` (`incremental_probe_r2.log`, `d10/i*.json`): I0 control `792861da…`; I1/I2 `CARGO_INCREMENTAL=1` warm and
re-run `ed49d4b7…`; I3 after deleting `target/release/incremental` `ed49d4b7…` (cold incremental, same bytes: deterministic);
I4 `CARGO_INCREMENTAL=0` `792861da…`; **I5 `[build] incremental = true` in `d10/.cargo/config.toml` `ed49d4b7…`**; I6 the
same under Python 3.15 `ed49d4b7…`; I7 control `792861da…`. Every affected result says `release_profile.incremental: false`
and `cleared_environment: []`. `strings` of the incremental binary: 0 root / tmp / home paths (the remap still holds). Both
binaries compute 7.

**D11 — `CARGO_INCREMENTAL`, `CARGO_BUILD_INCREMENTAL` and config-file `[build] incremental` change the compiled binary with
nothing recorded, while the result claims `release_profile.incremental: false` (VAL-F-REPRO: explicit environment assumptions;
truthful result).** Cargo documents that a profile's `incremental` setting can be overridden globally by the
`CARGO_INCREMENTAL` environment variable or the `build.incremental` config value; the backend pins
`profile.release.incremental=false` in the manifest and via `--config profile.release.incremental=false`, which these two
channels outrank, and neither `CARGO_INCREMENTAL` nor `CARGO_BUILD_INCREMENTAL` is in `CLEARED_VARIABLES`. Incremental codegen
partitions the crate differently, so the bytes change (`792861da…` → `ed49d4b7…`, same on 3.11 and 3.15, warm or cold); the
program's semantics do not. The result's `release_profile` table is static, so it reports `incremental: false` for a build that
was incremental, and `cleared_environment` is empty. No README, design note or receipt names incremental compilation as an
environment input (grep for "incremental" finds only the pinned default). Severity: medium-low (same family as D7: the bytes are
the right program's, two roots that share the setting would still agree, but the receipt describes a profile that was not used
and the assumption is undisclosed). Fix options: add `CARGO_INCREMENTAL` and `CARGO_BUILD_INCREMENTAL` to `CLEARED_VARIABLES`
(names recorded) and pass `--config build.incremental=false` so a config file cannot re-enable it (`--config` outranks config
files for the same key); add the two spellings to `test_cargo_environment_*` and an incremental case to
`test_operator_profile_overrides_do_not_change_the_binary_and_are_recorded`. `product_defect: true`.

## Inferred type nesting (D12)

`inferred_type_probe_r2.py` (`inferred_type_probe_r2.log`, `nesting/inferred_type_results_r2.json`), program
`let v = [[[…]]]` (no annotation) at 127, 128, 129, 130 and 254 levels:

| Depth | `check` 3.11 / 3.15 | `run` 3.11 / 3.15 | `compile` (native checker) |
|---|---|---|---|
| 127, 128 | checked | complete, value 1 | compiled; native binary → 1 |
| 129, 130, 254 | **checked** | **complete, value 1** | **`E_IR_LIMIT "Type nesting exceeds128"`**, exit 1, nothing written |
| annotated `let v: List<…129…>` | `E_LIMIT "Type nesting exceeds 128"` (frontend) | — | — |

**D12 — the frontend's `MAX_TYPE_NESTING` bounds type annotations only; an inferred type deeper than 128 passes `check` and
runs on both interpreters but is refused by the native checker at `compile` (VAL-C-IR-VALIDATION / VAL-B parity).** The
receipt states `MAX_TYPE_NESTING = 128 (type annotations, equal to the native checker)` and "type nesting 128 passes the frontend
and the native checker, 129 is `E_LIMIT`"; that holds for annotations and not for inferred types, so a program `check` accepts
can be uncompilable. Honest refusal (explicit code, empty stderr), no stale output, the independent checker did its job; the gap
is between the two checkers. Severity: low. Fix options: apply the type bound to inferred types in the general checker (so `check`
and `compile` agree), or state in the design/README that the native checker's type bound is the binding one for unannotated
deep values. `product_defect: true`.

## Tests

| Command (from `~/Documents/primordial`, `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target PYTHONPATH=language`) | Result | Log |
|---|---|---|
| `~/.local/bin/python3.11 -m unittest language/tests/test_editor.py -v` | 15 tests OK, 2.2 s | `test_editor-py311.log` |
| `.venv/bin/python -m unittest language/tests/test_editor.py -v` | 15 tests OK, 2.2 s | `test_editor-py315.log` |
| `~/.local/bin/python3.11 -m unittest language/tests/test_compile_hardening.py -v` | **20 tests OK**, 155.0 s (ran beside the two-root cold builds) | `test_compile_hardening-py311.log` |
| `.venv/bin/python -m unittest language/tests/test_compile_hardening.py -v` (not run by repair 2) | **20 tests OK**, 75.3 s | `test_compile_hardening-py315.log` |
| `~/.local/bin/python3.11 -m unittest language/tests/test_native_build.py -v` | 5 tests OK, 1.8 s | `test_native_build-py311.log` |
| `.venv/bin/python -m unittest language/tests/test_native_build.py -v` | 5 tests OK, 1.6 s | `test_native_build-py315.log` |
| `~/.local/bin/python3.11 -m unittest language/tests/test_reproducibility.py -v` (not run by repair 2) | **6 tests OK**, 59.0 s | `test_reproducibility-py311.log` |
| `.venv/bin/python -m unittest language/tests/test_reproducibility.py -v` | **6 tests OK**, 54.9 s | `test_reproducibility-py315.log` |

## Observations that are not defects

- **`[build] target` in a config file** (X1) still selects the triple and changes the hash with nothing recorded; disclosed by
  repair 2 as a stated limit, with the pin declined because it is not hash-neutral. Owner-visible, not a product defect here.
- **Cargo terminal settings** that Cargo itself rejects (`progress.when = always` without `width`, `quiet` + `verbose`) surface
  as `E_NATIVE_BUILD` with Cargo's text; `quiet` alone leaves the JSON artifact report intact.
- **Raw errno text** on a same-name race (`[Errno 17] File exists`), unchanged from the earlier passes.
- **argparse abbreviations** (`--no-notice` honoured as `--no-notices`), unchanged.
- **`package-compare` reports `raw_sdist_identical: false`** while the published, normalized sdists are byte-identical: the
  field compares the pre-normalization sdists under `dist/raw/`, which differ by design; the normalized artifacts are what the
  `identical` verdict covers. Not misleading once read with the receipt's `normalization` field, but the name invites misreading.
- **Receipt hash drift.** Repair 2's hashes (`1013ea38…`, `792861da…`, `355d4aec…`) were reproduced exactly here for the tiny
  programs on runtime sources `5f04b06c…`; the indexer hash moved with other lanes' edits since round 1 (`8b8f9ea4…` →
  `4e288e7d…`), as expected for a moving tree.
- **`E_NATIVE_UNAVAILABLE`** registered and emitted nowhere (stale entry; unchanged).

## What I ran (summary; full outputs in the named files)

1. `two_roots_r2.sh` → `two_roots_r2.log`, `A-*.json`, `B-*.json`; `two_roots_compare.sh` → `two_roots_compare.log`.
2. `d10_probe_r2.sh` → `d10_probe_r2.log`, `d10/*.json`; `incremental_probe_r2.sh` → `incremental_probe_r2.log`, `d10/i*.json`.
3. `registry_scan_r2.py` → `registry_scan_r2.json`; hand trace of `cli.rs:80`, `durable.rs:291`, `durable.rs:871`.
4. `nesting_probe_r2.py` → `nesting_probe_r2.log`, `nesting/nesting_results_r2.json`; `nesting_native_r2.py` →
   `nesting_native_r2.log`, `nesting/nesting_native_results_r2.json`; `inferred_type_probe_r2.py` → `inferred_type_probe_r2.log`.
5. `notices_probes_r2.sh` → `notices_probes_r2.log`, `notices/*.json`; `toctou_r2.py` → `toctou_r2.log`, `toctou_r2.json`.
6. `lane_tests_r2.sh` → `lane_tests_r2.log` and the test logs listed under Tests.

## Limits

- Identity is shown on one machine and one toolchain installation (Homebrew rustc 1.99.1); not across rustc builds or
  machines, which the receipts do not claim either.
- `RUSTC`, `RUSTC_WRAPPER`, `RUSTC_WORKSPACE_WRAPPER`, `CARGO_BUILD_RUSTC*` were not varied (stated limits). `[source]` /
  `[registries]` replacement tables, `[target.<triple>] linker` and `[net]` keys in config files Cargo reads were not varied; a
  vendored-source replacement would be another input outside `path_remap` and the lockfile's `.crate` checksums.
- The foreign-triple probes (X3, X4) could not reach the "foreign binary reported as compiled" limit because this host has no
  `x86_64-apple-darwin` standard library; they show only that the build fails honestly here.
- The incremental finding was measured on the tiny program; the indexer was not rebuilt under `CARGO_INCREMENTAL` (disk reserve).
- Two-root package builds used Python 3.11 in both roots; the compile was additionally repeated under 3.15 on the fresh target.
- The nesting probes cover seven valid shapes of my own plus the lane's and round 1's; my eighth shape (`fn h` parameter
  annotation) collided with a helper name and was dropped as a probe error (`nesting_probe_r2.log`); the indexing shape covers
  annotated type nesting. Mixed inferred shapes other than nested lists (e.g. nested records) were not enumerated.
- The SIGKILL/SIGTERM interruption probes of the first scrutiny pass were not repeated; repair 2 did not touch those paths.
- Other lanes edit the checkout while I work; the two roots are a snapshot at 10:46 local (runtime sources `5f04b06c…`), not
  HEAD `8f8b89b` and not the final working tree.
- Scratch left in place under `/private/tmp/compile_hardening_scrutiny_r1/revalidation_r2/`; disk ended at 5.7 GiB free.

## Shared record snippets

For `language/VALIDATION.md` (dated section, by the integrator):

> **2026-10-27 — Revalidation of `compile_hardening_scrutiny_r1` after `reports/compile_hardening_r1_repair_2.md`
> (lane `compile_hardening_revalidation_r2`): VAL-F-REPRO, VAL-F-DIAGNOSTICS, VAL-C-IR-VALIDATION, notices default.**
> **D10 closed** with the validator's own fresh target: `CARGO_BUILD_TARGET` from the start compiles (no errno), y after x gives
> y's bytes, a decoy at the old assumed path is ignored, two triples and a foreign triple are `E_NATIVE_BUILD` with nothing
> written; `[build] target` in a config file changes the hash as disclosed. D6–D9 and F2 stay closed (D8 by the lock-held
> rival probe, four kinds). Two cold roots with different cwd, `TMPDIR`, `CARGO_HOME`, target, rival `--remap-path-prefix`
> markers in `RUSTFLAGS`, `CARGO_BUILD_RUSTFLAGS`, `CARGO_ENCODED_RUSTFLAGS` (and a fourth spelling plus `CARGO_BUILD_TARGET`
> in one root), profile overrides in variables and three config files: one wheel, one normalized sdist, one indexer binary
> (`4e288e7d…`, one UUID), one 213-file bundle; 0 marker / root / home / registry strings; `cleared_environment` exact in both.
> **VAL-F-REPRO FAIL on a new D11:** `CARGO_INCREMENTAL=1`, `CARGO_BUILD_INCREMENTAL=true` or `[build] incremental = true`
> change the binary (`792861da…` → `ed49d4b7…`, deterministic, both interpreters) while the result says
> `release_profile.incremental: false` and `cleared_environment: []`; undisclosed. VAL-F-DIAGNOSTICS PASS (91 quoted Rust
> codes, 352 literal sites, 3 identifier sites traced, 0 unregistered; `test_editor` 15/15 both interpreters).
> VAL-C-IR-VALIDATION PASS: seven new shapes agree on 3.11.17 and 3.15.1 at 127/254/128 with explicit `E_LIMIT` and empty
> stderr up to 2000 levels; at-bound IR verifies and agrees across engines; checker accepts 513, refuses 514 (`E_IR_LIMIT`),
> 2000 is `E_IR_SCHEMA`; **D12 (low):** unannotated `[[[…]]]` deeper than 128 passes `check`/`run` but `compile` is
> `E_IR_LIMIT "Type nesting exceeds128"` — the frontend bounds annotations only. Notices default PASS: four output spellings,
> `--no-notices` on both interpreters, refusals before any build, incomplete bundle reported in JSON, human output and the
> bundle; races give correct distinct binaries. Tests: `test_compile_hardening` 20/20 on 3.11 and 3.15 (the 3.15 run repair 2 could not do), `test_reproducibility` 6/6 on both, `test_native_build` 5/5 on both, `test_editor` 15/15 on both. Report `validation/compile_hardening_revalidation_r2/report.md`.

For `language/REMEMBRANCE.md`:

> The D10 repair held under every spelling I could give it, including a decoy planted where the old code used to look. The
> same lesson came back one more layer out: Cargo lets `CARGO_INCREMENTAL` and `build.incremental` outrank the profile's own
> `incremental` key, so the one setting our receipt prints as `false` is the one an operator's shell can flip without a trace.
> Pin through a channel nothing outranks, clear the spellings, and record their names — the receipt should describe the build,
> not the manifest. And a bound that is "equal to the native checker" must be measured on inferred types too, not only on
> the annotations the parser can see.

For root `BUGS_AND_ITERATIONS.md`: D10 marked verified closed 2026-10-27 by independent revalidation; new entries D11
(`CARGO_INCREMENTAL` / `CARGO_BUILD_INCREMENTAL` / `[build] incremental` change the binary, result claims `incremental: false`,
nothing recorded; repro `incremental_probe_r2.sh`) and D12 (inferred type nesting > 128 passes `check` and `run`, refused by
the native checker at `compile`; repro `inferred_type_probe_r2.py`).
