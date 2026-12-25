# Editor research, 2026-10-26

Targets VAL-F-FORMAT/LSP/DIAGNOSTICS require actual CLI/protocol evidence. Existing
lexers and Checker are the semantic authorities; the general AST records scalar
line/column and byte-independent offsets, with inferred expression types. Existing
Diagnostic lacks end spans; no-location runtime failures use line/column zero.

LSP 3.17 primary specification consulted:
https://microsoft.github.io/language-server-protocol/specifications/lsp/3.17/specification/
The transport uses UTF-8 JSON with byte Content-Length; positions default to UTF-16.
Position conversion must count supplementary Unicode characters as two code units.
Source strings must remain exact (including escapes) and comments retain ordering.
A lexical formatter can change whitespace without rewriting tokens, but must check
before and after and compare tokens, including the parser's >= generic delimiter case.
No evaluation or effects run during editor analysis. Imports remain host rooted.
