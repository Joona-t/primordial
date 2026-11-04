# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-11-04T17:28:07+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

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
- runtime sources SHA-256: `1c7d86598116b5f31cb6c5b70aaebe574ddf1b283de787834e9a787cc1da9377`; path remap: `{"/private/tmp/quiet_bench_r2/protocol-scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/quiet_bench_r2/protocol-scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `49473a6c56f84bb62d9ab7990e9b8b8d1bec522c8017757114494e7b30d49ff4` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `3e2a674ffeba702b3d844b9476a118c7efbd976c912b61b2cf514c317ff22058` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `10e8f725c65a6c08d07aa054cc41c8c2d5f10c78298ecac59fd82cb151af131b` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `3d5f26a4ef0cfc44999ab80d5ac050ec7954fe797f3538fd2d8b3479ae48ebcf` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `31653022aae156b819c631aca34aa41475ef494edbce59c2a9e89a3ac6078bed` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c9990c21f79d69e8 -C extra-filename=-a985f19671013340 --out-dir /private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-ints | `62b804cf4f79cfe3452ae26452b4e0e1f1de24a91ca45ff01cd307d8ced566e5` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=87bed1da77ba6fd5 -C extra-filename=-8dac4ea10e3be917 --out-dir /private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-lists | `e4f7a78892fd4bcbab7495e0522e2cc2e135470b3b9be4ff90853f77e37c6619` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=ca26bc7daeb95109 -C extra-filename=-194a1612c9fd367c --out-dir /private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-text | `c9794a406e928b93ce13ffad0ba5289df5b13a8350c95f908d1bdf19bd095915` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=b9463d1198f5b9d7 -C extra-filename=-828685d41efc5b51 --out-dir /private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/quiet_bench_r2/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |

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
| durable-n1000 | 1000 | yes | `fc66b4df27139c6b` | FAIL: timeout after 60 s (killed) | ok | not run | **no** |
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

- `durable-n1000`: primordial: timeout after 60 s (killed)

## Startup-only cost (empty input, same binaries)

| case | candidate | n | CPU p50 s | CPU p95 s | wall p50 s | peak RSS p50 MiB |
|---|---|---|---|---|---|---|
| ints-startup | primordial | 20 | 0.0025 | 0.0027 | 0.0036 | 6.9 |
| ints-startup | rust | 20 | 0.0013 | 0.0014 | 0.0023 | 1.8 |
| lists-startup | primordial | 20 | 0.0027 | 0.0028 | 0.0038 | 7.3 |
| lists-startup | rust | 20 | 0.0013 | 0.0014 | 0.0023 | 1.9 |
| text-startup | primordial | 20 | 0.0031 | 0.0032 | 0.0041 | 7.9 |
| text-startup | rust | 20 | 0.0013 | 0.0014 | 0.0023 | 1.9 |
| durable-startup | primordial | 20 | 0.0042 | 0.0048 | 0.0060 | 8.6 |
| durable-startup | rust | 20 | 0.0032 | 0.0038 | 0.0048 | 2.7 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0028 | 0.0000000 | 0.0028 | 0.0030 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0002 | 0.0039 | 0.0042 | 7.0 | 7.1 |
| ints-n1000 | rust | 20 | 0.0013 | 0.0000000 | 0.0014 | 0.0014 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0025 | 0.0026 | 2.0 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0037 | 0.0000000 | 0.0036 | 0.0041 | 20 | 0.0008 | 0.0008 | 0.0008 | 0.0011 | 0.0047 | 0.0054 | 7.8 | 7.9 |
| ints-n10000 | rust | 20 | 0.0015 | 0.0000000 | 0.0015 | 0.0016 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0002 | 0.0025 | 0.0026 | 2.4 | 2.4 |
| ints-n100000 | primordial | 20 | 0.0138 | 0.0000000 | 0.0137 | 0.0140 | 20 | 0.0081 | 0.0083 | 0.0081 | 0.0112 | 0.0150 | 0.0152 | 16.5 | 16.6 |
| ints-n100000 | rust | 20 | 0.0035 | 0.0000000 | 0.0035 | 0.0037 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0022 | 0.0046 | 0.0048 | 8.3 | 8.3 |
| lists-n1000 | primordial | 20 | 0.0030 | 0.0000000 | 0.0029 | 0.0031 | 20 | 0.0002 | 0.0003 | 0.0002 | 0.0002 | 0.0040 | 0.0042 | 7.6 | 7.7 |
| lists-n1000 | rust | 20 | 0.0013 | 0.0000000 | 0.0013 | 0.0014 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0023 | 0.0024 | 2.0 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0053 | 0.0000000 | 0.0053 | 0.0054 | 20 | 0.0022 | 0.0022 | 0.0022 | 0.0026 | 0.0063 | 0.0064 | 9.2 | 9.3 |
| lists-n10000 | rust | 20 | 0.0015 | 0.0000000 | 0.0016 | 0.0016 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0003 | 0.0025 | 0.0026 | 2.5 | 2.5 |
| lists-n100000 | primordial | 20 | 0.0280 | 0.0000000 | 0.0279 | 0.0282 | 20 | 0.0220 | 0.0222 | 0.0220 | 0.0252 | 0.0292 | 0.0296 | 21.8 | 21.9 |
| lists-n100000 | rust | 20 | 0.0038 | 0.0000000 | 0.0038 | 0.0039 | 20 | 0.0005 | 0.0005 | 0.0005 | 0.0025 | 0.0049 | 0.0051 | 8.4 | 8.4 |
| text-n1000 | primordial | 20 | 0.0072 | 0.0000000 | 0.0072 | 0.0074 | 20 | 0.0037 | 0.0038 | 0.0037 | 0.0041 | 0.0082 | 0.0086 | 8.5 | 8.6 |
| text-n1000 | rust | 20 | 0.0018 | 0.0000000 | 0.0018 | 0.0019 | 20 | 0.0002 | 0.0002 | 0.0002 | 0.0005 | 0.0028 | 0.0030 | 2.4 | 2.4 |
| text-n10000 | primordial | 20 | 0.0445 | 0.0000002 | 0.0444 | 0.0451 | 20 | 0.0374 | 0.0382 | 0.0374 | 0.0413 | 0.0455 | 0.0469 | 11.9 | 12.1 |
| text-n10000 | rust | 20 | 0.0056 | 0.0000000 | 0.0055 | 0.0057 | 20 | 0.0020 | 0.0021 | 0.0020 | 0.0042 | 0.0066 | 0.0069 | 5.0 | 5.0 |
| text-n100000 | primordial | 20 | 0.4119 | 0.0000119 | 0.4116 | 0.4170 | 20 | 0.3703 | 0.3758 | 0.3703 | 0.4085 | 0.4136 | 0.4186 | 46.6 | 46.7 |
| text-n100000 | rust | 20 | 0.0431 | 0.0000003 | 0.0430 | 0.0441 | 20 | 0.0204 | 0.0210 | 0.0204 | 0.0417 | 0.0444 | 0.0456 | 36.0 | 36.0 |
| durable-n10 | primordial | 20 | 0.0171 | 0.0000007 | 0.0167 | 0.0185 | 20 | 0.0122 | 0.0138 | 0.0182 | 0.0125 | 0.0246 | 0.0429 | 9.2 | 9.3 |
| durable-n10 | rust | 20 | 0.0150 | 0.0000006 | 0.0146 | 0.0164 | 20 | 0.0112 | 0.0128 | 0.0162 | 0.0115 | 0.0214 | 0.0378 | 3.3 | 3.4 |
| durable-n100 | primordial | 20 | 0.7035 | 0.0000490 | 0.7021 | 0.7132 | 20 | 0.6960 | 0.7071 | 0.7701 | 0.6979 | 0.7785 | 2.0444 | 15.7 | 15.8 |
| durable-n100 | rust | 20 | 0.1287 | 0.0000085 | 0.1277 | 0.1343 | 20 | 0.1236 | 0.1302 | 0.1613 | 0.1245 | 0.1681 | 0.2198 | 4.3 | 4.4 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 2.065 [2.032, 2.097] | provisional meaningful difference | 21.842 [19.011, 24.866] | 22.878 [22.160, 23.601] | 1.601 [1.568, 1.635] | 3.600 [3.596, 3.606] | yes |
| ints-n10000 | 2.441 [2.384, 2.494] | provisional meaningful difference | 25.165 [24.479, 25.870] | 26.146 [25.610, 26.825] | 1.882 [1.839, 1.923] | 3.236 [3.232, 3.240] | yes |
| ints-n100000 | 3.916 [3.859, 3.963] | provisional meaningful difference | 27.780 [27.206, 28.398] | 27.711 [27.138, 28.344] | 3.262 [3.209, 3.306] | 1.980 [1.978, 1.981] | yes |
| lists-n1000 | 2.239 [2.199, 2.278] | provisional meaningful difference | 23.059 [22.086, 24.145] | 28.501 [27.377, 29.679] | 1.740 [1.698, 1.781] | 3.852 [3.842, 3.863] | yes |
| lists-n10000 | 3.417 [3.350, 3.484] | provisional meaningful difference | 39.354 [38.341, 40.383] | 40.274 [39.491, 41.088] | 2.508 [2.471, 2.548] | 3.773 [3.767, 3.779] | yes |
| lists-n100000 | 7.409 [7.336, 7.487] | provisional meaningful difference | 43.453 [42.775, 44.168] | 43.440 [42.744, 44.163] | 6.006 [5.925, 6.100] | 2.597 [2.594, 2.600] | yes |
| text-n1000 | 4.021 [3.938, 4.104] | provisional meaningful difference | 17.301 [17.007, 17.543] | 17.429 [17.159, 17.662] | 2.940 [2.867, 3.012] | 3.589 [3.580, 3.598] | yes |
| text-n10000 | 8.006 [7.933, 8.069] | provisional meaningful difference | 18.369 [18.104, 18.607] | 18.365 [18.103, 18.600] | 6.812 [6.553, 6.996] | 2.403 [2.397, 2.410] | yes |
| text-n100000 | 9.557 [9.499, 9.617] | provisional meaningful difference | 18.080 [17.948, 18.210] | 18.079 [17.947, 18.209] | 9.285 [9.232, 9.344] | 1.293 [1.292, 1.294] | yes |
| durable-n10 | 1.143 [1.113, 1.169] | provisional meaningful difference | 1.089 [1.052, 1.122] | 1.106 [0.983, 1.220] | 1.090 [0.988, 1.184] | 2.749 [2.732, 2.766] | no |
| durable-n100 | 5.467 [5.422, 5.508] | provisional meaningful difference | 5.597 [5.550, 5.641] | 6.394 [5.529, 7.401] | 6.221 [5.383, 7.208] | 3.644 [3.624, 3.665] | yes |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **4.123 [4.100, 4.144]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`), reported separately: **2.500 [2.467, 2.532]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **24.730 [24.324, 25.127]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`): **2.468 [2.426, 2.510]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: FAIL.** Measured compute geometric-mean CPU ratio 4.123 [4.100, 4.144] and measured-kernel ratio 24.730 [24.324, 25.127] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 2.500 [2.467, 2.532], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Reasons:

- 1 catalogued case(s) failed correctness or timing: durable-n1000
- compute geometric-mean CPU ratio 4.123 is above the provisional 1.25x
- valid compute case(s) above the 2x per-case bound: ints-n1000 2.07x, ints-n10000 2.44x, ints-n100000 3.92x, lists-n1000 2.24x, lists-n10000 3.42x, lists-n100000 7.41x, text-n1000 4.02x, text-n10000 8.01x, text-n100000 9.56x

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
