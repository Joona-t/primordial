# Full-language execution status

> **Historical archive note (superseded 2026-12-26):** This file preserves the October 2026 internal development handoff. On 2026-12-26, the owner publicly released `Joona-t/primordial` (`v1.4.0`) under GNU AGPL-3.0 (`LICENSE`) + Commercial Dual License (`COMMERCIAL_LICENSE.md`). See the root `README.md` for current release status.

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

Latest state on the second machine (branch `claude/primordial-language-continue`): see the 2026-10-29 round 3
section at the end of this file; the text below is the 2026-10-26 Zenith checkpoint and is kept as history.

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

## 2026-10-27 — Night session on the second machine (Claude)

Orchestration handoff, not a completion claim. Nothing below is committed at the time of
writing; the integrator's full-suite runs on Python 3.11 and 3.15 were still pending.

Implemented and self-tested tonight: VAL-F-TRACE (`language/reports/trace_r1.md`: `primordial
trace` reads one run `mode=ro`, derives complete/paused/uncertain/error, hides bodies and
redacts receipts by default, maps addresses to source only on closure-hash match); VAL-F-LICENSE
packaging inputs (`language/reports/licensing_r1.md`, `language/LICENSE-PROPOSAL.md`; notice
bundle complete on this host, 116 crates); VAL-C-BENCH harness and first run
(`language/reports/benchmarks_r1.md`).

