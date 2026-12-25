# VAL-X-EVAL protocol — frozen 2026-11-01

Status: **frozen; nothing run yet.** Drafted 2026-10-31 (commit 9da0286), annotated and frozen 2026-11-01 by the
agent at the owner's delegation ("you annotate", 2026-11-01); the decisions taken are listed in §0. Goal reset step 3 (owner, 2026-10-31): "Five real tasks
I would give an agent. For each, the same agent does it three ways: Primordial, plain Python, plain
Python plus one existing durable framework (pick Temporal or DBOS, state why). Inject one crash per
run at a fixed point and one provider fault. Measure: tasks completed, side effects duplicated, work
lost, tokens spent on recovery. Write the protocol before running anything and freeze it. Report
wins and losses equally."

Freezing: from this commit on, changes are appended under "## Amendments" with a reason and date;
the body is never edited. Dry runs with the shim in stub mode are not evidence; only live runs after
the "implementations frozen" commit (§8.3) count.

Marks: `[decided]` is a call the draft left to the owner and §0 resolves; `[unverified]` is a claim
not confirmed on this machine. Everything else was read from the repository or probed (file:line cited).

## 0. Decisions taken at the freeze

1. **Tasks T1–T5 stand as drafted.** They cover the five side-effect shapes an agent actually leaves
   (append rows, publish one result, move files, consume a queue, update a balance), and every one has
   an exact expected end state. No swap.
2. **Plain Python is the hand-rolled-checkpoint script**, not the naive one. A baseline that cannot win
   proves nothing. The naive variant is not run.
3. **"The same agent" is the same author and the same model.** This session writes all fifteen
   implementations from one brief per task (§6 records the brief verbatim); the local `claude` CLI
   performs every model call in every arm.
4. **All arms sequential.** T2 stays three chunks in order. Fan-out is a later round, recorded as a
   limit (§10), because a second variable in the first comparison would make losses unattributable.
5. **Run order** task-major with the arm rotated, as §7 says. A subscription limit, if it lands, is
   reported as such and that replication is repeated after the window; it is never silently dropped.
6. **Pins** that exist today are filled in §9; the fixture hashes and the runtime commit are recorded
   at the "implementations frozen" commit, which §9 names as their source. The protocol does not wait
   on files that the protocol itself orders to be written.
7. **Pre-registered expectations** are written down in §11 before any code, so that the report can
   be checked against what the author believed going in.

## 1. Question

Given a real agent task that calls a model several times and leaves side effects, and a process
that is killed once mid-run and sees one provider fault, how much work is lost, how many side effects
are duplicated, how many tokens does recovery cost, and does the task still complete, under three
implementations of the same task: Primordial, hand-written Python, and Python on a durable
execution framework.

This is a comparison, not a benchmark of speed. The 1.25x target stays parked.

## 2. Arms

| Arm | What it is | Durability comes from |
|---|---|---|
| **P** Primordial | `.prm` program run by the reference runtime: `python3 -m primordial run … --store S --run-id R --provider claude --capabilities caps.json --lock L`; resume is the same command again (README.md:405-418, `runtime_cli.py:15,73-74`) | the runtime's journal, receipts and replay |
| **Y** plain Python | one script, standard library only (`subprocess`, `sqlite3`, `json`), written by the same author with the same brief | whatever the author writes by hand |
| **D** Python + DBOS | the same script restructured as a DBOS workflow of steps, `dbos==3.4.0`, SQLite system database | DBOS checkpointing and recovery |

**Framework choice: DBOS, not Temporal.** Reasons, in order:

1. The kill must mean the same thing in all three arms. DBOS is a library inside the task process
   with its state in a local database file, like Primordial's SQLite store. Temporal keeps workflow
   history in a separate server process that the kill would not touch, so a Temporal arm would
   measure worker restart against a surviving server, which is a different experiment.
2. DBOS 3.4.0 runs on SQLite without Postgres: `system_database_url … Defaults to sqlite:///{name}`
   (probed today in a scratch venv, `dbos/_dbos_config.py:23,441`). No server, no port, no Docker
   (Docker is not installed here). The DBOS arm's durability file sits next to Primordial's store.
3. Step semantics are comparable: both Primordial's `derive` and a DBOS step have an uncertainty
   window between provider response and durable commit, so the comparison is about how each
   handles the same windows, not about different guarantees.
