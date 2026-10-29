# Versioned store migration — research and plan (VAL-F-MIGRATION)

Recorded 2026-10-27 by Claude on `claude/primordial-language-continue`. Contract:
supported legacy and new stores retain identity and evidence; unknown schemas or
semantics reject without mutation; supported upgrades are explicit, transactional and
documented. Evidence: a prechange fixture built at `5e709ec`, backup and hash
comparison, an interrupted migration, a successful resume, unknown-version rejection.

## Research

- Both Python runtimes and the Rust runtime mark a store with SQLite's `user_version`
  only: `1` for the v0.1 workflow store (`artifacts, runs, steps, effects, outbox`),
  `2` for the general store (`artifacts` plus ten `g_*` tables). Each refuses the
  other's integer. None records the semantics identifier in the store; it lives in
  each run's identity row. Extra tables are ignored by all three engines, which only
  `CREATE TABLE IF NOT EXISTS` their own.
- `runtime.py` at `5e709ec` and at this branch differ only in the identity tuple's
  label (`VERSION` → `LEGACY_SEMANTICS`, both `"0.1.0"`). The schema is identical.
  A store written by the seed commit is therefore a valid current legacy store: the
  fixture `tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite`, built by
  running the seed code itself, pauses after step 4 of 8 and resumes to completion
  with today's runtime, with one outbox row and identical replay. Codex's
  `fixtures/legacy-5e709ec.sql` (a dump) already serves VAL-E-COMPAT; the binary
  fixture adds a store the seed code wrote directly.
- Since no engine reads a semantics string from the store, "unknown semantics"
  cannot currently be detected at all; only the integer is checked. That is the gap
  worth closing first.

## Decisions

1. **One supported migration, `meta-1`, additive.** It creates `store_meta(key, value)`
   with `schema`, `format` (`primordial-core-1` or `primordial-general-2`),
   `semantics` (`0.1.0` or `primordial-general-1`) and `migrated_by`, plus
   `store_migrations(name PRIMARY KEY, format, pre_logical_sha256, backup,
   backup_sha256, tool_version, applied_at)`. `user_version` is left unchanged, so
   every existing engine keeps opening the store without any engine change, and the
   Rust runtime did not need to be touched. Downgrade is not offered; the backup is
   the way back.
2. **Explicit.** No engine migrates on open. `primordial migrate --store S --to meta-1`
   is the only path. `primordial store-info --store S` is read-only (`mode=ro`) and
   reports version, inferred format, declared semantics if present, tables, row
   counts, applied migrations and a logical hash.
3. **Rejection before mutation.** Format detection happens on a read-only
   connection: `user_version` 0 with no tables → `E_STORE_EMPTY`; any other
   unrecognised version or table set → `E_STORE_SCHEMA`; a `store_meta.semantics`
   outside the known set → `E_STORE_SEMANTICS`; an unknown `--to` →
   `E_MIGRATION_UNKNOWN`. In each case neither the store nor a backup is written.
4. **Backup first, then one transaction.** The store is copied with SQLite's online
   backup API to `<store>.pre-meta-1.bak` (or `--backup PATH`); the copy's logical
   hash must equal the store's. Then `BEGIN IMMEDIATE`, DDL and inserts, `COMMIT`.
   Any failure inside rolls back and reports `E_MIGRATION_INTERRUPTED`; the store's
   logical hash is unchanged. `--fault before-commit` and `--fault after-backup`
   exist for tests and are documented as such.
   A `--backup` that names the store itself, in any spelling or as a hard link to
   the same inode, is `E_MIGRATION_BACKUP` before anything is written (repair after
   `validation/fgates_scrutiny_r1`, D1): a symlink was already refused, and a file that
   is the store cannot be the way back from changing it.
5. **Resume without duplicates.** Re-running after an interruption finds the backup
   whose logical hash equals the store's and reuses it (`backup: reused`); a backup
   that differs is `E_MIGRATION_BACKUP` and nothing is written. Re-running after
   success is `unchanged`: one receipt row, no second backup.
6. **Logical hash.** SHA-256 of canonical JSON of `user_version`, each table's
   `CREATE` statement and its sorted rows. Used for before/after comparison because
   SQLite's backup API and a rollback do not promise byte-identical files.

## Plan and tests (`tests/test_migration.py`)

