# Independent revalidation — lane `compile_hardening_scrutiny_r1`, round 1 after repair

Targets: VAL-F-REPRO (revalidation after D6 and after the D7/D8 repair), VAL-F-DIAGNOSTICS (registry completeness
for Rust-emitted codes), VAL-C-IR-VALIDATION (nesting bound on both interpreters and on the native checker), plus the
compile notices default named by the owner's decision of 2026-10-27 (`--no-notices`, default bundle location, incomplete
bundle reported). Earlier report: `validation/compile_hardening_scrutiny_r1/report.md` (D7, D8, D9). Repair receipt read as
a claim: `reports/compile_hardening_r1_repair_1.md` with its evidence directory; original receipt `reports/compile_hardening_r1.md`.
Every observation below comes from commands run in this session (2026-10-27, 08:48–09:10 local, 06:48–07:10 UTC); nothing
from any receipt's logs is cited as evidence. The report was first written with per-target verdicts and then extended as the
background probes finished; it is now complete.

Validator: Claude (Fable 5.1) on macOS arm64 (Darwin 27.0.0). Checkout `~/Documents/primordial`, branch
`claude/primordial-language-continue`, HEAD `8f8b89b`, working tree carrying many lanes' uncommitted edits. The product was
read-only for me; the only paths I created are this directory and `/private/tmp/compile_hardening_scrutiny_r1/revalidation_r1/`
(left in place, about 3.5 GiB; disk never fell below 14 GiB free). Toolchain: `~/.local/bin/python3.11` = 3.11.17,
`.venv/bin/python` = 3.15.1, `cargo 1.99.1 (5f94df478 2026-08-27) (Homebrew)`, `rustc 1.99.1 (58cf8f9c3 2026-10-13)`.
Shared cache `/private/tmp/primordial-native-readiness/target` for warm probes; the two roots, the `CARGO_BUILD_TARGET`
probe and one lane test used fresh target directories. No network, no paid API, no live trial, no git commit/add/push/
branch change/stash, no full-suite run; only `test_editor.py`, `test_compile_hardening.py` and `test_reproducibility.py`
were run. Lean was not needed. The scratch probes and logs are copied beside this file (home written as `~`).

## Verdicts

