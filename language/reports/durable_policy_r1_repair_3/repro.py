# SPDX-License-Identifier: Apache-2.0
"""Repair 3 reproduction for lane durable_policy_r1 (validation/durable_policy_revalidation_r2 W1, M1, timeout text).
Usage: python3.11 repro.py <label> <native-binary>. Runs the real CLI and the given native binary; records return
code, diagnostic code/message, store SHA-256 before/after and the directory listing. One store per section."""
import hashlib, json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path

LABEL, NATIVE = sys.argv[1], Path(sys.argv[2])
REPO = Path('~/Documents/primordial').expanduser()
LANG = REPO / 'language'
PY = str(Path('~/.local/bin/python3.11').expanduser())
PY315 = str(REPO / '.venv/bin/python')
SCRATCH = Path('/private/tmp/durable_policy_r1_repair_3')
PKG = SCRATCH / 'pkg'
LOCK = PKG / 'primordial.lock'
CASE = SCRATCH / f'cases-{LABEL}'
shutil.rmtree(CASE, ignore_errors=True); CASE.mkdir()
HOME = str(Path.home())
GOOD = '{"text": "a"}'

def tilde(t):
    return t.replace(HOME, '~') if isinstance(t, str) else t
def sha(p):
    p = Path(p); return hashlib.sha256(p.read_bytes()).hexdigest()[:16] if p.is_file() else None
def files(d):
    return sorted(p.name for p in Path(d).iterdir())
def env():
    e = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME', 'PRIMORDIAL_LIVE_TRIAL'}}
    e['PYTHONPATH'] = str(LANG); return e
def run(label, argv, *, store=None, interpreter=PY, cwd=PKG):
    if argv[0] == 'native':
        cmd, e = [str(NATIVE), *argv[1:], '--json'], dict(env(), PATH='/nonexistent')
    else:
        cmd, e = [interpreter, '-m', 'primordial', *argv, '--json'], env()
    before = sha(store) if store else None
    proc = subprocess.run(cmd, cwd=cwd, env=e, capture_output=True, text=True, timeout=300)
    after = sha(store) if store else None
    try:
        out = json.loads(proc.stdout) if proc.stdout.strip() else None
    except ValueError:
        out = {'_raw': proc.stdout[:300]}
    d = out.get('diagnostic') if isinstance(out, dict) else None
    code = d.get('code') if isinstance(d, dict) else d
    msg = d.get('message') if isinstance(d, dict) else (out.get('message') if isinstance(out, dict) else None)
    status = out.get('status') if isinstance(out, dict) else None
    listing = files(Path(store).parent) if store else None
    print(f'[{label}] rc={proc.returncode} code={code} status={status} msg={tilde(msg)!r} bytes_unchanged={before == after} files={listing}'
          + (f' stderr={tilde(proc.stderr.strip()[-200:])!r}' if proc.stderr.strip() else ''))
    return {'rc': proc.returncode, 'code': code, 'msg': msg, 'status': status, 'out': out, 'files': listing}

def ref(run_id, store, *extra, lock=True, interpreter=PY):
    a = ['run', 'main.prm'] + (['--lock', str(LOCK)] if lock else [])
    return a + ['--inputs', GOOD, '--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json', *extra]
def nat(run_id, store, *extra, lock=True):
    a = ['native'] + (['--lock', str(LOCK)] if lock else [])
    return a + ['--inputs', GOOD, '--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json', *extra]
def set_hex(st, key, hexbytes):
    db = sqlite3.connect(st); db.execute(f"UPDATE store_meta SET value=CAST(X'{hexbytes}' AS TEXT) WHERE key=?", (key,))
    db.commit(); t = db.execute('SELECT typeof(value), hex(value) FROM store_meta WHERE key=?', (key,)).fetchone(); db.close()
    assert t == ('text', hexbytes.upper()), t
def restore(st):
    db = sqlite3.connect(st)
    for k, v in (('semantics', 'primordial-general-1'), ('format', 'primordial-general-2')):
        db.execute('UPDATE store_meta SET value=? WHERE key=?', (v, k))
    db.commit(); db.close()

print(f'##### repro {LABEL}; native {NATIVE.name} sha256 {hashlib.sha256(NATIVE.read_bytes()).hexdigest()[:16]}')

# ---- W1: WAL-mode store ----
print('\n##### W1: WAL-mode store (switched by hand after migrate)')
wd = CASE / 'wal'; wd.mkdir(); w = wd / 'w.sqlite'
r0 = run('W0 nat mints r1 (lock)', nat('r1', w), store=w); RESULT = r0['out']['result']
run('W0 migrate meta-1', ['migrate', '--store', str(w), '--to', 'meta-1'], store=w, cwd=wd)
db = sqlite3.connect(w); mode = db.execute('PRAGMA journal_mode=WAL').fetchone()[0]; db.commit(); db.close()
print('W0 journal_mode ->', mode, 'files', files(wd), 'header bytes 18/19 =', list(w.read_bytes()[18:20]))
r = subprocess.run(['/usr/bin/sqlite3', '-readonly', str(w), 'SELECT count(*) FROM g_runs'], capture_output=True, text=True)
print(f'W0 Apple /usr/bin/sqlite3 -readonly on the WAL store without -shm: rc={r.returncode} out={r.stdout.strip()!r} err={r.stderr.strip()!r} files={files(wd)}')
for p in (w.with_name('w.sqlite-wal'), w.with_name('w.sqlite-shm')):
    p.unlink(missing_ok=True)
