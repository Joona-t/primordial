# Full-language acceptance surface catalog (contract revision 2)

This catalog bounds v1 implementation, not the roadmap's evidence requirements.
Supported constructs must all occur in reference/native conformance. Workers may
choose spelling within the one grammar, then freeze the specification before code.

Core cases: typed named functions; lexical immutable bindings; exact nominal records
and field projections; nominal tagged unions; homogeneous lists (empty/nested);
first-order generic functions and types with multiple concrete instantiations;
exhaustive union/list matches; explicit Outcome success/failure; runtime inputs;
checked I64 add/subtract/multiply/divide/remainder/comparison; Bool short circuit;
Text Unicode; bounded recursion; host-rooted logical modules with closure hashes.
Every family needs valid, empty/boundary, wrong-type and malformed-source cases.
Integer golden cases include max+1/min-1 overflow, min/-1 overflow, division by0,
-7/3=-2, -7%3=-1. Short circuit must avoid an unselected failure. Records reject
missing/extra/duplicate fields; matches reject missing/duplicate/unreachable arms.
No implicit casts or Outcome unwrap. List out-of-bounds is an explicit error.

Authority/evidence cases: no grant; declared+granted; undeclared; revoked on resume;
scoped traversal/symlink/URL escape; child grant widening; artifact direct/ancestor
corruption; alias behavior around compaction; known/unknown × storage × access
composition; branch/repeated invocation; intent-before-call; crash before commit,
after external action/before receipt and after receipt; uncertainty blocks retry;
reconciliation ties the original program/run/adapter/input/effect and receipt.
Concurrency cases: child success/failure, cancellation/deadline, budget exhaustion,
process cleanup; mailbox duplicate/reordered/conflicting version/capacity/restart
and provenance. Run these from language applications, including native parity.

CLI operations: legacy check/run/inspect/compile/verify remain compatible; general
check, run, native build, artifact validation, fmt (check/write), LSP stdio, trace,
package identity/lock verification, contract approval/check/proof and reconciliation
have documented commands. Unsupported flags/commands, missing files/inputs, invalid
UTF-8, size limits, invalid stores and unknown versions fail with stable diagnostics.
Public command names/options are frozen by their owner in the spec, then validators
exercise them instead of relying only on internal APIs.

Artifacts: source/module closure, typed representation/source maps, native binary,
SQLite journal/artifact/outbox/mailbox, provider receipt, contract/approval manifest,
lockfile, wheel/sdist, proof source/toolchain/checker receipt, benchmark/eval receipt.
Check changed/missing/tampered/unknown-version artifacts and non-mutating inspection.

Protocols: stdio LSP Content-Length JSON-RPC initialization, document open/change/
close, hover, diagnostics, shutdown/exit, malformed frames, unsupported methods and
UTF-16 positions; Python/Rust subprocess ABI and MCP JSON-RPC/HTTP loopback fixtures
with exact typed inputs/results, host grants, errors, bounds and forged evidence.

Compatibility oracle: 5e709ec source tests and an actual baseline-produced store;
new supported semantics use distinct identity. Modules, inputs and adapter are pinned.
No platform-wide compatibility is inferred from one macOS arm64 trial.
