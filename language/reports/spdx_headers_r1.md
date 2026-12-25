# Summary

Lane `spdx_headers_r1`, implementer, 2026-10-27 on the second machine (macOS arm64, Python
3.11.17 at `~/.local/bin/python3.11` and 3.15.1 at `.venv/bin/python`, Homebrew rustc/cargo
1.99.1, shared Cargo target `/private/tmp/primordial-native-readiness/target`). Branch
`claude/primordial-language-continue`; nothing committed, no git state touched. Input: the
owner's binding decision in `ops/decisions/owner-decisions-2026-10-27.md`, Licensing item 3
("Yes, add them").

Every Python and Rust source file under `language/` now carries `SPDX-License-Identifier:
Apache-2.0` as its first line (after a shebang where one exists; before the module docstring),
103 files changed by one inserted line each through an idempotent tool kept at
`language/tools/spdx_headers.py`, never by hand. A guard test `language/tests/test_spdx_headers.py`
walks the same scope through the tool's own functions, names every non-compliant file, checks the
header position, exercises the tool's check mode through a real subprocess and its apply mode on a
fixture tree, and asserts `language/LICENSE` hashes to
`cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` and `language/NOTICE` contains
`Copyright 2026 Joona Tyrninoksa`. No copyright lines were added; `LICENSE`, `NOTICE`, the
diagnostic registry and the CLI are unchanged. The design note `language/design/spdx-headers.md`
was written before any product file changed.

Nothing that reads line 1 broke: `python -m primordial --version` on both interpreters; `check`,
reference `run` and native `compile` of a shipped app through the real CLI (the runtime crate
re-staged under the shared target because its content hash changed, as designed); the compiled
binary ran with `PATH=/nonexistent`; ten test files that compile or read the touched sources
passed. One pre-existing failure is reported honestly: `tests/test_distribution.py`'s installed
durable-run test fails with `E_LOCK_REQUIRED`, another lane's new behaviour, and fails identically
on a scratch copy with every header stripped (Left Undone). This is a worker receipt with
self-test evidence, not a validator verdict; it authorizes no release.

Evidence: `language/reports/spdx_headers_r1/` (check before apply, both apply runs, every test
log, CLI self-test log, the no-header reproduction). Scratch left at `/private/tmp/spdx_headers_r1/`
(compiled binary, notice bundle, the stripped copy).

# Implemented

1. **Design note** `language/design/spdx-headers.md`: inventory (103 files, none with a header;
   three shebang files; no BOM/CRLF/`coding` declarations; the 219 `.py`/`.rs` under `validation/`
   and `reports/` are evidence and excluded; no vendored or generated third-party source found),
   who reads line 1 and why the header is inert for each reader, decisions, plan and tests.
   Decision 7 was amended after implementation (see Left Undone).
2. **Tool** `language/tools/spdx_headers.py` (new directory `language/tools/`; not in the wheel or
   sdist, which find only `primordial*`; no `Diagnostic`, no CLI surface, no syntax):
   - scope defined once: `in_scope()` / `iter_sources()` — regular (non-symlink) `*.py`/`*.rs`
     under the root, not descending `validation/`, `reports/`, `__pycache__/`, `target/`, `out/`,
     `.venv/`, `dist/`, `.git/`;
   - `--check [--json]` never writes; exit 1 when any file is `missing`, `refused` or `misplaced`;
   - `--apply [--json]` inserts `# SPDX-License-Identifier: Apache-2.0` (Python; after a `#!`
     line if present) or `// SPDX-License-Identifier: Apache-2.0` (Rust) as the first line, byte
     for byte otherwise unchanged, newline following the file's own first line ending; files that
     already carry the header on the required line are not rewritten;
   - refuses (and reports) a file the header would break: PEP 263 `coding` declaration in lines
     1–2, UTF-8 BOM, undecodable first line; reports `misplaced` for an `SPDX-License-Identifier`
     line that is not the header line (different expression or wrong position) and never inserts a
     second header.
3. **Headers applied**: 103 files (`primordial/**/*.py` 41, `primordial/native_src/src/**/*.rs`
   23, `tests/*.py` 27, `tests/fixtures/**` 3 `.py` + 1 `.rs`, `tests/native_durable/{run.py,harness.rs}`,
   `benchmarks/*.py` 3, `benchmarks/baseline/src/**/*.rs` 5, `proofs/check.py`, `native/checker.rs`,
   `bench.py`, `live-trials/run_trial.py`, `tests/fixtures/native_transport_probe.rs`). Shebangs
   preserved on `proofs/check.py`, `tests/native_durable/run.py`, `live-trials/run_trial.py`.
   Second `--apply`: 0 changes. Tree now 105 in-scope files (103 + tool + test), all compliant.
