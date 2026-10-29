# SPDX-License-Identifier: Apache-2.0
"""VAL-F-TRACE revalidation probe, lane tooling_hardening_revalidation_r1 (validator: product read-only).

Builds its own stores (real `primordial run` CLI for the inventory app; the library runtime with the validator's own
offline adapter for the uncertain/receipt runs, as the shipped tests do), then exercises the real `primordial trace`
CLI in JSON and text form:
  (A) wrong-type JSON and SQL NULL in identity/key columns (earlier defects A and T1), plus a fresh family: BLOB
      storage class in TEXT-affinity columns (the only non-text value SQLite keeps in a TEXT column);
  (B) redaction: vendor API-key headers, cookies, bearer tokens, URL query/userinfo/fragment secrets, the T2 names
      (passphrase/jwt/assertion/otp) in several spellings, URL-shaped dict keys (collision, userinfo, embedded,
      unparseable), --show-receipts / --show-bodies scope;
  (C) a reconciled-not-resumed run through the real `reconcile --attest`, runtime-inspect agreement, a real resume;
  (D) read-only guarantees.
Usage: trace_probe.py <python> <label>
"""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

PY, LABEL = sys.argv[1], sys.argv[2]
HOME = os.path.expanduser('~')
REPO = Path(HOME) / 'Documents/primordial'
LANG = REPO / 'language'
LANE = LANG / 'validation/tooling_hardening_revalidation_r1'
APPS = LANG / 'apps'
FIX = APPS / 'fixtures'
WORK = Path('/private/tmp/tooling_hardening_revalidation_r1/trace') / LABEL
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


def cli(*args, timeout=180):
    p = subprocess.run([PY, '-m', 'primordial', *args], cwd=str(WORK), env=ENV, capture_output=True, text=True, timeout=timeout)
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
check('S perm-1 stopped on E_PERMISSION (identity row, NULL result)', r['exit'] == 1 and r['code'] == 'E_PERMISSION', r['code'])
r = cli('run', inv, *LOCK, '--inputs', inputs('warehouse', 'two', 'Read'), *ST, '--run-id', 'mistyped-1', *CAPS, '--json')
check('S mistyped-1 refused before the store opens (E_INPUT_TYPE)', r['exit'] == 1 and r['code'] == 'E_INPUT_TYPE', r['code'])

# Library-built store: the validator's own adapter. Markers are unique per key.
H = {}


def mark(tag):
    H[tag] = 'RV-' + tag + '-' + hashlib.sha256(tag.encode()).hexdigest()[:6]
    return H[tag]


