# Summary

Implemented the assigned native_r1 work for VAL-C-NATIVE, VAL-C-PARITY and
VAL-C-IR-VALIDATION. This is an implementation receipt, not an independent gate
verdict or full-roadmap completion claim. All assigned capabilities are implemented;
independent native audits are the next dependency.

General `compile` now creates an actual CPU executable after independent Rust IR
checking. Direct generated Rust functions execute variable inputs without Python.
The native runtime implements durable artifacts/recovery, scoped effects, state,
mailboxes, provider processes, structured model-job children, checked foreign
Python/Rust/MCP/HTTP transports and explicit reconciliation/inspection. Legacy
source grammar, bytecode compilation and existing reference registry1 behavior stay
compatible. No source-language feature or pure-only scope cut was introduced.

# Implemented

- `general_ir.py` serializes exact-field IR1, including closed source modules,
  nominal/function declarations, generic parameters, effects, expression types,
  resolved calls and Unicode scalar spans. The Rust executable checker independently
  derives all expression/call types, lexical/module visibility, field sets, generic
  substitutions, effects and exhaustive pattern coverage. It rejects forged claims,
  unknown fields/opcodes, missing nullable schema fields, duplicate keys, bad spans,
  source-hash drift and bounded-depth/size violations. Every native build invokes it.
- `native_backend.py` emits direct functions/branches with erased immutable values;
  type-expanding generic recursion generates one function rather than infinite Rust
  monomorphization. Shared Arc values and list-tail views avoid copying each argument
  or tail. Fuel, depth, argument/field/branch ordering and dynamic call addresses
  follow reference semantics. No AST evaluator or Python launcher is embedded.
- Native runtime source maps use relocation-stable logical source IDs and exact
  scalar spans. Native CLI handles entry/input/fuel, explicit durable configuration,
  scoped authority, providers, registry linking, read-only inspection and explicit
  operator reconciliation. Compiler output reports binary/IR/generated-source/
  runtime-resource SHA-256 plus actual rustc version. Cargo builds are offline/locked.
- Shared build locking spans compilation through copying the requested executable,
  preserving program identity under concurrent builds. Runtime resource drift during
  compilation is detected. Output collisions refuse overwrite. The cache defaults
  to a portable per-user temporary path and supports an explicit host-selected path.
- Native SQLite runtime preserves schema2 identities, source DAG integrity, intent
  before calls, transactional reservation/output admission, uncertainty/no retry,
  current-grant re-admission, state CAS, ordered/deduplicated mailbox operations,
  atomic local outbox receipts, persisted child terminal states and cleanup.
  Successful cross-engine resumed calls do not duplicate durable work.
- Native subprocess transport uses bounded pipes, process groups, cancellation and
  reaping. HTTP is a native self-worker using raw URI Hyper/TLS, preserving pinned
  path/query/escapes with no proxy, redirects or automatic retry. MCP performs its
  actual protocol handshake. Python foreign endpoints remain explicit host-selected
  external dependencies; HTTP/MCP/native execution do not use a Python broker.
- Explicit registry2 semantic transport identity enables reference/native replay.
  User executable/script/dependency bytes, bindings, URL/tool/schema/scopes/revision/
  bounds remain pinned. Reference defaults remain registry1; native refuses registry1
  before store mutation. No old journal identity or pending intent is rewritten.
- Canonical finite-float parsing uses serde_json float_roundtrip; shortest formatting
  uses pinned Ryu1.0.23 and Python-compatible exponent/ASCII/sorted-key rules. Initial
  positive vectors missed a precision defect; the retained10000-sample failure and
  three decimal tie cases led to the fix. All now match exact bytes and SHA-256.
- Deep accepted typed records and journal/provider identity envelopes use bounded
  decoding beyond serde's default128 container limit. Typed-value depth remains128;
  JSON framing has a separate2048-container bound. Tests exercise real compiled
  deep-value execution, forced pending intent, reconciliation and cross-engine replay.

# Left Undone

No assigned native capability is knowingly missing. These limits remain explicit:

1. Source-to-IR and IR-to-native correspondence are not proved. The checker,
   compiler, Rust toolchain, runtime, JSON/hash libraries, OS/SQLite/TLS and configured
   external endpoints form the TCB. Passing finite tests is not whole-language
   soundness, binary reproducibility, native-speed parity or independent acceptance.
