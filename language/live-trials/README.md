# Real subscription crash/recovery trial

This is an explicit live integration test using the production Claude CLI adapter.
It sends only a fixed synthetic arithmetic prompt. It requires an installed Claude
CLI and first-party `claude.ai` subscription status; there is no API-key fallback.
The status check retains only login method, provider and subscription type, never
credentials, account identifiers or email. Provider tools, MCP, customizations and
session persistence are disabled by the production adapter.

From the repository root:

```sh
python3 language/live-trials/run_trial.py --live --output /tmp/primordial-live-new
```

Choose a new output directory. The harness refuses to overwrite old evidence. It
normally makes **two** real provider calls, each capped at 60 seconds and 16 KiB of
captured output, with one durable call permitted per run (two for the uncertain run, whose
retry is the second). It records provider usage
if supplied. These bounds do not cap remotely generated tokens or establish billing.
Normal local subscription usage and limits apply.

The opt-in unittest exercises the same harness:

```sh
PRIMORDIAL_LIVE_TRIAL=1 python3 -m unittest discover -s language/tests -p test_provider_live.py -v
```

It prints and preserves its evidence directory, including failure journals. Set
`PRIMORDIAL_LIVE_OUTPUT` to choose a fresh output directory. The ordinary unit suite
skips this single live test; that skip is never evidence of live success.

## What is tested

`workflow.prm` remembers synthetic input, derives an actual model response, compacts
its evidence handle, checkpoints, recovers the evidence, publishes to the local
outbox, and returns the recovered text. The harness is host instrumentation around
the production evaluator/runtime; application behavior remains Primordial source.

The first process exits73 after the actual derive receipt commits. Restart with
revoked authority fails. Restarts with the original scoped authority reach the
checkpoint, recover, and publish one local row without another provider invocation.
The second process exits74 after an actual response, before receipt commit. Since
2026-11-04 (retry at restart) the restart re-issues that model call exactly once, counted
as attempt 2 against the call budget, commits its receipt and pauses at the checkpoint;
the next invocation publishes once, so the run makes three real calls in all. The
separately observed first response is never inserted into its journal as a receipt.
Runs 001 to 003 predate this and recorded the earlier rule (restart refused). Since B2 step 1 the
harness also injects one provider exit through the eval shim (`--provider-executable`) and asserts
the in-process re-issue (run 005), and since the typed calls a `typed.prm` case: `derive_i64` on
"Compute 3 + 4" with the real CLI, the integer schema handed over per call, the structured
answer validated to `Ok(7)` and replayed without a call (run 006).
- `evidence/run-006/trial.json`: 37 assertions, live gate r4 with the typed case; six real calls
  (`reports/live_gate_r4.md`).
- `evidence/run-007-native-typed/`: the same typed call on the compiled engine through the eval shim
  in live mode, one real call, `Ok(7)`, replay without a call (addendum of `reports/live_gate_r4.md`). Corrupted source evidence and a zero-call budget also
reject before invoking the provider.

Both forced exits occur after the provider process has returned. This is precise
coverage of receipt-loss windows, not proof about all network-time interruption
windows or external exactly-once execution. Provenance establishes the observed
input/output relationship, not general model truth. The outbox is local SQLite.

## Recorded execution

- `evidence/run-001/trial.json`: 22 assertions passed, two actual calls. This initial
  harness run predates the integrated subscription preflight; its separately
  collected `auth-status.json` records the observed nonsecret subscription status.
- `evidence/run-002/trial.json`: 23 assertions passed through the opt-in unittest,
  with subscription preflight integrated before every actual provider invocation.
- `evidence/run-003/trial.json`: 23 assertions, live gate r1 (`reports/live_gate_r1.md`).
- `evidence/run-004/trial.json`: 27 assertions, live gate r2 with retry at restart; three
  real calls; `run-004-attempt-1/` is the failed first attempt (harness budget of one call
  refused the retry with `E_BUDGET`), kept as recorded (`reports/live_gate_r2.md`).
- `evidence/run-005/trial.json`: 32 assertions, live gate r3 with the provider-fault case (the eval
  shim in live mode injects one provider exit; the run re-issues the call in the same process);
  four real calls; `run-005-attempt-1/` caught an off-by-one in the marker budget check
  (`reports/live_gate_r3.md`).
- Both used Claude Code2.1.310, observed `claude-opus-5-5`, and returned exactly
  `PRIMORDIAL_LIVE_OK: 7`. All four response observations retain session IDs and
  usage metadata. Provider `costUSD` is labeled `costBasis: list`; it is not proof
  of a billed API charge.

Each run keeps commands, exit codes, timing, crash addresses, provider observations,
logical journal snapshots and canonical artifact envelopes. Binary SQLite journals
are ignored by Git and remain locally available. No mock is counted as live.
These are worker self-tests; independent validation is a separate gate.
