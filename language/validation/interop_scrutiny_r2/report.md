# Interop scrutiny r2 — read-only source and evidence review

**PASS for all four assigned reference-ABI targets.** The prior Python/MCP script-path concern is resolved within the stated configuration-consistency scope. This verdict combines this lane's independent source review with fresh raw executable evidence produced by the separately assigned independent `interop_surface_r2` lane. It is not based solely on the repair worker's selftests.

This lane ran **no new language programs, executable fixtures, process tests or network tests**. The prior administrative-only restriction remained in force. This lane read source/contracts/reports and raw evidence, checked hashes, and wrote only its own analysis/report/manifest/handoff. The surface lane executed the fresh normal local observations described below; execution is attributed to that lane throughout. Original failures, the interruption record and both original audit reports remain intact.

## Source judgement on the prior concern

The original concern was inferred from source, not an observed pre-repair changed-alias result. It was a discrepancy between resolved paths used for hashing and script aliases retained in invoked argv. Post-repair observations do not retroactively establish a pre-repair exploit.

Current `interop.py` lines209–226 replace direct, recognized and explicitly declared dependency argv references with the canonical resolved path placed in the hash set. `Endpoint.invoke` uses that descriptor argv for process transports; the MCP broker receives the canonical server argv. Thus a loaded direct-script registration retains the original target even when a former alias later selects another benign fixture.

Explicit dependency spellings have a separate identity-bound `path_bindings` map (lines193–204). Before use, `verify_files` checks each dependency spelling still resolves to its recorded target, each hashed canonical path still resolves to itself, and file bytes still match (lines122–132). Missing/invalid resolution fails closed. The existing runtime calls this check before returning cached foreign values as well as before fresh invocation. Current name/resource authority remains separately admitted before dispatch.

These mechanisms address the source-inferred mismatch without claiming atomic filesystem snapshots. Detailed source reasoning is in `source-analysis.md`. Compared with the original scrutiny snapshot, the reviewed implementation changes are confined to `interop.py`, its design document and its regression test file. Shared runtime, broker, provider, capability, concurrency and CLI files are unchanged.

## Fresh repair evidence reviewed

Execution owner: **interop_surface_r2**. Raw evidence: `../interop_surface_r2/path-consistency-results.json`; executable fixture logic inspected in `path_consistency.py`. All12 scenarios pass,6 each for Python and MCP:

- Absolute direct aliases, relative direct aliases, and extensionless relative scripts after `-I` pause after the first source call. After a benign A/B selection change, the loaded registration resumes as `A:two`. Recorded calls are exactly `A:one`, `A:two`, and record canonical A script paths in isolated working directories. Reconstructing the registry changes identity and rejects the old run with `E_RUN_MISMATCH`, without another call or DB-byte change.
- Explicit relative dependency bindings are canonicalized in argv and preserved in `path_bindings`. A changed binding rejects both loaded resume and fresh use with `E_FOREIGN_IDENTITY`; fresh intents remain0, existing DB bytes remain unchanged, and no second fixture call occurs. Reloaded configuration rejects old-run reuse.
- Replacing a canonical script path by an alias to identical bytes rejects `E_FOREIGN_IDENTITY` before further calls or DB mutation. Hash equality alone does not hide path-resolution drift.
- Independently reconstructed former canonical descriptors match the current serialized descriptor and registry digest exactly, for both Python and MCP. No empty binding field changes a previously canonical identity.

I reviewed the recorded configurations, canonical argv/file maps, result/error objects, call traces and DB-stability flags rather than only accepting the `passed` labels. Source and observations agree.

## Compatibility decision

Compatibility is deliberate and conditional. Already-canonical absolute configurations retain the old descriptor/digest. Relative/alias script configurations that now acquire canonical argv, and noncanonical dependencies that now require binding metadata, intentionally have corrected identities; an old differently identified journal must reject rather than silently continue. No automatic journal rewrite/migration, replacement-run workaround or unconditional value-ABI version bump is introduced. `primordial-foreign-1`, typed envelopes, store schema, grants, durable intents, output accounting and uncertainty rules remain unchanged.

This is an identity-policy judgement supported by source plus the surface lane's byte-exact canonical oracle and changed-registry rejection observations. It is not a claim that every historical journal shape was individually migrated or executed.

## Per-target verdicts

All four require VAL-E-SCOPES. The accepted runtime r2 scope gate is preserved, and fresh surface evidence reruns the repaired scope/runtime tests in the current135-method suite. The four transport matrices independently deny ungranted foreign names, undeclared effects and wrong fixed resource scopes before invocation, and deny revoked authority on saved observations. Old foundation results alone were not used as proof of current shared behavior.

