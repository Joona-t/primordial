# SPDX-License-Identifier: Apache-2.0
"""Round-3 validator probe (lane durable_policy_revalidation_r3): D. E_LOCK_REQUIRED ordering against every other
pre-open fault on both engines; E. rejected arguments and odd store targets leave no store and mutate nothing;
F. migrate --backup sidecar spellings on this case- and normalization-insensitive APFS volume (ligature, Kelvin sign,
fullwidth hyphen, trailing space, foreign existing file/dir/db as backup, hard link, long name). Read-only on the product."""
import json, os, shutil, sqlite3, subprocess, sys, unicodedata
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import *

CASE = SCRATCH / 'r3_args_sidecar'
shutil.rmtree(CASE, ignore_errors=True); CASE.mkdir(parents=True)
LOCK = PKG / 'primordial.lock'
GOOD = '{"text": "a"}'
NOCAPS = CASE / 'nocaps.json'; NOCAPS.write_text('{"grants": {}}')
BADCAPS = CASE / 'badcaps.json'; BADCAPS.write_text('not json')
ZLOCK = CASE / 'zeroed.lock'
doc = json.loads(LOCK.read_text()); doc['lock_hash'] = '0' * 64; ZLOCK.write_text(json.dumps(doc))

def ref(run_id, store, *extra, lock=True, inputs=GOOD, caps='caps.json', lockfile=None):
    a = ['run', 'main.prm'] + (['--lock', str(lockfile or LOCK)] if lock else [])
    return a + ['--inputs', inputs, '--store', str(store), '--run-id', run_id, '--capabilities', str(caps), *extra]
def nat(run_id, store, *extra, lock=True, inputs=GOOD, caps='caps.json', lockfile=None):
    a = ['native'] + (['--lock', str(lockfile or LOCK)] if lock else [])
    return a + ['--inputs', inputs, '--store', str(store), '--run-id', run_id, '--capabilities', str(caps), *extra]
ENGINES = (('ref', ref), ('nat', nat))

# ------------------------------------------------------------------------------------------------------
print('\n##### D. E_LOCK_REQUIRED ordering: a lockless new identity combined with every other pre-open fault (fresh path)')
dd = CASE / 'order'; dd.mkdir()
FAULTS = {
    'missing grant': dict(caps=NOCAPS),
    'typed input mismatch {"text": 1}': dict(inputs='{"text": 1}'),
    'unknown input key': dict(inputs='{"text": "a", "extra": 1}'),
    'bad run id "bad id"': dict(run_id='bad id'),
    '--fuel 0': dict(extra=['--fuel', '0']),
    '--depth-limit 300': dict(extra=['--depth-limit', '300']),
    '--entry nope': dict(extra=['--entry', 'nope']),
    'caps file missing': dict(caps=CASE / 'absent.json'),
    'caps file not JSON': dict(caps=BADCAPS),
    'missing grant + typed input mismatch': dict(caps=NOCAPS, inputs='{"text": 1}'),
    'typed input mismatch + bad run id': dict(inputs='{"text": 1}', run_id='bad id'),
    'bad run id + --fuel 0 (disclosed order difference)': dict(run_id='bad id', extra=['--fuel', '0']),
    '--timeout 0 + missing grant': dict(caps=NOCAPS, extra=['--timeout', '0']),
    '--max-calls -1 + missing grant': dict(caps=NOCAPS, extra=['--max-calls', '-1']),
    'everything at once': dict(caps=NOCAPS, inputs='{"text": 1}', run_id='bad id', extra=['--fuel', '0', '--timeout', '0', '--max-calls', '-1', '--entry', 'nope']),
}
n = 0
for tag, f in FAULTS.items():
    row = {}
    for lock in (False, True):
        for ename, mk in ENGINES:
            d = dd / f'{n}-{ename}-{"lock" if lock else "nolock"}'; d.mkdir(); n += 1; st = d / 's.sqlite'
            argv = mk(f.get('run_id', 'job'), st, *f.get('extra', []), lock=lock, inputs=f.get('inputs', GOOD), caps=f.get('caps', 'caps.json'))
            r = run(f'D1 {tag} | {ename} {"lock" if lock else "no lock"}', argv, store=st, watch_dir=d, expect={'returncode': 1, 'store_exists_after': False, 'dir_unchanged': True})
            row[(ename, lock)] = r['code']
            check(f'D1 {tag} | {ename} {"lock" if lock else "no lock"}: a diagnostic (not E_LOCK_REQUIRED, not a traceback/panic)', r['code'] not in (None, 'E_LOCK_REQUIRED') and 'Traceback' not in r['stderr'] and 'panicked' not in r['stderr'], (r['code'], r['stderr'][-160:]))
    same = len(set(row.values())) == 1
    if 'disclosed' in tag:
        note(f'D1 {tag}: codes (reference judges the run id before fuel, native fuel before the run id; disclosed in r1/r2)', {f'{k[0]}/{"lock" if k[1] else "nolock"}': v for k, v in row.items()})
    else:
        check(f'D1 {tag}: one code on both engines with and without lock', same, {f'{k[0]}/{"lock" if k[1] else "nolock"}': v for k, v in row.items()})
