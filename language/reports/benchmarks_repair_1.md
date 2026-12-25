# Receipt: benchmarks_repair_1 — repair of the bench_scrutiny_r1 findings (VAL-C-BENCH)

Repair lane for `benchmarks`, branch `claude/primordial-language-continue`, 2026-10-27 03:4x–04:0x local, Claude.
Input: `validation/bench_scrutiny_r1/report.md` (read as a claim; every finding below was reproduced by my own
commands first). Binding texts unchanged: `ops/evaluation-protocol.md` revision 1, `ops/contracts/VAL-C-BENCH.md`.
Evidence directory: `reports/benchmarks_repair_1/` (logs, probes, the tiny end-to-end run; home path replaced by `~`).
Scratch: `/private/tmp/benchmarks_repair_1/` (baseline target, trial copy of `language/` with its own 529 MB Cargo
target, compiled binaries, probe files), left in place. Disk stayed above 20 GiB free. No commit, no push, no branch
change, no edit to VALIDATION.md / REMEMBRANCE.md / plan.md / BUGS_AND_ITERATIONS.md / ops/STATUS.md / ops/RESUME.md.

## Summary

Three of the four findings are fixed at root cause and tested: the harness now compares goldens type-strictly
(finding 4), the Rust `text` baseline uses checked additions (finding 2), and the "measured-kernel" CPU/wall figures
the protocol asks for are now **measured inside each process** by an opt-in `--timing` host flag in both the
Primordial native CLI (product, `native_src/src/cli.rs`) and the Rust baselines, with the former derived figure kept
as a labelled cross-check (finding 3). The fourth, the 1 MiB `--input-file` boundary that makes the three 100k cases
unmeasurable (finding 1), is **not changed**: it is the host-boundary decision that the lane, the validator and the task
all assign to the owner. I traced its root cause in both engines (an inherited reader limit, not a decided bound) and
ran a scratch trial in a *copy* of `language/` with only that bound raised, so the decision can be made on numbers:
all three 100k cases then complete golden-equal in 0.09–2.9 s CPU at 24–64 MiB RSS.

The published `benchmarks/report.md` / `report.json` are still run-1's (valid for what they measured; schema 1). A full
protocol run under the repaired harness was **not run** in this lane (time); the repaired harness was exercised
end-to-end at tiny sizes (26/26 valid, every completed candidate run carrying an in-process timing line). The native
binaries' hashes change with the runtime source (`runtime_sources_sha256` `4f1eb0ed…` → `1c21b5f5…`), as do the
baselines' (`text` for the fix, all four for `--timing`); run-1's recorded identities remain correct for run-1.

## Reproduced

