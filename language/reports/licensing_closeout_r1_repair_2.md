# Repair receipt: lane `licensing_closeout_r1`, repair round 2

Agent: Claude (repair lane `licensing_closeout_r1_repair_2`), 2026-10-27 night session, second machine
(macOS arm64; Python 3.11.17 at `~/.local/bin/python3.11` and 3.15.1 at `.venv/bin/python`; Homebrew
rustc/cargo 1.99.1; shared Cargo target `/private/tmp/primordial-native-readiness/target`). Branch
`claude/primordial-language-continue`, working tree with every lane's uncommitted edits. Nothing
committed, no git state touched. Input: `validation/licensing_closeout_revalidation_r1/report.md`,
defect A (its only product defect), and `reports/licensing_closeout_r1_repair_1.md`. No earlier
round-2 receipt existed when this lane started. Scratch left at `/private/tmp/licensing_closeout_r1_repair_2/`;
the probe script and every log named below are also copied to `reports/licensing_closeout_r1_repair_2/`
(`/private/tmp` does not survive a reboot). `~` is the home directory.

## Summary

The one assigned defect reproduced on both interpreters and was fixed at its root cause in
`notices.py`, without changing any existing assertion, oracle or contract: six shapes were added to the
existing malformed-record test. No new diagnostic code (`E_PACKAGE_INPUT` is registered), no new
syntax, no new ambient authority, no new field in the record format.

| # | Validator defect | Root cause | Fix |
|---|---|---|---|
| A | rust-std `SOURCE.json` with `limits` an int or `null` ends in a Python traceback at the CLI (`for limit in stdlib['limits']: TypeError`) instead of `E_PACKAGE_INPUT` | round 1's `validate_resource_record` checked the fields the *copier* reads (`repository`, `ref.{kind,name,commit}`, `files[*]`) and not the fields the *bundle writer* reads after the copy: `limits` (iterated into caveats and rendered as `'**Limit:** ' + limit`), `notes` (serialized), `ref.matches_cargo_vcs_info` (truth-tested into a caveat) | `validate_resource_record` now also requires, when present, `limits` and `notes` to be lists of strings and `ref.matches_cargo_vcs_info` to be a boolean; same `E_PACKAGE_INPUT "Notice resource record is malformed (<what>): <dir>/SOURCE.json"` |

The defect was not a validator fixture error: I reproduced it with my own tampered copy before
reading the validator's probe output in detail, and again with the validator's own `cli_malformed.sh`.

## Reproduced

Before any change, with `limits_cli.sh before` (a copy of `language/primordial/` under
`/private/tmp/licensing_closeout_r1_repair_2/work-before/pkg`, one record field patched per case,
`cd work-before && PYTHONPATH=.../pkg <python> -m primordial notices --output .../bundle-<py>-<case> --json`;
log `before.log`), on Python 3.11 and 3.15 alike:

