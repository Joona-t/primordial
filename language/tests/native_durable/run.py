#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Real native process and reference-journal parity tests (not an IR interpreter)."""
import argparse
import copy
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

LANG = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LANG))
from primordial.capabilities import Capabilities
from primordial.general import load
from primordial.general_runtime import execute_general, runtime_intrinsics, inspect_general
from primordial.runtime import canonical, digest

FIXTURES = Path(__file__).parent / 'fixtures'
from primordial.native_backend import target_root, build_lock, cargo
TARGET = target_root()
HARNESS = TARGET / 'debug/primordial-native-durable-harness'
ROOT = LANG.parent
RECORDS = []


def run(command, *, payload=None, timeout=90):
    result = subprocess.run(list(map(str, command)), input=payload, text=True, capture_output=True,
                            timeout=timeout, env={**os.environ, 'PYTHONPATH': str(LANG),
                            'PRIMORDIAL_CARGO_TARGET_DIR': str(TARGET)})
    RECORDS.append({'command': list(map(str, command)), 'returncode': result.returncode,
                    'stdout': result.stdout, 'stderr': result.stderr})
    return result


class NativeDurableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory(prefix='primordial-durable-integration-')
        cls.addClassCleanup(cls.scratch.cleanup)
        cls.executables = {}
        cls.locks = {}
        global HARNESS
        with build_lock():
            # native_backend.cargo now requires the manifest's directory as cwd (compile-hardening lane).
            cargo(['build', '--offline', '--locked', '--manifest-path', str(Path(__file__).parent / 'Cargo.toml'),
                   '--target-dir', str(TARGET)], Path(__file__).parent)
            harness = Path(cls.scratch.name) / 'host-harness'
            shutil.copy2(TARGET / 'debug/primordial-native-durable-harness', harness)
            HARNESS = harness
        for name in ('workflow', 'stateful', 'messages', 'children', 'deep'):
            binary = Path(cls.scratch.name) / name
            result = run([sys.executable, '-m', 'primordial', 'compile', FIXTURES / (name + '.prm'),
                          '--root', FIXTURES, '--output', binary, '--json'])
            if result.returncode:
                raise AssertionError(result.stdout + result.stderr)
            cls.executables[name] = binary
            # Owner decision 2026-10-27, applied by both engines: a compiled binary mints a new durable run
            # identity only with --lock, so every fixture gets the lock `primordial lock` writes for it.
            lock = Path(cls.scratch.name) / (name + '.lock')
            locked = run([sys.executable, '-m', 'primordial', 'lock', FIXTURES / (name + '.prm'), '--root', FIXTURES,
                          '--output', lock, '--json'])
            if locked.returncode:
                raise AssertionError(locked.stdout + locked.stderr)
            cls.locks[name] = lock

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='primordial-durable-case-')
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.db = self.base / 'store.sqlite'
        self.effects = ['store.read', 'store.write', 'model.call', 'outbox.write', 'state.read',
                        'state.write', 'task.spawn', 'task.join', 'task.cancel', 'mailbox.read',
                        'mailbox.send', 'mailbox.receive', 'file.read']
        self.capabilities = {'grants': {e: ['*'] for e in self.effects}, 'mailboxes': {'jobs': 1}}
        self.caps_path = self.base / 'caps.json'
        self.caps_path.write_text(json.dumps(self.capabilities))
        self.identity = {'semantics': 'primordial-general-1', 'closure_hash': 'test-harness-closure',
                         'inputs': {}, 'entry': 'main', 'adapter': 'extractive-stub-v1'}
        self.options = {'store': str(self.db), 'run_id': 'run', 'capabilities': self.capabilities,
                        'provider': {'kind': 'stub'},
                        'budget': {'calls': 100, 'output_bytes': 1048576, 'seconds': 30}}

    def native(self, name, inputs, *, run_id='run', extra=(), expected=0):
        result = run([self.executables[name], '--lock', self.locks[name], '--store', self.db, '--run-id', run_id,
                      '--capabilities', self.caps_path, '--inputs', json.dumps(inputs), '--json', *extra])
        self.assertEqual(expected, result.returncode, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def reference(self, name, inputs, run_id='run'):
        program = load(FIXTURES / (name + '.prm'), intrinsics=runtime_intrinsics())
        caps = Capabilities(**self.capabilities)
        result = execute_general(program, inputs, self.db, run_id, caps)
        RECORDS.append({'reference': name, 'inputs': inputs, 'result': result})
        return result

    def event(self, op, args, address=None):
        return {'op': op, 'args': args, 'address': address or op, 'declared': self.effects}

    def request(self, events, **kwargs):
        return {'identity': self.identity, 'options': copy.deepcopy(self.options), 'events': events, **kwargs}

    def host(self, request, expected=0):
        result = run([HARNESS], payload=json.dumps(request))
        self.assertEqual(expected, result.returncode, result.stdout + result.stderr)
        return json.loads(result.stdout) if result.stdout else None

    def rows(self, sql, params=()):
        with sqlite3.connect(self.db) as db:
            return db.execute(sql, params).fetchall()

    def code(self, request, code):
        result = self.host(request, 1)
        self.assertEqual(code, result['code'], result)

    def test_cross_engine_paused_journal_both_directions(self):
        inputs = {'text': '🜂αβ' * 150}
        self.assertEqual('paused', self.reference('workflow', inputs)['status'])
        self.assertEqual('paused', self.native('workflow', inputs)['status'])
        result = self.reference('workflow', inputs)
        self.assertEqual(inputs['text'][:240], result['result'])
        self.assertEqual(result['result'], self.native('workflow', inputs)['result'])
        self.assertEqual([(1,)], self.rows('SELECT count(*) FROM g_outbox'))
        self.assertEqual([(1,)], self.rows('SELECT count(*) FROM g_intents'))
        self.db = self.base / 'reverse.sqlite'
        self.assertEqual('paused', self.native('workflow', inputs)['status'])
        self.assertEqual('paused', self.reference('workflow', inputs)['status'])
        self.assertEqual(inputs['text'][:240], self.native('workflow', inputs)['result'])
        self.assertEqual([], inspect_general(self.db, 'run')['uncertain'])

    def test_cross_engine_state_and_mailbox_receipts(self):
        inputs = {'key': 'stock', 'text': '7', 'expected': 0}
        self.assertEqual('paused', self.native('stateful', inputs)['status'])
        self.assertEqual('7', self.reference('stateful', inputs)['result']['values'][0])
        self.assertEqual([(1,)], self.rows('SELECT version FROM g_state'))
        inputs = {'text': 'evidence', 'message': 'm1', 'send_version': 0, 'receive_version': 1}
        self.assertEqual('paused', self.reference('messages', inputs, 'mail')['status'])
        self.assertEqual('Ok', self.native('messages', inputs, run_id='mail')['result']['tag'])
        self.assertEqual([(1,)], self.rows('SELECT consumed FROM g_messages'))
        self.assertEqual([(2,)], self.rows('SELECT version FROM g_mailboxes'))
        duplicate = {**inputs, 'send_version': 999, 'receive_version': 2}
        self.assertEqual('paused', self.native('messages', duplicate, run_id='duplicate')['status'])
        self.assertEqual('E_MAILBOX_EMPTY', self.reference('messages', duplicate, 'duplicate')['result']['values'][0])
        self.assertEqual([(1,)], self.rows('SELECT count(*) FROM g_messages'))
        conflict = self.native('messages', {**duplicate, 'text': 'different'}, run_id='conflict', expected=1)
        self.assertEqual('E_MESSAGE_CONFLICT', conflict['diagnostic']['code'])

    def test_identity_and_replay_grants_reject_without_effects(self):
        inputs = {'text': 'source'}
        self.native('workflow', inputs)
        before = self.rows('SELECT * FROM g_events')
        mismatch = self.native('workflow', {'text': 'changed'}, expected=1)
        self.assertEqual('E_RUN_MISMATCH', mismatch['diagnostic']['code'])
        self.capabilities['grants'].pop('store.write')
        self.caps_path.write_text(json.dumps(self.capabilities))
        denied = self.native('workflow', inputs, expected=1)
        self.assertEqual('E_PERMISSION', denied['diagnostic']['code'])
        self.assertEqual(before, self.rows('SELECT * FROM g_events'))

    def test_actual_native_fault_windows_rollback_and_replay(self):
        inputs = {'text': 'crash-test'}
        self.native('workflow', inputs)
        program = load(FIXTURES / 'workflow.prm', intrinsics=runtime_intrinsics())
        body = program.functions['workflow::main'].body
        publish = next(value for _, _, value, _ in body.value if value.kind == 'call' and value.value[0] == 'publish')
        address = 'entry:workflow::main/workflow:' + str(publish.token.offset) + ':0'
        fault = self.base / 'fault.json'
        fault.write_text(json.dumps({'phase': 'before_commit', 'address': address, 'exit_code': 71}))
        crash = run([self.executables['workflow'], '--lock', self.locks['workflow'], '--store', self.db, '--run-id', 'run', '--capabilities', self.caps_path,
                     '--inputs', json.dumps(inputs), '--fault-config', fault, '--json'])
        self.assertEqual(71, crash.returncode, crash.stdout + crash.stderr)
        self.assertEqual([(0,)], self.rows('SELECT count(*) FROM g_outbox'))
        fault.write_text(json.dumps({'phase': 'after_commit', 'address': address, 'exit_code': 72}))
        crash = run([self.executables['workflow'], '--lock', self.locks['workflow'], '--store', self.db, '--run-id', 'run', '--capabilities', self.caps_path,
                     '--inputs', json.dumps(inputs), '--fault-config', fault, '--json'])
        self.assertEqual(72, crash.returncode, crash.stdout + crash.stderr)
        self.assertEqual([(1,)], self.rows('SELECT count(*) FROM g_outbox'))
        self.assertEqual('paused', self.native('workflow', inputs)['status'])
        self.assertEqual('crash-test', self.reference('workflow', inputs)['result'])
        self.assertEqual([(1,)], self.rows('SELECT count(*) FROM g_outbox'))

    def test_unknown_intent_and_operator_attestation_keep_uncertainty(self):
        events = [self.event('remember', ['source']), self.event('derive', [{'event': 0}])]
        request = self.request(events)
        request['options']['fault'] = {'phase': 'after_intent', 'address': 'derive', 'exit_code': 73}
        self.host(request, 73)
        request['options'].pop('fault')
        # Retry at restart (2026-11-04): a restart would now re-issue the call, so reconciliation
        # is exercised on the pending intent without restarting first.
        inspection = self.host({'action': 'inspect', 'store': str(self.db), 'run_id': 'run'})
        self.assertEqual(['derive'], inspection['uncertain'])
        intent = json.loads(inspection['intents'][0]['identity'])
        receipt = {'receipt_id': 'observed-1', 'intent': intent, 'text': 'observed', 'evidence': {
            'kind': 'operator-observation', 'authority': 'local-test-operator', 'statement': 'synthetic test observation',
            'observed_output_sha256': hashlib.sha256(b'observed').hexdigest()}}
        self.assertFalse(self.host({'action': 'reconcile', 'store': str(self.db), 'run_id': 'run', 'address': 'derive', 'receipt': receipt})['provider_verified'])
        self.assertEqual('complete', self.host(request)['status'])
        inspection = self.host({'action': 'inspect', 'store': str(self.db), 'run_id': 'run'})
        self.assertEqual([], inspection['uncertain'])
        self.assertEqual(['derive'], inspection['provider_uncertain'])
        self.code({'action': 'reconcile', 'store': str(self.db), 'run_id': 'run', 'address': 'derive', 'receipt': receipt}, 'E_RECEIPT_REUSE')

    def test_synthetic_provider_verifier_reconciliation_cross_engine(self):
        from primordial.general_runtime import reconcile, ReceiptAuthority
        inputs = {'text': 'synthetic source'}
        program = load(FIXTURES / 'workflow.prm', intrinsics=runtime_intrinsics())
        derived = next(value for _, _, value, _ in program.functions['workflow::main'].body.value
                       if value.kind == 'call' and value.value[0] == 'derive')
        address = 'entry:workflow::main/workflow:' + str(derived.token.offset) + ':0'
        for native_verifier in (False, True):
            self.db = self.base / ('confirmed-' + str(native_verifier) + '.sqlite')
            self.native('workflow', inputs)
            fault = self.base / 'pending-fault.json'
            fault.write_text(json.dumps({'phase': 'after_intent', 'address': address, 'exit_code': 74}))
            crashed = run([self.executables['workflow'], '--lock', self.locks['workflow'], '--store', self.db, '--run-id', 'run',
                           '--capabilities', self.caps_path, '--inputs', json.dumps(inputs), '--fault-config', fault])
            self.assertEqual(74, crashed.returncode)
            intent = json.loads(inspect_general(self.db, 'run')['intents'][0]['identity'])
            receipt = {'receipt_id': 'synthetic-provider-1', 'intent': intent, 'text': 'confirmed-fixture',
                       'evidence': {'fixture': 'synthetic-provider-lookup', 'receipt': 'test-record'}}
            if native_verifier:
                request = {'action': 'reconcile-fixture', 'store': str(self.db), 'run_id': 'run',
                           'address': address, 'receipt': receipt}
                self.code({**request, 'action': 'reconcile-without-verifier'}, 'E_RECONCILE_UNSUPPORTED')
                invalid = copy.deepcopy(request); invalid['receipt']['evidence'] = {'unverified': True}
                self.code(invalid, 'E_RECEIPT_UNVERIFIED')
                result = self.host(request)
                self.assertEqual('paused', self.reference('workflow', inputs)['status'])
                self.assertEqual('confirmed-fixture', self.native('workflow', inputs)['result'])
            else:
                def verify(value):
                    self.assertEqual({'fixture': 'synthetic-provider-lookup', 'receipt': 'test-record'}, value['evidence'])
                    return ReceiptAuthority('provider-receipt', 'synthetic-test-provider')
                result = reconcile(self.db, 'run', address, receipt, verify_receipt=verify)
                self.assertEqual('paused', self.native('workflow', inputs)['status'])
                self.assertEqual('confirmed-fixture', self.reference('workflow', inputs)['result'])
            self.assertTrue(result['provider_verified'])
            self.assertEqual('reconciled', result['status'])
            self.assertEqual([], self.host({'action': 'inspect', 'store': str(self.db), 'run_id': 'run'})['provider_uncertain'])

    def test_cross_process_call_and_output_budget_admission(self):
        for budget, success_code in [({'calls': 1, 'output_bytes': 10000}, 'E_BUDGET'),
                                     ({'calls': 2, 'output_bytes': 240}, 'E_EFFECT_UNCERTAIN')]:
            self.db = self.base / ('budget-' + str(budget['calls']) + '.sqlite')
            self.options['store'] = str(self.db)
            self.options['budget'].update(budget)
            requests = [self.request([self.event('remember', ['x' * 300]), self.event('derive', [{'event': 0}], 'derive' + str(i))]) for i in range(2)]
            processes = [subprocess.Popen([str(HARNESS)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in requests]
            for process, request in zip(processes, requests):
                process.stdin.write(json.dumps(request)); process.stdin.close(); process.stdin = None
            results = []
            for process in processes:
                stdout, stderr = process.communicate(timeout=30)
                RECORDS.append({'race': budget, 'returncode': process.returncode, 'stdout': stdout, 'stderr': stderr})
                results.append(json.loads(stdout))
            self.assertEqual(1, sum(x['status'] == 'complete' for x in results), results)
            self.assertEqual([success_code], [x['code'] for x in results if x['status'] == 'error'])
            self.assertEqual([(1,)], self.rows("SELECT count(*) FROM g_events WHERE op='derive'"))
            self.assertEqual([(budget['calls'],)], self.rows('SELECT count(*) FROM g_intents'))

    def test_cross_process_state_cas(self):
        requests = []
        for i in range(2):
            request = self.request([self.event('state_put', ['key', str(i), 0])])
            request['options']['run_id'] = 'writer' + str(i)
            requests.append(request)
        processes = [subprocess.Popen([str(HARNESS)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in requests]
        for process, request in zip(processes, requests):
            process.stdin.write(json.dumps(request));process.stdin.close();process.stdin = None
        values = []
        for process in processes:
            stdout, stderr = process.communicate(timeout=30)
            RECORDS.append({'cas': True, 'returncode': process.returncode, 'stdout': stdout, 'stderr': stderr})
            values.append(json.loads(stdout))
        self.assertEqual(1, sum(value['status'] == 'complete' for value in values))
        self.assertEqual(['E_VERSION_CONFLICT'], [value['code'] for value in values if value['status'] == 'error'])
        self.assertEqual([(1,)], self.rows('SELECT version FROM g_state'))

    def test_child_success_replay_readmits_and_terminal_failure_stays_terminal(self):
        inputs = {'text': 'child-source'}
        self.assertEqual('paused', self.native('children', inputs)['status'])
        grants = self.base / 'child-grants.json'
        grants.write_text('{}')
        result = self.native('children', inputs, extra=['--child-grants', grants], expected=1)
        self.assertEqual('E_PERMISSION', result['diagnostic']['code'])
        self.assertEqual('Ok', self.reference('children', inputs)['result']['tag'])
        self.db = self.base / 'denied.sqlite'
        self.assertEqual('paused', self.native('children', inputs, extra=['--child-grants', grants])['status'])
        result = self.native('children', inputs)
        self.assertEqual('E_PERMISSION', result['result']['values'][0])
        self.assertEqual([(0,)], self.rows('SELECT count(*) FROM g_intents'))

    def test_artifact_integrity_recovery_and_typed_receipts(self):
        request = self.request([self.event('remember', ['source']), self.event('derive', [{'event': 0}])], finish=False)
        self.host(request)
        source = json.loads(self.rows("SELECT result FROM g_events WHERE op='remember'")[0][0])['id']
        with sqlite3.connect(self.db) as db:
            db.execute('DELETE FROM artifacts WHERE id=?', (source,))
        self.code(request, 'E_SOURCE_MISSING')
        # A prior broken derive correctly blocks startup's durable-output recount.
        # Probe recovery's typed missing result in a separate intact journal.
        self.db = self.base / 'recovery.sqlite'
        self.options['store'] = str(self.db)
        missing = 'sha256:' + '0' * 64
        recovery = self.request([self.event('recover', [{'$opaque': 'Recovery<Text>', 'id': missing}])], finish=False)
        result = self.host(recovery)
        self.assertEqual('E_SOURCE_MISSING', result['result']['values'][0])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE g_events SET result='false' WHERE op='recover'")
        self.code(recovery, 'E_JOURNAL')

    def test_scoped_file_read_and_mailbox_backpressure(self):
        root = self.base / 'files'; root.mkdir(); (root / 'local.txt').write_text('🜂')
        outside = self.base / 'outside.txt'; outside.write_text('private')
        (root / 'escape').symlink_to(outside)
        self.options['capabilities'].update({'root': str(root), 'files': {'good': 'local.txt', 'escape': 'escape', 'traverse': '../outside.txt', 'missing': 'missing'}})
        for resource, wanted in [('good', '🜂'), ('missing', 'E_FILE_READ')]:
            request = self.request([self.event('read_text', [resource], resource)], finish=False)
            self.assertEqual(wanted, self.host(request)['result']['values'][0])
        for resource in ('escape', 'traverse'):
            self.code(self.request([self.event('read_text', [resource], resource)], finish=False), 'E_SCOPE')
        first = self.request([self.event('remember', ['one']), self.event('mailbox_send', ['jobs', 'm1', {'event': 0}, 0])], finish=False)
        self.host(first)
        second = self.request([self.event('remember', ['two'], 'two'), self.event('mailbox_send', ['jobs', 'm2', {'event': 0}, 1], 'send2')], finish=False)
        self.code(second, 'E_BACKPRESSURE')
        changed = copy.deepcopy(first); changed['options']['capabilities']['mailboxes']['jobs'] = 2
        # A saved send is replayed without recreating a mailbox; a new version call
        # performs the configured-capacity admission and detects the change.
        changed['events'] = [self.event('mailbox_version', ['jobs'])]
        self.code(changed, 'E_MAILBOX_CONFIG')

    def test_ordered_mailbox_history_and_fingerprint_guard(self):
        self.options['capabilities']['mailboxes']['jobs'] = 3
        events = []
        for i in range(3):
            events += [self.event('remember', ['message-' + str(i)], 'remember-' + str(i)),
                       self.event('mailbox_send', ['jobs', 'm' + str(i), {'event': 2 * i}, i], 'send-' + str(i))]
        result = self.host(self.request(events, finish=False))
        self.assertEqual([0, 1, 2], [result['events'][i] for i in (1, 3, 5)])
        expected_refs = [result['events'][i]['id'] for i in (0, 2, 4)]
        for i, ref in enumerate(expected_refs):
            observed = self.host(self.request([self.event('mailbox_receive', ['jobs', 3 + i], 'receive-' + str(i))], finish=False))
            self.assertEqual(ref, observed['result']['values'][0]['id'])
        duplicate = self.request([self.event('mailbox_send', ['jobs', 'm0', {'$opaque': 'Artifact<Text>', 'id': expected_refs[0]}, -1], 'duplicate')], finish=False)
        self.assertEqual(0, self.host(duplicate)['result'])
        self.assertEqual([(6,)], self.rows('SELECT version FROM g_mailboxes'))
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE g_messages SET consumed=0,fingerprint='corrupt' WHERE message_id='m0'")
        self.code(self.request([self.event('mailbox_receive', ['jobs', 6], 'corrupt-receive')], finish=False), 'E_INTEGRITY')
        self.assertEqual([(0,)], self.rows("SELECT consumed FROM g_messages WHERE message_id='m0'"))

    def test_durable_child_cancel_consumption_and_unjoined_checkpoint(self):
        events = [self.event('remember', ['child']), self.event('spawn_derive', [{'event': 0}]),
                  self.event('cancel_child', [{'event': 1}])]
        request = self.request(events)
        self.assertIsNone(self.host(request)['result'])
        before = self.rows('SELECT count(*) FROM g_intents')
        self.assertEqual([('cancelled',)], self.rows('SELECT state FROM g_children'))
        self.assertIsNone(self.host(request)['result'])
        self.assertEqual(before, self.rows('SELECT count(*) FROM g_intents'))
        duplicate = copy.deepcopy(request); duplicate['events'].append(self.event('await_derive', [{'event': 1}], 'second-consume'))
        self.code(duplicate, 'E_CHILD_CONSUMED')
        self.db = self.base / 'unjoined.sqlite'; self.options['store'] = str(self.db)
        unfinished = self.request([self.event('remember', ['child']), self.event('spawn_derive', [{'event': 0}]), self.event('checkpoint', [])])
        self.code(unfinished, 'E_CHILD_UNJOINED')
        self.assertEqual([(0,)], self.rows("SELECT count(*) FROM g_events WHERE op='checkpoint'"))

    def test_full_u64_and_large_cli_budgets_preserve_nonnegative_admission(self):
        self.options['budget'].update({'calls': 2**64 - 1, 'output_bytes': 2**64 - 1})
        self.assertEqual('complete', self.host(self.request([self.event('remember', ['budget']), self.event('derive', [{'event': 0}])]))['status'])
        self.db = self.base / 'large-cli.sqlite'
        inputs = {'text': 'large-budget'}
        large = ['--max-calls', str(2**100), '--max-output-bytes', str(2**100)]
        self.assertEqual('paused', self.native('workflow', inputs, extra=large)['status'])
        self.assertEqual('paused', self.reference('workflow', inputs)['status'])
        self.assertEqual('large-budget', self.native('workflow', inputs, extra=large)['result'])
        self.assertEqual('E_BUDGET', self.native('workflow', inputs, extra=['--max-calls', '-1'], expected=1)['diagnostic']['code'])
        for key, value in [('calls', -1), ('seconds', 'invalid'), ('calls', 2**64), ('output_bytes', 2**100)]:
            request = self.request([]); request['options']['store'] = str(self.base / ('invalid-' + key + '.sqlite'))
            request['options']['budget'][key] = value
            self.code(request, 'E_BUDGET')
            self.assertFalse(Path(request['options']['store']).exists())

    def test_deep_structured_identity_reconciles_and_inspects(self):
        value = {'$type': 'deep::Link', 'tag': 'End', 'values': []}
        for _ in range(35):
            value = {'$type': 'deep::Link', 'tag': 'More', 'values': [
                {'$type': 'deep::Node', 'fields': {'next': value}}]}
        inputs = {'input': value}
        # This is a real checked recursive type with depth70, whose object/array
        # encoding exceeds serde's unrelated default128 container depth.
        self.assertEqual('paused', self.reference('deep', inputs)['status'])
        program = load(FIXTURES / 'deep.prm', intrinsics=runtime_intrinsics())
        derived = next(value for _, _, value, _ in program.functions['deep::main'].body.value
                       if value.kind == 'call' and value.value[0] == 'derive')
        address = 'entry:deep::main/deep:' + str(derived.token.offset) + ':0'
        fault = self.base / 'deep-fault.json'
        fault.write_text(json.dumps({'phase': 'after_intent', 'address': address, 'exit_code': 75}))
        crash = run([self.executables['deep'], '--lock', self.locks['deep'], '--store', self.db, '--run-id', 'run', '--capabilities', self.caps_path,
                     '--inputs', json.dumps(inputs), '--fault-config', fault])
        self.assertEqual(75, crash.returncode, crash.stdout + crash.stderr)
        inspection = inspect_general(self.db, 'run')
        intent = json.loads(inspection['intents'][0]['identity'])
        self.assertEqual(inputs, intent['program']['inputs'])
        receipt = {'receipt_id': 'deep-1', 'intent': intent, 'text': 'nested-observation', 'evidence': {
            'kind': 'operator-observation', 'authority': 'local-test-operator', 'statement': 'synthetic nested identity test',
            'observed_output_sha256': hashlib.sha256(b'nested-observation').hexdigest()}}
        self.host({'action': 'reconcile', 'store': str(self.db), 'run_id': 'run', 'address': address, 'receipt': receipt})
        self.assertEqual([address], self.host({'action': 'inspect', 'store': str(self.db), 'run_id': 'run'})['provider_uncertain'])
        self.assertEqual('paused', self.native('deep', inputs)['status'])
        self.assertEqual('nested-observation', self.reference('deep', inputs)['result'])

    def test_old_schema_not_mutated_and_readonly_missing_store(self):
        with sqlite3.connect(self.db) as db:
            db.execute('CREATE TABLE legacy(value TEXT)'); db.execute('PRAGMA user_version=1')
        self.code(self.request([]), 'E_STORE_SCHEMA')
        self.assertEqual([(1,)], self.rows('PRAGMA user_version'))
        self.assertEqual([('legacy',)], self.rows("SELECT name FROM sqlite_master WHERE type='table'"))
        absent = self.base / 'absent.sqlite'
        self.code({'action': 'inspect', 'store': str(absent), 'run_id': 'missing'}, 'E_HOST_IO')
        self.assertFalse(absent.exists())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--report', type=Path, required=True)
    args, rest = parser.parse_known_args()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(NativeDurableTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    args.report.write_text(json.dumps({'tests': result.testsRun, 'successful': result.wasSuccessful(), 'records': RECORDS}, indent=2))
    raise SystemExit(0 if result.wasSuccessful() else 1)
