# Repair receipt: lane `licensing_closeout_r1`, repair round 3

Agent: Claude (repair lane `licensing_closeout_r1_repair_3`), 2026-10-27 night session, second machine
(macOS arm64; Python 3.11.17 at `~/.local/bin/python3.11` and 3.15.1 at `.venv/bin/python`; Homebrew
rustc/cargo 1.99.1; shared Cargo target `/private/tmp/primordial-native-readiness/target`). Branch
`claude/primordial-language-continue`, working tree with every lane's uncommitted edits. Nothing
committed, no git state touched. Input: `validation/licensing_closeout_revalidation_r2/report.md`,
defect B (its only product defect), and `reports/licensing_closeout_r1_repair_1.md` /
`_repair_2.md`. No earlier round-3 receipt existed when this lane started. Scratch left at
`/private/tmp/licensing_closeout_r1_repair_3/`; the two probes and every log named below are copied
to `reports/licensing_closeout_r1_repair_3/` (`/private/tmp` does not survive a reboot; home paths
rewritten to `~`; the two `fresh-r2-*.log` copies have string fields over 2000 characters truncated
and marked in place, the same post-processing the validator applied, because the `*-json-huge-string-field`
cases carry a 5 MB string). `~` is the home directory.

## Summary

The one assigned defect reproduced on Python 3.11 at function level and through the CLI, and was
fixed at its root cause with a one-tuple change in `notices.supplied_resource`, without changing any
existing assertion, oracle or contract: one shape was added to the existing malformed-record test.
No new diagnostic code (`E_PACKAGE_INPUT` is registered; the registry was not edited), no new
syntax, no new ambient authority, no depth limit of our own.

| # | Validator defect | Root cause | Fix |
|---|---|---|---|
| B | A `SOURCE.json` nested ~1000 levels deep is a `RecursionError` traceback at the CLI on 3.11 (exit 1, empty stdout, ~2.5 kB stderr, partial bundle left); 3.15 refuses the same bytes as `E_PACKAGE_INPUT "not a JSON object"` | `supplied_resource` caught `(ValueError, UnicodeDecodeError)` around `json.loads`; CPython 3.11's decoder is recursive and raises `RecursionError`, which is not a `ValueError`; `__main__` maps only `Diagnostic`/`OSError`/`sqlite3.Error` | `except (ValueError, UnicodeDecodeError, RecursionError)` → the existing `E_PACKAGE_INPUT "Notice resource record is not valid JSON: <dir>/SOURCE.json"`, as `lockfile.py`, `contracts.py`, `interop.py`, `capabilities.py` already do for their JSON inputs |

Not a validator fixture error: reproduced with my own probes before reading the validator's
evidence lines in detail, and again with the validator's own `cli_malformed_r2.sh` and
`fresh_attack_r2.py`.

The validator's note on `__main__.py` line 134 catching `RecursionError` for host inputs did not
match this tree (`grep RecursionError language/primordial/__main__.py` finds nothing; the host-input
handlers live in `capabilities.py`, `contracts.py`, `interop.py`, `lockfile.py`, `lsp.py`,
`contract_cli.py`). The pattern exists; its location differs. No change to `__main__.py`.

## Reproduced

Before any change (`deep_fn.py`, function level, `fn-before-py31*.log`; `deep_cli.sh before`, a copy of
`language/primordial/` under `/private/tmp/licensing_closeout_r1_repair_3/work-before-<py>/pkg`, one
record overwritten per case, `cd work && PYTHONPATH=…/pkg <python> -m primordial notices --output …/bundle-<case> --json`,
`cli-before-py31*.log`):

| Case | 3.11 before | 3.15 before |
|---|---|---|
| baseline (untampered copy) | exit 0 `complete` 116, stderr 0 | same |
| `rust-std` record `'['*1000+']'*1000` | function: `RecursionError` out of `supplied_resource` and `stdlib_notice`; CLI: exit 1, **empty stdout**, stderr 2498 bytes ending `RecursionError: maximum recursion depth exceeded while decoding a JSON array from a unicode string`; bundle dir left (116 entries) | `E_PACKAGE_INPUT "not a JSON object"`, stderr 0 |
| crate record `{"schema": "primordial-notice-resource-1", "x": [[[…]]]}` (1000 deep) | same traceback (stderr 2529), 88 entries left | parsed; no `package`/`version` → `supplied_resource` returns `None`, crate `unresolved`, exit 0 `incomplete` (honest: a record for another package) |
| crate record `'['*100000+']'*100000` | same traceback | `E_PACKAGE_INPUT "not a JSON object"` |
| crate record, full matching record with `repository` replaced by a 1000-deep array (my addition) | same traceback | `E_PACKAGE_INPUT (repository is not a string)` |

