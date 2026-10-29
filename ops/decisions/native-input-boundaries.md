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

## Host input file bound: 16 MiB in both engines (2026-10-27)

Recorded by lane `boundary_r1` (Claude) from the owner's decision in
`ops/decisions/owner-decisions-2026-10-27.md`, which reads:

> Question: the 1 MiB host input file limit blocks the three 100k benchmark cases in both engines.
> Owner: **"Raise to 16 MiB in both engines."** Decision inputs: the limit becomes 16 MiB
> (16 × 1048576 bytes) for host input files in the Python reference runtime and the Rust
> native runtime alike, matching the existing 16 MiB text value limit; documented in
> `ops/decisions/native-input-boundaries.md` and SPEC; tests on both sides; the benchmark
> protocol's 100k cases become measurable. Source, provider and IR limits are not changed by
> this decision.

What the bound governs: the host input file named by `run --input-file` (reference CLI) and
by the compiled binary's `--input-file`. A file of exactly 16 777 216 bytes is read; one byte
more is `E_LIMIT` with the message `Host input file exceeds 16 MiB` in both engines, raised
before any store is opened or mutated (no store file is created for a refused durable
invocation). Inline `--inputs` stays bounded by the platform argument limit, as before.

What it does not govern, each unchanged: source files (1 MiB, `E_LIMIT "Source exceeds
1 MiB"`), IR (2 MiB), text literals (1 MiB), text values (16 MiB, `E_VALUE_LIMIT`),
provider input (1 MiB), foreign arguments and HTTP worker input (1 MiB), host
configuration files read by the native CLI (`--capabilities`, `--foreign-registry`,
`--child-grants`, `--fault-config`, `--receipt`: 1 MiB, `E_LIMIT "Host file exceeds 1 MiB"`),
and the `read_text` host operation (`Err "E_LIMIT"` over 1 MiB in both engines). The
Python `Capabilities.read_file` default read bound is 16 MiB + 1 bytes; its callers still
decide the `read_text` limit.

Cost accepted with the decision: the durable runtimes embed the complete run inputs in
every model-call intent identity (benchmarks_r1 finding), so a larger input file means a
proportionally larger intent row; the owner raised the bound knowing this and did not
change intent identity.

Implementation: `language/primordial/capabilities.py` (`HOST_INPUT_FILE_LIMIT`,
`read_input_file`), `language/primordial/native_src/src/cli.rs` (`HOST_INPUT_FILE_LIMIT`,
`read_limited`). The reference CLI's `--input-file` read in `language/primordial/__main__.py`
calls `capabilities.read_input_file` (switch landed in repair round 1, after
`validation/boundary_scrutiny_r1` found it pending; see `language/reports/boundary_r1.md` and
`language/reports/boundary_r1_repair_1.md`). A host input file that is not valid UTF-8 is
`E_ENCODING "Input file must be valid UTF-8"` in both engines, judged after the size bound and
before JSON syntax; the host configuration bound keeps `E_LIMIT "Host file exceeds 1 MiB"` in
both engines (the reference previously said `Host configuration exceeds1MiB`). Tests:
`language/tests/test_input_boundary.py` drives both CLIs at 16 MiB and 16 MiB + 1 byte, on a
non-UTF-8 input file and on configuration files of 1 MiB and 1 MiB + 1 byte. No new diagnostic code.