RECEIPT = {
    'model': 'reval-fixture', 'request_id': 'req-0001', 'finish_reason': 'stop', 'Content-Type': 'application/json',
    'usage': {'tokens': 3, 'prompt_tokens': 1, 'tokens_used': 3},
    'idempotency_key': mark('IDEM-VISIBLE'),
    'headers': {
        'x-goog-api-key': mark('GOOG'), 'Ocp-Apim-Subscription-Key': mark('OCP'), 'anthropic-api-key': mark('ANTH'),
        'openai-api-key': mark('OAI'), 'X-Api-Key': mark('XAPI'), 'Authorization': 'Bearer ' + mark('BEARER'),
        'Cookie': 'sid=' + mark('COOKIE') + '; Path=/', 'Set-Cookie': 'sid=' + mark('SETCOOKIE'),
        'Proxy-Authorization': 'Basic ' + mark('PROXY'), 'X-Amz-Security-Token': mark('AMZ'), 'x-vault-token': mark('VAULT'),
        'X-Goog-Api-Key': mark('GOOGCAMEL'), 'api key': mark('SPACED'), 'token\t': mark('TABBED'), 'api.key': mark('DOTTED'),
        'sessionToken': mark('SESSTOK'), 'X-Hub-Signature-256': mark('HUBSIG'), 'client_secret': mark('CSECRET'),
    },
    # T2 names in several spellings
    'passphrase': mark('PASSPHRASE'), 'Passphrase': mark('PASSPHRASE2'), 'PASSPHRASE': mark('PASSPHRASE3'), 'x-passphrase': mark('XPASSPHRASE'),
    'jwt': mark('JWT'), 'JWT': mark('JWT2'), 'id_jwt': mark('IDJWT'), 'x-jwt-assertion': mark('XJWT'),
    'assertion': mark('ASSERTION'), 'client_assertion': mark('CASSERTION'), 'clientAssertion': mark('CAMELASSERTION'),
    'otp': mark('OTP'), 'otp_code': mark('OTPCODE'), 'OTP': mark('OTP2'),
    # URL values
    'url': 'https://p.invalid/v1?key=' + mark('URLQ'), 'note': 'retry https://t.invalid/x#' + mark('FRAG') + ' later',
    'mirror': 'https://user:' + mark('UINFO') + '@m.invalid/v1', 'urls': ['https://a.invalid/?t=' + mark('LIST1'), 'https://b.invalid/plain'],
    'plain_url': 'https://plain.invalid/v1/complete',
    # URL-shaped dict keys
    'https://k.invalid/?token=' + mark('URLKEY1'): 'under-url-key-1',
    'https://k.invalid/?sig=' + mark('URLKEY2'): 'under-url-key-2',
    'https://k.invalid/?$redacted': 'legit-literal-key',
    'https://u:' + mark('USERKEY') + '@h.invalid/p': 'under-userinfo-key',
    'see https://k.invalid/x?token=' + mark('EMBKEY') + ' now': 'under-embedded-url-key',
    'https://k.invalid/?token=' + mark('URLKEY3'): {'holder': mark('NESTEDVAL'), 'token': mark('NESTEDTOKEN')},
    'http://[::1?x=' + mark('BADURL'): 'under-unparseable-url-key',
    # outside the documented heuristic (observations, not verdicts)
    'probe': {'pass phrase': mark('PASS-PHRASE-SPACE'), 'passPhrase': mark('PASSPHRASE-CAMEL'), 'one_time_passcode': mark('OTPC'),
              'nonce': mark('NONCE'), 'dsn': 'Server=db;Password=' + mark('DSN'), 'WWW-Authenticate': 'Basic realm=' + mark('WWWAUTH')},
}
SECRET_TAGS = [t for t in H if t not in {'IDEM-VISIBLE', 'PASS-PHRASE-SPACE', 'PASSPHRASE-CAMEL', 'OTPC', 'NONCE', 'DSN', 'WWWAUTH', 'NESTEDVAL'}]
unc = stores / 'unc.sqlite'
builder = r'''
import json, sys
sys.path.insert(0, %r)
from primordial.general import check_source
from primordial.general_runtime import execute_general, runtime_intrinsics, Capabilities
from primordial.providers import OfflineProvider, ProviderResult
from primordial.frontend import Diagnostic
RECEIPT = json.loads(%r)
class Reval(OfflineProvider):
    identity = 'reval-adapter-v1'
    def derive(self, text, **kw):
        return ProviderResult(text.upper(), RECEIPT)
src = 'module main; task main(x: Text) -> Text effects [store.write,store.read,model.call] { let a=remember(x); let b=derive(a); return artifact_text(b); }'
program = check_source(src, intrinsics=runtime_intrinsics())
grants = Capabilities.unrestricted_names(['store.write', 'store.read', 'model.call'])
def lose(phase, address):
    if phase == 'after_response': raise RuntimeError('receipt lost')
try:
    execute_general(program, {'x': 'INPUT-TEXT-MARKER-lost-9c1e'}, %r, 'lost', grants, adapter=Reval(), fault=lose)
    print('NOT UNCERTAIN')
except Diagnostic as exc:
    print(exc.code)
print(execute_general(program, {'x': 'INPUT-TEXT-MARKER-vend-9c1e'}, %r, 'vend', grants, adapter=Reval())['status'])
''' % (str(LANG), json.dumps(RECEIPT), str(unc), str(unc))
b = subprocess.run([PY, '-c', builder], env=ENV, cwd=str(WORK), capture_output=True, text=True)
check('S library store: lost -> E_EFFECT_UNCERTAIN, vend -> complete', b.stdout.split() == ['E_EFFECT_UNCERTAIN', 'complete'], (b.stdout, b.stderr[-300:]))
HASHES = {p: sha(p) for p in (apps, unc)}
LISTING = sorted(os.listdir(stores))

