# Full-language execution mission

Accepted scope: execute every milestone of language/ROADMAP.md. The user explicitly
instructed execution after authorizing broad autonomous work; no new confirmation
is needed for reversible local implementation. No requested capability is silently
removed. Milestones that lack external evidence remain incomplete, not out of scope.

Actor: a human or coding agent writes Primordial applications, checks/repairs errors,
executes reference/native code, resumes agent work safely, verifies contracts, and
installs/debugs packages using documentation alone.

Plan: preserve v0.1 durable semantics while adding a typed general expression core,
AOT native backend, effect broker, mechanized small-core proofs, and coherent tooling.
One canonical brace/semicolon syntax; explicit types on public functions, nominal
records/unions, first-order generics, homogeneous lists, exhaustive matches, checked
I64 arithmetic, lexical modules under a host-selected package root. Define evaluation
and typing rules before implementation. New semantics use distinct identity; package
releases must not invalidate unchanged legacy journal semantics. The complete module
closure and runtime input are pinned where replay depends on them. Cross-engine
foreign replay uses an explicit host-selected registry2 transport semantics version;
existing registry1 defaults/journals remain unchanged and reference-supported. Native
refuses registry1 before store mutation. Registry2 trusts reference/native transport
correspondence while retaining all user-selected executable/dependency/resource
bindings. Version changes reject old run identities without rewriting journals;
see ops/decisions/native-registry-v2.md for policy and required evidence.

Scope inventory maps B functions/types/modules/apps; C native CPU execution/parity/
benchmarks; D pure-core/effect metatheory and contracts; E provider/scoped authority/
concurrency/mailboxes/reconciliation/ABI; F formatter/LSP/traces/packaging/lockfiles/
reproducibility/migration/docs/owner licensing and independent first-use. See contract
files for observable obligations. Existing A remains a regression requirement.

Environment: macOS arm64; Python 3.11/3.15, rustc 1.93.1 available; Claude/Codex CLI
installed. Claude subscription authentication and four synthetic responses were
observed in live_r2; independent live validation remains pending. Pinned Lean4.35.0
is provisioned in tmp (ops/lean-toolchain-receipt.json); Primordial proof work and
independent verification remain in progress. Rust SQLite/JSON/SHA dependencies pass an offline readiness smoke.
Toolchains may be installed
inside workspace or tmp with normal approval controls. No paid API. Provider trials
use synthetic content, subscription-only auth, no model tool access, host timeout/output
bounds and isolated cwd. No secrets inspected or transmitted. No public release. The owner subsequently authorized a checkpoint commit/push to
the private repository on2026-10-26.

Infrastructure: isolated current branch codex/primordial-language-core; language/
implementation; ops/ orchestration only; .zenith-data/ runtime state. GPD and existing
research code/results preserved. Zenith ACP launcher disables sandbox; safe native-agent
dispatch bridge retains current session permissions while runtime controls tasks/gates.
Do not load generated danger-full-access settings or use bypass flags.

Validation: independent contract reviews before task submission; independent validators
exercise actual CLI, generated binaries, typed input variants, persisted DBs, crash windows,
module changes, malformed inputs, formal checker and stdio tooling. Native/reference
agreement supplements independently calculated golden cases. No precomputed native outputs,
Python-spawning binaries, stub provider passed as live, or proof source counted as proof run.
Performance measures identical inputs/algorithms, overflow semantics and durability with
fresh builds, output correctness, repeated runs, startup/CPU/RSS/tails and per-workload results.
The 1.25x ratio is provisional until owner ratification before publishing a performance claim.

User testing: fresh-context validator installs package outside checkout, follows README,
repairs an intentional type error, builds/runs native code, inspects/restarts agent work.
This is first-use evidence, not fabricated human adoption.

Risks/acceptance dependencies: owner selected Apache-2.0 for the new language
implementation on 2026-10-26; license text/metadata/notices still require implementation
and validation. GitHub repository Joona-t/primordial is now PRIVATE on the owner’s
explicit request, verified after the visibility change. Active local CLI
subscription must be observed for live validation; a proof of a small calculus is not full
compiler correctness. Preserve these as explicit gates. Broad adoption, guaranteed semantic
truth, and unrestricted external actions are not promised by the roadmap. No other scope cuts.

Execution contract: ops/contracts/ (41 reviewed targets). Full task graph: ops/task-plan.json.
Comparison protocol: ops/evaluation-protocol.md. Surface catalog: ops/surface-catalog.md.
Execution is stopped at the owner’s commit/push-and-return-later request. Runtime
awaits attention for incomplete native audits; see ops/RESUME.md. The full mission
is incomplete and must not resume until the owner asks.
