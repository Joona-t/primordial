# tooling_hardening_r1 — repair round 3 (receipt reconstructed by the integrator)

Written 2026-10-29 by Claude (integrator), not by the repair agent. The round-3 repair agent for lane
`tooling_hardening_r1` edited the product and tests and recorded its evidence under
`reports/tooling_hardening_r1_repair_3/`, then died on the account's model limit before writing this receipt.
Everything below is read from the files it left; nothing here was rerun by the integrator except the full
suite recorded in `VALIDATION.md` for 2026-10-29. Treat the agent's claims as claims: no revalidation ran
after this repair (the round-3 revalidators died on the same limit).

## Summary

Target: defect B2 of `validation/tooling_hardening_revalidation_r2/report.md` — legacy-schema columns outside
round 2's text rule still raised Python tracebacks in `primordial trace` (`steps.step` / `effects.step` /
`outbox.step` holding text, REAL or BLOB; `effects.state` written past its CHECK with
`PRAGMA ignore_check_constraints=ON`). The agent's own design note is `design/trace.md`, section
"Repair note (2026-10-27, after `validation/tooling_hardening_revalidation_r2`, repair round 3)".

## Reproduced (agent evidence)

`reports/tooling_hardening_r1_repair_3/repro.py` copies the schema-1 seed fixture, applies one tamper per case
and traces it in three views (`--json`, text, `--json --source`) through the real CLI. Before the change:
`repro-before-py311.log` and `repro-before-py315.log` end with `TRACEBACKS 11 of 30 tampered views`.

## Fixed (agent evidence)

- `primordial/trace.py`: new `require_step(what, rows)` beside `require_text` — a legacy step column must be a
  non-negative `int`, else `E_JOURNAL "Malformed <step receipt|effect|outbox entry>: step is not a non-negative
  integer"`; `effects.state` is checked as text and as one of `pending`/`complete`
  (`E_JOURNAL "Malformed effect: state is not pending or complete"`). No new diagnostic code.
- `tests/test_trace.py`: `test_legacy_step_columns_and_effect_state_are_e_journal_not_tracebacks`
  (10 tampers × 3 views plus the recorded `IntegrityError` for the un-bypassed CHECK).
- `design/trace.md`: the round-3 repair note; round 2's sentence about the CHECK constraint qualified in place.

After the change: `repro-after-py311.log` and `repro-after-py315.log` end with `TRACEBACKS 0 of 30 tampered views`.

## Verification (agent logs, not rerun here)

| Log | Last lines |
|---|---|
| `new-test-against-prefix-product-py311.log` | the new test run against the pre-fix product: `FAILED (failures=10)` (the test is red where it should be) |
| `test-trace-tooling-py311.log` | `Ran 25 tests` (test_trace + test_tooling_hardening), `OK` |
| `test-trace-tooling-py315.log` | `Ran 25 tests`, `OK` |
| `test-registry-spdx-py311.log` | `Ran 7 tests`, `OK` |

File timestamps agree with this account: `repro-before-*` 12:31, `trace.py` 12:32, `test_trace.py` 12:33,
`repro-after-*` 12:33, test logs 12:33–12:34 on 2026-10-27.

## Not fixed / left undone

- No revalidation of this repair exists; VAL-F-TRACE's last independent verdict is
  `validation/tooling_hardening_revalidation_r2/report.md` (PASS with B2 open).
- Whether the agent intended further changes after 12:34 is unknown; the diff of `trace.py` against the
  round-2 state was not separated from round 2's own edits by the integrator.

## Shared record snippets

- VALIDATION: VAL-F-TRACE PASS at revalidation r2; round-3 repair for B2 applied but unvalidated (this receipt).
- BUGS: B2 (legacy INTEGER step columns and `effects.state` past CHECK traceback in `trace`) — repaired per agent
  evidence, status: unvalidated.