| Target | Verdict | Basis (all reproduced here; logs and JSON beside this file) |
|---|---|---|
| VAL-F-REPRO | **FAIL** on the "no stale artifacts" clause (D10, new); D6 and D7 closed, identity across two roots holds, the stated limits are disclosed | `two_roots_r1.sh`: one snapshot of the working tree's `language/` (tree hash `ad1983ac…be100`, runtime sources `5625338b…`) into two roots. Root A: cwd = root, relative paths, default `CARGO_HOME`, own `TMPDIR`, target `rootA/build/target`, `RUSTFLAGS='--cap-lints=warn -Cdebuginfo=2'`, `CARGO_BUILD_RUSTFLAGS='-Copt-level=1'`, `CARGO_ENCODED_RUSTFLAGS='-Cdebuginfo=2'`, `CARGO_PROFILE_RELEASE_OPT_LEVEL=1`, `CARGO_PROFILE_RELEASE_DEBUG=2`, and `rootA/.cargo/config.toml` (cwd and ancestor of the target root) with rustflags in both config channels and `[profile.release] opt-level=1 debug=2 lto=true codegen-units=1 panic="abort" strip="none" split-debuginfo="packed"`. Root B: cwd three directories deeper in another subtree, absolute paths, `CARGO_HOME` = a 367 MB registry copy whose `config.toml` sets `[build] rustflags` and `[profile.release] opt-level=1 debug=1 lto="thin" codegen-units=2 strip="symbols" overflow-checks=true`, a cwd `.cargo/config.toml` with `opt-level=0 debug=true`, own `TMPDIR` and target, `RUSTFLAGS='-Cdebuginfo=1'`, `CARGO_BUILD_RUSTFLAGS='--cap-lints=allow'`, `CARGO_ENCODED_RUSTFLAGS='-Copt-level=2<US>-Cdebuginfo=2'`, `CARGO_TARGET_AARCH64_APPLE_DARWIN_RUSTFLAGS='-Cdebuginfo=2'`, `CARGO_PROFILE_RELEASE_LTO=fat`, `CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1`, `CARGO_PROFILE_RELEASE_PANIC=abort`. Results: wheel `55cea667…a2f5` (239336 B) and sdist `a52ea9ac…c9da` (225962 B, content `ab5d9cfd…`) identical by `shasum`; `package-compare` → `identical` (raw sdists differ, as designed); indexer binary `8b8f9ea4…912c` (5089584 B) byte-identical by `cmp`, one Mach-O UUID `A5577F19-9492-3044-A2A5-87CDB1CB07FD`; tiny program `16ed3dec…9cf5` identical in both roots and equal to the shared-cache baseline; notice bundles (213 files, hash `52f19d9e…784e`) `diff -r` identical. Each result's `cleared_environment` is exactly the sorted names set in that root (A: 5, B: 7), `release_profile` is the same 11-key table in both, and none of the values (`fat`, `abort`, `cap-lints`, `Cdebuginfo`, `opt-level=1/2`) occurs in either JSON. `strings` census of both binaries: 0 occurrences of either root, of `$HOME`, of `/.cargo/registry`, of root B's `CARGO_HOME`, of `/private/tmp` or `/Users/`; 262 of `/primordial-build/registry`, 78 of `/rustc/`, 43 of `/opt/homebrew` (disclosed toolchain prefixes). Bundles: 0 home / tmp / cargo-home paths; the sysroot path appears in 2 files (toolchain identity, as designed). Lane tests: see "Tests". Stated limits (per-package/build-override tables) confirmed disclosed (section "Stated-limit probes"); **new D10** (`CARGO_BUILD_TARGET` / `[build] target` → stale binary reported as compiled) recorded below. It does not falsify the two-root identity claim, but the contract's evidence clause reads "no stale artifacts" and asks for explicit environment assumptions: under an ordinary cross-compilation setting `compile` copies the previous program's binary and certifies it as this program's, and no receipt or document names the assumption. That is a FAIL on this target until repaired; everything else the target asks for was reproduced. Files: `two_roots_r1.log`, `two_roots_compare.log`, `A-*.json`, `B-*.json`. |
| VAL-F-DIAGNOSTICS (Rust-emitted codes; registry) | **PASS** (F2 stays closed) | `registry_scan_r1.py`: registry `primordial-diagnostic-1`, 154 codes, sorted, every category a non-empty string. 91 distinct quoted `"E_…"` literals in `primordial/native_src/src/**/*.rs` (up from 86: `lock.rs` and the store-semantics/lock codes of other lanes have landed), 0 unregistered. Any-literal scan over all 67 `.rs` files under `language/` (target dirs excluded): 96 codes; the only unregistered ones are `E_STORE` in the hand-written Rust benchmark baseline and `E_TEST_MODE`/`E_TEST_PAUSE` in test fixtures (not Primordial diagnostics). Python package: 138 codes, 0 unregistered. New this round, `rust_sites_scan.py`: a multi-line scan of every constructor site (`fail`, `fail_at`, `Diagnostic::new`) in `native_src`: 352 sites pass a quoted literal (89 distinct codes, 0 unregistered); the 3 sites that pass an identifier were traced by hand: `cli.rs:80` `config(path, code)` is called with `"E_CONFIG"` (3×) and `"E_FOREIGN_CONFIG"`; `durable.rs:267` `json_decode(text, code, message)` is called with `"E_JOURNAL"` (6×); `durable.rs:847` re-raises a recorded child failure's own code from the journal (a pass-through of an earlier diagnostic, not a new code). No `format!`/concatenation builds a code anywhere. The legacy v0.1 `native/checker.rs` prints `E_IR` through a format string; registered. `test_editor.py` (whose registry test scans the Rust sources): 15/15 OK on 3.11 (3.1 s) and 3.15 (5.6 s). Observation unchanged: `E_NATIVE_UNAVAILABLE` is registered but emitted nowhere (stale entry, not a defect). Files: `registry_scan_r1.json`, `rust_sites_scan.json`, `test_editor-py311.log`, `test_editor-py315.log`. |
| VAL-C-IR-VALIDATION (nesting bound, both interpreters, native checker) | **PASS** | `nesting_probe_r1.py`, eight shapes of my own (right-nested subtraction through parentheses, `match` in an arm, `if` with `let`, `xs[xs[…]]`, parentheses on a multiplicative spine, and type annotations in a record field, a `let` and an explicit generic call): binary search for the largest accepted depth on each interpreter, then the boundary diagnostics compared field by field. 3.11.17 and 3.15.1 agree exactly on every shape: largest accepted 127 / 254 / 127 / 254 / 254 / 128 / 128 / 128, one past is `E_LIMIT "Source nesting exceeds 256"` or `"Type nesting exceeds 128"` with line, column and span; at 700 and 1500 levels the same explicit code with a span and empty stderr (never the `RecursionError` backstop). 3000 flat `let`s pass on both (breadth is not depth). Same bounds as the earlier pass although `general/parser.py` has been edited by other lanes since. At-bound programs through `compile --emit-ir`, the native checker (`verify` and the checker binary directly), the native binary and both reference interpreters, plus hand-deepened IR at 256/257/511/512/513/1000: `nesting_native_r1.py`, `nesting_native_bound_r1.py`: all at-bound programs compile, verify natively and agree across engines; checker accepts depth 513, refuses 514 (section "Native checker bound"). Files: `nesting_probe_r1.log`, `nesting/nesting_results.json`. |
| Compile notices default (owner decision "Yes, by default"; `--no-notices`) | **PASS** (D9 closed) | `fast_probes.sh` through the CLI with no flag: `compile` writes `<output>.notices/` beside the binary for a relative output in a subdirectory (`sub/dir/prog` → `sub/dir/prog.notices`), an absolute output, and a dotted name (`dotted.name.ext` → `dotted.name.ext.notices`); 213 files, `third-party-notices.json` has `"output": "."`, no home or `/private/tmp` path in the bundle, no `.staging` child left; the result's `notices` field records the path as given, status `complete`, hash `52f19d9e…` (equal across all locations and equal to the two-root bundles), 116 packages, 0 unresolved. `--no-notices`: accepted on 3.11 and 3.15 (exit 0, `"notices": null` in JSON and in the human output, no directory, binary hash unchanged `16ed3dec…`), listed in `compile --help`, accepted before the file argument as well. A pre-existing bundle directory or a pre-existing bundle *file* is refused before any build (`E_HOST_IO "Native output already exists"`, nothing written, the directory's `keep.txt` untouched); `--emit-ir` equal to the bundle path is refused (`"Native output paths must be distinct"`). Incomplete bundle reported, not hidden: root-B probe L5 (`incomplete`, `unresolved: 1`, named crate and reason in JSON, human output and the bundle; section "Stated-limit probes"). Observation: argparse prefix matching accepts `--no-notice` as `--no-notices` (default `allow_abbrev`; the misspelling is not silently ignored, it is honoured as the flag); not a defect. Files: `fast_probes.log`, `fast/*.json`. |

