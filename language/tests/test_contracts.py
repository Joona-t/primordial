"""Real kernel checks, independently signed approvals and adversarial boundaries."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from primordial import contracts as c
from primordial.frontend import Diagnostic
from primordial.general import load, evaluate

LANG = Path(__file__).resolve().parents[1]
LEAN = Path(os.environ.get('PRIMORDIAL_LEAN', '/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean'))


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='primordial-contract-test-')
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / 'implementation'
        self.root.mkdir()
        self.source = self.root / 'example.prm'
        self.source.write_text('module example; fn main(x: I64) -> I64 { return x; }')
        self.spec_path = self.root / 'contract.json'
        self.spec = {'schema': c.SCHEMA, 'entry': 'main', 'inputs': {'x': {'min': 0, 'max': 9}},
                     'output': {'min': 0, 'max': 9}, 'expected': {'input': 'x'}}
        self.write_spec()
        self.authority = self.base / 'host-authority'
        c.initialize_authority(self.authority)

    def write_spec(self):
        self.spec_path.write_text(json.dumps(self.spec), encoding='utf-8')

    def approve(self, name='v1', lean=None):
        return c.approve(self.source, self.root, self.spec_path, self.authority, name, lean)

    def check(self, inputs=None, name='v1', lean=None):
        return c.check_contract(self.source, self.root, self.spec_path, self.authority, name,
                                {'x': 3} if inputs is None else inputs, lean)

    def assert_code(self, code, call):
        with self.assertRaises(Diagnostic) as context:
            call()
        self.assertEqual(code, context.exception.code, context.exception.message)

    def test_actual_lean_core_and_authority(self):
        self.assertTrue(LEAN.is_file(), 'Pinned real Lean toolchain is required; no proof skip')
        for name in ('Core.lean', 'Authority.lean'):
            result = subprocess.run([str(LEAN), '-DwarningAsError=true', str(LANG / 'proofs' / name)],
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertIn('axioms', result.stdout)
            self.assertNotIn('sorryAx', result.stdout)
            self.assertNotIn('native_decide', result.stdout)

    def test_core_examples_map_to_actual_source_and_kernel(self):
        result = subprocess.run([sys.executable, str(LANG / 'proofs/check.py'), '--lean', str(LEAN)],
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual('checked', json.loads(result.stdout)['status'])
        program = load(LANG / 'proofs/examples/pure_scope.prm')
        self.assertEqual('yes', evaluate(program, inputs={'flag': True}))
        self.assertEqual('no', evaluate(program, inputs={'flag': False}))
        self.assertEqual(42, evaluate(program, entry='identity', inputs={'value': 42}))
        self.assert_code('E_BUDGET', lambda: evaluate(program, entry='loop', inputs={'value': 0}, budget=20))

    def test_host_monitor_wildcards_delegation_and_missing_declarations(self):
        from primordial.capabilities import Capabilities
        resources = [set(), {'a'}, {'b'}, {'a', 'b'}, {'*'}]
        for parent in resources:
            caps = Capabilities({'state.read': parent})
            for child in resources:
                accepted = '*' in parent or ('*' not in child and child <= parent)
                if not accepted:
                    self.assert_code('E_DELEGATION', lambda: caps.delegate({'state.read': child}))
                    continue
                delegated = caps.delegate({'state.read': child})
                for resource in ('a', 'b', 'other'):
                    if resource in child or '*' in child:
                        delegated.admit('state.read', resource, {'state.read'})
                        caps.admit('state.read', resource, {'state.read'})
                    else:
                        self.assert_code('E_PERMISSION', lambda: delegated.admit('state.read', resource, {'state.read'}))
                    self.assert_code('E_EFFECT', lambda: delegated.admit('state.read', resource, set()))

    def test_signed_contract_workflow_and_boundaries(self):
        result = self.approve()
        self.assertEqual('approved', result['status'])
        self.assertEqual(3, self.check()['value'])
        self.assertFalse(self.check()['proof_applies_to_input'])
        for value in (-1, 10):
            self.assert_code('E_REFINEMENT', lambda: self.check({'x': value}))
        self.assert_code('E_INPUT_TYPE', lambda: self.check({'x': True}))
        with self.assertRaises(FileExistsError):
            self.approve()

    def test_implementation_and_dependency_edits_invalidate_approval(self):
        self.approve()
        self.source.write_text('module example; fn main(x: I64) -> I64 { return x + 1; }')
        self.assert_code('E_CONTRACT_APPROVAL', self.check)
        self.source.write_text('module example; import helper; fn main(x: I64) -> I64 { return helper::id(x); }')
        helper = self.root / 'helper.prm'
        helper.write_text('module helper; fn id(x: I64) -> I64 { return x; }')
        self.approve('deps')
        helper.write_text(helper.read_text() + '\n# Changed exact closure\n')
        self.assert_code('E_CONTRACT_APPROVAL', lambda: self.check(name='deps'))

    def test_spec_cannot_self_approve(self):
        self.approve()
        original = (self.authority / 'v1.json').read_bytes()
        # Implementation-only editing changes the specification and a forged copy;
        # it never receives or reads signing.key.
        self.spec['expected'] = 0
        self.write_spec()
        self.assert_code('E_CONTRACT_APPROVAL', self.check)
        forged = json.loads(original)
        forged['payload']['spec_hash'] = hashlib.sha256(self.spec_path.read_bytes()).hexdigest()
        (self.authority / 'v1.json').write_text(json.dumps(forged))
        self.assert_code('E_CONTRACT_APPROVAL', self.check)

    def test_malformed_signature_and_authority_boundaries(self):
        self.approve()
        envelope = json.loads((self.authority / 'v1.json').read_text())
        envelope['signature'] = '☀'
        (self.authority / 'v1.json').write_text(json.dumps(envelope))
        self.assert_code('E_CONTRACT_APPROVAL', self.check)
        inside = self.root / 'authority'
        c.initialize_authority(inside)
        self.assert_code('E_CONTRACT_AUTHORITY', lambda: c.approve(self.source, self.root, self.spec_path, inside, 'bad'))
        os.chmod(self.authority, 0o755)
        self.assert_code('E_CONTRACT_AUTHORITY', self.approve)

    def test_wrong_implementation_new_approval_still_fails_postcondition(self):
        self.source.write_text('module example; fn main(x: I64) -> I64 { return x + 1; }')
        self.approve()
        self.assert_code('E_CONTRACT_POST', self.check)
        self.assert_code('E_REFINEMENT', lambda: self.check({'x': 9}))

    def test_finite_proof_executes_generated_body_and_limits_claim(self):
        self.spec['proof'] = {'kind': 'finite', 'domains': {'x': [0, 1, 9]}}
        self.write_spec()
        result = self.approve(lean=LEAN)
        self.assertEqual(3, result['binding']['proof']['cases'])
        self.assertTrue(self.check({'x': 1}, lean=LEAN)['proof_applies_to_input'])
        self.assertFalse(self.check({'x': 3}, lean=LEAN)['proof_applies_to_input'])
        self.assert_code('E_PROOF_TOOL', self.check)

    def test_wrong_code_and_wrong_spec_are_rejected_by_kernel(self):
        self.spec['proof'] = {'kind': 'finite', 'domains': {'x': [0, 1]}}
        self.write_spec()
        self.source.write_text('module example; fn main(x: I64) -> I64 { return x + 1; }')
        self.assert_code('E_CONTRACT_PROOF', lambda: self.approve(lean=LEAN))
        self.source.write_text('module example; fn main(x: I64) -> I64 { return x; }')
        self.spec['expected'] = 0
        self.write_spec()
        self.assert_code('E_CONTRACT_PROOF', lambda: self.approve(lean=LEAN))
        self.assertFalse((self.authority / 'v1.json').exists())

    def test_output_refinement_is_in_kernel_obligation(self):
        self.spec['proof'] = {'kind': 'finite', 'domains': {'x': [9]}}
        self.spec['output'] = {'max': 8}
        self.write_spec()
        self.assert_code('E_CONTRACT_PROOF', lambda: self.approve(lean=LEAN))

    def test_proof_model_edits_invalidate_old_approval(self):
        self.spec['proof'] = {'kind': 'finite', 'domains': {'x': [0]}}
        self.write_spec()
        self.approve(lean=LEAN)
        fake = self.base / 'modified-proof-model'
        fake.mkdir()
        (fake / 'ContractModel.lean').write_text((LANG / 'primordial/proof_resources/ContractModel.lean').read_text() + '\n-- edited\n')
        with patch.object(c, 'PROOFS', fake):
            self.assert_code('E_CONTRACT_APPROVAL', lambda: self.check(lean=LEAN))

    def test_schema_duplicates_unbounded_domains_and_recursion_reject(self):
        self.spec_path.write_text('{"schema":1,"schema":2}')
        self.assert_code('E_CONTRACT_SCHEMA', self.approve)
        self.spec['proof'] = {'kind': 'finite', 'domains': {'x': []}}
        self.write_spec()
        self.assert_code('E_CONTRACT_SCHEMA', lambda: self.approve(lean=LEAN))
        self.spec['proof']['domains']['x'] = [0]
        self.write_spec()
        self.source.write_text('module example; fn main(x: I64) -> I64 { return main(x); }')
        self.assert_code('E_CONTRACT_RECURSION', lambda: self.approve(lean=LEAN))

    def test_checked_arithmetic_overflow_is_not_proven_as_value(self):
        self.spec['inputs']['x'] = {}
        self.spec['output'] = {}
        self.spec['expected'] = c.I64_MIN
        self.spec['proof'] = {'kind': 'finite', 'domains': {'x': [c.I64_MAX]}}
        self.write_spec()
        self.source.write_text('module example; fn main(x: I64) -> I64 { return x + 1; }')
        self.assert_code('E_CONTRACT_PROOF', lambda: self.approve(lean=LEAN))

    def test_lexical_scope_named_calls_and_short_circuit_translation(self):
        self.source.write_text('''module example;
fn id(x: I64) -> I64 { return x; }
fn main(x: I64) -> I64 {
 let y = id(x);
 return if false && 9223372036854775807 + 1 == 0 { return 0; }
 else { let x = y; return x; };
}''')
        self.spec['proof'] = {'kind': 'finite', 'domains': {'x': [0, 5, 9]}}
        self.write_spec()
        self.approve(lean=LEAN)
        self.assertEqual(5, self.check({'x': 5}, lean=LEAN)['value'])

    def test_unicode_text_predicate_and_refinement(self):
        self.source.write_text('module example; fn main(x: Text) -> Text { return if x == "🜂" { return "火"; } else { return x; }; }')
        self.spec = {'schema': c.SCHEMA, 'entry': 'main',
                     'inputs': {'x': {'max_length': 1}}, 'output': {'max_length': 1},
                     'expected': {'if': {'op': 'eq', 'args': [{'input': 'x'}, '🜂']},
                                  'then': '火', 'else': {'input': 'x'}},
                     'proof': {'kind': 'finite', 'domains': {'x': ['', '🜂', 'é']}}}
        self.write_spec()
        self.approve(lean=LEAN)
        self.assertEqual('火', self.check({'x': '🜂'}, lean=LEAN)['value'])
        self.assert_code('E_REFINEMENT', lambda: self.check({'x': 'ab'}, lean=LEAN))

    def test_inventory_application_actual_ast_obligation(self):
        source = LANG / 'apps/inventory.prm'
        spec = LANG / 'proofs/examples/inventory-reserve.json'
        result = c.prove(source, LANG / 'apps', spec, LEAN)
        self.assertEqual(35, result['cases'])
        self.assertIn('def f', result['generated_source'])
        self.assertIn('outputRefinement', result['generated_source'])
        self.assertNotIn('sorryAx', result['axiom_output'])
        c.approve(source, LANG / 'apps', spec, self.authority, 'inventory', LEAN)
        checked = c.check_contract(source, LANG / 'apps', spec, self.authority, 'inventory',
                                   {'stock': 5, 'amount': 2}, LEAN)
        self.assertEqual([3], checked['value']['values'])
        self.assertTrue(checked['proof_applies_to_input'])
        self.assert_code('E_REFINEMENT', lambda: c.check_contract(source, LANG / 'apps', spec, self.authority, 'inventory', {'stock': -1, 'amount': 1}, LEAN))

    def test_cli_workflow_and_output_json(self):
        env = {**os.environ, 'PYTHONPATH': str(LANG)}
        args = [sys.executable, '-m', 'primordial', 'contract']
        common = [str(self.source), '--root', str(self.root), '--spec', str(self.spec_path),
                  '--authority-dir', str(self.authority), '--approval-name', 'cli', '--json']
        for action in ('approve', 'check'):
            cmd = args + [action] + common + (['--inputs', '{"x":2}'] if action == 'check' else [])
            result = subprocess.run(cmd, env=env, text=True, capture_output=True, timeout=15)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertNotEqual('error', json.loads(result.stdout)['status'])
        failed = subprocess.run(args + ['check'] + common + ['--inputs', '{"x":-1}'], env=env,
                                text=True, capture_output=True, timeout=15)
        self.assertEqual(1, failed.returncode)
        self.assertEqual('E_REFINEMENT', json.loads(failed.stdout)['diagnostic']['code'])


if __name__ == '__main__':
    unittest.main()
