# License implementation readiness — bounded inventory

Date: 2026-10-26. Status: planning evidence, not a license application or a release gate verdict.
Prepared by the live/native helper for the distribution owner. Only this note was written by this audit.

## Decision and boundaries

The owner selected Apache-2.0 for the **new language implementation and packaging**, recorded in [license-choice.md](license-choice.md). The parent reports that repository visibility was changed and verified private. This note neither republishes the repository nor extends that choice to original research, upstream material, dependencies, external tools, or model output. No additional license-choice approval is needed for implementing the recorded scope.

## Source inventory and provenance

| Area | Observed origin / package relationship | Implementation treatment |
|---|---|---|
| `language/primordial/*.py` | New language compiler, reference runtime, CLI, interop and tooling; 28 current Python files | Apply owner-selected Apache-2.0 to original implementation; retain any later identified third-party notices. |
| `language/primordial/native_src/` | New native runtime; 20 current Rust source files, manifest and lockfile | Apply Apache-2.0 to original Rust implementation and package metadata. Dependencies retain their own terms. Ship native sources and license resources needed by installed compilation. |
| `language/native/`, `language/tests/`, examples, language docs and benchmarks | Language seed and later implementation/validation work | Original implementation/tests/docs are within the selected scope; inspect any copied excerpts/assets individually. Validation evidence is not automatically a runtime package resource. |
| `language/primordial/proof_resources/ContractModel.lean` and original proof tooling | New project model; `contracts.py` reads this resource into generated Lean source | Include resource and own license/attribution when distributing generated proof sources containing it. The external Lean toolchain is distinct. |
| Original repository research, `GPD/`, root tools, original essays/assets and upstream fork content | Predates language implementation; no license-named file found in baseline tree | Do not apply a root blanket Apache license or bundle these into a language package by default. Their rights are outside the owner's recorded language-only choice. |
| Captured provider responses, third-party excerpts, screenshots and test evidence | Mixed provenance; generated evidence is not proof of exclusive ownership | Keep outside installed package unless specifically needed and individually reviewed. Do not describe all evidence as original source merely because it appears under `language/`. |
| Cargo crates, Rust standard library, platform libraries | Third-party runtime/build components | Preserve applicable terms/notices separately; see dependency inventory. |

Git boundaries inspected:

- Original baseline `99c5e4b2301a22c3f2aa03068366a172621bdb38`: **zero `language/` files**; no filename matching license/licence/notice/copying/copyright in its tree.
- Language seed `5e709ecbabd040387cf1a8b3e9564291ec137562`: **23 language files** (8 Markdown, 8 Python, 2 JSON, 4 Primordial, 1 Rust). Exact Git blob comparison against all baseline blobs found no exact copies.
- Reference checkpoint `669bb8a`: **1,060 language files**, including validation fixtures and evidence, not 1,060 product modules. The 290 `.bin` entries are not automatically executable binaries; raw wire fixtures use that extension.
- Seed and reference commits identify the same repository author, Joona Tyrninoksa. Git author fields and absence of exact duplicates establish introduction history, not a complete copyright certification or a semantic-copy detector.
- A product scan found no existing copyright/license/adapted-from/copied-from headers. Production modules do not import the original research tools. No specific conflicting inherited source notice was discovered in this bounded inspection.

## Dependency snapshot

Cargo files were read without modification, after the native owner added direct `ryu` and serde JSON `float_roundtrip` support:

- `Cargo.toml` SHA-256: `a114ee62cbb2072217d5bfd0f451ca12c724c04a89fe39738b5299bb0df2fa4e`
- `Cargo.lock` SHA-256: `42f218bc56ae8365aeca97752ca19e38519d05bf911986a1f4df4a52ae558ceb`
- Lockfile union: **183 packages**, comprising the local package plus **182 registry packages** across targets/build roles.
- Cached registry manifests inspected: **164**. Missing local manifests: **18**, listed below; none belong to the resolved macOS graph.
- `cargo metadata --offline --locked --filter-platform aarch64-apple-darwin` resolved **117 packages**, including local `primordial-native`; **116 registry packages**. This includes build/procedural-macro dependencies and is not a claim that every package contributes machine code to every application.
- Aggregate SHA-256 of sorted `name@version manifest-sha256` lines for the 164 cached manifests: `71146a5d747c827d1b76e6535424572adad56419e5f6471660b910e3f3f32d11`.

Direct dependencies: serde 1.0.228, serde_json 1.0.150, rusqlite 0.32.1, sha2 0.10.9, ryu 1.0.23, libc 0.2.186, reqwest 0.11.27, hyper 0.14.32, hyper-tls 0.5.0, tokio 1.52.2. The local Cargo package currently has no license field. Metadata declarations below are evidence for notice preparation, not a substitute for reading relevant packaged notices.

The 18 uncached manifests are: `foreign-types@0.3.2`, `foreign-types-shared@0.1.1`, `linux-raw-sys@0.12.1`, `openssl@0.10.76`, `openssl-macros@0.1.1`, `openssl-probe@0.2.1`, `schannel@0.1.29`, `windows-sys@0.48.0`, `windows-sys@0.52.0`, `windows-targets@0.48.5`, `windows_aarch64_gnullvm@0.48.5`, `windows_aarch64_msvc@0.48.5`, `windows_i686_gnu@0.48.5`, `windows_i686_msvc@0.48.5`, `windows_x86_64_gnu@0.48.5`, `windows_x86_64_gnullvm@0.48.5`, `windows_x86_64_msvc@0.48.5`, `winreg@0.50.0`.
These are a **target-coverage gap**, not an identified licensing conflict. Before distributing an additional target, inspect its exact downloaded crates and native dependencies. No dependency download was made for this audit.

## Notice obligations that affect implementation

Apache distribution requires a license copy, relevant source notices, modification notices on changed covered files, and preservation of applicable upstream NOTICE attributions. Own license metadata must describe only the covered work; a contributor patent grant is limited by the license's terms. [Apache-2.0 §§3–4](https://www.apache.org/licenses/LICENSE-2.0). A scoped LICENSE and file tags are suitable implementation choices; a NOTICE file is useful where attributions need preservation, not an invented additional licensing condition. [ASF application guidance](https://www.apache.org/foundation/license-faq.html).

