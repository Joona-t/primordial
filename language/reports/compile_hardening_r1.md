# Receipt — lane `compile_hardening_r1` (implementer: Claude, 2026-10-27, second machine)

Branch `claude/primordial-language-continue`, working tree only; nothing committed, added or
stashed by this lane. Design written first: `design/compile-hardening.md` (new) plus dated
sections in `design/reproducibility.md` and `design/distribution.md`. Evidence under
`reports/compile_hardening_r1/`. Every claim below names the command that produced it; the
receipts of other lanes were treated as claims and re-measured where this lane depended on them.

## Summary

Four items, all implemented and self-tested through the real CLI on Python 3.11.17 and 3.15.1
with Rust 1.99.1 (Homebrew), one open wiring item left for the integrator:

1. **D6 closed (operator rustc flags).** Reproduced first with the unmodified backend:
   `RUSTFLAGS='--cap-lints=warn'` turned baseline `b3c6a20e…` into `ce621dde…` with 255
   registry-path strings while the receipt still claimed the remap. Now every Cargo subprocess
   runs with `RUSTFLAGS`, `CARGO_ENCODED_RUSTFLAGS`, `CARGO_BUILD_RUSTFLAGS` and
   `CARGO_TARGET_*_RUSTFLAGS` removed; the backend's remap flags travel in
   `CARGO_ENCODED_RUSTFLAGS` (highest precedence); the result records `cleared_environment`
   (names only) and `rustflags_channel`. Three CLI compiles under three flag spellings and one
   clean produce one hash (`0c90b7ac…`) with zero registry strings; the channel change itself
   leaves the binary byte-identical to the old `--config` channel (checked by monkeypatch).
2. **Notice bundle by default (owner decision).** `compile` writes `<output>.notices/` beside
   the binary via `notices.build_bundle` (not edited); the result's `notices` field records
   path, status, content hash, package and unresolved counts, or `null` when skipped
   (`compile_program(..., notices=False)`). The bundle is root- and name-independent (its
   JSON `output` field is rewritten to `.`); two fresh roots, one under `RUSTFLAGS`, give
   identical binaries and identical bundles. `--no-notices` is defined in
   `distribution_cli.configure_compile` but **not wired**: the compile parser and dispatch
   live in `__main__.py`, which this lane does not own (Left Undone, two lines).
3. **F2 closed (Rust-emitted codes).** 15 codes registered; the registry test now also scans
   `native_src/src/**/*.rs`: 86 Rust codes, 0 unregistered. Descriptions in the design note.
4. **Explicit nesting bound.** `MAX_NESTING = 256` (parser recursion and expression tree depth)
   and `MAX_TYPE_NESTING = 128` (type annotations, equal to the native checker) in
   `general/parser.py`; rejections are `E_LIMIT "Source nesting exceeds 256"` / `"Type nesting
   exceeds 128"` with a span, identical on both interpreters for every probed shape, and never
   a `RecursionError` backstop. Before the change `compile` at IR depth 512 died with an uncaught
   traceback; at the new bound the program checks, compiles, runs natively and passes the native
   checker, whose own bound (512) is shown wider by a hand-spliced IR (depth 402 accepted, 602
   `E_IR_LIMIT`). `general/parser.py` was touched because the recursion lives there (recorded).

## Implemented

### D6 — `native_backend.py`

- `RUSTFLAGS_VARIABLES` (regex over the four spellings), `RUSTFLAGS_CHANNEL = 'CARGO_ENCODED_RUSTFLAGS'`,
  `cargo_environment(rustflags=None, environ=None) -> (env, cleared)`.
- `cargo(args, cwd=None, rustflags=None)` passes the sanitized environment to every Cargo call
  (checker build, `generate-lockfile`, release build). The release build no longer passes
  `--config build.rustflags=…`; flags go through the channel, joined by U+001F.
- `compile_program` result gains `rustflags_channel` and `cleared_environment` (sorted names present
  in `os.environ` at compile time; values are never recorded).

### Notice bundle — `native_backend.py`, `distribution_cli.py`

