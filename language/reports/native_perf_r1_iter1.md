# Receipt: native_perf_r1, optimization iteration 1 (2026-10-29)

Lane `native_perf_r1`, implementer, round 3 of the night session. Branch
`claude/primordial-language-continue`, started from HEAD 510e7db with a clean tree. Written while the work proceeded and extended at each step; every section is complete. Evidence:
`reports/native_perf_r1_iter1/`. Design record:
`design/native-performance.md` (iteration 1 section). Nothing here is a validator's verdict.

## Summary

Profiled first, then five mechanism-only optimizations of the native runtime and emitter, each measured and
checked for byte-identical journal rows and diagnostics against the pre-change binary. The frozen protocol was
rerun last with fresh root targets and republished (`benchmarks/report.md`, generated 2026-10-29T09:28:47Z):
compute geometric-mean CPU ratio **4.047 [4.016, 4.080]** (published before this lane: 13.396 [13.289, 13.510]),
measured-kernel 25.417 [24.885, 25.897] (before: 173.691), durable 2.293 [2.268, 2.321] (before: 2.934); 30/30
cases valid, none hidden; two-root identity agrees 3/3 for all four workloads; per case ints 2.07 / 2.38 / 3.61x,
lists 2.25 / 3.22 / 7.27x, text 3.88 / 7.93 / 10.10x, durable 1.10 / 1.54 / 7.11x. **VAL-C-BENCH remains FAIL**
against the unratified 1.25x (owner decision 2026-10-27: keep 1.25x, report FAIL honestly); every compute case is
still above the 2x per-case bound. Kernel CPU per element fell 6–8x (ints 62.8 → 8.3 ms, lists 168 → 25 ms, text
2174 → 442 ms at 100k; durable 15.8 → 10.6 s at 1000 events, micro-harness); the remaining full-process ratios at
n = 1000 are set by process start (3.4–3.9 ms vs 1.7 ms), which is measured and left undone. Listed test files:
137/137 OK on Python 3.11.17 and 3.15.1, including the new `tests/test_native_perf.py` (5). No language rule,
journal row, address, limit or diagnostic changed; no benchmark-specific code; the release profile, Cargo.toml,
Cargo.lock, workloads, baselines, goldens, `run.py` and the protocol are untouched. Unvalidated: every claim here is
the implementer's.

## Profiles (what was measured, where the time went)

