# Native execution readiness and cross-area obligations

Current status: native_r1 implementation is handed off and frozen; independent
native audits are running. See language/reports/native_r1.md and ops/STATUS.md.
The preparation snapshot below predates implementation; later updates follow.

Foundation reference gates passed on 2026-10-26. Native work remains unstarted.
This is integration guidance, not replacement scope or native acceptance.

## Available tools

Rust1.93.1 on macOS arm64. A genuine offline cargo smoke in
/private/tmp/primordial-native-readiness uses pinned serde_json1.0.150,
rusqlite0.32.1, sha2 0.10.9 and a35-package Cargo.lock; it creates SQLite,
hashes bytes and emits JSON. Cached serde1.0.228 is also available.
These are prerequisites only. Keep at least1GiB free; do not duplicate whole caches.

## Implementation shape

The accepted task favors typed generated Rust AOT for actual variable-input CPU
execution. Python may compile source before launch, but the produced binary must
execute independently with Python unavailable. Do not replace native effects with
a Python broker. All supported general constructs and current intrinsics must be
covered. Inventory actual signatures after applications and interop settle.
An independent executable-representation checker must derive validity from the
representation and types/effects, not trust compiler annotations. Malformed inputs
must fail before effect execution. Publish source maps, layout, allocation,
checkedI64 semantics, Unicode scalar behavior, and call/fuel/depth rules.

## Durable parity

Preserve general semantics identity, module closure/input/entry/adapter binding,
canonical JSON hashes (including Python ensure_ascii encoding and sorted keys),
source-closure checking, current scoped grants on replay, dynamic call addresses,
intent-before-invocation, unknown-outcome retry blocking, local action+receipt
atomicity, and typed observed results. Host registry identity cannot drift silently.
The reference runtime has independent separate-process budget repairs: admission
reservation count is checked in the same transaction as insertion; retained output
bytes are checked in the result transaction. Startup counters are insufficient.
Terminal child denial/cancellation remains terminal after grants expand. Revoked
child grants invalidate cached successful await. Structured cleanup, cancellation,
mailbox identity/dedup/version/capacity/provenance and all four checked ABI paths
are part of parity, not optional pure-core extras.

Use the three application programs and independent expected outputs/errors as
shared conformance. Reference agreement alone can preserve a shared bug. Legacy
semantic0.1 compatibility remains distinct from primordial-general-1.

## Later evidence

Native validators inspect generated sources and actual binaries, then execute
multiple runtime inputs with Python absent. Benchmarks must use equivalent Rust
algorithms, error checks and durability per frozen evaluation protocol. Reproducible
builds later require two clean roots and byte-identical artifacts, so avoid absolute
source paths/timestamps in generated artifacts and document compiler/linker pins.
A native checker, prereq cargo smoke or pure-only executable cannot close C.

## Decisions from concrete pre-port inspection

Type-expanding generic recursion is accepted by the reference core (a generic
function may call itself at List<T>). Naive unbounded monomorphization is not a
valid compiler strategy. Preserve language acceptance using compiled erased-value
functions, at least for expanding call-graph components, with reference runtime
fuel/depth behavior. Finite instantiations may be specialized after correctness;
no silent rejection or endless compile-time expansion.

Current HTTP/MCP registry identity includes Python broker/interpreter hashes. Native
transports must execute without that broker. Native owner must design and document
a versioned semantic transport descriptor/correspondence before changing identities;
old journals must remain pinned or reject with an explicit migration policy, never
be rewritten silently. The current interop reference gate is audited as implemented.
A host-registered foreign Python endpoint necessarily has an explicit external Python
dependency; that is distinct from using Python to execute Primordial or implement
native HTTP/MCP. Pure/native execution proofs remove Python from the execution path.

Native HTTP/TLS prerequisite smoke now passes offline using reqwest0.11.27 blocking/default-native-TLS,165-package lock. macOS build compiled security-framework; no HTTP request was sent. Exact receipt/hashes: ops/native-http-toolchain-receipt.json. Lock/source: /private/tmp/primordial-native-http-readiness; reused target /private/tmp/primordial-native-readiness/target. Native product acceptance remains pending. Free space after smoke about2.0GiB; preserve >=1GiB reserve.

## Native build integration update

Product compiler now uses a portable per-user temporary Cargo cache by default;
for this disk-constrained mission explicitly set
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` on
builds and tests. Current shared target is about669MiB and free space1.5GiB; a
duplicate cache would breach the1GiB reserve. Native backend now holds its build
lock through copying the completed binary. Independent reproducibility builds
still require separate clean roots/targets later; schedule them sequentially and
retain needed evidence before removing only owned build scratch.
