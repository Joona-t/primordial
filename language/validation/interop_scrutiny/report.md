# Interop scrutiny — administrative close after interruption

Overall validation outcome: **not accepted in full**. All collected executable tests passed, but late source review identified an unresolved script-path identity concern. Python and MCP scrutiny remain incomplete and fail closed; Rust and HTTP pass the bounded reference-ABI checks collected here. No exploit or alias-retarget behavior was executed or observed.

The audit was interrupted by an automated content check. The coordinator explicitly prohibited further executable/process/network probes and requested administrative review/reporting only. That instruction was followed: after it, only existing evidence/contracts/source were read and this report/manifest/handoff were prepared. The source concern below was not pursued experimentally, and must not be described as a reproduced defect.

No product, tests, contracts or production runtime state were changed. Evidence is confined to this directory and temporary fixture directories. No paid API, live model provider or external HTTP endpoint was invoked. Required loopback HTTP tests ran with normal approved escalation; none were skipped or substituted.

## Unresolved source-review concern — script alias identity

Source facts in `language/primordial/interop.py`:

- Registry normalizes `argv[0]` to its resolved executable path, but recognized direct script arguments remain unchanged in `argv`.
- Lines176–184 add each recognized script's **resolved path** to the hashed file map.
- `Endpoint.verify_files` lines104–107 hashes only those recorded map paths.
- `Endpoint.invoke` lines109–122 executes the original configured argv for Python/Rust, and the MCP broker executes its configured argv.

**Inference, not observed reproduction:** an already-loaded Python/MCP registration whose direct script argument is a symbolic-link alias may continue hashing the old resolved target while invocation follows the alias's current target. The code does not visibly check that the current alias resolves to the originally registered target or replace that argument with its canonical path. This differs from the documented narrow limitation of a replacement racing between verification and exec: the unresolved case is a preexisting changed alias before a later call. The existing tests establish direct file-byte drift rejection; they do not settle this path-binding case.

This is within the requested script/endpoint identity scrutiny and material to confidence that the executed endpoint is the registered one. It is **not** evidence of a type/provenance/grant bypass, nor an assertion that a malicious trusted filesystem owner can be sandboxed. No alias-retarget probe was written or run. Python/MCP acceptance is withheld pending a bounded resolution of the path-binding question. Rust's executable itself is canonicalized and its direct binary-byte drift was exercised; HTTP uses a fixed scoped endpoint and does not claim to pin remote implementation bytes. The concern does not negate their collected bounded observations. Explicit dependency aliases and future native descriptors are not claimed exhaustively verified.

## Per-target evidence and verdicts

All four require VAL-E-SCOPES. That foundation gate passed independent runtime r2; the current130-test run reran repaired scope/runtime cases after the shared interop/editor changes. The independent matrix below additionally tests current foreign-name and fixed-resource authority, including replay. No native authority preservation is inferred.

| Target | Actual collected evidence | Verdict |
|---|---|---|
| VAL-E-ABI-PYTHON | A new real Python executable fixture was called through a typed Primordial intrinsic and the actual host registry loader. `List<I64>` input `[-3,0,7]` returns independently expected `Outcome<List<I64>>` payload `[-5,1,15]`. Malformed nested Bool-as-I64, forged opaque Artifact, protocol envelope, oversized result and timeout all retain1 uncertain intent with0 committed events and0 retry calls. Invalid source input/effect and denied/revoked name/resource grants reject. Direct script bytes, declared dependency bytes, argv, schema/result/effect and semantic-revision drift reject. Actual cancellation reaps its process. **Loaded script-alias identity remains unresolved by source review and was not probed before interruption.** | **FAIL — scrutiny incomplete, no reproduced alias defect** |
| VAL-E-ABI-RUST | A newly written Rust fixture was actually compiled offline with Cargo/serde_json1.0.150 and executed as a native adapter binary, through the same typed source and host registry loader. The full nested-result/malformed/forged/protocol/oversize/timeout/denial/replay matrix passed. Direct binary-byte drift rejects `E_FOREIGN_IDENTITY`, and revision drift rejects run reuse. Cancellation observed the actual endpoint PID and confirmed reaping. This proves a real Rust foreign adapter, not native execution of Primordial. | **PASS — bounded reference ABI** |
| VAL-E-ABI-MCP | A new actual stdio JSON-RPC fixture recorded `initialize → notifications/initialized → tools/call`, checked the fixed `affine` tool and named arguments, and returned the independently expected nested value. The same malformed/forged/protocol/oversize/timeout/authority/replay matrix passed. Script-byte drift rejects. Cancellation observed/reaped both the outer broker and actual server process. **The configured MCP server's script-alias path binding shares the unresolved source concern.** | **FAIL — scrutiny incomplete, no reproduced alias defect** |
| VAL-E-ABI-HTTP | A real loopback server accepted only the fixed POST path/JSON request and returned the independently expected nested value through the actual HTTP broker. Malformed/forged/protocol/oversize/timeout and scope/replay cases passed. Current regression tests additionally reject redirects, changed endpoint identity and non-loopback unencrypted HTTP. Cancellation reaped the broker, retained uncertainty and made no retry. No assertion is made that aborting an HTTP client cancels work already started at the server. | **PASS — bounded reference ABI** |

