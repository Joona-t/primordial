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
| VAL-F-DOCS | PASS at revalidation 2 after FAIL at `docs_r2` and revalidation 1; eight lows open | never ran |
| VAL-X-SIMPLICITY | PASS at revalidations 1 and 2 after FAIL at `simplicity_r1`; P1, P2 open | never ran |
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
