# boundary_revalidation_r1 — revalidation of VAL-C-BENCH and the owner's 16 MiB host input boundary after repair round 1

Lane `boundary_scrutiny_r1`, revalidation round 1, branch `claude/primordial-language-continue` (working tree, nothing
committed), 2026-10-27 08:46–09:05 local, Claude (independent validator). Read as claims: `reports/boundary_r1_repair_1.md`
and `reports/boundary_r1_repair_1/` (logs, probes, the full protocol run), `reports/boundary_r1.md`, the published
`benchmarks/report.md` / `report.json`, and the earlier validation `validation/boundary_scrutiny_r1/report.md` (my own
earlier round, whose four defects this round re-tests) and `validation/benchmarks_revalidation_r1/report.md`. Binding texts:
`ops/decisions/owner-decisions-2026-10-27.md` ("Raise to 16 MiB in both engines"; "Keep 1.25x, report FAIL honestly"),
`ops/evaluation-protocol.md` revision 1, `ops/contracts/VAL-C-BENCH.md`, `ops/guides/validation.md`, `language/AGENTS.md`.
Product, tests, benchmarks and receipts were read-only. Written: this directory only (`report.md`, `probes/`, `logs/`,
`rerun/`, `identity-check.json`) and scratch under `/private/tmp/boundary_scrutiny_r1/reval1/` (left in place: probe files
incl. five 16 MiB inputs, compiled probe binaries, a fresh baseline Cargo target). Disk stayed above 14 GiB free. Home path
replaced by `~` in every saved file. No git write, no live provider, no `PRIMORDIAL_LIVE_TRIAL`, full suite not run.
No diagnostic code was introduced; `design/editor/diagnostic-codes.json` was read (valid, 154 codes), not edited.

Toolchain observed: Python 3.11.17 (`~/.local/bin/python3.11`) and 3.15.1 (`.venv/bin/python`), rustc/cargo 1.99.1
(Homebrew), macOS 27, Apple M4, 10 cores; `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` for
native compiles; Rust baselines rebuilt into `/private/tmp/boundary_scrutiny_r1/reval1/baseline-target`. Other agents ran
throughout: 1-minute load 1.9 at 08:46, 3.9 at 08:48, 5.8 at 08:54, **14.9–18.1 at 08:55–08:56** (another lane's build or
tests), see `logs/load-samples.txt` and the `uptime` lines inside the logs. Every command and output quoted below was run in
this session; nothing is taken from a receipt. Failed attempts of my own are kept and named as such.

## Verdicts

| Target | Verdict | Reason |
|---|---|---|
| **Owner decision: 16 MiB host input file in both engines** (incl. the symlink-loop fix) | **PASS** (behaviour) — with one open defect on the lane's test | Both engines, through the real CLIs on files I built: 16 777 216 bytes → `complete`, value 16777208, exit 0; 16 777 217 bytes → `E_LIMIT "Host input file exceeds 16 MiB"`, exit 1, no store file on the durable path; native, reference 3.11.17 and reference 3.15.1 agree on status, code, message, value and exit on all 18 input shapes (byte bound follows a symlink and stops `/dev/zero`; multi-byte scalars counted in bytes; a non-UTF-8 file is `E_ENCODING "Input file must be valid UTF-8"` on all three; the UTF-8 check comes after the size bound). The complete-case stdout JSON is byte-identical; the error-case JSON differs in exactly one field, `diagnostic.source` (reference: the `.prm` path; native: `null`), a pre-existing envelope difference present for every reference diagnostic, not specific to this boundary. No other limit moved (table in Part B). Symlink loop: `Err "E_FILE_READ"` on 3.11, 3.15 and native for a self-link and a two-link cycle, no traceback. **Defect:** `tests/test_input_boundary.py` is red 1/6 on both interpreters today (`test_configuration_files_keep_their_one_mib_bound`): its native durable invocation carries no `--lock`, and the native binary built from today's tree answers `E_LOCK_REQUIRED` (the native lockfile lane's `cli.rs` edit of 08:24, after the repair's 06:35 test run). Not a boundary regression; a test (or ordering) change is required. |
| **VAL-C-BENCH** | **FAIL** (honest, as the owner directed; and the published identities are stale again) | The published `benchmarks/report.md` / `report.json` are byte-identical to the repair's evidence run (`7f1295ba…` / `380aac15…`) and that run satisfies every protocol clause I can check: 30/30 cases valid incl. the three 100k cases, seed 26026, 30/30 goldens equal my own implementation, checked arithmetic read in the Rust sources, three roots with identical binary hashes in three distinct Cargo targets, strict alternation, 3 + 20 pairs, startup separately, RSS, p50/p95, every summary and all 80 bootstrap intervals and 4 geometric means reproduced to 1e-9, geomeans over the 9 valid compute cases only, no hidden failures, "provisional and unratified" wording, gate **FAIL** 13.24x [13.12, 13.37] against 1.25x (183/183 recomputation checks). The Rust baselines rebuilt from today's tree hash identically to the published ones (`62b804cf… / e4f7a788… / c9794a40… / 31653022…`); the retained candidate binaries hash to the report. **What fails:** (1) the gate, by the owner's instruction; (2) the Primordial identities are stale **again**: today's tree compiles `ints` to `1a6caf4a…` with runtime sources `5625338b…` against the pinned `92965880…` / `874ea8f0…`, because `native_src/{cli,durable,lib,lock}.rs` were edited at 08:24 and `benchmarks/run.py` at 08:31 (the harness now passes `--lock` to the native candidate on every run; the published `run_flags` show no `--lock`). A rerun + republish is needed before the report describes what gets committed. Not a boundary_r1 error. Re-measurement: Part D. |

