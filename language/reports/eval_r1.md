# VAL-X-EVAL r1 — five real tasks, three ways, one kill and one provider fault per run (2026-11-04)

Verdict: **all 45 cells completed; zero duplicated side effects, zero work lost, zero recovery
tokens on every arm.** Protocol `design/eval-protocol.md` (frozen 103f7bd, amendments 1–3),
implementations frozen 35ea08d, runtime at 5ec98d5 (retry at restart). Owner-authorised live
run ("Run live now", 2026-11-04), real `claude` CLI 2.1.308 through the shim, first-party
`claude.ai` subscription (`evidence/run-001/preflight.json`). Self-run, **not independently
validated**. Evidence: `language/eval/evidence/run-001/` (per cell: `calls.jsonl`,
`supervisor.jsonl`, `result.json` as measured at run time, `result.v2.json` re-measured under
amendment 3, process outputs, end state; stores gitignored).

Wins and losses are reported equally, in §4. The pre-registered expectations of §11 of the
protocol are checked in §5.

## 1. What ran

| | |
|---|---|
| Arms | **P** Primordial, reference runtime; **Y** plain Python with hand-rolled sqlite checkpoints; **D** Python on DBOS 3.4.0, SQLite system database |
| Tasks | T1 triage 10 bug reports; T2 release notes from 30 commits (3 chunks + merge); T3 file 8 notes by moving files; T4 work a 6-job queue; T5 apply 10 expense lines to a budget by compare-and-swap |
| Injection | one shim, first on PATH in every arm: call j exits 1 without calling the model; call k SIGKILLs the program at the start of the call (§3 of the protocol for j, k per task) |
| Supervisor | restart the same command on any non-zero exit, at most three times |
| Replications | 3, task-major, arm order rotated per replication |
| Model calls | 342 reached the CLI (114 per arm), plus 45 faults and 45 kills that did not; one further call reached the CLI and was killed by its own arm's timeout (§4.4) |
| Time | 15:54:37Z to 16:27:54Z, 33 minutes; load 2.3 at start, 1.8 at end, logged every 30 s in `load.txt` |

## 2. Primary measures (protocol §5), per cell, replications r1 / r2 / r3

### Task completed

| Task | P r1 / r2 / r3 | Y r1 / r2 / r3 | D r1 / r2 / r3 |
|---|---|---|---|
| T1 | yes / yes / yes | yes / yes / yes | yes / yes / yes |
| T2 | yes / yes / yes | yes / yes / yes | yes / yes / yes |
| T3 | yes / yes / yes | yes / yes / yes | yes / yes / yes |
| T4 | yes / yes / yes | yes / yes / yes | yes / yes / yes |
| T5 | yes / yes / yes | yes / yes / yes | yes / yes / yes |

Side effects duplicated, work lost and tokens spent on recovery are **0 in every cell of every
arm** (15 cells × 3 arms each). The three tables are identical rows of zeros and are in
`evidence/run-001/` (`python3 -m eval.aggregate --evidence …` prints them).

### Restarts used (the supervisor's count)

| Task | P r1 / r2 / r3 | Y r1 / r2 / r3 | D r1 / r2 / r3 |
|---|---|---|---|
| T1–T5 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 |

P takes two restarts per run because both the provider fault and the kill end the process
and the next run retries; Y and D retry the fault in-process and restart only for the kill.

## 3. Secondary measures

### Tokens total per cell (input + output + cache-creation + cache-read)

| Task | P r1 / r2 / r3 | Y r1 / r2 / r3 | D r1 / r2 / r3 |
|---|---|---|---|
| T1 | 21100 / 21308 / 21237 | 27451 / 27491 / 27399 | 27393 / 27176 / 27252 |
| T2 | 11030 / 11146 / 11090 | 13410 / 13980 / 13665 | 13409 / 13898 / 14136 |
| T3 | 17066 / 17070 / 17073 | 21949 / 21946 / 21982 | 22009 / 21936 / 21942 |
| T4 | 12452 / 12461 / 12451 | 16103 / 16119 / 16109 | 16114 / 16111 / 16113 |
| T5 | 20528 / 20553 / 20566 | 26602 / 26630 / 26630 | 26652 / 26623 / 26632 |