## Earlier defects: closed or open

| Earlier defect | Status | What I observed now |
|---|---|---|
| D6 (`fgates_revalidation_r1`): operator `RUSTFLAGS` defeated `--remap-path-prefix`; `compile --json` reported the remap anyway | **Closed** (stays closed) | Three spellings in root A and four in root B, plus rustflags in both config channels of a cwd config file (A), of a config file above the target root (A) and of `$CARGO_HOME/config.toml` (B): one binary hash, 0 registry strings, 0 root strings, `cleared_environment` names exactly the variables present and no value. |
| D7 (`compile_hardening_scrutiny_r1`): `CARGO_PROFILE_*` and cwd `.cargo/config.toml` profile overrides changed the binary silently | **Closed** | Shared cache, tiny program: baseline `16ed3dec…`; `CARGO_PROFILE_RELEASE_OPT_LEVEL=1` → same hash, `cleared ['CARGO_PROFILE_RELEASE_OPT_LEVEL']`; five profile variables (`DEBUG=2 LTO=fat CODEGEN_UNITS=1 PANIC=abort STRIP=none`) → same hash, all five names recorded, no value; an empty-string variable, a per-package spelling and a build-override spelling → same hash, names recorded; cwd config with `opt-level=1 debug=2 codegen-units=1 lto=true panic="abort"` and rustflags → same hash; Python 3.15 under `OPT_LEVEL=1` + `RUSTFLAGS` → same hash. Two cold roots with profile overrides in variables, cwd config, ancestor-of-target config and `$CARGO_HOME/config.toml` (different values in each root) → one indexer hash. `release_profile` recorded (11 keys) in every result and equal to the staged manifest's `[profile.release]` table (`rootB/target/program-build/Cargo.toml`). Stated limits (`[profile.release.package.*]`, `build-override`) exercised in root B: see "Stated-limit probes". `fast_probes.log`, `two_roots_compare.log`. |
| D8 (`compile_hardening_scrutiny_r1`): `compile` deleted a `<output>.notices/` directory it did not create | **Closed** | `toctou_r1.py`: holding the backend's build lock so `compile` has passed its pre-build checks, then making `<output>.notices` appear as (a) a directory with `keep.txt` and `sub/more.txt`, (b) a 14-byte file, (c) a symlink to an operator directory holding `precious.txt`, (d) a dangling symlink, then releasing. All four: `E_HOST_IO "Notice bundle output already exists"`, exit 1, the rival left exactly as created (listing before == after; the symlink's target directory intact), the binary and the `--emit-ir` file this compile wrote removed. `toctou_r1.log`, `toctou_r1.json`. |
| D9 (`compile_hardening_scrutiny_r1`): `--no-notices` unrecognized by the CLI | **Closed** | Accepted on both interpreters, `"notices": null`, no directory, `--help` lists it; `__main__.py` calls `distribution_cli.configure_compile` and passes `notices=notices_enabled(args)`. Wired by lane `licensing_closeout_r1_repair_1` as the repair receipt states. `fast_probes.log` §D9. |
| F2 (`native_continuation_r1`): 15 Rust-emitted codes unregistered | **Closed** (stays closed) | 91 quoted Rust codes and 89 constructor-site codes, all registered; the three identifier sites trace to registered literals. |

