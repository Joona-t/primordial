# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-10-29T10:23:18+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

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
- runtime sources SHA-256: `89829b73e25fb68568abb023534f18673dc5df81c197a5dedf020687cd1f084b`; path remap: `{"/private/tmp/native_perf_r1_repair_1/protocol-scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/native_perf_r1_repair_1/protocol-scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `e5a6cbe7fe3345220c5a8d8557d89e13c5aac9db9b7830720502478138796a48` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `b584bcd3e4a77aac5d586c5b1578773b2d3d1939e9ffcc2d61389aeb4126f2b0` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `9f87269307c3fbe31c5b721672040aaff6afbc60c3ca276065154508194d55a1` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `778cde6181acb2d3981e841e0db87c6ab03bfa6502020725183aede47bb06312` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `31653022aae156b819c631aca34aa41475ef494edbce59c2a9e89a3ac6078bed` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c9990c21f79d69e8 -C extra-filename=-a985f19671013340 --out-dir /private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-ints | `62b804cf4f79cfe3452ae26452b4e0e1f1de24a91ca45ff01cd307d8ced566e5` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=87bed1da77ba6fd5 -C extra-filename=-8dac4ea10e3be917 --out-dir /private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-lists | `e4f7a78892fd4bcbab7495e0522e2cc2e135470b3b9be4ff90853f77e37c6619` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=ca26bc7daeb95109 -C extra-filename=-194a1612c9fd367c --out-dir /private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-text | `c9794a406e928b93ce13ffad0ba5289df5b13a8350c95f908d1bdf19bd095915` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=b9463d1198f5b9d7 -C extra-filename=-828685d41efc5b51 --out-dir /private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/native_perf_r1_repair_1/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |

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
| ints-startup | primordial | 20 | 0.0033 | 0.0035 | 0.0045 | 6.9 |
| ints-startup | rust | 20 | 0.0016 | 0.0017 | 0.0028 | 1.8 |
| lists-startup | primordial | 20 | 0.0035 | 0.0037 | 0.0048 | 7.2 |
| lists-startup | rust | 20 | 0.0017 | 0.0019 | 0.0028 | 1.9 |
| text-startup | primordial | 20 | 0.0039 | 0.0042 | 0.0051 | 8.0 |
| text-startup | rust | 20 | 0.0017 | 0.0018 | 0.0028 | 1.9 |
| durable-startup | primordial | 20 | 0.0052 | 0.0058 | 0.0074 | 8.6 |
| durable-startup | rust | 20 | 0.0040 | 0.0044 | 0.0063 | 2.8 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0035 | 0.0000000 | 0.0035 | 0.0037 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0001 | 0.0047 | 0.0049 | 7.1 | 7.1 |
| ints-n1000 | rust | 20 | 0.0016 | 0.0000000 | 0.0016 | 0.0018 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0028 | 0.0031 | 2.0 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0045 | 0.0000000 | 0.0045 | 0.0047 | 20 | 0.0008 | 0.0009 | 0.0008 | 0.0011 | 0.0057 | 0.0062 | 7.8 | 7.9 |
| ints-n10000 | rust | 20 | 0.0019 | 0.0000000 | 0.0018 | 0.0021 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0002 | 0.0030 | 0.0033 | 2.4 | 2.4 |
| ints-n100000 | primordial | 20 | 0.0148 | 0.0000000 | 0.0148 | 0.0151 | 20 | 0.0081 | 0.0082 | 0.0081 | 0.0115 | 0.0164 | 0.0167 | 16.5 | 16.6 |
| ints-n100000 | rust | 20 | 0.0041 | 0.0000000 | 0.0041 | 0.0043 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0025 | 0.0054 | 0.0058 | 8.3 | 8.3 |
| lists-n1000 | primordial | 20 | 0.0038 | 0.0000000 | 0.0037 | 0.0041 | 20 | 0.0003 | 0.0004 | 0.0003 | 0.0003 | 0.0049 | 0.0055 | 7.6 | 7.7 |
| lists-n1000 | rust | 20 | 0.0017 | 0.0000000 | 0.0017 | 0.0019 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0028 | 0.0032 | 2.0 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0065 | 0.0000000 | 0.0064 | 0.0068 | 20 | 0.0026 | 0.0027 | 0.0026 | 0.0030 | 0.0078 | 0.0083 | 9.1 | 9.2 |
| lists-n10000 | rust | 20 | 0.0019 | 0.0000000 | 0.0019 | 0.0021 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0003 | 0.0030 | 0.0034 | 2.5 | 2.5 |
| lists-n100000 | primordial | 20 | 0.0325 | 0.0000001 | 0.0324 | 0.0329 | 20 | 0.0256 | 0.0258 | 0.0257 | 0.0290 | 0.0342 | 0.0348 | 21.4 | 21.7 |
| lists-n100000 | rust | 20 | 0.0043 | 0.0000000 | 0.0043 | 0.0044 | 20 | 0.0005 | 0.0006 | 0.0005 | 0.0026 | 0.0057 | 0.0061 | 8.4 | 8.4 |
| text-n1000 | primordial | 20 | 0.0087 | 0.0000000 | 0.0087 | 0.0089 | 20 | 0.0044 | 0.0045 | 0.0044 | 0.0048 | 0.0102 | 0.0104 | 8.8 | 8.9 |
| text-n1000 | rust | 20 | 0.0022 | 0.0000000 | 0.0022 | 0.0024 | 20 | 0.0002 | 0.0002 | 0.0002 | 0.0005 | 0.0034 | 0.0036 | 2.4 | 2.4 |
| text-n10000 | primordial | 20 | 0.0520 | 0.0000002 | 0.0519 | 0.0527 | 20 | 0.0437 | 0.0442 | 0.0439 | 0.0480 | 0.0536 | 0.0543 | 12.3 | 12.4 |
| text-n10000 | rust | 20 | 0.0064 | 0.0000000 | 0.0064 | 0.0066 | 20 | 0.0023 | 0.0024 | 0.0023 | 0.0047 | 0.0078 | 0.0079 | 5.0 | 5.0 |
| text-n100000 | primordial | 20 | 0.4785 | 0.0000131 | 0.4787 | 0.4849 | 20 | 0.4337 | 0.4396 | 0.4359 | 0.4748 | 0.4826 | 0.4891 | 46.9 | 47.0 |
| text-n100000 | rust | 20 | 0.0469 | 0.0000002 | 0.0467 | 0.0475 | 20 | 0.0220 | 0.0224 | 0.0221 | 0.0450 | 0.0486 | 0.0495 | 36.0 | 36.0 |
| durable-n10 | primordial | 20 | 0.0186 | 0.0000001 | 0.0186 | 0.0190 | 20 | 0.0131 | 0.0136 | 0.0157 | 0.0133 | 0.0234 | 0.0239 | 9.2 | 9.3 |
| durable-n10 | rust | 20 | 0.0167 | 0.0000001 | 0.0168 | 0.0171 | 20 | 0.0126 | 0.0133 | 0.0147 | 0.0128 | 0.0210 | 0.0217 | 3.3 | 3.4 |
| durable-n100 | primordial | 20 | 0.2150 | 0.0000036 | 0.2148 | 0.2170 | 20 | 0.2076 | 0.2102 | 0.2442 | 0.2096 | 0.2534 | 0.2597 | 15.6 | 15.7 |
| durable-n100 | rust | 20 | 0.1417 | 0.0000046 | 0.1412 | 0.1453 | 20 | 0.1365 | 0.1407 | 0.1643 | 0.1372 | 0.1713 | 0.1756 | 4.3 | 4.4 |
| durable-n1000 | primordial | 20 | 10.7075 | 0.0050731 | 10.6849 | 10.8568 | 20 | 10.6625 | 10.8344 | 14.0335 | 10.6797 | 14.0587 | 15.0465 | 25.1 | 25.7 |
| durable-n1000 | rust | 20 | 1.4507 | 0.0008536 | 1.4446 | 1.4906 | 20 | 1.4352 | 1.4807 | 2.7575 | 1.4406 | 2.7704 | 3.8051 | 9.2 | 9.3 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 2.121 [2.023, 2.215] | provisional meaningful difference | 22.183 [20.330, 24.333] | 21.735 [21.047, 22.496] | 1.698 [1.628, 1.766] | 3.626 [3.618, 3.634] | yes |
| ints-n10000 | 2.393 [2.307, 2.482] | provisional meaningful difference | 23.923 [23.182, 24.615] | 24.349 [23.495, 25.114] | 1.916 [1.850, 1.985] | 3.235 [3.228, 3.243] | yes |
| ints-n100000 | 3.605 [3.543, 3.660] | provisional meaningful difference | 25.938 [25.176, 26.470] | 25.737 [24.601, 26.576] | 2.985 [2.923, 3.042] | 1.979 [1.977, 1.981] | yes |
| lists-n1000 | 2.224 [2.137, 2.316] | provisional meaningful difference | 27.473 [24.798, 30.678] | 29.816 [27.352, 32.612] | 1.735 [1.661, 1.815] | 3.845 [3.839, 3.851] | yes |
| lists-n10000 | 3.370 [3.264, 3.494] | provisional meaningful difference | 41.606 [40.385, 42.877] | 41.850 [40.523, 43.194] | 2.522 [2.428, 2.630] | 3.721 [3.715, 3.727] | yes |
| lists-n100000 | 7.591 [7.488, 7.697] | provisional meaningful difference | 47.452 [47.104, 47.771] | 47.691 [47.336, 48.030] | 5.971 [5.854, 6.100] | 2.563 [2.560, 2.566] | yes |
| text-n1000 | 3.946 [3.833, 4.066] | provisional meaningful difference | 18.522 [18.350, 18.703] | 18.679 [18.492, 18.877] | 3.028 [2.955, 3.113] | 3.698 [3.690, 3.708] | yes |
| text-n10000 | 8.167 [8.097, 8.236] | provisional meaningful difference | 19.041 [18.908, 19.174] | 18.949 [18.787, 19.115] | 6.967 [6.889, 7.054] | 2.478 [2.475, 2.482] | yes |
| text-n100000 | 10.210 [10.178, 10.240] | provisional meaningful difference | 19.698 [19.618, 19.782] | 19.702 [19.617, 19.791] | 9.904 [9.864, 9.946] | 1.303 [1.303, 1.304] | yes |
| durable-n10 | 1.112 [1.098, 1.125] | provisional meaningful difference | 1.032 [1.012, 1.052] | 1.061 [1.040, 1.080] | 1.112 [1.101, 1.123] | 2.747 [2.733, 2.760] | no |
| durable-n100 | 1.517 [1.505, 1.528] | provisional meaningful difference | 1.518 [1.506, 1.529] | 1.486 [1.469, 1.508] | 1.479 [1.462, 1.500] | 3.650 [3.634, 3.665] | no |
| durable-n1000 | 7.381 [7.318, 7.434] | provisional meaningful difference | 7.414 [7.351, 7.469] | 4.896 [4.398, 5.516] | 4.876 [4.391, 5.487] | 2.722 [2.706, 2.739] | yes |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **4.121 [4.080, 4.157]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **2.318 [2.305, 2.330]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **25.868 [25.419, 26.312]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **2.265 [2.249, 2.282]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: FAIL.** Measured compute geometric-mean CPU ratio 4.121 [4.080, 4.157] and measured-kernel ratio 25.868 [25.419, 26.312] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 2.318 [2.305, 2.330], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Reasons:

- compute geometric-mean CPU ratio 4.121 is above the provisional 1.25x
- valid compute case(s) above the 2x per-case bound: ints-n1000 2.12x, ints-n10000 2.39x, ints-n100000 3.60x, lists-n1000 2.22x, lists-n10000 3.37x, lists-n100000 7.59x, text-n1000 3.95x, text-n10000 8.17x, text-n100000 10.21x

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
