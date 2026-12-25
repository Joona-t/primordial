# Independent validation — lane `compile_hardening_scrutiny_r1`

Targets: VAL-F-REPRO (revalidation after D6), VAL-F-DIAGNOSTICS (registry completeness for Rust-emitted codes),
VAL-C-IR-VALIDATION (nesting bound on both interpreters and on the native checker); plus the compile notices
default named by the owner's decision of 2026-10-27. The implementation receipt `reports/compile_hardening_r1.md`
and its evidence directory were read as claims; the earlier report `validation/fgates_revalidation_r1/report.md`
(D6) was read for the defect being revalidated. Every observation below comes from commands run in this session
(2026-10-27, 05:45–06:05 local, 03:45–04:05 UTC); nothing from the receipt's logs is cited as evidence.

Validator: Claude (Fable 5.1) on macOS arm64 (Darwin 27.0.0). Checkout `~/Documents/primordial`, branch
`claude/primordial-language-continue`, HEAD `8f8b89b`, working tree carrying many lanes' uncommitted edits
(`native_backend.py`, `distribution_cli.py`, `general/parser.py`, `__main__.py`, Rust sources, the registry
among them). The product was read-only for me; the only paths I created are this directory and
`/private/tmp/compile_hardening_scrutiny_r1/` (left in place, about 3.5 GiB; disk never fell below 12 GiB free).
Toolchain: `~/.local/bin/python3.11` = 3.11.17 (setuptools 84.0.0), `.venv/bin/python` = 3.15.1,
`cargo 1.99.1 (5f94df478 2026-08-27) (Homebrew)`, `rustc 1.99.1 (58cf8f9c3 2026-10-13)`, host
`aarch64-apple-darwin`. Shared Cargo cache `/private/tmp/primordial-native-readiness/target` for everything that
did not need a clean target; the two roots and the interruption probe used their own fresh target directories.
No network, no paid API, no live trial (`PRIMORDIAL_LIVE_TRIAL` never set), no git commit/add/push/branch
change/stash, no full-suite run; only `test_editor.py`, `test_compile_hardening.py` and `test_reproducibility.py`
were run (the lane's files). Lean was not needed.

## Verdicts

| Target | Verdict | Basis (all reproduced here; logs and JSON beside this file) |
|---|---|---|
| VAL-F-REPRO | **PASS** (D6 closed; two new defects D7, D8 recorded, neither falsifies a receipt) | One snapshot of the working tree's `language/` (tree hash `03fcc63c…cc64`) copied into two roots. Root A: cwd = root, relative paths, default `CARGO_HOME`, own `TMPDIR` and target, `RUSTFLAGS='--cap-lints=warn -Cdebuginfo=2'`, `CARGO_BUILD_RUSTFLAGS='-Copt-level=1'`, `CARGO_ENCODED_RUSTFLAGS='-Cdebuginfo=2'`. Root B: cwd three directories deeper in another subtree, absolute paths, `CARGO_HOME` = a 367 MB copy of the registry, own `TMPDIR` and target, `RUSTFLAGS='-Cdebuginfo=1'`, `CARGO_BUILD_RUSTFLAGS='--cap-lints=allow'`, `CARGO_ENCODED_RUSTFLAGS='-Copt-level=2<US>-Cdebuginfo=2'`, `CARGO_TARGET_AARCH64_APPLE_DARWIN_RUSTFLAGS='-Cdebuginfo=2'`. Wheel `047de919…e48e` (227581 B), normalized sdist `eafed035…c16f` (209864 B), `package-compare` → `identical` (raw sdists differ, as designed), native indexer binary `f2cdf989…5647` byte-identical (`cmp`, Mach-O UUID `D8FFFC37-2334-30AC-A42E-A5BA06930B40` in both), notice bundle 213 files `diff -r` identical, tree hash `52f19d9e…784e` in both results. Each result's `cleared_environment` lists exactly the names set in that root (A: three; B: four) and no value (`cap-lints`, `debuginfo`, `opt-level` occur 0 times in either JSON); `rustflags_channel` = `CARGO_ENCODED_RUSTFLAGS`. `strings` census: 0 occurrences of either root, of `$HOME`, of `/.cargo/registry`, of root B's `CARGO_HOME`, of `/private/tmp` or `/Users/`; 253 of `/primordial-build/registry`, 78 of `/rustc/58cf8f9c…`, 39 of `/opt/homebrew`, 9 of `/rust/deps` (the disclosed toolchain prefixes). Same hash from Python 3.15 in root B under `RUSTFLAGS`. A `.cargo/config.toml` in the operator cwd with `[build] rustflags` and `[target.aarch64-apple-darwin] rustflags` cannot displace the channel (same hash). Lane tests: `test_reproducibility` 6/6 OK (68.5 s), `test_compile_hardening` 13/13 OK (21.4 s) on 3.11. `two_roots.log`, `A-*.json`, `B-*.json`, `env_probes.log`, `P*.json`, `lane-tests-py311.log`. |
| VAL-F-DIAGNOSTICS (Rust-emitted codes; registry) | **PASS** (F2 closed) | My own scan (`registry_scan.py`, wider than the test's): registry `primordial-diagnostic-1`, 154 codes, kept sorted, every category a non-empty string. 86 distinct quoted `"E_…"` literals in `primordial/native_src/src/**/*.rs`, 0 unregistered (the fifteen F2 codes `E_IR_CALL … E_IR_VERSION`, `E_NATIVE_PANIC` all present as `runtime-or-host`). Any-literal scan over every `.rs` under `language/` (67 files, target dirs excluded): 91 codes; the only unregistered ones are `E_STORE` in the hand-written Rust benchmark baseline (its own program, not a Primordial diagnostic) and `E_TEST_MODE`/`E_TEST_PAUSE` in test fixtures. The legacy v0.1 checker `native/checker.rs` emits `E_IR` through a format string the test's regex would not see; it is registered. Any-literal scan over the Python package: 138 codes, 0 unregistered. `test_editor.py` (whose registry test now scans the Rust sources and requires 17 IR/panic codes to be found): 13/13 OK on 3.11 (1.5 s) and 3.15 (2.1 s). Observation: `E_NATIVE_UNAVAILABLE` is registered but mentioned nowhere in Python or Rust (stale entry, not a defect). `registry_scan.json`, `test_editor-py311.log`, `test_editor-py315.log`. |
| VAL-C-IR-VALIDATION (nesting bound, both interpreters, native checker) | **PASS** | Own shapes, none from the lane's test (`nesting_probe.py`): right-nested subtraction through parentheses, `match` nested in an arm, `if` whose block binds the inner expression with `let`, `xs[xs[…]]` with a flat `List<I64>`, parentheses on a multiplicative left spine, and three type-annotation positions (record field, `let` annotation, explicit generic call `g<List<…>>(…)`). Binary search for the largest accepted depth on each interpreter, then the boundary diagnostics compared field by field: 3.11.17 and 3.15.1 agree exactly on every shape (largest accepted 127 / 254 / 127 / 254 / 254 / 128 / 128 / 128; one past is `E_LIMIT "Source nesting exceeds 256"` or `"Type nesting exceeds 128"` with line, column and span; at 700 and 1500 levels the same explicit message, never the `RecursionError` backstop, empty stderr). 3000 flat `let`s pass on both (breadth is not depth). Each at-bound program then compiled with `--emit-ir`: IR depth of `main` is 129/256/256/256/256 (never above 256), `primordial verify` (the native checker) accepts each, the native binary with `PATH=/nonexistent` and the reference evaluator on 3.11 and 3.15 return the same value. Native checker bound measured directly on the checker binary and through `verify` with hand-deepened IR (a `!` chain): depths 256, 257, 511, 512, 513 accepted, 514 and 1000 `E_IR_LIMIT "Expression resource bound exceeded"` (depth counted 1-based from the body block; the checker counts the body as depth 0, so this is its documented `depth > 512`). The frontend's 256 therefore sits strictly below the checker's bound, as the receipt states; IR from this frontend can never reach `E_IR_LIMIT` on depth. `nesting_probe.log`, `nesting/nesting_results.json`, `nesting_native.log`, `nesting/nesting_native_results.json`, `nesting/native_checker_bound.json`. |
| Compile notices default (owner decision "Yes, by default") | **PASS with the opt-out missing (D9, disclosed)** | Through the CLI with no flag, `compile` writes `<output>.notices/` beside the binary (213 files, `third-party-notices.json` with `"output": "."`, no root, home, registry or `/private/tmp` path in the bundle; only the toolchain sysroot `/opt/homebrew/Cellar/rust/1.99.1` is named, which is toolchain identity). The result's `notices` field records path (as given), status, tree hash (equal to my recomputation), 116 packages, 0 unresolved. An incomplete bundle is reported, not hidden: with `ahash-0.8.12`'s two license files removed from root B's registry copy, the same binary hash is produced, `notices.status` is `incomplete` with `unresolved: 1` in `--json` and in the human output, the bundle's JSON names `ahash@0.8.12 "no license/notice file found in crate source"` and the Markdown says `Status: **incomplete**` with an "Unresolved items" section; exit code stays 0 by the stated design. `--no-notices` is **not accepted by the CLI** on either interpreter (`error: unrecognized arguments: --no-notices`, exit 2, nothing written); the receipt discloses this as Left Undone #1 and the README says so. `env_probes.log` §P4, `P4-compile.json`, `P4-compile-human.txt`, `race_probes.log` §R0. |

## Earlier defects: closed or open

| Earlier defect | Status | What I observed now |
|---|---|---|
| D6 (`fgates_revalidation_r1`): operator `RUSTFLAGS` defeated `--remap-path-prefix`; `compile --json` reported the remap anyway | **Closed** | Three spellings in root A and four in root B, each set to a value that would embed paths or change codegen if honoured (`-Cdebuginfo=2`, `-Copt-level=1/2`, `--cap-lints`), including the highest-precedence `CARGO_ENCODED_RUSTFLAGS` and the target-specific spelling: one binary hash, 0 registry strings, 0 root strings, `cleared_environment` names exactly the variables present and no value. A `.cargo/config.toml` with rustflags in both config channels gives the same hash. The empty-string case of the old report is covered by the regex (presence, not value). |
| F2 (`native_continuation_r1`): 15 Rust-emitted codes unregistered | **Closed** | Independent scan: all 86 quoted Rust codes registered; registry test scans Rust and passes on both interpreters. |
| Receipt's own finding: `compile` at IR depth 512 died with an uncaught `RecursionError` | **Closed from source** | No shape I tried reaches IR depth above 256; the deepest at-bound IR (256) compiles, verifies and runs. Foreign IR handed to `verify` at depth 1000 is a clean `E_IR_LIMIT` (the Python side does not parse it). The receipt's Left Undone #3 (`general_ir.encode`/`json.dumps` for foreign IR deeper than the host limit) was not probed: it needs a Python caller of `encode` on a foreign document, which no CLI path offers. |

## New defects found in this pass

**D7 — Cargo profile overrides from the operator's environment or cwd change the binary silently; the receipt
does not name them as an assumption (VAL-F-REPRO, environment-assumptions clause).** `CARGO_PROFILE_RELEASE_OPT_LEVEL=1`
in root A's environment (no rustc-flag variable set) → `status: compiled`, binary `85f977fc…` instead of
`f2cdf989…`, `cleared_environment: []`. `CARGO_PROFILE_RELEASE_DEBUG=2` → `0a263dce…`. A `.cargo/config.toml` in the
operator's cwd with `[profile.release] opt-level = 1` → `85f977fc…` (the same as the variable, so the channel is the
profile, not rustflags). The remap still holds in all three (0 registry/root/home strings), `path_remap` is true and
nothing in the result is false; but the result and `design/reproducibility.md` (which lists `RUSTC`, `RUSTC_WRAPPER`,
`CARGO_BUILD_RUSTC*` and toolchain-embedded paths as the stated limits) say nothing about `CARGO_PROFILE_*`, nor
about `.cargo/config.toml` read from the operator's cwd (Cargo runs with `cwd=None` for the release build, so the
operator's directory hierarchy and `$CARGO_HOME/config.toml` are all read). Two roots with the same operator
environment still agree, which is why the contract's identity clause passes; two operators with different shells
will not, with no field in either receipt explaining why. Severity: medium-low. Fix options: clear
`CARGO_PROFILE_*` (and report them under `cleared_environment` exactly as the rustflags spellings are), run Cargo
with its cwd inside the staging directory and document that `$CARGO_HOME/config.toml` is still read, or at least
state these as limits beside `RUSTC*` in the design note and README. `product_defect: true`. `env_probes.log`
§P1, P1b, P2, P2b; `P1-compile.json`, `P1b-compile.json`, `P2-compile.json`, `P2b-compile.json`.

**D8 — `compile` deletes a `<output>.notices/` directory it did not create (compile notices default).** The bundle
path is checked before the build; if the directory appears between that check and `write_notices` (reproduced
deterministically by holding the backend's own build lock, creating `t5.notices/keep.txt` and `t5.notices/sub/more.txt`,
then releasing the lock), `build_bundle` refuses correctly with `E_HOST_IO "Notice bundle output already exists"`,
but the `except BaseException` cleanup in `compile_program` runs `shutil.rmtree(bundle, ignore_errors=True)` on that
pre-existing directory: after the run `t5.notices`, `keep.txt` and `sub/more.txt` are all gone, together with the
binary. The refusal is right; the recursive deletion of operator data is not, and it contradicts the receipt's
"existing directory is untouched" property, which the lane's test checks only for the pre-build case. Severity: low
(a race or a concurrent writer is needed) but the action is unconditional and recursive. Fix: let the claim be the
`mkdir` itself (track whether this compile created the directory) and remove only what this compile created, or
create the bundle directory at claim time before the build. `product_defect: true`. `toctou_probe.log`,
`toctou_probe.py`.

**D9 — `--no-notices` is not accepted by the CLI (owner decision names the flag).** `primordial compile … --no-notices`
→ argparse `error: unrecognized arguments: --no-notices`, exit 2, nothing written, on 3.11 and 3.15. The option exists
in `distribution_cli.configure_compile` and is tested there in isolation; `__main__.py` neither calls it nor passes
`notices=` to `compile_program`. Disclosed by the receipt (Left Undone #1, two-line integrator patch) and by the
README. Nothing is silently ignored, so the default is honest; the owner's opt-out is simply unreachable from the
command line. Severity: medium (an owner-decided interface is absent). `product_defect: true`. `race_probes.log`
header, `no_notices_cli.log`.

## Observations that are not defects

- **Interruption.** `SIGKILL` the moment the binary appears leaves `t4` (4362128 B) with no `t4.notices` and no
  result; a second `compile` to that output is refused with `E_HOST_IO "Native output already exists"`. No process
  can clean up after `SIGKILL`; recorded so nobody reads a lone binary without a bundle as a compile that skipped
  notices. Writing the bundle before the binary, or under a temporary name renamed last, would make the leftover
  self-describing. `race_probes.log` §R4–R5. `SIGTERM` during a cold Cargo build: see the addendum below.
- **Concurrency.** Two `compile`s racing to the same output both pass the pre-build check; the loser fails at the
  exclusive binary create with `E_HOST_IO "[Errno 17] File exists: 't2'"` (the raw OS text rather than the canonical
  "Native output already exists"), and leaves the winner's binary and complete bundle intact; the winner runs and
  returns 42. `race_probes.log` §R2.
- **Receipt hash drift.** The receipt's clean hash `0c90b7ac…` was built on `runtime_sources_sha256 d01ccf28…`; the
  working tree now has `5ec39998…` (other lanes edited the Rust sources), so my `f2cdf989…` is not comparable with
  it. The IR hash `c770f77d…` and generated-source hash `a447f809…` of the indexer are identical to the receipt's,
  so the frontend and emitter did not move between the two snapshots.
- **Depth counting.** The receipt and test say the native checker's bound is 512; the checker counts the body as
  depth 0 (`depth > 512` fails), so a chain of 513 nodes counted from the body as 1 is accepted and 514 refused.
  The frontend's `check_nesting` counts the body as 1 (`n > 256` fails: 256 nodes). The two numbers are not on the
  same scale; the direction "native wider than frontend" holds either way (513 vs 256 on one scale).
- **Type-argument rollback.** A generic call `g<List<…129…>>(…)` with a type that exceeds 128 is still reported as
  `E_LIMIT "Type nesting exceeds 128"` with a span (the speculative parse backs out and the task's return type of
  the same depth fires), identically on both interpreters.
- **Bundle content.** The three `.cargo` mentions in the bundle are `.cargo_vcs_info.json` caveat text, not a
  path. The sysroot path in `rust_std.sysroot` and in the Markdown is the one toolchain-identity leak the design
  states.

## What I ran (summary; full outputs in the named files)

1. `two_roots.sh` → `two_roots.log`, `A-package.json`, `B-package.json`, `A-compile.json`, `B-compile.json`:
   rsync snapshot into root A, `cp -R` into root B (tree hashes equal), registry copy into root B's `CARGO_HOME`,
   `package` and `compile` in each with the environments listed in the verdict table; then `shasum`, `cmp`,
   `dwarfdump --uuid`, `diff -r` of the bundles, `strings` census, `package-compare`.
2. `env_probes.sh` → `env_probes.log`, `P1*.json`, `P2*.json`, `P3-compile.json`, `P4-compile.json`,
   `P4-compile-human.txt`: profile variable, profile `debug`, cwd `.cargo/config.toml` with and without a profile
   section, Python 3.15, and the incomplete-bundle case (license files removed from one crate, then restored; the
   restored directory lists both files again).
3. `nesting_probe.py` → `nesting_probe.log`, `nesting/nesting_results.json`: eight shapes × two interpreters,
   binary search, boundary diagnostics, far-past depths, 3000 flat lets.
4. `nesting_native.py` → `nesting_native.log`, `nesting/nesting_native_results.json`: five at-bound programs
   through `compile --emit-ir`, `verify`, native run (`PATH=/nonexistent`) and reference `run` on both
   interpreters; hand-deepened IR at 256/257/511/512/513/1000 through `verify` and the checker binary directly.
   `nesting_native_bound.py` → `nesting/native_checker_bound.json`: binary search for the exact checker boundary.
5. `registry_scan.py` → `registry_scan.json`; `test_editor.py` on both interpreters → `test_editor-py3*.log`.
6. `race_probes.sh` → `race_probes.log` (R0 warm compile, R1 inconclusive: a warm tiny compile finishes in under
   a second so the directory was created after the bundle, R2 concurrency, R3 inconclusive for the same reason,
   R4 SIGKILL, R5 refusal); `toctou_probe.py` → `toctou_probe.log` (deterministic D8); `sigterm_probe.sh` →
   `sigterm_probe.log` (addendum).
7. `test_compile_hardening.py` and `test_reproducibility.py` on 3.11 → `lane-tests-py311.log`.
8. CLI `--no-notices` on both interpreters → `no_notices_cli.log`.

## Limits

- Identity is shown on one machine and one toolchain installation (Homebrew rustc 1.99.1); not across rustc
  builds or machines, which the receipts do not claim either.
- `CARGO_HOME` differed between the roots, `RUSTC`, `RUSTC_WRAPPER`, `CARGO_BUILD_RUSTC*`, `CARGO_BUILD_TARGET`
  and `$CARGO_HOME/config.toml` were not varied; the first three are stated limits, the last two are covered only
  by D7's reasoning, not by a build.
- The two-root package build used Python 3.11 in both roots (a different setuptools would be a different input,
  not a reproducibility claim under test). The compile was additionally repeated under 3.15.
- The nesting probes cover eight shapes of my own plus the lane's seven; mixed shapes (a `match` inside a list
  inside a call) were not enumerated, and `pattern()` has no recursion to bound.
- Left Undone #3 of the receipt (Python `encode` on foreign deep IR) was not probed (no CLI path).
- `SIGTERM` was delivered to the Python process only; the behaviour of a `SIGTERM` to the whole process group was
  not tried. Concurrency probes used two processes on one filesystem.
- The lane's tests were run on 3.11 only (the receipt reports both interpreters; `test_editor` was run on both).
- Other lanes edit the checkout while I work; the two roots are a snapshot at 05:51 local and their hashes
  describe that snapshot, not HEAD `8f8b89b` and not the final working tree.

## Shared record snippets

For `language/VALIDATION.md` (dated section, by the integrator):

> **2026-10-27 — Independent validation of `reports/compile_hardening_r1.md` (lane `compile_hardening_scrutiny_r1`):
> VAL-F-REPRO, VAL-F-DIAGNOSTICS, VAL-C-IR-VALIDATION.** D6 closed: two clean roots with different cwd, `TMPDIR`,
> `CARGO_HOME` and target and with `RUSTFLAGS`, `CARGO_BUILD_RUSTFLAGS`, `CARGO_ENCODED_RUSTFLAGS` (and in one root
> `CARGO_TARGET_AARCH64_APPLE_DARWIN_RUSTFLAGS`) set to remap-defeating values give one wheel, one normalized sdist,
> one native binary (`f2cdf989…`, one Mach-O UUID) and one 213-file notice bundle; each result names exactly the
> variables cleared and no value; 0 root, home or registry strings in the binary. F2 closed: 86 Rust-emitted codes,
> all registered; registry test scans Rust on both interpreters. Nesting: eight validator shapes agree exactly on
> 3.11.17 and 3.15.1 (explicit `E_LIMIT` with span at the boundary and at 700/1500, never the backstop); at-bound
> programs compile, pass the native checker and agree across engines; the native checker accepts a 513-node chain
> and refuses 514 (`E_IR_LIMIT`), i.e. its documented 0-based 512. Notice bundle written by default, incomplete
> status reported in JSON, human output and the bundle itself. New: D7 `CARGO_PROFILE_*`/cwd `.cargo/config.toml`
> profile overrides change the binary with no field or documented limit naming them; D8 `compile` deletes a
> `<output>.notices/` directory that appeared during the build (reproduced by holding the build lock); D9
> `--no-notices` unrecognized by the CLI (disclosed). Report `validation/compile_hardening_scrutiny_r1/report.md`.

For `language/REMEMBRANCE.md`:

> The D6 fix held under every spelling I could set and under a config file in the operator's directory, and the
> receipt now says which names it swept aside. What this pass found is the same lesson one layer out: Cargo reads
> more than rustflags from the shell and the cwd, and a profile knob changes the binary just as quietly, with a
> receipt that is true but silent. And a cleanup that deletes "the bundle" should first know that it made it.

For root `BUGS_AND_ITERATIONS.md`: D6 and F2 marked verified closed 2026-10-27 by independent validation; new
entries D7 (profile overrides undisclosed), D8 (`compile` rmtree of a directory it did not create), D9
(`--no-notices` not wired) with the repro commands from `env_probes.log` §P1/P2, `toctou_probe.log` and
`no_notices_cli.log`.

## Addendum — interruption during a cold Cargo build (`sigterm_probe.log`)

`SIGTERM` to the `compile` process 12 s into a build against an empty target directory (one `cargo` child
running): exit 143, empty stdout and stderr, no `t6`, no `t6.notices`, and no leftover `cargo`/`rustc` process two
seconds later. A following compile into the same half-built target succeeded and produced the tiny program's
baseline hash `fa2aa862…cf71a89` (the same bytes the shared cache gives), so an interrupted build leaves no output
and does not poison the cache. This closes the gap left by `race_probes.log` §R3, where a warm compile finished
before the signal arrived.
