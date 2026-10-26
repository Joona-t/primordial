# Native input boundary clarification

2026-10-26. This records rejected-input behavior, not an exemption for supported
language constructs or valid input/output/error semantics. Native implementation
and independent validation remain pending.

The reference CLI uses Python json.loads, which keeps the last duplicate object
key and admits Python nonfinite numbers/unpaired surrogate strings that are later
rejected by Primordial value validation. Its durable API opens a run before that
validation, so a rejected value can leave an otherwise empty failed-run identity.
Native serde values cannot represent nonfinite numbers or unpaired surrogates.

Preserve last-key-wins on the CLI input surface for otherwise legal values; do not
reuse the stricter IR/foreign decoder for that behavior. IR and foreign duplicate
keys remain rejected according to their separate boundary contracts.

For non-JSON NaN/Infinity and invalid Unicode surrogate values, native may reject at
decoding with structured E_INPUT rather than the reference value-stage E_INPUT_TYPE.
Do not fabricate invalid values or reproduce incidental invalid-input journal rows.
No provider/foreign call or publication may occur on either path; native rejects
before store mutation. Keep old reference behavior and existing journals untouched.
Document and test the exact diagnostics and artifact differences. This clarification
does not permit different acceptance of valid typed values, hidden arithmetic/error
changes, or weaker opaque-handle/capability/type checks. Existing failed reference
journal inspection remains available; invalid inputs never constituted successful
language execution.

## Finite native accounting limits

Native CLI accepts nonnegative decimal budget ceilings beyond u64 and conservatively
saturates the effective fuel/call/output ceiling at u64::MAX. The reference retains
Python integer ceilings. This is an explicit finite implementation accounting limit,
not mathematically identical execution beyond2**64-1 operations. Budgets are upper
bounds; the native effective bound must never exceed the requested bound. Direct
Rust/JSON host APIs reject out-of-u64 counters instead of silently converting them.
Child budget comparisons must not collapse distinct oversized values into an
apparent valid narrowing; out-of-range child requests reject. Foreign registry
bounds remain exact descriptor values and do not use this CLI conversion. Current
subscription provider identity pins executable bytes and excludes output allowance,
so large CLI budgets do not fabricate a different provider identity. Worker tested
2**100 CLI allowances followed by reference replay; independent validation remains.

Native deadlines are also bounded by the platform Rust Duration/Instant
representation. A finite CLI timeout beyond that representation returns E_BUDGET
before store mutation; Python's monotonic-plus-float reference may accept a larger
finite deadline. State this platform host-configuration limit explicitly. Do not
rewrite registry descriptors or claim identical unbounded deadline domains. Normal
configured deadline/cancellation semantics and all source-type obligations remain.
