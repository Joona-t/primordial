# VAL-X-EVAL: Agent comparison and held-out correctness

Surface: benchmark.
Needs: VAL-B-APP-INDEXER, VAL-B-APP-SERVICE, VAL-B-APP-WORKER, VAL-E-LIVE, VAL-C-BENCH.
Behavior: Reference/native implementations and competent Python/Rust baselines use identical tasks/model/budgets/permissions/storage; record correctness, repairs/tokens, recovery, duplicate actions, latency/memory with held-out cases.
Evidence: Preregistered evaluation protocol and independently authored held-out probes; full per-case reports and failures, no model-backed claims from stubs.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.

Use ops/evaluation-protocol.md: predeclared held-out design, missing outputs fail, reliability disconfirmation, lost evidence and uncertainty scores, model/permissions/storage/budget equality. Report all task outcomes and no unsupported agent-benefit claim.
