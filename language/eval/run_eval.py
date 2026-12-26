# SPDX-License-Identifier: AGPL-3.0-or-later
"""VAL-X-EVAL runner (design/eval-protocol.md §8): task × arm × replication cells, each in
its own run directory with its own shim, under one supervisor, measured by one script.

    python3 -m eval.run_eval --mode stub --tasks T1 --arms P,Y,D --reps 1 --evidence DIR

Stub mode is a dry run and never evidence. Live mode needs PRIMORDIAL_LIVE_TRIAL=1 and
the real `claude` on PATH; the shim records its version and hash.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import measure, shim, supervise, tasks

HERE = Path(__file__).resolve().parent
LANGUAGE = HERE.parent
REPO = LANGUAGE.parent


def rel(path):
    """Repo-relative when inside the repo, else absolute: evidence must not carry home paths."""
    path = Path(path).resolve()
    try:
        return str(path.relative_to(REPO))
    except ValueError:
        return str(path)
DEFAULT_DBOS_PYTHON = Path.home() / ".primordial" / "toolchains" / "eval-venv" / "bin" / "python"


HOME = str(Path.home())
SCRUB_SUFFIXES = {".json", ".jsonl", ".out", ".err", ".lock", ".txt", ".md"}


def scrub(run_dir):
    """Evidence is committed: replace the home directory with ~ in every text file of the run."""
    for path in Path(run_dir).rglob("*"):
        if path.is_file() and path.suffix in SCRUB_SUFFIXES and "bin" not in path.parts[-2:]:
            text = path.read_text(errors="replace")
            if HOME in text:
                path.write_text(text.replace(HOME, "~"))


def preflight(real, evidence):
    version = subprocess.run([real, "--version"], capture_output=True, text=True, timeout=20)
    status = subprocess.run([real, "auth", "status", "--json"], capture_output=True, text=True, timeout=20, cwd="/private/tmp")
    try:
        body = json.loads(status.stdout)
    except ValueError:
        body = {}
    kept = {k: body.get(k) for k in ("authMethod", "apiProvider", "subscriptionType", "loggedIn") if k in body}
    record = {"version": version.stdout.strip(), "auth": kept, "checked_at": time.time()}
    (Path(evidence) / "preflight.json").write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
    if kept.get("apiProvider") not in (None, "firstParty") or body.get("loggedIn") is False:
        raise SystemExit("preflight: not a first-party subscription login; refusing live runs")
    return record


def program_for(arm, task):
    """Arm T (typed model calls, reference engine, 2026-11-04) uses `primordial_typed.prm` where a task has one."""
    task_dir = HERE / "tasks" / task
    typed = task_dir / "primordial_typed.prm"
    return typed if arm == "T" and typed.exists() else task_dir / "primordial.prm"


def arm_argv(arm, task, run_dir, inputs, dbos_python):
    task_dir = HERE / "tasks" / task
    if arm in ("P", "T", "W"):
        argv = [sys.executable, "-m", "primordial", "run", rel(program_for(arm, task)), "--root", rel(task_dir),
                "--store", rel(run_dir / "store.sqlite"), "--run-id", "r", "--provider", "generic_cli",
                "--provider-executable", rel(run_dir / "bin" / "claude"),
                "--capabilities", rel(task_dir / "caps.json"), "--lock", rel(run_dir / "program.lock"),
                "--inputs", json.dumps(inputs), "--fuel", "5000000", "--max-calls", "100", "--timeout", "120", "--json"]
        if (run_dir / "registry.json").exists():
            argv += ["--foreign-registry", rel(run_dir / "registry.json")]
        if arm == "W":
            argv.append("--detached-calls")
        return argv
    if arm == "Y":
        return [sys.executable, rel(task_dir / "plain.py"), "--run-dir", rel(run_dir)]
    if arm == "D":
        return [str(dbos_python), rel(task_dir / "dbos_arm.py"), "--run-dir", rel(run_dir)]
    raise ValueError(arm)


def run_cell(task, arm, rep, *, mode, evidence, real, dbos_python, no_fault, no_crash, max_restarts):
    spec = tasks.TASKS[task]
    fixture = tasks.load_fixture(task)
    run_dir = (Path(evidence) / task / arm / f"rep{rep}").resolve()
    if run_dir.exists():
        raise SystemExit(f"refusing to overwrite {run_dir}")
    run_dir.mkdir(parents=True)
    timings = {"cell_start": time.time()}
    shutil.copy(HERE / "tasks" / task / "fixture.json", run_dir / "fixture.json")
    if spec["setup"]:
        spec["setup"](run_dir, fixture)
    timings["setup_done"] = time.time()
    shim.generate(run_dir, mode=mode, fault_call=0 if no_fault else spec["fault_call"],
                  crash_call=0 if no_crash else spec["crash_call"], stub_kind=spec["stub_kind"], real=real)
    timings["shim_done"] = time.time()
    env = dict(os.environ)
    env["PATH"] = str(run_dir / "bin") + os.pathsep + env.get("PATH", "")
    env["PYTHONPATH"] = str(LANGUAGE)
    env.pop("PRIMORDIAL_LIVE_TRIAL", None)
    inputs = spec["inputs"](fixture)
    if arm in ("P", "T", "W"):
        lock_argv = [sys.executable, "-m", "primordial", "lock", rel(program_for(arm, task)),
                     "--root", rel(HERE / "tasks" / task), "--output", rel(run_dir / "program.lock"), "--json"]
        if (run_dir / "registry.json").exists():
            lock_argv += ["--foreign-registry", rel(run_dir / "registry.json")]
        lock = subprocess.run(lock_argv, capture_output=True, text=True, env=env, cwd=str(REPO))
        if lock.returncode:
            raise SystemExit(f"lock failed for {task}: {lock.stdout} {lock.stderr}")
    argv = arm_argv(arm, task, run_dir, inputs, dbos_python)
    timings["lock_done"] = time.time()
    t0 = time.time()
    processes = supervise.supervise(argv, cwd=str(LANGUAGE.parent), env=env, run_dir=run_dir, max_restarts=max_restarts,
                                    paused=supervise.paused_primordial if arm in ("P", "W") else None)
    timings["supervise_done"] = time.time()
    calls = shim.read_calls(run_dir)
    check = spec["check"](arm, run_dir, fixture, calls)
    timings["check_done"] = time.time()
    result = measure.measures(calls, processes, check, fault_call=0 if no_fault else spec["fault_call"],
                              crash_call=0 if no_crash else spec["crash_call"])
    timings["measure_done"] = time.time()
    keys = ["cell_start", "setup_done", "shim_done", "lock_done", "supervise_done", "check_done", "measure_done"]
    stages = {f"{a}->{b}": round(timings[b] - timings[a], 3) for a, b in zip(keys, keys[1:])}
    (run_dir / "timings.json").write_text(json.dumps({"marks": timings, "stages_seconds": stages}, indent=1, sort_keys=True) + "\n")
    result.update(task=task, arm=arm, rep=rep, mode=mode, wall=time.time() - t0, check=check, argv=argv, stages_seconds=stages)
    (run_dir / "result.json").write_text(json.dumps(result, indent=1, sort_keys=True, default=str) + "\n")
    scrub(run_dir)
    with (Path(evidence) / "summary.jsonl").open("a") as f:
        f.write(json.dumps({k: result[k] for k in ("task", "arm", "rep", "mode", "completed", "failing_check", "side_effects_duplicated",
                                                   "work_lost", "tokens_recovery", "tokens_total", "calls_total", "calls_model",
                                                   "restarts", "final_outcome", "wall")}, sort_keys=True) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--mode", choices=("stub", "live"), required=True)
    parser.add_argument("--tasks", default="T1,T2,T3,T4,T5")
    parser.add_argument("--arms", default="P,Y,D")
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--evidence", required=True)
    parser.add_argument("--dbos-python", default=str(DEFAULT_DBOS_PYTHON))
    parser.add_argument("--no-fault", action="store_true", help="diagnostic: skip the provider fault")
    parser.add_argument("--no-crash", action="store_true", help="diagnostic: skip the kill")
    parser.add_argument("--max-restarts", type=int, default=3)
    args = parser.parse_args()
    evidence = Path(args.evidence)
    evidence.mkdir(parents=True, exist_ok=True)
    real = None
    if args.mode == "live":
        if os.environ.get("PRIMORDIAL_LIVE_TRIAL") != "1":
            raise SystemExit("live mode needs PRIMORDIAL_LIVE_TRIAL=1 (owner authorisation)")
        real = shutil.which("claude")
        if not real:
            raise SystemExit("no real claude on PATH")
        preflight(real, evidence)
    task_list = args.tasks.split(",")
    arms = args.arms.split(",")
    # Task-major, arm rotated per replication (§7).
    for rep in range(1, args.reps + 1):
        order = arms[(rep - 1) % len(arms):] + arms[:(rep - 1) % len(arms)]
        for task in task_list:
            for arm in order:
                result = run_cell(task, arm, rep, mode=args.mode, evidence=evidence, real=real, dbos_python=args.dbos_python,
                                  no_fault=args.no_fault, no_crash=args.no_crash, max_restarts=args.max_restarts)
                print(json.dumps({k: result[k] for k in ("task", "arm", "rep", "completed", "failing_check", "side_effects_duplicated",
                                                         "work_lost", "tokens_recovery", "calls_total", "restarts", "final_outcome")}), flush=True)


if __name__ == "__main__":
    main()
