# Quiet-host republish r3 — after detached calls on the compiled engine, 2026-11-05

Verdict: **published last, from a quiet window, 30/30 valid, on attempt 2 of r3.** Self-run, not
independently validated. Owner-authorised ("Yes, run them", 2026-11-05 afternoon). The republish
clears the pending-republish declaration that had pinned the stale tree since the night's
`native_src` edits (typed calls, review-pass fixes, detached calls, the relative-store fix).

## Attempts

| Attempt | Result | Cause |
|---|---|---|
| 1 (2026-11-04, night, `attempt-1-aborted/`) | aborted at `durable-n100` by the owner | started on a loaded host (desktop app open); the owner rejected a loaded publish |
| 2 (`attempt-2/`) | **30/30 valid, published 15:04:08Z** | `quiet_publish.sh` found four consecutive 30 s samples under 1.5 (1.47–1.48) at 14:56Z, right after the suites finished; the conformance gate (`test_typed_conformance`, both engines) passed before the copy |

Load (one-minute average, `attempt-2/load-during.txt`): 1.48 at the start; 4.35 and 5.21 during
the run's own builds; 2.1–2.9 through the timed phase (14:58–15:03Z) and 1.8–1.9 at the end. The
benchmark itself contributes about one; the rest is the desktop app. r2's timed phase ran at
1.7–1.9.

## Numbers

| Aggregate | r3 (this publish) | r2 (2026-11-04, quiet) |
|---|---|---|
| Compute geomean CPU ratio | **4.137x [4.118, 4.154]** | 4.111x [4.076, 4.144] |
| Measured-kernel ratio | 23.50x [23.23, 23.82] | 23.66x [23.38, 23.95] |
| Durable geomean | 2.225x [2.206, 2.244] | 2.256x [2.239, 2.274] |

Compute and kernel intervals overlap r2's. Durable moved 1.4 % in the binary's favour
(`durable-n1000` 8.577 s mean against 8.996 s); the night's edits touch no timed path except the
reserve query and, with the option off, the one `detached` flag test per call, so this is within
what load moved the same aggregate between r1 and r2. VAL-C-BENCH: **FAIL** against the parked
1.25x, as before.

Command: `language/benchmarks/quiet_publish.sh reports/quiet_bench_r3/attempt-2 720` (run.py with
`--fresh-root-targets --publish benchmarks`). Evidence: `attempt-2/protocol-run/` (inputs, locks,
goldens, samples, compile receipts, harness log, report), the three load files, `run.log`.
Identity: `tests/test_benchmark_identity.py` passes on the published tree with the declaration gone.
