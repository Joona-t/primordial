# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-11-05T15:03:37+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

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
- runtime sources SHA-256: `23766eebb11b2045f325e110f751c940ba43224ee8dc13dcf24bc7072d1ce79f`; path remap: `{"/private/tmp/attempt-2/protocol-scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/attempt-2/protocol-scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `80d7d00dc9b438c8a562e60c0e26b343dc18ca0fe3ca22d0af268edd17ab9281` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `d3822e64e36df9b1050f8cba5a6d289dd3a80751c6499655d366f8af5f03f9c2` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `0d8c4d550f6413fe1611725708bb5859a3768a61ab1b0b29c5f2357c921eed7e` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `e549a714fed2cc89143045736e07a00c8c6b3bce321b8100a3c46140ab75aedf` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `31653022aae156b819c631aca34aa41475ef494edbce59c2a9e89a3ac6078bed` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c9990c21f79d69e8 -C extra-filename=-a985f19671013340 --out-dir /private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-ints | `62b804cf4f79cfe3452ae26452b4e0e1f1de24a91ca45ff01cd307d8ced566e5` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=87bed1da77ba6fd5 -C extra-filename=-8dac4ea10e3be917 --out-dir /private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-lists | `e4f7a78892fd4bcbab7495e0522e2cc2e135470b3b9be4ff90853f77e37c6619` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=ca26bc7daeb95109 -C extra-filename=-194a1612c9fd367c --out-dir /private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-text | `c9794a406e928b93ce13ffad0ba5289df5b13a8350c95f908d1bdf19bd095915` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=b9463d1198f5b9d7 -C extra-filename=-828685d41efc5b51 --out-dir /private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/attempt-2/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |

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
| ints-startup | primordial | 20 | 0.0025 | 0.0026 | 0.0035 | 6.9 |
| ints-startup | rust | 20 | 0.0013 | 0.0013 | 0.0022 | 1.8 |
| lists-startup | primordial | 20 | 0.0029 | 0.0032 | 0.0040 | 7.3 |
| lists-startup | rust | 20 | 0.0013 | 0.0016 | 0.0023 | 1.9 |
| text-startup | primordial | 20 | 0.0030 | 0.0031 | 0.0041 | 8.0 |
| text-startup | rust | 20 | 0.0012 | 0.0013 | 0.0022 | 1.9 |
| durable-startup | primordial | 20 | 0.0041 | 0.0043 | 0.0058 | 8.6 |
| durable-startup | rust | 20 | 0.0032 | 0.0033 | 0.0050 | 2.8 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0026 | 0.0000000 | 0.0026 | 0.0027 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0002 | 0.0037 | 0.0039 | 7.0 | 7.1 |
| ints-n1000 | rust | 20 | 0.0013 | 0.0000000 | 0.0013 | 0.0014 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0023 | 0.0025 | 2.0 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0035 | 0.0000000 | 0.0035 | 0.0036 | 20 | 0.0008 | 0.0008 | 0.0008 | 0.0011 | 0.0046 | 0.0047 | 7.8 | 7.9 |
| ints-n10000 | rust | 20 | 0.0015 | 0.0000000 | 0.0015 | 0.0015 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0002 | 0.0025 | 0.0026 | 2.4 | 2.4 |
| ints-n100000 | primordial | 20 | 0.0136 | 0.0000001 | 0.0136 | 0.0140 | 20 | 0.0079 | 0.0083 | 0.0079 | 0.0111 | 0.0148 | 0.0151 | 16.5 | 16.6 |
| ints-n100000 | rust | 20 | 0.0034 | 0.0000000 | 0.0034 | 0.0035 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0021 | 0.0045 | 0.0046 | 8.3 | 8.3 |
| lists-n1000 | primordial | 20 | 0.0029 | 0.0000000 | 0.0029 | 0.0030 | 20 | 0.0002 | 0.0002 | 0.0002 | 0.0000 | 0.0039 | 0.0041 | 7.7 | 7.7 |
| lists-n1000 | rust | 20 | 0.0013 | 0.0000000 | 0.0013 | 0.0014 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0023 | 0.0024 | 2.0 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0051 | 0.0000000 | 0.0051 | 0.0052 | 20 | 0.0021 | 0.0022 | 0.0021 | 0.0023 | 0.0062 | 0.0063 | 9.3 | 9.3 |
| lists-n10000 | rust | 20 | 0.0015 | 0.0000000 | 0.0015 | 0.0016 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0001 | 0.0025 | 0.0027 | 2.5 | 2.5 |
| lists-n100000 | primordial | 20 | 0.0277 | 0.0000001 | 0.0276 | 0.0279 | 20 | 0.0218 | 0.0221 | 0.0218 | 0.0248 | 0.0289 | 0.0291 | 21.7 | 21.8 |
| lists-n100000 | rust | 20 | 0.0036 | 0.0000000 | 0.0036 | 0.0037 | 20 | 0.0005 | 0.0005 | 0.0005 | 0.0023 | 0.0047 | 0.0049 | 8.4 | 8.4 |
| text-n1000 | primordial | 20 | 0.0070 | 0.0000000 | 0.0070 | 0.0071 | 20 | 0.0036 | 0.0037 | 0.0036 | 0.0040 | 0.0081 | 0.0082 | 8.8 | 9.0 |
| text-n1000 | rust | 20 | 0.0017 | 0.0000000 | 0.0018 | 0.0018 | 20 | 0.0002 | 0.0002 | 0.0002 | 0.0005 | 0.0027 | 0.0029 | 2.4 | 2.4 |
| text-n10000 | primordial | 20 | 0.0436 | 0.0000001 | 0.0435 | 0.0442 | 20 | 0.0367 | 0.0373 | 0.0367 | 0.0405 | 0.0447 | 0.0453 | 12.2 | 12.4 |
| text-n10000 | rust | 20 | 0.0054 | 0.0000000 | 0.0054 | 0.0054 | 20 | 0.0020 | 0.0020 | 0.0020 | 0.0041 | 0.0064 | 0.0066 | 5.0 | 5.0 |
| text-n100000 | primordial | 20 | 0.4037 | 0.0000090 | 0.4035 | 0.4069 | 20 | 0.3639 | 0.3669 | 0.3639 | 0.4005 | 0.4052 | 0.4085 | 46.8 | 47.0 |
| text-n100000 | rust | 20 | 0.0419 | 0.0000003 | 0.0417 | 0.0429 | 20 | 0.0201 | 0.0205 | 0.0201 | 0.0405 | 0.0431 | 0.0445 | 36.0 | 36.0 |
| durable-n10 | primordial | 20 | 0.0160 | 0.0000002 | 0.0160 | 0.0167 | 20 | 0.0116 | 0.0123 | 0.0142 | 0.0118 | 0.0205 | 0.0283 | 9.3 | 9.3 |
| durable-n10 | rust | 20 | 0.0143 | 0.0000002 | 0.0142 | 0.0149 | 20 | 0.0110 | 0.0119 | 0.0129 | 0.0110 | 0.0181 | 0.0215 | 3.4 | 3.4 |
| durable-n100 | primordial | 20 | 0.1907 | 0.0000157 | 0.1896 | 0.1971 | 20 | 0.1836 | 0.1911 | 0.2488 | 0.1855 | 0.2572 | 1.7102 | 15.7 | 15.8 |
| durable-n100 | rust | 20 | 0.1277 | 0.0000112 | 0.1269 | 0.1326 | 20 | 0.1229 | 0.1288 | 0.1873 | 0.1237 | 0.1939 | 0.3847 | 4.3 | 4.4 |
| durable-n1000 | primordial | 20 | 8.5824 | 0.0011792 | 8.5715 | 8.6487 | 20 | 8.5529 | 8.6303 | 12.0517 | 8.5674 | 12.0729 | 13.6882 | 24.6 | 24.7 |
| durable-n1000 | rust | 20 | 1.3036 | 0.0010464 | 1.3067 | 1.3522 | 20 | 1.2987 | 1.3439 | 2.5530 | 1.3035 | 2.5639 | 3.7618 | 9.2 | 9.3 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 2.017 [1.984, 2.053] | provisional meaningful difference | 15.264 [14.088, 16.947] | 22.415 [21.907, 23.012] | 1.591 [1.557, 1.626] | 3.602 [3.593, 3.610] | yes |
| ints-n10000 | 2.407 [2.370, 2.442] | provisional meaningful difference | 24.820 [24.079, 25.535] | 25.819 [25.184, 26.499] | 1.888 [1.851, 1.926] | 3.223 [3.214, 3.232] | yes |
| ints-n100000 | 4.008 [3.971, 4.043] | provisional meaningful difference | 28.079 [27.583, 28.634] | 27.977 [27.496, 28.504] | 3.311 [3.276, 3.348] | 1.980 [1.977, 1.982] | yes |
| lists-n1000 | 2.230 [2.195, 2.267] | provisional meaningful difference | 21.633 [20.597, 22.662] | 26.842 [25.004, 28.282] | 1.730 [1.689, 1.766] | 3.875 [3.864, 3.886] | yes |
| lists-n10000 | 3.402 [3.341, 3.460] | provisional meaningful difference | 38.081 [37.074, 39.176] | 39.117 [37.839, 40.271] | 2.440 [2.394, 2.486] | 3.780 [3.775, 3.785] | yes |
| lists-n100000 | 7.632 [7.563, 7.700] | provisional meaningful difference | 44.013 [43.295, 44.733] | 44.009 [43.293, 44.722] | 6.154 [6.077, 6.222] | 2.595 [2.592, 2.598] | yes |
| text-n1000 | 4.025 [3.955, 4.092] | provisional meaningful difference | 16.996 [16.770, 17.185] | 17.131 [16.912, 17.315] | 2.938 [2.882, 2.990] | 3.699 [3.685, 3.714] | yes |
| text-n10000 | 8.115 [8.067, 8.162] | provisional meaningful difference | 18.472 [18.380, 18.571] | 18.459 [18.365, 18.560] | 6.974 [6.912, 7.044] | 2.462 [2.455, 2.469] | yes |
| text-n100000 | 9.643 [9.585, 9.701] | provisional meaningful difference | 18.071 [17.966, 18.188] | 18.070 [17.966, 18.187] | 9.354 [9.301, 9.410] | 1.301 [1.300, 1.302] | yes |
| durable-n10 | 1.120 [1.097, 1.140] | provisional meaningful difference | 1.047 [1.020, 1.072] | 1.139 [1.037, 1.239] | 1.184 [1.101, 1.272] | 2.763 [2.751, 2.775] | no |
| durable-n100 | 1.494 [1.477, 1.513] | provisional meaningful difference | 1.494 [1.477, 1.513] | 1.526 [0.779, 2.931] | 1.515 [0.786, 2.876] | 3.659 [3.641, 3.677] | no |
| durable-n1000 | 6.584 [6.509, 6.654] | provisional meaningful difference | 6.611 [6.535, 6.681] | 4.395 [3.927, 4.966] | 4.387 [3.922, 4.954] | 2.679 [2.672, 2.686] | yes |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **4.137 [4.118, 4.154]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **2.225 [2.206, 2.244]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **23.503 [23.226, 23.819]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **2.178 [2.156, 2.201]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: FAIL.** Measured compute geometric-mean CPU ratio 4.137 [4.118, 4.154] and measured-kernel ratio 23.503 [23.226, 23.819] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 2.225 [2.206, 2.244], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Reasons:

- compute geometric-mean CPU ratio 4.137 is above the provisional 1.25x
- valid compute case(s) above the 2x per-case bound: ints-n1000 2.02x, ints-n10000 2.41x, ints-n100000 4.01x, lists-n1000 2.23x, lists-n10000 3.40x, lists-n100000 7.63x, text-n1000 4.02x, text-n10000 8.11x, text-n100000 9.64x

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
