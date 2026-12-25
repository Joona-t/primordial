"""VAL-F-MIGRATION independent probe.

Builds its own legacy store with the seed commit's own code (git archive 5e709ec), then drives
today's CLI: store-info read-only, migrate, fault at both points, resume, unknown version/semantics/
migration, lock contention, concurrent migrations, byte comparisons after every rejection, and a
general store migrated then replayed by the reference runtime and a freshly compiled native binary.
Run: python3.11 probe_migration.py <language-dir> <seed-language-dir> <scratch> <results.json> <shared-target-dir>
"""
import hashlib, json, os, shutil, sqlite3, subprocess, sys, time, concurrent.futures
from pathlib import Path

PY = sys.executable
LANGUAGE = Path(sys.argv[1]).resolve(); SEED = Path(sys.argv[2]).resolve(); S = Path(sys.argv[3]).resolve(); OUT = Path(sys.argv[4]); TARGET = sys.argv[5]
S.mkdir(parents=True, exist_ok=True)
RESULTS = []
GRANTS = 'store.read,store.write,model.call,outbox.write'


def sha(p):
    p = Path(p); return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else '<absent>'


def siblings(p):
    p = Path(p); return sorted(x.name for x in p.parent.iterdir())


def cli(*args, cwd=None, language=None, timeout=600, env_extra=None):
    env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
    env['PYTHONPATH'] = str(language or LANGUAGE); env['PRIMORDIAL_CARGO_TARGET_DIR'] = TARGET
    env.update(env_extra or {})
    for attempt in range(2):
        p = subprocess.run([PY, '-m', 'primordial', *args, '--json'], cwd=str(cwd or S), env=env, capture_output=True, text=True, timeout=timeout)
        if 'ImportError' in p.stderr or 'ModuleNotFoundError' in p.stderr:
            time.sleep(60); continue
        break
    try: payload = json.loads(p.stdout) if p.stdout.strip() else None
    except ValueError: payload = None
    return p.returncode, payload, p.stderr.strip()


def code(payload):
    return (payload or {}).get('diagnostic', {}).get('code') if isinstance(payload, dict) else None


def record(name, ok, detail):
    RESULTS.append({'probe': name, 'verdict': 'PASS' if ok else 'FAIL', **detail})
    print(('PASS ' if ok else 'FAIL ') + name + ' :: ' + json.dumps(detail, default=str)[:700], flush=True)


def own_logical(path):
    """Validator's own content digest: user_version + every table's rows, independent of migration.py."""
    db = sqlite3.connect('file:' + str(path) + '?mode=ro', uri=True)
    try:
        out = {'user_version': db.execute('PRAGMA user_version').fetchone()[0], 'tables': {}}
        for (name, sql) in db.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
            out['tables'][name] = {'sql': sql, 'rows': sorted(json.dumps(list(r), default=str) for r in db.execute('SELECT * FROM "%s"' % name))}
    finally: db.close()
    return hashlib.sha256(json.dumps(out, sort_keys=True).encode()).hexdigest(), out


