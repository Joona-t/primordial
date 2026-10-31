# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-10-31T06:30:19+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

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

- toolchain: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)`; flags at run time: `--json --input-file <file> --fuel 1000000000000 --lock locks/<family>.lock --timing`
- runtime sources SHA-256: `5f69e2e484406403f31a09b01c412e7d9c92d7ff726e730f3f9da1fd8e325159`; path remap: `{"/private/tmp/arena_r1/protocol-scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/arena_r1/protocol-scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `e221e483bdab75f08ac5b27434fcc5093b1bb89e5dda890f934229af1a9796d4` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `15c7c8ddabdd10e87bdfff34fd889f1bdb01a77b49e981a9917ee4f9cea66d0c` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `9a9fd2e389d865d4387196f885ae72cbee1b8449d18ac65b806ee682c26f6b02` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `be37006d94d4b956ee68cbd2b8f876879db65858aa4a22c60f5ca2e5ac1203f1` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `31653022aae156b819c631aca34aa41475ef494edbce59c2a9e89a3ac6078bed` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c9990c21f79d69e8 -C extra-filename=-a985f19671013340 --out-dir /private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-ints | `62b804cf4f79cfe3452ae26452b4e0e1f1de24a91ca45ff01cd307d8ced566e5` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=87bed1da77ba6fd5 -C extra-filename=-8dac4ea10e3be917 --out-dir /private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-lists | `e4f7a78892fd4bcbab7495e0522e2cc2e135470b3b9be4ff90853f77e37c6619` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=ca26bc7daeb95109 -C extra-filename=-194a1612c9fd367c --out-dir /private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-text | `c9794a406e928b93ce13ffad0ba5289df5b13a8350c95f908d1bdf19bd095915` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=b9463d1198f5b9d7 -C extra-filename=-828685d41efc5b51 --out-dir /private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/arena_r1/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |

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
| ints-startup | primordial | 20 | 0.0030 | 0.0031 | 0.0042 | 7.0 |
| ints-startup | rust | 20 | 0.0015 | 0.0016 | 0.0026 | 1.8 |
| lists-startup | primordial | 20 | 0.0031 | 0.0033 | 0.0043 | 7.2 |
| lists-startup | rust | 20 | 0.0014 | 0.0015 | 0.0026 | 1.9 |
| text-startup | primordial | 20 | 0.0036 | 0.0038 | 0.0049 | 8.1 |
| text-startup | rust | 20 | 0.0015 | 0.0017 | 0.0027 | 1.9 |
| durable-startup | primordial | 20 | 0.0045 | 0.0046 | 0.0066 | 8.5 |
| durable-startup | rust | 20 | 0.0032 | 0.0035 | 0.0057 | 2.7 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0032 | 0.0000000 | 0.0032 | 0.0034 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0002 | 0.0044 | 0.0046 | 7.1 | 7.1 |
| ints-n1000 | rust | 20 | 0.0015 | 0.0000000 | 0.0015 | 0.0016 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0026 | 0.0028 | 2.0 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0041 | 0.0000000 | 0.0041 | 0.0042 | 20 | 0.0008 | 0.0008 | 0.0008 | 0.0011 | 0.0054 | 0.0056 | 7.8 | 7.9 |
| ints-n10000 | rust | 20 | 0.0017 | 0.0000000 | 0.0017 | 0.0018 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0002 | 0.0029 | 0.0031 | 2.4 | 2.4 |
| ints-n100000 | primordial | 20 | 0.0144 | 0.0000000 | 0.0144 | 0.0147 | 20 | 0.0081 | 0.0084 | 0.0081 | 0.0114 | 0.0159 | 0.0163 | 16.5 | 16.6 |
| ints-n100000 | rust | 20 | 0.0038 | 0.0000000 | 0.0038 | 0.0039 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0023 | 0.0051 | 0.0054 | 8.3 | 8.3 |
| lists-n1000 | primordial | 20 | 0.0035 | 0.0000000 | 0.0035 | 0.0036 | 20 | 0.0002 | 0.0003 | 0.0002 | 0.0004 | 0.0047 | 0.0049 | 7.6 | 7.7 |
| lists-n1000 | rust | 20 | 0.0015 | 0.0000000 | 0.0015 | 0.0016 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0026 | 0.0029 | 2.0 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0058 | 0.0000000 | 0.0058 | 0.0060 | 20 | 0.0022 | 0.0023 | 0.0022 | 0.0027 | 0.0072 | 0.0074 | 9.2 | 9.3 |
| lists-n10000 | rust | 20 | 0.0017 | 0.0000000 | 0.0017 | 0.0019 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0003 | 0.0030 | 0.0032 | 2.5 | 2.5 |
| lists-n100000 | primordial | 20 | 0.0291 | 0.0000000 | 0.0291 | 0.0294 | 20 | 0.0225 | 0.0228 | 0.0226 | 0.0260 | 0.0306 | 0.0310 | 21.7 | 21.8 |
| lists-n100000 | rust | 20 | 0.0041 | 0.0000000 | 0.0040 | 0.0042 | 20 | 0.0005 | 0.0005 | 0.0005 | 0.0026 | 0.0054 | 0.0056 | 8.4 | 8.4 |
| text-n1000 | primordial | 20 | 0.0079 | 0.0000000 | 0.0079 | 0.0080 | 20 | 0.0038 | 0.0039 | 0.0038 | 0.0043 | 0.0092 | 0.0094 | 8.7 | 8.8 |
| text-n1000 | rust | 20 | 0.0020 | 0.0000000 | 0.0020 | 0.0022 | 20 | 0.0002 | 0.0003 | 0.0002 | 0.0005 | 0.0033 | 0.0035 | 2.4 | 2.4 |
| text-n10000 | primordial | 20 | 0.0461 | 0.0000001 | 0.0460 | 0.0465 | 20 | 0.0383 | 0.0387 | 0.0383 | 0.0424 | 0.0476 | 0.0483 | 12.2 | 12.3 |
| text-n10000 | rust | 20 | 0.0062 | 0.0000000 | 0.0062 | 0.0063 | 20 | 0.0022 | 0.0023 | 0.0022 | 0.0047 | 0.0075 | 0.0078 | 5.0 | 5.0 |
| text-n100000 | primordial | 20 | 0.4169 | 0.0000036 | 0.4165 | 0.4198 | 20 | 0.3727 | 0.3759 | 0.3728 | 0.4129 | 0.4184 | 0.4221 | 46.8 | 46.9 |
| text-n100000 | rust | 20 | 0.0457 | 0.0000002 | 0.0456 | 0.0460 | 20 | 0.0216 | 0.0219 | 0.0216 | 0.0441 | 0.0473 | 0.0478 | 36.0 | 36.0 |
| durable-n10 | primordial | 20 | 0.0173 | 0.0000001 | 0.0174 | 0.0176 | 20 | 0.0123 | 0.0126 | 0.0152 | 0.0128 | 0.0224 | 0.0229 | 9.3 | 9.4 |
| durable-n10 | rust | 20 | 0.0159 | 0.0000002 | 0.0159 | 0.0163 | 20 | 0.0124 | 0.0128 | 0.0145 | 0.0127 | 0.0204 | 0.0209 | 3.3 | 3.4 |
| durable-n100 | primordial | 20 | 0.2118 | 0.0000446 | 0.2120 | 0.2219 | 20 | 0.2054 | 0.2151 | 0.2409 | 0.2075 | 0.2498 | 0.2645 | 15.6 | 15.7 |
| durable-n100 | rust | 20 | 0.1391 | 0.0000191 | 0.1381 | 0.1462 | 20 | 0.1338 | 0.1420 | 0.1616 | 0.1348 | 0.1685 | 0.1819 | 4.3 | 4.4 |
| durable-n1000 | primordial | 20 | 10.0457 | 0.0035378 | 10.0362 | 10.1592 | 20 | 10.0150 | 10.1376 | 13.7594 | 10.0316 | 13.7831 | 15.5080 | 24.3 | 24.9 |
| durable-n1000 | rust | 20 | 1.4060 | 0.0009782 | 1.3983 | 1.4462 | 20 | 1.3896 | 1.4374 | 3.3323 | 1.3951 | 3.3435 | 3.9541 | 9.2 | 9.3 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 2.103 [2.050, 2.150] | provisional meaningful difference | 21.756 [19.141, 24.583] | 21.381 [20.711, 22.135] | 1.668 [1.632, 1.698] | 3.622 [3.618, 3.626] | yes |
| ints-n10000 | 2.452 [2.388, 2.517] | provisional meaningful difference | 24.652 [23.934, 25.479] | 24.909 [24.409, 25.520] | 1.881 [1.831, 1.930] | 3.236 [3.231, 3.241] | yes |
| ints-n100000 | 3.804 [3.767, 3.840] | provisional meaningful difference | 26.906 [26.608, 27.192] | 26.836 [26.525, 27.125] | 3.096 [3.043, 3.145] | 1.981 [1.979, 1.982] | yes |
| lists-n1000 | 2.297 [2.242, 2.352] | provisional meaningful difference | 25.462 [23.484, 27.495] | 27.221 [26.196, 28.216] | 1.784 [1.734, 1.836] | 3.830 [3.820, 3.839] | yes |
| lists-n10000 | 3.358 [3.271, 3.448] | provisional meaningful difference | 37.118 [36.296, 38.061] | 37.145 [36.438, 37.947] | 2.452 [2.396, 2.521] | 3.757 [3.746, 3.768] | yes |
| lists-n100000 | 7.149 [7.078, 7.212] | provisional meaningful difference | 42.333 [42.071, 42.596] | 42.303 [41.989, 42.590] | 5.678 [5.619, 5.734] | 2.594 [2.591, 2.596] | yes |
| text-n1000 | 3.881 [3.796, 3.966] | provisional meaningful difference | 16.438 [16.127, 16.747] | 16.452 [16.137, 16.767] | 2.828 [2.773, 2.892] | 3.679 [3.672, 3.686] | yes |
| text-n10000 | 7.457 [7.395, 7.521] | provisional meaningful difference | 17.164 [17.064, 17.257] | 17.161 [17.058, 17.258] | 6.341 [6.268, 6.411] | 2.450 [2.444, 2.457] | yes |
| text-n100000 | 9.122 [9.084, 9.157] | provisional meaningful difference | 17.241 [17.149, 17.328] | 17.242 [17.149, 17.330] | 8.842 [8.809, 8.874] | 1.300 [1.299, 1.301] | yes |
| durable-n10 | 1.093 [1.080, 1.105] | provisional meaningful difference | 0.997 [0.984, 1.010] | 1.043 [1.028, 1.057] | 1.102 [1.089, 1.114] | 2.785 [2.764, 2.804] | no |
| durable-n100 | 1.523 [1.500, 1.544] | provisional meaningful difference | 1.521 [1.499, 1.544] | 1.498 [1.451, 1.565] | 1.492 [1.447, 1.556] | 3.639 [3.625, 3.653] | no |
| durable-n1000 | 7.145 [7.074, 7.210] | provisional meaningful difference | 7.175 [7.104, 7.240] | 4.429 [3.934, 5.029] | 4.418 [3.928, 5.012] | 2.648 [2.637, 2.660] | yes |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **4.038 [4.012, 4.064]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **2.282 [2.267, 2.298]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **24.164 [23.761, 24.592]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **2.216 [2.201, 2.233]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: FAIL.** Measured compute geometric-mean CPU ratio 4.038 [4.012, 4.064] and measured-kernel ratio 24.164 [23.761, 24.592] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 2.282 [2.267, 2.298], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Reasons:

- compute geometric-mean CPU ratio 4.038 is above the provisional 1.25x
- valid compute case(s) above the 2x per-case bound: ints-n1000 2.10x, ints-n10000 2.45x, ints-n100000 3.80x, lists-n1000 2.30x, lists-n10000 3.36x, lists-n100000 7.15x, text-n1000 3.88x, text-n10000 7.46x, text-n100000 9.12x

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
