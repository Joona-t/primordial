# Summary

Implementation receipt for VAL-F-REPRO (reproducible builds), written by Claude on
2026-10-27 on `claude/primordial-language-continue`. Two clean directory roots now
produce byte-identical wheels, normalized sdists and native executables on one
toolchain installation, with every input and artifact hash in receipts, and with
tamper and missing-dependency cases rejecting before any artifact is written. This
is a worker receipt with self-test evidence, not an independent gate verdict.

# Implemented

- `primordial/packaging.py`: `stage_sources` (allowlist copy, symlink rejection,
  per-file SHA-256), `build_distribution` (one setuptools hook per process under a
  fixed `SOURCE_DATE_EPOCH`, `PYTHONHASHSEED=0`, no `PYTHONPATH`), `normalize_sdist`
  (GNU tar, sorted members, epoch mtimes, uid/gid 0, empty owner names, 0644/0755
  modes, gzip mtime 0 without filename; rejects symlinks, links, devices, absolute
  or `..` names; verifies normalized content equals raw content), `compare_receipts`.
  Default epoch `1792972800` is the experimental value from
  `ops/decisions/distribution-readiness.md`, not a release date.
- CLI: `primordial package --source <language dir> --output <dir> [--epoch N]` writes
  the wheel, the normalized sdist, the raw sdist under `raw/`, and
  `build-receipt.json`; `primordial package-compare A B` reports identity and names
  differing inputs.
- `native_backend.compile_program`: the program workspace now lives at
  `<target root>/program-build/` with its own copy of `native_src` (refreshed only
  when the runtime source hash changes), an explicit `[workspace]` table and the
  dependency as `path = "native_src"`. Cargo receives
  `--config build.rustflags=[…]` with `--remap-path-prefix` for the runtime
  resource root, the staging directory and the Cargo registry source cache. The
  compile result gains `path_remap`.
- `tests/test_reproducibility.py` (5 methods) and `design/reproducibility.md`.

# Left Undone

1. **Cross-machine and cross-toolchain identity is not claimed.** The binary still
   embeds `/rustc/<commit>/…` and, with Homebrew's rustc, `/opt/homebrew/Cellar/rust/…`
   from the toolchain's own standard-library build; identity holds across roots on
   one installation. A rustup toolchain would embed only `/rustc/…`.
2. **Timestamps inside the wheel** come from `SOURCE_DATE_EPOCH`; a build without it
   set is not reproducible and the CLI always sets it. `primordial compile` has no
   epoch input because the binary carries no build time.
3. **Receipts are not signed.** They record identities; they do not prove who built.
4. The first two-root native run differed (retained log): remapping alone was not
   enough because Cargo hashes a path dependency's location into symbol metadata.
   The workspace staging fixed it. No product oracle was weakened.
5. Independent VAL-F-REPRO validation has not run; this receipt is the worker claim.

# Files Changed

Product: `language/primordial/packaging.py` (new), `language/primordial/distribution_cli.py`,
`language/primordial/native_backend.py`. Tests: `language/tests/test_reproducibility.py`.
Docs: `language/design/reproducibility.md`, `language/design/distribution.md`,
`language/README.md`, plus dated records in `VALIDATION.md`, `REMEMBRANCE.md`, root
`BUGS_AND_ITERATIONS.md`, `plan.md`. Evidence: `language/reports/reproducibility_r1/`.

# Verification

All with `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`
for the shared suite; the two-root tests use their own fresh target directories.

- Measurement before code (recorded in the design note): wheel identical across two
  roots with the epoch set; sdist differing only in mtimes, owner fields and gzip
  header with identical member content; native binary identical across two target
  dirs on one checkout, different across two checkouts because the runtime source
  root path was embedded.
- `test_reproducibility.py`, first run: 4 passed, the native two-root test failed
  with two different hashes (`reproducibility_r1/test-reproducibility-initial-failed.log`).
  After workspace staging: **5 passed, 62.3 s** (`test-reproducibility.log`).
- Native suite after the staging change (`test_native_*.py`): all passed
  (`native-tests-after-staging-change.log`).
- Fresh two-root evidence outside the test harness
  (`reproducibility_r1/two-root-evidence.json`): identical binary SHA-256 and
  Mach-O UUID `85FD4159-AC52-3A3A-8651-7724F1945289` from two differently named
  roots with separate target directories; identical wheel and normalized sdist
  hashes; `package-compare` → `identical`, raw sdists differ as expected; remaining
  absolute path prefixes in the binary: `/primordial-build/`, `/rustc/`,
  `/opt/homebrew/Cellar/rust`. `Cargo.lock` SHA-256
  `42f218bc56ae8365aeca97752ca19e38519d05bf911986a1f4df4a52ae558ceb`; rustc 1.99.1
  (Homebrew), host `aarch64-apple-darwin`.
- Tamper and missing dependency: a flipped checksum in `Cargo.lock` →
  `E_NATIVE_BUILD` mentioning the checksum, no executable written; `CARGO_HOME`
  pointing at an empty directory → `E_NATIVE_BUILD` offline, no executable; an
  existing output path → exit 1 for both `compile` and `package`.
- Edited input (`NOTICE`) → different wheel hash; `package-compare` names `NOTICE`.
- Full suite, Python 3.11.17, Rust 1.99.1, Lean 4.35.0, after changes:
  **217 discovered, 216 passed, 1 explicit live opt-in skip**, 166.2 s
  (`language-suite-py311-rust-lean.log`). The Python 3.15 run is recorded in
  `VALIDATION.md`.

# Guidance Suggestions

Run the VAL-F-REPRO validator against `two-root-evidence.json` by rebuilding in two
new roots and comparing to the recorded hashes, on this toolchain. Then decide
whether a rustup-pinned toolchain should replace Homebrew's for release builds, which
would remove the Cellar paths and make cross-machine comparison meaningful. VAL-F-LOCK
(language-level dependency lockfile) is the natural next gate.
