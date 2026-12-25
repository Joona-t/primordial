# Independent interop surface audit — interop_surface

**PASS: all four assigned checked-ABI contracts**, 2026-10-26. These are reference-runtime interoperability verdicts. The executed Rust fixture is compiled Rust foreign code; it is not a claim that Primordial itself has native execution. Native-port, proof and live-provider gates remain separate.

This validator authored new fixtures and probes under `language/validation/interop_surface/` and temporary directories. No product code, product tests, contracts or previous audit artifacts were edited. Normal tool escalation allowed the loopback server and required test suite to bind locally. No external service, user account, model/provider call or credential inspection was used.

## Per-target verdicts

| Target | Verdict | Independent actual-surface evidence |
|---|---|---|
| VAL-E-ABI-PYTHON | PASS | Actual Primordial CLI invokes an independently written Python executable through the registered typed process ABI. It transforms I64 input with the independent golden rule `3*n - 2`: 21 becomes 61 and -4 becomes -14. Success/zero-call replay, typed malformed and Bool/I64 mismatch, forged opaque value, bad/duplicate JSON, nonzero exit, timeout and oversized response are exercised. Current declarations/grants, revoked replay, additional fixed resource scope and script/schema/argv/revision drift are enforced. |
| VAL-E-ABI-RUST | PASS | `rustc --edition=2021 -D warnings` compiles the independent std-only `fixture.rs` into an actual executable. It reads the process ABI envelope, parses the I64 argument and performs the golden arithmetic in Rust. The same successful, malformed, forged, denied/revoked, protocol, exit, timeout, output-bound, replay and identity-drift cases pass, including direct executable-byte drift. It does not start Python to compute its results. |
| VAL-E-ABI-MCP | PASS | Independent stdio server validates actual JSON-RPC `initialize` with protocol `2025-03-26`, receives `notifications/initialized`, then validates fixed `tools/call` name and parameter mapping. Server transcripts prove that order for each call. Typed and protocol failures include mismatched response ID, invalid initialization version, malformed/duplicate result JSON, forged opaque values, nonzero exit, timeout and excessive response bytes. Wrong initialization makes no tool call; its intent remains uncertain. Denial, revocation, drift and replay checks pass. |
| VAL-E-ABI-HTTP | PASS | A separate `ThreadingHTTPServer` process actually binds `127.0.0.1` on an ephemeral port. The CLI/broker makes a real POST to the host-selected fixed URL with the ABI envelope and JSON content type. Golden results, malformed/forged values, bad/duplicate JSON, HTTP 503, MIME mismatch, timeout and output bounds are exercised. Redirects are refused: the fixture observes one request, not a followed redirect. Endpoint/schema/revision drift, scoped denial/revocation and zero-request replay pass. Server shutdown/reaping is recorded. |

The shared prerequisite VAL-E-SCOPES is satisfied by the accepted runtime r2 gate and current rerun evidence: all four transports deny ungranted registration names, omitted declared effects and wrong additional resource scopes before invocation; revocation also denies saved observations. Current full regressions rerun the repaired child-scope and independent-process budget cases on the modified runtime. Old r2 output alone was not used as proof of the changed code.

## Typed observations and provenance

Every transport exercises `Outcome<List<Text>>` as a valid nested plain result and rejects a forged Artifact dictionary nested in that shape. Registering `Outcome<Artifact<Text>>` itself is rejected with `E_FOREIGN_CONFIG` before calling the endpoint. Text saying `verified sha256:...` remains ordinary Text. None of these foreign-only workflows inserts an Artifact into the store.

Successful observation receipts explicitly contain `verified_provenance:false` and `opaque_external_effects:true`. Their recorded values are checked again on replay: independent copies of successful fixture databases were corrupted to contain an opaque Artifact object, and all four actual CLI replays rejected them with `E_FOREIGN_VALUE`, without persisted mutation.

