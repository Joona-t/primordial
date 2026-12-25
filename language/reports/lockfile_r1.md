# Summary

Implementation receipt for VAL-F-LOCK (package identity and lockfiles), written by
Claude on 2026-10-27 on `claude/primordial-language-continue`. Primordial module
closures can be locked to exact byte identities in a location-independent
`primordial.lock`; `check`, `run` and `compile` verify the lock before loading, before
a store is opened and before Cargo runs. Edited, missing, colliding and escaping
dependencies reject with distinct codes and leave no effect behind. Worker receipt
with self-test evidence; not an independent gate verdict.

# Implemented

- `primordial/lockfile.py`: `lock_from_program` / `build_lock` (entries per module:
  relative path derived from the logical name, UTF-8 byte count, SHA-256, sorted
  imports; closure hash; `lock_hash` over the canonical JSON), `read_lock` (schema,
  semantics, field set, self-hash, entry listed), `verify_lock` (safe relative path,
  derived-path equality, existence, root containment after strict resolution, device
  and inode collision, size and digest), `locked_load` (verify, load, then closure set
  and hash must equal the lock), `write_lock` (atomic replace; `unchanged`,
  `E_LOCK_EXISTS`, or `updated` with added/removed/changed names).
- CLI: `primordial lock FILE [--root R] [--output P] [--update]`; `--lock PATH` on
  `check`, `run`, `compile`. Legacy v0.1 workflows reject `lock`/`--lock` with
  `E_ARGUMENT`.
- Registered `E_LOCK_*` (and the earlier `E_PACKAGE_*`, `E_NATIVE_SPACE`) in
  `design/editor/diagnostic-codes.json`; spec and README paragraphs; repair row.
- `tests/test_lockfile.py` (9 methods) and `design/lockfile.md`.

# Left Undone

1. No independent VAL-F-LOCK validation has run.
2. The lock covers Primordial modules only: not the foreign registry (which has its
   own identity), not Cargo or Python packaging (covered by their own lock and
   receipts).
3. The LSP and formatter do not read the lock; they operate on source text.
4. A lock is not signed; it is a reviewable statement of intent, not proof of origin.
5. The loader's existing limits (128 modules, 8 MiB closure) bound the lock; the
   lock reader additionally caps the file at 4 MiB.

# Files Changed

Product: `language/primordial/lockfile.py` (new), `language/primordial/__main__.py`
(parser options and dispatch), `language/design/editor/diagnostic-codes.json`.
Tests: `language/tests/test_lockfile.py`. Docs: `language/design/lockfile.md`,
`language/SPEC-v1.md`, `language/README.md`, dated records in `VALIDATION.md`,
`REMEMBRANCE.md`, root `BUGS_AND_ITERATIONS.md`, `plan.md`. Evidence:
`language/reports/lockfile_r1/`.

# Verification

- `tests/test_lockfile.py`: **9 passed, 1.1 s** on first run (`lockfile_r1/test-lockfile.log`).
  Temporary three-module package (`main` → `util` → `data`) driven through the real
  CLI: create (`created`, three modules, canonical JSON, relative paths, per-module
  SHA-256 equal to file bytes, closure hash equal to `check`); reuse (`unchanged`);
  `check --lock`, `run --lock` (value 42) and durable `run --lock` succeed; two
  differently located copies yield byte-identical locks.
- Edited `data.prm`: `run --lock` → `E_LOCK_MISMATCH` and the requested store file
  does not exist; `check --lock` and `compile --lock` reject, no binary; `lock` →
  `E_LOCK_EXISTS`; `lock --update` → `updated`, `changed: ["data"]`; value 43 after.
- Deleted `data.prm` → `E_LOCK_MISSING`, no store. Symlink to an identical file
  outside the root → `E_LOCK_ESCAPE`, no store. Lock edited to `../outside.prm` →
  `E_LOCK_ESCAPE`; to another module's path → `E_LOCK_INVALID`; a second entry hard
  linked to the same file → `E_LOCK_COLLISION`. Digest edited without refreshing
  `lock_hash` → `E_LOCK_INVALID`; wrong schema → `E_LOCK_SCHEMA`; malformed JSON →
  `E_LOCK_INVALID`; another entry file → `E_LOCK_ENTRY`; absent lock → `E_LOCK_MISSING`.
  Legacy workflow → `E_ARGUMENT`. `write_lock` refuses a missing parent and a
  symlinked output.
- Full suites after the change are recorded in `VALIDATION.md` (dated section).

# Guidance Suggestions

Run the VAL-F-LOCK validator with its own temporary package and its own tampering,
not the test's. Consider whether `run` with a durable store should *require* a lock
for new run identities, which would turn an accidental edit into a refusal rather
than a fresh run; that is a policy decision for the owner. VAL-F-MIGRATION is the
next open gate in `ops/decisions/distribution-readiness.md`.
