"""Three-engine parity record for E_STORE_SEMANTICS: same tampered store, reference and native, bytes before/after."""
import hashlib, json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
REPO = Path('~/Documents/primordial'); LANG = REPO / 'language'; PY = '~/.local/bin/python3.11'
W = Path('/private/tmp/durable_policy_r1/parity/work'); shutil.rmtree(W, ignore_errors=True); W.mkdir()
env = dict(os.environ, PYTHONPATH=str(LANG), PRIMORDIAL_CARGO_TARGET_DIR='/private/tmp/primordial-native-readiness/target')
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd, cwd=W):
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=600)
    try: out = json.loads(p.stdout)
    except ValueError: out = {'raw': p.stdout}
    return p.returncode, out, p.stderr
record = {'head': subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=REPO, capture_output=True, text=True).stdout.strip(), 'cases': []}
(W / 'main.prm').write_text('module main; import util; task main(text: Text) -> Artifact<Text> effects [store.write] { return remember(util::label(text)); }')
(W / 'util.prm').write_text('module util; fn label(x: Text) -> Text { return text_join([x, "!"], ""); }')
(W / 'caps.json').write_text(json.dumps({'grants': {'store.write': ['*']}}))
rc, compiled, _ = run([PY, '-m', 'primordial', 'compile', 'main.prm', '--output', 'main-native', '--json']); assert rc == 0, compiled
record['native_binary_sha256'] = compiled['binary_sha256']
rc, lock, _ = run([PY, '-m', 'primordial', 'lock', 'main.prm', '--json']); assert rc == 0, lock
ref = [PY, '-m', 'primordial', 'run', 'main.prm', '--lock', 'primordial.lock', '--inputs', '{"text":"a"}', '--store', 'g.sqlite', '--capabilities', 'caps.json', '--json']
nat = ['./main-native', '--inputs', '{"text":"a"}', '--store', 'g.sqlite', '--capabilities', 'caps.json', '--json']
assert run(ref + ['--run-id', 'ref-1'])[0] == 0 and run(nat + ['--run-id', 'nat-1'])[0] == 0
assert run([PY, '-m', 'primordial', 'migrate', '--store', 'g.sqlite', '--to', 'meta-1', '--json'])[1]['status'] == 'migrated'
shutil.copyfile(LANG / 'tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite', W / 'legacy.sqlite')
assert run([PY, '-m', 'primordial', 'migrate', '--store', 'legacy.sqlite', '--to', 'meta-1', '--json'])[1]['status'] == 'migrated'
leg = [PY, '-m', 'primordial', 'run', str(LANG / 'examples/remembrance.prm'), '--store', 'legacy.sqlite', '--run-id', 'remembrance', '--allow', 'store.read,store.write,model.call,outbox.write', '--json']
def declare(store, key, value):
    db = sqlite3.connect(W / store); db.execute('UPDATE store_meta SET value=? WHERE key=?', (value, key)); db.commit(); db.close()
for store, key, value, surfaces in [
    ('g.sqlite', 'semantics', 'alien-semantics-9', {'reference run': ref + ['--run-id', 'ref-1'], 'native run': nat + ['--run-id', 'nat-1'],
        'reference runtime-inspect': [PY, '-m', 'primordial', 'runtime-inspect', '--store', 'g.sqlite', '--run-id', 'ref-1', '--json'],
        'native runtime-inspect': ['./main-native', 'runtime-inspect', '--store', 'g.sqlite', '--run-id', 'nat-1', '--json']}),
    ('g.sqlite', 'format', 'primordial-core-1', {'reference run': ref + ['--run-id', 'ref-1'], 'native run': nat + ['--run-id', 'nat-1']}),
    ('legacy.sqlite', 'semantics', 'alien-semantics-9', {'legacy run': leg, 'legacy inspect': [PY, '-m', 'primordial', 'inspect', '--store', 'legacy.sqlite', '--run-id', 'remembrance', '--json']}),
    ('legacy.sqlite', 'format', 'primordial-general-2', {'legacy run': leg}),
]:
    declare(store, key, value); before = sha(W / store)
    case = {'store': store, 'declared': {key: value}, 'sha256_before': before, 'surfaces': {}}
    for name, cmd in surfaces.items():
        rc, out, err = run(cmd)
        case['surfaces'][name] = {'returncode': rc, 'code': out.get('diagnostic', {}).get('code'), 'message': out.get('diagnostic', {}).get('message'), 'stderr': err,
                                  'sha256_after': sha(W / store), 'sidecars': [s for s in ('-journal', '-wal', '-shm') if (W / (store + s)).exists()]}
    case['bytes_unchanged'] = all(s['sha256_after'] == before for s in case['surfaces'].values())
    case['codes_agree'] = len({s['code'] for s in case['surfaces'].values()}) == 1
    record['cases'].append(case)
    declare(store, 'semantics', '0.1.0' if store == 'legacy.sqlite' else 'primordial-general-1'); declare(store, 'format', 'primordial-core-1' if store == 'legacy.sqlite' else 'primordial-general-2')
record['restored'] = {'reference run': run(ref + ['--run-id', 'ref-1'])[1].get('status'), 'native run': run(nat + ['--run-id', 'nat-1'])[1].get('status'), 'legacy run': run(leg)[1].get('status')}
text = json.dumps(record, indent=1).replace(str(Path.home()), '~')
Path('/private/tmp/durable_policy_r1/parity/parity.json').write_text(text); print(text)
