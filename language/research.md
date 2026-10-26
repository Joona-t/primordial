# Research record — Primordial executable core

Date: 2026-10-26 (Europe/Helsinki)
Prepared by: Codex, at Darkfire's request to begin the language mutation.
Base: Joona-t/primordial, `99c5e4b2301a22c3f2aa03068366a172621bdb38`.

## Evidence inspected

- `tools/forge_nulls.py`: eight canonical absence states and a transition table;
  shallow dictionary validation, not a static language type system. Valid empty
  collections require exemptions. Nested bare nulls can pass `validate_record`.
- `tools/forge_reversible_summary.py`: source IDs are syntax checked, but the
  creation helper constructs its own index from caller-supplied IDs. A nonexistent
  source can consequently be marked resolved. This is not durable recovery.
- `tools/forge_orchestrator.py`: calls host Python callbacks before wrapping and
  validating results. This is not an effect sandbox.
- `tools/forge_trace_codec.py`: structural trace deduplication and round-trip checks
  are useful precedents; they do not establish semantic fidelity of summaries.
- Existing convergence/adapter tests: 122 passed in the prior bounded review.
- GPD's recorded v2 research is qualified as mock/pipeline validation. Later
  `experiments/live_compaction` contains summaries and stress reports; neither
  corpus establishes compiler soundness or agent-language productivity.

## Design consequences

Build an additive reference language under `language/`; do not overwrite the
research milestone state or claim the language experiment completes v3 research.
Use Python 3.11+ standard library and unittest so the prototype is reproducible
without installing model SDKs, paying for inference, or invoking arbitrary code.

The first language is a finite, straight-line typed workflow DSL. Its intentionally
small grammar supports named bindings, checked builtins, explicit error propagation,
checkpoints, and return. No eval/exec, host imports, loops, user-defined functions,
network, shell, or arbitrary filesystem access is available to source programs.
This is an executable language seed, not a general-purpose language or proof system.

Use SQLite transactions for local artifacts, journal entries, and an outbox.
Content-addressed artifacts commit to payload AND direct source IDs. Resolution
checks stored content and the complete source closure. Durable references are not
proofs of truth. Context compaction evicts a binding but retains evidence in storage.

Tool effect declarations are requirements, never grants. The host passes a grant
set. Every required declaration must be granted before execution or DB creation.
The host implementation and DB remain trusted. This is not an OS sandbox against
a hostile Python caller or a user editing the store.

Model calls use an explicitly named deterministic extractive stub. Record an intent
before calling the adapter. An interruption before receipt persistence leaves an
uncertain effect that blocks automatic retry. Local outbox publication and the step
receipt share a transaction. This narrowly prevents duplicate local publication;
it is not an exactly-once guarantee for external services.

## Falsifiable acceptance

Across separate CLI processes, stop after publishing but before the following
checkpoint, resume the same source/run/store, and observe one outbox row. Recover
an evicted artifact byte-for-byte with intact source links. Reject absent-as-present,
use after compact, missing effects, missing host grants, changed source/adapter on
resume, fabricated handles, corrupted source content, and uncertain model calls.

## Deferred

Exhaustive pattern matching, a compositional absence algebra, orthogonal knowledge/
storage/access states, capabilities with resource scopes, external model adapters,
explicit effect reconciliation, general functions/modules, concurrency, budgeting,
native code generation, packages, LSP, and comparative live-agent benchmarks.

The previous conversation discussed these as requirements for a full language.
The present work is the first executable vertical slice only.

## User steering during implementation

Darkfire explicitly reaffirmed the screenshot's performance, simplicity and strict
verification targets, then asked not to confine the design to the initial workflow
scope. Expand the architectural roadmap toward a full language, and add a concrete
native verification boundary now: canonical bounded bytecode plus an independently
implemented Rust verifier. This is a native checker, not a native execution backend;
its speed must not be presented as Rust-equivalent program execution.

The binary IR removes names and source-syntax choices after checking. Both Python
and Rust independently recheck types, operand lifetimes, effects and instruction
shape. Differential mutation tests can detect disagreements but cannot constitute
a proof of either verifier's correctness. Keep this distinction in the handoff.

## Full-roadmap execution investigation (2026-10-26)

Two read-only investigation lanes confirmed the finite Step IR cannot represent general
functions and dynamic effect replay safely. Preserve legacy semantics independently of
package versions; add structural types and AST/HIR, pure functions with explicit public
types, exact records/tagged unions, exhaustive match, checked I64, lists/generics/modules.
Pin complete module closure and inputs on durable runs. Native AOT via safe generated Rust
is a viable initial backend; native execution must use runtime inputs and cannot spawn
Python. Effect broker parity and compiler/kernel correspondence need separate evidence.
Lean toolchain is absent; executable proof setup is required. Local Claude --bare selects
API authentication, so subscription tests must use bounded safe-mode/no-tools CLI with
API-key environment removed, synthetic inputs, and normal approvals. Existing license is
absent; prepare a concrete owner choice before public distribution. Full scope remains
in the mission inventory/contracts, including evidence gates not yet satisfiable.
