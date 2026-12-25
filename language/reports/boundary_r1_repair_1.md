# Receipt: boundary_r1 repair round 1 — the reference half of the 16 MiB boundary, two parity codes, and a republished benchmark

Lane `boundary_r1`, repair round 1, branch `claude/primordial-language-continue`, 2026-10-27 06:33–06:55 local, Claude
(repair agent). Input: `validation/boundary_scrutiny_r1/report.md` (four defects, read as claims and reproduced first).
Binding texts: `ops/decisions/owner-decisions-2026-10-27.md` ("Raise to 16 MiB in both engines"; "Keep 1.25x, report FAIL
honestly"), `ops/evaluation-protocol.md` revision 1, `ops/contracts/VAL-C-BENCH.md`, `language/AGENTS.md`,
`ops/guides/implementation.md`. Evidence: `reports/boundary_r1_repair_1/` (`logs/`, `probes/`, `protocol-run/`). Scratch left
under `/private/tmp/boundary_r1_repair_1/` (probe files incl. three 16 MiB inputs, the pre-edit and post-edit native probe
binaries, two fresh per-root Cargo targets; about 1.5 GB). Disk stayed above 18 GiB free. Home path replaced by `~` in every
file saved under the repository. No git write of any kind; `VALIDATION.md`, `REMEMBRANCE.md`, `plan.md`,
`BUGS_AND_ITERATIONS.md`, `ops/STATUS.md`, `ops/RESUME.md` untouched (snippets below). No live provider, no
`PRIMORDIAL_LIVE_TRIAL`, full suite not run. Other agents' uncommitted changes were present throughout and were not touched.

An earlier attempt of this repair died before writing anything. It left `/private/tmp/boundary_r1_repair_1/` (its probe
script, a "before" probe log and a "before" unit-test log, both copied into `logs/` with the prefix `dead-attempt-`) and it
had already applied `reports/boundary_r1/main-input-file.patch` to `primordial/__main__.py` (file mtime 06:20:29;
`patch -p1 --dry-run` now reports "Reversed (or previously applied) patch detected"; `git diff` shows exactly the patch's
import line and the one-line switch beside the lockfile lane's edits). I continued from that state and verified it rather than
re-applying.

## Summary

All four validator defects were reproduced in this session and all four are closed in the working tree:

1. **Reference CLI `--input-file` bound (high).** The `__main__.py` switch to `capabilities.read_input_file` is in the tree.
   Through the real CLI on Python 3.11.17 and 3.15.1, a 16 777 216-byte input file completes with value 16777208 and a
   16 777 217-byte file is `E_LIMIT "Host input file exceeds 16 MiB"`, exit 1, identical to the native binary.
   `tests.test_input_boundary` now passes its reference half.
2. **Published benchmark identities stale (medium).** The frozen protocol was rerun unchanged after the tree settled
   (`run.py --fresh-root-targets --publish benchmarks`): 30/30 valid, identity agrees across the checkout and two clean roots
   with fresh Cargo targets, and the published `benchmarks/report.md`/`report.json` are byte-identical to the evidence run and
   pin the hashes the tree builds today (baseline sources and binaries, runtime sources `874ea8f0…`, workload binaries;
   re-checked by hashing the sources and compiling `ints` again afterwards). Gate: **VAL-C-BENCH: FAIL**, compute geometric
   mean **13.24x [13.12, 13.37]** beside the unratified 1.25x, kernel 170.9x, durable 2.97x; no parity claim.
3. **Non-UTF-8 input file: `E_ENCODING` vs `E_INPUT` (low).** One code chosen: `E_ENCODING "Input file must be valid UTF-8"`
   in both engines. The native CLI now checks UTF-8 after the size bound and before JSON syntax (`cli.rs`, 5 lines).
4. **Host configuration bound message (low).** The reference `runtime_cli.read_json` now says `E_LIMIT "Host file exceeds
   1 MiB"` as native does (it said `Host configuration exceeds1MiB`), reads limit + 1 bytes like every other host reader, and
   takes the limit from the new shared constant `capabilities.HOST_CONFIG_FILE_LIMIT`. The bound itself is unchanged.

Why `E_ENCODING` and not `E_INPUT` for defect 3: the reference has always answered `E_ENCODING` for a non-UTF-8 input file
(through `read_source` before the switch, through `read_input_file` after it); `design/host-input-boundary.md` decision 4 said
so before any code; the existing unit assertion in `test_input_boundary.py` said so; and the code names the actual failure
(encoding, not syntax). Native answered `E_INPUT` only because `serde_json` met the bytes first. Choosing `E_INPUT` would have
meant changing an existing assertion to agree with the deviating engine. Recorded as decision 8 in the design file.

## Reproduced

Everything below was run in this session (`probes/probe.py`, outputs in `logs/probe-before.jsonl`; the dead attempt's
`logs/dead-attempt-probe-before.log` shows the state before the patch was applied). Files built by the probe in
`/private/tmp/boundary_r1_repair_1/repro/`: `{"x":"aaa…"}` of exactly 16 777 215 / 16 777 216 / 16 777 217 bytes,
`{"x":"\xff"}`, `{"grants":{}}` padded to 1 048 576 and 1 048 577 bytes, a 67-byte `main.prm`
(`task main(x:Text)->I64 effects[]{return text_len(x);}`) compiled natively, a lockfile for the reference's durable probes.

| # | Defect | Before this repair (observed) |
|---|---|---|
| 1 | Reference `--input-file` at 16 MiB | Dead-attempt log (before the patch, 06:19): reference 3.11 and 3.15 `E_LIMIT "Source exceeds 1 MiB"` for exact16 and over16; native `complete` 16777208 / `E_LIMIT "Host input file exceeds 16 MiB"`. Dead-attempt `test_input_boundary` 3.11: 4 passed, 1 failed (`test_reference_cli_agrees_with_the_native_binary_byte_for_byte`, the receipt's predicted message). My own probe at 06:35 (patch already applied by the dead attempt): both interpreters agree with native on under16 / exact16 / over16 |
| 2 | Stale identities | Each of the five `baseline/src/*.rs` hashes differs from `report.json` `candidates.rust.source_sha256` and equals it once the first line (`// SPDX-License-Identifier: Apache-2.0`) is dropped; the harness's fresh baseline build hashes `62b804cf… / e4f7a788… / c9794a40… / 31653022…` (the validator's numbers) against the pinned `d2b6f225… / 40af8d85… / 2c7798ad… / b394ae07…`; runtime sources pinned `d01ccf28…` while the tree held 20 SPDX lines plus the native `durable.rs` store-semantics check |
| 3 | Non-UTF-8 input file | native `E_INPUT "Inputs must be valid JSON"`; reference 3.11 and 3.15 `E_ENCODING "Input file must be valid UTF-8"`; all exit 1 |
| 4 | Configuration bound | 1 048 577-byte `--capabilities` with a small input file and a durable store: native `E_LIMIT "Host file exceeds 1 MiB"`, reference 3.11/3.15 (`--lock`) `E_LIMIT "Host configuration exceeds1MiB"`; exit 1, no store file on any engine; 1 048 576 bytes accepted by all three |

None of the four is a validator fixture error.

## Fixed

- `primordial/__main__.py` (already switched by the dead attempt; verified, not re-edited): `from .capabilities import
  read_input_file`; `text=read_input_file(args.input_file) if args.input_file else args.inputs`.
- `primordial/native_src/src/cli.rs` (`--input-file` path only): after `read_limited(..., HOST_INPUT_FILE_LIMIT, ...)`,
  `std::str::from_utf8(&bytes).is_err()` → `fail("E_ENCODING", "Input file must be valid UTF-8")`, before `parse_inputs`.
  Inline `--inputs` is untouched (Rust `String` arguments are already UTF-8). Runtime sources hash is now `874ea8f0b0ee…`.
- `primordial/capabilities.py`: `HOST_CONFIG_FILE_LIMIT = 1048576` beside `HOST_INPUT_FILE_LIMIT` (two lines).
- `primordial/runtime_cli.py` `read_json`: bounded read of `HOST_CONFIG_FILE_LIMIT + 1` bytes; `E_LIMIT "Host file exceeds
  1 MiB"`. Used by `--capabilities` and `reconcile --receipt`, which is the same set native reads with its 1 MiB `read()`.
- `tests/test_input_boundary.py` (5 → 6 tests, nothing weakened): new
  `test_both_engines_refuse_a_non_utf8_input_file_with_e_encoding` (code, message, exit on both engines);
  `test_configuration_files_keep_their_one_mib_bound` now also drives the reference CLI with a lock on 1 048 576 and
  1 048 577 bytes (same code and message as native, no store file when refused, exact size accepted);
  `test_capabilities_reader_and_input_reader_bounds` asserts the `E_ENCODING` message beside its code; `setUpClass` mints
  the reference lockfile (refusal, not skip, if it cannot).
- `benchmarks/report.md`, `benchmarks/report.json`: republished from `reports/boundary_r1_repair_1/protocol-run/`
  (SHA-256 `380aac15…` / `7f1295ba…` in both places).
- Records: `ops/decisions/native-input-boundaries.md` (the pending-switch sentence replaced by what landed, plus the two
  parity decisions); `design/host-input-boundary.md` § "Repair round 1" (decisions 7–10, written before the edits).
- No new diagnostic code (`E_ENCODING`, `E_LIMIT` registered); `design/editor/diagnostic-codes.json` not edited.

## Not fixed and why

- **Native `E_BUDGET` after the store is created** (`tests/test_durable_policy.py::test_rejected_arguments_leave_no_store_on_either_engine`,
  engine `native`, `--fuel 0`, `--depth-limit 0`, `--depth-limit 257`): the compiled binary opens `DurableHost` before fuel and
  depth are validated (`cli.rs`: `DurableHost::open` precedes `evaluate`, which raises `E_BUDGET "Positive fuel and depth
  1..256 required"`), so a store file exists after the refusal. Reproduced identically on the pre-edit binary built at 06:19
  (`logs/budget-order-probe.log`): pre-existing, not caused by this repair, not among the four defects, and the assertion
  belongs to another lane's new test (`native_revalidation_r1` O1). Left for the native lane with this evidence.
- **`E_LOCK_REQUIRED` in other lanes' tests** (`test_applications` ×2, `test_distribution` ×1, `test_native_transport_integration`
  ×5): the lockfile lane's owner-decided behaviour (new durable identities need `--lock`) against tests that still run the
  reference without a lock (`logs/unittest-related-py311.log`; reproduced by hand on `apps/inventory.prm`). Not mine to change.
- `test_native_transport_integration` cannot be loaded as `tests.test_native_transport_integration` (it imports a sibling
  module by bare name); loaded through `discover -p` it runs and fails only on `E_LOCK_REQUIRED`. Pre-existing loader shape.
- `read_text` stays at 1 MiB in both engines (undecided, unchanged). The machine was not quiet (load recorded); no profiling.
- The full test suite was not run (integrator). No independent validation of this repair.

## Files Changed

Product: `language/primordial/native_src/src/cli.rs` (UTF-8 check on the input file), `language/primordial/capabilities.py`
(one constant), `language/primordial/runtime_cli.py` (`read_json`). Verified, not edited: `language/primordial/__main__.py`
(switch applied by the dead attempt). Tests: `language/tests/test_input_boundary.py`. Published benchmark:
`language/benchmarks/report.md`, `language/benchmarks/report.json`. Records: `ops/decisions/native-input-boundaries.md`,
`language/design/host-input-boundary.md`. Receipt and evidence: `language/reports/boundary_r1_repair_1.md`,
`language/reports/boundary_r1_repair_1/` (`logs/`, `probes/`, `protocol-run/` with inputs, locks, samples, harness log,
compile receipts, report). Not touched: `diagnostic-codes.json`, `general_runtime.py`, native `durable.rs`, `goldens.py`,
`workloads/*`, `run.py`, `report.py`, any `validation/*`, any other lane's receipt.

## Verification

All commands from `language/` unless stated, `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
`PYTHONPATH=language` for unittest from the repository root, Python 3.11.17 (`~/.local/bin/python3.11`), Python 3.15.1
(`.venv/bin/python`), rustc/cargo 1.99.1 (Homebrew), macOS 27, Apple M4. Logs in `reports/boundary_r1_repair_1/logs/`.

| Check | Command | Observed |
|---|---|---|
| Reproduction, both engines, three interpreters | `python3.11 -I probes/probe.py` (06:35, before my edits) → `logs/probe-before.jsonl` | defects 3 and 4 as in the table above; defect 1 already closed by the applied patch; native binary `681a062e…` |
| Lane test, 3.11 | `PYTHONPATH=language python3.11 -m unittest tests.test_input_boundary -v` (repo root) | **6 passed**, 6.5 s (includes the native rebuild after the `cli.rs` edit) — `logs/unittest-test_input_boundary-py311-after.log` |
| Lane test, 3.15 | same with `.venv/bin/python` | **6 passed**, 1.6 s |
| Probe after the edits, first attempt | `python3.11 -I probes/probe.py` → `logs/probe-after-attempt1-stale-binary.jsonl` | **failed attempt, kept**: `compile` refused `E_HOST_IO "Native output already exists"`, so the native rows still show the stale pre-edit binary (`E_INPUT`) while both reference rows show the repaired answers |
| Probe after the edits, fresh binary | stale binary moved aside, `python3.11 -I probes/probe.py` → `logs/probe-after.jsonl` | native binary `79b0ba0f…`: `invalid-utf8` → `E_ENCODING "Input file must be valid UTF-8"` on native, 3.11, 3.15; `caps-over` → `E_LIMIT "Host file exceeds 1 MiB"` on all three, no store file; `caps-exact` complete on all three; under16/exact16/over16 unchanged and equal across engines |
| Related tests, 3.11 | `python3.11 -m unittest tests.test_native_execution tests.test_durable_policy tests.test_runtime_v1 tests.test_trace tests.test_migration tests.test_providers tests.test_applications tests.test_native_applications tests.test_native_transport_integration tests.test_distribution tests.test_benchmarks` | 128 tests, **6 failures, 2 errors**, 51 s: 4 × `test_durable_policy` native `E_BUDGET` store-creation subtests (pre-existing, see above); `test_applications` ×2 and `test_distribution` ×1 `E_LOCK_REQUIRED`; `test_native_transport_integration` loader error. `test_native_execution` (9), `test_benchmarks` (29), `test_runtime_v1`, `test_trace`, `test_migration`, `test_providers`, `test_native_applications`: all passed within the run — `logs/unittest-related-py311.log` |
| Transport integration via discover | `python3.11 -m unittest discover -s language/tests -p test_native_transport_integration.py` | 2 tests, 5 subtest failures, every one `E_LOCK_REQUIRED` (plus one list-length consequence) — `logs/unittest-test_native_transport_integration-discover-py311.log` |
| Pre-existing budget ordering | `./native-stale-681a062e` and `./native` with `--inputs '{"x":"a"}' --store … --run-id r1 --capabilities caps-small.json --fuel 0` (and `--depth-limit 0`, `257`) | both binaries: `E_BUDGET "Positive fuel and depth 1..256 required"`, store file exists — `logs/budget-order-probe.log` |
| **Full protocol rerun** | `python3.11 benchmarks/run.py --out reports/boundary_r1_repair_1/protocol-run --scratch /private/tmp/boundary_r1_repair_1/scratch --fresh-root-targets --publish benchmarks` | exit 0, 06:40:59–06:50:45 local; **30 cases, 30 valid, 0 failed**; identity agrees across checkout, root-a, root-b (fresh Cargo target per clean root); gate **FAIL** — `logs/protocol-run.log`, `protocol-run/harness.log` |
| Candidate identity | `report.json.candidates.primordial` | workloads `ints 92965880…`, `lists d0d68792…`, `text 72696ae4…`, `durable 5eb085cf…`; runtime sources `874ea8f0b0eeef56b7e5d469754d72743c3a5c9d3f81f193fef767980076e82c`; `python3.11 -m primordial compile benchmarks/workloads/ints.prm --json` afterwards → binary `92965880…`, runtime sources `874ea8f0…` (equal) |
| Baseline identity | `report.json.candidates.rust` | `bench-ints 62b804cf…`, `bench-lists e4f7a788…`, `bench-text c9794a40…`, `bench-durable 31653022…` (the validator's rebuilt hashes); every `source_sha256` equals the working-tree file (checked after the run); `Cargo.lock f5e779b7…` unchanged |
| Compute CPU ratios (full process, 95 % paired bootstrap) | `report.md` | ints 2.51 / 5.81 / 18.68; lists 3.44 / 11.79 / 43.44; text 13.36 / 38.05 / 51.43 (1k / 10k / 100k); geometric mean **13.24 [13.12, 13.37]** over 9 cases; kernel geometric mean **170.9 [167.7, 174.6]**; durable 2.97 [2.95, 2.98] |
| Gate | `report.json.gate` | `status FAIL`, `parity_claimed false`; reasons: geometric mean 13.243 above the provisional 1.25x; nine compute cases above 2x (listed) |
| Published = evidence; no home path | `shasum -a 256` | `benchmarks/report.json` = `protocol-run/report.json` = `380aac15…`; `report.md` = `7f1295ba…`; `grep /Users/…` finds nothing in either, nor in `harness.log` or any staged log |
| Load | `logs/load-before/after-protocol-run.txt`, `logs/load-during-protocol-run.log`, `report.json.host` | before 3.50 / 3.07 / 2.87; after 2.73 / 3.11 / 3.13; 20 one-minute samples every 30 s: min 2.72, median 3.24, max 6.64 (quieter than the 05:29 run's 2.9–10.8; other agents were idle but my own tests ran during the build phase) |
| Registry | `json.load` of `design/editor/diagnostic-codes.json` | valid; 154 codes; not edited |

Comparison with the 05:29 run (same protocol, same machine): compute geometric mean 13.24x here vs 12.79x; kernel 170.9x vs
171.5x; durable 2.97x vs 2.97x; every per-case ratio moved within the load sensitivity already on record (text-n1000 13.4 vs
11.9 is the widest). The gate verdict is unchanged.

## Shared record snippets

### For `language/VALIDATION.md`

```
## 2026-10-27 — boundary_r1 repair 1: reference half landed, parity codes, benchmark republished (Claude)

Receipt: `reports/boundary_r1_repair_1.md`; validator input: `validation/boundary_scrutiny_r1/report.md`.

| Check | Observed result |
|---|---|
| Reference CLI `--input-file`, 3.11 and 3.15 | 16 777 216 bytes → `complete` 16777208; 16 777 217 → `E_LIMIT "Host input file exceeds 16 MiB"`, exit 1; equal to the native binary (`__main__.py` switch in the tree) |
| Non-UTF-8 input file | `E_ENCODING "Input file must be valid UTF-8"` on native, 3.11, 3.15 (native previously `E_INPUT`) |
| Host configuration file 1 048 577 bytes | `E_LIMIT "Host file exceeds 1 MiB"` on native, 3.11, 3.15, no store file (reference previously `Host configuration exceeds1MiB`); 1 048 576 accepted |
| `tests/test_input_boundary.py` | 6 passed on 3.11 and on 3.15 |
| Full frozen protocol, `--fresh-root-targets --publish` | exit 0; 30/30 valid; identity agree (checkout + two clean roots, fresh targets); published report = evidence run (`380aac15…`/`7f1295ba…`); baseline sources and runtime sources (`874ea8f0…`) equal the working tree |
| Ratios | compute geomean **13.24x [13.12, 13.37]**, kernel 170.9x, durable 2.97x; gate **VAL-C-BENCH: FAIL** (owner: keep 1.25x); no parity claim |
| Related tests (3.11) | 128 run: 8 failures/errors, all pre-existing and outside this lane — native `E_BUDGET` after store creation (reproduced on the pre-edit binary), `E_LOCK_REQUIRED` in tests not yet updated for the lockfile decision, one loader-shape error |

Limits: load 2.7–6.6 during the run (recorded); no profiling; `read_text` stays 1 MiB in both engines; full suite not run;
no independent validation of this repair.
```

### For `language/REMEMBRANCE.md`

```
### 2026-10-27 — The other half, and a report that describes its tree

A repair attempt applied the one-line switch and died before saying so; the next one found the file already changed,
checked that it was exactly the patch, and continued instead of re-fixing. With both engines reading the input file the
same way, two small disagreements the validator had seen became decisions: a file that is not UTF-8 is an encoding error
in both engines, because that is what it is and what the reference had always said; and the configuration bound uses one
message, since the other was a typo wearing a different noun. The benchmark was then simply run again, so the hashes it
pins are the ones the tree builds. The gate still says FAIL, and the number moved a little, as numbers do on a shared machine.
```

### For `BUGS_AND_ITERATIONS.md`

```
- boundary_r1 repair 1: `__main__.py` reads `--input-file` through `read_input_file` (both engines agree at 16 MiB and
  16 MiB+1 through the real CLI); native non-UTF-8 input file → `E_ENCODING "Input file must be valid UTF-8"` (was `E_INPUT`);
  reference config bound message → `E_LIMIT "Host file exceeds 1 MiB"` (was `exceeds1MiB`); benchmark republished from a
  fresh protocol run (30/30 valid, identities equal the tree, gate FAIL 13.24x). Open, not this lane: native creates the
  store before `E_BUDGET` for `--fuel 0`/`--depth-limit` (pre-existing); other lanes' tests not yet updated for `--lock`.
```
