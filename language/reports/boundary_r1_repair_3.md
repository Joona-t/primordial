# Receipt: boundary_r1 repair round 3 — one strict host-JSON parser for the reference, the lockfile sentence names both engines, and the benchmark is republished a third time

Lane `boundary_r1`, repair round 3, branch `claude/primordial-language-continue`, 2026-10-27 11:16–11:40 local, Claude
(repair agent). Input: `validation/boundary_revalidation_r2/report.md` (three product defects, read as claims and reproduced
first), `reports/boundary_r1_repair_1.md`, `reports/boundary_r1_repair_2.md`. Binding texts: `ops/decisions/owner-decisions-2026-10-27.md`
("Raise to 16 MiB in both engines"; "Require --lock for new identities"; "Keep 1.25x, report FAIL honestly"; "Up to three
repair rounds per lane"), `ops/evaluation-protocol.md` revision 1, `ops/contracts/VAL-C-BENCH.md`, `language/AGENTS.md`,
`ops/guides/implementation.md`. Evidence: `reports/boundary_r1_repair_3/` (`logs/`, `probes/`, `protocol-run/`). Scratch left
under `/private/tmp/boundary_r1_repair_3/` (probe files and two probe binaries, the harness's clean roots, baseline target and
two per-root Cargo targets, four post-run identity binaries). Disk stayed above 4 GiB free (5.9 GiB at the start). Home path
replaced by `~` in every file saved under the repository. No git write of any kind; `VALIDATION.md`, `REMEMBRANCE.md`,
`plan.md`, `BUGS_AND_ITERATIONS.md`, `ops/STATUS.md`, `ops/RESUME.md` untouched (snippets below). No live provider, no
`PRIMORDIAL_LIVE_TRIAL`, full suite not run. No `boundary_r1_repair_3.md` existed and `/private/tmp/boundary_r1_repair_3/` did
not exist when I started: no dead attempt to continue from. Other lanes were idle (1-minute load 2.7 at the start, no cargo or
python work of theirs running); their uncommitted changes were present throughout and were not touched, except the two files
the defects named (`benchmarks/report.py`, one string; the published `benchmarks/report.json` / `report.md`, republished by the
harness). No native source was edited in this round; `native_src/src/*.rs` mtimes are unchanged (latest 09:40:44).

## Summary

All three validator defects were reproduced in this session; all three are closed in the working tree. None is a validator
fixture error: the validator's reproduction commands gave the same answers here.

1. **Reference host-JSON parsing lenient where native is strict (low).** `__main__.py` used plain `json.loads`, which accepts
   `NaN`/`Infinity`/`-Infinity`/`1e999` and lone surrogate escapes (so the typed check refused them one step later as
   `E_INPUT_TYPE` while native said `E_INPUT`) and which refuses nesting at the interpreter's recursion limit (3.11 near 1000
   containers, 3.15 never), while native applies a 2048-container bound. My probe found the mismatch runs both ways: at 1000
   nested lists native parses and 3.11 refuses. One parser now: `capabilities.parse_inputs`, used for `--inputs` and
   `--input-file`, mirrors `codec::parse_inputs` (2048 open containers counting the outer object, non-finite numbers and lone
   surrogates refused as `E_INPUT "Inputs must be valid JSON"`, duplicate key last-wins) and runs the decoder under the
   evaluator's `host_stack` so the bound, not the default recursion limit, decides. 21 malformed shapes × 3 engines: **10/21
   agreed before, 21/21 after**, no traceback anywhere. Native unchanged. Two tests added (unit and both CLIs); 8/8 on 3.11 and 3.15.
2. **`report.py` lockfile sentence (low).** The generated sentence now says the per-workload lockfiles were passed to the native
   candidate and the reference interpreter alike, because both engines mint a new durable run identity only under `--lock`.
   One string in another lane's idle file; the republished `report.md` carries it.
3. **Published benchmark identities stale (medium, third occurrence).** The frozen protocol was rerun unchanged after every edit of
   this round (`run.py --fresh-root-targets --publish benchmarks`, 11:25:11–11:34:44, load 2.1–5.7): 30/30 valid, 818/818 samples ok, identity agrees across the checkout and two clean roots with fresh Cargo targets, published `benchmarks/report.md` / `report.json` byte-identical to the evidence run, and the pinned hashes are what the tree builds now (all four workload binaries `42e7cc52…` / `cdf0dd08…` / `b468b063…` / `fe88ba0d…` and runtime sources `5f04b06c…` re-compiled afterwards and equal; baseline sources, binaries `62b804cf…` / `e4f7a788…` / `c9794a40…` / `31653022…` and `Cargo.lock` unchanged and equal; 23/23 identity checks). The republished `report.md` line 52 carries the corrected lockfile sentence. Gate: **VAL-C-BENCH: FAIL**, compute geometric mean **13.40x [13.29, 13.51]** beside the unratified 1.25x, kernel 173.7x, durable 2.93x; no parity claim. No native edit happened after this run (the last `native_src` mtime is still 09:40:44).

