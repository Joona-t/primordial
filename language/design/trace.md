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
  exactly the state `E_EFFECT_UNCERTAIN` reports (`_derive`, `_foreign`,
  `inspect_general` all use this test); the next run retries a model call in that state
  and bumps the intent's `attempts`, and never retries a foreign one. `g_provider_receipts(run, address, body)`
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
`UNCERTAIN` call and a second `run` retries it once (the intent row keeps its address
and counts attempt 2, a receipt appears), while an uncertain foreign run still refuses;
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

## Hardening note (2026-10-27, after `validation/trace_revalidation_r1`, lane `tooling_hardening_r1`)

The revalidation passed and left three low findings; each reproduced here through the real
CLI before any change (`reports/tooling_hardening_r1/repro-before-py311.log`, section
`trace`) and is closed in `trace.py` with tests in `tests/test_trace.py`.

1. **Wrong-type JSON in `g_runs.identity` or `g_intents.identity`.** `load_json` accepted any
   JSON value and the callers assumed an object, so `"s"`, `[]` or `7` in a tampered row
   raised `AttributeError` (traceback, exit 1, no diagnostic). `load_json` now takes the
   expected type and reports `E_JOURNAL "Malformed <what>: expected a JSON object"`, the same
   code malformed JSON gets. Receipt bodies, reconciliation evidence and results were already
   handled shape-agnostically and are unchanged.
2. **Status `reconciled`.** `reconcile()` inserts a `g_reconciliations` row and a `derive`
   event at the intent's address, so the intent is no longer uncertain, the result is still
   `NULL` and the last journaled call is not a checkpoint: the old rule printed `error`
   although the run resumes normally. The status rule now has one more case, tested after
   `uncertain` and before `paused`: no result, no pending intent and the **last journaled
   call's address has a `g_reconciliations` row** → `reconciled`, with the reason naming the
   authority kind and whether a provider verified it ("awaiting resume"). Every call whose
   address was reconciled carries `reconciliation: {receipt_id, authority_kind,
   provider_verified}` (also on the text line as `reconciled=<receipt_id>`), so a completed
   run still shows which call was adjudicated rather than observed. Limit, stated in the
   reason: a resumed run that failed before its next call leaves the same journal, exactly
   as for `paused`.
3. **Redaction heuristic.** The vendor API-key header spellings `x-goog-api-key`,
   `Ocp-Apim-Subscription-Key`, `anthropic-api-key`, `openai-api-key` and keys with embedded
   or trailing spaces (`api key`, `token `) passed the heuristic because `key` was not a
   redacted part and whitespace was not normalized. Decision 7 is amended as follows.
   Normalization also folds whitespace into `_` and strips edge `_`. A key is hidden when
   (a) the normalized key is in the documented `REDACTED_KEYS` list, which now names the
   vendor spellings, `subscription_key`, `signature` and `pin`; or (b) any `_`-separated
   part is in `REDACTED_PARTS`, which now includes `key`, `keys` and `signature` beside
   `token`, `secret`, `authorization`, `cookie`, `password`, `bearer`, `auth`, …; or (c) the
   key with separators removed contains one of the compound words in `COMPOUND_WORDS`
   (`apikey`, `accesstoken`, `subscriptionkey`, `securitytoken`, `setcookie`, …), so
   unseparated spellings are caught case-insensitively. One explicit exception keeps the
   documented behaviour: `idempotency_key` (the runtime's own digest of run, address and
   identity, needed to match provider logs) stays visible; `VISIBLE_KEYS` lists it. URL
   query strings and fragments are redacted entirely wherever a URL appears in a string
   value, including inside free text (`note: see https://h/p?token=… later` →
   `…https://h/p?$redacted later`), listed as `key:query`. Counts such as `usage.tokens`
   stay visible (`tokens` is not `token`). The limit stands: a secret under an innocent key
   that is not URL-shaped is not detected; `--show-receipts` is the full view.

## Repair note (2026-10-27, after `validation/tooling_hardening_scrutiny_r1`, repair round 1)

