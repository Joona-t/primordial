# General runtime design — research and implementation plan

## Evidence and choices before implementation

The v0.1 interpreter journals a flat step index and binds runs to the package VERSION.
That model cannot safely identify calls inside recursion/branches. Keep legacy store
schema1 and semantic version0.1.0 stable; new runtime uses schema2 and dynamic addresses
from the typed evaluator. Existing v0.1 code remains the compatibility oracle.

A general run binds module closure hash, semantic version, exact JSON inputs, entry,
and adapter identity. An event binds run, dynamic address, operation and argument hash.
Replay rechecks permissions and evidence before returning recorded values. External
intent is committed before invocation; a missing receipt never permits automatic retry.
Reconciliation is a separate host operation verifying an original-intent-bound receipt,
with an immutable reconciliation record and no erased pending history. Provider support
for lookup/idempotency is explicit; Claude CLI does not claim either.

Host capability maps resolve logical source-visible resource names to paths/mailboxes/
state keys. Paths are canonicalized at admission, traversal and symlink escape reject;
no source value grants authority. Child grants are subsets of parent grants and share
call/output/deadline budgets. A structured group always joins/cancels its children before
return. Initial typed child operations are model derivation jobs (spawn/await/cancel),
not arbitrary dynamically imported host code. This is an intentional concrete primitive
with no claim of general distributed scheduling.

The provider is a subprocess with stdin payload, isolated cwd, tools disabled and normal
permission controls. An allowlisted environment retains subscription authentication but
not API-key/helper variables. A selector loop bounds stdout/stderr and duration; process
group termination and reaping prevent orphan subprocess effects. No OS sandbox against
a malicious host-supplied executable is claimed. Native parity is a downstream gate.

Mailboxes transact send/receive and journal receipt together. Named host configuration
fixes capacity; message id + content/source fingerprint deduplicates, expected versions
reject conflicts, monotonic sequence orders delivery. Artifact provenance is verified at
send, receive and replay. Empty receive is an explicit Outcome, never absent evidence
coerced to text. State get/put similarly uses version checks for real service examples.

## Interface and semantics

`host(op,args,address,declared_effects)` is called only after static checking. Runtime
independently admits effects and scopes. Opaque values carry `$opaque` and host IDs;
Outcome uses `$type`, `tag` Ok/Err and `values`. Input/output validation never treats
an arbitrary JSON string as verified evidence. Evaluator addresses contain callsite and
invocation path; event argument hashes detect mismatched reuse. General execution never
uses a flat statement counter as identity.

## Plan and decisive tests

1. Fixed legacy semantic identity, actual baseline-produced resume fixture.
2. Capability and structured budget/process primitives; adversarial scope/delegation.
3. New store/event journal, callback, local effects and explicit reconciliation.
4. Provider fault fixtures (hang/output/nonzero/JSON/death) keep pending uncertainty.
5. Child and mailbox operations through actual language evaluator and CLI.
6. Crash windows, repeated calls/branches, module/input changes, provenance corruption,
   version conflicts, duplicate messages, backpressure and concurrent consumers.
7. Original37+122 suites, new tests, benchmark and per-assertion receipt.

No live provider claim in this task; later VAL-E-LIVE must observe real authentication
and interruption. No exactly-once guarantee for external services without receipts.

## Implemented host API and native-port obligations

`execute_general(program, inputs, path, run_id, capabilities, entry=..., adapter=...,
budget=..., cancellation=..., fault=..., child_grants=..., fuel=...)` invokes the typed
reference evaluator. `runtime_intrinsics()` supplies the exact signatures; source
cannot construct opaque Artifact/Recovery/Child/Receipt handles. `fuel` bounds pure
evaluation separately from external-call/output/deadline budgets.

GeneralStore uses SQLite user_version2 and a distinct database from legacy schema1.
All local data mutation and event receipt insertion share BEGIN IMMEDIATE/COMMIT.
The source artifact encoding remains canonical JSON (`sort_keys=True`, separators
`,` and `:`, `ensure_ascii=True`), SHA256 of UTF8, with `sha256:` prefix. This means a
native JSON implementation must reproduce Python's ASCII escaping exactly, including
Unicode surrogate-pair escapes, rather than hashing display text.

