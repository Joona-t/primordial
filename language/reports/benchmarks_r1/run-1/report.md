# VAL-C-BENCH report: Primordial native vs equivalent-work Rust

Generated 2026-10-26T23:51:15+00:00 under `ops/evaluation-protocol.md` revision 1 (frozen). Mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s timeout per run.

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
| bench-durable | `14743c37bcf00a2d9f8590052b69f7cba31e9d607577afe1600f5e4b4f340f30` | `rustc --crate-name bench_durable --edition=2021 src/bin/durable.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=c48a1c88370c48c9 -C extra-filename=-6ebb6873ed1a4813 --out-dir /private/tmp/benchmarks_r1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/benchmarks_r1/scratch/baseline-target/release/deps --extern rusqlite=/private/tmp/benchmarks_r1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/benchmarks_r1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/benchmarks_r1/scratch/baseline-target/release/deps/libsha2-c536c3339eee9b20.rlib` |
| bench-ints | `d572b4e28fcc22e424020d1a13abf75729b2ab9a76e71a9c6aa9e3c373222cc8` | `rustc --crate-name bench_ints --edition=2021 src/bin/ints.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=10b0353a985e2889 -C extra-filename=-da50fb46fff42a89 --out-dir /private/tmp/benchmarks_r1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/benchmarks_r1/scratch/baseline-target/release/deps --extern rusqlite=/private/tmp/benchmarks_r1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/benchmarks_r1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/benchmarks_r1/scratch/baseline-target/release/deps/libsha2-c536c3339eee9b20.rlib` |
| bench-lists | `af5a6162e49bf3c7fb2268f825046fa16680c7c1f583eb8b8cbcf47303a03d40` | `rustc --crate-name bench_lists --edition=2021 src/bin/lists.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=61b2adb4b3782a50 -C extra-filename=-4e7839f99a158b70 --out-dir /private/tmp/benchmarks_r1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/benchmarks_r1/scratch/baseline-target/release/deps --extern rusqlite=/private/tmp/benchmarks_r1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/benchmarks_r1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/benchmarks_r1/scratch/baseline-target/release/deps/libsha2-c536c3339eee9b20.rlib` |
| bench-text | `da021d809c2d49276a663598154ff9268477601a04c9a952f378c3764f1b9ed4` | `rustc --crate-name bench_text --edition=2021 src/bin/text.rs --error-format=json --json=diagnostic-rendered-ansi,artifacts,future-incompat --crate-type bin --emit=dep-info,link -C opt-level=3 -C embed-bitcode=no --check-cfg 'cfg(docsrs,test)' --check-cfg 'cfg(feature, values())' -C metadata=9936ad7da9ec7d0b -C extra-filename=-f8d734a75bbb53ca --out-dir /private/tmp/benchmarks_r1/scratch/baseline-target/release/deps -C strip=debuginfo -L dependency=/private/tmp/benchmarks_r1/scratch/baseline-target/release/deps --extern rusqlite=/private/tmp/benchmarks_r1/scratch/baseline-target/release/deps/librusqlite-7c2821e8a43a7bde.rlib --extern serde_json=/private/tmp/benchmarks_r1/scratch/baseline-target/release/deps/libserde_json-1ed3bf2fc2fc4aee.rlib --extern sha2=/private/tmp/benchmarks_r1/scratch/baseline-target/release/deps/libsha2-c536c3339eee9b20.rlib` |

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
| ints-startup | primordial | 20 | 0.0025 | 0.0026 | 0.0035 | 6.9 |
| ints-startup | rust | 20 | 0.0013 | 0.0014 | 0.0021 | 1.9 |
| lists-startup | primordial | 20 | 0.0028 | 0.0029 | 0.0037 | 7.3 |
| lists-startup | rust | 20 | 0.0013 | 0.0013 | 0.0022 | 1.9 |
| text-startup | primordial | 20 | 0.0031 | 0.0033 | 0.0042 | 8.0 |
| text-startup | rust | 20 | 0.0013 | 0.0014 | 0.0022 | 1.9 |
| durable-startup | primordial | 20 | 0.0052 | 0.0055 | 0.0072 | 8.4 |
| durable-startup | rust | 20 | 0.0038 | 0.0042 | 0.0061 | 2.8 |

## Timed cases

CPU is user+system seconds of the child process (`wait4`); wall is around the process; RSS is `ru_maxrss`. Kernel CPU is derived: full-process CPU minus that candidate's startup p50, and is labelled derived.

