# SPDX-License-Identifier: AGPL-3.0-or-later
"""Fresh isolated installation: build, inspect, install into a new venv, run from an unrelated cwd."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))
from primordial import VERSION
from primordial.frontend import Diagnostic
from primordial.general import load, evaluate
from primordial.general_runtime import runtime_intrinsics
from primordial.notices import (CRATE_SOURCE, HASH_MISMATCH, build_bundle, collect_package, parse_license_expression,
                                select_terms, stdlib_notice, supplied_resource)

NOTICE_RESOURCES = LANGUAGE / 'primordial' / 'notice_resources'
SUPPLIED_CRATES = {'system-configuration-0.5.1': ('system-configuration', '0.5.1'),
                   'system-configuration-sys-0.5.0': ('system-configuration-sys', '0.5.0')}
MULLVAD = 'supplied from upstream repository https://github.com/mullvad/system-configuration-rs at tag v0.5.1'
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
                         'primordial/proof_resources/ContractModel.lean', 'primordial/notices.py',
                         'primordial/notice_resources/system-configuration-0.5.1/LICENSE-MIT',
                         'primordial/notice_resources/system-configuration-0.5.1/LICENSE-APACHE',
                         'primordial/notice_resources/system-configuration-0.5.1/SOURCE.json',
                         'primordial/notice_resources/system-configuration-sys-0.5.0/LICENSE-MIT',
                         'primordial/notice_resources/system-configuration-sys-0.5.0/LICENSE-APACHE',
                         'primordial/notice_resources/system-configuration-sys-0.5.0/SOURCE.json',
                         'primordial/notice_resources/rust-std-1.99.1/COPYRIGHT',
                         'primordial/notice_resources/rust-std-1.99.1/LICENSE-APACHE',
                         'primordial/notice_resources/rust-std-1.99.1/LICENSE-MIT',
                         'primordial/notice_resources/rust-std-1.99.1/SOURCE.json'):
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
                         'examples/general/collections.prm', 'primordial/native_src/src/durable.rs',
                         'primordial/notice_resources/system-configuration-sys-0.5.0/SOURCE.json',
                         'primordial/notice_resources/rust-std-1.99.1/COPYRIGHT'):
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
        unlocked = ['run', 'apps/inventory.prm', '--input-file', 'apps/fixtures/inventory-add.json', '--store', str(store),
                    '--run-id', 'add-1', '--capabilities', 'apps/fixtures/capabilities.json', '--json']
        # Owner decision 2026-10-27: a new durable identity needs a verified lockfile, through the installed CLI too.
        refused = json.loads(self.cli(*unlocked, expect=1).stdout)
        self.assertEqual('E_LOCK_REQUIRED', refused['diagnostic']['code'], refused)
        self.assertFalse(store.exists(), 'a refused identity creates no store')
        locked = json.loads(self.cli('lock', 'apps/inventory.prm', '--json').stdout)
        self.assertEqual(('created', 'apps/primordial.lock'), (locked['status'], locked['lockfile']), locked)
        args = unlocked + ['--lock', 'apps/primordial.lock']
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
        self.assertIn('GNU AFFERO GENERAL PUBLIC LICENSE', (output / 'LICENSE').read_text())
        self.assertIn('Copyright 2026 Joona Tyrninoksa', (output / 'NOTICE').read_text())
        self.assertEqual('AGPL-3.0-or-later', detail['own'][0]['license'])
        by_name = {p['name']: p for p in detail['packages']}
        self.assertIn('encoding_rs', by_name)
        self.assertEqual(['Apache-2.0', 'BSD-3-Clause'], by_name['encoding_rs']['selected_terms'])
        self.assertIn('LICENSE-WHATWG', [f['path'] for f in by_name['encoding_rs']['files']])
        self.assertIn('COPYRIGHT', [f['path'] for f in by_name['encoding_rs']['files']])
        self.assertEqual(CRATE_SOURCE, by_name['encoding_rs']['notice_source'])
        self.assertEqual(['MIT'], by_name['rusqlite']['selected_terms'])
        self.assertEqual(['Apache-2.0', 'Unicode-3.0'], by_name['unicode-ident']['selected_terms'])
        for package in detail['packages']:
            self.assertTrue(package['files'], package['name'] + ' has no notice files')
            self.assertIsNotNone(package['notice_source'], package['name'])
            for file in package['files']:
                copied = output / (package['name'] + '-' + package['version']) / file['path']
                self.assertTrue(copied.is_file(), file)
                self.assertEqual(file['sha256'], hashlib.sha256(copied.read_bytes()).hexdigest(), file)
        # The two crates that ship no license file are covered by hash-recorded upstream texts,
        # labelled as supplied, never attributed to the crate's own source.
        for directory, (name, version) in SUPPLIED_CRATES.items():
            entry = by_name[name]
            self.assertEqual(version, entry['version'])
            self.assertTrue(entry['notice_source'].startswith(MULLVAD), entry['notice_source'])
            self.assertEqual(['LICENSE-APACHE', 'LICENSE-MIT'], sorted(f['path'] for f in entry['files']))
            record = json.loads((NOTICE_RESOURCES / directory / 'SOURCE.json').read_text())
            self.assertEqual({f['path']: f['sha256'] for f in record['files']}, {f['path']: f['sha256'] for f in entry['files']})
            self.assertIn('Amagicom AB', (output / directory / 'LICENSE-MIT').read_text())
            self.assertEqual('https://github.com/mullvad/system-configuration-rs', entry['supplied']['repository'])
        self.assertFalse(by_name['system-configuration-sys']['supplied']['ref']['matches_cargo_vcs_info'])
        self.assertIn('system-configuration-sys@0.5.0', [c['package'] for c in detail['caveats']])
        # Standard library: the sysroot inventory when it exists, otherwise version-matched supplied texts.
        std = detail['rust_std']
        self.assertIn(std['status'], {'found', 'supplied'}, std)
        if std['status'] == 'supplied':
            self.assertEqual('toolchain-version matched', std['basis'])
            self.assertTrue(std['label'].startswith('supplied from upstream repository https://github.com/rust-lang/rust at tag ' + std['release']), std['label'])
            self.assertEqual(['COPYRIGHT', 'LICENSE-APACHE', 'LICENSE-MIT'], [f['path'] for f in std['files']])
            for file in std['files']:
                self.assertTrue((output / std['directory'] / file['path']).is_file(), file)
            self.assertTrue(std['limits'], 'a supplied standard-library entry must state its limit')
            self.assertIn('rust-std', [c['package'] for c in detail['caveats']])
        self.assertEqual([], detail['unresolved'])
        self.assertEqual('complete', detail['status'])
        self.assertEqual('complete', summary['status'])
        self.assertEqual(summary['caveats'], detail['caveats'])
        text = (output / 'THIRD-PARTY-NOTICES.md').read_text()
        self.assertIn('| encoding_rs | 0.8.35 |', text)
        self.assertIn('Status: **complete**', text)
        self.assertIn('| system-configuration-sys | 0.5.0 | MIT OR Apache-2.0 | Apache-2.0 | `LICENSE-MIT`, `LICENSE-APACHE` | ' + MULLVAD, text)
        self.assertIn('None for this target.', text)
        self.cli('notices', '--output', str(output), '--json', expect=1)

    def test_supplied_texts_are_verified_and_absence_stays_unresolved(self):
        self.assertIsNone(supplied_resource('no-such-crate', '0.0.0'))
        self.assertIsNone(supplied_resource('system-configuration', '0.5.0'), 'a resource must not be reused across versions')
        with tempfile.TemporaryDirectory(prefix='primordial-notices-') as temp:
            temp = Path(temp)
            source = temp / 'registry' / 'bare-1.0.0'
            source.mkdir(parents=True)
            (source / 'Cargo.toml').write_text('[package]\nname = "bare"\nversion = "1.0.0"\nlicense = "MIT"\n')
            (source / 'lib.rs').write_text('// no license file anywhere\n')
            package = {'name': 'bare', 'version': '1.0.0', 'license': 'MIT', 'license_file': None,
                       'source': 'registry+https://github.com/rust-lang/crates.io-index', 'manifest_path': str(source / 'Cargo.toml')}
            entry, unresolved = collect_package(package, temp / 'out-bare')
            self.assertEqual([], entry['files'])
            self.assertIsNone(entry['notice_source'])
            self.assertEqual([{'package': 'bare@1.0.0', 'reason': 'no license/notice file found in crate source'}], unresolved)
            # The same bare crate layout, but a name-version with packaged upstream texts: supplied and labelled.
            manifest = temp / 'registry' / 'system-configuration-0.5.1' / 'Cargo.toml'
            manifest.parent.mkdir()
            manifest.write_text('[package]\nname = "system-configuration"\nversion = "0.5.1"\n')
            package = {**package, 'name': 'system-configuration', 'version': '0.5.1', 'license': 'MIT OR Apache-2.0', 'manifest_path': str(manifest)}
            entry, unresolved = collect_package(package, temp / 'out-supplied')
            self.assertEqual([], unresolved)
            self.assertTrue(entry['notice_source'].startswith(MULLVAD), entry['notice_source'])
            self.assertEqual(['Apache-2.0'], entry['selected_terms'])
            self.assertEqual(['LICENSE-APACHE', 'LICENSE-MIT'], sorted(f['path'] for f in entry['files']))
            self.assertTrue((temp / 'out-supplied' / 'system-configuration-0.5.1' / 'LICENSE-APACHE').is_file())
            # A crate that ships its own files never consults supplied texts.
            (manifest.parent / 'LICENSE').write_text('shipped\n')
            entry, unresolved = collect_package(package, temp / 'out-shipped')
            self.assertEqual([], unresolved)
            self.assertEqual(CRATE_SOURCE, entry['notice_source'])
            self.assertEqual(['LICENSE'], [f['path'] for f in entry['files']])
            # A corrupted supplied text is refused by its recorded hash, and the crate becomes unresolved again.
            tampered = temp / 'resources'
            shutil.copytree(NOTICE_RESOURCES, tampered)
            target = tampered / 'system-configuration-0.5.1' / 'LICENSE-MIT'
            target.write_bytes(target.read_bytes().replace(b'Amagicom', b'Somebody'))
            (manifest.parent / 'LICENSE').unlink()
            entry, unresolved = collect_package(package, temp / 'out-tampered', resources=tampered)
            self.assertEqual(['LICENSE-APACHE'], [f['path'] for f in entry['files']])
            self.assertEqual(1, len(unresolved), unresolved)
            self.assertTrue(unresolved[0]['reason'].startswith(HASH_MISMATCH), unresolved)
            self.assertFalse((temp / 'out-tampered' / 'system-configuration-0.5.1' / 'LICENSE-MIT').exists())
            # Standard library: a sysroot without docs and a release with no packaged texts stays unresolved;
            # a release with packaged texts is supplied and labelled, and the commit comparison is reported.
            empty_sysroot = temp / 'sysroot'
            empty_sysroot.mkdir()
            unknown = stdlib_notice(temp / 'out-std-unknown', 'release: 0.0.0\ncommit-hash: abc\n', sysroot=str(empty_sysroot))
            self.assertEqual('unresolved', unknown['status'])
            self.assertIn('rust-std-0.0.0', unknown['reason'])
            matched = stdlib_notice(temp / 'out-std', 'release: 1.99.1\ncommit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67\n', sysroot=str(empty_sysroot))
            self.assertEqual('supplied', matched['status'])
            self.assertTrue(matched['commit_matches_tag'])
            self.assertEqual('toolchain-version matched', matched['basis'])
            self.assertTrue((temp / 'out-std' / 'rust-std-1.99.1' / 'COPYRIGHT').is_file())
            other_build = stdlib_notice(temp / 'out-std-other', 'release: 1.99.1\ncommit-hash: 0000000\n', sysroot=str(empty_sysroot))
            self.assertEqual('supplied', other_build['status'])
            self.assertFalse(other_build['commit_matches_tag'])
            # A sysroot that ships the inventory wins over supplied texts.
            docs = empty_sysroot / 'share' / 'doc' / 'rust'
            docs.mkdir(parents=True)
            (docs / 'COPYRIGHT-library.html').write_text('<html>inventory</html>')
            found = stdlib_notice(temp / 'out-std-found', 'release: 1.99.1\n', sysroot=str(empty_sysroot))
            self.assertEqual('found', found['status'])
            self.assertEqual(1, len(found['files']))

    def test_tampered_record_paths_are_confined_to_the_bundle(self):
        """A SOURCE.json path that leaves its directory is refused before anything is read or written.

        The shipped resources are not touched: a copy of `notice_resources/` in a temporary
        directory is tampered, and a file planted outside both the copy and the output tree
        carries the hash the record claims, so only the path check can refuse it.
        """
        toolchain = 'release: 1.99.1\ncommit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67\n'
        with tempfile.TemporaryDirectory(prefix='primordial-notices-') as temp:
            temp = Path(temp)
            planted = temp / 'planted.txt'
            planted.write_text('planted outside the bundle\n')
            digest = hashlib.sha256(planted.read_bytes()).hexdigest()
            manifest = temp / 'registry' / 'system-configuration-0.5.1' / 'Cargo.toml'
            manifest.parent.mkdir(parents=True)
            manifest.write_text('[package]\nname = "system-configuration"\nversion = "0.5.1"\n')
            package = {'name': 'system-configuration', 'version': '0.5.1', 'license': 'MIT OR Apache-2.0', 'license_file': None,
                       'source': 'registry+https://github.com/rust-lang/crates.io-index', 'manifest_path': str(manifest)}
            bundles = temp / 'bundles'
            bundles.mkdir()
            empty_sysroot = temp / 'sysroot'
            empty_sysroot.mkdir()

            def tampered(directory, path, link_to=None):
                resources = temp / ('resources-' + str(len(list(temp.iterdir()))))
                shutil.copytree(NOTICE_RESOURCES, resources)
                if link_to is not None:
                    (resources / directory / path).symlink_to(link_to)
                record = resources / directory / 'SOURCE.json'
                data = json.loads(record.read_text())
                data['files'].append({'path': path, 'sha256': digest, 'url': 'tampered'})
                record.write_text(json.dumps(data))
                return resources

            cases = [('crate', '../../planted.txt', None), ('crate', str(planted), None), ('crate', 'LICENSE-LINK', planted),
                     ('crate', '', None), ('std', '../../planted.txt', None), ('std', str(planted), None)]
            for index, (kind, path, link_to) in enumerate(cases):
                directory = 'system-configuration-0.5.1' if kind == 'crate' else 'rust-std-1.99.1'
                resources = tampered(directory, path, link_to)
                output = bundles / ('out-' + str(index))
                with self.assertRaises(Diagnostic, msg=(kind, path)) as caught:
                    if kind == 'crate':
                        collect_package(package, output, resources=resources)
                    else:
                        stdlib_notice(output, toolchain, sysroot=str(empty_sysroot), resources=resources)
                self.assertEqual('E_PACKAGE_INPUT', caught.exception.code, (kind, path))
                self.assertIn('Notice resource record path escapes its directory: ' + directory + '/', caught.exception.message)
                self.assertFalse((bundles / 'planted.txt').exists(), 'a record path must not write beside the output directory')
                self.assertFalse(output.exists(), 'no partial bundle directory may be left for a refused record: ' + str((kind, path)))
            self.assertEqual('planted outside the bundle\n', planted.read_text(), 'the planted file must be untouched')
            self.assertEqual([p.name for p in bundles.iterdir()], [], 'nothing was written under the bundle root')
            # The untampered copy still supplies both texts: the check rejects escapes, not the shipped records.
            resources = temp / 'resources-clean'
            shutil.copytree(NOTICE_RESOURCES, resources)
            entry, unresolved = collect_package(package, bundles / 'out-clean', resources=resources)
            self.assertEqual([], unresolved)
            self.assertEqual(['LICENSE-APACHE', 'LICENSE-MIT'], sorted(f['path'] for f in entry['files']))
            std = stdlib_notice(bundles / 'out-clean-std', toolchain, sysroot=str(empty_sysroot), resources=resources)
            self.assertEqual('supplied', std['status'])
            self.assertEqual(['COPYRIGHT', 'LICENSE-APACHE', 'LICENSE-MIT'], [f['path'] for f in std['files']])

    def test_malformed_records_are_refused_as_package_input(self):
        """A SOURCE.json the copier cannot use is E_PACKAGE_INPUT, never a Python traceback, and writes nothing.

        Found by validator `licensing_closeout_scrutiny_r1`: a NUL byte or a non-string path reached
        `Path`/`Path.resolve` (ValueError/TypeError); a `files` that is not a list, an item that is
        not an object or lacks a key reached the copier (TypeError/KeyError). Found by
        `licensing_closeout_revalidation_r1`: a `limits` that is not a list reached the bundle writer
        (`for limit in stdlib['limits']`, TypeError); a non-string limit would reach the Markdown
        renderer. `notes` and `ref.matches_cargo_vcs_info` are read by the same writer and are
        checked by the same rule, so a wrong type there is a refusal, not a silent misreading. Found by
        `licensing_closeout_revalidation_r2`: a record nested about 1000 levels deep exhausted the
        recursive JSON decoder of CPython 3.11 (RecursionError traceback at the CLI), while the
        non-recursive decoder of 3.15 read it and refused it as not an object; both are now one
        `E_PACKAGE_INPUT`, and the expected message is chosen by probing this interpreter's decoder. Found by
        `licensing_closeout_revalidation_r3` (defect C): a key under `ref` that nothing reads was copied verbatim
        into the JSON summary, so a deep value there wrote about 2·D² bytes; `ref` now carries only its known keys.
        """
        toolchain = 'release: 1.99.1\ncommit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67\n'
        with tempfile.TemporaryDirectory(prefix='primordial-notices-') as temp:
            temp = Path(temp)
            manifest = temp / 'registry' / 'system-configuration-0.5.1' / 'Cargo.toml'
            manifest.parent.mkdir(parents=True)
            manifest.write_text('[package]\nname = "system-configuration"\nversion = "0.5.1"\n')
            package = {'name': 'system-configuration', 'version': '0.5.1', 'license': 'MIT OR Apache-2.0', 'license_file': None,
                       'source': 'registry+https://github.com/rust-lang/crates.io-index', 'manifest_path': str(manifest)}
            bundles = temp / 'bundles'
            bundles.mkdir()
            empty_sysroot = temp / 'sysroot'
            empty_sysroot.mkdir()
            digest = hashlib.sha256(b'x').hexdigest()
            deep = '[' * 1000 + ']' * 1000
            try:
                json.loads(deep)
                deep_expected = 'not a JSON object'  # a non-recursive decoder reads a list and the object check refuses it
            except RecursionError:
                deep_expected = 'not valid JSON'  # a recursive decoder gives up; refused like any unreadable record

            def with_entry(path):
                def mutate(data):
                    data['files'].append({'path': path, 'sha256': digest, 'url': 'tampered'})
                return mutate

            def set_files(value):
                def mutate(data):
                    data['files'] = value
                return mutate

            cases = [('NUL byte', with_entry('LICENSE\x00MIT'), 'files[{n}].path contains a NUL byte'),
                     ('int path', with_entry(12345), 'files[{n}].path is not a string'),
                     ('list path', with_entry(['LICENSE-MIT']), 'files[{n}].path is not a string'),
                     ('null path', with_entry(None), 'files[{n}].path is not a string'),
                     ('files not a list', set_files('LICENSE-MIT'), 'files is not a list'),
                     ('item not an object', set_files(['LICENSE-MIT']), 'files[0] is not an object'),
                     ('item without path', set_files([{'sha256': digest, 'url': 'u'}]), 'files[0].path is not a string'),
                     ('item without sha256', set_files([{'path': 'LICENSE-MIT', 'url': 'u'}]), 'files[0].sha256 is not a string'),
                     ('item without url', set_files([{'path': 'LICENSE-MIT', 'sha256': digest}]), 'files[0].url is not a string'),
                     ('ref not an object', lambda data: data.update(ref='v0.5.1'), 'ref lacks string kind, name and commit'),
                     ('repository not a string', lambda data: data.update(repository=None), 'repository is not a string'),
                     ('limits int', lambda data: data.update(limits=5), 'limits is not a list'),
                     ('limits null', lambda data: data.update(limits=None), 'limits is not a list'),
                     ('limits item int', lambda data: data.update(limits=[7]), 'limits[0] is not a string'),
                     ('notes int', lambda data: data.update(notes=5), 'notes is not a list'),
                     ('notes item null', lambda data: data.update(notes=['kept', None]), 'notes[1] is not a string'),
                     ('vcs flag string', lambda data: data['ref'].update(matches_cargo_vcs_info='no'), 'ref.matches_cargo_vcs_info is not a boolean'),
                     ('ref extra key', lambda data: data['ref'].update(x=[[[]]]), 'ref carries unexpected keys: x'),
                     ('ref two extra keys', lambda data: data['ref'].update(zz=1, aa='deep' * 1000), 'ref carries unexpected keys: aa, zz'),
                     ('tag_object int', lambda data: data['ref'].update(tag_object=7), 'ref.tag_object is not a string'),
                     ('not JSON', '{"schema": ', 'not valid JSON'),
                     ('not an object', '[1, 2]', 'not a JSON object'),
                     ('deep nesting', deep, deep_expected)]
            index = 0
            for kind in ('crate', 'std'):
                directory = 'system-configuration-0.5.1' if kind == 'crate' else 'rust-std-1.99.1'
                for name, mutate, expected in cases:
                    resources = temp / ('resources-' + str(index))
                    shutil.copytree(NOTICE_RESOURCES, resources)
                    record = resources / directory / 'SOURCE.json'
                    shipped = len(json.loads(record.read_text())['files'])  # the appended entry's index
                    if isinstance(mutate, str):
                        record.write_text(mutate)
                    else:
                        data = json.loads(record.read_text())
                        mutate(data)
                        record.write_text(json.dumps(data))
                    output = bundles / ('out-' + str(index))
                    with self.assertRaises(Diagnostic, msg=(kind, name)) as caught:
                        if kind == 'crate':
                            collect_package(package, output, resources=resources)
                        else:
                            stdlib_notice(output, toolchain, sysroot=str(empty_sysroot), resources=resources)
                    self.assertEqual('E_PACKAGE_INPUT', caught.exception.code, (kind, name))
                    self.assertIn(expected.replace('{n}', str(shipped)), caught.exception.message, (kind, name))
                    self.assertIn(directory + '/SOURCE.json', caught.exception.message, (kind, name))
                    self.assertFalse(output.exists(), 'no partial bundle directory may be left for a malformed record: ' + str((kind, name)))
                    index += 1
            self.assertEqual([p.name for p in bundles.iterdir()], [], 'nothing was written under the bundle root')
            self.assertEqual(2 * len(cases), index)

    def test_output_claimed_after_the_check_is_refused_as_already_existing(self):
        """A rival run that creates the output between the existence check and mkdir gets the designed refusal.

        Two `primordial notices` runs to one output both pass the exists() check; the loser's
        mkdir fails. It must report the same "already exists" diagnostic as a plain rerun, not
        the host's raw error text, and must not touch the winner's directory.
        """
        toolchain = 'rustc 1.99.1\nhost: aarch64-apple-darwin\nrelease: 1.99.1\ncommit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67\n'
        with tempfile.TemporaryDirectory(prefix='primordial-notices-') as temp:
            output = Path(temp) / 'bundle'

            def rival_wins(root, target):
                self.assertFalse(output.exists(), 'the existence check ran before the graph was resolved')
                output.mkdir()
                (output / 'THIRD-PARTY-NOTICES.md').write_text('written by the rival run\n')
                return [], []

            with patch('primordial.notices.host_target', return_value=('aarch64-apple-darwin', toolchain)), \
                 patch('primordial.notices.resolved_graph', side_effect=rival_wins) as graph:
                with self.assertRaises(Diagnostic) as caught:
                    build_bundle(output)
            self.assertEqual(1, graph.call_count)
            self.assertEqual('E_HOST_IO', caught.exception.code)
            self.assertEqual('Notice bundle output already exists', caught.exception.message)
            self.assertNotIn('Errno', caught.exception.message)
            self.assertEqual(['THIRD-PARTY-NOTICES.md'], [p.name for p in output.iterdir()], 'the rival\'s bundle must be left alone')
            self.assertEqual('written by the rival run\n', (output / 'THIRD-PARTY-NOTICES.md').read_text())
            # A dangling symlink at the output path is the same refusal, before any work.
            dangling = Path(temp) / 'dangling'
            dangling.symlink_to(Path(temp) / 'nowhere')
            with patch('primordial.notices.host_target') as host, patch('primordial.notices.resolved_graph') as graph:
                with self.assertRaises(Diagnostic) as caught:
                    build_bundle(dangling)
            self.assertEqual(('E_HOST_IO', 'Notice bundle output already exists'), (caught.exception.code, caught.exception.message))
            self.assertFalse(host.called or graph.called)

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
