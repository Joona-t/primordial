# SPDX-License-Identifier: Apache-2.0
"""Typed-call conformance corpus: both engines against an oracle of the retry rules, row by row.

Every case is one program (`derive_i64`, `derive_bool`, `derive_choice` or untyped `derive`), one scripted provider sequence of
faults (`F`), invalid answers (`x`) and a valid answer, one pair of bounds (`--max-invalid-answers`,
`--max-provider-faults` in {0, 1, 2}) and one call budget: the default, the exact number of journal
rows the run needs, and one less. The oracle states what the journal must hold afterwards: the
marker rows with their kinds and attempt numbers, the receipt's shape and reason, the result or
diagnostic, the uncertain intents and the provider calls. Both engines must equal the oracle and
each other. The corpus is generated, so every sequence that terminates within the bounds exists
by construction (1,035 cases at these bounds); the suite runs a fixed one-in-eight sample, and
`PRIMORDIAL_CONFORMANCE_FULL=1` runs all of them.

Origin: the third review pass of 2026-11-05 ran this driver by hand (zero divergences after the
first two passes had found nine by the same method); RSI pass 4 named it the missing instrument.
"""
import hashlib
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LANGUAGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LANGUAGE))

from eval import shim  # noqa: E402
from primordial.general_runtime import inspect_general  # noqa: E402

F = "F"
DEFAULT_BUDGET = 100
PROGRAMS = {
    "i64": 'module main; task main(q: Text) -> Outcome<I64> effects [store.write, store.read, model.call] { return derive_i64(remember(q)); }',
    "bool": 'module main; task main(q: Text) -> Outcome<Bool> effects [store.write, store.read, model.call] { return derive_bool(remember(q)); }',
    "choice": 'module main; task main(q: Text) -> Outcome<Text> effects [store.write, store.read, model.call] { return derive_choice(remember(q), ["crash", "docs", "perf"]); }',
    "derive": 'module main; task main(q: Text) -> Text effects [store.write, store.read, model.call] { return artifact_text(derive(remember(q))); }',
}
# The valid scripted answer and its typed value, and the rejection reason of the invalid answer `x`.
TYPED = {"i64": ("7", 7, "not a single integer"), "bool": ("true", True, "not true or false"), "choice": ("docs", "docs", "not one of the options")}


def oracle(prog, seq, max_invalid, max_faults, budget):
    """The expected journal summary, or None when the sequence does not terminate the call."""
    typed = prog != "derive"
    if budget <= 0:
        return dict(rc=1, result="E_BUDGET", calls=0, markers=[], receipts=[], uncertain=0, rows=0)
    attempt = faults = 0
    rows = 1  # the intent
    markers, calls = [], 0
    for event in seq:
        calls += 1
        if event is F:
            if faults >= max_faults:
                return dict(rc=1, result="E_EFFECT_UNCERTAIN", calls=calls, markers=markers, receipts=[], uncertain=1, rows=rows)
            faults += 1
            if rows >= budget:
                return dict(rc=1, result="E_BUDGET", calls=calls, markers=markers, receipts=[], uncertain=1, rows=rows)
            rows += 1
            markers.append(("provider-fault", len(markers) + 2, "E_PROVIDER_EXIT", False))
            continue
        if not typed:
            return dict(rc=0, result="hello", calls=calls, markers=markers, receipts=[(None, "<absent>", False)], uncertain=0, rows=rows)
        valid, value, reason = TYPED[prog]
        if event == valid:
            return dict(rc=0, result=("Ok", [value]), calls=calls, markers=markers, receipts=[("Ok", "<absent>", True)], uncertain=0, rows=rows)
        attempt += 1
        if attempt > max_invalid:
            # The last rejected answer is no marker: the receipt records it.
            return dict(rc=0, result=("Err", ["E_MODEL_SHAPE"]), calls=calls, markers=markers,
                        receipts=[("Err", reason, True)], uncertain=0, rows=rows)
        if rows >= budget:
            return dict(rc=1, result="E_BUDGET", calls=calls, markers=markers, receipts=[], uncertain=1, rows=rows)
        rows += 1
        markers.append(("invalid-answer", len(markers) + 2, reason, True))
    return None