Tools used, exactly: the generated Rust of each workload (`primordial compile --emit-rust`) rebuilt
in a scratch Cargo project against this tree's `native_src` with `[profile.release] opt-level=3,
debug=1, strip="none"` (debuginfo only) into `/private/tmp/native_perf_r1/prof-target`; run on the
protocol's text 100k and durable 1000 inputs and on 1 000 000-element ints and lists inputs from the
same generator (`goldens.generate`, so the shape is the protocol's); sampled with `/usr/bin/sample
<pid> <seconds> 1 -mayDie` (1 ms). `xcrun xctrace` exists on this Mac but was not needed. Phase
timing of start-up used a scratch copy of `native_src` with `eprintln!` of
`CLOCK_PROCESS_CPUTIME_ID` between phases (never built into the tree). Top-of-stack listings:
`reports/native_perf_r1_iter1/profiles/base-*-top-of-stack.txt`. Categorized tables and the reading
of them: `design/native-performance.md`, "Where the time goes".

Headline before any change: in ints/lists/text more than half of kernel CPU was `malloc`/`free`
(`Arc<Value>` boxes for every integer and boolean, address `String`s, per-call `HashMap`/`Vec`/`Type`
temporaries), 10–16% was `format!` plus SipHash for event addresses no pure program reads, 8–14% the
out-of-line small helpers (`spend`, string-dispatched `binary`, the `LazyLock` behind every span);
the program's own work was under 10%. In durable, canonical JSON (`codec::quote`, `format!`) and
SHA-256 of the 280 KB run identity inside every `derive` intent took about 36%, SQLite and `fsync`
22%.

Start-up (the floor of every n = 1000 ratio): inside `main` the whole of IR parse, typed decode,
`verify`, lock check and input parse is about 0.4 ms (instrumented scratch build); the binary costs
3.2 ms of process CPU with no arguments at all against 1.4 ms for the Rust baseline and 1.0 ms for
`/usr/bin/true`. The difference is process start: the runtime links `Security`, `CoreFoundation` and
`SystemConfiguration` (through `reqwest`/`hyper-tls` for the HTTP foreign boundary) and `libsqlite3`,
the baseline only `libSystem`/`libiconv`. Quantified in "Left Undone".

## Optimizations

Each entry: hypothesis, change, measured effect (micro-harness `reports/native_perf_r1_iter1/
measurements/bench.py`: fresh process per run, CPU from `wait4`, kernel CPU from `--timing`, p50 of
n runs after one warm-up, on this loaded shared machine; load averages recorded in each file), and
the semantics argument. Cumulative; the protocol run at the end gives the intervals.

### O1. Lazy event addresses (`execution::Frame`)

Hypothesis: two `format!`s, a SipHash and a `String` clone per call for an address only a host reads.
Change: `execution.rs` gained `Frame::{Root, Call{parent, at, n}}` with `render()` producing exactly
`entry:<name>/<module>:<offset>:<n>/…`; `Context::intrinsic` takes `&Frame` and renders only in the
host branch; `execution::address` and the per-activation `counts: HashMap` are gone. The emitter
allocates one plain `usize` counter per distinct call site `(module, offset)` of a function body and
links a frame on the stack at each call occurrence, after the arguments are evaluated (the reference's
order). Measured (kernel CPU p50, base → O1): ints 100k 62.8 → 33.3 ms, lists 100k 168 → 98 ms, text
100k 2174 → 1234 ms (`measurements/o1-lazy-addresses.txt`). Semantics: the rendered string is the
reference's formula; verified by running durable-n100 with the pre-change and O1 binaries into fresh
stores and comparing stdout and every row of `g_events` (500), `g_intents`, `g_outbox`, `artifacts`,
`g_runs`: identical. Fuel and depth accounting untouched.

### O2. Inline scalars in `Value`

Hypothesis: one allocation and one free per integer/boolean result and per literal evaluation.
Change: `value.rs` rewritten so `Val = Value` with `I64`, `Bool`, `Unit` inline and `Text`, `List`,
`Record`, `Union`, `Opaque` sharing heap data through `Arc` (`RecordValue`, `UnionValue`,
`OpaqueValue` structs); constructors `record`/`opaque` added; `match_parts` (which allocated a tag
`String` and a payload `Vec` per match) replaced by borrowed `match_tag` and per-binding
`match_payload`; the emitter uses them. Also in this rewrite: `validate` of a list whose element type
is a scalar type is one pass over discriminants (`scalar_list_valid`), a success-only fast path that
falls back to the unchanged recursion for any failure so the diagnostic and its order are the
reference's. Measured (O1 → O2): ints 100k 33.3 → 15.4 ms, lists 98 → 55 ms, text 1234 → 893 ms, peak
RSS 24 → 16.5 MiB (ints 100k), 33 → 21.5 MiB (lists 100k), 62 → 47 MiB (text 100k)
(`measurements/o2-inline-scalars.txt`). Semantics: JSON encoding, limits and validation logic are
line-for-line the same; durable-n100 rows and stdout identical to the base binary; edge cases
(overflow max/min, overflow map/reduce, unicode, negative) byte-identical.

### O3. Monomorphic operators, inlined helpers, static spans and types

Hypothesis: string-dispatched operators, out-of-line `spend`/`binary` (no LTO in the pinned
profile), a `LazyLock` check per span, and `Type::new(...).substitute(&sub)` per call. Change:
`execution::{BinOp, UnOp}` enums (the emitter names the operation); `#[inline]` on `spend`,
`enter`, `binary`, `unary`, `index`, `as_*`, `integer`, `boolean`; `ir::Span.module` is a
`Cow<'static, str>` so the emitter writes `static SPANS: [Span; N]`; closed (parameter-free)
instantiated types and type-argument lists go into `static TYPES`/`TYPE_ARGS` tables in first-use
order and are passed by reference (`&TYPES[k]`, `&TYPE_ARGS[k]`); the substitution map is emitted only
in generic functions. Measured (O2 → O3): ints 100k 15.4 → 9.3 ms, lists 55 → 27 ms, text 893 → 510 ms
(`measurements/o3-monomorphic-static.txt`). Cumulative vs base: ints 6.8x, lists 6.2x, text 4.3x
less kernel CPU. Semantics: durable-n100 rows identical; twelve edge cases, `E_BUDGET` at `--fuel
5000` (same span `ints 9:15`) and `E_RECURSION` at `--depth-limit 12` (same span) byte-identical.