# baseline statuses
for store, run, want in ((apps, 'add-1', 'complete'), (apps, 'reserve-1', 'paused'), (apps, 'perm-1', 'error'), (unc, 'lost', 'uncertain'), (unc, 'vend', 'complete')):
    r = trace(store, run, '--json')
    check(f'S baseline {run} -> {want}', r['exit'] == 0 and r['status'] == want, (r['status'], r['code']))
r = trace(apps, 'mistyped-1', '--json')
check('S mistyped-1 has no row -> E_RUN_MISSING', r['exit'] == 1 and r['code'] == 'E_RUN_MISSING', r['code'])


# ------------------------------------------------------------------ (A) tampered rows
def tamper(src, name, sql, params=()):
    copy = WORK / (name + '.sqlite')
    shutil.copyfile(src, copy)
    db = sqlite3.connect(str(copy))
    try:
        db.execute(sql, params)
        db.commit()
    except sqlite3.Error as exc:
        db.close()
        copy.unlink()
        return None, str(exc)
    db.close()
    return copy, None


def both_views(store, run, want_code, name, want_message=None):
    j = trace(store, run, '--json')
    t = trace(store, run)
    ok = (j['exit'] == 1 and j['code'] == want_code and not j['traceback'] and t['exit'] == 1 and t['code'] == want_code and not t['traceback']
          and (want_message is None or (want_message in (j['message'] or '') and want_message in t['stderr'])))
    check(name, ok, (j['code'], (j['message'] or '')[:120], 'text:', t['stderr'].strip()[:120]))
    return j, t


# A1: wrong-type JSON in identity columns (earlier defect A)
for value in ('"s"', '[]', '7', 'null', 'true', '3.5', '"{}"', '[{"inputs":{}}]', '', '{not json'):
    copy, err = tamper(apps, 'a1-runs-' + hashlib.sha1(value.encode()).hexdigest()[:6], "UPDATE g_runs SET identity=? WHERE id='add-1'", (value,))
    both_views(copy, 'add-1', 'E_JOURNAL', f'A1 g_runs.identity={value!r} -> E_JOURNAL both views', 'Malformed run identity')
    copy, err = tamper(unc, 'a1-intents-' + hashlib.sha1(value.encode()).hexdigest()[:6], "UPDATE g_intents SET identity=? WHERE run='lost'", (value,))
    both_views(copy, 'lost', 'E_JOURNAL', f'A1 g_intents.identity={value!r} -> E_JOURNAL both views', 'Malformed intent identity')

# A2: SQL NULL in nullable key columns (earlier defect T1 and its siblings)
first_event = "(SELECT MIN(rowid) FROM g_events WHERE run='add-1')"
vend_derive = "(SELECT address FROM g_events WHERE run='vend' AND op='derive')"
null_cases = [
    ('apps', 'add-1', "UPDATE g_events SET address=NULL WHERE rowid=" + first_event, 'general receipt: address is not text'),
    ('unc', 'lost', "UPDATE g_intents SET address=NULL WHERE run='lost'", 'intent: address is not text'),
    ('unc', 'vend', "UPDATE g_provider_receipts SET address=NULL WHERE run='vend'", 'provider receipt: address is not text'),
    ('unc', 'vend', "INSERT INTO g_reconciliations VALUES (NULL,'vend'," + vend_derive + ",'{}')", 'reconciliation: receipt_id is not text'),
    ('unc', 'vend', "INSERT INTO g_reconciliations VALUES ('rv-null-addr','vend',NULL,'{}')", 'reconciliation: address is not text'),
    ('unc', 'vend', "INSERT INTO g_outbox VALUES ('vend',NULL,NULL,'out text')", 'outbox entry: address is not text'),
    ('unc', 'vend', "INSERT INTO g_outbox VALUES ('vend','entry:main::main/main:1:0',NULL,'out text')", 'outbox entry: artifact is not text'),
]
for i, (which, run, sql, want) in enumerate(null_cases):
    copy, err = tamper(apps if which == 'apps' else unc, f'a2-null-{i}', sql)
    if copy is None:
        check(f'A2 NULL case {i} ({want}): refused by schema -> {err}', False, err)
        continue
    both_views(copy, run, 'E_JOURNAL', f'A2 SQL NULL: {want} -> E_JOURNAL both views', want)

