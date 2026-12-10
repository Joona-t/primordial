# Native runtime performance: profiles, hypotheses and the optimizations taken

Status: engineering record for the native (`rust-aot-erased-1`) backend's performance work. It
makes no acceptance claim. The frozen protocol is `ops/evaluation-protocol.md` revision 1; the
owner kept the provisional 1.25x figure unratified and asked VAL-C-BENCH to report FAIL honestly
while the gap stands (`ops/decisions/owner-decisions-2026-10-27.md`). Every optimization recorded
here keeps the language rules (fuel accounting, depth limit, checked overflow, bounds, effects,
journal rows and their order, event addresses) byte-for-byte unchanged on both engines; only the
mechanism changes. Benchmark-specific special casing is excluded by the protocol: everything below
applies to any program with the same shape.

## Iteration 1 (lane `native_perf_r1`, 2026-10-29)

Receipt: `reports/native_perf_r1_iter1.md`; evidence `reports/native_perf_r1_iter1/`.

### Starting point

`benchmarks/report.md` as published by `boundary_r1` repair 3 (2026-10-27): compute geometric-mean
CPU ratio 13.396 [13.289, 13.510] full-process, 173.7 [170.8, 176.8] measured-kernel; durable 2.934.
Per case (full-process): ints 2.55 / 6.08 / 18.9x, lists 3.35 / 12.1 / 44.2x, text 13.3 / 38.8 /
51.5x for n = 1k / 10k / 100k; durable 1.19 / 1.99 / 10.7x for 10 / 100 / 1000 events. Kernel CPU
scales linearly with n in every compute family (ints 0.65 µs, lists 1.7 µs, text 22 µs per element);
the ratios grow with n because the baseline's per-element cost is 3–200 ns and the fixed start-up
cost (2.9–3.5 ms candidate vs 1.4 ms baseline) hides the kernel gap at n = 1000.

Re-measured on this tree before any change (micro-harness, 10 runs, p50 full-process CPU / kernel
CPU; `reports/native_perf_r1_iter1/measurements/base.txt`): ints 1k 4.6 / 0.7 ms, 10k 10.3 / 6.4 ms,
100k 69.9 / 62.8 ms; lists 1k 6.8 / 2.0 ms, 10k 20.7 / 16.6 ms, 100k 176 / 168 ms; text 1k 26.5 /
21.5 ms, 10k 224 / 216 ms, 100k 2218 / 2174 ms; durable 10 events 21.1 / 15.1 ms, 100 events
260 / 253 ms. These agree with the published report within noise.

### What the generated Rust and the runtime do per workload

The emitter (`primordial/native_backend.py`, class `Emitter`) turns every checked IR node into a
Rust block `{ctx.spend(&SPANS[i])?; …}`. Before iteration 1:

- Every function `fn f_N(ctx, types:&[Type], args:&[Val], path:&str, depth)` began with
  `ctx.enter`, built `sub: HashMap<String,Type>` (empty for every non-generic function) and
  `counts: HashMap<String,usize>`, and cloned each argument (`Arc` increment).
- Every call site evaluated its arguments, then `execution::address(path, &mut counts, at)`, which
  did `format!("{}:{}", module, offset)`, a `HashMap<String,usize>` entry (SipHash of the site
  string plus a `String` clone on first insert) and `format!("{path}/{site}:{n}")`, so a call at
  recursion depth d built a string of O(d) segments. The callee received that string as its `path`
  and every one of its call sites repeated the formatting. For `sum_range` over 100k values that is
  about 200k function calls and 100k `list_len`/index-free intrinsic-shaped calls, each with two
  `format!`s and a `HashMap` insert, although only a host invocation (durable workload) ever reads
  an address.
- Every integer or boolean result allocated an `Arc<Value>` (`value::integer(n)`); every literal
  `0`, `1`, `2` was allocated on every evaluation; every `name` node cloned an `Arc`.
- `execution::binary("+", …)` received the operator as a string and compared it against
  `["+","-","*","/","%"]` and then matched on it again.
- Every intrinsic call built its type arguments and result type with
  `Type::new("I64", vec![]).substitute(&sub)` (String and Vec allocations, a clone through
  `substitute`) and `vec![…]` for the type-argument list, and passed `effects` as a freshly built
  `&[String]`.
- `&SPANS[i]` went through a `LazyLock<Vec<Span>>` (an atomic state check on every node) because
  `ir::Span.module` is a `String`, which cannot be constructed in a `static`.
- The runtime crate is linked without LTO (the pinned release profile), so small runtime helpers
  (`Context::spend`, `as_bool`, `integer`, `binary`) were separate calls from the generated crate
  unless marked `#[inline]`, which none were.
- `Context::intrinsic` validates its result against the instantiated type (`value::validate`), as
  the reference does (`general/evaluator.py`, `validate_value` after `intrinsic`); for
  `list_concat` on an n-element list that walks n elements, so the binary-recursive
  `filter_map`/`nonempty_range` shape costs n·log n element validations.
