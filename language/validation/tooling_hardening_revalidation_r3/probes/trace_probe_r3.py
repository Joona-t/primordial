# SPDX-License-Identifier: Apache-2.0
"""VAL-F-TRACE revalidation probe, round 3 (lane tooling_hardening_revalidation_r3; validator, product read-only).

Targets repair round 3 of lane tooling_hardening_r1 (defect B2 of revalidation r2: legacy INTEGER step columns and
effects.state past its CHECK) and re-probes the earlier B1/T1/T2 families with new tampers the receipts did not list.
Stores are built here: the real `primordial run` CLI for the inventory app (general schema 2) and a copy of the
shipped schema-1 seed fixture (legacy). Tampers are one or two SQL statements on a fresh copy, with rowcount >= 1
asserted, some behind PRAGMA ignore_check_constraints=ON and some behind a schema rewrite through
PRAGMA writable_schema=ON that drops NOT NULL / CHECK (so that NULL can reach a NOT NULL column). Every tampered store
is traced through the real CLI in four views: --json, text, --json --source, text --source (legacy) or --json/text
(general). Expected outcomes are computed here, not read from any receipt.

Usage: trace_probe_r3.py <python> <label>
"""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

PY, LABEL = sys.argv[1], sys.argv[2]
HOME = os.path.expanduser('~')
REPO = Path(HOME) / 'Documents/primordial'
LANG = REPO / 'language'
APPS = LANG / 'apps'
FIX = APPS / 'fixtures'
SEED = LANG / 'tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite'
LEGACY_SRC = LANG / 'examples/remembrance.prm'
WORK = Path('/private/tmp/tooling_hardening_revalidation_r3/trace') / LABEL
if WORK.exists():
    shutil.rmtree(WORK)
WORK.mkdir(parents=True)
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
ENV['PYTHONPATH'] = str(LANG)
ENV['PRIMORDIAL_CARGO_TARGET_DIR'] = '/private/tmp/primordial-native-readiness/target'
results = {'interpreter': subprocess.run([PY, '--version'], capture_output=True, text=True).stdout.strip(),
           'sqlite': subprocess.run([PY, '-c', 'import sqlite3;print(sqlite3.sqlite_version)'], capture_output=True, text=True).stdout.strip(),
           'checks': [], 'observations': {}}
log = []


def say(line):
    log.append(line)
    print(line, flush=True)


