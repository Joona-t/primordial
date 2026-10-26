# VAL-F-LOCK: Package identity and lockfiles

Surface: CLI/artifact.
Needs: VAL-B-MODULES.
Behavior: Dependencies have exact content identities/lockfile and reproducible resolution; mismatch or path escape rejects before execution.
Evidence: Temporary dependency package, lock creation/reuse, edited/missing/colliding dependency rejection.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.
