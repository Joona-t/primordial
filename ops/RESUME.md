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

## 2026-10-29 — Night session round 3 (Claude): what a resuming agent must know

Branch `claude/primordial-language-continue`; the working tree holds round 3 of the night session on top of HEAD
`510e7db`, uncommitted at the time of writing (the integrator commits after the full suite; receipt
`language/reports/integration_round3_2026-10-29.md`). Read, in order: `language/VALIDATION.md` round-3 section
(final verdicts, verdict history, the perf lane's receipts, open defects, contradictions), `BUGS_AND_ITERATIONS.md`
round-3 section (each item closed / open with its file), `language/plan.md` round-3 "Next".

Which documents are the truth: for the five round-2 lanes the final independent verdict is now
`language/validation/<lane>_revalidation_r3/report.md` (boundary, durable_policy, compile_hardening,
licensing_closeout, tooling_hardening), all on committed HEAD `510e7db`. For the native optimization the chain is
`language/reports/native_perf_r1_iter1.md`, `_repair_1.md`, `_repair_2.md` (completed as repair-3 addenda; its
own text announced a republish that did not happen), `_repair_3.md`, judged by
`language/validation/bench_scrutiny_r2_iter1/` and `bench_scrutiny_r2_iter1_revalidation_r1..r3/`; the last word
is `_revalidation_r3`. Every performance claim in the receipts is validated by those reports except where a report
says otherwise (N5). Three repair rounds are spent for the five round-2 lanes and for `native_perf_r1` iteration 1:
no further repair round for any of them under the owner's rule; N5 and the lows are open on the branch.

State of the gates: PASS and final for the 16 MiB boundary, VAL-F-REPRO (D11 closed at last),
VAL-F-DIAGNOSTICS, VAL-C-IR-VALIDATION, COMPILE-NOTICES-DEFAULT, VAL-F-MIGRATION, VAL-F-LOCK, VAL-E-REPLAY,
VAL-F-LICENSE, VAL-F-TRACE, VAL-D-CONTRACTS; VAL-C-PARITY PASS on the optimized tree with N5 (medium) open;
VAL-F-DOCS and VAL-X-SIMPLICITY PASS from round 2, their repair round 3 still pending; VAL-C-BENCH FAIL by owner
decision at 4.149x [4.110, 4.193] compute geomean (13.396x at HEAD) with identities current; VAL-E-LIVE and
VAL-X-EVAL excluded (`PRIMORDIAL_LIVE_TRIAL` unset; never set it).

What the perf lane changed and what it means for you: the native runtime and emitter were optimized without
touching a language rule. Addresses are rendered only for hosts (`execution::Frame`); `Val` is the `Value` enum
with inline scalars and `Arc` heap data; `Span.module` is a `Cow`; operators are `BinOp`/`UnOp` enums;
`Control::Error` is boxed; `codec::canonical` writes one buffer; journal statements are cached. The "Shared Rust
ABI" sentences in `design/native.md` (`Val = Arc<Value>`, `path: &str`, `execution::address`) are superseded by
`design/native-performance.md`. `compile` now embeds the entry path relative to the package root into the
generated main and records `entry_path` in its receipt: a binary built through the library differs from the CLI
build of the same program unless `compile_program` receives `entry_path`, and `--root <parent>` gives another
binary (by design, the receipt says why). `lock.rs` makes the reference's `E_LOCK_ENTRY` statement and the static
module-entry statements, but still no module-set or module-hash statement (N5). One host-option grammar lives in
`language/primordial/host_options.py` (strips exactly Rust's `White_Space`); `budget_from_args` judges
`--timeout` → `--max-output-bytes` → `--max-calls`.

The rule that bit five times: **any edit under `language/primordial/native_src/` or to `native_backend.py` (the
emitter) re-stales `language/benchmarks/report.*`**, because the published report pins the binaries, generated
sources and `runtime_sources_sha256` the tree builds. Rerun
`PYTHONPATH=. python3.11 benchmarks/run.py --out <evidence>/protocol-run --scratch /private/tmp/<lane>/protocol-scratch
--fresh-root-targets --publish benchmarks` from `language/` as the **last** step before commit, after the last
native edit, and check `find language/primordial/native_src language/primordial/native_backend.py -newer
language/benchmarks/report.json` is empty. A proposed guard that fails on that condition is in
`language/plan.md`, not built. The lock rule (`E_LOCK_REQUIRED` for a new durable identity on both engines) and
the nesting bounds (source 256, type 128, runtime value 128; the native codegen bound now equals the checker's)
still hold; every new test that mints a durable identity through a CLI creates a lock first.

Where things live: evidence under `language/reports/native_perf_r1_iter1*/` (profiles, measurements, protocol
runs, repro before/after) and `language/validation/<lane>/` (probes, results, logs); scratch under
`/private/tmp/<lane>/` (compile about 2.4 GB, each bench validator 1.5–2.3 GiB, licensing 489 MB, boundary 326 MB,
durable 150 MB, tooling 15 MB, perf lane under `/private/tmp/native_perf_r1*/`) vanishes at the next reboot. The
shared Cargo target is `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`; Lean 4.35.0
at the path in `ops/lean-toolchain-receipt-second-machine.json` (it can vanish again; re-provision from the
receipt, never mock it).

Hazards: validators share one disk. The licensing validator's 16 GiB probe left 0.86–1.3 GiB free for about ten
minutes and two other lanes' runs (compile, durable) failed on the product's 1 GiB reserve (`E_NATIVE_SPACE`); if you run
validators concurrently, budget scratch or serialize the disk-heavy ones. The ledger on the Mac mini did not
resolve from this machine; rows are queued in `~/.claude/data/ledger-pending.jsonl` and must be flushed on next
contact ("queued, not recorded"). The machine was never quiet during a benchmark run (loads 2.1–7.3 this round).

Environment to re-check at the start of every session: Python 3.11.17 (`~/.local/bin/python3.11`) and the `.venv`,
which is now **Python 3.15.2** (Homebrew python@3.15 upgraded from 3.15.1 since round 2: `pyvenv.cfg` still says
3.15.1, `.venv/bin/python` resolves through `/opt/homebrew/opt/python@3.15` to the current Cellar); Homebrew rustc
1.99.1; Lean; the shared Cargo target (rebuilds from the registry in about a minute). The full-suite command is
`PRIMORDIAL_CARGO_TARGET_DIR=… PRIMORDIAL_LEAN=… PYTHONPATH=language python -m unittest discover -s language/tests -v`.

N5 and the two design sentences were closed on 2026-10-29 after the round-3 commit, with the republish last (compute geomean **4.197x [4.144, 4.246]** (repair 3: 4.149x [4.110, 4.193]; the intervals overlap and the only runtime change is one sha256 of each module's embedded source per `--lock` process start), kernel 26.12x [25.69, 26.54], durable 2.258x [2.223, 2.288]; 30/30 valid, 0 failed, 818 samples; identity agrees across the checkout and two fresh roots with fresh targets, runtime sources `8a6d503e…`; 17:04–17:12 local on 2026-10-29, load 2.95 → 3.13; `benchmarks/report.*` byte-identical to `reports/n5_lock_repair_2026-10-29/protocol-run/`; no `native_src`, backend, grammar or harness file newer than the publish;
`VALIDATION.md` "N5 closed after the round"). The nine itemised lows were closed the same evening (390 tests on Python 3.11.17 (264 s) and 3.15.2 (277 s), 389 passed, 1 skipped (`test_provider_live`), 0 failures on both; the five new tests are in `test_input_boundary`, `test_compile_hardening`, `test_trace` (3); logs `reports/lows_repair_2026-10-29/suite-py3.11.17.log`, `suite-py3.15.2.log`; `VALIDATION.md`). Docs and simplicity repair round 3 followed the same evening (eight docs lows in README, SPEC-v1,
apps/README, `design/lockfile.md`, pinned by the new `tests/test_docs.py`; P1 in `formatter.py`; P2 already closed by
`lock.rs`, recorded; `reports/docs_simplicity_repair_3_2026-10-29.md`; 399 tests on 3.11.17 and 3.15.2, 398 passed, 1 skipped, 0 failures; not independently validated; no
`native_src` change). Round 4 phase A (2026-10-31, owner launch, one workflow): docs and simplicity revalidation r3 both PASS; the
stale-identity guard is in the suite (`tests/test_benchmark_identity.py`, content-based, `run.py` records the emitter
hash); the S13 lock corpus exists (`tests/test_lock_corpus.py`, 22-check list in `design/lockfile.md`; F1 closed, F2/F3
held as expected failures); pooled list buffers landed and were republished last (compute geomean 4.038x [4.012,
4.064] from 4.197x, runtime sources `5f69e2e4…`); `reports/round4_phase_a_2026-10-31.md`. Next: phase B, the owner
decision inputs in `language/plan.md` (argparse surfaces, `committed_output`, process-start floor, the round-4 lows
listed there), then performance iteration 2 item 2 (the emitter's per-literal allocation) and a quiet-machine run. No live provider trial, no paid API, no `main` merge, no PR, no public release.

Phase B decision sheet written 2026-10-31: `ops/decisions/owner-decisions-2026-10-31.md`, with the owner's goal reset of the same
day recorded in it (order of work: live gate, quiet benchmark, VAL-X-EVAL comparison, preprint; lows recorded not fixed until
step 1 has a verdict; 1.25x parked). VAL-E-LIVE and VAL-X-EVAL are no longer excluded; `PRIMORDIAL_LIVE_TRIAL=1` is set only
for the owner-authorised live gate runs, local `claude` subprocess only, no paid API.

## 2026-10-31 — Goal reset, step 1 done: what a resuming agent must know

1. The owner's goal and order of work are in `ops/decisions/owner-decisions-2026-10-31.md` (goal reset paragraph and quoted
   answers). Follow that order: (2) quiet benchmark (load < 1.5 for the whole run, logged before and after, published last;
   F3 and the `lock.rs` Q1 comment ride on that republish), (3) VAL-X-EVAL with a protocol written and frozen first, (4) preprint.
2. VAL-E-LIVE passed on 2026-10-31 (`language/reports/live_gate_r1.md`, evidence `live-trials/evidence/run-003/`). It is
   self-run; independent validation is open. `PRIMORDIAL_LIVE_TRIAL=1` is set only for owner-authorised live runs.
3. Lows are recorded in VALIDATION.md, not repaired, unless they block steps 2–3. The owner's decided defaults (sheet items
   A1, C1–C3, D1–D4, E6 and the rest) are implemented in the order the reset gives, not before step 2 needs them.
4. The shared Cargo target under `/private/tmp` was damaged by another process on 2026-10-31 (VALIDATION.md environment note);
   E6 moves toolchains to `~/.primordial/toolchains`. Until then, check `cargo build` of the checker before trusting a red suite.

Step 2 done (2026-10-31, `language/reports/quiet_bench_r1.md`): the published benchmark is now the quiet-start run (4.152x compute,
23.67x kernel, 2.271x durable); any later `native_src` or emitter edit re-stales it (`tests/test_benchmark_identity.py` says so).
Step 3 draft written 2026-10-31: `language/design/eval-protocol.md` (DBOS over Temporal, reasons in §2; five tasks in §3 marked
`[owner]` for swapping; one PATH shim injects the crash at call k and the fault at call j in every arm, §4; measures §5; pins §9).
Frozen 2026-11-01 at the owner's delegation ("you annotate"): §0 lists the seven decisions (tasks as drafted; plain Python =
hand-rolled checkpoints; same author and same model; all arms sequential; pins filled; expectations pre-registered in §11).
The freeze commit's hash is the one titled "VAL-X-EVAL protocol frozen". Changes from here are amendments only. Built the same day:
`language/eval/` (shim, supervisor, measure, endstate, tasks, runner, five tasks × three arms, `FROZEN.md`, `requirements.lock`,
`AUTHORING.md`, offline test `tests/test_eval_harness.py`). Finding before any live run (protocol amendment 1): a Primordial run
killed during a model call, or whose provider call fails, is permanently `E_EFFECT_UNCERTAIN` on restart (`general_runtime.py:331-332,
350-351`), so the P arm is 0/5 offline under §4 while Y and D are 5/5; P is 5/5 with neither event. Owner chose the retry 2026-11-04 and it is in:
`_derive` re-issues a receipt-less intent once its holder (pid + host token in the intent) is gone, attempts count against `--max-calls`,
a live holder's call is never duplicated, foreign stays at-most-once. VAL-E-LIVE r2 PASS on attempt 2 (`reports/live_gate_r2.md`; attempt
1 was the harness's one-call budget). Offline eval: P 5/5, Y 5/5, D 5/5. The compiled binary keeps the old rule until its next republish
(VALIDATION.md pinned difference; decision sheet C5). Live VAL-X-EVAL run 2026-11-04 (owner: "Run live now"): `reports/eval_r1.md`,
evidence `language/eval/evidence/run-001/`; 45/45 completed, zero duplicates, zero work lost, zero recovery tokens on every arm;
P two restarts per run, 22 % fewer tokens (adapter's isolated cwd, not durability), fewest lines; amendment 3 aligned the T5 check and
added shim start rows. RSI pass 2026-11-04 (`language/design/rsi-2026-11-04.md`, research and plan, awaiting annotation): the model is 94 % of a Primordial
run's wall time, so the path forward is semantics, not speed: B3 one conformance corpus and fault-window matrix for both engines (the
instrument that would have found amendment 1 in round 1), B1 typed model results `derive<T>` validated and receipted at the boundary, B2
retry as a declared effect property with in-process retry. RSI build (evening 2026-11-04, owner: "you decide everything"): B3's instrument exists on both engines (`tests/test_fault_windows.py`,
`tests/test_fault_windows_native.py`, `design/fault-windows.md`): 37 rows on the reference, 33/37 on the binary with the four C5 rows
listed as `DIVERGENCE`; the port deletes that set and republishes last. New open question from the matrix: a child model call's provider
fault is terminal (B2). B1 **implemented on the reference engine** the second evening window (typed model calls `derive_i64`/`derive_bool`/`derive_choice`,
`tests/test_typed_derive.py`, eval arm T offline 5/5, protocol amendment 4) **and ported to the binary the same night**
(`tests/test_typed_derive_native.py`, matrix 49/49 both engines). The benchmark republish is **declared pending**
(`benchmarks/PENDING_REPUBLISH.json`; the desktop app alone keeps the mini's load above 1.5, so no quiet host while a session is
open): run the republish command in the declaration when the mini is idle, then commit the publish.
B2 step 1 landed the same night on both engines (in-process provider-fault re-issue; P takes one restart per run offline;
amendment 6). T6 fan-out task added offline (amendment 7). VAL-E-LIVE r3 PASS (`reports/live_gate_r3.md`): the in-process provider-fault
re-issue live; attempt 1 caught a marker/budget off-by-one, fixed on both engines. B2 step 2: bounds are host budgets
(`--max-provider-faults`, `--max-invalid-answers`); `design/fault-windows.json` is the matrix snapshot both engines are held to. Typed calls now pass `--json-schema` to the
CLI per call on both engines (B1 provider-side half); VAL-E-LIVE r4 PASS (`reports/live_gate_r4.md`): the typed call live with the schema. A live run of arm T or T6 is new spend and waits for the owner. B1 note: `language/design/typed-derive-research.md`; B2:
`design/retry-policy-research.md`. C5 done the same evening: the binary retries at restart, matrix 37/37 on both engines, republished
last from a quiet host (`reports/quiet_bench_r2.md`, 30/30 valid on attempt 2; attempt 1 caught a quadratic budget check). **Step 4 draft 1 written** (`language/paper/preprint-draft-2026-11-04.md`): abstract, question, system, method, the three
measurements, five findings, limits, related systems (marked where unverified), future work, appendices. Next is the owner's read
and annotations; then B3/B1/B2 per their decisions. (Earlier text of this paragraph: step 3 done; step 4 was the preprint draft (a systems paper: question, system, measurements, limits;
validator reports as the appendix), `language/reports/` or `language/paper/` [owner's call on location]; sources: VALIDATION.md,
live_gate_r1/r2, quiet_bench_r1, eval_r1, the protocol and its amendments, native-performance.md.


## Open for the owner after the night of 2026-11-04 (consolidated)

1. **Republish when the mini is idle:** `language/benchmarks/quiet_publish.sh reports/quiet_bench_r3` from `language/` (the Claude
   desktop app alone keeps the load above 1.5; the declaration `benchmarks/PENDING_REPUBLISH.json` is cleared by the publish). Then
   commit the publish and a `reports/quiet_bench_r3.md` receipt.
2. **Live runs that are new spend:** eval arm T (typed Primordial, T1/T3/T5) and task T6 (fan-out) have run offline only; a live run is
   about 100 real calls for T over three replications, about 40 for T6.
3. **B1 beyond enumerations and integers:** the program's own records and unions as typed shapes (`design/typed-derive-research.md`
   §6, first question). Not started.
4. **Independent validation** of everything since round 3 (steps 1–3, the retry, typed calls, B2) needs validator lanes, which need
   the multi-agent ask in the owner's own message.

## Added 2026-11-05 (early): detached calls

- `--detached-calls` is on both engines (`language/design/detached-calls.md`), reviewed (pass 4) and fixed; the `after_response`
  window is pinned in detached mode on both; still open: the other fault-window rows with the option on.
- Live run of arm W (T6 live has never run; new spend, owner's call): `python -m eval.run_eval --mode live --tasks T6 --arms P,W`.

## Added 2026-11-05 (afternoon): the live attempt failed on the CLI login

- `claude auth status` reports `loggedIn: false` (the OAuth session expired mid-attempt). Log the CLI in, then rerun:
  `PRIMORDIAL_LIVE_TRIAL=1 PYTHONPATH=language python3.11 -m eval.run_eval --mode live --tasks T6 --arms P,W --evidence language/eval/evidence/run-004`
  and `... --tasks T1,T2,T3,T4,T5 --arms T --evidence language/eval/evidence/run-005`. Arm W's own defect (relative store path)
  is fixed; run-002/run-003 are the failed attempt's evidence.
- The quiet republish waiter was started at 14:39Z (`language/reports/quiet_bench_r3/attempt-2`, up to 12 h, needs four
  consecutive 30 s samples under load 1.5; the desktop app alone keeps the load near 2).
