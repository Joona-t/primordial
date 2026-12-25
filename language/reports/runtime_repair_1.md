# Runtime repair1 receipt

## Summary

Repaired independently reproduced R1/R2 and one evidenced analogous output race.
This is a targetless repair under the original runtime contract ownership; acceptance
requirements are unchanged and independent revalidation remains required.

## Implemented

- **R1:** a saved successful await synchronously rechecks the derivation's current
  delegated grants and source closure before exposing its artifact. A background
  future's eventual permission failure cannot be bypassed by a cached success.
- Recorded failed awaits are terminal: replay cannot launch a formerly denied child
  merely because a later host grants it more authority. Pending provider outcomes and
  durable cancellation retain their prior uncertainty/cancellation; repeated consumption
  still fails. Fresh narrowed child execution keeps its explicit `Err(E_PERMISSION)`.
- **R2:** every intent reservation counts the run's existing durable intents inside
  the same `BEGIN IMMEDIATE` transaction as insertion. Independent hosts/processes
  cannot each use a stale local snapshot to exceed the shared run's configured call cap.
- An additional output race was demonstrated before changes: two8-byte results were
  committed under an8-byte cap. Aggregate committed model output is now checked in
  the result-commit transaction. An over-budget observed response stays uncertain;
  its intent is preserved and it cannot retry automatically.

## Left Undone

No requested repair is deferred. No new durable wall-time accounting was invented:
monotonic deadlines remain invocation-local and child-inherited. Output accounting
bounds retained/committed model results, not remote token generation or all remotely
emitted bytes; subprocess reads have their separate bound. Explicit host reconciliation
is an evidence-adjudication operation, not an additional provider invocation.
No schema/version/identity/receipt-format changes or database replacement workaround.
The original failed validator evidence remains untouched.

## Files Changed

- `language/primordial/general_runtime.py`: synchronous child re-admission, terminal
  child reconstruction, transactional call reservation/output admission.
- `language/tests/test_runtime_v1.py`: three regression methods covering revoked,
  pending, failed, cancelled and repeated child paths plus synchronized independent
  processes for both call and output budgets.
- `language/design/runtime.md`, historical runtime receipt notice, this receipt and
  task-local evidence under `language/reports/runtime-repair-1/`.

## Verification

- Original r1 `scope_probe.py` rerun without edits: fresh full returnsOk, fresh narrow
  returnsErr(E_PERMISSION), completed replay with revoked child grants rejectsE_PERMISSION.
- Original r1 `budget_race_probe.py` rerun without edits: exactly1 provider launch and
  1 durable intent under calls1, across two synchronized independent host/store instances.
- Output race: before16 committed bytes under limit8; after8. The new actual
  independent-process regression also asserts one excess intent remains provider-uncertain
  and a fresh replay makes zero further provider calls.
- Runtime24-method suite passed on Python3.15, including existing actual process death,
  CLI replay, legacy fixture and process cleanup cases. Final full/legacy/Python3.11
  command results appended after completion below.
- `git diff --check` passed before report completion.

Evidence files retain raw before/after outputs and command logs. They are self-check
artifacts and do not replace the independent validator's verdicts.

## Guidance Suggestions

Native port must reserve budgets against current durable state under the same transaction
as intent/result writes. Startup copies are not atomic admission. Revalidate current
child authority synchronously where a cached value is exposed. A terminal error receipt
must not become a new attempt on replay. See design/runtime.md for unchanged schema,
canonical encoding and explicit host trust/lifetime limits.

Final required checks: full language92 methods passed (Python3.15,7.049s), bounded
legacy122 passed (0.115s), runtime24 methods passed on Python3.11 (1.649s).
Native checker tests ran. Existing legacy ResourceWarning/deprecation output is
preserved in the logs. `git diff --check` passed. The new budget regression launches
two actual independent Python processes, each with its own SQLite connection/host,
and checks committed bytes, intent counts, provider uncertainty and zero-call replay.
