# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-10-26T23:38:57+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `tiny`, seed 26026, 2 measured pairs after 1 warm-up pairs per case, 60 s timeout per run.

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

- toolchain: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)`; flags at run time: `--json --input-file <file> --fuel 1000000000000`
- runtime sources SHA-256: `4f1eb0ed204cc0ed8bc1ecb05ff4686cc046d4db62a33a7926b0842766cead3a`; path remap: `{"~/.cargo/registry/src": "/primordial-build/registry", "/private/tmp/benchmarks_r1/scratch/roots/root-a/language/primordial/native_src": "/primordial-build/native_src", "/private/tmp/primordial-native-readiness/target/program-build": "/primordial-build/program"}`
- two-root identity check: **agree** (binary SHA-256 compared across checkout, root-a, root-b; timed binaries from root-a)

| workload | closure hash | binary SHA-256 (timed root) | roots agreeing |
|---|---|---|---|
| durable | `23b378b4cd84bfff954ecac66d88edef1209ab7a5f05e218ae4e573ccd821d1e` | `e6e572cc9d143fa67a1bdd9c993f3c5734039645972c5e09d287f7c6a312bcb4` | 3/3 |
| ints | `9eff99ec71aadb18fb87f2944e35f260eb6b74f3bd81f27dc8b4e693ec32bc59` | `b919ff3e569a0352de9df41c478e5660bca3120f13fd51ba5cc8c13a8dbb9484` | 3/3 |
| lists | `fe6f6309d8927bd3c10ddde0ae1169f59929e4e76bc6a4dc7b192902fef795a5` | `1fb42ec61aeb9f2a784db41ee5f07c63570b6ed1206f5e273b954f417ddb371f` | 3/3 |
| text | `2f9407a0ee1e9f41ee6d52e521425f5487a36ff532127cf792a195896d13fd25` | `4c8de0f2ed5881169ccea087b6651ff75143cda6b892fbbd67f3ae56db10d9cf` | 3/3 |

### Rust baselines (`cargo build --release --offline --locked`)

- rustc: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew); binary: rustc; commit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67; commit-date: 2026-10-13; host: aarch64-apple-darwin; release: 1.99.1; LLVM version: 23.1.3`; edition `2021`; profile: `release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked`
- Cargo.lock SHA-256: `20e570c8ff4d43009ba2d5918d01f6da250a5fe7ee4c80813e237cd482c5a8d2`; dependencies: ahash 0.8.12, bitflags 2.13.0, block-buffer 0.10.4, cfg-if 1.0.4, cpufeatures 0.2.17, crypto-common 0.1.7, digest 0.10.7, fallible-iterator 0.3.0, fallible-streaming-iterator 0.1.9, generic-array 0.14.7, hashbrown 0.14.5, hashlink 0.9.1, itoa 1.0.18, libc 0.2.186, libsqlite3-sys 0.30.1, memchr 2.8.2, once_cell 1.21.4, pkg-config 0.3.33, primordial-bench-baseline 0.1.0, proc-macro2 1.0.106, quote 1.0.45, rusqlite 0.32.1, serde 1.0.228, serde_core 1.0.228, serde_derive 1.0.228, serde_json 1.0.150, sha2 0.10.9, smallvec 1.15.1, syn 2.0.118, typenum 1.20.0, unicode-ident 1.0.24, vcpkg 0.2.15, version_check 0.9.5, zerocopy 0.8.48, zerocopy-derive 0.8.48, zmij 1.0.21
- run flags: `--json --input-file <file>`