- `text_join` and `text_concat` count Unicode scalars of every piece to enforce the 16 Mi-character
  limit, even when the byte total already proves the count is below it.

Workloads (`benchmarks/workloads/*.prm`; the language has no loops, so every one threads a binary
range recursion of depth log2 n):

- `ints`: `sum_range(values, low, high, total)`; per element about one function call, four
  `binary` operations, one `index`, three literal evaluations and about 14 `spend`s.
- `lists`: `filter_map` builds the mapped list through `list_concat` at every internal node of the
  recursion (n·log n element copies, which the reference's `a+b` does too), then `sum_range`.
- `text`: per record `words` runs five `text_split`/`text_join` pairs over the record (about 35
  scalars, 7 tokens), one more `text_split`, `nonempty_range` (binary recursion over the parts,
  `list_concat` at each internal node), `contains_range` (binary recursion) and a six-field
  `Summary` record (`BTreeMap<String, Val>` with six `String` keys and a `Type` clone). About 30
  function calls and 12 intrinsic calls per record.
- `durable`: per event `remember`, `derive`, `compact`, `recover`, `publish`, each a host
  invocation with its own `BEGIN IMMEDIATE … COMMIT` under `synchronous=FULL`; `derive` also
  reserves an intent whose identity embeds the whole run input (`canonical(intent)` and the
  idempotency-key digest each canonicalize and SHA-256 about 280 KB at n = 1000) and
  `output_admission` re-reads every prior `derive` row and loads its artifact (the reference does
  the same in `_committed_output_bytes`, so this O(n²) is shared by both engines).

### Where the time goes (profiles)

Method: the generated program of each workload was compiled from this tree with `emit-rust`, then
rebuilt in a scratch Cargo project against the same `native_src` with `[profile.release]
opt-level=3, debug=1, strip="none"` (debuginfo only; codegen identical otherwise) in a separate
target directory (`/private/tmp/native_perf_r1/prof-target`, never the shared cache). Each binary
was run on a large input of the protocol's own shape (ints and lists on 1 000 000 generated values
from `goldens.generate`, text on the protocol's 100k input, durable on the protocol's 1000-event
input) and sampled with `/usr/bin/sample <pid> <seconds> 1 -mayDie` (1 ms interval). The main
thread only waits for the 64 MiB-stack execution thread (`__ulock_wait`), so the tables count
samples outside that wait. Top-of-stack listings (first 80 lines, home path replaced) are in
`reports/native_perf_r1_iter1/profiles/base-*-top-of-stack.txt`; the categorizer is reproduced in
the receipt.

| category (top of stack) | ints 1M (437 samples) | lists 1M (1332) | text 100k (1810) | durable 1000 (12025) |
|---|---|---|---|---|
| malloc / free / realloc | 52.2% | 56.2% | 48.7% | 20.6% |
| `format!` machinery (address strings; hex in durable) | 12.4% | 7.1% | 7.6% | 13.2% |
| SipHash / hashbrown (`counts`, `sub` HashMaps) | 3.7% | 2.3% | 3.2% | — |
| memmove / memcpy | 4.1% | 6.3% | 6.6% | 8.9% |
| `Context::spend` (out-of-line) | 4.6% | 3.8% | 2.5% | — |
| `execution::binary` / `index` (string-dispatched) | 5.0% | 2.1% | 1.9% | — |
| `LazyLock` force for `SPANS` | 4.1% | 2.3% | 1.4% | — |
| `Arc` drop / `Value` drop | 1.1% | 3.6% | 2.5% | — |
| `value::validate` (intrinsic results) | — | 2.2% | 0.7% | — |
| generated `f_N` bodies | 9.2% | 4.3% | 3.2% | — |
| real intrinsic work (split search, UTF-8, list copy) | — | 2.0% | 3.6% | 0.5% |
| `codec::quote` / `canonical` | — | — | — | 12.2% |
| SHA-256 (`sha2` software compress) | — | — | — | 11.7% |
| `serde_json` parse (journal rows, artifacts) | — | 0.8% | — | 4.6% |
| SQLite (VDBE, parser, b-tree) | — | — | — | 8.8% |
| fsync / pwrite / open / unlink | — | — | — | 13.5% |
| dyld, `mach_absolute_time`, other | 3.7% | 6.3% | 16.8% | 5.3% |

Reading: in the three compute families more than half the kernel time is the allocator, almost all
of it for `Arc<Value>` boxes of integers and booleans, the address `String`s and the per-call
`HashMap`/`Vec`/`Type` temporaries; `format!` plus SipHash (address bookkeeping that nothing reads
in a pure program) is another 10–16%; the small out-of-line helpers (`spend`, `binary`, `LazyLock`)
8–14%. The program's own work (checked arithmetic, list copies, substring search) is under 10%. In
the durable family the time is canonical-JSON formatting and SHA-256 of the 280 KB identity inside
every `derive` intent (about 36% together with the allocations they cause), then SQLite and its
`fsync`s (22%); the per-row `json_decode` of `committed_output` shows as the `serde_json` share.

