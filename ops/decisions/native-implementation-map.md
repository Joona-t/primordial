# Native implementation map — readiness snapshot

Read-only product investigation, 2026-10-26. This file is the only mutation in this
assignment. It is guidance for C implementation, not evidence that C has passed.
Read alongside `native-readiness.md`, `ops/evaluation-protocol.md`, the live C
contracts, `language/SPEC-v1.md` and `language/design/core-api.md`.

Interop and applications are still being finalized. Reconcile their manifests at
handoff; do not infer feature freeze from this snapshot. Reference file SHA256s:

| Relative to language/primordial | SHA256 |
|---|---|
| general/model.py | 78d8de69c44ef2bab441ec43b924516ce3875877690fbd1c92021a991f1219a5 |
| general/checker.py | dbbee6f8a3c1cbb74267753eabe098306c45d75eec31bbad893929fd50eddbf7 |
| general/evaluator.py | eb4668a260f8c749b2a6cfbfd4597a110cef9d230446a23eb920a064cf5139a4 |
| general_runtime.py | 9ea96a6048ac6202f2f5c7026a5fe4075ae4f35da575aba562e0bf2073d1eafa |
| interop.py | 81f26c25c12fbc8509e66d6fc64bb8e64e1cd31186784653765badb290bc5035 |
| interop_broker.py | 4aedea08a1bb5c1d395fa516b2164b390877cbb58e52dd08d90d0f3a810cfb9e |
| providers.py | 4a149140e714849ccecc00bbdd41a981d7ad923227ba304b34df38cd384b8fb4 |
| concurrency.py | e2b84d7f65754f2a72a01562cf26947769c63ac063180fa6224c93ef8c125b50 |

Parent decisions received during this investigation: preserve accepted generic
semantics through compiled erased fallback for expanding SCCs; finite specialization
may optimize without changing acceptance. The native owner must design versioned
foreign semantic/backend descriptors and explicit old-version rejection/migration
before implementation. Do not mutate the completed interop implementation during its
reference audit, rewrite old journal identities, or silently loosen fingerprinting.

## Recommended boundary and module ownership

Compile trusted checked source to a versioned, independently checked executable
representation; emit direct Rust functions/control flow from that representation;
link the native runtime. Python may orchestrate compilation. The resulting binary,
native effect engine, HTTP/MCP transports and checker must execute without Python.
Do not put a general AST evaluator or Python launcher inside a generated binary.

These are proposed modules, not existing files or a new scope decision:

| Module boundary | Responsibility and decisive interface |
|---|---|
| Python `native_ir.py` | Serialize modules, declarations, types, source locations and expression structure; retain semantic callsite IDs and entry export table. No machine code or runtime effects. |
| Rust `ir.rs`, `verify.rs`, checker binary | Bounded decode and independent resolution/type/effect/exhaustiveness validation. Return a `VerifiedProgram` only after validation; no trusted compiler annotations. |
| Python `native_codegen.py` | Deterministic safe Rust emission from verified representation. Emit named functions and branches, explicit operation/fuel checks and source maps. Build invokes checker before rustc/cargo. |
| Rust `value.rs`, `types.rs`, `codec.rs` | Native value layouts and immutable containers; exact entry/foreign/journal JSON schema validation; Python-compatible canonical hashing. |
| Rust `execution.rs`, `diagnostic.rs` | Fuel, call depth, invocation addresses, checked scalar helpers, source-aware errors and pause propagation. No provider or database policy. |
| Rust `store.rs`, `artifacts.rs`, `journal.rs` | Schema2, transactions, artifact closure verification, run/event/intents/results, state/mailboxes/outbox and explicit reconciliation. |
| Rust `capabilities.rs` | Grants and resource admissions, narrowing, directory-descriptor file reads and replay re-admission. |
| Rust `process.rs`, `providers.rs`, `children.rs` | Bounded process I/O, process-group reap, subscription adapter, cancellation, shared/durable budgets and structured children. |
| Rust `foreign.rs`, `mcp.rs`, `http.rs` | Registered endpoint validation, transport-specific bounded native execution, strict observations and host identity verification. |
| Native binary CLI | Inputs/entry/fuel, host store/run/grants/provider/registry, inspect/reconcile as required by surface catalog; emits the same JSON envelopes and exit statuses. |

Keep source semantics, reference/runtime, native/runtime and foreign ABI versions
separate from package release version. Preserve the legacy schema1 interpreter and
checker; schema2 must not silently open/upgrade legacy stores.

