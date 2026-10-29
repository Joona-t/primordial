# SPDX-License-Identifier: Apache-2.0
"""Store semantics enforcement revalidation (owner decision): a migrated store whose store_meta is edited to foreign values
or to the OTHER engine's valid values is refused by the legacy runtime, the reference general runtime and a fresh native
binary with one code and unchanged bytes; restored, it opens again. Compact re-run of the earlier lane's D1/D3 matrix."""
import json, shutil, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import *

CASE = SCRATCH / 'semantics'
shutil.rmtree(CASE, ignore_errors=True); CASE.mkdir()
LOCK = PKG / 'primordial.lock'
GOOD = '{"text": "a"}'
REM = LANG / 'examples/remembrance.prm'
GR = 'store.read,store.write,model.call,outbox.write'
receipt = CASE / 'receipt.json'; receipt.write_text(json.dumps({'receipt_id': 'r', 'intent': {}, 'text': 't', 'evidence': {'kind': 'operator-observation'}}))

def tamper(st, key, value, blob=False):
    db = sqlite3.connect(st)
    db.execute(f"UPDATE store_meta SET value={'CAST(? AS BLOB)' if blob else '?'} WHERE key=?", (value, key)); db.commit(); db.close()

# --- general store written by both engines ---
g = CASE / 'g.sqlite'
r1 = run('S0 reference mints ref-1 (lock)', ['run', 'main.prm', '--lock', str(LOCK), '--inputs', GOOD, '--store', str(g), '--run-id', 'ref-1', '--capabilities', 'caps.json'], store=g, expect={'returncode': 0, 'status': 'complete'})
r2 = run('S0 native mints nat-1 (lock)', ['native', '--lock', str(LOCK), '--inputs', GOOD, '--store', str(g), '--run-id', 'nat-1', '--capabilities', 'caps.json'], store=g, expect={'returncode': 0, 'status': 'complete'})
check('S0 same artifact on both engines', r1['stdout_json']['result'] == r2['stdout_json']['result'])
RESULT = r1['stdout_json']['result']
r = run('S0 migrate meta-1', ['migrate', '--store', str(g), '--to', 'meta-1'], cwd=CASE, store=g, expect={'returncode': 0, 'status': 'migrated'})
check('S0 declares general-2 / general-1', (r['stdout_json']['format'], r['stdout_json']['semantics']) == ('primordial-general-2', 'primordial-general-1'))
GOOD_META = {'semantics': 'primordial-general-1', 'format': 'primordial-general-2'}

SURFACES = {
    'ref run resume': lambda: ['run', 'main.prm', '--inputs', GOOD, '--store', str(g), '--run-id', 'ref-1', '--capabilities', 'caps.json'],
    'ref run new id (lock)': lambda: ['run', 'main.prm', '--lock', str(LOCK), '--inputs', GOOD, '--store', str(g), '--run-id', 'ref-9', '--capabilities', 'caps.json'],
    'ref runtime-inspect': lambda: ['runtime-inspect', '--store', str(g), '--run-id', 'ref-1'],
    'ref reconcile': lambda: ['reconcile', '--store', str(g), '--run-id', 'ref-1', '--address', 'a', '--receipt', str(receipt), '--attest'],
    'nat run resume': lambda: ['native', '--inputs', GOOD, '--store', str(g), '--run-id', 'nat-1', '--capabilities', 'caps.json'],
    'nat run new id (lock)': lambda: ['native', '--lock', str(LOCK), '--inputs', GOOD, '--store', str(g), '--run-id', 'nat-9', '--capabilities', 'caps.json'],
    'nat runtime-inspect': lambda: ['native', 'runtime-inspect', '--store', str(g), '--run-id', 'nat-1'],
    'nat reconcile': lambda: ['native', 'reconcile', '--store', str(g), '--run-id', 'nat-1', '--address', 'a', '--receipt', str(receipt), '--attest'],
    'legacy run on the general store': lambda: ['run', str(REM), '--store', str(g), '--run-id', 'remembrance', '--allow', GR],
    'legacy inspect on the general store': lambda: ['inspect', '--store', str(g), '--run-id', 'remembrance'],
    'migrate again': lambda: ['migrate', '--store', str(g), '--to', 'meta-1'],
}
def positive_controls(tag):
    r = run(f'{tag} control: ref resume', SURFACES['ref run resume'](), store=g, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True}); check(f'{tag} control artifact', r['stdout_json']['result'] == RESULT)
    r = run(f'{tag} control: nat resume', SURFACES['nat run resume'](), store=g, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True}); check(f'{tag} control artifact (native)', r['stdout_json']['result'] == RESULT)
    run(f'{tag} control: ref runtime-inspect', SURFACES['ref runtime-inspect'](), store=g, expect={'returncode': 0, 'bytes_unchanged': True})
    run(f'{tag} control: nat runtime-inspect', SURFACES['nat runtime-inspect'](), store=g, expect={'returncode': 0, 'bytes_unchanged': True})
