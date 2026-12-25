# SPDX-License-Identifier: Apache-2.0
"""Round-2 revalidation of the two defects left open by durable_policy_revalidation_r1 and repaired per
reports/durable_policy_r1_repair_2.md, plus a fresh adversarial pass around them.

N4: native judged --max-calls after the lock policy (lockless + negative counter -> E_LOCK_REQUIRED on native,
    E_BUDGET on the reference). Expected now: E_BUDGET on both engines, with and without --lock, no store created,
    an existing store untouched; doubly faulty invocations (counter + bad run id, counter + bad inputs) name one code.
N5: a TEXT store_meta cell whose bytes are not UTF-8 was E_HOST_IO on the reference and a caught panic on native.
    Expected now: E_STORE_SEMANTICS on the legacy, reference and native engines with one message that equals
    'Store declares <key> ' + repr(bytes) + '; this engine is <expected>. Nothing was changed' (repr computed here,
    not read from the product), bytes unchanged, no sidecar, no identity minted; store-info exit 0 describing
    {'invalid_utf8_hex': ...}; migrate refuses E_STORE_SEMANTICS without a traceback.
Fresh: many byte strings (truncated/overlong/surrogate/over-range UTF-8, quote mixes, NUL, right value + one bad byte),
    undecodable keys, BLOB keys, both cells, undecodable data cells in a never-migrated store (migrate must still
    back up and verify), unknown-schema stores (the adjacent require_migratable TypeError), Python 3.15 spot checks."""
import json, shutil, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import *

CASE = SCRATCH / 'n4_n5'
shutil.rmtree(CASE, ignore_errors=True); CASE.mkdir()
LOCK = PKG / 'primordial.lock'
GOOD = '{"text": "a"}'
REM = LANG / 'examples/remembrance.prm'
GR = 'store.read,store.write,model.call,outbox.write'
receipt = CASE / 'receipt.json'; receipt.write_text(json.dumps({'receipt_id': 'r', 'intent': {}, 'text': 't', 'evidence': {'kind': 'operator-observation'}}))

def ref(run_id, store, *extra, lock=True, inputs=GOOD, interpreter=PY):
    a = ['run', 'main.prm'] + (['--lock', str(LOCK)] if lock else [])
    if inputs is not None: a += ['--inputs', inputs]
    return a + ['--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json', *extra]

def nat(run_id, store, *extra, lock=True, inputs=GOOD):
    a = ['native'] + (['--lock', str(LOCK)] if lock else [])
    if inputs is not None: a += ['--inputs', inputs]
    return a + ['--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json', *extra]

ENGINES = {'reference': ref, 'native': nat}

# ---------------------------------------------------------------- N4 -----------------------------------------------
print('\n##### N4: host budgets are judged before the lock policy on both engines')
N4_CASES = [
    ('max-calls -1', 'E_BUDGET', ('--max-calls', '-1'), 'job'),
    ('max-output-bytes -1', 'E_BUDGET', ('--max-output-bytes', '-1'), 'job'),
    ('timeout 0', 'E_BUDGET', ('--timeout', '0'), 'job'),
    ('timeout -1', 'E_BUDGET', ('--timeout', '-1'), 'job'),
    ('max-calls -1 + bad run id (order)', 'E_BUDGET', ('--max-calls', '-1'), 'bad id'),
    ('max-calls -1 + fuel 0 (order)', 'E_BUDGET', ('--max-calls', '-1', '--fuel', '0'), 'job'),
    ('max-calls 1.5 (record)', None, ('--max-calls', '1.5'), 'job'),
    ('max-calls abc (record)', None, ('--max-calls', 'abc'), 'job'),
    ('max-calls 2**64 (record)', None, ('--max-calls', str(2 ** 64)), 'job'),
    ('max-output-bytes 2**64 (record)', None, ('--max-output-bytes', str(2 ** 64)), 'job'),
]
n4_codes = {}
for i, (tag, expected, extra, run_id) in enumerate(N4_CASES):
    row = {}
    for engine, mk in ENGINES.items():
        for lock in (True, False):
            d = CASE / f'n4-{i}-{engine}-{"lock" if lock else "nolock"}'; d.mkdir(); st = d / 'store.sqlite'
            exp = {'store_exists_after': False, 'dir_unchanged': True}
            if expected: exp.update(returncode=1, code=expected)
            r = run(f'N4.{i} {tag} [{engine}, {"lock" if lock else "no lock"}] fresh path', mk(run_id, st, *extra, lock=lock), store=st, watch_dir=d, expect=exp)
            row[f'{engine}/{"lock" if lock else "nolock"}'] = (r['returncode'], r['code'], r['message'])
    n4_codes[tag] = row
    if expected:
        check(f'N4.{i} {tag}: both engines, with and without lock, name {expected} with one message', len({v[1:] for v in row.values()}) == 1 and all(v[1] == expected for v in row.values()), row)
    else:
        note(f'N4.{i} {tag}: codes', row)