| Case | Observed before the fix |
|---|---|
| baseline (untampered copy) | exit 0, `"status": "complete"`, 116 packages, stderr 0 bytes |
| `std-limits-int` (`limits: 5`) | exit 1, **empty stdout**, stderr 1147/1098 bytes ending `TypeError: 'int' object is not iterable`; bundle directory left |
| `std-limits-null` (`limits: null`) | exit 1, empty stdout, traceback `TypeError: 'NoneType' object is not iterable` |
| `std-limits-item-int` (`limits: [7]`, my extension) | exit 1, empty stdout, traceback `TypeError: can only concatenate str (not "int") to str` (from `render_markdown`, one step after the validator's shape) |
| `std-notes-int`, `std-notes-item-null`, `crate-notes-str` | exit 0, `complete`: wrong type silently accepted into the summary |
| `crate-vcs-str` (`ref.matches_cargo_vcs_info: "no"`) | exit 0, `complete`: a string truth-tested where a boolean decides a caveat |

The same two validator cases through the validator's own probe are in
`validation/licensing_closeout_revalidation_r1/evidence/cli-malformed-py31*.log` (read as a claim; my
`before.log` is the evidence for this session).

## Fixed

### `language/primordial/notices.py` — `validate_resource_record`

Appended after the `files` loop (the earlier checks and their messages are unchanged):

- `limits` and `notes`: skipped when absent (the crate records carry no `limits`; `.get(..., [])`
  defaults stay as they were); otherwise must be a `list` (`"limits is not a list"`) whose every
  element is a `str` (`"notes[1] is not a string"`).
- `ref.matches_cargo_vcs_info`: skipped when absent; otherwise must be a `bool`
  (`"ref.matches_cargo_vcs_info is not a boolean"`). Before, `"no"` was truthy and suppressed the
  caveat the field exists to raise; `test_tampered_record_paths_are_confined_to_the_bundle` and the
  shipped records (`true` / `false`) are unaffected.
- Docstring extended to say that the bundle writer's fields are validated here too. The function is
  called from `supplied_resource`, so both `collect_package` (crate records) and `stdlib_notice`
  (rust-std record) refuse before any byte is copied; `__main__` already turns a `Diagnostic` into
  the JSON error line with exit 1.

### `language/tests/test_distribution.py` — `test_malformed_records_are_refused_as_package_input`

Six shapes added to the existing case list (each applied to the crate record via `collect_package`
and to the rust-std record via `stdlib_notice`, so 19 shapes × 2 = 38 cases; the final
`assertEqual(2 * len(cases), index)` and "nothing written under the bundle root" assertions are
unchanged):

| Shape | Expected message fragment |
|---|---|
| `limits: 5` | `limits is not a list` |
| `limits: null` | `limits is not a list` |
| `limits: [7]` | `limits[0] is not a string` |
| `notes: 5` | `notes is not a list` |
| `notes: ["kept", null]` | `notes[1] is not a string` |
| `ref.matches_cargo_vcs_info: "no"` | `ref.matches_cargo_vcs_info is not a boolean` |

Docstring records the revalidation finding. No existing shape, message or assertion was altered.

### `language/design/licensing.md`

Dated "Repair round 2" section appended (root cause, rule, what stays allowed, what is still open).

## Not fixed and why

- **Partial bundle directory after a refusal** (`bundle dir exists: yes` in every refused case of
  `after.log`): the owner-policy item carried since `licensing_closeout_scrutiny_r1` defect 4; not
  assigned, not changed.
- **`ENAMETOOLONG` at function level on 3.11**: the validator's `fresh_attack.py` still lists four
  `OSError [Errno 63]` cases on 3.11 (`*-path-too-long`, `*-path-name-too-long`) from `Path.is_file()`,
  and on 3.15 reads them as a hash mismatch; the CLI maps the 3.11 case to `E_HOST_IO`. The validator
  recorded this as observation 1–2 (interpreter-dependent, not a defect); unchanged by this repair
  and not assigned.
- **`SOURCE.json` extra keys** (`bytes`, `fetched_utc`, `tag_object`, unknown keys) remain unvalidated:
  nothing reads them, so a wrong type there is inert; validating fields nobody reads would be a
  schema the record format does not claim.
- Full suite not run (integrator's step).
- `primordial/__main__.py.orig` is still untracked in the working tree (noted by round 1 and the
  revalidator); not this lane's file, not touched.

## Files Changed

- `language/primordial/notices.py` — `validate_resource_record`: `limits`/`notes`/`ref.matches_cargo_vcs_info` checks, docstring
- `language/tests/test_distribution.py` — six shapes in `test_malformed_records_are_refused_as_package_input`, docstring
- `language/design/licensing.md` — repair round 2 section (appended)
- `language/reports/licensing_closeout_r1_repair_2.md` — this receipt
- `language/reports/licensing_closeout_r1_repair_2/` (new) — `limits_cli.sh`, `before.log`, `after.log`, the eight unittest logs, the validator-probe reruns (`validator-cli-malformed-py31*.log`, `confine-attack-py31*.log`, `fresh-attack-py31*.log`)

Not changed: `language/design/editor/diagnostic-codes.json` (no new code; re-read and confirmed valid
JSON), any shipped `SOURCE.json`, `LICENSE`, `NOTICE`, `pyproject.toml`, `__main__.py`, anything
under `validation/`, the shared records.

## Verification

All from the repository root with `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target PYTHONPATH=language`;
`<py>` is `~/.local/bin/python3.11` and then `.venv/bin/python`. Logs under
`/private/tmp/licensing_closeout_r1_repair_2/` and copied to `reports/licensing_closeout_r1_repair_2/`.

| Check | Command | Result |
|---|---|---|
| My CLI probe after the fix | `/private/tmp/licensing_closeout_r1_repair_2/limits_cli.sh after` (`after.log`) | both interpreters: baseline `complete` 116 / stderr 0; `std-limits-int`, `std-limits-null` → exit 1, stdout one JSON line `{"status": "error", "diagnostic": {... "code": "E_PACKAGE_INPUT", "message": "Notice resource record is malformed (limits is not a list): rust-std-1.99.1/SOURCE.json" ...}}`, **stderr 0 bytes** (was a traceback); `std-limits-item-int` → `limits[0] is not a string`; `std-notes-int` → `notes is not a list`; `std-notes-item-null` → `notes[0] is not a string`; `crate-notes-str` → `notes is not a list ...: system-configuration-0.5.1/SOURCE.json`; `crate-vcs-str` → `ref.matches_cargo_vcs_info is not a boolean`; tampered copy restored byte-identical (`cmp`) |
| Validator's own CLI probe | `sh language/validation/licensing_closeout_revalidation_r1/probes/cli_malformed.sh /private/tmp/licensing_closeout_r1_repair_2/validator-cli <py>` | `std-limits-int`, `std-limits-null`: exit 1, JSON `E_PACKAGE_INPUT (limits is not a list)`, stderr 0 bytes on 3.11 and 3.15 (validator saw tracebacks); `std-notes-int`, `crate-notes-str`, `crate-vcs-str` now refused the same way (validator saw `complete`); baseline and restored `complete`; "files written outside bundle dirs and pkg": none (`validator-cli-malformed-py31*.log`) |
| Validator's 43-case probe | `<py> language/validation/licensing_closeout_revalidation_r1/probes/confine_attack_rerun.py /private/tmp/licensing_closeout_r1_repair_2/confine-<py>` | both: 43 cases, `refused_E_PACKAGE_INPUT: 31`, `tracebacks: []`, `written_outside_output_any: []`, `planted_damaged: []`, `victim_damaged: []` (identical to the validator's run: no regression) |
| Validator's 56-case probe | `<py> .../probes/fresh_attack.py /private/tmp/licensing_closeout_r1_repair_2/fresh-<py>` | 3.11: `refused_E_PACKAGE_INPUT: 34` (validator: 22 + 4 symlink-loop on 3.11; the 8 `*-limits-int/null`, `*-notes-int/string` cases moved from "returned" to refused), `tracebacks: 4` = the pre-existing `ENAMETOOLONG` function-level cases, unchanged; 3.15: `refused: 30`, `tracebacks: 0`; `written_outside_output_any: []`, `planted_damaged: []` on both |
| `test_distribution` 3.11 | `~/.local/bin/python3.11 -m unittest language.tests.test_distribution -v` | Ran 10 tests in 21.5 s, OK; `test_malformed_records_are_refused_as_package_input` ok with the 38 cases (`after-test_distribution-py311.log`) |
| `test_distribution` 3.15 | `.venv/bin/python -m unittest language.tests.test_distribution -v` | Ran 10 tests in 21.3 s, OK (`after-test_distribution-py315.log`) |
| `test_editor` 3.11 / 3.15 | `<py> -m unittest language.tests.test_editor` | Ran 15 tests, OK on both (registry completeness: the only code emitted by the new checks is the registered `E_PACKAGE_INPUT`) |
| `test_spdx_headers` 3.11 / 3.15 | `<py> -m unittest language.tests.test_spdx_headers` | Ran 6 tests, OK on both (edited sources keep their headers) |
| No skips | `grep -c skipped` over the test logs | 0 in every log |
| Registry valid, untouched | `python3.11 -c "import json;json.load(open('language/design/editor/diagnostic-codes.json'))"` | ok; not edited by this lane |
| Home path hygiene | grep for the absolute home prefix over `notices.py`, `test_distribution.py`, `design/licensing.md`, the copied evidence | no match |
| Disk | `df -g /` | 11 GiB free |

Not run: the full suite, `test_reproducibility.py`, `test_compile_hardening.py` (nothing it covers
changed), any live provider test; `PRIMORDIAL_LIVE_TRIAL` never set.

## Shared record snippets

For `language/VALIDATION.md` (append to the 2026-10-27 night section, after the
`licensing_closeout_revalidation_r1` entry):

```
Licensing closeout repair round 2 (lane licensing_closeout_r1_repair_2, Claude; receipt
`reports/licensing_closeout_r1_repair_2.md`): the revalidator's one residual (defect A) reproduced on
3.11 and 3.15 and fixed at root cause: `validate_resource_record` now checks the fields the bundle
writer reads (`limits`/`notes` lists of strings, `ref.matches_cargo_vcs_info` boolean, each when
present), so a rust-std record with `limits: 5`/`null` is a JSON `E_PACKAGE_INPUT (limits is not a
list)` with empty stderr at the CLI instead of a TypeError traceback; a non-string limit, a wrong-typed
`notes`, and a string vcs flag (previously silently accepted as `complete`) are refused the same way.
Six shapes added to `test_malformed_records_are_refused_as_package_input` (19 × crate/std).
`test_distribution` 10/10, `test_editor` 15/15, `test_spdx_headers` 6/6 on 3.11 and 3.15 (no skips);
the validator's three probes rerun: cli_malformed all tampered cases JSON-refused, confine_attack
31/43 refused and 0 tracebacks (unchanged), fresh_attack 34 (3.11) / 30 (3.15) refused with the 8
limits/notes cases moved from "returned" to refused and nothing written outside. Full suite not run
(integrator). Open: partial bundle directory after a refusal (owner policy); 3.11 function-level
ENAMETOOLONG OSError (validator observation, CLI reports E_HOST_IO).
```

For `language/REMEMBRANCE.md`:

```
### 2026-10-27 — Licensing closeout, repair round 2

The record reader checked everything the copier would touch and nothing the bundle writer would touch
afterwards; the revalidator found the one field that fell between them. The fix is the same rule
extended to the other reader: a record is validated for every consumer, not for the first one. One
small honesty gain on the side: a provenance flag that was being truth-tested as text is now required
to be the boolean it claims to be. The half-written bundle after a refusal is still a decision, not a bug.
```

For root `BUGS_AND_ITERATIONS.md`:

```
- 2026-10-27 licensing_closeout_r1_repair_2: revalidation defect A closed (rust-std SOURCE.json
  `limits` non-list → E_PACKAGE_INPUT, no traceback; `notes` and `ref.matches_cargo_vcs_info` types
  checked too; 6 test shapes). Open: partial bundle dir after a refused run (owner).
```

For `ops/STATUS.md` / `ops/RESUME.md` (one line): `licensing_closeout_r1` repair round 2 done
(defect A closed, validator probes rerun clean); VAL-F-LICENSE awaits the integrator's full suite;
partial-bundle policy still with the owner.
