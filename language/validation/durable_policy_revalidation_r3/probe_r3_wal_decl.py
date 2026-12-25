# SPDX-License-Identifier: Apache-2.0
"""Round-3 validator probe (lane durable_policy_revalidation_r3): W1 (WAL-mode store on both engines), M1 (valid-text
declaration rendering on reference 3.11, reference 3.15 and native, with the expected message computed HERE from the
design rule in design/migration.md "Repair 3", not read from either engine), and the `--timeout` / numeric-budget
parsing texts. Independent of the lane's tests and of the repair's repro.py; read-only on the product."""
import json, os, shutil, sqlite3, subprocess, sys, threading
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import *

CASE = SCRATCH / 'r3_wal_decl'
shutil.rmtree(CASE, ignore_errors=True); CASE.mkdir(parents=True)
LOCK = PKG / 'primordial.lock'
GOOD = '{"text": "a"}'
REM = LANG / 'examples/remembrance.prm'
GR = 'store.read,store.write,model.call,outbox.write'
APPLE_SQLITE = '/usr/bin/sqlite3'

def ref(run_id, store, *extra, lock=True, interpreter=PY, inputs=GOOD):
    a = ['run', 'main.prm'] + (['--lock', str(LOCK)] if lock else [])
    return a + ['--inputs', inputs, '--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json', *extra]
def nat(run_id, store, *extra, lock=True, inputs=GOOD):
    a = ['native'] + (['--lock', str(LOCK)] if lock else [])
    return a + ['--inputs', inputs, '--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json', *extra]
def set_hex(st, key, hexbytes):
    db = sqlite3.connect(st); db.execute(f"UPDATE store_meta SET value=CAST(X'{hexbytes}' AS TEXT) WHERE key=?", (key,))
    db.commit(); t = db.execute('SELECT typeof(value), hex(value) FROM store_meta WHERE key=?', (key,)).fetchone(); db.close()
    assert t == ('text', hexbytes.upper()), t
def restore(st, semantics='primordial-general-1', fmt='primordial-general-2'):
    db = sqlite3.connect(st)
    for k, v in (('semantics', semantics), ('format', fmt)):
        db.execute('UPDATE store_meta SET value=? WHERE key=?', (v, k))
    db.commit(); db.close()
def side(st):
    return sorted(p.name for p in Path(st).parent.iterdir() if p.name.startswith(Path(st).name + '-'))
def clear_side(st, why):
    removed = []
    for s in ('-wal', '-shm', '-journal'):
        p = Path(str(st) + s)
        if p.exists():
            p.unlink(); removed.append(p.name)
    if removed:
        note(f'cleared side files {removed}', why)
def header_wal(st):
    b = Path(st).read_bytes()[:100]
    return b[18] == 2 and b[19] == 2

# ------------------------------------------------------------------------------------------------------
print('\n##### A. W1: WAL-mode store (switched by hand after migrate), both engines, HEAD 510e7db')
wd = CASE / 'wal'; wd.mkdir(); w = wd / 'w.sqlite'
r = run('A0 native mints r1 (lock)', nat('r1', w), store=w, expect={'returncode': 0, 'status': 'complete'}); RESULT = r['stdout_json']['result']
run('A0 migrate --to meta-1', ['migrate', '--store', str(w), '--to', 'meta-1'], cwd=wd, store=w, expect={'returncode': 0, 'status': 'migrated'})
db = sqlite3.connect(w); mode = db.execute('PRAGMA journal_mode=WAL').fetchone()[0]; db.commit(); db.close()
check('A0 journal_mode is wal, header bytes 18/19 == 2, no side files after Python closed', mode == 'wal' and header_wal(w) and side(w) == [], (mode, side(w)))
p = subprocess.run([APPLE_SQLITE, '-readonly', str(w), 'SELECT count(*) FROM g_runs'], capture_output=True, text=True)
note('A0 Apple /usr/bin/sqlite3 -readonly plain open of the WAL store without -shm (library behaviour, not the product)', (p.returncode, p.stdout.strip(), p.stderr.strip(), side(w)))
clear_side(w, 'after the Apple sqlite3 probe')
p = subprocess.run([APPLE_SQLITE, '-readonly', f'file:{w}?immutable=1', 'SELECT count(*) FROM g_runs'], capture_output=True, text=True)
note('A0 Apple sqlite3 -readonly immutable=1', (p.returncode, p.stdout.strip(), p.stderr.strip(), side(w)))
clear_side(w, 'after the Apple sqlite3 probe')