Fixture store: `store-info` reports `primordial-core-1`, undeclared semantics, and the
current `inspect` equals the seed's own inspect output. `migrate --to meta-1`:
`migrated`, backup present with equal logical hash, `user_version` still 1, meta
declared, inspect unchanged, resume twice to completion with one outbox row and an
identical replay, second `migrate` → `unchanged` with one receipt. Interrupted:
`--fault before-commit` → `E_MIGRATION_INTERRUPTED`, logical hash equal to the
fixture, no `store_meta`; second `migrate` completes with one receipt and reuses
the backup; `--fault after-backup` leaves a backup and an untouched store. Unknown:
`user_version` 7 → `E_STORE_SCHEMA`, hash unchanged, no backup; empty file →
`E_STORE_EMPTY`; edited `semantics` → `E_STORE_SEMANTICS` from `migrate`, and
`store-info` shows `status: unknown`; `--to meta-2` → `E_MIGRATION_UNKNOWN`; a
differing pre-existing backup → `E_MIGRATION_BACKUP`. Codex's SQL-dump fixture
migrates too. A general store (inventory app) migrates, replays under the reference
runtime and, with Cargo present, under a compiled native binary.

Limits: engines still key on `user_version` alone, so a wrong `semantics` string is
detectable by `store-info`/`migrate` but not enforced by the runtimes; enforcing it
would be an engine change across Python and Rust and is recorded as follow-up, not
done here. `applied_at` is wall-clock and is a receipt field, not identity.

## 2026-10-27 — Declared semantics enforced by every engine; sidecar backup names refused

Recorded by Claude (lane `durable_policy_r1`) from the owner's decision of the same
night (`ops/decisions/owner-decisions-2026-10-27.md`, "Store semantics enforcement":
**"Yes, enforce it."**) and from defect D5 of
`validation/fgates_revalidation_r1/report.md`. This closes the "Limits" paragraph above:
engines no longer key on `user_version` alone.

### Research

- Three engines open stores: `runtime.Store` (legacy v0.1, `user_version` 1),
  `general_runtime.GeneralStore` (general, `user_version` 2) and the Rust
  `durable::Journal::open` (general). Each checks the integer inside its first
  `BEGIN IMMEDIATE` transaction and then runs `CREATE TABLE IF NOT EXISTS`. The
  read-only inspectors (`runtime.inspect_store`, `general_runtime.inspect_general`,
  Rust `durable::inspect_general`) check the integer too. `reconcile` in both engines
  opens the store through the same `GeneralStore`/`Journal::open`, so it inherits any
  check placed there.
- `meta-1` writes `store_meta` rows `schema`, `format` (`primordial-core-1` or
  `primordial-general-2`), `semantics` (`0.1.0` or `primordial-general-1`) and
  `migrated_by`. A never-migrated store has no `store_meta` table.
- Baseline before this change (`reports/durable_policy_r1/baseline-repro.log`): a general
  store migrated to `meta-1` and then edited to `semantics = alien-semantics-9` is resumed
  by the reference, receives a new identity from the reference and a new identity from a
  compiled native binary; the legacy fixture edited the same way resumes under the legacy
  runtime. The migration tool alone refused it (`E_STORE_SEMANTICS`).
- D5: `migrate --store S --to meta-1 --backup S-journal` produced `status: migrated`
  with `backup_status: created`, and afterwards only `S` existed: SQLite deletes
  `<db>-journal` when the rollback journal commits, so the receipt row named a file that
  no longer exists.

### Decisions

1. **One check, three engines, one code.** After the `user_version` check passes
   (unchanged, still first) and before any DDL, each engine reads `store_meta` if that
   table exists. A `semantics` row whose value is not exactly the engine's semantics
   string, or a `format` row whose value is not exactly the engine's format string, is
   `E_STORE_SEMANTICS` (the code the migration tool already uses for a declaration it
   does not recognise; `format` is a declaration too, so it shares the code; the message
   names the key). A non-text value is a mismatch. The check runs inside the same
   transaction as the version check, so the rejection is `ROLLBACK` with no page written:
   file bytes unchanged, no row, no new file beyond what opening already does
   (a store declaring anything necessarily exists already). A store with no `store_meta`
   table or no `semantics`/`format` row opens exactly as before.
