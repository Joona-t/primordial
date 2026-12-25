# SPDX-License-Identifier: Apache-2.0
"""D5 follow-up: a fresh store per spelling; case-folded and Unicode-normalized sidecar names on APFS."""
import os, shutil, sqlite3, sys, unicodedata
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import *

CASE = SCRATCH / 'sidecar_case'
shutil.rmtree(CASE, ignore_errors=True); CASE.mkdir()
SEED = LANG / 'tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite'
SEED_SHA = 'bffc5f60461f4f9e13da14244064e1f21992b08c48120e69c012fc7083f85380'
# filesystem facts
probe = CASE / 'CaseProbe.txt'; probe.write_text('x')
case_insensitive = (CASE / 'caseprobe.txt').exists(); probe.unlink()
nfc = CASE / unicodedata.normalize('NFC', 'nörm.txt'); nfc.write_text('x')
norm_insensitive = (CASE / unicodedata.normalize('NFD', 'nörm.txt')).exists(); nfc.unlink()
check('F0 filesystem is case-insensitive (APFS default)', case_insensitive)
check('F0 filesystem is Unicode-normalization-insensitive', norm_insensitive)

def trial(tag, store_name, backup_name, expect_refusal=True):
    d = CASE / tag.split()[0]; d.mkdir()
    store = d / store_name; shutil.copy(SEED, store)
    backup = d / backup_name
    before = sorted(os.listdir(d))
    r = run(tag, ['migrate', '--store', str(store), '--to', 'meta-1', '--backup', str(backup)], cwd=d, store=store,
            expect={'returncode': 1, 'code': 'E_MIGRATION_BACKUP', 'bytes_unchanged': True} if expect_refusal else {'returncode': 0, 'status': 'migrated'})
    after = sorted(os.listdir(d))
    db = sqlite3.connect(store); tables = [x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    rows = db.execute('SELECT name, backup, backup_sha256 FROM store_migrations').fetchall() if 'store_migrations' in tables else None; db.close()
    print(f'   files before={before} after={after}')
    print(f'   store tables={tables} store_migrations={rows} backup_exists={backup.exists()} store_is_seed={sha(store)==SEED_SHA}')
    check(f'{tag}: store bytes unchanged and no receipt row', sha(store) == SEED_SHA and rows is None, {'migrated': rows is not None, 'backup_exists': backup.exists()})
    return r

trial('F1a --backup S.SQLITE-journal (case variant of the store name)', 's.sqlite', 'S.SQLITE-journal')
trial('F1b --backup s.sqlite-JOURNAL (case variant of the suffix)', 's.sqlite', 's.sqlite-JOURNAL')
trial('F1c --backup s.sqlite-Journal', 's.sqlite', 's.sqlite-Journal')
trial('F1d --backup S.sqlite-wal', 's.sqlite', 'S.sqlite-wal')
trial('F1e --backup s.sqlite-WAL', 's.sqlite', 's.sqlite-WAL')
trial('F1f --backup s.SQLITE-shm', 's.sqlite', 's.SQLITE-shm')
trial('F1g --backup s.sqlite-SHM', 's.sqlite', 's.sqlite-SHM')
trial('F2a NFD-spelled store + -journal', unicodedata.normalize('NFC', 'café.sqlite'), unicodedata.normalize('NFD', 'café.sqlite') + '-journal')
trial('F2b NFD-spelled store + -wal', unicodedata.normalize('NFC', 'café.sqlite'), unicodedata.normalize('NFD', 'café.sqlite') + '-wal')
trial('F3a exact -journal (control: refused)', 's.sqlite', 's.sqlite-journal')
trial('F3b exact -wal (control: refused)', 's.sqlite', 's.sqlite-wal')
trial('F3c exact -shm (control: refused)', 's.sqlite', 's.sqlite-shm')
# the symlink case from the first run, cleanly: store named through a symlink, backup at <link>-journal
d = CASE / 'F4'; d.mkdir(); real = d / 'real.sqlite'; shutil.copy(SEED, real); link = d / 'link.sqlite'; link.symlink_to(real)
r = run('F4 store via symlink, --backup link.sqlite-journal (SQLite journals the REAL name)', ['migrate', '--store', str(link), '--to', 'meta-1', '--backup', str(d / 'link.sqlite-journal')], cwd=d, store=real, expect={'returncode': 0, 'status': 'migrated'})
print('   F4 files after:', sorted(os.listdir(d)))
check('F4 the backup exists after commit and has the recorded hash', (d / 'link.sqlite-journal').is_file() and sha(d / 'link.sqlite-journal') == r['stdout_json'].get('backup_sha256'))
db = sqlite3.connect(d / 'link.sqlite-journal'); print('   F4 backup is a database with tables', [x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]); db.close()
save('sidecar_case_results.json')
