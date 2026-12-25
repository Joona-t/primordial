# Summary

Repair receipt for lane `licensing`, written 2026-10-27 on the second machine (macOS arm64,
Python 3.11.17 at `~/.local/bin/python3.11`, Homebrew rustc/cargo 1.99.1, shared Cargo target
`/private/tmp/primordial-native-readiness/target`). Branch `claude/primordial-language-continue`,
nothing committed. Input: the independent validator's report
`validation/license_scrutiny_r1/report.md` (VAL-F-LICENSE **PASS**, three low-severity product
defects). Each defect was reproduced here first, then fixed at its cause with a test that fails
on the old behaviour; no assertion, oracle or contract was weakened. This is a worker receipt
with self-test evidence, not a validator verdict, and it authorizes no release.

Evidence directory: `reports/licensing_repair_1/` (test logs, before/after CLI output with the
home directory written as `~`). Scratch left at `/private/tmp/licensing_repair_1/`.

# Reproduced

All three defects reproduced on the unmodified working tree before any edit.

| # | Defect | Reproduction | Observed before the fix |
|---|---|---|---|
| 1 | `NOTICE` says the Rust std copyright inventory ships in the rustc sysroot | `ls "$(rustc --print sysroot)/share/doc"` | `cargo clippy rustc rustfmt`; no `rust/` directory, so no `share/doc/rust/COPYRIGHT-library.html`. `language/NOTICE` lines 26–27 stated it unconditionally. `rustc --version` → `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)` |
| 2 | Race loser reports the raw mkdir error under `E_HOST_IO` | From `language/`: two `python3.11 -m primordial notices --output /private/tmp/licensing_repair_1/concurrent-before --json` started together with `&` | Winner: `status complete`, 116 packages, both summary files present. Loser: `E_HOST_IO`, message `[Errno 17] File exists: '/private/tmp/licensing_repair_1/concurrent-before'` (exit 1). `reports/licensing_repair_1/concurrent-before-{a,b}.json` |
| 3 | `compile --json` `path_remap` prints the absolute home path of the Cargo registry | From `/private/tmp/licensing_repair_1/unrelated-cwd` with the validator's `userprog-mygeneral.prm` copied as `mygeneral.prm`: `PYTHONPATH=<checkout>/language python3.11 -m primordial compile mygeneral.prm --output out-before --json` | `path_remap` keys `~/.cargo/registry/src` and `~/Documents/primordial/language/primordial/native_src` were printed with the home directory spelled out in full (one `/Users/` occurrence in the JSON, plus the checkout path, which the validator did not see because it ran the installed wheel). `reports/licensing_repair_1/compile-before.json` (scrubbed copy) |

# Fixed

