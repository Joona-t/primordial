# Independent validation: lane `license_scrutiny_r1`, target VAL-F-LICENSE

Validator run 2026-10-27 (resumed after an interrupted first attempt; every observation
below comes from commands run in this session, none from the earlier partial logs under
`probes/`, which are retained untouched). Host: macOS arm64, rustc/cargo 1.99.1 (Homebrew,
commit `58cf8f9c…`), Python 3.11.17 (`~/.local/bin/python3.11`), setuptools 84.0.0.
Checkout `~/Documents/primordial`, branch `claude/primordial-language-continue`, nothing
committed by this lane. Product read-only; evidence in `evidence/`, probe scripts in
`probes/`, scratch left at `/private/tmp/license_scrutiny_r1/`. Receipts read as claims:
`reports/licensing_r1.md`, `LICENSE-PROPOSAL.md`, `ops/decisions/license-choice.md`,
`ops/decisions/license-implementation-readiness.md`.

## Verdict

| Target | Verdict | One-line basis |
|---|---|---|
| VAL-F-LICENSE | **PASS** | Owner's recorded Apache-2.0 decision is implemented exactly and only for `language/`; LICENSE is byte-exact Apache-2.0; wheel and sdist carry LICENSE, NOTICE and all ten notice resources; installed `primordial notices` is `complete` for all 116 crates of the independently computed macOS graph with AND components, Unicode-3.0 texts and hash-verified, URL/tag/commit-cited supplied texts whose hashes match fresh fetches; nothing outside `language/` relicensed; user `.prm` programs not labelled. Open owner points (contribution terms, copyright holder, SPDX headers, bundle-on-compile) are recorded as pending, not invented. No release authorized or inferred. |

## 1. Owner decision vs implementation (scope: `language/` only)

| Check | Command / source | Observed |
|---|---|---|
| Owner decision | `ops/decisions/license-choice.md` | "owner selected Apache-2.0 on 2026-10-26"; owner answer quoted: "Apache-2.0 (Recommended): permissive reuse with explicit patent terms; closed derivatives allowed."; scope "new `language/` implementation and its packaging; does not silently relicense pre-existing research code or third-party dependencies"; "not permission to publish or push a release". File committed in `71c4c16` by Joona Tyrninoksa (repository owner, `git log`). |
| Proposal §1 quotes the same decision | `LICENSE-PROPOSAL.md` §1 | Same quoted owner words, same date, same `language/`-only scope; options table (MIT, GPL-3.0-only) in the decision file. |
| Python metadata | `language/pyproject.toml` | `license = "Apache-2.0"`, `license-files = ["LICENSE", "NOTICE"]`, `authors = Joona Tyrninoksa`. |
| Native metadata | `language/primordial/native_src/Cargo.toml` | `license = "Apache-2.0"`. SHA-256 of Cargo.toml `33d406a4…5ebb`, Cargo.lock `42f218bc…ceb` — equal to the hashes the proposal §3 states. |
| NOTICE scope | `language/NOTICE` | "Copyright 2026 Joona Tyrninoksa"; explicit "does not apply to" list: research material outside `language/`, Cargo crates, Rust std/toolchain/Python/SQLite/Lean, user `.prm` programs. `git log --format=%an -- language` → only Joona Tyrninoksa (8 commits); whole repository: Joona Tyrninoksa 123, Darkfire 2. |
| Nothing outside `language/` relicensed | `git diff --name-only 71c4c16 HEAD -- . ':!language'` | Only `.gitignore`, `BUGS_AND_ITERATIONS.md`, `ops/RESUME.md`, `ops/STATUS.md`, `ops/lean-toolchain-receipt-second-machine.json`; their added lines mentioning Apache are status notes about `language/LICENSE`. No uncommitted changes outside `language/`. `find` for LICENSE/COPYING/NOTICE outside `language/` → only the two `ops/decisions/license-*.md` notes. Root has no `pyproject.toml`/`Cargo.toml`/`package.json`; root `setup.cfg` is a mutmut config with no license key. The only root-level file mentioning Apache is `BUGS_AND_ITERATIONS.md` (record). |

## 2. LICENSE text

```
shasum -a 256 language/LICENSE
cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30  (11358 bytes)
curl https://www.apache.org/licenses/LICENSE-2.0.txt  → HTTP 200, 11358 bytes,
cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30
```
Byte-identical to the canonical text fetched now (not only to the hash the task gave).

## 3. Wheel and sdist (`evidence/package-cli.json`, `evidence/archive-inspection.txt`)

