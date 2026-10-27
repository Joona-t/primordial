# Equivalent-work Rust benchmark — research, decisions, plan and tests (VAL-C-BENCH)

Recorded 2026-10-27 by Claude on `claude/primordial-language-continue`, lane
`benchmarks_r1`, before any benchmark code was written. Binding protocol:
`ops/evaluation-protocol.md` revision 1. Contract: `ops/contracts/VAL-C-BENCH.md`.
Nothing here is a performance claim; the roadmap figure of 1.25x geometric-mean CPU
is provisional and unratified and this document does not ratify it.

## Research: what exists and what the protocol fixes

- `language/bench.py` and `apps/benchmark-smoke.json` are in-process reference-interpreter
  microbenchmarks. They have no Rust baseline, exclude startup and RSS, and say so.
  They are not VAL-C-BENCH evidence and are left untouched.
- `primordial compile FILE --output BIN` produces a native executable (backend
  `rust-aot-erased-1`) through a staged Cargo workspace under
  `PRIMORDIAL_CARGO_TARGET_DIR`; the compile receipt records `binary_sha256`,
  `ir_sha256`, `generated_source_sha256`, `runtime_sources_sha256`, `closure_hash`,
  `path_remap` and the rustc version. The native binary accepts `--json`, `--entry`,
  `--inputs`/`--input-file`, `--fuel` (default 100000), `--depth-limit` (1..256,
  default 256), `--store`/`--run-id`, `--capabilities`, `--max-calls` (default 100),
  `--max-output-bytes`, `--timeout`. Successful output is
  `{"status":"complete","value":…}` (pure) or `{"status":"complete","result":…}`
  (durable); failures are `{"status":"error","diagnostic":{"code":…}}` with exit 1.
- The general language has no loops and no mutation. Iteration over a list is
  recursion; `[head, ..tail]` recursion is linear in depth and the depth limit is 256,
  so every workload uses range divide-and-conquer (depth `log2 n`), as the shipped
  applications do. `list_concat`/`list_push` copy (`O(n)` each); the native runtime
  shares list storage by `Arc` but still copies on concatenation. Each expression and
  call spends fuel; fuel accounting is part of what the language costs.
- Arithmetic is checked: overflow is the runtime diagnostic `E_OVERFLOW`, division by
  zero `E_DIV_ZERO`; `%` is truncated remainder exactly like Rust's `%`.
- Text intrinsics: `text_len` (Unicode scalars), `text_concat`, `text_contains`
  (substring), `text_split` (single nonempty separator; `""` splits to `[""]`, like
  Rust `str::split`), `text_join`, `i64_text`, `parse_i64`. No find/index intrinsic.
- Durable intrinsics used here: `remember(Text) -> Artifact<Text>` (store.write),
  `derive(Artifact) -> Artifact` (store.read, store.write, model.call; the builtin
  `extractive-stub-v1` adapter is an in-process deterministic 240-scalar prefix, not a
  model and not a network wait), `compact(Artifact) -> Recovery` (store.read; loads
  and verifies the source closure), `recover(Recovery) -> Outcome<Artifact>`
  (store.read; verifies again), `publish(Artifact) -> Receipt` (store.read,
  outbox.write; closure verified, outbox row and event receipt in one transaction).
  Every operation: scoped admission against the host capability map, argument-reference
  closure validation in its own `BEGIN IMMEDIATE` transaction (except `recover`), then
  the operation plus its `g_events` receipt (`run`, dynamic address, op, SHA-256 of the
  canonical arguments, canonical result) in one `BEGIN IMMEDIATE` transaction with
  `PRAGMA synchronous=FULL`. `derive` commits a `g_intents` row before the adapter
  runs and the artifact, receipt and provider receipt together afterwards.
