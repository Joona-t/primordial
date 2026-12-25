# VAL-B-GENERICS: Lists and first-order generics

Surface: CLI.
Needs: VAL-B-FUNCTIONS.
Behavior: Homogeneous lists, annotated empty lists, generic substitution and multiple instantiations work with no implicit casts.
Evidence: List/record nested generic cases, empty/mixed lists, wrong type args and bounds errors.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.
