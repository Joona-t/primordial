# Reproduction probe for boundary_r1 repair 1: run from any cwd; writes JSONL to stdout.
import json, os, subprocess, sys, shutil
from pathlib import Path
REPO = Path('~/Documents/primordial'); LANG = REPO / 'language'
HERE = Path(__file__).resolve().parent
PY311 = '~/.local/bin/python3.11'; PY315 = str(REPO / '.venv/bin/python')
env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONHOME')}
env['PRIMORDIAL_CARGO_TARGET_DIR'] = '/private/tmp/primordial-native-readiness/target'
src = HERE / 'main.prm'; src.write_text('module main;\ntask main(x:Text)->I64 effects[]{return text_len(x);}\n')
LIMIT = 16 * 1048576
def write_input(path, total):
    body = b'{"x":"' + b'a' * (total - 8) + b'"}'; assert len(body) == total; path.write_bytes(body)
files = {}
for name, total in (('under16', LIMIT - 1), ('exact16', LIMIT), ('over16', LIMIT + 1)):
    p = HERE / (name + '.json'); 
    if not p.exists() or p.stat().st_size != total: write_input(p, total)
    files[name] = p
(HERE / 'invalid-utf8.json').write_bytes(b'{"x":"\xff"}'); files['invalid-utf8'] = HERE / 'invalid-utf8.json'
(HERE / 'small.json').write_bytes(b'{"x":"a"}'); files['small'] = HERE / 'small.json'
body = b'{"grants":{}}'
(HERE / 'caps-exact.json').write_bytes(body + b' ' * (1048576 - len(body)))
(HERE / 'caps-over.json').write_bytes(body + b' ' * (1048577 - len(body)))
binary = HERE / 'native'
r = subprocess.run([PY311, '-m', 'primordial', 'compile', str(src), '--json', '--output', str(binary)], cwd=LANG, env=env, capture_output=True, text=True)
print(json.dumps({'step': 'compile', 'exit': r.returncode, 'stdout': r.stdout.strip()[-400:], 'stderr': r.stderr.strip()[-400:]}))
def run(label, cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=600)
    out = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''
    try: out = json.loads(out)
    except Exception: pass
    print(json.dumps({'probe': label, 'exit': r.returncode, 'stdout': out, 'stderr': r.stderr.strip()[-300:]}))
for name in ('under16', 'exact16', 'over16', 'invalid-utf8'):
    run('native ' + name, [str(binary), '--json', '--input-file', str(files[name])])
    for tag, py in (('ref3.11', PY311), ('ref3.15', PY315)):
        run(tag + ' ' + name, [py, '-m', 'primordial', 'run', str(src), '--json', '--input-file', str(files[name])], cwd=LANG)
# Defect 4: configuration file bound. Durable path: native needs --store/--run-id; reference needs --lock for a new identity.
lock = HERE / 'main.lock'
run('lock', [PY311, '-m', 'primordial', 'lock', str(src), '--json', '--output', str(lock)], cwd=LANG)
for cfg in ('caps-exact', 'caps-over'):
    for tag, cmd in (('native', [str(binary), '--json']), ('ref3.11', [PY311, '-m', 'primordial', 'run', str(src), '--json', '--lock', str(lock)]), ('ref3.15', [PY315, '-m', 'primordial', 'run', str(src), '--json', '--lock', str(lock)])):
        store = HERE / ('store-%s-%s.sqlite' % (tag, cfg))
        for p in HERE.glob(store.name + '*'): p.unlink()
        run('%s %s' % (tag, cfg), cmd + ['--input-file', str(files['small']), '--store', str(store), '--run-id', 'c', '--capabilities', str(HERE / (cfg + '.json'))], cwd=LANG)
        print(json.dumps({'probe': '%s %s store exists' % (tag, cfg), 'exists': store.exists()}))
