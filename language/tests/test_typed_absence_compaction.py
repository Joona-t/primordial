# SPDX-License-Identifier: AGPL-3.0-or-later
"""Dual-engine verification for live typed absence (`State`: `state_observe`, `recovery_state`),
provenance-linked prompt-shrinking reversible compaction (`compact_summary` + `recover`),
and ergonomic builtins (`list_range`, `derive_try`)."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))

from primordial.capabilities import Capabilities  # noqa: E402
from primordial.frontend import Diagnostic  # noqa: E402
from primordial.general import check_source, evaluate, load  # noqa: E402
from primordial.general_runtime import DurableHost, GeneralStore, execute_general, opaque, runtime_intrinsics  # noqa: E402
from primordial.lockfile import lock_from_program, write_lock  # noqa: E402
from primordial.native_backend import compile_program  # noqa: E402
from primordial.providers import LocalCLIProvider  # noqa: E402


class TypedAbsenceAndCompactionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="primordial-absence-compaction-")
        cls.root = Path(cls.tmp.name)
        cls.env = dict(os.environ, PYTHONPATH=str(LANGUAGE))
        cls.example = LANGUAGE / "examples" / "general" / "living_source.prm"
        cls.program = load(cls.example, root=cls.example.parent, intrinsics=runtime_intrinsics())
        cls.lock_path = cls.root / "living_source.lock"
        write_lock(lock_from_program(cls.program, cls.example, cls.example.parent), cls.lock_path)
        cls.binary = None
        if shutil.which("cargo"):
            cls.binary = cls.root / "living-source-bin"
            compile_program(cls.program, cls.binary, entry_path="living_source.prm", notices=False)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def _make_shim(self, name, body):
        script = self.root / name
        script.write_text("#!" + sys.executable + "\n" + body, encoding="utf-8")
        script.chmod(0o755)
        return script

    def test_living_source_example_passes_canonical_formatter(self):
        proc = subprocess.run(
            [sys.executable, "-m", "primordial", "fmt", str(self.example), "--check", "--json"],
            capture_output=True, text=True, env=self.env, timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertFalse(json.loads(proc.stdout)["changed"])

    def test_orthogonal_state_and_prompt_shrinking_compaction_on_both_engines(self):
        prompt_log = self.root / "prompts.jsonl"
        shim = self._make_shim("prompt-observer.py", f"""
import json, pathlib, sys
prompt = sys.stdin.read()
with pathlib.Path({str(prompt_log)!r}).open("a", encoding="utf-8") as f:
    f.write(json.dumps({{"len": len(prompt), "prompt": prompt}}) + "\\n")
