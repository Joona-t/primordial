# Full-language execution status

This is an orchestration handoff, not a completion claim. Current as of 2026-10-26,
USER-REQUESTED CHECKPOINT; execution stopped. Authoritative live state is the Zenith runtime; the original
plan and numbered patches preserve its task topology in this repository.

## Accepted reference gates

- Core/simplicity: core_gate_r1; independent core r2 reports.
- Durable runtime: runtime_gate_r2; independent runtime r2 reports.
- Three applications: applications_gate; independent scrutiny and surface reports.
- Formatter/LSP/diagnostics: editor_gate_r1; L1 repair plus both editor r2 reports.
- Python/Rust/MCP/HTTP interfaces: interop_gate_r1; repair1 plus r2 reports.
  Interop r2 scrutiny was read-only source/evidence review; fresh execution belongs
  to the separate surface lane, explicitly attributed. Earlier interruption and
  source-inferred script-path finding remain preserved.

## Current work

The reference implementation gates above are accepted after independent repairs and
revalidation. Latest native-worker shared suite:205 offline language tests and122 original
regressions; one separate live opt-in test is skipped by default and was executed
explicitly in the live task.
Historical core/runtime/interop/editor failures remain recorded. These passes are
finite reference evidence, not full native/proof/release completion.

Reference checkpoint: `669bb8a` (created locally before the current push request). Runtime dispatched native_r1,
proofs_r2 and live_r2 on 2026-10-26. The native, proof and live workers have handed off implementation evidence. Native
product is frozen after post-codec206 tests. At the user’s request to commit/push and
return later, both independent native audits stopped before final verdict review.
Their reports explicitly mark all targets incomplete, with no established product
failure. Runtime is attention_needed, with no running work. No native/proof/live
gate is accepted. See ops/RESUME.md for exact attention IDs, evidence and continuation
steps. Do not resume until the user asks.


## Still required

native_r1: true CPU binaries, independent executable representation checker and
full reference/native parity including durable effects/foreign interfaces.
proofs_r2: executed bounded-core/authority theorems and host-approved contracts.
live_r2: actual subscription-provider interruption/recovery evidence.
Then equivalent-work Rust measurements, trace/package/lock/reproducibility/migration,
real-model held-out comparison, owner licensing and independent first use/docs.
All remain mandatory. No native, proof, live, Rust-speed or whole-roadmap pass is
inferred from reference suites. The user now authorizes this private-branch checkpoint push; no public release.

Owner selected Apache-2.0 for the new language implementation; matching text and
metadata remain for the licensing stage. On the owner’s subsequent request,
Joona-t/primordial was changed to PRIVATE and independently reread from GitHub.
This private checkpoint push is authorized; no public release is authorized. No paid API fallback or original research edits.

## Inheritance map

- language/ROADMAP.md: original requested direction and exits.
- language/mission.md: full accepted scope and boundaries.
- ops/contracts/:41 reviewed acceptance targets; unchanged scope.
- ops/task-plan.json plus ops/patches/001..004: original graph and actual patches.
- language/reports/: implementation claims and retained failures.
- language/validation/: independent observations and verdicts.
- ops/decisions/: native, proof, distribution and canonical-codec readiness notes.
- ops/*toolchain-receipt.json: actual prerequisite smoke identities, not product proof.

Use safe ops/zenith_bridge.py/native collaboration. Installed ACP launcher disables
permissions and must not be used. Keep at least1GiB free; own tmp readiness artifacts
are disposable only after needed evidence is retained. Current free space ~2GiB.

Regenerable local databases, synchronization markers and oversized raw-wire payloads
are ignored by Git; scripts, reports, hashes and compact observations are retained.
No ignored evidence was deleted.

## 2026-10-26 — Resumed by the owner on a second machine (Claude)

The owner asked to continue from this checkpoint. Work continues on branch
`claude/primordial-language-continue`, created from `codex/primordial-language-core`
at `71c4c16`. Machine: a different macOS arm64 host with Python 3.11.17/3.12.15 and
Homebrew rustc 1.99.1 (installed for this work); pinned Lean 4.35.0 provisioned later
the same day (`ops/lean-toolchain-receipt-second-machine.json`); no Zenith runtime, no
`.zenith-data`. The Zenith lifecycle steps above therefore cannot be executed here;
their attention items stay open as written. Evidence added on this machine is in
`language/VALIDATION.md` (dated section) and `language/REMEMBRANCE.md`.
