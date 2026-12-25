# proofs_r2 — bounded mechanized verification and host-approved contracts

## Summary

Implemented VAL-D-PURE, VAL-D-AUTHORITY and VAL-D-CONTRACTS through real Lean4.35.0
and actual CLI/library execution. Independent validators must still adjudicate the
contract targets. This receipt does not mark the roadmap or native backend done.

## Implemented

- Untyped first-order core with independent typing, environment/parameter
  substitution, named-function lookup and bodies, lexical bindings, scalar literals,
  conditionals and recursion under fuel. Five core theorem declarations prove
  typed evaluation safety, no stuck state and successful-result preservation.
- Effect monitor with declared requirements separate from scoped host grants;
  exact/wildcard admission, delegation subset and repeated-delegation invariants.
  Five authority theorem declarations, mapped to the actual runtime enforcement.
- Concrete source-mapped pure example with independent program typing and three
  kernel-checked evaluations, including recursive fuel exhaustion. Four declarations.
- Canonical `contract init-authority/approve/prove/check` CLI. Private host authority
  outside implementation root signs source closure/spec/verifier/proof identities.
  Checks authenticate the binding before program execution. Source/spec edits,
  dependency edits and altered verifier model invalidate old approvals.
- I64/Text/Bool/Unit/Outcome refinements and strict JSON postconditions; no arbitrary
  host code execution. Optional finite proof translation follows actual checked AST
  and a pure acyclic call graph, uses checked arithmetic and lazy branches, and
  rejects unsupported nodes/recursion. Runtime checks label out-of-proof-domain
  inputs accurately.
- Actual unchanged inventory.reserve_stock proof: 35 stock/amount combinations,
  including minimum/maximum I64, successful/error outcomes and output refinement.
  Generated implementation expressions are reduced in Lean; no Python-computed
  output table is substituted for the program.
- One authoritative installed runtime model in
  `primordial/proof_resources/ContractModel.lean`; repository runner uses the same
  file. Later packaging must include the `.lean` resource.

## Left Undone / explicit theorem boundaries

No assigned implementation gap is known. Independent adversarial validation is next.
The core proof is fuel-indexed evaluation safety for the documented unary scalar
subset, not a full-language termination theorem or a complete compiler proof. Its
fuel bounds derivation depth, not the exact runtime global counter. Integer
arithmetic, generic/data structures, modules, effects and host failures are excluded
from that metatheory. The contract translation supports a separately documented
pure subset. Its theorem scope is the declared finite domain, not universal I64
correctness or inventory transaction correctness. Parser/typechecker/translator/
compiler/runtime correspondence, specification correctness and host/toolchain/key
custody remain trusted. Formal authority does not prove every runtime integration
uses the monitor; hostile tests remain separate evidence. Host-run checking reads
the HMAC secret; implementation-only agents must not receive that authority.

## Files Changed

- `language/design/verification.md`: research, plan, exact correspondence and TCB.
- `language/proofs/Core.lean`, `Authority.lean`, `CoreExamples.lean`, `check.py`,
  README and two examples.
- `language/primordial/contracts.py`, `contract_cli.py`, proof_resources package.
- `language/tests/test_contracts.py`: 18 meaningful positive/adversarial methods.
- `language/reports/proofs_r2/`: raw theorem/CLI/negative-proof/test evidence.
- Central `__main__.py` hooks were requested from and added by native owner
  editor_worker; this worker did not edit that shared file.

## Verification

Pinned actual Lean: 4.35.0 arm64, commit
`eb6cafb7290e8bd5f2937522d8d804f58f02bafc`; toolchain installation receipt is
`ops/lean-toolchain-receipt.json`. The checker ran with warnings as errors.

| Evidence | Result |
| --- | --- |
| `proofs/check.py --lean ...` | Core, authority, contract model, mapped examples compile; all 14 required theorem reports present |
| Theorem axioms | Either no axioms or standard `propext`; no sorry/custom/native-evaluation axiom |
| Inventory actual CLI prove | 35 generated-body + output-refinement obligations pass; exact Lean source retained |
| Actual CLI init/approve/check | Success; stock5/amount2 gives Ok3 with proof coverage; stock4/amount2 succeeds but labels proof coverage false; negative stock rejected |
| Wrong code and changed expected specification | Real Lean rejects; structured E_CONTRACT_PROOF output retained |
| Contract tests Python3.15 | 18 methods pass, actual Lean execution included |
| Contract tests Python3.11 | 18 methods pass, actual Lean execution included |
| Full language suite | 159 discovered, 158 pass, one opt-in live-provider test skipped; no proof/native skip counted as pass |
| Legacy convergence/adapter suite | 122 pass; existing deprecation warnings retained |
| Source whitespace review | Assigned source/docs/proof paths pass `git diff --check` |

Commands and full output are in `proofs_r2/*.log`, `theorems.json`,
`cli-workflow.json`, `negative-obligations.json` and `inventory-obligation.lean`.
The isolated live-provider skip is intentionally outside this proof target and
must be satisfied through the separate live task; this receipt makes no live claim.
Full tests ran while native work was in progress; evidence hashes capture the proof
files, not a claim that unfinished native work was validated. The last runner-only
change tightened expected-theorem reporting and was retested through the contract
suite. No source product change was made after those checks.

Two failed intermediate checks are preserved: explicit function-lookup annotation
in the mapped Lean example, and the first package-resource relocation run where
Lean required a source-relative working directory. Both were corrected; old logs
were not overwritten. Test authorities were temporary and removed; no key, SQLite
database, compiled theorem object or executable is part of this change.

## Guidance Suggestions / integration snippets

For VALIDATION/REMEMBRANCE: “Mechanized Lean4.35 results now cover a mapped unary
scalar pure core and formal effect admission/delegation. Source/compiler/runtime
correspondence remains unproved. Host-approved contracts bind exact program/spec
identities, with runtime refinements and optional finite AST-generated obligations.
The inventory example proves exactly35 input points, explicitly reporting whether
any runtime input belongs to that set. 18 new contract tests pass on3.11/3.15;
actual theorem and negative proof evidence is retained.”

For BUGS_AND_ITERATIONS: “The proof runner initially depended on the repository
proof directory for runtime model data. Moved one authoritative model into package
resources and fixed Lean's output-root invocation; preserve the failing relocation
logs. Independent trust boundaries matter: a model theorem is not a compiler proof,
a signed manifest is not a specification-correctness proof, and a finite domain is
not an all-input theorem.”

For distribution: include `primordial/proof_resources/*.lean` as package data;
exercise `contract prove/approve/check` from installed paths. Each verifier change
intentionally invalidates old approvals; new approval names are explicit host
re-approval, never an automatic migration. General proof source artifacts and the
runner remain repository/release verification material.