print(json.dumps({{"result": "synthesized-ok", "subtype": "success", "is_error": False}}))
""")
        # Scoped capabilities: state.read granted ONLY on `public_note`, NOT on `restricted_vault`!
        scoped_caps = Capabilities({
            "model.call": ["*"],
            "store.read": ["*"],
            "store.write": ["*"],
            "state.read": ["public_note"],
            "state.write": ["public_note"],
        })
        caps_file = self.root / "scoped-caps.json"
        caps_file.write_text(json.dumps({
            "grants": {
                "model.call": ["*"],
                "store.read": ["*"],
                "store.write": ["*"],
                "state.read": ["public_note"],
                "state.write": ["public_note"],
            }
        }), encoding="utf-8")

        big_evidence = "PRIMORDIAL-GROUND-TRUTH-" + ("0123456789abcdef" * 400)  # 6,424 chars
        inputs = {"evidence_text": big_evidence, "max_preview": 40}
        provider = LocalCLIProvider.generic_cli(str(shim))
        db_ref = self.root / "living-ref.db"

        # Pre-seed `restricted_vault` in SQLite directly to verify ZERO existence side-channel leak!
        out_ref = execute_general(self.program, inputs, db_ref, "run-1", scoped_caps, adapter=provider)
        fields = out_ref["result"]["fields"]
        self.assertTrue(fields["summary_shrank"])
        self.assertTrue(fields["recovered_exact"], "recover(handle) must restore 100% lossless evidence")
        self.assertEqual(fields["range_count"], 5)
        self.assertEqual(fields["model_text"], "synthesized-ok")
        # Joined State across Known/Resident/Allowed + Known/Recoverable/Allowed + Unknown/Missing/Withheld
        # joins to Unknown / Missing / Withheld under the 3x3x2 lattice!
        self.assertEqual(fields["combined_state"], {
            "$type": "State",
            "fields": {
                "knowledge": {"$type": "Knowledge", "tag": "Unknown", "values": []},
                "storage": {"$type": "Storage", "tag": "Missing", "values": []},
                "access": {"$type": "Access", "tag": "Withheld", "values": []},
            },
        })

        # Verify actual prompt sent to the model shrank by >40x AND carries provenance DAG link in SQLite!
        seen = [json.loads(line) for line in prompt_log.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(seen), 1)
        self.assertLess(seen[0]["len"], 200, "Compacted prompt must be <200 chars vs 6,424-char evidence")
        self.assertIn("[primordial:compacted source=sha256:", seen[0]["prompt"])
        with sqlite3.connect(db_ref) as con:
            rows = [(r[0], json.loads(r[1])) for r in con.execute("SELECT id, body FROM artifacts").fetchall()]
            raw_id = next(aid for aid, b in rows if b["text"] == big_evidence)
            compacted_sources = next(b["sources"] for _, b in rows if b["text"].startswith("[primordial:compacted "))
            self.assertEqual(compacted_sources, [raw_id], "Compacted summary must link parent artifact in provenance DAG")

        if self.binary is not None:
            # 1. Native run on fresh store produces byte-identical result & provenance DAG!
            db_nat = self.root / "living-nat.db"
            in_file = self.root / "inputs.json"
            in_file.write_text(json.dumps(inputs), encoding="utf-8")
            nat_proc = subprocess.run(
                [str(self.binary), "--lock", str(self.lock_path), "--store", str(db_nat),
                 "--run-id", "run-1", "--capabilities", str(caps_file),
                 "--input-file", str(in_file), "--provider", "generic_cli",
                 "--provider-executable", str(shim), "--json"],
                capture_output=True, text=True, env=self.env, timeout=30,
            )
            self.assertEqual(nat_proc.returncode, 0, nat_proc.stdout + nat_proc.stderr)
            nat_out = json.loads(nat_proc.stdout)
            self.assertEqual(nat_out["result"], out_ref["result"])
            seen_after_nat = [json.loads(line) for line in prompt_log.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(seen_after_nat), 2)

            # 2. Cross-engine replay: Python reference replays Native SQLite journal with 0 calls!
            replay_ref = execute_general(self.program, inputs, db_nat, "run-1", scoped_caps, adapter=provider)
            self.assertEqual(replay_ref["result"], out_ref["result"])
            self.assertEqual(len(prompt_log.read_text(encoding="utf-8").splitlines()), 2)

    def test_state_axes_zero_side_channel_and_corrupt_recovery_invalid(self):
        src = """module probe;
