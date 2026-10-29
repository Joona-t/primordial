# Independent revalidation 3: lane `bench_scrutiny_r2_iter1` (VAL-C-BENCH, VAL-C-PARITY, VAL-F-REPRO)

Validator: Claude (Fable 5.1), round 3 of the night session, 2026-10-29 (13:57–14:15 local). Revalidation of
`reports/native_perf_r1_iter1_repair_3.md` (repair 3, the last repair round the owner allows for the lane: N0 stale
publish and records, N1 C0 whitespace in `host_options.counter`, N2 budget order, N3 static lock-module statements in
`lock.rs`, N4 `entry_path` in the compile receipt) against my earlier reports `validation/bench_scrutiny_r2_iter1/report.md`,
`…_revalidation_r1/report.md` and `…_revalidation_r2/report.md`. Read-only on the product; this directory
(`language/validation/bench_scrutiny_r2_iter1_revalidation_r3/`) and `/private/tmp/bench_scrutiny_r2_iter1_revalidation_r3/`
are the only places written. Earlier reports are not modified. Written early and extended as the work proceeded; the work
log at the end is chronological. **Status: complete audit.**

Subject (claims, not evidence): the repair-3 receipt and `reports/native_perf_r1_iter1_repair_3/` (repro before/after/
published, test logs, `protocol-run/`), the published `benchmarks/report.md` / `report.json` (mtime 13:53:20),
`design/native-performance.md` ("Repair 2" corrected, "Repair 3"), `design/lockfile.md` (2026-10-29 N3/N4 section), the
completed repair-2 receipt, and the lane diff `git diff 510e7db -- language/primordial/native_src
language/primordial/native_backend.py language/tests` plus the reference-side files (`__main__.py`, `runtime_cli.py`,
`lockfile.py`, `host_options.py`, `benchmarks/run.py`).

Tree state at start: HEAD 510e7db + the lane's uncommitted iteration-1 and repair-1/2/3 work (18 modified files; untracked
`host_options.py`, receipts, design record, `tests/test_native_perf.py`, validation directories). Not a clean tree, as
expected for validating uncommitted work. Disk free 4.6 GiB at start, 3 GiB at the end (my scratch 1.5 GiB, left in place).

