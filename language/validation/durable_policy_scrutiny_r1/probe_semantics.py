# SPDX-License-Identifier: Apache-2.0
"""VAL-F-MIGRATION / VAL-E-REPLAY: declared store_meta semantics enforced by reference, legacy and native engines.
Own stores, own tamperings; every refusal must leave bytes unchanged and no sidecar; codes compared across engines."""
import json, shutil, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import *

CASE = SCRATCH / 'semantics'
shutil.rmtree(CASE, ignore_errors=True); CASE.mkdir()
LOCK = PKG / 'primordial.lock'
G = CASE / 'g.sqlite'
RECEIPT = CASE / 'receipt.json'
RECEIPT.write_text(json.dumps({'receipt_id': 'r', 'intent': {}, 'text': 't', 'evidence': {'kind': 'operator-observation'}}))
SEED = LANG / 'tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite'
LEG_PRM = str(LANG / 'examples/remembrance.prm')
LEG_GRANTS = 'store.read,store.write,model.call,outbox.write'

def ref_run(run_id, store, lock=None):
    a = ['run', 'main.prm'] + (['--lock', str(lock)] if lock else [])
    return a + ['--inputs', '{"text": "a"}', '--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json']
def nat_run(run_id, store):
    return ['native', '--inputs', '{"text": "a"}', '--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json']
def surfaces_general(store, tag, expect_code, expect_unchanged=True):
    exp = {'returncode': 1, 'code': expect_code, 'bytes_unchanged': expect_unchanged, 'sidecars_after': []}
    out = {}
    out['ref run resume'] = run(f'{tag} ref run resume', ref_run('ref-1', store), store=store, expect=exp)
    out['ref run new+lock'] = run(f'{tag} ref run new id with lock', ref_run('ref-2', store, LOCK), store=store, expect=exp)
    out['ref run new nolock'] = run(f'{tag} ref run new id without lock', ref_run('ref-3', store), store=store, expect={'returncode': 1, 'bytes_unchanged': True, 'sidecars_after': []})
    out['ref runtime-inspect'] = run(f'{tag} ref runtime-inspect', ['runtime-inspect', '--store', str(store), '--run-id', 'ref-1'], store=store, expect=exp)
    out['ref reconcile'] = run(f'{tag} ref reconcile', ['reconcile', '--store', str(store), '--run-id', 'ref-1', '--address', 'a', '--receipt', str(RECEIPT), '--attest'], store=store, expect=exp)
    out['ref migrate'] = run(f'{tag} ref migrate meta-1 again', ['migrate', '--store', str(store), '--to', 'meta-1'], store=store, expect={'returncode': 1, 'bytes_unchanged': True})
    out['ref store-info'] = run(f'{tag} ref store-info (read-only describe)', ['store-info', '--store', str(store)], store=store, expect={'returncode': 0, 'bytes_unchanged': True})
    out['nat run resume'] = run(f'{tag} native run resume', nat_run('nat-1', store), store=store, expect=exp)
    out['nat run new'] = run(f'{tag} native run new id', nat_run('nat-2', store), store=store, expect=exp)
    out['nat runtime-inspect'] = run(f'{tag} native runtime-inspect', ['native', 'runtime-inspect', '--store', str(store), '--run-id', 'nat-1'], store=store, expect=exp)
    out['nat reconcile'] = run(f'{tag} native reconcile', ['native', 'reconcile', '--store', str(store), '--run-id', 'nat-1', '--address', 'a', '--receipt', str(RECEIPT), '--attest'], store=store, expect=exp)
    ref_codes = {k: v['code'] for k, v in out.items() if k.startswith('ref run') or k in ('ref runtime-inspect', 'ref reconcile')}
    nat_codes = {k: v['code'] for k, v in out.items() if k.startswith('nat')}
    check(f'{tag} codes agree across engines', len(set(ref_codes.values()) | set(nat_codes.values())) == 1, {**ref_codes, **nat_codes})
    msgs = {out['ref run resume']['message'], out['nat run resume']['message'], out['ref runtime-inspect']['message'], out['nat runtime-inspect']['message']}
    check(f'{tag} message text identical on both engines', len(msgs) == 1, msgs)
    return out

def set_meta(store, key, value, raw_sql=None):
    db = sqlite3.connect(store)
    if raw_sql: db.executescript(raw_sql)
    else: db.execute('UPDATE store_meta SET value=? WHERE key=?', (value, key))
    db.commit(); db.close()
def snapshot(store):
    return Path(store).read_bytes()
def restore(store, blob):
    Path(store).write_bytes(blob)

