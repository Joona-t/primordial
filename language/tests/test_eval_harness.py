# SPDX-License-Identifier: AGPL-3.0-or-later
"""Offline check of the VAL-X-EVAL harness (design/eval-protocol.md §8.2): the shim in stub
mode, the supervisor, the measures and the T1 check, on the plain Python arm and on the
Primordial arm. Never a provider call; never evidence. The DBOS arm needs its own venv and
is exercised by the runner, not here."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

LANGUAGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LANGUAGE))

from eval import measure, shim, tasks  # noqa: E402


class ShimTests(unittest.TestCase):
    def test_stub_shim_logs_fault_and_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = shim.generate(tmp, mode="stub", fault_call=1, crash_call=0, stub_kind="label:crash,docs")
            first = subprocess.run([str(binary), "-p"], input="#item: a\nhello", capture_output=True, text=True)
            self.assertEqual(first.returncode, 1)
            second = subprocess.run([str(binary), "-p"], input="#item: a\nhello", capture_output=True, text=True)
            self.assertEqual(second.returncode, 0)
            body = json.loads(second.stdout)
            self.assertIn(body["result"], ("crash", "docs"))
            calls = shim.read_calls(tmp)
            self.assertEqual([c["event"] for c in calls], ["fault", "call"])
            self.assertEqual(calls[1]["item"], "#item: a")


class MeasureTests(unittest.TestCase):
    def test_recovery_tokens_are_spend_beyond_one_success_per_item(self):
        usage = lambda n: {"input_tokens": n, "output_tokens": 0}
        calls = [{"seq": 1, "event": "call", "exit": 0, "result": "x", "item": "#item: a", "usage": usage(10), "ppid": 1, "start": 1},
                 {"seq": 2, "event": "crash", "item": "#item: b", "ppid": 1, "start": 2},
                 {"seq": 3, "event": "call", "exit": 0, "result": "x", "item": "#item: a", "usage": usage(10), "ppid": 2, "start": 4},
                 {"seq": 4, "event": "call", "exit": 0, "result": "x", "item": "#item: b", "usage": usage(7), "ppid": 2, "start": 5}]
        processes = [{"n": 1, "pid": 1, "start": 0, "end": 3, "wall": 3, "exit": -9, "outcome": "restart"},
                     {"n": 2, "pid": 2, "start": 3.5, "end": 6, "wall": 2.5, "exit": 0, "outcome": "complete"}]
        check = {"complete": True, "items_present": ["#item: a", "#item: b"], "items_expected": ["#item: a", "#item: b"], "duplicates": 0}
        m = measure.measures(calls, processes, check, fault_call=0, crash_call=2)
        self.assertEqual(m["tokens_recovery"], 10)
        self.assertEqual(m["tokens_total"], 27)
        self.assertEqual(m["work_lost"], 1)
        self.assertEqual(m["work_lost_detail"]["redone_items"], ["#item: a"])
        self.assertTrue(m["completed"])


class RunnerTests(unittest.TestCase):
    def run_cells(self, arms, extra=()):
        tmp = tempfile.mkdtemp(prefix="primordial-eval-test-")
        env = dict(os.environ, PYTHONPATH=str(LANGUAGE))
        env.pop("PRIMORDIAL_LIVE_TRIAL", None)
        proc = subprocess.run([sys.executable, "-m", "eval.run_eval", "--mode", "stub", "--tasks", "T1", "--arms", arms,
                               "--reps", "1", "--evidence", tmp, *extra], capture_output=True, text=True, env=env,
                              cwd=str(LANGUAGE.parent), timeout=600)
        self.assertEqual(proc.returncode, 0, proc.stdout[-2000:] + proc.stderr[-2000:])
        return Path(tmp), [json.loads(line) for line in proc.stdout.splitlines() if line.startswith("{")]

    def test_plain_python_arm_completes_through_fault_and_kill(self):
        evidence, rows = self.run_cells("Y")
        row = rows[0]
        self.assertTrue(row["completed"], row)
        self.assertEqual(row["side_effects_duplicated"], 0)
        self.assertEqual(row["work_lost"], 0)
        self.assertEqual(row["restarts"], 1)
        calls = shim.read_calls(evidence / "T1" / "Y" / "rep1")
        self.assertEqual([c["event"] for c in calls if c["event"] != "call"], ["fault", "crash"])
        result = json.loads((evidence / "T1" / "Y" / "rep1" / "result.json").read_text())
        self.assertNotIn(str(Path.home()), json.dumps(result))

    def test_primordial_arm_completes_through_fault_and_kill(self):
        # The guard for retry at restart (2026-11-04): before it, this cell was stuck at
        # E_EFFECT_UNCERTAIN on every restart (protocol amendment 1).
        evidence, rows = self.run_cells("P")
        row = rows[0]
        self.assertTrue(row["completed"], row)
        self.assertEqual(row["side_effects_duplicated"], 0)
        self.assertEqual(row["work_lost"], 0)
        self.assertEqual(row["tokens_recovery"], 0)
        self.assertEqual(row["restarts"], 1, row)  # the provider fault is re-issued in-process (B2 step 1); only the kill restarts
        calls = shim.read_calls(evidence / "T1" / "P" / "rep1")
        self.assertEqual([c["event"] for c in calls if c["event"] != "call"], ["fault", "crash"])
        self.assertEqual(row["calls_total"], 12)


if __name__ == "__main__":
    unittest.main()
