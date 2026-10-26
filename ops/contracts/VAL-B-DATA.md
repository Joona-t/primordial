# VAL-B-DATA: Nominal records and tagged unions

Surface: CLI.
Needs: none.
Behavior: Records require exact fields/types; tagged unions validate payloads; projection rejects absent fields and wrong nominal types.
Evidence: Positive/nested records and unions plus missing/extra/duplicate field and constructor payload rejection.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.
