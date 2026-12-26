# License implementation and proposal for the Primordial language implementation

> **SUPERSEDED (2026-12-26):** This historical October 2026 internal Apache-2.0 licensing
> proposal has been **superseded** by the public v1.4 release of Primordial under a unified
> **GNU AGPL-3.0 (`AGPL-3.0-or-later`) + Commercial dual-licensing** model. See the
> authoritative licensing documents: [`../LICENSE`](../LICENSE), [`LICENSE`](LICENSE),
> [`../COMMERCIAL_LICENSE.md`](../COMMERCIAL_LICENSE.md), [`../DATA_LICENSE`](../DATA_LICENSE),
> and [`CONTRIBUTING.md`](CONTRIBUTING.md). This file is preserved solely as a historical
> record of early notice-bundle provenance.

Status: historical archive record (superseded 2026-12-26), originally prepared 2026-10-27 by the `licensing_r1` lane for the owner
and for the VAL-F-LICENSE validator; status updated the same day by the `licensing_closeout_r1`
lane after the owner's decisions in `ops/decisions/owner-decisions-2026-10-27.md`. It records
what has been applied from the owner's decision, states what it does not cover, records the
contribution terms the owner adopted (§2, now in force through `CONTRIBUTING.md`), and lists
every notice source with its provenance. Nothing in this file authorizes publication, a
visibility change, a push, or a release.

## 1. The implemented decision

