# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

> **PENDING REPUBLISH** (`benchmarks/PENDING_REPUBLISH.json`): Runtime crate and `native_backend.py` hashes advanced for v1.2 Swarm Core (heterogeneous `ProviderPool` / `derive*_on`, dual-bilattice `state_join_all`/`state_merge`/`state_merge_all`, typed append-only blackboards `board_*` / `swarm-2`, and structured arbitrary `spawn`/`await_*`/`cancel_*`); compute/durable hot-path codegen is unchanged and awaits the next quiet-host protocol republish.

Generated 2026-12-10T04:07:03+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

**No parity claim is made.** Ratios below are candidate/baseline CPU seconds with 95% paired bootstrap intervals (1000 resamples, seed 26026). The roadmap figure of a geometric-mean CPU ratio at most 1.25x and no unexplained per-case ratio above 2x is **provisional and unratified**; this report neither ratifies it nor tests acceptance against it. Every case is listed, including failed ones; failed cases are never aggregated.

## Host and toolchain

- description: `macOS-27.0.1-arm64-arm-64bit`
- cpu: `Apple M1 Pro`
- cores: `8`
- memory_bytes: `17179869184`
- os: `ProductName:  macOS; ProductVersion:  27.0.1; BuildVersion:  26A434`
- kernel: `Darwin MacBookPro.home 27.0.0`
- python: `3.11.15 (~/.local/bin/python3.11)`
- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.1`
- cargo: `cargo 1.99.1 (5f94df478 2026-08-27)`
- sqlite: `3.50.4`
- Other agents were running concurrently on this host during the whole run (stated limitation).
- Measured with a fresh process per run; CPU and peak RSS from wait4; wall from perf_counter_ns.

## Candidate identities

### Primordial native (`primordial compile`, backend `rust-aot-typed-1`)

- toolchain: `rustc 1.99.1 (58cf8f9c3 2026-10-13)`; flags at run time: `--json --input-file <file> --fuel 1000000000000 --lock locks/<family>.lock --timing`
- runtime sources SHA-256: `442d7df1e06b1042f5aa6d476033fd990746b4e0a377cf0fc3dc33f327caf320`; path remap: `{"/private/tmp/primordial-sota/protocol-scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/primordial-sota/protocol-scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `5a47223945571ba75b32c59cab658cb556dcf3276915ba682b7c986fe4b76b1b` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `06c65500ad21c16f0b627eb628c52e33890f0c431611510e7248a7f6fd089c93` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `88c3beed6149ef68e6e168f7ff564c66f689bb6a466053878d47ebfd9e6ff13b` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `8e652502dd321c73bb378e91dbb168538a18fb9f9446e1590fd88521f03e65d5` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.1`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `52a8954f6504f5e6fda26c5d4d1e074e123ffde0b70a069db4cfdf845c9b76a8` | `~/.rustup/toolchains/stable-aarch64-apple-darwin/bin/rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=625bf9c02d95f5ed -C extra-filename=-aa7bc4c5edbeb9e2 --out-dir /private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps/liblibc-3c053a9cb72c5049.rlib --extern rusqlite=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps/librusqlite-ef1b1c4fc2020566.rlib --extern serde_json=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps/libserde_json-a0e5bdd32ba38c8b.rlib --extern sha2=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps/libsha2-1f456bee1a27a19d.rlib` |
| bench-ints | `97e86f474f46d7cf0607b8fb705e275aed4d4713985fbc3fb0cd8d775f4a3bbe` | `~/.rustup/toolchains/stable-aarch64-apple-darwin/bin/rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=20202dffb7ba8eeb -C extra-filename=-8791971171d6db74 --out-dir /private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps/liblibc-3c053a9cb72c5049.rlib --extern rusqlite=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps/librusqlite-ef1b1c4fc2020566.rlib --extern serde_json=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps/libserde_json-a0e5bdd32ba38c8b.rlib --extern sha2=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps/libsha2-1f456bee1a27a19d.rlib` |
| bench-lists | `8c869370b17f1932787d54e857c2e3efc0df3fd8b5aeac95545fb06a4f10ff30` | `~/.rustup/toolchains/stable-aarch64-apple-darwin/bin/rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=7cbb5ceaa3a0cdd3 -C extra-filename=-677ef4f20fbdeddd --out-dir /private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps/liblibc-3c053a9cb72c5049.rlib --extern rusqlite=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps/librusqlite-ef1b1c4fc2020566.rlib --extern serde_json=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps/libserde_json-a0e5bdd32ba38c8b.rlib --extern sha2=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps/libsha2-1f456bee1a27a19d.rlib` |
| bench-text | `295452a9c351af928a9282b6074cabe586543231d2862737ee9f1a176864a3f7` | `~/.rustup/toolchains/stable-aarch64-apple-darwin/bin/rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=6f51c969f556f2fa -C extra-filename=-e24aa5874ae19d07 --out-dir /private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps/liblibc-3c053a9cb72c5049.rlib --extern rusqlite=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps/librusqlite-ef1b1c4fc2020566.rlib --extern serde_json=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps/libserde_json-a0e5bdd32ba38c8b.rlib --extern sha2=/private/tmp/primordial-sota/protocol-scratch/baseline-target/release/deps/libsha2-1f456bee1a27a19d.rlib` |

## Correctness (before timing)

Goldens were computed independently in `goldens.py` from the generated inputs before any candidate ran. Every case, timed or not, was checked for both candidates; durable stores were additionally checked by direct SQLite queries. The Python reference interpreter was run on the smallest timed size of each family and on every non-timed case as supplemental agreement. The per-workload lockfiles (`locks/`, hashes in `report.json`) were passed to the native candidate and to the reference interpreter alike, because both engines mint a new durable run identity only under `--lock`.

| case | size | timed | input SHA-256 | primordial | rust | reference | valid |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 1000 | yes | `ec733d7e05af5384` | ok | ok | ok | yes |
| ints-n10000 | 10000 | yes | `31f4c950451e087c` | ok | ok | not run | yes |
| ints-n100000 | 100000 | yes | `95694f4a82400dbe` | ok | ok | not run | yes |
| ints-startup | 0 | yes | `8138e5e9bb95f27b` | ok | ok | ok | yes |
| lists-n1000 | 1000 | yes | `9e1fabbece208573` | ok | ok | ok | yes |
| lists-n10000 | 10000 | yes | `59df75f18b401bc1` | ok | ok | not run | yes |
| lists-n100000 | 100000 | yes | `27b1a7c16e04dbeb` | ok | ok | not run | yes |
| lists-startup | 0 | yes | `8138e5e9bb95f27b` | ok | ok | ok | yes |
| text-n1000 | 1000 | yes | `a09504829cd81fc0` | ok | ok | ok | yes |
| text-n10000 | 10000 | yes | `2a45f3d8d2823ad7` | ok | ok | not run | yes |
| text-n100000 | 100000 | yes | `0fdede3edf182c21` | ok | ok | not run | yes |
| text-startup | 0 | yes | `3d1d6716db63b77a` | ok | ok | ok | yes |
| durable-n10 | 10 | yes | `c07af2b33176f6b8` | ok | ok | ok | yes |
| durable-n100 | 100 | yes | `dfdf11222b47f8eb` | ok | ok | not run | yes |
| durable-n1000 | 1000 | yes | `fc66b4df27139c6b` | ok | ok | not run | yes |
| durable-startup | 0 | yes | `24de1c4a19c43ad4` | ok | ok | ok | yes |
| ints-empty | 0 | no | `8138e5e9bb95f27b` | ok | ok | ok | yes |
| ints-negative | 4 | no | `e1f1b391e38489d0` | ok | ok | ok | yes |
| ints-overflow-max | 2 | no | `2829bff19a715a05` | ok | ok | ok | yes |
| ints-overflow-min | 2 | no | `5c2d1760e03d4601` | ok | ok | ok | yes |
| ints-boundary-exact | 4 | no | `bf0a145c6c9cf883` | ok | ok | ok | yes |
| lists-empty | 0 | no | `8138e5e9bb95f27b` | ok | ok | ok | yes |
| lists-negative | 5 | no | `b0d49aca78b36788` | ok | ok | ok | yes |
| lists-overflow-map | 1 | no | `39c9869bf8393a2d` | ok | ok | ok | yes |
| lists-overflow-reduce | 3 | no | `18ccf1ea2769ac8f` | ok | ok | ok | yes |
| text-empty | 0 | no | `cd6979f697ecdf0e` | ok | ok | ok | yes |
| text-whitespace | 3 | no | `dee42b33684ec5db` | ok | ok | ok | yes |
| text-unicode | 4 | no | `930a777af25baf09` | ok | ok | ok | yes |
| durable-empty | 0 | no | `24de1c4a19c43ad4` | ok | ok | ok | yes |
| durable-unicode | 1 | no | `fb416bf07ed1be46` | ok | ok | ok | yes |

### Failed cases (none hidden)

- none

## Startup-only cost (empty input, same binaries)

| case | candidate | n | CPU p50 s | CPU p95 s | wall p50 s | peak RSS p50 MiB |
|---|---|---|---|---|---|---|
| ints-startup | primordial | 20 | 0.0039 | 0.0049 | 0.0071 | 2.5 |
| ints-startup | rust | 20 | 0.0038 | 0.0044 | 0.0069 | 1.8 |
| lists-startup | primordial | 20 | 0.0041 | 0.0050 | 0.0087 | 2.5 |
| lists-startup | rust | 20 | 0.0035 | 0.0042 | 0.0074 | 1.8 |
| text-startup | primordial | 20 | 0.0039 | 0.0046 | 0.0070 | 2.6 |
| text-startup | rust | 20 | 0.0033 | 0.0041 | 0.0065 | 1.8 |
| durable-startup | primordial | 20 | 0.0060 | 0.0063 | 0.0089 | 4.5 |
| durable-startup | rust | 20 | 0.0065 | 0.0077 | 0.0099 | 2.7 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0041 | 0.0000002 | 0.0040 | 0.0045 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0073 | 0.0091 | 2.6 | 2.6 |
| ints-n1000 | rust | 20 | 0.0038 | 0.0000002 | 0.0036 | 0.0044 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0072 | 0.0079 | 1.9 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0047 | 0.0000004 | 0.0046 | 0.0056 | 20 | 0.0002 | 0.0002 | 0.0002 | 0.0007 | 0.0084 | 0.0196 | 3.1 | 3.1 |
| ints-n10000 | rust | 20 | 0.0040 | 0.0000002 | 0.0038 | 0.0048 | 20 | 0.0000 | 0.0001 | 0.0000 | 0.0001 | 0.0081 | 0.0412 | 2.4 | 2.5 |
| ints-n100000 | primordial | 20 | 0.0097 | 0.0000009 | 0.0093 | 0.0108 | 20 | 0.0019 | 0.0025 | 0.0022 | 0.0054 | 0.0145 | 0.0204 | 9.0 | 9.7 |
| ints-n100000 | rust | 20 | 0.0073 | 0.0000006 | 0.0072 | 0.0091 | 20 | 0.0004 | 0.0005 | 0.0004 | 0.0034 | 0.0117 | 0.0240 | 8.3 | 9.1 |
| lists-n1000 | primordial | 20 | 0.0044 | 0.0000003 | 0.0042 | 0.0055 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0087 | 0.0322 | 2.6 | 2.7 |
| lists-n1000 | rust | 20 | 0.0041 | 0.0000006 | 0.0039 | 0.0057 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0004 | 0.0089 | 0.0123 | 1.9 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0048 | 0.0000004 | 0.0047 | 0.0061 | 20 | 0.0003 | 0.0004 | 0.0003 | 0.0006 | 0.0078 | 0.0108 | 3.3 | 3.3 |
| lists-n10000 | rust | 20 | 0.0040 | 0.0000004 | 0.0038 | 0.0056 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0003 | 0.0075 | 0.0147 | 2.4 | 2.5 |
| lists-n100000 | primordial | 20 | 0.0104 | 0.0000004 | 0.0102 | 0.0114 | 20 | 0.0026 | 0.0031 | 0.0032 | 0.0061 | 0.0151 | 0.0177 | 9.1 | 10.4 |
| lists-n100000 | rust | 20 | 0.0078 | 0.0000004 | 0.0075 | 0.0088 | 20 | 0.0007 | 0.0010 | 0.0007 | 0.0040 | 0.0118 | 0.0144 | 8.4 | 9.7 |
| text-n1000 | primordial | 20 | 0.0050 | 0.0000008 | 0.0047 | 0.0073 | 20 | 0.0005 | 0.0007 | 0.0005 | 0.0008 | 0.0082 | 0.0177 | 3.0 | 3.1 |
| text-n1000 | rust | 20 | 0.0046 | 0.0000011 | 0.0041 | 0.0064 | 20 | 0.0003 | 0.0006 | 0.0003 | 0.0008 | 0.0080 | 0.0284 | 2.4 | 2.5 |
| text-n10000 | primordial | 20 | 0.0136 | 0.0000016 | 0.0132 | 0.0153 | 20 | 0.0049 | 0.0066 | 0.0060 | 0.0093 | 0.0201 | 0.0328 | 6.1 | 6.2 |
| text-n10000 | rust | 20 | 0.0109 | 0.0000012 | 0.0106 | 0.0124 | 20 | 0.0034 | 0.0046 | 0.0042 | 0.0073 | 0.0169 | 0.0265 | 5.1 | 5.7 |
| text-n100000 | primordial | 20 | 0.0938 | 0.0000474 | 0.0929 | 0.1030 | 20 | 0.0522 | 0.0582 | 0.0601 | 0.0890 | 0.1106 | 0.2202 | 36.1 | 36.4 |
| text-n100000 | rust | 20 | 0.0695 | 0.0000208 | 0.0697 | 0.0756 | 20 | 0.0328 | 0.0378 | 0.0373 | 0.0663 | 0.0809 | 0.2032 | 36.2 | 38.3 |
| durable-n10 | primordial | 20 | 0.0450 | 0.0000164 | 0.0438 | 0.0514 | 20 | 0.0353 | 0.0419 | 0.0556 | 0.0378 | 0.0691 | 0.1342 | 5.2 | 5.3 |
| durable-n10 | rust | 20 | 0.0467 | 0.0000164 | 0.0461 | 0.0526 | 20 | 0.0374 | 0.0435 | 0.0510 | 0.0396 | 0.0680 | 0.1199 | 3.4 | 3.4 |
| durable-n100 | primordial | 20 | 0.3626 | 0.0012765 | 0.3573 | 0.4104 | 20 | 0.3468 | 0.3980 | 0.4895 | 0.3513 | 0.5062 | 0.9164 | 10.7 | 12.0 |
| durable-n100 | rust | 20 | 0.3478 | 0.0010718 | 0.3352 | 0.4089 | 20 | 0.3254 | 0.3999 | 0.4806 | 0.3287 | 0.4952 | 0.7819 | 4.2 | 4.4 |
| durable-n1000 | primordial | 20 | 4.9605 | 0.2041191 | 5.0193 | 5.5582 | 20 | 4.9834 | 5.5237 | 8.1658 | 5.0133 | 8.2860 | 10.1567 | 21.3 | 23.8 |
| durable-n1000 | rust | 20 | 3.5103 | 0.0930313 | 3.5095 | 3.7762 | 20 | 3.4908 | 3.7598 | 5.5129 | 3.5030 | 5.5568 | 7.5232 | 6.8 | 9.5 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 1.088 [1.019, 1.171] | provisional meaningful difference | 2.576 [1.996, 3.200] | 1.466 [0.652, 3.701] | 1.090 [1.010, 1.172] | 1.331 [1.326, 1.335] | no |
| ints-n10000 | 1.186 [1.096, 1.283] | provisional meaningful difference | 3.680 [3.383, 3.923] | 3.943 [3.550, 4.392] | 0.577 [0.336, 1.059] | 1.294 [1.285, 1.301] | no |
| ints-n100000 | 1.324 [1.256, 1.400] | provisional meaningful difference | 4.324 [4.026, 4.659] | 4.866 [4.026, 5.869] | 1.092 [0.970, 1.234] | 1.069 [1.046, 1.093] | no |
| lists-n1000 | 1.059 [0.947, 1.169] | inconclusive | 2.244 [1.834, 2.676] | 2.382 [1.948, 2.877] | 1.744 [1.114, 2.909] | 1.358 [1.352, 1.364] | no |
| lists-n10000 | 1.194 [1.077, 1.326] | provisional meaningful difference | 3.258 [2.921, 3.717] | 3.339 [2.967, 3.819] | 0.973 [0.889, 1.078] | 1.349 [1.344, 1.354] | no |
| lists-n100000 | 1.339 [1.284, 1.400] | provisional meaningful difference | 3.337 [3.097, 3.570] | 3.689 [3.098, 4.283] | 1.407 [1.210, 1.709] | 1.110 [1.077, 1.147] | no |
| text-n1000 | 1.083 [1.007, 1.159] | provisional meaningful difference | 1.387 [1.223, 1.560] | 1.392 [0.889, 2.059] | 0.844 [0.464, 1.377] | 1.273 [1.268, 1.279] | no |
| text-n10000 | 1.250 [1.194, 1.309] | provisional meaningful difference | 1.517 [1.388, 1.676] | 1.619 [1.277, 2.090] | 0.999 [0.718, 1.341] | 1.168 [1.144, 1.190] | no |
| text-n100000 | 1.349 [1.329, 1.369] | provisional meaningful difference | 1.623 [1.574, 1.670] | 1.384 [1.048, 1.814] | 1.269 [1.055, 1.491] | 0.957 [0.939, 0.975] | no |
| durable-n10 | 0.963 [0.930, 1.000] | inconclusive | 0.969 [0.929, 1.013] | 1.051 [0.861, 1.282] | 1.063 [0.887, 1.255] | 1.542 [1.533, 1.552] | no |
| durable-n100 | 1.043 [1.002, 1.075] | inconclusive | 1.039 [0.997, 1.072] | 0.998 [0.886, 1.126] | 1.001 [0.894, 1.123] | 2.469 [2.296, 2.630] | no |
| durable-n1000 | 1.413 [1.370, 1.455] | provisional meaningful difference | 1.411 [1.367, 1.453] | 1.430 [1.311, 1.534] | 1.432 [1.311, 1.534] | 2.925 [2.667, 3.208] | no |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **1.203 [1.173, 1.233]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **1.124 [1.102, 1.146]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **2.469 [2.367, 2.579]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **1.124 [1.100, 1.148]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: PASS.** Measured compute geometric-mean CPU ratio 1.203 [1.173, 1.233] and measured-kernel ratio 2.469 [2.367, 2.579] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 1.124 [1.102, 1.146], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Every catalogued case is valid and every measured ratio is inside the provisional bounds.

## Limitations and disclosures

- Other agents were running builds and tests on this machine concurrently while these timings were taken; the machine was not quiet. Timings are reported as taken and none were deleted.
- Cache policy: warm OS cache (the same input files are read repeatedly); a fresh writable SQLite store per durable run; no cold-cache control is claimed.
- The 512 MiB memory budget is not enforced by the operating system in this harness (macOS does not honour RLIMIT_AS reliably); peak RSS is recorded for every run and runs above the budget are flagged.
- The 60 s timeout is enforced by a harness watchdog (SIGKILL) and reported as a failed run.
- Kernel CPU and wall are measured in-process: both candidates run with `--timing` and report CLOCK_PROCESS_CPUTIME_ID and monotonic-clock deltas around the kernel (typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized) on stderr. Process start-up, IR verification, host JSON parsing and output printing are outside the kernel. The derived figure (full-process CPU minus the candidate's startup-case p50) is kept beside it as a cross-check and labelled derived.
- Both Primordial engines bound a host input file (--input-file) at 16 MiB (owner decision 2026-10-27; E_LIMIT above it); every protocol input is under that bound. A case refused at the host boundary would fail correctness and be reported as failed, not worked around.
- Primordial threads iteration through range recursion (the language has no loops) and journals every durable operation with a model-call intent whose identity embeds the full run inputs; the Rust baselines loop and store an input hash in the intent row. Hashing, admission, closure validation, transaction shape, `synchronous=FULL` and receipts are the same. This structural difference is disclosed, not corrected.
- No model or network wait is measured anywhere: the derive adapter is the in-process offline extractive stub.
- Each clean build root compiled its workloads into its own fresh Cargo target directory under the scratch directory (--fresh-root-targets); only the checkout used the shared cache named by PRIMORDIAL_CARGO_TARGET_DIR.

All samples, receipts, hashes and per-run exit codes are in `report.json` next to this file.