## Representation and independent checker

Current AST kinds are `literal`, `name`, `block`, `list`, `call`, `record`, `field`,
`index`, `unary`, `binary`, `if`, `match`. A block has immutable let bindings plus a
final expression; its entry costs fuel independently of the contained expressions.
Pattern kind (`list`, `bool`, `constructor`) must survive serialization; constructor
names `nil` and `cons` are legal and cannot be confused with list patterns.

Use a compact versioned JSON or bounded binary representation with exact allowed
fields, size/nesting limits, module/import table, complete declarations and source
location table. Represent source user names as data, never executable Rust fragments.
Emit Rust identifiers from deterministic numeric IDs; encode strings with a real Rust
literal encoder or UTF-8 byte arrays, not JSON literal concatenation. JSON `\uXXXX`
escapes are not Rust string escapes. Reject unknown versions before compilation.

Verifier independently checks: unique symbols/binders; builtin reservation; nominal
identity and type arity; lexical/import visibility; exact record fields; call arity
and generic substitution; declared effect subsets; variable scope; branch result
agreement; list/union/Bool pattern kind and exhaustiveness; entry input/output types;
opaque construction prohibition. The runtime still owns concrete grants and evidence.
Annotations may be consistency assertions, never the oracle. A standalone checker
must reject forged annotations, malformed records, omitted arms, undeclared effects,
unknown intrinsics and arbitrary constructor/opaque payloads before any effect.

The checker can recompute the module-closure hash from bundled exact source strings,
but that alone does not prove the IR expresses that source. Document source→IR and
IR→Rust compiler correspondence as TCB boundaries unless separately established.
Keep malformed-artifact tests separate from source rejection tests.

## Values, calls and generic compilation

Prefer native `i64`, `bool`, unit, immutable shared text/list storage, nominal
records/tagged unions and opaque handle wrappers. Use reference-counted immutable
payloads where function arguments are repeatedly read; blindly cloning whole vectors
on every call makes the frozen 100k-element workloads unusable. Explicit indirection
is needed for recursive nominal data, not merely generic functions. Views over list
tails are permissible if values remain immutable and observable semantics unchanged.
Account for retained storage in RSS results; views need not mimic Python allocation.

Ordinary reachable finite generic instances can be specialized. However, the current
checker permits type-expanding recursion. The following was checked successfully by
the actual reference and then failed with E_RECURSION at depth_limit=8:

```
module growth;
fn grow<T>(value: T) -> I64 { return grow<List<T>>([value]); }
task main() -> I64 effects [] { return grow<I64>(1); }
```

Unbounded monomorphization, including delegating it to rustc generic functions, is
not a parity implementation. Accepted parent direction: compile expanding generic SCCs to direct
Rust functions over checked erased values and runtime type descriptors, while finite
hot instances use native typed functions. This is compiled control flow, not AST
interpretation. An all-erased direct-code first implementation is also genuinely
native but has allocation/dispatch costs to measure, not claim away. Do not silently
reject supported programs to simplify codegen. No semantic restriction is authorized.

Generated function convention: arguments already evaluated left-to-right; context,
type arguments when needed, immutable typed arguments and call frame; return
`Result<T, Control>` where `Control` distinguishes diagnostic and committed pause.
Language `Outcome<T>` is an ordinary union, separate from runtime error propagation.
Do not implement Outcome Err through Rust `?` as if it were a runtime exception.
Entry decode uses exact parameter names and prohibits opaque handles transitively.
Native `--entry` must reach the supported nongeneric export set, not only main.

Each expression consumes one fuel unit and each function invocation one additional
unit, before evaluating its body. Entry depth starts at0; nested function calls use
depth+1 and reject depth>limit (max256). Match/select and short-circuit evaluate only
the chosen expression. Do not charge unevaluated branches or optimize away observable
fuel exhaustion. Intrinsics currently validate returned values; retain equivalent
checks and their error ordering at exposed boundaries. The reference can hit its
host stack bound before256; report this implementation limitation rather than adding
an arbitrary native early failure. All successful supported cases still need parity.

Arithmetic uses checked operations in every build profile: add/subtract/multiply,
negation, division and remainder. Distinguish divisor0 from MIN/-1; both `/` and `%`
overflow for MIN/-1. Integer parse accepts exactly `-?(0|[1-9][0-9]*)` and at most20
characters, not Rust's broader string parser syntax. Text length and stub truncation
count Unicode scalar values; byte length applies to encoded size budgets.

