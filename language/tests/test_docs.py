# SPDX-License-Identifier: AGPL-3.0-or-later
"""The testable claims of the first-use documents (README, SPEC-v1, apps/README), pinned after VAL-F-DOCS
revalidation r2 (`validation/docs_revalidation_r2`, eight lows) was repaired in round 3. Each test states the
sentence it pins and exercises the reference CLI the way a new user would; a text assertion keeps the sentence
and the behaviour from drifting apart silently."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))
README = (LANGUAGE / 'README.md').read_text(encoding='utf-8')
SPEC_V1 = (LANGUAGE / 'SPEC-v1.md').read_text(encoding='utf-8')
APPS_README = (LANGUAGE / 'apps' / 'README.md').read_text(encoding='utf-8')
PYPROJECT = (LANGUAGE / 'pyproject.toml').read_text(encoding='utf-8')
APPS = LANGUAGE / 'apps'
ENV = dict(os.environ, PYTHONPATH=str(LANGUAGE))
ALL_GRANTS = 'store.read,store.write,outbox.write'


def readme_block(marker):
    """The fenced block that follows `marker` in the README, as the reader would copy it."""
    start = README.index(marker)
    fence = README.index('\n```', start) + 1
    body_start = README.index('\n', fence) + 1
    body_end = README.index('\n```', body_start)
    return README[body_start:body_end + 1]


def cli(*args, cwd=None):
    out = subprocess.run([sys.executable, '-m', 'primordial', *args, '--json'], env=ENV, cwd=cwd,
                         capture_output=True, text=True, timeout=120)
    return out.returncode, json.loads(out.stdout), out.stderr


def diagnostic(body):
    return body['diagnostic']['code'], body['diagnostic']['message']


class FirstUseClaims(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='primordial-docs-')
        cls.base = Path(cls.temp.name)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def folder(self, name):
        path = self.base / name
        path.mkdir()
        return path

    def write(self, folder, name, text):
        path = folder / name
        path.write_text(text, encoding='utf-8')
        return str(path)

    def test_unreadable_lockfile_path_carries_the_engines_os_error_text(self):
        """Low 1: README compile section and SPEC-v1 lock paragraph. The codes are shared; after `Lockfile cannot be
        read: ` the text is each engine's own OS error (the native half is `test_durable_policy`)."""
        folder = self.folder('lock-missing')
        program = self.write(folder, 'main.prm', 'module main; task main() -> I64 effects [] { return 1; }')
        rc, body, _ = cli('run', program, '--lock', str(folder / 'absent.lock'))
        self.assertEqual(rc, 1)
        code, message = diagnostic(body)
        self.assertEqual(code, 'E_LOCK_MISSING')
        self.assertTrue(message.startswith('Lockfile cannot be read: '), message)
        self.assertIn('[Errno 2]', message, 'the reference prints Python\'s OS error text')
        self.assertIn('each engine\nprints its own OS error text', README)
        self.assertIn('each engine prints its own OS error text', SPEC_V1)

    def test_schema1_store_traced_without_source_is_undetermined(self):
        """Low 2: README trace paragraph. A finished v0.1 run has no recorded result; `--source` decides."""
        folder = self.folder('legacy')
        store = str(folder / 'legacy.sqlite')
        program = str(LANGUAGE / 'examples' / 'remembrance.prm')
        statuses = []
        for _ in range(4):
            rc, body, err = cli('run', program, '--store', store, '--run-id', 'leg-1', '--allow', ALL_GRANTS + ',model.call')
            self.assertEqual(rc, 0, (body, err))
            statuses.append(body['status'])
            if body['status'] == 'complete':
                break
        self.assertEqual(statuses[-1], 'complete', statuses)
        rc, trace, _ = cli('trace', '--store', store, '--run-id', 'leg-1')
        self.assertEqual((rc, trace['store']['schema'], trace['status']), (0, 1, 'undetermined'), trace)
        rc, mapped, _ = cli('trace', '--store', store, '--run-id', 'leg-1', '--source', program)
        self.assertEqual((rc, mapped['status'], mapped['source']['status']), (0, 'complete', 'matched'), mapped)
        self.assertIn('reports `status: undetermined`', README)

    def test_scoped_refusal_is_decided_after_the_store_and_run_row_exist(self):
        """Low 3: README grants paragraph. `--allow` and the effect names of a capabilities file are judged before the
        store is opened; a resource-scoped refusal happens at the first host operation, after the run row exists, and
        the same run ID later resumes under sufficient grants."""
        folder = self.folder('grants')
        program = self.write(folder, 'notes.prm', readme_block('`notes.prm`:'))
        inputs = self.write(folder, 'in.json', '{"title": "a", "body": "b"}')
        scoped = self.write(folder, 'caps.json', json.dumps(
            {'grants': {'store.read': ['other'], 'store.write': ['other'], 'outbox.write': ['other']}}))
        rc, body, err = cli('lock', program)
        self.assertEqual(rc, 0, (body, err))
        lock = str(folder / 'primordial.lock')
        durable = ['run', program, '--entry', 'persist', '--input-file', inputs]
        unscoped_store = folder / 'unscoped.sqlite'
        rc, body, _ = cli(*durable, '--store', str(unscoped_store), '--run-id', 'r1', '--allow', 'store.read', '--lock', lock)
        self.assertEqual((rc, diagnostic(body)), (1, ('E_PERMISSION', 'Host has not granted: outbox.write, store.write')))
        self.assertFalse(unscoped_store.exists(), 'the unscoped refusal creates nothing')
        store = folder / 'scoped.sqlite'
        rc, body, _ = cli(*durable, '--store', str(store), '--run-id', 'r1', '--capabilities', scoped, '--lock', lock)
        self.assertEqual((rc, diagnostic(body)), (1, ('E_PERMISSION', 'Host did not grant store.write on default')))
        self.assertTrue(store.exists(), 'the scoped refusal happens after the store exists')
        rc, trace, err = cli('trace', '--store', str(store), '--run-id', 'r1')
        self.assertEqual((rc, trace['status'], trace['calls']), (0, 'error', []), (trace, err))
        rc, body, _ = cli(*durable, '--store', str(store), '--run-id', 'r1', '--allow', ALL_GRANTS)
        self.assertEqual((rc, body['status']), (0, 'paused'), 'the run row exists, so no lock is needed to resume it')
        rc, body, _ = cli(*durable, '--store', str(store), '--run-id', 'r1', '--allow', ALL_GRANTS)
        self.assertEqual((rc, body['status']), (0, 'complete'))
        self.assertIn('after the store and the run row exist', README)

    def test_worker_request_at_version_2_needs_expected_2(self):
        """Low 4: apps/README worker section. The shipped `worker.json` (`expected: 1`) under a new run ID is the runtime
        diagnostic E_VERSION_CONFLICT; `expected: 2` is the Outcome Err E_MAILBOX_EMPTY the sentence promises."""
        folder = self.folder('worker')
        store = str(folder / 'worker.sqlite')
        lock = str(folder / 'worker.lock')
        rc, body, err = cli('lock', str(APPS / 'worker.prm'), '--root', str(APPS), '--output', lock)
        self.assertEqual(rc, 0, (body, err))
        common = ['run', str(APPS / 'worker.prm'), '--store', store, '--capabilities', str(APPS / 'fixtures' / 'capabilities.json'), '--lock', lock]
        rc, body, err = cli(*common, '--entry', 'enqueue', '--input-file', str(APPS / 'fixtures' / 'enqueue.json'), '--run-id', 'enqueue-1')
        self.assertEqual((rc, body['status']), (0, 'complete'), (body, err))
        for expected in ('paused', 'paused', 'complete'):
            rc, body, err = cli(*common, '--input-file', str(APPS / 'fixtures' / 'worker.json'), '--run-id', 'worker-1')
            self.assertEqual((rc, body['status']), (0, expected), (body, err))
        version = self.write(folder, 'version.json', '{"queue": "jobs"}')
        rc, body, _ = cli(*common, '--entry', 'version', '--input-file', version, '--run-id', 'version-1')
        self.assertEqual((rc, body['status'], body['result']), (0, 'complete', 2))
        rc, body, _ = cli(*common, '--input-file', str(APPS / 'fixtures' / 'worker.json'), '--run-id', 'worker-2')
        self.assertEqual((rc, diagnostic(body)), (1, ('E_VERSION_CONFLICT', 'Mailbox version differs from expected version')))
        fresh = self.write(folder, 'worker2.json', '{"queue": "jobs", "expected": 2}')
        rc, body, _ = cli(*common, '--input-file', fresh, '--run-id', 'worker-3')
        self.assertEqual((rc, body['status'], body['result']['tag'], body['result']['values']), (0, 'complete', 'Err', ['E_MAILBOX_EMPTY']))
        self.assertIn('{"queue":"jobs","expected":2}', APPS_README)
        self.assertIn('E_VERSION_CONFLICT "Mailbox version differs from expected version"', APPS_README)

    def test_lean_install_step_is_stated(self):
        """Low 5: README contract paragraph names the archive; it now also says how to install and pass it."""
        self.assertIn('pass `<extracted directory>/bin/lean` as `--lean`', README)
        self.assertIn('lean-4.35.0-darwin_aarch64.tar.zst', README)
        self.assertIn('--lean /path/to/lean-4.35.0/bin/lean', (LANGUAGE / 'proofs' / 'README.md').read_text(encoding='utf-8'))

    def test_fmt_sentence_names_its_four_locations_and_the_proof_fixture(self):
        """Low 6: README `fmt` sentence. The four shipped locations are canonical; the repository-only proof fixture
        `proofs/examples/pure_scope.prm` is not, and the README says so instead of implying it."""
        canonical = [(LANGUAGE / 'examples' / 'general' / 'collections.prm', []), (LANGUAGE / 'examples' / 'remembrance.prm', [])]
        canonical += [(path, ['--root', str(APPS)]) for path in sorted(APPS.glob('*.prm'))]
        self.assertEqual(len(canonical), 6, canonical)
        for path, extra in canonical:
            rc, body, err = cli('fmt', str(path), '--check', *extra)
            self.assertEqual((rc, body.get('changed')), (0, False), (path, body, err))
        rc, body, _ = cli('fmt', str(LANGUAGE / 'proofs' / 'examples' / 'pure_scope.prm'), '--check')
        self.assertEqual((rc, diagnostic(body)[0]), (1, 'E_FORMAT'))
        self.assertIn('every program in the four shipped locations that checks passes `fmt --check`', README)
        self.assertIn('`proofs/examples/pure_scope.prm` is a proof-mapping fixture', README)

    def test_e_type_at_a_binary_operator_names_the_right_operand_as_expected(self):
        """Low 7: SPEC-v1 repair guide. `copies - who` with `who: Text` points at the operator and reads
        "Expected Text, received I64", the mirror image of the row's wording."""
        folder = self.folder('e-type')
        head = 'module t;\n\nfn f(copies: I64, who: Text) -> I64 {\n  return '
        for expression, message, column in (('copies - who', 'Expected Text, received I64', 17), ('who - copies', 'Expected I64, received Text', 14)):
            program = self.write(folder, 'op.prm', head + expression + ';\n}\n')
            rc, body, _ = cli('check', program)
            self.assertEqual((rc, diagnostic(body)), (1, ('E_TYPE', message)), expression)
            self.assertEqual((body['diagnostic']['line'], body['diagnostic']['column']), (4, column), 'the span is the operator')
        self.assertIn('is "Expected Text, received I64" at the `-`', SPEC_V1)

    def test_setuptools_minimum_is_stated_as_declared_not_enforced(self):
        """Low 8 (observation): `pyproject.toml` declares the minimum; the direct build and `primordial package` do not
        enforce it (`package` records the version). README now says which."""
        self.assertIn('requires = ["setuptools>=80.9"]', PYPROJECT)
        self.assertIn('`pyproject.toml` declares `setuptools>=80.9`', README)
        self.assertIn('records the version in its receipt', README)
        packaging = (LANGUAGE / 'primordial' / 'packaging.py').read_text(encoding='utf-8')
        self.assertNotIn('80.9', packaging, 'packaging.py records the setuptools version and enforces no minimum; update README if that changes')
        self.assertIn("'E_PACKAGE_TOOLCHAIN', 'setuptools is required", packaging)


if __name__ == '__main__':
    unittest.main()
