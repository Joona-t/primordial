# Independent interop surface revalidation — interop_surface_r2

**PASS for all four assigned reference-ABI targets**, 2026-10-26, on the stable post-`interop_repair_1` snapshot.

The earlier scrutiny concern was inferred from source and was not an observed pre-repair alias result. This audit does not change that historical status. The path observations below are newly executed, harmless temporary local configuration checks on the repaired implementation. No external investigation, external account, model/provider call or credential inspection occurred.

No product source, product tests, contracts or original audit evidence was edited. New evidence is confined to this directory and temporary fixture directories. Real loopback HTTP checks used normal tool escalation; none were skipped or substituted.

## Per-target verdicts

| Target | Verdict | Current independent evidence |
|---|---|---|
| VAL-E-ABI-PYTHON | PASS | Actual Primordial CLI calls an independently authored Python process implementing the plain ABI. Golden I64 transformation, nested plain results, malformed/forged values, protocol/nonzero/timeout/output failures, effect/grant denial and replay revocation, registry/schema/script drift, no-call replay, five crash windows and mixed model/foreign budgets all pass. Fresh loaded/reloaded script and dependency path checks pass; canonical descriptor compatibility is byte-exact. |
| VAL-E-ABI-RUST | PASS | Independent std-only Rust source is actually compiled with `rustc` and invoked by Primordial through the process ABI. The full original typed-value/provenance/authority/protocol/bounds/drift/crash/replay/budget matrix passes. A separately computed prior-format canonical descriptor and identity exactly match current construction. This is a real Rust foreign executable, not native Primordial execution. |
| VAL-E-ABI-MCP | PASS | Independent stdio server records and validates actual `initialize → notifications/initialized → tools/call`, fixed tool name and argument names. Golden/nested results and malformed/forged/protocol/response-ID/initialization-version/nonzero/timeout/output cases pass. Current effect/grant/revocation, identity, crash, replay and budget cases pass. Fresh loaded/reloaded relative, absolute and extensionless script/dependency checks pass; canonical descriptor compatibility is byte-exact. |
| VAL-E-ABI-HTTP | PASS | A separate real loopback HTTP server receives the configured fixed POST and ABI envelope. Successful results, malformed/forged data, bad/duplicate JSON, HTTP 503, MIME mismatch, redirect refusal, timeout, output bounds, authority/revocation, endpoint/schema/revision drift, five crash windows and zero-request replay pass. Canonical descriptor compatibility matches the prior format. No remote implementation-content identity is claimed. |

VAL-E-SCOPES remains satisfied by the accepted runtime foundation gate and current evidence. The current 135-method regression reruns repaired child authority and process-budget checks after the interop repair. Independently, all four transports again reject wrong registration/resource grants and revoked access to saved observations before invocation. Old passing output alone was not treated as proof of the current snapshot.

## New registered-path observations

`path_consistency.py` uses real typed Primordial tasks, the actual host Registry and executable Python/MCP fixtures. Each task performs one foreign call, pauses at a persisted checkpoint, then performs a second call on resume. Fixtures are independently labeled A and B and append their label, argument, resolved script path, isolated cwd and PID to local logs.

The following **12 scenarios pass**; raw configuration, descriptors, identities, outputs, calls and assertions are in `path-consistency-results.json`:

| Configuration check | Observed result |
|---|---|
| Absolute direct script alias, Python and MCP | Registration records canonical A in argv and the hashed files. After the temporary alias is selected to B, the existing loaded registration resumes with `A:two`; its trace is exactly `A:one, A:two`. B is never invoked. Reconstructing the Registry binds a different identity and rejects the same stored run with `E_RUN_MISMATCH`, without additional calls or database changes. |
| Relative direct script alias, Python and MCP | The same behavior holds with paths anchored at the registration working directory. The foreign process still runs in its isolated temporary cwd using canonical A. |
| Relative extensionless script after `-I`, Python and MCP | Actual extensionless A/B scripts are registered through an extensionless relative selection. The correct script argument is normalized; loaded continuation remains on A and reloaded changed configuration rejects the old run. |
| Explicit relative dependency alias also passed in argv, Python and MCP | Descriptor argv contains canonical dependency A and `path_bindings` records the lexical dependency path. Initial execution observes harmless dependency A. After selecting dependency B, loaded fresh and replayed calls reject with `E_FOREIGN_IDENTITY`; no additional fixture invocation occurs, fresh execution has no foreign intent, and the existing store bytes remain unchanged. Reloaded changed configuration rejects `E_RUN_MISMATCH`. |
| Previously canonical script path now an alias to identical bytes, Python and MCP | A path resolving differently is rejected with `E_FOREIGN_IDENTITY` despite identical file content. No extra call or stored-state change occurs. |
| Prior canonical descriptor construction, Python and MCP | An independent expected descriptor is assembled from the former documented normalization, fixed fields and file hashes. Serialized bytes and registry digest exactly match current output; no empty `path_bindings` field is introduced. |

