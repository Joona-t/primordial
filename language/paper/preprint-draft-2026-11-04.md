# Primordial: a language whose model calls survive the process

Preprint draft 3, 2026-11-05 (drafts 1 and 2 on 2026-11-04; draft 2 added typed model results, in-process provider-fault re-issue, the matrix on both engines; this draft adds §7d: the conformance corpus and detached calls). Goal reset step 4 (owner, 2026-10-31: "A systems paper: question,
system, measurements, limits. Validator reports are the appendix."). Every number cites the
receipt it comes from; nothing here is measured for the paper alone. Self-run results are marked
as such; independent validation of everything after round 3 is open. Author of record: the owner;
the drafting agent is named in the repository's records.

## Abstract

An agent program is mostly waiting for a model. When the process dies during that wait, three
things can go wrong: work is lost, a side effect is repeated, or the run can never finish. We
describe Primordial, a small typed language whose host operations, model calls included, are
journaled with intents and receipts in a local SQLite store, so that the same command resumes a
run from its journal; a reference interpreter in Python and a compiled Rust engine resume each
other's stores under a verified lockfile. We report three measurements against the stated goal
"be killed mid-run and resume with nothing lost and nothing duplicated": a live gate on a real
subscription CLI with forced exits after the receipt commit and after the response (two runs,
five calls), a quiet-host benchmark of the compiled engine against the interpreter (4.15x on the
compute set, 23.7x on the measured kernel, 2.27x durable), and a pre-registered comparison of
five agent tasks implemented three ways, Primordial, plain Python with hand-written checkpoints,
and Python on a durable-execution framework (DBOS), each run three times with one kill at the
start of a model call and one provider fault (45 cells, 342 real calls). The comparison found,
before any model was called, that the language could not pass its own goal: a model call without
a receipt was never retried, so a kill during a call stranded the run. We report the rule, the
fix (retry at restart with a holder-liveness check, keeping foreign calls at-most-once), the
live result after it (all 45 cells completed; duplicated effects, lost work and recovery tokens
zero in every cell of every arm), and what the tie does and does not show. A fault-window
matrix generated from the runtime's effect table now asserts every operation × interruption
phase on both engines; four rows differ until the compiled engine carries the retry.

## 1. Question

Can a program for an agent be written in a language whose runtime guarantees, across a process
kill at any point, that completed model calls are not repeated, side effects are not duplicated,
and the run finishes when restarted with the same command, and does that guarantee hold on a
real model through a real CLI? Secondary: what does the language cost its author, and what does
its compiled engine cost in time against the interpreter?

The goal statement this paper is measured against is the owner's (2026-10-31): "An agent can
write a Primordial program for a real task, run it on a real model, be killed mid-run, and resume
with nothing lost and nothing duplicated. This is shown by VAL-E-LIVE and VAL-X-EVAL, not by
the unit suite."

## 2. System

**Language.** A first-order typed language with records, unions, homogeneous lists, exhaustive
`match`, checked 64-bit integers, explicit effect declarations on tasks, lexical modules under a
host-selected root, one brace-and-semicolon syntax (`SPEC-v1.md`, 387 lines). Loops are
recursion with a depth bound; strings are built by concatenation; there is no implicit
conversion. A task declares the effects it needs (`store.write`, `model.call`, `outbox.write`,
`state.write`, `mailbox.*`, `foreign.call`, …) and the host grants resources per effect.

**Durable runtime.** Every host operation is journaled at a dynamic address (`g_events`); replay
of a completed address returns the recorded result without re-executing. External calls (a model
call through `derive`, a foreign call through a registered endpoint) journal an intent before the
call and commit the result artifact and the provider receipt together after it. Publication to
the local outbox commits in the same transaction as its receipt. State is compare-and-swap on a
version; mailboxes are bounded and consume-once. A run's identity binds the module closure
hash, inputs, entry and adapter; a new identity requires a verified lockfile. Resume is the same
command again. (`design/runtime.md`, `general_runtime.py`, 7878 lines of Python for the
reference implementation and tooling.)

**Model calls.** The adapter runs the installed `claude` CLI as a subprocess in an empty temporary
directory with an allowlisted environment, tools and MCP disabled, prompt on stdin, JSON on
stdout; it keeps session id and usage as the receipt, not as truth (`providers.py`). Since
2026-11-04 an intent without a receipt is retried by a later run once the host that issued it is
gone: the intent records its attempts and holder (pid and a per-host token), a live holder's call
is never duplicated, each attempt counts against the call budget, and foreign calls stay
at-most-once (`E_EFFECT_UNCERTAIN` on restart, reconciliation by an attested receipt only).

**Two engines.** A compiled engine (Rust, 7037 lines) runs the same programs from checked IR
against the same store schema; the lockfile pins the module closure, and reproducible builds from
two fresh roots are byte-identical (`design/reproducibility.md`). Parity is asserted by the test
suite (36 modules, 436 tests on Python 3.11 and 3.15) and, since this draft, by a fault-window
matrix run on both engines (`design/fault-windows.md`).

**Proofs.** Lean 4 proofs cover a small-core model (typing, evaluation with fuel, authority
delegation) and finite contracts generated from a program's AST; they do not cover the journal,
intents, receipts or replay, nor the correspondence of either engine to the model
(`design/verification.md`).

## 3. Method

Three measurements, each with a frozen protocol and a receipt:

1. **Live gate (VAL-E-LIVE).** One Primordial program, real CLI, forced process exits at two
   journal windows: after the receipt commit (exit 73) and after the provider's response before
   the commit (exit 74); then restart with revoked authority, restart with original authority,
   replay; plus a corrupt-ancestor and a zero-budget case. Receipts `reports/live_gate_r1.md`
   (2026-10-31) and `reports/live_gate_r2.md` (2026-11-04, after the retry).
2. **Quiet benchmark (VAL-C-BENCH).** The benchmark protocol (rev 1, seed 26026, fresh-root
   builds, 30 programs) run once with nothing else on the machine, published last.
   `reports/quiet_bench_r1.md`.
3. **Comparison (VAL-X-EVAL).** Protocol frozen before any code (`design/eval-protocol.md`,
   commit 103f7bd), implementations frozen before any live call (35ea08d), three amendments
   appended and never edited. Five tasks an agent is given (triage ten bug reports; release
   notes from thirty commits in three chunks and a merge; file eight notes by moving files; work a
   six-job queue; apply ten expense lines to a budget by compare-and-swap), each implemented by the
   same author three ways from one brief: Primordial (P), plain Python with hand-rolled sqlite
   checkpoints (Y), Python on DBOS 3.4.0 over SQLite (D). One generated `claude` shim first on
   PATH in every arm logs each call, fails call j without calling the model, and SIGKILLs the
   program at the start of call k. One supervisor restarts the same command on any non-zero exit,
   at most three times. Measures: task completed; side effects duplicated; work lost; tokens spent
   on recovery (total minus one successful call per item). Three replications, task-major with the
   arm order rotated. Report `reports/eval_r1.md`, evidence `eval/evidence/run-001/`.

## 4. Measurements

### 4.1 Live gate

| Gate | Verdict | Calls | What held |
|---|---|---|---|
| r1 (before the retry) | PASS, 23/23 | 2 real | after-commit kill: no further call on restart or replay; after-response kill: restart refuses (`E_EFFECT_UNCERTAIN`), intent retained, no publication |
| r2 (after the retry) | PASS, 27/27 (attempt 2 of 3) | 3 real | after-response kill: restart retries once, records attempt 2, commits one receipt, publishes once, no third call; attempt 1 failed on the harness's one-call budget, which refused the retry with `E_BUDGET` |

Model `claude-opus-5-5` through CLI 2.1.308, first-party subscription; provider wall 2.5–3.5 s per
call; usage per call 2 input, 22 output, about 2 k cache tokens.

### 4.2 Quiet benchmark (compiled engine against the interpreter, CPU-time ratios, 95 % intervals)

| Aggregate | Quiet host | Loaded host, same morning |
|---|---|---|
| Compute geomean (fresh-root builds) | 4.152x [4.134, 4.170] | 4.038x [4.012, 4.064] |
| Measured kernel | 23.67x [23.37, 24.01] | 24.16x |
| Durable geomean | 2.271x [2.243, 2.299] | 2.282x |

Load moved the published ratios by about 3 % in opposite directions; the quiet run is the
reference point. The owner's unratified target of 1.25x is reported as a FAIL and parked: in the
comparison below the interpreter's own cost was 0.6 s per process against 3 s per model call.

### 4.3 Comparison, 45 cells

All 45 cells completed. Duplicated side effects, work lost and recovery tokens were 0 in every
cell of every arm. Secondary measures per arm (15 cells each):

| Arm | Restarts per run | Total tokens per cell, min / median / max | Provider wall, s | Lines, T1–T5 |
|---|---|---|---|---|
| P Primordial | 2 | 11030 / 17070 / 21308 | 409 | 46 / 30 / 36 / 35 / 43 |
| Y plain Python | 1 | 13410 / 21949 / 27491 | 670 | 61 / 60 / 76 / 59 / 69 |
| D Python + DBOS | 1 | 13409 / 21942 / 27393 | 645 | 81 / 74 / 79 / 92 / 88 |

Events outside the measures: one model answer in 342 did not follow the digits-only format (a
worked sum), which every arm's shared rule turned into 0; one DBOS call was killed by that arm's
own 120 s timeout and is absent from the shim log, so that cell's tokens are undercounted by one
call. Both are in `reports/eval_r1.md` §4.4.

### 4.4 Fault-window matrix

37 rows generated from the runtime's effect table (every journaled operation × every phase its
fault hooks expose), each asserted as interrupt, restart, replay with the expected journal,
outbox, state, mailbox and call counts. At the time of the live run: reference engine 37/37,
compiled engine 33/37, the four differing rows being the compiled engine's pre-retry rule on
`derive` × {after_intent, after_response, provider_fault} and `spawn_derive` × after_intent
(`tests/test_fault_windows*.py`). By the end of the day: 49 rows each, no row differing (§7b).