| Target | Current evidence and independent review | Verdict |
|---|---|---|
| VAL-E-ABI-PYTHON | Surface lane's actual Primordial CLI invokes a real independently written Python process. Independent arithmetic goldens21→61 and−4→−14 pass; malformed/Bool-as-I64/forged nested evidence/protocol/duplicate JSON/exit/timeout/oversize cases preserve uncertainty and block retry. Authority, cached-value validation, direct drift, crash windows and mixed model/foreign budgets pass. Six fresh path-consistency cases and source review close the prior script-binding concern. | **PASS** |
| VAL-E-ABI-RUST | Surface lane's `rustc --edition=2021 -D warnings` command succeeds and creates a real native adapter performing the independent arithmetic. The full typed, forged-evidence, authority, error/bounds, drift, crash, replay and shared-budget matrix passes on the repaired registry. Executable identity remains canonicalized. This is a real Rust foreign adapter, not native Primordial execution. | **PASS** |
| VAL-E-ABI-MCP | Surface lane's actual stdio JSON-RPC fixture validates initialize/protocol version, initialized notification and the fixed tools/call mapping. Typed/provenance failures, mismatched IDs/init version, malformed results, bounds, authority, drift, crash and replay cases pass. Six fresh path-consistency cases and canonical descriptor equality support the repaired server-script binding. Scope is the documented MCP2025-03-26 subset. | **PASS** |
| VAL-E-ABI-HTTP | Surface lane's separately bound loopback server receives real fixed-URL JSON POSTs through the HTTP broker. Valid/malformed/forged/error/MIME/redirect/timeout/oversize, authority, endpoint/schema/revision drift, crash/replay and shared-budget cases pass. Redirects are not followed; fixture server shutdown/reaping is recorded. Remote implementation identity or cancellation of already-started server work is not claimed. | **PASS** |

## Raw current evidence reviewed and attribution

Every executable observation in this section was **performed by interop_surface_r2**, not by this scrutiny turn:

- `results.json` / `commands.json` / `probe.py`:24 passing groups,6 per transport: matrix, authority, drift, schemas, crashes, shared-model-foreign-budgets. Actual command outputs include Rust compilation and public CLI execution; fixtures do not import product arithmetic algorithms.
- `path-consistency-results.json` / `path_consistency.py`:12 passing postrepair benign path/configuration cases described above.
- `canonical-descriptor-results.json` / `canonical_descriptor.py`:2 additional independent former-format descriptor checks for canonical Rust/HTTP; both serialized bytes and digests match exactly. These are descriptor checks, not extra endpoint invocations.
- `replay-boundary-results.json`:8 passing current CLI checks. Each transport rejects operator-attestation promotion with `E_RECONCILE_UNSUPPORTED` and a forged cached opaque value with `E_FOREIGN_VALUE`.
- `process-admission-results.json`: the independent-host/actual-CLI stale-counter scenario, configured calls1, retains exactly1 invocation,1 intent and1 receipt; runner A, runner B and a fresh replay each reject the attempted second call with `E_BUDGET`.
- Crash records cover actual process exit79 before intent, after intent, after response, before commit and after commit for each transport. Only the pre-intent case permits a later initial invocation; uncertain windows do not retry; completed observations replay with no further calls.
- Mixed model/foreign cases use the local offline model stub explicitly. Both orders share call reservations and committed-output limits; excess observed output retains uncertainty and cannot obtain a fresh allowance through replay.
- `shared-tests.log`: **135 passed in19.073s**, no skips; current interop, repaired runtime, core, application and editor regressions included. Existing native checker tests do not establish general native execution.
- `legacy-tests.log`: **122 passed in0.125s**. Existing warnings are retained.

Worker14/135/122 selftest receipts were read as supporting claims. The separately executed surface results above are the fresh evidence used for acceptance. Source and evidence hashes are retained in this lane's final evidence manifest; the original artifacts were not rewritten or relabeled.

## Limits retained

The administrative-only restriction was respected; this lane did not repeat the interrupted action or run new probes. Scope completion is based on independent source judgement and accurately attributed current surface evidence under the coordinator's explicit lane allocation.

The repair is preflight configuration consistency, not an OS sandbox or atomic executable/dependency snapshot. A trusted filesystem owner can still change files between verification and process opens. Undeclared dynamic imports remain the host's responsibility. HTTP binds endpoint/protocol identity, not the remote server's implementation or truth. Plain foreign results remain unverified observations; there is no external exactly-once or general foreign reconciliation guarantee.

Native semantic-descriptor portability and the current Python HTTP/MCP reference broker remain separate downstream concerns. Nothing here is a native, proof, paid-provider or live-subscription pass, and those future gates are not used to fail the reference ABI targets.

Final integrity review independently compared all79 files in the surface lane's final stability snapshot with current bytes; every hash matches, including preserved original audits. This lane's initial reviewed-source hashes also remain unchanged. The surface final report and raw evidence were read before final verdicts.
