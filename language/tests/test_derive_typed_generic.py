# SPDX-License-Identifier: AGPL-3.0-or-later
"""Generic `derive_typed<T>(prompt: Artifact<Text>) -> Outcome<T>` parity tests across both
the Python reference engine and the compiled Rust AOT engine (closing Preprint §8 B1)."""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

LANGUAGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LANGUAGE))

from eval import shim  # noqa: E402
from primordial.capabilities import Capabilities  # noqa: E402
from primordial.concurrency import Budget  # noqa: E402
from primordial.frontend import Diagnostic  # noqa: E402
from primordial.general import check_source, load  # noqa: E402
from primordial.general_ir import encode  # noqa: E402
from primordial.general_runtime import execute_general, inspect_general, runtime_intrinsics  # noqa: E402
from primordial.lockfile import build_lock, write_lock  # noqa: E402
from primordial.native_backend import compile_program, verify_bytes  # noqa: E402
from primordial.providers import LocalCLIProvider, OfflineProvider, ProviderResult  # noqa: E402

EFFECTS = ["store.write", "store.read", "model.call"]

INVOICE_SRC = '''module main;
union Severity { Low, Medium, High }
union Verdict { Approved(I64), Rejected(Text) }
record LineItem { label: Text, cents: I64 }
record Invoice {
  vendor: Text,
  paid: Bool,
  severity: Severity,
  verdict: Verdict,
  items: List<LineItem>
}
task main(q: Text) -> Outcome<Invoice> effects [store.write, store.read, model.call] {
  return derive_typed<Invoice>(remember(q));
}
'''

GENERIC_BOX_SRC = '''module main;
record Box<T> { item: T }
task ask<T>(p: Artifact<Text>) -> Outcome<T> effects [store.write, store.read, model.call] {
  return derive_typed<T>(p);
}
task main(q: Text) -> Outcome<Box<I64>> effects [store.write, store.read, model.call] {
  return ask<Box<I64>>(remember(q));
}
'''

RECURSIVE_EXPR_SRC = '''module main;
union Expr { Lit(I64), Add(Expr, Expr) }
fn eval_expr(e: Expr) -> I64 {
  return match e {
    Lit(n) => n,
    Add(a, b) => eval_expr(a) + eval_expr(b)
  };
}
task main(q: Text) -> I64 effects [store.write, store.read, model.call] {
  return match derive_typed<Expr>(remember(q)) {
    Ok(e) => eval_expr(e),
    Err(_) => -1
  };
}
'''


class Scripted(OfflineProvider):
    identity = "derive-typed-generic-fixture-v1"

    def __init__(self, answers):
        self.answers = list(answers)
        self.prompts = []
        self.schemas = []

    def derive(self, text, **kw):
        self.prompts.append(text)
        self.schemas.append(kw.get("schema"))
        return ProviderResult(self.answers.pop(0), {"fixture": True})


