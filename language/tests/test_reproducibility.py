"""Two clean roots must yield byte-identical artifacts; tampering and missing dependencies must reject."""
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))
from primordial.frontend import Diagnostic
from primordial.packaging import normalize_sdist, tar_content, compare_receipts, DEFAULT_EPOCH


def copy_language(destination):
    shutil.copytree(LANGUAGE, destination, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'target', 'out', '*.sqlite*', 'validation', 'reports', 'live-trials'))


class ReproducibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if shutil.which('cargo') is None:
            raise RuntimeError('Reproducible native builds require Cargo; absence is not a skip')
        cls.temp = tempfile.TemporaryDirectory(prefix='primordial-repro-')
        base = Path(cls.temp.name)
        cls.roots = {}
        for name in ('alpha-root', 'beta-root'):
            root = base / name
            root.mkdir()
            copy_language(root / 'language')
            cls.roots[name] = root

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def cli(self, root, *args, env=None, expect=0, timeout=900):
        environment = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
        environment['PYTHONPATH'] = str(root / 'language')
        environment.update(env or {})
        process = subprocess.run([sys.executable, '-m', 'primordial', *args], cwd=root, env=environment,
                                 capture_output=True, text=True, timeout=timeout)
        self.assertEqual(expect, process.returncode, process.stdout + process.stderr)
        return json.loads(process.stdout)

    def test_two_clean_roots_build_identical_package_artifacts(self):
        receipts = {}
        for name, root in self.roots.items():
            result = self.cli(root, 'package', '--source', 'language', '--output', 'dist', '--json')
            self.assertEqual('built', result['status'])
            receipts[name] = root / 'dist' / 'build-receipt.json'
            receipt = json.loads(receipts[name].read_text())
            self.assertEqual(DEFAULT_EPOCH, receipt['epoch'])
            wheel = [n for n in receipt['artifacts'] if n.endswith('.whl')]
            sdist = [n for n in receipt['artifacts'] if n.endswith('.tar.gz')]
            self.assertEqual(1, len(wheel))
            self.assertEqual(1, len(sdist))
            normalized = root / 'dist' / sdist[0]
            raw = root / 'dist' / 'raw' / sdist[0]
            self.assertEqual(tar_content(raw), tar_content(normalized), 'normalization must not change content')
            with tarfile.open(normalized) as archive:
                members = archive.getmembers()
            self.assertTrue(all(m.mtime == DEFAULT_EPOCH and m.uid == 0 and m.gid == 0 and m.uname == '' and m.gname == '' for m in members))
            self.assertEqual([m.name for m in members], sorted(m.name for m in members))
            self.assertEqual(b'\0\0\0\0', normalized.read_bytes()[4:8], 'gzip header mtime must be zero')
        a, b = (json.loads(p.read_text()) for p in receipts.values())
        self.assertEqual(a['inputs_sha256'], b['inputs_sha256'])
        self.assertEqual({k: v['sha256'] for k, v in a['artifacts'].items()}, {k: v['sha256'] for k, v in b['artifacts'].items()})
        report = compare_receipts(*receipts.values())
        self.assertTrue(report['identical'], report)
        self.assertEqual([], report['input_differences'])
        cli_report = self.cli(self.roots['alpha-root'], 'package-compare', str(receipts['alpha-root']), str(receipts['beta-root']), '--json')
        self.assertEqual('identical', cli_report['status'])
        self.cli(self.roots['alpha-root'], 'package', '--source', 'language', '--output', 'dist', '--json', expect=1)

    def test_edited_input_changes_artifacts_and_is_named(self):
        root = self.roots['beta-root']
        tampered = root / 'tampered'
        copy_language(tampered / 'language')
        notice = tampered / 'language' / 'NOTICE'
        notice.write_text(notice.read_text() + '\nEdited after the fact.\n')
        clean = self.cli(root, 'package', '--source', 'language', '--output', 'dist-clean', '--json')
        edited = self.cli(root, 'package', '--source', str(tampered / 'language'), '--output', 'dist-edited', '--json')
        wheel = [n for n in clean['artifacts'] if n.endswith('.whl')][0]
        self.assertNotEqual(clean['artifacts'][wheel]['sha256'], edited['artifacts'][wheel]['sha256'])
        report = compare_receipts(root / 'dist-clean' / 'build-receipt.json', root / 'dist-edited' / 'build-receipt.json')
        self.assertFalse(report['identical'])
        self.assertEqual(['NOTICE'], report['input_differences'])

    def test_two_clean_roots_compile_identical_native_binaries(self):
        hashes = {}
        outputs = {}
        for name, root in self.roots.items():
            target = root / 'cargo-target'
            self.assertFalse(target.exists(), 'each root must start with its own clean target directory')
            result = self.cli(root, 'compile', 'language/apps/indexer.prm', '--output', 'indexer', '--json',
                              env={'PRIMORDIAL_CARGO_TARGET_DIR': str(target)})
            self.assertEqual('compiled', result['status'])
            self.assertIn('/primordial-build/native_src', result['path_remap'].values())
            self.assertIn('/primordial-build/registry', result['path_remap'].values())
            binary = (root / 'indexer').read_bytes()
            self.assertEqual(result['binary_sha256'], __import__('hashlib').sha256(binary).hexdigest())
            self.assertNotIn(str(root).encode(), binary, 'the build root must not be embedded in the executable')
            self.assertNotIn(str(Path.home() / '.cargo' / 'registry').encode(), binary, 'registry paths must be remapped')
            hashes[name] = result['binary_sha256']
            run = subprocess.run([str(root / 'indexer'), '--input-file', str(root / 'language/apps/fixtures/index.json'), '--fuel', '5000000', '--json'],
                                 capture_output=True, text=True, timeout=60, env={**os.environ, 'PATH': '/nonexistent'})
            self.assertEqual(0, run.returncode, run.stderr)
            outputs[name] = json.loads(run.stdout)
        self.assertEqual(len(set(hashes.values())), 1, hashes)
        self.assertEqual(outputs['alpha-root'], outputs['beta-root'])
        self.cli(self.roots['alpha-root'], 'compile', 'language/apps/indexer.prm', '--output', 'indexer', '--json', expect=1,
                 env={'PRIMORDIAL_CARGO_TARGET_DIR': str(self.roots['alpha-root'] / 'cargo-target')})

    def test_tampered_lock_and_missing_registry_reject_without_output(self):
        root = self.roots['alpha-root']
        tampered = root / 'tampered-lock'
        copy_language(tampered / 'language')
        lock = tampered / 'language' / 'primordial' / 'native_src' / 'Cargo.lock'
        text = lock.read_text()
        checksum_line = next(line for line in text.splitlines() if line.startswith('checksum = "'))
        digest = checksum_line.split('"')[1]
        flipped = ('0' if digest[0] != '0' else '1') + digest[1:]
        lock.write_text(text.replace(checksum_line, checksum_line.replace(digest, flipped), 1))
        error = self.cli(tampered, 'compile', 'language/apps/indexer.prm', '--output', 'tampered-indexer', '--json', expect=1,
                         env={'PRIMORDIAL_CARGO_TARGET_DIR': str(tampered / 'cargo-target')})
        self.assertEqual('E_NATIVE_BUILD', error['diagnostic']['code'], error)
        self.assertIn('checksum', error['diagnostic']['message'].lower())
        self.assertFalse((tampered / 'tampered-indexer').exists(), 'no partial executable may remain')
        empty_home = root / 'empty-cargo-home'
        empty_home.mkdir()
        error = self.cli(root, 'compile', 'language/apps/indexer.prm', '--output', 'offline-indexer', '--json', expect=1,
                         env={'PRIMORDIAL_CARGO_TARGET_DIR': str(root / 'cargo-target-offline'), 'CARGO_HOME': str(empty_home)})
        self.assertEqual('E_NATIVE_BUILD', error['diagnostic']['code'], error)
        self.assertFalse((root / 'offline-indexer').exists())

    def test_normalization_rejects_unsafe_members(self):
        base = Path(self.temp.name) / 'unsafe'
        base.mkdir()
        link_archive = base / 'link.tar.gz'
        with tarfile.open(link_archive, 'w:gz') as archive:
            info = tarfile.TarInfo('pkg/evil')
            info.type = tarfile.SYMTYPE
            info.linkname = '/etc/passwd'
            archive.addfile(info)
        with self.assertRaises(Diagnostic) as caught:
            normalize_sdist(link_archive, base / 'link-normalized.tar.gz', DEFAULT_EPOCH)
        self.assertEqual('E_PACKAGE_MEMBER', caught.exception.code)
        escape_archive = base / 'escape.tar.gz'
        with tarfile.open(escape_archive, 'w:gz') as archive:
            info = tarfile.TarInfo('pkg/../outside')
            data = b'x'
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
        with self.assertRaises(Diagnostic) as caught:
            normalize_sdist(escape_archive, base / 'escape-normalized.tar.gz', DEFAULT_EPOCH)
        self.assertEqual('E_PACKAGE_MEMBER', caught.exception.code)
        good = base / 'good.tar.gz'
        with tarfile.open(good, 'w:gz') as archive:
            info = tarfile.TarInfo('pkg/file.txt')
            info.size = 5
            info.mtime = 1234567890
            info.uid = 501
            archive.addfile(info, io.BytesIO(b'hello'))
        first = normalize_sdist(good, base / 'good-1.tar.gz', DEFAULT_EPOCH)
        second = normalize_sdist(good, base / 'good-2.tar.gz', DEFAULT_EPOCH)
        self.assertEqual(first, second)
        self.assertEqual((base / 'good-1.tar.gz').read_bytes(), (base / 'good-2.tar.gz').read_bytes())
        with self.assertRaises(Diagnostic):
            normalize_sdist(good, base / 'good-1.tar.gz', DEFAULT_EPOCH)


if __name__ == '__main__':
    unittest.main()