Toolchain: `~/.local/bin/python3.11` (3.11.17), `.venv/bin/python` (3.15.2), cargo/rustc 1.99.1 Homebrew, shared
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` for product builds; my own fresh Cargo
targets under `/private/tmp/bench_scrutiny_r2_iter1_revalidation_r3/`.

## Verdict in one line

**N0, N1, N2, N4 are closed and N3 is closed for every statement the repair said it made**: the published
`benchmarks/report.json`/`report.md` now equal what the current tree builds (39/39 identity checks; 4 workload binaries,
generated sources, IR, closure and runtime hashes, `entry_path` recorded; `find -newer report.json` over every emitter and
runtime source empty), two fresh roots reproduce the published pins and each other (4 binaries + wheel + sdist), the
published statistics recompute (geomeans, 80 bootstrap intervals, alternation, goldens; 182/183 of my checks, the one
"FAIL" is my probe's stale expectation of nine >2x cases where the run correctly lists eight), every C0 and budget-order
case agrees (`host_grammar_probe` 124/134, the 10 left all documented open), the tampered-lock path/escape/bytes-range
shapes agree (`lock_entry_probe` 17/20), and about 1 650 behaviours agree across my corpus (161/161, 1 188/1 188, 72/72,
34/34, 3/3, 26/26). **VAL-C-PARITY PASS, VAL-F-REPRO PASS, VAL-C-BENCH FAIL** honestly against the unratified 1.25x (owner
decision, not a defect): compute geomean **4.149x [4.110, 4.193]**, moved +0.7% from the previous published 4.121x
[4.080, 4.157] with overlapping intervals (not isolated; no timed path changed), no protocol defect found this round.
**One new medium finding (N5)**: a binary accepts a tampered lock whose module set differs from its closure (a phantom
module, a dropped module) and whose module `sha256`/`bytes` are wrong, and the records call the latter "the documented
native limit: a binary carries no module sources" — which is **false**: the IR embedded in every binary carries each
module's exact source text (`modules[].source`, strict UTF-8 decode, `sha256`/length equal to the lock's for every module
I checked), so every reference statement about a lock is static for the binary. Pre-existing (not introduced by the lane),
closure hash intact in every case (the right program runs), product defect true.

## Per-target verdicts

| Target | Verdict | Basis (all independently exercised this session) |
|---|---|---|
| **VAL-C-BENCH** | **FAIL**: honest gate FAIL by owner decision (4.149x > 1.25x, eight compute cases above 2x); **no protocol defect this round** (N0 closed) | **Currency**: `probes/identity_check.py` on the CURRENT tree (`results/identity_check.json`, `logs/identity_check.log`): **39/39 equal** — for each of ints/lists/text/durable the published `binary_sha256` (`0a16758d…`, `f4d02cd1…`, `23f59d0d…`, `3815ca6c…`), `generated_source_sha256`, `ir_sha256`, `closure_hash`, `runtime_sources_sha256` (`c848ad1e…`) and toolchain equal a fresh `compile` of the tree in the shared target (`logs/compile-tree-shared-target.log`, binaries on disk hash to their receipts); the four Rust baselines rebuilt in my fresh target (`logs/baseline-build.log`, 3.7 s) hash to the published four; baseline sources, `Cargo.lock`, `Cargo.toml` 7/7. Every published candidate records `entry_path` (`ints.prm`…`durable.prm`) equal to my receipts (N4). `find primordial/native_src native_backend.py benchmarks/run.py host_options.py runtime_cli.py __main__.py lockfile.py -newer benchmarks/report.json -type f` → **empty** (mtimes: `lock.rs`/`native_backend.py`/`host_options.py`/`runtime_cli.py`/`run.py` 13:35:49, `report.json` 13:53:20). `benchmarks/report.json`/`.md` sha256 `7b00e5b8…`/`27ebf5bc…` **byte-identical** to `reports/native_perf_r1_iter1_repair_3/protocol-run/`. **Arithmetic**: `probes/recompute_stats.py` over that evidence (`logs/recompute-stats.log`): **182 ok, 1 FAIL** — the FAIL is my probe's check "gate lists all nine compute cases above 2x", written when nine were; this run has **eight** above 2x and `ints-n1000` at **1.962 [1.843, 2.077]** (I recomputed the per-case list from `cases[].timing.ratio.cpu.point`: above 2x = ints-n10000 2.411, ints-n100000 3.680, lists-n1000 2.392, lists-n10000 3.351, lists-n100000 7.543, text-n1000 4.054, text-n10000 8.284, text-n100000 10.320; the gate's reasons list exactly these eight with these figures, so the gate is right and my check is stale). Reproduced: compute geomean **4.149 [4.110, 4.193]**, kernel 26.057 [25.621, 26.483], durable 2.287 [2.271, 2.304], durable kernel 2.227 [2.209, 2.245]; 30 cases all valid, `failures []`, 818 samples (30+30 timed primordial/rust, 22 reference-checked, 368+368 warm-up/measured pairs), exit codes 806×0 / 12×1 (the 12 are the overflow edge cases outside timing), seed 26026, 20 pairs after 3 warm-ups, 60 s, 512 MiB budget, `fresh_root_targets true`, two clean roots with their own targets (`root-a`/`root-b` under `/private/tmp/native_perf_r1_repair_3/protocol-scratch/`) plus the checkout, identity 3/3 per workload, load 5.48→2.98 disclosed in `limitations`, `claims.parity_claimed false`, `report.md:5` "No parity claim is made" / "provisional and unratified", `report.md:162` "VAL-C-BENCH: FAIL". **Generated Rust** of the four workloads (`gen/*.rs`, hashes equal the published `generated_source_sha256`): `vec!` 0, `recursion_limit` 0, `unsafe` 0, `as i64` 0, `wrapping_` 0; every arithmetic/comparison through `execution::binary(execution::BinOp::Add/Sub/Mul/Div/Rem/Eq/Ne/Gt…)` (checked), `main_entry(<ir>,Some("<fam>.prm"),dispatch)`. **Protected**: `git diff 510e7db -- language/benchmarks` touches `report.json`, `report.md` and one recording line in `run.py` (`"entry_path": receipt.get("entry_path")`); workloads, baselines, goldens, statistics untouched; the only test diff outside `test_native_perf.py` is `test_compile_hardening.py` passing `entry_path=` to two library builds (like for like, no assertion weakened). **Movement**: 4.149 [4.110, 4.193] vs the previous published 4.121 [4.080, 4.157] (repair 1) = **+0.7%**, intervals overlap; vs 4.047 [4.016, 4.080] at iteration 1 and **13.396 [13.289, 13.510]** at HEAD 510e7db (`validation/boundary_revalidation_r3/report.md:31`). Repair 3 changed no timed path (`lock.rs` runs once before execution; `host_options` is the reference's grammar; the receipt field is metadata) and the two runs had different host loads, so the movement is not isolated: reasoning, not a measurement. I did not re-time (other lanes ran on the host). |
| **VAL-C-PARITY** | **PASS**: N1/N2/N3(as scoped)/N4 closed on shipped-compile binaries; P1/P2/O1/O2/O3 still closed; ~1 650 probed behaviours agree; the inequalities left are itemised; **N5 (medium, pre-existing) recorded as a product defect** | Lane tests on 3.11.17: `unittest discover -s language/tests -p 'test_native_*.py'` **Ran 70, OK** (44.8 s; `logs/tests-native-py3.11.log`; 68 last round + `test_module_entry_statements_are_made_by_both_engines` and `test_compile_receipt_records_the_entry_path`, both `ok`; no loader error) + `test_general_core` **Ran 34, OK**; `test_compile_hardening`+`test_reproducibility`+`test_benchmarks` **Ran 57, OK** (123.9 s; `logs/tests-bench-repro-py3.11.log`); the receipt's ten-file lane list on **3.15.2** **Ran 152, OK** (155.5 s; `logs/tests-lane-list-py3.15.log`). My corpus, every case run on both engines through the real CLI / compiled binary and compared byte-for-byte after one normalization (keys sorted; `diagnostic.source` set aside by design): `core_parity` **161/161** (I64 boundaries, truncated `/` `%`, `MIN / -1`, division by zero, list bounds, non-ASCII and invalid-UTF-8 inputs, `parse_i64`, limits at 16 Mi exactly, value nesting 120–126), `sweeps` **1 188/1 188** (every `--fuel` 1..152 and 1..504 stops both engines at the same node; `--depth-limit` 1..256 × complete/`E_RECURSION`), `nesting_shipped` **72/72**, `rustvec_probe` **34/34**, `foreign_budget_probe` **3/3**, `durable_probe` **26/26** (store `logical_sha256` equal for fresh 10/100-event stores `42c8d9bd…`/`3e825443…`, replay identical, checkpoint pause/resume in four engine orders one paused and one final store hash, SIGKILL cases resumed on both engines to the clean stores this time — the uncertain-intent window is timing-dependent, r2 saw it 2/26 —, `--max-calls` 3/1/0, grant refusals, `E_LOCK_REQUIRED`/`E_LOCK_INVALID` no store). **N1** (`host_grammar_probe` 134 cases, **124 equal**, r2 117; `results/host_grammar_probe.json`): `--fuel "\x1c5"`/`"\x1d5"`/`"\x1e5"`/`"\x1f5"`, durable `--max-calls "\x1f7"`, `--max-output-bytes "\x1f1"` → `E_BUDGET "Nonnegative integer budgets required"` exit 1 on both, no store; `repair3_probe` (`results/repair3_probe.json`): each of the **25** `White_Space` code points before and after `5` completes on both (25/25), the 4 C0 separators leading and trailing refuse on both (8/8), ZWSP/U+180E/BOM/WJ refuse on both (4/4). The set itself: a Rust program I compiled (`/private/tmp/…/ws/ws.rs`, `char::is_whitespace` over every code point) prints 25 code points **equal to `host_options.WHITE_SPACE`**; `str.isspace()` minus that set is exactly `{1c,1d,1e,1f}`, nothing the other way. **N2**: `--max-calls abc --timeout abc` now "Positive deadline required" on both; `repair3_probe` all **12 permutations** of two and three bad budgets (`--timeout abc`, `--max-output-bytes x`, `--max-calls abc`) name the same budget on both (deadline whenever `--timeout` is among them, else "Nonnegative…"), plus `--timeout 0`/`1e400`/`-0.0`/`1e-400`/`.`/`INFINITY` with a second fault, `--max-calls "\x1c5" --timeout abc`, `--fuel NaN --timeout abc`; `1.e1`, `+.5`, `1E5` complete on both; **25/25**, and no refused budget leaves a store on either engine. **N3** (`lock_entry_probe` 20 cases, **17 equal**, r2 14; `results/lock_entry_probe.json`): tampered locks with recomputed `lock_hash`: module `path` = `lk2.prm` → `E_LOCK_INVALID "Lock entry for lk1 points at lk2.prm instead of lk1.prm"` on both; `../lk1.prm` → `E_LOCK_ESCAPE "Lock entry for lk1 is not a safe relative path"` on both; `bytes` -1 / 1048577 / 2^40 → `E_LOCK_INVALID "Malformed lock entry for lk1"` on both; own lock, other program's lock, every `entry_path` shape and root case unchanged from r2. On a **three-module package** (`repair3_probe`, main → util → data, 35 lock cases, 27 equal): `util.path`=`data.prm`, `data.path` `./`, backslash, empty, absolute, trailing slash, `//`, `x/../`, `sub/data.prm`, non-ASCII, int, null; `bytes` true / 5.0 / "5" / 2^63 / 2^64-1 / -2^63; `imports` int/text (neither engine types it: complete on both); `entry` renamed to `util` ("Lock entry for util points at util.prm instead of main.prm"); module renamed to `d.ata` ("… instead of d/ata.prm") and `zdata`; two faults in sorted order (escape-then-path, path-then-bytes, entry_path-then-escape) — **all one code, one message, one exit status on both engines**. The 3 inequalities in `lock_entry_probe`: `bytes` = 2^70 (both `E_LOCK_INVALID`, messages differ, serde float: documented), `sha256` wrong (reference `E_LOCK_MISMATCH "Locked module lk1 has changed"`, binary `complete`: the receipt's "documented native limit", see **N5**), and the one designed root case (`design/lockfile.md`). The 8 in `repair3_probe`'s lock cases: `bytes` 2^64 and -2^63-1 (same serde class), `bytes` 0 and 1048576 (statically valid; reference reads the file and says "has changed", binary completes: the sha class), two-faults sha-then-path (reference stops at the sha, binary at the path: the sha class), and **3 module-set cases — a phantom module `zzz` listed (reference `E_LOCK_MISSING "Locked module zzz is missing at zzz.prm"`), `data` dropped, `util` dropped (reference `E_LOCK_MISMATCH "Closure differs from lock; unlocked: ['data'], unused: []"`) — the binary runs to `complete` on all three** (N5). The 10 left in `host_grammar_probe`, all documented open and none in the repair's scope: 3 double faults (`--fuel NaN --entry nope`, `--fuel NaN` + bad input, `--depth-limit ten --entry nope`), 1 `E_HOST_IO` OS text, 3 argparse-own refusals (`--inputs`+`--input-file` mutual exclusion exit 2; `--timeout -nan`/`-inf` read as options), 3 text-mode format without `--json`. |
| **VAL-F-REPRO** | **PASS** (N4 closed) | `probes/two_roots.py` (`results/two_roots.json`, `logs/two-roots.log`): two clean copies of `language/`, each with its own empty Cargo target; root-a under `RUSTFLAGS=--cap-lints=warn` and `CARGO_INCREMENTAL=1`, root-b clean: ints `0a16758d…`, lists `f4d02cd1…`, text `23f59d0d…`, durable `3815ca6c…` identical across roots, **equal to the published pins and to the shared-target build of the checkout** (3 targets agree; D11 stays closed); every root receipt records `entry_path` (`ints.prm`…); wheel `primordial_language-0.1.0-py3-none-any.whl` `40baaec9…` and normalized sdist `primordial_language-0.1.0.tar.gz` `543e949f…` identical across roots (differ from r2's `e757c003…`/`4f924230…` because the tree changed, as they must). Rust baselines rebuilt in a fresh target hash to the published four (4/4). `test_reproducibility` + `test_compile_hardening` + `test_benchmarks` **Ran 57, OK** on 3.11 (tamper / missing-dependency rejection covered there, ran green). **N4**: the compile receipt carries `entry_path` (`lk1.prm`; `programs/lk1.prm` under `--root <parent>`, another binary `bbba5a71…` vs `785a6ec0…`, now explained by the receipt; `lock_entry_probe` notes `receipt_records_entry_path true`), the same file from cwd `language/` and cwd `/` → identical binary; the library build records `entry_path: null` (pinned test ran green). |

### Test runs (every count from a log written in this session)

| Run | Interpreter | Result | Log |
|---|---|---|---|
| `unittest discover -s language/tests -p 'test_native_*.py'` (8 files incl. `test_native_perf` with the 2 new tests + 4 new shapes) | 3.11.17 | **Ran 70, OK** (44.8 s) | `logs/tests-native-py3.11.log` |
| `test_general_core.py` | 3.11.17 | **Ran 34, OK** | `logs/tests-general-core-py3.11.log` |
| `test_compile_hardening` + `test_reproducibility` + `test_benchmarks` | 3.11.17 | **Ran 57, OK** (123.9 s) | `logs/tests-bench-repro-py3.11.log` |
| the receipt's ten-file lane list (`test_native_perf`, `_execution`, `_general_ir`, `_durable`, `_applications`, `_build`, `test_compile_hardening`, `test_reproducibility`, `test_benchmarks`, `test_general_core`) | 3.15.2 (`.venv`) | **Ran 152, OK** (155.5 s) | `logs/tests-lane-list-py3.15.log` |

## Earlier defects: closed or open

| Earlier finding | Repair claim | My check this session | Status |
|---|---|---|---|
| **P1** (high, iteration 1): `scalar_list_valid` fast path skipped the depth check | closed in repair 1 | `nesting_shipped` 72/72; `core_parity` nest cases `E_VALUE_LIMIT` on both; `value.rs` unchanged since repair 1 (mtime 12:07) | **CLOSED** (re-confirmed) |
| **P2** (medium, iteration 1): `vec!` nesting in generated Rust (D13) | closed in repair 1 | `rustvec_probe` 34/34; `vec!` 0 and `recursion_limit` 0 in all four emitted workloads | **CLOSED** (re-confirmed) |
| **O1** (low, iteration 1): `E_BUDGET` text derive/foreign | closed in repair 1 | `durable_probe` `--max-calls` 3/1/0 identical; `foreign_budget_probe` 3/3 | **CLOSED** (re-confirmed) |
| **O2** (low, pre-existing): other program's lock code name | closed in repair 2 | `lock_entry_probe` other-programs-lock `E_LOCK_ENTRY` word for word; 7 `entry_path` shapes and 3 root cases identical; `test_native_perf.LockEntryParity` 7/7 green | **CLOSED** (re-confirmed) |
| **O3** (low, pre-existing): CLI argument shapes | closed in repair 2 | `sweeps` 1 188/1 188; `host_grammar_probe` 124/134, every pinned shape equal | **CLOSED for the assigned shapes**; argparse-own refusals, double faults, text mode remain documented open |
| **N0** (high, r2): stale published identities, repair-2 receipt unwritten, design record false sentence | repair 3: records completed/corrected, protocol rerun with `--fresh-root-targets --publish` last | `identity_check` **39/39** against the current tree; two fresh roots equal the pins; `find -newer report.json` empty; published files byte-identical to the repair-3 evidence; `recompute_stats` reproduces every statistic; repair-2 receipt's three sections now dated addenda saying what did not happen (lines 16, 142, 151); `design/native-performance.md` "Repair 2" last paragraph corrected in place ("**It was not**") with the evidence, "Repair 3" added | **CLOSED** |
| **N1** (low, r2): `counter` strips C0 separators | repair 3: explicit `WHITE_SPACE` | set equality computed with my own rustc program (25 code points); 6/6 former cases now `E_BUDGET` on both, no store; 25 `White_Space` + 8 C0 + 4 non-whitespace spellings equal | **CLOSED** |
| **N2** (low, r2): two bad budgets named in different order | repair 3: `budget_from_args` in the binary's order, `deadline` finite/positive at parse | 12/12 permutations + 13 extra double faults equal on both, no store | **CLOSED** |
| **N3** (low, r2): tampered lock module `path`/`bytes`/`sha256` accepted by a binary | repair 3: static statements in `lock.rs`; `sha256` "the documented native limit" | path-elsewhere, escape (8 spellings), `bytes` range and type (9 values), renamed entry/modules, sorted two-fault order: all equal on both engines (27 of 35 three-module cases + 17/20). `sha256` wrong, `bytes` 0/limit, phantom/dropped modules: binary completes (see N5) | **CLOSED for every statement the repair scoped**; the "limit" it left is not a limit (N5) |
| **N4** (low, r2): compile receipt does not record `entry_path` | repair 3: receipt and published candidates carry it | receipt `entry_path` `lk1.prm` / `programs/lk1.prm`; 4/4 published candidates and 8/8 root receipts carry it; library build `null` | **CLOSED** |
| VAL-C-BENCH gate FAIL vs 1.25x | still FAIL, 4.149x | reproduced; eight cases above 2x; owner: "Keep 1.25x, report FAIL honestly" | **OPEN by owner decision**, not a product defect |
| D11 REPRO (`CARGO_INCREMENTAL` family) | unchanged | root-a with `CARGO_INCREMENTAL=1` + `RUSTFLAGS` hash-neutral; 4/4 + wheel + sdist identical | **CLOSED** (re-confirmed) |
| O4 (r1 observation, unverified as reachable): reference foreign-path output-budget text | not assigned | not re-probed; `durable.rs`/`general_runtime.py` budget texts unchanged by repair 3 | unchanged, [unverified as reachable] |
| Documented open (receipt "Not fixed and why"): double faults, argparse-own refusals, `E_HOST_IO` OS text, text-mode format, `bytes` 2^70 message | unchanged | 10 `host_grammar_probe` cases and 3 `repair3_probe`/`lock_entry_probe` cases reproduce exactly as documented | **OPEN, documented** (not assigned to the lane) |

### New finding this round

| Id | Severity | Where | What | Product defect |
|---|---|---|---|---|
| **N5** | **medium** (pre-existing; not introduced by the lane; the closure hash is intact in every case so the locked program is the one that runs) | `native_src/src/lock.rs` (module loop ends "where the reference reads the file"; no module-set statement); the limit claim in `design/lockfile.md:266,282`, `design/native-performance.md:334`, the repair-3 receipt ("a binary carries no module sources, so it cannot re-read and hash them") and the `lock.rs` module doc | (1) A tampered lock (recomputed `lock_hash`) that lists a **phantom module** (`zzz.prm`, reference `E_LOCK_MISSING "Locked module zzz is missing at zzz.prm"`) or **drops a module of the closure** (`data`, `util`; reference `E_LOCK_MISMATCH "Closure differs from lock; unlocked: ['data'], unused: []"`) **runs to `complete` on the binary** (3/3 cases, `results/repair3_probe.json` `lock3-phantom-module-listed`, `lock3-module-dropped-data`, `lock3-module-dropped-util`); the module-set statement is static (`ir.rs:79` `pub modules: Vec<SourceModule>` with `name`). (2) The "documented native limit" is **not a limit**: the IR a binary embeds carries each module's exact source text (`general_ir.py:74` `'source': module.source`, present since 71c4c16; `general/checker.py:26` `raw.decode('utf-8')`, strict, no normalization), and for all three modules of my package `sha256(source.encode('utf-8'))` and `len` **equal the lock's `sha256`/`bytes`** (`/private/tmp/bench_scrutiny_r2_iter1_revalidation_r3/parity/pkg3.ir.json` vs `locks/pkg3-main.lock`). So `E_LOCK_MISMATCH "Locked module … has changed"` and the `bytes`-vs-source statement (the 2 `bytes` 0/1048576 cases and the sha-then-path two-fault case) can be made by the binary from what it carries; `lock_entry_probe` `lock-module-sha-wrong` (binary `complete`) and 6 of the 8 `repair3_probe` lock inequalities belong here. HEAD `lock.rs` made none of these statements either (its module loop checked only field types; `git show 510e7db:…/lock.rs:64-86`). | **yes**: make the module-set statement (lock module names = `ir.modules` names, the reference's `E_LOCK_MISMATCH "Closure differs from lock; unlocked: …, unused: …"` words) and the per-module `sha256`/`bytes` statement from `ir.modules[].source` in `lock.rs` after the path statements; correct the three records (the limit sentence) and the receipt; pin a phantom, a dropped and a sha-wrong shape on both engines. If the owner reads "any semantic divergence … severity high" literally this is high; I rate it medium because it is a host-document (lock) verification divergence on a tampered document whose closure statement still holds, the class I rated low in r2, raised one step because the records state a limit that does not exist. |

## Protocol clauses (ops/evaluation-protocol.md) against the published run

| Clause | Finding | Verdict |
|---|---|---|
| Pinned candidate source/lock/compiler/binary hashes and reference hashes in the receipt | `report.json` pins binaries, generated sources, IR, closure, runtime hash, toolchain, `entry_path`, baseline sources/lock/toml, rustc/cargo; the repair-3 receipt quotes them | PASS |
| Published identities equal what the CURRENT tree builds | **39/39** (`identity_check`); two fresh roots agree with the pins; nothing under `native_src`/emitter/`run.py`/host grammar newer than `report.json` | **PASS** (FAIL in r2, closed) |
| Independently calculated goldens primary; reference agreement supplemental | `goldens.json` (13:45) before timing (13:45:53→13:53:20); `recompute_stats` 30/30 goldens equal my own implementation; 22 reference-checked runs supplemental | PASS |
| Every workload/input exact; nothing discarded | 30/30 valid, `failures: []`, 818 samples, 14 untimed edge cases all valid, 12 exit-1 runs = overflow edge cases | PASS |
| Benchmarks/reference protected from optimization edits | `git diff 510e7db -- language/benchmarks` = `report.*` + one recording key in `run.py`; no assertion weakened | PASS |
| Four families, sizes 1k/10k/100k and 10/100/1000, seed 26026, edge cases outside timing | as recomputed | PASS |
| Baselines: identical algorithms and checked arithmetic | baseline sources/lock/toml 7/7 = pins; generated Rust `execution::binary(BinOp::…)` only, no `wrapping_`/`as i64`/`unsafe` | PASS |
| Pinned rustc, edition, -O; flags recorded | rustc 1.99.1, edition 2021, `opt-level=3`, `--release --offline --locked`, release profile and `CARGO_ENCODED_RUSTFLAGS` channel recorded | PASS |
| Two clean build roots verify candidate identity | run: checkout + root-a + root-b (fresh targets) 3/3 per workload; mine: two fresh roots = pins | PASS |
| Fresh process; alternate order; 3 warm-ups then 20 measured pairs | recomputed (368+368 pairs, alternation checked per case) | PASS |
| Startup separately; full-process and kernel CPU/wall; RSS; p50/p95; all samples; mean/variance; bootstrap 1000/26026 | 4 startup cases; all series equal `samples.jsonl`; 80 intervals reproduced; independent bootstrap agrees | PASS |
| Cache policy; fresh DB; 60 s timeout; 512 MiB budget with limitation stated | `limitations` list states each | PASS |
| Geomean over valid compute cases beside each ratio; durable separate; failed never aggregated | 9 compute ids, 3 durable, `failures []` | PASS |
| >5% with interval excluding 1 provisional; 1.25x provisional; no speed/parity claim | `report.md:5,154,162`; `claims.parity_claimed false`; gate reasons name 1.25x and the eight >2x cases correctly | PASS |
| Model/network wait never counted | offline stub provider | PASS |
| Profile before optimization; retain rejected hypotheses | repair 3 is not an optimization; "Not fixed and why" retained; design record keeps iteration-1 profiles and the corrected Repair-2 sentence | PASS |

## Limits

- I did not re-time any protocol case; the published samples were recomputed, not re-measured. The +0.7% movement is
  within overlapping intervals and not isolated (host load differed; no timed path changed): reasoning, not a measurement.
- `kill_window_probe` was not rerun: `durable.rs` is unchanged since repair 1 and `durable_probe` exercised SIGKILL on
  both engines (26/26 this time; the uncertain-intent window r2 saw 2/26 is timing-dependent and not reproducible on demand).
- My first probe chain run failed before any comparison because I had copied the probe scripts but not their generated
  `programs/` directory from r2 (`compile_native` → `E_HOST_IO`); the logs are retained as `logs/*-run1-missing-programs.log`,
  the programs were copied from `…_revalidation_r2/probes/programs/` and the three probes rerun. Not a product issue.
- `recompute_stats.py`'s check "gate lists all nine compute cases above 2x" is stale (it encoded the earlier runs); the
  one FAIL it prints is the probe's, verified by my own per-case recomputation above. The probe is kept as copied.
- N5's sha/bytes statement equality was shown for one three-module package (valid UTF-8 sources); the lock hashes raw
  file bytes and the IR carries the strictly decoded text, so they agree for every file the frontend accepts (invalid
  UTF-8 is `E_ENCODING` at load). I did not probe module-file tampering on disk (the binary does not read files).
- `test_native_transport_integration` loads only through `discover` (sibling import); it is included in my `discover -p
  'test_native_*.py'` run (70 tests). The whole suite was not run (integrator's step). No live provider, no paid API, no
  network to model providers.
- `probes/common.py`, `core_parity.py`, `sweeps.py`, `durable_probe.py`, `nesting_shipped.py`, `rustvec_probe.py`,
  `foreign_budget_probe.py`, `identity_check.py`, `two_roots.py`, `recompute_stats.py`, `lock_entry_probe.py`,
  `host_grammar_probe.py`, `kill_window_probe.py` are my r2 probes copied with the docstring line and (in `common.py`) the
  scratch path changed; `repair3_probe.py` is new this round (97 cases; expected outcomes written beside each case before
  the run). `recompute_stats.py` contains the literal `"/Users/"` as a no-home-path check pattern, not a path.
- Other lanes' tests ran on the host during my session. Disk free 4.6 GiB at start, 3 GiB at the end; scratch
  `/private/tmp/bench_scrutiny_r2_iter1_revalidation_r3/` (1.5 GiB, two fresh Cargo targets) left in place.

## Shared record snippets

For the integrator; this lane did not edit the shared records.

**`language/VALIDATION.md`, 2026-10-29 round 3, validator row:**

| bench_scrutiny_r2_iter1_revalidation_r3 (revalidation of native_perf_r1 repair 3) | `validation/bench_scrutiny_r2_iter1_revalidation_r3/report.md` | **N0–N4 closed**: published `benchmarks/report.*` equal the current tree (39/39 identities incl. `entry_path`; two fresh roots `0a16758d…`/`f4d02cd1…`/`23f59d0d…`/`3815ca6c…`, wheel `40baaec9…`, sdist `543e949f…`; `find -newer report.json` empty); statistics recompute (compute geomean **4.149x [4.110, 4.193]**, +0.7% vs 4.121x with overlapping intervals, kernel 26.06x, durable 2.287x, 30/30 valid, 818 samples, eight cases >2x listed correctly); `WHITE_SPACE` equals Rust's set (computed); 12/12 budget permutations, 25/25 whitespace, 8/8 C0, 27/35 three-module lock shapes equal; `host_grammar_probe` 124/134 (10 left documented open), `lock_entry_probe` 17/20, `core_parity` 161/161, `sweeps` 1 188/1 188, `durable_probe` 26/26. VAL-C-PARITY **PASS**, VAL-F-REPRO **PASS**, VAL-C-BENCH **FAIL** by owner decision only. **New N5 (medium, pre-existing)**: a binary accepts a tampered lock with a phantom or dropped module and a wrong module `sha256`; the "binary carries no module sources" limit is false — the embedded IR carries every module's exact source (`sha256`/`bytes` equal the lock's), so `lock.rs` can make every reference statement. Tests: 70 native + 34 core + 57 bench/repro OK on 3.11.17; lane list 152/152 on 3.15.2. |

**`BUGS_AND_ITERATIONS.md` (root), 2026-10-29:** "bench_scrutiny_r2_iter1_revalidation_r3: repair 3 of native_perf verified
— N0 (stale publish/records), N1 (C0 whitespace), N2 (budget order), N3 (static lock-module statements), N4 (`entry_path`
in receipts) closed on the current tree; published identities 39/39 current, compute geomean 4.149x [4.110, 4.193] against
the unratified 1.25x (FAIL by owner decision). New N5 (medium): `lock.rs` makes no module-set or module-hash statement
although the embedded IR carries every module's source text; the records' 'no module sources' limit is false. PARITY and
REPRO PASS."

**`ops/RESUME.md`, 2026-10-29 round 3 paragraph:** "Revalidation 3 of native_perf: N0–N4 closed, `benchmarks/report.*`
current (4.149x [4.110, 4.193], 39/39 identities), parity and REPRO green; the lane's three repair rounds are spent. Open:
N5 (medium) — the binary should make the lock's module-set and module `sha256`/`bytes` statements from `ir.modules[].source`
(it carries the sources; the T3/T9 'no module bytes' sentence in `design/lockfile.md`, `design/native-performance.md` and
the repair-3 receipt is wrong) — plus the documented argparse-own refusals, double faults, OS text and text mode."

## Work log

- 13:57 Created this directory and the scratch directory. Read AGENTS.md, owner decisions, validation guide, the three
  contracts, the evaluation protocol, the repair-3 receipt, my r2 report, the design record's Repair 2/3 sections, the
  lane diff of `lock.rs`, `native_backend.py`, `runtime_cli.py`, `run.py`, `host_options.py`, `lockfile.py`, `cli.rs`.
  Copied my r2 probes (docstring line and scratch path changed only).
- 13:58 Lane tests on 3.11: `discover -p 'test_native_*.py'` **Ran 70, OK**; `test_general_core` **Ran 34, OK**.
- 13:59 Four workloads compiled from the current tree (shared target, `--emit-rust`): every hash equals the published
  `report.json` (first sign N0 is closed). Baselines built in a fresh target (3.7 s). `recompute_stats`: 182 ok, 1 stale
  check of mine (eight, not nine, cases above 2x — verified).
- 14:00 Launched the probe chains and `two_roots`. `identity_check` **39/39**. Generated Rust inspected (no `vec!`,
  `unsafe`, `as i64`, `wrapping_`; `BinOp` enums; `Some("<fam>.prm")`). Rust `White_Space` set computed with my own
  rustc program: equal to `WHITE_SPACE`.
- 14:03 `nesting_shipped` 72/72, `rustvec_probe` 34/34, `foreign_budget_probe` 3/3, `lock_entry_probe` 17/20,
  `host_grammar_probe` 124/134, `two_roots` 4/4 + wheel + sdist = pins. `core_parity`/`sweeps`/`durable_probe` failed
  on a missing `programs/` directory (my copy omission; logs retained), programs copied from r2.
- 14:05 `repair3_probe.py` written (lock statements on a three-module package, budget permutations, 25 whitespace code
  points) and run: 97 cases, 89 equal; the 3 module-set cases and the sha/bytes class found.
- 14:06 `core_parity` 161/161, `sweeps` 1 188/1 188, `durable_probe` 26/26 (rerun). `test_compile_hardening` +
  `test_reproducibility` + `test_benchmarks` on 3.11 **Ran 57, OK**.
- 14:09 `--emit-ir` of the package: the IR's `modules[].source` hashes equal the lock's `sha256`/`bytes` for all three
  modules (the documented "no module sources" limit is false; N5). Lane list on 3.15.2 **Ran 152, OK**.
- 14:12 Home paths in saved results/logs replaced with `~`; report written.
