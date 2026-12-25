# boundary_revalidation_r3 — revalidation of the owner's 16 MiB host input boundary and VAL-C-BENCH after repair round 3

Lane `boundary_revalidation_r3`, branch `claude/primordial-language-continue`, HEAD `510e7db` ("Night round 2", committed
2026-10-29 09:56:57 +0200), working tree clean at the start (`git status` showed only other validators' new `validation/*_r3/`
directories). 2026-10-29 10:04–10:20 local, Claude (independent validator, Fable 5.1). Read as claims: `reports/boundary_r1_repair_3.md`
and `reports/boundary_r1_repair_3/` (logs, probes, `protocol-run/`), the published `benchmarks/report.md` / `report.json`, the earlier
verdicts `validation/boundary_revalidation_r2/report.md`, `validation/boundary_revalidation_r1/report.md`,
`validation/boundary_scrutiny_r1/report.md`. Binding texts: `ops/decisions/owner-decisions-2026-10-27.md` ("Raise to 16 MiB in both
engines"; "Require --lock for new identities"; "Keep 1.25x, report FAIL honestly"; "Up to three repair rounds per lane"),
`ops/evaluation-protocol.md` revision 1, `ops/contracts/VAL-C-BENCH.md`, `ops/guides/validation.md`, `language/AGENTS.md`, the
2026-10-29 sections of `language/VALIDATION.md` and `ops/RESUME.md`. Product, tests, benchmarks, docs and receipts were read-only.
Written: this directory only (`report.md`, `probes/`, `logs/`) and scratch under `/private/tmp/boundary_revalidation_r3/` (left in
place, 326 MB after I removed my own two fresh Cargo targets, see "Limits"). No git write, no live provider, no `PRIMORDIAL_LIVE_TRIAL`,
full suite not run (integrator). No diagnostic code introduced; `design/editor/diagnostic-codes.json` read (valid JSON, 154 codes,
`E_INPUT` registered), not edited. Home path replaced by `~` in every saved file (the one remaining `/Users/` string in
`probes/recompute_stats.py` is that script's own check pattern, unchanged from the r2 copy). Every command and output quoted below was
run in this session; nothing is taken from a receipt. My own failed attempts are kept and named.

Toolchain observed: Python 3.11.17 (`~/.local/bin/python3.11`); `.venv/bin/python` reports **3.15.2** (the task text says 3.15.1;
what is on disk is what ran); rustc/cargo 1.99.1 (Homebrew); macOS 27 (Darwin 27.0.0), Apple M4, 10 cores. Cargo targets: my own
fresh `/private/tmp/boundary_revalidation_r3/cargo-target` (Primordial workloads) and `baseline-target` (Rust baselines) for the identity
check; the shared `/private/tmp/primordial-native-readiness/target` for the probe binaries and lane tests. Other round-3 validators
ran concurrently: 1-minute load 2.67 (10:04), 4.26 (10:15), 4.38 (10:17) (`logs/load-samples.txt`). Disk 19 GiB free at the start,
**826 MiB at 10:17** (other lanes' scratch too), 1.3 GiB after I removed my two Cargo targets at 10:18.

## Verdicts

| Target | Verdict | Reason |
|---|---|---|
| **OWNER-16MIB-HOST-INPUT-BOUNDARY** (owner decision: 16 MiB host input file in both engines) | **PASS** | Through the real CLIs on files I built with sizes asserted: 16 777 216 bytes → `complete` 16777208, exit 0, stdout JSON byte-identical on native, reference 3.11.17 and reference 3.15.2; 16 777 217 bytes → `E_LIMIT "Host input file exceeds 16 MiB"`, exit 1, on all three, with no store file on the durable path with or without `--lock`; `/dev/zero` → `E_LIMIT` on all three (read stops at 16 MiB + 1); a symlink to the over-limit file → `E_LIMIT`; a self-loop and a two-link cycle → `E_HOST_IO` (ELOOP) on all three, no traceback; invalid UTF-8 (9 B and exactly 16 MiB) → `E_ENCODING "Input file must be valid UTF-8"` on all three; 16 MiB + 1 whose extra byte is a lone UTF-8 lead byte → `E_LIMIT` (size judged before encoding). A FIFO delivering 16 MiB + 1 is refused and one delivering exactly 16 MiB completes (bound on bytes read, not a `stat` size); during a stalled read of a durable run no store exists and a SIGTERM during the stall leaves no store, journal or WAL file; 8 concurrent runs complete. Lane test `tests/test_input_boundary.py` **8/8 on 3.11.17 and 3.15.2**, run by me. 252 CLI runs, **0 tracebacks**. The two engine disagreements found (below) are in host-JSON number handling, not in the 16 MiB bound. |
| **VAL-C-BENCH** | **FAIL** (honest, as the owner directed; and the published identities are stale for the **fourth** time) | The published `benchmarks/report.json` / `report.md` are byte-identical to repair 3's evidence run (`4c82bcca…` / `7a1b8ac8…`); that run satisfies every protocol clause I can check (Part C: 30/30 valid incl. the three 100k cases, 14 untimed edge cases, seed 26026, 30/30 goldens equal my own implementation and verified before timing, 818/818 samples ok, 0 timeouts, 3 + 20 strictly alternating pairs, startup separate, every summary and all 80 bootstrap intervals and 4 geometric means reproduced, 183/183 checks). Compute geometric mean **13.396x [13.289, 13.510]** against the unratified 1.25x; kernel 173.7x; durable 2.93x; `gate.status FAIL`, `parity_claimed false`, nine compute cases above 2x listed. The Rust baselines rebuilt in my fresh target hash identically to the published ones (4/4), sources, `Cargo.lock`, `Cargo.toml` equal (7/7). **What fails:** (1) the gate, by the owner's instruction (not a product defect); (2) the Primordial identities are stale again: the tree at HEAD compiles `ints` to `bcc18599…` (lists `aa6cb211…`, text `e43c9de2…`, durable `1611a438…`), runtime sources `d9778146…`, against the pinned `42e7cc52…` / `cdf0dd08…` / `b468b063…` / `fe88ba0d…` / `5f04b06c…` (31/39 identity checks equal; the 8 unequal are exactly the four binaries and `runtime_sources_sha256`; IR, closure and generated-source hashes equal 12/12). Cause: `native_src/src/cli.rs` and `durable.rs` carry mtime **2026-10-27 11:49:58** (durable_policy_r1 repair 3, 11:40–12:10: `--timeout` text, `open_read_only`, `text_repr`), after the 11:25–11:34:44 run and publish. The receipt's sentence "no native edit happened after this run" was true at 11:40 and overtaken nine minutes later. The report does not describe the tree that was committed as `510e7db`. Product defect (the published `benchmarks/report.*` must be regenerated), not a boundary_r1 error. |

Protocol clauses in one sentence: every clause of `ops/evaluation-protocol.md` revision 1 is met **by the run** (correctness before
timing, four families and sizes, seed, edge cases outside timing, checked-arithmetic baselines with pinned toolchain and 36 locked
dependencies, two clean roots, fresh processes, alternation, 3 + 20 pairs, startup separate, full-process and kernel CPU/wall, RSS,
p50/p95, bootstrap, geomean over valid compute cases only, failures never aggregated, provisional wording, load disclosed), **except**
the identity clause as it applies to the tree at HEAD: "Pin candidate source/lock/compiler/binary hashes" is satisfied for the bytes
that were measured and no longer for the bytes the tree builds.

## Earlier defects: closed or open

Findings of `validation/boundary_revalidation_r2/report.md` (which repair round 3 claims to have closed), re-tested here:

| # | Earlier defect (r2) | Repair-3 claim | What I ran | Status |
|---|---|---|---|---|
| 1 | Published benchmark identities stale (3rd; `cli.rs`/`durable.rs` 09:40:44 after the 09:31 publish) | protocol rerun 11:25–11:34, republished, 23/23 identity checks, "no native edit after this run" | fresh-target `compile` of all four workloads from HEAD (`logs/compile-fresh-target.log`, 10:05:55–10:06:23) and `probes/identity_check.py` → `logs/identity-check.json`: **31/39 equal, 8 unequal** (four `binary_sha256`, four `runtime_sources_sha256`); `runtime_hash(native_src)` of the tree = `d9778146…` ≠ pinned `5f04b06c…`; `stat`: `cli.rs`, `durable.rs` 11:49:58 > `report.json` 11:34:44 (`logs/mtimes.log`) | **CLOSED at 11:34, RE-OPENED at 11:49:58** by durable_policy_r1 repair 3 (fourth occurrence of the same shape; the night ended without another rerun, so the committed report pins bytes the committed tree does not build) |
| 2 | Reference host-JSON parsing lenient vs native strict (`NaN`/`Infinity`/`-Infinity`/`1e999`/lone surrogates `E_INPUT_TYPE` vs `E_INPUT`; 100k nesting interpreter-dependent) | `capabilities.parse_inputs` mirrors `codec::parse_inputs`: 2048 containers, non-finite and lone surrogates `E_INPUT`, decoder under `host_stack`; 21 shapes 21/21 | `probes/boundary_probe.py`, 63 host-JSON shapes × 3 engines (Part B): the named shapes all agree (`nan`, `infinity`, `-infinity`, `1e999`, `-1e999`, `1E400`, lone high/low surrogate, surrogate key, surrogate nested 2046 deep, surrogate in a nested key, high surrogate followed by a non-low escape, nest 1000/2047 parsed on all three, nest 2048/2049/100k and 2049 objects `E_INPUT` on all three, `NaN` nested 2046 deep `E_INPUT`, brackets inside strings and escaped quotes not counted, duplicate key last-wins 2, inline `--inputs` strict on both). **Two new disagreements**: a **400-digit integer** → native `E_INPUT "Inputs must be valid JSON"` (serde_json parses it as an infinite `f64`, "Nonfinite number"), reference `E_INPUT_TYPE` (Python `int`) on both interpreters, for a `Text` and for an `I64` parameter; **`{"n":-0}` for an `I64` parameter → reference `complete` 0, exit 0, native `E_INPUT_TYPE`, exit 1** (serde_json keeps `-0` as the float `-0.0`). Neither shape was in the receipt's probe or in `tests/test_input_boundary.py` (grep: 0 hits) | **CLOSED for every shape the repair named; OPEN (residual, low)** for integer literals of 309–4300 digits and for `-0`: the repair's statement that "the typed check only ever sees values both engines parse alike" does not hold for these two |
| 3 | `diagnostic.source` differs (reference `.prm` path, native `null`) | not changed, owner decision | `logs/key-shapes-table.md`: among the 81 agreeing files, 12 (the complete cases) have byte-identical stdout JSON; the 69 error cases differ in `source` only (plus `message` on the 4 `E_HOST_IO` files) | **OPEN** (owner decision; product_defect false), unchanged |
| 4 | `E_HOST_IO` messages carry OS strings | not changed | `loop.json`/`cycle-a.json`: native `Too many levels of symbolic links (os error 62)` vs `[Errno 62] Too many levels of symbolic links: …`; `adir`, `missing.json` likewise | **OPEN**, low, unchanged |
| 5 | Lockfile for another program vs the over-limit file: `E_LOCK_MISMATCH` (native) vs `E_LOCK_ENTRY` (reference); `--inputs`+`--input-file` argparse rc 2 | not changed, owner decision | `logs/adversarial_probe.jsonl` `lock-vs-limit`: native `E_LOCK_MISMATCH "Closure hash differs from lock"`, reference `E_LOCK_ENTRY "Lockfile was created for entry num.prm, not main.prm"`; both before the input bound, no store | **OPEN**, low, unchanged (product_defect false pending the owner) |
| 6 | `benchmarks/report.md` line 52 explained the lockfiles by the reference alone | `report.py` sentence names both engines | `benchmarks/report.py:342-344` and the published `report.md:52`: "were passed to the native candidate and to the reference interpreter alike, because both engines mint a new durable run identity only under `--lock`" | **CLOSED** |
| 7 | Machine not quiet | load recorded | published run `host.load_average_start/end` 2.08 → 3.39 (recomputed); my session 2.7–5.2 (`logs/load-samples.txt`) | **OPEN, environmental**; disclosed |
| 8 | r2's own fixture errors | — | this round had its own, below; none is a product finding | n/a |

Also checked from the r2 verdict table: the `tests/test_input_boundary.py` lane test is 8/8 on both interpreters (was 6/6; the two
new tests run and pass); `tests/test_benchmarks.py` 29/29 on both (`logs/unittest-lane-tests.log`).

## Part A — the 16 MiB boundary, both engines (`probes/build_probe_files.py`, `probes/boundary_probe.py`, `logs/boundary_probe.jsonl`, `logs/key-shapes-table.md`)

Files built by me under `/private/tmp/boundary_revalidation_r3/probe/` with every size asserted (`logs/build_probe_files.log`):
`{"x":"aaa…"}` of exactly 16 777 215 / 16 777 216 / 16 777 217 bytes; `invalid-utf8.json` (9 B, `\xff`); `invalid-utf8-big.json`
(exactly 16 MiB, last string byte `\xff`); `truncated-utf8-over.json` (16 MiB + 1, the extra byte a lone `\xc3` lead); `over16-link.json →
over16.json`; `loop.json → loop.json`; `cycle-a.json → cycle-b.json → cycle-a.json`; a directory; a missing path; `/dev/zero`; three 16 MiB
floods (`[` × 16 Mi; `[]` × 8 Mi; a 16 MiB string made of `[`). Programs: `main.prm` (`module main; task main(x:Text)->I64 effects[]{return
text_len(x);}`, native `36523fed…`, lock `c02e88ca…`, the same lock hash the r2 validator minted for the same program) and `num.prm`
(`task main(n:I64)->I64 … return n`, native `5b6da1e5…`, lock `8d8944eb…`), compiled from the tree at HEAD in the shared target with
`--no-notices`. Expected values computed by me: `text_len` = bytes − 8 code points for ASCII payloads.

| File (bytes) | native | reference 3.11.17 | reference 3.15.2 | exit | wall s (nat / 3.11 / 3.15) |
|---|---|---|---|---|---|
| under16 (16 777 215) | `complete` 16777207 | same | same | 0 | 0.04 / 0.17 / 0.19 |
| **exact16 (16 777 216)** | **`complete` 16777208** | **same (byte-identical JSON)** | **same** | 0 | 0.03 / 0.18 / 0.19 |
| **over16 (16 777 217)** | **`E_LIMIT "Host input file exceeds 16 MiB"`** | **same** | **same** | 1 | 0.02 / 0.04 / 0.06 |
| invalid-utf8 (9) | `E_ENCODING "Input file must be valid UTF-8"` | same | same | 1 | |
| invalid-utf8-big (16 777 216) | `E_ENCODING` | same | same | 1 | 0.01 / 0.04 / 0.07 |
| truncated-utf8-over (16 777 217) | `E_LIMIT` (size before encoding) | same | same | 1 | |
| over16-link → over16 | `E_LIMIT` | same | same | 1 | |
| loop.json → loop.json | `E_HOST_IO "Too many levels of symbolic links (os error 62)"` | `E_HOST_IO "[Errno 62] …"` | same as 3.11 | 1 | no traceback |
| cycle-a → cycle-b → cycle-a | `E_HOST_IO` (ELOOP) | `E_HOST_IO "[Errno 62] …"` | same | 1 | no traceback |
| a directory / missing path | `E_HOST_IO` (OS strings differ, code equal) | | | 1 | |
| `/dev/zero` | `E_LIMIT` (read stops at 16 MiB + 1) | same | same | 1 | 0.006 / 0.04 / 0.06 |
| flood-open (`[` × 16 Mi) | `E_INPUT "Inputs must be valid JSON"` | same | same | 1 | 0.01 / 0.06 / 0.08 |
| flood-pairs (`[]` × 8 Mi) | `E_INPUT` | same | same | 1 | **0.03 / 1.15 / 1.41** (the reference's bracket walk; bounded, as the receipt disclosed) |
| flood-string (16 MiB string of `[`) | `complete` 16777208 | same | same | 0 | 0.04 / 0.18 / 0.20 |

Durable path (`--store … --run-id r1`), all three engines (`logs/boundary_probe.log` "durable" rows): over16 with `--lock` → `E_LIMIT`,
exit 1, **no store file**; over16 without `--lock` → `E_LIMIT`, no store (input bound judged before the lock requirement); exact16 with
`--lock` → `complete`, store created; exact16 **without** `--lock` → `E_LOCK_REQUIRED "A new durable run identity requires --lock with a
verified lockfile; run r1 does not exist in this store and nothing was created"`, exit 1, no store, identical message on all three.

## Part B — host-JSON strictness, 63 shapes × 3 engines (`logs/key-shapes-table.md` has every row)

Totals over all 84 files: 252 runs, **0 tracebacks, 0 timeouts**; my expectation judged on 231 runs: 215 pass, 16 "fail" of which 15 are
my own expectation error (for valid JSON of the wrong shape — `null`, `[]`, `{}`, extra key, `{"x":"a\\","y":…}` — all three engines say
`E_INPUT "Input object must match entry parameter names exactly"`, I had written down the malformed-JSON message; kept as a fixture error) and
**1 is real** (`{"n":-0}`). Engine agreement on (status, code, message, value, exit): **81/84 files**; the 3 disagreements:

| Shape | native | reference 3.11.17 and 3.15.2 | Reading |
|---|---|---|---|
| `{"x":` + 400 nines + `}` (Text parameter) | `E_INPUT "Inputs must be valid JSON"` | `E_INPUT_TYPE "Runtime value does not match Text"` | serde_json without `arbitrary_precision` parses an integer beyond `u64` as `f64`; above ~1.8e308 that is infinite and `codec.rs::visit_f64` refuses "Nonfinite number". Python keeps an exact `int` up to its 4300-digit guard, so the refusal arrives one step later at the typed check. 20 digits (finite `f64`) and 5000 digits (`ValueError` on Python, infinite on native) agree; the gap is 309–4300 digits. Same status and exit; no value escapes. **Low; residual of r2 defect 2.** |
| `{"n":` + 400 nines + `}` (I64 parameter) | `E_INPUT` | `E_INPUT_TYPE "Runtime value does not match I64"` | same cause |
| `{"n":-0}` (I64 parameter) | **`E_INPUT_TYPE`, exit 1** | **`complete` 0, exit 0** | serde_json parses `-0` as the float `-0.0` (to preserve the sign), so the native typed check sees a non-integer; Python parses `-0` as the `int` 0. A **valid** JSON integer literal is accepted by one engine and refused by the other. **Low** (an edge literal), but the only shape where the reference completes and native errors. |

Everything the repair named agrees (`nan`, `infinity`, `neg-infinity`, `exp999`, `neg-exp999`, `1E400`, `1e-999` → `E_INPUT_TYPE` on all three,
lone high / low surrogate, surrogate key, surrogate 2046 deep, surrogate in a nested key, high surrogate + `A`, valid pair → `complete` 1,
`"\\ud800"` → `complete` 6, nest 1000 / 2047 → `E_INPUT_TYPE` (parsed) on all three incl. 3.11, nest 2048 / 2049 / 100k → `E_INPUT`, 2048 nested
objects parsed and 2049 refused, 3000 flat sibling arrays parsed (depth, not count), 100 000 brackets inside a string → `complete` 100000, an
escaped quote followed by 3000 brackets → `complete` 3002, an unterminated string followed by brackets → `E_INPUT`, `NaN` 2046 deep → `E_INPUT`,
duplicate key → `complete` 2 (last wins), raw control byte, BOM, whitespace-only, trailing garbage, two values, leading `+`, leading zero,
trailing/leading dot, hex, single quotes, unquoted key, comment, trailing comma, tab in string → `E_INPUT` on all three; `\u0000` → `complete` 1;
I64 edge literals `9223372036854775807` / `-9223372036854775808` complete and `±1` beyond, `2^64`, `1.0`, `1e2`, `1e-999` → `E_INPUT_TYPE` on all
three). Inline `--inputs` (`logs/adversarial_probe.jsonl`): `NaN`, `1e999`, `"\ud800"`, 2049 containers → `E_INPUT` on all three; `{"x":"héllo"}` →
`complete` 5 on all three.

## Part C — the published report against the frozen protocol (`probes/recompute_stats.py` = r2's script with only the docstring changed; `logs/recompute_stats.log`: **183 checks ok, 0 problems**; `logs/protocol-clauses.log`)

| Clause (rev 1) | How I checked | Verdict |
|---|---|---|
| Four families; 1k/10k/100k and 10/100/1000 | 30 cases: 16 timed (12 sizes + 4 startup), 14 untimed edge cases (`*-empty`, `*-negative`, `ints-overflow-max/min`, `ints-boundary-exact`, `lists-overflow-map/reduce`, `text-unicode/whitespace`, `durable-unicode`) | PASS |
| Seed 26026, deterministic inputs | `seed` 26026; `input_sha256` = SHA-256 of the file on disk = `inputs.sha256` manifest for **30/30** (the manifest's 2026-10-29 09:39 mtime is the integrator's gitignore manifest, `reports/integration_round2_2026-10-29.md` item 4, not an edit of the run) | PASS |
| Goldens independent, before timing | the script's own implementation equals **30/30** goldens; `harness.log` verifies every case before any timing | PASS |
| Edge cases outside timing; exact output; nothing discarded | 818 samples all ok; 0 timeouts; 0 over-budget flags; exit codes {0: 806, 1: 12 = four error-golden cases × 3 candidates}; `failures: []` | PASS |
| Rust baselines: identical algorithms, checked arithmetic, pinned toolchain | my fresh-target `cargo build --release --offline --locked -v` (`logs/baseline-build.log`, 4.1 s) reproduces all four published binary hashes; sources, `Cargo.lock` `f5e779b7…`, `Cargo.toml` `af3be661…` equal; rustc 1.99.1, edition 2021, opt-level 3, 36 locked dependencies | PASS |
| Two clean build roots verify identity | checkout + root-a + root-b, three distinct Cargo targets, identity agrees 4/4 | PASS at run time (see staleness) |
| Fresh process; alternate order; 3 + 20 pairs; startup separate | per case and candidate pairs 0..2 warm-up, 3..22 measured, strictly alternating; 4 startup cases | PASS |
| Full-process and kernel CPU/wall, RSS, p50/p95, mean/variance; 95 % paired bootstrap 1000/26026 | every summary and all intervals reproduced; independent bootstrap (seed 99, 4000) within ±3 % on every case | PASS |
| Geomean over valid compute cases only; durable separate; failures never aggregated | 9 compute ids; 3 durable; `failures` empty | PASS |
| 1.25x provisional; no speed claim; FAIL stated | `report.md:5` "provisional and unratified", "No parity claim is made"; `gate.status FAIL`, `parity_claimed false`; nine compute cases above 2x listed | PASS |
| Cache policy; fresh DB per durable run; 60 s; 512 MiB; model wait never counted; load disclosed | `configuration`, 9 `limitations`, `host.load_average_start/end` 2.08 → 3.39 | PASS |
| Published report equals the evidence run; no home path | `4c82bcca…` / `7a1b8ac8…` in both places; 0 `/Users/` | PASS |
| Benchmarks protected from optimization edits | `run.py` 08:31, `goldens.py` 05:39, `report.py` 11:21, workloads 01:03, baseline sources 05:39 — all before the 11:25 run; `benchmarks/baseline/` unchanged since | PASS |
| **Pinned candidate identities describe the tree** | `logs/identity-check.json`: binaries and `runtime_sources_sha256` **differ** from what HEAD builds (8/39); `cli.rs`/`durable.rs` 11:49:58 | **FAIL** (fourth occurrence) |

### Identities at HEAD versus the published run (`logs/identity-check.json`, `logs/compile-fresh-target.log`, `logs/retained-binaries.sha256`)

| Item | published (run 11:25–11:34, 2026-10-27) | HEAD, my fresh target (10:05–10:06, 2026-10-29) | equal |
|---|---|---|---|
| bench-ints / lists / text / durable (Rust) | `62b804cf… / e4f7a788… / c9794a40… / 31653022…` | identical | 4/4 |
| baseline sources, `Cargo.lock`, `Cargo.toml` | pinned | identical | 7/7 |
| Primordial ints / lists / text / durable `binary_sha256` | `42e7cc52… / cdf0dd08… / b468b063… / fe88ba0d…` | **`bcc18599… / aa6cb211… / e43c9de2… / 1611a438…`** | 0/4 |
| `runtime_sources_sha256` | `5f04b06c…` | **`d9778146…`** (= `native_backend.runtime_hash(native_src)` of the tree) | 0/4 |
| `ir_sha256`, `closure_hash`, `generated_source_sha256` per workload | pinned | identical | 12/12 |
| toolchain | rustc 1.99.1 (58cf8f9c3) | identical | 4/4 |

So the workloads' IR and generated code are unchanged (the semantics measured are the semantics in the tree) and only the runtime crate
moved, but the protocol pins binaries, and the committed report pins binaries the committed tree does not build. I did not time the
HEAD binaries: that would be a new measurement, not a validation of the published one.

## Part D — adversarial pass (`probes/adversarial_probe.py`, `logs/adversarial_probe.jsonl`): every product probe PASS

| Probe | native | reference 3.11.17 | reference 3.15.2 | Verdict |
|---|---|---|---|---|
| FIFO delivering 16 777 217 B then EOF | `E_LIMIT`, exit 1 | same | same | PASS (bound on bytes read) |
| FIFO delivering exactly 16 777 216 B | `complete` 16777208 | same | same | PASS |
| durable run (`--store --run-id --lock`) on a FIFO stalling 4 s after 8 MiB; SIGTERM during the stall | alive during the stall, **no store during the stall**, exit −15, **no store/journal/WAL after** | same | same | PASS (the `BrokenPipe` tracebacks in `logs/adversarial_probe.log` are my feeder thread writing into the killed reader's pipe: harness side) |
| 4 native + 4 reference runs on exact16 at once | 8/8 `complete` 16777208, exit 0 | | | PASS |
| durable run with `NaN` / 2048-deep / lone-surrogate input and a valid lock | `E_INPUT`, **no store** | same | same | PASS 9/9 (input is parsed before any store is opened) |
| inline `--inputs` strictness, 5 texts | agree 5/5 | | | PASS |
| lockfile of another program vs over16 | `E_LOCK_MISMATCH`, no store | `E_LOCK_ENTRY`, no store | same | ordering agrees (lock before input bound); codes differ (carried defect 5) |
| lockfile with one byte altered vs exact16 | `E_LOCK_INVALID "Lockfile hash does not match its content"`, no store | same | same | PASS, identical on all three |

## Findings (ranked)

1. **Published benchmark identities stale relative to the committed tree, fourth time.** `benchmarks/report.json` pins `42e7cc52…`/…/`5f04b06c…`;
   HEAD builds `bcc18599…`/`aa6cb211…`/`e43c9de2…`/`1611a438…`, runtime sources `d9778146…`. Cause: durable_policy_r1 repair 3 edited `cli.rs` and
   `durable.rs` at 11:49:58 after the 11:34:44 publish; no later rerun before the 2026-10-29 commit. The run itself is complete and reproduced
   (Part C); baselines, IR, closure and generated sources are current. **Medium; product_defect true** (regenerate `benchmarks/report.*` with
   `run.py --fresh-root-targets --publish` as the last step after the final native edit); not a boundary_r1 error. The receipt's "no native edit
   after this run" was true when written.
2. **Integer literals of 309–4300 digits: native `E_INPUT`, reference `E_INPUT_TYPE`.** Residual of r2 defect 2 (the repair closed every shape it
   named). Same status and exit, no value escapes. **Low; product_defect true** if the "both engines parse alike" rule is to hold (mirror serde_json's
   f64 fallback in `parse_inputs` — refuse an integer literal whose magnitude exceeds `f64` range as `E_INPUT` — or the reverse in `codec.rs`).
3. **`-0` for an `I64` parameter: reference `complete` 0, native `E_INPUT_TYPE`.** A valid JSON literal accepted on one engine and refused on the
   other. **Low; product_defect true** (one of the two engines must change: Python `parse_int` / typed check, or `codec.rs` folding `-0` to the integer 0).
4. `diagnostic.source` (reference `.prm` path, native `null`) on every error envelope; unchanged; **product_defect false** (owner decision pending).
5. `E_HOST_IO` OS strings differ; unchanged; low; product_defect false.
6. `E_LOCK_MISMATCH` vs `E_LOCK_ENTRY` for a wrong-program lockfile; unchanged; low; product_defect false pending the owner.
7. Machine not quiet during the published run (2.1–5.7 recorded there) and mine (2.7–5.2); environmental; product_defect false.
8. The compute geometric mean 13.396x is above the unratified 1.25x: **not a product defect** (owner: "Keep 1.25x, report FAIL honestly").
9. My own fixture errors, kept: `build_probe_files.py` first wrote the probe programs without a `module` header (`E_TOKEN`; `logs/build_probe_files-attempt1-no-module-header.log`);
   `boundary_probe.py` first crashed on three expected values stored as bare integers (`logs/boundary_probe-attempt1-int-expected.log`); fifteen
   expectation rows used the malformed-JSON message for valid-JSON-wrong-shape inputs. None is a product finding.

## Limits

- The repair-3 retained binaries under `/private/tmp/boundary_r1_repair_3/` are gone with the 2026-10-28 reboot, so the measured binaries could not
  be re-hashed; the published hashes are checked against the receipts' claims and against what the tree builds now, and the run's internal
  consistency is checked (183/183), not its binaries' bytes.
- I did not re-time any case. The r2 validator's re-measurement reproduced the published ratios on repair 2's binaries; this round's identity
  finding makes any timing of HEAD's binaries a new measurement, which is the implementation lane's job (`run.py --publish`).
- Host-JSON shapes were judged for engine agreement and against my own expected outcomes; `bigint-400` and `bigint-5000` had no predicted outcome
  (agreement only). Interpreters 3.12–3.14 are not on this machine.
- `diagnostic.source`, `E_HOST_IO` strings and the lock-code difference were observed, not judged against a specification; none is part of the
  owner's 16 MiB decision.
- The stall/kill probe shows nothing minted while the input is still arriving; it does not test interruption after the store is open.
- Disk fell to 826 MiB free at 10:17 (other validators' scratch too). To get back above the 1 GiB rule I removed **my own** two fresh Cargo
  targets (531 MB + 89 MB) after copying and hashing every binary they produced into `/private/tmp/boundary_revalidation_r3/bin/`
  (`logs/retained-binaries.sha256`); the shared target was not touched. Scratch left: 326 MB (probe files incl. six 16 MiB inputs, binaries, lockfiles).
- `VAL-E-LIVE`, `VAL-X-EVAL` excluded by the owner; full test suite not run (integrator). Other round-3 validators ran concurrently (load 2.7–5.2).

## Files in this directory

- `report.md` (this)
- `probes/identity_check.py` (new), `probes/build_probe_files.py` (new), `probes/boundary_probe.py` (new), `probes/adversarial_probe.py` (new),
  `probes/recompute_stats.py` (r2's script, only the docstring line changed; `diff` shown in the session)
- `logs/compile-fresh-target.log`, `logs/baseline-build.log`, `logs/identity-check.json`, `logs/retained-binaries.sha256`, `logs/mtimes.log`,
  `logs/recompute_stats.log`, `logs/protocol-clauses.log`, `logs/build_probe_files.log`, `logs/build_probe_files-attempt1-no-module-header.log`
  (failed attempt, kept), `logs/boundary_probe.jsonl`, `logs/boundary_probe.log`, `logs/boundary_probe-attempt1-int-expected.log` (failed attempt,
  kept), `logs/key-shapes-table.md`, `logs/adversarial_probe.jsonl`, `logs/adversarial_probe.log`, `logs/unittest-lane-tests.log`, `logs/load-samples.txt`

## Shared record snippets

### For `language/VALIDATION.md`

```
## 2026-10-29 — Revalidation of the 16 MiB host input boundary and VAL-C-BENCH after repair 3 (boundary_revalidation_r3, Claude)

Report: `validation/boundary_revalidation_r3/report.md`. Verdicts: owner's 16 MiB boundary **PASS** (both engines through the real CLIs
on files built by the validator: exactly 16 777 216 bytes complete, 16 777 217 bytes `E_LIMIT "Host input file exceeds 16 MiB"`, `/dev/zero`
`E_LIMIT`, symlink loop and two-link cycle `E_HOST_IO` without traceback, invalid UTF-8 at 9 B and at 16 MiB `E_ENCODING`; identical
code/message/value/exit on native, 3.11.17 and 3.15.2; FIFO 16 MiB + 1 refused and 16 MiB completes; no store during a stalled durable read
or after SIGTERM; 8 concurrent runs; malformed inputs leave no store; `test_input_boundary` 8/8 on both interpreters). VAL-C-BENCH **FAIL**
(gate 13.40x [13.29, 13.51] vs the unratified 1.25x as the owner directed; the published run is complete, 183/183 recomputation checks,
baselines rebuild identically; but the committed `benchmarks/report.*` pins Primordial binaries and runtime sources the committed tree does
not build — fourth occurrence, `cli.rs`/`durable.rs` 11:49:58 of durable_policy repair 3 after the 11:34 publish; rerun + republish needed).

| Check | Observed |
|---|---|
| 16 MiB−1 / 16 MiB / 16 MiB+1, `/dev/zero`, symlink loop, invalid UTF-8 × 3 engines | `complete` 16777207 / `complete` 16777208 / `E_LIMIT`; `E_LIMIT`; `E_HOST_IO`; `E_ENCODING`; same code/message/value/exit; no store on refusal; `E_LOCK_REQUIRED` without a lock |
| Host-JSON strictness, 63 shapes × 3 engines | agree 61/63 (every shape repair 3 named agrees; 2048 containers parsed, 2049 refused, on 3.11 too); **new lows**: 400-digit integer native `E_INPUT` vs reference `E_INPUT_TYPE`; `{"n":-0}` for I64 reference `complete` 0 vs native `E_INPUT_TYPE` |
| 16 MiB bracket floods | `E_INPUT` on all three; reference walk 1.15–1.41 s (bounded, disclosed) |
| Lane tests | `test_input_boundary` 8/8 on 3.11.17 and 3.15.2; `test_benchmarks` 29/29 both |
| Published report | = evidence run (`4c82bcca…`/`7a1b8ac8…`); 30/30 valid; 183/183 checks; inputs 30/30 = manifest = disk; gate FAIL stated; lockfile sentence names both engines |
| Identities at HEAD | baselines identical 11/11; IR/closure/generated 12/12; Primordial binaries `bcc18599…`/`aa6cb211…`/`e43c9de2…`/`1611a438…`, runtime sources `d9778146…` ≠ pinned `42e7cc52…`/…/`5f04b06c…` (8/39 unequal) |
```

### For `BUGS_AND_ITERATIONS.md`

```
- boundary_revalidation_r3: 16 MiB boundary PASS in both engines (exact/+1//dev/zero/symlink loop/invalid UTF-8/FIFO/stall+SIGTERM/8 concurrent,
  3 engines, identical code/message/value/exit, no store on refusal; `test_input_boundary` 8/8 both). r2 defect 2 (lenient reference JSON)
  closed for every named shape; residual lows: 309–4300-digit integer `E_INPUT` (native) vs `E_INPUT_TYPE` (reference); `-0` for I64 accepted
  by the reference, refused by native. r2 defect 7 (lockfile sentence) closed. VAL-C-BENCH FAIL honestly (13.40x); published identities stale a
  **fourth** time: durable_policy repair 3 edited `cli.rs`/`durable.rs` at 11:49:58 after the 11:34 publish and the tree was committed without a
  rerun — `run.py --fresh-root-targets --publish` must be the last step before commit. Open by owner decision: `diagnostic.source`, `E_HOST_IO`
  strings, `E_LOCK_MISMATCH`/`E_LOCK_ENTRY`.
```

### For `ops/RESUME.md`

```
boundary_revalidation_r3 (2026-10-29): the committed `benchmarks/report.*` does not describe the committed tree (Primordial binaries and
runtime sources differ; baselines, IR and goldens current). Before any benchmark claim or the next commit touching `native_src`, rerun
`benchmarks/run.py --fresh-root-targets --publish benchmarks` as the very last step. Two low parity residuals in host-JSON numbers
(`bigint` 309–4300 digits, `-0`) await a decision on which engine moves.
```
