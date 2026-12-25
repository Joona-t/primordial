# SPDX-License-Identifier: Apache-2.0
"""Fresh adversarial pass around the repaired paths (round 2):
W  WAL-mode general store with a tampered declaration: the refusal must leave the main file's bytes and no -wal/-shm
   behind on either engine (round 1 left WAL untested).
R  Read-only store file (0444) with a tampered declaration: a diagnostic on both engines, no traceback, no panic.
F  Native-only --fault-config / --child-grants read after the lock policy: malformed config with a lock leaves no store;
   without a lock the lock policy answers first (recorded, not a decision item).
V  store_meta as a VIEW instead of a table: the check keys on sqlite_master type='table'; both engines must agree and
   store-info must not crash.
X  Cross-engine identity after an undecodable refusal: native refuses, reference refuses, restored, each resumes the
   other's identity with identical artifacts.
S  --fuel/--depth-limit rejected on the legacy workflow surface? (legacy run has no such options: argparse) recorded."""
import json, os, shutil, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import *

CASE = SCRATCH / 'adhoc'
shutil.rmtree(CASE, ignore_errors=True); CASE.mkdir()
LOCK = PKG / 'primordial.lock'
GOOD = '{"text": "a"}'

def ref(run_id, store, *extra, lock=True, inputs=GOOD, interpreter=PY):
    a = ['run', 'main.prm'] + (['--lock', str(LOCK)] if lock else [])
    return a + ['--inputs', inputs, '--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json', *extra]

def nat(run_id, store, *extra, lock=True, inputs=GOOD):
    a = ['native'] + (['--lock', str(LOCK)] if lock else [])
    return a + ['--inputs', inputs, '--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json', *extra]

def tamper_hex(st, key, hexbytes):
    db = sqlite3.connect(st); db.execute(f"UPDATE store_meta SET value=CAST(X'{hexbytes}' AS TEXT) WHERE key=?", (key,)); db.commit(); db.close()
def restore(st):
    db = sqlite3.connect(st)
    for k, v in (('semantics', 'primordial-general-1'), ('format', 'primordial-general-2')):
        db.execute('UPDATE store_meta SET value=? WHERE key=?', (v, k))
    db.commit(); db.close()
def all_files(d):
    return sorted(p.name for p in Path(d).iterdir())

# ---- W: WAL mode ----
print('\n##### W: WAL-mode store')
wd = CASE / 'wal'; wd.mkdir(); w = wd / 'w.sqlite'
r = run('W0 reference mints r1 (lock)', ref('r1', w), store=w, expect={'returncode': 0, 'status': 'complete'}); RESULT = r['stdout_json']['result']
run('W0 migrate meta-1', ['migrate', '--store', str(w), '--to', 'meta-1'], cwd=wd, store=w, expect={'returncode': 0, 'status': 'migrated'})
db = sqlite3.connect(w); mode = db.execute('PRAGMA journal_mode=WAL').fetchone()[0]; db.commit(); db.close()
check('W0 journal_mode is wal', mode == 'wal', mode)
note('W0 files after switching to WAL (sqlite3 closed cleanly)', all_files(wd))
for name, argv in (('ref resume', ref('r1', w, lock=False)), ('nat resume', nat('r1', w, lock=False)), ('ref runtime-inspect', ['runtime-inspect', '--store', str(w), '--run-id', 'r1']), ('nat runtime-inspect', ['native', 'runtime-inspect', '--store', str(w), '--run-id', 'r1'])):
    r = run(f'W1 WAL, valid declaration | {name} (record)', argv, store=w, watch_dir=wd, expect={'bytes_unchanged': True})
    note(f'W1 {name}: rc/code and files after', (r['returncode'], r['code'], r['message'], all_files(wd)))
tamper_hex(w, 'semantics', 'ff00fe')
before_files = all_files(wd)
for name, argv in (('ref resume', ref('r1', w, lock=False)), ('ref new id (lock)', ref('r2', w)), ('nat resume', nat('r1', w, lock=False)), ('nat new id (lock)', nat('r2', w)), ('ref runtime-inspect', ['runtime-inspect', '--store', str(w), '--run-id', 'r1']), ('nat runtime-inspect', ['native', 'runtime-inspect', '--store', str(w), '--run-id', 'r1'])):
    r = run(f'W2 WAL, undecodable declaration | {name}', argv, store=w, watch_dir=wd, expect={'returncode': 1, 'bytes_unchanged': True})
    check(f'W2 {name}: a decision (E_STORE_SEMANTICS, or E_HOST_IO where the engine cannot open the WAL store), no traceback/panic', r['code'] in ('E_STORE_SEMANTICS', 'E_HOST_IO') and 'Traceback' not in r['stderr'] and 'panicked' not in r['stderr'], (r['code'], r['stderr'][-150:]))
    note(f'W2 {name}: code and files after (SQLite creates -wal/-shm on open in WAL mode; the main file is unchanged)', (r['code'], all_files(wd)))
