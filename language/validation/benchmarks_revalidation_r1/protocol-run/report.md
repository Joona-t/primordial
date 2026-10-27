# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-10-27T02:39:20+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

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

- toolchain: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)`; flags at run time: `--json --input-file <file> --fuel 1000000000000 --timing`
- runtime sources SHA-256: `1c21b5f51caeb29125deeac8ff29d36924fc1bf27b8bec78cb30d4a42bec7398`; path remap: `{"/private/tmp/benchmarks_revalidation_r1/scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "/private/tmp/primordial-native-readiness/target/program-build": "/primordial-build/program", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b; timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `723bf74b0b0e850cf1168a7f4476769344f6af5e51ae069b8e3146a7c8da52fa` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `af81fa956c670418005d7c45a16d9a46b213067db17b0b8ac5ea00981a8204c7` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `3ea895c046e3e6350813fe003a47ab83e879f0a3e3a6cd7d36c560fed1d6f30f` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `b71e7eba277df6558ac18f1872472bd315ca71ab5063cce97e7c2d840de30d5b` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `f9f52c30ee5dd9fc260d8302afc8265012be620d8275bac55325c19826020cf6` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c9990c21f79d69e8 -C extra-filename=-a985f19671013340 --out-dir /private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps --extern libc=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-ints | `d16181f3163804941b1862eb738dd538c4c68979509c3422e53a4eb85a8cf6f1` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=87bed1da77ba6fd5 -C extra-filename=-8dac4ea10e3be917 --out-dir /private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps --extern libc=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-lists | `b5b92ee2627c61c45e2496c24e3d53bc58833fec08ff285276c638f01620e875` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=ca26bc7daeb95109 -C extra-filename=-194a1612c9fd367c --out-dir /private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps --extern libc=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-text | `ea14c96a9793a6861f9069fc3d4a2a288a8ddfb1366be593b9044c9d71ebbe78` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=b9463d1198f5b9d7 -C extra-filename=-828685d41efc5b51 --out-dir /private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps --extern libc=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |

## Correctness (before timing)

Goldens were computed independently in `goldens.py` from the generated inputs before any candidate ran. Every case, timed or not, was checked for both candidates; durable stores were additionally checked by direct SQLite queries. The Python reference interpreter was run on the smallest timed size of each family and on every non-timed case as supplemental agreement.

| case | size | timed | input SHA-256 | primordial | rust | reference | valid |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 1000 | yes | `ec733d7e05af5384` | ok | ok | ok | yes |
| ints-n10000 | 10000 | yes | `31f4c950451e087c` | ok | ok | not run | yes |
| ints-n100000 | 100000 | yes | `95694f4a82400dbe` | FAIL: output differs: observed {"status": "error", "code": "E_LIMIT"} | ok | not run | **no** |
| ints-startup | 0 | yes | `8138e5e9bb95f27b` | ok | ok | ok | yes |
| lists-n1000 | 1000 | yes | `9e1fabbece208573` | ok | ok | ok | yes |
| lists-n10000 | 10000 | yes | `59df75f18b401bc1` | ok | ok | not run | yes |
| lists-n100000 | 100000 | yes | `27b1a7c16e04dbeb` | FAIL: output differs: observed {"status": "error", "code": "E_LIMIT"} | ok | not run | **no** |
| lists-startup | 0 | yes | `8138e5e9bb95f27b` | ok | ok | ok | yes |
| text-n1000 | 1000 | yes | `a09504829cd81fc0` | ok | ok | ok | yes |
| text-n10000 | 10000 | yes | `2a45f3d8d2823ad7` | ok | ok | not run | yes |
| text-n100000 | 100000 | yes | `0fdede3edf182c21` | FAIL: output differs: observed {"status": "error", "code": "E_LIMIT"} | ok | not run | **no** |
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

- `ints-n100000`: primordial: output differs: observed {"status": "error", "code": "E_LIMIT"}
- `lists-n100000`: primordial: output differs: observed {"status": "error", "code": "E_LIMIT"}
- `text-n100000`: primordial: output differs: observed {"status": "error", "code": "E_LIMIT"}

## Startup-only cost (empty input, same binaries)

| case | candidate | n | CPU p50 s | CPU p95 s | wall p50 s | peak RSS p50 MiB |
|---|---|---|---|---|---|---|
| ints-startup | primordial | 20 | 0.0035 | 0.0038 | 0.0049 | 6.8 |
| ints-startup | rust | 20 | 0.0017 | 0.0020 | 0.0030 | 1.8 |
| lists-startup | primordial | 20 | 0.0034 | 0.0037 | 0.0046 | 7.3 |
| lists-startup | rust | 20 | 0.0016 | 0.0019 | 0.0028 | 1.9 |
| text-startup | primordial | 20 | 0.0038 | 0.0040 | 0.0051 | 8.0 |
| text-startup | rust | 20 | 0.0016 | 0.0018 | 0.0028 | 1.8 |
| durable-startup | primordial | 20 | 0.0047 | 0.0049 | 0.0068 | 8.4 |
| durable-startup | rust | 20 | 0.0035 | 0.0037 | 0.0056 | 2.7 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0042 | 0.0000000 | 0.0042 | 0.0045 | 20 | 0.0007 | 0.0008 | 0.0007 | 0.0007 | 0.0056 | 0.0059 | 7.2 | 7.3 |
| ints-n1000 | rust | 20 | 0.0017 | 0.0000000 | 0.0016 | 0.0020 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0029 | 0.0034 | 2.0 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0107 | 0.0000001 | 0.0107 | 0.0111 | 20 | 0.0068 | 0.0070 | 0.0068 | 0.0072 | 0.0123 | 0.0129 | 8.8 | 8.9 |
| ints-n10000 | rust | 20 | 0.0020 | 0.0000000 | 0.0020 | 0.0023 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0002 | 0.0034 | 0.0037 | 2.4 | 2.4 |
| lists-n1000 | primordial | 20 | 0.0057 | 0.0000000 | 0.0057 | 0.0059 | 20 | 0.0019 | 0.0020 | 0.0019 | 0.0023 | 0.0072 | 0.0074 | 7.8 | 7.9 |
| lists-n1000 | rust | 20 | 0.0018 | 0.0000000 | 0.0017 | 0.0021 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0030 | 0.0034 | 2.0 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0220 | 0.0000006 | 0.0217 | 0.0235 | 20 | 0.0177 | 0.0189 | 0.0177 | 0.0183 | 0.0233 | 0.0254 | 10.3 | 10.4 |
| lists-n10000 | rust | 20 | 0.0020 | 0.0000000 | 0.0020 | 0.0024 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0004 | 0.0034 | 0.0037 | 2.5 | 2.5 |
| text-n1000 | primordial | 20 | 0.0274 | 0.0000003 | 0.0272 | 0.0276 | 20 | 0.0229 | 0.0234 | 0.0230 | 0.0234 | 0.0289 | 0.0296 | 9.1 | 9.3 |
| text-n1000 | rust | 20 | 0.0022 | 0.0000000 | 0.0022 | 0.0023 | 20 | 0.0002 | 0.0002 | 0.0002 | 0.0006 | 0.0035 | 0.0038 | 2.4 | 2.4 |
| text-n10000 | primordial | 20 | 0.2405 | 0.0000088 | 0.2406 | 0.2440 | 20 | 0.2330 | 0.2364 | 0.2339 | 0.2368 | 0.2430 | 0.2465 | 14.0 | 14.2 |
| text-n10000 | rust | 20 | 0.0064 | 0.0000000 | 0.0064 | 0.0067 | 20 | 0.0022 | 0.0024 | 0.0023 | 0.0048 | 0.0078 | 0.0082 | 5.0 | 5.0 |
| durable-n10 | primordial | 20 | 0.0200 | 0.0000001 | 0.0199 | 0.0206 | 20 | 0.0145 | 0.0152 | 0.0171 | 0.0152 | 0.0248 | 0.0258 | 9.1 | 9.2 |
| durable-n10 | rust | 20 | 0.0166 | 0.0000001 | 0.0166 | 0.0171 | 20 | 0.0126 | 0.0131 | 0.0147 | 0.0131 | 0.0209 | 0.0214 | 3.4 | 3.4 |
| durable-n100 | primordial | 20 | 0.3629 | 0.0038609 | 0.3693 | 0.4297 | 20 | 0.3559 | 0.4192 | 0.3996 | 0.3647 | 0.4175 | 0.5637 | 15.8 | 15.9 |
| durable-n100 | rust | 20 | 0.1767 | 0.0008575 | 0.1853 | 0.2157 | 20 | 0.1769 | 0.2070 | 0.2151 | 0.1818 | 0.2262 | 0.3051 | 4.4 | 4.5 |
| durable-n1000 | primordial | 20 | 15.0271 | 0.4056659 | 14.7978 | 16.1342 | 20 | 14.7711 | 16.1074 | 17.2387 | 14.7931 | 17.2684 | 19.1482 | 28.5 | 29.4 |
| durable-n1000 | rust | 20 | 1.4454 | 0.0331353 | 1.3801 | 1.7566 | 20 | 1.3712 | 1.7443 | 1.9682 | 1.3766 | 1.9800 | 3.4150 | 9.2 | 9.6 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 2.456 [2.351, 2.575] | provisional meaningful difference | 162.420 [144.020, 185.141] | 155.843 [135.766, 173.169] | 1.889 [1.814, 1.973] | 3.686 [3.678, 3.695] | yes |
| ints-n10000 | 5.358 [5.140, 5.604] | provisional meaningful difference | 188.275 [177.595, 195.712] | 189.870 [174.993, 199.315] | 3.668 [3.565, 3.781] | 3.634 [3.626, 3.641] | yes |
| lists-n1000 | 3.253 [3.116, 3.403] | provisional meaningful difference | 218.547 [211.335, 226.410] | 229.526 [223.530, 236.316] | 2.330 [2.240, 2.432] | 4.012 [4.007, 4.017] | yes |
| lists-n10000 | 10.832 [10.382, 11.276] | provisional meaningful difference | 276.730 [268.401, 283.891] | 280.132 [270.040, 291.195] | 7.111 [6.835, 7.404] | 4.180 [4.176, 4.186] | yes |
| text-n1000 | 12.441 [12.064, 12.827] | provisional meaningful difference | 97.118 [94.778, 99.365] | 97.239 [94.307, 99.882] | 8.224 [7.990, 8.495] | 3.853 [3.839, 3.867] | yes |
| text-n10000 | 37.389 [37.014, 37.826] | provisional meaningful difference | 102.874 [101.673, 104.176] | 102.654 [101.252, 104.176] | 30.809 [30.446, 31.291] | 2.836 [2.830, 2.841] | yes |
| durable-n10 | 1.206 [1.196, 1.218] | provisional meaningful difference | 1.157 [1.144, 1.170] | 1.177 [1.164, 1.190] | 1.190 [1.179, 1.201] | 2.713 [2.700, 2.725] | no |
| durable-n100 | 2.054 [2.005, 2.107] | provisional meaningful difference | 2.069 [2.018, 2.122] | 1.938 [1.856, 2.019] | 1.944 [1.873, 2.026] | 3.598 [3.581, 3.615] | yes |
| durable-n1000 | 10.396 [9.923, 10.768] | provisional meaningful difference | 10.445 [9.969, 10.819] | 7.875 [7.090, 8.684] | 7.837 [7.063, 8.641] | 3.055 [3.013, 3.094] | yes |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `lists-n1000`, `lists-n10000`, `text-n1000`, `text-n10000`): **7.744 [7.622, 7.865]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **2.954 [2.903, 3.001]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `lists-n1000`, `lists-n10000`, `text-n1000`, `text-n10000`): **162.595 [158.734, 166.351]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **2.924 [2.875, 2.972]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Limitations and disclosures

