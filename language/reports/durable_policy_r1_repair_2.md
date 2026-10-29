# Repair receipt: lane `durable_policy_r1`, repair round 2

Written by Claude (Fable 5.1) on 2026-10-27 (09:30–10:00 local) on `claude/primordial-language-continue`, in a
working tree holding every lane's uncommitted edits (this repair touched only the files under Files Changed). Input:
`validation/durable_policy_revalidation_r1/report.md` (N4, N5), read as a claim and reproduced first. Binding texts:
`ops/decisions/owner-decisions-2026-10-27.md`, `language/AGENTS.md`, `ops/guides/implementation.md`,
`ops/contracts/VAL-F-MIGRATION.md`, `VAL-F-LOCK.md`, `VAL-E-REPLAY.md`. Receipts `reports/durable_policy_r1.md` and
`reports/durable_policy_r1_repair_1.md` read as claims. No earlier attempt of this round had written anything
(`reports/durable_policy_r1_repair_2.md` did not exist; no scratch directory existed).

Toolchain: `~/.local/bin/python3.11` (3.11.17) and `.venv/bin/python` (3.15.1); Homebrew cargo/rustc 1.99.1 with
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`, `--offline --locked`. No network, no paid
API, no live trial, no git write, no full suite, no Lean. Scratch left under `/private/tmp/durable_policy_r1_repair_2/`
(two native binaries, the validator's package copied, per-case stores; about 13 MB). Disk stayed at 12 GiB free. Home
path written as `~` in every file saved under the repository (checked by grep). No new diagnostic code; the registry was
not edited. Evidence: `reports/durable_policy_r1_repair_2/`.

## Summary

Both defects reproduced against the working tree and both are closed in it at root cause, with regression tests on
every engine and no assertion, oracle or contract weakened. Both were product defects, not fixture errors.

- **N4** `cli.rs::execute` now evaluates the `--max-calls` counter beside `--max-output-bytes` and `--timeout`, before
  grants and the lock policy; a lockless run with `--max-calls -1` is `E_BUDGET` on native as on the reference (no store
  in any case, as before).
- **N5** A TEXT `store_meta` cell whose bytes are not UTF-8 is judged as a declaration that is not this engine's:
  `E_STORE_SEMANTICS` with one word-for-word message on the legacy, reference and native engines, `store-info` describes
  it as `{"invalid_utf8_hex": …}` with exit 0, `migrate` refuses with `E_STORE_SEMANTICS`. The reference no longer
  answers `E_HOST_IO` (sqlite3's text factory is swapped for the `store_meta`/`store_migrations`/`logical_hash` reads),
  the native engine no longer panics (the cell is read as a `ValueRef`, never converted to an owned `Value`).
- Found and fixed beside N5: `migration.require_migratable` tested a dict-rendered declaration (`blob_hex` since
  repair 1, `invalid_utf8_hex` now) for set membership, which on an unknown-schema store was a `TypeError` traceback
  from `migrate`; it is `E_STORE_SEMANTICS`.

`test_durable_policy` 6/6 (one new test), `test_migration` 13/13 (one new test), both on 3.11 and 3.15;
`test_native_durable` 16/16 and `test_native_execution` 10/10 on 3.11; `test_runtime_v1` 25/25 on 3.11.

## Reproduced

Script `reports/durable_policy_r1_repair_2/repro.py` (one store per case, SHA-256 before/after, sidecars; the validator's
package copied from `/private/tmp/durable_policy_revalidation_r1/pkg`). Native binary compiled from the working tree
before any edit: `ac55889669a047b3…`, the validator's own hash (`compile-before.log`). Output `repro-before.log`:

| Defect | Observed before the repair |
|---|---|
| N4 | `--max-calls -1`, fresh path: reference lock/no lock `E_BUDGET`; native lock `E_BUDGET`; **native no lock `E_LOCK_REQUIRED`** ("A new durable run identity requires --lock…"). No store created in any of the four runs. |
| N5, general store | Minted by the reference with a lock, `migrate --to meta-1`, then `UPDATE store_meta SET value=CAST(X'ff00fe' AS TEXT) WHERE key='semantics'` (`typeof` = `text`). Reference `run` (resume), `run` (new id, lock), `runtime-inspect`, `store-info`, `migrate`: **`E_HOST_IO` "Could not decode to UTF-8 column 'value' with text '�'"**. Native `run` (resume), `run` (new id, lock), `runtime-inspect`: **`E_NATIVE_PANIC`** "Native runtime panicked", stderr `panicked at …/rusqlite-0.32.1/src/types/from_sql.rs:251:18: invalid UTF-8`. Bytes unchanged, no sidecar, `g_runs == ['r1']` throughout. |
| N5, legacy store | Seed fixture migrated and tampered the same way: legacy `run`, `inspect`, `store-info`, `migrate`: `E_HOST_IO`. |
| N5, sibling | An undecodable `store_meta.key` (`CAST(X'ff' AS TEXT)`) and `store_migrations.backup`: `store-info` `E_HOST_IO` "column 'key'"; the legacy engine, which selects only the two known keys, still opens. |
| Adjacent | Unknown-schema store (an extra table) with the BLOB declaration of N2: `migrate` printed a Python traceback `TypeError: unhashable type: 'dict'` from `require_migratable` (`edge-unknown-schema.log` header; found while fixing N5, not in the validator's report). |

## Fixed

**N4 (`native_src/src/cli.rs`).** `let calls = counter(&options, "--max-calls", 100)?;` moved up beside `output`; the
host options use `calls`. Native order is now inputs JSON → pairing → entry → capabilities/timeout/output bytes/calls/
provider → grants → typed inputs → fuel/depth → run id → lock policy → store open.

**N5, reference (`primordial/runtime.py`).** `UndecodableText(bytes)` and the context manager `tolerant_text(db)`, which
swaps the connection's `text_factory` for a decoder that returns `UndecodableText` instead of raising, restoring the
factory afterwards. `check_declared_meta` reads inside it; the existing comparison (`not isinstance(declared, str) or
declared != expected`) then refuses with `E_STORE_SEMANTICS "Store declares semantics b'\xff\x00\xfe'; this engine is
…"`. Messages for text and other non-text values are unchanged.

