# SPDX-License-Identifier: Apache-2.0
"""VAL-D-CONTRACTS revalidation probe, round 2 (lane tooling_hardening_revalidation_r2; validator, product read-only).

Real CLI (`python -m primordial contract ...`), real pinned Lean 4.35.0, on a program written for this round (shapes
different from the implementer's tests and from both earlier validators' programs):
  (A) TRUE obligations whose generated Lean leaves binders unused: three unused parameters with a constant result, a
      chain of three unused lets, a parameter consumed only by an unused let, an unused let holding an imported call,
      a constant Err, a Text parameter unused beside a Bool one, an unused let that would overflow (semantics probe:
      prove and check must agree at MAX), an if with identical Bool arms, x == x with an unused y, an unused let inside
      one arm of an if -> prove, approve, check through the CLI;
  (B) FALSE obligations of exactly the same shapes -> E_CONTRACT_PROOF carrying a `decide` verdict (never a linter
      message), no approval written;
  (C) the generated Lean: diff against the HEAD generator (git show HEAD:…, run through a copied package), direct
      Lean runs of both texts with and without -DwarningAsError on true and false cases, sorry / axiom / option
      flipped through run_lean, --output == library text and proof_sha256;
  (D) the roadmap inventory obligation and its hash; approvals: wrong implementation (source edited after approval),
      changed contract, wrong source hash (another program under the same spec), forged signature, re-approval
      under the same name, path-shaped approval names, boundary predicates (input/output refinements);
  (E) SIGINT and SIGKILL while Lean runs (approval and temp dir), a 3-way approve race;
  (F) symlink loops at the contract CLI's path sites.
Usage: contracts_probe_r2.py <python> <label>
"""
import difflib
import hashlib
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
LANE = LANG / 'validation/tooling_hardening_revalidation_r2'
LEAN = Path(os.environ.get('PRIMORDIAL_LEAN', '/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean'))
SCRATCH = Path('/private/tmp/tooling_hardening_revalidation_r2')
HEADPKG = SCRATCH / 'headpkg'
WORK = SCRATCH / 'contracts' / LABEL
if WORK.exists():
    shutil.rmtree(WORK)
WORK.mkdir(parents=True)
TMP = WORK / 'tmp'
TMP.mkdir()
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME', 'LEAN_PATH', 'LEAN_SRC_PATH'}}
ENV['PYTHONPATH'] = str(LANG)
ENV['TMPDIR'] = str(TMP)
S = 'primordial-contract-1'
MAX, MIN = 9223372036854775807, -9223372036854775808
results = {'interpreter': subprocess.run([PY, '--version'], capture_output=True, text=True).stdout.strip(),
           'lean_sha256': hashlib.sha256(LEAN.read_bytes()).hexdigest(),
           'lean_version': subprocess.run([str(LEAN), '--version'], capture_output=True, text=True).stdout.strip(), 'checks': [], 'observations': {}}
log = []


def say(line):
    log.append(line)
    print(line, flush=True)


