# VAL-F-FORMAT: Canonical formatter

Surface: CLI.
Needs: VAL-B-MODULES.
Behavior: Single canonical formatting is idempotent and preserves semantics/comments; malformed input yields checker diagnostics.
Evidence: Formatting corpus twice, check/evaluate before-after and errors; exact output fixtures.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.