- Artifact identity: `"sha256:" + SHA-256(canonical({"sources":[…],"text":…}))`, where
  canonical means Python `json.dumps(sort_keys=True, separators=(",",":"),
  ensure_ascii=True)`: every character outside `U+0020..U+007E` except `"` and `\`
  is a `\uXXXX` escape (surrogate pairs above U+FFFF, `\u007f` for DEL); `\n \r \t
  \b \f` use their short escapes. This was checked independently against the
  reference runtime on three Unicode texts before any benchmark code (the
  independently computed ids equalled the stored ids).
- Probe: a 1000-event chain (remember → derive → compact → recover → publish) compiled
  natively ran in 6.6 s wall / 4.25 s user / 1.77 s sys on this host with 5000 event
  rows, 2000 artifacts and 1000 outbox rows, writing a 40 MiB store. That fits the
  60 s timeout but not the disk: this host has about 2.1 GiB free and the lane must
  keep 1 GiB free, so stores of *successful* runs are deleted after verification and
  stores of failed runs are kept.
- The Cargo registry cache holds exactly the crates in `primordial/native_src/Cargo.lock`
  (offline builds). `serde_json 1.0.150`, `rusqlite 0.32.1` (system SQLite through
  `libsqlite3-sys 0.30.1`, the same the native runtime links) and `sha2 0.10.9` are
  available; nothing else is needed for the baselines.
- Reproducibility (`design/reproducibility.md`): two source roots compiled into separate
  fresh target directories gave identical binaries on this toolchain. A fresh target
  directory costs about 900 MiB, which this lane cannot afford twice; the two-root
  identity check therefore shares the readiness target cache (the staged runtime crate
  is identical for both roots) and the limitation is stated in the report.

## Decisions

1. **Four workload families exactly as the protocol fixes them**, one `.prm` program
   each under `benchmarks/workloads/`, self-contained (no imports), using only the
   existing general language and durable runtime. No new syntax, no new intrinsic.
   - `ints.prm`: checked left-to-right accumulation of `List<I64>`; the accumulator is
     threaded through the range recursion so the sequence of checked additions, and
     therefore the step at which overflow occurs, is identical to a sequential fold.
     Result `I64` or `E_OVERFLOW`.
   - `lists.prm`: filter (`v % 3 != 0`), map (`v * 2 - 1`, checked), materialize the
     mapped list, then reduce (checked sum) and count. Result record
     `Reduction { kept, total }` or `E_OVERFLOW`.
   - `text.prm`: records supplied as two parallel lists `ids: List<Text>`,
     `texts: List<Text>` plus `query: Text` (so the same plain JSON file feeds both
     candidates without Primordial's `$type` envelopes). Per record: tokens are maximal
     runs between the six ASCII separators space, tab, LF, CR, VT, FF (empty tokens
     dropped, exactly `apps/apputil.prm::words`); scalar length is `text_len`; a record
     matches when one token equals `query` exactly. Result record
     `Summary { records, tokens, scalars, matches, first_match, longest }`.
   - `durable.prm`: for each event text in order: `remember`, `derive`, `compact`,
     `recover` (matched), `publish`; result `Outcome<List<Artifact<Text>>>` of the
     derived artifacts in event order. Fresh writable SQLite store per run, scoped
     capability map (`store.read/store.write/model.call/outbox.write` on `default`),
     `--max-calls` set to `events + 1`, nothing weakened.
2. **Rust baselines implement the same algorithm in idiomatic form**: the same
   operation order, the same checked arithmetic (`checked_add/mul/sub`, error on
   overflow), the same tokenizer, the same materialized intermediate list, the same
   JSON input parsing (`serde_json`, as the native runtime uses), and for the durable
   family the same hashing (canonical ASCII-escaped JSON, SHA-256), the same scoped
   admission against the same capability file, the same closure validation on every
   artifact argument, the same intent-before-call and receipt-with-result
   transactions, the same `synchronous=FULL` fresh SQLite file and the same table
   shapes (`artifacts`, `g_runs`, `g_events`, `g_intents`, `g_provider_receipts`,
   `g_outbox`). They use loops where Primordial must recurse, and they do not account
   fuel or dynamic addresses of Primordial's form (they use `entry:main/<i>/<op>`).
   This is the disclosed structural difference between the candidates: the protocol
   asks for equivalent work and checked semantics, not for Rust written as if it had
   no loops. Baselines are built with the pinned Homebrew rustc 1.99.1, edition 2021,
   `cargo build --release --offline --locked` (profile: `opt-level=3`, `debug=0`,
   `incremental=false`, matching the native runtime's release profile); the exact
   `rustc` invocation lines from `cargo build -v` are recorded in the evidence.
3. **Inputs are generated by a self-contained SplitMix64 PRNG seeded 26026** (no
   dependence on Python's `random` module internals), written once to fixed files
   under the output directory, and hashed; the report records every input file's
   SHA-256. Integers are drawn from `[-2^40, 2^40]` so timed cases cannot overflow.
   Text records draw 3–12 tokens from a vocabulary that includes ASCII words, Latin
   with diacritics, Greek, CJK, emoji, the sigil `🜂` and a combining sequence, joined
   by separators drawn from `" "`, `"  "`, `"\t"`, `"\n"`, `"\r\n"`. Durable event
   texts are generated sentences with Unicode. The protocol's non-timed cases are
   fixed: empty input for every family; negative-only integers; `[MAX, 1]` and
   `[MIN, -1]` overflow for ints; `[MAX]` map overflow for lists; whitespace-only,
   empty and `\u007f`/surrogate-pair texts for text; a single Unicode event and an
   empty event list for durable.
4. **Goldens are computed independently in the harness** (`goldens.py`), in plain
   Python over the generated inputs, before any candidate runs: sums with explicit
   64-bit range checks, the token rules above, artifact ids by the canonical envelope.
   They never read a candidate's output. Every case (timed sizes and non-timed cases)
   is checked against its golden for both candidates before timing; the durable
   store is additionally checked by direct SQLite queries (artifact count, event
   count, intent count, outbox texts in insertion order). A case failing correctness
   or timing out is reported as failed and excluded from aggregates; no case is
   dropped from the report. The Python reference interpreter is run on the smallest
   size of each family and on the non-timed cases as *supplemental* agreement, never
   timed.
5. **Measurement**: fresh process per run via `subprocess.Popen` + `os.wait4` for the
   child's user+sys CPU and `ru_maxrss` (bytes on macOS); wall by `perf_counter_ns`
   around the process; a watchdog thread kills the child after 60 s (reported as a
   timeout failure). Per size: 3 warm-up pairs discarded, then 20 measured pairs,
   order alternating each pair (candidate first on even pairs). The startup-only cost
   is the empty-input run of the same binary, measured the same way (3 + 20 pairs);
   "measured kernel" figures are full-process minus that candidate's startup median
   and are labelled as derived. The 512 MiB budget is not enforced by the OS here
   (macOS does not honour `RLIMIT_AS` reliably); peak RSS is recorded and any run
   above the budget is flagged. Cache policy: warm OS cache (the same files are read
   repeatedly), fresh store per durable run, no cold-cache control claimed.
6. **Statistics** (`report.py`, stdlib only): per case and candidate: all samples,
   mean, sample variance, p50, p95 (nearest-rank), min, max for CPU, wall and RSS;
   paired bootstrap (1000 resamples, `random.Random(26026)`) of the ratio of mean CPU
   (candidate / Rust) with 2.5/97.5 percentiles; the geometric mean of the per-case
   CPU ratios over *valid* compute cases (ints, lists, text; durable is reported
   separately because it is dominated by SQLite durability, not language execution),
   with a joint bootstrap interval. A ratio whose interval excludes 1 and differs by
   more than 5 % is labelled "provisional meaningful difference"; otherwise
   "inconclusive". The report states the roadmap threshold is provisional and
   unratified and makes no parity claim.
7. **Candidate identity**: `language/` is copied to two clean roots under
   `/private/tmp/benchmarks_r1/roots/`; every workload is compiled from both roots
   (and from the checkout); the three `binary_sha256` values must agree, and the
   timed binary is root one's. Cargo.lock hashes, rustc version, path remapping,
   runtime source hash, closure hashes and baseline binary hashes are all in
   `report.json`.
8. **Host description and contamination**: the report records `uname`, CPU brand, core
   count, memory, OS version, Python version, rustc/cargo versions, and the stated
   fact that other agents were running builds and tests on this machine concurrently.
   Timings are reported as taken; none are deleted.
9. **One canonical way**: a single harness `run.py` with `--out`, `--pairs`,
   `--warmups`, `--sizes` (full protocol sizes by default; `tiny` for tests) and
   `--families`. The report writer is `report.py`; input generation and goldens are
   `goldens.py`. No product code (`language/primordial/*`) and no existing test is
   touched; no new diagnostic code is introduced.

## Plan

1. Write the four `.prm` programs; check them with `primordial check`; run the tiny
   cases through the reference interpreter and compare with the goldens.
2. Write the baseline crate (`benchmarks/baseline`: one package, four binaries, a
   shared `common` module for JSON output and canonical hashing); generate
   `Cargo.lock` offline; build with `--release --offline --locked -v`.
3. Write `goldens.py`, `report.py`, `run.py`; run at `--sizes tiny` end to end, then
   the full protocol run into `reports/benchmarks_r1/run-1/`.
4. Write `tests/test_benchmarks.py` (tiny sizes, no Cargo): input determinism and
   hashes, golden properties including the overflow and Unicode cases, canonical
   escaping against `json.dumps`, report schema from a synthetic sample set, bootstrap
   determinism. Run only that file.
5. Write the receipt `reports/benchmarks_r1.md` with every failure, limitation and the
   provisional/unratified statement.

## Tests (decisive)

- Generating inputs twice yields identical bytes and the recorded SHA-256s.
- Golden for `[MAX, 1]` is `E_OVERFLOW`; for `[MIN, -1]` too; `[]` is 0; negatives sum.
- Golden tokenizer: `"a\tb\n\nc  d\u000b e\u000cf"` has 6 tokens; `"  "` has 0;
  `text_len("🜂é")` is 2; a query matching only as a substring does not count.
- Canonical escaping equals `json.dumps(..., ensure_ascii=True, sort_keys=True,
  separators=(",",":"))` for a text containing `"`, `\`, DEL, U+00E9, U+1F702 and
  control characters; artifact ids for a chain equal the independent reference ids
  recorded above.
- `report.summarize` on synthetic samples: p50/p95 by nearest rank, variance, bootstrap
  interval contains the point ratio and is identical on a second call (seeded);
  failed cases are excluded from the geometric mean but present in `cases`.
- `report.json` schema: required top-level keys and per-case keys exist and the
  markdown contains the words "provisional" and "unratified".

## Findings while implementing (2026-10-27, after the plan above)

Recorded as they were observed; none changes the protocol, and no product code was
edited.

- **Host input boundary.** Both engines refuse a host input file above 1 MiB:
  the reference interpreter answers `E_LIMIT "Source exceeds 1 MiB"` and the native
  binary `E_LIMIT "Host file exceeds 1 MiB"`. The generated 100k inputs are 1.35 MB
  (ints, lists) and 7.0 MB (text); `--inputs` on the command line cannot carry them
  either (macOS `ARG_MAX` is 1 MiB). The 100k cases therefore fail correctness at the
  host boundary for the Primordial candidate and are reported as failed cases, not
  worked around by shrinking the values or splitting the input. Whether the boundary
  should move is an owner decision (`ops/decisions/native-input-boundaries.md`).
- **Fuel.** The default fuel (100 000) is exhausted by `text` at 1 000 records. The
  harness passes `--fuel 1000000000000` to both Primordial engines and records it.
  Fuel is a host budget, not a semantics change; accounting it is part of the cost.
- **Durable store growth.** A 1 000-event Primordial run writes a 495 MB store; 486 MB
  of it is `g_intents.identity`, because each model-call intent embeds the full run
  identity including the complete inputs (the 279 KB event list, ASCII-escaped). The
  Rust baseline stores an input hash in its intent row (3.9 MB store). This is a
  disclosed structural difference and a finding about the runtime's cost model, not
  something the baseline is made to imitate. Stores of successful runs are deleted
  after verification; only the stores of failed *verification* runs are kept.
- **Timing budget.** At 1 000 events the native Primordial run took about 15 s wall
  (12 s user, 2.7 s sys) in a probe against 1.7 s for the baseline; everything fits
  the 60 s timeout.
- **Compile cache.** `primordial compile` reuses the shared target cache, so a
  recompile of an unchanged workload takes about a second; the first compile of a
  new program takes about 14 s on this host.

## Repair 1 (2026-10-27, after `validation/bench_scrutiny_r1/report.md`)

Recorded by the benchmarks repair lane. The validator's four product findings, what was
reproduced, and what changed. Nothing here revises the protocol or the roadmap figure.

- **Type-strict golden comparison** (validator finding 5). `run.py` compared normalized
  output with Python `==`, under which `true == 1` and `42.0 == 42`; a candidate printing
  a bool or float for an integer result would have passed. `run.py` now compares
  type-tagged forms (`typed`/`strict_equal`): bool, int, float, text, null, list and
  record are distinct, record keys must match exactly. Run-1's results stand (the
  validator's strict rerun found no mismatch); the hole was latent.
- **Checked counters in the `text` baseline** (finding 2). `text.rs` accumulated
  `records`, `tokens`, `scalars` and `matches` with `+=` on `i64`; the release profile
  sets no `overflow-checks`, so those additions wrap (`rustc -O` on `i64::MAX += 1`
  prints `-9223372036854775808`; retained in the repair receipt). The workload's
  `acc.tokens + count` is checked. The counters now go through `common::checked_add`
  (`E_OVERFLOW` on overflow, as `ints.rs`/`lists.rs` already did) and lengths through
  `common::count` (`i64::try_from`), and `tests/test_benchmarks.py` lints the baseline
  sources for compound assignment, `wrapping_`/`unchecked_`/`saturating_`/`overflowing_`
  and `as i64` casts. `overflow-checks = true` was rejected as the fix because it would
  change the profile of every instruction in the baseline, not just the four counters,
  and the native runtime's release profile is the one the baselines mirror. Unreachable
  at protocol sizes (3 638 188 scalars at most), so no measured value changes; the
  binaries' hashes do.
- **Measured kernel CPU and wall** (finding 3). In a fresh-process-per-run design the
  kernel can only be measured by the process itself. Both candidates now accept an
  opt-in host flag `--timing` and print one JSON line on **stderr**
  (`{"timing":{"schema":"primordial-timing-1","startup_cpu_seconds":…,
  "kernel_cpu_seconds":…,"kernel_wall_seconds":…}}`); stdout, exit codes and every
  diagnostic are unchanged, nothing is printed when the kernel fails, and the running
  program cannot observe or request it. Process CPU is `CLOCK_PROCESS_CPUTIME_ID`,
  wall a monotonic `Instant`, the same clocks in `native_src/src/cli.rs` and
  `benchmarks/baseline/src/common.rs`. Kernel boundaries, the same on both sides:
  **start** after the host has parsed the input bytes into generic JSON (and, for
  durable runs, after the store is open and the run row exists); **end** when the result
  value has been typed/validated and encoded, before it is printed (and, for durable
  runs, before the run result row is finalized). Typed input decoding is therefore
  inside the kernel on both sides (`value::from_json` / `common::i64_list`); the Rust
  durable baseline moved its typed decoding after the store open to match
  `DurableHost::open` → `evaluate` in the native CLI. `startup_cpu_seconds` is the
  process CPU consumed before the kernel began (dyld, IR verification, host JSON
  parsing, store open). Checked here: `CLOCK_PROCESS_CPUTIME_ID` and `getrusage` agree
  to 1 µs on this macOS (busy-loop ratio 1.000; child `wait4` CPU 0.04184 s vs in-process
  startup+kernel 0.04180 s for `bench-text` on 100k records). `report.py` summarizes
  `kernel_cpu`/`kernel_wall` per candidate with the count of runs that reported no
  timing line, bootstraps their paired ratios, adds geometric means of the measured
  kernel CPU ratio beside the full-process ones, and keeps the former derived figure as
  `derived_kernel_cpu`, labelled derived, as a cross-check. Schema is now
  `primordial-benchmark-report-2`. The reference interpreter did not get `--timing`:
  it is never timed and `__main__.py` is being edited by another lane.
- **The 1 MiB host input boundary** (finding 1) is **not changed here**. Root cause, from
  reading both engines: the native CLI reads `--input-file` through the same `read()`
  that bounds host *configuration* files (capabilities, registry, receipts) at 1 MiB
  (`cli.rs`), and the reference CLI reads it through `read_source`, the *source-file*
  reader, whose diagnostic even says "Source exceeds 1 MiB" (`__main__.py`). `SPEC.md`
  bounds source (1 MiB), IR (2 MiB) and a single text literal (1 MiB); neither it nor
  `ops/decisions/native-input-boundaries.md` names an input-file bound. The limit is
  therefore inherited, not decided — but moving it changes what both engines accept, and
  the durable runtime embeds the whole input in every intent identity (a 7 MB input would
  mean 7 MB per intent row), so it is the three-engine host-boundary decision the lane,
  the validator and the task description all assign to the owner. A scratch trial in a
  copy of `language/` (not the checkout) with the `--input-file` bound alone raised to
  64 MiB is recorded in `reports/benchmarks_repair_1.md` so the decision can be made on
  numbers; the frozen protocol was not amended.
