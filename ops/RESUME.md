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

## 2026-10-27 — Night session on the second machine (Claude): what a resuming agent must know

1. Branch `claude/primordial-language-continue`. Everything from tonight is **uncommitted at the
   time of writing**: ten receipts under `language/reports/` (`trace_r1`, `licensing_r1`,
   `benchmarks_r1`, `fgates_repair_1`, `native_repair_1`, `proofs_repair_1`, `trace_repair_1`,
   `licensing_repair_1`, `benchmarks_repair_1`, `docs_repair_1`), thirteen validator directories
   under `language/validation/`, product edits in `language/`, and the six shared records. Check
   `git status` before trusting `HEAD`; `proofs_revalidation_r1` notes the registry fix is present
   in the working tree but missing at `HEAD`.
2. Owner decisions in `ops/decisions/owner-decisions-2026-10-27.md` are taken, **not implemented**:
   16 MiB host input limit in both engines; `E_STORE_SEMANTICS` enforcement in all three engines
   (never-migrated stores unchanged); `--lock` required when minting a new durable run identity;
   `CONTRIBUTING.md` with inbound = outbound and DCO 1.1; SPDX headers on every Python and Rust
   file under `language/` with a guarding test; notice bundle beside each binary by default with
   `--no-notices`; copyright "Copyright 2026 Joona Tyrninoksa". Do not ask the owner again.
3. Final verdicts to carry forward: PACKAGE, LOCK, MIGRATION, NATIVE, PARITY, IR-VALIDATION,
   PURE, AUTHORITY, CONTRACTS, TRACE, LICENSE PASS; REPRO **FAIL** (D6 `RUSTFLAGS` defeats the
   remap while `compile --json` reports `path_remap`; fix: strip `RUSTFLAGS`/`CARGO_ENCODED_RUSTFLAGS`
   /`CARGO_TARGET_<triple>_RUSTFLAGS` from the child env or pass the remap via
   `CARGO_ENCODED_RUSTFLAGS`, record effective flags, add a test); BENCH **FAIL** honestly (owner:
   "Keep 1.25x, report FAIL honestly"); DOCS not passed, repaired, needs a fresh-context rerun.
4. Open defects by lane: fgates D6 (medium), D5 (low, `-journal` backup name); proofs D3 (medium,
   unused binders → `E_CONTRACT_PROOF`); native F2 (low, 14 `E_IR_*` + `E_NATIVE_PANIC`
   unregistered); trace three lows; licensing one low (`copy_supplied` path confinement); bench
   three lows plus the stale published `benchmarks/report.*` (run 1, schema 1) and the 100k cases.
   Owner policy: up to three repair rounds per lane, then record as open.
5. Excluded and still open: VAL-E-LIVE and VAL-X-EVAL ("Not tonight"; `PRIMORDIAL_LIVE_TRIAL`
   unset); Zenith runtime bookkeeping and the two attention IDs above (other machine).
6. Environment: pinned Lean 4.35.0 at `/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean`
   vanished after the ~02:14 reboot and was re-provisioned from the receipted source (archive hash
   `c0c6f34f35ba1dcc5c4a5fd106fefab9eb5e8469712624dd2c868d51b63177c2`, binary sha `d1d9c26a…8fcf`).
   It can vanish again; re-provision from `ops/lean-toolchain-receipt.json`, never mock it.
   `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` for every
   native build; the cache rebuilds from `~/.cargo/registry` in about a minute after a reboot.
7. Integrator sequence left: full suite on Python 3.11 and 3.15 with Rust and Lean (fill
   `<<FULL-SUITE-RESULTS>>` in `language/VALIDATION.md`); implement the decisions; fix D6/D5/D3/F2;
   rerun and publish the benchmark protocol under the repaired harness; fresh-context VAL-F-DOCS;
   commit to the branch only ("Keep pushing to my branch"; no `main` merge, no PR, no release).

## 2026-10-29 — Night session round 2: owner decisions implemented, validated and repaired (Claude): what a resuming agent must know

