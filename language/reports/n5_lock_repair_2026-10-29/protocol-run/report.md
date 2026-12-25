# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-10-29T15:12:10+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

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
- runtime sources SHA-256: `8a6d503e92f04a75a94c288c59016996a6615bffcead6b2357c2707eeb736135`; path remap: `{"/private/tmp/n5_lock_repair/protocol-scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/n5_lock_repair/protocol-scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `b7fbf1d381fd810ef41541492ad335b109f8f962de0980647afe02a368b366d1` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `37e29ac6b953ed2c69c3a49d7012f61263d3df547f54ea8693b12dd0cf4fbc28` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `314d7f311bb01c80aef58ded29efd122cfcf798a89e0c166b0bc3223fba575a7` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `a9db1d355f48fe5e952be7fc7c7a829acb5984b23085d4b34cac353f98c3766c` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `31653022aae156b819c631aca34aa41475ef494edbce59c2a9e89a3ac6078bed` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c9990c21f79d69e8 -C extra-filename=-a985f19671013340 --out-dir /private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-ints | `62b804cf4f79cfe3452ae26452b4e0e1f1de24a91ca45ff01cd307d8ced566e5` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=87bed1da77ba6fd5 -C extra-filename=-8dac4ea10e3be917 --out-dir /private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-lists | `e4f7a78892fd4bcbab7495e0522e2cc2e135470b3b9be4ff90853f77e37c6619` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=ca26bc7daeb95109 -C extra-filename=-194a1612c9fd367c --out-dir /private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-text | `c9794a406e928b93ce13ffad0ba5289df5b13a8350c95f908d1bdf19bd095915` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=b9463d1198f5b9d7 -C extra-filename=-828685d41efc5b51 --out-dir /private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/n5_lock_repair/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |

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
| ints-startup | primordial | 20 | 0.0032 | 0.0033 | 0.0042 | 7.0 |
| ints-startup | rust | 20 | 0.0016 | 0.0017 | 0.0026 | 1.8 |
| lists-startup | primordial | 20 | 0.0034 | 0.0036 | 0.0046 | 7.3 |
| lists-startup | rust | 20 | 0.0015 | 0.0018 | 0.0026 | 1.9 |
| text-startup | primordial | 20 | 0.0037 | 0.0039 | 0.0048 | 8.1 |
| text-startup | rust | 20 | 0.0016 | 0.0017 | 0.0027 | 1.9 |
| durable-startup | primordial | 20 | 0.0048 | 0.0051 | 0.0069 | 8.6 |
| durable-startup | rust | 20 | 0.0035 | 0.0040 | 0.0056 | 2.7 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0032 | 0.0000000 | 0.0032 | 0.0035 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0000 | 0.0043 | 0.0047 | 7.1 | 7.2 |
| ints-n1000 | rust | 20 | 0.0015 | 0.0000000 | 0.0016 | 0.0018 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0025 | 0.0030 | 2.0 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0043 | 0.0000000 | 0.0043 | 0.0045 | 20 | 0.0008 | 0.0009 | 0.0008 | 0.0011 | 0.0054 | 0.0056 | 7.9 | 8.0 |
| ints-n10000 | rust | 20 | 0.0018 | 0.0000000 | 0.0017 | 0.0021 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0002 | 0.0027 | 0.0033 | 2.4 | 2.4 |
| ints-n100000 | primordial | 20 | 0.0145 | 0.0000000 | 0.0145 | 0.0148 | 20 | 0.0080 | 0.0082 | 0.0081 | 0.0114 | 0.0159 | 0.0164 | 16.6 | 16.6 |
| ints-n100000 | rust | 20 | 0.0039 | 0.0000000 | 0.0039 | 0.0042 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0023 | 0.0051 | 0.0054 | 8.3 | 8.3 |
| lists-n1000 | primordial | 20 | 0.0036 | 0.0000000 | 0.0037 | 0.0039 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0003 | 0.0047 | 0.0051 | 7.7 | 7.8 |
| lists-n1000 | rust | 20 | 0.0016 | 0.0000000 | 0.0016 | 0.0019 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0026 | 0.0029 | 2.0 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0062 | 0.0000000 | 0.0062 | 0.0064 | 20 | 0.0025 | 0.0026 | 0.0025 | 0.0027 | 0.0074 | 0.0077 | 9.2 | 9.2 |
| lists-n10000 | rust | 20 | 0.0018 | 0.0000000 | 0.0018 | 0.0020 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0003 | 0.0029 | 0.0032 | 2.5 | 2.5 |
| lists-n100000 | primordial | 20 | 0.0319 | 0.0000001 | 0.0318 | 0.0323 | 20 | 0.0252 | 0.0254 | 0.0253 | 0.0284 | 0.0333 | 0.0340 | 21.5 | 21.6 |
| lists-n100000 | rust | 20 | 0.0042 | 0.0000000 | 0.0042 | 0.0043 | 20 | 0.0005 | 0.0006 | 0.0005 | 0.0026 | 0.0054 | 0.0057 | 8.4 | 8.9 |
| text-n1000 | primordial | 20 | 0.0086 | 0.0000001 | 0.0086 | 0.0091 | 20 | 0.0044 | 0.0045 | 0.0044 | 0.0049 | 0.0099 | 0.0104 | 8.9 | 9.0 |
| text-n1000 | rust | 20 | 0.0021 | 0.0000000 | 0.0021 | 0.0023 | 20 | 0.0002 | 0.0003 | 0.0002 | 0.0005 | 0.0033 | 0.0036 | 2.4 | 2.4 |
| text-n10000 | primordial | 20 | 0.0513 | 0.0000001 | 0.0513 | 0.0517 | 20 | 0.0434 | 0.0438 | 0.0436 | 0.0476 | 0.0530 | 0.0534 | 12.3 | 12.5 |
| text-n10000 | rust | 20 | 0.0061 | 0.0000000 | 0.0060 | 0.0064 | 20 | 0.0022 | 0.0023 | 0.0022 | 0.0045 | 0.0072 | 0.0075 | 5.0 | 5.0 |
| text-n100000 | primordial | 20 | 0.4715 | 0.0000112 | 0.4714 | 0.4751 | 20 | 0.4287 | 0.4323 | 0.4305 | 0.4677 | 0.4748 | 0.4782 | 47.0 | 47.1 |
| text-n100000 | rust | 20 | 0.0443 | 0.0000002 | 0.0443 | 0.0451 | 20 | 0.0210 | 0.0213 | 0.0211 | 0.0427 | 0.0459 | 0.0467 | 36.0 | 36.0 |
| durable-n10 | primordial | 20 | 0.0186 | 0.0000013 | 0.0182 | 0.0199 | 20 | 0.0128 | 0.0144 | 0.0153 | 0.0134 | 0.0231 | 0.0248 | 9.2 | 9.4 |
| durable-n10 | rust | 20 | 0.0171 | 0.0000023 | 0.0166 | 0.0191 | 20 | 0.0128 | 0.0144 | 0.0148 | 0.0131 | 0.0209 | 0.0234 | 3.4 | 3.4 |
| durable-n100 | primordial | 20 | 0.2151 | 0.0000262 | 0.2137 | 0.2238 | 20 | 0.2068 | 0.2170 | 0.2431 | 0.2088 | 0.2523 | 0.2641 | 15.7 | 15.8 |
| durable-n100 | rust | 20 | 0.1417 | 0.0000398 | 0.1397 | 0.1563 | 20 | 0.1352 | 0.1516 | 0.1632 | 0.1362 | 0.1700 | 0.1853 | 4.3 | 4.4 |
| durable-n1000 | primordial | 20 | 10.2221 | 0.0078032 | 10.2185 | 10.3594 | 20 | 10.1970 | 10.3380 | 13.6023 | 10.2137 | 13.6257 | 14.9285 | 24.4 | 25.8 |
| durable-n1000 | rust | 20 | 1.4681 | 0.0008982 | 1.4570 | 1.5181 | 20 | 1.4478 | 1.5082 | 2.5790 | 1.4535 | 2.5897 | 4.0550 | 9.2 | 9.3 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 2.082 [1.963, 2.194] | provisional meaningful difference | 20.738 [18.681, 22.934] | 21.744 [20.595, 23.053] | 1.706 [1.605, 1.808] | 3.655 [3.650, 3.660] | yes |
| ints-n10000 | 2.398 [2.264, 2.515] | provisional meaningful difference | 24.635 [23.878, 25.537] | 24.747 [24.048, 25.571] | 1.931 [1.848, 2.008] | 3.278 [3.272, 3.284] | yes |
| ints-n100000 | 3.715 [3.646, 3.777] | provisional meaningful difference | 26.638 [26.125, 27.192] | 26.603 [26.011, 27.207] | 3.121 [3.044, 3.193] | 1.991 [1.990, 1.992] | yes |
| lists-n1000 | 2.279 [2.160, 2.406] | provisional meaningful difference | 27.110 [25.009, 29.225] | 28.093 [24.426, 30.860] | 1.824 [1.750, 1.897] | 3.894 [3.885, 3.904] | yes |
| lists-n10000 | 3.439 [3.295, 3.595] | provisional meaningful difference | 42.190 [41.092, 43.286] | 42.800 [41.677, 43.909] | 2.630 [2.507, 2.769] | 3.760 [3.754, 3.767] | yes |
| lists-n100000 | 7.561 [7.397, 7.688] | provisional meaningful difference | 46.772 [44.685, 48.395] | 46.690 [44.357, 48.523] | 6.217 [6.134, 6.301] | 2.559 [2.540, 2.569] | yes |
| text-n1000 | 4.116 [3.960, 4.281] | provisional meaningful difference | 19.123 [18.367, 19.834] | 18.980 [18.001, 19.874] | 3.094 [2.972, 3.222] | 3.749 [3.737, 3.762] | yes |
| text-n10000 | 8.405 [8.306, 8.490] | provisional meaningful difference | 19.924 [19.640, 20.183] | 19.899 [19.555, 20.217] | 7.255 [7.181, 7.322] | 2.483 [2.478, 2.488] | yes |
| text-n100000 | 10.637 [10.591, 10.682] | provisional meaningful difference | 20.384 [20.271, 20.494] | 20.392 [20.274, 20.505] | 10.329 [10.282, 10.376] | 1.305 [1.304, 1.306] | yes |
| durable-n10 | 1.090 [1.048, 1.127] | provisional meaningful difference | 1.002 [0.972, 1.031] | 1.036 [0.998, 1.073] | 1.094 [1.047, 1.137] | 2.738 [2.721, 2.757] | no |
| durable-n100 | 1.518 [1.486, 1.546] | provisional meaningful difference | 1.518 [1.486, 1.547] | 1.477 [1.442, 1.509] | 1.471 [1.438, 1.502] | 3.675 [3.654, 3.695] | no |
| durable-n1000 | 6.963 [6.908, 7.018] | provisional meaningful difference | 6.992 [6.936, 7.048] | 4.764 [4.224, 5.416] | 4.746 [4.215, 5.391] | 2.663 [2.652, 2.678] | yes |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **4.197 [4.144, 4.246]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **2.258 [2.223, 2.288]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **26.117 [25.692, 26.540]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **2.199 [2.171, 2.226]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: FAIL.** Measured compute geometric-mean CPU ratio 4.197 [4.144, 4.246] and measured-kernel ratio 26.117 [25.692, 26.540] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 2.258 [2.223, 2.288], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Reasons:

- compute geometric-mean CPU ratio 4.197 is above the provisional 1.25x
- valid compute case(s) above the 2x per-case bound: ints-n1000 2.08x, ints-n10000 2.40x, ints-n100000 3.72x, lists-n1000 2.28x, lists-n10000 3.44x, lists-n100000 7.56x, text-n1000 4.12x, text-n10000 8.41x, text-n100000 10.64x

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
