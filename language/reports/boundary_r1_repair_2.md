# Receipt: boundary_r1 repair round 2 — the lane test learns the native lock, and the benchmark is republished against today's tree

Lane `boundary_r1`, repair round 2, branch `claude/primordial-language-continue`, 2026-10-27 09:19–09:36 local, Claude
(repair agent). Input: `validation/boundary_revalidation_r1/report.md` (two product defects, read as claims and reproduced
first), `reports/boundary_r1_repair_1.md`. Binding texts: `ops/decisions/owner-decisions-2026-10-27.md` ("Raise to 16 MiB in
both engines"; "Require --lock for new identities"; "Keep 1.25x, report FAIL honestly"), `ops/evaluation-protocol.md`
revision 1, `ops/contracts/VAL-C-BENCH.md`, `language/AGENTS.md`, `ops/guides/implementation.md`. Evidence:
`reports/boundary_r1_repair_2/` (`logs/`, `probes/`, `protocol-run/`). Scratch left under `/private/tmp/boundary_r1_repair_2/`
(the pre-repair `ints` binary, two fresh per-root Cargo targets, the harness's clean roots and baseline target, four
post-run identity binaries; 1.3 GB). Disk stayed above 11 GiB free. Home path replaced by `~` in every file saved under the
repository. No git write of any kind; `VALIDATION.md`, `REMEMBRANCE.md`, `plan.md`, `BUGS_AND_ITERATIONS.md`,
`ops/STATUS.md`, `ops/RESUME.md` untouched (snippets below). No live provider, no `PRIMORDIAL_LIVE_TRIAL`, full suite not
run. No `boundary_r1_repair_2.md` existed when I started and `/private/tmp/boundary_r1_repair_2/` was empty: no dead attempt
to continue from. Other lanes' uncommitted changes were present throughout and were not touched; the only files I edited
that another lane also writes are the published `benchmarks/report.json` / `report.md`, which the harness republishes.

## Summary

Both validator defects were reproduced in this session and both are closed in the working tree:

1. **`tests/test_input_boundary.py` red 1/6 (medium).** The native lockfile lane (08:24) made the compiled binary answer
   `E_LOCK_REQUIRED` for a new durable run identity without `--lock`, as the owner decided and as the reference already did;
   the lane test passed `--lock` only to the reference. The two native durable configuration-bound runs now carry the same
   lockfile the test already mints in `setUpClass` (one `main.lock` from `main.prm` names the closure the native binary embeds).
   Nothing asserted was weakened: the 1 048 577-byte configuration is still `E_LIMIT "Host file exceeds 1 MiB"` with no store
   file, the 1 048 576-byte one still completes, on both engines. **6 passed on Python 3.11.17 and on 3.15.1.**
2. **Published benchmark identities stale again (medium).** The frozen protocol was rerun unchanged
   (`run.py --fresh-root-targets --publish benchmarks`, 09:21:05–09:31:08, load 2.1–6.1): 30/30 valid, identity agrees across
   the checkout and two clean roots with fresh Cargo targets, published `benchmarks/report.md` / `report.json` byte-identical to
   the evidence run, and the pinned hashes are what the tree builds now (all four workload binaries and runtime sources
   `5625338b…` re-compiled afterwards and equal; baseline sources, binaries and `Cargo.lock` unchanged and equal). The
   published `run_flags` now show the `--lock` the harness passes to the native candidate. Gate: **VAL-C-BENCH: FAIL**,
   compute geometric mean **13.58x [13.48, 13.67]** beside the unratified 1.25x, kernel 172.2x, durable 3.00x; no parity claim.

Neither defect is a validator fixture error; the validator's reproduction commands gave the same answers here.

## Reproduced

| # | Defect | Before this repair (observed in this session) |
|---|---|---|
| 1 | Lane test red | `PYTHONPATH=language python3.11 -m unittest tests.test_input_boundary -v` → 6 run, **1 FAIL**: `test_configuration_files_keep_their_one_mib_bound`, `('error', 1) != ('complete', 0)`, diagnostic `E_LOCK_REQUIRED "A new durable run identity requires --lock with a verified lockfile; run c does not exist in this store and nothing was created"` — `logs/unittest-before-py311.log` |
| 2 | Stale identities | `python3.11 -m primordial compile benchmarks/workloads/ints.prm --json --output /private/tmp/boundary_r1_repair_2/ints-now` → binary `1a6caf4a14ce…`, runtime sources `5625338b43ab…`; `benchmarks/report.json` pinned `9296588027dc…` / `874ea8f0b0ee…` and `run_flags` `[--json, --input-file, <file>, --fuel, 1000000000000, --timing]` (no `--lock`) while `run.py:538` passes `--lock locks/<family>.lock` to the native candidate — `logs/compile-ints-before.json`; `native_src/{cli,durable,lib,lock}.rs` mtime 08:24:48, `run.py` 08:31:02, `report.json` 06:50:45 |

Root cause of 1, read in `cli.rs`: `--lock` is verified first (line 313), the capabilities file is read before the identity
check, and `E_LOCK_REQUIRED` is judged only when no `--lock` was given and the run does not exist (line 407). So the over-size
configuration refusal (`E_LIMIT`) was never affected and the exact-size run is the one that needs the lock. Root cause of 2:
the harness and the native runtime changed after the 06:40–06:50 run; the report was a faithful record of a tree that no
longer existed, as the validator said.

## Fixed

- `tests/test_input_boundary.py`: both native durable runs in `test_configuration_files_keep_their_one_mib_bound` pass
  `'--lock', str(self.lock)` (two continuation lines); the `setUpClass` comment says the lock serves both engines. No assertion
  changed. The input-bound refusal in `test_native_accepts_exactly_16_mib_and_refuses_one_more_byte` deliberately still runs
  without `--lock`: it shows the 16 MiB bound is judged before the lock requirement and before any store (the validator
  observed the same: over16 → `E_LIMIT` with or without `--lock`).
- `benchmarks/report.md`, `benchmarks/report.json`: republished from `reports/boundary_r1_repair_2/protocol-run/`
  (SHA-256 `69d868c8…` / `67234470…` in both places).
- `design/host-input-boundary.md` § "Repair round 2" (decisions 11–12, this lane's record).
- No product code changed. No new diagnostic code (`design/editor/diagnostic-codes.json` read: valid, 154 codes; not edited).

## Not fixed and why

- **`benchmarks/report.md` line 52** (generated by `report.py`, another lane's file) still explains the per-workload lockfiles
  with "because it mints a new durable run identity only under `--lock`" about the reference interpreter alone; since 08:24
  the native candidate needs the lock too (and `run_flags` now show it). The sentence is true but incomplete; not mine to edit
  tonight. Low.
- **Validator finding 3** (`diagnostic.source`: reference prints the `.prm` path, native `null`) and **finding 4** (`E_HOST_IO`
  OS strings differ): pre-existing envelope differences the validator marked `product_defect: false`, awaiting an owner decision;
  not changed.
- The machine was not quiet (load 2.1–6.1 during the run, disclosed in `report.json.host` and `report.md`); the compute
  geometric mean moved from 13.24x to 13.58x, within the load sensitivity already on record. The gate verdict is unchanged.
- The full test suite was not run (integrator). No independent validation of this repair.

## Files Changed

Tests: `language/tests/test_input_boundary.py`. Published benchmark: `language/benchmarks/report.md`,
`language/benchmarks/report.json`. Record: `language/design/host-input-boundary.md` (appended section). Receipt and evidence:
`language/reports/boundary_r1_repair_2.md`, `language/reports/boundary_r1_repair_2/` (`logs/`, `probes/identity_after.py`,
`protocol-run/` with inputs, locks, samples, harness log, compile receipts, report). Not touched: any product source,
`run.py`, `report.py`, `goldens.py`, `workloads/*`, `diagnostic-codes.json`, any `validation/*`, any other lane's receipt.

## Verification

All commands from `language/` unless stated, `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
`PYTHONPATH=language` for unittest from the repository root, Python 3.11.17 (`~/.local/bin/python3.11`), Python 3.15.1
(`.venv/bin/python`), rustc/cargo 1.99.1 (Homebrew), macOS 27, Apple M4. Logs in `reports/boundary_r1_repair_2/logs/`.

| Check | Command | Observed |
|---|---|---|
| Reproduction 1 | `PYTHONPATH=language python3.11 -m unittest tests.test_input_boundary -v` (repo root, 09:19) | 6 run, 1 FAIL (`E_LOCK_REQUIRED`) — `unittest-before-py311.log` |
| Reproduction 2 | `python3.11 -m primordial compile benchmarks/workloads/ints.prm --json --output /private/tmp/boundary_r1_repair_2/ints-now` | `1a6caf4a…` / `5625338b…` vs pinned `92965880…` / `874ea8f0…` — `compile-ints-before.json` |
| Lane test, 3.11 | same unittest command after the edit | **6 passed**, 1.3 s — `unittest-after-py311.log` |
| Lane test, 3.15 | same with `.venv/bin/python` | **6 passed**, 1.4 s — `unittest-after-py315.log` |
| **Full protocol rerun** | `python3.11 benchmarks/run.py --out reports/boundary_r1_repair_2/protocol-run --scratch /private/tmp/boundary_r1_repair_2/scratch --fresh-root-targets --publish benchmarks` | exit 0, 09:21:05–09:31:08; **30 cases, 30 valid, 0 failed**; 818 samples, 818 ok, 0 timeouts, 0 kept stores; identity agrees across checkout, root-a, root-b — `protocol-run.log`, `protocol-run/harness.log` |
| Identities after the run | `python3.11 -I reports/boundary_r1_repair_2/probes/identity_after.py reports/boundary_r1_repair_2/protocol-run` | **22 checks, 0 problems**: published = evidence (both files); no home path; `run_flags` carry `--lock`; fresh `compile` of ints/lists/text/durable = pinned `1a6caf4a… / 5b47cb0a… / ac46a77c… / 2dd47b72…`, runtime sources `5625338b…` (4/4); baseline sources (5/5) and `Cargo.lock` = pinned — `identity-after.json` (the probe's home-directory check literal was respelled after this run; logic unchanged) |
| Baseline identity | `report.json.candidates.rust` | `bench-ints 62b804cf…`, `bench-lists e4f7a788…`, `bench-text c9794a40…`, `bench-durable 31653022…` — unchanged from the 06:50 run and the validator's rebuild |
| Ratios (full process, 95 % paired bootstrap) | `report.md` | ints 2.50 / 6.12 / 19.50; lists 3.44 / 12.14 / 44.78; text 13.89 / 39.25 / 51.47 (1k / 10k / 100k); compute geometric mean **13.58 [13.48, 13.67]**; kernel geometric mean **172.2 [169.4, 175.2]**; durable 3.00 [2.98, 3.01] |
| Gate | `report.json.gate` | `status FAIL`, `parity_claimed false`; geometric mean 13.575 above the provisional 1.25x; nine compute cases above 2x (listed) |
| Published = evidence | `shasum -a 256` | `report.json` `6723447065d1…` and `report.md` `69d868c81e7a…` in `benchmarks/` and in `protocol-run/` |
| Benchmarks tests | `PYTHONPATH=language python3.11 -m unittest tests.test_benchmarks`; same with `.venv/bin/python` | **29 passed** on each — `unittest-test_benchmarks-py311.log`, `-py315.log` |
| Load | `load-before/after-protocol-run.txt`, `load-during-protocol-run.log`, `report.json.host` | before 2.57 / 2.55 / 3.77; after 3.12 / 3.00 / 3.50; 1-minute samples every 30 s: min 2.13, max 6.14 (my own `test_input_boundary` runs preceded the run; other lanes idle) |
| Registry | `json.load` of `design/editor/diagnostic-codes.json` | valid; 154 codes; not edited |

Comparison with the 06:50 run (same protocol, same machine): compute geometric mean 13.58x vs 13.24x; kernel 172.2x vs
170.9x; durable 3.00x vs 2.97x. Every per-case ratio moved within the load sensitivity already on record. The gate verdict is
unchanged. No native optimization was attempted in this lane.

## Shared record snippets

### For `language/VALIDATION.md`

```
## 2026-10-27 — boundary_r1 repair 2: lane test given the native lock, benchmark republished for today's tree (Claude)

Receipt: `reports/boundary_r1_repair_2.md`; validator input: `validation/boundary_revalidation_r1/report.md`.

| Check | Observed result |
|---|---|
| `tests/test_input_boundary.py` | red 1/6 reproduced (`E_LOCK_REQUIRED` on the native exact-size configuration run); the two native durable configuration runs now carry the lockfile the test already minted; **6 passed on 3.11 and 3.15**; no assertion changed |
| Full frozen protocol, `--fresh-root-targets --publish` | exit 0, 09:21–09:31; 30/30 valid; 818/818 samples ok; identity agrees (checkout + two clean roots, fresh targets); published report = evidence run (`67234470…`/`69d868c8…`) |
| Identities vs the tree | fresh `compile` of all four workloads = pinned (`ints 1a6caf4a…`, runtime sources `5625338b…`); baseline binaries, sources and `Cargo.lock` unchanged and equal; `run_flags` now show `--lock` (22/22 checks) |
| Ratios | compute geomean **13.58x [13.48, 13.67]**, kernel 172.2x, durable 3.00x; gate **VAL-C-BENCH: FAIL** (owner: keep 1.25x); no parity claim |
| `tests/test_benchmarks.py` | 29 passed on 3.11 and 3.15 |

Limits: load 2.1–6.1 during the run (recorded); `report.md` still explains the lockfiles by the reference alone (`report.py`,
other lane); `diagnostic.source` and `E_HOST_IO` message differences await an owner decision; full suite not run; no independent
validation of this repair.
```

### For `language/REMEMBRANCE.md`

```
### 2026-10-27 — Telling the test what its neighbour taught the binary

The second repair changed no product line. A neighbouring lane had taught the compiled binary to demand a lockfile for a new
durable identity, as the owner asked; the lane test already minted that lockfile and handed it to the reference, so the fix was
to hand the same file to the native half. The input-bound refusal keeps running without a lock on purpose, because the point of
that line is that the bound is judged before the lock and before any store. The benchmark was run again, unchanged, so the
report pins the bytes the tree builds now; the gate still says FAIL, and the number moved a third of a unit, as it does on a
shared machine. A report describes a tree at a moment; whenever lanes run side by side, it has to be re-taken last.
```

### For `BUGS_AND_ITERATIONS.md`

```
- boundary_r1 repair 2: `test_input_boundary` native config-bound durable runs now pass `--lock` (6/6 on 3.11 and 3.15; no
  assertion weakened); benchmark republished from a fresh protocol run against today's `native_src` and harness (30/30 valid,
  identities equal the tree 22/22, `run_flags` show `--lock`, gate FAIL 13.58x). Open, not this lane: `report.py` sentence
  about lockfiles names the reference only; `diagnostic.source` and `E_HOST_IO` OS-string differences between engines.
```
