# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-10-27T07:31:08+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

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
- runtime sources SHA-256: `5625338b43ab2d5201207fad1b3a425ca88d2d80019bc174804afa03425c8cb9`; path remap: `{"/private/tmp/boundary_r1_repair_2/scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/boundary_r1_repair_2/scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `2dd47b7280ce37ede1dd51167ee38741e51900aaec6a958cbedccbe709f59c38` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `1a6caf4a14ce346bc1b6ec2c5e722147fcf6705b752ae9685614a9993e9a61ad` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `5b47cb0a77ae36215add9f6e76f34683de3533bb1636cb560a7f724ac46d6992` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `ac46a77c5d074c0307e8edf3e8239df0a534585bb94c7e2b13828b1ccf6175ba` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `31653022aae156b819c631aca34aa41475ef494edbce59c2a9e89a3ac6078bed` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c9990c21f79d69e8 -C extra-filename=-a985f19671013340 --out-dir /private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps --extern libc=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-ints | `62b804cf4f79cfe3452ae26452b4e0e1f1de24a91ca45ff01cd307d8ced566e5` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=87bed1da77ba6fd5 -C extra-filename=-8dac4ea10e3be917 --out-dir /private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps --extern libc=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-lists | `e4f7a78892fd4bcbab7495e0522e2cc2e135470b3b9be4ff90853f77e37c6619` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=ca26bc7daeb95109 -C extra-filename=-194a1612c9fd367c --out-dir /private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps --extern libc=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-text | `c9794a406e928b93ce13ffad0ba5289df5b13a8350c95f908d1bdf19bd095915` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=b9463d1198f5b9d7 -C extra-filename=-828685d41efc5b51 --out-dir /private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps --extern libc=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/boundary_r1_repair_2/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |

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
| ints-startup | primordial | 20 | 0.0028 | 0.0030 | 0.0039 | 6.9 |
| ints-startup | rust | 20 | 0.0013 | 0.0015 | 0.0023 | 1.8 |
| lists-startup | primordial | 20 | 0.0029 | 0.0032 | 0.0041 | 7.4 |
| lists-startup | rust | 20 | 0.0014 | 0.0015 | 0.0024 | 1.9 |
| text-startup | primordial | 20 | 0.0034 | 0.0036 | 0.0045 | 8.2 |
| text-startup | rust | 20 | 0.0014 | 0.0016 | 0.0024 | 1.9 |
| durable-startup | primordial | 20 | 0.0045 | 0.0047 | 0.0063 | 8.6 |
| durable-startup | rust | 20 | 0.0033 | 0.0035 | 0.0051 | 2.8 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0036 | 0.0000000 | 0.0036 | 0.0038 | 20 | 0.0007 | 0.0007 | 0.0007 | 0.0008 | 0.0047 | 0.0049 | 7.3 | 7.3 |
| ints-n1000 | rust | 20 | 0.0014 | 0.0000000 | 0.0014 | 0.0016 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0025 | 0.0028 | 2.0 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0101 | 0.0000000 | 0.0100 | 0.0104 | 20 | 0.0067 | 0.0070 | 0.0067 | 0.0072 | 0.0112 | 0.0117 | 8.8 | 8.9 |
| ints-n10000 | rust | 20 | 0.0016 | 0.0000000 | 0.0016 | 0.0018 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0003 | 0.0027 | 0.0030 | 2.4 | 2.4 |
| ints-n100000 | primordial | 20 | 0.0725 | 0.0000003 | 0.0726 | 0.0733 | 20 | 0.0656 | 0.0664 | 0.0656 | 0.0698 | 0.0740 | 0.0749 | 24.3 | 24.4 |
| ints-n100000 | rust | 20 | 0.0037 | 0.0000000 | 0.0037 | 0.0038 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0024 | 0.0049 | 0.0052 | 8.3 | 8.3 |
| lists-n1000 | primordial | 20 | 0.0050 | 0.0000000 | 0.0050 | 0.0052 | 20 | 0.0018 | 0.0019 | 0.0018 | 0.0020 | 0.0061 | 0.0066 | 8.0 | 8.0 |
| lists-n1000 | rust | 20 | 0.0014 | 0.0000000 | 0.0014 | 0.0016 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0024 | 0.0027 | 2.0 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0210 | 0.0000001 | 0.0210 | 0.0214 | 20 | 0.0174 | 0.0177 | 0.0174 | 0.0181 | 0.0223 | 0.0229 | 10.5 | 10.5 |
| lists-n10000 | rust | 20 | 0.0017 | 0.0000000 | 0.0017 | 0.0020 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0004 | 0.0028 | 0.0032 | 2.5 | 2.5 |
| lists-n100000 | primordial | 20 | 0.1806 | 0.0000024 | 0.1809 | 0.1827 | 20 | 0.1728 | 0.1749 | 0.1728 | 0.1779 | 0.1822 | 0.1845 | 32.7 | 32.8 |
| lists-n100000 | rust | 20 | 0.0040 | 0.0000000 | 0.0040 | 0.0042 | 20 | 0.0005 | 0.0006 | 0.0005 | 0.0027 | 0.0053 | 0.0056 | 8.4 | 8.4 |
| text-n1000 | primordial | 20 | 0.0263 | 0.0000001 | 0.0263 | 0.0267 | 20 | 0.0224 | 0.0227 | 0.0224 | 0.0229 | 0.0275 | 0.0281 | 9.3 | 9.4 |
| text-n1000 | rust | 20 | 0.0019 | 0.0000000 | 0.0019 | 0.0021 | 20 | 0.0002 | 0.0002 | 0.0002 | 0.0004 | 0.0030 | 0.0034 | 2.4 | 2.4 |
| text-n10000 | primordial | 20 | 0.2319 | 0.0000012 | 0.2317 | 0.2335 | 20 | 0.2240 | 0.2256 | 0.2240 | 0.2283 | 0.2332 | 0.2349 | 14.3 | 14.4 |
| text-n10000 | rust | 20 | 0.0059 | 0.0000000 | 0.0059 | 0.0061 | 20 | 0.0021 | 0.0022 | 0.0021 | 0.0045 | 0.0070 | 0.0075 | 5.0 | 5.0 |
| text-n100000 | primordial | 20 | 2.2698 | 0.0002299 | 2.2662 | 2.2907 | 20 | 2.2228 | 2.2469 | 2.2234 | 2.2628 | 2.2687 | 2.2936 | 62.6 | 62.7 |
| text-n100000 | rust | 20 | 0.0441 | 0.0000001 | 0.0440 | 0.0447 | 20 | 0.0211 | 0.0215 | 0.0211 | 0.0426 | 0.0457 | 0.0462 | 36.0 | 36.0 |
| durable-n10 | primordial | 20 | 0.0187 | 0.0000001 | 0.0187 | 0.0191 | 20 | 0.0138 | 0.0143 | 0.0163 | 0.0142 | 0.0235 | 0.0241 | 9.3 | 9.4 |
| durable-n10 | rust | 20 | 0.0152 | 0.0000002 | 0.0151 | 0.0159 | 20 | 0.0115 | 0.0124 | 0.0136 | 0.0118 | 0.0193 | 0.0203 | 3.4 | 3.4 |
| durable-n100 | primordial | 20 | 0.2570 | 0.0000017 | 0.2567 | 0.2595 | 20 | 0.2498 | 0.2525 | 0.2839 | 0.2522 | 0.2929 | 0.2972 | 15.7 | 15.8 |
| durable-n100 | rust | 20 | 0.1289 | 0.0000021 | 0.1283 | 0.1319 | 20 | 0.1242 | 0.1276 | 0.1512 | 0.1250 | 0.1577 | 0.1620 | 4.2 | 4.3 |
| durable-n1000 | primordial | 20 | 14.2984 | 0.0039292 | 14.2950 | 14.3738 | 20 | 14.2689 | 14.3470 | 16.5725 | 14.2905 | 16.6014 | 18.7314 | 25.9 | 28.7 |
| durable-n1000 | rust | 20 | 1.3086 | 0.0004917 | 1.3049 | 1.3431 | 20 | 1.2964 | 1.3342 | 2.3149 | 1.3016 | 2.3265 | 3.7431 | 9.1 | 9.2 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 2.497 [2.417, 2.579] | provisional meaningful difference | 149.330 [135.980, 166.481] | 156.552 [143.807, 170.194] | 1.886 [1.808, 1.974] | 3.723 [3.712, 3.734] | yes |
| ints-n10000 | 6.120 [5.954, 6.294] | provisional meaningful difference | 206.446 [201.371, 212.036] | 205.443 [199.839, 211.513] | 4.143 [3.997, 4.290] | 3.657 [3.646, 3.669] | yes |
| ints-n100000 | 19.504 [19.324, 19.693] | provisional meaningful difference | 216.870 [213.797, 219.969] | 216.373 [213.117, 219.650] | 15.046 [14.756, 15.353] | 2.923 [2.920, 2.925] | yes |
| lists-n1000 | 3.444 [3.354, 3.532] | provisional meaningful difference | 190.385 [170.542, 211.069] | 193.141 [173.502, 211.919] | 2.498 [2.412, 2.591] | 4.019 [4.010, 4.029] | yes |
| lists-n10000 | 12.137 [11.780, 12.513] | provisional meaningful difference | 289.829 [280.947, 298.533] | 292.257 [281.858, 301.808] | 7.821 [7.546, 8.134] | 4.269 [4.262, 4.277] | yes |
| lists-n100000 | 44.784 [44.291, 45.285] | provisional meaningful difference | 326.913 [323.386, 330.042] | 326.651 [323.012, 329.918] | 34.397 [33.736, 35.112] | 3.908 [3.905, 3.911] | yes |
| text-n1000 | 13.892 [13.525, 14.250] | provisional meaningful difference | 99.676 [96.166, 102.309] | 99.462 [95.298, 102.603] | 9.108 [8.792, 9.451] | 3.872 [3.854, 3.890] | yes |
| text-n10000 | 39.245 [38.842, 39.619] | provisional meaningful difference | 104.992 [103.699, 106.234] | 104.950 [103.620, 106.245] | 32.947 [32.527, 33.353] | 2.883 [2.873, 2.893] | yes |
| text-n100000 | 51.474 [51.219, 51.688] | provisional meaningful difference | 105.355 [104.688, 105.938] | 105.392 [104.703, 105.980] | 49.761 [49.538, 49.962] | 1.740 [1.737, 1.741] | yes |
| durable-n10 | 1.235 [1.219, 1.250] | provisional meaningful difference | 1.185 [1.164, 1.205] | 1.190 [1.166, 1.211] | 1.203 [1.185, 1.219] | 2.765 [2.753, 2.778] | no |
| durable-n100 | 1.994 [1.984, 2.003] | provisional meaningful difference | 2.005 [1.995, 2.014] | 1.881 [1.865, 1.899] | 1.862 [1.846, 1.879] | 3.721 [3.708, 3.737] | no |
| durable-n1000 | 10.927 [10.850, 11.000] | provisional meaningful difference | 10.979 [10.901, 11.053] | 6.674 [5.945, 7.658] | 6.649 [5.929, 7.632] | 2.895 [2.851, 2.951] | yes |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **13.575 [13.480, 13.672]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **2.997 [2.981, 3.012]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **172.176 [169.412, 175.175]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **2.966 [2.947, 2.985]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: FAIL.** Measured compute geometric-mean CPU ratio 13.575 [13.480, 13.672] and measured-kernel ratio 172.176 [169.412, 175.175] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 2.997 [2.981, 3.012], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Reasons:

- compute geometric-mean CPU ratio 13.575 is above the provisional 1.25x
- valid compute case(s) above the 2x per-case bound: ints-n1000 2.50x, ints-n10000 6.12x, ints-n100000 19.50x, lists-n1000 3.44x, lists-n10000 12.14x, lists-n100000 44.78x, text-n1000 13.89x, text-n10000 39.25x, text-n100000 51.47x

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
