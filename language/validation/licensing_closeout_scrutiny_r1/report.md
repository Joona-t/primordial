# Independent validation: lane `licensing_closeout_scrutiny_r1`, target VAL-F-LICENSE (after the licensing closeout)

Validator run 2026-10-27 (night session, second machine: macOS arm64, Python 3.11.17 at
`~/.local/bin/python3.11` and 3.15.1 at `.venv/bin/python`, Homebrew rustc/cargo 1.99.1, shared Cargo
target `/private/tmp/primordial-native-readiness/target`). Branch `claude/primordial-language-continue`,
working tree with every lane's uncommitted edits; nothing committed, no git state touched, no product
file edited. Receipts read as claims: `reports/licensing_closeout_r1.md` (+ evidence directory) and
`reports/spdx_headers_r1.md` (+ evidence directory). Inputs: `ops/contracts/VAL-F-LICENSE.md`,
`ops/decisions/owner-decisions-2026-10-27.md` (Licensing items 1–4), `AGENTS.md`, `REMEMBRANCE.md` and
`VALIDATION.md` latest sections, `ops/guides/validation.md`, the two earlier reports
`validation/license_scrutiny_r1` and `validation/licensing_revalidation_r1`.

My files: this report, `probes/confine_attack.py`, `probes/cli_tamper.sh`, `evidence/*`. Scratch left at
`/private/tmp/licensing_closeout_scrutiny_r1/` (built wheel/sdist, venv, bundles, tampered resource copies,
stripped-header copy of `language/`). All commands from the repository root unless stated; `~` is the home
directory.

## Verdict

| Target | Verdict | Basis |
|---|---|---|
| VAL-F-LICENSE | **PASS** (open items below, none blocking) | Owner's recorded decisions (Apache-2.0 2026-10-26; items 1–4 of 2026-10-27) are implemented as the files say: `CONTRIBUTING.md` states exactly the adopted terms and contradicts neither `LICENSE`, `NOTICE` nor `AGENTS.md`; `LICENSE` SHA-256 `cfc7749b…3d30` and `NOTICE` `a4e85088…ba04` are byte-identical to `HEAD`; a wheel and sdist I built with the real `package` command carry LICENSE, NOTICE and all ten notice resources and omit `CONTRIBUTING.md`, `tools/` and `tests/` as `MANIFEST.in`/`pyproject.toml` intend; 43 tampered-record attacks (function level) and 5 through the installed CLI wrote nothing outside the output directory, and every genuine escape was refused with the registered `E_PACKAGE_INPUT`; the pre-fix escape reproduces against `HEAD`'s `notices.py`; all 105 in-scope `.py`/`.rs` files carry the header in the right comment syntax and the guard test fails (3 of 6) when two headers are stripped from a copy. No release authorized or inferred. |

### Per-check table