## Earlier defects: closed or open

The four defects of `validation/boundary_scrutiny_r1/report.md` (plus its two record/environment notes), as the repair receipt claims to have closed them:

| # | Earlier defect | Repair claim | What I ran | Status |
|---|---|---|---|---|
| 1 | Reference CLI `--input-file` still 1 MiB (`E_LIMIT "Source exceeds 1 MiB"`) | `__main__.py` switched to `read_input_file` | `grep`: line 15 imports `read_input_file`, line 132 uses it; `probes/boundary_probe.py` on 3.11.17 and 3.15.1: exact16 → `complete` 16777208 exit 0; over16 → `E_LIMIT "Host input file exceeds 16 MiB"` exit 1; identical to native in code, message, value, exit on all 18 shapes | **CLOSED** |
| 2 | Published benchmark identities stale (SPDX + `durable.rs` edits after the 05:29 run) | Protocol rerun at 06:40–06:50, republished; hashes equal the tree | `identity-check.json`: baseline binaries rebuilt today = pinned (4/4); retained candidate binaries = pinned (12/12); but `compile ints` today → `1a6caf4a…`, runtime sources `5625338b…` ≠ pinned `92965880…` / `874ea8f0…` (`logs/compile-ints-now.json`); `native_src` mtimes 08:24:48, `run.py` 08:31:02, after the run | **CLOSED at 06:50, RE-OPENED by concurrent edits** (same shape as before; a rerun + republish is needed again) |
| 3 | Non-UTF-8 input file: reference `E_ENCODING` vs native `E_INPUT` | One code, `E_ENCODING "Input file must be valid UTF-8"`, UTF-8 judged after the size bound | `invalid-utf8.json` (9 B) and `invalid-utf8-big.json` (exactly 16 MiB, last string byte `\xff`): all three engines `E_ENCODING "Input file must be valid UTF-8"`, exit 1; `truncated-utf8-over.json` (16 MiB + 1 with a lone lead byte as the extra byte): `E_LIMIT` on all three, so the size bound is judged first | **CLOSED** |
| 4 | Configuration bound message: reference `"Host configuration exceeds1MiB"` | `runtime_cli.read_json` → `E_LIMIT "Host file exceeds 1 MiB"`, limit + 1 read | `probes/limits_probe.py` config-bound rows: 1 048 577-byte `--capabilities` with a 13-byte input → `E_LIMIT "Host file exceeds 1 MiB"`, exit 1, **no store file** on native, 3.11, 3.15; 1 048 576 bytes accepted (`complete`, result 5) on all three | **CLOSED** |
| 5 | Receipt said VAL-C-PARITY had no validation record (outdated) | — (record only) | The repair receipt does not repeat the statement | **CLOSED** (record) |
| 6 | Machine not quiet | Load recorded in `report.json.host` and in `report.md` as a sentence | Published run: `load_average_start/end` 3.50 → 2.77, 20 samples 2.72–6.64 (`logs/load-during-protocol-run.log` of the repair); my session: 1.9 → 18.1 (`logs/load-samples.txt`) | **OPEN, environmental**; disclosed |