4. **Guard test** `language/tests/test_spdx_headers.py` (6 tests, pure Python, 0.06 s):
   every in-scope file compliant (failure message lists every offending path); scope contains the
   decided groups and excludes `validation/`, `reports/`, `__pycache__/`, `target/` while those
   trees really exist; header on line 1 (Rust, Python) or line 2 after a shebang (at least three
   shebang files), no `Copyright` in the first three lines; `--check --json` through a real
   subprocess exits 0 and reports `compliant`; apply on a fixture tree (plain, shebang, CRLF,
   no-trailing-newline Rust, `//!` + `#![...]` Rust, `coding` file refused, compliant file
   untouched, misplaced/other-expression files left alone, `validation/` and `__pycache__/`
   skipped, non-source ignored; second apply changes nothing; shebang file still executes with
   its docstring intact); `LICENSE` SHA-256 and `NOTICE` copyright line.

# Left Undone

- **`tests/test_distribution.py::test_installed_durable_run_commits_once_and_inspects` fails**
  with `E_LOCK_REQUIRED` ("A new durable run identity requires --lock with a verified lockfile; run
  add-1 does not exist in this store and nothing was created"). The code is raised by
  `primordial/general_runtime.py:565`, the durable-policy lane's implementation of the owner's
  "Require --lock for new identities" decision (`reports/durable_policy_r1.md`); the distribution
  test still runs `apps/inventory.prm` with `--store --run-id` and no `--lock`. Reproduced
  identically on a scratch copy with all 104 headers stripped
  (`reports/spdx_headers_r1/test-distribution-durable-without-headers.log`), so it is not a header
  effect. Not fixed here: `test_distribution.py` is not my lane's file and the fix (create a lock
  for `apps/inventory.prm` in the installed-CLI work directory, pass `--lock`) belongs to the
  durable-policy lane or the integrator. The other 8 distribution tests passed, including the
  wheel/sdist member inspection and the installed `compile`.
- **`CONTRIBUTING.md` §5 and `LICENSE-PROPOSAL.md` §1 item 2 not edited** (the licensing
  closeout lane's files). The sentences are in Shared record snippets below. The design note's
  Decision 7 first planned these edits and was amended to say so.
- The headers were added on top of other lanes' uncommitted edits (31 in-scope files carry both;
  67 carry only the one inserted line; 7 are new untracked files). The integrator's diff will
  show one `+` line at the top of each; nothing else in those files was changed by this lane.