# A3 (fresh family): BLOB storage class in TEXT-affinity columns survives where an integer would be coerced to text.
blob_cases = [
    ('apps', 'add-1', "UPDATE g_events SET address=X'00ff' WHERE rowid=" + first_event, 'g_events.address = BLOB'),
    ('apps', 'add-1', "UPDATE g_events SET op=X'6465726976' WHERE rowid=" + first_event, 'g_events.op = BLOB (NOT NULL column)'),
    ('apps', 'add-1', "UPDATE g_events SET input_hash=X'00' WHERE rowid=" + first_event, 'g_events.input_hash = BLOB (NOT NULL column)'),
    ('apps', 'add-1', "UPDATE g_events SET result=X'ff' WHERE rowid=" + first_event, 'g_events.result = BLOB invalid UTF-8'),
    ('apps', 'add-1', "UPDATE g_runs SET identity=X'ff' WHERE id='add-1'", 'g_runs.identity = BLOB invalid UTF-8'),
    ('apps', 'add-1', "UPDATE g_runs SET result=X'ff' WHERE id='add-1'", 'g_runs.result = BLOB invalid UTF-8'),
    ('unc', 'lost', "UPDATE g_intents SET address=X'00' WHERE run='lost'", 'g_intents.address = BLOB'),
    ('unc', 'vend', "UPDATE g_provider_receipts SET address=X'00' WHERE run='vend'", 'g_provider_receipts.address = BLOB'),
    ('unc', 'vend', "UPDATE g_provider_receipts SET body=X'ff' WHERE run='vend'", 'g_provider_receipts.body = BLOB invalid UTF-8'),
    ('unc', 'vend', "INSERT INTO g_reconciliations VALUES (X'00','vend'," + vend_derive + ",'{}')", 'g_reconciliations.receipt_id = BLOB'),
    ('unc', 'vend', "INSERT INTO g_outbox VALUES ('vend','entry:main::main/main:1:0','sha256:abc',X'00')", 'g_outbox.text = BLOB (NOT NULL column)'),
    ('unc', 'vend', "INSERT INTO g_outbox VALUES ('vend','entry:main::main/main:1:0',X'00','t')", 'g_outbox.artifact = BLOB'),
    ('unc', 'vend', "INSERT INTO g_children VALUES ('vend','c1',X'00','running')", 'g_children.source = BLOB (NOT NULL column)'),
    ('unc', 'vend', "INSERT INTO g_children VALUES ('vend','c2','sha256:abc',X'00')", 'g_children.state = BLOB (NOT NULL column)'),
    ('unc', 'vend', "INSERT INTO g_children VALUES ('vend',X'00','sha256:abc','running')", 'g_children.id = BLOB'),
    ('unc', 'vend', "INSERT INTO g_children VALUES ('vend',NULL,'sha256:abc','running')", 'g_children.id = NULL'),
]
blob_findings = []
for i, (which, run, sql, what) in enumerate(blob_cases):
    copy, err = tamper(apps if which == 'apps' else unc, f'a3-blob-{i}', sql)
    if copy is None:
        observe(f'A3 {what}: refused by schema', err)
        continue
    j = trace(copy, run, '--json')
    t = trace(copy, run)
    clean = (not j['traceback']) and (not t['traceback']) and (j['exit'] == 0 or j['code'] is not None) and (t['exit'] == 0 or t['code'] is not None)
    if not clean:
        blob_findings.append({'what': what, 'json': (j['exit'], j['code'], j['stderr'].strip().splitlines()[-1][:160] if j['stderr'].strip() else ''),
                              'text': (t['exit'], t['code'], t['stderr'].strip().splitlines()[-1][:160] if t['stderr'].strip() else '')})
    check(f'A3 {what}: no traceback in either view (E_JOURNAL or traced)', clean,
          (j['exit'], j['code'] or j['status'], (j['stderr'].strip().splitlines() or [''])[-1][:100], '| text:', t['exit'], t['code'] or 'ok', (t['stderr'].strip().splitlines() or [''])[-1][:100]))
results['observations']['A3_blob_tracebacks'] = blob_findings