2. Actual executable receipts are macOS arm64/Rust1.93.1. Process isolation uses Unix
   APIs. Linux/install/release/reproducibility and comparable Rust performance belong
   to later gates. Rust sources are package resources ready for that packaging work;
   no installed-wheel result is asserted here.
3. Reference malformed scalar decoding accepts NaN/Infinity/unpaired surrogates
   before typed rejection and can leave an empty failed-run row. Native rejects
   those unsupported scalar inputs with E_INPUT before store mutation; reference
   reports E_INPUT_TYPE. Legal duplicate-key CLI inputs retain last-key-wins. IR and
   foreign duplicate rejection stays separate. This is the parent-recorded narrow
   invalid-value boundary, not an exemption for valid typed program semantics.
4. Native CLI counters accept positive decimal fuel/nonnegative call/output limits
   and saturate above u64::MAX; direct Rust/JSON host budget representation is u64.
   Negative/malformed limits reject. This finite accounting bound is documented and
   a2**100 CLI-limit run resumes in the reference engine; no claim is made about
   observing more than u64::MAX operations/bytes. Registry descriptor numeric bounds
   are separate and remain identity-bound. Children share parent budget accounting;
   no numeric child-widening comparison collapses oversized values. The final
   focused counter test rejects direct-ABI calls=2**64/output_bytes=2**100 before
   store creation (`counter-boundary-final.log`); product source was unchanged.
   Finite deadlines beyond platform Duration/Instant representability reject
   E_BUDGET before store creation; reference can accept them as Python floats.
   `host-deadline-boundary.json` records native no-store rejection at1e300 seconds
   versus reference completion. This target-specific host limit does not rewrite
   values or registry descriptors and is not a source-language limit.
5. Default deep recursion may reach the reference Python stack before the language
   depth bound on some hosts/shapes. Explicit-depth parity and language-native depth
   are tested. The recorded Python3.15 default example reached the language limit;
   tests preserve the separate reference host-stack outcome instead of changing it.
6. Local outbox transactionality is not exactly-once external delivery. Builtin
   subscription providers have no authoritative lookup. Synthetic verifier tests
   demonstrate host callback integration; operator attestation retains uncertainty.
   Native tests make no live-provider claim; live work has separate receipts.
7. Host filesystem/journal contents and endpoint implementations remain trusted as
   documented. Language values cannot select native commands, grant authority or
   forge typed opaque handles. The native executable is not a general OS sandbox.

# Files Changed

Product: `language/primordial/{general_ir.py,native_backend.py,__main__.py}`;
`language/primordial/native_src/` Rust library/checker/Cargo resources; approved
scoped registry2 additions in `interop.py` and `interop_cli.py`.

Tests: `test_native_general_ir.py`, `test_native_execution.py`,
`test_native_build.py`, `test_native_applications.py`, `test_native_durable.py`,
`tests/native_durable/`, `test_native_transport.py`,
`test_native_transport_integration.py`, `fixtures/native_transport_probe.rs`.
Design/research/plan: `language/design/native.md`, `language/design/native/`.
All source bindings are in `native_r1/source-manifest.json`.

Helpers A/B own their scoped contributions; see `native_r1/durable-helper-a.md`
and `native-helper-b.md`. Helpers froze product files before final handoff.
No commits, paid APIs, external publishing, private Zenith runtime mutation, legacy
research changes, credential reads or replacement of historical failed evidence.
Shared README changes are supplied only as `native_r1/readme-integration.patch` for
later integration; shared REMEMBRANCE/VALIDATION/BUGS files were not edited here.

# Verification

All native tests required actual Cargo/Rust execution; no native test was skipped.
Mission commands set:

```
PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
```

- `python3 -m unittest discover -s language/tests -v`: **206 discovered,205 passed,
  1 explicitly opt-in live test skipped**,88.175s. Final combined evidence:
  `native_r1/language-suite-post-codec.log`. Local HTTP fixtures used normal sandbox
  escalation for loopback sockets. The earlier204-method pass remains separately
  retained in `language-suite-final.log`; it precedes final precision/deep tests.
- `PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q`:
  **122 passed**,0.139s; `legacy-suite-final.log`, existing deprecation warnings only.