- `notices_path(output)` → `<output>.notices` (sibling directory, same parent, name + suffix).
- `tree_hash(root)`: SHA-256 over sorted relative paths + NUL + bytes (the `runtime_hash` shape).
- `write_notices(bundle)`: calls `notices.build_bundle`, rewrites the record's `output` to `.`,
  returns `{path, status, sha256, packages, unresolved}`.
- `compile_program(..., notices=True)`: the bundle directory is claimed with the other outputs
  (distinctness, existence, parent checks → the same `E_HOST_IO` messages, before any build);
  written after the binary and `--emit-*` files; if `build_bundle` raises, binary, emitted files and
  partial bundle are removed and the diagnostic propagates. Result field `notices` (dict or `null`).
- `distribution_cli.configure_compile(parser)` adds `--no-notices`; `notices_enabled(args)` reads it
  (default `True`, also for a namespace without the attribute).

### F2 — `design/editor/diagnostic-codes.json`, `tests/test_editor.py`

- Appended (sorted, canonical `indent=2` form verified before writing): `E_IR_CALL`, `E_IR_EFFECT`,
  `E_IR_EXHAUSTIVE`, `E_IR_EXTERN`, `E_IR_FIELDS`, `E_IR_HASH`, `E_IR_MATCH`, `E_IR_MODULE`,
  `E_IR_SCHEMA`, `E_IR_SCOPE`, `E_IR_SPAN`, `E_IR_TYPE`, `E_IR_VALUE`, `E_IR_VERSION`,
  `E_NATIVE_PANIC`, each `runtime-or-host` (matching the two `E_IR_*` entries already present).
  The file had one other append tonight (`E_LOCK_REQUIRED`, another lane); re-read immediately before
  the edit; 154 codes after.
- `test_every_code_the_python_package_raises_is_registered` now also scans the Rust sources for
  `"E_…"` literals, requires the 17 IR/panic codes to be found (an empty scan fails) and asserts none
  is unregistered.

### Nesting — `general/parser.py` (minimal, recorded touch outside the owned list)

- `MAX_NESTING=256`, `MAX_TYPE_NESTING=128`; `Parser.depth` counter in `expr()` (+1 on entry, check,
  −1 before the single return); `Parser.type_depth` counter in `type_()` with restore in the
  speculative `name<…>` rollback; `check_nesting(body)` iterative walk over each `fn`/`task` body
  (same child enumeration as `evaluator.expression_nesting`), failing at the first node past the
  bound with that node's token. Both `RecursionError` backstops retained. `frontend.py` (v0.1
  grammar, no nesting) unchanged.

### Documentation

- `design/compile-hardening.md` (new): research, decisions, tests for all four items, the
  description table for the Rust codes, measured boundaries.
- `design/reproducibility.md`, `design/distribution.md`: dated 2026-10-27 sections.
- `README.md`: the compile paragraph now states the cleared variables, the recorded fields and the
  default `<output>.notices/` bundle, and says plainly that `--no-notices` awaits wiring; the
  "ship the notices bundle" sentence points at the compile output.

## Left Undone

1. **`--no-notices` CLI wiring** (owner decision names the flag). `__main__.py` is modified by
   another lane tonight and is not in this lane's list. The integrator's patch is two lines:
   in the parser loop, after `command.add_argument('--emit-rust', …)`:
   `if distribution_cli: distribution_cli.configure_compile(command)`;
   in the dispatch: `result=compile_program(program,args.output,emit_ir=args.emit_ir,emit_rust=args.emit_rust,notices=distribution_cli.notices_enabled(args) if distribution_cli else True)`.
   Then `tests/test_compile_hardening.py::test_cli_compile_writes_the_bundle_by_default` can gain a
   `--no-notices` CLI case, and the README sentence that says "takes effect once … wires it" should
   be shortened to "`--no-notices` skips it". Until then the default bundle works through the CLI and
   skipping works through the library only; the flag is not accepted by the CLI (so nothing is
   silently ignored).
2. **`SPEC-v1.md`** states no expression nesting bound; a sentence is proposed under Shared record
   snippets. Not owned by this lane.
3. **`general_ir.encode` / `json.dumps`** still raise an uncaught `RecursionError` for IR deeper than
   the host limit (observed at IR depth 512 before the change). With the frontend bound at 256 this is
   unreachable from source; it remains reachable for IR documents from other producers handed to the
   Python side. `general_ir.py` is not owned here.
