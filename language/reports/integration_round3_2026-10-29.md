# Integration of night-session round 3 (Claude, 2026-10-29)

Round 3 (workflow `wf_56175e4b-7be`, 2026-10-29 about 07:00–14:16 local, 13 agents, none lost to the account
limit) did two things on top of commit `510e7db`: five independent read-only revalidators judged the round-3
repairs that round 2 had left unvalidated (`boundary_r1`, `durable_policy_r1`, `compile_hardening_r1`,
`licensing_closeout_r1`, and the integrator-reconstructed `tooling_hardening_r1` repair 3), and one
implementation lane, `native_perf_r1`, optimized the native runtime under the frozen protocol
(`ops/evaluation-protocol.md` rev 1) through one iteration and three repair rounds, each judged by a
`bench_scrutiny_r2` validator. Its agents never commit; this receipt records what the integrator did to the
working tree before the commit and what the full suite said.

## Verdicts the round produced

| Lane / gate | Verdict | Report |
|---|---|---|
| 16 MiB host-input boundary (owner decision) | PASS | `validation/boundary_revalidation_r3/report.md` |
| VAL-C-BENCH (boundary lane's view, before the perf lane) | FAIL, honest; identities stale a fourth time (closed below) | same |
| VAL-F-MIGRATION, VAL-F-LOCK, VAL-E-REPLAY | PASS, PASS, PASS | `validation/durable_policy_revalidation_r3/report.md` |
| VAL-F-REPRO (D11), VAL-F-DIAGNOSTICS, VAL-C-IR-VALIDATION (D12), COMPILE-NOTICES-DEFAULT | PASS ×4; new D13 (closed by perf repair 1) | `validation/compile_hardening_revalidation_r3/report.md` |
| VAL-F-LICENSE | PASS; new low defect C | `validation/licensing_closeout_revalidation_r3/report.md` |
| VAL-F-TRACE, VAL-D-CONTRACTS | PASS, PASS; lows B3, B4, O3 | `validation/tooling_hardening_revalidation_r3/report.md` |
| VAL-C-BENCH after `native_perf_r1` repair 3 | FAIL by owner decision only: compute geomean 4.149x [4.110, 4.193] vs the unratified 1.25x; identities current 39/39 | `validation/bench_scrutiny_r2_iter1_revalidation_r3/report.md` |
| VAL-C-PARITY, VAL-F-REPRO on the optimized tree | PASS, PASS; new medium N5 open | same |

The five round-2 lanes had spent their three repair rounds, so their round-3 verdicts are final for this
branch. The performance loop stopped after iteration 1 because N5 (`native_src/src/lock.rs` makes no
module-set or per-module hash statement although the embedded IR carries every module's source) was still open
after the third repair; the script does not start a new optimization iteration on top of an open correctness
defect. Compute geomean moved 13.396x → 4.047x → 4.121x → 4.149x; kernel 173.7x → 26.06x; durable 2.93x → 2.287x.

## What the integrator changed

1. **Two repair-2 test logs scrubbed** (`reports/native_perf_r1_iter1_repair_2/tests/lane-list-py3.15.log`,
   `groupA-py3.11.log`): 17 occurrences of the home directory replaced with `~`, as the repair-2 receipt's
   Left Undone asked.
2. **Regenerable benchmark inputs ignored.** Three new protocol runs under
   `reports/native_perf_r1_iter1{,_repair_1,_repair_3}/protocol-run/inputs/` (11 MB each, seed 26026) are
   gitignored with an `inputs.sha256` manifest beside each; the manifests are byte-identical to the round-2
   ones (`reports/boundary_r1_repair_3/protocol-run/inputs.sha256`), so the inputs did not change across
   rounds. The `report.json` files with every sample are kept.
3. **Disk.** Free space had fallen to 3.4 GiB (the licensing validator's 16 GiB probe emptied it once during
   the round; validators retained their failed `E_NATIVE_SPACE` attempts). Before the suites the integrator
   deleted only Cargo `target` build directories inside finished lanes' `/private/tmp/<lane>/` scratch
   (about 3.3 GB, all regenerable; the evidence hashes live in the repo), raising free space to 6.7 GiB.
4. **Shared records** (`VALIDATION.md`, `REMEMBRANCE.md`, root `BUGS_AND_ITERATIONS.md`, `plan.md`,
   `ops/STATUS.md`, `ops/RESUME.md`) received the dated round-3 sections merged from the validator reports
   and every receipt's "Shared record snippets", with the receipts' claims corrected where a validator
   disagreed (repair 2's "republished" claim was false, N0; the "binary carries no module sources" limit is
   false, N5).
5. **No product or test file edited by the integrator.** Unlike round 2, no cross-lane test leftover existed:
   the first full suite on each interpreter was green.

## Interpreter note

The project `.venv` was created from Homebrew `python@3.15` 3.15.1 (`pyvenv.cfg`), but `.venv/bin/python`
resolves through `/opt/homebrew/opt/python@3.15` to the Cellar's current 3.15.2, so a Homebrew upgrade since
round 2 moved the interpreter without any change to the venv. Round-2 records say 3.15.1; round 3 ran on
3.15.2. Python 3.11.17 is the pinned `~/.local/bin/python3.11` as before.

## Full suite (integrator, Rust and Lean present, serial runs)

| Interpreter | Command | Result | Log |
|---|---|---|---|
| Python 3.11.17 | `PRIMORDIAL_CARGO_TARGET_DIR=… PRIMORDIAL_LEAN=… PYTHONPATH=language python3.11 -m unittest discover -s language/tests -v` | 382 tests, 381 passed, 1 skipped (`test_provider_live`, needs `PRIMORDIAL_LIVE_TRIAL`), 0 failures, 262 s | `reports/integration_round3_2026-10-29/suite-py3.11.17.log` |
| Python 3.15.2 (`.venv`) | same command | 382 tests, 381 passed, 1 skipped (same live test), 0 failures, 268 s | `reports/integration_round3_2026-10-29/suite-py3.15.2.log` |

Discovered test count rose from 362 (round 2) to 382: the twenty new tests are `tests/test_native_perf.py`
(parity, nesting bounds, budget diagnostics, lock-entry parity, host-option grammar). Runs were serial on
2026-10-29 after the round's agents had finished, with Homebrew cargo 1.99.1 and the pinned Lean 4.35.0
present; no `native_src` or emitter file changed after the published `benchmarks/report.json`
(`find -newer` empty per `bench_scrutiny_r2_iter1_revalidation_r3`), so the published identities match the
committed tree.

## Still open after this integration

N5 (medium) and the lows listed in `VALIDATION.md` "Open defects after round 3"; docs and simplicity repair
round 3 (pending since round 2); the owner-decision inputs (`plan.md`); VAL-E-LIVE and VAL-X-EVAL excluded.
The Mac mini ledger was unreachable from this machine; the round's ledger rows are queued in
`~/.claude/data/ledger-pending.jsonl`, not recorded.
