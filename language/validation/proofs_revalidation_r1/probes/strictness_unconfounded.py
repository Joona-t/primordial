import os; HOME = os.path.expanduser('~')  # home path kept out of the repository
"""Strictness/laziness of the ContractModel under the REAL kernel, with every generated binder used
so the unusedVariables linter stays silent and the verdict is decide's, not the linter's."""
import json, os, subprocess, sys
from pathlib import Path
LEAN = '/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean'
LANG = Path(HOME + '/Documents/primordial/language'); OUT = LANG / 'validation/proofs_revalidation_r1'
PY = HOME + '/.local/bin/python3.11'
S = Path('/private/tmp/proofs_revalidation_r1/strict'); S.mkdir(parents=True, exist_ok=True); ROOT = S / 'root'; ROOT.mkdir(exist_ok=True)
(ROOT / 's.prm').write_text('''module s;
fn eager(x: I64) -> Bool { return true && x + 1 == 0; }
fn lazy(x: I64) -> Bool { return false && x + 1 == 0; }
fn lazy_or(x: I64) -> Bool { return true || x + 1 == 0; }
fn k2(a: I64, b: I64) -> I64 { return if a == a { return a; } else { return b; }; }
fn arg_strict(x: I64) -> I64 { return k2(x, x + 1); }
fn let_strict(x: I64) -> I64 { let dead = x + 1; return if dead == dead { return x; } else { return dead; }; }
fn branch_lazy(x: I64) -> I64 { return if x == x { return x; } else { return x + 1; }; }
''')
MAX = 9223372036854775807
X_NE_X = {"op": "ne", "args": [{"input": "x"}, {"input": "x"}]}   # Bool false, references x
X = {"input": "x"}
cases = [
 ('lazy && at MAX: rhs overflow unreached -> proved', 'lazy', X_NE_X, [MAX, 0], 'proved'),
 ('lazy || at MAX: rhs overflow unreached -> proved', 'lazy_or', {"op": "eq", "args": [X, X]}, [MAX, 0], 'proved'),
 ('eager && at MAX: rhs overflow faults -> decide rejects', 'eager', X_NE_X, [MAX], 'E_CONTRACT_PROOF'),
 ('eager && at 0: (0+1==0) false -> proved', 'eager', X_NE_X, [0], 'proved'),
 ('argument strictness at MAX: unused-at-runtime arg x+1 faults -> decide rejects', 'arg_strict', X, [MAX], 'E_CONTRACT_PROOF'),
 ('argument strictness at 1: proved', 'arg_strict', X, [1, 2], 'proved'),
 ('let strictness at MAX: dead binding faults -> decide rejects', 'let_strict', X, [MAX], 'E_CONTRACT_PROOF'),
 ('let strictness at 1: proved', 'let_strict', X, [1], 'proved'),
 ('branch laziness at MAX: untaken arm overflow unreached -> proved', 'branch_lazy', X, [MAX, 0], 'proved'),
]
env = {k: v for k, v in os.environ.items() if k != 'PYTHONPATH'}; env['PYTHONPATH'] = str(LANG)
res = []
for label, entry, expected, dom, want in cases:
    sp = S / (entry + '_' + str(len(res)) + '.json'); sp.write_text(json.dumps({"schema": "primordial-contract-1", "entry": entry, "inputs": {"x": {}}, "output": {}, "expected": expected, "proof": {"kind": "finite", "domains": {"x": dom}}}))
    r = subprocess.run([PY, '-m', 'primordial', 'contract', 'prove', str(ROOT / 's.prm'), '--root', str(ROOT), '--spec', str(sp), '--lean', LEAN, '--json'], cwd=S, env=env, capture_output=True, text=True, timeout=180)
    try: j = json.loads(r.stdout); code = (j.get('diagnostic') or {}).get('code') or j.get('status'); msg = (j.get('diagnostic') or {}).get('message', '')
    except Exception: code, msg = 'exit%d' % r.returncode, r.stderr[-300:]
    kind = 'LINTER' if 'not explicitly referenced' in msg else ('decide-false' if 'decide' in msg else ('' if code == 'proved' else 'other'))
    ok = code == want and kind != 'LINTER'
    res.append({'label': label, 'entry': entry, 'domain': dom, 'observed': code, 'kind': kind, 'expected': want, 'as_expected': ok, 'message': msg[:400]})
    print('%-78s observed=%-17s %-12s %s' % (label, code, kind, 'OK' if ok else 'MISMATCH'))
    # evaluator side at the same points
    ev = subprocess.run([PY, '-c', 'import sys,json; sys.path.insert(0,%r)\nfrom primordial.general import load, evaluate\nfrom primordial.frontend import Diagnostic\np=load(%r)\nfor x in %r:\n  try: print(x, "->", evaluate(p, entry=%r, inputs={"x": x}))\n  except Diagnostic as d: print(x, "->", d.code)' % (str(LANG), str(ROOT / 's.prm'), dom, entry)], capture_output=True, text=True, env=env, timeout=60)
    res[-1]['evaluator'] = ev.stdout.strip().replace('\n', '; ') or ev.stderr[-200:]; print('      evaluator:', res[-1]['evaluator'])
json.dump(res, open(OUT / 'strictness-unconfounded.json', 'w'), indent=1)
print('mismatches:', [r['label'] for r in res if not r['as_expected']])
