# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tripwire for the model-call reserve path: its cost per call must not grow with the number of
calls already journaled in the run. On 2026-11-04 a port summed an `attempts` field by parsing
every intent row on every reserve; each intent carries the run identity with its inputs, so the
quiet republish timed `durable-n1000` out at 60 s (VALIDATION.md). This test runs 240 model calls
in one program with a large input, with the offline stub adapter, and compares the wall time of
the last 60 calls with the first 60: a quadratic path makes the ratio climb past 3 long before
240 calls. It is a tripwire with a generous bound, not a benchmark; nothing here is a timing claim.
Proved on the past mistake (2026-11-04, this machine): with the parsed-sum check reinstated the
ratio was 3.87 (first 60 calls 1.68 s, last 60 6.48 s) and the test failed; with the row count it
passes."""
import sys
import tempfile
import time
import unittest
from pathlib import Path

LANGUAGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LANGUAGE))

from primordial.capabilities import Capabilities  # noqa: E402
from primordial.concurrency import Budget  # noqa: E402
from primordial.general import check_source  # noqa: E402
from primordial.general_runtime import execute_general, runtime_intrinsics  # noqa: E402
from primordial.providers import OfflineProvider, ProviderResult  # noqa: E402

CALLS = 240
SOURCE = '''module main;
task go(items: List<Text>, i: I64, acc: I64) -> I64 effects [store.write, store.read, model.call] {
  return if i == list_len<Text>(items) {
    return acc;
  } else {
    let a = derive(remember(items[i]));
    return go(items, i + 1, acc + 1);
  };
}
task main(items: List<Text>) -> I64 effects [store.write, store.read, model.call] { return go(items, 0, 0); }
'''


class Timing(OfflineProvider):
    identity = "reserve-scaling-fixture-v1"

    def __init__(self):
        self.marks = []

    def derive(self, text, **kw):
        self.marks.append(time.perf_counter())
        return ProviderResult("ok", {"fixture": True})


class ReserveScalingTests(unittest.TestCase):
    def test_reserve_cost_does_not_grow_with_journaled_calls(self):
        adapter = Timing()
        program = check_source(SOURCE, intrinsics=runtime_intrinsics())
        # A large input makes the run identity, and so every intent row, large: the shape that
        # made the parsed-sum version quadratic in practice.
        items = ["x" * 2000 + str(i) for i in range(CALLS)]
        with tempfile.TemporaryDirectory() as tmp:
            start = time.perf_counter()
            result = execute_general(program, {"items": items}, Path(tmp) / "store.sqlite", "run",
                                     Capabilities.unrestricted_names(["store.write", "store.read", "model.call"]),
                                     adapter=adapter, budget=Budget(calls=CALLS + 1), fuel=5_000_000)
            total = time.perf_counter() - start
        self.assertEqual(result["result"], CALLS)
        self.assertEqual(len(adapter.marks), CALLS)
        first = adapter.marks[60] - adapter.marks[0]
        last = adapter.marks[CALLS - 1] - adapter.marks[CALLS - 61]
        self.assertLess(last / max(first, 1e-6), 3.0, "reserve cost grew with the journal: first 60 calls %.3fs, last 60 %.3fs" % (first, last))
        self.assertLess(total, 60.0, "240 stub model calls took %.1fs" % total)


if __name__ == "__main__":
    unittest.main()