| # | Check | Command / method | Observed | Verdict |
|---|---|---|---|---|
| 1 | `CONTRIBUTING.md` states exactly the adopted terms | Read against owner item 2: "inbound = outbound under Apache-2.0 §5 with a Developer Certificate of Origin 1.1 sign-off, no CLA, no copyright assignment" | §1: Apache-2.0 section 5 governs, quotes "without any additional terms or conditions" (present at `LICENSE` line 134), "No Contributor License Agreement", "No copyright assignment"; §2: `Signed-off-by:` on every commit certifying "Developer Certificate of Origin, Version 1.1" at developercertificate.org (site checked: it publishes "Developer Certificate of Origin / Version 1.1"); cites the decision file and `LICENSE-PROPOSAL.md` §2; scope `language/` only; no publication/release authorized | PASS |
| 2 | No contradiction with `LICENSE` | §1 quotes §5 of the Apache text; no added terms | consistent | PASS |
| 3 | No contradiction with `NOTICE` | `NOTICE` line 2 `Copyright 2026 Joona Tyrninoksa`; scope paragraph | CONTRIBUTING §1 names the same line and says it is not changed by a contribution; both scope the terms to `language/`; dates (license 2026-10-26, terms 2026-10-27) consistent | PASS |
| 4 | No contradiction with `AGENTS.md` | `AGENTS.md`: no Co-Authored-By; attribution descriptive; read first; research/plan before code; one canonical syntax; no ambient authority; full suite command; update records; preserve failed experiments; checker != execution, tests != proof, provenance != truth | CONTRIBUTING §3 (no Co-Authored-By, agent not a party), §5.1–5.7 restate each rule with the same test command `python3 -m unittest discover -s language/tests -v`; nothing contradicts | PASS |
| 5 | Owner item 1: copyright line unchanged | `shasum -a 256 language/NOTICE`; `git show HEAD:language/NOTICE \| shasum`; `grep Copyright` | `a4e85088ffa8f2dd186ccde45785a978b3efcfaeead19b3ecbd3a2d7e18aba04` both; line 2 `Copyright 2026 Joona Tyrninoksa`; `pyproject.toml` `authors = [{ name = "Joona Tyrninoksa" }]`, wheel METADATA `Author: Joona Tyrninoksa`, `License-Expression: Apache-2.0` | PASS |
| 6 | `LICENSE` unchanged | `shasum -a 256 language/LICENSE`; `git show HEAD:language/LICENSE \| shasum`; `git diff --stat` | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` both; no diff | PASS |
| 7 | Wheel and sdist | `PYTHONPATH=language ~/.local/bin/python3.11 -m primordial package --source language --output /private/tmp/licensing_closeout_scrutiny_r1/dist --json` (`evidence/package-cli.json`), then `evidence/archive-inspection.txt` | `status built`; wheel `047de919…e48e` (227,581 B, 76 members), sdist `eafed035…c16f` (118 members); wheel: `CONTRIBUTING` absent, `tools/` absent, tests absent, `licenses/LICENSE` and `licenses/NOTICE` hash-equal to the checkout, 10 `notice_resources` files, 56 `.py`/`.rs` members all with the header in lines 1–2; sdist: `CONTRIBUTING` absent, `tools/` absent, tests absent, `LICENSE`/`NOTICE` hash-equal, 10 resource files, no symlinks, top level = `LICENSE MANIFEST.in NOTICE PKG-INFO README.md SPEC-v1.md SPEC.md apps examples primordial primordial_language.egg-info pyproject.toml setup.cfg` | PASS |
| 8 | CONTRIBUTING presence matches MANIFEST intent | `MANIFEST.in` `include pyproject.toml README.md LICENSE NOTICE SPEC.md SPEC-v1.md` (no CONTRIBUTING); `license-files = ["LICENSE", "NOTICE"]` | absent from both archives, as intended; the receipt did not state this, I did | PASS |
| 9 | Pre-fix defect is real | `git show HEAD:language/primordial/notices.py` into a scratch copy of `primordial/`, `..` record entry (`evidence/prefix-notices-reproduction.txt`) | `HEAD code: returned, files ['LICENSE-MIT', 'LICENSE-APACHE', '../../planted.txt'] unresolved []`; `planted copy written beside the output dir: True` | reproduced |
| 10 | Confinement, function level | `probes/confine_attack.py` (`evidence/confine-attack-results.json`): 43 cases over crate and `rust-std` records with a planted file outside and a fresh resource copy per case | **Refused `E_PACKAGE_INPUT`, nothing written outside, no output dir left (both kinds):** `../` climb, absolute path, symlinked file, symlinked directory, `..` after a symlinked directory, hidden `a/../..`, trailing slash, `.` alone, empty path, resource root reached through a symlink (two shapes), pre-existing destination symlink pointing at a victim (victim intact). **Benign, stayed inside, hash mismatch → unresolved:** `LICENSE-MIT\n`, backslash path, `~/planted.txt`, `./LICENSE-MIT`. **Python tracebacks instead of a Diagnostic (nothing written outside):** NUL byte (`ValueError: embedded null byte`), path not a string (int/list/None → `TypeError`), `files` not a list, item missing `path`/`sha256`, item not a dict (`KeyError`/`TypeError`). `written_outside_output_any: []`, `planted_damaged: []` | PASS for escapes; defect 3 (low) |
| 11 | Confinement, installed CLI from an unrelated cwd | `probes/cli_tamper.sh` (`evidence/cli-tamper.log`): venv + `pip install --no-index` of my wheel, `PYTHONPATH` unset, cwd `…/cli/unrelated-cwd`, the venv's own `notice_resources` tampered then restored | clean: `complete`, 116, exit 0, 121 entries. T1 `../…/planted.txt` (7 levels): exit 1 `E_PACKAGE_INPUT … system-configuration-0.5.1/../../../../../../../planted.txt`; T2 absolute: exit 1 `E_PACKAGE_INPUT`; T3 symlink `LINK` → planted: exit 1 `E_PACKAGE_INPUT`; T5 symlinked directory `dirlink/planted.txt`: exit 1 `E_PACKAGE_INPUT`; T4 NUL byte: exit 1 with a **Python traceback on stderr and no JSON** (defect 3). The only new files anywhere under scratch were my own (`planted.txt`, the tampered `SOURCE.json`, my symlinks); the planted text was intact at the end. Restored record `cmp`-identical; `complete` 116 again | PASS (defect 3 low) |
| 12 | Partial directory after a refusal | T1 output after refusal; rerun T1b | 88 crate directories, no `THIRD-PARTY-NOTICES.md`/`third-party-notices.json`; rerun → `E_HOST_IO "Notice bundle output already exists"` | confirmed as receipt's Left Undone; open item 4 |
| 13 | Concurrency | two simultaneous installed-CLI runs to one output | A `complete` exit 0 (121 entries); B `E_HOST_IO "Notice bundle output already exists"` exit 1 | unchanged from revalidation |
| 14 | Interruption | `kill -9` 1.2 s after start | run had already completed (cached `cargo metadata`); not reproduced tonight | INCOMPLETE (not needed for the verdict) |
| 15 | Lane test file, 3.11 | `PYTHONPATH=language ~/.local/bin/python3.11 -m unittest language.tests.test_distribution -v` (`evidence/test-distribution-py311.log`) | **9 run, 8 OK, 1 FAIL**: `test_installed_durable_run_commits_once_and_inspects` → `E_LOCK_REQUIRED "A new durable run identity requires --lock with a verified lockfile; run add-1 does not exist in this store and nothing was created"`; the new `test_tampered_record_paths_are_confined_to_the_bundle` and `test_output_claimed…` pass | defect 1 |
| 16 | Lane test file, 3.15 | same with `.venv/bin/python` (`evidence/test-distribution-py315.log`) | identical 8/9, same failure | defect 1 |
| 17 | SPDX headers present, right syntax | independent scan (`find … -name '*.py' -o -name '*.rs'`, excluding `validation/`, `reports/`, `__pycache__/`, `target/`; first line, or second after `#!`) | 105 files scanned, 3 shebang files, **0 bad**; `.py` → `# SPDX-License-Identifier: Apache-2.0`, `.rs` → `// SPDX-License-Identifier: Apache-2.0`; no symlinks and no `target`/`out`/`dist`/`.venv` directories under `language/` outside caches, so the tool's name-based exclusion hides nothing today | PASS |
| 18 | Guard test exists and passes | `… -m unittest language.tests.test_spdx_headers -v` on 3.11 and 3.15 (`evidence/test-spdx-headers-py3*.log`); `tools/spdx_headers.py --check --json` (`evidence/spdx-check.json`) | 6 OK / 6 OK; `scanned 105, ok 105, compliant true` | PASS |
| 19 | Guard fails when a header is removed from a copy | `rsync` of `language/` to `/private/tmp/licensing_closeout_scrutiny_r1/spdxcopy` (excluding `target`, `__pycache__`, `reports`, evidence); `sed -i '' 1d` on `primordial/notices.py` and `primordial/native_src/src/durable.rs`; guard test in the copy | baseline 6 OK; after removal **FAILED (failures=3)**: `test_every_source_file_in_scope_carries_the_header` lists both paths `(no header)`, `test_header_position…` and `test_tool_check_mode…` fail; `--check` exit 1 naming both files | PASS |
| 20 | Guard evasion attempts | fixture tree `evidence/guard-defeat-fixture.json`: header on line 3 after blank lines, trailing spaces, `Apache-2.0 OR MIT`, `#SPDX` without space, lowercase, header after docstring, `/* … */` block in Rust, shebang + blank + header, shebang + `coding` line, CRLF header, symlinked `.py`, `.py` without header under `sub/`, `.rs` under `target/`, `.py` under `out/` and `dist/` | all header variants flagged `misplaced`/`missing` (only the CRLF file is `ok`); `coding` file `refused`; the symlinked `.py` is skipped silently and files under `target/`, `out/`, `dist/` are not scanned (11 scanned) | PASS; scope limit recorded below |
| 21 | Owner item 4 (adjacent, other lane) | installed CLI `compile apps/indexer.prm --output …/indexer-native --json`; then `--no-notices` | `compiled`, `indexer-native.notices/` written beside the binary, `complete`, 116, `unresolved []`; **`--no-notices` → exit 2 `primordial: error: unrecognized arguments: --no-notices`**: `distribution_cli.configure_compile` defines the flag but `__main__.py` never calls it (`reports/compile_hardening_r1.md` Left Undone says so) | defect 2 (other lane) |
| 22 | Diagnostic registry | `grep E_PACKAGE_INPUT design/editor/diagnostic-codes.json` | registered (`runtime-or-host`); no new code introduced by the closeout | PASS |
| 23 | Receipt hygiene | grep for the absolute home directory over `reports/licensing_closeout_r1*`, `reports/spdx_headers_r1*`, `CONTRIBUTING.md` | none; `design/licensing.md` has the dated closeout section (line 151) | PASS |

