# VAL-F-DIAGNOSTICS: Stable diagnostic API

Surface: CLI/LSP.
Needs: VAL-B-SEMANTICS.
Behavior: Documented codes/schema/version and source spans are stable across supported syntax/type/effect/runtime errors, structured CLI and LSP views map coherently.
Evidence: Independent malformed/Unicode source, type/authority/runtime fixtures; field/code assertions and CLI/LSP correspondence.
Fail: Missing required evidence or undisclosed scope reduction is not a pass.
