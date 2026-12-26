# SPDX-License-Identifier: AGPL-3.0-or-later
"""Verify `proofs/Durability.lean` and `proofs/check.py` against a real Lean 4 kernel."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

LANG = Path(__file__).resolve().parents[1]


def find_lean():
    override = os.environ.get("PRIMORDIAL_LEAN")
    if override and Path(override).is_file():
        return Path(override)
    pinned = Path("/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean")
    if pinned.is_file():
        return pinned
    elan_root = Path.home() / ".elan" / "toolchains"
    if elan_root.is_dir():
        for tc in sorted(elan_root.iterdir(), reverse=True):
            cand = tc / "bin" / "lean"
            if cand.is_file():
                return cand
    found = shutil.which("lean")
    return Path(found) if found else None


class DurabilityProofTests(unittest.TestCase):
    def test_durability_theorems_checked_by_real_lean_kernel(self):
        lean = find_lean()
        if lean is None:
            self.skipTest("Lean 4 toolchain not installed")
        result = subprocess.run(
            [sys.executable, str(LANG / "proofs" / "check.py"), "--lean", str(lean)],
            capture_output=True, text=True, timeout=90,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["status"], "checked")
        self.assertEqual(len(payload["checks"]), 6)
        dur = next(c for c in payload["checks"] if c["file"] == "Durability.lean")
        self.assertEqual(dur["exit_code"], 0)
        self.assertNotIn("sorryAx", dur["output"])
        self.assertNotIn("native_decide", dur["output"])
        for theorem in (
            "PrimordialDurability.foreign_at_most_once",
            "PrimordialDurability.replay_determinism_no_reexecution",
            "PrimordialDurability.live_holder_no_duplicate_model_call",
            "PrimordialDurability.call_budget_soundness",
            "PrimordialDurability.detached_call_zero_loss",
            "PrimordialDurability.outbox_exact_once_publication",
            "PrimordialDurability.typed_boundary_soundness",
            "PrimordialDurability.foreign_never_model_retried",
            "PrimordialDurability.events_append_only_monotonic",
        ):
            self.assertIn(theorem, dur["output"])

        auth = next(c for c in payload["checks"] if c["file"] == "Authority.lean")
        self.assertEqual(auth["exit_code"], 0)
        self.assertNotIn("sorryAx", auth["output"])
        self.assertNotIn("native_decide", auth["output"])
        for theorem in (
            "PrimordialAuthority.execution_requires_grant",
            "PrimordialAuthority.ungranted_cannot_execute",
            "PrimordialAuthority.delegation_nonwidening",
            "PrimordialAuthority.repeated_delegation_nonwidening",
            "PrimordialAuthority.descendant_execution_requires_root_grant",
            "PrimordialAuthority.role_delegation_nonwidening",
            "PrimordialAuthority.board_withheld_no_oracle",
        ):
            self.assertIn(theorem, auth["output"])

        swarm = next(c for c in payload["checks"] if c["file"] == "Swarm.lean")
        self.assertEqual(swarm["exit_code"], 0)
        self.assertNotIn("sorryAx", swarm["output"])
        self.assertNotIn("native_decide", swarm["output"])
        for theorem in (
            "PrimordialSwarm.child_address_prefix_disjoint",
            "PrimordialSwarm.parallel_foreign_at_most_once",
            "PrimordialSwarm.swarm_budget_conservation",
            "PrimordialSwarm.board_append_only_monotonic",
            "PrimordialSwarm.dual_bilattice_laws",
            "PrimordialSwarm.taskgroup_zero_orphan",
        ):
            self.assertIn(theorem, swarm["output"])


if __name__ == "__main__":
    unittest.main()