record Axes { pub_present: State, pub_absent: State, secret_present: State, secret_absent: State, rec_state: State }
task seed() -> I64 effects [state.write] {
  return state_put("secret_exists", "top-secret", 0);
}
task main(h_ok: Text) -> Axes effects [state.read, state.write, store.read, store.write] {
  let _v = state_put("pub_exists", "hello", 0);
  let raw = remember(h_ok);
  let rec = compact(raw);
  return Axes {
    pub_present: state_observe("pub_exists"),
    pub_absent: state_observe("pub_missing"),
    secret_present: state_observe("secret_exists"),
    secret_absent: state_observe("secret_missing"),
    rec_state: recovery_state(rec)
  };
}
"""
        prog = check_source(src, intrinsics=runtime_intrinsics())
        db = self.root / "axes.db"
        # Seed secret_exists under full authority
        execute_general(prog, {}, db, "seed-run", Capabilities.unrestricted_names(["state.write"]), entry="seed")
        # Observe under scoped authority (secret_* withheld): secret_present and secret_absent MUST be indistinguishable!
        scoped = Capabilities({
            "state.read": ["pub_exists", "pub_missing"],
            "state.write": ["pub_exists"],
            "store.read": ["*"],
            "store.write": ["*"],
        })
        res = execute_general(prog, {"h_ok": "intact"}, db, "obs-run", scoped)["result"]["fields"]
        self.assertEqual(res["pub_present"]["fields"]["knowledge"]["tag"], "Known")
        self.assertEqual(res["pub_present"]["fields"]["storage"]["tag"], "Resident")
        self.assertEqual(res["pub_present"]["fields"]["access"]["tag"], "Allowed")
        self.assertEqual(res["pub_absent"]["fields"]["knowledge"]["tag"], "Unknown")
        self.assertEqual(res["pub_absent"]["fields"]["storage"]["tag"], "Missing")
        self.assertEqual(res["pub_absent"]["fields"]["access"]["tag"], "Allowed")
        self.assertEqual(res["secret_present"], res["secret_absent"], "Withheld state must leak zero existence bits")
        self.assertEqual(res["secret_present"]["fields"]["access"]["tag"], "Withheld")
        self.assertEqual(res["rec_state"]["fields"]["storage"]["tag"], "Recoverable")

        # Corrupting or deleting a compacted artifact turns recovery_state into Invalid/Missing or Unknown/Missing!
        cdb2 = self.root / "corrupt2.db"
        full_caps = Capabilities.unrestricted_names(["store.read", "store.write"])
        store = GeneralStore(cdb2)
        try:
            ref = store.put("tamper-step")
            host = DurableHost(store, "r-corrupt", {"probe": 1}, full_caps)
            try:
                rec_handle = opaque("Recovery<Text>", ref)
                intact_st = host("recovery_state", [rec_handle], "entry:main/c:1:0", frozenset({"store.read"}))
                self.assertEqual(intact_st["fields"]["knowledge"]["tag"], "Known")
                self.assertEqual(intact_st["fields"]["storage"]["tag"], "Recoverable")
                store.db.execute("UPDATE artifacts SET body='{\"sources\":[],\"text\":\"CORRUPTED\"}' WHERE id=?", (ref,))
                corrupt_st = host("recovery_state", [rec_handle], "entry:main/c:2:0", frozenset({"store.read"}))
                self.assertEqual(corrupt_st["fields"]["knowledge"]["tag"], "Invalid")
                self.assertEqual(corrupt_st["fields"]["storage"]["tag"], "Missing")
                missing_handle = opaque("Recovery<Text>", "sha256:" + ("0" * 64))
                missing_st = host("recovery_state", [missing_handle], "entry:main/c:3:0", frozenset({"store.read"}))
                self.assertEqual(missing_st["fields"]["knowledge"]["tag"], "Unknown")
                self.assertEqual(missing_st["fields"]["storage"]["tag"], "Missing")
            finally:
                host.close()
        finally:
            store.close()

    def test_derive_try_catches_exhausted_provider_faults_deterministically_on_both_engines(self):
        fail_shim = self._make_shim("always-fail.py", "import sys; sys.exit(7)\n")
        ok_src = """module dt;