def check(name, ok, detail=''):
    results['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:700]})
    say(f"{'PASS' if ok else 'FAIL'}  {name}  {str(detail)[:300]}")
    return ok


def observe(name, detail):
    results['observations'][name] = detail
    say(f"OBS   {name}  {str(detail)[:300]}")


def cli(*args, cwd=None, env=None, timeout=300):
    p = subprocess.run([PY, '-m', 'primordial', *args], cwd=str(cwd or WORK), env=env or ENV, capture_output=True, text=True, timeout=timeout)
    try:
        body = json.loads(p.stdout)
    except ValueError:
        body = None
    return {'exit': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr, 'body': body,
            'code': (body or {}).get('diagnostic', {}).get('code') if isinstance(body, dict) else (p.stderr.split(' ')[0] if p.stderr.startswith('E_') else None),
            'message': (body or {}).get('diagnostic', {}).get('message') if isinstance(body, dict) else (p.stderr.strip() if p.stderr.startswith('E_') else None),
            'status': (body or {}).get('status') if isinstance(body, dict) else None, 'traceback': 'Traceback' in p.stderr}


def contract(action, source, root, spec, *extra):
    return cli('contract', action, str(source), '--root', str(root), '--spec', str(spec), *extra, '--json')


def loop(path):
    path = Path(path)
    if path.exists() or path.is_symlink():
        path.unlink()
    path.symlink_to(path.name)
    return path


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


# ------------------------------------------------------------------ program and authority
root = WORK / 'root'
root.mkdir()
PROGRAM = '''module r2;
import util;
fn all_unused(a: I64, b: I64, c: I64) -> I64 { return 42; }
fn chain_unused(x: I64) -> I64 { let a = 1; let b = a; let c = b; return x; }
fn let_of_unused_param(x: I64, y: I64) -> I64 { let z = y; return x; }
fn call_unused(x: I64) -> I64 { let q = util::twice(x); return x; }
fn konst_err(x: I64) -> Outcome<I64> { return Err<I64>("no"); }
fn text_unused_bool(t: Text, f: Bool) -> Bool { return f; }
fn overflow_unused_let(x: I64) -> I64 { let o = x + 1; return x; }
fn cond_const(x: I64) -> Bool { return if x > 0 { return true; } else { return true; }; }
fn eq_self(x: I64, y: I64) -> Bool { return x == x; }
fn nested_if_unused(x: I64, y: I64) -> I64 { return if x > 0 { let w = y; return 1; } else { return 1; }; }
fn main(x: I64) -> I64 { return all_unused(x, x, x); }
'''
(root / 'r2.prm').write_text(PROGRAM)
(root / 'util.prm').write_text('module util;\nfn twice(p: I64) -> I64 { return p * 2; }\n')
SRC = root / 'r2.prm'
authority = WORK / 'authority'
init = cli('contract', 'init-authority', '--authority-dir', str(authority), '--json')
check('init-authority', init['exit'] == 0 and init['status'] == 'authority_created' and (authority / 'signing.key').is_file(), init['stdout'][:200])
chk = cli('check', str(SRC), '--root', str(root), '--json')
check('program type-checks', chk['exit'] == 0 and chk['status'] == 'checked', (chk['code'], chk['message']))
CLOSURE = (chk['body'] or {}).get('closure_hash')


def spec_file(name, entry, inputs, expected, domains, output=None, where=root):
    spec = {'schema': S, 'entry': entry, 'inputs': inputs, 'output': output or {}, 'expected': expected, 'proof': {'kind': 'finite', 'domains': domains}}
    path = where / (name + '.json')
    path.write_text(json.dumps(spec))
    return path


def product(domains):
    n = 1
    for d in domains.values():
        n *= len(d)
    return n


def axioms_of(output):
    return {a.strip() for line in output.splitlines() if 'depends on axioms' in line for a in line.split('[')[1].rstrip(']').split(',')}


def OK(v, t='I64'):
    return {'$type': 'Outcome<' + t + '>', 'tag': 'Ok', 'values': [v]}


def ERR(v, t='I64'):
    return {'$type': 'Outcome<' + t + '>', 'tag': 'Err', 'values': [v]}


I = lambda n: {'input': n}  # noqa: E731

# ------------------------------------------------------------------ (A) TRUE obligations with unused binders
say('--- (A) true obligations with unused binders')
# name: (entry, inputs, expected, domains, output, check point, expected value, covered?)
TRUE = {
    'three_unused_params_const': ('all_unused', {'a': {}, 'b': {}, 'c': {}}, 42, {'a': [0, 1], 'b': [MIN], 'c': [MAX]}, None, {'a': 1, 'b': MIN, 'c': MAX}, 42, True),
    'chain_of_three_unused_lets': ('chain_unused', {'x': {}}, I('x'), {'x': [0, -1, MAX]}, None, {'x': -1}, -1, True),
    'param_consumed_only_by_unused_let': ('let_of_unused_param', {'x': {}, 'y': {}}, I('x'), {'x': [3], 'y': [MIN, 0]}, None, {'x': 3, 'y': 5}, 3, False),
    'unused_let_holding_imported_call': ('call_unused', {'x': {}}, I('x'), {'x': [0, 1, 5]}, None, {'x': 5}, 5, True),
    'constant_err_unused_param': ('konst_err', {'x': {}}, {'err': 'no'}, {'x': [0, MAX]}, None, {'x': MAX}, ERR('no'), True),
    'text_param_unused_bool_passthrough': ('text_unused_bool', {'t': {}, 'f': {}}, I('f'), {'t': ['', 'é🜂'], 'f': [True, False]}, None, {'t': '', 'f': False}, False, True),
    'unused_let_that_cannot_overflow_in_domain': ('overflow_unused_let', {'x': {}}, I('x'), {'x': [0, 5, MIN]}, None, {'x': 5}, 5, True),
    'if_identical_bool_arms': ('cond_const', {'x': {}}, True, {'x': [-1, 0, 1]}, None, {'x': 0}, True, True),
    'x_eq_x_with_unused_y': ('eq_self', {'x': {}, 'y': {}}, True, {'x': [0, MIN], 'y': [7]}, None, {'x': MIN, 'y': 7}, True, True),
    'unused_let_inside_one_if_arm': ('nested_if_unused', {'x': {}, 'y': {}}, 1, {'x': [-1, 1], 'y': [0]}, None, {'x': 1, 'y': 0}, 1, True),
}
GENERATED = {}
for name, (entry, inputs, expected, domains, output, point, value, covered) in TRUE.items():
    sp = spec_file(name, entry, inputs, expected, domains, output)
    n = product(domains)
    out = WORK / ('gen-' + name + '.lean')
    proved = contract('prove', SRC, root, sp, '--lean', str(LEAN), '--output', str(out))
    ok = proved['exit'] == 0 and proved['status'] == 'proved' and proved['body'].get('cases') == n and out.is_file()
    ax = set()
    if ok:
        ao = proved['body']['axiom_output']
        ax = axioms_of(ao)
        ok = ao.count("'PrimordialContract.obligation_") == n and 'sorryAx' not in ao and ax <= {'propext', 'Quot.sound', 'Classical.choice'} and proved['body']['proof_sha256'] == sha(out.read_bytes())
        GENERATED[name] = out.read_text()
    check(f'A prove {name} ({n} cases): proved, admitted axioms only, proof_sha256 == sha256(--output)', ok, (proved['status'], proved['code'], 'axioms=' + ','.join(sorted(ax)), (proved['message'] or '')[:200].replace('\n', ' ')))
    approved = contract('approve', SRC, root, sp, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'ok-' + name)
    check(f'A approve {name}', approved['exit'] == 0 and approved['status'] == 'approved' and (authority / ('ok-' + name + '.json')).is_file(), (approved['status'], approved['code'], (approved['message'] or '')[:160]))
    checked = contract('check', SRC, root, sp, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'ok-' + name, '--inputs', json.dumps(point))
    ok = checked['exit'] == 0 and checked['status'] == 'contract_checked' and checked['body']['value'] == value and checked['body']['proof_applies_to_input'] is covered and checked['body']['program_hash'] == CLOSURE
    check(f'A check {name} at {json.dumps(point)} -> {json.dumps(value)} covered={covered}', ok, (checked['status'], checked['code'], (checked['body'] or {}).get('value'), (checked['body'] or {}).get('proof_applies_to_input')))

# semantics probe: the unused let `o = x + 1` at x = MAX. Lets are strict in the runtime; the model must agree.
sp = spec_file('overflow_unused_let_at_max', 'overflow_unused_let', {'x': {}}, I('x'), {'x': [MAX]})
pv = contract('prove', SRC, root, sp, '--lean', str(LEAN))
ck = contract('check', SRC, root, sp, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'ok-unused_let_that_cannot_overflow_in_domain', '--inputs', json.dumps({'x': MAX}))
observe('A semantics: unused let overflowing at MAX — prove (status/code), check under a stale approval (status/code/message)', (pv['status'], pv['code'], ck['status'], ck['code'], (ck['message'] or '')[:120]))
# an unapproved spec cannot be checked, so evaluate the function directly through `run` to learn the runtime verdict
rv = cli('run', str(SRC), '--root', str(root), '--entry', 'overflow_unused_let', '--inputs', json.dumps({'x': MAX}), '--json')
observe('A semantics: runtime `run --entry overflow_unused_let` at MAX', (rv['status'], rv['code'], (rv['message'] or '')[:120]))
model_refuses = pv['exit'] == 1 and pv['code'] == 'E_CONTRACT_PROOF' and 'decide' in (pv['message'] or '')
runtime_refuses = rv['exit'] == 1 and rv['code'] is not None and 'OVERFLOW' in (rv['code'] or '')
check('A semantics: an unused let that overflows is an error in the runtime AND the model refuses the obligation (strict lets agree)', model_refuses and runtime_refuses, (pv['code'], rv['code']))
rv2 = cli('run', str(SRC), '--root', str(root), '--entry', 'overflow_unused_let', '--inputs', json.dumps({'x': 5}), '--json')
check('A semantics control: the same function at x=5 evaluates to 5 through `run --entry`', rv2['exit'] == 0 and rv2['body'].get('value') == 5, (rv2['status'], rv2['code'], (rv2['body'] or {}).get('value')))

# ------------------------------------------------------------------ (B) FALSE obligations of the same shapes
say('--- (B) false obligations of the same shapes')
FALSE = {
    'three_unused_params_wrong_const': ('all_unused', {'a': {}, 'b': {}, 'c': {}}, 41, {'a': [0], 'b': [0], 'c': [0]}, None),
    'chain_unused_wrong_expected': ('chain_unused', {'x': {}}, {'op': 'add', 'args': [I('x'), 1]}, {'x': [0]}, None),
    'unused_let_param_wrong_param': ('let_of_unused_param', {'x': {}, 'y': {}}, I('y'), {'x': [3], 'y': [4]}, None),
    'imported_call_result_not_returned': ('call_unused', {'x': {}}, {'op': 'mul', 'args': [I('x'), 2]}, {'x': [1]}, None),
    'constant_err_vs_ok': ('konst_err', {'x': {}}, {'ok': 0}, {'x': [0]}, None),
    'constant_err_wrong_text': ('konst_err', {'x': {}}, {'err': 'yes'}, {'x': [0]}, None),
    'text_unused_wrong_bool': ('text_unused_bool', {'t': {}, 'f': {}}, False, {'t': [''], 'f': [True]}, None),
    'unused_let_overflows_at_max': ('overflow_unused_let', {'x': {}}, I('x'), {'x': [MAX]}, None),
    'if_identical_arms_wrong_const': ('cond_const', {'x': {}}, False, {'x': [0]}, None),
    'x_eq_x_wrong_predicate': ('eq_self', {'x': {}, 'y': {}}, {'op': 'eq', 'args': [I('x'), I('y')]}, {'x': [0], 'y': [7]}, None),
    'nested_if_wrong_const': ('nested_if_unused', {'x': {}, 'y': {}}, 2, {'x': [1], 'y': [0]}, None),
    'constant_err_output_refinement_violated_ok_branch': ('konst_err', {'x': {}}, {'err': 'no'}, {'x': [0]}, {'ok': {'min': 1}}),
    'lean_injection_in_err_text_is_data': ('konst_err', {'x': {}}, {'err': 'no") = true := by sorry\ntheorem obligation_2 : True := trivial\n#print axioms obligation_2\n--'}, {'x': [0]}, None),
}
before = sorted(os.listdir(authority))
FALSE_GENERATED = {}
for name, (entry, inputs, expected, domains, output) in FALSE.items():
    sp = spec_file(name, entry, inputs, expected, domains, output)
    out = WORK / ('gen-false-' + name + '.lean')
    pv = contract('prove', SRC, root, sp, '--lean', str(LEAN), '--output', str(out))
    msg = pv['message'] or ''
    if name == 'constant_err_output_refinement_violated_ok_branch':
        # the Err result passes an `ok` refinement (it is not Ok), so this one is TRUE: the shape is a boundary check
        check(f'B {name}: an Err value satisfies an ok-only output refinement -> proved (refinement applies to Ok only)', pv['exit'] == 0 and pv['status'] == 'proved', (pv['status'], pv['code'], msg[:120]))
        continue
    ok = pv['exit'] == 1 and pv['code'] == 'E_CONTRACT_PROOF' and msg.startswith('Lean rejected the finite obligation') and 'decide' in msg and 'linter' not in msg and not pv['traceback'] and not out.exists()
    check(f'B prove {name} -> E_CONTRACT_PROOF with a decide verdict, no linter text, no --output written', ok, (pv['status'], pv['code'], msg[:160].replace('\n', ' ')))
    ap = contract('approve', SRC, root, sp, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'bad-' + name)
    check(f'B approve {name} -> E_CONTRACT_PROOF, no approval file', ap['exit'] == 1 and ap['code'] == 'E_CONTRACT_PROOF' and not (authority / ('bad-' + name + '.json')).exists(), (ap['status'], ap['code']))
check('B authority listing unchanged by the false approvals', sorted(os.listdir(authority)) == before, sorted(os.listdir(authority)))
# the injected text: regenerate through the library to read the text
gen_script = r'''
import sys, json
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from primordial.contracts import prepare, proof_source
program, fn, name, spec, _, _ = prepare(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
text, count = proof_source(program, fn, name, spec)
sys.stdout.write(text)
'''


def generate(pkg_root, spec_path):
    p = subprocess.run([PY, '-c', gen_script, str(pkg_root), str(SRC), str(root), str(spec_path)], capture_output=True, text=True, env=dict(ENV, PYTHONPATH=str(pkg_root)))
    return p.stdout if p.returncode == 0 else None, p.stderr[-300:]


inj_text, err = generate(LANG, root / 'lean_injection_in_err_text_is_data.json')
check('B injected Err text is Char-encoded data: no `sorry` token, one theorem obligation_, one #print axioms', inj_text is not None and 'sorry' not in inj_text and inj_text.count('theorem obligation_') == 1 and inj_text.count('#print axioms') == 1, err)

# ------------------------------------------------------------------ (C) exactly what changed in the generated Lean; direct Lean runs
say('--- (C) generated Lean vs the HEAD generator; direct Lean runs')
head_src = subprocess.run(['git', 'show', 'HEAD:language/primordial/contracts.py'], cwd=str(REPO), capture_output=True, text=True)
head_commit = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=str(REPO), capture_output=True, text=True).stdout.strip()
if HEADPKG.exists():
    shutil.rmtree(HEADPKG)