### Hypotheses, ranked by expected gain on the compute geometric mean

1. **Lazy event addresses** (`execution::address`, `counts`): keep per-site occurrence counters as
   plain integers, carry the call path as a linked list of stack frames `(parent, span, n)` and
   render `entry:<name>/<module>:<offset>:<n>/…` only when a host invocation needs the string.
   Removes two `format!`s, a SipHash and a `String` clone per call. Addresses, their order and the
   journal rows are unchanged because the rendering reproduces the same string. Expected: 15–25% of
   ints/lists/text kernel time.
2. **Inline scalars in `Value`** (`Val` becomes the enum itself: `I64`, `Bool`, `Unit` inline;
   `Text`, lists, records, unions, opaque handles behind `Arc`): removes one allocation and one
   free per integer/boolean result and per literal evaluation. Expected: 30–45% of ints/lists.
3. **Monomorphic operators, `#[inline]` helpers, true `static` spans and closed types**: emit
   `execution::binary(BinOp::Add, …)` (an enum, compiled to the one checked operation), mark the
   small helpers `#[inline]`, make `Span.module` a `Cow<'static, str>` so `SPANS` is a plain
   `static` array, and reference instantiated types of non-generic functions from a static table
   instead of building `Type` values on every call. Expected: 10–15%.
4. **Cheaper exact validation and limit checks**: `validate` of a list of scalars as one loop over
   discriminants (same errors, same order; the general recursion stays for everything else);
   `text_join`/`text_concat` skip the per-scalar count when the byte total is already at or below
   the 16 Mi bound (scalars ≤ bytes, so the predicate is unchanged). Expected: 2–5% (lists, text).
5. **Durable: single-buffer canonical JSON** (`codec::canonical` writing into one `String` with a
   byte-level `quote`; identical output) and SQLite prepared-statement caching (`prepare_cached`).
   Not in the compute geomean; expected 30–45% of durable kernel time. Hashing less is not
   possible: the intent identity is journal semantics.
6. **Start-up** (2.9–3.5 ms vs 1.4 ms): the binary re-verifies its embedded IR (`verify::verify`)
   and parses the IR JSON at every start; the text program's larger IR costs 0.6 ms more than the
   ints program's. Measured, not optimized in this iteration (left undone; see receipt).

### Risks to semantics and how each is bounded

- Address strings: a rendering difference would change journal row keys (`g_events.address`) and
  break replay against stores written by the reference. Bounded by `test_native_perf`'s
  address-rendering test against the reference's `address()` formula and by `test_native_durable`'s
  journal comparisons.
- Value representation: structural equality, JSON encoding, validation and limits must be
  unchanged. Bounded by the parity corpus (`test_native_general_ir`, `test_native_execution`) and
  the benchmark goldens.
- Fuel: the mechanism (a decrement per node) is untouched; only call overhead around it changes.
- Validation fast paths must produce the same diagnostic for the same first failing element.
- Reproducibility: all new tables are deterministic functions of the IR; no map iteration order
  reaches the generated source (spans and types are emitted in first-use order over a
  deterministic traversal). Two-root identity is re-checked by the protocol run.

### What landed in iteration 1 (micro-harness kernel CPU, p50, 100k inputs; the protocol run's
intervals are in `benchmarks/report.md`)

| step | change | ints 100k | lists 100k | text 100k | durable 1000 |
|---|---|---|---|---|---|
| base | tree at 510e7db | 62.8 ms | 168 ms | 2174 ms | 15.8 s |
| O1 | lazy addresses (`Frame`, per-site integer counters) | 33.3 | 98 | 1234 | — |
| O2 | inline scalars, `Arc` for heap data, borrowed match parts, scalar-list validate pass | 15.4 | 55 | 893 | — |
| O3 | `BinOp`/`UnOp`, `#[inline]`, `static SPANS`, static `TYPES`/`TYPE_ARGS`, no `sub` in closed functions | 9.3 | 27 | 510 | — |
| O4 | `Text` as shared-buffer slices, byte-order comparison, one-pass split bound, byte fast paths for join/concat, `Arc<str>` record keys | 9.6 | 27.4 | 440 | — |
| O5 | `Control::Error(Box<Diagnostic>)`; one-buffer `canonical`/byte `quote`; `prepare_cached` | 8.3 | 25.3 | 442 | 10.6 s |