def corpus():
    """Every distinct terminating sequence at every bound pair, at three budgets each."""
    out = []
    for max_invalid, max_faults in itertools.product((0, 1, 2), repeat=2):
        for prog, (valid, _, _) in TYPED.items():
            seen = set()
            for n in range(1, max_invalid + max_faults + 3):
                for body in itertools.product(("x", F), repeat=n):
                    for tail in ((valid,), ()):
                        seq = list(body) + list(tail)
                        expected = oracle(prog, seq, max_invalid, max_faults, DEFAULT_BUDGET)
                        if expected is None:
                            continue
                        seq = seq[:expected["calls"]]
                        if tuple(seq) in seen:
                            continue
                        seen.add(tuple(seq))
                        for budget in sorted({DEFAULT_BUDGET, expected["rows"], expected["rows"] - 1}):
                            if budget >= 0:
                                out.append((f"{prog}-I{max_invalid}F{max_faults}-{''.join('f' if a is F else ('v' if a == valid else a) for a in seq)}-B{budget}",
                                            prog, seq, max_invalid, max_faults, budget))
        for faults in range(0, max_faults + 2):
            seq = [F] * faults + ["hello"]
            expected = oracle("derive", seq, max_invalid, max_faults, DEFAULT_BUDGET)
            seq = seq[:expected["calls"]]
            for budget in sorted({DEFAULT_BUDGET, expected["rows"], expected["rows"] - 1}):
                if budget >= 0:
                    out.append((f"derive-I{max_invalid}F{max_faults}-{''.join('f' if a is F else 't' for a in seq)}-B{budget}",
                                "derive", seq, max_invalid, max_faults, budget))
    return out


CORPUS = corpus()
SAMPLE = CORPUS if os.environ.get("PRIMORDIAL_CONFORMANCE_FULL") else CORPUS[::8]


def summarize(returncode, stdout, stderr, store, run_id, shim_dir):
    try:
        body = json.loads(stdout) if stdout.strip() else {"stderr": stderr[-400:]}
    except ValueError:
        body = {"stdout": stdout[-300:], "stderr": stderr[-300:]}
    if store.exists():
        state = inspect_general(store, run_id)
    else:
        state = {"retries": [], "provider_receipts": [], "uncertain": [], "intents": []}
    calls = [c for c in shim.read_calls(shim_dir) if c.get("event") in ("call", "fault")]
    markers = [json.loads(r["identity"]) for r in state["retries"]]
    result = body.get("result")
    if result is None:
        result = body.get("diagnostic") or body.get("error") or body
        if isinstance(result, dict):
            result = result.get("code", result)
    elif isinstance(result, dict):
        result = (result["tag"], result["values"]) if "tag" in result else "artifact"
    receipts = []
    for row in state["provider_receipts"]:
        receipt = json.loads(row["body"])
        receipts.append((receipt.get("shape"), receipt.get("reason", "<absent>"), bool(receipt.get("answer_artifact"))))
    return dict(rc=returncode, result=result, calls=len(calls),
                markers=[(m["kind"], m["attempt"], m.get("reason"), "text" in m) for m in markers],
                receipts=receipts, uncertain=len(state["uncertain"]), rows=len(state["intents"]) + len(state["retries"]))


class TypedConformanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="primordial-conformance-")
        cls.root = Path(cls.tmp.name)
        cls.env = dict(os.environ, PYTHONPATH=str(LANGUAGE))
        cls.src = cls.root / "src"
        cls.src.mkdir()
        for name, source in PROGRAMS.items():
            (cls.src / f"{name}.prm").write_text(source + "\n")
        cls.native = bool(shutil.which("cargo"))
        cls.binaries, cls.locks = {}, {}
        for name in PROGRAMS:
            locked = subprocess.run([sys.executable, "-m", "primordial", "lock", str(cls.src / f"{name}.prm"), "--root", str(cls.src),
                                     "--output", str(cls.root / f"{name}.lock"), "--json"], capture_output=True, text=True, env=cls.env)
            if locked.returncode:
                raise AssertionError(f"lock {name}: {locked.stdout}{locked.stderr}")
            cls.locks[name] = cls.root / f"{name}.lock"
        if not cls.native:
            return
        from primordial import native_backend
        runtime = native_backend.runtime_hash(LANGUAGE / "primordial" / "native_src")
        backend = hashlib.sha256((LANGUAGE / "primordial" / "native_backend.py").read_bytes()).hexdigest()
        cache = Path(os.environ.get("PRIMORDIAL_TEST_BINARY_CACHE", Path.home() / ".primordial" / "toolchains" / "test-binary-cache"))
        cache.mkdir(parents=True, exist_ok=True)
        for name, source in PROGRAMS.items():
            key = hashlib.sha256((source + runtime + backend).encode("utf-8")).hexdigest()
            cached = cache / f"conformance-{name}-{key[:16]}"
            if cached.exists():
                shutil.copy2(cached, cls.root / name)
            else:
                compiled = subprocess.run([sys.executable, "-m", "primordial", "compile", str(cls.src / f"{name}.prm"), "--root", str(cls.src),
                                           "--output", str(cls.root / name), "--json"], capture_output=True, text=True, env=cls.env, timeout=600)
                if compiled.returncode:
                    raise AssertionError(f"compile {name}: {compiled.stdout}{compiled.stderr}")
                shutil.copy2(cls.root / name, cached)
            cls.binaries[name] = cls.root / name

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_case(self, engine, case, detached=False):
        name, prog, seq, max_invalid, max_faults, budget = case
        where = self.root / f"{engine}-{'d-' if detached else ''}{name}"
        where.mkdir()
        shim_dir = where / "shim"
        binary = shim.generate(shim_dir, mode="stub", fault_call=0, crash_call=0, answers=["" if a is F else a for a in seq],
                               fault_calls=[i + 1 for i, a in enumerate(seq) if a is F])
        common = ["--store", str(where / "store.sqlite"), "--run-id", "run", "--allow", "store.read,store.write,model.call",
                  "--inputs", json.dumps({"q": "question"}), "--provider", "claude", "--json",
                  "--max-invalid-answers", str(max_invalid), "--max-provider-faults", str(max_faults), "--max-calls", str(budget)]
        if detached:
            common += ["--detached-calls", "--timeout", "5"]
        env = dict(self.env)
        if engine == "native":
            argv = [str(self.binaries[prog]), "--lock", str(self.locks[prog]), *common, "--provider-executable", str(binary)]
        else:
            (where / "bin").mkdir()
            os.symlink(binary, where / "bin" / "claude")
            env["PATH"] = str(where / "bin") + os.pathsep + env["PATH"]
            argv = [sys.executable, "-m", "primordial", "run", str(self.src / f"{prog}.prm"), "--root", str(self.src),
                    "--lock", str(self.locks[prog]), *common]
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=120, env=env)
        return summarize(proc.returncode, proc.stdout, proc.stderr, where / "store.sqlite", "run", shim_dir)

    def check(self, engine, detached=False, sample=None):
        sample = SAMPLE if sample is None else sample
        with ThreadPoolExecutor(max_workers=4) as pool:
            observed = list(pool.map(lambda case: self.run_case(engine, case, detached), sample))
        for case, got in zip(sample, observed):
            name, prog, seq, max_invalid, max_faults, budget = case
            with self.subTest(case=name):
                self.assertEqual(got, oracle(prog, seq, max_invalid, max_faults, budget))

    def test_corpus_is_generated_by_construction(self):
        self.assertEqual(len(CORPUS), 1035)
        self.assertEqual(len({c[0] for c in CORPUS}), len(CORPUS), "case names are unique")
        self.assertEqual({case[1] for case in CORPUS}, set(PROGRAMS))

    def test_reference_matches_the_oracle(self):
        self.check("python")

    def test_binary_matches_the_oracle(self):
        if not self.native:
            self.skipTest("cargo not installed")
        self.check("native")

    def test_both_engines_match_the_oracle_with_detached_calls(self):
        # `--detached-calls` (2026-11-05) changes which process runs the provider, never the journal:
        # the same oracle holds on both engines with a worker in the loop, faults and budgets included.
        sample = CORPUS[4::16]
        self.check("python", detached=True, sample=sample)
        if self.native:
            self.check("native", detached=True, sample=sample)


if __name__ == "__main__":
    unittest.main()
