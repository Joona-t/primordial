# SPDX-License-Identifier: AGPL-3.0-or-later
"""The one supervisor every VAL-X-EVAL arm runs under (design/eval-protocol.md §4).

Start the program; on any non-zero exit start the same command again, at most
`max_restarts` times; stop at the first exit 0. A Primordial run that exits 0 with
`"status": "paused"` is continued with the same command (that is a checkpoint, not a
completion); the cap on continuations is generous and logged. Every process's exit
code, wall time and the host load average are written to `supervisor.jsonl`.
"""
import json
import os
import subprocess
import time
from pathlib import Path


def _load():
    try:
        return list(os.getloadavg())
    except OSError:
        return None


def paused_primordial(stdout_text):
    """True when a Primordial `run --json` output reports a checkpoint pause."""
    line = stdout_text.strip().splitlines()[-1] if stdout_text.strip() else ""
    try:
        body = json.loads(line)
    except ValueError:
        return False
    return isinstance(body, dict) and body.get("status") == "paused"


def supervise(argv, *, cwd, env, run_dir, max_restarts=3, max_continuations=64, paused=None, timeout=1800):
    run_dir = Path(run_dir)
    log = run_dir / "supervisor.jsonl"
    records = []
    restarts = 0
    continuations = 0
    n = 0
    while True:
        n += 1
        out_path, err_path = run_dir / f"proc-{n}.out", run_dir / f"proc-{n}.err"
        before = _load()
        start = time.time()
        with out_path.open("wb") as out, err_path.open("wb") as err:
            proc = subprocess.Popen(argv, cwd=cwd, env=env, stdout=out, stderr=err, stdin=subprocess.DEVNULL)
            try:
                exit_code = proc.wait(timeout=timeout)
                timed_out = False
            except subprocess.TimeoutExpired:
                proc.kill()
                exit_code = proc.wait()
                timed_out = True
        end = time.time()
        record = {"n": n, "pid": proc.pid, "start": start, "end": end, "wall": end - start, "exit": exit_code,
                  "timed_out": timed_out, "load_before": before, "load_after": _load(), "argv": list(argv)}
        stdout_text = out_path.read_text(errors="replace")
        record["stdout_tail"] = stdout_text[-1500:]
        record["stderr_tail"] = err_path.read_text(errors="replace")[-1500:]
        if exit_code == 0 and paused is not None and paused(stdout_text):
            continuations += 1
            record["outcome"] = "paused"
            if continuations > max_continuations:
                record["outcome"] = "paused-cap"
        elif exit_code == 0:
            record["outcome"] = "complete"
        elif restarts < max_restarts:
            restarts += 1
            record["outcome"] = "restart"
        else:
            record["outcome"] = "gave-up"
        records.append(record)
        with log.open("a") as f:
            f.write(json.dumps(record, sort_keys=True) + "\n")
        if record["outcome"] in ("complete", "gave-up", "paused-cap"):
            break
    return records