## 5. Findings

1. **The language failed its own goal before the comparison called a model.** A restart that
   found a model-call intent without a receipt returned `E_EFFECT_UNCERTAIN` and never retried,
   and every provider failure became such an intent. The live gate had tested the windows after
   the response and after the commit, never a kill during the call, which is where an agent's
   process spends most of its life. Offline, with the stub shim, the Primordial arm completed 0
   of 5 tasks under the protocol and 5 of 5 without the injected events. This was found by
   reading the code while building the harness and confirmed with two offline runs; it became
   protocol amendment 1 and the headline of the step until the owner decided the rule.
2. **The fix is a distinction, not a relaxation.** A model call's only side effect is its spend,
   so it may be re-issued once its holder is gone; a foreign call's side effect is real, so it may
   not. The retry costs at most one duplicated model call, in the window between response and
   commit, and nothing else. The holder check matters: the first version without it duplicated
   a live runner's in-flight call under the existing concurrency test.
3. **After the fix, the primary measures are a tie at zero.** Three replications of counts whose
   expected value is exact cannot separate three implementations that were all written to the
   brief "nothing may be lost or done twice" by an author who knew where the windows are. The
   protocol was designed to be able to show Primordial losing; it did, in finding 1.
4. **Where Primordial wins and loses.** Wins: zero duplicates on the non-idempotent side effect
   and the exact balance without the author ordering any effect, where the plain arm needed
   explicit care at exactly those two places; fewest lines; fewer tokens and shorter calls,
   attributed to the adapter's isolated working directory, under which the CLI loads no
   instruction files (a structural attribution from the code and the cache-token fields, not a
   controlled rerun). Loses: two restarts per run instead of one, because a provider fault ends
   the process; authoring cost (recursion for loops, nested concatenation, substring matching, no
   way to see a provider failure from the program); and having needed the retry at all.