Every step was checked against the base binary by byte comparison of stdout and of every journal
table (`g_events`, `g_intents`, `g_outbox`, `artifacts`, `g_runs`, `g_provider_receipts`) for the
durable workload at 10 and 100 events, by the protocol's edge cases, and by fuel/depth diagnostics
(`measurements/*.txt` in the receipt's evidence). The ABI sentences of `design/native.md` ("Shared
Rust ABI") that named `Val = Arc<Value>`, `Record(Type, BTreeMap<String, Val>)`, `path: &str` and
`execution::address` are superseded by this record: `Val = Value` with inline scalars,
`Record(Arc<RecordValue>)` with `Arc<str>` keys, `path: &Frame`, addresses rendered on demand.

### Published result of iteration 1

Protocol rerun last (fresh root targets, published 2026-10-29T09:28:47Z, `benchmarks/report.md`): compute
geometric-mean CPU ratio **4.047 [4.016, 4.080]** (from 13.396 [13.289, 13.510]); measured-kernel 25.417
[24.885, 25.897] (from 173.691); durable 2.293 [2.268, 2.321] (from 2.934); 30/30 valid; identity 3/3 on every
workload. Per case: ints 2.07 / 2.38 / 3.61x, lists 2.25 / 3.22 / 7.27x, text 3.88 / 7.93 / 10.10x, durable
1.10 / 1.54 / 7.11x. VAL-C-BENCH stays FAIL against the unratified 1.25x. At n = 1000 the ratio is now the
start-up floor (candidate 3.4–3.9 ms vs baseline 1.7 ms full-process); at 100k it is the kernel (ints 27x,
lists 45x, text 19x measured-kernel).

### Measured and left for a later iteration

- **Process start (about 1.1 ms of the 3.0 ms)**: an empty `main` that links the runtime crate costs
  2.8 ms of process CPU against 1.7 ms without it (30 runs, p50, same session), because `reqwest`/
  `hyper-tls` bring `Security`, `CoreFoundation` and `SystemConfiguration` into the load set of every
  compiled program, HTTP foreign calls or not. Removing them for programs without foreign externs
  would mean a per-program dependency graph (two build shapes, a different notice bundle), which is
  a design decision, not an optimization; not done. Owner, 2026-10-31 (decision sheet B2): "Accept it for
  now; record the 1.1 ms in the perf design doc and move on. Revisit only if step 3 shows start time
  matters." So the 1.1 ms floor stands as recorded here. The work inside `main` before the kernel is
  about 0.4 ms (parse 0.09, typed decode 0.04, verify 0.17, lock 0.05, inputs 0.02).
- **Durable `committed_output`** re-reads every prior `derive` row and loads its artifact closure on
  each `derive` (O(n²), about 1M statement executions at 1000 events); the reference does the same in
  `_committed_output_bytes`. A memo keyed on the journal's row count would compute the same total
  except when another process alters already-read rows, which is exactly the case R2 in
  `design/runtime.md` was about; left as is.
- **SHA-256** of the 280 KB run identity twice per `derive` (about 12% of durable time) is journal
  semantics (`g_intents.identity`, `idempotency_key`); the `sha2` crate runs its software compressor
  here (no `asm` feature in the pinned graph). Not changed.
- **Remaining compute cost** after O5 is spread over value drops/clones, the generated bodies, the
  allocator for split pieces and joined texts, substring search and `memmove`: the program's own
  algorithm (six split/join rounds per record, binary range recursion with `list_concat` at every
  internal node) as the reference evaluates it. Further large gains would need either changing what
  the program does (excluded) or arena/pool allocation of lists, which is a representation decision
  for a later iteration.

### Repair 1 (2026-10-29, after `validation/bench_scrutiny_r2_iter1`)

The validator found two defects introduced by iteration 1 and one older one; each is fixed at its cause,
with nothing weakened:

- **P1, `value::validate` fast path (O2).** `scalar_list_valid` answered `Ok` for a list of scalars
  without visiting the elements, so the recursion's `depth > 128` refusal was never reached for
  elements at value depth 129 (`list_get<R>([r], 0)` with a 127-deep record field: reference and HEAD
  runtime `E_VALUE_LIMIT "Runtime value nesting exceeds128"`, iteration-1 runtime `complete`). The fast
  path is now taken only while `depth < 128`; at `depth == 128` the unchanged recursion refuses the first
  element exactly as the reference does, and the empty list at that depth still passes on both engines
  (no element to refuse). The risk line above ("validation fast paths must produce the same diagnostic
  for the same first failing element") was true for the elements the fast path inspected and false for
  the bound it never checked; the pin is `test_native_perf.NestingBounds`.
- **P2, native codegen bound (O3).** The static `TYPES` / `TYPE_ARGS` tables wrapped every type in one
  more `vec!`, and rustc counts nested macro expansions against its recursion limit (128), so a record
  field of type nesting 127 that compiled at HEAD became `E_NATIVE_BUILD` (the older D13 already lost
  128). The emitter now renders every `Vec` as `Vec::from([…])` / `Vec::new()` through one helper
  (`rust_vec`): types, type-argument lists, list literals, union payloads and the three static tables.
  No macro budget remains in the generated program, so the native codegen bound is the checker's own
  (type nesting 128, source nesting 256); nest127 and nest128 compile and run with the reference's
  answers. `#![recursion_limit]` was not used: it would move every binary hash for a bound that rests on
  an arithmetic argument about worst-case nesting (a 128-deep literal inside a generic call with a
  128-deep inline type is about 256 nested expansions) instead of removing the dependency.
- **O1, `E_BUDGET` text (pre-existing).** `durable.rs` used one `reserve` for the `derive` and foreign
  intent paths with one message; the reference words them differently (`_derive`: "Durable run
  model-call budget exhausted", `_foreign`: "Durable external-call budget exhausted"). `reserve` takes the
  caller's text. Derive path verified against the reference at `--max-calls 0` and `3` on the durable
  workload and by `test_native_perf.BudgetDiagnostics`; the foreign path's text is aligned by reading
  both sources, not exercised.

The `value.rs` and `durable.rs` edits move the runtime hash (`f2824fec…` → `89829b73…`) and the emitter
change moves every generated source, so the protocol was rerun with `--publish` last; see
`reports/native_perf_r1_iter1_repair_1.md`.

### Repair 2 (2026-10-29, after `validation/bench_scrutiny_r2_iter1_revalidation_r1`)

The revalidation closed P1, P2 and O1 and assigned the two pre-existing documented lows it had
reproduced. Neither is a performance matter; both are one-rule-two-engines defects of the kind the
parity gate exists for, fixed at the cause with nothing weakened:

- **O2, the T7 lock code name.** Another program's lockfile was `E_LOCK_ENTRY "Lockfile was created
  for entry pause.prm, not durable.prm"` on the reference and `E_LOCK_MISMATCH "Closure hash differs
  from lock"` on the binary. The reference's `verify_lock` makes three statements in order (the lock
  is intact; it was written for this entry file; the closure is the locked one) and the binary could
  make only the first and the third: it had no entry path. `compile` now resolves the entry path
  relative to the package root exactly as `lock` does (`lockfile.resolve_root`, the pair `load`
  already resolved) and the emitter writes it into the generated `main`
  (`cli::main_entry(IR, Some("durable.prm"), dispatch)`); `lock.rs` compares it after the integrity
  checks and before the closure hash, with the reference's code and words. A program compiled through
  the library without a source path carries `None` and keeps answering with the closure statement,
  which is what every binary did before. The reference's `read_lock` gained the type check the
  comparison needs (`E_LOCK_INVALID "Lockfile entry path must be text"`, mirrored in `lock.rs`): a
  tampered lock with a numeric `entry_path` and a recomputed hash used to reach the reference's
  message concatenation as a `TypeError`. Pins: `test_native_perf.LockEntryParity`.
- **O3, CLI argument shapes.** The reference read `--fuel`, `--depth-limit`, `--max-calls`,
  `--max-output-bytes` and `--timeout` through argparse's `int()`/`float()` (which take `1_0`,
  fullwidth digits and surrounding whitespace, refuse `NaN` with usage text and exit status 2) and let
  a repeated option win by position; the binary parses them by hand (`cli.rs counter`, `integer`,
  the `--timeout` parse) and refuses repeats. One grammar now, `primordial/host_options.py`, with the
  binary's words: the options stay text until each engine judges them beside its sign checks
  (`budget_from_args`, the `evaluate`/`execute_general` call), and a repeated option on the six core
  subcommands and on `runtime-inspect`/`reconcile` is `E_ARGUMENT "Duplicate option"` (`Once`, an
  argparse action; parsing moved inside the diagnostic boundary so the refusal prints as every other
  diagnostic, JSON when `--json` is among the arguments). Every single-fault shape the validators
  recorded is now one code, one message and one exit status on both engines (`repro/after.json`,
  36/39; the three left are double faults, see the receipt). argparse's own refusals (an unknown
  option, a missing value, a value that starts with `-`, an abbreviation) keep its usage text and
  exit status 2: replacing the parser is out of this repair's scope and recorded as open. Pins:
  `test_native_perf.HostOptionGrammar`.