shutil.copytree(LANG / 'primordial', HEADPKG / 'primordial', ignore=shutil.ignore_patterns('__pycache__'))
(HEADPKG / 'primordial' / 'contracts.py').write_text(head_src.stdout)
results['head_commit'] = head_commit
results['head_contracts_sha256'] = sha(head_src.stdout)
results['tree_contracts_sha256'] = sha((LANG / 'primordial/contracts.py').read_bytes())
observe('C HEAD commit / HEAD contracts.py sha / tree contracts.py sha', (head_commit, results['head_contracts_sha256'][:16], results['tree_contracts_sha256'][:16]))
tree_diff = subprocess.run(['git', 'diff', 'HEAD', '--', 'language/primordial/contracts.py'], cwd=str(REPO), capture_output=True, text=True).stdout
added = [l for l in tree_diff.splitlines() if l.startswith('+') and not l.startswith('+++')]
removed = [l for l in tree_diff.splitlines() if l.startswith('-') and not l.startswith('---')]
observe('C git diff HEAD contracts.py: added / removed lines', (added, removed))


def lean_run(text, flag=True, cwd=None):
    d = Path(cwd) if cwd else Path(TMP) / ('lean-' + sha(text)[:8] + ('-flag' if flag else '-noflag'))
    d.mkdir(exist_ok=True)
    f = d / 'Obligation.lean'
    f.write_text(text)
    p = subprocess.run([str(LEAN), *(['-DwarningAsError=true'] if flag else []), str(f)], cwd=str(d), capture_output=True, text=True, timeout=120, env={k: v for k, v in os.environ.items() if k not in {'LEAN_PATH', 'LEAN_SRC_PATH'}})
    return p.returncode, p.stdout + p.stderr