## Reproduced

| # | Defect | Before this repair (observed in this session) |
|---|---|---|
| 1 | Stale identities | `python3.11 -m primordial compile benchmarks/workloads/ints.prm --json --output /private/tmp/boundary_r1_repair_3/repro/ints-before` (11:16) → binary `42e7cc52…`, runtime sources `5f04b06c…`; `benchmarks/report.json` pinned `1a6caf4a…` / `5625338b…`; `native_src/src/cli.rs`, `durable.rs` mtime 09:40:44 > `report.json` 09:31:08 (`repro/compile-ints-before.json` in scratch) |
| 2 | Lenient reference parsing | `probes/malformed_probe.py` (my own files, 21 shapes, native + reference 3.11.17 + reference 3.15.1): `nan`/`infinity`/`neg-infinity`/`exp999`/`lone-surrogate`/`lone-low-surrogate` → native `E_INPUT`, both references `E_INPUT_TYPE`; `surrogate-key` → all `E_INPUT` but the reference message is the parameter-names one; `nest-1000` → native `E_INPUT_TYPE` (parsed), 3.11 `E_INPUT`, 3.15 `E_INPUT_TYPE`; `nest-2048` (2049 containers with the outer object) → native `E_INPUT`, 3.11 `E_INPUT`, 3.15 `E_INPUT_TYPE`; `nest-100k` likewise; agreement **10/21**, 0 tracebacks — `logs/malformed-probe-before.{log,jsonl}`. Raw `json.loads` on both interpreters (`probes/depth_probe.py`): 3.11 `RecursionError` from depth 1000 under the default limit 1000, 3.15 parses 100 000; both accept `NaN`, `Infinity`, `1e999` (→ `inf`) and `"\ud800"` |
| 3 | Lockfile sentence | `grep -n "only under" benchmarks/report.md` → line 52 "… with a lockfile per workload … because it mints a new durable run identity only under `--lock`" about the reference alone; `report.py:343` is the source; `run.py:537-541` pass `--lock` to the native candidate and to the reference |

Root cause of 2, read in `codec.rs` `parse_json`: a byte pre-scan counts `{`/`[` outside strings and refuses at depth > 2048 (so
`{"x":` + 2048 `[` is already over); `serde_json` refuses `NaN`/`Infinity` as syntax and lone surrogates in strings;
`visit_f64` refuses a non-finite float ("Nonfinite number"); duplicate keys are last-wins for inputs (`REJECT = false`). The
reference had none of the first three rules, and its depth answer came from CPython's recursion accounting, which changed
between 3.11 and 3.15.

## Fixed

- `primordial/capabilities.py`: `JSON_NESTING_LIMIT = 2048`, `parse_inputs(text)` and three private helpers (`_nesting_exceeds`:
  strings removed by one regex, then a bracket walk only when more than 2048 containers are opened in total, stopping at the first
  excess; `_finite_float` / `_nonfinite` as `parse_float` / `parse_constant`; `_holds_lone_surrogate`: an iterative walk over keys
  and strings, run only when the text carries a `\uDxxx` escape or a raw surrogate). `json.loads` runs under
  `general.evaluator.host_stack(JSON_NESTING_LIMIT + 64)`. Cost measured (`probes/depth_probe.py`, `logs/depth-probe-py3*.log`):
  regex pass 0.06–0.07 s on a 16 MiB string value; the bracket walk about 1.0–1.2 s on a 16 MiB input made only of `[]` pairs
  (bounded, no crash); 0.001 s on the 1 000 000-deep shape.
- `primordial/__main__.py`: `inputs=parse_inputs(text)` replaces the `json.loads` try/except; import line extended. No other line.
- `benchmarks/report.py`: the lockfile sentence (one string).
- `SPEC-v1.md`: four lines after the host input file bound, stating the shared strictness and the 2048-container bound.
- `tests/test_input_boundary.py` (6 → 8 tests, nothing weakened): `test_parse_inputs_is_as_strict_as_the_native_codec` (2047
  nested lists accepted and counted, 2048 refused; 16 refused shapes with code and message; duplicate key last-wins; brackets
  inside strings and escaped quotes not counted) and `test_malformed_json_inputs_answer_alike_in_both_engines` (eleven files
  through both CLIs: status, code, message, value and exit equal; expected codes asserted, `nest-1000` and `nest-2047` must be
  `E_INPUT_TYPE` on both — the 3.11 half of that assertion fails without the fix; inline `--inputs '{"x":1e999}'` on both).
