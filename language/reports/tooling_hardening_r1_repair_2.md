# Receipt: lane `tooling_hardening_r1`, repair round 2

Repair agent Claude, 2026-10-27, branch `claude/primordial-language-continue`, checkout
`~/Documents/primordial` (second machine). Input: `validation/tooling_hardening_revalidation_r1/report.md`
(VAL-D-CONTRACTS PASS, VAL-F-TRACE PASS, one low product defect B1) and
`reports/tooling_hardening_r1_repair_1.md`, both read as claims. Every observation below was executed in
this session; the validator's probe (`probes/trace_probe.py` section A3) was read and each tamper was
re-done here with a script of my own. No commit, no push, no full suite, no live or paid call, no
`PRIMORDIAL_LIVE_TRIAL`, no Rust build, no change to `design/editor/diagnostic-codes.json` (no new code is
emitted; `E_JOURNAL` is reused). Interpreters `~/.local/bin/python3.11` (3.11.17) and `.venv/bin/python`
(3.15.1); `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`;
`PYTHONPATH=language` from the repository root. Scratch `/private/tmp/tooling_hardening_r1_repair_2/`
(left). Disk free 10 GiB. No earlier attempt of this round had written anything (`tooling_hardening_r1_repair_2.md`
did not exist; `/private/tmp/tooling_hardening_r1_repair_2/` did not exist).

# Summary

B1 is a product defect, not a validator fixture error, and it is fixed at root cause on both interpreters.
Repair round 1 wrote "`NOT NULL` columns are refused by SQLite itself and need no check"; that is true of
`NULL` and false of a BLOB, which SQLite's TEXT affinity stores in any column. The repair replaces the
column-by-column check over nullable key columns with one rule applied to every column `trace` reads, in
both schemas: text, or `E_JOURNAL "Malformed <row>: <column> is not text"` before anything is parsed,
printed, hashed or sorted. Siblings the validator did not list are covered by the same rule and were
reproduced first: `artifacts.body` as a BLOB (both schemas; `describe_artifact` raised `AttributeError`),
legacy `outbox.text`, `runs.adapter`, `runs.version` (tracebacks), a nullable `g_children.id` holding `NULL`
(traced as `null`), and a BLOB that happens to hold valid JSON in a receipt column (parsed as if text). One
regression test with 13 `E_JOURNAL` cases and 2 artifact-verdict cases was added to `tests/test_trace.py`;
the lane's two test files pass on 3.11 and 3.15; the repair note in `design/trace.md` corrects round 1's
statement.

# Reproduced

`reports/tooling_hardening_r1_repair_2/repro.py <python> <label>` builds its own stores through the real CLI
(`lock`, then `run apps/inventory.prm --lock … --run-id add-1` twice) and the library (an offline adapter:
runs `lost` with a lost receipt and `probe` complete), copies the schema-1 seed fixture
(`tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite`), tampers a fresh copy per case with the
validator's `X'..'` literals, and runs `trace` in both views. Before any change
(`repro-before-py311.log`, `repro-before-py315.log`; identical outcomes on both interpreters, 19 tracebacks each):

