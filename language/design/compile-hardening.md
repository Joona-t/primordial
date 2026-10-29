# Compile hardening — research, decisions, plan and tests (lane `compile_hardening_r1`)

Recorded 2026-10-27 by Claude on `claude/primordial-language-continue`, before product code.
Four items from the night's validation reports and the owner's decisions: D6 (`RUSTFLAGS`
defeats path remapping, receipt misreports), the default third-party notice bundle beside
every compiled binary (owner: "Yes, by default"), F2 (Rust-emitted diagnostic codes
unregistered), and the frontend's host-bound source nesting limit. Related notes:
`design/reproducibility.md` (dated section added tonight), `design/distribution.md` (dated
section added tonight), `design/native.md`, `design/editor/diagnostic-codes.json`.

## 1. D6 — operator `RUSTFLAGS` silently defeats `--remap-path-prefix`

### Research (measured on this host before any change)

- `native_backend.cargo` ran Cargo with the inherited environment and passed the remap
  flags as `--config build.rustflags=[...]`. Cargo's documented precedence for rustc flags
  is: `CARGO_ENCODED_RUSTFLAGS`, then `RUSTFLAGS`, then `target.<triple>.rustflags` /
  `target.<cfg>.rustflags` from config, then `build.rustflags` from config
  (`CARGO_BUILD_RUSTFLAGS` is the environment spelling of that last one). Only the first
  source found is used; the rest are ignored, not merged.
- Reproduced tonight with the unmodified backend (`reports/compile_hardening_r1/d6/`):
  baseline `binary_sha256 b3c6a20e…` with zero `/.cargo/registry` strings;
  `RUSTFLAGS='--cap-lints=warn'` → `status: compiled`, `ce621dde…`, 255 registry-path
  strings, and the JSON still printed the full `path_remap` table. Same hashes as
  `validation/fgates_revalidation_r1` found.
- Consequence: a config file with `[target.<triple>] rustflags` would defeat the
  `--config build.rustflags` channel as well, with no environment variable set at all.

### Decision

One canonical channel, operator flags cleared and recorded:

1. Every Cargo subprocess the backend starts (checker build, `generate-lockfile`, release
   build) runs with these variables removed from its environment: `RUSTFLAGS`,
   `CARGO_ENCODED_RUSTFLAGS`, `CARGO_BUILD_RUSTFLAGS` and any `CARGO_TARGET_<...>_RUSTFLAGS`.
   The compile result records the names that were present and removed, never their
   values, under `cleared_environment` (a sorted list, possibly empty).
2. The remap flags are handed to Cargo through `CARGO_ENCODED_RUSTFLAGS` (flags joined by
   U+001F), the source with the highest precedence, so no config file can displace them
   either. The result records `rustflags_channel: "CARGO_ENCODED_RUSTFLAGS"`.
3. Refusing to build was the alternative. Clearing was chosen because the owner wants
   builds reproducible regardless of the operator's shell, and because the cleared names
   in the receipt make the behaviour visible rather than silent. There is no override:
   `compile` owns rustc flags; a flag an operator wants must become a backend decision.

Not covered, stated as limits: `RUSTC`, `RUSTC_WRAPPER`, `RUSTC_WORKSPACE_WRAPPER` and
`CARGO_BUILD_RUSTC*` select a different compiler and are not cleared (the result's
`toolchain` field reports `rustc --version` of whatever ran); toolchain-embedded paths
(`/rustc/<commit>`, Homebrew `Cellar`) remain outside the compiler's control as before.

### Tests

`tests/test_compile_hardening.py`: compile the indexer from two clean roots, one with
`RUSTFLAGS='--cap-lints=warn'` and `CARGO_BUILD_RUSTFLAGS` set and the other with
`CARGO_ENCODED_RUSTFLAGS` set to a remap-defeating value, each with its own fresh target
directory; the binaries must be byte-identical, contain no registry or root path, and each
result must list exactly the variables that were set under `cleared_environment` (names
only). A unit test checks `cargo_environment` removes the pattern and nothing else.

## 2. Default notice bundle beside each compiled binary (owner decision)

### Research