## Stated-limit probes, incomplete bundle and `CARGO_BUILD_TARGET`

Root B (own target, own `CARGO_HOME` copy; `rootB_limits.sh`, `rootB_limits.log`, `L*.json`; `rootB_extra.sh`,
`rootB_extra.log`, `X*.json`); root-B baseline indexer `8b8f9ea4…`.

| Probe | Observed | Reading |
|---|---|---|
| L0 control (identity-run `$CARGO_HOME/config.toml` still in place, no variables) | `8b8f9ea4…`, `cleared []` | baseline |
| L1 `$CARGO_HOME/config.toml` + `[profile.release.package."*"] opt-level = 1` | **`0645ff9c…`**, `cleared []`, remap intact (0 registry / cargo-home / root strings) | binary changes, result silent: the **stated** limit of the repair (README "`compile` paragraph", `design/compile-hardening.md` §5, `design/reproducibility.md` 2026-10-27). Owner-visible, not product defect |
| L2 `+ [profile.release.build-override] opt-level = 0, debug = true` | **`5a07e48e…`**, `cleared []` | same stated limit (build-override named) |
| L3 `+ [profile.release.package.primordial-native] opt-level = 1` (the runtime crate) | **`09b6ba51…`**, `cleared []` | same stated limit |
| L4 control after restoring the config | `8b8f9ea4…` | returns to baseline; the probes did not poison the target |
| L5 `ahash-0.8.12` license files removed from root B's registry copy | same binary `8b8f9ea4…`; `notices.status = incomplete`, `unresolved = 1`, bundle hash `a2c85d42…` (≠ complete `52f19d9e…`) in `--json` and in the human output; the bundle's JSON names `ahash@0.8.12 "no license/notice file found in crate source"`; `THIRD-PARTY-NOTICES.md` says `Status: **incomplete**` with an "Unresolved items" section; exit 0 by the stated design | **incomplete bundle is reported, not hidden** |
| L5n same registry with `--no-notices` | `notices: null`, no directory | nothing to report, nothing claimed |
| L6 extracted crate source with an appended comment, warm target | `8b8f9ea4…` (unchanged) | Cargo treats an extracted registry crate as immutable (fingerprint by package id, not by source mtime): the edit is not recompiled |
| L6b / X2 extracted crate source with a `black_box` marker in `ahash::RandomState::new`, warm (L6b) and cold in a fresh target (X2) | `8b8f9ea4…` both, marker string absent | **inconclusive**: `ahash` is a transitive dependency and the patched function is probably not linked into the final binary, so an unchanged hash does not show the tampered source was not compiled. Not pursued (each cold build costs about 1 GiB). Cargo's `--locked` checksum covers the `.crate` archive, not the extracted `registry/src` directory; that directory is an environment input the receipts do not list (see Limits) |
| L7 control | `8b8f9ea4…` | baseline |
| X0 control: `seven.prm` (`return 7;`) in root B, warm | `bf4dca8c…`, runs → 7 | baseline for the next row |
| **X1** `$CARGO_HOME/config.toml` + `[build] target = "aarch64-apple-darwin"`, then compile `tiny.prm` (`return 41+1;`) | **`status: compiled`, `binary_sha256 bf4dca8c…` (the previous program's), `closure_hash` of `tiny`, `cleared []`; the binary named `x1` prints `value: 7` and is byte-identical to `x0`** | **stale artifact served as a fresh compile** (new defect D10 below) |

`CARGO_BUILD_TARGET` in the environment (`cbt_probe.sh`, `cbt_probe.log`, fresh target `cbt/target`):

| Probe | Observed |
|---|---|
| C1 fresh target, `CARGO_BUILD_TARGET=aarch64-apple-darwin` from the start | Cargo builds the checker into `target/aarch64-apple-darwin/debug/`; the backend looks in `target/debug/` → `E_HOST_IO "[Errno 2] No such file or directory: '…/target/debug/primordial-native-checker'"`, exit 1, nothing written. An error, so no false claim, but a raw errno text in place of a named cause |
| C2 same target, normal compile of `x.prm` (42) | `16ed3dec…` (the shared-cache tiny hash: a cold fresh target reproduces it), runs → 42 |
| **C3** same target, compile `y.prm` (`return 7;`) with `CARGO_BUILD_TARGET=aarch64-apple-darwin` | **`status: compiled`, `binary_sha256 16ed3dec…` (x's binary), `closure_hash fb8daaab…` (y's), `cleared []`; `./c3y --json` prints `value: 42` and `cmp c3y c2x` is identical**; Cargo wrote the real y binary to `target/aarch64-apple-darwin/release/primordial-program`, the backend copied `target/release/primordial-program` from the previous build. Reference `run y.prm` → 7 |
| C4 `CARGO_TARGET_DIR` / `CARGO_BUILD_TARGET_DIR` pointing elsewhere | ignored (the backend passes `--target-dir` explicitly): `bf4dca8c…`, runs → 7, no `elsewhere` directory created |

## Native checker bound

`nesting_native_r1.py`, `nesting_native_bound_r1.py` (`nesting_native_r1.log`, `nesting/nesting_native_results.json`,
`nesting/native_checker_bound.json`): the five at-bound expression programs (`sub_right` 127, `match` 254, `if_let` 127,
`index_right` 254, `mul_paren` 254) compile through the shared cache with `--emit-ir`; the IR depth of `main` is
129/256/256/256/256 (never above 256); `primordial verify` on each emitted IR → `primordial-ir-1`, verified; the native
binary run with `PATH=/nonexistent` and the reference evaluator on 3.11 and 3.15 return the same value for each
(0 / 1 / 1 / 0 / 1). Hand-deepened IR (a `!` chain grafted into a verified document, depth counted as body block 1 +
chain + literal 1) through `verify` and through the checker binary directly (`sha256 12b955ea…`): depths 256, 257, 511,
512, 513 accepted, 1000 refused with `E_IR_LIMIT "Expression resource bound exceeded"`; binary search gives largest
accepted 513, 514 refused, in both paths. Same as the earlier pass: the checker's documented `depth > 512` counts the body
as depth 0; the frontend's 256 sits strictly below it, so IR from this frontend cannot reach `E_IR_LIMIT` on depth.

## Tests

| Command (from `~/Documents/primordial`, `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target PYTHONPATH=language`) | Result | Log |
|---|---|---|
| `~/.local/bin/python3.11 -m unittest language/tests/test_editor.py -v` | 15 tests OK, 3.1 s | `test_editor-py311.log` |
| `.venv/bin/python -m unittest language/tests/test_editor.py -v` | 15 tests OK, 5.6 s | `test_editor-py315.log` |
| `~/.local/bin/python3.11 -m unittest language/tests/test_compile_hardening.py -v` | 17 tests OK, 119.2 s (ran beside two cold builds) | `test_compile_hardening-py311.log` |
| `.venv/bin/python -m unittest language/tests/test_compile_hardening.py -v` | 17 tests OK, 82.1 s | `test_compile_hardening-py315.log` |
| `~/.local/bin/python3.11 -m unittest language/tests/test_reproducibility.py -v` | 6 tests OK, 67.1 s | `test_reproducibility-py311.log` |

## New defect found in this pass

**D10 — `CARGO_BUILD_TARGET` (or `[build] target` in a config file Cargo reads) makes `compile` copy a stale binary and
report it as the compile of the current program (VAL-F-REPRO: "no stale artifacts"; truthful result).** The backend
runs `cargo build --release --target-dir <target>` and then copies `<target>/release/primordial-program`. When Cargo
is given a target triple, from `CARGO_BUILD_TARGET` in the operator's environment (not in `CLEARED_VARIABLES`) or from
`[build] target` in `$CARGO_HOME/config.toml` (a config file the design says is still read), it writes the artifact to
`<target>/<triple>/release/primordial-program` and `<target>/release/primordial-program` is whatever the previous
compile in that cache left there. Reproduced twice: C3 (`y.prm` = 7 with the variable set → a binary that prints 42,
byte-identical to the previous program's, `status: compiled`, `binary_sha256` of the wrong bytes beside the right
`closure_hash`, `cleared_environment: []`) and X1 (the config-file spelling in root B: `tiny.prm` → a binary that prints
7). In a fresh cache (C1) the same variable produces `E_HOST_IO "[Errno 2] No such file or directory …"` instead of a
named diagnostic. Severity: medium — the result is false about the one thing it certifies (which bytes came from which
program), and the trigger is an ordinary cross-compilation setting rather than a hostile one. Fix options: add
`CARGO_BUILD_TARGET` to `CLEARED_VARIABLES` and pass the host triple explicitly (`--target <host>` moves the artifact
path deterministically; then copy from `<target>/<host>/release/`), or read the artifact path from `cargo build
--message-format=json` instead of assuming it, and in either case verify after the copy that the staged
`src/main.rs` and the artifact belong together (a fresh mtime or a build-id check). `product_defect: true`.
`cbt_probe.log`, `cbt/c3y.json`, `cbt/c2x.json`, `rootB_extra.log`, `X0.json`, `X1.json`.

## Observations that are not defects

- **Stated limits hold as stated.** Per-package and build-override profile tables in `$CARGO_HOME/config.toml` change
  the binary with nothing in the result (L1–L3); the README, `design/compile-hardening.md` §5 and
  `design/reproducibility.md` name exactly these as limits, so the contract's "environment assumptions explicit" clause
  is met for them. Closing them is an owner decision (enumerate the graph into `--config`, or refuse to build when such a
  table exists).
- **Raw errno text.** C1's `E_HOST_IO "[Errno 2] No such file or directory: …"` (and the earlier report's `[Errno 17]`
  on a concurrent binary collision) are OS messages where a named cause would serve; covered by D10's fix if the artifact
  path is made explicit.
