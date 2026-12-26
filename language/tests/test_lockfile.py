# SPDX-License-Identifier: AGPL-3.0-or-later
"""Module lockfile: creation, reuse, and rejection of edited, missing, colliding and escaping dependencies before any effect."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))
from primordial.frontend import Diagnostic, MAX_SOURCE_BYTES
from primordial.lockfile import build_lock, read_lock, verify_lock, locked_load, write_lock, canonical, SCHEMA
from primordial.general import load

MAIN = 'module main; import util; task main(x: I64) -> I64 effects[] { return util::twice(x); }'
UTIL = 'module util; import data; fn twice(x: I64) -> I64 { return x + x + data::zero(); }'
DATA = 'module data; fn zero() -> I64 { return 0; }'


def write_package(root):
    root.mkdir(parents=True, exist_ok=True)
    (root / 'main.prm').write_text(MAIN)
    (root / 'util.prm').write_text(UTIL)
    (root / 'data.prm').write_text(DATA)


class LockfileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='primordial-lock-')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / 'pkg'
        write_package(self.root)
        self.lock = self.root / 'primordial.lock'

    def cli(self, *args, expect=0, cwd=None):
        env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
        env['PYTHONPATH'] = str(LANGUAGE)
        process = subprocess.run([sys.executable, '-m', 'primordial', *args, '--json'], cwd=cwd or self.root, env=env,
                                 capture_output=True, text=True, timeout=120)
        self.assertEqual(expect, process.returncode, process.stdout + process.stderr)
        return json.loads(process.stdout)

    def code(self, *args):
        return self.cli(*args, expect=1)['diagnostic']['code']

    def run_args(self, store='run.sqlite'):
        return ['run', 'main.prm', '--lock', 'primordial.lock', '--inputs', '{"x": 21}', '--store', store, '--run-id', 'r1']

    def test_create_reuse_and_locked_execution(self):
        created = self.cli('lock', 'main.prm')
        self.assertEqual('created', created['status'])
        self.assertEqual(['data', 'main', 'util'], created['modules'])
        self.assertEqual(['data', 'main', 'util'], created['added'])
        document = json.loads(self.lock.read_text())
        self.assertEqual(SCHEMA, document['schema'])
        self.assertEqual('main', document['entry'])
        self.assertEqual('main.prm', document['entry_path'])
        for name, text in (('main', MAIN), ('util', UTIL), ('data', DATA)):
            entry = document['modules'][name]
            self.assertEqual(name + '.prm', entry['path'])
            self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), entry['sha256'])
            self.assertEqual(len(text.encode()), entry['bytes'])
        self.assertEqual(['data'], document['modules']['util']['imports'])
        self.assertFalse(any(v['path'].startswith('/') for v in document['modules'].values()))
        self.assertEqual(self.lock.read_text(), canonical(document) + '\n', 'lockfile must be canonical JSON')
        checked = self.cli('check', 'main.prm')
        self.assertEqual(checked['closure_hash'], document['closure_hash'])
        self.assertEqual('unchanged', self.cli('lock', 'main.prm')['status'])
        self.assertEqual(checked['closure_hash'], self.cli('check', 'main.prm', '--lock', 'primordial.lock')['closure_hash'])
        self.assertEqual(42, self.cli('run', 'main.prm', '--lock', 'primordial.lock', '--inputs', '{"x": 21}')['value'])
        durable = self.cli(*self.run_args())
        self.assertIn(durable['status'], {'complete', 'paused'})
        self.assertTrue((self.root / 'run.sqlite').exists())

    def test_locations_do_not_change_the_lock(self):
        elsewhere = self.base / 'deeper' / 'copy of pkg'
        write_package(elsewhere)
        first = build_lock(self.root / 'main.prm')
        second = build_lock(elsewhere / 'main.prm')
        self.assertEqual(canonical(first), canonical(second))
        self.assertEqual(first['lock_hash'], second['lock_hash'])

    def test_edited_dependency_rejects_before_any_effect(self):
        self.cli('lock', 'main.prm')
        (self.root / 'data.prm').write_text('module data; fn zero() -> I64 { return 1; }')
        self.assertEqual('E_LOCK_MISMATCH', self.code(*self.run_args('edited.sqlite')))
        self.assertFalse((self.root / 'edited.sqlite').exists(), 'no store may be created when the lock fails')
        self.assertEqual('E_LOCK_MISMATCH', self.code('check', 'main.prm', '--lock', 'primordial.lock'))
        self.assertEqual('E_LOCK_MISMATCH', self.code('compile', 'main.prm', '--lock', 'primordial.lock', '--output', 'never-built'))
        self.assertFalse((self.root / 'never-built').exists())
        self.assertEqual('E_LOCK_EXISTS', self.code('lock', 'main.prm'))
        updated = self.cli('lock', 'main.prm', '--update')
        self.assertEqual('updated', updated['status'])
        self.assertEqual(['data'], updated['changed'])
        self.assertEqual([], updated['added'])
        self.assertEqual(43, self.cli('run', 'main.prm', '--lock', 'primordial.lock', '--inputs', '{"x": 21}')['value'])

    def test_missing_dependency_rejects_before_any_effect(self):
        self.cli('lock', 'main.prm')
        (self.root / 'data.prm').unlink()
        self.assertEqual('E_LOCK_MISSING', self.code(*self.run_args('missing.sqlite')))
        self.assertFalse((self.root / 'missing.sqlite').exists())
        with self.assertRaises(Diagnostic) as caught:
            verify_lock(self.lock, self.root / 'main.prm')
        self.assertEqual('E_LOCK_MISSING', caught.exception.code)

    def test_symlink_escape_rejects_even_with_identical_bytes(self):
        self.cli('lock', 'main.prm')
        outside = self.base / 'outside.prm'
        outside.write_text(DATA)
        (self.root / 'data.prm').unlink()
        (self.root / 'data.prm').symlink_to(outside)
        self.assertEqual('E_LOCK_ESCAPE', self.code(*self.run_args('escape.sqlite')))
        self.assertFalse((self.root / 'escape.sqlite').exists())

    def test_symlink_loop_rejects_as_missing_without_traceback(self):
        """A module path that is a symlink loop is a missing module on every supported Python, never a traceback."""
        self.cli('lock', 'main.prm')
        (self.root / 'data.prm').unlink()
        (self.root / 'data.prm').symlink_to('data.prm')
        self.assertTrue((self.root / 'data.prm').is_symlink())
        for args, code in ((self.run_args('loop.sqlite'), 'E_LOCK_MISSING'),
                           (['check', 'main.prm', '--lock', 'primordial.lock'], 'E_LOCK_MISSING'),
                           (['compile', 'main.prm', '--lock', 'primordial.lock', '--output', 'never-built'], 'E_LOCK_MISSING'),
                           (['check', 'main.prm'], 'E_IMPORT'),
                           (['lock', 'main.prm', '--output', 'second.lock'], 'E_IMPORT')):
            with self.subTest(args=args):
                env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
                env['PYTHONPATH'] = str(LANGUAGE)
                process = subprocess.run([sys.executable, '-m', 'primordial', *args, '--json'], cwd=self.root, env=env,
                                         capture_output=True, text=True, timeout=120)
                self.assertEqual(1, process.returncode)
                self.assertEqual('', process.stderr, 'a symlink loop must not surface as a Python traceback')
                self.assertEqual(code, json.loads(process.stdout)['diagnostic']['code'])
        self.assertFalse((self.root / 'loop.sqlite').exists())
        self.assertFalse((self.root / 'never-built').exists())
        self.assertFalse((self.root / 'second.lock').exists())
        self.assertEqual([], [p.name for p in self.root.iterdir() if p.name.startswith('.primordial-lock-')])
        with self.assertRaises(Diagnostic) as caught:
            verify_lock(self.lock, self.root / 'main.prm')
        self.assertEqual('E_LOCK_MISSING', caught.exception.code)
        with self.assertRaises(Diagnostic) as caught:
            load(self.root / 'main.prm')
        self.assertEqual('E_IMPORT', caught.exception.code)
        with self.assertRaises(Diagnostic) as caught:
            load(self.root / 'data.prm')
        self.assertEqual('E_IMPORT', caught.exception.code, 'an entry path that is itself a loop is refused the same way')
        with self.assertRaises(Diagnostic) as caught:
            build_lock(self.root / 'data.prm')
        self.assertIn(caught.exception.code, {'E_IMPORT', 'E_LOCK_ENTRY'})

    def tampered(self, mutate):
        document = build_lock(self.root / 'main.prm')
        mutate(document)
        body = {k: v for k, v in document.items() if k != 'lock_hash'}
        document['lock_hash'] = hashlib.sha256(canonical(body).encode()).hexdigest()
        self.lock.write_text(canonical(document) + '\n')

    def test_tampered_lock_paths_reject(self):
        self.tampered(lambda d: d['modules']['data'].__setitem__('path', '../outside.prm'))
        self.assertEqual('E_LOCK_ESCAPE', self.code('check', 'main.prm', '--lock', 'primordial.lock'))
        self.tampered(lambda d: d['modules']['data'].__setitem__('path', 'util.prm'))
        self.assertEqual('E_LOCK_INVALID', self.code('check', 'main.prm', '--lock', 'primordial.lock'))

        def collide(d):
            d['modules']['other'] = dict(d['modules']['data'])
            d['modules']['other']['path'] = 'other.prm'
        self.tampered(collide)
        (self.root / 'other.prm').hardlink_to(self.root / 'data.prm') if hasattr(Path, 'hardlink_to') else os.link(self.root / 'data.prm', self.root / 'other.prm')
        self.assertEqual('E_LOCK_COLLISION', self.code('check', 'main.prm', '--lock', 'primordial.lock'))

    def test_tampered_hash_schema_and_entry_reject(self):
        self.cli('lock', 'main.prm')
        document = json.loads(self.lock.read_text())
        document['modules']['data']['sha256'] = '0' * 64
        self.lock.write_text(json.dumps(document))
        self.assertEqual('E_LOCK_INVALID', self.code('check', 'main.prm', '--lock', 'primordial.lock'))
        self.tampered(lambda d: d.__setitem__('schema', 'primordial-lock-0'))
        self.assertEqual('E_LOCK_SCHEMA', self.code('check', 'main.prm', '--lock', 'primordial.lock'))
        self.lock.write_text('{not json')
        self.assertEqual('E_LOCK_INVALID', self.code('check', 'main.prm', '--lock', 'primordial.lock'))
        self.lock.unlink()
        self.cli('lock', 'main.prm')
        (self.root / 'other-entry.prm').write_text('module other_entry; task main() -> I64 effects[] { return 1; }')
        self.assertEqual('E_LOCK_ENTRY', self.code('check', 'other-entry.prm', '--lock', 'primordial.lock'))
        self.assertEqual('E_LOCK_MISSING', self.code('check', 'main.prm', '--lock', 'absent.lock'))

    def test_bytes_outside_the_source_limit_reject_without_traceback(self):
        """A lock entry whose `bytes` cannot describe a loadable module (negative, or above the 1 MiB source limit) is
        malformed before any file is read; 2**70 and 2**62 used to escape verify_lock as OverflowError / MemoryError
        (simplicity_revalidation_r1 N3). An in-range wrong size is still a content mismatch."""
        for value in (2 ** 70, 2 ** 62, MAX_SOURCE_BYTES + 1, -1):
            self.tampered(lambda d: d['modules']['data'].__setitem__('bytes', value))
            self.assertEqual('E_LOCK_INVALID', self.code('check', 'main.prm', '--lock', 'primordial.lock'), value)
            with self.assertRaises(Diagnostic) as caught:
                read_lock(self.lock)
            self.assertEqual('E_LOCK_INVALID', caught.exception.code, value)
            self.assertFalse((self.root / 'run.sqlite').exists())
        self.tampered(lambda d: d['modules']['data'].__setitem__('bytes', MAX_SOURCE_BYTES))
        self.assertEqual('E_LOCK_MISMATCH', self.code('check', 'main.prm', '--lock', 'primordial.lock'))

    def test_legacy_workflow_cannot_be_locked(self):
        legacy = self.root / 'legacy.prm'
        shutil.copyfile(LANGUAGE / 'examples' / 'remembrance.prm', legacy)
        self.assertEqual('E_ARGUMENT', self.code('lock', 'legacy.prm'))
        self.assertEqual('E_ARGUMENT', self.code('check', 'legacy.prm', '--lock', 'primordial.lock'))

    def test_write_lock_refuses_symlink_and_missing_parent(self):
        document = build_lock(self.root / 'main.prm')
        with self.assertRaises(Diagnostic) as caught:
            write_lock(document, self.root / 'nowhere' / 'primordial.lock')
        self.assertEqual('E_HOST_IO', caught.exception.code)
        target = self.base / 'target.lock'
        link = self.root / 'link.lock'
        link.symlink_to(target)
        with self.assertRaises(Diagnostic) as caught:
            write_lock(document, link)
        self.assertEqual('E_HOST_IO', caught.exception.code)
        program = locked_load(self.root / 'main.prm', self.lock) if self.lock.exists() else None
        self.assertIsNone(program)
        result = write_lock(document, self.lock)
        self.assertEqual('created', result['status'])
        self.assertEqual(read_lock(self.lock)['closure_hash'], locked_load(self.root / 'main.prm', self.lock).closure_hash)


if __name__ == '__main__':
    unittest.main()
