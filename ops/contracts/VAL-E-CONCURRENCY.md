# VAL-E-CONCURRENCY: Structured lifetime and budgets

Surface: library/process.
Needs: VAL-E-SCOPES.
Behavior: Children belong to a task lifetime; cancellation/deadline/output/call budgets propagate and prevent orphan effects.
Evidence: Concurrent/failing/cancelled child workflows with observable process cleanup and rejected over-budget effects.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.

Structured children, cancellation and budgets must be reachable from a Primordial task and tested there; Python-only demos fail.
