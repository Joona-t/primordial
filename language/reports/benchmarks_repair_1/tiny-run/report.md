# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-10-27T02:02:42+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `tiny`, seed 26026, 2 measured pairs after 1 warm-up pairs per case, 60 s timeout per run.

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
- runtime sources SHA-256: `1c21b5f51caeb29125deeac8ff29d36924fc1bf27b8bec78cb30d4a42bec7398`; path remap: `{"/private/tmp/benchmarks_repair_1/scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "/private/tmp/primordial-native-readiness/target/program-build": "/primordial-build/program", "~/.cargo/registry/src": "/primordial-build/registry"}`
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
| bench-durable | `f9f52c30ee5dd9fc260d8302afc8265012be620d8275bac55325c19826020cf6` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c9990c21f79d69e8 -C extra-filename=-a985f19671013340 --out-dir /private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps --extern libc=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-ints | `d16181f3163804941b1862eb738dd538c4c68979509c3422e53a4eb85a8cf6f1` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=87bed1da77ba6fd5 -C extra-filename=-8dac4ea10e3be917 --out-dir /private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps --extern libc=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-lists | `b5b92ee2627c61c45e2496c24e3d53bc58833fec08ff285276c638f01620e875` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=ca26bc7daeb95109 -C extra-filename=-194a1612c9fd367c --out-dir /private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps --extern libc=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-text | `ea14c96a9793a6861f9069fc3d4a2a288a8ddfb1366be593b9044c9d71ebbe78` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=b9463d1198f5b9d7 -C extra-filename=-828685d41efc5b51 --out-dir /private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps --extern libc=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/benchmarks_repair_1/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |

## Correctness (before timing)

Goldens were computed independently in `goldens.py` from the generated inputs before any candidate ran. Every case, timed or not, was checked for both candidates; durable stores were additionally checked by direct SQLite queries. The Python reference interpreter was run on the smallest timed size of each family and on every non-timed case as supplemental agreement.

