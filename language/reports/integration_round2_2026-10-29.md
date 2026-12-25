# Integration of night-session round 2 (Claude, 2026-10-29)

Round 2 (workflow `wf_f19fd481-62a`, 2026-10-27 03:00–13:00 local) implemented the eleven owner decisions of
`ops/decisions/owner-decisions-2026-10-27.md` and the open validator defects in six lanes, validated them with
seven independent validators, and ran repair/revalidation rounds. Its agents never commit; this receipt records
what the integrator did to the working tree before the commit and what the full suite said.

## What the integrator changed

1. **Two cross-lane test leftovers fixed.** Every lane recorded these two failures as "another lane's file" and
   none fixed them (see `reports/boundary_r1_repair_1.md` §Left Undone, `reports/durable_policy_r1.md` item 4,
   `reports/compile_hardening_r1_repair_3.md`, `reports/simplicity_repair_1.md`):
   - `tests/test_native_transport_integration.py`: both tests minted new durable identities without a lock, so
     the reference and the compiled binary now answer `E_LOCK_REQUIRED` (owner decision "Require --lock for new
     identities"). A `lock()` helper writes `primordial.lock` through the real CLI (with `--foreign-registry`
     where the program declares `foreign.call`) and both runs pass `--lock`. No assertion weakened; the resume
     still works through the same lock.
   - `tests/test_general_core.py::test_depth_bound_reached_before_host_stack (nested=True)`: the fixture nested
     400 parenthesised additions; the parser's new explicit `MAX_NESTING=256` (lane `compile_hardening_r1`,
     item 4) refuses it with `E_LIMIT "Source nesting exceeds 256"` before the evaluator is reached. Each
     `1+(` costs two parser levels, so the fixture now nests 100 (about 200 levels), still far deeper than
     any shipped program, and the test's purpose — the host recursion bound scales with the program — holds.
   Both files ran green on Python 3.11.17 and 3.15.1 before the full suites below.
2. **`reports/tooling_hardening_r1_repair_3.md` reconstructed** from the agent's evidence directory; the agent
   died on the model limit before writing it. It says so in its first paragraph.
3. **Stray `primordial/__main__.py.orig`** (a `patch` backup equal to HEAD plus the SPDX line) removed.
4. **Regenerable benchmark inputs ignored.** Four protocol runs under `reports/boundary_r1*/protocol-run/inputs/`
   (11 MB each, identical across runs, seed 26026) are gitignored with a `inputs.sha256` manifest beside each;
   the `report.json` files with every sample are kept.
5. **Lean 4.35.0 re-provisioned** after the 2026-10-28 reboot wiped `/private/tmp`, from the pinned URL;
   archive SHA-256 `c0c6f34f…77c2` equals `ops/lean-toolchain-receipt-second-machine.json`.
6. **Shared records** (`VALIDATION.md`, `REMEMBRANCE.md`, root `BUGS_AND_ITERATIONS.md`, `plan.md`,
   `ops/STATUS.md`, `ops/RESUME.md`) received the dated round-2 sections merged from every receipt's
   "Shared record snippets".

## What the round left unvalidated

Repair round 3 ran for `boundary_r1`, `compile_hardening_r1`, `durable_policy_r1` and `licensing_closeout_r1`
(receipts `reports/<lane>_repair_3.md`), but every round-3 revalidator died on the model limit; `repair3:docs`
and `repair3:simplicity` never ran; `repair3:tooling_hardening_r1` is the reconstructed receipt above. The last
independent verdict of each lane is therefore its `validation/<lane>_revalidation_r2/report.md` (docs:
`validation/docs_revalidation_r2/`). Live gates VAL-E-LIVE and VAL-X-EVAL remain excluded by the owner.

## Full suite (integrator, Rust and Lean present, serial runs)

First run on Python 3.11.17, before the two test fixes: 362 tests, 10 failures and 1 error, all of them the two
tests named above (`suite-py3.11-before-fixes.log`). After the fixes:

| Interpreter | Command | Result | Log |
|---|---|---|---|
| Python 3.15.1 (`.venv`) | `PRIMORDIAL_CARGO_TARGET_DIR=… PRIMORDIAL_LEAN=… PYTHONPATH=language python -m unittest discover -s language/tests -v` | 362 tests, 361 passed, 1 skipped (`test_provider_live`, needs `PRIMORDIAL_LIVE_TRIAL`), 0 failures, 286 s | `reports/integration_round2_2026-10-29/suite-py3.15.1.log` |
| Python 3.11.17 | same command | 362 tests, 361 passed, 1 skipped (same live test), 0 failures, 254 s | `reports/integration_round2_2026-10-29/suite-py3.11.17.log` |

Discovered test count rose from 281 (round 1) to 362. Runs were serial, Rust (Homebrew cargo 1.99.1) and the
re-provisioned Lean 4.35.0 present, on 2026-10-29 after the two test fixes recorded in
`reports/integration_round2_2026-10-29.md`.
