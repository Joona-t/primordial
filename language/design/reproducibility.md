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

## 2026-10-27 — Operator rustc flags (D6) and the notice bundle as a compile output

`validation/fgates_revalidation_r1` D6: Cargo honours `RUSTFLAGS` (even empty) over the
`--config build.rustflags` channel decision 3 relied on, so an operator's shell silently
removed the remap while `compile --json` still printed the full `path_remap` table.
Reproduced before the change: baseline `b3c6a20e…` with no registry path in the binary;
`RUSTFLAGS='--cap-lints=warn'` → `ce621dde…`, 255 `/.cargo/registry` strings, receipt
unchanged. Full research and decision in `design/compile-hardening.md` §1; the summary:

- Every Cargo subprocess runs with `RUSTFLAGS`, `CARGO_ENCODED_RUSTFLAGS`,
  `CARGO_BUILD_RUSTFLAGS` and `CARGO_TARGET_*_RUSTFLAGS` removed from its environment. The
  compile result lists the removed names under `cleared_environment` (sorted, possibly
  empty; values are never recorded).
- The backend's own flags travel in `CARGO_ENCODED_RUSTFLAGS`, the highest-precedence source
  Cargo reads, so a config file's `[target.<triple>] rustflags` cannot displace them either.
  The result records `rustflags_channel`. Clearing was preferred to refusing so builds stay
  reproducible regardless of the operator's shell, visibly rather than silently.
- Environment assumption now explicit: `compile` owns rustc flags; there is no override.
  `RUSTC`, `RUSTC_WRAPPER` and `CARGO_BUILD_RUSTC*` are not cleared (they select the
  compiler, which `toolchain` reports) and remain a stated limit.
- The third-party notice bundle is now a compile output (`<output>.notices/`, by owner
  decision) and part of the two-root identity claim: `third-party-notices.json`'s `output`
  field is rewritten to `.`, the bundle carries no timestamps, and the compile result
  records its content hash (`notices.sha256`, sorted paths + NUL + bytes). `sysroot` in the
  record is toolchain identity, the same single-toolchain limit the binary already has.

Tests: `tests/test_reproducibility.py` compiles one root under `RUSTFLAGS='--cap-lints=warn'`
and the other clean, each with a fresh target directory, and asserts identical binaries,
identical bundle hashes and Markdown, no registry path, and `cleared_environment` equal to
exactly the names set. `tests/test_compile_hardening.py` covers the four variable spellings
across two roots on the shared cache and the `cargo_environment` unit behaviour.

## 2026-10-27 — Profile overrides (D7) and bundle ownership (D8), repair round 1

`validation/compile_hardening_scrutiny_r1` D7: `CARGO_PROFILE_RELEASE_*` variables and a
`[profile.release]` table in a `.cargo/config.toml` Cargo discovers changed the binary with
`cleared_environment` empty and nothing in this note naming them. Now (details and measurements
in `design/compile-hardening.md` §5): `CARGO_PROFILE_*` is cleared and named under
`cleared_environment` like the rustc-flag spellings; Cargo runs from the staged manifest's
directory, not the operator's; and the release profile is one explicit table
(`native_backend.RELEASE_PROFILE`, recorded in the result as `release_profile`) written into the
manifest and pinned again through `--config`, which outranks variables and config files.
Environment assumptions now explicit: `compile` owns rustc flags and the top-level
`profile.release` keys; a `[profile.release.package.<crate>]` or `build-override` table in
`$CARGO_HOME/config.toml` or above the target root is a stated limit, as are `RUSTC*` and the
toolchain-embedded paths. Pinning `codegen-units` and `split-debuginfo` explicitly moves the
binary hash once (Cargo hashes explicit profile values into `-C metadata`); identity across roots
is unchanged. D8: the notice bundle directory is created by `write_notices` with an exclusive
`mkdir`, and only a directory that call created is ever removed, so a directory that appears
between the pre-build check and the write is refused and left as found.

## 2026-10-27 — Target triple and the artifact path (D10), repair round 2

`validation/compile_hardening_revalidation_r1` D10: `CARGO_BUILD_TARGET` in the environment or
`[build] target` in a config file Cargo reads moved the build into `<target>/<triple>/`, and the
backend copied the previous program's binary from the assumed `<target>/release/` and reported it as
this program's compile (correct closure hash beside the wrong bytes); an empty cache gave a raw
`[Errno 2]` for the checker. Now (details and measurements in `design/compile-hardening.md` §6):
every Cargo build runs with `--message-format=json-render-diagnostics` and the backend copies the
executable Cargo reports for the binary it built, checked to lie under the build's own target
directory, for the checker and the program alike; `CARGO_BUILD_TARGET` is cleared and named under
`cleared_environment` like the rustc-flag and profile spellings. The change is hash-neutral (the
normal compile is byte-identical before and after), so the baseline does not move and warm caches
stay warm. Environment assumptions now explicit: `compile` builds for Cargo's default target and
locates artifacts through Cargo's report, never an assumed path. New stated limit: a `[build]
target` key in `$CARGO_HOME/config.toml` or above the target root still selects the triple; the
binary is then this program's, but a host triple spelled out that way hashes differently from the
default build and nothing in the result names it. Pinning `--target <host>` would close that at
the cost of a baseline move and a cold rebuild per cache (measured, not taken; owner decision).

## 2026-10-27 — Incremental compilation (D11), repair round 3

`validation/compile_hardening_revalidation_r2` D11: `CARGO_INCREMENTAL=1`, `CARGO_BUILD_INCREMENTAL=true`
or `[build] incremental = true` in a config file Cargo reads changed the binary (`1ba88753…` →
`b31d6288…` in this lane's fresh target; the validator saw `792861da…` → `ed49d4b7…`) while the
result said `release_profile.incremental: false` and `cleared_environment: []`: Cargo lets those two
channels outrank the profile's `incremental` key that §D7 pinned. Now (details and measurements in
`design/compile-hardening.md` §7): both variables are cleared and named under `cleared_environment`
like the rustc-flag, profile and target spellings, and `build.incremental=false` is pinned through
`--config` (`native_backend.BUILD_CONFIG`, `build_config()`), which outranks every config file, so
the profile the result records is the profile the build used. Hash-neutral: the clean compile is
byte-identical before and after, so the baseline does not move. Environment assumption now
explicit: `compile` owns incremental compilation (off). The config-file spelling is defeated, not
recorded, like the `[profile.release]` tables of D7.