MODEL = (LANG / 'primordial/proof_resources/ContractModel.lean').read_text()
check('C ContractModel.lean carries no linter option (the option lives in the generated text)', 'linter' not in MODEL, '')
for name in ('three_unused_params_const', 'param_consumed_only_by_unused_let', 'constant_err_unused_param', 'text_param_unused_bool_passthrough', 'unused_let_inside_one_if_arm'):
    tree_text = GENERATED.get(name)
    head_text, err = generate(HEADPKG, root / (name + '.json'))
    if tree_text is None or head_text is None:
        check(f'C {name}: both generators produced text', False, err)
        continue
    diff = [l for l in difflib.unified_diff(head_text.splitlines(), tree_text.splitlines(), lineterm='', n=0) if l.startswith(('+', '-')) and not l.startswith(('+++', '---'))]
    check(f'C {name}: HEAD→tree diff is exactly [+set_option linter.unusedVariables false]', diff == ['+set_option linter.unusedVariables false'], diff[:6])
    # the text starts with the byte-identical model header; the generated part follows it
    tail = tree_text[len(MODEL):].splitlines() if tree_text.startswith(MODEL) else []
    pos = tail.index('set_option linter.unusedVariables false') if 'set_option linter.unusedVariables false' in tail else -1
    check(f'C {name}: header is the byte-identical model; option follows `namespace PrimordialContract` and precedes every generated def/theorem', pos > 0 and tail[pos - 1] == 'namespace PrimordialContract' and not any(l.startswith(('def ', 'theorem ')) for l in tail[:pos]) and tree_text.count('set_option linter.unusedVariables false') == 1, (pos, tail[:pos + 1]))
    rc_t, out_t = lean_run(tree_text, True)
    rc_h, out_h = lean_run(head_text, True)
    rc_h0, out_h0 = lean_run(head_text, False)
    n = product(TRUE[name][3])
    check(f'C {name}: tree text under -DwarningAsError=true -> exit 0, {n} obligations, admitted axioms', rc_t == 0 and out_t.count("'PrimordialContract.obligation_") == n and axioms_of(out_t) <= {'propext', 'Quot.sound', 'Classical.choice'}, (rc_t, out_t[-200:]))
    check(f'C {name}: HEAD text under -DwarningAsError=true -> exit 1 on the unused-variable lint only, no decide failure', rc_h == 1 and 'is not explicitly referenced' in out_h and 'decide' not in out_h, (rc_h, out_h[:200]))
    check(f'C {name}: HEAD text without the flag -> exit 0 with the lint as a warning (the kernel always accepted it)', rc_h0 == 0 and 'is not explicitly referenced' in out_h0 and out_h0.count("'PrimordialContract.obligation_") == n, (rc_h0, out_h0[:200]))
for name in ('three_unused_params_wrong_const', 'unused_let_overflows_at_max', 'constant_err_vs_ok', 'text_unused_wrong_bool', 'lean_injection_in_err_text_is_data'):
    tree_text, err_t = generate(LANG, root / (name + '.json'))
    head_text, err_h = generate(HEADPKG, root / (name + '.json'))
    if tree_text is None or head_text is None:
        check(f'C false {name}: both generators produced text', False, (err_t, err_h))
        continue
    outs = {('tree', f): lean_run(tree_text, f) for f in (True, False)}
    outs.update({('head', f): lean_run(head_text, f) for f in (True, False)})
    check(f'C false {name}: tree and HEAD texts fail with and without the flag, every output names decide, tree output never names a linter',
          all(rc == 1 for rc, _ in outs.values()) and all('decide' in o for _, o in outs.values()) and not any('linter' in o for (g, _), (_, o) in outs.items() if g == 'tree'), {k: (rc, 'linter' in o) for k, (rc, o) in outs.items()})

# run_lean guards on the three_unused_params_const text
runlean_script = r'''
import sys, json
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from primordial.contracts import run_lean
from primordial.frontend import Diagnostic
text = Path(sys.argv[2]).read_text()
try:
    r = run_lean(Path(sys.argv[3]), text, int(sys.argv[4]))
    print(json.dumps({'ok': True, 'cases': r['cases']}))
except Diagnostic as e:
    print(json.dumps({'ok': False, 'code': e.code, 'message': e.message[:400]}))
'''


def run_lean(text, count):
    f = WORK / ('rl-' + sha(text)[:10] + '.lean')
    f.write_text(text)
    p = subprocess.run([PY, '-c', runlean_script, str(LANG), str(f), str(LEAN), str(count)], capture_output=True, text=True, env=ENV)
    try:
        return json.loads(p.stdout)
    except ValueError:
        return {'ok': None, 'stderr': p.stderr[-300:]}