# existing stores: bytes and g_runs unchanged
for engine, mk in ENGINES.items():
    st = CASE / f'n4-existing-{engine}.sqlite'
    run(f'N4.E {engine}: mint ok (lock)', mk('ok', st), store=st, expect={'returncode': 0, 'status': 'complete'})
    for tag, expected, extra, run_id in N4_CASES[:4]:
        for rid in ('ok', 'new'):
            for lock in (True, False):
                run(f'N4.E {tag} [{engine}, {rid}, {"lock" if lock else "no lock"}] existing store', mk(rid, st, *extra, lock=lock), store=st, expect={'returncode': 1, 'code': expected, 'bytes_unchanged': True, 'sidecars_after': []})
    db = sqlite3.connect(st); ids = [x[0] for x in db.execute('SELECT id FROM g_runs')]; db.close()
    check(f'N4.E {engine}: g_runs still exactly [ok]', ids == ['ok'], ids)
    r = run(f'N4.E {engine}: resume ok still completes', mk('ok', st, lock=False), store=st, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True})

# ---------------------------------------------------------------- N5 -----------------------------------------------
print('\n##### N5: undecodable TEXT store_meta cells are E_STORE_SEMANTICS on every engine')
def tamper_hex(st, key, hexbytes, as_blob=False):
    db = sqlite3.connect(st)
    db.execute(f"UPDATE store_meta SET value=CAST(X'{hexbytes}' AS {'BLOB' if as_blob else 'TEXT'}) WHERE key=?", (key,))
    db.commit()
    t = db.execute('SELECT typeof(value), hex(value) FROM store_meta WHERE key=?', (key,)).fetchone(); db.close()
    return t
def restore(st):
    db = sqlite3.connect(st)
    for k, v in (('semantics', 'primordial-general-1'), ('format', 'primordial-general-2')):
        db.execute('UPDATE store_meta SET value=? WHERE key=?', (v, k))
    db.commit(); db.close()
def g_runs(st):
    db = sqlite3.connect(st); ids = sorted(x[0] for x in db.execute('SELECT id FROM g_runs')); db.close(); return ids

g = CASE / 'g.sqlite'
r1 = run('N5.0 reference mints ref-1 (lock)', ref('ref-1', g), store=g, expect={'returncode': 0, 'status': 'complete'})
r2 = run('N5.0 native mints nat-1 (lock)', nat('nat-1', g), store=g, expect={'returncode': 0, 'status': 'complete'})
check('N5.0 same artifact on both engines', r1['stdout_json']['result'] == r2['stdout_json']['result'])
RESULT = r1['stdout_json']['result']
run('N5.0 migrate meta-1', ['migrate', '--store', str(g), '--to', 'meta-1'], cwd=CASE, store=g, expect={'returncode': 0, 'status': 'migrated'})
base_info = run('N5.0 store-info baseline', ['store-info', '--store', str(g)], cwd=CASE, store=g, expect={'returncode': 0, 'bytes_unchanged': True})['stdout_json']
check('N5.0 baseline store-info known, no conflict', base_info.get('status') == 'known' and not base_info.get('semantics_conflict'), {k: base_info.get(k) for k in ('status', 'semantics_conflict', 'declared')})

SURF = {
    'ref run resume': lambda: ref('ref-1', g, lock=False),
    'ref run new id (lock)': lambda: ref('ref-9', g),
    'ref runtime-inspect': lambda: ['runtime-inspect', '--store', str(g), '--run-id', 'ref-1'],
    'ref reconcile': lambda: ['reconcile', '--store', str(g), '--run-id', 'ref-1', '--address', 'a', '--receipt', str(receipt), '--attest'],
    'nat run resume': lambda: nat('nat-1', g, lock=False),
    'nat run new id (lock)': lambda: nat('nat-9', g),
    'nat runtime-inspect': lambda: ['native', 'runtime-inspect', '--store', str(g), '--run-id', 'nat-1'],
    'nat reconcile': lambda: ['native', 'reconcile', '--store', str(g), '--run-id', 'nat-1', '--address', 'a', '--receipt', str(receipt), '--attest'],
}
EXPECTED = {'semantics': 'primordial-general-1', 'format': 'primordial-general-2'}

