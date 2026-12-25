"""Trace the runs a native binary wrote and compare, field by field, with traces of the same inputs run by the
reference runtime (apps.sqlite). Usage: python native_compare.py <native-store> <apps-store> <results-dir>"""
import hashlib, json, os, subprocess, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[4]; LANG = REPO / 'language'; PY = os.path.expanduser('~/.local/bin/python3.11')
native, apps, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]); OUT.mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}; env['PYTHONPATH'] = str(LANG)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
before = sha(native); listing = sorted(os.listdir(native.parent))
def tr(store, run, *extra, save):
    p = subprocess.run([PY, '-m', 'primordial', 'trace', '--store', str(store), '--run-id', run, *extra, '--json'], cwd=str(REPO), env=env, capture_output=True, text=True)
    (OUT / f'{save}.out.txt').write_text(f"$ primordial trace --store {store} --run-id {run} {' '.join(extra)} --json\nexit={p.returncode}\n--- stdout ---\n{p.stdout}\n--- stderr ---\n{p.stderr}".replace(str(Path.home()), '~'))
    return p.returncode, json.loads(p.stdout)
expected = {'add-1': ('complete', 'ok'), 'reserve-1': ('complete', 'ok'), 'err-1': ('complete', 'error'), 'bad-1': ('error', None), 'pause-1': ('paused', None)}
fails = 0
for run, (st, oc) in expected.items():
    code, n = tr(native, run, save=f'trace-native-{run}'); _, r = tr(apps, run, save=f'trace-reference-{run}')
    ok_status = code == 0 and (n['status'], n['outcome']) == (st, oc)
    strip = lambda c: {k: c[k] for k in ('index', 'state', 'op', 'address', 'input_hash', 'result')}
    equal = ([strip(c) for c in n['calls']] == [strip(c) for c in r['calls']] and n['run']['result'] == r['run']['result']
             and n['run']['identity'] == r['run']['identity'] and n['uncertain'] == r['uncertain'] and [a['id'] for a in n['artifacts']] == [a['id'] for a in r['artifacts']])
    print(f"{run:10} native={n['status']}/{n['outcome']} expected={st}/{oc} {'OK' if ok_status else 'WRONG'}  vs reference: {'EQUAL' if equal else 'DIFFERENT'}  calls={len(n['calls'])}")
    fails += (not ok_status) + (not equal)
code, s = tr(native, 'pause-1', '--source', 'language/apps/inventory.prm', '--root', 'language/apps', save='trace-native-pause-1-source')
mapped = all(c.get('source') for c in s['calls'])
print('native pause-1 --source:', s['source']['status'], 'all calls mapped:', mapped, [f"{c['op']}@{c['source']['module']}:{c['source']['line']}:{c['source']['column']}" for c in s['calls']])
fails += not (code == 0 and s['source']['status'] == 'matched' and mapped)
print('native store unchanged:', sha(native) == before, 'listing unchanged:', sorted(os.listdir(native.parent)) == listing)
fails += sha(native) != before
print('FAILS:', fails)
