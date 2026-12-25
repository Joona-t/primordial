# VAL-D-PURE: Mechanized pure-core theorems

Surface: proof artifact.
Needs: VAL-B-FUNCTIONS.
Behavior: A pinned real proof assistant checks preservation/progress or equivalent typed evaluation safety for the specified pure core without sorry/admitted axioms.
Evidence: Execute checker; inspect theorem dependencies/axioms; publish exact model, theorem scope and source/compiler correspondence boundary.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.

Modeled constructs must be an explicitly mapped subset of VAL-B-SEMANTICS (variables/substitution, functions/application, literals and branching); publish excluded constructs. An unrelated calculus proof cannot pass.