# byte strings: (tag, hex, key). Undecodable unless marked VALID.
BYTES = [
    ('receipt bytes ff00fe', 'ff00fe', 'semantics'),
    ('quote mix 27225c09ff', '27225c09ff', 'semantics'),
    ('22ff', '22ff', 'semantics'),
    ('0a0d7f80', '0a0d7f80', 'semantics'),
    ('lone continuation 80', '80', 'semantics'),
    ('truncated 2-byte c3', 'c3', 'semantics'),
    ('overlong NUL c080', 'c080', 'semantics'),
    ('UTF-8 encoded surrogate eda080', 'eda080', 'semantics'),
    ('over-range f4908080', 'f4908080', 'semantics'),
    ('five-byte f888808080', 'f888808080', 'semantics'),
    ('right value + ff', bytes('primordial-general-1', 'ascii').hex() + 'ff', 'semantics'),
    ('ff + right value', 'ff' + bytes('primordial-general-1', 'ascii').hex(), 'semantics'),
    ('all 256 byte values', bytes(range(256)).hex(), 'semantics'),
    ('backslashes and both quotes 5c5c2722', '5c5c2722', 'semantics'),
    ('1 KiB of ff', 'ff' * 1024, 'semantics'),
    ('format cell ff00fe', 'ff00fe', 'format'),
]
def expected_message(key, raw):
    return 'Store declares ' + key + ' ' + repr(raw) + '; this engine is ' + EXPECTED[key] + '. Nothing was changed'

for i, (tag, hx, key) in enumerate(BYTES):
    raw = bytes.fromhex(hx)
    try:
        raw.decode('utf-8'); valid = True
    except UnicodeDecodeError:
        valid = False
    check(f'N5.{i} {tag}: bytes are NOT valid UTF-8 (precondition)', not valid)
    t = tamper_hex(g, key, hx)
    check(f'N5.{i} {tag}: cell typeof is text with the intended bytes', t[0] == 'text' and t[1].lower() == hx.lower(), t)
    before = sha(g); msgs = {}
    for name, mk in SURF.items():
        r = run(f'N5.{i} {tag} | {name}', mk(), store=g, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True, 'sidecars_after': []})
        msgs[name] = r['message']
        check(f'N5.{i} {tag} | {name}: no traceback, no panic on stderr', 'Traceback' not in r['stderr'] and 'panicked' not in r['stderr'], r['stderr'][-200:])
    want = expected_message(key, raw)
    check(f'N5.{i} {tag}: every engine message equals the independently computed repr text', all(m == want for m in msgs.values()), {'want': want, 'got': sorted(set(msgs.values()))})
    check(f'N5.{i} {tag}: no identity minted, bytes unchanged', g_runs(g) == ['nat-1', 'ref-1'] and sha(g) == before)
    r = run(f'N5.{i} {tag} | store-info', ['store-info', '--store', str(g)], cwd=CASE, store=g, expect={'returncode': 0, 'bytes_unchanged': True})
    info = r['stdout_json'] or {}
    check(f'N5.{i} {tag} | store-info describes invalid_utf8_hex, status unknown, semantics_conflict, empty stderr',
          info.get('status') == 'unknown' and info.get('semantics_conflict') is True and (info.get('declared') or {}).get(key) == {'invalid_utf8_hex': hx.lower()} and not r['stderr'].strip(),
          {k: info.get(k) for k in ('status', 'semantics_conflict')} | {'declared_' + key: str((info.get('declared') or {}).get(key))[:80]})
    r = run(f'N5.{i} {tag} | migrate again', ['migrate', '--store', str(g), '--to', 'meta-1'], cwd=CASE, store=g, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True, 'sidecars_after': []})
    check(f'N5.{i} {tag} | migrate: no traceback', 'Traceback' not in r['stderr'], r['stderr'][-200:])
    r = run(f'N5.{i} {tag} | legacy run on the general store', ['run', str(REM), '--store', str(g), '--run-id', 'remembrance', '--allow', GR], cwd=CASE, store=g, expect={'returncode': 1, 'bytes_unchanged': True, 'sidecars_after': []})
    check(f'N5.{i} {tag} | legacy run: E_STORE_SCHEMA (user_version first) without traceback', r['code'] == 'E_STORE_SCHEMA' and 'Traceback' not in r['stderr'], (r['code'], r['stderr'][-100:]))
    restore(g)
