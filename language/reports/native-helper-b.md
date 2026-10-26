# Native helper B receipt

Status: helper implementation and integration probes complete. Native task ownership,
full-suite integration, independent verification and end_node remain with the native
owner. This helper does not close a Zenith task or assert full roadmap completion.

## Implementation

Owned Rust modules: process.rs, providers.rs, children.rs, foreign.rs, mcp.rs, http.rs
under `language/primordial/native_src/src/`. Added scoped transport tests and Rust
fixture, plus approved minimal registry2 additions to reference interop.py and
interop_cli.py. Cargo/module exports/CLI wiring were performed by the native owner;
all SQL and capability admission remain helper A's ownership.

The process engine uses Unix process groups and nonblocking stdin/stdout/stderr,
bounded aggregate output, monotonic deadlines, cooperative cancellation, and group
termination/reaping on every exit. Shared Budget/Cancellation handles support child
threads; TaskGroup consumes handles, enforces bounded concurrency and cancels/joins
unclosed children. The durable host supplies transactional admission and terminal
replay semantics; the helper never reserves or charges a durable intent itself.

Native Stub/Claude providers preserve current identities, fixed safe subscription
argv, isolated working directories, environment allowlist and receipt metadata.
No real provider calls occurred in native helper tests. The fixture mimics only the
documented output protocol and is explicitly labeled synthetic. Live reference
evidence is a separate completed work item.

Four native transports perform typed plain-ABI validation and exact pinned endpoint
execution. MCP performs real initialize/initialized/tools-call JSON-line exchange.
HTTP runs in a native self-subprocess to make blocking/network activity cancellable;
it uses raw Hyper URI/native TLS, with no proxy, redirect or automatic request retry.
No native HTTP/MCP broker invokes Python. A host-registered Python endpoint naturally
retains its explicitly pinned Python executable as an external dependency.

## Explicit identity decision

Reference default registry1 descriptors and old journals retain their previous
identity. Registry2 requires explicit host configuration and adds the semantic
transport epoch while excluding only automatically added internal Python broker/
interpreter hashes for HTTP/MCP. All user-selected executable/script/dependency
bytes, alias bindings, argv, URL/tool/schema/resource scopes, revision and bounds
remain pinned. Registry2 trusts interchangeable transport implementations of the
declared semantic contract; it is not byte-pinning the internal broker implementation.

Native refuses registry1 before opening a store, with compatibility guidance.
Changing a reference journal from v1 to v2 fails identity matching without mutation.
No old identities, uncertain intents or history are migrated or rewritten.

## Evidence and commands

All mission native builds use the shared cache and retain at least1GiB free:

```sh
PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target \
  python3 -m unittest discover -s language/tests -p 'test_native_transport*.py' -v
```

The two files were executed separately during implementation:

- `test_native_transport.py`:7 methods pass, `native-helper-b/final.log`. Actual
  native process timeout/output/nonzero/deadline/cancellation and descendant cleanup;
  provider protocol/env scrubbing; child consumption/close/shared call budget;
  canonical cross-engine registry descriptors; all four transport values; duplicate,
  nonfinite and invalid-scalar responses; direct-script/dependency/canonical alias
  changes; native HTTP exact raw target/no proxy/no redirect/no retry/cancellation;
  unchanged v1 identity and v1/v2 mismatch without store mutation.
- `test_native_transport_integration.py`:2 methods pass,
  `native-helper-b/integration-2.log`. Actual generated Primordial executable with
  all four transports × both reference/native paused-journal directions; exact
  returned Unicode text, one intent and observation per run; native v1 refusal
  before store creation; zero-output provider failure retains one uncertain intent
  and no observation across restart.
- `python3 -m unittest discover -s language/tests -p test_interop.py -q`:14 existing
  reference methods passed after the approved version2 additions. No v1 tests removed.
- Cargo offline checks passed with the pinned cached dependencies. Native helper
  tests use the owner's portable cache/build lock and copy their probe under lock.
  Native execution for Rust/MCP/HTTP runs with PATH lacking Python. Python endpoint
  execution uses its explicitly registered absolute interpreter.

Failures are retained: initial.log (actual reqwest path normalization), recheck-1.log
(high-surrogate diagnostic mismatch), integration-1.log (durable scope shape panic).
Fresh recheck-2/recheck-3/final/integration-2 logs establish their corrections. No
oracle was weakened to obtain these passes.

## Shared APIs now implemented

- process::Budget::new(calls, output_bytes, seconds), check/charge_call/charge_output,
  usage(), sync_from_committed(); clone shares counters. max_calls/max_output/deadline
  are exposed for durable admission. Cancellation::new/child/cancel/is_set.
  The final owner-requested constructor accepts `impl TryInto<u64>` for counters,
  preserving negative rejection while accepting the fullu64 host range. This
  interface widening was cargo-checked; the owner's stable full-suite run covers
  the combined CLI/host budget parsing change.
- providers::Provider::from_options(&options["provider"]) expects
  `{kind, timeout, max_output, executable?}`; identity(), derive(text,cancel,budget)
  returns ProviderResult{text,receipt}. No reconciliation/idempotency support claimed.
- children::TaskGroup::new/spawn/await_child/cancel_child/consume/is_consumed/
  unconsumed/close. Operation closures perform durable work outside group internals.
- foreign::Registry::from_config(rawRegistry2), identity/endpoints; Endpoint public
  descriptor/params/result/effects, scopes() mapping effect→String, validate_args,
  verify_files, invoke. Public validate_plain checks saved typed observations.
- http::dispatch_worker() is called before native ordinary CLI handling. The worker
  accepts bounded stdin host configuration, validates HTTP protocol/URL, and never
  mutates a journal. Source code cannot select this mode or construct host authority.

## Limits and remaining owner work

These tests are worker evidence, not independent acceptance. The full native suite,
metatheory, performance comparison and release gates are separate. Executables,
registered dependencies, OS/SQLite/TLS stack and host configuration remain trusted;
process groups are not an OS sandbox against malicious trusted executables creating
new sessions. A host SIGKILL cannot execute cleanup and must retain external
uncertainty. Cancellation tests do not establish external exactly-once semantics.

Native JSON cannot represent non-scalar Rust strings. Error mapping is documented
at the combined decode/value boundary rather than claimed as raw serializer parity.
Local HTTP testing does not claim a real remote TLS service was contacted. The
compiled native TLS implementation is present; endpoints here are harmless loopback
fixtures. Package migration/docs integration remains the designated later owner.
