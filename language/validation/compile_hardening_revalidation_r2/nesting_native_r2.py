"""Round 2: at-bound programs (own shapes) through `compile --emit-ir` on the shared cache, the native checker
(`verify` on the emitted IR and the checker binary Cargo reports), the native binary and both reference interpreters;
then IR hand-deepened to the native checker's bound and one past it, through `verify` and the checker binary directly."""
import json, os, subprocess, sys, hashlib, shutil
from pathlib import Path
sys.path.insert(0, '/private/tmp/compile_hardening_scrutiny_r1/revalidation_r2')
from nesting_probe_r2 import program, check, ENV, PY311, PY315
OUT = Path('/private/tmp/compile_hardening_scrutiny_r1/revalidation_r2/nesting'); OUT.mkdir(exist_ok=True)
WD = Path('/private/tmp/compile_hardening_scrutiny_r1/revalidation_r2/nesting-native'); shutil.rmtree(WD, ignore_errors=True); WD.mkdir()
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
def largest_accepted(kind):
    lo, hi = 1, 700
    while hi - lo > 1:
        mid = (lo + hi) // 2
        c, _, _ = check(PY311, kind, mid, WD)
        lo, hi = (mid, hi) if c == 0 else (lo, mid)
    return lo
shapes = ['neg_paren', 'not_chain', 'call_nested', 'and_right', 'if_paren_alt', 'list_nested']
inputs = {}
for kind in shapes:
    n = largest_accepted(kind)
    src = WD / f'{kind}-{n}.prm'; src.write_text(program(kind, n))
    binary, ir = WD / f'{kind}-{n}', WD / f'{kind}-{n}.ir.json'
    r = {'depth': n}
    code, data = run([PY311, '-m', 'primordial', 'compile', str(src), '--output', str(binary), '--emit-ir', str(ir), '--json'])
    r['compile'] = {'exit': code, 'status': data.get('status'), 'diag': data.get('diagnostic'), 'binary_sha256': (data.get('binary_sha256') or '')[:16]}
    if code == 0:
        doc = json.loads(ir.read_text())
        r['ir_depth_main'] = ir_depth(next(d for d in doc['declarations'] if d['name'] == 'main')['body'])
        code, data = run([PY311, '-m', 'primordial', 'verify', str(ir), '--json'])
        r['native_verify'] = {'exit': code, 'format': data.get('format'), 'diag': data.get('diagnostic')}
        nat = subprocess.run([str(binary), '--json'], capture_output=True, text=True, timeout=60, env={'PATH': '/nonexistent'})
        try: r['native_run'] = json.loads(nat.stdout)
        except ValueError: r['native_run'] = {'exit': nat.returncode, 'stderr': nat.stderr[-300:]}
        for label, py in (('py311', PY311), ('py315', PY315)):
            code, data = run([py, '-m', 'primordial', 'run', str(src), '--json'])
            r['reference_run_' + label] = {'exit': code, 'value': data.get('value'), 'status': data.get('status'), 'diag': data.get('diagnostic')}
        vals = {json.dumps(r['native_run'].get('value')), json.dumps(r['reference_run_py311'].get('value')), json.dumps(r['reference_run_py315'].get('value'))}
        r['engines_agree'] = len(vals) == 1
        r['value'] = vals.pop()
    results[kind] = r
    print(kind, n, json.dumps(r, default=str)[:700], flush=True)
# native checker bound via a hand-deepened unary chain grafted into a verified document
src = WD / 'bang.prm'; src.write_text(program('not_chain', 1))
ir = WD / 'bang.ir.json'
code, data = run([PY311, '-m', 'primordial', 'compile', str(src), '--output', str(WD / 'bang'), '--emit-ir', str(ir), '--json'])
assert code == 0, data
doc = json.loads(ir.read_text())
body = next(d for d in doc['declarations'] if d['name'] == 'main')['body']
unary = body['children'][0]; assert unary['kind'] == 'unary', unary['kind']
leaf = unary['children'][0]
def deepened(total_depth):
    k = total_depth - 2
    d = json.loads(json.dumps(doc)); b = next(x for x in d['declarations'] if x['name'] == 'main')['body']
    node = json.loads(json.dumps(leaf))
    for _ in range(k): node = {**json.loads(json.dumps(unary)), 'children': [node]}
    b['children'] = [node]; assert ir_depth(b) == total_depth
    return d
# the checker binary: the one Cargo reports (via the backend), not an assumed path
sys.path.insert(0, os.path.expanduser('~/Documents/primordial/language'))
os.environ.update({k: ENV[k] for k in ('PRIMORDIAL_CARGO_TARGET_DIR',)})
from primordial.native_backend import checker_binary
checker = checker_binary()
results['native_checker_binary'] = {'path': str(checker).replace(os.path.expanduser('~'), '~'), 'sha256': hashlib.sha256(checker.read_bytes()).hexdigest()}
def direct(depth):
    raw = json.dumps(deepened(depth), sort_keys=True).encode()
    p = subprocess.run([str(checker)], input=raw, capture_output=True, timeout=60)
    try: d = json.loads(p.stdout)
    except ValueError: d = {'raw': p.stdout[-200:]}
    return p.returncode, d
lo, hi = 256, 1000
while hi - lo > 1:
    mid = (lo + hi) // 2
    lo, hi = (mid, hi) if direct(mid)[0] == 0 else (lo, mid)
results['native_checker_largest_accepted_ir_depth'] = lo
results['native_checker_depth'] = {}
for depth in (256, 257, lo, lo + 1, 2000):
    path = WD / f'spliced-{depth}.json'; path.write_text(json.dumps(deepened(depth), sort_keys=True))
    code, data = run([PY311, '-m', 'primordial', 'verify', str(path), '--json'])
    dcode, ddata = direct(depth)
    results['native_checker_depth'][depth] = {'verify_exit': code, 'verify': data.get('diagnostic') or data.get('format'),
                                             'checker_exit': dcode, 'checker': ddata.get('diagnostic') or ddata.get('format')}
    print('native checker depth', depth, results['native_checker_depth'][depth], flush=True)
# the Python side on the same foreign deep IR: does `verify` through Python stay a diagnostic? (verify goes to the native checker)
(OUT / 'nesting_native_results_r2.json').write_text(json.dumps(results, indent=1, default=str))
print('done')
