# SPDX-License-Identifier: AGPL-3.0-or-later
"""One corpus of malformed lock documents, fed to both engines (S13 of `validation/simplicity_revalidation_r2`).

`design/lockfile.md`, "Integrity checks, one list", numbers every statement either engine makes about a lock document in
the order the reference makes them. Every numbered check has at least one document here, or in
`test_native_perf.LockEntryParity` / `LockModuleStatements` where a row already existed, that provokes exactly it; both
engines must answer with the same code and message, exit status 1, no traceback, no store and no binary written. The
documented differences (the OS text after `Lockfile cannot be read: `; the set statement where the reference reads the
disk; `bytes` beyond u64) are pinned as differences. The findings of the round (F1–F3 in the list) were held by
`expectedFailure` tests that assert the rule, so a change on either side is a test result, not a validator finding;
F1 (2026-10-31) and F3 (2026-10-31) are closed and their rows pass, F2 still expects failure.
One binary is compiled per class, with `compile --lock`, so the valid lock passes that surface too.
"""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from test_native_perf import cli, diagnostic_of  # noqa: E402  (the reference CLI as a process; code and message of a diagnostic)
from primordial.lockfile import canonical, sha256  # noqa: E402

MIB = 1024 * 1024


def binary(*args):
    """The compiled binary as a process; returns (exit status, last JSON line or None, stderr), like `cli`."""
    done = subprocess.run([str(arg) for arg in args], capture_output=True, text=True, timeout=120)
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    try:
        body = json.loads(lines[-1]) if lines else None
    except ValueError:
        body = None
    return done.returncode, body, done.stderr


def nested(depth):
    """`[[[...]]]` of the given depth, a value no engine examines when it stands in `imports`."""
    value = []
    for _ in range(depth - 1):
        value = [value]
    return value


def invalid(message):
    return ("error", "E_LOCK_INVALID", message)