## Shared observations

`independent_matrix.py/json` is a separate fixture implementation, not an import of production fixture algorithms. Each transport was tested with success, replay, revocation of foreign-name and extra fixed `file.read` resource grants, no-intent denial, malformed typed input, undeclared effect, bad result type, forged opaque value, protocol failure, oversized output and timeout. Foreign successes retain receipts with `verified_provenance:false` and `opaque_external_effects:true`. Text/plain values are observations; they were never promoted into verified evidence.

Schema/input/result/effect manifest changes reject `E_FOREIGN_SIGNATURE`. Direct Python/Rust/MCP file-byte changes and declared dependency-byte changes reject `E_FOREIGN_IDENTITY`. Argv and semantic revision changes reject `E_RUN_MISMATCH`. These are executed observations, distinct from the untested alias concern.

Mixed model/foreign accounting was exercised from real source in both orders. The model observation is8 UTF8 bytes; the canonical retained foreign value is62 bytes. With a shared cap69, model-first retains only8; foreign-first retains only62. Each has2 intents,1 uncertain excess response and0 new foreign invocations on replay. A shared call cap1 admits only1 intent. Source inspection places both foreign reservation and result admission under `BEGIN IMMEDIATE`, using the aggregate run intents and combined committed-output total. The current suite also reruns independent-process budget regressions and a two-CLI-host foreign-call race.

Three nested dynamic foreign invocations independently produce `[5,9,17]`, with3 distinct addresses and no replay calls. `crash_probe.py/json` then executes real recursive foreign work in processes that exit79 at the second invocation:

| Death boundary | Before resume | Resume observation |
|---|---|---|
| After intent |2 intents,1 event, action trace `3` |`E_EFFECT_UNCERTAIN`; no new action |
| After response |2 intents,1 event, trace `3,2` |`E_EFFECT_UNCERTAIN`; no new action |
| Before commit |2 intents,1 event, trace `3,2` |`E_EFFECT_UNCERTAIN`; no new action |
| After commit |2 intents,2 events, trace `3,2` |Completes with independently expected sum9; final trace exactly `3,2,1`,3 unique event addresses |

`cancellation_probe.py/json` observes actual process IDs while each endpoint is in a call, cancels its host token, and verifies `E_EFFECT_UNCERTAIN`,1 retained intent,0 committed events, process reaping and0 replay calls. Python/Rust endpoint processes and MCP broker/server are gone. The HTTP broker is gone; the separately managed HTTP fixture server is deliberately not represented as cancelled remote work and is terminated by fixture teardown.

## Commands and evidence

- `python3 -m unittest discover -s language/tests -v`: **130 passed**,18.973s, no skips; `language-suite.log` retains existing ResourceWarnings.
- `PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q`: **122 passed**,0.123s; `legacy-suite.log` retains deprecations.
- `independent_matrix.py`: all four transport matrices passed; raw observations and build output in `independent_matrix.json`, `independent_matrix.log`, `rust-build.log`.
- `crash_probe.py`: four actual process-death boundaries passed; `crash_probe.json`; final stderr empty.
- `cancellation_probe.py`: all four owned-process cleanup checks passed; `cancellation_probe.json`; final stderr empty.
- `git diff --check` passed before the interruption. No further executable tests were run after the administrative-only instruction.
- `snapshot.json` records reviewed sources/contracts and evidence hashes. Existing reference/native allocation remains intact.

Two validator-fixture mistakes are preserved rather than hidden: `fixture-startup-failure.log` records a generated `http.py` filename shadowing Python's standard `http` package, corrected to `loopback_fixture.py`; `crash-trace-assertion-failure.log` records an expected string using literal backslash-n instead of comparing the actual three line-delimited actions, corrected to exact `splitlines()==['3','2','1']`. No product code or product tests were changed for either correction.

## Limits and required next decision

The implementation supports the documented closed primitive/List/Outcome ABI and MCP2025-03-26 stdio subset, not arbitrary nominal/opaque bridge types or the whole MCP ecosystem. It relies on trusted host configuration/executables and is not an OS sandbox. Remote implementation truth and exactly-once side effects remain unproven. Output limits count committed observations; provider generation and remote actions are separate. Monotonic deadlines are invocation-local.

The current Python HTTP/MCP broker is a reference implementation. Future native descriptor portability remains a separate gate and is neither accepted nor used to fail this reference audit.

The collected executable evidence is sufficient for the stated bounded Rust/HTTP verdicts. Python/MCP require resolution of the source-inferred script-alias identity question before this scrutiny lane can honestly return a pass. The automated interruption is a validation limitation, not a runtime finding. No replacement test, additional process, network probe, exploit claim or product fix was performed after it.
