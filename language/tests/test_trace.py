# SPDX-License-Identifier: AGPL-3.0-or-later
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


def check_source_steps(path):
    """The declared steps of a v0.1 workflow source, as trace_legacy sees them."""
    from primordial.frontend import check
    return check(Path(path).read_text(encoding='utf-8')).steps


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


VENDOR_SECRETS = ('TH-GOOG-1', 'TH-OCP-2', 'TH-ANTH-3', 'TH-OAI-4', 'TH-XAUTH-5', 'TH-SPACE-6', 'TH-TRAIL-7', 'TH-AMZ-8',
                  'TH-CAMEL-9', 'TH-UPPER-10', 'TH-SIG-11', 'TH-URL-12', 'TH-SQUASH-13')


class VendorFixture(OfflineProvider):
    """Receipt keys that escaped the earlier heuristic (trace_revalidation_r1 defect C): vendor API-key header
    spellings, keys with embedded or trailing spaces, an unseparated compound and a URL inside free text."""
    identity = 'trace-test-vendor-v1'

    def derive(self, text, **kw):
        return ProviderResult(text.upper(), {
            'fixture': True, 'usage': {'tokens': 2}, 'model': 'fixture', 'idempotency_key': 'not-a-secret-but-a-key-name',
            'headers': {'x-goog-api-key': 'TH-GOOG-1', 'Ocp-Apim-Subscription-Key': 'TH-OCP-2', 'anthropic-api-key': 'TH-ANTH-3',
                        'openai-api-key': 'TH-OAI-4', 'X-Auth-Token': 'TH-XAUTH-5', 'api key': 'TH-SPACE-6', 'token ': 'TH-TRAIL-7',
                        'X-Amz-Security-Token': 'TH-AMZ-8', 'Content-Type': 'application/json'},
            'apiKey': 'TH-CAMEL-9', 'API_KEY': 'TH-UPPER-10', 'signature': 'TH-SIG-11', 'sessiontoken': 'TH-SQUASH-13',
            'note': 'see https://p.invalid/x?token=TH-URL-12 later'})


PROBE_SECRETS = ('TH2-PASSPHRASE-1', 'TH2-JWT-2', 'TH2-ASSERTION-3', 'TH2-OTP-4', 'TH2-URLKEY-5', 'TH2-URLKEY-6')