The owner selected **Apache License, Version 2.0** on 2026-10-26 for the new language
implementation only (`ops/decisions/license-choice.md`; owner's words: "Apache-2.0
(Recommended): permissive reuse with explicit patent terms; closed derivatives allowed.").
This is how that decision is now carried by the files:

| Item | Where | State |
|---|---|---|
| License text | `language/LICENSE` | Byte-exact Apache-2.0, SHA-256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`. Unchanged by this lane. |
| Copyright and scope notice | `language/NOTICE` | "Copyright 2026 Joona Tyrninoksa" (repository author from Git history) and the scope boundary below. Unchanged by this lane. |
| Python package metadata | `language/pyproject.toml` | `license = "Apache-2.0"`, `license-files = ["LICENSE", "NOTICE"]`; the wheel carries `License-Expression: Apache-2.0` and both files under `.dist-info/licenses/`. |
| Native runtime metadata | `language/primordial/native_src/Cargo.toml` | `license = "Apache-2.0"`. |
| Third-party notice tooling | `primordial notices --output DIR` | Builds the bundle a compiled binary must ship with; see §3. On the preparing host (aarch64-apple-darwin, rustc 1.99.1 Homebrew) it now reports `status: complete`, zero unresolved items, two stated caveats. |

### Covered

- The `language/` tree of the repository: the Python reference compiler, runtime, CLI,
  interop and tooling (package `primordial`), the Rust native runtime and IR checker
  (`primordial/native_src`), the Lean contract model (`primordial/proof_resources`), and
  their specifications, examples, tests and documentation, as introduced from the language
  seed commit `5e709ec` onward. `license-implementation-readiness.md` found no exact copy of
  any pre-existing repository blob in that tree and no inherited license header.

### Not covered (and not relicensed)

- The original Primordial research material outside `language/` (`GPD/`, `tools/`, `docs/`,
  `data/`, `experiments/`, essays, recorded results). The repository root has no license
  file at the reviewed base and this work adds none there.
- Third-party Rust crates resolved by Cargo. They are not redistributed in the wheel or
  sdist; a compiled Primordial application does link them. Their terms are preserved by the
  notice bundle, not altered.
- The Rust standard library and toolchain, Python, SQLite, Lean, and any provider CLI:
  installed tools with their own terms. Compiled binaries contain Rust standard-library code.
- Primordial programs (`.prm`) written by users. Compiling a program does not change its
  license; generated executables carry the runtime's obligations, not an Apache label on the
  user's source.
- Captured provider responses, third-party excerpts, screenshots and validation evidence
  under `language/reports/`, `language/validation/` and `language/live-trials/`: mixed
  provenance, excluded from the package by `MANIFEST.in`, and not asserted to be original
  work merely by location.

### Open points the owner should confirm (decision inputs, not blockers to implementation)

*Status 2026-10-27:* all three were answered in `ops/decisions/owner-decisions-2026-10-27.md`
(Licensing items 1, 3 and 4): the copyright line is confirmed unchanged; SPDX headers: "Yes,
add them"; notice bundle on `compile`: "Yes, by default". Items 2 and 3 are implemented by
other lanes, not by the licensing closeout; the text below is kept as the record of what was asked.

1. **Legal holder of the copyright line.** `NOTICE` uses the repository author's name. If a
   different legal person should hold it, `NOTICE` and `pyproject.toml` `authors` change together.
2. **Per-file headers.** Source files carry no SPDX header. Apache-2.0 does not require them;
   adding `# SPDX-License-Identifier: Apache-2.0` to the Python and Rust sources is a mechanical
   change the owner can request. It was not done here because it touches every lane's files.
   *Implemented 2026-10-27* (lane `spdx_headers_r1`): 103 files, `tools/spdx_headers.py`,
   guard test `tests/test_spdx_headers.py`; see `design/spdx-headers.md`. `CONTRIBUTING.md` §5
   states the rule.
3. **Whether `compile` should write the notice bundle beside each binary** by default. Today
   the bundle is a separate command (`primordial notices`); the README and NOTICE say to ship it.

## 2. Contribution terms — adopted by the owner

**Status: adopted, 2026-10-27.** `ops/decisions/owner-decisions-2026-10-27.md` (Licensing,
item 2) records: "Contribution terms: owner **adopts** inbound = outbound under Apache-2.0 §5
with a Developer Certificate of Origin 1.1 sign-off, no CLA, no copyright assignment
(`language/LICENSE-PROPOSAL.md` §2). To implement as `language/CONTRIBUTING.md`." The terms are
stated in force in [CONTRIBUTING.md](CONTRIBUTING.md); the text below is the proposal as it was
adopted, kept as the record. The alternatives listed at the end were not chosen.

**Adopted: inbound = outbound under Apache-2.0 §5, with a Developer Certificate of Origin
sign-off; no CLA, no copyright assignment.**

- *Mechanism.* Apache-2.0 §5 already provides that any Contribution intentionally submitted
  for inclusion is licensed to the project under Apache-2.0 "without any additional terms or
  conditions", including the §3 patent grant from the contributor. This needs no separate
  agreement; it needs a statement in `CONTRIBUTING.md` that contributions are accepted on
  those terms.
- *Attestation.* Require a `Signed-off-by:` line on each commit, meaning the Developer
  Certificate of Origin 1.1 (developercertificate.org): the contributor certifies they have
  the right to submit the work under the project license. This is lightweight, auditable from
  Git history, and does not transfer ownership.
- *Agent-authored changes.* The repository's own rule (`AGENTS.md`) forbids `Co-Authored-By`
  lines and treats attribution in implementation records as descriptive history. Under this
  proposal, a human contributor who submits agent-assisted work signs off on it as their own
  contribution and is responsible for its provenance; the agent is not a party. Records such
  as `REMEMBRANCE.md` continue to describe which agent did what, which is history, not a
  rights claim.
- *Third-party code in contributions.* Any copied file or excerpt must keep its original
  notice and be listed in `NOTICE` (for Apache-style attribution) or in the relevant resource
  directory with a `SOURCE.json`-style provenance record, as done for notices in §3.
  Contributions under licenses incompatible with Apache-2.0 redistribution (for example
  GPL-only code) are not accepted into `language/`.
- *Alternatives the owner may prefer instead.* (a) A CLA granting the owner additional
  rights (for example to relicense): more paperwork, useful only if relicensing or dual
  licensing is foreseen. (b) Plain Apache §5 with no sign-off: simplest, but leaves no
  per-commit provenance attestation. (c) Copyright assignment: strongest control, highest
  friction, rarely necessary for a permissive project.

**Decision (recorded):** the owner adopted the DCO + Apache §5 terms on 2026-10-27
(`ops/decisions/owner-decisions-2026-10-27.md`); no alternative was chosen and nothing was
deferred. `CONTRIBUTING.md` is the operative statement of the terms.

## 3. Exact list of notice sources

The bundle written by `primordial notices` for target `aarch64-apple-darwin` (Cargo.lock
SHA-256 `42f218bc56ae8365aeca97752ca19e38519d05bf911986a1f4df4a52ae558ceb`, Cargo.toml
SHA-256 `33d406a472f58e515a2139123ebec6a04facfda8ef43ada38fbbaeefd19a5ebb`, rustc 1.99.1
commit `58cf8f9c35b355199727627d07ae34a4e2846d67`) covers 116 registry crates plus the
Primordial runtime and the Rust standard library. Full per-crate table with hashes:
`reports/licensing_r1/third-party-notices-aarch64-apple-darwin.md` and `.json`.

### 3.1 Primordial's own texts

- `LICENSE` and `NOTICE` from the installed distribution's `licenses/` metadata (fallback:
  the checkout), copied into the bundle root.

### 3.2 Crate-shipped texts (114 of 116 crates)

Every license, notice, copyright, authors or patents file found in the crate's published
source in the local Cargo registry, copied verbatim with SHA-256, `notice_source: "crate
source"`. The SPDX expression is parsed; one branch of each OR is selected (Apache-2.0
preferred, then MIT) and every AND component is kept, so for example `encoding_rs 0.8.35`
keeps `COPYRIGHT`, `LICENSE-APACHE`, `LICENSE-MIT` and `LICENSE-WHATWG` with selected terms
`Apache-2.0, BSD-3-Clause`, and `unicode-ident 1.0.24` keeps `Apache-2.0, Unicode-3.0`.

### 3.3 Supplied texts (2 of 116 crates): package data under `primordial/notice_resources/`

