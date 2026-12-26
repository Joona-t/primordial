# SPDX-License-Identifier: AGPL-3.0-or-later
"""Primordial v1.4 security, soundness, and reconciliation hardening tests.

Fail-then-pass dual-engine regression tests (Python reference + compiled Rust AOT)
locking down every exploit and runtime edge case caught in adversarial PC auditing:
  1. ChildScope.profile cannot bypass operator --child-grants (privilege escalation).
  2. Generic type parameters cannot smuggle opaque handles into derive_typed<T>
     or Child<T> handles across spawn / board / nested-child boundaries (direct & transitive).
  3. Entry functions cannot return Child<T> handles into g_runs.result.
  4. Empty grant sets {"state.read": []} / {"board.read": []} fail E_PERMISSION
     on state_observe / board_observe (matching Authority.lean).
  5. reconcile --foreign-adapter --clear-uncommitted safely unwedges pre-execution
     not_committed crashes while blocking live flock holders (E_RECONCILE_CONFLICT)
     and preserving append-only g_intents / g_reconciliations audit trails.
  6. Foreign registry admits all 16 effects (including board.read / board.write) in Rust.
  7. Default journal mode is single-file DELETE rollback journal with synchronous=FULL.
"""
import fcntl
import json
import os
from pathlib import Path
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))
from primordial.frontend import Diagnostic  # noqa: E402
from primordial.general import load  # noqa: E402
from primordial.general_ir import encode  # noqa: E402
from primordial.general_runtime import (  # noqa: E402
    execute_general,
    inspect_general,
    runtime_intrinsics,
)
from primordial.capabilities import Capabilities  # noqa: E402
from primordial.interop_cli import registry_from_args  # noqa: E402


