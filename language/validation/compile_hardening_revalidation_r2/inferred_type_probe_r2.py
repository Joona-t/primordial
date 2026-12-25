"""Inferred (unannotated) type nesting: `let v = [[[...]]]` at depths 127..130 and 254 through check, run (both
interpreters) and compile (native checker). The frontend's MAX_TYPE_NESTING guards annotations; does an inferred type
deeper than 128 reach the native checker, and what does each engine say?"""
import json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, '/private/tmp/compile_hardening_scrutiny_r1/revalidation_r2')
from nesting_probe_r2 import program, ENV, PY311, PY315
WD = Path('/private/tmp/compile_hardening_scrutiny_r1/revalidation_r2/inferred'); WD.mkdir(exist_ok=True)
def run(cmd):
    p = subprocess.run(cmd, env=ENV, capture_output=True, text=True, timeout=600)
    try: d = json.loads(p.stdout)
    except ValueError: d = {'raw': p.stdout[-200:], 'stderr': p.stderr[-300:]}
    diag = d.get('diagnostic')
    return {'exit': p.returncode, 'status': d.get('status'), 'code': diag and diag.get('code'), 'message': diag and diag.get('message'), 'value': d.get('value'), 'stderr_empty': p.stderr == ''}
out = {}
for n in (127, 128, 129, 130, 254):
    src = WD / f'list_nested-{n}.prm'; src.write_text(program('list_nested', n))
    r = {}
    for label, py in (('py311', PY311), ('py315', PY315)):
        r['check_' + label] = run([py, '-m', 'primordial', 'check', str(src), '--json'])
        r['run_' + label] = run([py, '-m', 'primordial', 'run', str(src), '--json'])
    binary = WD / f'list_nested-{n}'
    for p in (binary, WD / f'{binary.name}.notices'): subprocess.run(['rm', '-rf', str(p)])
    r['compile_py311'] = run([PY311, '-m', 'primordial', 'compile', str(src), '--output', str(binary), '--json'])
    if binary.exists():
        nat = subprocess.run([str(binary), '--json'], capture_output=True, text=True, timeout=60, env={'PATH': '/nonexistent'})
        try: r['native_run'] = json.loads(nat.stdout)
        except ValueError: r['native_run'] = {'exit': nat.returncode, 'stderr': nat.stderr[-200:]}
    out[n] = r
    print(n, json.dumps(r)[:900], flush=True)
# an annotated version at 129 for contrast (the frontend's own bound)
src = WD / 'annotated-129.prm'; src.write_text('module main;\ntask main()->I64 effects[]{let v:' + 'List<' * 129 + 'I64' + '>' * 129 + ' = ' + '[' * 129 + ']' * 129 + ';return 1;}\n')
out['annotated_129_check_py311'] = run([PY311, '-m', 'primordial', 'check', str(src), '--json'])
print('annotated 129 check:', out['annotated_129_check_py311'])
Path('/private/tmp/compile_hardening_scrutiny_r1/revalidation_r2/nesting/inferred_type_results_r2.json').write_text(json.dumps(out, indent=1))
