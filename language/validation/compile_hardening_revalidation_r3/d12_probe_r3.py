"""D12 revalidation: inferred type nesting bound on both interpreters, through the CLI, and on the native checker.

Shapes (none annotated at the probed depth):
  lit    : let v = [[[...1...]]]                     (bare list literal, depth d)
  gen    : fn w<T>(x:T)->List<T>; w(w(...w(1)...))    (generic call chain; result type depth = chain length)
  wrap   : fn f(x: <List 127 deep annotated>) ... { return [x]; }  caller passes a literal; result inferred one deeper
  ifx    : let v = if true { [[..]] } else { [[..]] }  (if expression whose arms are inferred lists)
  letw   : let a: <List d-1 deep> = ...; let v = [a];  (annotated binding wrapped once more)
For each: check/run on 3.11 and 3.15 at the bound and one past; compile (shared cache) at the bound and one past;
at the bound the emitted IR is verified by the native checker, then hand-deepened by one level and re-verified.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

REPO = Path.home()/'Documents/primordial'
PY311 = str(Path.home()/'.local/bin/python3.11'); PY315 = str(REPO/'.venv/bin/python')
OUT = Path('/private/tmp/compile_hardening_revalidation_r3/d12'); OUT.mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, PYTHONPATH=str(REPO/'language'), PRIMORDIAL_CARGO_TARGET_DIR='/private/tmp/primordial-native-readiness/target')
BOUND = 128

def lit_type(d, inner='I64'):
    t = inner
    for _ in range(d): t = f'List<{t}>'
    return t
def lit_val(d):
    return '['*d + '1' + ']'*d

def program(shape, d):
    if shape == 'lit':
        return f'module main;\ntask main()->I64 effects[]{{let v = {lit_val(d)}; return 1;}}\n'
    if shape == 'gen':
        # explicit type argument at depth d-1 (an annotation, within the bound); the call's inferred result is one deeper
        return 'module main;\nfn w<T>(x:T)->List<T>{return [x];}\n' + f'task main()->I64 effects[]{{let v = w<{lit_type(d-1)}>({lit_val(d-1)}); return 1;}}\n'
    if shape == 'wrap':
        return f'module main;\nfn f(x: {lit_type(d-1)})->{lit_type(d-1)}{{return x;}}\n' + f'task main()->I64 effects[]{{let v = [f({lit_val(d-1)})]; return 1;}}\n'
    if shape == 'ifx':
        return f'module main;\ntask main()->I64 effects[]{{let v = if true {{ return {lit_val(d)}; }} else {{ return {lit_val(d)}; }}; return 1;}}\n'
    if shape == 'letw':
        return f'module main;\ntask main()->I64 effects[]{{let a: {lit_type(d-1)} = {lit_val(d-1)}; let v = [a]; return 1;}}\n'
    raise ValueError(shape)

def cli(py, args, cwd):
    r = subprocess.run([py, '-m', 'primordial', *args, '--json'], cwd=cwd, env=ENV, capture_output=True, text=True, timeout=600)
    try: data = json.loads(r.stdout)
    except ValueError: data = {'raw_stdout': r.stdout[:300]}
    return {'exit': r.returncode, 'stderr_bytes': len(r.stderr), 'stderr_head': r.stderr[:200], 'out': data}

def summary(res):
    o = res['out']
    if o.get('status') == 'error':
        d = o['diagnostic']; return f"{d['code']} {d['message']!r} L{d['line']}:C{d['column']} span={d['span']} exit={res['exit']} stderr={res['stderr_bytes']}"
    return f"{o.get('status')} value={o.get('value', '-')} exit={res['exit']} stderr={res['stderr_bytes']}"

results = {}
work = Path(tempfile.mkdtemp(prefix='d12-', dir='/private/tmp/compile_hardening_revalidation_r3'))
for shape in ('lit', 'gen', 'wrap', 'ifx', 'letw'):
    for d in (BOUND, BOUND+1):
        src = work/f'{shape}_{d}.prm'; src.write_text(program(shape, d))
        row = {}
        for tag, py in (('py311', PY311), ('py315', PY315)):
            row[f'check_{tag}'] = cli(py, ['check', str(src)], work)
            row[f'run_{tag}'] = cli(py, ['run', str(src)], work)
        out_bin = work/f'{shape}_{d}.bin'; ir = work/f'{shape}_{d}.ir.json'
        row['compile_py311'] = cli(PY311, ['compile', str(src), '--output', str(out_bin), '--emit-ir', str(ir), '--no-notices'], work)
        row['binary_written'] = out_bin.exists(); row['ir_written'] = ir.exists()
        if ir.exists():
            row['verify_native'] = cli(PY311, ['verify', str(ir)], work)
            # native run of the binary
            if out_bin.exists():
                r = subprocess.run([str(out_bin), '--json'], capture_output=True, text=True, env={'PATH': '/nonexistent'})
                row['native_run'] = {'exit': r.returncode, 'out': r.stdout.strip()[:200]}
            # hand-deepen: wrap every List<...> type of depth == BOUND found in the IR by one more List and re-verify
            data = json.loads(ir.read_bytes())
            def depth(t):
                return 0 if not t.get('args') else 1 + max(depth(a) for a in t['args'])
            def deepen(node, hits):
                if isinstance(node, dict):
                    if 'type' in node and isinstance(node['type'], dict) and 'name' in node['type'] and depth(node['type']) == BOUND:
                        node['type'] = {'name': 'List', 'args': [node['type']]}; hits.append(1)
                    for v in node.values(): deepen(v, hits)
                elif isinstance(node, list):
                    for v in node: deepen(v, hits)
            hits = []; deepen(data, hits)
            deep = work/f'{shape}_{d}.deep.ir.json'; deep.write_text(json.dumps(data))
            row['hand_deepened_types'] = len(hits)
            row['verify_native_deepened'] = cli(PY311, ['verify', str(deep)], work)
            def walk(n):
                if isinstance(n, dict):
                    yield n
                    for v in n.values(): yield from walk(v)
                elif isinstance(n, list):
                    for v in n: yield from walk(v)
            fresh = json.loads(ir.read_bytes())
            row['max_type_depth_in_ir'] = max((depth(n['type']) for n in walk(fresh) if isinstance(n.get('type'), dict) and 'name' in n['type']), default=None)
        results[f'{shape}_{d}'] = row
        print(f'== {shape} depth {d}')
        for k in ('check_py311', 'check_py315', 'run_py311', 'run_py315', 'compile_py311', 'verify_native', 'verify_native_deepened'):
            if k in row: print(f'   {k:24s} {summary(row[k])}')
        for k in ('binary_written', 'ir_written', 'native_run', 'hand_deepened_types'):
            if k in row: print(f'   {k:24s} {row[k]}')
        sys.stdout.flush()
(OUT/'d12_results_r3.json').write_text(json.dumps(results, indent=1, default=str))
print('work dir', work)