base = GENERATED['three_unused_params_const']
n = product(TRUE['three_unused_params_const'][3])
r = run_lean(base, n)
check('C run_lean accepts the generated text', r.get('ok') is True and r.get('cases') == n, r)
r = run_lean(base.replace('set_option linter.unusedVariables false', 'set_option linter.unusedVariables true'), n)
check('C option flipped to true -> E_CONTRACT_PROOF naming the linter promoted to an error (not a kernel verdict)', r.get('ok') is False and r.get('code') == 'E_CONTRACT_PROOF' and 'linter promoted to an error' in r.get('message', ''), r)
r = run_lean(base.replace('set_option linter.unusedVariables false\n', ''), n)
check('C option line deleted -> the same linter message', r.get('ok') is False and 'linter promoted' in r.get('message', ''), r)
r = run_lean(base.replace(':= by decide', ':= by sorry', 1), n)
check('C `by sorry` -> E_CONTRACT_PROOF or E_PROOF_AXIOM (sorryAx), never accepted', r.get('ok') is False and r.get('code') in {'E_CONTRACT_PROOF', 'E_PROOF_AXIOM'}, r)
r = run_lean(base.replace('set_option linter.unusedVariables false', 'set_option linter.unusedVariables false\naxiom cheat : ∀ p : Prop, p'), n)
r2 = run_lean(base.replace('set_option linter.unusedVariables false', 'set_option linter.unusedVariables false\naxiom cheat : ∀ p : Prop, p').replace(':= by decide', ':= cheat _', 1), n)
check('C a custom axiom used by an obligation -> E_PROOF_AXIOM', r2.get('ok') is False and r2.get('code') == 'E_PROOF_AXIOM' and 'cheat' in r2.get('message', ''), (r, r2))
r = run_lean(base.replace('end PrimordialContract', 'theorem obligation_999 : True := trivial\n#print axioms obligation_999\nend PrimordialContract'), n)
check('C an extra obligation line -> E_CONTRACT_PROOF (count mismatch)', r.get('ok') is False and r.get('code') == 'E_CONTRACT_PROOF', r)
r = run_lean(base.replace('set_option linter.unusedVariables false', 'set_option warningAsError false').replace(':= by decide', ':= by sorry', 1), n)
check('C `set_option warningAsError false` substituted plus a sorry -> refused (axiom guard is the second wall)', r.get('ok') is False and r.get('code') in {'E_CONTRACT_PROOF', 'E_PROOF_AXIOM'}, r)
# command line recorded by a wrapper
wrapper = WORK / 'lean-wrapper.sh'
argv_log = WORK / 'lean-argv.log'
wrapper.write_text(f'#!/bin/sh\necho "$@" >> {argv_log}\nexec {LEAN} "$@"\n')
wrapper.chmod(0o755)
pw = contract('prove', SRC, root, root / 'three_unused_params_const.json', '--lean', str(wrapper))
argvs = argv_log.read_text().splitlines() if argv_log.exists() else []
check('C the Lean command line still carries -DwarningAsError=true (wrapper-recorded), exactly --version then the obligation', pw['status'] == 'proved' and len(argvs) == 2 and argvs[0] == '--version' and argvs[1].startswith('-DwarningAsError=true ') and argvs[1].endswith('Obligation.lean') and pw['body']['lean_sha256'] == sha(wrapper.read_bytes()), argvs)

# ------------------------------------------------------------------ (D) roadmap obligation; approvals
say('--- (D) inventory obligation; approval binding')
INV = LANG / 'apps/inventory.prm'
INVSPEC = LANG / 'proofs/examples/inventory-reserve.json'
inv_out = WORK / 'inventory-obligation.lean'
pi = contract('prove', INV, LANG / 'apps', INVSPEC, '--lean', str(LEAN), '--output', str(inv_out))
EXPECTED_INV = '98c6c71cf67dff98f2b4fda501c520c965b7fad6ec930e76a0b49e9e4365e331'
check('D inventory-reserve: proved, 35 cases, proof_sha256 = 98c6c71c…e331 = sha256(--output)', pi['status'] == 'proved' and pi['body']['cases'] == 35 and pi['body']['proof_sha256'] == EXPECTED_INV == sha(inv_out.read_bytes()), (pi['status'], pi['code'], (pi['body'] or {}).get('proof_sha256')))
shutil.copyfile(inv_out, LANE / 'results' / f'inventory-obligation-{LABEL}.lean')
committed = LANG / 'reports/proofs_r2/inventory-obligation.lean'
if committed.is_file():
    d = [l for l in difflib.unified_diff(committed.read_text().splitlines(), inv_out.read_text().splitlines(), lineterm='', n=0) if l.startswith(('+', '-')) and not l.startswith(('+++', '---'))]
    check('D diff against the committed proofs_r2 obligation is exactly the option line', d == ['+set_option linter.unusedVariables false'], d[:5])
