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

## 2026-10-27 — Closeout: contribution terms adopted, record-path confinement (lane `licensing_closeout_r1`)

Recorded before product code, second machine. Inputs: the owner's binding decisions in
`ops/decisions/owner-decisions-2026-10-27.md` (Licensing items 1 and 2) and the open low
finding of `validation/licensing_revalidation_r1/report.md` §7.1. Out of scope here, owned
by other lanes tonight: SPDX headers (owner item 3) and `compile` writing the notice bundle by
default (owner item 4). `language/LICENSE` and `language/NOTICE` are not touched.

### Research

- Owner item 1 confirms "Copyright 2026 Joona Tyrninoksa"; nothing to change in `NOTICE`,
  `pyproject.toml` or the bundle test that checks the line.
- Owner item 2 adopts `LICENSE-PROPOSAL.md` §2 as written: inbound = outbound under Apache-2.0
  §5, Developer Certificate of Origin 1.1 sign-off on each commit, no CLA, no copyright
  assignment. Apache-2.0 §5 (in `language/LICENSE`) already makes an intentionally submitted
  Contribution licensed under the License "without any additional terms or conditions"; the DCO
  adds a per-commit attestation of the right to submit. The certificate's canonical text is
  "Developer Certificate of Origin, Version 1.1" at developercertificate.org; `git commit -s`
  writes the `Signed-off-by:` trailer. `AGENTS.md` forbids `Co-Authored-By` lines, requires a
  design note before nontrivial implementation, the test suite, and record updates
  (`REMEMBRANCE.md`, `VALIDATION.md`, root `BUGS_AND_ITERATIONS.md`); tonight's lanes write
  receipts under `reports/<lane>.md` instead of editing the shared records directly.
- The defect: `copy_supplied` (`notices.py`) joins each `SOURCE.json` `files[].path` onto the
  resource directory (read) and onto the bundle destination (write) with no check. Reproduced
  here on the unmodified tree (`reports/licensing_closeout_r1/repro-before.log`): a copied
  resource tree whose `system-configuration-0.5.1/SOURCE.json` gained an entry
  `{"path": "../../planted.txt", "sha256": <hash of a planted file two levels up>}` made
  `collect_package` return `unresolved == []` with three files listed, and the planted bytes were
  written to `<bundles>/planted.txt`, the parent of the output directory. An absolute `path`
  behaves the same way because `Path / absolute` is the absolute path. The two shipped
  `SOURCE.json` records and the `rust-std` record only use bare file names. The trust boundary
  (whoever edits installed package data can edit `notices.py`) is unchanged by the fix; the fix
  is defensive, as the validator described it.
- Registered diagnostics that fit: `E_PACKAGE_INPUT` ("runtime-or-host", raised by
  `packaging.py` for package inputs that are symbolic links or missing). A notice resource
  record is package data consumed by the distribution tooling, so a record that names a path
  outside its own directory is a bad package input. No new code is needed; the registry is
  not edited by this lane.

### Decisions

1. **A record path is confined or the run is refused.** In `copy_supplied`, each `files[].path`
   must be a relative path with at least one component and no `..` component, and both the
   resolved source (`resource directory / path`) and the resolved destination (`bundle crate
   directory / path`) must lie inside their respective resolved base directories. Resolution
   follows symlinks, so a symlink planted inside a resource directory that points outside it is
   also refused. Any violation raises `Diagnostic('E_PACKAGE_INPUT', 'Notice resource record
   path escapes its directory: <name>-<version>/<path>')` before any byte is read or written for
   that entry. It is a refusal, not an `unresolved` reason: a hash mismatch means a text is
   missing and the bundle is honestly `incomplete`; an escaping path means the record itself
   is not trustworthy and the run must not keep writing. Through the CLI this is the ordinary
   `{"status": "error", "diagnostic": {"code": "E_PACKAGE_INPUT", ...}}`, exit 1.