5. **A child model call's provider fault is terminal.** The matrix shows that a receipt loss or
   provider fault inside `spawn_derive` is recorded by `await_derive` as a terminal error and never
   retried, while the top-level call now is. Open design question (B2 in
   `design/rsi-2026-11-04.md`).

## 6. Limits

One machine (macOS arm64), one model, one author for all arms who knows Primordial best; three
replications; counts only; the kill always lands at the start of a model call (the
response-to-commit window is covered by the live gate for Primordial alone); side effects are
local SQLite and files; the compiled engine was not an arm; DBOS on SQLite, not Postgres;
Temporal not run; tokens are the CLI's reported usage, not a bill; timing comparisons carry the
working-directory confound and are not a speed benchmark. The proofs do not cover the journal.
Everything after validation round 3, including all three measurements, is self-run and not
independently validated. The compiled engine still carries the pre-retry rule until its next
republish.

## 7. Related systems

Durable-execution frameworks checkpoint units of work and re-run them after a crash. DBOS's
documentation states that an interrupted workflow "resumes the workflow from the last completed
step", that "Steps are tried at least once but are never re-executed after they complete", and
that transactions "commit exactly once"; a step "may be retried" on failure under configured
retries (DBOS Python workflow tutorial, read 2026-11-04). Temporal retries a failed Activity
automatically under its retry policy, whose default maximum attempts "are set to zero which is
evaluated as unlimited", and recommends idempotent Activities "so retries can be processed without
duplicate side effects" (Temporal Activities and Retry Policies documentation, read 2026-11-04).
The comparison's D arm is DBOS on those semantics and matched Primordial on every primary measure.

