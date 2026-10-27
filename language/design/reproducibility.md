# Reproducible builds — research and plan (VAL-F-REPRO)

Recorded 2026-10-26 by Claude on `claude/primordial-language-continue`. Contract:
pinned source, dependency and compiler identities must yield byte-identical artifacts
across two clean directory roots, with environment assumptions and platform limits
explicit; evidence is two clean builds, compiler and lock hashes, artifact hash
equality, and tamper or missing-dependency rejection with no stale artifacts.

## Research: what actually differed

Measured on this host (macOS arm64, Python 3.11.17/3.15.1, setuptools 84, Homebrew
rustc 1.99.1) before any code change:

| Artifact | Two clean roots, fixed `SOURCE_DATE_EPOCH` | Cause |
|---|---|---|
| Wheel | **identical** (`ac04dca5…`) | setuptools' wheel writer honours the epoch; RECORD hashes content |
| Sdist | different | 27 members differ in `mtime` (sub-second floats from the filesystem), `uid`/`uname` (501/joona), and the gzip header carries a build-time mtime; member order and every member's content were identical |
| Native binary, two target dirs, same checkout | **identical**, same Mach-O UUID | ld64 derives the UUID from content |
| Native binary, two different checkout roots | different | 23 embedded strings carry the native source root (`…/primordial/native_src/src/*.rs`, from panic locations); 647 carry `~/.cargo/registry/src/<index>/…`; 78 carry `/rustc/<commit>/…` (already remapped by the toolchain); 39 carry `/opt/homebrew/Cellar/rust/…` (Homebrew's std build) |

`distribution-readiness.md` predicted the sdist problem (setuptools'
`make_tarball` ignores `SOURCE_DATE_EPOCH`) and asked for a normalized archive step and
for `--remap-path-prefix` on native builds; both are confirmed necessary.

## Decisions

1. **Normalized sdist is the release artifact; the raw backend output is kept as
   diagnostic evidence.** Normalization rewrites the tar in GNU format with members
   sorted by name, `mtime = SOURCE_DATE_EPOCH`, `uid = gid = 0`, empty `uname`/`gname`,
   mode `0644` for files and `0755` for directories or executables, and gzips with
   `mtime = 0`, no embedded filename, level 9. Symlinks, hard links, absolute names
   and `..` components are rejected. The normalized archive's extracted content (names
   and SHA-256 per member) must equal the raw archive's, and that check is recorded.
2. **Wheel**: built with `SOURCE_DATE_EPOCH` and `PYTHONHASHSEED=0`, one backend hook
   per process (the wheel hook changes the working directory), no `PYTHONPATH`.
3. **Native path remapping** in `native_backend.compile_program`: Cargo is given
   `--config build.rustflags=[…]` with `--remap-path-prefix` for the native source
   root (`/primordial-build/native_src`), the staging directory
   (`/primordial-build/program`) and the Cargo registry source directory
   (`/primordial-build/registry`); resolved and unresolved spellings of each are both
   mapped. The compile result records the mapping. Paths the toolchain itself embeds
   (`/rustc/<commit>` and, for Homebrew builds, `/opt/homebrew/Cellar/rust/…`) are
   outside the compiler's control: identity therefore holds across roots on one
   toolchain installation, not across differently built toolchains. That is the
   platform limit the contract asks to make explicit.
4. **Build workspace inside the target root.** The first two-root native test still
   differed after remapping: Cargo hashes a path dependency's *location* into the
   `-C metadata` symbol hash unless that path lies inside the workspace root, and the
   runtime crate was referenced at its installed location. `compile_program` now
   stages a workspace at `<target root>/program-build/` with its own copy of
   `native_src` (refreshed only when the runtime source hash changes, so cached
   compilation of the runtime survives), an explicit `[workspace]` table, and the
   dependency as `path = "native_src"`. The build lock already serializes access to
   the target root, so the fixed location is safe. The staging directory is remapped
   to `/primordial-build/program`.
5. **Receipts.** `primordial package --source <language dir> --output <dir>` stages the
   allowlisted inputs in a temporary directory (any symbolic link among them, to a file,
   a directory or nothing, is `E_PACKAGE_INPUT` before the copy; the first version
   dereferenced links and only checked the copy, found by `validation/fgates_scrutiny_r1`
   D2), builds, normalizes, and writes
   `build-receipt.json`: epoch, interpreter, setuptools version, platform, SHA-256 of
   every staged input plus an aggregate, artifact SHA-256/size/member counts, the
   raw sdist's hash, and the normalization statement. `primordial package-compare
   A B` reports whether two receipts' artifacts agree and which inputs differ.
   The epoch defaults to `1792972800` (the experimental value in
   `distribution-readiness.md`), not a release timestamp.
6. **Rejections already present and now exercised:** `cargo --locked --offline`
   refuses a lockfile whose checksum was altered and a registry that lacks a pinned
   crate; `compile` and `package` refuse to overwrite an existing output; the
   backend refuses when runtime resources change during a build.

## Plan and tests (`tests/test_reproducibility.py`)

- Copy `language/` to two differently named roots. Run `primordial package` from
  each with the default epoch. Assert wheel hashes equal, normalized sdist hashes
  equal, normalized content equals raw content, receipts' input aggregates equal;
  `package-compare` reports identical. Edit `NOTICE` in one root, rebuild: the wheel
  hash changes and `package-compare` names `NOTICE`.
- Compile `apps/indexer.prm` from each root with its own fresh `CARGO_TARGET_DIR`.
  Assert identical binary hashes, identical run output, and that neither root's
  path occurs in the binary. Cargo absence is an error, not a skip.
- Tamper: alter one checksum in a copy of `Cargo.lock` → `E_NATIVE_BUILD`; point
  `CARGO_HOME` at an empty directory → `E_NATIVE_BUILD` offline; existing output →
  `E_HOST_IO`; no partial output remains in either case.
- Unit checks for `normalize_sdist` rejections (symlink member, absolute name).

Not established by this work: cross-machine identity (toolchain-embedded paths and
system library versions differ), identity across rustc versions, or that the
Homebrew toolchain itself is reproducible. Those are recorded as limits, not waived.
