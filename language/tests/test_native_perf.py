# SPDX-License-Identifier: Apache-2.0
"""Semantic pins for the native runtime's performance work (design/native-performance.md, iteration 1).

Every optimization there changed a mechanism and kept a rule; these tests hold the rules the
mechanisms could have bent: event addresses are the reference's strings, text comparison is scalar
order, the generated source is still direct code with static tables, and fuel/depth diagnostics
agree with the reference to the span. They compile real programs and run the real binary and the
reference interpreter; no mocks.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from primordial import native_backend  # noqa: E402
from primordial.frontend import Diagnostic  # noqa: E402
from primordial.general import check_source, evaluate  # noqa: E402

PROBE = '''module probe;

record Out { lt: Bool, eq: Bool, gt: Bool, joined: Text, parts: I64, first: Text, len_first: I64, cat: Text }

task main(a: Text, b: Text, sep: Text) -> Out effects [] {
  let parts = text_split(a, sep);
  return Out {
    lt: a < b, eq: a == b, gt: a > b,
    joined: text_join(parts, "|"),
    parts: list_len<Text>(parts),
    first: parts[0],
    len_first: text_len(parts[0]),
    cat: text_concat(a, b)
  };
}
'''

# Non-ASCII orderings where byte order and scalar order could be confused: a two-byte scalar against
# ASCII, CJK, an emoji separator, a supplementary-plane scalar against U+FFFF, Greek with a space.
PROBE_INPUTS = [
    {"a": "é", "b": "z", "sep": ","},
    {"a": "z", "b": "é", "sep": ","},
    {"a": "東京,京都,,日本語", "b": "東京", "sep": ","},
    {"a": "a\U0001f600b\U0001f600", "b": "a\U0001f600b\U0001f600", "sep": "\U0001f600"},
    {"a": "ab", "b": "abc", "sep": "x"},
    {"a": "", "b": "", "sep": "-"},
    {"a": "\U0001f600é", "b": "￿", "sep": "é"},
    {"a": "Ωμέγα λόγος", "b": "Ωμέγα", "sep": " "},
]

NESTED = '''module nested;

fn leaf(n: I64) -> I64 { return n; }
fn twice(n: I64) -> I64 { return leaf(n) + leaf(n); }
fn deep(n: I64) -> I64 {
  return if n == 0 { return twice(1); } else { return deep(n - 1) + twice(n); };
}
task main(n: I64) -> I64 effects [] { return deep(n); }
'''


def program_of(source, name):
    return check_source(source, name)


def run_json(cmd, cwd=None):
    done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120)
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    return json.loads(lines[-1]) if lines else {"status": "error", "stderr": done.stderr[-500:]}


@unittest.skipUnless(shutil.which("cargo"), "Rust toolchain required")
class NativePerformancePins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp(prefix="native-perf-"))
        cls.probe_src = cls.root / "probe.prm"
        cls.probe_src.write_text(PROBE, encoding="utf-8")
        cls.probe_bin = cls.root / "probe"
        cls.probe_rs = cls.root / "probe.rs"
        native_backend.compile_program(program_of(PROBE, "probe"), cls.probe_bin, emit_rust=cls.probe_rs, notices=False)
        cls.nested_src = cls.root / "nested.prm"
        cls.nested_src.write_text(NESTED, encoding="utf-8")
        cls.nested_bin = cls.root / "nested"
        cls.nested_rs = cls.root / "nested.rs"
        native_backend.compile_program(program_of(NESTED, "nested"), cls.nested_bin, emit_rust=cls.nested_rs, notices=False)
        cls.python = sys.executable
        cls.env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME"}}
        cls.env["PYTHONPATH"] = str(ROOT)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    def test_text_comparison_split_join_agree_with_reference_on_non_ascii(self):
        """Byte-order comparison and shared-buffer split pieces give the reference's answers."""
        program = program_of(PROBE, "probe")
        for inputs in PROBE_INPUTS:
            with self.subTest(inputs=inputs):
                expected = evaluate(program, "main", inputs)
                observed = run_json([str(self.probe_bin), "--json", "--inputs", json.dumps(inputs, ensure_ascii=False)])
                self.assertEqual(observed.get("status"), "complete", observed)
                self.assertEqual(observed["value"], expected)

    def test_generated_source_is_direct_code_with_static_tables(self):
        """The emitter writes frames and static span/type tables, no address strings or per-call HashMaps."""
        generated = self.nested_rs.read_text(encoding="utf-8")
        self.assertIn("static SPANS:[Span;", generated)
        self.assertIn("static TYPES:LazyLock<Vec<Type>>", generated)
        self.assertIn("Frame::Call{parent:path", generated)
        self.assertIn("Frame::Root(name)", generated)
        self.assertIn("execution::BinOp::Add", generated)
        self.assertNotIn("execution::address(", generated)
        self.assertNotIn("HashMap<String,usize>", generated)
        self.assertNotIn("value::integer(", generated.split("fn f_0")[0], "no literal boxing in the prologue")
        self.assertIn("fn f_", generated)
        self.assertNotIn("eval_node", generated)

    def test_fuel_and_depth_diagnostics_agree_with_reference_to_the_span(self):
        """Fuel exhaustion and the recursion limit fire at the same node and with the same words on both engines."""
        program = program_of(NESTED, "nested")
        for fuel, depth in ((60, 256), (10 ** 9, 5)):
            with self.subTest(fuel=fuel, depth=depth):
                with self.assertRaises(Diagnostic) as caught:
                    evaluate(program, "main", {"n": 20}, budget=fuel, depth_limit=depth)
                exc = caught.exception
                expected = {"code": exc.code, "line": exc.line, "column": exc.column}
                observed = run_json([str(self.nested_bin), "--json", "--inputs", json.dumps({"n": 20}),
                                     "--fuel", str(fuel), "--depth-limit", str(depth)])
                self.assertEqual(observed.get("status"), "error", observed)
                diagnostic = observed["diagnostic"]
                self.assertEqual({"code": diagnostic["code"], "line": diagnostic["line"], "column": diagnostic["column"]}, expected)

    def test_results_agree_with_reference_for_nested_calls(self):
        """Same values for the same inputs after the frame/representation changes (several recursion depths)."""
        program = program_of(NESTED, "nested")
        for n in (0, 1, 7, 40):
            with self.subTest(n=n):
                expected = evaluate(program, "main", {"n": n})
                observed = run_json([str(self.nested_bin), "--json", "--inputs", json.dumps({"n": n})])
                self.assertEqual(observed.get("status"), "complete", observed)
                self.assertEqual(observed["value"], expected)


