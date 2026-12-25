# Verification design — proofs_r2

## Research and decision (before implementation)

Lean 4 and Rocq both provide a small proof kernel and explicit assumptions; neither
makes a theorem about a compiler merely by checking a semantic model. Lean's
`#print axioms` exposes transitive dependencies, including native-evaluation axioms.
Rocq's assumptions likewise extend its logic, so assumption auditing is required
there too. Sources: https://lean-lang.org/doc/reference/latest/Axioms and
https://rocq-prover.org/doc/V9.0.0/refman/language/core/assumptions.html (read 2026-10-26).
Lean 4.35.0 is selected: a pinned verified local toolchain already executes Init
proofs, avoiding a second toolchain and dependencies. No mathlib is required.
Maintaining a small explicit model and generated finite obligations is lower cost
here than introducing a general SMT solver or a custom theorem prover.

## Plan and boundaries

1. Define untyped first-order syntax with literals, lexical variables, let,
   conditional, and named unary calls; independently define typing. Evaluate with
   fuel, permitting recursion. Prove typed results or explicit fuel exhaustion,
   excluding stuck/type errors, plus substitution via well-typed environments.
   Document exact mapping and exclusions; source/parser/native correspondence
   remains unproved. Model fuel is a depth bound, not the exact runtime counter.
2. Model declarations separately from host grants; prove admission requires both,
   delegated authority cannot exceed its parent, and repeated delegation preserves
   this. Map to actual capabilities.py and runtime entry points; retain hostile
   runtime tests as separate evidence.
3. Add a strict JSON contract schema with input/output refinements. Bind exact
   source closure, specification bytes and verifier identities in an HMAC-approved
   manifest held in an explicit host authority directory outside source root.
   A source/spec edit cannot make an old approval valid. The same OS principal
   controlling the secret remains trusted; this is not a sandbox against its owner.
4. Generate Lean code from a validated pure, nonrecursive AST subset for finite
   contract domains. The theorem evaluates the generated function and encoded
   predicate inside the kernel for every declared input, rather than proving a
   precomputed table. Exercise inventory.reserve_stock with positive/zero/negative
   and boundary refinements. Scope is exactly the declared finite domain, not
   universal I64 correctness; unsupported nodes/cycles fail closed.
5. Execute pinned Lean with warnings as errors, inspect theorem axioms, preserve
   positive and negative proof outputs, source/spec/approval tampering tests,
   application tests, and complete language/legacy regression suites. Publish
   integration snippets without editing shared inheritance files in parallel.

## Implemented theorem scope and correspondence

`proofs/Core.lean` defines an **untyped** `Expr` and an independent `Typed` judgement.
`ProgramTyped` requires every looked-up named function body to typecheck under its
parameter type. `EnvironmentTyped` assigns values to de Bruijn variable indices.
`substitution_environment` and `parameter_substitution` formalize value substitution
by lexical environment extension, the mechanism used by the reference evaluator.
These are environment-substitution lemmas, not a claim about a separate syntactic
capture-avoiding substitution algorithm.

The theorem `typed_evaluation_safety` states: for every fuel, well-typed program,
well-typed environment and well-typed expression, evaluation returns a value of the
stated type or `exhausted`. `no_stuck` excludes missing-variable, missing-function
and non-boolean-condition errors. `result_preservation` states the successful-value
part separately. This is fuel-indexed evaluation safety, an accepted equivalent to
the requested pure-core safety obligation; it is not unrestricted termination, nor
a small-step preservation/progress proof for the full implementation.

| Source/reference rule | Formal construct / premise |
| --- | --- |
| `I64`, `Bool`, `Text`, `Unit` literals | `Expr.lit`, `valueTy`, `Typed.lit` |
| lexical variable lookup | `Expr.var`, de Bruijn index, `Typed.var` |
| block `let x = rhs; return body` | `Expr.letE`, environment extension after evaluating rhs |
| `if condition { ... } else { ... }` | `Expr.branch`, condition type Bool, common arm type |
| unary nongeneric pure `fn` call | `Expr.call`, finite name index, lookup signature + `ProgramTyped` body |
| function invocation fresh parameter environment | `parameter_substitution`, evaluation with `[argument]` |
| recursion | permitted by named lookup; fuel may exhaust |

Exact fixture: `proofs/examples/pure_scope.prm` corresponds in declaration order to
`CoreExamples.lean`'s `exampleProgram`. The latter proves its independent typing and
kernel-reduces true/false paths plus recursive exhaustion. Tests also run the actual
source to check the mapped observations. This finite agreement is not a translation
correctness theorem. Source names become positions in the function table; lexical
variables become their nearest binder's index, with new bindings at index zero.
Source literal validation restricts integers to I64; the safety model admits all
mathematical Int values (no arithmetic), which does not add an overflow theorem.

Excluded from this metatheory: multiargument functions, generics, records/unions,
lists and indexing, arithmetic, intrinsics, modules/import resolution, matching,
source parsing, resource allocation limits, host effects, compiler/IR/native
translation and storage. These remain tested implementation features. The separate
contract translator supports a different explicitly listed pure fragment below;
its generated kernel checks do not silently extend the core metatheory.
Model fuel is derivation-depth fuel; production uses a global expression/call
counter and recursion limit. Safety does not establish exact step-budget parity or
rule out resource/host failures in the real evaluator.

## Authority theorem mapping

`Authority.lean` models `Granted(effect,resource)` as exact membership or the `*`
wildcard. `Admitted` requires both source declaration and host grant. Its executable
`monitor` emits an invocation token only if admitted. `execution_requires_grant`
and `ungranted_cannot_execute` prove that boundary. `DelegationAccepted` mirrors
`Capabilities.delegate`: parent wildcard or no child wildcard and subset of named
resources. `delegation_nonwidening`, `repeated_delegation_nonwidening` and
`descendant_execution_requires_root_grant` prove the corresponding invariants.

