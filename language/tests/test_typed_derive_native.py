# SPDX-License-Identifier: AGPL-3.0-or-later
"""Typed model results on the compiled engine, driven through the eval shim in stub mode with
scripted answers: the same contract as test_typed_derive.py on the reference."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

LANGUAGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LANGUAGE))

from eval import shim  # noqa: E402
from primordial.general_runtime import inspect_general  # noqa: E402

I64 = 'module main; task main(q: Text) -> Outcome<I64> effects [store.write, store.read, model.call] { return derive_i64(remember(q)); }'
CHOICE = 'module main; task main(q: Text) -> Outcome<Text> effects [store.write, store.read, model.call] { return derive_choice(remember(q), ["crash", "docs", "perf"]); }'
DERIVE = 'module main; task main(q: Text) -> Text effects [store.write, store.read, model.call] { return artifact_text(derive(remember(q))); }'


@unittest.skipUnless(shutil.which("cargo"), "cargo not installed")
class NativeTypedDeriveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="primordial-typed-native-")
        cls.root = Path(cls.tmp.name)
        cls.env = dict(os.environ, PYTHONPATH=str(LANGUAGE))
        cls.binaries, cls.locks = {}, {}
        for name, source in (("i64", I64), ("choice", CHOICE), ("derive", DERIVE)):
            src = cls.root / f"{name}.prm"
            src.write_text(source + "\n")
            for command, output in (("compile", cls.root / name), ("lock", cls.root / f"{name}.lock")):
                proc = subprocess.run([sys.executable, "-m", "primordial", command, str(src), "--root", str(cls.root), "--output", str(output), "--json"],
                                      capture_output=True, text=True, env=cls.env, timeout=600)
                if proc.returncode:
                    raise AssertionError(f"{command} {name}: {proc.stdout}{proc.stderr}")
            cls.binaries[name], cls.locks[name] = cls.root / name, cls.root / f"{name}.lock"

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_native(self, name, where, answers, budget=None, run_id="run", reuse=None):
        where.mkdir(exist_ok=True)
        # The provider identity pins the executable's bytes, so a replay reuses the run's shim.
        bin_ = reuse or shim.generate(where / f"shim-{run_id}-{len(list(where.iterdir()))}", mode="stub", fault_call=0, crash_call=0, answers=answers)
        argv = [str(self.binaries[name]), "--lock", str(self.locks[name]), "--store", str(where / "store.sqlite"), "--run-id", run_id,
                "--allow", "store.read,store.write,model.call", "--inputs", json.dumps({"q": "question"}),
                "--provider", "generic_cli", "--provider-executable", str(bin_), "--json"]
        if budget:
            argv += ["--max-calls", str(budget)]
        proc = subprocess.run(argv, capture_output=True, text=True, env=self.env, timeout=120)
        body = json.loads(proc.stdout) if proc.stdout.strip() else {}
        calls = [c for c in shim.read_calls(bin_.parent.parent) if c.get("event") == "call"]
        self.last_shim = bin_
        return proc.returncode, body, calls

    def test_invalid_answers_are_reissued_then_typed(self):
        where = self.root / "a"
        code, body, calls = self.run_native("i64", where, ["3.50 + 2.00 = 5.50 → 550\n\n550", "550 cents", "550"])
        self.assertEqual(code, 0, body)
        self.assertEqual(body["result"], {"$type": "Outcome<I64>", "tag": "Ok", "values": [550]})
        self.assertEqual(len(calls), 3)
        state = inspect_general(where / "store.sqlite", "run")
        self.assertEqual([json.loads(r["identity"])["kind"] for r in state["retries"]], ["invalid-answer", "invalid-answer"])
        self.assertEqual(state["uncertain"], [])
        receipt = json.loads(state["provider_receipts"][0]["body"])
        self.assertEqual(receipt["shape"], "Ok")
        self.assertTrue(receipt["answer_artifact"].startswith("sha256:"))
        # Replay: no call, same typed value.
        code, body, calls = self.run_native("i64", where, ["99"], reuse=self.last_shim)
        self.assertEqual(body["result"]["values"], [550], body)
        self.assertEqual(len(calls), 3, "replay made a call")

    def test_exhausted_bound_is_err_and_budget_counts_reissues(self):
        where = self.root / "b"
        code, body, calls = self.run_native("i64", where, ["one", "two", "three"])
        self.assertEqual(code, 0, body)
        self.assertEqual(body["result"], {"$type": "Outcome<I64>", "tag": "Err", "values": ["E_MODEL_SHAPE"]})
        state = inspect_general(where / "store.sqlite", "run")
        self.assertEqual(len(state["retries"]), 2, "two re-issue markers; the last rejected answer is in the receipt")
        self.assertEqual(json.loads(state["provider_receipts"][0]["body"])["reason"], "not a single integer")
        where2 = self.root / "c"
        code, body, calls = self.run_native("i64", where2, ["x", "y", "z"], budget=2)
        self.assertEqual(code, 1, body)
        self.assertEqual((body.get("error") or body.get("diagnostic"))["code"], "E_BUDGET")
        where3 = self.root / "c3"
        code, body, calls = self.run_native("i64", where3, ["x", "y", "z"], budget=3)
        self.assertEqual(code, 0, body)
        self.assertEqual(body["result"]["tag"], "Err", "a budget of three completes with Err: the final answer costs nothing")

    def test_one_provider_fault_is_reissued_within_a_budget_of_two(self):
        # VAL-E-LIVE r3 attempt 1's case on the binary: one injected exit, budget two, completes.
        where = self.root / "e"
        where.mkdir(exist_ok=True)
        bin_ = shim.generate(where / "shim-fault", mode="stub", fault_call=1, crash_call=0, answers=["42", "42"])
        argv = [str(self.binaries["i64"]), "--lock", str(self.locks["i64"]), "--store", str(where / "store.sqlite"), "--run-id", "run",
                "--allow", "store.read,store.write,model.call", "--inputs", json.dumps({"q": "question"}),
                "--provider", "generic_cli", "--provider-executable", str(bin_), "--max-calls", "2", "--json"]
        proc = subprocess.run(argv, capture_output=True, text=True, env=self.env, timeout=120)
        body = json.loads(proc.stdout)
        self.assertEqual(proc.returncode, 0, body)
        self.assertEqual(body["result"]["values"], [42])
        state = inspect_general(where / "store.sqlite", "run")
        self.assertEqual([json.loads(r["identity"])["kind"] for r in state["retries"]], ["provider-fault"])

    def test_invalid_answer_bound_zero_is_err_at_once_on_the_binary(self):
        where = self.root / "f"
        where.mkdir(exist_ok=True)
        bin_ = shim.generate(where / "shim-zero", mode="stub", fault_call=0, crash_call=0, answers=["nope", "7"])
        argv = [str(self.binaries["i64"]), "--lock", str(self.locks["i64"]), "--store", str(where / "store.sqlite"), "--run-id", "run",
                "--allow", "store.read,store.write,model.call", "--inputs", json.dumps({"q": "question"}),
                "--provider", "generic_cli", "--provider-executable", str(bin_), "--max-invalid-answers", "0", "--json"]
        proc = subprocess.run(argv, capture_output=True, text=True, env=self.env, timeout=120)
        body = json.loads(proc.stdout)
        self.assertEqual(proc.returncode, 0, body)
        self.assertEqual(body["result"]["tag"], "Err")
        self.assertEqual(len([c for c in shim.read_calls(where / "shim-zero") if c.get("event") == "call"]), 1)

    def test_binary_passes_the_schema_and_accepts_the_structured_answer(self):
        where = self.root / "g"
        code, body, calls = self.run_native("i64", where, ['{"answer": 550}'])
        self.assertEqual(code, 0, body)
        self.assertEqual(body["result"]["values"], [550])
        argv = calls[0]["argv"]
        self.assertIn("--json-schema", argv)
        self.assertEqual(json.loads(argv[argv.index("--json-schema") + 1])["properties"]["answer"], {"type": "integer"})
        self.assertEqual(argv[-1], "-p")

    def test_a_provider_fault_does_not_consume_an_invalid_answer_slot_on_the_binary(self):
        where = self.root / "h"
        where.mkdir(exist_ok=True)
        bin_ = shim.generate(where / "shim-mix", mode="stub", fault_call=2, crash_call=0, answers=["x", "", "7"])
        argv = [str(self.binaries["i64"]), "--lock", str(self.locks["i64"]), "--store", str(where / "store.sqlite"), "--run-id", "run",
                "--allow", "store.read,store.write,model.call", "--inputs", json.dumps({"q": "question"}),
                "--provider", "generic_cli", "--provider-executable", str(bin_), "--max-invalid-answers", "1", "--json"]
        proc = subprocess.run(argv, capture_output=True, text=True, env=self.env, timeout=120)
        body = json.loads(proc.stdout)
        self.assertEqual(proc.returncode, 0, body)
        self.assertEqual(body["result"]["values"], [7])
        kinds = [json.loads(r["identity"])["kind"] for r in inspect_general(where / "store.sqlite", "run")["retries"]]
        self.assertEqual(kinds, ["invalid-answer", "provider-fault"])

    def test_trimming_on_the_binary_is_the_language_whitespace_set(self):
        where = self.root / "i"
        code, body, calls = self.run_native("i64", where, ["\x1f7", " \t7\r\n"])
        self.assertEqual(code, 0, body)
        self.assertEqual(body["result"]["values"], [7])
        kinds = [json.loads(r["identity"])["kind"] for r in inspect_general(where / "store.sqlite", "run")["retries"]]
        self.assertEqual(kinds, ["invalid-answer"], "the control character is not whitespace on either engine")

    def test_a_provider_fault_under_an_exhausted_budget_is_e_budget_on_the_binary(self):
        where = self.root / "j"
        where.mkdir(exist_ok=True)
        bin_ = shim.generate(where / "shim-b1", mode="stub", fault_call=1, crash_call=0, answers=["7", "7"])
        argv = [str(self.binaries["i64"]), "--lock", str(self.locks["i64"]), "--store", str(where / "store.sqlite"), "--run-id", "run",
                "--allow", "store.read,store.write,model.call", "--inputs", json.dumps({"q": "question"}),
                "--provider", "generic_cli", "--provider-executable", str(bin_), "--max-calls", "1", "--json"]
        proc = subprocess.run(argv, capture_output=True, text=True, env=self.env, timeout=120)
        body = json.loads(proc.stdout)
        self.assertEqual(proc.returncode, 1, body)
        self.assertEqual((body.get("error") or body.get("diagnostic"))["code"], "E_BUDGET")

    def test_a_non_object_provider_receipt_is_wrapped_like_the_reference(self):
        # Review 3, F2: the stub provider's null receipt is journaled as {"observation": null} on both engines.
        where = self.root / "k"
        where.mkdir(exist_ok=True)
        argv = [str(self.binaries["derive"]), "--lock", str(self.locks["derive"]), "--store", str(where / "store.sqlite"), "--run-id", "run",
                "--allow", "store.read,store.write,model.call", "--inputs", json.dumps({"q": "hello"}), "--provider", "stub", "--json"]
        proc = subprocess.run(argv, capture_output=True, text=True, env=self.env, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stdout)
        body = json.loads(inspect_general(where / "store.sqlite", "run")["provider_receipts"][0]["body"])
        self.assertEqual(body, {"observation": None})

    def test_choice_matches_case_insensitively(self):
        where = self.root / "d"
        code, body, calls = self.run_native("choice", where, ["wrong-output", "DOCS"])
        self.assertEqual(code, 0, body)
        self.assertEqual(body["result"]["values"], ["docs"])
        self.assertTrue(calls[0]["prompt_chars"] > 0)


if __name__ == "__main__":
    unittest.main()