## Exact intrinsic inventory at snapshot

Notation: A=`Artifact<Text>`, R=`Recovery<Text>`, C=`Child<Artifact<Text>>`,
O<X>=`Outcome<X>`, L<X>=`List<X>`. These abbreviations are documentation only.

| Pure intrinsic | Signature |
|---|---|
| text_len | Text → I64 |
| text_concat | Text,Text → Text |
| text_contains | Text,Text → Bool |
| text_split | Text,Text → L<Text>; empty separator errors |
| text_join | L<Text>,Text → Text |
| i64_text | I64 → Text |
| parse_i64 | Text → O<I64> |
| list_len<T> | L<T> → I64 |
| list_push<T> | L<T>,T → L<T> |
| list_concat<T> | L<T>,L<T> → L<T> |
| list_get<T> | L<T>,I64 → O<T> |
| state_join | State,State → State |
| state_available | State → Bool |

| Host intrinsic | Signature | Declared effects |
|---|---|---|
| remember | Text → A | store.write |
| artifact_text | A → Text | store.read |
| derive | A → A | store.read,store.write,model.call |
| compact | A → R | store.read |
| recover | R → O<A> | store.read |
| publish | A → Receipt | store.read,outbox.write |
| checkpoint | () → Unit | none; still durable host operation |
| read_text | Text → O<Text> | file.read |
| state_get | Text → O<Text> | state.read |
| state_version | Text → I64 | state.read |
| state_put | Text,Text,I64 → I64 | state.write |
| spawn_derive | A → C | store.read,store.write,model.call,task.spawn |
| await_derive | C → O<A> | task.join |
| cancel_child | C → Unit | task.cancel |
| mailbox_version | Text → I64 | mailbox.read |
| mailbox_send | Text,Text,A,I64 → I64 | mailbox.send,store.read |
| mailbox_receive | Text,I64 → O<A> | mailbox.receive,store.read |

Foreign registry contributes up to256 host-owned `foreign_*` signatures, at most64
parameters. Types are Text/I64/Bool/Unit recursively inside List and Outcome; no
nominal records or opaque handles. Each endpoint requires foreign.call on its exact
registration name plus declared scopes. Registration is never a language import.
Foreign observations have their own stricter depth64, list100k, text1MiB limits;
general values use depth128, list1M, text16MiB, while artifact/provider text uses1MiB.

Potential source-edge library addition, NOT implemented or approved by this map:
`remember_from(Text,List<Artifact<Text>>) -> Artifact<Text>` with store.read/write,
verifying source closure and attaching ordered direct edges transactionally. It is
a bounded choice if an application needs computed-output DAG lineage. Present
`remember(text)` plus a report containing source/result handles proves their pairing,
not a source edge. Native inventory must include it only if the owner adds it.

## Address, canonical encoding and durable identity parity

Address starts `entry:<qualified entry>`. Each function invocation owns a fresh
counter map keyed by `<module>:<source scalar offset>`. Evaluate all call arguments
first, then allocate that call's occurrence and append `/<module>:<offset>:<n>`.
Constructor and pure-intrinsic calls also allocate addresses in the reference.
Nested function calls use the allocated path; branch/block evaluation shares the
current invocation counter map. Spawned derivation appends `/child`. Child ID is
`run_id + ':' + sha256(address UTF8)` (plain hex digest). Bounds: address1..8192 chars,
run ID ASCII `[A-Za-z0-9][A-Za-z0-9._-]{0,127}`. Optimization must not renumber effects.

Module closure hash: plain SHA256 of compact ASCII-escaped JSON encoding of sorted
`(logical module name, exact source)` pairs. Run identity includes semantics,
closure_hash, exact typed input JSON, entry spelling and adapter identity; optional
foreign_registry hash only when a registry was supplied. Missing versus empty
registry are not automatically the same identity. Event input hash is plain SHA256
of canonical argument JSON. Artifact ID alone prefixes `sha256:`; Receipt IDs do not.

Implement one canonical encoder and test it against independent vectors, not just
matching outputs from the two implementations. Python `ensure_ascii=True` emits
lowercase hex, surrogate pairs for non-BMP scalars, compact separators and sorted
object keys; slash is not unnecessarily escaped. Reject invalid surrogate input.
Do not use ordinary serde_json output directly for hashed content. Preserve integer
versus float JSON forms in registry timeout/provider metadata: language values have
no floats, but host descriptors permit them. Python exponent formatting differs from
some serializers. Either implement the bounded host-number canonical format too or
version an explicitly agreed descriptor normalization in both engines; do not change
hashes as an incidental porting detail.