| case | size | timed | input SHA-256 | primordial | rust | reference | valid |
|---|---|---|---|---|---|---|---|
| ints-n8 | 8 | yes | `d18962796e58a540` | ok | ok | ok | yes |
| ints-n32 | 32 | yes | `6ede0bc0ace961df` | ok | ok | not run | yes |
| ints-startup | 0 | yes | `8138e5e9bb95f27b` | ok | ok | ok | yes |
| lists-n8 | 8 | yes | `47ca6ae48c1ef946` | ok | ok | ok | yes |
| lists-n32 | 32 | yes | `bc20a08336549a98` | ok | ok | not run | yes |
| lists-startup | 0 | yes | `8138e5e9bb95f27b` | ok | ok | ok | yes |
| text-n4 | 4 | yes | `b3b0928be8adfc13` | ok | ok | ok | yes |
| text-n16 | 16 | yes | `671f05e41ef10112` | ok | ok | not run | yes |
| text-startup | 0 | yes | `3d1d6716db63b77a` | ok | ok | ok | yes |
| durable-n2 | 2 | yes | `1904992349a6073e` | ok | ok | ok | yes |
| durable-n4 | 4 | yes | `df2d16c1b85fca0a` | ok | ok | not run | yes |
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
| ints-startup | primordial | 2 | 0.0029 | 0.0031 | 0.0041 | 6.8 |
| ints-startup | rust | 2 | 0.0014 | 0.0015 | 0.0024 | 1.8 |
| lists-startup | primordial | 2 | 0.0030 | 0.0033 | 0.0042 | 7.2 |
| lists-startup | rust | 2 | 0.0013 | 0.0015 | 0.0024 | 1.9 |
| text-startup | primordial | 2 | 0.0034 | 0.0035 | 0.0045 | 8.0 |
| text-startup | rust | 2 | 0.0015 | 0.0015 | 0.0025 | 1.8 |
| durable-startup | primordial | 2 | 0.0048 | 0.0048 | 0.0067 | 8.3 |
| durable-startup | rust | 2 | 0.0035 | 0.0036 | 0.0055 | 2.7 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n8 | primordial | 2 | 0.0030 | 0.0000001 | 0.0029 | 0.0032 | 2 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0039 | 0.0043 | 6.9 | 6.9 |
| ints-n8 | rust | 2 | 0.0015 | 0.0000000 | 0.0014 | 0.0016 | 2 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0026 | 0.0028 | 1.9 | 1.9 |
| ints-n32 | primordial | 2 | 0.0031 | 0.0000000 | 0.0029 | 0.0032 | 2 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0039 | 0.0044 | 6.9 | 7.0 |
| ints-n32 | rust | 2 | 0.0015 | 0.0000000 | 0.0013 | 0.0016 | 2 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0024 | 0.0025 | 1.9 | 1.9 |
| lists-n8 | primordial | 2 | 0.0031 | 0.0000000 | 0.0031 | 0.0031 | 2 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0042 | 0.0042 | 7.3 | 7.3 |
| lists-n8 | rust | 2 | 0.0015 | 0.0000000 | 0.0015 | 0.0016 | 2 | 0.0000 | 0.0000 | 0.0000 | 0.0002 | 0.0024 | 0.0025 | 1.9 | 1.9 |
| lists-n32 | primordial | 2 | 0.0032 | 0.0000000 | 0.0031 | 0.0033 | 2 | 0.0001 | 0.0001 | 0.0001 | 0.0000 | 0.0041 | 0.0043 | 7.4 | 7.4 |
| lists-n32 | rust | 2 | 0.0016 | 0.0000000 | 0.0015 | 0.0016 | 2 | 0.0000 | 0.0000 | 0.0000 | 0.0002 | 0.0025 | 0.0025 | 1.9 | 1.9 |
| text-n4 | primordial | 2 | 0.0038 | 0.0000000 | 0.0038 | 0.0038 | 2 | 0.0001 | 0.0001 | 0.0001 | 0.0004 | 0.0047 | 0.0049 | 8.2 | 8.2 |
| text-n4 | rust | 2 | 0.0014 | 0.0000000 | 0.0014 | 0.0015 | 2 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0024 | 0.0025 | 1.9 | 1.9 |
| text-n16 | primordial | 2 | 0.0041 | 0.0000000 | 0.0040 | 0.0041 | 2 | 0.0004 | 0.0004 | 0.0004 | 0.0006 | 0.0052 | 0.0055 | 8.3 | 8.3 |
| text-n16 | rust | 2 | 0.0015 | 0.0000000 | 0.0015 | 0.0015 | 2 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0026 | 0.0026 | 1.9 | 1.9 |
| durable-n2 | primordial | 2 | 0.0075 | 0.0000000 | 0.0074 | 0.0075 | 2 | 0.0026 | 0.0027 | 0.0030 | 0.0026 | 0.0098 | 0.0101 | 8.9 | 8.9 |
| durable-n2 | rust | 2 | 0.0062 | 0.0000001 | 0.0060 | 0.0063 | 2 | 0.0025 | 0.0028 | 0.0028 | 0.0024 | 0.0084 | 0.0087 | 3.0 | 3.1 |
| durable-n4 | primordial | 2 | 0.0100 | 0.0000000 | 0.0099 | 0.0101 | 2 | 0.0051 | 0.0053 | 0.0059 | 0.0051 | 0.0127 | 0.0131 | 8.8 | 9.0 |
| durable-n4 | rust | 2 | 0.0085 | 0.0000001 | 0.0083 | 0.0088 | 2 | 0.0048 | 0.0053 | 0.0055 | 0.0048 | 0.0111 | 0.0116 | 3.2 | 3.2 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n8 | 2.009 [1.791, 2.250] | provisional meaningful difference | 51.000 [22.000, inf] | 25.077 [18.066, 35.407] | 1.528 [1.391, 1.680] | 3.706 [3.697, 3.714] | yes |
| ints-n32 | 2.077 [1.789, 2.432] | provisional meaningful difference | 89.000 [46.000, inf] | 43.584 [34.595, 57.312] | 1.686 [1.573, 1.801] | 3.739 [3.731, 3.748] | yes |
| lists-n8 | 2.003 [1.969, 2.038] | provisional meaningful difference | 41.000 [41.000, 41.000] | 28.856 [27.445, 30.445] | 1.742 [1.712, 1.775] | 3.908 [3.908, 3.908] | yes |
| lists-n32 | 2.028 [2.017, 2.039] | provisional meaningful difference | 36.000 [31.000, 43.500] | 48.078 [38.685, 62.167] | 1.683 [1.633, 1.732] | 3.929 [3.925, 3.933] | yes |
| text-n4 | 2.675 [2.577, 2.781] | provisional meaningful difference | 47.500 [47.333, 47.667] | 41.215 [38.996, 43.718] | 1.979 [1.894, 2.068] | 4.399 [4.387, 4.412] | yes |
| text-n16 | 2.707 [2.630, 2.786] | provisional meaningful difference | 53.375 [48.556, 59.571] | 58.962 [57.620, 60.204] | 2.061 [1.992, 2.132] | 4.479 [4.479, 4.479] | yes |
| durable-n2 | 1.214 [1.172, 1.258] | provisional meaningful difference | 1.013 [0.941, 1.095] | 1.030 [0.961, 1.106] | 1.157 [1.119, 1.197] | 2.918 [2.903, 2.933] | no |
| durable-n4 | 1.169 [1.124, 1.217] | provisional meaningful difference | 1.025 [0.960, 1.097] | 1.051 [0.988, 1.119] | 1.136 [1.092, 1.182] | 2.810 [2.782, 2.838] | no |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n8`, `ints-n32`, `lists-n8`, `lists-n32`, `text-n4`, `text-n16`): **2.229 [2.129, 2.341]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n2`, `durable-n4`), reported separately: **1.191 [1.147, 1.237]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n8`, `ints-n32`, `lists-n8`, `lists-n32`, `text-n4`, `text-n16`): **50.701 [39.197, inf]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n2`, `durable-n4`): **1.019 [0.950, 1.096]**.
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