These crates declare `MIT OR Apache-2.0` and refer to `LICENSE-APACHE`/`LICENSE-MIT` in their
source headers, but the files live at the upstream repository root, outside the published
crate directory, so `cargo publish` omitted them. The texts were fetched with `curl`, hashed,
and stored as package data with a `SOURCE.json` record. The bundle labels them
"supplied from upstream repository https://github.com/mullvad/system-configuration-rs at tag
v0.5.1 (commit 56e415eb24b0897bef96a9a38fe7883cfbe2bb94)" and never attributes them to the
crate's own source. Each copy is re-verified against the recorded hash at bundle time; a
mismatch makes the crate unresolved again.

| Resource directory | Upstream reference | File | URL fetched | SHA-256 | Bytes |
|---|---|---|---|---|---|
| `system-configuration-0.5.1` | tag `v0.5.1` = commit `56e415eb…2bb94`, equal to the crate's `.cargo_vcs_info.json` commit | `LICENSE-MIT` | `https://raw.githubusercontent.com/mullvad/system-configuration-rs/56e415eb24b0897bef96a9a38fe7883cfbe2bb94/LICENSE-MIT` | `35b228510156c3d7bf94b129c81b7e3cc72d347586e632be15686232b342562a` | 1,055 |
| | | `LICENSE-APACHE` | `https://raw.githubusercontent.com/mullvad/system-configuration-rs/56e415eb24b0897bef96a9a38fe7883cfbe2bb94/LICENSE-APACHE` | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` | 10,847 |
| `system-configuration-sys-0.5.0` | tag `v0.5.1` (same commit); see caveat | `LICENSE-MIT` | same URL as above | `35b2285…562a` | 1,055 |
| | | `LICENSE-APACHE` | same URL as above | `a60eea8…59f2` | 10,847 |

`LICENSE-MIT` reads "Copyright (c) 2017 Amagicom AB" followed by the MIT permission notice,
matching the copyright holder named in the crates' source headers. `LICENSE-APACHE` is the
Apache-2.0 text (differs from `language/LICENSE` only by a leading blank line).

**Caveat recorded in `SOURCE.json` and in the bundle:** `system-configuration-sys 0.5.0`'s
`.cargo_vcs_info.json` names commit `592a485494be9d63a60e54944dd2fcc4f077ec58`, which GitHub
does not have (API 422 "No commit found"; raw fetches 404, retained in
`reports/licensing_r1/fetch-log.md`). Repository tags are versions of the high-level crate;
`v0.5.1` is the earliest tag whose `system-configuration-sys/Cargo.toml` declares `0.5.0`
(`v0.5.0` declares `0.4.1`). The license files at `v0.5.0` and `v0.5.1` are byte-identical.

### 3.4 Rust standard library: `primordial/notice_resources/rust-std-1.99.1/`

The preparing host's Homebrew rustc has no `share/doc/rust/` directory, so the
`COPYRIGHT-library.html` inventory the first machine's rustup toolchain shipped is absent
here. `primordial notices` prefers a sysroot inventory when one exists; otherwise it supplies
the following, labelled **toolchain-version matched** ("supplied from upstream repository
https://github.com/rust-lang/rust at tag 1.99.1 (commit 58cf8f9c35b355199727627d07ae34a4e2846d67)")
and reports whether `rustc -vV`'s `commit-hash` equals the tag commit (it does on this host).

| File | URL fetched | SHA-256 | Bytes |
|---|---|---|---|
| `COPYRIGHT` | `https://raw.githubusercontent.com/rust-lang/rust/1.99.1/COPYRIGHT` | `172020dbfd5b53a226dfde77616190a48dcff519b0bc0e6deb91a8450782c4af` | 1,571 |
| `LICENSE-APACHE` | `https://raw.githubusercontent.com/rust-lang/rust/1.99.1/LICENSE-APACHE` | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` | 9,723 |
| `LICENSE-MIT` | `https://raw.githubusercontent.com/rust-lang/rust/1.99.1/LICENSE-MIT` | `b71bd43a069ca0641a9ecfe585ca7b3c53b5cc1608f8b68321168698e28b5ea1` | 1,068 |

**Limit, stated in the bundle as a caveat:** the fetched `COPYRIGHT` itself explains that the
per-component inventories `COPYRIGHT.html` and `COPYRIGHT-library.html` are generated at
release time by `generate-copyright` and shipped only with official binary releases. They are
not in the repository at any tag and the Homebrew installation does not ship them. What is
supplied here is the project-level license statement ("dual-licensed under Apache 2.0 and
MIT", copyright retained by contributors) and both license texts for the exact release. A
binary distribution that wants the per-component inventory must take it from the official
`rust-std` release archive for 1.99.1 or from a rustup-installed toolchain; that was not done
in this lane.

### 3.5 What "status: complete" means and does not mean

`complete` means every resolved crate for the target has license text with a recorded
provenance (crate source or hash-verified upstream fetch) and the standard-library entry is
found or supplied. It does not mean other targets are covered (18 crates in the lockfile are
not in the macOS graph and were never inspected locally), it does not include the generated
standard-library component inventory, and it is not a validator's verdict. The negative path
is kept: a crate with no text anywhere makes the bundle `incomplete`, as the test
`test_supplied_texts_are_verified_and_absence_stays_unresolved` exercises.
