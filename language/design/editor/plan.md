# Editor plan, 2026-10-26

1. Specify diagnostic schema v1, null locations, scalar/UTF16 conversions and errors.
2. Reuse parser/checker for source validation and safe overlay loading. Canonicalize
   token whitespace only; retain comment text/order and exact string lexemes. Compare
   canonical token stream before/after and use tests for idempotence and evaluation.
3. Add fmt stdout/check/write CLI and stdio lsp through registration module. Preserve
   old check/run/compile/verify/inspect and runtime dispatch.
4. Implement framed JSON-RPC with bounded input, lifecycle, full/incremental changes,
   diagnostic refresh, hover from checked AST, navigation and completion. Reject
   malformed requests and unsupported methods; never send logs on protocol stdout.
5. Exercise real subprocesses with Unicode, type/syntax errors, repair, close,
   unsupported requests, malformed transport/JSON and shutdown. Run language suite,
   legacy tests, diff check; save evidence and report precise supported boundaries.