# A4: odd-but-typed identity dicts still trace; HEAD module comparison is not repeated here (earlier report did it).
for value, what in (('{"inputs":"str"}', 'inputs a string'), ('{"inputs":[1]}', 'inputs a list'), ('{}', 'empty dict'), ('{"closure_hash":5,"inputs":{}}', 'closure_hash int')):
    copy, err = tamper(apps, 'a4-' + hashlib.sha1(value.encode()).hexdigest()[:6], "UPDATE g_runs SET identity=? WHERE id='add-1'", (value,))
    j = trace(copy, 'add-1', '--json')
    t = trace(copy, 'add-1')
    check(f'A4 identity {what}: traces in both views, no traceback', j['exit'] == 0 and t['exit'] == 0 and not j['traceback'] and not t['traceback'], (j['exit'], t['exit'], t['stderr'][-100:]))

# ------------------------------------------------------------------ (B) redaction
dj = trace(unc, 'vend', '--json')
dt = trace(unc, 'vend')
check('B default JSON and text views exit 0', dj['exit'] == 0 and dt['exit'] == 0, (dj['exit'], dt['exit'], dt['stderr'][-100:]))
leak_j = [t for t in SECRET_TAGS if H[t] in dj['stdout']]
leak_t = [t for t in SECRET_TAGS if H[t] in dt['stdout']]
check(f'B default JSON: none of {len(SECRET_TAGS)} secret markers present', not leak_j, leak_j)
check(f'B default text: none of {len(SECRET_TAGS)} secret markers present', not leak_t, leak_t)
check('B default views: input text marker hidden', 'INPUT-TEXT-MARKER' not in dj['stdout'] and 'INPUT-TEXT-MARKER' not in dt['stdout'], '')
body = dj['body']['provider_receipts'][0]['body']
fields = dj['body']['provider_receipts'][0]['redacted_fields']
check('B idempotency_key visible by documented exception', body.get('idempotency_key') == H['IDEM-VISIBLE'], body.get('idempotency_key'))
check('B innocent keys verbatim (model, request_id, finish_reason, Content-Type, usage incl. tokens_used)',
      body.get('model') == 'reval-fixture' and body.get('request_id') == 'req-0001' and body.get('Content-Type') == 'application/json' and body.get('usage') == {'tokens': 3, 'prompt_tokens': 1, 'tokens_used': 3}, (body.get('usage'), body.get('model')))
check('B all 18 header keys are {"$redacted": key}', all(body['headers'].get(k) == {'$redacted': k} for k in RECEIPT['headers']), [k for k in RECEIPT['headers'] if body['headers'].get(k) != {'$redacted': k}])
for k in ('passphrase', 'Passphrase', 'PASSPHRASE', 'x-passphrase', 'jwt', 'JWT', 'id_jwt', 'x-jwt-assertion', 'assertion', 'client_assertion', 'clientAssertion', 'otp', 'otp_code', 'OTP'):
    check(f'B T2 key {k!r} redacted', body.get(k) == {'$redacted': k}, body.get(k))
