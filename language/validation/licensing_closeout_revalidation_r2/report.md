# Revalidation round 2: lane `licensing_closeout_revalidation_r2`, target VAL-F-LICENSE (after `licensing_closeout_r1_repair_2`)

Validator run 2026-10-27 (night session, second machine: macOS arm64, Python 3.11.17 at
`~/.local/bin/python3.11` and 3.15.1 at `.venv/bin/python`, Homebrew rustc/cargo 1.99.1, shared Cargo
target `/private/tmp/primordial-native-readiness/target`). Branch `claude/primordial-language-continue`,
working tree with every lane's uncommitted edits; nothing committed, no git state touched, no product
file edited. Read as claims: `reports/licensing_closeout_r1.md`, `reports/licensing_closeout_r1_repair_1.md`,
`reports/licensing_closeout_r1_repair_2.md` and their evidence directories. Inputs:
`ops/contracts/VAL-F-LICENSE.md`, `ops/decisions/owner-decisions-2026-10-27.md` (Licensing 1–4), `AGENTS.md`,
`REMEMBRANCE.md` and `VALIDATION.md` latest sections, `ops/guides/validation.md`, and the earlier reports
`validation/licensing_closeout_scrutiny_r1/report.md` and `validation/licensing_closeout_revalidation_r1/report.md`
(neither modified).

My files: this report, `probes/fresh_attack_r2.py` (86 new function-level cases), `probes/cli_malformed_r2.sh`
(19 CLI runs against a tampered copy of `primordial/`), `evidence/*`. The round-1 probes
(`validation/licensing_closeout_revalidation_r1/probes/{cli_malformed.sh,confine_attack_rerun.py,fresh_attack.py}`)
were re-run unchanged from their own directory. Scratch left at `/private/tmp/licensing_closeout_revalidation_r2/`
(built wheel/sdist, tampered package copies, bundles, stripped-header copy, probe trees). All commands from
the repository root unless stated; `~` is the home directory.

## Verdict