**N5, native (`native_src/src/durable.rs`).** `check_declared_meta` reads the cell with `row.get_ref(0)` as a `ValueRef`
and compares bytes; a mismatching valid text is shown `'text'` as before, other types by their Debug form as before, and
undecodable bytes by `bytes_repr`, a small Python-`repr(bytes)` renderer, so the message equals the reference's byte for
byte (verified on five byte strings including quotes, backslash, tab, `\n\r\x7f\x80`; `parity.log`).

**N5, tooling (`primordial/migration.py`).** `describe_connection` reads `store_meta` and `store_migrations` inside
`tolerant_text`; `displayable` renders `UndecodableText` as `{'invalid_utf8_hex': hex}` (a BLOB stays `blob_hex`; an
undecodable key is its `repr`). `logical_hash` reads inside `tolerant_text` and digests an undecodable cell by that hex
object, distinct from a BLOB of the same bytes; every other cell is digested exactly as before (the seed fixture holds
no BLOB cell, and valid stores hold no undecodable cell, so no recorded hash changes). `require_migratable` guards the
membership test: `declared is None or (isinstance(declared, str) and declared in KNOWN_SEMANTICS)`.

**Tests.** `test_durable_policy.test_rejected_arguments_leave_no_store_on_either_engine` gains `--max-calls -1`,
`--max-output-bytes -1` and `--timeout 0` (each with and without `--lock`, fresh path and existing store, both engines).
New `test_durable_policy.test_undecodable_declaration_is_a_semantics_refusal_on_every_engine`: `semantics` and `format`
cells set with `CAST(X'ff00fe' AS TEXT)` (asserting `typeof` = `text`); reference and native `run` (resume), `run` (new
identity, verified lock), `runtime-inspect` all `E_STORE_SEMANTICS` naming `b'\xff\x00\xfe'`, resume messages identical
across engines, no stderr (the native helper asserts an empty stderr, so the old panic cannot pass), bytes and sidecars
untouched, no identity minted, `store-info` exit 0 with `status: unknown`, `semantics_conflict`, `invalid_utf8_hex`,
`migrate` refused; restored declaration opens on both engines; the legacy engine on the migrated seed store. New
`test_migration.test_store_info_describes_undecodable_text`: value, key and a `store_migrations` column; `migrate` and
`inspect` refuse.

A first version of the new durable-policy test reused `self.store` for its legacy part and failed with
`E_MIGRATION_BACKUP "A backup already exists … and does not match the store"`: the general store's migration had left
`store.sqlite.pre-meta-1.bak` beside it and `migrate` rightly refused to overwrite a differing backup. That is the
product working; the test now uses `legacy.sqlite`. The failing run is retained
(`test_durable_policy_and_migration-py311.log`), the rerun beside it.

