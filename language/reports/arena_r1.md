# Receipt: arena_r1, performance iteration 2 item 1: pooled list buffers (2026-10-31)

Lane `arena_r1`, implementer, Primordial night round 4 phase A. Branch `claude/primordial-language-continue`,
product HEAD de4712b. All work in the scratch copy `/private/tmp/arena_r1/tree/` (rsync of the product tree
without `.git`, `.venv`, `out`; its own `git init` so the patch could be cut) with the lane's own cargo target
`/private/tmp/arena_r1/target`. The product tree received only this receipt, the patch
`reports/arena_r1/arena.patch` and `reports/arena_r1/measurements/`. No git commit. Nothing here is a validator's
verdict; every number is the implementer's own measurement on a loaded shared machine (load averages are in
every measurement file).

## Summary

**Pooling the list buffers removes 45% of the text workload's allocations and 80% of the lists workload's, and
makes text 10–11% and lists-100k 8% faster in full-process CPU, outside the measured noise; ints is unchanged
inside the noise; outputs, diagnostics and journal rows are byte-identical on 66/66 comparisons.** The change is
confined to `native_src/src/value.rs` (the `ListValue` representation: `Arc<Vec<Val>>` buffers taken from and
returned to a bounded per-thread pool) and three lines each in the `text_split`, `list_push` and `list_concat`
intrinsics of `execution.rs`; the emitter, every language rule, limit, diagnostic text, journal row and the
release profile, `Cargo.toml` and `Cargo.lock` are untouched. Tests: see "Tests" (the twelve named files).
`recommend_apply`: see the last section.

## Setup (exact)

- Toolchain: `~/.local/bin/python3.11` (3.11.17), `PYTHONPATH=/private/tmp/arena_r1/tree/language`; Homebrew
  `cargo 1.99.1`, `rustc 1.99.1`, always `--offline --locked`; `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/arena_r1/target`
  (never the shared target); `PRIMORDIAL_LEAN=/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean`
  (present, passed to the tests, not otherwise used by this lane). `PRIMORDIAL_LIVE_TRIAL` never set; no network.
- Inputs and goldens: `benchmarks/goldens.catalog('protocol')` written to `/private/tmp/arena_r1/inputs/`
  (`measurements/gen_inputs.py`, listing with sizes and input hashes in `measurements/inputs.txt`); one lockfile
  per workload from `python -m primordial lock` (`measurements/build_base.sh`). Workloads, goldens, baselines and
  the protocol were not edited.
- Binaries: `python -m primordial compile benchmarks/workloads/<f>.prm --json --output … --emit-rust … --no-notices`
  for ints, lists, text, durable; baseline runtime hash `8a6d503e…` (`measurements/build_base.log`), pooled runtime
  hash `9253994d…` (`build_new2.log`, the measured binaries) and `5f69e2e4…` (`build_new3.log`, after a one-line
  comment fix: binaries byte-identical to `new2`, checked by `shasum`: ints `15c7c8dd…`, lists `9a9fd2e3…`,
  text `be370066…`, durable `e221e483…` in both).