`cd language && python3.11 -m primordial package --source . --output /private/tmp/license_scrutiny_r1/build/dist --json` → `status: built`, wheel `9af67cdc…1e97` (210,450 B, 76 members), sdist `5eaeaf06…25e` (189,289 B, 118 members), setuptools 84.0.0.

| Check | Wheel | Sdist |
|---|---|---|
| LICENSE present, SHA-256 `cfc7749b…` | `…dist-info/licenses/LICENSE` ✔ | `primordial_language-0.1.0/LICENSE` ✔ |
| NOTICE present, SHA-256 `0f7fddd1…660e` (= checkout NOTICE) | ✔ | ✔ |
| Metadata | `License-Expression: Apache-2.0`, `License-File: LICENSE`, `License-File: NOTICE`, `Author: Joona Tyrninoksa` | PKG-INFO: same three License lines |
| All 10 `notice_resources` files (3 dirs: `rust-std-1.99.1/{COPYRIGHT,LICENSE-APACHE,LICENSE-MIT,SOURCE.json}`, `system-configuration-0.5.1/{LICENSE-APACHE,LICENSE-MIT,SOURCE.json}`, `system-configuration-sys-0.5.0/{…}`) | 10 of 10, hashes equal the SOURCE.json records | 10 of 10 |
| Paths from outside `language/` (GPD/tools/docs/data/experiments) or from reports/validation/live-trials/tests | none | none; no symlinks/hardlinks; no `..` |

Note: the wheel hash differs from the earlier interrupted attempt's (`5b3bd52c…`) because other lanes' uncommitted work (`README.md`, `SPEC-v1.md`, `__main__.py`, new `trace.py`/`trace_cli.py`) is in the staged tree now; not a licensing matter.

## 4. `primordial notices` from the installed wheel, unrelated cwd (`evidence/notices-run1-cli.json`, `evidence/bundle-analysis-aarch64-installed.json`, `evidence/third-party-notices-aarch64-apple-darwin-installed.{json,md}`)

Fresh venv `python3.11 -m venv`, `pip install --no-index --no-deps <wheel>`; `primordial` not on PATH outside the venv; run from `/private/tmp/license_scrutiny_r1/unrelated-cwd`:

```
venv/bin/primordial notices --output /private/tmp/license_scrutiny_r1/notices-run1 --json
status complete, target aarch64-apple-darwin, packages 116, unresolved [], rust_std supplied,
caveats: rust-std inventory limit; system-configuration-sys@0.5.0 publishing commit not upstream
```

Independent inventory: `cargo metadata --offline --locked --format-version 1 --filter-platform aarch64-apple-darwin` (run by me in `native_src/`) → 117 resolved packages, 116 third-party, own `primordial-native 0.1.0 Apache-2.0` (`evidence/expected-crates-aarch64-apple-darwin-from-cargo-metadata.json`). `probes/analyze_bundle.py` compared the bundle to it:

| Check | Observed |
|---|---|
| Crate set | 116 expected = 116 in bundle; missing 0, extra 0; declared-license field equal for all 116; 116 Markdown rows; 117 directories on disk (116 crates + `rust-std-1.99.1`) |
| Every crate has notice text | 0 crates without files; 0 without `notice_source`; all 202 listed crate-source files exist on disk and match their listed SHA-256; all 202 are byte-identical to the crate in `~/.cargo/registry/src`; no notice-named file present in any crate's registry source is absent from the bundle |
| AND components | `encoding_rs 0.8.35`: files `COPYRIGHT, LICENSE-APACHE, LICENSE-MIT, LICENSE-WHATWG`, selected `Apache-2.0, BSD-3-Clause`; COPYRIGHT names Mozilla and WHATWG. `unicode-ident 1.0.24`: files `LICENSE-APACHE, LICENSE-MIT, LICENSE-UNICODE`, selected `Apache-2.0, Unicode-3.0` |
| Unicode-3.0 crates | 19 Unicode-licensed crates in cargo metadata (icu_collections, icu_locale_core, icu_normalizer, icu_normalizer_data, icu_properties, icu_properties_data, icu_provider, litemap, potential_utf, tinystr, unicode-ident, writeable, yoke, yoke-derive, zerofrom, zerofrom-derive, zerotrie, zerovec, zerovec-derive); all 19 have `Unicode-3.0` in selected terms and a text mentioning Unicode (`icu_provider` LICENSE begins "UNICODE LICENSE V3 … Copyright © 2020-2024 Unicode, Inc.") |
| Terms vs text (`evidence/terms-text-spotcheck.txt`) | Selected terms over the graph: Apache-2.0 ×78, MIT ×20, BSD-3-Clause ×1, Unicode-3.0 ×19. For every crate, each selected term has a matching text marker in its copied files (0 problems); all 20 MIT-only crates carry a copyright line |
| Supplied entries cite URL, tag, hash | `system-configuration@0.5.1` and `system-configuration-sys@0.5.0`: `notice_source` = "supplied from upstream repository https://github.com/mullvad/system-configuration-rs at tag v0.5.1 (commit 56e415eb…2bb94)"; each file entry has `url`, `sha256`; `-sys` has `matches_cargo_vcs_info: false` and the caveat. Local registry: neither crate ships any license-named file (`find` → none); `.cargo_vcs_info.json`: 0.5.1 → `56e415eb…`, -sys 0.5.0 → `592a4854…`; `src/lib.rs` headers reference `LICENSE-APACHE`/`LICENSE-MIT` |
| rust-std | `supplied`, `basis: toolchain-version matched`, release 1.99.1, `rustc_commit_hash 58cf8f9c…` = tag commit (`commit_matches_tag: true`), sysroot `/opt/homebrew/Cellar/rust/1.99.1` has `share/doc/{cargo,clippy,rustc,rustfmt}` and no `rust/`; three files on disk match hashes; `limits` non-empty and printed as caveat |
| Own texts in bundle | `LICENSE` SHA-256 `cfc7749b…`, `NOTICE` `0f7fddd1…` (from installed `licenses/` metadata) |
| Checkout CLI (`cd language && python3.11 -m primordial notices …`) | `complete`; bundle JSON identical to the installed run apart from `output`/`toolchain`/`sysroot` fields; `diff -rq` of the two bundle directories shows only the two summary files (path strings) |
| Re-run into existing output | `E_HOST_IO "Notice bundle output already exists"`, exit 1 |