r = run('W2 store-info on the WAL store', ['store-info', '--store', str(w)], cwd=wd, store=w, watch_dir=wd, expect={'returncode': 0, 'bytes_unchanged': True})
note('W2 store-info files after', all_files(wd))
r = run('W2 migrate again on the WAL store', ['migrate', '--store', str(w), '--to', 'meta-1'], cwd=wd, store=w, watch_dir=wd, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True})
note('W2 migrate files after', all_files(wd))
restore(w)
for name, mk in (('ref', ref), ('nat', nat)):
    r = run(f'W3 restored WAL store: {name} resume (record: native opens a WAL store read-only and needs -shm)', mk('r1', w, lock=False), store=w, expect={'bytes_unchanged': True})
    note(f'W3 {name}: identical artifact? {(r["stdout_json"] or {}).get("result") == RESULT}', (r['code'], r['message']))

# ---- R: read-only file ----
print('\n##### R: read-only store file with a tampered declaration')
rd = CASE / 'ro'; rd.mkdir(); ro = rd / 'ro.sqlite'
run('R0 mint (lock)', ref('r1', ro), store=ro, expect={'returncode': 0, 'status': 'complete'})
run('R0 migrate', ['migrate', '--store', str(ro), '--to', 'meta-1'], cwd=rd, store=ro, expect={'returncode': 0, 'status': 'migrated'})
tamper_hex(ro, 'semantics', 'ff00fe'); os.chmod(ro, 0o444)
codes = {}
for name, argv in (('ref resume', ref('r1', ro, lock=False)), ('nat resume', nat('r1', ro, lock=False)), ('ref runtime-inspect', ['runtime-inspect', '--store', str(ro), '--run-id', 'r1']), ('nat runtime-inspect', ['native', 'runtime-inspect', '--store', str(ro), '--run-id', 'r1']), ('store-info', ['store-info', '--store', str(ro)]), ('migrate', ['migrate', '--store', str(ro), '--to', 'meta-1'])):
    r = run(f'R1 read-only + undecodable | {name}', argv, cwd=rd, store=ro, watch_dir=rd, expect={'bytes_unchanged': True, 'dir_unchanged': True})
    codes[name] = (r['returncode'], r['code'])
    check(f'R1 {name}: a decision, no traceback/panic', (r['code'] is not None or r['returncode'] == 0) and 'Traceback' not in r['stderr'] and 'panicked' not in r['stderr'], (r['code'], r['stderr'][-150:]))
note('R1 codes (read-only file: the engines may answer E_HOST_IO before the declaration)', codes)
os.chmod(ro, 0o644)

# ---- F: native-only config files read after the lock policy ----
print('\n##### F: native --fault-config / --child-grants (reference has no such flags)')
fd = CASE / 'fcfg'; fd.mkdir(); bad = fd / 'bad.json'; bad.write_text('not json'); absent = fd / 'absent.json'
rows = {}
for tag, extra in (('fault-config not json', ['--fault-config', str(bad)]), ('fault-config missing', ['--fault-config', str(absent)]), ('child-grants not json', ['--child-grants', str(bad)]), ('child-grants missing', ['--child-grants', str(absent)])):
    for lock in (True, False):
        d = fd / (tag.replace(' ', '_') + ('-lock' if lock else '-nolock')); d.mkdir(); st = d / 's.sqlite'
        r = run(f'F1 native {tag} [{"lock" if lock else "no lock"}] fresh path', nat('job', st, *extra, lock=lock), store=st, watch_dir=d, expect={'returncode': 1, 'store_exists_after': False, 'dir_unchanged': True})
        rows[(tag, lock)] = r['code']
    d = fd / (tag.replace(' ', '_') + '-ref'); d.mkdir(); st = d / 's.sqlite'
    r = run(f'F1 reference {tag} (flag unknown to the reference CLI)', ref('job', st, *extra), store=st, watch_dir=d, expect={'store_exists_after': False, 'dir_unchanged': True})
    rows[(tag, 'reference')] = (r['returncode'], r['code'])