class ProbeFixture(OfflineProvider):
    """Receipt keys that escaped the hardened heuristic (tooling_hardening_scrutiny_r1 defect T2): credential names
    holding none of the generic words, and dict keys that are themselves URLs with a query (two collapse to one)."""
    identity = 'trace-test-probe-v1'

    def derive(self, text, **kw):
        return ProviderResult(text.upper(), {
            'fixture': True, 'usage': {'tokens': 2}, 'model': 'fixture',
            'passphrase': 'TH2-PASSPHRASE-1', 'jwt': 'TH2-JWT-2', 'assertion': 'TH2-ASSERTION-3', 'otp': 'TH2-OTP-4',
            'https://k.invalid/?token=TH2-URLKEY-5': 'under-url-key', 'https://k.invalid/?token=TH2-URLKEY-6': 'under-second-url-key'})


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
        # A new durable identity needs a verified lock through the CLI (owner decision 2026-10-27); the locks live
        # in the temporary directory, so the apps directory is not written.
        locks = {}
        for name, program in (('inventory', inventory), ('worker', worker)):
            cls.cli('lock', program, '--root', str(APPS), '--output', str(cls.base / (name + '.lock')))
            locks[program] = ['--lock', str(cls.base / (name + '.lock'))]
        for _ in range(2):
            cls.cli('run', inventory, *locks[inventory], '--input-file', str(FIXTURES / 'inventory-add.json'), *store, '--run-id', 'add-1', *caps)
        for _ in range(2):
            cls.cli('run', inventory, *locks[inventory], '--input-file', str(FIXTURES / 'inventory-reserve.json'), *store, '--run-id', 'reserve-1', *caps)
        cls.err_run = cls.cli_json('run', inventory, *locks[inventory], '--inputs', inputs('warehouse', 2, 'Reserve', 100), *store, '--run-id', 'err-1', *caps)
        # A run that stopped on a host diagnostic after minting its identity: the grants name another resource, so the
        # first state call is E_PERMISSION and the journal keeps the identity row with a NULL result and no call.
        # (A mistyped input no longer serves: since native_revalidation_r1 O1 every argument is validated before
        # the store is opened, so it leaves no row; `mistyped-1` pins that.)
        other = cls.base / 'caps-other.json'
        other.write_text(json.dumps({'grants': {'state.read': ['other'], 'state.write': ['other'], 'store.read': ['default'], 'store.write': ['default']}}))
        cls.bad_run = cls.cli_json('run', inventory, *locks[inventory], '--inputs', inputs('warehouse', 0, 'Read'), *store, '--run-id', 'bad-1', '--capabilities', str(other), expect=1)
        cls.mistyped_run = cls.cli_json('run', inventory, *locks[inventory], '--inputs', inputs('warehouse', 'two', 'Read'), *store, '--run-id', 'mistyped-1', *caps, expect=1)
        cls.paused_run = cls.cli_json('run', inventory, *locks[inventory], '--inputs', inputs('warehouse', 2, 'Add', 3), *store, '--run-id', 'add-paused', *caps)
        cls.cli('run', worker, *locks[worker], '--entry', 'enqueue', '--input-file', str(FIXTURES / 'enqueue.json'), *store, '--run-id', 'enqueue-1', *caps)
        first = cls.cli_json('run', worker, *locks[worker], '--input-file', str(FIXTURES / 'worker.json'), *store, '--run-id', 'worker-1', *caps)
        assert first['status'] == 'paused', first
        cls.worker_paused = cls.cli_json('trace', *store, '--run-id', 'worker-1', '--source', worker)
        for _ in range(2):
            cls.worker_final = cls.cli_json('run', worker, *locks[worker], '--input-file', str(FIXTURES / 'worker.json'), *store, '--run-id', 'worker-1', *caps)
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
        cls.vendor_run = execute_general(program, {'x': 'hello vendor'}, cls.uncertain, 'vendor', grants, adapter=VendorFixture())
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

    def cli_process(self, *args):
        """The raw process, for asserting on stderr (a traceback is never an acceptable refusal)."""
        env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
        env['PYTHONPATH'] = str(LANGUAGE)
        return subprocess.run([sys.executable, '-m', 'primordial', *args], cwd=self.base, env=env, capture_output=True, text=True, timeout=120)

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
        self.assertEqual('E_PERMISSION', self.bad_run['diagnostic']['code'])
        self.assertEqual('E_INPUT_TYPE', self.mistyped_run['diagnostic']['code'])
        self.assertEqual('E_RUN_MISSING', self.trace(self.apps, 'mistyped-1', expect=1)['diagnostic']['code'], 'a mistyped input mints no identity')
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
        self.assertIn('retried on the next run', marked['note'])
        self.assertIn('UNCERTAIN derive', self.cli('trace', '--store', str(self.uncertain), '--run-id', 'lost'))
        self.assertEqual([], trace['provider_receipts'])
        intents = self.rows(self.uncertain, "select address, identity from g_intents where run='lost'")
        self.assertEqual(1, len(intents))
        self.assert_unchanged()
        program = check_source(DERIVE_SOURCE, intrinsics=runtime_intrinsics())
        # Tracing must not have touched the intent: a run on a copy of the traced store finds it
        # and retries the model call once (retry at restart, 2026-11-04), so the row keeps its
        # address and counts attempt 2. The shared store itself stays as traced.
        scratch = tempfile.mkdtemp(prefix='primordial-trace-resume-')
        copy = Path(scratch) / 'uncertain-resumed.sqlite'
        shutil.copyfile(self.uncertain, copy)
        resumed = execute_general(program, {'x': 'hello uncertain'}, copy, 'lost',
                                  Capabilities.unrestricted_names(['store.write', 'store.read', 'model.call']), adapter=ReceiptFixture())
        self.assertEqual('complete', resumed['status'])
        after = self.rows(copy, "select address, identity from g_intents where run='lost' order by rowid")
        self.assertEqual(intents, after[:1], 'the original intent row is never rewritten')
        self.assertEqual([intents[0][0] + '/retry/2'], [row[0] for row in after[1:]])
        self.assertEqual(2, json.loads(after[1][1])['attempt'])
        self.assertEqual(1, len(self.rows(copy, "select address from g_provider_receipts where run='lost'")))
        shutil.rmtree(scratch)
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

    # ----------------------------------------------------------- hardening (trace_revalidation_r1 low findings)

    def test_vendor_api_key_headers_and_embedded_urls_redacted_unless_requested(self):
        default = self.cli('trace', '--store', str(self.uncertain), '--run-id', 'vendor', '--json')
        for secret in VENDOR_SECRETS:
            self.assertNotIn(secret, default, secret)
        receipt = json.loads(default)['provider_receipts'][0]
        body = receipt['body']
        for key in ('x-goog-api-key', 'Ocp-Apim-Subscription-Key', 'anthropic-api-key', 'openai-api-key', 'X-Auth-Token',
                    'api key', 'token ', 'X-Amz-Security-Token'):
            self.assertEqual({'$redacted': key}, body['headers'][key], key)
        self.assertEqual('application/json', body['headers']['Content-Type'])
        for key in ('apiKey', 'API_KEY', 'signature', 'sessiontoken'):
            self.assertEqual({'$redacted': key}, body[key], key)
        self.assertEqual('see https://p.invalid/x?$redacted later', body['note'], 'a URL inside free text loses its query')
        self.assertEqual({'tokens': 2}, body['usage'], 'a token count is not a token')
        self.assertEqual('fixture', body['model'])
        self.assertEqual('not-a-secret-but-a-key-name', body['idempotency_key'], 'the documented exception stays visible')
        self.assertEqual(sorted(['API_KEY', 'Ocp-Apim-Subscription-Key', 'X-Amz-Security-Token', 'X-Auth-Token', 'anthropic-api-key', 'api key',
                                 'apiKey', 'note:query', 'openai-api-key', 'sessiontoken', 'signature', 'token ', 'x-goog-api-key']),
                         receipt['redacted_fields'])
        text = self.cli('trace', '--store', str(self.uncertain), '--run-id', 'vendor')
        for secret in VENDOR_SECRETS:
            self.assertNotIn(secret, text)
        shown = self.trace(self.uncertain, 'vendor', '--show-receipts')
        full = json.dumps(shown['provider_receipts'][0]['body'])
        for secret in VENDOR_SECRETS:
            self.assertIn(secret, full)
        self.assertEqual(receipt['sha256'], shown['provider_receipts'][0]['sha256'])
        # The unreceipted intent keeps its idempotency_key (the runtime's own digest), as design/trace.md decision 7 says.
        intent = self.trace(self.uncertain, 'lost')['calls'][1]['intent']
        self.assertRegex(intent['idempotency_key'], '^[0-9a-f]{64}$')
        self.assert_unchanged()

    def test_wrong_type_identity_rows_are_e_journal_not_tracebacks(self):
        with tempfile.TemporaryDirectory(prefix='primordial-trace-tamper-') as scratch:
            cases = [(self.apps, 'add-1', 'g_runs', "UPDATE g_runs SET identity=? WHERE id='add-1'", 'run identity'),
                     (self.uncertain, 'lost', 'g_intents', "UPDATE g_intents SET identity=? WHERE run='lost'", 'intent identity')]
            for store, run, table, sql, what in cases:
                for value in ('"s"', '[]', '7', 'null'):
                    with self.subTest(table=table, value=value):
                        copy = Path(scratch) / f'{table}-{len(value)}.sqlite'
                        shutil.copyfile(store, copy)
                        db = sqlite3.connect(str(copy))
                        db.execute(sql, (value,))
                        db.commit()
                        db.close()
                        process = self.cli_process('trace', '--store', str(copy), '--run-id', run, '--json')
                        self.assertEqual(1, process.returncode)
                        self.assertEqual('', process.stderr, 'a tampered row must not surface as a Python traceback')
                        diagnostic = json.loads(process.stdout)['diagnostic']
                        self.assertEqual('E_JOURNAL', diagnostic['code'])
                        self.assertIn('Malformed ' + what, diagnostic['message'])
                        self.assertIn('expected a JSON object', diagnostic['message'])
        self.assert_unchanged()

    def test_null_text_columns_are_e_journal_not_tracebacks(self):
        """The schema leaves address/receipt_id/artifact nullable inside composite keys; a SQL NULL there must be the
        same E_JOURNAL as any malformed row, not a TypeError while the diagnostic message is built (scrutiny T1)."""
        with tempfile.TemporaryDirectory(prefix='primordial-trace-null-') as scratch:
            cases = [(self.apps, 'add-1', 'general receipt', 'address',
                      "UPDATE g_events SET address=NULL WHERE run='add-1' AND rowid=(SELECT MIN(rowid) FROM g_events WHERE run='add-1')"),
                     (self.uncertain, 'lost', 'intent', 'address', "UPDATE g_intents SET address=NULL WHERE run='lost'"),
                     (self.uncertain, 'ok', 'provider receipt', 'address', "UPDATE g_provider_receipts SET address=NULL WHERE run='ok'"),
                     (self.uncertain, 'ok', 'reconciliation', 'receipt_id',
                      "INSERT INTO g_reconciliations VALUES (NULL,'ok',(SELECT address FROM g_events WHERE run='ok' AND op='derive'),'{}')"),
                     (self.uncertain, 'ok', 'reconciliation', 'address', "INSERT INTO g_reconciliations VALUES ('rid-null','ok',NULL,'{}')"),
                     (self.apps, 'worker-1', 'outbox entry', 'artifact', "UPDATE g_outbox SET artifact=NULL WHERE run='worker-1'")]
            for index, (store, run, what, column, sql) in enumerate(cases):
                with self.subTest(what=what, column=column):
                    copy = Path(scratch) / f'null-{index}.sqlite'
                    shutil.copyfile(store, copy)
                    db = sqlite3.connect(str(copy))
                    self.assertGreaterEqual(db.execute(sql).rowcount, 1, 'the tamper must hit a row')
                    db.commit()
                    db.close()
                    for view in (('--json',), ()):
                        process = self.cli_process('trace', '--store', str(copy), '--run-id', run, *view)
                        self.assertEqual(1, process.returncode)
                        self.assertNotIn('Traceback', process.stderr, 'a tampered row must not surface as a Python traceback')
                        message = 'Malformed ' + what + ': ' + column + ' is not text'
                        if view:
                            self.assertEqual('', process.stderr)
                            diagnostic = json.loads(process.stdout)['diagnostic']
                            self.assertEqual(('E_JOURNAL', message), (diagnostic['code'], diagnostic['message']))
                        else:
                            self.assertIn('E_JOURNAL', process.stderr)
                            self.assertIn(message, process.stderr)
        self.assert_unchanged()

    def test_more_step_receipts_than_declared_steps_is_e_journal_with_source(self):
        """tooling_hardening_revalidation_r3 B3: a legacy run holding more step receipts than the matched program declares (or a
        receipt whose step is beyond them, O11) indexed the declared steps by count and was an IndexError traceback with
        `--source`. It is a malformed journal now, in both views; without `--source` nothing bounds the count and it traces."""
        declared = len(check_source_steps(LEGACY_SOURCE))
        with tempfile.TemporaryDirectory(prefix='primordial-trace-steps-') as scratch:
            for name, rows in (('count', [(n, '{"data":null,"type":"Unit"}') for n in range(4, declared + 1)]),
                               ('beyond', [(declared + 5, '{"data":null,"type":"Unit"}')]),
                               ('i64-max', [(2 ** 63 - 1, '{"data":null,"type":"Unit"}')])):
                with self.subTest(shape=name):
                    copy = Path(scratch) / f'steps-{name}.sqlite'
                    shutil.copyfile(self.legacy, copy)
                    db = sqlite3.connect(str(copy))
                    for step, result in rows:
                        db.execute("INSERT INTO steps VALUES ('remembrance', ?, ?)", (step, result))
                    db.commit()
                    db.close()
                    for view in (('--json',), ()):
                        process = self.cli_process('trace', '--store', str(copy), '--run-id', 'remembrance', '--source', str(LEGACY_SOURCE), *view)
                        self.assertEqual(1, process.returncode, process.stdout + process.stderr)
                        self.assertNotIn('Traceback', process.stderr)
                        if view:
                            diagnostic = json.loads(process.stdout)['diagnostic']
                            self.assertEqual('E_JOURNAL', diagnostic['code'])
                            self.assertTrue(diagnostic['message'].startswith('Malformed step receipts: '), diagnostic['message'])
                            self.assertIn('for ' + str(declared) + ' declared step(s)', diagnostic['message'])
                        else:
                            self.assertIn('E_JOURNAL', process.stderr)
                    traced = self.cli_json('trace', '--store', str(copy), '--run-id', 'remembrance')
                    self.assertIn(traced['status'], ('paused', 'undetermined', 'complete'), 'without --source the count is unbounded and the run traces')

    def test_null_artifact_body_is_a_not_text_verdict(self):
        """tooling_hardening_revalidation_r3 B4: `artifacts.body` is NOT NULL in both schemas, so a NULL is reachable only by a
        schema rewrite; it was `len(None)`, a TypeError traceback in every view. It is the same verdict the BLOB case gives."""
        from primordial.trace import describe_artifact
        db = sqlite3.connect(':memory:')
        db.row_factory = sqlite3.Row
        db.execute('CREATE TABLE artifacts (id TEXT PRIMARY KEY, body TEXT)')
        db.execute("INSERT INTO artifacts VALUES ('sha256:null', NULL)")
        db.execute("INSERT INTO artifacts VALUES ('sha256:blob', X'0001')")
        self.assertEqual(describe_artifact(db, 'sha256:null', False), {'id': 'sha256:null', 'integrity': 'not-text', 'bytes': 0})
        self.assertEqual(describe_artifact(db, 'sha256:blob', False), {'id': 'sha256:blob', 'integrity': 'not-text', 'bytes': 2})
        self.assertEqual(describe_artifact(db, 'sha256:none', False), {'id': 'sha256:none', 'integrity': 'missing'})
        # Through the real CLI on the legacy fixture: the constraint rewritten away, the body NULLed, both views answer.
        with tempfile.TemporaryDirectory(prefix='primordial-trace-null-') as scratch:
            copy = Path(scratch) / 'null-body.sqlite'
            shutil.copyfile(self.legacy, copy)
            db = sqlite3.connect(str(copy), isolation_level=None)
            db.execute('PRAGMA writable_schema=ON')
            db.execute("UPDATE sqlite_master SET sql=replace(sql, 'NOT NULL', '') WHERE type='table' AND name='artifacts'")
            db.execute('PRAGMA writable_schema=OFF')
            db.close()
            db = sqlite3.connect(str(copy))
            self.assertGreaterEqual(db.execute('UPDATE artifacts SET body=NULL').rowcount, 1)
            db.commit()
            db.close()
            for view in (('--json',), ()):
                process = self.cli_process('trace', '--store', str(copy), '--run-id', 'remembrance', *view)
                self.assertNotIn('Traceback', process.stderr, process.stderr[-500:])
                self.assertEqual(0, process.returncode, process.stdout[-300:] + process.stderr[-300:])
            traced = json.loads(self.cli_process('trace', '--store', str(copy), '--run-id', 'remembrance', '--json').stdout)
            verdicts = {a['integrity'] for a in traced['artifacts']}
            self.assertEqual({'not-text'}, verdicts, traced['artifacts'])

    def test_split_passphrase_spellings_are_redacted_by_default(self):
        """tooling_hardening_revalidation_r1/r3 O3: `pass_phrase`, `pass-phrase`, `passPhrase`, `PassPhrase` and `pass phrase` all
        normalise to `pass_phrase`, whose parts are in no list; `passphrase` is now in COMPOUND_WORDS, the list that exists
        for exactly this (apikey, accesstoken, ...)."""
        from primordial.trace import sensitive_key
        for spelling in ('passphrase', 'Passphrase', 'pass_phrase', 'pass-phrase', 'passPhrase', 'PassPhrase', 'pass phrase', 'PASS_PHRASE', 'x_passphrase'):
            self.assertTrue(sensitive_key(spelling), spelling)
        for spelling in ('phrase', 'pass', 'passage', 'idempotency_key'):
            self.assertFalse(sensitive_key(spelling), spelling)

    def test_blob_text_columns_are_e_journal_not_tracebacks(self):
        """SQLite's TEXT affinity keeps a BLOB in any column, NOT NULL included, so the T1 check over the nullable key
        columns left `op`, `input_hash`, `text`, `source`, `state`, the legacy run columns and a valid-JSON BLOB in a
        receipt column to traceback or trace (revalidation B1). Every column the trace reads is now text or E_JOURNAL,
        in both schemas and both views; an artifact body that is not text is an integrity verdict, not a traceback."""
        first = "rowid=(SELECT MIN(rowid) FROM g_events WHERE run='add-1')"
        outbox_address = "'entry:main::main/main:1:0'"
        legacy_artifact = "'sha256:593c4def3eed5b7f71b15bdece25c6bc4892529c908d5eccd2e875597d3e981a'"
        cases = [  # (store, run, row name, column, tamper SQL): the six validator sites first
            (self.apps, 'add-1', 'general receipt', 'op', "UPDATE g_events SET op=X'6465726976' WHERE run='add-1' AND " + first),
            (self.apps, 'add-1', 'general receipt', 'input_hash', "UPDATE g_events SET input_hash=X'00' WHERE run='add-1' AND " + first),
            (self.uncertain, 'ok', 'outbox entry', 'text', "INSERT INTO g_outbox VALUES ('ok'," + outbox_address + ",'sha256:abc',X'00')"),
            (self.uncertain, 'ok', 'child', 'source', "INSERT INTO g_children VALUES ('ok','c1',X'00','running')"),
            (self.uncertain, 'ok', 'child', 'state', "INSERT INTO g_children VALUES ('ok','c2','sha256:abc',X'00')"),
            (self.uncertain, 'ok', 'child', 'id', "INSERT INTO g_children VALUES ('ok',X'00','sha256:abc','running')"),
            # siblings: the nullable child id, a BLOB that happens to hold valid JSON, and the schema-1 tables
            (self.uncertain, 'ok', 'child', 'id', "INSERT INTO g_children VALUES ('ok',NULL,'sha256:abc','running')"),
            (self.apps, 'add-1', 'general receipt', 'result', "UPDATE g_events SET result=X'7b7d' WHERE run='add-1' AND " + first),
            (self.uncertain, 'ok', 'run', 'identity', "UPDATE g_runs SET identity=X'7b7d' WHERE id='ok'"),
            (self.legacy, 'remembrance', 'outbox entry', 'text', "INSERT INTO outbox VALUES ('remembrance',3," + legacy_artifact + ",X'00')"),
            (self.legacy, 'remembrance', 'run', 'adapter', "UPDATE runs SET adapter=X'00' WHERE id='remembrance'"),
            (self.legacy, 'remembrance', 'run', 'version', "UPDATE runs SET version=X'00' WHERE id='remembrance'"),
            (self.legacy, 'remembrance', 'step receipt', 'result', "UPDATE steps SET result=X'7b7d' WHERE run='remembrance' AND step=0")]
        with tempfile.TemporaryDirectory(prefix='primordial-trace-blob-') as scratch:
            for index, (store, run, what, column, sql) in enumerate(cases):
                with self.subTest(what=what, column=column, sql=sql):
                    copy = Path(scratch) / f'blob-{index}.sqlite'
                    shutil.copyfile(store, copy)
                    db = sqlite3.connect(str(copy))
                    self.assertGreaterEqual(db.execute(sql).rowcount, 1, 'the tamper must hit a row')
                    db.commit()
                    db.close()
                    message = 'Malformed ' + what + ': ' + column + ' is not text'
                    for view in (('--json',), ()):
                        process = self.cli_process('trace', '--store', str(copy), '--run-id', run, *view)
                        self.assertEqual(1, process.returncode)
                        self.assertNotIn('Traceback', process.stderr, 'a tampered row must not surface as a Python traceback')
                        if view:
                            self.assertEqual('', process.stderr)
                            diagnostic = json.loads(process.stdout)['diagnostic']
                            self.assertEqual(('E_JOURNAL', message), (diagnostic['code'], diagnostic['message']))
                        else:
                            self.assertIn('E_JOURNAL', process.stderr)
                            self.assertIn(message, process.stderr)
            # An artifact body that is a BLOB is not a row of the run: the trace completes and says so per artifact.
            for index, (store, run, sqls) in enumerate([
                    (self.uncertain, 'ok', ("INSERT INTO artifacts VALUES ('sha256:blob',X'00')",
                                            "INSERT INTO g_outbox VALUES ('ok'," + outbox_address + ",'sha256:blob','t')")),
                    (self.legacy, 'remembrance', ("UPDATE artifacts SET body=X'00' WHERE id=" + legacy_artifact,))]):
                with self.subTest(artifact_store=store.name):
                    copy = Path(scratch) / f'artifact-blob-{index}.sqlite'
                    shutil.copyfile(store, copy)
                    db = sqlite3.connect(str(copy))
                    for sql in sqls:
                        self.assertGreaterEqual(db.execute(sql).rowcount, 1, 'the tamper must hit a row')
                    db.commit()
                    db.close()
                    trace = self.trace(copy, run)
                    verdicts = {a['id']: a for a in trace['artifacts']}
                    bad = [a for a in trace['artifacts'] if a['integrity'] == 'not-text']
                    self.assertEqual(1, len(bad), verdicts)
                    self.assertEqual({'bytes': 1}, {k: bad[0][k] for k in bad[0] if k not in {'id', 'integrity'}})
                    self.assertTrue(all(a['integrity'] == 'ok' for a in trace['artifacts'] if a is not bad[0]), verdicts)
                    process = self.cli_process('trace', '--store', str(copy), '--run-id', run)
                    self.assertEqual((0, ''), (process.returncode, process.stderr))
                    self.assertIn(bad[0]['id'] + '  integrity=not-text  bytes=1', process.stdout)
        self.assert_unchanged()

    def test_legacy_step_columns_and_effect_state_are_e_journal_not_tracebacks(self):
        """The B1 rule covered the text columns; the legacy INTEGER step columns and the CHECK-bounded effects.state
        were left to SQLite (revalidation-r2 B2). INTEGER affinity keeps non-numeric text, a REAL and any BLOB, nothing
        bounds the sign, and PRAGMA ignore_check_constraints writes past a CHECK: steps.step text/BLOB raised in
        calls.sort, 1.5 raised at program.steps[1.5] with --source, -1 silently mapped to the last declared step, a
        BLOB state raised in JSON serialization and printed as effect=b'\x00' in the text view. Every such value is now
        E_JOURNAL before anything is built, in the JSON, text and --source views."""
        artifact = "'sha256:593c4def3eed5b7f71b15bdece25c6bc4892529c908d5eccd2e875597d3e981a'"
        step = 'step is not a non-negative integer'
        bypass = ('PRAGMA ignore_check_constraints=ON',)
        cases = [  # (row name, message tail, tamper SQL, pragmas): the validator's five INTEGER cases and its CHECK bypass first
            ('step receipt', step, "UPDATE steps SET step='a' WHERE run='remembrance' AND step=3", ()),
            ('step receipt', step, "UPDATE steps SET step=X'00' WHERE run='remembrance' AND step=3", ()),
            ('effect', step, "UPDATE effects SET step='a' WHERE run='remembrance'", ()),
            ('outbox entry', step, "INSERT INTO outbox VALUES ('remembrance','a'," + artifact + ",'t')", ()),
            ('step receipt', step, "UPDATE steps SET step=1.5 WHERE run='remembrance' AND step=3", ()),
            ('effect', 'state is not text', "UPDATE effects SET state=X'00' WHERE run='remembrance'", bypass),
            # siblings: a negative index (wrong source mapping, no traceback), a REAL effect step, a BLOB outbox step,
            # and a text state outside the two the runtime writes
            ('step receipt', step, "UPDATE steps SET step=-1 WHERE run='remembrance' AND step=3", ()),
            ('effect', step, "UPDATE effects SET step=1.5 WHERE run='remembrance'", ()),
            ('outbox entry', step, "INSERT INTO outbox VALUES ('remembrance',X'00'," + artifact + ",'t')", ()),
            ('effect', 'state is not pending or complete', "UPDATE effects SET state='done' WHERE run='remembrance'", bypass)]
        with tempfile.TemporaryDirectory(prefix='primordial-trace-step-') as scratch:
            # The CHECK constraint does refuse an ordinary write; the bypass below is what the check in trace is for.
            guarded = Path(scratch) / 'guarded.sqlite'
            shutil.copyfile(self.legacy, guarded)
            db = sqlite3.connect(str(guarded))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE effects SET state=X'00' WHERE run='remembrance'")
            db.close()
            for index, (what, tail, sql, pragmas) in enumerate(cases):
                with self.subTest(what=what, sql=sql):
                    copy = Path(scratch) / f'step-{index}.sqlite'
                    shutil.copyfile(self.legacy, copy)
                    db = sqlite3.connect(str(copy))
                    for pragma in pragmas:
                        db.execute(pragma)
                    self.assertGreaterEqual(db.execute(sql).rowcount, 1, 'the tamper must hit a row')
                    db.commit()
                    db.close()
                    message = 'Malformed ' + what + ': ' + tail
                    for view in (('--json',), (), ('--json', '--source', str(LEGACY_SOURCE))):
                        process = self.cli_process('trace', '--store', str(copy), '--run-id', 'remembrance', *view)
                        self.assertEqual(1, process.returncode, (view, process.stdout, process.stderr))
                        self.assertNotIn('Traceback', process.stderr, 'a tampered row must not surface as a Python traceback')
                        if view:
                            self.assertEqual('', process.stderr)
                            diagnostic = json.loads(process.stdout)['diagnostic']
                            self.assertEqual(('E_JOURNAL', message), (diagnostic['code'], diagnostic['message']))
                        else:
                            self.assertIn('E_JOURNAL', process.stderr)
                            self.assertIn(message, process.stderr)
        self.assert_unchanged()

    def test_credential_names_without_listed_words_and_url_shaped_keys_redacted(self):
        """passphrase/jwt/assertion/otp are listed outright; a key that is itself a URL loses its query before it is
        printed anywhere, including redacted_fields and the $redacted marker (scrutiny T2)."""
        with tempfile.TemporaryDirectory(prefix='primordial-trace-probe-') as scratch:
            store = Path(scratch) / 'probe.sqlite'
            program = check_source(DERIVE_SOURCE, intrinsics=runtime_intrinsics())
            execute_general(program, {'x': 'hello probe'}, store, 'probe',
                            Capabilities.unrestricted_names(['store.write', 'store.read', 'model.call']), adapter=ProbeFixture())
            default = self.cli('trace', '--store', str(store), '--run-id', 'probe', '--json')
            for secret in PROBE_SECRETS:
                self.assertNotIn(secret, default, secret)
            receipt = json.loads(default)['provider_receipts'][0]
            body = receipt['body']
            for key in ('passphrase', 'jwt', 'assertion', 'otp'):
                self.assertEqual({'$redacted': key}, body[key], key)
            self.assertEqual(sorted(['assertion', 'fixture', 'https://k.invalid/?$redacted', 'https://k.invalid/?$redacted#', 'jwt', 'model',
                                     'otp', 'passphrase', 'usage']), sorted(body), 'two URL keys differing only in their query stay two keys')
            self.assertEqual({'under-url-key', 'under-second-url-key'}, {body['https://k.invalid/?$redacted'], body['https://k.invalid/?$redacted#']})
            self.assertEqual(sorted(['assertion', 'https://k.invalid/?$redacted#:key', 'https://k.invalid/?$redacted:key', 'jwt', 'otp', 'passphrase']),
                             receipt['redacted_fields'])
            self.assertEqual({'tokens': 2}, body['usage'])
            text = self.cli('trace', '--store', str(store), '--run-id', 'probe')
            for secret in PROBE_SECRETS:
                self.assertNotIn(secret, text, secret)
            shown = self.cli_json('trace', '--store', str(store), '--run-id', 'probe', '--show-receipts')
            full = json.dumps(shown['provider_receipts'][0]['body'])
            for secret in PROBE_SECRETS:
                self.assertIn(secret, full, secret)
            self.assertEqual(receipt['sha256'], shown['provider_receipts'][0]['sha256'])
            self.assertNotIn('redacted_fields', shown['provider_receipts'][0])
        self.assert_unchanged()

    def test_reconciled_run_reports_reconciled_until_resumed(self):
        with tempfile.TemporaryDirectory(prefix='primordial-trace-reconcile-') as scratch:
            copy = Path(scratch) / 'uncertain.sqlite'
            shutil.copyfile(self.uncertain, copy)
            address, identity = self.rows(copy, "select address, identity from g_intents where run='lost'")[0]
            text = 'HELLO UNCERTAIN'
            receipt = {'receipt_id': 'trace-test-attest-1', 'intent': json.loads(identity), 'text': text,
                       'evidence': {'kind': 'operator-observation', 'authority': 'trace-test-operator',
                                    'statement': 'the provider output was observed on the console',
                                    'observed_output_sha256': hashlib.sha256(text.encode('utf-8')).hexdigest()}}
            receipt_path = Path(scratch) / 'receipt.json'
            receipt_path.write_text(json.dumps(receipt))
            attested = self.cli_json('reconcile', '--store', str(copy), '--run-id', 'lost', '--address', address, '--receipt', str(receipt_path), '--attest')
            self.assertEqual(('attested', False), (attested['status'], attested['provider_verified']))
            trace = self.trace(copy, 'lost')
            self.assertEqual('reconciled', trace['status'], trace['status_reason'])
            self.assertIn('operator-attestation', trace['status_reason'])
            self.assertIn('provider_verified false', trace['status_reason'])
            self.assertIn('awaits resume', trace['status_reason'])
            self.assertEqual([], trace['uncertain'])
            self.assertIsNone(trace['run']['result'])
            derive = [c for c in trace['calls'] if c['address'] == address]
            self.assertEqual(1, len(derive))
            self.assertEqual('complete', derive[0]['state'])
            self.assertEqual({'receipt_id': 'trace-test-attest-1', 'authority_kind': 'operator-attestation', 'provider_verified': False},
                             derive[0]['reconciliation'])
            self.assertEqual('trace-test-attest-1', trace['reconciliations'][0]['receipt_id'])
            self.assertTrue(all('reconciliation' not in c for c in trace['calls'] if c['address'] != address))
            rendered = self.cli('trace', '--store', str(copy), '--run-id', 'lost')
            self.assertIn('status: reconciled', rendered)
            self.assertIn('reconciled=trace-test-attest-1', rendered)
            self.assertNotIn(text, rendered, 'reconciliation text is a body and stays hidden')
            program = check_source(DERIVE_SOURCE, intrinsics=runtime_intrinsics())
            resumed = execute_general(program, {'x': 'hello uncertain'}, copy, 'lost',
                                      Capabilities.unrestricted_names(['store.write', 'store.read', 'model.call']), adapter=ReceiptFixture())
            self.assertEqual('complete', resumed['status'])
            after = self.trace(copy, 'lost')
            self.assertEqual(('complete', 'value'), (after['status'], after['outcome']))
            self.assertEqual(hashlib.sha256(text.encode('utf-8')).hexdigest(), after['run']['result']['sha256'])
            still = [c for c in after['calls'] if c['address'] == address][0]
            self.assertEqual('trace-test-attest-1', still['reconciliation']['receipt_id'], 'a completed run still shows which call was adjudicated')
            # An ordinary interrupted run is still 'error': the new status needs a reconciliation row at the last call.
            self.assertEqual('error', self.trace(self.apps, 'bad-1')['status'])
        self.assert_unchanged()


if __name__ == '__main__':
    unittest.main()