Independent validation and repairs, final verdicts per the revalidation reports under
`language/validation/`: VAL-F-PACKAGE PASS; VAL-F-REPRO **FAIL** (new D6: environment
`RUSTFLAGS` silently defeats `--remap-path-prefix` while the receipt still reports `path_remap`;
low D5: `--backup` at the store's `-journal` name); VAL-F-LOCK PASS; VAL-F-MIGRATION PASS;
VAL-C-NATIVE PASS; VAL-C-PARITY PASS (F1 closed by `native_repair_1`); VAL-C-IR-VALIDATION PASS
(F2 open: `E_IR_*` codes unregistered); VAL-D-PURE PASS; VAL-D-AUTHORITY PASS; VAL-D-CONTRACTS
PASS with new medium D3 (translator refuses true obligations with unused binders, Lean
`unusedVariables` under `warningAsError`); VAL-F-TRACE PASS after `trace_repair_1` (three low
leftovers); VAL-F-LICENSE PASS after `licensing_repair_1` (one low: `copy_supplied` path
confinement); VAL-C-BENCH **FAIL**, honest (100k cases blocked by the 1 MiB host input limit;
published report stale from run 1; three lows); VAL-F-DOCS not passed in `docs_r1`, eight doc
defects repaired by `docs_repair_1` without a second independent first-use trial.

Measured: native CPU geometric mean 8.645x [8.578, 8.709] the Rust baseline on compute cases,
2.901x on durable cases (`benchmarks_r1`); kernel-to-kernel compute ratio 162.6 under the repaired
harness (`benchmarks_revalidation_r1`). Owner: "Keep 1.25x, report FAIL honestly."

Environment: the pinned Lean 4.35.0 vanished from `/private/tmp` after a host reboot at about
02:14 and was re-provisioned from the receipted source (archive hash
`c0c6f34f35ba1dcc5c4a5fd106fefab9eb5e8469712624dd2c868d51b63177c2`) before the proofs
revalidation. Still a temporary location.

Owner decisions taken tonight (`ops/decisions/owner-decisions-2026-10-27.md`), NOT yet
implemented: VAL-E-LIVE and VAL-X-EVAL "Not tonight" (excluded, open); host input limit "Raise
to 16 MiB in both engines"; store semantics "Yes, enforce it"; durable runs "Require --lock for
new identities"; copyright line "Copyright 2026 Joona Tyrninoksa" confirmed; contribution terms
inbound = outbound with DCO 1.1 sign-off, no CLA; SPDX headers "Yes, add them"; notice bundle on
compile "Yes, by default"; "Keep pushing to my branch" (no `main` merge, no PR); "Up to three
repair rounds per lane". No public release, no paid API.

Still excluded or elsewhere: Zenith runtime bookkeeping and the attention items above belong to
the other machine. Next: integrator full suite, implement the decisions, fix D6/D5/D3/F2, rerun
and publish the benchmark protocol, fresh-context VAL-F-DOCS trial, then commit to
`claude/primordial-language-continue`.

## 2026-10-29 — Night session round 2: owner decisions implemented, validated and repaired (Claude)

Integration record for work done 2026-10-27, 03:00–13:00 (workflow `wf_f19fd481-62a`: six implementation
lanes, seven independent validators, repair and revalidation rounds). Not a completion claim; nothing is
committed at the time of writing. The eleven owner decisions in `ops/decisions/owner-decisions-2026-10-27.md`
are implemented. Final validated state of each gate is its second revalidation; round-3 repairs for five
lanes exist but no revalidation ran (the agents died on the account's model limit); repair 3 for docs and
simplicity never ran; the tooling repair-3 receipt was reconstructed by the integrator from the agent's
evidence (`language/reports/tooling_hardening_r1_repair_3.md`).

| Gate | State (source) | Round-3 repair |
|---|---|---|
| Owner 16 MiB host input boundary | **PASS**, both engines (`boundary_revalidation_r2`) | host-JSON parsing parity, unvalidated |
| VAL-C-BENCH | **FAIL**, honest: 13.575x compute geomean vs unratified 1.25x; identities stale a third time (`boundary_revalidation_r2`) | republished at 13.40x, taken last; unvalidated |
| VAL-F-REPRO | **FAIL** on D11 incremental compilation; D6/D7/D8/D10 closed (`compile_hardening_revalidation_r2`) | D11, D12 claimed closed; unvalidated |
| VAL-F-DIAGNOSTICS | PASS, 154 codes, 0 unregistered | — |
| VAL-C-IR-VALIDATION | PASS (low D12) | D12 claimed closed; unvalidated |
| COMPILE-NOTICES-DEFAULT (owner item 4) | PASS, `--no-notices` wired | — |
| VAL-F-MIGRATION (owner semantics decision) | PASS, three engines (`durable_policy_revalidation_r2`) | W1, M1 claimed closed; unvalidated |
| VAL-F-LOCK (owner `--lock` decision) | PASS, both engines | — |
| VAL-E-REPLAY | PASS, 108/108 rejections leave no file | `--timeout` text; unvalidated |
| VAL-F-LICENSE (owner items 1–3) | PASS (`licensing_closeout_revalidation_r2`); partial bundle dir open by owner policy | defect B claimed closed; unvalidated |
| VAL-F-DOCS | PASS at revalidation 2 after FAIL at `docs_r2` and revalidation 1; eight lows open | never ran in the round; done 2026-10-29 after round 3 (see below) |
| VAL-X-SIMPLICITY | PASS at revalidations 1 and 2 after FAIL at `simplicity_r1`; P1, P2 open | never ran in the round; done 2026-10-29 after round 3 (see below) |
| VAL-D-CONTRACTS | PASS, D3 closed (`tooling_hardening_revalidation_r2`) | — |
| VAL-F-TRACE | PASS, B1 closed; B2 low | B2 per evidence; receipt by integrator; unvalidated |
| VAL-C-PARITY | round-1 record stands (`native_revalidation_r1`); no round-2 claim | — |
| VAL-E-LIVE, VAL-X-EVAL | excluded, "Not tonight" | — |

Red in the integrator's first 3.11 run: `test_general_core.test_depth_bound_reached_before_host_stack`
(nested=True; 400-deep fixture against `MAX_NESTING=256`) and both `test_native_transport_integration` tests
(`E_LOCK_REQUIRED`); both fixed at integration, see `reports/integration_round2_2026-10-29.md`. Stray
`language/primordial/__main__.py.orig` removed.

Full suite (integrator, 2026-10-29, Python 3.11 and 3.15, Rust and re-provisioned Lean present):

| Interpreter | Command | Result | Log |
|---|---|---|---|
| Python 3.15.1 (`.venv`) | `PRIMORDIAL_CARGO_TARGET_DIR=… PRIMORDIAL_LEAN=… PYTHONPATH=language python -m unittest discover -s language/tests -v` | 362 tests, 361 passed, 1 skipped (`test_provider_live`, needs `PRIMORDIAL_LIVE_TRIAL`), 0 failures, 286 s | `language/reports/integration_round2_2026-10-29/suite-py3.15.1.log` |
| Python 3.11.17 | same command | 362 tests, 361 passed, 1 skipped (same live test), 0 failures, 254 s | `language/reports/integration_round2_2026-10-29/suite-py3.11.17.log` |

Discovered test count rose from 281 (round 1) to 362. Runs were serial, Rust (Homebrew cargo 1.99.1) and the
re-provisioned Lean 4.35.0 present, on 2026-10-29 after the two test fixes recorded in
`language/reports/integration_round2_2026-10-29.md`.

Environment: the machine rebooted 2026-10-28 and wiped `/private/tmp` (Lean, shared Cargo target, all lane
scratch). Lean 4.35.0 re-provisioned 2026-10-29 from the pinned URL; archive hash `c0c6f34f…77c2` matches
`ops/lean-toolchain-receipt-second-machine.json`. Still a temporary location. Zenith runtime bookkeeping and
the attention items above remain on the other machine. Details: `language/VALIDATION.md`,
`BUGS_AND_ITERATIONS.md`, `language/plan.md` (next steps), `ops/RESUME.md` (how to pick up).

## 2026-10-29 — Night session round 3 (Claude)

Integration record for work done 2026-10-29, about 07:00–14:16 (workflow `wf_56175e4b-7be`: five read-only
revalidators on committed HEAD `510e7db`, then one implementation lane `native_perf_r1` iteration 1 with one
validator and three revalidated repairs; 13 agents, all completed). Not a completion claim; nothing is committed at
the time of writing. The five round-2 lanes had spent their three repair rounds, so their round-3 verdicts are
final for this branch. The optimization loop stopped after iteration 1 because a product defect (N5) remained open
after the third repair. Interpreters: Python 3.11.17 and Python 3.15.2 (`.venv`, Homebrew python@3.15 upgraded from
3.15.1 since round 2).

| Gate | State now (source) |
|---|---|
| Owner 16 MiB host input boundary | **PASS**, both engines, final (`boundary_revalidation_r3`); two new host-JSON lows (309–4300-digit integers, `-0`) |
| VAL-C-BENCH | **FAIL**, honest by owner decision: compute geomean **4.149x [4.110, 4.193]** vs the unratified 1.25x (13.396x at HEAD `510e7db`; kernel 173.7x → 26.06x; durable 2.93x → 2.287x); identities current 39/39, two fresh roots equal the pins (`bench_scrutiny_r2_iter1_revalidation_r3`); the HEAD report's stale identities (fourth occurrence, `boundary_revalidation_r3`) closed by the perf lane's republish |
| VAL-F-REPRO | **PASS**, final: D11 closed (`compile_hardening_revalidation_r3`); re-confirmed on the optimized tree (four binaries, wheel `40baaec9…`, sdist `543e949f…` identical across roots) |
| VAL-F-DIAGNOSTICS | PASS, final: 154 codes, 0 unregistered |
| VAL-C-IR-VALIDATION | PASS, final: D12 closed; D13 found and closed by `native_perf_r1` repair 1 (`bench_scrutiny_r2_iter1_revalidation_r1`); low: 129-deep type argument reports `E_PARSE` |
| COMPILE-NOTICES-DEFAULT (owner item 4) | PASS, final |
| VAL-F-MIGRATION (owner semantics decision) | PASS, final: M1 closed (`durable_policy_revalidation_r3`) |
| VAL-F-LOCK (owner `--lock` decision) | PASS, final; lows H1, L1 |
| VAL-E-REPLAY | PASS, final: W1 and `--timeout` text closed |
| VAL-F-LICENSE (owner items 1–3) | PASS, final: B closed (`licensing_closeout_revalidation_r3`); low C (extra keys under `ref`, 3.15 disk-filling amplification); partial bundle dir open by owner policy |
| VAL-F-TRACE | PASS, final: B2 closed, integrator-reconstructed receipt equals the committed diff (`tooling_hardening_revalidation_r3`); lows B3, B4, O3 |
| VAL-D-CONTRACTS | PASS, final |
| VAL-C-PARITY | **PASS** on the optimized tree (`bench_scrutiny_r2_iter1_revalidation_r3`) after FAIL at `bench_scrutiny_r2_iter1` (P1, P2, closed by repair 1); N5 (medium) found and **closed the same day** after the round's commit: `lock.rs` now makes the module-hash and module-set statements from the embedded sources; the records' "binary carries no module sources" limit was false and is corrected; republished last (compute geomean **4.197x [4.144, 4.246]** (repair 3: 4.149x [4.110, 4.193]; the intervals overlap and the only runtime change is one sha256 of each module's embedded source per `--lock` process start), kernel 26.12x [25.69, 26.54], durable 2.258x [2.223, 2.288]; 30/30 valid, 0 failed, 818 samples; identity agrees across the checkout and two fresh roots with fresh targets, runtime sources `8a6d503e…`; 17:04–17:12 local on 2026-10-29, load 2.95 → 3.13; `benchmarks/report.*` byte-identical to `reports/n5_lock_repair_2026-10-29/protocol-run/`; no `native_src`, backend, grammar or harness file newer than the publish), not independently validated |
| VAL-F-DOCS, VAL-X-SIMPLICITY | PASS at round-2 revalidation 2; repair round 3 done 2026-10-29 after the round-3 commit (eight docs lows closed and pinned by the new `tests/test_docs.py`; P1 closed in `formatter.py`; P2 found already closed by the native lane's `lock.rs`, recorded with evidence; `language/reports/docs_simplicity_repair_3_2026-10-29.md`), not independently validated; the lanes' three repair rounds are spent, a fresh-context rerun is the owner's call |
| VAL-E-LIVE, VAL-X-EVAL | excluded, "Not tonight" |

Open product defects after round 3: no medium (N5 in `native_src/src/lock.rs` closed 2026-10-29 after the commit) and no itemised lows (the nine — boundary 2,
durable 2, compile 1, licensing 1, tooling 3 — closed 2026-10-29 the same evening, `VALIDATION.md` "The nine lows closed after the
round", not independently validated; the docs lane's eight lows and the simplicity lane's P1/P2 closed the same evening in repair
round 3, `VALIDATION.md` "Docs and simplicity repair round 3", not independently validated); still open: the perf lane's lows left undone by repair 3 (double faults,
argparse's own refusals, `E_HOST_IO` OS text, text-mode format, `bytes = 2^70` message) and the carried
owner-decision items (`diagnostic.source`, `E_HOST_IO` OS strings, partial notice bundle, process-start
floor of about 1.1 ms from linked TLS frameworks, durable `committed_output` O(n²) shared with the reference).
Itemised with files and fixes in `language/VALIDATION.md` (round-3 "Open defects") and `BUGS_AND_ITERATIONS.md`.
Proposal, not built: a check failing when any native source is newer than `benchmarks/report.json` (stale
identities five times across rounds 2–3).

Environment incidents: the licensing validator's 16 GiB probe filled the disk (free 0.86–1.3 GiB around
10:16–10:25); the compile and durable validators lost test and probe runs to `E_NATIVE_SPACE`, kept them as failed
attempts and reran. The `.venv` interpreter is 3.15.2 where the round-2 records say 3.15.1 (`suite-py3.15.1.log`).
The Mac mini ledger was unreachable; rows queued in `~/.claude/data/ledger-pending.jsonl`. Every benchmark run was
on a shared, loaded machine (2.1–7.3).

Full suite (integrator, 2026-10-29, round 3, Python 3.11.17 and 3.15.2, Rust and Lean present):

| Interpreter | Command | Result | Log |
|---|---|---|---|
| Python 3.11.17 | `PRIMORDIAL_CARGO_TARGET_DIR=… PRIMORDIAL_LEAN=… PYTHONPATH=language python3.11 -m unittest discover -s language/tests -v` | 382 tests, 381 passed, 1 skipped (`test_provider_live`, needs `PRIMORDIAL_LIVE_TRIAL`), 0 failures, 262 s | `reports/integration_round3_2026-10-29/suite-py3.11.17.log` |
| Python 3.15.2 (`.venv`) | same command | 382 tests, 381 passed, 1 skipped (same live test), 0 failures, 268 s | `reports/integration_round3_2026-10-29/suite-py3.15.2.log` |

Serial runs on 2026-10-29 after the round's agents finished, Rust (Homebrew cargo 1.99.1) and the pinned Lean 4.35.0 present; the first run on each interpreter was green (no cross-lane leftovers this round). The 20 new tests are `tests/test_native_perf.py`. Receipt: `reports/integration_round3_2026-10-29.md`.

Integration receipt: `language/reports/integration_round3_2026-10-29.md`. Details: `language/VALIDATION.md`,
`BUGS_AND_ITERATIONS.md`, `language/plan.md` (next steps), `ops/RESUME.md` (how to pick up). Zenith runtime
bookkeeping and the attention items above remain on the other machine.


## 2026-10-31 — Round 4, phase A (owner launch; one workflow, six agents)

VAL-F-DOCS and VAL-X-SIMPLICITY revalidation r3: **PASS** (`language/validation/docs_revalidation_r3`,
`simplicity_revalidation_r3`); four docs lows and Q1 recorded as open, not repaired (repair rounds spent). The
stale-identity guard is built and enforced in the suite (`tests/test_benchmark_identity.py`; `run.py` records the emitter's
sha256). S13 lock corpus built (22 checks, 82 document runs on both engines); F1 (reference traceback on a non-string lock
`entry`) closed by the integrator; F2, F3 open and held by `expectedFailure` rows. Performance iteration 2 item 1 (pooled
list buffers) applied and republished last: compute geomean **4.038x [4.012, 4.064]** (from 4.197x), kernel 24.16x, durable
2.282x; identities agree; `benchmarks/report.*` byte-identical to `reports/arena_r1/protocol-run/`. The machine was not
quiet (loads 2.6–6.9); the quiet-machine item stays open. Receipt: `language/reports/round4_phase_a_2026-10-31.md`.
Not independently validated except the two validator lanes. Phase B (owner decisions in `language/plan.md`) not started.
Full suites: 430 tests on 3.11.17 and 3.15.2, 427 passed, 1 skipped, 2 expected failures, 0 failures. Ledger still queued (`~/.claude/data/ledger-pending.jsonl`).

Phase B decision sheet written 2026-10-31 (`ops/decisions/owner-decisions-2026-10-31.md`): 24 items with evidence,
options, cost and a default each; nothing implemented, awaiting the owner's annotations.

## 2026-10-31 — Goal reset and VAL-E-LIVE (owner authorisation)

Owner goal reset recorded in `ops/decisions/owner-decisions-2026-10-31.md` (order: live gate, quiet benchmark, VAL-X-EVAL,
preprint; lows recorded not fixed until step 1 has a verdict; 1.25x parked). Step 1 done: **VAL-E-LIVE PASS** on attempt 1
(`language/reports/live_gate_r1.md`): 23/23 assertions, two real Claude CLI calls (2.1.308, first-party subscription), 7.9 s,
no further calls on restart or replay; self-run, not independently validated. Next: step 2, one protocol benchmark run with
load under 1.5 throughout (the machine is at 4–12 with Blender running), published last; then step 3's frozen protocol.

Step 2 done 2026-10-31: quiet protocol run published last (`language/reports/quiet_bench_r1.md`): compute geomean 4.152x
[4.134, 4.170], kernel 23.67x, durable 2.271x, 30/30 valid, load 1.15 at start (the run's own builds raise it after); VAL-C-BENCH
still FAIL, 1.25x parked. F3 closed on the same republish. Step 3 protocol frozen 2026-11-01 (`language/design/eval-protocol.md`,
DBOS chosen, five tasks, shim-injected crash and fault, four measures, decisions in §0 at the owner's delegation). Harness and fifteen implementations frozen the same day (`language/eval/`); offline:
Y 5/5, D 5/5, P 0/5 under the protocol's fault and kill, P 5/5 without them. Amendment 1: a `derive` intent without a receipt is
never retried, so P is stuck after a kill during a call or a provider fault. Owner chose retry-at-restart 2026-11-04; implemented in the reference
runtime with holder liveness and budgeted attempts; VAL-E-LIVE r2 PASS; offline P 5/5, Y 5/5, D 5/5; native binary keeps the old rule
until its next republish (C5). Live VAL-X-EVAL run done 2026-11-04 (`reports/eval_r1.md`): 45/45, all four primary measures zero on
every arm; P fewer tokens and lines, two restarts per run. Step 3 done; step 4 draft 1 written (`language/paper/preprint-draft-2026-11-04.md`). Evening RSI pass: fault-window matrix on
both engines, C5 native retry ported and republished last from a quiet host (`reports/quiet_bench_r2.md`, 4.111x compute, 30/30
valid), B1 implemented on both engines (typed model calls; eval arm T offline 5/5; live run of T waits for the owner); benchmark
republish declared pending (no quiet host while the desktop app is open); B2 step 1 built on both engines (in-process provider-fault re-issue; VAL-E-LIVE r3 PASS live); typed calls with a per-call JSON schema on both engines (VAL-E-LIVE r4 PASS live); the bounds are host budgets on both CLIs (B2 step 2); the program-declared form is not planned.
Night of 2026-11-04 → 05 (`design/rsi-2026-11-04.md` passes 4–5): three fresh-context review passes over the retry and typed-call
code found nine engine divergences and one design flaw by one method (scripted sequences through one shim, journals compared row
by row), all fixed on both engines; that method is now `tests/test_typed_conformance.py` (1,035 generated cases, one oracle, both
engines, with and without detached calls). Detached model calls (`--detached-calls`, `design/detached-calls.md`) landed on both
engines: a worker that outlives the program commits the call's response row, so a kill with calls in flight loses nothing; offline
eval arm W: T6 work lost 4 → 0 (amendment 8). Two further reads of the detached-call code (passes 4 and 5) found and
fixed five findings and a file leak on both engines; both external fault windows are pinned in detached mode; preprint draft 3
has §7d. Quiet republish r3 is published (4.137x compute, 30/30 valid). The live attempt (T6 in P and W; T) failed on an expired CLI
session and surfaced a relative-store defect in detached calls, fixed on both engines; open for the owner: log the CLI in, rerun
the live runs (commands in ops/RESUME.md).