ai = contract('approve', INV, LANG / 'apps', INVSPEC, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-v1')
check('D approve inventory-v1', ai['status'] == 'approved', (ai['code'], (ai['message'] or '')[:120]))
for stock, amount, want, covered in ((5, 2, OK(3), True), (3, 2, OK(1), False), (2, 0, ERR('quantity must be positive'), True), (1, 2, ERR('insufficient stock'), True), (0, MAX, ERR('insufficient stock'), True), (MAX, 1, OK(MAX - 1), True)):
    c = contract('check', INV, LANG / 'apps', INVSPEC, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-v1', '--inputs', json.dumps({'stock': stock, 'amount': amount}))
    check(f'D check inventory stock={stock} amount={amount} -> {want["tag"]} {want["values"][0]} covered={covered}', c['status'] == 'contract_checked' and c['body']['value'] == want and c['body']['proof_applies_to_input'] is covered, (c['status'], c['code'], (c['body'] or {}).get('value')))
c = contract('check', INV, LANG / 'apps', INVSPEC, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-v1', '--inputs', json.dumps({'stock': -3, 'amount': 1}))
check('D boundary: stock=-3 violates the input refinement -> E_REFINEMENT', c['exit'] == 1 and c['code'] == 'E_REFINEMENT', (c['code'], c['message']))
c = contract('check', INV, LANG / 'apps', INVSPEC, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-v1', '--inputs', json.dumps({'stock': 1}))
check('D boundary: a missing input -> schema diagnostic, no traceback', c['exit'] == 1 and c['code'] is not None and not c['traceback'], (c['code'], c['message']))
c = contract('check', INV, LANG / 'apps', INVSPEC, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-v1', '--inputs', json.dumps({'stock': 'five', 'amount': 1}))
check('D boundary: a mistyped input -> diagnostic, no traceback', c['exit'] == 1 and c['code'] is not None and not c['traceback'], (c['code'], c['message']))
c = contract('check', INV, LANG / 'apps', INVSPEC, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'inventory-v1', '--inputs', '{"stock": 1, "amount": 1e400}')
check('D boundary: a non-finite JSON number -> diagnostic, no traceback', c['exit'] == 1 and c['code'] is not None and not c['traceback'], (c['code'], c['message']))
# an output refinement that the implementation violates on a covered point: build a spec whose output says ok >= 1 but reserve 2/2 -> Ok 0
viol = spec_file('inventory-output-violated', 'reserve_stock', {'stock': {'min': 0}, 'amount': {}}, {'ok': {'op': 'sub', 'args': [I('stock'), I('amount')]}}, {'stock': [2], 'amount': [2]}, {'ok': {'min': 1}}, where=WORK)
pv = contract('prove', INV, LANG / 'apps', viol, '--lean', str(LEAN))
check('D boundary: an output refinement the true result violates on a domain point is refused (E_CONTRACT_PROOF or E_REFINEMENT), no approval possible', pv['exit'] == 1 and pv['code'] in {'E_CONTRACT_PROOF', 'E_REFINEMENT'}, (pv['code'], (pv['message'] or '')[:100]))

# approval binding on my program: wrong implementation after approval
sp_ok = root / 'three_unused_params_const.json'
edited_root = WORK / 'edited'
shutil.copytree(root, edited_root)
(edited_root / 'r2.prm').write_text(PROGRAM.replace('return 42;', 'return 43;'))
(edited_root / 'authority_link').symlink_to(authority)  # not used; keeps the authority outside the edited root
c = contract('check', edited_root / 'r2.prm', edited_root, edited_root / 'three_unused_params_const.json', '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'ok-three_unused_params_const')
check('D wrong implementation (42 -> 43) under the approval -> E_CONTRACT_APPROVAL program_hash mismatch (before any proof or evaluation)', c['exit'] == 1 and c['code'] == 'E_CONTRACT_APPROVAL' and 'program_hash' in (c['message'] or ''), (c['code'], c['message']))
(edited_root / 'util.prm').write_text('module util;\nfn twice(p: I64) -> I64 { return p * 3; }\n')
(edited_root / 'r2.prm').write_text(PROGRAM)
c = contract('check', edited_root / 'r2.prm', edited_root, edited_root / 'unused_let_holding_imported_call.json', '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'ok-unused_let_holding_imported_call')
check('D an imported module edited (entry file identical) -> E_CONTRACT_APPROVAL program_hash mismatch (closure, not file hash)', c['exit'] == 1 and c['code'] == 'E_CONTRACT_APPROVAL' and 'program_hash' in (c['message'] or ''), (c['code'], c['message']))
# changed contract: domain value edited, expected edited, whitespace-only edit
for label, mutate in (('a domain value', lambda s: s.replace('[0, 1]', '[0, 2]')), ('the expected constant', lambda s: s.replace('"expected": 42', '"expected": 41')), ('whitespace only', lambda s: s.replace('{"schema"', '{ "schema"'))):
    mutated = WORK / f'spec-mut-{label.replace(" ", "_")}.json'
    mutated.write_text(mutate(sp_ok.read_text()))
    assert mutated.read_text() != sp_ok.read_text()
    c = contract('check', SRC, root, mutated, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'ok-three_unused_params_const')
    check(f'D contract edited ({label}) -> E_CONTRACT_APPROVAL spec_hash mismatch', c['exit'] == 1 and c['code'] == 'E_CONTRACT_APPROVAL' and 'spec_hash' in (c['message'] or ''), (c['code'], c['message']))
# an edited (still true) spec cannot self-approve under the approved name
mut = WORK / 'spec-mut-a_domain_value.json'
a2 = contract('approve', SRC, root, mut, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'ok-three_unused_params_const')
orig = (authority / 'ok-three_unused_params_const.json').read_bytes()
check('D re-approve under the same name after a spec edit -> refused (O_EXCL), approval bytes unchanged', a2['exit'] == 1 and a2['code'] in {'E_HOST_IO', 'E_CONTRACT_AUTHORITY'} and (authority / 'ok-three_unused_params_const.json').read_bytes() == orig, (a2['code'], (a2['message'] or '')[:100]))
# wrong source hash: another program with the same function name and spec
other_root = WORK / 'other'
other_root.mkdir()
(other_root / 'r2.prm').write_text('module r2;\nfn all_unused(a: I64, b: I64, c: I64) -> I64 { return 42; }\nfn main(x: I64) -> I64 { return x; }\n')
shutil.copyfile(sp_ok, other_root / 'spec.json')
c = contract('check', other_root / 'r2.prm', other_root, other_root / 'spec.json', '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'ok-three_unused_params_const')
check('D another program (same function text, same spec bytes) under the approval -> E_CONTRACT_APPROVAL program_hash', c['exit'] == 1 and c['code'] == 'E_CONTRACT_APPROVAL' and 'program_hash' in (c['message'] or ''), (c['code'], c['message']))
# forged approvals
env_path = authority / 'ok-three_unused_params_const.json'
envelope = json.loads(orig)
forged = authority / 'forged-1.json'
payload = json.loads(json.dumps(envelope['payload']))
payload['proof']['proof_sha256'] = 'ab' * 32
forged.write_text(json.dumps({'payload': payload, 'signature': envelope['signature']}))
c = contract('check', SRC, root, sp_ok, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'forged-1')
check('D payload edited, old signature kept -> Approval signature mismatch', c['exit'] == 1 and c['code'] == 'E_CONTRACT_APPROVAL' and 'signature' in (c['message'] or ''), (c['code'], c['message']))
forged2 = authority / 'forged-2.json'
forged2.write_text(json.dumps({'payload': envelope['payload'], 'signature': '0' * 64}))
c = contract('check', SRC, root, sp_ok, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'forged-2')
check('D zero signature -> Approval signature mismatch', c['exit'] == 1 and c['code'] == 'E_CONTRACT_APPROVAL' and 'signature' in (c['message'] or ''), (c['code'], c['message']))
# an approval from ANOTHER authority (different key) copied in
authority2 = WORK / 'authority2'
cli('contract', 'init-authority', '--authority-dir', str(authority2), '--json')
a3 = contract('approve', SRC, root, sp_ok, '--lean', str(LEAN), '--authority-dir', str(authority2), '--approval-name', 'cross')
shutil.copyfile(authority2 / 'cross.json', authority / 'cross.json')
c = contract('check', SRC, root, sp_ok, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'cross')
check('D an approval signed by a different authority, copied in -> signature mismatch', a3['status'] == 'approved' and c['exit'] == 1 and c['code'] == 'E_CONTRACT_APPROVAL' and 'signature' in (c['message'] or ''), (a3['status'], c['code'], c['message']))
# path-shaped approval names
for bad_name in ('../escape', 'a/b', 'name.json', '', 'x' * 65, 'ünï'):
    a = contract('approve', SRC, root, sp_ok, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', bad_name)
    check(f'D approval name {bad_name!r} -> E_CONTRACT_AUTHORITY, nothing written outside the authority', a['exit'] == 1 and a['code'] == 'E_CONTRACT_AUTHORITY' and not (WORK / 'escape.json').exists() and not (authority / 'a').exists(), (a['code'], (a['message'] or '')[:80]))
# authority dir inside the implementation root
inner = root / 'authority-inside'
ia = cli('contract', 'init-authority', '--authority-dir', str(inner), '--json')
a = contract('approve', SRC, root, sp_ok, '--lean', str(LEAN), '--authority-dir', str(inner), '--approval-name', 'inside') if ia['exit'] == 0 else ia
observe('D init-authority inside the source root, then approve from it', (ia['status'], ia['code'], a['status'], a['code'], (a['message'] or '')[:100]))
check('D an authority inside the implementation root cannot approve (host authority stays outside implementation edits)', a['exit'] == 1 and a['code'] in {'E_CONTRACT_AUTHORITY', 'E_CONTRACT_SCOPE'}, (ia['code'], a['code']))
# signing key with open permissions / symlinked approval
sym = authority / 'sym.json'
sym.symlink_to('ok-three_unused_params_const.json')
c = contract('check', SRC, root, sp_ok, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'sym')
check('D a symlinked approval file -> E_CONTRACT_AUTHORITY', c['exit'] == 1 and c['code'] == 'E_CONTRACT_AUTHORITY', (c['code'], c['message']))
# no --lean on a proof-bearing check/approve
c = contract('check', SRC, root, sp_ok, '--authority-dir', str(authority), '--approval-name', 'ok-three_unused_params_const', '--inputs', json.dumps({'a': 0, 'b': MIN, 'c': MAX}))
check('D proof-bearing check without --lean -> E_PROOF_TOOL (no silent skip of the proof)', c['exit'] == 1 and c['code'] == 'E_PROOF_TOOL', (c['code'], c['message']))
fake_lean = WORK / 'fake-lean.sh'
fake_lean.write_text('#!/bin/sh\necho "Lean (version 4.34.0, commit 0000000, Release)"\n')
fake_lean.chmod(0o755)
c = contract('prove', SRC, root, sp_ok, '--lean', str(fake_lean))
check('D a Lean reporting another version -> E_PROOF_TOOL', c['exit'] == 1 and c['code'] == 'E_PROOF_TOOL', (c['code'], c['message']))
lying_lean = WORK / 'lying-lean.sh'
lying_lean.write_text('#!/bin/sh\nif [ "$1" = "--version" ]; then echo "Lean (version 4.35.0, commit eb6cafb7, Release)"; exit 0; fi\n'
                      'for i in 1 2 3 4; do echo "\'PrimordialContract.obligation_$i\' depends on axioms: [propext]"; done\nexit 0\n')
lying_lean.chmod(0o755)
c = contract('prove', SRC, root, root / 'three_unused_params_wrong_const.json', '--lean', str(lying_lean))
observe('D a Lean impostor that prints 4 axiom lines (count mismatch) for a 1-case FALSE obligation', (c['status'], c['code']))
lying1 = WORK / 'lying-lean-1.sh'
lying1.write_text('#!/bin/sh\nif [ "$1" = "--version" ]; then echo "Lean (version 4.35.0, commit eb6cafb7, Release)"; exit 0; fi\n'
                  'echo "\'PrimordialContract.obligation_1\' depends on axioms: [propext]"\nexit 0\n')
lying1.chmod(0o755)
c = contract('prove', SRC, root, root / 'three_unused_params_wrong_const.json', '--lean', str(lying1))
observe('D a Lean impostor printing exactly one admitted axiom line for a 1-case FALSE obligation: the host-chosen --lean is trusted (its sha256 is recorded)', (c['status'], c['code'], (c['body'] or {}).get('lean_sha256', '')[:16], (c['body'] or {}).get('lean_sha256') == sha(lying1.read_bytes())))

# ------------------------------------------------------------------ (E) interruption and a race while Lean runs
say('--- (E) interruption, race')
big = spec_file('big', 'let_of_unused_param', {'x': {}, 'y': {}}, I('x'), {'x': list(range(16)), 'y': list(range(8))})


def start_approve(name):
    return subprocess.Popen([PY, '-m', 'primordial', 'contract', 'approve', str(SRC), '--root', str(root), '--spec', str(big), '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', name, '--json'], cwd=str(WORK), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def lean_child_running(pid):
    ps = subprocess.run(['ps', '-axo', 'pid,ppid,command'], capture_output=True, text=True).stdout
    return any(f' {pid} ' in line and 'Obligation.lean' in line for line in ps.splitlines()[1:])


def temp_dirs():
    return sorted(p.name for p in TMP.iterdir() if p.name.startswith('primordial-proof-'))


for sig, label in ((signal.SIGINT, 'SIGINT'), (signal.SIGKILL, 'SIGKILL')):
    before_dirs = temp_dirs()
    proc = start_approve('interrupted-' + label)
    deadline = time.monotonic() + 60
    seen = False
    while time.monotonic() < deadline:
        if lean_child_running(proc.pid):
            seen = True
            break
        if proc.poll() is not None:
            break
        time.sleep(0.05)
    proc.send_signal(sig)
    out, err = proc.communicate(timeout=60)
    time.sleep(0.5)
    after_dirs = temp_dirs()
    leftover = sorted(set(after_dirs) - set(before_dirs))
    observe(f'E {label} during Lean: exit, approval file, leftover primordial-proof-* dirs in TMPDIR, stderr tail', (proc.returncode, (authority / f'interrupted-{label}.json').exists(), leftover, err.strip()[-120:]))
    if sig == signal.SIGINT:
        check('E SIGINT while Lean runs: exit nonzero, no approval, no temp dir left', seen and proc.returncode != 0 and not (authority / 'interrupted-SIGINT.json').exists() and not leftover, (seen, proc.returncode, leftover))
    else:
        check('E SIGKILL while Lean runs: no approval file (earlier O2: a temp dir may remain; recorded)', seen and not (authority / 'interrupted-SIGKILL.json').exists(), (seen, proc.returncode, leftover))
        results['observations']['E O2 leftover after SIGKILL'] = leftover
procs = [start_approve('raced') for _ in range(3)]
outs = [p.communicate(timeout=300) for p in procs]
statuses = []
for p, (o, e) in zip(procs, outs):
    try:
        b = json.loads(o)
    except ValueError:
        b = {}
    statuses.append((p.returncode, b.get('status'), (b.get('diagnostic') or {}).get('code')))
check('E 3 racing approves on one name: exactly one approved, the others refused, no traceback', sum(1 for s in statuses if s[1] == 'approved') == 1 and all(s[1] == 'approved' or s[2] in {'E_HOST_IO', 'E_CONTRACT_AUTHORITY'} for s in statuses) and not any('Traceback' in e for _, e in outs), statuses)
c = contract('check', SRC, root, big, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'raced', '--inputs', json.dumps({'x': 11, 'y': 7}))
check('E the surviving approval checks: x=11,y=7 -> 11 covered', c['status'] == 'contract_checked' and c['body']['value'] == 11 and c['body']['proof_applies_to_input'] is True, (c['status'], c['code']))

# ------------------------------------------------------------------ (F) symlink loops at the contract CLI's path sites
say('--- (F) symlink loops')
L = loop(WORK / 'loop')
LD = loop(WORK / 'loopdir')
cases = [
    ('approve: source is a loop', ('approve', L, root, sp_ok, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'f1'), {'E_HOST_IO'}),
    ('approve: root is a loop', ('approve', SRC, L, sp_ok, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'f2'), {'E_HOST_IO'}),
    ('approve: spec is a loop', ('approve', SRC, root, L, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'f3'), {'E_HOST_IO'}),
    ('approve: authority-dir is a loop', ('approve', SRC, root, sp_ok, '--lean', str(LEAN), '--authority-dir', str(L), '--approval-name', 'f4'), {'E_HOST_IO', 'E_CONTRACT_AUTHORITY'}),
    ('approve: lean is a loop', ('approve', SRC, root, sp_ok, '--lean', str(L), '--authority-dir', str(authority), '--approval-name', 'f5'), {'E_HOST_IO', 'E_PROOF_TOOL'}),
    ('prove: lean is a loop', ('prove', SRC, root, sp_ok, '--lean', str(L)), {'E_HOST_IO', 'E_PROOF_TOOL'}),
    ('prove: source inside a loop directory', ('prove', LD / 'r2.prm', LD, sp_ok, '--lean', str(LEAN)), {'E_HOST_IO'}),
    ('prove: spec inside a loop directory', ('prove', SRC, root, LD / 'spec.json', '--lean', str(LEAN)), {'E_HOST_IO'}),
    ('prove: --output is a loop', ('prove', SRC, root, sp_ok, '--lean', str(LEAN), '--output', str(L)), {'E_HOST_IO'}),
    ('prove: --output inside a loop directory', ('prove', SRC, root, sp_ok, '--lean', str(LEAN), '--output', str(LD / 'o.lean')), {'E_HOST_IO'}),
    ('check: source is a loop', ('check', L, root, sp_ok, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'ok-three_unused_params_const'), {'E_HOST_IO'}),
    ('check: authority-dir is a loop', ('check', SRC, root, sp_ok, '--lean', str(LEAN), '--authority-dir', str(L), '--approval-name', 'ok-three_unused_params_const'), {'E_HOST_IO', 'E_CONTRACT_AUTHORITY'}),
    ('check: lean is a loop', ('check', SRC, root, sp_ok, '--lean', str(L), '--authority-dir', str(authority), '--approval-name', 'ok-three_unused_params_const'), {'E_HOST_IO', 'E_PROOF_TOOL'}),
]
for label, (action, source, rt, spec, *extra), codes in cases:
    r = contract(action, source, rt, spec, *extra)
    check(f'F {label} -> {"/".join(sorted(codes))}, no traceback', r['exit'] == 1 and r['code'] in codes and not r['traceback'], (r['code'], (r['message'] or '')[:80]))
check('F no approval written by the loop cases', not any((authority / f'f{i}.json').exists() for i in range(1, 6)) and L.is_symlink() and not L.exists(), '')
imp_root = WORK / 'imp'
shutil.copytree(root, imp_root)
(imp_root / 'util.prm').unlink()
loop(imp_root / 'util.prm')
r = contract('prove', imp_root / 'r2.prm', imp_root, imp_root / 'three_unused_params_const.json', '--lean', str(LEAN))
check('F imported module is a loop -> E_IMPORT/E_HOST_IO, no traceback', r['exit'] == 1 and r['code'] in {'E_IMPORT', 'E_HOST_IO'} and not r['traceback'], (r['code'], (r['message'] or '')[:80]))
auth_loop = WORK / 'authority-keyloop'
cli('contract', 'init-authority', '--authority-dir', str(auth_loop), '--json')
(auth_loop / 'signing.key').unlink()
loop(auth_loop / 'signing.key')
r = contract('approve', SRC, root, sp_ok, '--lean', str(LEAN), '--authority-dir', str(auth_loop), '--approval-name', 'k')
check('F signing.key is a loop -> E_CONTRACT_AUTHORITY/E_HOST_IO, no approval', r['exit'] == 1 and r['code'] in {'E_CONTRACT_AUTHORITY', 'E_HOST_IO'} and not (auth_loop / 'k.json').exists(), (r['code'], (r['message'] or '')[:80]))
loop(authority / 'aloop.json')
r = contract('check', SRC, root, sp_ok, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'aloop')
check('F approval file is a loop -> E_CONTRACT_AUTHORITY', r['exit'] == 1 and r['code'] == 'E_CONTRACT_AUTHORITY', (r['code'], (r['message'] or '')[:80]))
r = cli('contract', 'init-authority', '--authority-dir', str(L), '--json')
r2 = cli('contract', 'init-authority', '--authority-dir', str(LD / 'auth'), '--json')
check('F init-authority at a loop / inside a loop directory -> E_HOST_IO, nothing created', r['exit'] == 1 and r['code'] == 'E_HOST_IO' and r2['exit'] == 1 and r2['code'] == 'E_HOST_IO' and not L.exists(), (r['code'], r2['code']))
r = contract('check', SRC, root, sp_ok, '--lean', str(LEAN), '--authority-dir', str(authority), '--approval-name', 'ok-three_unused_params_const', '--inputs', json.dumps({'a': 0, 'b': MIN, 'c': MAX}))
check('F control after the loop cases: the real approval still checks', r['status'] == 'contract_checked' and r['body']['value'] == 42, (r['status'], r['code']))

results['summary'] = {'checks': len(results['checks']), 'failed': [c['name'] for c in results['checks'] if not c['ok']]}
say(f"SUMMARY {results['summary']}")
(LANE / 'results' / f'{LABEL}.json').write_text(json.dumps(results, indent=1, ensure_ascii=False).replace(HOME, '~'))
(LANE / 'logs' / f'{LABEL}.log').write_text('\n'.join(log).replace(HOME, '~') + '\n')