The `lock.rs`/`cli.rs` edits move the runtime hash and the emitter change moves every generated
source, so the protocol had to be rerun with `--publish` last. **It was not** (corrected in repair 3,
2026-10-29): the repair-2 agent wrote this sentence before the run and was interrupted; no
`protocol-run/` exists under `reports/native_perf_r1_iter1_repair_2/`, `benchmarks/report.*` stayed
at the 12:23 repair-1 publish, and `validation/bench_scrutiny_r2_iter1_revalidation_r2` found 12/39
published identities stale (N0). The republish from the current tree is repair 3's last step; see
`reports/native_perf_r1_iter1_repair_3.md`.

### Repair 3 (2026-10-29, after `validation/bench_scrutiny_r2_iter1_revalidation_r2`)

The revalidation closed O2 and O3 and assigned N0 (high: stale published identities, the unwritten
repair-2 receipt, the false sentence above) and four lows found while probing the repair's own
grammar and the lock statements. None is a performance matter; each is a one-rule-two-engines defect
fixed at its cause, nothing weakened:

- **N1, the whitespace set.** `host_options.counter` trimmed with Python's bare `str.strip()`, whose
  set (`str.isspace()`) contains the C0 separators U+001C..U+001F that Rust's `str::trim` (Unicode
  `White_Space`) does not; `--fuel "\x1f5"` completed on the reference (and on the durable path
  created the store) while the binary refused `E_BUDGET`. The two sets differ in exactly those four
  code points (computed, not assumed); `counter` now strips an explicit `WHITE_SPACE` string equal to
  Rust's set, pinned by one C0 shape in `HostOptionGrammar.SHAPES`.