### O4. Text as shared-buffer slices; byte-order comparison; one-pass and byte-total limit checks

Hypothesis (from the O3 text profile): per-piece `Arc<str>` allocation and copy in `text_split`
(six split/join rounds per record), scalar-by-scalar text comparison, two scans per split for the
1 000 000-value bound, and a scalar count of every piece in `text_join`. Change: `value::TextValue
{buf: Arc<str>, start: u32, len: u32}`; `text_split` pieces are ranges of the source buffer (one
`Vec` per split, nothing per piece), the bound is judged while splitting as the same count
("pieces > 1 000 000", the reference's `count(sep)+1 > 1000000`); `binary` compares texts by UTF-8
bytes (byte order of UTF-8 is scalar order; byte equality is scalar equality); `text_join` and
`text_concat` take the exact scalar count only when the byte total already exceeds 16 Mi (scalars
never outnumber bytes, so a byte total within the bound proves the scalar predicate false); record
field names come from a static `NAMES: LazyLock<Vec<Arc<str>>>` table and `RecordValue.fields` is
`BTreeMap<Arc<str>, Val>`. Measured (O3 → O4): text 100k 510 → 440 ms, text 10k 50.9 → 43.5 ms;
ints/lists unchanged within noise (`measurements/o4-text.txt`). The expected 30% did not
materialize: the remaining text time is spread (drop/clone of list values, the generated bodies,
substring search, `memmove` for joins), see the design record. Semantics: the eight-input parity
probe (`<`, `==`, `>`, split, join, index, `text_len`, `text_concat` on é/z, CJK, emoji separator,
U+1F600 vs U+FFFF, Greek) agrees with the reference; it is now `tests/test_native_perf.py`
(`test_text_comparison_split_join_agree_with_reference_on_non_ascii`). durable-n100 journal rows,
thirteen edge cases and `E_BUDGET` on the text program identical to the base binary.

### O5. Boxed `Control::Error`; one-buffer canonical JSON; cached SQLite statements

Hypothesis: every `NResult<Val>` moved a ~104-byte `Result` (a `Diagnostic` is two `String`s,
three `usize` and an `Option<String>`) although only the failing path builds one; the durable
profile showed `codec::quote` plus `format!` machinery at about 25% and SQL re-parsing at about 1%.
Change: `Control::Error(Box<Diagnostic>)` (constructed only through `From<Diagnostic>`; the five
match sites auto-deref); `codec::canonical` writes into one `String` through `write_canonical` /
`write_quoted` (runs of plain printable ASCII copied at once, every other scalar escaped as before,
`\uXXXX` lowercase per UTF-16 unit; `quote` and `canonical` keep their signatures for the 36 call
sites); `rusqlite::Connection::prepare_cached` for the journal's hot statements (`saved`, `save`,
`reserve`, the `derive` intent check, `committed_output`, the outbox insert, `artifacts::load`/
`put`). Measured (O4 → O5, same session, load 8.0 so noisy): ints 100k 9.6 → 8.3 ms, lists 100k
27.4 → 25.3 ms, text flat; durable 1000 events 15.8 → 10.6 s (base binary 15.8 s measured in the
same session; the Rust baseline 1.47 s), durable 100 events 0.253 → 0.217 s
(`measurements/o5-boxed-control-durable.txt`). Semantics: the SQL text, parameters, rows and
transaction shape are unchanged (statement caching only skips the parse); `canonical` output is the
same bytes, verified on real data: the 100 `g_intents` rows of durable-n100 (each embedding the
280 KB canonical run identity with `\u` escapes) are byte-identical to the base binary's, as are
`g_events`, `g_outbox`, `artifacts`, `g_runs` and `g_provider_receipts` at 10 and 100 events, stdout,
the edge cases, `E_BUDGET` and `E_HOST_IO` on an unopenable store path.

## Rejected attempts (retained)

- The micro-harness's first golden comparison was wrong (it compared the raw `value` with the golden
  and reported `False` for every record-typed result); fixed in the first minutes by importing the
  harness's own `normalize`/`strict_equal`. The first pass is kept in `measurements/base.txt` with
  the note; no measurement depended on it.