Artifact bodies are exactly `{text,sources}`. Direct sources are an ordered list;
do not sort/deduplicate them unless reference semantics changes. Verify every ancestor
iteratively, detect cycles, enforce the10k closure bound, rehash envelopes, reject
missing/corrupt rows and recheck an existing row after put deduplication. A reference
string is not authority. Replay revalidates current grants, input/output handles and
saved result type before returning it. Recovery intentionally differs from ordinary
argument validation so missing storage can become Outcome Err.

Schema2 uses BEGIN IMMEDIATE, foreign_keys=ON, synchronous=FULL and10s busy timeout.
Keep local mutation and g_events receipt in the same transaction. External intent
commits before provider/foreign invocation; a pending intent forbids automatic retry.
Cross-process call reservation counts g_intents inside that transaction. Output
admission counts retained derive UTF8 bytes plus canonical foreign observation bytes
inside the result transaction. No startup counter can substitute for these checks.
External success whose commit/admission fails remains uncertain. Finish rechecks
artifact closure and refuses a changed replay result. Checkpoint commits once and
pauses only on first encounter; resume passes its saved receipt.

Port state version errors, mailbox sequence-versus-version distinction, duplicate
history retention after consume, capacity/version conflicts, publication receipts,
and current child terminal/cancelled/revoked-grant replay rules. Test actual shared
SQLite stores across reference→native and native→reference restarts. Running each
engine against fresh stores alone misses journal incompatibility.

## Python-free host effects and foreign transport

Use a bounded native process runner for both provider and foreign commands: sanitized
allowlisted environment; isolated temporary cwd; argv without a shell; concurrent
nonblocking stdin/stdout/stderr; combined output bound; monotonic timeout/cancellation;
process-group kill and reap on every exit. Retain input1MiB cap. Neither this runner
nor Rust memory safety sandboxes a malicious trusted executable. General local file
reads retain dirfd/O_NOFOLLOW checks, not a resolve-then-open race.

Provider stub is exactly first240 Unicode scalars, identity extractive-stub-v1 and
no idempotency/reconciliation support. Claude configuration must match the verified
host controls and executable fingerprint; do not invent flags or authenticate during
native build. Its successful JSON `result` and selected metadata are observations.
Retain unknown-outcome behavior after timeout/nonzero/protocol/output failure.

Use native threads and shared cancellation/budget state for structured children;
default max active8, accepted host range1..64. Do not hold the DB mutex during external
execution. Use short transactions under one synchronized connection or carefully
equivalent connections; parent joins/cancels all children before exit/checkpoint.
Successful cached await re-admits child derive under current child grants; failed or
cancelled terminal observations cannot launch fresh work when grants later expand.

Foreign Python/Rust transports are explicit external executables receiving
`{abi:'primordial-foreign-1',arguments:[...]}` and returning exactly `{value:...}`.
Native execution itself must not depend on Python; a user-selected Python endpoint
necessarily requires that external endpoint's interpreter. State that dependency
honestly and prove native Rust/HTTP/MCP execution with Python absent. Source cannot
choose argv or register an endpoint. Foreign results cannot manufacture evidence.

HTTP and MCP must be implemented in Rust rather than spawning interop_broker.py.
HTTP: fixed POST, bounded JSON body/response, exact200 and JSON Content-Type, no
redirect or environment proxy, HTTPS or explicit loopback HTTP, no credentials or
URL fragment, native TLS validation. MCP snapshot is newline JSON-RPC2.0 with
initialize protocol2025-03-26, initialized notification and fixed tools/call; exact
response IDs, no server requests, exactly one JSON-text content result, no isError,
aggregate output bound and bounded process cleanup. These describe current supported
ABI behavior, not a claim of all MCP transport/version compatibility.

IMPORTANT identity decision before native interop replay: current Registry hashes
normalized endpoint descriptors including absolute executable/dependency paths;
HTTP/MCP automatically include the Python interpreter and interop_broker.py hashes.
Reimplementing transport natively must not silently retain a false implementation
identity or require these Python files to exist. Parent/interop/native owners should
separate backend-neutral endpoint identity from explicitly pinned broker identity,
version that change in the reference and native contract, and specify old-run behavior.
Until resolved, cross-backend foreign replay is an open parity gate. Pinning different
backend identities and refusing resume is honest but does not prove interchangeable
foreign replay. Preserve existing endpoint fingerprints and no-drift protections.

