# SPDX-License-Identifier: AGPL-3.0-or-later
"""Regression tests for Pillar 2 durable runtime optimizations:
- PRAGMA data_version-guarded O(1) committed_output cache invalidation under external writes/tampering (R2)
- Byte-identical streaming pre-canonicalized intent JSON and idempotency keys on both engines
- Hardware SHA-256 parity on macOS libSystem CC_SHA256 vs Python hashlib.sha256
"""
import hashlib
import json
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

from primordial.capabilities import Capabilities
from primordial.concurrency import Budget, Cancellation
from primordial.frontend import Diagnostic
from primordial.general import check_source, load
from primordial.general_runtime import DurableHost, GeneralStore, execute_general, opaque, runtime_intrinsics
from primordial.lockfile import build_lock, write_lock
from primordial.native_backend import compile_program
from primordial.providers import OfflineProvider
from primordial.runtime import canonical, digest


class DurableSotaTests(unittest.TestCase):
    def test_committed_output_cache_invalidates_on_external_connection_write_and_tamper(self):
        """R2 safety: another connection writing to the SQLite store bumps PRAGMA data_version
        and immediately forces a full committed_output scan and artifact verification."""
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "store.db"
            store = GeneralStore(db_path)
            identity = {"semantics": "primordial-general-1", "closure_hash": "a" * 64,
                        "inputs": {"x": 1}, "entry": "main", "adapter": "offline-stub-1"}
            caps = Capabilities.unrestricted_names(["store.write", "store.read", "model.call"])
            # Output budget allows two small derives (~10 bytes each), not 65+ bytes.
            budget = Budget(calls=10, output_bytes=60, seconds=60.0)
            host = DurableHost(store, "r2-cache-test", identity, caps, OfflineProvider(), budget)
            try:
                a1 = host("remember", ["first item"], "entry:main/m:1:0", ["store.write"])
                d1 = host._derive(a1, "entry:main/m:2:0", ["store.read", "store.write", "model.call"], Cancellation())
                self.assertIsNotNone(host._committed_cache)
                cached_ver, cached_bytes = host._committed_cache
                self.assertEqual(cached_bytes, len("first item"))

                # External SQLite connection commits a valid 50-byte derive directly into the store!
                ext = sqlite3.connect(db_path, isolation_level=None)
                try:
                    ext.execute("BEGIN IMMEDIATE")
                    big_text = "Z" * 50
                    body = canonical({"text": big_text, "sources": []})
                    art_id = "sha256:" + digest(body)
                    ext.execute("INSERT OR IGNORE INTO artifacts VALUES (?,?)", (art_id, body))
                    ext.execute(
                        "INSERT INTO g_events VALUES (?,?,?,?,?)",
                        ("r2-cache-test", "entry:main/m:99:0", "derive", digest("[]"), canonical(opaque("Artifact<Text>", art_id))),
                    )
                    ext.execute("COMMIT")
                finally:
                    ext.close()

                # Now a second derive on the ALREADY-OPEN host must see data_version bumped,
                # invalidate its O(1) cache, rescan, observe cached_bytes + 50 == 60, and refuse
                # admission for +11 bytes with E_BUDGET (wrapped in E_EFFECT_UNCERTAIN).
                a2 = host("remember", ["second item"], "entry:main/m:3:0", ["store.write"])
                with self.assertRaises(Diagnostic) as ctx:
                    host._derive(a2, "entry:main/m:4:0", ["store.read", "store.write", "model.call"], Cancellation())
                self.assertEqual(ctx.exception.code, "E_EFFECT_UNCERTAIN")
                new_ver, new_bytes = host._committed_cache
                self.assertNotEqual(new_ver, cached_ver)
                self.assertEqual(new_bytes, cached_bytes + 50)

                # External SQLite connection tampers with an artifact body -> data_version bumps again
                # and _committed_output_bytes() catches the tamper immediately!
                ext2 = sqlite3.connect(db_path, isolation_level=None)
                try:
                    ext2.execute("BEGIN IMMEDIATE")
                    ext2.execute("UPDATE artifacts SET body='{\"text\":\"tampered\",\"sources\":[]}' WHERE id=?", (art_id,))
                    ext2.execute("COMMIT")
                finally:
                    ext2.close()
                with store.transaction():
                    with self.assertRaises(Diagnostic) as tamper_ctx:
                        host._committed_output_bytes()
                    self.assertIn(tamper_ctx.exception.code, ("E_ARTIFACT", "E_JOURNAL", "E_INTEGRITY"))
            finally:
                store.close()

    def test_streaming_intent_canonical_is_byte_identical_to_dict_canonical(self):
        """Pre-canonicalized derive & foreign intents produce the exact same bytes and
        idempotency_key as canonical(dict), including non-ASCII Unicode and escaping."""
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "store.db"
            store = GeneralStore(db_path)
            identity = {"semantics": "primordial-general-1", "closure_hash": "b" * 64,
                        "inputs": {"msg": "héllo\n\"world\" — 🚀", "nums": [1, -2, 3]},
                        "entry": "main", "adapter": "offline-stub-1"}
            caps = Capabilities.unrestricted_names(["store.write", "store.read", "model.call"])
            host = DurableHost(store, "intent-exact-1", identity, caps, OfflineProvider(), Budget())
            try:
                args = [opaque("Artifact<Text>", "0" * 64)]
                for op in ("derive", "derive_i64"):
                    addr = "entry:main/mod:42:0"
                    fast = host._derive_intent_canonical(addr, op, args, "0" * 64)
                    expected_dict = {
                        "run_id": "intent-exact-1",
                        "program": identity,
                        "address": addr,
                        "adapter": host.adapter.identity,
                        "input_hash": digest(canonical(args)),
                        "source": "0" * 64,
                        "idempotency_key": digest(canonical(["intent-exact-1", addr, identity])),
                        "holder": host.holder,
                    }
                    if op != "derive":
                        expected_dict["operation"] = op
                    self.assertEqual(fast, canonical(expected_dict))
                desc = {"transport": "process", "command": ["echo", "hi"]}
                fast_f = host._foreign_intent_canonical("entry:main/mod:99:0", "foreign_echo", ["α"], desc)
                expected_f = {
                    "kind": "foreign",
                    "operation": "foreign_echo",
                    "run_id": "intent-exact-1",
                    "program": identity,
                    "address": "entry:main/mod:99:0",
                    "endpoint": desc,
                    "input_hash": digest(canonical(["α"])),
                    "idempotency_key": digest(canonical(["intent-exact-1", "entry:main/mod:99:0", identity])),
                    "holder": host.holder,
                }
                self.assertEqual(fast_f, canonical(expected_f))
            finally:
                store.close()

    def test_native_and_reference_produce_identical_intent_keys_and_sha256_artifacts(self):
        """Native compiled binary (using hardware CC_SHA256 + streaming intents) and Python
        reference produce identical artifact SHA-256 IDs and idempotency_keys on Unicode + multi-block texts."""
        source = '''module sota_sha;
task main(s: Text) -> Text effects [store.read, store.write, model.call] {
  let a = remember(s);
  let b = derive(a);
  return artifact_text(b);
}
'''
        intr = runtime_intrinsics()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src_path = root / "sota_sha.prm"
            src_path.write_text(source, encoding="utf-8")
            program = load(src_path, intrinsics=intr)
            payload = ("αβγδεζηθ — 0123456789abcdef\n" * 60)  # > 1.5 KiB multi-block Unicode
            ref_db = root / "ref.db"
            nat_db = root / "nat.db"
            caps = Capabilities.unrestricted_names(["store.write", "store.read", "model.call"])
            ref_res = execute_general(
                program, {"s": payload}, ref_db, "sha-parity-1",
                caps, entry="main", adapter=OfflineProvider(),
            )
            lock_path = root / "sota_sha.lock"
            write_lock(build_lock(src_path, intrinsics=intr), lock_path)
            binary_locked = root / "sota_sha_locked"
            compile_program(program, binary_locked, entry_path="sota_sha.prm", notices=False)
            proc = subprocess.run(
                [str(binary_locked), "--json", "--inputs", json.dumps({"s": payload}),
                 "--store", str(nat_db), "--run-id", "sha-parity-1",
                 "--allow", "store.read,store.write,model.call", "--lock", str(lock_path)],
                capture_output=True, text=True, check=True,
            )
            nat_res = json.loads(proc.stdout)
            self.assertEqual(nat_res["status"], "complete")
            self.assertEqual(nat_res["result"], ref_res["result"])
            # Compare artifact IDs, g_events, and g_intents (except pid/token in holder)!
            c_ref = sqlite3.connect(ref_db)
            c_nat = sqlite3.connect(nat_db)
            try:
                self.assertEqual(
                    c_ref.execute("SELECT id, body FROM artifacts ORDER BY id").fetchall(),
                    c_nat.execute("SELECT id, body FROM artifacts ORDER BY id").fetchall(),
                )
                self.assertEqual(
                    c_ref.execute("SELECT address, op, input_hash, result FROM g_events ORDER BY address").fetchall(),
                    c_nat.execute("SELECT address, op, input_hash, result FROM g_events ORDER BY address").fetchall(),
                )
                ref_int = json.loads(c_ref.execute("SELECT identity FROM g_intents").fetchone()[0])
                nat_int = json.loads(c_nat.execute("SELECT identity FROM g_intents").fetchone()[0])
                # Verify raw canonical text has identical sorted keys and idempotency_key!
                ref_int.pop("holder")
                nat_int.pop("holder")
                self.assertEqual(nat_int, ref_int)
                # Verify against stdlib hashlib.sha256 directly!
                for art_id, body in c_nat.execute("SELECT id, body FROM artifacts").fetchall():
                    self.assertEqual(art_id, "sha256:" + hashlib.sha256(body.encode("utf-8")).hexdigest())
            finally:
                c_ref.close()
                c_nat.close()


if __name__ == "__main__":
    unittest.main()