# A1 read-only surfaces must create nothing
for name, argv in (('ref runtime-inspect', ['runtime-inspect', '--store', str(w), '--run-id', 'r1']),
                   ('nat runtime-inspect', ['native', 'runtime-inspect', '--store', str(w), '--run-id', 'r1']),
                   ('ref 3.15 runtime-inspect', ['runtime-inspect', '--store', str(w), '--run-id', 'r1'])):
    interp = PY315 if '3.15' in name else PY
    run(f'A1 {name} on the WAL store: rc 0, no file created, bytes unchanged', argv, store=w, watch_dir=wd, interpreter=interp,
        expect={'returncode': 0, 'bytes_unchanged': True, 'dir_unchanged': True})
# A2 lock policy consults run_exists read-only: lockless NEW identity must be refused with no file created
for name, mk in (('ref', ref), ('nat', nat)):
    run(f'A2 {name}: lockless new identity on the WAL store -> E_LOCK_REQUIRED, no file created', mk('zz', w, lock=False), store=w, watch_dir=wd,
        expect={'returncode': 1, 'code': 'E_LOCK_REQUIRED', 'bytes_unchanged': True, 'dir_unchanged': True})
# A3 lockless resume on both engines (W1 proper)
for name, mk in (('ref', ref), ('nat', nat), ('ref 3.15', ref)):
    interp = PY315 if '3.15' in name else PY
    r = run(f'A3 {name}: lockless resume of r1 on the WAL store', mk('r1', w, lock=False), store=w, interpreter=interp, expect={'returncode': 0, 'status': 'complete'})
    check(f'A3 {name}: identical artifact to the minting run', (r['stdout_json'] or {}).get('result') == RESULT, r['code'])
    note(f'A3 {name}: side files after the read-write resume (library behaviour: Apple SQLite keeps -wal/-shm, Python removes them)', side(w))
    clear_side(w, f'after {name} read-write resume; documented in design/lockfile.md Repair 3')
# A4 new identities with locks on both engines then cross-engine lockless resume
r2 = run('A4 ref new id r2 (lock) on the WAL store', ref('r2', w), store=w, expect={'returncode': 0, 'status': 'complete'}); clear_side(w, 'after ref r2')
r3 = run('A4 nat new id r3 (lock) on the WAL store', nat('r3', w), store=w, expect={'returncode': 0, 'status': 'complete'}); clear_side(w, 'after nat r3')
x = run('A4 ref resumes native r3 lockless', ref('r3', w, lock=False), store=w, expect={'returncode': 0, 'status': 'complete'}); check('A4 ref/r3 identical', x['stdout_json']['result'] == r3['stdout_json']['result']); clear_side(w, 'after')
x = run('A4 nat resumes ref r2 lockless', nat('r2', w, lock=False), store=w, expect={'returncode': 0, 'status': 'complete'}); check('A4 nat/r2 identical', x['stdout_json']['result'] == r2['stdout_json']['result']); clear_side(w, 'after')
db = sqlite3.connect(w); ids = [x[0] for x in db.execute('SELECT id FROM g_runs ORDER BY id')]; jm = db.execute('PRAGMA journal_mode').fetchone()[0]; ic = db.execute('PRAGMA integrity_check').fetchone()[0]; db.close(); clear_side(w, 'after my own check connection')
check('A4 g_runs == [r1, r2, r3], journal_mode still wal, integrity ok', ids == ['r1', 'r2', 'r3'] and jm == 'wal' and ic == 'ok', (ids, jm, ic))

# A5 concurrency: 4 ref + 4 nat lockless resumes of r1 at once on the WAL store
procs = []
for i in range(4):
    for argv in (ref('r1', w, lock=False), nat('r1', w, lock=False)):
        cmd, forced = command_for(argv); env = env_for(); env.update(forced or {})
        procs.append(subprocess.Popen(cmd, cwd=PKG, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True))
