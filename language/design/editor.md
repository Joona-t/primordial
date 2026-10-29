# Canonical formatting, diagnostics and editor protocol

Research/plan: [research](editor/research.md), [plan](editor/plan.md).
No syntax, typing, evaluation, effect authority or durable identity rules change.
Formatting changes exact source bytes and consequently the existing closure hash;
formatted code cannot resume a run bound to old bytes.

`primordial fmt FILE [--root ROOT]` writes canonical source to stdout. `--check`
returns 1 with E_FORMAT if changes are required; `--write` replaces only that file
once validation succeeds. `--json` emits formatted source and change status instead
of raw source. Invalid source is rejected by the actual checker before writing.
Indentation is two spaces (changed 2026-10-27, `reports/simplicity_repair_1.md`: the
documented and shipped layout became the canonical one). Blocks are multi-line (`{`
ends the opening line, `}` starts its own, `} else {`); a `match` body holds one arm
per line; record/union declarations and record literals stay on one line with spaces
inside the braces; generic brackets, calls, indexing and unary `-`/`!` are tight, and so
is a bracket after a unary operator or another opening bracket (`-(x + 1)`, `[[1], [2]]`,
`f([1])`; `reports/simplicity_repair_2.md`);
binary operators, `->`, `=>`, `=` and the right side of `:` are spaced; one blank line
separates top-level declarations and no other blank line is kept. Bracket roles
(generic `<`/`>`, the kind of each `{`) come from the parser's layout record, not from
a token heuristic. Comments become their own indented lines at the same token
boundary, retain exact comment text, and end with LF. Input indentation and other
blank lines are not retained. Strings retain exact lexemes.

`primordial lsp [--root ROOT]` serves JSON-RPC over stdin/stdout. Content-Length is
UTF-8 byte length. Limits: 8 MiB message, 8 KiB headers, existing 1 MiB source and
8 MiB/128 module closure. Server supports initialize/initialized, didOpen/didChange/
didClose, hover, completion, definition, document formatting, shutdown/exit.
Changes can be full or ranged UTF-16 edits; versions must increase. Files resolve
under the host root (CLI --root or initialize rootUri). No source execution occurs.
Unsupported requests get -32601; malformed JSON gets -32700; malformed request or
parameters get -32600/-32602. Broken/truncated framing yields an error then exit1
because stream synchronization is no longer safe. Exit without shutdown returns1.
Invalid notifications log through window/logMessage, not an illegal response.

Diagnostic schema `primordial-diagnostic-1` retains code/message/line/column and adds
severity="error", module (nullable), source (nullable URI/path), and span (nullable).
line/column are one-based Unicode scalar positions, zero means unavailable. span
has start/end {line,column,offset}, half-open, offset counts Unicode scalars; a
zero-width EOF span is valid. Runtime/host errors without source positions have
span=null. LSP range uses zero-based UTF-16 and data contains the same diagnostic
payload. Locationless diagnostics anchor at 0:0 only in LSP; data preserves null.
Codes are stable identifiers; message prose can improve. New codes are additive.
Syntax/type/effect/runtime categories and current code registry are listed in
editor/diagnostic-codes.json. No numerical LSP code replaces the language code.

Hover reports inferred types or checked declaration signatures only when the
whole module closure checks. Completion offers declared symbols and intrinsics;
definition navigation resolves function/type declarations and local lexical names
where represented. No speculative inference, rename, reference search or semantic
tokens are advertised. Legacy source gets diagnostics/formatting; typed AST help
is supplied for general modules. Diagnostics report the checker's first failure.

## Overlay loading and integration

`general.load(path, root=None, intrinsics=None, source_overrides=None)` accepts a
mapping from paths to text. Each key resolves strictly to an existing regular file
inside the host root; escaping/symlink-escaping/missing paths and two keys resolving
to one file are rejected with E_IMPORT. Overlays do not create files or authorize
imports. Source size, closure size, cycles and logical module identity checks remain
identical to disk loading. Unsaved changes are supported for existing files; save a
new file before opening it in this bounded server. Duplicate open URI aliases are
rejected. Close drops the overlay and dependants recheck against disk.

`--foreign-registry FILE` is shared by check/run/compile/fmt/lsp. Formatting and
editor analysis read only the declared signatures; they never invoke foreign
transports. Unknown foreign functions require an explicit host registry, never
source-selected authority. Registry implementation and transport validation belong
to the separate interop task.

The source span is the diagnostic's anchor token, not a claim that the entire
expression range has been inferred. Whole-module closure checking is required for
typed hover/completion/navigation. Imported failures are published on an open
import's original URI; for a closed import the entry receives an anchored 0:0
message with the imported source and true span retained in diagnostic data.

## Open-document isolation (repair1)

Before didOpen changes shared state, its URI must resolve to an authorized existing
regular file and its source must satisfy UTF-8 scalar/1MiB admission bounds.
Rejection logs the invalid notification without occupying the URI/version or
refreshing/invalidating unrelated documents. Syntax and type errors remain ordinary
admitted editor buffers and produce checker diagnostics.

Each refresh classifies current open-file paths. A deleted/non-file/escaping path
gets its own E_IMPORT diagnostic and no typed help; its retained buffer is excluded
from other entries' eligible overlays. Actual importing programs still fail through
the unchanged strict loader. Eligible overlays are limited to each entry's effective
host root (workspace root, or entry parent when no workspace root was given).
Formatting uses that same eligible overlay selection.

An invalidated buffer remains open so restoration at the same path can re-enable
its unsaved content on the next refresh. Close always removes an admitted URI,
even after path invalidation, clears its diagnostic, and restores disk-backed
checking for dependants. Existing open/change/close messages trigger refresh; this
repair adds no filesystem watcher or atomic filesystem snapshot guarantee. See
[repair research/plan](editor/repair-1.md) and the retained before/after wire evidence
in language/reports/editor_repair_1/.
