# Summary

Implementation receipt for lane `licensing_r1`: the remaining packaging inputs for
VAL-F-LICENSE, written 2026-10-27 (second machine: macOS arm64, Python 3.11.17,
Homebrew rustc/cargo 1.99.1, pinned Lean 4.35.0 present but not needed here). Branch
`claude/primordial-language-continue`, nothing committed. This is a worker receipt with
self-test evidence, not a validator verdict. It does not accept VAL-F-LICENSE, does not
publish anything, and does not reopen the owner's Apache-2.0 decision.

The three unresolved items `primordial notices` reported on this host in distribution_r1
are resolved with recorded provenance rather than invented text: the two `system-configuration`
crates' MIT/Apache texts fetched from the upstream repository at the published tag, and the
Rust project's `COPYRIGHT`/`LICENSE-APACHE`/`LICENSE-MIT` at tag `1.99.1` (which resolves to
the exact `commit-hash` of the installed rustc). `primordial notices` now reports
`status: complete`, `unresolved: []`, with two explicit caveats; hiding one supplied resource
flips it back to `incomplete`. `language/LICENSE-PROPOSAL.md` records the implemented
decision, a contribution-terms proposal for the owner, and every notice source with URL,
reference and SHA-256.

# Implemented

- `language/design/licensing.md` (written before product code): research including the
  upstream tag/commit investigation and the standard-library inventory limit; eight
  decisions; test plan.
- `language/primordial/notice_resources/<name>-<version>/`: package data (wheel and sdist)
  holding verbatim upstream texts plus `SOURCE.json` (`schema primordial-notice-resource-1`:
  package, version, repository, ref {kind, name, commit}, per-file url/sha256/bytes/fetched
  time, notes, limits). Three directories:
  - `system-configuration-0.5.1`: `LICENSE-MIT` (SHA-256 `35b22851…562a`, 1,055 B),
    `LICENSE-APACHE` (`a60eea81…59f2`, 10,847 B) from
    `https://raw.githubusercontent.com/mullvad/system-configuration-rs/56e415eb24b0897bef96a9a38fe7883cfbe2bb94/`;
    tag `v0.5.1` is exactly the crate's `.cargo_vcs_info.json` commit.
  - `system-configuration-sys-0.5.0`: same two files and URLs; recorded as tag `v0.5.1` with
    `matches_cargo_vcs_info: false` because the crate's recorded commit `592a4854…ec58` is not
    in the upstream repository (GitHub API 422; raw 404s retained). `v0.5.1` is the earliest
    tag whose `system-configuration-sys/Cargo.toml` declares `0.5.0`; the texts at `v0.5.0`
    are byte-identical.
  - `rust-std-1.99.1`: `COPYRIGHT` (`172020db…c4af`, 1,571 B), `LICENSE-APACHE`
    (`62c7a1e3…636a`, 9,723 B), `LICENSE-MIT` (`b71bd43a…5ea1`, 1,068 B) from
    `https://raw.githubusercontent.com/rust-lang/rust/1.99.1/`; annotated tag `1.99.1` →
    commit `58cf8f9c35b355199727627d07ae34a4e2846d67` = `rustc -vV commit-hash` here.
- `language/primordial/notices.py`: `supplied_resource` (exact name-version match only, schema
  checked), `copy_supplied` (per-file SHA-256 verification; mismatch skips the file and
  becomes an unresolved item), `collect_package` (crate-shipped files win; supplied texts only
  when the crate ships none; `notice_source` is `"crate source"` or
  `"supplied from upstream repository <url> at <kind> <name> (commit <sha>)"`),
  `stdlib_notice(output, toolchain, sysroot=None, resources=None)` (sysroot `COPYRIGHT*` →
  `found`; else `rust-std-<release>` resource → `supplied`, `basis: toolchain-version matched`,
  `commit_matches_tag`, `limits`; else `unresolved`). `build_bundle` adds a `caveats` list
  (standard-library inventory limit, commit mismatch, unreachable publishing commit) that is
  printed but does not change `status`. Markdown gains a "Notice source" column, a supplied
  standard-library section with its limit, and a "Caveats (not missing texts)" section.
- `language/primordial/distribution_cli.py`: `notices --json` output includes `caveats`. No
  new flag; `__main__.py` untouched.
- Resume pass (same day, later session): removed the unused constant `STD_INVENTORY_LIMIT`
  from `notices.py`; the standard-library limit text is read from the resource's `SOURCE.json`
  `limits`, so the constant was dead code. No behaviour change.
- `language/pyproject.toml`: package-data `notice_resources/*/*`. `language/MANIFEST.in`:
  `recursive-include primordial/notice_resources LICENSE-* COPYRIGHT SOURCE.json`.
