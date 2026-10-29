# boundary_revalidation_r2 — revalidation of VAL-C-BENCH and the owner's 16 MiB host input boundary after repair round 2

Lane `boundary_scrutiny_r1`, revalidation round 2, branch `claude/primordial-language-continue` (working tree, nothing
committed), 2026-10-27 10:43–10:59 local, Claude (independent validator). Read as claims: `reports/boundary_r1_repair_2.md`
and `reports/boundary_r1_repair_2/` (logs, `probes/identity_after.py`, the full protocol run), `reports/boundary_r1.md`,
`reports/boundary_r1_repair_1.md`, the published `benchmarks/report.md` / `report.json`, the earlier rounds
`validation/boundary_scrutiny_r1/report.md` and `validation/boundary_revalidation_r1/report.md` (whose defects this round
re-tests) and `validation/benchmarks_revalidation_r1/report.md`. Binding texts: `ops/decisions/owner-decisions-2026-10-27.md`
("Raise to 16 MiB in both engines"; "Require --lock for new identities"; "Keep 1.25x, report FAIL honestly"),
`ops/evaluation-protocol.md` revision 1, `ops/contracts/VAL-C-BENCH.md`, `ops/guides/validation.md`, `language/AGENTS.md`.
Product, tests, benchmarks and receipts were read-only. Written: this directory only (`report.md`, `probes/`, `logs/`,
`rerun/`, `identity-check.json`) and scratch under `/private/tmp/boundary_scrutiny_r1/reval2/` (left in place, 494 MB: probe
files incl. five 16 MiB inputs and 19 malformed shapes, compiled probe binaries, a fresh baseline Cargo target, today's four
workload binaries). Disk: 10 GiB free at start, 5.2 GiB at the end (other lanes wrote too); never below 1 GiB. Home path
replaced by `~` in every saved file. No git write, no live provider, no `PRIMORDIAL_LIVE_TRIAL`, full suite not run. No
diagnostic code introduced; `design/editor/diagnostic-codes.json` read (valid JSON, 154 codes), not edited. Every command
and output quoted below was run in this session; nothing is taken from a receipt. My own failed attempts are kept and named.

Toolchain observed: Python 3.11.17 (`~/.local/bin/python3.11`) and 3.15.1 (`.venv/bin/python`), rustc/cargo 1.99.1
(Homebrew), macOS 27, Apple M4, 10 cores; `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` for
native compiles; Rust baselines rebuilt into `/private/tmp/boundary_scrutiny_r1/reval2/baseline-target`. Other agents ran
throughout: 1-minute load 2.9 at 10:43, 7.1–7.6 at 10:47 (my parallel probes plus other lanes), 4.2 at the start of the
timing re-measurement and **14.2 at its end** (10:52–10:57), 11.8 at 10:58 (`logs/load-samples.txt`).

## Verdicts

| Target | Verdict | Reason |
|---|---|---|
| **Owner decision: 16 MiB host input file in both engines** (incl. the symlink-loop fix) | **PASS** | Both engines, through the real CLIs on files I built: 16 777 216 bytes → `complete`, value 16777208, exit 0, stdout JSON byte-identical; 16 777 217 bytes → `E_LIMIT "Host input file exceeds 16 MiB"`, exit 1, no store file on the durable path, with or without `--lock`; native, reference 3.11.17 and reference 3.15.1 agree on status, code, message, value and exit on all 18 input shapes (Part A). The bound is judged on bytes read, not on a `stat` size: a named pipe delivering 16 MiB + 1 is refused and one delivering exactly 16 MiB completes on all three; while a durable run's pipe stalls after 8 MiB no store file exists, and a SIGTERM during the stall leaves no store file (Part E). No other limit moved (Part B). The lane test `tests/test_input_boundary.py` is now **6/6 on 3.11.17 and on 3.15.1** (the earlier defect 1 is closed). Symlink loop and two-link cycle through the real CLI: `Err "E_FILE_READ"` on 3.11, 3.15 and native, no traceback. The only field that differs in the error-case JSON is `diagnostic.source` (reference: the `.prm` path; native: `null`), pre-existing and present for every reference diagnostic; `E_HOST_IO` messages carry OS strings (both already recorded, awaiting an owner decision). |
| **VAL-C-BENCH** | **FAIL** (honest, as the owner directed; and the published identities are stale for the third time) | The published `benchmarks/report.md` / `report.json` are byte-identical to repair 2's evidence run (`69d868c8…` / `67234470…`) and that run satisfies every protocol clause I can check: 30/30 cases valid incl. the three 100k cases, seed 26026, 30/30 goldens equal my own implementation and were verified before timing (`harness.log` 09:22:03–09:22:08), checked arithmetic read in the Rust sources, three roots with identical binary hashes in three distinct Cargo targets, strict alternation, 3 + 20 pairs, startup separately, RSS, p50/p95, every summary and all 80 bootstrap intervals and 4 geometric means reproduced to 1e-9, geomeans over the 9 valid compute cases only, no hidden failures, "provisional and unratified" wording, gate **FAIL** 13.575x [13.480, 13.672] against 1.25x (183/183 recomputation checks). The published `run_flags` now carry `--lock` (earlier defect 2 closed at 09:31). The Rust baselines rebuilt from today's tree in a fresh target hash identically to the published ones (4/4); the retained candidate binaries hash to the report (16/16). My re-measurement of one size per family (184/184 runs golden-equal; Part D) reproduces the published ratios: three of four full-process CPU intervals and all four kernel intervals overlap, RSS equal to 0.3 MiB. **What fails:** (1) the gate, by the owner's instruction; (2) the Primordial identities are stale **again**: today's tree compiles `ints` to `42e7cc52…` (lists `cdf0dd08…`, text `b468b063…`, durable `fe88ba0d…`), runtime sources `5f04b06c…`, against the pinned `1a6caf4a…` / `5b47cb0a…` / `ac46a77c…` / `2dd47b72…` / `5625338b…`, because `native_src/src/cli.rs` and `durable.rs` were edited at **09:40:44** (durable_policy_r1 repair 2) after the 09:21–09:31 run and the 09:31:08 publish. A rerun + republish is needed before the report describes the tree that gets committed. Not a boundary_r1 error. |