# zeroed lock + missing grant: the lock is judged first on both
row = {}
for ename, mk in ENGINES:
    d = dd / f'z-{ename}'; d.mkdir(); st = d / 's.sqlite'
    r = run(f'D2 zeroed lock_hash + missing grant | {ename}', mk('job', st, lock=True, lockfile=ZLOCK, caps=NOCAPS), store=st, watch_dir=d, expect={'returncode': 1, 'store_exists_after': False, 'dir_unchanged': True}); row[ename] = r['code']
check('D2 zeroed lock + missing grant: E_LOCK_INVALID on both (the lock is judged first)', row == {'ref': 'E_LOCK_INVALID', 'nat': 'E_LOCK_INVALID'}, row)
# --store without --run-id and vice versa
row = {}
for ename, mk in ENGINES:
    d = dd / f'half-{ename}'; d.mkdir(); st = d / 's.sqlite'
    argv = mk('job', st, lock=True); i = argv.index('--run-id'); del argv[i:i + 2]
    r = run(f'D3 --store without --run-id | {ename}', argv, store=st, watch_dir=d, expect={'store_exists_after': False, 'dir_unchanged': True}); row[ename + ' store-only'] = (r['returncode'], r['code'])
    argv = mk('job', st, lock=True); i = argv.index('--store'); del argv[i:i + 2]
    r = run(f'D3 --run-id without --store | {ename}', argv, store=st, watch_dir=d, expect={'store_exists_after': False, 'dir_unchanged': True}); row[ename + ' runid-only'] = (r['returncode'], r['code'])
note('D3 half-specified durable options (reference E_ARGUMENT; native?)', row)

# ------------------------------------------------------------------------------------------------------
print('\n##### E. Odd store targets: nothing created, nothing mutated, a decision on both engines')
ed = CASE / 'odd'; ed.mkdir()
def listing_all(d):
    return sorted(str(p.relative_to(d)) for p in Path(d).rglob('*'))
# E1 store path is a directory
for ename, mk in ENGINES:
    d = ed / f'dir-{ename}'; d.mkdir(); st = d / 'store.sqlite'; st.mkdir()
    for lock in (False, True):
        before = listing_all(d)
        r = run(f'E1 store path is a directory | {ename} {"lock" if lock else "no lock"}', mk('job', st, lock=lock))
        check(f'E1 {ename} {"lock" if lock else "no lock"}: diagnostic, nothing created in or beside the directory', r['code'] is not None and listing_all(d) == before and 'Traceback' not in r['stderr'] and 'panicked' not in r['stderr'], (r['code'], r['message'], listing_all(d), r['stderr'][-120:]))
# E2 parent directory missing
for ename, mk in ENGINES:
    d = ed / f'noparent-{ename}'; d.mkdir(); st = d / 'missing' / 'store.sqlite'
    for lock in (False, True):
        r = run(f'E2 store parent missing | {ename} {"lock" if lock else "no lock"}', mk('job', st, lock=lock), watch_dir=d, expect={'returncode': 1, 'dir_unchanged': True})
        check(f'E2 {ename} {"lock" if lock else "no lock"}: a diagnostic, no traceback/panic', r['code'] is not None and 'Traceback' not in r['stderr'] and 'panicked' not in r['stderr'], (r['code'], r['message'], r['stderr'][-120:]))
