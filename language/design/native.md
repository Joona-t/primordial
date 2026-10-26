# Native semantics1 implementation and shared ABI

Status: design frozen for initial implementation; no acceptance claim. Research and
plan are in native/research.md and native/plan.md. Existing semantic identity and
legacy boundaries are unchanged pending explicitly reviewed registry versioning.

## Source/resource and module ownership

All shipped Rust sources/manifest/lock live under `primordial/native_src/` so later
wheel installation can resolve them through importlib.resources. Generated projects
contain only deterministic generated source and path/dependency pins, no source
paths/timestamps/user identifiers embedded as executable Rust identifiers.

Native owner: general_ir.py, native_backend.py, __main__.py native routing;
native_src Cargo.toml/Cargo.lock/lib.rs, ir.rs, verify.rs, diagnostic.rs, value.rs,
types.rs, codec.rs, execution.rs, cli.rs, bin/checker.rs; generated compiled functions;
test_native_general*.py.
Reserved helper A: durable.rs, capabilities.rs, artifacts.rs, mailbox.rs and native
journal/state/outbox tests. Reserved helper B: process.rs, providers.rs, children.rs,
foreign.rs, mcp.rs, http.rs, registry identity/version integration and tests. Helpers
must coordinate shared ABI additions rather than changing other owned modules.
No helper writes until assigned by parent.

## Shared Rust ABI (implementation names)

`diagnostic::{Diagnostic, Control, NResult<T>}`:
- Diagnostic public code/message:String, line/column/offset:usize, module:Option<String>;
  `Diagnostic::new(code,message)` has no location; `.at(&Span)` attaches one.
- `Control::Error(Diagnostic)` / `Control::Pause`; `NResult<T>=Result<T,Control>`.
  Host error locations are preserved, not silently replaced by caller positions.
- `ir::Span {module:String,line:usize,column:usize,offset:usize}` counts scalars.

`types::Type {name:String,args:Vec<Type>}` with Display as canonical type text and
substitute(&HashMap<String,Type>). Values `value::Val=Arc<Value>`; Value variants
I64(i64),Bool(bool),Text(Arc<str>),Unit,List(ListValue),Record(Type,BTreeMap<String,Val>),
Union(Type,String,Vec<Val>),Opaque(Type,String). ListValue stores Arc<Vec<Val>>,start,len;
cloning a Val or list tail is O(1). Serialization traverses only visible list range.
`value::to_json(&Val)->serde_json::Value`; checked decoding receives Type and verified
program metadata and preserves exact reference JSON encodings/limits/opaque rules.

Host integration intentionally uses stable JSON values rather than native internal
layout: `execution::Host: Send { fn invoke(&mut self, op:&str,args:&[serde_json::Value],
address:&str,effects:&[String])->NResult<serde_json::Value>; }`. Host trait does not
own syntax interpretation. Generated direct code invokes `Context::intrinsic` only
for a statically checked signature. It validates the host result against instantiated
return Type before exposing it to source. Host absence raises E_HOST_REQUIRED.

`execution::Context<'a>` contains verified program metadata, remaining fuel and
max_depth, optional `&'a mut dyn Host`. Generated functions have convention
`fn f_N(ctx:&mut Context,types:&[Type],args:&[Val],path:&str,depth:usize)->NResult<Val>`.
Each has fresh call occurrence counters, local shared values and direct branches.
Every expression/function invocation spends fuel at the original span; only selected
branches execute. Arguments evaluate before call occurrence allocation. Context has
`spend(&Span)`, `enter(depth,&Span)`, `intrinsic(name,args,tas,result,span,address,effects)`.
Root path is entry:<qualified name>; nested address appends module:scalar_offset:n.

Durable integration: helper A supplies `durable::DurableHost` implementing Host and
`DurableHost::open(program_identity:&serde_json::Value, options:&serde_json::Value)
->NResult<Self>`, `.finish(&serde_json::Value)->NResult<serde_json::Value>`,
`.paused()->serde_json::Value`, `.close()->NResult<()>`. `program_identity` contains
semantics,closure_hash,inputs,entry,adapter and optional foreign_registry exactly as
reference runtime. Options are explicit CLI host configuration, never source grants.
Helpers A/B may refine their constructor handshake in a reviewed follow-up while
keeping Context/Host boundary stable. Context releases borrow before finish/close.
Structured cleanup runs on completion, pause and error; DB lock never spans calls.

Codec helpers: `codec::canonical(&serde_json::Value)->String`, `digest(&Value)->String`
plain lowercase SHA256, `sha256(&[u8])->String`; artifact prefix is separately added.
Canonical hashing is Python ensure_ascii/sorted-key/compact compatible, including
finite host float formatting. Strict transport JSON decoding is a separate boundary.