### Upstream re-fetch (`evidence/upstream-fetch-results.txt`)

All with `curl` now (HTTP 200 unless noted), SHA-256 compared to `SOURCE.json` and to the bundle:

| URL | Bytes | SHA-256 | Matches record |
|---|---|---|---|
| mullvad/system-configuration-rs/56e415eb…/LICENSE-MIT | 1055 | `35b22851…562a` | ✔ |
| …/56e415eb…/LICENSE-APACHE | 10847 | `a60eea81…59f2` | ✔ |
| …/v0.5.1/LICENSE-MIT, LICENSE-APACHE | 1055 / 10847 | same two hashes | ✔ (tag content = commit content) |
| rust-lang/rust/1.99.1/COPYRIGHT | 1571 | `172020db…c4af` | ✔ |
| rust-lang/rust/1.99.1/LICENSE-APACHE | 9723 | `62c7a1e3…636a` | ✔ |
| rust-lang/rust/1.99.1/LICENSE-MIT | 1068 | `b71bd43a…5ea1` | ✔ |
| GitHub API `git/ref/tags/v0.5.1` → annotated tag `7139ba48…` → `git/tags/…` → commit `56e415eb24b0897bef96a9a38fe7883cfbe2bb94` | | | ✔ equals recorded commit and crate's vcs commit |
| GitHub API `git/ref/tags/1.99.1` → tag object `213cfbe6…` → commit `58cf8f9c35b355199727627d07ae34a4e2846d67` | | | ✔ equals recorded commit and `rustc -vV commit-hash` |
| `repos/…/commits/592a4854…` (the `-sys` crate's publishing commit) | | HTTP **422** "No commit found for SHA"; raw LICENSE-MIT at that SHA → **404** | ✔ the caveat is true |
| `v0.5.1/system-configuration-sys/Cargo.toml` → `version = "0.5.0"`; `v0.5.0/…` → `version = "0.4.1"` | | | ✔ v0.5.1 is the earliest tag declaring 0.5.0, as recorded |

## 5. User programs are not labelled (`evidence/userprog-compile-general.json`)

From the unrelated cwd with the installed CLI: `check` of a Core program → `{"status":"checked", …}` with no license/copyright field; `compile examples/general/collections.prm` copied as `mygeneral.prm` → native binary (4.4 MB, `backend rust-aot-erased-1`, 16.5 s). The compile JSON contains no license/Apache/copyright/SPDX key (the single `license` substring is my scratch directory name in `path_remap`). Generated program crate `program-build/Cargo.toml`: `name="primordial-program"`, no `license` field; `grep -ri 'licen|apache|copyright|spdx'` over the generated crate (excluding the vendored `native_src` runtime) → nothing; `strings mygeneral-native | grep -i apache|spdx|license` → nothing. `native_backend.py` has no license/Apache/copyright string. NOTICE and the proposal say user `.prm` programs keep their own license.

## 6. Adversarial probes (all against my venv's installed copy of `notice_resources`, restored and `diff -r`-verified identical afterwards; `evidence/tamper-T*.json`)

| Probe | Observed |
|---|---|
| T1 one byte flipped in `system-configuration-0.5.1/LICENSE-MIT` | `incomplete`; unresolved "supplied notice text does not match its recorded hash: LICENSE-MIT"; only `LICENSE-APACHE` copied |
| T2 byte flipped **and** `SOURCE.json` hash rewritten to match | `complete` — the record is unsigned; integrity rests on the wheel/package, not on the record (limit, see below) |
| T3 `SOURCE.json` deleted | `incomplete`, "no license/notice file found in crate source" |
| T4 `SOURCE.json` schema `primordial-notice-resource-2` | `incomplete`, same reason (no cross-schema reading) |
| T5 record `version` 0.5.1 in dir `-sys-0.5.0` | `incomplete`, same reason (no cross-version reuse) |
| T6 `rust-std-1.99.1/LICENSE-APACHE` truncated | `incomplete`, unresolved `rust-std` hash mismatch; `rust_std: unresolved` |
| T7 `rust-std-1.99.1` renamed to `rust-std-1.99.2` | `incomplete`, "no supplied rust-std-1.99.1 texts; obtain them from the rust-lang/rust tag matching rustc --version" |
| T8 supplied text replaced by a symlink to an identical file | `complete`; regular file written to bundle (symlink followed within package data) |
| T9 `-sys-0.5.0` directory removed (receipt's negative case) | `incomplete`; Markdown row `**none found** / **none**` |
| Fake `rustc` on PATH reporting `release: 1.98.0` (`probes/fake-rustc.sh`, `evidence/fake-rustc-release-1.98.0.json`) | `incomplete`, `rust_std: unresolved`, no `rust-std-*` directory, Markdown "**Unresolved:** … no supplied rust-std-1.98.0 texts"; the 116 crates still resolved |
| SIGKILL at 0.25 s (`evidence/interrupt-K1.json`) | exit 137; 52 crate directories written, **no** `THIRD-PARTY-NOTICES.md`/`third-party-notices.json`; rerun → `E_HOST_IO` already exists (partial directory blocks reuse; it carries no status) |
| Two concurrent runs, same output (`evidence/concurrent-C1-*.json`) | one `complete` (121 entries, both summary files), the other `E_HOST_IO "[Errno 17] File exists: 'concurrent-C1'"`; no interleaved writes observed |
| Output is a dangling symlink / an existing file / under a read-only parent | `E_HOST_IO` already exists / already exists / `[Errno 13] Permission denied`; nothing created |
| `--native-root` without Cargo.lock | `E_HOST_IO "Native runtime sources are missing Cargo.lock"` |
| `--native-root` with edited `sha2` pin | `E_NATIVE_TOOLCHAIN` cargo "cannot update the lock file … --locked"; no output dir |
| `--target no-such-target` | `E_NATIVE_TOOLCHAIN` (rustc target lookup failed); no output dir |
| `--target x86_64-unknown-linux-gnu` / `x86_64-pc-windows-msvc` (`evidence/target-linux.json`, `target-windows.json`) | `complete`, 112 / 113 crates, `rust_std: supplied` (host toolchain's 1.99.1 texts). The openssl family (openssl, openssl-sys, openssl-macros, openssl-probe, foreign-types*) is in the Linux bundle with crate-source texts, so those crates are now in the local registry (the 2026-10-26 readiness note found 18 uncached; the registry has since been populated). I did not audit those two graphs' texts term by term |
| `tests/test_distribution.py` (`evidence/test-distribution.log`) | `python3.11 -m unittest language.tests.test_distribution -v` → **7 passed, 44.5 s, OK** (includes fresh-venv install, compile, bundle and the direct-function tamper test) |
| Diagnostic registry | `E_HOST_IO` and `E_NATIVE_TOOLCHAIN` present in `design/editor/diagnostic-codes.json` (`/codes/…`, class `runtime-or-host`) |

## 7. Findings (none blocks the target)

1. **NOTICE wording (low, published text).** `language/NOTICE` line 27 says the Rust standard-library copyright inventory "ships with the toolchain (`share/doc/rust/COPYRIGHT-library.html` in the rustc sysroot)". On the preparing host (Homebrew rustc 1.99.1) `share/doc/rust/` does not exist; the bundle states this correctly as a caveat, NOTICE does not. The receipt acknowledges leaving NOTICE unchanged. A one-sentence qualification ("where the toolchain ships it; otherwise the bundle supplies the version-matched texts") would make NOTICE true on this host.
2. **Concurrent same-output run message (cosmetic).** The loser of the race reports `E_HOST_IO "[Errno 17] File exists: …"` (the raw `mkdir` error) instead of the designed "Notice bundle output already exists". Correct code and refusal; message only.
3. **Interrupted run leaves an unmarked partial directory.** By design the output must be new, so the partial directory refuses a rerun; it has no summary file, so it cannot be mistaken for a complete bundle, but nothing tells the operator it is partial. Observation.
4. **Unsigned provenance record (limit, not defect).** A party who can edit the installed `notice_resources/*/SOURCE.json` can make tampered text pass (T2). The design relies on package integrity; the record is a provenance statement, not a signature. Stated here so nobody reads "hash-verified" as tamper-proof.
5. **Out-of-lane observation.** `compile --json` `path_remap` prints the absolute home path `~/.cargo/registry/src` (unscrubbed in CLI output). Not a licensing matter; noted for the integrator.
6. **Cross-target bundles.** For `--target` other than the host, the standard-library entry is the host toolchain's release texts labelled with the host `rustc -vV`; same release string, so same texts, but the target's `rust-std` component was not inspected. The Markdown already says the inventory is for the listed target only.

## Limits

- The owner's words are recorded by an agent in `ops/decisions/license-choice.md` (committed by the owner's Git identity in `71c4c16`); I cannot verify the conversation itself. The contribution-terms proposal (`LICENSE-PROPOSAL.md` §2) and the §1 open points (copyright holder confirmation, SPDX headers, bundle-on-compile) have **no owner response**; they are correctly labelled as proposals/decision inputs and nothing is in force beyond Apache-2.0 §5. This validation does not treat them as decided and does not authorize any release.
- Only the `aarch64-apple-darwin` graph was audited crate by crate; Linux and Windows bundles were generated and spot-read, not audited.
- The supplied `rust-std` entry is the repository `COPYRIGHT` plus license texts, not the generated per-component `COPYRIGHT-library.html`; I did not obtain the official `rust-std` 1.99.1 archive either.
- License-expression parsing was checked through its outputs on this graph (selected terms vs text markers), not exhaustively over SPDX syntax.
- No full suite run (integrator's step); no Lean, live or benchmark checks (not this lane).
- Disk: 25 GiB free at the end; scratch (~venv, bundles, binaries) left at `/private/tmp/license_scrutiny_r1/`.

## Shared record snippets

For `language/VALIDATION.md`:

```
## 2026-10-27 — Independent validation of VAL-F-LICENSE (lane license_scrutiny_r1, Claude)

Report: `validation/license_scrutiny_r1/report.md`. **PASS.** `language/LICENSE` is byte-identical
to the canonical Apache-2.0 text fetched now (SHA-256 cfc7749b…); pyproject, Cargo and NOTICE carry
the owner's 2026-10-26 decision for `language/` only; no file outside `language/` was relicensed.
Wheel and sdist built with `primordial package` both carry LICENSE, NOTICE and all ten notice
resources. Installed-wheel `primordial notices` from an unrelated cwd: complete, 116/116 crates of an
independently computed `cargo metadata` graph, encoding_rs (Apache+BSD/WHATWG) and unicode-ident
(Apache+Unicode-3.0) AND components kept, 19 Unicode-3.0 crates with Unicode text, supplied Mullvad
and rust-std texts cite URL/tag/commit/hash and match fresh fetches and GitHub tag dereferences; the
-sys publishing commit is confirmed absent upstream (422). Nine tamper probes, a fake 1.98.0 rustc,
SIGKILL and concurrent runs behaved as designed (incomplete / refused); a rewritten SOURCE.json passes
(unsigned record, by design). Compiled user programs carry no license label. Open owner items
(contribution terms, copyright holder, SPDX headers, bundle on compile) remain unanswered; NOTICE's
std-inventory sentence is inaccurate for Homebrew rustc (low). `tests/test_distribution.py` 7 passed.
```

For `ops/STATUS.md` / `ops/RESUME.md`: VAL-F-LICENSE independently validated PASS on the second
machine (report `language/validation/license_scrutiny_r1/report.md`); owner still owes the
contribution-terms answer and the three §1 confirmations; no release authorized.

For root `BUGS_AND_ITERATIONS.md`:

```
- 2026-10-27 license_scrutiny_r1: `language/NOTICE` says the Rust std copyright inventory ships in the
  rustc sysroot; Homebrew rustc has none (the bundle says so, NOTICE does not). Concurrent `notices`
  runs to one output surface the raw "[Errno 17]" text under E_HOST_IO. Neither affects the verdict.
```
