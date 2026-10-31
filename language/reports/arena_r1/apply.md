# Receipt: apply_and_publish (integrator's serial tail), Primordial night round 4 phase A, 2026-10-31

Lane `apply_and_publish`, alone in the product tree `~/Documents/primordial` (branch `claude/primordial-language-continue`,
HEAD de4712b plus the four returned lanes' uncommitted files). No git commit was made (the integrator commits).
Scratch: `/private/tmp/apply_and_publish/` (test logs, driver script, comparison script) and, as the brief named it,
`/private/tmp/arena_r1/protocol-scratch/` for the protocol run. Toolchain: `~/.local/bin/python3.11` (3.11.17),
Homebrew `cargo 1.99.1` offline/locked, shared target `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
`PRIMORDIAL_LEAN=/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean` (present). `PRIMORDIAL_LIVE_TRIAL` never set.

## Step 1: load and disk before

`reports/arena_r1/protocol-load-before.txt`: `load averages: 2.17 3.78 4.06`; `/private/tmp` 10 GiB free of 228 GiB (96% used).
The machine was not idle before this lane did anything: `ps -Ao pcpu,pid,comm -r` at 08:22 showed `WindowServer` 47.4% and
`Claude Helper` 23.4% CPU, neither of them this lane's.

## Step 2: the arena patch, applied

`recommend_apply` was true, so the patch was applied.

- `git -C ~/Documents/primordial apply --check language/reports/arena_r1/arena.patch`: clean (printed nothing, exit 0).
- `git apply language/reports/arena_r1/arena.patch`: applied; `git status --short language/primordial/` shows exactly
  ` M language/primordial/native_src/src/execution.rs` and ` M language/primordial/native_src/src/value.rs` (the patch's two files;
  `native_backend.py`, `Cargo.toml`, `Cargo.lock` untouched, as the arena receipt states).

Tests, twelve files (every `tests/test_native*.py`, eight of them, plus `test_durable_policy.py`, `test_input_boundary.py`,
`test_compile_hardening.py`, `test_lockfile.py`), Python 3.11.17, shared cargo target, from the repo root:

1. Exactly as the brief words it, `PYTHONPATH=language`: `reports/arena_r1/tests/twelve-py3.11.log`:
   **Ran 124 tests in 122.329s, FAILED (errors=1)**, 123 ok. The one error is the loader, not a test:
   `ERROR: test_native_transport_integration (unittest.loader._FailedTest...)`, `ModuleNotFoundError: No module named
   'test_native_transport'` raised at `language/tests/test_native_transport_integration.py:13`
   (`import test_native_transport as support`), which resolves only with `language/tests` on `sys.path`, as
   `unittest discover -s language/tests` provides. The module never imported, so none of its tests ran and no native code was
   involved; the arena lane recorded the same loader error on its scratch copy (`reports/arena_r1.md`, "Tests"). Kept as evidence.
2. Rerun with `PYTHONPATH=language:language/tests`, same twelve files, same flags: `reports/arena_r1/tests/twelve-py3.11-rerun.log`:
   **Ran 125 tests in 116.870s, OK, exit 0**; 125 ` ... ok` lines, 0 skipped/FAIL/ERROR lines. Per file (counted from the
   `-v` headers): test_compile_hardening 23, test_durable_policy 9, test_input_boundary 9, test_lockfile 11,
   test_native_applications 3, test_native_build 5, test_native_durable 16 (loads as `primordial_native_durable_tests`),
   test_native_execution 10, test_native_general_ir 7, test_native_perf 23, test_native_transport 7,
   test_native_transport_integration 2; sum 125.

No test failed, so the patch stayed applied (`applied=true`). Python 3.15 and the whole-suite `unittest discover` were not run (not in this lane's brief).

## Step 3: the protocol run, last (and the round's quiet-machine attempt)

Command, from `language/`, by the driver `/private/tmp/apply_and_publish/protocol.sh` (date stamps, a background `uptime` sampler
every 60 s, the run, the after-stamp):
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target PYTHONPATH=. ~/.local/bin/python3.11 benchmarks/run.py --out reports/arena_r1/protocol-run --scratch /private/tmp/arena_r1/protocol-scratch --fresh-root-targets --publish benchmarks`

- `protocol-start.txt`: `Sat Oct 31 08:22:18 EET 2026`; `protocol-end.txt`: `Sat Oct 31 08:30:20 EET 2026` (8 min 2 s; the previous
  publish took 8 min 3 s, 15:04:07 to 15:12:10 UTC on 2026-10-29). Exit code 0 (`protocol-run.log`, last line `rc=0`; the log
  has 0 lines matching error/traceback/failed). Log lines `report written: ~/Documents/primordial/language/reports/arena_r1/protocol-run/report.md`
  and `published to ~/Documents/primordial/language/benchmarks`. `cmp` shows `benchmarks/report.md` and `benchmarks/report.json`
  byte-identical to `reports/arena_r1/protocol-run/report.{md,json}`.
- Loads (`protocol-load-during.txt`, nine samples 08:22 to 08:30, 1-minute averages): 4.08, 6.89, 4.50, 3.27, 3.43, 2.82, 2.87,
  2.77, 2.64. `protocol-load-after.txt`: `2.64 3.40 3.93`, 8.9 GiB free. **quiet = false**: no sampled 1-minute load was below 1.0
  (lowest 2.64). The machine was already at 2.1 to 4.1 before this lane ran anything, with `WindowServer` and `Claude Helper` as the
  top CPU users; the 6.89 sample at 08:23 is the three fresh-root runtime builds. The sampler (pid in `/private/tmp/apply_and_publish/sampler.pid`)
  was killed by the driver and confirmed dead afterwards.
- Disk: 10 GiB free before, 9.1 GiB during the root builds, 8.9 GiB after; never near the 1 GiB floor. Used by this lane:
  `/private/tmp/arena_r1/protocol-scratch` 1.2 GiB (two fresh root targets, roots, binaries, stores), `/private/tmp/apply_and_publish` 14 MiB,
  `reports/arena_r1/protocol-run` 25 MiB in the repo. No `target/` was created inside `native_src`.

## Step 4: identity after the publish

- `find language/primordial/native_src language/primordial/native_backend.py -newer language/benchmarks/report.json` printed
  **nothing** (exit 0); `report.json` and `report.md` are dated 08:30, the patched `execution.rs`/`value.rs` 08:17.
- `language/tests/test_benchmark_identity.py` (identity_guard lane) exists; run on 3.11 with `PYTHONPATH=language:language/tests`:
  `reports/arena_r1/tests/test_benchmark_identity.py311.log`: **Ran 7 tests in 0.093s, OK, exit 0** (runtime crate, workload IR and
  generated Rust, release profile, native_backend module, rust baselines, two-root agreement, report.md from the same run).
- `report.json` `candidates.primordial`: `runtime_sources_sha256` `8a6d503e92f0…` (previous publish) -> `5f69e2e48440…` (this publish;
  the arena receipt's `new3` hash); `native_backend_sha256` `66dd3b130716…` (newly recorded; the previous report predates the field);
  `identity_agrees: true`, `fresh_root_targets: true`, "binary SHA-256 compared across checkout, root-a, root-b (fresh Cargo target per
  clean root); timed binaries from root-a"; per workload the binaries agree across all three roots: ints `15c7c8ddabdd…`,
  lists `9a9fd2e389d8…`, text `be37006d94d4…`, durable `e221e483bdab…` (the same four binary hashes the arena receipt lists for
  its `new2`/`new3` builds).

## Geometric means: previous publish (HEAD, 2026-10-29 15:12 UTC) vs this publish (2026-10-31 06:30 UTC)

Both: `ops/evaluation-protocol.md` revision 1, mode `protocol`, seed 26026, 20 measured pairs after 3 warm-up pairs per case, 60 s
timeout, 30 cases, **30 valid, 0 failed** in each; 16 timed cases; 320 measured samples per candidate (plus 48 warm-ups) in each.
95% paired bootstrap intervals, 1000 resamples. Extracted by `reports/arena_r1/compare_reports.py` from the two `report.json` files
(`git show HEAD:language/benchmarks/report.json` and the published one).

| aggregate | previous (HEAD) | this publish | intervals overlap? |
|---|---|---|---|
| compute geomean CPU ratio (9 cases) | **4.197 [4.144, 4.246]** | **4.038 [4.012, 4.064]** | **no** (new high 4.064 < previous low 4.144) |
| compute geomean measured-kernel CPU ratio | **26.117 [25.692, 26.540]** | **24.164 [23.761, 24.592]** | **no** (new high 24.592 < previous low 25.692) |
| durable geomean CPU ratio (3 cases) | **2.258 [2.223, 2.288]** | **2.282 [2.267, 2.298]** | yes (2.267 to 2.288 shared) |
| durable geomean measured-kernel CPU ratio | **2.199 [2.171, 2.226]** | **2.216 [2.201, 2.233]** | yes (2.201 to 2.226 shared) |

Per case (p50 full-process CPU seconds and point ratios from the two reports; `percase.md` in scratch, generated by the same script):

| case | primordial CPU p50 s, previous -> new | rust CPU p50 s, previous -> new | CPU ratio previous -> new | measured-kernel ratio previous -> new |
|---|---|---|---|---|
| ints-n1000 | 0.0032 -> 0.0032 | 0.0016 -> 0.0015 | 2.08 -> 2.10 | 20.74 -> 21.76 |
| ints-n10000 | 0.0043 -> 0.0041 | 0.0017 -> 0.0017 | 2.40 -> 2.45 | 24.64 -> 24.65 |
| ints-n100000 | 0.0145 -> 0.0144 | 0.0039 -> 0.0038 | 3.72 -> 3.80 | 26.64 -> 26.91 |
| ints-startup | 0.0032 -> 0.0030 | 0.0016 -> 0.0015 | 2.04 -> 2.03 | 8.71 -> 10.00 |
| lists-n1000 | 0.0037 -> 0.0035 | 0.0016 -> 0.0015 | 2.28 -> 2.30 | 27.11 -> 25.46 |
| lists-n10000 | 0.0062 -> 0.0058 | 0.0018 -> 0.0017 | 3.44 -> 3.36 | 42.19 -> 37.12 |
| lists-n100000 | 0.0318 -> 0.0291 | 0.0042 -> 0.0040 | 7.56 -> 7.15 | 46.77 -> 42.33 |
| lists-startup | 0.0034 -> 0.0031 | 0.0015 -> 0.0014 | 2.16 -> 2.17 | 8.81 -> 9.19 |
| text-n1000 | 0.0086 -> 0.0079 | 0.0021 -> 0.0020 | 4.12 -> 3.88 | 19.12 -> 16.44 |
| text-n10000 | 0.0513 -> 0.0460 | 0.0060 -> 0.0062 | 8.41 -> 7.46 | 19.92 -> 17.16 |
| text-n100000 | 0.4714 -> 0.4165 | 0.0443 -> 0.0456 | 10.64 -> 9.12 | 20.38 -> 17.24 |
| text-startup | 0.0037 -> 0.0036 | 0.0016 -> 0.0015 | 2.33 -> 2.36 | 9.32 -> 7.74 |
| durable-n10 | 0.0182 -> 0.0174 | 0.0166 -> 0.0159 | 1.09 -> 1.09 | 1.00 -> 1.00 |
| durable-n100 | 0.2137 -> 0.2120 | 0.1397 -> 0.1381 | 1.52 -> 1.52 | 1.52 -> 1.52 |
| durable-n1000 | 10.2185 -> 10.0362 | 1.4570 -> 1.3983 | 6.96 -> 7.15 | 6.99 -> 7.18 |
| durable-startup | 0.0048 -> 0.0045 | 0.0035 -> 0.0032 | 1.37 -> 1.38 | 4.13 -> 5.31 |

previous runtime_sources_sha256 8a6d503e92f04a75a94c288c59016996a6615bffcead6b2357c2707eeb736135
new      runtime_sources_sha256 5f69e2e484406403f31a09b01c412e7d9c92d7ff726e730f3f9da1fd8e325159
previous native_backend_sha256 None
new      native_backend_sha256 66dd3b130716a8fb89e901b94032401c61a5a4c43ade1ad7ea8d56be96f427b4

Reading, not a verdict: the text and lists cases moved in the direction the arena lane measured (text-n100000 primordial CPU p50
0.4714 -> 0.4165 s, -11.6%; text-n10000 0.0513 -> 0.0460, -10.3%; lists-n100000 0.0318 -> 0.0291, -8.5%), ints is unchanged
within a tenth of a millisecond, and the durable cases moved with their Rust baselines (both faster this run), which is machine
state, not the patch. Two publishes on a loaded machine two days apart are not a controlled A/B; the arena lane's alternating
sessions are the before/after evidence, this publish is the frozen-protocol identity of record. The gate still reports no parity
(compute 4.038 above the provisional 1.25x; every compute case above 2x), as before.

## Files changed by this lane

Modified (the patch): `language/primordial/native_src/src/execution.rs`, `language/primordial/native_src/src/value.rs`.
Modified (the publish): `language/benchmarks/report.json`, `language/benchmarks/report.md`.
New, under `language/reports/arena_r1/`: `apply.md` (this receipt), `protocol-load-before.txt`, `protocol-load-during.txt`,
`protocol-load-after.txt`, `protocol-start.txt`, `protocol-end.txt`, `protocol-run.log`, `protocol-run/` (the harness's evidence
directory: `report.md`, `report.json`, `harness.log`, `baseline-build.log`, `compile-receipts.json`, `goldens.json`, `samples.jsonl`,
`inputs/`, `locks/`, `runs/`; 25 MiB), `tests/twelve-py3.11.log`, `tests/twelve-py3.11-rerun.log`,
`tests/test_benchmark_identity.py311.log`, `compare_reports.py`.
Outside the repo: two rows appended to `~/.claude/data/ledger-pending.jsonl` (one deliveries, one failures for the loader-path
defect above; the Mac mini does not resolve from this network): queued, not recorded.

Not done: no git commit (integrator's); no Python 3.15 run; no whole-suite `unittest discover`; no Lean invocation (the lane did not
need it; the binary is present); nothing under `native_src/` or `native_backend.py` edited beyond `git apply` of the arena patch.
Home paths in every file this lane wrote into the repository were rewritten to `~/…` (the CLAUDE.md home-path grep, the one run before any public push,
over `reports/arena_r1`, `benchmarks/report.md`, `benchmarks/report.json`: no match).