**Design notes.** `design/migration.md` "Repair 2 (N5)" and `design/lockfile.md` "Repair 2 (N4)".

Repro after all edits, binary `a914095d5a831ba6…` (`compile-after.log`, `repro-after.log`): N4 all four runs `E_BUDGET`,
no store; N5 general store: six engine surfaces `E_STORE_SEMANTICS` with one message, `store-info` rc 0 `unknown`,
`migrate` `E_STORE_SEMANTICS`, bytes unchanged, `g_runs == ['r1']`; legacy store the same; undecodable key and
`store_migrations.backup` described with rc 0. `edge-unknown-schema.log`: BLOB and undecodable declarations on an
unknown-schema store → `E_STORE_SEMANTICS` from `migrate`, `store-info` describes.

## Not fixed and why

- For a **valid** text declaration that contains `'` and no `"` (for example `''`), Python's `repr(str)` uses double
  quotes while native prints `'…'`, so that one message differs between engines (`parity.log`, `X'2727'`). Pre-existing,
  outside N5 (the cell decodes), low; recorded, not changed, to keep the native renderer to bytes only.
- The validator's observations (a) argparse `rc 2` for a non-integer `--fuel`/leading-dash run id, (b) NaN, (c) run-id vs
  budget order, and the `-wal` bypass limit of repair 1 are unchanged and were not in this round's list.

## Files Changed

- `language/primordial/runtime.py` (`UndecodableText`, `tolerant_text`, `check_declared_meta` reads inside it)
- `language/primordial/migration.py` (import; `displayable`; `describe_connection` and `logical_hash` inside
  `tolerant_text`; `require_migratable` guard)
- `language/primordial/native_src/src/cli.rs` (`--max-calls` counter evaluated with the other budgets)
- `language/primordial/native_src/src/durable.rs` (`bytes_repr`; `check_declared_meta` via `ValueRef`)
- `language/tests/test_durable_policy.py` (`declare_undecodable`; new test; three budget cases)
- `language/tests/test_migration.py` (new test)
- `language/design/migration.md`, `language/design/lockfile.md` (dated Repair 2 sections)
- New: `language/reports/durable_policy_r1_repair_2.md`, `language/reports/durable_policy_r1_repair_2/` (repro script,
  before/after logs, compile logs, parity and edge probes, test logs)

Not touched: shared records (`VALIDATION.md`, `REMEMBRANCE.md`, `plan.md`, `BUGS_AND_ITERATIONS.md`, `ops/STATUS.md`,
`ops/RESUME.md`), the registry (no new code), validator evidence, fixtures, other lanes' files.

## Verification