check('B url query stripped', body.get('url') == 'https://p.invalid/v1?$redacted', body.get('url'))
check('B fragment inside free text stripped', body.get('note') == 'retry https://t.invalid/x?$redacted later', body.get('note'))
check('B userinfo stripped', body.get('mirror') == 'https://$redacted@m.invalid/v1', body.get('mirror'))
check('B list element stripped, plain kept', body.get('urls') == ['https://a.invalid/?$redacted', 'https://b.invalid/plain'] and body.get('plain_url') == 'https://plain.invalid/v1/complete', body.get('urls'))
# URL-shaped keys
url_keys = sorted(k for k in body if k.startswith(('https://', 'http://', 'see https://', '$redacted')))
observe('B URL-shaped keys as printed', url_keys)
check('B URL-shaped key with query stripped to ...?$redacted (no marker)', 'https://k.invalid/?$redacted' in body and not any(H[t] in k for k in body for t in ('URLKEY1', 'URLKEY2', 'URLKEY3', 'USERKEY', 'EMBKEY', 'BADURL')), url_keys)
collided = [k for k in body if k.startswith('https://k.invalid/?$redacted')]
check('B three query-bearing keys plus the literal "...?$redacted" key stay four distinct keys', len(collided) == 4 and len(set(collided)) == 4, collided)
vals = {k: body[k] for k in collided}
check('B the four values under the collided keys are all present', sorted(str(v) for v in vals.values()) == sorted(['under-url-key-1', 'under-url-key-2', 'legit-literal-key', str({'holder': H['NESTEDVAL'], 'token': {'$redacted': 'token'}})]), vals)
check('B nested value under a URL key: token redacted, holder visible (documented heuristic)', any(isinstance(v, dict) and v.get('token') == {'$redacted': 'token'} and v.get('holder') == H['NESTEDVAL'] for v in vals.values()), vals)
check('B userinfo-bearing key stripped', 'https://$redacted@h.invalid/p' in body and body['https://$redacted@h.invalid/p'] == 'under-userinfo-key', [k for k in body if 'h.invalid' in k])
check('B URL embedded in a key text stripped', 'see https://k.invalid/x?$redacted now' in body, [k for k in body if k.startswith('see ')])
check('B unparseable URL key becomes $redacted', '$redacted' in body and body['$redacted'] == 'under-unparseable-url-key', [k for k in body if '[::1' in k or k == '$redacted'])
check('B redacted_fields names the stripped key forms (":key") and no raw marker', any(f.endswith(':key') for f in fields) and not any(H[t] in f for f in fields for t in SECRET_TAGS), [f for f in fields if f.endswith(':key')])
probe_visible = [t for t in ('PASS-PHRASE-SPACE', 'PASSPHRASE-CAMEL', 'OTPC', 'NONCE', 'DSN', 'WWWAUTH') if H[t] in dj['stdout']]
observe('B probe keys outside the documented heuristic still visible by default', probe_visible)
# --show-receipts: exactly the stored row; no bodies
db = sqlite3.connect(str(unc))
stored = json.loads(db.execute("SELECT body FROM g_provider_receipts WHERE run='vend'").fetchone()[0])
db.close()
sr = trace(unc, 'vend', '--json', '--show-receipts')
full = sr['body']['provider_receipts'][0]
check('B --show-receipts body equals the stored row and my RECEIPT dict', full['body'] == stored == RECEIPT, [k for k in RECEIPT if full['body'].get(k) != RECEIPT[k]][:5])
check('B --show-receipts: every secret marker present, redacted_fields absent, sha256 equal to default view', all(H[t] in sr['stdout'] for t in SECRET_TAGS) and 'redacted_fields' not in full and full['sha256'] == dj['body']['provider_receipts'][0]['sha256'], '')
check('B --show-receipts does not reveal the input text', 'INPUT-TEXT-MARKER' not in sr['stdout'], '')
srt = trace(unc, 'vend', '--show-receipts')
check('B --show-receipts text view shows the markers', srt['exit'] == 0 and all(H[t] in srt['stdout'] for t in SECRET_TAGS), [t for t in SECRET_TAGS if H[t] not in srt['stdout']][:5])
sb = trace(unc, 'vend', '--json', '--show-bodies')
check('B --show-bodies reveals the input text and no receipt marker', 'INPUT-TEXT-MARKER-vend-9c1e' in sb['stdout'] and not any(H[t] in sb['stdout'] for t in SECRET_TAGS), '')
# the lost intent
lj = trace(unc, 'lost', '--json')
unc_call = [c for c in lj['body']['calls'] if c['state'] == 'UNCERTAIN'][0]
check('B lost intent default view: adapter + idempotency_key only, input text hidden', set(unc_call['intent']) <= {'adapter', 'idempotency_key', 'kind'} and unc_call['intent'].get('adapter') == 'reval-adapter-v1' and 'INPUT-TEXT-MARKER' not in lj['stdout'], unc_call['intent'])

# ------------------------------------------------------------------ (C) reconciled, not resumed
recon = WORK / 'recon.sqlite'
shutil.copyfile(unc, recon)
db = sqlite3.connect(str(recon))
address, identity = db.execute("SELECT address, identity FROM g_intents WHERE run='lost'").fetchone()
db.close()
TEXT = 'RECON-TEXT-MARKER-4d2a the observed output'
receipt = {'receipt_id': 'reval-attest-1', 'intent': json.loads(identity), 'text': TEXT,
           'evidence': {'kind': 'operator-observation', 'authority': 'reval-operator https://ops.invalid/?ticket=RV-OPSQ-TICKET', 'statement': 'console observation',
                        'observed_output_sha256': hashlib.sha256(TEXT.encode()).hexdigest()}}