- **argparse abbreviations.** `--no-notice` is accepted as `--no-notices` (argparse `allow_abbrev` default, CLI-wide).
  Not silent: the flag is honoured, not dropped.
- **Receipt hash drift.** The repair receipt's tiny baseline `e7a67edc…` was built on runtime sources `364d8495…`; the
  working tree now has `5625338b…` (other lanes edited the Rust sources), so my `16ed3dec…` is not comparable with it.
  The repair's claim under test is identity and recording, both reproduced here; the hash itself is not a claim I can
  check against a moving tree.
- **`E_NATIVE_UNAVAILABLE`** is registered and emitted nowhere (stale entry; unchanged from the earlier pass).

## What I ran (summary; full outputs in the named files)

1. `two_roots_r1.sh` → `two_roots_r1.log`, `A-*.json`, `B-*.json`; `two_roots_compare.log` (shasum, `package-compare`,
   `cmp`, `dwarfdump --uuid`, `diff -r`, `strings` census, field-by-field result comparison).
2. `fast_probes.sh` → `fast_probes.log`, `fast/*.json` (D7 variables, empty value, per-package and build-override
   spellings, cwd config, Python 3.15; D9 on both interpreters; default bundle location for three output spellings;
   pre-existing directory / file / colliding `--emit-ir`).