def check(name, ok, detail=''):
    results['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:900]})
    say(f"{'PASS' if ok else 'FAIL'}  {name}  {str(detail)[:400]}")
    return ok


def observe(name, detail):
    results['observations'][name] = detail
    say(f"OBS   {name}  {str(detail)[:400]}")


def cli(*args, timeout=180, env=None, cwd=None):
    p = subprocess.run([PY, '-m', 'primordial', *args], cwd=str(cwd or WORK), env=env or ENV, capture_output=True, text=True, timeout=timeout)
    try:
        body = json.loads(p.stdout)
    except ValueError:
        body = None
    code = (body or {}).get('diagnostic', {}).get('code') if isinstance(body, dict) else None
    if code is None and p.stderr.startswith('E_'):
        code = p.stderr.split(' ')[0]
    return {'exit': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr, 'body': body, 'code': code,
            'message': (body or {}).get('diagnostic', {}).get('message') if isinstance(body, dict) else (p.stderr.strip() if p.stderr.startswith('E_') else None),
            'status': (body or {}).get('status') if isinstance(body, dict) else None, 'traceback': 'Traceback' in p.stderr}


def trace(store, run, *extra):
    return cli('trace', '--store', str(store), '--run-id', run, *extra)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tamper(src, name, sqls, pragmas=(), schema=None):
    """Copy the store and apply SQL. `schema` = {table: new CREATE TABLE sql} rewritten through writable_schema first
    (a second connection then sees the new constraints). Returns (copy, rowcounts) or (None, error)."""
    copy = WORK / (name + '.sqlite')
    shutil.copyfile(src, copy)
    counts = []
    try:
        if schema:
            db = sqlite3.connect(str(copy))
            db.execute('PRAGMA writable_schema=ON')
            for table, sql in schema.items():
                counts.append(db.execute('UPDATE sqlite_master SET sql=? WHERE type=? AND name=?', (sql, 'table', table)).rowcount)
            db.commit()
            db.close()
        db = sqlite3.connect(str(copy))
        for pragma in pragmas:
            db.execute(pragma)
        for sql, params in sqls:
            counts.append(db.execute(sql, params).rowcount)
        db.commit()
        db.close()
    except sqlite3.Error as exc:
        return None, str(exc)
    return copy, counts


LEGACY_VIEWS = {'json': ('--json',), 'text': (), 'json+source': ('--json', '--source', str(LEGACY_SRC)), 'text+source': ('--source', str(LEGACY_SRC))}


def e_journal_all_views(label, copy, run, message, views):
    """Every view: exit 1, E_JOURNAL with the exact message, never a traceback. JSON views: empty stderr."""
    outs = {}
    ok = True
    for view, extra in views.items():
        r = trace(copy, run, *extra)
        outs[view] = (r['exit'], r['code'], (r['message'] or '')[:90], 'TB' if r['traceback'] else '')
        if '--json' in extra:
            ok &= r['exit'] == 1 and r['code'] == 'E_JOURNAL' and r['message'] == message and r['stderr'] == '' and not r['traceback']
        else:
            ok &= r['exit'] == 1 and r['code'] == 'E_JOURNAL' and message in r['stderr'] and not r['traceback'] and r['stdout'] == ''
    return check(label, ok, outs)


def clean_all_views(label, copy, run, views, status=None):
    """Every view: exit 0, no traceback, nothing on stderr; JSON status equal to `status` when given."""
    outs = {}
    ok = True
    for view, extra in views.items():
        r = trace(copy, run, *extra)
        outs[view] = (r['exit'], r['status'], r['code'], 'TB' if r['traceback'] else '', r['stderr'][-120:])
        ok &= r['exit'] == 0 and not r['traceback'] and r['stderr'] == ''
        if status is not None and '--json' in extra:
            ok &= r['status'] == status
    return check(label, ok, outs)


# ------------------------------------------------------------------ stores
stores = WORK / 'stores'
stores.mkdir()
inv = str(APPS / 'inventory.prm')
lock = stores / 'inventory.lock'
r = cli('lock', inv, '--root', str(APPS), '--output', str(lock), '--json')
check('S lock written', r['exit'] == 0, r['code'])
LOCK = ['--lock', str(lock)]
CAPS = ['--capabilities', str(FIX / 'capabilities.json')]
apps = stores / 'apps.sqlite'
ST = ['--store', str(apps)]
for _ in range(2):
    r = cli('run', inv, *LOCK, '--input-file', str(FIX / 'inventory-add.json'), *ST, '--run-id', 'add-1', *CAPS, '--json')
check('S add-1 complete', r['status'] == 'complete', (r['status'], r['code']))
r = cli('run', inv, *LOCK, '--input-file', str(FIX / 'inventory-reserve.json'), *ST, '--run-id', 'reserve-1', *CAPS, '--json')
check('S reserve-1 paused', r['status'] == 'paused', (r['status'], r['code']))
legacy = stores / 'legacy.sqlite'
shutil.copyfile(SEED, legacy)
HASHES = {str(p): sha(p) for p in (apps, legacy)}
LISTING = sorted(os.listdir(stores))

db = sqlite3.connect(str(apps))
ADD_ADDRS = [x[0] for x in db.execute("SELECT address FROM g_events WHERE run='add-1' ORDER BY rowid")]
RES_ADDRS = [x[0] for x in db.execute("SELECT address FROM g_events WHERE run='reserve-1' ORDER BY rowid")]
LEGACY_SCHEMA = {row[0]: row[1] for row in sqlite3.connect(str(legacy)).execute("SELECT name, sql FROM sqlite_master WHERE type='table'")}
GENERAL_SCHEMA = {row[0]: row[1] for row in db.execute("SELECT name, sql FROM sqlite_master WHERE type='table'")}
db.close()
observe('S add-1 events / reserve-1 events', (len(ADD_ADDRS), len(RES_ADDRS)))
for store, run, want in ((apps, 'add-1', 'complete'), (apps, 'reserve-1', 'paused'), (legacy, 'remembrance', 'paused')):
    r = trace(store, run, '--json')
    check(f'S baseline {run} -> {want}', r['exit'] == 0 and r['status'] == want, (r['status'], r['code']))
r = trace(legacy, 'remembrance', '--json', '--source', str(LEGACY_SRC))
check('S baseline legacy with --source: paused, source matched, 8 declared steps', r['exit'] == 0 and r['status'] == 'paused' and r['body']['source']['status'] == 'matched' and r['body']['source']['total_steps'] == 8, (r['status'], (r['body'] or {}).get('source')))
DECLARED = 8

# A schema with NOT NULL and CHECK dropped from every legacy table (for NULL / BLOB-past-CHECK tampers)
LOOSE_LEGACY = {
    'runs': 'CREATE TABLE runs (id TEXT PRIMARY KEY, source_hash TEXT, version TEXT, adapter TEXT)',
    'steps': 'CREATE TABLE steps (run TEXT REFERENCES runs(id), step INTEGER, result TEXT, PRIMARY KEY(run, step))',
    'effects': 'CREATE TABLE effects (run TEXT REFERENCES runs(id), step INTEGER, state TEXT, PRIMARY KEY(run, step))',
    'outbox': 'CREATE TABLE outbox (run TEXT REFERENCES runs(id), step INTEGER, artifact TEXT REFERENCES artifacts(id), text TEXT, PRIMARY KEY(run, step))',
    'artifacts': 'CREATE TABLE artifacts (id TEXT PRIMARY KEY, body TEXT)',
}
LOOSE_GENERAL = {
    'artifacts': 'CREATE TABLE artifacts (id TEXT PRIMARY KEY,body TEXT)',
    'g_runs': 'CREATE TABLE g_runs (id TEXT PRIMARY KEY,identity TEXT,result TEXT)',
    'g_events': 'CREATE TABLE g_events (run TEXT REFERENCES g_runs(id),address TEXT,op TEXT,input_hash TEXT,result TEXT,PRIMARY KEY(run,address))',
    'g_intents': 'CREATE TABLE g_intents (run TEXT REFERENCES g_runs(id),address TEXT,identity TEXT,PRIMARY KEY(run,address))',
    'g_provider_receipts': 'CREATE TABLE g_provider_receipts (run TEXT,address TEXT,body TEXT,PRIMARY KEY(run,address))',
    'g_reconciliations': 'CREATE TABLE g_reconciliations (receipt_id TEXT PRIMARY KEY,run TEXT,address TEXT,evidence TEXT,UNIQUE(run,address))',
    'g_outbox': 'CREATE TABLE g_outbox (run TEXT,address TEXT,artifact TEXT REFERENCES artifacts(id),text TEXT,PRIMARY KEY(run,address))',
    'g_children': 'CREATE TABLE g_children (run TEXT,id TEXT,source TEXT,state TEXT,PRIMARY KEY(run,id))',
}
ART = 'sha256:593c4def3eed5b7f71b15bdece25c6bc4892529c908d5eccd2e875597d3e981a'
ART2 = 'sha256:c226a9d800380c0af48956637a3e30407d374707f79d4371cfdfb1cf0feb59db'
STEP_MSG = 'step is not a non-negative integer'
BYPASS = ('PRAGMA ignore_check_constraints=ON',)

# ------------------------------------------------------------------ (B2) legacy INTEGER step columns
say('--- (B2) legacy step columns: steps.step, effects.step, outbox.step')
step_cases = [  # (what, sql, pragmas, schema)
    ('step receipt', "UPDATE steps SET step='x' WHERE run='remembrance' AND step=2", (), None),
    ('step receipt', "UPDATE steps SET step='' WHERE run='remembrance' AND step=0", (), None),
    ('step receipt', "UPDATE steps SET step='2x' WHERE run='remembrance' AND step=2", (), None),
    ('step receipt', "UPDATE steps SET step=' 2' WHERE run='remembrance' AND step=2", (), None),
    ('step receipt', "UPDATE steps SET step=0.5 WHERE run='remembrance' AND step=0", (), None),
    ('step receipt', "UPDATE steps SET step=-0.0 WHERE run='remembrance' AND step=0", (), None),
    ('step receipt', "UPDATE steps SET step=1e300 WHERE run='remembrance' AND step=1", (), None),
    ('step receipt', "UPDATE steps SET step=X'' WHERE run='remembrance' AND step=1", (), None),
    ('step receipt', "UPDATE steps SET step=X'33' WHERE run='remembrance' AND step=3", (), None),
    ('step receipt', "UPDATE steps SET step=-2 WHERE run='remembrance' AND step=2", (), None),
    ('step receipt', "UPDATE steps SET step=-9223372036854775808 WHERE run='remembrance' AND step=0", (), None),
    ('step receipt', "UPDATE steps SET step=NULL WHERE run='remembrance' AND step=3", (), LOOSE_LEGACY),
    ('effect', "UPDATE effects SET step='one' WHERE run='remembrance'", (), None),
    ('effect', "UPDATE effects SET step=1.25 WHERE run='remembrance'", (), None),
    ('effect', "UPDATE effects SET step=X'01' WHERE run='remembrance'", (), None),
    ('effect', "UPDATE effects SET step=-1 WHERE run='remembrance'", (), None),
    ('effect', "INSERT INTO effects VALUES ('remembrance', NULL, 'pending')", (), LOOSE_LEGACY),
    ('outbox entry', f"INSERT INTO outbox VALUES ('remembrance','five','{ART}','t')", (), None),
    ('outbox entry', f"INSERT INTO outbox VALUES ('remembrance',5.5,'{ART}','t')", (), None),
    ('outbox entry', f"INSERT INTO outbox VALUES ('remembrance',X'05','{ART}','t')", (), None),
    ('outbox entry', f"INSERT INTO outbox VALUES ('remembrance',-5,'{ART}','t')", (), None),
    ('outbox entry', f"INSERT INTO outbox VALUES ('remembrance',NULL,'{ART}','t')", (), LOOSE_LEGACY),
]
for index, (what, sql, pragmas, schema) in enumerate(step_cases):
    copy, counts = tamper(legacy, f'b2-{index}', [(sql, ())], pragmas, schema)
    if copy is None or not all(c >= 1 for c in counts):
        check(f'B2[{index}] tamper applied: {sql[:70]}', False, counts)
        continue
    stored = sqlite3.connect(str(copy)).execute('SELECT typeof(step), step FROM ' + ('steps' if what == 'step receipt' else 'effects' if what == 'effect' else 'outbox') + " WHERE run='remembrance'").fetchall()
    e_journal_all_views(f'B2[{index}] {what} {sql.split(" SET ")[1][:34] if " SET " in sql else sql.split("VALUES ")[1][:34]} -> E_JOURNAL x4 views', copy, 'remembrance', f'Malformed {what}: {STEP_MSG}', LEGACY_VIEWS)
    results['observations'][f'B2[{index}] stored typeof/step'] = str(stored)[:200]

# values SQLite's INTEGER affinity coerces to an int: traced, not refused (controls)
say('--- (B2) controls: values INTEGER affinity turns into an int')
copy, counts = tamper(legacy, 'b2-coerce-text', [("UPDATE steps SET step='3' WHERE run='remembrance' AND step=3", ())])
clean_all_views("B2 control: steps.step '3' (text coerced to int 3) traced paused in 4 views", copy, 'remembrance', LEGACY_VIEWS, 'paused')
copy, counts = tamper(legacy, 'b2-coerce-real', [("UPDATE effects SET step=7.0 WHERE run='remembrance'", ())])
r = trace(copy, 'remembrance', '--json')
check('B2 control: effects.step 7.0 (REAL coerced to int 7, complete, no receipt) traced; no call carries an effect', r['exit'] == 0 and not r['traceback'] and all('effect' not in c for c in r['body']['calls']), (r['status'], [c.get('effect') for c in (r['body'] or {}).get('calls', [])]))
copy, counts = tamper(legacy, 'b2-huge', [("UPDATE steps SET step=9223372036854775807 WHERE run='remembrance' AND step=3", ())])
clean_all_views('B2 control: steps.step = I64 MAX (a non-negative int beyond the declared steps): traced, no source site, no traceback', copy, 'remembrance', LEGACY_VIEWS)
r = trace(copy, 'remembrance', '--json', '--source', str(LEGACY_SRC))
observe('B2 control: status with step=I64 MAX and --source, and whether that call has a source site', (r['status'], r['body']['calls'][-1].get('source') if r['body'] else None, r['body']['calls'][-1]['index'] if r['body'] else None))

# ------------------------------------------------------------------ (B2) effects.state past its CHECK
say('--- (B2) effects.state past its CHECK (PRAGMA ignore_check_constraints / schema rewrite)')
db = sqlite3.connect(str(legacy))
try:
    db.execute("UPDATE effects SET state='done' WHERE run='remembrance'")
    check('B2 control: ordinary UPDATE of effects.state outside the CHECK is refused by SQLite', False, 'applied')
except sqlite3.IntegrityError as exc:
    check('B2 control: ordinary UPDATE of effects.state outside the CHECK is refused by SQLite', True, exc)
db.rollback()
db.close()
check('B2 control: legacy store unchanged after the refused UPDATE', sha(legacy) == HASHES[str(legacy)])
state_cases = [  # (value sql, message tail, pragmas, schema)
    ("X'00'", 'state is not text', BYPASS, None),
    ("X'636f6d706c657465'", 'state is not text', BYPASS, None),  # BLOB spelling 'complete'
    ("X''", 'state is not text', BYPASS, None),
    ('7', 'state is not text', BYPASS, None),
    ('1.5', 'state is not text', BYPASS, None),
    ('NULL', 'state is not text', (), LOOSE_LEGACY),
    ("'done'", 'state is not pending or complete', BYPASS, None),
    ("''", 'state is not pending or complete', BYPASS, None),
    ("'PENDING'", 'state is not pending or complete', BYPASS, None),
    ("'complete '", 'state is not pending or complete', BYPASS, None),
    ("'pending\n'", 'state is not pending or complete', BYPASS, None),
    ("'pendingcomplete'", 'state is not pending or complete', BYPASS, None),
    ("'done'", 'state is not pending or complete', (), LOOSE_LEGACY),  # past the CHECK by schema rewrite instead of the pragma
]
for index, (value, tail, pragmas, schema) in enumerate(state_cases):
    copy, counts = tamper(legacy, f'st-{index}', [(f"UPDATE effects SET state={value} WHERE run='remembrance'", ())], pragmas, schema)
    if copy is None or not all(c >= 1 for c in counts):
        check(f'ST[{index}] tamper applied: state={value!r}', False, counts)
        continue
    e_journal_all_views(f'ST[{index}] effects.state = {value!r} -> E_JOURNAL "{tail}" x4 views', copy, 'remembrance', 'Malformed effect: ' + tail, LEGACY_VIEWS)
# a pending effect at a step without a receipt (runtime shape) stays uncertain; pending at a receipted step is traced
copy, counts = tamper(legacy, 'st-pending-unreceipted', [("UPDATE effects SET state='pending', step=4 WHERE run='remembrance'", ())])
clean_all_views('ST control: pending effect at step 4 (no receipt) -> uncertain in 4 views', copy, 'remembrance', LEGACY_VIEWS, 'uncertain')

# ------------------------------------------------------------------ (B2 adjacent) counts the step rule does not bound
say('--- (B2 adjacent) more receipts than declared steps, gaps, and --source')
extra = [(f"INSERT INTO steps VALUES ('remembrance', {i}, '{{\"data\":null,\"type\":\"Unit\"}}')", ()) for i in range(4, 9)]  # steps 4..8 -> 9 receipts vs 8 declared
copy, counts = tamper(legacy, 'more-than-declared', extra)
check('MD tamper: 5 extra step receipts inserted (9 receipts, 8 declared)', copy is not None and sum(counts) == 5, counts)
for view, extra_args in LEGACY_VIEWS.items():
    r = trace(copy, 'remembrance', *extra_args)
    check(f'MD 9 receipts vs 8 declared steps, view {view}: no traceback', not r['traceback'], (r['exit'], r['code'], r['status'], r['stderr'].strip().splitlines()[-1][:160] if r['stderr'].strip() else ''))
    results['observations'][f'MD {view}'] = (r['exit'], r['code'], r['status'], (r['message'] or r['stderr'].strip()[-200:])[:200])
copy, counts = tamper(legacy, 'exactly-declared', extra[:4])  # steps 4..7 -> 8 receipts, last receipt is not the declared return's value
for view, extra_args in LEGACY_VIEWS.items():
    r = trace(copy, 'remembrance', *extra_args)
    check(f'MD 8 receipts = 8 declared, view {view}: no traceback', not r['traceback'], (r['exit'], r['code'], r['status']))
    results['observations'][f'MD exact {view}'] = (r['exit'], r['code'], r['status'])
copy, counts = tamper(legacy, 'gap', [("DELETE FROM steps WHERE run='remembrance' AND step=1", ())])
clean_all_views('MD a gap (step 1 deleted, 3 receipts): traced without traceback in 4 views', copy, 'remembrance', LEGACY_VIEWS)
copy, counts = tamper(legacy, 'step-7-only-extra', [(f"INSERT INTO steps VALUES ('remembrance', 7, '{{\"data\":\"{ART}\",\"type\":\"Artifact<Text>\"}}')", ())])
clean_all_views('MD receipt at declared step 7 (return) with steps 4..6 missing: traced without traceback in 4 views', copy, 'remembrance', LEGACY_VIEWS)
r = trace(copy, 'remembrance', '--json', '--source', str(LEGACY_SRC))
observe('MD status with a receipt at step 7 and gaps (with --source)', (r['status'], r['body']['status_reason'][:80] if r['body'] else None))

# ------------------------------------------------------------------ (B1/T1 family) NULL and BLOB in every legacy text column
say('--- (B1/T1) legacy text columns: NULL (schema rewrite) and BLOB')
legacy_text = [  # (what, column, sql, schema)
    ('run', 'source_hash', "UPDATE runs SET source_hash=NULL WHERE id='remembrance'", LOOSE_LEGACY),
    ('run', 'version', "UPDATE runs SET version=NULL WHERE id='remembrance'", LOOSE_LEGACY),
    ('run', 'adapter', "UPDATE runs SET adapter=NULL WHERE id='remembrance'", LOOSE_LEGACY),
    ('run', 'adapter', "UPDATE runs SET adapter=X'ff' WHERE id='remembrance'", None),
    ('step receipt', 'result', "UPDATE steps SET result=NULL WHERE run='remembrance' AND step=2", LOOSE_LEGACY),
    ('step receipt', 'result', "UPDATE steps SET result=X'ff' WHERE run='remembrance' AND step=0", None),
    ('outbox entry', 'artifact', f"INSERT INTO outbox VALUES ('remembrance',3,NULL,'t')", LOOSE_LEGACY),
    ('outbox entry', 'text', f"INSERT INTO outbox VALUES ('remembrance',3,'{ART}',NULL)", LOOSE_LEGACY),
    ('outbox entry', 'text', f"INSERT INTO outbox VALUES ('remembrance',3,'{ART}',X'7b7d')", None),
]
for index, (what, column, sql, schema) in enumerate(legacy_text):
    copy, counts = tamper(legacy, f'lt-{index}', [(sql, ())], (), schema)
    if copy is None or not all(c >= 1 for c in counts):
        check(f'LT[{index}] tamper applied: {sql[:70]}', False, counts)
        continue
    e_journal_all_views(f'LT[{index}] {what}.{column} <- {sql.split(" SET ")[1][:28] if " SET " in sql else "INSERT"} -> E_JOURNAL x4 views', copy, 'remembrance', f'Malformed {what}: {column} is not text', LEGACY_VIEWS)
# artifacts.body: NULL through the schema rewrite, BLOB, number
for value, name in (('NULL', 'null'), ("X'00'", 'blob'), ('7', 'int')):
    copy, counts = tamper(legacy, f'lart-{name}', [(f"UPDATE artifacts SET body={value} WHERE id='{ART}'", ())], (), LOOSE_LEGACY if value == 'NULL' else None)
    for view, extra_args in LEGACY_VIEWS.items():
        r = trace(copy, 'remembrance', *extra_args)
        verdict = None
        if r['body']:
            verdict = [a for a in r['body']['artifacts'] if a['id'] == ART]
        check(f'LART artifacts.body={value} view {view}: exit 0, no traceback', r['exit'] == 0 and not r['traceback'], (r['exit'], r['code'], verdict, r['stderr'].strip().splitlines()[-1][:160] if r['stderr'].strip() else ''))
        if verdict:
            results['observations'][f'LART body={value} {view}'] = verdict

# ------------------------------------------------------------------ (B1/T1 family) general schema: NULL in every NOT NULL column, new BLOBs
say('--- (B1/T1) general schema: NULL through the schema rewrite in every NOT NULL column trace reads; new BLOB shapes')
A0 = ADD_ADDRS[0]
general_cases = [  # (run, what, column, sql, schema)
    ('add-1', 'run', 'identity', "UPDATE g_runs SET identity=NULL WHERE id='add-1'", LOOSE_GENERAL),
    ('add-1', 'general receipt', 'op', f"UPDATE g_events SET op=NULL WHERE run='add-1' AND address='{A0}'", LOOSE_GENERAL),
    ('add-1', 'general receipt', 'input_hash', f"UPDATE g_events SET input_hash=NULL WHERE run='add-1' AND address='{A0}'", LOOSE_GENERAL),
    ('add-1', 'general receipt', 'result', f"UPDATE g_events SET result=NULL WHERE run='add-1' AND address='{A0}'", LOOSE_GENERAL),
    ('reserve-1', 'intent', 'identity', "INSERT INTO g_intents VALUES ('reserve-1','entry:r3/x:1:0',NULL)", LOOSE_GENERAL),
    ('add-1', 'provider receipt', 'body', f"INSERT INTO g_provider_receipts VALUES ('add-1','{A0}',NULL)", LOOSE_GENERAL),
    ('add-1', 'reconciliation', 'receipt_id', f"INSERT INTO g_reconciliations VALUES (NULL,'add-1','{A0}','{{}}')", LOOSE_GENERAL),
    ('add-1', 'reconciliation', 'evidence', f"INSERT INTO g_reconciliations VALUES ('rc-r3','add-1','{A0}',NULL)", LOOSE_GENERAL),
    ('add-1', 'outbox entry', 'text', f"INSERT INTO g_outbox VALUES ('add-1','{A0}','sha256:r3',NULL)", LOOSE_GENERAL),
    ('add-1', 'child', 'source', "INSERT INTO g_children VALUES ('add-1','c1',NULL,'running')", LOOSE_GENERAL),
    ('add-1', 'child', 'state', "INSERT INTO g_children VALUES ('add-1','c2','sha256:r3',NULL)", LOOSE_GENERAL),
    # BLOB shapes the earlier rounds did not list: invalid UTF-8 and a BLOB spelling of valid text
    ('add-1', 'run', 'identity', "UPDATE g_runs SET identity=X'ff' WHERE id='add-1'", None),
    ('add-1', 'general receipt', 'op', f"UPDATE g_events SET op=X'636865636b706f696e74' WHERE run='add-1' AND address='{A0}'", None),  # 'checkpoint' as a BLOB
    ('add-1', 'run', 'result', "UPDATE g_runs SET result=X'6e756c6c' WHERE id='add-1'", None),  # 'null' as a BLOB
    ('reserve-1', 'intent', 'identity', "INSERT INTO g_intents VALUES ('reserve-1','entry:r3/x:1:0',X'7b7d')", None),
    ('add-1', 'provider receipt', 'body', f"INSERT INTO g_provider_receipts VALUES ('add-1','{A0}',X'ff')", None),
]
for index, (run, what, column, sql, schema) in enumerate(general_cases):
    copy, counts = tamper(apps, f'g-{index}', [(sql, ())], (), schema)
    if copy is None or not all(c >= 1 for c in counts):
        check(f'G[{index}] tamper applied: {sql[:70]}', False, counts)
        continue
    e_journal_all_views(f'G[{index}] {what}.{column} <- {sql.split(" SET ")[1][:30] if " SET " in sql else "INSERT"} -> E_JOURNAL both views', copy, run, f'Malformed {what}: {column} is not text', {'json': ('--json',), 'text': ()})
# general artifacts.body NULL
db = sqlite3.connect(str(apps))
GART = [x[0] for x in db.execute('SELECT id FROM artifacts')]
db.close()
observe('G artifacts rows in apps.sqlite', len(GART))
if GART:
    copy, counts = tamper(apps, 'g-art-null', [("UPDATE artifacts SET body=NULL", ())], (), LOOSE_GENERAL)
    r = trace(copy, 'add-1', '--json')
    check('G artifacts.body NULL (general): no traceback', not r['traceback'], (r['exit'], r['code'], r['status']))
# the wrong-type JSON shapes: text columns holding JSON of the wrong type
json_type_cases = [
    ('add-1', "UPDATE g_runs SET identity='[]' WHERE id='add-1'", 'Malformed run identity: expected a JSON object'),
    ('add-1', "UPDATE g_runs SET identity='\"s\"' WHERE id='add-1'", 'Malformed run identity: expected a JSON object'),
    ('add-1', "UPDATE g_runs SET identity='nul' WHERE id='add-1'", 'Malformed run identity'),
    ('reserve-1', "INSERT INTO g_intents VALUES ('reserve-1','entry:r3/x:1:0','[1]')", 'Malformed intent identity at entry:r3/x:1:0: expected a JSON object'),
    ('reserve-1', "INSERT INTO g_intents VALUES ('reserve-1','entry:r3/x:1:0','{')", 'Malformed intent identity at entry:r3/x:1:0'),
    ('add-1', f"UPDATE g_events SET result='{{' WHERE run='add-1' AND address='{A0}'", f'Malformed general receipt {A0}'),
]
for index, (run, sql, message) in enumerate(json_type_cases):
    copy, counts = tamper(apps, f'gj-{index}', [(sql, ())])
    r = trace(copy, run, '--json')
    t = trace(copy, run)
    check(f'GJ[{index}] {sql.split(" SET ")[1][:30] if " SET " in sql else "INSERT " + sql[-24:]} -> E_JOURNAL both views, no traceback',
          r['exit'] == 1 and r['code'] == 'E_JOURNAL' and (r['message'] or '').startswith(message) and not r['traceback'] and t['exit'] == 1 and t['code'] == 'E_JOURNAL' and not t['traceback'], (r['code'], r['message'], t['stderr'].strip()[:120]))

# ------------------------------------------------------------------ schema-level tampers: user_version swapped, table missing
say('--- schema-level tampers')
copy, counts = tamper(apps, 'uv-1', [('PRAGMA user_version=1', ())])
for view in (('--json',), ()):
    r = trace(copy, 'add-1', *view)
    check(f'UV general store relabelled user_version=1 ({"json" if view else "text"}): a diagnostic, not a traceback', r['exit'] == 1 and not r['traceback'] and r['code'] is not None, (r['exit'], r['code'], (r['message'] or r['stderr'])[:120]))
copy, counts = tamper(legacy, 'uv-2', [('PRAGMA user_version=2', ())])
for view in (('--json',), ()):
    r = trace(copy, 'remembrance', *view)
    check(f'UV legacy store relabelled user_version=2 ({"json" if view else "text"}): a diagnostic, not a traceback', r['exit'] == 1 and not r['traceback'] and r['code'] is not None, (r['exit'], r['code'], (r['message'] or r['stderr'])[:120]))
copy, counts = tamper(legacy, 'uv-0', [('PRAGMA user_version=0', ())])
r = trace(copy, 'remembrance', '--json')
check('UV user_version=0 -> E_STORE_SCHEMA', r['exit'] == 1 and r['code'] == 'E_STORE_SCHEMA', (r['code'], r['message']))
copy, counts = tamper(legacy, 'drop-effects', [('DROP TABLE effects', ())])
r = trace(copy, 'remembrance', '--json')
check('UV legacy store without its effects table: a diagnostic, not a traceback', r['exit'] == 1 and not r['traceback'] and r['code'] is not None, (r['code'], r['message']))
copy, counts = tamper(legacy, 'rename-col', [('ALTER TABLE steps RENAME COLUMN step TO stepno', ())])
r = trace(copy, 'remembrance', '--json')
check('UV legacy steps.step renamed: a diagnostic, not a traceback', r['exit'] == 1 and not r['traceback'] and r['code'] is not None, (r['code'], r['message']))
copy, counts = tamper(legacy, 'steps-step-text-affinity', [('ALTER TABLE steps RENAME TO steps_old', ()), ("CREATE TABLE steps (run TEXT NOT NULL, step TEXT NOT NULL, result TEXT NOT NULL, PRIMARY KEY(run, step))", ()), ("INSERT INTO steps SELECT run, step, result FROM steps_old", ()), ('DROP TABLE steps_old', ())])
r = trace(copy, 'remembrance', '--json')
check("UV legacy steps.step recreated with TEXT affinity (every step now text '0'..'3'): E_JOURNAL step rule, no traceback", r['exit'] == 1 and r['code'] == 'E_JOURNAL' and r['message'] == 'Malformed step receipt: ' + STEP_MSG and not r['traceback'], (r['code'], r['message']))

# ------------------------------------------------------------------ (T2) redaction: provider receipt and a foreign intent
say('--- (T2) redaction')
H = {}


def mark(tag):
    H[tag] = 'R3-' + tag + '-' + hashlib.sha256(('r3' + tag).encode()).hexdigest()[:10]
    return H[tag]


RECEIPT = {
    'model': 'r3-fixture-model', 'request_id': 'req-r3-0001', 'finish_reason': 'stop', 'usage': {'tokens': 7},
    'idempotency_key': mark('IDEM-VISIBLE'),
    'headers': {
        'x-goog-api-key': mark('GOOG'), 'X-Goog-Api-Key': mark('GOOG2'), 'ocp-apim-subscription-key': mark('OCP'),
        'Anthropic-Api-Key': mark('ANTH'), 'OpenAI-Api-Key': mark('OAI'), 'x-api-key': mark('XAPI'), 'X_API_KEY': mark('XAPIU'),
        'ApiKey': mark('APIKEYPASCAL'), 'api.key': mark('APIKEYDOT'), 'API KEY': mark('APIKEYSPACE'), 'apikey': mark('APIKEYLOW'),
        'Authorization': 'Bearer ' + mark('BEARER'), 'AUTHORIZATION': 'Basic ' + mark('BASIC'), 'Proxy-Authorization': mark('PROXY'),
        'Cookie': 'sid=' + mark('COOKIE'), 'Set-Cookie': mark('SETCOOKIE'), 'X-Amz-Security-Token': mark('AMZ'),
        'X-Vault-Token': mark('VAULT'), 'X-Auth-Token': mark('XAUTH'), 'x-subscription-key': mark('SUBKEY'),
        'X-Signature': mark('SIG'), 'X-Hub-Signature': mark('HUBSIG'), 'Client-Secret': mark('CSECRET'),
        'x-access-token': mark('ACCESS'), 'session-token': mark('SESSTOK'), 'Private-Key': mark('PRIVKEY'),
        'Secret-Key': mark('SECKEY'), 'x-refresh-token': mark('REFRESH'), 'id-token': mark('IDTOK'), 'PIN': mark('PIN'),
    },
    'passphrase': mark('PASSPHRASE'), 'Passphrase': mark('PASSPHRASE2'), 'pass_phrase': mark('PASSPHRASE3'),
    'jwt': mark('JWT'), 'JWT': mark('JWT2'), 'jwt_token': mark('JWT3'), 'id_jwt': mark('JWT4'),
    'assertion': mark('ASSERTION'), 'client_assertion': mark('CASSERTION'), 'saml_assertion': mark('SAML'), 'clientAssertion': mark('CASSERTION2'),
    'otp': mark('OTP'), 'OTP': mark('OTP2'), 'otp_code': mark('OTP3'), 'totp': None,  # totp is outside the heuristic (observation)
    'url': 'https://p.invalid/v1?api_key=' + mark('URLQ'), 'endpoint': 'https://p.invalid/v2#' + mark('URLFRAG'),
    'mirror': 'https://svc:' + mark('UINFO') + '@m.invalid/v1', 'links': ['https://a.invalid/?sig=' + mark('LIST1'), 'https://b.invalid/plain'],
    'note': 'see https://t.invalid/x?token=' + mark('EMBED') + ' and ftp://u:' + mark('EMBED2') + '@f.invalid/ for details',
    'plain_url': 'https://plain.invalid/v1/complete',
    'https://k.invalid/?key=' + mark('URLKEY'): 'under-url-key',
    'https://ops:' + mark('URLKEYUSER') + '@h.invalid/p': 'under-userinfo-key',
    'https://frag.invalid/p#' + mark('URLKEYFRAG'): 'under-fragment-key',
    'wss://sock.invalid/ws?token=' + mark('URLKEYWSS'): 'under-wss-key',
}
RECEIPT['totp'] = 'R3-TOTP-outside-heuristic'
OUTSIDE = {'IDEM-VISIBLE'}
SECRET_TAGS = [t for t in H if t not in OUTSIDE]
URL_KEYS = [k for k in RECEIPT if '://' in k]
copy, counts = tamper(apps, 'redact', [("INSERT INTO g_provider_receipts VALUES ('add-1', ?, ?)", (ADD_ADDRS[1], json.dumps(RECEIPT)))])
check('T2 receipt row inserted for add-1', copy is not None and counts == [1], counts)
rj = trace(copy, 'add-1', '--json')
rt = trace(copy, 'add-1')
check('T2 receipt-bearing run traces complete in both views', rj['exit'] == 0 and rj['status'] == 'complete' and rt['exit'] == 0, (rj['status'], rj['code'], rt['exit']))
leaks_json = [t for t in SECRET_TAGS if H[t] in rj['stdout']]
leaks_text = [t for t in SECRET_TAGS if H[t] in rt['stdout']]
check(f'T2 default JSON view: none of the {len(SECRET_TAGS)} secret markers appears', not leaks_json, leaks_json)
check(f'T2 default text view: none of the {len(SECRET_TAGS)} secret markers appears', not leaks_text, leaks_text)
check('T2 idempotency_key stays visible (documented exception)', H['IDEM-VISIBLE'] in rj['stdout'] and H['IDEM-VISIBLE'] in rt['stdout'])
body = rj['body']['provider_receipts'][0]['body'] if rj['body'] and rj['body'].get('provider_receipts') else {}
headers = body.get('headers', {})
check('T2 every header key is {"$redacted": key}', headers and all(v == {'$redacted': k} for k, v in headers.items()) and len(headers) == len(RECEIPT['headers']), {k: v for k, v in headers.items() if v != {'$redacted': k}})
named = ['passphrase', 'Passphrase', 'pass_phrase', 'jwt', 'JWT', 'jwt_token', 'id_jwt', 'assertion', 'client_assertion', 'saml_assertion', 'clientAssertion', 'otp', 'OTP', 'otp_code']
check('T2 passphrase/jwt/assertion/otp spellings are {"$redacted"}', all(body.get(k) == {'$redacted': k} for k in named), {k: body.get(k) for k in named if body.get(k) != {'$redacted': k}})
check('T2 URL values stripped: url, endpoint, mirror, links[0], note (two embedded URLs); plain URLs kept',
      body.get('url') == 'https://p.invalid/v1?$redacted' and body.get('endpoint') == 'https://p.invalid/v2?$redacted' and body.get('mirror') == 'https://$redacted@m.invalid/v1'
      and body.get('links') == ['https://a.invalid/?$redacted', 'https://b.invalid/plain'] and body.get('plain_url') == 'https://plain.invalid/v1/complete'
      and body.get('note') == 'see https://t.invalid/x?$redacted and ftp://$redacted@f.invalid/ for details',
      {k: body.get(k) for k in ('url', 'endpoint', 'mirror', 'links', 'note', 'plain_url')})
shown_url_keys = [k for k in body if '://' in k]
check('T2 the four URL-shaped keys are printed stripped (query, userinfo, fragment, wss query)', sorted(shown_url_keys) == sorted(['https://k.invalid/?$redacted', 'https://$redacted@h.invalid/p', 'https://frag.invalid/p?$redacted', 'wss://sock.invalid/ws?$redacted']), shown_url_keys)
rf = rj['body']['provider_receipts'][0].get('redacted_fields', [])
check('T2 redacted_fields carries no marker and names the stripped URL keys', rf and not any(H[t] in json.dumps(rf) for t in SECRET_TAGS) and any(':key' in f for f in rf), rf[:12])
observe('T2 totp (outside the heuristic) visible by default?', body.get('totp'))
sr = trace(copy, 'add-1', '--json', '--show-receipts')
full = sr['body']['provider_receipts'][0]['body'] if sr['body'] else None
check('T2 --show-receipts returns the stored body exactly, no redacted_fields', full == RECEIPT and 'redacted_fields' not in sr['body']['provider_receipts'][0], None if full == RECEIPT else 'differs')
srt = trace(copy, 'add-1', '--show-receipts')
check('T2 --show-receipts text view shows the markers', all(H[t] in srt['stdout'] for t in SECRET_TAGS[:5]))
sb = trace(copy, 'add-1', '--json', '--show-bodies')
check('T2 --show-bodies alone reveals no receipt marker', not [t for t in SECRET_TAGS if H[t] in sb['stdout']])
# a foreign intent (unreceipted) carrying credentials on the paused run
INTENT = {'adapter': 'r3-adapter', 'idempotency_key': 'idem-r3', 'kind': 'foreign', 'operation': 'call',
          'endpoint': {'name': 'vendor_call', 'transport': 'http', 'timeout_ms': 1500,
                       'url': 'https://api.invalid/v1?api_key=' + mark('I-URLQ'),
                       'headers': {'Authorization': 'Bearer ' + mark('I-BEARER'), 'x-goog-api-key': mark('I-GOOG'), 'Cookie': mark('I-COOKIE'), 'otp': mark('I-OTP'), 'passphrase': mark('I-PASS')},
                       'argv': ['/usr/local/bin/tool', '--key', mark('I-ARGV')], 'env': {'API_KEY': mark('I-ENV')}, 'cwd': '/Users/someone/' + mark('I-CWD'),
                       'files': ['/Users/someone/' + mark('I-FILES')], 'jwt': mark('I-JWT'), 'client_assertion': mark('I-ASSERT')}}
ITAGS = [t for t in H if t.startswith('I-')]
copy2, counts = tamper(apps, 'intent', [("INSERT INTO g_intents VALUES ('reserve-1', 'entry:inventory::main/inventory:9999:0', ?)", (json.dumps(INTENT),))])
ij = trace(copy2, 'reserve-1', '--json')
it = trace(copy2, 'reserve-1')
check('T2 intent-bearing paused run traces uncertain in both views', ij['exit'] == 0 and ij['status'] == 'uncertain' and it['exit'] == 0, (ij['status'], ij['code']))
check(f'T2 foreign intent: none of the {len(ITAGS)} markers in default JSON or text', not [t for t in ITAGS if H[t] in ij['stdout'] or H[t] in it['stdout']], [t for t in ITAGS if H[t] in ij['stdout'] or H[t] in it['stdout']])
unc = [c for c in ij['body']['calls'] if c['state'] == 'UNCERTAIN'] if ij['body'] else []
ep = (unc[0].get('intent') or {}).get('endpoint', {}) if unc else {}
check('T2 foreign intent endpoint: name/transport/timeout_ms visible, argv/env/cwd/files/jwt/client_assertion hidden, url stripped, headers redacted',
      ep.get('name') == 'vendor_call' and ep.get('transport') == 'http' and ep.get('timeout_ms') == 1500 and ep.get('url') == 'https://api.invalid/v1?$redacted'
      and all(ep.get(k) == {'$redacted': k} for k in ('argv', 'env', 'cwd', 'files', 'jwt', 'client_assertion')) and all(v == {'$redacted': k} for k, v in ep.get('headers', {}).items()) and len(ep.get('headers', {})) == 5, ep)
si = trace(copy2, 'reserve-1', '--json', '--show-receipts')
unc2 = [c for c in si['body']['calls'] if c['state'] == 'UNCERTAIN'] if si['body'] else []
check('T2 --show-receipts returns the intent endpoint equal to the stored descriptor', unc2 and unc2[0]['intent'] == INTENT, None)

# ------------------------------------------------------------------ concurrency, interruption, read-only
say('--- concurrency / interruption / read-only')
import threading
holder = sqlite3.connect(str(apps), timeout=1, isolation_level=None)
holder.execute('BEGIN IMMEDIATE')
holder.execute("INSERT INTO g_runs VALUES ('ghost', '{}', NULL)")
r = trace(apps, 'add-1', '--json')
g = trace(apps, 'ghost', '--json')
check('CC reader with a RESERVED writer: committed run traced complete at once; uncommitted run E_RUN_MISSING', r['exit'] == 0 and r['status'] == 'complete' and g['code'] == 'E_RUN_MISSING', (r['status'], g['code']))
holder.execute('ROLLBACK')
holder.close()
check('CC store bytes unchanged after the rolled-back writer', sha(apps) == HASHES[str(apps)])
procs = [subprocess.Popen([PY, '-m', 'primordial', 'trace', '--store', str(legacy), '--run-id', 'remembrance', '--json', '--source', str(LEGACY_SRC)], cwd=str(WORK), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(8)]
outs = [p.communicate(timeout=180) for p in procs]
bodies = [json.loads(o[0]) for o in outs if o[0].strip()]
check('CC 8 concurrent traces of the legacy store: all exit 0, identical JSON, no stderr', all(p.returncode == 0 for p in procs) and len(bodies) == 8 and all(b == bodies[0] for b in bodies) and all(o[1] == '' for o in outs), [p.returncode for p in procs])
# interruption: SIGKILL / SIGTERM a trace mid-way; the store must be byte-identical and no side files
import signal
for sig in (signal.SIGTERM, signal.SIGKILL):
    p = subprocess.Popen([PY, '-m', 'primordial', 'trace', '--store', str(apps), '--run-id', 'add-1', '--json'], cwd=str(WORK), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(0.05)
    p.send_signal(sig)
    p.communicate(timeout=60)
    check(f'CC trace killed with {sig.name} after 50 ms: store bytes unchanged, directory listing unchanged', sha(apps) == HASHES[str(apps)] and sorted(os.listdir(stores)) == LISTING, (p.returncode, sorted(os.listdir(stores))))
check('RO store hashes unchanged after every trace of this probe', all(sha(p) == h for p, h in HASHES.items()))
check('RO stores directory listing unchanged (no -wal/-shm/-journal)', sorted(os.listdir(stores)) == LISTING, sorted(os.listdir(stores)))
missing = stores / 'absent.sqlite'
r = trace(missing, 'x', '--json')
check('RO absent store -> E_HOST_IO, still absent', r['code'] == 'E_HOST_IO' and not missing.exists(), r['code'])

# ------------------------------------------------------------------ summary
passed = sum(1 for c in results['checks'] if c['ok'])
total = len(results['checks'])
say(f'SUMMARY {LABEL}: {passed}/{total} checks passed; FAIL lines: ' + ', '.join(c['name'][:60] for c in results['checks'] if not c['ok']))
results['summary'] = {'passed': passed, 'total': total}
lane = LANG / 'validation/tooling_hardening_revalidation_r3'
(lane / 'logs' / f'trace-{LABEL}.log').write_text('\n'.join(log).replace(HOME, '~') + '\n')
(lane / 'results' / f'trace-{LABEL}.json').write_text(json.dumps(results, indent=1).replace(HOME, '~') + '\n')