# ---- setup: general store written by both engines, migrated -------------------------------
r = run('D0 ref run ref-1 (lock)', ref_run('ref-1', G, LOCK), store=G, expect={'returncode': 0, 'status': 'complete'})
RESULT = r['stdout_json']['result']
n = run('D0 native run nat-1', nat_run('nat-1', G), store=G, expect={'returncode': 0, 'status': 'complete'})
check('D0 same artifact on both engines', n['stdout_json']['result'] == RESULT)
m = run('D0 migrate meta-1', ['migrate', '--store', str(G), '--to', 'meta-1'], store=G, expect={'returncode': 0, 'status': 'migrated'})
check('D0 migration declares general format/semantics', (m['stdout_json'].get('format'), m['stdout_json'].get('semantics')) == ('primordial-general-2', 'primordial-general-1'), m['stdout_json'])
db = sqlite3.connect(G); META = dict(db.execute('SELECT key, value FROM store_meta')); UV = db.execute('PRAGMA user_version').fetchone()[0]; db.close()
print('   store_meta:', META, 'user_version', UV)
check('D0 user_version unchanged by migration', UV == 2)
# positive controls after migration
run('D0+ ref resume after migration', ref_run('ref-1', G), store=G, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True})
run('D0+ native resume after migration', nat_run('nat-1', G), store=G, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True})
run('D0+ ref runtime-inspect', ['runtime-inspect', '--store', str(G), '--run-id', 'ref-1'], store=G, expect={'returncode': 0, 'bytes_unchanged': True})
run('D0+ native runtime-inspect', ['native', 'runtime-inspect', '--store', str(G), '--run-id', 'nat-1'], store=G, expect={'returncode': 0, 'bytes_unchanged': True})
run('D0+ ref reconcile reaches the store (E_RECEIPT_IDENTITY)', ['reconcile', '--store', str(G), '--run-id', 'ref-1', '--address', 'a', '--receipt', str(RECEIPT), '--attest'], store=G, expect={'returncode': 1, 'code': 'E_RECEIPT_IDENTITY', 'bytes_unchanged': True})
run('D0+ native reconcile reaches the store', ['native', 'reconcile', '--store', str(G), '--run-id', 'nat-1', '--address', 'a', '--receipt', str(RECEIPT), '--attest'], store=G, expect={'returncode': 1, 'code': 'E_RECEIPT_IDENTITY', 'bytes_unchanged': True})
GOOD = snapshot(G)

# ---- D1: tampered declarations on the general store ---------------------------------------
TAMPERS = [
    ('D1a semantics=alien', 'semantics', 'alien-semantics-9', 'E_STORE_SEMANTICS'),
    ('D1b semantics=0.1.0 (legacy value)', 'semantics', '0.1.0', 'E_STORE_SEMANTICS'),
    ('D1c format=primordial-core-1 (legacy value)', 'format', 'primordial-core-1', 'E_STORE_SEMANTICS'),
    ('D1d format=alien', 'format', 'alien-format', 'E_STORE_SEMANTICS'),
    ('D1e semantics case-changed', 'semantics', 'Primordial-General-1', 'E_STORE_SEMANTICS'),
    ('D1f semantics trailing space', 'semantics', 'primordial-general-1 ', 'E_STORE_SEMANTICS'),
    ('D1g semantics empty string', 'semantics', '', 'E_STORE_SEMANTICS'),
    ('D1h semantics with NUL suffix', 'semantics', 'primordial-general-1\x00', 'E_STORE_SEMANTICS'),
    ('D1i semantics unicode homoglyph (Cyrillic a)', 'semantics', 'primordiаl-general-1', 'E_STORE_SEMANTICS'),
    ('D1j semantics integer 7 (TEXT affinity -> text 7)', 'semantics', 7, 'E_STORE_SEMANTICS'),
]
for tag, key, value, code in TAMPERS:
    set_meta(G, key, value)
    surfaces_general(G, tag, code)
    restore(G, GOOD)
    run(f'{tag} restored -> ref resumes', ref_run('ref-1', G), store=G, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True})