2. **Inspectors refuse too.** `inspect`, `runtime-inspect` and the native inspector check
   the declaration after their version check, because interpreting journal rows depends
   on the semantics they were written under. `store-info` stays the read-only tool that
   describes any store, including one with an alien declaration (`status: unknown`).
3. **Legacy engine format/semantics:** `primordial-core-1` / `0.1.0`
   (`runtime.LEGACY_FORMAT`, `runtime.LEGACY_SEMANTICS`). General engines:
   `primordial-general-2` / `primordial-general-1` (`general_runtime.FORMAT`,
   `general_runtime.SEMANTICS`; the same literals in `durable.rs`). A legacy store that
   declares the general strings, or the reverse, is refused by the engine whose integer
   it carries; the other engine already refused the integer.
4. **Sidecar names are not backups (D5).** `make_backup` refuses, before anything is
   written, a backup path whose real path equals the store's real path followed by
   `-journal`, `-wal` or `-shm`: `E_MIGRATION_BACKUP`. These are the names SQLite owns
   beside a database and may create or delete during the migration's own transaction.
   After `COMMIT`, `migrate` re-reads the backup file and requires its SHA-256 to equal
   the hash it recorded; a vanished or changed backup is reported as
   `E_MIGRATION_BACKUP` even though the store is migrated, because a receipt must not
   name a backup that does not exist.

### Plan and tests

`tests/test_durable_policy.py` (real CLI, both engines): a general store migrated to
`meta-1` and edited to an alien `semantics` (and, separately, an alien `format`) is
refused with `E_STORE_SEMANTICS` by `run` (resume and new identity), `runtime-inspect`
and `reconcile` on the reference and by a compiled native binary's `run` and
`runtime-inspect`; the file's SHA-256 is identical before and after every rejection and
no sidecar file appears. The legacy fixture edited the same way is refused by the legacy
`run` and `inspect`. The correctly migrated store keeps opening on all three engines;
a `user_version` edit combined with an alien declaration is `E_STORE_SCHEMA` (the
integer check stays first). `tests/test_migration.py` gains the sidecar cases: each of
`-journal`, `-wal`, `-shm` (also spelled through `./`) is `E_MIGRATION_BACKUP`, store
bytes unchanged, no default backup created, no sidecar file left behind; a separate
name beside them still migrates.

Limits: the check is a string comparison with the engine's own constants; it cannot
tell a store written under a semantics that changed without renaming its string. A
store opened by a connection in WAL mode may still gain `-shm`/`-wal` from SQLite
itself; that is SQLite's file handling, not a row written by the engine.

### 2026-10-27 — Repair 1 (durable_policy_scrutiny_r1 N1, N2)

**N1, sidecar names folded.** `is_sidecar` compared real paths as text; the default APFS
volume compares names case-insensitively and Unicode-normalization-insensitively, so
`S.SQLITE-journal`, `s.sqlite-WAL` or the NFD spelling of `café.sqlite-journal` named the
very file SQLite writes and deletes, the migration committed, and the `store_migrations`
row named a backup that no longer existed. Decision: both real paths are NFC-normalized
and case-folded (`migration.folded`) before the comparison, on every filesystem; a
case-sensitive volume therefore refuses the same spellings although it would not have
folded them (one rule, no filesystem probing). A sibling such as `<store>-backup` still
migrates. Second line of defence: the backup is re-read **inside** the transaction, before
`COMMIT`; if it is missing or its SHA-256 changed, `migrate` raises `E_MIGRATION_BACKUP`
and rolls back, so the store keeps its bytes. Observed limit (bypassing the name check on
purpose, `reports/durable_policy_r1_repair_1/intx-bypass.log`): a backup written at
`<store>-journal` is clobbered during the transaction and the pre-commit check rolls back;
a backup written at `<store>-wal` is adopted by SQLite as the connection's WAL and deleted
at close, *after* the pre-commit check passed, so only the post-commit verification can
report it. The name refusal is the defence that matters; both checks stay.

**N2, `store-info` on non-text values.** `describe_connection` copied `store_meta` and
`store_migrations` values as SQLite returned them and `json.dumps` crashed on a BLOB. A
BLOB is now rendered as `{"blob_hex": …}` (a non-text key as its `repr`); the store is
still `status: unknown` with `semantics_conflict: true`, and every engine's refusal
(`E_STORE_SEMANTICS`, non-text is a mismatch) is unchanged.

