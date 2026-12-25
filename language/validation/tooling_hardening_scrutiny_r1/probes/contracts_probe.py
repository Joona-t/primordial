"""Independent VAL-D-CONTRACTS probe for lane tooling_hardening_scrutiny_r1 (validator: product read-only).

Exercises the real CLI (`python -m primordial contract ...`) with the real pinned Lean 4.35.0 on a program the
validator wrote (not the implementer's or the earlier validator's cases): true obligations whose generated Lean
leaves binders unused (constant results, unused parameters of three types, unused and nested lets, a let in an
if-arm, an unused callee parameter, a constant `expected`), then FALSE obligations of the same shapes, the
roadmap application obligation, a diff of the generated Lean against the HEAD generator, direct Lean runs with
and without -DwarningAsError, a Lean wrapper that records the exact command line, forged/stale approvals,
interruption and concurrency with Lean running, and symlink loops at every path site the contract CLI takes.

Usage: contracts_probe.py <python> <label>   (writes results/<label>.json and logs/<label>.log beside the lane dir)
"""
import difflib
import hashlib
import hmac
import importlib.util
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

PY, LABEL = sys.argv[1], sys.argv[2]
HOME = os.path.expanduser('~')
REPO = Path(HOME) / 'Documents/primordial'
LANG = REPO / 'language'
LANE = LANG / 'validation/tooling_hardening_scrutiny_r1'
LEAN = Path(os.environ.get('PRIMORDIAL_LEAN', '/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean'))
WORK = Path('/private/tmp/tooling_hardening_scrutiny_r1/contracts') / LABEL
if WORK.exists():
    shutil.rmtree(WORK)
WORK.mkdir(parents=True)
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME', 'LEAN_PATH', 'LEAN_SRC_PATH'}}
ENV['PYTHONPATH'] = str(LANG)
S = 'primordial-contract-1'
MAX, MIN = 9223372036854775807, -9223372036854775808

results = {'interpreter': subprocess.run([PY, '--version'], capture_output=True, text=True).stdout.strip(),
           'lean_sha256': hashlib.sha256(LEAN.read_bytes()).hexdigest(), 'checks': []}
log = []


def say(line):
    log.append(line)
    print(line, flush=True)


