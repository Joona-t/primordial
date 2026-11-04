# VAL-E-LIVE live gate r3 — in-process re-issue of a provider fault (2026-11-04)

Verdict: **PASS on attempt 2 of 3**, 32/32 assertions. Owner-authorised (the standing VAL-E-LIVE
authorisation of goal reset step 1; the owner's "no waits for tonight, use the remaining usage to
improve Primordial"). Self-run, not independently validated.

Why a third gate: B2 step 1 (same night) re-issues a model call in the same process when the
provider fails before any response. The gate gained a case for it: the eval shim in live mode
wraps the real CLI (`--provider-executable`), makes call 1 exit 1 without calling the CLI, and
call 2 reaches the real CLI. Expected: the run reaches its checkpoint in one process with one
`provider-fault` marker, one receipt, nothing uncertain, two invocations; the resumed run publishes
once with no further call.

## Attempts

| Attempt | Evidence | Result | Cause |
|---|---|---|---|
| 1 | `live-trials/evidence/run-005-attempt-1/` | FAIL at "Provider fault is re-issued in-process and the run reaches the checkpoint": the run ended `E_EFFECT_UNCERTAIN` after the injected fault | the marker row that reserves the re-issue was written before the budget check, so with `--max-calls 2` the single re-issue counted itself out (`E_BUDGET` inside the retry, surfaced as uncertain). Both engines had the order wrong; fixed, unit-tested, and the declaration re-pinned. Three real calls spent (committed 1, uncertain 2; the fault case spent none). |
| 2 | `live-trials/evidence/run-005/` | **PASS**, 32/32 | four real calls |

## Calls (attempt 2), CLI 2.1.308, first-party subscription, model `claude-opus-5-5`

| Case | Step | Wall | Result |
|---|---|---|---|
| committed | crash-after-durable-provider-receipt (exit 73) | 2.21 s | `PRIMORDIAL_LIVE_OK: 7` |
| uncertain | crash-after-response-before-receipt (exit 74) | 2.19 s | observed, not journaled |
| uncertain | uncertain-restart-retries-once | 2.08 s | journaled, attempt 2 |
| provider-fault | provider-fault-reissued-in-process (injected exit, then one real call) | 2.14 s | `PRIMORDIAL_LIVE_OK: 7` |

Every call returned 22 output tokens; restarts, replays and resumes made none. Gate wall under 15 s.
Attempt 1 and 2 together: seven real calls, about a minute of provider time.

## What the gate shows now

Everything r1 and r2 showed, plus: a provider failure before any response is re-issued in the same
process (observations `invoke, failure E_PROVIDER_EXIT, invoke, response`), the journal holds one
intent, one `provider-fault` marker and one receipt, and the resumed run publishes once.

## Limits

As r2: two precise interruption windows plus one injected provider exit, not every SIGKILL timing;
the shim's identity differs from the real CLI's (its bytes are hashed), which is why the provider
preflight asks the real CLI and the case has its own run directory; one interpreter (3.11.17); the
suites were running concurrently (load about 5 to 6).