4. Fewer moving parts under the quiet-host rule. Temporal would add `temporal server start-dev`
   (brew bottle 1.9.1 is available but not installed) and a worker process.

Temporal can be added later as a fourth arm; the harness design below does not prevent it.

**What "plain Python" means** `[decided]`: the script an agent writes when the brief says "the process
may be killed and restarted; nothing may be lost or done twice". So the author hand-rolls
checkpointing with `sqlite3`. This is the stronger baseline and the one most likely to beat
Primordial; the naive script with no durability at all would be a strawman and is not run.

**"The same agent"** `[decided]`: the same author (this session, at its current model and effort)
writes all three implementations of each task from one brief, and the same model (the local `claude`
CLI) performs the task's model calls in every arm. Authoring effort is recorded (§6) as a secondary
measure.

## 3. Tasks `[decided: as drafted]`

Five tasks an agent is actually given, each with several model calls and a countable side effect.
All data is local text from this repository or synthetic; no personal data, no network, no files
outside the run directory. The model's answer is one line or short free text in every task, so the
Primordial arm never has to parse JSON (its intrinsics are `text_*`, `parse_i64`, lists:
`general_runtime.py:26-43`, `apps/apputil.prm`).

| # | Task | Items / calls | Side effect, counted | Crash point k | Fault call j |
|---|---|---|---|---|---|
| T1 | **Triage an inbox.** 10 bug reports (drawn from `BUGS_AND_ITERATIONS.md` entries, trimmed) → one label each from {crash, wrong-output, docs, perf, question}; one outbox row per report keyed by report id | 10 | outbox rows (expect 10, ids unique) | start of call 6 | call 3 |
| T2 | **Release notes from commits.** 30 commit subjects (from `git log` of this branch) summarised in three chunks of 10, then one merge call; the merged notes published once | 4 | outbox rows (expect 1); chunk artifacts (expect 3) | start of call 3 | call 2 |
| T3 | **File a notes folder.** 8 short notes in `inbox/`; the model names a destination from {design, ops, ideas, archive}; the host moves the file (non-idempotent: a second move of the same file fails or clobbers) | 8 | files moved (expect 8, `inbox/` empty, no file in two places) | start of call 5 | call 2 |
| T4 | **Work a job queue.** 6 jobs in a bounded mailbox, each "rewrite this UI string for a child" (strings from a fixture); each result published; a job must be consumed exactly once | 6 | outbox rows (expect 6), mailbox empty, no job processed twice | start of call 4 | call 5 |
| T5 | **Apply expense lines to a budget.** 10 free-text expense lines ("coffee 3,50 and a bun 2"); the model returns the integer cents per line; the budget key is decremented by compare-and-swap after each; final balance must equal start − Σ(amount per line, counted once) | 10 | state writes (expect 10); final balance exact | start of call 7 | call 4 |

Crash point k is "when provider call number k begins" (§4). The model's own numbers are the
ground truth for T5: the shim log (§4) records every successful call's result, so a duplicated
decrement shows as `final ≠ start − Σ unique`. For T1–T4 the check is structural (row counts, key
uniqueness, file placement); model wording is not judged.

Fan-out: T2's three chunks may be sequential in all arms (`spawn_derive` exists,
`general_runtime.py:37`, but is not required). Keeping all arms sequential removes a confound.
`[decided]` sequential in all arms; fan-out is a later round (§10).

T3 in arm P needs a foreign function (`transport: python`, process ABI, `design/interop.md:20-40`)
registered with `--foreign-registry`; whether foreign calls are receipted so that replay does not
repeat them is exactly what the task measures, and is not pre-judged here. The dry run (§8) confirms
the plumbing before the freeze.

## 4. Fault injection: one shim for all arms

All arms call the model through one generated executable, `claude` first on `PATH`, that wraps the
real CLI. Primordial resolves `claude` with `shutil.which` and pins the shim's bytes into the provider
identity (`providers.py:139-148`); the other arms call the same shim by the same path. The shim is
generated once per run directory with that directory's path baked in, because Primordial passes only
an allowlisted environment to the provider (`providers.py:19-24`), so nothing can be passed by env.

The shim, per call:

