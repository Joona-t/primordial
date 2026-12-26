# SPDX-License-Identifier: AGPL-3.0-or-later
"""Run the test modules in parallel worker processes and report per-module wall time.

The serial `python3 -m unittest discover -s language/tests` stays the canonical gate; this is the
commit-time runner for a developer who would otherwise wait on 39 modules in sequence (RSI pass
3, 2026-11-04: 17 serial suite runs cost 90 minutes in one night). Each module runs in its own
interpreter process exactly as the serial runner would import it; the only shared resource is the
Cargo target, whose own build lock serialises the native builds.

    PYTHONPATH=language python3 language/tests/run_parallel.py [--workers 4] [--python PATH]

Exit status is non-zero when any module fails. Output: one line per module as it finishes, then
the slowest modules and the wall time.
"""
import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TESTS = Path(__file__).resolve().parent
LANGUAGE = TESTS.parent


def run_module(python, module, env):
    start = time.time()
    proc = subprocess.run([python, "-m", "unittest", module], cwd=str(LANGUAGE.parent), env=env, capture_output=True, text=True)
    wall = time.time() - start
    tail = proc.stderr.strip().splitlines()
    summary = next((line for line in reversed(tail) if line.startswith(("OK", "FAILED"))), "no summary")
    ran = next((line for line in reversed(tail) if line.startswith("Ran ")), "")
    return module, wall, proc.returncode, summary, ran, proc.stderr if proc.returncode else ""


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--workers", type=int, default=max(2, (os.cpu_count() or 4) // 2))
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--modules", default=None, help="comma-separated subset")
    args = parser.parse_args()
    modules = args.modules.split(",") if args.modules else sorted(p.stem for p in TESTS.glob("test_*.py"))
    env = dict(os.environ)
    env["PYTHONPATH"] = str(LANGUAGE) + os.pathsep + str(TESTS) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    start = time.time()
    results = []
    # Longest modules first so the tail of the run is short.
    order = {"test_compile_hardening": 0, "test_reproducibility": 1, "test_fault_windows_native": 2, "test_durable_policy": 3,
             "test_distribution": 4, "test_contracts": 5}
    modules.sort(key=lambda m: order.get(m, 99))
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for module, wall, rc, summary, ran, err in pool.map(lambda m: run_module(args.python, m, env), modules):
            results.append((module, wall, rc, summary, ran, err))
            print(f"{module:40s} {wall:6.1f}s  {ran}  {summary}", flush=True)
    total = time.time() - start
    failed = [r for r in results if r[2]]
    print("\nslowest:", ", ".join(f"{m} {w:.0f}s" for m, w, *_ in sorted(results, key=lambda r: -r[1])[:5]))
    print(f"wall {total:.0f}s with {args.workers} workers; serial sum {sum(r[1] for r in results):.0f}s; modules {len(results)}; failed {len(failed)}")
    for module, _, _, _, _, err in failed:
        print(f"\n=== {module} ===\n{err[-3000:]}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