- `primordial notices --output DIR` (`notices.py`, owned by the licensing lane; called,
  not edited) builds the bundle from `cargo metadata --offline --locked` in about 0.35 s on
  this host: 213 files, 1.5 MB, status `complete`, two caveats.
- Path-bearing content in the bundle: `third-party-notices.json` carries `output` (the
  absolute bundle path) and `rust_std.sysroot` (the toolchain path). The Markdown inventory
  carries none. Nothing in the bundle carries a timestamp.
- Existing tests compile into temporary directories and never list the output's parent;
  `test_native_build` concurrent builds use `<dir>/0`, `<dir>/1` and the collision test
  pre-creates only the output file.

### Decision

1. Location: a sibling directory named `<output>.notices/` next to the binary
   (`indexer` → `indexer.notices/`). Deterministic, derived from the output path only,
   visibly paired with the binary, and refused like any other output when it already
   exists (`E_HOST_IO "Native output already exists"`), checked before any build.
2. Written by default; `compile_program(..., notices=False)` skips it. The CLI flag is
   `--no-notices`, defined by `distribution_cli.configure_compile(parser)` and wired into
   the compile parser and dispatch in `__main__.py` on 2026-10-27 by
   `licensing_closeout_r1_repair_1` (it was a Left Undone of this lane's receipt).
3. The compile result gains `notices`: `{"path", "status" ("complete"|"incomplete"),
   "sha256", "packages", "unresolved"}` or `null` when skipped. `sha256` is a content hash
   of the bundle tree (sorted relative paths, NUL, file bytes), the same shape as
   `runtime_sources_sha256`. An incomplete bundle is recorded, never a build failure.
4. Determinism: after `build_bundle` returns, the backend rewrites the `output` field of
   `third-party-notices.json` to `.` (the bundle directory itself), so the bundle depends on
   the toolchain and the resolved graph only: two roots, and two output names, produce
   byte-identical bundles (first draft used the directory name and the second compile of
   the same program under another name disagreed; the test caught it). `sysroot` stays: it
   is toolchain identity, the same limit the binary already has. No timestamps exist in the
   bundle, so `SOURCE_DATE_EPOCH` has nothing to normalize there; `package`/`package-compare`
   are unaffected because the bundle is a compile output, not a package input. The `path`
   in the compile result is reported as the output was given (relative stays relative).
5. Failure order: the bundle is written after the binary and the `--emit-*` files. If
   `build_bundle` raises (practically only `E_HOST_IO` on a race for the directory), the
   binary, emitted files and partial bundle are removed and the diagnostic propagates, so
   `compile` keeps its "no partial output" property.

### Tests

Default compile writes `<output>.notices/THIRD-PARTY-NOTICES.md` and
`third-party-notices.json` with `output` equal to the directory name and the result's
`sha256` equal to an independent recomputation; `notices=False` writes no directory and
records `null`; a pre-existing `.notices` directory is refused before any build with no
binary written; two roots (the D6 test above) produce identical bundle hashes;
`configure_compile` parses `--no-notices`. `tests/test_reproducibility.py` gains the bundle
identity assertion in the existing two-root compile test.

## 3. F2 — Rust-emitted diagnostic codes

### Research

Scan of `native_src/src/*.rs` for `"E_[A-Z_]+"` literals (`reports/compile_hardening_r1/`):
86 distinct codes; 15 unregistered in `design/editor/diagnostic-codes.json`: `E_IR_CALL`,
`E_IR_EFFECT`, `E_IR_EXHAUSTIVE`, `E_IR_EXTERN`, `E_IR_FIELDS`, `E_IR_HASH`, `E_IR_MATCH`,
`E_IR_MODULE`, `E_IR_SCHEMA`, `E_IR_SCOPE`, `E_IR_SPAN`, `E_IR_TYPE`, `E_IR_VALUE`,
`E_IR_VERSION`, `E_NATIVE_PANIC`. `E_IR_LIMIT` and `E_IR_OPCODE` were already present.

### Decision

Register the 15 with category `runtime-or-host`, matching the two `E_IR_*` entries already
present (the registry schema `primordial-diagnostic-1` has categories, not prose; message
text is not API). A better category name for representation-validation codes (`format`,
as used for the v0.1 bytecode's `E_FORMAT`) would change existing entries and is left as a
suggestion. Descriptions, derived from the emitting sites in `verify.rs`, `codec.rs`,
`ir.rs` and `cli.rs`:

| Code | Emitted by (grep of `"E_…"` literals, 2026-10-27) | Meaning |
|---|---|---|
| `E_IR_SCHEMA` | `codec.rs`/`cli.rs`/`bin/checker.rs` strict JSON parse and serde decode; `verify.rs` 370, 436, 571, 622, 908–942 | the IR document is not the expected shape: not strict JSON, fields missing or of the wrong kind, wrong node operand count, non-null `data` on `list`/`index`/`if`, malformed type/function/union/record declaration shapes |
| `E_IR_VERSION` | `verify.rs` 739 | `format`/`semantics` are not `primordial-ir-1`/`primordial-general-1` |
| `E_IR_HASH` | `verify.rs` 806 | "Module closure hash mismatch": the recorded `closure_hash` differs from the hash recomputed over the embedded module sources |
| `E_IR_MODULE` | `verify.rs` 758, 780, 799 | invalid or duplicate module identity/imports, cyclic imports, a bundled module unreachable from the entry |
| `E_IR_SCOPE` | `verify.rs` 301, 419, 884, 892, 979 | invalid/reserved binder names, duplicate local binders, duplicate declaration/parameter/effect names, invalid or duplicate members, constructor name conflicts |
| `E_IR_TYPE` | `verify.rs` 48 (generic type failure), 364 | "Expected X, received Y": a node's recorded type differs from the type the checker derives (annotations are not trusted) |
| `E_IR_CALL` | `verify.rs` 495, 498, 501 | unknown function or constructor, a forged call resolution, or call type/operand arity mismatch |
| `E_IR_EFFECT` | `verify.rs` 510, 899 | a call's effects are not declared by the enclosing declaration; an unknown effect name |
| `E_IR_FIELDS` | `verify.rs` 528 | "Record fields differ": a `record` node's fields are not the declared fields exactly once each |
| `E_IR_MATCH` | `verify.rs` 698 | "Invalid/duplicate pattern": an arm's pattern does not fit the scrutinee or repeats |
| `E_IR_EXHAUSTIVE` | `verify.rs` 717 | "Match is not exhaustive" |
| `E_IR_EXTERN` | `verify.rs` 845 | "Invalid foreign signature requirement" on a foreign extern declaration |
| `E_IR_SPAN` | `verify.rs` 290, 295 | a span's module/offset is invalid, or its line/column disagree with its scalar offset |
| `E_IR_VALUE` | `verify.rs` 402 | "Invalid literal": a literal's value does not fit its kind |
| `E_IR_LIMIT` (already registered) | `verify.rs` 329, 384, 744, 761, 830; `bin/checker.rs` 28 | type nesting > 128, expression depth > 512 or > 1 000 000 nodes, module count/closure size, too many foreign externs, document > 64 MiB |
| `E_IR_OPCODE` (already registered) | `verify.rs` 587, 616, 721, 921 | unknown unary/binary operator, node kind or declaration kind |
| `E_NATIVE_PANIC` | `cli.rs` 427 | "Native runtime panicked": the compiled runtime caught a Rust panic and reports it as a diagnostic instead of aborting |

The native checker's resource bound (`E_IR_LIMIT "Expression resource bound exceeded"`,
depth > 512 or > 1 000 000 nodes) is the native side of item 4.

### Tests

`tests/test_editor.py::test_every_code_the_python_package_raises_is_registered` is extended
to scan `primordial/native_src/src/**/*.rs` for `"E_…"` string literals; every code found
must be registered, and the scan must find at least the fifteen above (so an empty scan is a
failure, not a pass).

## 4. Explicit, deterministic source nesting bound

### Research (measured tonight, `reports/compile_hardening_r1/nesting/`)

- `check` accepted every probed shape at depth 256 and 490 on Python 3.11.17 and 3.15.1;
  at 500 the outcome depended on shape: `-( … )` and nested `if` fell to the parser's
  `RecursionError` backstop (`E_LIMIT "Source nesting exceeds parser limit"`, no span),
  nested lists fell to the checker's backstop (`E_LIMIT "Type checking nesting exceeds
  limit"`), parentheses, `!` chains and call chains still passed. Host-bound, shape-bound.
- `compile` at probe depth 256 for `if` and list shapes (which produce IR depth 512: an
  `if` adds a `block` node per level, the list probe adds an `index` node per level) died
  with an uncaught `RecursionError` traceback in `general_ir.node` or the JSON encoder — a
  crash, not a diagnostic. `-( … )` and call chains (IR depth 256) compiled and ran.
- The native checker bounds IR expression depth at 512 and type nesting at 128
  (`verify.rs`). `SPEC-v1.md` states no source expression nesting bound; it states 128 for
  value nesting and 256 for call depth.
- Expression depth and parser recursion are different quantities: `((((1))))` recurses in
  the parser but builds one node; `a[0][0]…` and `1+1+1…` build a deep left spine with no
  recursion. Both must be bounded for determinism.

### Decision

`MAX_NESTING = 256` in `general/parser.py`, applied twice:

1. Parser recursion: `Parser.expr` keeps a depth counter; entering the 257th nested
   expression is `E_LIMIT "Source nesting exceeds 256"` at that expression's token.
   Covers parentheses, unary chains, nested `if`/`match`, calls, lists and records before
   any host `RecursionError` can occur (the parser spends at most two Python frames per
   level, so 256 levels sit far below CPython's default 1000 on 3.11 and 3.15).
2. Expression tree depth: after a declaration body is parsed, an iterative walk (the same
   child enumeration as `evaluator.expression_nesting`) measures the deepest chain; a node
   at depth 257 is `E_LIMIT "Source nesting exceeds 256"` at that node's token. Covers
   postfix and binary spines. The walk is a stack loop, so it cannot itself recurse.

Why 256 and not 512: IR depth ≤ 256 keeps `general_ir.encode` and `json.dumps` within the
default host limits on both interpreters (measured: 256 compiles, 512 crashes), matches
the language's call-depth constant, and is strictly below the native checker's 512, so no
IR this frontend emits can reach `E_IR_LIMIT` on depth. The discrepancy is deliberate and
documented: the native checker accepts IR of depth 257–512 from other producers; the
frontend never produces it. Blocks count as one level each (the `block` node), so the
bound is on IR depth, not on source characters.

Type annotations are a third recursion: the first test run found `[[[…]]]` at depth 520
falling to the parser backstop through its 520-deep `List<List<…>>` type, not through the
expression. `MAX_TYPE_NESTING = 128` bounds `Parser.type_` the same way (`E_LIMIT "Type
nesting exceeds 128"`, at the token), equal to the native checker's type bound, so the two
agree exactly there: 128 nested `List<…>` pass both, 129 fail both. The speculative
`name<…>` parse in `expr` restores the type depth when it backs out. (This held for
annotations only; §7 D12 extends the same bound to inferred types.)

Measured boundaries after the change (identical on 3.11.17 and 3.15.1; `reports/
compile_hardening_r1/nesting/`): `(((1)))` 255 ok / 256 rejected (parser recursion);
`1+1+…` 255 terms ok / 256 rejected (tree depth); `!…true` and `f(f(…))` 254 / 255 (tree
depth: body block + chain + literal); `-( … )` 127 / 128 (two parser levels per source
level); nested `if` 127 / 128 (`if` + `block` per level); `[[…]]` and `xs[0][0]…` 127 / 128
(type bound first). Every rejection carries a span, and at 600 and 812 levels the explicit
checks still fire, never a `RecursionError`.

Both `RecursionError` backstops stay as last resort for shapes not yet imagined; the tests
assert they are not what fires for the probed shapes. `frontend.py` (the v0.1 grammar) has
no nesting; it is unchanged. `general/parser.py` is touched because the recursion lives
there; the edit is the two constants, the two counters and the walk, recorded in the receipt.

### Tests

Same program at depth 256 checks, compiles and runs on 3.11 and 3.15; at 257 `check`
rejects with identical code, message, line and column on both interpreters, for parser
recursion shapes and for spine shapes; the IR of the depth-256 program passes the native
checker (`primordial verify` on `--emit-ir` output); a hand-deepened IR at 513 is refused by
the native checker with `E_IR_LIMIT` if the verifier's other checks allow the splice (else
the discrepancy is recorded from the source bound alone).

## 5. Repair round 1 (2026-10-27, lane `compile_hardening_r1_repair_1`) — D7, D8, D9

Findings of `validation/compile_hardening_scrutiny_r1/report.md`, each reproduced on the shared
cache before any change (`reports/compile_hardening_r1_repair_1.md` has the commands and hashes).

### D7 — profile overrides from the environment and from config files

Research. `CARGO_PROFILE_RELEASE_OPT_LEVEL=1` turned the tiny program's baseline `ff927d7d…`
into `1a8d3404…` with `cleared_environment: []`; a `.cargo/config.toml` in the operator's cwd
with `[profile.release] opt-level = 1` gave the same `1a8d3404…`. Cargo discovers config files
from its working directory upward and the backend ran it from the operator's directory with
`cwd=None`; `$CARGO_HOME/config.toml` is read from anywhere. Config and variables both outrank
the staged manifest's `[profile.release]`; only `--config` on the command line outranks them
(Cargo's documented precedence: command line, then environment, then config files, then the
manifest).

Decision, three parts, one table:

1. `CARGO_PROFILE_*` joins the cleared pattern (`CLEARED_VARIABLES`, formerly
   `RUSTFLAGS_VARIABLES`): removed from every Cargo child environment and named under
   `cleared_environment`, values never recorded. Same treatment as the rustc-flag spellings.
2. Every Cargo call runs from the directory of the manifest it builds (`cwd=root` for the
   checker, `cwd=stage` for `generate-lockfile` and the release build). The operator's cwd
   hierarchy is no longer on Cargo's search path.
3. `RELEASE_PROFILE` makes the release profile explicit: `opt-level=3`, `debug=0`,
   `split-debuginfo="off"`, `strip="debuginfo"`, `debug-assertions=false`,
   `overflow-checks=false`, `lto=false`, `panic="unwind"`, `incremental=false`,
   `codegen-units=16`, `rpath=false` — Cargo's `release` defaults with debuginfo and incremental
   off. The table is written into the staged manifest and passed again as `--config
   profile.release.<key>=<value>` arguments, so a `[profile.release]` table in
   `$CARGO_HOME/config.toml` or in any `.cargo/config.toml` above the target root cannot change
   these keys. The compile result records the table as `release_profile`.

Measured consequence (bisect over the shared cache, `reports/compile_hardening_r1_repair_1/`):
the `--config` channel and the cwd change alone leave the binary byte-identical (`ff927d7d…`
with only the old `debug`/`incremental` keys pinned), and so do explicit `opt-level`, `strip`,
`debug-assertions`, `overflow-checks`, `lto`, `panic` and `rpath`. Explicit `codegen-units=16`
and explicit `split-debuginfo` change the hash (`92b03bae…`, `cf8c5003…`) with the same codegen
settings: Cargo hashes an explicitly set value into `-C metadata` differently from an unset one.
With the full table the baseline for this runtime snapshot is `e7a67edc…`; the two-root identity
claim is unaffected (both roots now pin the same table), and the move happens once.

Stated limits (not closed): a config file's `[profile.release.package.<crate>]` or
`[profile.release.build-override]` table is not pinned (the backend would have to enumerate the
graph); `$CARGO_HOME/config.toml` and the target root's ancestors are still read for every other
key (`[net]`, `[build] target-dir`, `[target.<triple>] linker`, …); `RUSTC`, `RUSTC_WRAPPER`,
`RUSTC_WORKSPACE_WRAPPER` and `CARGO_BUILD_RUSTC*` remain as before. Tests:
`test_cargo_environment_clears_profile_overrides_and_records_names_only` (unit) and
`test_operator_profile_overrides_do_not_change_the_binary_and_are_recorded` (three channels: the
variables, a cwd config file, and a config file above a fresh target root, which is a cold build
and the one case only the pins can hold).

### D8 — a `<output>.notices/` directory this compile did not create was deleted

Research. Reproduced with the validator's method: hold the build lock, start `compile`, create
`<output>.notices/keep.txt` and `sub/more.txt` while it waits, release. `build_bundle` refused
correctly (`E_HOST_IO "Notice bundle output already exists"`), then `compile_program`'s cleanup
ran `shutil.rmtree(bundle)` and the operator's files were gone.

Decision. `write_notices` now claims the directory itself with an exclusive `mkdir` (the atomic
point; `FileExistsError` → the same `E_HOST_IO`), builds the bundle in a `.staging` child of the
directory it created, moves the children up one level and removes the child; `notices.build_bundle`
(which refuses an existing output) is unchanged and the layout and content hash of the bundle are
unchanged (`52f19d9e…` before and after). Only the directory that `mkdir` created is ever removed,
by the function that created it, on any failure after the claim. `compile_program`'s cleanup no
longer touches the bundle path; it removes the binary and `--emit-*` files it wrote. Failure order
of §2 item 5 stands (bundle after binary). Tests:
`test_bundle_directory_appearing_during_the_build_is_refused_and_left_intact` (the rival is
created inside the build lock through a patched `build_lock`, deterministic) and
`test_failed_bundle_write_removes_only_what_this_compile_created` (a patched `build_bundle` that
fails after writing a file).

### D9 — `--no-notices` not accepted by the CLI

Not reproducible in the working tree at the time of this repair: `compile tiny.prm --output x
--no-notices --json` on 3.11.17 and 3.15.1 exits 0 with `"notices": null` and no directory, and
`compile --help` lists the option. `__main__.py` calls `distribution_cli.configure_compile` and
passes `notices=notices_enabled(args)`; §2 above and `design/distribution.md` record the wiring by
lane `licensing_closeout_r1_repair_1` after the validator's snapshot. The existing test
`test_cli_compile_writes_the_bundle_by_default` exercises the flag through the CLI. No product
change by this repair.

## 6. Repair round 2 (2026-10-27, lane `compile_hardening_r1_repair_2`) — D10

### D10 — a target triple made `compile` copy and certify the previous program's binary

Research. Reproduced with the validator's method in a fresh target directory before any change
(`reports/compile_hardening_r1_repair_2/repro_d10.log`): with `CARGO_BUILD_TARGET=aarch64-apple-darwin`
set from the start, the checker was built into `<target>/aarch64-apple-darwin/debug/` and the
backend looked in `<target>/debug/`: `E_HOST_IO "[Errno 2] No such file or directory: …"`. After a
normal compile of `x.prm` (42, binary `1013ea38…`), compiling `y.prm` (7) with the variable set
returned `status: compiled`, `binary_sha256 1013ea38…` (x's bytes), y's closure hash and
`cleared_environment []`; the output printed `value: 42` and was byte-identical to x's binary, while
Cargo had written y's real binary to `<target>/aarch64-apple-darwin/release/primordial-program`.
The config spelling, `[build] target = "aarch64-apple-darwin"` in a `.cargo/config.toml` above the
target root, did the same (`x1_and_neutrality.log`). The cause is one assumption: the backend
computed the artifact path (`<target>/release/primordial-program`, `<target>/debug/primordial-native-checker`)
instead of asking Cargo, and a target triple moves every artifact into a per-triple directory.

Two fixes were possible. Pinning `--target <host>` on the command line, the D7 pattern, was
measured first: y built through the triple is `355d4aec…`, y built for the default target is
`792861da…`, so the pin is not hash-neutral (Cargo hashes the compile kind into `-C metadata`),
it would move the baseline and force a cold rebuild of the release graph in every cache, and it
changes how rustflags reach build scripts. Reading the artifact path from Cargo's own report
is hash-neutral (`after_d10.log` A1: byte-identical to the pre-change binary) and removes the
assumption rather than defending it.

Decision, three parts:

1. Every Cargo build the backend runs passes `--message-format=json-render-diagnostics`
   (`native_backend.ARTIFACT_REPORT`): Cargo reports each unit it built or found up to date as
   one JSON line on stdout, rustc diagnostics stay rendered on stderr, so `E_NATIVE_BUILD` on
   failure carries the same text as before. `built_executable(report, name, target)` returns the
   `executable` of the one `compiler-artifact` message whose target is the binary `name`; zero
   or several reports, a report that is not JSON, an executable outside the `--target-dir` given
   to this build, or one that does not exist are each `E_NATIVE_BUILD` with a named cause (no new
   diagnostic code). The checker and the program binary are both located this way; no path is
   assumed anywhere.
2. `CARGO_BUILD_TARGET` joins `CLEARED_VARIABLES`: removed from every Cargo child environment and
   named under `cleared_environment`, value never recorded. `compile` builds for Cargo's default
   target; an operator variable selecting another triple is cleared, like the rustc-flag and profile
   spellings. `CARGO_TARGET_DIR` and `CARGO_BUILD_TARGET_DIR` stay as they are: `--target-dir` on
   the command line already outranks them (the validator's C4).
3. The copied bytes belong to this build by construction: Cargo names the artifact of the unit it
   just produced or verified fresh for exactly this staged `src/main.rs`; the backend copies that
   file and hashes the copy. No mtime or build-id heuristic was added.

Measured after the change (`after_d10.log`): the normal compile is byte-identical to the
pre-change binary (hash-neutral); `y.prm` with the variable set gives the clean host build
`792861da…` with `cleared ['CARGO_BUILD_TARGET']` and prints 7; the config spelling gives the
per-triple build `355d4aec…`, prints 7 and is not the previous program's binary; a fresh cache with
the variable set from the start compiles (no errno); a fresh cache with the config file and the
previous program's real binary planted at the formerly assumed path yields the new program's binary
and leaves the decoy untouched.

Stated limit (new, disclosed): a `[build] target` key in a config file Cargo reads
(`$CARGO_HOME/config.toml`, the target root's ancestors) still selects the triple. The artifact is
then the correct one for this program, but a host triple spelled out this way produces a different
hash from the default build (`355d4aec…` vs `792861da…` above) with nothing in the result naming
the cause, and a foreign triple with an installed standard library would produce a foreign binary
reported as compiled. This joins the per-package and build-override profile tables as a config-file
limit; closing it means pinning `--target <host>` at the cost measured above, an owner decision.

Tests (`tests/test_compile_hardening.py`): `test_cargo_environment_clears_the_build_target_variable_and_records_its_name_only`
(unit), `test_built_executable_is_the_one_cargo_reports_and_nothing_else` (synthetic reports: the
bin unit of the named target fresh or rebuilt, the lib unit of the same name ignored; zero, two,
outside-target, absent and non-JSON reports refused with `E_NATIVE_BUILD`) and
`test_build_target_settings_never_yield_a_stale_binary` (variable spelling on the shared cache:
cleared, named, clean host hash, prints 7; config spelling in a fresh target root with the previous
program's real binary planted at the assumed path: cold build succeeds from an empty cache, the
output is the new program's binary, the decoy is untouched, the artifact exists where Cargo put it).

## 7. Repair round 3 (2026-10-27, lane `compile_hardening_r1_repair_3`) — D11, D12

Findings of `validation/compile_hardening_revalidation_r2/report.md`, each reproduced before any
change (`reports/compile_hardening_r1_repair_3.md` has the commands and hashes).

### D11 — incremental compilation outranks the pinned profile

Research. Cargo's profile reference says the `incremental` key "can be overridden globally with
the `CARGO_INCREMENTAL` environment variable or the `build.incremental` config variable"; the
config reference lists `build.incremental` with environment spelling `CARGO_BUILD_INCREMENTAL`.
So the one profile key §5 pinned both in the manifest and through `--config
profile.release.incremental=false` had two channels above it, neither cleared, neither pinned.
Reproduced in a fresh target root (`repro_d11.log`, runtime sources `d9778146…`): control
`1ba88753…`; `CARGO_INCREMENTAL=1`, `CARGO_BUILD_INCREMENTAL=true` and `[build] incremental =
true` in a `.cargo/config.toml` above the target root each gave `b31d6288…`, every result saying
`release_profile.incremental: false` and `cleared_environment: []`, with `target/release/
incremental/` appearing. Both binaries compute 7; the program is right and the receipt is wrong.

Decision, two parts, the §5 pattern:

1. `CARGO_INCREMENTAL` and `CARGO_BUILD_INCREMENTAL` join `CLEARED_VARIABLES`: removed from every
   Cargo child environment and named under `cleared_environment`, values never recorded.
2. `BUILD_CONFIG = {'incremental': False}` and `build_config()` → `--config
   build.incremental=false`, passed to the program build beside `release_profile_config()`.
   `--config` outranks every config file for the same key, so a `[build] incremental` table in
   `$CARGO_HOME/config.toml` or above the target root cannot re-enable it. The `release_profile`
   table in the result is now the build's profile, not only the manifest's.

The checker's own debug build is not pinned (its bytes are not part of the result; the dev
profile keeps Cargo's default), but it runs with the same cleared environment.

Measured after the change (`after_d11.log`, same target root, warm): the clean control is
byte-identical to the pre-change control (`1ba88753…`: the pin is hash-neutral, no baseline move,
warm caches stay warm); `CARGO_INCREMENTAL=1` → `1ba88753…`, `cleared ['CARGO_INCREMENTAL']`;
`CARGO_BUILD_INCREMENTAL=true` → `1ba88753…`, `cleared ['CARGO_BUILD_INCREMENTAL']`; the config
spelling above the target root → `1ba88753…`, `cleared []`; `target/release/incremental/` keeps
only the two entries the pre-change probe wrote (mtimes 12:11 local; nothing after the fix touched
it). A config file is still not an environment variable, so the config spelling is defeated, not
recorded; that is the same disclosure as §5's profile tables.

Tests (`tests/test_compile_hardening.py`): `test_cargo_environment_clears_incremental_spellings_and_pins_build_incremental`
(unit: both spellings cleared and named, neighbours kept, `build_config()` is the one pin) and
`test_operator_profile_overrides_do_not_change_the_binary_and_are_recorded` gains the two
variables and `incremental = true` in both config files (cwd and above a fresh target root), asserts
the clean hash, the names, and that no `release/incremental/` directory exists after the cold build.

### D12 — the type bound guarded annotations, not inferred types

Research. §4 says the type bound is "equal to the native checker's"; the receipt said "128 passes
both, 129 fails both". That was true of annotations, which `Parser.type_` bounds as it parses
them, and false of types the checker infers: `let v = [[[…]]]` 129 deep has no annotation, so no
parser counter sees its `List<List<…>>` type; `check` accepted it, both interpreters ran it to
`value 1`, and `compile` was refused by the native checker (`E_IR_LIMIT "Type nesting exceeds128"`,
exit 1, nothing written), because the native checker bounds every node's `type` field. Reproduced
(`repro_d12.log`): 128 checks, runs and compiles; 129 checks and runs on 3.11.17 and 3.15.1 and
is `E_IR_LIMIT` at compile.

Decision. One check at the one place every IR type passes through: `Checker.expr` ends by
calling `parser.check_type_nesting(ty, token)` before it stores `e.typ`. Every `type` field the IR
carries is either an expression's type (now bounded there) or a parsed annotation (bounded by
`Parser.type_`); declaration members, results and explicit type arguments are annotations. The
walk is a stack loop, counts like `Parser.type_` and the native checker (outer type at depth 0,
a node at depth 129 is refused), and reports `E_LIMIT "Type nesting exceeds 128"` at the
expression's token, the annotation's code and message, so the two spellings of one limit read
the same. No new diagnostic code. The alternative the validator named, documenting the native
bound as binding for unannotated values, would have left `check` accepting programs `compile`
refuses; the reference checker is supposed to be the stricter of the two, so it was not taken.

Measured after the change (`after_d12.log`): 128 checks, runs on both interpreters and compiles;
129 is `E_LIMIT "Type nesting exceeds 128"` from `check`, `run` (both interpreters) and `compile`
alike, empty stderr, nothing written. Cost: one walk of each expression's type; types are a few
nodes deep except in programs built to probe the bound.

Tests (`tests/test_compile_hardening.py`): `test_inferred_type_nesting_is_bounded_like_annotations`
(three inferred shapes: bare list literal, an at-bound annotated parameter wrapped one more level,
a generic call whose result is one level deeper than its explicit type argument; at the bound ok and
the IR passes the native checker; one past it `E_LIMIT` with the annotation's message and a span
from the API and from `check` and `run` on every interpreter, empty stderr).