for name, argv in (('ref resume (no lock)', ref('r1', w, lock=False)), ('nat resume (no lock)', nat('r1', w, lock=False)),
                   ('nat resume (lock)', nat('r1', w)),
                   ('ref runtime-inspect', ['runtime-inspect', '--store', str(w), '--run-id', 'r1']),
                   ('nat runtime-inspect', ['native', 'runtime-inspect', '--store', str(w), '--run-id', 'r1']),
                   ('ref new id r2 (lock)', ref('r2', w)), ('nat new id r3 (lock)', nat('r3', w)),
                   ('ref resume r3 (no lock)', ref('r3', w, lock=False)), ('nat resume r2 (no lock)', nat('r2', w, lock=False))):
    r = run(f'W1 {name}', argv, store=w)
    if r['out'] and 'result' in r['out']:
        print(f'     identical artifact to r1: {r["out"]["result"] == RESULT}')
    for p in (w.with_name('w.sqlite-wal'), w.with_name('w.sqlite-shm')):
        p.unlink(missing_ok=True)
db = sqlite3.connect(w); print('W1 g_runs after:', [x[0] for x in db.execute('SELECT id FROM g_runs ORDER BY id')], 'journal_mode', db.execute('PRAGMA journal_mode').fetchone()[0]); db.close()
for p in (w.with_name('w.sqlite-wal'), w.with_name('w.sqlite-shm')):
    p.unlink(missing_ok=True)
set_hex(w, 'semantics', 'ff00fe')
for name, argv in (('ref resume (no lock)', ref('r1', w, lock=False)), ('nat resume (no lock)', nat('r1', w, lock=False)),
                   ('ref runtime-inspect', ['runtime-inspect', '--store', str(w), '--run-id', 'r1']),
                   ('nat runtime-inspect', ['native', 'runtime-inspect', '--store', str(w), '--run-id', 'r1'])):
    run(f'W2 undecodable declaration | {name}', argv, store=w)
    for p in (w.with_name('w.sqlite-wal'), w.with_name('w.sqlite-shm')):
        p.unlink(missing_ok=True)
restore(w)

# ---- M1: valid text declarations ----
print('\n##### M1: valid-text declaration rendering (reference vs native runtime-inspect, same store)')
md = CASE / 'm1'; md.mkdir(); m = md / 'm.sqlite'
run('M0 ref mints r1 (lock)', ref('r1', m), store=m)
run('M0 migrate meta-1', ['migrate', '--store', str(m), '--to', 'meta-1'], store=m, cwd=md)
CASES = [('newline', '0a'), ('backslash', '5c'), ('DEL', '7f'), ('NUL', '00'), ('NEL U+0085', 'c285'), ("two quotes ''", '2727'),
         ('right value + NUL', bytes('primordial-general-1', 'ascii').hex() + '00'), ('backslashes and both quotes', '5c5c2722'),
         ('tab CR', '090d'), ('NBSP U+00A0', 'c2a0'), ('ZWSP U+200B', 'e2808b'), ('LINE SEP U+2028', 'e280a8'),
         ('U+1FA89 (assigned after Unicode 14)', 'f09faa89'), ('emoji U+1F600', 'f09f9880'), ('plain other-engine', bytes('other-engine', 'ascii').hex())]
agree = 0
for name, hx in CASES:
    set_hex(m, 'semantics', hx)
    a = run(f'M1 {name} {hx} | ref', ['runtime-inspect', '--store', str(m), '--run-id', 'r1'], store=m)
    b = run(f'M1 {name} {hx} | nat', ['native', 'runtime-inspect', '--store', str(m), '--run-id', 'r1'], store=m)
    c = run(f'M1 {name} {hx} | ref 3.15', ['runtime-inspect', '--store', str(m), '--run-id', 'r1'], store=m, interpreter=PY315)
    same = a['msg'] == b['msg'] == c['msg']; agree += same
    print(f'     -> codes {a["code"]}/{b["code"]}/{c["code"]}; messages {"IDENTICAL" if same else "DIFFER"} (ref 3.11 vs native vs ref 3.15)')
print(f'M1 summary: {agree}/{len(CASES)} cases with one message on reference 3.11, native and reference 3.15')
restore(m)
run('M1 restored | ref resume (no lock)', ref('r1', m, lock=False), store=m)
run('M1 restored | nat resume (no lock)', nat('r1', m, lock=False), store=m)

# ---- Timeout message ----
print('\n##### T: --timeout 0 / -1 message text (fresh path, both engines, with and without lock)')
td = CASE / 'timeout'; td.mkdir(); t = td / 't.sqlite'
for val in ('0', '-1', 'nan', 'inf', 'abc'):
    for name, mk in (('ref', ref), ('nat', nat)):
        for lock in (True, False):
            run(f'T --timeout {val} | {name} lock={lock}', mk('job', t, '--timeout', val, lock=lock), store=t)
print('T files after:', files(td))