@unittest.skipUnless(shutil.which("cargo"), "Rust toolchain required")
class EventAddressRendering(unittest.TestCase):
    """The native Frame chain renders the reference's address formula.

    The reference names a call occurrence `<path>/<module>:<offset>:<n>` under its caller's path with
    the entry activation `entry:<qualified name>`; the native runtime keeps frames and renders only
    for a host. Both engines run the same durable program into fresh stores (each minting its identity
    under the same verified lockfile) and their `g_events` address columns must be the same rows, as
    must the intents and the outbox.
    """

    SOURCE = '''module addr;

task twice(t: Text) -> Text effects [store.read, store.write, outbox.write] {
  let a = remember(t);
  let b = remember(t);
  let receipt = publish(a);
  return t;
}
task main(t: Text) -> Text effects [store.read, store.write, outbox.write] { return twice(twice(twice(t))); }
'''

    def test_native_and_reference_journal_the_same_addresses(self):
        root = Path(tempfile.mkdtemp(prefix="native-perf-addr-"))
        try:
            source = root / "addr.prm"
            source.write_text(self.SOURCE, encoding="utf-8")
            binary = root / "addr"
            native_backend.compile_program(program_of(self.SOURCE, "addr"), binary, notices=False)
            env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME"}}
            env["PYTHONPATH"] = str(ROOT)
            lock = root / "addr.lock"
            locked = subprocess.run([sys.executable, "-m", "primordial", "lock", str(source), "--json", "--output", str(lock)],
                                    cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
            self.assertIn(json.loads(locked.stdout.strip().splitlines()[-1]).get("status"), ("created", "unchanged", "updated"), locked.stdout)
            common = ["--json", "--inputs", json.dumps({"t": "x"}), "--run-id", "r1", "--lock", str(lock), "--allow", "store.read,store.write,outbox.write"]
            native = run_json([str(binary), *common, "--store", str(root / "native.sqlite")])
            reference = run_json([sys.executable, "-m", "primordial", "run", str(source), *common, "--store", str(root / "reference.sqlite")], cwd=ROOT)
            self.assertEqual(native.get("status"), "complete", native)
            self.assertEqual(reference.get("status"), "complete", reference)
            self.assertEqual(native["result"], reference["result"])
            rows = {}
            for engine in ("native", "reference"):
                import sqlite3
                with sqlite3.connect(root / (engine + ".sqlite")) as db:
                    rows[engine] = {
                        "events": db.execute("SELECT address, op, input_hash FROM g_events ORDER BY address").fetchall(),
                        "outbox": db.execute("SELECT address, artifact FROM g_outbox ORDER BY address").fetchall(),
                    }
            self.assertEqual(len(rows["native"]["events"]), 9, rows["native"]["events"])
            self.assertEqual(rows["native"], rows["reference"])
            addresses = [row[0] for row in rows["native"]["events"]]
            for address in addresses:
                parts = address.split("/")
                self.assertEqual(parts[0], "entry:addr::main")
                self.assertEqual(len(parts), 3, address)
                for part in parts[1:]:
                    module, offset, n = part.split(":")
                    self.assertEqual(module, "addr")
                    int(offset)
                    int(n)
            # Three activations of `twice` from three distinct call sites of main, each with its own
            # remember/remember/publish occurrences (n = 0 for every site within one activation).
            self.assertEqual(len({a.split("/")[1] for a in addresses}), 3)
            self.assertTrue(all(a.endswith(":0") for a in addresses))
        finally:
            shutil.rmtree(root, ignore_errors=True)


def deep_list(n, inner):
    return 'List<' * n + inner + '>' * n


# Record fields at the checker's type-nesting bound (128) and one below it, a list literal at the
# bound, and the intrinsics that wrap a value one level deeper than its declared type.
NESTING = (
    'module nesting;\n\n'
    'record R { xs: ' + deep_list(127, 'I64') + ' }\n'
    'record S { ys: ' + deep_list(128, 'I64') + ' }\n'
    'task main(r: R) -> Outcome<R> effects [] { return list_get<R>([r], 0); }\n'
    'task cat(r: R) -> List<R> effects [] { return list_concat<R>([r], [r]); }\n'
    'task plain(s: S) -> S effects [] { return s; }\n'
    'task lit() -> ' + deep_list(128, 'I64') + ' effects [] { return ' + '[' * 128 + '1' + ']' * 128 + '; }\n'
)


def nested_value(depth, leaf):
    value = leaf
    for _ in range(depth - 1):
        value = [value]
    return value


def comparable(result):
    """The engines' JSON output with the one documented difference set aside (`diagnostic.source` is a
    `primordial-source://` URI on the binary and the file path on the reference)."""
    if isinstance(result.get("diagnostic"), dict):
        result = dict(result)
        result["diagnostic"] = {k: v for k, v in result["diagnostic"].items() if k != "source"}
    return result


@unittest.skipUnless(shutil.which("cargo"), "Rust toolchain required")
class NestingBounds(unittest.TestCase):
    """The native codegen bound is the checker's bound, and value-nesting refusals are the reference's.

    P2 of `validation/bench_scrutiny_r2_iter1`: nested `vec!` macros in the generated source counted
    against rustc's recursion limit, so a record field of type nesting 127 (128 is the checker's bound)
    was refused with `E_NATIVE_BUILD`. P1: the scalar-list validation fast path answered `Ok` for
    elements at value depth 129, where the reference refuses `E_VALUE_LIMIT`. Both are pinned by
    compiling one program at the bound and running every edge on the binary and the reference CLI.
    """

    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp(prefix="native-perf-nesting-"))
        cls.source = cls.root / "nesting.prm"
        cls.source.write_text(NESTING, encoding="utf-8")
        cls.binary = cls.root / "nesting"
        cls.generated = cls.root / "nesting.rs"
        native_backend.compile_program(program_of(NESTING, "nesting"), cls.binary, emit_rust=cls.generated, notices=False)
        cls.env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME"}}
        cls.env["PYTHONPATH"] = str(ROOT)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    def both(self, entry, inputs):
        args = ["--json", "--inputs", json.dumps(inputs), "--entry", entry]
        native = run_json([str(self.binary), *args])
        done = subprocess.run([sys.executable, "-m", "primordial", "run", str(self.source), *args],
                              cwd=ROOT, env=self.env, capture_output=True, text=True, timeout=120)
        lines = [line for line in done.stdout.splitlines() if line.strip()]
        self.assertTrue(lines, done.stderr[-500:])
        return comparable(native), comparable(json.loads(lines[-1]))

    def test_program_at_the_type_bound_compiles_without_nested_macros(self):
        """Type nesting 128 compiles (P2 / D13 closed); the generated source holds no `vec!` at all."""
        self.assertTrue(self.binary.exists())
        generated = self.generated.read_text(encoding="utf-8")
        self.assertNotIn("vec!", generated)
        self.assertNotIn("recursion_limit", generated, "the bound is not a raised macro budget")
        self.assertIn("Vec::from([", generated)

    def test_value_depth_129_is_refused_like_the_reference(self):
        """Scalars at runtime depth 129 behind `list_get` / `list_concat` (P1): same code, message and span."""
        r = {"$type": "nesting::R", "fields": {"xs": nested_value(127, [1, 2])}}
        for entry in ("main", "cat"):
            with self.subTest(entry=entry):
                native, reference = self.both(entry, {"r": r})
                self.assertEqual(reference.get("status"), "error", reference)
                self.assertEqual(reference["diagnostic"]["code"], "E_VALUE_LIMIT", reference)
                self.assertEqual(reference["diagnostic"]["message"], "Runtime value nesting exceeds128")
                self.assertEqual(native, reference)

    def test_values_within_the_bound_complete_identically(self):
        """The same shapes with the depth-129 scalars removed, a 128-deep field and a 128-deep literal."""
        r_empty = {"$type": "nesting::R", "fields": {"xs": nested_value(127, [])}}
        s_empty = {"$type": "nesting::S", "fields": {"ys": nested_value(128, [])}}
        s_full = {"$type": "nesting::S", "fields": {"ys": nested_value(128, [1])}}
        for entry, inputs, status in (("main", {"r": r_empty}, "complete"), ("cat", {"r": r_empty}, "complete"),
                                      ("plain", {"s": s_empty}, "complete"), ("lit", {}, "complete"),
                                      ("plain", {"s": s_full}, "error")):
            with self.subTest(entry=entry, status=status):
                native, reference = self.both(entry, inputs)
                self.assertEqual(reference.get("status"), status, reference)
                self.assertEqual(native, reference)
        self.assertEqual(self.both("lit", {})[0]["value"], evaluate(program_of(NESTING, "nesting"), "lit", {}))


