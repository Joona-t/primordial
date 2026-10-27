import os; HOME = os.path.expanduser('~')  # home path kept out of the repository
"""Which implementation files does an approval bind? Copy the package to scratch, approve
with the pristine copy, then check with copies that carry a one-comment edit in one file.
Also: regenerate the inventory obligation source (no Lean needed) and compare its hash to
the receipt's recorded proof_sha256; attempt Lean-source injection through spec text."""
import hashlib, json, os, shutil, subprocess, sys
from pathlib import Path
PY = HOME + '/.local/bin/python3.11'
LANG = Path(HOME + '/Documents/primordial/language')
OUT = LANG / 'validation/proofs_revalidation_r1'
S = Path('/private/tmp/proofs_revalidation_r1/scope'); shutil.rmtree(S, ignore_errors=True); S.mkdir(parents=True)
ROOT = S / 'root'; ROOT.mkdir(); AUTH = S / 'auth'
(ROOT / 'p.prm').write_text('module p;\nfn tricky(x: I64) -> I64 { return if x == 7 { return 0; } else { return x; }; }\n')
SPEC = S / 'spec.json'; SPEC.write_text(json.dumps({"schema": "primordial-contract-1", "entry": "tricky", "inputs": {"x": {}}, "output": {}, "expected": {"input": "x"}}))
def pkg(name, edit=None):
    d = S / name; shutil.copytree(LANG / 'primordial', d / 'primordial', ignore=shutil.ignore_patterns('__pycache__'))
    if edit:
        f = d / 'primordial' / edit; f.write_text(f.read_text() + '\n# validator comment\n' if f.suffix == '.py' else f.read_text() + '\n-- validator comment\n')
    return d
def run(pkgdir, *args):
    env = {k: v for k, v in os.environ.items() if k != 'PYTHONPATH'}; env['PYTHONPATH'] = str(pkgdir)
    r = subprocess.run([PY, '-m', 'primordial', 'contract', *map(str, args), '--json'], capture_output=True, text=True, env=env, cwd=S)
    try: d = json.loads(r.stdout); return (d.get('diagnostic') or {}).get('code') or d.get('code') or d.get('status')
    except Exception: return 'exit%d:%s' % (r.returncode, r.stderr[-200:])
pristine = pkg('pristine')
print('init', run(pristine, 'init-authority', '--authority-dir', AUTH))
print('approve', run(pristine, 'approve', ROOT / 'p.prm', '--root', ROOT, '--spec', SPEC, '--authority-dir', AUTH, '--approval-name', 'v1'))
results = {}
for edit in ['contracts.py', 'general/model.py', 'general/parser.py', 'general/checker.py', 'general/evaluator.py', 'proof_resources/ContractModel.lean',
             'general/__init__.py', 'frontend.py', 'general_runtime.py', 'contract_cli.py', '__main__.py', 'capabilities.py']:
    d = pkg('edit_' + edit.replace('/', '_'), edit)
    results[edit] = run(d, 'check', ROOT / 'p.prm', '--root', ROOT, '--spec', SPEC, '--authority-dir', AUTH, '--approval-name', 'v1', '--inputs', '{"x": 3}')
    print('%-36s -> %s' % ('edit ' + edit, results[edit]))
# identical copy -> still valid (verifier identity is content based, not path based)
results['pristine copy'] = run(pkg('pristine2'), 'check', ROOT / 'p.prm', '--root', ROOT, '--spec', SPEC, '--authority-dir', AUTH, '--approval-name', 'v1', '--inputs', '{"x": 3}')
print('pristine copy ->', results['pristine copy'])

# regenerate the inventory obligation source without Lean
sys.path.insert(0, str(LANG))
from primordial import contracts
program, fn, name, spec, spec_hash, root = contracts.prepare(LANG / 'apps/inventory.prm', LANG / 'apps', LANG / 'proofs/examples/inventory-reserve.json')
text, count = contracts.proof_source(program, fn, name, spec)
text2, _ = contracts.proof_source(*contracts.prepare(LANG / 'apps/inventory.prm', LANG / 'apps', LANG / 'proofs/examples/inventory-reserve.json')[:4])
gen = {'cases': count, 'proof_sha256': hashlib.sha256(text.encode()).hexdigest(), 'deterministic': text == text2,
       'receipt_proof_sha256': json.load(open(LANG / 'reports/proofs_r2/cli-workflow.json'))[1]['stdout'] and json.loads(json.load(open(LANG / 'reports/proofs_r2/cli-workflow.json'))[1]['stdout'])['proof_sha256'],
       'receipt_file_sha256': hashlib.sha256((LANG / 'reports/proofs_r2/inventory-obligation.lean').read_bytes()).hexdigest(),
       'theorems': text.count('theorem obligation_'), 'print_axioms': text.count('#print axioms'), 'uses_native_decide': 'native_decide' in text, 'uses_sorry': 'sorry' in text,
       'has_function_defs': [l[:80] for l in text.splitlines() if l.startswith('def f')],
       'verifier_hash_now': contracts.verifier_identity(),
       'receipt_verifier_hash': json.loads(json.load(open(LANG / 'reports/proofs_r2/cli-workflow.json'))[2]['stdout']).get('binding', {}).get('verifier_hash') if len(json.load(open(LANG / 'reports/proofs_r2/cli-workflow.json'))) > 2 else None}
gen['matches_receipt'] = gen['proof_sha256'] == gen['receipt_proof_sha256'] == gen['receipt_file_sha256']
(OUT / 'inventory-obligation-regenerated.lean').write_text(text)
print(json.dumps({k: v for k, v in gen.items() if k != 'has_function_defs'}, indent=1)); print(gen['has_function_defs'])

# Lean-source injection attempt through spec text
inj = {"schema": "primordial-contract-1", "entry": "clamp", "inputs": {"x": {}}, "output": {},
       "expected": {"if": {"op": "eq", "args": [{"input": "x"}, 1]}, "then": {"err": "x\nend PrimordialContract\ntheorem obligation_1 : True := trivial\n#print axioms obligation_1\n--"}, "else": {"ok": {"input": "x"}}},
       "proof": {"kind": "finite", "domains": {"x": [1, 2]}}}
(ROOT / 'inj.prm').write_text('module inj;\nfn clamp(x: I64) -> Outcome<I64> { return if x == 1 { return Err<I64>("x"); } else { return Ok<I64>(x); }; }\n')
(S / 'inj.json').write_text(json.dumps(inj))
try:
    pr = contracts.prepare(ROOT / 'inj.prm', ROOT, S / 'inj.json'); itext, icount = contracts.proof_source(*pr[:4])
    injection = {'raw_newline_text_in_source': 'end PrimordialContract\ntheorem' in itext, 'theorem_count': itext.count('theorem obligation_'), 'cases': icount,
                 'err_encoded_via_Char_ofNat': '(Char.ofNat 10)' in itext}
except Exception as e:
    injection = {'error': type(e).__name__ + ': ' + str(e)}
print('injection:', injection)
json.dump({'binding_by_edited_file': results, 'generated_inventory_obligation': gen, 'injection_attempt': injection}, open(OUT / 'verifier-scope.json', 'w'), indent=1)