- **N2, the order of two bad budgets.** `budget_from_args` built `Budget(calls=…, output_bytes=…,
  seconds=…)`, so Python judged `--max-calls` first; `cli.rs` judges `--timeout` (grammar, then
  finite and positive), `--max-output-bytes`, `--max-calls`. `deadline` now carries the finite/positive
  statement at the parse point as `cli.rs` does (the `Budget` repeats it for library callers) and
  `budget_from_args` judges in the binary's order; three double-fault shapes pinned in
  `HostOptionGrammar.DURABLE`.
- **N3, the static module-entry statements.** `lock.rs` checked a module entry's field set and
  types and nothing else, so a lock with a recomputed `lock_hash` whose module `path` pointed at
  another file, escaped the root, or whose `bytes` was negative or above the source limit ran to
  `complete` on a binary while the reference refused it. The reference's static statements are now
  made in `lock.rs` with its words and in its order: `bytes` within `0..=MAX_SOURCE_BYTES` inside the
  "Malformed lock entry" check (`read_lock`), then after the entry-path statement the sorted module
  loop of `verify_lock` up to the point where it reads the file (`E_LOCK_ESCAPE "Lock entry for … is
  not a safe relative path"`, `E_LOCK_INVALID "Lock entry for … points at … instead of …"`). A
  library-built binary (no entry path) skips the entry module's expected-path comparison only. This
  record originally left "a wrong module `sha256` (the binary carries no module bytes, T3/T9)" as a
  native limit; revalidation 3 showed that false (N5: the embedded IR carries every module's source)
  and the N5 repair below closes it. Still true: `bytes` = 2^70 (serde parses it as a float, so the
  hash statement fires first with the same code and another message). Pinned in `LockEntryParity`
  (four shapes, both engines).
- **N4, the receipt says the identity input.** The embedded entry path changes the generated source
  and the binary, and the compile receipt did not record it. `compile_program`'s receipt now carries
  `entry_path` (`None` for a library build) and `benchmarks/run.py` records it in each published
  candidate; pinned (`--root <parent>` gives another binary and a receipt that says `<dir>/one.prm`).

`lock.rs` is a runtime source, so the runtime hash moved again and the protocol was rerun with
`--fresh-root-targets --publish` as the last step of this repair (13:45–13:53 local): compute geomean
**4.149x [4.110, 4.193]** (repair 1: 4.121x [4.080, 4.157]; the intervals overlap and the movement is not
isolated, no timed path changed), kernel 26.06x, durable 2.287x, 30/30 valid, identity 3/3 per workload and
24/24 against a fresh compile after the publish, runtime `c848ad1e…`; `benchmarks/report.*` byte-identical
to `reports/native_perf_r1_iter1_repair_3/protocol-run/`. VAL-C-BENCH stays an honest FAIL against the
unratified 1.25x. Any later edit under `primordial/native_src` or to the emitter re-stales the publish
again: rerun `run.py --fresh-root-targets --publish` last.

### N5 repair (2026-10-29, after `validation/bench_scrutiny_r2_iter1_revalidation_r3`; integrator, after the round-3 commit)

- **N5, the module-hash and module-set statements.** `lock.rs` now compares each locked module's `bytes` and
  `sha256` with the module's embedded source text (`ir.modules[].source`, the file's bytes as strict UTF-8) at
  the reference's loop position and makes `locked_load`'s "Closure differs from lock; unlocked: […], unused:
  […]" statement before the closure hash. The "no module bytes" limit sentence of repair 3 above was false
  and is corrected in place. Remaining and pinned: an absent phantom module file is `E_LOCK_MISSING` on the
  reference and the set statement on a binary (no package root at run time). `design/lockfile.md`, 2026-10-29
  N5 section; `tests/test_native_perf.LockModuleStatements`.