Implementation enforcement points: `capabilities.py:Capabilities.admit/delegate`,
`general_runtime.py:DurableHost._admit/__call__/_derive/_spawn/_child` (including
cached-child grant readmission), and endpoint admission in `interop.py`. The model
abstracts effects/resources as strings; actual known-effect validation strengthens
admission. File path resolution, URL origin checks, journal integrity, source
closure, cancellation, quotas and scheduler correctness are **not** proved here.
The hostile tests exercise concrete admission independently, rather than treating
a formal monitor definition as evidence that every runtime call uses it.

## Contract schema and approval boundary

The `contract` CLI takes explicit source, root, spec, host authority and approval
name. `init-authority` creates a private POSIX 0700 directory and 0600 random key.
The authority must be outside, and not an ancestor of, the implementation root.
`approve` signs canonical bindings with HMAC-SHA256 and creates a new approval
exclusively; it cannot silently replace a previous approval. `check` authenticates
it before execution, validates exact source closure/spec/verifier identities and
rechecks any proof through Lean. Formatting/comments change the source identity.
No source program is given the secret or the authority path. Copies of approved
manifests cannot self-sign edited specifications.

This boundary assumes implementation-only write access excludes the authority.
It does not pretend that a second process with the same unrestricted OS user is
isolated: the host controlling the key, verifier and Lean toolchain is trusted.
Use distinct ownership/sandbox mounts when that separation is required operationally.
Signing is approval attribution within a local trusted host, not public-key identity
or a human-intent oracle. The CLI cannot establish that a specification is desirable.

Contract JSON `primordial-contract-1` has exact fields:

- `entry`: nongeneric pure function; scalar parameters.
- `inputs`: all parameter names, each mapped to a refinement. I64 supports `min/max`;
  Text supports `min_length/max_length` (Unicode scalar count); Bool/Unit use `{}`.
- `output`: same refinement, or `{"ok": refinement}` for Outcome. Err remains an
  explicit outcome, not a successful payload to which `ok` constraints apply.
- `expected`: scalar literal, `{"input": name}`, `{"ok": term}`, `{"err": text}`,
  `{"if": predicate, "then": term, "else": term}`, or `{"op": name,"args":[a,b]}`.
  Operations: add/sub/mul/eq/ne/lt/le/gt/ge. Arithmetic is checked I64. No `eval`,
  executable snippets, arbitrary property access or source-level syntax is added.
- Optional `proof`: `{"kind":"finite","domains":{parameter:[values,...]}}`.
  Nonempty, duplicate-free domains; at most 128 Cartesian product points; scalars
  bounded to I64 or 4096-byte Text; expression depth at most 32.

`check` validates input refinements, evaluates the actual pure function, validates
output refinements and compares with the approved postcondition. Its output says
`proof_applies_to_input: false` for values outside a finite proof's exact domain,
even if the runtime contract succeeds there. Contracts without a proof are runtime
checks only. Failures have structured `E_CONTRACT_*`, `E_REFINEMENT`, or `E_PROOF_*`
diagnostics. Recursion remains legal source code but is rejected by proof translation.

## Finite proof mechanism and limits

`contracts.py:Translator` reads the checked source AST, walks only reachable pure
nongeneric functions, rejects cycles, and emits direct Lean definitions over
`primordial/proof_resources/ContractModel.lean` values. Supported nodes: scalar literals/names, sequential
lexical bindings, if, `!`/unary `-`, checked `+ - *`, exact equality/inequality, I64
order comparisons, short-circuit `&& ||`, named acyclic calls and Outcome constructors.
Every other construct fails closed. Function calls, binary operands and bindings
propagate faults in order. Branches are lazy. The pure evaluator is not executed to
create the expected proof results.

For each declared point, Lean checks that the **generated implementation body**
equals the generated expected expression and satisfies the generated output
refinement. `by decide` constructs a kernel-checked proof; `native_decide` is not
used. `#print axioms` runs for every theorem. The application obligation is the
existing `inventory.reserve_stock`, unchanged, over 5 stock × 7 amount values,
including min/max I64, zero, successful reservations and insufficient stock.
This proves those 35 points of the translation, not all I64 inputs or inventory
transaction correctness. Tests reject changed code, changed spec, wrong source
hash, malformed/forged signatures, altered proof model, wrong output refinement,
recursive calls and overflowing arithmetic. Approval bytes are not production
secrets in version control; test authorities are temporary.

Trusted components: Lean4.35 kernel + toolchain/dependencies, OS/process execution,
Python parser/type checker, AST-to-Lean translator and predicate encoder, runtime
checker/evaluator, HMAC/SHA implementation, host key custody. Generated text and
verifier/model hashes bind identities but do not prove translation correctness.
Cross-checks against source execution mitigate mistakes without eliminating that
boundary. The binary selected by the host must be the pinned genuine toolchain;
version/hash reporting is not a proof against a malicious host-selected executable.
A faulty specification remains faulty even when its proof passes.

All executed theorem dependencies are either none or standard `propext`; no
`sorryAx`, custom axioms or native-evaluation axioms are accepted. The runner permits
Lean's three standard foundations (`propext`, `Quot.sound`, `Classical.choice`) and
fails on every other reported axiom. Reports preserve actual tool output.


The runtime model has one authoritative copy in the installable package namespace
`primordial/proof_resources/ContractModel.lean`. Distribution must include this
`.lean` package-data file. The repository proof runner reads the same copy; it does
not keep a divergent duplicate under `language/proofs`. Contract checking is a
**host-run** operation that reads the signing key. An implementation-only agent
submits data to that host operation; it is not entrusted with the authority key.
