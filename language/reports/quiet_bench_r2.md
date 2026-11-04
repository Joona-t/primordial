# Quiet-host republish r2 — after the native retry port (C5), 2026-11-04

Verdict: **published last, from a quiet host, 30/30 valid, on attempt 2.** Self-run, not
independently validated. The republish follows the owner's rule that any `native_src` edit
re-stales the published benchmark and the publish happens last; the edit is the retry at
restart ported to the compiled engine (decision sheet C5; `tests/test_fault_windows_native.py`
now matches the reference on every semantics row).

## Attempts

| Attempt | Started (load) | Result | Cause |
|---|---|---|---|
| 1 | 17:25:21Z (1.25) | 29/30 valid: `durable-n1000` on the binary timed out at 60 s (`attempt-1/`) | the first port summed an `attempts` field by parsing every intent row on every reserve; an intent embeds the run identity with its inputs, 486 KB each for this workload, so the budget check was quadratic. The reference had the same cost. |
| 2 | 18:29:27Z (1.38) | **30/30 valid**, published 18:36:34Z | the budget is a row count again; each retry is one small marker row `<address>/retry/<n>`; `durable-n1000` 8.996 s mean on the binary (9.852 s in r1) |

Load (one-minute average, sampled every 30 s, `load-during.txt`): 1.38 at the start, 1.78 at
the end, never above 1.8 during the run, which is the first publish that held the owner's
"under 1.5 at the start, quiet throughout" reading for its whole length (r1 reached 5.23 during
its own builds; this run's fresh-root builds were warm-cached by attempt 1).

## Numbers

| Aggregate | r2 (this publish) | r1 (2026-10-31, quiet) |
|---|---|---|
| Compute geomean CPU ratio | **4.111x [4.076, 4.144]** | 4.152x [4.134, 4.170] |
| Measured-kernel ratio | 23.66x [23.38, 23.95] | 23.67x [23.37, 24.01] |
| Durable geomean | 2.256x [2.239, 2.274] | 2.271x [2.243, 2.299] |

Intervals overlap on kernel and durable; compute moved by 1 % in the binary's favour, within what
load alone moved it between the two r1 publishes. The retry port is not on a timed path except
the reserve query, which is the same `count(*)` as before. VAL-C-BENCH: **FAIL** against the parked
1.25x, as before.

Command: `benchmarks/run.py --out reports/quiet_bench_r2/protocol-run --scratch
/private/tmp/quiet_bench_r2/protocol-scratch --fresh-root-targets --publish benchmarks` under
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`, Python 3.11.17;
the watcher waited for four consecutive samples under 1.5 (`load-watch.txt`). Identities in
`benchmarks/report.json`; the identity guard (`tests/test_benchmark_identity.py`) passes on the
committed tree.
