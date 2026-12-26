# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-12-26T11:38:24+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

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
- runtime sources SHA-256: `93e7da80a70d3b243e725ecf027755c14c095409a6ace876ada6672b5c0b8ab2`; path remap: `{"/private/tmp/primordial_v14_bench/protocol-scratch/root-targets/root-a/program-build": "/primordial-build/program", "/private/tmp/primordial_v14_bench/protocol-scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "~/.cargo/registry/src": "/primordial-build/registry"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per clean root); timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `25a797a685ddb9c7438db105b487bc4d4ddf3bc7f6d9c89b743086739ef0b3c0` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `216cc86d3e8599eebe1cf56a4ae1660b0084115ccaf80652be51c2b6a653ce30` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `ccce18818e728563292ddc8a34d85321fb384e27376081f8d1d87869c0fbb6b4` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `1a2c601a4fea28755dfae8f1dd269263b7302b82edbe11cbb0a2383652bacdda` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.1`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `f5e779b717138a1b7b2249e558f5d7c5966e5ec9bac91c3f2634a3d95665d956`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file> --timing`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `b73ce935a29ae28e93301d93a7f6a538ef27a6781a5c43960d34b19dfa149f61` | `~/.rustup/toolchains/stable-aarch64-apple-darwin/bin/rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=625bf9c02d95f5ed -C extra-filename=-aa7bc4c5edbeb9e2 --out-dir /private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps/liblibc-3c053a9cb72c5049.rlib --extern rusqlite=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps/librusqlite-ef1b1c4fc2020566.rlib --extern serde_json=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps/libserde_json-a0e5bdd32ba38c8b.rlib --extern sha2=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps/libsha2-1f456bee1a27a19d.rlib` |
| bench-ints | `a57271d3f9b01569231e9ce0b0ba8ce2da0cd56b3acd2d513803253ce304b465` | `~/.rustup/toolchains/stable-aarch64-apple-darwin/bin/rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=20202dffb7ba8eeb -C extra-filename=-8791971171d6db74 --out-dir /private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps/liblibc-3c053a9cb72c5049.rlib --extern rusqlite=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps/librusqlite-ef1b1c4fc2020566.rlib --extern serde_json=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps/libserde_json-a0e5bdd32ba38c8b.rlib --extern sha2=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps/libsha2-1f456bee1a27a19d.rlib` |
| bench-lists | `c219b90972acebb98f7abe97f9b16c83f6f341f0c9a6190709b93ce09dcd8f4a` | `~/.rustup/toolchains/stable-aarch64-apple-darwin/bin/rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=7cbb5ceaa3a0cdd3 -C extra-filename=-677ef4f20fbdeddd --out-dir /private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps/liblibc-3c053a9cb72c5049.rlib --extern rusqlite=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps/librusqlite-ef1b1c4fc2020566.rlib --extern serde_json=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps/libserde_json-a0e5bdd32ba38c8b.rlib --extern sha2=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps/libsha2-1f456bee1a27a19d.rlib` |
| bench-text | `f1dea3a354e18a147746ea161621437b7d639d48a2c6ef14b1724bbf0814dca5` | `~/.rustup/toolchains/stable-aarch64-apple-darwin/bin/rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=6f51c969f556f2fa -C extra-filename=-e24aa5874ae19d07 --out-dir /private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps --extern libc=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps/liblibc-3c053a9cb72c5049.rlib --extern rusqlite=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps/librusqlite-ef1b1c4fc2020566.rlib --extern serde_json=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps/libserde_json-a0e5bdd32ba38c8b.rlib --extern sha2=/private/tmp/primordial_v14_bench/protocol-scratch/baseline-target/release/deps/libsha2-1f456bee1a27a19d.rlib` |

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
| ints-startup | primordial | 20 | 0.0032 | 0.0037 | 0.0046 | 2.5 |
| ints-startup | rust | 20 | 0.0027 | 0.0036 | 0.0043 | 1.8 |
| lists-startup | primordial | 20 | 0.0028 | 0.0035 | 0.0042 | 2.5 |
| lists-startup | rust | 20 | 0.0024 | 0.0033 | 0.0040 | 1.8 |
| text-startup | primordial | 20 | 0.0027 | 0.0029 | 0.0041 | 2.5 |
| text-startup | rust | 20 | 0.0023 | 0.0025 | 0.0037 | 1.8 |
| durable-startup | primordial | 20 | 0.0059 | 0.0066 | 0.0086 | 4.8 |
| durable-startup | rust | 20 | 0.0060 | 0.0072 | 0.0093 | 2.8 |

## Timed cases

Full-process CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU and wall are **measured inside each process** (`--timing`: CLOCK_PROCESS_CPUTIME_ID and a monotonic clock around typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized). The derived kernel CPU (full-process minus that candidate's startup p50) is kept as a cross-check and labelled derived. `n` counts measured runs; `k` counts runs that reported a timing line.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | k | kernel CPU p50 (measured) | kernel CPU p95 | kernel wall p50 (measured) | derived kernel CPU p50 | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0031 | 0.0000001 | 0.0030 | 0.0034 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0047 | 0.0066 | 2.6 | 2.6 |
| ints-n1000 | rust | 20 | 0.0027 | 0.0000001 | 0.0027 | 0.0031 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0042 | 0.0077 | 1.9 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0036 | 0.0000000 | 0.0036 | 0.0038 | 20 | 0.0002 | 0.0002 | 0.0002 | 0.0005 | 0.0051 | 0.0058 | 3.2 | 3.2 |
| ints-n10000 | rust | 20 | 0.0030 | 0.0000001 | 0.0030 | 0.0033 | 20 | 0.0000 | 0.0001 | 0.0000 | 0.0003 | 0.0047 | 0.0087 | 2.4 | 2.5 |
| ints-n100000 | primordial | 20 | 0.0079 | 0.0000001 | 0.0078 | 0.0086 | 20 | 0.0016 | 0.0018 | 0.0017 | 0.0046 | 0.0100 | 0.0297 | 9.0 | 9.8 |
| ints-n100000 | rust | 20 | 0.0059 | 0.0000001 | 0.0059 | 0.0065 | 20 | 0.0004 | 0.0005 | 0.0004 | 0.0031 | 0.0078 | 0.0162 | 8.3 | 9.1 |
| lists-n1000 | primordial | 20 | 0.0028 | 0.0000000 | 0.0028 | 0.0031 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0042 | 0.0049 | 2.7 | 2.7 |
| lists-n1000 | rust | 20 | 0.0023 | 0.0000000 | 0.0023 | 0.0025 | 20 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0037 | 0.0041 | 1.9 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0036 | 0.0000001 | 0.0035 | 0.0042 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0007 | 0.0051 | 0.0062 | 3.3 | 3.3 |
| lists-n10000 | rust | 20 | 0.0029 | 0.0000001 | 0.0030 | 0.0033 | 20 | 0.0001 | 0.0001 | 0.0001 | 0.0006 | 0.0044 | 0.0054 | 2.4 | 2.5 |
| lists-n100000 | primordial | 20 | 0.0084 | 0.0000000 | 0.0084 | 0.0087 | 20 | 0.0024 | 0.0025 | 0.0024 | 0.0055 | 0.0102 | 0.0109 | 9.1 | 10.4 |
| lists-n100000 | rust | 20 | 0.0060 | 0.0000001 | 0.0060 | 0.0064 | 20 | 0.0007 | 0.0008 | 0.0007 | 0.0036 | 0.0078 | 0.0084 | 8.4 | 9.7 |
| text-n1000 | primordial | 20 | 0.0037 | 0.0000000 | 0.0037 | 0.0040 | 20 | 0.0004 | 0.0005 | 0.0004 | 0.0009 | 0.0050 | 0.0054 | 3.0 | 3.0 |
| text-n1000 | rust | 20 | 0.0030 | 0.0000000 | 0.0031 | 0.0032 | 20 | 0.0003 | 0.0003 | 0.0003 | 0.0008 | 0.0044 | 0.0048 | 2.4 | 2.5 |
| text-n10000 | primordial | 20 | 0.0115 | 0.0000008 | 0.0112 | 0.0128 | 20 | 0.0045 | 0.0059 | 0.0045 | 0.0085 | 0.0140 | 0.0193 | 6.0 | 6.1 |
| text-n10000 | rust | 20 | 0.0089 | 0.0000005 | 0.0088 | 0.0100 | 20 | 0.0030 | 0.0033 | 0.0031 | 0.0065 | 0.0111 | 0.0157 | 5.0 | 5.6 |
| text-n100000 | primordial | 20 | 0.0789 | 0.0000055 | 0.0783 | 0.0829 | 20 | 0.0434 | 0.0467 | 0.0440 | 0.0756 | 0.0815 | 0.0904 | 36.1 | 36.4 |
| text-n100000 | rust | 20 | 0.0600 | 0.0000108 | 0.0597 | 0.0653 | 20 | 0.0277 | 0.0293 | 0.0280 | 0.0574 | 0.0615 | 0.0789 | 36.3 | 38.2 |
| durable-n10 | primordial | 20 | 0.0304 | 0.0000050 | 0.0301 | 0.0339 | 20 | 0.0235 | 0.0266 | 0.0283 | 0.0242 | 0.0391 | 0.0519 | 5.5 | 5.6 |
| durable-n10 | rust | 20 | 0.0312 | 0.0000048 | 0.0309 | 0.0349 | 20 | 0.0240 | 0.0275 | 0.0277 | 0.0249 | 0.0375 | 0.0489 | 3.4 | 3.4 |
| durable-n100 | primordial | 20 | 0.2750 | 0.0005382 | 0.2741 | 0.3049 | 20 | 0.2651 | 0.2964 | 0.3358 | 0.2683 | 0.3485 | 0.5901 | 12.3 | 12.4 |
| durable-n100 | rust | 20 | 0.2576 | 0.0009143 | 0.2535 | 0.3111 | 20 | 0.2464 | 0.3036 | 0.2988 | 0.2475 | 0.3092 | 0.4324 | 4.3 | 4.4 |
| durable-n1000 | primordial | 20 | 3.5630 | 0.0259780 | 3.5224 | 3.8182 | 20 | 3.4977 | 3.7912 | 4.8585 | 3.5165 | 4.8957 | 5.6997 | 21.4 | 24.2 |
| durable-n1000 | rust | 20 | 2.5996 | 0.0230697 | 2.5732 | 2.9098 | 20 | 2.5585 | 2.8961 | 3.4485 | 2.5672 | 3.4785 | 4.9130 | 9.3 | 9.6 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | kernel CPU ratio [95%] (measured) | kernel wall ratio | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 1.165 [1.119, 1.211] | provisional meaningful difference | 2.468 [2.167, 2.836] | 2.212 [1.661, 2.944] | 1.055 [0.900, 1.217] | 1.360 [1.356, 1.363] | no |
| ints-n10000 | 1.186 [1.130, 1.244] | provisional meaningful difference | 3.831 [3.710, 3.974] | 3.951 [3.738, 4.264] | 0.900 [0.689, 1.107] | 1.337 [1.329, 1.344] | no |
| ints-n100000 | 1.330 [1.296, 1.360] | provisional meaningful difference | 4.088 [3.955, 4.210] | 4.248 [3.862, 4.709] | 15.623 [1.122, 48.170] | 1.087 [1.068, 1.106] | no |
| lists-n1000 | 1.216 [1.176, 1.255] | provisional meaningful difference | 2.860 [2.712, 3.019] | 2.943 [2.833, 3.067] | 1.114 [1.084, 1.144] | 1.369 [1.365, 1.372] | no |
| lists-n10000 | 1.226 [1.188, 1.262] | provisional meaningful difference | 3.157 [2.992, 3.296] | 3.210 [3.007, 3.384] | 1.137 [1.093, 1.179] | 1.342 [1.336, 1.347] | no |
| lists-n100000 | 1.388 [1.362, 1.412] | provisional meaningful difference | 3.251 [3.161, 3.340] | 3.271 [3.146, 3.382] | 1.322 [1.294, 1.349] | 1.044 [1.005, 1.086] | no |
| text-n1000 | 1.207 [1.172, 1.241] | provisional meaningful difference | 1.441 [1.419, 1.464] | 1.441 [1.407, 1.472] | 1.135 [1.103, 1.161] | 1.248 [1.241, 1.255] | no |
| text-n10000 | 1.284 [1.253, 1.312] | provisional meaningful difference | 1.539 [1.484, 1.613] | 1.443 [1.294, 1.599] | 1.223 [1.157, 1.309] | 1.169 [1.144, 1.195] | no |
| text-n100000 | 1.316 [1.284, 1.341] | provisional meaningful difference | 1.575 [1.540, 1.603] | 1.542 [1.451, 1.605] | 1.265 [1.191, 1.323] | 0.963 [0.948, 0.978] | no |
| durable-n10 | 0.973 [0.931, 1.011] | inconclusive | 0.972 [0.924, 1.014] | 1.026 [0.952, 1.096] | 1.006 [0.945, 1.061] | 1.659 [1.651, 1.669] | no |
| durable-n100 | 1.067 [1.016, 1.121] | provisional meaningful difference | 1.063 [1.010, 1.117] | 1.161 [1.072, 1.238] | 1.163 [1.076, 1.238] | 2.856 [2.839, 2.874] | no |
| durable-n1000 | 1.371 [1.340, 1.406] | provisional meaningful difference | 1.368 [1.336, 1.403] | 1.347 [1.237, 1.467] | 1.347 [1.239, 1.466] | 2.423 [2.341, 2.521] | no |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **1.255 [1.243, 1.268]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **1.125 [1.099, 1.150]**.
- Geometric mean **measured-kernel** CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `ints-n100000`, `lists-n1000`, `lists-n10000`, `lists-n100000`, `text-n1000`, `text-n10000`, `text-n100000`): **2.511 [2.466, 2.559]** (same runs, in-process timing).
- Geometric mean measured-kernel CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`): **1.122 [1.095, 1.148]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated. The kernel geometric means use the in-process measured kernel CPU of the same runs (pairs where both processes reported a timing line).

