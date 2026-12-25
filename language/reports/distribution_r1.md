# Summary

Implementation receipt for the packaging slice of VAL-F-PACKAGE and the packaging
inputs of VAL-F-LICENSE, written by Claude on 2026-10-26 after the owner asked to
continue from Codex's checkpoint. Branch `claude/primordial-language-continue`,
created from `codex/primordial-language-core` at `71c4c16`. This is a worker
receipt with self-test evidence; it is not an independent gate verdict, and it does
not close VAL-F-LOCK, VAL-F-REPRO, VAL-F-MIGRATION, VAL-F-TRACE or VAL-F-DOCS.

The work ran on a different machine from the checkpoint host: macOS arm64 with
Python 3.11.17 and 3.12.15, Homebrew rustc/cargo 1.99.1 (installed for this work),
no Lean, no Zenith runtime. The Zenith lifecycle steps in `ops/RESUME.md` could not
be executed here and their attention items are untouched.

# Implemented

- `language/pyproject.toml`: setuptools backend, distribution `primordial-language`,
  import package `primordial`, console script `primordial`, Python floor 3.11,
  `License-Expression: Apache-2.0`, `LICENSE`/`NOTICE` as license files, version
  read from `primordial.VERSION`, package data for `native_src/{Cargo.toml,
  Cargo.lock,src/**/*.rs}` and `proof_resources/*.lean`. `MANIFEST.in` allowlists the
  sdist (specs, apps, examples) and prunes reports, validation, live trials, tests,
  stores and build output. The repository root is not a distribution.
- `language/LICENSE`: byte-exact Apache-2.0 text, SHA-256
  `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`.
  `language/NOTICE`: copyright line (repository author) and the scope boundary:
  the `language/` implementation only; not the original research, third-party
  crates, toolchains, or user-authored `.prm` programs.
- `native_src/Cargo.toml`: `license = "Apache-2.0"` and a description, so native
  metadata matches the Python metadata. This changes the embedded runtime resource
  hash of freshly compiled binaries and the frozen-source snapshot hash recorded by
  the interrupted native audits (`Cargo.toml` SHA-256 is now
  `33d406a472f58e515a2139123ebec6a04facfda8ef43ada38fbbaeefd19a5ebb`). `Cargo.lock`
  is unchanged.
- `primordial/notices.py` and `primordial/distribution_cli.py`: `primordial notices
  --output DIR` builds the third-party notice bundle for compiled binaries from
  `cargo metadata --offline --locked --filter-platform <host>` and the local
  registry sources. It copies every license/notice file found per crate, records
  the declared SPDX expression and the branch selected (Apache-2.0 preferred, then
  MIT; every AND component kept), includes Primordial's own LICENSE/NOTICE, points
  at the toolchain's standard-library copyright inventory, and reports every crate
  it cannot resolve. It refuses to overwrite an existing directory and requires Cargo.
- `tests/test_distribution.py`: six methods; see Verification.
- `design/distribution.md`: research, decisions and plan. `README.md`: install
  section and corrected license statement. `.gitignore`: local build output.

# Left Undone

1. **Reproducibility (VAL-F-REPRO):** one build on one machine. The sdist carries
   filesystem timestamps/owners; no two-root comparison, no normalized archive step.
2. **Lockfile (VAL-F-LOCK), migration (VAL-F-MIGRATION), trace (VAL-F-TRACE),
   first-use docs (VAL-F-DOCS):** not started here.
3. **Notice bundle is `incomplete` on this host for three recorded reasons:**
   `system-configuration@0.5.1` and `system-configuration-sys@0.5.0` declare
   `MIT OR Apache-2.0` but ship no license file in their published crate source;
   the Homebrew rustc sysroot has no `share/doc/rust/COPYRIGHT*` inventory. The
   tool reports these instead of inventing texts. Resolving them means obtaining
   the upstream license texts for those two crates and the `COPYRIGHT-library`
   file for the exact rustc release, then deciding where they are bundled.
4. **Compiled-binary delivery:** `compile` does not yet place a notice bundle next
   to the executable or bind one to the build receipt; the bundle is a separate
   command. Decide whether `compile` should emit it by default.
5. **Owner identity:** the copyright line uses the repository author name from Git
   history. Confirm it is the intended legal holder before any release.