@unittest.skipUnless(shutil.which("cargo"), "Rust toolchain required")
class BudgetDiagnostics(unittest.TestCase):
    """`E_BUDGET` for the durable call budget is worded as the reference words it (O1 of
    `validation/bench_scrutiny_r2_iter1`: the binary said `external-call` where the reference's `derive`
    path says `model-call`). Both engines mint a run under one verified lockfile with `--max-calls 0`."""

    SOURCE = """module budget;

task main(t: Text) -> Artifact<Text> effects [store.read, store.write, model.call] {
  let source = remember(t);
  return derive(source);
}
"""

    def test_call_budget_exhaustion_has_the_reference_text(self):
        root = Path(tempfile.mkdtemp(prefix="native-perf-budget-"))
        try:
            source = root / "budget.prm"
            source.write_text(self.SOURCE, encoding="utf-8")
            binary = root / "budget"
            native_backend.compile_program(program_of(self.SOURCE, "budget"), binary, notices=False)
            env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME"}}
            env["PYTHONPATH"] = str(ROOT)
            lock = root / "budget.lock"
            locked = subprocess.run([sys.executable, "-m", "primordial", "lock", str(source), "--json", "--output", str(lock)],
                                    cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
            self.assertIn(json.loads(locked.stdout.strip().splitlines()[-1]).get("status"), ("created", "unchanged", "updated"), locked.stdout)
            common = ["--json", "--inputs", json.dumps({"t": "x"}), "--run-id", "r1", "--lock", str(lock),
                      "--allow", "store.read,store.write,model.call", "--max-calls", "0"]
            native = run_json([str(binary), *common, "--store", str(root / "native.sqlite")])
            reference = run_json([sys.executable, "-m", "primordial", "run", str(source), *common, "--store", str(root / "reference.sqlite")], cwd=ROOT)
            self.assertEqual(reference.get("status"), "error", reference)
            self.assertEqual(reference["diagnostic"]["code"], "E_BUDGET", reference)
            self.assertEqual(reference["diagnostic"]["message"], "Durable run model-call budget exhausted", reference)
            self.assertEqual(comparable(native), comparable(reference))
        finally:
            shutil.rmtree(root, ignore_errors=True)


def cli(*args, cwd=None):
    """The reference CLI as a process, like a user runs it; returns (exit status, last JSON line or None, stderr)."""
    env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME"}}
    env["PYTHONPATH"] = str(ROOT)
    done = subprocess.run([sys.executable, "-m", "primordial", *args], cwd=cwd or ROOT, env=env, capture_output=True, text=True, timeout=300)
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    try:
        body = json.loads(lines[-1]) if lines else None
    except ValueError:
        body = None
    return done.returncode, body, done.stderr


def diagnostic_of(body):
    """Code and message, the two statements both engines must share (`source` is engine-specific by design)."""
    self_check = body if isinstance(body, dict) else {}
    diagnostic = self_check.get("diagnostic") or {}
    return self_check.get("status"), diagnostic.get("code"), diagnostic.get("message")


@unittest.skipUnless(shutil.which("cargo"), "Rust toolchain required")
class LockEntryParity(unittest.TestCase):
    """O2 of `validation/bench_scrutiny_r2_iter1` (the T7 code-name difference): another program's lockfile was
    `E_LOCK_ENTRY` on the reference and `E_LOCK_MISMATCH` on a binary, because the binary had no entry path to compare.
    `compile` now embeds the entry path relative to the package root (as `lock` resolves it) and `lock.rs` makes the
    reference's statement in the reference's order, word for word."""

    ONE = "module one;\n\ntask main() -> I64 effects [] { return 1; }\n"
    TWO = "module two;\n\ntask main() -> I64 effects [] { return 2; }\n"

    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp(prefix="native-perf-lock-"))
        (cls.root / "one.prm").write_text(cls.ONE, encoding="utf-8")
        (cls.root / "two.prm").write_text(cls.TWO, encoding="utf-8")
        for name in ("one", "two"):
            rc, body, err = cli("lock", str(cls.root / f"{name}.prm"), "--json", "--output", str(cls.root / f"{name}.lock"))
            assert rc == 0, (body, err)
        rc, body, err = cli("compile", str(cls.root / "one.prm"), "--json", "--output", str(cls.root / "one"), "--no-notices",
                            "--emit-rust", str(cls.root / "one.rs"))
        assert rc == 0, (body, err)
        cls.receipt = body

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    def both(self, lock):
        reference = cli("run", str(self.root / "one.prm"), "--json", "--inputs", "{}", "--lock", str(lock))
        native = run_json([str(self.root / "one"), "--json", "--inputs", "{}", "--lock", str(lock)])
        return reference, native

    def test_another_programs_lockfile_is_E_LOCK_ENTRY_on_both_engines(self):
        (rc, reference, _), native = self.both(self.root / "two.lock")
        expected = ("error", "E_LOCK_ENTRY", "Lockfile was created for entry two.prm, not one.prm")
        self.assertEqual(diagnostic_of(reference), expected, reference)
        self.assertEqual(diagnostic_of(native), expected, native)
        self.assertEqual(rc, 1)

    def test_own_lockfile_completes_on_both_engines(self):
        (rc, reference, _), native = self.both(self.root / "one.lock")
        self.assertEqual((rc, reference.get("status"), reference.get("value")), (0, "complete", 1), reference)
        self.assertEqual((native.get("status"), native.get("value")), ("complete", 1), native)

    def test_generated_main_carries_the_entry_path(self):
        generated = (self.root / "one.rs").read_text(encoding="utf-8")
        self.assertIn('cli::main_entry(', generated)
        self.assertIn(',Some("one.prm"),dispatch)', generated)

    def test_library_build_without_a_source_path_keeps_the_closure_statement(self):
        """A program compiled through the library has no entry path; the binary then skips the entry-path statement and
        the closure comparison answers. Since the N5 repair that comparison starts with `locked_load`'s module-set
        statement, so another program's lock is refused with the reference's set words, not the hash words."""
        binary = self.root / "one-library"
        receipt = native_backend.compile_program(program_of(self.ONE, "one"), binary, emit_rust=self.root / "one-library.rs", notices=False)
        self.assertIsNone(receipt["entry_path"], receipt)
        self.assertIn(",None,dispatch)", (self.root / "one-library.rs").read_text(encoding="utf-8"))
        native = run_json([str(binary), "--json", "--inputs", "{}", "--lock", str(self.root / "two.lock")])
        self.assertEqual(diagnostic_of(native), ("error", "E_LOCK_MISMATCH", "Closure differs from lock; unlocked: ['one'], unused: ['two']"), native)

    def tampered(self, name, mutate):
        """A lock whose lock_hash is recomputed after `mutate(document)`, so only the mutated statement can refuse it."""
        from primordial.lockfile import canonical, sha256
        document = json.loads((self.root / "one.lock").read_text(encoding="utf-8"))
        mutate(document)
        body = {k: v for k, v in document.items() if k != "lock_hash"}
        document["lock_hash"] = sha256(canonical(body).encode("utf-8"))
        path = self.root / f"{name}.lock"
        path.write_text(canonical(document) + "\n", encoding="utf-8")
        return path

    def assert_both(self, lock, expected):
        (rc, reference, err), native = self.both(lock)
        self.assertEqual(diagnostic_of(reference), expected, (reference, err))
        self.assertEqual(diagnostic_of(native), expected, native)
        self.assertEqual(rc, 1)
        self.assertNotIn("Traceback", err)

    def test_non_text_entry_path_is_E_LOCK_INVALID_on_both_engines(self):
        """The statement needs text to compare and print; a tampered lock with a recomputed hash and a numeric
        entry_path used to reach the reference's string concatenation as a TypeError."""
        def numeric(document):
            document["entry_path"] = 7
        self.assert_both(self.tampered("tampered", numeric), ("error", "E_LOCK_INVALID", "Lockfile entry path must be text"))

    def test_module_entry_statements_are_made_by_both_engines(self):
        """N3 of `validation/bench_scrutiny_r2_iter1_revalidation_r2`: a binary accepted and ran a lock whose module
        `path` pointed elsewhere or whose `bytes` was outside the source limit. The static statements the reference's
        `read_lock`/`verify_lock` make about a module entry are now made by `lock.rs` with the same words; the one it
        cannot make, a module's byte hash, stays the documented native limit (T3/T9)."""
        def module(field, value):
            def mutate(document):
                document["modules"]["one"][field] = value
            return mutate
        cases = [
            ("path-elsewhere", module("path", "two.prm"), ("error", "E_LOCK_INVALID", "Lock entry for one points at two.prm instead of one.prm")),
            ("path-escape", module("path", "../one.prm"), ("error", "E_LOCK_ESCAPE", "Lock entry for one is not a safe relative path")),
            ("bytes-negative", module("bytes", -1), ("error", "E_LOCK_INVALID", "Malformed lock entry for one")),
            ("bytes-over-limit", module("bytes", 1048577), ("error", "E_LOCK_INVALID", "Malformed lock entry for one")),
        ]
        for name, mutate, expected in cases:
            with self.subTest(name=name):
                self.assert_both(self.tampered(name, mutate), expected)

    def test_compile_receipt_records_the_entry_path(self):
        """N4: the embedded entry path is a binary-identity input (`--root` changes the binary), so the receipt says it."""
        self.assertEqual(self.receipt.get("entry_path"), "one.prm", self.receipt)
        rooted = self.root / "one-rooted"
        rc, body, err = cli("compile", str(self.root / "one.prm"), "--json", "--output", str(rooted), "--no-notices",
                            "--root", str(self.root.parent))
        self.assertEqual(rc, 0, (body, err))
        self.assertEqual(body.get("entry_path"), f"{self.root.name}/one.prm", body)
        self.assertNotEqual(body["binary_sha256"], self.receipt["binary_sha256"], "another root is another binary, and the receipts say why")


