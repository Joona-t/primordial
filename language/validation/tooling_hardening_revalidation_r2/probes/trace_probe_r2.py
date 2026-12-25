# SPDX-License-Identifier: Apache-2.0
"""VAL-F-TRACE revalidation probe, round 2 (lane tooling_hardening_revalidation_r2; validator, product read-only).

Builds its own stores (the real `primordial run` CLI for the inventory app; the library runtime with this lane's own
offline adapter for the uncertain/receipt runs; a copy of the shipped schema-1 fixture), then drives the real
`primordial trace` CLI in JSON and text form:
  (A) B1 re-run on fresh stores: a BLOB in EVERY column `trace` reads (both schemas), a NULL in every nullable
      column, a valid-JSON BLOB, a BLOB in another run's row (scoping), the artifact-body verdict, the legacy
      effects.state CHECK bypass (PRAGMA ignore_check_constraints) and non-integer values in INTEGER step columns;
  (B) redaction: a provider receipt and a tampered foreign intent carrying vendor API-key headers, cookies,
      bearer tokens and URL query/userinfo/fragment secrets, in both views; --show-receipts and --show-bodies scope;
  (C) a reconciled-not-resumed run through the real `reconcile --attest`, runtime-inspect agreement, a real resume;
  (D) a concurrent writer (RESERVED and EXCLUSIVE locks) while the trace reads; read-only guarantees.
Usage: trace_probe_r2.py <python> <label>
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
LANE = LANG / 'validation/tooling_hardening_revalidation_r2'
APPS = LANG / 'apps'
FIX = APPS / 'fixtures'
SEED = LANG / 'tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite'
LEGACY_SRC = LANG / 'examples/remembrance.prm'
WORK = Path('/private/tmp/tooling_hardening_revalidation_r2/trace') / LABEL
if WORK.exists():
    shutil.rmtree(WORK)
WORK.mkdir(parents=True)
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
ENV['PYTHONPATH'] = str(LANG)
results = {'interpreter': subprocess.run([PY, '--version'], capture_output=True, text=True).stdout.strip(), 'checks': [], 'observations': {}}
log = []


def say(line):
    log.append(line)
    print(line, flush=True)


def check(name, ok, detail=''):
    results['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:700]})
    say(f"{'PASS' if ok else 'FAIL'}  {name}  {str(detail)[:300]}")
    return ok


def observe(name, detail):
    results['observations'][name] = detail
    say(f"OBS   {name}  {str(detail)[:300]}")


def cli(*args, timeout=180, env=None):
    p = subprocess.run([PY, '-m', 'primordial', *args], cwd=str(WORK), env=env or ENV, capture_output=True, text=True, timeout=timeout)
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


def inputs(key, expected, tag, *values):
    return json.dumps({'key': key, 'expected': expected, 'request': {'$type': 'inventory::Request', 'tag': tag, 'values': list(values)}})


def tamper(src, name, sqls, pragmas=()):
    """Copy the store and apply SQL statements; returns (copy, rowcounts) or (None, error)."""
    copy = WORK / (name + '.sqlite')
    shutil.copyfile(src, copy)
    db = sqlite3.connect(str(copy))
    counts = []
    try:
        for pragma in pragmas:
            db.execute(pragma)
        for sql, params in sqls:
            counts.append(db.execute(sql, params).rowcount)
        db.commit()
    except sqlite3.Error as exc:
        db.close()
        copy.unlink()
        return None, str(exc)
    db.close()
    return copy, counts


def both_views_e_journal(label, copy, run, message):
    """A tampered row must be E_JOURNAL with the exact message in the JSON view (exit 1, empty stderr) and in the
    text view (exit 1, `E_JOURNAL at 0:0: <message>` on stderr), never a traceback."""
    j = trace(copy, run, '--json')
    t = trace(copy, run)
    ok_j = j['exit'] == 1 and j['code'] == 'E_JOURNAL' and j['message'] == message and j['stderr'] == '' and not j['traceback']
    ok_t = t['exit'] == 1 and t['code'] == 'E_JOURNAL' and message in t['stderr'] and not t['traceback']
    return check(label, ok_j and ok_t, (j['code'], j['message'], t['stderr'].strip()[:160], 'tb' if (j['traceback'] or t['traceback']) else ''))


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
other = stores / 'caps-other.json'
other.write_text(json.dumps({'grants': {'state.read': ['other'], 'state.write': ['other'], 'store.read': ['default'], 'store.write': ['default']}}))
r = cli('run', inv, *LOCK, '--inputs', inputs('warehouse', 0, 'Read'), *ST, '--run-id', 'perm-1', '--capabilities', str(other), '--json')
check('S perm-1 stopped on E_PERMISSION', r['exit'] == 1 and r['code'] == 'E_PERMISSION', r['code'])

# Library-built store with this lane's adapter; every secret is a unique marker.
H = {}


def mark(tag):
    H[tag] = 'R2-' + tag + '-' + hashlib.sha256(('r2' + tag).encode()).hexdigest()[:8]
    return H[tag]


RECEIPT = {
    'model': 'r2-fixture-model', 'request_id': 'req-r2-0001', 'finish_reason': 'stop', 'Content-Type': 'application/json',
    'usage': {'tokens': 5, 'prompt_tokens': 2, 'tokens_used': 5},
    'idempotency_key': mark('IDEM-VISIBLE'),
    'headers': {
        'x-goog-api-key': mark('GOOG'), 'Ocp-Apim-Subscription-Key': mark('OCP'), 'anthropic-api-key': mark('ANTH'),
        'openai-api-key': mark('OAI'), 'X-API-KEY': mark('XAPIUP'), 'apiKey': mark('APIKEYCAMEL'), 'Api-Key': mark('APIKEYDASH'),
        'Authorization': 'Bearer ' + mark('BEARER'), 'authorization': 'Basic ' + mark('BASIC'),
        'Cookie': 'sid=' + mark('COOKIE') + '; Path=/', 'Set-Cookie': 'sid=' + mark('SETCOOKIE') + '; HttpOnly', 'set-cookie': mark('SETCOOKIE2'),
        'Proxy-Authorization': 'Bearer ' + mark('PROXY'), 'X-Amz-Security-Token': mark('AMZ'), 'x-vault-token': mark('VAULT'),
        'X-Auth-Token': mark('XAUTH'), 'api key': mark('NBSP'), 'refresh_token': mark('REFRESH'), 'id_token': mark('IDTOK'),
        'X-Hub-Signature-256': 'sha256=' + mark('HUBSIG'), 'client_secret': mark('CSECRET'), 'private-key': mark('PRIVKEY'),
    },
    'passphrase': mark('PASSPHRASE'), 'jwt': mark('JWT'), 'client_assertion': mark('CASSERTION'), 'otp': mark('OTP'),
    'url': 'https://p.invalid/v1?api_key=' + mark('URLQ'), 'endpoint_url': 'https://p.invalid/v2#' + mark('URLFRAG'),
    'mirror': 'https://svc:' + mark('UINFO') + '@m.invalid/v1', 'urls': ['https://a.invalid/?sig=' + mark('LIST1'), 'https://b.invalid/plain'],
    'note': 'see https://t.invalid/x?token=' + mark('EMBED') + ' for details',
    'plain_url': 'https://plain.invalid/v1/complete',
    'https://k.invalid/?key=' + mark('URLKEY'): 'under-url-key',
    'https://ops:' + mark('URLKEYUSER') + '@h.invalid/p': 'under-userinfo-key',
    # outside the documented heuristic (observations, not verdicts)
    'probe': {'api​key': mark('ZWSP'), 'header_list': [{'name': 'Authorization', 'value': 'Bearer ' + mark('HARLIST')}],
              'nonce': mark('NONCE'), 'WWW-Authenticate': 'Basic realm=' + mark('WWWAUTH'), 'connection_string': 'Password=' + mark('CONNSTR')},
}
OUTSIDE = {'IDEM-VISIBLE', 'ZWSP', 'HARLIST', 'NONCE', 'WWWAUTH', 'CONNSTR'}
SECRET_TAGS = [t for t in H if t not in OUTSIDE]
unc = stores / 'unc.sqlite'
builder = r'''
import json, sys
sys.path.insert(0, %r)
from primordial.general import check_source
from primordial.general_runtime import execute_general, runtime_intrinsics, Capabilities
from primordial.providers import OfflineProvider, ProviderResult
from primordial.frontend import Diagnostic
RECEIPT = json.loads(%r)
class R2(OfflineProvider):
    identity = 'r2-adapter-v1'
    def derive(self, text, **kw):
        return ProviderResult(text.upper(), RECEIPT)
src = 'module main; task main(x: Text) -> Text effects [store.write,store.read,model.call] { let a=remember(x); let b=derive(a); return artifact_text(b); }'
program = check_source(src, intrinsics=runtime_intrinsics())
grants = Capabilities.unrestricted_names(['store.write', 'store.read', 'model.call'])
def lose(phase, address):
    if phase == 'after_response': raise RuntimeError('receipt lost')
try:
    execute_general(program, {'x': 'INPUT-TEXT-MARKER-lost-r2'}, %r, 'lost', grants, adapter=R2(), fault=lose)
    print('NOT UNCERTAIN')
except Diagnostic as exc:
    print(exc.code)
print(execute_general(program, {'x': 'INPUT-TEXT-MARKER-vend-r2'}, %r, 'vend', grants, adapter=R2())['status'])
''' % (str(LANG), json.dumps(RECEIPT), str(unc), str(unc))
b = subprocess.run([PY, '-c', builder], env=ENV, cwd=str(WORK), capture_output=True, text=True)
check('S library store: lost -> E_EFFECT_UNCERTAIN, vend -> complete', b.stdout.split() == ['E_EFFECT_UNCERTAIN', 'complete'], (b.stdout, b.stderr[-300:]))
legacy = stores / 'legacy.sqlite'
shutil.copyfile(SEED, legacy)
HASHES = {p: sha(p) for p in (apps, unc, legacy)}
LISTING = sorted(os.listdir(stores))

for store, run, want in ((apps, 'add-1', 'complete'), (apps, 'reserve-1', 'paused'), (apps, 'perm-1', 'error'), (unc, 'lost', 'uncertain'), (unc, 'vend', 'complete'), (legacy, 'remembrance', 'paused')):
    r = trace(store, run, '--json')
    check(f'S baseline {run} -> {want}', r['exit'] == 0 and r['status'] == want, (r['status'], r['code']))
db = sqlite3.connect(str(unc))
LOST_ADDR = db.execute("SELECT address FROM g_intents WHERE run='lost'").fetchone()[0]
VEND_ADDR = db.execute("SELECT address FROM g_provider_receipts WHERE run='vend'").fetchone()[0]
VEND_OUTBOX = db.execute("SELECT count(*) FROM g_outbox WHERE run='vend'").fetchone()[0]
db.close()
observe('S vend run g_outbox rows (artifact_text does not write the outbox)', VEND_OUTBOX)
db = sqlite3.connect(str(apps))
FIRST_ADD = "rowid=(SELECT MIN(rowid) FROM g_events WHERE run='add-1')"
ADD_EVENTS = db.execute("SELECT count(*) FROM g_events WHERE run='add-1'").fetchone()[0]
RES_EVENTS = db.execute("SELECT count(*) FROM g_events WHERE run='reserve-1'").fetchone()[0]
db.close()
observe('S event counts add-1 / reserve-1', (ADD_EVENTS, RES_EVENTS))

# ------------------------------------------------------------------ (A) B1 and the whole column matrix
say('--- (A) BLOB / NULL in every column trace reads')
BLOB = "X'00'"
JSONBLOB = "X'7b7d'"  # a BLOB holding `{}`
general_cases = [
    # (store, run, row name, column, sql) -- the six B1 sites first
    (apps, 'add-1', 'general receipt', 'op', f"UPDATE g_events SET op=X'6465726976' WHERE run='add-1' AND {FIRST_ADD}"),
    (apps, 'add-1', 'general receipt', 'input_hash', f"UPDATE g_events SET input_hash={BLOB} WHERE run='add-1' AND {FIRST_ADD}"),
    (unc, 'vend', 'outbox entry', 'text', f"INSERT INTO g_outbox VALUES ('vend','entry:main::main/main:1:0','sha256:r2',{BLOB})"),
    (unc, 'vend', 'child', 'source', f"INSERT INTO g_children VALUES ('vend','c1',{BLOB},'running')"),
    (unc, 'vend', 'child', 'state', f"INSERT INTO g_children VALUES ('vend','c2','sha256:r2',{BLOB})"),
    (unc, 'vend', 'child', 'id', f"INSERT INTO g_children VALUES ('vend',{BLOB},'sha256:r2','running')"),
    # the rest of the general matrix
    (apps, 'add-1', 'run', 'identity', f"UPDATE g_runs SET identity={BLOB} WHERE id='add-1'"),
    (apps, 'add-1', 'run', 'identity', f"UPDATE g_runs SET identity={JSONBLOB} WHERE id='add-1'"),
    (apps, 'add-1', 'run', 'result', f"UPDATE g_runs SET result={BLOB} WHERE id='add-1'"),
    (apps, 'add-1', 'run', 'result', f"UPDATE g_runs SET result={JSONBLOB} WHERE id='add-1'"),
    (apps, 'add-1', 'general receipt', 'address', f"UPDATE g_events SET address={BLOB} WHERE run='add-1' AND {FIRST_ADD}"),
    (apps, 'add-1', 'general receipt', 'result', f"UPDATE g_events SET result={BLOB} WHERE run='add-1' AND {FIRST_ADD}"),
    (apps, 'add-1', 'general receipt', 'result', f"UPDATE g_events SET result={JSONBLOB} WHERE run='add-1' AND {FIRST_ADD}"),
    (apps, 'add-1', 'general receipt', 'result', f"UPDATE g_events SET result=X'ff' WHERE run='add-1' AND {FIRST_ADD}"),
    (unc, 'lost', 'intent', 'address', f"UPDATE g_intents SET address={BLOB} WHERE run='lost'"),
    (unc, 'lost', 'intent', 'identity', f"UPDATE g_intents SET identity={BLOB} WHERE run='lost'"),
    (unc, 'lost', 'intent', 'identity', f"UPDATE g_intents SET identity={JSONBLOB} WHERE run='lost'"),
    (unc, 'vend', 'provider receipt', 'address', f"UPDATE g_provider_receipts SET address={BLOB} WHERE run='vend'"),
    (unc, 'vend', 'provider receipt', 'body', f"UPDATE g_provider_receipts SET body={BLOB} WHERE run='vend'"),
    (unc, 'vend', 'provider receipt', 'body', f"UPDATE g_provider_receipts SET body={JSONBLOB} WHERE run='vend'"),
    (unc, 'vend', 'reconciliation', 'receipt_id', f"INSERT INTO g_reconciliations VALUES ({BLOB},'vend','entry:main::main/main:2:0','{{}}')"),
    (unc, 'vend', 'reconciliation', 'address', f"INSERT INTO g_reconciliations VALUES ('rc-1','vend',{BLOB},'{{}}')"),
    (unc, 'vend', 'reconciliation', 'evidence', f"INSERT INTO g_reconciliations VALUES ('rc-2','vend','entry:main::main/main:2:0',{BLOB})"),
    (unc, 'vend', 'reconciliation', 'evidence', f"INSERT INTO g_reconciliations VALUES ('rc-3','vend','entry:main::main/main:2:0',{JSONBLOB})"),
    (unc, 'vend', 'outbox entry', 'address', f"INSERT INTO g_outbox VALUES ('vend',{BLOB},'sha256:r2','t')"),
    (unc, 'vend', 'outbox entry', 'artifact', f"INSERT INTO g_outbox VALUES ('vend','entry:main::main/main:1:0',{BLOB},'t')"),
    # NULL in every nullable column (schema: composite keys leave them nullable)
    (apps, 'add-1', 'general receipt', 'address', f"UPDATE g_events SET address=NULL WHERE run='add-1' AND {FIRST_ADD}"),
    (unc, 'lost', 'intent', 'address', "UPDATE g_intents SET address=NULL WHERE run='lost'"),
    (unc, 'vend', 'provider receipt', 'address', "UPDATE g_provider_receipts SET address=NULL WHERE run='vend'"),
    (unc, 'vend', 'reconciliation', 'address', "INSERT INTO g_reconciliations VALUES ('rc-4','vend',NULL,'{}')"),
    (unc, 'vend', 'outbox entry', 'address', "INSERT INTO g_outbox VALUES ('vend',NULL,'sha256:r2','t')"),
    (unc, 'vend', 'outbox entry', 'artifact', "INSERT INTO g_outbox VALUES ('vend','entry:main::main/main:1:0',NULL,'t')"),
    (unc, 'vend', 'child', 'id', "INSERT INTO g_children VALUES ('vend',NULL,'sha256:r2','running')"),
]
for index, (store, run, what, column, sql) in enumerate(general_cases):
    copy, counts = tamper(store, f'a-{index}', [(sql, ())])
    if copy is None:
        check(f'A[{index}] tamper applied: {sql[:70]}', False, counts)
        continue
    if not all(c >= 1 for c in counts):
        check(f'A[{index}] tamper hit a row: {sql[:70]}', False, counts)
        continue
    both_views_e_journal(f'A[{index}] {what}.{column} <- {sql.split(" SET ")[1][:28] if " SET " in sql else "INSERT"} -> E_JOURNAL both views', copy, run, f'Malformed {what}: {column} is not text')

# g_runs.result NULL is the runtime's own value (perm-1): traced, not refused
r = trace(apps, 'perm-1', '--json')
check('A g_runs.result NULL (runtime-written, perm-1) is traced as error, not E_JOURNAL', r['exit'] == 0 and r['status'] == 'error' and r['body']['run']['result'] is None, (r['status'], r['code']))

# scoping: a BLOB in ANOTHER run's row must not touch this run
copy, counts = tamper(apps, 'a-scope-other', [("UPDATE g_events SET op=X'00' WHERE run='reserve-1'", ()), ("UPDATE g_runs SET identity=X'00' WHERE id='reserve-1'", ())])
r = trace(copy, 'add-1', '--json')
check('A scoping: BLOBs in reserve-1 rows leave add-1 complete, untouched', r['exit'] == 0 and r['status'] == 'complete' and len(r['body']['calls']) == ADD_EVENTS, (r['status'], r['code'], counts))
r2 = trace(copy, 'reserve-1', '--json')
check('A scoping: the tampered reserve-1 itself is E_JOURNAL', r2['exit'] == 1 and r2['code'] == 'E_JOURNAL', r2['message'])
# a BLOB in the run-key column makes the row invisible to the run (WHERE run=? on a text id)
copy, counts = tamper(apps, 'a-runkey', [(f"UPDATE g_events SET run=X'00' WHERE run='add-1' AND {FIRST_ADD}", ())])
r = trace(copy, 'add-1', '--json')
check('A g_events.run as a BLOB: the row leaves the run; trace completes (one call fewer), no traceback', r['exit'] == 0 and not r['traceback'] and len(r['body']['calls']) == ADD_EVENTS - 1, (r['exit'], r['status'], len((r['body'] or {}).get('calls', []))))
observe('A g_events.run BLOB: status of add-1 afterwards', r['status'])
# numbers in TEXT-affinity columns are coerced to text by SQLite: traced
copy, counts = tamper(apps, 'a-int-op', [(f"UPDATE g_events SET op=5 WHERE run='add-1' AND {FIRST_ADD}", ())])
r = trace(copy, 'add-1', '--json')
check('A integer in g_events.op is stored as text "5" (affinity) and traced, no traceback', r['exit'] == 0 and r['body']['calls'][0]['op'] == '5', (r['status'], (r['body'] or {}).get('calls', [{}])[0].get('op')))

# artifact body that is not text: a verdict, not E_JOURNAL (the vend run's artifact_text result references one)
rj = trace(unc, 'vend', '--json')
ART_IDS = [a['id'] for a in rj['body']['artifacts']]
observe('A artifacts referenced by vend', ART_IDS)
check('A vend references at least one artifact with integrity ok', len(ART_IDS) >= 1 and all(a['integrity'] == 'ok' for a in rj['body']['artifacts']), rj['body']['artifacts'])
if ART_IDS:
    copy, counts = tamper(unc, 'a-artifact-blob', [("UPDATE artifacts SET body=X'0001' WHERE id=?", (ART_IDS[0],))])
    r = trace(copy, 'vend', '--json')
    bad = [a for a in (r['body'] or {}).get('artifacts', []) if a.get('integrity') == 'not-text']
    check('A artifacts.body BLOB (general) -> integrity not-text, bytes 2, trace exit 0, status unchanged', r['exit'] == 0 and r['status'] == 'complete' and len(bad) == 1 and bad[0]['bytes'] == 2 and bad[0]['id'] == ART_IDS[0] and 'text' not in bad[0], (r['exit'], r['code'], bad))
    t = trace(copy, 'vend')
    check('A artifacts.body BLOB text view: integrity=not-text  bytes=2', t['exit'] == 0 and f'{ART_IDS[0]}  integrity=not-text  bytes=2' in t['stdout'], t['stdout'][:0])
    sbb = trace(copy, 'vend', '--json', '--show-bodies')
    check('A artifacts.body BLOB with --show-bodies: still the not-text verdict, no bytes leaked as text', sbb['exit'] == 0 and [a for a in sbb['body']['artifacts'] if a['id'] == ART_IDS[0]][0] == {'id': ART_IDS[0], 'integrity': 'not-text', 'bytes': 2}, [a for a in (sbb['body'] or {}).get('artifacts', []) if a['id'] == ART_IDS[0]])
    copy, counts = tamper(unc, 'a-artifact-int', [("UPDATE artifacts SET body=7 WHERE id=?", (ART_IDS[0],))])
    r = trace(copy, 'vend', '--json')
    verdict = [a for a in (r['body'] or {}).get('artifacts', []) if a['id'] == ART_IDS[0]]
    check('A artifacts.body integer 7 (coerced text) -> invalid-envelope verdict, no traceback', r['exit'] == 0 and verdict and verdict[0]['integrity'] == 'invalid-envelope', verdict)
    copy, counts = tamper(unc, 'a-artifact-missing', [("DELETE FROM artifacts WHERE id=?", (ART_IDS[0],))])
    r = trace(copy, 'vend', '--json')
    verdict = [a for a in (r['body'] or {}).get('artifacts', []) if a['id'] == ART_IDS[0]]
    check('A artifact row deleted -> integrity missing, trace completes', r['exit'] == 0 and verdict and verdict[0]['integrity'] == 'missing', verdict)

# legacy schema
say('--- (A) legacy schema')
LEG_ART = 'sha256:593c4def3eed5b7f71b15bdece25c6bc4892529c908d5eccd2e875597d3e981a'
legacy_cases = [
    ('run', 'source_hash', f"UPDATE runs SET source_hash={BLOB} WHERE id='remembrance'"),
    ('run', 'version', f"UPDATE runs SET version={BLOB} WHERE id='remembrance'"),
    ('run', 'adapter', f"UPDATE runs SET adapter={BLOB} WHERE id='remembrance'"),
    ('step receipt', 'result', f"UPDATE steps SET result={BLOB} WHERE run='remembrance' AND step=1"),
    ('step receipt', 'result', f"UPDATE steps SET result={JSONBLOB} WHERE run='remembrance' AND step=3"),
    ('outbox entry', 'artifact', f"INSERT INTO outbox VALUES ('remembrance',3,{BLOB},'t')"),
    ('outbox entry', 'text', f"INSERT INTO outbox VALUES ('remembrance',3,'{LEG_ART}',{BLOB})"),
]
for index, (what, column, sql) in enumerate(legacy_cases):
    copy, counts = tamper(legacy, f'l-{index}', [(sql, ())])
    if copy is None:
        check(f'L[{index}] tamper applied: {sql[:70]}', False, counts)
        continue
    both_views_e_journal(f'L[{index}] legacy {what}.{column} BLOB -> E_JOURNAL both views', copy, 'remembrance', f'Malformed {what}: {column} is not text')
    if what == 'run':
        s = trace(copy, 'remembrance', '--json', '--source', str(LEGACY_SRC))
        check(f'L[{index}] same with --source (check precedes the source read)', s['exit'] == 1 and s['code'] == 'E_JOURNAL' and not s['traceback'], (s['code'], s['message']))
copy, counts = tamper(legacy, 'l-artifact', [("UPDATE artifacts SET body=X'00' WHERE id=?", (LEG_ART,))])
r = trace(copy, 'remembrance', '--json')
bad = [a for a in (r['body'] or {}).get('artifacts', []) if a.get('integrity') == 'not-text']
check('L artifacts.body BLOB (legacy) -> one not-text verdict, bytes 1, others ok, exit 0', r['exit'] == 0 and len(bad) == 1 and bad[0]['bytes'] == 1 and all(a['integrity'] == 'ok' for a in r['body']['artifacts'] if a is not bad[0]), (r['exit'], r['code'], [(a['id'][:16], a['integrity']) for a in (r['body'] or {}).get('artifacts', [])]))
# effects.state: the receipt says the CHECK constraint refuses a BLOB; confirm, then bypass the constraint
copy, err = tamper(legacy, 'l-effstate-check', [("UPDATE effects SET state=X'00' WHERE run='remembrance'", ())])
check('L effects.state BLOB refused by the CHECK constraint (receipt claim)', copy is None and 'CHECK constraint failed' in str(err), err)
copy, counts = tamper(legacy, 'l-effstate-bypass', [("UPDATE effects SET state=X'00' WHERE run='remembrance'", ())], pragmas=('PRAGMA ignore_check_constraints=ON',))
if copy is not None:
    j = trace(copy, 'remembrance', '--json')
    t = trace(copy, 'remembrance')
    s = trace(copy, 'remembrance', '--json', '--source', str(LEGACY_SRC))
    observe('L effects.state BLOB past the CHECK (PRAGMA ignore_check_constraints): JSON / text / --source', [(x['exit'], x['code'], x['traceback'], x['stderr'].strip().splitlines()[-1][:160] if x['stderr'].strip() else '') for x in (j, t, s)])
    check('L effects.state BLOB written past the CHECK constraint: no traceback in any view', not (j['traceback'] or t['traceback'] or s['traceback']), (j['exit'], t['exit'], s['exit']))
else:
    check('L effects.state bypass tamper applied', False, counts)
# INTEGER columns holding text/BLOB (INTEGER affinity keeps a non-numeric text and any BLOB)
int_cases = [
    ('steps.step text', "UPDATE steps SET step='a' WHERE run='remembrance' AND step=3"),
    ('steps.step BLOB', "UPDATE steps SET step=X'00' WHERE run='remembrance' AND step=3"),
    ('effects.step text', "UPDATE effects SET step='a' WHERE run='remembrance'"),
    ('outbox.step text', f"INSERT INTO outbox VALUES ('remembrance','a','{LEG_ART}','t')"),
    ('steps.step real 1.5', "UPDATE steps SET step=1.5 WHERE run='remembrance' AND step=3"),
]
for index, (what, sql) in enumerate(int_cases):
    copy, counts = tamper(legacy, f'l-int-{index}', [(sql, ())])
    if copy is None:
        check(f'LI[{index}] tamper applied: {what}', False, counts)
        continue
    j = trace(copy, 'remembrance', '--json')
    t = trace(copy, 'remembrance')
    s = trace(copy, 'remembrance', '--json', '--source', str(LEGACY_SRC))
    observe(f'LI[{index}] {what}: (exit, code, traceback, last stderr line) for JSON / text / --source',
            [(x['exit'], x['code'], x['traceback'], x['stderr'].strip().splitlines()[-1][:160] if x['stderr'].strip() else '') for x in (j, t, s)])
    check(f'LI[{index}] legacy INTEGER column {what}: no traceback in JSON, text or --source view', not (j['traceback'] or t['traceback'] or s['traceback']), (j['exit'], t['exit'], s['exit']))

# ------------------------------------------------------------------ (B) redaction
say('--- (B) redaction')
dj = trace(unc, 'vend', '--json')
dt = trace(unc, 'vend')
check('B default JSON view: exit 0, none of the secret markers, no input text', dj['exit'] == 0 and not any(H[t] in dj['stdout'] for t in SECRET_TAGS) and 'INPUT-TEXT-MARKER' not in dj['stdout'], [t for t in SECRET_TAGS if H[t] in dj['stdout']])
check('B default text view: exit 0, none of the secret markers, no input text', dt['exit'] == 0 and not any(H[t] in dt['stdout'] for t in SECRET_TAGS) and 'INPUT-TEXT-MARKER' not in dt['stdout'], [t for t in SECRET_TAGS if H[t] in dt['stdout']])
receipt_view = dj['body']['provider_receipts'][0]
body = receipt_view['body']
fields = receipt_view['redacted_fields']
hdr = body.get('headers', {})
all_header_keys = list(RECEIPT['headers'])
check('B every header key is {"$redacted": key} (22 spellings incl. X-API-KEY, apiKey, Api-Key, NBSP, private-key, refresh_token, id_token)',
      all(hdr.get(k) == {'$redacted': k} for k in all_header_keys), [k for k in all_header_keys if hdr.get(k) != {'$redacted': k}])
check('B passphrase/jwt/client_assertion/otp redacted', all(body.get(k) == {'$redacted': k} for k in ('passphrase', 'jwt', 'client_assertion', 'otp')), {k: body.get(k) for k in ('passphrase', 'jwt', 'client_assertion', 'otp')})
check('B url query stripped', body.get('url') == 'https://p.invalid/v1?$redacted', body.get('url'))
check('B fragment stripped', body.get('endpoint_url') == 'https://p.invalid/v2?$redacted', body.get('endpoint_url'))
check('B userinfo stripped', body.get('mirror') == 'https://$redacted@m.invalid/v1', body.get('mirror'))
check('B list element stripped, plain kept', body.get('urls') == ['https://a.invalid/?$redacted', 'https://b.invalid/plain'] and body.get('plain_url') == 'https://plain.invalid/v1/complete', body.get('urls'))
check('B URL embedded in free text stripped', body.get('note') == 'see https://t.invalid/x?$redacted for details', body.get('note'))
check('B URL-shaped keys stripped before printing', 'https://k.invalid/?$redacted' in body and 'https://$redacted@h.invalid/p' in body and not any(H[t] in k for k in body for t in ('URLKEY', 'URLKEYUSER')), [k for k in body if 'invalid' in k])
check('B visible by design: idempotency_key, usage counts, model, request_id, Content-Type', body.get('idempotency_key') == H['IDEM-VISIBLE'] and body.get('usage') == RECEIPT['usage'] and body.get('model') == 'r2-fixture-model' and body.get('Content-Type') == 'application/json', (body.get('idempotency_key'), body.get('usage')))
check('B redacted_fields carries no marker and names stripped forms only', not any(H[t] in f for f in fields for t in H) and any(f.endswith(':query') for f in fields) and any(f.endswith(':key') for f in fields), fields[:12])
visible_outside = [t for t in OUTSIDE - {'IDEM-VISIBLE'} if H[t] in dj['stdout']]
observe('B keys outside the documented heuristic still visible by default (zero-width-space key, name/value header list, nonce, WWW-Authenticate, connection_string)', visible_outside)
# --show-receipts: the stored row, nothing else
db = sqlite3.connect(str(unc))
stored = json.loads(db.execute("SELECT body FROM g_provider_receipts WHERE run='vend'").fetchone()[0])
db.close()
sr = trace(unc, 'vend', '--json', '--show-receipts')
full = sr['body']['provider_receipts'][0]
check('B --show-receipts body == stored row == RECEIPT, every marker present, redacted_fields absent, sha256 equal', full['body'] == stored == RECEIPT and all(H[t] in sr['stdout'] for t in SECRET_TAGS) and 'redacted_fields' not in full and full['sha256'] == receipt_view['sha256'], [k for k in RECEIPT if full['body'].get(k) != RECEIPT[k]][:5])
check('B --show-receipts reveals no input text and no artifact text', 'INPUT-TEXT-MARKER' not in sr['stdout'] and all('text' not in a for a in sr['body']['artifacts']), '')
srt = trace(unc, 'vend', '--show-receipts')
check('B --show-receipts text view shows the markers', srt['exit'] == 0 and all(H[t] in srt['stdout'] for t in SECRET_TAGS), [t for t in SECRET_TAGS if H[t] not in srt['stdout']][:5])
sb = trace(unc, 'vend', '--json', '--show-bodies')
check('B --show-bodies reveals the input text and no receipt marker', 'INPUT-TEXT-MARKER-vend-r2' in sb['stdout'] and not any(H[t] in sb['stdout'] for t in SECRET_TAGS), '')
# the unreceipted intent, as written by the runtime
lj = trace(unc, 'lost', '--json')
unc_call = [c for c in lj['body']['calls'] if c['state'] == 'UNCERTAIN'][0]
check('B lost intent default view: adapter and idempotency_key only, no input text', set(unc_call['intent']) <= {'adapter', 'idempotency_key', 'kind'} and unc_call['intent'].get('adapter') == 'r2-adapter-v1' and 'INPUT-TEXT-MARKER' not in lj['stdout'], unc_call['intent'])
# a foreign intent carrying credentials (tampered identity on a copy): the endpoint descriptor is redacted like a receipt
db = sqlite3.connect(str(unc))
lost_identity = json.loads(db.execute("SELECT identity FROM g_intents WHERE run='lost'").fetchone()[0])
db.close()
foreign = dict(lost_identity)
foreign.update(kind='foreign', operation='call', endpoint={
    'name': 'vendor_call', 'transport': 'http', 'url': 'https://api.vendor.invalid/v1/complete?api_key=' + mark('INT-URLQ'),
    'headers': {'Authorization': 'Bearer ' + mark('INT-BEARER'), 'Cookie': 'session=' + mark('INT-COOKIE'), 'x-goog-api-key': mark('INT-GOOG'),
                'Ocp-Apim-Subscription-Key': mark('INT-OCP'), 'X-Api-Key': mark('INT-XAPI')},
    'argv': ['/usr/bin/env', 'SECRET=' + mark('INT-ARGV')], 'env': {'OPENAI_API_KEY': mark('INT-ENV')}, 'cwd': '/Users/someone/' + mark('INT-CWD'),
    'files': ['/Users/someone/' + mark('INT-FILES')], 'timeout_ms': 5000})
INTENT_TAGS = [t for t in H if t.startswith('INT-')]
copy, counts = tamper(unc, 'b-foreign-intent', [("UPDATE g_intents SET identity=? WHERE run='lost'", (json.dumps(foreign),))])
fj = trace(copy, 'lost', '--json')
ft = trace(copy, 'lost')
fcall = [c for c in fj['body']['calls'] if c['state'] == 'UNCERTAIN'][0]
check('B foreign intent with vendor headers/cookie/bearer/URL key/argv/env/cwd/files: default JSON hides every marker; op is call', fj['exit'] == 0 and not any(H[t] in fj['stdout'] for t in INTENT_TAGS) and fcall['op'] == 'call', ([t for t in INTENT_TAGS if H[t] in fj['stdout']], fcall.get('op')))
check('B foreign intent default text view hides every marker, shows endpoint=vendor_call/http', ft['exit'] == 0 and not any(H[t] in ft['stdout'] for t in INTENT_TAGS) and 'endpoint=vendor_call/http' in ft['stdout'], [t for t in INTENT_TAGS if H[t] in ft['stdout']])
ep = fcall['intent']['endpoint']
check('B foreign intent: headers all {"$redacted"}, url query stripped, argv/env/cwd/files hidden, name/transport/timeout_ms visible',
      all(ep['headers'].get(k) == {'$redacted': k} for k in foreign['endpoint']['headers']) and ep['url'] == 'https://api.vendor.invalid/v1/complete?$redacted'
      and all(ep.get(k) == {'$redacted': k} for k in ('argv', 'env', 'cwd', 'files')) and ep['name'] == 'vendor_call' and ep['timeout_ms'] == 5000, ep)
check('B foreign intent intent_redacted_fields carries no marker', not any(H[t] in f for f in fcall['intent_redacted_fields'] for t in INTENT_TAGS), fcall['intent_redacted_fields'])
fs = trace(copy, 'lost', '--json', '--show-receipts')
fcall_full = [c for c in fs['body']['calls'] if c['state'] == 'UNCERTAIN'][0]
check('B foreign intent --show-receipts: endpoint equals the stored descriptor, every marker present, no redacted list', fcall_full['intent']['endpoint'] == foreign['endpoint'] and all(H[t] in fs['stdout'] for t in INTENT_TAGS) and 'intent_redacted_fields' not in fcall_full, '')
check('B foreign intent --show-receipts does not reveal the input text', 'INPUT-TEXT-MARKER' not in fs['stdout'], '')

# ------------------------------------------------------------------ (C) reconciled, not resumed
say('--- (C) reconciled, not resumed')
recon = WORK / 'recon.sqlite'
shutil.copyfile(unc, recon)
TEXT = 'RECON-TEXT-MARKER-r2 the output an operator saw'
receipt = {'receipt_id': 'r2-attest-1', 'intent': lost_identity, 'text': TEXT,
           'evidence': {'kind': 'operator-observation', 'authority': 'r2-operator', 'statement': 'console observation',
                        'observed_output_sha256': hashlib.sha256(TEXT.encode()).hexdigest()}}
rp = WORK / 'receipt.json'
rp.write_text(json.dumps(receipt))
a = cli('reconcile', '--store', str(recon), '--run-id', 'lost', '--address', LOST_ADDR, '--receipt', str(rp), '--attest', '--json')
check('C reconcile --attest -> attested, operator-attestation, provider_verified false', a['exit'] == 0 and a['status'] == 'attested' and a['body'].get('provider_verified') is False and a['body'].get('authority_kind') == 'operator-attestation', (a['status'], a['code'], a['message']))
cj = trace(recon, 'lost', '--json')
ct = trace(recon, 'lost')
tb = cj['body']
check('C status reconciled, outcome null, reason names operator-attestation / provider_verified false / awaits resume', tb['status'] == 'reconciled' and tb['outcome'] is None and all(x in tb['status_reason'] for x in ('operator-attestation', 'provider_verified false', 'awaits resume')), (tb['status'], tb['status_reason'][:160]))
derive = [c for c in tb['calls'] if c['address'] == LOST_ADDR]
check('C the adjudicated call is complete/derive with reconciliation{receipt_id, authority_kind, provider_verified}', len(derive) == 1 and derive[0]['state'] == 'complete' and derive[0]['op'] == 'derive' and derive[0].get('reconciliation') == {'receipt_id': 'r2-attest-1', 'authority_kind': 'operator-attestation', 'provider_verified': False}, derive)
check('C uncertain empty; no other call carries a reconciliation', tb['uncertain'] == [] and all('reconciliation' not in c for c in tb['calls'] if c['address'] != LOST_ADDR), '')
rec = tb['reconciliations'][0]
check('C reconciliations[0]: text summary with sha256, text hidden', rec['receipt_id'] == 'r2-attest-1' and rec['text']['sha256'] == hashlib.sha256(TEXT.encode()).hexdigest() and 'RECON-TEXT-MARKER' not in cj['stdout'], rec)
check('C text view: status: reconciled, reconciled=r2-attest-1 on the call line, text hidden', 'status: reconciled' in ct['stdout'] and 'reconciled=r2-attest-1' in ct['stdout'] and 'RECON-TEXT-MARKER' not in ct['stdout'], ct['stdout'][:0])
sbj = trace(recon, 'lost', '--json', '--show-bodies')
check('C --show-bodies reveals the attested text', 'RECON-TEXT-MARKER-r2' in sbj['stdout'], '')
ri = cli('runtime-inspect', '--store', str(recon), '--run-id', 'lost', '--json')
check('C runtime-inspect agrees: address under provider_uncertain and not under uncertain', ri['exit'] == 0 and LOST_ADDR in (ri['body'] or {}).get('provider_uncertain', []) and LOST_ADDR not in (ri['body'] or {}).get('uncertain', ['x']), (ri['exit'], ri['code']))
# B1 family on the reconciliation row itself (real row, not an insert)
for column, sql in (('receipt_id', "UPDATE g_reconciliations SET receipt_id=X'00' WHERE run='lost'"), ('evidence', "UPDATE g_reconciliations SET evidence=X'00' WHERE run='lost'"), ('address', "UPDATE g_reconciliations SET address=X'00' WHERE run='lost'")):
    copy, counts = tamper(recon, 'c-blob-' + column, [(sql, ())])
    both_views_e_journal(f'C real g_reconciliations.{column} BLOB -> E_JOURNAL both views', copy, 'lost', f'Malformed reconciliation: {column} is not text')
copy, counts = tamper(recon, 'c-evidence-wrongtype', [("UPDATE g_reconciliations SET evidence='[1,2]' WHERE run='lost'", ())])
r = trace(copy, 'lost', '--json')
observe('C g_reconciliations.evidence holding a JSON list (wrong type, text): status / authority_kind', (r['exit'], r['code'], r['status'], (r['body'] or {}).get('reconciliations', [{}])[0].get('authority_kind') if r['body'] and r['body'].get('reconciliations') else None))
check('C evidence as a JSON list: no traceback', not r['traceback'], (r['exit'], r['code']))
# real resume via the library; the provider must not be called
resume = r'''
import sys, json
sys.path.insert(0, %r)
from primordial.general import check_source
from primordial.general_runtime import execute_general, runtime_intrinsics, Capabilities
from primordial.providers import OfflineProvider
class Never(OfflineProvider):
    identity = 'r2-adapter-v1'
    def derive(self, text, **kw):
        raise AssertionError('provider called on resume')
src = 'module main; task main(x: Text) -> Text effects [store.write,store.read,model.call] { let a=remember(x); let b=derive(a); return artifact_text(b); }'
program = check_source(src, intrinsics=runtime_intrinsics())
grants = Capabilities.unrestricted_names(['store.write', 'store.read', 'model.call'])
print(json.dumps(execute_general(program, {'x': 'INPUT-TEXT-MARKER-lost-r2'}, %r, 'lost', grants, adapter=Never())))
''' % (str(LANG), str(recon))
rs = subprocess.run([PY, '-c', resume], env=ENV, cwd=str(WORK), capture_output=True, text=True)
try:
    resumed = json.loads(rs.stdout)
except ValueError:
    resumed = {}
check('C real resume completes without calling the provider', resumed.get('status') == 'complete', (rs.stdout[:200], rs.stderr[-200:]))
aj = trace(recon, 'lost', '--json')
check('C after resume: complete/value, result sha256 = sha256(attested text), derive still marked reconciled', aj['status'] == 'complete' and aj['body']['outcome'] == 'value' and aj['body']['run']['result']['sha256'] == hashlib.sha256(TEXT.encode()).hexdigest() and [c for c in aj['body']['calls'] if c['address'] == LOST_ADDR][0]['reconciliation']['receipt_id'] == 'r2-attest-1', aj['status'])

# ------------------------------------------------------------------ (D) a concurrent writer; read-only
say('--- (D) concurrent writer, read-only')
busy = WORK / 'busy.sqlite'
shutil.copyfile(apps, busy)
holder = r'''
import sqlite3, sys, time
db = sqlite3.connect(sys.argv[1], isolation_level=None)
db.execute('BEGIN ' + sys.argv[2])
if sys.argv[2] == 'IMMEDIATE':
    db.execute("INSERT INTO g_runs VALUES ('uncommitted-r2', '{}', NULL)")
print('held', flush=True)
time.sleep(float(sys.argv[3]))
db.execute('ROLLBACK')
'''
for mode, expect in (('IMMEDIATE', 'read'), ('EXCLUSIVE', 'refuse')):
    proc = subprocess.Popen([PY, '-c', holder, str(busy), mode, '14'], stdout=subprocess.PIPE, text=True)
    proc.stdout.readline()
    t0 = time.monotonic()
    r = trace(busy, 'add-1', '--json')
    elapsed = time.monotonic() - t0
    proc.terminate()
    proc.wait()
    if expect == 'read':
        check(f'D writer holding a RESERVED lock (BEGIN IMMEDIATE + uncommitted insert): trace reads the committed state ({elapsed:.1f}s)', r['exit'] == 0 and r['status'] == 'complete' and not r['traceback'], (r['exit'], r['code'], r['message']))
        r2 = trace(busy, 'uncommitted-r2', '--json')
        check('D the uncommitted run is not visible to the trace', r2['code'] == 'E_RUN_MISSING', r2['code'])
    else:
        check(f'D writer holding an EXCLUSIVE lock: trace refuses with a diagnostic (no traceback) after the busy timeout ({elapsed:.1f}s)', r['exit'] == 1 and r['code'] == 'E_HOST_IO' and 'locked' in (r['message'] or '') and not r['traceback'], (r['exit'], r['code'], r['message']))
check('D busy copy byte-identical to the source store after both reads', sha(busy) == HASHES[apps], '')
check('D stores byte-identical after every trace', all(sha(p) == h for p, h in HASHES.items()), {str(p.name): sha(p) == h for p, h in HASHES.items()})
check('D store directory listing unchanged', sorted(os.listdir(stores)) == LISTING, sorted(os.listdir(stores)))
absent = WORK / 'absent.sqlite'
r = trace(absent, 'x', '--json')
check('D absent store -> E_HOST_IO, still absent', r['exit'] == 1 and r['code'] == 'E_HOST_IO' and not absent.exists(), r['code'])

results['markers'] = H
results['summary'] = {'checks': len(results['checks']), 'failed': [c['name'] for c in results['checks'] if not c['ok']]}
say(f"SUMMARY {results['summary']}")
(LANE / 'results' / f'{LABEL}.json').write_text(json.dumps(results, indent=1, ensure_ascii=False).replace(HOME, '~'))
(LANE / 'logs' / f'{LABEL}.log').write_text('\n'.join(log).replace(HOME, '~') + '\n')