## Earlier defects: closed or open

| # | Earlier finding | Source | Re-run now | Status |
|---|---|---|---|---|
| 1 | `notices.py` `copy_supplied` does not confine `SOURCE.json` paths; `..` entry copied outside the bundle with status complete | `licensing_revalidation_r1` §7.1 (low) | Reproduced against `HEAD`'s file (check 9); refused `E_PACKAGE_INPUT` with nothing written outside in 43 function-level and 5 CLI cases including the receipt-suggested symlinked base, trailing slash and symlinked resource root (checks 10–11); new test fails on the old code per the receipt's log and passes now (checks 15–16) | **Closed** |
| 2 | Interrupted run leaves an unmarked partial directory | `license_scrutiny_r1` §7.3 (observation) | Now also reachable by a refused record: 88 crate directories, no summary file, rerun refused (check 12). Receipt records it as Left Undone awaiting an owner policy | **Open** (owner decision) |
| 3 | Unsigned provenance record: a consistent rewrite of hash and bytes passes | `license_scrutiny_r1` §7.4 (limit) | Not re-run; confinement does not change it (the receipt says the same) | **Open** (stated limit) |
| 4 | Owner points unanswered (copyright holder, SPDX headers, bundle on compile) | `license_scrutiny_r1` §7 | All answered in the decision file; items 1–3 verified implemented here; item 4 default behaviour verified, `--no-notices` flag not wired (defect 2) | **Closed** except the flag |
| 5 | `path_remap` home-path edge with redirected `HOME` | `licensing_revalidation_r1` §7.2 (observation) | Not re-run (not touched by the closeout) | unchanged |