| binary | SHA-256 | rustc flags (from `cargo build -v`) |
|---|---|---|
| bench-durable | `14743c37bcf00a2d9f8590052b69f7cba31e9d607577afe1600f5e4b4f340f30` | `not captured` |
| bench-ints | `d572b4e28fcc22e424020d1a13abf75729b2ab9a76e71a9c6aa9e3c373222cc8` | `not captured` |
| bench-lists | `af5a6162e49bf3c7fb2268f825046fa16680c7c1f583eb8b8cbcf47303a03d40` | `not captured` |
| bench-text | `da021d809c2d49276a663598154ff9268477601a04c9a952f378c3764f1b9ed4` | `not captured` |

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
| ints-startup | primordial | 2 | 0.0030 | 0.0031 | 0.0039 | 6.9 |
| ints-startup | rust | 2 | 0.0013 | 0.0015 | 0.0022 | 1.9 |
| lists-startup | primordial | 2 | 0.0030 | 0.0031 | 0.0039 | 7.3 |
| lists-startup | rust | 2 | 0.0013 | 0.0014 | 0.0022 | 1.9 |
| text-startup | primordial | 2 | 0.0035 | 0.0039 | 0.0045 | 8.0 |
| text-startup | rust | 2 | 0.0014 | 0.0017 | 0.0021 | 1.9 |
| durable-startup | primordial | 2 | 0.0053 | 0.0053 | 0.0068 | 8.5 |
| durable-startup | rust | 2 | 0.0040 | 0.0047 | 0.0060 | 2.8 |

## Timed cases

CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU is derived: full-process CPU minus that candidate's startup p50, and is labelled derived.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | kernel CPU p50 (derived) | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n8 | primordial | 2 | 0.0030 | 0.0000001 | 0.0028 | 0.0032 | 0.0000 | 0.0038 | 0.0042 | 6.9 | 7.0 |
| ints-n8 | rust | 2 | 0.0015 | 0.0000001 | 0.0013 | 0.0017 | 0.0000 | 0.0022 | 0.0026 | 1.9 | 1.9 |
| ints-n32 | primordial | 2 | 0.0032 | 0.0000001 | 0.0030 | 0.0034 | 0.0000 | 0.0041 | 0.0044 | 6.9 | 7.0 |
| ints-n32 | rust | 2 | 0.0015 | 0.0000000 | 0.0014 | 0.0015 | 0.0001 | 0.0022 | 0.0025 | 1.9 | 1.9 |
| lists-n8 | primordial | 2 | 0.0033 | 0.0000000 | 0.0033 | 0.0033 | 0.0003 | 0.0043 | 0.0043 | 7.3 | 7.3 |
| lists-n8 | rust | 2 | 0.0014 | 0.0000000 | 0.0014 | 0.0015 | 0.0000 | 0.0022 | 0.0025 | 1.9 | 1.9 |
| lists-n32 | primordial | 2 | 0.0032 | 0.0000000 | 0.0031 | 0.0033 | 0.0001 | 0.0042 | 0.0043 | 7.4 | 7.4 |
| lists-n32 | rust | 2 | 0.0014 | 0.0000000 | 0.0013 | 0.0015 | 0.0000 | 0.0022 | 0.0024 | 1.9 | 1.9 |
| text-n4 | primordial | 2 | 0.0036 | 0.0000000 | 0.0035 | 0.0036 | 0.0000 | 0.0047 | 0.0048 | 8.2 | 8.3 |
| text-n4 | rust | 2 | 0.0017 | 0.0000001 | 0.0014 | 0.0019 | 0.0000 | 0.0023 | 0.0028 | 1.9 | 1.9 |
| text-n16 | primordial | 2 | 0.0043 | 0.0000000 | 0.0042 | 0.0043 | 0.0008 | 0.0052 | 0.0053 | 8.3 | 8.3 |
| text-n16 | rust | 2 | 0.0014 | 0.0000000 | 0.0013 | 0.0015 | 0.0000 | 0.0023 | 0.0024 | 1.9 | 1.9 |
| durable-n2 | primordial | 2 | 0.0081 | 0.0000001 | 0.0079 | 0.0083 | 0.0026 | 0.0104 | 0.0109 | 8.9 | 9.0 |
| durable-n2 | rust | 2 | 0.0065 | 0.0000000 | 0.0065 | 0.0066 | 0.0025 | 0.0086 | 0.0091 | 3.0 | 3.1 |
| durable-n4 | primordial | 2 | 0.0115 | 0.0000000 | 0.0115 | 0.0116 | 0.0062 | 0.0145 | 0.0145 | 9.0 | 9.1 |
| durable-n4 | rust | 2 | 0.0098 | 0.0000001 | 0.0096 | 0.0099 | 0.0056 | 0.0125 | 0.0130 | 3.2 | 3.2 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|
| ints-n8 | 2.004 [1.650, 2.462] | provisional meaningful difference | 1.632 [1.433, 1.865] | 3.704 [3.683, 3.725] | yes |
| ints-n32 | 2.213 [2.080, 2.349] | provisional meaningful difference | 1.795 [1.653, 1.954] | 3.708 [3.700, 3.717] | yes |
| lists-n8 | 2.300 [2.187, 2.424] | provisional meaningful difference | 1.853 [1.757, 1.961] | 3.908 [3.900, 3.917] | yes |
| lists-n32 | 2.273 [2.125, 2.436] | provisional meaningful difference | 1.857 [1.746, 1.978] | 3.958 [3.950, 3.967] | yes |
| text-n4 | 2.145 [1.839, 2.560] | provisional meaningful difference | 1.863 [1.688, 2.075] | 4.400 [4.392, 4.408] | yes |
| text-n16 | 3.002 [2.799, 3.233] | provisional meaningful difference | 2.250 [2.211, 2.291] | 4.433 [4.425, 4.442] | yes |
| durable-n2 | 1.242 [1.199, 1.286] | provisional meaningful difference | 1.197 [1.139, 1.258] | 2.906 [2.884, 2.928] | no |
| durable-n4 | 1.182 [1.164, 1.200] | provisional meaningful difference | 1.137 [1.116, 1.159] | 2.848 [2.835, 2.861] | no |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n8`, `ints-n32`, `lists-n8`, `lists-n32`, `text-n4`, `text-n16`): **2.303 [2.158, 2.479]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n2`, `durable-n4`), reported separately: **1.212 [1.182, 1.242]**.
- Geometric means cover valid timed compute cases (ints, lists, text) only; durable cases are aggregated separately because they are dominated by SQLite durability work, not language execution. Failed cases are listed, never aggregated.

