# Repair receipt: lane `fgates`, round 1

Written by Claude (Fable 5.1) on 2026-10-27 on `claude/primordial-language-continue`,
working tree with other lanes' uncommitted edits present. Nothing was committed or
pushed. Input: the independent report `validation/fgates_scrutiny_r1/report.md`
(targets VAL-F-PACKAGE, VAL-F-REPRO, VAL-F-LOCK, VAL-F-MIGRATION; four product
defects D1–D4). This is a worker repair receipt with self-test evidence; it is not an
independent verdict and does not reopen or close any gate.

Toolchain used: `~/.local/bin/python3.11` (3.11.17), `.venv/bin/python` (3.15.1 with
setuptools), Homebrew cargo/rustc 1.99.1, `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`.
Lean was not needed and not run. No network, no paid API, no live trial, no full suite.
Scratch: `/private/tmp/fgates/repair_1/` (left in place). Evidence copies with the
home path replaced by `~`: `reports/fgates_repair_1/`.

# Summary

All four defects reproduced from the validator's descriptions with my own inputs, and
all four are fixed at the point where the wrong behaviour originated, with a regression
test for each. No existing assertion, oracle or contract was weakened; the four touched
test files gained one method each and every previously present method still passes on
Python 3.11 and 3.15. None of the four was a validator fixture error.

| Defect | Root cause | Fix | Test |
|---|---|---|---|
| D1 `migrate --backup` = store (same path or hard link) accepted | `make_backup` treated an existing path with the store's logical hash as a reusable backup; the store trivially has its own hash | `aliases_store` refuses a backup whose `realpath` equals the store's or that `os.path.samefile`s it, before any write | `test_migration.test_backup_aliasing_the_store_rejects_before_mutation` |
| D2 `package` dereferences symlinks | `copytree(symlinks=False)`/`copyfile` followed links; the only symlink check ran over the staged copy, where no link survives | `reject_symlinks` walks each allowlisted input (not following links) before anything is copied; copies then preserve links so the post-copy check can still fire | `test_reproducibility.test_symlinked_inputs_are_rejected_before_any_build` |
| D3 symlink loop → traceback on 3.11/3.12 | `pathlib.Path.resolve` raises `RuntimeError` for ELOOP before Python 3.13; loader and lockfile caught `OSError` only | `resolve_path`/`resolve_existing` in `general/checker.py` map that `RuntimeError` to `OSError(ELOOP)`; used at every resolve site in `load`, `lock_from_program`, `verify_lock`, `resolve_root` | `test_lockfile.test_symlink_loop_rejects_as_missing_without_traceback` |
| D4 `E_NATIVE_BUILD`, `E_NATIVE_RESOURCES` unregistered | Registry was audited by hand per lane; no check ties it to the code | Registered them plus every other code the Python package raises; added a test that scans emission sites against the registry | `test_editor.DiagnosticTests.test_every_code_the_python_package_raises_is_registered` |

# Reproduced

Each reproduction used the checkout's product code before any edit, my own copies of
the fixtures, and `~/.local/bin/python3.11` unless stated.

**D1.** `cp tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite self.sqlite`
(SHA-256 `bffc5f60…5380`), then `primordial migrate --store self.sqlite --to meta-1
--backup self.sqlite --json` → `"status": "migrated"`, `"backup_status": "reused"`,
`"backup": "self.sqlite"`; `ls -li self.sqlite*` showed only the store, now 61440
bytes with `store_meta`/`store_migrations`. Hard-link variant: `cp … hl2.sqlite; ln
hl2.sqlite hl2-backup.bak; migrate --store hl2.sqlite --to meta-1 --backup
hl2-backup.bak` → `migrated`; both names kept one inode and `sqlite3 hl2-backup.bak`
listed `store_meta`. Matches the validator's `migration-extra.log` A and B.

**D2.** `rsync` of `language/` to `linksrc/` (excluding caches, stores, validation,
reports, benchmarks, live-trials); `ln -s <scratch>/outside/secret.txt
linksrc/primordial/evil.py; ln -s <scratch>/outside linksrc/apps/vendored` (my own
files, not `/etc/hosts`); `primordial package --source linksrc --output out --json` →
`"status": "built"`; `unzip -l out/*.whl` listed `primordial/evil.py` (42 bytes = my
outside file); `tar -tzf out/*.tar.gz` listed `apps/vendored/` and
`apps/vendored/data.prm`; `build-receipt.json` named `evil.py` once. Matches
`repro-tamper.log` §9.

