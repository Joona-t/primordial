# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-10-27T03:29:19+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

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
- runtime sources SHA-256: `d01ccf28212aeda78eaeeff424301fb0aa284601ffdd162ab7c2b9aeaf40afd4`; path remap: `{"/private/tmp/boundary_r1/scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/boundary_r1/scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `d9e6911c8cb38ee2190f84633b3f39543d82da7fad14d67fedfcc042152745bf` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `f0e993c5664d9b78d0a40e51a6ec74f34648ef48c7aae872d1b12bbf5f2daec0` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `f66eb76b0268352c9c12df9ac8c0dc39d0d0e5cc8c1af880fa6c20592b6db8db` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `6a3baec96c2f36a3c7a0412099a013482f700678b41dd77ce5e960fdc50d61fb` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `b394ae0779685462d9074f13c747038af33524b30c58eaf2b71ef1933cd9e5de` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c9990c21f79d69e8 -C extra-filename=-a985f19671013340 --out-dir /private/tmp/boundary_r1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/boundary_r1/scratch/baseline-target/release/deps --extern libc=/private/tmp/boundary_r1/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/boundary_r1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/boundary_r1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/boundary_r1/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-ints | `d2b6f22540e605381e60512fccc7e362cd59fc86882cda9b0c4661b9339b71a1` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=87bed1da77ba6fd5 -C extra-filename=-8dac4ea10e3be917 --out-dir /private/tmp/boundary_r1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/boundary_r1/scratch/baseline-target/release/deps --extern libc=/private/tmp/boundary_r1/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/boundary_r1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/boundary_r1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/boundary_r1/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-lists | `40af8d851c779efb3bdf852ae12120d369ffbe2cc90466ed39d193e8a781755a` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=ca26bc7daeb95109 -C extra-filename=-194a1612c9fd367c --out-dir /private/tmp/boundary_r1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/boundary_r1/scratch/baseline-target/release/deps --extern libc=/private/tmp/boundary_r1/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/boundary_r1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/boundary_r1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/boundary_r1/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-text | `2c7798ad416fe757043231ae78c223bcdc87947fad71b6740929f2adce0ea802` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=b9463d1198f5b9d7 -C extra-filename=-828685d41efc5b51 --out-dir /private/tmp/boundary_r1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/boundary_r1/scratch/baseline-target/release/deps --extern libc=/private/tmp/boundary_r1/scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/boundary_r1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/boundary_r1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/boundary_r1/scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |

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
| ints-startup | primordial | 20 | 0.0031 | 0.0071 | 0.0043 | 6.8 |
| ints-startup | rust | 20 | 0.0016 | 0.0028 | 0.0028 | 1.8 |
| lists-startup | primordial | 20 | 0.0034 | 0.0036 | 0.0046 | 7.2 |
| lists-startup | rust | 20 | 0.0015 | 0.0017 | 0.0027 | 1.8 |
| text-startup | primordial | 20 | 0.0036 | 0.0038 | 0.0048 | 8.1 |
| text-startup | rust | 20 | 0.0015 | 0.0017 | 0.0027 | 1.9 |
| durable-startup | primordial | 20 | 0.0048 | 0.0050 | 0.0069 | 8.5 |
| durable-startup | rust | 20 | 0.0035 | 0.0037 | 0.0058 | 2.8 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0039 | 0.0000000 | 0.0038 | 0.0042 | 20 | 0.0007 | 0.0007 | 0.0007 | 0.0007 | 0.0050 | 0.0056 | 7.1 | 7.2 |
| ints-n1000 | rust | 20 | 0.0016 | 0.0000000 | 0.0015 | 0.0018 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0028 | 0.0031 | 2.0 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0101 | 0.0000000 | 0.0101 | 0.0103 | 20 | 0.0065 | 0.0067 | 0.0066 | 0.0070 | 0.0114 | 0.0118 | 8.7 | 8.8 |
| ints-n10000 | rust | 20 | 0.0018 | 0.0000000 | 0.0017 | 0.0020 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0002 | 0.0030 | 0.0034 | 2.4 | 2.4 |
| ints-n100000 | primordial | 20 | 0.0719 | 0.0000003 | 0.0719 | 0.0730 | 20 | 0.0648 | 0.0656 | 0.0650 | 0.0688 | 0.0739 | 0.0748 | 24.2 | 24.3 |
| ints-n100000 | rust | 20 | 0.0039 | 0.0000000 | 0.0039 | 0.0040 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0023 | 0.0053 | 0.0056 | 8.3 | 8.3 |
| lists-n1000 | primordial | 20 | 0.0052 | 0.0000000 | 0.0052 | 0.0054 | 20 | 0.0018 | 0.0019 | 0.0018 | 0.0018 | 0.0064 | 0.0068 | 7.8 | 7.9 |
| lists-n1000 | rust | 20 | 0.0016 | 0.0000000 | 0.0015 | 0.0017 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0027 | 0.0030 | 2.0 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0212 | 0.0000001 | 0.0211 | 0.0216 | 20 | 0.0173 | 0.0179 | 0.0174 | 0.0178 | 0.0228 | 0.0232 | 10.2 | 10.3 |
| lists-n10000 | rust | 20 | 0.0018 | 0.0000000 | 0.0018 | 0.0021 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0003 | 0.0031 | 0.0035 | 2.5 | 2.5 |
| lists-n100000 | primordial | 20 | 0.1828 | 0.0000145 | 0.1814 | 0.1889 | 20 | 0.1736 | 0.1810 | 0.1741 | 0.1780 | 0.1834 | 0.1911 | 32.5 | 32.6 |
| lists-n100000 | rust | 20 | 0.0043 | 0.0000000 | 0.0043 | 0.0044 | 20 | 0.0005 | 0.0006 | 0.0005 | 0.0027 | 0.0056 | 0.0059 | 8.4 | 8.4 |
| text-n1000 | primordial | 20 | 0.0275 | 0.0000001 | 0.0274 | 0.0281 | 20 | 0.0230 | 0.0233 | 0.0231 | 0.0238 | 0.0291 | 0.0298 | 9.2 | 9.3 |
| text-n1000 | rust | 20 | 0.0023 | 0.0000000 | 0.0023 | 0.0026 | 20 | 0.0002 | 0.0002 | 0.0002 | 0.0008 | 0.0036 | 0.0041 | 2.4 | 2.4 |
| text-n10000 | primordial | 20 | 0.2395 | 0.0000090 | 0.2392 | 0.2438 | 20 | 0.2314 | 0.2360 | 0.2324 | 0.2356 | 0.2416 | 0.2462 | 14.2 | 14.3 |
| text-n10000 | rust | 20 | 0.0065 | 0.0000000 | 0.0065 | 0.0068 | 20 | 0.0022 | 0.0024 | 0.0022 | 0.0050 | 0.0080 | 0.0082 | 5.0 | 5.0 |
| text-n100000 | primordial | 20 | 2.3003 | 0.0010447 | 2.3000 | 2.3501 | 20 | 2.2615 | 2.3101 | 2.2689 | 2.2964 | 2.3096 | 2.3631 | 62.5 | 62.6 |
| text-n100000 | rust | 20 | 0.0467 | 0.0000002 | 0.0465 | 0.0472 | 20 | 0.0220 | 0.0224 | 0.0220 | 0.0450 | 0.0483 | 0.0492 | 36.0 | 36.0 |
| durable-n10 | primordial | 20 | 0.0194 | 0.0000002 | 0.0193 | 0.0203 | 20 | 0.0140 | 0.0147 | 0.0167 | 0.0145 | 0.0242 | 0.0254 | 9.2 | 9.3 |
| durable-n10 | rust | 20 | 0.0159 | 0.0000002 | 0.0157 | 0.0166 | 20 | 0.0119 | 0.0127 | 0.0142 | 0.0123 | 0.0203 | 0.0211 | 3.3 | 3.4 |
| durable-n100 | primordial | 20 | 0.2710 | 0.0000049 | 0.2704 | 0.2738 | 20 | 0.2632 | 0.2664 | 0.2988 | 0.2656 | 0.3086 | 0.3148 | 15.7 | 15.9 |
| durable-n100 | rust | 20 | 0.1343 | 0.0000033 | 0.1339 | 0.1385 | 20 | 0.1296 | 0.1341 | 0.1568 | 0.1305 | 0.1637 | 0.1694 | 4.2 | 4.3 |
| durable-n1000 | primordial | 20 | 16.1226 | 2.7655115 | 15.1823 | 19.2190 | 20 | 15.1517 | 19.1753 | 18.3111 | 15.1775 | 18.3425 | 24.9045 | 29.3 | 29.4 |
| durable-n1000 | rust | 20 | 1.5225 | 0.0669743 | 1.4011 | 2.1306 | 20 | 1.3921 | 2.1189 | 1.9656 | 1.3976 | 1.9769 | 5.2618 | 9.1 | 9.3 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 2.454 [2.368, 2.545] | provisional meaningful difference | 158.663 [138.224, 182.737] | 159.956 [147.659, 171.356] | 1.854 [1.796, 1.912] | 3.665 [3.658, 3.673] | yes |
| ints-n10000 | 5.696 [5.501, 5.884] | provisional meaningful difference | 193.208 [187.439, 198.746] | 193.618 [187.665, 199.311] | 3.836 [3.702, 3.989] | 3.594 [3.589, 3.600] | yes |
| ints-n100000 | 18.487 [18.263, 18.710] | provisional meaningful difference | 206.830 [203.085, 210.022] | 206.128 [201.285, 210.149] | 13.960 [13.683, 14.230] | 2.904 [2.903, 2.906] | yes |
| lists-n1000 | 3.359 [3.238, 3.489] | provisional meaningful difference | 225.871 [210.193, 243.220] | 233.781 [223.155, 241.569] | 2.359 [2.295, 2.426] | 3.998 [3.984, 4.012] | yes |
| lists-n10000 | 11.565 [11.169, 11.981] | provisional meaningful difference | 272.078 [263.413, 279.620] | 272.094 [259.227, 282.446] | 7.335 [7.075, 7.625] | 4.161 [4.152, 4.170] | yes |
| lists-n100000 | 42.622 [41.940, 43.297] | provisional meaningful difference | 320.045 [315.242, 324.397] | 318.471 [310.887, 324.821] | 32.675 [32.207, 33.247] | 3.882 [3.879, 3.884] | yes |
| text-n1000 | 11.859 [11.522, 12.232] | provisional meaningful difference | 97.616 [96.771, 98.483] | 98.205 [97.232, 99.153] | 8.017 [7.778, 8.258] | 3.894 [3.884, 3.904] | yes |
| text-n10000 | 36.633 [36.240, 37.071] | provisional meaningful difference | 102.525 [101.228, 103.673] | 102.644 [101.195, 103.941] | 30.280 [29.890, 30.701] | 2.856 [2.850, 2.861] | yes |
| text-n100000 | 49.275 [49.005, 49.544] | provisional meaningful difference | 102.664 [102.130, 103.214] | 102.721 [102.143, 103.315] | 47.699 [47.432, 47.958] | 1.736 [1.735, 1.736] | yes |
| durable-n10 | 1.226 [1.212, 1.239] | provisional meaningful difference | 1.172 [1.158, 1.186] | 1.180 [1.166, 1.195] | 1.197 [1.185, 1.208] | 2.771 [2.755, 2.787] | no |
| durable-n100 | 2.018 [2.004, 2.032] | provisional meaningful difference | 2.030 [2.015, 2.043] | 1.902 [1.889, 1.915] | 1.882 [1.869, 1.895] | 3.744 [3.718, 3.769] | yes |
| durable-n1000 | 10.590 [9.928, 11.263] | provisional meaningful difference | 10.641 [9.976, 11.318] | 6.926 [5.912, 8.293] | 6.905 [5.897, 8.258] | 3.156 [3.116, 3.190] | yes |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **12.790 [12.677, 12.895]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **2.970 [2.905, 3.030]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **171.468 [168.371, 174.710]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **2.936 [2.873, 2.997]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: FAIL.** Measured compute geometric-mean CPU ratio 12.790 [12.677, 12.895] and measured-kernel ratio 171.468 [168.371, 174.710] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 2.970 [2.905, 3.030], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Reasons:

- compute geometric-mean CPU ratio 12.790 is above the provisional 1.25x
- valid compute case(s) above the 2x per-case bound: ints-n1000 2.45x, ints-n10000 5.70x, ints-n100000 18.49x, lists-n1000 3.36x, lists-n10000 11.56x, lists-n100000 42.62x, text-n1000 11.86x, text-n10000 36.63x, text-n100000 49.28x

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
