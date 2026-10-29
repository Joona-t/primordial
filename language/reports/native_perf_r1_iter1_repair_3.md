# Repair receipt: native_perf_r1, iteration 1, repair round 3 (2026-10-29)

Repair agent: Claude (Fable 5.1), round 3 of the night session, started 13:30 local. Assigned by the validator report
`validation/bench_scrutiny_r2_iter1_revalidation_r2/report.md`: N0 (high, stale published identities after repair 2,
repair-2 receipt unwritten, design record claims a republish that did not occur), N1 (`host_options.counter` strips
C0 separators), N2 (two bad host budgets named in different order), N3 (pre-existing: tampered lock module `path` /
`bytes` accepted by a binary), N4 (compile receipt does not record the embedded entry path). This is the third and last
repair round the owner allows for the lane. Written early and extended as the work proceeds; the work log at the end is
chronological. Every count below comes from a command run in this session; nothing is inherited as evidence.

Tree at start: HEAD 510e7db plus the lane's uncommitted iteration-1, repair-1 and repair-2 work (17 modified files, the
lane's untracked receipts, design record, `host_options.py`, `tests/test_native_perf.py`, validation directories); not
clean, as expected for an uncommitted repair chain. Toolchain: `~/.local/bin/python3.11` (3.11.17), `.venv/bin/python`
(**3.15.2**; the task text said 3.15.1), cargo 1.99.1 (Homebrew), shared
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`, Lean 4.35.0 pinned path. Disk free at
start 6.1 GiB, load 2.11 3.09 4.14. Scratch: `/private/tmp/native_perf_r1_repair_3/` (left in place). Evidence:
`reports/native_perf_r1_iter1_repair_3/`. The ledger on the mini was unreachable (hostname does not resolve); three
ledger rows are queued in `~/.claude/data/ledger-pending.jsonl`, not recorded.

## Summary

All five assigned defects reproduced on both engines before any edit (`repro/before.json`: 26 cases, **8 equal**;
published identities 12/24 equal; compile receipt without `entry_path`) and fixed at the cause, nothing weakened:
**N1** `host_options.counter` strips an explicit `WHITE_SPACE` string equal to Rust's `White_Space` set (the two sets
differ in exactly U+001C..U+001F, computed over every code point); **N2** `deadline` makes the finite/positive statement
at the parse point as `cli.rs` does and `budget_from_args` judges `--timeout`, `--max-output-bytes`, `--max-calls` in the
binary's order; **N3** `lock.rs` makes every static module-entry statement the reference makes (`bytes` within
`0..=MAX_SOURCE_BYTES`, `E_LOCK_ESCAPE`, `E_LOCK_INVALID "Lock entry for … points at … instead of …"`) with the
reference's words in its order; **N4** the compile receipt and the published benchmark candidates record `entry_path`.
After (`repro/after.json`): **24/26 equal**; the two left are the documented native limits (a wrong module `sha256`
needs module bytes a binary does not carry; `bytes` = 2^70 is refused by both with `E_LOCK_INVALID` and different
messages because serde parses it as a float and the hash statement fires first). Pins: 2 new tests and 4 new shapes in
`tests/test_native_perf.py` (**20/20** on 3.11.17); the lane's related test files **187 OK on 3.11.17 and 187 OK on
3.15.2** (+ `test_native_transport_integration` 2/2 on each through `discover`). **N0**: the repair-2 receipt's three
"(in progress)" sections are completed as dated addenda that say what did and did not happen, the design record's false
sentence is corrected in place, and because `lock.rs` is a runtime source the frozen protocol was rerun with
`--fresh-root-targets --publish` as the **last** step after the last native edit; result below. VAL-C-BENCH remains an
honest FAIL against the unratified 1.25x by owner decision; this repair changes no performance mechanism. Unvalidated:
every claim here is the repair agent's.

### Protocol rerun (last step)

From `language/`: `PRIMORDIAL_CARGO_TARGET_DIR=… PYTHONPATH=. python3.11 benchmarks/run.py --out
reports/native_perf_r1_iter1_repair_3/protocol-run --scratch /private/tmp/native_perf_r1_repair_3/protocol-scratch
--fresh-root-targets --publish benchmarks` (13:45–13:53 local, 2026-10-29T11:45:52Z → 11:53:20Z; exit 0;
`protocol-load-before.txt` 5.65 5.52 4.60 — my own related-test runs had just finished —, `protocol-load-after.txt`
2.98 3.86 4.24; the harness disclosed in `limitations` that other agents ran on the host; stdout in
`protocol-stdout.log`). Result (`benchmarks/report.md` / `report.json`, **byte-identical** to
`reports/native_perf_r1_iter1_repair_3/protocol-run/` by `cmp`; sha256 `7b00e5b82b7d…` / `27ebf5bc5e26…`): **30/30 cases
valid, 0 failed, 818 samples**; identity agrees 3/3 (checkout, root-a, root-b with fresh targets) for all four workloads —
ints `0a16758d07c9…`, lists `f4d02cd19d3c…`, text `23f59d0dc051…`, durable `3815ca6c2ddd…`; `runtime_sources_sha256`
`c848ad1e35d8efad95bb6c692f9cc7a2f9cc8b0a0017d67572866635bc862b0c` (the tree's; `89829b73…` at repair 1); each
candidate now records `entry_path` (`ints.prm`, `lists.prm`, `text.prm`, `durable.prm`); Rust baselines unchanged
(`62b804cf…`, `e4f7a788…`, `c9794a40…`, `31653022…`). Compute geometric-mean CPU ratio **4.149 [4.110, 4.193]** (repair 1
published 4.121 [4.080, 4.157]; iteration 1 4.047 [4.016, 4.080]); measured-kernel 26.057 [25.621, 26.483] (was 25.868
[25.419, 26.312]); durable 2.287 [2.271, 2.304] (was 2.318 [2.305, 2.330]). Per case (CPU, point): ints 1.96 / 2.41 /
3.68x, lists 2.39 / 3.35 / 7.54x, text 4.05 / 8.28 / 10.32x; durable 1.10 / 1.53 / 7.09x at 10 / 100 / 1000 events.
Gate **FAIL** (honest: 4.149 > 1.25x; eight compute cases above the 2x per-case bound, ints-n1000 at 1.96x), `parity_claimed
false`. The +0.7% movement of the compute point against repair 1 (intervals overlap: 4.110–4.157) is **not isolated**:
the runs had different host loads and this repair changes no execution path of a timed run (`lock.rs` runs once per
invocation before execution; the host-option grammar is the reference's; the receipt field is metadata), so no
mechanism points at a real change, but that is reasoning, not a measurement. After the publish: `find
primordial/native_src primordial/native_backend.py benchmarks/run.py primordial/host_options.py
primordial/runtime_cli.py -newer benchmarks/report.json -type f` → **empty**; `repro.py published`
(`repro/published.json`) compiled the four workloads again from the tree in the shared target and compared them with
the published candidates: **24/24 identity checks equal** (binary, generated source, IR, closure, runtime hash,
`entry_path` for each workload), and the 26 parity cases still 24/26.

## Reproduced

`repro/repro.py before` (evidence `repro/before.json`, `repro/before.log`; 26 cases, 8 equal), every case run on both
engines through the shipped CLI (`python3.11 -m primordial run … --json` on the reference; `compile --json --no-notices`
then the binary) and compared on the last JSON line with `diagnostic.source` set aside, as the validator compared them;
durable cases also compare whether a store was created:

- **N1** (7 cases): `--fuel "\x1c5"`, `"\x1d5"`, `"\x1e5"`, `"\x1f5"`, `"5\x1f"` → reference `complete` value 2, binary
  `E_BUDGET "Nonnegative integer budgets required"` exit 1; durable `--max-calls "\x1f7"` and `--max-output-bytes
  "\x1f1"` → reference `complete` **and a store created**, binary `E_BUDGET`, no store. Controls NBSP, U+3000, U+0085, tab
  before `5`: equal on both (both trim them). Cause read in the sources: `host_options.py:27` `raw = text.strip()`;
  Python's bare `strip()` removes `str.isspace()`, which includes the C0 separators (bidirectional classes B and S);
  `cli.rs:91` `raw.trim()` removes Unicode `White_Space`, which excludes them. Computed: the set difference is exactly
  `{0x1c, 0x1d, 0x1e, 0x1f}`, nothing in the other direction.
- **N2** (4 of 6 cases): `--max-calls abc --timeout abc` (either order), `--timeout -1 --max-calls abc`, `--timeout nan
  --max-output-bytes x` → reference `E_BUDGET "Nonnegative integer budgets required"`, binary `E_BUDGET "Positive
  deadline required"`; `--max-calls abc --max-output-bytes x` equal (both say "Nonnegative…"); all-good control
  `complete` on both. Cause: `runtime_cli.budget_from_args` built `Budget(calls=counter(…), output_bytes=counter(…),
  seconds=deadline(…))`, keyword arguments evaluated left to right, and the `Budget` made the finite/positive statement
  only after both counters; `cli.rs:365-376` judges `--timeout` (parse, then finite and positive), `--max-output-bytes`,
  `--max-calls`.