positive_controls('S1')
TAMPERINGS = [
    ('D1a semantics alien', 'semantics', 'alien-semantics-9', False),
    ('D1b semantics = legacy engine value 0.1.0', 'semantics', '0.1.0', False),
    ('D1c format = legacy engine value primordial-core-1', 'format', 'primordial-core-1', False),
    ('D1d format alien', 'format', 'alien-format', False),
    ('D1e semantics case variant', 'semantics', 'Primordial-General-1', False),
    ('D1f semantics trailing space', 'semantics', 'primordial-general-1 ', False),
    ('D1g semantics empty', 'semantics', '', False),
    ('D1i semantics Cyrillic homoglyph', 'semantics', 'primordiаl-general-1', False),
    ('D1l semantics BLOB of the right bytes', 'semantics', 'primordial-general-1', True),
]
for tag, key, value, blob in TAMPERINGS:
    tamper(g, key, value, blob)
    before = sha(g); obs = {}
    for name, mk in SURFACES.items():
        exp = {'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True, 'sidecars_after': []}
        r = run(f'{tag} | {name}', mk(), store=g, cwd=CASE if name.startswith(('legacy', 'migrate')) else PKG, expect=exp)
        obs[name] = (r['code'], r['message'])
    engine_msgs = {k: v[1] for k, v in obs.items() if k.startswith(('ref run', 'nat run', 'ref runtime', 'nat runtime', 'ref reconcile', 'nat reconcile'))}
    check(f'{tag}: reference and native messages word-for-word identical', len(set(engine_msgs.values())) == 1 or blob, engine_msgs if len(set(engine_msgs.values())) != 1 else 'identical')
    db = sqlite3.connect(g); ids = sorted(x[0] for x in db.execute('SELECT id FROM g_runs')); db.close()
    check(f'{tag}: no identity minted, bytes unchanged', ids == ['nat-1', 'ref-1'] and sha(g) == before, ids)
    r = run(f'{tag} | store-info still describes', ['store-info', '--store', str(g)], cwd=CASE, store=g, expect={'returncode': 0, 'bytes_unchanged': True})
    check(f'{tag}: store-info status unknown + semantics_conflict', (r['stdout_json'] or {}).get('status') == 'unknown' and (r['stdout_json'] or {}).get('semantics_conflict') is True, {k: (r['stdout_json'] or {}).get(k) for k in ('status', 'semantics_conflict', 'declared')})
    for k, v in GOOD_META.items(): tamper(g, k, v)
positive_controls('S2 after restore')
# D1t: semantics row deleted -> engines open (design: missing row passes), migrate refuses
db = sqlite3.connect(g); db.execute("DELETE FROM store_meta WHERE key='semantics'"); db.commit(); db.close()
run('D1t semantics row deleted: ref resume opens', SURFACES['ref run resume'](), store=g, expect={'returncode': 0, 'status': 'complete'})
run('D1t semantics row deleted: nat resume opens', SURFACES['nat run resume'](), store=g, expect={'returncode': 0, 'status': 'complete'})
run('D1t semantics row deleted: migrate refuses', SURFACES['migrate again'](), store=g, cwd=CASE, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True})
db = sqlite3.connect(g); db.execute("INSERT INTO store_meta VALUES ('semantics', 'primordial-general-1')"); db.commit(); db.close()
# user_version first
db = sqlite3.connect(g); db.execute("UPDATE store_meta SET value='alien' WHERE key='semantics'"); db.execute('PRAGMA user_version=7'); db.commit(); db.close()
for name in ('ref run resume', 'nat run resume', 'ref runtime-inspect', 'nat runtime-inspect'):
    run(f'D1q user_version=7 + alien | {name}', SURFACES[name](), store=g, expect={'returncode': 1, 'code': 'E_STORE_SCHEMA', 'bytes_unchanged': True, 'sidecars_after': []})