outs = [(p.wait(timeout=300), p.stdout.read(), p.stderr.read()) for p in procs]
ok = 0
for rc, so, se in outs:
    try:
        o = json.loads(so)
    except ValueError:
        o = {'_raw': so[:200]}
    ok += (rc == 0 and o.get('status') == 'complete' and o.get('result') == RESULT)
    if rc != 0:
        note('A5 concurrent resume non-zero', (rc, o.get('diagnostic'), tilde(se[-200:])))
check('A5 8 concurrent lockless resumes (4 ref + 4 nat) on the WAL store all complete with the identical artifact', ok == 8, f'{ok}/8')
db = sqlite3.connect(w); ic = db.execute('PRAGMA integrity_check').fetchone()[0]; ids = [x[0] for x in db.execute('SELECT id FROM g_runs ORDER BY id')]; db.close(); clear_side(w, 'after my own check connection')
check('A5 store intact after the race', ic == 'ok' and ids == ['r1', 'r2', 'r3'], (ic, ids))

# A6 an empty -shm beside the store (predicate false -> mode=ro path): both engines must still answer and change no byte
Path(str(w) + '-shm').write_bytes(b'')
for name, argv in (('ref runtime-inspect', ['runtime-inspect', '--store', str(w), '--run-id', 'r1']), ('nat runtime-inspect', ['native', 'runtime-inspect', '--store', str(w), '--run-id', 'r1']),
                   ('ref lockless resume', ref('r1', w, lock=False)), ('nat lockless resume', nat('r1', w, lock=False))):
    r = run(f'A6 empty -shm present (not the immutable path) | {name}', argv, store=w, expect={'bytes_unchanged': True})
    note(f'A6 {name}: rc/code/status and side files', (r['returncode'], r['code'], r['status'], side(w)))
    check(f'A6 {name}: no traceback or panic', 'Traceback' not in r['stderr'] and 'panicked' not in r['stderr'], r['stderr'][-200:])
clear_side(w, 'A6 done')

# A7 a -wal that holds frames and no -shm (documented limit: mode=ro on both; the Apple build may refuse)
fd = CASE / 'wal_frames'; fd.mkdir(); f = fd / 'w.sqlite'
src = sqlite3.connect(w); src.execute('PRAGMA wal_autocheckpoint=0'); src.execute("UPDATE store_meta SET value=value WHERE key='semantics'"); src.commit()
shutil.copy2(w, f); shutil.copy2(str(w) + '-wal', str(f) + '-wal')
src.close(); clear_side(w, 'after producing frames')
note('A7 copy with frames: -wal size and no -shm', (os.path.getsize(str(f) + '-wal'), side(f)))
for name, argv in (('ref runtime-inspect', ['runtime-inspect', '--store', str(f), '--run-id', 'r1']), ('nat runtime-inspect', ['native', 'runtime-inspect', '--store', str(f), '--run-id', 'r1']),
                   ('ref lockless resume', ref('r1', f, lock=False)), ('nat lockless resume', nat('r1', f, lock=False))):
    r = run(f'A7 -wal with frames, no -shm | {name}', argv, store=f, expect={'bytes_unchanged': True} if 'inspect' in name else None)
    note(f'A7 {name}: rc/code/status/message and side files', (r['returncode'], r['code'], r['status'], (r['message'] or '')[:120], side(f)))
    check(f'A7 {name}: a decision or success, no traceback/panic', 'Traceback' not in r['stderr'] and 'panicked' not in r['stderr'], r['stderr'][-200:])
    for s in ('-shm',):
        pp = Path(str(f) + s)
        if pp.exists(): pp.unlink(); note(f'A7 removed {pp.name} created by {name}', '')

# A8 undecodable declaration on the WAL store: four surfaces, one message, read-only ones create nothing
clear_side(w, 'before A8')
set_hex(w, 'semantics', 'ff00fe'); clear_side(w, 'after my UPDATE')
expected_msg = "Store declares semantics " + repr(bytes.fromhex('ff00fe')) + "; this engine is primordial-general-1. Nothing was changed"
msgs = {}
for name, argv in (('ref runtime-inspect', ['runtime-inspect', '--store', str(w), '--run-id', 'r1']), ('nat runtime-inspect', ['native', 'runtime-inspect', '--store', str(w), '--run-id', 'r1'])):
    r = run(f'A8 undecodable declaration, WAL store | {name}', argv, store=w, watch_dir=wd, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True, 'dir_unchanged': True}); msgs[name] = r['message']
