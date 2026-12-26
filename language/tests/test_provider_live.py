# SPDX-License-Identifier: AGPL-3.0-or-later
"""Opt-in live integration; excluded from offline acceptance counts."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(os.environ.get("PRIMORDIAL_LIVE_TRIAL") == "1",
                     "Real subscription provider test requires explicit PRIMORDIAL_LIVE_TRIAL=1")
class ProviderLiveTests(unittest.TestCase):
    def test_real_subscription_crash_recovery(self):
        language = Path(__file__).resolve().parents[1]
        # Keep both failed and successful live journals for independent review.
        output = (Path(os.environ["PRIMORDIAL_LIVE_OUTPUT"]) if "PRIMORDIAL_LIVE_OUTPUT" in os.environ
                  else Path(tempfile.mkdtemp(prefix="primordial-live-test-")) / "evidence")
        result = subprocess.run([sys.executable, str(language / "live-trials/run_trial.py"),
            "--live", "--output", str(output)], capture_output=True,
            text=True, timeout=240)
        print("Live trial evidence:", output)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
