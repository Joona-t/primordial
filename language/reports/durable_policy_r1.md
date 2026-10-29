# Implementation receipt: lane `durable_policy_r1`

Written by Claude (Fable 5.1) on 2026-10-27 on `claude/primordial-language-continue`, in a
working tree where other lanes' uncommitted edits are present (`git status` lists ~40
modified files; this lane touched only the files listed under Files Changed). Nothing was
committed or pushed. Inputs: `ops/decisions/owner-decisions-2026-10-27.md` ("Store
semantics enforcement": **"Yes, enforce it."**; "Lockfile policy for durable runs":
**"Require --lock for new identities."**), defect O1 of
`validation/native_revalidation_r1/report.md`, defect D5 of
`validation/fgates_revalidation_r1/report.md`. Worker receipt with self-test evidence; not
an independent gate verdict. Evidence (home path written as `~`):
`reports/durable_policy_r1/`. Scratch left in place: `/private/tmp/durable_policy_r1/`.

Toolchain: `~/.local/bin/python3.11` (3.11.17) and `.venv/bin/python` (3.15.1); Homebrew
cargo/rustc 1.99.1 with `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
`--offline --locked`. No network, no paid API, no live trial, no full suite, no Lean.

# Summary

Every engine that opens a store now reads the `store_meta` declaration a `meta-1`
migration writes and refuses a `semantics` or `format` row that does not name that
engine, with one code (`E_STORE_SEMANTICS`) and one message text, after the unchanged
`user_version` check and before any DDL, so the file's bytes are untouched. Verified on the
same tampered stores through the real CLI on the legacy runtime, the general runtime and a
freshly compiled native binary (`parity.json`: every case `bytes_unchanged: true`,
`codes_agree: true`). A never-migrated store opens exactly as before.

A durable general run that would mint a new run identity now needs `--lock` with a
lockfile that `locked_load` verified; without it the CLI rejects with the new, registered
`E_LOCK_REQUIRED` before any file exists. Resume is unchanged with or without `--lock`;
`check`, `compile`, `lock`, `run` without a store and legacy workflows are unchanged. The
native binary does **not** enforce this and the design note and a test say so.

Argument validation (run id, fuel, depth) in the reference now completes before the store
is opened, so a rejected `--fuel 0`/`--depth-limit 0|257`/malformed run id leaves no file
(O1 closed on the reference). The native side needs a seven-line reordering in `cli.rs`,
which is outside this lane: the patch is in the evidence directory, was compiled and
exercised on a scratch copy of the tree (no store created), and is **not applied**; the
native O1 subtests in the new test file fail until it is (4 subtests, both interpreters).

`migrate --backup` at `<store>-journal`, `-wal` or `-shm` is `E_MIGRATION_BACKUP` before
anything is written, and `migrate` now re-verifies the backup after commit (D5 closed).

# Implemented

**(1) Store semantics enforcement, three engines.**
- `primordial/runtime.py`: `LEGACY_FORMAT = "primordial-core-1"`; `check_declared_meta(db,
  format, semantics)` reads `store_meta` if the table exists and raises
  `E_STORE_SEMANTICS` ("Store declares <key> '<value>'; this engine is <expected>. Nothing
  was changed") for any `format` or `semantics` row that is not exactly the engine's text
  (a non-text value is a mismatch). Called in `Store.__init__` after the `user_version`
  check and before the DDL, inside the same `BEGIN IMMEDIATE` transaction (rollback writes
  no page), and in `inspect_store` after its version check.
- `primordial/general_runtime.py`: `FORMAT = "primordial-general-2"`; the same call in
  `GeneralStore.__init__` and `inspect_general`. `reconcile` opens through `GeneralStore`
  and inherits it.
- `primordial/native_src/src/durable.rs`: `const FORMAT`, `fn check_declared_meta(&Connection)`
  with the same order, code and message; called in `Journal::open` (used by the compiled
  binary's `run`, `reconcile`, and the test harness) and in `inspect_general`.
- `user_version` still comes first: a foreign integer plus a foreign declaration is
  `E_STORE_SCHEMA` on every engine (tested). `store-info` still describes such stores.

**(2) Lock-required new identities.**
- `general_runtime.run_exists(path, run_id)`: read-only (`mode=ro` on the real path)
  existence check; missing file, missing `g_runs` table or missing row all mean "new".
- `execute_general(..., allow_new_identity=True)`: with `False`, a run id without an
  identity row is `E_LOCK_REQUIRED` and nothing is created. Library callers keep the
  default.
- `__main__.py`, durable branch only: passes `allow_new_identity=bool(args.lock)`.
- `E_LOCK_REQUIRED` registered in `design/editor/diagnostic-codes.json` (re-read before
  the one-line insertion; registry still sorted and valid; the registry test passes).
- Native: documented as not enforced (`design/lockfile.md` §4 of the dated section) and
  asserted by `test_native_binary_does_not_enforce_the_lock_policy`.

**(3) O1, argument validation before the store opens (reference).**
- `execute_general` validates the run id (`E_RUN_ID`) and `fuel`/`depth_limit`
  (`E_BUDGET`, the evaluator's own predicate and message) after the existing adapter,
  entry and grant checks and before `GeneralStore(path)`. `RUN_ID` is one compiled pattern
  in `runtime.py`, used by both engines' Python code.
- Order of rejections recorded in `design/lockfile.md`: `--lock` → inputs → store/run-id
  pairing → adapter → entry → grants → run id → fuel/depth → lock policy → store open.

**(4) D5, sidecar backup names.**
- `migration.is_sidecar(store, backup)`: real path of the backup equals the store's real
  path plus `-journal`, `-wal` or `-shm`. `make_backup` refuses it with
  `E_MIGRATION_BACKUP` before any write (after the symlink and self-alias checks).
- After `COMMIT`, `migrate` requires the backup file to exist with the recorded SHA-256;
  otherwise `E_MIGRATION_BACKUP` is raised (the store is migrated; the receipt row cannot
  be trusted and the diagnostic says so).

**Design notes.** Dated sections appended to `design/migration.md` ("Declared semantics
enforced by every engine; sidecar backup names refused") and `design/lockfile.md` ("A new
durable run identity requires a verified lock"), each with research, decisions, plan and
limits, written before the product code.

**Tests.**
- New `tests/test_durable_policy.py` (5 methods, real CLI, both engines, SHA-256 of the
  store before/after every rejection, sidecar check): alien `semantics`/`format` on a
  general store refused by reference `run` (resume and new identity under a verified
  lock), `runtime-inspect`, `reconcile` and by the native binary's `run`,
  `runtime-inspect`, `reconcile`, with word-for-word identical messages; legacy store
  likewise under `run`/`inspect`; positive controls before and after; `user_version`
  first; lock policy (refused / minted / resumed with and without lock / edited module
  under lock is `E_LOCK_MISMATCH` / existing store does not excuse a new id / `check`,
  pure `run`, `compile`, legacy unchanged); native non-enforcement; O1 on both engines.
- `tests/test_migration.py`: `+test_sidecar_backup_names_reject_before_mutation` (nine
  spellings, API path, a non-sidecar sibling still migrates and exists after commit);
  the general-store replay test now mints `add-1` under a lock it creates.
- `tests/test_runtime_v1.py`: `+test_declared_semantics_lock_policy_and_argument_order_through_the_api`
  (API level: E_BUDGET/E_RUN_ID/E_LOCK_REQUIRED with no file; resume without lock;
  `GeneralStore`, `inspect_general`, legacy `Store`, `execute` and `check_declared_meta`
  on tampered stores with bytes unchanged); the CLI mailbox test mints under a lock.
- `tests/test_general_core.py`: the CLI depth-limit test asserts `E_LOCK_REQUIRED` with no
  file, creates a lock, asserts a rejected `--depth-limit 0` opens no store, and resumes
  without a lock.
- `tests/test_native_durable.py`: unchanged (its harness goes through `Journal::open`,
  so the semantics check applies; 16 tests pass).

# Left Undone

1. **O1 on native (`cli.rs`, not this lane's file).** `cli.rs::execute` opens
   `DurableHost` before `evaluate` validates `--fuel`/`--depth-limit`. Patch:
   `reports/durable_policy_r1/cli-rs-o1.patch` (adds the fuel/depth check right after the
   `--store`/`--run-id` pairing check; `evaluate`'s own check stays). Applied to a scratch
   copy of `language/` and compiled there: `--fuel 0`, `--depth-limit 0`, `--depth-limit
   257` → `E_BUDGET` and `ls` finds no store (`patched-native-o1.log`); the patched binary
   still completes a normal run. Until the integrator applies it, these subtests of
   `test_durable_policy.test_rejected_arguments_leave_no_store_on_either_engine` fail:
   `(engine='native', E_BUDGET, --fuel 0 | --depth-limit 0 | --depth-limit 257)` and
   `(existing=True, engine='native', E_BUDGET, --fuel 0)`. The run-id case already passes
   natively (`DurableHost::open` validates it before `Journal::open`). I did not weaken the
   test to hide this. Note `cli.rs` is already modified in the working tree by another
   lane; the patch was taken against that working-tree version at 05:08 and is seven lines
   of insertion, so it should port trivially.
2. **Other lanes' tests that mint durable identities through the CLI without `--lock`**
   now fail by the owner's decision (impact runs, labelled as such, logs in the evidence
   directory; these are not lane verification): `tests/test_applications.py`
   `test_service_cli_mutations_read_domain_and_replay` and
   `test_worker_cli_success_checkpoints_provenance_pair` (the `cli()` helper at line ~82
   needs a `lock` per app, e.g. `primordial lock apps/<app>.prm --root apps --output
   <tmp>/<app>.lock`, then `--lock`). By static reading, also
   `tests/test_interop.py` lines ~166 and ~277 (`--run-id race`, `--run-id cli`) and
   `tests/test_distribution.py` `test_installed_durable_run_commits_once_and_inspects`
   (`add-1` via the installed wheel; a lock for `apps/inventory.prm` is needed); not run.
   `tests/test_trace.py` was already adapted by its lane (locks per app) and passes;
   `tests/test_lockfile.py` passes; `tests/test_editor.py`'s `E_PERMISSION` CLI case passes
   because grant checks precede the lock policy.
3. **Docs** (`README.md`, `SPEC-v1.md`, `apps/README.md`): the `--lock` requirement for a
   new durable identity, `E_LOCK_REQUIRED`, and engine-side `E_STORE_SEMANTICS` are not yet
   written there (files owned elsewhere); snippets below.
4. **`tests/test_general_core.py::test_depth_bound_reached_before_host_stack (nested=True)`
   errors in the working tree** with `GeneralDiagnostic: Source nesting exceeds 256`: another
   lane's uncommitted `general/parser.py` adds `MAX_NESTING=256` (design/compile-hardening.md),
   and this test parses a 400-deep body on purpose. It passes on a clean `git archive HEAD`
   export. Not caused by this lane and not changed by it; the two lanes' intents need
   one decision (lower the test's nesting below the bound, or exempt it).
5. Non-text `store_meta` values differ in message prose between engines (Python `repr`,
   Rust `Debug`); the code is the same. A `TEXT`-affinity column makes such a row hard to
   produce, so no CLI test covers it.
6. The read-only existence check and the later open are two steps; a concurrent minting
   between them resumes under the normal identity check. Not reproduced dynamically.

# Files Changed

- `language/primordial/runtime.py` — `LEGACY_FORMAT`, `RUN_ID`, `check_declared_meta`; used in `Store.__init__`, `execute`, `inspect_store`.
- `language/primordial/general_runtime.py` — `FORMAT`, `run_exists`, `execute_general(allow_new_identity=…)` with argument-first validation; checks in `GeneralStore.__init__`, `DurableHost.__init__` (pattern reuse), `inspect_general`.
- `language/primordial/__main__.py` — durable branch only: `allow_new_identity=bool(args.lock)` and a two-line comment.
- `language/primordial/migration.py` — `SIDECARS`, `is_sidecar`, refusal in `make_backup`, post-commit backup verification.
- `language/primordial/native_src/src/durable.rs` — `FORMAT`, `check_declared_meta`, calls in `Journal::open` and `inspect_general`.
- `language/design/editor/diagnostic-codes.json` — `+E_LOCK_REQUIRED` (one line).
- `language/design/migration.md`, `language/design/lockfile.md` — dated sections.
- `language/tests/test_durable_policy.py` — new.
- `language/tests/test_migration.py`, `language/tests/test_runtime_v1.py`, `language/tests/test_general_core.py` — as described.
- `language/reports/durable_policy_r1.md`, `language/reports/durable_policy_r1/` — this receipt and evidence.
- Not changed: `runtime_cli.py`, `migration_cli.py`, `test_native_durable.py` (owned, no change needed), `cli.rs` (not owned; patch only), fixtures (seed store SHA-256 `bffc5f60…5380` unchanged).

# Verification

All commands from the repository root with `PYTHONPATH=language` and
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`. `$PY` is
`~/.local/bin/python3.11`; `$PY315` is `.venv/bin/python`.