4. **Registry categories.** The `E_IR_*` codes are registered as `runtime-or-host` for consistency
   with the two existing entries; `format` (used by the v0.1 `E_FORMAT`) describes representation
   validation better and would need the two existing entries changed. Suggestion only.
5. **Not cleared:** `RUSTC`, `RUSTC_WRAPPER`, `RUSTC_WORKSPACE_WRAPPER`, `CARGO_BUILD_RUSTC*`,
   `CARGO_TARGET_DIR`, `CARGO_HOME`. They select the compiler or the registry location; `toolchain`
   and `path_remap` report them. Documented as limits, not changed.
6. **`tests/test_distribution.py`** (not owned) compiles through the installed wheel and now also
   writes `indexer-native.notices/` in its scratch directory; it was not run by this lane (not in the
   lane's list). The integrator's full suite covers it.
7. The native checker's bound on IR depth (512) stays wider than the frontend's (256) by decision;
   no Rust change was made (not owned, and the gap is the documented safe direction).

## Files Changed

Owned and edited:
- `language/primordial/native_backend.py` (+92/−18: environment sanitizing, channel, notice bundle, result fields)
- `language/primordial/distribution_cli.py` (+14: `configure_compile`, `notices_enabled`)
- `language/design/editor/diagnostic-codes.json` (+16 lines: 15 codes, appended, sorted)
- `language/tests/test_editor.py` (+13: Rust-source scan in the registry test)
- `language/tests/test_reproducibility.py` (+20/−2: `RUSTFLAGS` on one root, `cleared_environment`, bundle identity)
- `language/tests/test_native_execution.py` (+8: one test appended at the end)
- `language/tests/test_compile_hardening.py` (new, 13 tests)
- `language/design/compile-hardening.md` (new), `language/design/reproducibility.md` (+32), `language/design/distribution.md` (+25)
- `language/README.md` (+24/−3, compile paragraphs only)
- `language/reports/compile_hardening_r1.md` (this file), `language/reports/compile_hardening_r1/` (evidence, 176 KB, home paths written as `~`)

Touched outside the owned list, strictly required and minimal:
- `language/primordial/general/parser.py` (+32/−6: two constants, two counters, `check_nesting`)

Not changed: `language/primordial/frontend.py` (owned, not needed), `notices.py`, `__main__.py`,
`general_ir.py`, `general/checker.py`, `general/evaluator.py`, Rust sources, SPEC, VALIDATION,
REMEMBRANCE, plan, BUGS_AND_ITERATIONS, ops/STATUS, ops/RESUME.

## Verification (exact commands and results)

Environment for every command: `cd ~/Documents/primordial`,
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
`PYTHONPATH=language` (absolute when run from elsewhere); `python3.11` is
`~/.local/bin/python3.11` (3.11.17), `.venv/bin/python` is 3.15.1; rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew).
Scratch under `/private/tmp/compile_hardening_r1/`. Disk never fell below 14 GiB free.

### D6 before the change (`reports/compile_hardening_r1/d6/`)

| Command | Result |
|---|---|
| `python3.11 -m primordial compile language/apps/indexer.prm --output …/baseline/indexer --json` | `binary_sha256 b3c6a20e172cc3faa1b6a7d85f9638c6f52413002dca65984d061db13dc9ada2`, `runtime_sources_sha256 1c21b5f5…`; `strings indexer \| grep -c /.cargo/registry` → **0** (`compile-before-change.json`) |
| same with `RUSTFLAGS='--cap-lints=warn'` | `status compiled`, `binary_sha256 ce621dde1d9d3ba9d525d2f26f9fb805744f0cb2253dd590f4ff8668de1c9672`, full `path_remap` printed; registry strings → **255** (`compile-rustflags-before-change.json`). The validator's hashes, reproduced. |

### D6 after the change (same directory, `*-after-change.json`; run from `/private/tmp/compile_hardening_r1/d6/after`)

Other lanes changed `native_src/src/cli.rs` and `durable.rs` meanwhile (`runtime_sources_sha256` is now
`d01ccf28…`), so the after-change hash is not comparable with the before-change baseline; the three
after-change builds and the channel-equivalence build are comparable with each other.

