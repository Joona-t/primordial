# Independent revalidation — lane `compile_hardening_revalidation_r3`, round 3 after the D11/D12 repair

Targets: VAL-F-REPRO (after D11), VAL-F-DIAGNOSTICS (Rust-emitted codes against the registry), VAL-C-IR-VALIDATION
(inferred type nesting bound on both interpreters and the native checker, D12), COMPILE-NOTICES-DEFAULT (owner item 4,
through the CLI parser). Receipt read as a claim only: `reports/compile_hardening_r1_repair_3.md` and its evidence directory.
Earlier verdicts read: `validation/compile_hardening_revalidation_r2/report.md` (D11, D12), `_r1` (D10),
`compile_hardening_scrutiny_r1` (D7, D8, D9). Nothing from any receipt's logs is cited as evidence below; every
observation comes from commands run in this session (2026-10-29, started 08:04 UTC / 10:04 local).

Validator: Claude (Fable 5.1) on macOS arm64 (Darwin 27.0.0). Checkout `~/Documents/primordial`, branch
`claude/primordial-language-continue`, HEAD `510e7db` ("Night round 2", 2026-10-29 09:56 local); tracked tree clean at
start, untracked `language/validation/*_revalidation_r3/` directories of the other round-3 validators present. The product
was read-only for me; the only paths I created are this directory and `/private/tmp/compile_hardening_revalidation_r3/`
(left in place). Toolchain: `~/.local/bin/python3.11` = 3.11.17, `.venv/bin/python` = **3.15.2** (the task text says 3.15.1;
the venv reports 3.15.2 today), `cargo 1.99.1 (5f94df478 2026-08-27) (Homebrew)`, `rustc 1.99.1 (58cf8f9c3 2026-10-13)`, host
`aarch64-apple-darwin`; setuptools 84.0.0 (3.11) / 84.2.1 (3.15). Shared cache `/private/tmp/primordial-native-readiness/target`
for warm probes and lane tests; the two roots used fresh target directories. Lean present at the pinned path, not needed.
No network, no paid API, no live trial, no git commit/add/push/branch change/stash/checkout/restore, no full-suite run.
Disk at start: 19 GiB free. Probe scripts, logs and JSON are copied beside this file (home written as `~`).

**Environment incident (not a product defect).** From about 08:11 UTC a concurrent validator
(`/private/tmp/licensing_closeout_revalidation_r3/`, malformed-`SOURCE.json` probes) repeatedly wrote a 16 GB
`third-party-notices.json`, taking the data volume from 17 GiB free to 0.86–1.3 GiB free. The backend's own reserve check
then refused every native build with `E_NATIVE_SPACE "Native builds require at least 1 GiB free disk reserve"` — the two
root builds had completed before it, but my first two D11 probe runs and two lane-test runs hit it (`space-exhausted-run/`,
`space-exhausted-run-2/`, kept as failed attempts; nothing in them is cited as a product result). I did not touch the other
lane's scratch; I waited for the reserve to return before re-running anything that builds.

## Verdicts