The independent validation passed VAL-F-TRACE and left two low trace findings and one loop
finding outside the lane's files; each reproduced through the real CLI on Python 3.11 and 3.15
before the change (`reports/tooling_hardening_r1_repair_1/repro-before-py3{11,15}.log`).

1. **SQL `NULL` in a nullable journal column (T1).** `g_events.address`, `g_intents.address`,
   `g_provider_receipts.address`, `g_reconciliations.receipt_id`/`address` and
   `g_outbox.address`/`artifact` sit in composite keys and the schema leaves them nullable, so a
   tampered `NULL` reached the `E_JOURNAL` message concatenation (or `sorted(refs)`) and raised
   `TypeError`. `trace_general` now checks those columns are text right after reading the rows and
   reports `E_JOURNAL "Malformed <general receipt|intent|provider receipt|reconciliation|outbox
   entry>: <column> is not text"` in both views. `NOT NULL` columns (`op`, `input_hash`, `result`,
   `identity`, `body`, `evidence`, `text`, `source`) are refused by SQLite itself and need no check.
2. **Redaction heuristic, amended again (T2).** Credential names that hold none of the generic
   words are listed outright: `passphrase`, `jwt`, `assertion` (OAuth client assertion) and `otp`
   join `REDACTED_KEYS` and `REDACTED_PARTS`. A dict **key** that is itself URL-shaped
   (`"https://k.invalid/?token=…": value`) is stripped exactly like a URL value before it is
   printed anywhere: the output key, the `$redacted` marker and the `redacted_fields` entry
   (`<stripped key>:key`) all carry the stripped form; two keys that collapse to the same stripped
   form stay two keys (`…?$redacted`, `…?$redacted#`). The stated limit is unchanged: a secret in
   free text under an innocent key, or under a key that merely looks innocent (`nonce`, `cert`,
   `dsn`, `connection_string`, `WWW-Authenticate`), is not detected; `--show-receipts` is the full
   view.
