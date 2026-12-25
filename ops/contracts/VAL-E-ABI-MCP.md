# VAL-E-ABI-MCP: MCP checked ABI

Surface: Primordial program through MCP integration.
Needs: VAL-E-SCOPES.
Behavior: Host-registered MCP endpoint validates typed inputs/results and declared effects before invocation; cannot manufacture verified evidence. Foreign results remain observations until host validates lineage.
Evidence: Real local executable MCP fixture called from Primordial, successful result, malformed value, forged provenance, denied grant and protocol failure. Python/Rust use broker process; MCP uses actual JSON-RPC initialization/tool call; HTTP uses loopback server with bounded response and scoped URL.
Fail: Missing required evidence or undisclosed scope reduction is not a pass.
