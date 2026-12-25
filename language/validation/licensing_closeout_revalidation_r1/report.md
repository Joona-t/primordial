# Revalidation round 1: lane `licensing_closeout_revalidation_r1`, target VAL-F-LICENSE (after `licensing_closeout_r1_repair_1`)

Validator run 2026-10-27 (night session, second machine: macOS arm64, Python 3.11.17 at
`~/.local/bin/python3.11` and 3.15.1 at `.venv/bin/python`, Homebrew rustc/cargo 1.99.1, shared Cargo
target `/private/tmp/primordial-native-readiness/target`). Branch `claude/primordial-language-continue`,
working tree with every lane's uncommitted edits; nothing committed, no git state touched, no product
file edited. Read as claims: `reports/licensing_closeout_r1.md`, `reports/licensing_closeout_r1_repair_1.md`
and their evidence, `reports/spdx_headers_r1.md`. Inputs: `ops/contracts/VAL-F-LICENSE.md`,
`ops/decisions/owner-decisions-2026-10-27.md` (Licensing 1–4, Lockfile policy), `AGENTS.md`,
`REMEMBRANCE.md` and `VALIDATION.md` latest sections, `ops/guides/validation.md`, and the earlier report
`validation/licensing_closeout_scrutiny_r1/report.md` (not modified).

My files: this report, `probes/confine_attack_rerun.py` (copy of the scrutiny probe, same 43 cases),
`probes/fresh_attack.py` (56 new cases), `probes/cli_tamper_rerun.sh` (installed-wheel CLI attack, copy of
the scrutiny script), `probes/cli_malformed.sh` (CLI entry point with a tampered package copy),
`probes/cli_lock.sh` (installed CLI durable `--lock` checks), `evidence/*`. Scratch left at
`/private/tmp/licensing_closeout_revalidation_r1/` (built wheel/sdist, venv, bundles, tampered copies,
stripped-header copy). All commands from the repository root unless stated; `~` is the home directory.

## Verdict

| Target | Verdict | Basis |
|---|---|---|
| VAL-F-LICENSE | **PASS** (one new low residual, one owner item open) | The four repaired defects are closed with my own inputs: `test_distribution` 10/10 on both interpreters (durable test now asserts `E_LOCK_REQUIRED` then locks; I reproduced that sequence through the installed CLI), `compile --no-notices` is accepted by the parser and skips the bundle with an identical binary hash, 43 re-run tampered-record cases produce 0 tracebacks (31 refused `E_PACKAGE_INPUT`, 12 benign), the NUL-byte case through the installed CLI is a JSON `E_PACKAGE_INPUT` with empty stderr, and `CONTRIBUTING.md` §5 states the SPDX rule. `CONTRIBUTING.md` still states exactly the adopted terms and contradicts neither `LICENSE`, `NOTICE` nor `AGENTS.md`; `LICENSE` `cfc7749b…3d30` and `NOTICE` `a4e85088…ba04` identical to `HEAD`; wheel and sdist built with `primordial package` ship LICENSE, NOTICE and the ten notice resources and omit CONTRIBUTING, tools and tests as `MANIFEST.in` intends; 106/106 in-scope `.py`/`.rs` carry the header and the guard fails (3/6, both interpreters) when four headers are stripped from a copy. Fresh adversarial pass: 56 new shapes, nothing written outside the output directory on either interpreter; one residual traceback shape (`limits` non-list in the rust-std record) found. No release authorized or inferred. |

### Per-check table

