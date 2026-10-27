# Revalidation of VAL-F-LICENSE after repair: lane `licensing_revalidation_r1`

Validator run 2026-10-27 on the second machine (macOS arm64, rustc/cargo 1.99.1 Homebrew,
commit `58cf8f9c…`, Python 3.11.17 at `~/.local/bin/python3.11`, setuptools 84.0.0). Checkout
`~/Documents/primordial`, branch `claude/primordial-language-continue`; nothing committed, product
read-only for this lane. Every observation below comes from commands run in this session. The
earlier report `validation/license_scrutiny_r1/report.md` (PASS, three low findings) and the repair
receipt `reports/licensing_repair_1.md` were read as claims; the earlier lane's `probes/analyze_bundle.py`
and `fake-rustc.sh` were reused by running them again. Evidence: `evidence/`; probes: `probes/`;
scratch left at `/private/tmp/licensing_revalidation_r1/`. Shared Cargo target
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` throughout.

## Verdict

| Target | Verdict | One-line basis |
|---|---|---|
| VAL-F-LICENSE | **PASS** | Owner's recorded Apache-2.0 decision is implemented exactly and only for `language/`; `LICENSE` is byte-identical to the apache.org text fetched now; wheel and sdist rebuilt after the repair carry LICENSE, the repaired NOTICE (`a4e85088…ba04`) and all ten notice resources; installed-wheel `primordial notices` is `complete` for all 116 crates of an independently computed graph with AND components and Unicode-3.0 texts; supplied texts cite URL, tag and commit and match fresh fetches; nothing outside `language/` relicensed; compiled user programs carry no label. All three earlier defects are closed. One new low-severity robustness finding (tampered `SOURCE.json` path traversal, same trust boundary as the known unsigned-record limit) does not block the target. No release authorized or inferred. |

## Earlier defects: closed or not

| # | Earlier finding (`license_scrutiny_r1` §7) | Repair claim | Re-run now | Status |
|---|---|---|---|---|
| 1 | `NOTICE` said the Rust std copyright inventory ships in the rustc sysroot; false on Homebrew rustc | Sentence qualified: official binary releases ship `share/doc/rust/COPYRIGHT-library.html`; other builds (Homebrew) do not; `primordial notices` then supplies version-matched texts and records the limit | `language/NOTICE` lines 23–31 read exactly that; SHA-256 `a4e85088ffa8f2dd186ccde45785a978b3efcfaeead19b3ecbd3a2d7e18aba04`. `ls $(rustc --print sysroot)/share/doc` → `cargo clippy rustc rustfmt`, no `rust/`. Claim about official releases checked against rust-lang/rust at tag 1.99.1: `src/bootstrap/src/core/build_steps/dist.rs` lines 651–654 install the `GenerateCopyright` output into `share/doc/rust`; `src/tools/generate-copyright/src/main.rs` lines 104/112 name templates `COPYRIGHT.html` and `COPYRIGHT-library.html`. The rebuilt wheel, sdist and the bundle's `NOTICE` all carry the new text (hash equal, "Homebrew rustc, for example" present). | **Closed** |
| 2 | Loser of two concurrent `notices` runs to one output reported raw `[Errno 17] File exists` under `E_HOST_IO` | `mkdir` is now the claim; `FileExistsError` → `Diagnostic('E_HOST_IO', 'Notice bundle output already exists')` | Two simultaneous `python3.11 -m primordial notices --output …/concurrent-A --json` from `language/`: winner `complete`, 116 packages, 121 entries; loser `{"status": "error", "diagnostic": {"code": "E_HOST_IO", "message": "Notice bundle output already exists"}}`, exit 1. Rerun into it: same diagnostic. Forced race (`probes/race_direct.py` against the installed package: `resolved_graph` patched to create the output after the real `cargo metadata` and before `mkdir`): `{"code": "E_HOST_IO", "message": "Notice bundle output already exists", "errno_in_message": false, "existed_before_graph": false, "rival_dir_contents": ["THIRD-PARTY-NOTICES.md"], "rival_text_intact": true}` (`evidence/race-direct.json`). New test `test_output_claimed_after_the_check_is_refused_as_already_existing` passed. | **Closed** |
| 3 | `compile --json` `path_remap` printed the absolute home path of the Cargo registry | `reported_remap` rewrites keys under `Path.home()` as `~` in the report only; rustc flags unchanged | Installed CLI from `/private/tmp/licensing_revalidation_r1/unrelated-cwd`: `path_remap` = `{"/private/tmp/licensing_revalidation_r1/venv/…/primordial/native_src": "/primordial-build/native_src", "/private/tmp/primordial-native-readiness/target/program-build": "/primordial-build/program", "~/.cargo/registry/src": "/primordial-build/registry"}`, 0 `/Users/` occurrences (`evidence/userprog-compile-installed.json`). Checkout CLI (`PYTHONPATH=…/language`): `~/.cargo/registry/src` and `~/Documents/primordial/language/primordial/native_src`, 0 `/Users/` (`evidence/userprog-compile-checkout.json`). Binary SHA-256 `93b31c29…302b` identical from the installed wheel, the checkout and the redirected-HOME run below, so the report-only change leaves the binary alone. `strings` of the binary: no home path. New test `test_reported_remap_hides_the_home_directory_but_rustc_keeps_exact_prefixes` passed. | **Closed** (one edge noted in §5) |

## 1. Owner decision vs implementation (scope `language/` only)

| Check | Observed |
|---|---|
| `ops/decisions/license-choice.md` | Unchanged since commit `71c4c16` (Joona Tyrninoksa, 2026-10-26; `git status` clean for it; SHA-256 `64592d15…f67a`). Owner answer quoted: "Apache-2.0 (Recommended): permissive reuse with explicit patent terms; closed derivatives allowed." Scope: "the new `language/` implementation and its packaging; it does not silently relicense pre-existing research code or third-party dependencies." "An owner choice here is not permission to publish or push a release." |
| `LICENSE-PROPOSAL.md` §1 | Same quoted words, date and scope; open owner points (copyright holder, SPDX headers, bundle-on-compile) and the contribution-terms proposal still marked as proposals with no owner response. |
| `language/pyproject.toml` | `license = "Apache-2.0"`, `license-files = ["LICENSE", "NOTICE"]`, `authors = Joona Tyrninoksa`. |
| `native_src/Cargo.toml` | `license = "Apache-2.0"`; Cargo.toml SHA-256 `33d406a4…5ebb`, Cargo.lock `42f218bc…ceb` (both equal to the proposal §3 and to the bundle's recorded hashes). |
| `language/NOTICE` | "Copyright 2026 Joona Tyrninoksa"; explicit not-covered list (research material outside `language/`, Cargo crates, Rust std/toolchain/Python/SQLite/Lean, user `.prm` programs); repaired std sentence (above). |
| Nothing outside `language/` relicensed | `git diff --name-only 71c4c16 HEAD -- . ':!language'` → `.gitignore`, `BUGS_AND_ITERATIONS.md`, `ops/RESUME.md`, `ops/STATUS.md`, `ops/lean-toolchain-receipt-second-machine.json` only; `git status` shows no uncommitted change outside `language/`. `find` for LICENSE/COPYING/NOTICE outside `language/` → only `ops/decisions/license-choice.md` and `license-implementation-readiness.md`. Root has no `pyproject.toml`/`Cargo.toml`/`package.json`/`setup.py`; root `setup.cfg` has no license key. Files outside `language/` containing "apache" are status/plan records (`ops/*.json`, `ops/decisions/*.md`, `BUGS_AND_ITERATIONS.md`), none a license grant. |

## 2. LICENSE text

```
shasum -a 256 language/LICENSE → cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30 (11358 bytes)
curl https://www.apache.org/licenses/LICENSE-2.0.txt → HTTP 200, 11358 bytes, same SHA-256; cmp → byte-identical
```

## 3. Wheel and sdist after the repair (`evidence/package-cli.json`, `evidence/archive-inspection.txt`)

`cd language && python3.11 -m primordial package --source . --output /private/tmp/licensing_revalidation_r1/build/dist --json`
→ `status built`; wheel `bb98b9d3…3fe6` (218,675 B, 76 members); sdist `9f704e49…3790` (202,276 B, 118 members). Hashes differ from both earlier receipts as expected (NOTICE and other lanes' files changed).

| Check | Wheel | Sdist |
|---|---|---|
| LICENSE, SHA-256 `cfc7749b…` | `…dist-info/licenses/LICENSE` ✔ | `primordial_language-0.1.0/LICENSE` ✔ |
| NOTICE, SHA-256 `a4e85088…ba04` (= repaired checkout NOTICE) | ✔ | ✔ (contains the Homebrew qualification) |
| Metadata | `License-Expression: Apache-2.0`, `License-File: LICENSE`, `License-File: NOTICE`, `Author: Joona Tyrninoksa` | PKG-INFO: same lines |
| All 10 `notice_resources` files, hash-equal to the checkout | 10 of 10 | 10 of 10 |
| Paths outside `language/` or from reports/validation/live-trials/tests; `..`; symlinks/hardlinks | none | none |

## 4. `primordial notices` from the installed wheel, unrelated cwd

Fresh `python3.11 -m venv`, `pip install --no-index --no-deps <wheel>`; `primordial` is not on PATH outside the venv; run from `/private/tmp/licensing_revalidation_r1/unrelated-cwd` (`evidence/notices-run1-cli.json`):
`status complete, target aarch64-apple-darwin, packages 116, unresolved [], rust_std supplied`, two caveats (rust-std inventory limit; `system-configuration-sys@0.5.0` publishing commit not upstream).

Independent inventory: `cargo metadata --offline --locked --format-version 1 --filter-platform aarch64-apple-darwin` run by me in `native_src/` → 117 resolved, own `primordial-native 0.1.0 Apache-2.0`, 116 third-party (`evidence/expected-crates-aarch64-apple-darwin.json`). `probes/analyze_bundle.py` and `probes/terms_vs_text.py` compared the bundle to it (`evidence/bundle-analysis-aarch64-installed.json`, `evidence/terms-text-check.txt`):

| Check | Observed |
|---|---|
| Crate set | 116 expected = 116 in bundle; missing 0, extra 0; declared license equal for all; 116 Markdown rows; 117 directories (116 crates + `rust-std-1.99.1`) |
| Every crate has notice text | 0 without files, 0 without `notice_source`; every listed file exists and matches its SHA-256; every crate-source file is byte-identical to `~/.cargo/registry/src`; no notice-named file in any crate's registry source is absent from the bundle |
| AND components | `encoding_rs 0.8.35`: files `COPYRIGHT, LICENSE-APACHE, LICENSE-MIT, LICENSE-WHATWG`, selected `Apache-2.0, BSD-3-Clause`. `unicode-ident 1.0.24`: files `LICENSE-APACHE, LICENSE-MIT, LICENSE-UNICODE`, selected `Apache-2.0, Unicode-3.0` |
| Unicode-3.0 crates | 19 in cargo metadata (18 `Unicode-3.0` + unicode-ident's `(MIT OR Apache-2.0) AND Unicode-3.0`); all 19 have `Unicode-3.0` in selected terms and a text mentioning Unicode |
| Terms vs text | Selected terms over the graph: Apache-2.0 ×78, MIT ×20, BSD-3-Clause ×1, Unicode-3.0 ×19; every selected term has a matching marker in that crate's copied texts (0 problems); all MIT-only crates carry a copyright line |
| Supplied entries | `system-configuration@0.5.1` and `system-configuration-sys@0.5.0`: `notice_source` "supplied from upstream repository https://github.com/mullvad/system-configuration-rs at tag v0.5.1 (commit 56e415eb…2bb94)"; each file has `url` and `sha256`; `-sys` has `matches_cargo_vcs_info: false` plus the caveat |
| rust-std | `supplied`, `basis toolchain-version matched`, release 1.99.1, `rustc_commit_hash 58cf8f9c…` = tag commit (`commit_matches_tag: true`), sysroot `/opt/homebrew/Cellar/rust/1.99.1`; three files on disk match; `limits` printed as a caveat and in the Markdown (`evidence/THIRD-PARTY-NOTICES-aarch64-installed.md`) |
| Own texts in bundle | `LICENSE` `cfc7749b…`, `NOTICE` `a4e85088…ba04` (read from installed `licenses/` metadata) |

### Upstream re-fetch (`evidence/upstream-fetch-results.txt`), all `curl` now

| URL | HTTP | Bytes | SHA-256 | Matches record |
|---|---|---|---|---|
| mullvad/system-configuration-rs/56e415eb…/LICENSE-MIT | 200 | 1055 | `35b22851…562a` | ✔ |
| …/56e415eb…/LICENSE-APACHE | 200 | 10847 | `a60eea81…59f2` | ✔ |
| …/v0.5.1/LICENSE-MIT, LICENSE-APACHE | 200 | 1055 / 10847 | same two | ✔ |
| rust-lang/rust/1.99.1/COPYRIGHT | 200 | 1571 | `172020db…c4af` | ✔ |
| rust-lang/rust/1.99.1/LICENSE-APACHE | 200 | 9723 | `62c7a1e3…636a` | ✔ |
| rust-lang/rust/1.99.1/LICENSE-MIT | 200 | 1068 | `b71bd43a…5ea1` | ✔ |
| GitHub API `git/ref/tags/v0.5.1` → tag object `7139ba48…` → commit `56e415eb24b0897bef96a9a38fe7883cfbe2bb94` | | | | ✔ = recorded commit |
| GitHub API `git/ref/tags/1.99.1` → tag object `213cfbe6…` → commit `58cf8f9c35b355199727627d07ae34a4e2846d67` | | | | ✔ = recorded commit and `rustc -vV` |
| `commits/592a4854…` (the `-sys` crate's publishing commit) | **422**; raw LICENSE-MIT at that SHA **404** | | | ✔ caveat is true |
| `v0.5.1/system-configuration-sys/Cargo.toml` → `version = "0.5.0"`; `v0.5.0/…` → `"0.4.1"` | 200 | | | ✔ v0.5.1 is the earliest tag declaring 0.5.0 |

## 5. User programs are not labelled (`evidence/userprog-compile-*.json`)

Installed CLI from the unrelated cwd: `check` → `status checked`, no license/copyright field; `compile mygeneral.prm` → `status compiled`, 4.4 MB binary, `backend rust-aot-erased-1`, 15.4 s; the JSON contains no license/Apache/copyright/SPDX key (the only `licen` substring is my scratch directory name); `strings` of the binary → no apache/spdx/license text and no home path; the binary runs (`--help` → its own `E_ARGUMENT` diagnostic). NOTICE and the proposal state that `.prm` programs keep their own license.

Edge observed for defect 3 (not a defect): with `HOME=/private/tmp/licensing_revalidation_r1/althome` and `CARGO_HOME=<real home>/.cargo`, the report prints the real registry and checkout paths in full (2 `/Users/` occurrences; `evidence/userprog-compile-althome.txt`). `~` is defined relative to the process's `HOME`, which the invoker redirected, so the paths are not under that home; the binary hash is unchanged. Recorded so nobody reads the fix as a general scrubber.

## 6. Fresh adversarial pass (installed venv's `notice_resources` tampered, then restored and `diff -r`-verified identical)

| Probe | Observed |
|---|---|
| T1 one byte flipped in `system-configuration-0.5.1/LICENSE-MIT` | `incomplete`; unresolved "supplied notice text does not match its recorded hash: LICENSE-MIT" |
| T2 byte flipped **and** `SOURCE.json` hash rewritten | `complete` (unsigned record; known limit, unchanged) |
| T3 `system-configuration-sys-0.5.0/SOURCE.json` deleted | `incomplete`; "no license/notice file found in crate source" |
| T6 `rust-std-1.99.1/LICENSE-APACHE` truncated | `incomplete`; `rust_std: unresolved`, hash mismatch named |
| **T10 (new)** `SOURCE.json` file entry `path: "../../__init__.py"` with the correct hash of that file | `complete`; the file was read from `notice_resources/../../__init__.py` (site-packages `primordial/__init__.py`) and **written to `/private/tmp/licensing_revalidation_r1/__init__.py`, outside the output directory** (the parent of the bundle); the entry appears in the bundle record. No write confinement in `copy_supplied` (`notices.py` ~line 196: `copied = destination / item['path']`) |
| **T11 (new)** `SOURCE.json` file entry with an absolute path | `incomplete` only because the hash did not match an existing file; `destination / absolute` resolves to the absolute path itself, so a matching hash would write the same bytes back to that path (no new write). Same root cause as T10 |
| Forced race between `exists()` and `mkdir` (`probes/race_direct.py`) | designed `E_HOST_IO "Notice bundle output already exists"`, rival directory untouched |
| SIGKILL at 0.25 s | exit 137; 61 crate directories written, no `THIRD-PARTY-NOTICES.md`/`third-party-notices.json`; rerun → `E_HOST_IO` already exists (partial directory still unmarked; earlier observation 3, unchanged by design) |
| Fake `rustc` reporting release 1.98.0 (`probes/fake-rustc.sh` on PATH) | `incomplete`; `rust_std: unresolved` "no supplied rust-std-1.98.0 texts"; no `rust-std-*` directory; 116 crates still resolved |
| `--target x86_64-unknown-linux-gnu` / `x86_64-pc-windows-msvc` / `no-such-target` | `complete` 112 / `complete` 113 (host toolchain's std texts, as documented) / `E_NATIVE_TOOLCHAIN` with no output directory |
| Repair hygiene | `git diff --check` on the five changed files clean; `grep /Users/` over them, `reports/licensing_repair_1/` and `LICENSE-PROPOSAL.md` → none (the receipt itself contains the string only inside a `grep "/Users/"` description); `E_HOST_IO`, `E_NATIVE_TOOLCHAIN` registered in `design/editor/diagnostic-codes.json`; no new code added, as the receipt says |
| Tests (`evidence/test-*.log`) | `test_distribution` **8 passed**, 61.3 s; `test_native_build` **4 passed**, 14.3 s; `test_reproducibility` **6 passed**, 105.8 s |

## 7. Findings

1. **New, low: tampered `SOURCE.json` paths are not confined to the bundle (T10/T11).** `copy_supplied` joins `item['path']` onto both the resource directory and the destination without rejecting `..` components or absolute paths, so an edited record can read any file the process can read and write it outside the output directory while the run reports `complete`. The trust boundary is the same as the known unsigned-record limit (whoever can edit installed package data can edit `notices.py`), so this does not change the target verdict; it is a defensive gap in the product, fixable by rejecting any record path that is absolute, contains `..`, or does not resolve inside the resource directory, and adding a test. Not blocking.
2. **Observation (defect 3 edge):** the home-relative report depends on `HOME`; a redirected `HOME` with `CARGO_HOME` under the real home prints the real path. Consistent with the stated design ("under the invoking user's home directory"); documented here only.
3. **Observation:** the compiled binary hash (`93b31c29…`) differs from the repair receipt's (`9f7875b6…`) because `runtime_sources_sha256` changed (`1c21b5f5…` vs `4f1eb0ed…`; another lane has uncommitted edits to `native_src/src/cli.rs`). Three compiles in this session (installed wheel, checkout, redirected HOME) agree byte for byte, so the receipt's "binary unchanged by the report fix" claim is consistent with what I see; not a licensing matter.
4. Earlier observations 3 (unmarked partial directory after interruption), 4 (unsigned record) and 6 (cross-target std texts) remain as stated limits; the repair receipt correctly lists them as not fixed.

## Limits

- The owner's words are recorded by an agent in `ops/decisions/license-choice.md` under the owner's Git identity; the conversation itself is not verifiable here. Contribution terms, copyright-holder confirmation, SPDX headers and bundle-on-compile have no owner response and are not treated as decided. No release is authorized or inferred by this report.
- Only the `aarch64-apple-darwin` graph was audited crate by crate; Linux and Windows bundles were generated and their status read, not audited.
- The supplied `rust-std` texts are the repository COPYRIGHT and license texts, not the generated per-component inventory; the official 1.99.1 binary archive was not obtained. The NOTICE claim about official releases was checked against the rust-lang source at the tag, not against an installed official toolchain.
- The repair's provenance record remains unsigned (T2); "hash-verified" means verified against a record shipped in the same package.
- No full suite run (integrator's step); no Lean, live or benchmark checks (not this lane). Disk: 16 GiB free at the end (`df -h /private/tmp`); scratch (venv, bundles, binaries) left at `/private/tmp/licensing_revalidation_r1/`.

## Shared record snippets

For `language/VALIDATION.md`:

```
## 2026-10-27 — Revalidation of VAL-F-LICENSE after repair (lane licensing_revalidation_r1, Claude)

Report: `validation/licensing_revalidation_r1/report.md`. **PASS; all three license_scrutiny_r1
defects closed.** NOTICE's std-inventory sentence is now true on Homebrew rustc and its claim about
official releases matches rust-lang/rust 1.99.1 (`dist.rs` installs generate-copyright's
`COPYRIGHT-library.html` into `share/doc/rust`); the concurrent-run loser and a forced
exists()/mkdir race both report `E_HOST_IO "Notice bundle output already exists"`; `compile --json`
prints `~`-relative `path_remap` from the installed wheel and the checkout with the binary hash
unchanged across three invocations. Rebuilt wheel and sdist carry LICENSE (cfc7749b…), the repaired
NOTICE (a4e85088…ba04) and all ten notice resources; installed `primordial notices` complete for
116/116 crates of an independent cargo-metadata graph, AND components and 19 Unicode-3.0 texts
present, supplied texts match fresh fetches and GitHub tag dereferences. New low finding: a tampered
`SOURCE.json` file path with `..` writes outside the bundle while reporting complete (same trust
boundary as the unsigned record). `test_distribution` 8, `test_native_build` 4,
`test_reproducibility` 6 passed.
```

For root `BUGS_AND_ITERATIONS.md`:

```
- 2026-10-27 licensing_revalidation_r1: the three licensing findings are confirmed fixed. New low
  item: `notices.py` `copy_supplied` does not confine `SOURCE.json` file paths to the resource and
  output directories (a `../` entry with a matching hash is copied outside the bundle, status
  complete). Attacker must already be able to edit installed package data; harden by rejecting
  absolute or `..` paths in the record.
```

For `ops/STATUS.md` / `ops/RESUME.md`: VAL-F-LICENSE revalidated PASS after `licensing_repair_1`
(report `language/validation/licensing_revalidation_r1/report.md`); one low hardening item open
(record path confinement); owner still owes the contribution-terms answer and the three §1
confirmations; no release authorized.
