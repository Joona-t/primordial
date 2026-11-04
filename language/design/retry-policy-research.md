# Retry as a declared effect property — research and plan (B2, 2026-11-04)

Research and plan for B2 of `design/rsi-2026-11-04.md`. Not implementing yet; awaiting the owner's
annotations. Sources: the runtime, the fault-window matrix, the comparison report.

## 1. What the measurements say

- A provider fault ends a Primordial process (`E_EFFECT_UNCERTAIN`, intent retained); the next run
  retries. In the comparison this cost two restarts per run against one for the Python arms
  (`reports/eval_r1.md` §4.3); with a restart budget of one, Primordial would have failed every cell.
- A child model call's receipt loss or provider fault is recorded by `await_derive` as a terminal
  `Err` and never retried, while its intent stays listed as uncertain forever
  (`design/fault-windows.md`, rows `spawn_derive × after_response`, `× provider_fault`). A transient
  fault in a fan-out is therefore permanent for that child, which contradicts the rule the owner
  chose for top-level calls on 2026-11-04.
- Foreign calls are at-most-once by design and must stay so: their side effects are real.

## 2. What exists

`_derive` retries at restart when the intent's holder is gone (`general_runtime.py`); the budget
counts attempts (`_calls_reserved`); the policy is a runtime constant, invisible in the program and
absent from the run identity. `_foreign` refuses on restart. `await_derive` records whatever the
child operation raised as a terminal result (`_spawn`, "a recorded failed await is terminal"), so a
child's `E_EFFECT_UNCERTAIN` is frozen into the journal.

## 3. Design

1. **Policy on the effect, in the program.** `model.call` carries a bound: `effects [model.call(retry: 2)]`
   means up to two re-issues of a receipt-less or failed call. Default `retry: 1` is today's
   behaviour. `foreign.call` has `retry: 0` and the checker refuses any other value unless the host
   grants `foreign.retry` for that endpoint explicitly (an endpoint the host declares idempotent).
2. **In-process first, restart second.** A provider failure inside a run is re-issued in the same
   process up to the bound, with the intent's `attempts` updated each time, before the process ends;
   a kill is handled at restart as today. The two paths share one counter, so a run never exceeds
   its bound across restarts.
3. **Children follow the same rule.** A child's derive that fails with attempts left is retried by
   the child; `await_derive` records a terminal `Err` only when the bound is exhausted. A kill during
   a child's call is retried at restart as today.
4. **Identity.** The policy is part of the run identity hash, so resuming a run with a different
   bound is `E_RUN_MISMATCH`, never a silent change of guarantee; the lockfile records the policy
   with the module closure.
5. **Budget.** `--max-calls` stays the hard ceiling over all attempts; the bound is per call site.

What this changes in the measurements: the comparison's P arm takes one restart per run; the
fault-window matrix gains rows per bound (`retry: 0` reproduces the pre-2026-11-04 rows exactly,
which keeps the old semantics testable); the child rows become "retries, then terminal".

## 3b. Status (2026-11-04 night): step 1 built on both engines

The in-process half of §3 is implemented as a runtime default: a provider failure before any
response is re-issued up to `MAX_PROVIDER_FAULT = 2` times in the same process, journaled as
`provider-fault` marker rows and counted against the budget; children inherit it, so a transient
fault in a child is no longer terminal (`design/fault-windows.md`, `provider_fault` rows on both
engines complete in the first run). Step 2 (same night): the two bounds are host budgets on both CLIs,
`--max-provider-faults` and `--max-invalid-answers` (defaults 2), judged with the other budgets. Decision taken at the owner's
delegation on the first question of §5: host-level, not program-declared and not in the identity, because every attempt is a
journal row and `--max-calls` is already the ceiling; a bound in the identity would make a resumed run refuse for an operational
setting. The program-declared form of §3 is therefore not planned unless a program needs a per-call-site bound.

## 4. Plan (awaiting annotation)

1. Grammar and checker: an optional `(retry: N)` on `model.call` in effect lists; N in 0..8;
   `foreign.call(retry: N>0)` is `E_EFFECT_POLICY` without the host grant.
2. Runtime: the in-process loop in `_derive`, children included; identity and lock fields.
3. Matrix rows per bound; SPEC-v1 and README; the comparison's P programs declare `retry: 2`.
4. Binary port with C5 and B1; republish last.

Acceptance: `eval` P arm restarts once per run; matrix green on both engines for bounds 0, 1, 2;
a run resumed with a changed bound is `E_RUN_MISMATCH`; foreign calls unchanged in every row.

## 5. Open questions for the owner

- Should the bound be declared in the program (visible, part of identity) or granted by the host
  (operational, like the budget)? The design above says program; the host keeps the ceiling.
- Default bound 1 (today) or 2?
- Should a child that exhausts its bound fail the parent's await with `Err`, as now, or should the
  parent be able to retry the child explicitly by spawning again?
