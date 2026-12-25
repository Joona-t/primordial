# Primordial general semantics 1

This specification defines the reference general core. v0.1 remains a separate
compatible finite grammar. General source starts with `module name;`.

## Syntax and concept inventory

```
module example;
import utilities;

record Entry { title: Text, hits: I64 }

union Result<T> { Found(T), Absent(Text) }

union Item { Product(Text, I64), Note(Text) }

fn identity<T>(value: T) -> T {
  return value;
}

fn hits(entry: Entry) -> I64 {
  return entry.hits;
}

fn cents(item: Item) -> I64 {
  return match item {
    Product(name, price) => price,
    Note(text) => 0
  };
}

fn sign(n: I64) -> I64 {
  return if n < 0 {
    return -1;
  } else {
    return 1;
  };
}

task main(input: List<I64>) -> I64 effects [] {
  let first: I64 = input[0];
  return identity<I64>(first);
}
```

The example is in canonical layout (`primordial fmt --check` passes on it; see the
formatter paragraph at the end). Each construct has one spelling: comma-separated
lists (list literals, record fields and literals, union cases, parameters, arguments,
type parameters and arguments, effects, pattern bindings, match arms) take no trailing
comma (E_PARSE), an integer literal is `0` or starts with a nonzero digit (`007` is
E_PARSE "Integer literal has a leading zero", the rule `parse_i64` applies to text), and
a match arm's body is an expression or a block `Found(value) => { let …; return …; }`.
A block holds zero or more `let` lines and exactly one final `return`, so `if` is an
expression and not a statement: both branches are blocks, `else` is required, and the
`if` itself is returned or bound (`return if n < 0 { return -1; } else { return 1; };`
as in `sign` above, or `let label: Text = if … { return …; } else { return …; };`). A
block that begins with `if` is E_PARSE "Expected 'return', found 'if'", a branch written
as a bare value (`{ 1 }`) is E_PARSE "Expected 'return', found '1'", and an `if` without
`else` is E_PARSE "Expected 'else', found ';'". A union constructor declares zero or more
positional fields (`Product(Text, I64)`, `Note(Text)`, `Read()`); the value is built with
that many arguments (`Product(name, 199)`) and the pattern binds exactly that many names
(`Product(name, price)`; another count is E_ARITY "Pattern payload arity mismatch").

ASCII identifiers (record/union names start uppercase), JSON strings (Unicode scalar values), decimal I64 literals,
`#` comments. Public declarations, type parameters, function parameters, local bindings, pattern
bindings and user union constructors cannot shadow builtin types, functions or
constructors (E_DUPLICATE): the types `Outcome`, `State`, `Knowledge`, `Storage`,
`Access`, `BoardEntry`, `ChildScope`, `ReadyChild`, `Artifact`, `Recovery`, `Child`,
`Receipt`, the constructors `Ok`, `Err`,
`Known`, `Unknown`, `Invalid`, `Resident`, `Recoverable`, `Missing`, `Allowed`,
`Withheld`, and the builtin functions tabulated below (so a user union cannot have a
`Missing` case; the example above says `Absent`). Record field labels remain in their
nominal record namespace. Imports are host-rooted logical names (`a.b` resolves
`a/b.prm`) under the package root: `--root R` when given (`check`, `run`, `compile`,
`lock`, `fmt`, `trace --source`), otherwise the directory of the entry file, so a
single-directory program needs no `--root`. The entry file must lie under the root
(E_IMPORT "Entry source escapes package root"). An import that resolves to no file
under the root is E_IMPORT "Missing or escaping module", reported at line 0 without
the module's name: check each `import` against `<root>/a/b.prm`, and check `--root`
itself, since passing the entry's parent directory as the root moves every lookup
(`--root app/..` with `app/ledger.prm` importing `money` looks for `money.prm` beside
`app/`, not inside it). A file found under the right path but declaring another name
is E_IMPORT "Expected module a.b, found c". Qualified source names use
`a.b::function` / `a.b::Type`. All declarations are exported. Cycles, escapes,
symlink escapes and mismatched module declarations reject. A closure hash commits
to exact bytes and logical module names, independently of directory location.

