# Read-only run tracing — research and plan (VAL-F-TRACE)

Recorded 2026-10-27 by Claude on `claude/primordial-language-continue`. Contract
(`ops/contracts/VAL-F-TRACE.md`): users inspect calls, source locations,
artifacts/effects and paused/uncertain state without replaying effects or exposing
unrelated secrets. Evidence: trace commands over success, error, paused and uncertain
runs; a read-only DB check; source mapping.

## Research (verified against the current source)

- **General journal (schema 2, `general_runtime.py`, mirrored by `native_src/src/durable.rs`).**
  `g_runs(id, identity, result)`: `identity` is canonical JSON with `semantics`,
  `closure_hash`, `inputs`, `entry`, `adapter` and optionally `foreign_registry`;
  `result` is `NULL` until `DurableHost.finish` writes the canonical result.
  `g_events(run, address, op, input_hash, result)` is inserted once per completed call
  and never rewritten, so SQLite `rowid` order is first-execution order; replays
  read rows and add none. `g_intents(run, address, identity)` is inserted before a
  model/foreign invocation; an intent whose `(run, address)` has no `g_events` row is
  exactly the state `E_EFFECT_UNCERTAIN` protects (`_derive`, `_foreign`,
  `inspect_general` all use this test). `g_provider_receipts(run, address, body)`
  holds adapter receipts (`LocalCLIProvider` keeps `session_id`, `usage`,
  `modelUsage`, `subtype`; foreign observations hold `kind`, `operation`,
  `registry`, `value_hash`, flags). `g_reconciliations(receipt_id, run, address,
  evidence)` embeds the full reconciliation receipt including its `text`.
  `g_outbox(run, address, artifact, text)` copies the published text.
  `g_children(run, id, source, state)`. `g_state`, `g_mailboxes`, `g_messages` are
  **not** keyed by run: they are shared application state and must not be listed by
  a run-scoped trace. `artifacts(id, body)` bodies are `{"text", "sources"}`
  envelopes whose id is `sha256:` + SHA-256 of the canonical body; `text` may hold
  user data (file contents, model output, mailbox payloads).
- **Addresses.** `Evaluator.address` builds `f'{path}/{module}:{offset}:{n}'` where
  `path` starts as `entry:<module>::<fn>` and becomes the call's own address for a
  nested user-function call; `offset` is the call token's character index into that
  module's source (`parser.lex` passes `i`), `n` is the per-(path, site) occurrence
  counter. Child derives append `/child` (`_spawn`). So an address is a call stack of
  source positions and can be mapped to `line:column` with
  `diagnostics.scalar_position` whenever the exact module sources are available.
  `Program.closure_hash` commits to those sources and is in the run identity.
- **How failures are persisted.** `execute_general` inserts the `g_runs` row when the
  host is constructed, returns `paused` on `Pause` (raised after a `checkpoint`
  event commits) and sets `result` only on normal completion. Any `Diagnostic`
  (type error on inputs, `E_BUDGET`, `E_VERSION_CONFLICT`, `E_EFFECT_UNCERTAIN`, host
  I/O…) propagates; **nothing about it is written to the store**. `__main__` prints
  the diagnostic to stdout (`--json`) or stderr and exits 1. A program-level error
  that the program returns as an `Outcome` `Err` value is a normal completion and is
  persisted in `g_runs.result`. Therefore, from the journal alone: result present →
  complete (with an Ok/Err outcome if the type is `Outcome`); result `NULL` and an
  intent without receipt → uncertain; result `NULL` and the last journaled call is
  `checkpoint` → paused; result `NULL` otherwise → the run stopped by a diagnostic
  or by process death after its last committed call. The diagnostic code, message
  and position, the failing expression, fuel spent and anything evaluated after the
  last committed call are **not recoverable** from the journal. A resumed run that
  fails before its next call looks exactly like a paused run.
- **Legacy journal (schema 1, `runtime.py`).** `runs(id, source_hash, version,
  adapter)`, `steps(run, step, result)` with `{"type","data"}` receipts,
  `effects(run, step, state)` where `pending` without a `steps` row is the uncertain
  state, `outbox(run, step, artifact, text)`. Steps carry no op; `frontend.check`
  gives `Step.op` and `Step.token.line/column` from the source whose `source_hash`
  must equal `runs.source_hash`. Only `checkpoint` yields a `Unit` receipt, so a
  trailing `Unit` step means paused even without source; complete versus interrupted
  needs the source (`return` is the last step of a complete run).
- **Existing readers.** `inspect_general` and `inspect_store` open
  `file:...?mode=ro` and dump all rows for a run including bodies and intents;
  `migration.store_info` detects format read-only. None maps addresses to source,
  summarizes status, hides bodies or redacts receipts.

## Decisions

1. **One command, `primordial trace --store S --run-id R`**, in `primordial/trace.py`
   with a small `trace_cli.py` (register + dispatch) hooked into `__main__` by three
   lines. No new syntax, no new store writes, no new ambient authority: the trace
   reads the files the host names on the command line and nothing else.