**D3.** Three-module package (`main` → `util` → `data`, the lockfile test's sources),
`primordial lock main.prm` → `created`; `rm data.prm; ln -s data.prm data.prm`; then
`check main.prm --json`, `run main.prm --lock primordial.lock …` and `lock main.prm
--output new.lock` each ended in `RuntimeError: Symlink loop from '…/data.prm'` on
stderr, exit 1, no JSON, no store, no `new.lock`. The same `check` under
`.venv/bin/python` (3.15.1) gave `E_IMPORT`. Matches `lock-probe.log` probe
"self-referential symlink loop". I also found that the *non-strict* `Path.resolve()`
raises the same `RuntimeError` on 3.11 when the path itself is a loop
(`python3.11 -c "from pathlib import Path; print(Path('data.prm').resolve())"` →
traceback), which affected the entry/root resolve at the top of `load` and
`lockfile.resolve_root` as well; both are covered by the fix.

**D4.** Registry scan (`Diagnostic(`/`fail(` literals in `primordial/**/*.py` against
`design/editor/diagnostic-codes.json`) → unregistered: `E_NATIVE_BUILD`,
`E_NATIVE_CHECKER`, `E_NATIVE_RESOURCES`, plus `E_FOREIGN_VERSION`, `E_IR_LIMIT`,
`E_IR_OPCODE`, `E_PROOF_TOOL`; widening the scan to `contracts.py`'s `error(` helper
(which raises `Diagnostic`) added `E_CONTRACT_APPROVAL`, `E_CONTRACT_AUTHORITY`,
`E_CONTRACT_LIMIT`, `E_CONTRACT_POST`, `E_CONTRACT_PREDICATE`, `E_CONTRACT_PROOF`,
`E_CONTRACT_RECURSION`, `E_CONTRACT_SCHEMA`, `E_CONTRACT_SCOPE`,
`E_CONTRACT_UNSUPPORTED`, `E_PROOF_AXIOM`, `E_PROOF_TIMEOUT`, `E_REFINEMENT`. The
validator's two codes were a subset of a larger gap.

# Fixed

**D1 — `primordial/migration.py`.** New `aliases_store(store, backup)`: true when
`os.path.realpath(backup) == os.path.realpath(store)` or `os.path.samefile(store,
backup)` (hard links share `st_dev`/`st_ino`; a missing backup is simply false).
`make_backup` raises `E_MIGRATION_BACKUP` ("Backup path is the store itself; a backup
must be a separate file") right after the existing symlink refusal and before any
read of or write to the backup path. `os.path.realpath` is used rather than
`Path.resolve` so this check cannot itself hit D3's `RuntimeError`. The default
backup path and real separate backups behave as before (`created`/`reused`).

**D2 — `primordial/packaging.py`.** New `reject_symlinks(source, name)`: refuses the
top-level input if it is a link, then `os.walk(…, followlinks=False)` over an input
directory, applying the same `IGNORED` patterns the copy uses, and raises
`E_PACKAGE_INPUT` naming the first link in sorted order (file, directory or dangling).
`stage_sources` runs it for every `STAGED_FILES`/`STAGED_DIRS` entry before copying
anything, then copies with `copyfile(follow_symlinks=False)` and
`copytree(symlinks=True)`, so a link that appears between the walk and the copy
lands in the stage as a link and the pre-existing post-copy check (previously
unreachable) now can fire. A link under an ignored name (for example
`primordial/native_src/target` pointing at a shared Cargo cache) is not an input and
does not block; the test asserts this and that the stage contains no link.

**D3 — `primordial/general/checker.py`, `primordial/lockfile.py`.**
`resolve_path(path, strict=False)` wraps `Path.resolve`, re-raising a
`RuntimeError` that is not a `RecursionError` as `OSError(errno.ELOOP, …)`;
`resolve_existing(path)` is the strict form. `load` uses them for the entry and root
(new `E_IMPORT` "Entry source or package root cannot be resolved" when the entry
itself is a loop), for overlays and for every imported module (`E_IMPORT` "Missing or
escaping module", as on 3.13+). `lockfile.resolve_root` maps the same failure to
`E_LOCK_ENTRY`; `lock_from_program` keeps `E_LOCK_ESCAPE`; `verify_lock` keeps
`E_LOCK_MISSING`. The CLI's `except (Diagnostic, OSError, sqlite3.Error)` was left
alone on purpose: catching `RuntimeError` there would hide real bugs. The LSP's
existing `OSError` handling benefits without change.

**D4 — `design/editor/diagnostic-codes.json`.** Twenty codes added, all
`runtime-or-host` (the registry's category for host-side refusals without source
positions; every added code is raised without a position). File regenerated through
`json.dumps(indent=2)` after confirming the existing file round-trips byte for byte,
so the only diff lines are the additions, kept sorted. The new test in
`tests/test_editor.py` scans `(Diagnostic|fail|error)('E_…'` literals in
`primordial/**/*.py` and fails on any unregistered code, so the registry can no
longer drift from the Python implementation silently.

Design notes amended to stay true: `design/migration.md` item 4 (aliasing backup
refused), `design/reproducibility.md` item 5 (links refused before the copy; the
first version did not), `design/lockfile.md` evidence paragraph (loop case).

# Not fixed and why

- **Rust-emitted codes not in the registry.** The native checker and runtime emit
  codes that reach the CLI verbatim through `native_backend.run_checker`
  (`Diagnostic(error.get('code'), …)`): `E_IR_CALL`, `E_IR_EFFECT`,
  `E_IR_EXHAUSTIVE`, `E_IR_EXTERN`, `E_IR_FIELDS`, `E_IR_HASH`, `E_IR_MATCH`,
  `E_IR_MODULE`, `E_IR_SCHEMA`, `E_IR_SCOPE`, `E_IR_SPAN`, `E_IR_TYPE`, `E_IR_VALUE`,
  `E_IR_VERSION`, `E_NATIVE_PANIC` (and `E_FOREIGN_VERSION`, `E_IR_LIMIT`,
  `E_IR_OPCODE`, now registered via their Python emitters). Not registered here: they
  belong to the native lane, which should choose their categories; the new test
  deliberately scans Python emission sites only. Recorded for VAL-F-DIAGNOSTICS.
- **Other `Path.resolve(strict=True)` sites** outside this lane (`capabilities.py`,
  `interop.py`, `providers.py`, `contracts.py`, `lsp.py`) still raise `RuntimeError`
  on a symlink loop under Python 3.11/3.12. `resolve_path` in `general/checker.py` is
  available to them; I did not edit other lanes' files. Recorded, not fixed.
- **Category choice for the thirteen contract/proof codes** is my judgment
  (`runtime-or-host`); the proofs lane may want to revisit it. Additive either way.
- `migrate --backup` pointing at the store's `-wal`/`-shm` sidecar or at another live
  store is still accepted if its logical hash happens to match (it will not for a
  sidecar; for another store that is a copy of this one it is a legitimate reuse).
  Not a defect the validator raised; noted as a boundary.

# Files Changed

Product:
- `language/primordial/migration.py` (+`aliases_store`, refusal in `make_backup`, `import os`)
- `language/primordial/packaging.py` (+`reject_symlinks`; `stage_sources` checks before copying, copies preserving links)
- `language/primordial/general/checker.py` (+`resolve_path`, `resolve_existing`, `import errno`; `load` uses them)
- `language/primordial/lockfile.py` (`resolve_root`, `lock_from_program`, `verify_lock` use the helpers)
- `language/design/editor/diagnostic-codes.json` (+20 codes; another lane's `E_NATIVE_TOOLCHAIN` line was already in the working tree and is untouched)

Tests (one new method each, nothing removed or relaxed):
- `language/tests/test_migration.py`, `language/tests/test_reproducibility.py` (also imports `stage_sources`), `language/tests/test_lockfile.py` (also imports `load`), `language/tests/test_editor.py` (also imports `re`)

Design notes: `language/design/migration.md`, `language/design/reproducibility.md`, `language/design/lockfile.md`.

New: `language/reports/fgates_repair_1.md` (this file), `language/reports/fgates_repair_1/` (logs). Scratch under `/private/tmp/fgates/repair_1/`.

Not touched: `VALIDATION.md`, `REMEMBRANCE.md`, `plan.md`, `BUGS_AND_ITERATIONS.md`, `ops/*`, any `validation/` directory, any other lane's file. `git diff --check` clean. No home paths in saved text.

# Verification

All commands run from the checkout root with
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`.

| Command | Result | Log |
|---|---|---|
| `~/.local/bin/python3.11 -m unittest discover -s language/tests -p 'test_lockfile.py' -v` | **10 passed** (9 existing + loop test), 1.405 s | `fgates_repair_1/test-lockfile-py311.log` |
| `.venv/bin/python -m unittest discover -s language/tests -p 'test_lockfile.py'` | **10 passed**, 3.003 s | `test-lockfile-py315.log` |
| `~/.local/bin/python3.11 -m unittest discover -s language/tests -p 'test_migration.py' -v` (re-run after the final `realpath` edit) | **9 passed** (8 existing + aliasing test), 3.731 s | `test-migration-py311.log` |
| `.venv/bin/python -m unittest discover -s language/tests -p 'test_migration.py'` | **9 passed**, 5.305 s | `test-migration-py315.log` |
| `~/.local/bin/python3.11 -m unittest discover -s language/tests -p 'test_reproducibility.py' -v` | **6 passed** (5 existing + symlink test), 52.0 s; two-root package and native identity still hold | `test-reproducibility-py311.log` |
| `.venv/bin/python -m unittest discover -s language/tests -p 'test_reproducibility.py' -v` | **6 passed**, 50.5 s | `test-reproducibility-py315.log` |
| `~/.local/bin/python3.11 -m unittest discover -s language/tests -p 'test_editor.py' -v` | **13 passed** (12 existing + registry test), 1.528 s. One earlier iteration failed because I asserted only four categories while the registry also uses `module` and `format`; the assertion was corrected to "every code names a category" | `test-editor-py311.log` |
| `.venv/bin/python -m unittest discover -s language/tests -p 'test_editor.py'` | **13 passed**, 1.649 s | `test-editor-py315.log` |
| Before-fix check: copy of `language/` with the four product files and the registry restored from `HEAD` (`git show HEAD:…`), new tests run with `-k loop / aliasing / registered / symlinked` under Python 3.11 | **each new test fails on the old code**: `RuntimeError: Symlink loop` and tracebacks on stderr; `migrated`/`unchanged` for every aliasing spelling; `E_PROOF_TOOL` and 19 more unregistered; `built` for linked inputs and `E_HOST_IO` for the dangling link | `before-fix-new-tests.log` |
| After-fix CLI, both interpreters: `migrate --backup self.sqlite`, `--backup hl2-backup.bak` (hard link) | `E_MIGRATION_BACKUP`, exit 1, store and link bytes still `bffc5f60…5380`, one inode shared, no `.pre-meta-1.bak` created | `after-fix-cli-d1-d3.log` |
| After-fix CLI, both interpreters: `check main.prm`, `run … --lock` on the loop package | `E_IMPORT` / `E_LOCK_MISSING` as JSON, empty stderr, exit 1, no `loop.sqlite` | `after-fix-cli-d1-d3.log` |
| After-fix CLI (3.11): `package --source linksrc` with file link, directory link, dangling link, top-level `NOTICE` link; then with only `primordial/native_src/target` linked | `E_PACKAGE_INPUT` naming the link each time, no output directory; the ignored-name case builds a wheel whose hash (`9af67cdc…`) equals the validator's two-root wheel hash | terminal only (this session); the same cases are the new test's subtests |
| `git diff --check` | clean | — |

Not run: the full suite (the integrator runs it), `test_distribution.py` (another lane is
editing it and it does not exercise `primordial package`), native/proof/live tests,
Python 3.12.

# Shared record snippets

For `language/VALIDATION.md` (dated section, by the integrator):

> **2026-10-27 — Repair after `fgates_scrutiny_r1` (lane `fgates`, Claude).** The four
> product defects are fixed with one regression test each; before/after evidence in
> `reports/fgates_repair_1.md`. `migrate --backup` naming the store (any spelling or a
> hard link) → `E_MIGRATION_BACKUP`, bytes untouched; `primordial package` refuses any
> symlink among its inputs before copying (`E_PACKAGE_INPUT`); a symlink loop at a module
> path is `E_IMPORT`/`E_LOCK_MISSING` JSON on Python 3.11 and 3.15 alike;
> `design/editor/diagnostic-codes.json` gained the 20 codes the Python package raises
> but had not registered, and `test_editor` now fails on any future drift. Per-file
> results: `test_lockfile` 10/10, `test_migration` 9/9, `test_reproducibility` 6/6,
> `test_editor` 13/13 on both 3.11.17 and 3.15.1. Limits: Rust-emitted codes
> (`E_IR_*`, `E_NATIVE_PANIC`) remain unregistered; other lanes' strict `resolve` sites
> still traceback on loops under 3.11/3.12; full suite not run here; no independent
> revalidation yet.

For `language/REMEMBRANCE.md`:

> The validator's four findings were all edges where a check existed but could not
> reach: a backup compared by content to a store that is itself, a symlink test run
> over a copy that no longer had symlinks, an exception type that differs by Python
> version, and a registry audited by hand. Each fix moves the check to where the
> input actually arrives, and each has a test that failed on the old code first. The
> registry test is the one I expect to pay off most: it turns "we audited the codes"
> into something the suite says.

For root `BUGS_AND_ITERATIONS.md`: four entries (D1–D4) marked repaired 2026-10-27
with the reproduction commands above and a pointer to `reports/fgates_repair_1.md`;
plus one open entry for the unregistered Rust-emitted codes and the remaining strict
`resolve` sites outside this lane.
