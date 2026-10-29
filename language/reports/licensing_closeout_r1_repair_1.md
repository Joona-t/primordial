# Repair receipt: lane `licensing_closeout_r1`, repair round 1

Agent: Claude (repair lane `licensing_closeout_r1_repair_1`), 2026-10-27 night session, second machine
(macOS arm64; Python 3.11.17 at `~/.local/bin/python3.11` and 3.15.1 at `.venv/bin/python`; Homebrew
rustc/cargo 1.99.1; shared Cargo target `/private/tmp/primordial-native-readiness/target`). Branch
`claude/primordial-language-continue`, working tree with every lane's uncommitted edits. Nothing
committed, no git state touched. Input: `validation/licensing_closeout_scrutiny_r1/report.md` and its
four product defects as handed to this lane (the report's defect 4, the partial directory after a
refusal, is an owner-policy item and was not assigned). Scratch left at
`/private/tmp/licensing_closeout_r1_repair_1/` (logs named below). `~` is the home directory.

## Summary

All four assigned defects reproduced in this session and fixed at the point of origin, without
changing any existing assertion, oracle or contract; two tests were added and one strengthened.
No new diagnostic code (`E_PACKAGE_INPUT` is already registered); no new syntax, no new ambient
authority. `__main__.py` (another lane's file tonight) received exactly the two lines the
`compile_hardening_r1` receipt named.

| # | Validator defect | Root cause | Fix |
|---|---|---|---|
| 1 | `test_distribution.py` durable test fails `E_LOCK_REQUIRED` on both interpreters | the test mints `add-1` without `--lock` after the owner's "Require --lock for new identities" landed | the test first asserts the unlocked attempt is refused `E_LOCK_REQUIRED` with no store created, then `primordial lock apps/inventory.prm` (installed CLI) and `--lock apps/primordial.lock` on every run |
| 2 | `compile --no-notices` unrecognized | `distribution_cli.configure_compile` defined but never called from the `compile` parser; `compile_program` called without `notices=` | `__main__.py`: `if distribution_cli: distribution_cli.configure_compile(command)` after `--emit-rust`; dispatch passes `notices=distribution_cli.notices_enabled(args) if distribution_cli else True`; CLI case added to `test_compile_hardening.py`; README and two design notes updated |
| 3 | malformed `SOURCE.json` (NUL byte, non-string path, `files` not a list, item missing keys / not an object) → Python traceback | the record's shape was never validated; `Path()`/`Path.resolve()` exceptions escaped `confined_path`; `__main__` catches only `Diagnostic`/`OSError`/`sqlite3.Error` (correctly: a blanket catch would hide bugs) | `notices.py`: `supplied_resource` refuses invalid JSON / non-object; new `validate_resource_record` refuses bad `repository`, `ref`, `files`, item shape and NUL bytes, all `E_PACKAGE_INPUT` naming the fault and the record; `confined_path` maps `Path()`/`resolve()` failures to `E_PACKAGE_INPUT`; new test with 13 shapes × crate/std |
| 4 | `CONTRIBUTING.md` and `LICENSE-PROPOSAL.md` do not state the SPDX rule | both lanes left the sentences for the integrator | the two snippets from `reports/spdx_headers_r1.md` inserted (CONTRIBUTING §5 rule 4; LICENSE-PROPOSAL §1 item 2) |

None of the four was a validator fixture error.

## Reproduced

Before any change, from the repository root:

1. `PRIMORDIAL_CARGO_TARGET_DIR=... PYTHONPATH=language ~/.local/bin/python3.11 -m unittest language.tests.test_distribution -v`
   → `Ran 9 tests`, `FAILED (failures=1)`: `test_installed_durable_run_commits_once_and_inspects`,
   `AssertionError: 0 != 1 : {"status": "error", "diagnostic": {... "code": "E_LOCK_REQUIRED" ...}}`
   (`/private/tmp/licensing_closeout_r1_repair_1/repro-test-distribution-py311.log`). A probe on a copy
   of `apps/` confirmed the mechanism: the same run without `--lock` is `E_LOCK_REQUIRED` and no store
   file exists; `lock apps/inventory.prm` creates `apps/primordial.lock` (`modules: [apputil, inventory]`)
   and the run with `--lock apps/primordial.lock` is `paused` (`.../lockprobe/`).
2. `PYTHONPATH=language ~/.local/bin/python3.11 -m primordial compile --help` → no `--no-notices` in
   the option list (`repro-compile-help-before.log`).
3. `PYTHONPATH=language ~/.local/bin/python3.11 language/validation/licensing_closeout_scrutiny_r1/probes/confine_attack.py /private/tmp/licensing_closeout_r1_repair_1/before`
   → 12 cases with `"outcome": "EXCEPTION ..."`: `crate-nul`/`std-nul` (`ValueError: embedded null byte`
   from `confined_path` line 206), `crate-/std-nonstring-int`, `-list`, `-none` (`TypeError` from
   `Path()`), `malformed-files-not-list`, `-item-missing-path`, `-item-missing-sha`, `-item-not-dict`
   (`TypeError`/`KeyError`); `malformed-item-missing-sha` also left the output directory behind
   (`repro-confine-exceptions-before.log`).
4. `grep -n SPDX language/CONTRIBUTING.md` → no match; `sed -n 62,66p language/LICENSE-PROPOSAL.md` →
   item 2 still "Source files carry no SPDX header" with no implemented note.

## Fixed

### Defect 3 — `language/primordial/notices.py`

- `supplied_resource`: `json.loads` failure (`ValueError`, including `JSONDecodeError`, and
  `UnicodeDecodeError`) → `E_PACKAGE_INPUT "Notice resource record is not valid JSON: <dir>/SOURCE.json"`;
  a non-object document → `"... is not a JSON object: ..."`. The schema/package/version mismatch still
  returns `None`: a record for another package is not a fault. A record that matches is passed to
  `validate_resource_record` before `directory` is attached.
- `validate_resource_record(data, label)`: `repository` must be a string; `ref` an object with string
  `kind`, `name`, `commit` (these build the provenance label); `files` a list; each item an object with
  string `path`, `sha256`, `url` (all three are read by `copy_supplied`); a `path` may not contain a NUL
  byte. Every refusal is `E_PACKAGE_INPUT "Notice resource record is malformed (<what>): <dir>/SOURCE.json"`,
  with `<what>` such as `files[2].path contains a NUL byte` or `files[0] is not an object`.
- `confined_path`: `Path(relative)` failures (`TypeError`, `ValueError`) → `E_PACKAGE_INPUT "... path is
  not a path string: <label>"`; `resolve()` failures (`OSError`, `RuntimeError` for a symlink loop on
  3.11, `ValueError`) → `"... path cannot be resolved: <label>"`. The existing escape message and order
  of checks are unchanged, so `test_tampered_record_paths_are_confined_to_the_bundle` (which asserts the
  exact "escapes its directory" prefix, including for the empty path) still holds.
- Trust boundary unchanged (whoever edits installed package data can edit `notices.py`); this turns the
  receipt's "bad package input" category fully into a diagnostic, as the validator asked.

### Defect 2 — `language/primordial/__main__.py` (two lines), tests and docs

- Parser loop, after `--emit-rust`: `if distribution_cli: distribution_cli.configure_compile(command)`.
- Dispatch: `compile_program(..., notices=distribution_cli.notices_enabled(args) if distribution_cli else True)`.
- `tests/test_compile_hardening.py::test_cli_compile_writes_the_bundle_by_default` gains the
  `--no-notices` CLI case: exit 0, `notices: null`, no `tiny-cli-silent.notices/`, binary present, and
  `binary_sha256` equal to the default compile's (the flag changes the bundle, not the binary).
- `README.md` compile paragraph: the "takes effect once the parser wires it" sentence replaced by
  "`compile --no-notices` (library: `compile_program(..., notices=False)`) skips the bundle and records
  `"notices": null`; the binary is the same."
- `design/distribution.md` and `design/compile-hardening.md`: the "not wired / Left Undone" sentences
  now record the wiring and its date.

### Defect 1 — `language/tests/test_distribution.py`

`test_installed_durable_run_commits_once_and_inspects`: the unlocked attempt is asserted to be
`E_LOCK_REQUIRED` with no store file; `lock apps/inventory.prm --json` is asserted
`('created', 'apps/primordial.lock')`; the three runs, `runtime-inspect` and the legacy `inspect`
refusal are unchanged apart from `--lock apps/primordial.lock` on the runs. The lockfile is written in
the test's own work directory (a copy of `apps/`), never in the checkout.

New `test_malformed_records_are_refused_as_package_input`: 13 shapes (NUL byte, int/list/null path,
`files` not a list, item not an object, item without `path`/`sha256`/`url`, `ref` not an object,
`repository` not a string, invalid JSON, non-object JSON) applied to a copy of the shipped resources,
each for the crate record (`collect_package`) and the `rust-std` record (`stdlib_notice`): 26 cases,
each `E_PACKAGE_INPUT`, message naming the fault and `<dir>/SOURCE.json`, no output directory left,
nothing under the bundle root.

### Defect 4 — `language/CONTRIBUTING.md`, `language/LICENSE-PROPOSAL.md`

CONTRIBUTING §5 rule 4 gains the SPDX sentence from `reports/spdx_headers_r1.md` (header on every
Python and Rust source after any shebang; `tests/test_spdx_headers.py` enforces it;
`tools/spdx_headers.py --apply` adds it; no copyright lines in source files). LICENSE-PROPOSAL §1
item 2 gains the "*Implemented 2026-10-27*" note pointing at the tool, the guard test and
`design/spdx-headers.md`; the original "carry no SPDX header" text stays as the record of what was asked.

`design/licensing.md` gains a dated repair section describing items 1–4.

## Not fixed and why

- **Partial bundle directory after a refusal** (validator defect 4, not assigned): still observed in
  this session through the CLI NUL case (`.../cli-nul/bundle` exists after exit 1). Owner policy
  (delete on refusal or document); not changed.
- **`.resolve()` failure path in `confined_path`** is covered by the guard but has no unit test: a
  portable symlink loop / unreadable component fixture was not built tonight. The NUL byte that
  reached `resolve()` before is now stopped earlier by `validate_resource_record`.
- The repository `apps/` directory gains no lockfile; the test writes its own in its scratch copy.
- Full suite not run (integrator's step).
- An untracked `language/primordial/__main__.py.orig` (mtime 05:39, before this repair began) sits in the
  working tree; not this lane's file, not touched. The integrator should decide whether it is a leftover
  of another lane's patching and must not be committed.

## Files Changed

- `language/primordial/notices.py` — record validation, `confined_path` guards
- `language/primordial/__main__.py` — the two `--no-notices` wiring lines
- `language/tests/test_distribution.py` — durable test uses the lock; new malformed-record test
- `language/tests/test_compile_hardening.py` — `--no-notices` CLI case
- `language/README.md` — one compile sentence
- `language/CONTRIBUTING.md` — SPDX sentence in §5 rule 4
- `language/LICENSE-PROPOSAL.md` — implemented note under §1 item 2
- `language/design/licensing.md` — dated repair section (appended)
- `language/design/distribution.md`, `language/design/compile-hardening.md` — wiring sentences
- `language/reports/licensing_closeout_r1_repair_1.md` — this receipt

Not changed: `language/design/editor/diagnostic-codes.json` (no new code), `LICENSE`, `NOTICE`,
`pyproject.toml`, any shipped `SOURCE.json`, any file under `validation/`, the shared records.

## Verification

All from the repository root with `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target PYTHONPATH=language`;
logs under `/private/tmp/licensing_closeout_r1_repair_1/`.

| Check | Command | Result |
|---|---|---|
| Validator probe after the fix | `~/.local/bin/python3.11 language/validation/licensing_closeout_scrutiny_r1/probes/confine_attack.py /private/tmp/licensing_closeout_r1_repair_1/after` | SUMMARY: 43 cases, `refused_E_PACKAGE_INPUT: 31` (was 31 refusals + 12 tracebacks), `tracebacks: []`, `written_outside_output_any: []`, `planted_damaged: []`, `victim_damaged: []`; the 8 benign cases (newline, backslash, tilde, `./`) still return with a hash mismatch (`confine-attack-after.log`) |
| NUL byte through the CLI entry point | copy of `primordial/` under `.../cli-nul/pkg` with `LICENSE\u0000MIT` appended to the crate record; `cd .../cli-nul && PYTHONPATH=.../cli-nul/pkg ~/.local/bin/python3.11 -m primordial notices --output .../cli-nul/bundle --json` | exit 1; stdout one JSON line `{"status": "error", "diagnostic": {... "code": "E_PACKAGE_INPUT", "message": "Notice resource record is malformed (files[2].path contains a NUL byte): system-configuration-0.5.1/SOURCE.json" ...}}`; stderr 0 bytes (was a traceback); partial `bundle/` left (open item 4) |
| `compile --help` | `~/.local/bin/python3.11 -m primordial compile --help` | lists `[--no-notices]` with its help text |
| `test_distribution` 3.11 | `~/.local/bin/python3.11 -m unittest language.tests.test_distribution -v` | Ran 10 tests, OK (was 9 run, 1 FAIL); `test_installed_durable_run_commits_once_and_inspects` ok, new `test_malformed_records_are_refused_as_package_input` ok (`after-test_distribution-py311.log`) |
| `test_distribution` 3.15 | same with `.venv/bin/python` | Ran 10 tests, OK (`after-test_distribution-py315.log`) |
| `test_compile_hardening` 3.11 | `~/.local/bin/python3.11 -m unittest language.tests.test_compile_hardening -v` | Ran 13 tests, OK; `test_cli_compile_writes_the_bundle_by_default` with the new `--no-notices` case ok (`after-test_compile_hardening-py311.log`) |
| `test_compile_hardening` 3.15 | same with `.venv/bin/python` | Ran 13 tests, OK (`after-test_compile_hardening-py315.log`) |
| `test_spdx_headers` 3.11 / 3.15 | `... -m unittest language.tests.test_spdx_headers -v` | Ran 6 tests, OK on both (the edited sources keep their headers) |
| `test_editor` 3.11 / 3.15 | `... -m unittest language.tests.test_editor -v` | Ran 13 tests, OK on both (registry completeness: the only code emitted by the new paths is the registered `E_PACKAGE_INPUT`) |
| Runs with no skips | `grep -c skipped` over the eight logs | 0 in every log |
| Registry still valid JSON | `python3.11 -c "import json;json.load(open('language/design/editor/diagnostic-codes.json'))"` | ok; not edited |
| Home path hygiene | `grep -rn "/Users/..." ` over every file changed | no match |
| Disk | `df -g /` | 19 GiB free |

Not run: the full suite, `test_reproducibility.py`, any live provider test; `PRIMORDIAL_LIVE_TRIAL` never set.

## Shared record snippets

For `language/VALIDATION.md` (append to the 2026-10-27 night section, after the
`licensing_closeout_scrutiny_r1` entry):

```
Licensing closeout repair (lane licensing_closeout_r1_repair_1, Claude; receipt
`reports/licensing_closeout_r1_repair_1.md`): the four assigned defects of
`validation/licensing_closeout_scrutiny_r1` reproduced and fixed. `compile --no-notices` is wired in
`__main__.py` (CLI case in test_compile_hardening: `notices: null`, same binary hash); malformed
SOURCE.json records (invalid JSON, non-object, bad `repository`/`ref`/`files` shape, non-string or
NUL-byte path) are `E_PACKAGE_INPUT` naming the fault and the record, verified through the CLI entry
point (JSON diagnostic, empty stderr) and by the validator's own probe (43 cases, 0 tracebacks, nothing
written outside); the installed durable test asserts `E_LOCK_REQUIRED` without a lock, then mints
`add-1` with `lock apps/inventory.prm` and `--lock`; CONTRIBUTING §5 and LICENSE-PROPOSAL §1 state the
SPDX rule. `test_distribution` 10/10, `test_compile_hardening` 13/13, `test_spdx_headers` 6/6 and `test_editor` 13/13 on Python 3.11 and 3.15 (no skips); full suite not run (integrator). Open: refused run leaves a partial bundle directory (owner policy).
```

For `language/REMEMBRANCE.md`:

```
### 2026-10-27 — Licensing closeout, repaired

Four small things the validator left standing, each fixed where it started: the record reader now
says what is wrong with a record instead of letting the file system say it in a traceback; the flag
the owner named is accepted by the parser that was always meant to accept it; the installed-CLI test
now asks for the lock the owner requires and checks that it is required; and the two documents say
the rule the headers already follow. What stays open is a policy question, not a bug: what to do with
a half-written bundle after a refusal.
```

For root `BUGS_AND_ITERATIONS.md`:

```
- 2026-10-27 licensing_closeout_r1_repair_1: closed scrutiny defects 1–3 and 5 (durable test uses
  --lock; `compile --no-notices` wired; malformed SOURCE.json → E_PACKAGE_INPUT, no tracebacks; SPDX
  sentence in CONTRIBUTING/LICENSE-PROPOSAL). Open: partial bundle dir after a refused run (owner).
```

For `ops/STATUS.md` / `ops/RESUME.md` (one line): `licensing_closeout_r1` repair round 1 done;
VAL-F-LICENSE awaits the integrator's full suite and a revalidation of the four fixes.
