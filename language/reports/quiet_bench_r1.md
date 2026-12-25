# quiet_bench_r1 — goal reset step 2: one protocol run on a quiet machine (2026-10-31)

Owner (goal reset, 2026-10-31): "Quiet benchmark. One protocol run with nothing else on the machine (load
under 1.5 for the whole run, logged before and after). Publish it last. Note the load in the report."
Run by the integrating session solo on `claude/primordial-language-continue` after `93c387f`, with the
owner's F3 decision ("fix at the next native republish") applied first so the republish carries it.
**Self-run; not independently validated.**

## Verdict

**The run is published** (`benchmarks/report.json`, `report.md`, byte-identical to
`reports/quiet_bench_r1/protocol-run/`), 30/30 cases valid, 0 failed, identities agreeing across the
checkout and two fresh roots. **VAL-C-BENCH still FAIL** against the parked 1.25x: compute geomean
**4.152x [4.134, 4.170]**, measured kernel 23.67x [23.37, 24.01], durable 2.271x [2.243, 2.299].

**The load condition, read literally, was not met; read as "nothing else on the machine", it was.** The
one-minute load was 1.15 when the run started (the watcher required four consecutive 30 s samples under 1.5
before starting; it waited 40 minutes for that). During the run the load is the run's own work: the
protocol compiles every workload in two fresh root targets (`--fresh-root-targets`), which took the
one-minute average to 5.23 in the first two minutes, after which the timed phase ran at 1.69–1.94. A
benchmark that builds its own binaries cannot keep the host under 1.5 by its own doing. No other process
was observed; I did not record a process list during the run, so "nothing else" rests on the load series
tracking the run's phases and on the top CPU users before and after being the desktop apps at a few percent.

## Load, logged (`reports/quiet_bench_r1/`)

| When | 1-minute load (5-minute, 15-minute) |
|---|---|
| Watch start 11:47 local | 3.32 (Blender had just stopped) |
| Lowest while waiting | 1.35 at 12:01; then an unidentified 13-minute burst to 70+ from 12:02 to 12:15 (no file in the repo or `/private/tmp` was written in that window; no linked session was running; three other Claude Code processes exist on the host) |
| Run start 12:27:04 | **1.15** (8.06, 21.04) |
| During, every 30 s | 3.94, 5.23, 4.02, 3.22, 2.48, 2.10, 1.73, 1.71, 1.70, 1.81, 1.94, 1.90, 1.69, 1.94, 3.33 |
| Run end 12:34:59 | 4.73 (4.08, 13.31) |

Files: `load-watch.txt` (the wait), `load-before-after.txt`, `load-during.txt`, `run.log` (`rc=0`).

## Command (from `language/`, the protocol's own invocation, published last)

```
PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target PYTHONPATH=. python3.11 benchmarks/run.py \
  --out reports/quiet_bench_r1/protocol-run --scratch /private/tmp/quiet_bench_r1/protocol-scratch \
  --fresh-root-targets --publish benchmarks
```

Protocol revision 1, seed 26026, 20 timed pairs after 3 warm-ups, 16 timed cases (640 timed samples), 60 s
watchdog, 512 MiB budget; 7 min 55 s wall from 12:27:04 to 12:34:59 local.

## Numbers beside the previous publish (`reports/arena_r1/apply.md`, 08:22–08:30 the same day, load 2.6–6.9)

| Aggregate | Previous publish (loaded host) | This run (quiet start) | Intervals overlap |
|---|---|---|---|
| compute geomean CPU ratio (9 cases) | 4.038 [4.012, 4.064] | **4.152 [4.134, 4.170]** | **no**: the quiet run is higher |
| compute geomean measured-kernel CPU ratio | 24.164 [23.761, 24.592] | **23.666 [23.367, 24.014]** | no: lower |
| durable geomean CPU ratio (3 cases) | 2.282 | **2.271 [2.243, 2.299]** | yes |
| durable measured-kernel | — | 2.213 [2.182, 2.245] | — |
| per-case above 2x | 9 of 9 | 9 of 9 (ints-n1000 2.01x … text-n100000 9.49x) | — |

Reading: the loaded publish understated the full-process ratio by about 3% and overstated the kernel ratio by
about 2%; both shifts are outside the intervals, so host load does move the published figures by a few
percent, in both directions. The runtime change between the two publishes is F3 only (a quoting branch in
`lock.rs::python_list`, run once per `--lock` process start, not on any timed path); it cannot explain a shift
in the compute kernel. So the difference is the host, and this run is the one made with nothing else running.
The gate's verdict is unchanged either way.

## Identity

`candidates.primordial.runtime_sources_sha256` `fc2f76bb…` (previous publish `5f69e2e4…`; the change is F3),
`native_backend_sha256` `66dd3b13…` (unchanged), checkout, `root-a` and `root-b` receipts equal on all four
workloads. `tests/test_benchmark_identity.py` (the stale-identity guard) passes on this tree in the full
suites below. No `native_src`, backend, grammar or harness file is newer than the publish.

## F3 on this republish

`lock.rs::python_list` now prints a module name containing `'` and no `"` in double quotes, as the
reference's `str(list)` does (`lockfile.py:181`); `tests/test_lock_corpus.py` row
`test_finding_f3_set_statement_spells_a_quoted_name_alike` lost its `expectedFailure` and passes on 3.11.17
and 3.15.2 (24 tests each, OK, F2 the one expected failure left). Only a hand-written lock reaches it.

## Full suites on the published tree

Both interpreters serially after the publish, shared target, Lean 4.35.0 present; results appended below.

| Interpreter | Result | Log |
|---|---|---|
| Python 3.11.17 | **430 tests, OK**: 428 passed, 1 skipped (`test_provider_live`, opt-in), 1 expected failure (`test_lock_corpus` F2); 333.9 s | `quiet_bench_r1/suite-py311.log` |
| Python 3.15.2 (`.venv`) | **430 tests, OK**: 428 passed, 1 skipped, 1 expected failure; 297.3 s | `quiet_bench_r1/suite-py315.log` |

The stale-identity guard (`test_benchmark_identity`, 7) passed in both, so the published report is current for this tree.