`primordial lock FILE [--root R]` writes `primordial.lock`: canonical JSON naming each
module's relative path, byte count, SHA-256 and imports, plus the closure hash and a
hash of the lock itself (`--output PATH` places it elsewhere; a differing lock at the
path is E_LOCK_EXISTS unless `--update`). `check`, `run` and `compile` accept
`--lock PATH` and verify every locked module on disk before loading, before any store
is opened and before any native build: a changed module is E_LOCK_MISMATCH, a missing
one E_LOCK_MISSING, a path or symlink leaving the root E_LOCK_ESCAPE, two entries on one
file E_LOCK_COLLISION, and a lock whose own hash or paths are inconsistent
E_LOCK_INVALID. For `run` with `--store S --run-id R` the lock is required whenever R
does not yet exist in S: without `--lock` the run is E_LOCK_REQUIRED ("A new durable
run identity requires --lock with a verified lockfile; run R does not exist in this
store and nothing was created"), judged after grants and inputs and before the store is
opened or created. Resuming or replaying an existing R, `check`, `run` without a store
and `compile` keep the lock optional. v0.1 workflows take no lock (`--lock` is
E_ARGUMENT). A compiled native binary applies the same rule with the same codes and
messages (one exception: an unreadable lockfile path is E_LOCK_MISSING on both engines,
but after "Lockfile cannot be read: " each engine prints its own OS error text): its
`--lock PATH` verifies the lockfile's integrity (E_LOCK_MISSING, E_LOCK_INVALID,
E_LOCK_SCHEMA as above), compares each locked module's `bytes` and `sha256` with the
module source text embedded in the binary (E_LOCK_MISMATCH "Locked module X has
changed" otherwise), and requires the locked module set, `closure_hash` and entry to be
the closure the binary embeds (E_LOCK_MISMATCH "Closure hash differs from lock"
otherwise). The binary reads no module files: the files on disk were checked when `lock`
wrote the file and, with `compile --lock`, when the binary was built.
The lock holds no absolute paths, so two copies of a package produce identical locks.

Durable stores carry SQLite `user_version` 1 (v0.1 workflows) or 2 (general programs);
engines refuse the other and never migrate on open. `primordial store-info --store S`
describes a store read-only. `primordial migrate --store S --to meta-1` adds, after an
online backup and in one transaction, `store_meta` (declared schema, format, semantics)
and `store_migrations` (receipts), leaving `user_version` unchanged so every engine
keeps reading the store. `primordial migrate --store S --to swarm-2` is the additive
schema-2 migration for v1.2 Swarm Core blackboards: it refuses schema-1 stores
(`E_STORE_SCHEMA`), backs up the store, adds `g_boards` and `g_board_entries`, records
`extensions = swarm-2` in `store_meta` (composing cleanly with `meta-1` in either
order), and keeps `user_version = 2`; fresh stores opened for programs or capabilities
that enable `board.*` create `g_boards` and `g_board_entries` directly without
auto-creating `store_meta`, whereas unmigrated 11-table v1.1 stores fail board
operations with `E_STORE_MIGRATION_REQUIRED` until migrated. Unknown versions, unknown
declared semantics or unknown migration names reject before any write; an interrupted
migration rolls back and the next attempt completes with exactly one receipt.

`primordial trace --store S --run-id R [--source FILE [--root R]] [--show-bodies]
[--show-receipts] [--json]` is the read-only view of one run: the store is opened with
`mode=ro` (`immutable=1` for a WAL-mode store without a live WAL index, so no side file
is created; the output reports the mode and any side file SQLite had to create) and no
row is written, nothing evaluated or replayed. Status is derived
from rows: a recorded result is `complete` (with the Outcome tag as `ok`/`error`), an
intent without a receipt is `uncertain`, a trailing `checkpoint` is `paused`, and
anything else is `error` (the run stopped on a diagnostic or interruption; journals
hold no diagnostic text). Calls are listed in journal order with op, address, input
hash and a result summary; unreceipted intents are marked `UNCERTAIN`. Artifact,
outbox and reconciliation text and run inputs are hidden unless `--show-bodies`;
provider receipts and unreceipted intents have environment/argv-like, host-path and
credential-like fields redacted and URL queries stripped unless `--show-receipts`.
Source mapping requires the loaded program's closure hash to equal the run identity;
otherwise `source does not match this run` and no positions are given. Schema-1 stores
are traced by step with the same rules. The legacy `primordial inspect` reads schema-1
stores only and rejects a schema-2 store with E_STORE_SCHEMA; `primordial runtime-inspect
--store S --run-id R` dumps one schema-2 run.

Expressions: literals (`true`, `false`, integers, strings, `unit`), immutable names,
exact named records `Entry { title: "x", hits: 1 }`, union constructor `Found<I64>(3)`,
function calls with explicit generic arguments, `spawn callee(args...)` and
`spawn(scope_expr) callee(args...)` structured task/function spawns returning
`Child<R>` (requiring `task.spawn` plus the callee's effects, with optional
`scope_expr: ChildScope`), lists, projection, list indexing,
unary `-` / `!`, arithmetic/comparison/boolean operators, `if ... { return ...; }
else { return ...; }` (an expression whose two block branches have one common type;
there is no `if` statement), and exhaustive `match` expressions. A block contains zero or
more `let name[: Type] = expression;` and exactly one final `return expression;`.
No assignment, runtime reflection, macros, implicit casts or implicit unwrap.

Union pattern: `Found(value) => expression` (or `=> { let …; return …; }`), with one
binding per declared field: `Product(name, price) => price`, `Read() => "read"`. List
patterns: `[] => expression` and `[head, ..tail] => expression`. Bool patterns: `true` / `false`. Pattern form is checked against the scrutinee: list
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
limits produce E_BUDGET/E_RECURSION rather than unbounded host execution. The
entry invocation is depth0 and each nested call adds one; a call deeper than the
bound (default256) is E_RECURSION at the callee's declaration, so an entry task may
stand on256 nested function frames: `count(255)` recursing to `count(0)` completes
and `count(256)` does not. Hosts may lower the bound to1..256 (`depth_limit`,
`--depth-limit` on both engines); other values are E_BUDGET. Every engine reports the
language bound before any host stack limit: the reference raises its interpreter
recursion limit for the duration of one evaluation by a bound derived from the
program's expression nesting and restores it afterwards.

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

## Builtin functions and host operations

Every general program sees these names without an import, and user declarations
cannot shadow them (E_DUPLICATE). Pure builtins run in every engine and need no grant.
Host operations must appear in the calling task's `effects [...]` (E_EFFECT_MISSING
otherwise), are admitted against the host's grants at run time and are journaled by
the durable runtime; outside a durable run (`run` without `--store`) the first one
fails E_HOST_REQUIRED. Generic builtins take an explicit type argument
(`list_len<I64>(xs)`), as do the Outcome constructors `Ok<T>(value)` and `Err<T>(text)`.