## Defects found tonight

1. **`tests/test_distribution.py::test_installed_durable_run_commits_once_and_inspects` fails on both interpreters** with `E_LOCK_REQUIRED` (checks 15–16). The durable-policy lane implemented the owner's "Require --lock for new identities", and this test still mints `add-1` without `--lock`. The closeout receipt's "9 tests, OK" is not reproducible in the current tree (the SPDX receipt already reported 8/9). Medium: the licensing lane's test file fails in the integrator's full suite. Fix belongs to the durable-policy lane or integrator (a lockfile for `apps/inventory.prm` in the installed-CLI work directory plus `--lock`); not a licensing-content defect. Product change required: yes (test).
2. **`compile --no-notices` is not accepted by the CLI** (check 21): owner item 4 says the bundle is written "unless `--no-notices` is passed"; the default bundle works, the flag is defined in `distribution_cli.configure_compile` but `__main__.py` neither calls it nor passes `notices=` to `compile_program`. `reports/compile_hardening_r1.md` records this honestly as Left Undone with the exact two-line wiring. Medium, other lane's file; product change required: yes (`primordial/__main__.py`, plus a CLI test).
3. **Malformed record paths surface as Python tracebacks, not `E_PACKAGE_INPUT`** (checks 10–11): a NUL byte in `files[].path` raises `ValueError` from `Path.resolve()` inside `confined_path`; a non-string path (`int`, `list`, `None`) raises `TypeError` from `Path()`; a record whose `files` is not a list or whose item lacks `path`/`sha256` raises `TypeError`/`KeyError`. Through the installed CLI the NUL case exits 1 with a traceback on stderr and no JSON diagnostic (`__main__` catches only `Diagnostic`, `OSError`, `sqlite3.Error`). Nothing is written outside the output directory in any of these, so the confinement claim holds; this is the receipt's own "bad package input" category not fully turned into a diagnostic (the receipt's guidance named NUL bytes as untested). Low; product change required: yes (`notices.py`: wrap `Path(relative)`/`resolve()` in `confined_path`, validate record shape, same `E_PACKAGE_INPUT`).
4. **Refused run leaves a partial output directory** (check 12). Same behaviour as an interruption; undocumented in the README's notices sentences. Low; owner policy choice (delete on refusal, or document). Product change required: no until the owner decides (then either code or one README sentence).
5. **`CONTRIBUTING.md` does not yet state the SPDX header rule**, and `LICENSE-PROPOSAL.md` §1 item 2 still says "Source files carry no SPDX header" above a status note saying the item is implemented by another lane. Both lanes left the one-sentence snippets in their receipts for the integrator. Low, documentation only; not a contradiction with LICENSE/NOTICE/AGENTS.md. Product change required: yes (two doc sentences).