# both cells undecodable: format is judged first on every engine
tamper_hex(g, 'format', 'fe'); tamper_hex(g, 'semantics', 'ff')
msgs = {}
for name in ('ref run resume', 'nat run resume', 'ref runtime-inspect', 'nat runtime-inspect'):
    r = run(f'N5.B both cells undecodable | {name}', SURF[name](), store=g, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True}); msgs[name] = r['message']
check('N5.B both cells: one message naming format first', len(set(msgs.values())) == 1 and list(msgs.values())[0] == expected_message('format', b'\xfe'), msgs)
restore(g)
# a BLOB of the same bytes keeps its own rendering (blob_hex) and a different logical hash than the undecodable text
tamper_hex(g, 'semantics', 'ff00fe'); h_text = run('N5.H undecodable text: store-info', ['store-info', '--store', str(g)], cwd=CASE, store=g, expect={'returncode': 0})['stdout_json']
tamper_hex(g, 'semantics', 'ff00fe', as_blob=True); h_blob = run('N5.H BLOB of the same bytes: store-info', ['store-info', '--store', str(g)], cwd=CASE, store=g, expect={'returncode': 0})['stdout_json']
check('N5.H store-info renders blob_hex for the BLOB and invalid_utf8_hex for the text', h_blob['declared']['semantics'] == {'blob_hex': 'ff00fe'} and h_text['declared']['semantics'] == {'invalid_utf8_hex': 'ff00fe'}, (h_blob['declared'].get('semantics'), h_text['declared'].get('semantics')))
check('N5.H logical_sha256 differs between the undecodable text and the BLOB', h_text['logical_sha256'] != h_blob['logical_sha256'], (h_text['logical_sha256'][:16], h_blob['logical_sha256'][:16]))
for name in ('ref run resume', 'nat run resume'):
    run(f'N5.H BLOB | {name}', SURF[name](), store=g, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True})
restore(g)
# positive control after all tamperings
for name, mk, lock in (('ref', ref, False), ('nat', nat, False), ('ref', ref, True), ('nat', nat, True)):
    r = run(f'N5.C restored: {name} resume {"with" if lock else "without"} lock', mk('ref-1' if name == 'ref' else 'nat-1', g, lock=lock), store=g, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True})
    check(f'N5.C restored {name}: identical artifact', r['stdout_json']['result'] == RESULT)
r = run('N5.C restored store-info equals baseline', ['store-info', '--store', str(g)], cwd=CASE, store=g, expect={'returncode': 0})
check('N5.C store-info identical to baseline', r['stdout_json'] == base_info, {k: (base_info.get(k), r['stdout_json'].get(k)) for k in base_info if base_info.get(k) != r['stdout_json'].get(k)})

# --- valid-but-odd text declarations: same code, message parity recorded (pre-existing renderer difference) ---
print('\n##### N5.V valid UTF-8 text declarations with awkward characters (code parity required, message parity recorded)')
VALID = [('two single quotes 2727', '2727'), ('newline 0a', '0a'), ('backslash 5c', '5c'), ('DEL 7f', '7f'), ('NUL 00', '00'),
         ('right value + NUL', bytes('primordial-general-1', 'ascii').hex() + '00'), ('U+0085 next line c285', 'c285'), ('emoji f09f9880', 'f09f9880')]
for tag, hx in VALID:
    raw = bytes.fromhex(hx); text = raw.decode('utf-8')
    tamper_hex(g, 'semantics', hx)
    msgs = {}
    for name in ('ref run resume', 'nat run resume', 'ref runtime-inspect', 'nat runtime-inspect'):
        r = run(f'N5.V {tag} | {name}', SURF[name](), store=g, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True}); msgs[name] = r['message']
    same = len(set(msgs.values())) == 1
    want = 'Store declares semantics ' + repr(text) + '; this engine is primordial-general-1. Nothing was changed'
    note(f'N5.V {tag}: message parity {"IDENTICAL" if same else "DIFFER"}; reference equals repr(str)? {msgs["ref run resume"] == want}', {k: v for k, v in msgs.items() if k.endswith('resume')})
    r = run(f'N5.V {tag} | store-info', ['store-info', '--store', str(g)], cwd=CASE, store=g, expect={'returncode': 0})
    check(f'N5.V {tag} | store-info describes the text and flags the conflict', (r['stdout_json'] or {}).get('declared', {}).get('semantics') == text and (r['stdout_json'] or {}).get('semantics_conflict') is True)
    restore(g)