2. **Read-only by construction.** The store is opened through the `file:` URI with
   `mode=ro`, `PRAGMA query_only=1` is set, and one deferred `BEGIN` gives a
   consistent snapshot. (Amended by the repair note below: a WAL-mode store that has
   no live WAL index is opened `immutable=1` so that no `-wal`/`-shm` side file is
   created, and the output reports `mode` and any side file SQLite had to create.) A missing store is `E_HOST_IO` (the same code
   `store-info`/`migrate` use) and is never created; the test hashes the file before
   and after every trace. `g_intents` is read to detect uncertainty and never written.
   The program is loaded and type-checked for source mapping but never evaluated and
   no host is constructed.
3. **Scoped to one run.** Only rows whose `run` column equals the run id are read;
   artifacts are looked up by id only for ids this run's rows reference (event
   results, run result, outbox, children, intents' `source`, reconciliation intents).
   Shared `g_state`, `g_mailboxes` and `g_messages` are not listed; state and
   mailbox operations appear as calls with their input hashes.
4. **Status from rows** (schema 2): `complete` (result present; `outcome` is `ok`,
   `error` or `value` by the result's `Outcome` tag), `uncertain` (intent without
   receipt and no result), `paused` (no result, last call is `checkpoint`),
   `error` (no result, no pending intent, last call not a checkpoint or no calls:
   "stopped by a diagnostic or interruption; the journal records no diagnostic").
   A complete run that still has an unreceipted intent (a child whose failure the
   program caught) is `complete` with the intent listed as UNCERTAIN. Schema 1:
   `uncertain`, else `paused` on a trailing `Unit`, else `complete`/`error` when
   `--source` identifies the step list, else `undetermined`.
5. **Calls in journal order** with index, op, address, input hash, a result summary
   and `state: complete`; unreceipted intents are inserted at the end with
   `state: UNCERTAIN`, the intent's operation, input hash, adapter or endpoint, and
   the note "no automatic retry; reconcile explicitly". Summaries never print text:
   `Text` becomes `{chars, sha256}`, lists their length, records their type and
   field summaries, variants their tag. The one exception is an `Err` payload that is
   a string (program-chosen reason or `E_` code), which is shown because it is the
   diagnostic the program itself emitted.
6. **Bodies hidden by default.** Artifacts list id, byte size, source count and a
   recomputed integrity verdict; outbox and reconciliation entries list sizes and
   hashes. `--show-bodies` adds artifact text, outbox text, reconciliation text and
   the run's `inputs`; the help text and the receipt say bodies may hold user data.
7. **Receipts and unreceipted intents redacted by default.** Provider receipts and
   the `intent` of an unreceipted call are shown with environment/argv-like,
   host-path and credential-like fields replaced by `{"$redacted": key}` and the
   removed keys listed, plus (for receipts) a SHA-256 of the full canonical body so
   the redacted view is still checkable. A key is matched after normalization
   (camelCase split, lower case, `-` and `.` to `_`): the whole key against
   `REDACTED_KEYS` (`env`, `argv`, `cwd`, `path`, `home`, `files`, `path_bindings`,
   `token`, `secret`, `api_key`/`apikey`/`x_api_key`, `authorization`,
   `proxy_authorization`, `password`/`passwd`/`pwd`, `credentials`, `session_id`,
   `cookie`/`cookies`/`set_cookie`, `bearer`, `auth`/`oauth`, `access_token`,
   `refresh_token`, `client_secret`, `private_key`, …) and each `_`-separated part
   against `REDACTED_PARTS` (`token`, `secret`, `password`, `credential`, `cookie`,
   `auth`, `bearer`, `env`, `argv`, `path`, …), so `SECRET_TOKEN`, `api-key`,
   `headers.Cookie` and `accessToken` are all hidden while `usage.tokens` and
   `idempotency_key` stay visible. URL-shaped string values lose userinfo, query and
   fragment (`https://h/p?$redacted`, listed as `key:query`). Redaction is by key
   name and value shape, not content: a secret under an innocent key in free text is
   not detected, and the design says so. `--show-receipts` prints the stored bodies
   and intents unchanged.
8. **Source mapping only on proof of identity.** `--source FILE [--root R]` loads the
   program the same way `run` does (lockfile and foreign registries excluded; the
   default intrinsics are used). If `closure_hash` differs from the run identity, the
   output says `source does not match this run` and no call carries a location. On
   a match each call gets `module`, `line`, `column`, the trimmed source line and the
   outer frames of its address as a call stack. Schema 1 maps step `i` to
   `program.steps[i].token` when `frontend.check(source).source_hash` equals
   `runs.source_hash`.
9. **Two renderings.** `--json` prints one object; otherwise a text form is printed
   (header, status with its reason, identity, calls with locations, artifacts,
   outbox, children, receipts, source status, notes). Both come from the same dict.

## Plan and tests (`tests/test_trace.py`, real CLI through `python -m primordial`)

