# Independent validation: VAL-X-SIMPLICITY (lane `simplicity_r1`)

Date: 2026-10-27, night session, second machine (macOS arm64). Validator: Claude (Fable 5.1),
independent of every implementation lane. Repository `~/Documents/primordial`, branch
`claude/primordial-language-continue`, `HEAD 8f8b89b` with **142 uncommitted modified files**
from the night's lanes; this audit reads and exercises the working tree as it stood between
05:40 and 06:05, not `HEAD`. Toolchain: `~/.local/bin/python3.11` (3.11.17), Homebrew
cargo/rustc 1.99.1 with `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
`--offline --locked`. No network, no paid API, no live trial (`PRIMORDIAL_LIVE_TRIAL` unset),
no Lean needed, no product/test/doc file edited, nothing committed. Scratch left at
`/private/tmp/simplicity_r1/` (12 MB: two compiled binaries, their notice bundles, stores,
probe programs).

Contract (`ops/contracts/VAL-X-SIMPLICITY.md`): *Syntax/concept inventory and teaching guide
match parser and public surface; each core addition identifies blocked program, why a library
cannot supply it, negative case and effect/evidence interaction. One syntax/error path; no
aliases/casts/macros added for convenience. Evidence: inventory-to-parser audit, feature
records and agent repair trial; report concept count without claiming measurable equality
with Go. Fail: missing required evidence or undisclosed scope reduction is not a pass.*

## Per-target verdict

| Target | Verdict | Basis |
|---|---|---|
| VAL-X-SIMPLICITY | **FAIL** | The ten-family inventory maps to the parser and no convenience alias, cast or macro was found (62 grammar probes); feature records carry all four fields; six of seven repair-table rows repair as written. But two stated obligations are not met in the current tree: (F1) the teaching guide no longer matches the public surface — the README durable walkthrough, the `apps/README.md` durable commands and the SPEC-v1 repair row for `E_HOST_REQUIRED` all stop with `E_LOCK_REQUIRED` after tonight's owner decision; and (F2) SPEC-v1's own inventory example program is refused by the checker (`E_DUPLICATE`, `Missing` is a reserved builtin constructor). (F3) the compiled binary and the reference take different paths for the same action (mint a new durable identity without `--lock`), against "one error path". F1 and F3 are disclosed in `reports/durable_policy_r1.md` Left Undone; disclosure keeps them honest but the guide still contradicts the surface. |

Concept count, as the contract asks: **ten disclosed concept families**, unchanged since
`design/core-feature-records.md` (2026-10-26); orthogonal absence and all text/list/state
builtins add no grammar family. No measured equality with Go or any other language is claimed
or inferred.

## Earlier defects: closed or open

Earlier simplicity evidence: `validation/core_scrutiny` (FAIL, F2/F3/F4), `validation/core_surface`
(FAIL, feature records), `validation/core_scrutiny_r2` and `core_surface_r2` (PASS after repair).

| Earlier defect | Status now | How checked here |
|---|---|---|
| core_scrutiny F2: user declarations shadow builtin constructors/functions (`fn Ok`) | **closed** | `alias_shadow_builtin_fn` → `E_DUPLICATE`; `alias_shadow_builtin_let` (`let text_len`) → `E_DUPLICATE` (`results.json`). The same rule now also refuses SPEC-v1's own example, see F2 below. |
| core_scrutiny F3: list patterns on unions / `nil()`/`cons()` on lists accepted | **closed** | `alias_list_pattern_on_union` → `E_MATCH`; `alias_ctor_pattern_on_list` → `E_MATCH`. |
| core_scrutiny/core_surface F4: no per-addition feature records; README said functions/modules unimplemented | **closed** | `design/core-feature-records.md` has ten rows × four required fields (blocked program, library insufficiency, negative case, effect/evidence interaction), read in full; README "Run a general program" and "Durable general programs" describe the implemented surface. |

## Inventory of the actual surface (measured, not copied)

### CLI (`python -m primordial`, `help/*.txt`, `logs/flags.json`)

- **17 top-level subcommands**: check, run, inspect, compile, verify, lock, runtime-inspect,
  reconcile, fmt, lsp, contract, notices, package, package-compare, store-info, migrate, trace.
  `contract` has 4 actions (init-authority, approve, check, prove) → **20 leaf commands**.
- **40 distinct option names, 97 option occurrences** across the 20 leaf commands; `run` alone
  has 18. `--json` appears on 17 commands, `--root` on 9, `--store` on 7, `--foreign-registry` on 6.
- **40 of 76 `add_argument` calls carry no `help=`** (`logs/flags.json` lists them; e.g. `run
  --store/--run-id/--entry/--fuel/--provider/--max-calls/--max-output-bytes/--timeout`, every
  `contract` option, every `fmt`/`lsp` option, `reconcile --address/--receipt`).
- Compared with `ops/surface-catalog.md` (revision 2): the catalog names check/run/inspect/
  compile/verify, fmt, lsp, trace, lock, contract approval/check/proof and reconciliation. Present
  beyond the catalog: `notices`, `package`, `package-compare`, `store-info`, `migrate`,
  `runtime-inspect`, `contract init-authority` (all from owner-decided later slices: distribution,
  migration, trace). The catalog says these "have documented commands"; measured public-doc
  mentions (README, SPEC.md, SPEC-v1.md, apps/README.md, design/*.md): `primordial reconcile` 0,
  `contract approve/check/init-authority` 0, `contract prove` 1 (design/verification.md only);
  options `--address`, `--approval-name`, `--authority-dir`, `--epoch`, `--lean`, `--spec` 0.
- Compiled native binary (`cli.rs`): subcommands run/runtime-inspect/inspect/reconcile; **22
  option names**, four of which the README's "takes the same options as `primordial run`" section
  does not list: `--child-grants`, `--fault-config` (design/host-input-boundary.md only),
  `--timing` (design/benchmarks.md only), `--provider-executable` (no document). The reference
  `run` has `--lock`, `--root`, `--stop-after` that the binary lacks; the binary has the four above
  that the reference lacks. `--json` on the binary "changes nothing" (README, confirmed).

### Diagnostic codes (`logs/codes.json`)

- Registry `design/editor/diagnostic-codes.json`: **154 codes** (runtime-or-host 127, type 12,
  effect 6, syntax 5, format 2, module 2). Earlier reports counted 138; the night added 16.
- Python `E_*` string literals in `language/primordial`: 138 distinct; Rust (`native_src/src`
  plus legacy `language/native/checker.rs`): 86. **0 unregistered on either side.** 15 codes are
  Rust-only (`E_IR_*`, `E_NATIVE_PANIC`), 68 Python-only (lock, migration, package, contract,
  proof, format, parser codes). **1 registered code is emitted nowhere: `E_NATIVE_UNAVAILABLE`**
  (the README sentence that used it was removed by `docs_repair_1`).
- `tests/test_editor.py` (13 tests, includes the registry completeness test) run by this
  validator on 3.11: **OK** (`logs/test_editor.log`). The teaching surface (SPEC-v1 + README +
  apps/README) names 43 of the 154 codes.

### Grammar

- SPEC-v1 has no formal grammar; its "Syntax and concept inventory" is prose plus one example
  program, and SPEC.md (v0.1) has a 4-production EBNF. The general parser
  (`general/parser.py`, 247 lines) has **11 named productions** (parse, declaration, block,
  expr, pattern, type_, typeargs, params, qualified, logical, effect) over a lexer with 15
  keywords and 10 multi-character operators. Two source grammars coexist (v0.1 finite workflow,
  general `module …;`), dispatched on the first token; this legacy pair is disclosed in SPEC-v1
  and the surface catalog.
- Inventory-to-parser audit, 62 probes through `primordial check` (`probe.py`, `probe2.py`):
  - Every documented construct checks (records, generic unions, fn/task, optional `let`
    annotation, nested shadowing, `if`/`else` with returns, match on union/list/Bool with the
    three pattern kinds, all 14 operators, 13 pure builtins, State record, host operations with
    declared effects, `a.b::f` qualified calls through `--root`, `-N`/`- N` literals, I64 bounds)
    — once the SPEC-v1 example's reserved constructor name is avoided (F2).
  - **44 undocumented spellings all refused**: else-if, `let mut`, assignment, `+=`, `while`,
    wildcard `_` arm, hex, `1_000`, floats, `//` comments, single quotes, `+` on Text, Bool→I64,
    implicit Outcome unwrap, inferred type arguments, untyped parameters, inferred return type,
    task without `effects`, fn with `effects`, `if` without `else`, branches without `return`,
    two returns, `let` after `return`, missing `;`, tuples, closures, `&`, non-ASCII identifiers,
    cross-kind patterns, builtin shadowing (fn and let), `import` after a declaration, duplicate
    effects, chained comparison, Bool ordering, mixed operand types, lowercase nominal type,
    keyword as binding, `;` between arms, literal above I64, unary `+`, raw newline in string,
    `a.b.f` instead of `a.b::f`, unqualified use of an imported function, `if` as a statement,
    nullary constructor without `()`. No alias, cast or macro path was found.
  - Tolerated spellings SPEC-v1 does not name (F8): a block-bodied match arm (`Ok(v) => { let …;
    return …; }`, used by `apps/indexer.prm:152` and `apps/worker.prm:52`); trailing commas
    accepted in list literals, record construction, record/union declarations, parameter lists
    and after the last match arm, but refused in call arguments, type arguments, effects, type
    parameters and pattern bindings; leading zeros (`007` = 7). `fmt` preserves all of them
    (`[1, 2, ]`, `007`), so two spellings pass `fmt --check`.
  - `fmt` also renders generics as `Ok < I64 >(1)` and `List < I64 >`; canonical, but not the
    spelling any document uses.
- `--entry` accepts a pure `fn` as entry (`entry_fn_not_task` → `complete:4`); SPEC-v1 does not
  say whether an entry must be a task. Observation only.

### Intrinsics and effects

- Pure builtins: **13** (9 monomorphic + 4 generic) — identical lists in SPEC-v1's table,
  `general/checker.py::defaults`, `native_src/src/verify.rs` and `execution.rs`.
- Host operations: **17** — identical in SPEC-v1's table, `general_runtime.SIGNATURES` and
  `durable.rs::signature`. `checker.defaults()` repeats 6 of the 17 (remember, derive, compact,
  recover, publish, checkpoint) so that `check` works when `general_runtime` is absent; the two
  Python tables agree today but are two tables (simplification item S6).
- Effect labels: **14** in both engines (store.read/write, model.call, outbox.write, file.read,
  state.read/write, task.spawn/join/cancel, mailbox.read/send/receive, foreign.call), same set
  in Python and Rust, same list in README.
- Opaque host types: Artifact, Recovery, Receipt, Child; builtin nominal types: Outcome,
  Knowledge, Storage, Access, State.

### Modules and lines (`logs/inventory.json`)

| Part | Files | Lines |
|---|---|---|
| Python package `language/primordial` | 36 `.py` | 6,962 |
| of which general core (`general/`) | 5 | 789 |
| of which CLI registration (`__main__`, 7 `*_cli.py`) | 8 | 468 |
| Rust native runtime `native_src/src` | 20 `.rs` | 6,356 |
| Legacy v0.1 IR checker `language/native/checker.rs` | 1 | 177 |
| SPEC-v1.md / SPEC.md | — | 284 / 151 |

Two IR formats (v0.1 binary `.pir`, general JSON IR) and two Rust verifiers exist; `verify`
sniffs a leading `{` to choose. Disclosed as compatibility in the surface catalog.

### Dead code, ambient authority (`logs/dead_functions.json`, `logs/cargo-check.log`)

- 381 Python `def`s scanned against the whole `language/` tree: **2 never referenced** outside
  their definition — `interop_broker.NoRedirect.redirect_request` (a `urllib` hook override,
  legitimately unreferenced) and **`capabilities.Capabilities.admit_url`** (no caller in Python,
  Rust, tests or docs; the foreign broker enforces URL scope elsewhere). `cargo check --offline
  --locked --all-targets` on the native crate: **0 warnings**.
- Environment and home reads in product code, all host tooling, none reachable from a source
  program: `native_backend.py` reads `PRIMORDIAL_CARGO_TARGET_DIR` (README-documented),
  `CARGO_HOME`/`Path.home()` for the registry remap (design/reproducibility.md only) and
  passes the operator's environment minus rustflag variables to Cargo (README-documented);
  `providers.py` `ENV_ALLOWLIST` of 10 names for the `claude` subprocess, byte-identical to
  `process.rs::subscription_environment` in the native runtime (design/live.md,
  design/runtime.md: "allowlisted environment", names not listed publicly); `packaging.py`
  passes the whole environment minus `PYTHONPATH`/`PYTHONHOME` to the build hook; `contracts.py`
  passes the whole environment minus `LEAN_PATH`/`LEAN_SRC_PATH` to Lean. The reference `run`
  resolves `claude` from `PATH` (`shutil.which`); the native binary takes
  `--provider-executable` instead — two configuration paths for one provider, engine-dependent.
- `migrate --fault {after-backup,before-commit}` ("Test-only injected failure point") and
  `notices --native-root` ("(testing)") are test hooks on the public CLI.

## Repair trial (SPEC-v1 "Repair guide" rows followed literally; `probe.py` section B)

| Row | Before | After the row's repair | Verdict |
|---|---|---|---|
| E_EXHAUSTIVE missing Err → add an Err arm | `E_EXHAUSTIVE` | value 12 | PASS |
| E_TYPE_ARITY → supply explicit type arguments | `E_TYPE_ARITY` | value 3 | PASS |
| E_FIELDS → supply exactly the record's fields | `E_FIELDS` | value 1 | PASS |
| E_EFFECT_MISSING → move the call into a declared task | `E_EFFECT_MISSING` | `checked` | PASS |
| E_IMPORT → fix the module declaration | `E_IMPORT` | value 1 | PASS |
| E_PERMISSION → grant the named effect (`--allow`) | `E_PERMISSION` | `complete` | PASS |
| **E_HOST_REQUIRED → "pass `--store` and `--run-id` with grants"** | `E_HOST_REQUIRED` | **`E_LOCK_REQUIRED`**, no store created | **FAIL** (F1) |
| SPEC-v1 public walkthrough (collections, `true` member, restore) | `E_INPUT_TYPE` | value 6 | PASS |

Adding `primordial lock` + `--lock` (not in the table) makes the durable run `complete`;
resuming the existing identity without `--lock` stays `complete` (owner decision honoured on the
reference). These are a validator's bounded agent exercises after reading the docs, not human
adoption evidence.

## Teaching guide against the public surface (`probe.py` section C)

| README/SPEC statement | Observed | Verdict |
|---|---|---|
| `check`/`run collections.prm` → 6 | `checked`; 6 | PASS |
| Durable walkthrough `notes.prm … --store --run-id --allow` → `paused`, exit 0 | **`E_LOCK_REQUIRED`, exit 1, no store** | **FAIL** (F1) |
| Same without grants → `E_PERMISSION "Host has not granted: outbox.write, store.read, store.write"` | exact text | PASS |
| With `lock` + `--lock`: paused, complete, complete; changed input → `E_RUN_MISMATCH` | as expected | PASS |
| `apps/README.md` inventory command verbatim (`--store … --run-id add-1 --capabilities …`) | **`E_LOCK_REQUIRED`**; with `--lock`: `paused` | **FAIL** (F1); all 5 durable commands in that file omit `--lock` |
| `inspect` on a schema-2 store → `E_STORE_SCHEMA`; `store-info`, `runtime-inspect`, `trace`, `trace --json` succeed | as expected | PASS |
| `--allow` with `--capabilities` → `E_CONFIG` | `E_CONFIG` | PASS |
| `--stop-after` on a general program → `E_ARGUMENT` | `E_ARGUMENT` | PASS |
| `fmt --check` / `--write` exclusive | argparse exit 2 | PASS |
| `fmt --check` on the shipped `collections.prm`, `apps/*.prm`, `remembrance.prm` | **`E_FORMAT` on all six** | F7 |
| `compile --no-notices` (owner decision item 4) | `unrecognized arguments`, exit 2; README says "takes effect once the compile parser wires it" | F4 |
| `--json` on `check`: plain and `--json` outputs are both JSON (indentation only); on `trace`: text vs JSON; on the binary: no-op | three meanings of one flag | S3 |

## Both engines on one error path (`probe.py` section D)

`compile language/examples/general/collections.prm` → `compiled` in 11.5 s (warm cache), notice
bundle written beside the binary by default (123 entries). Reference vs native, same inputs:
value 6/6; `[1,true,3]` → `E_INPUT_TYPE`/`E_INPUT_TYPE`; `[]` → 0/0; wrong parameter name →
`E_INPUT`/`E_INPUT`; `--depth-limit 257` → `E_BUDGET`/`E_BUDGET`; `--fuel 0` →
`E_BUDGET`/`E_BUDGET`; `--entry nope` → `E_ENTRY`/`E_ENTRY`; unknown option → argparse exit 2 /
`E_ARGUMENT` exit 1 (README discloses this). **New durable identity without `--lock`: reference
`E_LOCK_REQUIRED` and no store; native `paused` and a store created** (F3).

## Findings

| # | Finding | Severity | product_defect | Where |
|---|---|---|---|---|
| F1 | Teaching guide contradicts the surface after the owner's "Require --lock for new identities" decision was implemented on the reference: README "Durable general programs" walkthrough, all five `apps/README.md` durable commands and the SPEC-v1 repair row for `E_HOST_REQUIRED` fail with `E_LOCK_REQUIRED`; `E_LOCK_REQUIRED` appears in no public doc (design/lockfile.md only). Disclosed in `reports/durable_policy_r1.md` Left Undone 3. | medium | **true** (docs) | `language/README.md` §Durable general programs; `language/SPEC-v1.md` repair table; `language/apps/README.md` |
| F2 | SPEC-v1's own inventory example (`union Result<T> { Found(T), Missing(Text) }`, lines 9–19) is refused by the checker: `E_DUPLICATE "Binding/declaration shadows builtin Missing"` (`Missing` is a `Storage` constructor; SPEC-v1 line 23 reserves builtin constructors). Renaming the constructor checks. Inventory and parser disagree inside one document. | medium | **true** (spec) | `language/SPEC-v1.md:12` |
| F3 | Two error paths for one action across engines: the compiled binary mints a new durable identity without `--lock` (`paused`, store created) while the reference refuses (`E_LOCK_REQUIRED`, nothing created). Owner decision: rejected "before the store is opened"; the lane records native non-enforcement and a test asserting it. | medium | **true** (native `cli.rs`/`durable.rs`, and the test that asserts non-enforcement) | `language/primordial/native_src/src/cli.rs` |
| F4 | `compile --no-notices`, named by the owner decision, is not accepted by the CLI (`configure_compile`/`notices_enabled` are reachable from tests only; `__main__` does not call them); README documents the gap. Disclosed in `reports/compile_hardening_r1.md` Left Undone 1 with a two-line patch. | low | **true** (`__main__.py`, README sentence) | `language/primordial/__main__.py` compile branch |
| F5 | Native binary options undocumented in the README binary-interface paragraph: `--child-grants`, `--fault-config`, `--timing` (design docs only), `--provider-executable` (nowhere). Option sets of the two engines differ in seven names. | low | **true** (docs) | `language/README.md` §Compile…; `cli.rs` |
| F6 | `reconcile` and the four `contract` actions, and options `--address/--approval-name/--authority-dir/--epoch/--lean/--spec`, appear in no public document (surface catalog: "have documented commands"); 40 of 76 CLI arguments have no `help=`. | low | **true** (docs/help text) | `language/README.md`; `*_cli.py` |
| F7 | Every shipped `.prm` (`examples/general/collections.prm`, `apps/indexer.prm`, `inventory.prm`, `worker.prm`, `apputil.prm`, `examples/remembrance.prm`) fails the project's own `fmt --check`. | low | **true** (examples) | `language/examples`, `language/apps` |
| F8 | SPEC-v1 names one spelling where the parser tolerates two: block-bodied match arms (used by two apps), trailing commas at six of eleven sites, leading zeros; `fmt` preserves both spellings. Document the tolerated forms or reject them; either keeps one canonical way. | low | **true** (spec or parser) | `language/SPEC-v1.md` §Syntax; `general/parser.py` |

## Prioritized simplification list (not contract defects; `product_defect: false` unless an owner decides)

| # | Candidate | Note |
|---|---|---|
| S1 | Four read-only views of a store: `inspect` (schema 1 only), `runtime-inspect`, `trace`, `store-info`. `runtime-inspect` and `trace --json` present one run's journal as two JSON shapes. One read-only command with `--json` and a text rendering would do. | SPEC-v1 documents all four |
| S2 | Two grant paths (`--allow`, `--capabilities`) and two input paths (`--inputs`, `--input-file`), each pair mutually exclusive. Documented as convenience vs scoped form. | README |
| S3 | `--json` means three things: indentation toggle (17 commands always print JSON), text-vs-JSON (`trace`), no-op (binary). Rename or drop the indentation meaning. | `__main__.py:150` |
| S4 | Test hooks on the public CLI: `migrate --fault`, `notices --native-root`. | `migration_cli.py`, `distribution_cli.py` |
| S5 | `--stop-after` is registered on the shared `run` parser but only legal for v0.1 workflows (`E_ARGUMENT` otherwise). | `__main__.py:57` |
| S6 | Two Python intrinsic signature tables (`checker.defaults` repeats 6 of `general_runtime.SIGNATURES`); plus `durable.rs` and `verify.rs`. Consistent today, four places to keep aligned. | |
| S7 | `E_NATIVE_UNAVAILABLE` registered, never emitted; `Capabilities.admit_url` unreferenced. | registry; `capabilities.py:120` |
| S8 | Provider executable resolution differs by engine (`PATH` lookup vs `--provider-executable`). | `providers.py:140`, `cli.rs` |
| S9 | Two grammars, two IR formats, two Rust checkers for the v0.1/general pair; `verify` sniffs the first byte. Disclosed legacy; a retirement plan would shrink the core by ~15%. | SPEC.md, `bytecode.py`, `language/native/checker.rs` |
| S10 | 40 of 76 CLI arguments without help text; `prove` vs the catalog's "proof". | `*_cli.py` |

## Limits

- One machine, one toolchain, one night; the working tree held 142 uncommitted files from
  concurrent lanes and changed while this audit ran (README mtime 05:24, `__main__.py` 05:39,
  registry 05:13; all probes ran after 05:40). A later integrator edit can close F1/F4 without
  this report changing.
- Grammar probes are finite (62 programs) and establish absence of the aliases tried, not of
  all aliases. The dead-function scan is textual (`\bname\b` over `language/`), so dynamic
  dispatch would hide a reference; it found none to hide.
- Native agreement was checked on one program's eight paths plus one durable path; VAL-C-PARITY
  owns full parity. No live provider, Lean or benchmark was run. `tests/test_editor.py` is the
  only product test file run here (13 OK, 3.11); the full suite belongs to the integrator.
- Documentation counts are grep counts over README, SPEC.md, SPEC-v1.md, apps/README.md and
  design/*.md; prose that names a command without the `primordial ` prefix may be undercounted.
- The concept count is the project's disclosed inventory re-mapped to parser productions, not a
  measurement of language size against any other language.

## Shared record snippets

For `language/VALIDATION.md`:

> **2026-10-27 — VAL-X-SIMPLICITY independent audit (`validation/simplicity_r1`): FAIL.** Ten
> families map to the parser; 44 undocumented spellings refused, none accepted; feature records
> complete; 6/7 repair rows repair as written. Fails because the teaching guide no longer matches
> the surface after the `--lock` decision (README, apps/README, SPEC-v1 repair row →
> `E_LOCK_REQUIRED`), SPEC-v1's own inventory example is refused (`Missing` reserved,
> `E_DUPLICATE`), and the native binary still mints identities without `--lock`. Surface:
> 17 subcommands / 20 leaf commands / 40 option names (97 occurrences, 40 without help); 154
> registered codes, 0 unregistered in Python (138) or Rust (86), 1 never emitted; 13 pure builtins,
> 17 host operations, 14 effect labels agreeing across engines; Python 6,962 lines / Rust 6,356
> (+177 legacy). Eight findings, ten simplification candidates.

For `language/REMEMBRANCE.md`:

> Simplicity audit: the core itself held — no alias, cast or macro crept in, and the two engines
> agree on every pure error path probed. What drifted was the teaching surface: the night's
> `--lock` decision landed in the reference before the three documents that walk a reader through
> a durable run, and the spec's first example program has used a reserved constructor name since
> the reserve rule was added. The lesson for the next lane: when a rule changes, run the README
> as a test before writing the receipt.

For root `BUGS_AND_ITERATIONS.md`: F1–F3 above as open items with their files.

## Evidence index

- `probe.py` → `results.json` (90 observations: 77 PASS, 5 FAIL, 8 INFO; every argv, exit, stdout
  tail, diagnostic). `probe2.py` → `results2.json` (17: SPEC-v1 inventory corrected, trailing
  commas per site, nullary constructors, block arm through `fmt`, fn entry).
- `help/*.txt` — `--help` of every command and `contract` action; `logs/flags.json` — counts.
- `logs/codes.json` — registry vs Python vs Rust code sets with files; `logs/dead_functions.json`;
  `logs/inventory.json`; `logs/cargo-check.log`; `logs/test_editor.log`; `logs/probe.log`,
  `logs/probe2.log`; `logs/spec-v1-inventory-example.prm` (verbatim extract that fails `check`).
- Scratch (not under the repository): `/private/tmp/simplicity_r1/` — grammar programs,
  repair programs, README `notes.prm` and stores, compiled `collections-native` and
  `notes-native` with their `.notices/` bundles, the cargo-check target.
