"""Fresh isolated installation: build, inspect, install into a new venv, run from an unrelated cwd."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))
from primordial import VERSION
from primordial.general import load, evaluate
from primordial.general_runtime import runtime_intrinsics
from primordial.notices import parse_license_expression, select_terms

STAGED = ['pyproject.toml', 'MANIFEST.in', 'README.md', 'LICENSE', 'NOTICE', 'SPEC.md', 'SPEC-v1.md', 'primordial', 'apps', 'examples']
FORBIDDEN_MEMBERS = ('.sqlite', '/out/', '/validation/', '/reports/', '/live-trials/', 'GPD/', '__pycache__', '/target/')
# One hook per process: build_wheel changes the working directory, which would send a
# following build_sdist's archive into the staging tree instead of the dist directory.
BUILD_SCRIPT = 'import sys; from setuptools import build_meta; print(getattr(build_meta, sys.argv[1])(sys.argv[2]))'


class DistributionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if shutil.which('cargo') is None:
            raise RuntimeError('Installed native compilation requires Cargo; absence is not a skip')
        cls.temp = tempfile.TemporaryDirectory(prefix='primordial-dist-')
        base = Path(cls.temp.name)
        cls.stage = base / 'stage'
        cls.stage.mkdir()
        for name in STAGED:
            source = LANGUAGE / name
            if source.is_dir():
                shutil.copytree(source, cls.stage / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'target', '*.sqlite*'))
            else:
                shutil.copyfile(source, cls.stage / name)
        cls.dist = base / 'dist'
        cls.dist.mkdir()
        env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
        env['PYTHONHASHSEED'] = '0'
        for hook in ('build_sdist', 'build_wheel'):
            built = subprocess.run([sys.executable, '-c', BUILD_SCRIPT, hook, str(cls.dist)], cwd=cls.stage, env=env,
                                   capture_output=True, text=True, timeout=600)
            if built.returncode:
                raise RuntimeError(hook + ' failed: ' + built.stdout + built.stderr)
        cls.wheel = next(cls.dist.glob('*.whl'))
        cls.sdist = next(cls.dist.glob('*.tar.gz'))
        cls.venv = base / 'venv'
        subprocess.run([sys.executable, '-m', 'venv', str(cls.venv)], check=True, capture_output=True, timeout=600)
        installed = subprocess.run([str(cls.venv / 'bin' / 'python'), '-m', 'pip', 'install', '--no-index', '--no-deps',
                                    '--no-compile', '--disable-pip-version-check', str(cls.wheel)],
                                   capture_output=True, text=True, timeout=600)
        if installed.returncode:
            raise RuntimeError(installed.stdout + installed.stderr)
        cls.work = base / 'elsewhere'
        cls.work.mkdir()
        shutil.copytree(LANGUAGE / 'apps', cls.work / 'apps', ignore=shutil.ignore_patterns('README.md'))
        cargo_dir = str(Path(shutil.which('cargo')).parent)
        cls.env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
        cls.env['PATH'] = os.pathsep.join([str(cls.venv / 'bin'), cargo_dir, '/usr/bin', '/bin'])

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def cli(self, *args, expect=0, cwd=None, timeout=600):
        process = subprocess.run(['primordial', *args], cwd=cwd or self.work, env=self.env, capture_output=True, text=True, timeout=timeout)
        self.assertEqual(expect, process.returncode, process.stdout + process.stderr)
        return process

    def test_archives_contain_only_the_allowlisted_implementation(self):
        with zipfile.ZipFile(self.wheel) as wheel:
            names = wheel.namelist()
            for info in wheel.infolist():
                self.assertFalse((info.external_attr >> 16) & 0o120000 == 0o120000, 'symlink in wheel: ' + info.filename)
        self.assertTrue(any(n.endswith('.dist-info/licenses/LICENSE') for n in names), names)
        self.assertTrue(any(n.endswith('.dist-info/licenses/NOTICE') for n in names), names)
        for required in ('primordial/__main__.py', 'primordial/general/evaluator.py', 'primordial/native_src/Cargo.toml',
                         'primordial/native_src/Cargo.lock', 'primordial/native_src/src/lib.rs', 'primordial/native_src/src/bin/checker.rs',
                         'primordial/proof_resources/ContractModel.lean', 'primordial/notices.py'):
            self.assertIn(required, names)
        with tarfile.open(self.sdist) as sdist:
            members = sdist.getmembers()
            sdist_names = [m.name for m in members]
            self.assertFalse(any(m.issym() or m.islnk() for m in members))
        for name in names + sdist_names:
            self.assertFalse(name.startswith('/') or '..' in name.split('/'), name)
            for forbidden in FORBIDDEN_MEMBERS:
                self.assertNotIn(forbidden, name)
        root = sdist_names[0].split('/')[0]
        for required in ('LICENSE', 'NOTICE', 'SPEC-v1.md', 'apps/indexer.prm', 'apps/fixtures/index.json',
                         'examples/general/collections.prm', 'primordial/native_src/src/durable.rs'):
            self.assertIn(root + '/' + required, sdist_names)
        self.assertFalse(any('/tests/' in n for n in sdist_names))

    def test_installed_entry_point_runs_without_the_checkout(self):
        self.assertEqual(VERSION, self.cli('--version').stdout.strip())
        probe = subprocess.run([str(self.venv / 'bin' / 'python'), '-I', '-c', 'import primordial,sys;print(primordial.__file__)'],
                               cwd=self.work, env=self.env, capture_output=True, text=True, timeout=60)
        self.assertEqual(0, probe.returncode, probe.stderr)
        self.assertTrue(Path(probe.stdout.strip()).resolve().is_relative_to(self.venv.resolve()), probe.stdout)
        checked = json.loads(self.cli('check', 'apps/indexer.prm', '--json').stdout)
        self.assertEqual('checked', checked['status'])
        ran = json.loads(self.cli('run', 'apps/indexer.prm', '--input-file', 'apps/fixtures/index.json', '--json').stdout)
        program = load(LANGUAGE / 'apps' / 'indexer.prm', intrinsics=runtime_intrinsics())
        expected = evaluate(program, inputs=json.loads((LANGUAGE / 'apps/fixtures/index.json').read_text()), budget=100000)
        self.assertEqual(expected, ran['value'])
        broken = self.work / 'broken.prm'
        broken.write_text('module broken; fn main(x: I64) -> I64 { return x + "one"; }')
        error = json.loads(self.cli('check', 'broken.prm', '--json', expect=1).stdout)
        self.assertEqual('error', error['status'])
        self.assertTrue(error['diagnostic']['code'].startswith('E_'), error)

    def test_installed_durable_run_commits_once_and_inspects(self):
        store = self.work / 'inventory.sqlite'
        args = ['run', 'apps/inventory.prm', '--input-file', 'apps/fixtures/inventory-add.json', '--store', str(store),
                '--run-id', 'add-1', '--capabilities', 'apps/fixtures/capabilities.json', '--json']
        first = json.loads(self.cli(*args).stdout)
        self.assertEqual('paused', first['status'], first)
        second = json.loads(self.cli(*args).stdout)
        self.assertEqual('Ok', second['result']['tag'], second)
        self.assertEqual(12, second['result']['values'][0]['fields']['stock'])
        third = json.loads(self.cli(*args).stdout)
        self.assertEqual(second, third)
        inspected = json.loads(self.cli('runtime-inspect', '--store', str(store), '--run-id', 'add-1', '--json').stdout)
        self.assertIsInstance(inspected, dict)
        self.assertTrue(inspected, 'runtime-inspect returned nothing')
        legacy = json.loads(self.cli('inspect', '--store', str(store), '--run-id', 'add-1', '--json', expect=1).stdout)
        self.assertEqual('E_STORE_SCHEMA', legacy['diagnostic']['code'], 'legacy inspect must refuse a general store, not reinterpret it')

    def test_installed_compile_produces_a_binary_that_runs_without_python(self):
        binary = self.work / 'indexer-native'
        compiled = json.loads(self.cli('compile', 'apps/indexer.prm', '--output', str(binary), '--json').stdout)
        self.assertEqual('compiled', compiled['status'], compiled)
        self.assertTrue(binary.is_file() and os.access(binary, os.X_OK))
        process = subprocess.run([str(binary), '--input-file', 'apps/fixtures/index.json', '--fuel', '5000000', '--json'],
                                 cwd=self.work, env={**self.env, 'PATH': '/nonexistent'}, capture_output=True, text=True, timeout=60)
        self.assertEqual(0, process.returncode, process.stdout + process.stderr)
        program = load(LANGUAGE / 'apps' / 'indexer.prm', intrinsics=runtime_intrinsics())
        expected = evaluate(program, inputs=json.loads((LANGUAGE / 'apps/fixtures/index.json').read_text()), budget=5000000)
        self.assertEqual(expected, json.loads(process.stdout)['value'])

    def test_notice_bundle_covers_the_resolved_graph(self):
        output = self.work / 'notices'
        summary = json.loads(self.cli('notices', '--output', str(output), '--json').stdout)
        detail = json.loads((output / 'third-party-notices.json').read_text())
        self.assertEqual(summary['packages'], len(detail['packages']))
        self.assertGreater(summary['packages'], 50)
        self.assertEqual(['LICENSE', 'NOTICE'], summary['own_files_included'])
        self.assertIn('Apache License', (output / 'LICENSE').read_text())
        self.assertIn('Copyright 2026 Joona Tyrninoksa', (output / 'NOTICE').read_text())
        self.assertEqual('Apache-2.0', detail['own'][0]['license'])
        by_name = {p['name']: p for p in detail['packages']}
        self.assertIn('encoding_rs', by_name)
        self.assertEqual(['Apache-2.0', 'BSD-3-Clause'], by_name['encoding_rs']['selected_terms'])
        self.assertIn('LICENSE-WHATWG', [f['path'] for f in by_name['encoding_rs']['files']])
        self.assertIn('COPYRIGHT', [f['path'] for f in by_name['encoding_rs']['files']])
        self.assertEqual(['MIT'], by_name['rusqlite']['selected_terms'])
        self.assertEqual(['Apache-2.0', 'Unicode-3.0'], by_name['unicode-ident']['selected_terms'])
        for package in detail['packages']:
            for file in package['files']:
                self.assertTrue((output / (package['name'] + '-' + package['version']) / file['path']).is_file(), file)
        self.assertNotIn('rusqlite@', [u['package'] for u in detail['unresolved']])
        text = (output / 'THIRD-PARTY-NOTICES.md').read_text()
        self.assertIn('| encoding_rs | 0.8.35 |', text)
        self.assertIn('Status: **' + detail['status'] + '**', text)
        self.cli('notices', '--output', str(output), '--json', expect=1)

    def test_license_expression_selection_keeps_and_components(self):
        self.assertEqual(['Apache-2.0'], select_terms(parse_license_expression('MIT OR Apache-2.0')))
        self.assertEqual(['Apache-2.0'], select_terms(parse_license_expression('MIT/Apache-2.0')))
        self.assertEqual(['Apache-2.0', 'BSD-3-Clause'], select_terms(parse_license_expression('(Apache-2.0 OR MIT) AND BSD-3-Clause')))
        self.assertEqual(['Unicode-3.0'], select_terms(parse_license_expression('Unicode-3.0')))
        self.assertEqual(['Apache-2.0'], select_terms(parse_license_expression('Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT')))
        self.assertEqual(['Apache-2.0 WITH LLVM-exception'], select_terms(parse_license_expression('Apache-2.0 WITH LLVM-exception')))
        self.assertEqual(['MIT'], select_terms(parse_license_expression('Unlicense OR MIT')))
        with self.assertRaises(ValueError):
            parse_license_expression('MIT OR')
        with self.assertRaises(ValueError):
            parse_license_expression('(MIT')


if __name__ == '__main__':
    unittest.main()