Stores built from the shipped apps and fixtures in a temporary directory:
inventory `add-1` run once (paused) then again (complete); `reserve-1` complete;
`bad-1` with a `Text` where `I64` is expected (CLI exits 1 with `E_INPUT_TYPE`, run
row exists, zero calls); `err-1` reserving more than the stock (complete, `Outcome`
`Err "insufficient stock"`); worker `enqueue-1` complete and `worker-1` across its
three invocations (paused with a received artifact, paused with an outbox row,
complete). An uncertain run is produced the way `test_runtime_v1` does it: a
`derive` program run through `execute_general` with a fault after the provider
response; a sibling run in that store completes with an adapter receipt carrying
`argv`/`env` fields. The legacy fixture
`tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite` is copied and traced.

Assertions: file SHA-256 identical before and after every trace; a missing store
fails with `E_HOST_IO` and still does not exist; an unknown run is `E_RUN_MISSING`;
every address in a trace belongs to the traced run and the artifact set equals the
ids that run's rows reference, with another run's artifacts and outbox absent;
status/outcome per run as listed above; the uncertain run shows exactly one
`UNCERTAIN` call and a second `run` still refuses with `E_EFFECT_UNCERTAIN`;
artifact/outbox text and inputs absent without `--show-bodies` and present with it;
`argv`/`env` receipt values absent by default and present with `--show-receipts`;
`--source apps/worker.prm` maps `mailbox_receive`, `checkpoint`, `remember` and
`publish` calls to their lines (the nested `emit` calls carry `main`'s call site as
the outer frame); `--source apps/inventory.prm` and an edited copy of `worker.prm`
yield `source does not match this run` with no locations; the legacy fixture traces
as paused with its effect complete and maps steps to `examples/remembrance.prm`
lines, refusing `tests/fixtures/legacy-5e709ec.prm`.

Limits recorded up front: diagnostics are not in the journal, so an error run's code
and position come only from the original CLI output; programs that need a foreign
registry cannot be loaded for mapping by this command; `error` versus a resumed run
that failed before its next call after a checkpoint are indistinguishable (the trace
says so); native-written stores share the schema but were not traced in this slice.

## Resume note (2026-10-27, same day)

The first session died after the code and tests were written. On resume the tests were
re-run unchanged and the design above was checked line by line against `trace.py`; no
product change was needed. One correction the first run had already made is worth
recording: tracing with `--source` naming a file that does not exist reports the
loader's own `E_IMPORT`, not `E_HOST_IO`, because the program is loaded exactly as `run`
loads it; the first test run expected `E_HOST_IO` and failed (retained in
`reports/trace_r1/test_trace-run1.log`). A cached native binary of unknown provenance
was present in the shared Cargo target directory while another lane was building; it
was not run, so native-written stores remain untraced here.

## Repair note (2026-10-27, after independent validation `validation/trace_scrutiny_r1`)

The validator found three defects; all three reproduced here and are fixed in
`trace.py` with tests in `tests/test_trace.py` (receipt: `reports/trace_repair_1.md`).

1. **Unreceipted intents leaked the endpoint descriptor.** The `intent` of an
   `UNCERTAIN` foreign call copied `endpoint` verbatim: host `argv` (interpreter
   path, script path, any `--token=` argument) and the `files` map keyed by absolute
   paths, while the same document claimed argv-like fields were redacted. The intent
   now goes through the same `redact` as receipts (`argv`, `files`, `path_bindings`
   hidden; `name`, `transport`, `revision`, `params`, `result`, `scopes`, `timeout`,
   `max_output`, `abi` kept) with `intent_redacted_fields` listed; `--show-receipts`
   shows it whole. The text view names `endpoint=<name>/<transport>` or
   `adapter=<id>` on the UNCERTAIN line.
2. **The redaction key list missed common credential carriers.** Replaced the exact
   lower-case key set by normalized whole-key and key-part matching plus URL
   query/userinfo stripping (decision 7 above). Depth-limited nesting now redacts
   instead of passing the remainder through.
3. **WAL-mode stores.** `mode=ro` on a WAL database makes SQLite create `-shm` and
   `-wal` next to the store and fails with "attempt to write a readonly database" in
   a directory it cannot write, so "wrote nothing"/"never creates a file" held only
   for rollback-journal stores (what every engine writes today). The header bytes
   18/19 now identify WAL files before SQLite opens them. With no `-shm` and no or an
   empty `-wal` there is no live connection, and the store is opened `immutable=1`:
   no side file, no lock, `store.mode` is `ro-immutable` and a note says a writer that
   appeared during the read would not have been noticed. With a live index (`-shm`
   present) `mode=ro` is kept, which honours locks and reads committed WAL frames. A
   `-wal` with frames but no `-shm` cannot be read consistently without an index:
   in a writable directory SQLite creates one and the output lists it under
   `store.side_files_created` with a note; in a read-only directory the command
   refuses with an `E_HOST_IO` that says why and what to do. The note that used to
   say "wrote nothing" now says "wrote no row", which is what the connection
   guarantees. Rollback-journal stores are unaffected: `mode` stays `ro`, nothing is
   created, and the existing byte-identity tests still hold.

Limits added: immutable reads take no lock, so they are used only when the side
files prove no connection is open at that instant; the redaction is heuristic by key
name and URL shape and `--show-receipts` remains the only complete view.
