# VAL-C-PARITY: Reference/native semantic parity

Surface: CLI/binary.
Needs: VAL-C-NATIVE.
Behavior: All supported general constructs and effect/evidence boundaries preserve semantics across reference/native paths; v0.1 compatibility remains explicit.
Evidence: Shared conformance with independent expected outputs/errors covering overflow, Unicode, list bounds, nested matches, generics, modules and recovery; native durable effects not replaced with unchecked operations.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.

Oracle: versioned semantics and ops/surface-catalog.md. Include native dynamic effects, recovery, scoped admission and uncertain replay; Python-only effect execution cannot pass the native gate.