@unittest.skipUnless(shutil.which("cargo"), "Rust toolchain required")
class LockCorpus(unittest.TestCase):
    MAIN = 'module main; import util; task main(x: I64) -> I64 effects[] { return util::twice(x); }\n'
    UTIL = 'module util; import data; fn twice(x: I64) -> I64 { return x + x + data::zero(); }\n'
    DATA = 'module data; fn zero() -> I64 { return 0; }\n'

    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp(prefix="lock-corpus-"))
        for name, text in (("main", cls.MAIN), ("util", cls.UTIL), ("data", cls.DATA)):
            (cls.root / f"{name}.prm").write_text(text, encoding="utf-8")
        cls.lock = cls.root / "main.lock"
        rc, body, err = cli("lock", str(cls.root / "main.prm"), "--json", "--output", str(cls.lock))
        assert rc == 0, (body, err)
        cls.binary = cls.root / "main"
        rc, body, err = cli("compile", str(cls.root / "main.prm"), "--json", "--output", str(cls.binary), "--no-notices", "--lock", str(cls.lock))
        assert rc == 0, (body, err)
        cls.base = json.loads(cls.lock.read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    # ---- documents

    def relocked(self, mutate):
        """The valid lock after `mutate(document)`, with `lock_hash` recomputed, so only the mutated statement can refuse it."""
        document = json.loads(json.dumps(self.base))
        mutate(document)
        body = {key: value for key, value in document.items() if key != "lock_hash"}
        document["lock_hash"] = sha256(canonical(body).encode("utf-8"))
        return document

    @staticmethod
    def module(name, **fields):
        def mutate(document):
            document["modules"][name].update(fields)
        return mutate

    @staticmethod
    def top(**fields):
        def mutate(document):
            document.update(fields)
        return mutate

    def write(self, name, data):
        path = self.root / f"{name}.lock"
        if isinstance(data, bytes):
            path.write_bytes(data)
        elif isinstance(data, str):
            path.write_text(data, encoding="utf-8")
        else:
            path.write_text(canonical(data) + "\n", encoding="utf-8")
        return path

    # ---- engines

    def paths(self, name):
        return self.root / f"ref-{name}.sqlite", self.root / f"nat-{name}.sqlite", self.root / f"bin-{name}"

    def both(self, name, data):
        """Both engines run the program under the document with a fresh store each; returns both answers and the lock path."""
        lock = data if isinstance(data, Path) else self.write(name, data)
        store_ref, store_nat, out = self.paths(name)
        for path in (store_ref, store_nat, out):
            if path.exists():
                path.unlink()
        reference = cli("run", str(self.root / "main.prm"), "--json", "--inputs", '{"x": 3}', "--lock", str(lock),
                        "--store", str(store_ref), "--run-id", "corpus")
        native = binary(self.binary, "--json", "--inputs", '{"x": 3}', "--lock", lock, "--store", store_nat, "--run-id", "corpus")
        return reference, native, lock

    def assert_refused(self, name, data, expected, native_expected=None):
        """One document, one statement: the same code and message from both engines (or the stated native answer), exit 1,
        no traceback, no store; and the reference's `compile --lock` refuses it the same way before Cargo, writing no binary."""
        (rc, reference, err), (nrc, native, nerr), lock = self.both(name, data)
        store_ref, store_nat, out = self.paths(name)
        self.assertEqual(diagnostic_of(reference), expected, (name, reference, err))
        self.assertEqual(diagnostic_of(native), native_expected or expected, (name, native, nerr))
        self.assertEqual((rc, nrc), (1, 1), name)
        self.assertNotIn("Traceback", err, name)
        self.assertNotIn("panicked", nerr, name)
        self.assertFalse(store_ref.exists() or store_nat.exists(), (name, "a refused lock must not create a store"))
        crc, compiled, cerr = cli("compile", str(self.root / "main.prm"), "--json", "--output", str(out), "--no-notices", "--lock", str(lock))
        self.assertEqual(diagnostic_of(compiled), expected, (name, compiled, cerr))
        self.assertEqual(crc, 1, name)
        self.assertFalse(out.exists(), (name, "a refused lock must not reach Cargo"))

    def assert_rows(self, rows):
        for name, data, expected in rows:
            with self.subTest(check=name):
                self.assert_refused(name, data, expected)

    def assert_completes(self, name, data):
        (rc, reference, err), (nrc, native, nerr), _ = self.both(name, data)
        store_ref, store_nat, _ = self.paths(name)
        self.assertEqual((rc, reference.get("status"), reference.get("result")), (0, "complete", 6), (name, reference, err))
        self.assertEqual((nrc, native.get("status"), native.get("result")), (0, "complete", 6), (name, native, nerr))
        self.assertTrue(store_ref.exists() and store_nat.exists(), name)

    # ---- the control and the checks, numbered as in design/lockfile.md

    def test_00_own_lockfile_completes_on_both_engines(self):
        self.assert_completes("control", self.lock)

    def test_01_unreadable_lockfile_is_E_LOCK_MISSING_with_each_engines_os_text(self):
        """Documented difference 1: the prefix is shared, the text after it is Python's or Rust's OS error."""
        for name, lock in (("absent", self.root / "absent.lock"), ("directory", self.root)):
            with self.subTest(check=name):
                (rc, reference, err), (nrc, native, nerr), _ = self.both(name, lock)
                for engine, body in (("reference", reference), ("native", native)):
                    status, code, message = diagnostic_of(body)
                    self.assertEqual((status, code), ("error", "E_LOCK_MISSING"), (engine, body))
                    self.assertTrue(message.startswith("Lockfile cannot be read: "), (engine, message))
                self.assertEqual((rc, nrc), (1, 1))
                self.assertNotIn("Traceback", err)
                store_ref, store_nat, _ = self.paths(name)
                self.assertFalse(store_ref.exists() or store_nat.exists())

    def test_02_size_limit(self):
        self.assert_rows([
            ("four-mib-plus-one", b" " * (4 * MIB + 1), invalid("Lockfile exceeds 4 MiB")),
            ("four-mib-exactly", b" " * (4 * MIB), invalid("Lockfile is not valid JSON")),
        ])

    def test_03_not_json(self):
        text = canonical(self.base)
        self.assert_rows([
            ("empty", b"", invalid("Lockfile is not valid JSON")),
            ("unterminated", b"{not json", invalid("Lockfile is not valid JSON")),
            ("invalid-utf8", b"\xff\xfe{}", invalid("Lockfile is not valid JSON")),
            ("bom", "﻿".encode("utf-8") + text.encode("utf-8"), invalid("Lockfile is not valid JSON")),
            ("trailing-bytes", text + "\nx", invalid("Lockfile is not valid JSON")),
        ])

    def test_04_not_an_object(self):
        self.assert_rows([
            ("array", "[" + canonical(self.base) + "]", invalid("Lockfile must be a JSON object")),
            ("string", '"x"', invalid("Lockfile must be a JSON object")),
            ("null", "null", invalid("Lockfile must be a JSON object")),
        ])

    def test_05_schema(self):
        def without(key):
            def mutate(document):
                del document[key]
            return mutate
        schema = ("error", "E_LOCK_SCHEMA", "Unsupported lockfile schema")
        self.assert_rows([
            ("schema-other", self.relocked(self.top(schema="primordial-lock-0")), schema),
            ("schema-absent", self.relocked(without("schema")), schema),
            ("schema-number", self.relocked(self.top(schema=1)), schema),
            ("schema-before-semantics", self.relocked(self.top(schema="x", semantics="y")), schema),
        ])

    def test_06_semantics(self):
        def without(key):
            def mutate(document):
                del document[key]
            return mutate
        semantics = ("error", "E_LOCK_SCHEMA", "Lockfile semantics do not match this implementation")
        self.assert_rows([
            ("semantics-other", self.relocked(self.top(semantics="primordial-general-0")), semantics),
            ("semantics-absent", self.relocked(without("semantics")), semantics),
            ("semantics-before-fields", self.relocked(self.top(semantics="y", extra=1)), semantics),
        ])

    def test_07_field_set(self):
        def without(key):
            def mutate(document):
                del document[key]
            return mutate
        fields = invalid("Lockfile has unexpected or missing fields")
        unhashed = {**self.base, "extra": 1, "closure_hash": "0" * 64}  # the stale hash is judged after the key set
        self.assert_rows([
            ("extra-field", self.relocked(self.top(extra=1)), fields),
            ("modules-absent", self.relocked(without("modules")), fields),
            ("lock-hash-absent", {key: value for key, value in self.base.items() if key != "lock_hash"}, fields),
            ("fields-before-hash", unhashed, fields),
        ])

    def test_08_lock_hash(self):
        mismatch = invalid("Lockfile hash does not match its content")
        text = canonical(self.base)
        true_hash, zero = self.base["closure_hash"], "0" * 64
        duplicate = text.replace(f'"closure_hash":"{true_hash}"', f'"closure_hash":"{true_hash}","closure_hash":"{zero}"')
        self.assert_rows([
            ("hash-stale", {**self.base, "closure_hash": zero}, mismatch),
            ("hash-number", {**self.base, "lock_hash": 5}, mismatch),
            ("hash-upper-case", {**self.base, "lock_hash": self.base["lock_hash"].upper()}, mismatch),
            ("duplicate-key-last-wins", duplicate, mismatch),
            ("hash-before-modules", {**self.base, "modules": {}}, mismatch),
        ])

    def test_09_no_modules(self):
        none = invalid("Lockfile lists no modules")
        self.assert_rows([
            ("modules-empty", self.relocked(self.top(modules={})), none),
            ("modules-array", self.relocked(self.top(modules=[])), none),
            ("modules-null", self.relocked(self.top(modules=None)), none),
            ("modules-before-entry", self.relocked(self.top(modules={}, entry="zzz")), none),
        ])

    def test_10_malformed_entry(self):
        def entry_is(value):
            def mutate(document):
                document["modules"]["data"] = value
            return mutate

        def without_imports(document):
            del document["modules"]["data"]["imports"]

        def two_faults(document):
            document["modules"]["util"]["bytes"] = -1
            document["modules"]["data"]["bytes"] = "x"
        data = invalid("Malformed lock entry for data")
        self.assert_rows([
            ("entry-not-object", self.relocked(entry_is(5)), data),
            ("entry-extra-field", self.relocked(self.module("data", extra=1)), data),
            ("entry-missing-imports", self.relocked(without_imports), data),
            ("path-number", self.relocked(self.module("data", path=1)), data),
            ("sha256-number", self.relocked(self.module("data", sha256=1)), data),
            ("bytes-bool", self.relocked(self.module("data", bytes=True)), data),
            ("bytes-text", self.relocked(self.module("data", bytes="12")), data),
            ("bytes-null", self.relocked(self.module("data", bytes=None)), data),
            ("bytes-float", self.relocked(self.module("data", bytes=12.0)), data),
            ("bytes-exponent", self.relocked(self.module("data", bytes=1e30)), data),
            ("bytes-i64-max-plus-one", self.relocked(self.module("data", bytes=2 ** 63)), data),
            ("first-key-judged-first", self.relocked(two_faults), data),
            ("malformed-before-entry-listed", self.relocked(lambda d: (self.module("data", bytes=-1)(d), d.update(entry="zzz"))), data),
        ])

    def test_11_entry_not_listed(self):
        unlisted = invalid("Lockfile entry module is not listed")
        self.assert_rows([
            ("entry-unlisted", self.relocked(self.top(entry="zzz")), unlisted),
            ("entry-null", self.relocked(self.top(entry=None)), unlisted),
            ("entry-number", self.relocked(self.top(entry=7)), unlisted),
            ("entry-listed-before-entry-path-text", self.relocked(self.top(entry="zzz", entry_path=7)), unlisted),
            ("entry-listed-before-module-loop", self.relocked(lambda d: (self.module("data", path="../data.prm")(d), d.update(entry="zzz"))), unlisted),
        ])

    def test_12_entry_path_text(self):
        self.assert_rows([
            ("entry-path-null", self.relocked(self.top(entry_path=None)), invalid("Lockfile entry path must be text")),
            ("entry-path-text-before-entry-statement", self.relocked(self.top(entry_path=7, closure_hash="0" * 64)), invalid("Lockfile entry path must be text")),
        ])

    def test_13_entry_path_precedes_the_module_loop(self):
        def other_entry_and_escape(document):
            document["entry_path"] = "other.prm"
            document["modules"]["data"]["path"] = "../data.prm"
        self.assert_rows([
            ("entry-path-escapes", self.relocked(self.top(entry_path="../main.prm")), ("error", "E_LOCK_ENTRY", "Lockfile was created for entry ../main.prm, not main.prm")),
            ("entry-before-escape", self.relocked(other_entry_and_escape), ("error", "E_LOCK_ENTRY", "Lockfile was created for entry other.prm, not main.prm")),
        ])

    def test_14_unsafe_relative_path(self):
        escape = ("error", "E_LOCK_ESCAPE", "Lock entry for data is not a safe relative path")

        def escape_then_points(document):
            document["modules"]["data"]["path"] = "../data.prm"
            document["modules"]["util"]["path"] = "x.prm"

        def data_escape_before_util_hash(document):
            document["modules"]["data"]["path"] = "../data.prm"
            document["modules"]["util"]["sha256"] = "0" * 64
        rows = [(f"path-{label}", self.relocked(self.module("data", path=path)), escape) for label, path in (
            ("absolute", "/data.prm"), ("backslash", "a\\data.prm"), ("empty", ""), ("dot-segment", "./data.prm"),
            ("empty-segment", "sub//data.prm"), ("trailing-slash", "data.prm/"), ("parent-segment", "sub/../data.prm"))]
        rows += [("escape-before-points-at", self.relocked(escape_then_points), escape),
                 ("sorted-data-before-util", self.relocked(data_escape_before_util_hash), escape)]
        self.assert_rows(rows)

    def test_15_path_derived_from_the_name(self):
        self.assert_rows([
            ("entry-is-a-listed-dependency", self.relocked(self.top(entry="util")), invalid("Lock entry for util points at util.prm instead of main.prm")),
            ("nested-path", self.relocked(self.module("data", path="sub/data.prm")), invalid("Lock entry for data points at sub/data.prm instead of data.prm")),
            ("points-at-before-changed", self.relocked(self.module("data", path="util.prm", sha256="0" * 64)), invalid("Lock entry for data points at util.prm instead of data.prm")),
            ("empty-name", self.relocked(lambda d: d["modules"].update({"": {**d["modules"]["data"], "path": "x.prm"}})), invalid("Lock entry for  points at x.prm instead of .prm")),
        ])

    def test_19_collision_is_a_disk_statement_the_binary_answers_with_the_set(self):
        """A phantom entry whose path is a hard link of `data.prm`: the reference reads the disk and sees one file under two
        names; the binary reads no file and makes check 21 (documented difference 2, the class of
        `LockModuleStatements.test_phantom_module_absent_from_disk_is_the_remaining_native_limit`)."""
        (self.root / "other.prm").hardlink_to(self.root / "data.prm")
        document = self.relocked(lambda d: d["modules"].update({"other": {**d["modules"]["data"], "path": "other.prm"}}))
        self.assert_refused("collision", document,
                            ("error", "E_LOCK_COLLISION", "Locked modules data and other resolve to one file"),
                            native_expected=("error", "E_LOCK_MISMATCH", "Closure differs from lock; unlocked: [], unused: ['other']"))

    def test_20_21_module_hash_before_a_later_escape_and_the_set_before_the_closure_hash(self):
        def main_hash_then_util_escape(document):
            document["modules"]["main"]["sha256"] = "0" * 64
            document["modules"]["util"]["path"] = "../util.prm"

        def dropped_and_rehashed(document):
            del document["modules"]["data"]
            document["closure_hash"] = "0" * 64
        self.assert_rows([
            ("sorted-main-hash-before-util-escape", self.relocked(main_hash_then_util_escape), ("error", "E_LOCK_MISMATCH", "Locked module main has changed")),
            ("set-before-closure-hash", self.relocked(dropped_and_rehashed), ("error", "E_LOCK_MISMATCH", "Closure differs from lock; unlocked: ['data'], unused: []")),
        ])

    def test_22_closure_hash(self):
        differs = ("error", "E_LOCK_MISMATCH", "Closure hash differs from lock")
        self.assert_rows([
            ("closure-hash-other", self.relocked(self.top(closure_hash="0" * 64)), differs),
            ("closure-hash-number", self.relocked(self.top(closure_hash=5)), differs),
        ])

    def test_imports_is_unexamined_by_both_engines(self):
        """No check reads `imports` beyond its presence; a lock saying anything there runs on both. Pinned so that a check
        added to one engine shows up here."""
        self.assert_completes("imports-anything", self.relocked(self.module("data", imports={"a": [1, 2.5, None, "é"]})))

    def test_documented_difference_bytes_beyond_u64(self):
        """Documented difference 3 (`design/lockfile.md`, N3/N4 section): Python parses 2^70 as an integer and makes check
        10; serde parses it as a float, so the canonical text differs and check 8 fires first."""
        self.assert_refused("bytes-beyond-u64", self.relocked(self.module("data", bytes=2 ** 70)),
                            invalid("Malformed lock entry for data"), native_expected=invalid("Lockfile hash does not match its content"))

    # ---- findings of lock_corpus_r1: the rule is asserted; each flips to a failure when either engine changes

    def test_finding_f1_unhashable_entry_is_check_11_on_both_engines(self):
        """F1 (closed 2026-10-31 by the integrator): `entry` as a list or object reached `document['entry'] not in modules`
        (lockfile.py) as a TypeError on the reference, a traceback with no diagnostic, while the binary said the entry is
        not listed. The reference now makes the same statement for any non-string `entry`."""
        self.assert_rows([
            ("entry-array", self.relocked(self.top(entry=[])), invalid("Lockfile entry module is not listed")),
            ("entry-object", self.relocked(self.top(entry={})), invalid("Lockfile entry module is not listed")),
        ])

    @unittest.expectedFailure
    def test_finding_f2_both_parsers_accept_the_same_documents(self):
        """F2: Python's json accepts NaN/Infinity literals, lone surrogate escapes and nesting past 128 levels; serde_json
        accepts none. In `imports` the reference runs such a lock and the binary refuses it; `NaN` as `bytes` is check 10
        on the reference and check 3 on the binary."""
        not_json = invalid("Lockfile is not valid JSON")
        nan_bytes = canonical(self.relocked(self.module("data", bytes=float("nan"))))
        for name, data in (("infinity-in-imports", canonical(self.relocked(self.module("data", imports=[float("inf")])))),
                           ("lone-surrogate-in-imports", self.relocked(self.module("data", imports=["\ud800"]))),
                           ("nesting-200-in-imports", self.relocked(self.module("data", imports=nested(200))))):
            with self.subTest(check=name):
                (rc, reference, err), (nrc, native, nerr), _ = self.both(name, data)
                self.assertEqual(diagnostic_of(native), not_json, (name, native))
                self.assertEqual(diagnostic_of(reference), not_json, (name, reference, "the reference ran this lock"))
        with self.subTest(check="nan-as-bytes"):
            self.assert_refused("nan-as-bytes", nan_bytes, not_json)

    def test_finding_f3_set_statement_spells_a_quoted_name_alike(self):
        """F3: check 21 prints names with Python `repr` on the reference (double quotes around a name containing `'`) and
        the same way in `lock.rs::python_list` since 2026-10-31 (closed by the owner's F3 decision; before that the binary always
        wrote single quotes). Only a hand-written lock can name such a module."""
        text = "module quote; fn none() -> I64 { return 0; }\n"
        (self.root / "a'b.prm").write_text(text, encoding="utf-8")
        raw = text.encode("utf-8")
        document = self.relocked(lambda d: d["modules"].update({"a'b": {"path": "a'b.prm", "sha256": sha256(raw), "bytes": len(raw), "imports": []}}))
        self.assert_refused("quoted-name", document, ("error", "E_LOCK_MISMATCH", "Closure differs from lock; unlocked: [], unused: [\"a'b\"]"))


if __name__ == "__main__":
    unittest.main()
