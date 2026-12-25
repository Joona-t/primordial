# Proof implementation readiness

Current status: proofs_r2 implementation is handed off; independent validation
is pending. See language/reports/proofs_r2.md and ops/STATUS.md. The preparation
notes below are retained for environment and correspondence guidance.

Proof work is not started/accepted. Contract VAL-D-PURE/AUTHORITY/CONTRACTS governs;
this note supplies prepared environment and correspondence cautions.

Pinned Lean4.35.0 command:
/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean
See ops/lean-toolchain-receipt.json for official archive hash and executed smoke.
The bounded installation contains Init and required shared libraries; do not extract
the whole archive or install mathlib without a concrete need and disk check. Reserve
at least1GiB free. An Init induction proof passed warningAsError and printed no axioms.
This is tool readiness, not a Primordial theorem. Additional modules need explicit
verification if used.

Map the actual first-order named function language, lexical variables/substitution,
literals, application and branching to the modeled subset. A conventional lambda
calculus proof is not enough without a precise translation and limits, because the
source language does not expose arbitrary first-class closures. Explicitly model
runtime failure/divergence/fuel where relevant; total correctness cannot be inferred
for unrestricted recursion. Typed-by-construction syntax alone does not establish
soundness of the actual frontend. Publish excluded constructs and the unproved
parser/compiler/native correspondence boundary.

Authority proofs must map to real host admission and narrowing operations; hostile
runtime tests remain required independent evidence. Host-controlled approvals must
bind exact specification/program identities outside implementation-only write
scope. A source program or edited contract must not self-approve. A proof obligation
must come from an actual roadmap application and include failing changed spec/code
cases. No sorry/admitted/new custom axioms or source-only proof claims; execute the
checker and record theorem dependency/axiom output. General recursion, external
observations and specification correctness retain explicit limits.
