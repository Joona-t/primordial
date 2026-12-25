# live_r2 implementation receipt

## Summary

VAL-E-LIVE self-verification passes with actual Claude subscription responses and
two precise forced-process interruption windows. Independent validation remains
required. No production runtime, provider, CLI or source semantics were modified.

## Implemented

- An opt-in reproducible host harness executes `workflow.prm` through the production
  general evaluator, durable store, scoped capabilities and Claude provider adapter.
- It checks nonsecret CLI authentication status before actual calls and requires
  first-party `claude.ai` subscription authentication; no API fallback. Observed
  status was Max. No credentials, email or account identifiers were retained.
- After a real provider receipt commits, forced exit73 precedes compact/recover/
  local publish. Revoked model authority rejects restart; original scopes recover
  the exact evidence and publish one local row with no further provider invocation.
- After another real response but before receipt commit, forced exit74 retains the
  uncertain intent. Restart returns `E_EFFECT_UNCERTAIN`, leaves the journal intact,
  and does not reinvoke or publish. Separately observed output is not reconciliation.
- Canonical evidence hashes/source edges, corrupt-ancestor rejection, and zero-call
  budget denial are checked. The ordinary suite never runs live calls by default.

## Left Undone

No assigned implementation scope remains. Independent live validators must review
and reproduce the evidence. These process windows occur after provider return and
do not establish arbitrary network-time kill behavior, provider exactly-once
execution, model truth, native parity, or agent-comparison benefit. The outbox is
local SQLite; the provider cannot authoritatively reconcile an uncertain call.

## Files Changed

- `language/design/live.md`: research, preimplementation plan and results.
- `language/live-trials/workflow.prm`, `run_trial.py`, `README.md`: source, opt-in
  executable harness and reproduction/limit documentation.
- `language/tests/test_provider_live.py`: opt-in live unittest, retaining evidence.
- `language/live-trials/evidence/`: separate original/final trial evidence, raw
  process observations, sanitized auth metadata, journal snapshots and test logs.
  SQLite stores stay local and ignored. Parent owns their `.gitignore` rule.
- This report. Shared documentation updates are proposed below for integration.

## Verification

Executed on macOS27.0.1 arm64, Python3.15.0, Claude Code2.1.310. Executable hash:
`ffb64331bc0ee1b69efb7c2c428bd3ab516bc31b75bf60886b356c97c1c25ffd`.
Observed model metadata: `claude-opus-5-5`, first-party, standard tier/speed. Session
IDs and input/cache/output usage are retained for each actual response. Reported
`costUSD` has `costBasis: list`; it is a provider estimate, not a billing receipt.

1. `python3 language/live-trials/run_trial.py --live --output language/live-trials/evidence/run-001`
   passed22 assertions with two real responses. This initial run predates integrated
   auth preflight; its separate nonsecret auth-status receipt is retained.
2. `PRIMORDIAL_LIVE_TRIAL=1 PRIMORDIAL_LIVE_OUTPUT=language/live-trials/evidence/run-002 python3 -m unittest discover -s language/tests -p test_provider_live.py -v`
   passed1 actual opt-in test, fresh23 assertions, two additional real responses.
3. Actual standard `python3 -m primordial run ... --provider claude --capabilities ...`
   replays of the final committed/uncertain journals passed2/2. An initial supplemental
   checker incorrectly expected host-harness `error.code` instead of production CLI
   `diagnostic.code`; its raw check is preserved in `standard-cli-replay.json`.
   `standard-cli-replay-confirmed.json` records fresh commands with the correct
   public JSON shape. Both initial raw product results were already correct.
4. `python3 -m unittest discover -s language/tests -v`: 141 discovered,140 passed,
   one deliberate live opt-in skip. This is not141 offline passes. Raw log retained.
5. `PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q`:
   122 passed; preexisting deprecation warnings retained.
6. Python3.11 live-test discovery correctly skips without opt-in; no3.11 live claim.
   Source check and harness help passed. No runtime/performance changes, so benchmark
   repetition is not applicable. No compiled binaries/credentials were added.

All four actual returned texts were exactly `PRIMORDIAL_LIVE_OK: 7`. Four external
invocations total; replays made no additional calls. Each real run had one-call
admission,16KiB captured output,60-second invocation limit,10,000 pure fuel, and
only `default` scopes for store.read/store.write/model.call/outbox.write. The model
had no tools/MCP. No public messages, API keys or paid-API fallback were used.

## Guidance Suggestions

For final VALIDATION/REMEMBRANCE integration: replace the historical blanket “no
live provider calls” claim with a dated reference to these trials, while preserving
historical evidence as historical. State precisely that live receipt recovery and
uncertainty retention are now observed, not that external exactly-once is proven.

For later agent evaluation: current executable/model/version/usage observations are
available, but freeze the same model/settings explicitly for both language arms.
The tiny synthetic recovery trial is not an agent productivity comparison. Never
reuse an uncertain journal as a reason to create a replacement run and call again.