2. **One check for both callers.** `collect_package` (crate supplies) and `stdlib_notice`
   (`rust-std-<release>`) share `copy_supplied`, so both are confined by the same code.
3. **The shipped resources are not edited.** Tests tamper a copy of `notice_resources/` in a
   temporary directory, as the existing hash-mismatch test does.
4. **`CONTRIBUTING.md`** states the adopted terms precisely, points at the DCO by title and
   version (no external document copied), explains how a human submitter signs off
   agent-assisted work (the human certifies; the agent is not a party; no `Co-Authored-By`),
   and lists the repository rules from `AGENTS.md` a contribution must meet. It grants nothing
   beyond Apache-2.0 §5 and authorizes no release or visibility change.
5. **`LICENSE-PROPOSAL.md` §2** changes status from proposal to adopted, quoting the owner
   decision file; the open-points list in §1 records that the owner has answered. Substance of
   the proposal is left as the record of what was adopted.
6. **`README.md`** gains one short Contributing paragraph linking `CONTRIBUTING.md`.

### Plan and tests

Order: this note → `notices.py` → `tests/test_distribution.py` → scratch CLI self-test with a
tampered copy of the installed package's resources (scratch venv under
`/private/tmp/licensing_closeout_r1/`, never the checkout) → `CONTRIBUTING.md`,
`LICENSE-PROPOSAL.md`, `README.md` → receipt.

`tests/test_distribution.py`, new `test_tampered_record_paths_are_confined_to_the_bundle`
(direct functions, no Cargo): a copy of `notice_resources/` in a temporary directory; a planted
file outside both the resource copy and the output tree; (a) `files[].path = "../../planted.txt"`
with the planted file's correct hash → `collect_package` raises `E_PACKAGE_INPUT`, the planted
bytes are not written beside the output directory and no bundle directory for the crate exists
with the escaped entry; (b) an absolute path with the correct hash → same refusal; (c) a symlink
inside the resource directory pointing at the planted file, with the correct hash → same refusal
(the resolved source escapes); (d) the same tampering in `rust-std-1.99.1/SOURCE.json` through
`stdlib_notice(..., resources=...)` → same refusal; (e) the untampered copy still yields the two
supplied files, proving the check does not reject the shipped records. Existing tests unchanged.

