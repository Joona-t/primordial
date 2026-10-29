# SPDX-License-Identifier: Apache-2.0
"""VAL-F-LOCK revalidation on BOTH engines (the binary applies the policy since simplicity_repair_1): new identity
without --lock refused before any file; verified lock accepted; tampered locks refused with no store; resume with and
without --lock; compile --lock; legacy --lock; concurrency; odd store paths."""
import json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import *

CASE = SCRATCH / 'lock'
shutil.rmtree(CASE, ignore_errors=True); CASE.mkdir()
LOCK = PKG / 'primordial.lock'
GOOD = '{"text": "a"}'
REM = LANG / 'examples/remembrance.prm'
GR = 'store.read,store.write,model.call,outbox.write'

def ref(run_id, store, *extra, lock=None, inputs=GOOD, interpreter=PY):
    a = ['run', 'main.prm'] + (['--lock', str(lock)] if lock else [])
    return a + ['--inputs', inputs, '--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json', *extra]

def nat(run_id, store, *extra, lock=None, inputs=GOOD):
    a = ['native'] + (['--lock', str(lock)] if lock else [])
    return a + ['--inputs', inputs, '--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json', *extra]

ENGINES = {'reference': ref, 'native': nat}
messages = {}
for engine, mk in ENGINES.items():
    d = CASE / f'L1-{engine}'; d.mkdir(); st = d / 's.sqlite'
    r = run(f'L1 {engine}: new identity, no --lock, fresh path', mk('r1', st), store=st, watch_dir=d, expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED', 'store_exists_after': False, 'dir_unchanged': True})
    messages[engine] = r['message']
    r = run(f'L2 {engine}: new identity with verified lock', mk('r1', st, lock=LOCK), store=st, expect={'returncode': 0, 'status': 'complete', 'store_exists_after': True})
    result = r['stdout_json']['result']
    check(f'L2 {engine}: result is an Artifact<Text> handle', isinstance(result, dict) and result.get('$opaque') == 'Artifact<Text>', result)
    r = run(f'L3 {engine}: resume without --lock', mk('r1', st), store=st, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True})
    check(f'L3 {engine}: identical artifact', r['stdout_json']['result'] == result)
    r = run(f'L3 {engine}: resume with --lock', mk('r1', st, lock=LOCK), store=st, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True})
    check(f'L3 {engine}: identical artifact (lock)', r['stdout_json']['result'] == result)
    other = nat if engine == 'reference' else ref
    r = run(f'L3 {engine}: the OTHER engine resumes the identity without --lock', other('r1', st), store=st, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True})
    check(f'L3 {engine}: cross-engine identical artifact', r['stdout_json']['result'] == result)
    run(f'L4 {engine}: existing store, new id, no --lock', mk('r2', st), store=st, expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED', 'bytes_unchanged': True, 'sidecars_after': []})
    run(f'L4 {engine}: existing store, new id, no --lock, other inputs', mk('r3', st, inputs='{"text": "zzz"}'), store=st, expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED', 'bytes_unchanged': True})
    run(f'L4 {engine}: resume with changed inputs, no --lock -> identity, not lock', mk('r1', st, inputs='{"text": "b"}'), store=st, expect={'returncode': 1, 'code': 'E_RUN_MISMATCH', 'bytes_unchanged': True})
    db = sqlite3.connect(st); ids = [x[0] for x in db.execute('SELECT id FROM g_runs')]; db.close()
    check(f'L4 {engine}: g_runs is exactly [r1]', ids == ['r1'], ids)
check('L1 both engines use one E_LOCK_REQUIRED message', messages['reference'] == messages['native'], messages)

# --- tampered locks on both engines ---
doc = json.loads(LOCK.read_text())
sys.path.insert(0, str(LANG))
from primordial.lockfile import canonical, sha256
def with_hash(d):
    d = {k: v for k, v in d.items() if k != 'lock_hash'}
    d['lock_hash'] = sha256(canonical(d).encode('utf-8'))
    return d
variants = {}
v = json.loads(json.dumps(doc)); v['modules']['util']['sha256'] = '1' * 64; variants['T1 module sha flipped, lock_hash stale'] = (canonical(v), 'E_LOCK_INVALID')
v = json.loads(json.dumps(doc)); v['lock_hash'] = '0' * 64; variants['T2 lock_hash zeroed'] = (canonical(v), 'E_LOCK_INVALID')
v = json.loads(json.dumps(doc)); v['modules']['util']['sha256'] = '1' * 64; variants['T3 module sha flipped, lock_hash RECOMPUTED'] = (canonical(with_hash(v)), None)
v = json.loads(json.dumps(doc)); v['closure_hash'] = '0' * 64; variants['T4 other closure, lock_hash recomputed'] = (canonical(with_hash(v)), 'E_LOCK_MISMATCH')
v = json.loads(json.dumps(doc)); v['schema'] = 'primordial-lock-0'; variants['T5 wrong schema'] = (canonical(v), 'E_LOCK_SCHEMA')
v = json.loads(json.dumps(doc)); v['extra'] = 1; variants['T6 extra top-level field, lock_hash recomputed'] = (canonical(with_hash(v)), None)
v = json.loads(json.dumps(doc)); v['entry'] = 'util'; variants['T7 entry renamed, lock_hash recomputed'] = (canonical(with_hash(v)), None)
v = json.loads(json.dumps(doc)); v['semantics'] = 'primordial-general-9'; variants['T8 semantics alien, lock_hash recomputed'] = (canonical(with_hash(v)), None)
v = json.loads(json.dumps(doc)); del v['modules']['util']; variants['T9 util module entry removed, lock_hash recomputed'] = (canonical(with_hash(v)), None)
variants['T10 empty file'] = ('', None)
variants['T11 {}'] = ('{}', None)
variants['T12 JSON array'] = ('[]', None)
variants['T13 2 MiB of JSON'] = (json.dumps({'schema': 'x' * (2 * 1048576)}), None)
tdir = CASE / 'tampered'; tdir.mkdir()
codes = {}
for i, (tag, (text, expected)) in enumerate(variants.items()):
    p = tdir / f't{i}.lock'; p.write_text(text)
    row = {}
    for engine, mk in ENGINES.items():
        d = tdir / f'{i}-{engine}'; d.mkdir(); st = d / 's.sqlite'
        exp = {'returncode': 1, 'store_exists_after': False, 'dir_unchanged': True}
        if expected: exp['code'] = expected
        r = run(f'{tag} [{engine}] new identity', mk('r1', st, lock=p), store=st, watch_dir=d, expect=exp)
        row[engine] = (r['code'], r['message'])
    codes[tag] = row
    check(f'{tag}: both engines refuse with one code', row['reference'][0] == row['native'][0] and row['reference'][0] not in (None, 'E_LOCK_REQUIRED') and row['reference'][0].startswith('E_LOCK_'), {k: v[0] for k, v in row.items()})
for tag in ('T14 missing lock path', 'T15 --lock /dev/null', 'T16 --lock is a directory'):
    row = {}
    for engine, mk in ENGINES.items():
        d = tdir / f'{tag.split()[0]}-{engine}'; d.mkdir(); st = d / 's.sqlite'
        lock = {'T14 missing lock path': d / 'absent.lock', 'T15 --lock /dev/null': Path('/dev/null'), 'T16 --lock is a directory': d}[tag]
        r = run(f'{tag} [{engine}]', mk('r1', st, lock=lock), store=st, expect={'returncode': 1, 'store_exists_after': False})
        row[engine] = (r['code'], r['message'])
    codes[tag] = row
    check(f'{tag}: both engines refuse with one E_LOCK_* code', row['reference'][0] == row['native'][0] and str(row['reference'][0]).startswith('E_LOCK_') and row['reference'][0] != 'E_LOCK_REQUIRED', {k: v[0] for k, v in row.items()})
RESULTS.append({'label': 'tampered lock code table', 'verdict': 'NOTE', 'detail': json.dumps({t: {k: v[0] for k, v in row.items()} for t, row in codes.items()})})

# --- edited module under a valid lock ---
util = PKG / 'util.prm'; original = util.read_text()
try:
    util.write_text(original.replace('"!"', '"?"'))
    d = CASE / 'edited'; d.mkdir(); st = d / 's.sqlite'
    run('M1 reference: module edited, valid lock, new identity', ref('r1', st, lock=LOCK), store=st, expect={'returncode': 1, 'code': 'E_LOCK_MISMATCH', 'store_exists_after': False})
    run('M2 reference: module edited, no lock, new identity', ref('r1', st), store=st, expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED', 'store_exists_after': False})
    r = run('M3 native: module edited on disk, valid lock (binary embeds its closure; documented: module bytes not re-read)', nat('r1', st, lock=LOCK), store=st, expect={'returncode': 0, 'status': 'complete'})
    run('M4 reference: module edited, resume r1 with lock', ref('r1', st, lock=LOCK), store=st, expect={'returncode': 1, 'code': 'E_LOCK_MISMATCH', 'bytes_unchanged': True})
    run('M5 reference: module edited, resume r1 without lock -> closure hash in identity', ref('r1', st), store=st, expect={'returncode': 1, 'code': 'E_RUN_MISMATCH', 'bytes_unchanged': True})
finally:
    util.write_text(original)
run('M6 reference: module restored, resume r1 without lock', ref('r1', CASE / 'edited' / 's.sqlite'), store=CASE / 'edited' / 's.sqlite', expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True})

# --- compile --lock ---
d = CASE / 'compile'; d.mkdir()
run('C1 compile --lock valid', ['compile', 'main.prm', '--lock', str(LOCK), '--output', str(d / 'ok-native')], expect={'returncode': 0, 'status': 'compiled'})
check('C1 binary exists', (d / 'ok-native').is_file())
run('C2 compile --lock tampered (T1)', ['compile', 'main.prm', '--lock', str(tdir / 't0.lock'), '--output', str(d / 'bad-native')], expect={'returncode': 1, 'code': 'E_LOCK_INVALID'})
check('C2 no binary written', not (d / 'bad-native').exists(), listing(d))
run('C3 compile --lock other closure (T4)', ['compile', 'main.prm', '--lock', str(tdir / 't3.lock'), '--output', str(d / 'bad2-native')], expect={'returncode': 1, 'code': 'E_LOCK_MISMATCH'})
check('C3 no binary written', not (d / 'bad2-native').exists(), listing(d))
run('C4 compile without lock (optional by decision)', ['compile', 'main.prm', '--output', str(d / 'nolock-native')], expect={'returncode': 0, 'status': 'compiled'})
run('C5 check without lock', ['check', 'main.prm'], expect={'returncode': 0, 'status': 'checked'})
run('C6 lock --update rewrites an identical lock (status)', ['lock', 'main.prm', '--output', str(d / 'again.lock')], expect={'returncode': 0})

# --- legacy workflows and odd store paths ---
d = CASE / 'legacy'; d.mkdir(); ls = d / 'legacy.sqlite'
run('G1 legacy run without lock mints (unchanged policy)', ['run', str(REM), '--store', str(ls), '--run-id', 'fresh', '--allow', GR, '--stop-after', '1'], cwd=d, store=ls, expect={'returncode': 0, 'status': 'paused'})
run('G2 legacy run --lock -> E_ARGUMENT', ['run', str(REM), '--lock', str(LOCK), '--store', str(ls), '--run-id', 'fresh2', '--allow', GR], cwd=d, store=ls, expect={'returncode': 1, 'code': 'E_ARGUMENT', 'bytes_unchanged': True})
for engine, mk in ENGINES.items():
    seed = d / f'seed-{engine}.sqlite'; shutil.copy(SEED, seed)
    run(f'G3 {engine}: legacy store, general program, new id, no lock', mk('n1', seed), store=seed, expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED', 'bytes_unchanged': True, 'sidecars_after': []})
    run(f'G3 {engine}: legacy store, general program, new id, with lock', mk('n1', seed, lock=LOCK), store=seed, expect={'returncode': 1, 'code': 'E_STORE_SCHEMA', 'bytes_unchanged': True, 'sidecars_after': []})
    dd = d / f'dir-{engine}'; dd.mkdir()
    run(f'G4 {engine}: store path is a directory, no lock', mk('n1', dd), watch_dir=d, expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED', 'dir_unchanged': True})
    r = run(f'G4 {engine}: store path is a directory, with lock', mk('n1', dd, lock=LOCK), watch_dir=d, expect={'returncode': 1, 'dir_unchanged': True})
    check(f'G4 {engine}: a diagnostic, no traceback', r['code'] is not None and 'Traceback' not in r['stderr'] and 'panicked' not in r['stderr'], (r['code'], r['stderr'][-200:]))
    dl = d / f'dangling-{engine}.sqlite'; dl.symlink_to(d / 'nowhere' / 'x.sqlite')
    run(f'G5 {engine}: dangling symlink store, no lock', mk('n1', dl), watch_dir=d, expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED', 'dir_unchanged': True})
    r = run(f'G5 {engine}: dangling symlink store, with lock', mk('n1', dl, lock=LOCK), watch_dir=d, expect={'returncode': 1, 'dir_unchanged': True})
    check(f'G5 {engine}: a diagnostic, no traceback', r['code'] is not None and 'Traceback' not in r['stderr'] and 'panicked' not in r['stderr'], (r['code'], r['stderr'][-200:]))
    ro = d / f'ro-{engine}'; ro.mkdir(); os.chmod(ro, 0o500)
    r = run(f'G6 {engine}: unwritable directory, with lock', mk('n1', ro / 's.sqlite', lock=LOCK), watch_dir=ro, expect={'returncode': 1, 'dir_unchanged': True})
    check(f'G6 {engine}: a diagnostic, no traceback', r['code'] is not None and 'Traceback' not in r['stderr'] and 'panicked' not in r['stderr'], (r['code'], r['stderr'][-200:]))
    os.chmod(ro, 0o700)
run('G7 native runtime-inspect --lock -> E_ARGUMENT', ['native', 'runtime-inspect', '--store', str(CASE / 'L1-native' / 's.sqlite'), '--run-id', 'r1', '--lock', str(LOCK)], expect={'returncode': 1, 'code': 'E_ARGUMENT'})
run('G7 reference runtime-inspect --lock -> argparse/E_ARGUMENT', ['runtime-inspect', '--store', str(CASE / 'L1-native' / 's.sqlite'), '--run-id', 'r1', '--lock', str(LOCK)], expect={'returncode': 2})
# hand-forged g_runs row for an id, no lock: the policy sees it as existing (pre-existing observation B10f)
fd = CASE / 'forged'; fd.mkdir(); fs = fd / 's.sqlite'
db = sqlite3.connect(fs); db.execute('CREATE TABLE g_runs (id TEXT PRIMARY KEY, identity TEXT NOT NULL, result TEXT)'); db.execute("INSERT INTO g_runs VALUES ('r1', '{}', NULL)"); db.commit(); db.close()
for engine, mk in ENGINES.items():
    r = run(f'G8 {engine}: hand-forged g_runs row, no lock', mk('r1', fs), store=fs)
    note(f'G8 {engine}', {'code': r['code'], 'bytes_unchanged': r['bytes_unchanged']})

# --- concurrency ---
def spawn(argv, cwd=PKG):
    cmd, forced = command_for(argv); env = env_for(forced)
    return subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
def collect(procs):
    outs = []
    for p in procs:
        so, se = p.communicate(timeout=600)
        try: o = json.loads(so)
        except ValueError: o = {'_raw': so[:200], '_err': se[-200:]}
        outs.append({'rc': p.returncode, 'status': o.get('status'), 'code': (o.get('diagnostic') or {}).get('code')})
    return outs
cd = CASE / 'conc'; cd.mkdir()
for engine, mk in ENGINES.items():
    st = cd / f'eight-{engine}.sqlite'
    outs = collect([spawn(mk(f'c{i}', st)) for i in range(8)])
    check(f'K1 {engine}: 8 concurrent lockless new ids all E_LOCK_REQUIRED, no file', all(o['code'] == 'E_LOCK_REQUIRED' for o in outs) and not st.exists(), outs)
    st = cd / f'eightlocked-{engine}.sqlite'
    outs = collect([spawn(mk(f'c{i}', st, lock=LOCK)) for i in range(8)])
    db = sqlite3.connect(st); n = db.execute('SELECT count(*) FROM g_runs').fetchone()[0]; db.close()
    check(f'K2 {engine}: 8 concurrent locked new ids -> 8 identities, all complete', all(o['status'] == 'complete' for o in outs) and n == 8, (outs, n))
st = cd / 'race.sqlite'
procs = [spawn(ref('one', st, lock=LOCK)), spawn(nat('one', st, lock=LOCK)), spawn(ref('one', st)), spawn(nat('one', st)), spawn(ref('one', st, lock=LOCK)), spawn(nat('one', st)), spawn(ref('one', st)), spawn(nat('one', st, lock=LOCK))]
outs = collect(procs)
db = sqlite3.connect(st); n = db.execute('SELECT count(*) FROM g_runs').fetchone()[0]; ids = [x[0] for x in db.execute('SELECT id FROM g_runs')]; db.close()
check('K3 8 racers (both engines, 4 locked, 4 lockless) for ONE id -> exactly one identity; each racer complete or E_LOCK_REQUIRED', n == 1 and ids == ['one'] and all(o['status'] == 'complete' or o['code'] == 'E_LOCK_REQUIRED' for o in outs) and any(o['status'] == 'complete' for o in outs), (outs, ids))
note('K3 raw', outs)
save('lock_results.json')
