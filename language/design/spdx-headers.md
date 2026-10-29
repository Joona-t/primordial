# SPDX license headers — research, decisions, plan and tests

Recorded 2026-10-27 (lane `spdx_headers_r1`, second machine) before any product file was
changed. Input: the owner's binding decision in `ops/decisions/owner-decisions-2026-10-27.md`,
Licensing item 3: "Yes, add them" — `SPDX-License-Identifier: Apache-2.0` on every Python and
Rust source file under `language/`, with a test that keeps them present. Related records:
`design/licensing.md` (notice bundle, contribution terms), `design/distribution.md` (what the
wheel and sdist carry), `LICENSE-PROPOSAL.md` §1 item 2 (the open point this closes).

## Research

- Inventory on the unmodified tree (`find language -name '*.py' -o -name '*.rs'`, excluding
  `validation/`, `reports/`, `__pycache__/`, `target/`): **103 files**, none carrying any
  `SPDX-License-Identifier` line. Groups: `primordial/**/*.py` (41), `primordial/native_src/src/**/*.rs`
  (23), `tests/*.py` (27), `tests/fixtures/**` (3 `.py`, 1 `.rs`), `tests/native_durable/`
  (`run.py`, `harness.rs`), `benchmarks/*.py` (3), `benchmarks/baseline/src/**/*.rs` (5),
  `proofs/check.py`, `native/checker.rs`, `bench.py`, `live-trials/run_trial.py`,
  `tests/fixtures/native_transport_probe.rs`. The 219 `.py`/`.rs` files under `validation/` and
  `reports/` are validator and lane evidence, excluded by the owner's scope. No vendored or
  generated third-party source file exists under `language/` (the notice resources are license
  texts, not source; `proof_resources/*.lean` is not in scope).
- Three Python files begin with a shebang (`proofs/check.py`, `tests/native_durable/run.py`,
  `live-trials/run_trial.py`). No file in scope has a UTF-8 BOM, CRLF line endings in its first
  two lines, a PEP 263 `coding` declaration (which must stay within the first two lines), or is
  empty. Every Rust file begins with either a `//!` crate/module doc comment, a `//` comment, a
  `use`, or an item; none begins with a `#![...]` inner attribute on line 1 that a preceding
  comment would disturb (a line comment before inner attributes and inner doc comments is legal
  Rust in any case).
- Who reads line 1 of these files:
  - Python: the interpreter. A `#` comment before the module docstring leaves `__doc__` intact
    (`benchmarks/run.py` uses `__doc__` for its `argparse` description); a comment after a
    shebang keeps the shebang effective. `tests/test_editor.py` scans `primordial/**/*.py` and
    `native_src/src/**/*.rs` for diagnostic-code literals (position-independent).
    `tests/test_benchmarks.py` reads the baseline `.rs` sources for forbidden operators, counts
    of `common::checked_add(` and relative positions of two statements (position-independent;
    a comment line adds no match to any of those patterns).
  - Rust: `rustc` (`native/checker.rs` built directly with `-D warnings` by `test_bytecode.py`;
    everything else through Cargo). `rustfmt` is not run by any test.
  - `native_backend.runtime_hash` hashes every `.rs` under `native_src` into the staged runtime
    copy's identity; a changed hash makes `compile` re-stage the runtime crate inside the
    shared Cargo target (`program-build/native_src`), which is the designed behaviour, and no
    committed fixture records that hash.
  - The sdist carries `native_src/src/**/*.rs` and the wheel carries them as package data; the
    normalized sdist's determinism (`tests/test_reproducibility.py`) depends on content, not on
    whether line 1 is a comment.
- `language/LICENSE` SHA-256 is `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`
  (the canonical Apache-2.0 text, byte-exact per `validation/license_scrutiny_r1`).
  `language/NOTICE` line 2 is `Copyright 2026 Joona Tyrninoksa`, confirmed by the owner
  (Licensing item 1). Neither file is edited by this lane.
