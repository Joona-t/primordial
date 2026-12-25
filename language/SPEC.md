# Primordial Core 0.1 — executable semantics

Status: experimental reference interpreter; not a general-purpose language.

## Source grammar

```ebnf
program   = "task", identifier, "effects", "[", [effect, {",", effect}], "]",
            "{", {statement}, "return", identifier, ";", "}" ;
statement = "let", identifier, "=", ["require"], identifier,
            "(", [argument, {",", argument}], ")", ";"
          | "checkpoint", ";" ;
argument  = identifier | json_string ;
effect    = identifier, ".", identifier ;
```

Identifiers are ASCII letters/underscore followed by letters/digits/underscore.
Strings use JSON escapes and may contain Unicode; raw newlines are invalid.
`#` starts a line comment outside strings. Source limits: 1 MiB UTF-8 and 1,000
statements including return/checkpoints. Every task has exactly one final return.
No arbitrary host expressions, imports, interpolation, or code evaluation.

## Types and builtins

| Operation | Signature | Required effects |
|---|---|---|
| remember | Text → Artifact<Text> | store.write |
| derive | Artifact<Text> → Artifact<Text> | store.read, store.write, model.call |
| compact | Artifact<Text> → Recovery<Text> | store.read |
| recover | Recovery<Text> → Outcome<Artifact<Text>> | store.read |
| publish | Artifact<Text> → Receipt | store.read, outbox.write |
| absent | Text × Text → Knowledge<Text> | none |

`absent(state, reason)` requires a literal canonical Primordial absence state and
a nonempty literal reason. It is an opaque absent value: no implicit coercion to
Text or Artifact exists. `remember("")` is present empty text. Full collections,
pattern matching and absence composition are deferred.

Bindings are immutable and unique, including task keywords. Arguments must be
defined before use. `compact(x)` consumes the binding `x`; further use (including
return) is rejected. The runtime retains its artifact in durable storage. This is
explicit eviction of one language binding, not an LLM context-window operation or
an erasure guarantee for Python process memory.

`require recover(h)` unwraps a successful outcome. A failed outcome terminates the
run with a structured diagnostic before downstream actions. Without `require`, an
outcome may be returned to the host but cannot be used as an Artifact. There is no
claim of exhaustive matching until a match construct is actually implemented.

## Authority

The checker rejects unknown/duplicate effects and any call whose effects are not
declared by its task. The host independently supplies grants; all task-declared
effects must be granted before the interpreter opens or creates a store. A task
cannot widen its authority. The only publication target in 0.1 is the SQLite local
outbox. Source code cannot choose filesystem paths or network endpoints.

The interpreter, selected host adapter, source file, and store owner are trusted.
There is no OS sandbox, resource-scoped capability type or hostile-adapter isolation.
The host journal/store need internal writes even for a source task with no effects;
effect declarations describe source-visible operations, not interpreter bookkeeping.

## Artifact identity and provenance

Artifact IDs are `sha256:` followed by the SHA-256 digest of canonical JSON:
`{"text": <text>, "sources": [<direct source IDs>]}`. Canonical encoding uses sorted
keys, compact separators, ASCII escapes, and UTF-8 bytes. The store keeps the exact
envelope. Loading checks the digest, schema, source availability and integrity of
the full reachable source graph. Cycles, missing rows, malformed content and hash
mismatches fail closed. Identical content and source lists deduplicate.

`derive` records its input artifact as a source; model text cannot supply refs.
`compact` verifies evidence before producing a handle. `recover` verifies it again
at use time and returns a typed failure if unavailable. A source can be deleted by
the store owner after checking; guarantees apply at the transaction boundary, not
forever. Provenance establishes lineage, not semantic truth or summary fidelity.

## Persistence and interruptions

A run binds a host-chosen ID to exact source bytes, language version, and adapter
identity. Changing source or adapter under that run ID fails. Grants are rechecked
on every invocation. Successful steps have ordered receipts; replay reconstructs
bindings from those receipts without executing completed operations again.

SQLite `BEGIN IMMEDIATE` transactions serialize step completion. Local publication
and its step receipt commit together; publication has a unique `(run_id, step)` key.
An interrupted precommit operation rolls back, and a committed operation is replayed.
This guarantee applies to this local outbox, not an external delivery service.

Model calls have a committed `pending` intent before the host adapter is invoked.
Receipt and derived artifact are committed together afterward. If the process or
adapter fails between intent and receipt, later invocations raise
`E_EFFECT_UNCERTAIN`. They do not retry or invent success. A second concurrent runner
also stops at the pending intent. Reconciliation is deliberately not implemented;
retain the database for investigation rather than deleting the pending row.

The built-in `extractive-stub-v1` adapter returns a deterministic prefix of input.
It is an offline model *simulation*, not live inference. External calls are absent.

`checkpoint;` pauses once when first reached and journals that pause. The next
invocation skips that checkpoint and continues. `--stop-after N` stops after N total
completed statements (including checkpoints/return); omit it to resume. Natural
checkpoint/return semantics take precedence. A run is complete only after return.

## Diagnostics / CLI

`PYTHONPATH=language python3 -m primordial check FILE [--json]`

`PYTHONPATH=language python3 -m primordial run FILE --store PATH --run-id ID
--allow store.read,store.write,model.call,outbox.write [--stop-after N] [--json]`

`PYTHONPATH=language python3 -m primordial inspect --store PATH --run-id ID [--json]`

JSON diagnostics contain stable `code`, `message`, `line`, and `column`. Check and
run return 0 on success/pause, 1 on a language/runtime diagnostic; argument parsing
uses exit 2. Inspect is read-only and must not create an absent database.

## What 0.1 does not establish

No formal soundness theorem, general type inference, proof kernel, automatic truth
verification, public network delivery, native-speed claim, package ecosystem,
multi-agent scheduling, full replay of external worlds, or demonstrated improvement
in live agent task success. These require separate design and evidence.

## IR v1 (experimental, not a native executable)

`compile FILE --output FILE.pir` lowers checked source to a binary stream. `verify
FILE.pir` checks it in Python; `native/checker.rs` independently checks the same
stream. Source execution also verifies the lowered IR before opening the store.
The interpreter executes its typed source representation, not a `.pir` file.

Header: four bytes `PRM\x01`, then an unsigned 8-bit effect mask and unsigned 16-bit
instruction count. All multibyte integers are little-endian. Effect bits 0–3 are
store.read, store.write, model.call, outbox.write; other bits are invalid.

Instruction: unsigned 8-bit opcode, unsigned 8-bit require flag (0 or 1), unsigned
8-bit argument count, then arguments. Opcodes 0–7 are remember, derive, compact,
recover, publish, absent, checkpoint, return. Argument tag 0 is an unsigned 32-bit
byte length followed by UTF-8 text. Tag 1 is an unsigned 16-bit instruction index
referring to an earlier bound result. Checkpoints have no binding.

Verifiers infer types; no caller-supplied result type is trusted. They enforce the
same builtin signatures/effects, consumption and require rules, and exactly one
final return. Source names/comments are erased. Limits: 2 MiB IR, 1 MiB text literal,
1–1,000 instructions. Invalid UTF-8, unknown flags/tags/opcodes, forward refs,
consumed operands, trailing data and malformed absence literals are rejected.

IR is not authenticated and contains literal evidence in plaintext. Host grants are
still required at execution; an IR effect mask is never authority. Source identity
for journal resumption remains the original UTF-8 source hash. A future IR executor
must bind its exact bytes/version/adapter to execution identity separately.
