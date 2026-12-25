# VAL-D-CONTRACTS: Bound contracts and refinements

Surface: CLI.
Needs: VAL-D-PURE.
Behavior: Separate approved contract manifest binds specification/program hashes; refinement checks and optional finite/terminating function proof obligations run; contract edits invalidate approval.
Evidence: Approve/check workflow with wrong implementation, changed contract, wrong source hash and boundary predicates rejected; one successful proof-backed example.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.

Approval is a separately host-controlled artifact/authority, inaccessible to implementation-only edits. Include a proof obligation from a roadmap application and demonstrate changed spec cannot self-approve. Host with access to approval material remains trusted.