## Gate verdict

**VAL-C-BENCH: FAIL.** Measured compute geometric-mean CPU ratio 1.255 [1.243, 1.268] and measured-kernel ratio 2.511 [2.466, 2.559] stand beside the roadmap figure of 1.25x, which is provisional and unratified; the owner kept 1.25x on 2026-10-27 and asked for the gate to report FAIL honestly while the gap stands. Durable geometric mean 1.125 [1.099, 1.150], reported separately. **No parity claim is made.** A PASS from this section would mean only that the measurements sit inside an unratified figure; it is not an acceptance.

Reasons:

- compute geometric-mean CPU ratio 1.255 is above the provisional 1.25x

## Limitations and disclosures

- Host load average exceeded 1.5 during measurement (start=[17.009765625, 32.5380859375, 36.3818359375], end=[19.54296875, 30.4697265625, 34.96484375]); concurrent background load was present. Timings are reported as taken and none were deleted.
- Cache policy: warm OS cache (the same input files are read repeatedly); a fresh writable SQLite store per durable run; no cold-cache control is claimed.
- The 512 MiB memory budget is not enforced by the operating system in this harness (macOS does not honour RLIMIT_AS reliably); peak RSS is recorded for every run and runs above the budget are flagged.
- The 60 s timeout is enforced by a harness watchdog (SIGKILL) and reported as a failed run.
- Kernel CPU and wall are measured in-process: both candidates run with `--timing` and report CLOCK_PROCESS_CPUTIME_ID and monotonic-clock deltas around the kernel (typed input decoding, evaluation, result validation and encoding; for durable runs after the store is open and before the run result is finalized) on stderr. Process start-up, IR verification, host JSON parsing and output printing are outside the kernel. The derived figure (full-process CPU minus the candidate's startup-case p50) is kept beside it as a cross-check and labelled derived.
- Both Primordial engines bound a host input file (--input-file) at 16 MiB (owner decision 2026-10-27; E_LIMIT above it); every protocol input is under that bound. A case refused at the host boundary would fail correctness and be reported as failed, not worked around.
- Primordial threads iteration through range recursion (the language has no loops) and journals every durable operation with a model-call intent whose identity embeds the full run inputs; the Rust baselines loop and store an input hash in the intent row. Hashing, admission, closure validation, transaction shape, `synchronous=FULL` and receipts are the same. This structural difference is disclosed, not corrected.
- No model or network wait is measured anywhere: the derive adapter is the in-process offline extractive stub.
- Each clean build root compiled its workloads into its own fresh Cargo target directory under the scratch directory (--fresh-root-targets); only the checkout used the shared cache named by PRIMORDIAL_CARGO_TARGET_DIR.

All samples, receipts, hashes and per-run exit codes are in `report.json` next to this file.
