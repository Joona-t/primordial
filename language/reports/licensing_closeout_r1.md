# Summary

Lane `licensing_closeout_r1`, implementer, 2026-10-27 on the second machine (macOS arm64,
Python 3.11.17 at `~/.local/bin/python3.11` and 3.15.1 at `.venv/bin/python`, Homebrew
rustc/cargo 1.99.1, shared Cargo target `/private/tmp/primordial-native-readiness/target`).
Branch `claude/primordial-language-continue`, nothing committed, no git state touched. Inputs:
`ops/decisions/owner-decisions-2026-10-27.md` (Licensing items 1 and 2) and the open low finding
of `validation/licensing_revalidation_r1/report.md` §7.1. Three things were done: the owner's
adopted contribution terms are written as `language/CONTRIBUTING.md` (with `LICENSE-PROPOSAL.md`
§2 marked adopted and one README paragraph); the `SOURCE.json` path-traversal defect in
`notices.py` is reproduced, fixed and tested; the copyright line was left exactly as the owner
confirmed. SPDX headers and bundle-on-compile (owner items 3 and 4) are other lanes' work and
were not touched. This is a worker receipt with self-test evidence, not a validator verdict, and
it authorizes no release, visibility change or push.

Evidence: `reports/licensing_closeout_r1/` (reproduction before/after, test logs on both
interpreters, the new test run against the pre-fix code, real-CLI tamper runs with their JSON,
and the first failed self-test attempt). Scratch left at `/private/tmp/licensing_closeout_r1/`.

# Implemented

1. **Contribution terms (owner item 2).** New `language/CONTRIBUTING.md`: Apache-2.0 §5 inbound =
   outbound (quoting the clause "without any additional terms or conditions" from `LICENSE`),
   no CLA, no copyright assignment; `Signed-off-by:` on every commit certifying the "Developer
   Certificate of Origin, Version 1.1" at developercertificate.org (named and summarized, not
   copied); agent-assisted work is signed off by the human submitter, the agent is not a party,
   no `Co-Authored-By` lines (the `AGENTS.md` rule); third-party material rules carried over from
   the proposal; the `AGENTS.md` working rules a contribution must meet (read first, design
   before code, one canonical way and no ambient authority, tests run not described and never
   weakened, record updates or receipt snippets, honest boundaries, diff hygiene and `~` for home
   paths); and a submission section stating the repository is private with no public flow yet.
   `LICENSE-PROPOSAL.md`: top status paragraph, §1 open-points status note (all three answered by
   the owner; items 2 and 3 implemented by other lanes) and §2 header/decision paragraph changed
   from proposal to adopted, quoting the owner decision file; the adopted text is kept as the
   record. `README.md`: one Contributing paragraph at the end linking `CONTRIBUTING.md`.
2. **Copyright line (owner item 1).** Confirmed "Copyright 2026 Joona Tyrninoksa"; nothing
   changed in `NOTICE`, `pyproject.toml` or the bundle test that checks the line.
3. **Record-path confinement (revalidation finding 1).** `notices.py` gains `confined_path(base,
   relative, label)`: a `SOURCE.json` `files[].path` must be relative, non-empty, free of `..`
   components, and must resolve (following symlinks) inside its base directory; otherwise
   `Diagnostic('E_PACKAGE_INPUT', 'Notice resource record path escapes its directory:
   <name>-<version>/<path>')`. `copy_supplied` confines every entry's source path (under the
   resource directory) and destination path (under the bundle crate directory) for the whole
   record before reading or writing any file, so a tampered record leaves no partial crate
   directory. Both callers (`collect_package` for crate supplies, `stdlib_notice` for
   `rust-std-<release>`) go through it. `E_PACKAGE_INPUT` is already registered
   (`design/editor/diagnostic-codes.json`, "runtime-or-host", used by `packaging.py` for bad
   package inputs); no new code, no registry edit, no new CLI flag or syntax.
4. **Test.** `tests/test_distribution.py` gains
   `test_tampered_record_paths_are_confined_to_the_bundle`: a copy of `notice_resources/` in a
   temporary directory is tampered per case (the shipped resources are not touched); a planted
   file outside both the copy and the output tree carries the hash the record claims, so only the
   path check can refuse it. Six cases: crate record with `../../planted.txt`, with an absolute
   path, with a symlink inside the resource directory pointing at the planted file, with an
   empty path; `rust-std-1.99.1` record with `../../planted.txt` and with an absolute path. Each
   must raise `E_PACKAGE_INPUT` with the directory-qualified message, write nothing beside the
   output directory, and leave no output directory; the planted file stays untouched; an
   untampered copy still supplies both crate texts and the three std texts.
5. **Design note.** `design/licensing.md` gained the dated section "2026-10-27 — Closeout:
   contribution terms adopted, record-path confinement" (research, decisions, plan and tests)
   before any product code was changed.

# Left Undone

