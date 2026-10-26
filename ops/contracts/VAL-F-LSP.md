# VAL-F-LSP: Real stdio language tooling

Surface: protocol.
Needs: VAL-F-FORMAT.
Behavior: LSP initialization/open/change/close diagnostics and source-position help use the actual parser/typechecker with correct framing and Unicode position handling.
Evidence: Raw JSON-RPC subprocess session with changed document errors cleared, source-span and malformed protocol tests.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.

Supported operations: initialize/initialized, textDocument/didOpen,didChange,didClose, hover, publishDiagnostics, shutdown/exit. Unsupported requests return protocol errors. UTF-16 client positions map to source spans; see surface catalog.
