# Exploratory probe for the lock corpus lane: feeds documents to both engines, prints code/message/exit/stderr-tail.
import hashlib, json, os, subprocess, sys
from pathlib import Path
S = Path('/private/tmp/lock_corpus'); REPO = Path.home() / 'Documents/primordial'
PY = str(Path.home() / '.local/bin/python3.11')
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}; ENV['PYTHONPATH'] = str(REPO / 'language')
def canonical(v): return json.dumps(v, sort_keys=True, ensure_ascii=True, separators=(',', ':'))
def sha(b): return hashlib.sha256(b).hexdigest()
base = json.loads((S / 'one.lock').read_text())
def relock(doc):
    body = {k: v for k, v in doc.items() if k != 'lock_hash'}; d = dict(body); d['lock_hash'] = sha(canonical(body).encode()); return d
def run(cmd, cwd=S):
    d = subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True, text=True, timeout=120)
    lines = [l for l in d.stdout.splitlines() if l.strip()]
    try: body = json.loads(lines[-1]) if lines else None
    except ValueError: body = None
    diag = (body or {}).get('diagnostic') or {}
    return d.returncode, (body or {}).get('status'), diag.get('code'), diag.get('message'), d.stderr.strip()[-160:]
def both(name, data):
    p = S / f'{name}.lock'
    if isinstance(data, (bytes, bytearray)): p.write_bytes(data)
    elif isinstance(data, str): p.write_text(data)
    else: p.write_text(canonical(data) + '\n')
    for f in S.glob(f'st-{name}-*'): f.unlink()
    r = run([PY, '-m', 'primordial', 'run', 'one.prm', '--json', '--inputs', '{}', '--lock', str(p), '--store', f'st-{name}-ref.sqlite', '--run-id', 'r'])
    n = run([str(S / 'one'), '--json', '--inputs', '{}', '--lock', str(p), '--store', f'st-{name}-nat.sqlite', '--run-id', 'r'])
    stores = sorted(f.name for f in S.glob(f'st-{name}-*'))
    same = r[1:4] == n[1:4]
    print(f'{"SAME" if same else "DIFF"} {name}\n   ref {r}\n   nat {n}\n   stores {stores}')