`PY=~/.local/bin/python3.11`, `PY315=.venv/bin/python`, `PYTHONPATH=language`,
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`, from the repository root. Logs under
`reports/durable_policy_r1_repair_2/`.

| Command | Result | Log |
|---|---|---|
| `cd /private/tmp/durable_policy_r1_repair_2/pkg && $PY -m primordial compile main.prm --output ../main-native-before --json` (before edits) | compiled, `binary_sha256 ac55889669a047b3…` (the validator's) | `compile-before.log` |
| `$PY /private/tmp/durable_policy_r1_repair_2/repro.py before /private/tmp/durable_policy_r1_repair_2/main-native-before` | N4 native no lock `E_LOCK_REQUIRED`; N5 `E_HOST_IO` (reference, legacy, store-info, migrate), `E_NATIVE_PANIC` (native) | `repro-before.log` |
| same `compile` → `../main-native-after` (after edits) | compiled, `binary_sha256 a914095d5a831ba6…` | `compile-after.log` |
| `$PY … repro.py after … main-native-after` | N4 `E_BUDGET` ×4; N5 `E_STORE_SEMANTICS` on every engine surface, one message; store-info rc 0 | `repro-after.log` |
| parity loop over `X'27225c09ff'`, `X'2727'`, `X'22ff'`, `X'0a0d7f80'`, `X'616263'` (reference vs native `runtime-inspect` message) | 4 IDENTICAL, 1 DIFFER (valid text `''`, see Not fixed) | `parity.log` |
| unknown-schema store + BLOB / undecodable declaration: `migrate`, `store-info` | `E_STORE_SEMANTICS`, described | `edge-unknown-schema.log` |
| `$PY -m unittest language.tests.test_durable_policy language.tests.test_migration -v` (first run) | 19 tests, failures=1: my test's legacy part reused the store path (see Fixed) | `test_durable_policy_and_migration-py311.log` |
| same, after the test fixture correction | 19 tests OK | `test_durable_policy_and_migration-py311-rerun.log` |
| `$PY315 -m unittest language.tests.test_durable_policy language.tests.test_migration -v` | 19 tests OK | `test_durable_policy_and_migration-py315.log` |
| `$PY -m unittest language.tests.test_native_durable language.tests.test_native_execution -v` | 26 tests OK (16 + 10) | `test_native_durable_and_execution-py311.log` |
| `$PY -m unittest language.tests.test_runtime_v1 -v` | 25 tests OK | `test_runtime_v1-py311.log` |
| `$PY -m unittest language.tests.test_editor -k test_every_code_the_python_package_raises_is_registered` | OK (no new code emitted) | `test_editor-registry-py311.log` |

Not run: the full suite (integrator), Python 3.15 for the native and runtime_v1 files, `test_general_core`,
`test_applications`/`test_interop`/`test_distribution`.

## Guidance Suggestions

- Validators probing `store_meta` further: `store-info` now never refuses a store it can open; INTEGER, REAL, NULL, BLOB
  and undecodable TEXT are all described, and only `E_STORE_SCHEMA`/`E_STORE_SEMANTICS` come from the engines. A cell
  that is both a BLOB and undecodable is a BLOB (`blob_hex`).
- If message parity for quoted valid text ever matters, make the native renderer mimic Python's `repr(str)` quote
  choice; one conditional, not done here.

## Shared record snippets

For `VALIDATION.md` (implementation receipts table):

| Durable policy repair 2 (N4, N5 of `durable_policy_revalidation_r1`) | `reports/durable_policy_r1_repair_2.md` | Native evaluates `--max-calls` with the other host budgets before the lock policy (`E_BUDGET` on both engines, no store); a non-UTF-8 TEXT `store_meta` cell is `E_STORE_SEMANTICS` with one message on the legacy, reference and native engines (reference: `runtime.tolerant_text`; native: `ValueRef` read, no panic), `store-info` describes it as `invalid_utf8_hex`, `migrate` refuses; `require_migratable` no longer tracebacks on a dict-rendered declaration. Repro before/after on the real CLI and fresh native binaries; `test_durable_policy` 6/6 and `test_migration` 13/13 on 3.11 and 3.15; `test_native_durable` 16/16, `test_native_execution` 10/10, `test_runtime_v1` 25/25 on 3.11 |

For `VALIDATION.md` (independent validation table, status column of `durable_policy_revalidation_r1`): N4 and N5
addressed in the working tree by `reports/durable_policy_r1_repair_2.md`; awaiting revalidation.

For root `BUGS_AND_ITERATIONS.md`: N4 closed 2026-10-27 (`--max-calls` judged with the other budgets on native); N5
closed on all three engines (undecodable `store_meta` text is `E_STORE_SEMANTICS`, `store-info` describes it); adjacent
`require_migratable` `TypeError` on an unknown-schema store with a non-text declaration closed. Open low: native prints a
valid text declaration containing `'` with single quotes where Python's `repr` picks double quotes.

For `REMEMBRANCE.md`:

### 2026-10-27 — Repair 2: a value that is not text, and a counter read one line late

The revalidation left two small things. The budget one was an ordering slip: `--max-calls` was read while the host
options were being assembled, after the lock policy had already spoken, so a doubly faulty invocation named the lock on
one engine and the budget on the other. Moving one line put the two engines back in step. The other was more
instructive: sqlite3 decides for you that TEXT means UTF-8, and when the bytes disagree it refuses the whole row with a
host error; rusqlite, asked for an owned value, panics instead. Neither engine was judging the declaration, both were
tripping over it. The repair is to look at the bytes before deciding what they are: the reference swaps the text
factory for the few reads that may meet a tampered cell, the native engine reads a borrowed value, and both say the same
sentence with the same `repr`. While there, the migration tool's "do I know this semantics?" test turned out to assume
the answer was hashable, which a hex-rendered BLOB is not; one guard, one more traceback gone. A test of mine failed
once on the way because the product refused to overwrite a backup that did not match the store, which is exactly what it
should do.