| Pure builtin | Signature | Behavior |
|---|---|---|
| text_len | Text → I64 | Unicode scalar count |
| text_concat | Text × Text → Text | concatenation; a result over 16 Mi scalars is E_VALUE_LIMIT |
| text_contains | Text × Text → Bool | `text_contains(haystack, needle)` substring test |
| text_split | Text × Text → List<Text> | split on a nonempty separator (empty separator is E_ARGUMENT) |
| text_join | List<Text> × Text → Text | join with the separator |
| i64_text | I64 → Text | decimal rendering |
| parse_i64 | Text → Outcome<I64> | accepts `-?(0|[1-9][0-9]*)` within I64 (so `-0` is 0); otherwise Err "Invalid I64 text" or Err "I64 overflow" |
| list_len<T> | List<T> → I64 | length |
| list_push<T> | List<T> × T → List<T> | new list with the element appended |
| list_concat<T> | List<T> × List<T> → List<T> | concatenation; over 1000000 items is E_VALUE_LIMIT |
| list_get<T> | List<T> × I64 → Outcome<T> | element or Err "List index out of bounds" (the index expression `xs[i]` fails E_BOUNDS instead) |
| list_range | I64 × I64 → List<I64> | `[start, start + 1, ..., end - 1]` (empty when `end <= start`; over 1000000 items is E_VALUE_LIMIT) |
| state_join | State × State → State | conservative composition, tables below |
| state_join_all | List<State> → State | pessimistic fold of `state_join`; empty list returns `Known/Resident/Allowed` |
| state_merge | State × State → State | Belnap–Fitting epistemic observation merge (`Unknown < Known < Invalid`, `Missing < Recoverable < Resident`, conservative `Allowed < Withheld`) |
| state_merge_all | List<State> → State | epistemic fold of `state_merge`; empty list returns `Unknown/Missing/Allowed` |
| state_available | State → Bool | true exactly for Known, Resident, Allowed |