- **Partial output directory after a refusal.** When the installed CLI refuses a tampered record
  mid-bundle, the output directory already holds the crate directories processed before it (88
  entries in the self-test, no `THIRD-PARTY-NOTICES.md`/`third-party-notices.json`), and a rerun to
  the same path reports `E_HOST_IO "Notice bundle output already exists"`. This is the same
  unmarked-partial-directory behaviour the validators recorded for an interrupted run
  (`license_scrutiny_r1` observation 3), now also reachable by this refusal. Not fixed here:
  deleting output on error is a policy choice (and a destructive one) the owner has not made.
- **Unsigned provenance records.** The record can still be rewritten consistently (hash and
  bytes together, revalidation T2); confinement does not change that known limit.
- SPDX headers (owner item 3) and `compile` writing the notice bundle by default (owner item 4):
  other lanes.
- Shared records (`VALIDATION.md`, `REMEMBRANCE.md`, root `BUGS_AND_ITERATIONS.md`,
  `ops/STATUS.md`, `ops/RESUME.md`) not edited; snippets below.
- No full-suite run (integrator's step); only `tests/test_distribution.py` was run, on both
  interpreters.

# Files Changed

- `language/CONTRIBUTING.md` (new)
- `language/primordial/notices.py` (`confined_path`, `copy_supplied`)
- `language/tests/test_distribution.py` (one new test; existing tests unchanged)
- `language/LICENSE-PROPOSAL.md` (status text only: top paragraph, §1 open-points note, §2 header
  and decision paragraph)
- `language/README.md` (one Contributing paragraph at the end)
- `language/design/licensing.md` (dated closeout section appended)
- `language/reports/licensing_closeout_r1.md` (this receipt) and
  `language/reports/licensing_closeout_r1/` (evidence)

Not changed: `language/LICENSE`, `language/NOTICE`, `pyproject.toml`, `notice_resources/`,
`design/editor/diagnostic-codes.json`, any CLI file, any other lane's file. Other lanes'
uncommitted edits (`benchmarks/`, `capabilities.py`, `native_src/src/cli.rs`, `design/benchmarks.md`,
`design/lockfile.md`, `design/migration.md`, `design/host-input-boundary.md`, `reports/boundary_r1/`,
`reports/tooling_hardening_r1/`) were present in `git status` and left alone.

# Verification

All commands run from the repository root unless stated; `PRIMORDIAL_CARGO_TARGET_DIR` set to
the shared cache throughout.

| Step | Command | Result |
|---|---|---|
| Reproduce before the fix | scratch script via `PYTHONPATH=language python3.11` calling `collect_package(package, <bundles>/out-escape, resources=<copy>)` with a copied `notice_resources/` whose `system-configuration-0.5.1/SOURCE.json` gained `{"path": "../../planted.txt", "sha256": <hash of a planted file>}` | `unresolved == []`, files `['LICENSE-MIT', 'LICENSE-APACHE', '../../planted.txt']`, planted bytes written to `<bundles>/planted.txt`, outside the output directory (`reports/licensing_closeout_r1/repro-before.log`) |
| Same after the fix | same script | `raised Diagnostic E_PACKAGE_INPUT Notice resource record path escapes its directory: system-configuration-0.5.1/../../planted.txt`; nothing written outside; crate bundle directory absent (`repro-after.log`) |
| New test against the pre-fix code | scratch copy of `language/` with `git show HEAD:language/primordial/notices.py` restored, `python3.11 -m unittest language.tests.test_distribution.DistributionTests.test_tampered_record_paths_are_confined_to_the_bundle -v` | **FAIL**, `AssertionError: Diagnostic not raised : ('crate', '../../planted.txt')`, exit 1 (`test-new-test-against-old-notices.log`) |
| Lane test file, Python 3.11 | `PYTHONPATH=language ~/.local/bin/python3.11 -m unittest language.tests.test_distribution -v` | **9 tests, OK**, 21.3 s (`test-distribution-py311.log`) |
| Lane test file, Python 3.15 | `PYTHONPATH=language .venv/bin/python -m unittest language.tests.test_distribution -v` | **9 tests, OK**, 23.3 s (`test-distribution-py315.log`) |
| Real CLI, first attempt | `/private/tmp/licensing_closeout_r1/cli-selftest.sh` | failed on my script, not the product: it pre-created the `package` output directory, which `primordial package` refuses with `E_HOST_IO "Package output already exists"`; every later step then had no venv. Retained as `cli-selftest-attempt1-failed.log` |
| Real CLI, second attempt | corrected script: `python3.11 -m primordial package --source . --output <S>/dist --json` from `language/`; `python3.11 -m venv`; `pip install --no-index --no-deps <wheel>`; `PATH` = venv + Homebrew + system, `PYTHONPATH` unset, cwd `<S>/unrelated-cwd` | wheel `primordial_language-0.1.0-py3-none-any.whl` SHA-256 `0b2b5dcb…02e3` (219,525 B, 76 members), sdist `317da65f…39bb`; `which primordial` → the venv; installed resources at `<venv>/lib/python3.11/site-packages/primordial/notice_resources` (`cli-selftest.log`) |
| CLI untampered | `primordial notices --output bundle-clean --json` | `complete`, 116 packages, `unresolved []`, `rust_std supplied`, exit 0 (`cli-notices-clean.json`) |
| CLI tampered, relative escape | installed copy's `system-configuration-0.5.1/SOURCE.json` gained an entry whose path climbs eight `..` levels to `/private/tmp/licensing_closeout_r1/cli/planted.txt` with that file's hash; `primordial notices --output bundle-tampered --json` | exit 1, `{"status": "error", "diagnostic": {"code": "E_PACKAGE_INPUT", "message": "Notice resource record path escapes its directory: system-configuration-0.5.1/../../…/planted.txt", …}}`; no copy of `planted.txt` anywhere but its original place (`cli-notices-tampered-relative.json`). Output directory left with 88 earlier crate directories and no summary files (Left Undone) |
| CLI tampered, absolute path | record restored, then an entry `path: /private/tmp/licensing_closeout_r1/cli/planted-abs.txt` with the same hash | exit 1, `E_PACKAGE_INPUT … system-configuration-0.5.1//private/tmp/…/planted-abs.txt`; `planted-abs.txt` not created (`cli-notices-tampered-absolute.json`) |
| CLI restored | `cmp` original vs restored record → byte-identical; `primordial notices --output bundle-restored --json` | `complete`, 116, `unresolved []`, exit 0 (`cli-notices-restored.json`) |
| Hygiene | `git diff --check`; a grep for the absolute home directory over the six owned files and the evidence directory; `json.load` of `design/editor/diagnostic-codes.json`; `df -h /private/tmp` | clean; no home paths (evidence files scrubbed to `~`); registry valid, `E_PACKAGE_INPUT` present; 15 GiB free at the end |

Not verified here: the full suite; any validator's view of VAL-F-LICENSE; targets other than
`aarch64-apple-darwin`; the DCO text itself was not fetched (no network calls were made; the
certificate is referenced by title, version and site).

# Guidance Suggestions

- A validator revisiting VAL-F-LICENSE should try record paths I did not: `..` hidden behind a
  symlinked base directory, a path with a trailing slash, NUL bytes, and a resource directory
  that is itself a symlink. `confined_path` resolves both sides, which I expect to cover these,
  but expectation is not evidence.
- Decide whether a refused bundle run should remove the output directory it created. If yes, do
  it once for every mid-bundle `Diagnostic` (this refusal, and interruption cannot be covered
  that way) and say so in `design/distribution.md`; if no, record the partial-directory
  behaviour as a stated limit in the README's notices paragraph.
- When the SPDX lane lands, `CONTRIBUTING.md` §5 could gain one line requiring the header on
  new source files; I did not write it because the header rule is not implemented yet.
- `CONTRIBUTING.md` §6 says there is no public submission flow. When the owner opens one, that
  section is the only one that should need to change.

# Shared record snippets

For `language/VALIDATION.md` (append to the 2026-10-27 night section):

```
Licensing closeout (lane licensing_closeout_r1, Claude; receipt `reports/licensing_closeout_r1.md`):
the owner's contribution terms are written as `CONTRIBUTING.md` (Apache-2.0 §5 inbound = outbound,
DCO 1.1 sign-off, no CLA, no assignment; human submitter signs off agent-assisted work; no
Co-Authored-By; AGENTS.md rules), `LICENSE-PROPOSAL.md` §2 marked adopted quoting the decision file,
README links it. The revalidation's low finding is closed: `notices.py` confines every `SOURCE.json`
path to its resource directory and bundle crate directory before reading or writing (relative,
non-empty, no `..`, resolves inside), refusing with the registered `E_PACKAGE_INPUT`. Reproduced
first (`../../planted.txt` entry copied outside the bundle, status complete), new test fails on the
old code and passes on the new; `tests/test_distribution.py` 9 passed on 3.11 and 3.15; installed
wheel in a scratch venv from an unrelated cwd: tampered relative and absolute records → exit 1
`E_PACKAGE_INPUT`, no stray write; restored record → complete 116/116. Limit: a refused run leaves
the partially written output directory (same as interruption).
```

For `language/REMEMBRANCE.md`:

```
### 2026-10-27 — Licensing closeout

The owner answered the licensing questions; the contribution terms the proposal asked for are
now `CONTRIBUTING.md`, and the proposal file says so instead of asking. The one product change
was small and overdue: a notice record could name a path outside its own directory and the
bundle would write there while reporting complete. Both sides of the copy are now confined and
the record is refused as a bad package input. The trust boundary did not move (whoever edits
package data can edit the code), but the tool no longer does the attacker's writing for them.
```

For root `BUGS_AND_ITERATIONS.md`:

```
- 2026-10-27 licensing_closeout_r1: `notices.py` `copy_supplied` now confines `SOURCE.json`
  paths (relative, non-empty, no `..`, resolves inside the resource and bundle directories) and
  refuses otherwise with `E_PACKAGE_INPUT` before reading or writing; test added. Open: a
  refused run leaves a partial output directory, like an interrupted one.
```

For `ops/STATUS.md` / `ops/RESUME.md`: owner Licensing items 1 and 2 implemented
(`language/CONTRIBUTING.md`; copyright line unchanged); revalidation low finding closed
(record path confinement, `E_PACKAGE_INPUT`); items 3 and 4 with other lanes; no release
authorized.