## IR and trust boundaries

IR1 is bounded exact-field JSON with format/semantics, entry_module, exact module
sources/imports, nominal/function declarations, foreign extern signature requirements,
closure_hash and nodes. Nodes carry kind, span, claimed Type, kind-specific data and
ordered child nodes. Source spans are verified within bundled source bounds and
module names; claimed node types/resolved calls are checked against independently
derived types. Standard intrinsics/builtin types are independently declared in Rust.
Unknown externs reject unless explicit foreign_* signature requirements have legal
ABI types/effects; actual host registry must match those requirements at startup.
No IR-provided name becomes raw executable Rust. Generated names are numeric IDs;
source text data uses Rust byte arrays/escaped strings safely.

The verifier must derive lexical/type/effect/exhaustiveness properties, not merely
hash IR or rerun the Python checker. Direct compiled functions contain no AST walk.
Source-to-IR and IR-to-Rust correspondence, Rust toolchain, OS/SQLite/provider/foreign
boundary remain in the TCB. A small-core proof does not prove this whole compiler.

### Exact invalid host-value boundary decision (2026-10-26)

Native CLI entry JSON uses the reference's last-key-wins behavior for duplicate
object keys. IR and foreign protocol decoders still reject duplicates. Native
rejects nonfinite numeric spellings (`NaN`, `Infinity`, `-Infinity`) and unpaired
surrogates at parse stage with `E_INPUT`, before opening a store or invoking any
operation. These values cannot be Primordial typed scalar inputs. The reference
Python decoder accepts them first, then reports `E_INPUT_TYPE` during typed value
validation and may retain an empty failed-run row when durable execution was
requested. Existing reference behavior and such rows are preserved. The native
port does not emulate that incidental malformed-value journal creation. This is
an explicit host decoding boundary, not an exemption for any valid typed input,
source construct, arithmetic error, effect ordering, or recovery behavior.

Native diagnostic source IDs are relocation-stable logical references:
`primordial-source://<closure_sha256>/<module/path>.prm`. Embedded source bytes and
Unicode scalar spans accompany the compiled program; no original absolute source
path is required on the execution host.

The Cargo target defaults to the platform temporary cache under the current user
ID. `PRIMORDIAL_CARGO_TARGET_DIR` selects an explicit cache. A filesystem lock spans
generated Cargo compilation through copying the requested binary, because Cargo's
own lock alone does not protect the caller's copy after compilation completes.
The mission uses its existing readiness target only through this explicit option.

Native fuel and host call/output counters use unsigned 64-bit arithmetic with
checked admission. CLI decimal limits larger than u64::MAX are accepted and
saturated to u64::MAX; this is an accounting representation bound, not a lower
practical source/runtime limit. No feasible test exhausts 18,446,744,073,709,551,615
operations or output bytes. Negative and malformed limits fail structurally.
Build results identify the binary, generated source, executable IR and embedded
runtime resource tree by SHA-256, and report the actual rustc version. Cargo.lock
pins dependencies; compiler/linker/OS inputs are not claimed bit-reproducible.

### Codec and nested JSON implementation detail

serde_json is built with `float_roundtrip` so accepted finite JSON floats preserve
IEEE754 bits. Canonical formatting uses pinned Ryu1.0.23 for shortest/even-tie digits,
then applies Python's fixed/exponent thresholds and exponent spelling. Parser,
formatter, canonical sorting/ASCII escaping and the SHA implementation all remain
trusted code; known-answer and seeded stress tests are finite evidence.

The shared2048-container JSON bound applies before recursive decoding; disabling
serde's default128 bound permits valid deeply nested typed records and their journal
identity envelopes. Typed Primordial values retain their independent128-value-depth
bound. Journal/provider receipt decoding uses last-key-wins where reference does;
IR/foreign wire input keeps duplicate rejection. Deep recursive record and provider
metadata tests exercise actual compiled native processes.

Parent review retained this conservative finite counter saturation explicitly.
Native children share the parent's Budget/transactional reservations; there is no
source/CLI per-child numeric budget widening comparison. The Rust/JSON budget ABI
rejects calls=2**64 and output_bytes=2**100 before creating a store. Distinct oversized
host-ABI values are never collapsed into accepted child authority. Existing shared
child-budget tests admit one call and reject the competing second call at limit1.

Finite host deadlines must also fit the platform Rust Duration/Instant representation.
Astronomically large finite deadlines can reject E_BUDGET before store mutation
while the reference Python float deadline remains representable. This explicit
platform host limit does not alter source semantics or registry descriptor values.
Parent review retained it; host-deadline-boundary.json records1e300-second behavior.