3. `toctou_r1.py` → `toctou_r1.log`, `toctou_r1.json` (D8, four rival kinds, deterministic through the build lock).
4. `registry_scan_r1.py` → `registry_scan_r1.json`; `rust_sites_scan.py` → `rust_sites_scan.json`; hand trace of the
   three identifier sites (`cli.rs:80`, `durable.rs:267`, `durable.rs:847`).
5. `nesting_probe_r1.py` → `nesting_probe_r1.log`, `nesting/nesting_results.json`; `nesting_native_r1.py` →
   `nesting_native_r1.log`, `nesting/nesting_native_results.json`; `nesting_native_bound_r1.py` →
   `nesting/native_checker_bound.json`.
6. `rootB_limits.sh` → `rootB_limits.log`, `L*.json`, `L5-human.txt`; `rootB_extra.sh` → `rootB_extra.log`, `X*.json`.
7. `cbt_probe.sh` → `cbt_probe.log`, `cbt/c*.json`.
8. The five lane test runs listed under Tests.

## Limits

- Identity is shown on one machine and one toolchain installation (Homebrew rustc 1.99.1); not across rustc builds or
  machines, which the receipts do not claim either.
- `RUSTC`, `RUSTC_WRAPPER`, `RUSTC_WORKSPACE_WRAPPER`, `CARGO_BUILD_RUSTC*` were not varied (stated limits). `CARGO_BUILD_TARGET`
  and `[build] target` were (D10). `[target.<triple>] linker` and `[net]` keys were not varied.
