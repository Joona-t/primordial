# SPDX-License-Identifier: AGPL-3.0-or-later
"""Reference implementation microbenchmarks. Does NOT compare execution with Rust."""

import argparse
import json
from pathlib import Path
import platform
import statistics
import tempfile
import time

from primordial.frontend import EFFECTS, check
from primordial.bytecode import lower, verify
from primordial.runtime import execute


def measure(fn, rounds):
    times = []
    for _ in range(rounds):
        start = time.perf_counter_ns()
        fn()
        times.append((time.perf_counter_ns() - start) / 1e6)
    return {"rounds": rounds, "median_ms": statistics.median(times),
            "min_ms": min(times), "max_ms": max(times)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=50)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not 2 <= args.rounds <= 1000:
        parser.error("rounds must be between 2 and 1000")
    source = 'task bench effects [store.read, store.write, model.call, outbox.write] {\n'
    source += '\n'.join(f'let a{i} = remember("evidence-{i}");' for i in range(100))
    source += '\nlet d = derive(a99); let h = compact(d); let r = require recover(h); let p = publish(r); return p; }'
    program = check(source)
    bytecode = lower(program)
    results = {"kind": "reference-microbenchmark", "python": platform.python_version(),
               "platform": platform.platform(), "machine": platform.machine(),
               "source_bytes": len(source.encode()), "steps": len(program.steps),
               "source_hash": program.source_hash,
               "limits": "No Rust execution comparison; stub model; local SQLite; startup excluded from in-process timing."}
    results["parse_and_check"] = measure(lambda: check(source), args.rounds)
    results["verify_ir"] = measure(lambda: verify(bytecode), args.rounds)
    with tempfile.TemporaryDirectory() as temp:
        counter = 0
        def fresh():
            nonlocal counter
            counter += 1
            execute(source, Path(temp) / f"fresh-{counter}.sqlite", "bench", EFFECTS)
        results["durable_fresh_run"] = measure(fresh, min(args.rounds, 20))
        db = Path(temp) / "resume.sqlite"
        execute(source, db, "bench", EFFECTS)
        results["completed_run_replay"] = measure(lambda: execute(source, db, "bench", EFFECTS), args.rounds)
    encoded = json.dumps(results, indent=2) + "\n"
    if args.output:
        args.output.write_text(encoded)
    print(encoded, end="")


if __name__ == "__main__":
    main()