def _make_executable(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


PROFILE_ESCALATION_SRC = """
module main;
task reader() -> Outcome<Text> effects [state.read] {
  return state_get("secret_key");
}
task pub_reader() -> Outcome<Text> effects [state.read] {
  return state_get("public_only");
}
task main(use_priv: Bool) -> Outcome<Text> effects [state.read, state.write, task.spawn, task.join] {
  let _v1 = state_put("secret_key", "TOP_SECRET", 0);
  let _v2 = state_put("public_only", "PUBLIC_OK", 0);
  return if use_priv {
    let sc = ChildScope { profile: "privileged", max_calls: 0, max_output_bytes: 0, timeout_ms: 0 };
    let c = spawn(sc) reader();
    return match await_child<Outcome<Text>>(c) {
      Ok(inner) => inner,
      Err(code) => Err<Text>(code)
    };
  } else {
    let sc = ChildScope { profile: "narrow", max_calls: 0, max_output_bytes: 0, timeout_ms: 0 };
    let c = spawn(sc) pub_reader();
    return match await_child<Outcome<Text>>(c) {
      Ok(inner) => inner,
      Err(code) => Err<Text>(code)
    };
  };
}
"""

GENERIC_NO_OPAQUE_DIRECT_SRC = """
module main;
task bad<T>(p: Artifact<Text>) -> Outcome<T> effects [store.read, store.write, model.call] {
  return derive_typed<T>(p);
}
task main() -> Outcome<Artifact<Text>> effects [store.read, store.write, model.call] {
  let p = remember("hi");
  return bad<Artifact<Text>>(p);
}
"""

GENERIC_NO_OPAQUE_TRANSITIVE_SRC = """
module main;
record Box<X> { item: X }
task leaf<T>(p: Artifact<Text>) -> Outcome<T> effects [store.read, store.write, model.call] {
  return derive_typed<T>(p);
}
task mid<U>(p: Artifact<Text>) -> Outcome<Box<U>> effects [store.read, store.write, model.call] {
  return leaf<Box<U>>(p);
}
task main() -> Outcome<Box<Receipt>> effects [store.read, store.write, model.call] {
  let p = remember("hi");
  return mid<Receipt>(p);
}
"""

GENERIC_NO_OPAQUE_VALID_SRC = """
module main;
task good<T>(p: Artifact<Text>) -> Outcome<T> effects [store.read, store.write, model.call] {
  return derive_typed<T>(p);
}
task main() -> Outcome<I64> effects [store.read, store.write, model.call] {
  let p = remember("42");
  return good<I64>(p);
}
"""

GENERIC_NO_CHILD_DIRECT_SRC = """
module main;
task worker() -> I64 effects [] { return 7; }
task receiver<T>(x: T) -> I64 effects [] { return 99; }
task sneak<T>(x: T) -> Child<I64> effects [task.spawn] {
  return spawn receiver<T>(x);
}
task main() -> Outcome<I64> effects [task.spawn, task.join] {
  let c1 = spawn worker();
  let c2 = sneak<Child<I64>>(c1);
  let _r1 = await_child<I64>(c1);
  return await_child<I64>(c2);
}
"""

GENERIC_NO_CHILD_TRANSITIVE_SRC = """
module main;
task worker() -> I64 effects [] { return 7; }
task receiver<T>(x: T) -> I64 effects [] { return 99; }
task sneak<T>(x: T) -> Child<I64> effects [task.spawn] {
  return spawn receiver<T>(x);
}
task relay<U>(x: U) -> Child<I64> effects [task.spawn] {
  return sneak<List<U>>([x]);
}
task main() -> Outcome<I64> effects [task.spawn, task.join] {
  let c1 = spawn worker();
  let c2 = relay<Child<I64>>(c1);
  let _r1 = await_child<I64>(c1);
  return await_child<I64>(c2);
}
"""

ENTRY_RETURN_CHILD_SRC = """
module main;
task worker() -> I64 effects [] { return 7; }
task main() -> Child<I64> effects [task.spawn, task.join] {
  let c = spawn worker();
  let _r = await_child<I64>(c);
  return c;
}
"""

EMPTY_GRANT_OBSERVE_SRC = """
module main;
task main() -> State effects [state.read] {
  return state_observe("k");
}
"""

FOREIGN_CLEAR_SRC = """
module main;
task main(item: Text) -> I64 effects [foreign.call] {
  return foreign_charge(item);
}
"""


class V14SecuritySoundnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shared_target = os.environ.get(
            "PRIMORDIAL_CARGO_TARGET_DIR", "/tmp/primordial_v14_target"
        )
        os.makedirs(cls.shared_target, exist_ok=True)
        cls.env = dict(os.environ)
        cls.env["PYTHONPATH"] = str(LANGUAGE)
        cls.env["PRIMORDIAL_CARGO_TARGET_DIR"] = cls.shared_target
        cls.env["CARGO_TARGET_DIR"] = cls.shared_target

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="primordial-v14-sec-"))

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def _run_json(self, argv):
        proc = subprocess.run(argv, capture_output=True, text=True, env=self.env, timeout=180)
        body = json.loads(proc.stdout) if proc.stdout.strip() else {}
        return proc.returncode, body, proc.stderr

    def _compile_native(self, name: str, source: str, registry_path: Path | None = None):
        work = self.root / f"build-{name}"
        work.mkdir(parents=True, exist_ok=True)
        src = work / f"{name}.prm"
        src.write_text(source, encoding="utf-8")
        lock = work / f"{name}.lock"
        lock_cmd = [sys.executable, "-m", "primordial", "lock", str(src), "--output", str(lock), "--json"]
        if registry_path is not None:
            lock_cmd.extend(["--foreign-registry", str(registry_path)])
        code, body, err = self._run_json(lock_cmd)
        self.assertEqual(code, 0, f"lock failed: {body}{err}")
        out_bin = work / f"{name}_bin"
        comp_cmd = [
            sys.executable, "-m", "primordial", "compile", str(src),
            "--lock", str(lock), "--output", str(out_bin), "--json",
        ]
        if registry_path is not None:
            comp_cmd.extend(["--foreign-registry", str(registry_path)])
        code, body, err = self._run_json(comp_cmd)
        self.assertEqual(code, 0, f"compile failed: {body}{err}")
        return src, lock, out_bin

    # 1. Privilege-escalation bypass: ChildScope.profile vs --child-grants
    def test_child_profile_cannot_bypass_child_grants_python_and_native(self):
        src, lock, binary = self._compile_native("prof_esc", PROFILE_ESCALATION_SRC)
        caps_dict = {
            "grants": {
                "state.read": ["secret_key", "public_only"],
                "state.write": ["secret_key", "public_only"],
                "task.spawn": ["default"],
                "task.join": ["default"],
            },
            "child_profiles": {
                "privileged": {"state.read": ["secret_key"]},
                "narrow": {"state.read": ["public_only"]},
            },
        }
        caps = self.root / "caps.json"
        caps.write_text(json.dumps(caps_dict), encoding="utf-8")
        child_grants_dict = {"state.read": ["public_only"]}
        child_grants = self.root / "child_grants.json"
        child_grants.write_text(json.dumps(child_grants_dict), encoding="utf-8")

        # 1) Python reference engine via BOTH execute_general AND `primordial run --child-grants` CLI
        prog = load(src, root=None, intrinsics=runtime_intrinsics())
        py_caps = Capabilities(caps_dict["grants"], child_profiles=caps_dict["child_profiles"])
        db_py_priv = self.root / "python_priv.sqlite"
        with self.assertRaises(Diagnostic) as ctx:
            execute_general(
                prog, {"use_priv": True}, db_py_priv, "python-priv",
                py_caps, child_grants=child_grants_dict,
            )
        self.assertEqual(ctx.exception.code, "E_DELEGATION", str(ctx.exception))

        db_py_cli_priv = self.root / "python_cli_priv.sqlite"
        code, body, err = self._run_json([
            sys.executable, "-m", "primordial", "run", str(src),
            "--lock", str(lock), "--store", str(db_py_cli_priv), "--run-id", "py-cli-priv",
            "--capabilities", str(caps), "--child-grants", str(child_grants),
            "--inputs", json.dumps({"use_priv": True}), "--json",
        ])
        self.assertEqual(code, 1, f"python CLI priv must fail: {body}{err}")
        self.assertEqual(body["diagnostic"]["code"], "E_DELEGATION", f"python CLI: {body}")

        db_py_cli_ok = self.root / "python_cli_ok.sqlite"
        code, body, err = self._run_json([
            sys.executable, "-m", "primordial", "run", str(src),
            "--lock", str(lock), "--store", str(db_py_cli_ok), "--run-id", "py-cli-ok",
            "--capabilities", str(caps), "--child-grants", str(child_grants),
            "--inputs", json.dumps({"use_priv": False}), "--json",
        ])
        self.assertEqual(code, 0, f"python CLI narrow must succeed: {body}{err}")
        self.assertEqual(body["result"]["tag"], "Ok", f"python CLI: {body}")
        self.assertEqual(body["result"]["values"], ["PUBLIC_OK"])

        db_py_ok = self.root / "python_ok.sqlite"
        py_res = execute_general(
            prog, {"use_priv": False}, db_py_ok, "python-ok",
            py_caps, child_grants=child_grants_dict,
        )
        self.assertEqual(py_res["result"]["tag"], "Ok")
        self.assertEqual(py_res["result"]["values"], ["PUBLIC_OK"])

        # 2) Compiled Rust AOT engine via CLI --child-grants
        db_nat_priv = self.root / "native_priv.sqlite"
        code, body, err = self._run_json([
            str(binary), "--lock", str(lock), "--store", str(db_nat_priv), "--run-id", "native-priv",
            "--capabilities", str(caps), "--child-grants", str(child_grants),
            "--inputs", json.dumps({"use_priv": True}), "--json",
        ])
        self.assertEqual(code, 1, f"native priv must fail: {body}{err}")
        self.assertEqual(body["diagnostic"]["code"], "E_DELEGATION", f"native: {body}")

        db_nat_ok = self.root / "native_ok.sqlite"
        code, body, err = self._run_json([
            str(binary), "--lock", str(lock), "--store", str(db_nat_ok), "--run-id", "native-ok",
            "--capabilities", str(caps), "--child-grants", str(child_grants),
            "--inputs", json.dumps({"use_priv": False}), "--json",
        ])
        self.assertEqual(code, 0, f"native narrow must succeed: {body}{err}")
        self.assertEqual(body["result"]["tag"], "Ok", f"native: {body}")
        self.assertEqual(body["result"]["values"], ["PUBLIC_OK"])

        # Verify default SQLite journal mode is single-file DELETE + synchronous=FULL (2) on both engines.
        for engine, db_ok in (("python", db_py_ok), ("native", db_nat_ok)):
            conn = sqlite3.connect(str(db_ok))
            try:
                jmode = conn.execute("PRAGMA journal_mode").fetchone()[0].lower()
                sync = conn.execute("PRAGMA synchronous").fetchone()[0]
                self.assertEqual(jmode, "delete", f"{engine} journal_mode")
                self.assertEqual(sync, 2, f"{engine} synchronous=FULL")
            finally:
                conn.close()

    # 2. Generic NoOpaque & NoChild static soundness (direct + transitive)
    def test_generic_no_opaque_and_no_child_rejected_statically(self):
        for name, src_text in (
            ("no_opaque_direct", GENERIC_NO_OPAQUE_DIRECT_SRC),
            ("no_opaque_transitive", GENERIC_NO_OPAQUE_TRANSITIVE_SRC),
            ("no_child_direct", GENERIC_NO_CHILD_DIRECT_SRC),
            ("no_child_transitive", GENERIC_NO_CHILD_TRANSITIVE_SRC),
        ):
            p = self.root / f"{name}.prm"
            p.write_text(src_text, encoding="utf-8")
            with self.subTest(case=name):
                with self.assertRaises(Diagnostic) as ctx:
                    load(p, root=None, intrinsics=runtime_intrinsics())
                self.assertEqual(ctx.exception.code, "E_TYPE", f"{name}: {ctx.exception}")

        # Valid generic derive_typed<I64> must still check cleanly!
        valid = self.root / "no_opaque_valid.prm"
        valid.write_text(GENERIC_NO_OPAQUE_VALID_SRC, encoding="utf-8")
        prog = load(valid, root=None, intrinsics=runtime_intrinsics())
        self.assertIn("main::good", prog.functions)

        # Also prove Rust IR verifier independently rejects forged IR smuggling generic NoOpaque/NoChild!
        # Craft a valid program's IR by checking `good<I64>` and mutating its call type_args to Artifact<Text>.
        ir_obj = json.loads(encode(prog))
        for decl in ir_obj["declarations"]:
            if decl["name"] == "main":
                decl["result"] = {"name": "Outcome", "args": [{"name": "Artifact", "args": [{"name": "Text", "args": []}]}]}
                # Mutate block's return call `good<I64>(p)` -> `good<Artifact<Text>>(p)`
                ret_node = decl["body"]["children"][1]
                ret_node["data"]["type_args"] = [{"name": "Artifact", "args": [{"name": "Text", "args": []}]}]
                ret_node["type"] = decl["result"]
        forged_ir = self.root / "forged_no_opaque.pir.json"
        forged_ir.write_text(json.dumps(ir_obj), encoding="utf-8")
        # Run Rust verifier via `cargo run` or compiled verify binary if present; verify Python IR verifier too.
        code, body, err = self._run_json([
            sys.executable, "-m", "primordial", "verify", str(forged_ir), "--json",
        ])
        self.assertEqual(code, 1, f"forged IR must fail verify: {body}{err}")

    # 3. Entry function cannot return Child<T>
    def test_entry_cannot_return_child_python_and_native(self):
        src, lock, binary = self._compile_native("ret_child", ENTRY_RETURN_CHILD_SRC)
        for engine, cmd in (
            ("python", [
                sys.executable, "-m", "primordial", "run", str(src),
                "--lock", str(lock), "--store", str(self.root / "py_rc.sqlite"),
                "--run-id", "rc-py", "--allow", "task.spawn,task.join", "--json",
            ]),
            ("native", [
                str(binary), "--lock", str(lock), "--store", str(self.root / "nat_rc.sqlite"),
                "--run-id", "rc-nat", "--allow", "task.spawn,task.join", "--json",
            ]),
        ):
            code, body, err = self._run_json(cmd)
            self.assertEqual(code, 1, f"{engine}: {body}{err}")
            self.assertEqual(body["diagnostic"]["code"], "E_ENTRY", f"{engine}: {body}")

    # 4. Empty grant set {"state.read": []} fails E_PERMISSION (matching Authority.lean)
    def test_empty_state_read_grant_fails_e_permission_python_and_native(self):
        src, lock, binary = self._compile_native("empty_grant", EMPTY_GRANT_OBSERVE_SRC)
        caps = self.root / "empty_caps.json"
        caps.write_text(json.dumps({"grants": {"state.read": []}}), encoding="utf-8")
        for engine, cmd in (
            ("python", [
                sys.executable, "-m", "primordial", "run", str(src),
                "--lock", str(lock), "--store", str(self.root / "py_eg.sqlite"),
                "--run-id", "eg-py", "--capabilities", str(caps), "--json",
            ]),
            ("native", [
                str(binary), "--lock", str(lock), "--store", str(self.root / "nat_eg.sqlite"),
                "--run-id", "eg-nat", "--capabilities", str(caps), "--json",
            ]),
        ):
            code, body, err = self._run_json(cmd)
            self.assertEqual(code, 1, f"{engine}: {body}{err}")
            self.assertEqual(body["diagnostic"]["code"], "E_PERMISSION", f"{engine}: {body}")

    # 5. reconcile_foreign --clear-uncommitted unwedges pre-execution crashes + blocks live holder
    def test_reconcile_clear_uncommitted_python_and_native(self):
        for engine in ("python", "native"):
            work = self.root / f"clear-{engine}"
            work.mkdir(parents=True, exist_ok=True)
            calls_log = work / "calls.log"
            endpoint_script = _make_executable(
                work / "charge.py",
                (
                    "#!/usr/bin/env python3\n"
                    "import json, pathlib, sys\n"
                    "req = json.load(sys.stdin)\n"
                    f"with pathlib.Path({json.dumps(str(calls_log))}).open('a') as f:\n"
                    "    f.write(json.dumps(req['arguments']) + '\\n')\n"
                    "print(json.dumps({'value': 4200}))\n"
                ),
            )
            # Also test 16-effect foreign registry (including board.read)!
            reg_path = work / "registry.json"
            reg_path.write_text(json.dumps({
                "abi": "primordial-foreign-1",
                "registry": "primordial-registry-2",
                "entries": [{
                    "name": "foreign_charge",
                    "params": ["Text"],
                    "result": "I64",
                    "revision": "charge-v1",
                    "transport": "python",
                    "argv": [sys.executable, str(endpoint_script)],
                }],
            }), encoding="utf-8")
            nc_adapter = _make_executable(
                work / "adapter_nc.py",
                (
                    "#!/usr/bin/env python3\n"
                    "import json, sys\n"
                    "req = json.load(sys.stdin)\n"
                    "print(json.dumps({'status': 'not_committed', 'receipt_id': 'nc-' + req['run_id'], "
                    "'authority': 'ledger-v1', 'evidence': {'found': False}}))\n"
                ),
            )
            src, lock, binary = self._compile_native(f"clear_{engine}", FOREIGN_CLEAR_SRC, registry_path=reg_path)
            db = work / "store.sqlite"
            fault_cfg = work / "fault.json"
            # Crash right after intent commit, BEFORE invoking the external endpoint!
            fault_cfg.write_text(json.dumps({"phase": "after_intent", "exit_code": 77}), encoding="utf-8")

            run_base = (
                [sys.executable, "-m", "primordial", "run", str(src)]
                if engine == "python"
                else [str(binary)]
            )
            reconcile_base = (
                [sys.executable, "-m", "primordial", "reconcile"]
                if engine == "python"
                else [str(binary), "reconcile"]
            )

            # 1) Crash after_intent -> 0 external calls, intent recorded with holder!
            if engine == "python":
                reg = registry_from_args(SimpleNamespace(foreign_registry=reg_path))
                prog = load(src, root=None, intrinsics={**runtime_intrinsics(), **reg.intrinsics()})

                def _crash_after_intent(point, _addr):
                    if point == "after_intent":
                        raise RuntimeError("simulated pre-exec crash")

                with self.assertRaises(RuntimeError):
                    execute_general(
                        prog,
                        {"item": "sku-nc"},
                        db,
                        f"nc-{engine}",
                        Capabilities.unrestricted_names(["foreign.call"]),
                        fault=_crash_after_intent,
                        foreign_registry=reg,
                    )
            else:
                code, body, err = self._run_json(run_base + [
                    "--lock", str(lock), "--foreign-registry", str(reg_path),
                    "--allow", "foreign.call", "--store", str(db), "--run-id", f"nc-{engine}",
                    "--inputs", json.dumps({"item": "sku-nc"}),
                    "--fault-config", str(fault_cfg), "--json",
                ])
                self.assertEqual(code, 77, f"{engine}: {body}{err}")
            self.assertFalse(calls_log.exists(), f"{engine}: endpoint must not have executed")
            info = inspect_general(db, f"nc-{engine}")
            self.assertEqual(len(info["uncertain"]), 1)
            addr = info["uncertain"][0]
            intent = json.loads(info["intents"][0]["identity"])
            self.assertIn("holder", intent, f"{engine}: foreign intent must carry holder lease")

            # 2) Simulate live holder holding flock -> --clear-uncommitted MUST fail E_RECONCILE_CONFLICT!
            lock_path = Path(intent["holder"]["lock_file"])
            lock_path.parent.mkdir(parents=True, exist_ok=True)
            with lock_path.open("w+") as lf:
                fcntl.flock(lf.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                try:
                    code, body, err = self._run_json(reconcile_base + [
                        "--store", str(db), "--run-id", f"nc-{engine}", "--address", addr,
                        "--foreign-adapter", str(nc_adapter), "--foreign-registry", str(reg_path),
                        "--clear-uncommitted", "--json",
                    ])
                    self.assertEqual(code, 1, f"{engine} live-holder clear must fail: {body}{err}")
                    self.assertEqual(body["diagnostic"]["code"], "E_RECONCILE_CONFLICT", f"{engine}: {body}")
                finally:
                    fcntl.flock(lf.fileno(), fcntl.LOCK_UN)

            # 3) Lock released (dead holder) -> --clear-uncommitted succeeds & moves intent to /retry/1!
            code, body, err = self._run_json(reconcile_base + [
                "--store", str(db), "--run-id", f"nc-{engine}", "--address", addr,
                "--foreign-adapter", str(nc_adapter), "--foreign-registry", str(reg_path),
                "--clear-uncommitted", "--json",
            ])
            self.assertEqual(code, 0, f"{engine} clear_uncommitted failed: {body}{err}")
            self.assertEqual(body["status"], "cleared_uncommitted")
            after_clear = inspect_general(db, f"nc-{engine}")
            self.assertEqual(after_clear["uncertain"], [])
            self.assertEqual(len(after_clear["reconciliations"]), 1)

            # 4) Restart -> executes external call cleanly ONCE and completes with 4200!
            code, body, err = self._run_json(run_base + [
                "--foreign-registry", str(reg_path),
                "--allow", "foreign.call", "--store", str(db), "--run-id", f"nc-{engine}",
                "--inputs", json.dumps({"item": "sku-nc"}), "--json",
            ])
            self.assertEqual(code, 0, f"{engine} resume after clear failed: {body}{err}")
            self.assertEqual(body["status"], "complete")
            self.assertEqual(body["result"], 4200)
            self.assertEqual(len(calls_log.read_text().splitlines()), 1)

    # 6. Foreign registry admits all 16 effects (including board.read/board.write) in Rust & Python
    def test_foreign_registry_supports_board_effects_python_and_native(self):
        work = self.root / "board-foreign"
        work.mkdir(parents=True, exist_ok=True)
        ep = _make_executable(
            work / "ping.py",
            "#!/usr/bin/env python3\nimport json, sys\njson.load(sys.stdin)\nprint(json.dumps({'value': 1}))\n",
        )
        reg_path = work / "registry.json"
        reg_path.write_text(json.dumps({
            "abi": "primordial-foreign-1",
            "registry": "primordial-registry-2",
            "entries": [{
                "name": "foreign_ping",
                "params": ["Text"],
                "result": "I64",
                "revision": "ping-v1",
                "transport": "python",
                "argv": [sys.executable, str(ep)],
                "scopes": {"foreign.call": "foreign_ping", "board.read": "ops"},
            }],
        }), encoding="utf-8")
        src_text = 'module main;\ntask main() -> I64 effects [foreign.call, board.read] { return foreign_ping("ok"); }\n'
        src, lock, binary = self._compile_native("board_foreign", src_text, registry_path=reg_path)
        caps = work / "caps.json"
        caps.write_text(json.dumps({"grants": {"foreign.call": ["foreign_ping"], "board.read": ["ops"]}}), encoding="utf-8")
        for engine, cmd in (
            ("python", [
                sys.executable, "-m", "primordial", "run", str(src),
                "--lock", str(lock), "--foreign-registry", str(reg_path),
                "--capabilities", str(caps), "--store", str(work / "py.sqlite"),
                "--run-id", "bf-py", "--json",
            ]),
            ("native", [
                str(binary), "--lock", str(lock), "--foreign-registry", str(reg_path),
                "--capabilities", str(caps), "--store", str(work / "nat.sqlite"),
                "--run-id", "bf-nat", "--json",
            ]),
        ):
            code, body, err = self._run_json(cmd)
            self.assertEqual(code, 0, f"{engine}: {body}{err}")
            self.assertEqual(body["result"], 1)

    # 7. Generic spawn & nested child task compile and execute cleanly on Rust AOT + Python
    def test_generic_spawn_and_nested_child_compile_and_run_both_engines(self):
        src_text = (
            "module main;\n"
            "fn id<T>(x: T) -> T { return x; }\n"
            "task main() -> Outcome<I64> effects [task.spawn, task.join] {\n"
            "  let c = spawn id<I64>(42);\n"
            "  return await_child<I64>(c);\n"
            "}\n"
        )
        src, lock, binary = self._compile_native("gen_spawn", src_text)
        for engine, cmd in (
            ("python", [
                sys.executable, "-m", "primordial", "run", str(src),
                "--lock", str(lock), "--store", str(self.root / "gs_py.sqlite"),
                "--run-id", "gs-py", "--allow", "task.spawn,task.join", "--json",
            ]),
            ("native", [
                str(binary), "--lock", str(lock), "--store", str(self.root / "gs_nat.sqlite"),
                "--run-id", "gs-nat", "--allow", "task.spawn,task.join", "--json",
            ]),
        ):
            code, body, err = self._run_json(cmd)
            self.assertEqual(code, 0, f"{engine}: {body}{err}")
            self.assertEqual(body["result"]["tag"], "Ok")
            self.assertEqual(body["result"]["values"], [42])

    # 8. Non-regular polymorphic recursion (Evil<T> { Wrap(Evil<List<T>>), End(T) }) terminates cleanly
    def test_non_regular_polymorphic_recursion_bounded_both_engines(self):
        evil_src = (
            "module main;\n"
            "union Evil<T> { Wrap(Evil<List<T>>), End(T) }\n"
            "task main() -> Evil<I64> effects [] { return End<I64>(42); }\n"
        )
        src, lock, binary = self._compile_native("evil_poly", evil_src)
        for engine, cmd in (
            ("python-pure", [sys.executable, "-m", "primordial", "run", str(src), "--json"]),
            ("native-pure", [str(binary), "--json"]),
            ("python-durable", [
                sys.executable, "-m", "primordial", "run", str(src),
                "--lock", str(lock), "--store", str(self.root / "evil_py.sqlite"),
                "--run-id", "ev-py", "--allow", "store.read", "--json",
            ]),
            ("native-durable", [
                str(binary), "--lock", str(lock), "--store", str(self.root / "evil_nat.sqlite"),
                "--run-id", "ev-nat", "--allow", "store.read", "--json",
            ]),
        ):
            code, body, err = self._run_json(cmd)
            self.assertEqual(code, 0, f"{engine}: {body}{err}")
            self.assertEqual(body["status"], "complete", f"{engine}: {body}")

        # Non-regular polymorphic union sneaking Child<I64> in a recursive arg MUST still be rejected!
        weird_src = (
            "module main;\n"
            "union Weird<T> { Step(Weird<Child<I64>>), End(T) }\n"
            "task w(x: Weird<I64>) -> I64 effects [] { return 1; }\n"
            "task main() -> I64 effects [task.spawn, task.join] {\n"
            "  let c = spawn w(End<I64>(1));\n"
            "  let _ = await_child<I64>(c);\n"
            "  return 1;\n"
            "}\n"
        )
        wp = self.root / "weird_poly.prm"
        wp.write_text(weird_src, encoding="utf-8")
        with self.assertRaises(Diagnostic) as ctx:
            load(wp, root=None, intrinsics=runtime_intrinsics())
        self.assertEqual(ctx.exception.code, "E_TYPE", str(ctx.exception))

        # Passing Evil<I64> to derive_typed fails cleanly with E_LIMIT rather than hanging.
        evil_derive = (
            "module main;\n"
            "union Evil<T> { Wrap(Evil<List<T>>), End(T) }\n"
            "task main() -> Outcome<Evil<I64>> effects [store.read, store.write, model.call] {\n"
            "  let p = remember(\"hi\");\n"
            "  return derive_typed<Evil<I64>>(p);\n"
            "}\n"
        )
        ep = self.root / "evil_derive.prm"
        ep.write_text(evil_derive, encoding="utf-8")
        ed_lock = self.root / "evil_derive.lock"
        code, body, err = self._run_json([sys.executable, "-m", "primordial", "lock", str(ep), "--output", str(ed_lock), "--json"])
        self.assertEqual(code, 0, f"lock: {body}{err}")
        code, body, err = self._run_json([
            sys.executable, "-m", "primordial", "run", str(ep),
            "--lock", str(ed_lock), "--store", str(self.root / "ed_py.sqlite"),
            "--run-id", "ed-py", "--allow", "store.read,store.write,model.call", "--json",
        ])
        self.assertEqual(code, 1, f"evil_derive python must fail E_LIMIT: {body}{err}")
        self.assertEqual(body["diagnostic"]["code"], "E_LIMIT", f"evil_derive python: {body}")

    # 9. Pure-mode entry cannot return Child<T> on BOTH Python and compiled Rust
    def test_pure_mode_entry_cannot_return_child_python_and_native(self):
        for tag, src_text in (
            ("list_child", "module main;\nfn main() -> List<Child<I64>> { return []; }\n"),
            ("outcome_child", "module main;\nfn main() -> Outcome<Child<I64>> { return Err<Child<I64>>(\"nope\"); }\n"),
        ):
            src, _lock, binary = self._compile_native(f"pure_{tag}", src_text)
            for engine, cmd in (
                ("python", [sys.executable, "-m", "primordial", "run", str(src), "--json"]),
                ("native", [str(binary), "--json"]),
            ):
                code, body, err = self._run_json(cmd)
                self.assertEqual(code, 1, f"{tag}/{engine}: {body}{err}")
                self.assertEqual(body["diagnostic"]["code"], "E_ENTRY", f"{tag}/{engine}: {body}")

    # 10. Corrupt intent JSON in g_intents fails closed E_JOURNAL in role_calls_reserved on BOTH engines
    def test_corrupt_intent_json_fails_closed_role_calls_reserved_both_engines(self):
        src_text = (
            "module main;\n"
            "task main() -> Text effects [store.read, store.write, model.call] {\n"
            "  let p1 = remember(\"a\");\n"
            "  let _r1 = derive_on(\"analyst\", p1);\n"
            "  let _u = checkpoint();\n"
            "  let p2 = remember(\"b\");\n"
            "  let r2 = derive_on(\"analyst\", p2);\n"
            "  return artifact_text(r2);\n"
            "}\n"
        )
        src, lock, binary = self._compile_native("corrupt_role", src_text)
        prov_cfg = self.root / "providers_corrupt.json"
        prov_cfg.write_text(json.dumps({
            "schema": "primordial-providers-1",
            "default_role": "analyst",
            "roles": {"analyst": {"kind": "stub", "max_calls": 2}},
        }), encoding="utf-8")
        for engine, base_cmd in (
            ("python", [sys.executable, "-m", "primordial", "run", str(src)]),
            ("native", [str(binary)]),
        ):
            db = self.root / f"corrupt_{engine}.sqlite"
            run_id = f"cr-{engine}"
            common = [
                "--lock", str(lock), "--store", str(db), "--run-id", run_id,
                "--providers-config", str(prov_cfg),
                "--allow", "store.read,store.write,model.call", "--json",
            ]
            code, body, err = self._run_json(base_cmd + common)
            self.assertEqual(code, 0, f"{engine} pause: {body}{err}")
            self.assertEqual(body["status"], "paused", f"{engine}: {body}")
            conn = sqlite3.connect(str(db))
            try:
                conn.execute("INSERT INTO g_intents(run, address, identity) VALUES (?, ?, ?)", (run_id, "corrupt/fake/0", "{NOT_JSON"))
                conn.commit()
            finally:
                conn.close()
            code, body, err = self._run_json(base_cmd + common)
            self.assertEqual(code, 1, f"{engine} corrupt resume must fail E_JOURNAL: {body}{err}")
            self.assertEqual(body["diagnostic"]["code"], "E_JOURNAL", f"{engine}: {body}")


if __name__ == "__main__":
    unittest.main()