## Limitations and disclosures

- Other agents were running builds and tests on this machine concurrently while these timings were taken; the machine was not quiet. Timings are reported as taken and none were deleted.
- Cache policy: warm OS cache (the same input files are read repeatedly); a fresh writable SQLite store per durable run; no cold-cache control is claimed.
- The 512 MiB memory budget is not enforced by the operating system in this harness (macOS does not honour RLIMIT_AS reliably); peak RSS is recorded for every run and runs above the budget are flagged.
- The 60 s timeout is enforced by a harness watchdog (SIGKILL) and reported as a failed run.
- Kernel CPU figures are derived (full-process CPU minus the candidate's startup-case p50), not measured.
- Both Primordial engines refuse a host input file above 1 MiB (E_LIMIT); cases whose input exceeds that bound fail correctness at the host boundary and are reported as failed, not worked around.
- Primordial threads iteration through range recursion (the language has no loops) and journals every durable operation with a model-call intent whose identity embeds the full run inputs; the Rust baselines loop and store an input hash in the intent row. Hashing, admission, closure validation, transaction shape, `synchronous=FULL` and receipts are the same. This structural difference is disclosed, not corrected.
- The two clean build roots share the Cargo target cache named by PRIMORDIAL_CARGO_TARGET_DIR (the staged runtime crate is identical for every root); they do not use separate fresh target directories.
- No model or network wait is measured anywhere: the derive adapter is the in-process offline extractive stub.

All samples, receipts, hashes and per-run exit codes are in `report.json` next to this file.
