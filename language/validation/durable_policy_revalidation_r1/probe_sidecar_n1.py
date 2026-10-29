# SPDX-License-Identifier: Apache-2.0
"""N1 / D5 revalidation: folded sidecar names, interruption, vanishing backup, concurrent migrations.
One fresh copy of the committed seed per spelling. Every refusal must leave the seed bytes and an empty directory."""
import json, os, shutil, sqlite3, subprocess, sys, threading, unicodedata
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import *

CASE = SCRATCH / 'sidecar_n1'
shutil.rmtree(CASE, ignore_errors=True); CASE.mkdir()
check('F0 committed seed fixture has the recorded SHA-256', sha(SEED) == SEED_SHA, sha(SEED))
probe = CASE / 'CaseProbe.txt'; probe.write_text('x')
check('F0 volume is case-insensitive', (CASE / 'caseprobe.txt').exists()); probe.unlink()
nfc = CASE / unicodedata.normalize('NFC', 'nörm.txt'); nfc.write_text('x')
check('F0 volume is normalization-insensitive', (CASE / unicodedata.normalize('NFD', 'nörm.txt')).exists()); nfc.unlink()
NFC = lambda s: unicodedata.normalize('NFC', s)
NFD = lambda s: unicodedata.normalize('NFD', s)

def trial(tag, store_name, backup_rel, *, refused=True, dir_name=None, cwd_rel=False, interpreter=PY):
    d = CASE / tag.split()[0]; d.mkdir()
    store = d / store_name; shutil.copy(SEED, store)
    store_arg = str(store) if dir_name is None else str(d.parent / dir_name / store_name)
    backup = backup_rel if os.path.isabs(backup_rel) else str(d / backup_rel)
    if cwd_rel:
        backup = backup_rel
    exp = {'returncode': 1, 'code': 'E_MIGRATION_BACKUP', 'bytes_unchanged': True, 'sidecars_after': [], 'dir_unchanged': True} if refused else {'returncode': 0, 'status': 'migrated'}
    r = run(tag, ['migrate', '--store', store_arg, '--to', 'meta-1', '--backup', backup], cwd=d, store=store, watch_dir=d, expect=exp, interpreter=interpreter)
    db = sqlite3.connect(store); tables = [x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    rows = db.execute('SELECT name, backup, backup_sha256 FROM store_migrations').fetchall() if 'store_migrations' in tables else None; db.close()
    if refused:
        check(f'{tag}: seed bytes, no receipt row, no store_meta, directory only holds the store',
              sha(store) == SEED_SHA and rows is None and 'store_meta' not in tables and listing(d) == [store_name],
              {'tables': tables, 'rows': rows, 'files': listing(d), 'message': r['message']})
    else:
        bp = Path(r['stdout_json']['backup']) if r['stdout_json'] and 'backup' in r['stdout_json'] else None
        check(f'{tag}: migrated, receipt row names an existing backup with the recorded hash',
              rows is not None and bp is not None and bp.is_file() and sha(bp) == r['stdout_json']['backup_sha256'] and sha(store) != SEED_SHA,
              {'rows': rows, 'files': listing(d)})
    return r

# --- the spellings that reopened D5 (N1) ---
trial('F1a --backup S.SQLITE-journal', 's.sqlite', 'S.SQLITE-journal')
trial('F1b --backup s.sqlite-JOURNAL', 's.sqlite', 's.sqlite-JOURNAL')
trial('F1c --backup s.sqlite-Journal', 's.sqlite', 's.sqlite-Journal')
trial('F1d --backup S.sqlite-wal', 's.sqlite', 'S.sqlite-wal')
trial('F1e --backup s.sqlite-WAL', 's.sqlite', 's.sqlite-WAL')
trial('F1f --backup s.SQLITE-shm', 's.sqlite', 's.SQLITE-shm')
trial('F1g --backup s.sqlite-SHM', 's.sqlite', 's.sqlite-SHM')
trial('F1h --backup S.SQLITE-JOURNAL under Python 3.15', 's.sqlite', 'S.SQLITE-JOURNAL', interpreter=PY315)
trial('F2a NFC store, NFD backup + -journal', NFC('café.sqlite'), NFD('café.sqlite') + '-journal')
trial('F2b NFC store, NFD backup + -wal', NFC('café.sqlite'), NFD('café.sqlite') + '-wal')
trial('F2c NFC store, NFD backup + -shm', NFC('café.sqlite'), NFD('café.sqlite') + '-shm')
trial('F2d NFD store, NFC backup + -journal', NFD('café.sqlite'), NFC('café.sqlite') + '-journal')
trial('F2e NFD store spelled with upper-case + -WAL', NFD('café.sqlite'), NFC('CAFÉ.sqlite') + '-WAL')
# --- fresh adversarial spellings ---
trial('F3a exact -journal (control)', 's.sqlite', 's.sqlite-journal')
trial('F3b exact -wal (control)', 's.sqlite', 's.sqlite-wal')
trial('F3c exact -shm (control)', 's.sqlite', 's.sqlite-shm')
trial('F3d relative ./s.sqlite-journal from the store directory', 's.sqlite', './s.sqlite-journal', cwd_rel=True)
trial('F3e relative ../F3e/S.SQLITE-journal', 's.sqlite', '../F3e/S.SQLITE-journal', cwd_rel=True)
# upper-cased directory component in the backup path (APFS folds directory names too)
d = CASE / 'F3f'; d.mkdir(); st = d / 's.sqlite'; shutil.copy(SEED, st)
r = run('F3f backup path spells the DIRECTORY in upper case: .../F3F/s.sqlite-journal', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(CASE / 'F3F' / 's.sqlite-journal')], cwd=d, store=st, watch_dir=d,
        expect={'returncode': 1, 'code': 'E_MIGRATION_BACKUP', 'bytes_unchanged': True, 'dir_unchanged': True})