## Part A — the 16 MiB boundary, both engines (`probes/build_probe_files.py`, `probes/boundary_probe.py`, `logs/boundary_probe.jsonl`)

Files built by me in `/private/tmp/boundary_scrutiny_r1/reval1/probe/` (`logs/build_probe_files.log`, every size asserted):
`{"x":"aaa…"}` of exactly 16 777 215 / 16 777 216 / 16 777 217 bytes (`under16`, `exact16`, `over16`); `over16-ws` (16 MiB of JSON + `\n`
= 16 777 217 B); `exact16-ws` (16 MiB − 1 of JSON + `\n` = exactly 16 777 216 B); `exact16-multibyte` / `over16-multibyte` (the string is
`é` × 8 388 604 = exactly 16 MiB, and + one `a`); `invalid-utf8` (9 B, `\xff`); `invalid-utf8-big` (exactly 16 MiB, last string byte
`\xff`); `truncated-utf8-over` (16 MiB + 1, the extra byte a lone `\xc3` lead byte); `bom` (UTF-8 BOM + object); `empty` (0 B);
`not-json` (`{`); `small`; a directory; a missing path; `over16-link.json → over16.json`; `/dev/zero`; a 67-byte `main.prm`
(`task main(x:Text)->I64 effects[]{return text_len(x);}`) compiled natively (binary `eda4504a…`, runtime sources `5625338b…`);
one lockfile per interpreter (`lock_hash c0c0438a…`, equal on 3.11 and 3.15).

Expected values computed by me: `text_len(x)` = bytes − 8 for ASCII payloads (16777207 / 16777208 / 5), 8 388 604 for the `é` payload.

| File (bytes) | native | reference 3.11.17 | reference 3.15.1 | exit (all) | identical code/message/value |
|---|---|---|---|---|---|
| under16 (16 777 215) | `complete` 16777207 | same | same | 0 | yes (stdout JSON byte-identical) |
| **exact16 (16 777 216)** | **`complete` 16777208** | **same** | **same** | 0 | yes (byte-identical) |
| **over16 (16 777 217)** | **`E_LIMIT "Host input file exceeds 16 MiB"`** | **same** | **same** | 1 | yes (JSON differs only in `diagnostic.source`) |
| over16-ws (valid JSON + `\n`, 16 777 217) | `E_LIMIT` (byte bound, not JSON bound) | same | same | 1 | yes |
| exact16-ws (16 777 216 incl. `\n`) | `complete` 16777207 | same | same | 0 | yes |
| exact16-multibyte (16 777 216) | `complete` 8388604 | same | same | 0 | yes |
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

