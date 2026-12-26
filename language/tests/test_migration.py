# SPDX-License-Identifier: AGPL-3.0-or-later
"""Store migration: prechange fixture retains identity, unknown versions reject without mutation,
interruption rolls back, resume completes once, and engines keep opening migrated stores."""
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
from unittest import mock

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))
from primordial.frontend import Diagnostic
from primordial import migration as migration_module
from primordial.migration import store_info, migrate, logical_hash

FIXTURES = LANGUAGE / 'tests' / 'fixtures'
SEED_STORE = FIXTURES / 'stores' / 'seed-5e709ec-remembrance-paused.sqlite'
SEED_INSPECT = FIXTURES / 'stores' / 'seed-5e709ec-remembrance-paused.inspect.json'
SEED_RECEIPT = FIXTURES / 'stores' / 'seed-5e709ec-remembrance-paused.receipt.json'
GRANTS = 'store.read,store.write,model.call,outbox.write'


def lhash(path):
    db = sqlite3.connect(str(path))
    try:
        db.execute('BEGIN')
        return logical_hash(db)
    finally:
        db.close()


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='primordial-migration-')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.store = self.base / 'remembrance.sqlite'
        shutil.copyfile(SEED_STORE, self.store)
        self.backup = self.base / 'remembrance.sqlite.pre-meta-1.bak'

    def cli(self, *args, expect=0):
        env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
        env['PYTHONPATH'] = str(LANGUAGE)
        process = subprocess.run([sys.executable, '-m', 'primordial', *args, '--json'], cwd=self.base, env=env,
                                 capture_output=True, text=True, timeout=120)
        self.assertEqual(expect, process.returncode, process.stdout + process.stderr)
        return json.loads(process.stdout)

    def code(self, *args):
        return self.cli(*args, expect=1)['diagnostic']['code']

    def resume(self):
        return self.cli('run', str(LANGUAGE / 'examples' / 'remembrance.prm'), '--store', str(self.store), '--run-id', 'remembrance', '--allow', GRANTS)

    def inspect(self):
        return self.cli('inspect', '--store', str(self.store), '--run-id', 'remembrance')

    def test_fixture_is_the_seed_store_and_current_engine_reads_it_unchanged(self):
        receipt = json.loads(SEED_RECEIPT.read_text())
        self.assertEqual('5e709ecbabd040387cf1a8b3e9564291ec137562', receipt['built_from_commit'])
        self.assertEqual(receipt['sha256'], __import__('hashlib').sha256(SEED_STORE.read_bytes()).hexdigest(), 'fixture bytes changed')
        info = self.cli('store-info', '--store', str(self.store))
        self.assertEqual('known', info['status'])
        self.assertEqual('primordial-core-1', info['format'])
        self.assertEqual(1, info['user_version'])
        self.assertEqual({}, info['declared'])
        self.assertEqual([], info['migrations'])
        self.assertEqual({'artifacts': 2, 'effects': 1, 'outbox': 0, 'runs': 1, 'steps': 4}, info['rows'])
        self.assertEqual(json.loads(SEED_INSPECT.read_text()), self.inspect(), 'current inspect must equal the seed code\'s own inspect')
        self.assertEqual(lhash(SEED_STORE), self.cli('store-info', '--store', str(self.store))['logical_sha256'], 'store-info must not mutate')

    def test_migrate_is_explicit_backed_up_and_resumes_without_duplicates(self):
        before = lhash(self.store)
        baseline = self.inspect()
        result = self.cli('migrate', '--store', str(self.store), '--to', 'meta-1')
        self.assertEqual('migrated', result['status'])
        self.assertEqual('created', result['backup_status'])
        self.assertEqual(before, result['pre_logical_sha256'])
        self.assertNotEqual(before, result['post_logical_sha256'])
        self.assertTrue(self.backup.is_file())
        self.assertEqual(before, lhash(self.backup), 'backup must hold the prechange store')
        self.assertEqual(1, result['user_version'], 'user_version must not change')
        info = self.cli('store-info', '--store', str(self.store))
        self.assertEqual('known', info['status'])
        self.assertEqual({'schema': '1', 'format': 'primordial-core-1', 'semantics': '0.1.0', 'migrated_by': info['declared']['migrated_by']}, info['declared'])
        self.assertEqual(['meta-1'], [m['name'] for m in info['migrations']])
        self.assertEqual(baseline, self.inspect(), 'migration must not change what inspect reports')
        self.assertEqual('paused', self.resume()['status'])
        finished = self.resume()
        self.assertEqual('complete', finished['status'])
        self.assertEqual(8, finished['completed_steps'])
        self.assertEqual(finished['result'], self.resume()['result'], 'replay must be identical')
        db = sqlite3.connect(str(self.store))
        self.assertEqual([(1,), (1,), (8,)], [db.execute(q).fetchone() for q in ('SELECT count(*) FROM outbox', 'SELECT count(*) FROM effects', 'SELECT count(*) FROM steps')])
        db.close()
        again = self.cli('migrate', '--store', str(self.store), '--to', 'meta-1')
        self.assertEqual('unchanged', again['status'])
        self.assertEqual(1, len(again['migrations']))
        self.assertFalse((self.base / 'remembrance.sqlite.pre-meta-1.bak.1').exists())
        self.assertEqual(lhash(self.backup), before, 'a repeated migrate must not touch the backup')

    def test_interrupted_migration_rolls_back_and_resumes_once(self):
        before = lhash(self.store)
        self.assertEqual('E_MIGRATION_INTERRUPTED', self.code('migrate', '--store', str(self.store), '--to', 'meta-1', '--fault', 'before-commit'))
        self.assertEqual(before, lhash(self.store), 'rollback must leave the store logically identical')
        self.assertNotIn('store_meta', self.cli('store-info', '--store', str(self.store))['tables'])
        self.assertTrue(self.backup.is_file())
        resumed = self.cli('migrate', '--store', str(self.store), '--to', 'meta-1')
        self.assertEqual('migrated', resumed['status'])
        self.assertEqual('reused', resumed['backup_status'])
        self.assertEqual(1, len(resumed['migrations']))
        self.assertEqual(before, resumed['pre_logical_sha256'])
        self.assertEqual('complete', (self.resume(), self.resume())[1]['status'])
        other = self.base / 'other.sqlite'
        shutil.copyfile(SEED_STORE, other)
        self.assertEqual('E_MIGRATION_INTERRUPTED', self.code('migrate', '--store', str(other), '--to', 'meta-1', '--fault', 'after-backup'))
        self.assertEqual(before, lhash(other))
        self.assertTrue((self.base / 'other.sqlite.pre-meta-1.bak').is_file())

    def test_unknown_version_semantics_and_target_reject_without_mutation(self):
        db = sqlite3.connect(str(self.store))
        db.execute('PRAGMA user_version=7')
        db.close()
        before = lhash(self.store)
        file_hash = __import__('hashlib').sha256(self.store.read_bytes()).hexdigest()
        self.assertEqual('E_STORE_SCHEMA', self.code('migrate', '--store', str(self.store), '--to', 'meta-1'))
        self.assertEqual(before, lhash(self.store))
        self.assertEqual(file_hash, __import__('hashlib').sha256(self.store.read_bytes()).hexdigest(), 'rejection must not write the file')
        self.assertFalse(self.backup.exists(), 'no backup may be created for a rejected store')
        self.assertEqual('unknown', self.cli('store-info', '--store', str(self.store))['status'])
        self.assertEqual('E_STORE_SCHEMA', self.code('inspect', '--store', str(self.store), '--run-id', 'remembrance'))
        empty = self.base / 'empty.sqlite'
        empty.write_bytes(b'')
        self.assertEqual('E_STORE_EMPTY', self.code('migrate', '--store', str(empty), '--to', 'meta-1'))
        self.assertEqual(0, empty.stat().st_size)
        fresh = self.base / 'fresh.sqlite'
        shutil.copyfile(SEED_STORE, fresh)
        self.assertEqual('E_MIGRATION_UNKNOWN', self.code('migrate', '--store', str(fresh), '--to', 'meta-2'))
        self.assertEqual(lhash(SEED_STORE), lhash(fresh))
        self.assertEqual('migrated', self.cli('migrate', '--store', str(fresh), '--to', 'meta-1')['status'])
        db = sqlite3.connect(str(fresh))
        db.execute("UPDATE store_meta SET value='alien-semantics-9' WHERE key='semantics'")
        db.commit()
        db.close()
        tampered = lhash(fresh)
        info = self.cli('store-info', '--store', str(fresh))
        self.assertEqual('unknown', info['status'])
        self.assertTrue(info['semantics_conflict'])
        self.assertEqual('E_STORE_SEMANTICS', self.code('migrate', '--store', str(fresh), '--to', 'meta-1'))
        self.assertEqual(tampered, lhash(fresh))
        self.assertEqual('E_HOST_IO', self.code('store-info', '--store', str(self.base / 'absent.sqlite')))

    def test_differing_backup_rejects_before_mutation(self):
        self.backup.write_bytes(b'')
        sqlite3.connect(str(self.backup)).close()
        unrelated = sqlite3.connect(str(self.backup))
        unrelated.execute('CREATE TABLE something (x)')
        unrelated.commit()
        unrelated.close()
        before = lhash(self.store)
        self.assertEqual('E_MIGRATION_BACKUP', self.code('migrate', '--store', str(self.store), '--to', 'meta-1'))
        self.assertEqual(before, lhash(self.store))
        self.assertNotIn('store_meta', self.cli('store-info', '--store', str(self.store))['tables'])

    def test_backup_aliasing_the_store_rejects_before_mutation(self):
        """A backup path that names the store itself (same path, any spelling, or a hard link) is not a backup."""
        before = lhash(self.store)
        file_hash = __import__('hashlib').sha256(self.store.read_bytes()).hexdigest()
        hard_link = self.base / 'remembrance-backup.bak'
        os.link(self.store, hard_link)
        self.assertEqual(self.store.stat().st_ino, hard_link.stat().st_ino)
        for spelling in (str(self.store), 'remembrance.sqlite', str(self.base / '.' / 'remembrance.sqlite'), str(hard_link)):
            with self.subTest(backup=spelling):
                self.assertEqual('E_MIGRATION_BACKUP', self.code('migrate', '--store', str(self.store), '--to', 'meta-1', '--backup', spelling))
                self.assertEqual(file_hash, __import__('hashlib').sha256(self.store.read_bytes()).hexdigest(), 'rejection must not write the store')
                self.assertEqual(before, lhash(hard_link))
                self.assertNotIn('store_meta', self.cli('store-info', '--store', str(self.store))['tables'])
                self.assertFalse(self.backup.exists(), 'no default backup may be created when the explicit backup is refused')
        with self.assertRaises(Diagnostic) as caught:
            migrate(self.store, 'meta-1', backup=hard_link)
        self.assertEqual('E_MIGRATION_BACKUP', caught.exception.code)
        self.assertEqual(file_hash, __import__('hashlib').sha256(self.store.read_bytes()).hexdigest())
        separate = self.base / 'separate.bak'
        result = self.cli('migrate', '--store', str(self.store), '--to', 'meta-1', '--backup', str(separate))
        self.assertEqual(('migrated', 'created'), (result['status'], result['backup_status']))
        self.assertEqual(before, lhash(separate), 'a real backup holds the prechange store')
        self.assertNotEqual(self.store.stat().st_ino, separate.stat().st_ino)
        self.assertIn('store_meta', self.cli('store-info', '--store', str(hard_link))['tables'], 'the hard link is the store, not a backup')

    def test_sidecar_backup_names_reject_before_mutation(self):
        """SQLite owns <store>-journal, -wal and -shm and deletes or rewrites them during the migration's own
        transaction, so a backup there vanishes while the receipt names it (fgates_revalidation_r1 D5)."""
        before = lhash(self.store)
        file_hash = __import__('hashlib').sha256(self.store.read_bytes()).hexdigest()
        for suffix in ('-journal', '-wal', '-shm'):
            for spelling in (str(self.store) + suffix, 'remembrance.sqlite' + suffix, str(self.base / '.' / ('remembrance.sqlite' + suffix))):
                with self.subTest(backup=spelling):
                    self.assertEqual('E_MIGRATION_BACKUP', self.code('migrate', '--store', str(self.store), '--to', 'meta-1', '--backup', spelling))
                    self.assertEqual(file_hash, __import__('hashlib').sha256(self.store.read_bytes()).hexdigest(), 'rejection must not write the store')
                    self.assertFalse(Path(str(self.store) + suffix).exists(), 'no sidecar may be created')
                    self.assertFalse(self.backup.exists(), 'no default backup may be created when the explicit backup is refused')
                    self.assertNotIn('store_meta', self.cli('store-info', '--store', str(self.store))['tables'])
        with self.assertRaises(Diagnostic) as caught:
            migrate(self.store, 'meta-1', backup=str(self.store) + '-wal')
        self.assertEqual('E_MIGRATION_BACKUP', caught.exception.code)
        self.assertEqual(before, lhash(self.store))
        neighbour = self.base / 'remembrance.sqlite-backup'
        result = self.cli('migrate', '--store', str(self.store), '--to', 'meta-1', '--backup', str(neighbour))
        self.assertEqual(('migrated', 'created'), (result['status'], result['backup_status']), 'a sibling that is not a sidecar is a real backup')
        self.assertTrue(neighbour.is_file(), 'the recorded backup exists after commit')
        self.assertEqual(result['backup_sha256'], __import__('hashlib').sha256(neighbour.read_bytes()).hexdigest())
        self.assertEqual(before, lhash(neighbour))

    def test_folded_sidecar_names_reject_and_a_vanishing_backup_rolls_back(self):
        """durable_policy_scrutiny_r1 N1: the default APFS volume resolves S.SQLITE-journal, s.sqlite-WAL or an NFD
        spelling of the store's name to the very file SQLite writes and deletes. Such names are refused by normalized
        comparison on any filesystem, and a backup that still vanishes inside the transaction rolls the migration back."""
        seed_bytes = hashlib.sha256(self.store.read_bytes()).hexdigest()
        before = lhash(self.store)
        spellings = ('REMEMBRANCE.SQLITE-journal', 'remembrance.sqlite-JOURNAL', 'Remembrance.sqlite-Journal', 'REMEMBRANCE.SQLITE-wal',
                     'remembrance.sqlite-WAL', 'remembrance.SQLITE-shm', 'remembrance.sqlite-SHM',
                     str(self.base).upper() + '/remembrance.sqlite-journal')
        for spelling in spellings:
            with self.subTest(backup=spelling):
                self.assertEqual('E_MIGRATION_BACKUP', self.code('migrate', '--store', str(self.store), '--to', 'meta-1', '--backup', spelling))
                self.assertEqual(seed_bytes, hashlib.sha256(self.store.read_bytes()).hexdigest(), 'rejection must not write the store')
                self.assertEqual(['remembrance.sqlite'], sorted(os.listdir(self.base)), 'no backup, sidecar or default backup may appear')
        # Unicode normalization: an NFC store name against NFD backup spellings and the reverse.
        nfc, nfd = 'caf\u00e9.sqlite', 'cafe\u0301.sqlite'
        for store_name, backup_name in ((nfc, nfd), (nfd, nfc)):
            store = self.base / store_name
            shutil.copyfile(SEED_STORE, store)
            for suffix in ('-journal', '-wal', '-shm'):
                with self.subTest(store=store_name.encode('unicode_escape').decode(), backup=(backup_name + suffix).encode('unicode_escape').decode()):
                    self.assertEqual('E_MIGRATION_BACKUP', self.code('migrate', '--store', str(store), '--to', 'meta-1', '--backup', str(self.base / (backup_name + suffix))))
                    self.assertEqual(seed_bytes, hashlib.sha256(store.read_bytes()).hexdigest())
                    self.assertFalse((self.base / (backup_name + suffix)).exists())
                    self.assertFalse((self.base / (store_name + suffix)).exists())
            store.unlink()
        # Second line of defence, reached only by bypassing the name check: SQLite reuses <store>-journal during the
        # transaction, the pre-commit verification finds the backup gone or changed, and the migration rolls back.
        with mock.patch.object(migration_module, 'is_sidecar', lambda store, backup: False):
            with self.assertRaises(Diagnostic) as caught:
                migrate(self.store, 'meta-1', backup=str(self.store) + '-journal')
        self.assertEqual('E_MIGRATION_BACKUP', caught.exception.code)
        self.assertIn('rolled back', caught.exception.as_dict()['message'])
        self.assertEqual(seed_bytes, hashlib.sha256(self.store.read_bytes()).hexdigest(), 'the rollback leaves the seed bytes')
        self.assertEqual(before, lhash(self.store))
        self.assertNotIn('store_meta', store_info(self.store)['tables'])
        self.assertEqual(['remembrance.sqlite'], sorted(os.listdir(self.base)), 'the journal is gone and no backup remains')
        self.assertEqual('migrated', self.cli('migrate', '--store', str(self.store), '--to', 'meta-1')['status'], 'the store migrates normally afterwards')
        self.assertTrue(self.backup.is_file())

    def test_store_info_describes_non_text_declarations(self):
        """durable_policy_scrutiny_r1 N2: a BLOB in store_meta or store_migrations is described as hex, not a traceback."""
        self.assertEqual('migrated', self.cli('migrate', '--store', str(self.store), '--to', 'meta-1')['status'])
        recorded = self.cli('store-info', '--store', str(self.store))['migrations'][0]['backup_sha256']
        db = sqlite3.connect(str(self.store))
        db.execute("UPDATE store_meta SET value=CAST(value AS BLOB) WHERE key='semantics'")
        db.execute("UPDATE store_migrations SET backup_sha256=CAST(backup_sha256 AS BLOB)")
        db.commit()
        db.close()
        file_hash = hashlib.sha256(self.store.read_bytes()).hexdigest()
        env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
        env['PYTHONPATH'] = str(LANGUAGE)
        process = subprocess.run([sys.executable, '-m', 'primordial', 'store-info', '--store', str(self.store), '--json'], cwd=self.base,
                                 env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual((0, ''), (process.returncode, process.stderr), process.stdout + process.stderr)
        info = json.loads(process.stdout)
        self.assertEqual(('unknown', True), (info['status'], info.get('semantics_conflict')))
        self.assertEqual({'blob_hex': b'0.1.0'.hex()}, info['declared']['semantics'])
        self.assertEqual({'blob_hex': recorded.encode().hex()}, info['migrations'][0]['backup_sha256'])
        self.assertEqual(file_hash, hashlib.sha256(self.store.read_bytes()).hexdigest(), 'store-info must not mutate')
        self.assertEqual('E_STORE_SEMANTICS', self.code('migrate', '--store', str(self.store), '--to', 'meta-1'))
        self.assertEqual('E_STORE_SEMANTICS', self.code('inspect', '--store', str(self.store), '--run-id', 'remembrance'), 'the engine still refuses a non-text declaration')
        self.assertEqual(file_hash, hashlib.sha256(self.store.read_bytes()).hexdigest())

    def test_store_info_describes_undecodable_text(self):
        """durable_policy_revalidation_r1 N5: a TEXT cell whose bytes are not UTF-8, in a store_meta value, a
        store_meta key or a store_migrations column, is described as hex rather than refused with E_HOST_IO;
        the engine and migrate judge the declaration as a semantics mismatch."""
        self.assertEqual('migrated', self.cli('migrate', '--store', str(self.store), '--to', 'meta-1')['status'])
        db = sqlite3.connect(str(self.store))
        db.execute("UPDATE store_meta SET value=CAST(X'ff00fe' AS TEXT) WHERE key='semantics'")
        db.execute("UPDATE store_meta SET key=CAST(X'ff' AS TEXT) WHERE key='migrated_by'")
        db.execute("UPDATE store_migrations SET backup=CAST(X'fe' AS TEXT)")
        db.commit()
        self.assertEqual(('text', 'text'), tuple(row[0] for row in db.execute("SELECT typeof(value) FROM store_meta WHERE key='semantics' UNION ALL SELECT typeof(backup) FROM store_migrations")))
        db.close()
        file_hash = hashlib.sha256(self.store.read_bytes()).hexdigest()
        env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
        env['PYTHONPATH'] = str(LANGUAGE)
        process = subprocess.run([sys.executable, '-m', 'primordial', 'store-info', '--store', str(self.store), '--json'], cwd=self.base,
                                 env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual((0, ''), (process.returncode, process.stderr), process.stdout + process.stderr)
        info = json.loads(process.stdout)
        self.assertEqual(('unknown', True), (info['status'], info.get('semantics_conflict')))
        self.assertEqual({'invalid_utf8_hex': 'ff00fe'}, info['declared']['semantics'])
        self.assertIn("b'\\xff'", info['declared'], 'an undecodable key is shown as its repr')
        self.assertEqual({'invalid_utf8_hex': 'fe'}, info['migrations'][0]['backup'])
        self.assertEqual(file_hash, hashlib.sha256(self.store.read_bytes()).hexdigest(), 'store-info must not mutate')
        self.assertEqual('E_STORE_SEMANTICS', self.code('migrate', '--store', str(self.store), '--to', 'meta-1'))
        self.assertEqual('E_STORE_SEMANTICS', self.code('inspect', '--store', str(self.store), '--run-id', 'remembrance'))
        self.assertEqual(file_hash, hashlib.sha256(self.store.read_bytes()).hexdigest())

    def test_codex_sql_dump_fixture_migrates_and_resumes(self):
        dump = self.base / 'dump.sqlite'
        db = sqlite3.connect(str(dump))
        db.executescript((FIXTURES / 'legacy-5e709ec.sql').read_text())
        db.execute('PRAGMA user_version=1')
        db.commit()
        db.close()
        self.assertEqual('primordial-core-1', self.cli('store-info', '--store', str(dump))['format'])
        self.assertEqual('migrated', self.cli('migrate', '--store', str(dump), '--to', 'meta-1')['status'])
        result = self.cli('run', str(FIXTURES / 'legacy-5e709ec.prm'), '--store', str(dump), '--run-id', 'legacy', '--allow', 'store.read,store.write,outbox.write')
        self.assertIn(result['status'], {'paused', 'complete'})

    def test_general_store_migrates_and_both_engines_replay(self):
        if shutil.which('cargo') is None:
            raise RuntimeError('Native replay of a migrated store requires Cargo; absence is not a skip')
        apps = LANGUAGE / 'apps'
        store = self.base / 'inventory.sqlite'
        lock = self.base / 'inventory.lock'
        self.assertEqual('created', self.cli('lock', str(apps / 'inventory.prm'), '--output', str(lock))['status'])
        args = ['run', str(apps / 'inventory.prm'), '--input-file', str(apps / 'fixtures' / 'inventory-add.json'), '--store', str(store),
                '--run-id', 'add-1', '--capabilities', str(apps / 'fixtures' / 'capabilities.json')]
        self.assertEqual('paused', self.cli(*args, '--lock', str(lock))['status'], 'the new identity is minted under a verified lock')
        before = lhash(store)
        info = self.cli('store-info', '--store', str(store))
        self.assertEqual('primordial-general-2', info['format'])
        result = self.cli('migrate', '--store', str(store), '--to', 'meta-1')
        self.assertEqual('migrated', result['status'])
        self.assertEqual(2, result['user_version'])
        self.assertEqual(before, lhash(self.base / 'inventory.sqlite.pre-meta-1.bak'))
        reference = self.cli(*args)
        self.assertEqual(12, reference['result']['values'][0]['fields']['stock'])
        binary = self.base / 'inventory-native'
        compiled = self.cli('compile', str(apps / 'inventory.prm'), '--output', str(binary))
        self.assertEqual('compiled', compiled['status'])
        native = subprocess.run([str(binary), '--input-file', str(apps / 'fixtures' / 'inventory-add.json'), '--store', str(store), '--run-id', 'add-1',
                                 '--capabilities', str(apps / 'fixtures' / 'capabilities.json'), '--json'],
                                capture_output=True, text=True, timeout=120, env={**os.environ, 'PATH': '/nonexistent'})
        self.assertEqual(0, native.returncode, native.stdout + native.stderr)
        self.assertEqual(reference['result'], json.loads(native.stdout)['result'], 'native must replay the migrated store identically')
        db = sqlite3.connect(str(store))
        self.assertEqual([('12', 1)], db.execute('SELECT value, version FROM g_state').fetchall())
        self.assertEqual(['meta-1'], [r[0] for r in db.execute('SELECT name FROM store_migrations')])
        db.close()

    def test_api_rejects_unknown_fault_and_reports_unchanged_idempotently(self):
        with self.assertRaises(Diagnostic) as caught:
            migrate(self.store, 'meta-1', fault='sideways')
        self.assertEqual('E_ARGUMENT', caught.exception.code)
        first = migrate(self.store, 'meta-1')
        second = migrate(self.store, 'meta-1')
        self.assertEqual(('migrated', 'unchanged'), (first['status'], second['status']))
        self.assertEqual(first['migrations'], second['migrations'])
        self.assertEqual(store_info(self.store)['logical_sha256'], first['post_logical_sha256'])


if __name__ == '__main__':
    unittest.main()