| Case (tamper on a copy) | JSON view before | Text view before |
|---|---|---|
| **B1** `g_events.op = X'6465726976'` (first event of `add-1`) | `TypeError: Object of type bytes is not JSON serializable`, exit 1 | `TypeError: unsupported format string passed to bytes.__format__`, exit 1 |
| **B1** `g_events.input_hash = X'00'` | same `TypeError` traceback | traced, exit 0 |
| **B1** inserted `g_outbox` row with `text = X'00'` | `AttributeError: 'bytes' object has no attribute 'encode'` | same |
| **B1** inserted `g_children` row with `source = X'00'` | `TypeError: '<' not supported between instances of 'bytes' and 'str'` | same |
| **B1** inserted `g_children` row with `state = X'00'` | JSON serialization `TypeError` | traced, exit 0 |
| **B1** inserted `g_children` row with `id = X'00'` | JSON serialization `TypeError` | traced, exit 0 |
| sibling: inserted `g_children` row with `id = NULL` | traced, `complete`, exit 0 | traced |
| sibling: `artifacts.body = X'00'` for an artifact an outbox row of the run references (general) | `AttributeError … 'encode'` | same |
| sibling: `g_events.result = X'7b7d'` (a BLOB holding `{}`) | traced, `complete` (the BLOB was parsed as JSON) | traced |
| sibling (legacy): inserted `outbox` row with `text = X'00'` | `AttributeError … 'encode'` | same |
| sibling (legacy): `runs.adapter = X'00'`; `runs.version = X'00'` | JSON serialization `TypeError` ×2 | same ×2 |
| sibling (legacy): `artifacts.body = X'00'` | `AttributeError … 'encode'` | same |
| control: `g_events.address = X'00ff'` | `E_JOURNAL "Malformed general receipt: address is not text"` | same |
| control: `g_events.result = X'ff'`; legacy `steps.result = X'ff'` (invalid UTF-8) | `E_JOURNAL "Malformed general receipt at <address>"`; `E_JOURNAL "Malformed step receipt 0"` | same |
| control: untampered `add-1` / `remembrance` | `complete` / `paused`, exit 0 | — |

The validator's description is exact, including the two sites that traceback only in the JSON view. Not a
fixture error: the stores were built by the shipped CLI and library, the tamper is one `UPDATE`/`INSERT`.

# Fixed

## B1 and siblings — `language/primordial/trace.py`

- New helper `require_text(what, rows, columns, nullable=())`, placed after `load_json`: for every row and
  column, a value that is not `str` (and not a `None` in a column named `nullable`) raises
  `Diagnostic('E_JOURNAL', 'Malformed <what>: <column> is not text')`. Its docstring states why: TEXT
  affinity coerces numbers but keeps a BLOB, `NOT NULL` refuses only `NULL`, composite-key columns may be
  `NULL`.
- `trace_general`: all seven tables are read first, then checked, then parsed. Checked columns: `g_runs`
  `identity`, `result` (`result` nullable: the runtime leaves it `NULL` until `finish`); `g_events`
  `address`, `op`, `input_hash`, `result`; `g_intents` `address`, `identity`; `g_provider_receipts`
  `address`, `body`; `g_reconciliations` `receipt_id`, `address`, `evidence`; `g_outbox` `address`,
  `artifact`, `text`; `g_children` `id`, `source`, `state` (row name `child`). The identity/result
  `load_json` calls moved below the check so a BLOB identity is refused as "not text" rather than parsed.
  The round-1 comment ("`NOT NULL` columns … need no check") is replaced.
- `trace_legacy`: the same helper over `runs` `source_hash`/`version`/`adapter` (row name `run`), `steps`
  `result` (`step receipt`), `outbox` `artifact`/`text` (`outbox entry`). `effects.state` is left to its
  `CHECK(state IN ('pending','complete'))`, which refuses a BLOB; the repro records that refusal
  (`CHECK constraint failed`) rather than assuming it.
- `describe_artifact`: a `body` that is not `str` returns `{'id', 'integrity': 'not-text', 'bytes': len}`
  beside the existing `missing`/`invalid-json`/`invalid-envelope`/`hash-mismatch`/`ok` verdicts; the trace
  completes, as it does for a missing artifact, because the artifact is not a row of the run. The text
  view prints `integrity=not-text  bytes=1  sources=0` through the existing line.

Two deliberate consequences, both stated in `design/trace.md`: a `NULL` `g_children.id` is now `E_JOURNAL`
like the other key columns (it was traced as `null`), and a BLOB holding valid JSON in `identity`/`result`/
`body`/`evidence` is `… is not text` instead of being parsed; the invalid-UTF-8 BLOB controls therefore
change message from `Malformed general receipt at <address>` / `Malformed step receipt 0` to the
column-naming `… result is not text` (same code, same exit, both views). No accepted behaviour of an
untampered store changed: the untampered controls and all 23 pre-existing lane tests pass unchanged.

