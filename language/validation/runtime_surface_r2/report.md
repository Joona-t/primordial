# Independent runtime surface revalidation — runtime_surface_r2

**Overall PASS for the seven assigned reference-runtime contracts**, 2026-10-26. R1 child-authority replay and R2 cross-runner call admission are independently revalidated after `runtime_repair_1`; the related committed-output race is also tested across distinct host processes. This is not completion of the native, formal-proof, live-provider or full-language roadmap gates.

No product source, product tests, contracts, mission state or prior audit evidence was edited. New evidence is isolated in this directory and audit-created temporary directories. The current seven contracts were reread, including the explicit reference/native allocation. Product/test/contract hashes and every existing r1 evidence file are checked unchanged at finalization.

## Per-target verdicts

| Target | Verdict | Current observed evidence |
|---|---|---|
| VAL-E-COMPAT | PASS | Fresh package extraction from git `5e709ec` generates a paused prechange SQLite fixture through its actual CLI. Current CLI resumes it without rewriting identity and publishes exactly once; legacy version remains `0.1.0`. General schema2 and `primordial-general-1` remain separate. Changed module/input/adapter/persisted semantics reject without persisted mutation. Full current 92-method suite and bounded legacy 122-method suite pass. |
| VAL-E-REPLAY | PASS | Both recursive branch paths yield exact 5/7 distinct publication addresses and unchanged replay state. Seven actual process-death windows around model/publication intent and commit retain uncertainty or safely publish once. A combined recursive/branched model task additionally dies before intent, after intent, before commit and after commit: safe completion gives exactly three calls and three publications for `edge, middle, edge`; uncertain calls never relaunch. COMPAT passes. |
| VAL-E-PROVIDER | PASS | Actual public CLI selects dedicated executable local fixtures. Success, timeout, nonzero exit, malformed/truncated/oversized output and process death exercise real subprocesses and persisted uncertainty. Failed calls launch once and block retry. stdin, empty isolated cwd, fixed restricted/no-tools argv, synthetic forbidden environment exclusion and PID reaping pass. A fixture itself observes a committed intent before responding. Installed Claude `--help` confirms command controls. Unsupported idempotency/reconciliation remains explicit. COMPAT passes. |
| VAL-E-RECONCILE | PASS | Response-before-receipt crash followed by actual CLI attestation exercises identity validation, missing/malformed attestation rejection, receipt reuse rejection and history retention. Operator attestation remains provider-uncertain; an explicitly labeled trusted local provider-receipt verifier clears that uncertainty. Reconciliation and resume do not launch new calls. PROVIDER passes. |
| VAL-E-SCOPES | PASS | Named resources, symlink/traversal rejection, revoked file grant replay, fresh child narrowing and forbidden widening pass. Exact prior R1 now rejects completed-child replay with `E_PERMISSION` after child `model.call` removal; fresh narrowed execution still returns typed `Err(E_PERMISSION)`. Terminal permission failures cannot turn into provider calls when grants later increase. COMPAT passes. |
| VAL-E-CONCURRENCY | PASS | Actual Primordial child workflows launch overlapping local provider processes; cancellation, parent failure and unjoined return reap observed PIDs. Shared call/output budgets and parent deadlines pass. Distinct host processes initialized before reservations cannot exceed a one-call cap; two eight-byte responses cannot commit more than eight bytes under an eight-byte cap. Pending outcomes and terminal failures remain non-retryable; completed and cancelled child replays add no calls; repeated await remains `E_CHILD_CONSUMED`. SCOPES passes. |
| VAL-E-MAILBOX | PASS | Fresh CLI processes exercise identity deduplication before/after consumption, insertion order with reversed lexical IDs, conflicting content, stale versions, capacity overflow, restart, two concurrent consumers with exactly one success, empty outcome, corrupted replay evidence and dangling source ancestry. Rejected provenance leaves messages unconsumed. CONCURRENCY passes. |

## Exact repair evidence

### R1: child authority and terminal outcomes

The same independent r1 probe was copied into the new evidence directory and run on fresh stores. Full grants produce `Ok`; a fresh narrowed child produces `Err(E_PERMISSION)`; replay of the successful child with that narrowed authority now exits with `E_PERMISSION`. `child-replay-observation.json` and `repair-impact-results.json` record the exact diagnostic, not a generic expectation that any error is sufficient.

