# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-10-29T11:53:20+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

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
- runtime sources SHA-256: `c848ad1e35d8efad95bb6c692f9cc7a2f9cc8b0a0017d67572866635bc862b0c`; path remap: `{"/private/tmp/native_perf_r1_repair_3/protocol-scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/native_perf_r1_repair_3/protocol-scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `3815ca6c2dddb293a669536e91e64f73415153587909e9e1cd3a49151cffcbee` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `0a16758d07c9e2381fbfee23f3a97a860702edc63aba50978c6e4d15af864164` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `f4d02cd19d3ce3d3417983eff5f667a5fdb1fe806ae75d8f59e821805e9481c3` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `23f59d0dc051728cd98a664d6efb4dc70e0d9c5f949d649e74ff436a3608ca12` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `31653022aae156b819c631aca34aa41475ef494edbce59c2a9e89a3ac6078bed` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c9990c21f79d69e8 -C extra-filename=-a985f19671013340 --out-dir /private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-ints | `62b804cf4f79cfe3452ae26452b4e0e1f1de24a91ca45ff01cd307d8ced566e5` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=87bed1da77ba6fd5 -C extra-filename=-8dac4ea10e3be917 --out-dir /private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-lists | `e4f7a78892fd4bcbab7495e0522e2cc2e135470b3b9be4ff90853f77e37c6619` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=ca26bc7daeb95109 -C extra-filename=-194a1612c9fd367c --out-dir /private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-text | `c9794a406e928b93ce13ffad0ba5289df5b13a8350c95f908d1bdf19bd095915` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=b9463d1198f5b9d7 -C extra-filename=-828685d41efc5b51 --out-dir /private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/native_perf_r1_repair_3/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |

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
| ints-startup | primordial | 20 | 0.0033 | 0.0035 | 0.0044 | 7.0 |
| ints-startup | rust | 20 | 0.0016 | 0.0017 | 0.0027 | 1.8 |
| lists-startup | primordial | 20 | 0.0035 | 0.0037 | 0.0047 | 7.3 |
| lists-startup | rust | 20 | 0.0016 | 0.0017 | 0.0028 | 1.9 |
| text-startup | primordial | 20 | 0.0039 | 0.0042 | 0.0051 | 8.1 |
| text-startup | rust | 20 | 0.0016 | 0.0018 | 0.0027 | 1.9 |
| durable-startup | primordial | 20 | 0.0052 | 0.0055 | 0.0072 | 8.5 |
| durable-startup | rust | 20 | 0.0037 | 0.0042 | 0.0060 | 2.8 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0034 | 0.0000000 | 0.0034 | 0.0036 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0001 | 0.0047 | 0.0049 | 7.1 | 7.1 |
| ints-n1000 | rust | 20 | 0.0017 | 0.0000000 | 0.0017 | 0.0020 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0029 | 0.0034 | 2.0 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0047 | 0.0000001 | 0.0046 | 0.0055 | 20 | 0.0008 | 0.0010 | 0.0008 | 0.0014 | 0.0059 | 0.0070 | 7.9 | 7.9 |
| ints-n10000 | rust | 20 | 0.0020 | 0.0000000 | 0.0019 | 0.0022 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0003 | 0.0032 | 0.0035 | 2.4 | 2.4 |
| ints-n100000 | primordial | 20 | 0.0148 | 0.0000000 | 0.0148 | 0.0150 | 20 | 0.0082 | 0.0083 | 0.0082 | 0.0116 | 0.0164 | 0.0166 | 16.6 | 16.6 |
| ints-n100000 | rust | 20 | 0.0040 | 0.0000000 | 0.0040 | 0.0042 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0024 | 0.0054 | 0.0056 | 8.3 | 8.3 |
| lists-n1000 | primordial | 20 | 0.0038 | 0.0000000 | 0.0037 | 0.0041 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0003 | 0.0050 | 0.0054 | 7.7 | 7.8 |
| lists-n1000 | rust | 20 | 0.0016 | 0.0000000 | 0.0016 | 0.0018 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0027 | 0.0030 | 2.0 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0064 | 0.0000000 | 0.0064 | 0.0066 | 20 | 0.0026 | 0.0027 | 0.0026 | 0.0030 | 0.0078 | 0.0080 | 9.2 | 9.3 |
| lists-n10000 | rust | 20 | 0.0019 | 0.0000000 | 0.0019 | 0.0021 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0003 | 0.0031 | 0.0034 | 2.5 | 2.5 |
| lists-n100000 | primordial | 20 | 0.0326 | 0.0000000 | 0.0326 | 0.0330 | 20 | 0.0257 | 0.0260 | 0.0258 | 0.0291 | 0.0343 | 0.0347 | 21.5 | 21.6 |
| lists-n100000 | rust | 20 | 0.0043 | 0.0000000 | 0.0043 | 0.0045 | 20 | 0.0005 | 0.0006 | 0.0005 | 0.0027 | 0.0057 | 0.0059 | 8.4 | 8.4 |
| text-n1000 | primordial | 20 | 0.0089 | 0.0000000 | 0.0089 | 0.0092 | 20 | 0.0045 | 0.0046 | 0.0045 | 0.0050 | 0.0103 | 0.0106 | 9.0 | 9.0 |
| text-n1000 | rust | 20 | 0.0022 | 0.0000000 | 0.0022 | 0.0024 | 20 | 0.0002 | 0.0003 | 0.0002 | 0.0006 | 0.0035 | 0.0036 | 2.4 | 2.4 |
| text-n10000 | primordial | 20 | 0.0524 | 0.0000000 | 0.0524 | 0.0526 | 20 | 0.0442 | 0.0445 | 0.0444 | 0.0485 | 0.0540 | 0.0547 | 12.4 | 12.5 |
| text-n10000 | rust | 20 | 0.0063 | 0.0000000 | 0.0063 | 0.0065 | 20 | 0.0022 | 0.0023 | 0.0022 | 0.0047 | 0.0077 | 0.0080 | 5.0 | 5.0 |
| text-n100000 | primordial | 20 | 0.4817 | 0.0000114 | 0.4812 | 0.4865 | 20 | 0.4366 | 0.4418 | 0.4384 | 0.4773 | 0.4848 | 0.4907 | 47.0 | 47.1 |
| text-n100000 | rust | 20 | 0.0467 | 0.0000001 | 0.0467 | 0.0471 | 20 | 0.0220 | 0.0223 | 0.0221 | 0.0450 | 0.0486 | 0.0489 | 36.0 | 36.0 |
| durable-n10 | primordial | 20 | 0.0194 | 0.0000003 | 0.0193 | 0.0202 | 20 | 0.0138 | 0.0147 | 0.0161 | 0.0141 | 0.0239 | 0.0248 | 9.1 | 9.3 |
| durable-n10 | rust | 20 | 0.0176 | 0.0000004 | 0.0175 | 0.0185 | 20 | 0.0135 | 0.0146 | 0.0156 | 0.0137 | 0.0218 | 0.0228 | 3.3 | 3.4 |
| durable-n100 | primordial | 20 | 0.2225 | 0.0000257 | 0.2219 | 0.2320 | 20 | 0.2148 | 0.2249 | 0.2505 | 0.2167 | 0.2597 | 0.2725 | 15.7 | 15.9 |
| durable-n100 | rust | 20 | 0.1453 | 0.0000163 | 0.1434 | 0.1527 | 20 | 0.1389 | 0.1481 | 0.1682 | 0.1396 | 0.1753 | 0.1857 | 4.3 | 4.4 |
| durable-n1000 | primordial | 20 | 10.6839 | 0.0046157 | 10.6540 | 10.7658 | 20 | 10.6318 | 10.7437 | 11.1917 | 10.6489 | 11.2171 | 17.5975 | 24.9 | 25.8 |
| durable-n1000 | rust | 20 | 1.5060 | 0.0008193 | 1.5013 | 1.5458 | 20 | 1.4922 | 1.5356 | 1.8868 | 1.4975 | 1.8985 | 2.2234 | 9.2 | 9.3 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 1.962 [1.843, 2.077] | provisional meaningful difference | 19.196 [17.198, 21.414] | 22.153 [21.528, 22.878] | 1.565 [1.485, 1.640] | 3.640 [3.637, 3.644] | no |
| ints-n10000 | 2.411 [2.330, 2.491] | provisional meaningful difference | 25.441 [23.897, 27.924] | 25.812 [23.861, 29.113] | 1.904 [1.843, 1.964] | 3.264 [3.258, 3.270] | yes |
| ints-n100000 | 3.680 [3.628, 3.733] | provisional meaningful difference | 26.459 [26.097, 26.761] | 26.427 [25.780, 26.865] | 3.038 [3.000, 3.075] | 1.986 [1.985, 1.987] | yes |
| lists-n1000 | 2.392 [2.315, 2.465] | provisional meaningful difference | 29.327 [28.005, 30.862] | 30.219 [29.382, 31.179] | 1.797 [1.738, 1.856] | 3.894 [3.882, 3.907] | yes |
| lists-n10000 | 3.351 [3.245, 3.464] | provisional meaningful difference | 41.604 [40.756, 42.344] | 41.775 [40.929, 42.533] | 2.471 [2.392, 2.559] | 3.766 [3.759, 3.772] | yes |
| lists-n100000 | 7.543 [7.457, 7.631] | provisional meaningful difference | 47.466 [46.683, 48.092] | 47.586 [46.635, 48.322] | 5.999 [5.933, 6.077] | 2.571 [2.569, 2.573] | yes |
| text-n1000 | 4.054 [3.933, 4.184] | provisional meaningful difference | 18.939 [18.520, 19.347] | 18.742 [18.038, 19.392] | 3.036 [2.960, 3.125] | 3.770 [3.762, 3.778] | yes |
| text-n10000 | 8.284 [8.221, 8.350] | provisional meaningful difference | 19.641 [19.531, 19.742] | 19.627 [19.478, 19.767] | 7.066 [6.978, 7.181] | 2.491 [2.485, 2.496] | yes |
| text-n100000 | 10.320 [10.272, 10.372] | provisional meaningful difference | 19.891 [19.781, 20.001] | 19.891 [19.770, 20.005] | 10.021 [9.972, 10.071] | 1.307 [1.307, 1.308] | yes |
| durable-n10 | 1.101 [1.085, 1.117] | provisional meaningful difference | 1.013 [0.994, 1.030] | 1.040 [1.019, 1.058] | 1.098 [1.082, 1.114] | 2.730 [2.710, 2.750] | no |
| durable-n100 | 1.532 [1.511, 1.550] | provisional meaningful difference | 1.530 [1.509, 1.549] | 1.485 [1.460, 1.508] | 1.480 [1.457, 1.502] | 3.669 [3.654, 3.682] | no |
| durable-n1000 | 7.094 [7.028, 7.153] | provisional meaningful difference | 7.123 [7.056, 7.183] | 5.935 [5.262, 6.555] | 5.930 [5.262, 6.549] | 2.710 [2.694, 2.727] | yes |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **4.149 [4.110, 4.193]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **2.287 [2.271, 2.304]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **26.057 [25.621, 26.483]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **2.227 [2.209, 2.245]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: FAIL.** Measured compute geometric-mean CPU ratio 4.149 [4.110, 4.193] and measured-kernel ratio 26.057 [25.621, 26.483] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 2.287 [2.271, 2.304], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Reasons:

- compute geometric-mean CPU ratio 4.149 is above the provisional 1.25x
- valid compute case(s) above the 2x per-case bound: ints-n10000 2.41x, ints-n100000 3.68x, lists-n1000 2.39x, lists-n10000 3.35x, lists-n100000 7.54x, text-n1000 4.05x, text-n10000 8.28x, text-n100000 10.32x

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