# --- undecodable / BLOB keys: the row is not the engine's key, so engines open; store-info must still describe ---
print('\n##### N5.K keys that are not the text "semantics"')
db = sqlite3.connect(g); db.execute("UPDATE store_meta SET key=CAST(X'73656d616e74696373ff' AS TEXT) WHERE key='semantics'"); db.commit(); db.close()
k1 = {}
for name in ('ref run resume', 'nat run resume', 'ref runtime-inspect', 'nat runtime-inspect'):
    k1[name] = run(f'N5.K1 key semantics+ff (undecodable key) | {name}', SURF[name](), store=g)['code']
check('N5.K1 both engines agree (row with a foreign key is not the declaration; design: missing row passes)', len(set(k1.values())) == 1, k1)
r = run('N5.K1 store-info', ['store-info', '--store', str(g)], cwd=CASE, store=g, expect={'returncode': 0, 'bytes_unchanged': True})
check('N5.K1 store-info describes the undecodable key as its repr and flags semantics_conflict', "b'semantics\\xff'" in (r['stdout_json'] or {}).get('declared', {}) and (r['stdout_json'] or {}).get('semantics_conflict') is True, {k: (r['stdout_json'] or {}).get(k) for k in ('declared', 'semantics_conflict', 'status')})
run('N5.K1 migrate refuses', ['migrate', '--store', str(g), '--to', 'meta-1'], cwd=CASE, store=g, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True})
db = sqlite3.connect(g); db.execute("UPDATE store_meta SET key='semantics' WHERE key=CAST(X'73656d616e74696373ff' AS TEXT)"); db.commit(); db.close()
db = sqlite3.connect(g); db.execute("UPDATE store_meta SET key=CAST(X'73656d616e74696373' AS BLOB) WHERE key='semantics'"); db.commit(); db.close()
k2 = {}
for name in ('ref run resume', 'nat run resume', 'ref runtime-inspect', 'nat runtime-inspect'):
    k2[name] = run(f'N5.K2 key = BLOB "semantics" | {name}', SURF[name](), store=g)['code']
check('N5.K2 both engines agree on a BLOB key', len(set(k2.values())) == 1, k2)
r = run('N5.K2 store-info', ['store-info', '--store', str(g)], cwd=CASE, store=g, expect={'returncode': 0, 'bytes_unchanged': True})
note('N5.K2 store-info', {k: (r['stdout_json'] or {}).get(k) for k in ('declared', 'semantics_conflict', 'status')})
db = sqlite3.connect(g); db.execute("UPDATE store_meta SET key='semantics' WHERE typeof(key)='blob'"); db.commit(); db.close()
for name, mk in (('ref', ref), ('nat', nat)):
    r = run(f'N5.K restored {name} resume', mk('ref-1' if name == 'ref' else 'nat-1', g, lock=False), store=g, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True})

