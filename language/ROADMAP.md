# Primordial language — direction and gates

Requested by Darkfire, 2026-10-26. The screenshot is inspiration, not a benchmark
result. The objectives below are engineering targets; none of the superlatives is
an established property of this implementation.

## Three explicit pillars

| Target | Architectural commitment | Evidence required |
|---|---|---|
| As fast as Rust | Typed IR; explicit allocation/ownership; native backend; no mandatory interpreter on hot paths; bounded verification overhead | Identical algorithms, inputs, outputs, machine, optimization settings and durability guarantees against optimized Rust; report CPU, wall time, memory and tail latency across workloads |
| Small design space like Go | One source syntax, formatter, module convention and error path; small orthogonal core; no competing aliases, implicit conversions or macro language at v1 | Syntax/concept inventory, fixed teaching guide, agent repair trials, feature-budget review for each addition |
| Exceptionally strict types and verification | Types, exhaustive cases, effects, ownership, contracts, independent IR validation, later a small proof kernel | Negative corpus, differential tests, model checking, mechanized core metatheory, hostile-boundary tests and explicit trusted-computing-base inventory |

“Strictest ever” is not measurable without a defined comparison and property set.
Prefer a matrix saying exactly what is enforced. Rust-class execution remains an
open gate. The native IR checker proves neither full execution speed nor formal
soundness. Retain reference Python as an executable specification/oracle, even after
a native execution path exists.

Proposed performance gate (to ratify before publishing results): geometric-mean CPU
time no more than 1.25x idiomatic optimized Rust over the agreed compute suite, no
unexplained >2x regressions; publish each result, not only the aggregate. This is a
pragmatic initial target, not the literal definition of “as fast.” Measure actual
parity separately. Measure model/network wait independently from language overhead.
Compare durable effects against Rust with equivalent persistence, not an in-memory
loop. Do not optimize away hashing, permission checks or durable receipts for scores.

## Identity beyond the screenshot

Primordial should support application programming as well as agent workflows.
Its differentiators are structured uncertainty, evidence-carrying values, explicit
effects, recoverable memory, and explanations that let an agent repair a program.
No requirement to build a novel model architecture or train a proprietary model.

## Milestones

### A — Executable semantic seed (this branch)

Small source grammar; typed immutable bindings; capability declarations checked
against host grants; genuine durable artifact recovery; finite workflows; explicit
error propagation; process restart; transactional local outbox; model-effect
uncertainty. Offline extractive stub only. Canonical IR plus native Rust checking.

Exit: runnable example and adversarial tests covering the stated guarantees.
This does not complete a general-purpose language.

### B — General language core

Functions, records, tagged unions, lists, integers with specified overflow, generics,
modules, exhaustive match, and explicit Outcome handling. Write evaluation rules
and typing judgments first. Design orthogonal knowledge/storage/access states rather
than freezing the old eight-state vocabulary into every type. Define absence
composition and propagation. Add scopes and borrowing/ownership only when required
by actual programs. No arbitrary dynamic imports or runtime metaprogramming.

Exit: small nontrivial applications (a local indexer, a stateful service, a task
worker) expressed without host-language glue in their business logic; shared
conformance suite passes all supported implementations.

### C — Native execution and measured performance

Choose bytecode VM vs ahead-of-time backend based on representative workloads.
Implement text/collection layout, allocation, errors and calling convention. Start
with CPU execution. Maintain source maps and differential execution against the
reference implementation. Native means compiled execution, not a Rust wrapper that
starts Python. GPU execution is optional and justified only by an actual workload.

Exit: published equivalent-work Rust comparison with memory and startup costs,
conformance parity, and no bypass of the evidence/effect contract.

### D — Verification with a bounded trusted core

Specify preservation/progress for the pure core and authority preservation for the
effect boundary. Choose a proof assistant after comparing integration and proof
maintenance costs; do not write a custom theorem prover casually. Add refinements
and contracts, then optional proofs for finite/terminating pure functions. Handle
general recursion and external observations explicitly outside total proofs.

Keep human-approved contracts separate from agent-editable implementations; check
contract hashes in evaluation/review. A proof only checks the proposition actually
encoded. Incorrect specifications and faulty compiler backends remain risks.

Exit: mechanized core results, compiler/kernel correspondence boundaries documented,
adversarial review, and concrete proof obligations exercised by applications.

### E — Real agent runtime and interoperability

Provider adapters through user-authorized local CLIs first; no paid API requirement.
Resource-scoped capabilities; cancellation, budgets, structured concurrency,
timeouts as uncertain outcomes, explicit reconciliation, provider idempotency and
receipts. Broker Python/Rust/MCP/HTTP integrations across a checked ABI; opaque
foreign functions must disclose effects and cannot manufacture verified evidence.

Durable agent mailboxes need delivery identity, ordering/versioning, provenance,
conflict handling and backpressure. They are protocol features, not “telepathy.”
Run crash/restart tests against actual providers without assuming exactly-once
external execution. A provider without reconciliation support stays uncertain.

Exit: real agent workflow, forced interruption, verified recovery and bounded
authority, with observed results separated from mocks.

### F — Ecosystem and release discipline

Canonical formatter, LSP, debugger/trace viewer, docs, examples, package identities,
lockfiles, reproducible builds, migration rules, compatibility policy and licensing
decision with the owner. Stable structured diagnostics are part of the API.

Exit: independent users can install, build, debug and maintain applications from
documentation without asking the original author to reconstruct a chat.

## Evaluation is a parallel obligation, not a last-minute story

Compare with competent Python and Rust baselines using the same model, task corpus,
permissions, storage and budgets. Record completion, correctness, repair attempts,
tokens, uncertainty handling, lost evidence, duplicate actions, latency and memory.
Use held-out tasks and predeclare what would disconfirm the benefit. Extra ceremony
without reliability gains is a reason to simplify the language.

## Keep the core small

Every feature proposal must name a real blocked program, its semantics, a negative
test, an interaction with effects/evidence, and why a library cannot provide it.
Remove or revise weak abstractions rather than accumulating permanent exceptions.