for name, argv in (('ref lockless resume', ref('r1', w, lock=False)), ('nat lockless resume', nat('r1', w, lock=False))):
    r = run(f'A8 undecodable declaration, WAL store | {name}', argv, store=w, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True}); msgs[name] = r['message']
    note(f'A8 {name} side files after the refused read-write open', side(w)); clear_side(w, 'after refused read-write open (documented)')
check('A8 one message on all four surfaces, equal to the validator-computed repr(bytes) text', len(set(msgs.values())) == 1 and expected_msg in msgs.values(), msgs)
restore(w); clear_side(w, 'after restore')
r = run('A8 restored: nat lockless resume', nat('r1', w, lock=False), store=w, expect={'returncode': 0, 'status': 'complete'}); check('A8 restored identical', r['stdout_json']['result'] == RESULT); clear_side(w, 'end of A')

# ------------------------------------------------------------------------------------------------------
print('\n##### B. M1: valid-text declaration rendering; expected message computed by the validator from the design rule')
def my_repr(text):
    """Validator's reading of design/migration.md Repair 3: repr's quote choice; backslash, the quote, tab, newline,
    return escaped; other C0, DEL and C1 (U+0080-U+009F) as \\xhh; everything else literal."""
    q = '"' if ("'" in text and '"' not in text) else "'"
    out = q
    for ch in text:
        o = ord(ch)
        if ch == '\\': out += '\\\\'
        elif ch == q: out += '\\' + q
        elif ch == '\t': out += '\\t'
        elif ch == '\n': out += '\\n'
        elif ch == '\r': out += '\\r'
        elif o < 0x20 or 0x7f <= o <= 0x9f: out += '\\x%02x' % o
        else: out += ch
    return out + q
def expected(key, text, engine='primordial-general-1'):
    return 'Store declares ' + key + ' ' + my_repr(text) + '; this engine is ' + engine + '. Nothing was changed'

TEXTS = [('newline', '\n'), ('backslash', '\\'), ('DEL', '\x7f'), ('NUL', '\x00'), ('NEL U+0085', '\x85'), ("two quotes ''", "''"),
         ('right value + NUL', 'primordial-general-1\x00'), ('backslashes and both quotes', '\\\\\'"'), ('tab CR', '\t\r'), ('NBSP', '\xa0'),
         ('ZWSP U+200B', '​'), ('LINE SEP U+2028', ' '), ('U+1FA89 (Unicode 15+)', '\U0001fa89'), ('emoji', '\U0001f600'), ('plain other-engine', 'other-engine'),
         ('double quote only', '"'), ('single quote only', "'"), ('ANSI escape', '\x1b[31mred\x1b[0m'), ('all C1 controls', ''.join(chr(c) for c in range(0x80, 0xa0))),
         ('C1/NBSP boundary', '\x9f\xa0'), ('RLO U+202E', 'abc‮def'), ('BOM U+FEFF', '﻿'), ('U+FFFD', '�'), ('private use U+E000', ''),
         ('U+10FFFF', '\U0010ffff'), ('NFD e-acute', 'é'), ('5000 x + newline', 'x' * 5000 + '\n'), ('VT FF', '\x0b\x0c'),
         ('trailing space', 'primordial-general-1 '), ('case variant', 'Primordial-General-1'), ('all C0 controls', ''.join(chr(c) for c in range(0x20))),
         ('sharp s', 'stra\xdfe'), ('empty', ''), ('mixed everything', 'a\'"\\\t\n\r\x00\x7f\x80\x9f\xa0 \U0001f600')]
