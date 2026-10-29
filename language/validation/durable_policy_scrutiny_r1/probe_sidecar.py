# SPDX-License-Identifier: Apache-2.0
"""D5: migrate --backup at SQLite sidecar names and other spellings; refusal must leave bytes unchanged and no files."""
import json, os, shutil, sqlite3, sys, unicodedata
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import *

CASE = SCRATCH / 'sidecar'
shutil.rmtree(CASE, ignore_errors=True); CASE.mkdir()
SEED = LANG / 'tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite'
SEED_SHA = 'bffc5f60461f4f9e13da14244064e1f21992b08c48120e69c012fc7083f85380'

def fresh(name='s.sqlite', sub=None):
    d = CASE / sub if sub else CASE
    d.mkdir(exist_ok=True)
    p = d / name; shutil.copy(SEED, p); return p

def refused(tag, store, backup, cwd=CASE, expect_code='E_MIGRATION_BACKUP'):
    before = set(os.listdir(Path(store).parent))
    r = run(tag, ['migrate', '--store', str(store), '--to', 'meta-1', '--backup', str(backup)], cwd=cwd, store=store,
            expect={'returncode': 1, 'code': expect_code, 'bytes_unchanged': True, 'sidecars_after': []})
    after = set(os.listdir(Path(store).parent))
    check(f'{tag}: no file created beside the store', before == after, sorted(after - before))
    check(f'{tag}: store still equals the seed fixture', sha(store) == SEED_SHA)
    return r

s = fresh()
for suffix in ('-journal', '-wal', '-shm'):
    refused(f'E1 --backup <store>{suffix} (absolute)', s, str(s) + suffix)
    refused(f'E1 --backup ./s.sqlite{suffix} (relative, cwd)', s, './s.sqlite' + suffix)
    refused(f'E1 --backup s.sqlite{suffix} (bare relative)', 's.sqlite', 's.sqlite' + suffix)
    refused(f'E1 --backup via ../ component {suffix}', s, str(CASE) + '/../' + CASE.name + '/s.sqlite' + suffix)
# through a symlinked directory and a symlinked store
(CASE / 'dirlink').symlink_to(CASE, target_is_directory=True)
refused('E2 backup through symlinked directory -journal', s, str(CASE / 'dirlink' / 's.sqlite-journal'))
(CASE / 'storelink.sqlite').symlink_to(s)
refused('E2 store given via symlink, backup at REAL store -journal', CASE / 'storelink.sqlite', str(s) + '-journal')
refused('E2 store given via symlink, backup at LINK name -journal (not a sidecar of the real file)', CASE / 'storelink.sqlite', str(CASE / 'storelink.sqlite-journal'), expect_code=None)
print('   (E2 link-name-journal) code:', RESULTS[-3]['code'], 'status:', RESULTS[-3]['status'])
# case-insensitive filesystem spellings (APFS default): realpath does not fold case
for spelled in ('S.SQLITE-journal', 's.sqlite-JOURNAL', 's.sqlite-Journal', 'S.sqlite-wal', 's.SQLITE-shm'):
    refused(f'E3 case-variant spelling {spelled}', s, str(CASE / spelled), expect_code=None)
    r = RESULTS[-3]
    print(f'   E3 {spelled}: code={r["code"]} status={r["status"]} files_now={sorted(os.listdir(CASE))}')
    if r['status'] == 'migrated' or r['code'] not in ('E_MIGRATION_BACKUP',):
        # the store may have been migrated; restore a fresh copy for the following spellings
        s = fresh()
# unicode normalization spelling of the store name (APFS is normalization-insensitive)
u = fresh(unicodedata.normalize('NFC', 'café.sqlite'))
nfd = unicodedata.normalize('NFD', 'café.sqlite') + '-journal'
refused('E4 NFD-spelled store name + -journal', u, str(CASE / nfd), expect_code=None)
r = RESULTS[-3]; print('   E4 code:', r['code'], 'status:', r['status'], 'files:', sorted(os.listdir(CASE)))
# names that are NOT sidecars must still work (control) and the backup must exist after commit
s2 = fresh('t.sqlite')
r = run('E5 control: --backup t.sqlite-journal2 (not a sidecar) migrates', ['migrate', '--store', str(s2), '--to', 'meta-1', '--backup', str(s2) + '-journal2'], store=s2, expect={'returncode': 0, 'status': 'migrated'})
check('E5 backup exists after commit with recorded sha', (s2.parent / 't.sqlite-journal2').is_file() and sha(s2.parent / 't.sqlite-journal2') == r['stdout_json'].get('backup_sha256'))
check('E5 backup equals seed fixture bytes', sha(s2.parent / 't.sqlite-journal2') == SEED_SHA)
s3 = fresh('u.sqlite')
run('E5 control: default backup name', ['migrate', '--store', str(s3), '--to', 'meta-1'], store=s3, expect={'returncode': 0, 'status': 'migrated'})
check('E5 default backup present', (CASE / 'u.sqlite.pre-meta-1.bak').is_file())
# --backup pointing at a sidecar that already EXISTS (WAL-mode store has -wal/-shm while a reader holds it)
w = fresh('w.sqlite')
db = sqlite3.connect(w); db.execute('PRAGMA journal_mode=WAL'); db.commit()
holder = sqlite3.connect(w); holder.execute('BEGIN'); holder.execute('SELECT count(*) FROM runs').fetchone()
print('   WAL store sidecars while a reader holds it:', sidecars(w))
wal_sha_before = sha(w)
r = run('E6 WAL store with live -wal/-shm: --backup w.sqlite-shm', ['migrate', '--store', str(w), '--to', 'meta-1', '--backup', str(w) + '-shm'], store=w, expect={'returncode': 1, 'code': 'E_MIGRATION_BACKUP', 'bytes_unchanged': True})
r = run('E6 WAL store with live -wal/-shm: --backup w.sqlite-wal', ['migrate', '--store', str(w), '--to', 'meta-1', '--backup', str(w) + '-wal'], store=w, expect={'returncode': 1, 'code': 'E_MIGRATION_BACKUP', 'bytes_unchanged': True})
holder.close(); db.close()
# backup path is a directory / nonexistent dir / the store's parent dir
refused('E7 --backup is an existing directory', s2 if False else fresh('v.sqlite'), str(CASE), expect_code=None)
print('   E7 code:', RESULTS[-3]['code'])
save('sidecar_results.json')