| Command | Result |
|---|---|
| `python3.11 -m primordial compile ~/…/apps/indexer.prm --output indexer-clean --json` | `0c90b7acc5795c1490184b3b5fbe60049b6ef8e3ff026797ee85b99dd1cb7f4b`, `cleared_environment []`, `rustflags_channel CARGO_ENCODED_RUSTFLAGS`, `notices {path indexer-clean.notices, status complete, sha256 52f19d9e…, packages 116, unresolved 0}` |
| `RUSTFLAGS='--cap-lints=warn' CARGO_BUILD_RUSTFLAGS='-Cdebuginfo=2' python3.11 -m primordial compile … --output indexer-rustflags --json` | same `binary_sha256 0c90b7ac…`; `cleared_environment ["CARGO_BUILD_RUSTFLAGS", "RUSTFLAGS"]`; same bundle hash |
| `CARGO_ENCODED_RUSTFLAGS='--cap-lints=warn' python3.11 -m primordial compile … --output indexer-encoded --json` | same hash; `cleared_environment ["CARGO_ENCODED_RUSTFLAGS"]`; same bundle hash |
| `strings <each binary> \| grep -c '/.cargo/registry'` and `grep -c "$HOME"` | **0 and 0** for all three |
| `diff -r indexer-clean.notices indexer-rustflags.notices`; same vs `indexer-encoded.notices` | identical (213 files each; `"output": "."`) |
| `python3.11 reports/compile_hardening_r1/d6/channel_equivalence.py` (monkeypatches `cargo` to the old `--config build.rustflags` channel, same cleared environment) | old channel `0c90b7ac…` == new channel `0c90b7ac…` → **identical**: the channel change does not alter the binary (`channel-equivalence-after-change.json`) |

### Nesting (`reports/compile_hardening_r1/nesting/`, probe script included)

| Command | Result |
|---|---|
| `python3.11 nesting_probe.py paren,list,neg,not,call,if 100,…,500 check` (before) | 3.11 and 3.15 alike: all shapes ok through 490; at 500 `neg`/`if` → backstop `"Source nesting exceeds parser limit"`, `list` → checker backstop `"Type checking nesting exceeds limit"`, `paren`/`not`/`call` still ok (`nesting_probe_check_before.log`) |
| `… if,list,neg,call 256 compile` (before) | `if` and `list` (IR depth 512): **uncaught `RecursionError` traceback** in `general_ir.node` / `json.encoder`; `neg`, `call` (IR depth 256): compiled (`nesting_probe_compile_256_before.log`) |
| `… neg,call,if 256,257 run` (before) | all `complete` on both interpreters (`nesting_probe_run_before.log`) |
| `… paren,neg,not,call,list,if 127,128,129,254,255,256,257,600 check` (after) | identical on 3.11 and 3.15: `paren` 255 ok / 256 `E_LIMIT "Source nesting exceeds 256"`; `not`, `call` 254 / 255; `neg`, `if` 127 / 128; `list` 127 / 128; 600 → explicit `E_LIMIT` everywhere, no backstop (`nesting_probe_check_after.log`) |

### Test files (logs in `reports/compile_hardening_r1/tests/`)

| Command | Result |
|---|---|
| `python3.11 -m unittest language.tests.test_compile_hardening -v` run 1 | **FAILED (failures=10, errors=1)**, 13.0 s: my expectations, not product defects — temp-path `source` in cross-interpreter comparison; `list`/`index` shapes falling to the *type* backstop (led to `MAX_TYPE_NESTING`); `path` reported as given, not absolute; bundle hash depended on the output name (led to `output: "."`); the splice test's own `-(` chain exceeded the new bound; indexer copied without its modules. Retained: `test_compile_hardening-py311-run1.log` |
| run 2 | **FAILED (failures=2, errors=1)**, 17.2 s: splice test's `json.dumps` of an 802-deep document hit the host limit (test scaffolding now raises it); `list` cross-interpreter message; two-root `path`. Retained: `…-run2.log` |
| run 3 | **Ran 13 tests in 22.011s — OK** (`…-run3.log`) |
| `.venv/bin/python -m unittest language.tests.test_compile_hardening -v` | **Ran 13 tests in 34.829s — OK** (`…-py315-run1.log`) |
| `python3.11 -m unittest discover -s language/tests -p test_editor.py -v` | **13 tests, OK**, 2.2 s (3.11); **13, OK**, 2.6 s (3.15) |
| `… -p test_native_execution.py -v` | **9, OK** before the appended test (3.11); **10, OK** 5.9 s (3.11) and **10, OK** 7.1 s (3.15) after |
| `… -p test_reproducibility.py -v` (two fresh roots, fresh target dirs, one root under `RUSTFLAGS`) | first run after the change **FAILED (failures=1)**: my `path` expectation (`test_reproducibility-py311.log`, retained); then **6 tests, OK**, 59.5 s (3.11, `…-run2.log`) and **6, OK**, 62.4 s (3.15) |
| `python3.11 - <<EOF …` registry check (`rust-codes-registry-check.json`) | 86 Rust codes, 154 registered, `unregistered: []` |

