# Runtime implementation receipt

**Historical self-check receipt:** independent r1 validation subsequently found R1
(child authority replay) and R2 (cross-host budgets). See `runtime_repair_1.md` for
repairs and fresh evidence; this original receipt is not independent acceptance.

## Summary

Implemented the general-language durable host and all seven assigned runtime targets.
These are self-verification results; independent validators still own acceptance.
No live provider invocation, paid API, native parity or OS sandbox claim is made.

## Implemented

| Target | Evidence |
|---|---|
| VAL-E-COMPAT | Legacy semantics fixed at0.1.0 independently of package VERSION; actual5e709ec-produced paused store resumes; general identity pins semantics/module closure/input/entry/adapter; mismatches reject without changing DB bytes. |
| VAL-E-REPLAY | Evaluator-supplied dynamic call addresses, op/input-hash receipt binding, recursive/branched workflows, checkpoints; subprocess death before/after local commit yields exactly one local publication; death after intent/response leaves uncertainty and no retry. |
| VAL-E-PROVIDER | Isolated stdin/stdout CLI adapter with allowlisted subscription environment, no tools/MCP/customizations, bounded IO/deadline, process-group kill/reap. Local fault fixtures cover hang, nonzero, malformed, oversized and truncated output. Claude command configuration inspected but not invoked live. |
| VAL-E-RECONCILE | Immutable original intents, exact identity-bound receipt evidence, explicit authority verdict, append-only reconciliation and duplicate rejection. Operator attestation remains distinct from provider verification; arbitrary `--attest` JSON rejected and `provider_uncertain` retained. |
| VAL-E-SCOPES | Host logical-resource grants, path-root/traversal/symlink checks, descriptor-relative no-follow reads, no delegation widening; revoked grant fails on actual CLI resume. |
| VAL-E-CONCURRENCY | Typed model-derivation child spawn/await/cancel reachable from Primordial; overlapping jobs, consumed handles, shared persistent call/output budgets, parent failure/deadline/cancellation and actual subprocess reaping. Normal return/checkpoint rejects unjoined children. |
| VAL-E-MAILBOX | Host-bounded durable queues, identity/content deduplication, monotonic order, optimistic versions/conflicts, backpressure, source-closure verification, competing processes and restart. Actual CLI child→mailbox flow replays without second model call. |

## Left Undone

No assigned implementation requirement is intentionally deferred. Live subscription
trial is VAL-E-LIVE downstream; native preservation is VAL-C-PARITY downstream.
Children are model-derivation jobs, not arbitrary task closures or distributed agents.
Foreign ABI integration is downstream and must extend the typed/durable boundary.
No exactly-once external guarantee: Claude advertises neither idempotency nor lookup.
Host/store/adapter owners remain trusted. A malicious in-process adapter is not isolated.
Operator attestation authenticates an explicit host decision, not the truth of its claim.
Host SIGKILL can interrupt cleanup; restart keeps external action uncertainty visible.

## Files Changed

- `language/primordial/runtime.py`: fixed v0.1 semantic identity.
- `general_runtime.py`: schema2, identity, event receipts, host callback, reconciliation/inspection.
- `capabilities.py`, `concurrency.py`, `providers.py`, `mailbox.py`, `runtime_cli.py`.
- `language/tests/test_runtime_v1.py` and synthetic baseline SQL/source fixtures.
- `language/design/runtime.md`: research/plan, implementation boundaries and native port details.

Central CLI and general-language files were changed by the core owner, not this worker.

## Verification

- Runtime21 methods passed on Python3.15, including real CLI and subprocess probes.
- Runtime20-method version also passed Python3.11; final21-method suite rerun recorded below.
- Full language85-method suite passed before the final CLI method was added; native checker ran.
- Original bounded research suites:122 passed, with preexisting absence deprecation warnings.
- Legacy microbenchmark10 rounds: parse/check median0.972ms, IRverify0.153ms,
  fresh durable47.784ms, completed replay3.480ms. Startup excluded, local stub only;
  these measurements are not native performance or agent-productivity evidence.
- `git diff --check` passed.

Joint full suite emitted ResourceWarning from existing legacy test database handles;
no failing assertions. Final suite command/count is appended after completion.

## Guidance Suggestions

Read design/runtime.md before a native port. Preserve Python canonical ASCII JSON
escaping, both uncertainty statuses, immutable intents, transaction/event coupling,
module/input identities and original v0.1 journals. Keep subscription-only flags and
environment allowlist. A new provider must declare idempotency/lookup support explicitly;
returning a plausible receipt string cannot establish it. Do not replace actual
process-death evidence with exceptions alone.

Final verification: `python3 -m unittest discover -s language/tests -q` passed86
methods (Python3.15.0); `python3.11 -m unittest discover -s language/tests -p
test_runtime_v1.py -q` passed21 runtime methods. The full86 includes all original37
language tests and current28 core tests, plus runtime21. `git diff --check` passed.