- SPDX short-form identifiers: the `SPDX-License-Identifier:` tag in a comment on the first
  line(s) of a file is the form the SPDX specification and the REUSE practice describe; it
  needs no copyright line (NOTICE carries the copyright, per the owner's instruction).

## Decisions

1. **Header text and placement, exactly as decided.** Python files get the line
   `# SPDX-License-Identifier: Apache-2.0` as line 1, or as line 2 directly after a shebang
   line (`#!...`). Rust files get `// SPDX-License-Identifier: Apache-2.0` as line 1. One line,
   no blank line inserted, no copyright line, nothing else changes in the file (bytes before and
   after the insertion point are preserved exactly, including line endings).
2. **Scope is a function, defined once.** `language/tools/spdx_headers.py` owns `in_scope()` and
   `iter_sources()`: every regular file (never a symlink) named `*.py` or `*.rs` under
   `language/`, excluding the directory trees `validation/`, `reports/` (evidence, per the owner),
   and the build/cache trees `__pycache__/`, `target/`, `out/`, `.venv/`, `dist/`. The guard test
   imports these functions from the tool so the two cannot drift. There is no allowlist of
   individual paths and no per-file opt-out; a vendored third-party file, if one ever appears,
   must be listed in this note and excluded by directory, not silently skipped.
3. **One tool, two modes, idempotent.** `python3 language/tools/spdx_headers.py --check [--json]`
   reports every file missing the header (exit 1 if any) and never writes;
   `--apply [--json]` inserts the header into exactly those files and leaves files that already
   carry it untouched (a second `--apply` reports zero changes and rewrites nothing). The tool
   refuses to edit, and reports as `refused`, a file whose header position would break it: a
   PEP 263 `coding` declaration in the first two lines (the header would push it out of range),
   a UTF-8 BOM, or a non-UTF-8 first line. Such a file counts as missing and the test fails on
   it, so the condition cannot be ignored. Files are read and written as bytes; the newline
   after the header follows the file's own first line ending (`\n`, or `\r\n` if present).
4. **"Has the header" is strict about position.** A file is compliant only when the header is
   the first line (Rust; Python without shebang) or the second line after a shebang (Python).
   An `SPDX-License-Identifier` line anywhere else, or one naming a different expression, is a
   defect the test names; the tool never "repairs" such a file by inserting a second header.
5. **The guard test** `tests/test_spdx_headers.py` asserts, with the real tree: every in-scope
   file is compliant (the failure message lists every offending path); the scope found at least
   the known groups (so an accidental exclusion of `primordial/` cannot pass vacuously); the
   tool's `--check` through a real subprocess exits 0 on the tree; the tool is idempotent and
   correct on a temporary fixture tree (shebang, plain Python, Rust, CRLF, a `coding` file
   refused, an already-compliant file untouched byte for byte, a `validation/` file skipped);
   `language/LICENSE` hashes to the SHA-256 above; `language/NOTICE` contains the line
   `Copyright 2026 Joona Tyrninoksa`. The test is pure Python, needs no Cargo or Lean, and
   runs in well under a second.
6. **No diagnostic code, no CLI surface, no syntax.** The tool is development tooling under
   `language/tools/`, not part of the `primordial` package, the wheel, or the sdist
   (`MANIFEST.in` lists no `tools/`; `pyproject.toml` finds only `primordial*`). It raises no
   `Diagnostic`, so `design/editor/diagnostic-codes.json` is not edited. `__main__.py` is
   touched only to receive its own header.
7. **`CONTRIBUTING.md` and `LICENSE-PROPOSAL.md` are not edited by this lane.** Both belong to
   the licensing closeout lane, and tonight's rule is that a lane touches only the files it
   names. The one sentence `CONTRIBUTING.md` §5 should gain (every new `.py`/`.rs` under
   `language/` carries the header; `tests/test_spdx_headers.py` enforces it; `tools/spdx_headers.py
   --apply` adds it) and the one-line status for `LICENSE-PROPOSAL.md` §1 item 2 (implemented)
   are written out in the receipt's "Shared record snippets" for the integrator. (Amended after
   implementation: the first draft of this item planned to edit both files.)

## Plan and tests

Order: this note → `tools/spdx_headers.py` → `--check` on the unmodified tree (expect 103
missing, recorded) → `--apply` (expect 103 changed) → `--apply` again (expect 0) →
`tests/test_spdx_headers.py` → confirmations through the real CLI and the tests that compile or
read the touched files: `python -m primordial --version`, `check`/`run` of an example,
`compile` of an app with the shared Cargo target (the runtime crate re-stages because its hash
changed), `tests/test_editor.py`, `tests/test_distribution.py`, `tests/test_reproducibility.py`,
`tests/test_native_execution.py`, `tests/test_bytecode.py` (rustc `-D warnings` on
`native/checker.rs`), `tests/test_native_transport.py` (probe `.rs`), `tests/test_native_durable.py`
(`harness.rs`), `tests/test_interop.py` (Rust fixture), `tests/test_benchmarks.py` (baseline
source assertions) → `CONTRIBUTING.md` / `LICENSE-PROPOSAL.md` → receipt
`reports/spdx_headers_r1.md` with evidence under `reports/spdx_headers_r1/`.

Not established by this lane: the full suite (integrator), any validator's view of
VAL-F-LICENSE, headers on non-source files (`.lean`, `.prm`, `.toml`, `.md`: not requested),
headers on evidence under `validation/` and `reports/` (excluded by the owner), any release.