Additional repair-impact cases show that a child denied for permission or a zero-call budget retains its recorded failure after both grants and budget become permissive. There are zero intents and zero provider launches in those cases. A task awaiting the same handle twice returns `E_CHILD_CONSUMED` on its first execution and replay, with exactly one provider invocation overall.

### R2: current durable call count across separate processes

`process_budgets.py` independently authors two real interpreter subprocesses, each with its own `GeneralStore`, host and SQLite connection. Both initialize before any model intent exists. Runner A pauses after its first committed local event. Runner B reserves the first child intent and its actual provider subprocess blocks on a file gate. A then resumes and reaches the second child while retaining its stale startup counter.

With both hosts configured for one call, the shared store has exactly **one intent and one provider launch**. The second child records `E_BUDGET`; a third fresh replay adds no launch. The final run recorded one completed result. The oracle also permits the sole intent to remain uncertain if structured cleanup interrupts observation, as happened in the retained initial attempt; it never infers success from a missing receipt. Actual host/provider PIDs, gates, stdout, store totals and replay are captured in `calls-observation.json` and `process-budget-terminal-outcomes.json`.

### Related committed-output race

The output interleaving uses a two-call allowance, an eight-byte committed-output allowance and an independent 4,096-byte provider read limit. A is additionally held after its second spawn so it cannot journal failed awaits. After A's eight-byte result commits, B is released and must await its own actual response and commit attempt; it cannot short-circuit through A's cached failure and cancel the provider. Both providers actually launch and return eight-byte fixture texts. The store retains exactly **one result/eight UTF-8 bytes**, while the other original intent remains uncertain. Replay preserves two intents, one result and one uncertain intent, with zero further provider calls. See `output-observation.json`.

The output allowance bounds retained/committed model results, as documented. It does not mean only eight bytes can be emitted by providers; subprocess reads have their separate limits. Deadlines remain invocation-local and inherited by children. The audit makes no durable cumulative wall-clock claim.

## Evidence inventory and checks

- `probe.py`, `results.json`, `commands.json`: all original nine independent runtime surface groups rerun successfully on new fixtures/stores.
- `supplement.py`, `supplement-results.json`, `supplement-commands.json`: five original supplemental checks, now all passing, including exact child authority replay and deadline/output behavior.
- `branched_crash.py`, `branched-crash-results.json`, `branched-model.prm`: four combined branch/recursion crash windows rerun successfully.
- `process_budgets.py`, `process-budget-results.json`, `calls-observation.json`, `output-observation.json`, `process-budget-terminal-outcomes.json`: independent process-budget revalidation, two passing cases.
- `repair_impacts.py`, `repair-impact-results.json`: four passing repair-impact checks, including exact R1 rejection and terminal failures.
- `baseline-prechange.sqlite`, `baseline-source.prm`: newly generated baseline evidence, preserved before current execution.
- `selftests.log`: `python3 -m unittest discover -s language/tests -v` — **92 tests, OK**, native checker tests ran with no skips.
- `legacytests.log`: `PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q` — **122 tests, OK**.
- `initial-snapshot.json`, `final-snapshot.json`, `manifest.json`, `contracts.json`: exact audited source/test/contract identity, original-evidence preservation and temporal stability checks.

The first new call-race harness overrequired its sole launched call to finish successfully after cancellation. The target only requires at-most-one admission and preservation of uncertainty. The observed one launch/one pending intent already satisfied that rule. The corrected oracle accepts either its committed receipt or its retained uncertain intent and also verifies the other child records `E_BUDGET`. Original attempted results remain under `initial-process-budget-results.json`, `initial-calls-observation.json` and `initial-output-observation.json`. No product change or removal of the call-cap expectation was involved. Launch counting was strengthened to an append-only fixture log, including separate replay processes. The output interleaving was subsequently strengthened to require B's response/commit attempt before A may journal an await; the earlier schedule allowed cancellation instead and is retained as `prestrengthening-*`, not relied upon for the final output-admission verdict.

## Boundaries

All model executions in this audit are deterministic local subprocess fixtures. The installed Claude executable was used only for `--help`; no live model call or credential inspection occurred. A local verifier tests provider-receipt integration, not real provider authentication. No native execution or proof is inferred. General compilation still returns `E_NATIVE_UNAVAILABLE`; the separately mandatory C-PARITY allocation remains open. Prior r1 failed evidence is preserved, and the passing original suites remain supporting evidence rather than the repair oracle.