md = CASE / 'm1'; md.mkdir(); m = md / 'm.sqlite'
r = run('B0 ref mints r1 (lock)', ref('r1', m), store=m, expect={'returncode': 0, 'status': 'complete'}); MRES = r['stdout_json']['result']
run('B0 migrate', ['migrate', '--store', str(m), '--to', 'meta-1'], cwd=md, store=m, expect={'returncode': 0, 'status': 'migrated'})
receipt = md / 'receipt.json'; receipt.write_text(json.dumps({'receipt_id': 'r', 'intent': {}, 'text': 't', 'evidence': {'kind': 'operator-observation'}}))
agree = 0; rows = []
for i, (name, text) in enumerate(TEXTS):
    hx = text.encode('utf-8').hex(); set_hex(m, 'semantics', hx)
    exp = expected('semantics', text)
    surfaces = [('ref 3.11 inspect', ['runtime-inspect', '--store', str(m), '--run-id', 'r1'], PY), ('nat inspect', ['native', 'runtime-inspect', '--store', str(m), '--run-id', 'r1'], PY),
                ('ref 3.15 inspect', ['runtime-inspect', '--store', str(m), '--run-id', 'r1'], PY315)]
    if i < 8 or name in ('double quote only', 'single quote only', 'all C1 controls', 'mixed everything'):
        surfaces += [('ref resume', ref('r1', m, lock=False), PY), ('nat resume', nat('r1', m, lock=False), PY), ('ref new id (lock)', ref('n' + str(i), m), PY), ('nat new id (lock)', nat('n' + str(i), m), PY),
                     ('ref reconcile', ['reconcile', '--store', str(m), '--run-id', 'r1', '--address', 'a', '--receipt', str(receipt), '--attest'], PY),
                     ('nat reconcile', ['native', 'reconcile', '--store', str(m), '--run-id', 'r1', '--address', 'a', '--receipt', str(receipt), '--attest'], PY)]
    got = {}
    for sname, argv, interp in surfaces:
        r = run(f'B1 [{i}] {name} | {sname}', argv, store=m, interpreter=interp, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True, 'sidecars_after': []})
        got[sname] = r['message']
    same = all(v == exp for v in got.values()); agree += same
    rows.append((name, same, {k: (v[:90] + '...' if v and len(v) > 90 else v) for k, v in got.items()} if not same else 'all equal to validator oracle'))
    check(f'B1 [{i}] {name}: every surface says the validator-computed message ({len(got)} surfaces)', same, '' if same else {'expected': exp[:160], 'got': {k: (v or '')[:160] for k, v in got.items()}})
print(f'B1 summary: {agree}/{len(TEXTS)} texts with one message equal to the validator oracle on every surface')
# format cell too
set_hex(m, 'format', '\n'.encode().hex())
got = {}
for sname, argv, interp in (('ref 3.11 inspect', ['runtime-inspect', '--store', str(m), '--run-id', 'r1'], PY), ('nat inspect', ['native', 'runtime-inspect', '--store', str(m), '--run-id', 'r1'], PY), ('ref 3.15 inspect', ['runtime-inspect', '--store', str(m), '--run-id', 'r1'], PY315)):
    r = run(f'B2 format cell newline | {sname}', argv, store=m, interpreter=interp, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True}); got[sname] = r['message']
check('B2 format cell: one message equal to the oracle (format named first on every engine)', all(v == 'Store declares format ' + my_repr('\n') + '; this engine is primordial-general-2. Nothing was changed' for v in got.values()), got)
restore(m)
for sname, argv in (('ref', ref('r1', m, lock=False)), ('nat', nat('r1', m, lock=False))):
    r = run(f'B3 restored | {sname} lockless resume', argv, store=m, expect={'returncode': 0, 'status': 'complete'}); check(f'B3 {sname} identical', r['stdout_json']['result'] == MRES)
# Python repr vs the rule: show where repr would have differed (information, the oracle is the rule)
diff_repr = [name for name, text in TEXTS if repr(text) != my_repr(text)]
note('B4 texts where Python 3.11 repr(str) differs from the documented rule (so repr is not the oracle)', diff_repr)

