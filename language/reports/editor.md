# Summary

Implemented VAL-F-FORMAT, VAL-F-LSP and VAL-F-DIAGNOSTICS through actual CLI and
stdio surfaces. Self-verification passes; independent contract validation remains
the next gate. No full-roadmap, native-performance or formal-proof claim is made.

# Implemented

- Canonical `fmt FILE [--root ROOT] [--check|--write] [--json]`, using the production
  parser/checker before and after; token/comment sequence equality, exact strings,
  atomic write, deterministic whitespace and preserved comment ordering/text.
- Framed JSON-RPC stdio `lsp [--root ROOT]`, lifecycle, open/change/close diagnostic
  refresh, full/incremental document synchronization, UTF-16 conversions, inferred
  hover, declaration/local navigation, declaration/intrinsic completion, formatting,
  protocol errors and shutdown/exit. Parser/typechecker run against in-memory
  overlays using the existing rooted loader. No source code/effects are executed.
- `primordial-diagnostic-1`: original code/message/line/column retained; additive
  severity/module/source/half-open scalar span. CLI includes source context; LSP
  maps the same payload to UTF-16 and preserves it in data. Locationless host
  errors retain span=null, with only the LSP rendering anchored at0:0.
- Shared `--foreign-registry` hooks coordinated with runtime_worker for check/run/
  compile/fmt/lsp. Foreign declarations do not invoke transports during analysis.
- Documented existing-file-only overlays, root/symlink/identity checks, diagnostic
  registry, format identity impact and all editor limits.

# Left Undone

No assigned required operation is knowingly unimplemented. Independent audits are
pending. Typed help requires a checked general module closure; legacy files receive
formatting/diagnostics. The server reports the checker's first error, supports local
file URIs and existing files, and rejects invalid UTF-16 ranges. Rename/reference
search/semantic tokens are not advertised. Source spans identify diagnostic anchor
tokens, not complete expression extents. Formatted bytes change the existing
closure hash and cannot resume a run pinned to pre-format bytes.

# Files Changed

Owned product: language/primordial/{formatter,diagnostics,lsp,editor_cli}.py;
language/primordial/__main__.py integration; language/tests/test_editor.py.
Approved shared edits: frontend.Diagnostic.as_dict delegates the additive serializer;
general/model.py fail retains token offset; general/checker.py load supports checked
source_overrides and attaches source context to parse/type failures.
Design: language/design/editor.md and editor/{research,plan,diagnostic-codes}.json/md.
Evidence: language/reports/editor/; this receipt. Other concurrent working-tree
changes belong to their owners; no changes were reverted and no commit was made.

# Verification

- `python3 -m unittest discover -s language/tests -v`: 127 methods passed on Python
  3.15.0, no skips, including actual Rust checker/interop processes and local HTTP
  fixtures. Required normal sandbox escalation solely for loopback socket bind;
  retained log: editor/language-suite-loopback.log.
- Initial restricted rerun:127 methods, four HTTP fixture startup errors caused by
  denied127.0.0.1 bind; retained editor/language-suite-final.log. A direct socket bind
  reproduced PermissionError. No assertions were disabled to pass the suite.
- `python3.11 -m unittest discover -s language/tests -p 'test_editor*.py' -v`:
  12 editor methods passed on3.11.15; editor/editor-python311.log.
- `python3 -m unittest discover -s language/tests -p 'test_editor*.py' -v`:
  12 editor methods passed; editor/editor-suite.log.
- `PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q`:
  122 passed, expected deprecation warnings; editor/legacy-suite.log.
- `python3 language/reports/editor/evidence.py`: actual framed LSP subprocess exit0,
  no stderr; six fmt/check/run CLI cases with expected exits [0,1,0,0,0,0]; source
  result2 before/after. Raw input/output retained as lsp-input.txt/lsp-output.txt,
  parsed lsp-replies.json and surface-results.json.
- Same evidence script checks96 comment-boundary variants of records, generics,
  comparisons and conditionals: idempotent twice, original result2 preserved.
  comment-boundary-corpus.json. Unit corpus also covers negative arithmetic, list/
  Outcome matches, Unicode string escapes, generic >= splitting and legacy source.
- All five existing example sources exercised: two valid format idempotently, three
  intentional rejection fixtures retain E_TYPE/E_EFFECT_MISSING/E_CONSUMED.
  editor/format-example-corpus.json.
- Independent new assertions cover syntax EOF, invalid UTF8, Unicode type spans,
  runtime overflow/division, effect/authority rejection, CLI/LSP field agreement,
  opened imported-buffer changes and close-to-disk restoration, surrogate split
  edits, malformed framing/JSON, method/lifecycle errors, missing/escaping/symlink
  overlay paths, directory overlays and colliding path aliases.
- `git diff --check`: pass (editor/diff-check.log). No credentials, state databases
  or generated native binaries added by this task. No paid APIs/publication.

# Guidance Suggestions

Run independent F-format/LSP/diagnostic contract audits and rerun shared core/runtime
regressions after remaining parallel changes. Integrator should add a brief README
entry for `fmt` and `lsp --root`, link design/editor.md, and update VALIDATION and
REMEMBRANCE with actual results above. Preserve the restricted-suite failure and
URI alias repair in the root iteration log; details are in editor/iterations.md.
Do not claim source hash stability after formatting or duplicate native execution
claims from the Rust checker. The full mission remains open under the parent.
