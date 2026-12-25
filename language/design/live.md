# Live subscription trial — research and plan

## Research before implementation

The accepted runtime exposes `execute_general(..., fault=...)` with fault points
after external response and after durable commit. `LocalCLIProvider.claude()` uses
the actual installed executable, pins its bytes in adapter identity, disables tools,
customizations and MCP, retains ordinary permission controls, and passes only an
allowlisted environment. Its isolated working directory contains no project data.
Installed CLI help confirms these controls and warns that `--bare` would disable
subscription authentication; this trial does not use it. No credentials are read.

The provider reports no authoritative receipt lookup or idempotency. A successful
local observation is evidence of returned text, not semantic truth or a promise
that the provider executes exactly once. The current runtime intentionally cannot
resume an uncertain call automatically.

## Plan before code

1. Create an opt-in harness invoking only this existing provider adapter through
   the actual general runtime, with a fixed synthetic prompt. Preserve source,
   host scopes, bounds, CLI version/identity, results, and inspected journals.
2. In a separate process, terminate immediately after a real derive receipt is
   committed. Resume first with revoked `model.call` authority (must reject), then
   with original authority. Compact/checkpoint/recover/publish must complete from
   the saved evidence without another provider call. Verify the output artifact's
   hash and direct source edge independently from its canonical envelope.
3. In another run, terminate after the actual provider returns but before its
   durable receipt commits. Preserve the observed response outside the journal as
   trial evidence only. Restart must return `E_EFFECT_UNCERTAIN`, retain the intent,
   and produce no publication or second invocation. Do not reconcile by assertion.
   (Superseded 2026-11-04 by retry at restart: the restart re-issues the call exactly
   once, counts attempt 2, commits the receipt, and the resumed run publishes once; the
   harness asserts that. The first two runs' evidence stands as recorded. Run 005 adds the
   provider-fault case: one injected provider exit, re-issued in the same process. Run 006 adds
   the typed case: `derive_i64` with the CLI's `--json-schema`, Ok(7) from the structured answer.)
4. Use scoped `default` grants, one durable call per run, 16 KiB subprocess output,
   a 60-second invocation deadline, and bounded pure fuel. Record external model
   usage when supplied, without treating the byte cap as a token generation cap.
5. The default unit suite must never call a provider. An explicit opt-in test runs
   the real harness; absent auth/provider success is a failed live assertion,
   not a mock replacement or skipped pass. Preserve failed attempts and their
   uncertain stores. Retain only synthetic prompts/results and observation metadata.

The forced crashes happen after the provider child exits, so they do not leave a
live CLI process orphaned. This proves two precise interruption windows, not every
possible SIGKILL timing during network activity. Replay is process-level recovery
of the language runtime, not continuation of a provider conversation.

## Executed result and protocol update

The first actual trial passed22 assertions, including both process exits and all
recovery/uncertainty checks. A separate nonsecret `claude auth status --json` query
confirmed `authMethod: claude.ai`, `apiProvider: firstParty`, `subscriptionType: max`.
It retained no account IDs, email or secrets. This informed a fail-closed preflight
in the harness before every actual invocation; no production adapter was changed.
The final opt-in unittest passed a fresh23-assertion trial. Both runs returned real
model metadata identifying `claude-opus-5-5`, actual session IDs and usage. Four
successful external calls occurred in total; restarts made no additional calls.

The provider's reported list-price cost estimate is not a billing receipt. The
local CLI used observed first-party subscription authentication with no API-key
environment or fallback. Existing pending intents were never retried, reconciled,
or replaced. Original and second-run evidence remain separate and unchanged.