`g_runs.identity` binds `semantics`, `closure_hash`, `inputs`, `entry`, `adapter`.
`g_events` keys `(run,address)` and stores op, SHA256(canonical(args)), canonical result.
`g_intents` stores original run/program/address/adapter/input hash/source/idempotency key
and `holder` (pid and a per-host token) and never changes. A later run that retries a model call
whose intent has no completed event and whose last holder is gone (retry at restart, 2026-11-04)
journals a marker row `<address>/retry/<n>` holding the attempt number and the new holder, so the
call budget stays a row count; the same marker rows record in-process re-issues (`provider-fault`
for a provider failure before any response, up to 2; `invalid-answer` for a typed call's rejected
answer, up to 2); `holder_alive` checks the pid on this machine, or the live-host
table for this process, and a malformed holder is never retried. Inspection lists markers as
`retries`, apart from `intents`. While the holder is alive a second runner still stops with
`E_EFFECT_UNCERTAIN`. Known limit: a pid taken over by an unrelated long-lived process after a
crash reads as alive until that process exits, so the retry waits that long; no call is ever
duplicated by it. A pid above 2^31−1 in a journal (only by hand-editing) reads as alive on both
engines. A provider fault never consumes an invalid-answer slot: the two bounds are
separate counters on both engines. A budget refusal inside a child (`spawn_derive`) is recorded
by `await_derive` as the child's terminal `Err("E_BUDGET")` and stays so on replay at any later
budget, on both engines; the parent sees it as an `Outcome` error.

Detached calls (`--detached-calls`, both engines, 2026-11-05; `design/detached-calls.md`): each
model call runs in a worker process started in its own session, which claims the call by an
exclusive row in the results database beside the store (`<store>.calls/results.sqlite`) (keyed by the intent's address, or the marker's for a re-issue),
runs the provider and writes the response or fault into that row; the runtime commits the receipt
from the row exactly as it would from an in-process response. A program killed while calls are in
flight loses none of them: the restart finds the row and commits it with no call and no marker; a
pending row whose worker is alive is waited for; a worker that dies without a row is a provider
fault under the existing bound. At restart only an answer row or a live worker's claim settles the call; a fault row or a
dead worker's claim takes the normal retry path, whose marker also fences a second runtime restarting at the same time.
The wait is bounded by the provider timeout plus one second and ends as `E_PROVIDER_TIMEOUT`; since `--timeout` is also the
run's deadline, a run never outlives a timed-out call on either path, and the restart re-issues it. A completed call's worker
is reaped and its config and log removed; the results database stays. The option is refused with the stub provider on both engines; the
compiled engine's worker is its own binary in worker mode (`callworker.rs`); the store's declared
schema is untouched: the rows live beside it.

A foreign intent without a completed event is never retried. A call
with an intent and no completed event is uncertain for the run that made it. The key
identifies intent; it does not imply provider idempotency support. `g_provider_receipts`
records successful observations. Replay rechecks grants, argument artifact lineage,
result type and result artifact lineage before returning recorded values.

`g_reconciliations` is append-only with globally unique receipt ID and unique run/address.
A host verifier must return an explicit ReceiptAuthority. Provider-verified evidence and
operator attestation are distinct. CLI `reconcile --attest` requires an operator-observation
object (authority, statement, exact observed-output SHA256); a flag plus arbitrary JSON
fails. An operator attestation allows execution to use that explicitly attested output
but does not pretend the provider confirmed it. Inspection exposes both execution-level
`uncertain` and `provider_uncertain`; attested external outcomes remain in the latter.
An operator who lies can supply false evidence: this trusted-host boundary is explicit.

`g_children` pins each handle to its run/source and durable cancellation. Spawn replay
reconstructs the structured child and replays its `/child` event without repeating a
completed model call. Await/cancel consumes the handle for that evaluation. Unjoined
children make normal task return/checkpoint fail. Parent exit joins/cancels all children.
Host callbacks must cooperate; bundled subprocesses are forcibly killed/reaped, but an
arbitrary malicious in-process host adapter is not sandboxed. SIGKILL of the host itself
cannot run cleanup; its external effect must remain uncertain on restart.