Not established by this lane: VAL-F-LICENSE acceptance (a validator's job), signed provenance
records (the unsigned-record limit stands), SPDX headers and bundle-on-compile (other lanes),
any public release.

## 2026-10-27 — Repair after `licensing_closeout_scrutiny_r1` (lane `licensing_closeout_r1_repair_1`)

The validator's defects 1–3 and 5 (`validation/licensing_closeout_scrutiny_r1/report.md`), each
reproduced before the change:

1. **Record shape is validated where the record is read.** `supplied_resource` now refuses, as
   `E_PACKAGE_INPUT`, a `SOURCE.json` that is not valid JSON or not an object, and
   `validate_resource_record` refuses a record whose `repository` or `ref.{kind,name,commit}` are
   not strings, whose `files` is not a list, or whose item is not an object with string `path`,
   `sha256` and `url`, or whose `path` contains a NUL byte. The message names the fault and the
   record (`files[2].path contains a NUL byte: system-configuration-0.5.1/SOURCE.json`). The
   schema/package/version mismatch still returns `None` (a record for another package is not a
   fault). `confined_path` additionally maps a `Path()` or `resolve()` failure (NUL byte, symlink
   loop, unreadable component) to `E_PACKAGE_INPUT` instead of a traceback. No new code; the
   trust boundary is unchanged (whoever edits package data can edit `notices.py`). Test:
   `test_malformed_records_are_refused_as_package_input` (13 shapes × crate/std, nothing written).
2. **`compile --no-notices` wired** in `__main__.py` (two lines named by
   `reports/compile_hardening_r1.md`); CLI case added to
   `test_compile_hardening.py::test_cli_compile_writes_the_bundle_by_default` (bundle absent,
   `notices: null`, same `binary_sha256`).
3. **Installed durable test** mints `add-1` with `lock apps/inventory.prm` then `--lock
   apps/primordial.lock`, after asserting the unlocked attempt is `E_LOCK_REQUIRED` with no store.
4. **Documentation**: the SPDX sentence in `CONTRIBUTING.md` §5 and the implemented note in
   `LICENSE-PROPOSAL.md` §1 item 2 (text from `reports/spdx_headers_r1.md`).

Left as found: a refused `notices`/`compile` run leaves the partial bundle directory (owner
policy, validator defect 4).

## 2026-10-27 — Repair round 2 after `licensing_closeout_revalidation_r1` (lane `licensing_closeout_r1_repair_2`)

The revalidator's defect A (`validation/licensing_closeout_revalidation_r1/report.md`, check 18),
reproduced through the CLI on Python 3.11 and 3.15 before the change: a `rust-std` `SOURCE.json`
whose `limits` is an int or `null` passed `validate_resource_record` and ended in a `TypeError`
traceback at `for limit in stdlib['limits']` in `build_bundle`; a `limits` list holding an int
tracebacked one step later in `render_markdown`. Root cause: round 1 validated the fields the
copier reads and not the fields the bundle writer reads afterwards. `validate_resource_record`
now also requires, when present, `limits` and `notes` to be lists of strings and
`ref.matches_cargo_vcs_info` to be a boolean (a string there was silently truth-tested into a
wrong caveat decision); each refusal is the existing `E_PACKAGE_INPUT "Notice resource record is
malformed (<what>): <dir>/SOURCE.json"` with `<what>` such as `limits is not a list`,
`notes[1] is not a string` or `ref.matches_cargo_vcs_info is not a boolean`. Absent `limits` or
`notes` stay allowed (the crate records carry no `limits`). No new code, no new field, trust
boundary unchanged. Test: six shapes added to `test_malformed_records_are_refused_as_package_input`
(now 19 shapes × crate/std). Still left as found: the partial bundle directory after a refusal
(owner policy).

## 2026-10-27 — Repair round 3 after `licensing_closeout_revalidation_r2` (lane `licensing_closeout_r1_repair_3`)

The revalidator's defect B (`validation/licensing_closeout_revalidation_r2/report.md`, check 17),
reproduced at function level and through the CLI before the change: a `SOURCE.json` nested about
1000 levels deep (`'['*1000+']'*1000`, alone or as a value under a matching `schema`) exhausts the
recursive JSON decoder of CPython 3.11 inside `supplied_resource`, and the `RecursionError` passes
the `(ValueError, UnicodeDecodeError)` handler there and the `(Diagnostic, OSError, sqlite3.Error)`
handler in `__main__`: exit 1, empty stdout, a 2.5 kB traceback on stderr. CPython 3.15's decoder
is not recursive, so the same bytes are read and refused as `not a JSON object` (or, for a deep
value under a matching schema with no `package`/`version`, honestly treated as a record for another
package: `None`, then `unresolved`). Root cause: the reader anticipated malformed bytes but not a
decoder that gives up. `supplied_resource` now catches `RecursionError` with the same
`E_PACKAGE_INPUT "Notice resource record is not valid JSON: <dir>/SOURCE.json"`, the way
`lockfile.py`, `contracts.py`, `interop.py` and `capabilities.py` already treat their JSON inputs.
No new code, no depth limit of our own (one canonical way: the decoder decides what it can read,
the reader refuses what it cannot), trust boundary unchanged. Test: a `deep nesting` shape in
`test_malformed_records_are_refused_as_package_input` (now 20 shapes × crate/std); the expected
message is picked by probing the running interpreter's decoder, so the test asserts the exact
refusal on both 3.11 and 3.15 rather than accepting either. Still left as found: the partial
bundle directory after a refusal (owner policy).
