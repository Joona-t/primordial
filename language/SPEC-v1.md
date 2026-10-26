# Primordial general semantics 1

This specification defines the reference general core. v0.1 remains a separate
compatible finite grammar. General source starts with `module name;`.

## Syntax and concept inventory

```
module example;
import utilities;
record Entry { title: Text, hits: I64 }
union Result<T> { Found(T), Missing(Text) }
fn identity<T>(value: T) -> T { return value; }
fn hits(entry: Entry) -> I64 { return entry.hits; }
task main(input: List<I64>) -> I64 effects [] {
  let first: I64 = input[0];
  return identity<I64>(first);
}
```

ASCII identifiers (record/union names start uppercase), JSON strings (Unicode scalar values), decimal I64 literals,
`#` comments. Public declarations, type parameters, function parameters, local bindings, pattern
bindings and user union constructors cannot shadow builtin types, functions or
constructors. Record field labels remain in their nominal record namespace. Imports
are host-rooted logical names (`a.b` resolves `a/b.prm`) and qualified source names
use `a.b::function` / `a.b::Type`. All declarations are exported. Cycles, escapes,
symlink escapes and mismatched module declarations reject. A closure hash commits
to exact bytes and logical module names, independently of directory location.

`primordial lock FILE [--root R]` writes `primordial.lock`: canonical JSON naming each
module's relative path, byte count, SHA-256 and imports, plus the closure hash and a
hash of the lock itself. `check`, `run` and `compile` accept `--lock PATH` and verify
every locked module on disk before loading, before any store is opened and before any
native build: a changed module is E_LOCK_MISMATCH, a missing one E_LOCK_MISSING, a path
or symlink leaving the root E_LOCK_ESCAPE, two entries on one file E_LOCK_COLLISION,
and a lock whose own hash or paths are inconsistent E_LOCK_INVALID. The lock holds no
absolute paths, so two copies of a package produce identical locks.

Durable stores carry SQLite `user_version` 1 (v0.1 workflows) or 2 (general programs);
engines refuse the other and never migrate on open. `primordial store-info --store S`
describes a store read-only. `primordial migrate --store S --to meta-1` is the only
supported upgrade: after an online backup it adds, in one transaction, `store_meta`
(declared schema, format, semantics) and `store_migrations` (receipts); `user_version`
is unchanged so every engine keeps reading the store. Unknown versions, unknown declared
semantics or unknown migration names reject before any write; an interrupted migration
rolls back and the next attempt completes with exactly one receipt.

Expressions: literals (`true`, `false`, integers, strings, `unit`), immutable names,
exact named records `Entry { title: "x", hits: 1 }`, union constructor `Found<I64>(3)`,
function calls with explicit generic arguments, lists, projection, list indexing,
unary `-` / `!`, arithmetic/comparison/boolean operators, `if ... { return ...; }
else { return ...; }`, and exhaustive `match` expressions. A block contains zero or
more `let name[: Type] = expression;` and exactly one final `return expression;`.
No assignment, runtime reflection, macros, implicit casts or implicit unwrap.

Union pattern: `Found(value) => expression`. List patterns: `[] => expression` and
`[head, ..tail] => expression`. Bool patterns: `true` / `false`. Pattern form is checked against the scrutinee: list
syntax only matches List, Bool literals only match Bool, and constructor patterns
only match nominal unions. User union constructors named nil/cons are allowed, but
are distinct from the internal list case names. Every constructor
must occur once; duplicate, missing, wildcard/unreachable patterns reject. Match
arms have one common type. Nested matches eliminate nested values explicitly.

## Typing and evaluation judgments

Types are `I64`, `Bool`, `Text`, `Unit`, `List<T>`, nominal records/unions, builtin
`Outcome<T>` (`Ok(T)`, `Err(Text)`), and opaque host types `Artifact<T>`, `Recovery<T>`,
`Receipt`. Type variables only occur under their declared generic binder.

Judgment `Gamma; Sigma; E |- e : T`: a variable has its environment type; literals
have their scalar type; lists require all members equal T (empty lists require a
context type); records require exactly all declared fields and substitution of all
nominal type parameters; projections require an actual record field. Calls require
exact arity and exact substituted parameter types, and callee effects subset E.
Pure `fn` has E empty; `task` has its declared effect set. Both have explicit
parameter/return types. Outcome has no coercion: only exhaustive match exposes its
success value. Each branch receives fresh lexical bindings; duplicate names within
one block reject, nested shadowing is permitted. General values are immutable.

Evaluation `rho; H; budget |- e => v`: evaluate operands/arguments/record fields
left-to-right, invoke functions under parameter bindings and fresh local scope,
select exactly one branch, and evaluate only selected match arm. Boolean &&/||
short circuit. Each expression and call consumes fuel; exhaustion and recursion
limits produce E_BUDGET/E_RECURSION rather than unbounded host execution.

I64 is signed64 [-9223372036854775808,9223372036854775807]. Arithmetic is checked;
overflow is E_OVERFLOW, division by zero E_DIV_ZERO. Quotient truncates toward0,
remainder equals a-q*b; min/-1 overflows (including remainder). Unary negation of
min overflows. Comparison of scalars uses exact types, no bool/int coercion. Text
comparison uses Unicode scalar lexicographic order. Text length counts Unicode
scalars. List index is nonnegative and in bounds, otherwise E_BOUNDS.