- Shared records (`VALIDATION.md`, `REMEMBRANCE.md`, root `BUGS_AND_ITERATIONS.md`, `ops/STATUS.md`,
  `ops/RESUME.md`) not edited; snippets below. No full-suite run (integrator's step).
- Not in scope, by the owner's wording: `.lean`, `.prm`, `.toml`, `.md` files; evidence under
  `validation/` and `reports/`.

# Files Changed

- `language/design/spdx-headers.md` (new)
- `language/tools/spdx_headers.py` (new; new directory)
- `language/tests/test_spdx_headers.py` (new)
- 103 existing `*.py`/`*.rs` files under `language/` (one inserted header line each; the exact
  list is `reports/spdx_headers_r1/apply-first.log`, the per-file verdicts before the change are
  `check-before-apply.json`)
- `language/reports/spdx_headers_r1.md` (this receipt) and `language/reports/spdx_headers_r1/`
  (evidence)

Not changed: `language/LICENSE`, `language/NOTICE`, `pyproject.toml`, `MANIFEST.in`,
`design/editor/diagnostic-codes.json`, `CONTRIBUTING.md`, `LICENSE-PROPOSAL.md`, any file under
`validation/` or `reports/` other than this lane's, any `.lean`/`.prm`/`.toml`/`.md`.

# Verification

All commands from the repository root; `P=~/.local/bin/python3.11`, `V=.venv/bin/python`,
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` exported throughout.

| Step | Command | Result |
|---|---|---|
| Inventory before | `$P language/tools/spdx_headers.py --check --json` | exit 1; 104 scanned (103 + the tool), 1 ok, **103 missing**, 0 refused, 0 misplaced (`check-before-apply.json`) |
| Apply | `$P language/tools/spdx_headers.py --apply` | exit 0; 103 added, listed by path (`apply-first.log`) |
| Idempotence | same with `--apply --json` | exit 0; 104 scanned, 104 ok, `added: []`, `compliant: true` (`apply-second.json`) |
| Guard test, 3.11 | `PYTHONPATH=language $P -m unittest language.tests.test_spdx_headers -v` | **6 tests OK**, 0.055 s (`test-spdx-headers-py311.log`) |
| Guard test, 3.15 | same with `$V` | **6 tests OK** (`test-spdx-headers-py315.log`) |
| Line 1, Python | `PYTHONPATH=language $P -m primordial --version`; same with `$V`; `--help` | `0.1.0` both, exit 0; help lists all 17 subcommands (`cli-selftest.log`) |
| Real CLI check | `$P -m primordial check language/examples/general/collections.prm` | `status checked`, closure hash `cfca2998…fd70` |
| Real CLI run | `$P -m primordial run language/apps/indexer.prm --input-file language/apps/fixtures/index.json --json` | `status complete`, `Outcome<indexer::Index>` Ok, exit 0 (the earlier `run collections.prm` without input → `E_INPUT`, the example needs an input object; not a header effect) |
| Native compile (rustc files changed) | `$P -m primordial compile language/apps/indexer.prm --output /private/tmp/spdx_headers_r1/cli/indexer-native --json` | `status compiled`, backend `rust-aot-erased-1`, 17.7 s wall, binary 5,035,952 B; notice bundle beside it `complete`, 116 packages, 0 unresolved |
| Binary without Python | `PATH=/nonexistent …/indexer-native --input-file language/apps/fixtures/index.json --json` | `status complete`, same index as the reference run, exit 0 |
| `tests/test_editor.py` 3.11 / 3.15 | `PYTHONPATH=language $P -m unittest language.tests.test_editor -v` / `$V` | **13 OK** 1.29 s / **13 OK** 1.90 s (registry completeness scan over `primordial/**/*.py` and `native_src/src/**/*.rs` unaffected) |
| `tests/test_distribution.py` 3.11 | `… language.tests.test_distribution -v` | **9 run, 8 OK, 1 FAIL** (`E_LOCK_REQUIRED`, see Left Undone), 20.6 s (`test_distribution-py311.log`) |
| Same failing test, headers stripped | scratch copy of `language/` with every header removed, `cd /private/tmp/spdx_headers_r1/noheaders && PYTHONPATH=…/noheaders/language $P -m unittest language.tests.test_distribution.DistributionTests.test_installed_durable_run_commits_once_and_inspects -v` | **identical FAIL**, `E_LOCK_REQUIRED` (`test-distribution-durable-without-headers.log`) |
| `tests/test_reproducibility.py` (sdist/wheel, two roots, native two-root) | `… language.tests.test_reproducibility -v` | **6 OK**, 51.4 s: package artifacts and native binaries identical across two roots with the headers in the sources |
| `tests/test_native_execution.py` | `… language.tests.test_native_execution -v` | **10 OK**, 3.9 s (crate rebuilt and behaved) |
| `tests/test_bytecode.py` (`rustc -D warnings` on `native/checker.rs`) | `… language.tests.test_bytecode -v` | **7 OK**, 1.35 s |
| `tests/test_native_transport.py` (probe `.rs` copied into a crate) | `… language.tests.test_native_transport -v` | **7 OK**, 11.4 s |
| `tests/test_native_durable.py` (`harness.rs`, `run.py` with shebang) | `… language.tests.test_native_durable -v` | **16 OK**, 6.9 s |
| `tests/test_interop.py` (Rust fixture crate, Python fixtures) | `… language.tests.test_interop -v` | **15 OK**, 6.7 s |
| `tests/test_benchmarks.py` (reads baseline `.rs` sources) | `… language.tests.test_benchmarks -v` | **29 OK**, 1.4 s |
| Diff shape | `git diff --numstat` joined to the tool's scope | 105 in scope: 67 header-only (`+1 −0`), 31 also carrying other lanes' uncommitted edits, 7 new untracked |
| Hygiene | `git diff --check`; grep for the home directory over my files and evidence; `json.load` of the registry; `df -h /private/tmp` | clean; no home paths after scrubbing to `~`; registry valid and not edited by this lane; 14 GiB free |

Not verified here: the full suite; any validator's view of VAL-F-LICENSE; `rustfmt` (not run by
any test); headers under a future vendored file (none exists).

# Guidance Suggestions

- A validator should try to defeat the guard: a header on line 3 after a blank line, a header
  with trailing spaces, `SPDX-License-Identifier: Apache-2.0 OR MIT`, a symlinked `.py` in
  scope, a file whose shebang is followed by a `coding` line, a `.rs` file under a new directory
  named `target` that is product rather than cache. The tool's exclusion is by directory name,
  which is the one place a product file could hide from the guard.
- The `test_distribution.py` durable test and the `E_LOCK_REQUIRED` policy must be reconciled by
  whoever owns the durable-policy lane before the integrator's full suite; the fix is a lock for
  `apps/inventory.prm` in the installed-CLI work directory plus `--lock`.
- Keep `tools/` out of the wheel and sdist (it is today, by omission in `MANIFEST.in` and the
  `primordial*` package filter); if a `tools/` entry is ever added to `MANIFEST.in`, the
  reproducibility test will notice only if the file changes between roots, so say so in
  `design/distribution.md` at that time.
- `CONTRIBUTING.md` §5 is where the header rule belongs for humans; one sentence (below).

# Shared record snippets

For `language/CONTRIBUTING.md` §5 (one sentence, licensing closeout lane's file):

```
Every Python and Rust source file under `language/` begins with `SPDX-License-Identifier:
Apache-2.0` (after the shebang line, if any); `tests/test_spdx_headers.py` enforces it and
`python3 language/tools/spdx_headers.py --apply` adds it to new files. Do not add copyright
lines to source files; `NOTICE` carries the copyright.
```

For `language/LICENSE-PROPOSAL.md` §1 item 2, after the existing text:

```
*Implemented 2026-10-27* (lane `spdx_headers_r1`): 103 files, `tools/spdx_headers.py`,
guard test `tests/test_spdx_headers.py`; see `design/spdx-headers.md`.
```

For `language/VALIDATION.md` (append to the 2026-10-27 night section):

```
SPDX headers (lane spdx_headers_r1, Claude; receipt `reports/spdx_headers_r1.md`): owner Licensing
item 3 implemented. 103 `*.py`/`*.rs` files under `language/` (excluding `validation/` and `reports/`
as evidence) gained `SPDX-License-Identifier: Apache-2.0` as line 1 (line 2 after a shebang, three
files) through the idempotent `tools/spdx_headers.py` (second apply: 0 changes); no copyright lines.
`tests/test_spdx_headers.py` (6 tests) walks the tool's own scope, names every non-compliant file,
checks header position, runs `--check` as a subprocess and `--apply` on a fixture tree, and pins
`LICENSE` SHA-256 `cfc7749b…3d30` and the NOTICE line `Copyright 2026 Joona Tyrninoksa`. Line-1
readers confirmed unbroken: `--version` on 3.11 and 3.15; real-CLI `check`/`run`/`compile` of
`apps/indexer.prm` (binary 5.0 MB, notice bundle complete 116/0); test files editor 13/13,
reproducibility 6/6 (two-root package and native identity hold), native_execution 10/10, bytecode
7/7, native_transport 7/7, native_durable 16/16, interop 15/15, benchmarks 29/29. Open:
`test_distribution.py` installed durable run fails with the durable-policy lane's `E_LOCK_REQUIRED`,
identically with all headers stripped (8/9 pass); the test needs `--lock`.
```

For `language/REMEMBRANCE.md`:

```
### 2026-10-27 — SPDX headers

The mechanical change was mechanical: one line at the top of 103 files, inserted by a tool that
refuses anything it would break and changes nothing on a second run. What earned the time was
deciding what "has the header" means (the first line, or the second after a shebang, nothing
else) and making the test and the tool share one definition of scope so neither can drift. The
one failure found along the way was not mine: an installed-CLI test still mints a durable run
without `--lock`, and tonight that is refused. Proving a failure is not yours by stripping your
change and watching it fail the same way is cheaper than arguing.
```

For root `BUGS_AND_ITERATIONS.md`:

```
- 2026-10-27 spdx_headers_r1: SPDX headers on all 103 Python/Rust sources under language/ via
  `tools/spdx_headers.py`; guard `tests/test_spdx_headers.py`. Open: `test_distribution.py`
  durable test vs `E_LOCK_REQUIRED` (durable-policy lane), fails with or without the headers.
```

For `ops/STATUS.md` / `ops/RESUME.md`: owner Licensing item 3 implemented (headers, tool, guard
test); `CONTRIBUTING.md` sentence and `LICENSE-PROPOSAL.md` status line pending (snippets above);
`test_distribution.py` durable test needs `--lock` after the durable-policy lane's change.
