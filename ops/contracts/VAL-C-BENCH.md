# VAL-C-BENCH: Comparable Rust benchmark

Surface: benchmark.
Needs: VAL-C-PARITY.
Behavior: Benchmark reports equivalent-work optimized Rust comparisons with correctness, startup, CPU/wall, memory and tail samples per workload, artifact identities and no weakened durability.
Evidence: Independent rerun of integer/list/text and durable-effect workloads; paired repeated trials, variance and full distributions. Threshold provisional until owner ratification.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.

Protocol: ops/evaluation-protocol.md is binding and frozen before trials. Each missing/incorrect case fails correctness; measurements cannot promote an incorrect artifact. Threshold remains provisional, no unsupported speed claim.
