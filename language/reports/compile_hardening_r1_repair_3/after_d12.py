"""D12 after the fix (same probe as repro_d12.py, new output directory): unannotated `let v = [[[...]]]` at 128 and 129 levels through
check and run on both interpreters, and compile (native checker) on the shared cache."""
import json, os, subprocess, sys
from pathlib import Path
HOME = Path.home()
PY311, PY315 = str(HOME / '.local/bin/python3.11'), str(HOME / 'Documents/primordial/.venv/bin/python')
ENV = {**os.environ, 'PYTHONPATH': str(HOME / 'Documents/primordial/language'),
       'PRIMORDIAL_CARGO_TARGET_DIR': '/private/tmp/primordial-native-readiness/target'}
WD = Path('/private/tmp/compile_hardening_r1_repair_3/d12_after'); WD.mkdir(exist_ok=True)

def program(n):
    return ('module main;\nfn g<T>(x:T)->T{return x;}\nfn h(x:I64)->I64{return x;}\n'
            'task main()->I64 effects[]{let v = ' + '[' * n + '1' + ']' * n + ';return 1;}\n')

def run(cmd):
    p = subprocess.run(cmd, env=ENV, capture_output=True, text=True, timeout=600)
    try: d = json.loads(p.stdout)
    except ValueError: d = {'raw': p.stdout[-200:]}
    diag = d.get('diagnostic')
    return {'exit': p.returncode, 'status': d.get('status'), 'code': diag and diag.get('code'),
            'message': diag and diag.get('message'), 'value': d.get('value'), 'stderr_empty': p.stderr == ''}

out = {}
for n in (128, 129):
    src = WD / f'inferred-{n}.prm'; src.write_text(program(n))
    r = {}
    for label, py in (('py311', PY311), ('py315', PY315)):
        r['check_' + label] = run([py, '-m', 'primordial', 'check', str(src), '--json'])
        r['run_' + label] = run([py, '-m', 'primordial', 'run', str(src), '--json'])
    binary = WD / f'inferred-{n}'
    r['compile_py311'] = run([PY311, '-m', 'primordial', 'compile', str(src), '--output', str(binary), '--no-notices', '--json'])
    r['binary_written'] = binary.exists()
    out[n] = r
    print(n, json.dumps(r, indent=1), flush=True)
(WD / 'after_d12_results.json').write_text(json.dumps(out, indent=1))
