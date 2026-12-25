# Native implementation research — 2026-10-26

Read C-NATIVE/PARITY/IR-VALIDATION and current runtime identity/capability/budget
contracts, readiness map, codec vectors and distribution requirements. Existing
reference evaluator supports expanding generic recursion, exact fuel before every
expression/function, Unicode scalar offsets, immutable values and tagged JSON host
boundaries. Therefore use bounded direct erased-value Rust functions, not generic
monomorphization or AST interpretation. Arc-backed lists with tail views avoid
quadratic copying of immutable arguments. Type descriptors remain explicit.

The independent Rust checker must derive each node's type/effects and compare any
serialized claims. Bundled exact sources establish hash identity, not correspondence
of AST to source. Compiler and generated code remain in the TCB. Host-controlled
foreign signatures are external requirements; native startup must compare actual
registry signatures before executing, not trust arbitrary IR extern claims.

Use pinned cached serde/serde_json/rusqlite/sha2/libc/reqwest native TLS. Reuse shared
/private/tmp/primordial-native-readiness/target without deleting its preexisting
content; check free space >=1GiB before builds. Native sources are package resources
under primordial/native_src, usable from an eventual installed distribution.

Canonical JSON must preserve Python ASCII escaping, scalar-key ordering and host
float form. Execute all39 readiness vectors (34 positives,5 boundary negatives).
Native HTTP/MCP cannot retain a false Python broker implementation identity; version
backend-neutral endpoint descriptors explicitly, preserving endpoint/dependency
fingerprints, with old-version refusal and explicit migration policy.

## Final codec experiment and correction

The initial34 canonical vectors passed but a deterministic10,000 finite IEEE754
binary64 corpus (seed87231) exposed default serde_json parsing precision drift.
Enabling serde_json `float_roundtrip` removed all except three shortest-decimal tie
differences: bits c2e9fbef02068424, c31a2afd00486bc1,431db329045ea1e9. Rust Display
selected the upper decimal in these ties while Python repr selected the even one.
The already-cached Ryu1.0.23 dependency provides shortest roundtrip formatting with
the required tie behavior. Directly pinning it and retaining the Python exponent/
ASCII formatting policy made all10,000 bytes and SHA-256 match. The external locked
dependency set did not change. Both failed stages and exact tie bits are retained.
Permanent regression adds explicit ±0, subnormal/min/max, exponent-boundary neighbors
and the three ties; registry descriptors also test tiny/tie timeout values across
all four transports. This is measured conformance, not proof over all2^64 bitpatterns.