# --- legacy store (seed migrated) with undecodable cells ---
print('\n##### N5.L legacy fixture migrated, then undecodable declaration')
l = CASE / 'legacy.sqlite'; shutil.copy(SEED, l)
run('N5.L migrate meta-1', ['migrate', '--store', str(l), '--to', 'meta-1'], cwd=CASE, store=l, expect={'returncode': 0, 'status': 'migrated'})
lbase = run('N5.L legacy inspect baseline', ['inspect', '--store', str(l), '--run-id', 'remembrance'], cwd=CASE, store=l, expect={'returncode': 0, 'bytes_unchanged': True})['stdout_json']
for tag, key, hx, exp_engine in (('ff00fe semantics', 'semantics', 'ff00fe', '0.1.0'), ('c080 format', 'format', 'c080', 'primordial-core-1')):
    tamper_hex(l, key, hx)
    raw = bytes.fromhex(hx)
    want = 'Store declares ' + key + ' ' + repr(raw) + '; this engine is ' + exp_engine + '. Nothing was changed'
    msgs = {}
    for name, argv in (('legacy run resume', ['run', str(REM), '--store', str(l), '--run-id', 'remembrance', '--allow', GR]),
                       ('legacy run new id', ['run', str(REM), '--store', str(l), '--run-id', 'another', '--allow', GR, '--stop-after', '1']),
                       ('legacy inspect', ['inspect', '--store', str(l), '--run-id', 'remembrance'])):
        r = run(f'N5.L {tag} | {name}', argv, cwd=CASE, store=l, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True, 'sidecars_after': []}); msgs[name] = r['message']
        check(f'N5.L {tag} | {name}: no traceback', 'Traceback' not in r['stderr'], r['stderr'][-200:])
    check(f'N5.L {tag}: legacy message equals the computed repr text', all(m == want for m in msgs.values()), {'want': want, 'got': sorted(set(msgs.values()))})
    for name, argv in (('ref general run (lock)', ref('x', l)), ('nat general run (lock)', nat('x', l)), ('nat runtime-inspect', ['native', 'runtime-inspect', '--store', str(l), '--run-id', 'remembrance']), ('ref runtime-inspect', ['runtime-inspect', '--store', str(l), '--run-id', 'remembrance'])):
        run(f'N5.L {tag} | {name} (user_version first)', argv, store=l, expect={'returncode': 1, 'code': 'E_STORE_SCHEMA', 'bytes_unchanged': True, 'sidecars_after': []})
    r = run(f'N5.L {tag} | store-info', ['store-info', '--store', str(l)], cwd=CASE, store=l, expect={'returncode': 0, 'bytes_unchanged': True})
    check(f'N5.L {tag} | store-info describes invalid_utf8_hex with semantics_conflict', (r['stdout_json'] or {}).get('declared', {}).get(key) == {'invalid_utf8_hex': hx} and (r['stdout_json'] or {}).get('semantics_conflict') is True and not r['stderr'].strip())
    run(f'N5.L {tag} | migrate again', ['migrate', '--store', str(l), '--to', 'meta-1'], cwd=CASE, store=l, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True})
    db = sqlite3.connect(l); db.execute("UPDATE store_meta SET value='0.1.0' WHERE key='semantics'"); db.execute("UPDATE store_meta SET value='primordial-core-1' WHERE key='format'"); db.commit(); db.close()
r = run('N5.L restored legacy inspect equals baseline', ['inspect', '--store', str(l), '--run-id', 'remembrance'], cwd=CASE, store=l, expect={'returncode': 0, 'bytes_unchanged': True})
check('N5.L inspect identical to baseline', r['stdout_json'] == lbase)
run('N5.L restored legacy run resumes (paused)', ['run', str(REM), '--store', str(l), '--run-id', 'remembrance', '--allow', GR], cwd=CASE, store=l, expect={'returncode': 0, 'status': 'paused'})
# undecodable store_migrations columns and migrated_by key: described, legacy engine still opens
db = sqlite3.connect(l); db.execute("UPDATE store_meta SET key=CAST(X'ff' AS TEXT) WHERE key='migrated_by'"); db.execute("UPDATE store_migrations SET backup=CAST(X'fe' AS TEXT), tool_version=CAST(X'c3' AS TEXT)"); db.commit(); db.close()
r = run('N5.L2 store-info with undecodable migrated_by key and store_migrations cells', ['store-info', '--store', str(l)], cwd=CASE, store=l, expect={'returncode': 0, 'bytes_unchanged': True})
info = r['stdout_json'] or {}
check('N5.L2 store-info: key repr, backup/tool_version invalid_utf8_hex, status known, empty stderr',
      "b'\\xff'" in info.get('declared', {}) and info.get('migrations', [{}])[0].get('backup') == {'invalid_utf8_hex': 'fe'} and info.get('migrations', [{}])[0].get('tool_version') == {'invalid_utf8_hex': 'c3'} and info.get('status') == 'known' and not r['stderr'].strip(),
      {'declared_keys': list(info.get('declared', {})), 'migrations': info.get('migrations'), 'status': info.get('status'), 'stderr': r['stderr'][-100:]})
run('N5.L2 legacy inspect still opens (semantics/format valid)', ['inspect', '--store', str(l), '--run-id', 'remembrance'], cwd=CASE, store=l, expect={'returncode': 0, 'bytes_unchanged': True})
run('N5.L2 migrate: unchanged (meta-1 row present)', ['migrate', '--store', str(l), '--to', 'meta-1'], cwd=CASE, store=l, expect={'returncode': 0, 'status': 'unchanged', 'bytes_unchanged': True})