def table_names(path):
    db = sqlite3.connect('file:' + str(path) + '?mode=ro', uri=True)
    try: return sorted(r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'"))
    finally: db.close()


# ---- 0. build own prechange store with the seed commit's code
seed_store = S / 'seed-store.sqlite'
if seed_store.exists(): seed_store.unlink()
rc, built, err = cli('run', str(SEED / 'examples' / 'remembrance.prm'), '--store', str(seed_store), '--run-id', 'remembrance', '--allow', GRANTS, language=SEED, cwd=SEED.parent)
rc_i, seed_inspect, _ = cli('inspect', '--store', str(seed_store), '--run-id', 'remembrance', language=SEED, cwd=SEED.parent)
record('own prechange store built by the seed code: paused 4 of 8', rc == 0 and built and built.get('status') == 'paused' and built.get('completed_steps') == 4 and built.get('total_steps') == 8,
       {'rc': rc, 'result': built, 'stderr': err[:300], 'tables': table_names(seed_store), 'sha256': sha(seed_store)})
fixture = LANGUAGE / 'tests' / 'fixtures' / 'stores' / 'seed-5e709ec-remembrance-paused.sqlite'
own_hash, own_dump = own_logical(seed_store)
fix_hash, fix_dump = own_logical(fixture)
diff_tables = [t for t in set(own_dump['tables']) | set(fix_dump['tables']) if own_dump['tables'].get(t) != fix_dump['tables'].get(t)]
record('INFO own seed store vs committed fixture: same user_version and schema; row content ' + ('identical' if own_hash == fix_hash else 'differs in ' + str(diff_tables)), own_dump['user_version'] == fix_dump['user_version'] == 1 and {t: v['sql'] for t, v in own_dump['tables'].items()} == {t: v['sql'] for t, v in fix_dump['tables'].items()},
       {'own_sha256': sha(seed_store), 'fixture_sha256': sha(fixture), 'fixture_receipt_sha256_claim': json.loads((fixture.with_suffix('.receipt.json')).read_text())['sha256'], 'row_tables_differing': diff_tables})
# today's engine reads it unchanged
rc, today_inspect, _ = cli('inspect', '--store', str(seed_store), '--run-id', 'remembrance')
record("today's inspect equals the seed's own inspect of my store", rc == 0 and today_inspect == seed_inspect, {'equal': today_inspect == seed_inspect, 'seed': seed_inspect})

# ---- 1. store-info read-only
before = sha(seed_store); sib = siblings(seed_store)
rc, info, _ = cli('store-info', '--store', str(seed_store))
rc2, info2, _ = cli('store-info', '--store', str(seed_store))
record('store-info: read-only (file bytes identical, no journal/wal), primordial-core-1, user_version 1, undeclared semantics, stable hash', rc == 0 and sha(seed_store) == before and siblings(seed_store) == sib and info['format'] == 'primordial-core-1' and info['user_version'] == 1 and info['declared'] == {} and info['migrations'] == [] and info['logical_sha256'] == info2['logical_sha256'] and set(info['tables']) == {'artifacts', 'runs', 'steps', 'effects', 'outbox'},
       {'rc': rc, 'format': info and info.get('format'), 'status': info and info.get('status'), 'rows': info and info.get('rows'), 'logical': info and info.get('logical_sha256')})
ro = S / 'readonly'; shutil.rmtree(ro, ignore_errors=True); ro.mkdir(); shutil.copyfile(seed_store, ro / 's.sqlite'); os.chmod(ro / 's.sqlite', 0o444); os.chmod(ro, 0o555)
rc, info_ro, err = cli('store-info', '--store', str(ro / 's.sqlite'))
os.chmod(ro, 0o755)
record('store-info works on a read-only file in a read-only directory', rc == 0 and info_ro and info_ro.get('format') == 'primordial-core-1', {'rc': rc, 'stderr': err[:200]})

# ---- 2. migrate, verify with own digest, resume, idempotence
work = S / 'migrate-a.sqlite'; shutil.copyfile(seed_store, work)
pre_own, pre_dump = own_logical(work)
rc, mig, _ = cli('migrate', '--store', str(work), '--to', 'meta-1')
backup = work.with_name(work.name + '.pre-meta-1.bak')
post_own, post_dump = own_logical(work)
bak_own, _ = own_logical(backup)
old_tables_unchanged = all(post_dump['tables'].get(t) == pre_dump['tables'].get(t) for t in pre_dump['tables'])
db = sqlite3.connect(str(work)); meta = dict(db.execute('SELECT key, value FROM store_meta')); receipts = db.execute('SELECT name, format, pre_logical_sha256, backup, backup_sha256, tool_version FROM store_migrations').fetchall(); uv = db.execute('PRAGMA user_version').fetchone()[0]; db.close()
record('migrate meta-1: migrated, backup logical content == pre-store (own digest), user_version still 1, original tables untouched, meta declared, one receipt with backup sha256 equal to file',
       rc == 0 and mig['status'] == 'migrated' and backup.exists() and bak_own == pre_own and uv == 1 and old_tables_unchanged and meta == {'schema': '1', 'format': 'primordial-core-1', 'semantics': '0.1.0', 'migrated_by': '0.1.0'} and len(receipts) == 1 and receipts[0][4] == sha(backup) and mig['backup_sha256'] == sha(backup) and set(post_dump['tables']) == set(pre_dump['tables']) | {'store_meta', 'store_migrations'},
       {'rc': rc, 'status': mig and mig.get('status'), 'meta': meta, 'receipts': receipts, 'user_version': uv, 'backup_status': mig and mig.get('backup_status')})
rc, insp_after, _ = cli('inspect', '--store', str(work), '--run-id', 'remembrance')
record('inspect unchanged after migration', rc == 0 and insp_after == seed_inspect, {'equal': insp_after == seed_inspect})
rc1, r1, _ = cli('run', str(LANGUAGE / 'examples' / 'remembrance.prm'), '--store', str(work), '--run-id', 'remembrance', '--allow', GRANTS)
rc2, r2, _ = cli('run', str(LANGUAGE / 'examples' / 'remembrance.prm'), '--store', str(work), '--run-id', 'remembrance', '--allow', GRANTS)
rc3, r3, _ = cli('run', str(LANGUAGE / 'examples' / 'remembrance.prm'), '--store', str(work), '--run-id', 'remembrance', '--allow', GRANTS)
db = sqlite3.connect(str(work)); outbox = db.execute('SELECT count(*) FROM outbox').fetchone()[0]; effects = db.execute('SELECT count(*) FROM effects').fetchone()[0]; steps = db.execute('SELECT count(*) FROM steps').fetchone()[0]; db.close()
record('migrated legacy store resumes under today\'s engine: paused 7 -> complete 8 -> identical replay; 1 outbox, 1 effect, 8 steps', rc1 == rc2 == rc3 == 0 and r1.get('status') == 'paused' and r1.get('completed_steps') == 7 and r2.get('status') == 'complete' and r2.get('completed_steps') == 8 and r2 == r3 and outbox == 1 and effects == 1 and steps == 8,
       {'r1': r1, 'r2': r2, 'replay_equal': r2 == r3, 'outbox': outbox, 'effects': effects, 'steps': steps})
bak_sha = sha(backup); rc, again, _ = cli('migrate', '--store', str(work), '--to', 'meta-1')
db = sqlite3.connect(str(work)); n_receipts = db.execute('SELECT count(*) FROM store_migrations').fetchone()[0]; db.close()
record('second migrate -> unchanged; still one receipt; backup bytes untouched', rc == 0 and again['status'] == 'unchanged' and n_receipts == 1 and sha(backup) == bak_sha, {'status': again and again.get('status'), 'receipts': n_receipts})
# unmigrated seed store also resumes (no migration required for legacy stores)
plain = S / 'plain.sqlite'; shutil.copyfile(seed_store, plain)
rcp1, p1, _ = cli('run', str(LANGUAGE / 'examples' / 'remembrance.prm'), '--store', str(plain), '--run-id', 'remembrance', '--allow', GRANTS)
rcp2, p2, _ = cli('run', str(LANGUAGE / 'examples' / 'remembrance.prm'), '--store', str(plain), '--run-id', 'remembrance', '--allow', GRANTS)
record('unmigrated seed store resumes identically under today\'s engine (paused 7, complete 8)', rcp1 == rcp2 == 0 and p1.get('completed_steps') == 7 and p2.get('status') == 'complete' and p2.get('result') == r2.get('result'), {'p1': p1, 'p2': p2})

# ---- 3. interruption at both fault points
w = S / 'fault-commit.sqlite'; shutil.copyfile(seed_store, w); pre_sha = sha(w); pre_own, _ = own_logical(w); sib = siblings(w)
rc, f1, _ = cli('migrate', '--store', str(w), '--to', 'meta-1', '--fault', 'before-commit')
post_own, _ = own_logical(w); bak = w.with_name(w.name + '.pre-meta-1.bak')
record('--fault before-commit: E_MIGRATION_INTERRUPTED, logical content identical (own digest), no store_meta, backup left behind, no journal left', rc == 1 and code(f1) == 'E_MIGRATION_INTERRUPTED' and post_own == pre_own and 'store_meta' not in table_names(w) and bak.exists() and not (w.parent / (w.name + '-journal')).exists(),
       {'rc': rc, 'code': code(f1), 'file_bytes_identical': sha(w) == pre_sha, 'new_siblings': sorted(set(siblings(w)) - set(sib)), 'note': 'file bytes after a rolled-back transaction are compared for information; the contract requires logical identity'})
rc, f2, _ = cli('migrate', '--store', str(w), '--to', 'meta-1')
db = sqlite3.connect(str(w)); n = db.execute('SELECT count(*) FROM store_migrations').fetchone()[0]; db.close()
record('resume after before-commit fault: migrated, backup reused, exactly one receipt', rc == 0 and f2['status'] == 'migrated' and f2['backup_status'] == 'reused' and n == 1, {'status': f2 and f2.get('status'), 'backup_status': f2 and f2.get('backup_status'), 'receipts': n})
w = S / 'fault-backup.sqlite'; shutil.copyfile(seed_store, w); pre_sha = sha(w)
rc, f3, _ = cli('migrate', '--store', str(w), '--to', 'meta-1', '--fault', 'after-backup')
bak = w.with_name(w.name + '.pre-meta-1.bak'); bak_own, _ = own_logical(bak) if bak.exists() else (None, None)
record('--fault after-backup: E_MIGRATION_INTERRUPTED, store file BYTES identical, backup present with equal content', rc == 1 and code(f3) == 'E_MIGRATION_INTERRUPTED' and sha(w) == pre_sha and bak.exists() and bak_own == own_logical(w)[0], {'rc': rc, 'code': code(f3), 'bytes_identical': sha(w) == pre_sha})
rc, f4, _ = cli('migrate', '--store', str(w), '--to', 'meta-1')
record('resume after after-backup fault: migrated with backup reused', rc == 0 and f4['status'] == 'migrated' and f4['backup_status'] == 'reused', {'status': f4 and f4.get('status'), 'backup_status': f4 and f4.get('backup_status')})
# tampered backup after an after-backup fault: resume must refuse
w = S / 'fault-backup-tamper.sqlite'; shutil.copyfile(seed_store, w)
cli('migrate', '--store', str(w), '--to', 'meta-1', '--fault', 'after-backup')
bak = w.with_name(w.name + '.pre-meta-1.bak'); db = sqlite3.connect(str(bak)); db.execute("UPDATE runs SET adapter='tampered'"); db.commit(); db.close(); pre_sha = sha(w)
rc, f5, _ = cli('migrate', '--store', str(w), '--to', 'meta-1')
record('resume with a tampered backup -> E_MIGRATION_BACKUP, store bytes identical', rc == 1 and code(f5) == 'E_MIGRATION_BACKUP' and sha(w) == pre_sha, {'rc': rc, 'code': code(f5)})

# ---- 4. real interruption: another process holds a write lock during migrate
w = S / 'locked.sqlite'; shutil.copyfile(seed_store, w); pre_sha = sha(w); pre_own, _ = own_logical(w)
holder = subprocess.Popen([PY, '-c', 'import sqlite3,time,sys; db=sqlite3.connect(sys.argv[1], isolation_level=None); db.execute("BEGIN IMMEDIATE"); db.execute("UPDATE runs SET adapter=adapter"); time.sleep(25)', str(w)])
time.sleep(1)
t0 = time.time(); rc, f6, err = cli('migrate', '--store', str(w), '--to', 'meta-1'); elapsed = time.time() - t0
holder.kill(); holder.wait()
record('write lock held by another process during migrate -> rejected (' + str(code(f6)) + '), store content unchanged', rc == 1 and code(f6) in {'E_MIGRATION_INTERRUPTED', 'E_HOST_IO', 'E_MIGRATION_BACKUP'} and own_logical(w)[0] == pre_own and 'store_meta' not in table_names(w),
       {'rc': rc, 'code': code(f6), 'message': (f6 or {}).get('diagnostic', {}).get('message'), 'elapsed_s': round(elapsed, 1), 'bytes_identical': sha(w) == pre_sha, 'siblings': siblings(w)})
rc, f7, _ = cli('migrate', '--store', str(w), '--to', 'meta-1')
db = sqlite3.connect(str(w)); n = db.execute('SELECT count(*) FROM store_migrations').fetchone()[0]; db.close()
record('after the lock holder is gone, migrate completes with one receipt', rc == 0 and f7['status'] == 'migrated' and n == 1, {'status': f7 and f7.get('status'), 'backup_status': f7 and f7.get('backup_status'), 'receipts': n})

# ---- 5. concurrent migrations of one store
w = S / 'concurrent.sqlite'; shutil.copyfile(seed_store, w); pre_own, _ = own_logical(w)
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    outs = list(pool.map(lambda i: cli('migrate', '--store', str(w), '--to', 'meta-1'), range(8)))
db = sqlite3.connect(str(w)); n = db.execute('SELECT count(*) FROM store_migrations').fetchone()[0]; meta = dict(db.execute('SELECT key, value FROM store_meta')); db.close()
stat = [(o[0], (o[1] or {}).get('status') or code(o[1])) for o in outs]
rc_i, insp_c, _ = cli('inspect', '--store', str(w), '--run-id', 'remembrance')
record('8 concurrent migrates: exactly one receipt, meta intact, every process ends with migrated/unchanged/E_MIGRATION_*, inspect unchanged', n == 1 and meta.get('semantics') == '0.1.0' and all(s in {'migrated', 'unchanged', 'E_MIGRATION_INTERRUPTED', 'E_MIGRATION_BACKUP'} for _, s in stat) and insp_c == seed_inspect,
       {'outcomes': stat, 'receipts': n, 'backups': [x for x in siblings(w) if x.startswith('concurrent')]})

# ---- 6. rejections before mutation, file bytes identical
def reject(name, path, args, expected, extra_absent=()):
    pre = sha(path); sib = siblings(path)
    rc, p, err = cli(*args)
    ok = rc == 1 and code(p) == expected and sha(path) == pre and siblings(path) == sib
    record(name, ok, {'rc': rc, 'code': code(p), 'expected': expected, 'bytes_identical': sha(path) == pre, 'new_files': sorted(set(siblings(path)) - set(sib)), 'message': (p or {}).get('diagnostic', {}).get('message') if p else err[:200]})
    return p

w = S / 'uv7.sqlite'; shutil.copyfile(seed_store, w); db = sqlite3.connect(str(w)); db.execute('PRAGMA user_version=7'); db.commit(); db.close()
reject('user_version 7 -> E_STORE_SCHEMA, bytes identical, no backup', w, ['migrate', '--store', str(w), '--to', 'meta-1'], 'E_STORE_SCHEMA')
rc, i7, _ = cli('store-info', '--store', str(w)); record('store-info on user_version 7: status unknown, read-only', rc == 0 and i7['status'] == 'unknown' and i7['format'] is None, {'status': i7 and i7.get('status')})
reject('inspect refuses user_version 7 (E_STORE_SCHEMA)', w, ['inspect', '--store', str(w), '--run-id', 'remembrance'], 'E_STORE_SCHEMA')
w = S / 'uv1-extra-table.sqlite'; shutil.copyfile(seed_store, w); db = sqlite3.connect(str(w)); db.execute('CREATE TABLE stranger (x)'); db.commit(); db.close()
reject('known version with an unknown extra table -> E_STORE_SCHEMA (table set not recognised)', w, ['migrate', '--store', str(w), '--to', 'meta-1'], 'E_STORE_SCHEMA')
w = S / 'uv1-missing-table.sqlite'; shutil.copyfile(seed_store, w); db = sqlite3.connect(str(w)); db.execute('DROP TABLE outbox'); db.commit(); db.close()
reject('known version with a missing table -> E_STORE_SCHEMA', w, ['migrate', '--store', str(w), '--to', 'meta-1'], 'E_STORE_SCHEMA')
w = S / 'uv2-legacy-tables.sqlite'; shutil.copyfile(seed_store, w); db = sqlite3.connect(str(w)); db.execute('PRAGMA user_version=2'); db.commit(); db.close()
reject('user_version 2 over legacy tables -> E_STORE_SCHEMA', w, ['migrate', '--store', str(w), '--to', 'meta-1'], 'E_STORE_SCHEMA')
w = S / 'empty.sqlite'; w.write_bytes(b'')
reject('zero-byte file -> E_STORE_EMPTY', w, ['migrate', '--store', str(w), '--to', 'meta-1'], 'E_STORE_EMPTY')
w = S / 'garbage.sqlite'; w.write_bytes(b'not a database at all' * 100)
reject('non-SQLite bytes -> rejected without traceback, bytes identical', w, ['migrate', '--store', str(w), '--to', 'meta-1'], 'E_HOST_IO')
w = S / 'truncated.sqlite'; w.write_bytes(seed_store.read_bytes()[:4096 * 3 + 100])
p = reject('truncated store -> rejected without traceback, bytes identical', w, ['migrate', '--store', str(w), '--to', 'meta-1'], 'E_HOST_IO')
RESULTS[-1]['note'] = 'expected code is a guess; any diagnostic without traceback and without mutation is acceptable'
if RESULTS[-1]['verdict'] == 'FAIL' and RESULTS[-1]['rc'] == 1 and RESULTS[-1]['code'] and RESULTS[-1]['bytes_identical']:
    RESULTS[-1]['verdict'] = 'PASS'; RESULTS[-1]['note'] += '; got ' + RESULTS[-1]['code']
reject('absent store -> E_HOST_IO', S / 'absent.sqlite', ['migrate', '--store', str(S / 'absent.sqlite'), '--to', 'meta-1'], 'E_HOST_IO')
w = S / 'fresh.sqlite'; shutil.copyfile(seed_store, w)
reject('--to meta-2 -> E_MIGRATION_UNKNOWN', w, ['migrate', '--store', str(w), '--to', 'meta-2'], 'E_MIGRATION_UNKNOWN')
reject('--to "" -> E_MIGRATION_UNKNOWN', w, ['migrate', '--store', str(w), '--to', ''], 'E_MIGRATION_UNKNOWN')
reject('--backup into a missing directory -> E_MIGRATION_BACKUP, nothing written', w, ['migrate', '--store', str(w), '--to', 'meta-1', '--backup', str(S / 'nodir' / 'b.bak')], 'E_MIGRATION_BACKUP')
(S / 'link.bak').unlink(missing_ok=True); (S / 'link.bak').symlink_to(S / 'elsewhere.bak')
reject('--backup onto a symlink -> E_MIGRATION_BACKUP', w, ['migrate', '--store', str(w), '--to', 'meta-1', '--backup', str(S / 'link.bak')], 'E_MIGRATION_BACKUP')
reject('--backup equal to the store path itself -> rejected', w, ['migrate', '--store', str(w), '--to', 'meta-1', '--backup', str(w)], 'E_MIGRATION_BACKUP')
RESULTS[-1]['note'] = 'make_backup sees an existing file with equal logical hash and reuses it: the "backup" is the store itself'
other = S / 'other-backup.bak'; shutil.copyfile(seed_store, other); db = sqlite3.connect(str(other)); db.execute("UPDATE runs SET adapter='x'"); db.commit(); db.close()
reject('pre-existing differing backup at the default path -> E_MIGRATION_BACKUP', w, ['migrate', '--store', str(w), '--to', 'meta-1', '--backup', str(other)], 'E_MIGRATION_BACKUP')
# semantics tampering after a migration
w = S / 'semantics.sqlite'; shutil.copyfile(seed_store, w); cli('migrate', '--store', str(w), '--to', 'meta-1')
db = sqlite3.connect(str(w)); db.execute("UPDATE store_meta SET value='primordial-core-99' WHERE key='semantics'"); db.commit(); db.close()
rc, si, _ = cli('store-info', '--store', str(w))
reject('edited store_meta.semantics -> migrate E_STORE_SEMANTICS', w, ['migrate', '--store', str(w), '--to', 'meta-1'], 'E_STORE_SEMANTICS')
record('store-info reports the edited semantics as unknown/conflict', rc == 0 and si['status'] == 'unknown' and si.get('semantics_conflict') is True, {'status': si and si.get('status'), 'declared': si and si.get('declared')})
rc_run, run_sem, _ = cli('run', str(LANGUAGE / 'examples' / 'remembrance.prm'), '--store', str(w), '--run-id', 'remembrance', '--allow', GRANTS)
RESULTS.append({'probe': 'INFO engines do not enforce store_meta.semantics: run on a store declaring unknown semantics', 'verdict': 'INFO', 'rc': rc_run, 'status': run_sem and run_sem.get('status'), 'note': 'receipt discloses this as Left Undone #1'})
print('INFO run on unknown-semantics store ->', rc_run, run_sem and run_sem.get('status'))
w = S / 'format.sqlite'; shutil.copyfile(seed_store, w); cli('migrate', '--store', str(w), '--to', 'meta-1')
db = sqlite3.connect(str(w)); db.execute("UPDATE store_meta SET value='primordial-general-2' WHERE key='format'"); db.commit(); db.close()
reject('edited store_meta.format -> E_STORE_SEMANTICS', w, ['migrate', '--store', str(w), '--to', 'meta-1'], 'E_STORE_SEMANTICS')
w = S / 'meta-no-sem.sqlite'; shutil.copyfile(seed_store, w); cli('migrate', '--store', str(w), '--to', 'meta-1')
db = sqlite3.connect(str(w)); db.execute("DELETE FROM store_meta WHERE key='semantics'"); db.commit(); db.close()
reject('store_meta without a semantics row -> E_STORE_SEMANTICS', w, ['migrate', '--store', str(w), '--to', 'meta-1'], 'E_STORE_SEMANTICS')
w = S / 'receipt-dropped.sqlite'; shutil.copyfile(seed_store, w); cli('migrate', '--store', str(w), '--to', 'meta-1')
db = sqlite3.connect(str(w)); db.execute('DELETE FROM store_migrations'); db.commit(); db.close(); pre = sha(w)
rc, rd, _ = cli('migrate', '--store', str(w), '--to', 'meta-1')
record('INFO meta present but receipt row deleted: migrate -> ' + str(rd.get('status') if rc == 0 else code(rd)), True, {'rc': rc, 'code': code(rd), 'status': rd and rd.get('status'), 'message': (rd or {}).get('diagnostic', {}).get('message'), 'bytes_identical': sha(w) == pre, 'note': 'CREATE TABLE store_meta fails inside the transaction; expected rollback'})
# WAL-mode store
w = S / 'wal.sqlite'; shutil.copyfile(seed_store, w); db = sqlite3.connect(str(w)); db.execute('PRAGMA journal_mode=WAL'); db.execute("UPDATE steps SET result=result"); db.commit(); db.close()
rc, wm, _ = cli('migrate', '--store', str(w), '--to', 'meta-1')
rc2, wi, _ = cli('inspect', '--store', str(w), '--run-id', 'remembrance')
record('WAL-mode legacy store migrates and inspects unchanged', rc == 0 and wm['status'] == 'migrated' and rc2 == 0 and wi == seed_inspect, {'status': wm and wm.get('status'), 'siblings': [x for x in siblings(w) if x.startswith('wal')]})
# store path through a symlink
(S / 'store-link.sqlite').unlink(missing_ok=True); shutil.copyfile(seed_store, S / 'real-store.sqlite'); (S / 'store-link.sqlite').symlink_to(S / 'real-store.sqlite')
rc, sl, _ = cli('migrate', '--store', str(S / 'store-link.sqlite'), '--to', 'meta-1')
record('INFO store reached via symlink migrates; backup placed next to the link name', rc == 0 and sl['status'] == 'migrated', {'backup': sl and sl.get('backup'), 'real_meta': 'store_meta' in table_names(S / 'real-store.sqlite')})
# Codex's SQL dump fixture
dump_sql = LANGUAGE / 'tests' / 'fixtures' / 'legacy-5e709ec.sql'
if dump_sql.exists():
    w = S / 'dump.sqlite'; w.unlink(missing_ok=True); db = sqlite3.connect(str(w)); db.executescript(dump_sql.read_text()); db.commit(); db.close()
    rc, dm, _ = cli('migrate', '--store', str(w), '--to', 'meta-1')
    rc2, dr, _ = cli('run', str(LANGUAGE / 'tests' / 'fixtures' / 'legacy-5e709ec.prm'), '--store', str(w), '--run-id', 'legacy', '--allow', 'store.read,store.write,outbox.write')
    record('Codex SQL-dump fixture migrates and resumes', rc == 0 and dm['status'] == 'migrated' and rc2 == 0, {'migrate': dm and dm.get('status'), 'run': dr and dr.get('status')})

# ---- 7. general store: migrate, replay by reference and by a freshly compiled native binary
apps = LANGUAGE / 'apps'; g = S / 'inventory.sqlite'; g.unlink(missing_ok=True)
args = ['run', str(apps / 'inventory.prm'), '--input-file', str(apps / 'fixtures' / 'inventory-add.json'), '--store', str(g), '--run-id', 'add-1', '--capabilities', str(apps / 'fixtures' / 'capabilities.json')]
rc0, g0, _ = cli(*args)
pre_own, pre_dump = own_logical(g)
rc, gi, _ = cli('store-info', '--store', str(g))
rc, gm, _ = cli('migrate', '--store', str(g), '--to', 'meta-1')
post_own, post_dump = own_logical(g); bak_own, _ = own_logical(g.with_name(g.name + '.pre-meta-1.bak'))
record('general store (paused inventory run): store-info primordial-general-2; migrate keeps user_version 2, original tables untouched, backup equal to pre-store', rc0 == 0 and g0['status'] == 'paused' and gi['format'] == 'primordial-general-2' and gm['status'] == 'migrated' and gm['user_version'] == 2 and bak_own == pre_own and all(post_dump['tables'][t] == pre_dump['tables'][t] for t in pre_dump['tables']),
       {'status': gm and gm.get('status'), 'user_version': gm and gm.get('user_version'), 'format': gi and gi.get('format')})
rc1, ref, _ = cli(*args)
binary = S / 'inventory-native'; binary.unlink(missing_ok=True)
rcc, comp, cerr = cli('compile', str(apps / 'inventory.prm'), '--output', str(binary))
native = subprocess.run([str(binary), '--input-file', str(apps / 'fixtures' / 'inventory-add.json'), '--store', str(g), '--run-id', 'add-1', '--capabilities', str(apps / 'fixtures' / 'capabilities.json'), '--json'], capture_output=True, text=True, timeout=120, env={'PATH': '/nonexistent'})
try: nat = json.loads(native.stdout)
except ValueError: nat = None
rc_ri, ginfo, _ = cli('store-info', '--store', str(g))
record('migrated general store: reference completes (stock 12); freshly compiled Rust runtime replays it identically with PATH=/nonexistent; meta tables intact after native access', rc1 == 0 and ref['status'] == 'complete' and ref['result']['values'][0]['fields']['stock'] == 12 and rcc == 0 and native.returncode == 0 and nat and nat.get('result') == ref['result'] and 'store_meta' in ginfo['tables'] and len(ginfo['migrations']) == 1,
       {'reference': ref and ref.get('status'), 'compile': comp and comp.get('status'), 'compile_err': cerr[:300], 'native_rc': native.returncode, 'native_stderr': native.stderr[:300], 'native_result_equal': bool(nat) and nat.get('result') == ref['result'], 'binary_sha256': comp and comp.get('binary_sha256')})
# a NEW run id on the migrated general store, driven by the native binary first, then replayed by the reference
native2 = subprocess.run([str(binary), '--input-file', str(apps / 'fixtures' / 'inventory-add.json'), '--store', str(g), '--run-id', 'add-2', '--capabilities', str(apps / 'fixtures' / 'capabilities.json'), '--json'], capture_output=True, text=True, timeout=120, env={'PATH': '/nonexistent'})
rc2, ref2, _ = cli('run', str(apps / 'inventory.prm'), '--input-file', str(apps / 'fixtures' / 'inventory-add.json'), '--store', str(g), '--run-id', 'add-2', '--capabilities', str(apps / 'fixtures' / 'capabilities.json'))
try: nat2 = json.loads(native2.stdout)
except ValueError: nat2 = None
record('new run on the migrated general store started by the native binary, continued by the reference runtime', native2.returncode == 0 and rc2 == 0 and nat2 is not None, {'native': nat2 and nat2.get('status'), 'reference': ref2 and ref2.get('status'), 'ref_result': ref2 and ref2.get('result')})
# unknown-version general store
w = S / 'g-uv9.sqlite'; shutil.copyfile(g, w); db = sqlite3.connect(str(w)); db.execute('PRAGMA user_version=9'); db.commit(); db.close()
reject('general store with user_version 9 -> E_STORE_SCHEMA', w, ['migrate', '--store', str(w), '--to', 'meta-1'], 'E_STORE_SCHEMA')
rr = cli('run', str(apps / 'inventory.prm'), '--input-file', str(apps / 'fixtures' / 'inventory-add.json'), '--store', str(w), '--run-id', 'add-1', '--capabilities', str(apps / 'fixtures' / 'capabilities.json'))
nat9 = subprocess.run([str(binary), '--input-file', str(apps / 'fixtures' / 'inventory-add.json'), '--store', str(w), '--run-id', 'add-1', '--capabilities', str(apps / 'fixtures' / 'capabilities.json'), '--json'], capture_output=True, text=True, timeout=120, env={'PATH': '/nonexistent'})
record('both runtimes refuse a user_version 9 general store', rr[0] == 1 and code(rr[1]) == 'E_STORE_SCHEMA' and nat9.returncode != 0 and 'E_STORE_SCHEMA' in (nat9.stdout + nat9.stderr), {'reference_code': code(rr[1]), 'native_rc': nat9.returncode, 'native_out': (nat9.stdout + nat9.stderr)[:200]})

OUT.write_text(json.dumps(RESULTS, indent=2, default=str) + '\n')
fails = [r for r in RESULTS if r['verdict'] == 'FAIL']
print('\nTOTAL', len(RESULTS), 'FAIL', len(fails))
for f in fails: print('  FAIL', f['probe'])
