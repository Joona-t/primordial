# VAL-E-REPLAY: Dynamic effect replay identity

Surface: CLI/data.
Needs: VAL-E-COMPAT.
Behavior: Repeated calls/branches use stable dynamic event identity and recorded observations; interrupted runs do not associate old receipts with new invocations.
Evidence: Repeated/branched effect workflow killed before/after intent/commit, input changes and replay yield exact expected receipt/action count.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.