# both keys wrong at once: which key is named? both engines must agree
set_meta(G, 'semantics', 'x'); set_meta(G, 'format', 'y')
surfaces_general(G, 'D1k both format and semantics alien', 'E_STORE_SEMANTICS'); restore(G, GOOD)
# non-text values
set_meta(G, None, None, "UPDATE store_meta SET value=CAST('primordial-general-1' AS BLOB) WHERE key='semantics'")
db = sqlite3.connect(G); print('   typeof semantics:', db.execute("SELECT typeof(value) FROM store_meta WHERE key='semantics'").fetchone()); db.close()
surfaces_general(G, 'D1l semantics as BLOB of the right bytes', 'E_STORE_SEMANTICS'); restore(G, GOOD)
set_meta(G, None, None, "CREATE TABLE sm2 (key TEXT, value); INSERT INTO sm2 SELECT key, value FROM store_meta; DROP TABLE store_meta; ALTER TABLE sm2 RENAME TO store_meta; UPDATE store_meta SET value=NULL WHERE key='semantics'")
surfaces_general(G, 'D1m semantics NULL (rebuilt table)', 'E_STORE_SEMANTICS'); restore(G, GOOD)
set_meta(G, None, None, "CREATE TABLE sm2 (key TEXT, value); INSERT INTO sm2 SELECT key, value FROM store_meta; DROP TABLE store_meta; ALTER TABLE sm2 RENAME TO store_meta; UPDATE store_meta SET value=7 WHERE key='semantics'")
surfaces_general(G, 'D1n semantics INTEGER 7 (no affinity)', 'E_STORE_SEMANTICS'); restore(G, GOOD)
set_meta(G, None, None, "CREATE TABLE sm2 (key TEXT, value TEXT); INSERT INTO sm2 SELECT key, value FROM store_meta; DROP TABLE store_meta; ALTER TABLE sm2 RENAME TO store_meta; INSERT INTO store_meta VALUES ('semantics','alien-dup')")
surfaces_general(G, 'D1o duplicate semantics rows (one right, one alien)', 'E_STORE_SEMANTICS'); restore(G, GOOD)
# malformed store_meta: wrong column names -> both engines must fail without mutation; codes compared
set_meta(G, None, None, "CREATE TABLE sm2 (k TEXT, v TEXT); INSERT INTO sm2 SELECT key, value FROM store_meta; DROP TABLE store_meta; ALTER TABLE sm2 RENAME TO store_meta")
o = surfaces_general(G, 'D1p store_meta with foreign columns', None)
print('   D1p codes:', {k: v['code'] for k, v in o.items()}); restore(G, GOOD)
# user_version first: integer 1 plus alien declaration
set_meta(G, 'semantics', 'alien'); set_meta(G, None, None, 'PRAGMA user_version=1')
UV1 = snapshot(G)
for label, argv in (('ref run', ref_run('ref-1', G)), ('ref runtime-inspect', ['runtime-inspect', '--store', str(G), '--run-id', 'ref-1']), ('native run', nat_run('nat-1', G)), ('native runtime-inspect', ['native', 'runtime-inspect', '--store', str(G), '--run-id', 'nat-1'])):
    run(f'D1q user_version=1 + alien semantics: {label}', argv, store=G, expect={'returncode': 1, 'code': 'E_STORE_SCHEMA', 'bytes_unchanged': True, 'sidecars_after': []})
# legacy engine on a general store carrying user_version 1 and the general declaration: must be refused by declaration, not create legacy tables
set_meta(G, 'semantics', 'primordial-general-1')
run('D1r legacy run on general store with user_version=1 and general declaration', ['run', LEG_PRM, '--store', str(G), '--run-id', 'remembrance', '--allow', LEG_GRANTS], store=G, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True, 'sidecars_after': []})
run('D1r legacy inspect likewise', ['inspect', '--store', str(G), '--run-id', 'remembrance'], store=G, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True})
restore(G, GOOD)
# rows the check ignores (observations)
set_meta(G, 'schema', '7')
run('D1s schema row edited to 7: ref resume (observation: not checked)', ref_run('ref-1', G), store=G, expect={'returncode': 0, 'bytes_unchanged': True}); restore(G, GOOD)
set_meta(G, None, None, "DELETE FROM store_meta WHERE key='semantics'")
run('D1t semantics row deleted: ref resume (design: missing row passes)', ref_run('ref-1', G), store=G, expect={'returncode': 0, 'bytes_unchanged': True})
run('D1t semantics row deleted: native resume', nat_run('nat-1', G), store=G, expect={'returncode': 0, 'bytes_unchanged': True})
run('D1t semantics row deleted: migrate refuses', ['migrate', '--store', str(G), '--to', 'meta-1'], store=G, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True}); restore(G, GOOD)
set_meta(G, None, None, "DROP TABLE store_meta; CREATE VIEW store_meta AS SELECT 'semantics' AS key, 'alien' AS value")
run('D1u store_meta is a VIEW declaring alien: ref resume', ref_run('ref-1', G), store=G, expect={'returncode': 0, 'bytes_unchanged': True})
run('D1u store_meta is a VIEW declaring alien: native resume', nat_run('nat-1', G), store=G, expect={'returncode': 0, 'bytes_unchanged': True}); restore(G, GOOD)