1. **`language/NOTICE`** (defect 1). The standard-library sentence now says that official Rust
   binary releases ship the inventory as `share/doc/rust/COPYRIGHT-library.html` in the sysroot,
   that other toolchain builds (Homebrew rustc, for example) ship no such inventory, and that in
   that case `primordial notices` supplies the Rust project's COPYRIGHT and license texts for the
   matching release and records in the bundle that they are not the generated per-component
   inventory. This matches the recorded facts in `design/licensing.md` (the inventory is generated
   at release time by `generate-copyright` and ships only with binary releases; the readiness note
   found it on the first machine's rustup toolchain; it is absent from the Homebrew sysroot) and
   the `limits`/`notes` of `notice_resources/rust-std-1.99.1/SOURCE.json`. NOTICE SHA-256 changes
   from `0f7fddd1…660e` (the value the validator recorded) to `a4e85088…ba04`; the wheel and sdist
   will carry the new text on the next `primordial package`. `tests/test_distribution.py` still
   checks `Copyright 2026 Joona Tyrninoksa` in the bundled NOTICE; it passed.
2. **`language/primordial/notices.py`** (defect 2). Cause: `build_bundle` checked
   `output.exists()` before running Cargo, then called `output.mkdir(parents=True)` unguarded;
   two runs could both pass the check and the loser's `FileExistsError` fell through to the CLI's
   generic `OSError → E_HOST_IO` handler with the host's message. Fix: the `mkdir` is now the
   claim; `FileExistsError` is converted to `Diagnostic('E_HOST_IO', 'Notice bundle output
   already exists')`, the same diagnostic a plain rerun gets. The early check is kept so a
   pre-existing output still refuses before `cargo metadata` runs, and the `mkdir` stays after the
   graph is resolved so a toolchain or target failure still leaves no output directory (the
   validator confirmed that property; it is preserved). No new code was added, so
   `design/editor/diagnostic-codes.json` needed no change.
   Test: `test_output_claimed_after_the_check_is_refused_as_already_existing` in
   `tests/test_distribution.py` patches `host_target` and makes `resolved_graph` create the output
   directory (the rival winning the race between check and `mkdir`), then asserts the code, the
   exact message, that `Errno` does not appear, that the rival's directory is left untouched, and
   that a dangling symlink at the output refuses before any Cargo call. Without the fix this test
   fails because `build_bundle` raises `FileExistsError`, not `Diagnostic`.
3. **`language/primordial/native_backend.py`** (defect 3). Cause: `compile_program` returned the
   exact `--remap-path-prefix` table (which must hold the absolute registry, checkout and staging
   prefixes for rustc) as the `path_remap` field of the CLI result, so the user's home directory
   was printed. Fix: new `reported_remap(remap)` rewrites any key under `Path.home()` (given or
   resolved spelling) with `~` for the report only; the flags rustc receives are unchanged, so the
   binary is unchanged (confirmed: identical `binary_sha256` before and after the fix). Keys
   outside the home directory are reported verbatim; a sibling path that merely shares the home
   prefix text (`<home>-other/…`) is not clipped. `~` is the repository's own convention for the
   home directory in saved text. The `/primordial-build/*` values the reproducibility test asserts
   on are untouched.
   Test: `test_reported_remap_hides_the_home_directory_but_rustc_keeps_exact_prefixes` in
   `tests/test_native_build.py` (direct functions, no Cargo): the raw table keeps the absolute
   registry and checkout prefixes, the report maps `~/.cargo/registry/src` and `~/checkout/…` to
   the fixed names, no reported key starts with the home path, a `/private/tmp/…` stage is
   verbatim, and the sibling-prefix case is left alone.

# Not fixed and why

- Validator findings 3 (an interrupted run leaves an unmarked partial directory), 4 (the
  `SOURCE.json` provenance record is unsigned) and 6 (cross-target bundles use the host
  toolchain's std texts) were not in the assigned defect list and are design observations or
  stated limits, not defects; unchanged.
- `design/reproducibility.md` item 3 says "The compile result records the mapping"; it still
  does, now in home-relative spelling. I did not edit that file because another lane
  (`fgates_repair_1`) holds uncommitted edits to it; the integrator may add one clause
  ("home-relative in the report; exact in the rustc flags") if wanted.
- None of the three was a validator fixture error; each reproduced exactly as reported.

# Files Changed

Product:
- `language/NOTICE` (standard-library sentence, +6/−2 lines)
- `language/primordial/notices.py` (`build_bundle`: guarded `mkdir`, +7 lines)
- `language/primordial/native_backend.py` (+`reported_remap`; `compile_program` reports through it)

Tests (one new method each; nothing removed or relaxed):
- `language/tests/test_distribution.py` (also imports `patch`, `Diagnostic`, `build_bundle`)
- `language/tests/test_native_build.py` (also imports `path_remap`, `reported_remap`)

Evidence: `language/reports/licensing_repair_1.md` (this file), `language/reports/licensing_repair_1/`
(`test-native-build.log`, `test-distribution.log`, `test-reproducibility.log`,
`concurrent-before-{a,b}.json`, `concurrent-after-{a,b}.json`, `compile-before.json`,
`compile-after.json`; home directory written as `~` in the JSON copies).

Not touched: `language/LICENSE`, `LICENSE-PROPOSAL.md`, `design/*.md`, `diagnostic-codes.json`,
`__main__.py`, `distribution_cli.py`, `notice_resources/`, `tests/test_reproducibility.py`,
VALIDATION/REMEMBRANCE/plan/BUGS/STATUS/RESUME, the validator's `validation/license_scrutiny_r1/`
directory, and every other lane's uncommitted file seen in `git status`.

# Verification

All from the repository root unless stated, with
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` and
`~/.local/bin/python3.11`. Cargo ran `--offline --locked` throughout (inside the product code).

| Command | Observed result |
|---|---|
| `python3.11 -m unittest language.tests.test_native_build -v` (`reports/licensing_repair_1/test-native-build.log`) | **4 passed** (3 existing + new `test_reported_remap_hides_the_home_directory_but_rustc_keeps_exact_prefixes`), 1.4 s, OK |
| `python3.11 -m unittest language.tests.test_distribution -v` (`…/test-distribution.log`) | **8 passed** (7 existing + new `test_output_claimed_after_the_check_is_refused_as_already_existing`), 20.6 s, OK; includes sdist/wheel build, fresh venv install, installed compile and the full notice bundle (`complete`) |
| `python3.11 -m unittest language.tests.test_reproducibility -v` (`…/test-reproducibility.log`) | **6 passed**, 50.2 s, OK; `test_two_clean_roots_compile_identical_native_binaries` still finds `/primordial-build/native_src` and `/primordial-build/registry` among `path_remap` values and no registry path in the binaries |
| Two concurrent `python3.11 -m primordial notices --output /private/tmp/licensing_repair_1/concurrent-after --json` (from `language/`, after the fix; `…/concurrent-after-{a,b}.json`) | Winner `status complete`, 116 packages, 121 entries incl. both summary files; loser `E_HOST_IO` **`Notice bundle output already exists`**, exit 1 |
| Rerun into that existing output | `E_HOST_IO` `Notice bundle output already exists`, exit 1 (unchanged behaviour) |
| `python3.11 -m primordial compile mygeneral.prm --output out-after --json` from `/private/tmp/licensing_repair_1/unrelated-cwd` with `PYTHONPATH=<checkout>/language` (`…/compile-after.json`) | `status compiled`; `path_remap` = `{"/private/tmp/primordial-native-readiness/target/program-build": "/primordial-build/program", "~/.cargo/registry/src": "/primordial-build/registry", "~/Documents/primordial/language/primordial/native_src": "/primordial-build/native_src"}`; **0** `/Users/` occurrences in the JSON (1 before); `binary_sha256` `9f7875b6…c2c3` **equal to the pre-fix binary**; `./out-after --json` executes and returns the program's own `E_INPUT` diagnostic for missing inputs (the binary runs; my `--help` probe exited 1 because the binary has no such flag, not a defect) |
| `git diff --check` on the five changed files | clean |
| `grep -n "/Users/"` over the five changed files and `reports/licensing_repair_1/` | none |
| Disk | 21 GiB free after all runs |

Not run: the full suite (integrator's step), any other test file, `primordial package` (the
NOTICE change will alter the wheel/sdist hashes recorded by earlier receipts; expected), Lean,
live provider tests, benchmarks. The validator's probes were not re-executed beyond the two
reproductions above.

# Shared record snippets

For `language/VALIDATION.md` (append to the 2026-10-27 licensing entry or as a new dated section):

```
## 2026-10-27 — Licensing repair after independent validation (lane licensing, Claude)

Receipt: `reports/licensing_repair_1.md`. The three low-severity defects in
`validation/license_scrutiny_r1/report.md` were each reproduced, then fixed: `NOTICE` now says the
std copyright inventory ships only with official Rust binary releases and names the supplied
fallback; a `notices` run that loses the race for one output directory reports
`E_HOST_IO "Notice bundle output already exists"` (the mkdir is the claim); `compile --json`
reports `path_remap` with the home directory as `~` while rustc still receives the exact
prefixes (binary SHA-256 unchanged). `test_native_build.py` 4 passed, `test_distribution.py`
8 passed, `test_reproducibility.py` 6 passed. NOTICE SHA-256 is now `a4e85088…ba04`.
```

For root `BUGS_AND_ITERATIONS.md`:

```
- 2026-10-27 licensing_repair_1: fixed the three license_scrutiny_r1 findings. The notices
  output-directory race (both runs pass exists(), loser's mkdir fails) now yields the designed
  "already exists" diagnostic; `compile --json` no longer prints the user's home path in
  `path_remap`; NOTICE's std-inventory sentence is qualified for toolchains without
  `share/doc/rust/`. No new diagnostic codes.
```

For `ops/STATUS.md` / `ops/RESUME.md`: license_scrutiny_r1 defects repaired
(`language/reports/licensing_repair_1.md`); VAL-F-LICENSE's independent PASS stands as recorded;
owner still owes the contribution-terms answer and the three §1 confirmations; no release
authorized. `design/reproducibility.md` item 3 could note that the reported mapping is
home-relative (not edited here because another lane holds that file).
