# Repair receipt: lane `durable_policy_r1`, repair round 1

Written by Claude (Fable 5.1) on 2026-10-27 (06:55–07:15 local) on `claude/primordial-language-continue`, in a
working tree holding every lane's uncommitted edits (`git status` lists ~45 modified files; this repair touched only the
files under Files Changed). Input: `validation/durable_policy_scrutiny_r1/report.md` (N1, N2, N3, native O1), read as a
claim and reproduced first. Binding texts: `ops/decisions/owner-decisions-2026-10-27.md`, `language/AGENTS.md`,
`ops/guides/implementation.md`, `ops/contracts/VAL-F-MIGRATION.md`, `VAL-F-LOCK.md`, `VAL-E-REPLAY.md`. Receipt of the
original lane (`reports/durable_policy_r1.md`) read as a claim. No earlier attempt of this repair had written anything
(`reports/durable_policy_r1_repair_1.md` did not exist; no scratch directory existed).

Toolchain: `~/.local/bin/python3.11` (3.11.17) and `.venv/bin/python` (3.15.1); Homebrew cargo/rustc 1.99.1 with
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`, `--offline --locked`. No network, no paid
API, no live trial, no git write, no full suite, no Lean. Scratch left under `/private/tmp/durable_policy_r1_repair_1/`
(two native binaries, the probe package copied from the validator's, per-case stores; about 10 MB). Disk stayed above
19 GiB free. Home path written as `~` in every file saved under the repository (checked by grep). No new diagnostic code;
the registry was not edited. Evidence: `reports/durable_policy_r1_repair_1/`.

## Summary

All four defects reproduced against the working tree and all four are closed in it, at root cause, with the validator's
own spellings as regression tests and with no assertion, oracle or contract weakened:

- **N1** `migration.is_sidecar` now compares NFC-normalized, case-folded real paths, so `S.SQLITE-journal`,
  `s.sqlite-WAL`, `s.SQLITE-shm` and the NFD spelling of `café.sqlite-journal` are refused before any write, on every
  filesystem; and `migrate` re-verifies the backup **inside** the transaction, before `COMMIT`, rolling back if it is
  missing or changed. A sibling such as `<store>-backup` still migrates.
- **N2** `store-info` renders a BLOB in `store_meta`/`store_migrations` as `{"blob_hex": …}` instead of a traceback;
  the store stays `status: unknown`, `semantics_conflict: true`; engine refusals unchanged.
- **N3** Typed inputs are admitted before the store opens on both engines through one shared predicate per engine
  (`general.evaluator.validate_inputs`, `cli.rs::admit_inputs`), so a rejected `--inputs` leaves no file and no identity
  row, and the corrected invocation under the same run id completes.
- **O1 native** The budget check is factored into `cli.rs::budgets` and runs before `DurableHost::open`; `--fuel 0|-3`,
  `--depth-limit 0|257|-1` leave no store. This supersedes `reports/durable_policy_r1/cli-rs-o1.patch` (same check,
  shared with `evaluate` instead of duplicated).

`test_durable_policy` is now 5/5 on both interpreters (the four native O1 subtests that failed in the original receipt pass),
`test_migration` 12/12 (two new tests), `test_native_execution` 10/10 after one assertion was made strictly stronger.

## Reproduced

Script `/private/tmp/durable_policy_r1_repair_1/repro.sh` (copied logic from the validator's probes; one store per spelling;
native binary compiled from the working tree at the time). Before any edit, binary `478a980f…` → `repro-before.log`:

| Defect | Observed before the repair |
|---|---|
| N1 | `--backup S.SQLITE-journal`, `s.sqlite-JOURNAL`, `s.sqlite-Journal`, `S.sqlite-wal`, `s.sqlite-WAL`: exit 1 `E_MIGRATION_BACKUP` ("was migrated but its backup … is missing"), store bytes **not** the seed's, `store_migrations` row naming the missing file, directory holds only `s.sqlite`. `s.SQLITE-shm`, `s.sqlite-SHM`: exit 0 `migrated`, backup written at a name SQLite owns. NFD `café.sqlite-journal` against NFC `café.sqlite`: same as the journal case. Controls: exact `s.sqlite-journal` refused before any write; `s.sqlite-backup` migrates. |
| N2 | `store-info` on a `meta-1` store whose `semantics` was `CAST(... AS BLOB)`: exit 1, 21 lines of traceback on stderr ending `TypeError: Object of type bytes is not JSON serializable`, no JSON; bytes unchanged. |
| N3 | Reference and native, fresh path, `--inputs '{"text": 5}'` → `E_INPUT_TYPE`; `{"text":"a","extra":1}`, `{}`, `[]` → `E_INPUT`; in every case the store exists with one `g_runs` row and the corrected `{"text": "a"}` under the same id is `E_RUN_MISMATCH`. |
| O1 native | `--fuel 0`, `--fuel -3`, `--depth-limit 0`, `257`, `-1` → `E_BUDGET` with the store created and one `g_runs` row; on an existing store `--fuel 0` with a new id adds a row (bytes changed). `--run-id 'bad id'` refused before the store. |

A first manual attempt at the O1 loop used an unquoted zsh variable, so `--fuel 0` arrived as one argv and the binary answered
`E_ARGUMENT "Unknown or incomplete option --fuel 0"`; that was my shell, not the product, and the scripted run above replaced it
(retained here as a failed attempt; the empty `o1/*.sqlite` files `sqlite3` created in scratch during that attempt are scratch noise).

## Fixed

**N1 — `primordial/migration.py`.** `folded(path)` = `unicodedata.normalize('NFC', str(path)).casefold()`; `is_sidecar`
compares `folded(realpath(backup))` against `folded(realpath(store)) + suffix`. The refusal does not probe the filesystem,
so a case-sensitive volume refuses the same spellings (documented as the one rule). Inside `migrate`'s transaction, after
the `user_version` check and before `COMMIT`, the backup file is re-read and its SHA-256 compared with the recorded hash;
a miss raises `E_MIGRATION_BACKUP` ("vanished or changed during the migration; the transaction was rolled back and nothing
was changed") and the `except BaseException: ROLLBACK` path runs. The post-commit verification stays. Bypass experiment
(`intx-bypass.log`, `is_sidecar` monkeypatched to `False` so the exact sidecar name reaches the transaction): with
`-journal` the pre-commit check fires, the store keeps the seed bytes and no table is added; with `-wal` SQLite adopts the
"backup" as the connection's WAL and deletes it at close, **after** the pre-commit check passed, and only the post-commit
check reports it. So the name refusal is the defence that matters and both checks stay; recorded in `design/migration.md`.

**N2 — `primordial/migration.py`.** `displayable(value)` renders `bytes` as `{'blob_hex': value.hex()}`; applied to
`store_meta` values (a non-text key is shown as its `repr`) and to every `store_migrations` column in `describe_connection`.
The conflict detection (`bytes != str`) is unchanged, so the store is `unknown` with `semantics_conflict`.

**N3 — `primordial/general/evaluator.py`, `primordial/general_runtime.py`, `native_src/src/cli.rs`.**
`validate_inputs(program, entry, inputs)` holds the predicate `evaluate` applied inline (unknown entry `E_ENTRY`, generic entry
`E_ENTRY`, parameter names `E_INPUT`, per-member `validate_value(..., allow_opaque=False)` → `E_INPUT_TYPE`/`E_INPUT_OPAQUE`);
`evaluate` calls it; `execute_general` calls it after the grants check and before run id, budgets, lock policy and
`GeneralStore(path)`. Native: `admit_inputs` and `budgets` factored out of `evaluate` (which calls both, unchanged behaviour
and timing scope) and called in `execute`'s durable branch after the `E_PERMISSION` check and before `DurableHost::open`.
Same codes, same messages, same spans as before on both engines (the rejection now simply happens earlier).

**O1 native — `cli.rs`.** Covered by `budgets` above. The lane's seven-line patch is not applied as text; its check is.

**Tests.**
- `tests/test_migration.py` `+test_folded_sidecar_names_reject_and_a_vanishing_backup_rolls_back` (seven case spellings,
  an upper-cased directory, NFC store vs NFD backup and NFD store vs NFC backup for all three suffixes, seed bytes and an
  empty directory after each refusal; the bypassed name check rolling back with seed bytes, no `store_meta`, no file left;
  the store then migrating normally) and `+test_store_info_describes_non_text_declarations` (BLOB in `store_meta.semantics`
  and `store_migrations.backup_sha256`; exit 0, empty stderr, `blob_hex` values, `unknown`/`semantics_conflict`, bytes
  unchanged, `migrate` and legacy `inspect` still `E_STORE_SEMANTICS`). Imports `hashlib`, `unittest.mock`, the module.
- `tests/test_durable_policy.py` `run_args`/`native_args` take `inputs=`; `test_rejected_arguments_leave_no_store_on_either_engine`
  now runs ten cases (`--fuel 0|-3`, `--depth-limit 0|257|-1`, malformed run id, `{"text": 5}`, extra field, `{}`, `[]`) on a
  fresh path (no file, with and without `--lock` on the reference, then the corrected invocation under the same id completes
  on each engine) and on an existing store (bytes unchanged, `g_runs` still exactly `['ok']`), both engines.
- `tests/test_native_execution.py` `test_host_json_decoding_boundary`: the reference half asserted that after an
  `E_INPUT_TYPE` the store's `g_events`/`g_intents`/`g_outbox`/`artifacts` tables were empty, which presupposed the defective
  behaviour (store created, identity minted); with N3 fixed the file does not exist and `sqlite3.connect` made an empty one, so
  the five subtests errored with `no such table`. Replaced by the strictly stronger `assertFalse(reference.exists())`, the same
  assertion the test already makes for the native binary one line above. `closing`/`sqlite3` imports in that file are now
  unused and were left alone (another lane's file; minimal change).

**Design notes** appended as dated sections: `design/migration.md` ("Repair 1 (durable_policy_scrutiny_r1 N1, N2)") and
`design/lockfile.md` ("Repair 1 (durable_policy_scrutiny_r1 N3, native O1)", including the rejection order per engine).

## Not fixed and why

- **Run id vs budget order differs between engines** (pre-existing, disclosed in the design note): the reference checks the
  run id before fuel/depth; native checks fuel/depth before `DurableHost::open`, which checks the run id. A run with both
  faults names a different code per engine. Unifying it means moving run-id validation out of `DurableHost::open`; outside
  this repair's scope, no file is created either way.
- **`-wal` clobber when the name check is bypassed** is reported after commit, not rolled back (SQLite behaviour described
  above). Not reachable through the CLI now; recorded as a limit, not left open.
- **Native lock policy** remains unenforced by the owner's decision and the lane's design note; unchanged here.
- **`test_general_core.test_depth_bound_reached_before_host_stack (nested=True)`** still errors with
  `Source nesting exceeds 256` from another lane's `general/parser.py` bound (traceback in `parser.py`, not in anything this
  repair touched); the original receipt's Left Undone 4. Not mine to decide.
- Other lanes' tests that mint identities without `--lock` (`test_applications`, `test_interop`, `test_distribution`) were
  not run or changed; the original receipt lists them.

## Files Changed

- `language/primordial/migration.py` — `import unicodedata`; `displayable`, `folded`; `is_sidecar` folded comparison;
  `describe_connection` renders non-text values; pre-`COMMIT` backup verification in `migrate`.
- `language/primordial/general/evaluator.py` — `validate_inputs`; `evaluate` calls it.
- `language/primordial/general_runtime.py` — `execute_general` imports and calls `validate_inputs` before the run-id check.
- `language/primordial/native_src/src/cli.rs` — `admit_inputs`, `budgets`; `evaluate` uses them; durable branch calls both
  before `DurableHost::open`.
- `language/tests/test_migration.py` — imports; two new tests.
- `language/tests/test_durable_policy.py` — `inputs=` parameter; rewritten O1/N3 test (untracked lane file).
- `language/tests/test_native_execution.py` — one assertion strengthened (three lines replaced by one plus a comment).
- `language/design/migration.md`, `language/design/lockfile.md` — dated sections appended.
- `language/reports/durable_policy_r1_repair_1.md`, `language/reports/durable_policy_r1_repair_1/` — this receipt and logs.
- Not changed: `design/editor/diagnostic-codes.json` (no new code), `durable.rs`, `__main__.py`, `migration_cli.py`,
  fixtures (seed SHA-256 `bffc5f60…5380` confirmed equal after every refusal in `repro-after.log`).

## Verification

All commands from the repository root with `PYTHONPATH=language` and
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`. `$PY` = `~/.local/bin/python3.11`,
`$PY315` = `.venv/bin/python`. Every row was run in this session; logs in `reports/durable_policy_r1_repair_1/`.

| Command | Result | Log |
|---|---|---|
| `/private/tmp/durable_policy_r1_repair_1/repro.sh before <binary 478a980f…>` (before any edit) | N1: 7 case spellings + NFD migrate the store (seed bytes lost, receipt row names a missing file; `-shm` variants "migrated"); N2: traceback, rc 1; N3: both engines create the store with 1 row for 4 rejected inputs, corrected run `E_RUN_MISMATCH`; O1: 5 budget cases create the store on native, existing store gains a row | `repro-before.log` |
| `cd language/primordial/native_src && cargo check --offline --locked` | Finished | (stdout) |
| `$PY -m primordial compile main.prm --output main-native-after` (scratch pkg) | compiled, binary `95127f42…` | (stdout) |
| `repro.sh after <binary 95127f42…>` | N1: every spelling rc 1 `E_MIGRATION_BACKUP`, directory holds only the store, seed bytes equal, no `store_migrations` row; controls unchanged (exact refused, sibling migrates); N2: rc 0, empty stderr, `declared.semantics = {"blob_hex": "302e312e30"}`, `status unknown`, `semantics_conflict true`, bytes unchanged; N3: 4 inputs × 2 engines → store absent, 0 rows, corrected run `complete`; O1: 5 budget cases → no store on native, existing store bytes unchanged with `g_runs = ok` | `repro-after.log` |
| bypass experiment (`is_sidecar` → `False`, API `migrate` at `-journal` and `-wal`) | `-journal`: pre-commit `E_MIGRATION_BACKUP` "rolled back", seed bytes, no `store_meta`; `-wal`: post-commit `E_MIGRATION_BACKUP`, store migrated, backup gone (limit recorded) | `intx-bypass.log` |
| `$PY -m unittest language.tests.test_durable_policy -v` | 5 tests OK (native O1 subtests now pass) | `test_durable_policy-py311.log` |
| `$PY -m unittest language.tests.test_migration -v` | 12 tests OK | `test_migration-py311.log` |
| `$PY315 -m unittest language.tests.test_durable_policy language.tests.test_migration -v` | 17 tests OK | `test_durable_policy_and_migration-py315.log` |
| `$PY -m unittest language.tests.test_runtime_v1 -v` | 25 tests OK | `test_runtime_v1-py311.log` |
| `$PY -m unittest language.tests.test_general_core -v` | 33 tests, errors=1: `test_depth_bound_reached_before_host_stack (nested=True)`, another lane's parser bound (pre-existing) | `test_general_core-py311.log` |
| `$PY -m unittest language.tests.test_native_execution language.tests.test_native_durable language.tests.test_native_applications -v` (first run) | 29 tests, errors=5, all `test_host_json_decoding_boundary` subtests: the test presupposed a created store (see Fixed); `test_native_durable` (16) and `test_native_applications` (3) passed | `test_native_execution_durable_applications-py311.log` |
| `$PY -m unittest language.tests.test_native_execution -v` (after the assertion was strengthened) | 10 tests OK | `test_native_execution-py311-rerun.log` |
| `$PY -m unittest language.tests.test_native_durable -v` (standalone, after all edits; the class registers as `primordial_native_durable_tests`) | 16 tests OK | `test_native_durable-py311.log` |
| `$PY315 -m unittest language.tests.test_native_execution -v` | 10 tests OK | `test_native_execution-py315.log` |
| `$PY -m unittest language.tests.test_editor -k test_every_code_the_python_package_raises_is_registered` | OK (no new code emitted) | `test_editor-registry-py311.log` |

Not run: the full suite (integrator), `test_applications`/`test_interop`/`test_distribution` (other lanes' lock adaptations),
`test_contracts` (imports `validate_value`, whose signature is unchanged), Python 3.15 for `test_runtime_v1`/`test_general_core`.

## Guidance Suggestions

- Validators of VAL-F-MIGRATION on a case-sensitive volume: the folded refusal is deliberately filesystem-independent, so
  `S.SQLITE-journal` is refused there too; that is the documented rule, not a false positive.
- If run-id/budget order parity between engines matters to a future gate, move the native run-id check out of
  `DurableHost::open` into `cli.rs::execute` beside `budgets`; one small change, not done here.
- `tests/test_native_execution.py` now has two unused imports (`closing`, `sqlite3`); the lane owning it may drop them.

## Shared record snippets

For `VALIDATION.md` (implementation receipts table):

| Durable policy repair 1 (N1, N2, N3, native O1 of `durable_policy_scrutiny_r1`) | `reports/durable_policy_r1_repair_1.md` | `is_sidecar` compares NFC-normalized, case-folded real paths and `migrate` verifies the backup before `COMMIT` (rollback on loss); `store-info` renders BLOB values as `blob_hex`; typed inputs admitted before the store opens on both engines via one shared predicate per engine (`validate_inputs`, `admit_inputs`); native budgets checked before `DurableHost::open`. Repro before/after on the real CLI and a fresh native binary; `test_durable_policy` 5/5 (native O1 subtests pass), `test_migration` 12/12, `test_native_execution` 10/10, `test_runtime_v1` 25/25 on 3.11 (lane files also on 3.15); `test_general_core` 33 with the pre-existing parser-bound error |

For `VALIDATION.md` (independent validation table, status column of `durable_policy_scrutiny_r1`): N1, N2, N3 and native O1
addressed in the working tree by `reports/durable_policy_r1_repair_1.md`; awaiting revalidation.

For root `BUGS_AND_ITERATIONS.md`: N1 closed 2026-10-27 (folded sidecar comparison + pre-commit backup verification; `-wal`
bypass limit recorded); N2 closed (`blob_hex` rendering); N3 closed on both engines (typed inputs before store open); O1
closed on native (`cli.rs::budgets` before `DurableHost::open`); `test_durable_policy` 5/5.

For `REMEMBRANCE.md`:

### 2026-10-27 — Repair: names the filesystem folds, and admission before the store

The validator reopened D5 with nothing more exotic than capital letters: the sidecar check compared bytes, the volume
compares names. The fix is one normalization applied on both sides and the decision not to ask the filesystem what it would
do, so the rule is the same everywhere. Moving the backup check inside the transaction turned an announcement into a
rollback for the journal case; trying the WAL case with the name check deliberately bypassed showed SQLite adopting the
"backup" as its WAL and deleting it at close, after the check had passed, which is why the name refusal and the post-commit
check both stay and the record says which one actually protects. The other defect was older: `evaluate` was the only place
that knew whether the inputs fit the entry, and by then the identity row existed on both engines. The predicate now lives in
one function per engine, called once before the store and once by the evaluator, and the native budget check went the same
way, which closed O1 without applying the waiting patch as a patch. One existing test had quietly asserted the defect (a
store with empty tables after a rejected input); it now asserts the absence of the store, as its native half already did.
