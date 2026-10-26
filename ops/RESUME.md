# Resume Primordial full-language roadmap

User requested on2026-10-26: “push and commit we will come back to this”. Work is
stopped at that request. Do not resume execution until the user asks. This checkpoint
is not full-roadmap completion. Current branch: codex/primordial-language-core.
Repository Joona-t/primordial is PRIVATE, verified after the owner requested it.
The owner authorized this checkpoint commit/push, not a public release or main merge.

## What is complete versus accepted

Five reference gates accepted: core_gate_r1, runtime_gate_r2, applications_gate,
interop_gate_r1, editor_gate_r1. Reference checkpoint669bb8a is already committed.
Native/proof/live implementation tasks have actual successful work handoffs:
native_r1, proofs_r2, live_r2. Their independent gates are NOT accepted.

Current frozen product includes generated Rust AOT CPU execution, independent IR1
checker, all general constructs, native durable effects/children/mailboxes and four
foreign transports; Lean bounded-core/authority theorems and host-approved finite
contracts; actual subscription recovery trials. Read implementation receipts:
- language/reports/native_r1.md and its helper receipts;
- language/reports/proofs_r2.md;
- language/reports/live_r2.md.

Latest native combined suite:206 discovered,205 passed, one explicit live opt-in
skip;122 legacy pass. Actual live work separately made four synthetic subscription
calls. Native audits independently reran the full suites and extensive own probes.
Those are evidence, not completed native/proof/live gate verdicts. No Rust-speed,
agent-productivity, reproducible-release or full compiler-soundness claim exists.

## Exact stopped runtime state

Project:20261026T083243Z-execute-the-full-language-roadmap-md-as-requested-by-darkfire-on
Mission:mission-001. Actual state:attention_needed, no running work.
User-interrupted native validators submitted done=false/all targets false solely
because final coverage/provenance/verdict review was incomplete. No product defect
was established. These validate tasks are already recorded as cleared attempts;
do not treat their false items as a proved implementation failure or as acceptance.

Open attention IDs:
- att-native_scrutiny-80c181
- att-native_surface-8025eb

Sanitized public checkpoint snapshot:ops/checkpoint-runtime.json.
Incomplete reports and exact remaining steps:
- language/validation/native_scrutiny/report.md (853 raw observations, nine retained
  fixture/oracle mismatches with corrective evidence);
- language/validation/native_surface/report.md (812 observations,20 retained fixture/
  oracle mismatches with corrective evidence).
Original results, corrections and failure logs must remain immutable. Most execution
is done; finish coverage and source/contract provenance review before deciding if any
new probe is actually needed. Do not repeat the whole audit automatically.

## First actions after explicit resume

1. Read this file, ops/STATUS.md, language/mission.md, current AGENTS and Zenith skill.
   Inspect actual runtime state before decisions; do not initialize a duplicate run.
2. Read both attention reports and their exact outstanding steps. Native product is
   frozen. Check current hashes against their snapshots before reusing evidence.
3. Through decide_attention, add new continuation validator tasks and replace the
   still-pending native_gate with a gate depending on both completed continuation
   verdicts. Cleared old validator attempts cannot be superseded; preserve them.
   Resolve both attention items with explicit linkage to the continuation patch.
   Do not use continue to pretend unfinished validation passed. No product repair
   work is needed unless an actual defect or unmet capability is identified.
4. Consider the prepared ops/planned-patches/release-freeze.json in that real patch
   after checking current IDs. It corrects distribution to language/pyproject.toml,
   prepares final Apache/notices as package inputs, and sequences timing after
   distribution/licensing/proof/live gates. It has NOT been applied to the runtime.
5. Advance through actual runtime dispatch and native collaboration. Finish native,
   proof and live audits/gates, then distribution/trace/lock/repro/migration, licensing,
   equivalent Rust measurements, independent held-out real-model trials, docs and
   fresh installation. Preserve all41 original acceptance targets and full scope.

## Runtime commands and boundaries

Workdir:/Users/darkfire/Documents/ChatGPT/Art/primordial-language
Safe bridge command:
/Users/darkfire/.hermes/zenith/zenith/.venv/bin/python ops/zenith_bridge.py call inspect_project ops/inputs/project.json
Use actual advance_project/decide_attention/end_mission lifecycle. Worker/validator
handoffs use the real request.json through bridge handoff. Installed Zenith ACP
launcher disables permissions and must not be used. Never edit private cursors.
The local .zenith-data runtime is ignored by Git; this source/evidence checkpoint
preserves contracts, original plan, accepted patches and resume information. On a
new machine do not invent a running runtime state from this document; reconstruct
through supported lifecycle with evidence and explicit scope intact.

## Decisions and remaining release work

Owner explicitly selected Apache-2.0 for NEW language implementation only. Decision
is in ops/decisions/license-choice.md. Matching text/metadata/notices are still to be
implemented and validated; do not ask the owner to choose again. Do not relicense
original research/upstream material or user-authored programs. Read the concrete
license-implementation-readiness.md inventory, including Cargo and Rust stdlib
notices, mandatory Unicode/WHATWG attributions and inactive-target coverage gaps.

Read native-registry-v2.md and native-input-boundaries.md for exact cross-engine
identity and rejected-input/finite-host representation limits. Valid typed language
parity is not waived. Default reference registry1 remains unchanged; native uses
explicit host-selectedregistry2 and rejects incompatible old identity without rewrite.

Read distribution-readiness.md, release-validation-order.md and
 evaluation-execution-readiness.md. Include installed native Rust and Lean package
resources. Freeze final license/package inputs before reproducibility and timing;
if later changes alter artifacts, refresh evidence. No metric win is presumed.
No paid API, permission bypass, public release or original research modification.

## Local tools and storage

Every native build/test in this workspace must set:
PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
The shared cache is about669MiB; free disk was1.4GiB at checkpoint. Reserve>=1GiB.
Do not duplicate caches or delete another task's files. Later reproducibility needs
separate clean targets, built sequentially with owned scratch cleanup and hashes.
Lean:/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean
Toolchain receipts in ops/ pin actual sources/versions/hashes. Temporary tools,
executables and SQLite journals can disappear; scripts, evidence and source hashes
are tracked. Re-provision missing tools honestly, do not replace executed evidence
with a mock. No generated executable, signing secret or database belongs in Git.

All agents stopped after checkpoint reports. No automation or continued test run was
scheduled. The next true action is to finish the independent verdicts when asked.

## 2026-10-26 — Resumed by the owner on a second machine (Claude)

The owner asked to continue from this checkpoint. Work continues on branch
`claude/primordial-language-continue`, created from `codex/primordial-language-core`
at `71c4c16`. Machine: a different macOS arm64 host with Python 3.11.17/3.12.15 and
Homebrew rustc 1.99.1 (installed for this work); pinned Lean 4.35.0 provisioned later
the same day (`ops/lean-toolchain-receipt-second-machine.json`); no Zenith runtime, no
`.zenith-data`. The Zenith lifecycle steps above therefore cannot be executed here;
their attention items stay open as written. Evidence added on this machine is in
`language/VALIDATION.md` (dated section) and `language/REMEMBRANCE.md`.