The operator-attestation command cannot promote an uncertain foreign effect into model evidence. Against each response-before-receipt fixture, a complete intent-bound attestation returns `E_RECONCILE_UNSUPPORTED`; the store and unresolved intent remain unchanged.

## Intent, crash and replay evidence

Five real process-death windows were exercised for **each** transport using the documented host fault hook in a separate interpreter process. `os._exit(79)` occurs before the foreign intent (after a local anchor commit), after intent, after response, before receipt commit and after commit. Every subsequent resume uses the actual public CLI.

Before-intent death permits one later call. After-intent death launches zero calls and remains uncertain. After-response/precommit death records one call but no usable observation and remains uncertain without retry. After-commit death replays the stored result without another call. Every protocol, typed-value, timeout or output failure in the transport matrix also retains exactly one unresolved intent and blocks automatic retry.

The independent fixture logs count invocations separately from interpreter requests. MCP transcripts additionally record initialization and tool calls; the HTTP fixture records method, path, payload and content type. Process fixtures are checked for reaping after completion/error. Successful same-run replay creates zero additional external invocations.

## Shared accounting remains enforced

For each transport, actual Primordial programs perform a model derivation through the local built-in stub plus a foreign call, in both orders. Under a one-call cap, the second operation returns `E_BUDGET`; the durable store contains one intent. With a four-byte retained-output cap, a three-byte model result plus the two canonical JSON bytes of foreign I64 `61` cannot both commit. The excess observed result remains uncertain; replay invokes neither endpoint again. The model is explicitly an offline stub, not a live-provider claim.

`process_admission.py` separately initializes host process A before any intent exists, pauses it after the anchor commit, then lets actual CLI process B reserve and complete the first foreign call. Both programs require a second call. B rejects that call, and A resumes with its stale startup counter and also rejects it. A third fresh CLI replay rejects it again. Final evidence is exactly **one provider invocation, one intent, one completed foreign observation**, with `E_BUDGET` from both runners and replay. This independently exercises atomic admission on the current interop-integrated runtime.

## Evidence and verification

- `fixture.py`, `fixture.rs`: independently authored process, MCP and loopback HTTP fixtures; no product algorithm imports.
- `probe.py`, `results.json`, `commands.json`: **24 passing transport probe groups**, with actual command lines, output and diagnostics. Each transport runs the failure matrix, authority, drift, schema/provenance, crash and mixed-budget groups.
- `replay_boundary.py`, `replay-boundary-results.json`: **8 passing** foreign-attestation and forged-cache checks through the CLI.
- `process_admission.py`, `process-admission-results.json`: passing independent-process stale-counter admission test.
- `manifest.json`: temporary fixture/store location, Python version, actual Rust executable digest, loopback port and server lifecycle.
- `shared-tests.log`: `python3 -m unittest discover -s language/tests -v` — **130 tests, OK**, including real interop fixtures, native checker tests, current runtime regressions, applications and editor. No skips.
- `legacy-tests.log`: `PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q` — **122 tests, OK**.
- `initial-snapshot.json`, `final-snapshot.json`, `contracts.json`: product/test/contract hashes and final stability check.

The first independent authority fixture reused a denied run ID with a different input. Correct `E_RUN_MISMATCH` stopped that probe before its intended negative-input success case. The harness now preserves the original input for resume and uses a separate run/store for the negative golden. Initial full results, commands, log and manifest remain in `initial-*`; no product behavior or target expectation was changed to obtain the final passes.

## Limits retained

Foreign executables and declared dependencies remain trusted host configuration, not an OS sandbox. HTTP pins configured endpoint identity, not changing remote implementation bytes or truthfulness. These probes validate the documented plain ABI and MCP stdio subset, not arbitrary nominal schemas or all MCP protocol variants. Local fixture success establishes integration behavior only; it does not establish external exactly-once execution, verified semantic truth, production-provider recovery or native Primordial parity.
