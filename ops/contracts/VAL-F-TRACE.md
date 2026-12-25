# VAL-F-TRACE: Trace/debug inspection

Surface: CLI.
Needs: VAL-E-REPLAY.
Behavior: Users inspect calls, source locations, artifacts/effects and paused/uncertain state without replaying effects or exposing unrelated secrets.
Evidence: Debug/trace commands over success/error/pause/uncertain runs, read-only DB check and source mapping.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.