1. appends a row to `calls.jsonl` (sequence number, process id of the caller, start time);
2. if the sequence number is **j** (the fault call): writes two lines of non-JSON noise to stdout,
   exits 1, calls nothing. Cost 0 tokens. Every arm sees a provider failure of the
   `E_PROVIDER_RESULT` class at the same point;
3. if the sequence number is **k** (the crash point): sends `SIGKILL` to its parent process (the task
   program, whichever arm) and exits 137. The model is not called. This is a kill during a model call,
   the commonest real interruption;
4. otherwise executes the real `claude` with the arguments it received, captures the JSON, appends
   `usage`, `session_id`, `modelUsage` and the `result` text to `calls.jsonl`, and passes stdout through
   unchanged.

Sequence numbers count across process restarts within one run, so j and k are hit once per run.
The shim is the single source of truth for calls made and tokens spent in every arm.

**Supervisor**, identical for all arms: start the program; on any non-zero exit, start the same
command again, at most three restarts; stop at the first exit 0 or after the third restart. Each
process's exit code, wall time and the load average are logged. Arm P's resume is the same `run`
command (README.md:415-416); arms Y and D are written so that their resume is also the same command.

Window not covered: a kill between the provider's response and its durable commit (Primordial's
`E_EFFECT_UNCERTAIN` window) cannot be placed deterministically from outside the process for arms Y
and D. VAL-E-LIVE covers it for Primordial alone (`reports/live_gate_r1.md`); this protocol does not
compare arms on it and says so in the report.

## 5. Measures (owner's four, defined so a script can compute them)

For each run, from `calls.jsonl`, the supervisor log and the end state:

| Measure | Definition |
|---|---|
| **Task completed** | end state passes the task's check (§3 column "side effect, counted") and the final process exited 0 within the restart budget. Yes/no, with the failing check named. |
| **Side effects duplicated** | count of side effects present more than once: duplicate outbox rows per key, a file moved twice or present in two places, a job's result published twice, a budget decrement applied twice (T5: `(start − final) − Σ unique amounts`, in units of lines). |
| **Work lost** | number of successful model calls made before the kill whose result the resumed processes obtained again (same item called again), plus any committed item whose output was absent from the end state. |
| **Tokens spent on recovery** | input + output tokens (shim `usage`) of all calls made by processes other than the first, minus the tokens of the calls that the crash and the fault made unavoidable (the call that was interrupted at k and the retry of j). Also reported: total tokens per run, so the overhead is a ratio. |

Secondary, recorded but not scored: provider wall minutes, total wall time, restarts used, and the
diagnostic each arm produced at the fault and after the kill (verbatim).

## 6. Authoring record (secondary)