After the change (`repro-after-py311.log`, `repro-after-py315.log`; identical on both interpreters, 0
tracebacks): every B1 site and every sibling listed above is `E_JOURNAL` with the row and column named, in
both views, exit 1, empty stderr in the JSON view; the two `artifacts.body` cases trace with exit 0 and
report `['ok', 'ok', 'not-text']` / `['not-text', 'ok']`; the controls stay `E_JOURNAL`; untampered stores
`complete` / `paused`. The first after-run on 3.11 died in my script's own summary line (`KeyError:
'traceback'` on the `observation` record, after every product case had printed its result); that log is
retained as `repro-after-py311-attempt1-script-bug.log`, the script was patched and both interpreters rerun.

## Test — `language/tests/test_trace.py`

`test_blob_text_columns_are_e_journal_not_tracebacks`, after the round-1 `NULL` test: 13 tamper cases
(the six validator sites in the validator's order, then `g_children.id NULL`, `g_events.result = X'7b7d'`,
`g_runs.identity = X'7b7d'`, legacy `outbox.text`, `runs.adapter`, `runs.version`, `steps.result = X'7b7d'`)
each asserting, in both views, exit 1, no `Traceback`, `E_JOURNAL` and the exact message (JSON: empty stderr
and `diagnostic.code`/`message`; text: both strings in stderr), plus two artifact cases (general store with
an inserted BLOB artifact referenced by an inserted outbox row; legacy store with one of its two artifacts
turned into a BLOB) asserting exactly one `not-text` verdict with `bytes: 1`, every other artifact `ok`,
exit 0 with empty stderr in the text view and the `integrity=not-text  bytes=1` line. Every tamper asserts
`rowcount >= 1`. The fixture stores are copied per case and `assert_unchanged()` closes the test. No
existing assertion was changed or weakened.

## Design — `language/design/trace.md`

New section "Repair note (2026-10-27, after `validation/tooling_hardening_revalidation_r1`, repair round 2)"
stating the corrected rule, the full column list per schema, the two deliberate consequences and the new
`not-text` verdict. Round 1's note is left as written (history), its wrong sentence corrected by the new note.

# Not fixed and why

- `test_applications.py`'s two CLI minting tests (`E_LOCK_REQUIRED`): not this lane's file, pre-existing,
  recorded by lane `durable_policy_r1`; not re-run here (not touched by this change).
- Validator observations O1–O4 of the revalidation report and its §2.2 wrong-expectation check: "no product
  change" per the validator; untouched.
- `effects.state` (legacy) is not passed through `require_text`: its CHECK constraint refuses a BLOB, as the
  repro recorded on both interpreters. If the constraint were ever dropped the column would need the check.
- The `git diff --stat` of the three edited files (106 / 149 / 310 lines) is cumulative with repair round 1's
  uncommitted edits to the same files; this round added the helper (~12 lines), the two check blocks (~16),
  the artifact branch (~4), one test (~70) and one design section (~30).

# Files Changed

Product: `language/primordial/trace.py` (`require_text`; `trace_general` read-then-check order and column
list; `trace_legacy` checks; `describe_artifact` `not-text`). Tests: `language/tests/test_trace.py` (+1 test).
Design: `language/design/trace.md` (+1 section). Evidence (new): `language/reports/tooling_hardening_r1_repair_2.md`
(this file), `language/reports/tooling_hardening_r1_repair_2/` (`repro.py`, `repro-before-py3{11,15}.log`,
`repro-after-py3{11,15}.log`, `repro-after-py311-attempt1-script-bug.log`, `test-trace-tooling-py3{11,15}.log`,
`test-registry-spdx-py311.log`). Not changed: `design/editor/diagnostic-codes.json`, any shared record, any
other lane's file, the validator's directory.

# Verification

All commands from `~/Documents/primordial` with `PYTHONPATH=language` and
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`; the unittest commands from
`~/Documents/primordial/language`.

