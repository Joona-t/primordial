# Licensing inputs: supplied notice texts — research, decisions, plan and tests

Recorded 2026-10-27 (lane `licensing_r1`, second machine). Scope: finish the packaging
inputs for VAL-F-LICENSE so a validator can compare them with the owner's recorded
decision. Not in this note: the owner's decision itself (`ops/decisions/license-choice.md`,
Apache-2.0 for the new `language/` implementation only; not reopened here), the wheel
and sdist build (`design/distribution.md`), reproducible builds (`design/reproducibility.md`).

## Research

- `primordial notices` (`primordial/notices.py`, distribution_r1) builds the third-party
  bundle for compiled binaries from `cargo metadata --offline --locked --filter-platform`
  and the local registry sources. On this host it reports `status: incomplete` with three
  unresolved items, recorded in `reports/distribution_r1/third-party-notices-aarch64-apple-darwin.md`:
  1. `system-configuration@0.5.1` declares `MIT OR Apache-2.0`, ships no license file.
  2. `system-configuration-sys@0.5.0` declares `MIT OR Apache-2.0`, ships no license file.
  3. `rust-std`: the Homebrew rustc 1.99.1 sysroot (`/opt/homebrew/Cellar/rust/1.99.1`)
     has no `share/doc/rust/` directory at all, so no `COPYRIGHT*` inventory.
- Both crates' published sources (`~/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/`)
  contain only `Cargo.toml`, `Cargo.toml.orig`, `Cargo.lock`, `.cargo_vcs_info.json`,
  `README.md`, `src/`, `examples/` (and `build.rs` for `-sys`). Some source files carry the
  header "Copyright 2017 Amagicom AB. Licensed under the Apache License, Version 2.0
  <LICENSE-APACHE or ...> or the MIT license <LICENSE-MIT or ...>, at your option": in the
  high-level crate `lib.rs`, `dynamic_store.rs`, `preferences.rs` (not `network_configuration.rs`,
  `network_reachability.rs` or the examples); in `-sys` only `lib.rs` and `build.rs`. (A first
  draft of this note said "every file"; checked with grep, it is not.) The README says
  "License: MIT/Apache-2.0". The referenced files live at the repository root, not in the crate
  subdirectory, which is why `cargo publish` did not include them.
- `cargo metadata` gives `repository = https://github.com/mullvad/system-configuration-rs`
  for both crates. `.cargo_vcs_info.json`:
  - `system-configuration-0.5.1`: commit `56e415eb24b0897bef96a9a38fe7883cfbe2bb94`,
    `path_in_vcs = system-configuration`. The GitHub tags listing shows tag **`v0.5.1`** at
    exactly that commit.
  - `system-configuration-sys-0.5.0`: commit `592a485494be9d63a60e54944dd2fcc4f077ec58`,
    `path_in_vcs = system-configuration-sys`. GitHub returns **422 "No commit found"** for that
    SHA and 404 for raw files at it: the publishing commit was never pushed (or was rewritten).
    The repository's tags are versions of the high-level crate. At tag `v0.5.0` the
    `system-configuration-sys/Cargo.toml` declares `0.4.1`; at tag **`v0.5.1`** it declares
    **`0.5.0`**. `LICENSE-MIT`/`LICENSE-APACHE` at `v0.5.0` and `v0.5.1` are byte-identical
    (same SHA-256), so the text is not in doubt; the exact tag correspondence is recorded as a
    limit rather than hidden.
- Fetched with `curl` on 2026-10-26 UTC (evidence in `reports/licensing_r1/fetch-log.md`):
  - `https://raw.githubusercontent.com/mullvad/system-configuration-rs/56e415eb24b0897bef96a9a38fe7883cfbe2bb94/LICENSE-MIT`
    (1,055 bytes) SHA-256 `35b228510156c3d7bf94b129c81b7e3cc72d347586e632be15686232b342562a`;
    text: "Copyright (c) 2017 Amagicom AB" + the MIT permission notice. This matches the
    source headers' copyright holder.
  - `.../56e415eb24b0897bef96a9a38fe7883cfbe2bb94/LICENSE-APACHE` (10,847 bytes) SHA-256
    `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2`; differs from the
    canonical text in `language/LICENSE` only by a leading blank line (whitespace-insensitive diff).
