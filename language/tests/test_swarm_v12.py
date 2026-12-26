# SPDX-License-Identifier: AGPL-3.0-or-later
"""Comprehensive dual-engine (Python reference + compiled Rust AOT) verification suite
for Primordial v1.2 Swarm Core (Waves 2A + 2B + 2C):
  - 2A: Heterogeneous ProviderPool (`--providers-config`, `primordial-providers-1`),
        `derive_on`, `derive_try_on`, `derive_typed_on<T>`, per-role `model.call`
        capability scoping, durable per-role `max_calls` across restarts, detached calls,
        and strict rejection of `claude` providers.
  - 2B: Pure dual-bilattice (`state_join_all`, `state_merge`, `state_merge_all`),
        typed append-only blackboard (`board_post`/`board_read`/`board_wait`/`board_seq`/
        `board_observe`), zero-existence-oracle `board_observe`, explicit `migrate --to swarm-2`,
        and unmigrated v1.1 store refusal (`E_STORE_MIGRATION_REQUIRED`).
  - 2C: Arbitrary typed `spawn` / `spawn(scope)`, `ChildScope`, `ReadyChild<T>`,
        `await_child`/`await_all`/`await_any`/`cancel_task`/`cancel_all`, non-widening
        `child_profiles`, `--max-concurrency`, child `checkpoint` refusal (`E_CHILD`),
        mid-fanout crash/replay via `<child_spawn_addr>/terminal`, and full end-to-end
        `sync_swarm.prm` cross-engine Python <-> Rust AOT replay.
"""
import hashlib
import json
import os
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

LANGUAGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LANGUAGE))

from primordial.providers import ProviderPool  # noqa: E402

ENV = dict(os.environ, PYTHONPATH=str(LANGUAGE))
HAS_CARGO = shutil.which("cargo") is not None


