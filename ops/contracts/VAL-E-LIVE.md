# VAL-E-LIVE: Live agent recovery evidence

Surface: CLI/process.
Needs: VAL-E-PROVIDER, VAL-E-REPLAY.
Behavior: One real authorized local-subscription provider workflow records provider output and evidence, handles forced interruption, resumes with bounded authority; mocks are not counted as live.
Evidence: Synthetic input only, actual local CLI stdout/receipt redacted appropriately, recorded crash/resume and reference recovery; unavailable auth fails this assertion.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.
