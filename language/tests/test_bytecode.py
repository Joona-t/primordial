# SPDX-License-Identifier: AGPL-3.0-or-later
"""Independent native/Python validation over valid and deliberately damaged IR."""

import json
import os
from pathlib import Path
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))
from primordial.bytecode import MAGIC, lower, verify
from primordial.frontend import Diagnostic, check


def make_ir(instructions, effects=15):
    return MAGIC + bytes([effects]) + struct.pack("<H", len(instructions)) + b"".join(instructions)


def text(value):
    raw = value.encode("utf-8")
    return b"\0" + struct.pack("<I", len(raw)) + raw


def ref(slot):
    return b"\1" + struct.pack("<H", slot)


def op(code, args=(), required=0):
    return bytes([code, required, len(args)]) + b"".join(args)


def malformed():
    remember = op(0, [text("x")])
    return [
        b"", b"PRM\0", make_ir([]),
        make_ir([remember, op(7, [ref(0)])], effects=0),
        make_ir([remember, op(7, [ref(0)])], effects=255),
        make_ir([remember, op(7, [ref(1)])]),
        make_ir([remember, op(2, [ref(0)]), op(7, [ref(0)])]),
        make_ir([remember, op(3, [ref(0)]), op(7, [ref(1)])]),
        make_ir([remember, op(2, [ref(0)], required=1), op(7, [ref(1)])]),
        make_ir([remember, op(7, [ref(0)]), op(6)]),
        make_ir([op(6), op(7, [ref(0)])]),
        make_ir([remember, op(7, [text("x")])]),
        make_ir([op(5, [text("unknown"), text("\u001c")]), op(7, [ref(0)])]),
        make_ir([op(5, [text("fabricated"), text("reason")]), op(7, [ref(0)])]),
        make_ir([op(0, [b"\0\1\0\0\0\xff"]), op(7, [ref(0)])]),
        make_ir([op(0, [b"\0\xff\xff\xff\xff"]), op(7, [ref(0)])]),
        make_ir([op(255)]),
        make_ir([op(0, [text("x")], required=2), op(7, [ref(0)])]),
        make_ir([remember, op(7, [ref(0)])]) + b"trailing",
    ]


class BytecodeTests(unittest.TestCase):
    def test_compiler_output_is_deterministic(self):
        program = check((LANGUAGE / "examples/remembrance.prm").read_text())
        self.assertEqual(lower(program), lower(program))
        self.assertEqual(verify(lower(program))["steps"], 8)

    def test_malformed_ir_rejected(self):
        for data in malformed():
            with self.subTest(data=data):
                with self.assertRaises(Diagnostic) as caught:
                    verify(data)
                self.assertEqual(caught.exception.code, "E_IR")

    def test_all_prefix_truncations_rejected(self):
        data = lower(check((LANGUAGE / "examples/remembrance.prm").read_text()))
        for end in range(len(data)):
            with self.subTest(end=end):
                with self.assertRaises(Diagnostic):
                    verify(data[:end])

    def test_compile_cli_and_exclusive_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.pir"
            env = dict(os.environ, PYTHONPATH=str(LANGUAGE))
            args = [sys.executable, "-m", "primordial", "compile",
                    str(LANGUAGE / "examples/remembrance.prm"), "--output", str(path), "--json"]
            compiled = subprocess.run(args, env=env, capture_output=True, text=True, timeout=15)
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            self.assertEqual(json.loads(compiled.stdout)["status"], "compiled")
            original = path.read_bytes()
            again = subprocess.run(args, env=env, capture_output=True, text=True, timeout=15)
            self.assertEqual(again.returncode, 1)
            self.assertEqual(path.read_bytes(), original)
            verified = subprocess.run([sys.executable, "-m", "primordial", "verify", str(path), "--json"],
                                      env=env, capture_output=True, text=True, timeout=15)
            self.assertEqual(verified.returncode, 0)


@unittest.skipUnless(shutil.which("rustc"), "Rust compiler required for independent native conformance")
class NativeConformanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.binary = Path(cls.tmp.name) / "primordial-check"
        built = subprocess.run(["rustc", "--edition=2021", "-D", "warnings", "-O",
                                str(LANGUAGE / "native/checker.rs"), "-o", str(cls.binary)],
                               capture_output=True, text=True, timeout=60)
        if built.returncode:
            cls.tmp.cleanup()
            raise AssertionError(built.stderr)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def native_accepts(self, data):
        path = Path(self.tmp.name) / "case.pir"
        path.write_bytes(data)
        result = subprocess.run([str(self.binary), str(path)], capture_output=True, text=True, timeout=5)
        self.assertIn(result.returncode, [0, 1], result.stderr)
        obj = json.loads(result.stdout)
        self.assertEqual(obj["status"], "verified" if result.returncode == 0 else "error")
        return result.returncode == 0

    def test_valid_programs(self):
        for state in ("unknown", "withheld", "deleted", "pruned_recoverable"):
            source = f'task test effects [] {{ let x = absent("{state}", "🜂"); return x; }}'
            self.assertTrue(self.native_accepts(lower(check(source))))
        self.assertTrue(self.native_accepts(lower(check((LANGUAGE / "examples/remembrance.prm").read_text()))))

    def test_native_rejects_semantically_invalid_ir(self):
        for data in malformed():
            with self.subTest(data=data):
                self.assertFalse(self.native_accepts(data))

    def test_seeded_mutations_and_truncations_agree(self):
        original = lower(check((LANGUAGE / "examples/remembrance.prm").read_text()))
        rng = random.Random(20261026)
        cases = [original[:end] for end in range(len(original))]
        for _ in range(200):
            mutant = bytearray(original)
            for _ in range(rng.randint(1, 4)):
                mutant[rng.randrange(len(mutant))] = rng.randrange(256)
            cases.append(bytes(mutant))
        for index, data in enumerate(cases):
            with self.subTest(index=index):
                try:
                    verify(data)
                    accepted = True
                except Diagnostic:
                    accepted = False
                self.assertEqual(self.native_accepts(data), accepted)


if __name__ == "__main__":
    unittest.main()
