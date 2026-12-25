# VAL-E-SCOPES: Resource-scoped capabilities

Surface: library/process.
Needs: VAL-E-COMPAT.
Behavior: Host scopes constrain resources and child delegation; path traversal/symlink escape and scope widening reject before effect.
Evidence: Resource adversarial fixtures and child/parent grant tests; repeated checks on resume.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.

Admission is exercised through reference-executed Primordial applications and on resume. Native preservation of the same host authority boundary is separately mandatory under VAL-C-PARITY; it is not a prerequisite for this reference-runtime target. No native capability or pass is inferred here.
