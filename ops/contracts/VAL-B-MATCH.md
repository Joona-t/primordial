# VAL-B-MATCH: Exhaustive pattern matching

Surface: CLI.
Needs: VAL-B-DATA.
Behavior: Every union/list case is handled; duplicate/unreachable/missing arms and incompatible result types are rejected.
Evidence: Parameterized nested generic matches and per-error diagnostics before effects.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.

Explicit Outcome success and failure paths are exercised; implicit unwrap or unchecked success use is rejected.