Branch `claude/primordial-language-continue`; the working tree holds round 2 of the 2026-10-27 night
session, uncommitted at the time of writing (the integrator commits after the full suite). Read, in order:
`ops/decisions/owner-decisions-2026-10-27.md` (what was decided), `language/VALIDATION.md` 2026-10-29
section (gate table, verdict history, every receipt and repair with its tests), `BUGS_AND_ITERATIONS.md`
2026-10-29 section (each defect with status closed / unvalidated / open), `language/plan.md` (next steps).

Which documents are the truth: for every lane the final independent verdict is
`language/validation/<lane>_revalidation_r2/report.md` (docs: `docs_revalidation_r2`; simplicity:
`simplicity_revalidation_r2`). Round-3 repair receipts `language/reports/{boundary_r1,compile_hardening_r1,
durable_policy_r1,licensing_closeout_r1}_repair_3.md` describe product changes that are in the tree but
have **no** validator verdict; `language/reports/tooling_hardening_r1_repair_3.md` was written by the
integrator from the agent's evidence directory, not by the agent. Treat all five as claims. A resuming
validator starts there.

State of the gates: PASS at revalidation 2 for the 16 MiB boundary, VAL-F-DIAGNOSTICS,
VAL-C-IR-VALIDATION, COMPILE-NOTICES-DEFAULT, VAL-F-MIGRATION, VAL-F-LOCK, VAL-E-REPLAY, VAL-F-LICENSE,
VAL-F-DOCS, VAL-X-SIMPLICITY, VAL-D-CONTRACTS, VAL-F-TRACE. FAIL: VAL-F-REPRO (D11, repaired unvalidated)
and VAL-C-BENCH (owner: "Keep 1.25x, report FAIL honestly"; 13.4–13.6x compute geomean). Excluded:
VAL-E-LIVE, VAL-X-EVAL.

Rules that changed tonight and bite a resuming agent: a durable `run` minting a new identity needs
`--lock` on both the reference and a compiled binary (`E_LOCK_REQUIRED`, no file created); every engine
refuses a store whose `store_meta` declares another semantics (`E_STORE_SEMANTICS`); `compile` writes
`<output>.notices/` beside the binary unless `--no-notices`; the host input file bound is 16 MiB, source
and configuration files stay 1 MiB; source nesting is bounded at 256 and type nesting at 128; `fmt`'s
canonical layout is the documented one and the shipped `.prm` files were rewritten to it; every Python and
Rust source under `language/` starts with an SPDX line (guard test `tests/test_spdx_headers.py`, tool
`tools/spdx_headers.py --apply` for new files); all pre-existing proof-bearing approvals are invalid after
the Lean generator change and need re-approval.

Hazards: the two cross-lane test leftovers (`test_depth_bound_reached_before_host_stack` 400-deep fixture vs
`MAX_NESTING=256`; `test_native_transport_integration` without `--lock`) were fixed at integration on
2026-10-29 (`reports/integration_round2_2026-10-29.md`); any new test that mints a durable identity through a
CLI must create a lock first. Any edit to `language/primordial/native_src/` after the last protocol run re-stales
`language/benchmarks/report.*` (it happened three times tonight): rerun `benchmarks/run.py
--fresh-root-targets --publish` as the last step before commit. `language/primordial/__main__.py.orig`
was untracked residue, removed at integration. Every lane's scratch under `/private/tmp` is gone with the
2026-10-28 reboot; evidence lives under `language/reports/<receipt>/` and `language/validation/<lane>/`.

Environment to re-check at the start of every session: Lean 4.35.0 at the path in
`ops/lean-toolchain-receipt-second-machine.json` (re-provisioned 2026-10-29 after the reboot; archive hash
`c0c6f34f…77c2` matched; it can vanish again), the shared Cargo target under
`PRIMORDIAL_CARGO_TARGET_DIR` (rebuilds from the registry in about a minute), Homebrew rustc 1.99.1,
Python 3.11.17 and the 3.15.1 `.venv`. The full-suite command is the one recorded in `language/VALIDATION.md`
for 2026-10-27 (`PYTHONPATH=language python -m unittest discover -s language/tests -v` with the two
environment variables set).

Next, after the suite: commit and push to the branch only (no `main` merge, no PR; public-path grep first);
revalidate the five round-3 repairs when the account limit allows; repair round 3 for docs and simplicity;
put the owner decision inputs listed in `language/plan.md` to the owner. No live provider trial, no paid
API, no public release.