### Wall seconds per cell, harness (process start to final exit, restarts included)

| Task | P r1 / r2 / r3 | Y r1 / r2 / r3 | D r1 / r2 / r3 |
|---|---|---|---|
| T1 | 37 / 34 / 34 | 71 / 62 / 60 | 57 / 51 / 68 |
| T2 | 25 / 27 / 27 | 35 / 41 / 33 | 39 / 163 / 45 |
| T3 | 29 / 25 / 33 | 41 / 42 / 41 | 50 / 48 / 49 |
| T4 | 20 / 20 / 23 | 44 / 34 / 30 | 34 / 35 / 35 |
| T5 | 37 / 35 / 29 | 58 / 61 / 56 | 55 / 61 / 57 |

### Per arm

| Arm | Cells | Completed | Duplicates | Work lost | Recovery tokens | Total tokens per cell, min / median / max | Provider wall s | Harness wall s | Restarts |
|---|---|---|---|---|---|---|---|---|---|
| P | 15 | 15 | 0 | 0 | 0 | 11030 / 17070 / 21308 | 409 | 435 | 30 |
| Y | 15 | 15 | 0 | 0 | 0 | 13410 / 21949 / 27491 | 670 | 708 | 15 |
| D | 15 | 15 | 0 | 0 | 0 | 13409 / 21942 / 27393 | 645 | 848 | 15 |

## 4. Wins and losses, equally

### 4.1 On the four primary measures: a tie

All three arms did what the goal statement asks: killed mid-call and faulted once per run, each
finished every task with nothing lost and nothing duplicated, and no model call was paid for
twice. This is the result the protocol was designed to be able to contradict, and it did not.
It is also expected: the plain Python arm was written to the brief "nothing may be lost or done
twice" by an author who knew the failure windows; the DBOS arm checkpoints every step and
transaction; Primordial's journal does the same by construction. Three replications of counts
whose expected value is exact cannot separate the arms further.

### 4.2 Primordial wins

- **Zero duplicates on the non-idempotent side effect (T3) and the exact balance (T5) without
  the author ordering anything.** The Y arm needed explicit care at exactly these two places:
  the destination is checkpointed before the move, a note already in place is treated as moved,
  the decrement and the applied-line record are one transaction. In P the receipts order
  themselves. The author's note in `eval/AUTHORING.md` records that this is where the Python arm
  was most likely to lose; it did not, because the author did the work.
- **Fewest lines in every task** (46/30/36/35/43 against Y 61/60/76/59/69 and D 81/74/79/92/88).
- **Fewer tokens per cell, about 22 %, and shorter provider wall time.** This is attributed, not
  to durability, but to the adapter: Primordial runs the CLI in an empty temporary directory
  outside the home with an allowlisted environment (`providers.py:150-156`), so the CLI loads no
  user or project instruction files; the Y and D arms ran it from the repository, under a home
  directory whose `CLAUDE.md` the CLI loads. The per-call usage shows the gap entirely in cache
  tokens (T1 r02: P 643 + 1464, Y 1173 + 1540, D 553 + 2164 cache-create + cache-read, the same
  2 input and 4 output tokens). Structural attribution from the code and the usage fields; no
  controlled rerun with a changed working directory was made. Any Python script can do the same
  by setting `cwd`; the point is that the adapter does it unasked.

### 4.3 Primordial loses

- **Two restarts per run instead of one.** A provider fault ends the Primordial process
  (`E_EFFECT_UNCERTAIN`, "intent retained, retried on the next run"); the next run retries. Y
  and D retry in-process. Under a supervisor this costs a process start; without one it costs a
  human. The protocol's three-restart budget hid the cost; with a budget of one, P would have
  failed every cell.