- The extracted-registry tamper (L6/L6b/X2) is inconclusive for the reason given; whether Cargo would compile a tampered
  `registry/src` crate on a cold build was not established. The receipts list the Cargo registry as a remapped path, not
  as a trusted input; `test_reproducibility` covers a tampered lockfile and a missing registry crate, not an altered
  extracted source.
- Two-root package builds used Python 3.11 in both roots; the compile was additionally repeated under 3.15 on the shared
  cache only.
- The nesting probes cover eight shapes of my own plus the lane's; mixed shapes were not enumerated; the receipt's Left
  Undone #3 (Python `encode` on foreign deep IR) has no CLI path and was not probed.
- The interruption and concurrency probes of the earlier pass (SIGKILL leftovers, two compiles racing, SIGTERM during a
  cold build) were not repeated; the repair did not touch those paths and recorded them as untouched.
- Other lanes edit the checkout while I work; the two roots are a snapshot at 08:50 local and their hashes describe that
  snapshot (runtime sources `5625338b…`), not HEAD `8f8b89b` and not the final working tree.
- Scratch left in place under `/private/tmp/compile_hardening_scrutiny_r1/revalidation_r1/` (about 4.5 GiB with the
  cold targets); disk ended at 12 GiB free.

## Shared record snippets

For `language/VALIDATION.md` (dated section, by the integrator):

