# SPDX-License-Identifier: AGPL-3.0-or-later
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


def _resolve_default_lean():
    override = os.environ.get('PRIMORDIAL_LEAN')
    if override:
        return Path(override)
    pinned = Path('/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean')
    if pinned.is_file():
        return pinned
    elan_root = Path.home() / '.elan' / 'toolchains'
    if elan_root.is_dir():
        for tc in sorted(elan_root.iterdir(), reverse=True):
            cand = tc / 'bin' / 'lean'
            if cand.is_file():
                return cand
    found = shutil.which('lean')
    return Path(found) if found else pinned


LEAN = _resolve_default_lean()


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

    # ----------------------------------------------------------- hardening (proofs_revalidation_r1 D3, symlink loops)

    UNUSED_SOURCE = '''module example;
fn lazy(x: I64) -> Bool { return false && x + 1 == 0; }
fn ignore(a: I64, b: I64) -> I64 { return a; }
fn k(a: I64, b: I64) -> I64 { return a; }
fn via_k(x: I64) -> I64 { return k(x, 1); }
fn unused_let(x: I64) -> I64 { let dead = x * 2; return x; }
fn const_fn(x: I64) -> I64 { return 5; }
fn fine(x: I64) -> I64 { return x + 1; }
'''
    # The validator's exact cases (translator-unused-variable.json): every binder shape the translator can leave unused.
    UNUSED_TRUE = {
        'constant_expected_term': ('fine', {'x': {}}, 2, {'x': [1]}, {'x': 1}, 2),
        'lazy_and_constant_false': ('lazy', {'x': {}}, False, {'x': [9223372036854775807, 0]}, {'x': 0}, False),
        'entry_unused_parameter': ('ignore', {'a': {}, 'b': {}}, {'input': 'a'}, {'a': [1, 2], 'b': [0]}, {'a': 2, 'b': 0}, 2),
        'callee_unused_parameter': ('via_k', {'x': {}}, {'input': 'x'}, {'x': [1, 2]}, {'x': 1}, 1),
        'unused_let_binding': ('unused_let', {'x': {}}, {'input': 'x'}, {'x': [1, 2]}, {'x': 2}, 2),
        'constant_function_body': ('const_fn', {'x': {}}, 5, {'x': [1]}, {'x': 1}, 5),
    }
    UNUSED_WRONG = {
        'entry_unused_parameter_wrong_spec': ('ignore', {'a': {}, 'b': {}}, {'input': 'b'}, {'a': [1, 2], 'b': [0]}),
        'constant_function_wrong_value': ('const_fn', {'x': {}}, 6, {'x': [1]}),
        'constant_expected_wrong_value': ('fine', {'x': {}}, 3, {'x': [1]}),
    }

    def unused_spec(self, entry, inputs, expected, domains):
        self.spec = {'schema': c.SCHEMA, 'entry': entry, 'inputs': inputs, 'output': {}, 'expected': expected,
                     'proof': {'kind': 'finite', 'domains': domains}}
        self.write_spec()

    def test_unused_binders_prove_true_obligations_and_wrong_ones_still_fail(self):
        self.source.write_text(self.UNUSED_SOURCE)
        for name, (entry, inputs, expected, domains, point, value) in self.UNUSED_TRUE.items():
            with self.subTest(case=name):
                self.unused_spec(entry, inputs, expected, domains)
                result = c.prove(self.source, self.root, self.spec_path, LEAN)
                self.assertEqual('proved', result['status'])
                count = 1
                for domain in domains.values():
                    count *= len(domain)
                self.assertEqual(count, result['cases'])
                self.assertIn('set_option linter.unusedVariables false', result['generated_source'])
                self.assertNotIn('sorryAx', result['axiom_output'])
                self.assertEqual(count, result['axiom_output'].count('PrimordialContract.obligation_'))
                self.approve(name, lean=LEAN)
                checked = self.check(point, name, lean=LEAN)
                self.assertEqual(value, checked['value'])
                self.assertTrue(checked['proof_applies_to_input'])
        for name, (entry, inputs, expected, domains) in self.UNUSED_WRONG.items():
            with self.subTest(case=name):
                self.unused_spec(entry, inputs, expected, domains)
                with self.assertRaises(Diagnostic) as caught:
                    c.prove(self.source, self.root, self.spec_path, LEAN)
                self.assertEqual('E_CONTRACT_PROOF', caught.exception.code)
                self.assertIn('Lean rejected the finite obligation', caught.exception.message)
                self.assertNotIn('linter', caught.exception.message, 'a false obligation is a kernel/elaborator verdict')
                self.assertIn('decide', caught.exception.message)
                self.assert_code('E_CONTRACT_PROOF', lambda: self.approve('wrong-' + name, lean=LEAN))
                self.assertFalse((self.authority / ('wrong-' + name + '.json')).exists(), 'no approval for a refused proof')
        # The real CLI on one unused-binder case: prove, then approve and check.
        entry, inputs, expected, domains, point, value = self.UNUSED_TRUE['entry_unused_parameter']
        self.unused_spec(entry, inputs, expected, domains)
        env = {**os.environ, 'PYTHONPATH': str(LANG)}
        args = [sys.executable, '-m', 'primordial', 'contract']
        common = [str(self.source), '--root', str(self.root), '--spec', str(self.spec_path), '--lean', str(LEAN), '--json']
        proved = subprocess.run(args + ['prove'] + common, env=env, text=True, capture_output=True, timeout=120)
        self.assertEqual(0, proved.returncode, proved.stdout + proved.stderr)
        self.assertEqual(('proved', 2), (json.loads(proved.stdout)['status'], json.loads(proved.stdout)['cases']))
        authority = ['--authority-dir', str(self.authority), '--approval-name', 'cli-unused']
        approved = subprocess.run(args + ['approve'] + common + authority, env=env, text=True, capture_output=True, timeout=120)
        self.assertEqual(0, approved.returncode, approved.stdout + approved.stderr)
        checked = subprocess.run(args + ['check'] + common + authority + ['--inputs', json.dumps(point)], env=env, text=True, capture_output=True, timeout=120)
        self.assertEqual(0, checked.returncode, checked.stdout + checked.stderr)
        self.assertEqual(value, json.loads(checked.stdout)['value'])

    def test_warnings_stay_errors_and_the_kernel_verdict_is_unchanged(self):
        self.source.write_text(self.UNUSED_SOURCE)
        self.unused_spec('fine', {'x': {}}, {'op': 'add', 'args': [{'input': 'x'}, 1]}, {'x': [1, 2]})
        program, fn, name, spec, _, _ = c.prepare(self.source, self.root, self.spec_path)
        text, count = c.proof_source(program, fn, name, spec)
        lines = text.splitlines()
        self.assertEqual(2, count)
        option = lines.index('set_option linter.unusedVariables false')
        self.assertEqual('namespace PrimordialContract', lines[option - 1].strip(), 'the option follows the namespace line')
        self.assertTrue(all(not line.startswith('def f') for line in lines[:option]), 'the option precedes every generated definition')
        self.assertNotIn('linter', c.read_bytes(c.PROOFS / 'ContractModel.lean').decode('utf-8'), 'the model header is untouched')
        proved = c.run_lean(LEAN, text, count)
        self.assertEqual(count, proved['cases'])
        self.assertEqual(c.digest(text.encode()), proved['proof_sha256'], 'the option is inside the hashed source')
        # sorry: still refused, because -DwarningAsError=true stays on the command line for every other warning.
        sorry = text.replace(':= by decide', ':= by sorry', 1)
        with self.assertRaises(Diagnostic) as caught:
            c.run_lean(LEAN, sorry, count)
        self.assertEqual('E_CONTRACT_PROOF', caught.exception.code)
        self.assertIn('sorry', caught.exception.message)
        # A false statement: the kernel/elaborator verdict, independent of any linter setting.
        false = text.replace(') = true := by decide', ') = false := by decide', 1)
        with self.assertRaises(Diagnostic) as caught:
            c.run_lean(LEAN, false, count)
        self.assertEqual('E_CONTRACT_PROOF', caught.exception.code)
        self.assertIn('Lean rejected the finite obligation', caught.exception.message)
        self.assertIn('decide', caught.exception.message)
        # With the linter back on, an unused binder is refused and the message says a linter, not the kernel, did it.
        self.unused_spec('const_fn', {'x': {}}, 5, {'x': [1]})
        program, fn, name, spec, _, _ = c.prepare(self.source, self.root, self.spec_path)
        text, count = c.proof_source(program, fn, name, spec)
        with self.assertRaises(Diagnostic) as caught:
            c.run_lean(LEAN, text.replace('set_option linter.unusedVariables false', 'set_option linter.unusedVariables true'), count)
        self.assertEqual('E_CONTRACT_PROOF', caught.exception.code)
        self.assertIn('linter promoted to an error (not a kernel verdict)', caught.exception.message)
        self.assertIn('not explicitly referenced', caught.exception.message)
        self.assertEqual(count, c.run_lean(LEAN, text, count)['cases'], 'the generated source itself proves')

    def test_symlink_loops_are_host_io_through_the_cli(self):
        """A self-referential symlink at the source, root, spec, authority or Lean path is E_HOST_IO on every supported
        Python (3.11/3.12 raise RuntimeError from Path.resolve), never a traceback, and writes no approval."""
        loop = self.base / 'loop'
        loop.symlink_to('loop')
        self.spec['proof'] = {'kind': 'finite', 'domains': {'x': [1, 2]}}
        self.write_spec()
        env = {**os.environ, 'PYTHONPATH': str(LANG)}
        args = [sys.executable, '-m', 'primordial', 'contract']
        before = sorted(p.name for p in self.authority.iterdir())
        cases = {'source': (loop, self.root, self.spec_path, self.authority, LEAN),
                 'root': (self.source, loop, self.spec_path, self.authority, LEAN),
                 'spec': (self.source, self.root, loop, self.authority, LEAN),
                 'authority': (self.source, self.root, self.spec_path, loop, LEAN),
                 'lean': (self.source, self.root, self.spec_path, self.authority, loop)}
        for site, (source, root, spec, authority, lean) in cases.items():
            with self.subTest(site=site):
                command = args + ['approve', str(source), '--root', str(root), '--spec', str(spec), '--authority-dir', str(authority),
                                  '--approval-name', 'loop-' + site, '--lean', str(lean), '--json']
                process = subprocess.run(command, env=env, text=True, capture_output=True, timeout=120)
                self.assertEqual(1, process.returncode, process.stdout)
                self.assertEqual('', process.stderr, 'a symlink loop must not surface as a Python traceback')
                self.assertEqual('E_HOST_IO', json.loads(process.stdout)['diagnostic']['code'])
        self.assertEqual(before, sorted(p.name for p in self.authority.iterdir()), 'no approval written')
        self.assertEqual('approved', self.approve('control', lean=LEAN)['status'])


if __name__ == '__main__':
    unittest.main()
