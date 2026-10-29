# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-10-27T04:50:45+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

**No parity claim is made.** Ratios below are candidate/baseline CPU seconds with 95% paired bootstrap intervals (1000 resamples, seed 26026). The roadmap figure of a geometric-mean CPU ratio at most 1.25x and no unexplained per-case ratio above 2x is **provisional and unratified**; this report neither ratifies it nor tests acceptance against it. Every case is listed, including failed ones; failed cases are never aggregated.

## Host and toolchain

- description: `macOS-27.0.1-arm64-arm-64bit`
- cpu: `Apple M4`
- cores: `10`
- memory_bytes: `17179869184`
- os: `ProductName:  macOS; ProductVersion:  27.0.1; BuildVersion:  26A434`
- kernel: `Darwin Mac.home 27.0.0`
- python: `3.11.17 (~/.local/bin/python3.11)`
- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`
- cargo: `cargo 1.99.1 (5f94df478 2026-08-27) (Homebrew)`
- sqlite: `3.53.1`
- Other agents were running concurrently on this host during the whole run (stated limitation).
- Measured with a fresh process per run; CPU and peak RSS from wait4; wall from perf_counter_ns.

## Candidate identities

### Primordial native (`primordial compile`, backend `rust-aot-erased-1`)

- toolchain: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)`; flags at run time: `--json --input-file <file> --fuel 1000000000000 --timing`
- runtime sources SHA-256: `874ea8f0b0eeef56b7e5d469754d72743c3a5c9d3f81f193fef767980076e82c`; path remap: `{"/private/tmp/boundary_r1_repair_1/scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/boundary_r1_repair_1/scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `5eb085cf2f8b4e04054feb009442dcf17d21189974741ac4b1da2b893048df37` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `9296588027dc42955d3d0d735c6d125046e6c5e116dea1447248755e5aaacc0c` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `d0d6879229157479c0fb5070abffd8445e6e80196c9fae6d16524b1bc1690951` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `72696ae49e197c251fc55ce859d4ba2e8c05584a958fb6898ff97a2525ad1d35` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `31653022aae156b819c631aca34aa41475ef494edbce59c2a9e89a3ac6078bed` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c9990c21f79d69e8 -C extra-filename=-a985f19671013340 --out-dir /private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps --extern libc=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-ints | `62b804cf4f79cfe3452ae26452b4e0e1f1de24a91ca45ff01cd307d8ced566e5` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=87bed1da77ba6fd5 -C extra-filename=-8dac4ea10e3be917 --out-dir /private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps --extern libc=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-lists | `e4f7a78892fd4bcbab7495e0522e2cc2e135470b3b9be4ff90853f77e37c6619` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=ca26bc7daeb95109 -C extra-filename=-194a1612c9fd367c --out-dir /private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps --extern libc=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-text | `c9794a406e928b93ce13ffad0ba5289df5b13a8350c95f908d1bdf19bd095915` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=b9463d1198f5b9d7 -C extra-filename=-828685d41efc5b51 --out-dir /private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps --extern libc=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/boundary_r1_repair_1/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |

## Correctness (before timing)

Goldens were computed independently in `goldens.py` from the generated inputs before any candidate ran. Every case, timed or not, was checked for both candidates; durable stores were additionally checked by direct SQLite queries. The Python reference interpreter was run on the smallest timed size of each family and on every non-timed case as supplemental agreement, with a lockfile per workload (`locks/`, hashes in `report.json`) because it mints a new durable run identity only under `--lock`.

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
| ints-startup | primordial | 20 | 0.0029 | 0.0032 | 0.0041 | 6.8 |
| ints-startup | rust | 20 | 0.0014 | 0.0016 | 0.0025 | 1.8 |
| lists-startup | primordial | 20 | 0.0031 | 0.0033 | 0.0043 | 7.2 |
| lists-startup | rust | 20 | 0.0014 | 0.0016 | 0.0025 | 1.9 |
| text-startup | primordial | 20 | 0.0035 | 0.0037 | 0.0047 | 8.0 |
| text-startup | rust | 20 | 0.0015 | 0.0016 | 0.0026 | 1.9 |
| durable-startup | primordial | 20 | 0.0046 | 0.0048 | 0.0067 | 8.5 |
| durable-startup | rust | 20 | 0.0034 | 0.0036 | 0.0055 | 2.8 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0038 | 0.0000000 | 0.0038 | 0.0040 | 20 | 0.0007 | 0.0007 | 0.0007 | 0.0009 | 0.0049 | 0.0052 | 7.2 | 7.3 |
| ints-n1000 | rust | 20 | 0.0015 | 0.0000000 | 0.0015 | 0.0017 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0026 | 0.0030 | 2.0 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0100 | 0.0000000 | 0.0099 | 0.0102 | 20 | 0.0065 | 0.0066 | 0.0065 | 0.0070 | 0.0113 | 0.0116 | 8.8 | 8.9 |
| ints-n10000 | rust | 20 | 0.0017 | 0.0000000 | 0.0017 | 0.0019 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0003 | 0.0029 | 0.0032 | 2.4 | 2.4 |
| ints-n100000 | primordial | 20 | 0.0718 | 0.0000002 | 0.0719 | 0.0723 | 20 | 0.0647 | 0.0653 | 0.0649 | 0.0690 | 0.0736 | 0.0741 | 24.3 | 24.3 |
| ints-n100000 | rust | 20 | 0.0038 | 0.0000000 | 0.0038 | 0.0040 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0024 | 0.0052 | 0.0054 | 8.3 | 8.3 |
| lists-n1000 | primordial | 20 | 0.0050 | 0.0000000 | 0.0050 | 0.0051 | 20 | 0.0018 | 0.0019 | 0.0018 | 0.0019 | 0.0061 | 0.0063 | 7.8 | 7.8 |
| lists-n1000 | rust | 20 | 0.0015 | 0.0000000 | 0.0014 | 0.0016 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0026 | 0.0029 | 2.0 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0209 | 0.0000001 | 0.0208 | 0.0213 | 20 | 0.0173 | 0.0175 | 0.0173 | 0.0177 | 0.0223 | 0.0228 | 10.2 | 10.2 |
| lists-n10000 | rust | 20 | 0.0018 | 0.0000000 | 0.0017 | 0.0021 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0003 | 0.0029 | 0.0032 | 2.5 | 2.5 |
| lists-n100000 | primordial | 20 | 0.1812 | 0.0000022 | 0.1815 | 0.1822 | 20 | 0.1730 | 0.1745 | 0.1735 | 0.1784 | 0.1833 | 0.1843 | 32.5 | 32.6 |
| lists-n100000 | rust | 20 | 0.0042 | 0.0000000 | 0.0042 | 0.0043 | 20 | 0.0005 | 0.0006 | 0.0005 | 0.0027 | 0.0055 | 0.0058 | 8.4 | 8.4 |
| text-n1000 | primordial | 20 | 0.0267 | 0.0000006 | 0.0265 | 0.0272 | 20 | 0.0225 | 0.0228 | 0.0225 | 0.0230 | 0.0279 | 0.0287 | 9.1 | 9.3 |
| text-n1000 | rust | 20 | 0.0020 | 0.0000000 | 0.0020 | 0.0023 | 20 | 0.0002 | 0.0003 | 0.0002 | 0.0005 | 0.0032 | 0.0035 | 2.4 | 2.4 |
| text-n10000 | primordial | 20 | 0.2332 | 0.0000021 | 0.2329 | 0.2362 | 20 | 0.2251 | 0.2284 | 0.2257 | 0.2294 | 0.2349 | 0.2385 | 14.0 | 14.2 |
| text-n10000 | rust | 20 | 0.0061 | 0.0000000 | 0.0062 | 0.0063 | 20 | 0.0022 | 0.0022 | 0.0022 | 0.0047 | 0.0075 | 0.0077 | 4.9 | 5.0 |
| text-n100000 | primordial | 20 | 2.2833 | 0.0003627 | 2.2774 | 2.3096 | 20 | 2.2335 | 2.2657 | 2.2403 | 2.2739 | 2.2862 | 2.3281 | 62.3 | 62.5 |
| text-n100000 | rust | 20 | 0.0444 | 0.0000001 | 0.0443 | 0.0451 | 20 | 0.0213 | 0.0217 | 0.0213 | 0.0429 | 0.0461 | 0.0466 | 35.9 | 36.0 |
| durable-n10 | primordial | 20 | 0.0190 | 0.0000002 | 0.0190 | 0.0196 | 20 | 0.0138 | 0.0142 | 0.0165 | 0.0143 | 0.0238 | 0.0248 | 9.2 | 9.4 |
| durable-n10 | rust | 20 | 0.0156 | 0.0000002 | 0.0156 | 0.0162 | 20 | 0.0118 | 0.0124 | 0.0142 | 0.0123 | 0.0201 | 0.0213 | 3.4 | 3.4 |
| durable-n100 | primordial | 20 | 0.2635 | 0.0000079 | 0.2631 | 0.2665 | 20 | 0.2561 | 0.2592 | 0.2911 | 0.2585 | 0.3007 | 0.3094 | 15.6 | 15.8 |
| durable-n100 | rust | 20 | 0.1319 | 0.0000065 | 0.1311 | 0.1356 | 20 | 0.1266 | 0.1312 | 0.1546 | 0.1277 | 0.1613 | 0.1676 | 4.2 | 4.3 |
| durable-n1000 | primordial | 20 | 14.5013 | 0.0033199 | 14.5070 | 14.5988 | 20 | 14.4803 | 14.5722 | 16.1279 | 14.5023 | 16.1580 | 18.0641 | 27.9 | 29.2 |
| durable-n1000 | rust | 20 | 1.3503 | 0.0003763 | 1.3487 | 1.3851 | 20 | 1.3399 | 1.3764 | 1.7852 | 1.3453 | 1.7968 | 3.1845 | 9.1 | 9.2 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 2.508 [2.413, 2.615] | provisional meaningful difference | 152.258 [132.275, 176.474] | 160.396 [147.640, 172.787] | 1.883 [1.807, 1.958] | 3.688 [3.675, 3.700] | yes |
| ints-n10000 | 5.808 [5.623, 6.003] | provisional meaningful difference | 199.153 [192.334, 205.844] | 200.240 [193.705, 207.856] | 3.927 [3.812, 4.041] | 3.634 [3.626, 3.643] | yes |
| ints-n100000 | 18.683 [18.468, 18.909] | provisional meaningful difference | 210.296 [206.115, 213.648] | 209.315 [203.376, 214.094] | 14.262 [14.050, 14.504] | 2.913 [2.910, 2.916] | yes |
| lists-n1000 | 3.437 [3.315, 3.577] | provisional meaningful difference | 203.397 [189.236, 218.473] | 212.304 [203.278, 221.847] | 2.422 [2.359, 2.491] | 3.919 [3.908, 3.931] | yes |
| lists-n10000 | 11.792 [11.319, 12.278] | provisional meaningful difference | 279.225 [265.271, 291.777] | 279.330 [260.419, 295.980] | 7.591 [7.349, 7.848] | 4.160 [4.153, 4.168] | yes |
| lists-n100000 | 43.445 [42.916, 44.035] | provisional meaningful difference | 322.242 [316.097, 328.328] | 321.747 [313.673, 329.279] | 33.260 [32.658, 33.917] | 3.881 [3.877, 3.884] | yes |
| text-n1000 | 13.361 [12.964, 13.784] | provisional meaningful difference | 98.268 [95.765, 100.663] | 99.002 [96.247, 101.771] | 8.907 [8.580, 9.264] | 3.815 [3.794, 3.836] | yes |
| text-n10000 | 38.047 [37.727, 38.386] | provisional meaningful difference | 103.082 [102.471, 103.671] | 103.221 [102.460, 103.903] | 31.417 [31.145, 31.700] | 2.851 [2.841, 2.862] | yes |
| text-n100000 | 51.432 [51.185, 51.708] | provisional meaningful difference | 105.435 [104.731, 106.121] | 105.489 [104.750, 106.210] | 49.702 [49.423, 50.017] | 1.735 [1.733, 1.736] | yes |
| durable-n10 | 1.219 [1.206, 1.231] | provisional meaningful difference | 1.164 [1.152, 1.176] | 1.163 [1.143, 1.184] | 1.184 [1.166, 1.203] | 2.754 [2.737, 2.772] | no |
| durable-n100 | 1.997 [1.979, 2.016] | provisional meaningful difference | 2.009 [1.990, 2.028] | 1.883 [1.865, 1.903] | 1.864 [1.846, 1.883] | 3.687 [3.673, 3.702] | no |
| durable-n1000 | 10.740 [10.673, 10.807] | provisional meaningful difference | 10.789 [10.722, 10.858] | 7.453 [6.552, 8.588] | 7.429 [6.534, 8.554] | 3.056 [3.025, 3.087] | yes |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **13.243 [13.120, 13.367]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **2.968 [2.954, 2.983]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **170.943 [167.676, 174.595]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **2.933 [2.919, 2.948]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: FAIL.** Measured compute geometric-mean CPU ratio 13.243 [13.120, 13.367] and measured-kernel ratio 170.943 [167.676, 174.595] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 2.968 [2.954, 2.983], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Reasons:

- compute geometric-mean CPU ratio 13.243 is above the provisional 1.25x
- valid compute case(s) above the 2x per-case bound: ints-n1000 2.51x, ints-n10000 5.81x, ints-n100000 18.68x, lists-n1000 3.44x, lists-n10000 11.79x, lists-n100000 43.44x, text-n1000 13.36x, text-n10000 38.05x, text-n100000 51.43x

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
