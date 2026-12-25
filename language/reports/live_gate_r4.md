# VAL-E-LIVE live gate r4 — a typed model call with the CLI's structured output (2026-11-04)

Verdict: **PASS on attempt 1**, 37/37 assertions. Owner-authorised under the standing VAL-E-LIVE
authorisation and the night's "use the remaining usage to improve Primordial". Self-run, not
independently validated.

Why a fourth gate: typed model calls now hand the provider a JSON schema per call (B1,
provider-side half). The gate gained a case: `typed.prm` (`derive_i64` on "Compute 3 + 4") with
the real CLI and `--max-calls 1`.

## Calls (attempt 1), CLI 2.1.308, first-party subscription, model `claude-opus-5-5`

| Case | Step | Wall | Result |
|---|---|---|---|
| committed | crash-after-durable-provider-receipt (exit 73) | | `PRIMORDIAL_LIVE_OK: 7` |
| uncertain | crash-after-response-before-receipt (exit 74), then the restart's retry | | both `PRIMORDIAL_LIVE_OK: 7` |
| provider-fault | one injected exit, then one real call | 2.33 s | `PRIMORDIAL_LIVE_OK: 7` |
| typed | typed-derive-i64-with-schema | 4.36 s | the adapter received the integer schema; the CLI answered `{"answer":7}`; the run completed with `Ok(7)` as a typed value; the receipt records shape `Ok` and the raw answer artifact; no re-issue |
| typed | typed-replay | 0.16 s | `Ok(7)` without a call |

Six real calls in all; every call's usage is in the observations. Gate wall about 20 s.

## What the gate shows now

Everything r1 to r3 showed, plus: a typed call reaches the real model with a JSON schema, the
structured answer validates at the boundary to the declared type, the raw answer is kept as an
artifact named in the receipt, and replay returns the typed value without a call.

## Limits

As r3; the typed case covers `derive_i64` only (bool and choice are covered offline on both
engines); one interpreter (3.11.17); the reference engine (the binary's typed calls are covered by
`tests/test_typed_derive_native.py` through the shim, not by this gate).

## Addendum: the same typed call on the compiled engine, live (run-007-native-typed)

`typed.prm` compiled to a binary and run once with the real CLI through the eval shim in live mode
(`--provider-executable`, no fault), `--max-calls 1`: the shim log shows `--json-schema` in the
argv and the answer `{"answer":7}` (317 output tokens, the CLI's structured path); the run
completed with `Ok(7)`; the receipt records shape `Ok`; no re-issue; a second invocation replayed
`Ok(7)` with no call. One real call. Evidence `live-trials/evidence/run-007-native-typed/`
(`run-1.json`, `run-2-replay.json`, `shim/calls.jsonl`; the binary and lock were deleted after the
run, the store is gitignored). Self-run.