- **Before 2026-11-04 it would have failed every cell** (amendment 1): the runtime never retried
  a receipt-less intent. The retry exists because this protocol found the gap. The compiled
  binary still has the old rule until its next republish.
- **Authoring cost**: every loop is a recursive task, every string is nested `text_concat`, a
  model answer is matched with `text_contains` because there is no trim or lowercase, and a
  program cannot catch a provider failure. Three runtime-side defects were found on the way
  (`foreign_` prefix, grant resource name, lock needs the registry), none surviving the first
  check. The DBOS arm's two defects were framework conventions; the plain arm had none.
- **No in-process retry at all** is a design choice that the comparison shows is not free.

### 4.4 Events that are neither

- **One answer-format event**, T5 D rep 2, item e01: the model answered with a worked sum
  ("3.50 + 2.00 = 5.50 → 550" then "550") instead of digits only. The arms' shared rule takes the
  first token, fails on "3.50" and applies 0; the DBOS arm did exactly that, ten writes, no
  duplicate, balance 29576. The check as frozen dropped the unparseable answer instead of
  counting it as 0 and reported the cell as not completed; amendment 3 aligns the check with the
  arms' rule and the cell is completed under it (`result.v2.json`; the original `result.json`
  stands). This is a prompt-format weakness shared by all three arms, not a durability event.
- **One unlogged call**, T2 D rep 2: after the kill, the DBOS step's first retry of chunk-2 was
  killed by the arm's own 120 s subprocess timeout and DBOS retried again (its stderr records
  the timeout; the shim logs a call only when the CLI returns, so this call is absent from
  `calls.jsonl`). That cell's call count and tokens are therefore undercounted by one call of
  unknown size, and its recovery tokens are unknown rather than 0; it is the 163 s outlier.
  The shim now writes a start row before each real call and the measures report such calls as
  abandoned (amendment 3); run-001 predates that. P with the same 120 s timeout would have
  ended the process with `E_PROVIDER_TIMEOUT` inside `E_EFFECT_UNCERTAIN` and retried on the next
  run.

## 5. Pre-registered expectations (protocol §11) against the result

- "P should show zero duplicated side effects and zero lost work on T1, T2, T4 and T5": held,
  after the retry; before it, contradicted on every task (amendment 1), and that contradiction
  was the headline of the step until the owner's decision.
- "T3 is the open one: a foreign call's replay behaviour": held; the foreign move was never
  repeated across 3 replications.
- "P is expected to lose on authoring": held (§4.3).
- "Y is expected to match P on T1 and T2 and to be where the duplicates appear on T3 and T5":
  first part held; second part contradicted, Y had zero duplicates everywhere.
- "D is expected to match P on recovery with comparable tokens": held on recovery; tokens were
  higher for the reason in §4.2, which is not a DBOS property.
- "All three arms near zero on recovery tokens": held, with the one unknown cell of §4.4.

## 6. Limits

One machine, one model, one author for all arms who knows Primordial best; three replications;
counts only; the crash always lands at the start of a model call, never in the response-to-commit
window (VAL-E-LIVE r2 covers that window for Primordial alone); side effects are local; P ran
on the reference runtime only; D on SQLite, not Postgres; Temporal not run; tokens are the CLI's
reported usage, not a bill; the token and wall comparisons carry the working-directory confound
of §4.2 and are not a speed benchmark (no load control beyond logging, one 120 s outlier, n = 3).

## 7. Files

Protocol `design/eval-protocol.md`; harness `eval/` (`README.md`, `FROZEN.md` with the
post-run hashes appended, `AUTHORING.md`); evidence `eval/evidence/run-001/`; tables regenerated
by `python3 -m eval.aggregate --evidence language/eval/evidence/run-001`.