- Other agents were running builds and tests on this machine concurrently while these timings were taken; the machine was not quiet. Timings are reported as taken and none were deleted.
- Cache policy: warm OS cache (the same input files are read repeatedly); a fresh writable SQLite store per durable run; no cold-cache control is claimed.
- The 512 MiB memory budget is not enforced by the operating system in this harness (macOS does not honour RLIMIT_AS reliably); peak RSS is recorded for every run and runs above the budget are flagged.
- The 60 s timeout is enforced by a harness watchdog (SIGKILL) and reported as a failed run.
- Kernel CPU and wall are measured in-process: both candidates run with `--timing` and report CLOCK_PROCESS_CPUTIME_ID and monotonic-clock deltas around the kernel (typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized) on stderr. Process start-up, IR verification, host JSON parsing and output printing are outside the kernel. The derived figure (full-process CPU minus the candidate's startup-case p50) is kept beside it as a cross-check and labelled derived.
- Both Primordial engines refuse a host input file above 1 MiB (E_LIMIT); cases whose input exceeds that bound fail correctness at the host boundary and are reported as failed, not worked around.
- Primordial threads iteration through range recursion (the language has no loops) and journals every durable operation with a model-call intent whose identity embeds the full run inputs; the Rust baselines loop and store an input hash in the intent row. Hashing, admission, closure validation, transaction shape, `synchronous=FULL` and receipts are the same. This structural difference is disclosed, not corrected.
- The two clean build roots share the Cargo target cache named by PRIMORDIAL_CARGO_TARGET_DIR (the staged runtime crate is identical for every root); they do not use separate fresh target directories.
- No model or network wait is measured anywhere: the derive adapter is the in-process offline extractive stub.

All samples, receipts, hashes and per-run exit codes are in `report.json` next to this file.
