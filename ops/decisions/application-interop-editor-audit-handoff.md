# Current wave audit coordination

Core and runtime foundation gates passed independent r2 audits before this wave.
Applications, interop and editor are separate work owners; validate their actual
contracts and prerequisites independently after all three stop mutation.

Shared changes explicitly authorized for editor: additive Diagnostic.as_dict schema,
general.model.fail source metadata, optional checker.load source_overrides for LSP
unsaved buffers, central CLI dispatch. Preserve existing code/message fields,
resolved root/symlink/module limits and original calls without overrides. Rerun core
and runtime regression after these edits; check UTF16 versus Unicode scalar positions,
malformed framing, unsupported requests, overlays outside root and diagnostics cleared
after edits. Formatter preserves token semantics but changes exact source identity;
old durable journals must reject a formatted/changed source, not silently resume.

Interop owns scoped runtime dispatch/registry changes. Audit current authority on
fresh and replayed foreign calls, host-only registered endpoint identity, plain typed
input/results, forged opaque/provenance rejection, actual process/HTTP/MCP protocol,
intent and uncertain outcomes. Foreign failures after intent must not retry. Confirm
atomic shared call/output accounting is preserved; no reuse of old r2 evidence as
proof of modified code. No real provider calls needed for this wave.

Apps use no new syntax/intrinsics. Independently derive goldens rather than importing
production algorithms. Check version-before-data/recheck/CAS for service state;
same-run resume versus new request identity; crashes at committed receive/write/
publication; malformed jobs, evidence closure, duplication and backpressure.
Computed result/source pairing is not a claimed content DAG derivation edge.

Retain original failed evidence. Source receipt/test output is a claim to verify.
Native, proof, live and whole-language gates remain open after this wave.