`lock.rs` is a runtime source, so the runtime hash moved (`c848ad1e…` → `8a6d503e…`) and the protocol was
rerun with `--fresh-root-targets --publish` as the last step: compute geomean **4.197x [4.144, 4.246]** (repair 3: 4.149x [4.110, 4.193]; the intervals overlap and the only runtime change is one sha256 of each module's embedded source per `--lock` process start), kernel 26.12x [25.69, 26.54], durable 2.258x [2.223, 2.288]; 30/30 valid, 0 failed, 818 samples; identity agrees across the checkout and two fresh roots with fresh targets, runtime sources `8a6d503e…`; 17:04–17:12 local on 2026-10-29, load 2.95 → 3.13; `benchmarks/report.*` byte-identical to `reports/n5_lock_repair_2026-10-29/protocol-run/`; no `native_src`, backend, grammar or harness file newer than the publish. VAL-C-BENCH remains an honest
FAIL against the unratified 1.25x. This repair was not independently validated.


## Iteration 2, item 1: pooled list buffers (lane `arena_r1`, 2026-10-31)

Receipt `reports/arena_r1.md`, patch `reports/arena_r1/arena.patch`, measurements `reports/arena_r1/measurements/`,
apply and publish `reports/arena_r1/apply.md`. Not independently validated.

Hypothesis (two instruments: a counting global allocator and `/usr/bin/sample`): list containers, the 40-byte
`Arc<Vec<Val>>` block plus the element buffer, were about 58 % of 8.2 M allocations per text-100k run and about 95 %
of 369 k per lists-100k run; allocator and `Value` drop paths were about 40 % of kernel samples. Change: `value.rs`
`ListValue` holds `ManuallyDrop<Arc<Vec<Val>>>`; when the last owner drops it (strong count 1) the buffer is cleared
(elements dropped at the same moment as before) and kept in a bounded per-thread pool (256 buffers, capacity ≤ 1024,
≤ 8 MiB); `ListValue::new` and a `ListBuilder` (used by `text_split`, `list_push`, `list_concat` in `execution.rs`)
reuse pooled buffers. An arena was rejected: unbounded retention against the 512 MiB budget. No emitter, Cargo,
profile, IR, limit or diagnostic change; 66/66 byte-identical outputs, diagnostics and journal rows; 125 native tests
in the scratch copy and again in the product tree.

Measured (micro-harness, n = 15, p50 full-process CPU, median of three alternating sessions, noise band = p50 spread
over six base sessions): text-100k 476.6 → 429.2 ms (−9.9 %, band 7.3), text-10k 51.5 → 45.8 (−11.1 %, band 1.4),
lists-100k 31.8 → 29.3 (−7.9 %, band 1.0); ints and the small sizes inside their bands; allocations text −45 %,
lists −80 %; peak RSS within 0.2 MiB. Published (protocol, 08:22–08:30 local, loads 2.6–6.9): compute geomean
4.197x [4.144, 4.246] → **4.038x [4.012, 4.064]**, measured-kernel 26.12x → 24.16x [23.76, 24.59], durable 2.258x →
2.282x [2.267, 2.298] (overlap); 30/30 valid; runtime sources `8a6d503e…` → `5f69e2e4…`. Left for item 2: the
emitter's per-literal `Vec::from([x])` (66 900 allocations in lists-100k), then the owner-decision items (process
start, `committed_output`).

## Quiet-host publish (goal reset step 2, `quiet_bench_r1`, 2026-10-31)

One protocol run started with the one-minute load at 1.15 after a 40-minute wait (the run's own fresh-root builds then raise it;
series in `reports/quiet_bench_r1/`), published last with F3 (`lock.rs::python_list`, not on a timed path): compute geomean
**4.152x [4.134, 4.170]** against the loaded publish's 4.038x [4.012, 4.064] the same morning (disjoint: load had flattered the
full-process ratio by about 3%), measured-kernel 23.67x [23.37, 24.01] against 24.16x (lower), durable 2.271x [2.243, 2.299]
(overlap); 30/30 valid; runtime sources `5f69e2e4…` → `fc2f76bb…`. This is the reference point for later comparisons; publishes
meant to be compared across rounds start from a quiet host. Performance work is parked by the owner (1.25x parked, not cancelled;
work only when it blocks a goal-reset step); item 2 (the emitter's per-literal `Vec::from([x])`), `committed_output` (after step 3,
both engines together) and hardware SHA-256 remain the measured candidates.

## Declared pending republish (2026-11-04, after the typed-call port)

The quiet-host condition is unmeetable while the Claude desktop app is open on the mini (its renderer, GPU helper and WindowServer
hold the one-minute load at 1.8–3.1 with nothing else running). Rather than publish loaded or wait, a native edit may now land with
`benchmarks/PENDING_REPUBLISH.json`: it pins the runtime-crate and backend hashes of the tree it declares stale against, `report.md`
gets a PENDING REPUBLISH section, `tests/test_benchmark_identity.py` accepts exactly that tree and fails any other, and
`run.py --publish` deletes the declaration. r2 (4.111x) stays the reference point until the next quiet-host run (`quiet_bench_r3`).

## Quiet-host republish r2 (after the native retry port, `quiet_bench_r2`, 2026-11-04)

Published last after the compiled engine gained the retry at restart (decision sheet C5). Attempt 1 (load 1.25 at start) was 29/30
valid: `durable-n1000` timed out at 60 s because the first port parsed every intent row (486 KB each, the run identity with its
inputs) on every reserve; the budget is a row count again with one marker row per retry, and attempt 2 (load 1.38 at start, never
above 1.8) is 30/30 valid: compute geomean **4.111x [4.076, 4.144]** (r1 4.152x [4.134, 4.170]), kernel 23.66x [23.38, 23.95],
durable 2.256x [2.239, 2.274] (r1 2.271x, overlapping); `durable-n1000` 8.996 s on the binary against 9.852 s in r1. Receipt
`reports/quiet_bench_r2.md`. The 1.25x stays parked; VAL-C-BENCH FAIL as before.