| Host operation | Signature | Required effects | Behavior |
|---|---|---|---|
| remember | Text → Artifact<Text> | store.write | stores the text; the handle is its content hash |
| artifact_text | Artifact<Text> → Text | store.read | loads the text after integrity and source-chain checks |
| derive | Artifact<Text> → Artifact<Text> | store.read, store.write, model.call | model job through the configured provider adapter (`--provider stub`, the offline extractive stub, by default; or `generic_cli`, `codex`, `gemini`, `openai_http`); the intent is journaled before the call; a provider failure before any response (`E_PROVIDER_*`: exit, timeout, output limit, malformed output) is re-issued in the same process up to `--max-provider-faults` more times (default 2), each journaled as a `provider-fault` marker row and counted against `--max-calls` (B2, 2026-11-04); a call without a receipt after that, or after a response, is `E_EFFECT_UNCERTAIN` for that run and is retried by the next run once the host that issued it is gone (the intent records its holder, pid and host token; each retry journals a marker row `<address>/retry/<n>` with the new holder; a live holder's call is never duplicated), one more attempt counted against `--max-calls` (the budget is the row count), unless `reconcile` supplied an observed receipt first; a child's recorded failed await is terminal |
| derive_try | Artifact<Text> → Outcome<Artifact<Text>> | store.read, store.write, model.call | fault-catching model call: retries transient pre-response `E_PROVIDER_*` faults like `derive`, but when `--max-provider-faults` is exhausted commits and replays `Err("<E_PROVIDER_*>")` deterministically instead of aborting the run |
| derive_on | Text × Artifact<Text> → Artifact<Text> | store.read, store.write, model.call | role-routed model call targeting a named role in `--providers-config` (`primordial-providers-1`) with per-role `model.call` scoping and durable SQLite per-role budgets; compatible with `--detached-calls` |
| derive_try_on | Text × Artifact<Text> → Outcome<Artifact<Text>> | store.read, store.write, model.call | fault-catching role-routed model call combining `derive_try` and `derive_on` |
| derive_typed_on<T> | Text × Artifact<Text> → Outcome<T> | store.read, store.write, model.call | role-routed generic non-opaque typed model call for any closed scalar, list, record, or union `T` (opaque handles reject with `E_TYPE`) |
| derive_i64 | Artifact<Text> → Outcome<I64> | store.read, store.write, model.call | typed model call (2026-11-04): the runtime appends "Reply with a single integer and nothing else." to the prompt and hands the provider a JSON schema for one object `{"answer": <integer>}` (per call, never part of the identity); the answer is validated either as that JSON object (strict JSON: `NaN` and `Infinity` reject) or as plain text `-?(0|[1-9][0-9]*)` within I64 after trimming exactly the language's whitespace set (space, tab, newline, carriage return, vertical tab, form feed; no other character), journals a rejected answer that will be re-issued as an `invalid-answer` marker (`<address>/retry/<n>`, text kept up to 4 KiB cut on a character boundary; every marker counts against `--max-calls`), while the last rejected answer, which is not re-issued, costs nothing and is recorded by the receipt (`shape`, `reason`, `answer_artifact`) and re-issues the call up to `--max-invalid-answers` more times in the same run (default 2), each counted against `--max-calls`; after that the result is `Err("E_MODEL_SHAPE")`; nothing is coerced; the raw answer is an artifact named in the receipt; replay returns the typed value |
| derive_bool | Artifact<Text> → Outcome<Bool> | store.read, store.write, model.call | as `derive_i64` with the tail "Reply with exactly true or false and nothing else." and a case-insensitive `true`/`false` |
| derive_choice | Artifact<Text> × List<Text> → Outcome<Text> | store.read, store.write, model.call | as `derive_i64` with the tail "Reply with exactly one of these words and nothing else: a, b, …"; the answer must equal one option, or match exactly one case-insensitively, and the option is returned; options must be nonempty, distinct and trimmed by the same whitespace set (`E_ARGUMENT`) |
| derive_typed<T> | Artifact<Text> → Outcome<T> | store.read, store.write, model.call | generic non-opaque typed model call for any closed scalar, list, record, or union `T` (types containing opaque handles reject with `E_TYPE`) |
| compact | Artifact<Text> → Recovery<Text> | store.read | recovery handle; nothing is evicted or deleted |
| compact_summary | Artifact<Text> × I64 → Artifact<Text> | store.read, store.write | creates a bounded `[primordial:compacted source=... chars=K/N] ...` summary artifact linked to the parent artifact in the provenance DAG (`max_chars < 0` is `E_ARGUMENT`) |
| recover | Recovery<Text> → Outcome<Artifact<Text>> | store.read | Err carries the diagnostic code when the artifact cannot be loaded intact |
| recovery_state | Recovery<Text> → State | store.read | observes `Known/Recoverable/Allowed` when intact, `Invalid/Missing/Allowed` on integrity mismatch, or `Unknown/Missing/Allowed` when absent |
| publish | Artifact<Text> → Receipt | store.read, outbox.write | appends the text to the local SQLite outbox in the same transaction as its receipt |
| checkpoint | → Unit | none | pauses the run: the CLI prints `"status": "paused"` and exits 0; the identical invocation resumes after it and on replay it returns Unit; unjoined children are E_CHILD_UNJOINED |
| read_text | Text → Outcome<Text> | file.read | reads the host file resource of that name (capabilities `files` under `root`); Err "E_FILE_READ" when it cannot be read, Err "E_LIMIT" over 1 MiB |
| state_get | Text → Outcome<Text> | state.read | value under the key or Err "E_STATE_MISSING" |
| state_observe | Text → State | state.read | observes `Known/Resident/Allowed` when present, `Unknown/Missing/Allowed` when absent, or `Unknown/Missing/Withheld` (without querying storage) when scoped authority withholds the key |
| state_version | Text → I64 | state.read | current version of the key; 0 when absent |
| state_put | Text × Text × I64 → I64 | state.write | `state_put(key, value, expected_version)` writes only when the current version equals the expectation and returns the new version; otherwise runtime E_VERSION_CONFLICT |
| spawn_derive | Artifact<Text> → Child<Artifact<Text>> | store.read, store.write, model.call, task.spawn | starts a structured child derivation under the host's child grants |
| await_derive | Child<Artifact<Text>> → Outcome<Artifact<Text>> | task.join | joins the child once; Err carries the child's diagnostic code |
| cancel_child | Child<Artifact<Text>> → Unit | task.cancel | durable cancellation of the child |
| await_child<T> | Child<T> → Outcome<T> | task.join | joins an arbitrary `spawn` child once, atomically recording `<spawn_addr>/terminal` in `g_events` so crash/replay never re-executes completed children |
| await_all<T> | List<Child<T>> → List<Outcome<T>> | task.join | joins every child in order (duplicate handles reject with `E_CHILD_DUPLICATE`), committing per-child terminal markers atomically |
| await_any<T> | List<Child<T>> → Outcome<ReadyChild<T>> | task.join | returns the first settled child as `Ok(ReadyChild { index, value })` (`Err("E_CHILD_EMPTY")` on empty list), consuming only that child while siblings stay live |
| cancel_task<T> | Child<T> → Unit | task.cancel | durable cancellation of an arbitrary `spawn` child |
| cancel_all<T> | List<Child<T>> → Unit | task.cancel | durable cancellation of a list of `spawn` children |
| board_post<T> | Text × Text × Text × T → I64 | board.write | `board_post<T>(board, author, kind, payload)` appends a typed entry (payload may hold verified `Artifact<Text>` provenance handles, never `Child`), returning monotonic `seq`; incompatible board types reject with `E_BOARD_TYPE`, full capacity with `E_BACKPRESSURE`, unmigrated v1.1 stores with `E_STORE_MIGRATION_REQUIRED` |
| board_read<T> | Text × I64 × I64 → List<BoardEntry<T>> | board.read | `board_read<T>(board, since_seq, limit)` reads typed entries after `since_seq` deterministically via `g_events` |
| board_wait<T> | Text × I64 × I64 → Outcome<List<BoardEntry<T>>> | board.read | `board_wait<T>(board, since_seq, timeout_ms)` waits via condition-variable wakeup for entries after `since_seq`, returning `Ok(entries)` or `Err("E_BOARD_TIMEOUT")`, journaled for deterministic replay |
| board_seq | Text → I64 | board.read | returns the board's current highest committed sequence number (`0` when empty) |
| board_observe | Text → State | board.read | observes `Known/Resident/Allowed` when populated, `Unknown/Missing/Allowed` when empty, or `Unknown/Missing/Withheld` without querying SQLite when scoped authority withholds the board |
| mailbox_version | Text → I64 | mailbox.read | version of the named mailbox |
| mailbox_send | Text × Text × Artifact<Text> × I64 → I64 | mailbox.send, store.read | `mailbox_send(mailbox, message_id, artifact, expected_version)` returns the sequence number; identical id and evidence deduplicate, conflicting evidence, stale versions and full capacity reject |
| mailbox_receive | Text × I64 → Outcome<Artifact<Text>> | mailbox.receive, store.read | `mailbox_receive(mailbox, expected_version)` consumes the next message or returns Err "E_MAILBOX_EMPTY" |

`Artifact<T>`, `Recovery<T>`, `Child<T>` and `Receipt` are opaque host handles: source
cannot construct them and program input JSON cannot carry them (E_INPUT_OPAQUE). For
`state.*`, `mailbox.*`, `board.*` and `file.read` the grant resource is the operation's
first argument; for `model.call` the resource is the role name (`default` or the target
role from `--providers-config`); every other effect is admitted on the resource
`default`. `--allow` grants every resource of the named effects; `--capabilities FILE`
lists resources per effect, fixes mailbox and board capacities (a mailbox without one
is E_SCOPE; `boards` defaults to 10000), maps file resources, and defines non-widening
`child_profiles` checked against root grants (`E_DELEGATION`).
Typed foreign endpoints registered through `--foreign-registry` are additional host
operations whose names and signatures come from that host file, not from this table.

## Orthogonal absence and dual bilattice

Knowledge: Known / Unknown / Invalid. Storage: Resident / Recoverable / Missing.
Access: Allowed / Withheld. These are independent nominal union axes in builtin
`State { knowledge: Knowledge, storage: Storage, access: Access }`. Present empty
Text remains ordinary known data. `state_join(a,b)` and `state_join_all(xs)` perform
conservative (pessimistic) composition (empty fold identity `Known/Resident/Allowed`):
Invalid dominates Unknown dominates Known; Missing dominates Recoverable dominates
Resident; Withheld dominates Allowed. `state_merge(a,b)` and `state_merge_all(xs)`
perform Belnap–Fitting epistemic observation merge (empty fold identity
`Unknown/Missing/Allowed`): `Unknown < Known < Invalid`, `Missing < Recoverable < Resident`,
while Access stays conservative (`Allowed < Withheld`) so confidentiality never widens.
All18 combinations (3x3x2) are represented. `state_available(s)` is true exactly for Known,Resident,
Allowed. Access denial never implies missing storage or unknown knowledge. No state
implicitly converts to Text/Artifact. Recovery and observation can explicitly produce
new states; join and merge do not claim to recover data. Functions are standard pure helpers.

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
`{"$type":"module::Union<T>","tag":"Variant","values":[...]}` with one `values`
member per constructor field in declaration order
(`{"$type":"example::Item","tag":"Product","values":["milk",199]}`; `"values":[]` for
a field-less constructor; a wrong count is E_INPUT_TYPE). Builtin names have
no module prefix. Extra fields, wrong tags/arity/types and invalid Unicode reject.
Opaque handles cannot enter through program input JSON, even nested in containers.
Only registered host operations create them; the host checks integrity on use.

Lists are bounded to1000000 items and text values to16MiB UTF-8; nesting depth128.
A host input file (`--input-file`, reference CLI and compiled binary alike) is bounded
to 16 MiB (16 × 1048576 bytes): a file of exactly that size is read and one byte more
is E_LIMIT ("Host input file exceeds 16 MiB") before any store is opened; source, IR,
literal, provider and host configuration file limits are separate and unchanged.
Host input JSON (`--inputs` and `--input-file`) is parsed identically by both engines:
more than 2048 open containers (the outer object counts), a non-finite number (`NaN`,
`Infinity`, `1e999`) or a lone surrogate escape is E_INPUT ("Inputs must be valid JSON")
before the typed check, and a duplicate key keeps its last value.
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
| E_TYPE expected I64, received Text | Supply an integer or explicitly parse text and match its Outcome. At a binary operator the message names the right operand's type as expected and the left operand's as received, and points at the operator: `copies - who` with `copies: I64` and `who: Text` is "Expected Text, received I64" at the `-`, which reads as blaming `copies` although `who` is the odd operand; check both operands |
| E_PARSE "Expected 'return', found 'if'" | `if` is an expression: write `return if c { return a; } else { return b; };` (or bind it with `let`); a block holds only `let` lines and one final `return` |
| E_ARITY "Pattern payload arity mismatch" | Bind one name per declared constructor field (`Product(name, price)` for `Product(Text, I64)`) |
| E_EXHAUSTIVE missing Err | Add an Err arm and choose explicit failure behavior |
| E_FIELDS | Supply exactly the nominal record's fields with their declared types |
| E_TYPE_ARITY | Supply the declared explicit generic type arguments |
| E_EFFECT_MISSING | Move the call into an appropriately declared task; host grants remain independent |
| E_IMPORT "Missing or escaping module" | The diagnostic names no module (line 0): compare each `import a.b;` with the files under the root (`<root>/a/b.prm`; the root is `--root` or the entry's directory) and fix the import or the `--root` you passed; "Expected module X, found Y" names the file whose `module` declaration must change |
| E_LOCK_REQUIRED | The run ID is new in this store and no lockfile was given: `primordial lock FILE` (once per program version) and pass `--lock primordial.lock`; nothing was created |
| E_LOCK_MISMATCH / E_LOCK_MISSING / E_LOCK_ESCAPE | A locked module changed, vanished or escaped the root; review the change, then `primordial lock FILE --update` only if it is intended |
| E_LOCK_EXISTS | `lock` found a differing lockfile at the output path: use `--output` for a second program in the same directory, or `--update` to replace it |
| E_STORE_SCHEMA / E_STORE_SEMANTICS on `migrate` | The store's version or declared semantics is not one this implementation knows; nothing was changed. Inspect with `primordial store-info` |
| E_INPUT_OPAQUE | Obtain the artifact/child through a granted host operation, not fabricated JSON |
| E_HOST_REQUIRED | The task calls a host operation but the run has no host: pass `--store`, `--run-id`, grants and (for a new run ID) `--lock`, or keep the entry pure |
| E_PERMISSION "Host has not granted: ..." / "Host did not grant X on R" | Grant the named effect (`--allow`) or the named resource in the capabilities file; declared effects are requirements, not grants |
| E_RUN_MISMATCH | The same run ID was invoked with different source, inputs, entry or adapter; use a new run ID for a new request |

Public walkthrough: check `examples/general/collections.prm`, run with
`--inputs '{"input":[1,2,3]}'`, then change one input to `true` to observe
E_INPUT_TYPE; restore I64 input and the same source runs again. Durable runs, grants
and the native build (`primordial compile`, the compiled binary's options and exit
statuses) are described in the README sections "Durable general programs" and
"Compile a general program to a native executable". `primordial fmt FILE` prints the
formatter's canonical layout of a module (`--check` reports E_FORMAT "Source requires
canonical formatting" when the file differs, `--write` rewrites it); the output is
idempotent and the formatted program checks and runs as before, with a new closure
hash since the bytes changed. The canonical layout is the one this document, the README
and the shipped sources use: two-space indentation; every block multi-line, `{` ending
the opening line and `}` starting its own (`} else {`); one match arm per line; record
and union declarations and record literals on one line with spaces inside the braces;
tight generic brackets (`List<I64>`, `Selected<I64>(...)`), calls, indexing and unary
`-`/`!`; spaced binary operators, `->`, `=>` and `=`; one blank line between top-level
declarations and none elsewhere; comments kept where they stood, on their own lines.
Bracket roles come from the parser (`a < b` is a comparison, `f<T>(x)` a generic call).
`fmt --check` passes on the syntax inventory above, on `examples/general/collections.prm`,
on every `apps/*.prm` (`--root apps`) and on `examples/remembrance.prm`;
`tests/test_editor.py` keeps it so. One spelling the formatter keeps as written: a
generic close glued to `=` lexes as the single token `>=` and stays `List<I64>= []`;
write `List<I64> = []`. `primordial lsp` serves the editor protocol over framed stdin/stdout; see
[design/editor.md](design/editor.md) in a repository checkout (the `design/` notes are
not in the package).