Tests: `test_migration.test_folded_sidecar_names_reject_and_a_vanishing_backup_rolls_back`
(seven case spellings, an upper-cased directory, NFC/NFD both ways for three suffixes, the
bypassed name check rolling back, the store migrating normally afterwards) and
`test_store_info_describes_non_text_declarations`.

### 2026-10-27 — Repair 2 (durable_policy_revalidation_r1 N5)

**N5, a TEXT cell that is not UTF-8.** `UPDATE store_meta SET value=CAST(X'ff00fe' AS TEXT)`
is a TEXT cell sqlite3 cannot turn into a `str`; its default text factory refused the whole
row, so the reference, the legacy engine, `store-info` and `migrate` all answered
`E_HOST_IO "Could not decode to UTF-8 column 'value'"`, while the native engine converted the
cell to an owned `rusqlite::types::Value` and panicked (caught: `E_NATIVE_PANIC`, stderr).
Decision: such a cell is a declaration that is not this engine's and is judged like any
other. `runtime.tolerant_text(db)` swaps the connection's text factory for the duration of
the `store_meta`/`store_migrations` reads (and `logical_hash`), delivering an undecodable cell
as `runtime.UndecodableText` (a `bytes` subclass); `check_declared_meta` then refuses it with
`E_STORE_SEMANTICS "Store declares semantics b'\xff\x00\xfe'; this engine is …"`.
`durable.rs::check_declared_meta` reads the cell as a `ValueRef` and prints the bytes as
Python's `repr` (`bytes_repr`), so the message is word-for-word the reference's. `store-info`
renders the cell as `{"invalid_utf8_hex": …}` (a BLOB stays `blob_hex`; an undecodable key is
its `repr`), keeps `status: unknown` with `semantics_conflict`, and `logical_hash` digests it
by that hex (distinct from a BLOB of the same bytes; every other cell is digested as before, so
no recorded hash changes). `require_migratable` now guards the set-membership test, which a
dict-rendered declaration (`blob_hex` since repair 1, `invalid_utf8_hex` now) on an
unknown-schema store turned into a `TypeError` traceback; it is `E_STORE_SEMANTICS`.

Tests: `test_durable_policy.test_undecodable_declaration_is_a_semantics_refusal_on_every_engine`
(semantics and format cells on a general store: reference and native run/resume/new identity/
`runtime-inspect`, one message, bytes unchanged, no identity, `store-info` describes, `migrate`
refuses; the legacy engine on the seed store) and
`test_migration.test_store_info_describes_undecodable_text` (value, key and a `store_migrations`
column).

### 2026-10-27 — Repair 3 (durable_policy_revalidation_r2 M1)

**M1, a valid text declaration with an escaped or non-printable character.** The reference
rendered a text declaration with Python's `repr(str)` (`'\n'`, `'\x85'`, `"''"`), the native
engine printed it raw inside single quotes; same code `E_STORE_SEMANTICS`, two messages. Python's
`repr` is not a target the native engine can meet: it escapes whatever the interpreter's Unicode
database calls non-printable, and that database differs between the two reference interpreters
(3.11 carries Unicode 14.0, 3.15 Unicode 17.0), so `repr('\U0001fa89')` is `'\U0001fa89'` on
3.11 and the character itself on 3.15 (`reports/durable_policy_r1_repair_3/repro-before.log`).
Decision: one documented rendering, `runtime.declaration_repr`, used by the legacy and general
reference engines, and `durable.rs::text_repr`, the same rule in Rust: quotes as `repr` chooses
them (double only when the text holds `'` and no `"`), backslash, the quote, tab, newline and
return escaped, the other C0 controls, DEL and the C1 controls (U+0080–U+009F) as `\xhh`, and
every other code point literal. Bytes that are not UTF-8 keep `repr(bytes)` (`bytes_repr`),
which is Unicode-database independent and byte-equal across engines since repair 2; the Rust
side now derives both from one `python_repr` over code units. A zero-width or unassigned code
point is therefore shown as itself on every engine rather than escaped on some; a diagnostic that
needs the code points can read the cell with `store-info`.

Tests: `test_durable_policy.test_valid_text_declaration_is_rendered_identically_by_every_engine`
(fourteen texts, expected message computed from the rule in the test; reference and native
resume and `runtime-inspect`; the legacy engine on the seed store with `"it's\n"`).
