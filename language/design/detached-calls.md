# Detached model calls: nothing lost to a kill mid-call (research, plan and status, 2026-11-05)

## 1. The measured loss

The offline eval (`reports/eval_r1.md`, `VALIDATION.md` 2026-11-04 night) shows work lost 0 on
T1–T5 and **4 of 6 on T6 in every arm**: T6 fans six model calls out at once and the kill lands
while four are in flight. The provider answers those four to a parent that is already dead; the
answers are never committed, and the restart issues all six again. The measure counts exactly
that: a successful call by a killed process whose item a later process had to call again. Against
the goal ("killed mid-run, resumes with nothing lost and nothing duplicated") this is the one
loss left in the harness, and it grows with fan-out width.

## 2. The limiter

The call and its commit live in one process. The runtime spawns the provider, reads its output,
and writes the artifact and receipt; a kill anywhere between the provider's answer and the
commit loses the answer. Retry at restart (2026-11-04) bounds the cost to one duplicated call per
intent, but the work is still lost. No in-process arrangement can change this: the committing
process is the one being killed.

## 3. Frontier reference

Temporal runs activities in workers separate from the workflow worker: an activity's result is
recorded by the activity worker when it completes, and a workflow worker that dies meanwhile
replays to the recorded result (Temporal docs, "Activities" and "Workers"; `[unverified]` beyond the
general architecture). DBOS steps run in the application process, so a step in flight at a kill is
lost, as the D arm shows. Restate's journal is written by its server, outside the handler process.
Primordial's version keeps everything local: one SQLite store, no server, the worker is a process
the runtime starts.

## 4. Design (reference engine, `--detached-calls`)

- **One worker per call** (`primordial/callworker.py`), started in its own session so it outlives
  the program. It claims the call by inserting a pending row in a results database beside the store
  (`<store>.calls/results.sqlite`, table `call_results(run, address, body)`) keyed by the call's address (the intent's address for the first call, the
  marker's address for a re-issue): the primary key makes the claim exclusive, so a call is issued
  by exactly one worker even if two runtimes race at restart. It runs the provider and replaces the
  row with `{text, receipt}` or `{fault, message}`.
- **The runtime reads the row.** In the normal case it waits for the row (polling at 20 ms, bounded
  by the provider timeout plus a grace), then commits the receipt exactly as it does today: the
  shape check, the artifact, the receipt and the event are unchanged. A worker that dies without a
  row is a provider fault (`E_PROVIDER_EXIT`), re-issued under the existing fault bound.
- **At restart** an intent without a receipt whose runtime is dead is not re-issued when its call
  has an answer row (committed with no call and no marker) or a pending row whose worker is alive
  (waited for). A missing row, a fault row or a dead worker's claim goes to the existing retry path,
  whose marker fences a concurrent second restart (review 4, F2 and F3). Nothing is lost to the kill and nothing
  is duplicated; the budget was charged with the intent.
- **The provider learns the program's pid** (`PRIMORDIAL_PROGRAM_PID` in the worker's provider
  environment) so a fault injector that kills "the program" kills the program, not the worker. The
  eval shim uses it (amendment 8) and records it in its log, and the measure attributes a call to
  the program by that pid before falling back to the parent pid and the time window.
- **Both engines.** Ported to the compiled engine the same night: the worker is the program's own
  binary in worker mode (`--primordial-call-worker <config>`, `callworker.rs`), the same results
  database and row shapes, the same restart rule; `tests/test_detached_calls.py` runs its four
  scenarios on both engines. The option is off by default; the fault-window matrix and the
  conformance corpus run with it off and their rows are unchanged.

## 5. Acceptance

T6 offline with the kill: work lost 0 and duplicates 0 in the new arm W (Primordial with detached
calls), against 4 in P; T1–T5 unchanged; every existing test green. The unit tests cover: a call
through a worker; the program killed while the call is in flight, then a restart that commits the
worker's row with no second call; a worker that dies mid-call re-issued as a provider fault; the
option refused with the stub provider.