| Command | Result | Log |
|---|---|---|
| `reports/durable_policy_r1/baseline-repro.sh` (before any edit, HEAD `8f8b89b`) | all four items reproduced: new identity minted without a lock; `--fuel 0`/`--depth-limit 257` leave a store with 1 `g_runs` row on reference and on a native binary; alien `semantics` store resumed and received new identities from reference and native, alien legacy store resumed; `--backup d5.sqlite-journal` → `migrated`, then only `d5.sqlite` exists | `repro.log` |
| `cargo check --offline --locked` in `native_src` | Finished | (stdout) |
| `$PY -m unittest language.tests.test_durable_policy -v` (run 1) | 5 tests, failures=8: two test-expectation mistakes of mine (legacy `format` message; hash captured once so native's O1 failure cascaded) plus native O1; both corrected in the test, nothing in product code | `test_durable_policy-run1.log` |
| `$PY -m unittest language.tests.test_durable_policy -v` (run 2) | 5 tests, **failures=4**, all native O1 subtests (Left Undone 1); every other subtest passes | `test_durable_policy-run2.log` |
| `$PY315 -m unittest language.tests.test_durable_policy -v` | same 4 native O1 subtests fail, rest pass | `test_durable_policy-py315.log` |
| `$PY -m unittest language.tests.test_migration -v` | 10 tests OK (23 s) | `test_migration-run1.log` |
| `$PY315 -m unittest language.tests.test_migration -v` | 10 tests OK | `test_migration-py315.log` |
| `$PY -m unittest language.tests.test_runtime_v1 -v` | 25 tests OK | `test_runtime_v1-run1.log` |
| `$PY315 -m unittest language.tests.test_runtime_v1 -v` | 25 tests OK | `test_runtime_v1-py315.log` |
| `$PY -m unittest language.tests.test_general_core -v` | 33 tests, errors=1: `test_depth_bound_reached_before_host_stack (nested=True)` → `GeneralDiagnostic: Source nesting exceeds 256` from another lane's `parser.py` (Left Undone 4); same test passes on a `git archive HEAD` export of `language/`; the edited CLI depth-limit test passes | `test_general_core-run1.log` |
| `$PY315 -m unittest language.tests.test_general_core -v` | 33 tests, the same single error | `test_general_core-py315.log` |
| `$PY -m unittest language.tests.test_native_durable -v` | 16 tests OK (harness and five fixtures rebuilt with the changed `durable.rs`) | `test_native_durable-run1.log` |
| `$PY -m unittest language.tests.test_editor -k test_every_code_the_python_package_raises_is_registered` | OK (registry sorted, `E_LOCK_REQUIRED` present) | (stdout) |
| `$PY reports/durable_policy_r1/parity.py` | native binary `5192fd16…`; 4 tampering cases, every surface `E_STORE_SEMANTICS`, `bytes_unchanged: true`, `codes_agree: true`, no sidecars; after restoring the declaration reference `complete`, native `complete`, legacy `paused` | `parity.json` |
| scratch copy with `cli-rs-o1.patch`, `compile main.prm`, then `--fuel 0`, `--depth-limit 0`, `--depth-limit 257` | `E_BUDGET`, `ls: … No such file or directory` each time; normal run completes | `patched-native-o1.log`, `cli-rs-o1.patch` |
| Impact (not lane verification): `test_lockfile` 10 OK; `test_trace` 13 OK; `test_editor -k test_cli_syntax_encoding_effect_and_authority` OK; `test_applications` 17 tests, failures=1, errors=1 (the two CLI minting tests) | as stated | `impact` logs |

Smoke through the real CLI (recorded in the first test run's path and in `parity.json`):
alien general store → reference `run`/`runtime-inspect` and native `run`/`runtime-inspect`
all `E_STORE_SEMANTICS` with the identical message; SHA-256 `33f8d356…` before and after;
`fresh.sqlite` absent after `E_LOCK_REQUIRED`; `o1new.sqlite` absent after `E_BUDGET` and
`E_RUN_ID`; `d5b.sqlite` SHA-256 equals the seed fixture after three sidecar refusals.

# Guidance Suggestions

- Apply `cli-rs-o1.patch` (or its seven lines) in the lane that owns `cli.rs`, then rerun
  `tests/test_durable_policy.py`; it should be 5/5 on both interpreters.
- A lane that mints identities through the CLI in tests should create one lock per entry
  program (`lock FILE --root R --output P`), since a lock is entry-specific
  (`E_LOCK_ENTRY` otherwise); `apps/` has three entries and needs three locks.
- Decide `test_depth_bound_reached_before_host_stack` against `MAX_NESTING=256` in one
  place; neither lane should quietly edit the other's intent.
- The `allow_new_identity` parameter is the only policy switch; do not add an
  `--allow-new-run` CLI flag, which would be a second way around the lock.

# Shared record snippets

For `VALIDATION.md` (implementation receipts table):

| Durable policy (owner decisions: semantics, `--lock`; O1, D5) | `reports/durable_policy_r1.md` | `E_STORE_SEMANTICS` enforced by legacy, general and native engines after `user_version`, before DDL; same tampered store refused on all three with identical message and unchanged SHA-256 (`parity.json`); `E_LOCK_REQUIRED` for a new durable identity without `--lock`, no file created, resume unchanged; reference validates run id/fuel/depth before opening the store; `migrate --backup <store>-journal|-wal|-shm` → `E_MIGRATION_BACKUP`; `test_migration` 10, `test_runtime_v1` 25, `test_native_durable` 16 pass on 3.11 and 3.15; `test_durable_policy` 5 tests with 4 native O1 subtests failing until `cli.rs` is reordered (patch in evidence); `test_general_core` 33 with one error from another lane's parser bound |

For `REMEMBRANCE.md`:

### 2026-10-27 — Store declarations and new identities

The owner decided two things the migration lane had left open: engines must believe the
semantics a store declares, and a run that would mint a new durable identity must carry a
verified lock. The first was one function placed in the same spot in three engines, after
the integer check and before any table is created, and the useful proof was running the
same tampered file through the legacy runtime, the general runtime and a compiled binary
and watching the bytes stay put. The second turned out to be a CLI policy over a runtime
mechanism: `execute_general` learned to refuse minting when told to, and only the CLI tells
it, because the native binary has no lock to show and the record now says so plainly rather
than implying parity it does not have. Chasing O1 showed that "validate before you open the
store" was true for grants and entries but not for budgets or the run id; the reference is
fixed and the native fix is a patch waiting for the hand that owns `cli.rs`. The sidecar
backup names were the smallest item and the clearest lesson: a check that exists is not a
check that reaches, and the database engine's own file conventions are part of the
environment.

For root `BUGS_AND_ITERATIONS.md`: O1 (`native_revalidation_r1`) closed on the reference,
open on native pending `cli.rs` reordering (patch in `language/reports/durable_policy_r1/`);
D5 (`fgates_revalidation_r1`) closed 2026-10-27 by `migration.is_sidecar` with a test;
new policy codes `E_LOCK_REQUIRED` (CLI) and engine-side `E_STORE_SEMANTICS`.

For `README.md` / `SPEC-v1.md`: "A durable `run` that would create a new run identity
(`--store S --run-id R` with no row for `R`) requires `--lock PATH`; without it the CLI
reports `E_LOCK_REQUIRED` and creates nothing. Resuming an existing identity needs no lock.
A compiled binary runs its embedded closure and does not apply this policy; use `compile
--lock` to verify the closure at build time." And: "Every engine refuses a store whose
`store_meta` declares another `semantics` or `format` with `E_STORE_SEMANTICS` before any
write; a store without `store_meta` opens as before."
