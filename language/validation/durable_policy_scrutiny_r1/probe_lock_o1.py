# SPDX-License-Identifier: Apache-2.0
"""VAL-F-LOCK (lock-required new identities) and O1 (rejected arguments leave no store), both engines."""
import json, shutil, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import *

CASE = SCRATCH / 'lock_o1'
shutil.rmtree(CASE, ignore_errors=True); CASE.mkdir()
LOCK = PKG / 'primordial.lock'
INPUTS = '{"text": "a"}'

def ref_run(run_id, store, *extra, lock=None, inputs=INPUTS, interpreter=PY):
    args = ['run', 'main.prm']
    if lock: args += ['--lock', str(lock)]
    return args + ['--inputs', inputs, '--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json', *extra]

def nat_run(run_id, store, *extra, inputs=INPUTS):
    return ['native', '--inputs', inputs, '--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json', *extra]

# --- B1..B5: lock policy on the reference ---------------------------------------------
s = CASE / 'fresh.sqlite'
run('B1 new identity, no --lock, fresh path', ref_run('r1', s), store=s, watch_dir=CASE,
    expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED', 'store_exists_after': False})
check('B1 nothing at all created in the directory', listing(CASE) == [], listing(CASE))
run('B1b same under Python 3.15', ref_run('r1', s, interpreter=PY315), interpreter=PY315, store=s,
    expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED', 'store_exists_after': False})
r = run('B2 new identity with verified lock', ref_run('r1', s, lock=LOCK), store=s, expect={'returncode': 0, 'status': 'complete', 'store_exists_after': True})
RESULT = r['stdout_json']['result']
check('B2 result is an artifact ref', isinstance(RESULT, dict) and RESULT.get('$opaque') == 'Artifact<Text>', RESULT)
run('B4a resume existing id without --lock', ref_run('r1', s), store=s, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True})
check('B4a replay returns the identical result', RESULTS[-1]['stdout_json']['result'] == RESULT)
run('B4b resume existing id with --lock', ref_run('r1', s, lock=LOCK), store=s, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True})
run('B5 existing store, new id, no --lock', ref_run('r2', s), store=s, expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED', 'bytes_unchanged': True})
db = sqlite3.connect(s); rows = [x[0] for x in db.execute('SELECT id FROM g_runs ORDER BY id')]; db.close()
check('B5 g_runs holds only r1', rows == ['r1'], rows)
run('B5b existing store, new id, no --lock, different inputs', ref_run('r3', s, inputs='{"text": "zzz"}'), store=s, expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED', 'bytes_unchanged': True})
run('B5c resume existing id without lock but changed inputs -> identity check still applies', ref_run('r1', s, inputs='{"text": "b"}'), store=s, expect={'returncode': 1, 'bytes_unchanged': True})
check('B5c code is an identity code, not E_LOCK_REQUIRED', RESULTS[-1]['code'] not in (None, 'E_LOCK_REQUIRED'), RESULTS[-1]['code'])

# --- B3: tampered locks -----------------------------------------------------------------
lock_doc = json.loads(LOCK.read_text())
def tampered(name, mutate):
    doc = json.loads(json.dumps(lock_doc)); mutate(doc)
    p = CASE / name; p.write_text(json.dumps(doc, indent=1)); return p
def flip_hash(doc):
    m = doc['modules'] if isinstance(doc.get('modules'), dict) else None
    # find the first sha256-like string anywhere and flip a hex digit
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, str) and len(v) == 64 and all(c in '0123456789abcdef' for c in v):
                    o[k] = ('0' if v[0] != '0' else '1') + v[1:]; return True
                if walk(v): return True
        if isinstance(o, list):
            for v in o:
                if walk(v): return True
        return False
    walk(doc)
print('lock document keys:', sorted(lock_doc))
t1 = tampered('t1.lock', flip_hash)
s3 = CASE / 't.sqlite'
run('B3a tampered lock (flipped module hash), new identity', ref_run('r1', s3, lock=t1), store=s3, expect={'returncode': 1, 'store_exists_after': False})
check('B3a code is E_LOCK_*', str(RESULTS[-1]['code']).startswith('E_LOCK_') and RESULTS[-1]['code'] != 'E_LOCK_REQUIRED', RESULTS[-1]['code'])
t2 = tampered('t2.lock', lambda d: d.__setitem__('lock_hash', '0' * 64) if 'lock_hash' in d else d.__setitem__('_x', 1))
run('B3b tampered lock (lock_hash zeroed)', ref_run('r1', s3, lock=t2), store=s3, expect={'returncode': 1, 'store_exists_after': False})
check('B3b code is E_LOCK_*', str(RESULTS[-1]['code']).startswith('E_LOCK_') and RESULTS[-1]['code'] != 'E_LOCK_REQUIRED', RESULTS[-1]['code'])
t3 = CASE / 't3.lock'; t3.write_text('')
run('B3c empty lock file', ref_run('r1', s3, lock=t3), store=s3, expect={'returncode': 1, 'store_exists_after': False})
run('B3d missing lock path', ref_run('r1', s3, lock=CASE / 'nope.lock'), store=s3, expect={'returncode': 1, 'store_exists_after': False})
run('B3e --lock /dev/null', ref_run('r1', s3, lock=Path('/dev/null')), store=s3, expect={'returncode': 1, 'store_exists_after': False})
t4 = CASE / 't4.lock'; t4.write_text('{}')
run('B3f lock is an empty JSON object', ref_run('r1', s3, lock=t4), store=s3, expect={'returncode': 1, 'store_exists_after': False})
# module edited under a valid lock
util = PKG / 'util.prm'; original = util.read_text()
util.write_text(original.replace('"!"', '"?"'))
run('B3g module edited, valid lock, new identity', ref_run('r1', s3, lock=LOCK), store=s3, expect={'returncode': 1, 'code': 'E_LOCK_MISMATCH', 'store_exists_after': False})
run('B3h module edited, valid lock, RESUME of r1', ref_run('r1', s, lock=LOCK), store=s, expect={'returncode': 1, 'code': 'E_LOCK_MISMATCH', 'bytes_unchanged': True})
run('B3i module edited, no lock, resume r1 -> identity check (closure hash) applies', ref_run('r1', s), store=s, expect={'returncode': 1, 'bytes_unchanged': True})
check('B3i code is not E_LOCK_REQUIRED', RESULTS[-1]['code'] != 'E_LOCK_REQUIRED', RESULTS[-1]['code'])
util.write_text(original)
check('B3 scratch dir has no store after all tampered-lock attempts', not s3.exists(), listing(CASE))

# lock for a different entry program (same root) must not open the door
other = CASE / 'otherpkg'; other.mkdir()
(other / 'main.prm').write_text('module main; task main(text: Text) -> Text effects [] { return text; }')
run('B3j lock created for a different program', ['lock', 'main.prm', '--output', str(CASE / 'other.lock')], cwd=other, expect={'returncode': 0})
run('B3k new identity with a lock belonging to another program', ref_run('r1', s3, lock=CASE / 'other.lock'), store=s3, expect={'returncode': 1, 'store_exists_after': False})
check('B3k code is E_LOCK_*', str(RESULTS[-1]['code']).startswith('E_LOCK_') and RESULTS[-1]['code'] != 'E_LOCK_REQUIRED', RESULTS[-1]['code'])

# --- B6/B7: compile, check, pure run -----------------------------------------------------
run('B6a compile --lock (valid)', ['compile', 'main.prm', '--lock', str(LOCK), '--output', str(CASE / 'bin-locked')], expect={'returncode': 0, 'status': 'compiled'})
run('B6b compile --lock (tampered)', ['compile', 'main.prm', '--lock', str(t1), '--output', str(CASE / 'bin-tampered')], expect={'returncode': 1})
check('B6b no binary written', not (CASE / 'bin-tampered').exists())
run('B6c compile without lock still allowed', ['compile', 'main.prm', '--output', str(CASE / 'bin-nolock')], expect={'returncode': 0, 'status': 'compiled'})
run('B7a check without lock', ['check', 'main.prm'], expect={'returncode': 0, 'status': 'checked'})
run('B7b pure run without store needs no lock', ['run', 'main.prm', '--inputs', INPUTS], expect={'returncode': 1})
check('B7b pure run of an effectful task is E_PERMISSION-ish, not E_LOCK_REQUIRED', RESULTS[-1]['code'] != 'E_LOCK_REQUIRED', RESULTS[-1]['code'])
(other / 'caps.json').write_text('{}')
run('B7c pure run (effect-free program) without lock completes', ['run', 'main.prm', '--inputs', INPUTS], cwd=other, expect={'returncode': 0, 'status': 'complete'})

# --- B8: legacy workflow unchanged; --lock stays E_ARGUMENT -----------------------------
leg = CASE / 'legacy.sqlite'
LEG = str(LANG / 'examples' / 'remembrance.prm')
run('B8a legacy run mints without lock (unchanged by decision)', ['run', LEG, '--store', str(leg), '--run-id', 'leg', '--allow', 'store.read,store.write,model.call,outbox.write'], store=leg, expect={'returncode': 0, 'store_exists_after': True})
run('B8b legacy run with --lock is E_ARGUMENT', ['run', LEG, '--lock', str(LOCK), '--store', str(CASE / 'legacy2.sqlite'), '--run-id', 'leg', '--allow', 'store.read'], store=CASE / 'legacy2.sqlite', expect={'returncode': 1, 'code': 'E_ARGUMENT', 'store_exists_after': False})

# --- B9: native binary mints without any lock (documented non-enforcement) --------------
sn = CASE / 'native.sqlite'
run('B9 native binary mints a new identity with no lock (documented)', nat_run('n1', sn), store=sn, expect={'returncode': 0, 'status': 'complete', 'store_exists_after': True})
check('B9 native result equals reference result for same program/input', RESULTS[-1]['stdout_json']['result'] == RESULT)

# --- B10: odd store paths under the policy ------------------------------------------------
d = CASE / 'adir'; d.mkdir()
run('B10a store path is a directory, no lock', ref_run('r1', d), expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED'})
run('B10b store path is a directory, with lock', ref_run('r1', d, lock=LOCK), expect={'returncode': 1})
check('B10b directory store with lock is E_HOST_IO and not a traceback', RESULTS[-1]['code'] == 'E_HOST_IO' and not RESULTS[-1]['stderr'], RESULTS[-1]['code'])
run('B10c legacy store, general program, new id, no lock', ref_run('r1', leg), store=leg, expect={'returncode': 1, 'bytes_unchanged': True})
print('   B10c code:', RESULTS[-1]['code'])
run('B10d legacy store, general program, new id, with lock', ref_run('r1', leg, lock=LOCK), store=leg, expect={'returncode': 1, 'code': 'E_STORE_SCHEMA', 'bytes_unchanged': True})
dangling = CASE / 'dangling.sqlite'; dangling.symlink_to(CASE / 'absent-target.sqlite')
run('B10e store is a dangling symlink, no lock', ref_run('r1', dangling), expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED'})
check('B10e symlink target not created', not (CASE / 'absent-target.sqlite').exists())
# forged g_runs row: a store with a g_runs table and a row for r9 but written by hand
forged = CASE / 'forged.sqlite'
db = sqlite3.connect(forged); db.execute('CREATE TABLE g_runs (id TEXT PRIMARY KEY, identity TEXT NOT NULL, result TEXT)'); db.execute("INSERT INTO g_runs VALUES ('r9','{}',NULL)"); db.execute('PRAGMA user_version=2'); db.commit(); db.close()
run('B10f hand-forged g_runs row, no lock: policy says existing, identity check must still reject', ref_run('r9', forged), store=forged, expect={'returncode': 1, 'bytes_unchanged': True})
print('   B10f code:', RESULTS[-1]['code'])

# --- B11: concurrency: 8 simultaneous new identities without lock -> no file --------------
import subprocess, os
from harness import RESULTS
sc = CASE / 'conc.sqlite'
env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH'}}; env['PYTHONPATH'] = str(LANG)
procs = [subprocess.Popen([PY, '-m', 'primordial', *ref_run(f'c{i}', sc), '--json'], cwd=PKG, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for i in range(8)]
outs = [json.loads(p.communicate()[0]) for p in procs]
check('B11a 8 concurrent lockless new identities all E_LOCK_REQUIRED', all(o.get('diagnostic') == 'E_LOCK_REQUIRED' for o in outs), [o.get('diagnostic') for o in outs])
check('B11a no store file created', not sc.exists())
procs = [subprocess.Popen([PY, '-m', 'primordial', *ref_run(f'c{i}', sc, lock=LOCK), '--json'], cwd=PKG, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for i in range(8)]
outs = [json.loads(p.communicate()[0]) for p in procs]
check('B11b 8 concurrent locked new identities all complete', all(o.get('status') == 'complete' for o in outs), [(o.get('status'), o.get('diagnostic')) for o in outs])
db = sqlite3.connect(sc); n = db.execute('SELECT count(*) FROM g_runs').fetchone()[0]; db.close()
check('B11b exactly 8 identities', n == 8, n)
# race: lockless minting of the SAME id while a locked run creates it (TOCTOU window)
sc2 = CASE / 'race.sqlite'
procs = [subprocess.Popen([PY, '-m', 'primordial', *ref_run('same', sc2, lock=(LOCK if i % 2 == 0 else None)), '--json'], cwd=PKG, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for i in range(10)]
outs = [json.loads(p.communicate()[0]) for p in procs]
codes = [(o.get('status'), o.get('diagnostic')) for o in outs]
print('   B11c race codes:', codes)
db = sqlite3.connect(sc2); n = db.execute('SELECT count(*) FROM g_runs').fetchone()[0]; db.close()
check('B11c one identity minted; lockless runners either refused or resumed the already-minted identity', n == 1 and all(c[0] == 'complete' or c[1] in ('E_LOCK_REQUIRED',) for c in codes), (n, codes))

# --- C: O1 rejected arguments leave no store, both engines ------------------------------
for engine in ('reference', 'native'):
    for label, extra, expect_code in (('--fuel 0', ['--fuel', '0'], 'E_BUDGET'), ('--fuel -3', ['--fuel', '-3'], 'E_BUDGET'),
                                       ('--depth-limit 0', ['--depth-limit', '0'], 'E_BUDGET'), ('--depth-limit 257', ['--depth-limit', '257'], 'E_BUDGET'),
                                       ('--depth-limit -1', ['--depth-limit', '-1'], 'E_BUDGET'), ('--run-id "bad id"', [], 'E_RUN_ID')):
        sx = CASE / f'o1-{engine}-{abs(hash(label))}.sqlite'
        rid = 'bad id' if 'run-id' in label else 'o1'
        argv = nat_run(rid, sx, *extra) if engine == 'native' else ref_run(rid, sx, *extra, lock=LOCK)
        run(f'C {engine} fresh path {label}', argv, store=sx, expect={'returncode': 1, 'code': expect_code, 'store_exists_after': False})
    # malformed / mistyped inputs on a fresh path
    for label, inputs in (('--inputs not JSON', '{nope'), ('--inputs wrong type', '{"text": 5}'), ('--inputs unknown field', '{"text": "a", "extra": 1}'),
                          ('--inputs missing field', '{}'), ('--inputs array', '[]'), ('--inputs NaN', '{"text": NaN}')):
        sx = CASE / f'o1-{engine}-{abs(hash(label))}.sqlite'
        argv = nat_run('o1', sx, inputs=inputs) if engine == 'native' else ref_run('o1', sx, inputs=inputs, lock=LOCK)
        run(f'C {engine} fresh path {label}', argv, store=sx, expect={'returncode': 1, 'store_exists_after': False})
        if sx.exists():
            db = sqlite3.connect(sx); rows = db.execute('SELECT id, identity FROM g_runs').fetchall() if db.execute("SELECT name FROM sqlite_master WHERE name='g_runs'").fetchone() else []; db.close()
            print('   store created; g_runs rows:', rows)
    # existing store: bytes unchanged
    sx = CASE / f'o1-existing-{engine}.sqlite'
    argv0 = nat_run('ok', sx) if engine == 'native' else ref_run('ok', sx, lock=LOCK)
    run(f'C {engine} existing store: seed run', argv0, store=sx, expect={'returncode': 0, 'status': 'complete'})
    for label, extra in (('--fuel 0', ['--fuel', '0']), ('--depth-limit 257', ['--depth-limit', '257'])):
        argv = nat_run('o1b', sx, *extra) if engine == 'native' else ref_run('o1b', sx, *extra, lock=LOCK)
        run(f'C {engine} existing store, new id {label}', argv, store=sx, expect={'returncode': 1, 'code': 'E_BUDGET', 'bytes_unchanged': True})
        argv = nat_run('ok', sx, *extra) if engine == 'native' else ref_run('ok', sx, *extra, lock=LOCK)
        run(f'C {engine} existing store, resume ok {label}', argv, store=sx, expect={'returncode': 1, 'code': 'E_BUDGET', 'bytes_unchanged': True})

save('lock_o1_results.json')