rp = WORK / 'receipt.json'
rp.write_text(json.dumps(receipt))
a = cli('reconcile', '--store', str(recon), '--run-id', 'lost', '--address', address, '--receipt', str(rp), '--attest', '--json')
check('C reconcile --attest -> attested, provider_verified false', a['exit'] == 0 and a['status'] == 'attested' and a['body'].get('provider_verified') is False and a['body'].get('authority_kind') == 'operator-attestation', (a['status'], a['code']))
cj = trace(recon, 'lost', '--json')
ct = trace(recon, 'lost')
tb = cj['body']
check('C trace status reconciled, outcome null, reason names operator-attestation / provider_verified false / awaits resume',
      tb['status'] == 'reconciled' and tb['outcome'] is None and all(x in tb['status_reason'] for x in ('operator-attestation', 'provider_verified false', 'awaits resume')), (tb['status'], tb['status_reason'][:160]))
derive = [c for c in tb['calls'] if c['address'] == address]
check('C the adjudicated call is complete/derive and carries reconciliation{receipt_id, authority_kind, provider_verified}',
      len(derive) == 1 and derive[0]['state'] == 'complete' and derive[0]['op'] == 'derive' and derive[0].get('reconciliation') == {'receipt_id': 'reval-attest-1', 'authority_kind': 'operator-attestation', 'provider_verified': False}, derive)
check('C no other call carries a reconciliation; uncertain empty', all('reconciliation' not in c for c in tb['calls'] if c['address'] != address) and tb['uncertain'] == [], '')
rec = tb['reconciliations'][0]
check('C reconciliations[0]: receipt_id, address, authority_kind, provider_verified false, text summary with sha256 (text absent)',
      rec['receipt_id'] == 'reval-attest-1' and rec['address'] == address and rec['authority_kind'] == 'operator-attestation' and rec['provider_verified'] is False
      and rec['text']['sha256'] == hashlib.sha256(TEXT.encode()).hexdigest() and 'RECON-TEXT-MARKER' not in cj['stdout'], rec)
observe('C O1 (earlier info): operator authority string with a URL query as printed', rec.get('authority'))
check('C text view: status: reconciled, reconciled=<id> on the call line, text hidden', 'status: reconciled' in ct['stdout'] and 'reconciled=reval-attest-1' in ct['stdout'] and 'RECON-TEXT-MARKER' not in ct['stdout'], ct['stdout'][:200])
sbj = trace(recon, 'lost', '--json', '--show-bodies')
check('C --show-bodies reveals the attested text', 'RECON-TEXT-MARKER-4d2a' in sbj['stdout'], '')
ri = cli('runtime-inspect', '--store', str(recon), '--run-id', 'lost', '--json')
check('C runtime-inspect agrees: address under provider_uncertain, not uncertain', ri['exit'] == 0 and address in json.dumps(ri['body'].get('provider_uncertain', [])) and address not in json.dumps(ri['body'].get('uncertain', [])), (ri['exit'], ri['code'], list((ri['body'] or {}).keys())))
# variants on tampered copies
copy, _ = tamper(recon, 'c-remember', "INSERT INTO g_events VALUES ('lost','entry:main::main/main:999:0','remember','h','\"x\"')")
check('C variant: an extra non-checkpoint event after the reconciled call -> error', trace(copy, 'lost', '--json')['status'] == 'error', '')
copy, _ = tamper(recon, 'c-checkpoint', "INSERT INTO g_events VALUES ('lost','entry:main::main/main:999:0','checkpoint','h','null')")
vj = trace(copy, 'lost', '--json')
check('C variant: an extra checkpoint event -> paused, derive still carries its reconciliation', vj['status'] == 'paused' and [c for c in vj['body']['calls'] if c['address'] == address][0].get('reconciliation', {}).get('receipt_id') == 'reval-attest-1', vj['status'])
copy, _ = tamper(recon, 'c-deleted', "DELETE FROM g_events WHERE run='lost' AND address=?", (address,))
vj = trace(copy, 'lost', '--json')
check('C variant: derive event deleted -> uncertain again, reconciliation still listed', vj['status'] == 'uncertain' and vj['body']['reconciliations'][0]['receipt_id'] == 'reval-attest-1', vj['status'])
# real resume via the library with an adapter that must not be called
resume = r'''
import sys, json
sys.path.insert(0, %r)
from primordial.general import check_source
from primordial.general_runtime import execute_general, runtime_intrinsics, Capabilities
from primordial.providers import OfflineProvider
class Never(OfflineProvider):
    identity = 'reval-adapter-v1'
    def derive(self, text, **kw):
        raise AssertionError('provider called on resume')
src = 'module main; task main(x: Text) -> Text effects [store.write,store.read,model.call] { let a=remember(x); let b=derive(a); return artifact_text(b); }'
program = check_source(src, intrinsics=runtime_intrinsics())
grants = Capabilities.unrestricted_names(['store.write', 'store.read', 'model.call'])
print(json.dumps(execute_general(program, {'x': 'INPUT-TEXT-MARKER-lost-9c1e'}, %r, 'lost', grants, adapter=Never())))
''' % (str(LANG), str(recon))
rs = subprocess.run([PY, '-c', resume], env=ENV, cwd=str(WORK), capture_output=True, text=True)
try:
    resumed = json.loads(rs.stdout)
