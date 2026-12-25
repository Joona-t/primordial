# VAL-X-EVAL harness

Implements `design/eval-protocol.md` (frozen 2026-11-01). Five tasks (`tasks/T1`..`T5`,
each with its brief, fixture, capabilities and three implementations: `primordial.prm`,
`plain.py`, `dbos_arm.py`), one generated `claude` shim that injects the kill and the
provider fault identically in every arm (`shim.py`), one supervisor (`supervise.py`), one
set of end-state readers and checks (`endstate.py`, `tasks.py`) and one measurement
(`measure.py`). `move_note.py` is the shared host tool of T3. Arm `T` (protocol amendment 4) is Primordial with
typed model calls (`primordial_typed.prm` in T1, T3, T5; reference engine only); it has run offline
only. T6 (amendment 7) is the fan-out task, offline only.

Dry run, never evidence (the shim answers deterministically, no CLI is called):

```sh
PYTHONPATH=language python3 -m eval.run_eval --mode stub --tasks T1 --arms P,Y,D --reps 1 --evidence /tmp/eval-dry
```

Live run, owner-authorised, real `claude` through the shim:

```sh
PRIMORDIAL_LIVE_TRIAL=1 PYTHONPATH=language python3 -m eval.run_eval --mode live --reps 3 --evidence language/eval/evidence/run-001
```

`--no-fault` and `--no-crash` are diagnostics for the authoring record. The DBOS arm runs
on its own interpreter (`~/.primordial/toolchains/eval-venv`, `requirements.lock`). Each
cell writes `result.json`; the evidence directory collects `summary.jsonl`. Binary stores
and the shim itself are gitignored; every committed text file has `~` for the home path.

## Appended for arm W (amendment 8, 2026-11-05 early)

Arm `W` is the P programs run with `--detached-calls`: `--arms P,W`. The shim's crash kills the process named by
`PRIMORDIAL_PROGRAM_PID` when a detached worker set it, else its parent, and logs `program_pid`; `measure.py` attributes a call to
the program by that pid first. Offline T6: W loses nothing to the kill (P loses the four calls in flight).