db = sqlite3.connect(g); db.execute("UPDATE store_meta SET value='primordial-general-1' WHERE key='semantics'"); db.execute('PRAGMA user_version=2'); db.commit(); db.close()
positive_controls('S3 after version restore')

# --- legacy fixture migrated, then declared as the general engine / alien ---
l = CASE / 'legacy.sqlite'; shutil.copy(SEED, l)
run('T0 legacy migrate meta-1', ['migrate', '--store', str(l), '--to', 'meta-1'], cwd=CASE, store=l, expect={'returncode': 0, 'status': 'migrated'})
base = run('T0 legacy inspect baseline', ['inspect', '--store', str(l), '--run-id', 'remembrance'], cwd=CASE, store=l, expect={'returncode': 0, 'bytes_unchanged': True})['stdout_json']
LSURF = {
    'legacy run resume': lambda: ['run', str(REM), '--store', str(l), '--run-id', 'remembrance', '--allow', GR],
    'legacy run new id': lambda: ['run', str(REM), '--store', str(l), '--run-id', 'another', '--allow', GR, '--stop-after', '1'],
    'legacy inspect': lambda: ['inspect', '--store', str(l), '--run-id', 'remembrance'],
}
for tag, key, value in (('T1 semantics = general engine value', 'semantics', 'primordial-general-1'), ('T2 format = general engine value', 'format', 'primordial-general-2'), ('T3 semantics alien', 'semantics', 'alien-semantics-9'), ('T4 format alien', 'format', 'alien')):
    tamper(l, key, value)
    for name, mk in LSURF.items():
        run(f'{tag} | {name}', mk(), store=l, cwd=CASE, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True, 'sidecars_after': []})
    run(f'{tag} | ref general run (lock)', ['run', 'main.prm', '--lock', str(LOCK), '--inputs', GOOD, '--store', str(l), '--run-id', 'x', '--capabilities', 'caps.json'], store=l, expect={'returncode': 1, 'code': 'E_STORE_SCHEMA', 'bytes_unchanged': True, 'sidecars_after': []})
    run(f'{tag} | nat general run (lock)', ['native', '--lock', str(LOCK), '--inputs', GOOD, '--store', str(l), '--run-id', 'x', '--capabilities', 'caps.json'], store=l, expect={'returncode': 1, 'code': 'E_STORE_SCHEMA', 'bytes_unchanged': True, 'sidecars_after': []})
    run(f'{tag} | nat runtime-inspect', ['native', 'runtime-inspect', '--store', str(l), '--run-id', 'remembrance'], store=l, expect={'returncode': 1, 'code': 'E_STORE_SCHEMA', 'bytes_unchanged': True})
    tamper(l, 'semantics', '0.1.0'); tamper(l, 'format', 'primordial-core-1')
r = run('T5 restored legacy inspect equals baseline', ['inspect', '--store', str(l), '--run-id', 'remembrance'], cwd=CASE, store=l, expect={'returncode': 0, 'bytes_unchanged': True})
check('T5 inspect identical to baseline', r['stdout_json'] == base)
run('T6 restored legacy run resumes (paused)', LSURF['legacy run resume'](), store=l, cwd=CASE, expect={'returncode': 0, 'status': 'paused'})
save('semantics_results.json')
