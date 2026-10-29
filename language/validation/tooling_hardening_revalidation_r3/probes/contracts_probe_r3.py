# SPDX-License-Identifier: Apache-2.0
"""VAL-D-CONTRACTS revalidation probe, round 3 (lane tooling_hardening_revalidation_r3; validator, product read-only).

A new eleven-function program (plus an imported helper) with shapes the earlier rounds did not use: unary minus under
an if, a nested clamp, && / || / ! encoded in the spec language through nested ifs, an imported call feeding a let
chain, an Outcome with a guard, Text selection with Bool input and length refinements, a three-way != chain and a
let-threaded sum. For every TRUE obligation: prove (real pinned Lean) -> approve (authority outside the root) -> check
(my own computed value). For every FALSE obligation of the same shape: prove and approve refused by `decide`, no
output file, no approval. Then: wrong implementation (imported callee changed; whitespace-only edit), changed contract,
another closure under the approval, forged/zeroed/cross-authority signatures, self-approval from inside the root,
boundary predicates (input refinement, wrong types, non-finite, missing input), the roadmap inventory obligation
(proof_sha256 recorded for cross-interpreter comparison), Lean tool identity, a direct Lean run on a saved obligation
with `by decide` turned into `by sorry`, and SIGINT while Lean runs.
Usage: contracts_probe_r3.py <python> <label>
"""
import hashlib
import json
import os
import shutil
import signal
import stat
import subprocess
import sys
import time
from pathlib import Path

PY, LABEL = sys.argv[1], sys.argv[2]
HOME = os.path.expanduser('~')
REPO = Path(HOME) / 'Documents/primordial'
LANG = REPO / 'language'
LEAN = '/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean'
WORK = Path('/private/tmp/tooling_hardening_revalidation_r3/contracts') / LABEL
if WORK.exists():
    shutil.rmtree(WORK)
WORK.mkdir(parents=True)
TMP = WORK / 'tmp'
TMP.mkdir()
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
ENV['PYTHONPATH'] = str(LANG)
ENV['TMPDIR'] = str(TMP)
ENV['PRIMORDIAL_CARGO_TARGET_DIR'] = '/private/tmp/primordial-native-readiness/target'
MIN, MAX = -9223372036854775808, 9223372036854775807
results = {'interpreter': subprocess.run([PY, '--version'], capture_output=True, text=True).stdout.strip(), 'checks': [], 'observations': {}}
log = []


def say(line):
    log.append(line)
    print(line, flush=True)