- Micro-harness: `measurements/bench.py`, the iteration-1 harness with only its three paths changed to this lane's
  scratch (fresh process per run, CPU from `wait4`, kernel CPU from `--timing`, p50 of n after one warm-up, golden
  check through `run.py`'s `normalize`/`strict_equal`). Drivers: `measure.sh` (one binary set, three sessions),
  `measure_alt.sh` (base and pooled alternating per session).

## Baseline and noise band (step 1)

`measurements/base.txt`: three sessions, n = 15 per case, 07:57, load 4.56–4.85. p50 full-process CPU (ms) per
session: ints-n100000 14.3 / 14.5 / 14.7; lists-n100000 31.7 / 32.2 / 32.3; text-n10000 51.1 / 52.0 / 52.5;
text-n100000 480.6 / 482.8 / 482.3. Three more base sessions were taken later, alternating with the pooled
binaries (`alt-base-new2.txt`, 08:06, load 5.5–7.1): text-n100000 479.2 / 476.6 / 475.5, lists-n100000 32.7 /
31.8 / 31.8. The noise band used below is the p50 spread over all six base sessions per case (table).

## Hypothesis and profile evidence (step 2)

Hypothesis (from `design/native-performance.md` line ~224 and iteration 1's "Left Undone"): in the text and lists
workloads a large share of the remaining kernel time is the allocator working for list containers, because every
list is two heap blocks (`Arc<Vec<Val>>`: a 40-byte block for the counts and the `Vec` header, and the element
buffer) and the programs build and discard a list per split, per `list_concat` node and per one-element literal.

Evidence, two instruments, both on scratch builds that were never put in the tree:

1. `/usr/bin/sample <pid> 5 1 -mayDie` on debuginfo builds (`[profile.release] opt-level=3, debug=1,
   strip="none"`, own target) of the generated text and lists programs, text on the protocol's 100k input, lists on a
   1 000 000-value input of the protocol's shape (`goldens.generate`). Merged top-of-stack shares on the execution
   thread (`measurements/profiles/*-merged-categories.txt`, categorizer `categorize2.py`, excerpts of each sample
   file in `profiles/*-top-of-stack.txt`; the samples are few because each run is 0.3–0.45 s):
   text 100k (3 runs, 916 samples): malloc/free/realloc 26.9%, `Value` drop glue / `Arc::drop_slow` 15.4%,
   `Value::clone` 3.9%, memmove 6.6%, split search / UTF-8 7.9%, `binary`/`index` 9.1%, `intrinsic` body 5.9%,
   generated bodies 13.0%. lists 1M (2 runs, 310 samples): malloc/free 15.5%, drop glue 24.2%, clone 10.3%, list
   copy (`extend`/`Cloned`) 8.7%, generated bodies 23.9%.
2. A counting `#[global_allocator]` wrapper over `System` with a size-class histogram, prepended to the generated
   source of a scratch build (`measurements/alloc_count.rs`, `build_count.sh`, `run_count.sh`; exact counts of every
   Rust allocation in the process, `measurements/alloc-base.txt`):
   - text-n100000: **8 231 086 allocations** per run; by size: 40 B × 2 392 924 (the `Arc<Vec<Val>>` block, one
     per list: 24 lists per record), 24 B × 1.11M and 16 B × 0.94M (`Arc<str>` of short texts), 32 B × 1.02M
     (one-element list buffers: the `[parts[low]]` literals, 7.3 per record), 128 B × 665k (the first growth of
     `text_split`'s `Vec`, 6.6 per record), 64 B × 399k and 96 B × 191k (two- and three-element buffers from
     `list_concat`), 544 B × 100 003 (one `BTreeMap` leaf per `Summary` record), 88 B × 168k (`Arc<RecordValue>`).
     List containers are about 4.8M of the 8.2M allocations (58%).
   - lists-n100000: **368 834 allocations**: 40 B × 200 000 (one block per list: 100k leaves + 100k `list_concat`
     nodes), 32 B × 89 535, 64 B × 31 134, 96 B × 13 264, then the longer buffers; about 95% list containers.
   - lists-n1000000: 3 616 259 allocations, 2 000 000 of them the 40-byte blocks.

So the hypothesis holds for the count; the profile puts allocator plus drop paths at 42% (text) and 40% (lists)
of kernel samples, of which the list share is the majority by count. (The `sample` shares are coarse; the
allocation counts are exact.)

## Change (step 3): a bounded per-thread pool of list buffers, not an arena

An arena (never free until the run ends) was rejected before writing it: text-100k creates 2.4M lists per run,
an arena would retain hundreds of MiB against the protocol's 512 MiB budget and the measured 47 MiB peak. A pool
keeps the two blocks of a list alive after its last owner drops and hands them to the next list.

`value.rs` (`reports/arena_r1/arena.patch`):

- `ListValue.values` is now `ManuallyDrop<Arc<Vec<Val>>>` (field private; `slice()`, `tail()`, `start`, `len`
  unchanged; `Clone`/`Debug` derived as before). `impl Drop for ListValue`: take the `Arc`; if
  `Arc::strong_count == 1` (one load; the common case of a shared list losing one owner, every cloned argument,
  costs exactly that load more than before) call `recycle`, which `clear()`s the elements first (so nested lists
  recycle their own buffers before the pool is borrowed), keeps the buffer only when its capacity is at most
  `POOL_CAPACITY` = 1024 elements and the pool holds fewer than `POOL_LIMIT` = 256 buffers, and otherwise drops it
  exactly as before. Pool: `thread_local! RefCell<Vec<Arc<Vec<Val>>>>`, accessed through `try_with` so a thread in
  teardown falls back to plain drops. Bound: at most 256 × 1024 × 32 B = 8 MiB held per thread beyond the live
  values (measured peak RSS moved by +0.2 MiB on lists, −0.2 MiB on text).
- `ListValue::new(Vec<Val>)` (unchanged signature, used by `value::list`, the emitter's literals and `from_json`)
  moves the elements into a pooled buffer when one exists, else wraps the `Vec` as before.
- New `ListBuilder` (`with_capacity`, `len`, `push`, `extend_from_slice`, `finish`): an exclusively owned pooled
  buffer under construction, used by `text_split`, `list_push` and `list_concat` in `execution.rs` in place of
  `Vec::new()` / `to_vec()` / `Vec::with_capacity` + `value::list`. The three limit checks and their texts are the
  same lines as before; on the `E_VALUE_LIMIT` return the partial builder is dropped normally.
- One `unsafe` block: `ManuallyDrop::take` in `drop`, with the one-line argument that `drop` runs once and nothing
  reads the field afterwards. `Val`/`Value` stay `Send + Sync` (a buffer recycled on another thread goes to that
  thread's pool, which is fine for the global allocator either way). No `static` holds a `Value`.
- Semantics argument: elements are dropped at the same point as before (`clear()` at last-owner drop); nothing
  observable depends on heap addresses; limits (1 000 000 values, 16 Mi characters, nesting 128) and their
  diagnostics are untouched; `validate`, `to_json`, `match_tag`, `match_payload`, `index`, `list_get`, `list_len`
  read lists through `slice()`/`len` as before. Checked, not only argued: "Equivalence" below.
- Not changed: the emitter (`native_backend.py`), every other runtime file, `Cargo.toml`, `Cargo.lock`, the release
  profile, the IR, the diagnostic registry, any test. `rustfmt --check` on `value.rs` and `execution.rs`: clean
  (`cargo fmt --check` also reports two pre-existing diffs in `cli.rs` and `durable.rs` that are not this lane's).

A first build without the `strong_count` fast path (`measurements/new.txt`) made ints-n100000 slower
(14.3–14.7 → 15.1–16.4 ms; `Arc::get_mut`'s weak-count CAS ran on every drop of a shared list clone, about 200k
per run in `sum_range`); the fast path removed that (table), and that first build is kept as the failed attempt.

## Before / after (step 5)

Same harness, n = 15, alternating sessions base / pooled / base / pooled / base / pooled (`alt-base-new2.txt`,
08:06:20–08:07:18, load 7.11 falling to 5.48; the pooled binaries are `new2`, byte-identical to the patch's
`new3`). Table generated by script from the files (`measurements/summary-table.md`); noise band = p50 spread of
the six base sessions (`base.txt` + the three base sessions here).

| case | base p50 CPU ms (3 sessions, median) | pooled p50 CPU ms (3 sessions, median) | delta of medians | base noise band | clears band? | kernel p50 ms base → pooled | RSS MiB |
|---|---|---|---|---|---|---|---|
| ints-n1000 | 3.5 / 3.0 / 3.0 (3.0) | 4.3 / 3.1 / 3.1 (3.1) | +0.1 (+3.3%) | 0.5 | no (inside noise) | 0.1 → 0.1 | 7.1 → 7.1 |
| ints-n10000 | 4.5 / 4.0 / 4.1 (4.1) | 5.0 / 4.1 / 4.0 (4.1) | +0.0 (+0.0%) | 0.8 | no (inside noise) | 0.8 → 0.8 | 7.9 → 7.8 |
| ints-n100000 | 14.8 / 14.3 / 14.3 (14.3) | 14.4 / 14.8 / 14.3 (14.4) | +0.1 (+0.7%) | 0.5 | no (inside noise) | 8.1 → 8.1 | 16.6 → 16.5 |
| lists-n1000 | 3.8 / 3.4 / 3.4 (3.4) | 4.0 / 3.5 / 3.3 (3.5) | +0.1 (+2.9%) | 0.4 | no (inside noise) | 0.3 → 0.3 | 7.7 → 7.6 |
| lists-n10000 | 6.5 / 6.0 / 6.1 (6.1) | 5.9 / 6.1 / 5.7 (5.9) | −0.2 (−3.3%) | 0.5 | no (inside noise) | 2.5 → 2.3 (−8.0%) | 9.2 → 9.2 |
| lists-n100000 | 32.7 / 31.8 / 31.8 (31.8) | 29.3 / 30.3 / 29.0 (29.3) | **−2.5 (−7.9%)** | 1.0 | **yes** | 25.2 → 22.6 (−10.3%) | 21.5 → 21.7 |
| text-n1000 | 8.6 / 8.4 / 8.3 (8.4) | 8.2 / 8.3 / 7.8 (8.2) | −0.2 (−2.4%) | 0.4 | no (inside noise) | 4.4 → 3.8 (−13.6%) | 8.9 → 8.7 |
| text-n10000 | 51.5 / 51.5 / 51.3 (51.5) | 45.8 / 46.7 / 45.5 (45.8) | **−5.7 (−11.1%)** | 1.4 | **yes** | 43.7 → 38.0 (−13.0%) | 12.3 → 12.2 |
| text-n100000 | 479.2 / 476.6 / 475.5 (476.6) | 429.3 / 429.2 / 416.6 (429.2) | **−47.4 (−9.9%)** | 7.3 | **yes** | 433.4 → 383.6 (−11.5%) | 47.0 → 46.8 |

Allocation counts after (`alloc-new2.txt`, same counting build against the pooled runtime): text-n100000
8 231 086 → **4 495 506** (−45%; the 40-byte blocks 2 392 924 → 69 202, the 128-byte split buffers 664 890 → gone
from the top sizes; reallocs 153 511 → 189); lists-n100000 368 834 → **73 943** (−80%); lists-n1000000 3 616 259 →
675 874 (−81%). What remains in lists is the 32-byte `Vec::from([x])` of each one-element literal (66 900 ≈ the
kept count), which the emitter allocates before `ListValue::new` moves it into a pooled buffer: an emitter-level
change the brief did not ask for (below). After-profile of text (`profiles/new2-text-100k-merged-categories.txt`,
337 samples): malloc/free 26.9% → 15.1%; `recycle` itself 2.1%.

The n = 1000 cases are process-start dominated (about 3 ms of the 3–8 ms) and inside the noise either way; their
kernel p50s move the same way as the larger cases.

## Equivalence (step 3, checked)

`measurements/equiv.sh` → `equivalence-base-vs-new2.txt`: **66 comparisons, 66 identical, 0 different.** For
every protocol case (the 16 timed and 14 edge cases minus the 1M scratch input): JSON mode and text mode
(`--json` and without), stdout, stderr and exit code byte-compared between the baseline binary and the pooled one;
the six durable cases additionally with a fresh store each and a full ordered dump of all eleven tables
(`artifacts`, `g_children`, `g_events`, `g_intents`, `g_mailboxes`, `g_messages`, `g_outbox`,
`g_provider_receipts`, `g_reconciliations`, `g_runs`, `g_state`; 10 012 dump lines at n = 1000) compared;
plus `E_BUDGET` at `--fuel 20000` (text-n1000), `--fuel 5000` (lists-n10000) and `--fuel 1` (ints-n1000, text
mode), and a crafted 1 000 001-space text that drives `text_split` to the `E_VALUE_LIMIT "Split exceeds1000000
values"` return through the new builder's error path (JSON and text mode): all identical, including the
diagnostic's line/column/source fields. `E_OVERFLOW` and `E_BOUNDS`-free edge cases are among the 14.

## Tests (step 4)

Command, from `/private/tmp/arena_r1/tree`, with `PYTHONPATH=…/tree/language:…/tree/language/tests`,
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/arena_r1/target`, `PRIMORDIAL_LEAN` as above:
`python3.11 -m unittest language/tests/test_native_execution.py test_native_general_ir.py test_native_durable.py
test_native_applications.py test_native_build.py test_native_perf.py test_native_transport.py
test_native_transport_integration.py test_durable_policy.py test_input_boundary.py test_compile_hardening.py
test_lockfile.py -v` (twelve files: every `test_native*.py` plus the four named).

- First run (`measurements/tests/listed-py3.11.log`, `PYTHONPATH` without the tests directory): **Ran 124 tests,
  123 ok, 1 error**, the error being the loader: `test_native_transport_integration.py` line 13 does
  `import test_native_transport as support`, which resolves only with `language/tests` on the path (as
  `unittest discover -s language/tests` provides). An invocation defect of this lane, kept as evidence; no product
  meaning.
- Rerun with the tests directory on the path (`measurements/tests/listed-py3.11-rerun.log`): **Ran 125 tests in 123.915s, OK (exit 0)**; per file: test_compile_hardening 23, test_durable_policy 9, test_input_boundary 9, test_lockfile 11,
  test_native_applications 3, test_native_build 5, test_native_durable 16 (its module loads as
  `primordial_native_durable_tests`), test_native_execution 10, test_native_general_ir 7, test_native_perf 23,
  test_native_transport 7, test_native_transport_integration 2
  (sum 125; counts from the 125 test headers in the `-v` log). No failures, no errors; see the log for any skips.

Python 3.15 was not run (the brief names 3.11.17). The whole suite (`unittest discover`) was not run (integrator's
step). Native checker != native execution; tests != proof: the equivalence checks above are the execution evidence.

## What I did not do

- No emitter change: the remaining per-literal `Vec::from([x])` allocation (66 900 in lists-100k, about 730k in
  text-100k) would need `value::list` to take `impl IntoIterator` and the emitter to render list literals as arrays;
  the representation does not force it, and an emitter edit moves every generated-source hash. Candidate for the
  next item, with its own measurement.
- No protocol run (`benchmarks/run.py --publish`): the integrator applies this patch last and reruns the frozen
  protocol with fresh root targets; every published benchmark identity is re-staled by the runtime hash change
  (`8a6d503e…` → `5f69e2e4…`).
- No arena; no allocator dependency (`mimalloc` or similar would be a `Cargo.toml`/`Cargo.lock` change); no pool
  for `Arc<str>` texts, records or unions (texts are the next largest count: 24 B and 16 B `Arc<str>` × 2.0M in
  text-100k, but `TextValue` already shares split pieces and the joined strings are the program's own).
- No durable or ints measurement beyond the table and equivalence (durable allocates few lists; ints none after
  input decode); no 3.15 run; no whole-suite run; no Lean work.
- `design/native-performance.md`, `VALIDATION.md`, `REMEMBRANCE.md`, `BUGS_AND_ITERATIONS.md` not edited (not in
  this lane's allowed files); suggested text in "For the integrator".

## recommend_apply

**true.** Every listed test file passed in the scratch copy (the rerun above; the first run's single error was the
loader invocation, not a test), the improvement is outside the measured noise on the workloads the hypothesis named
(text-n10000 −11.1% against a 1.4 ms band, text-n100000 −9.9% against 7.3 ms, lists-n100000 −7.9% against 1.0 ms), no
other case moved beyond its band (ints-n100000 +0.1 ms against 0.5 ms; every n = 1000 case inside its band), and the
observable behaviour is byte-identical on 66/66 comparisons including journal dumps and limit diagnostics. Caveats
that stand: implementer's measurements on a loaded machine, n = 15 per session; the protocol run itself is the
integrator's, and the published identities are re-staled by this patch.

## For the integrator

- Apply: `git apply language/reports/arena_r1/arena.patch` from the repository root (`apply --check` passed against
  HEAD de4712b at 08:14, patch sha256 `5f79db5a…`, 196 lines, two files, no new files). Then rerun the protocol with
  `--fresh-root-targets --publish` last, after every other lane's native edits.
- `design/native-performance.md`, new section "Iteration 2, item 1 (lane `arena_r1`, 2026-10-31)": pooled list
  buffers (the mechanism, bounds 256 × 1024 elements, the `strong_count` fast path and the ints regression it
  removed), allocation counts before/after, the table above, and the remaining literal allocation as the next
  candidate.
- `BUGS_AND_ITERATIONS.md` (root), 2026-10-31: "arena_r1: list containers were 58% of 8.2M allocations per
  text-100k run and 95% of 369k per lists-100k run (two blocks per list); a bounded per-thread pool of
  `Arc<Vec<Val>>` buffers cut them to 4.5M / 74k and full-process CPU by 10–11% (text) and 8% (lists-100k) outside
  the noise, outputs and journals byte-identical (66/66). First build regressed ints 5% through `Arc::get_mut` on
  shared drops; fixed with a `strong_count` check before it. Status: unvalidated."
- Ledger rows: queued in `~/.claude/data/ledger-pending.jsonl` ("queued, not recorded": the mini does not resolve
  from this network).

## Scratch and disk

`/private/tmp/arena_r1/`: tree copy 389 MiB, cargo target 649 MiB, inputs 25 MiB, binaries 4 × 18 MiB, logs and
measurements; peak during the lane about 4.0 GiB (two debuginfo profiling targets of 660 and 374 MiB and 1.9 GiB
of durable equivalence stores and dumps, all deleted once their evidence was captured; the budget of 3 GiB was
exceeded for about ten minutes, with 6.3 GiB still free on the disk at the lowest point); **1.1 GiB at the end**,
9.1 GiB free on the disk. No `target/` inside `native_src`; no file in the product tree outside
`language/reports/arena_r1*`.