check('F3f seed bytes and directory unchanged', sha(st) == SEED_SHA and listing(d) == ['s.sqlite'], listing(d))
# store through a symlink, backup at the REAL file's folded sidecar name
d = CASE / 'F3g'; d.mkdir(); real = d / 'real.sqlite'; shutil.copy(SEED, real); link = d / 'link.sqlite'; link.symlink_to(real)
r = run('F3g store via symlink, --backup REAL.SQLITE-journal (folded real-name sidecar)', ['migrate', '--store', str(link), '--to', 'meta-1', '--backup', str(d / 'REAL.SQLITE-journal')], cwd=d, store=real, watch_dir=d,
        expect={'returncode': 1, 'code': 'E_MIGRATION_BACKUP', 'bytes_unchanged': True, 'dir_unchanged': True})
check('F3g seed bytes', sha(real) == SEED_SHA and listing(d) == ['link.sqlite', 'real.sqlite'], listing(d))
# backup through a symlinked DIRECTORY that points at the store's directory, folded name
d = CASE / 'F3h'; d.mkdir(); st = d / 's.sqlite'; shutil.copy(SEED, st); (CASE / 'F3h-alias').symlink_to(d)
r = run('F3h backup via symlinked directory alias + S.sqlite-WAL', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(CASE / 'F3h-alias' / 'S.sqlite-WAL')], cwd=d, store=st, watch_dir=d,
        expect={'returncode': 1, 'code': 'E_MIGRATION_BACKUP', 'bytes_unchanged': True, 'dir_unchanged': True})
check('F3h seed bytes', sha(st) == SEED_SHA and listing(d) == ['s.sqlite'], listing(d))
# NOT sidecars: these must still migrate and keep their backup
trial('F4a sibling s.sqlite-backup migrates', 's.sqlite', 's.sqlite-backup', refused=False)
trial('F4b sibling s.sqlite-journal2 migrates (longer suffix)', 's.sqlite', 's.sqlite-journal2', refused=False)
trial('F4c sibling s.sqlite_journal migrates (underscore)', 's.sqlite', 's.sqlite_journal', refused=False)
trial('F4d sibling s.sqlite-journa migrates (shorter suffix)', 's.sqlite', 's.sqlite-journa', refused=False)
trial('F4e sibling s.sqlite.-journal migrates', 's.sqlite', 's.sqlite.-journal', refused=False)
trial('F4f backup in another directory named s.sqlite-journal migrates', 's.sqlite', str(CASE / 'F4f-other' / 's.sqlite-journal'), refused=False) if (CASE / 'F4f-other').mkdir() is None else None
# casefold over-refusal observation: ß folds to ss, APFS does not treat them as the same file
d = CASE / 'F5'; d.mkdir(); st = d / 'straße.sqlite'; shutil.copy(SEED, st)
r = run('F5 store straße.sqlite, --backup strasse.sqlite-journal (casefold maps ß->ss; APFS does not)', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(d / 'strasse.sqlite-journal')], cwd=d, store=st, watch_dir=d)
note('F5 observation: refused?', {'code': r['code'], 'rc': r['returncode'], 'files': listing(d), 'store_is_seed': sha(st) == SEED_SHA})
# Turkish dotted I: 'İ'.casefold() == 'i̇' (i + combining dot), APFS?  observation only
d = CASE / 'F5b'; d.mkdir(); st = d / 'İs.sqlite'; shutil.copy(SEED, st)
r = run('F5b store İs.sqlite, --backup i̇s.sqlite-journal (casefold of İ)', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(d / ('i̇s.sqlite-journal'))], cwd=d, store=st, watch_dir=d)
note('F5b observation', {'code': r['code'], 'rc': r['returncode'], 'files': listing(d), 'store_is_seed': sha(st) == SEED_SHA, 'same_file_on_apfs': (d / 'i̇s.sqlite').exists()})