class GenericDeriveTypedTests(unittest.TestCase):
    def test_static_rejection_of_opaque_handles(self):
        """Opaque types (Artifact, Recovery, Receipt, Child) are statically rejected anywhere
        inside `derive_typed<T>` by the type checker."""
        cases = [
            'module m; task main(q: Text) -> Outcome<Artifact<Text>> effects [store.write, store.read, model.call] { return derive_typed<Artifact<Text>>(remember(q)); }',
            'module m; task main(q: Text) -> Outcome<Receipt> effects [store.write, store.read, model.call] { return derive_typed<Receipt>(remember(q)); }',
            'module m; task main(q: Text) -> Outcome<List<Recovery<Text>>> effects [store.write, store.read, model.call] { return derive_typed<List<Recovery<Text>>>(remember(q)); }',
            'module m; record Wrap { h: Artifact<Text> } task main(q: Text) -> Outcome<Wrap> effects [store.write, store.read, model.call] { return derive_typed<Wrap>(remember(q)); }',
            'module m; union U { Hold(Child<Artifact<Text>>), Empty } task main(q: Text) -> Outcome<U> effects [store.write, store.read, model.call] { return derive_typed<U>(remember(q)); }',
        ]
        intr = runtime_intrinsics()
        for src in cases:
            with self.subTest(src=src[:60]):
                with self.assertRaises(Diagnostic) as ctx:
                    check_source(src, intrinsics=intr)
                self.assertEqual(ctx.exception.code, "E_TYPE")
                self.assertIn("opaque", ctx.exception.message.lower())

    @unittest.skipUnless(shutil.which("cargo"), "cargo required")
    def test_native_ir_verifier_rejects_forged_opaque_derive_typed(self):
        """The independent Rust IR verifier also rejects `derive_typed` over opaque handles."""
        ok_src = 'module m; task main(q: Text) -> Outcome<I64> effects [store.write, store.read, model.call] { return derive_typed<I64>(remember(q)); }'
        ir = json.loads(encode(check_source(ok_src, intrinsics=runtime_intrinsics())))
        # Forge the IR to change derive_typed<I64> -> derive_typed<Receipt>
        receipt_ty = {"name": "Receipt", "args": []}
        outcome_receipt = {"name": "Outcome", "args": [receipt_ty]}
        decl = ir["declarations"][0]
        decl["result"] = outcome_receipt
        decl["body"]["type"] = outcome_receipt
        call = decl["body"]["children"][0]
        call["type"] = outcome_receipt
        call["data"]["type_args"] = [receipt_ty]
        with self.assertRaises(Diagnostic) as ctx:
            verify_bytes(json.dumps(ir, sort_keys=True, separators=(",", ":")).encode("utf-8"))
        self.assertEqual(ctx.exception.code, "E_IR_TYPE")

    def test_reference_nested_record_union_list_validation_and_retry(self):
        """Nested records, nullary & payload unions, and lists validate strictly with zero coercion."""
        bad_float = json.dumps({"answer": {"vendor": "Acme", "paid": True, "severity": "High",
                                           "verdict": {"tag": "Approved", "values": [5.5]}, "items": []}})
        bad_extra = json.dumps({"answer": {"vendor": "Acme", "paid": True, "severity": "High",
                                           "verdict": {"tag": "Approved", "values": [550]}, "items": [], "extra": 1}})
        good = json.dumps({"answer": {
            "vendor": "Acme Corp",
            "paid": True,
            "severity": "High",
            "verdict": {"tag": "Approved", "values": [550]},
            "items": [{"label": "Widget", "cents": 350}, {"label": "Tax", "cents": 200}],
        }})
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "store.db"
            program = check_source(INVOICE_SRC, intrinsics=runtime_intrinsics())
            adapter = Scripted([bad_float, bad_extra, good])
            res = execute_general(program, {"q": "parse invoice"}, db, "inv-1",
                                  Capabilities.unrestricted_names(EFFECTS), adapter=adapter)
            expected_invoice = {
                "$type": "main::Invoice",
                "fields": {
                    "vendor": "Acme Corp",
                    "paid": True,
                    "severity": {"$type": "main::Severity", "tag": "High", "values": []},
                    "verdict": {"$type": "main::Verdict", "tag": "Approved", "values": [550]},
                    "items": [
                        {"$type": "main::LineItem", "fields": {"label": "Widget", "cents": 350}},
                        {"$type": "main::LineItem", "fields": {"label": "Tax", "cents": 200}},
                    ],
                },
            }
            self.assertEqual(res["result"], {"$type": "Outcome<main::Invoice>", "tag": "Ok", "values": [expected_invoice]})
            self.assertEqual(len(adapter.prompts), 3)
            # Schema passed to provider has exact JSON Schema structure for Invoice!
            schema = adapter.schemas[0]
            self.assertEqual(schema["required"], ["answer"])
            inv_schema = schema["properties"]["answer"]
            self.assertEqual(inv_schema["properties"]["severity"], {"type": "string", "enum": ["Low", "Medium", "High"]})
            self.assertIn("anyOf", inv_schema["properties"]["verdict"])
            # 2 invalid-answer retry markers journaled!
            state = inspect_general(db, "inv-1")
            self.assertEqual([json.loads(r["identity"])["kind"] for r in state["retries"]], ["invalid-answer", "invalid-answer"])
            # Replay makes ZERO model calls!
            adapter2 = Scripted([])
            res2 = execute_general(program, {"q": "parse invoice"}, db, "inv-1",
                                   Capabilities.unrestricted_names(EFFECTS), adapter=adapter2)
            self.assertEqual(res2["result"], res["result"])
            self.assertEqual(adapter2.prompts, [])

    def test_reference_exhaustion_returns_err_model_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "store.db"
            program = check_source(INVOICE_SRC, intrinsics=runtime_intrinsics())
            adapter = Scripted(["not json", '{"answer": 42}', '{"answer": {"vendor": "missing fields"}}'])
            res = execute_general(program, {"q": "bad"}, db, "inv-err",
                                  Capabilities.unrestricted_names(EFFECTS), adapter=adapter)
            self.assertEqual(res["result"], {"$type": "Outcome<main::Invoice>", "tag": "Err", "values": ["E_MODEL_SHAPE"]})
            state = inspect_general(db, "inv-err")
            self.assertEqual(len(state["retries"]), 2)
            receipt = json.loads(state["provider_receipts"][0]["body"])
            self.assertEqual(receipt["shape"], "Err")
            self.assertTrue(receipt["answer_artifact"].startswith("sha256:"))

    @unittest.skipUnless(shutil.which("cargo"), "cargo required")
    def test_native_and_reference_parity_and_cross_engine_replay(self):
        """Differential parity across Python reference and compiled Rust AOT for:
        1) Nested records + unions + lists (typed AOT dispatch)
        2) Generic wrapper function `ask<Box<I64>>` (erased fallback path)
        3) Recursive union `Expr` (`$defs`/`$ref` JSON Schema + evaluation)
        Plus cross-engine replay in BOTH directions (Python->Native and Native->Python) with 0 calls!"""
        intr = runtime_intrinsics()
        env = dict(os.environ, PYTHONPATH=str(LANGUAGE))
        good_invoice = json.dumps({"answer": {
            "vendor": "Northwind",
            "paid": False,
            "severity": "Medium",
            "verdict": {"tag": "Rejected", "values": ["duplicate PO"]},
            "items": [{"label": "Bolt", "cents": 99}],
        }})
        good_box = json.dumps({"answer": {"item": 42}})
        good_expr = json.dumps({"answer": {
            "tag": "Add",
            "values": [
                {"tag": "Lit", "values": [19]},
                {"tag": "Add", "values": [{"tag": "Lit", "values": [20]}, {"tag": "Lit", "values": [3]}]},
            ],
        }})
        cases = [
            ("invoice", INVOICE_SRC, ['{"answer": {"vendor": 123}}', good_invoice]),
            ("generic_box", GENERIC_BOX_SRC, ['{"answer": {"item": "42"}}', good_box]),
            ("rec_expr", RECURSIVE_EXPR_SRC, [good_expr]),
        ]
        with tempfile.TemporaryDirectory(prefix="primordial-derive-typed-") as tmp:
            root = Path(tmp)
            for name, src, answers in cases:
                with self.subTest(case=name):
                    src_path = root / f"{name}.prm"
                    src_path.write_text(src, encoding="utf-8")
                    program = load(src_path, root=root, intrinsics=intr)
                    lock_path = root / f"{name}.lock"
                    write_lock(build_lock(src_path, root=root, intrinsics=intr), lock_path)
                    binary = root / name
                    compile_program(program, binary, entry_path=f"{name}.prm", notices=False)

                    # One shared deterministic shim executable so adapter identity matches across both engines!
                    shim_dir = root / f"shim-{name}"
                    shim_bin = shim.generate(shim_dir, mode="stub", fault_call=0, crash_call=0, answers=answers)
                    nat_db = root / f"{name}-nat.db"
                    ref_db = root / f"{name}-ref.db"

                    # 1. Run compiled Rust binary into nat_db
                    proc = subprocess.run(
                        [str(binary), "--lock", str(lock_path), "--store", str(nat_db),
                         "--run-id", f"run-{name}", "--allow", "store.read,store.write,model.call",
                         "--inputs", json.dumps({"q": "extract"}),
                         "--provider", "generic_cli", "--provider-executable", str(shim_bin), "--json"],
                        capture_output=True, text=True, env=env, timeout=120,
                    )
                    self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                    nat_out = json.loads(proc.stdout)
                    calls_after_nat = [c for c in shim.read_calls(shim_dir) if c.get("event") == "call"]
                    self.assertEqual(len(calls_after_nat), len(answers))

                    # 2. Cross-engine replay: Python reference replays nat_db with ZERO model calls!
                    provider = LocalCLIProvider.generic_cli(executable=str(shim_bin), timeout=60, max_output=1048576)
                    ref_replay = execute_general(
                        program, {"q": "extract"}, nat_db, f"run-{name}",
                        Capabilities.unrestricted_names(EFFECTS), adapter=provider,
                    )
                    self.assertEqual(ref_replay["result"], nat_out["result"])
                    calls_after_ref_replay = [c for c in shim.read_calls(shim_dir) if c.get("event") == "call"]
                    self.assertEqual(len(calls_after_ref_replay), len(calls_after_nat), "Python replay must make 0 calls")

                    # 3. Fresh Python reference run into ref_db (with fresh shim) + Native replay with ZERO calls!
                    shim_dir2 = root / f"shim2-{name}"
                    shim_bin2 = shim.generate(shim_dir2, mode="stub", fault_call=0, crash_call=0, answers=answers)
                    provider2 = LocalCLIProvider.generic_cli(executable=str(shim_bin2), timeout=60, max_output=1048576)
                    ref_out = execute_general(
                        program, {"q": "extract"}, ref_db, f"run-{name}",
                        Capabilities.unrestricted_names(EFFECTS), adapter=provider2,
                    )
                    self.assertEqual(ref_out["result"], nat_out["result"])
                    calls_after_ref = [c for c in shim.read_calls(shim_dir2) if c.get("event") == "call"]
                    self.assertEqual(len(calls_after_ref), len(answers))

                    proc2 = subprocess.run(
                        [str(binary), "--lock", str(lock_path), "--store", str(ref_db),
                         "--run-id", f"run-{name}", "--allow", "store.read,store.write,model.call",
                         "--inputs", json.dumps({"q": "extract"}),
                         "--provider", "generic_cli", "--provider-executable", str(shim_bin2), "--json"],
                        capture_output=True, text=True, env=env, timeout=120,
                    )
                    self.assertEqual(proc2.returncode, 0, proc2.stdout + proc2.stderr)
                    nat_replay = json.loads(proc2.stdout)
                    self.assertEqual(nat_replay["result"], ref_out["result"])
                    calls_after_nat_replay = [c for c in shim.read_calls(shim_dir2) if c.get("event") == "call"]
                    self.assertEqual(len(calls_after_nat_replay), len(calls_after_ref), "Native replay must make 0 calls")

                    if name == "rec_expr":
                        self.assertEqual(nat_out["result"], 42)


if __name__ == "__main__":
    unittest.main()