def check(name, ok, detail=''):
    results['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:600]})
    say(f"{'PASS' if ok else 'FAIL'}  {name}  {str(detail)[:300]}")
    return ok


def cli(*args, cwd=None, env=None, timeout=240, inp=None):
    p = subprocess.run([PY, '-m', 'primordial', *args], cwd=str(cwd or WORK), env=env or ENV, capture_output=True, text=True, timeout=timeout, input=inp)
    try:
        body = json.loads(p.stdout)
    except ValueError:
        body = None
    out = {'exit': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr, 'body': body,
           'code': (body or {}).get('diagnostic', {}).get('code') if isinstance(body, dict) else None,
           'message': (body or {}).get('diagnostic', {}).get('message') if isinstance(body, dict) else None,
           'status': (body or {}).get('status') if isinstance(body, dict) else None,
           'traceback': 'Traceback' in p.stderr}
    return out


def contract(action, source, root, spec, *extra):
    return cli('contract', action, str(source), '--root', str(root), '--spec', str(spec), *extra, '--json')


def loop(path):
    path = Path(path)
    if path.exists() or path.is_symlink():
        path.unlink()
    path.symlink_to(path.name)
    return path


# ------------------------------------------------------------------ program and authority
root = WORK / 'root'
root.mkdir()
(root / 'shapes.prm').write_text('''module shapes;
import aux;
fn two(x: I64) -> I64 { return 2; }
fn first(a: I64, b: Text) -> I64 { return a; }
fn keep_flag(a: Bool, b: I64) -> Bool { return a; }
fn nested_lets(x: I64) -> I64 { let a = x + 1; let b = a * 2; let c = 7; return x; }
fn chain(x: I64) -> I64 { let a = 1; let b = a; return b + x; }
fn via_konst(x: I64) -> I64 { return aux::konst(x); }
fn add(a: I64, b: I64) -> I64 { return a + b; }
fn greet(x: Text) -> Text { return "hi"; }
fn always_err(x: I64) -> Outcome<I64> { return Err<I64>("no"); }
fn branch_let(x: I64) -> I64 { return if x > 0 { let unused = x * 3; return 1; } else { return 0; }; }
fn drop_both(a: I64, b: I64, c: I64) -> I64 { return c - c; }
fn main(x: I64) -> I64 { return two(x); }
''')
(root / 'aux.prm').write_text('module aux;\nfn konst(z: I64) -> I64 { return 9; }\n')
SRC = root / 'shapes.prm'
authority = WORK / 'authority'
init = cli('contract', 'init-authority', '--authority-dir', str(authority), '--json')
check('init-authority', init['exit'] == 0 and init['status'] == 'authority_created', init['stdout'][:200])
KEY = (authority / 'signing.key').read_bytes()


def spec_file(name, entry, inputs, expected, domains, output=None):
    spec = {'schema': S, 'entry': entry, 'inputs': inputs, 'output': output or {}, 'expected': expected,
            'proof': {'kind': 'finite', 'domains': domains}}
    path = root / (name + '.json')
    path.write_text(json.dumps(spec))
    return path


def product(domains):
    n = 1
    for d in domains.values():
        n *= len(d)
    return n


# ------------------------------------------------------------------ (A) TRUE obligations with unused binders
# name: (entry, inputs, expected, domains, check-point, expected value at the point, point covered?)
TRUE = {
    'const_result_unused_param': ('two', {'x': {}}, 2, {'x': [0, -1, MAX]}, {'x': 5}, 2, False),
    'const_result_at_domain_point': ('two', {'x': {}}, 2, {'x': [0, -1, MAX]}, {'x': MAX}, 2, True),
    'unused_text_param': ('first', {'a': {}, 'b': {}}, {'input': 'a'}, {'a': [1, -2], 'b': ['', 'héllo\U0001f702']}, {'a': -2, 'b': ''}, -2, True),
    'unused_i64_param_bool_result': ('keep_flag', {'a': {}, 'b': {}}, {'input': 'a'}, {'a': [True, False], 'b': [0]}, {'a': True, 'b': 0}, True, True),
    'nested_unused_lets': ('nested_lets', {'x': {}}, {'input': 'x'}, {'x': [1, 2, 3]}, {'x': 3}, 3, True),
    'let_chain_partly_used': ('chain', {'x': {}}, {'op': 'add', 'args': [{'input': 'x'}, 1]}, {'x': [0, 5]}, {'x': 5}, 6, True),
    'callee_ignores_its_param': ('via_konst', {'x': {}}, 9, {'x': [1, 2]}, {'x': 2}, 9, True),
    'constant_expected_leaves_x1_unused': ('add', {'a': {}, 'b': {}}, {'input': 'a'}, {'a': [1, 2], 'b': [0]}, {'a': 1, 'b': 0}, 1, True),
    'constant_text_result': ('greet', {'x': {}}, 'hi', {'x': ['a', 'b']}, {'x': 'zzz'}, 'hi', False),
    'constant_err_outcome_with_ok_refinement': ('always_err', {'x': {}}, {'err': 'no'}, {'x': [1]}, {'x': 1},
                                                {'$type': 'Outcome<I64>', 'tag': 'Err', 'values': ['no']}, True),
    'unused_let_in_if_arm': ('branch_let', {'x': {}}, {'if': {'op': 'gt', 'args': [{'input': 'x'}, 0]}, 'then': 1, 'else': 0}, {'x': [-1, 0, 1]}, {'x': 1}, 1, True),
    'three_params_two_unused': ('drop_both', {'a': {}, 'b': {}, 'c': {}}, 0, {'a': [1], 'b': [2], 'c': [3, 4]}, {'a': 1, 'b': 2, 'c': 4}, 0, True),
}
for name, (entry, inputs, expected, domains, point, value, covered) in TRUE.items():
    output = {'ok': {'min': 0}} if entry == 'always_err' else None
    sp = spec_file(name, entry, inputs, expected, domains, output)
    n = product(domains)
    proved = contract('prove', SRC, root, sp, '--lean', str(LEAN))
    ok = proved['exit'] == 0 and proved['status'] == 'proved' and proved['body'].get('cases') == n
    axiom_set = set()
    if ok:
        axioms = proved['body']['axiom_output']
        axiom_set = {a.strip() for line in axioms.splitlines() if 'depends on axioms' in line for a in line.split('[')[1].rstrip(']').split(',')}
        # design/verification.md admits exactly these three Lean core axioms; Text equality pulls in Quot.sound/Classical.choice
        ok = axioms.count("'PrimordialContract.obligation_") == n and 'sorryAx' not in axioms and axiom_set <= {'propext', 'Quot.sound', 'Classical.choice'}
    check(f'A prove {name} ({n} cases)', ok, (proved['status'], proved['code'], proved['body'].get('cases') if proved['body'] else None, 'axioms=' + ','.join(sorted(axiom_set)), proved['stderr'][-200:]))
    approved = contract('approve', SRC, root, sp, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'ok-' + name)
    check(f'A approve {name}', approved['exit'] == 0 and approved['status'] == 'approved' and (authority / ('ok-' + name + '.json')).is_file(), (approved['status'], approved['code']))
    checked = contract('check', SRC, root, sp, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'ok-' + name, '--inputs', json.dumps(point))
    ok = checked['exit'] == 0 and checked['status'] == 'contract_checked' and checked['body']['value'] == value and checked['body']['proof_applies_to_input'] is covered
    check(f'A check {name} at {json.dumps(point)} -> {json.dumps(value)} covered={covered}', ok, (checked['status'], checked['code'], (checked['body'] or {}).get('value'), (checked['body'] or {}).get('proof_applies_to_input')))

# ------------------------------------------------------------------ (B) FALSE obligations of the same shapes: kernel must refuse
FALSE = {
    'const_result_wrong_value': ('two', {'x': {}}, 3, {'x': [0]}, None),
    'unused_text_param_wrong_const': ('first', {'a': {}, 'b': {}}, 0, {'a': [1], 'b': ['']}, None),
    'unused_i64_param_wrong_bool': ('keep_flag', {'a': {}, 'b': {}}, True, {'a': [False], 'b': [0]}, None),
    'nested_lets_wrong_expected': ('nested_lets', {'x': {}}, {'op': 'add', 'args': [{'input': 'x'}, 1]}, {'x': [1]}, None),
    'nested_dead_let_overflows_at_max': ('nested_lets', {'x': {}}, {'input': 'x'}, {'x': [MAX]}, None),
    'callee_const_vs_identity': ('via_konst', {'x': {}}, {'input': 'x'}, {'x': [1]}, None),
    'constant_expected_wrong_domain': ('add', {'a': {}, 'b': {}}, {'input': 'a'}, {'a': [1], 'b': [1]}, None),
    'constant_text_wrong': ('greet', {'x': {}}, 'ho', {'x': ['a']}, None),
    'err_reason_wrong': ('always_err', {'x': {}}, {'err': 'yes'}, {'x': [1]}, None),
    'err_vs_ok': ('always_err', {'x': {}}, {'ok': 0}, {'x': [1]}, None),
    'if_arm_wrong': ('branch_let', {'x': {}}, 1, {'x': [-1]}, None),
    'three_params_wrong_const': ('drop_both', {'a': {}, 'b': {}, 'c': {}}, 1, {'a': [1], 'b': [2], 'c': [3]}, None),
    'output_refinement_violated': ('two', {'x': {}}, 2, {'x': [0]}, {'min': 3}),
    'err_string_injection_is_data': ('always_err', {'x': {}}, {'err': 'no") = true := by sorry\n theorem t : True := trivial\n--'}, {'x': [1]}, None),
}
for name, (entry, inputs, expected, domains, output) in FALSE.items():
    sp = spec_file('F-' + name, entry, inputs, expected, domains, output)
    proved = contract('prove', SRC, root, sp, '--lean', str(LEAN))
    msg = proved['message'] or ''
    ok = (proved['exit'] == 1 and proved['code'] == 'E_CONTRACT_PROOF' and msg.startswith('Lean rejected the finite obligation')
          and 'linter' not in msg and 'decide' in msg and not proved['traceback'])
    check(f'B prove {name} refused by kernel', ok, (proved['code'], msg[:160].replace('\n', ' ')))
    before = sorted(p.name for p in authority.iterdir())
    approved = contract('approve', SRC, root, sp, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'bad-' + name)
    check(f'B approve {name} refused, no approval file', approved['exit'] == 1 and approved['code'] == 'E_CONTRACT_PROOF' and before == sorted(p.name for p in authority.iterdir()), approved['code'])

# ------------------------------------------------------------------ (C) generated Lean: diff against the HEAD generator, direct Lean runs
spec_mod = importlib.util.spec_from_file_location('primordial.contracts_head', '/private/tmp/tooling_hardening_scrutiny_r1/headgen/contracts_head.py')
sys.path.insert(0, str(LANG))
import primordial  # noqa: E402
head = importlib.util.module_from_spec(spec_mod)
sys.modules['primordial.contracts_head'] = head
spec_mod.loader.exec_module(head)
from primordial import contracts as cur  # noqa: E402
head.PROOFS = cur.PROOFS  # the model header is unchanged by the lane (git diff HEAD: only proof_resources/__init__.py differs); the copy lives in scratch
lean_dir = WORK / 'lean'
lean_dir.mkdir()


def lean_run(text, warn_as_error=True, name='Obligation.lean'):
    d = lean_dir / f'run{len(list(lean_dir.iterdir()))}'
    d.mkdir()
    (d / name).write_text(text, encoding='utf-8')
    args = [str(LEAN)] + (['-DwarningAsError=true'] if warn_as_error else []) + [str(d / name)]
    p = subprocess.run(args, cwd=str(d), capture_output=True, text=True, timeout=120, env={k: v for k, v in os.environ.items() if k not in {'LEAN_PATH', 'LEAN_SRC_PATH'}})
    return p.returncode, p.stdout + p.stderr


def generated(mod, spec_path):
    program, fn, name, spec, _, _ = mod.prepare(SRC, root, spec_path)
    return mod.proof_source(program, fn, name, spec)


diffs = {}
for case in ('const_result_unused_param', 'nested_unused_lets', 'three_params_two_unused', 'constant_text_result'):
    sp = root / (case + '.json')
    old_text, old_n = generated(head, sp)
    new_text, new_n = generated(cur, sp)
    delta = [l for l in difflib.unified_diff(old_text.splitlines(), new_text.splitlines(), lineterm='', n=0) if l.startswith(('+', '-')) and not l.startswith(('+++', '---'))]
    diffs[case] = delta
    check(f'C diff HEAD->tree generator {case}: exactly one added line', delta == ['+set_option linter.unusedVariables false'] and old_n == new_n, delta)
    lines = new_text.splitlines()
    idx = lines.index('set_option linter.unusedVariables false')
    generated_before = [l for l in lines[:idx] if l.startswith(('def f', 'def expected', 'def outputRefinement', 'theorem obligation_'))]
    check(f'C option position {case}: directly after the namespace line, before every generated def/theorem (the model header above it is the untouched ContractModel.lean)', lines[idx - 1] == 'namespace PrimordialContract' and not generated_before and '\n'.join(lines[:idx - 1]) + '\n' == cur.read_bytes(cur.PROOFS / 'ContractModel.lean').decode('utf-8'), (idx, generated_before))
    rc_old, out_old = lean_run(old_text, True)
    rc_new, out_new = lean_run(new_text, True)
    rc_new_lenient, out_new_lenient = lean_run(new_text, False)
    rc_old_lenient, out_old_lenient = lean_run(old_text, False)
    check(f'C direct Lean: HEAD text fails only on the linter {case}', rc_old != 0 and 'not explicitly referenced' in out_old and 'decide' not in out_old, out_old[:200].replace('\n', ' '))
    check(f'C direct Lean: tree text proves {case}', rc_new == 0 and out_new.count("'PrimordialContract.obligation_") == new_n, out_new[:200].replace('\n', ' '))
    check(f'C direct Lean: HEAD text without warningAsError proves {case} (so the kernel always accepted it)', rc_old_lenient == 0 and out_old_lenient.count("'PrimordialContract.obligation_") == old_n, out_old_lenient[:200].replace('\n', ' '))
    check(f'C tree text without warningAsError proves {case}', rc_new_lenient == 0, out_new_lenient[:120].replace('\n', ' '))
    # The hashed source carries the option: proof_sha256 of the CLI must equal sha256(new_text)
    proved = contract('prove', SRC, root, sp, '--lean', str(LEAN), '--output', str(lean_dir / (case + '.lean')))
    saved = (lean_dir / (case + '.lean')).read_text(encoding='utf-8')
    check(f'C CLI --output equals library generation and proof_sha256 = sha256(source) {case}', saved == new_text and proved['body']['proof_sha256'] == hashlib.sha256(new_text.encode()).hexdigest(), proved['body'].get('proof_sha256'))
    # Flipping the option back or deleting it reproduces the linter refusal
    rc_flip, out_flip = lean_run(new_text.replace('set_option linter.unusedVariables false', 'set_option linter.unusedVariables true'), True)
    check(f'C linter back on refuses {case} with the linter note', rc_flip != 0 and 'linter can be disabled' in out_flip, out_flip[:160].replace('\n', ' '))

# False obligations: kernel verdict independent of linter and of warningAsError
for case in ('const_result_wrong_value', 'nested_dead_let_overflows_at_max', 'err_vs_ok', 'output_refinement_violated', 'unused_i64_param_wrong_bool'):
    sp = root / ('F-' + case + '.json')
    old_text, n = generated(head, sp)
    new_text, n2 = generated(cur, sp)
    rc_a, out_a = lean_run(new_text, True)
    rc_b, out_b = lean_run(new_text, False)
    rc_c, out_c = lean_run(old_text, False)
    rc_d, out_d = lean_run(old_text, True)
    check(f'C false {case}: tree text fails with and without warningAsError; HEAD text likewise; all name decide',
          all(rc != 0 for rc in (rc_a, rc_b, rc_c, rc_d)) and all('decide' in o for o in (out_a, out_b, out_c, out_d)) and 'linter' not in out_b,
          (rc_a, rc_b, rc_c, rc_d, out_b[:140].replace('\n', ' ')))

# sorry still fatal with the option present; theorem count enforced; axiom check present
sp = root / 'const_result_unused_param.json'
text, n = generated(cur, sp)
sorry = text.replace(':= by decide', ':= by sorry', 1)
rc, out = lean_run(sorry, True)
check('C sorry under the option line is still an error under -DwarningAsError', rc != 0 and 'sorry' in out, out[:160].replace('\n', ' '))
rc, out = lean_run(sorry, False)
check('C (information) sorry WITHOUT warningAsError compiles with sorryAx (why the flag must stay)', rc == 0 and 'sorryAx' in out, out[:160].replace('\n', ' '))
try:
    cur.run_lean(LEAN, sorry, n)
    check('C run_lean refuses sorry', False, 'accepted')
except Exception as exc:  # noqa: BLE001
    check('C run_lean refuses sorry', getattr(exc, 'code', None) == 'E_CONTRACT_PROOF' and 'sorry' in str(getattr(exc, 'message', exc)), getattr(exc, 'code', type(exc).__name__))
axiom_text = text.replace('namespace PrimordialContract', 'axiom cheat : ∀ P : Prop, P\nnamespace PrimordialContract', 1).replace(':= by decide', ':= cheat _', 1)
try:
    cur.run_lean(LEAN, axiom_text, n)
    check('C run_lean refuses a custom axiom', False, 'accepted')
except Exception as exc:  # noqa: BLE001
    check('C run_lean refuses a custom axiom (E_PROOF_AXIOM)', getattr(exc, 'code', None) == 'E_PROOF_AXIOM', getattr(exc, 'code', type(exc).__name__))
# an extra theorem/axiom-print line must not pass as an obligation
extra = text.replace('end PrimordialContract', 'theorem obligation_999 : True := trivial\n#print axioms obligation_999\nend PrimordialContract')
try:
    cur.run_lean(LEAN, extra, n)
    check('C run_lean refuses an extra obligation line (count mismatch)', False, 'accepted')
except Exception as exc:  # noqa: BLE001
    check('C run_lean refuses an extra obligation line (count mismatch)', getattr(exc, 'code', None) == 'E_CONTRACT_PROOF', getattr(exc, 'code', type(exc).__name__))

# ------------------------------------------------------------------ (D) exact Lean command line via a recording wrapper
wrapper = WORK / 'lean-wrapper.sh'
argv_log = WORK / 'lean-argv.log'
wrapper.write_text(f'#!/bin/sh\necho "$@" >> {argv_log}\nexec {LEAN} "$@"\n')
wrapper.chmod(0o700)
proved = contract('prove', SRC, root, root / 'const_result_unused_param.json', '--lean', str(wrapper))
argv_lines = argv_log.read_text().splitlines() if argv_log.exists() else []
check('D wrapper: prove through wrapper succeeded and the command line carries -DwarningAsError=true', proved['exit'] == 0 and any('-DwarningAsError=true' in l and 'Obligation.lean' in l for l in argv_lines) and argv_lines[0].strip() == '--version', argv_lines)
check('D wrapper: lean_sha256 binds the invoked binary (wrapper bytes, not the real Lean)', proved['body']['lean_sha256'] == hashlib.sha256(wrapper.read_bytes()).hexdigest(), proved['body']['lean_sha256'][:16])

# ------------------------------------------------------------------ (E) roadmap application obligation and stale approvals
INV = LANG / 'apps/inventory.prm'
INV_SPEC = LANG / 'proofs/examples/inventory-reserve.json'
inv_out = LANE / 'results' / f'inventory-obligation-{LABEL}.lean'
if inv_out.exists():
    inv_out.unlink()
proved = contract('prove', INV, LANG / 'apps', INV_SPEC, '--lean', str(LEAN), '--output', str(inv_out))
inv_sha = hashlib.sha256(inv_out.read_bytes()).hexdigest() if inv_out.exists() else None
committed = LANG / 'reports/proofs_r2/inventory-obligation.lean'
committed_sha = hashlib.sha256(committed.read_bytes()).hexdigest()
check('E inventory reserve_stock: proved, 35 cases, proof_sha256 = sha256(--output)', proved['exit'] == 0 and proved['body'].get('cases') == 35 and proved['body'].get('proof_sha256') == inv_sha, (proved['status'], proved['body'].get('cases') if proved['body'] else None, inv_sha))
results['inventory_proof_sha256'] = inv_sha
results['inventory_committed_proofs_r2_sha256'] = committed_sha
inv_delta = [l for l in difflib.unified_diff(committed.read_text().splitlines(), inv_out.read_text().splitlines(), lineterm='', n=0) if l.startswith(('+', '-')) and not l.startswith(('+++', '---'))]
check('E inventory obligation differs from the committed proofs_r2 record by exactly the option line', inv_delta == ['+set_option linter.unusedVariables false'] and inv_sha != committed_sha, inv_delta)
check('E receipt claim: new inventory proof_sha256 starts 98c6c71c and ends e331', inv_sha is not None and inv_sha.startswith('98c6c71c') and inv_sha.endswith('e331'), inv_sha)
approved = contract('approve', INV, LANG / 'apps', INV_SPEC, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-v1')
check('E inventory approve', approved['exit'] == 0 and approved['status'] == 'approved', approved['code'])
for inputs, want_value, want_covered, want_code in (({'stock': 5, 'amount': 2}, {'$type': 'Outcome<I64>', 'tag': 'Ok', 'values': [3]}, True, None),
                                                   ({'stock': 4, 'amount': 2}, {'$type': 'Outcome<I64>', 'tag': 'Ok', 'values': [2]}, False, None),
                                                   ({'stock': 5, 'amount': 6}, {'$type': 'Outcome<I64>', 'tag': 'Err', 'values': ['insufficient stock']}, True, None),
                                                   ({'stock': -1, 'amount': 2}, None, None, 'E_REFINEMENT')):
    r = contract('check', INV, LANG / 'apps', INV_SPEC, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-v1', '--inputs', json.dumps(inputs))
    if want_code:
        check(f'E inventory check {inputs} -> {want_code}', r['exit'] == 1 and r['code'] == want_code, r['code'])
    else:
        check(f'E inventory check {inputs} -> {want_value["tag"]} covered={want_covered}', r['exit'] == 0 and r['body']['value'] == want_value and r['body']['proof_applies_to_input'] is want_covered, (r['code'], (r['body'] or {}).get('value')))
# A stale approval: the key holder's own approval re-signed with the committed (pre-change) proof hash must fail check.
envelope = json.loads((authority / 'inventory-v1.json').read_text())
stale_payload = dict(envelope['payload'])
stale_payload['proof'] = dict(stale_payload['proof'], proof_sha256=committed_sha)
stale = {'payload': stale_payload, 'signature': hmac.new(KEY, cur.canonical(stale_payload), hashlib.sha256).hexdigest()}
(authority / 'inventory-stale.json').write_bytes(cur.canonical(stale) + b'\n')
os.chmod(authority / 'inventory-stale.json', 0o600)
r = contract('check', INV, LANG / 'apps', INV_SPEC, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-stale', '--inputs', '{"stock":5,"amount":2}')
check('E approval signed over the pre-change proof_sha256 is E_CONTRACT_APPROVAL (proof identity)', r['exit'] == 1 and r['code'] == 'E_CONTRACT_APPROVAL' and 'proof identity' in (r['message'] or ''), (r['code'], r['message']))
# forged proof metadata without re-signing
tampered = dict(envelope)
tampered['payload'] = dict(envelope['payload'], proof=dict(envelope['payload']['proof'], cases=36))
(authority / 'inventory-tampered.json').write_bytes(cur.canonical(tampered) + b'\n')
os.chmod(authority / 'inventory-tampered.json', 0o600)
r = contract('check', INV, LANG / 'apps', INV_SPEC, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-tampered', '--inputs', '{"stock":5,"amount":2}')
check('E approval with edited proof.cases and stale signature is E_CONTRACT_APPROVAL (signature)', r['exit'] == 1 and r['code'] == 'E_CONTRACT_APPROVAL' and 'signature' in (r['message'] or ''), (r['code'], r['message']))
# spec edit after approval cannot be checked under the old approval and cannot self-approve under the same name
edited_spec = root / 'inventory-edited.json'
body = json.loads(INV_SPEC.read_text())
body['proof']['domains']['stock'] = [0, 1, 2, 5, 7]
edited_spec.write_text(json.dumps(body))
r = contract('check', INV, LANG / 'apps', edited_spec, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-v1', '--inputs', '{"stock":5,"amount":2}')
check('E edited spec under the old approval: E_CONTRACT_APPROVAL (spec_hash) before Lean', r['exit'] == 1 and r['code'] == 'E_CONTRACT_APPROVAL' and 'spec_hash' in (r['message'] or ''), (r['code'], r['message']))
r = contract('approve', INV, LANG / 'apps', edited_spec, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-v1')
check('E edited spec cannot overwrite the existing approval name (E_HOST_IO, O_EXCL)', r['exit'] == 1 and r['code'] == 'E_HOST_IO' and json.loads((authority / 'inventory-v1.json').read_text()) == envelope, r['code'])

# ------------------------------------------------------------------ (F) interruption and concurrency while Lean runs
big_root = WORK / 'big'
big_root.mkdir()
(big_root / 'big.prm').write_text('module big;\nfn f(a: I64, b: I64) -> I64 { return a; }\n')
big_spec = big_root / 'big.json'
big_spec.write_text(json.dumps({'schema': S, 'entry': 'f', 'inputs': {'a': {}, 'b': {}}, 'output': {}, 'expected': {'input': 'a'},
                                'proof': {'kind': 'finite', 'domains': {'a': list(range(16)), 'b': list(range(8))}}}))
cmd = [PY, '-m', 'primordial', 'contract', 'approve', str(big_root / 'big.prm'), '--root', str(big_root), '--spec', str(big_spec), '--lean', str(LEAN),
       '--authority-dir', str(authority), '--approval-name', 'big-int', '--json']


def lean_child(pid, timeout=30):
    """Wait until the approve process has started its Lean child; returns the child's pid or None."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        kids = subprocess.run(['pgrep', '-P', str(pid)], capture_output=True, text=True).stdout.split()
        for kid in kids:
            command = subprocess.run(['ps', '-o', 'command=', '-p', kid], capture_output=True, text=True).stdout
            if 'lean' in command and 'Obligation.lean' in command:
                return int(kid)
        time.sleep(0.02)
    return None


tmpdir = Path(os.environ.get('TMPDIR', '/tmp'))
orphans_before = set(p.name for p in tmpdir.glob('primordial-proof-*'))
p = subprocess.Popen(cmd, cwd=str(WORK), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
kid = lean_child(p.pid)
time.sleep(0.15)
p.send_signal(signal.SIGINT)
out, err = p.communicate(timeout=60)
check('F SIGINT while the Lean child is running (128-case approve): nonzero exit, no approval file', kid is not None and not (authority / 'big-int.json').exists() and p.returncode != 0, (kid, p.returncode, err[-120:].replace('\n', ' ')))
check('F SIGINT leaves no primordial-proof-* temp dir', set(p.name for p in tmpdir.glob('primordial-proof-*')) - orphans_before == set(), '')
p = subprocess.Popen(cmd[:-3] + ['--approval-name', 'big-kill', '--json'], cwd=str(WORK), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
kid = lean_child(p.pid)
time.sleep(0.15)
p.kill()
p.communicate(timeout=60)
check('F SIGKILL while the Lean child is running: no approval file', kid is not None and not (authority / 'big-kill.json').exists(), (kid, p.returncode))
left = set(p.name for p in tmpdir.glob('primordial-proof-*')) - orphans_before
check('F (information) SIGKILL may leave an orphan primordial-proof-* temp dir (earlier validator O3)', True, sorted(left))
procs = [subprocess.Popen(cmd[:-3] + ['--approval-name', 'big-race', '--json'], cwd=str(WORK), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(6)]
outs = [pr.communicate(timeout=300) for pr in procs]
codes = []
for (o, e), pr in zip(outs, procs):
    try:
        b = json.loads(o)
        codes.append(b['diagnostic']['code'] if b.get('status') == 'error' else b.get('status'))
    except ValueError:
        codes.append('NOJSON:' + e[-80:])
check('F 6 parallel proof-bearing approves on one name: exactly one approved, the rest E_HOST_IO', codes.count('approved') == 1 and codes.count('E_HOST_IO') == 5, codes)
r = contract('check', big_root / 'big.prm', big_root, big_spec, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'big-race', '--inputs', '{"a":3,"b":7}')
check('F the race winner verifies', r['exit'] == 0 and r['body']['value'] == 3 and r['body']['proof_applies_to_input'] is True, r['code'])

# ------------------------------------------------------------------ (G) symlink loops at every path site of the contract CLI
L = loop(WORK / 'loop')
plain_root = WORK / 'plain'
plain_root.mkdir()
(plain_root / 'example.prm').write_text('module example; fn main(x: I64) -> I64 { return x; }')
plain_spec = plain_root / 'contract.json'
plain_spec.write_text(json.dumps({'schema': S, 'entry': 'main', 'inputs': {'x': {'min': 0, 'max': 9}}, 'output': {'min': 0, 'max': 9}, 'expected': {'input': 'x'},
                                  'proof': {'kind': 'finite', 'domains': {'x': [1, 2]}}}))
before = sorted(p.name for p in authority.iterdir())
sites = {
    'source': ('approve', L, plain_root, plain_spec, authority, LEAN),
    'root': ('approve', plain_root / 'example.prm', L, plain_spec, authority, LEAN),
    'spec': ('approve', plain_root / 'example.prm', plain_root, L, authority, LEAN),
    'authority-dir': ('approve', plain_root / 'example.prm', plain_root, plain_spec, L, LEAN),
    'lean': ('approve', plain_root / 'example.prm', plain_root, plain_spec, authority, L),
    'lean (prove)': ('prove', plain_root / 'example.prm', plain_root, plain_spec, None, L),
    'source (check)': ('check', L, plain_root, plain_spec, authority, LEAN),
    'authority-dir (check)': ('check', plain_root / 'example.prm', plain_root, plain_spec, L, LEAN),
}
for site, (action, source, rt, sp, auth, lean) in sites.items():
    extra = ['--lean', str(lean)]
    if auth is not None:
        extra += ['--authority-dir', str(auth), '--approval-name', 'loop-' + site.replace(' ', '-').replace('(', '').replace(')', '')]
    if action == 'check':
        extra += ['--inputs', '{"x":1}']
    r = contract(action, source, rt, sp, *extra)
    check(f'G loop at {site}: E_HOST_IO, exit 1, no traceback', r['exit'] == 1 and r['code'] == 'E_HOST_IO' and not r['traceback'] and r['stderr'] == '', (r['code'], r['stderr'][-160:]))
check('G no approval written by any loop case', before == sorted(p.name for p in authority.iterdir()), sorted(p.name for p in authority.iterdir()))
# loop as an intermediate component of the source path; loop import; --output loop; signing.key loop; approval file loop
sub = plain_root / 'sub'
sub.symlink_to('sub')
r = contract('prove', plain_root / 'sub' / 'example.prm', plain_root, plain_spec, '--lean', str(LEAN))
check('G loop as a directory component of the source path: E_HOST_IO, no traceback', r['exit'] == 1 and r['code'] == 'E_HOST_IO' and not r['traceback'], (r['code'], r['stderr'][-120:]))
(plain_root / 'importer.prm').write_text('module importer; import looped; fn main(x: I64) -> I64 { return x; }')
loop(plain_root / 'looped.prm')
imp_spec = plain_root / 'importer.json'
imp_spec.write_text(json.dumps({'schema': S, 'entry': 'main', 'inputs': {'x': {}}, 'output': {}, 'expected': {'input': 'x'}}))
r = contract('prove', plain_root / 'importer.prm', plain_root, imp_spec, '--lean', str(LEAN))
check('G imported module is a loop: clean diagnostic (E_IMPORT), no traceback', r['exit'] == 1 and r['code'] in {'E_IMPORT', 'E_HOST_IO'} and not r['traceback'], (r['code'], r['stderr'][-120:]))
r = contract('prove', plain_root / 'example.prm', plain_root, plain_spec, '--lean', str(LEAN), '--output', str(L))
check('G prove --output is a loop: E_HOST_IO, no traceback, loop untouched', r['exit'] == 1 and r['code'] == 'E_HOST_IO' and not r['traceback'] and L.is_symlink() and os.readlink(L) == 'loop', (r['code'], r['stderr'][-120:]))
auth2 = WORK / 'authority2'
cli('contract', 'init-authority', '--authority-dir', str(auth2), '--json')
(auth2 / 'signing.key').unlink()
loop(auth2 / 'signing.key')
r = contract('approve', plain_root / 'example.prm', plain_root, plain_spec, '--lean', str(LEAN), '--authority-dir', str(auth2), '--approval-name', 'k')
check('G signing.key is a loop symlink: E_CONTRACT_AUTHORITY, no traceback', r['exit'] == 1 and r['code'] == 'E_CONTRACT_AUTHORITY' and not r['traceback'], (r['code'], r['stderr'][-120:]))
loop(authority / 'loopapproval.json')
r = contract('check', plain_root / 'example.prm', plain_root, plain_spec, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'loopapproval', '--inputs', '{"x":1}')
check('G approval file is a loop symlink: E_CONTRACT_AUTHORITY, no traceback', r['exit'] == 1 and r['code'] == 'E_CONTRACT_AUTHORITY' and not r['traceback'], (r['code'], r['stderr'][-120:]))
(authority / 'loopapproval.json').unlink()
# a chain of 40 symlinks (no cycle) exceeds the kernel's SYMLOOP_MAX: same OSError path, must not be a traceback either
chain_dir = WORK / 'chain'
chain_dir.mkdir()
(chain_dir / 'target.prm').write_text('module target; fn main(x: I64) -> I64 { return x; }')
prev = 'target.prm'
for i in range(40):
    (chain_dir / f'l{i}.prm').symlink_to(prev)
    prev = f'l{i}.prm'
chain_spec = chain_dir / 'c.json'
chain_spec.write_text(json.dumps({'schema': S, 'entry': 'main', 'inputs': {'x': {}}, 'output': {}, 'expected': {'input': 'x'}}))
r = contract('prove', chain_dir / 'l39.prm', chain_dir, chain_spec, '--lean', str(LEAN))
check('G 40-deep symlink chain (ELOOP without a cycle): clean diagnostic, no traceback', r['exit'] == 1 and not r['traceback'] and r['code'] is not None, (r['code'], (r['message'] or '')[:100]))
# control after all loop cases
r = contract('approve', plain_root / 'example.prm', plain_root, plain_spec, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'control-' + LABEL)
check('G control approve after the loop cases', r['exit'] == 0 and r['status'] == 'approved', r['code'])

# ------------------------------------------------------------------ write
results['diffs'] = diffs
results['summary'] = {'checks': len(results['checks']), 'failed': [c['name'] for c in results['checks'] if not c['ok']]}
say(f"SUMMARY {results['summary']}")
(LANE / 'results' / f'{LABEL}.json').write_text(json.dumps(results, indent=1, ensure_ascii=False).replace(HOME, '~'))
(LANE / 'logs' / f'{LABEL}.log').write_text('\n'.join(log).replace(HOME, '~') + '\n')