# ---- D2: WAL-mode tampered store ----------------------------------------------------------
W = CASE / 'wal.sqlite'; shutil.copy(G, W)
db = sqlite3.connect(W); db.execute('PRAGMA journal_mode=WAL'); db.execute("UPDATE store_meta SET value='alien' WHERE key='semantics'"); db.commit(); db.close()
print('   WAL sidecars after setup close:', sidecars(W))
for label, argv in (('ref run', ref_run('ref-1', W)), ('ref runtime-inspect', ['runtime-inspect', '--store', str(W), '--run-id', 'ref-1']), ('native run', nat_run('nat-1', W)), ('native runtime-inspect', ['native', 'runtime-inspect', '--store', str(W), '--run-id', 'nat-1'])):
    run(f'D2 WAL-mode alien store: {label}', argv, store=W, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True, 'sidecars_after': []})

# ---- D3: legacy fixture migrated and tampered ----------------------------------------------
L = CASE / 'leg.sqlite'; shutil.copy(SEED, L)
check('D3 fixture copy SHA matches receipt', sha(L) == 'bffc5f60461f4f9e13da14244064e1f21992b08c48120e69c012fc7083f85380', sha(L))
m = run('D3 migrate legacy meta-1', ['migrate', '--store', str(L), '--to', 'meta-1'], store=L, expect={'returncode': 0, 'status': 'migrated'})
check('D3 legacy declaration', (m['stdout_json'].get('format'), m['stdout_json'].get('semantics')) == ('primordial-core-1', '0.1.0'), m['stdout_json'])
run('D3+ legacy inspect after migration', ['inspect', '--store', str(L), '--run-id', 'remembrance'], store=L, expect={'returncode': 0, 'bytes_unchanged': True})
LGOOD = snapshot(L)
for tag, key, value in (('D3a semantics=general', 'semantics', 'primordial-general-1'), ('D3b format=general', 'format', 'primordial-general-2'), ('D3c semantics=alien', 'semantics', 'alien-semantics-9'), ('D3d format=alien', 'format', 'alien')):
    set_meta(L, key, value)
    run(f'{tag}: legacy run (resume)', ['run', LEG_PRM, '--store', str(L), '--run-id', 'remembrance', '--allow', LEG_GRANTS], store=L, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True, 'sidecars_after': []})
    run(f'{tag}: legacy run (new id)', ['run', LEG_PRM, '--store', str(L), '--run-id', 'other', '--allow', LEG_GRANTS], store=L, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True})
    run(f'{tag}: legacy inspect', ['inspect', '--store', str(L), '--run-id', 'remembrance'], store=L, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True})
    run(f'{tag}: general ref run (integer first)', ref_run('x', L, LOCK), store=L, expect={'returncode': 1, 'code': 'E_STORE_SCHEMA', 'bytes_unchanged': True})
    run(f'{tag}: native run (integer first)', nat_run('x', L), store=L, expect={'returncode': 1, 'code': 'E_STORE_SCHEMA', 'bytes_unchanged': True})
    run(f'{tag}: store-info still describes', ['store-info', '--store', str(L)], store=L, expect={'returncode': 0, 'bytes_unchanged': True})
    restore(L, LGOOD)
# legacy store forged completely to look general (user_version 2 + general declarations): observation
set_meta(L, 'semantics', 'primordial-general-1'); set_meta(L, 'format', 'primordial-general-2'); set_meta(L, None, None, 'PRAGMA user_version=2')
run('D3e legacy store forged as general (uv=2 + general declaration): ref run new id', ref_run('x', L, LOCK), store=L, expect={'returncode': 1})
print('   D3e code:', RESULTS[-1]['code'], 'bytes_unchanged', RESULTS[-1]['bytes_unchanged'])
run('D3e ... native run', nat_run('x', L), store=L, expect={'returncode': 1})
print('   D3e native code:', RESULTS[-1]['code'], 'bytes_unchanged', RESULTS[-1]['bytes_unchanged'])
restore(L, LGOOD)
run('D3 restored legacy resumes', ['run', LEG_PRM, '--store', str(L), '--run-id', 'remembrance', '--allow', LEG_GRANTS], store=L, expect={'returncode': 0})
print('   D3 resume status:', RESULTS[-1]['status'], RESULTS[-1]['stdout_json'])
save('semantics_results.json')
