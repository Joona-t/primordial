# VAL-C-IR-VALIDATION: Expanded representation validation

Surface: CLI/artifact.
Needs: VAL-B-SEMANTICS.
Behavior: General executable representation is independently checked before execution/code generation; source type annotations are not trusted evidence. Publish TCB including compiler, checker, host and proof correspondence boundaries.
Evidence: Valid/malformed representation corpus exercises wrong operand types, invalid functions/control flow/fields/effects and source maps; independent checker executed. Native compiler is also trusted unless correspondence is proven.
Fail: Missing required evidence or undisclosed scope reduction is not a pass.