All commands from `language/`, Python 3.11.17 (`~/.local/bin/python3.11`), rustc/cargo 1.99.1 (Homebrew),
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`, macOS 27, Apple M4, other agents
building concurrently (load 3–15).

| # | Finding | What I ran | Observed |
|---|---|---|---|
| 1 | 100k cases unmeasurable: 1 MiB host input | compiled `ints/lists/text.prm` (hashes `b919ff3e…`, `1fb42ec6…`, `4c8de0f2…` = run-1); ran each on `run-1/inputs/<f>-n100000.json` (1 349 054 / 1 349 080 / 6 993 673 bytes) `--json --input-file --fuel 1000000000000`; reference `primordial run ints.prm --input-file …` | native: `{"status":"error","diagnostic":{"code":"E_LIMIT","message":"Host file exceeds 1 MiB"}}` exit 1, all three; reference: `E_LIMIT "Source exceeds 1 MiB"` exit 1; validator's `bench-*` on the same files: complete, exit 0, golden values |
| 2 | `text.rs` unchecked `+=` | read `text.rs:28-32`, `Cargo.toml` `[profile.release]` (`debug=0`, `incremental=false`, no `overflow-checks`), run-1's recorded rustc flags (no `-C overflow-checks`); compiled `probes/wrap.rs` (`i64::MAX += 1` through `black_box`) with `rustc -O` and without | `rustc -O` prints `-9223372036854775808`, exit 0 (silent wrap); debug build panics "attempt to add with overflow", exit 101. `report.json` `bench-text` flags contain no `overflow-checks` |
| 3 | kernel derived, kernel wall absent | `report.json` → `cases[ints-n10000].timing.primordial` keys | `kernel_cpu.derived_from = "full-process cpu minus … derived, not measured"`, `kernel_wall present: False`; limitation line "Kernel CPU figures are derived …" present |
| 4 | normalizer `==` accepts `true`/`42.0` | `run.normalize(b'{"status":"complete","value":true}') == {…"value":1}` etc. | `True True`, and nested `{"kept":4.0,"total":true} == {"kept":4,"total":1}` → `True` |

## Fixed

### Finding 4 — type-strict golden comparison (`benchmarks/run.py`, tests)

`typed()` tags every value by kind (bool / int / float / str / null / list / dict, dict keys sorted and exact) and
`strict_equal()` compares the tagged forms; `run_once` uses it instead of `==`. `normalize()` is unchanged (it still
strips engine envelopes). Tests: `test_strict_comparison_rejects_bool_and_float_for_int` (bool-for-int, float-for-int,
nested, list element, string-for-int, extra record key all rejected; equal structures accepted, including the durable
golden through `golden_comparable`). Run-1's correctness stands: the validator's strict rerun found no mismatch and the
tiny run under the strict comparator is 26/26 valid.

### Finding 2 — checked counters in the `text` baseline (`benchmarks/baseline/src/bin/text.rs`, `common.rs`, tests)

`records`, `tokens`, `scalars`, `matches` now go through `common::checked_add` (`E_OVERFLOW` on overflow, the same
diagnostic and style as `ints.rs`/`lists.rs` and the workload's checked `+`), and every length through
`common::count` (`i64::try_from`; `lists.rs`'s `mapped.len() as i64` too). `overflow-checks = true` was rejected: it would
change the profile of every instruction in the baseline rather than the four counters, and the baselines mirror the
native runtime's release profile. No input under the host boundary can overflow these counters, so the fix is covered
by a source-discipline test (`BaselineSourceTests`: no `+=`/`-=`/`*=`, no `wrapping_`/`unchecked_`/`saturating_`/
`overflowing_`, no `as i64`, four `checked_add` calls in `text.rs`, no `overflow-checks = false`) and by the rebuilt
binary reproducing all 30 goldens, including `text-n100000` (`records 100000, tokens 749093, scalars 3638188, matches
19217, first_match rec-000005, longest 12`). Measured values at protocol sizes cannot change; the hash does:
`bench-text ea14c96a…` (was `da021d80…`).

### Finding 3 — measured kernel CPU and wall (`native_src/src/cli.rs`, baselines, `run.py`, `report.py`, tests)

In a fresh-process-per-run design only the process can measure its kernel. Both candidates accept an opt-in host flag
`--timing` and print one line on **stderr** after the kernel completes:
`{"timing":{"schema":"primordial-timing-1","startup_cpu_seconds":…,"kernel_cpu_seconds":…,"kernel_wall_seconds":…}}`.

- Native CLI (`cli.rs`, +40/−2 lines): `--timing` joins `--json`/`--attest` as a boolean option (duplicate → `E_ARGUMENT`
  as before); `Timing::start` at the top of `evaluate`, `report` after `value::validate` + `value::to_json`, before the
  result is printed. CPU is `libc::clock_gettime(CLOCK_PROCESS_CPUTIME_ID)` (libc is already a direct dependency), wall
  `std::time::Instant`. Nothing is printed when the kernel fails; stdout, exit codes, diagnostics and semantics are
  untouched; the program cannot observe the flag. No new diagnostic code.
- Baselines (`common.rs` + the four binaries): same flag, same clocks, same line. Kernel boundaries match the native
  CLI: start after the host parsed the input bytes to generic JSON (durable: after store open and run row), typed
  decoding inside, end when the result value is built (durable: before the `g_runs` result update). `durable.rs` moved
  its `text_list` typed decoding after the store open to mirror `DurableHost::open` → `evaluate`. `Cargo.toml` adds
  `libc = "=0.2.186"` (already in the offline registry and the lock as a transitive dependency); `Cargo.lock` changed by
  exactly one line (`"libc",` under the package's dependencies; before/after copies in the evidence dir). Baselines
  still build `--offline --locked -v` with no warnings.
- Harness: passes `--timing` to both candidates (never to the reference); `parse_timing()` splits the timing line from
  the rest of stderr; per-run `kernel_cpu`, `kernel_wall`, `startup_cpu_inproc`, `timing_measured`; a timed case whose
  measured runs lack a timing line gets a limitation line (none occurred). `report.py` (schema
  `primordial-benchmark-report-2`) summarizes the measured kernel metrics with the count of unmeasured runs, bootstraps
  paired `kernel_cpu`/`kernel_wall` ratios over the pairs where both processes reported, adds
  `compute_geomean_kernel_cpu_ratio` / `durable_geomean_kernel_cpu_ratio`, renames the derived figure to
  `derived_kernel_cpu` (labelled derived, kept as a cross-check), and the Markdown has "kernel CPU p50 (measured)",
  "kernel wall p50 (measured)", "derived kernel CPU p50" and "kernel CPU ratio [95%] (measured)" columns. The static
  limitation line now states how the kernel is measured and what lies outside it.
- Clock check (`probes/clocks.py`, `probes/wait4_vs_clock.py`): in one process `CLOCK_PROCESS_CPUTIME_ID` and
  `getrusage` deltas agree to 1 µs (ratio 1.000 over 0.05 s and 0.5 s busy loops, both 1 µs resolution); for a child,
  `wait4` CPU 0.041837 s vs in-process startup+kernel 0.041799 s (`bench-text`, 100k records), three runs within 0.1 %.
  So the in-process figures are on the same scale as the harness's `wait4` figures.
- Why not also the reference interpreter: it is never timed by the protocol, and `__main__.py` is being edited by
  another lane (uncommitted changes in the working tree). This leaves `--timing` a native-only host option; it carries
  no semantics.

Tiny-run reading (not a protocol measurement; load 10–15): for `text-n16` the native kernel is 0.42 ms of a 4.0 ms
process and the Rust kernel 0.01 ms of a 1.5 ms process, so the measured-kernel ratio (53x) is far above the
full-process ratio (2.7x) — at tiny sizes both processes are almost entirely start-up. The derived figure (0.59 ms /
0.00 ms) sits beside the measured one for comparison.

## Not fixed and why

### Finding 1 — the 1 MiB `--input-file` boundary (owner decision; root cause traced; trial run)

**Root cause.** Neither engine decides an input-file bound; both inherit one. The native CLI reads `--input-file`
through `read()` (`cli.rs`), the reader that bounds host *configuration* files (capabilities, foreign registry, child
grants, fault config, receipts) at 1 MiB — hence the message "Host file exceeds 1 MiB". The reference CLI reads it
through `read_source` (`__main__.py:17-21`), the *source-file* reader with `MAX_SOURCE_BYTES` — hence the wrong message
"Source exceeds 1 MiB" for an input file. `SPEC.md` bounds source (1 MiB), IR (2 MiB) and a single text literal
(1 MiB); neither it nor `ops/decisions/native-input-boundaries.md` names an input-file bound, and no test pins one
(`grep` over `tests/` for "exceeds 1 MiB" / `1048577` finds only the source-size and LSP-document checks).

**Why not changed here.** Moving it changes what both engines accept — a coordinated host-boundary change of the kind
the project's record leaves to the owner (compare the `store_meta.semantics` decision in REMEMBRANCE) — and it
interacts with the durable runtime, whose intent identity embeds the whole run input: at the current bound that is
already 486 MB of a 495 MB store at 1000 events; a 7 MB input would put 7 MB in every intent row. The validator, the
lane's own receipt and the task description all name it an owner decision; amending the frozen protocol's sizes is
equally not mine. Fixing only the reference's misleading message would touch `__main__.py`, which another lane is
editing.

**Scratch trial (not product, not protocol evidence; `probes/trial_100k.py`, `logs/trial-*.log`).** A copy of
`language/` under `/private/tmp/benchmarks_repair_1/trial/` with the `--input-file` bound alone raised to 64 MiB
(native: a separate `read_limited`, configuration files still 1 MiB; reference: a `read_input_file` distinct from
`read_source`), compiled with its own fresh Cargo target (not the shared cache). Observed, load 10–15:

| case | trial native (golden-equal, exit 0) | 5 paired runs, `wait4` CPU p50 (min–max), RSS p50 | rust p50 | ratio of p50s |
|---|---|---|---|---|
| ints-n100000 | first run: 0.133 s CPU, 25.1 MiB; in-process startup 9.4 ms, kernel 0.122 s CPU / 0.130 s wall | 0.0918 s (0.083–0.126), 24.4 MiB | 0.0049 s, 8.3 MiB | 18.6x |
| lists-n100000 | 0.309 s CPU, 34.6 MiB; kernel 0.293 s / 0.380 s wall | 0.191 s (0.185–0.257), 32.6 MiB | 0.0050 s, 8.4 MiB | 38.3x |
| text-n100000 | 2.994 s CPU, 64.3 MiB; kernel 2.943 s / 3.677 s wall | 2.888 s (2.79–3.85), 62.4 MiB | 0.0548 s, 36.0 MiB | 52.7x |

Also in the trial: a 1 048 576-byte file completes; the validator's 1 048 577-byte probe file passes the size check and
is then refused as invalid JSON (`E_INPUT`; the probe's trimming left it malformed, so it shows the limit moved, not a
value); a 69 206 030-byte file → `E_LIMIT "Host input file exceeds 64 MiB"`; a 1 048 583-byte capabilities file is still
refused `E_LIMIT "Host file exceeds 1 MiB"` (configuration bound unchanged); the trial reference interpreter completes
`ints-n100000` golden-equal in 3.1 s CPU / 37 MiB. Everything is far inside the 60 s timeout and 512 MiB budget. The
three ratios continue the growth already visible from 1k to 10k (ints 2.5→6.4→~19, lists 3.5→13→~38, text 14→39→~53).
64 MiB is an arbitrary trial value; the owner's options remain: raise the input bound (and decide what the durable
identity embeds), add chunked input, or amend the protocol's sizes.

## Files Changed

Product (one file): `language/primordial/native_src/src/cli.rs` (+40/−2: `Timing`, `process_cpu_seconds`,
`--timing` option; no semantics, no new diagnostic). Rebuilt runtime `runtime_sources_sha256`
`1c21b5f51caeb291…`; workload binaries now `ints af81fa95…`, `lists 3ea895c0…`, `text b71e7eba…`, `durable 723bf74b…`.

Lane files (benchmarks lane, mine to repair): `language/benchmarks/run.py`, `language/benchmarks/report.py`,
`language/benchmarks/baseline/src/common.rs`, `language/benchmarks/baseline/src/bin/{ints,lists,text,durable}.rs`,
`language/benchmarks/baseline/Cargo.toml` (`libc`), `language/benchmarks/baseline/Cargo.lock` (one line),
`language/tests/test_benchmarks.py` (19 → 25 tests), `language/design/benchmarks.md` (appended "Repair 1").
Baseline binaries now `bench-ints d16181f3…`, `bench-lists b5b92ee2…`, `bench-text ea14c96a…`, `bench-durable f9f52c30…`
(identical from my fresh target dir and the tiny run's separate target dir).

New: `language/reports/benchmarks_repair_1.md` (this), `language/reports/benchmarks_repair_1/` (`logs/`, `probes/`,
`tiny-run/`, `baseline-Cargo.lock.before-repair`).

Not touched: `benchmarks/report.md`, `benchmarks/report.json`, `reports/benchmarks_r1*`, `benchmarks/workloads/*`,
`benchmarks/goldens.py`, the validator's directory, any other lane's file, `__main__.py`.

## Verification

| Check | Command | Observed |
|---|---|---|
| Lane unit tests | `python3.11 -m unittest tests.test_benchmarks` | **25 passed**, 1.2 s |
| Baseline build | `cargo build --release --offline` (lock update: `+ "libc",`), then `cargo clean -p …; cargo build --release --offline --locked -v` into `/private/tmp/benchmarks_repair_1/baseline-target` | Finished, no warnings; rustc lines `--edition=2021 -C opt-level=3 -C embed-bitcode=no …` (`logs/baseline-build.log`) |
| Baselines vs all 30 run-1 goldens, strict typing, `--timing`, stdout unchanged without it | `python3.11 -I probes/verify_baselines.py …` (`logs/verify-baselines.log`) | **30/30 OK**, 26 timing lines (the 4 error-golden cases print none, exit 1 as the goldens say) |
| Native runtime rebuild + 4 workloads | `primordial compile … --json` (shared cache) | 4× `compiled`, runtime `1c21b5f5…` (`logs/native-compile.log`) |
| Native `--timing` behaviour | file-redirected probes on `ints` | overflow + `--timing`: stdout 389 B, **stderr 0 B**, exit 1; no `--timing`: stderr 0 B; with `--timing`: stdout byte-identical, one stderr line; `--inputs` still works; duplicate `--timing` → `E_ARGUMENT` |
| Clocks | `probes/clocks.py`, `probes/wait4_vs_clock.py` | rusage vs `CLOCK_PROCESS_CPUTIME_ID` ratio 1.000; child `wait4` 0.041837 s vs in-process 0.041799 s |
| Native tests touching `cli.rs` | `python3.11 -m unittest tests.test_native_execution tests.test_native_build tests.test_native_applications tests.test_native_durable` | **32 passed**, 249 s (`logs/native-tests.log`) |
| Reproducibility (runtime source changed) | `python3.11 -m unittest tests.test_reproducibility` | **6 passed**, 95.8 s (`logs/reproducibility-tests.log`) |
| Tiny end-to-end | `python3.11 benchmarks/run.py --out reports/benchmarks_repair_1/tiny-run --scratch /private/tmp/benchmarks_repair_1/scratch --sizes tiny --pairs 2 --warmups 1 --roots 2` | exit 0; 26 cases, **26 valid**, identity agree 3/3 ×4; 146 runs, 124 ok candidate runs of which 116 carry a timing line and the 8 without are the error-golden overflow runs; schema `…report-2`; measured/derived kernel columns and kernel geomeans present; no home paths |
| Trial (scratch copy, not product) | `probes/trial_100k.py` from `/private/tmp/benchmarks_repair_1/trial/language` | table above; `logs/trial-100k.log`, `logs/trial-compile.log` |

**Not done:** the full protocol run under the repaired harness (so `benchmarks/report.md`/`report.json` remain run-1's,
schema 1, derived kernel only); the whole test suite (integrator); any independent validation of this repair; any
product change to the input boundary; `--timing` for the reference interpreter; any profiling. Reported timings here
came from a machine at load 3–15 and are not protocol measurements.

## Shared record snippets

### For `language/VALIDATION.md`

```
## 2026-10-27 — Repair of bench_scrutiny_r1 findings (benchmarks_repair_1, Claude)

Receipt: `reports/benchmarks_repair_1.md`. Findings 2–4 fixed at root cause; finding 1 (1 MiB input boundary)
traced to inherited reader limits in both engines and left to the owner, with a scratch trial.

| Check | Observed result |
|---|---|
| Harness golden comparison | now type-strict (`typed`/`strict_equal`); `true`≠`1`, `42.0`≠`42`; run-1 correctness unaffected |
| Rust `text` baseline | counters via `checked_add`, lengths via `i64::try_from`; source-discipline test; rebuilt binary equals all 30 goldens |
| Measured kernel | `--timing` (opt-in, stderr-only) in the native CLI and the baselines: CLOCK_PROCESS_CPUTIME_ID + monotonic wall around typed decoding→result; harness/report carry measured kernel CPU/wall, paired ratios and kernel geomeans; derived figure kept, labelled |
| `tests/test_benchmarks.py` | 25 passed |
| `test_native_execution/build/applications/durable` after the `cli.rs` change | 32 passed, 249 s |
| `test_reproducibility.py` | 6 passed, 95.8 s |
| Tiny end-to-end run | 26/26 valid, identity agree, every completed candidate run reports a timing line |
| Trial, copy of `language/`, `--input-file` bound 64 MiB | 100k cases complete golden-equal: native CPU p50 0.092 / 0.191 / 2.89 s (ints/lists/text), RSS ≤ 64 MiB, ratios ~19x / 38x / 53x; not product, not protocol evidence |

Limits: no full protocol run under the repaired harness yet (published report is still run-1, schema 1); the boundary
decision is open; reference CLI has no `--timing`; machine loaded 3–15.
```

### For `language/REMEMBRANCE.md`

```
### 2026-10-27 — The benchmark learns to time itself

The validator's small findings were real and cheap: a comparator that thought `true` was `1`, a text baseline
counting with wrapping adds, and a "kernel" figure that was a subtraction. The comparator is strict now, the counters
are checked, and both candidates can report their own kernel time on stderr when the host asks (`--timing`), so the
protocol's "measured-kernel" column is finally measured; the subtraction stays beside it, labelled. The big finding
stays open on purpose. Both engines refuse an input file over a mebibyte because they borrowed a limit meant for
source and configuration files, not because anyone decided inputs should stop there — and yet moving it is a
three-engine decision with a durable-store cost attached, so it is the owner's. A trial in a scratch copy shows what
the decision buys: the 100k cases complete in under three seconds, 19 to 53 times the baseline's CPU.
```

### For `BUGS_AND_ITERATIONS.md`

```
- benchmarks_repair_1: fixed run.py `==` comparator (type-strict), text.rs unchecked `+=` (checked_add),
  derived-only kernel (opt-in `--timing` in native CLI and baselines; measured kernel CPU/wall in report, schema 2).
  1 MiB `--input-file` bound unchanged (inherited from source/config readers; owner decision); scratch trial at
  64 MiB: 100k cases complete, ~19x/38x/53x. Full protocol rerun under the repaired harness still to do.
```
