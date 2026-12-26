# SPDX-License-Identifier: AGPL-3.0-or-later
"""Durable store policy through the real CLI on both engines (owner decisions 2026-10-27).

Declared store_meta semantics/format are enforced by every engine before any mutation;
a new durable run identity requires a verified lock; a rejected argument leaves no store.
File bytes are hashed before and after every rejection."""
import hashlib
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
from primordial.lockfile import canonical, sha256

SEED_STORE = LANGUAGE / 'tests' / 'fixtures' / 'stores' / 'seed-5e709ec-remembrance-paused.sqlite'
REMEMBRANCE = LANGUAGE / 'examples' / 'remembrance.prm'
LEGACY_GRANTS = 'store.read,store.write,model.call,outbox.write'
MAIN = 'module main; import util; task main(text: Text) -> Artifact<Text> effects [store.write] { return remember(util::label(text)); }'
UTIL = 'module util; fn label(x: Text) -> Text { return text_join([x, "!"], ""); }'
UTIL_EDITED = 'module util; fn label(x: Text) -> Text { return text_join([x, "?"], ""); }'
SIDECARS = ('-journal', '-wal', '-shm')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sidecars(path):
    return [str(path) + s for s in SIDECARS if Path(str(path) + s).exists()]


class DurablePolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if shutil.which('cargo') is None:
            raise RuntimeError('Native parity requires Cargo; absence is not a skip')
        cls.scratch = tempfile.TemporaryDirectory(prefix='primordial-durable-policy-')
        cls.addClassCleanup(cls.scratch.cleanup)
        cls.pkg = Path(cls.scratch.name) / 'pkg'
        cls.pkg.mkdir()
        (cls.pkg / 'main.prm').write_text(MAIN)
        (cls.pkg / 'util.prm').write_text(UTIL)
        (cls.pkg / 'caps.json').write_text(json.dumps({'grants': {'store.write': ['*']}}))
        cls.binary = Path(cls.scratch.name) / 'main-native'
        # compile keeps the lock optional (owner decision); the binary embeds its closure.
        cls.compiled = cls._cli(cls.pkg, 'compile', 'main.prm', '--output', str(cls.binary))
        assert cls.compiled['status'] == 'compiled', cls.compiled
        cls.lock_result = cls._cli(cls.pkg, 'lock', 'main.prm')
        assert cls.lock_result['status'] == 'created', cls.lock_result

    @staticmethod
    def _cli(cwd, *args, expect=0):
        env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
        env['PYTHONPATH'] = str(LANGUAGE)
        process = subprocess.run([sys.executable, '-m', 'primordial', *args, '--json'], cwd=cwd, env=env,
                                 capture_output=True, text=True, timeout=600)
        assert process.returncode == expect, (args, process.returncode, process.stdout + process.stderr)
        assert not process.stderr, process.stderr
        return json.loads(process.stdout)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='primordial-durable-policy-case-')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.store = self.base / 'store.sqlite'
        (self.pkg / 'util.prm').write_text(UTIL)

    def cli(self, *args, expect=0):
        return self._cli(self.pkg, *args, expect=expect)

    def code(self, *args):
        return self.cli(*args, expect=1)['diagnostic']

    def native(self, *args, expect=0):
        process = subprocess.run([str(self.binary), *args, '--json'], cwd=self.pkg, capture_output=True, text=True,
                                 timeout=120, env={**os.environ, 'PATH': '/nonexistent'})
        self.assertEqual(expect, process.returncode, process.stdout + process.stderr)
        self.assertFalse(process.stderr, process.stderr)
        return json.loads(process.stdout)

    def native_code(self, *args):
        return self.native(*args, expect=1)['diagnostic']

    def run_args(self, run_id, *extra, lock=True, store=None, inputs='{"text": "a"}'):
        args = ['run', 'main.prm']
        if lock:
            args += ['--lock', 'primordial.lock']
        return args + ['--inputs', inputs, '--store', str(store or self.store), '--run-id', run_id,
                       '--capabilities', 'caps.json', *extra]

    def native_args(self, run_id, *extra, lock=True, store=None, inputs='{"text": "a"}'):
        # The binary applies the same policy as the reference (owner decision 2026-10-27): a new
        # identity needs --lock; the default here mints, lock=False exercises resume and refusal.
        args = ['--lock', 'primordial.lock'] if lock else []
        return args + ['--inputs', inputs, '--store', str(store or self.store), '--run-id', run_id, '--capabilities', 'caps.json', *extra]

    def declare(self, key, value):
        db = sqlite3.connect(str(self.store))
        db.execute('UPDATE store_meta SET value=? WHERE key=?', (value, key))
        db.commit()
        db.close()

    def declare_undecodable(self, key, hex_bytes):
        """A TEXT cell (not a BLOB) whose bytes are not UTF-8; a parameter would bind as a BLOB."""
        db = sqlite3.connect(str(self.store))
        db.execute("UPDATE store_meta SET value=CAST(X'" + hex_bytes + "' AS TEXT) WHERE key=?", (key,))
        db.commit()
        self.assertEqual([('text',)], db.execute('SELECT typeof(value) FROM store_meta WHERE key=?', (key,)).fetchall())
        db.close()

    def clear_side_files(self):
        """Remove the -wal/-shm no connection holds. The system SQLite the native binary links keeps them after
        a read-write connection closes (they belong to a WAL-mode store, not to a failure); the test then exercises
        the no-live-index path again."""
        for file in sidecars(self.store):
            os.remove(file)

    def assert_untouched(self, before, path=None):
        path = path or self.store
        self.assertEqual(before, sha(path), 'rejection must not change the store bytes')
        self.assertEqual([], sidecars(path), 'rejection must not leave SQLite side files')

    def general_store_on_both_engines(self):
        reference = self.cli(*self.run_args('ref-1'))
        self.assertEqual('complete', reference['status'])
        native = self.native(*self.native_args('nat-1'))
        self.assertEqual('complete', native['status'])
        self.assertEqual(reference['result'], native['result'], 'same program, same artifact on both engines')
        migrated = self.cli('migrate', '--store', str(self.store), '--to', 'meta-1')
        self.assertEqual(('migrated', 'primordial-general-1', 'primordial-general-2'), (migrated['status'], migrated['semantics'], migrated['format']))
        return reference['result']

    def test_alien_declaration_refused_by_reference_and_native_before_mutation(self):
        result = self.general_store_on_both_engines()
        # Positive control: a correctly declared store keeps opening on both engines.
        self.assertEqual(result, self.cli(*self.run_args('ref-1', lock=False))['result'])
        self.assertEqual(result, self.native(*self.native_args('nat-1', lock=False))['result'])
        self.assertEqual('ref-1', self.cli('runtime-inspect', '--store', str(self.store), '--run-id', 'ref-1')['run']['id'])
        self.assertEqual('nat-1', self.native('runtime-inspect', '--store', str(self.store), '--run-id', 'nat-1')['run']['id'])
        receipt = self.base / 'receipt.json'
        receipt.write_text(json.dumps({'receipt_id': 'r', 'intent': {}, 'text': 't', 'evidence': {'kind': 'operator-observation'}}))
        for key, value in (('semantics', 'alien-semantics-9'), ('format', 'primordial-core-1'), ('semantics', '0.1.0')):
            with self.subTest(declared={key: value}):
                self.declare(key, value)
                before = sha(self.store)
                observed = {}
                observed['reference run (resume)'] = self.code(*self.run_args('ref-1', lock=False))
                observed['reference run (new identity, verified lock)'] = self.code(*self.run_args('ref-2'))
                observed['reference runtime-inspect'] = self.code('runtime-inspect', '--store', str(self.store), '--run-id', 'ref-1')
                observed['reference reconcile'] = self.code('reconcile', '--store', str(self.store), '--run-id', 'ref-1', '--address', 'a', '--receipt', str(receipt), '--attest')
                observed['native run (resume)'] = self.native_code(*self.native_args('nat-1', lock=False))
                observed['native run (new identity, verified lock)'] = self.native_code(*self.native_args('nat-2'))
                observed['native runtime-inspect'] = self.native_code('runtime-inspect', '--store', str(self.store), '--run-id', 'nat-1')
                observed['native reconcile'] = self.native_code('reconcile', '--store', str(self.store), '--run-id', 'nat-1', '--address', 'a', '--receipt', str(receipt), '--attest')
                for surface, diagnostic in observed.items():
                    self.assertEqual('E_STORE_SEMANTICS', diagnostic['code'], surface + ': ' + json.dumps(diagnostic))
                    self.assertIn(key, diagnostic['message'], surface)
                self.assertEqual(observed['reference run (resume)']['message'], observed['native run (resume)']['message'], 'engines agree word for word')
                self.assert_untouched(before)
                db = sqlite3.connect(str(self.store))
                self.assertEqual([('nat-1',), ('ref-1',)], db.execute('SELECT id FROM g_runs ORDER BY id').fetchall(), 'no identity minted')
                db.close()
                self.assertEqual('unknown', self.cli('store-info', '--store', str(self.store))['status'], 'store-info still describes the store')
            self.declare('semantics', 'primordial-general-1')
            self.declare('format', 'primordial-general-2')
        self.assertEqual(result, self.cli(*self.run_args('ref-1', lock=False))['result'], 'restored declaration opens again')
        self.assertEqual(result, self.native(*self.native_args('nat-1', lock=False))['result'])
        # user_version is still checked first: a foreign integer wins over a foreign declaration.
        self.declare('semantics', 'alien-semantics-9')
        db = sqlite3.connect(str(self.store))
        db.execute('PRAGMA user_version=7')
        db.commit()
        db.close()
        before = sha(self.store)
        self.assertEqual('E_STORE_SCHEMA', self.code(*self.run_args('ref-1', lock=False))['code'])
        self.assertEqual('E_STORE_SCHEMA', self.native_code(*self.native_args('nat-1', lock=False))['code'])
        self.assertEqual('E_STORE_SCHEMA', self.code('runtime-inspect', '--store', str(self.store), '--run-id', 'ref-1')['code'])
        self.assertEqual('E_STORE_SCHEMA', self.native_code('runtime-inspect', '--store', str(self.store), '--run-id', 'nat-1')['code'])
        self.assert_untouched(before)

    def test_undecodable_declaration_is_a_semantics_refusal_on_every_engine(self):
        """durable_policy_revalidation_r1 N5: a TEXT declaration whose bytes are not UTF-8 is not this engine's
        semantics either. It was E_HOST_IO on the reference (sqlite3 refused the row) and a caught panic
        (E_NATIVE_PANIC, stderr) on native; now every engine says E_STORE_SEMANTICS with one message, bytes
        unchanged, and store-info still describes the store."""
        result = self.general_store_on_both_engines()
        for key in ('semantics', 'format'):
            with self.subTest(declared=key):
                self.declare_undecodable(key, 'ff00fe')
                before = sha(self.store)
                observed = {}
                observed['reference run (resume)'] = self.code(*self.run_args('ref-1', lock=False))
                observed['reference run (new identity, verified lock)'] = self.code(*self.run_args('ref-2'))
                observed['reference runtime-inspect'] = self.code('runtime-inspect', '--store', str(self.store), '--run-id', 'ref-1')
                observed['native run (resume)'] = self.native_code(*self.native_args('nat-1', lock=False))
                observed['native run (new identity, verified lock)'] = self.native_code(*self.native_args('nat-2'))
                observed['native runtime-inspect'] = self.native_code('runtime-inspect', '--store', str(self.store), '--run-id', 'nat-1')
                for surface, diagnostic in observed.items():
                    self.assertEqual('E_STORE_SEMANTICS', diagnostic['code'], surface + ': ' + json.dumps(diagnostic))
                    self.assertIn("Store declares " + key + " b'\\xff\\x00\\xfe'", diagnostic['message'], surface)
                self.assertEqual(observed['reference run (resume)']['message'], observed['native run (resume)']['message'], 'engines agree word for word')
                self.assert_untouched(before)
                db = sqlite3.connect(str(self.store))
                self.assertEqual([('nat-1',), ('ref-1',)], db.execute('SELECT id FROM g_runs ORDER BY id').fetchall(), 'no identity minted')
                db.close()
                info = self.cli('store-info', '--store', str(self.store))
                self.assertEqual(('unknown', True, {'invalid_utf8_hex': 'ff00fe'}), (info['status'], info.get('semantics_conflict'), info['declared'][key]), 'store-info still describes the store')
                self.assertEqual('E_STORE_SEMANTICS', self.code('migrate', '--store', str(self.store), '--to', 'meta-1')['code'])
                self.assert_untouched(before)
            self.declare('semantics', 'primordial-general-1')
            self.declare('format', 'primordial-general-2')
        self.assertEqual(result, self.cli(*self.run_args('ref-1', lock=False))['result'], 'restored declaration opens again')
        self.assertEqual(result, self.native(*self.native_args('nat-1', lock=False))['result'])
        # The legacy engine judges the same bytes the same way (its own path: the general store's
        # migration left a backup beside self.store, which migrate rightly refuses to overwrite).
        legacy = self.base / 'legacy.sqlite'
        shutil.copyfile(SEED_STORE, legacy)
        self.assertEqual('migrated', self.cli('migrate', '--store', str(legacy), '--to', 'meta-1')['status'])
        self.store = legacy
        self.declare_undecodable('semantics', 'ff00fe')
        before = sha(legacy)
        run = self.code('run', str(REMEMBRANCE), '--store', str(legacy), '--run-id', 'remembrance', '--allow', LEGACY_GRANTS)
        inspect = self.code('inspect', '--store', str(legacy), '--run-id', 'remembrance')
        self.assertEqual(('E_STORE_SEMANTICS', 'E_STORE_SEMANTICS'), (run['code'], inspect['code']), (run, inspect))
        self.assertIn("Store declares semantics b'\\xff\\x00\\xfe'; this engine is 0.1.0", run['message'])
        self.assert_untouched(before, legacy)

    def test_valid_text_declaration_is_rendered_identically_by_every_engine(self):
        """durable_policy_revalidation_r2 M1: a valid text declaration with an escaped or non-printable character was
        rendered by Python's repr on the reference and raw by native (same code). Both now use one documented rule
        (design/migration.md, Repair 3): quotes as repr chooses them, backslash/quote/tab/newline/return escaped, other
        C0 controls, DEL and C1 controls as \\xhh, everything else literal. The expected text is computed here from that
        rule, not read from either engine; Python's repr is not the oracle (it escapes by a Unicode database that differs
        between 3.11 and 3.15, e.g. U+1FA89)."""
        result = self.general_store_on_both_engines()
        cases = (('\n', "'\\n'"), ('\\', "'\\\\'"), ('\x7f', "'\\x7f'"), ('\x00', "'\\x00'"), ('\x85', "'\\x85'"), ("''", '"\'\'"'),
                 ('primordial-general-1\x00', "'primordial-general-1\\x00'"), ('\\\\\'"', "'\\\\\\\\\\'\"'"), ('\t\r', "'\\t\\r'"),
                 ('\xa0', "'\xa0'"), ('\u200b', "'\u200b'"), ('\U0001fa89', "'\U0001fa89'"), ('\U0001f600', "'\U0001f600'"),
                 ('other-engine', "'other-engine'"))
        for value, rendered in cases:
            with self.subTest(value=value.encode('unicode_escape').decode('ascii')):
                self.declare('semantics', value)
                db = sqlite3.connect(str(self.store))
                self.assertEqual(('text', value.encode('utf-8').hex().upper()), db.execute("SELECT typeof(value), hex(value) FROM store_meta WHERE key='semantics'").fetchone(), 'the cell holds exactly these UTF-8 bytes as TEXT')
                db.close()
                before = sha(self.store)
                expected = 'Store declares semantics ' + rendered + '; this engine is primordial-general-1. Nothing was changed'
                observed = {'reference run (resume)': self.code(*self.run_args('ref-1', lock=False)),
                            'reference runtime-inspect': self.code('runtime-inspect', '--store', str(self.store), '--run-id', 'ref-1'),
                            'native run (resume)': self.native_code(*self.native_args('nat-1', lock=False)),
                            'native runtime-inspect': self.native_code('runtime-inspect', '--store', str(self.store), '--run-id', 'nat-1')}
                for surface, diagnostic in observed.items():
                    self.assertEqual(('E_STORE_SEMANTICS', expected), (diagnostic['code'], diagnostic['message']), surface)
                self.assert_untouched(before)
        self.declare('semantics', 'primordial-general-1')
        self.assertEqual(result, self.cli(*self.run_args('ref-1', lock=False))['result'], 'restored declaration opens again')
        self.assertEqual(result, self.native(*self.native_args('nat-1', lock=False))['result'])
        # The legacy engine renders through the same function.
        legacy = self.base / 'legacy.sqlite'
        shutil.copyfile(SEED_STORE, legacy)
        self.assertEqual('migrated', self.cli('migrate', '--store', str(legacy), '--to', 'meta-1')['status'])
        self.store = legacy
        self.declare('semantics', "it's\n")
        before = sha(legacy)
        expected = 'Store declares semantics "it\'s\\n"; this engine is 0.1.0. Nothing was changed'
        run = self.code('run', str(REMEMBRANCE), '--store', str(legacy), '--run-id', 'remembrance', '--allow', LEGACY_GRANTS)
        inspect = self.code('inspect', '--store', str(legacy), '--run-id', 'remembrance')
        self.assertEqual([('E_STORE_SEMANTICS', expected)] * 2, [(d['code'], d['message']) for d in (run, inspect)])
        self.assert_untouched(before, legacy)

    def test_wal_mode_store_is_read_by_both_engines_without_creating_side_files(self):
        """durable_policy_revalidation_r2 W1: a store switched to WAL mode by hand (the engines never write one) resumed
        on the reference but not on the lockless native binary, whose read-only run_exists open failed with E_HOST_IO
        ("unable to open database file": the system SQLite refuses a plain read-only open of a WAL store with no -shm),
        and runtime-inspect on either engine left -wal/-shm behind. Both engines now open a WAL store that has no live
        WAL index (no -shm, no or an empty -wal) immutable=1 for their read-only surfaces (the trace lane's rule):
        nothing is created, and the store resumes on both engines with the same artifact."""
        result = self.general_store_on_both_engines()
        db = sqlite3.connect(str(self.store))
        self.assertEqual('wal', db.execute('PRAGMA journal_mode=WAL').fetchone()[0])
        db.close()
        self.assertEqual(b'\x02\x02', self.store.read_bytes()[18:20], 'header bytes 18/19 mark a WAL-mode file')
        self.clear_side_files()
        before = sha(self.store)
        listing = sorted(os.listdir(self.base))
        for surface, call in (('reference runtime-inspect', lambda: self.cli('runtime-inspect', '--store', str(self.store), '--run-id', 'ref-1')['run']['id']),
                              ('native runtime-inspect', lambda: self.native('runtime-inspect', '--store', str(self.store), '--run-id', 'nat-1')['run']['id'])):
            with self.subTest(surface=surface):
                self.assertIn(call(), ('ref-1', 'nat-1'))
                self.assertEqual(listing, sorted(os.listdir(self.base)), surface + ': a read-only inspection of a WAL store with no live index creates no file')
                self.assertEqual(before, sha(self.store))
        # Resume without a lock on both engines: the read-only predicate, then the engine's own read-write open.
        self.assertEqual(result, self.cli(*self.run_args('ref-1', lock=False))['result'])
        self.clear_side_files()
        self.assertEqual(result, self.native(*self.native_args('nat-1', lock=False))['result'], 'the binary resumes a WAL store without a lock')
        self.assertEqual(before, sha(self.store), 'a replayed run writes nothing to the main file')
        # With the side files a read-write connection may leave behind, the live-index path is taken: still both engines.
        self.assertEqual(result, self.cli(*self.run_args('nat-1', lock=False))['result'])
        self.assertEqual(result, self.native(*self.native_args('ref-1', lock=False))['result'])
        self.clear_side_files()
        # The lock policy holds on a WAL store too: no new identity without a lock, no file of any name.
        self.assertEqual('E_LOCK_REQUIRED', self.code(*self.run_args('ref-2', lock=False))['code'])
        self.assertEqual('E_LOCK_REQUIRED', self.native_code(*self.native_args('nat-2', lock=False))['code'])
        self.assertEqual(listing, sorted(os.listdir(self.base)))
        self.assert_untouched(before)
        # An undecodable declaration on the WAL store is the semantics refusal on both engines with one message. The
        # read-only inspections create no file; a resume is refused inside the engine's own read-write open, whose WAL
        # files the system SQLite may keep (a first version of this test expected none there: retained in the receipt).
        self.declare_undecodable('semantics', 'ff00fe')
        self.clear_side_files()
        before = sha(self.store)
        observed = {'reference runtime-inspect': self.code('runtime-inspect', '--store', str(self.store), '--run-id', 'ref-1'),
                    'native runtime-inspect': self.native_code('runtime-inspect', '--store', str(self.store), '--run-id', 'nat-1')}
        self.assertEqual(listing, sorted(os.listdir(self.base)), 'a refused read-only inspection creates no file')
        observed['reference run (resume)'] = self.code(*self.run_args('ref-1', lock=False))
        observed['native run (resume)'] = self.native_code(*self.native_args('nat-1', lock=False))
        for surface, diagnostic in observed.items():
            self.assertEqual(('E_STORE_SEMANTICS', observed['reference run (resume)']['message']), (diagnostic['code'], diagnostic['message']), surface)
        self.clear_side_files()
        self.assert_untouched(before)
        db = sqlite3.connect(str(self.store))
        self.assertEqual(([('nat-1',), ('ref-1',)], 'wal'), (db.execute('SELECT id FROM g_runs ORDER BY id').fetchall(), db.execute('PRAGMA journal_mode').fetchone()[0]))
        db.close()

    def test_timeout_rejection_names_the_deadline_on_both_engines(self):
        """durable_policy_revalidation_r2: --timeout 0 was E_BUDGET on both engines with two texts ('Positive deadline
        required' / 'Finite positive timeout required'). One text now, the reference Budget's; no store is created,
        with or without --lock."""
        for value in ('0', '-1', 'inf', 'nan'):
            for lock in (True, False):
                with self.subTest(timeout=value, lock=lock):
                    fresh = self.base / 'fresh.sqlite'
                    reference = self.code(*self.run_args('job', '--timeout', value, store=fresh, lock=lock))
                    native = self.native_code(*self.native_args('job', '--timeout', value, store=fresh, lock=lock))
                    self.assertEqual(('E_BUDGET', 'Positive deadline required'), (reference['code'], reference['message']))
                    self.assertEqual((reference['code'], reference['message']), (native['code'], native['message']), 'engines agree word for word')
                    self.assertFalse(fresh.exists(), 'a rejected run must not create the store')

    def test_legacy_engine_refuses_alien_declaration_before_mutation(self):
        shutil.copyfile(SEED_STORE, self.store)
        self.assertEqual('migrated', self.cli('migrate', '--store', str(self.store), '--to', 'meta-1')['status'])
        legacy = ['run', str(REMEMBRANCE), '--store', str(self.store), '--run-id', 'remembrance', '--allow', LEGACY_GRANTS]
        baseline = self.cli('inspect', '--store', str(self.store), '--run-id', 'remembrance')
        for key, value in (('semantics', 'alien-semantics-9'), ('semantics', 'primordial-general-1'), ('format', 'primordial-general-2')):
            with self.subTest(declared={key: value}):
                self.declare(key, value)
                before = sha(self.store)
                run = self.code(*legacy)
                inspect = self.code('inspect', '--store', str(self.store), '--run-id', 'remembrance')
                self.assertEqual(('E_STORE_SEMANTICS', 'E_STORE_SEMANTICS'), (run['code'], inspect['code']), (run, inspect))
                self.assertIn('this engine is ' + {'semantics': '0.1.0', 'format': 'primordial-core-1'}[key], run['message'])
                self.assert_untouched(before)
            self.declare('semantics', '0.1.0')
            self.declare('format', 'primordial-core-1')
        self.assertEqual(baseline, self.cli('inspect', '--store', str(self.store), '--run-id', 'remembrance'), 'nothing changed while refused')
        self.assertEqual('paused', self.cli(*legacy)['status'], 'the restored declaration resumes as before')
        # A never-migrated legacy store (no store_meta) keeps opening exactly as before.
        plain = self.base / 'plain.sqlite'
        shutil.copyfile(SEED_STORE, plain)
        self.assertEqual('paused', self.cli('run', str(REMEMBRANCE), '--store', str(plain), '--run-id', 'remembrance', '--allow', LEGACY_GRANTS)['status'])

    def test_new_identity_requires_verified_lock_and_resume_does_not(self):
        listing = sorted(os.listdir(self.base))
        refused = self.code(*self.run_args('r1', lock=False))
        self.assertEqual('E_LOCK_REQUIRED', refused['code'], refused)
        self.assertFalse(self.store.exists(), 'no store file may be created for a refused new identity')
        self.assertEqual(listing, sorted(os.listdir(self.base)), 'no file of any name may appear')
        first = self.cli(*self.run_args('r1'))
        self.assertEqual('complete', first['status'])
        self.assertEqual(first['result'], self.cli(*self.run_args('r1', lock=False))['result'], 'resume without a lock is unchanged')
        self.assertEqual(first['result'], self.cli(*self.run_args('r1'))['result'], 'resume with a lock is unchanged')
        before = sha(self.store)
        self.assertEqual('E_LOCK_REQUIRED', self.code(*self.run_args('r2', lock=False))['code'], 'an existing store does not excuse a new identity')
        self.assert_untouched(before)
        db = sqlite3.connect(str(self.store))
        self.assertEqual([('r1',)], db.execute('SELECT id FROM g_runs').fetchall())
        db.close()
        # The lock is still verified on resume: an edited module is E_LOCK_MISMATCH with the lock, E_RUN_MISMATCH without.
        (self.pkg / 'util.prm').write_text(UTIL_EDITED)
        self.assertEqual('E_LOCK_MISMATCH', self.code(*self.run_args('r1'))['code'])
        self.assertEqual('E_RUN_MISMATCH', self.code(*self.run_args('r1', lock=False))['code'])
        self.assert_untouched(before)
        (self.pkg / 'util.prm').write_text(UTIL)
        # Unchanged surfaces: run without a store, check and compile (setUpClass compiled without a lock), legacy workflows.
        self.assertEqual('checked', self.cli('check', 'main.prm')['status'])
        pure = self.cli('run', 'main.prm', '--inputs', '{"text": "a"}', expect=1)
        self.assertEqual('E_HOST_REQUIRED', pure['diagnostic']['code'], 'a store-less run of an effectful task fails on the effect, not on the lock')
        (self.pkg / 'pure.prm').write_text('module pure; task main(text: Text) -> I64 effects [] { return text_len(text); }')
        self.assertEqual(1, self.cli('run', 'pure.prm', '--inputs', '{"text": "a"}')['value'], 'run without a store needs no lock')
        self.assertEqual('compiled', self.compiled['status'], 'compile without a lock succeeded in setUpClass')
        legacy_store = self.base / 'legacy.sqlite'
        self.assertEqual('paused', self.cli('run', str(REMEMBRANCE), '--store', str(legacy_store), '--run-id', 'fresh', '--allow', LEGACY_GRANTS, '--stop-after', '1')['status'],
                         'legacy v0.1 workflows mint identities without a lock, as before')
        self.assertEqual('E_ARGUMENT', self.code('run', str(REMEMBRANCE), '--lock', 'primordial.lock', '--store', str(legacy_store), '--run-id', 'fresh', '--allow', LEGACY_GRANTS)['code'])

    def test_native_binary_enforces_the_lock_policy_like_the_reference(self):
        """The owner's decision binds both engines (simplicity_r1 F3): a compiled binary refuses to mint a new
        durable identity without --lock with the reference's words, verifies the lock it is given (integrity as
        lockfile.read_lock, then the closure it names must be the embedded one), and resumes with or without one."""
        listing = sorted(os.listdir(self.base))
        refused = self.native_code(*self.native_args('n1', lock=False))
        self.assertEqual('E_LOCK_REQUIRED', refused['code'], refused)
        self.assertEqual(self.code(*self.run_args('n1', lock=False))['message'], refused['message'], 'engines agree word for word')
        self.assertFalse(self.store.exists(), 'no store file may be created for a refused new identity')
        self.assertEqual(listing, sorted(os.listdir(self.base)), 'no file of any name may appear')
        native = self.native(*self.native_args('n1'))
        self.assertEqual('complete', native['status'])
        self.assertEqual(native['result'], self.cli(*self.run_args('n1', lock=False))['result'], 'the reference resumes the identity the binary minted')
        self.assertEqual(native['result'], self.native(*self.native_args('n1', lock=False))['result'], 'resume without a lock is unchanged')
        self.assertEqual(native['result'], self.native(*self.native_args('n1'))['result'], 'resume with a lock is unchanged')
        before = sha(self.store)
        self.assertEqual('E_LOCK_REQUIRED', self.native_code(*self.native_args('n2', lock=False))['code'], 'an existing store does not excuse a new identity')
        self.assert_untouched(before)
        db = sqlite3.connect(str(self.store))
        self.assertEqual([('n1',)], db.execute('SELECT id FROM g_runs').fetchall(), 'no identity minted')
        db.close()
        # The lock a binary is given is verified; tampering is refused by both engines with one code and one message.
        document = json.loads((self.pkg / 'primordial.lock').read_text())
        other = {key: value for key, value in document.items() if key != 'lock_hash'}
        other['closure_hash'] = '0' * 64
        other['lock_hash'] = sha256(canonical(other).encode('utf-8'))
        (self.base / 'other-closure.lock').write_text(canonical(other))
        corrupt = json.loads(json.dumps(document))
        corrupt['modules']['util']['sha256'] = '1' * 64
        (self.base / 'corrupt.lock').write_text(canonical(corrupt))
        (self.base / 'schema.lock').write_text(canonical({**document, 'schema': 'primordial-lock-0'}))
        for name, expected in (('other-closure.lock', 'E_LOCK_MISMATCH'), ('corrupt.lock', 'E_LOCK_INVALID'),
                               ('schema.lock', 'E_LOCK_SCHEMA'), ('absent.lock', 'E_LOCK_MISSING')):
            with self.subTest(lock=name):
                lock = str(self.base / name)
                before = sha(self.store)
                native = self.native_code('--lock', lock, *self.native_args('n3', lock=False))
                reference = self.code('run', 'main.prm', '--lock', lock, '--inputs', '{"text": "a"}', '--store', str(self.store),
                                      '--run-id', 'n3', '--capabilities', 'caps.json')
                self.assertEqual((expected, expected), (native['code'], reference['code']), (native, reference))
                if expected != 'E_LOCK_MISSING':  # the OS error text differs between Rust and Python
                    self.assertEqual(reference['message'], native['message'], 'engines agree word for word')
                self.assert_untouched(before)
        # --lock stays a run option on the binary too; its other subcommands refuse it.
        self.assertEqual('E_ARGUMENT', self.native_code('runtime-inspect', '--store', str(self.store), '--run-id', 'n1', '--lock', 'primordial.lock')['code'])

    def test_rejected_arguments_leave_no_store_on_either_engine(self):
        """native_revalidation_r1 O1 and durable_policy_scrutiny_r1 N3: budgets, run id and typed inputs are
        validated before the store is opened, so a rejected run leaves no file and burns no run id on either engine."""
        good = '{"text": "a"}'
        # --max-calls, --max-output-bytes and --timeout are host budgets judged beside fuel and depth on
        # both engines; native once read --max-calls after the lock policy (durable_policy_revalidation_r1 N4).
        cases = (('E_BUDGET', ('--fuel', '0'), good), ('E_BUDGET', ('--fuel', '-3'), good), ('E_BUDGET', ('--depth-limit', '0'), good),
                 ('E_BUDGET', ('--depth-limit', '257'), good), ('E_BUDGET', ('--depth-limit', '-1'), good), ('E_RUN_ID', (), good),
                 ('E_BUDGET', ('--max-calls', '-1'), good), ('E_BUDGET', ('--max-output-bytes', '-1'), good), ('E_BUDGET', ('--timeout', '0'), good),
                 ('E_INPUT_TYPE', (), '{"text": 5}'), ('E_INPUT', (), '{"text": "a", "extra": 1}'), ('E_INPUT', (), '{}'), ('E_INPUT', (), '[]'))
        for index, (expected, extra, inputs) in enumerate(cases):
            run_id = 'bad id' if expected == 'E_RUN_ID' else 'job'
            with self.subTest(engine='reference', expected=expected, extra=extra, inputs=inputs):
                fresh = self.base / f'ref-{index}.sqlite'
                self.assertEqual(expected, self.code(*self.run_args(run_id, *extra, store=fresh, inputs=inputs))['code'])
                self.assertFalse(fresh.exists(), 'a rejected run must not create the store')
                self.assertEqual(expected, self.code(*self.run_args(run_id, *extra, store=fresh, inputs=inputs, lock=False))['code'], 'argument errors precede the lock policy')
                self.assertFalse(fresh.exists())
                if expected != 'E_RUN_ID':
                    self.assertEqual('complete', self.cli(*self.run_args(run_id, store=fresh))['status'], 'the corrected invocation under the same run id runs')
            with self.subTest(engine='native', expected=expected, extra=extra, inputs=inputs):
                fresh = self.base / f'nat-{index}.sqlite'
                self.assertEqual(expected, self.native_code(*self.native_args(run_id, *extra, store=fresh, inputs=inputs))['code'])
                self.assertFalse(fresh.exists(), 'a rejected run must not create the store')
                self.assertEqual(expected, self.native_code(*self.native_args(run_id, *extra, store=fresh, inputs=inputs, lock=False))['code'], 'argument errors precede the lock policy')
                self.assertFalse(fresh.exists())
                if expected != 'E_RUN_ID':
                    self.assertEqual('complete', self.native(*self.native_args(run_id, store=fresh))['status'], 'the corrected invocation under the same run id runs')
        # An existing store stays byte-identical and gains no identity row. The hash is taken
        # before each rejection so one engine's failure cannot hide the other's behaviour.
        self.assertEqual('complete', self.cli(*self.run_args('ok'))['status'])
        for engine in ('reference', 'native'):
            for expected, extra, inputs in cases:
                run_id = 'bad id' if expected == 'E_RUN_ID' else 'new'
                with self.subTest(existing=True, engine=engine, expected=expected, extra=extra, inputs=inputs):
                    before = sha(self.store)
                    if engine == 'reference':
                        self.assertEqual(expected, self.code(*self.run_args(run_id, *extra, inputs=inputs))['code'])
                    else:
                        self.assertEqual(expected, self.native_code(*self.native_args(run_id, *extra, inputs=inputs))['code'])
                    self.assert_untouched(before)
                    db = sqlite3.connect(str(self.store))
                    self.assertEqual([('ok',)], db.execute('SELECT id FROM g_runs').fetchall(), 'no identity minted')
                    db.close()


if __name__ == '__main__':
    unittest.main()