- O4 predicted about 30% of text kernel time and delivered 14%: the per-piece allocation was a
  smaller share than the profile's `malloc` total suggested (the rest of that total was list
  vectors and joined strings, which the algorithm needs). Kept because it is a strict improvement
  with no semantic surface; the prediction is recorded as wrong.
- Not attempted, for reasons stated in the design record: a memo for `committed_output` (would
  differ from the reference exactly when another process alters already-read journal rows, the R2
  class of defect); de-linking `Security`/`CoreFoundation`/`SystemConfiguration` for programs without
  foreign externs (a per-program dependency graph is a design decision); hardware SHA-256 (a
  dependency change to the pinned graph); a `BTreeMap`-free record layout (small expected gain).

## Left Undone

- Start-up: about 1.1 ms of the 3.0 ms process start is the libraries the runtime links (measured
  with two empty binaries, `measurements/startup.txt`); the floor it puts under every n = 1000 ratio
  (candidate 3.0–3.9 ms vs baseline 1.4–2.0 ms full-process on this machine) is not addressed. Needs
  an owner/design decision on per-program dependency graphs or a split runtime crate.
- Durable: `committed_output` O(n²) (both engines), SHA-256 of the full run identity per `derive`
  (journal semantics), `fsync` per operation (durability guarantee); durable stays about 7x the
  baseline at 1000 events.
- Text: remaining 20x kernel gap is the program's own six split/join rounds and binary recursion as
  the reference evaluates them; an arena or pooled allocator for list vectors is the next
  representation-level candidate and was not started.
- `design/native.md` "Shared Rust ABI" sentences about `Val = Arc<Value>`, `Record(Type, BTreeMap<String,
  Val>)`, `path: &str` and `execution::address` are now superseded; that file is not in this lane's
  ownership, so the correction is stated in `design/native-performance.md` and in the snippets below.
