import os; HOME = os.path.expanduser('~')  # home path kept out of the repository
"""Does the finite-proof translator refuse TRUE obligations when a generated binder is unused?
Generate the Lean source through contracts.prepare/proof_source, run the pinned Lean with and
without -DwarningAsError=true, and run the real CLI `prove`. Cases: constant expected term,
entry function with an unused parameter, callee with an unused parameter, unused let binding."""
import json, os, subprocess, sys
from pathlib import Path
LEAN = '/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean'
LANG = Path(HOME + '/Documents/primordial/language'); OUT = LANG / 'validation/proofs_revalidation_r1'
sys.path.insert(0, str(LANG)); from primordial import contracts
PY = HOME + '/.local/bin/python3.11'
S = Path('/private/tmp/proofs_revalidation_r1/unused'); S.mkdir(parents=True, exist_ok=True); ROOT = S / 'root'; ROOT.mkdir(exist_ok=True)
(ROOT / 'u.prm').write_text('''module u;
fn lazy(x: I64) -> Bool { return false && x + 1 == 0; }
fn ignore(a: I64, b: I64) -> I64 { return a; }
fn k(a: I64, b: I64) -> I64 { return a; }
fn via_k(x: I64) -> I64 { return k(x, 1); }
fn unused_let(x: I64) -> I64 { let dead = x * 2; return x; }
fn const_fn(x: I64) -> I64 { return 5; }
fn fine(x: I64) -> I64 { return x + 1; }
''')
cases = {
 'constant_expected_term': {"schema": "primordial-contract-1", "entry": "fine", "inputs": {"x": {}}, "output": {}, "expected": 2, "proof": {"kind": "finite", "domains": {"x": [1]}}},
 'lazy_and_constant_false': {"schema": "primordial-contract-1", "entry": "lazy", "inputs": {"x": {}}, "output": {}, "expected": False, "proof": {"kind": "finite", "domains": {"x": [9223372036854775807, 0]}}},
 'lazy_with_x_referenced_in_expected': {"schema": "primordial-contract-1", "entry": "lazy", "inputs": {"x": {}}, "output": {}, "expected": {"op": "ne", "args": [{"input": "x"}, {"op": "add", "args": [{"input": "x"}, 0]}]}, "proof": {"kind": "finite", "domains": {"x": [0, 5]}}},
 'entry_unused_parameter': {"schema": "primordial-contract-1", "entry": "ignore", "inputs": {"a": {}, "b": {}}, "output": {}, "expected": {"input": "a"}, "proof": {"kind": "finite", "domains": {"a": [1, 2], "b": [0]}}},
 'callee_unused_parameter': {"schema": "primordial-contract-1", "entry": "via_k", "inputs": {"x": {}}, "output": {}, "expected": {"input": "x"}, "proof": {"kind": "finite", "domains": {"x": [1, 2]}}},
 'unused_let_binding': {"schema": "primordial-contract-1", "entry": "unused_let", "inputs": {"x": {}}, "output": {}, "expected": {"input": "x"}, "proof": {"kind": "finite", "domains": {"x": [1, 2]}}},
 'constant_function_body': {"schema": "primordial-contract-1", "entry": "const_fn", "inputs": {"x": {}}, "output": {}, "expected": 5, "proof": {"kind": "finite", "domains": {"x": [1]}}},
 'control_all_used': {"schema": "primordial-contract-1", "entry": "fine", "inputs": {"x": {}}, "output": {}, "expected": {"op": "add", "args": [{"input": "x"}, 1]}, "proof": {"kind": "finite", "domains": {"x": [1, 2]}}},
}
res = {}
env = {k: v for k, v in os.environ.items() if k not in {'LEAN_PATH', 'LEAN_SRC_PATH', 'PYTHONPATH'}}; env['PYTHONPATH'] = str(LANG)
for name, sp in cases.items():
    spath = S / (name + '.json'); spath.write_text(json.dumps(sp))
    program, fn, fname, spec, _, _ = contracts.prepare(ROOT / 'u.prm', ROOT, spath)
    text, count = contracts.proof_source(program, fn, fname, spec)
    d = S / name; d.mkdir(exist_ok=True); (d / 'Obligation.lean').write_text(text)
    strict = subprocess.run([LEAN, '-DwarningAsError=true', 'Obligation.lean'], cwd=d, env=env, capture_output=True, text=True, timeout=120)
    lenient = subprocess.run([LEAN, 'Obligation.lean'], cwd=d, env=env, capture_output=True, text=True, timeout=120)
    cli = subprocess.run([PY, '-m', 'primordial', 'contract', 'prove', str(ROOT / 'u.prm'), '--root', str(ROOT), '--spec', str(spath), '--lean', LEAN, '--json'], cwd=S, env=env, capture_output=True, text=True, timeout=180)
    try: cj = json.loads(cli.stdout); code = (cj.get('diagnostic') or {}).get('code') or cj.get('status')
    except Exception: code = 'exit%d' % cli.returncode
    lenient_out = lenient.stdout + lenient.stderr
    proved_lenient = lenient.returncode == 0 and lenient_out.count('depends on axioms') + lenient_out.count('does not depend on any axioms') == count
    res[name] = {'cases': count, 'cli_prove': code, 'strict_exit': strict.returncode, 'strict_first_line': (strict.stdout + strict.stderr).strip().splitlines()[0][:220] if (strict.stdout + strict.stderr).strip() else '',
                 'lenient_exit': lenient.returncode, 'lenient_all_obligations_proved': proved_lenient, 'lenient_warnings': [l[:200] for l in lenient_out.splitlines() if 'warning' in l][:3],
                 'generated_defs': [l[:160] for l in text.splitlines() if l.startswith('def ')]}
    print('%-36s cli=%-18s strict_exit=%d lenient_exit=%d lenient_proved=%s' % (name, code, strict.returncode, lenient.returncode, proved_lenient))
    print('      ', res[name]['strict_first_line'][:200])
    for l in res[name]['generated_defs']: print('       ', l)
json.dump(res, open(OUT / 'translator-unused-variable.json', 'w'), indent=1)