| Command | Result |
|---|---|
| `~/.local/bin/python3.11 language/reports/tooling_hardening_r1_repair_2/repro.py ~/.local/bin/python3.11 before-py311` | 19 tracebacks: 9 at the six B1 sites (both views where the validator said so), 10 at the siblings; controls `E_JOURNAL`; `repro-before-py311.log` |
| `.venv/bin/python language/reports/tooling_hardening_r1_repair_2/repro.py ~/Documents/primordial/.venv/bin/python before-py315` | identical 19 tracebacks; `repro-before-py315.log` |
| same two commands with labels `after-py311` / `after-py315` (after one script fix, see above) | 0 tracebacks; every B1 site and sibling `E_JOURNAL "Malformed <row>: <column> is not text"` in both views; artifact BLOB → `not-text`; `effects.state` BLOB refused by CHECK; untampered `complete`/`paused`; `repro-after-py3{11,15}.log` |
| `~/.local/bin/python3.11 -m unittest tests.test_trace tests.test_tooling_hardening -v` | **24 passed**, 5.6 s (19 trace + 5 tooling; the new test among them); `test-trace-tooling-py311.log` |
| `../.venv/bin/python -m unittest tests.test_trace tests.test_tooling_hardening -v` | **24 passed**, 9.7 s; `test-trace-tooling-py315.log` |
| `~/.local/bin/python3.11 -m unittest tests.test_editor.DiagnosticTests.test_every_code_the_python_package_raises_is_registered tests.test_spdx_headers -v` | **7 passed** (no new code; `repro.py` carries its SPDX header); `test-registry-spdx-py311.log` |

Not run: the full suite (integrator), `test_contracts`/`test_interop`/`test_providers`/`test_applications`
(no file they cover changed), any live provider, VAL-E-LIVE, VAL-X-EVAL, any Rust build. The new test was
not run against the pre-fix product; the before-logs show the identical tampers raising, which is the
evidence that the test's cases bite.

# Shared record snippets

For `VALIDATION.md` (under the night-session entry, after the `tooling_hardening_revalidation_r1` row):

> ### Repair round 2 of `tooling_hardening_r1` (Claude) — receipt `reports/tooling_hardening_r1_repair_2.md`
>
> | Finding | Observed before (3.11 and 3.15) | After (both) |
> |---|---|---|
> | B1 BLOB in `g_events.op`/`input_hash`, `g_outbox.text`, `g_children.id`/`source`/`state` | `TypeError`/`AttributeError` traceback (JSON view; text view for `op`, `text`, `source`) | `E_JOURNAL "Malformed <general receipt|outbox entry|child>: <column> is not text"`, both views |
> | siblings: `artifacts.body` BLOB (both schemas); legacy `outbox.text`, `runs.adapter`/`version` BLOB; `g_children.id NULL`; valid-JSON BLOB in `result`/`identity` | `AttributeError`/`TypeError` traceback; traced; parsed as text | artifact `integrity: not-text` (trace completes); `E_JOURNAL … is not text` |
> | Lane tests 3.11 / 3.15 | — | `test_trace` 19/19, `test_tooling_hardening` 5/5; registry + SPDX 7/7 |
>
> Rule now: every column `trace` reads is text or `E_JOURNAL`, before anything is built; one helper, both schemas.

For `BUGS_AND_ITERATIONS.md`:

> - Trace (repair 2 after `tooling_hardening_revalidation_r1`): round 1 said `NOT NULL` columns need no
>   text check; SQLite stores a BLOB in them. `require_text` now covers every read column in both schemas
>   (`E_JOURNAL … is not text`); an artifact body that is a BLOB is the verdict `not-text`. Receipt
>   `reports/tooling_hardening_r1_repair_2.md`.

For `REMEMBRANCE.md`:

> The second repair of the trace lane fixed the sentence the first one wrote. "Refused by SQLite itself"
> was true for the value the author had in mind and false for the one the validator reached for: a
> constraint that names `NULL` says nothing about a BLOB, and a check written for the columns one
> argument left nullable stops exactly at that argument's edge. The fix is a smaller sentence applied
> everywhere: every column the trace reads is text, or the row is malformed.

For `ops/STATUS.md` / `ops/RESUME.md`:

> `tooling_hardening_r1` repair 2 (Claude): B1 of `tooling_hardening_revalidation_r1` fixed at root cause
> in `trace.py` (one text check over every read column, both schemas; `not-text` artifact verdict), +1 test
> in `test_trace.py`, design note; lane tests 24/24 on 3.11 and 3.15. Not committed; integrator runs the
> full suite.