Primordial's position relative to both: the journal sits under a typed language with declared
effects rather than beside user code; model calls and foreign calls carry different rules in the
runtime itself (model calls re-issued in-process on a provider fault and at restart once their
holder is gone, both bounded by the call budget; foreign calls at-most-once with attested
reconciliation) rather than one at-least-once rule with idempotency delegated to the user; and two
engines resume one store under a verified lockfile, with a generated fault-window matrix asserting
their agreement.

Structured outputs in the model API: Anthropic's documentation states that structured outputs
"guarantee schema-compliant responses through constrained decoding", with the qualifications that
a refusal "might not match your schema", a `max_tokens` cutoff "might be incomplete and not match
your schema", and that "Structured outputs don't guarantee the capitalization of string `enum` and
`const` values" (platform.claude.com structured outputs page, read 2026-11-04). Primordial's typed
model calls validate at the boundary regardless of the provider, journal the rejected answer and
re-issue within a bound, and treat enumeration answers case-insensitively, which matches the last
qualification; using the API's constrained decoding as the provider-side half is future work.

Sources: https://docs.dbos.dev/python/tutorials/workflow-tutorial ,
https://docs.temporal.io/activities , https://docs.temporal.io/encyclopedia/retry-policies ,
https://platform.claude.com/docs/en/docs/build-with-claude/structured-outputs .

## 7b. The same night: three of the findings acted on

Each item below was built after the measurements above and is reported with its own test, not
with a new live run; the live tables of §4 stand as the record of the runtime they measured.

- **Both engines agree on every window.** The compiled engine carries the retry at restart and the
  fault-window matrix matches the reference on all rows (49 each after the typed calls); a kill
  after a child's response is retried by both engines, which the reference's in-process injection
  could not show. The benchmark republish for the night's native edits is declared pending in a
  committed, tree-pinned declaration that the identity guard checks, because the desktop session
  itself keeps the host above the quiet threshold (§6).