| Target | Verdict | Basis |
|---|---|---|
| VAL-F-LICENSE | **PASS** (one new low residual, one owner item open) | Round-1 defect A is closed with my own inputs on both interpreters: a `rust-std` or crate `SOURCE.json` with `limits`/`notes` of the wrong type or a non-boolean `ref.matches_cargo_vcs_info` is now one JSON `E_PACKAGE_INPUT` line on stdout, exit 1, empty stderr (19 CLI runs per interpreter in the round-1 probe, 19 in mine), and `test_distribution` 10/10 carries the six new shapes. Nothing was written outside the output directory in 43 + 56 re-run cases and 86 new cases on either interpreter, nor through the CLI. `CONTRIBUTING.md` still states exactly the adopted terms and contradicts neither `LICENSE`, `NOTICE` nor `AGENTS.md`; `LICENSE` `cfc7749b…3d30` and `NOTICE` `a4e85088…ba04` identical to `HEAD`; wheel and sdist built with `primordial package` ship LICENSE, NOTICE and the ten notice resources and omit CONTRIBUTING, tools and tests as `MANIFEST.in` intends; 106/106 in-scope `.py`/`.rs` carry the header and the guard fails 3/6 on both interpreters when five headers are stripped from a copy. New low residual (defect B): a `SOURCE.json` nested about 1000 levels deep is a `RecursionError` traceback at the CLI on Python 3.11 (3.15's decoder is not recursive and refuses it as "not a JSON object"); nothing escapes. No release authorized or inferred. |

### Per-check table

| # | Check | Command / method | Observed | Verdict |
|---|---|---|---|---|
| 1 | `CONTRIBUTING.md` states exactly the adopted terms (owner item 2) | read against "inbound = outbound under Apache-2.0 §5 with a Developer Certificate of Origin 1.1 sign-off, no CLA, no copyright assignment"; `git status` shows it untracked (new file) | §1 "Apache-2.0 section 5 governs", quotes "without any additional terms or conditions" (present at `LICENSE` line 134), "No Contributor License Agreement", "No copyright assignment"; §2 `Signed-off-by:` certifying "Developer Certificate of Origin, Version 1.1" at developercertificate.org, summarized not copied; §3 human submitter signs off agent work, agent not a party; §5 rule 4 SPDX sentence; cites `ops/decisions/owner-decisions-2026-10-27.md` Licensing item 2 (line 7); scope `language/` only; no release authorized (lines 9–10) | PASS |
| 2 | No contradiction with `LICENSE` / `NOTICE` | hashes in checks 4–5; text comparison | §1 restates §5 of the Apache text and names the `NOTICE` copyright line as unchanged by a contribution; both scope the terms to `language/`; `LICENSE-PROPOSAL.md` §2 "Status: adopted, 2026-10-27" quotes the decision file verbatim and says `CONTRIBUTING.md` is the operative statement | PASS |
| 3 | No contradiction with `AGENTS.md` | `grep` of the test command and the Co-Authored-By rule in both files (`AGENTS.md` lines 27, 32; `CONTRIBUTING.md` lines 64, 99) | same command `python3 -m unittest discover -s language/tests -v`; same no-Co-Authored-By rule; §5.1–5.7 restate read-first, design-before-code, one canonical way and no ambient authority, records, honest boundaries, hygiene; README lines 465–469 link it | PASS |
| 4 | `LICENSE` unchanged | `shasum -a 256 language/LICENSE`; `git show HEAD:language/LICENSE \| shasum -a 256`; `git diff --stat HEAD -- language/LICENSE` | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` both; no diff | PASS |
| 5 | `NOTICE` copyright line unchanged (owner item 1) | same for `NOTICE`; text | `a4e85088ffa8f2dd186ccde45785a978b3efcfaeead19b3ecbd3a2d7e18aba04` both; line 2 `Copyright 2026 Joona Tyrninoksa`; wheel METADATA `Author: Joona Tyrninoksa`, `License-Expression: Apache-2.0`, `License-File: LICENSE`, `License-File: NOTICE` | PASS |
| 6 | Wheel and sdist | `PYTHONPATH=language ~/.local/bin/python3.11 -m primordial package --source language --output …/dist --json` (`evidence/package-cli.json`); `evidence/archive-inspection.txt` | `built`; wheel `e0d42fe1…7f91` (243,390 B, 77 members), sdist `7ee7e211…4d5a` (119 members); wheel: no `CONTRIBUTING`, no `tools/`, no tests, `licenses/LICENSE` and `licenses/NOTICE` hash-equal to the checkout, 10 `notice_resources` files (three `SOURCE.json` + seven texts), 57 `.py`/`.rs` members all with the header; sdist: no CONTRIBUTING/tools/tests/validation/reports/live-trials, no symlinks, `LICENSE`/`NOTICE` hash-equal, 14 resource entries (10 files + 4 dirs), 57 `.py`/`.rs` members with the header; top level `LICENSE MANIFEST.in NOTICE PKG-INFO README.md SPEC-v1.md SPEC.md apps examples primordial primordial_language.egg-info pyproject.toml setup.cfg` | PASS |
| 7 | CONTRIBUTING presence matches MANIFEST intent | `MANIFEST.in` `include pyproject.toml README.md LICENSE NOTICE SPEC.md SPEC-v1.md` (no CONTRIBUTING; `prune tests reports validation live-trials`), `license-files = ["LICENSE", "NOTICE"]` | absent from both archives, as intended | PASS |
| 8 | **Re-run of the round-1 probe that found defect A**, both interpreters | `sh validation/licensing_closeout_revalidation_r1/probes/cli_malformed.sh <scratch> <py>` (`evidence/cli-malformed-rerun-py311.log`, `-py315.log`) | baseline `complete` 116, stderr 0; **`std-limits-int` and `std-limits-null`: exit 1, stdout one JSON line `E_PACKAGE_INPUT "Notice resource record is malformed (limits is not a list): rust-std-1.99.1/SOURCE.json"`, stderr 0 bytes on 3.11 and 3.15** (round 1 saw tracebacks); `std-notes-int` → `notes is not a list`; `crate-notes-str` → `notes is not a list … system-configuration-0.5.1/SOURCE.json`; `crate-vcs-str` → `ref.matches_cargo_vcs_info is not a boolean` (round 1 saw `complete` for these three); invalid JSON / list / empty / non-UTF-8 → `E_PACKAGE_INPUT`; record a directory → `incomplete` (honest); mode 000 → `E_HOST_IO`; over-long path and symlink loop → 3.11 `E_HOST_IO` / `E_PACKAGE_INPUT`, 3.15 `incomplete` (observation 1, unchanged); restored record `cmp`-identical, `complete`; nothing written outside the bundle directories and the tampered copy | PASS; closes defect A |
| 9 | Re-run of the 43-case confinement probe, 3.11 and 3.15 | `…/probes/confine_attack_rerun.py` (`evidence/confine-rerun-py31*.log`) | both: 43 cases, `refused_E_PACKAGE_INPUT: 31`, `tracebacks: []`, `written_outside_output_any: []`, `planted_damaged: []`, `victim_damaged: []`; the 12 benign cases unchanged | PASS; no regression |
| 10 | Re-run of the 56-case round-1 fresh probe, 3.11 and 3.15 | `…/probes/fresh_attack.py` (`evidence/fresh-rerun-py31*.log`) | 3.11: `refused: 34` (round 1: 22 + the 4 symlink-loop refusals; the 8 `*-limits-int/null`, `*-notes-int/string` cases moved from "returned" to refused), `tracebacks: 4` = the pre-existing function-level `OSError ENAMETOOLONG` cases (observation 2, unchanged); 3.15: `refused: 30`, `tracebacks: 0`; `written_outside_output_any: []`, `planted_damaged: []` on both | PASS; closes defect A at function level |
| 11 | Lane tests, 3.11 | `PRIMORDIAL_CARGO_TARGET_DIR=… PYTHONPATH=language ~/.local/bin/python3.11 -m unittest language.tests.<t> -v` (`evidence/test_*-py311.log`) | `test_distribution` **10 OK** (23.6 s; `test_malformed_records_are_refused_as_package_input` with 19 shapes × crate/std = 38 cases, `test_tampered_record_paths_are_confined_to_the_bundle`, `test_installed_durable_run_commits_once_and_inspects`); `test_spdx_headers` 6 OK; `test_editor` 15 OK (registry completeness); 0 skips | PASS |
| 12 | Lane tests, 3.15 | same with `.venv/bin/python` (`evidence/test_*-py315.log`) | `test_distribution` 10 OK (26.6 s); `test_spdx_headers` 6 OK; `test_editor` 15 OK; 0 skips (`grep -c skipped` = 0 in every log) | PASS |
| 13 | The repaired test really asserts the six shapes | `sed -n 363,445p tests/test_distribution.py` | `limits int`/`null` → `limits is not a list`; `limits item int` → `limits[0] is not a string`; `notes int`; `notes item null` → `notes[1] is not a string`; `vcs flag string` → `ref.matches_cargo_vcs_info is not a boolean`; each applied to the crate record via `collect_package` and the std record via `stdlib_notice`, with the directory-qualified message, no output directory left, `assertEqual(2 * len(cases), index)`; no existing shape or assertion weakened compared with the round-1 report's description | PASS |
| 14 | SPDX headers present, right syntax | independent `os.walk` scan (`evidence/spdx-scan.txt`), excluding only `validation/`, `reports/`, `__pycache__/`, `target/` (not `out/`); first line, or second after `#!` | **106 scanned (76 `.py`, 30 `.rs`), 3 shebang files, 0 bad, 0 symlinks**; `language/out/` (git-ignored, excluded by the tool's name rule) holds only `.lock`/`.sqlite` files from another validator, no sources, so the tool's exclusion hides nothing today; `primordial/__main__.py.orig` is untracked and not a source file (observation 4, unchanged) | PASS |
| 15 | Guard fails when headers are removed from a copy | `rsync` of `language/` (without `target`, `__pycache__`, `reports`, `.venv`) to `…/spdxcopy`; baseline guard 6 OK on 3.11; `sed 1d` on `primordial/notices.py`, `primordial/native_src/src/durable.rs`, `primordial/__init__.py`, `benchmarks/baseline/src/common.rs`, and line 2 of `proofs/check.py` (shebang file); guard again; `tools/spdx_headers.py --check --json --root …/spdxcopy` (`evidence/spdxcopy-stripped-py31*.log`, `evidence/spdxcopy-check.json`) | after stripping **FAILED (failures=3) on 3.11 and 3.15**: `test_every_source_file_in_scope_carries_the_header` names all five `(no header)`, `test_header_position_is_line_one_or_after_a_shebang`, `test_tool_check_mode_through_the_real_command`; `--check` exit 1, `scanned 106 ok 101 compliant false`, `missing` = the five files, `misplaced []` | PASS |
| 16 | **Fresh adversarial pass, function level, 3.11 and 3.15** | `probes/fresh_attack_r2.py` (`evidence/fresh-r2-py31*.log`, `evidence/fresh-r2-results-py31*.json`): 86 cases (43 shapes × crate and `rust-std`) | **Refused `E_PACKAGE_INPUT` on both (3.11: 42, 3.15: 46):** `limits` dict / string / `[["nested"]]` / `[true]` / `[{"text":…}]`; `notes` dict / nested / `[false]`; `ref.matches_cargo_vcs_info` `0`, `1`, `null`, `"true"`, `[true]`; `path` `true` / `1.5`; whole-record atomicity (two good entries then `../../planted.txt`, or then `path: null` → refused, **no output directory created**); pre-existing destination symlink pointing at a sibling crate directory inside the bundle (`escapes its directory`, nothing written); JSON with BOM, trailing garbage, duplicate `files` key (last wins → `files is not a list`). **Benign, returned, nothing outside (36):** `limits` `[]` (caveat silently absent), 1000 × 10 kB limits, control characters in a limit, `ref.matches_cargo_vcs_info` removed (default `True`), extra `ref`/top-level keys, newline in `ref.kind`, empty `commit`/`url`/`repository`, sha uppercase or wrong length (hash mismatch → unresolved), schema/version/package mismatch (`None` → "no license/notice file found"), `NaN` schema, 5 MB `repository` string. **Interpreter-dependent:** JSON nested 1000 or 100,000 deep → **3.11 `RecursionError` (3 shapes × 2 kinds), 3.15 refused "not a JSON object" or, for a deep value under a matching schema, inert → `None`** (defect B). **Function-level preconditions only:** pre-existing hard link at the destination path → `write_bytes` writes through it and the linked victim file changes (observation 5); pre-existing directory at the destination file path → `IsADirectoryError` (`OSError`, `E_HOST_IO` at the CLI). `planted_damaged: []`; `written_outside_output_any` = the two hard-link cases only; the probe's `victim_damaged` list is a cascade from that one case (the victim is not restored between cases); the per-case `written_outside_output` field is the precise indicator | PASS for confinement; defect B (low); observation 5 |
| 17 | **Fresh pass through the CLI entry point**, tampered copy of `primordial/`, `python -m primordial notices --json`, 3.11 and 3.15 | `probes/cli_malformed_r2.sh` (`evidence/cli-r2-py311.log`, `-py315.log`) | baseline `complete` 116 (119 entries, both resource dirs); `std` `limits` dict / string → `E_PACKAGE_INPUT (limits is not a list)`; `[["nested"]]`, `[true]` → `(limits[0] is not a string)`; `limits: []` → `complete` with the rust-std caveat absent; `notes` dict → `(notes is not a list)`; crate `limits: 5` → refused too; `ref.matches_cargo_vcs_info` `1` / `null` / `"true"` → `(… is not a boolean)`; `path: true` → `(files[2].path is not a string)`; `std` good entries then `../../../planted.txt` → `escapes its directory`, **no `rust-std-1.99.1/` directory in the bundle, no planted copy anywhere**; BOM, trailing garbage → `not valid JSON`; **deep JSON (1000-deep array, 1000-deep value under a matching schema, 100,000-deep array): 3.11 exit 1, empty stdout, stderr 2.5 kB traceback ending `RecursionError: maximum recursion depth exceeded while decoding a JSON array`; 3.15 exit 1 JSON `E_PACKAGE_INPUT (not a JSON object)` for the arrays and exit 0 `incomplete` for the deep value**; every refusal stderr 0 bytes except the 3.11 recursion cases; restored copy `cmp`-identical, `complete`; "files written outside bundle dirs and pkg": none | PASS for confinement; defect B (low) |
| 18 | Concurrency | two simultaneous checkout-CLI `notices` runs to one output (`evidence/race.txt`) | A `E_HOST_IO "Notice bundle output already exists"` exit 1; B `complete` (121 entries, 2 summary files) | unchanged, PASS |
| 19 | Interruption | `kill -9` of a checkout-CLI run after 0.35 s (`evidence/race.txt`) | killed during `cargo metadata`, nothing written yet, rerun `complete`; not reproduced at this timing tonight (round 1 reproduced it at 0.3 s). The same end state is reached deterministically through a refusal: see check 20 | INCOMPLETE (not needed for the verdict; owner item) |
| 20 | Partial directory after a refusal | `ls` of the bundles left by checks 8 and 17 | `bundle-std-limits-int`: 116 crate directories, no `THIRD-PARTY-NOTICES.md`/`third-party-notices.json`; `bundle-crate-vcs-str`: 88 directories, no summary; rerun to the same path refused `E_HOST_IO` | open owner item, unchanged |
| 21 | Diagnostic registry | `json.load` of `design/editor/diagnostic-codes.json`; lookups | valid (154 codes); `E_PACKAGE_INPUT`, `E_HOST_IO`, `E_LOCK_REQUIRED` registered; the repair introduced no new code (`test_editor` 15/15 both interpreters) | PASS |
| 22 | Design note and receipt evidence | `design/licensing.md` line 267 "Repair round 2 after `licensing_closeout_revalidation_r1`"; receipt evidence read as claims | the note records root cause (copier fields validated, writer fields not), the rule, what stays allowed and the open owner item; `reports/licensing_closeout_r1_repair_2/before.log` shows 6 `TypeError` lines, `after.log` 4 `limits is not a list` lines, `after-test_distribution-py311.log` 10 OK: consistent with what I observed, not relied on | PASS |
| 23 | Hygiene | grep for the absolute home directory over `notices.py`, `test_distribution.py`, `design/licensing.md`, `CONTRIBUTING.md`, `LICENSE-PROPOSAL.md`, the repair-2 receipt and its evidence directory, and my own files; `git status`; `df` | no home paths (two of my evidence files had the path from the probe's own output; scrubbed to `~`); `__main__.py.orig` still untracked (must not be committed); disk 5 GiB free at the end (other lanes build concurrently; nothing of mine deleted) | PASS |

## Earlier defects: closed or open

| # | Earlier finding | Source | Re-run now | Status |
|---|---|---|---|---|
| A | rust-std `SOURCE.json` with `limits` not a list ends in a `TypeError` traceback at the CLI (`for limit in stdlib['limits']`); `notes` / `ref.matches_cargo_vcs_info` of the wrong type silently accepted | `licensing_closeout_revalidation_r1` defect A (low) | Round-1 probe re-run: `limits: 5` / `null` → JSON `E_PACKAGE_INPUT (limits is not a list)`, stderr 0 bytes on 3.11 and 3.15; `notes` int/string and `"no"` vcs flag → refused (check 8). My 86 new shapes: dict / string / nested / bool-item limits and notes, `0`/`1`/`null`/`"true"`/list vcs flag all refused on both interpreters, at function level (check 16) and through the CLI (check 17). `test_distribution` 10/10 with the six shapes on both interpreters (checks 11–13) | **Closed** |
| 1–3, 5 | scrutiny defects: durable test premise, `--no-notices` wiring, malformed-record tracebacks, SPDX sentence in CONTRIBUTING | `licensing_closeout_scrutiny_r1`, closed in round 1 | not re-run beyond `test_distribution` 10/10 (covers 1), the 43-case and 56-case probes (cover 3) and check 1 (covers 5); `compile --no-notices` (2) was verified in round 1 and the repair-2 lane changed nothing it touches | **Closed** (as in round 1) |
| 4 | Refused run leaves a partial output directory (owner policy) | `licensing_closeout_scrutiny_r1` defect 4 | still observed: 116 / 88 directories, no summary files, rerun refused (check 20) | **Open** (owner decision) |
| obs 1–2 | symlink loop / over-long record path refuse on 3.11, read as hash mismatch → `incomplete` on 3.15; function-level `OSError ENAMETOOLONG` on 3.11 | round-1 observations | unchanged (checks 8, 10) | unchanged, not a defect |

Earlier open items carried from `license_scrutiny_r1` / `licensing_revalidation_r1` (unsigned provenance record; `path_remap` with redirected `HOME`) were not re-run; the repair does not touch them.

## Defects found tonight

- **B. A `SOURCE.json` nested about 1000 levels deep is a Python `RecursionError` traceback at the CLI on Python 3.11** (checks 16–17): `supplied_resource` catches `(ValueError, UnicodeDecodeError)` around `json.loads`, but 3.11's recursive JSON decoder raises `RecursionError` for deep nesting (`[` × 1000 is enough), which neither that handler nor `__main__`'s `(Diagnostic, OSError, sqlite3.Error)` catches; exit 1, empty stdout, traceback on stderr, partial bundle left. Python 3.15's decoder is not recursive, so there the same bytes are refused as `E_PACKAGE_INPUT (not a JSON object)` or, for a deep value under a matching schema, read inertly. Nothing is written outside the output directory. Same class as the repaired defects 3 and A (bad package input not turned into a diagnostic), one exception type short; `__main__.py` line 134 already catches `RecursionError` for host input JSON (`E_INPUT`), so the pattern exists in the codebase. Low; product change required: yes (`notices.py`: add `RecursionError` to the `json.loads` handler in `supplied_resource`, same `E_PACKAGE_INPUT "not valid JSON"`; one test shape, which must assert the refusal on both interpreters since only 3.11 reaches the recursion limit).

## Observations (not defects)

1. Interpreter-dependent outcome for a symlink loop or an over-long record path (round-1 observation, unchanged): 3.11 refuses, 3.15 reports a hash mismatch and `incomplete`. Both are honest; nothing escapes.
2. Function-level `OSError ENAMETOOLONG` on 3.11 from `Path.is_file()` inside `copy_supplied` (round-1 observation, unchanged); the CLI maps it to `E_HOST_IO`.
3. `LICENSE-PROPOSAL.md` §1 item 2 still says "103 files" received the header; 106 are in scope tonight. Dated and attributed, it reads as history; the live count is the guard's.
4. `primordial/__main__.py.orig` is untracked in the working tree, not a source file, outside the header scan; must not be committed.
5. **Pre-existing entries in the destination directory are not re-checked for hard links or directories** (check 16): with an output directory that already exists and contains a hard link at a record's destination path, `copied.write_bytes` writes through the link and the linked file outside the bundle changes; a directory at that path raises `IsADirectoryError`. `confined_path` resolves symlinks (a symlink there is refused) but a hard link is indistinguishable by path. Through `primordial notices` the precondition is unreachable (`build_bundle` refuses an existing output and creates it itself), so this is only the TOCTOU window between `mkdir` and the writes, which every earlier report lists as a limit at the same trust boundary as editing the installed package data. Recorded as a limit, not a defect; a library caller who passes a pre-existing `output` to `collect_package` should know it.
6. Content-level tampering of a record is not and cannot be detected (e.g. `limits: []` silently drops the rust-std caveat; a `|` or newline inside a limit changes the Markdown table; `ref.matches_cargo_vcs_info` removed defaults to `True`). The shipped records are covered by `test_distribution` (`std['limits']` must be non-empty; `system-configuration-sys` must carry `false`); the trust boundary is the package data itself.
7. Scratch grew to several hundred MB (the 10 MB `limits` and 5 MB `repository` cases, 86 resource copies, bundles); left in place per the lane rules.

## Limits

- One machine, one toolchain (Homebrew rustc 1.99.1, aarch64-apple-darwin); `cargo metadata --offline --locked` from the warm registry. Other targets resolve different crates and were not bundled.
- The notice bundle is produced by the Python reference tooling only; there is no native engine for it, so "both engines" does not apply to this target. The two Python interpreters were both exercised and disagree only where their standard libraries differ (observations 1–2, defect B).
- Interruption was not reproduced at 0.35 s tonight (the run was still in `cargo metadata`); the partial-directory end state was observed deterministically through refusals instead.
- The `confined_path` check and the later `write_bytes` are not atomic (TOCTOU, observation 5). Not raced.
- The DCO text was not fetched (no network); `CONTRIBUTING.md` summarizes it and names the version and site.
- Full suite not run (integrator's step). Only `tests/test_distribution.py`, `tests/test_spdx_headers.py` and `tests/test_editor.py` were run, each on both interpreters; `tests/test_compile_hardening.py` (17/17 in round 1) was not re-run because repair round 2 changed nothing it covers.
- Wheel/sdist hashes differ from every receipt's and from round 1's because other lanes changed sources since; reproducibility across roots is `test_reproducibility.py` (not this lane).
- My `fresh_attack_r2.py` does not restore the victim file between cases, so its `victim_damaged` summary is a cascade from the single hard-link case; the per-case `written_outside_output` field (two hard-link cases only) is the precise record. Retained as is rather than re-run with a fix, since the per-case data already answers the question.
- Receipts' logs were read as claims only; every verdict above rests on commands run in this session.

## Shared record snippets

For `language/VALIDATION.md` (append to the 2026-10-27 night section, after the repair round 2 entry):

```
VAL-F-LICENSE revalidation round 2 (validator lane licensing_closeout_revalidation_r2, Claude; report
`validation/licensing_closeout_revalidation_r2/report.md`): **PASS**. Round-1 defect A closed with the
validator's own inputs on 3.11 and 3.15: `limits`/`notes` of any wrong shape (int, null, dict, string, nested
list, bool item) and a non-boolean `ref.matches_cargo_vcs_info` (0, 1, null, "true", list, "no") are one JSON
`E_PACKAGE_INPUT` line with empty stderr at the CLI, for crate and rust-std records alike; test_distribution
10/10, test_spdx_headers 6/6, test_editor 15/15 on both interpreters (no skips). Round-1 probes re-run: 43 cases
0 tracebacks, 56 cases 34/30 refused, nothing written outside; 86 new function-level and 19 CLI shapes, nothing
written outside, whole-record atomicity holds (good entries then an escape → no directory created), a destination
symlink into a sibling crate directory is refused. CONTRIBUTING matches the owner's terms and contradicts neither
LICENSE (`cfc7749b…3d30`, = HEAD), NOTICE (`a4e85088…ba04`, = HEAD) nor AGENTS.md; wheel/sdist ship LICENSE,
NOTICE and ten notice resources and omit CONTRIBUTING/tools/tests; 106/106 sources carry the header and the guard
fails 3/6 when five are stripped from a copy. New low (defect B): a SOURCE.json nested ~1000 deep is a
RecursionError traceback at the CLI on 3.11 (3.15 refuses it as not a JSON object); `supplied_resource` should
catch RecursionError like `__main__` does for host inputs. Open by owner decision: partial bundle directory after
a refusal (116 / 88 directories, rerun refused). Limit recorded: a pre-existing hard link at a destination path
is written through (function-level precondition; TOCTOU only through the CLI).
```

For `language/REMEMBRANCE.md`:

```
### 2026-10-27 — Licensing closeout, revalidated twice

The second repair did what the first validator asked: the record is now checked for every reader, not only the
first, and every wrong shape I could think of for the writer's fields comes back as the one registered refusal
on both interpreters. What remains is the oldest kind of gap: the JSON decoder itself, which on 3.11 gives up
on deep nesting with an exception nobody in this module expected, while 3.15 reads the same bytes without
blinking. Nothing escapes either way. The half-written bundle after a refusal still waits for a decision.
```

For root `BUGS_AND_ITERATIONS.md`:

```
- 2026-10-27 licensing_closeout_revalidation_r2: VAL-F-LICENSE PASS after repair round 2; defect A closed on
  3.11 and 3.15. New low B: deeply nested SOURCE.json → RecursionError traceback at the CLI on 3.11 only
  (catch RecursionError in notices.supplied_resource). Open: partial bundle dir after a refused run (owner).
  Limit: pre-existing hard link at a destination path is written through (TOCTOU only via the CLI).
```

For `ops/STATUS.md` / `ops/RESUME.md` (one line): VAL-F-LICENSE revalidated PASS after repair round 2 (defect A
closed on both interpreters); one low residual (3.11 RecursionError on a deeply nested record) for a third repair
round or the integrator; partial-bundle policy still with the owner.

Evidence note: `evidence/fresh-r2-py31*.log` and `evidence/fresh-r2-results-py31*.json` were post-processed to
truncate string fields longer than 2000 characters (the 5 MB `repository` string of the `*-json-huge-string-field`
cases reached the `notice_source` label); each truncation is marked in place. Counts, outcomes and codes are untouched.
