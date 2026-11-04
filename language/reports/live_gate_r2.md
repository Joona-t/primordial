# VAL-E-LIVE live gate r2 — retry at restart (2026-11-04)

Verdict: **PASS on attempt 2 of 3.** Owner-authorised (goal reset step 1 authorisation stands for
this gate; the rerun follows the owner's decision "Add derive retry", 2026-11-04). Self-run,
not independently validated.

Why a second gate: `derive` now retries at restart (`general_runtime.py`, `_derive`: an intent
without a receipt whose holder is gone is re-issued once per run, counted against
`--max-calls`; a live holder's call is never duplicated; foreign calls keep at-most-once).
The uncertain case of the gate asserted the old rule (restart refuses); it now asserts the
new one: restart retries exactly once, counts attempt 2, commits the receipt, pauses at the
checkpoint, and the next invocation publishes once with no third call.

## Attempts

| Attempt | Evidence | Result | Cause |
|---|---|---|---|
| 1 | `live-trials/evidence/run-004-attempt-1/` | FAIL at "Uncertain restart retries the model call and reaches the checkpoint": restart was `E_BUDGET` | the harness kept the uncertain run at `--max-calls 1`, so the retry (attempt 2) was refused by the budget. The runtime behaved as specified; the harness was wrong. Two real calls made. |
| 2 | `live-trials/evidence/run-004/` | **PASS**, 27/27 assertions | harness gives the uncertain run `--max-calls 2` (the lost call and its retry). Three real calls made. |

## Calls (attempt 2), all through the installed Claude CLI 2.1.308, first-party `claude.ai`, `max`

| Case | Step | Wall | Model | Usage (input / output / cache-create / cache-read) | Result |
|---|---|---|---|---|---|
| committed | crash-after-durable-provider-receipt (exit 73 after commit) | 3.43 s | claude-opus-5-5 | 2 / 22 / 338 / 1705 | `PRIMORDIAL_LIVE_OK: 7` |
| uncertain | crash-after-response-before-receipt (exit 74) | 3.52 s | claude-opus-5-5 | 2 / 22 / 339 / 1705 | `PRIMORDIAL_LIVE_OK: 7` (observed, not journaled) |
| uncertain | uncertain-restart-retries-once (exit 0, paused) | 2.95 s | claude-opus-5-5 | 2 / 22 / 338 / 1705 | `PRIMORDIAL_LIVE_OK: 7` (journaled, attempt 2) |

Restarts of the committed case (revoked authority, resume, recover-and-publish, replay), the
corrupt-ancestor and zero-budget cases, and the resume after the retry made no call (0.17–0.25 s
each). Cost in minutes: 9.9 s of provider wall time, 12.1 s for the gate. Attempt 1: two calls,
about 7 s. Totals for r2: five real calls, under a minute.

## What the gate shows now

- After a kill that follows the receipt commit: no further call on any restart (as in r1).
- After a kill between the provider's response and the receipt commit: the restart re-issues
  the call once, the intent row keeps its address and records `attempts: 2` and the new holder,
  one receipt is committed, one publication follows, and no third call is made. The separately
  observed first response is never inserted into the journal.
- A retry needs budget: with `--max-calls 1` the restart is `E_BUDGET` (attempt 1).
- Revoked `model.call` authority, a corrupt ancestor and a zero budget still reject before any
  call.

## Limits

Same as r1: two precise interruption windows, not every SIGKILL timing; replay is process-level
recovery, not continuation of a provider conversation; `costUSD` is list-price, not a bill.
The compiled binary still carries the previous rule until its next republish (VALIDATION.md).
One interpreter (3.11.17); load 4–8 during the gate (suites running concurrently).
