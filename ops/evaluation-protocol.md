# Frozen comparison protocol — revision 1

This is an engineering delivery and honest measurement gate. A performance win is
not presumed. Provisional roadmap thresholds cannot support a published Rust-parity
claim without owner ratification. No hypothesis-specific acceptance targets.

## Correctness before timing

Pin candidate source/lock/compiler/binary hashes and reference source hashes in each
receipt. Independently calculated golden cases from the surface catalog are primary;
Python reference/native/Rust agreement is supplemental. Every workload/input must
produce exact data/errors and identical effect/evidence counts. Missing, timed out,
wrong or unverifiable output fails that case and blocks metric promotion. No case
may be discarded from the report. Benchmarks/reference/held-out probes are protected
from optimization edits; implementation owners do not weaken them.

## CPU/native comparison

Four fixed workload families: checked integer accumulation over 1k/10k/100k supplied
integers; list filter/map/reduce of same lengths; Unicode text indexing/token counts
for 1k/10k/100k generated records; durable artifact-chain/outbox operations at
10/100/1000 events with equal hashes, source closure validation, scoped admission,
SQLite durability and receipt semantics. Deterministic generated inputs seed 26026;
include empty, negative, overflow/error cases outside timing. Rust baselines implement
identical algorithms and checked arithmetic, not unchecked faster semantics. Build
with pinned rustc, edition and -O; record all compiler flags and dependencies.

Two clean build roots verify candidate identity. Fresh process for each paired run;
alternate candidate/reference order, 3 warmups then 20 measured pairs per size.
Record startup-only empty-run cost separately; report full-process and measured-kernel
CPU/wall seconds, peak RSS bytes and p50/p95 per case, all samples, mean/variance and
95% paired bootstrap interval (1000 resamples, seed26026). Cache policy: warm OS cache,
fresh writable database per durable run, no claimed cold-cache control. Fixed input
files; 60s timeout/run and 512MiB target budget (report actual enforcement limitations).

Do not aggregate failed cases. Report geometric mean CPU ratios over valid compute
cases alongside each ratio. A >5% change with interval excluding1 is a provisional
meaningful difference; noisy cases are inconclusive. Roadmap target <=1.25x geometric
mean and no unexplained >2x per-case remains provisional. Measure model/network wait
separately, never as language speed. Profile before optimization; retain credible
alternatives and rejected hypotheses with evidence, not a compulsory invented win.

## Agent comparison

Predeclare four task families: indexer repair, durable worker restart, evidence
recovery after unavailable source, and capability-limited foreign call. For each,
one public training example and two independently authored held-out variants. A
validator authors held-out expected outcomes after feature freeze, keeps them away
from implementation optimization, and records their hashes before trials.

Use the same observed subscription model/version/settings for Primordial, competent
Python and Rust, identical input facts, permissions, persisted data and limits.
Two trials/task/language; cap each at 3 repair attempts, 180s model wall time and
16KiB response per invocation. Do not claim token equality if provider does not
report tokens; missing required usage evidence remains a gate, not invented data.
No paid API fallback. Tool calls run through the same controlled local harness.

Per case record completion/correctness, repairs, prompt/output/reported tokens,
uncertainty handling, lost evidence, duplicate externally visible actions, wall/CPU
latency and peak RSS. Any incorrect external action, silent retry of uncertain work
or lost required evidence fails reliability. Benefit is disconfirmed for this corpus
if Primordial has no fewer reliability failures while costing more median repair
attempts or model tokens than both baselines. Equal outcomes do not establish
superiority. Report all failures, ties, uncertainty and trial variance. Small corpus
is a pilot, not a universal agent-productivity result.
