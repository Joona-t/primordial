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
