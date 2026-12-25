# SPDX-License-Identifier: Apache-2.0
"""VAL-D-CONTRACTS revalidation probe, lane tooling_hardening_revalidation_r1 (validator: product read-only).

Real CLI (`python -m primordial contract ...`), real pinned Lean 4.35.0, on a program written for this lane (shapes
different from the implementer's tests and from the earlier validator's program):
  (A) TRUE obligations whose generated Lean leaves binders unused: constant Bool / Outcome / I64 results, unused
      I64/Text/Bool parameters, an unused let beside a used chain, three dependent unused lets, an ignoring callee
      in an imported module, a unary result with an unused flag, a constant `expected` over a short-circuit `&&`,
      an unused let before a constant Ok<Text> with an output refinement, an unused let before a comparison, and an
      if whose arms are the same constant -> prove, approve, check through the CLI;
  (B) FALSE obligations of exactly the same shapes -> E_CONTRACT_PROOF with a `decide` verdict (never a linter
      message), no approval written;
  (C) the generated Lean: diff against the HEAD generator (one line), the option position, direct Lean runs with
      and without -DwarningAsError, the option flipped back (linter message through run_lean), sorry, custom axiom,
      extra obligation line, a Text-string injection in the spec, CLI --output == library text, proof_sha256;
  (D) the recorded Lean command line (wrapper), the roadmap inventory obligation and its hash, stale/forged
      approvals, edited spec cannot self-approve;
  (E) SIGINT while Lean runs, a 4-way approve race;
  (F) symlink loops at every path site of the contract CLI.
Usage: contracts_probe.py <python> <label>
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
LANE = LANG / 'validation/tooling_hardening_revalidation_r1'
LEAN = Path(os.environ.get('PRIMORDIAL_LEAN', '/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean'))
HEADGEN = Path('/private/tmp/tooling_hardening_revalidation_r1/contracts_head.py')
WORK = Path('/private/tmp/tooling_hardening_revalidation_r1/contracts') / LABEL
if WORK.exists():
    shutil.rmtree(WORK)
WORK.mkdir(parents=True)
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME', 'LEAN_PATH', 'LEAN_SRC_PATH'}}
ENV['PYTHONPATH'] = str(LANG)
S = 'primordial-contract-1'
MAX, MIN = 9223372036854775807, -9223372036854775808
results = {'interpreter': subprocess.run([PY, '--version'], capture_output=True, text=True).stdout.strip(),
           'lean_sha256': hashlib.sha256(LEAN.read_bytes()).hexdigest(),
           'lean_version': subprocess.run([str(LEAN), '--version'], capture_output=True, text=True).stdout.strip(), 'checks': []}
log = []


def say(line):
    log.append(line)
    print(line, flush=True)


def check(name, ok, detail=''):
    results['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:600]})
    say(f"{'PASS' if ok else 'FAIL'}  {name}  {str(detail)[:300]}")
    return ok


def cli(*args, cwd=None, env=None, timeout=240):
    p = subprocess.run([PY, '-m', 'primordial', *args], cwd=str(cwd or WORK), env=env or ENV, capture_output=True, text=True, timeout=timeout)
    try:
        body = json.loads(p.stdout)
    except ValueError:
        body = None
    return {'exit': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr, 'body': body,
            'code': (body or {}).get('diagnostic', {}).get('code') if isinstance(body, dict) else None,
            'message': (body or {}).get('diagnostic', {}).get('message') if isinstance(body, dict) else None,
            'status': (body or {}).get('status') if isinstance(body, dict) else None, 'traceback': 'Traceback' in p.stderr}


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
(root / 'binders.prm').write_text('''module binders;
import helper;
fn konst_bool(x: I64) -> Bool { return true; }
fn konst_ok(x: Text) -> Outcome<I64> { return Ok<I64>(4); }
fn pick_second(a: I64, b: I64) -> I64 { return b; }
fn shadow(x: I64) -> I64 { let y = x; let y2 = y + 1; let z = 100; return y2 - 1; }
fn triple_let(x: I64) -> I64 { let a = 5; let b = a * 2; let c = b + 1; return x; }
fn deep(x: I64) -> I64 { return helper::ignore_all(x, x + 1); }
fn neg_unused(x: I64, flag: Bool) -> I64 { return -x; }
fn lazy_and(a: Bool, b: Bool) -> Bool { return a && b; }
fn text_ok(t: Text) -> Outcome<Text> { let unused = 7; return Ok<Text>("ok"); }
fn cmp(a: I64, b: I64) -> Bool { let d = a - b; return a < b; }
fn ifconst(x: I64) -> I64 { return if x == 0 { return 10; } else { return 10; }; }
fn main(x: I64) -> I64 { return pick_second(x, x); }
''')
(root / 'helper.prm').write_text('module helper;\nfn ignore_all(p: I64, q: I64) -> I64 { return 3; }\n')
SRC = root / 'binders.prm'
authority = WORK / 'authority'
init = cli('contract', 'init-authority', '--authority-dir', str(authority), '--json')
check('init-authority', init['exit'] == 0 and init['status'] == 'authority_created', init['stdout'][:200])
KEY = (authority / 'signing.key').read_bytes()
chk = cli('check', str(SRC), '--root', str(root), '--json')
check('program type-checks', chk['exit'] == 0, (chk['code'], chk['message']))


def spec_file(name, entry, inputs, expected, domains, output=None):
    spec = {'schema': S, 'entry': entry, 'inputs': inputs, 'output': output or {}, 'expected': expected, 'proof': {'kind': 'finite', 'domains': domains}}
    path = root / (name + '.json')
    path.write_text(json.dumps(spec))
    return path


def product(domains):
    n = 1
    for d in domains.values():
        n *= len(d)
    return n


def axioms_of(output):
    return {a.strip() for line in output.splitlines() if 'depends on axioms' in line for a in line.split('[')[1].rstrip(']').split(',')}


OK_I64 = lambda v: {'$type': 'Outcome<I64>', 'tag': 'Ok', 'values': [v]}  # noqa: E731
OK_TEXT = lambda v: {'$type': 'Outcome<Text>', 'tag': 'Ok', 'values': [v]}  # noqa: E731

# ------------------------------------------------------------------ (A) TRUE obligations with unused binders
# name: (entry, inputs, expected, domains, output, check point, expected value, point covered?)
TRUE = {
    'const_bool_unused_i64_param': ('konst_bool', {'x': {}}, True, {'x': [0, 1, MIN]}, None, {'x': 1}, True, True),
    'const_ok_outcome_unused_text_param_with_refinement': ('konst_ok', {'x': {}}, {'ok': 4}, {'x': ['', 'a', 'héllo\U0001f702']}, {'ok': {'min': 4, 'max': 4}}, {'x': 'zz'}, OK_I64(4), False),
    'first_param_unused': ('pick_second', {'a': {}, 'b': {}}, {'input': 'b'}, {'a': [1, 2], 'b': [3, -3]}, None, {'a': 1, 'b': -3}, -3, True),
    'unused_let_beside_used_chain': ('shadow', {'x': {}}, {'input': 'x'}, {'x': [0, 1, MAX - 1]}, None, {'x': MAX - 1}, MAX - 1, True),
    'three_dependent_unused_lets': ('triple_let', {'x': {}}, {'input': 'x'}, {'x': [7, -7]}, None, {'x': -7}, -7, True),
    'imported_callee_ignores_both_params': ('deep', {'x': {}}, 3, {'x': [1, 2]}, None, {'x': 2}, 3, True),
    'unary_result_unused_bool_param': ('neg_unused', {'x': {}, 'flag': {}}, {'op': 'sub', 'args': [0, {'input': 'x'}]}, {'x': [1, -1, 0], 'flag': [True, False]}, None, {'x': -1, 'flag': True}, 1, True),
    'constant_expected_over_short_circuit': ('lazy_and', {'a': {}, 'b': {}}, False, {'a': [False], 'b': [True, False]}, None, {'a': False, 'b': True}, False, True),
    'unused_let_before_const_ok_text_refined': ('text_ok', {'t': {}}, {'ok': 'ok'}, {'t': ['x', '']}, {'ok': {'min_length': 2, 'max_length': 2}}, {'t': 'x'}, OK_TEXT('ok'), True),
    'unused_let_before_comparison': ('cmp', {'a': {}, 'b': {}}, {'op': 'lt', 'args': [{'input': 'a'}, {'input': 'b'}]}, {'a': [1, 2], 'b': [2]}, None, {'a': 1, 'b': 2}, True, True),
    'if_both_arms_same_constant': ('ifconst', {'x': {}}, 10, {'x': [0, 1, -5]}, None, {'x': -5}, 10, True),
}
for name, (entry, inputs, expected, domains, output, point, value, covered) in TRUE.items():
    sp = spec_file(name, entry, inputs, expected, domains, output)
    n = product(domains)
    proved = contract('prove', SRC, root, sp, '--lean', str(LEAN))
    ok = proved['exit'] == 0 and proved['status'] == 'proved' and proved['body'].get('cases') == n
    ax = set()
    if ok:
        out = proved['body']['axiom_output']
        ax = axioms_of(out)
        ok = out.count("'PrimordialContract.obligation_") == n and 'sorryAx' not in out and ax <= {'propext', 'Quot.sound', 'Classical.choice'}
    check(f'A prove {name} ({n} cases)', ok, (proved['status'], proved['code'], 'axioms=' + ','.join(sorted(ax)), (proved['message'] or '')[:160].replace('\n', ' ')))
    approved = contract('approve', SRC, root, sp, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'ok-' + name)
    check(f'A approve {name}', approved['exit'] == 0 and approved['status'] == 'approved' and (authority / ('ok-' + name + '.json')).is_file(), (approved['status'], approved['code']))
    checked = contract('check', SRC, root, sp, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'ok-' + name, '--inputs', json.dumps(point))
    ok = checked['exit'] == 0 and checked['status'] == 'contract_checked' and checked['body']['value'] == value and checked['body']['proof_applies_to_input'] is covered
    check(f'A check {name} at {json.dumps(point)} -> {json.dumps(value)} covered={covered}', ok, (checked['status'], checked['code'], (checked['body'] or {}).get('value'), (checked['body'] or {}).get('proof_applies_to_input')))

# ------------------------------------------------------------------ (B) FALSE obligations of the same shapes
FALSE = {
    'const_bool_wrong': ('konst_bool', {'x': {}}, False, {'x': [0]}, None),
    'const_ok_wrong_value': ('konst_ok', {'x': {}}, {'ok': 5}, {'x': ['']}, None),
    'const_ok_refinement_violated': ('konst_ok', {'x': {}}, {'ok': 4}, {'x': ['']}, {'ok': {'min': 5}}),
    'const_ok_vs_err': ('konst_ok', {'x': {}}, {'err': 'x'}, {'x': ['']}, None),
    'first_param_unused_wrong_input': ('pick_second', {'a': {}, 'b': {}}, {'input': 'a'}, {'a': [1], 'b': [2]}, None),
    'used_chain_overflows_at_max': ('shadow', {'x': {}}, {'input': 'x'}, {'x': [MAX]}, None),
    'three_lets_wrong_expected': ('triple_let', {'x': {}}, {'op': 'add', 'args': [{'input': 'x'}, 1]}, {'x': [7]}, None),
    'imported_callee_wrong_const': ('deep', {'x': {}}, {'input': 'x'}, {'x': [1]}, None),
    'unary_wrong_sign': ('neg_unused', {'x': {}, 'flag': {}}, {'input': 'x'}, {'x': [1], 'flag': [True]}, None),
    'short_circuit_wrong_const': ('lazy_and', {'a': {}, 'b': {}}, True, {'a': [False], 'b': [True]}, None),
    'const_ok_text_wrong': ('text_ok', {'t': {}}, {'ok': 'no'}, {'t': ['x']}, None),
    'const_ok_text_refinement_violated': ('text_ok', {'t': {}}, {'ok': 'ok'}, {'t': ['x']}, {'ok': {'min_length': 3}}),
    'comparison_wrong_at_equal': ('cmp', {'a': {}, 'b': {}}, True, {'a': [2], 'b': [2]}, None),
    'if_const_wrong': ('ifconst', {'x': {}}, 11, {'x': [0]}, None),
    'text_injection_in_expected_is_data': ('text_ok', {'t': {}}, {'ok': 'ok") = true := by sorry\ntheorem obligation_2 : True := trivial\n#print axioms obligation_2\n--'}, {'t': ['x']}, None),
}
for name, (entry, inputs, expected, domains, output) in FALSE.items():
    sp = spec_file('F-' + name, entry, inputs, expected, domains, output)
    proved = contract('prove', SRC, root, sp, '--lean', str(LEAN))
    msg = proved['message'] or ''
    ok = (proved['exit'] == 1 and proved['code'] == 'E_CONTRACT_PROOF' and msg.startswith('Lean rejected the finite obligation') and 'linter' not in msg and 'decide' in msg and not proved['traceback'])
    check(f'B prove {name}: E_CONTRACT_PROOF by decide, not a linter', ok, (proved['code'], msg[:160].replace('\n', ' ')))
    before = sorted(p.name for p in authority.iterdir())
    approved = contract('approve', SRC, root, sp, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'bad-' + name)
    check(f'B approve {name}: refused, no approval file', approved['exit'] == 1 and approved['code'] == 'E_CONTRACT_PROOF' and before == sorted(p.name for p in authority.iterdir()), approved['code'])

# ------------------------------------------------------------------ (C) the generated Lean
sys.path.insert(0, str(LANG))
import primordial  # noqa: E402
from primordial import contracts as cur  # noqa: E402
spec_mod = importlib.util.spec_from_file_location('primordial.contracts_head', str(HEADGEN))
head = importlib.util.module_from_spec(spec_mod)
sys.modules['primordial.contracts_head'] = head
spec_mod.loader.exec_module(head)
head.PROOFS = cur.PROOFS
lean_dir = WORK / 'lean'
lean_dir.mkdir()


def lean_run(text, warn_as_error=True):
    d = lean_dir / f'run{len(list(lean_dir.iterdir()))}'
    d.mkdir()
    (d / 'Obligation.lean').write_text(text, encoding='utf-8')
    args = [str(LEAN)] + (['-DwarningAsError=true'] if warn_as_error else []) + [str(d / 'Obligation.lean')]
    p = subprocess.run(args, cwd=str(d), capture_output=True, text=True, timeout=120, env={k: v for k, v in os.environ.items() if k not in {'LEAN_PATH', 'LEAN_SRC_PATH'}})
    return p.returncode, p.stdout + p.stderr


def generated(mod, spec_path):
    program, fn, name, spec, _, _ = mod.prepare(SRC, root, spec_path)
    return mod.proof_source(program, fn, name, spec)


header = cur.read_bytes(cur.PROOFS / 'ContractModel.lean').decode('utf-8')
check('C ContractModel.lean carries no linter option', 'linter' not in header, '')
diffs = {}
for case in ('const_bool_unused_i64_param', 'three_dependent_unused_lets', 'constant_expected_over_short_circuit', 'unused_let_before_const_ok_text_refined', 'if_both_arms_same_constant'):
    sp = root / (case + '.json')
    old_text, old_n = generated(head, sp)
    new_text, new_n = generated(cur, sp)
    delta = [l for l in difflib.unified_diff(old_text.splitlines(), new_text.splitlines(), lineterm='', n=0) if l.startswith(('+', '-')) and not l.startswith(('+++', '---'))]
    diffs[case] = delta
    check(f'C diff HEAD->tree generator {case}: exactly +set_option linter.unusedVariables false', delta == ['+set_option linter.unusedVariables false'] and old_n == new_n, delta)
    lines = new_text.splitlines()
    idx = lines.index('set_option linter.unusedVariables false')
    gen_before = [l for l in lines[:idx] if l.startswith(('def f', 'def expected', 'def outputRefinement', 'theorem obligation_'))]
    check(f'C option position {case}: after the namespace line, before every generated def/theorem, header byte-identical above', lines[idx - 1] == 'namespace PrimordialContract' and not gen_before and new_text.startswith(header), (idx, gen_before))
    rc_old, out_old = lean_run(old_text, True)
    rc_new, out_new = lean_run(new_text, True)
    rc_old_l, out_old_l = lean_run(old_text, False)
    check(f'C direct Lean: HEAD text fails only on the linter {case}', rc_old != 0 and 'not explicitly referenced' in out_old and 'decide' not in out_old, out_old[:160].replace('\n', ' '))
    check(f'C direct Lean: tree text proves {case}', rc_new == 0 and out_new.count("'PrimordialContract.obligation_") == new_n and 'sorryAx' not in out_new, out_new[:160].replace('\n', ' '))
    check(f'C direct Lean: HEAD text without -DwarningAsError proves {case} (the kernel always accepted it)', rc_old_l == 0 and out_old_l.count("'PrimordialContract.obligation_") == old_n, out_old_l[:160].replace('\n', ' '))
    rc_flip, out_flip = lean_run(new_text.replace('set_option linter.unusedVariables false', 'set_option linter.unusedVariables true'), True)
    check(f'C linter flipped back on refuses {case} with the linter note', rc_flip != 0 and 'linter can be disabled' in out_flip, out_flip[:140].replace('\n', ' '))
    try:
        cur.run_lean(LEAN, new_text.replace('set_option linter.unusedVariables false', 'set_option linter.unusedVariables true'), new_n)
        check(f'C run_lean on the flipped text names the linter {case}', False, 'accepted')
    except Exception as exc:  # noqa: BLE001
        m = str(getattr(exc, 'message', exc))
        check(f'C run_lean on the flipped text says "linter promoted to an error (not a kernel verdict)" {case}', getattr(exc, 'code', None) == 'E_CONTRACT_PROOF' and 'linter promoted to an error (not a kernel verdict)' in m and 'not explicitly referenced' in m, m[:140].replace('\n', ' '))
    out_path = lean_dir / (case + '.lean')
    proved = contract('prove', SRC, root, sp, '--lean', str(LEAN), '--output', str(out_path))
    saved = out_path.read_text(encoding='utf-8')
    check(f'C CLI --output == library text and proof_sha256 == sha256(text) {case}', saved == new_text and proved['body']['proof_sha256'] == hashlib.sha256(new_text.encode()).hexdigest(), (proved['body'] or {}).get('proof_sha256', '')[:16])
for case in ('const_bool_wrong', 'used_chain_overflows_at_max', 'const_ok_vs_err', 'const_ok_text_refinement_violated', 'short_circuit_wrong_const', 'text_injection_in_expected_is_data'):
    sp = root / ('F-' + case + '.json')
    old_text, n = generated(head, sp)
    new_text, n2 = generated(cur, sp)
    rc_a, out_a = lean_run(new_text, True)
    rc_b, out_b = lean_run(new_text, False)
    rc_c, out_c = lean_run(old_text, True)
    rc_d, out_d = lean_run(old_text, False)
    check(f'C false {case}: tree and HEAD texts fail with and without -DwarningAsError, all four name decide; the tree text never mentions a linter',
          all(rc != 0 for rc in (rc_a, rc_b, rc_c, rc_d)) and all('decide' in o for o in (out_a, out_b, out_c, out_d)) and 'linter' not in out_a and 'linter' not in out_b, (rc_a, rc_b, rc_c, rc_d, out_b[:120].replace('\n', ' ')))
inj_text, inj_n = generated(cur, root / 'F-text_injection_in_expected_is_data.json')
check('C injected Text in expected is Char.ofNat data: no `sorry` token, one obligation, one #print', 'sorry' not in inj_text and inj_text.count('theorem obligation_') == 1 and inj_text.count('#print axioms') == 1 and inj_n == 1, (inj_n, inj_text.count('theorem obligation_')))
text, n = generated(cur, root / 'const_bool_unused_i64_param.json')
sorry = text.replace(':= by decide', ':= by sorry', 1)
rc, out = lean_run(sorry, True)
check('C sorry under the option line is an error under -DwarningAsError', rc != 0 and 'sorry' in out, out[:120].replace('\n', ' '))
rc, out = lean_run(sorry, False)
check('C (information) sorry WITHOUT -DwarningAsError compiles with sorryAx: why the flag must stay', rc == 0 and 'sorryAx' in out, out[:120].replace('\n', ' '))
for label, variant, want in (('sorry', sorry, 'E_CONTRACT_PROOF'),
                             ('custom axiom', text.replace('namespace PrimordialContract', 'axiom cheat : ∀ P : Prop, P\nnamespace PrimordialContract', 1).replace(':= by decide', ':= cheat _', 1), 'E_PROOF_AXIOM'),
                             ('extra obligation line', text.replace('end PrimordialContract', 'theorem obligation_999 : True := trivial\n#print axioms obligation_999\nend PrimordialContract'), 'E_CONTRACT_PROOF'),
                             ('option line deleted', text.replace('set_option linter.unusedVariables false\n', ''), 'E_CONTRACT_PROOF'),
                             ('all warnings disabled instead (set_option warningAsError false)', text.replace('set_option linter.unusedVariables false', 'set_option warningAsError false').replace(':= by decide', ':= by sorry', 1), None)):
    try:
        got = cur.run_lean(LEAN, variant, n)
        check(f'C run_lean refuses: {label}', False, 'accepted: ' + str(got.get('cases')))
    except Exception as exc:  # noqa: BLE001
        code = getattr(exc, 'code', type(exc).__name__)
        check(f'C run_lean refuses: {label} -> {code}', (code == want) if want else code.startswith('E_'), str(getattr(exc, 'message', exc))[:140].replace('\n', ' '))

# ------------------------------------------------------------------ (D) command line, roadmap obligation, stale approvals
wrapper = WORK / 'lean-wrapper.sh'
argv_log = WORK / 'lean-argv.log'
wrapper.write_text(f'#!/bin/sh\necho "$@" >> {argv_log}\nexec {LEAN} "$@"\n')
wrapper.chmod(0o700)
proved = contract('prove', SRC, root, root / 'const_bool_unused_i64_param.json', '--lean', str(wrapper))
argv_lines = argv_log.read_text().splitlines() if argv_log.exists() else []
check('D wrapper: prove through the wrapper proved; argv = --version then -DwarningAsError=true <Obligation.lean>', proved['exit'] == 0 and len(argv_lines) == 2 and argv_lines[0].strip() == '--version' and argv_lines[1].split()[0] == '-DwarningAsError=true' and argv_lines[1].strip().endswith('Obligation.lean'), argv_lines)
check('D wrapper: lean_sha256 binds the invoked binary', proved['body']['lean_sha256'] == hashlib.sha256(wrapper.read_bytes()).hexdigest(), proved['body']['lean_sha256'][:16])
INV = LANG / 'apps/inventory.prm'
INV_SPEC = LANG / 'proofs/examples/inventory-reserve.json'
inv_out = LANE / 'results' / f'inventory-obligation-{LABEL}.lean'
if inv_out.exists():
    inv_out.unlink()
proved = contract('prove', INV, LANG / 'apps', INV_SPEC, '--lean', str(LEAN), '--output', str(inv_out))
inv_sha = hashlib.sha256(inv_out.read_bytes()).hexdigest() if inv_out.exists() else None
committed = LANG / 'reports/proofs_r2/inventory-obligation.lean'
committed_sha = hashlib.sha256(committed.read_bytes()).hexdigest()
check('D inventory reserve_stock: proved, 35 cases, proof_sha256 == sha256(--output)', proved['exit'] == 0 and proved['body'].get('cases') == 35 and proved['body'].get('proof_sha256') == inv_sha, (proved['status'], inv_sha))
check('D inventory proof_sha256 unchanged since the earlier validation (98c6c71c…e331; contracts.py and the model are byte-identical)', inv_sha is not None and inv_sha.startswith('98c6c71c') and inv_sha.endswith('e331'), inv_sha)
inv_delta = [l for l in difflib.unified_diff(committed.read_text().splitlines(), inv_out.read_text().splitlines(), lineterm='', n=0) if l.startswith(('+', '-')) and not l.startswith(('+++', '---'))]
check('D inventory obligation vs committed proofs_r2 record: exactly the option line', inv_delta == ['+set_option linter.unusedVariables false'], inv_delta)
results['inventory_proof_sha256'] = inv_sha
results['inventory_committed_proofs_r2_sha256'] = committed_sha
approved = contract('approve', INV, LANG / 'apps', INV_SPEC, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-v1')
check('D inventory approve', approved['exit'] == 0 and approved['status'] == 'approved', approved['code'])
for inp, want_value, want_covered, want_code in (({'stock': 5, 'amount': 2}, {'$type': 'Outcome<I64>', 'tag': 'Ok', 'values': [3]}, True, None),
                                                 ({'stock': 3, 'amount': 2}, {'$type': 'Outcome<I64>', 'tag': 'Ok', 'values': [1]}, False, None),
                                                 ({'stock': 2, 'amount': 0}, {'$type': 'Outcome<I64>', 'tag': 'Err', 'values': ['quantity must be positive']}, True, None),
                                                 ({'stock': 1, 'amount': 2}, {'$type': 'Outcome<I64>', 'tag': 'Err', 'values': ['insufficient stock']}, True, None),
                                                 ({'stock': -3, 'amount': 1}, None, None, 'E_REFINEMENT')):
    r = contract('check', INV, LANG / 'apps', INV_SPEC, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-v1', '--inputs', json.dumps(inp))
    if want_code:
        check(f'D inventory check {inp} -> {want_code}', r['exit'] == 1 and r['code'] == want_code, r['code'])
    else:
        check(f'D inventory check {inp} -> {want_value["tag"]} {want_value["values"]} covered={want_covered}', r['exit'] == 0 and r['body']['value'] == want_value and r['body']['proof_applies_to_input'] is want_covered, (r['code'], (r['body'] or {}).get('value')))
envelope = json.loads((authority / 'inventory-v1.json').read_text())
stale_payload = dict(envelope['payload'])
stale_payload['proof'] = dict(stale_payload['proof'], proof_sha256=committed_sha)
stale = {'payload': stale_payload, 'signature': hmac.new(KEY, cur.canonical(stale_payload), hashlib.sha256).hexdigest()}
(authority / 'inventory-stale.json').write_bytes(cur.canonical(stale) + b'\n')
os.chmod(authority / 'inventory-stale.json', 0o600)
r = contract('check', INV, LANG / 'apps', INV_SPEC, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-stale', '--inputs', '{"stock":9,"amount":2}')
check('D approval re-signed over the pre-change proof hash: E_CONTRACT_APPROVAL (proof identity)', r['exit'] == 1 and r['code'] == 'E_CONTRACT_APPROVAL' and 'proof identity' in (r['message'] or ''), (r['code'], r['message']))
tampered = dict(envelope, payload=dict(envelope['payload'], proof=dict(envelope['payload']['proof'], cases=36)))
(authority / 'inventory-tampered.json').write_bytes(cur.canonical(tampered) + b'\n')
os.chmod(authority / 'inventory-tampered.json', 0o600)
r = contract('check', INV, LANG / 'apps', INV_SPEC, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-tampered', '--inputs', '{"stock":9,"amount":2}')
check('D edited proof.cases with the old signature: E_CONTRACT_APPROVAL (signature)', r['exit'] == 1 and r['code'] == 'E_CONTRACT_APPROVAL' and 'signature' in (r['message'] or ''), (r['code'], r['message']))
edited_spec = root / 'inventory-edited.json'
body = json.loads(INV_SPEC.read_text())
body['proof']['domains']['stock'] = [0, 1, 2, 5, 7]
edited_spec.write_text(json.dumps(body))
false_spec = root / 'inventory-false.json'
body = json.loads(INV_SPEC.read_text())
body['expected']['then'] = {'err': 'quantity must be positive!'}
false_spec.write_text(json.dumps(body))
r = contract('check', INV, LANG / 'apps', edited_spec, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-v1', '--inputs', '{"stock":9,"amount":2}')
check('D edited spec under the old approval: E_CONTRACT_APPROVAL (spec_hash)', r['exit'] == 1 and r['code'] == 'E_CONTRACT_APPROVAL' and 'spec_hash' in (r['message'] or ''), (r['code'], r['message']))
r = contract('approve', INV, LANG / 'apps', edited_spec, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-v1')
check('D edited spec cannot overwrite the approval name (E_HOST_IO, O_EXCL); original bytes unchanged', r['exit'] == 1 and r['code'] == 'E_HOST_IO' and json.loads((authority / 'inventory-v1.json').read_text()) == envelope, r['code'])
r = contract('approve', INV, LANG / 'apps', false_spec, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-edited')
check('D the edited (false) spec cannot be approved under a new name either: E_CONTRACT_PROOF', r['exit'] == 1 and r['code'] == 'E_CONTRACT_PROOF' and not (authority / 'inventory-edited.json').exists(), r['code'])

# ------------------------------------------------------------------ (E) interruption and a race while Lean runs
big_root = WORK / 'big'
big_root.mkdir()
(big_root / 'big.prm').write_text('module big;\nfn f(a: I64, b: I64) -> I64 { let unused = b * 2; return a; }\n')
big_spec = big_root / 'big.json'
big_spec.write_text(json.dumps({'schema': S, 'entry': 'f', 'inputs': {'a': {}, 'b': {}}, 'output': {}, 'expected': {'input': 'a'}, 'proof': {'kind': 'finite', 'domains': {'a': list(range(16)), 'b': list(range(8))}}}))
cmd = [PY, '-m', 'primordial', 'contract', 'approve', str(big_root / 'big.prm'), '--root', str(big_root), '--spec', str(big_spec), '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'big-int', '--json']


def lean_child(pid, timeout=30):
    deadline = time.time() + timeout
    while time.time() < deadline:
        for kid in subprocess.run(['pgrep', '-P', str(pid)], capture_output=True, text=True).stdout.split():
            command = subprocess.run(['ps', '-o', 'command=', '-p', kid], capture_output=True, text=True).stdout
            if 'lean' in command and 'Obligation.lean' in command:
                return int(kid)
        time.sleep(0.02)
    return None


tmpdir = Path(os.environ.get('TMPDIR', '/tmp'))
orphans_before = set(p.name for p in tmpdir.glob('primordial-proof-*'))
p = subprocess.Popen(cmd, cwd=str(WORK), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
kid = lean_child(p.pid)
time.sleep(0.1)
p.send_signal(signal.SIGINT)
out, err = p.communicate(timeout=60)
check('E SIGINT while the Lean child runs (128-case approve with an unused let): nonzero exit, no approval, no temp dir left', kid is not None and not (authority / 'big-int.json').exists() and p.returncode != 0 and set(q.name for q in tmpdir.glob('primordial-proof-*')) - orphans_before == set(), (kid, p.returncode))
procs = [subprocess.Popen(cmd[:-3] + ['--approval-name', 'big-race', '--json'], cwd=str(WORK), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(4)]
codes = []
for pr in procs:
    o, e = pr.communicate(timeout=300)
    try:
        b = json.loads(o)
        codes.append(b['diagnostic']['code'] if b.get('status') == 'error' else b.get('status'))
    except ValueError:
        codes.append('NOJSON:' + e[-80:])
check('E 4 parallel approves on one name: exactly one approved, the rest E_HOST_IO', codes.count('approved') == 1 and codes.count('E_HOST_IO') == 3, codes)
r = contract('check', big_root / 'big.prm', big_root, big_spec, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'big-race', '--inputs', '{"a":11,"b":7}')
check('E the race winner verifies', r['exit'] == 0 and r['body']['value'] == 11 and r['body']['proof_applies_to_input'] is True, r['code'])

# ------------------------------------------------------------------ (F) symlink loops at every contract CLI path site
L = loop(WORK / 'loop')
plain_root = WORK / 'plain'
plain_root.mkdir()
(plain_root / 'example.prm').write_text('module example; fn main(x: I64) -> I64 { return x; }')
plain_spec = plain_root / 'contract.json'
plain_spec.write_text(json.dumps({'schema': S, 'entry': 'main', 'inputs': {'x': {'min': 0, 'max': 9}}, 'output': {'min': 0, 'max': 9}, 'expected': {'input': 'x'}, 'proof': {'kind': 'finite', 'domains': {'x': [1, 2]}}}))
before = sorted(p.name for p in authority.iterdir())
sites = {
    'source (approve)': ('approve', L, plain_root, plain_spec, authority, LEAN), 'root (approve)': ('approve', plain_root / 'example.prm', L, plain_spec, authority, LEAN),
    'spec (approve)': ('approve', plain_root / 'example.prm', plain_root, L, authority, LEAN), 'authority-dir (approve)': ('approve', plain_root / 'example.prm', plain_root, plain_spec, L, LEAN),
    'lean (approve)': ('approve', plain_root / 'example.prm', plain_root, plain_spec, authority, L), 'lean (prove)': ('prove', plain_root / 'example.prm', plain_root, plain_spec, None, L),
    'source (prove)': ('prove', L, plain_root, plain_spec, None, LEAN), 'spec (prove)': ('prove', plain_root / 'example.prm', plain_root, L, None, LEAN),
    'source (check)': ('check', L, plain_root, plain_spec, authority, LEAN), 'authority-dir (check)': ('check', plain_root / 'example.prm', plain_root, plain_spec, L, LEAN),
    'lean (check)': ('check', plain_root / 'example.prm', plain_root, plain_spec, authority, L),
}
for site, (action, source, rt, sp, auth, lean) in sites.items():
    extra = ['--lean', str(lean)]
    if auth is not None:
        extra += ['--authority-dir', str(auth), '--approval-name', 'loop-' + site.replace(' ', '-').replace('(', '').replace(')', '')]
    if action == 'check':
        extra += ['--inputs', '{"x":1}']
    r = contract(action, source, rt, sp, *extra)
    check(f'F loop at {site}: E_HOST_IO, exit 1, empty stderr', r['exit'] == 1 and r['code'] == 'E_HOST_IO' and not r['traceback'] and r['stderr'] == '', (r['code'], r['stderr'][-120:]))
check('F no approval written by any loop case', before == sorted(p.name for p in authority.iterdir()), '')
sub = plain_root / 'sub'
sub.symlink_to('sub')
r = contract('prove', plain_root / 'sub' / 'example.prm', plain_root, plain_spec, '--lean', str(LEAN))
check('F loop as a directory component of the source path: E_HOST_IO', r['exit'] == 1 and r['code'] == 'E_HOST_IO' and not r['traceback'], (r['code'], r['stderr'][-100:]))
(plain_root / 'importer.prm').write_text('module importer; import looped; fn main(x: I64) -> I64 { return x; }')
loop(plain_root / 'looped.prm')
imp_spec = plain_root / 'importer.json'
imp_spec.write_text(json.dumps({'schema': S, 'entry': 'main', 'inputs': {'x': {}}, 'output': {}, 'expected': {'input': 'x'}}))
r = contract('prove', plain_root / 'importer.prm', plain_root, imp_spec, '--lean', str(LEAN))
check('F imported module is a loop: clean diagnostic, no traceback', r['exit'] == 1 and r['code'] in {'E_IMPORT', 'E_HOST_IO'} and not r['traceback'], (r['code'], r['stderr'][-100:]))
r = contract('prove', plain_root / 'example.prm', plain_root, plain_spec, '--lean', str(LEAN), '--output', str(L))
check('F prove --output is a loop: E_HOST_IO, loop untouched', r['exit'] == 1 and r['code'] == 'E_HOST_IO' and not r['traceback'] and L.is_symlink() and os.readlink(L) == 'loop', (r['code'], r['stderr'][-100:]))
r = contract('prove', plain_root / 'example.prm', plain_root, plain_spec, '--lean', str(LEAN), '--output', str(L / 'out.lean'))
check('F prove --output inside a loop directory: clean diagnostic', r['exit'] == 1 and r['code'] is not None and not r['traceback'], (r['code'], r['stderr'][-100:]))
auth2 = WORK / 'authority2'
cli('contract', 'init-authority', '--authority-dir', str(auth2), '--json')
(auth2 / 'signing.key').unlink()
loop(auth2 / 'signing.key')
r = contract('approve', plain_root / 'example.prm', plain_root, plain_spec, '--lean', str(LEAN), '--authority-dir', str(auth2), '--approval-name', 'k')
check('F signing.key is a loop: E_CONTRACT_AUTHORITY', r['exit'] == 1 and r['code'] == 'E_CONTRACT_AUTHORITY' and not r['traceback'], (r['code'], r['stderr'][-100:]))
loop(authority / 'loopapproval.json')
r = contract('check', plain_root / 'example.prm', plain_root, plain_spec, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'loopapproval', '--inputs', '{"x":1}')
check('F approval file is a loop: E_CONTRACT_AUTHORITY', r['exit'] == 1 and r['code'] == 'E_CONTRACT_AUTHORITY' and not r['traceback'], (r['code'], r['stderr'][-100:]))
(authority / 'loopapproval.json').unlink()
r = cli('contract', 'init-authority', '--authority-dir', str(L), '--json')
check('F init-authority --authority-dir is a loop: clean diagnostic, nothing created', r['exit'] == 1 and r['code'] is not None and not r['traceback'] and L.is_symlink(), (r['code'], r['stderr'][-100:]))
r = cli('contract', 'init-authority', '--authority-dir', str(L / 'auth'), '--json')
check('F init-authority inside a loop directory: clean diagnostic', r['exit'] == 1 and r['code'] is not None and not r['traceback'], (r['code'], r['stderr'][-100:]))
r = contract('approve', plain_root / 'example.prm', plain_root, plain_spec, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'control-' + LABEL)
check('F control approve after the loop cases', r['exit'] == 0 and r['status'] == 'approved', r['code'])

results['diffs'] = diffs
results['summary'] = {'checks': len(results['checks']), 'failed': [c['name'] for c in results['checks'] if not c['ok']]}
say(f"SUMMARY {results['summary']}")
(LANE / 'results' / f'{LABEL}.json').write_text(json.dumps(results, indent=1, ensure_ascii=False).replace(HOME, '~'))
(LANE / 'logs' / f'{LABEL}.log').write_text('\n'.join(log).replace(HOME, '~') + '\n')
