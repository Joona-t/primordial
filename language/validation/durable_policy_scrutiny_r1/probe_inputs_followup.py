# SPDX-License-Identifier: Apache-2.0
"""O1 follow-up: a typed-input rejection mints an identity row; the corrected invocation is then refused. Both engines.
Also rechecks the concurrent lockless case with the right field and one O1 case under Python 3.15."""
import json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import *
CASE = SCRATCH / 'inputs_followup'; shutil.rmtree(CASE, ignore_errors=True); CASE.mkdir()
LOCK = PKG / 'primordial.lock'
def ref_run(run_id, store, inputs, lock=LOCK, interpreter=PY):
    return ['run', 'main.prm', '--lock', str(lock), '--inputs', inputs, '--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json']
def nat_run(run_id, store, inputs):
    return ['native', '--inputs', inputs, '--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json']
for engine in ('reference', 'native'):
    s = CASE / f'{engine}.sqlite'
    bad = nat_run('job', s, '{"text": 5}') if engine == 'native' else ref_run('job', s, '{"text": 5}')
    run(f'G1 {engine}: typed-input rejection on a fresh path', bad, store=s, expect={'returncode': 1, 'code': 'E_INPUT_TYPE', 'store_exists_after': False})
    good = nat_run('job', s, '{"text": "a"}') if engine == 'native' else ref_run('job', s, '{"text": "a"}')
    run(f'G1 {engine}: corrected inputs under the same run id', good, store=s, expect={'returncode': 0, 'status': 'complete'})
    print('   ->', RESULTS[-1]['code'], RESULTS[-1]['message'])
    if s.exists():
        db = sqlite3.connect(s); print('   g_runs:', db.execute('SELECT id, result FROM g_runs').fetchall(), 'events:', db.execute('SELECT count(*) FROM g_events').fetchone()); db.close()
# cross-engine: reference burns the id, native cannot use it either
s = CASE / 'cross.sqlite'
run('G2 reference typed-input rejection', ref_run('job', s, '{"text": 5}'), store=s, expect={'returncode': 1, 'code': 'E_INPUT_TYPE'})
run('G2 native with corrected inputs on the same id', nat_run('job', s, '{"text": "a"}'), store=s, expect={'returncode': 0, 'status': 'complete'})
print('   ->', RESULTS[-1]['code'])
# the same under Python 3.15 for one case each
s = CASE / 'py315.sqlite'
run('G3 py3.15 --fuel 0 fresh path', ref_run('x', s, '{"text": "a"}', interpreter=PY315) + ['--fuel', '0'], interpreter=PY315, store=s, expect={'returncode': 1, 'code': 'E_BUDGET', 'store_exists_after': False})
run('G3 py3.15 typed-input rejection fresh path', ref_run('x', s, '{"text": 5}', interpreter=PY315), interpreter=PY315, store=s, expect={'returncode': 1, 'code': 'E_INPUT_TYPE', 'store_exists_after': False})
# B11a recheck with the right field
sc = CASE / 'conc.sqlite'
env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH'}}; env['PYTHONPATH'] = str(LANG)
procs = [subprocess.Popen([PY, '-m', 'primordial', 'run', 'main.prm', '--inputs', '{"text": "a"}', '--store', str(sc), '--run-id', f'c{i}', '--capabilities', 'caps.json', '--json'], cwd=PKG, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for i in range(8)]
outs = [json.loads(p.communicate()[0]) for p in procs]
codes = [(o.get('diagnostic') or {}).get('code') for o in outs]
check('G4 8 concurrent lockless new identities all E_LOCK_REQUIRED', all(c == 'E_LOCK_REQUIRED' for c in codes), codes)
check('G4 no store file created', not sc.exists())
save('inputs_followup_results.json')