# --- interruption (--fault) leaves the seed bytes and a backup ---
d = CASE / 'F6'; d.mkdir(); st = d / 's.sqlite'; shutil.copy(SEED, st)
run('F6a --fault after-backup', ['migrate', '--store', str(st), '--to', 'meta-1', '--fault', 'after-backup'], cwd=d, store=st, expect={'returncode': 1, 'code': 'E_MIGRATION_INTERRUPTED', 'bytes_unchanged': True, 'sidecars_after': []})
check('F6a seed bytes, backup exists (default name), equals seed', sha(st) == SEED_SHA and sha(d / 's.sqlite.pre-meta-1.bak') is not None, listing(d))
run('F6b --fault before-commit (reuses the backup)', ['migrate', '--store', str(st), '--to', 'meta-1', '--fault', 'before-commit'], cwd=d, store=st, expect={'returncode': 1, 'code': 'E_MIGRATION_INTERRUPTED', 'bytes_unchanged': True, 'sidecars_after': []})
check('F6b seed bytes, no store_meta', sha(st) == SEED_SHA, listing(d))
r = run('F6c then the real migration completes and reuses the backup', ['migrate', '--store', str(st), '--to', 'meta-1'], cwd=d, store=st, expect={'returncode': 0, 'status': 'migrated'})
check('F6c backup_status reused, backup exists', r['stdout_json'].get('backup_status') == 'reused' and (d / 's.sqlite.pre-meta-1.bak').is_file(), r['stdout_json'].get('backup_status'))
run('F6d second migrate is unchanged', ['migrate', '--store', str(st), '--to', 'meta-1'], cwd=d, store=st, expect={'returncode': 0, 'status': 'unchanged', 'bytes_unchanged': True})

# --- vanishing backup during the transaction (API path, independent of the repair's own experiment) ---
d = CASE / 'F7'; d.mkdir(); st = d / 's.sqlite'; shutil.copy(SEED, st)
script = f'''
import sys, json, hashlib
sys.path.insert(0, {str(LANG)!r})
from primordial import migration
from primordial.frontend import Diagnostic
calls = {{"n": 0}}
real = migration.logical_hash
def spy(db):
    calls["n"] += 1
    if calls["n"] == 3:   # 1: store_info, 2: backup copy check, 3: inside the migration transaction -> delete the backup now
        import os; os.unlink({str(d / 'b.bak')!r})
    return real(db)
migration.logical_hash = spy
try:
    print(json.dumps(migration.migrate({str(st)!r}, "meta-1", backup={str(d / 'b.bak')!r})))
except Diagnostic as e:
    print(json.dumps({{"diagnostic": {{"code": e.code, "message": str(e.message)}}}}))
'''
proc = subprocess.run([PY, '-c', script], cwd=d, env=env_for(), capture_output=True, text=True, timeout=120)
out = json.loads(proc.stdout) if proc.stdout.strip() else {'_raw': proc.stderr[-500:]}
code = (out.get('diagnostic') or {}).get('code')
db = sqlite3.connect(st); tables = [x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]; db.close()
check('F7 backup deleted inside the transaction -> E_MIGRATION_BACKUP, ROLLBACK, seed bytes, no store_meta, no sidecar',
      code == 'E_MIGRATION_BACKUP' and sha(st) == SEED_SHA and 'store_meta' not in tables and sidecars(st) == [] and listing(d) == ['s.sqlite'],
      {'code': code, 'message': tilde(str((out.get('diagnostic') or {}).get('message'))), 'tables': tables, 'files': listing(d), 'stderr': tilde(proc.stderr[-300:])})