## Limits

- One machine, one toolchain (Homebrew rustc 1.99.1, aarch64-apple-darwin); `cargo metadata --offline --locked` from the warm registry. Other targets resolve different crates and were not bundled.
- Interruption mid-bundle was not reproduced tonight: with cached metadata the run finishes in about a second (check 14). The partial-directory behaviour was observed through the refusal path instead.
- The SPDX guard's scope is by directory name (`validation`, `reports`, `__pycache__`, `target`, `out`, `.venv`, `dist`, `.git`) and skips symlinks (check 20). A product source placed under a directory with one of those names, or committed as a symlink, would not be checked. Today no such file exists under `language/` (checked), so this is a guard limit, not a defect.
- `confined_path` checks and later writes are not atomic: a symlink swapped into the destination between the check and `write_bytes` is a TOCTOU window at the same trust boundary as editing the package data. Not exercised; same class as the unsigned-record limit.
- The DCO text was not compared word for word; I confirmed the site publishes Version 1.1 and that `CONTRIBUTING.md` summarizes rather than copies it.
- Full suite not run (integrator's step). Only `tests/test_distribution.py` and `tests/test_spdx_headers.py` were run, each on both interpreters.
- Wheel/sdist hashes differ from the receipt's (`0b2b5dcb…` vs my `047de919…`) because the SPDX lane changed every source after that receipt; the reproducibility across roots was not re-tested here (`test_reproducibility.py` is another lane's evidence).
- Receipts' logs were read as claims only; every verdict above rests on commands run in this session.

## Shared record snippets

For `language/VALIDATION.md` (append to the 2026-10-27 night section):

```
VAL-F-LICENSE after the closeout (validator lane licensing_closeout_scrutiny_r1, Claude; report
`validation/licensing_closeout_scrutiny_r1/report.md`): **PASS**. CONTRIBUTING.md states exactly the
owner's adopted terms (Apache-2.0 §5 inbound = outbound, DCO 1.1 sign-off, no CLA, no assignment) and
contradicts neither LICENSE (clause quoted is at line 134), NOTICE nor AGENTS.md; LICENSE `cfc7749b…3d30`
and NOTICE `a4e85088…ba04` identical to HEAD. Wheel and sdist built with `primordial package`: LICENSE,
NOTICE and ten notice resources ship; CONTRIBUTING.md, tools/ and tests/ do not, as MANIFEST.in intends.
Record-path confinement: 43 function-level and 5 installed-CLI tampered SOURCE.json cases (`..`, absolute,
symlinked file/dir, `..` behind a symlinked dir, trailing slash, symlinked resource root, destination
symlink) all refused `E_PACKAGE_INPUT` with nothing written outside the output directory; the pre-fix
escape reproduces on HEAD's notices.py. SPDX: 105/105 in-scope .py/.rs carry the header in the right
comment syntax; guard 6/6 on 3.11 and 3.15 and fails 3/6 naming both files when two headers are stripped
from a copy. Open: test_distribution.py durable test fails E_LOCK_REQUIRED on both interpreters (needs
--lock; durable-policy lane); `compile --no-notices` unrecognized (defined, not wired; compile_hardening
Left Undone); NUL-byte/non-string record paths give a traceback instead of E_PACKAGE_INPUT (no escape);
refused run leaves a partial output directory (owner policy); CONTRIBUTING lacks the header sentence.
```

For `language/REMEMBRANCE.md`:

```
### 2026-10-27 — Licensing closeout, validated

The attack surface the earlier validator opened was closed the way it should be: both sides of every
copy are confined before any byte moves, and every way I found to point a record outside (dots, roots,
links, links under links, a linked base) was refused with the one registered code. What the fix did not
reach is the shape of the record itself: a NUL byte or a non-string path still ends in a traceback. The
headers landed on every source and the guard notices when one leaves. The two things left standing were
not licensing's own: a test that mints a durable identity without the lock the owner now requires, and a
flag the owner named that the parser does not yet know.
```

For root `BUGS_AND_ITERATIONS.md`:

```
- 2026-10-27 licensing_closeout_scrutiny_r1: VAL-F-LICENSE PASS after closeout. Open: test_distribution
  durable test vs E_LOCK_REQUIRED; `compile --no-notices` not wired in __main__; record-path NUL byte /
  non-string → traceback not E_PACKAGE_INPUT (no escape); refused notices run leaves partial output dir.
```