# --- never-migrated seed with an undecodable DATA cell: migrate must still back up, verify and commit ---
print('\n##### N5.D undecodable data cell in a never-migrated store (logical_hash under tolerant_text)')
dsd = CASE / 'data'; dsd.mkdir(); d1 = dsd / 'seed.sqlite'; shutil.copy(SEED, d1)
db = sqlite3.connect(d1); cols = [r[1] for r in db.execute('PRAGMA table_info(artifacts)')]; db.close()
note('N5.D artifacts columns', cols)
textcol = 'body' if 'body' in cols else cols[-1]
db = sqlite3.connect(d1); db.execute(f'UPDATE "artifacts" SET "{textcol}"=CAST(X\'ff00fe\' AS TEXT) WHERE rowid=(SELECT min(rowid) FROM artifacts)'); db.commit()
t = db.execute(f'SELECT typeof("{textcol}") FROM artifacts WHERE rowid=(SELECT min(rowid) FROM artifacts)').fetchone(); db.close()
check('N5.D data cell is text', t[0] == 'text', t)
r = run('N5.D store-info on the tampered never-migrated seed (read-only, rc 0)', ['store-info', '--store', str(d1)], cwd=dsd, store=d1, expect={'returncode': 0, 'bytes_unchanged': True})
check('N5.D store-info: empty stderr, status known', not r['stderr'].strip() and (r['stdout_json'] or {}).get('status') == 'known', (r['stderr'][-100:], (r['stdout_json'] or {}).get('status')))
run('N5.D migrate --fault before-commit leaves the bytes', ['migrate', '--store', str(d1), '--to', 'meta-1', '--fault', 'before-commit'], cwd=dsd, store=d1, watch_dir=dsd, expect={'returncode': 1, 'code': 'E_MIGRATION_INTERRUPTED', 'bytes_unchanged': True, 'sidecars_after': []})
check('N5.D the interrupted migration left a reusable backup only', listing(dsd) == ['seed.sqlite', 'seed.sqlite.pre-meta-1.bak'], listing(dsd))
r = run('N5.D migrate meta-1 (backup reused, verified)', ['migrate', '--store', str(d1), '--to', 'meta-1'], cwd=dsd, store=d1, expect={'returncode': 0, 'status': 'migrated'})
out = r['stdout_json'] or {}
check('N5.D backup reused, exists, hash matches receipt', out.get('backup_status') == 'reused' and Path(out.get('backup', '')).is_file() and sha(out['backup']) == out.get('backup_sha256'), {k: out.get(k) for k in ('backup_status', 'backup', 'backup_sha256')})
r = run('N5.D store-info after migration', ['store-info', '--store', str(d1)], cwd=dsd, store=d1, expect={'returncode': 0, 'bytes_unchanged': True})
check('N5.D post logical hash equals store-info logical hash; status known', (r['stdout_json'] or {}).get('logical_sha256') == out.get('post_logical_sha256') and (r['stdout_json'] or {}).get('status') == 'known')
r = run('N5.D legacy inspect on the store with an undecodable artifact body (record)', ['inspect', '--store', str(d1), '--run-id', 'remembrance'], cwd=dsd, store=d1)
note('N5.D legacy inspect code (data cell, not a declaration; out of the decision scope)', (r['returncode'], r['code'], 'Traceback' in r['stderr']))

