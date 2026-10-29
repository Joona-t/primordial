# SPDX-License-Identifier: Apache-2.0
"""N2 revalidation: store-info on non-text store_meta/store_migrations values, plus semantics enforcement
of the same tampered stores on the legacy, general and native engines (no traceback anywhere, bytes unchanged)."""
import json, shutil, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import *

CASE = SCRATCH / 'storeinfo_n2'
shutil.rmtree(CASE, ignore_errors=True); CASE.mkdir()
REM = LANG / 'examples/remembrance.prm'
GR = 'store.read,store.write,model.call,outbox.write'

def fresh_migrated(name):
    st = CASE / name; shutil.copy(SEED, st)
    r = run(f'{name}: migrate meta-1', ['migrate', '--store', str(st), '--to', 'meta-1'], cwd=CASE, store=st, expect={'returncode': 0, 'status': 'migrated'})
    return st

def tamper(st, sql, params=()):
    db = sqlite3.connect(st); db.execute(sql, params); db.commit(); db.close()

def storeinfo(tag, st, expect_status='unknown'):
    r = run(f'{tag}: store-info', ['store-info', '--store', str(st)], cwd=CASE, store=st, expect={'returncode': 0, 'bytes_unchanged': True, 'sidecars_after': []})
    out = r['stdout_json'] or {}
    check(f'{tag}: no stderr, valid JSON, status={expect_status}, declared present', r['stderr'] == '' and isinstance(out, dict) and out.get('status') == expect_status and 'declared' in out,
          {'status': out.get('status'), 'declared': out.get('declared'), 'conflict': out.get('semantics_conflict'), 'stderr': r['stderr'][:200]})
    return out

def engines_refuse(tag, st, code='E_STORE_SEMANTICS'):
    # legacy engine (the store is a legacy store): run (resume) and inspect
    run(f'{tag}: legacy run', ['run', str(REM), '--store', str(st), '--run-id', 'remembrance', '--allow', GR], cwd=CASE, store=st, expect={'returncode': 1, 'code': code, 'bytes_unchanged': True, 'sidecars_after': []})
    run(f'{tag}: legacy inspect', ['inspect', '--store', str(st), '--run-id', 'remembrance'], cwd=CASE, store=st, expect={'returncode': 1, 'code': code, 'bytes_unchanged': True, 'sidecars_after': []})
    # general engines: user_version=1 wins -> E_STORE_SCHEMA (integer first), bytes unchanged
    run(f'{tag}: reference general run (resume attempt)', ['run', 'main.prm', '--inputs', '{"text": "a"}', '--store', str(st), '--run-id', 'x', '--capabilities', 'caps.json', '--lock', 'primordial.lock'], store=st, expect={'returncode': 1, 'code': 'E_STORE_SCHEMA', 'bytes_unchanged': True})
    run(f'{tag}: native general run', ['native', '--lock', 'primordial.lock', '--inputs', '{"text": "a"}', '--store', str(st), '--run-id', 'x', '--capabilities', 'caps.json'], store=st, expect={'returncode': 1, 'code': 'E_STORE_SCHEMA', 'bytes_unchanged': True})
    run(f'{tag}: migrate again', ['migrate', '--store', str(st), '--to', 'meta-1'], cwd=CASE, store=st, expect={'returncode': 1, 'code': code, 'bytes_unchanged': True})

# H1 BLOB semantics (the N2 case)
st = fresh_migrated('h1.sqlite'); tamper(st, "UPDATE store_meta SET value=CAST(value AS BLOB) WHERE key='semantics'")
out = storeinfo('H1 BLOB semantics', st)
check('H1 declared.semantics is {blob_hex} of the right bytes and semantics_conflict', out.get('declared', {}).get('semantics') == {'blob_hex': '302e312e30'} and out.get('semantics_conflict') is True, out.get('declared'))
engines_refuse('H1', st)
# H2 BLOB in store_migrations.backup_sha256 and backup
st = fresh_migrated('h2.sqlite'); tamper(st, "UPDATE store_migrations SET backup_sha256=CAST(backup_sha256 AS BLOB), backup=X'00ff'")
out = storeinfo('H2 BLOB migrations columns', st, expect_status='known')
check('H2 migrations rendered with blob_hex', out.get('migrations') and isinstance(out['migrations'][0].get('backup'), dict) and out['migrations'][0]['backup'] == {'blob_hex': '00ff'}, out.get('migrations'))
# H3 BLOB key
st = fresh_migrated('h3.sqlite'); tamper(st, "UPDATE store_meta SET key=CAST(key AS BLOB) WHERE key='migrated_by'")
out = storeinfo('H3 BLOB key', st, expect_status='known')
check('H3 blob key rendered as repr, no crash', any(k.startswith("b'") for k in out.get('declared', {})), list(out.get('declared', {})))
# H4 INTEGER semantics (table rebuilt without affinity), H5 REAL, H6 NULL
for tag, value, sqltype in (('H4 INTEGER 7', 7, 'INTEGER'), ('H5 REAL 1.5', 1.5, 'REAL'), ('H6 NULL', None, None)):
    st = fresh_migrated(tag.split()[0].lower() + '.sqlite')
    db = sqlite3.connect(st)
    db.executescript('CREATE TABLE sm2 (key TEXT PRIMARY KEY, value); INSERT INTO sm2 SELECT key, value FROM store_meta; DROP TABLE store_meta; ALTER TABLE sm2 RENAME TO store_meta;')
    db.execute("UPDATE store_meta SET value=? WHERE key='semantics'", (value,)); db.commit(); db.close()
    out = storeinfo(tag, st)
    check(f'{tag}: declared.semantics == {value!r} and conflict', out.get('declared', {}).get('semantics') == value and out.get('semantics_conflict') is True, out.get('declared'))
    engines_refuse(tag, st)