`canonical_descriptor.py` separately performs **two additional compatibility checks** for already-canonical Rust and HTTP configurations. Both current serialized descriptors/digests exactly match independently constructed former-format expectations. These are explicitly descriptor-construction checks, not additional endpoint invocations.

These observations support conditional compatibility: already-canonical absolute configurations retain their identity format. Newly normalized relative/script aliases or explicit dependency aliases have changed identity as documented. A reloaded changed configuration cannot silently resume an old run. No journal rewrite, migration or replacement-run workaround was used.

## Original surface obligations rerun

The original independent fixtures and probes were copied into this new evidence directory and rerun against fresh stores, processes and a fresh loopback server:

- **24 transport probe groups pass** in `results.json`: six groups for each of Python, Rust, MCP and HTTP. The independent golden is `3*n - 2`: 21 gives 61 and -4 gives -14. Valid `Outcome<List<Text>>` values remain plain observations; forged opaque values, including nested ones, reject. Opaque ABI schemas reject before action. Text claiming verification remains Text and these foreign-only workflows create no Artifact rows.
- **Five real process-death windows per transport** exercise before-intent, after-intent, after-response, before-commit and after-commit. The host process exits 79 through the documented fault hook; all later resumes use the actual public CLI. Pending outcomes do not retry; committed results replay with no extra call.
- **Eight replay-boundary checks pass** in `replay-boundary-results.json`: foreign operator-attestation attempts remain `E_RECONCILE_UNSUPPORTED` and preserve uncertainty; forged cached Artifact objects reject `E_FOREIGN_VALUE` without store mutation.
- **One independent-process admission check passes** in `process-admission-results.json`: host A is initialized before any foreign reservation, CLI B completes the first call, and both encounter a second call under a one-call cap. A's stale startup state does not bypass admission. Both runners and fresh replay return `E_BUDGET`; the store and fixture log contain exactly one intent, one receipt and one external invocation.
- Mixed model-stub/foreign workflows in both orders preserve shared call limits and retained-output limits. Excess observed output remains uncertain. This uses the explicitly offline model stub; no live-provider claim is made.

Successful foreign observation receipts continue to state `verified_provenance:false` and `opaque_external_effects:true`. Output bounds cover retained/committed results, with separate subprocess read bounds; they do not claim control over all remote generation. Deadlines remain invocation-local.

## Regression and evidence integrity

- `python3 -m unittest discover -s language/tests -v`: **135 tests, OK**, 19.073 seconds, no skips. Real Rust/MCP/HTTP fixtures, current runtime repairs, application/editor cases and native checker checks ran. Raw log: `shared-tests.log`.
- `PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q`: **122 tests, OK**, 0.125 seconds. Raw log: `legacy-tests.log`.
- `commands.json` records actual original-matrix CLI commands and diagnostics; `manifest.json` records the fixture/store directory, Rust executable hash and reaped HTTP server.
- `initial-snapshot.json` and `final-snapshot.json` cover current product/test/contract files plus both original interop audit directories. All captured file bytes remain unchanged. `contracts.json` records the exact four acceptance contracts.

All fresh probes in this round passed their intended assertions; no test expectation or product change was needed during execution. Historical harness failures and the earlier scrutiny interruption remain preserved in their original directories. The parallel scrutiny validator receives these new raw artifacts as this surface lane's executed evidence, not as its own execution.

## Remaining boundaries

Registered-path checks are preflight consistency checks, not atomic filesystem snapshots or an OS sandbox. A trusted filesystem owner may still change files between verification and process opens. Undeclared dynamic dependencies and remote HTTP implementation truth remain outside these guarantees. The supported ABI is the documented plain primitive/List/Outcome boundary and MCP stdio subset. Native-port descriptor portability, native Primordial execution, mechanized proof and live-provider recovery remain separate unfinished gates; these passes do not complete the full language roadmap.