@unittest.skipUnless(shutil.which("cargo"), "Rust toolchain required")
class LockModuleStatements(unittest.TestCase):
    """N5 of `validation/bench_scrutiny_r2_iter1_revalidation_r3`: a binary ran to `complete` under a tampered lock
    (recomputed `lock_hash`) that listed a phantom module, dropped a module of the closure, or carried a wrong module
    `sha256` or `bytes`, because `lock.rs` made no module-set or module-hash statement; the records called the hash
    statement a native limit ("a binary carries no module sources"), which was false: the embedded IR carries every
    module's exact source text. `lock.rs` now makes the reference's `has changed` statement from `ir.modules[].source`
    and `locked_load`'s module-set statement with the reference's words. One statement stays about the disk and is
    pinned as such below."""

    MAIN = 'module main; import util; task main(x: I64) -> I64 effects[] { return util::twice(x); }\n'
    UTIL = 'module util; import data; fn twice(x: I64) -> I64 { return x + x + data::zero(); }\n'
    DATA = 'module data; fn zero() -> I64 { return 0; }\n'

    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp(prefix="native-perf-lock3-"))
        for name, text in (("main", cls.MAIN), ("util", cls.UTIL), ("data", cls.DATA)):
            (cls.root / f"{name}.prm").write_text(text, encoding="utf-8")
        rc, body, err = cli("lock", str(cls.root / "main.prm"), "--json", "--output", str(cls.root / "main.lock"))
        assert rc == 0, (body, err)
        rc, body, err = cli("compile", str(cls.root / "main.prm"), "--json", "--output", str(cls.root / "main"), "--no-notices")
        assert rc == 0, (body, err)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    def both(self, lock):
        reference = cli("run", str(self.root / "main.prm"), "--json", "--inputs", '{"x": 3}', "--lock", str(lock))
        native = run_json([str(self.root / "main"), "--json", "--inputs", '{"x": 3}', "--lock", str(lock)])
        return reference, native

    def tampered(self, name, mutate):
        from primordial.lockfile import canonical, sha256
        document = json.loads((self.root / "main.lock").read_text(encoding="utf-8"))
        mutate(document)
        body = {k: v for k, v in document.items() if k != "lock_hash"}
        document["lock_hash"] = sha256(canonical(body).encode("utf-8"))
        path = self.root / f"{name}.lock"
        path.write_text(canonical(document) + "\n", encoding="utf-8")
        return path

    def assert_both(self, lock, expected):
        (rc, reference, err), native = self.both(lock)
        self.assertEqual(diagnostic_of(reference), expected, (reference, err))
        self.assertEqual(diagnostic_of(native), expected, native)
        self.assertEqual(rc, 1)
        self.assertNotIn("Traceback", err)

    def test_own_lockfile_completes_on_both_engines(self):
        (rc, reference, _), native = self.both(self.root / "main.lock")
        self.assertEqual((rc, reference.get("status"), reference.get("value")), (0, "complete", 6), reference)
        self.assertEqual((native.get("status"), native.get("value")), ("complete", 6), native)

    def test_module_hash_and_set_statements_are_made_by_both_engines(self):
        from primordial.lockfile import sha256

        def module(name, field, value):
            def mutate(document):
                document["modules"][name][field] = value
            return mutate

        def drop(name):
            def mutate(document):
                del document["modules"][name]
            return mutate

        def phantom_present(document):
            # The phantom file exists on disk with the locked bytes, so the reference's file statements pass and
            # its module-set statement answers, as the binary's does.
            text = "module zzz; fn none() -> I64 { return 0; }\n"
            (self.root / "zzz.prm").write_text(text, encoding="utf-8")
            raw = text.encode("utf-8")
            document["modules"]["zzz"] = {"path": "zzz.prm", "sha256": sha256(raw), "bytes": len(raw), "imports": []}

        def sha_then_path(document):
            # Sorted order: `data` (wrong hash) is judged before `util` (wrong path) on both engines.
            document["modules"]["data"]["sha256"] = "0" * 64
            document["modules"]["util"]["path"] = "main.prm"

        changed = lambda name: ("error", "E_LOCK_MISMATCH", f"Locked module {name} has changed")
        cases = [
            ("sha-wrong", module("util", "sha256", "0" * 64), changed("util")),
            ("sha-wrong-entry", module("main", "sha256", "0" * 64), changed("main")),
            ("bytes-zero", module("util", "bytes", 0), changed("util")),
            ("bytes-limit", module("util", "bytes", 1048576), changed("util")),
            ("module-dropped-data", drop("data"), ("error", "E_LOCK_MISMATCH", "Closure differs from lock; unlocked: ['data'], unused: []")),
            ("module-dropped-util", drop("util"), ("error", "E_LOCK_MISMATCH", "Closure differs from lock; unlocked: ['util'], unused: []")),
            ("phantom-module-present", phantom_present, ("error", "E_LOCK_MISMATCH", "Closure differs from lock; unlocked: [], unused: ['zzz']")),
            ("sha-then-path", sha_then_path, changed("data")),
        ]
        for name, mutate, expected in cases:
            with self.subTest(name=name):
                self.assert_both(self.tampered(name, mutate), expected)

    def test_phantom_module_absent_from_disk_is_the_remaining_native_limit(self):
        """The reference reads the package root at run time and says the phantom file is missing; a binary has no
        package root and says what it can: the locked module set is not the embedded closure. Both answers are
        `E_LOCK_MISMATCH`-class refusals before any store or run effect; the messages differ, and this test pins the
        difference so a change to either side is noticed."""
        def phantom_absent(document):
            document["modules"]["yyy"] = {"path": "yyy.prm", "sha256": "0" * 64, "bytes": 7, "imports": []}
        lock = self.tampered("phantom-absent", phantom_absent)
        (rc, reference, err), native = self.both(lock)
        self.assertEqual(diagnostic_of(reference), ("error", "E_LOCK_MISSING", "Locked module yyy is missing at yyy.prm"), (reference, err))
        self.assertEqual(diagnostic_of(native), ("error", "E_LOCK_MISMATCH", "Closure differs from lock; unlocked: [], unused: ['yyy']"), native)
        self.assertEqual(rc, 1)