# H7 invalid UTF-8 TEXT (sqlite3 cannot decode it as str)
st = fresh_migrated('h7.sqlite'); tamper(st, "UPDATE store_meta SET value=CAST(X'ff00fe' AS TEXT) WHERE key='semantics'")
r = run('H7 invalid-UTF-8 TEXT semantics: store-info', ['store-info', '--store', str(st)], cwd=CASE, store=st)
note('H7 store-info outcome', {'rc': r['returncode'], 'code': r['code'], 'stderr_tail': r['stderr'][-400:], 'declared': (r['stdout_json'] or {}).get('declared')})
check('H7 store-info: no Python traceback on stderr', 'Traceback' not in r['stderr'], r['stderr'][-300:])
r1 = run('H7 legacy run', ['run', str(REM), '--store', str(st), '--run-id', 'remembrance', '--allow', GR], cwd=CASE, store=st, expect={'bytes_unchanged': True, 'returncode': 1})
check('H7 legacy run: a diagnostic, not a traceback', r1['code'] is not None and 'Traceback' not in r1['stderr'], {'code': r1['code'], 'stderr': r1['stderr'][-300:]})
r2 = run('H7 legacy inspect', ['inspect', '--store', str(st), '--run-id', 'remembrance'], cwd=CASE, store=st, expect={'bytes_unchanged': True, 'returncode': 1})
check('H7 legacy inspect: a diagnostic, not a traceback', r2['code'] is not None and 'Traceback' not in r2['stderr'], {'code': r2['code'], 'stderr': r2['stderr'][-300:]})
r3 = run('H7 migrate', ['migrate', '--store', str(st), '--to', 'meta-1'], cwd=CASE, store=st, expect={'bytes_unchanged': True, 'returncode': 1})
check('H7 migrate: a diagnostic, not a traceback', r3['code'] is not None and 'Traceback' not in r3['stderr'], {'code': r3['code'], 'stderr': r3['stderr'][-300:]})
# the same bytes on a GENERAL store so the native engine sees them
gs = CASE / 'g7.sqlite'
run('H7g mint a general store (reference, lock)', ['run', 'main.prm', '--lock', 'primordial.lock', '--inputs', '{"text": "a"}', '--store', str(gs), '--run-id', 'r1', '--capabilities', 'caps.json'], store=gs, expect={'returncode': 0, 'status': 'complete'})
run('H7g migrate', ['migrate', '--store', str(gs), '--to', 'meta-1'], cwd=CASE, store=gs, expect={'returncode': 0, 'status': 'migrated'})
tamper(gs, "UPDATE store_meta SET value=CAST(X'ff00fe' AS TEXT) WHERE key='semantics'")
r4 = run('H7g reference resume', ['run', 'main.prm', '--inputs', '{"text": "a"}', '--store', str(gs), '--run-id', 'r1', '--capabilities', 'caps.json'], store=gs, expect={'returncode': 1, 'bytes_unchanged': True})
r5 = run('H7g native resume', ['native', '--inputs', '{"text": "a"}', '--store', str(gs), '--run-id', 'r1', '--capabilities', 'caps.json'], store=gs, expect={'returncode': 1, 'bytes_unchanged': True})
r6 = run('H7g reference runtime-inspect', ['runtime-inspect', '--store', str(gs), '--run-id', 'r1'], store=gs, expect={'returncode': 1, 'bytes_unchanged': True})
r7 = run('H7g native runtime-inspect', ['native', 'runtime-inspect', '--store', str(gs), '--run-id', 'r1'], store=gs, expect={'returncode': 1, 'bytes_unchanged': True})
note('H7g codes reference/native run, inspect', [r4['code'], r5['code'], r6['code'], r7['code']])
check('H7g both engines refuse with a diagnostic and no traceback', all(x['code'] for x in (r4, r5, r6, r7)) and all('Traceback' not in x['stderr'] for x in (r4, r5, r6, r7)), [(x['code'], x['stderr'][-120:]) for x in (r4, r5, r6, r7)])
check('H7g engines agree on the code', r4['code'] == r5['code'] == r6['code'] == r7['code'], [r4['code'], r5['code'], r6['code'], r7['code']])
save('storeinfo_n2_results.json')
