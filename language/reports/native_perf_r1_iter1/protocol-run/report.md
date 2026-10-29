# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-10-29T09:28:47+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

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
- runtime sources SHA-256: `f2824fec8525d7323ddd119925a84efdab238d7c5b828747e4d3f6ecd0bb89f9`; path remap: `{"/private/tmp/native_perf_r1/protocol-scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/native_perf_r1/protocol-scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `211551764a8c7b74faf5d9d360a94d17429456fc954f9ba1a314802b3a4353a8` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `ba70196d7a2851ce9cd04658c4649de263507b67ac4597c3741e4b5f0f0a2644` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `6fbdb9f79d07c3afd9e584839328f5ff8a57827cadeebf77d07a337b703f1ddd` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `58e3cfb959c22db8a00f591f3f19e9c0a2577bfe84f67872af9cef8ac83f75e3` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `31653022aae156b819c631aca34aa41475ef494edbce59c2a9e89a3ac6078bed` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c9990c21f79d69e8 -C extra-filename=-a985f19671013340 --out-dir /private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-ints | `62b804cf4f79cfe3452ae26452b4e0e1f1de24a91ca45ff01cd307d8ced566e5` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=87bed1da77ba6fd5 -C extra-filename=-8dac4ea10e3be917 --out-dir /private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-lists | `e4f7a78892fd4bcbab7495e0522e2cc2e135470b3b9be4ff90853f77e37c6619` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=ca26bc7daeb95109 -C extra-filename=-194a1612c9fd367c --out-dir /private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-text | `c9794a406e928b93ce13ffad0ba5289df5b13a8350c95f908d1bdf19bd095915` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=b9463d1198f5b9d7 -C extra-filename=-828685d41efc5b51 --out-dir /private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/native_perf_r1/protocol-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |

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
| ints-startup | primordial | 20 | 0.0034 | 0.0036 | 0.0047 | 6.9 |
| ints-startup | rust | 20 | 0.0017 | 0.0018 | 0.0027 | 1.8 |
| lists-startup | primordial | 20 | 0.0036 | 0.0038 | 0.0048 | 7.2 |
| lists-startup | rust | 20 | 0.0017 | 0.0019 | 0.0029 | 1.9 |
| text-startup | primordial | 20 | 0.0039 | 0.0043 | 0.0051 | 7.9 |
| text-startup | rust | 20 | 0.0017 | 0.0020 | 0.0029 | 1.9 |
| durable-startup | primordial | 20 | 0.0052 | 0.0058 | 0.0075 | 8.5 |
| durable-startup | rust | 20 | 0.0040 | 0.0047 | 0.0064 | 2.7 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0036 | 0.0000000 | 0.0036 | 0.0039 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0002 | 0.0048 | 0.0051 | 7.0 | 7.1 |
| ints-n1000 | rust | 20 | 0.0017 | 0.0000000 | 0.0018 | 0.0019 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0028 | 0.0031 | 2.0 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0046 | 0.0000000 | 0.0046 | 0.0049 | 20 | 0.0008 | 0.0009 | 0.0008 | 0.0012 | 0.0059 | 0.0061 | 7.8 | 7.9 |
| ints-n10000 | rust | 20 | 0.0019 | 0.0000000 | 0.0019 | 0.0021 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0002 | 0.0031 | 0.0033 | 2.4 | 2.4 |
| ints-n100000 | primordial | 20 | 0.0152 | 0.0000000 | 0.0151 | 0.0154 | 20 | 0.0083 | 0.0084 | 0.0083 | 0.0117 | 0.0167 | 0.0169 | 16.5 | 16.5 |
| ints-n100000 | rust | 20 | 0.0042 | 0.0000000 | 0.0042 | 0.0043 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0025 | 0.0055 | 0.0058 | 8.3 | 8.3 |
| lists-n1000 | primordial | 20 | 0.0040 | 0.0000000 | 0.0040 | 0.0044 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0004 | 0.0052 | 0.0055 | 7.6 | 7.6 |
| lists-n1000 | rust | 20 | 0.0018 | 0.0000000 | 0.0017 | 0.0020 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0029 | 0.0031 | 2.0 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0067 | 0.0000000 | 0.0066 | 0.0070 | 20 | 0.0025 | 0.0027 | 0.0025 | 0.0031 | 0.0079 | 0.0083 | 9.1 | 9.2 |
| lists-n10000 | rust | 20 | 0.0021 | 0.0000000 | 0.0021 | 0.0023 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0004 | 0.0032 | 0.0034 | 2.5 | 2.5 |
| lists-n100000 | primordial | 20 | 0.0325 | 0.0000001 | 0.0325 | 0.0330 | 20 | 0.0251 | 0.0254 | 0.0252 | 0.0289 | 0.0342 | 0.0345 | 21.4 | 22.5 |
| lists-n100000 | rust | 20 | 0.0045 | 0.0000000 | 0.0044 | 0.0046 | 20 | 0.0005 | 0.0006 | 0.0005 | 0.0027 | 0.0057 | 0.0060 | 8.4 | 8.4 |
| text-n1000 | primordial | 20 | 0.0090 | 0.0000000 | 0.0090 | 0.0092 | 20 | 0.0045 | 0.0046 | 0.0045 | 0.0050 | 0.0105 | 0.0109 | 8.7 | 8.8 |
| text-n1000 | rust | 20 | 0.0023 | 0.0000000 | 0.0023 | 0.0025 | 20 | 0.0002 | 0.0003 | 0.0002 | 0.0006 | 0.0034 | 0.0038 | 2.4 | 2.4 |
| text-n10000 | primordial | 20 | 0.0523 | 0.0000001 | 0.0523 | 0.0527 | 20 | 0.0438 | 0.0442 | 0.0442 | 0.0483 | 0.0541 | 0.0546 | 12.2 | 12.3 |
| text-n10000 | rust | 20 | 0.0066 | 0.0000000 | 0.0066 | 0.0067 | 20 | 0.0023 | 0.0024 | 0.0023 | 0.0049 | 0.0079 | 0.0082 | 5.0 | 5.0 |
| text-n100000 | primordial | 20 | 0.4806 | 0.0000032 | 0.4806 | 0.4827 | 20 | 0.4349 | 0.4373 | 0.4374 | 0.4766 | 0.4849 | 0.4872 | 46.8 | 46.9 |
| text-n100000 | rust | 20 | 0.0476 | 0.0000005 | 0.0474 | 0.0490 | 20 | 0.0222 | 0.0229 | 0.0223 | 0.0457 | 0.0493 | 0.0511 | 36.0 | 38.0 |
| durable-n10 | primordial | 20 | 0.0192 | 0.0000009 | 0.0189 | 0.0205 | 20 | 0.0133 | 0.0148 | 0.0160 | 0.0137 | 0.0239 | 0.0257 | 9.3 | 9.3 |
| durable-n10 | rust | 20 | 0.0174 | 0.0000003 | 0.0173 | 0.0182 | 20 | 0.0133 | 0.0140 | 0.0155 | 0.0133 | 0.0217 | 0.0226 | 3.3 | 3.4 |
| durable-n100 | primordial | 20 | 0.2283 | 0.0000120 | 0.2279 | 0.2336 | 20 | 0.2208 | 0.2263 | 0.2576 | 0.2227 | 0.2669 | 0.2741 | 15.7 | 15.9 |
| durable-n100 | rust | 20 | 0.1481 | 0.0000038 | 0.1475 | 0.1516 | 20 | 0.1429 | 0.1469 | 0.1722 | 0.1436 | 0.1788 | 0.1829 | 4.3 | 4.3 |
| durable-n1000 | primordial | 20 | 11.2450 | 0.7997081 | 11.0493 | 12.7302 | 20 | 11.0268 | 12.7003 | 14.3820 | 11.0441 | 14.4072 | 17.0439 | 25.4 | 25.9 |
| durable-n1000 | rust | 20 | 1.5822 | 0.0190300 | 1.5526 | 1.8764 | 20 | 1.5435 | 1.8646 | 2.4571 | 1.5486 | 2.4736 | 3.7091 | 9.2 | 9.6 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 2.069 [2.002, 2.141] | provisional meaningful difference | 23.036 [21.382, 25.104] | 21.727 [21.077, 22.383] | 1.696 [1.643, 1.747] | 3.605 [3.600, 3.612] | yes |
| ints-n10000 | 2.379 [2.329, 2.432] | provisional meaningful difference | 24.069 [23.501, 24.668] | 24.524 [24.017, 25.159] | 1.911 [1.863, 1.962] | 3.234 [3.227, 3.241] | yes |
| ints-n100000 | 3.606 [3.566, 3.647] | provisional meaningful difference | 26.641 [26.491, 26.778] | 26.773 [26.602, 26.931] | 3.024 [2.988, 3.060] | 1.978 [1.976, 1.980] | yes |
| lists-n1000 | 2.254 [2.166, 2.340] | provisional meaningful difference | 24.253 [20.639, 27.473] | 24.755 [19.132, 29.761] | 1.813 [1.766, 1.855] | 3.822 [3.815, 3.830] | yes |
| lists-n10000 | 3.222 [3.136, 3.306] | provisional meaningful difference | 40.001 [39.178, 40.904] | 40.741 [39.738, 41.813] | 2.514 [2.471, 2.558] | 3.703 [3.696, 3.710] | yes |
| lists-n100000 | 7.272 [7.179, 7.362] | provisional meaningful difference | 45.469 [44.449, 46.270] | 45.492 [44.090, 46.628] | 5.905 [5.828, 5.974] | 2.561 [2.548, 2.576] | yes |
| text-n1000 | 3.878 [3.818, 3.939] | provisional meaningful difference | 18.391 [17.955, 18.769] | 18.414 [17.677, 18.952] | 3.021 [2.939, 3.105] | 3.666 [3.659, 3.673] | yes |
| text-n10000 | 7.931 [7.880, 7.983] | provisional meaningful difference | 18.949 [18.746, 19.151] | 18.965 [18.733, 19.204] | 6.833 [6.763, 6.896] | 2.458 [2.454, 2.462] | yes |
| text-n100000 | 10.097 [10.027, 10.159] | provisional meaningful difference | 19.496 [19.355, 19.610] | 19.480 [19.320, 19.609] | 9.783 [9.692, 9.858] | 1.298 [1.290, 1.302] | yes |
| durable-n10 | 1.101 [1.078, 1.125] | provisional meaningful difference | 1.013 [0.987, 1.038] | 1.048 [1.024, 1.073] | 1.106 [1.086, 1.130] | 2.762 [2.748, 2.777] | no |
| durable-n100 | 1.541 [1.529, 1.554] | provisional meaningful difference | 1.541 [1.528, 1.555] | 1.497 [1.487, 1.508] | 1.492 [1.481, 1.503] | 3.680 [3.664, 3.696] | no |
| durable-n1000 | 7.107 [6.965, 7.304] | provisional meaningful difference | 7.137 [6.995, 7.336] | 5.390 [4.828, 6.021] | 5.374 [4.816, 6.001] | 2.745 [2.727, 2.764] | yes |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **4.047 [4.016, 4.080]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **2.293 [2.268, 2.321]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **25.417 [24.885, 25.897]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **2.234 [2.206, 2.262]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: FAIL.** Measured compute geometric-mean CPU ratio 4.047 [4.016, 4.080] and measured-kernel ratio 25.417 [24.885, 25.897] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 2.293 [2.268, 2.321], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Reasons:

- compute geometric-mean CPU ratio 4.047 is above the provisional 1.25x
- valid compute case(s) above the 2x per-case bound: ints-n1000 2.07x, ints-n10000 2.38x, ints-n100000 3.61x, lists-n1000 2.25x, lists-n10000 3.22x, lists-n100000 7.27x, text-n1000 3.88x, text-n10000 7.93x, text-n100000 10.10x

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
