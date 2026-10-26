# Summary

Implementation receipt for VAL-F-MIGRATION (versioned storage migration), written by
Claude on 2026-10-27 on `claude/primordial-language-continue`. A store written by the
seed commit `5e709ec` is read and resumed unchanged by today's engine; unknown versions,
unknown declared semantics and unknown migration names reject before any write; the one
supported migration (`meta-1`) backs the store up, runs in a single transaction, rolls
back on interruption and completes on the next attempt with exactly one receipt; every
engine, including the Rust runtime, keeps opening migrated stores. Worker receipt with
self-test evidence; not an independent gate verdict.

# Implemented

- `tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite`: a legacy store the
  seed commit's own code wrote (paused after step 4 of 8, one completed effect, two
  artifacts, empty outbox), with the seed's own `inspect` output and a receipt naming
  the commit, command, Python version and SHA-256. Complements Codex's SQL-dump fixture.
- `primordial/migration.py`: `store_info` (read-only `mode=ro`: `user_version`, table
  set, row counts, inferred format and semantics, declared `store_meta` values,
  applied migrations, logical hash); `migrate` (format gate, online backup with
  logical-hash equality, `BEGIN IMMEDIATE` … `COMMIT`, rollback on any failure,
  `unchanged` when already applied, backup reuse when a prior attempt was interrupted,
  `E_MIGRATION_BACKUP` when an existing backup differs); `logical_hash`.
- Migration `meta-1`: adds `store_meta` (schema, format, semantics, migrated_by) and
  `store_migrations` (name, format, pre-hash, backup path and hash, tool version,
  applied_at). `user_version` is deliberately unchanged, so no engine needed a change.
- CLI: `primordial store-info --store S`, `primordial migrate --store S --to meta-1
  [--backup P] [--fault after-backup|before-commit]`. Codes `E_STORE_EMPTY`,
  `E_STORE_SEMANTICS`, `E_MIGRATION_UNKNOWN`, `E_MIGRATION_INTERRUPTED`,
  `E_MIGRATION_BACKUP` registered. Spec and README paragraphs.
- `tests/test_migration.py` (8 methods) and `design/migration.md`.

# Left Undone

1. **Engines still key on `user_version` alone.** A wrong `semantics` string in
   `store_meta` is detected by `store-info` and refused by `migrate`, but the runtimes
   do not read it. Enforcing it means a coordinated change in both Python runtimes and
   the Rust runtime; recorded as follow-up, not done here.
2. Only one migration exists and it is additive. No schema-changing migration has been
   exercised, so the framework's handling of row rewrites is untested.
3. `applied_at` is wall-clock; it is a receipt field and not part of identity.
4. No independent VAL-F-MIGRATION validation has run.

# Files Changed

Product: `language/primordial/migration.py`, `language/primordial/migration_cli.py`
(new), `language/primordial/__main__.py` (hook), `language/design/editor/diagnostic-codes.json`.
Fixtures: `language/tests/fixtures/stores/seed-5e709ec-remembrance-paused.{sqlite,inspect.json,receipt.json}`.
Tests: `language/tests/test_migration.py`. Docs: `language/design/migration.md`,
`language/design/distribution.md`, `language/SPEC-v1.md`, `language/README.md`, dated
records in `VALIDATION.md`, `REMEMBRANCE.md`, root `BUGS_AND_ITERATIONS.md`, `plan.md`.
Evidence: `language/reports/migration_r1/`.

# Verification

- Fixture provenance: `git archive 5e709ec language`, then the seed's CLI ran the
  remembrance example once (`migration_r1/seed-build-run.json`: paused, 4 of 8). The
  fixture receipt records SHA-256 `bffc5f60…5380` and the test re-verifies it.
- Before any product change, the current CLI resumed a copy of the seed store: paused
  at 7, complete at 8, identical replay, one outbox row, one effect, eight steps.
- `tests/test_migration.py`: **8 passed, 4.1 s** (`migration_r1/test-migration.log`):
  fixture read unchanged (store-info `primordial-core-1`, current `inspect` equal to the
  seed's own inspect, read-only hash stable); migrate → backup created with equal
  logical hash, `user_version` still 1, inspect unchanged, resume to completion with one
  outbox row and identical replay, second migrate `unchanged` with one receipt and the
  backup untouched; `--fault before-commit` → `E_MIGRATION_INTERRUPTED`, logical hash
  equal to the fixture, no `store_meta`, next migrate `migrated` with `backup: reused`
  and one receipt; `--fault after-backup` leaves the store untouched; `user_version` 7 →
  `E_STORE_SCHEMA` with identical file bytes and no backup; empty file →
  `E_STORE_EMPTY`; `--to meta-2` → `E_MIGRATION_UNKNOWN`; edited `semantics` →
  `store-info` `unknown` and `migrate` `E_STORE_SEMANTICS` with no change; differing
  pre-existing backup → `E_MIGRATION_BACKUP` with no change; Codex's SQL-dump fixture
  migrates and runs; a general inventory store migrates (`user_version` 2) and both the
  reference runtime and a freshly compiled native binary replay it identically.
- Full suites after the change are recorded in `VALIDATION.md` (dated section).

# Guidance Suggestions

Run the VAL-F-MIGRATION validator with its own fixture built from `5e709ec` and its own
interruption points. Decide whether engines should enforce `store_meta.semantics`;
if yes, that is one coordinated change across `runtime.py`, `general_runtime.py` and
`durable.rs` with conformance tests on both sides. VAL-F-TRACE is the last open
F-gate from `distribution-readiness.md`.