Durable path (`--store … --run-id r1`), both engines: over16 → `E_LIMIT`, exit 1, **no store file**, with or without `--lock`
(the input bound is judged before the lock requirement on both engines); exact16 with `--lock` → `complete`, result 16777208,
store created, on native, 3.11 and 3.15; exact16 **without** `--lock` → `E_LOCK_REQUIRED`, no store, on all three (today's
native binary enforces the owner's lockfile decision as the reference does). Verdict column of the probe: 57 true, 3 false,
where the 3 false are my own `judge()` reading `value` instead of `result` on the durable success rows (the rows themselves
show `complete` / 16777208 / store exists); kept in the log as a fixture error, not a product finding.

"Identical JSON diagnostics": the error-case stdout objects agree on `schema`, `code`, `message`, `severity`, `line`,
`column`, `module`, `span`, `status` and exit; the single difference is `diagnostic.source` (`"…/main.prm"` on the reference,
`null` on native, the compiled binary carrying no source path). It is the same for `E_INPUT` and `E_HOST_IO`, so it is the
engines' diagnostic envelope, not this lane's change. Recorded as a low note for the owner, not a defect against the decision.

Lane tests, run by me (`logs/unittest-test_input_boundary-py311.log`, `-py315.log`): **6 run, 1 failure on each interpreter**:
`test_configuration_files_keep_their_one_mib_bound` — the native `--store … --capabilities caps-exact.json` invocation
(no `--lock`) now answers `E_LOCK_REQUIRED "A new durable run identity requires --lock with a verified lockfile; run c does not
exist in this store and nothing was created"`. The other five pass, including the reference/native byte-for-byte agreement
and the `E_ENCODING` parity test. The repair receipt's "6 passed" was observed at 06:35–06:53 against a tree without the
08:24 `cli.rs` change (`stat`: `cli.rs`, `durable.rs`, `lib.rs`, `lock.rs` mtime 08:24:48). `tests.test_benchmarks` → **29 passed** on
3.11 and on 3.15 (`logs/unittest-test_benchmarks-*.log`).

## Part B — no other limit moved (`probes/limits_probe.py`, `probes/source_bound_probe.py`, `logs/limits_probe.jsonl`, `logs/source_bound_probe-*.jsonl`, `logs/limits-by-source.log`)

| Limit | Engine(s) | Probe (files built by me) | Observed | Verdict |
|---|---|---|---|---|
| Source file 1 MiB | reference `check` 3.11/3.15; `compile` (Python front end) | valid module padded with a `#` comment to exactly 1 048 576 B / 1 048 577 B | `checked` at exact (both interpreters), `E_LIMIT "Source exceeds 1 MiB"` at +1 (both; also `compile`); compile at exact: see `logs/source_bound_probe-compile.jsonl` | **PASS** (first attempt padded with `//`, which the language does not have → `E_PARSE`; fixture error, kept in `logs/limits_probe.jsonl`) |
| Host configuration file 1 MiB | native, reference 3.11, reference 3.15 (`--capabilities`, 13-byte input so the input reader cannot mask it, `--lock`) | `{"grants":{}}` padded to 1 048 576 / 1 048 577 | accepted / `E_LIMIT "Host file exceeds 1 MiB"`, exit 1, no store file; same message on all three | **PASS** (defect 4 closed) |
| Artifact text 1 MiB (`remember`) | native, 3.11, 3.15 | `artifact.prm` doubles `"a"` 20 times in-program: 1 048 576 B exact, and + `"b"` | exact → `Artifact<Text>` id `sha256:…` equal to my own SHA-256 of the canonical envelope on all three; +1 → `E_LIMIT "Text exceeds 1 MiB"`, exit 1, all three | **PASS**, engines agree |
| `read_text` 1 MiB | native, 3.11, 3.15 | `reader.prm`, resources `exact.txt` 1 048 576 B, `over.txt` 1 048 577 B | `Ok` 1 MiB text / `Err "E_LIMIT"` on all three | **PASS** (`Capabilities.read_file` default is 16 MiB + 1 but both callers still judge at 1 MiB: `general_runtime.py:474-476`, `durable.rs:973-978`) |
| Provider input 1 MiB | both | not reachable without a subprocess provider (live excluded) | `providers.py:54-55` and `process.rs:374-375`: `1024*1024` / `1048576`, `E_LIMIT "Provider input exceeds 1 MiB"` | **PASS by source only** |
| IR 2 MiB / general IR 64 MiB; text literal 1 MiB; text value 16 MiB | both | source read | `bytecode.py:9`, `general_ir.py:12`, `ir.rs:8`; `runtime.py:19`, `artifacts.rs:22`; `execution.rs:80/107` | unchanged (not probed) |

Symlink loop through the real CLI (`reader.prm`, `caps.json` with `root: res`): `res/loop → loop` and the two-link cycle
`chain-a → chain-b → chain-a`: `read_text` → `{"tag":"Err","values":["E_FILE_READ"]}`, exit 0, empty stderr (no `RuntimeError`
traceback) on reference 3.11.17, reference 3.15.1 and native; `plain.txt` → `Ok "hello\n"` on all three. **PASS.**

## Part C — the republished report against the frozen protocol (`probes/recompute_stats.py`, `logs/recompute_stats.log`: 183 checks ok, 0 problems)

Command: `python3.11 -I probes/recompute_stats.py language/reports/boundary_r1_repair_1/protocol-run language/benchmarks`
(the script is the earlier round's, unchanged in logic; its docstring names this round).

| Clause (rev 1) | How I checked | Verdict |
|---|---|---|
| Four families; 1k/10k/100k and 10/100/1000 | 30 cases: `{ints,lists,text: {1000,10000,100000}, durable: {10,100,1000}}`, 4 startup, 14 edge | **PASS** |
| Seed 26026, deterministic inputs | `seed` 26026; all 30 input SHA-256 equal `input_sha256`; max input 6 993 673 B < 16 MiB | PASS |
| Goldens independent, before timing | My own implementation (range-checked fold, truncated-remainder filter, whitespace tokenizer, canonical-JSON SHA-256 envelopes, store facts) equals **30/30** goldens; `harness.log` verifies before timing | PASS |
| Edge cases outside timing; exact output; nothing discarded | 818 samples all `ok`; 0 timeouts; 0 over RSS budget; 0 `kept_store`; exit codes {0: 806, 1: 12 = four error-golden cases × 3 candidates} | PASS |
| Rust baselines: identical algorithms, checked arithmetic | Read `ints.rs`/`lists.rs`/`text.rs`/`common.rs`/`durable.rs` in today's tree (`checked_add`/`checked_mul`/`checked_sub`, `i64::try_from` counts); no `overflow-checks` in recorded flags; `Cargo.toml` pinned `af3be661…` unchanged; today's rebuild (`logs/baseline-build-reval.log`, 0 `overflow-checks` lines, `--edition=2021 -C opt-level=3`) reproduces all four published binary hashes, so the sources I read are the sources that were measured | PASS |
| Pinned rustc/edition/flags/dependencies | rustc 1.99.1 (58cf8f9c3), edition 2021, 36 locked versions, `Cargo.lock` `f5e779b7…` = disk | PASS |
| Two clean build roots verify identity | checkout + root-a + root-b, three distinct Cargo targets, 12/12 hashes equal; retained binaries re-hashed by me: 12/12 equal the report | PASS at run time (see staleness) |
| Fresh process; alternate order; 3 warm-ups + 20 pairs | per case and candidate: pairs 3..22 measured, 0..2 warm-up, strictly alternating; `samples.jsonl` 818 = 82 verify + 96 warm-up + 640 measured; CPU series equal between `samples.jsonl` and `report.json` | PASS |
| Startup-only cost separately | 4 startup cases, 20 pairs | PASS |
| Full-process and kernel CPU/wall, RSS, p50/p95, mean/variance | every summary recomputed to 1e-9; `startup + kernel ≤ wait4 CPU + 1 ms`, `kernel_wall ≤ wall` on every run | PASS |
| 95 % paired bootstrap, 1000 resamples, seed 26026 | all 80 intervals and 4 geometric means reproduced exactly; independent bootstrap (seed 99, 4000 resamples) within ±3 % on every CPU interval | PASS |
| Geomean over valid compute cases only; durable separate; failures never aggregated | `aggregates.cases` = 9 compute ids; durable 3; `failures` empty | PASS |
| 1.25x provisional; no speed claim; FAIL stated | `report.md`: "**VAL-C-BENCH: FAIL.**", "provisional and unratified", "No parity claim is made"; `gate.status` FAIL, `parity_claimed` false, nine compute cases above 2x listed, 13.243 named against 1.25x | PASS |
| Cache policy; fresh DB per durable run; 60 s; 512 MiB; model wait never counted | configuration and limitations present; stub adapter | PASS |
| Published report equals the evidence run; no home path | `7f1295ba…` / `380aac15…` in both places; no `/Users/` | PASS |
| Load disclosure | `host.load_average_start/end` 3.50 → 2.77; `report.md` says "not quiet" (numbers in JSON) | PASS |

### Identities today versus the published run (`identity-check.json`, `logs/compile-ints-now.json`, `logs/native-lock-and-harness-flags.log`)

| Item | published (run 06:40–06:50) | today (08:48–08:53) | Cause |
|---|---|---|---|
| bench-ints / lists / text / durable | `62b804cf… / e4f7a788… / c9794a40… / 31653022…` | **identical** (fresh target, `--offline --locked`) | baseline sources unchanged since the run (`source_sha256` map equals today's files) |
| Primordial `ints` binary; runtime sources | `92965880…`; `874ea8f0…` | **`1a6caf4a…`; `5625338b…`** | `native_src/{cli,durable,lib,lock}.rs` edited 08:24:48 (native lockfile lane: `E_LOCK_REQUIRED`, `--lock` verification, `run_exists`, pre-store admission); my probe binaries carry the same `5625338b…` |
| Harness candidate flags | `run_flags` without `--lock` | `run.py:538` passes `--lock locks/<family>.lock` to the native candidate on every run (`run.py` mtime 08:31:02); today's binary accepts it on a pure run and refuses a wrong lock with `E_LOCK_MISMATCH`; the retained 06:50 binary refuses `--lock` with `E_ARGUMENT "Unknown or incomplete option --lock"` | harness adapted to the native lock decision after the published run |

So the published report is a faithful record of a complete protocol run and the retained binaries still hash to it, but
the Primordial half of the tree no longer builds to those bytes and the harness no longer runs the candidate with the
recorded flags. A rerun (`run.py --fresh-root-targets --publish benchmarks`) is needed before the report can describe the
tree that gets committed — the same situation as my earlier finding 2, re-created by concurrent lanes.

## Part D — independent re-measurement, one size per family (`probes/rerun_timing.py`, `logs/rerun_timing.log`, `rerun/`)

Separate harness (fresh process, `os.wait4`, alternating order, 3 + 20 pairs, strict typed comparison against my own goldens on
every run, fresh store per durable run with facts checked, `--timing` parsed), against the repair's retained binaries after
hash-checking all eight against the published report (8/8 equal; `logs/rerun_timing.log` first line). The script is the earlier
round's, unchanged in logic. A first attempt passed the inputs directory as a relative path, so every child process (cwd = the
output directory) answered `E_INPUT "Cannot read input file"`: fixture error, kept as `logs/rerun_timing-attempt1-relative-input-path.log`
and `rerun/samples-attempt1-relative-input-path.jsonl`, not a product finding.

**Pass 1 (08:56–08:58), machine heavily loaded by other agents: 1-minute load 18.1 at start, 13.0 at the end** (`rerun/summary-loaded.json`,
`rerun/samples-loaded.jsonl`, 184 runs):

| Case | my CPU p50 primordial / rust (s) | published | my CPU ratio [95 %] | published | overlap | my kernel ratio [95 %] | published | overlap | my RSS p50 MiB p / r | published | bad runs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ints-n100000 | 0.1105 / 0.00781 | 0.0719 / 0.00383 | 14.89 [13.57, 16.47] | 18.68 [18.47, 18.91] | no | 250.3 [231.0, 270.3] | 210.3 [206.1, 213.6] | no | 24.3 / 8.3 | 24.3 / 8.3 | 0 |
| lists-n100000 | 0.2548 / 0.00547 | 0.1815 / 0.00416 | 43.89 [40.59, 47.56] | 43.44 [42.92, 44.04] | yes | 404.2 [374.4, 432.1] | 322.2 [316.1, 328.3] | no | 33.1 / 8.4 | 32.5 / 8.4 | 0 |
| text-n100000 | 3.1855 / 0.05415 | 2.2774 / 0.04432 | 56.98 [54.03, 60.34] | 51.43 [51.19, 51.71] | no | 118.3 [110.7, 126.3] | 105.4 [104.7, 106.1] | no | 64.2 / 36.0 | 62.3 / 35.9 | 0 |
| durable-n100 | 0.3147 / 0.16136 | 0.2631 / 0.13110 | 2.07 [1.98, 2.16] | 2.00 [1.98, 2.02] | yes | 2.1 [2.0, 2.2] | 2.0 [2.0, 2.0] | yes | 15.9 / 4.2 | 15.6 / 4.2 | 0 |

All 184 runs golden-equal, exit 0; durable store facts equal on all 46 durable runs; RSS p50 agrees to 0.6 MiB or better on
all eight candidate/case pairs. The CPU p50s of **both** candidates are 30–55 % above the published ones on every compute
case, which is the load, not the binaries; two of four CPU-ratio intervals (lists, durable) and one kernel interval (durable)
overlap the published ones, the others do not (ints lower at 14.9x, text higher at 57.0x, kernel ratios higher). Under this load
the distribution comparison is **inconclusive** for the full-process ratios; what it does establish is that every compute ratio
measured here is again far above the provisional 1.25x and that the published goldens, RSS figures and the direction of every
ratio reproduce. A second pass was started once the load fell (see below; if the section is absent, the load did not fall within
the time I allowed and the second pass did not run).

**Pass 2 did not complete before this report was closed** (the wait-for-quiet loop and run are in `logs/rerun_timing-second-pass.log`; if a `rerun-quiet` result exists under scratch it was not evaluated here).


## Findings (ranked)

1. **`tests/test_input_boundary.py` is red (1/6) on Python 3.11 and 3.15 in today's tree.** `test_configuration_files_keep_their_one_mib_bound`
   runs the native binary with `--store … --run-id c --capabilities caps-exact.json` and no `--lock`; the native binary built from today's
   `native_src` (edited 08:24:48 by the native lockfile lane) answers `E_LOCK_REQUIRED` and creates no store, so the test's expected
   `('complete', 0)` is `('error', 1)`. The reference half of the same test already passes `--lock`. The boundary behaviour the test guards
   is intact (its other five tests pass, including the reference/native byte-for-byte agreement). A test change (pass `--lock`, as the
   reference branch does) or a lane-ordering decision is required; medium; product_defect true (test file).
2. **Published benchmark identities are stale again relative to the working tree.** `compile ints` today → binary `1a6caf4a…`, runtime
   sources `5625338b…`, against the pinned `92965880…` / `874ea8f0…`; `run.py` now passes `--lock` to the native candidate while the published
   `run_flags` show none. Cause: `native_src/{cli,durable,lib,lock}.rs` (08:24) and `run.py` (08:31) edited after the 06:40–06:50 run. The run
   itself is complete and reproduced (Part C); the baselines are current (identical rebuild). A rerun + republish is needed before commit;
   medium; product_defect true (published `benchmarks/report.md` / `report.json` must change); not a boundary_r1 error. Same shape as my
   earlier finding 2.
3. **Diagnostic envelopes differ in `diagnostic.source`** for every host-boundary refusal: the reference prints the program's `.prm` path, the
   native binary `null`. Code, message, severity, schema, line, column, module, span, status and exit are identical, as the owner's decision
   asks ("same code and message"). Pre-existing for every reference diagnostic (`E_INPUT`, `E_HOST_IO` too); low; product_defect false
   (an owner decision whether a compiled binary should carry a source path, or the reference should drop it for host-side diagnostics).
4. **`E_HOST_IO` messages carry OS strings that differ between engines** (`Is a directory (os error 21)` vs `[Errno 21] Is a directory: …`).
   Same code, same exit; pre-existing; low; product_defect false unless the owner wants the message normalized.
5. **Machine not quiet** during the published run (load 2.7–6.6, disclosed) and very loud during mine (13–18, Part D). Environmental;
   product_defect false.
6. My own fixture errors, kept in evidence: `//` comment padding (Primordial uses `#`), relative inputs path in the first rerun attempt,
   `judge()` reading `value` on durable rows. None is a product finding.


## Limits

- The reference's `diagnostic.source` field and the engines' OS-string messages for `E_HOST_IO` were observed, not judged against a specification; neither is part of the owner's decision.
- The provider 1 MiB bound was verified by source, not exercised (the only subprocess provider is the live one, excluded).
- IR/literal/value limits were read in source, not probed.
- The re-measurement used the repair's retained binaries (hash-verified against the published report) so that the comparison is like-for-like; today's tree builds different Primordial bytes (identity section), and I did not time those.
- One size per family only; `durable-n1000` (15 s per run) was not re-measured. The machine was heavily loaded by other agents during my measurement (Part D states the load).
- `VAL-E-LIVE`, `VAL-X-EVAL` excluded by the owner; full test suite not run (integrator). The native `E_BUDGET`-after-store ordering noted by the repair receipt is another lane's and was not re-probed.
- Scratch left in place: `/private/tmp/boundary_scrutiny_r1/reval1/` (probe files, binaries, baseline target; rerun stores deleted by the harness).

## Files in this directory

- `report.md` (this)
- `probes/build_probe_files.py`, `probes/boundary_probe.py`, `probes/limits_probe.py`, `probes/source_bound_probe.py`,
  `probes/recompute_stats.py`, `probes/rerun_timing.py` — executed as quoted
- `logs/build_probe_files.log`, `logs/compile-main-and-locks.log`, `logs/compile-ints-now.json`, `logs/identity-check.log`,
  `logs/baseline-build-reval.log`, `logs/baseline-source-pins.log`, `logs/boundary_probe.jsonl`, `logs/limits_probe.jsonl`,
  `logs/source_bound_probe-check.jsonl`, `logs/source_bound_probe-compile.jsonl`, `logs/limits-by-source.log`,
  `logs/recompute_stats.log`, `logs/rerun_timing.log`, `logs/rerun_timing-attempt1-relative-input-path.log` (failed attempt, kept),
  `logs/native-lock-and-harness-flags.log`, `logs/report-wording-and-registry.log`, `logs/load-samples.txt`,
  `logs/unittest-test_input_boundary-py311.log`, `-py315.log`, `logs/unittest-test_benchmarks-py311.log`, `-py315.log`
- `rerun/summary.json`, `rerun/samples.jsonl`, `rerun/samples-attempt1-relative-input-path.jsonl` (failed attempt, kept)
- `identity-check.json` — pinned vs today's hashes

## Shared record snippets

### For `language/VALIDATION.md`

```
## 2026-10-27 — Revalidation of the 16 MiB host input boundary and VAL-C-BENCH after repair 1 (boundary_revalidation_r1, Claude)

Report: `validation/boundary_revalidation_r1/report.md`. Verdicts: owner's 16 MiB boundary **PASS** (both engines, through the
real CLIs, on 18 input shapes: exactly 16 777 216 bytes complete, 16 777 217 bytes `E_LIMIT "Host input file exceeds 16 MiB"`,
identical code/message/value/exit; non-UTF-8 `E_ENCODING` on both; config bound message unified; symlink loop `Err E_FILE_READ`
on 3.11/3.15/native) with one open defect: `tests/test_input_boundary.py` is red 1/6 on both interpreters because today's native
binary requires `--lock` for a new durable identity (native lock lane, 08:24) and the test's native config-bound run passes none.
VAL-C-BENCH **FAIL** (gate 13.24x vs unratified 1.25x as the owner directed; the published run is complete and all 183
recomputation checks pass; baselines rebuild identically; Primordial identities stale again after the 08:24 `native_src` and
08:31 `run.py` edits — rerun + republish before commit). Re-measurement of one size per family under load 13–18: 184/184
golden-equal, RSS equal, ratios 14.9x–57.0x, interval overlap inconclusive under that load.

| Check | Observed |
|---|---|
| Native, reference 3.11.17, reference 3.15.1 on 16 MiB−1 / 16 MiB / 16 MiB+1 | `complete` 16777207 / `complete` 16777208 / `E_LIMIT "Host input file exceeds 16 MiB"`, exit 0/0/1, same on all three; durable path: no store file on refusal |
| Edge shapes (trailing newline, multi-byte, BOM, empty, `{`, directory, missing, symlink, `/dev/zero`) | codes identical on all three; byte bound before the UTF-8 check before JSON syntax |
| Non-UTF-8 input (9 B and exactly 16 MiB) | `E_ENCODING "Input file must be valid UTF-8"` on all three (earlier defect 3 closed) |
| Configuration file 1 048 577 B | `E_LIMIT "Host file exceeds 1 MiB"`, no store, all three; 1 048 576 accepted (earlier defect 4 closed) |
| Unchanged limits | source 1 MiB (`check` both interpreters, `compile`), `remember` text 1 MiB (3 engines agree), `read_text` 1 MiB (3 agree), provider 1 MiB (source) |
| Symlink loop and two-link cycle via the real CLI | `Err "E_FILE_READ"` on 3.11, 3.15, native; no traceback |
| Lane tests | `test_input_boundary` 5 pass / 1 FAIL (`E_LOCK_REQUIRED` from today's native binary) on 3.11 and 3.15; `test_benchmarks` 29/29 both |
| Published report | = evidence run (`7f1295ba…`/`380aac15…`); 30/30 valid; 183/183 checks; all intervals and geomeans reproduced; gate FAIL stated |
| Identities today | baselines identical (4/4); Primordial `ints` `1a6caf4a…`, runtime sources `5625338b…` ≠ pinned `92965880…`/`874ea8f0…`; harness now passes `--lock` to native |
```

### For `language/REMEMBRANCE.md`

```
### 2026-10-27 — Both halves hold; the tree keeps moving under the report

The second look found the boundary whole: sixteen mebibytes exactly go through both engines, one more byte is refused with
the same words, a bad byte is an encoding error on both, and a loop in the filesystem is an error value rather than a
traceback on every interpreter. The one red test is not about the boundary at all: while the repair ran, a neighbouring lane
taught the native binary to demand a lockfile for a new identity, and the test's native half had not been told. And the
benchmark report, true at ten to seven, again pins bytes the tree no longer builds, because the same neighbour changed the
runtime an hour and a half later. Nothing wrong was measured; the record simply lags the tree whenever lanes run side by side.
```

### For `BUGS_AND_ITERATIONS.md`

```
- boundary_revalidation_r1: 16 MiB boundary PASS in both engines (18 shapes, 3 engines, identical code/message/value/exit);
  earlier defects 1, 3, 4 closed; defect 2 (stale identities) closed at 06:50 and re-opened by the 08:24 native_src / 08:31
  run.py edits (rerun + republish before commit). New: `test_input_boundary` red 1/6 on 3.11 and 3.15 — native config-bound
  durable run lacks `--lock` against today's `E_LOCK_REQUIRED` native binary (test change needed). Low: `diagnostic.source`
  differs between engines (reference path vs native null); `E_HOST_IO` OS strings differ. VAL-C-BENCH FAIL honestly (13.24x).
```