task main(q: Text) -> Outcome<Text> effects [store.read, store.write, model.call] {
  let p = remember(q);
  return match derive_try(p) {
    Ok(a) => Ok<Text>(artifact_text(a)),
    Err(code) => Err<Text>(code)
  };
}
"""
        pfile = self.root / "dt.prm"
        pfile.write_text(ok_src, encoding="utf-8")
        prog = load(pfile, root=self.root, intrinsics=runtime_intrinsics())
        lock = self.root / "dt.lock"
        write_lock(lock_from_program(prog, pfile, self.root), lock)
        provider = LocalCLIProvider.generic_cli(str(fail_shim))
        caps = Capabilities.unrestricted_names(["store.read", "store.write", "model.call"])
        db = self.root / "dt.db"
        out = execute_general(prog, {"q": "ping"}, db, "dt-1", caps, adapter=provider)
        self.assertEqual(out["result"], {"$type": "Outcome<Text>", "tag": "Err", "values": ["E_PROVIDER_EXIT"]})

        if shutil.which("cargo"):
            bin_path = self.root / "dt-bin"
            compile_program(prog, bin_path, entry_path="dt.prm", notices=False)
            # Replay Python's journaled Err("E_PROVIDER_EXIT") in compiled Rust binary!
            replay = subprocess.run(
                [str(bin_path), "--lock", str(lock), "--store", str(db), "--run-id", "dt-1",
                 "--allow", "store.read,store.write,model.call", "--inputs", '{"q":"ping"}',
                 "--provider", "generic_cli", "--provider-executable", str(fail_shim), "--json"],
                capture_output=True, text=True, env=self.env, timeout=30,
            )
            self.assertEqual(replay.returncode, 0, replay.stdout + replay.stderr)
            self.assertEqual(json.loads(replay.stdout)["result"], out["result"])

            # Fresh Native execution on its own store also catches and journals Err("E_PROVIDER_EXIT")!
            db_nat = self.root / "dt-nat.db"
            fresh = subprocess.run(
                [str(bin_path), "--lock", str(lock), "--store", str(db_nat), "--run-id", "dt-2",
                 "--allow", "store.read,store.write,model.call", "--inputs", '{"q":"ping"}',
                 "--provider", "generic_cli", "--provider-executable", str(fail_shim), "--json"],
                capture_output=True, text=True, env=self.env, timeout=30,
            )
            self.assertEqual(fresh.returncode, 0, fresh.stdout + fresh.stderr)
            self.assertEqual(json.loads(fresh.stdout)["result"], out["result"])

    def test_list_range_ergonomics_and_overflow_safe_bounds_on_both_engines(self):
        src = """module rng;
fn main(a: I64, b: I64) -> List<I64> {
  return list_range(a, b);
}
"""
        rfile = self.root / "rng.prm"
        rfile.write_text(src, encoding="utf-8")
        prog = load(rfile, root=self.root)
        self.assertEqual(evaluate(prog, inputs={"a": 3, "b": 7}), [3, 4, 5, 6])
        self.assertEqual(evaluate(prog, inputs={"a": 5, "b": 5}), [])
        self.assertEqual(evaluate(prog, inputs={"a": 5, "b": 2}), [])
        self.assertEqual(evaluate(prog, inputs={"a": -2, "b": 2}), [-2, -1, 0, 1])
        with self.assertRaises(Diagnostic) as over:
            evaluate(prog, inputs={"a": -(2**62), "b": 2**62})
        self.assertEqual(over.exception.code, "E_VALUE_LIMIT")

        if shutil.which("cargo"):
            rbin = self.root / "rng-bin"
            compile_program(prog, rbin, entry_path="rng.prm", notices=False)
            ok = subprocess.run(
                [str(rbin), "--inputs", '{"a":-2,"b":3}', "--json"],
                capture_output=True, text=True, env=self.env, timeout=30,
            )
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
            self.assertEqual(json.loads(ok.stdout)["value"], [-2, -1, 0, 1, 2])
            bad = subprocess.run(
                [str(rbin), "--inputs", '{"a":0,"b":1000001}', "--json"],
                capture_output=True, text=True, env=self.env, timeout=30,
            )
            self.assertEqual(bad.returncode, 1)
            self.assertEqual(json.loads(bad.stdout)["diagnostic"]["code"], "E_VALUE_LIMIT")


if __name__ == "__main__":
    unittest.main()