> **2026-10-27 — Revalidation of `compile_hardening_scrutiny_r1` after `reports/compile_hardening_r1_repair_1.md`
> (lane `compile_hardening_revalidation_r1`): VAL-F-REPRO, VAL-F-DIAGNOSTICS, VAL-C-IR-VALIDATION, notices default.**
> VAL-F-REPRO **FAIL** (new D10, below), VAL-F-DIAGNOSTICS PASS, VAL-C-IR-VALIDATION PASS, notices default PASS. D7, D8 and D9 closed with the validator's own inputs: two cold roots with different cwd, `TMPDIR`, `CARGO_HOME`, target,
> three/four rustc-flag spellings, two/three `CARGO_PROFILE_*` variables each, and `[profile.release]` tables in a cwd
> config, a config above the target root and `$CARGO_HOME/config.toml` (different values per root) give one wheel, one
> normalized sdist, one indexer binary (`8b8f9ea4…`, one Mach-O UUID), one 213-file bundle; each result names exactly its
> cleared variables and no value, and records the same `release_profile`; 0 root/home/registry strings. D8: a rival
> `<output>.notices` as directory, file, symlink or dangling symlink appearing during the build is refused and left intact.
> `--no-notices` accepted on 3.11 and 3.15. Registry: 91 quoted Rust codes and 89 constructor-site codes all registered,
> three identifier sites traced to registered literals; `test_editor` 15/15 both interpreters. Nesting: eight shapes agree
> on 3.11.17 and 3.15.1 at the same bounds as before; at-bound IR verifies and agrees across engines; checker accepts 513,
> refuses 514. Incomplete bundle reported in JSON, human output and the bundle. Stated limits (per-package and
> build-override tables) confirmed to change the binary silently, as disclosed. **New D10:** `CARGO_BUILD_TARGET` or
> `[build] target` in `$CARGO_HOME/config.toml` makes `compile` copy the previous program's binary from
> `target/release/` and report `status: compiled` with that binary's hash beside the new program's closure hash (the
> binary prints the old program's value); a fresh cache gives a raw `[Errno 2]` instead. Tests: `test_compile_hardening`
> 17/17 on 3.11 and 3.15, `test_reproducibility` 6/6. Report `validation/compile_hardening_revalidation_r1/report.md`.

For `language/REMEMBRANCE.md`:

> The repair held: the profile is pinned through the one channel Cargo cannot outrank, the cleanup deletes only what it
> made, and the receipt now names what it swept aside. The pass found the same lesson a third layer out: the backend
> assumes where Cargo puts the artifact, and a target triple from the shell or the home config moves it, so the copy
> picks up the last program's binary and the receipt certifies the wrong bytes with a clear conscience. Read the artifact
> path from the build, or pin the triple like the profile; never assume a path you did not ask for.

For root `BUGS_AND_ITERATIONS.md`: D7, D8, D9 marked verified closed 2026-10-27 by independent revalidation; new entry
D10 (`CARGO_BUILD_TARGET` / `[build] target` → stale `target/release/primordial-program` copied and reported as the new
program's binary; fresh cache → raw `[Errno 2]`), repro commands in `cbt_probe.sh` §C2–C3 and `rootB_extra.sh` §X0–X1.
