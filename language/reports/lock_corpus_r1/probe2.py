import hashlib, json, os, subprocess, sys
from pathlib import Path
S = Path('/private/tmp/lock_corpus/pkg'); REPO = Path.home() / 'Documents/primordial'
PY = str(Path.home() / '.local/bin/python3.11')
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}; ENV['PYTHONPATH'] = str(REPO / 'language')
def canonical(v): return json.dumps(v, sort_keys=True, ensure_ascii=True, separators=(',', ':'))
def sha(b): return hashlib.sha256(b).hexdigest()
base = json.loads((S / 'main.lock').read_text())
def relock(doc):
    body = {k: v for k, v in doc.items() if k != 'lock_hash'}; d = dict(body); d['lock_hash'] = sha(canonical(body).encode()); return d
def run(cmd, cwd=S):
    d = subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True, text=True, timeout=120)
    lines = [l for l in d.stdout.splitlines() if l.strip()]
    try: body = json.loads(lines[-1]) if lines else None
    except ValueError: body = None
    diag = (body or {}).get('diagnostic') or {}
    return d.returncode, (body or {}).get('status'), diag.get('code'), diag.get('message'), d.stderr.strip()[-120:]
def both(name, data, extra=()):
    p = S / f'{name}.lock'
    if isinstance(data, (bytes, bytearray)): p.write_bytes(data)
    elif isinstance(data, str): p.write_text(data)
    else: p.write_text(canonical(data) + '\n')
    for f in S.glob(f'st-{name}-*'): f.unlink()
    for f in S.glob(f'bin-{name}*'): f.unlink()
    r = run([PY, '-m', 'primordial', 'run', 'main.prm', '--json', '--inputs', '{"x": 3}', '--lock', str(p), '--store', f'st-{name}-ref.sqlite', '--run-id', 'r'])
    n = run([str(S / 'main'), '--json', '--inputs', '{"x": 3}', '--lock', str(p), '--store', f'st-{name}-nat.sqlite', '--run-id', 'r'])
    c = run([PY, '-m', 'primordial', 'compile', 'main.prm', '--json', '--no-notices', '--lock', str(p), '--output', f'bin-{name}'])
    k = run([PY, '-m', 'primordial', 'check', 'main.prm', '--json', '--lock', str(p)])
    stores = sorted(f.name for f in S.glob(f'st-{name}-*')); bins = sorted(f.name for f in S.glob(f'bin-{name}*'))
    same = r[1:4] == n[1:4]
    print(f'{"SAME" if same else "DIFF"} {name}\n   ref {r}\n   nat {n}\n   compile {c[1:4]} check {k[1:4]} stores {stores} bins {bins}')
M = base['modules']
def mod(name, **kw): return {**M, name: {**M[name], **kw}}
cases = {}
cases['control'] = base
cases['entry_swap_util'] = relock({**base, 'entry': 'util'})
cases['entry_swap_data'] = relock({**base, 'entry': 'data'})
cases['order_schema_before_semantics'] = relock({**base, 'schema': 'x', 'semantics': 'y'})
cases['order_semantics_before_fields'] = relock({**base, 'semantics': 'y', 'extra': 1})
cases['order_fields_before_hash'] = {**base, 'extra': 1, 'closure_hash': '0'*64}
cases['order_hash_before_modules'] = {**base, 'modules': {}}
cases['order_modules_before_entry'] = relock({**base, 'modules': {}, 'entry': 'zzz'})
cases['order_malformed_before_entry_listed'] = relock({**base, 'modules': mod('data', bytes=-1), 'entry': 'zzz'})
cases['order_malformed_sorted_first'] = relock({**base, 'modules': {**mod('util', bytes=-1), 'data': {**M['data'], 'bytes': 'x'}}})
cases['order_entry_listed_before_entry_path_text'] = relock({**base, 'entry': 'zzz', 'entry_path': 7})
cases['order_entry_path_text_before_entry'] = relock({**base, 'entry_path': 7, 'closure_hash': '0'*64})
cases['order_entry_before_escape'] = relock({**base, 'entry_path': 'other.prm', 'modules': mod('data', path='../data.prm')})
cases['order_escape_before_points'] = relock({**base, 'modules': {**mod('data', path='../data.prm'), 'util': {**M['util'], 'path': 'x.prm'}}})
cases['order_sorted_escape_data_before_util_sha'] = relock({**base, 'modules': {**mod('util', sha256='0'*64), 'data': {**M['data'], 'path': '../data.prm'}}})
cases['order_sorted_main_sha_before_util_escape'] = relock({**base, 'modules': {**mod('util', path='../util.prm'), 'main': {**M['main'], 'sha256': '0'*64}}})
cases['order_points_before_changed'] = relock({**base, 'modules': mod('data', path='util.prm', sha256='0'*64)})
cases['order_changed_before_set'] = relock({**base, 'modules': {k: v for k, v in mod('main', sha256='0'*64).items() if k != 'data'}})
cases['order_set_before_closure_hash'] = relock({**base, 'modules': {k: v for k, v in M.items() if k != 'data'}, 'closure_hash': '0'*64})
cases['closure_hash_only'] = relock({**base, 'closure_hash': '0'*64})
cases['path_nested_ok_but_wrong'] = relock({**base, 'modules': mod('data', path='sub/data.prm')})
cases['path_double_slash'] = relock({**base, 'modules': mod('data', path='sub//data.prm')})
cases['path_trailing_slash'] = relock({**base, 'modules': mod('data', path='data.prm/')})
cases['path_dotdot_middle'] = relock({**base, 'modules': mod('data', path='sub/../data.prm')})
cases['entry_path_escape'] = relock({**base, 'entry_path': '../main.prm'})
cases['entry_unlisted_and_path_bad'] = relock({**base, 'entry': 'zzz', 'modules': mod('data', path='../data.prm')})
cases['modules_key_nonidentifier'] = relock({**base, 'modules': {**M, 'a b': {**M['data'], 'path': 'a b.prm'}}})
cases['modules_key_empty'] = relock({**base, 'modules': {**M, '': {**M['data'], 'path': 'x.prm'}}})
cases['modules_key_dotted_absent'] = relock({**base, 'modules': {**M, 'sub.mod': {**M['data'], 'path': 'sub/mod.prm'}}})
deep = []; d = deep
for _ in range(1500): d.append([]); d = d[0]
cases['deep_imports_1500'] = relock({**base, 'modules': mod('data', imports=deep)})
cases['deep_imports_5000'] = ('{' + '"a":[' * 5000 + ']' * 5000 + '}')
for name, data in cases.items():
    both(name, data)