`g_mailboxes` holds host-fixed capacity, version and monotonic next_sequence.
`g_messages` retains message identity, sequence, artifact, fingerprint and consumption;
consumption never deletes deduplication history. Send/receive increments the mailbox
version, rejected expected versions do not consume messages, and full capacity rejects
without delivery. Artifact closure is verified at send/receive/replay. `g_state` stores
Text and optimistic versions for the service example; host grants name keys explicitly.

CLI hooks: configure_run, register_runtime, dispatch_runtime, capabilities_from_args,
adapter_from_args, budget_from_args in runtime_cli.py. `--allow` is explicit host wildcard
convenience; `--capabilities` reads a host-owned grants/files/root/mailboxes map, never a
source-selected config. Child narrowing is available through host execute_general API.
Foreign integration registration remains downstream work: interop owner must extend the
same typed-signature/admission/event machinery, not bypass the journal with raw callbacks.

## Self-verification record

Twenty-one runtime tests cover actual language callbacks and CLI, real process exits,
process-group cleanup, scoped grants, shared budgets, receipt authority distinctions,
concurrent mailbox consumers and baseline store resumption. A baseline SQL fixture was
produced by executing the unmodified interpreter from git5e709ec, then dumping its paused
SQLite store. It is synthetic evidence and is not a hand-authored approximation.

## Repair1 research and plan — independent findings R1/R2

The r1 validators reproduced two real gaps despite the green original tests. R1:
child re-admission ran asynchronously, while a saved successful await returned before
that check. R2: durable usage was copied into each host's local budget only at startup;
two hosts could each reserve a distinct effect against the same stale count.

Repair plan before code:

1. Associate each reconstructed child with its source and original declared effects.
   Before returning a saved successful await, synchronously re-admit the derivation
   under the current child grants. Recorded failed/cancelled child outcomes must not
   launch an operation again merely because a later host grants more authority.
2. In the same BEGIN IMMEDIATE transaction that inserts an external intent, count
   current run intents and enforce the call limit. Keep the local Budget as an
   additional shared-process guard; it is not the cross-process source of truth.
3. Reproduce the analogous output race before changing output accounting. If confirmed,
   enforce aggregate committed result bytes in the result-commit transaction. Retain
   uncertainty when an already-observed external response cannot be committed within
   budget. No schema or source/run identity change is needed; usage derives from the
   existing immutable intents and typed derive receipts.
4. Deadline remains a host-invocation monotonic lifetime limit inherited by children;
   a restart begins a new host deadline. It is not represented as a persistent total
   wall-time allowance and must not be claimed as one.
5. Add exact revoked-child, pending/failed/cancelled/repeated await regressions and
   synchronized independent-process budget probes. Rerun original r1 reproductions
   read-only, targeted tests, full language suite, and122 bounded legacy tests.

### Repair1 outcome and native-port update

R1 is fixed at the value-use boundary: each child reconstruction retains its source
and the spawn site's declared effects. Returning a saved successful await now requires
synchronous derivation admission under the current delegated grants, followed by source
closure validation. A terminal failed await is replayed as a failure without launching
its child again. Durable cancellation still prevents relaunch; consumed handles remain
single-use in each evaluation. This changes enforcement, not source or journal identities.

R2 is fixed without a schema migration. While holding the same BEGIN IMMEDIATE transaction
that creates the intent, every host counts current `g_intents` for its run and compares
against its configured call limit. Uncertain calls retain their reservations. Thread-local
Budget counters remain an additional guard, never the cross-process oracle.

The analogous output race was reproduced before repair: two hosts each configured for8
bytes committed two8-byte outputs. Result commit now totals the current run's committed
derive receipts and checks the new UTF8 byte count in that same SQLite transaction.
Over-budget external responses retain their original uncertain intents, with no receipt
or automatic retry. This bounds normal execution's retained/committed model output; it
does not bound provider token generation or every byte emitted remotely. Each bundled
subprocess separately enforces its read/output limit. Reconciliation remains an explicit
trusted-host evidence operation, not a fresh provider invocation or a token-budget claim.

No tables, artifact canonicalization, run identity fields, semantic version, or existing
receipt formats changed. Native implementations must implement these checks under the
shared durable lock/transaction, not merely copy counters when opening a run. Deadline
and cancellation are host-invocation lifetime bounds, inherited by children; no durable
wall-clock allowance across restarts is claimed.
