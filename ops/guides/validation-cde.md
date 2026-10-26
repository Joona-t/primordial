# Native, proof and live validation integration checklist

This supplements existing contracts and independent methods. It does not grant a
pass, substitute worker observations for independent evidence, or reduce scope.
Read current receipts and the named design decisions before choosing probes.

## Native

- Inspect generated functions and executable: actual variable-input CPU execution,
  no Python interpreter/broker or precomputed answers. Python foreign endpoints are
  explicitly external dependencies, distinct from native execution/HTTP/MCP.
- Cover general constructs, apps, expanding generic recursion, source maps, Unicode,
  checked arithmetic, branch/field/argument order, fuel/depth and all state joins.
  Independent expected results supplement reference differential observations.
- Exercise the independently compiled IR checker with altered operand types,
  function resolution/visibility, fields, effects, pattern kinds/exhaustiveness,
  annotations, source maps, schema/depth bounds and builtin shadowing. Type claims
  or source hashes alone are not validation of executable representation.
- Cross-engine paused journal replay in BOTH directions. Cover hashes/source DAG,
  corrupt ancestors, identity mismatch, resource grants and changed current grants,
  state CAS, mailbox dedup/version/backpressure, checkpoint/outbox, child terminal
  states and cleanup, uncertain calls, and separate-process call/output budgets.
  Admission reservations/output commitment must remain transactional.
- Cover real local Python/Rust/MCP/HTTP fixtures. Test exact URI path/query/escapes,
  redirects, bounded subprocess cancellation and one request after dropped response.
  Read ops/decisions/native-registry-v2.md: explicit v2 shared semantics commitment,
  unchanged v1 default reference behavior, native v1 refusal before store mutation,
  retained user executable/dependency/resource bindings. No journal identity rewrite.
- Read ops/decisions/native-input-boundaries.md for the precise rejected nonfinite/
  invalid-Unicode input distinction and finite native host accounting limits. Test
  conservative CLI saturation, direct-API rejection and no child-budget widening.
  These permit no valid source-type semantics drift.
- Reconciliation must distinguish trusted provider verifier from operator assertion;
  builtin subscription adapter has no authoritative lookup. Synthetic callback tests
  prove integration, not real provider confirmation. Uncertainty remains explicit.
- Build concurrency must retain requested binary identity. Native Rust sources and
  proof resources must be installable package resources, though final installation
  and reproducibility are later independent gates.

## Proofs

Execute pinned Lean4.35.0 (ops/lean-toolchain-receipt.json), inspect required theorem
presence and transitive axiom output, and test that a broken statement fails. Read
Core/Authority models and mapping against source: named calls, environments, untyped
syntax with independent typing, substitution, fuel outcomes, grant narrowing. Bounds
and exclusions must be prominent. Kernel success proves modeled propositions; source,
parser/checker, translator and native correspondence remain explicitly unproved.

Exercise actual application AST-generated obligations and negative code/spec cases,
refinement boundaries, approved source closure/dependency/spec/verifier/proof binding,
forged/missing approval, separate host authority, no self-approval by implementation
edits, and explicit out-of-proof-domain behavior. Finite points do not establish an
all-input theorem. Host verification reads HMAC secret; untrusted agents must not be
entrusted with that host key. Check installed-resource design (final package test later).

## Live

Use only the authorized subscription adapter, synthetic input, isolated cwd, no
model tools/MCP, allowlisted environment and bounded output/time. No credential
inspection, paid API fallback or permission bypass. Require nonsecret subscription
preflight, actual returned metadata/output, forced postcommit and precommit process
stops, fresh recovery/revoked-grant/uncertain replay, and evidence integrity. No extra
calls on replay. The tested windows follow provider response, not arbitrary network
kill or exactly-once provider execution. Attribute worker evidence separately from
fresh validator observations. Preserve failed attempts, do not replace uncertainty
with a new run pretending to be a retry. Record actual usage/model where reported.

## Shared setup

Keep >=1GiB disk free. During this mission use explicit
PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target for Cargo-
using tests/builds. Do not duplicate the ~669MiB cache or delete another lane's work.
Build locks coordinate shared output copying; still keep validator output paths unique.
Full regression includes an intentionally opt-in live test: report passed/skipped
counts accurately and execute live evidence separately. Earlier failed evidence is
immutable. Product remains readonly during independent audits.