- **`encoding_rs 0.8.35`** declares `(Apache-2.0 OR MIT) AND BSD-3-Clause`. Its `COPYRIGHT` identifies Mozilla Foundation and WHATWG-derived data. Preserve `COPYRIGHT`, the selected Apache/MIT text and **`LICENSE-WHATWG`**, whose binary condition requires its copyright, conditions and disclaimer in accompanying materials. Choosing Apache does not remove the BSD component.
- **`unicode-ident 1.0.24`** declares `(MIT OR Apache-2.0) AND Unicode-3.0`; retain its Unicode notice as well as the chosen base license.
- **18 ICU/Unicode crates** declare Unicode-3.0. Preserve exact package notices, including the ICU4X notice's IBM/ICU attribution where present. Unicode V3 allows the copyright and permission notice in copies or associated documentation; do not replace historical package copyright years with the current website's years. [Unicode V3](https://www.unicode.org/license.txt).
- **MIT-only dependencies**, including rusqlite/libsqlite3-sys, Tokio and Hyper components, need their original copyright and permission text. A generic Apache license file is insufficient.
- **OR alternatives** permit a documented choice; **AND** clauses require all components. Examples: ryu permits Apache-2.0 OR BSL-1.0; r-efi's union-target MIT OR Apache OR LGPL expression does not impose LGPL when another offered branch is used. Legacy slash spellings should be confirmed against packaged texts, not blindly rewritten.
- **SQLite**: libsqlite3-sys's Rust wrapper is MIT. SQLite's deliverable engine is separately public-domain according to its publisher. Current macOS binary dynamically links system SQLite; no bundled SQLite feature is enabled. Recheck if feature/target changes bundle it. [SQLite copyright](https://www.sqlite.org/copyright.html).
- **Rust standard library**: the compiler toolchain is external, but standard-library runtime code contributes to generated native executables. Installed rustc is `1.93.1 (01f6ddf75 2026-02-11)`. Its `share/doc/rust/COPYRIGHT-library.html` (425,661 bytes in this installation) inventories standard-library notices separately from the full toolchain. Carry appropriate runtime notices into binary distribution; do not inventory only Cargo.lock. [Rust 1.93.1 copyright inventory guidance](https://raw.githubusercontent.com/rust-lang/rust/1.93.1/COPYRIGHT).

## What generated artifacts contain

`native_backend.py` emits a Rust executable crate with a path dependency on `primordial-native`, copies the runtime lockfile, and builds it. Consequently, distributed compiled applications contain Primordial runtime and selected Rust dependencies. Provide a license/notices bundle alongside the executable and bind it to build receipts or a manifest. Do not promise that compiler output is free of runtime license obligations. Conversely, do not label the user's independently authored Primordial source as Apache merely because the compiler/runtime is Apache; keep the user's source license distinct.

Read-only `otool -L` of the current cached generated executable showed system SystemConfiguration, Security, CoreFoundation, libsqlite3, libiconv and libSystem. These are dynamic system dependencies, not bundled copies in this observed build. This observation is target/build-specific; Linux OpenSSL or Windows Schannel outcomes cannot be inferred from it. Current runtime Cargo features do not enable vendored OpenSSL or bundled SQLite.

Python, Rust compiler/Cargo, Lean and Claude CLI are installed external tools, not presently redistributed package payloads. Their redistribution terms become relevant if a later installer vendors them. Rust standard-library runtime inclusion remains relevant even without shipping rustc. Generated Lean source includes the project's ContractModel text; separately link/document the external Lean requirement.

## Concrete implementation checklist for distribution owner

1. Add the unmodified Apache-2.0 text at the language package's scoped license location, plus explicit scope documentation. Set Python package metadata and native Cargo metadata consistently. Use owner identity from the repository/owner decision, never substitute an agent as copyright owner. Retain meaningful attribution without claiming ownership of third-party work.
2. Add applicable source identifiers/notices and document future contribution terms. Treat copied snippets/assets individually. Do not put Apache headers on fixture data in formats where doing so changes bytes or semantics.
3. Prepare a deterministic dependency notice bundle using the final locked versions, selected license alternatives, mandatory AND components and original attribution text. Include relevant nested licenses even when a root-file scan is empty. Record version, source checksum, selected terms, notice paths and target coverage.
4. Include Rust standard-library notices appropriate to the build toolchain. Keep build-only dependencies distinguishable from linked runtime code, while preserving notices for any vendored sources. Re-inventory platform libraries for each supported release target.
5. Package `primordial/native_src/{Cargo.toml,Cargo.lock,src/**}`, proof resources, own LICENSE, applicable NOTICE and third-party notice resources explicitly. Include relevant source license files in both sdist and wheel. Avoid importing the entire research checkout, journals, live receipts, raw logs or generated test executables through a broad glob.
6. Ensure compiled-binary delivery has a stable way to include runtime/dependency notices; generated proof delivery should retain the model's attribution. Test the installed package and inspect real archive contents rather than relying on checkout-relative paths.
7. Bind the packaged inventory to final Cargo/resource hashes and target/toolchain versions. Refresh this note's counts if the manifest or lockfile changes. A successful local package/license check does not authorize publication or a visibility change.

## Actual remaining questions

No specific incompatible license or copied baseline source was found in the inspected new implementation or cached macOS dependency metadata. This is bounded evidence, not a complete rights warranty. The concrete pending work is license text/metadata application, exact package inclusion, preservation of full dependency/stdlib notices, and validation of generated artifact delivery. Other-target crates listed as uncached still need inspection before claiming those target distributions are covered. The new-source history supports the recorded Apache scope; original research/upstream rights remain outside it, without implying that the absence of a license file grants redistribution permission.

## Reproduction and full lockfile metadata inventory

Read-only commands used: `git ls-tree -r` for the two historical trees, Git blob comparison, product notice/import scans, `cargo metadata --offline --locked --format-version 1 --filter-platform aarch64-apple-darwin --manifest-path language/primordial/native_src/Cargo.toml`, local cached manifest/notice reads, `rustc --version`, `rustc --print sysroot`, and `otool -L` on the cached generated program. Cargo target directory was explicitly `/private/tmp/primordial-native-readiness/target`; no duplicate build or cache was created.

The following is a manifest inventory, **not a ready-to-ship notice bundle**. “macOS graph” includes build dependencies. Root notice filenames are a locator aid; empty root scans require nested-file review. Registry source/checksums remain recorded by the exact hashed Cargo.lock above.

| Registry package | macOS graph | Cached declared license | Root notice files |
|---|---|---|---|
| ahash@0.8.12 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| anyhow@1.0.102 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| base64@0.21.7 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| bitflags@1.3.2 | yes | MIT/Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| bitflags@2.13.0 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| block-buffer@0.10.4 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| bumpalo@3.20.2 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| bytes@1.11.1 | yes | MIT | LICENSE |
| cc@1.2.61 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| cfg-if@1.0.4 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| core-foundation@0.9.4 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| core-foundation@0.10.1 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| core-foundation-sys@0.8.7 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| cpufeatures@0.2.17 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| crypto-common@0.1.7 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| digest@0.10.7 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| displaydoc@0.2.5 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| encoding_rs@0.8.35 | yes | (Apache-2.0 OR MIT) AND BSD-3-Clause | COPYRIGHT, LICENSE-APACHE, LICENSE-MIT, LICENSE-WHATWG |
| equivalent@1.0.2 | yes | Apache-2.0 OR MIT | LICENSE-APACHE, LICENSE-MIT |
| errno@0.3.14 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| fallible-iterator@0.3.0 | yes | MIT/Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| fallible-streaming-iterator@0.1.9 | yes | MIT/Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| fastrand@2.4.1 | yes | Apache-2.0 OR MIT | LICENSE-APACHE, LICENSE-MIT |
| find-msvc-tools@0.1.9 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| fnv@1.0.7 | yes | Apache-2.0 / MIT | LICENSE-APACHE, LICENSE-MIT |
| foldhash@0.1.5 | no | Zlib | LICENSE |
| foreign-types@0.3.2 | no | not locally inspected | uncached |
| foreign-types-shared@0.1.1 | no | not locally inspected | uncached |
| form_urlencoded@1.2.2 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| futures-channel@0.3.32 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| futures-core@0.3.32 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| futures-io@0.3.32 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| futures-sink@0.3.32 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| futures-task@0.3.32 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| futures-util@0.3.32 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| generic-array@0.14.7 | yes | MIT | LICENSE |
| getrandom@0.4.2 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| h2@0.3.27 | yes | MIT | LICENSE |
| hashbrown@0.14.5 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| hashbrown@0.15.5 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| hashbrown@0.17.0 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| hashlink@0.9.1 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| heck@0.5.0 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| http@0.2.12 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| http-body@0.4.6 | yes | MIT | LICENSE |
| httparse@1.10.1 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| httpdate@1.0.3 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| hyper@0.14.32 | yes | MIT | LICENSE |
| hyper-tls@0.5.0 | yes | MIT/Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| icu_collections@2.2.0 | yes | Unicode-3.0 | LICENSE |
| icu_locale_core@2.2.0 | yes | Unicode-3.0 | LICENSE |
| icu_normalizer@2.2.0 | yes | Unicode-3.0 | LICENSE |
| icu_normalizer_data@2.2.0 | yes | Unicode-3.0 | LICENSE |
| icu_properties@2.2.0 | yes | Unicode-3.0 | LICENSE |
| icu_properties_data@2.2.0 | yes | Unicode-3.0 | LICENSE |
| icu_provider@2.2.0 | yes | Unicode-3.0 | LICENSE |
| id-arena@2.3.0 | no | MIT/Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| idna@1.1.0 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| idna_adapter@1.2.2 | yes | Apache-2.0 OR MIT | LICENSE-APACHE, LICENSE-MIT |
| indexmap@2.14.0 | yes | Apache-2.0 OR MIT | LICENSE-APACHE, LICENSE-MIT |
| ipnet@2.12.0 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| itoa@1.0.18 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| js-sys@0.3.97 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| leb128fmt@0.1.0 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| libc@0.2.186 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| libsqlite3-sys@0.30.1 | yes | MIT | LICENSE |
| linux-raw-sys@0.12.1 | no | not locally inspected | uncached |
| litemap@0.8.2 | yes | Unicode-3.0 | LICENSE |
| log@0.4.29 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| memchr@2.8.2 | yes | Unlicense OR MIT | COPYING, LICENSE-MIT, UNLICENSE |
| mime@0.3.17 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| mio@1.2.0 | yes | MIT | LICENSE |
| native-tls@0.2.18 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| once_cell@1.21.4 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| openssl@0.10.76 | no | not locally inspected | uncached |
| openssl-macros@0.1.1 | no | not locally inspected | uncached |
| openssl-probe@0.2.1 | no | not locally inspected | uncached |
| openssl-sys@0.9.112 | no | MIT | LICENSE-MIT |
| percent-encoding@2.3.2 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| pin-project-lite@0.2.17 | yes | Apache-2.0 OR MIT | LICENSE-APACHE, LICENSE-MIT |
| pkg-config@0.3.33 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| potential_utf@0.1.5 | yes | Unicode-3.0 | LICENSE |
| prettyplease@0.2.37 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| proc-macro2@1.0.106 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| quote@1.0.45 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| r-efi@6.0.0 | no | MIT OR Apache-2.0 OR LGPL-2.1-or-later | root notice scan empty; inspect nested files |
| reqwest@0.11.27 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| rusqlite@0.32.1 | yes | MIT | LICENSE |
| rustix@1.1.4 | yes | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | COPYRIGHT, LICENSE-APACHE, LICENSE-Apache-2.0_WITH_LLVM-exception, LICENSE-MIT |
| rustls-pemfile@1.0.4 | yes | Apache-2.0 OR ISC OR MIT | LICENSE, LICENSE-APACHE, LICENSE-ISC, LICENSE-MIT |
| rustversion@1.0.22 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| ryu@1.0.23 | yes | Apache-2.0 OR BSL-1.0 | LICENSE-APACHE, LICENSE-BOOST |
| schannel@0.1.29 | no | not locally inspected | uncached |
| security-framework@3.7.0 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| security-framework-sys@2.17.0 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| semver@1.0.28 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| serde@1.0.228 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| serde_core@1.0.228 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| serde_derive@1.0.228 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| serde_json@1.0.150 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| serde_urlencoded@0.7.1 | yes | MIT/Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| sha2@0.10.9 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| shlex@1.3.0 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| slab@0.4.12 | yes | MIT | LICENSE |
| smallvec@1.15.1 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| socket2@0.5.10 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| socket2@0.6.3 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| stable_deref_trait@1.2.1 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| syn@2.0.118 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| sync_wrapper@0.1.2 | yes | Apache-2.0 | LICENSE |
| synstructure@0.13.2 | yes | MIT | LICENSE |
| system-configuration@0.5.1 | yes | MIT OR Apache-2.0 | root notice scan empty; inspect nested files |
| system-configuration-sys@0.5.0 | yes | MIT OR Apache-2.0 | root notice scan empty; inspect nested files |
| tempfile@3.27.0 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| tinystr@0.8.3 | yes | Unicode-3.0 | LICENSE |
| tokio@1.52.2 | yes | MIT | LICENSE |
| tokio-native-tls@0.3.1 | yes | MIT | LICENSE |
| tokio-util@0.7.18 | yes | MIT | LICENSE |
| tower-service@0.3.3 | yes | MIT | LICENSE |
| tracing@0.1.44 | yes | MIT | LICENSE |
| tracing-core@0.1.36 | yes | MIT | LICENSE |
| try-lock@0.2.5 | yes | MIT | LICENSE |
| typenum@1.20.0 | yes | MIT OR Apache-2.0 | LICENSE, LICENSE-APACHE, LICENSE-MIT |
| unicode-ident@1.0.24 | yes | (MIT OR Apache-2.0) AND Unicode-3.0 | LICENSE-APACHE, LICENSE-MIT, LICENSE-UNICODE |
| unicode-xid@0.2.6 | no | MIT OR Apache-2.0 | COPYRIGHT, LICENSE-APACHE, LICENSE-MIT |
| url@2.5.8 | yes | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| utf8_iter@1.0.4 | yes | Apache-2.0 OR MIT | COPYRIGHT, LICENSE-APACHE, LICENSE-MIT |
| vcpkg@0.2.15 | yes | MIT/Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| version_check@0.9.5 | yes | MIT/Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| want@0.3.1 | yes | MIT | LICENSE |
| wasi@0.11.1+wasi-snapshot-preview1 | no | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | LICENSE-APACHE, LICENSE-Apache-2.0_WITH_LLVM-exception, LICENSE-MIT |
| wasip2@1.0.3+wasi-0.2.9 | no | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | LICENSE-APACHE, LICENSE-Apache-2.0_WITH_LLVM-exception, LICENSE-MIT |
| wasip3@0.4.0+wasi-0.3.0-rc-2026-01-06 | no | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | root notice scan empty; inspect nested files |
| wasm-bindgen@0.2.120 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| wasm-bindgen-futures@0.4.70 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| wasm-bindgen-macro@0.2.120 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| wasm-bindgen-macro-support@0.2.120 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| wasm-bindgen-shared@0.2.120 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| wasm-encoder@0.244.0 | no | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | root notice scan empty; inspect nested files |
| wasm-metadata@0.244.0 | no | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | root notice scan empty; inspect nested files |
| wasmparser@0.244.0 | no | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | root notice scan empty; inspect nested files |
| web-sys@0.3.97 | no | MIT OR Apache-2.0 | LICENSE-APACHE, LICENSE-MIT |
| windows-link@0.2.1 | no | MIT OR Apache-2.0 | license-apache-2.0, license-mit |
| windows-sys@0.48.0 | no | not locally inspected | uncached |
| windows-sys@0.52.0 | no | not locally inspected | uncached |
| windows-sys@0.61.2 | no | MIT OR Apache-2.0 | license-apache-2.0, license-mit |
| windows-targets@0.48.5 | no | not locally inspected | uncached |
| windows-targets@0.52.6 | no | MIT OR Apache-2.0 | license-apache-2.0, license-mit |
| windows_aarch64_gnullvm@0.48.5 | no | not locally inspected | uncached |
| windows_aarch64_gnullvm@0.52.6 | no | MIT OR Apache-2.0 | license-apache-2.0, license-mit |
| windows_aarch64_msvc@0.48.5 | no | not locally inspected | uncached |
| windows_aarch64_msvc@0.52.6 | no | MIT OR Apache-2.0 | license-apache-2.0, license-mit |
| windows_i686_gnu@0.48.5 | no | not locally inspected | uncached |
| windows_i686_gnu@0.52.6 | no | MIT OR Apache-2.0 | license-apache-2.0, license-mit |
| windows_i686_gnullvm@0.52.6 | no | MIT OR Apache-2.0 | license-apache-2.0, license-mit |
| windows_i686_msvc@0.48.5 | no | not locally inspected | uncached |
| windows_i686_msvc@0.52.6 | no | MIT OR Apache-2.0 | license-apache-2.0, license-mit |
| windows_x86_64_gnu@0.48.5 | no | not locally inspected | uncached |
| windows_x86_64_gnu@0.52.6 | no | MIT OR Apache-2.0 | license-apache-2.0, license-mit |
| windows_x86_64_gnullvm@0.48.5 | no | not locally inspected | uncached |
| windows_x86_64_gnullvm@0.52.6 | no | MIT OR Apache-2.0 | license-apache-2.0, license-mit |
| windows_x86_64_msvc@0.48.5 | no | not locally inspected | uncached |
| windows_x86_64_msvc@0.52.6 | no | MIT OR Apache-2.0 | license-apache-2.0, license-mit |
| winreg@0.50.0 | no | not locally inspected | uncached |
| wit-bindgen@0.51.0 | no | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | LICENSE-APACHE, LICENSE-Apache-2.0_WITH_LLVM-exception, LICENSE-MIT |
| wit-bindgen@0.57.1 | no | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | LICENSE-APACHE, LICENSE-Apache-2.0_WITH_LLVM-exception, LICENSE-MIT |
| wit-bindgen-core@0.51.0 | no | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | LICENSE-APACHE, LICENSE-Apache-2.0_WITH_LLVM-exception, LICENSE-MIT |
| wit-bindgen-rust@0.51.0 | no | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | LICENSE-APACHE, LICENSE-Apache-2.0_WITH_LLVM-exception, LICENSE-MIT |
| wit-bindgen-rust-macro@0.51.0 | no | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | LICENSE-APACHE, LICENSE-Apache-2.0_WITH_LLVM-exception, LICENSE-MIT |
| wit-component@0.244.0 | no | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | root notice scan empty; inspect nested files |
| wit-parser@0.244.0 | no | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT | root notice scan empty; inspect nested files |
| writeable@0.6.3 | yes | Unicode-3.0 | LICENSE |
| yoke@0.8.2 | yes | Unicode-3.0 | LICENSE |
| yoke-derive@0.8.2 | yes | Unicode-3.0 | LICENSE |
| zerocopy@0.8.48 | yes | BSD-2-Clause OR Apache-2.0 OR MIT | LICENSE-APACHE, LICENSE-BSD, LICENSE-MIT |
| zerocopy-derive@0.8.48 | no | BSD-2-Clause OR Apache-2.0 OR MIT | LICENSE-APACHE, LICENSE-BSD, LICENSE-MIT |
| zerofrom@0.1.7 | yes | Unicode-3.0 | LICENSE |
| zerofrom-derive@0.1.7 | yes | Unicode-3.0 | LICENSE |
| zerotrie@0.2.4 | yes | Unicode-3.0 | LICENSE |
| zerovec@0.11.6 | yes | Unicode-3.0 | LICENSE |
| zerovec-derive@0.11.3 | yes | Unicode-3.0 | LICENSE |
| zmij@1.0.21 | yes | MIT | LICENSE-MIT |

## Exact notice locators and content fingerprints

These files are a conservative collection set for preparing full notices, including alternative license texts and some test/source notices. Collection does not mean every alternative must be selected or every build-only component ships in a binary. The inventory preserves full original texts instead of substituting generic license names. The distribution owner must retain applicable attribution and chosen terms; the mandatory WHATWG/Unicode components above cannot be discarded as alternatives. No files were copied out of the cache.

All crate paths below are relative to the exact cache root:
`/Users/darkfire/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/`.
Join that root and the table path for the full source path. Hashes are SHA-256 of the actual file bytes. Both root and nested notice filenames were scanned. Crates without a matching cached notice file require source/header inspection rather than a claim that their notice obligations are absent: `r-efi-6.0.0`, `system-configuration-0.5.1`, `system-configuration-sys-0.5.0`, `wasip3-0.4.0+wasi-0.3.0-rc-2026-01-06`, `wasm-encoder-0.244.0`, `wasmparser-0.244.0`, `wit-component-0.244.0`, `wit-parser-0.244.0`.

The current standard-library notice source is `/Users/darkfire/.rustup/toolchains/stable-aarch64-apple-darwin/share/doc/rust/COPYRIGHT-library.html`, SHA-256 `d93d65853736bde4e8649691233a98848ba709673873aeb39487bc1ca6ee292a`. This exact toolchain-specific file is suitable evidence for preparing the runtime notice bundle; it is not the 13 MB full-toolchain inventory. Companion license files under the same installed toolchain are listed next. Their applicability must follow the standard-library inventory, not an assumption that the whole compiler was bundled.

- `/Users/darkfire/.rustup/toolchains/stable-aarch64-apple-darwin/share/doc/rust/licenses/Apache-2.0.txt`: `074e6e32c86a4c0ef8b3ed25b721ca23aca83df277cd88106ef7177c354615ff`.
- `/Users/darkfire/.rustup/toolchains/stable-aarch64-apple-darwin/share/doc/rust/licenses/BSD-2-Clause.txt`: `f32fb3b417a194167cfad068223fc975ba96c5960513a10f66a3c28720aec1df`.
- `/Users/darkfire/.rustup/toolchains/stable-aarch64-apple-darwin/share/doc/rust/licenses/CC-BY-SA-4.0.txt`: `23ee78c8bae49cf08ea2f0c84945c66b987ebe4520881fb51b3dad4fb43d07c2`.
- `/Users/darkfire/.rustup/toolchains/stable-aarch64-apple-darwin/share/doc/rust/licenses/GCC-exception-3.1.txt`: `a3966c9410ef94a1efbfa9ec04e9c1994026a70623fbf0885ce36737bfba3b54`.
- `/Users/darkfire/.rustup/toolchains/stable-aarch64-apple-darwin/share/doc/rust/licenses/GPL-2.0-only.txt`: `54b212ba1f97f6948fa5486239ab505dd820b02e50cbfd296b4062c8609a70af`.
- `/Users/darkfire/.rustup/toolchains/stable-aarch64-apple-darwin/share/doc/rust/licenses/GPL-3.0-or-later.txt`: `05315fce6c35f79b8a35454828995fa26336f235895ac64557abc028f4ffcea2`.
- `/Users/darkfire/.rustup/toolchains/stable-aarch64-apple-darwin/share/doc/rust/licenses/ISC.txt`: `0ff61769b238634e042ab759dddfd104a8e69d091e3600ae3410e401a6164381`.
- `/Users/darkfire/.rustup/toolchains/stable-aarch64-apple-darwin/share/doc/rust/licenses/LLVM-exception.txt`: `e34c58338bd89d43e709e226610d8f32b3e3c47f4ad9a99a8dc1d4ac7842488e`.
- `/Users/darkfire/.rustup/toolchains/stable-aarch64-apple-darwin/share/doc/rust/licenses/MIT.txt`: `b85dcd3e453d05982552c52b5fc9e0bdd6d23c6f8e844b984a88af32570b0cc0`.
- `/Users/darkfire/.rustup/toolchains/stable-aarch64-apple-darwin/share/doc/rust/licenses/NCSA.txt`: `39cb0234065c92b9e6cee3830cbb52b1aa289aa8fe9ba2e66730fec5cf05c630`.
- `/Users/darkfire/.rustup/toolchains/stable-aarch64-apple-darwin/share/doc/rust/licenses/OFL-1.1.txt`: `8eea8287e5876b539670cadb82e99f9a7afddec6f6730811be1daf25d2e9bcfd`.
- `/Users/darkfire/.rustup/toolchains/stable-aarch64-apple-darwin/share/doc/rust/licenses/Unicode-3.0.txt`: `f5062c9a188d81dfe66b56db4182dcf9e4b17c0d9b0d311a8e20b3a1b075c443`.

| Cached notice path | macOS resolution graph | SHA-256 |
|---|---|---|
| `ahash-0.8.12/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `ahash-0.8.12/LICENSE-MIT` | yes | `0444c6991eead6822f7b9102e654448d51624431119546492e8b231db42c48bb` |
| `anyhow-1.0.102/LICENSE-APACHE` | no | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` |
| `anyhow-1.0.102/LICENSE-MIT` | no | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `base64-0.21.7/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `base64-0.21.7/LICENSE-MIT` | yes | `0dd882e53de11566d50f8e8e2d5a651bcf3fabee4987d70f306233cf39094ba7` |
| `bitflags-1.3.2/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `bitflags-1.3.2/LICENSE-MIT` | yes | `6485b8ed310d3f0340bf1ad1f47645069ce4069dcc6bb46c7d5c6faf41de1fdb` |
| `bitflags-2.13.0/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `bitflags-2.13.0/LICENSE-MIT` | yes | `6485b8ed310d3f0340bf1ad1f47645069ce4069dcc6bb46c7d5c6faf41de1fdb` |
| `block-buffer-0.10.4/LICENSE-APACHE` | yes | `a9040321c3712d8fd0b09cf52b17445de04a23a10165049ae187cd39e5c86be5` |
| `block-buffer-0.10.4/LICENSE-MIT` | yes | `d5c22aa3118d240e877ad41c5d9fa232f9c77d757d4aac0c2f943afc0a95e0ef` |
| `bumpalo-3.20.2/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `bumpalo-3.20.2/LICENSE-MIT` | no | `65f94e99ddaf4f5d1782a6dae23f35d4293a9a01444a13135a6887017d353cee` |
| `bytes-1.11.1/LICENSE` | yes | `45f522cacecb1023856e46df79ca625dfc550c94910078bd8aec6e02880b3d42` |
| `cc-1.2.61/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `cc-1.2.61/LICENSE-MIT` | no | `378f5840b258e2779c39418f3f2d7b2ba96f1c7917dd6be0713f88305dbda397` |
| `cfg-if-1.0.4/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `cfg-if-1.0.4/LICENSE-MIT` | yes | `378f5840b258e2779c39418f3f2d7b2ba96f1c7917dd6be0713f88305dbda397` |
| `core-foundation-0.9.4/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `core-foundation-0.9.4/LICENSE-MIT` | yes | `62065228e42caebca7e7d7db1204cbb867033de5982ca4009928915e4095f3a3` |
| `core-foundation-0.10.1/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `core-foundation-0.10.1/LICENSE-MIT` | yes | `62065228e42caebca7e7d7db1204cbb867033de5982ca4009928915e4095f3a3` |
| `core-foundation-sys-0.8.7/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `core-foundation-sys-0.8.7/LICENSE-MIT` | yes | `62065228e42caebca7e7d7db1204cbb867033de5982ca4009928915e4095f3a3` |
| `cpufeatures-0.2.17/LICENSE-APACHE` | yes | `a9040321c3712d8fd0b09cf52b17445de04a23a10165049ae187cd39e5c86be5` |
| `cpufeatures-0.2.17/LICENSE-MIT` | yes | `ae9baa7beea910273c2f384c2a6b721fb7bd02bda3436074a1072e4ee689f985` |
| `crypto-common-0.1.7/LICENSE-APACHE` | yes | `a9040321c3712d8fd0b09cf52b17445de04a23a10165049ae187cd39e5c86be5` |
| `crypto-common-0.1.7/LICENSE-MIT` | yes | `3521672491a3479422d5fe1aca6645dd2984090f85da6e5205abfb18fb7a6897` |
| `digest-0.10.7/LICENSE-APACHE` | yes | `a9040321c3712d8fd0b09cf52b17445de04a23a10165049ae187cd39e5c86be5` |
| `digest-0.10.7/LICENSE-MIT` | yes | `9e0dfd2dd4173a530e238cb6adb37aa78c34c6bc7444e0e10c1ab5d8881f63ba` |
| `displaydoc-0.2.5/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `displaydoc-0.2.5/LICENSE-MIT` | yes | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `encoding_rs-0.8.35/COPYRIGHT` | yes | `11789f45bb180841cd362a5eee6789c68ddb573a11105e30768c308a6add0190` |
| `encoding_rs-0.8.35/LICENSE-APACHE` | yes | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |
| `encoding_rs-0.8.35/LICENSE-MIT` | yes | `3fa4ca83dcc9237839b1bdeb2e6d16bdfb5ec0c5ce42b24694d8bbf0dcbef72c` |
| `encoding_rs-0.8.35/LICENSE-WHATWG` | yes | `838118388fe5c2e7f1dbbaeed13e1c7f3ebf88be91319c7c1d77c18e987d1a50` |
| `equivalent-1.0.2/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `equivalent-1.0.2/LICENSE-MIT` | yes | `7365cc8878a1d7ce155a58c4ca09c3d7a6be413efa5334a80ea842912b669349` |
| `errno-0.3.14/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `errno-0.3.14/LICENSE-MIT` | yes | `8764a597675778ddfd4e25f81b08a05dbcf089ac05662df7613fe67f150e3aa2` |
| `fallible-iterator-0.3.0/LICENSE-APACHE` | yes | `c6596eb7be8581c18be736c846fb9173b69eccf6ef94c5135893ec56bd92ba08` |
| `fallible-iterator-0.3.0/LICENSE-MIT` | yes | `0816e154b159ba255c563f7c8c7df5bbb8cc5fc96f5ab8cf9f4743b4f41fe7eb` |
| `fallible-streaming-iterator-0.1.9/LICENSE-APACHE` | yes | `c6596eb7be8581c18be736c846fb9173b69eccf6ef94c5135893ec56bd92ba08` |
| `fallible-streaming-iterator-0.1.9/LICENSE-MIT` | yes | `8dcec5569a9be5b0e086c80faed6f1aefa670af0ec29cecc2f714303096887e0` |
| `fastrand-2.4.1/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `fastrand-2.4.1/LICENSE-MIT` | yes | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `find-msvc-tools-0.1.9/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `find-msvc-tools-0.1.9/LICENSE-MIT` | no | `378f5840b258e2779c39418f3f2d7b2ba96f1c7917dd6be0713f88305dbda397` |
| `fnv-1.0.7/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `fnv-1.0.7/LICENSE-MIT` | yes | `65fdb6c76cd61612070c066eec9ecdb30ee74fb27859d0d9af58b9f499fd0c3e` |
| `foldhash-0.1.5/LICENSE` | no | `b1181a40b2a7b25cf66fd01481713bc1005df082c53ef73e851e55071b102744` |
| `form_urlencoded-1.2.2/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `form_urlencoded-1.2.2/LICENSE-MIT` | yes | `20c7855c364d57ea4c97889a5e8d98470a9952dade37bd9248b9a54431670e5e` |
| `futures-channel-0.3.32/LICENSE-APACHE` | yes | `275c491d6d1160553c32fd6127061d7f9606c3ea25abfad6ca3f6ed088785427` |
| `futures-channel-0.3.32/LICENSE-MIT` | yes | `6652c868f35dfe5e8ef636810a4e576b9d663f3a17fb0f5613ad73583e1b88fd` |
| `futures-core-0.3.32/LICENSE-APACHE` | yes | `275c491d6d1160553c32fd6127061d7f9606c3ea25abfad6ca3f6ed088785427` |
| `futures-core-0.3.32/LICENSE-MIT` | yes | `6652c868f35dfe5e8ef636810a4e576b9d663f3a17fb0f5613ad73583e1b88fd` |
| `futures-io-0.3.32/LICENSE-APACHE` | yes | `275c491d6d1160553c32fd6127061d7f9606c3ea25abfad6ca3f6ed088785427` |
| `futures-io-0.3.32/LICENSE-MIT` | yes | `6652c868f35dfe5e8ef636810a4e576b9d663f3a17fb0f5613ad73583e1b88fd` |
| `futures-sink-0.3.32/LICENSE-APACHE` | yes | `275c491d6d1160553c32fd6127061d7f9606c3ea25abfad6ca3f6ed088785427` |
| `futures-sink-0.3.32/LICENSE-MIT` | yes | `6652c868f35dfe5e8ef636810a4e576b9d663f3a17fb0f5613ad73583e1b88fd` |
| `futures-task-0.3.32/LICENSE-APACHE` | yes | `275c491d6d1160553c32fd6127061d7f9606c3ea25abfad6ca3f6ed088785427` |
| `futures-task-0.3.32/LICENSE-MIT` | yes | `6652c868f35dfe5e8ef636810a4e576b9d663f3a17fb0f5613ad73583e1b88fd` |
| `futures-util-0.3.32/LICENSE-APACHE` | yes | `275c491d6d1160553c32fd6127061d7f9606c3ea25abfad6ca3f6ed088785427` |
| `futures-util-0.3.32/LICENSE-MIT` | yes | `6652c868f35dfe5e8ef636810a4e576b9d663f3a17fb0f5613ad73583e1b88fd` |
| `generic-array-0.14.7/LICENSE` | yes | `c09aae9d3c77b531f56351a9947bc7446511d6b025b3255312d3e3442a9a7583` |
| `getrandom-0.4.2/LICENSE-APACHE` | yes | `aaff376532ea30a0cd5330b9502ad4a4c8bf769c539c87ffe78819d188a18ebf` |
| `getrandom-0.4.2/LICENSE-MIT` | yes | `523a42c25d245dde9c015f882cec7f4555aad883382a6cf19b4b7d9b2cd5419b` |
| `h2-0.3.27/LICENSE` | yes | `b21623012e6c453d944b0342c515b631cfcbf30704c2621b291526b69c10724d` |
| `hashbrown-0.14.5/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `hashbrown-0.14.5/LICENSE-MIT` | yes | `ff8f68cb076caf8cefe7a6430d4ac086ce6af2ca8ce2c4e5a2004d4552ef52a2` |
| `hashbrown-0.15.5/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `hashbrown-0.15.5/LICENSE-MIT` | no | `ff8f68cb076caf8cefe7a6430d4ac086ce6af2ca8ce2c4e5a2004d4552ef52a2` |
| `hashbrown-0.17.0/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `hashbrown-0.17.0/LICENSE-MIT` | yes | `ff8f68cb076caf8cefe7a6430d4ac086ce6af2ca8ce2c4e5a2004d4552ef52a2` |
| `hashlink-0.9.1/LICENSE-APACHE` | yes | `c144680885b29e4719e2a51f0aab5439a1e02d980692b5aaf086cae12727f28b` |
| `hashlink-0.9.1/LICENSE-MIT` | yes | `e915669a595b11a200873df8286561881b0e04932f6412a585db6297ba0bc97c` |
| `heck-0.5.0/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `heck-0.5.0/LICENSE-MIT` | no | `7b63ecd5f1902af1b63729947373683c32745c16a10e8e6292e2e2dcd7e90ae0` |
| `http-0.2.12/LICENSE-APACHE` | yes | `8bb1b50b0e5c9399ae33bd35fab2769010fa6c14e8860c729a52295d84896b7a` |
| `http-0.2.12/LICENSE-MIT` | yes | `dc91f8200e4b2a1f9261035d4c18c33c246911a6c0f7b543d75347e61b249cff` |
| `http-body-0.4.6/LICENSE` | yes | `0345e2b98685e3807fd802a2478085dcae35023e3da59b5a00f712504314d83a` |
| `httparse-1.10.1/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `httparse-1.10.1/LICENSE-MIT` | yes | `391a5396cec6230bfabd4ef4eb2350eb895bc5efce377a2218f5702ed020d3e3` |
| `httpdate-1.0.3/LICENSE-APACHE` | yes | `4d10fe5f3aa176b05b229a248866bad70b834c173f1252a814ff4748d8a13837` |
| `httpdate-1.0.3/LICENSE-MIT` | yes | `934887691e05d69d7c86ad3f2c360980fa30c15b035e351f3c9865e99da4debc` |
| `hyper-0.14.32/LICENSE` | yes | `25dfd9ec24ebbee73dc93e687526cd4c26deae17bc2179ea0fe3e5dc96105b9b` |
| `hyper-tls-0.5.0/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `hyper-tls-0.5.0/LICENSE-MIT` | yes | `7b033f57f23fffca5bee9406cf453ce31e919c1b867df54bfa7487e73d8c9c1f` |
| `icu_collections-2.2.0/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `icu_locale_core-2.2.0/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `icu_normalizer-2.2.0/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `icu_normalizer_data-2.2.0/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `icu_properties-2.2.0/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `icu_properties_data-2.2.0/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `icu_provider-2.2.0/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `id-arena-2.3.0/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `id-arena-2.3.0/LICENSE-MIT` | no | `378f5840b258e2779c39418f3f2d7b2ba96f1c7917dd6be0713f88305dbda397` |
| `idna-1.1.0/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `idna-1.1.0/LICENSE-MIT` | yes | `b38f11f6096706e6de553dabe2a7ed142d59b6fa8c97e290c67496154745cdd5` |
| `idna_adapter-1.2.2/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `idna_adapter-1.2.2/LICENSE-MIT` | yes | `8b43ce8accd61e9d370b5ca9e9c4f953279b5c239926c62315b40e24df51b726` |
| `indexmap-2.14.0/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `indexmap-2.14.0/LICENSE-MIT` | yes | `ecc269ef87fd38a1d98e30bfac9ba964a9dbd9315c3770fed98d4d7cb5882055` |
| `ipnet-2.12.0/LICENSE-APACHE` | yes | `87d9feb9238c6bd8e0024fc4733b06cff036f89f36d93b7df1c8a0549bbb7a5b` |
| `ipnet-2.12.0/LICENSE-MIT` | yes | `47dc9ff29128ddfb4d6a0435383c9f89120bc374dbcc1dd00b933a0b28aa7865` |
| `itoa-1.0.18/LICENSE-APACHE` | yes | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` |
| `itoa-1.0.18/LICENSE-MIT` | yes | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `js-sys-0.3.97/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `js-sys-0.3.97/LICENSE-MIT` | no | `378f5840b258e2779c39418f3f2d7b2ba96f1c7917dd6be0713f88305dbda397` |
| `leb128fmt-0.1.0/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `leb128fmt-0.1.0/LICENSE-MIT` | no | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `libc-0.2.186/LICENSE-APACHE` | yes | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` |
| `libc-0.2.186/LICENSE-MIT` | yes | `123a331b5dbf04c30097fa43b8f858bc85df671fe776de498d01f3d6b7c1f69e` |
| `libsqlite3-sys-0.30.1/LICENSE` | yes | `f59ba65550f2a5adff98ec6478d783402c8e0a3eb515025c0b3438f3d30dc39e` |
| `libsqlite3-sys-0.30.1/sqlcipher/LICENSE` | yes | `ea4fcb309f14a22065e1ea45362d494d320012249ed865fe9c7c0946db754131` |
| `litemap-0.8.2/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `log-0.4.29/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `log-0.4.29/LICENSE-MIT` | yes | `6485b8ed310d3f0340bf1ad1f47645069ce4069dcc6bb46c7d5c6faf41de1fdb` |
| `memchr-2.8.2/COPYING` | yes | `01c266bced4a434da0051174d6bee16a4c82cf634e2679b6155d40d75012390f` |
| `memchr-2.8.2/LICENSE-MIT` | yes | `0f96a83840e146e43c0ec96a22ec1f392e0680e6c1226e6f3ba87e0740af850f` |
| `memchr-2.8.2/UNLICENSE` | yes | `7e12e5df4bae12cb21581ba157ced20e1986a0508dd10d0e8a4ab9a4cf94e85c` |
| `mime-0.3.17/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `mime-0.3.17/LICENSE-MIT` | yes | `df9cfd06d8a44d9a671eadd39ffd97f166481da015a30f45dfd27886209c5922` |
| `mio-1.2.0/LICENSE` | yes | `07919255c7e04793d8ea760d6c2ce32d19f9ff02bdbdde3ce90b1e1880929a9b` |
| `native-tls-0.2.18/LICENSE-APACHE` | yes | `c6596eb7be8581c18be736c846fb9173b69eccf6ef94c5135893ec56bd92ba08` |
| `native-tls-0.2.18/LICENSE-MIT` | yes | `f2ad7982ddbfa8c45eb965315718c55b70b9cc311b49afacb50d5fe84173ae2c` |
| `once_cell-1.21.4/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `once_cell-1.21.4/LICENSE-MIT` | yes | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `openssl-sys-0.9.112/LICENSE-MIT` | no | `378f5840b258e2779c39418f3f2d7b2ba96f1c7917dd6be0713f88305dbda397` |
| `percent-encoding-2.3.2/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `percent-encoding-2.3.2/LICENSE-MIT` | yes | `b38f11f6096706e6de553dabe2a7ed142d59b6fa8c97e290c67496154745cdd5` |
| `pin-project-lite-0.2.17/LICENSE-APACHE` | yes | `0d542e0c8804e39aa7f37eb00da5a762149dc682d7829451287e11b938e94594` |
| `pin-project-lite-0.2.17/LICENSE-MIT` | yes | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `pkg-config-0.3.33/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `pkg-config-0.3.33/LICENSE-MIT` | yes | `378f5840b258e2779c39418f3f2d7b2ba96f1c7917dd6be0713f88305dbda397` |
| `potential_utf-0.1.5/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `prettyplease-0.2.37/LICENSE-APACHE` | no | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` |
| `prettyplease-0.2.37/LICENSE-MIT` | no | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `proc-macro2-1.0.106/LICENSE-APACHE` | yes | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` |
| `proc-macro2-1.0.106/LICENSE-MIT` | yes | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `quote-1.0.45/LICENSE-APACHE` | yes | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` |
| `quote-1.0.45/LICENSE-MIT` | yes | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `reqwest-0.11.27/LICENSE-APACHE` | yes | `751963a8b88c0e3a9f27e98933079fbcf09b9998b2c13ac49c2e4d58444520d6` |
| `reqwest-0.11.27/LICENSE-MIT` | yes | `37ef4a3ef1391064b2f44aa9cb0c401faad37c8b240a7386ce5e77dea9526f3e` |
| `rusqlite-0.32.1/LICENSE` | yes | `f59ba65550f2a5adff98ec6478d783402c8e0a3eb515025c0b3438f3d30dc39e` |
| `rustix-1.1.4/COPYRIGHT` | yes | `377c2e7c53250cc5905c0b0532d35973392af16ffb9596a41d99d202cf3617c9` |
| `rustix-1.1.4/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `rustix-1.1.4/LICENSE-Apache-2.0_WITH_LLVM-exception` | yes | `268872b9816f90fd8e85db5a28d33f8150ebb8dd016653fb39ef1f94f2686bc5` |
| `rustix-1.1.4/LICENSE-MIT` | yes | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `rustls-pemfile-1.0.4/LICENSE` | yes | `c5dae4585d8520d1bc3d435dc5dd813be63046ebccc3c4eb866044eff304f0f0` |
| `rustls-pemfile-1.0.4/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `rustls-pemfile-1.0.4/LICENSE-ISC` | yes | `7cfafc877eccc46c0e346ccbaa5c51bb6b894d2b818e617d970211e232785ad4` |
| `rustls-pemfile-1.0.4/LICENSE-MIT` | yes | `709e3175b4212f7b13aa93971c9f62ff8c69ec45ad8c6532a7e0c41d7a7d6f8c` |
| `rustversion-1.0.22/LICENSE-APACHE` | no | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` |
| `rustversion-1.0.22/LICENSE-MIT` | no | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `ryu-1.0.23/LICENSE-APACHE` | yes | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` |
| `ryu-1.0.23/LICENSE-BOOST` | yes | `c9bff75738922193e67fa726fa225535870d2aa1059f91452c411736284ad566` |
| `security-framework-3.7.0/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `security-framework-3.7.0/LICENSE-MIT` | yes | `91e934255ba3b2f21103d68c5581c23ef34aa95c4628e4405b8c901935e11c69` |
| `security-framework-sys-2.17.0/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `security-framework-sys-2.17.0/LICENSE-MIT` | yes | `91e934255ba3b2f21103d68c5581c23ef34aa95c4628e4405b8c901935e11c69` |
| `semver-1.0.28/LICENSE-APACHE` | no | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` |
| `semver-1.0.28/LICENSE-MIT` | no | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `serde-1.0.228/LICENSE-APACHE` | yes | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` |
| `serde-1.0.228/LICENSE-MIT` | yes | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `serde_core-1.0.228/LICENSE-APACHE` | yes | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` |
| `serde_core-1.0.228/LICENSE-MIT` | yes | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `serde_derive-1.0.228/LICENSE-APACHE` | yes | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` |
| `serde_derive-1.0.228/LICENSE-MIT` | yes | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `serde_json-1.0.150/LICENSE-APACHE` | yes | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` |
| `serde_json-1.0.150/LICENSE-MIT` | yes | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `serde_urlencoded-0.7.1/LICENSE-APACHE` | yes | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` |
| `serde_urlencoded-0.7.1/LICENSE-MIT` | yes | `b9eb266294324f672cbe945fe8f2e32f85024f0d61a1a7d14382cdde0ac44769` |
| `sha2-0.10.9/LICENSE-APACHE` | yes | `a9040321c3712d8fd0b09cf52b17445de04a23a10165049ae187cd39e5c86be5` |
| `sha2-0.10.9/LICENSE-MIT` | yes | `b4eb00df6e2a4d22518fcaa6a2b4646f249b3a3c9814509b22bd2091f1392ff1` |
| `shlex-1.3.0/LICENSE-APACHE` | no | `553fffcd9b1cb158bc3e9edc35da85ca5c3b3d7d2e61c883ebcfa8a65814b583` |
| `shlex-1.3.0/LICENSE-MIT` | no | `4455bf75a91154108304cb283e0fea9948c14f13e20d60887cf2552449dea3b1` |
| `slab-0.4.12/LICENSE` | yes | `8ce0830173fdac609dfb4ea603fdc002c2f4af0dc9b1a005653f5da9cf534b18` |
| `smallvec-1.15.1/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `smallvec-1.15.1/LICENSE-MIT` | yes | `0b28172679e0009b655da42797c03fd163a3379d5cfa67ba1f1655e974a2a1a9` |
| `socket2-0.5.10/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `socket2-0.5.10/LICENSE-MIT` | yes | `378f5840b258e2779c39418f3f2d7b2ba96f1c7917dd6be0713f88305dbda397` |
| `socket2-0.6.3/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `socket2-0.6.3/LICENSE-MIT` | yes | `378f5840b258e2779c39418f3f2d7b2ba96f1c7917dd6be0713f88305dbda397` |
| `stable_deref_trait-1.2.1/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `stable_deref_trait-1.2.1/LICENSE-MIT` | yes | `5e05b024f653a5ce199e77cbbbd42fb5553562ec714b819421ed0c3e552a75d7` |
| `syn-2.0.118/LICENSE-APACHE` | yes | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` |
| `syn-2.0.118/LICENSE-MIT` | yes | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `sync_wrapper-0.1.2/LICENSE` | yes | `0d542e0c8804e39aa7f37eb00da5a762149dc682d7829451287e11b938e94594` |
| `synstructure-0.13.2/LICENSE` | yes | `219920e865eee70b7dcfc948a86b099e7f4fe2de01bcca2ca9a20c0a033f2b59` |
| `tempfile-3.27.0/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `tempfile-3.27.0/LICENSE-MIT` | yes | `8b427f5bc501764575e52ba4f9d95673cf8f6d80a86d0d06599852e1a9a20a36` |
| `tinystr-0.8.3/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `tokio-1.52.2/LICENSE` | yes | `253cd04c6714889df2d32f3f64d669179a1c95c76ac43c40882c52eb06bc3552` |
| `tokio-native-tls-0.3.1/LICENSE` | yes | `898b1ae9821e98daf8964c8d6c7f61641f5f5aa78ad500020771c0939ee0dea1` |
| `tokio-util-0.7.18/LICENSE` | yes | `253cd04c6714889df2d32f3f64d669179a1c95c76ac43c40882c52eb06bc3552` |
| `tower-service-0.3.3/LICENSE` | yes | `4249c8e6c5ebb85f97c77e6457c6fafc1066406eb8f1ef61e796fbdc5ff18482` |
| `tracing-0.1.44/LICENSE` | yes | `898b1ae9821e98daf8964c8d6c7f61641f5f5aa78ad500020771c0939ee0dea1` |
| `tracing-core-0.1.36/LICENSE` | yes | `898b1ae9821e98daf8964c8d6c7f61641f5f5aa78ad500020771c0939ee0dea1` |
| `tracing-core-0.1.36/src/spin/LICENSE` | yes | `58545fed1565e42d687aecec6897d35c6d37ccb71479a137c0deb2203e125c79` |
| `try-lock-0.2.5/LICENSE` | yes | `c816a0749cdc6bf062a5111c159723de51b2bfac66a1dac2655abd9e6b1583eb` |
| `typenum-1.20.0/LICENSE` | yes | `db11fec9946737df39ca3898d9cd8c10ec6f6c3a884a6802b0ad0b81b4e8f23a` |
| `typenum-1.20.0/LICENSE-APACHE` | yes | `516b24e051bf5630880ebbd55c40a25ce9552ebaf8970a53e8976eb70e522406` |
| `typenum-1.20.0/LICENSE-MIT` | yes | `a825bd853ab71619a4923d7b4311221427848070ff44d990da39b0b274c1683f` |
| `unicode-ident-1.0.24/LICENSE-APACHE` | yes | `62c7a1e35f56406896d7aa7ca52d0cc0d272ac022b5d2796e7d6905db8a3636a` |
| `unicode-ident-1.0.24/LICENSE-MIT` | yes | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `unicode-ident-1.0.24/LICENSE-UNICODE` | yes | `f7db81051789b729fea528a63ec4c938fdcb93d9d61d97dc8cc2e9df6d47f2a1` |
| `unicode-xid-0.2.6/COPYRIGHT` | no | `23860c2a7b5d96b21569afedf033469bab9fe14a1b24a35068b8641c578ce24d` |
| `unicode-xid-0.2.6/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `unicode-xid-0.2.6/LICENSE-MIT` | no | `7b63ecd5f1902af1b63729947373683c32745c16a10e8e6292e2e2dcd7e90ae0` |
| `url-2.5.8/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `url-2.5.8/LICENSE-MIT` | yes | `b38f11f6096706e6de553dabe2a7ed142d59b6fa8c97e290c67496154745cdd5` |
| `utf8_iter-1.0.4/COPYRIGHT` | yes | `c30152c94a6d75e021adbc52b3a52470366a46edb917e17deae3259251af244c` |
| `utf8_iter-1.0.4/LICENSE-APACHE` | yes | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |
| `utf8_iter-1.0.4/LICENSE-MIT` | yes | `3fa4ca83dcc9237839b1bdeb2e6d16bdfb5ec0c5ce42b24694d8bbf0dcbef72c` |
| `vcpkg-0.2.15/LICENSE-APACHE` | yes | `60c93a31f490375aadf64098b75f10715010379541021e00261045d7800611d3` |
| `vcpkg-0.2.15/LICENSE-MIT` | yes | `016d20f335060a70e79d9fcf8dfaa6201114d65d592211f4bdfb8ae9ca2bc1dc` |
| `version_check-0.9.5/LICENSE-APACHE` | yes | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `version_check-0.9.5/LICENSE-MIT` | yes | `b7e650f3fce5c53249d1cdc608b54df156a97edd636cf9d23498d0cfe7aec63e` |
| `want-0.3.1/LICENSE` | yes | `a65f5d0a945d267751344c95665945b90c030ea107faf5c85d518929886187da` |
| `wasi-0.11.1+wasi-snapshot-preview1/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `wasi-0.11.1+wasi-snapshot-preview1/LICENSE-Apache-2.0_WITH_LLVM-exception` | no | `268872b9816f90fd8e85db5a28d33f8150ebb8dd016653fb39ef1f94f2686bc5` |
| `wasi-0.11.1+wasi-snapshot-preview1/LICENSE-MIT` | no | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `wasip2-1.0.3+wasi-0.2.9/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `wasip2-1.0.3+wasi-0.2.9/LICENSE-Apache-2.0_WITH_LLVM-exception` | no | `268872b9816f90fd8e85db5a28d33f8150ebb8dd016653fb39ef1f94f2686bc5` |
| `wasip2-1.0.3+wasi-0.2.9/LICENSE-MIT` | no | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `wasm-bindgen-0.2.120/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `wasm-bindgen-0.2.120/LICENSE-MIT` | no | `378f5840b258e2779c39418f3f2d7b2ba96f1c7917dd6be0713f88305dbda397` |
| `wasm-bindgen-futures-0.4.70/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `wasm-bindgen-futures-0.4.70/LICENSE-MIT` | no | `378f5840b258e2779c39418f3f2d7b2ba96f1c7917dd6be0713f88305dbda397` |
| `wasm-bindgen-macro-0.2.120/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `wasm-bindgen-macro-0.2.120/LICENSE-MIT` | no | `378f5840b258e2779c39418f3f2d7b2ba96f1c7917dd6be0713f88305dbda397` |
| `wasm-bindgen-macro-support-0.2.120/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `wasm-bindgen-macro-support-0.2.120/LICENSE-MIT` | no | `378f5840b258e2779c39418f3f2d7b2ba96f1c7917dd6be0713f88305dbda397` |
| `wasm-bindgen-shared-0.2.120/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `wasm-bindgen-shared-0.2.120/LICENSE-MIT` | no | `378f5840b258e2779c39418f3f2d7b2ba96f1c7917dd6be0713f88305dbda397` |
| `wasm-metadata-0.244.0/src/oci_annotations/licenses.rs` | no | `2c8aca896e6e398329499ccb47c43947ab89e6cd4bd6a2739fad80118df45881` |
| `web-sys-0.3.97/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `web-sys-0.3.97/LICENSE-MIT` | no | `378f5840b258e2779c39418f3f2d7b2ba96f1c7917dd6be0713f88305dbda397` |
| `windows-link-0.2.1/license-apache-2.0` | no | `c16f8dcf1a368b83be78d826ea23de4079fe1b4469a0ab9ee20563f37ff3d44b` |
| `windows-link-0.2.1/license-mit` | no | `c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383` |
| `windows-sys-0.61.2/license-apache-2.0` | no | `c16f8dcf1a368b83be78d826ea23de4079fe1b4469a0ab9ee20563f37ff3d44b` |
| `windows-sys-0.61.2/license-mit` | no | `c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383` |
| `windows-sys-0.61.2/src/Windows/Win32/Security/LicenseProtection/mod.rs` | no | `a48ff77be5dd144f696440880d34a8b4d9ac89f6c2a31cf45fe9cfa137f14a7f` |
| `windows-targets-0.52.6/license-apache-2.0` | no | `c16f8dcf1a368b83be78d826ea23de4079fe1b4469a0ab9ee20563f37ff3d44b` |
| `windows-targets-0.52.6/license-mit` | no | `c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383` |
| `windows_aarch64_gnullvm-0.52.6/license-apache-2.0` | no | `c16f8dcf1a368b83be78d826ea23de4079fe1b4469a0ab9ee20563f37ff3d44b` |
| `windows_aarch64_gnullvm-0.52.6/license-mit` | no | `c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383` |
| `windows_aarch64_msvc-0.52.6/license-apache-2.0` | no | `c16f8dcf1a368b83be78d826ea23de4079fe1b4469a0ab9ee20563f37ff3d44b` |
| `windows_aarch64_msvc-0.52.6/license-mit` | no | `c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383` |
| `windows_i686_gnu-0.52.6/license-apache-2.0` | no | `c16f8dcf1a368b83be78d826ea23de4079fe1b4469a0ab9ee20563f37ff3d44b` |
| `windows_i686_gnu-0.52.6/license-mit` | no | `c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383` |
| `windows_i686_gnullvm-0.52.6/license-apache-2.0` | no | `c16f8dcf1a368b83be78d826ea23de4079fe1b4469a0ab9ee20563f37ff3d44b` |
| `windows_i686_gnullvm-0.52.6/license-mit` | no | `c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383` |
| `windows_i686_msvc-0.52.6/license-apache-2.0` | no | `c16f8dcf1a368b83be78d826ea23de4079fe1b4469a0ab9ee20563f37ff3d44b` |
| `windows_i686_msvc-0.52.6/license-mit` | no | `c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383` |
| `windows_x86_64_gnu-0.52.6/license-apache-2.0` | no | `c16f8dcf1a368b83be78d826ea23de4079fe1b4469a0ab9ee20563f37ff3d44b` |
| `windows_x86_64_gnu-0.52.6/license-mit` | no | `c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383` |
| `windows_x86_64_gnullvm-0.52.6/license-apache-2.0` | no | `c16f8dcf1a368b83be78d826ea23de4079fe1b4469a0ab9ee20563f37ff3d44b` |
| `windows_x86_64_gnullvm-0.52.6/license-mit` | no | `c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383` |
| `windows_x86_64_msvc-0.52.6/license-apache-2.0` | no | `c16f8dcf1a368b83be78d826ea23de4079fe1b4469a0ab9ee20563f37ff3d44b` |
| `windows_x86_64_msvc-0.52.6/license-mit` | no | `c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383` |
| `wit-bindgen-0.51.0/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `wit-bindgen-0.51.0/LICENSE-Apache-2.0_WITH_LLVM-exception` | no | `268872b9816f90fd8e85db5a28d33f8150ebb8dd016653fb39ef1f94f2686bc5` |
| `wit-bindgen-0.51.0/LICENSE-MIT` | no | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `wit-bindgen-0.57.1/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `wit-bindgen-0.57.1/LICENSE-Apache-2.0_WITH_LLVM-exception` | no | `268872b9816f90fd8e85db5a28d33f8150ebb8dd016653fb39ef1f94f2686bc5` |
| `wit-bindgen-0.57.1/LICENSE-MIT` | no | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `wit-bindgen-core-0.51.0/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `wit-bindgen-core-0.51.0/LICENSE-Apache-2.0_WITH_LLVM-exception` | no | `268872b9816f90fd8e85db5a28d33f8150ebb8dd016653fb39ef1f94f2686bc5` |
| `wit-bindgen-core-0.51.0/LICENSE-MIT` | no | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `wit-bindgen-rust-0.51.0/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `wit-bindgen-rust-0.51.0/LICENSE-Apache-2.0_WITH_LLVM-exception` | no | `268872b9816f90fd8e85db5a28d33f8150ebb8dd016653fb39ef1f94f2686bc5` |
| `wit-bindgen-rust-0.51.0/LICENSE-MIT` | no | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `wit-bindgen-rust-macro-0.51.0/LICENSE-APACHE` | no | `a60eea817514531668d7e00765731449fe14d059d3249e0bc93b36de45f759f2` |
| `wit-bindgen-rust-macro-0.51.0/LICENSE-Apache-2.0_WITH_LLVM-exception` | no | `268872b9816f90fd8e85db5a28d33f8150ebb8dd016653fb39ef1f94f2686bc5` |
| `wit-bindgen-rust-macro-0.51.0/LICENSE-MIT` | no | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |
| `writeable-0.6.3/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `yoke-0.8.2/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `yoke-derive-0.8.2/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `zerocopy-0.8.48/LICENSE-APACHE` | yes | `9d185ac6703c4b0453974c0d85e9eee43e6941009296bb1f5eb0b54e2329e9f3` |
| `zerocopy-0.8.48/LICENSE-BSD` | yes | `83c1763356e822adde0a2cae748d938a73fdc263849ccff6b27776dff213bd32` |
| `zerocopy-0.8.48/LICENSE-MIT` | yes | `1a2f5c12ddc934d58956aa5dbdd3255fe55fd957633ab7d0d39e4f0daa73f7df` |
| `zerocopy-derive-0.8.48/LICENSE-APACHE` | no | `9d185ac6703c4b0453974c0d85e9eee43e6941009296bb1f5eb0b54e2329e9f3` |
| `zerocopy-derive-0.8.48/LICENSE-BSD` | no | `83c1763356e822adde0a2cae748d938a73fdc263849ccff6b27776dff213bd32` |
| `zerocopy-derive-0.8.48/LICENSE-MIT` | no | `1a2f5c12ddc934d58956aa5dbdd3255fe55fd957633ab7d0d39e4f0daa73f7df` |
| `zerofrom-0.1.7/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `zerofrom-derive-0.1.7/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `zerotrie-0.2.4/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `zerovec-0.11.6/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `zerovec-derive-0.11.3/LICENSE` | yes | `f367c1b8e1aa262435251e442901da4607b4650e0e63a026f5044473ecfb90f2` |
| `zmij-1.0.21/LICENSE-MIT` | yes | `23f18e03dc49df91622fe2a76176497404e46ced8a715d9d2b67a7446571cca3` |

### macOS crates with license declarations in source headers

The two selected macOS crates with no license-named files are not unexplained ownership gaps: their source headers explicitly identify **Copyright 2017 Amagicom AB** and offer Apache-2.0 or MIT. Preserve that attribution and supply the chosen license text. Their cached source evidence follows; hashes cover the whole source file containing the notice, not only the header. No equivalent source-header review was performed for the six inactive-target entries with empty notice scans.

- `/Users/darkfire/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/system-configuration-0.5.1/src/lib.rs`: `d52d3afbbfa22df9c36aeea43a55fb13c29bf0b2376a91b558f2883512912901`.
- `/Users/darkfire/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/system-configuration-0.5.1/src/dynamic_store.rs`: `32547e52bf198683751b73e2fc744104f2d95bdfe50cf014d6f17760c62e99e0`.
- `/Users/darkfire/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/system-configuration-0.5.1/src/preferences.rs`: `a4c436f432daacad3d2e015e673baacb34b5f3249c9fe0683c0cdb1099705204`.
- `/Users/darkfire/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/system-configuration-sys-0.5.0/src/lib.rs`: `a363917cffaa1bfc9a9ef7a25340f538dde4adea2c8704831e8816ccbb5c9a7f`.
- `/Users/darkfire/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/system-configuration-sys-0.5.0/build.rs`: `cf4c21c898e9671345d4684c75014189623574f9ec96414999a9db2d73b1e40f`.
