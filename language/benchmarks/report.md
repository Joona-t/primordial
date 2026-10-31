# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-10-31T10:34:58+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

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
- runtime sources SHA-256: `fc2f76bbd7a0714119bf99f625116f09dfeed32eb5351abae3820309a4eba264`; path remap: `{"/private/tmp/quiet_bench_r1/protocol-scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/quiet_bench_r1/protocol-scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `3e314acf3b752d5c4b1e86ed77d618f9b3024fa43d99c0c1279ebf59bbfc45ca` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `10a0d3a94edc961bf566c771b5509d48465396980c6fb43c3cac89a537dde0bb` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `58033b86443217c639ea91d6729ba955248df9570632ecf488c6c9f6ca2a10c5` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `c0e863aa696bd75a8a0fbf345c5d5628e0cee7ebbf83d3dfb26e82280d26c432` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `31653022aae156b819c631aca34aa41475ef494edbce59c2a9e89a3ac6078bed` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c9990c21f79d69e8 -C extra-filename=-a985f19671013340 --out-dir /private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-ints | `62b804cf4f79cfe3452ae26452b4e0e1f1de24a91ca45ff01cd307d8ced566e5` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=87bed1da77ba6fd5 -C extra-filename=-8dac4ea10e3be917 --out-dir /private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-lists | `e4f7a78892fd4bcbab7495e0522e2cc2e135470b3b9be4ff90853f77e37c6619` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=ca26bc7daeb95109 -C extra-filename=-194a1612c9fd367c --out-dir /private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-text | `c9794a406e928b93ce13ffad0ba5289df5b13a8350c95f908d1bdf19bd095915` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=b9463d1198f5b9d7 -C extra-filename=-828685d41efc5b51 --out-dir /private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/quiet_bench_r1/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |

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
| ints-startup | primordial | 20 | 0.0025 | 0.0026 | 0.0036 | 6.9 |
| ints-startup | rust | 20 | 0.0013 | 0.0013 | 0.0023 | 1.8 |
| lists-startup | primordial | 20 | 0.0027 | 0.0028 | 0.0038 | 7.2 |
| lists-startup | rust | 20 | 0.0013 | 0.0013 | 0.0024 | 1.9 |
| text-startup | primordial | 20 | 0.0032 | 0.0036 | 0.0043 | 8.0 |
| text-startup | rust | 20 | 0.0013 | 0.0015 | 0.0024 | 1.9 |
| durable-startup | primordial | 20 | 0.0061 | 0.0110 | 0.0084 | 8.5 |
| durable-startup | rust | 20 | 0.0047 | 0.0062 | 0.0072 | 2.7 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0026 | 0.0000000 | 0.0026 | 0.0027 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0001 | 0.0038 | 0.0039 | 7.0 | 7.1 |
| ints-n1000 | rust | 20 | 0.0013 | 0.0000000 | 0.0013 | 0.0014 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0023 | 0.0025 | 2.0 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0036 | 0.0000000 | 0.0036 | 0.0037 | 20 | 0.0008 | 0.0008 | 0.0008 | 0.0011 | 0.0048 | 0.0049 | 7.8 | 7.9 |
| ints-n10000 | rust | 20 | 0.0015 | 0.0000000 | 0.0015 | 0.0015 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0002 | 0.0025 | 0.0026 | 2.4 | 2.4 |
| ints-n100000 | primordial | 20 | 0.0137 | 0.0000000 | 0.0138 | 0.0139 | 20 | 0.0081 | 0.0083 | 0.0081 | 0.0113 | 0.0150 | 0.0152 | 16.5 | 16.6 |
| ints-n100000 | rust | 20 | 0.0035 | 0.0000000 | 0.0035 | 0.0035 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0022 | 0.0046 | 0.0048 | 8.3 | 8.3 |
| lists-n1000 | primordial | 20 | 0.0029 | 0.0000000 | 0.0029 | 0.0030 | 20 | 0.0002 | 0.0002 | 0.0002 | 0.0003 | 0.0040 | 0.0041 | 7.5 | 7.6 |
| lists-n1000 | rust | 20 | 0.0013 | 0.0000000 | 0.0013 | 0.0013 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0023 | 0.0024 | 2.0 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0052 | 0.0000000 | 0.0052 | 0.0054 | 20 | 0.0022 | 0.0023 | 0.0022 | 0.0026 | 0.0063 | 0.0065 | 9.2 | 9.2 |
| lists-n10000 | rust | 20 | 0.0015 | 0.0000000 | 0.0015 | 0.0016 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0002 | 0.0026 | 0.0027 | 2.5 | 2.5 |
| lists-n100000 | primordial | 20 | 0.0283 | 0.0000000 | 0.0282 | 0.0286 | 20 | 0.0222 | 0.0224 | 0.0222 | 0.0255 | 0.0295 | 0.0299 | 21.7 | 21.8 |
| lists-n100000 | rust | 20 | 0.0037 | 0.0000000 | 0.0037 | 0.0038 | 20 | 0.0005 | 0.0005 | 0.0005 | 0.0025 | 0.0048 | 0.0050 | 8.4 | 8.4 |
| text-n1000 | primordial | 20 | 0.0072 | 0.0000000 | 0.0072 | 0.0073 | 20 | 0.0037 | 0.0038 | 0.0037 | 0.0040 | 0.0083 | 0.0085 | 8.7 | 8.8 |
| text-n1000 | rust | 20 | 0.0018 | 0.0000000 | 0.0017 | 0.0018 | 20 | 0.0002 | 0.0002 | 0.0002 | 0.0004 | 0.0028 | 0.0030 | 2.4 | 2.4 |
| text-n10000 | primordial | 20 | 0.0448 | 0.0000001 | 0.0447 | 0.0453 | 20 | 0.0377 | 0.0383 | 0.0377 | 0.0415 | 0.0459 | 0.0467 | 12.2 | 12.3 |
| text-n10000 | rust | 20 | 0.0056 | 0.0000000 | 0.0056 | 0.0056 | 20 | 0.0021 | 0.0021 | 0.0021 | 0.0042 | 0.0067 | 0.0069 | 5.0 | 5.0 |
| text-n100000 | primordial | 20 | 0.4133 | 0.0000248 | 0.4119 | 0.4176 | 20 | 0.3705 | 0.3760 | 0.3706 | 0.4087 | 0.4134 | 0.4192 | 46.8 | 46.9 |
| text-n100000 | rust | 20 | 0.0435 | 0.0000002 | 0.0435 | 0.0445 | 20 | 0.0208 | 0.0212 | 0.0208 | 0.0422 | 0.0450 | 0.0459 | 36.0 | 36.0 |
| durable-n10 | primordial | 20 | 0.0166 | 0.0000004 | 0.0163 | 0.0174 | 20 | 0.0119 | 0.0129 | 0.0143 | 0.0102 | 0.0208 | 0.0216 | 9.3 | 9.3 |
| durable-n10 | rust | 20 | 0.0152 | 0.0000003 | 0.0150 | 0.0160 | 20 | 0.0119 | 0.0129 | 0.0139 | 0.0103 | 0.0188 | 0.0198 | 3.4 | 3.4 |
| durable-n100 | primordial | 20 | 0.1963 | 0.0000115 | 0.1951 | 0.2026 | 20 | 0.1889 | 0.1966 | 0.2252 | 0.1890 | 0.2332 | 0.2471 | 15.6 | 15.7 |
| durable-n100 | rust | 20 | 0.1281 | 0.0000083 | 0.1278 | 0.1321 | 20 | 0.1241 | 0.1282 | 0.1513 | 0.1231 | 0.1575 | 0.1687 | 4.3 | 4.4 |
| durable-n1000 | primordial | 20 | 9.8524 | 0.6740584 | 9.4509 | 11.5262 | 20 | 9.4312 | 11.4958 | 13.0166 | 9.4448 | 13.0390 | 15.7396 | 24.3 | 24.9 |
| durable-n1000 | rust | 20 | 1.4085 | 0.0233439 | 1.3520 | 1.7426 | 20 | 1.3438 | 1.7319 | 3.0568 | 1.3473 | 3.0677 | 4.4883 | 9.2 | 9.3 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 2.007 [1.968, 2.040] | provisional meaningful difference | 14.730 [13.608, 16.106] | 23.372 [22.477, 24.309] | 1.629 [1.586, 1.673] | 3.589 [3.582, 3.596] | yes |
| ints-n10000 | 2.448 [2.404, 2.488] | provisional meaningful difference | 24.755 [23.962, 25.538] | 25.845 [25.133, 26.522] | 1.889 [1.846, 1.940] | 3.208 [3.199, 3.219] | yes |
| ints-n100000 | 3.953 [3.913, 3.992] | provisional meaningful difference | 27.586 [27.039, 28.062] | 27.550 [26.989, 28.053] | 3.245 [3.194, 3.298] | 1.974 [1.972, 1.977] | yes |
| lists-n1000 | 2.275 [2.243, 2.310] | provisional meaningful difference | 24.559 [22.895, 26.641] | 29.015 [28.100, 29.997] | 1.724 [1.695, 1.754] | 3.808 [3.801, 3.815] | yes |
| lists-n10000 | 3.464 [3.410, 3.511] | provisional meaningful difference | 38.386 [36.908, 39.643] | 39.560 [38.044, 40.810] | 2.452 [2.394, 2.517] | 3.752 [3.747, 3.757] | yes |
| lists-n100000 | 7.611 [7.540, 7.684] | provisional meaningful difference | 43.289 [43.023, 43.610] | 43.235 [42.955, 43.561] | 6.168 [6.066, 6.269] | 2.589 [2.588, 2.591] | yes |
| text-n1000 | 4.112 [4.044, 4.183] | provisional meaningful difference | 17.531 [17.354, 17.706] | 17.673 [17.482, 17.856] | 2.913 [2.856, 2.969] | 3.679 [3.663, 3.694] | yes |
| text-n10000 | 8.058 [8.017, 8.098] | provisional meaningful difference | 18.133 [18.022, 18.240] | 18.122 [18.009, 18.229] | 6.897 [6.828, 6.967] | 2.456 [2.452, 2.460] | yes |
| text-n100000 | 9.495 [9.433, 9.570] | provisional meaningful difference | 17.844 [17.713, 17.997] | 17.853 [17.712, 18.027] | 9.223 [9.156, 9.309] | 1.300 [1.299, 1.301] | yes |
| durable-n10 | 1.093 [1.070, 1.118] | provisional meaningful difference | 1.008 [0.981, 1.038] | 1.034 [1.010, 1.059] | 1.097 [1.079, 1.116] | 2.757 [2.739, 2.775] | no |
| durable-n100 | 1.532 [1.512, 1.553] | provisional meaningful difference | 1.530 [1.509, 1.552] | 1.502 [1.458, 1.557] | 1.497 [1.455, 1.550] | 3.653 [3.636, 3.670] | no |
| durable-n1000 | 6.995 [6.831, 7.170] | provisional meaningful difference | 7.024 [6.860, 7.199] | 4.219 [3.775, 4.784] | 4.205 [3.764, 4.760] | 2.756 [2.644, 2.918] | yes |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **4.152 [4.134, 4.170]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **2.271 [2.243, 2.299]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **23.666 [23.367, 24.014]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **2.213 [2.182, 2.245]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: FAIL.** Measured compute geometric-mean CPU ratio 4.152 [4.134, 4.170] and measured-kernel ratio 23.666 [23.367, 24.014] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 2.271 [2.243, 2.299], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Reasons:

- compute geometric-mean CPU ratio 4.152 is above the provisional 1.25x
- valid compute case(s) above the 2x per-case bound: ints-n1000 2.01x, ints-n10000 2.45x, ints-n100000 3.95x, lists-n1000 2.28x, lists-n10000 3.46x, lists-n100000 7.61x, text-n1000 4.11x, text-n10000 8.06x, text-n100000 9.49x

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