Strict foreign JSON rejects duplicate keys/nonfinite numbers, extra envelope fields,
wrong types and excessive nesting. Foreign intent and observation receipts bind the
registry and exact endpoint; receipts state verified_provenance=false and opaque
external effects. Operator attestation remains distinct from provider confirmation;
do not let native reconciliation silently turn unknown foreign/provider outcomes into
verified truth. Existing foreign reconciliation restrictions must be explicit.

## Cached dependencies and safer Rust choices

Observed cache, not a promise all feature combinations resolve offline: serde1.0.228,
serde_json1.0.150, rusqlite0.32.1, sha2 0.10.9; existing readiness smoke used these with
a35-package lock. Also cached: libc0.2.182/.183/.186, nix0.28/.29, rustix1.1.4,
reqwest0.11.27/.13.3, url2.5.8, tempfile3.26/.27, mio1.1.1/1.2.0. No ureq directory
was found. Do not duplicate caches. Confirm an exact feature set with offline cargo
before committing the dependency plan; reqwest/TLS transitive resolution is untested.

Favor safe generated Rust with a small audited OS boundary. Explicit temporaries
make source evaluation order and fuel auditable even though Rust specifies operand
ordering. Checked i64 methods support overflow-aware arithmetic independently of
release flags. Avoid raw pointer list optimizations or shell code generation.
Process-group control is available through Unix CommandExt; prefer stable supported
methods/wrappers over arbitrary pre_exec closures. Current online docs describe a
newer compiler than installed1.93.1; do not assume every shown method exists locally.
These are implementation recommendations grounded in the official
[Rust expression reference](https://doc.rust-lang.org/reference/expressions.html),
[i64 API](https://doc.rust-lang.org/std/primitive.i64.html), and
[Unix process API](https://doc.rust-lang.org/std/os/unix/process/trait.CommandExt.html).

Serde's Formatter extension points can help canonical string output, but object
ordering and host numeric normalization still require deliberate handling; see the
[official serde_json Formatter API](https://docs.rs/serde_json/latest/serde_json/ser/trait.Formatter.html).
Local reqwest0.11.27 source confirms ClientBuilder redirect/no_proxy/timeout methods;
test cancellation and byte bounds rather than assuming a timeout covers every layer.

## Costly obligations and implementation order

1. Establish IR schema, independent checker, canonical codec vectors and native
   direct codegen for every expression; explicitly cover recursive data and expanding
   generics. Inspect generated binaries and run variable inputs without Python.
2. Port artifact/journal/state/mailbox/outbox primitives and exact source addresses;
   cross-engine paused-run fixtures and corrupt evidence probes precede native effects
   claims. Do not declare C complete at this intermediate checkpoint.
3. Port bounded subprocess provider and child replay/budget races. The separate-process
   tests matter more than merely sharing one Rust mutex. Retain failed evidence.
4. Resolve registry/backend identity with the interop owner, then port all four
   transports, permission/error paths, strict ABI and uncertainty/reconciliation.
5. Execute all three real application sources under both engines and independent
   golden expectations; then frozen measurement, malformed IR and release reproducibility.

Likely expensive parity work: child replay across cancellation and permission changes;
fault windows at every transaction/external boundary; canonical floats/Unicode and
registry implementation identity; memory-efficient native collections without changing
fuel/error semantics; checked generic fallback and source-map preservation.

Frozen benchmark families are 1k/10k/100k integer/list/text inputs and10/100/1000 durable
events, seed26026, three warmups and20 paired measurements, exact correctness before
timing, equal durability,60s timeout and512MiB target. Large workloads need adequate
explicit fuel; no implementation may drop checks to fit the budget. Divide/conquer
algorithms avoid linear call depth; baseline and candidate must use the same chosen
algorithm. JSON-at-every-operation or full-vector cloning will dominate hot paths;
profile before changing representation. Artifact closure verification may dominate
chain workloads; neither side may skip it. Publish each failure/noisy case instead of
selecting only successful sizes. Performance target remains provisional.

Build reproducibility should be designed in now: deterministic identifiers and type
ordering, relative source maps, fixed dependency lock/compiler/flags, no timestamps
or absolute source paths in emitted artifacts. Prove two clean roots produce matching
artifacts later; cached build reuse is not that proof.