## Iteration 3: monomorphized unboxed typed AOT (`rust-aot-typed-1`), O(1) durable output cache, and hardware SHA-256 (2026-12-10)

Replaced the type-erased `Val` codegen (`rust-aot-erased-1`) with a monomorphized unboxed typed Rust AOT backend (`rust-aot-typed-1`) plus durable runtime optimizations on both engines, keeping 100% of language and durability semantics intact (exact fuel/span precedence, recursion depth, checked arithmetic, 128 nesting limit, 16 MiB/16 Mi/1 M bounds, cross-engine journal compatibility, and 3-root bit-for-bit reproducible builds):

1. **Monomorphized unboxed typed AOT (`native_backend.py`, `native_src/src/typed.rs`):** Closed functions with static type depth ≤ 64 compile directly to native `i64`, `bool`, `()`, pooled `Rc<String>` `TextValue` slices (with inline `byte_len` equality short-circuit and zero-alloc `Static(&'static str)` literals), pooled `Rc<Vec<T>>` `TypedList<T>`, nominal generated `struct Rec_k` / `enum Uni_k`, borrowed non-`Copy` parameters, `&[T]` slice parameter borrowing via fixed-point analysis, pure-function `Frame` elision, fused entry depth + batched exact `FUEL_G*` fuel groups (`spend_group`), constant-divisor `div`/`rem` lowering, general Destination-Passing Style (`f_N_into`) for recursive `list_concat` builders, general self-TCO (`'__tco: loop`) with owned-accumulator promotion, single-pass 1-byte ASCII replace-chain fusion (`BYTE_MAP_*`, with exact step-by-step fallback for `byte_len >= 1_000_000`), and seamless erased-`Val` interop for generic/polymorphically-recursive functions and types deeper than 64.
2. **Startup & input parsing (`native_src/src/{cli.rs,codec.rs,lock.rs,Cargo.toml}`):** Optional Cargo `http` feature (`default-features=false` when a program has no `extern` declarations, removing `reqwest`/`hyper`/`tokio` and Apple TLS frameworks from pure binaries), direct main-thread execution (`main_entry` vs `main_entry_deep` for >48 AST / >32 type depth), compile-time verified static `ProgramMeta` for lock verification and pure-fast entry dispatch (eliminating per-run IR JSON re-parsing and `verify::verify` on pure binaries while preserving lazy full verification for durable/foreign/erased/diagnostic paths), pre-sized `read_limited`, single-pass `serde_json::from_slice` with lazy `E_ENCODING` and >128-depth fallback, and contiguous arena `from_json_list_text`.
3. **Durable runtime SOTA (`native_src/src/{durable.rs,codec.rs}`, `primordial/general_runtime.py`):** SQLite `PRAGMA data_version`-guarded O(1) incremental `committed_output` cache on **both** engines (automatically invalidating and running full artifact/receipt verification on any external connection write or tampering — R2-safe, pinned in `tests/test_durable_sota.py`), pre-canonicalized `identity_canonical` with streaming `idempotency_key` SHA-256 (eliminating 1.4 GB of per-call JSON cloning/re-canonicalization at `durable-n1000` with byte-identical journal rows), and macOS `libSystem` hardware `CC_SHA256` (`#[cfg(target_os = "macos")]`, zero new crates or `Cargo.lock` changes, `sha2` fallback on non-macOS).

Published via full frozen protocol (`benchmarks/run.py --fresh-root-targets --publish benchmarks`, 20 measured pairs after 3 warm-up pairs, 30/30 valid, 0 failed, 3/3 fresh-root identity agreement, runtime `442d7df1…`, conformance gate green; other host load present during measurement, disclosed in `benchmarks/report.md`):

- **VAL-C-BENCH: PASS**
- Compute geometric-mean CPU ratio: `4.111x [4.076, 4.144]` (r2) / `3.899x [3.845, 3.955]` (same-machine baseline) → **`1.203x [1.173, 1.233]`** (every compute case `1.059x`–`1.349x`; `0/9` above 2x; `text-n100000` peak RSS `0.957x [0.939, 0.975]`).
- Measured-kernel compute geometric-mean CPU ratio: `23.66x` (r2) / `26.04x` (same-machine baseline) → **`2.469x [2.367, 2.579]`** (`text-n100000` kernel `1.623x`).
- Durable geometric-mean CPU ratio: `2.256x` (r2) / `2.088x` (same-machine baseline) → **`1.124x [1.102, 1.146]`** (`durable-n10` `0.963x [0.930, 1.000]`, `durable-n100` `1.043x [1.002, 1.075]`, `durable-n1000` `1.413x [1.370, 1.455]`, `durable-startup` `0.0060 s` vs Rust `0.0065 s`).