| case | candidate | n | CPU mean s | CPU var | CPU p50 | CPU p95 | kernel CPU p50 (derived) | wall p50 | wall p95 | RSS p50 MiB | RSS max MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n1000 | primordial | 20 | 0.0033 | 0.0000000 | 0.0033 | 0.0035 | 0.0008 | 0.0042 | 0.0046 | 7.2 | 7.3 |
| ints-n1000 | rust | 20 | 0.0013 | 0.0000000 | 0.0013 | 0.0014 | 0.0000 | 0.0021 | 0.0025 | 2.0 | 2.0 |
| ints-n10000 | primordial | 20 | 0.0096 | 0.0000000 | 0.0096 | 0.0097 | 0.0070 | 0.0106 | 0.0110 | 8.8 | 8.9 |
| ints-n10000 | rust | 20 | 0.0015 | 0.0000000 | 0.0015 | 0.0015 | 0.0002 | 0.0023 | 0.0026 | 2.4 | 2.4 |
| lists-n1000 | primordial | 20 | 0.0046 | 0.0000000 | 0.0046 | 0.0047 | 0.0018 | 0.0055 | 0.0057 | 7.9 | 7.9 |
| lists-n1000 | rust | 20 | 0.0013 | 0.0000000 | 0.0013 | 0.0014 | 0.0000 | 0.0022 | 0.0023 | 2.0 | 2.0 |
| lists-n10000 | primordial | 20 | 0.0204 | 0.0000000 | 0.0204 | 0.0206 | 0.0176 | 0.0214 | 0.0217 | 10.4 | 10.4 |
| lists-n10000 | rust | 20 | 0.0016 | 0.0000000 | 0.0015 | 0.0016 | 0.0003 | 0.0025 | 0.0026 | 2.5 | 2.5 |
| text-n1000 | primordial | 20 | 0.0260 | 0.0000002 | 0.0259 | 0.0266 | 0.0227 | 0.0268 | 0.0276 | 9.1 | 9.2 |
| text-n1000 | rust | 20 | 0.0018 | 0.0000000 | 0.0018 | 0.0019 | 0.0005 | 0.0027 | 0.0029 | 2.4 | 2.4 |
| text-n10000 | primordial | 20 | 0.2356 | 0.0000912 | 0.2338 | 0.2388 | 0.2306 | 0.2351 | 0.2399 | 14.0 | 14.2 |
| text-n10000 | rust | 20 | 0.0060 | 0.0000000 | 0.0060 | 0.0064 | 0.0047 | 0.0070 | 0.0075 | 5.0 | 5.0 |
| durable-n10 | primordial | 20 | 0.0186 | 0.0000002 | 0.0184 | 0.0195 | 0.0132 | 0.0228 | 0.0240 | 9.2 | 9.3 |
| durable-n10 | rust | 20 | 0.0158 | 0.0000003 | 0.0155 | 0.0168 | 0.0117 | 0.0193 | 0.0207 | 3.4 | 3.5 |
| durable-n100 | primordial | 20 | 0.2680 | 0.0000105 | 0.2675 | 0.2733 | 0.2623 | 0.3082 | 0.3871 | 15.6 | 15.7 |
| durable-n100 | rust | 20 | 0.1359 | 0.0000073 | 0.1352 | 0.1398 | 0.1314 | 0.1687 | 0.2187 | 4.3 | 4.4 |
| durable-n1000 | primordial | 20 | 15.3173 | 0.5733654 | 14.9810 | 16.4919 | 14.9757 | 18.2249 | 20.2075 | 27.0 | 29.3 |
| durable-n1000 | rust | 20 | 1.4595 | 0.0081705 | 1.4315 | 1.6126 | 1.4277 | 2.5124 | 3.8031 | 9.2 | 9.3 |

### Ratios (primordial / rust, 95% paired bootstrap)

| case | CPU ratio [95% interval] | classification | wall ratio | RSS ratio | per-case > 2x |
|---|---|---|---|---|---|
| ints-n1000 | 2.518 [2.461, 2.576] | provisional meaningful difference | 1.927 [1.887, 1.976] | 3.677 [3.671, 3.682] | yes |
| ints-n10000 | 6.398 [6.276, 6.518] | provisional meaningful difference | 4.426 [4.335, 4.519] | 3.622 [3.616, 3.629] | yes |
| lists-n1000 | 3.516 [3.458, 3.572] | provisional meaningful difference | 2.521 [2.452, 2.591] | 3.971 [3.962, 3.983] | yes |
| lists-n10000 | 13.132 [12.926, 13.331] | provisional meaningful difference | 8.656 [8.513, 8.801] | 4.176 [4.170, 4.184] | yes |
| text-n1000 | 14.312 [14.062, 14.560] | provisional meaningful difference | 9.827 [9.670, 9.979] | 3.818 [3.803, 3.831] | yes |
| text-n10000 | 39.210 [38.404, 40.239] | provisional meaningful difference | 33.723 [32.923, 34.755] | 2.822 [2.816, 2.830] | yes |
| durable-n10 | 1.179 [1.155, 1.204] | provisional meaningful difference | 1.178 [1.154, 1.202] | 2.721 [2.706, 2.733] | no |
| durable-n100 | 1.972 [1.951, 1.992] | provisional meaningful difference | 1.697 [0.722, 3.990] | 3.575 [3.471, 3.649] | no |
| durable-n1000 | 10.495 [10.332, 10.636] | provisional meaningful difference | 6.829 [5.661, 8.053] | 2.919 [2.856, 2.985] | yes |

## Aggregates

- Geometric mean CPU ratio over valid compute cases (`ints-n1000`, `ints-n10000`, `lists-n1000`, `lists-n10000`, `text-n1000`, `text-n10000`): **8.645 [8.578, 8.709]** (95% joint paired bootstrap). Roadmap figure 1.25x is provisional and unratified; this number is reported beside it, not judged against it.
- Geometric mean CPU ratio over valid durable cases (`durable-n10`, `durable-n100`, `durable-n1000`), reported separately: **2.901 [2.873, 2.930]**.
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
