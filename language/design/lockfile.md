# Module lockfile — research and plan (VAL-F-LOCK)

Recorded 2026-10-27 by Claude on `claude/primordial-language-continue`. Contract:
dependencies have exact content identities and a lockfile with reproducible
resolution; mismatch or path escape rejects before execution. Evidence: a temporary
dependency package, lock creation and reuse, and rejection of edited, missing,
colliding and traversing dependencies.

## Research: what the loader already guarantees

`general/checker.py::load` resolves imports as host-rooted logical names
(`a.b` → `<root>/a/b.prm`), resolves each path strictly and requires it to stay
under the root (symlink escapes reject), requires the file's `module` declaration to
match the import, rejects cycles, caps module count and closure size, and builds
`closure_hash = sha256(json([(name, source) …] sorted))`. The durable runtime binds
`closure_hash` into run identity, so an edited dependency already rejects a resume
with `E_RUN_MISMATCH` (tested in `test_general_core`).

What is missing is a committed, human-reviewable statement of *which* bytes a program
is supposed to depend on, checked **before** a fresh run, a compile, or a store is
opened. Today the first run of an edited closure simply becomes a new identity.

## Decisions

1. **Format.** `primordial.lock` is canonical JSON (`primordial-lock-1`):
   `semantics`, `entry` (logical module), `entry_path` (relative to the root),
   `modules` keyed by logical name with `path` (relative, derived from the logical
   name except for the entry), `sha256` of the UTF-8 bytes, `bytes`, sorted
   `imports`; `closure_hash`; and `lock_hash`, the SHA-256 of the canonical JSON
   without itself. No absolute paths, so the lock is location independent, matching
   the closure hash's own independence from directory location.
2. **Verification order.** `--lock` verification runs before `load`, before any store
   is opened and before Cargo is invoked. For every locked module: the recorded path
   must be relative, contain no `..`, and equal the path the logical name derives
   (`E_LOCK_INVALID` otherwise); the file must exist (`E_LOCK_MISSING`), resolve
   under the root (`E_LOCK_ESCAPE`, which wins over a matching hash), and hash to the
   recorded digest with the recorded size (`E_LOCK_MISMATCH`). Two entries resolving
   to one filesystem object (`st_dev`, `st_ino`) are `E_LOCK_COLLISION`. A lock whose
   `lock_hash` does not recompute is `E_LOCK_INVALID`; wrong schema or semantics is
   `E_LOCK_SCHEMA`; a different entry file is `E_LOCK_ENTRY`. After loading, the
   closure's module set and `closure_hash` must equal the lock's (`E_LOCK_MISMATCH`),
   so nothing outside the lock can enter the closure.
3. **Creation and reuse.** `primordial lock FILE [--root R] [--output P] [--update]`
   loads the closure (so every loader rejection applies), computes entries and
   writes atomically with `os.replace`. If the lock exists and is identical the
   result is `unchanged`; if it differs, `E_LOCK_EXISTS` unless `--update`, which
   reports which modules were added, removed or changed. The default output is
   `<root>/primordial.lock`.
4. **Scope.** This locks Primordial source modules. It is not the Cargo lock, not the
   Python package metadata and not the foreign registry (which pins executables and
   descriptors with its own identity). `compile --lock` verifies before Cargo runs;
   the compiled binary already embeds `closure_hash`.

## Plan and tests (`tests/test_lockfile.py`)

Temporary package: `main.prm` importing `util`, `util` importing `data`. Through the
real CLI: `lock` creates; `lock` again is `unchanged`; `check/run --lock` succeed with
the same `closure_hash`; editing `data.prm` → `run --lock` fails `E_LOCK_MISMATCH`
and the requested store file is never created; `lock` without `--update` fails
`E_LOCK_EXISTS`, with `--update` reports `changed: ['data']`; deleting `data.prm` →
`E_LOCK_MISSING`, no store; replacing `data.prm` with a symlink to an identical file
outside the root → `E_LOCK_ESCAPE`; a lock edited to point `data` at
`../outside.prm` → `E_LOCK_ESCAPE`; two entries at one path → `E_LOCK_COLLISION`;
a hash edited without refreshing `lock_hash` → `E_LOCK_INVALID`; wrong schema →
`E_LOCK_SCHEMA`; another entry file → `E_LOCK_ENTRY`; a legacy v0.1 source with
`--lock` → `E_ARGUMENT`; `data.prm` replaced by a symlink to itself → `E_LOCK_MISSING`
(and plain `check` → `E_IMPORT`) on Python 3.11 and 3.15 alike, because `pathlib` before
3.13 reports a symlink loop as `RuntimeError` and the loader now maps it to `OSError`
(repair after `validation/fgates_scrutiny_r1` D3). Direct API checks that the lock is canonical JSON with
relative paths only and that two creations in differently located copies of the
package produce identical lock bytes.

Not established: locking across package roots (one root per program), signing,
or dependency fetching, which Primordial does not do.