- `language/design/editor/diagnostic-codes.json`: registered the pre-existing but
  unregistered `E_NATIVE_TOOLCHAIN` (raised by `native_backend.py` and `notices.py`). No new
  code was added.
- `language/LICENSE-PROPOSAL.md`: implemented decision (covered / not covered / owner
  confirmations), contribution-terms proposal (Apache §5 inbound=outbound + DCO sign-off, with
  alternatives; explicitly not in force), and the exact notice-source list with hashes and
  the standard-library limit.
- `language/tests/test_distribution.py`: archive assertions for all ten resource files in
  the wheel and two in the sdist; `test_notice_bundle_covers_the_resolved_graph` now requires
  `status == complete`, `unresolved == []`, hash-verified copies, supplied labels and
  `supplied.repository` for both crates, the `-sys` caveat, `encoding_rs` as crate source,
  and (when the sysroot has no inventory) the supplied standard-library entry with a non-empty
  `limits`; new `test_supplied_texts_are_verified_and_absence_stays_unresolved` covers the
  direct functions without Cargo: unknown crate → unresolved with the old reason; bare
  `system-configuration 0.5.1` → supplied; shipped file wins; one-byte tamper → hash mismatch
  unresolved and no copied file; `stdlib_notice` unresolved / supplied (commit match and
  mismatch reported) / found.

# Left Undone