What the 13 new tests establish, each through the real backend or CLI: `cargo_environment` removes
exactly the four spellings and sets the channel; two roots under four operator spellings produce one
binary hash, one bundle hash, no registry or root path, and `cleared_environment` equal to exactly the
names set; the default bundle's recorded hash equals an independent recomputation, its per-file hashes
verify, `output` is `.`, and the same program under another output name gives the same bundle and binary
hash; `notices=False` writes nothing and records `null`; a pre-existing `.notices` directory is
`E_HOST_IO` before any build with the directory untouched; the CLI writes the bundle by default and the
binary runs with `PATH=/nonexistent`; the bound is 256; spine and parentheses each fire at 256;
every shape's largest accepted depth lies in [126, 256] and the next depth is the explicit message with a
span, as are depths 512 and 812; the same deep programs are rejected identically (code, message, line,
column, module, span) by `check` under 3.11.17 and 3.15.1 on this host, and the in-process API agrees;
programs at the bound (spine depth 256, 127 nested `if`, 254 nested calls) check, compile, pass
`primordial verify` on their `--emit-ir`, run natively and match the reference; the IR never exceeds
depth 256; type nesting 128 passes the frontend and the native checker, 129 is `E_LIMIT "Type nesting
exceeds 128"`; a hand-spliced IR of depth 402 passes the native checker and depth 602 is `E_IR_LIMIT
"Expression resource bound exceeded"`.

Not run by this lane: the full suite (lane rule), `test_distribution.py`, `test_native_build.py`,
`test_lockfile.py`, `test_migration.py`, `test_native_applications.py` (not in the lane's list; they call
`compile_program`/`compile` and now write `.notices` directories in their scratch trees, which none of
them lists). No live provider test; `PRIMORDIAL_LIVE_TRIAL` never set.

## Guidance Suggestions

- When a lane is asked to add a CLI flag, name the file that holds the parser among its owned files or
  name the lane that owns it; otherwise the flag can only be prepared, as here.
- A reproducibility claim should name the environment it holds under. `cleared_environment` makes the
  one assumption that bit us visible in every receipt; the remaining ones (`RUSTC*`, toolchain paths) are
  listed in `design/reproducibility.md` and could be reported the same way if a validator wants them.
- A "first failing run" is worth more than a clean first run: run 1 of the new test file found two real
  decisions (type nesting, name-independent bundle) that the design note had missed.
- The native checker's depth bound (512) and the frontend's (256) are now both explicit; if the native
  side ever lowers to 256 for symmetry, `tests/test_compile_hardening.py::test_native_checker_bound…`
  is the test to change, deliberately.

## Shared record snippets

For `language/VALIDATION.md` (dated section, by the integrator):