except ValueError:
    resumed = {}
check('C real resume completes without calling the provider', resumed.get('status') == 'complete', (rs.stdout[:200], rs.stderr[-200:]))
aj = trace(recon, 'lost', '--json')
at = trace(recon, 'lost')
check('C after resume: complete/value, result sha256 = sha256(attested text), derive still marked reconciled', aj['status'] == 'complete' and aj['body']['outcome'] == 'value'
      and aj['body']['run']['result']['sha256'] == hashlib.sha256(TEXT.encode()).hexdigest() and [c for c in aj['body']['calls'] if c['address'] == address][0]['reconciliation']['receipt_id'] == 'reval-attest-1', aj['status'])
check('C after resume text view: status: complete and reconciled= marker kept', 'status: complete' in at['stdout'] and 'reconciled=reval-attest-1' in at['stdout'], '')
# CLI resume path (default offline adapter) on a fresh reconciled copy: identity binds the adapter, so a different adapter must be refused, never re-run
recon2 = WORK / 'recon2.sqlite'
shutil.copyfile(unc, recon2)
a2 = cli('reconcile', '--store', str(recon2), '--run-id', 'lost', '--address', address, '--receipt', str(rp), '--attest', '--json')
prog = WORK / 'derive.prm'
prog.write_text('module main; task main(x: Text) -> Text effects [store.write,store.read,model.call] { let a=remember(x); let b=derive(a); return artifact_text(b); }')
plock = WORK / 'derive.lock'
cli('lock', str(prog), '--root', str(WORK), '--output', str(plock), '--json')
cr = cli('run', str(prog), '--lock', str(plock), '--inputs', json.dumps({'x': 'INPUT-TEXT-MARKER-lost-9c1e'}), '--store', str(recon2), '--run-id', 'lost', '--allow', 'store.write,store.read,model.call', '--json')
observe('C CLI resume of the library-built reconciled run with the stub adapter (identity holds adapter reval-adapter-v1)', (cr['exit'], cr['status'], cr['code'], (cr['message'] or '')[:120]))
check('C CLI resume with a different adapter identity does not silently complete under a new identity', cr['status'] != 'complete' or trace(recon2, 'lost', '--json')['body']['run']['identity'].get('adapter') == 'reval-adapter-v1', (cr['status'], cr['code']))

# ------------------------------------------------------------------ (D) read-only
check('D stores byte-identical after every trace', all(sha(p) == h for p, h in HASHES.items()), {str(p): sha(p) == h for p, h in HASHES.items()})
check('D store directory listing unchanged', sorted(os.listdir(stores)) == LISTING, sorted(os.listdir(stores)))
absent = WORK / 'absent.sqlite'
r = trace(absent, 'x', '--json')
check('D absent store -> E_HOST_IO, still absent', r['exit'] == 1 and r['code'] == 'E_HOST_IO' and not absent.exists(), r['code'])

results['markers'] = H
results['summary'] = {'checks': len(results['checks']), 'failed': [c['name'] for c in results['checks'] if not c['ok']]}
say(f"SUMMARY {results['summary']}")
(LANE / 'results' / f'{LABEL}.json').write_text(json.dumps(results, indent=1, ensure_ascii=False).replace(HOME, '~'))
(LANE / 'logs' / f'{LABEL}.log').write_text('\n'.join(log).replace(HOME, '~') + '\n')
