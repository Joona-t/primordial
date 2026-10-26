# VAL-E-PROVIDER: Bounded local provider adapter

Surface: CLI/process.
Needs: VAL-E-COMPAT.
Behavior: Host-configured subscription-only local CLI provider accepts stdin, runs in isolated cwd with no model tools, bounded duration/output, no secret/env leakage, and durable intent before launch.
Evidence: Subprocess fault fixtures for hang/nonzero/malformed/oversized/truncated output and real command configuration audit; no bypass permission flags.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.

Timeout, truncated/invalid output or death after launch leaves a pending/uncertain intent and blocks retry. Adapter explicitly declares idempotency/reconciliation capabilities, including unsupported; a claim alone does not grant exactly-once semantics.