## Earlier defects: closed or open

The findings of `validation/boundary_revalidation_r1/report.md` (which repair round 2 claims to have closed), re-tested here:

| # | Earlier defect | Repair claim | What I ran | Status |
|---|---|---|---|---|
| 1 | `tests/test_input_boundary.py` red 1/6 on both interpreters (`E_LOCK_REQUIRED` from the native config-bound durable run without `--lock`) | both native durable configuration runs now pass `--lock`; 6 passed on 3.11 and 3.15 | `PYTHONPATH=language ~/.local/bin/python3.11 -m unittest tests.test_input_boundary -v` → **Ran 6 tests in 27.525s, OK** (includes the native compile); `.venv/bin/python` → **Ran 6 tests in 1.535s, OK** (`logs/unittest-test_input_boundary-py311.log`, `-py315.log`). The `git diff` of the test shows exactly the two `'--lock', str(self.lock)` continuation lines and the `setUpClass` comment; no assertion changed; the over-limit refusal in `test_native_accepts_exactly_16_mib…` still runs without a lock and still expects `E_LIMIT` with no store | **CLOSED** |
| 2 | Published benchmark identities stale (08:24 `native_src`, 08:31 `run.py` edits after the 06:50 run; `run_flags` without `--lock`) | protocol rerun 09:21–09:31, republished; identities equal the tree 22/22; `run_flags` carry `--lock` | published = evidence (`shasum`: `69d868c8…`/`67234470…` in both places); `report.json` `run_flags` = `[--json, --input-file, <file>, --fuel, 1000000000000, --lock, locks/<family>.lock, --timing]` and `run.py:538/541` pass `--lock` to native and reference; retained binaries under `/private/tmp/boundary_r1_repair_2/` hash to the pinned values 16/16; **but** `compile` of all four workloads today → `42e7cc52…` / `cdf0dd08…` / `b468b063…` / `fe88ba0d…`, runtime sources `5f04b06c…` ≠ pinned (`identity-check.json`, `logs/compile-ints-now.log`, `logs/compile-lists-text-durable-now.log`); `stat`: `cli.rs`, `durable.rs` mtime 09:40:44 (`logs/mtimes.log`) | **CLOSED at 09:31, RE-OPENED by concurrent edits at 09:40** (third occurrence of the same shape; a rerun + republish is needed again, after the last native edit of the night) |
| 3 | `diagnostic.source` differs between engines (reference `.prm` path, native `null`) | not changed; awaits an owner decision | `logs/envelope-diff.log`: it is the only differing field on 11 of 13 error shapes, both interpreters (the other two add the `E_HOST_IO` message) | **OPEN** (owner decision, product_defect false), unchanged |
| 4 | `E_HOST_IO` messages carry OS strings that differ | not changed | `adir`: `Is a directory (os error 21)` vs `[Errno 21] Is a directory: '…/adir'`; `missing.json`: `No such file or directory (os error 2)` vs `[Errno 2] …` | **OPEN**, low, unchanged |
| 5 | Machine not quiet | load recorded in `report.json.host` and `report.md` | published run: `load_average_start/end` 2.57 → 3.12 (`report.json.host`, recomputed), 30 s samples 2.13–6.14 (repair's `load-during-protocol-run.log`, read as a claim); my session 2.9–14.2 | **OPEN, environmental**; disclosed |
| 6 | My own fixture errors (`//` padding, relative inputs path, `judge()` on durable rows) | — | all three recurred in this round's first attempts, because the probe scripts were copied unchanged on purpose; each is kept in the logs and named below; none is a product finding | n/a |
| 7 | (from the repair's "Not fixed") `benchmarks/report.md` line 52 explains the lockfiles by the reference alone | `report.py` is another lane's | `grep -n "only under" benchmarks/report.md` → line 52 still says "because it mints a new durable run identity only under `--lock`" about the reference while the native candidate needs the lock too | **OPEN**, low (generated text; `report.py`, other lane) |

## Part A — the 16 MiB boundary, both engines (`probes/build_probe_files.py`, `probes/boundary_probe.py`, `logs/boundary_probe.jsonl`, `logs/envelope-diff.log`)

Files built by me in `/private/tmp/boundary_scrutiny_r1/reval2/probe/` (`logs/build_probe_files.log`, every size asserted):
`{"x":"aaa…"}` of exactly 16 777 215 / 16 777 216 / 16 777 217 bytes (`under16`, `exact16`, `over16`); `over16-ws` (16 MiB of JSON + `\n`
= 16 777 217 B); `exact16-ws` (16 MiB − 1 of JSON + `\n` = exactly 16 777 216 B); `exact16-multibyte` / `over16-multibyte` (the string is
`é` × 8 388 604 = exactly 16 MiB, and + one `a`); `invalid-utf8` (9 B, `\xff`); `invalid-utf8-big` (exactly 16 MiB, last string byte
`\xff`); `truncated-utf8-over` (16 MiB + 1, the extra byte a lone `\xc3` lead byte); `bom`; `empty` (0 B); `not-json` (`{`); `small`;
a directory; a missing path; `over16-link.json → over16.json`; `/dev/zero`; a 67-byte `main.prm`
(`task main(x:Text)->I64 effects[]{return text_len(x);}`) compiled natively from today's tree (binary `d8a2bcfc…`, runtime sources
`5f04b06c…`, `logs/compile-main-and-locks.log`); one lockfile per interpreter (`lock_hash c0c0438a…`, files byte-identical, `c02e88ca…`).

Expected values computed by me: `text_len(x)` = bytes − 8 for ASCII payloads (16777207 / 16777208 / 5), 8 388 604 for the `é` payload.

| File (bytes) | native | reference 3.11.17 | reference 3.15.1 | exit (all) | identical code/message/value |
|---|---|---|---|---|---|
| under16 (16 777 215) | `complete` 16777207 | same | same | 0 | yes (stdout JSON byte-identical) |
| **exact16 (16 777 216)** | **`complete` 16777208** | **same** | **same** | 0 | yes (byte-identical) |
| **over16 (16 777 217)** | **`E_LIMIT "Host input file exceeds 16 MiB"`** | **same** | **same** | 1 | yes (JSON differs only in `diagnostic.source`) |
| over16-ws (valid JSON + `\n`, 16 777 217) | `E_LIMIT` (byte bound, not JSON bound) | same | same | 1 | yes |
| exact16-ws (16 777 216 incl. `\n`) | `complete` 16777207 | same | same | 0 | yes (byte-identical) |
| exact16-multibyte (16 777 216) | `complete` 8388604 | same | same | 0 | yes (byte-identical) |
| over16-multibyte (16 777 217) | `E_LIMIT` | same | same | 1 | yes |
| invalid-utf8 (9) | `E_ENCODING "Input file must be valid UTF-8"` | same | same | 1 | yes |
| invalid-utf8-big (16 777 216) | `E_ENCODING` | same | same | 1 | yes |
| truncated-utf8-over (16 777 217) | `E_LIMIT` (size before encoding) | same | same | 1 | yes |
| bom (12) | `E_INPUT "Inputs must be valid JSON"` | same | same | 1 | yes |
| empty (0) / not-json (1) | `E_INPUT "Inputs must be valid JSON"` | same | same | 1 | yes |
| small (13) | `complete` 5 | same | same | 0 | yes (byte-identical) |
| a directory | `E_HOST_IO "Is a directory (os error 21)"` | `E_HOST_IO "[Errno 21] Is a directory: …"` | same as 3.11 | 1 | code yes, message no (OS strings; pre-existing) |
| missing path | `E_HOST_IO "No such file or directory (os error 2)"` | `E_HOST_IO "[Errno 2] …"` | same | 1 | code yes, message no |
| over16-link → over16 | `E_LIMIT` | same | same | 1 | yes |
| `/dev/zero` | `E_LIMIT` (read stops at 16 MiB + 1) | same | same | 1 | yes |

Durable path (`--store … --run-id r1`), all three engines (`logs/boundary_probe.jsonl`, `probe` = `input-file+store…`): over16 →
`E_LIMIT`, exit 1, **no store file**, with and without `--lock` (the input bound is judged before the lock requirement); exact16 with
`--lock` → `complete`, result 16777208, store created; exact16 **without** `--lock` → `E_LOCK_REQUIRED`, exit 1, no store (both engines
enforce the owner's lockfile decision). Verdict column of the probe: 57 true, 3 false, where the 3 false are the unchanged script's
`judge()` reading `value` instead of `result` on the three durable success rows (the rows themselves show `complete` / 16777208 /
store exists); kept in the log as a fixture error, as in the earlier round.

"Identical JSON diagnostics" (`logs/envelope-diff.log`, every field of the stdout object flattened and compared): the five complete
cases differ in no field; the 13 error cases differ in exactly `diagnostic.source` (`"…/main.prm"` on the reference, `null` on native),
plus `diagnostic.message` on the two `E_HOST_IO` cases. `schema`, `code`, `severity`, `line`, `column`, `module`, `span`, `status` and
the exit status agree everywhere.

Lane tests, run by me: `tests.test_input_boundary` **6/6 OK on 3.11.17 and on 3.15.1** (`logs/unittest-test_input_boundary-py311.log`,
`-py315.log`); `tests.test_benchmarks` **29/29 OK on both** (`logs/unittest-test_benchmarks-py311.log`, `-py315.log`).

## Part B — no other limit moved (`probes/limits_probe.py`, `probes/source_bound_probe.py`, `logs/limits_probe.jsonl`, `logs/source_bound_probe.jsonl`)

| Limit | Engine(s) | Probe (files built by me) | Observed | Verdict |
|---|---|---|---|---|
| Source file 1 MiB | reference `check` 3.11/3.15; `compile` (Python front end) | valid module padded with a `#` comment to exactly 1 048 576 B / 1 048 577 B | `checked` at exact (both interpreters) and `compiled` (binary `75865ebc…`); `E_LIMIT "Source exceeds 1 MiB"` at +1 (`check` both, `compile`) — 6/6 PASS | **PASS** (the copied `build_probe_files.py` still pads with `//`, which the language does not have → `E_PARSE "Expected declaration"` on the exact-size file: the 3 FAIL rows in `logs/limits_probe.jsonl`, a fixture error kept as in the earlier round) |
| Host configuration file 1 MiB | native, reference 3.11, reference 3.15 (`--capabilities`, 13-byte input, `--lock`) | `{"grants":{}}` padded to 1 048 576 / 1 048 577 | accepted (`complete`, result 5, store created) / `E_LIMIT "Host file exceeds 1 MiB"`, exit 1, no store file; same message on all three | **PASS** |
| Artifact text 1 MiB (`remember`) | native, 3.11, 3.15 | `artifact.prm` doubles `"a"` 20 times in-program: 1 048 576 B exact, and + `"b"` | exact → `Artifact<Text>` id equal to my own SHA-256 of the canonical envelope on all three; +1 → `E_LIMIT "Text exceeds 1 MiB"`, exit 1, all three | **PASS**, engines agree |
| `read_text` 1 MiB | native, 3.11, 3.15 | `reader.prm`, resources `exact.txt` 1 048 576 B, `over.txt` 1 048 577 B | `Ok` 1 MiB text / `Err "E_LIMIT"` on all three (`durable.rs:1000-1002` judges at 1 048 576; `Capabilities.read_file` default is only how much is read) | **PASS** |
| Provider input 1 MiB | both | not reachable without a subprocess provider (live excluded) | `providers.py:54-55` `1024 * 1024` / `process.rs:374-375` `1048576`, `E_LIMIT "Provider input exceeds 1 MiB"` | **PASS by source only** |
| IR 64 MiB (general), artifact text 1 MiB, text value 16 MiB | both | source read | `general_ir.py:12`, `artifacts.rs:22`, `execution.rs:80/107` | unchanged (not probed) |

Limits agreement rows: 8/8 inputs identical across the three engines. Symlink loop through the real CLI (`reader.prm`, `caps.json`
with `root: res`): `res/loop → loop` and the two-link cycle `chain-a → chain-b → chain-a`: `read_text` →
`{"tag":"Err","values":["E_FILE_READ"]}`, exit 0, empty stderr (no `RuntimeError` traceback) on reference **3.11.17**, 3.15.1 and
native; `plain.txt` → `Ok "hello\n"` on all three. The unit test `test_symlink_loop_in_a_file_resource_is_oserror_not_runtimeerror`
passed on 3.11.17. **PASS.** Totals: `limits_probe` 33 PASS / 3 FAIL (the three `//` fixture rows), `source_bound_probe` 6/6 PASS.

## Part C — the republished report against the frozen protocol (`probes/recompute_stats.py`, `logs/recompute_stats.log`: 183 checks ok, 0 problems)

Command: `~/.local/bin/python3.11 -I probes/recompute_stats.py language/reports/boundary_r1_repair_2/protocol-run language/benchmarks`
(the script is the earlier round's, unchanged in logic; its docstring names this round).

| Clause (rev 1) | How I checked | Verdict |
|---|---|---|
| Four families; 1k/10k/100k and 10/100/1000 | 30 cases: `{ints,lists,text: {1000,10000,100000}, durable: {10,100,1000}}`, 4 startup, 14 edge | **PASS** |
| Seed 26026, deterministic inputs | `seed` 26026; all 30 input SHA-256 equal `input_sha256`; max input 6 993 673 B < 16 MiB | PASS |
| Goldens independent, before timing | My own implementation (range-checked fold, truncated-remainder filter, whitespace tokenizer, canonical-JSON SHA-256 envelopes, store facts) equals **30/30** goldens; `harness.log` lines 18–29: every case `verified … valid=True` at 09:22:03–09:22:08 before any timing | PASS |
| Edge cases outside timing; exact output; nothing discarded | 818 samples all `ok`; 0 timeouts; 0 over RSS budget; 0 `kept_store`; exit codes {0: 806, 1: 12 = four error-golden cases × 3 candidates} | PASS |
| Rust baselines: identical algorithms, checked arithmetic | Read `ints.rs`/`lists.rs`/`text.rs`/`common.rs`/`durable.rs` in today's tree (`checked_add`/`checked_mul`/`checked_sub`, `i64::try_from` counts; sources unchanged since 05:39, hashes equal the pinned `source_sha256`); no `overflow-checks` in recorded flags; today's fresh-target rebuild (`logs/baseline-build-reval2.log`, `--edition=2021 -C opt-level=3`, `--offline --locked`) reproduces all four published binary hashes, so the sources I read are the sources that were measured | PASS |
| Pinned rustc/edition/flags/dependencies | rustc 1.99.1 (58cf8f9c3), edition 2021, 36 locked versions, `Cargo.lock` `f5e779b7…` = disk, `Cargo.toml` `af3be661…` | PASS |
| Two clean build roots verify identity | checkout + root-a + root-b, three distinct Cargo targets, 12/12 hashes equal; retained binaries re-hashed by me: 16/16 equal the report | PASS at run time (see staleness) |
| Fresh process; alternate order; 3 warm-ups + 20 pairs | per case and candidate: pairs 3..22 measured, 0..2 warm-up, strictly alternating; `samples.jsonl` 818 = 82 verify + 96 warm-up + 640 measured; CPU series equal between `samples.jsonl` and `report.json` | PASS |
| Startup-only cost separately | 4 startup cases, 20 pairs | PASS |
| Full-process and kernel CPU/wall, RSS, p50/p95, mean/variance | every summary recomputed to 1e-9; `startup + kernel ≤ wait4 CPU + 1 ms`, `kernel_wall ≤ wall` on every run | PASS |
| 95 % paired bootstrap, 1000 resamples, seed 26026 | all 80 intervals and 4 geometric means reproduced exactly; independent bootstrap (seed 99, 4000 resamples) within ±3 % on every CPU interval | PASS |
| Geomean over valid compute cases only; durable separate; failures never aggregated | `aggregates.cases` = 9 compute ids; durable 3; `failures` empty | PASS |
| 1.25x provisional; no speed claim; FAIL stated | `report.md`: "**VAL-C-BENCH: FAIL.**", "provisional and unratified", "No parity claim is made"; `gate.status` FAIL, `parity_claimed` false, nine compute cases above 2x listed, 13.575 named against 1.25x | PASS |
| Cache policy; fresh DB per durable run; 60 s; 512 MiB; model wait never counted | configuration and limitations present; stub adapter | PASS |
| Published report equals the evidence run; no home path | `69d868c8…` / `67234470…` in both places; no `/Users/` | PASS |
| Load disclosure | `host.load_average_start/end` 2.57 → 3.12; `report.md` says the machine was not quiet | PASS |

### Identities today versus the published run (`identity-check.json`, `logs/compile-ints-now.log`, `logs/compile-lists-text-durable-now.log`, `logs/mtimes.log`)

| Item | published (run 09:21–09:31) | today (10:44–10:47) | Cause |
|---|---|---|---|
| bench-ints / lists / text / durable | `62b804cf… / e4f7a788… / c9794a40… / 31653022…` | **identical** (fresh target, `--offline --locked`, 3.7 s) | baseline sources, `Cargo.toml`, `Cargo.lock` unchanged since the run |
| Primordial ints / lists / text / durable; runtime sources | `1a6caf4a… / 5b47cb0a… / ac46a77c… / 2dd47b72…`; `5625338b…` | **`42e7cc52… / cdf0dd08… / b468b063… / fe88ba0d…`; `5f04b06c…`** | `native_src/src/cli.rs` and `durable.rs` mtime **09:40:44** (durable_policy_r1 repair 2, 09:30–10:00: `--max-calls` counter judged with the other budgets; `check_declared_meta` via `ValueRef`; `bytes_repr`); my probe binaries carry the same `5f04b06c…` |
| Harness candidate flags | `run_flags` with `--lock` | `run.py:454/538/541` unchanged since 08:31 | consistent |

So the published report is a faithful record of a complete protocol run, the baselines are current, the harness flags are current,
and the retained binaries still hash to it, but the Primordial half of the tree no longer builds to those bytes. A rerun
(`run.py --fresh-root-targets --publish benchmarks`) is needed before the report can describe the tree that gets committed; it
should be the last step after the night's final `native_src` edit, because this is the third time a neighbouring lane has moved the
runtime under a freshly published report (05:29 → 06:50 → 09:31 → 09:40).

## Part D — independent re-measurement, one size per family (`probes/rerun_timing.py`, `logs/rerun_timing.log`, `rerun/`)

Separate harness (fresh process, `os.wait4`, alternating order, 3 + 20 pairs, strict typed comparison against my own goldens on
every run, fresh store per durable run with facts checked, `--timing` parsed), against repair 2's retained root-a binaries after
hash-checking all eight against the published report (8/8 equal; first line of `logs/rerun_timing.log`); the Rust side is my own
fresh-target rebuild, which hashes identically. Two attempts failed before the measurement and are kept:

- attempt 1 (`logs/rerun_timing-attempt1-relative-input-path.log`, `rerun/samples-attempt1-relative-input-path.jsonl`): the inputs
  directory was passed as a relative path, so every child (cwd = output dir) answered `E_INPUT "Cannot read input file"` — the same
  fixture error as the earlier round, kept as such;
- attempt 2 (`logs/rerun_timing-attempt2-durable-without-lock.log`, `rerun/samples-attempt2-durable-without-lock.jsonl`): the three
  compute cases ran clean (138/138 ok) but every Primordial durable run answered **`E_LOCK_REQUIRED`** and created no store, because
  the retained binary (built after the native lock decision) refuses to mint a new identity without `--lock` and the copied harness
  passed none; checked by hand (`durable --store … --run-id bench …` → `E_LOCK_REQUIRED`, no store; with
  `--lock protocol-run/locks/durable.lock` → `complete`). The script gained one optional argument (the lockfile the protocol run
  minted, `a656426e…`) and one line passing it to the Primordial durable candidate (`probes/rerun_timing.py` docstring; `diff` against
  the earlier round's script: `LOCK = sys.argv[6] …` and `if fam == "durable" and who == "primordial" and LOCK: cmd += ["--lock", LOCK]`).
  Nothing else changed.

**Attempt 3 (10:52–10:57), 184 runs, 0 bad runs, every run golden-equal and exit 0, durable store facts equal on all 46 durable runs;
1-minute load 4.2 at the start, 14.2 at the end** (other lanes; `rerun/summary.json`, `rerun/samples.jsonl`):

| Case | my CPU p50 primordial / rust (s) | published | my CPU ratio [95 %] | published | overlap | my kernel ratio [95 %] | published | overlap | my RSS p50 MiB p / r | published |
|---|---|---|---|---|---|---|---|---|---|---|
| ints-n100000 | 0.07246 / 0.00387 | 0.07260 / 0.00371 | 18.90 [18.65, 19.15] | 19.50 [19.32, 19.69] | no (0.17 apart) | 215.2 [212.1, 218.7] | 216.9 [213.8, 220.0] | yes | 24.3 / 8.3 | 24.3 / 8.3 |
| lists-n100000 | 0.18301 / 0.00421 | 0.18088 / 0.00403 | 44.16 [43.30, 45.28] | 44.78 [44.29, 45.29] | yes | 331.8 [322.8, 341.9] | 326.9 [323.4, 330.0] | yes | 32.8 / 8.4 | 32.7 / 8.4 |
| text-n100000 | 2.71137 / 0.05308 | 2.26625 / 0.04403 | 51.38 [49.29, 53.21] | 51.47 [51.22, 51.69] | yes | 105.1 [98.9, 110.6] | 105.4 [104.7, 105.9] | yes | 62.5 / 35.9 | 62.6 / 36.0 |
| durable-n100 | 0.41541 / 0.20574 | 0.25668 / 0.12834 | 1.99 [1.92, 2.04] | 1.99 [1.98, 2.00] | yes | 2.0 [1.9, 2.1] | 2.0 [2.0, 2.0] | yes | 16.0 / 4.3 | 15.7 / 4.2 |

Reading: the ints and lists p50s agree with the published ones to within 1–4 % (load 4–6 at the time); the text and durable p50s of
**both** candidates are 20–60 % above the published ones (load rose to 14 during those two cases), and the ratios still land on the
published values because both sides slow together. Three of four full-process CPU-ratio intervals and all four kernel-ratio intervals
overlap the published ones; the ints full-process interval sits 0.17 below the published one (18.9 vs 19.5), within the load
sensitivity already on record for a 4 ms baseline. RSS p50 agrees to 0.3 MiB or better on all eight candidate/case pairs. The
published distributions are reproduced as far as a loaded machine allows; every compute ratio measured here is again far above the
provisional 1.25x. `durable-n1000` (15 s per run) was not re-measured.

## Part E — fresh adversarial pass (`probes/adversarial_probe.py`, `logs/adversarial_probe.jsonl`): 13 PASS, 0 FAIL, 57/57 malformed runs without crash or traceback

| Probe | What was tried | native | reference 3.11.17 | reference 3.15.1 | Verdict |
|---|---|---|---|---|---|
| fifo-over | a named pipe delivering 16 777 217 bytes then EOF (no `stat` size to consult) | `E_LIMIT "Host input file exceeds 16 MiB"`, exit 1 | same | same | PASS: the bound is on bytes read |
| fifo-exact | a named pipe delivering exactly 16 777 216 bytes then EOF | `complete` 16777208, exit 0 | same | same | PASS |
| stall-durable | durable run (`--store --run-id --lock`) on a pipe that stalls 4 s after 8 MiB; store checked during the stall | process alive, **no store file during the stall**; `complete` 16777208 and store present after the rest arrived | same | same | PASS: input is read before any store is opened |
| kill-durable | same stall, SIGTERM sent during it | exit −15, empty stdout/stderr, **no store, journal or WAL file** | same | same | PASS: an interrupted read mints nothing |
| concurrent | 4 native + 4 reference processes on `exact16.json` at once | 8/8 `complete` 16777208, exit 0 | — | — | PASS |
| lock-vs-limit | `over16.json` with a lockfile minted for another program | `E_LOCK_MISMATCH "Closure hash differs from lock"`, exit 1 | `E_LOCK_ENTRY "Lockfile was created for entry reader.prm, not main.prm"`, exit 1 | same as 3.11 | ordering agrees (lock judged before the input bound on all three, as the owner's lock decision asks); the **code differs** (the compiled binary has no entry path to compare; pre-existing lockfile-lane envelope, not this boundary) |
| two-inputs | `--inputs` and `--input-file` together | `E_ARGUMENT "Use only one input option"`, JSON, exit 1 | argparse usage text on stderr, **no JSON, exit 2** | same | pre-existing CLI envelope difference (the reference's parser refuses the pair before the program runs); the over-limit file is never read on either engine |
| malformed (19 shapes) | nesting 100k / 1M, 10k- and 1M-digit integers, `NaN`, `Infinity`, `-Infinity`, `1e999`, lone surrogate `\ud800`, duplicate key, trailing garbage, two top-level values, number for Text, `null`, array, `{}`, extra key, `\u0000`, raw control byte | all `E_INPUT` / `E_INPUT_TYPE` / `complete`, exit 0 or 1, empty stderr | same codes on 13/19 (see below) | same as 3.11 except `nest-100k` | **no crash, no traceback, no timeout on any of the 57 runs**; agreement on 13/19 |

Malformed-input disagreements (`probe` = `malformed-agreement`, `engines_agree: false`):

- `NaN`, `Infinity`, `-Infinity`, `1e999`, lone surrogate `"\ud800"`: native `E_INPUT "Inputs must be valid JSON"` (strict `codec::parse_inputs`);
  both reference interpreters `E_INPUT_TYPE "Runtime value does not match Text"` (`__main__.py:133` uses plain `json.loads`, which accepts
  non-finite constants and lone surrogates, so the refusal arrives one step later at the typed-input check). Same `status` and exit (1),
  different code and message. SPEC-v1 has no floating-point type (`grep F64|Float` → nothing), so no non-finite value can enter a run on
  either engine; the divergence is in which diagnostic names the refusal. Pre-existing, not part of the 16 MiB decision.
- `nest-100k` (`{"x":[[[…]]]}`, 100 000 deep): native `E_INPUT` (serde_json recursion limit), reference **3.11.17 `E_INPUT`** (RecursionError
  mapped by `__main__.py:134`) but reference **3.15.1 `E_INPUT_TYPE`** (3.15's `json` parses the depth, then the typed check refuses): the
  reference's answer depends on the interpreter. At 1 000 000 deep all three say `E_INPUT`. No traceback anywhere.
- Agreement on: `nest-1m`, `bigint-10k`, `bigint-1m` (`E_INPUT` on all three; Python's 4300-digit `int` guard is a `ValueError`, caught),
  duplicate key (last wins, `complete` 1, all three), trailing garbage, two values, number-for-Text (`E_INPUT_TYPE` all three), `null`,
  array, `{}`, extra key (`E_INPUT "Input object must match entry parameter names exactly"` all three), `\u0000` (`complete` 3), raw control
  byte (`E_INPUT`).

## Findings (ranked)

1. **Published benchmark identities are stale again relative to the working tree.** `compile` of every workload today → `42e7cc52…` /
   `cdf0dd08…` / `b468b063…` / `fe88ba0d…`, runtime sources `5f04b06c…`, against the pinned `1a6caf4a…` / `5b47cb0a…` / `ac46a77c…` /
   `2dd47b72…` / `5625338b…`. Cause: `native_src/src/cli.rs` and `durable.rs` edited at 09:40:44 (durable_policy_r1 repair 2) after the
   09:21–09:31 run. The run itself is complete and reproduced (Part C, Part D); the baselines and harness flags are current. A rerun +
   republish is needed before commit, as the last step after the final native edit; medium; product_defect true (published
   `benchmarks/report.md` / `report.json` must change); not a boundary_r1 error. Third occurrence of my earlier finding 2.
2. **Reference host-JSON parsing is lenient where the native binary is strict**, so the two engines name the same malformed input
   differently (`E_INPUT` vs `E_INPUT_TYPE` for `NaN`/`Infinity`/`-Infinity`/`1e999`/lone surrogates) and the reference's answer to a
   100 000-deep nesting depends on the Python version (3.11 `E_INPUT`, 3.15 `E_INPUT_TYPE`). No value escapes (no float type; the typed check
   refuses), no traceback, same exit; low; pre-existing and outside the 16 MiB decision; product_defect true if the engines are to answer
   alike (a `parse_constant`/surrogate/depth guard in the reference's input parsing, or the reverse), otherwise a parity-lane note.
3. **Diagnostic envelopes differ in `diagnostic.source`** for every host-boundary refusal (reference: the `.prm` path; native: `null`);
   unchanged, low, product_defect false (owner decision pending).
4. **`E_HOST_IO` messages carry OS strings that differ between engines**; unchanged, low, product_defect false.
5. **Two pre-existing CLI envelope differences surfaced by the adversarial pass**: a mismatching lockfile is `E_LOCK_MISMATCH` on native and
   `E_LOCK_ENTRY` on the reference (same ordering, before the input bound); `--inputs` with `--input-file` is `E_ARGUMENT` JSON exit 1 on
   native and an argparse usage error exit 2 with no JSON on the reference. Low; neither is this lane's; product_defect false unless the
   owner wants one envelope.
6. **`benchmarks/report.md` line 52** still explains the per-workload lockfiles by the reference alone (`report.py`, other lane); low;
   product_defect true (generated doc text) but trivial.
7. **Machine not quiet** during the published run (2.1–6.1, disclosed) and loud during mine (4–14); environmental; product_defect false.
8. My own fixture errors, kept in evidence: `//` comment padding (3 rows), relative inputs path (attempt 1), `judge()` reading `value` on
   durable rows (3 rows), and the copied harness running the durable candidate without `--lock` (attempt 2). None is a product finding.

## Limits

- `diagnostic.source`, the `E_HOST_IO` OS strings and the lock/argument envelopes were observed, not judged against a specification;
  none is part of the owner's 16 MiB decision.
- The provider 1 MiB bound was verified by source, not exercised (the only subprocess provider is the live one, excluded).
- IR/value limits were read in source, not probed.
- The re-measurement used repair 2's retained binaries (hash-verified against the published report) so that the comparison is
  like-for-like; today's tree builds different Primordial bytes (identity section), and I did not time those.
- One size per family only; `durable-n1000` was not re-measured. The machine was loaded by other agents during my measurement
  (4.2 → 14.2), so the full-process p50s of text and durable are not comparable in absolute terms; the ratios are.
- The stall/kill probes show no store file during and after an interrupted input read; they do not test interruption after the store
  is open (another lane's durable semantics).
- `VAL-E-LIVE`, `VAL-X-EVAL` excluded by the owner; full test suite not run (integrator).
- Scratch left in place: `/private/tmp/boundary_scrutiny_r1/reval2/` (494 MB).

## Files in this directory

- `report.md` (this)
- `probes/build_probe_files.py`, `probes/boundary_probe.py`, `probes/limits_probe.py`, `probes/source_bound_probe.py`,
  `probes/recompute_stats.py` — copied from `validation/boundary_revalidation_r1/probes/` with only the docstring's round name changed
  (`diff` after line 3 empty); `probes/rerun_timing.py` — same plus the optional durable lockfile argument described in Part D;
  `probes/adversarial_probe.py` — new this round
- `logs/mtimes.log`, `logs/load-samples.txt`, `logs/compile-ints-now.log`, `logs/compile-lists-text-durable-now.log`,
  `logs/compile-main-and-locks.log`, `logs/baseline-build-reval2.log`, `logs/build_probe_files.log`, `logs/boundary_probe.jsonl`,
  `logs/boundary_probe.stderr`, `logs/envelope-diff.log`, `logs/limits_probe.jsonl`, `logs/limits_probe.stderr`,
  `logs/source_bound_probe.jsonl`, `logs/recompute_stats.log`, `logs/adversarial_probe.jsonl`, `logs/adversarial_probe.stderr`,
  `logs/rerun_timing.log`, `logs/rerun_timing-attempt1-relative-input-path.log`, `logs/rerun_timing-attempt2-durable-without-lock.log`
  (failed attempts, kept), `logs/unittest-test_input_boundary-py311.log`, `-py315.log`, `logs/unittest-test_benchmarks-py311.log`,
  `-py315.log`
- `rerun/summary.json`, `rerun/samples.jsonl`, `rerun/samples-attempt1-relative-input-path.jsonl`,
  `rerun/samples-attempt2-durable-without-lock.jsonl` (failed attempts, kept)
- `identity-check.json` — pinned vs today's hashes

## Shared record snippets

### For `language/VALIDATION.md`

```
## 2026-10-27 — Revalidation of the 16 MiB host input boundary and VAL-C-BENCH after repair 2 (boundary_revalidation_r2, Claude)

Report: `validation/boundary_revalidation_r2/report.md`. Verdicts: owner's 16 MiB boundary **PASS** (both engines through the real
CLIs on 18 input shapes: exactly 16 777 216 bytes complete, 16 777 217 bytes `E_LIMIT "Host input file exceeds 16 MiB"`, identical
code/message/value/exit; the bound is on bytes read — a pipe delivering 16 MiB + 1 is refused, exactly 16 MiB completes; no store
file while a durable run's input is still arriving or after a SIGTERM during the read; symlink loop `Err E_FILE_READ` on
3.11/3.15/native; `test_input_boundary` 6/6 on 3.11 and 3.15 — earlier defect 1 closed). VAL-C-BENCH **FAIL** (gate 13.58x vs the
unratified 1.25x as the owner directed; the published run is complete, 183/183 recomputation checks pass, baselines rebuild
identically, re-measurement of one size per family reproduces the ratios; but the Primordial identities are stale again after the
09:40 `cli.rs`/`durable.rs` edits — rerun + republish as the last step before commit).

| Check | Observed |
|---|---|
| Native, reference 3.11.17, reference 3.15.1 on 16 MiB−1 / 16 MiB / 16 MiB+1 | `complete` 16777207 / `complete` 16777208 / `E_LIMIT "Host input file exceeds 16 MiB"`, exit 0/0/1, same on all three; durable path: no store on refusal, `E_LOCK_REQUIRED` without a lock |
| Named pipes, stall, SIGTERM, 8 concurrent runs | 16 MiB+1 refused, 16 MiB completes, no store during a stalled read or after a kill, 8/8 complete — all three engines |
| 19 malformed JSON shapes × 3 engines | no crash, traceback or timeout; codes agree on 13/19; reference `json.loads` is lenient on non-finite constants and lone surrogates (`E_INPUT_TYPE` vs native `E_INPUT`); 100k nesting is `E_INPUT` on 3.11 and `E_INPUT_TYPE` on 3.15 |
| Unchanged limits | source 1 MiB (`check` both interpreters, `compile`), config 1 MiB (3 engines, no store on refusal), `remember` text 1 MiB (3 agree), `read_text` 1 MiB (3 agree), provider 1 MiB (source) |
| Lane tests | `test_input_boundary` 6/6 on 3.11 and 3.15; `test_benchmarks` 29/29 both |
| Published report | = evidence run (`69d868c8…`/`67234470…`); 30/30 valid; 183/183 checks; all intervals and geomeans reproduced; gate FAIL stated; `run_flags` carry `--lock` |
| Re-measurement (retained binaries, hash-verified) | 184/184 golden-equal; CPU-ratio intervals overlap published on lists/text/durable, ints 18.9 vs 19.5; kernel intervals overlap 4/4; RSS equal to 0.3 MiB; load 4→14 |
| Identities today | baselines identical (4/4); Primordial ints `42e7cc52…`, runtime sources `5f04b06c…` ≠ pinned `1a6caf4a…`/`5625338b…` (`cli.rs`/`durable.rs` 09:40:44) |
```

### For `language/REMEMBRANCE.md`

```
### 2026-10-27 — The boundary holds under pressure; the record lags the tree a third time

The third look pushed on the boundary rather than at it: sixteen mebibytes through a pipe with no size to consult, a read that
stalls halfway with a durable store waiting, a kill in the middle of the stall, eight readers at once, a lockfile for the wrong
program, nineteen shapes of broken JSON. Both engines answered alike where the decision asks them to, and nothing crashed or
left a store behind. The one red test from the last round is green on both interpreters. The benchmark run of half past nine is
complete and every number in it recomputes, and the re-measurement lands on its ratios; but nine minutes after it was published
a neighbouring lane changed the native runtime again, so the report once more pins bytes the tree no longer builds. The lesson
has not changed: the benchmark is re-taken last, after the final native edit, or it describes a tree that no longer exists.
```

### For `BUGS_AND_ITERATIONS.md`

```
- boundary_revalidation_r2: 16 MiB boundary PASS in both engines (18 shapes + pipes/stall/kill/concurrency, 3 engines, identical
  code/message/value/exit; no store during or after an interrupted read); earlier defect 1 (`test_input_boundary` red) closed
  (6/6 on 3.11 and 3.15); defect 2 (stale identities) closed at 09:31 and re-opened by the 09:40 `cli.rs`/`durable.rs` edits
  (rerun + republish last, before commit). New low: reference `json.loads` lenient vs native strict on `NaN`/`Infinity`/`1e999`/lone
  surrogates (`E_INPUT_TYPE` vs `E_INPUT`), 100k nesting interpreter-dependent on the reference; `--inputs`+`--input-file` is an
  argparse exit 2 on the reference vs `E_ARGUMENT` JSON on native; wrong lock `E_LOCK_ENTRY` vs `E_LOCK_MISMATCH`. VAL-C-BENCH FAIL
  honestly (13.58x); re-measurement reproduces the published ratios under load 4–14.
```
