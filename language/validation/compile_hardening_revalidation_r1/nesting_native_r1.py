"""At-bound programs through compile (shared target), the native checker (`verify` on --emit-ir) and both engines;
then IR hand-deepened to exactly the native checker's bound and one past it."""
import json, os, subprocess, sys, hashlib
from pathlib import Path
sys.path.insert(0, '/private/tmp/compile_hardening_scrutiny_r1/revalidation_r1')
from nesting_probe_r1 import program, ENV, PY311, PY315, LANG
OUT = Path('/private/tmp/compile_hardening_scrutiny_r1/revalidation_r1/nesting'); OUT.mkdir(exist_ok=True)
WD = Path('/private/tmp/compile_hardening_scrutiny_r1/revalidation_r1/nesting-native'); WD.mkdir(exist_ok=True)
sys.setrecursionlimit(20000)
results = {}
def run(cmd, **kw):
    p = subprocess.run(cmd, env=ENV, capture_output=True, text=True, timeout=900, **kw)
    try: data = json.loads(p.stdout)
    except ValueError: data = {'raw': p.stdout[-400:], 'stderr': p.stderr[-400:]}
    return p.returncode, data
def ir_depth(node):
    stack, deepest = [(node, 1)], 0
    while stack:
        n, d = stack.pop(); deepest = max(deepest, d); stack.extend((c, d + 1) for c in n['children'])
    return deepest
# 1. at-bound programs: check, compile (+emit-ir), verify IR natively, run native and reference on both interpreters
bounds = {'sub_right': 127, 'match': 254, 'if_let': 127, 'index_right': 254, 'mul_paren': 254}
inputs = {'index_right': '{"xs":[0,0,0]}'}
expected = {'sub_right': None, 'match': 1, 'if_let': 1, 'index_right': 0, 'mul_paren': 1}
for kind, n in bounds.items():
    src = WD / f'{kind}-{n}.prm'; src.write_text(program(kind, n))
    binary, ir = WD / f'{kind}-{n}', WD / f'{kind}-{n}.ir.json'
    for p in (binary, ir): p.unlink(missing_ok=True)
    import shutil; shutil.rmtree(str(binary) + '.notices', ignore_errors=True)
    r = {}
    code, data = run([PY311, '-m', 'primordial', 'compile', str(src), '--output', str(binary), '--emit-ir', str(ir), '--json'])
    r['compile'] = {'exit': code, 'status': data.get('status'), 'diag': data.get('diagnostic')}
    if code == 0:
        doc = json.loads(ir.read_text())
        r['ir_depth_main'] = ir_depth(next(d for d in doc['declarations'] if d['name'] == 'main')['body'])
        code, data = run([PY311, '-m', 'primordial', 'verify', str(ir), '--json'])
        r['native_verify'] = {'exit': code, 'format': data.get('format'), 'diag': data.get('diagnostic')}
        args = ['--json'] + (['--inputs', inputs[kind]] if kind in inputs else [])
        nat = subprocess.run([str(binary), *args], capture_output=True, text=True, timeout=60, env={'PATH': '/nonexistent'})
        try: r['native_run'] = json.loads(nat.stdout)
        except ValueError: r['native_run'] = {'exit': nat.returncode, 'stderr': nat.stderr[-300:]}
        for label, py in (('py311', PY311), ('py315', PY315)):
            code, data = run([py, '-m', 'primordial', 'run', str(src), *args])
            r['reference_run_' + label] = {'exit': code, 'value': data.get('value'), 'status': data.get('status'), 'diag': data.get('diagnostic')}
        vals = {r['native_run'].get('value'), r['reference_run_py311'].get('value'), r['reference_run_py315'].get('value')}
        r['engines_agree'] = len(vals) == 1
        r['value'] = vals.pop()
    results[kind] = r
    print(kind, n, json.dumps(r, default=str)[:600], flush=True)
# 2. native checker bound: graft unary '!' nodes to exact depths
src = WD / 'bang.prm'; src.write_text(program('match', 1).replace('match true {true => 1, false => 0}', '!true').replace('->I64', '->Bool'))
ir = WD / 'bang.ir.json'
import shutil
for p in (WD / 'bang', ir): p.unlink(missing_ok=True)
shutil.rmtree(str(WD / 'bang.notices'), ignore_errors=True)
code, data = run([PY311, '-m', 'primordial', 'compile', str(src), '--output', str(WD / 'bang'), '--emit-ir', str(ir), '--json'])
assert code == 0, data
doc = json.loads(ir.read_text())
body = next(d for d in doc['declarations'] if d['name'] == 'main')['body']
unary = body['children'][0]; assert unary['kind'] == 'unary', unary['kind']
leaf = unary['children'][0]
def deepened(total_depth):
    """Body block (1) + k unary nodes + literal (1) == total_depth."""
    k = total_depth - 2
    d = json.loads(json.dumps(doc))
    b = next(x for x in d['declarations'] if x['name'] == 'main')['body']
    node = json.loads(json.dumps(leaf))
    for _ in range(k):
        node = {**json.loads(json.dumps(unary)), 'children': [node]}
    b['children'] = [node]
    assert ir_depth(b) == total_depth
    return d
checker = Path(ENV['PRIMORDIAL_CARGO_TARGET_DIR']) / 'debug' / 'primordial-native-checker'
results['native_checker_binary'] = {'path': str(checker), 'sha256': hashlib.sha256(checker.read_bytes()).hexdigest()}
results['native_checker_depth'] = {}
for depth in (256, 257, 511, 512, 513, 1000):
    path = WD / f'spliced-{depth}.json'
    path.write_text(json.dumps(deepened(depth), sort_keys=True))
    code, data = run([PY311, '-m', 'primordial', 'verify', str(path), '--json'])
    direct = subprocess.run([str(checker)], input=path.read_bytes(), capture_output=True, timeout=60)
    try: ddata = json.loads(direct.stdout)
    except ValueError: ddata = {'raw': direct.stdout[-200:]}
    results['native_checker_depth'][depth] = {'verify_exit': code, 'verify': data.get('diagnostic') or data.get('format'),
                                             'checker_exit': direct.returncode, 'checker': ddata.get('diagnostic') or ddata.get('format')}
    print('native checker depth', depth, results['native_checker_depth'][depth], flush=True)
# 3. the Python side on a foreign IR deeper than the frontend bound: does `verify` of a 1000-deep document stay a diagnostic?
(OUT / 'nesting_native_results.json').write_text(json.dumps(results, indent=1, default=str))