cases = {}
cases['control'] = base
cases['missing_file'] = None
cases['empty'] = b''
cases['not_json'] = b'{not json'
cases['bad_utf8'] = b'\xff\xfe{}'
cases['bom'] = '﻿'.encode() + canonical(base).encode()
cases['array'] = [base]
cases['string'] = '"x"'
cases['null'] = 'null'
cases['schema_wrong'] = relock({**base, 'schema': 'primordial-lock-0'})
cases['schema_missing'] = relock({k: v for k, v in base.items() if k != 'schema'})
cases['schema_int'] = relock({**base, 'schema': 1})
cases['semantics_wrong'] = relock({**base, 'semantics': 'primordial-general-0'})
cases['semantics_missing'] = relock({k: v for k, v in base.items() if k != 'semantics'})
cases['extra_field'] = relock({**base, 'extra': 1})
cases['missing_modules_field'] = relock({k: v for k, v in base.items() if k != 'modules'})
cases['missing_lock_hash'] = {k: v for k, v in base.items() if k != 'lock_hash'}
cases['hash_stale'] = {**base, 'closure_hash': '0' * 64}
cases['hash_int'] = {**base, 'lock_hash': 5}
cases['hash_upper'] = {**base, 'lock_hash': base['lock_hash'].upper()}
cases['modules_empty'] = relock({**base, 'modules': {}})
cases['modules_list'] = relock({**base, 'modules': []})
cases['modules_null'] = relock({**base, 'modules': None})
m = base['modules']['one']
cases['entry_not_dict'] = relock({**base, 'modules': {'one': 5}})
cases['entry_extra_field'] = relock({**base, 'modules': {'one': {**m, 'x': 1}}})
cases['entry_missing_imports'] = relock({**base, 'modules': {'one': {k: v for k, v in m.items() if k != 'imports'}}})
cases['entry_path_int'] = relock({**base, 'modules': {'one': {**m, 'path': 1}}})
cases['entry_sha_int'] = relock({**base, 'modules': {'one': {**m, 'sha256': 1}}})
cases['bytes_bool'] = relock({**base, 'modules': {'one': {**m, 'bytes': True}}})
cases['bytes_str'] = relock({**base, 'modules': {'one': {**m, 'bytes': str(m['bytes'])}}})
cases['bytes_null'] = relock({**base, 'modules': {'one': {**m, 'bytes': None}}})
cases['bytes_float'] = relock({**base, 'modules': {'one': {**m, 'bytes': float(m['bytes'])}}})
cases['bytes_1e30'] = canonical(relock({**base, 'modules': {'one': {**m, 'bytes': 1e30}}}))
cases['bytes_2pow70'] = relock({**base, 'modules': {'one': {**m, 'bytes': 2 ** 70}}})
cases['bytes_2pow63'] = relock({**base, 'modules': {'one': {**m, 'bytes': 2 ** 63}}})
cases['bytes_neg'] = relock({**base, 'modules': {'one': {**m, 'bytes': -1}}})
cases['bytes_zero'] = relock({**base, 'modules': {'one': {**m, 'bytes': 0}}})
cases['imports_anything'] = relock({**base, 'modules': {'one': {**m, 'imports': {'a': [1, 2.5, None]}}}})
cases['entry_unlisted'] = relock({**base, 'entry': 'two'})
cases['entry_null'] = relock({**base, 'entry': None})
cases['entry_int'] = relock({**base, 'entry': 7})
cases['entry_list'] = relock({**base, 'entry': []})
cases['entry_dict'] = relock({**base, 'entry': {}})
cases['entry_path_int'] = relock({**base, 'entry_path': 7})
cases['entry_path_null'] = relock({**base, 'entry_path': None})
cases['entry_path_other'] = relock({**base, 'entry_path': 'two.prm'})
cases['path_escape'] = relock({**base, 'modules': {'one': {**m, 'path': '../one.prm'}}})
cases['path_abs'] = relock({**base, 'modules': {'one': {**m, 'path': '/one.prm'}}})
cases['path_backslash'] = relock({**base, 'modules': {'one': {**m, 'path': 'a\\one.prm'}}})
cases['path_empty'] = relock({**base, 'modules': {'one': {**m, 'path': ''}}})
cases['path_dot'] = relock({**base, 'modules': {'one': {**m, 'path': './one.prm'}}})
cases['path_elsewhere'] = relock({**base, 'modules': {'one': {**m, 'path': 'two.prm'}}})
cases['sha_wrong'] = relock({**base, 'modules': {'one': {**m, 'sha256': '0' * 64}}})
cases['closure_hash_wrong'] = relock({**base, 'closure_hash': '0' * 64})
cases['closure_hash_int'] = relock({**base, 'closure_hash': 5})
cases['nan'] = canonical(relock({**base, 'modules': {'one': {**m, 'bytes': float('nan')}}}))
cases['inf_imports'] = canonical(relock({**base, 'modules': {'one': {**m, 'imports': [float('inf')]}}}))
deep = []
d = deep
for _ in range(200): d.append([]); d = d[0]
cases['deep_imports_200'] = relock({**base, 'modules': {'one': {**m, 'imports': deep}}})
deep = []
d = deep
for _ in range(120): d.append([]); d = d[0]
cases['deep_imports_120'] = relock({**base, 'modules': {'one': {**m, 'imports': deep}}})
cases['surrogate_imports'] = relock({**base, 'modules': {'one': {**m, 'imports': ['\ud800']}}})
cases['nonascii_imports'] = relock({**base, 'modules': {'one': {**m, 'imports': ['é東\U0001f600']}}})
cases['float_imports'] = relock({**base, 'modules': {'one': {**m, 'imports': [1.5, 1e30, 1e-7, 123.0, 1e16]}}})
cases['dup_key'] = canonical(base)[:-1] + ',"closure_hash":"' + '0' * 64 + '"}'
cases['dup_key_last_wins_relock'] = None
cases['ws_json'] = json.dumps(base, indent=2)
cases['four_mib_plus_1'] = b' ' * (4 * 1024 * 1024 + 1)
cases['four_mib'] = b' ' * (4 * 1024 * 1024)
cases['trailing_garbage'] = canonical(base) + '\nx'
for name, data in cases.items():
    if name == 'missing_file':
        for f in S.glob('st-missing_file-*'): f.unlink()
        r = run([PY, '-m', 'primordial', 'run', 'one.prm', '--json', '--inputs', '{}', '--lock', 'absent.lock', '--store', 'st-missing_file-ref.sqlite', '--run-id', 'r'])
        n = run([str(S / 'one'), '--json', '--inputs', '{}', '--lock', 'absent.lock', '--store', 'st-missing_file-nat.sqlite', '--run-id', 'r'])
        print(f'missing_file\n   ref {r}\n   nat {n}')
        r = run([PY, '-m', 'primordial', 'run', 'one.prm', '--json', '--inputs', '{}', '--lock', '.', '--store', 'st-missing_file-ref.sqlite', '--run-id', 'r'])
        n = run([str(S / 'one'), '--json', '--inputs', '{}', '--lock', '.', '--store', 'st-missing_file-nat.sqlite', '--run-id', 'r'])
        print(f'dir_as_lock\n   ref {r}\n   nat {n}')
        continue
    if name == 'dup_key_last_wins_relock':
        doc = {**base, 'closure_hash': '0' * 64}; rl = relock(doc)
        text = canonical(rl)
        text = text.replace('"closure_hash":"' + '0' * 64 + '"', '"closure_hash":"' + base['closure_hash'] + '","closure_hash":"' + '0' * 64 + '"')
        both(name, text)
        continue
    both(name, data)
