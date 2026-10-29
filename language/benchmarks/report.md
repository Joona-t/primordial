# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-10-27T09:34:44+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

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
- runtime sources SHA-256: `5f04b06c3f0266197720b5c5eb2db7f08c9282aecd7a9fd9848549fdef2565a9`; path remap: `{"/private/tmp/boundary_r1_repair_3/scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/boundary_r1_repair_3/scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `fe88ba0d426ce9bd07201f5dcf1186480329ea6ff5b27a6a43f9a956264c867e` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `42e7cc5222110b340e604f126a3fb665cc0c90b93a812a1d5fff66b378f17080` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `cdf0dd08cc4f38d4de727d10f82160b5a746f555fc172120562abaffafe8a86f` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `b468b063d7d09ec3303c7fee52ef5d412c149af9b3006af8bb922de516267fe2` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `31653022aae156b819c631aca34aa41475ef494edbce59c2a9e89a3ac6078bed` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c9990c21f79d69e8 -C extra-filename=-a985f19671013340 --out-dir /private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps --extern libc=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-ints | `62b804cf4f79cfe3452ae26452b4e0e1f1de24a91ca45ff01cd307d8ced566e5` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=87bed1da77ba6fd5 -C extra-filename=-8dac4ea10e3be917 --out-dir /private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps --extern libc=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-lists | `e4f7a78892fd4bcbab7495e0522e2cc2e135470b3b9be4ff90853f77e37c6619` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=ca26bc7daeb95109 -C extra-filename=-194a1612c9fd367c --out-dir /private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps --extern libc=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-text | `c9794a406e928b93ce13ffad0ba5289df5b13a8350c95f908d1bdf19bd095915` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=b9463d1198f5b9d7 -C extra-filename=-828685d41efc5b51 --out-dir /private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps --extern libc=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/boundary_r1_repair_3/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |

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
| ints-startup | primordial | 20 | 0.0029 | 0.0031 | 0.0041 | 6.9 |
| ints-startup | rust | 20 | 0.0014 | 0.0015 | 0.0025 | 1.8 |
| lists-startup | primordial | 20 | 0.0031 | 0.0033 | 0.0043 | 7.4 |
| lists-startup | rust | 20 | 0.0014 | 0.0015 | 0.0025 | 1.9 |
| text-startup | primordial | 20 | 0.0035 | 0.0037 | 0.0048 | 8.1 |
| text-startup | rust | 20 | 0.0014 | 0.0017 | 0.0026 | 1.9 |
| durable-startup | primordial | 20 | 0.0048 | 0.0050 | 0.0069 | 8.6 |
| durable-startup | rust | 20 | 0.0034 | 0.0037 | 0.0055 | 2.8 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0037 | 0.0000000 | 0.0037 | 0.0040 | 20 | 0.0007 | 0.0007 | 0.0007 | 0.0007 | 0.0049 | 0.0053 | 7.2 | 7.3 |
| ints-n1000 | rust | 20 | 0.0015 | 0.0000000 | 0.0014 | 0.0016 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0026 | 0.0028 | 2.0 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0101 | 0.0000000 | 0.0100 | 0.0104 | 20 | 0.0067 | 0.0070 | 0.0067 | 0.0071 | 0.0113 | 0.0116 | 8.8 | 8.9 |
| ints-n10000 | rust | 20 | 0.0017 | 0.0000000 | 0.0016 | 0.0018 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0003 | 0.0028 | 0.0031 | 2.4 | 2.4 |
| ints-n100000 | primordial | 20 | 0.0724 | 0.0000001 | 0.0724 | 0.0730 | 20 | 0.0653 | 0.0658 | 0.0655 | 0.0694 | 0.0742 | 0.0748 | 24.4 | 24.5 |
| ints-n100000 | rust | 20 | 0.0038 | 0.0000000 | 0.0038 | 0.0040 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0024 | 0.0052 | 0.0054 | 8.3 | 8.3 |
| lists-n1000 | primordial | 20 | 0.0050 | 0.0000000 | 0.0050 | 0.0051 | 20 | 0.0018 | 0.0019 | 0.0018 | 0.0019 | 0.0062 | 0.0065 | 7.9 | 8.1 |
| lists-n1000 | rust | 20 | 0.0015 | 0.0000000 | 0.0015 | 0.0017 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0025 | 0.0029 | 2.0 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0210 | 0.0000000 | 0.0211 | 0.0212 | 20 | 0.0174 | 0.0176 | 0.0174 | 0.0179 | 0.0224 | 0.0227 | 10.4 | 10.5 |
| lists-n10000 | rust | 20 | 0.0017 | 0.0000000 | 0.0017 | 0.0019 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0003 | 0.0029 | 0.0032 | 2.5 | 2.5 |
| lists-n100000 | primordial | 20 | 0.1826 | 0.0000034 | 0.1822 | 0.1844 | 20 | 0.1742 | 0.1765 | 0.1748 | 0.1790 | 0.1842 | 0.1868 | 32.7 | 32.9 |
| lists-n100000 | rust | 20 | 0.0041 | 0.0000000 | 0.0041 | 0.0043 | 20 | 0.0005 | 0.0005 | 0.0005 | 0.0027 | 0.0054 | 0.0057 | 8.4 | 8.4 |
| text-n1000 | primordial | 20 | 0.0264 | 0.0000001 | 0.0263 | 0.0268 | 20 | 0.0222 | 0.0228 | 0.0223 | 0.0228 | 0.0278 | 0.0285 | 9.2 | 9.3 |
| text-n1000 | rust | 20 | 0.0020 | 0.0000000 | 0.0020 | 0.0022 | 20 | 0.0002 | 0.0002 | 0.0002 | 0.0006 | 0.0032 | 0.0034 | 2.4 | 2.4 |
| text-n10000 | primordial | 20 | 0.2332 | 0.0000039 | 0.2328 | 0.2362 | 20 | 0.2249 | 0.2284 | 0.2256 | 0.2293 | 0.2351 | 0.2384 | 14.2 | 14.3 |
| text-n10000 | rust | 20 | 0.0060 | 0.0000000 | 0.0060 | 0.0062 | 20 | 0.0022 | 0.0023 | 0.0022 | 0.0045 | 0.0073 | 0.0076 | 5.0 | 5.0 |
| text-n100000 | primordial | 20 | 2.2719 | 0.0003230 | 2.2657 | 2.3137 | 20 | 2.2220 | 2.2663 | 2.2277 | 2.2622 | 2.2736 | 2.3313 | 62.5 | 62.5 |
| text-n100000 | rust | 20 | 0.0441 | 0.0000002 | 0.0440 | 0.0446 | 20 | 0.0211 | 0.0216 | 0.0212 | 0.0426 | 0.0457 | 0.0463 | 36.0 | 36.0 |
| durable-n10 | primordial | 20 | 0.0190 | 0.0000003 | 0.0188 | 0.0196 | 20 | 0.0138 | 0.0146 | 0.0164 | 0.0140 | 0.0237 | 0.0243 | 9.4 | 9.5 |
| durable-n10 | rust | 20 | 0.0159 | 0.0000002 | 0.0159 | 0.0165 | 20 | 0.0123 | 0.0130 | 0.0143 | 0.0124 | 0.0201 | 0.0206 | 3.4 | 3.4 |
| durable-n100 | primordial | 20 | 0.2686 | 0.0000300 | 0.2671 | 0.2772 | 20 | 0.2600 | 0.2701 | 0.2966 | 0.2623 | 0.3061 | 0.3146 | 15.9 | 15.9 |
| durable-n100 | rust | 20 | 0.1351 | 0.0000164 | 0.1337 | 0.1442 | 20 | 0.1295 | 0.1400 | 0.1570 | 0.1302 | 0.1635 | 0.1749 | 4.2 | 4.3 |
| durable-n1000 | primordial | 20 | 15.0299 | 0.0093177 | 14.9904 | 15.1347 | 20 | 14.9626 | 15.1067 | 15.6761 | 14.9856 | 15.7069 | 16.1397 | 27.7 | 29.5 |
| durable-n1000 | rust | 20 | 1.4087 | 0.0001192 | 1.4071 | 1.4268 | 20 | 1.3980 | 1.4180 | 1.7603 | 1.4036 | 1.7719 | 2.0464 | 9.1 | 9.2 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 2.550 [2.460, 2.643] | provisional meaningful difference | 159.953 [139.347, 181.622] | 169.812 [164.175, 177.034] | 1.897 [1.839, 1.959] | 3.724 [3.713, 3.736] | yes |
| ints-n10000 | 6.075 [5.935, 6.203] | provisional meaningful difference | 205.415 [195.222, 213.184] | 205.441 [195.849, 212.631] | 3.982 [3.894, 4.066] | 3.659 [3.649, 3.668] | yes |
| ints-n100000 | 18.883 [18.633, 19.133] | provisional meaningful difference | 214.160 [209.268, 218.038] | 212.008 [205.086, 217.726] | 14.333 [14.134, 14.535] | 2.927 [2.924, 2.931] | yes |
| lists-n1000 | 3.350 [3.225, 3.465] | provisional meaningful difference | 195.401 [184.690, 207.644] | 207.915 [198.569, 218.891] | 2.387 [2.305, 2.457] | 4.021 [4.008, 4.034] | yes |
| lists-n10000 | 12.112 [11.768, 12.439] | provisional meaningful difference | 294.272 [284.224, 303.463] | 296.402 [286.718, 305.297] | 7.635 [7.450, 7.842] | 4.253 [4.243, 4.263] | yes |
| lists-n100000 | 44.195 [43.604, 44.778] | provisional meaningful difference | 332.173 [329.612, 334.593] | 333.007 [330.441, 335.460] | 33.871 [33.441, 34.296] | 3.904 [3.901, 3.907] | yes |
| text-n1000 | 13.250 [12.897, 13.646] | provisional meaningful difference | 98.491 [96.027, 101.257] | 98.464 [95.267, 101.597] | 8.748 [8.462, 9.048] | 3.859 [3.842, 3.876] | yes |
| text-n10000 | 38.805 [38.319, 39.254] | provisional meaningful difference | 103.179 [101.829, 104.525] | 102.932 [101.530, 104.375] | 32.134 [31.673, 32.562] | 2.868 [2.859, 2.878] | yes |
| text-n100000 | 51.520 [51.222, 51.823] | provisional meaningful difference | 105.341 [104.407, 106.169] | 105.357 [104.397, 106.223] | 49.833 [49.537, 50.139] | 1.736 [1.734, 1.738] | yes |
| durable-n10 | 1.190 [1.175, 1.204] | provisional meaningful difference | 1.125 [1.108, 1.144] | 1.144 [1.128, 1.161] | 1.178 [1.165, 1.189] | 2.793 [2.779, 2.808] | no |
| durable-n100 | 1.989 [1.961, 2.016] | provisional meaningful difference | 1.997 [1.968, 2.025] | 1.873 [1.839, 1.901] | 1.857 [1.824, 1.884] | 3.745 [3.731, 3.757] | no |
| durable-n1000 | 10.670 [10.616, 10.723] | provisional meaningful difference | 10.717 [10.663, 10.771] | 8.348 [8.022, 8.675] | 8.312 [7.990, 8.636] | 3.018 [2.977, 3.067] | yes |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **13.396 [13.289, 13.510]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **2.934 [2.914, 2.954]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **173.691 [170.789, 176.803]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **2.888 [2.865, 2.911]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: FAIL.** Measured compute geometric-mean CPU ratio 13.396 [13.289, 13.510] and measured-kernel ratio 173.691 [170.789, 176.803] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 2.934 [2.914, 2.954], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Reasons:

- compute geometric-mean CPU ratio 13.396 is above the provisional 1.25x
- valid compute case(s) above the 2x per-case bound: ints-n1000 2.55x, ints-n10000 6.08x, ints-n100000 18.88x, lists-n1000 3.35x, lists-n10000 12.11x, lists-n100000 44.20x, text-n1000 13.25x, text-n10000 38.81x, text-n100000 51.52x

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
