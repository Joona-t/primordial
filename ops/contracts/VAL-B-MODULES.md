# VAL-B-MODULES: Closed and pinned modules

Surface: CLI.
Needs: none.
Behavior: Logical modules resolve under host package root with deterministic exports; missing/cyclic/escaping imports reject and imported edits invalidate replay/build identity.
Evidence: Temporary multi-module fixture including symlink escape and changed import on resume; exact content hashes.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.