| Target | Verdict | Basis (all reproduced here; logs and JSON beside this file) |
|---|---|---|
| VAL-F-REPRO | **PASS** (D11 closed; D6, D7, D10 stay closed) | Two cold roots with different cwd / `TMPDIR` / `CARGO_HOME` / target, `RUSTFLAGS`, `CARGO_BUILD_RUSTFLAGS`, `CARGO_ENCODED_RUSTFLAGS` (rival `--remap-path-prefix` markers), `CARGO_INCREMENTAL` (1 / 0), `CARGO_BUILD_INCREMENTAL` (false / true), `CARGO_BUILD_TARGET` (**a foreign triple** / the host), four `CARGO_PROFILE_RELEASE_*` each, a cwd `.cargo/config.toml` with `[build]` and `[profile.release]` tables (root A's also the target's ancestor; root B with two more configs above the target and in `CARGO_HOME`): one wheel `6f270f1f…`, one normalized sdist `0e91f51a…` (`package-compare identical`), one indexer binary `20f9f8d9…` (one UUID), one tiny binary `21ccf5be…`, one 213-file bundle `52f19d9e…`, all byte-identical by `cmp`/`diff -r`; `cleared_environment` exactly the 10 / 11 names set, no value anywhere in the results; `release_profile` 11 keys = staged manifest; 0 marker / root / home / registry strings in the binaries. D11 alone (section "D11"): twelve spellings and placements all give the clean control `21ccf5be…`; a by-hand build without the pin gives `13ca6b90…` (the probe discriminates); the backend recovers after a poisoned target. Lane tests `test_reproducibility` 6/6 and `test_compile_hardening` 22/22 on both interpreters. Open, outside identity: D13's undisclosed codegen limit (below). |
| VAL-F-DIAGNOSTICS (Rust-emitted codes; registry) | **PASS** (F2 stays closed) | Registry 154 codes, sorted, no duplicate keys, every code a category string; 91 quoted Rust codes in `native_src` (288 constructor sites, 74 distinct, 4 identifier sites traced), **0 unregistered**; 138 Python codes, 0 unregistered; only `E_STORE` (benchmark baseline) and `E_TEST_*` (fixtures) unregistered among all 67 `.rs` files, as before; `E_NATIVE_UNAVAILABLE` still registered and never emitted. `test_editor` 15/15 on 3.11 and 3.15. |
| VAL-C-IR-VALIDATION (inferred type nesting, both interpreters, native checker) | **PASS** (D12 closed; **new D13, low–medium, open**) | Five inferred shapes: 128 checks, runs (3.11.17, 3.15.2, identical JSON), compiles and verifies; 129 is `E_LIMIT "Type nesting exceeds 128"` with a span from `check`, `run` and `compile`, nothing written; the checker binary refuses the same IR hand-deepened by one level (`E_IR_LIMIT`), at 600 (`E_IR_LIMIT`) and at 2028 (`E_IR_SCHEMA`); bounds coincide at 128 on both sides. D13: an explicit type argument of depth 127–128 (inside the bound) checks, runs and verifies but `compile` is `E_NATIVE_BUILD` from rustc's macro recursion limit; honest refusal, nothing written, limit undocumented. `test_compile_hardening` 22/22, `test_native_general_ir` 7/7, `test_native_build` 5/5, `test_general_core` 34/34 on both interpreters. |
| COMPILE-NOTICES-DEFAULT (owner item 4; `--no-notices`) | **PASS** (D9 stays closed) | Through the CLI parser: default bundle `<output>.notices/` for relative and absolute outputs on 3.11 and 3.15 (213 files, `output: "."`, hash = two-root bundles, my recomputation = recorded `sha256`); `--no-notices` before or after the file argument → `"notices": null`, no directory, binary unchanged; `--help` lists it on both; `--no-notices=0` refused by argparse; pre-existing directory / file / dangling symlink refused before any build with the rival left intact; `--emit-ir` on the bundle path refused; with `--no-notices` a pre-existing directory untouched; lane tests `test_default_notice_bundle…`, `test_no_notices…`, `test_cli_compile_writes_the_bundle_by_default` seen passing in `test_compile_hardening`. |

## Two roots (`two_roots_r3.sh`, `two_roots_r3.log`, `two_roots_compare_r3.sh`, `two_roots_compare_r3.log`, `A-*.json`, `B-*.json`)

One rsync snapshot of the working tree's `language/` (excluding `target`, `__pycache__`, `validation`, `reports`, `live-trials`,
`out`, sqlite files; tree hash `db89235d…b533` identical in both roots; runtime sources `d9778146…`) at 08:08:40 UTC, HEAD
`510e7db`, tracked tree clean. Both roots then ran `package`, `compile apps/indexer.prm` and `compile tiny.prm` (`6*7`) under
Python 3.11.17, cold target directories, 36 s / 28 s for the indexer build.

| | Root A `…/rootA` | Root B `…/x/y/z/rootB` |
|---|---|---|
| cwd, paths | cwd = root, relative paths | cwd = `rootB/work`, absolute paths |
| TMPDIR, CARGO_HOME, target | `rootA/tmp`, CARGO_HOME **unset**, `rootA/tgt/target` | `rootB/tmp`, `CARGO_HOME=rootB/ch` (367 MB registry copy + `config.toml`), `rootB/tgt` |
| `RUSTFLAGS` / `CARGO_BUILD_RUSTFLAGS` / `CARGO_ENCODED_RUSTFLAGS` | `-Cdebuginfo=2 --remap-path-prefix=<A>=/RFA_LEAK -Copt-level=1` / `-Cdebuginfo=1 …=/BRFA_LEAK` / `-Copt-level=0␟…=/ENCA_LEAK` | `-Copt-level=2 …=/RFB_LEAK` / `--cap-lints=allow …=/BRFB_LEAK` / `-Cdebuginfo=2␟…=/ENCB_LEAK`, plus `CARGO_TARGET_AARCH64_APPLE_DARWIN_RUSTFLAGS …=/TRFB_LEAK` |
| `CARGO_INCREMENTAL` / `CARGO_BUILD_INCREMENTAL` | `1` / `false` | `0` / `true` |
| `CARGO_BUILD_TARGET` | **`x86_64-unknown-linux-gnu`** (a foreign triple: had it reached Cargo the build would have failed, no std installed) | `aarch64-apple-darwin` |
| `CARGO_PROFILE_RELEASE_*` | `OPT_LEVEL=0 DEBUG=2 INCREMENTAL=true LTO=fat` | `CODEGEN_UNITS=1 PANIC=abort STRIP=symbols OVERFLOW_CHECKS=true` |
| config files | `rootA/.cargo/config.toml` (cwd **and** ancestor of the target root): `[build] incremental=true rustflags=[…CFGA_LEAK] target-dir="<A>/decoy-target"`, `[target.aarch64-apple-darwin] rustflags=[…TCFGA_LEAK]`, `[profile.release] opt-level=0 debug=2 incremental=true lto="fat" codegen-units=1 panic="abort" strip="none"` | `rootB/work/.cargo/config.toml` (cwd): `[build] incremental=true`, `[profile.release] opt-level=1 debug=true`; `rootB/.cargo/config.toml` (above the target): `[build] incremental=true rustflags=[…CFGB_LEAK]`, `[profile.release] codegen-units=1 strip="symbols" incremental=true`; `rootB/ch/config.toml`: `[build] incremental=true rustflags=[-Cdebuginfo=1 --cap-lints=allow …CHB_LEAK]`, `[profile.release] opt-level=2 debug=1 lto="thin" codegen-units=2 overflow-checks=true incremental=true` |

