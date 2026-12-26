# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-12-26T06:45:26+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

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

### Primordial native (`primordial compile`, backend `rust-aot-typed-1`)

- toolchain: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)`; flags at run time: `--json --input-file <file> --fuel 1000000000000 --lock locks/<family>.lock --timing`
- runtime sources SHA-256: `7887e59faa963b90d039aa9a3fca596789e0b7c76eb7990e91ce6f63bceab782`; path remap: `{"/private/tmp/primordial_v13_bench/protocol-scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/primordial_v13_bench/protocol-scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `597dcdf35e83f34c2ed163a90eeff0778320ca0dda0c8fe51506ba28141b562f` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `95873f7b8ca8cacb3cd89ff158f942d2ab4435cd1075a568fff029b1ac0634b4` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `c9baf0f11902faaa056f0ed77d756271044107de3cd3343bdcee251baf095bff` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `9561deb5d2f089facdf7a0ee9a79fdfb9d6a57525d56ed5146780fded38c2f57` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `31653022aae156b819c631aca34aa41475ef494edbce59c2a9e89a3ac6078bed` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c9990c21f79d69e8 -C extra-filename=-a985f19671013340 --out-dir /private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-ints | `62b804cf4f79cfe3452ae26452b4e0e1f1de24a91ca45ff01cd307d8ced566e5` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=87bed1da77ba6fd5 -C extra-filename=-8dac4ea10e3be917 --out-dir /private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-lists | `e4f7a78892fd4bcbab7495e0522e2cc2e135470b3b9be4ff90853f77e37c6619` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=ca26bc7daeb95109 -C extra-filename=-194a1612c9fd367c --out-dir /private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-text | `c9794a406e928b93ce13ffad0ba5289df5b13a8350c95f908d1bdf19bd095915` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=b9463d1198f5b9d7 -C extra-filename=-828685d41efc5b51 --out-dir /private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/primordial_v13_bench/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |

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
| ints-startup | primordial | 20 | 0.0014 | 0.0015 | 0.0025 | 2.6 |
| ints-startup | rust | 20 | 0.0012 | 0.0012 | 0.0022 | 1.9 |
| lists-startup | primordial | 20 | 0.0014 | 0.0015 | 0.0025 | 2.6 |
| lists-startup | rust | 20 | 0.0012 | 0.0012 | 0.0022 | 1.9 |
| text-startup | primordial | 20 | 0.0014 | 0.0015 | 0.0025 | 2.7 |
| text-startup | rust | 20 | 0.0012 | 0.0012 | 0.0022 | 1.9 |
| durable-startup | primordial | 20 | 0.0031 | 0.0033 | 0.0048 | 4.8 |
| durable-startup | rust | 20 | 0.0030 | 0.0031 | 0.0049 | 2.7 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0015 | 0.0000000 | 0.0015 | 0.0015 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0025 | 0.0026 | 2.7 | 2.7 |
| ints-n1000 | rust | 20 | 0.0012 | 0.0000000 | 0.0012 | 0.0013 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0023 | 0.0024 | 2.0 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0018 | 0.0000000 | 0.0017 | 0.0020 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0003 | 0.0028 | 0.0037 | 3.2 | 3.2 |
| ints-n10000 | rust | 20 | 0.0016 | 0.0000003 | 0.0014 | 0.0023 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0002 | 0.0025 | 0.0043 | 2.4 | 2.4 |
| ints-n100000 | primordial | 20 | 0.0045 | 0.0000000 | 0.0045 | 0.0045 | 20 | 0.0009 | 0.0009 | 0.0009 | 0.0030 | 0.0056 | 0.0058 | 9.1 | 9.1 |
| ints-n100000 | rust | 20 | 0.0035 | 0.0000000 | 0.0035 | 0.0035 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0023 | 0.0046 | 0.0047 | 8.4 | 8.4 |
| lists-n1000 | primordial | 20 | 0.0015 | 0.0000000 | 0.0015 | 0.0015 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0025 | 0.0026 | 2.7 | 2.7 |
| lists-n1000 | rust | 20 | 0.0012 | 0.0000000 | 0.0012 | 0.0013 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0022 | 0.0023 | 2.0 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0018 | 0.0000000 | 0.0018 | 0.0019 | 20 | 0.0002 | 0.0002 | 0.0002 | 0.0004 | 0.0029 | 0.0030 | 3.3 | 3.4 |
| lists-n10000 | rust | 20 | 0.0014 | 0.0000000 | 0.0014 | 0.0015 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0002 | 0.0025 | 0.0026 | 2.5 | 2.5 |
| lists-n100000 | primordial | 20 | 0.0050 | 0.0000000 | 0.0050 | 0.0051 | 20 | 0.0014 | 0.0015 | 0.0014 | 0.0036 | 0.0061 | 0.0063 | 9.1 | 9.1 |
| lists-n100000 | rust | 20 | 0.0037 | 0.0000000 | 0.0036 | 0.0037 | 20 | 0.0005 | 0.0005 | 0.0005 | 0.0025 | 0.0048 | 0.0050 | 8.4 | 8.4 |
| text-n1000 | primordial | 20 | 0.0021 | 0.0000000 | 0.0021 | 0.0021 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0006 | 0.0032 | 0.0033 | 3.1 | 3.2 |
| text-n1000 | rust | 20 | 0.0017 | 0.0000000 | 0.0017 | 0.0018 | 20 | 0.0002 | 0.0003 | 0.0002 | 0.0005 | 0.0028 | 0.0028 | 2.4 | 2.4 |
| text-n10000 | primordial | 20 | 0.0070 | 0.0000000 | 0.0070 | 0.0071 | 20 | 0.0031 | 0.0031 | 0.0031 | 0.0055 | 0.0081 | 0.0083 | 6.1 | 6.1 |
| text-n10000 | rust | 20 | 0.0056 | 0.0000000 | 0.0057 | 0.0057 | 20 | 0.0022 | 0.0022 | 0.0022 | 0.0045 | 0.0068 | 0.0069 | 5.0 | 5.0 |
| text-n100000 | primordial | 20 | 0.0547 | 0.0000002 | 0.0547 | 0.0558 | 20 | 0.0302 | 0.0305 | 0.0302 | 0.0532 | 0.0561 | 0.0574 | 34.4 | 34.4 |
| text-n100000 | rust | 20 | 0.0418 | 0.0000002 | 0.0418 | 0.0424 | 20 | 0.0193 | 0.0196 | 0.0193 | 0.0407 | 0.0433 | 0.0439 | 36.1 | 36.2 |
| durable-n10 | primordial | 20 | 0.0146 | 0.0000004 | 0.0143 | 0.0157 | 20 | 0.0110 | 0.0120 | 0.0135 | 0.0112 | 0.0188 | 0.0206 | 5.4 | 5.5 |
| durable-n10 | rust | 20 | 0.0146 | 0.0000003 | 0.0144 | 0.0158 | 20 | 0.0113 | 0.0126 | 0.0134 | 0.0114 | 0.0187 | 0.0199 | 3.4 | 3.4 |
| durable-n100 | primordial | 20 | 0.1352 | 0.0000172 | 0.1336 | 0.1416 | 20 | 0.1288 | 0.1366 | 0.1681 | 0.1305 | 0.1753 | 0.1906 | 12.0 | 12.1 |
| durable-n100 | rust | 20 | 0.1310 | 0.0000258 | 0.1303 | 0.1381 | 20 | 0.1267 | 0.1341 | 0.1586 | 0.1273 | 0.1647 | 0.1811 | 4.3 | 4.4 |
| durable-n1000 | primordial | 20 | 1.7739 | 0.0021546 | 1.7656 | 1.8313 | 20 | 1.7497 | 1.8140 | 3.9821 | 1.7626 | 4.0000 | 5.1544 | 20.5 | 22.1 |
| durable-n1000 | rust | 20 | 1.3249 | 0.0057530 | 1.2998 | 1.5029 | 20 | 1.2914 | 1.4948 | 2.6107 | 1.2969 | 2.6213 | 4.1273 | 9.3 | 9.4 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 1.181 [1.159, 1.203] | provisional meaningful difference | 2.626 [2.379, 2.962] | 2.993 [2.870, 3.100] | 1.094 [1.068, 1.122] | 1.373 [1.372, 1.373] | no |
| ints-n10000 | 1.130 [0.989, 1.239] | inconclusive | 2.723 [2.570, 2.851] | 2.786 [2.621, 2.932] | 1.021 [0.888, 1.140] | 1.333 [1.333, 1.333] | no |
| ints-n100000 | 1.285 [1.279, 1.291] | provisional meaningful difference | 2.926 [2.897, 2.952] | 2.922 [2.892, 2.947] | 1.210 [1.197, 1.222] | 1.088 [1.088, 1.088] | no |
| lists-n1000 | 1.203 [1.190, 1.215] | provisional meaningful difference | 2.260 [2.055, 2.481] | 2.522 [2.432, 2.612] | 1.116 [1.101, 1.131] | 1.375 [1.373, 1.378] | no |
| lists-n10000 | 1.266 [1.252, 1.281] | provisional meaningful difference | 2.786 [2.736, 2.834] | 2.822 [2.771, 2.874] | 1.145 [1.123, 1.167] | 1.344 [1.343, 1.346] | no |
| lists-n100000 | 1.369 [1.358, 1.381] | provisional meaningful difference | 2.773 [2.741, 2.808] | 2.768 [2.735, 2.802] | 1.272 [1.257, 1.287] | 1.085 [1.085, 1.086] | no |
| text-n1000 | 1.215 [1.204, 1.226] | provisional meaningful difference | 1.348 [1.334, 1.365] | 1.351 [1.338, 1.366] | 1.149 [1.134, 1.165] | 1.309 [1.304, 1.315] | no |
| text-n10000 | 1.242 [1.235, 1.249] | provisional meaningful difference | 1.412 [1.401, 1.424] | 1.411 [1.400, 1.423] | 1.196 [1.189, 1.204] | 1.229 [1.225, 1.234] | no |
| text-n100000 | 1.309 [1.302, 1.316] | provisional meaningful difference | 1.565 [1.555, 1.573] | 1.565 [1.555, 1.573] | 1.300 [1.292, 1.307] | 0.954 [0.953, 0.955] | no |
| durable-n10 | 0.995 [0.968, 1.022] | inconclusive | 0.974 [0.942, 1.006] | 1.026 [0.987, 1.071] | 1.026 [0.997, 1.059] | 1.610 [1.601, 1.619] | no |
| durable-n100 | 1.032 [1.019, 1.044] | inconclusive | 1.026 [1.013, 1.038] | 1.070 [1.045, 1.096] | 1.072 [1.048, 1.097] | 2.764 [2.750, 2.777] | no |
| durable-n1000 | 1.339 [1.300, 1.375] | provisional meaningful difference | 1.335 [1.296, 1.372] | 1.353 [1.105, 1.641] | 1.358 [1.110, 1.645] | 2.228 [2.205, 2.261] | no |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **1.243 [1.222, 1.256]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **1.112 [1.097, 1.126]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **2.175 [2.137, 2.214]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **1.101 [1.085, 1.117]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: FAIL.** Measured compute geometric-mean CPU ratio 1.243 [1.222, 1.256] and measured-kernel ratio 2.175 [2.137, 2.214] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 1.112 [1.097, 1.126], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Reasons:

- the 95% interval of the compute geometric mean reaches 1.256, above the provisional 1.25x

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
