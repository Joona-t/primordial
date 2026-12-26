# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-12-26T13:56:58+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

**No parity claim is made.** Ratios below are candidate/baseline CPU seconds with 95% paired bootstrap intervals (1000 resamples, seed 26026). The roadmap figure of a geometric-mean CPU ratio at most 1.25x and no unexplained per-case ratio above 2x is **provisional and unratified**; this report neither ratifies it nor tests acceptance against it. Every case is listed, including failed ones; failed cases are never aggregated.

## Host and toolchain

- description: `macOS-27.0.1-arm64-arm-64bit`
- cpu: `Apple M1 Pro`
- cores: `8`
- memory_bytes: `17179869184`
- os: `ProductName:  macOS; ProductVersion:  27.0.1; BuildVersion:  26A434`
- kernel: `Darwin MacBookPro.home 27.0.0`
- python: `3.11.15 (~/.local/bin/python3.11)`
- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.1`
- cargo: `cargo 1.99.1 (5f94df478 2026-08-27)`
- sqlite: `3.50.4`
- Other agents were running concurrently on this host during the whole run (stated limitation).
- Measured with a fresh process per run; CPU and peak RSS from wait4; wall from perf_counter_ns.

## Candidate identities

### Primordial native (`primordial compile`, backend `rust-aot-typed-1`)

- toolchain: `rustc 1.99.1 (58cf8f9c3 2026-10-13)`; flags at run time: `--json --input-file <file> --fuel 1000000000000 --lock locks/<family>.lock --timing`
- runtime sources SHA-256: `a96898d9285115eef0d264dacf01e0ec4726a850a873e5e2deb3d422dce44514`; path remap: `{"/private/tmp/primordial_cargo_home/registry/src": "/primordial-build/registry", "/private/tmp/primordial_v14_bench_final/protocol-scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/primordial_v14_bench_final/protocol-scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "/tmp/primordial_cargo_home/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `6189a271b08c27cba90dc13cb3ff8da09b6b2c27f6e8e289207d66046ff1106f` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `2581eda218024ed39e773f704617721b6ef5bcfc33fb5b1dd871f6d0a16b123f` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `4e781ba82edd14d5266f02f0876a148c96ad48de7e49e1731fad1a0b7ace6687` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `01de297c35121796329f5898f352a6c95db3b500a053b1481cbf8d15015b5ec5` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.1`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `156e3cefefba716085c83463c08fcac108662d3c12b01c8580dd46f642d4592c` | `~/.rustup/toolchains/stable-aarch64-apple-darwin/bin/rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=625bf9c02d95f5ed -C extra-filename=-aa7bc4c5edbeb9e2 --out-dir /private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps/liblibc-3c053a9cb72c5049.rlib --extern rusqlite=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps/librusqlite-ef1b1c4fc2020566.rlib --extern serde_json=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps/libserde_json-a0e5bdd32ba38c8b.rlib --extern sha2=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps/libsha2-1f456bee1a27a19d.rlib` |
| bench-ints | `ef2ceefc08743c3c93b80d7db5213750ae17909e4a3b312f61088c9f88bb7dfc` | `~/.rustup/toolchains/stable-aarch64-apple-darwin/bin/rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=20202dffb7ba8eeb -C extra-filename=-8791971171d6db74 --out-dir /private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps/liblibc-3c053a9cb72c5049.rlib --extern rusqlite=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps/librusqlite-ef1b1c4fc2020566.rlib --extern serde_json=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps/libserde_json-a0e5bdd32ba38c8b.rlib --extern sha2=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps/libsha2-1f456bee1a27a19d.rlib` |
| bench-lists | `ab41714e850a985a658e9565cde3ba951ea6d4d8c721441325b60e902ee17dff` | `~/.rustup/toolchains/stable-aarch64-apple-darwin/bin/rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=7cbb5ceaa3a0cdd3 -C extra-filename=-677ef4f20fbdeddd --out-dir /private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps/liblibc-3c053a9cb72c5049.rlib --extern rusqlite=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps/librusqlite-ef1b1c4fc2020566.rlib --extern serde_json=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps/libserde_json-a0e5bdd32ba38c8b.rlib --extern sha2=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps/libsha2-1f456bee1a27a19d.rlib` |
| bench-text | `f60d6ecf8e1e601a9f12f364148748b65fec3bbbf82a36b75809a1e7397161c2` | `~/.rustup/toolchains/stable-aarch64-apple-darwin/bin/rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=6f51c969f556f2fa -C extra-filename=-e24aa5874ae19d07 --out-dir /private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps/liblibc-3c053a9cb72c5049.rlib --extern rusqlite=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps/librusqlite-ef1b1c4fc2020566.rlib --extern serde_json=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps/libserde_json-a0e5bdd32ba38c8b.rlib --extern sha2=/private/tmp/primordial_v14_bench_final/protocol-scratch/baseline-target/release/deps/libsha2-1f456bee1a27a19d.rlib` |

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
| ints-startup | primordial | 20 | 0.0031 | 0.0033 | 0.0049 | 2.5 |
| ints-startup | rust | 20 | 0.0027 | 0.0030 | 0.0046 | 1.8 |
| lists-startup | primordial | 20 | 0.0035 | 0.0046 | 0.0054 | 2.5 |
| lists-startup | rust | 20 | 0.0029 | 0.0043 | 0.0059 | 1.8 |
| text-startup | primordial | 20 | 0.0032 | 0.0035 | 0.0054 | 2.5 |
| text-startup | rust | 20 | 0.0026 | 0.0029 | 0.0044 | 1.8 |
| durable-startup | primordial | 20 | 0.0067 | 0.0076 | 0.0106 | 4.8 |
| durable-startup | rust | 20 | 0.0068 | 0.0075 | 0.0107 | 2.8 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0031 | 0.0000000 | 0.0031 | 0.0034 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0048 | 0.0054 | 2.6 | 2.6 |
| ints-n1000 | rust | 20 | 0.0027 | 0.0000000 | 0.0027 | 0.0029 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0043 | 0.0055 | 1.9 | 1.9 |
| ints-n10000 | primordial | 20 | 0.0036 | 0.0000000 | 0.0036 | 0.0039 | 20 | 0.0002 | 0.0002 | 0.0002 | 0.0005 | 0.0057 | 0.0066 | 3.2 | 3.2 |
| ints-n10000 | rust | 20 | 0.0031 | 0.0000001 | 0.0031 | 0.0035 | 20 | 0.0000 | 0.0001 | 0.0000 | 0.0004 | 0.0050 | 0.0062 | 2.4 | 2.5 |
| ints-n100000 | primordial | 20 | 0.0079 | 0.0000001 | 0.0079 | 0.0082 | 20 | 0.0016 | 0.0018 | 0.0016 | 0.0048 | 0.0103 | 0.0112 | 9.0 | 9.8 |
| ints-n100000 | rust | 20 | 0.0060 | 0.0000000 | 0.0060 | 0.0062 | 20 | 0.0004 | 0.0005 | 0.0004 | 0.0033 | 0.0084 | 0.0091 | 9.1 | 9.1 |
| lists-n1000 | primordial | 20 | 0.0032 | 0.0000000 | 0.0031 | 0.0036 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0052 | 0.0063 | 2.6 | 2.7 |
| lists-n1000 | rust | 20 | 0.0028 | 0.0000001 | 0.0028 | 0.0031 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0048 | 0.0055 | 1.9 | 1.9 |
| lists-n10000 | primordial | 20 | 0.0040 | 0.0000001 | 0.0039 | 0.0046 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0004 | 0.0061 | 0.0084 | 3.3 | 3.3 |
| lists-n10000 | rust | 20 | 0.0034 | 0.0000002 | 0.0033 | 0.0038 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0004 | 0.0059 | 0.0074 | 2.4 | 2.6 |
| lists-n100000 | primordial | 20 | 0.0088 | 0.0000002 | 0.0086 | 0.0094 | 20 | 0.0024 | 0.0026 | 0.0025 | 0.0051 | 0.0111 | 0.0170 | 9.1 | 10.4 |
| lists-n100000 | rust | 20 | 0.0063 | 0.0000001 | 0.0062 | 0.0069 | 20 | 0.0007 | 0.0008 | 0.0007 | 0.0033 | 0.0086 | 0.0095 | 8.4 | 9.7 |
| text-n1000 | primordial | 20 | 0.0048 | 0.0000004 | 0.0047 | 0.0058 | 20 | 0.0005 | 0.0005 | 0.0005 | 0.0015 | 0.0081 | 0.0141 | 3.0 | 3.0 |
| text-n1000 | rust | 20 | 0.0042 | 0.0000006 | 0.0039 | 0.0055 | 20 | 0.0003 | 0.0006 | 0.0003 | 0.0012 | 0.0075 | 0.0110 | 2.4 | 2.5 |
| text-n10000 | primordial | 20 | 0.0113 | 0.0000001 | 0.0112 | 0.0115 | 20 | 0.0044 | 0.0046 | 0.0047 | 0.0080 | 0.0138 | 0.0148 | 6.0 | 6.1 |
| text-n10000 | rust | 20 | 0.0089 | 0.0000000 | 0.0089 | 0.0092 | 20 | 0.0030 | 0.0031 | 0.0030 | 0.0063 | 0.0115 | 0.0135 | 5.4 | 5.5 |
| text-n100000 | primordial | 20 | 0.0824 | 0.0000125 | 0.0810 | 0.0875 | 20 | 0.0443 | 0.0493 | 0.0470 | 0.0778 | 0.0882 | 0.1366 | 36.1 | 36.4 |
| text-n100000 | rust | 20 | 0.0607 | 0.0000066 | 0.0595 | 0.0650 | 20 | 0.0277 | 0.0294 | 0.0296 | 0.0568 | 0.0659 | 0.0837 | 36.0 | 38.1 |
| durable-n10 | primordial | 20 | 0.0323 | 0.0000061 | 0.0314 | 0.0362 | 20 | 0.0244 | 0.0283 | 0.0307 | 0.0247 | 0.0425 | 0.0547 | 5.6 | 5.6 |
| durable-n10 | rust | 20 | 0.0324 | 0.0000022 | 0.0323 | 0.0345 | 20 | 0.0251 | 0.0274 | 0.0307 | 0.0255 | 0.0434 | 0.0489 | 3.4 | 3.5 |
| durable-n100 | primordial | 20 | 0.3069 | 0.0002287 | 0.3049 | 0.3320 | 20 | 0.2936 | 0.3223 | 0.3897 | 0.2982 | 0.4042 | 0.5088 | 9.1 | 12.3 |
| durable-n100 | rust | 20 | 0.2811 | 0.0003218 | 0.2798 | 0.3030 | 20 | 0.2713 | 0.2947 | 0.3518 | 0.2731 | 0.3667 | 0.4433 | 4.1 | 4.3 |
| durable-n1000 | primordial | 20 | 5.2206 | 0.0403417 | 5.1993 | 5.5362 | 20 | 5.1662 | 5.5031 | 7.1964 | 5.1926 | 7.2304 | 8.2191 | 21.5 | 24.2 |
| durable-n1000 | rust | 20 | 2.9550 | 0.0164487 | 2.8911 | 3.1750 | 20 | 2.8759 | 3.1576 | 3.7747 | 2.8843 | 3.7940 | 4.7740 | 9.2 | 9.6 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 1.170 [1.125, 1.216] | provisional meaningful difference | 3.023 [2.890, 3.165] | 2.994 [2.918, 3.068] | 1.026 [0.886, 1.143] | 1.347 [1.347, 1.348] | no |
| ints-n10000 | 1.160 [1.102, 1.214] | provisional meaningful difference | 3.533 [3.313, 3.717] | 3.334 [2.853, 3.778] | 1.115 [1.016, 1.206] | 1.314 [1.305, 1.321] | no |
| ints-n100000 | 1.317 [1.293, 1.343] | provisional meaningful difference | 3.697 [3.547, 3.857] | 3.246 [2.734, 3.789] | 1.215 [1.136, 1.271] | 1.052 [1.029, 1.080] | no |
| lists-n1000 | 1.153 [1.104, 1.207] | provisional meaningful difference | 2.743 [2.483, 3.022] | 3.669 [2.627, 5.668] | 1.087 [0.975, 1.188] | 1.374 [1.371, 1.377] | no |
| lists-n10000 | 1.200 [1.144, 1.250] | provisional meaningful difference | 3.099 [2.989, 3.198] | 2.865 [2.287, 3.302] | 1.061 [0.958, 1.161] | 1.341 [1.332, 1.348] | no |
| lists-n100000 | 1.385 [1.347, 1.429] | provisional meaningful difference | 3.346 [3.193, 3.523] | 3.891 [2.976, 5.233] | 1.398 [1.261, 1.548] | 1.091 [1.051, 1.130] | no |
| text-n1000 | 1.143 [1.074, 1.216] | provisional meaningful difference | 1.309 [1.112, 1.524] | 1.495 [1.025, 2.162] | 1.097 [0.945, 1.271] | 1.242 [1.234, 1.249] | no |
| text-n10000 | 1.264 [1.247, 1.282] | provisional meaningful difference | 1.485 [1.465, 1.502] | 1.496 [1.428, 1.568] | 1.200 [1.149, 1.249] | 1.152 [1.129, 1.178] | no |
| text-n100000 | 1.358 [1.336, 1.380] | provisional meaningful difference | 1.618 [1.596, 1.642] | 1.644 [1.572, 1.736] | 1.383 [1.286, 1.498] | 0.969 [0.949, 0.988] | no |
| durable-n10 | 0.996 [0.967, 1.030] | inconclusive | 0.988 [0.962, 1.022] | 1.083 [0.978, 1.250] | 1.058 [0.962, 1.201] | 1.641 [1.629, 1.651] | no |
| durable-n100 | 1.092 [1.065, 1.118] | provisional meaningful difference | 1.088 [1.060, 1.114] | 1.104 [1.036, 1.179] | 1.101 [1.036, 1.171] | 2.317 [2.181, 2.474] | no |
| durable-n1000 | 1.767 [1.740, 1.797] | provisional meaningful difference | 1.766 [1.738, 1.796] | 1.847 [1.751, 1.931] | 1.845 [1.752, 1.928] | 2.565 [2.390, 2.788] | no |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **1.236 [1.221, 1.254]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **1.243 [1.224, 1.261]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **2.479 [2.418, 2.543]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **1.238 [1.219, 1.257]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: FAIL.** Measured compute geometric-mean CPU ratio 1.236 [1.221, 1.254] and measured-kernel ratio 2.479 [2.418, 2.543] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 1.243 [1.224, 1.261], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Reasons:

- the 95% interval of the compute geometric mean reaches 1.254, above the provisional 1.25x

## Limitations and disclosures

- Host load average exceeded 1.5 during measurement (start=[42.341796875, 55.09375, 51.5244140625], end=[22.8486328125, 32.5859375, 41.85498046875]); concurrent background load was present. Timings are reported as taken and none were deleted.
- Cache policy: warm OS cache (the same input files are read repeatedly); a fresh writable SQLite store per durable run; no cold-cache control is claimed.
- The 512 MiB memory budget is not enforced by the operating system in this harness (macOS does not honour RLIMIT_AS reliably); peak RSS is recorded for every run and runs above the budget are flagged.
- The 60 s timeout is enforced by a harness watchdog (SIGKILL) and reported as a failed run.
- Kernel CPU and wall are measured in-process: both candidates run with `--timing` and report CLOCK_PROCESS_CPUTIME_ID and monotonic-clock deltas around the kernel (typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized) on stderr. Process start-up, IR verification, host JSON parsing and output printing are outside the kernel. The derived figure (full-process CPU minus the candidate's startup-case p50) is kept beside it as a cross-check and labelled derived.
- Both Primordial engines bound a host input file (--input-file) at 16 MiB (owner decision 2026-10-27; E_LIMIT above it); every protocol input is under that bound. A case refused at the host boundary would fail correctness and be reported as failed, not worked around.
- Primordial threads iteration through range recursion (the language has no loops) and journals every durable operation with a model-call intent whose identity embeds the full run inputs; the Rust baselines loop and store an input hash in the intent row. Hashing, admission, closure validation, transaction shape, `synchronous=FULL` and receipts are the same. This structural difference is disclosed, not corrected.
- No model or network wait is measured anywhere: the derive adapter is the in-process offline extractive stub.
- Each clean build root compiled its workloads into its own fresh Cargo target directory under the scratch directory (--fresh-root-targets); only the checkout used the shared cache named by PRIMORDIAL_CARGO_TARGET_DIR.

All samples, receipts, hashes and per-run exit codes are in `report.json` next to this file.
