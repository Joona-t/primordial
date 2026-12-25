# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-12-25T22:53:32+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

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

### Primordial native (`primordial compile`, backend `rust-aot-typed-1`)

- toolchain: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)`; flags at run time: `--json --input-file <file> --fuel 1000000000000 --lock locks/<family>.lock --timing`
- runtime sources SHA-256: `b02cecbc8ef2f635551e0fa31aa64a8a9e62b247ae5f9fe5892690a6b6aa13f8`; path remap: `{"/private/tmp/primordial-v12-fixed-scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/primordial-v12-fixed-scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `e8fadff232cb9b00486e141558d511ff4ccc91176ae08f438c6611eebd2c3af4` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `cd08ca7bd6d07928a60b6f0dec025d56e90f459cabceb76819bf478a79b9d91f` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `880868fdf10dcfa0f777b62b85825d21d8314d0f54949d6830f4d709b6c31aa5` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `8499808b8fae7ceac0c55cfbce66ee598a8fd7bd988a07819615d45d8c55d521` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `31653022aae156b819c631aca34aa41475ef494edbce59c2a9e89a3ac6078bed` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c9990c21f79d69e8 -C extra-filename=-a985f19671013340 --out-dir /private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-ints | `62b804cf4f79cfe3452ae26452b4e0e1f1de24a91ca45ff01cd307d8ced566e5` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=87bed1da77ba6fd5 -C extra-filename=-8dac4ea10e3be917 --out-dir /private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-lists | `e4f7a78892fd4bcbab7495e0522e2cc2e135470b3b9be4ff90853f77e37c6619` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=ca26bc7daeb95109 -C extra-filename=-194a1612c9fd367c --out-dir /private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |
| bench-text | `c9794a406e928b93ce13ffad0ba5289df5b13a8350c95f908d1bdf19bd095915` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=b9463d1198f5b9d7 -C extra-filename=-828685d41efc5b51 --out-dir /private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps/liblibc-e45a0b3f70217a4f.rlib --extern rusqlite=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/primordial-v12-fixed-scratch/baseline-target/release/deps/libsha2-def78ca8e24f9f14.rlib` |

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
| ints-startup | primordial | 20 | 0.0014 | 0.0014 | 0.0024 | 2.5 |
| ints-startup | rust | 20 | 0.0011 | 0.0012 | 0.0022 | 1.9 |
| lists-startup | primordial | 20 | 0.0014 | 0.0014 | 0.0024 | 2.6 |
| lists-startup | rust | 20 | 0.0011 | 0.0012 | 0.0022 | 1.9 |
| text-startup | primordial | 20 | 0.0014 | 0.0015 | 0.0025 | 2.7 |
| text-startup | rust | 20 | 0.0012 | 0.0013 | 0.0022 | 1.9 |
| durable-startup | primordial | 20 | 0.0029 | 0.0031 | 0.0046 | 4.8 |
| durable-startup | rust | 20 | 0.0029 | 0.0032 | 0.0047 | 2.7 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0014 | 0.0000000 | 0.0014 | 0.0015 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0025 | 0.0026 | 2.6 | 2.6 |
| ints-n1000 | rust | 20 | 0.0012 | 0.0000000 | 0.0012 | 0.0013 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0023 | 0.0024 | 2.0 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0017 | 0.0000000 | 0.0017 | 0.0018 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0003 | 0.0028 | 0.0029 | 3.2 | 3.2 |
| ints-n10000 | rust | 20 | 0.0014 | 0.0000000 | 0.0014 | 0.0014 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0002 | 0.0025 | 0.0025 | 2.4 | 2.4 |
| ints-n100000 | primordial | 20 | 0.0044 | 0.0000000 | 0.0044 | 0.0044 | 20 | 0.0009 | 0.0009 | 0.0009 | 0.0030 | 0.0055 | 0.0056 | 9.0 | 9.0 |
| ints-n100000 | rust | 20 | 0.0034 | 0.0000000 | 0.0034 | 0.0034 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0022 | 0.0045 | 0.0045 | 8.4 | 8.4 |
| lists-n1000 | primordial | 20 | 0.0014 | 0.0000000 | 0.0014 | 0.0015 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0001 | 0.0025 | 0.0026 | 2.7 | 2.7 |
| lists-n1000 | rust | 20 | 0.0012 | 0.0000000 | 0.0012 | 0.0013 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0023 | 0.0024 | 2.0 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0018 | 0.0000000 | 0.0018 | 0.0018 | 20 | 0.0002 | 0.0002 | 0.0002 | 0.0004 | 0.0028 | 0.0029 | 3.4 | 3.4 |
| lists-n10000 | rust | 20 | 0.0014 | 0.0000000 | 0.0014 | 0.0014 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0002 | 0.0025 | 0.0025 | 2.5 | 2.5 |
| lists-n100000 | primordial | 20 | 0.0052 | 0.0000000 | 0.0052 | 0.0053 | 20 | 0.0015 | 0.0015 | 0.0015 | 0.0039 | 0.0063 | 0.0064 | 9.2 | 9.2 |
| lists-n100000 | rust | 20 | 0.0036 | 0.0000000 | 0.0036 | 0.0037 | 20 | 0.0005 | 0.0005 | 0.0005 | 0.0025 | 0.0047 | 0.0049 | 8.4 | 8.4 |
| text-n1000 | primordial | 20 | 0.0020 | 0.0000000 | 0.0020 | 0.0020 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0006 | 0.0031 | 0.0032 | 3.1 | 3.1 |
| text-n1000 | rust | 20 | 0.0017 | 0.0000000 | 0.0017 | 0.0017 | 20 | 0.0002 | 0.0002 | 0.0002 | 0.0005 | 0.0027 | 0.0028 | 2.4 | 2.4 |
| text-n10000 | primordial | 20 | 0.0069 | 0.0000000 | 0.0069 | 0.0070 | 20 | 0.0030 | 0.0031 | 0.0030 | 0.0055 | 0.0080 | 0.0081 | 6.1 | 6.1 |
| text-n10000 | rust | 20 | 0.0055 | 0.0000000 | 0.0055 | 0.0055 | 20 | 0.0021 | 0.0022 | 0.0021 | 0.0043 | 0.0066 | 0.0067 | 5.0 | 5.0 |
| text-n100000 | primordial | 20 | 0.0542 | 0.0000001 | 0.0541 | 0.0547 | 20 | 0.0299 | 0.0303 | 0.0299 | 0.0526 | 0.0556 | 0.0561 | 34.4 | 34.4 |
| text-n100000 | rust | 20 | 0.0409 | 0.0000001 | 0.0409 | 0.0414 | 20 | 0.0191 | 0.0194 | 0.0191 | 0.0397 | 0.0424 | 0.0429 | 36.1 | 36.1 |
| durable-n10 | primordial | 20 | 0.0144 | 0.0000002 | 0.0141 | 0.0152 | 20 | 0.0109 | 0.0120 | 0.0134 | 0.0111 | 0.0187 | 0.0198 | 5.4 | 5.5 |
| durable-n10 | rust | 20 | 0.0146 | 0.0000005 | 0.0143 | 0.0157 | 20 | 0.0112 | 0.0126 | 0.0132 | 0.0114 | 0.0183 | 0.0197 | 3.4 | 3.4 |
| durable-n100 | primordial | 20 | 0.1345 | 0.0000343 | 0.1327 | 0.1426 | 20 | 0.1281 | 0.1379 | 0.1680 | 0.1298 | 0.1749 | 0.1850 | 11.9 | 12.1 |
| durable-n100 | rust | 20 | 0.1284 | 0.0000167 | 0.1270 | 0.1361 | 20 | 0.1231 | 0.1322 | 0.1543 | 0.1240 | 0.1606 | 0.1663 | 4.3 | 4.4 |
| durable-n1000 | primordial | 20 | 1.7580 | 0.0029172 | 1.7480 | 1.8353 | 20 | 1.7329 | 1.8198 | 3.8383 | 1.7451 | 3.8559 | 4.4472 | 20.5 | 21.9 |
| durable-n1000 | rust | 20 | 1.2951 | 0.0009452 | 1.2946 | 1.3380 | 20 | 1.2866 | 1.3297 | 2.8373 | 1.2917 | 2.8479 | 3.8262 | 9.3 | 9.4 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 1.194 [1.171, 1.215] | provisional meaningful difference | 2.511 [2.204, 2.920] | 2.850 [2.758, 2.949] | 1.087 [1.068, 1.109] | 1.341 [1.340, 1.341] | no |
| ints-n10000 | 1.238 [1.225, 1.252] | provisional meaningful difference | 2.992 [2.898, 3.080] | 3.011 [2.927, 3.106] | 1.138 [1.118, 1.158] | 1.305 [1.304, 1.307] | no |
| ints-n100000 | 1.294 [1.287, 1.303] | provisional meaningful difference | 2.885 [2.857, 2.915] | 2.873 [2.844, 2.903] | 1.233 [1.217, 1.247] | 1.079 [1.079, 1.080] | no |
| lists-n1000 | 1.198 [1.176, 1.215] | provisional meaningful difference | 2.419 [2.282, 2.588] | 2.777 [2.646, 2.925] | 1.106 [1.080, 1.131] | 1.387 [1.385, 1.388] | no |
| lists-n10000 | 1.276 [1.265, 1.289] | provisional meaningful difference | 2.794 [2.749, 2.841] | 2.850 [2.799, 2.896] | 1.156 [1.140, 1.175] | 1.358 [1.358, 1.358] | no |
| lists-n100000 | 1.439 [1.430, 1.448] | provisional meaningful difference | 2.837 [2.794, 2.881] | 2.828 [2.783, 2.873] | 1.332 [1.320, 1.345] | 1.089 [1.089, 1.089] | no |
| text-n1000 | 1.213 [1.199, 1.225] | provisional meaningful difference | 1.345 [1.317, 1.372] | 1.345 [1.316, 1.373] | 1.127 [1.108, 1.146] | 1.302 [1.297, 1.307] | no |
| text-n10000 | 1.260 [1.255, 1.265] | provisional meaningful difference | 1.436 [1.431, 1.443] | 1.436 [1.430, 1.442] | 1.218 [1.210, 1.224] | 1.223 [1.219, 1.228] | no |
| text-n100000 | 1.324 [1.316, 1.331] | provisional meaningful difference | 1.572 [1.558, 1.584] | 1.572 [1.558, 1.584] | 1.314 [1.306, 1.322] | 0.953 [0.952, 0.954] | no |
| durable-n10 | 0.981 [0.956, 1.006] | inconclusive | 0.965 [0.932, 0.997] | 1.014 [0.981, 1.046] | 1.015 [0.993, 1.037] | 1.582 [1.570, 1.594] | no |
| durable-n100 | 1.047 [1.028, 1.067] | inconclusive | 1.043 [1.024, 1.063] | 1.088 [1.059, 1.113] | 1.088 [1.061, 1.113] | 2.747 [2.731, 2.763] | no |
| durable-n1000 | 1.357 [1.331, 1.387] | provisional meaningful difference | 1.354 [1.328, 1.384] | 1.308 [1.155, 1.487] | 1.310 [1.159, 1.487] | 2.245 [2.218, 2.276] | no |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **1.269 [1.264, 1.273]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **1.117 [1.103, 1.131]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **2.211 [2.175, 2.253]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **1.108 [1.093, 1.125]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: FAIL.** Measured compute geometric-mean CPU ratio 1.269 [1.264, 1.273] and measured-kernel ratio 2.211 [2.175, 2.253] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 1.117 [1.103, 1.131], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Reasons:

- compute geometric-mean CPU ratio 1.269 is above the provisional 1.25x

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