> **2026-10-27 — Compile hardening (lane `compile_hardening_r1`): D6, default notice bundle, F2, nesting bound.**
> D6 reproduced with the unmodified backend (`RUSTFLAGS='--cap-lints=warn'`: `b3c6a20e…` → `ce621dde…`, 255
> registry paths, receipt unchanged), then closed: Cargo runs with `RUSTFLAGS`/`CARGO_ENCODED_RUSTFLAGS`/
> `CARGO_BUILD_RUSTFLAGS`/`CARGO_TARGET_*_RUSTFLAGS` removed, remap flags via `CARGO_ENCODED_RUSTFLAGS`,
> result records `cleared_environment` (names) and `rustflags_channel`. Three flag spellings and a clean build
> → one hash `0c90b7ac…`, 0 registry strings; old vs new channel byte-identical. `compile` writes
> `<output>.notices/` by default (`notices` result field: path, status, sha256, counts; `null` when skipped);
> bundle identical across two fresh roots and across output names. 15 Rust-emitted codes registered; the
> registry test scans `native_src/src/*.rs` (86 codes, 0 unregistered). `MAX_NESTING=256` and
> `MAX_TYPE_NESTING=128` in `general/parser.py`: explicit `E_LIMIT` with span, identical on 3.11.17 and
> 3.15.1; `compile` at IR depth 512 previously died with a traceback, now unreachable from source; native
> checker bound 512 shown wider (402 accepted, 602 `E_IR_LIMIT`). Tests: `test_compile_hardening` 13/13 on
> both interpreters (runs 1–2 failed on the lane's own expectations, logs retained); `test_editor` 13/13,
> `test_native_execution` 10/10, `test_reproducibility` 6/6 on both. **Open:** `--no-notices` CLI wiring in
> `__main__.py` (two lines, not owned by the lane); SPEC sentence for the nesting bound. Receipt
> `reports/compile_hardening_r1.md`; design `design/compile-hardening.md`.

For `language/REMEMBRANCE.md`:

> ### 2026-10-27 — Compile hardening
>
> The validator's D6 was a lesson in precedence: we handed Cargo our remap flags through the lowest
> channel it reads and let the operator's shell in through a higher one, then wrote a receipt that
> described what we had asked for rather than what had happened. The fix clears the operator's spellings,
> uses the channel nothing outranks, and records the cleared names, so the receipt now describes the
> build. The owner's bundle-by-default landed as `<output>.notices/`; the first draft tied the bundle's
> hash to the output name, and the test that compiled the same program twice under two names caught it.
> The nesting bound was shape- and host-dependent until measured: parentheses recurse without building a
> tree, spines build a tree without recursing, and type annotations recurse on their own; three counters
> now make one deterministic answer on both interpreters, below the native checker's wider 512. What is
> not done: the two-line CLI wiring for `--no-notices` in a file another lane held tonight.

For `language/BUGS_AND_ITERATIONS.md`:

> - 2026-10-27 D6 (`fgates_revalidation_r1`): operator `RUSTFLAGS` and relatives defeated `--remap-path-prefix`
>   while `compile --json` reported the remap. Fixed in `native_backend.cargo_environment` (cleared +
>   recorded, flags via `CARGO_ENCODED_RUSTFLAGS`); tested in `test_reproducibility` and
>   `test_compile_hardening`.
> - 2026-10-27 F2 (`native_continuation_r1`): 15 Rust-emitted codes unregistered. Fixed; registry test scans Rust sources.
> - 2026-10-27 (found by this lane): `compile` of a program with IR depth 512 (128 nested `if`, or 256
>   nested lists indexed 256 times) died with an uncaught `RecursionError` traceback in `general_ir.node`
>   or `json.dumps`, while `check` accepted it. Now unreachable from source (`MAX_NESTING=256`); the
>   encoder itself is unchanged and still host-bound for foreign IR (open, `general_ir.py`).
> - 2026-10-27 (found by this lane's first test run): type annotation nesting fell to the parser's
>   `RecursionError` backstop at host-dependent depth. Fixed with `MAX_TYPE_NESTING=128`.

For `language/SPEC-v1.md` (proposed sentence, section on limits; not edited by this lane):

> Source expressions nest at most 256 levels (parser recursion, parentheses included, and expression
> tree depth alike) and type annotations at most 128; deeper sources are `E_LIMIT` at the offending
> token before any host stack limit. The native checker bounds IR expression depth at 512 and type
> nesting at 128; IR from this frontend never exceeds 256.

For `ops/STATUS.md` / `ops/RESUME.md` (one line each):

> compile_hardening_r1: D6 closed, notice bundle by default, F2 closed, nesting bound explicit; open:
> `--no-notices` wiring in `__main__.py` (two lines), SPEC sentence; receipt `language/reports/compile_hardening_r1.md`.