1. **Per-component Rust standard-library inventory.** The fetched `COPYRIGHT` states that
   `COPYRIGHT.html` and `COPYRIGHT-library.html` are generated at release time and ship only
   with official binary releases; they are not in the repository at any tag and the Homebrew
   sysroot has no `share/doc/rust/`. The supplied entry is the project-level statement and
   both license texts for the exact release, labelled with that limit as a caveat. Obtaining
   the generated inventory means the official `rust-std` 1.99.1 archive or a rustup toolchain;
   neither was downloaded (tens of MB, outside this lane's instructions).
2. **Other targets.** Only `aarch64-apple-darwin` was inventoried; the 18 lockfile crates
   outside the macOS graph remain uninspected (unchanged from the readiness note).
3. **Owner answers.** Copyright holder confirmation, SPDX file headers, whether `compile`
   should emit the bundle beside each binary, and the contribution-terms proposal all await
   the owner. VAL-F-LICENSE requires the owner's response to the proposal; this lane cannot
   supply it.
4. **No independent validation** has run against these artifacts. `language/NOTICE`'s
   standard-library sentence still points only at the sysroot inventory; it was left
   unchanged because it is not wrong (the sysroot is preferred when present) and the lane was
   told not to reword it; the proposal and the bundle carry the fallback description.
5. The full suite was not run (integrator's step); `tests/test_distribution.py` only.

# Files Changed

Product: `language/primordial/notices.py`, `language/primordial/distribution_cli.py`,
`language/pyproject.toml`, `language/MANIFEST.in`,
`language/primordial/notice_resources/{system-configuration-0.5.1,system-configuration-sys-0.5.0,rust-std-1.99.1}/*`
(new), `language/design/editor/diagnostic-codes.json` (one additive entry).
Tests: `language/tests/test_distribution.py`.
Docs: `language/design/licensing.md` (new), `language/LICENSE-PROPOSAL.md` (new).
Evidence: `language/reports/licensing_r1/` (this receipt's directory); the resume session added
`test-distribution-run2-resume.log`, `notices-cli-run3-resume.json`,
`third-party-notices-aarch64-apple-darwin-run3-resume.{json,md}`,
`notices-cli-run4-resume-negative-hidden-resource.json` and
`test-distribution-run3-resume-after-dead-constant-removal.log`.
Not touched: `language/LICENSE`, `language/NOTICE`, `language/primordial/__main__.py`,
`language/README.md`, VALIDATION/REMEMBRANCE/plan/BUGS/STATUS/RESUME. Other lanes'
uncommitted changes seen in `git status` (README.md, SPEC-v1.md, `__main__.py`, trace, benchmarks)
are theirs and were not modified.

# Verification

All commands from the repository root (or `language/`) with
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`, Python
`~/.local/bin/python3.11`, Cargo `--offline --locked` through `cargo metadata`.

| Check | Observed result |
|---|---|
| Upstream fetches (`curl`), `reports/licensing_r1/fetch-log.md` | 9 files saved with SHA-256; mullvad tag list (v0.5.1 = `56e415eb…`); GitHub 422 for the `-sys` publishing commit and two 404 bodies **retained as failed attempts**; rust tag `1.99.1` → `58cf8f9c…` = installed `commit-hash`; `-sys` Cargo.toml version by tag: v0.5.0→0.4.1, v0.5.1→0.5.0 |
| Source-header check across both crates (grep) | Header present in 3 of 5 `src` files of the high-level crate and in `lib.rs`+`build.rs` of `-sys`; my first note said "every file" and was corrected in `SOURCE.json` and the design before anything depended on it |
| `python3.11 -m primordial notices --output … --json` (checkout CLI), `reports/licensing_r1/notices-cli-run1.json`, `third-party-notices-aarch64-apple-darwin.{md,json}` | **`status: complete`, 116 packages, `unresolved: []`, `rust_std: supplied`**, 2 caveats (standard-library inventory limit; `-sys` publishing commit not upstream). Both crates: `LICENSE-MIT`, `LICENSE-APACHE`, source "supplied from upstream repository https://github.com/mullvad/system-configuration-rs at tag v0.5.1 (commit 56e415eb…)". `rust-std-1.99.1/` holds the three files with recorded hashes; Markdown states "toolchain-version matched" and "not shipped by this sysroot" |
| Negative CLI run with `notice_resources/system-configuration-sys-0.5.0` temporarily renamed, `reports/licensing_r1/notices-cli-run2-negative-hidden-resource.json` | **`status: incomplete`**, one unresolved `system-configuration-sys@0.5.0: no license/notice file found in crate source`, table row `**none found** / **none**`; directory restored and confirmed present |
| Existing output directory | `E_HOST_IO` "Notice bundle output already exists", exit 1 |
| `python3.11 -m unittest language.tests.test_distribution -v`, `reports/licensing_r1/test-distribution-run1.log` | **7 passed, 25.3 s, first run** (sdist+wheel build from a staged copy, fresh venv install, installed CLI from an unrelated cwd incl. compile and the notice bundle; the new direct-function test) |
| `git diff --check` | clean |
| Home-path scan of lane files | no `/Users/…` in design, proposal, resources, code, tests or evidence |
| Disk | 2.0 GiB free after the run (≥ 1 GiB kept); scratch left at `/private/tmp/licensing_r1/` |

Not run: the full suite, any other test file, Lean, live provider tests, benchmarks.

## Resume verification (2026-10-27, later session after the first one was interrupted)

The first session died after writing the files above. The resume session re-read every lane
file, treated the receipt as a claim, and re-ran the checks rather than trusting the logs:

| Check | Observed result |
|---|---|
| Resource bytes vs `SOURCE.json` (`shasum -a 256`, `wc -c` on all 7 texts) | All hashes and byte counts equal the recorded values |
| `rustc -vV` | `release: 1.99.1`, `commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67` (Homebrew); `$(rustc --print sysroot)/share/doc` holds only `cargo clippy rustc rustfmt`, no `rust/` |
| `python3.11 -m unittest language.tests.test_distribution -v` before any change, `reports/licensing_r1/test-distribution-run2-resume.log` | **7 passed, 20.7 s** |
| `python3.11 -m primordial notices --output … --json` from `language/`, `reports/licensing_r1/notices-cli-run3-resume.json`, `third-party-notices-aarch64-apple-darwin-run3-resume.{json,md}` | **`status: complete`, 116 packages, `unresolved: []`, `rust_std: supplied`**, 2 caveats. Bundle has 121 entries; `system-configuration-0.5.1/` and `system-configuration-sys-0.5.0/` each hold `LICENSE-APACHE`+`LICENSE-MIT`, `rust-std-1.99.1/` holds `COPYRIGHT`+both texts, all with the recorded hashes. `notice_source` for both crates: "supplied from upstream repository https://github.com/mullvad/system-configuration-rs at tag v0.5.1 (commit 56e415eb…)"; `encoding_rs`: `crate source`; `rust_std.basis: toolchain-version matched`, `commit_matches_tag: true`, `limits` non-empty. Markdown: `Status: **complete**`, "Notice source" column, "toolchain-version matched … not shipped by this sysroot", "Caveats (not missing texts)". The bundle JSON is **byte-identical to the first session's** apart from the `output` path |
| First attempt of that run from the repository root (not `language/`) | `No module named primordial`, exit 1: a cwd mistake in the resume session, not a product fault; retained here as a failed attempt |
| Negative run with `notice_resources/system-configuration-sys-0.5.0` moved out and back, `reports/licensing_r1/notices-cli-run4-resume-negative-hidden-resource.json` | **`status: incomplete`**, one unresolved `system-configuration-sys@0.5.0: no license/notice file found in crate source`; Markdown row `**none found** / **none**`; directory restored (three resource directories present afterwards) |
| Re-run into an existing output directory | `E_HOST_IO` "Notice bundle output already exists", exit 1 |
| Code review of the diffs (`notices.py`, `distribution_cli.py`, `pyproject.toml`, `MANIFEST.in`, `tests/test_distribution.py`, `diagnostic-codes.json`) against this receipt and `design/licensing.md` | Matches the decisions; one gap: `STD_INVENTORY_LIMIT` was defined and never used. Removed |
| `python3.11 -m unittest language.tests.test_distribution -v` after the removal, `reports/licensing_r1/test-distribution-run3-resume-after-dead-constant-removal.log` | **7 passed, 20.2 s** |
| `git diff --check` on lane files; home-path and attribution scans of design, proposal, resources, code, tests, evidence | Clean; the only `/Users/` string is this receipt's own description of the scan, and the only "Co-Authored-By" is the proposal's reference to the AGENTS.md rule |
| `git status` | `__main__.py` (3 added lines, none notice-related) and `README.md`, `SPEC-v1.md`, trace and benchmarks files are other lanes' uncommitted work; untouched |
| Disk | 8.2 GiB free after the runs; scratch left at `/private/tmp/licensing_r1/` |

Not run in the resume session: the full suite, any other test file, Lean, live provider
tests, benchmarks; no upstream re-fetch (the resource bytes were checked against the hashes
recorded at fetch time, not against the network).

# Guidance Suggestions

- Validator (VAL-F-LICENSE): compare `LICENSE-PROPOSAL.md` §1 to `ops/decisions/license-choice.md`;
  re-fetch the six URLs in §3 and compare hashes to `SOURCE.json`; run `primordial notices` from
  an installed wheel and confirm `complete`; tamper with a `notice_resources` file in a copy
  and confirm `incomplete`. The owner's answer to §2 is the missing evidence this lane cannot
  produce; the target should stay pending until it exists.
- Owner: decide the contribution terms (§2), confirm the copyright holder, and say whether
  `compile` should write the bundle beside each binary.
- Future distribution work: if a binary release is prepared, obtain the generated
  `COPYRIGHT-library.html` for the exact rustc release from the official `rust-std` archive
  and add it as `notice_resources/rust-std-<release>/` (the loader will pick it up by release)
  or ensure the build host uses a rustup toolchain whose sysroot ships it.
- `E_NATIVE_TOOLCHAIN` was unregistered for two lanes' worth of releases; a registry check in
  the diagnostics test would catch the next one.

# Shared record snippets

For `language/VALIDATION.md` (new dated section):

```
## 2026-10-27 — Licensing inputs slice (VAL-F-LICENSE packaging inputs), second machine (Claude)

Receipt: `reports/licensing_r1.md`; design: `design/licensing.md`; proposal: `LICENSE-PROPOSAL.md`.

| Check | Observed result |
|---|---|
| `primordial notices` (checkout CLI, aarch64-apple-darwin, rustc 1.99.1 Homebrew) | **status complete, 116 crates, 0 unresolved**, 2 caveats; `system-configuration@0.5.1` and `system-configuration-sys@0.5.0` covered by hash-recorded upstream texts labelled "supplied from upstream repository … at tag v0.5.1"; rust-std `supplied`, toolchain-version matched (tag 1.99.1 = installed commit-hash) |
| Same with one resource directory hidden | **incomplete**, one unresolved item; negative path intact |
| `tests/test_distribution.py` (Python 3.11, Rust) | **7 passed**, 25.3 s, first run |
| Resume session re-verification (same day): hashes, CLI run, negative run, test file | Identical bundle JSON apart from the output path; `complete` / `incomplete` as above; **7 passed** twice (before and after removing a dead constant) |

Limits: the supplied standard-library entry is the repository COPYRIGHT and license texts, not the generated per-component `COPYRIGHT-library.html`; only the macOS graph is inventoried; the owner has not answered the contribution-terms proposal; no independent validation.
```

For `language/REMEMBRANCE.md`:

```
### 2026-10-27 — Licensing inputs

Three honest gaps from the notice bundle were closed with provenance instead of invention. The
two Mullvad crates' license texts live at their repository root, so cargo publish never shipped
them; they are now package data with URL, tag and hash, and the bundle says "supplied", never
"shipped". One surprise: the `-sys` crate's recorded publishing commit does not exist upstream,
so the record names the earliest tag that declares that version and says why. The Rust
COPYRIGHT at the matching tag turned out to be a pointer to an inventory that only official
binary releases carry; I supplied what the tag has and wrote the limit into the bundle rather
than let "complete" imply more than it is. My first draft claimed every source file carried a
license header; grep said otherwise and the record was corrected before anything leaned on it.
```

For root `BUGS_AND_ITERATIONS.md`:

```
- 2026-10-27 licensing_r1: `E_NATIVE_TOOLCHAIN` had been raised by two modules without a registry
  entry; registered. The notice tool's "complete" now has a defined meaning (every crate has text
  with recorded provenance) and a separate caveats list; see `language/LICENSE-PROPOSAL.md` §3.5.
```

For `ops/STATUS.md` / `ops/RESUME.md`: VAL-F-LICENSE packaging inputs implemented
(`language/LICENSE-PROPOSAL.md`, notice bundle complete on this host); pending the owner's
answer on contribution terms and an independent validator run. No release authorized.