# E3 0-byte file
for ename, mk in ENGINES:
    d = ed / f'empty-{ename}'; d.mkdir(); st = d / 'store.sqlite'; st.write_bytes(b'')
    run(f'E3 0-byte file, lockless new identity | {ename}', mk('job', st, lock=False), store=st, watch_dir=d, expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED', 'bytes_unchanged': True, 'dir_unchanged': True})
    check(f'E3 {ename}: file still 0 bytes', st.stat().st_size == 0, st.stat().st_size)
    r = run(f'E3 0-byte file, new identity with lock (SQLite treats an empty file as a new database) | {ename}', mk('job', st, lock=True), store=st)
    note(f'E3 {ename} with lock: outcome', (r['returncode'], r['code'], r['status'], st.stat().st_size))
    if r['status'] == 'complete':
        other = nat if ename == 'ref' else ref
        x = run(f'E3 the other engine resumes the identity minted in the formerly empty file | {ename}->other', other('job', st, lock=False), store=st, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True})
        check(f'E3 {ename}: identical artifact across engines', x['stdout_json']['result'] == r['stdout_json']['result'])
# E4 garbage bytes
for ename, mk in ENGINES:
    d = ed / f'garbage-{ename}'; d.mkdir(); st = d / 'store.sqlite'; st.write_bytes(b'hello, not a database\n' * 100)
    for tag, argv in ((f'lockless resume', mk('job', st, lock=False)), ('with lock', mk('job', st, lock=True)),
                      ('runtime-inspect', (['native'] if ename == 'nat' else []) + ['runtime-inspect', '--store', str(st), '--run-id', 'job'])):
        r = run(f'E4 garbage file | {ename} {tag}', argv, store=st, watch_dir=d, expect={'returncode': 1, 'bytes_unchanged': True, 'dir_unchanged': True})
        check(f'E4 {ename} {tag}: a diagnostic (no traceback/panic)', r['code'] is not None and 'Traceback' not in r['stderr'] and 'panicked' not in r['stderr'], (r['code'], (r['message'] or '')[:100], r['stderr'][-160:]))
d = ed / 'garbage-tools'; d.mkdir(); st = d / 'store.sqlite'; st.write_bytes(b'hello, not a database\n' * 100)
for tag, argv in (('store-info', ['store-info', '--store', str(st)]), ('migrate', ['migrate', '--store', str(st), '--to', 'meta-1']), ('trace', ['trace', '--store', str(st)]), ('legacy inspect', ['inspect', '--store', str(st), '--run-id', 'job'])):
    r = run(f'E4 garbage file | {tag}', argv, store=st, cwd=d, watch_dir=d, expect={'bytes_unchanged': True, 'dir_unchanged': True})
    check(f'E4 {tag}: a decision (diagnostic or rc 0), no traceback', (r['code'] is not None or r['returncode'] == 0) and 'Traceback' not in r['stderr'], (r['returncode'], r['code'], (r['message'] or '')[:100], r['stderr'][-200:]))