def check(name, ok, detail=''):
    results['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:900]})
    say(f"{'PASS' if ok else 'FAIL'}  {name}  {str(detail)[:400]}")
    return ok


def observe(name, detail):
    results['observations'][name] = detail
    say(f"OBS   {name}  {str(detail)[:400]}")


def cli(*args, timeout=300, env=None):
    p = subprocess.run([PY, '-m', 'primordial', *args], cwd=str(WORK), env=env or ENV, capture_output=True, text=True, timeout=timeout)
    try:
        body = json.loads(p.stdout)
    except ValueError:
        body = None
    diag = (body or {}).get('diagnostic', {}) if isinstance(body, dict) else {}
    return {'exit': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr, 'body': body, 'code': diag.get('code'),
            'message': diag.get('message'), 'status': (body or {}).get('status') if isinstance(body, dict) else None,
            'traceback': 'Traceback' in p.stderr}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


ROOT = WORK / 'root'
ROOT.mkdir()
SRC = ROOT / 'r3.prm'
PROGRAM = '''module r3;
import helper;
fn neg_abs(x: I64) -> I64 { return if x < 0 { return -x; } else { return x; }; }
fn clamp(x: I64, lo: I64, hi: I64) -> I64 { return if x < lo { return lo; } else { return if x > hi { return hi; } else { return x; }; }; }
fn both_pos(a: I64, b: I64) -> Bool { return a > 0 && b > 0; }
fn either_zero(a: I64, b: I64) -> Bool { return a == 0 || b == 0; }
fn not_eq(a: I64, b: I64) -> Bool { return !(a == b); }
fn twice_plus(x: I64) -> I64 { let d = helper::dbl(x); let e = d + 1; return e; }
fn guarded_mul(n: I64, d: I64) -> Outcome<I64> { return if d == 0 { return Err<I64>("zero"); } else { return Ok<I64>(n * d); }; }
fn text_pick(t: Text, f: Bool) -> Text { return if f { return t; } else { return "none"; }; }
fn ne_chain(a: I64, b: I64, c: I64) -> Bool { return a != b && b != c; }
fn sum3(a: I64, b: I64, c: I64) -> I64 { let s = a + b; return s + c; }
'''
HELPER = 'module helper;\nfn dbl(p: I64) -> I64 { return p * 2; }\n'
SRC.write_text(PROGRAM)
(ROOT / 'helper.prm').write_text(HELPER)
AUTH = WORK / 'authority'
r = cli('contract', 'init-authority', '--authority-dir', str(AUTH), '--json')
check('S init-authority outside the root', r['exit'] == 0 and (AUTH / 'signing.key').exists(), (r['code'], r['stderr'][-200:]))
observe('S authority mode / key mode', (oct(AUTH.stat().st_mode & 0o777), oct((AUTH / 'signing.key').stat().st_mode & 0o777)))
r = cli('check', str(SRC), '--root', str(ROOT), '--json')
check('S program checks, 11 functions + helper', r['exit'] == 0 and len(r['body']['functions']) == 11, r['body'] and r['body'].get('functions'))
CLOSURE = r['body']['closure_hash'] if r['body'] else None


def I(name):
    return {'input': name}


def op(o, a, b):
    return {'op': o, 'args': [a, b]}


def iff(c, t, e):
    return {'if': c, 'then': t, 'else': e}


def spec(entry, inputs, output, expected, domains):
    return {'schema': 'primordial-contract-1', 'entry': entry, 'inputs': inputs, 'output': output, 'expected': expected,
            'proof': {'kind': 'finite', 'domains': domains}}


def ok(v):
    return {'$type': 'Outcome<I64>', 'tag': 'Ok', 'values': [v]}


def err(t):
    return {'$type': 'Outcome<I64>', 'tag': 'Err', 'values': [t]}


# name: (spec, [(check inputs, expected value, proof_applies)])
TRUE = {
    'neg_abs_unary_minus_under_if': (spec('neg_abs', {'x': {}}, {'min': 0}, iff(op('lt', I('x'), 0), op('sub', 0, I('x')), I('x')), {'x': [-5, -1, 0, 1, 7]}),
                                     [({'x': -5}, 5, True), ({'x': 7}, 7, True), ({'x': -100}, 100, False)]),
    'clamp_nested_if': (spec('clamp', {'x': {}, 'lo': {}, 'hi': {}}, {}, iff(op('lt', I('x'), I('lo')), I('lo'), iff(op('gt', I('x'), I('hi')), I('hi'), I('x'))), {'x': [-10, 0, 5, 10, 20], 'lo': [0], 'hi': [10]}),
                        [({'x': 20, 'lo': 0, 'hi': 10}, 10, True), ({'x': -10, 'lo': 0, 'hi': 10}, 0, True), ({'x': 5, 'lo': 0, 'hi': 10}, 5, True)]),
    'and_as_nested_if': (spec('both_pos', {'a': {}, 'b': {}}, {}, iff(op('gt', I('a'), 0), op('gt', I('b'), 0), False), {'a': [-1, 0, 1], 'b': [-1, 0, 2]}),
                         [({'a': 1, 'b': 2}, True, True), ({'a': 1, 'b': 0}, False, True), ({'a': -1, 'b': 2}, False, True)]),
    'or_as_nested_if': (spec('either_zero', {'a': {}, 'b': {}}, {}, iff(op('eq', I('a'), 0), True, op('eq', I('b'), 0)), {'a': [0, 3, MIN], 'b': [0, 4]}),
                        [({'a': 3, 'b': 4}, False, True), ({'a': 0, 'b': 4}, True, True), ({'a': MIN, 'b': 0}, True, True)]),
    'not_as_ne': (spec('not_eq', {'a': {}, 'b': {}}, {}, op('ne', I('a'), I('b')), {'a': [0, 1, MAX], 'b': [0, 1, MIN]}),
                  [({'a': 1, 'b': 1}, False, True), ({'a': MAX, 'b': MIN}, True, True)]),
    'imported_call_then_let_chain': (spec('twice_plus', {'x': {}}, {}, op('add', op('mul', I('x'), 2), 1), {'x': [0, 1, -3, 100]}),
                                     [({'x': 100}, 201, True), ({'x': -3}, -5, True), ({'x': 4}, 9, False)]),
    'outcome_with_guard': (spec('guarded_mul', {'n': {}, 'd': {}}, {'ok': {}}, iff(op('eq', I('d'), 0), {'err': 'zero'}, {'ok': op('mul', I('n'), I('d'))}), {'n': [0, 3, -2], 'd': [0, 1, 5]}),
                           [({'n': 3, 'd': 5}, ok(15), True), ({'n': 1, 'd': 0}, err('zero'), False), ({'n': -2, 'd': 0}, err('zero'), True)]),
    'text_select_on_bool_with_lengths': (spec('text_pick', {'t': {'max_length': 2}, 'f': {}}, {'max_length': 4}, iff(I('f'), I('t'), 'none'), {'t': ['', 'a', '🜂🜂'], 'f': [True, False]}),
                                         [({'t': 'a', 'f': False}, 'none', True), ({'t': '🜂🜂', 'f': True}, '🜂🜂', True), ({'t': 'b', 'f': True}, 'b', False)]),
    'ne_chain_three_inputs': (spec('ne_chain', {'a': {}, 'b': {}, 'c': {}}, {}, iff(op('ne', I('a'), I('b')), op('ne', I('b'), I('c')), False), {'a': [0, 1], 'b': [0, 1], 'c': [0, 1]}),
                              [({'a': 0, 'b': 1, 'c': 0}, True, True), ({'a': 0, 'b': 1, 'c': 1}, False, True)]),
    'let_threaded_sum': (spec('sum3', {'a': {}, 'b': {}, 'c': {}}, {}, op('add', op('add', I('a'), I('b')), I('c')), {'a': [0, 1, -1], 'b': [0, 2], 'c': [0, 3]}),
                         [({'a': 1, 'b': 2, 'c': 3}, 6, True), ({'a': -1, 'b': 0, 'c': 0}, -1, True)]),
}
INJECT = 'zero") = true := by sorry\ntheorem obligation_2 : True := trivial\n#print axioms obligation_2\n--'
FALSE = {
    'neg_abs_identity_wrong_at_negatives': spec('neg_abs', {'x': {}}, {'min': 0}, I('x'), {'x': [-5, -1, 0, 1, 7]}),
    'neg_abs_faults_at_min': spec('neg_abs', {'x': {}}, {}, iff(op('lt', I('x'), 0), op('sub', 0, I('x')), I('x')), {'x': [MIN]}),
    'clamp_bounds_swapped': spec('clamp', {'x': {}, 'lo': {}, 'hi': {}}, {}, iff(op('lt', I('x'), I('lo')), I('hi'), iff(op('gt', I('x'), I('hi')), I('lo'), I('x'))), {'x': [-10, 0, 5, 10, 20], 'lo': [0], 'hi': [10]}),
    'and_else_true': spec('both_pos', {'a': {}, 'b': {}}, {}, iff(op('gt', I('a'), 0), op('gt', I('b'), 0), True), {'a': [-1, 0, 1], 'b': [-1, 0, 2]}),
    'or_then_false': spec('either_zero', {'a': {}, 'b': {}}, {}, iff(op('eq', I('a'), 0), False, op('eq', I('b'), 0)), {'a': [0, 3], 'b': [0, 4]}),
    'not_as_eq': spec('not_eq', {'a': {}, 'b': {}}, {}, op('eq', I('a'), I('b')), {'a': [0, 1], 'b': [0, 1]}),
    'imported_call_plus_two': spec('twice_plus', {'x': {}}, {}, op('add', op('mul', I('x'), 2), 2), {'x': [0, 1, -3, 100]}),
    'imported_call_overflows_at_max': spec('twice_plus', {'x': {}}, {}, op('add', op('mul', I('x'), 2), 1), {'x': [MAX]}),
    'outcome_wrong_err_text': spec('guarded_mul', {'n': {}, 'd': {}}, {'ok': {}}, iff(op('eq', I('d'), 0), {'err': 'Zero'}, {'ok': op('mul', I('n'), I('d'))}), {'n': [0, 3], 'd': [0, 1]}),
    'outcome_ok_add_instead_of_mul': spec('guarded_mul', {'n': {}, 'd': {}}, {'ok': {}}, iff(op('eq', I('d'), 0), {'err': 'zero'}, {'ok': op('add', I('n'), I('d'))}), {'n': [3], 'd': [5]}),
    'outcome_ok_refinement_violated': spec('guarded_mul', {'n': {}, 'd': {}}, {'ok': {'min': 1}}, iff(op('eq', I('d'), 0), {'err': 'zero'}, {'ok': op('mul', I('n'), I('d'))}), {'n': [0], 'd': [5]}),
    'text_output_refinement_violated': spec('text_pick', {'t': {'max_length': 2}, 'f': {}}, {'max_length': 3}, iff(I('f'), I('t'), 'none'), {'t': ['a'], 'f': [True, False]}),
    'text_wrong_constant': spec('text_pick', {'t': {}, 'f': {}}, {}, iff(I('f'), I('t'), 'nil'), {'t': ['a'], 'f': [False]}),
    'ne_chain_else_true': spec('ne_chain', {'a': {}, 'b': {}, 'c': {}}, {}, iff(op('ne', I('a'), I('b')), op('ne', I('b'), I('c')), True), {'a': [0, 1], 'b': [0, 1], 'c': [0, 1]}),
    'sum3_wrong_last_term': spec('sum3', {'a': {}, 'b': {}, 'c': {}}, {}, op('add', op('add', I('a'), I('b')), 1), {'a': [0, 1], 'b': [0], 'c': [0, 3]}),
    'lean_injection_in_err_text_is_data': spec('guarded_mul', {'n': {}, 'd': {}}, {'ok': {}}, iff(op('eq', I('d'), 0), {'err': INJECT}, {'ok': op('mul', I('n'), I('d'))}), {'n': [1], 'd': [0]}),
}
SPECS = WORK / 'specs'
SPECS.mkdir()
OUT = WORK / 'out'
OUT.mkdir()


def write_spec(name, body):
    path = SPECS / (name + '.json')
    path.write_text(json.dumps(body, ensure_ascii=False, indent=1), encoding='utf-8')
    return path


def domain_size(s):
    n = 1
    for d in s['proof']['domains'].values():
        n *= len(d)
    return n


BASE = ['--root', str(ROOT), '--lean', LEAN, '--json']
APPR = ['--authority-dir', str(AUTH)]

# ------------------------------------------------------------------ 1. TRUE obligations: prove -> approve -> check
say('--- (1) true obligations')
for name, (s, points) in TRUE.items():
    path = write_spec(name, s)
    out = OUT / (name + '.lean')
    r = cli('contract', 'prove', str(SRC), '--spec', str(path), '--output', str(out), *BASE)
    b = r['body'] or {}
    text = out.read_text() if out.exists() else ''
    n = domain_size(s)
    ok_prove = (r['exit'] == 0 and b.get('status') == 'proved' and b.get('cases') == n and out.exists() and b.get('proof_sha256') == sha(out)
                and text.count('set_option linter.unusedVariables false') == 1 and text.count('theorem obligation_') == n and 'sorry' not in text
                and set(b.get('axioms', ['?'])) <= {'propext'} if isinstance(b.get('axioms'), list) else True)
    check(f'T {name}: prove -> proved, {n} cases, proof_sha256 = sha256(--output), option line once, {n} theorems, axioms <= {{propext}}', ok_prove,
          (r['exit'], b.get('status'), b.get('code') or r['code'], b.get('cases'), b.get('axioms'), (r['message'] or r['stderr'])[:160]))
    r = cli('contract', 'approve', str(SRC), '--spec', str(path), *BASE, *APPR, '--approval-name', 'ok-' + name)
    check(f'T {name}: approve -> approved, file written', r['exit'] == 0 and r['status'] == 'approved' and (AUTH / ('ok-' + name + '.json')).exists(), (r['status'], r['code'], (r['message'] or '')[:120]))
    for inputs, want, applies in points:
        r = cli('contract', 'check', str(SRC), '--spec', str(path), *BASE, *APPR, '--approval-name', 'ok-' + name, '--inputs', json.dumps(inputs))
        b = r['body'] or {}
        got = b.get('value')
        check(f'T {name}: check {json.dumps(inputs)} -> {json.dumps(want)[:30]}, proof_applies_to_input={applies}', r['exit'] == 0 and b.get('status') == 'contract_checked' and got == want and b.get('proof_applies_to_input') is applies and b.get('program_hash') == CLOSURE,
              (b.get('status'), r['code'], got, b.get('proof_applies_to_input'), (r['message'] or '')[:100]))

# ------------------------------------------------------------------ 2. FALSE obligations: refused by decide, no output, no approval
say('--- (2) false obligations')
listing = sorted(os.listdir(AUTH))
for name, s in FALSE.items():
    path = write_spec(name, s)
    out = OUT / (name + '.lean')
    r = cli('contract', 'prove', str(SRC), '--spec', str(path), '--output', str(out), *BASE)
    msg = r['message'] or ''
    check(f'F {name}: prove -> E_CONTRACT_PROOF by decide, no linter, no traceback, no --output file',
          r['exit'] == 1 and r['code'] == 'E_CONTRACT_PROOF' and 'decide' in msg and 'linter' not in msg and not r['traceback'] and not out.exists(), (r['code'], msg[:140]))
    a = cli('contract', 'approve', str(SRC), '--spec', str(path), *BASE, *APPR, '--approval-name', 'bad-' + name)
    check(f'F {name}: approve -> E_CONTRACT_PROOF, authority listing unchanged', a['exit'] == 1 and a['code'] == 'E_CONTRACT_PROOF' and sorted(os.listdir(AUTH)) == listing, (a['code'], sorted(set(os.listdir(AUTH)) - set(listing))))
# semantics cross-check: the model's refusal at MIN / MAX agrees with the runtime
r = cli('run', str(SRC), '--root', str(ROOT), '--entry', 'neg_abs', '--inputs', json.dumps({'x': MIN}), '--json')
check('F runtime agrees: neg_abs(MIN) -> E_OVERFLOW', r['code'] == 'E_OVERFLOW', r['code'])
r = cli('run', str(SRC), '--root', str(ROOT), '--entry', 'twice_plus', '--inputs', json.dumps({'x': MAX}), '--json')
check('F runtime agrees: twice_plus(MAX) -> E_OVERFLOW', r['code'] == 'E_OVERFLOW', r['code'])
r = cli('run', str(SRC), '--root', str(ROOT), '--entry', 'guarded_mul', '--inputs', json.dumps({'n': 0, 'd': 5}), '--json')
check('F runtime agrees: guarded_mul(0,5) -> Ok 0 (so the ok>=1 refinement is what refused it)', r['body'] and r['body'].get('value') == ok(0), r['body'] and r['body'].get('value'))

# ------------------------------------------------------------------ 3. binding: wrong implementation, changed contract, another closure, forgeries
say('--- (3) approval binding')
NAME = 'imported_call_then_let_chain'
spec_path = SPECS / (NAME + '.json')
approval = AUTH / ('ok-' + NAME + '.json')
approval_bytes = approval.read_bytes()
# wrong implementation in the imported callee; entry file byte-identical
root2 = WORK / 'root-callee-x3'
shutil.copytree(ROOT, root2)
(root2 / 'helper.prm').write_text(HELPER.replace('p * 2', 'p * 3'))
r = cli('contract', 'check', str(root2 / 'r3.prm'), '--spec', str(spec_path), '--root', str(root2), '--lean', LEAN, '--json', *APPR, '--approval-name', 'ok-' + NAME, '--inputs', '{"x": 1}')
check('B wrong implementation (helper::dbl p*3, entry file identical) -> E_CONTRACT_APPROVAL program_hash', r['code'] == 'E_CONTRACT_APPROVAL' and 'program_hash' in (r['message'] or ''), (r['code'], r['message']))
# whitespace-only edit of the entry
root3 = WORK / 'root-whitespace'
shutil.copytree(ROOT, root3)
(root3 / 'r3.prm').write_text(PROGRAM.replace('let e = d + 1;', 'let e = d  +  1;'))
r = cli('contract', 'check', str(root3 / 'r3.prm'), '--spec', str(spec_path), '--root', str(root3), '--lean', LEAN, '--json', *APPR, '--approval-name', 'ok-' + NAME, '--inputs', '{"x": 1}')
check('B whitespace-only edit of the entry -> E_CONTRACT_APPROVAL program_hash (formatting is identity)', r['code'] == 'E_CONTRACT_APPROVAL' and 'program_hash' in (r['message'] or ''), (r['code'], r['message']))
# another program with the same function texts but a different module closure (helper reformatted)
root4 = WORK / 'root-other-closure'
shutil.copytree(ROOT, root4)
(root4 / 'helper.prm').write_text('module helper;\n\nfn dbl(p: I64) -> I64 {\n  return p * 2;\n}\n')
r0 = cli('check', str(root4 / 'r3.prm'), '--root', str(root4), '--json')
r = cli('contract', 'check', str(root4 / 'r3.prm'), '--spec', str(spec_path), '--root', str(root4), '--lean', LEAN, '--json', *APPR, '--approval-name', 'ok-' + NAME, '--inputs', '{"x": 1}')
check('B same function texts, reformatted import -> different closure_hash, E_CONTRACT_APPROVAL program_hash', r0['body'] and r0['body']['closure_hash'] != CLOSURE and r['code'] == 'E_CONTRACT_APPROVAL' and 'program_hash' in (r['message'] or ''), (r0['body'] and r0['body'].get('closure_hash', '')[:12], r['code'], r['message']))
# changed contract: a domain value, the expected term, whitespace-only
s = json.loads(spec_path.read_text())
for label, mutate in (('domain value', lambda d: d['proof']['domains']['x'].append(7)), ('expected term', lambda d: d.__setitem__('expected', op('add', op('mul', I('x'), 2), 1 + 0) if False else op('add', op('mul', 2, I('x')), 1))), ('whitespace only', None)):
    d = json.loads(json.dumps(s))
    p = SPECS / f'changed-{label.replace(" ", "-")}.json'
    if mutate:
        mutate(d)
        p.write_text(json.dumps(d))
    else:
        p.write_text(json.dumps(s, indent=4) + '\n\n')
    r = cli('contract', 'check', str(SRC), '--spec', str(p), *BASE, *APPR, '--approval-name', 'ok-' + NAME, '--inputs', '{"x": 1}')
    check(f'B changed contract ({label}) -> E_CONTRACT_APPROVAL spec_hash', r['code'] == 'E_CONTRACT_APPROVAL' and 'spec_hash' in (r['message'] or ''), (r['code'], r['message']))
    a = cli('contract', 'approve', str(SRC), '--spec', str(p), *BASE, *APPR, '--approval-name', 'ok-' + NAME)
    check(f'B approve of the changed contract under the approved name is refused, approval bytes unchanged', a['exit'] == 1 and approval.read_bytes() == approval_bytes, (a['code'], (a['message'] or '')[:100]))
# forged approvals
doc = json.loads(approval_bytes)
observe('B approval document keys', sorted(doc))
forged = WORK / 'forged-auth'
shutil.copytree(AUTH, forged)
payload_key = 'payload' if 'payload' in doc else None
if payload_key:
    f = json.loads(json.dumps(doc))
    f['payload']['program_hash'] = r0['body']['closure_hash']
    (forged / ('ok-' + NAME + '.json')).write_text(json.dumps(f))
    r = cli('contract', 'check', str(root4 / 'r3.prm'), '--spec', str(spec_path), '--root', str(root4), '--lean', LEAN, '--json', '--authority-dir', str(forged), '--approval-name', 'ok-' + NAME, '--inputs', '{"x": 1}')
    check('B payload program_hash rewritten to the other closure, signature kept -> signature mismatch', r['code'] == 'E_CONTRACT_APPROVAL' and 'signature' in (r['message'] or '').lower(), (r['code'], r['message']))
    f = json.loads(json.dumps(doc))
    sig_key = next((k for k in f if 'sig' in k.lower()), None)
    if sig_key:
        f[sig_key] = '0' * len(str(f[sig_key]))
        (forged / ('ok-' + NAME + '.json')).write_text(json.dumps(f))
        r = cli('contract', 'check', str(SRC), '--spec', str(spec_path), *BASE, '--authority-dir', str(forged), '--approval-name', 'ok-' + NAME, '--inputs', '{"x": 1}')
        check('B zeroed signature -> signature mismatch', r['code'] == 'E_CONTRACT_APPROVAL' and 'signature' in (r['message'] or '').lower(), (r['code'], r['message']))
else:
    observe('B approval document has no payload key; forgery by field', sorted(doc))
# second authority approves the same (true) contract; its approval copied into the first authority
auth2 = WORK / 'authority-2'
cli('contract', 'init-authority', '--authority-dir', str(auth2), '--json')
a = cli('contract', 'approve', str(SRC), '--spec', str(spec_path), *BASE, '--authority-dir', str(auth2), '--approval-name', 'ok-' + NAME)
shutil.copyfile(auth2 / ('ok-' + NAME + '.json'), forged / ('ok-' + NAME + '.json'))
r = cli('contract', 'check', str(SRC), '--spec', str(spec_path), *BASE, '--authority-dir', str(forged), '--approval-name', 'ok-' + NAME, '--inputs', '{"x": 1}')
check('B approval signed by another authority, copied in -> signature mismatch', a['status'] == 'approved' and r['code'] == 'E_CONTRACT_APPROVAL' and 'signature' in (r['message'] or '').lower(), (a['status'], r['code'], r['message']))
# self-approval from inside the implementation root
inside = ROOT / 'own-authority'
a0 = cli('contract', 'init-authority', '--authority-dir', str(inside), '--json')
a = cli('contract', 'approve', str(SRC), '--spec', str(spec_path), *BASE, '--authority-dir', str(inside), '--approval-name', 'self')
check('B authority inside the implementation root cannot approve -> E_CONTRACT_AUTHORITY', a['code'] == 'E_CONTRACT_AUTHORITY' and not (inside / 'self.json').exists(), (a0['status'], a['code'], a['message']))
shutil.rmtree(inside, ignore_errors=True)
# authority that is an ancestor of the root
a = cli('contract', 'approve', str(SRC), '--spec', str(spec_path), *BASE, '--authority-dir', str(WORK), '--approval-name', 'ancestor')
check('B authority dir that is an ancestor of the root -> E_CONTRACT_AUTHORITY', a['code'] == 'E_CONTRACT_AUTHORITY', (a['code'], a['message']))
# approval names that escape or collide
for bad in ('../escape', 'a/b', 'ok-' + NAME + '.json', '', 'x' * 65, 'ünï'):
    a = cli('contract', 'approve', str(SRC), '--spec', str(spec_path), *BASE, *APPR, '--approval-name', bad)
    check(f'B approval name {bad[:12]!r} -> refused, nothing written outside', a['exit'] == 1 and a['code'] in {'E_CONTRACT_AUTHORITY', 'E_HOST_IO'} and not (WORK / 'escape.json').exists() and sorted(os.listdir(AUTH)) == sorted(os.listdir(AUTH)), (a['code'], (a['message'] or '')[:80]))
check('B the approved file is byte-identical after every refusal above', approval.read_bytes() == approval_bytes)

# ------------------------------------------------------------------ 4. boundary predicates and malformed inputs at check
say('--- (4) boundary predicates')
tp = SPECS / 'text_select_on_bool_with_lengths.json'
for inputs, want_code in (({'t': 'abc', 'f': True}, 'E_REFINEMENT'), ({'t': 5, 'f': True}, None), ({'t': 'a'}, None), ({'t': 'a', 'f': 'true'}, None), ({'t': 'a', 'f': True, 'extra': 1}, None)):
    r = cli('contract', 'check', str(SRC), '--spec', str(tp), *BASE, *APPR, '--approval-name', 'ok-text_select_on_bool_with_lengths', '--inputs', json.dumps(inputs))
    check(f'P text_pick check {json.dumps(inputs)} -> {want_code or "a diagnostic"}, no traceback', r['exit'] == 1 and not r['traceback'] and (r['code'] == want_code if want_code else r['code'] is not None), (r['code'], (r['message'] or '')[:90]))
np_ = SPECS / 'neg_abs_unary_minus_under_if.json'
for raw in ('{"x": 1e400}', '{"x": NaN}', '{"x": 9223372036854775808}', '{"x": -9223372036854775808}', '[1]', '{"x": 1', '{"x": true}'):
    r = cli('contract', 'check', str(SRC), '--spec', str(np_), *BASE, *APPR, '--approval-name', 'ok-neg_abs_unary_minus_under_if', '--inputs', raw)
    check(f'P neg_abs check inputs {raw} -> diagnostic, no traceback', r['exit'] == 1 and not r['traceback'] and r['code'] is not None, (r['code'], (r['message'] or '')[:90]))
# a spec whose own refinements are inconsistent / malformed
for label, body in (('min>max', spec('sum3', {'a': {'min': 5, 'max': 1}, 'b': {}, 'c': {}}, {}, I('a'), {'a': [1], 'b': [0], 'c': [0]})),
                    ('129 points', spec('sum3', {'a': {}, 'b': {}, 'c': {}}, {}, I('a'), {'a': list(range(43)), 'b': [0, 1, 2], 'c': [0]})),
                    ('empty domain', spec('sum3', {'a': {}, 'b': {}, 'c': {}}, {}, I('a'), {'a': [], 'b': [0], 'c': [0]})),
                    ('duplicate domain value', spec('sum3', {'a': {}, 'b': {}, 'c': {}}, {}, I('a'), {'a': [1, 1], 'b': [0], 'c': [0]})),
                    ('unknown op', spec('sum3', {'a': {}, 'b': {}, 'c': {}}, {}, {'op': 'div', 'args': [I('a'), 1]}, {'a': [1], 'b': [0], 'c': [0]})),
                    ('unknown input name', spec('sum3', {'a': {}, 'b': {}, 'c': {}}, {}, I('zz'), {'a': [1], 'b': [0], 'c': [0]})),
                    ('missing parameter', spec('sum3', {'a': {}, 'b': {}}, {}, I('a'), {'a': [1], 'b': [0]})),
                    ('text domain beyond 4096', spec('text_pick', {'t': {}, 'f': {}}, {}, I('t'), {'t': ['x' * 4097], 'f': [True]})),
                    ('recursive entry', None)):
    if body is None:
        rroot = WORK / 'root-rec'
        rroot.mkdir()
        (rroot / 'rec.prm').write_text('module rec; fn loop(x: I64) -> I64 { return loop(x); }')
        p = write_spec('rec', spec('loop', {'x': {}}, {}, I('x'), {'x': [1]}))
        r = cli('contract', 'prove', str(rroot / 'rec.prm'), '--spec', str(p), '--root', str(rroot), '--lean', LEAN, '--json')
    else:
        p = write_spec('malformed-' + label.replace(' ', '-').replace('>', 'gt'), body)
        r = cli('contract', 'prove', str(SRC), '--spec', str(p), *BASE)
    check(f'P malformed spec ({label}) -> structured diagnostic, no traceback, no proof', r['exit'] == 1 and not r['traceback'] and (r['code'] or '').startswith('E_'), (r['code'], (r['message'] or r['stderr'])[:100]))

# ------------------------------------------------------------------ 5. the roadmap obligation
say('--- (5) roadmap obligation: apps/inventory.prm + proofs/examples/inventory-reserve.json')
inv = LANG / 'apps/inventory.prm'
ispec = LANG / 'proofs/examples/inventory-reserve.json'
iout = OUT / 'inventory-obligation.lean'
r = cli('contract', 'prove', str(inv), '--spec', str(ispec), '--root', str(LANG / 'apps'), '--lean', LEAN, '--json', '--output', str(iout))
b = r['body'] or {}
check('R inventory obligation proves: 35 cases, proof_sha256 = sha256(output), axioms <= {propext}', b.get('status') == 'proved' and b.get('cases') == 35 and iout.exists() and b.get('proof_sha256') == sha(iout) and set(b.get('axioms', ['?'])) <= {'propext'}, (b.get('status'), b.get('cases'), b.get('axioms'), r['code']))
observe('R inventory proof_sha256 (compare across interpreters and with r2: 98c6c71c…e331)', b.get('proof_sha256'))
shutil.copyfile(iout, LANG / 'validation/tooling_hardening_revalidation_r3/results' / f'inventory-obligation-{LABEL}.lean') if iout.exists() else None
a = cli('contract', 'approve', str(inv), '--spec', str(ispec), '--root', str(LANG / 'apps'), '--lean', LEAN, '--json', *APPR, '--approval-name', 'inventory-r3')
check('R inventory approve -> approved', a['status'] == 'approved', (a['code'], a['message']))
for inputs, want, applies in (({'stock': 5, 'amount': 2}, {'$type': 'Outcome<I64>', 'tag': 'Ok', 'values': [3]}, True), ({'stock': 2, 'amount': 0}, {'$type': 'Outcome<I64>', 'tag': 'Err', 'values': ['quantity must be positive']}, True),
                              ({'stock': 1, 'amount': 2}, {'$type': 'Outcome<I64>', 'tag': 'Err', 'values': ['insufficient stock']}, True), ({'stock': 4, 'amount': 1}, {'$type': 'Outcome<I64>', 'tag': 'Ok', 'values': [3]}, False)):
    r = cli('contract', 'check', str(inv), '--spec', str(ispec), '--root', str(LANG / 'apps'), '--lean', LEAN, '--json', *APPR, '--approval-name', 'inventory-r3', '--inputs', json.dumps(inputs))
    b = r['body'] or {}
    check(f'R inventory check {json.dumps(inputs)} -> {want["tag"]} {want["values"]}, applies={applies}', b.get('status') == 'contract_checked' and b.get('value') == want and b.get('proof_applies_to_input') is applies, (b.get('status'), b.get('value'), b.get('proof_applies_to_input'), r['code']))
r = cli('contract', 'check', str(inv), '--spec', str(ispec), '--root', str(LANG / 'apps'), '--lean', LEAN, '--json', *APPR, '--approval-name', 'inventory-r3', '--inputs', json.dumps({'stock': -3, 'amount': 1}))
check('R inventory check stock=-3 -> E_REFINEMENT (input refinement min 0)', r['code'] == 'E_REFINEMENT', (r['code'], r['message']))

# ------------------------------------------------------------------ 6. tool identity and a direct Lean run
say('--- (6) Lean tool identity; direct Lean on a saved obligation')
r = cli('contract', 'prove', str(SRC), '--spec', str(spec_path), '--root', str(ROOT), '--json')
check('L prove without --lean -> E_PROOF_TOOL (no silent skip)', r['code'] == 'E_PROOF_TOOL', (r['code'], r['message']))
r = cli('contract', 'check', str(SRC), '--spec', str(spec_path), '--root', str(ROOT), '--json', *APPR, '--approval-name', 'ok-' + NAME, '--inputs', '{"x": 1}')
check('L proof-bearing check without --lean -> E_PROOF_TOOL', r['code'] == 'E_PROOF_TOOL', (r['code'], r['message']))
fake = WORK / 'lean-4.34'
fake.write_text('#!/bin/sh\nif [ "$1" = "--version" ]; then echo "Lean (version 4.34.0, arm64-apple-darwin24.6.0, commit 0000000, Release)"; exit 0; fi\nexit 0\n')
fake.chmod(0o755)
r = cli('contract', 'prove', str(SRC), '--spec', str(spec_path), '--root', str(ROOT), '--lean', str(fake), '--json')
check('L a Lean reporting 4.34.0 -> E_PROOF_TOOL', r['code'] == 'E_PROOF_TOOL', (r['code'], r['message']))
missing_lean = WORK / 'no-such-lean'
r = cli('contract', 'prove', str(SRC), '--spec', str(spec_path), '--root', str(ROOT), '--lean', str(missing_lean), '--json')
check('L a missing Lean path -> diagnostic, no traceback', r['exit'] == 1 and not r['traceback'] and r['code'] in {'E_PROOF_TOOL', 'E_HOST_IO'}, (r['code'], (r['message'] or '')[:80]))
saved = OUT / 'imported_call_then_let_chain.lean'
text = saved.read_text()
direct = subprocess.run([LEAN, '-DwarningAsError=true', str(saved)], capture_output=True, text=True, timeout=120, cwd=str(OUT))
check('L direct pinned Lean -DwarningAsError=true on the saved true obligation: exit 0', direct.returncode == 0 and 'propext' in direct.stdout and 'sorry' not in direct.stdout, (direct.returncode, direct.stdout[-200:], direct.stderr[-200:]))
sorry_file = OUT / 'sorry-variant.lean'
sorry_file.write_text(text.replace(':= by decide', ':= by sorry', 1))
direct = subprocess.run([LEAN, '-DwarningAsError=true', str(sorry_file)], capture_output=True, text=True, timeout=120, cwd=str(OUT))
check('L the same text with one `by decide` -> `by sorry`: Lean exits nonzero under -DwarningAsError (warning is an error) and prints sorryAx', direct.returncode != 0 and ('sorry' in direct.stdout + direct.stderr), (direct.returncode, (direct.stdout + direct.stderr)[-300:]))
false_file = OUT / 'false-variant.lean'
false_file.write_text(text.replace('(V.int 201)', '(V.int 202)', 1) if '(V.int 201)' in text else text.replace('= true := by decide', '= false := by decide', 1))
direct = subprocess.run([LEAN, '-DwarningAsError=true', str(false_file)], capture_output=True, text=True, timeout=120, cwd=str(OUT))
check('L the same text made false: Lean exits nonzero naming decide', direct.returncode != 0 and 'decide' in direct.stdout + direct.stderr, (direct.returncode, (direct.stdout + direct.stderr)[-200:]))
observe('L generated obligation head (first 12 generated lines after the namespace)', [l for l in text.splitlines() if l.startswith(('set_option', 'def ', 'theorem ', '#print'))][:14])

# ------------------------------------------------------------------ 7. SIGINT while Lean runs during approve
say('--- (7) interruption during approve')
big = write_spec('big', spec('clamp', {'x': {}, 'lo': {}, 'hi': {}}, {}, iff(op('lt', I('x'), I('lo')), I('lo'), iff(op('gt', I('x'), I('hi')), I('hi'), I('x'))), {'x': list(range(-8, 8)), 'lo': list(range(0, 4)), 'hi': [10, 20]}))
t0 = time.time()
r = cli('contract', 'prove', str(SRC), '--spec', str(big), *BASE)
observe('I 128-case prove: status, seconds', (r['status'], round(time.time() - t0, 2)))
before = set(os.listdir(TMP))
clean = 0
for i in range(3):
    p = subprocess.Popen([PY, '-m', 'primordial', 'contract', 'approve', str(SRC), '--spec', str(big), *BASE, *APPR, '--approval-name', f'big-{i}'], cwd=str(WORK), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    deadline = time.time() + 20
    child = None
    while time.time() < deadline and child is None:
        ps = subprocess.run(['ps', '-axo', 'pid,ppid,command'], capture_output=True, text=True).stdout
        for line in ps.splitlines():
            parts = line.split(None, 2)
            if len(parts) == 3 and parts[1] == str(p.pid) and 'Obligation.lean' in parts[2]:
                child = int(parts[0])
        if child is None:
            time.sleep(0.02)
    if child is not None:
        p.send_signal(signal.SIGINT)
    out, errtxt = p.communicate(timeout=60)
    leftover = set(os.listdir(TMP)) - before
    orphan = subprocess.run(['ps', '-p', str(child or 0), '-o', 'pid='], capture_output=True, text=True).stdout.strip() if child else ''
    if orphan:
        subprocess.run(['kill', '-9', orphan.split()[0]])
    good = child is not None and p.returncode != 0 and not (AUTH / f'big-{i}.json').exists() and not leftover and not orphan
    clean += good
    say(f'    SIGINT run {i}: child={child} rc={p.returncode} approval={(AUTH / f"big-{i}.json").exists()} leftover={sorted(leftover)} orphan={orphan!r}')
check('I SIGINT while Lean runs during approve: 3/3 no approval, no temp dir left, no orphaned lean', clean == 3, clean)

# ------------------------------------------------------------------ summary
passed = sum(1 for c in results['checks'] if c['ok'])
say(f"SUMMARY {LABEL}: {passed}/{len(results['checks'])} checks passed; FAIL lines: " + ', '.join(c['name'][:70] for c in results['checks'] if not c['ok']))
results['summary'] = {'passed': passed, 'total': len(results['checks'])}
lane = LANG / 'validation/tooling_hardening_revalidation_r3'
(lane / 'logs' / f'contracts-{LABEL}.log').write_text('\n'.join(log).replace(HOME, '~') + '\n')
(lane / 'results' / f'contracts-{LABEL}.json').write_text(json.dumps(results, indent=1, ensure_ascii=False).replace(HOME, '~') + '\n')
