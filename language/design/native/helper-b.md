# Native helper B — process, providers, children and foreign transports

Research: the reference stores model/foreign intent before invocation and commits
observations afterward. Native helper A owns these SQLite boundaries and all current
grant/source re-admission. Helper B supplies cooperative shared cancellation/budgets,
bounded process I/O/group cleanup, subscription providers, structured child threads,
and typed native transport execution. It never clears pending intents or invents
receipts. Parent approved the following registry version policy before edits.

## Identity policy

Keep reference v1 registry defaults and descriptors unchanged. Add explicit trusted
host envelope `{abi: primordial-foreign-1, registry: primordial-registry-2, entries}`.
Every v2 descriptor adds `registry: primordial-registry-2` and
`broker_semantics: primordial-transport-1`. Only automatically added reference
broker/interpreter file fingerprints for HTTP/MCP are absent from v2. All user
executables, direct scripts, explicit dependencies, lexical alias bindings, bytes,
argv, resource scopes, endpoints, tool names, schemas, revisions and bounds remain
pinned exactly. A user-selected Python MCP server remains a Python dependency.

V2 explicitly trusts implementations of the same transport semantic contract.
It does not pretend to byte-pin the internal transport implementation. Reference
and Rust native use identical descriptors for cross-engine run identities. V1
reference journals remain valid with v1 configuration; native refuses v1 before
opening a store. Changing v1 to v2 changes run identity, never rewrites a journal,
and never permits retry of an old uncertain operation. No automatic migration.

## Plan before implementation

1. Implement Unix process groups, nonblocking stdin/stdout/stderr polling, aggregate
   output bounds, timeout/deadline/cancellation checks and unconditional group reap.
   Reuse that engine for one-shot JSON subprocesses and interactive MCP frames.
2. Implement exact stub/Claude provider identities/flags/receipt shape. Native CLI
   providers retain only the existing benign environment allowlist, stdin prompts,
   tools/MCP/customizations disabled and isolated directories.
3. Implement bounded structured child tasks with inherited cancellation and shared
   budget handles. Durable helper supplies terminal state and admission operations;
   every exit cancels and joins remaining child threads.
4. Implement strict duplicate-free foreign JSON, plain schemas, registry v2 pinning,
   Python/Rust one-shot ABI and real MCP handshake/tool result validation.
5. Native HTTP uses reqwest without proxy/redirect. A native self-subprocess worker
   isolates blocking DNS/TLS/read so the parent can promptly cancel/kill/reap it.
   There is no Python broker in the native path.
6. Test actual harmless local child programs/HTTP/MCP, malformed observations,
   shared budgets/cancellation, file identity changes, canonical registry parity,
   v1 reference compatibility and v1/v2 refusal without journal mutation. Integrate
   with helper A/owner before claiming the entire native runtime passes.

Files owned: native_src/src/{process,providers,children,foreign,mcp,http}.rs,
helper-specific tests; approved scoped interop.py/interop_cli.py registry additions.
Compiler/IR/value/codec/CLI belong to the native owner; durable/storage/capabilities
belong to helper A. Shared API changes are coordinated, not silently overwritten.

## Executed adjustments and evidence

The initial reqwest HTTP probe proved that `/a/../b?x=1` reached the server as
`/b?x=1`. The failure remains in `reports/native-helper-b/initial.log`. HTTP now
uses Hyper's raw URI and native TLS inside the same bounded native worker. Actual
tests preserve dot segments, percent escapes, duplicate leading slashes and query
bytes. Redirect/proxy handling is absent, connection pooling is disabled, and
Hyper's cancelled-request retry is explicitly disabled. A dropped response
produces one observed request, not a retry. Cancellation kills/reaps the worker.

Rust cannot hold unpaired surrogate code points in String. Foreign decode/value
validation classifies structurally valid JSON containing those invalid Text
scalars as E_FOREIGN_VALUE; a syntax-only replacement probe distinguishes malformed
JSON but never supplies repaired data to execution. Nonfinite foreign JSON remains
E_FOREIGN_PROTOCOL. Provider invalid scalar text is E_ENCODING at decoding/use,
then the durable host preserves uncertainty. This is a combined boundary mapping,
not a claim that serde's raw parser equals Python's permissive JSON string parser.
The first high-surrogate classification failure is retained in recheck-1.log.

Native provider construction preserves reference timing: it pins executable and
controls, while process bounds are checked on invocation. An explicit zero-output
Claude fixture therefore leaves the admitted external intent uncertain, matching
reference execution; constructor validation does not silently remove that history.

Actual compiled-program integration found a scope-shape mismatch in helper A:
endpoint scopes are effect-to-single-resource strings, whereas it initially expected
arrays. A repaired its admission loop; the original panic remains in integration-1.log.
After repair, all four transports resume paused journals in both engine directions,
with one original intent/observation each. Native v1 configuration rejects before
store creation. See the helper receipt for exact commands and limits.
