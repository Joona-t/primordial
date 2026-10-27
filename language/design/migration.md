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