3. **Loop sites outside the lane (L1).** `general_runtime.inspect_general` (`runtime-inspect
   --store`), `runtime.inspect_store` (`inspect --store`) and `Capabilities.__post_init__` (the
   capabilities file's `root`) resolved through a bare `Path.resolve()`, a `RuntimeError`
   traceback on Python 3.11/3.12. The two store sites use `general.checker.resolve_path`, so the
   CLI reports `E_HOST_IO` as 3.13+ already did. The root site keeps the native engine's rule
   (`canonicalize().unwrap_or(absolute)`): a root that cannot be resolved, absent or a loop, is
   kept as an absolute path on every interpreter and every file read under it fails closed with
   `E_FILE_READ` through `file_path`/`read_file`; a run that reads no file is unaffected, exactly
   as with an absent root. No accepted behaviour changed on 3.13+ or in the native engine.

## Repair note (2026-10-27, after `validation/tooling_hardening_revalidation_r1`, repair round 2)

The revalidation passed VAL-F-TRACE and left one low finding, B1, reproduced through the real CLI on
Python 3.11 and 3.15 before the change (`reports/tooling_hardening_r1_repair_2/repro-before-py3{11,15}.log`).

1. **BLOB in a text column (B1).** Repair round 1 stated that `NOT NULL` columns "are refused by SQLite
   itself and need no check". That is true of `NULL` and false of a BLOB: SQLite's TEXT affinity coerces
   numbers to text but stores a BLOB in any column, so a tampered `X'..'` in `g_events.op`/`input_hash`,
   `g_outbox.text` or `g_children.id`/`source`/`state` reached a format string, `digest()`, `sorted(refs)`
   or JSON serialization as `bytes` and raised. The rule is now one and total: **every column the trace
   reads is checked to be text before anything is parsed, printed, hashed or sorted** (`require_text`),
   in both schemas: general `g_runs.identity`/`result` (`result` may be `NULL`, the runtime leaves it so
   until `finish`), `g_events.address`/`op`/`input_hash`/`result`, `g_intents.address`/`identity`,
   `g_provider_receipts.address`/`body`, `g_reconciliations.receipt_id`/`address`/`evidence`,
   `g_outbox.address`/`artifact`/`text`, `g_children.id`/`source`/`state`; legacy `runs.source_hash`/
   `version`/`adapter`, `steps.result`, `outbox.artifact`/`text` (`effects.state` is bounded by its CHECK
   constraint, which refuses a BLOB; recorded in the repro — qualified by repair round 3 below: the
   constraint holds only against an ordinary write, not against `PRAGMA ignore_check_constraints=ON`, so
   the column is now checked like the others). The diagnostic is the one already in use,
   `E_JOURNAL "Malformed <run|general receipt|intent|provider receipt|reconciliation|outbox entry|child|
   step receipt>: <column> is not text"`, in both views. Two consequences are deliberate: a `NULL`
   `g_children.id` (nullable inside the composite key, previously traced as `null`) is now `E_JOURNAL`
   like the other key columns, and a BLOB that happens to hold valid JSON in `identity`/`result`/`body`/
   `evidence` is `… is not text` instead of being parsed as if it were text (the earlier `Malformed …`
   message for an invalid-UTF-8 BLOB in those columns is therefore replaced by the column-naming one).
2. **Artifact body that is not text.** `artifacts.body` is not a row of the run, so `describe_artifact`
   keeps reporting a verdict instead of failing the trace: a BLOB body is `integrity: "not-text"` with
   `bytes` = its length, beside `missing`, `invalid-json`, `invalid-envelope`, `hash-mismatch` and `ok`.
   Previously `invalid-json` handling called `.encode()` on the bytes and raised.

## Repair note (2026-10-27, after `validation/tooling_hardening_revalidation_r2`, repair round 3)

The second revalidation passed VAL-F-TRACE and VAL-D-CONTRACTS and left one low finding, B2, reproduced
through the real CLI on Python 3.11 and 3.15 before the change
(`reports/tooling_hardening_r1_repair_3/repro-before-py3{11,15}.log`).

1. **Legacy INTEGER step columns (B2).** Round 2's rule reached every TEXT column but said nothing about
   the three INTEGER ones, `steps.step`, `effects.step`, `outbox.step`. SQLite's INTEGER affinity keeps
   non-numeric text, a REAL and any BLOB, and nothing bounds the sign. The value orders the calls
   (`calls.sort`), keys the effect map and indexes `program.steps` with `--source`, so `'a'` or `X'00'`
   raised in the sort in every view, `1.5` raised at `program.steps[1.5]` with `--source` (and traced
   without it), a BLOB `outbox.step` raised in JSON serialization, and `-1` raised nothing at all: it
   mapped to `program.steps[-1]`, the declared `return`, and the run reported `paused` with a source site
   that belongs to another step. The rule is now **a legacy step column is a non-negative `int` or the row
   is malformed** (`require_step`, beside `require_text`): `E_JOURNAL "Malformed <step receipt|effect|
   outbox entry>: step is not a non-negative integer"`, before anything is built, in the JSON, text and
   `--source` views. The runtime writes `enumerate` indices, so no store it wrote is affected.
2. **`effects.state` past its CHECK.** Round 2 wrote that the CHECK constraint "refuses a BLOB" and left the
   column unchecked. The constraint refuses an ordinary `UPDATE` (the repro records
   `CHECK constraint failed`), but `PRAGMA ignore_check_constraints=ON` writes past it, after which a BLOB
   state raised in JSON serialization and printed as `effect=b'\x00'` in the text view, and a text state
   outside the two the runtime writes (`'done'`) was traced as if it were one. The column is now checked
   like every other: text (`… state is not text`) and one of `pending`/`complete`
   (`E_JOURNAL "Malformed effect: state is not pending or complete"`). The sentence in round 2's note is
   qualified in place. A constraint in the schema is a promise about ordinary writes, not about the bytes
   on disk; the trace reads the bytes.

No new diagnostic code; `E_JOURNAL` is reused. No change to any untampered store's trace: the seed fixture
still traces `paused` in every view (with `--source`: the last receipted step is a checkpoint; without: it
returned `Unit`), and every earlier trace test passes unchanged. Test: `test_legacy_step_columns_and_effect_state_are_e_journal_not_tracebacks` (10 tampers ×
3 views, plus the recorded `IntegrityError` for the un-bypassed CHECK).
