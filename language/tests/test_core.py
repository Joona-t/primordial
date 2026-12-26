# SPDX-License-Identifier: AGPL-3.0-or-later
"""Behavioral contracts, negative cases and real subprocess crash/restart tests."""

import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))

from primordial.frontend import (  # noqa: E402
    ABSENCE_STATES, ARTIFACT, Diagnostic, EFFECTS, MAX_SOURCE_BYTES, check,
)
from primordial.runtime import (  # noqa: E402
    ExtractiveStub, Store, canonical, digest, execute, inspect_store,
)

DEMO = (LANGUAGE / "examples/remembrance.prm").read_text()
GRANTS = ",".join(sorted(EFFECTS))


def task(body, effects="store.read, store.write, model.call, outbox.write"):
    return f"task test effects [{effects}] {{ {body} }}"


class CountingModel(ExtractiveStub):
    def __init__(self):
        self.calls = 0

    def derive(self, text):
        self.calls += 1
        return super().derive(text)


class FrontendTests(unittest.TestCase):
    def assert_code(self, source, code):
        with self.assertRaises(Diagnostic) as caught:
            check(source)
        self.assertEqual(caught.exception.code, code)
        self.assertGreater(caught.exception.line, 0)
        self.assertGreater(caught.exception.column, 0)

    def test_demo_checked(self):
        program = check(DEMO)
        self.assertEqual(program.name, "remembrance")
        self.assertEqual(len(program.steps), 8)
        self.assertEqual(program.steps[4].result_type, ARTIFACT)

    def test_empty_text_is_present(self):
        program = check(task('let a = remember(""); return a;', "store.write"))
        self.assertEqual(program.steps[0].args[0].value, "")

    def test_utf8_escapes_and_comment_characters(self):
        program = check(task('let a = remember("🜂 # \\"quoted\\"\\n"); return a;'))
        self.assertEqual(program.steps[0].args[0].value, '🜂 # "quoted"\n')

    def test_each_canonical_absence_is_explicit(self):
        for state in ABSENCE_STATES:
            with self.subTest(state=state):
                check(task(f'let a = absent("{state}", "reason"); return a;', ""))

    def test_rejected_programs(self):
        cases = [
            ('let a = absent("unknown", "reason"); let b = derive(a); return b;', "E_TYPE"),
            ('let a = remember("x"); let h = compact(a); let b = publish(a); return b;', "E_CONSUMED"),
            ('let a = remember("x"); let h = compact(a); return a;', "E_CONSUMED"),
            ('let a = remember("x"); let h = compact(a); let b = recover(h); let c = publish(b); return c;', "E_TYPE"),
            ('let a = remember("x"); let b = require compact(a); return b;', "E_REQUIRE"),
            ('let a = remember("x"); let a = remember("y"); return a;', "E_DUPLICATE"),
            ('let a = derive(b); return a;', "E_UNBOUND"),
            ('let a = system("touch /tmp/unwanted"); return a;', "E_OPERATION"),
            ('let a = remember("x", "y"); return a;', "E_ARITY"),
            ('let a = absent("missing", "reason"); return a;', "E_ABSENCE"),
            ('let a = absent("unknown", " "); return a;', "E_ABSENCE"),
            ('let a = remember("x"); return a; checkpoint;', "E_RETURN"),
            ('let a = remember("x");', "E_RETURN"),
            ('return "text";', "E_RETURN"),
            ('let return = remember("x"); return return;', "E_PARSE"),
        ]
        for body, code in cases:
            with self.subTest(body=body):
                self.assert_code(task(body), code)

    def test_effect_rejections(self):
        for effects, code in (("", "E_EFFECT_MISSING"),
                              ("store.write, store.write", "E_EFFECT_DUPLICATE"),
                              ("shell.exec", "E_EFFECT_UNKNOWN")):
            with self.subTest(effects=effects):
                self.assert_code(task('let a = remember("x"); return a;', effects), code)

    def test_malformed_syntax(self):
        for source, code in (
            ('"task" x effects [] { return a; }', "E_PARSE"),
            ('task x effects [] {', "E_PARSE"),
            (task('let a = remember("unterminated); return a;'), "E_STRING"),
            (task('let a = remember("line\nbreak"); return a;'), "E_STRING"),
            (task(r'let a = remember("\ud800"); return a;'), "E_STRING"),
            (task('let a = remember(1); return a;'), "E_TOKEN"),
            (task('let a = remember("x"); return a;') + " task", "E_PARSE"),
        ):
            with self.subTest(source=source):
                self.assert_code(source, code)

    def test_source_and_step_limits(self):
        with self.assertRaises(Diagnostic) as caught:
            check(" " * (MAX_SOURCE_BYTES + 1))
        self.assertEqual(caught.exception.code, "E_LIMIT")
        self.assert_code(task('checkpoint; ' * 1000 + 'return a;'), "E_LIMIT")


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "store.sqlite"

    def tearDown(self):
        self.tmp.cleanup()

    def run_task(self, source=DEMO, **kwargs):
        return execute(source, self.path, "run", EFFECTS, **kwargs)

    def assert_diagnostic(self, code, function):
        with self.assertRaises(Diagnostic) as caught:
            function()
        self.assertEqual(caught.exception.code, code)

    def sql(self, sql, params=()):
        with sqlite3.connect(self.path) as db:
            return db.execute(sql, params).fetchall()

    def test_pause_recover_resume_and_idempotent_publication(self):
        model = CountingModel()
        first = self.run_task(adapter=model)
        self.assertEqual((first["status"], first["completed_steps"]), ("paused", 4))
        second = self.run_task(adapter=model)
        self.assertEqual((second["status"], second["completed_steps"]), ("paused", 7))
        final = self.run_task(adapter=model)
        self.assertEqual(final["status"], "complete")
        self.assertEqual(final["result"]["type"], "Receipt")
        self.assertEqual(self.run_task(adapter=model), final)
        self.assertEqual(model.calls, 1)
        observed = inspect_store(self.path, "run")
        self.assertEqual(len(observed["outbox"]), 1)
        self.assertEqual(len(observed["steps"]), 8)
        self.assertEqual(observed["effects"], [{"step": 1, "state": "complete"}])
        ref = final["result"]["data"]["artifact"]
        store = Store(self.path)
        try:
            body = store.load(ref)
            self.assertEqual(len(body["sources"]), 1)
            self.assertEqual(body["text"], store.load(body["sources"][0])["text"])
        finally:
            store.close()

    def test_missing_grants_and_static_errors_create_no_store(self):
        self.assert_diagnostic("E_PERMISSION", lambda: execute(DEMO, self.path, "run", []))
        self.assertFalse(self.path.exists())
        self.assert_diagnostic("E_EFFECT_MISSING", lambda: execute(
            task('let a = remember("x"); return a;', ""), self.path, "run", EFFECTS))
        self.assertFalse(self.path.exists())

    def test_grants_are_rechecked_on_resume(self):
        self.run_task()
        self.assert_diagnostic("E_PERMISSION", lambda: execute(DEMO, self.path, "run", ["store.read"]))
        self.assertEqual(len(inspect_store(self.path, "run")["steps"]), 4)

    def test_changed_program_or_adapter_cannot_reuse_run(self):
        self.run_task()
        self.assert_diagnostic("E_RUN_MISMATCH", lambda: self.run_task(DEMO + "\n# changed"))
        class Different(ExtractiveStub):
            identity = "different"
        self.assert_diagnostic("E_RUN_MISMATCH", lambda: self.run_task(adapter=Different()))

    def test_missing_recovery_fails_before_publication(self):
        self.run_task()
        ref = inspect_store(self.path, "run")["steps"][2]["result"]["data"]
        self.sql("DELETE FROM artifacts WHERE id=?", (ref,))
        self.assert_diagnostic("E_SOURCE_MISSING", lambda: self.run_task())
        self.assertEqual(inspect_store(self.path, "run")["outbox"], [])

    def test_corrupted_ancestor_fails_before_publication(self):
        self.run_task()
        ref = inspect_store(self.path, "run")["steps"][0]["result"]["data"]
        self.sql("UPDATE artifacts SET body=? WHERE id=?", (canonical({"text": "changed", "sources": []}), ref))
        self.assert_diagnostic("E_INTEGRITY", lambda: self.run_task())
        self.assertEqual(inspect_store(self.path, "run")["outbox"], [])

    def test_unwrapped_recovery_returns_explicit_failure(self):
        source = task('let a = remember("x"); let h = compact(a); checkpoint; let r = recover(h); return r;')
        self.run_task(source)
        self.sql("DELETE FROM artifacts")
        result = self.run_task(source)["result"]
        self.assertFalse(result["data"]["ok"])
        self.assertEqual(result["data"]["error"]["code"], "E_SOURCE_MISSING")

    def test_empty_content_roundtrips(self):
        result = self.run_task(task('let a = remember(""); let h = compact(a); let r = require recover(h); return r;'))
        store = Store(self.path)
        try:
            self.assertEqual(store.load(result["result"]["data"])["text"], "")
        finally:
            store.close()

    def test_model_exception_blocks_retries(self):
        class Failed(CountingModel):
            def derive(self, text):
                self.calls += 1
                raise TimeoutError("provider outcome unknown")
        model = Failed()
        for _ in range(2):
            self.assert_diagnostic("E_EFFECT_UNCERTAIN", lambda: self.run_task(adapter=model))
        self.assertEqual(model.calls, 1)
        self.assertEqual(inspect_store(self.path, "run")["effects"], [{"step": 1, "state": "pending"}])

    def test_invalid_model_result_preserves_uncertainty(self):
        class Invalid(ExtractiveStub):
            def derive(self, text):
                return {"text": "invented", "sources": ["fake"]}
        self.assert_diagnostic("E_EFFECT_UNCERTAIN", lambda: self.run_task(adapter=Invalid()))
        self.assertEqual(inspect_store(self.path, "run")["artifact_count"], 1)

    def test_transaction_rollback_does_not_leave_publication(self):
        source = task('let a = remember("x"); let p = publish(a); return p;')
        self.run_task(source, stop_after=1)
        # Fail receipt persistence after the outbox insert, inside the transaction.
        self.sql("CREATE TRIGGER simulate_crash BEFORE INSERT ON steps WHEN NEW.step=1 "
                 "BEGIN SELECT RAISE(ABORT, 'simulated receipt failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.run_task(source)
        self.assertEqual(inspect_store(self.path, "run")["outbox"], [])
        self.sql("DROP TRIGGER simulate_crash")
        self.assertEqual(self.run_task(source)["status"], "complete")
        self.assertEqual(len(inspect_store(self.path, "run")["outbox"]), 1)

    def test_no_cross_run_receipt_reuse(self):
        source = task('let a = remember("x"); let p = publish(a); return p;')
        self.run_task(source)
        execute(source, self.path, "other", EFFECTS)
        self.assertEqual(len(self.sql("SELECT * FROM outbox")), 2)
        self.assertEqual(len(self.sql("SELECT * FROM artifacts")), 1)

    def test_fabricated_recovery_handle_fails(self):
        self.run_task()
        self.sql("UPDATE steps SET result=? WHERE step=2", (canonical({"type": "Recovery<Text>", "data": "sha256:" + "0" * 64}),))
        self.assert_diagnostic("E_SOURCE_MISSING", lambda: self.run_task())

    def test_storage_schema_and_missing_inspection(self):
        with self.assertRaises(sqlite3.OperationalError):
            inspect_store(self.path, "run")
        self.assertFalse(self.path.exists())
        self.sql("CREATE TABLE unrelated (id INTEGER)")
        self.assert_diagnostic("E_STORE_SCHEMA", lambda: self.run_task())

    def test_damaged_journal_is_a_structured_failure(self):
        self.run_task()
        self.sql("UPDATE steps SET result='not json' WHERE step=0")
        self.assert_diagnostic("E_JOURNAL", lambda: self.run_task())
        self.sql("UPDATE steps SET result=? WHERE step=0", (canonical({"type": ARTIFACT, "data": []}),))
        self.assert_diagnostic("E_JOURNAL", lambda: self.run_task())

    def test_run_options_checked(self):
        self.assert_diagnostic("E_GRANT_UNKNOWN", lambda: execute(DEMO, self.path, "run", ["shell.exec"]))
        self.assert_diagnostic("E_RUN_ID", lambda: execute(DEMO, self.path, "../bad", EFFECTS))
        self.assert_diagnostic("E_LIMIT", lambda: self.run_task(stop_after=0))

    def test_store_put_rejects_dangling_sources_and_corrupt_dedup(self):
        store = Store(self.path)
        try:
            with store.transaction():
                self.assert_diagnostic("E_SOURCE_MISSING", lambda: store.put("x", ["sha256:" + "0" * 64]))
                ref = store.put("x")
                store.db.execute("UPDATE artifacts SET body='{}' WHERE id=?", (ref,))
                self.assert_diagnostic("E_INTEGRITY", lambda: store.put("x"))
        finally:
            store.close()


class ProcessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "store.sqlite"
        self.source = Path(self.tmp.name) / "demo.prm"
        self.source.write_text(DEMO)
        self.env = dict(os.environ, PYTHONPATH=str(LANGUAGE))

    def tearDown(self):
        self.tmp.cleanup()

    def cli(self, command, *extra):
        args = [sys.executable, "-m", "primordial", command]
        if command != "inspect":
            args.append(str(self.source))
        if command != "check":
            args.extend(["--store", str(self.path), "--run-id", "process"])
        return subprocess.run(args + list(extra) + ["--json"], env=self.env, capture_output=True, text=True, timeout=15)

    def test_restart_after_committed_publication(self):
        self.assertEqual(json.loads(self.cli("run", "--allow", GRANTS).stdout)["completed_steps"], 4)
        # Separate process stops after publish, before the next checkpoint.
        stopped = self.cli("run", "--allow", GRANTS, "--stop-after", "6")
        self.assertEqual(json.loads(stopped.stdout)["completed_steps"], 6)
        self.assertEqual(self.cli("run", "--allow", GRANTS).returncode, 0)
        final = self.cli("run", "--allow", GRANTS)
        self.assertEqual(json.loads(final.stdout)["status"], "complete")
        observed = json.loads(self.cli("inspect").stdout)
        self.assertEqual(len(observed["outbox"]), 1)
        self.assertEqual(len(observed["steps"]), 8)

    def test_process_death_after_model_invocation_is_not_retried(self):
        marker = Path(self.tmp.name) / "called"
        script = '''
import os, sys
from pathlib import Path
from primordial.runtime import ExtractiveStub, execute
from primordial.frontend import EFFECTS
class Dies(ExtractiveStub):
    def derive(self, text):
        Path(sys.argv[3]).write_text("called")
        os._exit(23)
execute(Path(sys.argv[1]).read_text(), sys.argv[2], "process", EFFECTS, adapter=Dies())
'''
        child = subprocess.run([sys.executable, "-c", script, str(self.source), str(self.path), str(marker)],
                               env=self.env, capture_output=True, timeout=15)
        self.assertEqual(child.returncode, 23)
        self.assertTrue(marker.exists())
        resumed = self.cli("run", "--allow", GRANTS)
        self.assertEqual(resumed.returncode, 1)
        self.assertEqual(json.loads(resumed.stdout)["diagnostic"]["code"], "E_EFFECT_UNCERTAIN")
        self.assertEqual(json.loads(self.cli("inspect").stdout)["outbox"], [])

    def test_concurrent_runners_do_not_duplicate_local_publication(self):
        self.source.write_text(task('let a = remember("x"); let p = publish(a); return p;'))
        args = [sys.executable, "-m", "primordial", "run", str(self.source), "--store", str(self.path),
                "--run-id", "process", "--allow", GRANTS, "--json"]
        children = [subprocess.Popen(args, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(4)]
        for child in children:
            stdout, stderr = child.communicate(timeout=15)
            self.assertEqual(child.returncode, 0, stderr + stdout)
            self.assertEqual(json.loads(stdout)["status"], "complete")
        self.assertEqual(len(json.loads(self.cli("inspect").stdout)["outbox"]), 1)

    def test_process_death_before_local_transaction_commit_rolls_back(self):
        self.source.write_text(task('let a = remember("x"); let p = publish(a); return p;'))
        self.assertEqual(self.cli("run", "--allow", GRANTS, "--stop-after", "1").returncode, 0)
        script = '''
import os, sqlite3, sys
db = sqlite3.connect(sys.argv[1], isolation_level=None)
db.execute("BEGIN IMMEDIATE")
ref, = db.execute("SELECT id FROM artifacts").fetchone()
db.execute("INSERT INTO outbox VALUES ('process',1,?,'x')", (ref,))
os._exit(24)
'''
        child = subprocess.run([sys.executable, "-c", script, str(self.path)], env=self.env, timeout=15)
        self.assertEqual(child.returncode, 24)
        self.assertEqual(json.loads(self.cli("inspect").stdout)["outbox"], [])
        self.assertEqual(self.cli("run", "--allow", GRANTS).returncode, 0)
        self.assertEqual(len(json.loads(self.cli("inspect").stdout)["outbox"]), 1)

    def test_cli_rejections_and_missing_store(self):
        denied = self.cli("run")
        self.assertEqual(denied.returncode, 1)
        self.assertEqual(json.loads(denied.stdout)["diagnostic"]["code"], "E_PERMISSION")
        self.assertFalse(self.path.exists())
        self.assertEqual(self.cli("inspect").returncode, 1)
        self.assertFalse(self.path.exists())
        for file, expected in (("absence-is-not-evidence.prm", "E_TYPE"),
                               ("use-after-compaction.prm", "E_CONSUMED"),
                               ("undeclared-publication.prm", "E_EFFECT_MISSING")):
            self.source.write_text((LANGUAGE / "examples/rejected" / file).read_text())
            result = self.cli("check")
            self.assertEqual(result.returncode, 1)
            diagnostic = json.loads(result.stdout)["diagnostic"]
            self.assertEqual(diagnostic["code"], expected)
            self.assertGreater(diagnostic["line"], 1)


if __name__ == "__main__":
    unittest.main()