- `rustc -vV` on this host: `release: 1.99.1`, `commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67`.
  The GitHub tag `1.99.1` in `rust-lang/rust` is an annotated tag whose object is commit
  `58cf8f9c35b355199727627d07ae34a4e2846d67`: the installed compiler is built from exactly
  that tag. Fetched:
  - `https://raw.githubusercontent.com/rust-lang/rust/1.99.1/COPYRIGHT` (1,571 bytes) SHA-256
    `172020dbfd5b53a226dfde77616190a48dcff519b0bc0e6deb91a8450782c4af`.
  - `.../1.99.1/LICENSE-APACHE` (9,723 bytes) SHA-256 `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a`.
  - `.../1.99.1/LICENSE-MIT` (1,068 bytes) SHA-256 `b71bd43a069ca0641a9ecfe585ca7b3c53b5cc1608f8b68321168698e28b5ea1`.
- **Honest limit found while reading the fetched COPYRIGHT:** the file states that Rust is
  dual-licensed Apache-2.0/MIT, that copyrights are retained by contributors, and that the
  per-component inventory (`COPYRIGHT.html` and the standard-library-only
  `COPYRIGHT-library.html`) is *generated at release time by `generate-copyright`* and shipped
  with binary releases. It is not a file in the repository at any tag. The Homebrew
  distribution does not install it. So what this lane can supply for the standard library is
  the project-level license statement and both license texts at the matching tag, not the
  generated per-component inventory. The readiness note (`license-implementation-readiness.md`)
  recorded that inventory on the first machine's rustup toolchain (`COPYRIGHT-library.html`,
  SHA-256 `d93d6585…`); it is absent here and was not downloaded (the official `rust-std`
  dist archive is tens of megabytes and outside this lane's instructions).
- `E_NATIVE_TOOLCHAIN` is raised by `native_backend.py` and `notices.py` but was never
  registered in `design/editor/diagnostic-codes.json`. No new code is needed for this work.

## Decisions

1. **Supplied texts are package data, never invented.** New directory
   `primordial/notice_resources/<name>-<version>/` holds the verbatim fetched files plus a
   `SOURCE.json` that records, per file: the URL fetched, its SHA-256, byte size, and the
   repository reference (kind `tag` or `commit`, name, commit SHA). The directory name is
   keyed by crate `name-version` exactly as the output bundle names crate directories; the
   standard library uses `rust-std-<release>` keyed by the `release:` line of `rustc -vV`.
   `pyproject.toml` package-data and `MANIFEST.in` include `notice_resources/**` so the
   installed package can use them without the checkout.
2. **The crate's own files win.** `notices.py` consults supplied texts only when a crate's
   published source contains no license/notice file. A crate that ships files is reported
   with `notice_source: "crate source"`, unchanged from before. A crate with none whose
   `name-version` matches a resource directory gets the supplied files copied into its bundle
   directory, each verified against the recorded SHA-256 (mismatch → unresolved, reason
   `supplied notice text does not match its recorded hash`), and
   `notice_source: "supplied from upstream repository <url> at <ref>"`. A crate with neither
   stays unresolved with the existing reason. Nothing claims the crate shipped the text.
3. **Standard library: sysroot first, then version-matched supply, labelled.** If the sysroot
   has `share/doc/rust/COPYRIGHT*`, behaviour is unchanged (`status: found`, referenced by path
   and hash). Otherwise, if `notice_resources/rust-std-<release>/SOURCE.json` exists, the files
   are copied into `<bundle>/rust-std-<release>/`, hash-verified, and reported as
   `status: supplied`, `basis: "toolchain-version matched"`, with the recorded tag, commit and
   whether `rustc -vV`'s `commit-hash` equals the recorded tag commit. The inventory limit from
   the research (no generated `COPYRIGHT-library.html`) is emitted verbatim in a `limits` field
   and in the Markdown so a reader cannot mistake the supplied statement for the per-component
   inventory. A `supplied` standard library is not an unresolved item.
4. **`complete` means every entry has license text with a recorded provenance**, either from
   the crate source or from a hash-recorded upstream fetch, and the standard-library entry is
   found or supplied. Caveats that are not missing texts (the inventory limit above, a commit
   hash mismatch) go into a separate `caveats` list that is printed with the summary and does
   not change the status. The negative path is unchanged: a crate with nothing anywhere makes
   the bundle `incomplete`.
5. **No new CLI flag, no new syntax, no change to `__main__.py`.** The command is still
   `primordial notices --output DIR [--target T] [--native-root R] [--json]`; the JSON now
   also carries `caveats`. `distribution_cli.py` is the only CLI file touched.
6. **`E_NATIVE_TOOLCHAIN` is registered** (additive one-line entry) because this lane's module
   raises it; the code and its message are unchanged.
7. **`language/LICENSE` and `language/NOTICE` are not edited.** Their wording was checked and
   contains no error this lane needed to fix. The NOTICE's standard-library sentence points at
   the sysroot inventory; the supplied fallback is documented in `LICENSE-PROPOSAL.md` and the
   bundle itself, which is where a recipient of a binary reads it.
8. **`language/LICENSE-PROPOSAL.md`** states the implemented decision (covered / not covered),
   a contribution-terms proposal for the owner to accept or reject (not a decision), and the
   exact list of notice sources with URLs, refs and hashes. It makes no claim of publication.

## Plan and tests

Implementation order: resources + `SOURCE.json` → `notices.py` (`supplied_resource`,
`collect_package`, `stdlib_notice`, `caveats`, Markdown "Notice source" column) →
`pyproject.toml`/`MANIFEST.in` → diagnostic registry → tests → proposal → receipt.

`tests/test_distribution.py` (the only test file this lane runs):

- `test_archives_contain_only_the_allowlisted_implementation`: wheel and sdist contain
  `primordial/notice_resources/system-configuration-0.5.1/{LICENSE-MIT,LICENSE-APACHE,SOURCE.json}`,
  `system-configuration-sys-0.5.0/...` and `rust-std-1.99.1/{COPYRIGHT,LICENSE-APACHE,LICENSE-MIT,SOURCE.json}`.
- `test_notice_bundle_covers_the_resolved_graph` (installed CLI, from an unrelated cwd):
  `status == 'complete'`, `unresolved == []`; the two crates' entries have `notice_source`
  starting `supplied from upstream repository https://github.com/mullvad/system-configuration-rs at`,
  files `LICENSE-APACHE`, `LICENSE-MIT` present in the bundle with the recorded hashes;
  `encoding_rs`'s `notice_source == 'crate source'`; `rust_std.status in {'found','supplied'}`
  and, when supplied, its files exist in the bundle and `limits` is non-empty; Markdown shows
  `Status: **complete**` and the supplied wording.
- `test_supplied_texts_are_verified_and_absence_stays_unresolved` (direct functions, no
  Cargo): `supplied_resource('no-such-crate', '0.0.0')` is `None`; `collect_package` on a
  synthetic package whose source dir has no license file and no resource → one unresolved item
  with the old reason; a synthetic package named `system-configuration` `0.5.1` with an empty
  source dir → supplied, two files, correct `notice_source`; a corrupted copy of the resource
  (one byte changed, pointed at through a temporary resource root) → unresolved
  `supplied notice text does not match its recorded hash`; `stdlib_notice` with a sysroot
  lacking docs and a release with no resource → `unresolved`.
- `test_license_expression_selection_keeps_and_components`: unchanged.

What this does not establish: acceptance of VAL-F-LICENSE (a validator must compare these
artifacts to the owner's decision and the owner must answer the contribution-terms proposal);
notices for any target other than `aarch64-apple-darwin`; the generated per-component Rust
standard-library inventory; any public release.
