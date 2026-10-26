# Native scrutiny — user-requested checkpoint

**INCOMPLETE, interrupted by the user request “push and commit we will come back to this”.** No product failure was established by this audit. This is a checkpoint, not an acceptance or rejection of the native implementation. No further tests or probes were run after the stop instruction.

| Target | Checkpoint verdict |
|---|---|
| VAL-C-NATIVE | Incomplete; passed=false pending final evidence review |
| VAL-C-PARITY | Incomplete; passed=false pending final evidence review |
| VAL-C-IR-VALIDATION | Incomplete; passed=false pending final evidence review |

The completion handoff deliberately uses done=false, passed=false, request_attention=true. The false target flags represent unfinished independent validation, not observed product defects.

## Completed work and preserved evidence

Read the actual request, three target contracts, direct prerequisite contracts, validation guides, language AGENTS/SPEC-v1, surface catalog, native design/receipt and the registry2/input-boundary/readiness decisions. Inspected direct Rust emission, independent IR verifier, values/types, CLI, native durable journal/authority/artifact/mailbox/children/transport boundaries. No product, tests, earlier reports, contracts or runtime cursor were edited.

- `core_probe.py`, `core-results.json`, `core.log`: 525 recorded checks, with actual generated CPU executable, Mach-O arm64/file and linked-library inspection, PATH=/nonexistent execution, variable inputs, arithmetic/overflow/order, generics/expanding recursion, lists, Unicode, records/unions, all 18 absence states and 324 independent state joins. Generated source and IR are retained as `core.rs` and `core.pir.json`.
- `ir_probe.py`, `ir-results.json`, `ir.log`, `ir-cases/`: 68 matched checks against the actual Rust checker, covering altered operands/types/calls/fields/effects/patterns/annotations/spans/schema/version/hash, reserved binders, foreign opaque forgery, malformed/deep JSON and all 34 supplied canonical known-answer vectors.
- `durable_probe.py`, `durable-results.json`, `durable.log`: 64 checks. Actual compiled source exercised both journal replay directions, compact/recover and alias use, ancestor corruption, identity/current grants, before/after publication commit process exits, after-intent/after-response process exits, uncertainty/no retry, competing native/reference CAS processes, mailbox dedup/conflict/backpressure/version/receive replay, scoped file reads and large CLI ceilings. Source/generated functions retained as `audit.prm`/`audit.rs`.
- `transport_probe.py`, `transport-results.json`, `transport-wire.json`, `transport.log`, `endpoint.rs`: all 58 checks matched. Independent real local Rust, Python, MCP and HTTP endpoints; both replay directions for each; no reinvocation on replay; exact raw HTTP path/query/escapes; current grants; reference default registry1/native refusal before store; v1/v2 run mismatch; redirect/dropped response each one request; bounded subprocess output/timeout and observed process reaping. Python is only an explicitly registered external endpoint in its ABI case.
- `apps_probe.py`, `apps-results.json`, `apps.log`: 36 checks against all three actual compiled applications. Independent index oracle, inventory stock/version outcomes across engines, worker receive/publication replay. The initial worker sum input used the wrong separator; exact negative observations remain unchanged, and valid comma-separated jobs were checked in followup evidence.
- `host_probe.py`, `host-results.json`, `host-driver-binding.json`, `host.log`: 31 direct native-host ABI checks using the actual test-only compiled driver copied under the existing build lock. Independent direct-API counter/deadline/no-store and delegation rejection, separate-process transactional call/output-budget races, canceled/consumed/unjoined children, corrected reference-API child grants, operator attestation/provider-uncertainty distinction and forged recovery receipt rejection. This driver is not a substitute for compiled language execution.
- `followup_probe.py`, `followup-results.json`, `followup.log`: all 51 checks matched: Unicode scalar comparisons, lexical shadowing, Unit/Bool matches/empty record, corrected null default oracle, malformed scalar decoding boundaries, duplicate-key last-wins, bounded expanding recursion, valid worker sum jobs across engines, corrected no-verifier API diagnostic and expression-depth bound.
- `final_probe.py`, `final-results.json`, `final.log`: all 17 checks matched. Two concurrent public builds retained distinct executable identities/results, finite CLI deadline rejects without store, hidden transitive function resolution rejects, and malformed typed source cannot produce a binary.
- `synthetic-results.json`: three matched trusted-callback integration/binding/classification checks. The callback is explicitly a synthetic fixture and establishes no real provider confirmation.
- `regression.log`: fresh full suite, 206 discovered = 205 passed + one explicitly opt-in live-provider skip, 86.196 seconds. Native tests were not skipped. Local HTTP fixtures used normal approved loopback escalation.
- `legacy.log`: 122 passed, 0.139 seconds. No live provider calls, paid APIs, external publishing or native/proof/live equivalence claims.

All native builds/tests used PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target and the existing compiler lock. Unique own temporary output roots are recorded in `*-scratch.txt` (core uses `scratch.txt`). Observed free space remained about 1.4 GiB, above the required 1 GiB reserve. All launched scripts produced their completion summaries before the stop; no owned still-running test process is known.

## Preserved initial mismatches — not established product failures

Nine raw assertions initially mismatched their own expected result. None is erased:

1. Two null-envelope expectations in `core-results.json` incorrectly expected E_INPUT. Both engines intentionally map null/None to the empty default input; followup independently observed value42 in both.
2. Two child-grant checks in `durable-results.json` used an unsupported reference CLI flag. The native flag exists; reference child grants are a host API parameter. `host-results.json` reran through the actual reference API: revoked cached success rejects E_PERMISSION; recorded denied child remains Err(E_PERMISSION) after authority expands.
3. Four worker success expectations in `apps-results.json` used space-separated numbers. Documented sum syntax is comma-separated. Both engines correctly produced rejected/error:Invalid I64 text. Followup comma-separated -7,3,20 produced complete/valid:16 in both replay directions.
4. One no-verifier API expectation in `host-results.json` confused CLI E_RECEIPT_UNVERIFIED with API E_RECONCILE_UNSUPPORTED. Both implementations' host API explicitly use the latter. Followup records the correct failed-closed category. Operator confirmation still retains provider uncertainty.

Across the listed files there are 853 raw assertions: 844 direct initial matches and nine fixture/oracle mismatches with documented corrective evidence. These counts remain supporting observations, not completed gate verdicts.

## Exact remaining work when the user resumes

1. Finish final assertion-to-contract/evidence coverage reconciliation for all three targets, including prerequisite acceptance references, distinction between fresh compiled-source evidence and direct-host/selftest support, and any unmet coverage. Do not infer all-language correctness from counts.
2. Complete final contract-copy and frozen-source provenance verification. `snapshot.json` records 50 product Python/Rust/Cargo files; a read-only check before interruption found all 50 unchanged. A final persisted verification record and authoritative mission/ops contract byte comparison were not completed. Existing raw evidence and prior reports must remain immutable.
3. Review and formally classify all retained oracle/fixture corrections and produce final per-target verdicts. Report any genuine gap as incomplete/fail rather than manufacturing a pass. No product defect has currently been established.
4. Only after renewed authorization, decide whether targeted evidence is actually missing; do not restart the full audit or rerun completed suites by default. Native binaries and probes remain in the uniquely named temporary roots unless subsequently cleaned by their owner.
5. Submit a new actual runtime validation handoff under the resumed assignment. This checkpoint does not close any native gate. Packaging/install/reproducibility/performance, formal correspondence and real live-provider evidence remain separate gates.