- **N3** (7 of 9 cases): tampered `lk1.lock` with a recomputed `lock_hash` (the validator's `tampered()` method): module
  `path` = `lk2.prm` → reference `E_LOCK_INVALID "Lock entry for lk1 points at lk2.prm instead of lk1.prm"`, binary
  `complete` value 1; `path` = `../lk1.prm` → reference `E_LOCK_ESCAPE "Lock entry for lk1 is not a safe relative
  path"`, binary `complete`; `bytes` = -1, 1048577, 2^40 → reference `E_LOCK_INVALID "Malformed lock entry for lk1"`,
  binary `complete`; `sha256` = `0`×64 → reference `E_LOCK_MISMATCH "Locked module lk1 has changed"`, binary `complete`;
  `bytes` = 2^70 → both refuse, reference "Malformed lock entry for lk1", binary `E_LOCK_INVALID "Lockfile hash does not
  match its content"`. Own lock and other program's lock equal (controls). Cause: `lock.rs` checked a module entry's
  field set and the types of `path`/`sha256`/`bytes` and nothing else; `lockfile.read_lock` also checks `0 <= bytes <=
  MAX_SOURCE_BYTES` and `verify_lock` checks `safe_relative` and the expected path per module before reading the file.
- **N4**: `compile lk1.prm` → receipt keys `backend, binary_sha256, cleared_environment, closure_hash, format,
  generated_source_sha256, ir_sha256, notices, output, path_remap, release_profile, runtime_sources_sha256,
  rustflags_channel, semantics, status, toolchain`, no `entry_path`; `compile lk1.prm --root <parent>` → another binary
  (`785a6ec0…` vs `bbba5a71…`) with a receipt that does not say why.
- **N0**: `report.json` (mtime 12:23:18) against four fresh compiles from the tree in the shared target: binary,
  generated-source and runtime hashes unequal for ints/lists/text/durable, IR and closure hashes equal (12/24 checks
  equal, counting the then-absent `entry_path` on both sides as equal); `reports/native_perf_r1_iter1_repair_2/` has
  `repro/` and `tests/` and no `protocol-run/`; the receipt's Summary, Verification and Shared record snippets read
  "(in progress)"; `design/native-performance.md` "Repair 2" ends "the protocol was rerun with `--publish` last".

## Fixed

**N1 — one whitespace set.** `primordial/host_options.py`: `WHITE_SPACE`, an explicit 25-character string equal to Rust's
`White_Space` property (`\t\n\x0b\x0c\r`, space, U+0085, U+00A0, U+1680, U+2000..U+200A, U+2028, U+2029, U+202F,
U+205F, U+3000; equality with the Rust set checked over all code points in this session), and `counter` strips exactly
that: `raw = text.strip(WHITE_SPACE)`. After: all 7 N1 cases `E_BUDGET "Nonnegative integer budgets required"` on both
engines, exit 1, no store on the durable path; the 4 controls still complete on both. Pin: `("--fuel", "\x1f5")` in
`HostOptionGrammar.SHAPES`.

**N2 — the binary's order.** `host_options.deadline` now makes the finite/positive statement at the parse point
(`"Positive deadline required"`, the same words `cli.rs:369-371` and `concurrency.Budget` use; the `Budget` keeps its
own check for library callers). `runtime_cli.budget_from_args` judges `seconds = deadline(args.timeout)`, then
`output_bytes = counter(args.max_output_bytes)`, then `calls = counter(args.max_calls)`, then builds the `Budget`. The
reference's other budget site, `adapter_from_args` (the `claude` provider), already judged `--timeout` then
`--max-output-bytes`, and `__main__.py:149` evaluates it before `budget_from_args`, the binary's order too. After: all 6
N2 cases equal. Pins: three double-fault shapes in `HostOptionGrammar.DURABLE`.

**N3 — the static module statements.** `primordial/native_src/src/lock.rs`: `const MAX_SOURCE_BYTES: i64 = 1048576`
(`frontend.MAX_SOURCE_BYTES`), `safe_relative` and `module_relative_path` after `lockfile.py`; the module loop's
"Malformed lock entry for {name}" check now requires `bytes` as an `i64` within `0..=MAX_SOURCE_BYTES` (a `u64` above
`i64::MAX` is malformed, as in the reference where it exceeds the limit); after the `E_LOCK_ENTRY` statement a second
loop over the modules in sorted order (serde_json's `Map` is a `BTreeMap`; the reference uses `sorted()`) makes
`E_LOCK_ESCAPE "Lock entry for {name} is not a safe relative path"` and `E_LOCK_INVALID "Lock entry for {name} points at
{relative} instead of {expected}"`, where `expected` is the embedded entry path for the entry module (skipped when the
binary was built through the library without a path) and `module_relative_path(name)` otherwise, stopping where the
reference reads the file. Module doc updated. After: `path` elsewhere, `path` escape, `bytes` -1 / 1048577 / 2^40 are
one code, one message and one exit status on both engines; own lock and other program's lock unchanged. Pin:
`LockEntryParity.test_module_entry_statements_are_made_by_both_engines` (4 shapes, both engines; `tampered` and
`assert_both` helpers shared with the existing non-text `entry_path` test, which keeps its assertions).

**N4 — the receipt says the identity input.** `native_backend.compile_program`'s receipt carries `'entry_path':
entry_path` (`None` for a library build); `benchmarks/run.py` records `"entry_path": receipt.get("entry_path")` in each
timed-root candidate (one key in the existing `entry.update`; no protocol, workload, baseline, golden or statistic
touched). After: `compile lk1.prm` → `entry_path: "lk1.prm"`; `--root <parent>` → `entry_path: "programs/lk1.prm"` and
another binary, now explained by the receipt. Pins: `LockEntryParity.test_compile_receipt_records_the_entry_path`
(default root `one.prm`; `--root <parent>` → `<dir>/one.prm` and a different `binary_sha256`); the library-build test
asserts `receipt["entry_path"] is None`.

**N0 — records and republish.** `reports/native_perf_r1_iter1_repair_2.md`: the three "(in progress)" sections replaced
by dated addenda marked as written by the repair-3 agent, stating what repair 2 did, what the validator verified, and
that no protocol run happened. `design/native-performance.md` "Repair 2": the sentence "the protocol was rerun with
`--publish` last" corrected in place to say it was not, with the evidence (no `protocol-run/`, 12:23 publish, 12/39 stale)
and a pointer here; a "Repair 3" section added. `design/lockfile.md`: a 2026-10-29 section for N3/N4. The protocol was
rerun with `--publish` as the last step of this repair (see "Protocol rerun (last step)" under Summary).

## Not fixed and why

- **Wrong module `sha256` in a tampered lock** (`N3-module-sha-wrong`: reference `E_LOCK_MISMATCH "Locked module lk1 has
  changed"`, binary `complete`): a binary carries no module sources, so it cannot re-read and hash them; the documented
  native limit (T3/T9, `design/lockfile.md`). The closure hash embedded in the binary is intact in this case, so the
  locked program is the one that runs. Now the *only* static statement the binary does not make.
- **`bytes` = 2^70** (`N3-module-bytes-huge-2e70`): both engines refuse with `E_LOCK_INVALID`; the reference says
  "Malformed lock entry for lk1", the binary "Lockfile hash does not match its content" because serde_json parses an
  integer beyond u64 as a float and the canonical form then differs before the module loop. Making the messages equal
  would need arbitrary-precision integers in the native canonicalizer for a value that can never describe a module;
  same code and exit status on both, left as recorded.
- The repair-2 receipt's **double faults** (`--fuel NaN --entry nope`, `--fuel NaN` + bad input, `--depth-limit ten
  --entry nope`), **`E_HOST_IO` OS text**, **argparse's own refusals** (unknown option, missing value, `-`-leading
  value, abbreviation) and the **text-mode format** of the reference without `--json` are unchanged and still open as
  documented there and in the validator's report (iii)–(v); none was assigned to this round.
- `test_native_transport_integration.py` imports its sibling `test_native_transport` by bare module name, so it loads only
  under `discover -s language/tests` (or with that directory on `sys.path`); the single-file `python -m unittest
  <path>` form reports a loader `ImportError`. Not a product defect and not mine to change in a repair round; the file
  was run through `discover -p` instead (2/2 on both interpreters).

## Files Changed

- `primordial/host_options.py`: `import math`; `WHITE_SPACE`; `counter` strips it; `deadline` adds the finite/positive
  statement; docstrings.
- `primordial/runtime_cli.py` (`budget_from_args`): judged in the binary's order, with a comment naming N2.
- `primordial/native_src/src/lock.rs`: `MAX_SOURCE_BYTES`, `safe_relative`, `module_relative_path`; `bytes` range in the
  malformed-entry check; the sorted static module loop after the entry-path statement; module doc.
- `primordial/native_backend.py` (`compile_program` receipt): `entry_path`.
- `benchmarks/run.py`: `"entry_path": receipt.get("entry_path")` in the timed-root candidate record (recording only).
- `tests/test_native_perf.py`: `HostOptionGrammar.SHAPES` +1 (N1), `.DURABLE` +3 (N2); `LockEntryParity`: `cls.receipt`,
  `tampered`/`assert_both` helpers, `test_module_entry_statements_are_made_by_both_engines` (N3),
  `test_compile_receipt_records_the_entry_path` (N4), the library-build test asserts `entry_path is None`.
- `design/native-performance.md` ("Repair 2" last paragraph corrected; "Repair 3" added), `design/lockfile.md`
  (2026-10-29 N3/N4 section).
- `reports/native_perf_r1_iter1_repair_2.md`: the three placeholder sections replaced by dated repair-3 addenda.
- `reports/native_perf_r1_iter1_repair_3.md` (this receipt), `reports/native_perf_r1_iter1_repair_3/` (`repro/repro.py`,
  `before.json`/`.log`, `after.json`/`.log`; `tests/*.log`; `protocol-run/`; `protocol-start.txt`, `protocol-end.txt`,
  `protocol-load-before.txt`, `protocol-load-after.txt`).
- `benchmarks/report.md`, `benchmarks/report.json`: through `run.py --publish` only (see Verification).
- Not changed: any existing test assertion (the existing non-text `entry_path` test keeps its three assertions through
  `assert_both`), the diagnostic registry (`E_LOCK_ESCAPE`, `E_LOCK_INVALID`, `E_BUDGET` were registered; no new code),
  the IR format, `lockfile.py`, `cli.rs`, `concurrency.Budget`, workloads, baselines, goldens, statistics, the shared
  records (`VALIDATION.md`, `REMEMBRANCE.md`, `plan.md`, root `BUGS_AND_ITERATIONS.md`, `ops/STATUS.md`, `ops/RESUME.md`).

## Verification (exact commands and results; every count from a log written in this session)

Repository root unless noted; `PY311=~/.local/bin/python3.11` (3.11.17), `PY315=.venv/bin/python` (3.15.2),
`TARGET=PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
`LEAN=PRIMORDIAL_LEAN=/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean`, `PYTHONPATH=language`.

1. `$TARGET PYTHONPATH=language $PY311 language/reports/native_perf_r1_iter1_repair_3/repro/repro.py before` → 26 cases,
   8 equal; identity 12/24; receipt keys without `entry_path` (`repro/before.json`, `before.log`). After the edits, the
   same with `after` → **24/26 equal** (`N3-module-bytes-huge-2e70`, `N3-module-sha-wrong` left, see "Not fixed and
   why"); identity 8/24 *before the republish* (expected: the tree moved again and `entry_path` is now in the receipt but
   not yet in the published candidates); `entry_path` `lk1.prm` / `programs/lk1.prm` (`repro/after.json`, `after.log`).
2. `cargo check --offline --locked --target-dir $TARGET_DIR` in `primordial/native_src` after the `lock.rs` edit:
   `Finished dev profile` (0.71 s); no `target/` left inside `native_src`. The Python set check:
   `{ord(c) for c in WHITE_SPACE} == <Rust White_Space set>` → `True`, 25 characters.
3. `$TARGET $LEAN PYTHONPATH=language $PY311 -m unittest language/tests/test_native_perf.py -v`: **Ran 20 tests, OK**
   (10.6 s; `tests/native_perf-py3.11.log`; 18 before + the 2 new tests; the 4 new shapes are subtests of existing ones).
4. The lane's related files, `$PY -m unittest <abs>/test_lockfile.py test_native_durable.py test_compile_hardening.py
   test_reproducibility.py test_benchmarks.py test_durable_policy.py test_interop.py test_runtime_v1.py
   test_general_core.py test_native_perf.py -v`: **Ran 187, OK on 3.11.17** (the 3.11 log also lists
   `test_native_transport_integration`, whose loader `ImportError` is the sibling-import issue above: Ran 188, 187 ok,
   errors=1, all 187 real tests ok; `tests/related-py3.11.log`) and **Ran 187, OK on 3.15.2** (162.1 s,
   `tests/related-py3.15.log`). `discover -s language/tests -p test_native_transport_integration.py`: **Ran 2, OK** on
   each interpreter (`tests/transport-integration-py3.11.log`, `-py3.15.log`).
5. Not run: the whole suite (`unittest discover`, the integrator's step), the live provider test, any paid API, any
   network call to a model provider. `git` was used only for `status`, `log`, `diff`. No commit, add, stash, checkout.
6. Protocol rerun, last step after the last native edit: "Protocol rerun (last step)" under Summary; evidence
   `reports/native_perf_r1_iter1_repair_3/protocol-run/`.
7. Home paths: a recursive grep for the home-directory prefix (the public-path pattern from the owner's push rule) over
   `reports/native_perf_r1_iter1_repair_3/`, this receipt, the repair-2 receipt, both design records, the edited sources
   and `benchmarks/report.*` → no hit (`repro.py` writes `~`, the test logs were scrubbed with `sed`, `run.py` writes `~`
   itself).

## Shared record snippets

For the integrator; this lane did not edit the shared records. They cover repairs 2 and 3 of the lane (repair 2 wrote none).

**`language/VALIDATION.md`, 2026-10-29 round 3, lane rows:**

| native_perf_r1 repair 2 | `reports/native_perf_r1_iter1_repair_2.md` | O2 (lock code name): `compile` embeds the entry path, `lock.rs` makes the `E_LOCK_ENTRY` statement in the reference's order; O3 (CLI argument shapes): one host-option grammar `host_options.py` (`counter`/`integer`/`deadline`/`Once`), parse inside the diagnostic boundary. Verified closed by `validation/bench_scrutiny_r2_iter1_revalidation_r2` (10/10 lock shapes, 1 188/1 188 sweeps, 117/134 grammar cases). Receipt sections Summary/Verification/Shared snippets were left "(in progress)" and are completed as repair-3 addenda; **the protocol republish it announced did not happen** (N0). |
| native_perf_r1 repair 3 | `reports/native_perf_r1_iter1_repair_3.md` | N1: `host_options.counter` strips Rust's `White_Space` set only (the sets differ in exactly U+001C..U+001F). N2: `budget_from_args` judges `--timeout` → `--max-output-bytes` → `--max-calls` like `cli.rs`, `deadline` carries the finite/positive statement. N3: `lock.rs` makes the static module-entry statements (`bytes` range, `E_LOCK_ESCAPE`, "points at … instead of …") with the reference's words; a wrong module `sha256` stays the documented native limit. N4: compile receipt and published candidates record `entry_path`. Repro 26 cases 8 → 24 equal; 2 new tests + 4 new shapes in `test_native_perf` (20/20); related files **187/187 on 3.11.17 and 3.15.2**. Repair-2 receipt completed, design record corrected. Protocol rerun and republished last: compute geomean **4.149x [4.110, 4.193]** (kernel 26.06x [25.62, 26.48], durable 2.287x [2.271, 2.304]), 30/30 valid, 818 samples, identity 3/3 on all four workloads and 24/24 against a fresh compile of the tree, runtime `c848ad1e…`, candidates carry `entry_path`. VAL-C-BENCH still **FAIL** vs the unratified 1.25x. Unvalidated. |

**`BUGS_AND_ITERATIONS.md` (root), 2026-10-29:** "native_perf_r1 repair 3 (`reports/native_perf_r1_iter1_repair_3.md`):
fixed N1 (C0 separators accepted by the reference's `counter`), N2 (budget order), N3 (tampered lock module `path`/`bytes`
accepted by a binary; the `sha256` case remains the documented native limit), N4 (`entry_path` in the compile receipt and
benchmark candidates); completed the repair-2 receipt as addenda and corrected the design record's false republish
sentence; republished the protocol last (compute geomean **4.149x [4.110, 4.193]** (kernel 26.06x [25.62, 26.48], durable 2.287x [2.271, 2.304]), 30/30 valid, 818 samples, identity 3/3 on all four workloads and 24/24 against a fresh compile of the tree, runtime `c848ad1e…`, candidates carry `entry_path`). Open: double faults, argparse's own refusals, `E_HOST_IO`
OS text, text-mode format (documented); `bytes` = 2^70 same code different message. Unvalidated."

**`ops/RESUME.md`, 2026-10-29 round 3 paragraph:** "native_perf repair 3 is the lane's last allowed repair round: N0–N4
fixed, `benchmarks/report.*` republished from the current tree as the last step (compute geomean **4.149x [4.110, 4.193]** (kernel 26.06x [25.62, 26.48], durable 2.287x [2.271, 2.304]), 30/30 valid, 818 samples, identity 3/3 on all four workloads and 24/24 against a fresh compile of the tree, runtime `c848ad1e…`, candidates carry `entry_path`; `find
native_src native_backend.py -newer report.json` empty). The lane is unvalidated after repair 3; a validator starts from
`reports/native_perf_r1_iter1_repair_3.md` and `repro/after.json`. Proposal for the integrator, not implemented: a check
that fails when any file under `language/primordial/native_src` or `native_backend.py` is newer than
`benchmarks/report.json` (stale identities happened five times tonight)."

## Work log

- 13:30 Read AGENTS.md, owner decisions, implementation guide, VAL-C-BENCH, VAL-C-NATIVE, VALIDATION.md and RESUME.md
  2026-10-29 sections, the validator report, the lane receipt and both repair receipts, the design records, `lock.rs`,
  `cli.rs`, `lockfile.py`, `host_options.py`, `runtime_cli.py`, `native_backend.compile_program`, `benchmarks/run.py`
  candidate recording, the validator's probes and results for N1–N4. Created scratch and evidence directories. Ledger
  on the mini unreachable (`ssh ashley-mini`: hostname does not resolve).
- 13:36 `repro.py before`: 26 cases, 8 equal; identity 12/24; no `entry_path` in the receipt. All five reproduced.
- 13:38 Edits: `host_options.py` (N1, N2), `runtime_cli.py` (N2), `lock.rs` (N3), `native_backend.py` and `run.py` (N4);
  `cargo check` green (0.71 s). `repro.py after`: 24/26 equal.
- 13:40 Pins written; `test_native_perf.py` Ran 20 OK on 3.11. Related files: first background attempt failed in the
  loader (path form taken as a module name in that shell; rerun in the foreground), then Ran 188 (187 ok, 1 loader
  error for `test_native_transport_integration`'s sibling import) on 3.11 and Ran 187 OK on 3.15.2;
  `test_native_transport_integration` through `discover -p`: 2/2 on each.
- 13:45 `find … -newer repro/after.json` over the native sources: empty. Protocol run launched (`--fresh-root-targets
  --publish`, load before 5.65 5.52 4.60: my own test runs had just finished). Meanwhile: design records corrected and
  extended, repair-2 receipt placeholders completed as addenda, ledger rows queued locally, home paths scrubbed from
  the test logs.
- 13:53 Protocol run finished (exit 0, 7.5 min), published; `cmp` byte-identical; `find -newer report.json` empty;
  numbers read from `report.json`. `repro.py published`: identity 24/24, parity 24/26. Receipt completed, home-path scan
  over the evidence and the edited documents.


## Correction (integrator, 2026-10-29, after `validation/bench_scrutiny_r2_iter1_revalidation_r3`)

"Not fixed and why" above says a wrong module `sha256` cannot be judged by a binary because "a binary carries no
module sources". That is false: the embedded IR carries each module's exact source text (`general_ir.py` `'source'`),
and its sha256 and length equal the lock's for every file the frontend accepts (N5 in the revalidation report). The
statement, and the module-set statement of `locked_load` that `lock.rs` also lacked, were made by the N5 repair
(`design/lockfile.md`, 2026-10-29 N5 section; `tests/test_native_perf.LockModuleStatements`). The text above is left as
written as evidence of the repair's belief at the time.