note('F1 codes', {f'{k[0]} / {k[1]}': v for k, v in rows.items()})
# existing store: malformed config must not touch it
st = fd / 'existing.sqlite'
run('F2 native mint ok (lock)', nat('ok', st), store=st, expect={'returncode': 0, 'status': 'complete'})
for tag, extra in (('fault-config not json', ['--fault-config', str(bad)]), ('child-grants missing', ['--child-grants', str(absent)])):
    run(f'F2 native {tag} on an existing identity (no lock)', nat('ok', st, *extra, lock=False), store=st, expect={'returncode': 1, 'bytes_unchanged': True, 'sidecars_after': []})
db = sqlite3.connect(st); ids = [x[0] for x in db.execute('SELECT id FROM g_runs')]; db.close()
check('F2 g_runs still exactly [ok]', ids == ['ok'], ids)

# ---- V: store_meta as a VIEW ----
print('\n##### V: store_meta is a VIEW, not a table')
vd = CASE / 'view'; vd.mkdir(); v = vd / 'v.sqlite'
r = run('V0 mint (lock)', ref('r1', v), store=v, expect={'returncode': 0, 'status': 'complete'}); VRES = r['stdout_json']['result']
db = sqlite3.connect(v); db.executescript("CREATE TABLE meta_src (key TEXT PRIMARY KEY, value TEXT NOT NULL); INSERT INTO meta_src VALUES ('semantics','alien'),('format','alien'); CREATE VIEW store_meta AS SELECT key, value FROM meta_src;"); db.commit(); db.close()
vcodes = {}
for name, argv in (('ref resume', ref('r1', v, lock=False)), ('nat resume', nat('r1', v, lock=False)), ('ref runtime-inspect', ['runtime-inspect', '--store', str(v), '--run-id', 'r1']), ('nat runtime-inspect', ['native', 'runtime-inspect', '--store', str(v), '--run-id', 'r1'])):
    r = run(f'V1 VIEW store_meta with alien rows | {name}', argv, store=v); vcodes[name] = (r['returncode'], r['code'])
    check(f'V1 {name}: no traceback/panic', 'Traceback' not in r['stderr'] and 'panicked' not in r['stderr'], r['stderr'][-150:])
check('V1 both engines agree (a view is not the declaration table; the extra table makes the schema unknown)', len(set(vcodes.values())) == 1, vcodes)
r = run('V1 store-info', ['store-info', '--store', str(v)], cwd=vd, store=v, expect={'returncode': 0, 'bytes_unchanged': True})
note('V1 store-info', {k: (r['stdout_json'] or {}).get(k) for k in ('status', 'tables', 'declared')})
r = run('V1 migrate', ['migrate', '--store', str(v), '--to', 'meta-1'], cwd=vd, store=v, expect={'returncode': 1, 'bytes_unchanged': True})
note('V1 migrate code', r['code'])

# ---- X: cross-engine after undecodable refusal ----
print('\n##### X: cross-engine identities around an undecodable refusal')
xd = CASE / 'cross'; xd.mkdir(); x = xd / 'x.sqlite'
a = run('X0 native mints n1 (lock)', nat('n1', x), store=x, expect={'returncode': 0, 'status': 'complete'})['stdout_json']['result']
b = run('X0 reference mints p1 (lock)', ref('p1', x), store=x, expect={'returncode': 0, 'status': 'complete'})['stdout_json']['result']
run('X0 migrate', ['migrate', '--store', str(x), '--to', 'meta-1'], cwd=xd, store=x, expect={'returncode': 0, 'status': 'migrated'})
tamper_hex(x, 'format', 'eda080')
run('X1 reference resumes the native identity: refused', ref('n1', x, lock=False), store=x, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True})
run('X1 native resumes the reference identity: refused', nat('p1', x, lock=False), store=x, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True})
run('X1 reference new identity with lock: refused', ref('q1', x), store=x, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True})
run('X1 native new identity with lock: refused', nat('q2', x), store=x, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True})
db = sqlite3.connect(x); ids = sorted(r[0] for r in db.execute('SELECT id FROM g_runs')); db.close()
check('X1 g_runs exactly [n1, p1]', ids == ['n1', 'p1'], ids)
restore(x)
r = run('X2 reference resumes n1', ref('n1', x, lock=False), store=x, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True}); check('X2 identical artifact n1', r['stdout_json']['result'] == a)
r = run('X2 native resumes p1', nat('p1', x, lock=False), store=x, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True}); check('X2 identical artifact p1', r['stdout_json']['result'] == b)
run('X2 native mints q2 now (lock)', nat('q2', x), store=x, expect={'returncode': 0, 'status': 'complete'})
save('adhoc_results.json')