@unittest.skipUnless(shutil.which("cargo"), "Rust toolchain required")
class HostOptionGrammar(unittest.TestCase):
    """O3 of `validation/bench_scrutiny_r2_iter1`: the reference read its host options through argparse (`int()`
    spellings, usage text with exit status 2, last-wins repeats) while a binary parses them by hand. One grammar now
    (`primordial/host_options.py`, after cli.rs `counter`/`integer`/`--timeout`): every single-fault shape below is one
    code, one message and one exit status on both engines, and a refused durable budget leaves no store."""

    SHAPES = [
        (("--depth-limit", "ten"), "E_BUDGET", "Integer budget required"),
        (("--depth-limit", "1_0"), "E_BUDGET", "Integer budget required"),
        (("--depth-limit", " 5"), "E_BUDGET", "Integer budget required"),
        (("--depth-limit", "99999999999999999999999"), "E_BUDGET", "Integer budget required"),
        (("--depth-limit", "0"), "E_BUDGET", "Positive fuel and depth1..256 required"),
        (("--depth-limit", "257"), "E_BUDGET", "Positive fuel and depth1..256 required"),
        (("--fuel", "NaN"), "E_BUDGET", "Nonnegative integer budgets required"),
        (("--fuel", "1.5"), "E_BUDGET", "Nonnegative integer budgets required"),
        (("--fuel", "-5"), "E_BUDGET", "Nonnegative integer budgets required"),
        (("--fuel", "1_0"), "E_BUDGET", "Nonnegative integer budgets required"),
        (("--fuel", "５"), "E_BUDGET", "Nonnegative integer budgets required"),
        (("--fuel", ""), "E_BUDGET", "Nonnegative integer budgets required"),
        # U+001F is whitespace to Python's bare str.strip() and not to Rust's str::trim (Unicode White_Space): the
        # reference completed where a binary refused (revalidation_r2 N1); the grammar now strips the Rust set only.
        (("--fuel", "\x1f5"), "E_BUDGET", "Nonnegative integer budgets required"),
        (("--fuel", "0"), "E_BUDGET", "Positive fuel and depth1..256 required"),
        # durable_policy_revalidation_r3 L1 (observed on 510e7db before this grammar): Python's int()/float() accepted
        # underscores, surrounding whitespace and non-ASCII digits that the binary refused. Pinned closed here.
        (("--depth-limit", "٥"), "E_BUDGET", "Integer budget required"),
        (("--fuel", "7_0"), "E_BUDGET", "Nonnegative integer budgets required"),
        (("--depth-limit", "5", "--depth-limit", "6"), "E_ARGUMENT", "Duplicate option"),
        (("--json",), "E_ARGUMENT", "Duplicate option"),
        (("--inputs", "{}"), "E_ARGUMENT", "Duplicate option"),
    ]
    # Spellings both grammars take: a leading `+`, surrounding whitespace (trimmed), a counter past u64::MAX (saturates).
    ACCEPTED = [("--fuel", "+100000"), ("--fuel", " 100000 "), ("--depth-limit", "+5"), ("--fuel", "99999999999999999999999")]
    DURABLE = [
        (("--max-calls", "abc"), "E_BUDGET", "Nonnegative integer budgets required"),
        (("--max-calls", "1.5"), "E_BUDGET", "Nonnegative integer budgets required"),
        (("--max-calls", "-1"), "E_BUDGET", "Nonnegative integer budgets required"),
        (("--max-output-bytes", "x"), "E_BUDGET", "Nonnegative integer budgets required"),
        (("--timeout", "abc"), "E_BUDGET", "Positive deadline required"),
        (("--timeout", "1_0"), "E_BUDGET", "Positive deadline required"),
        (("--timeout", "nan"), "E_BUDGET", "Positive deadline required"),
        (("--timeout", "0"), "E_BUDGET", "Positive deadline required"),
        # L1 spellings (see SHAPES): one answer on both engines, no store.
        (("--timeout", " 5"), "E_BUDGET", "Positive deadline required"),
        (("--timeout", "5 "), "E_BUDGET", "Positive deadline required"),
        (("--timeout", "5_0"), "E_BUDGET", "Positive deadline required"),
        (("--max-calls", "5_0"), "E_BUDGET", "Nonnegative integer budgets required"),
        (("--max-calls", "٥"), "E_BUDGET", "Nonnegative integer budgets required"),
        (("--max-calls", "-0"), "E_BUDGET", "Nonnegative integer budgets required"),
        (("--max-output-bytes", "5_0"), "E_BUDGET", "Nonnegative integer budgets required"),
        (("--max-output-bytes", "٥"), "E_BUDGET", "Nonnegative integer budgets required"),
        (("--max-calls", "1", "--max-calls", "2"), "E_ARGUMENT", "Duplicate option"),
        # Two bad budgets: both engines judge --timeout, then --max-output-bytes, then --max-calls (revalidation_r2 N2).
        (("--max-calls", "abc", "--timeout", "abc"), "E_BUDGET", "Positive deadline required"),
        (("--timeout", "-1", "--max-calls", "abc"), "E_BUDGET", "Positive deadline required"),
        (("--max-calls", "abc", "--max-output-bytes", "x"), "E_BUDGET", "Nonnegative integer budgets required"),
    ]

    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp(prefix="native-perf-options-"))
        cls.source = cls.root / "nested.prm"
        cls.source.write_text(NESTED, encoding="utf-8")
        rc, body, err = cli("compile", str(cls.source), "--json", "--output", str(cls.root / "nested"), "--no-notices")
        assert rc == 0, (body, err)
        rc, body, err = cli("lock", str(cls.source), "--json", "--output", str(cls.root / "nested.lock"))
        assert rc == 0, (body, err)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    def test_single_fault_shapes_are_one_diagnostic_on_both_engines(self):
        for flags, code, message in self.SHAPES:
            with self.subTest(flags=flags):
                args = ["--json", "--inputs", json.dumps({"n": 1}), *flags]
                rc, reference, err = cli("run", str(self.source), *args)
                native = run_json([str(self.root / "nested"), *args])
                self.assertEqual(diagnostic_of(reference), ("error", code, message), (reference, err[-300:]))
                self.assertEqual(diagnostic_of(native), ("error", code, message), native)
                self.assertEqual(rc, 1, "a diagnostic, not argparse's exit status 2")

    def test_accepted_spellings_complete_on_both_engines(self):
        for flags in self.ACCEPTED:
            with self.subTest(flags=flags):
                args = ["--json", "--inputs", json.dumps({"n": 1}), *flags]
                rc, reference, err = cli("run", str(self.source), *args)
                native = run_json([str(self.root / "nested"), *args])
                self.assertEqual(rc, 0, (reference, err[-300:]))
                self.assertEqual(reference.get("status"), native.get("status"), (reference, native))
                self.assertEqual(reference.get("value"), native.get("value"))

    def test_refused_durable_budgets_are_one_diagnostic_and_create_no_store(self):
        for index, (flags, code, message) in enumerate(self.DURABLE):
            with self.subTest(flags=flags):
                stores = (self.root / f"ref-{index}.sqlite", self.root / f"nat-{index}.sqlite")
                common = ["--json", "--inputs", json.dumps({"n": 1}), "--lock", str(self.root / "nested.lock"), "--run-id", "r1", *flags]
                rc, reference, err = cli("run", str(self.source), *common, "--store", str(stores[0]))
                native = run_json([str(self.root / "nested"), *common, "--store", str(stores[1])])
                self.assertEqual(diagnostic_of(reference), ("error", code, message), (reference, err[-300:]))
                self.assertEqual(diagnostic_of(native), ("error", code, message), native)
                self.assertEqual(rc, 1)
                self.assertEqual([s.exists() for s in stores], [False, False], "a refused budget opens no store on either engine")

    def test_duplicate_without_json_is_a_text_diagnostic_with_exit_status_1(self):
        rc, body, err = cli("run", str(self.source), "--inputs", "{}", "--fuel", "1", "--fuel", "2")
        self.assertEqual((rc, body), (1, None))
        self.assertEqual(err.strip(), "E_ARGUMENT at 0:0: Duplicate option")


if __name__ == "__main__":
    unittest.main()
