# Interop research, 2026-10-26

The existing general Intrinsic manifest permits host-registered statically checked
functions. DurableHost has repaired SQLite intent admission and replay authority;
interop must share those transactions, never create a second weaker journal.
Foreign results cannot be treated as host Artifact/Recovery/Receipt/Child handles.
The initial ABI deliberately supports Text/I64/Bool/Unit and recursively List and
Outcome, with strict shape and bounded JSON. Nominal records can be added under an
explicit schema version later; arbitrary host imports are outside source syntax.

MCP primary references inspected: https://modelcontextprotocol.io/specification/2025-03-26/basic/lifecycle
and https://modelcontextprotocol.io/specification/2025-03-26/server/tools .
The supported stdio subset must initialize, validate the negotiated version/tools
capability, send notifications/initialized, then tools/call. It accepts one text
content item containing the JSON ABI envelope. No server-requested sampling,
roots, dynamic endpoint discovery or authority expansion is supported.

Python/Rust are ordinary host-selected executables with bounded JSON stdin/stdout.
MCP and HTTP run in a bounded broker process, so DNS/read stalls and malformed
protocols are terminated by the same external process deadline/output limit.
No adapter establishes truth; opaque foreign side effects remain outside host
verification. Exact endpoint configuration, declared signature/scopes, semantic
revision and executable/dependency content hashes bind replay identity.