- Expanded checker suite:7 methods, all application IR, malformed corpus,34 positive
  canonical vectors and10021 finite float samples/boundary cases. Actual native
  pure execution suite:9 methods with independent arithmetic/output/error goldens,
  fuel1..64, Unicode spans, nested imported generic records/unions, expanding
  recursion, collections/short circuit,18×18 state joins and invalid input boundaries.
- Actual concurrent compiler test creates two different binaries simultaneously
  and verifies each output and closure identity. Output collision/portable cache
  tests pass. No reliance solely on Cargo's internal lock.
- Three actual application tests cover indexer variable inputs/exact queries,
  inventory native→reference and reference→native commit/replay, and worker message
  receive/publication/checkpoints across engines without duplicate effects.
- Durable16-method suite includes five actual compiled source fixtures plus a direct
  host driver for low-level boundaries: crash windows, corrupt ancestors, recovery,
  operator/synthetic-verifier reconciliation, revoked grants, old-schema refusal,
  state CAS, separate-process call/output budgets, deep valid identities, child
  terminal/cancel/consumption rules, ordered mailbox fingerprints and scoped files.
  `durable-helper-a.md` distinguishes driver evidence from compiled-source evidence.
- Transport7-method suite and integrated2-method suite cover actual Rust/Python/MCP/
  HTTP local endpoints, all4×both paused journal directions, registry byte/descriptor
  identities including tiny/tie floating timeouts, exact URI path, dropped-response
  no retry, cancellation/bounds, deep provider metadata, zero-output provider failure
  retaining uncertain intent and native registry1 refusal before store creation.
- Retained actual final surface evidence: `native_r1/surface-evidence-post-codec.json`
  and `.log`, `worker-post-codec.pir.json`, `worker-post-codec.rs`; ignored executable
  `language/out/native_r1/worker-post-codec`. It is Mach-O arm64 and links system
  SQLite/TLS/OS libraries, no Python library. Ten actual build/verify/inspection/run
  commands show enqueue, two pauses, completion and replay with PATH=/nonexistent.
  Binary SHA-256:
  `e23a898deda39ad3bbb7198e4ecb7d05663caf9f8e39ec2e35b9a6b4ba48d6d3`.
  Embedded runtime resource hash matches the frozen source tree:
  `6bd38499d4e707f6d3eba0b510f04a30305ab319c7fd56a87f74c7e6fce2f549`.
- `python3 language/bench.py --rounds 30 --output language/reports/native_r1/reference-microbenchmark.json`: legacy
  reference-only microbenchmark retained in `reference-microbenchmark.json`. Median
  parse/check1.067ms,verify0.161ms,fresh65.514ms,replay4.905ms. Other builds shared the
  host; this is no native comparison and does not establish the performance gate.
- `git diff --check` passed. Source/test manifest excludes generated binaries,
  databases and credentials. Shared target remained bounded with1.5GiB free observed
  at final checks; only task-owned scratch was cleaned. No second Cargo cache used.

Failed experiments remain: `native-execution-initial.log` (generated no-call
function counter needed an explicit type), `native-execution-recheck2.log` (test
queried nonexistent g_artifacts instead of actual artifacts), integration-check
logs (Rust lifetime/const generic fixes), A initial completion-envelope/scope cases,
B `initial.log` HTTP path normalization and `integration-1.log` scope defect,
`float-corpus-result.json`/`float-corpus-initial-differences.json` (parse precision),
`float-corpus-roundtrip-result.json` (three shortest tie differences). Final exact
float result is `float-corpus-final-result.json`. None was rewritten into a pass.

# Guidance Suggestions

Run the independent native lanes on this frozen snapshot using the existing
contracts and `ops/guides/validation-cde.md`; worker observations do not substitute
for fresh independent evidence. Read the explicit registry2 and invalid-input
boundary decisions. Include unknown intents/current grants and both journal replay
directions, not just successful pure outputs. Keep proof/model/native correspondence
claims separate and preserve all rejected/failed receipts.

Integration snippets for REMEMBRANCE/VALIDATION/root iteration history: general
native AOT and independent IR1 validation now have actual worker evidence; final
206=205pass+1opt-in skip and122 legacy pass; all three apps and four transport replay
paths execute natively; precision and deep-container failures led to permanent
regressions. Native acceptance/performance/distribution/release remain separate.
Apply the supplied README patch only during shared documentation integration.