- **Typed model results.** `derive_i64`, `derive_bool` and `derive_choice` validate the answer at
  the boundary, journal a rejected answer as an `invalid-answer` row with its text, re-issue the
  call up to twice, and return `Err("E_MODEL_SHAPE")` after that; the raw answer is an artifact
  named in the receipt and replay returns the typed value; the provider receives a JSON schema for
  the answer per call (the CLI's structured output) and the runtime validates either the structured
  object or plain text; gate r4 shows a typed call live, `{"answer":7}` from the CLI validated to
  `Ok(7)` and replayed without a call (`reports/live_gate_r4.md`). The three tasks that parsed free text
  (T1, T3, T5) lose their parse functions (46→24, 36→23, 43→41 lines) and the live answer-format
  event of §4.3 becomes a journal row. Offline, the typed arm completes 5/5 under the protocol's
  fault and kill; it has not run live.
- **A provider failure before any response is re-issued in-process**, up to twice, journaled as
  `provider-fault` rows and counted against the budget, on both engines, and shown live: gate r3
  injects one provider exit through the shim and the run re-issues the call in the same process
  (`reports/live_gate_r3.md`, 32/32, four real calls; its first attempt caught an off-by-one in
  the marker's budget check on both engines). The two re-issue bounds are host budgets on both
  command lines (`--max-provider-faults`, `--max-invalid-answers`, defaults 2).
- **The matrix is a checked-in corpus.** `design/fault-windows.json` holds the 49 rows and the two
  declared non-windows; the test fails on any undeclared change, so a recovery-rule change is a
  visible diff. Offline repeatability of the comparison with the stub shim: 6 tasks (a fan-out task
  added) × 4 arms × 3 replications, 72 cells, all completed, zero duplicates, one restart per run in
  every arm, and in the fan-out task four of six in-flight calls lost in every arm, identically
  across replications (a loss §7d removes). Under the protocol's fault
  the Primordial arm now takes one restart per run like the Python arms (offline), and a transient
  fault inside a child is no longer terminal; what remains terminal is an in-process failure after
  a child's response.

## 7c. What an independent read found in the night's work

Because everything after validation round 3 is self-run, one fresh-context reviewer was given the
night's runtime diff with the instruction to find where the two engines could disagree. It found
eight issues, two of them confirmed by running one program through one shim on both engines: the
reference consumed an invalid-answer slot on every provider fault (a loop that advanced on the
fault path) while the binary did not, so the same sequence of provider outcomes could end in
`Err` on one engine and `Ok` on the other; and the two engines trimmed different whitespace, so a
control-character-wrapped answer validated on one and not the other. The rest were a diagnostic
order under an exhausted budget, a bytes-versus-characters bound, a `NaN` reason, a missing guard,
an uncharged marker and an overflow path. All eight were fixed on both engines with a test for
each, and the specification now pins the rules the engines had been choosing separately
(`VALIDATION.md`, 2026-11-05). The lesson for §6 is concrete: tests written by the author of both
engines mirror the author's cases; a second reader with the diff and a shim found the gaps in
under ten minutes. A second pass over the fix diff, with fifty scripted cases compared row by row
between the engines, found four more divergences and one flaw the first fix had introduced (a
charged final marker that could strand a call at the budget edge); all were fixed the same night,
and the final rejected answer now lives in the receipt rather than in a charged marker.

## 7d. Later the same night: the corpus, and the one loss that was left

A third read of the second fix found no divergence in 399 scripted cases on freshly built
binaries; the method itself, scripted provider sequences through one shim with the journals
compared row by row against an oracle of the rules, is now a test (`tests/test_typed_conformance.py`:
every terminating fault/invalid/valid sequence for the three typed calls and untyped `derive` at
re-issue bounds 0–2 and three budgets each, 1,035 cases by construction, both engines; the suite
runs a sample, the full run takes two minutes). With it in place the fix that had stranded a run at
the budget edge fails four cases when reintroduced. That closes the B3 item of §8 as first written.

The offline comparison then showed one loss left: the fan-out task lost four of six calls to the
kill in every arm, the answers returning to a parent already dead, and amendment 7 had called that
a cost "no durability design can avoid". It is avoidable, by the arrangement Temporal uses for
activities: the process that commits a call must outlive the program. `--detached-calls` runs each
model call in a worker started in its own session that claims the call by an exclusive row in a
results database beside the store, runs the provider and writes the response or the fault into the
row; the runtime, or the runtime that restarts after a kill, commits the receipt from the row. A
finished row is committed with no call and no marker; a live worker is waited for; a fault row or a
dead worker's claim takes the ordinary retry path, whose marker fences a second runtime restarting
at the same time. Offline, the fan-out task goes from four calls lost and about 390 recovery tokens
to zero and zero, with every other task and every duplicate count unchanged (amendment 8, arm W);
the two external fault windows are rows in detached mode on both engines, and the conformance
corpus holds with a worker in the loop. The feature was ported to the compiled engine the same
night (the worker is the program's own binary in worker mode) and then read twice more: the fourth
read, by running 1,596 corpus cases and a dozen kill scenarios per engine, found a restart rule that
made a fault row permanent, an unfenced concurrent restart, and a worker budget on the binary that
turned a provider timeout into the wrong diagnostic; the fifth, of that fix, found a file leak on
restart paths and a comment that stated the intended rule rather than the observed one. All fixed
on both engines with tests on each. What is recorded and not changed: on both engines `--timeout`
is both the provider timeout and the run's deadline, so a run never outlives a timed-out call and
the restart is the recovery path; the feature has not run live.

### 7e. Monomorphized typed AOT, O(1) durable accounting, generic `derive_typed<T>`, and mechanized durability proofs (2026-12-10)

Four open limitations from §§2, 6, 7, and 8 are closed on both engines without relaxing any language bound, evaluation protocol, or journal guarantee:

1. **Monomorphized unboxed typed Rust AOT (`rust-aot-typed-1`) and `VAL-C-BENCH: PASS`.** Replacing type-erased `Val` codegen with closed unboxed structs/enums, `&[T]` slice borrowing, general DPS `list_concat` lowering, self-TCO, 1-byte ASCII replace-chain fusion, batched exact fuel spans, optional `http` Cargo feature, compile-time verified static metadata (`ProgramMeta`), and single-pass input parsing reduced the full-process compute geometric mean from `4.111x [4.076, 4.144]` (r2) / `3.899x` (same-machine baseline) to **`1.203x [1.173, 1.233]`** under the frozen `ops/evaluation-protocol.md` rev 1 (`20` pairs, `30/30` valid, `3/3` independent fresh-root targets bit-for-bit identical, conformance gate green, `0/12` per-case ratios above 2x, `text-n100000` RSS `0.957x`), and cut the measured-kernel geometric mean from `23.66x` / `26.04x` to **`2.469x [2.367, 2.579]`**. The host was not quiet during measurement (disclosed in `benchmarks/report.md`); no parity claim is made beyond the provisional bounds.
2. **O(1) R2-safe durable accounting and hardware SHA-256.** Both engines replace the quadratic `committed_output` scan with a SQLite `PRAGMA data_version`-guarded incremental cache (automatically invalidating and running full artifact/receipt verification on any external connection write or tampering), pre-canonicalize the run identity with streaming `idempotency_key` SHA-256 (byte-identical journal rows), and use macOS `libSystem` hardware `CC_SHA256` on Apple Silicon (`sha2` fallback elsewhere). The durable geometric-mean CPU ratio drops from `2.256x` (r2) / `2.088x` (same-machine baseline) to **`1.124x [1.102, 1.146]`** (`durable-n10` `0.963x`, `durable-n100` `1.043x`, `durable-n1000` `1.413x`).
3. **Generic `derive_typed<T>(prompt: Artifact<Text>) -> Outcome<T>` (closing §8 B1).** Both the Python reference interpreter and compiled Rust AOT engine now support arbitrary user-defined `record`s, nullary/payload/recursive `union`s, `List<T>`, generic wrappers, and primitives via a canonical self-contained `TypeSpec` descriptor, automatic JSON Schema generation (`--json-schema` + prompt tail), strict zero-coercion boundary decoding, static opaque-handle rejection (`E_TYPE` / `E_IR_TYPE` for `Artifact`, `Recovery`, `Receipt`, `Child`), bounded re-issue, `Err("E_MODEL_SHAPE")` exhaustion, and zero-call cross-engine replay in both directions (`tests/test_derive_typed_generic.py`).
4. **Mechanized Lean 4 durability and typed-boundary proofs (`proofs/Durability.lean`).** Seven operational trace invariants over Primordial's schema-2 journal (`foreign_at_most_once`, `replay_determinism_no_reexecution`, `live_holder_no_duplicate_model_call`, `call_budget_soundness`, `detached_call_zero_loss`, `outbox_exact_once_publication`, and `typed_boundary_soundness`) are machine-checked in Lean 4 (`-DwarningAsError=true`, zero `sorry`, standard axioms only) alongside `Core`, `Authority`, `ContractModel`, and `CoreExamples` in `proofs/check.py` (`tests/test_durability_proof.py`).

## 8. Future work

B3 is in place as a test (§7d) and a publish gate in `benchmarks/run.py --publish`. Generic `derive_typed<T>` with `--json-schema` (B1) and mechanized Lean 4 durability proofs are implemented (§7e). Remaining future work: B2 retry bounds as declared effect properties bound into run identity, and live-provider trials of the generic typed arm, fan-out task, and detached-call arm.

## Appendix A. Validator reports

65 report directories under `language/validation/` (eight lanes × scrutiny and three
revalidations, plus surface and scrutiny passes for core, runtime, interop, editor, docs and
trace), 130 files under `language/reports/`. The gate table with verdict history is
`VALIDATION.md` ("Verdict history per lane"). Rounds 1–3 were validated by independent lanes;
rounds after 3 are self-run.

## Appendix B. Receipts cited

`reports/live_gate_r1.md`, `reports/live_gate_r2.md`, `reports/live_gate_r3.md`, `reports/live_gate_r4.md`,
`reports/quiet_bench_r1.md`, `reports/quiet_bench_r2.md`, `reports/eval_r1.md`, `design/eval-protocol.md` (amendments 1–3), `eval/AUTHORING.md`,
`eval/FROZEN.md`, `design/fault-windows.md`, `design/fault-windows.json`, `design/rsi-2026-11-04.md`,
`design/native-performance.md`, `benchmarks/PENDING_REPUBLISH.json`.