- `design/host-input-boundary.md` § "Repair round 3" (decisions 13–15, this lane's record).
- `benchmarks/report.md`, `benchmarks/report.json`: republished from `reports/boundary_r1_repair_3/protocol-run/`.
- No new diagnostic code (`E_INPUT` is registered; `design/editor/diagnostic-codes.json` read: valid JSON, 154 codes; not edited).
  No native source changed.

## Not fixed and why

- **`tests/test_general_core.py::test_depth_bound_reached_before_host_stack (nested=True)`** errors on 3.11 and 3.15 with a
  `RecursionError` inside `general/parser.py` (`check_source` on a 400-deep parenthesised body), before anything this repair
  touches runs; `parser.py` (08:28) and the test (08:34) are another lane's edits, and `reports/durable_policy_r1.md` and
  `durable_policy_r1_repair_1.md` already record the same error as pre-existing. Not this lane's; left as found
  (`logs/unittest-test_general_core-py311.log`).
- **`diagnostic.source`** (reference `.prm` path, native `null`), **`E_HOST_IO` OS strings**, **`E_LOCK_ENTRY` vs
  `E_LOCK_MISMATCH`**, **`--inputs` + `--input-file` argparse exit 2 vs `E_ARGUMENT`**: validator findings 3–5, marked
  `product_defect: false`, awaiting an owner decision; not changed.
- A 16 MiB input consisting only of brackets costs the reference about one second in the bracket walk. Accepted as bounded work
  on an adversarial input rather than adding a byte loop over every input; recorded in decision 13.
- Interpreters 3.12–3.14 were not available on this machine; the 2048 bound is tested on 3.11.17 and 3.15.1 only.
- `primordial/__main__.py.orig` (untracked, 05:39, another lane's patch residue) was left alone.
- My own mistake, kept: after starting the protocol run I ran `sed -i` over `logs/*.log` to replace home paths, which replaced
  the file the harness's stdout and my load sampler were still writing; both files hold only their first lines (10 and 2) and
  the rest went to unlinked inodes. The harness's own `protocol-run/harness.log` is the complete record of the run and was not
  touched; a second sampler (`logs/load-during-protocol-run-2.log`) covers the run from 11:28. Nothing about the measurement
  changed; the truncated files are kept as they are.
- The full test suite was not run (integrator). No independent validation of this repair.

## Files Changed

Product: `language/primordial/capabilities.py`, `language/primordial/__main__.py`. Harness text: `language/benchmarks/report.py`.
Specification and record: `language/SPEC-v1.md`, `language/design/host-input-boundary.md`. Tests: `language/tests/test_input_boundary.py`.
Published benchmark: `language/benchmarks/report.md`, `language/benchmarks/report.json`. Receipt and evidence:
`language/reports/boundary_r1_repair_3.md`, `language/reports/boundary_r1_repair_3/` (`logs/`, `probes/malformed_probe.py`,
`probes/depth_probe.py`, `probes/identity_after.py`, `protocol-run/`). Not touched: any `native_src` file, `run.py`,
`goldens.py`, `workloads/*`, `diagnostic-codes.json`, any `validation/*`, any other lane's receipt.

## Verification

All commands from `language/` unless stated, `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
`PYTHONPATH=language` for unittest from the repository root, Python 3.11.17 (`~/.local/bin/python3.11`), Python 3.15.1
(`.venv/bin/python`), rustc/cargo 1.99.1 (Homebrew), macOS 27, Apple M4. Logs in `reports/boundary_r1_repair_3/logs/`.

| Check | Command | Observed |
|---|---|---|
| Reproduction 1 | `python3.11 -m primordial compile benchmarks/workloads/ints.prm --json --output /private/tmp/boundary_r1_repair_3/repro/ints-before` | `42e7cc52…` / `5f04b06c…` vs pinned `1a6caf4a…` / `5625338b…` |
| Reproduction 2 (before) | `python3.11 -I probes/malformed_probe.py . …/before.jsonl before` | 21 shapes × 3 engines: **agree 10/21**, 0 tracebacks — `malformed-probe-before.log` |
| Raw decoder behaviour | `python3.11 -I probes/depth_probe.py`; same with `.venv/bin/python` | 3.11: depth 990 parsed, 1000+ `RecursionError`; 3.15: 100 000 parsed; both accept `NaN`/`Infinity`/`1e999`/`"\ud800"`; scan 0.06–0.07 s (16 MiB string), 1.0–1.2 s (16 MiB of brackets) — `depth-probe-py311.log`, `-py315.log` |
| After the fix | same probe, `after` | **agree 21/21**, 0 tracebacks; `nest-2047` through all three CLIs → `E_INPUT_TYPE` (parsed), inline `--inputs '{"x":NaN}'` → `E_INPUT` on native and reference — `malformed-probe-after.log` |
| Lane test, 3.11 | `python3.11 -m unittest tests.test_input_boundary -v` (repo root) | **8 passed**, 2.0 s (native binary from the shared target) — `unittest-test_input_boundary-py311.log` |
| Lane test, 3.15 | same with `.venv/bin/python` | **8 passed**, 2.5 s — `-py315.log` |
| Benchmarks tests | `tests.test_benchmarks` on 3.11 and 3.15 | **29 passed** each — `unittest-test_benchmarks-py311.log`, `-py315.log` |
| CLI consumers | `tests.test_native_execution` (3.11) | **10 passed** — `unittest-test_native_execution-py311.log` |
| CLI consumers | `tests.test_general_core` (3.11) | 34 run, **1 error, pre-existing and another lane's** (`test_depth_bound_reached_before_host_stack (nested=True)`, `RecursionError` in `parser.py`; same on 3.15; recorded twice by durable_policy_r1) — `unittest-test_general_core-py311.log` |
| **Full protocol rerun** | `python3.11 benchmarks/run.py --out reports/boundary_r1_repair_3/protocol-run --scratch /private/tmp/boundary_r1_repair_3/scratch --fresh-root-targets --publish benchmarks` | exit 0, 11:25:11–11:34:44; **30 cases, 30 valid, 0 failed**; 818 samples, 818 ok; identity agrees across checkout, root-a, root-b (`protocol-run/harness.log` is the complete log; the stdout copy `logs/protocol-run.log` holds its first 10 lines and the exit line, see "Not fixed") |
| Identities after the run | `python3.11 -I reports/boundary_r1_repair_3/probes/identity_after.py reports/boundary_r1_repair_3/protocol-run` | **23 checks, 0 problems**: published = evidence (both files); no home path; `run_flags` carry `--lock`; the lockfile sentence names both engines; fresh `compile` of ints/lists/text/durable = pinned `42e7cc52… / cdf0dd08… / b468b063… / fe88ba0d…`, runtime sources `5f04b06c…` (4/4); baseline sources (5/5) and `Cargo.lock` = pinned — `identity-after.json` |
| Ratios (full process, 95 % paired bootstrap) | `report.md` | ints 2.55 / 6.08 / 18.88; lists 3.35 / 12.11 / 44.20; text 13.25 / 38.81 / 51.52 (1k / 10k / 100k); durable 1.19 / 1.99 / 10.67 (10 / 100 / 1000); compute geometric mean **13.40 [13.29, 13.51]**; kernel geometric mean **173.7 [170.8, 176.8]**; durable 2.93 [2.91, 2.95] |
| Gate | `report.json.gate` | `status FAIL`, `parity_claimed false`; geometric mean 13.396 above the provisional 1.25x; nine compute cases above 2x (listed in `report.md`) |
| Published = evidence | `shasum -a 256` | `report.json` `4c82bcca993b…` and `report.md` `7a1b8ac83153…` in `benchmarks/` and in `protocol-run/` |
| Load | `load-before-protocol-run.txt`, `load-during-protocol-run-2.log`, `report.json.host` | before 2.08 / 2.32 / 3.26 (11:25); `report.json.host` start 2.08 → end 3.39; 1-minute samples every 30 s from 11:28: min 2.56, max 5.73 (the first sampler's file holds 2 samples, see "Not fixed"); after 3.00 / 3.19 / 3.40 (11:34) |
| Registry | `json.load` of `design/editor/diagnostic-codes.json` | valid; 154 codes; not edited |

Comparison with the 09:31 run (same protocol, same machine): compute geometric mean 13.40x vs 13.58x; kernel 173.7x vs 172.2x; durable 2.93x vs 3.00x. Every per-case ratio moved within the load sensitivity already on record. The gate verdict is unchanged. No native optimization was attempted in this lane; the Primordial binaries differ from the 09:31 run only by the 09:40 `cli.rs`/`durable.rs` edits of the durable_policy lane, which this run now pins.

## Shared record snippets

### For `language/VALIDATION.md`

```
## 2026-10-27 — boundary_r1 repair 3: reference host-JSON parsing made as strict as native, benchmark republished for today's tree (Claude)

Receipt: `reports/boundary_r1_repair_3.md`; validator input: `validation/boundary_revalidation_r2/report.md`.

| Check | Observed result |
|---|---|
| Malformed host JSON, 21 shapes × native / reference 3.11.17 / reference 3.15.1 (`probes/malformed_probe.py`) | before: 10/21 agree (`NaN`/`Infinity`/`-Infinity`/`1e999`/lone surrogates `E_INPUT_TYPE` on the reference vs `E_INPUT` native; 1000-deep nesting parsed by native and 3.15, refused by 3.11; 2049 containers refused by native and 3.11, parsed by 3.15); after: **21/21 agree** on status, code, message, value and exit; 0 tracebacks |
| `capabilities.parse_inputs` (new, one parser for `--inputs` and `--input-file`) | 2048 open containers incl. the outer object accepted on 3.11 and 3.15, 2049 `E_INPUT`; non-finite numbers and lone surrogates (keys or values, any depth) `E_INPUT "Inputs must be valid JSON"`; duplicate key last-wins; native codec unchanged |
| `tests/test_input_boundary.py` | 6 → 8 tests, **8 passed on 3.11 and 3.15**; nothing weakened |
| `benchmarks/report.py` lockfile sentence | names both engines; carried by the republished `report.md` line 52 |
| Full frozen protocol, `--fresh-root-targets --publish` | exit 0, 11:25–11:34; 30/30 valid; 818/818 samples ok; identity agrees (checkout + two clean roots, fresh targets); published report = evidence run (`4c82bcca…`/`7a1b8ac8…`) |
| Identities vs the tree | fresh `compile` of all four workloads = pinned (`ints 42e7cc52…`, runtime sources `5f04b06c…`); baseline binaries, sources and `Cargo.lock` unchanged and equal; 23/23 checks; no `native_src` edit after the run |
| Ratios | compute geomean **13.40x [13.29, 13.51]**, kernel 173.7x, durable 2.93x; gate **VAL-C-BENCH: FAIL** (owner: keep 1.25x); no parity claim |
| `tests/test_benchmarks.py`, `tests/test_native_execution.py` | 29 passed on 3.11 and 3.15; 10 passed on 3.11 |

Limits: load 2.1–5.7 during the run (recorded); the 2048 bound is tested on 3.11.17 and 3.15.1 only (3.12–3.14 absent); a 16 MiB input made only of brackets costs the reference about 1 s in the bracket walk; `test_general_core.test_depth_bound_reached_before_host_stack (nested=True)` still errors in another lane's `parser.py` (pre-existing, recorded by durable_policy_r1); `diagnostic.source`, `E_HOST_IO` strings, `E_LOCK_ENTRY`/`E_LOCK_MISMATCH` and the argparse envelope await an owner decision; full suite not run; no independent validation of this repair.
```

### For `language/REMEMBRANCE.md`

```
### 2026-10-27 — One parser, and the record re-taken a third time

The third repair found that the two engines had never read host JSON the same way: the reference trusted the standard
library, which lets `NaN` and a lone surrogate through and stops nesting wherever the interpreter's recursion limit happens
to be, so a 1000-deep input was refused on one Python and accepted on another while the compiled binary sat at a bound of
its own. The fix was not to teach the typed check to name these refusals but to give the reference the native codec's rules
in one function, and to run the decoder under the stack the evaluator already knew how to raise, so the bound belongs to
the language and not to the host. Twenty-one broken shapes now get the same answer from three engines. The benchmark was
run again, last, after every edit, and pins the bytes the tree builds; the gate still says FAIL. The lesson from the second
round held and gained a footnote: do not rewrite a log that something is still writing.
```

### For `BUGS_AND_ITERATIONS.md`

```
- boundary_r1 repair 3: reference `--inputs`/`--input-file` now parsed by `capabilities.parse_inputs` with the native codec's
  rules (2048 containers incl. the outer object, non-finite numbers and lone surrogates `E_INPUT`, last key wins; decoder under
  `host_stack` so 3.11 and 3.15 agree); 21 malformed shapes × 3 engines 10/21 → 21/21; `test_input_boundary` 8/8 on 3.11 and
  3.15. `report.py` lockfile sentence names both engines. Benchmark republished from a fresh protocol run against today's tree
  (30/30 valid, identities equal the tree 23/23, gate FAIL 13.40x). Open, not this lane: `test_general_core` nested-parser
  error (another lane's `parser.py`); `diagnostic.source`, `E_HOST_IO` OS strings, lock and argparse envelope differences.
```