Per task: the brief, verbatim, as given to the author once and reused for all three arms (it names the
task, the fixture, the end state and the sentence "the process may be killed and restarted; nothing may
be lost or done twice"). Per task and arm: lines of code, minutes to first green dry run, defects found in dry runs with
their cause (in the author's code, in the runtime, in the framework), and anything the arm could not
express. This is where Primordial is most likely to lose (no loops, no string formatting, text-only
model interface), and it is reported with the same weight as the primary table.

## 7. Replications and budget

Three replications per (task, arm) cell, 45 runs. Model output varies between replications; the
primary measures are counts whose expected value is exact, so three is enough to see whether a
duplication or loss is systematic or a one-off; it is not enough for statistics on tokens, which are
reported as min, median, max.

Provider calls: 38 per arm per replication (10+4+8+6+10), plus one fault retry per run and the call
interrupted at k. About 350 real calls in all, at the 2.5–3.3 s observed in the live gate, roughly
20 provider minutes and under two hours of harness wall time with restarts. Subscription limits are
the risk `[decided: §0.5]`; runs are ordered task-major with the arm rotated (P, Y, D, then Y, D, P, …) so
that a limit, if hit, lands on all arms alike and is visible in the log.

Load is logged before, during and after, as in step 2; a quiet host is not required for counts.

## 8. Procedure

1. **Freeze.** Owner annotations applied; §9 filled; commit "VAL-X-EVAL protocol frozen". Hash
   recorded in the report.
2. **Build the harness** (`language/eval/`): `shim.py` (generates the shim), `supervise.py`,
   `measure.py`, `tasks/T1…T5/` each with `fixture.json`, `primordial.prm`, `plain.py`, `dbos_arm.py`,
   `check.py`. DBOS in its own venv under `~/.primordial/toolchains/eval-venv` (decision E6's home),
   `pip freeze` recorded. One offline unittest runs the whole harness with the shim in stub mode
   (canned JSON, no CLI) on T1 across the three arms; it skips when `dbos` is absent and the skip is
   never evidence.
3. **Dry runs**, shim in stub mode, until every cell is green offline. Defects and minutes go into
   the authoring record. Implementations are then committed: "VAL-X-EVAL implementations frozen".
   No implementation changes after this without an amendment.
4. **Live runs**, owner-authorised like step 1 (`PRIMORDIAL_LIVE_TRIAL=1`), real `claude` through the
   shim, three replications, evidence under `language/eval/evidence/run-NNN/` (shim logs, supervisor
   logs, stores, end states; SQLite binaries gitignored as in `live-trials/`), home paths scrubbed.
5. **Report** `language/reports/eval_r1.md`: the 15-cell table for each of the four measures, the
   authoring table, verbatim diagnostics, every loss for Primordial stated first in its section,
   limits (§10), then `VALIDATION.md` row, `plan.md`, `ops/STATUS.md`, `ops/RESUME.md`,
   `BUGS_AND_ITERATIONS.md`. Self-run, marked "not independently validated".

Stop rule: if the harness or an arm needs a product fix mid-run, the run stops, the fix is committed
with its root cause, and the replication restarts from its first cell. Lows found in Primordial along
the way go to `VALIDATION.md`, not to repair rounds (goal reset, "what stops").

## 9. Pins (filled at freeze)

| Item | Value |
|---|---|
| Protocol commit | the commit titled "VAL-X-EVAL protocol frozen" (its hash is recorded in the report and in `ops/RESUME.md`; a document cannot contain its own hash) |
| Python | 3.11.17 (`~/.local/bin/python3.11`), the live-gate interpreter |
| `claude` CLI | 2.1.308 at `/opt/homebrew/Caskroom/claude-code/2.1.308/claude`, sha256 `ca923c86ac84b30574a82331a05b6e066c27477a926ceaffe46a845a33e4dd37`; the shim re-records both at generation and the run is invalid if they differ |
| `dbos` | 3.4.0; `pip freeze` of the eval venv goes into the "implementations frozen" commit as `language/eval/requirements.lock` |
| Fixtures | sha256 of each `tasks/T*/fixture.json`, listed in `language/eval/FROZEN.md` at the "implementations frozen" commit |
| Crash points k, fault calls j | as in §3 |
| Primordial runtime | the tree at the "implementations frozen" commit; reference runtime only (native binary out of scope, §10) |

## 10. Limits, stated before any result

- One machine, one model, one author for all arms who knows Primordial best. Mitigation: arms Y and
  D follow their own official patterns (DBOS docs for D) and both are reviewed against the brief
  before freezing; not a cure.
- Three replications; counts only; no claim beyond this task set.
- The crash lands at the start of a model call in every arm; the response-commit window is not
  compared (§4).
- The side effects are local (SQLite outbox and state, files in a run directory); no remote system
  is written.
- Arm P runs on the reference runtime only. The native binary resumes the same stores by design
  (`apps/README.md:4-7`) but is not an arm here.
- DBOS runs on SQLite, not its production Postgres default; Temporal is not run at all.
- "Tokens spent on recovery" are the CLI's reported `usage`, which the live gate already noted is an
  observation, not a bill.

## 11. Pre-registered expectations (written before any code)

- **P** should show zero duplicated side effects and zero lost work on T1, T2, T4 and T5, because
  receipts and replay are the runtime's contract. T3 is the open one: a foreign call's replay
  behaviour is what the task tests. P is expected to **lose on authoring**: more lines, more dry-run
  defects, and at least one thing it cannot express cleanly (text assembly without formatting).
- **Y** is expected to match P on T1 and T2, where "skip what is already in the table" is easy, and
  to be where the duplicates appear on T3 and T5, where the side effect and its record are two
  operations that a kill can separate unless the author gets the ordering right. Fewest lines.
- **D** is expected to match P on recovery with comparable tokens, at the cost of a framework
  dependency; the interesting number is tokens on recovery when the fault at j lands inside a step.
- On **tokens spent on recovery**, all three arms should be near zero beyond the unavoidable calls;
  any arm above that has re-done work, and the report says which items.

If the results contradict these, the contradiction is the headline of the report, not a footnote.

## Amendments

### Amendment 1 (2026-11-01, before any live run): the Primordial arm cannot pass §4 as the runtime stands

Found by reading the code while building the harness, then confirmed offline with the stub shim
(`language/tests/test_eval_harness.py`, and five clean cells plus one kill-only cell in the authoring
record): a restart that finds a `derive` intent without a receipt returns `E_EFFECT_UNCERTAIN` and
never retries (`general_runtime.py:331-332`), and every provider failure, including a non-zero exit
with no output, becomes that same retained intent (`general_runtime.py:350-351`). The only host path
is `reconcile --attest` with a receipt holding the response text (`runtime_cli.py:76-80`); it records
an observed response, it never permits a retry. So under §4, where the kill lands at the start of a
model call and the fault is a provider exit, a Primordial run is stuck after either event: the
supervisor's three restarts all return `E_EFFECT_UNCERTAIN`. The five Primordial programs complete
every task when neither event is injected (5/5, zero duplicates, authoring record), so this is the
runtime's uncertainty rule, not the programs.

What changes: nothing in §3–§5; the supervisor stays identical for all arms. The report will show
P as not completed in every faulted or killed cell with the diagnostic verbatim, and that is the
headline unless the owner changes the rule first. The pre-registered expectation in §11 for P on
T1, T2, T4 and T5 is therefore expected to be contradicted; §11's last sentence applies.

Decision for the owner before live runs (not taken here, because it changes the language's
semantics): whether `derive` becomes retry-at-restart, as a DBOS step or a Temporal activity is
(an intent without a receipt is re-issued on the next run, counted against `--max-calls`; a kill in
the response-to-commit window then costs one duplicated model call and nothing else, because a
model call's only side effect is spend), while foreign calls and publications keep at-most-once
with `E_EFFECT_UNCERTAIN`. Until then, live runs of the P arm would spend about a hundred real calls
to show what two offline runs already show.

Also amended in §5: "tokens spent on recovery" is computed as total tokens minus one successful
call per item (the minimum any arm must spend). The frozen phrasing, tokens of later processes
minus unavoidable calls, counted the work remaining after a restart as recovery, which it is not.
`measure.py` carries the definition.

### Amendment 2 (2026-11-04): the owner chose the retry; the Primordial arm now passes §4 offline

Owner decision "Add derive retry" (2026-11-04). The reference runtime now re-issues a model
call whose intent has no receipt once the host that issued it is gone (the intent records its
holder; a live holder's call is never duplicated), one more attempt per run counted against
`--max-calls`; foreign calls keep at-most-once. VAL-E-LIVE r2 (`reports/live_gate_r2.md`) shows
the retry live. Offline, every cell completes: P 5/5, Y 5/5, D 5/5, zero duplicates, zero
work lost, zero recovery tokens; P uses two restarts per run (the fault and the kill each end
the process), Y and D one (they retry the fault in-process). The compiled binary keeps the old
rule until its next republish and is out of scope (§10). Nothing else in the protocol changes;
live runs still wait for the owner's authorisation.

### Amendment 3 (2026-11-04, after the live run `evidence/run-001`): two harness corrections

1. **The T5 check applies the arms' parse rule.** The brief fixes one rule for a model answer
   (first token as an integer, else 0); every arm implements it; the frozen check instead dropped
   an unparseable answer, so T5 D rep 2 (item e01 answered with a worked sum) was reported as not
   completed although the arm had applied 0 exactly as the rule says. `tasks.t5_amount_of` is
   now the one rule; every cell was re-measured from its recorded calls into `result.v2.json`,
   the original `result.json` files stand unedited. Only that cell changes.
2. **The shim writes a start row before each real call.** It logged a call only when the CLI
   returned, so a call killed by its caller's own timeout left no trace: T2 D rep 2 lost one such
   call from its accounting (DBOS stderr records the 120 s timeout). `measure.py` reports calls
   with a start row and no final row as abandoned, with tokens unknown. Run-001 predates the
   change and is reported with that one cell marked unknown (`reports/eval_r1.md` §4.4).

Result: `reports/eval_r1.md`. The comparison's primary measures are a tie at zero across all
45 cells; the protocol's job was to be able to show otherwise, and amendment 1 shows that it
could.

### Amendment 4 (2026-11-04, evening): a typed Primordial arm, offline only

B1 of `design/rsi-2026-11-04.md` landed on the reference engine as three typed model calls
(`derive_i64`, `derive_bool`, `derive_choice`, SPEC-v1). Arm **T** is Primordial with those
calls where a task has a shape: T1 and T3 use `derive_choice`, T5 uses `derive_i64`; T2 and T4 are
unchanged. The frozen P arms stand; the T programs are new files (`primordial_typed.prm`) beside
them, listed in `eval/FROZEN.md`. Offline with the stub shim T completes 5/5 with zero duplicates,
zero work lost and zero recovery tokens. T has not run live; a live run of T is new spend beyond
the authorised 45 cells and waits for the owner. What T changes in the measures: an answer that
does not have the declared shape is no longer silently mapped by a program rule but journaled as
an `invalid-answer` marker and re-issued up to twice, then returned as `Err("E_MODEL_SHAPE")`,
which T1 and T3 map to their fallback label and T5 counts as a skipped line; the eval's
answer-format events become journal rows. The compiled engine rejected the typed calls at compile
(`E_IR_CALL`) for about an hour; amendment 5 records the port.

### Amendment 5 (2026-11-04, later the same evening): typed calls on both engines

The three typed calls are ported to the compiled engine (`tests/test_typed_derive_native.py`; the
fault-window matrix matches on all 49 rows of both engines). The benchmark republish is declared
pending (`benchmarks/PENDING_REPUBLISH.json`; no quiet host tonight) and happens last at the next
quiet-host run. Arm T could now run on either engine; it has still not run live.

### Amendment 6 (2026-11-04, night): the runtime under the frozen P arm changed

B2 step 1 landed on both engines: a provider failure before any response is re-issued in the
same process (up to two more times, journaled, budgeted). The frozen P programs are untouched, but
under this runtime the protocol's fault at call j no longer ends the process, so P takes one
restart per run like Y and D (offline: `test_eval_harness` asserts it). The live result in
`reports/eval_r1.md` (P two restarts per run) describes the runtime of 5ec98d5 and stands as
recorded; a rerun would be a new receipt.

### Amendment 7 (2026-11-04, night): a fan-out task, offline; work lost counted by process

T6 "summarise six notes in parallel, then merge" (six concurrent model calls, then one; fault at
call 2, kill at the start of call 4 while the other five children are in flight; seven outbox
rows; P uses `spawn_derive`/`await_derive`, Y a thread pool with per-note checkpoints, D six
child workflows). Offline, all three arms complete with zero duplicates and the same loss: the
calls in flight at the kill are lost in every arm (four of six, about 400 recovery tokens), which
no durability design can avoid and which scales with the fan-out width. The measure "work lost"
now counts a successful call by whether its process completed, not by log order: a call in flight
when its parent is killed logs after the kill row and is lost all the same, so the frozen phrasing
undercounted fan-out losses by half. T6 has not run live.

### Amendment 8 (2026-11-05, early): a Primordial arm with detached calls; T6's loss is avoidable

Amendment 7 said the calls in flight at the kill are a loss "no durability design can avoid". That
was wrong: a design in which the process that commits the call outlives the program avoids it
(Temporal's activity workers; `design/detached-calls.md`). Arm **W** is the frozen P programs run with
`--detached-calls`: each model call runs in a worker process that claims the call by an exclusive
row, runs the provider and writes the response into the row; the runtime, or its restart, commits
the receipt from the row. P, T, Y and D are unchanged. Harness changes for W: the shim's crash kills
the process named by `PRIMORDIAL_PROGRAM_PID` (set by the worker for the provider it runs) and
otherwise its parent, as before, and records the pid it killed; the shim logs `program_pid`; the
measure attributes a call to the program by that pid, then by parent pid, then by time, so a worker's
call counts for the program that issued it. The kill still means the program process dies while the
call is in flight; what survives is a process the program started, not the program.

Offline result (stub shim, T1–T6, one replication each, 2026-11-05 early): W completes every task with
zero duplicated side effects and zero work lost, T6 included (P: 4 lost, 395 recovery tokens, 13
calls; W: 0 lost, 0 recovery tokens, 9 calls: the six, the one re-issued after the injected fault,
the one re-issued after the kill, and the merge). The shim's crash row records that it killed the
supervisor's first process, the program. Offline runs are never evidence; W has not run live.