# E5 foreign SQLite database (a table of its own, user_version 0)
for ename, mk in ENGINES:
    d = ed / f'foreign-{ename}'; d.mkdir(); st = d / 'store.sqlite'
    db = sqlite3.connect(st); db.execute('CREATE TABLE foo (x)'); db.execute("INSERT INTO foo VALUES ('keep me')"); db.commit(); db.close()
    run(f'E5 foreign SQLite db, lockless new identity | {ename}', mk('job', st, lock=False), store=st, watch_dir=d, expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED', 'bytes_unchanged': True, 'dir_unchanged': True})
    r = run(f'E5 foreign SQLite db, new identity with lock | {ename}', mk('job', st, lock=True), store=st, watch_dir=d)
    db = sqlite3.connect(st); tables = sorted(x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")); uv = db.execute('PRAGMA user_version').fetchone()[0]; foo = db.execute('SELECT x FROM foo').fetchall(); db.close()
    note(f'E5 {ename} with lock: outcome on a foreign database (record: does the engine adopt a database it did not create?)', (r['returncode'], r['code'], r['status'], 'bytes_unchanged', r['bytes_unchanged'], 'tables', tables, 'user_version', uv, 'foo rows', foo))
    check(f'E5 {ename}: the foreign table and its row survive whatever the engine decided', foo == [('keep me',)], foo)
r = run('E5 store-info on the foreign db adopted/refused by the reference', ['store-info', '--store', str(ed / 'foreign-ref' / 'store.sqlite')], cwd=ed, expect={'returncode': 0})
note('E5 store-info', {k: (r['stdout_json'] or {}).get(k) for k in ('status', 'tables', 'user_version', 'format', 'semantics')})
# E6 legacy schema-1 store, new identity with lock on both engines
for ename, mk in ENGINES:
    d = ed / f'legacy-{ename}'; d.mkdir(); st = d / 'seed.sqlite'; shutil.copy(SEED, st)
    run(f'E6 legacy schema-1 store, lockless new identity | {ename}', mk('job', st, lock=False), store=st, watch_dir=d, expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED', 'bytes_unchanged': True, 'dir_unchanged': True})
    run(f'E6 legacy schema-1 store, new identity with lock | {ename}', mk('job', st, lock=True), store=st, watch_dir=d, expect={'returncode': 1, 'code': 'E_STORE_SCHEMA', 'bytes_unchanged': True, 'dir_unchanged': True})
    check(f'E6 {ename}: seed bytes intact', sha(st) == SEED_SHA)
# E7 rollback store with a garbage hot -journal beside it
gd = ed / 'hotjournal'; gd.mkdir(); st = gd / 's.sqlite'
r = run('E7 mint (lock)', ref('r1', st), store=st, expect={'returncode': 0, 'status': 'complete'}); RES = r['stdout_json']['result']
Path(str(st) + '-journal').write_bytes(b'\xd9\xd5\x05\xf9\x20\xa1\x63\xd7' + b'\x00' * 500)  # valid journal magic, garbage after it
for ename, mk in ENGINES:
    r = run(f'E7 garbage hot -journal present | {ename} lockless resume', mk('r1', st, lock=False), store=st)
    note(f'E7 {ename} lockless resume: outcome, journal still present?', (r['returncode'], r['code'], (r['message'] or '')[:100], r['status'], Path(str(st) + '-journal').exists()))
    check(f'E7 {ename}: no traceback/panic', 'Traceback' not in r['stderr'] and 'panicked' not in r['stderr'], r['stderr'][-160:])
    if not Path(str(st) + '-journal').exists():
        Path(str(st) + '-journal').write_bytes(b'\xd9\xd5\x05\xf9\x20\xa1\x63\xd7' + b'\x00' * 500); note(f'E7 re-created the garbage journal after {ename} removed it', '')
    r = run(f'E7 garbage hot -journal present | {ename} runtime-inspect', (['native'] if ename == 'nat' else []) + ['runtime-inspect', '--store', str(st), '--run-id', 'r1'], store=st)
    note(f'E7 {ename} runtime-inspect: outcome, journal still present?', (r['returncode'], r['code'], (r['message'] or '')[:100], Path(str(st) + '-journal').exists()))
    check(f'E7 {ename} inspect: no traceback/panic', 'Traceback' not in r['stderr'] and 'panicked' not in r['stderr'], r['stderr'][-160:])
Path(str(st) + '-journal').unlink(missing_ok=True)
r = run('E7 journal removed: ref resume', ref('r1', st, lock=False), store=st, expect={'returncode': 0, 'status': 'complete'}); check('E7 identical after', r['stdout_json']['result'] == RES)

# ------------------------------------------------------------------------------------------------------
print('\n##### F. migrate --backup sidecar spellings on this APFS volume (reference tool; seed copies)')
fd = CASE / 'sidecar'; fd.mkdir()
REFUSE = 'Backup path is an SQLite sidecar of the store (-journal/-wal/-shm); choose another name'
def seed_dir(name):
    d = fd / name; d.mkdir(); return d
def intact(d, st, extra_ok=()):
    ok_names = {Path(st).name, *extra_ok}
    names = sorted(p.name for p in d.iterdir())
    db = sqlite3.connect(st); has_meta = db.execute("SELECT name FROM sqlite_master WHERE name='store_meta'").fetchone() is not None; db.close()
    return sha(st) == SEED_SHA and not has_meta and set(names) <= ok_names, (sha(st)[:12], has_meta, names)
def probe_same_file(d, a, b):
    """Does APFS treat names a and b as the same file? Create a, test b."""
    (d / a).write_text('x'); same = (d / b).exists(); (d / a).unlink(); return same
# F1 ligature fi
d = seed_dir('ligature'); st = d / 'file.sqlite'; shutil.copy(SEED, st); bk = d / ('ﬁle.sqlite-journal')
note('F1 APFS: is "\\ufb01le.sqlite" (ligature) the same file as "file.sqlite"?', probe_same_file(d, 'file.probe', 'ﬁle.probe'))
r = run('F1 ligature-fi backup name (casefold expands \\ufb01 -> fi)', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(bk)], cwd=d, store=st)
note('F1 outcome (refusal is the design\'s own over-refusal, documented in scrutiny r1 as the ß case)', (r['returncode'], r['code'], r['message'], intact(d, st, extra_ok={bk.name})))
check('F1 seed intact, no store_meta, decision not traceback', 'Traceback' not in r['stderr'] and intact(d, st, extra_ok={bk.name})[0], (r['code'], r['stderr'][-100:]))
# F2 Kelvin sign K
d = seed_dir('kelvin'); st = d / 'k.sqlite'; shutil.copy(SEED, st); bk = d / 'K.sqlite-journal'
same = probe_same_file(d, 'k.probe', 'K.probe'); note('F2 APFS: is "\\u212a.sqlite" (Kelvin sign) the same file as "k.sqlite"?', same)
r = run('F2 Kelvin-sign backup name', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(bk)], cwd=d, store=st)
note('F2 outcome', (r['returncode'], r['code'], r['message'], intact(d, st, extra_ok={bk.name})))
check('F2 refused as a sidecar (casefold K->k) with the seed intact' if same else 'F2 seed intact, decision, no traceback (APFS keeps the names apart; refusal would be an over-refusal)', (r['code'] == 'E_MIGRATION_BACKUP' if same else True) and 'Traceback' not in r['stderr'] and intact(d, st, extra_ok={bk.name})[0], (r['code'], r['message']))
# F3 fullwidth hyphen
d = seed_dir('fullwidth'); st = d / 's.sqlite'; shutil.copy(SEED, st); bk = d / 's.sqlite－journal'
r = run('F3 fullwidth-hyphen "journal" suffix is not a sidecar: migrates with a backup', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(bk)], cwd=d, store=st, expect={'returncode': 0, 'status': 'migrated'})
check('F3 backup exists with the seed bytes and the receipt names it', bk.is_file() and sha(bk) == SEED_SHA and (r['stdout_json'] or {}).get('backup_sha256') == SEED_SHA, (bk.exists(), (r['stdout_json'] or {}).get('backup'), (r['stdout_json'] or {}).get('backup_sha256')))
# F4 trailing space
d = seed_dir('trailing'); st = d / 's.sqlite'; shutil.copy(SEED, st); bk = d / 's.sqlite-journal '
r = run('F4 "-journal " with a trailing space is a different name: migrates', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(bk)], cwd=d, store=st, expect={'returncode': 0, 'status': 'migrated'})
check('F4 backup exists under the trailing-space name with the seed bytes', bk.is_file() and sha(bk) == SEED_SHA, sorted(p.name for p in d.iterdir()))
# F5 backup is an existing text file
d = seed_dir('foreignfile'); st = d / 's.sqlite'; shutil.copy(SEED, st); bk = d / 'notes.txt'; bk.write_text('precious notes\n'); before = sha(bk)
r = run('F5 backup path is an existing non-SQLite file', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(bk)], cwd=d, store=st)
check('F5 refused with a diagnostic, seed intact, the foreign file untouched', r['returncode'] == 1 and r['code'] is not None and 'Traceback' not in r['stderr'] and sha(bk) == before and intact(d, st, extra_ok={'notes.txt'})[0], (r['code'], r['message'], r['stderr'][-200:]))
# F6 backup is an existing directory
d = seed_dir('foreigndir'); st = d / 's.sqlite'; shutil.copy(SEED, st); bk = d / 'adir'; bk.mkdir(); (bk / 'inside').write_text('x')
r = run('F6 backup path is an existing directory', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(bk)], cwd=d, store=st)
check('F6 refused with a diagnostic, seed intact, directory untouched', r['returncode'] == 1 and r['code'] is not None and 'Traceback' not in r['stderr'] and sorted(p.name for p in bk.iterdir()) == ['inside'] and intact(d, st, extra_ok={'adir'})[0], (r['code'], r['message'], r['stderr'][-200:]))
# F7 backup parent missing
d = seed_dir('noparent'); st = d / 's.sqlite'; shutil.copy(SEED, st); bk = d / 'nowhere' / 'b.sqlite'
r = run('F7 backup directory does not exist', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(bk)], cwd=d, store=st, expect={'returncode': 1, 'code': 'E_MIGRATION_BACKUP', 'bytes_unchanged': True})
check('F7 seed intact, nothing created', intact(d, st)[0], intact(d, st))
# F8 backup is a hard link to the store
d = seed_dir('hardlink'); st = d / 's.sqlite'; shutil.copy(SEED, st); bk = d / 'twin.sqlite'; os.link(st, bk)
r = run('F8 backup is a hard link to the store', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(bk)], cwd=d, store=st, expect={'returncode': 1, 'code': 'E_MIGRATION_BACKUP', 'bytes_unchanged': True})
check('F8 message names the store itself; seed intact', 'store itself' in (r['message'] or '') and intact(d, st, extra_ok={'twin.sqlite'})[0], r['message'])
# F9 300-character backup name
d = seed_dir('longname'); st = d / 's.sqlite'; shutil.copy(SEED, st); bk = d / ('b' * 300 + '.sqlite')
r = run('F9 backup name longer than NAME_MAX', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(bk)], cwd=d, store=st)
check('F9 a diagnostic (no traceback), seed intact, nothing created', r['returncode'] == 1 and r['code'] is not None and 'Traceback' not in r['stderr'] and intact(d, st)[0], (r['code'], (r['message'] or '')[:120], r['stderr'][-200:]))
# F10 backup is an existing, different, valid SQLite database
d = seed_dir('otherdb'); st = d / 's.sqlite'; shutil.copy(SEED, st); bk = d / 'other.sqlite'
db = sqlite3.connect(bk); db.execute('CREATE TABLE t (x)'); db.execute("INSERT INTO t VALUES (1)"); db.commit(); db.close(); before = sha(bk)
r = run('F10 backup path is another valid SQLite database', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(bk)], cwd=d, store=st, expect={'returncode': 1, 'code': 'E_MIGRATION_BACKUP', 'bytes_unchanged': True})
check('F10 the other database is untouched, seed intact', sha(bk) == before and intact(d, st, extra_ok={'other.sqlite'})[0], r['message'])
# F11 NFD + case variant of a non-ASCII store name with -wal
d = seed_dir('nfdcase'); st = d / 'Étude.sqlite'; shutil.copy(SEED, st); bk = d / ('éTUDE.SQLITE-WAL')
r = run('F11 NFD + upper-case spelling of the store name with -WAL', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(bk)], cwd=d, store=st, expect={'returncode': 1, 'code': 'E_MIGRATION_BACKUP', 'bytes_unchanged': True})
check('F11 refused as a sidecar before any write', r['message'] == REFUSE and intact(d, st)[0], (r['message'], intact(d, st)))
# F12 backup is a symlink to a harmless name
d = seed_dir('symlink'); st = d / 's.sqlite'; shutil.copy(SEED, st); bk = d / 'link.sqlite'; os.symlink(d / 'target.sqlite', bk)
r = run('F12 backup path is a (dangling) symbolic link', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(bk)], cwd=d, store=st, expect={'returncode': 1, 'code': 'E_MIGRATION_BACKUP', 'bytes_unchanged': True})
check('F12 symlink refused, nothing created at the target', 'symbolic link' in (r['message'] or '') and not (d / 'target.sqlite').exists() and intact(d, st, extra_ok={'link.sqlite'})[0], r['message'])
# F13 store itself given in a folded spelling, backup the exact sidecar of the real name
d = seed_dir('foldedstore'); st = d / 'Store.sqlite'; shutil.copy(SEED, st); bk = d / 'store.sqlite-shm'
r = run('F13 store given as Store.sqlite, backup store.sqlite-shm', ['migrate', '--store', str(d / 'STORE.SQLITE'), '--to', 'meta-1', '--backup', str(bk)], cwd=d, store=st, expect={'returncode': 1, 'code': 'E_MIGRATION_BACKUP', 'bytes_unchanged': True})
check('F13 refused as a sidecar', r['message'] == REFUSE and intact(d, st)[0], (r['message'], intact(d, st)))
# F14 happy path control: a plain backup name migrates and the backup verifies
d = seed_dir('control'); st = d / 's.sqlite'; shutil.copy(SEED, st); bk = d / 'backup.sqlite'
r = run('F14 control: plain backup name', ['migrate', '--store', str(st), '--to', 'meta-1', '--backup', str(bk)], cwd=d, store=st, expect={'returncode': 0, 'status': 'migrated'})
check('F14 backup has the seed bytes; store now known with store_meta', sha(bk) == SEED_SHA and sha(st) != SEED_SHA, (sha(bk)[:12], sha(st)[:12]))
r = run('F14 store-info after', ['store-info', '--store', str(st)], cwd=d, store=st, expect={'returncode': 0, 'bytes_unchanged': True})
note('F14 store-info', {k: (r['stdout_json'] or {}).get(k) for k in ('status', 'format', 'semantics', 'migrations')})
save('r3_args_sidecar_results.json')
