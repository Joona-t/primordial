# Session probes before the harness run (benchmarks_r1, 2026-10-27)

Hand-run observations from this session, recorded here because they shaped the
harness. They are notes, not protocol measurements; the protocol evidence is
`run-1/`. Single runs, machine shared with other agents.

| Probe | Command (abbreviated) | Observed |
|---|---|---|
| Reference interpreter, 2-event durable chain | `primordial run benchmarks/workloads/durable.prm --store … --max-calls 3` | `Ok` with ids `sha256:bff05ed4…`, `sha256:ce8ff6d7…`; store: 4 artifacts, 10 events, 2 intents, 2 outbox rows; equal to `goldens.golden_durable` |
| Native binaries vs goldens (tiny) | `ints-bin`, `lists-bin`, `text-bin`, `durable-bin` with `--input-file` | all equal to goldens; `[MAX, 1]` → `E_OVERFLOW`, exit 1 |
| Rust baselines vs goldens (tiny) | `bench-*` with the same files | all equal; durable store facts identical to the Primordial store facts |
| Native `ints-bin`, 100 000 values (1.35 MB file) | `--input-file ints-100000.json --fuel 1000000000000` | `E_LIMIT "Host file exceeds 1 MiB"`, 0.00 s |
| Reference, same file | `primordial run … --input-file ints-100000.json` | `E_LIMIT "Source exceeds 1 MiB"` |
| Native `text-bin`, 1 000 records, default fuel | `--input-file text-1000.json` | `E_BUDGET "Evaluation fuel exhausted"` (hence `--fuel 1000000000000` in the harness) |
| Rust `bench-text`, 100 000 records (7.0 MB) | `--input-file text-100000.json` | correct summary, 0.04 s real, 37.8 MB RSS |
| Native `durable-bin`, 1 000 events | `--store d1000.sqlite --max-calls 1001 --fuel …` | correct ids; 15.14 s real, 11.78 s user, 2.72 s sys, 26.6 MB RSS; store 495 280 128 bytes; 2000 artifacts, 5000 events, 1000 intents, 1000 outbox |
| Rust `bench-durable`, 1 000 events | same flags | correct ids; 1.74 s real, 0.29 s user, 1.08 s sys, 9.5 MB RSS; store 3 899 392 bytes; same counts |
| Store composition, Primordial 1 000 events | `dbstat` | `g_intents` 487 436 288 bytes (1000 rows, identity embeds the full run inputs), `g_events` 2.3 MB, `artifacts` 1.3 MB, `g_runs.identity` 485 874 bytes |
| Compile, first time | `primordial compile benchmarks/workloads/ints.prm` | 13.8 s wall, 92 s user (shared target cache) |

First tiny harness attempt (`tiny-run-attempt1-killed.log`) was stopped by me after
compiles began because `report.py` had a `%`-format bug that the unit tests had just
exposed; fixed (`95%%`), tests green, second tiny run completed (`tiny-run/`).
