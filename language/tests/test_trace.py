"""Read-only run tracing through the real CLI over stores the shipped apps wrote: complete, paused,
error and uncertain runs; byte-identical stores; one-run scoping; hidden bodies; redacted receipts
(credential-like keys in any spelling, URL queries) and redacted unreceipted foreign intents; WAL-mode
stores read without side files, in a read-only directory and beside a live writer; source mapping that
refuses a mismatched program; the legacy schema-1 fixture."""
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
from primordial.frontend import Diagnostic
from primordial.general import check_source
from primordial.general_runtime import execute_general, runtime_intrinsics, Capabilities
from primordial.interop import Registry
from primordial.providers import OfflineProvider, ProviderResult

APPS = LANGUAGE / 'apps'
FIXTURES = APPS / 'fixtures'
SEED_STORE = LANGUAGE / 'tests' / 'fixtures' / 'stores' / 'seed-5e709ec-remembrance-paused.sqlite'
LEGACY_SOURCE = LANGUAGE / 'examples' / 'remembrance.prm'
INTEROP_FIXTURE = LANGUAGE / 'tests' / 'fixtures' / 'interop' / 'python_endpoint.py'
FOREIGN_SOURCE = 'module main; task main(input: Text) -> Text effects [foreign.call] { return foreign_echo(input); }'
ARGV_TOKEN = '--token=TRACE-TEST-ARGV-TOKEN'
LEAKY_SECRETS = ('TRACE-TEST-URL-TOKEN', 'TRACE-TEST-USERINFO', 'TRACE-TEST-HEADER', 'TRACE-TEST-COOKIE',
                 'TRACE-TEST-SET-COOKIE', 'TRACE-TEST-HYPHEN-KEY', 'TRACE-TEST-BEARER', 'TRACE-TEST-CAMEL')
DERIVE_SOURCE = ('module main; task main(x: Text) -> Text effects [store.write,store.read,model.call] '
                 '{ let a=remember(x); let b=derive(a); return artifact_text(b); }')
ENVELOPE = 'sum-1\nsum\n3,-1,7'


class ReceiptFixture(OfflineProvider):
    """Local fixture adapter: no provider, no network. Its receipt carries argv/env-like fields on purpose."""
    identity = 'trace-test-fixture-v1'

    def derive(self, text, **kw):
        return ProviderResult(text.upper(), {'fixture': True, 'argv': ['/usr/bin/fake-provider', '--flag'],
                                             'env': {'HOME': '/Users/someone', 'SECRET_TOKEN': 'should-not-print'},
                                             'usage': {'tokens': 3}})


class LeakyFixture(OfflineProvider):
    """Receipt fields outside the original exact key list: URL query and userinfo, Cookie/Set-Cookie headers,
    a hyphenated api-key, a bare bearer, a camelCase token. usage.tokens and Content-Type must stay visible."""
    identity = 'trace-test-leaky-v1'

    def derive(self, text, **kw):
        return ProviderResult(text.upper(), {
            'fixture': True,
            'url': 'https://provider.invalid/v1/complete?token=TRACE-TEST-URL-TOKEN',
            'mirror': 'https://user:TRACE-TEST-USERINFO@mirror.invalid/v1',
            'plain_url': 'https://provider.invalid/v1/plain',
            'headers': {'Authorization': 'Bearer TRACE-TEST-HEADER', 'Cookie': 'sid=TRACE-TEST-COOKIE',
                        'Set-Cookie': 'sid=TRACE-TEST-SET-COOKIE', 'Content-Type': 'application/json'},
            'api-key': 'TRACE-TEST-HYPHEN-KEY', 'bearer': 'TRACE-TEST-BEARER', 'accessToken': 'TRACE-TEST-CAMEL',
            'usage': {'tokens': 5, 'model': 'fixture'}})


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inputs(key, expected, tag, *values):
    return json.dumps({'key': key, 'expected': expected,
                       'request': {'$type': 'inventory::Request', 'tag': tag, 'values': list(values)}})


class TraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='primordial-trace-')
        cls.base = Path(cls.temp.name)
        cls.apps = cls.base / 'apps.sqlite'
        cls.uncertain = cls.base / 'uncertain.sqlite'
        cls.legacy = cls.base / 'legacy.sqlite'
        shutil.copyfile(SEED_STORE, cls.legacy)
        caps = ['--capabilities', str(FIXTURES / 'capabilities.json')]
        inventory, worker = str(APPS / 'inventory.prm'), str(APPS / 'worker.prm')
        store = ['--store', str(cls.apps)]
        for _ in range(2):
            cls.cli('run', inventory, '--input-file', str(FIXTURES / 'inventory-add.json'), *store, '--run-id', 'add-1', *caps)
        for _ in range(2):
            cls.cli('run', inventory, '--input-file', str(FIXTURES / 'inventory-reserve.json'), *store, '--run-id', 'reserve-1', *caps)
        cls.err_run = cls.cli_json('run', inventory, '--inputs', inputs('warehouse', 2, 'Reserve', 100), *store, '--run-id', 'err-1', *caps)
        cls.bad_run = cls.cli_json('run', inventory, '--inputs', inputs('warehouse', 'two', 'Read'), *store, '--run-id', 'bad-1', *caps, expect=1)
        cls.paused_run = cls.cli_json('run', inventory, '--inputs', inputs('warehouse', 2, 'Add', 3), *store, '--run-id', 'add-paused', *caps)
        cls.cli('run', worker, '--entry', 'enqueue', '--input-file', str(FIXTURES / 'enqueue.json'), *store, '--run-id', 'enqueue-1', *caps)
        first = cls.cli_json('run', worker, '--input-file', str(FIXTURES / 'worker.json'), *store, '--run-id', 'worker-1', *caps)
        assert first['status'] == 'paused', first
        cls.worker_paused = cls.cli_json('trace', *store, '--run-id', 'worker-1', '--source', worker)
        for _ in range(2):
            cls.worker_final = cls.cli_json('run', worker, '--input-file', str(FIXTURES / 'worker.json'), *store, '--run-id', 'worker-1', *caps)
        # Uncertain run exactly as test_runtime_v1 produces it: the receipt is lost after the provider answered.
        program = check_source(DERIVE_SOURCE, intrinsics=runtime_intrinsics())
        grants = Capabilities.unrestricted_names(['store.write', 'store.read', 'model.call'])

        def lose_receipt(phase, address):
            if phase == 'after_response':
                raise RuntimeError('simulated receipt loss')
        try:
            execute_general(program, {'x': 'hello uncertain'}, cls.uncertain, 'lost', grants, adapter=ReceiptFixture(), fault=lose_receipt)
            raise AssertionError('fault injection did not produce an uncertain run')
        except Diagnostic as exc:
            assert exc.code == 'E_EFFECT_UNCERTAIN', exc.code
        cls.ok_run = execute_general(program, {'x': 'hello receipt'}, cls.uncertain, 'ok', grants, adapter=ReceiptFixture())
        cls.leaky_run = execute_general(program, {'x': 'hello leaky'}, cls.uncertain, 'leaky', grants, adapter=LeakyFixture())
        # Uncertain foreign run: a real python-transport endpoint whose argv carries a token-like argument; the
        # observation is lost after the endpoint answered, so the intent (with its endpoint descriptor) remains.
        cls.foreign = cls.base / 'foreign.sqlite'
        cls.registry = Registry([{'name': 'foreign_echo', 'params': ['Text'], 'result': 'Text', 'revision': 'trace-test-v1',
                                  'transport': 'python', 'argv': [sys.executable, str(INTEROP_FIXTURE), str(cls.base / 'foreign-marker'), ARGV_TOKEN]}])
        foreign_program = check_source(FOREIGN_SOURCE, intrinsics=runtime_intrinsics(cls.registry))
        try:
            execute_general(foreign_program, {'input': 'hello foreign'}, cls.foreign, 'f-lost', Capabilities({'foreign.call': ['foreign_echo']}),
                            foreign_registry=cls.registry, fault=lose_receipt)
            raise AssertionError('fault injection did not produce an uncertain foreign run')
        except Diagnostic as exc:
            assert exc.code == 'E_EFFECT_UNCERTAIN', exc.code
        cls.hashes = {p: sha256(p) for p in (cls.apps, cls.uncertain, cls.legacy, cls.foreign)}
        cls.listing = sorted(os.listdir(cls.base))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    @classmethod
    def cli(cls, *args, expect=0):
        env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
        env['PYTHONPATH'] = str(LANGUAGE)
        process = subprocess.run([sys.executable, '-m', 'primordial', *args], cwd=cls.base, env=env,
                                 capture_output=True, text=True, timeout=120)
        assert process.returncode == expect, (args, process.stdout, process.stderr)
        return process.stdout

    @classmethod
    def cli_json(cls, *args, expect=0):
        return json.loads(cls.cli(*args, '--json', expect=expect))

    def trace(self, store, run, *extra, expect=0):
        return self.cli_json('trace', '--store', str(store), '--run-id', run, *extra, expect=expect)

    def rows(self, store, sql, *args):
        db = sqlite3.connect(str(store))
        try:
            return db.execute(sql, args).fetchall()
        finally:
            db.close()

    def assert_unchanged(self):
        for path, before in self.hashes.items():
            self.assertEqual(before, sha256(path), str(path) + ' changed')
        self.assertEqual(self.listing, sorted(os.listdir(self.base)), 'tracing created a file')

    # ----------------------------------------------------------- read-only

    def test_trace_reads_only_and_never_creates_a_store(self):
        for store, run in ((self.apps, 'add-1'), (self.apps, 'worker-1'), (self.uncertain, 'lost'), (self.legacy, 'remembrance')):
            text = self.cli('trace', '--store', str(store), '--run-id', run)
            self.assertIn('mode=ro', text)
            trace = self.trace(store, run)
            self.assertEqual('ro', trace['store']['mode'])
            self.assertEqual(self.hashes[store], trace['store']['file_sha256'])
        self.assert_unchanged()
        missing = self.base / 'never-created.sqlite'
        error = self.trace(missing, 'x', expect=1)
        self.assertEqual('E_HOST_IO', error['diagnostic']['code'])
        self.assertFalse(missing.exists())
        self.assertEqual('E_RUN_MISSING', self.trace(self.apps, 'nope', expect=1)['diagnostic']['code'])
        self.assertEqual('E_RUN_MISSING', self.trace(self.legacy, 'nope', expect=1)['diagnostic']['code'])
        self.assert_unchanged()

    # ----------------------------------------------------------- status per run

    def test_paused_then_complete_inventory_runs(self):
        self.assertEqual('paused', self.paused_run['status'])
        paused = self.trace(self.apps, 'add-paused')
        self.assertEqual('paused', paused['status'])
        self.assertIsNone(paused['run']['result'])
        self.assertEqual(['state_version', 'state_get', 'state_version', 'state_put', 'checkpoint'], [c['op'] for c in paused['calls']])
        self.assertTrue(all(c['state'] == 'complete' for c in paused['calls']))
        self.assertEqual([], paused['uncertain'])
        self.assertIn('status: paused', self.cli('trace', '--store', str(self.apps), '--run-id', 'add-paused'))
        complete = self.trace(self.apps, 'add-1')
        self.assertEqual(('complete', 'ok'), (complete['status'], complete['outcome']))
        result = complete['run']['result']
        self.assertEqual(('variant', 'Ok'), (result['kind'], result['tag']))
        snapshot = result['values'][0]
        self.assertEqual('inventory::Snapshot', snapshot['type'])
        self.assertEqual({'kind': 'i64', 'value': 12}, snapshot['fields']['stock'])
        self.assertEqual({'kind': 'i64', 'value': 1}, snapshot['fields']['version'])
        self.assertNotIn('text', snapshot['fields']['key'], 'Text values are summarized, not printed, by default')
        self.assertEqual(['expected', 'key', 'request'], complete['run']['identity']['inputs']['keys'])
        self.assertNotIn('value', complete['run']['identity']['inputs'])
        self.assertEqual('extractive-stub-v1', complete['run']['identity']['adapter'])
        self.assertEqual(self.rows(self.apps, "select count(*) from g_events where run='add-1'")[0][0], len(complete['calls']))
        self.assert_unchanged()

    def test_error_runs_from_diagnostic_and_from_outcome(self):
        self.assertEqual('E_INPUT_TYPE', self.bad_run['diagnostic']['code'])
        bad = self.trace(self.apps, 'bad-1')
        self.assertEqual('error', bad['status'])
        self.assertEqual([], bad['calls'])
        self.assertIsNone(bad['run']['result'])
        self.assertIn('records no diagnostic', bad['status_reason'])
        self.assertEqual(1, self.rows(self.apps, "select count(*) from g_runs where id='bad-1'")[0][0])
        self.assertEqual(['insufficient stock'], self.err_run['result']['values'])
        err = self.trace(self.apps, 'err-1')
        self.assertEqual(('complete', 'error'), (err['status'], err['outcome']))
        self.assertEqual([{'kind': 'reason', 'text': 'insufficient stock'}], err['run']['result']['values'])
        self.assertEqual(['state_version', 'state_get', 'state_version'], [c['op'] for c in err['calls']])
        self.assertIn('status: complete (error)', self.cli('trace', '--store', str(self.apps), '--run-id', 'err-1'))
        self.assert_unchanged()

    def test_uncertain_run_is_marked_and_left_untouched(self):
        trace = self.trace(self.uncertain, 'lost')
        self.assertEqual('uncertain', trace['status'])
        self.assertEqual(1, len(trace['uncertain']))
        self.assertEqual(['complete', 'UNCERTAIN'], [c['state'] for c in trace['calls']])
        marked = trace['calls'][1]
        self.assertEqual('derive', marked['op'])
        self.assertEqual(trace['uncertain'][0], marked['address'])
        self.assertEqual('trace-test-fixture-v1', marked['intent']['adapter'])
        self.assertIsNone(marked['result'])
        self.assertIn('no automatic retry', marked['note'])
        self.assertIn('UNCERTAIN derive', self.cli('trace', '--store', str(self.uncertain), '--run-id', 'lost'))
        self.assertEqual([], trace['provider_receipts'])
        intents = self.rows(self.uncertain, "select address, identity from g_intents where run='lost'")
        self.assertEqual(1, len(intents))
        self.assert_unchanged()
        program = check_source(DERIVE_SOURCE, intrinsics=runtime_intrinsics())
        with self.assertRaises(Diagnostic) as caught:
            execute_general(program, {'x': 'hello uncertain'}, self.uncertain, 'lost',
                            Capabilities.unrestricted_names(['store.write', 'store.read', 'model.call']), adapter=ReceiptFixture())
        self.assertEqual('E_EFFECT_UNCERTAIN', caught.exception.code, 'tracing must not have cleared the intent')
        self.assertEqual(intents, self.rows(self.uncertain, "select address, identity from g_intents where run='lost'"))
        self.hashes[self.uncertain] = sha256(self.uncertain)

    # ----------------------------------------------------------- scoping and hiding

    def test_output_is_scoped_to_one_run(self):
        enqueue = self.trace(self.apps, 'enqueue-1')
        worker = self.trace(self.apps, 'worker-1')
        ok = self.trace(self.uncertain, 'ok')
        lost = self.trace(self.uncertain, 'lost')
        envelope_id = self.rows(self.apps, "select result from g_events where run='enqueue-1' and op='remember'")[0][0]
        envelope_id = json.loads(envelope_id)['id']
        output_id = self.rows(self.apps, "select artifact from g_outbox where run='worker-1'")[0][0]
        self.assertEqual([envelope_id], [a['id'] for a in enqueue['artifacts']])
        self.assertEqual(sorted([envelope_id, output_id]), [a['id'] for a in worker['artifacts']])
        self.assertNotIn(output_id, json.dumps(enqueue))
        self.assertEqual([], enqueue['outbox'])
        self.assertEqual(1, len(worker['outbox']))
        self.assertEqual(output_id, worker['outbox'][0]['artifact'])
        for run, trace in (('enqueue-1', enqueue), ('worker-1', worker)):
            rows = self.rows(self.apps, 'select address from g_events where run=? order by rowid', run)
            self.assertEqual([r[0] for r in rows], [c['address'] for c in trace['calls']])
        derived = json.loads(self.rows(self.uncertain, "select result from g_events where run='ok' and op='derive'")[0][0])['id']
        self.assertIn(derived, json.dumps(ok))
        self.assertNotIn(derived, json.dumps(lost))
        self.assertEqual(1, len(ok['provider_receipts']))
        self.assertEqual([], lost['provider_receipts'])
        self.assertNotIn('g_state', json.dumps(worker))
        self.assert_unchanged()

    def test_bodies_hidden_unless_requested(self):
        hidden = self.cli('trace', '--store', str(self.apps), '--run-id', 'worker-1', '--json')
        self.assertNotIn('3,-1,7', hidden)
        self.assertNotIn('sum-1:9', hidden)
        trace = json.loads(hidden)
        for artifact in trace['artifacts']:
            self.assertEqual('ok', artifact['integrity'])
            self.assertIn('bytes', artifact)
            self.assertNotIn('text', artifact)
        self.assertNotIn('text', trace['outbox'][0])
        self.assertEqual(7, trace['outbox'][0]['bytes'])
        self.assertNotIn('value', trace['run']['identity']['inputs'])
        shown = self.trace(self.apps, 'worker-1', '--show-bodies')
        texts = {a['text'] for a in shown['artifacts']}
        self.assertEqual({ENVELOPE, 'sum-1:9'}, texts)
        self.assertEqual('sum-1:9', shown['outbox'][0]['text'])
        self.assertEqual({'expected': 1, 'queue': 'jobs'}, shown['run']['identity']['inputs']['value'])
        self.assertIn('--show-bodies', hidden)
        self.assert_unchanged()

    def test_receipts_redacted_unless_requested(self):
        default = self.cli('trace', '--store', str(self.uncertain), '--run-id', 'ok', '--json')
        self.assertNotIn('/usr/bin/fake-provider', default)
        self.assertNotIn('should-not-print', default)
        self.assertNotIn('/Users/someone', default)
        receipt = json.loads(default)['provider_receipts'][0]
        self.assertEqual(['argv', 'env'], receipt['redacted_fields'])
        self.assertEqual({'$redacted': 'argv'}, receipt['body']['argv'])
        self.assertEqual({'tokens': 3}, receipt['body']['usage'])
        shown = self.trace(self.uncertain, 'ok', '--show-receipts')
        body = shown['provider_receipts'][0]['body']
        self.assertEqual(['/usr/bin/fake-provider', '--flag'], body['argv'])
        self.assertEqual('should-not-print', body['env']['SECRET_TOKEN'])
        self.assertEqual(receipt['sha256'], shown['provider_receipts'][0]['sha256'])
        self.assertEqual(('complete', 'value'), (shown['status'], shown['outcome']))
        self.assert_unchanged()

    def test_credential_like_receipt_fields_redacted_unless_requested(self):
        default = self.cli('trace', '--store', str(self.uncertain), '--run-id', 'leaky', '--json')
        for secret in LEAKY_SECRETS:
            self.assertNotIn(secret, default)
        receipt = json.loads(default)['provider_receipts'][0]
        body = receipt['body']
        self.assertEqual('https://provider.invalid/v1/complete?$redacted', body['url'])
        self.assertEqual('https://$redacted@mirror.invalid/v1', body['mirror'])
        self.assertEqual('https://provider.invalid/v1/plain', body['plain_url'], 'a URL without query or userinfo is kept')
        self.assertEqual({'$redacted': 'Cookie'}, body['headers']['Cookie'])
        self.assertEqual({'$redacted': 'Set-Cookie'}, body['headers']['Set-Cookie'])
        self.assertEqual({'$redacted': 'Authorization'}, body['headers']['Authorization'])
        self.assertEqual('application/json', body['headers']['Content-Type'])
        self.assertEqual({'$redacted': 'api-key'}, body['api-key'])
        self.assertEqual({'$redacted': 'bearer'}, body['bearer'])
        self.assertEqual({'$redacted': 'accessToken'}, body['accessToken'])
        self.assertEqual({'tokens': 5, 'model': 'fixture'}, body['usage'], 'a token count is not a token')
        self.assertEqual(['Authorization', 'Cookie', 'Set-Cookie', 'accessToken', 'api-key', 'bearer', 'mirror:query', 'url:query'],
                         receipt['redacted_fields'])
        shown = self.trace(self.uncertain, 'leaky', '--show-receipts')
        full = shown['provider_receipts'][0]['body']
        self.assertEqual('https://provider.invalid/v1/complete?token=TRACE-TEST-URL-TOKEN', full['url'])
        self.assertEqual('sid=TRACE-TEST-COOKIE', full['headers']['Cookie'])
        self.assertEqual('TRACE-TEST-HYPHEN-KEY', full['api-key'])
        self.assertEqual(receipt['sha256'], shown['provider_receipts'][0]['sha256'])
        self.assert_unchanged()

    def test_unreceipted_intent_endpoint_redacted_unless_requested(self):
        interpreter = str(Path(sys.executable).resolve())
        default = self.cli('trace', '--store', str(self.foreign), '--run-id', 'f-lost', '--json')
        for secret in (ARGV_TOKEN, sys.executable, interpreter, str(INTEROP_FIXTURE), str(INTEROP_FIXTURE.resolve()), str(self.base / 'foreign-marker')):
            self.assertNotIn(secret, default, 'argv elements must not appear by default (the store path itself is the one the caller passed)')
        trace = json.loads(default)
        self.assertEqual('uncertain', trace['status'])
        self.assertEqual(1, len(trace['calls']))
        call = trace['calls'][0]
        self.assertEqual(('UNCERTAIN', 'foreign_echo'), (call['state'], call['op']))
        self.assertEqual('foreign', call['intent']['kind'])
        endpoint = call['intent']['endpoint']
        self.assertEqual({'$redacted': 'argv'}, endpoint['argv'])
        self.assertEqual({'$redacted': 'files'}, endpoint['files'])
        self.assertEqual(('foreign_echo', 'python', 'trace-test-v1', ['Text'], 'Text'),
                         (endpoint['name'], endpoint['transport'], endpoint['revision'], endpoint['params'], endpoint['result']))
        self.assertEqual(['argv', 'files'], call['intent_redacted_fields'])
        self.assertIn('unreceipted intents', trace['visibility']['receipts'])
        text = self.cli('trace', '--store', str(self.foreign), '--run-id', 'f-lost')
        self.assertNotIn(ARGV_TOKEN, text)
        self.assertNotIn(interpreter, text)
        self.assertIn('UNCERTAIN foreign_echo', text)
        self.assertIn('endpoint=foreign_echo/python', text)
        self.assertNotIn(ARGV_TOKEN, self.cli('trace', '--store', str(self.foreign), '--run-id', 'f-lost', '--show-bodies', '--json'),
                         '--show-bodies reveals user data, not host endpoints')
        shown = self.trace(self.foreign, 'f-lost', '--show-receipts')
        full = shown['calls'][0]['intent']['endpoint']
        self.assertEqual([interpreter, str(INTEROP_FIXTURE.resolve()), str(self.base / 'foreign-marker'), ARGV_TOKEN], full['argv'])
        self.assertEqual(sorted([interpreter, str(INTEROP_FIXTURE.resolve())]), sorted(full['files']))
        self.assertNotIn('intent_redacted_fields', shown['calls'][0])
        intents = self.rows(self.foreign, "select address, identity from g_intents where run='f-lost'")
        self.assertEqual(1, len(intents))
        self.assertIn(ARGV_TOKEN, intents[0][1], 'the stored intent is untouched; only the view is redacted')
        self.assert_unchanged()

    # ----------------------------------------------------------- WAL-mode stores

    def wal_copy(self, directory):
        """A WAL-mode copy of the apps store without side files: a store copied or shipped without them."""
        store = directory / 'apps.sqlite'
        shutil.copyfile(self.apps, store)
        db = sqlite3.connect(str(store), isolation_level=None)
        try:
            self.assertEqual('wal', db.execute('PRAGMA journal_mode=wal').fetchone()[0])
        finally:
            db.close()
        for suffix in ('-wal', '-shm'):
            side = directory / ('apps.sqlite' + suffix)
            if side.exists():  # a persistent-WAL SQLite build keeps them after the last close
                if suffix == '-wal':
                    self.assertEqual(0, side.stat().st_size)
                side.unlink()
        self.assertEqual(['apps.sqlite'], sorted(os.listdir(directory)))
        return store

    def test_wal_store_traced_without_side_files_even_in_a_read_only_directory(self):
        reference = self.trace(self.apps, 'add-1')
        self.assertEqual(('ro', 'rollback'), (reference['store']['mode'], reference['store']['journal']))
        with tempfile.TemporaryDirectory(prefix='primordial-trace-wal-') as scratch:
            directory = Path(scratch)
            store = self.wal_copy(directory)
            before = sha256(store)
            trace = self.trace(store, 'add-1')
            self.assertEqual(('ro-immutable', 'wal'), (trace['store']['mode'], trace['store']['journal']))
            self.assertNotIn('side_files_created', trace['store'])
            self.assertEqual((reference['status'], reference['run'], reference['calls']), (trace['status'], trace['run'], trace['calls']))
            self.assertTrue(any('immutable=1' in note for note in trace['notes']), trace['notes'])
            self.assertEqual(['apps.sqlite'], sorted(os.listdir(directory)), 'tracing a WAL store must not create -wal/-shm')
            self.assertEqual(before, sha256(store))
            self.assertIn('mode=ro-immutable', self.cli('trace', '--store', str(store), '--run-id', 'add-1'))
            self.assertEqual(['apps.sqlite'], sorted(os.listdir(directory)))
            if os.geteuid() != 0:
                os.chmod(directory, 0o555)
                try:
                    again = self.trace(store, 'add-1')
                    self.assertEqual(('ro-immutable', reference['calls']), (again['store']['mode'], again['calls']))
                    self.assertEqual(['apps.sqlite'], sorted(os.listdir(directory)))
                finally:
                    os.chmod(directory, 0o755)
            self.assertEqual(before, sha256(store))
        self.assert_unchanged()

    def test_wal_store_with_live_writer_or_uncheckpointed_frames_is_read_under_locks(self):
        reference = self.trace(self.apps, 'add-1')
        with tempfile.TemporaryDirectory(prefix='primordial-trace-wal-live-') as scratch:
            directory = Path(scratch)
            store = self.wal_copy(directory)
            frames = directory / 'frames'
            writer = sqlite3.connect(str(store), isolation_level=None)
            try:
                writer.execute('PRAGMA wal_autocheckpoint=0')
                writer.execute('CREATE TABLE _scratch(x)')
                writer.execute('BEGIN IMMEDIATE')
                writer.execute('INSERT INTO _scratch VALUES (1)')
                self.assertEqual(['apps.sqlite', 'apps.sqlite-shm', 'apps.sqlite-wal'], sorted(os.listdir(directory)))
                live = self.trace(store, 'add-1')
                self.assertEqual(('ro', 'wal'), (live['store']['mode'], live['store']['journal']), 'a live WAL index is used under locks')
                self.assertNotIn('side_files_created', live['store'])
                self.assertEqual(reference['calls'], live['calls'])
                self.assertEqual(['apps.sqlite', 'apps.sqlite-shm', 'apps.sqlite-wal'], sorted(os.listdir(directory)))
                writer.execute('COMMIT')
                # Committed frames sit in the -wal (autocheckpoint off); copy store and -wal, but not the index.
                frames.mkdir()
                shutil.copyfile(store, frames / 'apps.sqlite')
                shutil.copyfile(directory / 'apps.sqlite-wal', frames / 'apps.sqlite-wal')
                self.assertGreater((frames / 'apps.sqlite-wal').stat().st_size, 0)
            finally:
                writer.close()
            if os.geteuid() != 0:
                os.chmod(frames, 0o555)
                try:
                    error = self.trace(frames / 'apps.sqlite', 'add-1', expect=1)
                    self.assertEqual('E_HOST_IO', error['diagnostic']['code'])
                    self.assertIn('-shm index', error['diagnostic']['message'])
                    self.assertEqual(['apps.sqlite', 'apps.sqlite-wal'], sorted(os.listdir(frames)))
                finally:
                    os.chmod(frames, 0o755)
            created = self.trace(frames / 'apps.sqlite', 'add-1')
            self.assertEqual('ro', created['store']['mode'])
            self.assertEqual(['apps.sqlite-shm'], created['store']['side_files_created'])
            self.assertTrue(any('apps.sqlite-shm' in note for note in created['notes']), created['notes'])
            self.assertEqual(reference['calls'], created['calls'])
            self.assertEqual(['apps.sqlite', 'apps.sqlite-shm', 'apps.sqlite-wal'], sorted(os.listdir(frames)))
        self.assert_unchanged()

    # ----------------------------------------------------------- source mapping

    def line_of(self, path, needle):
        lines = Path(path).read_text().split('\n')
        matches = [i + 1 for i, line in enumerate(lines) if needle in line]
        self.assertEqual(1, len(matches), needle)
        return matches[0]

    def test_source_mapping_resolves_and_refuses_mismatch(self):
        worker = APPS / 'worker.prm'
        trace = self.trace(self.apps, 'worker-1', '--source', str(worker), '--root', str(APPS))
        self.assertEqual('matched', trace['source']['status'])
        by_op = {}
        for call in trace['calls']:
            by_op.setdefault(call['op'], []).append(call)
        expectations = {'mailbox_receive': 'mailbox_receive(queue, expected)', 'artifact_text': 'let text = artifact_text(source);',
                        'remember': 'let output = remember(text);', 'publish': 'let publication = publish(output);'}
        for op, needle in expectations.items():
            site = by_op[op][0]['source']
            self.assertEqual('worker', site['module'])
            self.assertEqual(self.line_of(worker, needle), site['line'])
            self.assertIn(needle, site['text'])
            line = worker.read_text().split('\n')[site['line'] - 1]
            self.assertTrue(line[site['column'] - 1:].startswith(op), (op, site))
        self.assertEqual(self.line_of(worker, 'let received = checkpoint();'), by_op['checkpoint'][0]['source']['line'])
        self.assertEqual(self.line_of(worker, 'let pause = checkpoint();'), by_op['checkpoint'][1]['source']['line'])
        self.assertEqual([], by_op['mailbox_receive'][0]['source']['stack'])
        stack = by_op['remember'][0]['source']['stack']
        self.assertEqual(1, len(stack))
        self.assertEqual(self.line_of(worker, 'Ok(value) => emit(job.id, "complete"'), stack[0]['line'])
        self.assertEqual(self.worker_paused['calls'][0]['source'], by_op['mailbox_receive'][0]['source'])
        text = self.cli('trace', '--store', str(self.apps), '--run-id', 'worker-1', '--source', str(worker))
        self.assertIn('worker:%d:' % self.line_of(worker, 'let output = remember(text);'), text)
        self.assertIn('called from worker:', text)
        other = self.trace(self.apps, 'worker-1', '--source', str(APPS / 'inventory.prm'))
        self.assertEqual('mismatch', other['source']['status'])
        self.assertEqual('source does not match this run', other['source']['message'])
        self.assertTrue(all('source' not in c for c in other['calls']))
        self.assertIn('source does not match this run', self.cli('trace', '--store', str(self.apps), '--run-id', 'worker-1', '--source', str(APPS / 'inventory.prm')))
        with tempfile.TemporaryDirectory(prefix='primordial-trace-edited-') as scratch:
            edited = Path(scratch)
            shutil.copyfile(APPS / 'apputil.prm', edited / 'apputil.prm')
            (edited / 'worker.prm').write_text(worker.read_text() + '\n# one more comment changes the closure\n')
            changed = self.trace(self.apps, 'worker-1', '--source', str(edited / 'worker.prm'))
            self.assertEqual('mismatch', changed['source']['status'])
            self.assertTrue(all('source' not in c for c in changed['calls']))
            self.assertEqual('E_IMPORT', self.trace(self.apps, 'worker-1', '--source', str(edited / 'absent.prm'), expect=1)['diagnostic']['code'], 'the loader reports a missing entry source the same way run does')
        self.assert_unchanged()

    def test_legacy_fixture_traces_by_step(self):
        trace = self.trace(self.legacy, 'remembrance')
        self.assertEqual((1, 'primordial-core-1'), (trace['store']['schema'], trace['store']['format']))
        self.assertEqual('paused', trace['status'])
        self.assertEqual([0, 1, 2, 3], [c['index'] for c in trace['calls']])
        self.assertEqual(['Artifact<Text>', 'Artifact<Text>', 'Recovery<Text>', 'Unit'], [c['result_type'] for c in trace['calls']])
        self.assertEqual('complete', trace['calls'][1]['effect'])
        self.assertEqual([], trace['uncertain'])
        self.assertEqual(2, len(trace['artifacts']))
        self.assertTrue(all(a['integrity'] == 'ok' for a in trace['artifacts']))
        self.assertTrue(all('text' not in a for a in trace['artifacts']))
        self.assertEqual('0.1.0', trace['run']['identity']['semantics'])
        mapped = self.trace(self.legacy, 'remembrance', '--source', str(LEGACY_SOURCE))
        self.assertEqual('matched', mapped['source']['status'])
        self.assertEqual(8, mapped['source']['total_steps'])
        self.assertEqual(['remember', 'derive', 'compact', 'checkpoint'], [c['op'] for c in mapped['calls']])
        self.assertEqual([3, 4, 5, 6], [c['source']['line'] for c in mapped['calls']])
        self.assertEqual('checkpoint;', mapped['calls'][3]['source']['text'])
        self.assertEqual('paused', mapped['status'])
        wrong = self.trace(self.legacy, 'remembrance', '--source', str(LANGUAGE / 'tests' / 'fixtures' / 'legacy-5e709ec.prm'))
        self.assertEqual('mismatch', wrong['source']['status'])
        self.assertTrue(all('source' not in c for c in wrong['calls']))
        general = self.trace(self.legacy, 'remembrance', '--source', str(APPS / 'worker.prm'))
        self.assertEqual('mismatch', general['source']['status'])
        self.assertEqual(sha256(SEED_STORE), sha256(self.legacy), 'fixture copy must be byte-identical to the tracked fixture')
        self.assert_unchanged()


if __name__ == '__main__':
    unittest.main()