| # | Check | Command / method | Observed | Verdict |
|---|---|---|---|---|
| 1 | `CONTRIBUTING.md` states exactly the adopted terms (owner item 2) | read against "inbound = outbound under Apache-2.0 §5 with a DCO 1.1 sign-off, no CLA, no copyright assignment" | §1 Apache-2.0 §5 governs, quotes "without any additional terms or conditions" (present at `LICENSE` line 134), "No Contributor License Agreement", "No copyright assignment"; §2 `Signed-off-by:` certifying "Developer Certificate of Origin, Version 1.1"; §5 rule 4 now adds the SPDX sentence (header after any shebang, `tests/test_spdx_headers.py` enforces, `tools/spdx_headers.py --apply` adds, no copyright lines in sources); cites the decision file; scope `language/`; no release authorized | PASS |
| 2 | No contradiction with `LICENSE` / `NOTICE` | hashes below; text comparison | §1 quotes §5 of the Apache text; names the `NOTICE` copyright line as unchanged by a contribution; both scope to `language/` | PASS |
| 3 | No contradiction with `AGENTS.md` | `grep` of the test command and the Co-Authored-By rule in both files | same `python3 -m unittest discover -s language/tests -v`; same no-Co-Authored-By rule; §5.1–5.7 restate read-first, design-before-code, one canonical way, no ambient authority, records, honest boundaries, hygiene | PASS |
| 4 | `LICENSE` unchanged | `shasum -a 256 language/LICENSE`; `git show HEAD:language/LICENSE \| shasum -a 256`; `git diff --stat HEAD -- language/LICENSE` | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` both; no diff | PASS |
| 5 | `NOTICE` copyright line unchanged (owner item 1) | `shasum`, `git show HEAD:`, text | `a4e85088ffa8f2dd186ccde45785a978b3efcfaeead19b3ecbd3a2d7e18aba04` both; line 2 `Copyright 2026 Joona Tyrninoksa`; wheel METADATA `Author: Joona Tyrninoksa`, `License-Expression: Apache-2.0`, `License-File: LICENSE`, `License-File: NOTICE` | PASS |
| 6 | Wheel and sdist | `PYTHONPATH=language ~/.local/bin/python3.11 -m primordial package --source language --output …/dist --json` (`evidence/package-cli.json`); `evidence/archive-inspection.txt` | `built`; wheel `55cea667…a2f5` (239,336 B, 77 members), sdist `a52ea9ac…9cda` (119 members); wheel: no `CONTRIBUTING`, no `tools/`, no tests, `licenses/LICENSE` and `licenses/NOTICE` hash-equal to the checkout, 10 `notice_resources` files, 57 `.py`/`.rs` members all with the header; sdist: no CONTRIBUTING/tools/tests/validation/reports, no symlinks, `LICENSE`/`NOTICE` hash-equal, 13 resource entries (10 files + 3 dirs), all `.py`/`.rs` members with the header; top level `LICENSE MANIFEST.in NOTICE PKG-INFO README.md SPEC-v1.md SPEC.md apps examples primordial primordial_language.egg-info pyproject.toml setup.cfg` | PASS |
| 7 | CONTRIBUTING presence matches MANIFEST intent | `MANIFEST.in` `include pyproject.toml README.md LICENSE NOTICE SPEC.md SPEC-v1.md` (no CONTRIBUTING), `license-files = ["LICENSE", "NOTICE"]` | absent from both archives, as intended | PASS |
| 8 | Re-run of the scrutiny confinement probe (43 cases) on 3.11 and 3.15 | `probes/confine_attack_rerun.py` (`evidence/confine-rerun-py31*.log`, `evidence/confine-rerun-results-py31*.json`) | both: 43 cases, `refused_E_PACKAGE_INPUT: 31`, `tracebacks: []` (was 12 in the scrutiny run), `written_outside_output_any: []`, `planted_damaged: []`, `victim_damaged: []`; the 12 "returned" are the benign newline/backslash/tilde/`./` cases with a hash mismatch, nothing written outside | PASS; closes defect 3 |
| 9 | Installed-CLI attack from an unrelated cwd | `probes/cli_tamper_rerun.sh` (`evidence/cli-tamper.log`): venv + `pip install --no-index` of my wheel, `PYTHONPATH` unset, cwd `…/cli/unrelated-cwd`, the venv's own record tampered then restored | clean `complete` 116, exit 0, 121 entries; T1 `../`×7: exit 1 `E_PACKAGE_INPUT … escapes its directory`; T2 absolute: `E_PACKAGE_INPUT`; T3 symlinked file: `E_PACKAGE_INPUT`; **T4 NUL byte: exit 1, stdout one JSON line `E_PACKAGE_INPUT "Notice resource record is malformed (files[2].path contains a NUL byte): system-configuration-0.5.1/SOURCE.json"`, no stderr line** (was a traceback); T5 symlinked directory: `E_PACKAGE_INPUT`; restored record `cmp`-identical, `complete` 116 again; planted file intact; the only new files anywhere under scratch were my own | PASS; closes defect 3 at the CLI |
| 10 | `compile` default bundle and `--no-notices` through the installed CLI (owner item 4) | same script, `primordial compile apps/indexer.prm --output …/indexer-native --json` then `--no-notices` | default: `compiled`, `indexer-native.notices/` 121 entries, `complete` 116, `unresolved []`; **`--no-notices`: exit 0, no `.notices/` directory, `"notices": null`, `binary_sha256` `8b8f9ea4…912c` identical to the default compile** | PASS; closes defect 2 |
| 11 | `compile --help` lists the flag on both interpreters | `~/.local/bin/python3.11 -m primordial compile --help`; `.venv/bin/python …` | `[--no-notices]` in usage and `--no-notices  Do not write the third-party notice bundle beside the binary` | PASS |
| 12 | Durable `--lock` premise of the repaired test, through the installed CLI | `probes/cli_lock.sh` (`evidence/cli-lock.log`): copy of `apps/`, no lockfile | unlocked `run … --run-id add-1`: exit 1 `E_LOCK_REQUIRED "… run add-1 does not exist in this store and nothing was created"`, no store file; `lock apps/inventory.prm --json` → `created apps/primordial.lock` (modules `apputil`, `inventory`); `--lock` run 1 `paused`, run 2 `complete` `Ok` stock 12, run 3 byte-identical to run 2; **tampered lockfile (one hash char flipped) → `E_LOCK_INVALID "Lockfile hash does not match its content"`, no second store**; resuming the existing `add-1` without `--lock` is allowed (`complete`), as the owner's decision says | PASS; closes defect 1's premise |
| 13 | Lane tests, 3.11 | `PRIMORDIAL_CARGO_TARGET_DIR=… PYTHONPATH=language ~/.local/bin/python3.11 -m unittest language.tests.<t> -v` (`evidence/test_*-py311.log`) | `test_distribution` **10 OK** (24 s; includes `test_installed_durable_run_commits_once_and_inspects`, `test_malformed_records_are_refused_as_package_input`, `test_tampered_record_paths_are_confined_to_the_bundle`); `test_spdx_headers` 6 OK; `test_compile_hardening` 17 OK (174 s; `test_cli_compile_writes_the_bundle_by_default` ok); 0 skips | PASS; closes defect 1 |
| 14 | Lane tests, 3.15 | same with `.venv/bin/python` (`evidence/test_*-py315.log`) | `test_distribution` 10 OK (35 s); `test_spdx_headers` 6 OK; `test_compile_hardening` 17 OK (53 s); 0 skips | PASS |
| 15 | SPDX headers present, right syntax | independent `os.walk` scan (`evidence/spdx-scan.txt`), excluding `validation/`, `reports/`, `__pycache__/`, `target/`; first line, or second after `#!` | **106 scanned, 3 shebang files, 0 bad, 0 symlinks** (`.py` → `# SPDX-License-Identifier: Apache-2.0`, `.rs` → `// SPDX-License-Identifier: Apache-2.0`); the untracked `primordial/__main__.py.orig` is not a source file and is outside both scans | PASS |
| 16 | Guard fails when headers are removed from a copy | `rsync` of `language/` (without `target`, `__pycache__`, `reports`, evidence dirs) to `…/spdxcopy2`; baseline guard on both interpreters; `sed 1d` on `primordial/notices.py`, `primordial/native_src/src/durable.rs`, `tools/spdx_headers.py`, and line 2 of `proofs/check.py` (shebang file); guard again; `tools/spdx_headers.py --check --json --root …/spdxcopy2` (`evidence/spdxcopy2-*.log`, `evidence/spdxcopy2-check.json`) | baseline 6 OK / 6 OK; after stripping **FAILED (failures=3) on 3.11 and 3.15**: `test_every_source_file_in_scope_carries_the_header` names all four (`no header` ×3, the tool itself `misplaced` because its docstring mentions the tag), `test_header_position…`, `test_tool_check_mode…`; `--check` exit 1, `scanned 106 ok 102 compliant false`, `missing` = durable.rs, notices.py, proofs/check.py, `misplaced` = tools/spdx_headers.py. (A first copy made without `validation/` failed one scope test at baseline because that test requires the evidence tree to exist; my copy's fault, retained as `…/spdxcopy`.) | PASS |
| 17 | Fresh adversarial pass, function level, 3.11 and 3.15 | `probes/fresh_attack.py` (`evidence/fresh-attack-py31*.log`, `evidence/fresh-attack-results-py31*.json`): 56 cases over crate and `rust-std` records | **Refused `E_PACKAGE_INPUT` on both interpreters (22):** `sha256` int/null, `url` list, `ref` missing/list/`commit` int, `repository` list/missing, `files` a dict, destination intermediate directory already a symlink to outside, destination `up -> ..` symlink (victim side never written). **Benign, returned, nothing outside (26):** extra item keys, `notes` int/string, `limits` int/null (see check 18), `files` empty (→ unresolved), duplicate path, record key named `directory` (overwritten), unicode path, case-variant of a real file (APFS: copied under the record's spelling, inside the bundle), path naming a directory or `SOURCE.json` itself (hash mismatch → unresolved), 60-deep missing path. **Interpreter-dependent (8):** symlink loop and self-loop → 3.11 `E_PACKAGE_INPUT "cannot be resolved"`, 3.15 hash mismatch → unresolved (its `resolve()` swallows `ELOOP`); 1024-char name and 6000-char nested path → 3.11 `OSError ENAMETOOLONG` from `is_file()` (function level), 3.15 unresolved. `written_outside_output_any: []`, `planted_damaged: []` on both | PASS for confinement; observations 1–2 |
| 18 | Fresh pass through the CLI entry point (tampered copy of `primordial/`, `python -m primordial notices`), 3.11 and 3.15 | `probes/cli_malformed.sh` (`evidence/cli-malformed-py31*.log`) | baseline copy `complete` 116; **rust-std `limits: 5` and `limits: null` → exit 1 with a Python traceback on stderr (`for limit in stdlib['limits']: TypeError: … not iterable`) and no JSON on both interpreters** (new residual, defect A); `notes` int/string and `ref.matches_cargo_vcs_info: "no"` → `complete`; over-long path → 3.11 exit 1 JSON `E_HOST_IO "[Errno 63] File name too long"`, 3.15 exit 0 `incomplete`; symlink loop → 3.11 `E_PACKAGE_INPUT`, 3.15 `incomplete`; invalid JSON, JSON list, empty file, non-UTF-8 bytes → `E_PACKAGE_INPUT` naming the record; record is a directory → `incomplete` (`no license/notice file found`, honest); record mode 000 → `E_HOST_IO "Permission denied"`; restored copy `cmp`-identical, `complete`; no file written outside the bundle directories and the tampered copy | PASS for confinement; defect A (low) |
| 19 | Concurrency | two simultaneous installed-CLI `notices` runs to one output (`evidence/race-and-interrupt.txt`) | A `complete` exit 0 (121 entries, 2 summary files); B exit 1 `E_HOST_IO "Notice bundle output already exists"` | unchanged, PASS |
| 20 | Interruption | `kill -9` of an installed-CLI run after 0.15 s (nothing written yet) and 0.3 s | at 0.3 s: 106 crate directories, no `third-party-notices.json`/`THIRD-PARTY-NOTICES.md`, rerun to the same path `E_HOST_IO "Notice bundle output already exists"` | reproduced; open owner item (earlier defect 4), unchanged |
| 21 | Partial directory after a refusal | T1 of check 9 | 88 crate directories, no summary files; rerun refused `E_HOST_IO` | open owner item, unchanged |
| 22 | Diagnostic registry | `json.load` of `design/editor/diagnostic-codes.json`; lookups | valid; `E_PACKAGE_INPUT`, `E_LOCK_REQUIRED`, `E_HOST_IO` registered (`runtime-or-host`); the repair introduced no new code | PASS |
| 23 | Docs touched by the repair | `README.md` lines 292–297; `design/distribution.md` 109–112; `design/compile-hardening.md` 81–82; `design/licensing.md` dated repair section (line 239); `LICENSE-PROPOSAL.md` §1 item 2 | README states `compile --no-notices` skips the bundle and records `"notices": null`, binary the same (verified in check 10); the design notes record the wiring and date; LICENSE-PROPOSAL carries the "*Implemented 2026-10-27*" note (its "103 files" count is the SPDX lane's figure at that time; today 106 are in scope: observation 3) | PASS |
| 24 | Hygiene | grep for the absolute home directory over every file the repair changed and its receipt | none (the receipt's one hit is the grep pattern it quotes for this very check, not a path); `git status` shows `__main__.py.orig` untracked, mtime before the repair, not a source file, not scanned, must not be committed (the repair receipt says the same); disk 13 GiB free at the end | PASS |

## Earlier defects: closed or open

| # | Earlier finding (`licensing_closeout_scrutiny_r1`) | Re-run now | Status |
|---|---|---|---|
| 1 | `test_distribution.py::test_installed_durable_run_commits_once_and_inspects` fails `E_LOCK_REQUIRED` on both interpreters | 10/10 OK on 3.11 and 3.15 (checks 13–14); the test's new premise reproduced by hand through the installed CLI: unlocked refused with no store, `lock` created, `--lock` runs paused → Ok → identical, tampered lockfile `E_LOCK_INVALID`, resume without `--lock` allowed (check 12) | **Closed** |
| 2 | `compile --no-notices` not accepted by the CLI | parser lists it on both interpreters (check 11); installed CLI: bundle absent, `notices: null`, binary hash identical to the default compile (check 10); `test_compile_hardening` 17/17 both interpreters | **Closed** |
| 3 | Malformed record paths (NUL byte, non-string path, `files` not a list, item shape) surface as Python tracebacks | 43-case rerun: 0 tracebacks on both interpreters (check 8); NUL byte through the installed CLI: JSON `E_PACKAGE_INPUT`, empty stderr (check 9); 22 further shapes refused (check 17). Residual of the same class found: `limits` non-list in the rust-std record still ends in a traceback at the CLI (defect A) | **Closed as filed**; one residual shape (defect A, low) |
| 4 | Refused run leaves a partial output directory (owner policy, not assigned to the repair) | still observed after T1 (88 directories) and after `kill -9` (106 directories); rerun refused (checks 20–21) | **Open** (owner decision) |
| 5 | `CONTRIBUTING.md` lacks the SPDX rule; `LICENSE-PROPOSAL.md` §1 item 2 says headers are absent | CONTRIBUTING §5 rule 4 states the rule (check 1); LICENSE-PROPOSAL item 2 keeps the original text with an "*Implemented 2026-10-27*" note (check 23) | **Closed** |

Earlier open items carried from `license_scrutiny_r1` / `licensing_revalidation_r1` (unsigned provenance record; `path_remap` with redirected `HOME`) were not re-run; the repair does not touch them.

## Defects found tonight

- **A. `limits` of a `rust-std` SOURCE.json that is not a list ends in a Python traceback at the CLI** (check 18): `validate_resource_record` checks `repository`, `ref`, `files` and item shapes but not `limits` or `notes`; `stdlib_notice` returns `supplied` and `build_bundle` then runs `for limit in stdlib['limits']`, which raises `TypeError` for an int or `null` on both interpreters, with no JSON diagnostic and the partial bundle left behind. Nothing is written outside the output directory. Same category as the repaired defect 3 (bad package input not turned into a diagnostic), one field short. Low; product change required: yes (`notices.py`: require `limits` and `notes` to be lists of strings in `validate_resource_record`, same `E_PACKAGE_INPUT`; one test shape).

## Observations (not defects)

1. **Interpreter-dependent outcome for a symlink loop or an over-long path in a record** (checks 17–18): Python 3.11 refuses (`E_PACKAGE_INPUT "cannot be resolved"` for the loop; `E_HOST_IO ENAMETOOLONG` for the long path, after `__main__` maps the `OSError`), Python 3.15 reports the entry as a hash mismatch and the bundle `incomplete` with exit 0, because its `Path.resolve()` and `is_file()` swallow `ELOOP`/`ENAMETOOLONG`. Both outcomes are honest and nothing escapes; the record's own "cannot be resolved" branch is simply unreachable on 3.15 for these inputs. Worth one sentence in `design/licensing.md` if the owner wants a single behaviour; not required for the gate.
2. The function-level `OSError ENAMETOOLONG` (3.11) is raised from `Path.is_file()` inside `copy_supplied`, outside the `confined_path` guard; library callers see an `OSError`, the CLI sees `E_HOST_IO`. Not a traceback at the CLI.
3. `LICENSE-PROPOSAL.md` §1 item 2 says "103 files" received the header; 106 are in scope tonight (other lanes added sources after the SPDX lane ran). The sentence is dated and attributed, so it reads as history; the live count is the guard's.
4. `primordial/__main__.py.orig` is untracked in the working tree (mtime before the repair). Not a source file, outside the header scan, and must not be committed; the integrator should remove or ignore it.

## Limits

- One machine, one toolchain (Homebrew rustc 1.99.1, aarch64-apple-darwin); `cargo metadata --offline --locked` from the warm registry. Other targets resolve different crates and were not bundled.
- The notice bundle is produced by the Python reference tooling only; there is no native engine for it, so "both engines" does not apply to this target. The two Python interpreters were both exercised and disagree only as recorded in observation 1.
- Interruption was reproduced once at 0.3 s (check 20); with cached metadata the window is short and the result (unmarked partial directory, rerun refused) is the owner item, not new evidence.
- The `confined_path` check and the later `write_bytes` are not atomic (TOCTOU at the same trust boundary as editing the installed package data). Not exercised.
- The DCO text was not fetched (no network); `CONTRIBUTING.md` summarizes it and names the version and site.
- Full suite not run (integrator's step). Only `tests/test_distribution.py`, `tests/test_spdx_headers.py` and `tests/test_compile_hardening.py` were run, each on both interpreters; `test_compile_hardening` now has 17 tests (the repair receipt said 13; other lanes added cases since).
- Wheel/sdist hashes differ from every receipt's because other lanes changed sources since; reproducibility across roots is `test_reproducibility.py` (not this lane).
- Receipts' logs were read as claims only; every verdict above rests on commands run in this session.

## Shared record snippets

For `language/VALIDATION.md` (append to the 2026-10-27 night section, after the repair entry):

```
VAL-F-LICENSE revalidation (validator lane licensing_closeout_revalidation_r1, Claude; report
`validation/licensing_closeout_revalidation_r1/report.md`): **PASS**. The four repaired scrutiny defects
are closed with the validator's own inputs: test_distribution 10/10, test_spdx_headers 6/6,
test_compile_hardening 17/17 on 3.11 and 3.15 (no skips); the installed CLI refuses a new durable identity
without --lock, locks, runs paused → Ok, and refuses a tampered lockfile E_LOCK_INVALID; `compile
--no-notices` listed by the parser, bundle absent, binary hash identical; 43 re-run tampered-record cases
0 tracebacks, NUL byte through the installed CLI is a JSON E_PACKAGE_INPUT with empty stderr; CONTRIBUTING §5
states the SPDX rule. CONTRIBUTING matches the owner's terms and contradicts neither LICENSE
(`cfc7749b…3d30`, = HEAD), NOTICE (`a4e85088…ba04`, = HEAD) nor AGENTS.md; wheel/sdist ship LICENSE, NOTICE
and ten notice resources and omit CONTRIBUTING/tools/tests; 106/106 sources carry the header and the guard
fails 3/6 when four are stripped from a copy. Fresh pass: 56 new record shapes, nothing written outside on
either interpreter; one residual low: a rust-std record whose `limits` is not a list still tracebacks at
the CLI (`for limit in stdlib['limits']`). Open by owner decision: partial bundle directory after a refusal
or kill -9 (reproduced: 88 / 106 directories, rerun refused). Observation: symlink-loop and over-long
record paths refuse on 3.11 but read as hash mismatch → incomplete on 3.15.
```

For `language/REMEMBRANCE.md`:

```
### 2026-10-27 — Licensing closeout, revalidated

What the repair said it fixed, it fixed: the installed test asks for the lock the owner requires and I
could walk the same path by hand; the flag the owner named is parsed and changes the bundle, not the
binary; the record reader turns every shape I threw at it into one registered refusal, with one field it
forgot to look at (`limits`), which the bundle writer still trusts. The interpreters now disagree only
where the standard library disagrees with itself: 3.11 cannot resolve a symlink loop and says so, 3.15
quietly cannot find the file. Both are honest. The half-written bundle after a refusal is still waiting
for a decision, not a fix.
```

For root `BUGS_AND_ITERATIONS.md`:

```
- 2026-10-27 licensing_closeout_revalidation_r1: VAL-F-LICENSE PASS after the repair; scrutiny defects
  1–3 and 5 closed, 4 open (owner). New low: rust-std SOURCE.json `limits` non-list → TypeError traceback
  at the CLI (validate `limits`/`notes`). Observation: ELOOP/ENAMETOOLONG record paths refuse on 3.11,
  read as incomplete on 3.15.
```

For `ops/STATUS.md` / `ops/RESUME.md` (one line): VAL-F-LICENSE revalidated PASS after repair round 1;
one low residual (`limits` shape) for a repair round 2 or the integrator; partial-bundle policy still with the owner.