- The whole test suite was not run (integrator's step); the listed files were (Verification).

## Files Changed

- `primordial/native_src/src/execution.rs`: `Frame` (lazy addresses), `BinOp`/`UnOp`, `#[inline]`
  helpers, text intrinsics (zero-copy split, byte fast paths), `intrinsic(address: &Frame)`;
  `execution::address` removed.
- `primordial/native_src/src/value.rs`: rewritten representation (`Val = Value`, inline scalars,
  `TextValue`, `RecordValue`/`UnionValue`/`OpaqueValue` behind `Arc`, `record`/`opaque`
  constructors, `match_tag`/`match_payload`, `scalar_list_valid`, `as_text_value`).
- `primordial/native_src/src/ir.rs`: `Span.module: Cow<'static, str>`.
- `primordial/native_src/src/diagnostic.rs`: `Control::Error(Box<Diagnostic>)`, `.at()` uses
  `to_string()`.
- `primordial/native_src/src/codec.rs`: `write_quoted`/`write_canonical`/`push_unit`; `quote` and
  `canonical` are wrappers with unchanged signatures and output.
- `primordial/native_src/src/durable.rs`, `artifacts.rs`: `prepare_cached` at the hot statements.
- `primordial/native_backend.py`: emitter changes (per-site counters and frames, `BinOp`/`UnOp`,
  static `SPANS`/`TYPES`/`TYPE_ARGS`/`NAMES` tables, closed-type references, `sub` only in generic
  functions, `value::record`/`match_tag`/`match_payload`).
- `design/native-performance.md` (new), `reports/native_perf_r1_iter1.md` (this receipt),
  `reports/native_perf_r1_iter1/` (profiles, measurements, test logs, protocol run),
  `tests/test_native_perf.py` (new, 5 tests), `benchmarks/report.md` and `report.json` (through
  `run.py --publish` only).
- Not changed: `general_ir.py` (no IR metadata was needed), workloads, baselines, goldens, `run.py`,
  the protocol, `Cargo.toml`/`Cargo.lock`, the release profile, the diagnostic registry (no new codes).

## Verification (exact commands and results)

All commands from the repository root unless noted; `PY311=~/.local/bin/python3.11`, `PY315=.venv/bin/python`,
`TARGET=PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
`LEAN=PRIMORDIAL_LEAN=/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean`. Scratch under
`/private/tmp/native_perf_r1/` (left in place).

1. Per step (O1–O5): `cargo check --offline --locked --target-dir $TARGET_DIR` in `primordial/native_src` (clean each
   time), then `$TARGET PYTHONPATH=language $PY311 -m primordial compile benchmarks/workloads/<f>.prm --json --output
   /private/tmp/native_perf_r1/o<k>/<f> --emit-rust … --no-notices` for ints, lists, text, durable (all four compiled at
   every step), then `measurements/bench.py` on the protocol inputs regenerated from `goldens.catalog('protocol')`, then
   byte comparison (`cmp`) of stdout and of `SELECT * FROM <table> ORDER BY 1,2` dumps for `g_events`, `g_intents`,
   `g_outbox`, `artifacts`, `g_runs` (and `g_provider_receipts` at O5) between the base binary and the step's binary on
   durable-n100 (and durable-n10 at O5), plus the protocol edge cases and fuel/depth diagnostics listed in each
   `measurements/o<k>-*.txt`. Result: identical at every step; golden comparison (`run.py`'s `normalize`/`strict_equal`)
   True for every timed case at every step.
2. Text parity probe (before it became a test): `probe.prm` compiled natively and run against `$PY311 -m primordial run`
   on eight inputs; all agree (transcript in `measurements/o4-text.txt`).
3. Listed test files after O1–O3 (`$TARGET $LEAN PYTHONPATH=language $PY311 -m unittest language/tests/
   test_native_execution.py language/tests/test_native_general_ir.py language/tests/test_native_durable.py
   language/tests/test_native_applications.py language/tests/test_native_build.py language/tests/test_compile_hardening.py
   language/tests/test_reproducibility.py language/tests/test_benchmarks.py language/tests/test_general_core.py -v`):
   **Ran 132 tests, OK** (3.11; `tests/o3-py3.11.log`).
4. The same nine files plus `language/tests/test_native_perf.py` on the final code state (O1–O5): **Ran 137 tests, OK on
   Python 3.11.17** (`tests/final-py3.11.log`, 151.6 s) and **Ran 137 tests, OK on Python 3.15.1** (`tests/final-py3.15.log`,
   149.8 s). One earlier launch of this run failed to load any module because zsh does not word-split an unquoted
   variable (`$FILES` became one argument); kept as `tests/o5-py3.11-invocation-error.log`, no product meaning.
5. `test_native_perf.py` alone on 3.11 while it was written: first version failed on its own wrong assumption about the
   probe program (two `twice` call sites, not one site counted twice) and then on an undeclared `store.read` effect in
   the test's program; both fixed in the test, final **5 tests OK**. Its address test runs the same durable program on the
   compiled binary and on the reference into fresh stores under one verified lockfile and compares the `g_events`
   address/op/input_hash rows and the outbox: 9 events, identical.
6. Protocol run (last step; no native source edited after it): from `language/`, `$TARGET PYTHONPATH=… $PY311
   benchmarks/run.py --out reports/native_perf_r1_iter1/protocol-run --scratch /private/tmp/native_perf_r1/protocol-scratch
   --fresh-root-targets --publish benchmarks`. Load before: `reports/native_perf_r1_iter1/protocol-load-before.txt`
   (11:19, 7.68 7.78 6.03); after: `protocol-load-after.txt` (11:29, 3.57 5.53 5.79); `report.json` records the
   harness's own load samples. Result (`reports/native_perf_r1_iter1/protocol-run/report.md`, copied to
   `benchmarks/report.md` and `report.json` by `--publish`): 30/30 valid, 0 failed; identity 3/3 for durable
   (`211551764a8c…`), ints (`ba70196d7a28…`), lists (`6fbdb9f79d07…`), text (`58e3cfb959c2…`); compute geomean
   4.047 [4.016, 4.080], kernel 25.417 [24.885, 25.897], durable 2.293 [2.268, 2.321]; VAL-C-BENCH FAIL (honest).
   Rust baselines unchanged (`62b804cf…`, `e4f7a788…`, `c9794a40…`, `31653022…`, the hashes of the previous report).
   No file under `primordial/native_src` or `native_backend.py` was modified after the run started (checked with
   `find -newer protocol-load-before.txt`).
7. Not run: the whole suite (`unittest discover`), the live provider test, any paid API. `git` was used only for
   `status`/`diff`.

## Shared record snippets

For the integrator; this lane did not edit the shared records.

**`language/VALIDATION.md`, 2026-10-29 round 3, implementation receipts row:**

| native_perf_r1 (iteration 1) | `reports/native_perf_r1_iter1.md` | profiles taken before optimizing (`sample`, debuginfo scratch builds); five mechanism-only optimizations (lazy event addresses, inline scalars in `Value`, enum operators + static span/type tables, zero-copy text slices + byte-order comparison, boxed `Control` + one-buffer canonical JSON + cached statements); journal rows byte-identical to the pre-change binary at every step; listed test files 137/137 on 3.11.17 and 3.15.1 incl. new `test_native_perf` (5); protocol rerun and republished last: compute geomean **4.047x [4.016, 4.080]** (was 13.396 [13.289, 13.510]), kernel 25.42x [24.89, 25.90], durable 2.293x [2.268, 2.321]; VAL-C-BENCH still **FAIL** against the unratified 1.25x, reported honestly; two-root identity 3/3 on all four workloads, run taken after the last native edit; 30/30 valid, 0 failed |

**`language/VALIDATION.md`, VAL-C-BENCH verdict row (replace the "Open after r2" cell's tail):** "Optimization iteration 1
(`native_perf_r1`) republished 4.047x [4.016, 4.080] [4.016, 4.080] full-process (25.42x [24.89, 25.90] kernel, 2.293x [2.268, 2.321] durable) from a run taken
after the last `native_src` edit; still FAIL vs 1.25x; per-case ints 2.07/2.38/3.61x, lists 2.25/3.22/7.27x, text 3.88/7.93/10.10x (all still > 2x). Unvalidated."

**`ops/RESUME.md`, 2026-10-29 round 3 paragraph:** "Round 3 lane `native_perf_r1` optimized the native runtime and
emitter without touching a language rule: addresses are rendered only for hosts (`execution::Frame`), `Val` is the
`Value` enum with inline scalars and `Arc` heap data, `Span.module` is a `Cow`, operators are enums, `Control::Error`
is boxed, `codec::canonical` writes one buffer, journal statements are cached. `design/native.md`'s ABI sentences
(`Val = Arc<Value>`, `path: &str`, `execution::address`) are superseded by `design/native-performance.md`. Compute
geomean 4.047x [4.016, 4.080] (from 13.40x); VAL-C-BENCH remains an honest FAIL. Start-up (about 1.1 ms of linked frameworks per
process) and the durable O(n²) `committed_output` are measured and left; see the receipt's Left Undone. Any later
`native_src` edit re-stales `benchmarks/report.*`: rerun `run.py --fresh-root-targets --publish` last."

**`BUGS_AND_ITERATIONS.md` (root), 2026-10-29:** "native_perf_r1 iter 1 — root cause of the 13.4x compute gap: per-node
`Arc` boxing of scalars, per-call address `format!`+`HashMap`, string-dispatched operators, out-of-line helpers without
LTO, `LazyLock` spans, per-call `Type` construction (profiles in `language/reports/native_perf_r1_iter1/profiles/`).
Fixed by representation and emission changes with identical journal rows and diagnostics; republished 4.047x [4.016, 4.080].
Status: unvalidated (round-3 implementation; VAL-C-BENCH still FAIL by owner decision while > 1.25x). Also: a
micro-harness golden check that ignored the record envelope (tooling only, fixed in minutes, retained); a zsh unquoted
`$FILES` test invocation that loaded no module (retained as `tests/o5-py3.11-invocation-error.log`)."

**`language/plan.md`, next steps:** "Performance iteration 2 candidates, by measured size: process start (1.1 ms of
linked `Security`/`CoreFoundation`/`SystemConfiguration` per run; owner decision needed on a per-program dependency graph
or a split runtime crate), arena/pool allocation for list vectors (text remains about 20x kernel), durable
`committed_output` O(n²) shared with the reference (both engines would have to change together), hardware SHA-256
(dependency change)."

**`language/design/native.md`, "Shared Rust ABI" (correction):** "Superseded on 2026-10-29 by
`design/native-performance.md` iteration 1: `value::Val = Value` (scalars inline; `Text(TextValue)`,
`Record(Arc<RecordValue>)` with `Arc<str>` keys, `Union(Arc<UnionValue>)`, `Opaque(Arc<OpaqueValue>)`); generated
functions are `fn f_N(ctx:&mut Context, types:&[Type], args:&[Val], path:&execution::Frame, depth:usize)`; event
addresses are rendered from the frame chain only for a host invocation; `execution::{BinOp, UnOp}` replace operator
strings; `ir::Span.module` is `Cow<'static, str>`; `Control::Error` holds `Box<Diagnostic>`."