Results (every comparison by `cmp`/`shasum`/`diff -r`, exits recorded in the logs):

| Artifact | Root A | Root B | Verdict |
|---|---|---|---|
| wheel `primordial_language-0.1.0-py3-none-any.whl` (247 565 B) | `6f270f1f…651c` | `6f270f1f…651c` | `cmp` identical |
| normalized sdist `primordial_language-0.1.0.tar.gz` (235 786 B, content `059ab857…`) | `0e91f51a…992b` | `0e91f51a…992b` | `cmp` identical; raw pre-normalization sdists under `dist/raw/` differ (by design); `package-compare` → `identical`, `raw_sdist_identical: false` |
| indexer binary (5 078 928 B) | `20f9f8d9…21f2` | `20f9f8d9…21f2` | `cmp` identical, one Mach-O UUID `A8D35B46-95DD-3E4C-972C-72CDCA98C133` |
| tiny binary (4 420 032 B) | `21ccf5be…9aaa` | `21ccf5be…9aaa` | `cmp` identical; both print `{"status":"complete","value":42}` with `PATH=/nonexistent` |
| notice bundles (213 files) | `52f19d9e…784e` | `52f19d9e…784e` | `diff -r` identical across roots and across programs; my recomputation (sorted relative paths + NUL + bytes) equals the recorded `sha256` in both results; `third-party-notices.json` `output: "."`, `complete`, 116 packages, 0 unresolved |