# --- unknown-schema store (extra table) with BLOB / undecodable declaration: migrate must be a diagnostic ---
print('\n##### N5.U unknown-schema store with a non-text declaration (adjacent require_migratable fix)')
u = CASE / 'unknown.sqlite'; shutil.copy(SEED, u)
run('N5.U migrate meta-1 first', ['migrate', '--store', str(u), '--to', 'meta-1'], cwd=CASE, store=u, expect={'returncode': 0, 'status': 'migrated'})
db = sqlite3.connect(u); db.execute('CREATE TABLE extra (x)'); db.execute("DELETE FROM store_migrations"); db.commit(); db.close()
for tag, sql in (('BLOB', "UPDATE store_meta SET value=CAST(X'302e312e30' AS BLOB) WHERE key='semantics'"), ('undecodable', "UPDATE store_meta SET value=CAST(X'ff00fe' AS TEXT) WHERE key='semantics'"), ('NULL via rebuild', None)):
    if sql:
        db = sqlite3.connect(u); db.execute(sql); db.commit(); db.close()
    else:
        db = sqlite3.connect(u); db.executescript("CREATE TABLE sm2 (key TEXT PRIMARY KEY, value TEXT); INSERT INTO sm2 SELECT key, value FROM store_meta; UPDATE sm2 SET value=NULL WHERE key='semantics'; DROP TABLE store_meta; ALTER TABLE sm2 RENAME TO store_meta;"); db.commit(); db.close()
    r = run(f'N5.U {tag} declaration on unknown schema | migrate', ['migrate', '--store', str(u), '--to', 'meta-1'], cwd=CASE, store=u, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True, 'sidecars_after': []})
    check(f'N5.U {tag} | migrate: no traceback', 'Traceback' not in r['stderr'] and 'TypeError' not in r['stderr'], r['stderr'][-200:])
    r = run(f'N5.U {tag} | store-info', ['store-info', '--store', str(u)], cwd=CASE, store=u, expect={'returncode': 0, 'bytes_unchanged': True})
    check(f'N5.U {tag} | store-info: rc 0, status unknown, empty stderr', (r['stdout_json'] or {}).get('status') == 'unknown' and not r['stderr'].strip(), ((r['stdout_json'] or {}).get('declared'), r['stderr'][-100:]))
    for name, argv in (('legacy inspect', ['inspect', '--store', str(u), '--run-id', 'remembrance']), ('ref runtime-inspect', ['runtime-inspect', '--store', str(u), '--run-id', 'remembrance']), ('nat runtime-inspect', ['native', 'runtime-inspect', '--store', str(u), '--run-id', 'remembrance'])):
        r = run(f'N5.U {tag} | {name}', argv, cwd=CASE, store=u, expect={'returncode': 1, 'bytes_unchanged': True})
        check(f'N5.U {tag} | {name}: a diagnostic without traceback/panic', r['code'] in ('E_STORE_SEMANTICS', 'E_STORE_SCHEMA') and 'Traceback' not in r['stderr'] and 'panicked' not in r['stderr'], (r['code'], r['stderr'][-100:]))

# --- Python 3.15 spot checks ---
print('\n##### P: Python 3.15 spot checks')
p = CASE / 'py315.sqlite'
run('P 3.15 mints (lock)', ref('r1', p, interpreter=PY315), interpreter=PY315, store=p, expect={'returncode': 0, 'status': 'complete'})
run('P 3.15 migrate', ['migrate', '--store', str(p), '--to', 'meta-1'], cwd=CASE, interpreter=PY315, store=p, expect={'returncode': 0, 'status': 'migrated'})
tamper_hex(p, 'semantics', 'ff00fe')
r = run('P 3.15 run resume undecodable', ref('r1', p, lock=False, interpreter=PY315), interpreter=PY315, store=p, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True})
check('P 3.15 message equals computed repr', r['message'] == expected_message('semantics', b'\xff\x00\xfe'), r['message'])
r = run('P 3.15 store-info', ['store-info', '--store', str(p)], cwd=CASE, interpreter=PY315, store=p, expect={'returncode': 0, 'bytes_unchanged': True})
check('P 3.15 store-info invalid_utf8_hex', (r['stdout_json'] or {}).get('declared', {}).get('semantics') == {'invalid_utf8_hex': 'ff00fe'})
run('P 3.15 migrate refuses', ['migrate', '--store', str(p), '--to', 'meta-1'], cwd=CASE, interpreter=PY315, store=p, expect={'returncode': 1, 'code': 'E_STORE_SEMANTICS', 'bytes_unchanged': True})
d = CASE / 'py315-n4'; d.mkdir(); st = d / 's.sqlite'
run('P 3.15 --max-calls -1 no lock fresh path', ref('job', st, '--max-calls', '-1', lock=False, interpreter=PY315), interpreter=PY315, store=st, watch_dir=d, expect={'returncode': 1, 'code': 'E_BUDGET', 'store_exists_after': False, 'dir_unchanged': True})

print('\nN4 CODE TABLE')
for t, row in n4_codes.items():
    print(f'  {t:40s} ' + '  '.join(f'{k}={v[1]!s}' for k, v in row.items()))
RESULTS.append({'label': 'N4 code table', 'verdict': 'NOTE', 'detail': json.dumps({t: {k: v[1] for k, v in row.items()} for t, row in n4_codes.items()})})
save('n4_n5_results.json')