RESULTS.append({'label': 'F7 raw', 'verdict': 'NOTE', 'detail': tilde(json.dumps(out))})
# same, but the backup is REPLACED by a different file (hash change) instead of deleted
d = CASE / 'F7b'; d.mkdir(); st = d / 's.sqlite'; shutil.copy(SEED, st)
script2 = script.replace(str(CASE / 'F7'), str(d)).replace('import os; os.unlink(', 'open(').replace("b.bak'!r})", "b.bak'!r}, 'ab').write(b'x')")
script2 = f'''
import sys, json
sys.path.insert(0, {str(LANG)!r})
from primordial import migration
from primordial.frontend import Diagnostic
calls = {{"n": 0}}
real = migration.logical_hash
def spy(db):
    calls["n"] += 1
    if calls["n"] == 3:
        open({str(d / 'b.bak')!r}, 'ab').write(b'x')
    return real(db)
migration.logical_hash = spy
try:
    print(json.dumps(migration.migrate({str(st)!r}, "meta-1", backup={str(d / 'b.bak')!r})))
except Diagnostic as e:
    print(json.dumps({{"diagnostic": {{"code": e.code, "message": str(e.message)}}}}))
'''
proc = subprocess.run([PY, '-c', script2], cwd=d, env=env_for(), capture_output=True, text=True, timeout=120)
out = json.loads(proc.stdout) if proc.stdout.strip() else {'_raw': proc.stderr[-500:]}
code = (out.get('diagnostic') or {}).get('code')
db = sqlite3.connect(st); tables = [x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]; db.close()
check('F7b backup modified inside the transaction -> E_MIGRATION_BACKUP, ROLLBACK, seed bytes, no store_meta',
      code == 'E_MIGRATION_BACKUP' and sha(st) == SEED_SHA and 'store_meta' not in tables and sidecars(st) == [],
      {'code': code, 'tables': tables, 'files': listing(d), 'stderr': tilde(proc.stderr[-300:])})

# --- concurrency: two migrations of one store at once, different backup names ---
d = CASE / 'F8'; d.mkdir(); st = d / 's.sqlite'; shutil.copy(SEED, st)
cmds = [[PY, '-m', 'primordial', 'migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(d / f'b{i}.bak'), '--json'] for i in range(4)]
procs = [subprocess.Popen(c, cwd=d, env=env_for(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for c in cmds]
outs = []
for p in procs:
    so, se = p.communicate(timeout=300)
    try: o = json.loads(so)
    except ValueError: o = {'_raw': so[:300], '_err': se[-300:]}
    outs.append({'rc': p.returncode, 'status': o.get('status'), 'code': (o.get('diagnostic') or {}).get('code'), 'message': tilde(str((o.get('diagnostic') or {}).get('message')))[:160], 'stderr': tilde(se[-200:])})
statuses = [o['status'] for o in outs]
r = run('F8 store-info after four concurrent migrations', ['store-info', '--store', str(st)], cwd=d, store=st, expect={'returncode': 0})
info = r['stdout_json'] or {}
db = sqlite3.connect(st); mig = db.execute('SELECT name, backup, backup_sha256 FROM store_migrations').fetchall() if 'store_migrations' in (info.get('tables') or []) else None; db.close()
ok_backups = [m for m in (mig or []) if Path(m[1]).is_file() and sha(m[1]) == m[2]]
check('F8 exactly one process migrated, the others were refused or saw unchanged; store is known+declared; receipt row names an existing backup',
      statuses.count('migrated') == 1 and all(o['rc'] in (0, 1) for o in outs) and info.get('status') == 'known' and mig is not None and len(mig) == 1 and len(ok_backups) == 1 and sidecars(st) == [],
      {'outs': outs, 'migrations': mig, 'files': listing(d), 'status': info.get('status'), 'declared': info.get('declared')})
RESULTS.append({'label': 'F8 raw outcomes', 'verdict': 'NOTE', 'detail': json.dumps(outs)})
save('sidecar_n1_results.json')