def make_role_shim(path: Path, log_path: Path, *, mode: str = "echo", prefix: str = "",
                   payload=None, delay_s: float = 0.0) -> Path:
    """Create a standalone generic_cli shim executable that counts invocations to `log_path`."""
    script = (
        f"#!{sys.executable}\n"
        "import json, sys, time\n"
        f"LOG = {str(log_path)!r}\n"
        f"MODE = {mode!r}\n"
        f"PREFIX = {prefix!r}\n"
        f"PAYLOAD = {json.dumps(payload)!r}\n"
        f"DELAY = {delay_s!r}\n"
        "prompt = sys.stdin.read()\n"
        "with open(LOG, 'a', encoding='utf-8') as fh:\n"
        "    fh.write(json.dumps({'mode': MODE, 'prompt': prompt}) + '\\n')\n"
        "if DELAY > 0:\n"
        "    time.sleep(DELAY)\n"
        "if MODE == 'fail':\n"
        "    sys.stderr.write('simulated provider failure\\n')\n"
        "    sys.exit(1)\n"
        "if MODE == 'json':\n"
        "    text = PAYLOAD\n"
        "elif MODE == 'echo':\n"
        "    text = PREFIX + prompt.strip()\n"
        "else:\n"
        "    text = PAYLOAD\n"
        "sys.stdout.write(json.dumps({'is_error': False, 'result': text}))\n"
    )
    path.write_text(script, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def count_calls(log_path: Path) -> int:
    if not log_path.exists():
        return 0
    return sum(1 for line in log_path.read_text(encoding="utf-8").splitlines() if line.strip())


def run_cli(*args, cwd=None, timeout=120):
    proc = subprocess.run(
        [sys.executable, "-m", "primordial", *args, "--json"],
        env=ENV, cwd=cwd, capture_output=True, text=True, timeout=timeout,
    )
    body = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, body, proc.stderr


def run_bin(binary: Path, *args, timeout=120):
    proc = subprocess.run(
        [str(binary), *args, "--json"],
        env=ENV, capture_output=True, text=True, timeout=timeout,
    )
    body = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, body, proc.stderr


def diag_code(body: dict):
    if "diagnostic" in body:
        return body["diagnostic"]["code"]
    if "error" in body:
        return body["error"]["code"]
    return None


def compile_cached(source_path: Path, out_bin: Path, *, root: Path | None = None):
    """Compile a Primordial source with caching keyed by source + native_src + native_backend."""
    from primordial import native_backend
    runtime = native_backend.runtime_hash(LANGUAGE / "primordial" / "native_src")
    backend = hashlib.sha256((LANGUAGE / "primordial" / "native_backend.py").read_bytes()).hexdigest()
    src_bytes = source_path.read_bytes()
    key = hashlib.sha256(src_bytes + (runtime + backend).encode("utf-8")).hexdigest()[:16]
    cache_dir = Path(os.environ.get(
        "PRIMORDIAL_TEST_BINARY_CACHE",
        Path.home() / ".primordial" / "toolchains" / "test-binary-cache",
    ))
    cache_dir.mkdir(parents=True, exist_ok=True)
    cached = cache_dir / f"v12-{source_path.stem}-{key}"
    if cached.exists():
        shutil.copy2(cached, out_bin)
        return out_bin
    cmd = [sys.executable, "-m", "primordial", "compile", str(source_path), "--output", str(out_bin), "--json"]
    if root is not None:
        cmd += ["--root", str(root)]
    proc = subprocess.run(cmd, env=ENV, capture_output=True, text=True, timeout=600)
    if proc.returncode != 0:
        raise AssertionError(f"compile failed for {source_path}: {proc.stdout}\n{proc.stderr}")
    shutil.copy2(out_bin, cached)
    return out_bin


def write_lock(source_path: Path, lock_path: Path, *, root: Path | None = None):
    args = ["lock", str(source_path), "--output", str(lock_path)]
    if root is not None:
        args += ["--root", str(root)]
    rc, body, err = run_cli(*args)
    if rc != 0:
        raise AssertionError(f"lock failed: {body} {err}")
    return lock_path


class DualEngineTestBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="primordial-v12-swarm-")
        cls.root = Path(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def workdir(self, name: str) -> Path:
        d = self.root / name
        d.mkdir(parents=True, exist_ok=True)
        return d

    def engines(self, src_path: Path, lock_path: Path, out_dir: Path, *, root: Path | None = None):
        """Return list of (engine_name, runner_fn) for Python and (if cargo present) compiled Rust AOT."""
        def py_runner(*extra_args):
            return run_cli("run", str(src_path), "--lock", str(lock_path), *extra_args)

        runners = [("python", py_runner)]
        if HAS_CARGO:
            binary = compile_cached(src_path, out_dir / (src_path.stem + ".bin"), root=root)

            def rs_runner(*extra_args):
                return run_bin(binary, "--lock", str(lock_path), *extra_args)

            runners.append(("rust", rs_runner))
        return runners


class ProviderPoolTests(DualEngineTestBase):
    def test_provider_pool_config_validation_identity_and_claude_rejected(self):
        d = self.workdir("pool-validation")
        # Deterministic composite identity regardless of dict insertion order.
        p1 = ProviderPool.from_config({
            "schema": "primordial-providers-1",
            "default": "alpha",
            "roles": {
                "beta": {"kind": "stub"},
                "alpha": {"kind": "openai_http", "url": "http://127.0.0.1:11434/v1/chat/completions", "model": "local-a"},
            },
        })
        p2 = ProviderPool.from_config({
            "schema": "primordial-providers-1",
            "default": "alpha",
            "roles": {
                "alpha": {"kind": "openai_http", "url": "http://127.0.0.1:11434/v1/chat/completions", "model": "local-a"},
                "beta": {"kind": "stub"},
            },
        })
        self.assertTrue(p1.identity.startswith("provider-pool-v1:"))
        self.assertEqual(p1.identity, p2.identity)

        src = d / "simple.prm"
        src.write_text(
            'module simple;\n'
            'task main() -> Text effects [store.read, store.write, model.call] {\n'
            '  return artifact_text(derive_on("alpha", remember("hi")));\n'
            '}\n',
            encoding="utf-8",
        )
        lock = write_lock(src, d / "simple.lock")
        caps = d / "caps.json"
        caps.write_text(json.dumps({
            "grants": {"store.read": ["default"], "store.write": ["default"], "model.call": ["alpha"]}
        }), encoding="utf-8")

        bad_claude = d / "claude.json"
        bad_claude.write_text(json.dumps({
            "schema": "primordial-providers-1",
            "default": "alpha",
            "roles": {"alpha": {"kind": "claude"}},
        }), encoding="utf-8")
        good_pool = d / "good.json"
        good_pool.write_text(json.dumps({
            "schema": "primordial-providers-1",
            "default": "alpha",
            "roles": {"alpha": {"kind": "stub"}},
        }), encoding="utf-8")

        for eng, run in self.engines(src, lock, d):
            with self.subTest(engine=eng):
                rc, body, _ = run(
                    "--store", str(d / f"{eng}-claude.sqlite"), "--run-id", "r1",
                    "--capabilities", str(caps), "--providers-config", str(bad_claude),
                )
                self.assertEqual((rc, diag_code(body)), (1, "E_PROVIDER_CONFIG"), body)
                # Mutually exclusive with --provider
                rc, body, _ = run(
                    "--store", str(d / f"{eng}-mutex.sqlite"), "--run-id", "r1",
                    "--capabilities", str(caps), "--providers-config", str(good_pool),
                    "--provider", "stub",
                )
                self.assertEqual((rc, diag_code(body)), (1, "E_CONFIG"), body)

    def test_derive_on_try_on_typed_on_role_scoping_and_non_opaque_check(self):
        d = self.workdir("role-routing")
        # 1. Static check: derive_typed_on<Artifact<Text>> MUST be rejected (non-opaque rule)
        bad_opaque = d / "bad_opaque.prm"
        bad_opaque.write_text(
            'module bad_opaque;\n'
            'task main() -> Outcome<Artifact<Text>> effects [store.read, store.write, model.call] {\n'
            '  return derive_typed_on<Artifact<Text>>("r", remember("x"));\n'
            '}\n',
            encoding="utf-8",
        )
        rc, body, _ = run_cli("check", str(bad_opaque))
        self.assertEqual((rc, diag_code(body)), (1, "E_TYPE"), body)

        # 2. Multi-role runtime routing + derive_try_on fault catching + derive_typed_on<Note>
        r_log, c_log, f_log = d / "r.log", d / "c.log", d / "f.log"
        r_shim = make_role_shim(d / "r_shim.py", r_log, mode="echo", prefix="R:")
        c_shim = make_role_shim(d / "c_shim.py", c_log, mode="json", payload={"label": "critic", "score": 9})
        f_shim = make_role_shim(d / "f_shim.py", f_log, mode="fail")
        pool_cfg = d / "pool.json"
        pool_cfg.write_text(json.dumps({
            "schema": "primordial-providers-1",
            "default": "researcher",
            "roles": {
                "researcher": {"kind": "generic_cli", "executable": str(r_shim)},
                "critic": {"kind": "generic_cli", "executable": str(c_shim)},
                "broken": {"kind": "generic_cli", "executable": str(f_shim)},
            },
        }), encoding="utf-8")

        src = d / "roles.prm"
        src.write_text(
            'module roles;\n'
            'record Note { label: Text, score: I64 }\n'
            'record Out { text: Text, typed_label: Text, typed_score: I64, fallback_err: Text }\n'
            'task main(role_probe: Text) -> Out effects [store.read, store.write, model.call] {\n'
            '  let a = derive_on(role_probe, remember("hello"));\n'
            '  let note = match derive_typed_on<Note>("critic", remember("score")) {\n'
            '    Ok(n) => n,\n'
            '    Err(e) => Note { label: e, score: 0 }\n'
            '  };\n'
            '  let err = match derive_try_on("broken", remember("boom")) {\n'
            '    Ok(x) => artifact_text(x),\n'
            '    Err(e) => e\n'
            '  };\n'
            '  return Out { text: artifact_text(a), typed_label: note.label, typed_score: note.score, fallback_err: err };\n'
            '}\n',
            encoding="utf-8",
        )
        lock = write_lock(src, d / "roles.lock")
        full_caps = d / "full_caps.json"
        full_caps.write_text(json.dumps({
            "grants": {
                "store.read": ["default"],
                "store.write": ["default"],
                "model.call": ["researcher", "critic", "broken"],
            }
        }), encoding="utf-8")
        wild_caps = d / "wild_caps.json"
        wild_caps.write_text(json.dumps({
            "grants": {"store.read": ["default"], "store.write": ["default"], "model.call": ["*"]}
        }), encoding="utf-8")

        for eng, run in self.engines(src, lock, d):
            with self.subTest(engine=eng):
                store = d / f"{eng}-roles.sqlite"
                rc, body, err = run(
                    "--store", str(store), "--run-id", "ok-1",
                    "--capabilities", str(full_caps), "--providers-config", str(pool_cfg),
                    "--inputs", json.dumps({"role_probe": "researcher"}),
                    "--max-provider-faults", "0",
                )
                self.assertEqual(rc, 0, (body, err))
                self.assertEqual(body["status"], "complete")
                fields = body["result"]["fields"]
                self.assertEqual(fields["text"], "R:hello")
                self.assertEqual(fields["typed_label"], "critic")
                self.assertEqual(fields["typed_score"], 9)
                self.assertEqual(fields["fallback_err"], "E_PROVIDER_EXIT")

                # Zero role-existence oracle: ungranted role "ghost" returns E_PERMISSION before E_PROVIDER_ROLE
                rc, body, _ = run(
                    "--store", str(store), "--run-id", "deny-ghost",
                    "--capabilities", str(full_caps), "--providers-config", str(pool_cfg),
                    "--inputs", json.dumps({"role_probe": "ghost"}),
                )
                self.assertEqual((rc, diag_code(body)), (1, "E_PERMISSION"), body)

                # With wildcard "*", unknown role "ghost" returns E_PROVIDER_ROLE
                rc, body, _ = run(
                    "--store", str(store), "--run-id", "wild-ghost",
                    "--capabilities", str(wild_caps), "--providers-config", str(pool_cfg),
                    "--inputs", json.dumps({"role_probe": "ghost"}),
                )
                self.assertEqual((rc, diag_code(body)), (1, "E_PROVIDER_ROLE"), body)

    def test_per_role_durable_budget_enforced_across_restarts(self):
        d = self.workdir("role-budget")
        pool_cfg = d / "pool.json"
        pool_cfg.write_text(json.dumps({
            "schema": "primordial-providers-1",
            "default": "capped",
            "roles": {
                "capped": {"kind": "stub", "max_calls": 1},
            },
        }), encoding="utf-8")
        src = d / "budget.prm"
        src.write_text(
            'module budget;\n'
            'task main() -> Text effects [store.read, store.write, model.call] {\n'
            '  let a = derive_on("capped", remember("one"));\n'
            '  let p = checkpoint();\n'
            '  let b = derive_on("capped", remember("two"));\n'
            '  return text_concat(artifact_text(a), artifact_text(b));\n'
            '}\n',
            encoding="utf-8",
        )
        lock = write_lock(src, d / "budget.lock")
        caps = d / "caps.json"
        caps.write_text(json.dumps({
            "grants": {"store.read": ["default"], "store.write": ["default"], "model.call": ["capped"]}
        }), encoding="utf-8")

        for eng, run in self.engines(src, lock, d):
            with self.subTest(engine=eng):
                store = d / f"{eng}-budget.sqlite"
                rc1, body1, err1 = run(
                    "--store", str(store), "--run-id", "b1",
                    "--capabilities", str(caps), "--providers-config", str(pool_cfg),
                )
                self.assertEqual((rc1, body1.get("status")), (0, "paused"), (body1, err1))
                # Resume in fresh process: durable role call count (1) already equals max_calls (1) -> E_BUDGET!
                rc2, body2, _ = run(
                    "--store", str(store), "--run-id", "b1",
                    "--capabilities", str(caps), "--providers-config", str(pool_cfg),
                )
                self.assertEqual((rc2, diag_code(body2)), (1, "E_BUDGET"), body2)

    def test_default_role_output_budget_enforced_on_plain_derive_dual_engine(self):
        d = self.workdir("role-output-derive")
        # Plain `derive(...)` omits `answer_artifact` from g_provider_receipts; verify
        # both engines still enforce default-role cumulative `max_role_output_bytes`
        # across restarts AND per-call `max_output_bytes` on plain `derive`.
        cum_cfg = d / "cum_pool.json"
        cum_cfg.write_text(json.dumps({
            "schema": "primordial-providers-1",
            "default": "writer",
            "roles": {
                "writer": {"kind": "stub", "max_role_output_bytes": 15},
            },
        }), encoding="utf-8")
        per_call_cfg = d / "call_pool.json"
        per_call_cfg.write_text(json.dumps({
            "schema": "primordial-providers-1",
            "default": "writer",
            "roles": {
                "writer": {"kind": "stub", "max_output_bytes": 8},
            },
        }), encoding="utf-8")
        src = d / "plain_derive.prm"
        src.write_text(
            'module plain_derive;\n'
            'task main() -> Text effects [store.read, store.write, model.call] {\n'
            '  let a = derive(remember("ten-bytes!"));\n'
            '  let p = checkpoint();\n'
            '  let b = derive(remember("ten-more!!"));\n'
            '  return text_concat(artifact_text(a), artifact_text(b));\n'
            '}\n',
            encoding="utf-8",
        )
        lock = write_lock(src, d / "plain_derive.lock")
        caps = d / "caps.json"
        caps.write_text(json.dumps({
            "grants": {"store.read": ["default"], "store.write": ["default"], "model.call": ["writer"]}
        }), encoding="utf-8")

        for eng, run in self.engines(src, lock, d):
            with self.subTest(engine=eng):
                # 1. Cumulative max_role_output_bytes=15: 10-byte first derive commits & pauses,
                #    then resumed 10-byte second derive overflows 10+10 > 15 -> E_EFFECT_UNCERTAIN.
                store = d / f"{eng}-cum.sqlite"
                rc1, body1, err1 = run(
                    "--store", str(store), "--run-id", "out1",
                    "--capabilities", str(caps), "--providers-config", str(cum_cfg),
                )
                self.assertEqual((rc1, body1.get("status")), (0, "paused"), (body1, err1))
                rc2, body2, _ = run(
                    "--store", str(store), "--run-id", "out1",
                    "--capabilities", str(caps), "--providers-config", str(cum_cfg),
                )
                self.assertEqual((rc2, diag_code(body2)), (1, "E_EFFECT_UNCERTAIN"), body2)

                # 2. Per-call max_output_bytes=8: 10-byte first plain derive rejected immediately.
                store2 = d / f"{eng}-percall.sqlite"
                rc3, body3, _ = run(
                    "--store", str(store2), "--run-id", "out2",
                    "--capabilities", str(caps), "--providers-config", str(per_call_cfg),
                    "--max-provider-faults", "0",
                )
                self.assertEqual((rc3, diag_code(body3)), (1, "E_EFFECT_UNCERTAIN"), body3)

    def test_detached_calls_with_provider_pool(self):
        d = self.workdir("detached-pool")
        log = d / "worker.log"
        shim = make_role_shim(d / "worker.py", log, mode="echo", prefix="DET:")
        pool_cfg = d / "pool.json"
        pool_cfg.write_text(json.dumps({
            "schema": "primordial-providers-1",
            "default": "worker",
            "roles": {"worker": {"kind": "generic_cli", "executable": str(shim)}},
        }), encoding="utf-8")
        src = d / "detached.prm"
        src.write_text(
            'module detached;\n'
            'task main() -> Text effects [store.read, store.write, model.call] {\n'
            '  return artifact_text(derive_on("worker", remember("ping")));\n'
            '}\n',
            encoding="utf-8",
        )
        lock = write_lock(src, d / "detached.lock")
        caps = d / "caps.json"
        caps.write_text(json.dumps({
            "grants": {"store.read": ["default"], "store.write": ["default"], "model.call": ["worker"]}
        }), encoding="utf-8")

        for eng, run in self.engines(src, lock, d):
            with self.subTest(engine=eng):
                before = count_calls(log)
                store = d / f"{eng}-det.sqlite"
                rc, body, err = run(
                    "--store", str(store), "--run-id", "det1",
                    "--capabilities", str(caps), "--providers-config", str(pool_cfg),
                    "--detached-calls",
                )
                self.assertEqual((rc, body.get("status"), body.get("result")), (0, "complete", "DET:ping"), (body, err))
                after = count_calls(log)
                self.assertEqual(after - before, 1)
                # Replay makes 0 calls
                rc2, body2, err2 = run(
                    "--store", str(store), "--run-id", "det1",
                    "--capabilities", str(caps), "--providers-config", str(pool_cfg),
                    "--detached-calls",
                )
                self.assertEqual((rc2, body2.get("status"), body2.get("result")), (0, "complete", "DET:ping"), (body2, err2))
                self.assertEqual(count_calls(log), after)


class BilatticeAndBlackboardTests(DualEngineTestBase):
    def test_dual_bilattice_laws_dual_engine(self):
        d = self.workdir("bilattice")
        src = d / "bilattice.prm"
        src.write_text(
            'module bilattice;\n'
            'record Report {\n'
            '  empty_join: State,\n'
            '  empty_merge: State,\n'
            '  obs_merge: State,\n'
            '  conflict_merge: State,\n'
            '  withheld_merge: State,\n'
            '  m1: State,\n'
            '  m2: State,\n'
            '  j1: State,\n'
            '  j2: State\n'
            '}\n'
            'task main() -> Report effects [] {\n'
            '  let empty: List<State> = [];\n'
            '  let unk = State { knowledge: Unknown(), storage: Missing(), access: Allowed() };\n'
            '  let knw = State { knowledge: Known(), storage: Resident(), access: Allowed() };\n'
            '  let rec = State { knowledge: Known(), storage: Recoverable(), access: Allowed() };\n'
            '  let inv = State { knowledge: Invalid(), storage: Missing(), access: Allowed() };\n'
            '  let wh = State { knowledge: Unknown(), storage: Missing(), access: Withheld() };\n'
            '  let m1 = state_merge_all([unk, rec, knw]);\n'
            '  let m2 = state_merge_all([knw, unk, rec]);\n'
            '  let j1 = state_join_all([knw, rec, unk]);\n'
            '  let j2 = state_join_all([unk, knw, rec]);\n'
            '  return Report {\n'
            '    empty_join: state_join_all(empty),\n'
            '    empty_merge: state_merge_all(empty),\n'
            '    obs_merge: state_merge(unk, knw),\n'
            '    conflict_merge: state_merge(knw, inv),\n'
            '    withheld_merge: state_merge(knw, wh),\n'
            '    m1: m1,\n'
            '    m2: m2,\n'
            '    j1: j1,\n'
            '    j2: j2\n'
            '  };\n'
            '}\n',
            encoding="utf-8",
        )
        lock = write_lock(src, d / "bilattice.lock")
        caps = d / "caps.json"
        caps.write_text(json.dumps({"grants": {}}), encoding="utf-8")

        def triple(st):
            f = st["fields"]
            return (f["knowledge"]["tag"], f["storage"]["tag"], f["access"]["tag"])

        for eng, run in self.engines(src, lock, d):
            with self.subTest(engine=eng):
                rc, body, err = run(
                    "--store", str(d / f"{eng}-bi.sqlite"), "--run-id", "bi1",
                    "--capabilities", str(caps),
                )
                self.assertEqual(rc, 0, (body, err))
                fs = body["result"]["fields"]
                self.assertEqual(triple(fs["empty_join"]), ("Known", "Resident", "Allowed"))
                self.assertEqual(triple(fs["empty_merge"]), ("Unknown", "Missing", "Allowed"))
                self.assertEqual(triple(fs["obs_merge"]), ("Known", "Resident", "Allowed"))
                self.assertEqual(triple(fs["conflict_merge"]), ("Invalid", "Resident", "Allowed"))
                self.assertEqual(triple(fs["withheld_merge"]), ("Known", "Resident", "Withheld"))
                self.assertEqual(fs["m1"], fs["m2"])
                self.assertEqual(fs["j1"], fs["j2"])
                self.assertEqual(triple(fs["m1"]), ("Known", "Resident", "Allowed"))
                self.assertEqual(triple(fs["j1"]), ("Unknown", "Missing", "Allowed"))

    def test_board_post_read_seq_artifact_provenance_type_mismatch_and_backpressure(self):
        d = self.workdir("board-ops")
        src = d / "board_ops.prm"
        src.write_text(
            'module board_ops;\n'
            'record Finding { summary: Text, evidence: Artifact<Text> }\n'
            'record BoardSummary { seq1: I64, seq2: I64, head_seq: I64, count: I64, first_text: Text }\n'
            'task main(board: Text) -> BoardSummary effects [store.read, store.write, board.read, board.write] {\n'
            '  let a1 = remember("proof-1");\n'
            '  let a2 = remember("proof-2");\n'
            '  let s1 = board_post<Finding>(board, "agent-a", "claim", Finding { summary: "first", evidence: a1 });\n'
            '  let s2 = board_post<Finding>(board, "agent-b", "claim", Finding { summary: "second", evidence: a2 });\n'
            '  let head = board_seq(board);\n'
            '  let entries = board_read<Finding>(board, 0, 10);\n'
            '  let first = match list_get<BoardEntry<Finding>>(entries, 0) {\n'
            '    Ok(e) => artifact_text(e.payload.evidence),\n'
            '    Err(err) => err\n'
            '  };\n'
            '  return BoardSummary { seq1: s1, seq2: s2, head_seq: head, count: list_len<BoardEntry<Finding>>(entries), first_text: first };\n'
            '}\n',
            encoding="utf-8",
        )
        wrong_type = d / "wrong_type.prm"
        wrong_type.write_text(
            'module wrong_type;\n'
            'task main(board: Text) -> I64 effects [board.write] {\n'
            '  return board_post<I64>(board, "agent-x", "int", 42);\n'
            '}\n',
            encoding="utf-8",
        )
        lock = write_lock(src, d / "board_ops.lock")
        lock_wrong = write_lock(wrong_type, d / "wrong_type.lock")
        caps_cap2 = d / "caps2.json"
        caps_cap2.write_text(json.dumps({
            "grants": {
                "store.read": ["default"],
                "store.write": ["default"],
                "board.read": ["findings"],
                "board.write": ["findings"],
            },
            "boards": {"findings": {"capacity": 2}},
        }), encoding="utf-8")

        wrong_runners = dict(self.engines(wrong_type, lock_wrong, d))
        for eng, run in self.engines(src, lock, d):
            with self.subTest(engine=eng):
                store = d / f"{eng}-board.sqlite"
                rc, body, err = run(
                    "--store", str(store), "--run-id", "b1",
                    "--capabilities", str(caps_cap2),
                    "--inputs", json.dumps({"board": "findings"}),
                )
                self.assertEqual(rc, 0, (body, err))
                fs = body["result"]["fields"]
                self.assertEqual((fs["seq1"], fs["seq2"], fs["head_seq"], fs["count"], fs["first_text"]),
                                 (1, 2, 2, 2, "proof-1"))
                # Incompatible payload type on existing typed board -> E_BOARD_TYPE
                rc_wt, body_wt, _ = wrong_runners[eng](
                    "--store", str(store), "--run-id", "b-wrong",
                    "--capabilities", str(caps_cap2),
                    "--inputs", json.dumps({"board": "findings"}),
                )
                self.assertEqual((rc_wt, diag_code(body_wt)), (1, "E_BOARD_TYPE"), body_wt)
                # Exceeding board capacity=2 -> E_BACKPRESSURE
                rc_bp, body_bp, _ = run(
                    "--store", str(store), "--run-id", "b-overflow",
                    "--capabilities", str(caps_cap2),
                    "--inputs", json.dumps({"board": "findings"}),
                )
                self.assertEqual((rc_bp, diag_code(body_bp)), (1, "E_BACKPRESSURE"), body_bp)

    def test_board_observe_zero_existence_oracle_and_migration_swarm2(self):
        d = self.workdir("board-migrate")
        # 1. Create a genuine v1.1 11-table store (no board.* effects)
        v11_src = d / "v11.prm"
        v11_src.write_text(
            'module v11;\n'
            'task main() -> Text effects [store.write, store.read] {\n'
            '  return artifact_text(remember("legacy-v11"));\n'
            '}\n',
            encoding="utf-8",
        )
        v11_lock = write_lock(v11_src, d / "v11.lock")

        obs_src = d / "obs.prm"
        obs_src.write_text(
            'module obs;\n'
            'task main(board: Text) -> State effects [board.read] {\n'
            '  return board_observe(board);\n'
            '}\n',
            encoding="utf-8",
        )
        obs_lock = write_lock(obs_src, d / "obs.lock")

        post_src = d / "post.prm"
        post_src.write_text(
            'module post;\n'
            'task main(board: Text) -> I64 effects [board.write] {\n'
            '  return board_post<Text>(board, "a", "k", "secret");\n'
            '}\n',
            encoding="utf-8",
        )
        post_lock = write_lock(post_src, d / "post.lock")

        caps_all = d / "caps_all.json"
        caps_all.write_text(json.dumps({
            "grants": {"store.read": ["default"], "store.write": ["default"], "board.read": ["*"], "board.write": ["*"]}
        }), encoding="utf-8")
        caps_public = d / "caps_public.json"
        caps_public.write_text(json.dumps({
            "grants": {"board.read": ["public"]}
        }), encoding="utf-8")

        obs_runners = dict(self.engines(obs_src, obs_lock, d))
        post_runners = dict(self.engines(post_src, post_lock, d))

        for eng in obs_runners:
            with self.subTest(engine=eng):
                store = d / f"{eng}-v11.sqlite"
                rc, body, err = run_cli(
                    "run", str(v11_src), "--lock", str(v11_lock),
                    "--store", str(store), "--run-id", "v11-1",
                    "--allow", "store.read,store.write",
                )
                self.assertEqual(rc, 0, (body, err))
                # Confirm g_boards does NOT exist yet on v1.1 store
                con = sqlite3.connect(store)
                try:
                    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                finally:
                    con.close()
                self.assertNotIn("g_boards", tables)
                self.assertNotIn("store_meta", tables)

                # Unmigrated v1.1 store refuses board_post with E_STORE_MIGRATION_REQUIRED
                rc_ref, body_ref, _ = post_runners[eng](
                    "--store", str(store), "--run-id", "need-mig",
                    "--capabilities", str(caps_all), "--inputs", json.dumps({"board": "public"}),
                )
                self.assertEqual((rc_ref, diag_code(body_ref)), (1, "E_STORE_MIGRATION_REQUIRED"), body_ref)

                # Zero-existence-oracle PROOF: withheld board_observe NEVER even touches SQLite g_boards,
                # so even on the unmigrated store it returns Unknown/Missing/Withheld!
                rc_wh, body_wh, err_wh = obs_runners[eng](
                    "--store", str(store), "--run-id", "wh-pre",
                    "--capabilities", str(caps_public), "--inputs", json.dumps({"board": "secret_full"}),
                )
                self.assertEqual(rc_wh, 0, (body_wh, err_wh))
                self.assertEqual(body_wh["result"]["fields"]["access"]["tag"], "Withheld")
                self.assertEqual(body_wh["result"]["fields"]["knowledge"]["tag"], "Unknown")
                self.assertEqual(body_wh["result"]["fields"]["storage"]["tag"], "Missing")

                # Explicit migrate --to swarm-2 succeeds and composes cleanly with --to meta-1
                rc_m, body_m, err_m = run_cli("migrate", "--store", str(store), "--to", "swarm-2")
                self.assertEqual(rc_m, 0, (body_m, err_m))
                rc_m2, body_m2, err_m2 = run_cli("migrate", "--store", str(store), "--to", "meta-1")
                self.assertEqual(rc_m2, 0, (body_m2, err_m2))

                # Now populate secret_full, observe both secret_full and secret_empty under caps_public
                rc_p, body_p, err_p = post_runners[eng](
                    "--store", str(store), "--run-id", "post-secret",
                    "--capabilities", str(caps_all), "--inputs", json.dumps({"board": "secret_full"}),
                )
                self.assertEqual((rc_p, body_p.get("result")), (0, 1), (body_p, err_p))

                rc_o1, body_o1, _ = obs_runners[eng](
                    "--store", str(store), "--run-id", "obs-s1",
                    "--capabilities", str(caps_public), "--inputs", json.dumps({"board": "secret_full"}),
                )
                rc_o2, body_o2, _ = obs_runners[eng](
                    "--store", str(store), "--run-id", "obs-s2",
                    "--capabilities", str(caps_public), "--inputs", json.dumps({"board": "secret_empty"}),
                )
                self.assertEqual(rc_o1, 0)
                self.assertEqual(rc_o2, 0)
                self.assertEqual(body_o1["result"], body_o2["result"])
                self.assertEqual(body_o1["result"]["fields"]["access"]["tag"], "Withheld")

                # Granted board "public": Unknown/Missing/Allowed before post, Known/Resident/Allowed after post
                rc_pub0, body_pub0, _ = obs_runners[eng](
                    "--store", str(store), "--run-id", "obs-pub0",
                    "--capabilities", str(caps_public), "--inputs", json.dumps({"board": "public"}),
                )
                self.assertEqual(body_pub0["result"]["fields"]["knowledge"]["tag"], "Unknown")
                self.assertEqual(body_pub0["result"]["fields"]["access"]["tag"], "Allowed")
                rc_pp, _, _ = post_runners[eng](
                    "--store", str(store), "--run-id", "post-pub",
                    "--capabilities", str(caps_all), "--inputs", json.dumps({"board": "public"}),
                )
                self.assertEqual(rc_pp, 0)
                rc_pub1, body_pub1, _ = obs_runners[eng](
                    "--store", str(store), "--run-id", "obs-pub1",
                    "--capabilities", str(caps_public), "--inputs", json.dumps({"board": "public"}),
                )
                self.assertEqual(body_pub1["result"]["fields"]["knowledge"]["tag"], "Known")
                self.assertEqual(body_pub1["result"]["fields"]["storage"]["tag"], "Resident")
                self.assertEqual(body_pub1["result"]["fields"]["access"]["tag"], "Allowed")

        # Real v0.1 schema-1 store MUST be refused by migrate --to swarm-2 before backup/modification
        s1_store = d / "schema1.sqlite"
        rc_leg, body_leg, err_leg = run_cli(
            "run", str(LANGUAGE / "examples" / "remembrance.prm"),
            "--store", str(s1_store), "--run-id", "leg1",
            "--allow", "store.read,store.write,model.call,outbox.write",
        )
        self.assertEqual(rc_leg, 0, (body_leg, err_leg))
        rc_s1, body_s1, _ = run_cli("migrate", "--store", str(s1_store), "--to", "swarm-2")
        self.assertEqual((rc_s1, diag_code(body_s1)), (1, "E_STORE_SCHEMA"), body_s1)

    def test_board_wait_concurrent_wakeup_and_timeout_dual_engine(self):
        d = self.workdir("board-wait")
        src = d / "bwait.prm"
        src.write_text(
            'module bwait;\n'
            'record WaitOut { timeout_err: Text, woke_payload: Text, woke_seq: I64 }\n'
            'task poster(board: Text) -> I64 effects [board.write] {\n'
            '  return board_post<Text>(board, "child", "signal", "hello-from-child");\n'
            '}\n'
            'task main() -> WaitOut effects [board.read, board.write, task.spawn, task.join] {\n'
            '  let timed = match board_wait<Text>("empty_b", 0, 35) {\n'
            '    Ok(xs) => "unexpected",\n'
            '    Err(code) => code\n'
            '  };\n'
            '  let c = spawn poster("live_b");\n'
            '  let woke = match board_wait<Text>("live_b", 0, 5000) {\n'
            '    Ok(xs) => match list_get<BoardEntry<Text>>(xs, 0) {\n'
            '      Ok(e) => e,\n'
            '      Err(err) => BoardEntry<Text> { seq: 0, author: "", kind: "", payload: err }\n'
            '    },\n'
            '    Err(code) => BoardEntry<Text> { seq: 0, author: "", kind: "", payload: code }\n'
            '  };\n'
            '  let joined = await_child<I64>(c);\n'
            '  return WaitOut { timeout_err: timed, woke_payload: woke.payload, woke_seq: woke.seq };\n'
            '}\n',
            encoding="utf-8",
        )
        lock = write_lock(src, d / "bwait.lock")
        caps = d / "caps.json"
        caps.write_text(json.dumps({
            "grants": {
                "board.read": ["empty_b", "live_b"],
                "board.write": ["live_b"],
                "task.spawn": ["default"],
                "task.join": ["default"],
            }
        }), encoding="utf-8")

        for eng, run in self.engines(src, lock, d):
            with self.subTest(engine=eng):
                store = d / f"{eng}-wait.sqlite"
                rc, body, err = run(
                    "--store", str(store), "--run-id", "w1",
                    "--capabilities", str(caps),
                )
                self.assertEqual(rc, 0, (body, err))
                fs = body["result"]["fields"]
                self.assertEqual(fs["timeout_err"], "E_BOARD_TIMEOUT")
                self.assertEqual(fs["woke_payload"], "hello-from-child")
                self.assertEqual(fs["woke_seq"], 1)
                # Replay returns cached deterministic result without waiting again
                rc2, body2, err2 = run(
                    "--store", str(store), "--run-id", "w1",
                    "--capabilities", str(caps),
                )
                self.assertEqual((rc2, body2.get("result")), (0, body["result"]), (body2, err2))


class StructuredSpawnAndSyncSwarmTests(DualEngineTestBase):
    def test_spawn_fn_task_await_any_cancel_duplicate_empty_and_child_checkpoint(self):
        d = self.workdir("spawn-ops")
        src = d / "spawn_ops.prm"
        src.write_text(
            'module spawn_ops;\n'
            'record SpawnReport { fn_val: I64, art_text: Text, ready_idx: I64, empty_err: Text, cp_err: Text }\n'
            'fn add_ten(x: I64) -> I64 {\n'
            '  return x + 10;\n'
            '}\n'
            'task echo_art(a: Artifact<Text>) -> Text effects [store.read] {\n'
            '  return text_concat("seen:", artifact_text(a));\n'
            '}\n'
            'task bad_cp() -> I64 effects [] {\n'
            '  let p = checkpoint();\n'
            '  return 1;\n'
            '}\n'
            'task main() -> SpawnReport effects [store.read, store.write, task.spawn, task.join, task.cancel] {\n'
            '  let c_fn = spawn add_ten(32);\n'
            '  let fn_val = match await_child<I64>(c_fn) { Ok(v) => v, Err(e) => 0 };\n'
            '  let art = remember("across-thread");\n'
            '  let c1 = spawn echo_art(art);\n'
            '  let c2 = spawn echo_art(art);\n'
            '  let any_res = await_any<Text>([c1, c2]);\n'
            '  let ready_idx = match any_res { Ok(r) => r.index, Err(e) => -1 };\n'
            '  let art_text = match any_res {\n'
            '    Ok(r) => match r.value { Ok(t) => t, Err(e) => e },\n'
            '    Err(e) => e\n'
            '  };\n'
            '  let rem = if ready_idx == 0 { return [c2]; } else { return [c1]; };\n'
            '  let u1 = cancel_all<Text>(rem);\n'
            '  let empty_children: List<Child<I64>> = [];\n'
            '  let empty_err = match await_any<I64>(empty_children) { Ok(r) => "ok", Err(e) => e };\n'
            '  let c_cp = spawn bad_cp();\n'
            '  let cp_err = match await_child<I64>(c_cp) { Ok(v) => "ok", Err(e) => e };\n'
            '  return SpawnReport { fn_val: fn_val, art_text: art_text, ready_idx: ready_idx, empty_err: empty_err, cp_err: cp_err };\n'
            '}\n',
            encoding="utf-8",
        )
        dup_src = d / "dup.prm"
        dup_src.write_text(
            'module dup;\n'
            'fn id(x: I64) -> I64 { return x; }\n'
            'task main() -> List<Outcome<I64>> effects [task.spawn, task.join] {\n'
            '  let c = spawn id(1);\n'
            '  return await_all<I64>([c, c]);\n'
            '}\n',
            encoding="utf-8",
        )
        lock = write_lock(src, d / "spawn_ops.lock")
        dup_lock = write_lock(dup_src, d / "dup.lock")
        caps = d / "caps.json"
        caps.write_text(json.dumps({
            "grants": {
                "store.read": ["default"],
                "store.write": ["default"],
                "task.spawn": ["default"],
                "task.join": ["default"],
                "task.cancel": ["default"],
            }
        }), encoding="utf-8")
        dup_runners = dict(self.engines(dup_src, dup_lock, d))

        for eng, run in self.engines(src, lock, d):
            with self.subTest(engine=eng):
                store = d / f"{eng}-spawn.sqlite"
                rc, body, err = run("--store", str(store), "--run-id", "sp1", "--capabilities", str(caps))
                self.assertEqual(rc, 0, (body, err))
                fs = body["result"]["fields"]
                self.assertEqual(fs["fn_val"], 42)
                self.assertEqual(fs["art_text"], "seen:across-thread")
                self.assertIn(fs["ready_idx"], (0, 1))
                self.assertEqual(fs["empty_err"], "E_CHILD_EMPTY")
                self.assertEqual(fs["cp_err"], "E_CHILD")
                # Replay preserves exact ReadyChild.index deterministically
                rc2, body2, _ = run("--store", str(store), "--run-id", "sp1", "--capabilities", str(caps))
                self.assertEqual((rc2, body2.get("result")), (0, body["result"]))

                # Duplicate child handle in await_all -> E_CHILD_DUPLICATE
                rc_d, body_d, _ = dup_runners[eng](
                    "--store", str(d / f"{eng}-dup.sqlite"), "--run-id", "d1",
                    "--capabilities", str(caps),
                )
                self.assertEqual((rc_d, diag_code(body_d)), (1, "E_CHILD_DUPLICATE"), body_d)

    def test_child_profiles_non_widening_and_max_concurrency(self):
        d = self.workdir("profiles")
        src = d / "prof.prm"
        src.write_text(
            'module prof;\n'
            'task call_role(r: Text) -> Text effects [store.read, store.write, model.call] {\n'
            '  return artifact_text(derive_on(r, remember("q")));\n'
            '}\n'
            'task main() -> List<Outcome<Text>> effects [store.read, store.write, model.call, task.spawn, task.join] {\n'
            '  let s = ChildScope { profile: "only_r", max_calls: 1, max_output_bytes: 4096, timeout_ms: 10000 };\n'
            '  let c1 = spawn(s) call_role("researcher");\n'
            '  let c2 = spawn(s) call_role("critic");\n'
            '  return await_all<Text>([c1, c2]);\n'
            '}\n',
            encoding="utf-8",
        )
        lock = write_lock(src, d / "prof.lock")
        pool_cfg = d / "pool.json"
        pool_cfg.write_text(json.dumps({
            "schema": "primordial-providers-1",
            "default": "researcher",
            "roles": {"researcher": {"kind": "stub"}, "critic": {"kind": "stub"}},
        }), encoding="utf-8")

        good_caps = d / "good_caps.json"
        good_caps.write_text(json.dumps({
            "grants": {
                "store.read": ["default"],
                "store.write": ["default"],
                "model.call": ["researcher", "critic"],
                "task.spawn": ["default"],
                "task.join": ["default"],
            },
            "child_profiles": {
                "only_r": {
                    "grants": {
                        "store.read": ["default"],
                        "store.write": ["default"],
                        "model.call": ["researcher"],
                    }
                }
            },
        }), encoding="utf-8")

        # Widening profile (mints wildcard '*' from scoped parent) -> E_DELEGATION
        bad_caps = d / "bad_caps.json"
        bad_caps.write_text(json.dumps({
            "grants": {
                "store.read": ["default"],
                "store.write": ["default"],
                "model.call": ["researcher"],
                "task.spawn": ["default"],
                "task.join": ["default"],
            },
            "child_profiles": {
                "only_r": {"grants": {"model.call": ["*"]}}
            },
        }), encoding="utf-8")

        for eng, run in self.engines(src, lock, d):
            with self.subTest(engine=eng):
                # Reject widening profile at load time
                rc_bad, body_bad, _ = run(
                    "--store", str(d / f"{eng}-badp.sqlite"), "--run-id", "bp",
                    "--capabilities", str(bad_caps), "--providers-config", str(pool_cfg),
                )
                self.assertEqual((rc_bad, diag_code(body_bad)), (1, "E_DELEGATION"), body_bad)

                # Reject spawning 2 concurrent children when --max-concurrency 1
                rc_mc, body_mc, _ = run(
                    "--store", str(d / f"{eng}-mc.sqlite"), "--run-id", "mc",
                    "--capabilities", str(good_caps), "--providers-config", str(pool_cfg),
                    "--max-concurrency", "1",
                )
                self.assertEqual((rc_mc, diag_code(body_mc)), (1, "E_BACKPRESSURE"), body_mc)

                # With valid concurrency, c1 ("researcher") succeeds, c2 ("critic") is denied inside profile!
                rc_ok, body_ok, err_ok = run(
                    "--store", str(d / f"{eng}-okp.sqlite"), "--run-id", "okp",
                    "--capabilities", str(good_caps), "--providers-config", str(pool_cfg),
                    "--max-concurrency", "4",
                )
                self.assertEqual(rc_ok, 0, (body_ok, err_ok))
                outcomes = body_ok["result"]
                self.assertEqual(outcomes[0]["tag"], "Ok")
                self.assertEqual(outcomes[1]["tag"], "Err")
                self.assertEqual(outcomes[1]["values"], ["E_PERMISSION"])

    def test_mid_fanout_crash_replay_terminal_marker_zero_reexecution(self):
        d = self.workdir("crash-fanout")
        c1_log, c2_log = d / "c1.log", d / "c2.log"
        c1_shim = make_role_shim(d / "c1_shim.py", c1_log, mode="echo", prefix="ONE:")
        c2_shim = make_role_shim(d / "c2_shim.py", c2_log, mode="echo", prefix="TWO:")
        pool_cfg = d / "pool.json"
        pool_cfg.write_text(json.dumps({
            "schema": "primordial-providers-1",
            "default": "r1",
            "roles": {
                "r1": {"kind": "generic_cli", "executable": str(c1_shim)},
                "r2": {"kind": "generic_cli", "executable": str(c2_shim)},
            },
        }), encoding="utf-8")

        # Parent spawns c1 & c2; awaits c1 first (recording <c1_addr>/terminal in g_events),
        # then awaits c2. Inject a real crash AFTER c1's await_child commits (at c2's derive
        # after_intent or before_commit on await_child(c2)) so c1 is durably terminal while c2 is not.
        src = d / "fanout.prm"
        src.write_text(
            'module fanout;\n'
            'task worker(role: Text, msg: Text) -> Text effects [store.read, store.write, model.call] {\n'
            '  return artifact_text(derive_on(role, remember(msg)));\n'
            '}\n'
            'task main() -> Text effects [store.read, store.write, model.call, task.spawn, task.join] {\n'
            '  let c1 = spawn worker("r1", "alpha");\n'
            '  let c2 = spawn worker("r2", "beta");\n'
            '  let o1 = match await_child<Text>(c1) { Ok(v) => v, Err(e) => e };\n'
            '  let o2 = match await_child<Text>(c2) { Ok(v) => v, Err(e) => e };\n'
            '  return text_join([o1, o2], "|");\n'
            '}\n',
            encoding="utf-8",
        )
        lock = write_lock(src, d / "fanout.lock")
        caps = d / "caps.json"
        caps.write_text(json.dumps({
            "grants": {
                "store.read": ["default"],
                "store.write": ["default"],
                "model.call": ["r1", "r2"],
                "task.spawn": ["default"],
                "task.join": ["default"],
            }
        }), encoding="utf-8")

        # Discover exact address of the second await_child on a dry run.
        dry_store = d / "dry.sqlite"
        rc_dry, body_dry, err_dry = run_cli(
            "run", str(src), "--lock", str(lock), "--store", str(dry_store), "--run-id", "dry",
            "--capabilities", str(caps), "--providers-config", str(pool_cfg),
        )
        self.assertEqual((rc_dry, body_dry.get("result")), (0, "ONE:alpha|TWO:beta"), (body_dry, err_dry))
        con = sqlite3.connect(dry_store)
        try:
            await_addrs = [r[0] for r in con.execute(
                "SELECT address FROM g_events WHERE run='dry' AND op='await_child' ORDER BY rowid"
            )]
            term_addrs = [r[0] for r in con.execute(
                "SELECT address FROM g_events WHERE run='dry' AND op='child_terminal' ORDER BY rowid"
            )]
        finally:
            con.close()
        self.assertEqual(len(await_addrs), 2, await_addrs)
        self.assertEqual(len(term_addrs), 2, term_addrs)
        second_await_addr = await_addrs[1]

        # Test real process crash on BOTH Python (via CLI --fault-config? Check native binary & Python execute_general!)
        # For compiled Rust AOT binary: --fault-config exits with code 70 at before_commit of await_child(c2)!
        if HAS_CARGO:
            binary = compile_cached(src, d / "fanout.bin")
            rs_store = d / "rs-crash.sqlite"
            fault_file = d / "fault.json"
            fault_file.write_text(json.dumps({
                "phase": "before_commit",
                "address": second_await_addr,
                "exit_code": 70,
            }), encoding="utf-8")
            c1_before = count_calls(c1_log)
            proc1 = subprocess.run(
                [str(binary), "--lock", str(lock), "--store", str(rs_store), "--run-id", "cr1",
                 "--capabilities", str(caps), "--providers-config", str(pool_cfg),
                 "--fault-config", str(fault_file), "--json"],
                env=ENV, capture_output=True, text=True, timeout=120,
            )
            self.assertEqual(proc1.returncode, 70, (proc1.stdout, proc1.stderr))
            c1_after_crash = count_calls(c1_log)
            self.assertEqual(c1_after_crash - c1_before, 1)
            # Verify c1's terminal marker IS committed in SQLite while await_child(c2) rolled back!
            con = sqlite3.connect(rs_store)
            try:
                committed_terms = [r[0] for r in con.execute(
                    "SELECT address FROM g_events WHERE run='cr1' AND op='child_terminal'"
                )]
            finally:
                con.close()
            self.assertEqual(len(committed_terms), 1, committed_terms)

            # Restart: c1 MUST NOT re-execute (0 extra c1 calls), and run completes cleanly!
            rc2, body2, err2 = run_bin(
                binary, "--lock", str(lock), "--store", str(rs_store), "--run-id", "cr1",
                "--capabilities", str(caps), "--providers-config", str(pool_cfg),
            )
            self.assertEqual((rc2, body2.get("result")), (0, "ONE:alpha|TWO:beta"), (body2, err2))
            self.assertEqual(count_calls(c1_log), c1_after_crash, "c1 MUST NOT re-execute after crash!")

        # And on Python reference engine via execute_general fault hook:
        from primordial.capabilities import Capabilities
        from primordial.general import check_source
        from primordial.general_runtime import execute_general, runtime_intrinsics
        py_prog = check_source(src.read_text(encoding="utf-8"), intrinsics=runtime_intrinsics())
        py_caps = Capabilities(json.loads(caps.read_text(encoding="utf-8"))["grants"])
        py_pool = ProviderPool.from_config(json.loads(pool_cfg.read_text(encoding="utf-8")))
        py_store = d / "py-crash.sqlite"
        c1_before = count_calls(c1_log)

        class Crash(RuntimeError):
            pass

        def fault(phase, address):
            if phase == "before_commit" and address == second_await_addr:
                raise Crash("simulated crash")

        with self.assertRaises(Crash):
            execute_general(py_prog, {}, py_store, "cr-py", py_caps, adapter=py_pool, fault=fault)
        c1_after_crash = count_calls(c1_log)
        self.assertEqual(c1_after_crash - c1_before, 1)
        res = execute_general(py_prog, {}, py_store, "cr-py", py_caps, adapter=py_pool)
        self.assertEqual(res["result"], "ONE:alpha|TWO:beta")
        self.assertEqual(count_calls(c1_log), c1_after_crash, "Python c1 MUST NOT re-execute after crash!")

    def test_sync_swarm_example_dual_engine_and_cross_engine_replay(self):
        example = LANGUAGE / "examples" / "general" / "sync_swarm.prm"
        self.assertTrue(example.exists())

        # 1. Canonical format check MUST pass with changed=false
        rc_fmt, body_fmt, err_fmt = run_cli("fmt", str(example), "--check")
        self.assertEqual((rc_fmt, body_fmt.get("changed")), (0, False), (body_fmt, err_fmt))

        d = self.workdir("sync-swarm")
        lock = write_lock(example, d / "sync_swarm.lock")
        r_log, c_log, s_log, f_log = d / "r.log", d / "c.log", d / "s.log", d / "f.log"
        r_shim = make_role_shim(d / "r.py", r_log, mode="json", payload={"role": "researcher", "verdict": "verified", "confidence": 92})
        c_shim = make_role_shim(d / "c.py", c_log, mode="json", payload={"role": "critic", "verdict": "approved", "confidence": 88})
        # synthesizer fails so sync_swarm.prm deterministically exercises fallback to local_fast!
        s_shim = make_role_shim(d / "s.py", s_log, mode="fail")
        f_shim = make_role_shim(d / "f.py", f_log, mode="echo", prefix="SYNTH:")

        pool_cfg = d / "pool.json"
        pool_cfg.write_text(json.dumps({
            "schema": "primordial-providers-1",
            "default": "researcher",
            "roles": {
                "researcher": {"kind": "generic_cli", "executable": str(r_shim), "max_calls": 2},
                "critic": {"kind": "generic_cli", "executable": str(c_shim), "max_calls": 2},
                "synthesizer": {"kind": "generic_cli", "executable": str(s_shim), "max_calls": 2},
                "local_fast": {"kind": "generic_cli", "executable": str(f_shim), "max_calls": 2},
            },
        }), encoding="utf-8")

        caps = d / "caps.json"
        caps.write_text(json.dumps({
            "grants": {
                "store.read": ["default"],
                "store.write": ["default"],
                "model.call": ["researcher", "critic", "synthesizer", "local_fast"],
                "board.read": ["findings"],
                "board.write": ["findings"],
                "task.spawn": ["default"],
                "task.join": ["default"],
                "outbox.write": ["default"],
            },
            "boards": {"findings": {"capacity": 16}},
            "child_profiles": {
                "researcher": {
                    "grants": {
                        "store.read": ["default"],
                        "store.write": ["default"],
                        "model.call": ["researcher"],
                        "board.write": ["findings"],
                    }
                },
                "critic": {
                    "grants": {
                        "store.read": ["default"],
                        "store.write": ["default"],
                        "model.call": ["critic"],
                        "board.write": ["findings"],
                    }
                },
            },
        }), encoding="utf-8")

        inputs = json.dumps({"topic": "agentic-sync", "board": "findings"})
        common_args = (
            "--lock", str(lock), "--capabilities", str(caps),
            "--providers-config", str(pool_cfg), "--inputs", inputs,
            "--max-provider-faults", "0",
        )

        # Run on Python reference engine
        py_store = d / "py-sync.sqlite"
        rc_py, body_py, err_py = run_cli("run", str(example), "--store", str(py_store), "--run-id", "sync-1", *common_args)
        self.assertEqual(rc_py, 0, (body_py, err_py))
        self.assertEqual(body_py["status"], "complete")
        py_fields = body_py["result"]["fields"]
        self.assertTrue(py_fields["published"])
        self.assertEqual(py_fields["board_count"], 2)
        self.assertTrue(py_fields["merged_available"])
        self.assertTrue(py_fields["health_available"])
        self.assertTrue(py_fields["summary"].startswith("SYNTH:"), py_fields["summary"])
        self.assertIn("chars=", py_fields["summary"])

        # Verify SQLite persistence (2 board entries + 1 outbox row)
        con = sqlite3.connect(py_store)
        try:
            b_cnt = con.execute("SELECT count(*) FROM g_board_entries WHERE board='findings'").fetchone()[0]
            o_cnt = con.execute("SELECT count(*) FROM g_outbox WHERE run='sync-1'").fetchone()[0]
        finally:
            con.close()
        self.assertEqual((b_cnt, o_cnt), (2, 1))

        if HAS_CARGO:
            binary = compile_cached(example, d / "sync_swarm.bin")

            # Cross-engine replay: Rust AOT replays Python store with 0 extra provider calls!
            counts_before = (count_calls(r_log), count_calls(c_log), count_calls(s_log), count_calls(f_log))
            rc_rx, body_rx, err_rx = run_bin(binary, "--store", str(py_store), "--run-id", "sync-1", *common_args)
            self.assertEqual(rc_rx, 0, (body_rx, err_rx))
            self.assertEqual(body_rx["result"], body_py["result"])
            counts_after = (count_calls(r_log), count_calls(c_log), count_calls(s_log), count_calls(f_log))
            self.assertEqual(counts_before, counts_after, "Cross-engine Python -> Rust replay made provider calls!")

            # Fresh run on Rust AOT binary
            rs_store = d / "rs-sync.sqlite"
            rc_rs, body_rs, err_rs = run_bin(binary, "--store", str(rs_store), "--run-id", "sync-2", *common_args)
            self.assertEqual(rc_rs, 0, (body_rs, err_rs))
            rs_fields = body_rs["result"]["fields"]
            self.assertTrue(rs_fields["published"])
            self.assertEqual(rs_fields["board_count"], 2)
            self.assertTrue(rs_fields["merged_available"])
            self.assertTrue(rs_fields["health_available"])
            self.assertTrue(rs_fields["summary"].startswith("SYNTH:"))

            # Cross-engine replay: Python replays Rust AOT store with 0 extra provider calls!
            counts_before2 = (count_calls(r_log), count_calls(c_log), count_calls(s_log), count_calls(f_log))
            rc_px, body_px, err_px = run_cli("run", str(example), "--store", str(rs_store), "--run-id", "sync-2", *common_args)
            self.assertEqual(rc_px, 0, (body_px, err_px))
            self.assertEqual(body_px["result"], body_rs["result"])
            counts_after2 = (count_calls(r_log), count_calls(c_log), count_calls(s_log), count_calls(f_log))
            self.assertEqual(counts_before2, counts_after2, "Cross-engine Rust -> Python replay made provider calls!")

    def test_child_scope_budget_prefix_isolated_across_siblings_and_enforced_dual_engine(self):
        """Regression for Stage-1 live SIGKILL catch: ChildScope durable call/output budgets
        must scope to each child's address subtree (`<spawn_addr>/child/`) while still
        enforcing root run-wide conservation — never colliding across sibling children."""
        d = self.workdir("child-budget-prefix")
        src = d / "sib_budget.prm"
        src.write_text(
            'module sib_budget;\n'
            'task one_call(tag: Text) -> Text effects [store.read, store.write, model.call] {\n'
            '  return artifact_text(derive_on("worker", remember(tag)));\n'
            '}\n'
            'task two_calls(tag: Text) -> Text effects [store.read, store.write, model.call] {\n'
            '  let a = artifact_text(derive_on("worker", remember(tag)));\n'
            '  let b = artifact_text(derive_on("worker", remember(text_concat(tag, "_2"))));\n'
            '  return text_concat(a, b);\n'
            '}\n'
            'task main() -> List<Outcome<Text>> effects [store.read, store.write, model.call, task.spawn, task.join] {\n'
            '  let s2 = ChildScope { profile: "w", max_calls: 2, max_output_bytes: 4096, timeout_ms: 15000 };\n'
            '  let s1 = ChildScope { profile: "w", max_calls: 1, max_output_bytes: 4096, timeout_ms: 15000 };\n'
            '  let c1 = spawn(s2) one_call("alpha");\n'
            '  let c2 = spawn(s2) one_call("beta");\n'
            '  let c3 = spawn(s2) one_call("gamma");\n'
            '  let c4 = spawn(s1) two_calls("over");\n'
            '  return await_all<Text>([c1, c2, c3, c4]);\n'
            '}\n',
            encoding="utf-8",
        )
        lock = write_lock(src, d / "sib_budget.lock")
        w_log = d / "w.log"
        w_shim = make_role_shim(d / "w.py", w_log, mode="echo", prefix="W:")
        pool_cfg = d / "pool.json"
        pool_cfg.write_text(json.dumps({
            "schema": "primordial-providers-1",
            "default": "worker",
            "roles": {"worker": {"kind": "generic_cli", "executable": str(w_shim), "max_calls": 10}},
        }), encoding="utf-8")
        caps = d / "caps.json"
        caps.write_text(json.dumps({
            "grants": {
                "store.read": ["default"],
                "store.write": ["default"],
                "model.call": ["worker"],
                "task.spawn": ["default"],
                "task.join": ["default"],
            },
            "child_profiles": {
                "w": {
                    "grants": {
                        "store.read": ["default"],
                        "store.write": ["default"],
                        "model.call": ["worker"],
                    }
                }
            },
        }), encoding="utf-8")

        def verify_result(res):
            self.assertEqual(len(res), 4)
            # First 3 siblings (each max_calls=2) MUST all succeed despite total intents >= 2!
            self.assertEqual(res[0], {"$type": "Outcome<Text>", "tag": "Ok", "values": ["W:alpha"]})
            self.assertEqual(res[1], {"$type": "Outcome<Text>", "tag": "Ok", "values": ["W:beta"]})
            self.assertEqual(res[2], {"$type": "Outcome<Text>", "tag": "Ok", "values": ["W:gamma"]})
            # 4th child (max_calls=1 attempting 2 calls) MUST still hit E_BUDGET!
            self.assertEqual(res[3], {"$type": "Outcome<Text>", "tag": "Err", "values": ["E_BUDGET"]})

        py_store = d / "py.sqlite"
        rc_py, body_py, err_py = run_cli(
            "run", str(src), "--lock", str(lock), "--store", str(py_store), "--run-id", "sib-py",
            "--capabilities", str(caps), "--providers-config", str(pool_cfg),
            "--max-concurrency", "4", "--max-calls", "10",
        )
        self.assertEqual(rc_py, 0, (body_py, err_py))
        verify_result(body_py["result"])

        if HAS_CARGO:
            exe = compile_cached(src, d / "sib_budget_bin")
            rs_store = d / "rs.sqlite"
            rc_rs, body_rs, err_rs = run_bin(
                exe, "--lock", str(lock), "--store", str(rs_store), "--run-id", "sib-rs",
                "--capabilities", str(caps), "--providers-config", str(pool_cfg),
                "--max-concurrency", "4", "--max-calls", "10",
            )
            self.assertEqual(rc_rs, 0, (body_rs, err_rs))
            verify_result(body_rs["result"])


if __name__ == "__main__":
    unittest.main()
