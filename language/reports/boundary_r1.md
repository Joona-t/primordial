# Receipt: boundary_r1 — 16 MiB host input bound and VAL-C-BENCH rerun

Lane `boundary_r1`, branch `claude/primordial-language-continue`, 2026-10-27 05:05–05:35 local, Claude (implementer).
Binding inputs: `ops/decisions/owner-decisions-2026-10-27.md` ("Raise to 16 MiB in both engines"; "Keep 1.25x, report
FAIL honestly"), `ops/evaluation-protocol.md` revision 1 (unchanged), `ops/contracts/VAL-C-BENCH.md`. Earlier records read
as claims: `reports/benchmarks_r1.md`, `reports/benchmarks_repair_1.md`, `validation/benchmarks_revalidation_r1/report.md`.
Design written before code: `design/host-input-boundary.md` (new), `design/benchmarks.md` § "Boundary r1". Evidence:
`reports/boundary_r1/` (logs, probes, the tiny run, the full protocol run with every sample, the `__main__.py` patch).
Scratch left in place under `/private/tmp/boundary_r1/` (baseline target, two fresh per-root Cargo targets, binaries,
probe files, a patched copy of the package; about 2.5 GB). Disk stayed above 14 GiB free. Home path replaced by `~` in
saved text. No commit, no push, no branch change; VALIDATION.md, REMEMBRANCE.md, plan.md, BUGS_AND_ITERATIONS.md,
ops/STATUS.md, ops/RESUME.md untouched (snippets below).

## Summary

The host input file bound is 16 MiB (16 × 1048576 bytes) in the native CLI and in the host module the reference CLI
should read through: a file of exactly 16 777 216 bytes is accepted and one more byte is `E_LIMIT "Host input file
exceeds 16 MiB"`, before any store is opened, with configuration files still bounded at 1 MiB. The native engine is
verified through the real binary. The reference CLI's one-line switch lives in `__main__.py`, which another lane is
editing tonight (the lockfile decision landed there while this lane ran), so it is **left undone as a ready patch**
(`reports/boundary_r1/main-input-file.patch`, dry-run clean); applied to a scratch copy, both engines agree byte for
byte on code, message, value and exit status. `tests/test_input_boundary.py` drives both CLIs and **fails on its
reference half until that patch lands**, by design, naming the fix in its message. `Capabilities.file_path` now maps a
symlink loop to `OSError(ELOOP)` on Python 3.11/3.12 through the existing `resolve_existing` helper.

VAL-C-BENCH was rerun under the frozen protocol with the repaired harness: **30 of 30 cases valid**, the three 100k
compute cases measured for the first time, identity agreeing across the checkout and two clean roots each compiled in
its **own fresh Cargo target**, and the published `benchmarks/report.md`/`report.json` regenerated from this run
(byte-identical to the evidence copy; the stale run-1 report is gone). The gate section states **VAL-C-BENCH: FAIL**:
compute geometric-mean CPU ratio **12.79x [12.68, 12.90]** over nine valid cases (full process), **171.5x [168.4, 174.7]**
kernel to kernel, durable 2.97x [2.91, 3.03], beside the unratified 1.25x; every case listed; no parity claim. The
three revalidation lows are closed: the Rust baseline refuses a duplicate `--timing` with `E_ARGUMENT "Duplicate
option"`, `parse_timing` treats negative, NaN and infinite fields as unmeasured, and the durable baseline admits declared
effects up front with `E_PERMISSION "Host has not granted: …"` and no store file, exactly as both Primordial engines do.
The machine was not quiet (other agents; 1-minute load 2.9–10.8, median 5.3 across 24 samples during the run) and the
report says so.

## Implemented

### Host input boundary (owner decision, 16 MiB)

- `primordial/capabilities.py`: `HOST_INPUT_FILE_LIMIT = 16 * 1048576`; `read_input_file(path)` (reads limit + 1 bytes,
  `E_LIMIT "Host input file exceeds 16 MiB"`, UTF-8 decode with `E_ENCODING`); `read_file` default `limit` is now the
  same constant (its callers in `general_runtime.py` and native `durable.rs` still judge `read_text` at 1 MiB, so that
  host operation's observable bound is unchanged and SPEC-v1's `read_text` row stays true); `file_path` resolves through
  `general.checker.resolve_existing`, so a symlink loop is `OSError(ELOOP)` and `read_text` yields `Err "E_FILE_READ"` on
  3.11 as on 3.13+ instead of a `RuntimeError` traceback.
- `primordial/native_src/src/cli.rs`: `read()` split into `read_limited(path, limit, message)`; configuration files
  (`config()`) keep `HOST_CONFIG_FILE_LIMIT` = 1 MiB and `"Host file exceeds 1 MiB"`; `--input-file` uses
  `HOST_INPUT_FILE_LIMIT` and `"Host input file exceeds 16 MiB"`. Nothing else in the file changed (+22/−6 lines).
  Runtime sources hash is now `d01ccf28212aeda78eaeeff424301fb0aa284601ffdd162ab7c2b9aeaf40afd4`.
- `ops/decisions/native-input-boundaries.md`: dated section quoting the owner decision, what the bound governs and what
  it does not, the accepted intent-row cost, and the pending `__main__.py` switch.
- `SPEC-v1.md`: one sentence beside the value limits stating the 16 MiB host input file bound (the `read_text` row is
  untouched, since that operation still stops at 1 MiB in both engines).
- `tests/test_input_boundary.py` (new, 5 tests, real CLI, Cargo required — `RuntimeError` in `setUpClass` when
  absent, never a skip): native exact/over with values, message and exit status, and no store file for a refused durable
  invocation; reference agreement byte for byte (fails until the patch); configuration file at 1 048 576 accepted and
  1 048 577 refused with the old message; `read_file` default and `read_input_file` bounds and `E_ENCODING`; symlink
  loop is `OSError`.
- No new diagnostic code (`E_LIMIT` registered); `design/editor/diagnostic-codes.json` not edited.

### VAL-C-BENCH (lane files under `benchmarks/`, `tests/test_benchmarks.py`)

- `baseline/src/common.rs`: `options()` refuses any repeated option with `E_ARGUMENT "Duplicate option"` (flag and
  valued branches), matching the native CLI.
- `baseline/src/bin/durable.rs`: `admit_declared()` before `Connection::open` — every effect of the five operations must
  have a grant key or `E_PERMISSION "Host has not granted: <sorted>"` and no store file; per-operation admission now
  accepts `default` or `*` and says `E_PERMISSION "Host did not grant <effect> on default"`. `E_CAPABILITY` is gone from
  the baseline. Baselines rebuilt `--offline --locked`: `bench-ints d2b6f225…`, `bench-lists 40af8d85…`,
  `bench-text 2c7798ad…`, `bench-durable b394ae07…` (identical from my lane target and the harness's scratch target);
  `Cargo.lock` unchanged (`f5e779b7…`).
- `run.py`: `parse_timing` accepts only finite, non-negative numbers (others → unmeasured, counted); `--fresh-root-targets`
  gives every clean root its own empty Cargo target under `--scratch` (recorded per root in `report.json`; limitation
  text names the mode); `lock_workloads()` writes `primordial lock` output per workload into `<out>/locks/` and the
  reference interpreter runs with `--lock` (the reference now mints a new durable identity only under `--lock`,
  `E_LOCK_REQUIRED` otherwise — another lane's implementation of the owner's lockfile decision, found by this lane's
  probe and accommodated without touching product code); load averages recorded at start and end; the static boundary
  limitation now states 16 MiB.
- `report.py`: `gate()` → `report.json.gate` and a "Gate verdict" Markdown section: FAIL when any case is invalid, when
  the compute geometric mean (or its upper interval) is above 1.25x, when any valid compute case exceeds 2x, or when
  nothing was measured; the geometric means are printed beside the unratified figure; "No parity claim" repeated; a PASS
  is scoped as a measurement verdict, not an acceptance. Correctness paragraph mentions the per-workload lockfile.
- `tests/test_benchmarks.py`: 25 → 29 tests (negative/NaN/Inf timing fields; 16 MiB limitation text and both
  target-mode texts; baseline duplicate-option and admission discipline by source, no `E_CAPABILITY`; gate FAIL/PASS/FAIL
  on synthetic runs; reference command carries `--lock`, candidates do not).
- Published `benchmarks/report.md` and `benchmarks/report.json` regenerated by `--publish` from the full protocol run
  (`reports/boundary_r1/protocol-run/`), SHA-256 `a198ef41…` / `10a87506…` in both places.

## Left Undone

- **`primordial/__main__.py` switch** (`read_source(args.input_file)` → `read_input_file(args.input_file)` plus one
  import). Not my file; another lane edited it during this session (`E_LOCK_REQUIRED` appeared mid-lane). Patch:
  `reports/boundary_r1/main-input-file.patch` (`patch -p1` from the repository root; dry run clean against the working
  tree at 05:14). Until it lands, the reference CLI answers `E_LIMIT "Source exceeds 1 MiB"` for an input file above
  1 MiB and `tests/test_input_boundary.py::test_reference_cli_agrees_with_the_native_binary_byte_for_byte` **fails**
  (deliberately; it names the fix). The protocol run is unaffected: the reference is never run on the 100k sizes.
- The `read_text` host operation keeps its 1 MiB bound in both engines (`general_runtime.py`, native `durable.rs`,
  neither mine); whether the owner's 16 MiB should also apply there is not decided and not changed.
- VAL-C-PARITY still has no validation record (revalidation finding 3; outside this lane).
- No quiet-machine measurement exists; other agents ran throughout (load recorded). No profiling or optimization.
- The full test suite was not run (integrator). No independent validation of this lane.
- Scratch under `/private/tmp/boundary_r1/` (≈2.5 GB, two fresh Cargo targets) left in place per instructions.

## Files Changed

Product: `language/primordial/capabilities.py`, `language/primordial/native_src/src/cli.rs` (input-file read path only).
Records: `ops/decisions/native-input-boundaries.md` (appended section), `language/SPEC-v1.md` (one sentence after the
value limits), `language/design/host-input-boundary.md` (new), `language/design/benchmarks.md` (appended "Boundary r1").
Benchmark lane: `language/benchmarks/run.py`, `language/benchmarks/report.py`, `language/benchmarks/baseline/src/common.rs`,
`language/benchmarks/baseline/src/bin/durable.rs`, `language/benchmarks/report.md`, `language/benchmarks/report.json`
(regenerated). Tests: `language/tests/test_benchmarks.py` (edited), `language/tests/test_input_boundary.py` (new).
Receipt and evidence: `language/reports/boundary_r1.md`, `language/reports/boundary_r1/` (`logs/`, `tiny-run/`,
`protocol-run/`, `main-input-file.patch`). Not touched: `__main__.py`, `general_runtime.py`, `durable.rs` (native),
`goldens.py`, `workloads/*`, `diagnostic-codes.json`, any other lane's file, `reports/benchmarks_r1*`,
`reports/benchmarks_repair_1*`, `validation/*`.

## Verification

All commands from the repository root unless stated, `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
Python 3.11.17 (`~/.local/bin/python3.11`), Python 3.15.1 (`.venv/bin/python`), rustc/cargo 1.99.1 (Homebrew), macOS 27,
Apple M4, other agents running (load 2.2–10.8). Logs under `reports/boundary_r1/logs/`.

| Check | Command | Observed |
|---|---|---|
| Lane unit tests, 3.11 | `PYTHONPATH=language python3.11 -m unittest tests.test_benchmarks` | **29 passed**, 1.4 s (first run: 1 failure, my assertion counted a doc-comment occurrence; test corrected, `unittest-test_benchmarks-first.log` kept) |
| Lane unit tests, 3.15 | same with `.venv/bin/python` | **29 passed**, 1.4 s |
| Input boundary, 3.11 | `PYTHONPATH=language python3.11 -m unittest tests.test_input_boundary -v` | **4 passed, 1 failed**: native exact 16 MiB → `complete`, value 16777208, exit 0; 16 MiB+1 → `E_LIMIT "Host input file exceeds 16 MiB"`, exit 1, no store file; config 1 048 577 → `E_LIMIT "Host file exceeds 1 MiB"`, 1 048 576 accepted; `read_file`/`read_input_file` bounds; loop → `OSError`. Reference half fails: `E_LIMIT "Source exceeds 1 MiB"` (patch pending, named in the assertion) |
| Input boundary, 3.15 | same with `.venv/bin/python` | same 4 passed / 1 failed (same reason); loop mapping holds where pathlib already raises `OSError` |
| Patched reference (scratch copy of `primordial/` with `main-input-file.patch`) | `patched-reference-probe.log` | exact → `complete`, value 16777208, exit 0; over → `E_LIMIT "Host input file exceeds 16 MiB"`, exit 1; a 1 MiB+ source file still `E_LIMIT "Source exceeds 1 MiB"`; native binary of the same program (`decd2cc8…`) on the same files: identical status/value/code/message/exit |
| Native execution tests after the `cli.rs` change | `python3.11 -m unittest tests.test_native_execution` | **9 passed**, 3.6 s |
| Baseline build | `cargo build --release --offline --locked` into `/private/tmp/boundary_r1/baseline-target` | Finished, no warnings, 3.9 s (`baseline-build-first.log`); hashes equal the harness's fresh scratch build (`baseline-hashes-lane-target.txt`) |
| Baseline probes | `baseline-probes.log` | duplicate `--timing` → `E_ARGUMENT "Duplicate option"` ×4 binaries; duplicate valued option → same; `--timing yes` → `E_ARGUMENT`; single `--timing` unchanged; no `model.call` grant → `E_PERMISSION "Host has not granted: model.call"`, exit 1, **no store file**; `store.read` on `other` → `E_PERMISSION "Host did not grant store.read on default"` (store created, as the product does); `*` grants and protocol grants complete with the golden ids |
| Native and reference on the same capability files | `native-admission-probes.log` | native: `E_PERMISSION "Host has not granted: model.call"`, no store; `"Host did not grant store.read on default"`, store created; duplicate `--timing` → `E_ARGUMENT "Duplicate option"`; reference: same up-front message, no store; wrong-resource probe without `--lock` → `E_LOCK_REQUIRED` (another lane's new behaviour; harness adapted) |
| Reference lock flow | `primordial lock benchmarks/workloads/durable.prm --json --output …` then `run … --lock` | `created`, `lock_hash 452bef8f…`; locked durable run completes with the golden ids |
| Tiny end-to-end | `python3.11 benchmarks/run.py --out reports/boundary_r1/tiny-run --scratch /private/tmp/boundary_r1/scratch --sizes tiny --pairs 2 --warmups 1 --roots 2 --fresh-root-targets` | exit 0, 1:14; 26/26 valid; identity agree with fresh per-root targets; gate FAIL (tiny sizes are start-up dominated: 2.28x); load recorded (`tiny-run.log`) |
| **Full protocol run** | `python3.11 benchmarks/run.py --out reports/boundary_r1/protocol-run --scratch /private/tmp/boundary_r1/scratch --fresh-root-targets --publish benchmarks` (defaults: protocol sizes, 3+20 pairs, 60 s, 2 roots, reference checks) | exit 0, 05:18:14–05:29:19 local; **30 cases, 30 valid, 0 failed**; 818 runs (82 verify, 96 warm-up, 640 measured), exit codes {0: 806, 1: 12 = error-golden edge runs}, 0 timeouts, 0 over the RSS budget; 788/788 completed candidate runs with a timing line; 22/22 reference runs equal to goldens (with `--lock`) |
| Candidate identity | `protocol-run/compile-receipts.json`, `report.json` | `ints f0e993c5…`, `lists f66eb76b…`, `text 6a3baec9…`, `durable d9e6911c…` identical from checkout (shared cache), root-a and root-b (each a fresh Cargo target); runtime sources `d01ccf28…`; rustc 1.99.1 (58cf8f9c3 2026-10-13) |
| Baseline identity | `report.json` | `bench-ints d2b6f225…`, `bench-lists 40af8d85…`, `bench-text 2c7798ad…`, `bench-durable b394ae07…`; `Cargo.lock f5e779b7…`; flags `--edition=2021 -C opt-level=3 -C embed-bitcode=no -C strip=debuginfo` per binary |
| Compute CPU ratios (full process, 95 % paired bootstrap) | `report.md` | ints 2.45 [2.37, 2.55] / 5.70 [5.50, 5.88] / **18.49 [18.26, 18.71]**; lists 3.36 / 11.57 / **42.62 [41.94, 43.30]**; text 11.86 / 36.63 / **49.28 [49.01, 49.54]** (1k / 10k / 100k); geometric mean **12.79 [12.68, 12.90]** over 9 cases |
| Measured-kernel CPU ratios | `report.md` | ints 159 / 193 / 207; lists 226 / 272 / 320; text 97.6 / 102.5 / 102.7; geometric mean **171.5 [168.4, 174.7]** |
| 100k cases (first measurement) | `report.md` | ints-n100000 p50 0.0719 s vs 0.0039 s, RSS 24.2 vs 8.3 MiB; lists-n100000 0.1814 s vs 0.0043 s, 32.5 vs 8.4 MiB; text-n100000 2.300 s vs 0.0465 s, 62.5 vs 36.0 MiB; all golden-equal, inside the 60 s timeout and 512 MiB budget |
| Durable ratios | `report.md` | n10 1.23 [1.21, 1.24]; n100 2.02 [2.00, 2.03]; n1000 10.59 [9.93, 11.26] (15.2 s vs 1.40 s p50); geometric mean 2.97 [2.91, 3.03]; kernel 2.94 |
| Startup-only (CPU p50 s, primordial / rust) | `report.md` | ints 0.0031 / 0.0016; lists 0.0034 / 0.0015; text 0.0036 / 0.0015; durable 0.0048 / 0.0035 |
| Gate | `report.md` § Gate verdict, `report.json.gate` | **FAIL**; reasons: geometric mean 12.790 above the provisional 1.25x; nine valid compute cases above 2x (listed); `parity_claimed: false` |
| Published report equals the evidence run | `shasum` | `benchmarks/report.md` = `protocol-run/report.md` = `a198ef41…`; `report.json` = `10a87506…`; no home path in either or in `harness.log` |
| Load | `load-before/after-protocol-run.txt`, `load-during-protocol-run.log`, `report.json.host` | before 4.19 / 4.41 / 4.17; after 6.53 / 6.38 / 5.24; 1-minute samples every 30 s during the run: 24 samples, min 2.88, median 5.25, max 10.83. Other agents were running; nothing was corrected or rerun |

Comparison with earlier runs (same sizes; run-1 and the validator's run had load 3–15): the six cases measured before
moved within their known load sensitivity (ints-n10000 5.70 here vs 6.40 run-1 vs 5.36 validator; text-n10000 36.6 vs
39.2 vs 37.4; durable-n1000 10.59 vs 10.50 vs 10.40). The compute geometric mean rose from 7.7–8.6x to 12.8x only because
the three 100k cases, at 18–49x, are now inside it; the kernel geometric mean 171.5x sits beside the validator's 162.6x.

## Guidance Suggestions

- Apply `reports/boundary_r1/main-input-file.patch` when `__main__.py` is free, then rerun `tests.test_input_boundary`
  (both interpreters); the failing reference half is the only assertion standing between the lane and the owner's
  "both engines" wording.
- Decide whether `read_text` should also move to 16 MiB; today it stops at 1 MiB in `general_runtime.py` and native
  `durable.rs` while `Capabilities.read_file` reads up to 16 MiB + 1. If it moves, change both callers together and the
  SPEC-v1 row.
- The 100k numbers point at the same places as before, now with protocol weight: `lists` grows from 3.4x to 42.6x
  between 1k and 100k (`list_concat` copying in the range recursion), `text` is 100x kernel to kernel at every size.
  Profile before optimizing, per the protocol.
- A quiet-machine rerun remains the only way to tighten the full-process intervals for the sub-25 ms cases; the kernel
  ratios are the steadier reading until then.
- The owner may want the lockfile lane's `E_LOCK_REQUIRED` reflected in the native binary too (today the compiled
  binary mints new durable identities without a lock, by that lane's design); the harness passes `--lock` only to the
  reference and will need no change either way unless the binary grows a `--lock` option that becomes required.

## Shared record snippets

### For `language/VALIDATION.md`

```
## 2026-10-27 — Host input bound 16 MiB and VAL-C-BENCH rerun (boundary_r1, Claude)

Receipt: `reports/boundary_r1.md`; designs: `design/host-input-boundary.md`, `design/benchmarks.md` § Boundary r1;
decision record: `ops/decisions/native-input-boundaries.md` § 16 MiB.

| Check | Observed result |
|---|---|
| Native CLI `--input-file` | exactly 16 777 216 bytes accepted (value 16777208); 16 777 217 → `E_LIMIT "Host input file exceeds 16 MiB"`, exit 1, no store file; configuration files still `E_LIMIT "Host file exceeds 1 MiB"` at 1 048 577 |
| Reference CLI | `capabilities.read_input_file` implemented and probed in a patched scratch copy (byte-for-byte agreement with native); the one-line `__main__.py` switch is pending (another lane's file); `tests/test_input_boundary.py` reference half fails until it lands |
| `Capabilities.file_path` symlink loop | `OSError(ELOOP)` on 3.11 and 3.15 (no `RuntimeError`) |
| `tests/test_input_boundary.py` (3.11 and 3.15, Cargo) | 4 passed, 1 failed (reference half, pending patch) |
| `tests/test_benchmarks.py` (3.11 and 3.15) | 29 passed each; `tests/test_native_execution.py` 9 passed |
| Full frozen protocol, repaired harness, `--fresh-root-targets --publish` | exit 0; **30/30 valid** (100k cases measured for the first time); identity agree across checkout and two clean roots with fresh Cargo targets; 788/788 candidate runs with timing lines; 22/22 reference runs under `--lock` |
| Compute CPU ratio (primordial/rust) | 2.45x–49.3x per case; geometric mean **12.79x [12.68, 12.90]** over 9 cases; measured kernel **171.5x [168.4, 174.7]**; durable 2.97x [2.91, 3.03] |
| Gate | **VAL-C-BENCH: FAIL** (owner: keep 1.25x, report FAIL honestly); no parity claim; every case listed |
| Baseline lows from the revalidation | duplicate `--timing` → `E_ARGUMENT`; `parse_timing` rejects negative/NaN/Inf; durable admission up front `E_PERMISSION "Host has not granted: …"`, no store file, matching both engines; `E_CAPABILITY` removed |
| Published report | `benchmarks/report.md`/`report.json` regenerated from this run (SHA-256 `a198ef41…`/`10a87506…`), run-1 report replaced |

Limits: machine shared with other agents (1-minute load 2.9–10.8 during the run, recorded); no profiling; VAL-C-PARITY
unvalidated; no independent validation of this lane; `read_text` stays 1 MiB in both engines.
```

### For `language/REMEMBRANCE.md`

```
### 2026-10-27 — The boundary moves, and the gate says what it sees

The owner raised the host input file bound to 16 MiB in both engines. The native half took a dozen lines: the
one reader that had bounded every host file alike now knows an input file from a configuration file. The reference
half is a one-line switch in a file another lane was editing at the time, so it waits as a patch, and the new test
fails on purpose until it lands rather than pretending. With the bound moved, the three 100k benchmark cases were
measured for the first time under the frozen protocol, each clean root in its own fresh Cargo target, and the
published report is finally the run it describes. The gate now prints its verdict instead of leaving it to the
reader: FAIL, 12.8x full-process and 171x kernel to kernel beside an unratified 1.25x, every case listed, no parity
claimed. Along the way the harness learned that the reference mints a durable identity only under a lockfile now,
and that the baseline should refuse what the product refuses, before the store exists.
```

### For `BUGS_AND_ITERATIONS.md`

```
- boundary_r1: host `--input-file` bound 16 MiB in the native CLI and `capabilities.read_input_file`; the reference
  CLI's `__main__.py` switch is a pending patch (reports/boundary_r1/main-input-file.patch); `Capabilities.file_path`
  loop → OSError. VAL-C-BENCH rerun: 30/30 valid, 100k cases measured (18.5x/42.6x/49.3x), compute geomean 12.79x,
  kernel 171.5x, gate FAIL honestly; baseline duplicate option, parse_timing NaN/negative and up-front E_PERMISSION
  fixed. Open: `read_text` still 1 MiB both engines; VAL-C-PARITY unvalidated; machine not quiet.
```
