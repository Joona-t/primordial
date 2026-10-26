# Native durable helper A — research and plan

Read reference general_runtime.py, runtime.Store, capabilities.py, mailbox.py,
concurrency.py and native shared ABI before implementation. This ports accepted
semantics rather than defining a new store or weakening replay. The schema and exact
canonical serialized identities are compatibility boundaries.

Plan: implement (1) resource capabilities and nofollow descriptor file reads,
(2) iterative full artifact DAG integrity plus exact hashes, (3) transactional
mailbox history/version/capacity, (4) schema2 shared journal and local operations,
(5) integrate helperB Provider/Budget/TaskGroup/Registry with reserve→unlock call→
complete transaction, including current terminal/cached-child rules. Native owner
owns generated execution/CLI and adds module exports. Shared DB is Arc<Mutex<Connection>>;
BEGIN IMMEDIATE serializes reservations/output admission across independent processes.
No connection lock spans a provider/foreign call or join.

DurableHost::open receives exact identity and host options from native.md. It
reconstructs provider/registry identities and refuses mismatch/version before store
open. Source grants stay separate from declarations; every operation and replay
rechecks scope. Child closures capture an immutable shared runtime, provider,
budget/cancellation and narrowed caps; only TaskGroup manages their lifetimes.

Validation: actual Rust process harness exercises local effects and external
reservation accounting; cross-engine existing paused journals in both directions;
forced process death before/after commits and after intent; corrupt sources,
revoked grants, identity mismatch, CAS races, mailbox dedup/backpressure and budgets.
Test-only fault callbacks may terminate the test process at precise transaction
windows; production defaults have no injection. Retain all failed tests and clear
which evidence is harness-level versus whole generated-program integration.

Known trust boundary: SQLite/OS, canonical codec, trusted host registry/executables
and source compiler remain trusted. No cross-service exactly-once or authenticated
truth claim is introduced. Source cannot choose DB paths or forge grants.

## Implemented boundary and validation

All four owned Rust modules now implement the plan. `DurableHost` implements the
native `Host` interface; `open`, `finish`, `paused`, `close`, `inspect_general`, and
`reconcile_operator` are integrated by the native CLI owner. Reconciliation also
exposes a trusted-host callback returning an explicit `ReceiptAuthority` with
`provider-receipt` or `operator-attestation`. No callback fails closed. The builtin
Claude adapter still provides no authoritative provider receipt lookup. Synthetic
verifier fixtures establish the extension boundary, not external truth.

Journal JSON uses the shared codec input decoder: duplicate keys retain the last
value, finite floats use the shared exact round-trip parsing feature, and deeply
nested valid source values do not hit serde_json's default 128-container limit.
The decoder's explicit 2048-container bound still applies. Budget counters accept
the full unsigned 64-bit domain. CLI admission of larger nonnegative decimal
budgets is owned by the CLI and saturates at u64::MAX, above feasible event counts;
negative counters and invalid seconds reject before opening the store.

The final focused suite contains sixteen discoverable methods, builds five actual
source fixtures through the production compiler, and uses a separate test-only
Rust host driver for direct corruption, trusted verifier, and independent process
race cases. Actual compiled fixtures cover both engine replay directions, intent
and local transaction crash windows, persisted child semantics, and deeply nested
identity reconciliation. The driver is not a source language backend.

Evidence and precise limits are recorded in
`language/reports/native_r1/durable-helper-a.md`. The native owner performs the
complete language/legacy/application/performance validation and actual native task
handoff after integration; this helper record alone does not close that milestone.
