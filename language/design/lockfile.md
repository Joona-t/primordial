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
   (`E_LOCK_INVALID` otherwise); `bytes` must be an integer within `0..=1 MiB`, the
   module source limit, or the entry is malformed (`E_LOCK_INVALID`) before any file is
   read (`reports/simplicity_repair_2.md`: 2**70 and 2**62 once sized a read); the file must exist (`E_LOCK_MISSING`), resolve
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

## 2026-10-27 — A new durable run identity requires a verified lock

Recorded by Claude (lane `durable_policy_r1`) from the owner's decision of the same
night (`ops/decisions/owner-decisions-2026-10-27.md`, "Lockfile policy for durable
runs": **"Require --lock for new identities."**) and from observation O1 of
`validation/native_revalidation_r1/report.md`.

### Research

- `primordial run FILE --store S --run-id R` on a general program reaches
  `general_runtime.execute_general`, which validates the adapter identity, the entry,
  and the declared effects against grants, then opens `GeneralStore(path)` (this
  creates the file) and constructs `DurableHost`, which validates the run id and
  inserts the `g_runs` identity row when none exists. Only then does `evaluate` run,
  and `Evaluator.__init__` is where `fuel`/`depth_limit` are validated (`E_BUDGET`).
  So a rejected `--fuel 0`, `--depth-limit 0|257` or malformed `--run-id` leaves a new
  store file with one identity row (O1; reproduced in
  `reports/durable_policy_r1/baseline-repro.log`). The native CLI (`cli.rs`) has the
  same order: `DurableHost::open` (which opens the journal and inserts the row) and then
  `evaluate`, which validates fuel and depth.
- With `--lock`, `locked_load` verifies every locked module before `load`; nothing about
  the store is consulted. Without `--lock`, a durable run of any closure mints a new
  identity on first use; the lock was optional everywhere.
- A compiled native binary embeds its closure (`closure_hash` in the IR) and has no
  `--lock` option; `compile --lock` verifies the lock before Cargo runs.

### Decisions

1. **Policy lives in the CLI, mechanism in the runtime.** `execute_general` gains
   `allow_new_identity=True`. When it is `False` and no `g_runs` row exists for the run
   id (checked read-only, `mode=ro`, before the store is opened for writing; a missing
   file, a file without a `g_runs` table or a row-less table all mean "new"), the run is
   refused with **`E_LOCK_REQUIRED`** and no file is created or changed. The CLI's
   durable branch passes `allow_new_identity=bool(args.lock)`: a lock that reached this
   point was verified by `locked_load`. Library callers (tests, the native parity
   harness) keep the default and are unchanged; they are not the CLI.
2. **Order of rejections, all before the store opens:** `--lock` verification
   (`E_LOCK_*`) → input JSON (`E_INPUT`) → `--store`/`--run-id` pairing (`E_ARGUMENT`)
   → adapter (`E_ADAPTER`) → entry (`E_ENTRY`) → grants (`E_PERMISSION`) → run id
   (`E_RUN_ID`) → fuel and depth (`E_BUDGET`, the same predicate and message as the
   evaluator's) → new-identity policy (`E_LOCK_REQUIRED`) → store open
   (`E_STORE_SCHEMA`, `E_STORE_SEMANTICS`, `E_HOST_IO`). Argument failures come before
   the lock policy so that an operator sees the argument error whether or not a lock is
   present. Resuming an existing identity is unchanged with or without `--lock`; with
   `--lock` the lock is still verified first.
3. **What is unchanged:** `check`, `compile`, `lock`, `run` without a store, legacy
   v0.1 workflows (`--lock` stays `E_ARGUMENT` there), `runtime-inspect`, `reconcile`,
   `trace`, `migrate`.
4. **Native: what is and is not enforced.** (Superseded the same night; see "2026-10-27 —
   The binary applies the rule" below.) A compiled binary runs its embedded closure;
   it has no lockfile option and **does not** refuse to mint a new identity. The only
   point where a lock can gate it is `compile --lock`, which is optional by the owner's
   decision. So: a binary built with `compile --lock` ran from a verified closure at
   build time, and its run identity binds that closure's hash; a binary built without a
   lock has no such statement. Nothing in the binary records whether the lock was
   verified at compile time. Operators who need the policy on native hosts must apply
   it at compile time or around the binary; the runtime does not do it for them.
5. **O1 on the reference:** run id and fuel/depth are validated in `execute_general`
   before the store opens; a rejected run leaves no file. **O1 on native** needs the
   same reordering in `cli.rs` (`evaluate`'s fuel/depth check must run before
   `DurableHost::open`); `cli.rs` is outside this lane and the change is left as a
   patch in `reports/durable_policy_r1/`, not applied.

### Plan and tests

`tests/test_durable_policy.py` (real CLI): new identity without `--lock` →
`E_LOCK_REQUIRED`, store file absent; with `--lock` → runs; resume without `--lock` →
same result; resume with `--lock` → same result; module edited then resume with
`--lock` → `E_LOCK_MISMATCH`; existing store, unknown run id, no lock →
`E_LOCK_REQUIRED` and the store's SHA-256 unchanged; `run` without a store needs no
lock; `compile` without a lock still compiles and the binary mints a new identity (the
documented non-enforcement is asserted, not hidden). O1: `--fuel 0`, `--depth-limit 0`
and `257`, and a malformed run id with `--store` on a fresh path → `E_BUDGET`/`E_RUN_ID`
and no store file on the reference; the same assertions run against the native binary
and fail until `cli.rs` is reordered. `tests/test_general_core.py`,
`tests/test_runtime_v1.py` and `tests/test_migration.py` durable CLI runs that mint new
identities now create a lock first and pass `--lock`.

Not established: the read-only existence check and the later open are two steps; a
concurrent process can mint the identity between them, in which case the run resumes
(the identity check in `DurableHost` still applies). A WAL-mode store may gain SQLite's
`-shm` file from the read-only check. Other lanes' tests that mint identities through
the CLI without `--lock` will fail until they pass a lock; they are listed in the receipt.

### 2026-10-27 — Repair 1 (durable_policy_scrutiny_r1 N3, native O1)

Typed inputs were validated by `evaluate`, after the store was open, so
`--inputs '{"text": 5}'` minted an identity row carrying the rejected inputs and the
corrected invocation under the same run id was `E_RUN_MISMATCH`, on both engines. The
predicate (`E_ENTRY` for a generic entry, `E_INPUT` for parameter names, `E_INPUT_TYPE`
per member, opaque handles refused) now lives in one function per engine,
`general.evaluator.validate_inputs` and `cli.rs::admit_inputs`, called by `evaluate` and,
before any store is opened, by `execute_general` and by the native durable path. The
native budget check (`cli.rs::budgets`) is shared the same way and runs before
`DurableHost::open`, which closes O1 on native (the seven-line patch of
`reports/durable_policy_r1/` is superseded by this factoring).

Order of rejections. Reference: `--lock` → inputs JSON → store/run-id pairing → adapter →
entry → grants → typed inputs → run id → fuel/depth → lock policy → store open. Native:
inputs JSON → pairing → entry → capabilities/timeout/provider → grants → typed inputs →
fuel/depth → run id (inside `DurableHost::open`) → store open. The engines differ only in
the relative order of run id and budgets (pre-existing; a run with both faults names a
different one per engine). The native binary still does not enforce the lock policy.

Test: `test_durable_policy.test_rejected_arguments_leave_no_store_on_either_engine` now
covers `--fuel 0|-3`, `--depth-limit 0|257|-1`, a malformed run id, a wrong-typed input,
an extra field, an empty object and an array, on a fresh path (no file; the corrected
invocation under the same id completes) and on an existing store (bytes unchanged, no
identity row), on both engines.

### 2026-10-27 — Repair 2 (durable_policy_revalidation_r1 N4)

`cli.rs::execute` judged `--timeout` and `--max-output-bytes` with the other host budgets but
read `--max-calls` while assembling the host options, after the lock policy, so a lockless
run with `--max-calls -1` was `E_LOCK_REQUIRED` on native and `E_BUDGET` on the reference
(no store either way). The counter is now evaluated beside `--max-output-bytes`; both engines
name the budget. Native order: inputs JSON → pairing → entry → capabilities/timeout/
output bytes/calls/provider → grants → typed inputs → fuel/depth → run id → lock policy →
store open. Test: `--max-calls -1`, `--max-output-bytes -1` and `--timeout 0` join the cases of
`test_rejected_arguments_leave_no_store_on_either_engine`, with and without `--lock`.

### 2026-10-27 — Repair 3 (durable_policy_revalidation_r2 W1 and the `--timeout` text)

**W1, a WAL-mode store.** The engines never write a WAL store, but a store switched to WAL by
hand (`PRAGMA journal_mode=WAL`, then closed) resumed on the reference and not on the lockless
native binary: `durable::run_exists` opened it read-only, and the system SQLite the binary links
(`/usr/lib/libsqlite3.dylib`, 3.54.0 Apple build) answers `unable to open database file` to a
plain read-only open of a WAL store that has no `-shm` index, where Python's SQLite 3.53.1 creates
the index. `runtime-inspect` on either engine left `-wal`/`-shm` behind (a read-only connection
cannot remove them). Decision: the read-only surfaces of both engines (`run_exists`, which the
lock policy consults, and `runtime-inspect`) follow the trace lane's rule, now `trace.no_live_wal_index`:
a store whose header bytes 18/19 say WAL, with no `-shm` and no or an empty `-wal`, has no
connection open on it and is opened `immutable=1` (`general_runtime.read_only_uri`,
`durable.rs::open_read_only`), which creates no file and which every SQLite accepts; every other
store opens `mode=ro` as before. Nothing changes for the rollback-journal stores the engines
write. Limits: the engines' own read-write connection (the resume itself) still creates the
WAL files SQLite needs, and the Apple build keeps them after close where Python's SQLite removes
them; they belong to a WAL-mode store and are not removed by the product. A WAL store whose `-wal`
holds frames but has no `-shm` is still read `mode=ro` (the only consistent read) and may fail
read-only on that library in a read-only directory.

**`--timeout` text.** `cli.rs` rejected a non-positive, non-finite or unparsable `--timeout` with
`E_BUDGET "Finite positive timeout required"`; the reference's `Budget` (and the binary's own
`process::Budget::new`) say `"Positive deadline required"`. One text now. The reference's argparse
still answers `rc 2` for an unparsable float where the binary says `E_BUDGET` (recorded by the
validators, unchanged).

Tests: `test_durable_policy.test_wal_mode_store_is_read_by_both_engines_without_creating_side_files`
(resume and `runtime-inspect` on both engines with no file created, the lock policy on a WAL
store, an undecodable declaration on it) and
`test_timeout_rejection_names_the_deadline_on_both_engines` (`0`, `-1`, `inf`, `nan`, with and
without `--lock`, no store).

## 2026-10-27 — The binary applies the rule (repair `simplicity_repair_1`)

The simplicity audit (`validation/simplicity_r1`, F3) found two error paths for one
action: the reference refused to mint a new durable identity without `--lock` while a
compiled binary minted it and created the store. The owner's decision names the action,
not an engine, so the binary now applies it (`native_src/src/cli.rs`, `lock.rs`,
`durable.rs::run_exists`): after grants, inputs, budgets and the run id, and before
`DurableHost::open`, a run id with no `g_runs` row (checked read-only; a missing file or
table counts as new) is `E_LOCK_REQUIRED` with the reference's message unless `--lock`
was given. The binary's `--lock PATH` runs the integrity checks of `lockfile.read_lock`
with the same codes and messages (size, JSON, object, schema, semantics, field set,
`lock_hash` over `codec::canonical`, module entries, entry listed) and then requires the
lock's `closure_hash` and `entry` to equal the embedded IR's (`E_LOCK_MISMATCH` "Closure
hash differs from lock"). Since N5 (2026-10-29, below) the binary also compares each
locked module's `bytes` and `sha256` with the source text embedded in its IR (the same
bytes `lock` hashed) and requires the locked module set to equal the embedded closure;
it reads no module files, which were checked when `lock` wrote them and, with `compile
--lock`, at build time. The module-entry `bytes` bound (`0..=1 MiB`, item 2 above) is
made by both engines since repair 3 of the native lane (`simplicity_revalidation_r2` P2
recorded it as reference-only on the tree of 2026-10-27; `lock.rs` `MAX_SOURCE_BYTES` and
`tests/test_native_perf.py` `test_module_entry_statements_are_made_by_both_engines`
pin it on both). `--lock` on `runtime-inspect`/`reconcile` is `E_ARGUMENT`, as the
reference parser refuses it there. `tests/test_durable_policy.py` asserts the shared
behaviour on both engines, including tampered, corrupt, wrong-schema and absent locks.

## 2026-10-29 — The binary makes the entry statement too (repair `native_perf_r1_iter1_repair_2`, O2)

`verify_lock` makes three statements in order: the lock is intact (`read_lock`), it was written for
this entry file (`E_LOCK_ENTRY`), the closure is the locked one (`E_LOCK_MISMATCH`). The binary made
the first and the third because it had no entry path, so another program's lockfile was
`E_LOCK_ENTRY` on the reference and `E_LOCK_MISMATCH` on the binary (the T7 code-name difference the
durable_policy validators recorded three times). `compile` now embeds the entry path relative to the
package root, resolved by the same `resolve_root(file, root)` that `lock` uses, into the generated
`main` (`cli::main_entry(IR, Some("<entry_path>"), dispatch)`), and `lock.rs` compares it at the
reference's position with the reference's words. The statement is about the compile-time pair
(file, root): a lock written under another root names another `entry_path` and is refused by the
binary as the reference refuses it when run under the compile-time root. A binary built through the
library without a source path (`compile_program(..., entry_path=None)`) skips the statement and
keeps answering with the closure hash, as before. `read_lock` now requires `entry_path` to be text
(`E_LOCK_INVALID "Lockfile entry path must be text"`, both engines); previously a numeric
`entry_path` with a recomputed `lock_hash` reached the reference's message concatenation as a
`TypeError`. (This section originally ended "The native limit stands: a binary still cannot re-read module bytes
(T3/T9)"; corrected 2026-10-29: false, see the N5 section below. A binary carries every module's source text in
its embedded IR.)
Tests: `tests/test_native_perf.LockEntryParity`.

## 2026-10-29 — The binary makes every static module-entry statement (repair `native_perf_r1_iter1_repair_3`, N3, N4)

Of the statements `read_lock` and `verify_lock` make about a module entry, a binary can make every
one that needs no module bytes, and until this repair it made none of them beyond the field set and
types: a tampered lock (recomputed `lock_hash`) whose module `path` named another file or escaped the
root, or whose `bytes` was negative or above `MAX_SOURCE_BYTES`, ran to `complete` on a binary and
was refused by the reference. `lock.rs` now checks `bytes` within `0..=MAX_SOURCE_BYTES` inside the
"Malformed lock entry for …" check, and after the entry-path statement walks the modules in sorted
order (serde_json's `Map` is a `BTreeMap`, the reference's `sorted()`) making `E_LOCK_ESCAPE "Lock
entry for … is not a safe relative path"` and `E_LOCK_INVALID "Lock entry for … points at … instead
of …"` with the reference's words, stopping where the reference reads the file. The expected path of
the entry module is the embedded entry path, so a library-built binary (no path) skips that one
comparison. This section originally claimed that the module byte hash (`E_LOCK_MISMATCH "Locked
module … has changed"`) "needs bytes a binary does not carry (T3/T9)"; `bench_scrutiny_r2_iter1_revalidation_r3`
showed that false (N5) and the next section records the repair. True and still so: a `bytes` value
beyond u64 (2^70) is refused by both engines with `E_LOCK_INVALID` but different messages, because
serde parses it as a float and the canonical hash statement fires first. The compile
receipt now records `entry_path` (N4): the embedded path is a binary-identity input, so two operators
compiling one file under different roots get different binaries and receipts that say why.
Tests: `tests/test_native_perf.LockEntryParity` (`test_module_entry_statements_are_made_by_both_engines`,
`test_compile_receipt_records_the_entry_path`).

## 2026-10-29 — The binary makes the module-hash and module-set statements (N5, after `bench_scrutiny_r2_iter1_revalidation_r3`)

The validator of repair 3 found that a tampered lock (recomputed `lock_hash`) that listed a phantom
module, dropped a module of the closure, or carried a wrong module `sha256` or a statically valid but
wrong `bytes` ran to `complete` on a binary while the reference refused it, and that the "limit" this
record and `lock.rs` gave for the hash case was false: the IR a binary embeds carries each module's
exact source text (`general_ir.py` `'source': module.source`; the frontend decodes the file as strict
UTF-8 with no normalization, so re-encoding gives the file's bytes back and `sha256`/`len` equal the
lock's). `lock.rs` now finishes the reference's `verify_lock` module loop and makes `locked_load`'s
statements, in the reference's order and words: after a module's path statements, `E_LOCK_MISMATCH
"Locked module … has changed"` when the lock's `bytes` or `sha256` differs from the embedded source;
after the loop, `E_LOCK_MISMATCH "Closure differs from lock; unlocked: [...], unused: [...]"` (Python
`str(list)` spelling, module names are identifiers) when the locked module set is not the embedded
closure; then the closure hash and entry module as before. A locked module outside the closure has no
source in the binary, so the loop makes no byte statement about it and the set statement answers.

The one statement that stays about the disk: for a phantom module whose file is absent the reference
says `E_LOCK_MISSING "Locked module … is missing at …"` (it resolves the package root at run time),
while a binary has no package root and says `E_LOCK_MISMATCH "Closure differs from lock; unlocked: [],
unused: ['…']"`. When the phantom file exists with the locked bytes both engines make the set statement.
Both are refusals before any store or run effect. A library-built binary (no entry path) given another
program's lock now also answers with the set statement, which is the reference's first statement at
that point, rather than the closure-hash words.
Tests: `tests/test_native_perf.LockModuleStatements` (own lock completes with the same value; eight tampered
shapes equal on both engines: wrong `sha256` on a dependency and on the entry, `bytes` 0 and 1048576,
`data` dropped, `util` dropped, phantom present, sha-then-path order; the absent-phantom difference pinned).

## 2026-10-29 — H1: a hot rollback journal and the lockless resume (documented, not changed)

`durable_policy_revalidation_r3` H1: a `-journal` with the rollback-journal magic beside a rollback-mode
store (what a writer killed after the journal sync leaves) makes a lockless resume and `runtime-inspect`
answer `E_HOST_IO "attempt to write a readonly database"` on both engines, because the lock policy's
existence check (`general_runtime.run_exists`, `durable.rs::run_exists`) opens the store read-only and
SQLite cannot roll a hot journal back through a read-only connection. This is the policy working as
designed, not an exception to it: a lockless invocation must create and change nothing, and rolling the
journal back is a write. The recovery is the documented one for a new identity: run once with `--lock`
and the verified lockfile; the read-write open rolls the journal back and removes it, the original
identity and artifact are kept (main-file bytes unchanged throughout), and lockless resumes work again.
A snapshot of an uncommitted transaction (journal header not finalised) is not hot and resumes lockless.
Both engines agree on every step, so no engine changed; the sentence "resuming an existing identity needs
no lock" above is to be read with this one exception, which the SQLite message names but does not explain.

## 2026-10-31 — Integrity checks, one list (lane `lock_corpus`, S13 of `validation/simplicity_revalidation_r2`)

The lock entry schema was stated twice (`lockfile.py` `read_lock`/`verify_lock`/`locked_load` and `native_src/src/lock.rs`
`verify_lock`) and drifted once within a day (P2). This list is the one written statement of every check either engine makes
about a lock document, in the order the reference makes them, each with its code, its exact message, which engine makes it,
and where it is pinned on both engines. The corpus is `tests/test_lock_corpus.py` (`LockCorpus`); rows that already existed
in `tests/test_native_perf.py` (`LockEntryParity`, `LockModuleStatements`) or `tests/test_lockfile.py` are referenced, not
repeated. A check added to one engine, a message changed on one side, or a reordering, fails a row here before a validator
finds it. Line numbers are those of the tree of 2026-10-31 (`de4712b`).

1. `E_LOCK_MISSING` `Lockfile cannot be read: <OS text>` — both; the text after the prefix is each engine's own OS error
   (Python `[Errno 2] No such file or directory: '…'`, Rust `No such file or directory (os error 2)`). **Documented
   difference 1: prefix only.** `lockfile.py:83-87`, `lock.rs:66-68`. Pinned: `LockCorpus.test_01…` (absent path, a
   directory as the path; prefix asserted, suffix not).
2. `E_LOCK_INVALID` `Lockfile exceeds 4 MiB` — both; the read stops at 4 MiB + 1. `lockfile.py:85-89`, `lock.rs:67-71`.
   Pinned: `test_02…` (4 MiB + 1 bytes refused here; exactly 4 MiB of spaces reaches check 3).
3. `E_LOCK_INVALID` `Lockfile is not valid JSON` — both; invalid UTF-8, a BOM, an empty file, trailing bytes after the
   value, and nesting beyond the parser's depth all land here. `lockfile.py:90-93`, `lock.rs:72-73`. Pinned: `test_03…`.
   The parsers' tolerances differ beyond this statement: see F2 below.
4. `E_LOCK_INVALID` `Lockfile must be a JSON object` — both. `lockfile.py:94-95`, `lock.rs:74-76`. Pinned: `test_04…`
   (array, string, `null`).
5. `E_LOCK_SCHEMA` `Unsupported lockfile schema` — both; a missing or non-text `schema` is this, not check 7.
   `lockfile.py:96-97`, `lock.rs:77-79`. Pinned: `test_05…`; `test_lockfile.test_tampered_hash_schema_and_entry_reject`
   (reference).
6. `E_LOCK_SCHEMA` `Lockfile semantics do not match this implementation` — both; missing or other `semantics`.
   `lockfile.py:98-99`, `lock.rs:80-85`. Pinned: `test_06…`.
7. `E_LOCK_INVALID` `Lockfile has unexpected or missing fields` — both; the key set must be exactly `schema`, `semantics`,
   `entry`, `entry_path`, `modules`, `closure_hash`, `lock_hash`. `lockfile.py:100-102`, `lock.rs:86-102`. Pinned:
   `test_07…` (extra key, `modules` absent, `lock_hash` absent; precedes check 8).
8. `E_LOCK_INVALID` `Lockfile hash does not match its content` — both; `lock_hash` must be text equal to the SHA-256 of
   the canonical JSON of the other six fields (both canonical encoders agree on the floats, non-ASCII text and duplicate
   keys tried; duplicates are last-wins on both). `lockfile.py:103-106`, `lock.rs:103-111`. Pinned: `test_08…` (stale
   hash, numeric hash, upper-case hex, duplicate key); `test_durable_policy` `corrupt.lock` (code, both engines).
9. `E_LOCK_INVALID` `Lockfile lists no modules` — both; `modules` must be a non-empty object. `lockfile.py:107-109`,
   `lock.rs:112-116`. Pinned: `test_09…` (`{}`, `[]`, `null`; precedes check 10 and 11).
10. `E_LOCK_INVALID` `Malformed lock entry for <name>` — both, in key order (`sorted()` on the reference, `BTreeMap` on the
    binary): an entry must be an object with exactly `path`, `sha256`, `bytes`, `imports`; `path` and `sha256` text;
    `bytes` an integer (not a bool, not a float, not text) within `0..=1048576` (`MAX_SOURCE_BYTES`). `imports` is not
    examined by either engine (pinned: `test_imports_is_unexamined_by_both_engines`). `lockfile.py:110-118`,
    `lock.rs:117-131`. Pinned: `test_10…` (non-object entry, extra and missing field, non-text `path`/`sha256`, `bytes`
    `true`/`"12"`/`null`/`12.0`/`1e30`/`2^63`, first key judged first); `LockEntryParity` (`-1`, `1048577`);
    `test_lockfile.test_bytes_outside_the_source_limit_reject_without_traceback` (reference). **Documented difference 3**:
    `bytes` = 2^70 is this statement on the reference (Python parses the integer) and check 8 on the binary (serde parses
    it as a float, so the canonical text differs); pinned as such in `test_documented_difference_bytes_beyond_u64`.
11. `E_LOCK_INVALID` `Lockfile entry module is not listed` — both; `entry` must be a key of `modules` (`null` and a number
    are "not listed"). `lockfile.py:119-120`, `lock.rs:132-135`. Pinned: `test_11…`. A list or object `entry` is F1 below.
12. `E_LOCK_INVALID` `Lockfile entry path must be text` — both. `lockfile.py:121-123`, `lock.rs:136-139`. Pinned:
    `test_12…` (`null`); `LockEntryParity.test_non_text_entry_path…` (`7`).
    — Between 12 and 13 the reference resolves the invocation's entry file and root (`resolve_root`, `lockfile.py:36-46`:
    `E_LOCK_ENTRY` `Entry source or package root cannot be resolved` / `Entry source escapes package root`). Those are
    statements about the command line, not the document; the binary resolved the same pair at `compile` time.
13. `E_LOCK_ENTRY` `Lockfile was created for entry <locked>, not <this>` — both when the binary embeds an entry path
    (`compile` from the CLI); a library-built binary (`compile_program(..., entry_path=None)`) skips it.
    `lockfile.py:137-138`, `lock.rs:140-147`. Pinned: `test_13…` (precedes the module loop);
    `LockEntryParity.test_another_programs_lockfile…`, `test_library_build_without_a_source_path…`.
    The module loop, checks 14–20, runs in sorted key order; the first failing module's first failing statement answers.
14. `E_LOCK_ESCAPE` `Lock entry for <name> is not a safe relative path` — both; `safe_relative`: non-empty, no leading `/`,
    no `\`, no empty, `.` or `..` segment. `lockfile.py:127-130,143-144`, `lock.rs:36-42,158-165`. Pinned: `test_14…`
    (`/x`, `a\x`, empty, `./x`, `a//x`, `x/`, `a/../x`); `LockEntryParity` (`../one.prm`).
15. `E_LOCK_INVALID` `Lock entry for <name> points at <path> instead of <expected>` — both; `expected` is the lock's
    `entry_path` for the entry module and `name.split('.')` joined by `/` plus `.prm` otherwise; a library-built binary
    skips the entry module's comparison. `lockfile.py:145-147`, `lock.rs:166-179`. Pinned: `test_15…` (`entry` naming a
    listed non-entry module, a nested path, path-then-hash order); `LockEntryParity` (`two.prm`);
    `test_lockfile.test_tampered_lock_paths_reject` (reference).
16. `E_LOCK_MISSING` `Locked module <name> is missing at <path>` — **reference only**: the binary reads no module file
    (it carries each module's source in its IR) and has no package root at run time; for a module absent from the
    embedded closure it makes check 21 instead. **Documented difference 2: the set statement.** `lockfile.py:148-152`.
    Pinned: `LockModuleStatements.test_phantom_module_absent_from_disk_is_the_remaining_native_limit` (both answers);
    `test_lockfile.test_missing_dependency_rejects_before_any_effect`, `test_symlink_loop_rejects_as_missing…`.
17. `E_LOCK_ESCAPE` `Locked module <name> escapes the package root` — reference only (a resolved symlink leaving the root;
    the document is well formed, the disk is not). `lockfile.py:153-156`. Pinned: `test_lockfile.test_symlink_escape_rejects_even_with_identical_bytes`.
18. `E_LOCK_MISSING` `Locked module <name> is not a file` — reference only (the path resolves to something other than a
    regular file). `lockfile.py:157-158`. Not pinned by a test [unverified in this round: no row exercises a directory at a
    module path].
19. `E_LOCK_COLLISION` `Locked modules <a> and <b> resolve to one file` — reference only (`st_dev`, `st_ino`); the binary
    answers a phantom hard link with check 21. `lockfile.py:159-163`. Pinned: `test_19…` (both answers, as a difference of
    class 16); `test_lockfile.test_tampered_lock_paths_reject` (reference).
20. `E_LOCK_MISMATCH` `Locked module <name> has changed` — both; the reference reads `bytes + 1` bytes of the file and
    compares length and SHA-256, the binary compares the embedded source text's length and SHA-256; a module outside the
    embedded closure gets no byte statement from the binary (check 21 answers). `lockfile.py:164-167`, `lock.rs:180-189`.
    Pinned: `LockModuleStatements` (wrong `sha256` on a dependency and the entry, in-range wrong `bytes`, sha-then-path
    order); `test_20_21…` (hash on an earlier key before escape on a later one).
21. `E_LOCK_MISMATCH` `Closure differs from lock; unlocked: [...], unused: [...]` — both, after the loop (after `load` on
    the reference, so loader diagnostics precede it there); the lists are Python `str(sorted(list))`. `lockfile.py:176-179`,
    `lock.rs:191-204`. Pinned: `LockModuleStatements` (dropped `data`, dropped `util`, phantom present); `test_20_21…`
    (precedes check 22). The spelling of a name containing `'` agreed since 2026-10-31 (F3 closed; `test_finding_f3…`).
22. `E_LOCK_MISMATCH` `Closure hash differs from lock` — both; `closure_hash` must equal the closure's and `entry` the entry
    module's. `lockfile.py:180-181`, `lock.rs:205-209`. Pinned: `test_22…` (wrong text, a number);
    `test_durable_policy` `other-closure.lock` (code, both engines).

Every refusal above is exit status 1 with one JSON diagnostic on stdout, nothing on stderr, no store and no binary written,
on `run --store`, `check --lock` and `compile --lock` of the reference and `--lock` of the binary (`LockCorpus.assert_refused`
asserts all of it per row). Statements the reference makes about the disk (16–19) have no document that provokes them on a
binary: a binary given the same document and the same package runs, because it reads no module file; `lock` checked the
files when it wrote the lock and `compile --lock` checks them at build time.

**Findings of this round, recorded, not fixed** (`lockfile.py`'s words are pinned by many tests and `lock.rs` belongs to the
arena lane this round; the diffs are in `reports/lock_corpus_r1.md`; each is held by an `expectedFailure` test in
`test_lock_corpus.py` that asserts the rule and flips to a failure when either side changes):

- **F1 (reference defect).** `entry` set to a list or an object, with `lock_hash` recomputed, is `TypeError: unhashable type`
  at `lockfile.py:119` (`document['entry'] not in modules`): a traceback on stderr, exit 1, no JSON diagnostic. The binary
  says check 11. No store or binary is written on either engine.
- **F2 (parser tolerance).** The reference's `json.loads` accepts `NaN`/`Infinity` literals, lone surrogate escapes
  (`"\ud800"`) and nesting to about 985 levels on Python 3.11 (unbounded on 3.15); `serde_json::from_slice` accepts none of
  them and nests to 128 levels including the document's own four. A lock carrying one of these in an unexamined place
  (`imports`) is run by the reference and `E_LOCK_INVALID` `Lockfile is not valid JSON` on the binary; `NaN` as `bytes` is
  check 10 on the reference and check 3 on the binary. On 3.11 there is one depth (985 under `check` in this session) where
  `json.loads` succeeds and the canonical re-encoding in check 8 raises `RecursionError`, uncaught: a traceback. The
  `lock` command never writes any of these; a hand-edited lock can.
- **F3 (spelling), closed 2026-10-31.** Check 21 prints module names with Python `repr`, which switches to double quotes for a
  name containing `'` and no `"`; `lock.rs::python_list` wrote single quotes always. Owner decision (sheet C3): fixed on the next
  native republish (`reports/quiet_bench_r1.md`); the corpus row passes on both engines. Reachable only with a module name no
  source can declare.

Not changed by this round: no engine, no message, no order. The next drift between the two implementations is a failing
row in `test_lock_corpus.py`, `LockEntryParity` or `LockModuleStatements`, each of which names the check number above.