The first `cli-before-py315` run (`cli-before-py315-relative-path-mistake.log`) is my own mistake,
retained: I passed `.venv/bin/python` relative to a script that `cd`s, so every case was exit 127; the
rerun used the absolute path.

## Fixed

### `language/primordial/notices.py` — `supplied_resource`

`except (ValueError, UnicodeDecodeError) as exc:` → `except (ValueError, UnicodeDecodeError, RecursionError) as exc:`
with a two-line comment. Same code, same message (`Notice resource record is not valid JSON: <dir>/SOURCE.json`),
raised before any byte is copied; `__main__` already turns the `Diagnostic` into the JSON error line with
exit 1. No depth limit was added: the decoder decides what it can read and the reader refuses what it
cannot, one way.

### `language/tests/test_distribution.py` — `test_malformed_records_are_refused_as_package_input`

One shape added to the existing case list: `('deep nesting', deep, deep_expected)` with
`deep = '[' * 1000 + ']' * 1000`. The expected fragment is chosen by probing the running interpreter's
decoder before the loop: `json.loads(deep)` raising `RecursionError` → `'not valid JSON'`; reading it
→ `'not a JSON object'`. So the test asserts the exact refusal on each interpreter (not "either of
two"), plus the registered code, the record label and that no bundle directory exists; 20 shapes ×
crate/std = 40 cases; the final `assertEqual(2 * len(cases), index)` and "nothing written under the
bundle root" assertions are unchanged. Docstring records the revalidation finding. No existing shape,
message or assertion was altered.

Negative check: the same test method run against the pre-fix copy of `notices.py` on 3.11 errors
with `RecursionError` (`negative-prefix-copy-py311.log`); against the fixed tree it passes
(`positive-fixed-tree-py311.log`).

### `language/design/licensing.md`

Dated "Repair round 3" section appended (root cause, rule, what stays as found).

## Not fixed and why

- **Partial bundle directory after a refusal** (`bundle dir: exists (116 / 88 entries)` in every
  refused CLI case before and after): owner-policy item carried since
  `licensing_closeout_scrutiny_r1` defect 4; not assigned, not changed.
- **3.15 deep value under a matching schema → `None` → `unresolved`/`incomplete`, exit 0**
  (validator observation, not a defect): the record has no `package`/`version`, so it is a record
  for another package by the documented rule; the run says `incomplete` and names the crate. Making
  this a refusal would add a schema the record format does not claim. Unchanged.
- **`IsADirectoryError` at function level** (`*-dest-directory-where-file-goes`, both interpreters,
  in the validator's `fresh_attack_r2.py` before and after): the validator recorded it as a
  function-level precondition (the CLI refuses an existing output directory); not assigned, unchanged.
- **Pre-existing hard link at a destination path is written through** (function-level precondition,
  validator limit): unchanged, not assigned.
- Full suite not run (integrator's step). `test_compile_hardening.py` and `test_reproducibility.py`
  not run: nothing they cover changed.
- `primordial/__main__.py.orig` still untracked in the working tree; not this lane's file, not touched.

## Files Changed

- `language/primordial/notices.py` — `supplied_resource`: `RecursionError` added to the JSON-read handler, comment
- `language/tests/test_distribution.py` — one `deep nesting` shape with an interpreter-probed expectation, docstring
- `language/design/licensing.md` — repair round 3 section (appended)
- `language/reports/licensing_closeout_r1_repair_3.md` — this receipt
- `language/reports/licensing_closeout_r1_repair_3/` (new, 23 files) — `deep_cli.sh`, `deep_fn.py`, `fn-before-*`, `fn-after-*`, `cli-before-*` (including the relative-path mistake), `cli-after-*`, the six unittest logs, `validator-cli-r2-py31*.log`, `fresh-r2-py31*.log` (truncated as noted), `negative-prefix-copy-py311.log`, `positive-fixed-tree-py311.log`

Not changed: `language/design/editor/diagnostic-codes.json` (no new code; re-read: valid JSON, 154
codes, `E_PACKAGE_INPUT` present), `__main__.py`, any shipped `SOURCE.json`, `LICENSE`, `NOTICE`,
`pyproject.toml`, anything under `validation/`, the shared records.

## Verification

All from the repository root with `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target PYTHONPATH=language`;
`<py>` is `~/.local/bin/python3.11` and then `.venv/bin/python` (absolute path where a script `cd`s).
Logs under `/private/tmp/licensing_closeout_r1_repair_3/`, copied to `reports/licensing_closeout_r1_repair_3/`.

| Check | Command | Result |
|---|---|---|
| Function-level probe after the fix | `PYTHONPATH=language <py> /private/tmp/licensing_closeout_r1_repair_3/deep_fn.py /private/tmp/licensing_closeout_r1_repair_3/fn-after-<py>` (`fn-after-py31*.log`) | 3.11: all 12 entries (3 shapes × crate/std × `supplied_resource`/consumer) `Diagnostic E_PACKAGE_INPUT: … not valid JSON`, output dir absent (was `TRACEBACK RecursionError` in all 12); 3.15: unchanged from before (`not a JSON object` × 8, `None`/`unresolved` × 4), output dir absent |
| CLI probe after the fix | `sh /private/tmp/licensing_closeout_r1_repair_3/deep_cli.sh after <py>` (`cli-after-py31*.log`) | 3.11: baseline `complete` 116; `std-json-deep-1000`, `crate-json-deep-object-1000`, `crate-json-deep-100000`, `crate-json-deep-repository-1000` → exit 1, stdout one JSON line `{"status": "error", "diagnostic": {… "code": "E_PACKAGE_INPUT", "message": "Notice resource record is not valid JSON: <dir>/SOURCE.json" …}}`, **stderr 0 bytes** (was 2.5 kB traceback); 3.15: identical to before (`not a JSON object` / `incomplete` / `repository is not a string`, stderr 0); tampered copy restored byte-identical (`cmp`); nothing written outside bundle dirs and pkg |
| Validator's own CLI probe | `sh language/validation/licensing_closeout_revalidation_r2/probes/cli_malformed_r2.sh /private/tmp/licensing_closeout_r1_repair_3/validator-cli <py>` (`validator-cli-r2-py31*.log`) | 3.11: 19 runs, 19 with stderr 0 bytes, 0 `Error:` lines, exit 1 × 16 / exit 0 × 3 (baseline, `std-limits-empty`, `restored`); the three `*-json-deep-*` cases → JSON `E_PACKAGE_INPUT "not valid JSON"` (validator saw tracebacks); 3.15: 19 runs, stderr 0 × 19, exit 1 × 15 / exit 0 × 4 (same as the validator's run: the deep object value is `incomplete`); "planted copies": none; "files written outside": none, on both |
| Validator's 86-case function-level probe | `PYTHONPATH=language <py> language/validation/licensing_closeout_revalidation_r2/probes/fresh_attack_r2.py /private/tmp/licensing_closeout_r1_repair_3/fresh-<py>` (`fresh-r2-py31*.log`) | 3.11: `refused_E_PACKAGE_INPUT: 48` (validator: 42), `tracebacks: 2` (validator: 8; the six `*-json-deep-*` cases moved to refused; the two `*-dest-directory-where-file-goes` `IsADirectoryError` remain, as in the validator's run), `written_outside_output_any: 2` (the two hard-link precondition cases, unchanged), `planted_damaged: []`, `returned: 36`; 3.15: `refused: 46`, `tracebacks: 2`, `written_outside: 2`, `returned: 38`, identical to the validator's summary (no regression) |
| Negative check of the new shape | `cd /private/tmp/licensing_closeout_r1_repair_3/work-before-python3.11/pkg && <py3.11> -c "import tests.test_distribution as t; t.DistributionTests('test_malformed_records_are_refused_as_package_input').test_malformed_records_are_refused_as_package_input()"` (test file copied beside the pre-fix package copy) | exit 1, `RecursionError: maximum recursion depth exceeded while decoding a JSON array` from `…/work-before-python3.11/pkg/primordial/notices.py` (`negative-prefix-copy-py311.log`); same method against the fixed tree: `PASSED against fixed code` (`positive-fixed-tree-py311.log`) |
| `test_distribution` 3.11 | `~/.local/bin/python3.11 -m unittest language.tests.test_distribution -v` | Ran 10 tests in 21.9 s, OK, 0 skipped (`after-test_distribution-py311.log`) |
| `test_distribution` 3.15 | `.venv/bin/python -m unittest language.tests.test_distribution -v` | Ran 10 tests in 21.8 s, OK, 0 skipped (`after-test_distribution-py315.log`) |
| `test_editor` 3.11 / 3.15 | `<py> -m unittest language.tests.test_editor` | Ran 15 tests, OK on both, 0 skipped (registry completeness; no new code) |
| `test_spdx_headers` 3.11 / 3.15 | `<py> -m unittest language.tests.test_spdx_headers` | Ran 6 tests, OK on both, 0 skipped (edited sources keep their headers) |
| Registry valid, untouched by this lane | `python3.11 -c "import json;d=json.load(open('language/design/editor/diagnostic-codes.json'));print(len(d['codes']),'E_PACKAGE_INPUT' in d['codes'])"` | `154 True`; the file's working-tree diff (16 insertions) is other lanes' |
| Home path hygiene | `grep -n /Users/… language/primordial/notices.py language/tests/test_distribution.py language/design/licensing.md reports/licensing_closeout_r1_repair_3/*` | no match |
| Disk | `df -g /` | 4 GiB free throughout (other lanes' scratch is on the same volume; nothing deleted) |

Not run: the full suite, `test_compile_hardening.py`, `test_reproducibility.py`, any live provider
test; `PRIMORDIAL_LIVE_TRIAL` never set; no network.

## Shared record snippets

For `language/VALIDATION.md` (append to the 2026-10-27 night section, after the
`licensing_closeout_revalidation_r2` entry):

```
Licensing closeout repair round 3 (lane licensing_closeout_r1_repair_3, Claude; receipt
`reports/licensing_closeout_r1_repair_3.md`): the revalidator's one residual (defect B) reproduced on
3.11 at function level and through the CLI (RecursionError traceback, empty stdout, partial bundle)
and fixed at root cause: `supplied_resource` now catches `RecursionError` from the JSON decoder with
the existing `E_PACKAGE_INPUT "Notice resource record is not valid JSON"`, so a SOURCE.json nested
~1000 deep (alone, as a value under a matching schema, 100000 deep, or as a deep `repository`) is one
JSON diagnostic line with empty stderr on 3.11; 3.15 behaviour unchanged (non-recursive decoder:
`not a JSON object`, or `None` → `unresolved` for a schema-matching deep value with no package).
One `deep nesting` shape added to `test_malformed_records_are_refused_as_package_input` (20 × crate/std),
expectation chosen by probing the interpreter's decoder; the shape errors with RecursionError against
the pre-fix module. `test_distribution` 10/10, `test_editor` 15/15, `test_spdx_headers` 6/6 on 3.11 and
3.15 (no skips); the validator's two r2 probes rerun: cli_malformed_r2 19 runs with stderr 0 on both,
fresh_attack_r2 3.11 refused 42→48 and tracebacks 8→2 (the six deep cases; the two IsADirectoryError
function-level precondition cases remain), 3.15 identical to the validator's summary. No new code,
no depth limit of our own. Full suite not run (integrator). Open: partial bundle directory after a
refusal (owner policy); function-level hard-link write-through and IsADirectoryError preconditions
(validator limits, unreachable through the CLI).
```

For `language/REMEMBRANCE.md`:

```
### 2026-10-27 — Licensing closeout, repair round 3

The record reader had learned to refuse bad bytes and bad shapes; what it had not learned was that
the decoder itself can give up. On 3.11 the standard library recurses once per nesting level and
raises something that is not a ValueError, and the one place that reads package records did not
expect it, while the lockfile, contract and interop readers next door already did. The fix is to
treat a decoder that gives up the way we treat bytes it cannot parse, and to let the test ask the
running interpreter which of the two honest refusals it will produce rather than accept either.
No depth limit of our own: one canonical way. The half-written bundle after a refusal is still a
decision, not a bug.
```

For root `BUGS_AND_ITERATIONS.md`:

```
- 2026-10-27 licensing_closeout_r1_repair_3: revalidation r2 defect B closed (deeply nested
  SOURCE.json → RecursionError traceback at the CLI on 3.11; now E_PACKAGE_INPUT "not valid JSON",
  empty stderr; one test shape with an interpreter-probed expectation; 3.15 unchanged). Open:
  partial bundle dir after a refused run (owner); function-level hard-link / directory-at-destination
  preconditions (validator limits).
```

For `ops/STATUS.md` / `ops/RESUME.md` (one line): `licensing_closeout_r1` repair round 3 done
(revalidation r2 defect B closed on 3.11, 3.15 unchanged, validator probes rerun clean); VAL-F-LICENSE
awaits the integrator's full suite; partial-bundle policy still with the owner.
