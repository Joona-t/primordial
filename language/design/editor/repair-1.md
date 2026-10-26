# Editor isolation repair1 — research and plan (before implementation)

Finding L1 is confirmed by editor_scrutiny_r1 admission-missing/admission-directory
raw JSON-RPC frames and lifecycle-delete/lifecycle-directory mutation sessions.
Surface r1 tested rejection in isolation and missed collateral state mutation.
The strict loader is correct: it validates every supplied overlay. The server must
not supply unavailable/unusable global document state to every unrelated root.

Design: validate existing regular-file path, root/alias identity, text scalar
encoding and size before admitting a new document. Syntax/type errors are valid
editor state and remain admitted. On each refresh build a snapshot of eligible
open-file overlays and per-document path errors. An invalidated open file remains
open with its own E_IMPORT diagnostic, but is excluded from eligible overlays.
Valid entry roots are checked against eligible overlays under their own effective
host root; the original loader still verifies real imports and all authority rules.
Actual dependants on a removed/non-file module fail through the unchanged loader.
Restoring the file makes its retained unsaved buffer eligible again at refresh;
closing it clears its state and dependants use disk as before. Close must work even
if the original URI no longer resolves to an authorized file. No filesystem watch
is added: open/change/close remain refresh triggers.

This changes neither source semantics nor Diagnostic/schema/CLI/core loader behavior.
A source-size or invalid-scalar didOpen/didChange fails before mutation/version
advance. Invalid path aliases are handled per document, never as a global failure.
Boundaries remain existing-file-only and host-rooted; no invalid import is suppressed.

Tests planned: exact original admission frames with fresh URI substitution; actual
interactive stdio deletion/directory transformations after acknowledged hover;
unrelated valid documents retain empty diagnostics and I64 hover, actual importers
lose help and show errors, invalid own file gets error, close and restored overlays
recover correctly. Repeat admission with oversize/invalid Unicode source and reject
updates atomically. Preserve before/after raw frames, full135+new,122legacy,3.11 editor
checks and old failure evidence. Only lsp.py/scoped tests/design/report are owned.