6. **Independent validation:** no VAL-F-PACKAGE or VAL-F-LICENSE validator has run
   against these artifacts. The repository remains private; nothing is published.

# Files Changed

Product: `language/pyproject.toml`, `language/MANIFEST.in`, `language/LICENSE`,
`language/NOTICE`, `language/primordial/notices.py`,
`language/primordial/distribution_cli.py`, `language/primordial/__main__.py`
(three lines: optional module, parser registration, dispatch),
`language/primordial/native_src/Cargo.toml` (metadata only).
Tests: `language/tests/test_distribution.py`.
Docs: `language/design/distribution.md`, `language/README.md`, `.gitignore`,
`ops/STATUS.md`, `ops/RESUME.md` (dated resumption notes), `language/VALIDATION.md`,
`language/REMEMBRANCE.md`, root `BUGS_AND_ITERATIONS.md`.
Evidence: `language/reports/distribution_r1/`.

# Verification

Commands ran from the repository root with
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`.
The pinned crates were fetched once with `cargo fetch --locked`; all builds after
that were `--offline --locked`.

- Before any change, `python3.11 -m unittest discover -s language/tests -v`:
  **206 discovered, 195 passed, 2 failures + 8 errors all from the Lean-dependent
  `test_contracts` methods (no Lean on this host), 1 explicit live opt-in skip.**
  Every native test passed with rustc 1.99.1, a different compiler version from
  the checkpoint's 1.93.1. Log: `distribution_r1/language-suite-before-changes.log`.
- `tests/test_distribution.py` (after two recorded failing iterations, retained
  as `test-distribution-initial-failed.log` and `test-distribution-second-failed.log`):
  **6 passed, 11.2 s.** Final log `test-distribution.log`. It builds the sdist and
  wheel from a staged copy, rejects forbidden/absolute/symlink members, installs
  the wheel into a fresh venv with `--no-index --no-deps`, and from an unrelated
  directory with `PYTHONPATH` removed runs `primordial --version`, `check`, `run`
  (indexer output equals the reference evaluator), a type error with an `E_`
  diagnostic, durable inventory `run` three times (paused, committed stock 12,
  identical replay), `runtime-inspect`, legacy `inspect` refusing the general
  store with `E_STORE_SCHEMA`, `compile` of the indexer through the installed CLI
  and execution of the resulting binary with `PATH=/nonexistent` matching the
  reference, and `notices` over the installed package (116 crates; `encoding_rs`
  keeps `LICENSE-WHATWG` and `COPYRIGHT`; `rusqlite` MIT; `unicode-ident`
  Apache-2.0 + Unicode-3.0; second run refuses to overwrite).
- Initial failures were test defects, not product defects: `build_sdist` after
  `build_wheel` in one process wrote the archive into the staging tree (fixed by
  one hook per process); a `/var` symlink path comparison; `inspect` used for a
  general store where the command is `runtime-inspect`; and the SPDX reader raised
  `IndexError` on a truncated expression (`notices.py` now raises `ValueError`).
- Legacy: `PYTHONPATH=tools python3.11 -m unittest tools.test_forge_v1_convergence
  tools.test_forge_adapter -q`: **122 passed.**
- Build receipt with artifact hashes: `distribution_r1/build-receipt.json`
  (wheel 60 members, sdist 98 members). Wheel `METADATA` carries
  `License-Expression: Apache-2.0`, `License-File: LICENSE`, `License-File: NOTICE`,
  `Requires-Python: >=3.11`.
- Notice inventory for this host:
  `distribution_r1/third-party-notices-aarch64-apple-darwin.{md,json}`.
- `git diff --check` clean. Final full-suite results after the changes are in
  `VALIDATION.md` (dated section).

# Guidance Suggestions

Run the VAL-F-PACKAGE and VAL-F-LICENSE validators against the artifacts named in
the build receipt, not against this description. Obtain the two missing crate
license texts and the rustc `COPYRIGHT-library` inventory, then rerun `primordial
notices` and expect `status: complete`. Decide whether `compile` should emit the
bundle beside each binary. Then proceed to VAL-F-REPRO with two clean roots and a
normalized sdist step as `ops/decisions/distribution-readiness.md` describes.