The compile results agree field by field except `output`, `notices.path` and the keys of `path_remap` (the roots' own
paths; the registry source is spelled `~/.cargo/registry/src` in A and B's `CARGO_HOME` path in B). `cleared_environment` is
**exactly** the sorted names set in each root — A: 10 names, B: 11 names, each list compared to the list I set
(`A exact: True B exact: True`) — and no value occurs in any result JSON (`LEAK`, `fat`, `abort`, `cap-lints`, `Cdebuginfo`,
`opt-level=`, `symbols`, `decoy`, either triple: 0 hits). `release_profile` is the same 11-key table in both and equals the
staged manifest's `[profile.release]` in both target roots. Root A's target has no `decoy-target` (the config's
`build.target-dir` lost to `--target-dir`) and root B's target has no `aarch64-apple-darwin/` directory; neither
`release/incremental/` has an entry after the cold builds (the `debug/incremental/` directories hold the checker's dev-profile
build, 2 entries each, outside the result as the receipt states). `strings` census of both indexer binaries: 0 occurrences of
either root, `$HOME`, `/Users/`, `/private/tmp`, `/.cargo/registry`, root B's `CARGO_HOME`, or any `*_LEAK` marker;
261 `/primordial-build/registry`, 78 `/rustc/`, 43 `/opt/homebrew` (disclosed toolchain prefixes). Bundles: 0 home / tmp /
cargo-home / marker strings.

Observation, not a defect: the result names the pinned profile keys (`release_profile`, 11 keys, `incremental: false` among
them) and the cleared variable names, but carries no field naming the `--config build.incremental=false` pin itself
(`'build.incremental' in result: False`). The pin is documented in `README.md` lines 310–318 and `design/compile-hardening.md`
§7; the receipt chose "no new result field" deliberately because `release_profile.incremental: false` is now the build's
effective setting. I read the result as truthful about the setting; a reader who wants the list of `--config` keys has to
read the documentation.

## D11 — incremental spellings alone against a clean control (`d11_probe_r3.sh`, `d11_probe_r3.log`, `d11/*.json`)

Root A's warm target (the config file moved aside for the control), Python 3.11 unless stated, tiny program `6*7`, `--no-notices`:

| Probe | Binary | `cleared_environment` |
|---|---|---|
| P0 control: no config file, clean environment | **`21ccf5be…`** (= both roots' tiny) | `[]` |
| P1 `CARGO_INCREMENTAL=1` | `21ccf5be…` | `['CARGO_INCREMENTAL']` |
| P2 `CARGO_BUILD_INCREMENTAL=true` | `21ccf5be…` | `['CARGO_BUILD_INCREMENTAL']` |
| P3 `CARGO_PROFILE_RELEASE_INCREMENTAL=true` | `21ccf5be…` | `['CARGO_PROFILE_RELEASE_INCREMENTAL']` |
| P4 root A's full config file above the target root (`[build] incremental=true`, rustflags, `target-dir`, profile table), clean environment | `21ccf5be…` | `[]` (a config file is not a variable: defeated, not recorded — the disclosed limit) |
| P5 only `[build] incremental = true` above the target root | `21ccf5be…` | `[]` |
| P6 `$CARGO_HOME/config.toml` with `[build] incremental = true` (root B's CARGO_HOME) | `21ccf5be…` | `[]` |
| P7 config `[env]` table setting `CARGO_INCREMENTAL="1"`, `CARGO_BUILD_INCREMENTAL="true"` plus `[build] incremental=true` | `21ccf5be…` | `[]` |
| P8 `CARGO_INCREMENTAL=1` under Python 3.15.2 | `21ccf5be…` | `['CARGO_INCREMENTAL']` |
| P9 `Cargo_Incremental=1` (not a Cargo variable) | `21ccf5be…` | `[]` (correctly not claimed) |
| P10 all three variables together | `21ccf5be…` | the three names, sorted |
| **P11 negative control**: the same Cargo command run by hand from the staged workspace with `CARGO_INCREMENTAL=1`, the backend's remap flags and profile pins but **without** the clearing and without `--config build.incremental=false` | **`13ca6b90…`** (different bytes; `target/release/incremental/` populated) | — |
| P12 backend compile after P11 poisoned the target | `21ccf5be…` | `[]` |

Reading: every spelling the r2 validator found (variables, config above the target root, `$CARGO_HOME`) and three more
(`CARGO_PROFILE_RELEASE_INCREMENTAL`, the `[env]` table, the case variant) leave the bytes at the clean control, the
variables are named and the config spellings are defeated. P11 shows the probe can tell an incremental build apart
(`13ca6b90…` ≠ `21ccf5be…` on the same warm target), and P12 shows the backend's build is not poisoned by one. The
`release/incremental/` directory held 2 entries throughout this run: they are the leftovers of P11 from the disk-incident
attempt (`space-exhausted-run/`), whose by-hand Cargo build ran because Cargo does not check the reserve; no backend compile
added an entry (count unchanged across P0–P12). **D11 closed.**

## Notices (`notices_probe_r3.sh`, `notices_probe_r3.log`, `notices/n*.json`)

Through the CLI parser, shared cache: N1 no flag (3.11, relative output `sub/dir/prog`) → `sub/dir/prog.notices/` with 213
files, `third-party-notices.json` `output: "."`, no `.staging` child, result `notices` = `{path, status complete, sha256
52f19d9e…, packages 116, unresolved 0}`; N2 no flag (3.15, absolute output) → same, bundle `diff -r` identical to N1 and
hash equal to the two-root bundles; N3 `--no-notices` (3.11) and N4 `--no-notices` before the file argument (3.15) → exit 0,
`"notices": null`, no directory, binary hash `21ccf5be…` unchanged; N5 human output shows the `notices` block; N6 `compile
--help` lists `--no-notices` on both interpreters; N7 `--no-notices=0` refused by argparse (exit 2, nothing written); N8/N9/N10
a pre-existing bundle directory (`keep.txt` intact), file (`x` intact) or dangling symlink (left in place) → `E_HOST_IO "Native
output already exists"`, exit 1, no binary; N11 `--emit-ir` equal to the bundle path → `E_HOST_IO "Native output paths must be
distinct"`, nothing written; N12 with `--no-notices` a pre-existing `<output>.notices/` is neither claimed nor touched
(`mine.txt` intact); N14 argparse prefix `--no-notice` honoured (observation unchanged). **Default bundle and `--no-notices`
behave as the owner decided, on both interpreters.**

## Inferred type nesting (D12), compile and native checker (`d12_probe_r3.py`, `d12_probe_r3.log`, `d12/d12_results_r3.json`; `d12_native_checker_direct_r3.log/.json`)

Full probe over the five shapes (programs under `d12-ixnleozw/`): at 128 every shape **checks, runs (3.11.17 and 3.15.2,
value 1), compiles** (`lit`, `wrap`, `ifx`, `letw`; `gen` see D13), the emitted IR passes `primordial verify`
(`primordial-ir-1`), the native binary prints `value 1` with `PATH=/nonexistent`, and the same IR with every depth-128 `type`
hand-deepened by one `List` is refused by `verify` with `E_IR_LIMIT "Type nesting exceeds128"` (1 node per shape, 5 for
`ifx`). At 129 every shape is `E_LIMIT "Type nesting exceeds 128"` with a span from `check`, `run` (both interpreters) and
`compile` alike — exit 1, empty stderr, no binary, no IR. Independently of Cargo, the already-built checker binary
(`7208ff0d…`, byte-identical in root A and the shared cache) fed in-process-encoded IR: all five shapes verified at 128 (max
type depth in the IR 128), `E_IR_LIMIT` at 129 and at 600, `E_IR_SCHEMA "JSON nesting exceeds2048"` at 2028 (the decoder's
bound fires first). The frontend's and the native checker's type bounds now coincide at 128 for inferred types.
**D12 closed.**

## D13 (new, low–medium) — a program within the type bound that `check`, `run` and the native checker accept fails native code generation (`d13_typearg_depth_r3.log/.json`, `d13_window_r3.log/.json`, `d13_checker_direct_r3.log`)

Found while probing D12. `fn id<T>(x:T)->T` called with an explicit type argument `List<…>` of depth 126, 127 or 128 (all
inside `MAX_TYPE_NESTING = 128`; the result type is the argument type, so nothing exceeds the bound): `check` and `run` accept
on 3.11 and 3.15 (whole JSON identical), the IR encodes and the native checker verifies it (max type depth 126/127/128,
`verified`), but `compile` is **`E_NATIVE_BUILD`** for 127 and 128 with rustc's text forwarded: `error: recursion limit
reached while expanding \`vec!\``, `help: consider increasing the recursion limit by adding a \`#![recursion_limit = "256"]\`
attribute`. Depth 126 compiles (emitted Rust holds 127 nested `Type::new(` calls); 127 does not. Bisection with the
`w<T>`-shape (`d13_typearg_depth_r3.log`): explicit type argument depth 126 compiles, 127 fails. Mechanism:
`native_backend.rust_type` (`language/primordial/native_backend.py:219-220`) renders a type as nested
`Type::new(name, vec![...])`, used for explicit type arguments (`:303`) and tagged constructors (`:310`); rustc's default macro
recursion limit is 128 and the generated `main.rs` sets no `#![recursion_limit]` (only `#![allow(unused_variables,unused_mut)]`
at `:336`). Honest refusal: exit 1, nothing written, no stale output, raw rustc text under `E_NATIVE_BUILD`. But the two
checkers and the compiler disagree on a program the language admits, and no document names the limit (grep for
`recursion_limit` in `language/` finds nothing). Severity low–medium, same family as D12 one stage later. Fix options: emit
`#![recursion_limit = "512"]` in the generated crate (hash-moving: every binary changes), or render types without macro
nesting, or lower/document the reachable explicit-type-argument depth. `product_defect: true`. VAL-C-IR-VALIDATION's clause
("independently checked before execution/code generation") holds; VAL-F-REPRO's "platform limits are explicit" does not for
this limit.

Observation (low, diagnostic precision): an explicit type argument of depth 129 (`id<List<…129…>>(…)`) reports
`E_PARSE "Expected expression"` instead of the type bound's `E_LIMIT`: `Parser` parses `name<` speculatively
(`parser.py:219-226`), swallows every `Diagnostic` raised inside the type arguments (the `E_LIMIT` among them), rewinds and
treats `<` as a comparison. Both interpreters agree; honest refusal with a span. Not a bound bypass.

## Registry rescan (`registry_scan_r3.py`, `registry_scan_r3.json`; run with `python3.11 -I`)

Registry `language/design/editor/diagnostic-codes.json`: schema `primordial-diagnostic-1`, **154 codes**, sorted, 154 raw keys
with no duplicates, every code a non-empty category string (six categories: effect, format, module, runtime-or-host, syntax,
type). Rust: 21 files under `primordial/native_src/src`, **91 distinct quoted `"E_…"` literals, 0 unregistered**; constructor
sites (`fail`, `fail_at`, `bad`, `Diagnostic::new` with a quoted first argument) 288 sites, 74 distinct codes, 0 unregistered;
the 4 identifier-argument sites are the two generic constructors in `diagnostic.rs:120,123` (`fail`/`fail_at` themselves),
`cli.rs:80` (`config(path, code)`, called with `"E_CONFIG"` ×3 and `"E_FOREIGN_CONFIG"`, re-read by hand) and `durable.rs:340`
(`json_decode(text, code, message)`, every caller passes a quoted registered code, re-read by hand); no `format!("E_…` anywhere
in `native_src`. All 67 `.rs` files under `language/` (targets excluded): 95 codes; the only unregistered ones are `E_STORE`
in the hand-written benchmark baseline and `E_TEST_MODE` / `E_TEST_PAUSE` in test fixtures — not Primordial diagnostics,
unchanged since round 1. Legacy `language/native/checker.rs` quotes no code literal (its `E_IR` is format-built; registered).
Python package: 36 files, 138 codes (single- and double-quoted), 0 unregistered. Registered but emitted nowhere in the
product: `E_NATIVE_UNAVAILABLE` only (unchanged observation). `test_editor.py` (whose registry test scans the Rust sources): **15/15 OK on 3.11.17 and 3.15.2** in the valid test run (section "Tests").

## Inferred type nesting (D12) — check/run on both interpreters (`d12_probe_r3.py`, `d12_checkrun_r3.log`, `d12_checkrun_r3_fixed_shapes.log`, `d12_checkrun_r3.json`, programs under `d12-checkrun/`)

Five inferred shapes of my own, none annotated at the probed depth, through the CLI (`check` and `run --json`):

| Shape | 128 (3.11 / 3.15) | 129 (3.11 / 3.15) |
|---|---|---|
| `lit`: `let v = [[[…1…]]]` | checked / complete value 1 | `E_LIMIT "Type nesting exceeds 128"` L2:C36, span 48–49, exit 1, empty stderr |
| `gen`: `fn w<T>(x:T)->List<T>`, `w<List<…127…>>([[…]])` (explicit type argument within the bound, inferred result one deeper) | checked / value 1 | same code and message, L3:C36 |
| `wrap`: `fn f(x: L127)->L127`, `let v = [f([[…]])]` | checked / value 1 | same, L3:C36 |
| `ifx`: `let v = if true { return [[…]]; } else { return [[…]]; }` | checked / value 1 | same, L2:C53 |
| `letw`: `let a: L127 = …; let v = [a];` | checked / value 1 | same, L2:C1076 |

For every shape and depth the whole JSON output of 3.11.17 and 3.15.2 is identical (`check 3.11 == 3.15: True`, run likewise).
Order of the bounds for the bare literal: 254 → `Type nesting exceeds 128` (L2:C161); 255, 256 and 2000 → `E_LIMIT "Source
nesting exceeds 256"` (the parser's bound fires first, with a span, empty stderr, identical on both interpreters). My first
`gen` and `ifx` programs were wrong about the language (`E_TYPE_ARITY`: a generic call needs its explicit type argument;
`E_PARSE`: `if` arms are blocks with `return`) and were corrected; both runs are kept (`d12_checkrun_r3.log`, `…_fixed_shapes.log`).
Compile at 128/129 and the native checker: next section.


## Tests (`lane_tests_r3.sh`, `lane_tests_r3.log`, `test_*-py311.log`, `test_*-py315.log`, `unit_tests_no_build_r3.log`)

Third attempt, 08:20:56–08:28 UTC, after the disk reserve returned (the first two attempts, 08:11 and 08:15, hit `E_NATIVE_SPACE`
and are kept under `space-exhausted-run*/`; nothing from them is cited). Command from `~/Documents/primordial`:
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target PYTHONPATH=language <python> -m unittest language/tests/<file>.py -v`.

| File | 3.11.17 | 3.15.2 |
|---|---|---|
| `test_compile_hardening.py` (20 → 22 after repair 3) | **22 tests OK**, 181.4 s (beside the D12/D13 compiles) | **22 tests OK**, 84.2 s |
| `test_native_build.py` | 5 OK | 5 OK |
| `test_native_general_ir.py` | 7 OK | 7 OK |
| `test_reproducibility.py` | 6 OK, 62.6 s | 6 OK, 61.1 s (the receipt did not run 3.15) |
| `test_editor.py` (registry test over the Rust sources) | 15 OK | 15 OK |
| `test_general_core.py` (receipt: one pre-existing error) | **34 OK** — `test_depth_bound_reached_before_host_stack` passes: the fixture now nests 100 levels (`test_general_core.py:91-93`), the integration fix recorded in `reports/integration_round2_2026-10-29.md` | 34 OK |

No log contains `E_NATIVE_SPACE`, `FAIL:` or `ERROR:`. The five build-free unit tests (`test_cargo_environment_*` ×4,
`test_bound_is_the_language_constant`) were additionally run by name during the incident on both interpreters: 5/5 OK.

## Earlier defects: closed or open

| Earlier defect | Status | What I observed now |
|---|---|---|
| D6 (`fgates_revalidation_r1`): operator `RUSTFLAGS` defeated the remap | **Closed** (stays) | Three flag variables per root plus `CARGO_TARGET_<triple>_RUSTFLAGS` in B and rustflags in three config files, each with a unique marker: one hash, 0 marker strings, names recorded, values absent (`two_roots_compare_r3.log`). |
| D7 (`compile_hardening_scrutiny_r1`): profile overrides changed the binary silently | **Closed** (stays) | Four `CARGO_PROFILE_RELEASE_*` per root (different keys) and `[profile.release]` tables in a cwd config, an ancestor config and `$CARGO_HOME/config.toml`: one hash, names recorded, `release_profile` equals the staged manifest. |
| D8 (`compile_hardening_scrutiny_r1`): `compile` deleted a bundle it did not create | **Closed per r2**; pre-build refusals re-probed here (N8–N10, N12: directory, file, dangling symlink refused and left intact; `--no-notices` leaves a rival directory alone). The lock-held TOCTOU rival of r1/r2 was not repeated this round. |
| D9 (`compile_hardening_scrutiny_r1`): `--no-notices` unrecognized | **Closed** (stays) | Accepted before and after the file argument on both interpreters; `--help` lists it. |
| D10 (`compile_hardening_revalidation_r1`): `CARGO_BUILD_TARGET` certified a stale binary | **Closed** (stays) | Root A ran with `CARGO_BUILD_TARGET=x86_64-unknown-linux-gnu` from the start: the build proceeded (the variable never reached Cargo, or it would have failed for lack of that std), no per-triple directory, named under `cleared_environment`; `[build] target-dir` in A's config lost to `--target-dir` (no `decoy-target`); `test_build_target_settings_never_yield_a_stale_binary` and `test_built_executable_is_the_one_cargo_reports_and_nothing_else` seen passing. |
| **D11** (`compile_hardening_revalidation_r2`): `CARGO_INCREMENTAL` / `CARGO_BUILD_INCREMENTAL` / `[build] incremental` changed the binary with `cleared []` and `incremental: false` | **Closed** | Section "D11": all spellings → the clean control hash with the variable names recorded; config spellings defeated (not recorded, disclosed); by-hand negative control differs; two roots with opposite incremental settings byte-identical. |
| **D12** (`compile_hardening_revalidation_r2`): inferred type nesting > 128 passed `check`/`run`, refused at `compile` | **Closed** | Five inferred shapes refused at 129 by `check`, `run` (both interpreters) and `compile` with the annotation's code and message; 128 compiles and verifies; the checker's bound coincides. |
| F2 (`native_continuation_r1`): Rust codes unregistered | **Closed** (stays) | 91 quoted / 74 constructor codes, 0 unregistered. |
| **D13** (new, this round) | **Open**, `product_defect: true` | Explicit type argument depth 127–128 (inside the bound): `check`, `run`, native checker accept; `compile` fails with rustc's `recursion limit reached while expanding vec!` under `E_NATIVE_BUILD`; undocumented limit (`native_backend.py:219-220, 303, 310, 336`). |

## Observations that are not defects

- The result JSON names the cleared variables and the pinned profile table but no `--config build.incremental=false` entry; documented in README and design §7 (above).
- `E_PARSE "Expected expression"` for a 129-deep explicit type argument (speculative parse swallows the `E_LIMIT`); honest refusal, both interpreters agree.
- The checker's own debug build is incremental under Cargo's dev profile (`debug/incremental/`, 2 entries): disclosed by the receipt; not part of the result.
- `package-compare` reports `raw_sdist_identical: false` beside `identical: true` (pre-normalization sdists differ by design); argparse accepts `--no-notice`; `E_NATIVE_UNAVAILABLE` registered, never emitted — all unchanged from r2.
- The receipt's hashes (`1ba88753…`, `b31d6288…`) are not reproduced here because the runtime sources moved after it was written (`d9778146…` here, identical in both roots); the effect it describes was reproduced through the by-hand negative control.

## What I ran (summary; full outputs in the named files)

1. `two_roots_r3.sh` → `two_roots_r3.log`, `A-*.json`, `B-*.json`; `two_roots_compare_r3.sh` → `two_roots_compare_r3.log`.
2. `d11_probe_r3.sh` → `d11_probe_r3.log`, `d11/*.json` (valid run; two earlier runs under `space-exhausted-run*/`).
3. `registry_scan_r3.py` (`python3.11 -I`) → `registry_scan_r3.json`; hand trace of `cli.rs:80`, `durable.rs:340`, `diagnostic.rs:120,123`.
4. D12: check/run inline probes → `d12_checkrun_r3.log`, `d12_checkrun_r3_fixed_shapes.log`, `d12_checkrun_r3.json`, programs `d12-checkrun/`; `d12_probe_r3.py` → `d12_probe_r3.log`, `d12/d12_results_r3.json`, programs and IR `d12/programs/`; direct checker → `d12_native_checker_direct_r3.log/.json`.
5. D13: `d13_typearg_depth_r3.log/.json` (bisection), `d13_window_r3.log/.json`, `d13_checker_direct_r3.log`, programs `d13/`.
6. `notices_probe_r3.sh` → `notices_probe_r3.log`, `notices/`.
7. `lane_tests_r3.sh` → `lane_tests_r3.log` and the twelve `test_*` logs; `unit_tests_no_build_r3.log`.

## Limits

- Identity is shown on one machine and one toolchain (Homebrew rustc 1.99.1, macOS arm64); the receipts claim no more. `RUSTC`, `RUSTC_WRAPPER`, `CARGO_BUILD_RUSTC*`, `[source]`/`[registries]` replacement, `[target.<triple>] linker` were not varied (stated limits of repairs 1–3). Config-file spellings are defeated but not recorded, as disclosed.
- The venv interpreter is 3.15.2 today, not the 3.15.1 the task text names; nothing here depends on the patch level.
- Two-root `package` builds used Python 3.11 in both roots; `compile` was additionally exercised under 3.15 (P8, N2, N4, N12).
- The two roots are a snapshot of the working tree at HEAD `510e7db` with `validation/`, `reports/`, `live-trials/`, `out/` excluded (MANIFEST prunes them anyway); both roots share one snapshot, which is what the contract asks.
- The D8 lock-held TOCTOU rival was not repeated this round; the SIGKILL/SIGTERM interruption probes of the first scrutiny were not repeated (repair 3 did not touch those paths).
- D13 was found with `List` nesting; other type constructors (`Artifact`, `Recovery`, `Child`, user generics) were not enumerated at depth; the failing window with other emitted type shapes (tagged constructors, `:310`) was not measured.
- The machine was shared with four other validators; a concurrent lane filled the disk twice (16 GB file), which cost two test runs and two probe runs (kept) but did not change any result reported here; timings are not comparable to earlier rounds.
- Scratch left in place under `/private/tmp/compile_hardening_revalidation_r3/` (two root targets, a 367 MB registry copy, bundles and binaries; about 2.4 GB). Disk ended at about 17 GiB free.

## Shared record snippets

For `language/VALIDATION.md` (dated section, by the integrator):

> **2026-10-29 — Revalidation of `reports/compile_hardening_r1_repair_3.md` (lane `compile_hardening_revalidation_r3`): VAL-F-REPRO, VAL-F-DIAGNOSTICS, VAL-C-IR-VALIDATION, notices default.**
> **D11 closed, VAL-F-REPRO PASS.** Two cold roots at HEAD `510e7db` with different cwd/`TMPDIR`/`CARGO_HOME`/target, rival remap
> markers in three rustflags spellings, `CARGO_INCREMENTAL` 1 vs 0, `CARGO_BUILD_INCREMENTAL` false vs true, `CARGO_BUILD_TARGET`
> a foreign triple vs the host, four profile variables each, `[build] incremental=true` plus `[profile.release]` tables in the cwd
> config (root A's also above the target) and in two more configs (root B): wheel `6f270f1f…`, normalized sdist `0e91f51a…`,
> indexer `20f9f8d9…` (one UUID), tiny `21ccf5be…`, bundle `52f19d9e…` all byte-identical; `cleared_environment` exactly the 10/11
> names, no values; twelve incremental spellings alone give the clean hash, a by-hand unpinned build differs (`13ca6b90…`).
> **D12 closed**: five inferred shapes refused at 129 by `check`, `run` (3.11.17, 3.15.2) and `compile` with `E_LIMIT "Type nesting
> exceeds 128"`; 128 compiles, verifies, runs natively; the checker refuses the hand-deepened IR. VAL-F-DIAGNOSTICS PASS (91 Rust
> codes, 288 sites, 0 unregistered; `test_editor` 15/15 both). Notices default PASS on both interpreters (default bundle,
> `--no-notices`, refusals before any build). **New D13 (low–medium, open):** an explicit type argument of depth 127–128 is accepted
> by `check`, `run` and the native checker but `compile` fails with rustc's macro recursion limit (`E_NATIVE_BUILD`, nothing
> written; `native_backend.rust_type` nests `vec!`, no `#![recursion_limit]`); undocumented. Tests: `test_compile_hardening` 22/22,
> `test_reproducibility` 6/6, `test_native_build` 5/5, `test_native_general_ir` 7/7, `test_editor` 15/15, `test_general_core` 34/34
> on 3.11 and 3.15. Environment: a concurrent validator filled the disk twice (16 GB probe file); two test runs and two probe runs
> hit `E_NATIVE_SPACE` and are kept as failed attempts. Report `validation/compile_hardening_revalidation_r3/report.md`.

For `language/REMEMBRANCE.md`:

> The incremental pin held under every spelling I could give it, including the ones the receipt did not name, and the bytes stayed
> where the clean build put them. The type bound now sees inferred types, and both checkers agree at 128. One layer further out
> the same lesson waited again: a type the language admits and both checkers accept is rendered as a macro rustc will not expand
> past 128 levels, so the compiler disagrees with its own checkers on a program we told the user was fine. Every bound we publish
> has to be measured on the last consumer in the chain, not the first one that agrees with us.

For root `BUGS_AND_ITERATIONS.md`:

> - 2026-10-29 D11 verified closed by `compile_hardening_revalidation_r3` (twelve spellings, clean control, by-hand negative control, two roots).
> - 2026-10-29 D12 verified closed by `compile_hardening_revalidation_r3` (five inferred shapes, both interpreters, compile, native checker).
> - 2026-10-29 **D13 open** (`compile_hardening_revalidation_r3`): explicit type argument depth 127–128 passes `check`/`run`/native checker,
>   `compile` fails `E_NATIVE_BUILD` "recursion limit reached while expanding `vec!`" (`native_backend.rust_type`, no `#![recursion_limit]`
>   in the generated crate); repro `validation/compile_hardening_revalidation_r3/d13_window_r3.log`.

For `ops/STATUS.md` / `ops/RESUME.md` (one line):

> compile_hardening_revalidation_r3: VAL-F-REPRO PASS (D11 closed), VAL-F-DIAGNOSTICS PASS, VAL-C-IR-VALIDATION PASS (D12 closed; new
> low–medium D13 open: deep explicit type arguments fail native codegen on rustc's macro recursion limit), COMPILE-NOTICES-DEFAULT PASS;
> lane tests 22/22, 6/6, 5/5, 7/7, 15/15, 34/34 on both interpreters.
