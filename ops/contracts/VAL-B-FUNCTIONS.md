# VAL-B-FUNCTIONS: Typed functions and I64 semantics

Surface: CLI.
Needs: none.
Behavior: Explicit typed functions with lexical immutable scopes, checked signed 64-bit arithmetic and defined evaluation order execute variable runtime inputs; wrong arity/type/unbound names fail before running.
Evidence: Independent success/error fixtures for limits, overflow, negative division/remainder, short circuit and recursion budget; CLI outputs/exit codes.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.

Oracle: VAL-B-SEMANTICS and ops/surface-catalog.md; independently computed fixtures supplement implementation agreement.