Errors carry stable code/message/line/column; general errors also retain source
module via the AST token. Evaluation never evaluates Python source. Host callback
results are checked against their declared runtime type; opaque host references
remain the host's authority/integrity responsibility. Source cannot construct them.

## Effects and memory

Host supplies intrinsic signatures and grants independently. Declared effects are
requirements, not grants. Callback is invoked with operation, evaluated typed args,
dynamic address and declared effects. The address commits to call stack, lexical
source callsite and invocation occurrence. Source/module closure and runtime input
must be pinned by durable runtime. Replayed observations are host responsibilities.

`compact` in the general core issues a Recovery handle without consuming bindings
or deleting artifacts. General immutable references may be aliased; this operation
cannot revoke aliases and makes no eviction or memory-savings claim. v0.1 binding consumption remains
unchanged. Host validates transitive evidence at each use. General source values
cannot fabricate artifact lineage or authority.

## Orthogonal absence

Knowledge: Known / Unknown / Invalid. Storage: Resident / Recoverable / Missing.
Access: Allowed / Withheld. These are independent nominal union axes in builtin
`State { knowledge: Knowledge, storage: Storage, access: Access }`. Present empty
Text remains ordinary known data. `state_join(a,b)` is conservative composition:
Invalid dominates Unknown dominates Known; Missing dominates Recoverable dominates
Resident; Withheld dominates Allowed. All18 combinations (3x3x2) are represented. `state_available(s)` is true exactly for Known,Resident,
Allowed. Access denial never implies missing storage or unknown knowledge. No state
implicitly converts to Text/Artifact. Recovery and observation can explicitly produce
new states; join does not claim to recover data. Functions are standard pure helpers.

## Small-core guide

Write pure typed functions first. Represent alternative results with a union and
match every case. Keep text/list algorithms in reusable functions/modules. Declare
host operations only in tasks; pass authority from host configuration. Use Outcome
for recoverable failures. Inspect a diagnostic and repair its named type/field/case;
do not add unchecked escapes. See the conformance tests for each negative example.

## Composition tables and boundary encodings

State composition applies each table independently (symmetric rows/columns):

| Knowledge join | Known | Unknown | Invalid |
|---|---|---|---|
| Known | Known | Unknown | Invalid |
| Unknown | Unknown | Unknown | Invalid |
| Invalid | Invalid | Invalid | Invalid |

| Storage join | Resident | Recoverable | Missing |
|---|---|---|---|
| Resident | Resident | Recoverable | Missing |
| Recoverable | Recoverable | Recoverable | Missing |
| Missing | Missing | Missing | Missing |

| Access join | Allowed | Withheld |
|---|---|---|
| Allowed | Allowed | Withheld |
| Withheld | Withheld | Withheld |

Host JSON scalars/lists map exactly to types; booleans never count as I64. Records
encode as `{"$type":"module::Record<T>","fields":{...}}`; unions as
`{"$type":"module::Union<T>","tag":"Variant","values":[...]}`. Builtin names have
no module prefix. Extra fields, wrong tags/arity/types and invalid Unicode reject.
Opaque handles cannot enter through program input JSON, even nested in containers.
Only registered host operations create them; the host checks integrity on use.

Lists are bounded to1000000 items and text values to16MiB UTF-8; nesting depth128.
Concatenation/join/split reject oversized allocation before building an unbounded
output (temporary Unicode encoding can still allocate at most4bytes/scalar). These
are reference limits, not performance or memory-isolation guarantees. Language fuel
counts expressions/calls; host time/memory control remains a separate boundary.

## Repair guide and feature inventory

The syntax introduces ten concept families: scalar expressions; immutable lexical
bindings; typed functions/tasks; nominal records; tagged unions/Outcome; lists;
first-order generic parameters; exhaustive match/if; closed modules; declared effects.
Orthogonal absence uses ordinary builtin record/union types, with standard helpers.
Text/list primitives are library operations, not extra syntax. This is a disclosed
inventory, not a measured claim of equality with Go.

| Failure | Repair |
|---|---|
| E_TYPE expected I64, received Text | Supply an integer or explicitly parse text and match its Outcome |
| E_EXHAUSTIVE missing Err | Add an Err arm and choose explicit failure behavior |
| E_FIELDS | Supply exactly the nominal record's fields with their declared types |
| E_TYPE_ARITY | Supply the declared explicit generic type arguments |
| E_EFFECT_MISSING | Move the call into an appropriately declared task; host grants remain independent |
| E_IMPORT | Use the logical module path under the host root; fix the module declaration |
| E_LOCK_MISMATCH / E_LOCK_MISSING / E_LOCK_ESCAPE | A locked module changed, vanished or escaped the root; review the change, then `primordial lock FILE --update` only if it is intended |
| E_STORE_SCHEMA / E_STORE_SEMANTICS on `migrate` | The store's version or declared semantics is not one this implementation knows; nothing was changed. Inspect with `primordial store-info` |
| E_INPUT_OPAQUE | Obtain the artifact/child through a granted host operation, not fabricated JSON |

Public walkthrough: check `examples/general/collections.prm`, run with
`--inputs '{"input":[1,2,3]}'`, then change one input to `true` to observe
E_INPUT_TYPE; restore I64 input and the same source runs again. Native build and
editor instructions are supplied by their later roadmap owners.