# legacy engine on the migrated seed (3.11 and 3.15): expected message with this engine 0.1.0
ld = CASE / 'legacy'; ld.mkdir(); l = ld / 'seed.sqlite'; shutil.copy(SEED, l)
run('B5 migrate the seed copy', ['migrate', '--store', str(l), '--to', 'meta-1'], cwd=ld, store=l, expect={'returncode': 0, 'status': 'migrated'})
for name, text in (("it's newline", "it's\n"), ('C1 and quote mix', '\x85\'"\\'), ('U+1FA89', '\U0001fa89')):
    set_hex(l, 'semantics', text.encode().hex()); exp = expected('semantics', text, '0.1.0'); got = {}
    for interp_name, interp in (('3.11', PY), ('3.15', PY315)):
        for sname, argv in (('run resume', ['run', str(REM), '--store', str(l), '--run-id', 'remembrance', '--allow', GR]), ('inspect', ['inspect', '--store', str(l), '--run-id', 'remembrance'])):
            r = run(f'B5 legacy {interp_name} {sname} | {name}', argv, store=l, interpreter=interp, cwd=ld, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True}); got[interp_name + ' ' + sname] = r['message']
    check(f'B5 legacy engine renders {name!r} per the rule on 3.11 and 3.15', all(v == exp for v in got.values()), {'expected': exp, 'got': got})
restore(l, semantics='0.1.0', fmt='primordial-core-1')
r = run('B5 restored legacy inspect', ['inspect', '--store', str(l), '--run-id', 'remembrance'], store=l, cwd=ld, expect={'returncode': 0, 'bytes_unchanged': True})

# ------------------------------------------------------------------------------------------------------
print('\n##### C. --timeout text and numeric option parsing on both engines (fresh path per case, lock and no lock)')
td = CASE / 'timeout'; td.mkdir()
TVALS = ['0', '-1', 'nan', 'inf', '-inf', 'abc', '1e400', '-0', '0.0', ' 5', '5 ', '5_0', '+5', '1E1', 'infinity', 'NaN', '0x10', '', '1e-400', '0.5']
table = {}
for val in TVALS:
    for ename, mk in (('ref', ref), ('nat', nat)):
        for lock in (True, False):
            d = td / f'{TVALS.index(val)}-{ename}-{"lock" if lock else "nolock"}'; d.mkdir(); st = d / 't.sqlite'
            r = run(f'C1 --timeout {val!r} | {ename} lock={lock}', mk('job', st, '--timeout', val, lock=lock), store=st, watch_dir=d)
            table[(val, ename, lock)] = (r['returncode'], r['code'], r['message'] if r['code'] else r['status'], r['store_exists_after'], len(r['dir_after']))
for val in TVALS:
    rows = {k[1] + ('/lock' if k[2] else '/nolock'): v for k, v in table.items() if k[0] == val}
    refc, natc = table[(val, 'ref', True)], table[(val, 'nat', True)]
    rejected_both = refc[1] is not None and natc[1] is not None
    if rejected_both:
        check(f'C1 --timeout {val!r}: both engines reject with one code and one message (lock)', refc[1] == natc[1] and refc[2] == natc[2] and not refc[3] and not natc[3], rows)
    else:
        check(f'C1 --timeout {val!r}: both engines agree on acceptance (lock) [accepted on: ref={refc[1] is None} nat={natc[1] is None}]', (refc[1] is None) == (natc[1] is None), rows)
    note(f'C1 --timeout {val!r} table', rows)
BUDGETS = {'--max-calls': ['-1', '0', '1.5', 'abc', ' 5', '+5', '5_0', '٥', '18446744073709551616', '18446744073709551615', '-0'],
           '--max-output-bytes': ['-1', ' 5', '+5', '5_0', '٥'],
           '--fuel': ['0', '-3', 'abc', ' 7', '+7', '7_0', '٧'],
           '--depth-limit': ['0', '257', '-1', ' 5', '+5', '٥']}
bd = CASE / 'budgets'; bd.mkdir(); n = 0
for flag, vals in BUDGETS.items():
    for val in vals:
        row = {}
        for ename, mk in (('ref', ref), ('nat', nat)):
            d = bd / f'{n}-{ename}'; d.mkdir(); st = d / 't.sqlite'; n += 1
            r = run(f'C2 {flag} {val!r} | {ename} (lock)', mk('job', st, flag, val), store=st, watch_dir=d)
            row[ename] = (r['returncode'], r['code'], r['status'], r['store_exists_after'])
        agree_acc = (row['ref'][1] is None) == (row['nat'][1] is None)
        check(f'C2 {flag} {val!r}: engines agree on acceptance/rejection', agree_acc, row)
        if not agree_acc or (row['ref'][1] and row['nat'][1] and row['ref'][1] != row['nat'][1]):
            note(f'C2 DIVERGENCE {flag} {val!r}', row)
save('r3_wal_decl_results.json')
