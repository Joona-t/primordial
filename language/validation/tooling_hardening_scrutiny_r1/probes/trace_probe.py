"""Independent VAL-F-TRACE probe for lane tooling_hardening_scrutiny_r1 (validator: product read-only).

Builds its own stores (real `primordial run` CLI for the inventory app; the library runtime with the validator's own
offline adapter for the uncertain/receipt runs, as the shipped tests do) and then exercises the real `primordial trace`
CLI in JSON and text form: wrong-type JSON in identity columns and other tampered rows, a reconciled-not-resumed run
(real `reconcile --attest`), vendor API-key headers, cookies, bearer tokens, URL query/userinfo secrets and a battery
of other credential spellings, `--show-receipts`/`--show-bodies` scope, read-only guarantees.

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
LANE = LANG / 'validation/tooling_hardening_scrutiny_r1'
APPS = LANG / 'apps'
FIX = APPS / 'fixtures'
WORK = Path('/private/tmp/tooling_hardening_scrutiny_r1/trace') / LABEL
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


def cli(*args, timeout=180):
    p = subprocess.run([PY, '-m', 'primordial', *args], cwd=str(WORK), env=ENV, capture_output=True, text=True, timeout=timeout)
    try:
        body = json.loads(p.stdout)
    except ValueError:
        body = None
    return {'exit': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr, 'body': body,
            'code': (body or {}).get('diagnostic', {}).get('code') if isinstance(body, dict) else None,
            'message': (body or {}).get('diagnostic', {}).get('message') if isinstance(body, dict) else None,
            'status': (body or {}).get('status') if isinstance(body, dict) else None, 'traceback': 'Traceback' in p.stderr}


def trace(store, run, *extra):
    return cli('trace', '--store', str(store), '--run-id', run, *extra, '--json')


def trace_text(store, run, *extra):
    return cli('trace', '--store', str(store), '--run-id', run, *extra)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sql(store, statement, *args):
    db = sqlite3.connect(str(store))
    try:
        cur = db.execute(statement, args)
        rows = cur.fetchall()
        db.commit()
        return rows
    finally:
        db.close()


def tampered_copy(src, name, statement, *args):
    dst = WORK / 'tamper' / (name + '.sqlite')
    dst.parent.mkdir(exist_ok=True)
    shutil.copyfile(src, dst)
    sql(dst, statement, *args)
    return dst


# ------------------------------------------------------------------ stores
stores = WORK / 'stores'
stores.mkdir()
apps = stores / 'apps.sqlite'
lock = stores / 'inventory.lock'
r = cli('lock', str(APPS / 'inventory.prm'), '--root', str(APPS), '--output', str(lock), '--json')
check('build: lock inventory.prm', r['exit'] == 0, r['code'])
caps = ['--capabilities', str(FIX / 'capabilities.json')]
LOCK = ['--lock', str(lock)]
for _ in range(2):
    r = cli('run', str(APPS / 'inventory.prm'), *LOCK, '--input-file', str(FIX / 'inventory-add.json'), '--store', str(apps), '--run-id', 'add-1', *caps, '--json')
check('build: add-1 paused then complete', r['exit'] == 0 and r['status'] == 'complete', (r['status'], r['code']))
r = cli('run', str(APPS / 'inventory.prm'), *LOCK, '--input-file', str(FIX / 'inventory-reserve.json'), '--store', str(apps), '--run-id', 'reserve-1', *caps, '--json')
check('build: reserve-1 paused', r['exit'] == 0 and r['status'] == 'paused', (r['status'], r['code']))
r = cli('run', str(APPS / 'inventory.prm'), *LOCK, '--inputs', json.dumps({'key': 'warehouse', 'expected': 2, 'request': {'$type': 'inventory::Request', 'tag': 'Reserve', 'values': [100]}}), '--store', str(apps), '--run-id', 'err-1', *caps, '--json')
check('build: err-1 complete with Err', r['exit'] == 0 and r['status'] == 'complete', (r['status'], r['code'], r['stdout'][:200]))
r = cli('run', str(APPS / 'inventory.prm'), *LOCK, '--inputs', json.dumps({'key': 'warehouse', 'expected': 'two', 'request': {'$type': 'inventory::Request', 'tag': 'Read', 'values': []}}), '--store', str(apps), '--run-id', 'bad-1', *caps, '--json')
check('build: bad-1 rejected before any call', r['exit'] == 1 and r['code'] == 'E_INPUT_TYPE', r['code'])

# uncertain store through the library runtime with the validator's own adapter (no provider, no network)
SECRETS = {
    'x-goog-api-key': 'SCR-GOOG-01', 'Ocp-Apim-Subscription-Key': 'SCR-OCP-02', 'anthropic-api-key': 'SCR-ANTH-03', 'openai-api-key': 'SCR-OAI-04',
    'x-api-key': 'SCR-XAPI-05', 'Authorization': 'Bearer SCR-BEARER-06', 'Cookie': 'sid=SCR-COOKIE-07', 'Set-Cookie': 'sid=SCR-SETCOOKIE-08; Path=/',
    'Proxy-Authorization': 'Basic SCR-PROXY-09', 'X-Amz-Security-Token': 'SCR-AMZ-10', 'X-Goog-Api-Key': 'SCR-GOOGCAMEL-11', 'OCP-APIM-SUBSCRIPTION-KEY': 'SCR-OCPUPPER-12',
    'Api-Key': 'SCR-APIKEY-13', 'apikey': 'SCR-APIKEYLOWER-14', 'APIKEY': 'SCR-APIKEYUPPER-15', 'X-Vault-Token': 'SCR-VAULT-16', 'X-Shopify-Access-Token': 'SCR-SHOPIFY-17',
    'X-Hub-Signature-256': 'sha256=SCR-HUBSIG-18', 'X-Amz-Signature': 'SCR-AMZSIG-19', 'X-Amz-Credential': 'SCR-AMZCRED-20', 'DD-API-KEY': 'SCR-DD-21',
    'X-RapidAPI-Key': 'SCR-RAPID-22', 'X-Algolia-API-Key': 'SCR-ALGOLIA-23', 'CF-Access-Client-Secret': 'SCR-CF-24', 'PRIVATE-TOKEN': 'SCR-GITLAB-25',
    'x-functions-key': 'SCR-AZFUNC-26', 'SharedAccessSignature': 'SCR-SAS-27', 'AccountKey': 'SCR-ACCKEY-28', 'x-csrf-token': 'SCR-CSRF-29',
    'license_key': 'SCR-LIC-30', 'client_secret': 'SCR-CLISEC-31', 'refresh_token': 'SCR-REFRESH-32', 'sessionToken': 'SCR-SESSTOK-33',
    'signature': 'SCR-SIG-34', 'pin': 'SCR-PIN-35', 'x_goog_api_key': 'SCR-GOOGUNDER-36', ' api key ': 'SCR-SPACES-37', 'token\t': 'SCR-TAB-38',
    'api.key': 'SCR-DOT-39', 'X-Auth-Email': 'SCR-AUTHEMAIL-40', 'Authentication': 'SCR-AUTHN-41', 'credentials': 'SCR-CREDS-42',
}
PROBE_KEYS = {  # realistic carriers whose names hold none of the listed words: observations, not pass/fail
    'passphrase': 'SCR-PASSPHRASE-P1', 'jwt': 'SCR-JWT-P2', 'assertion': 'SCR-ASSERTION-P3', 'otp': 'SCR-OTP-P4', 'nonce': 'SCR-NONCE-P5',
    'WWW-Authenticate': 'Basic realm=SCR-WWWAUTH-P6', 'dsn': 'Server=h;Password=SCR-DSN-P7;', 'connection_string': 'AccountKey=SCR-CONNSTR-P8',
    'x-ms-blob-content-md5': 'SCR-MD5-P9', 'Stripe-Account': 'SCR-STRIPEACCT-P10', 'cert': 'SCR-CERT-P11', 'ssh': 'SCR-SSH-P12',
    'https://k.invalid/?token=SCR-URLKEY-P13': 'value-under-url-key',
}
URLS = {
    'u_query': 'https://p.invalid/v1?api_key=SCR-URLQ-U1&x=1', 'u_sig': 'https://b.invalid/blob?sig=SCR-URLSIG-U2',
    'u_userinfo': 'https://user:SCR-USERINFO-U3@m.invalid/v1', 'u_fragment': 'https://f.invalid/p#access_token=SCR-FRAG-U4',
    'u_text': 'retry at https://t.invalid/x?token=SCR-INTEXT-U5 (see docs)', 'u_list': ['https://l.invalid/?k=SCR-URLLIST-U6', 'plain'],
    'u_nested': {'inner': {'deep': 'https://n.invalid/?k=SCR-NESTED-U7'}}, 'u_pct': 'https://e.invalid/?k=SCR%2DPCT%2DU8', 'u_upper_scheme': 'HTTPS://H.INVALID/P?k=SCR-UPPER-U9',
    'u_plain': 'https://plain.invalid/v1/complete', 'u_two': 'first https://a.invalid/?a=SCR-TWO-A-U10 then https://b.invalid/?b=SCR-TWO-B-U11',
    'u_noscheme_userinfo': 'user:SCR-NOSCHEME-U12@h.invalid/p', 'u_postgres': 'postgres://u:SCR-PG-U13@db.invalid/x', 'u_redis': 'redis://:SCR-REDIS-U14@r.invalid:6379/0',
}
INNOCENT = {'Content-Type': 'application/json', 'model': 'fixture-model', 'request_id': 'req-INNOCENT-1', 'finish_reason': 'stop', 'latency_ms': 12,
            'idempotency_key': 'IDEMPOTENCY-VISIBLE-9', 'usage': {'tokens': 7, 'prompt_tokens': 3, 'total_tokens': 10}, 'max_output': 65536}
RECEIPT = {'fixture': True, 'headers': dict(SECRETS), 'probe': dict(PROBE_KEYS), 'urls': dict(URLS), **INNOCENT}
INPUT_MARKER = 'INPUT-TEXT-MARKER-7f3a'
builder = r'''
import json, sys
sys.path.insert(0, %r)
from primordial.general import check_source
from primordial.general_runtime import execute_general, runtime_intrinsics, Capabilities
from primordial.providers import OfflineProvider, ProviderResult
from primordial.frontend import Diagnostic
RECEIPT = json.loads(%r)
class Scrutiny(OfflineProvider):
    identity = 'scrutiny2-adapter-v1'
    def derive(self, text, **kw):
        return ProviderResult('DERIVED<' + text + '>', RECEIPT)
src = 'module main; task main(x: Text) -> Text effects [store.write,store.read,model.call] { let a=remember(x); let b=derive(a); return artifact_text(b); }'
program = check_source(src, intrinsics=runtime_intrinsics())
grants = Capabilities.unrestricted_names(['store.write', 'store.read', 'model.call'])
store = %r
def lose(phase, address):
    if phase == 'after_response': raise RuntimeError('scrutiny: receipt lost after response')
try:
    execute_general(program, {'x': %r}, store, 'lost', grants, adapter=Scrutiny(), fault=lose); print('NO-UNCERTAIN')
except Diagnostic as exc: print('lost:', exc.code)
print('vend:', execute_general(program, {'x': 'vend ' + %r}, store, 'vend', grants, adapter=Scrutiny())['status'])
print('plain:', execute_general(program, {'x': 'plain input'}, store, 'plain', grants, adapter=OfflineProvider())['status'])
'''
unc = stores / 'uncertain.sqlite'
p = subprocess.run([PY, '-c', builder % (str(LANG), json.dumps(RECEIPT), str(unc), 'lost ' + INPUT_MARKER, INPUT_MARKER)], capture_output=True, text=True, env=ENV, timeout=120)
check('build: uncertain store (lost uncertain, vend complete, plain complete)', 'lost: E_EFFECT_UNCERTAIN' in p.stdout and 'vend: complete' in p.stdout and 'plain: complete' in p.stdout, (p.stdout.strip(), p.stderr[-300:]))
hashes = {str(s): sha(s) for s in (apps, unc)}
listing = sorted(os.listdir(stores))

# ------------------------------------------------------------------ (1) baseline statuses
for run, want_status, want_outcome in (('add-1', 'complete', 'ok'), ('reserve-1', 'paused', None), ('err-1', 'complete', 'error'), ('bad-1', 'error', None)):
    t = trace(apps, run)
    check(f'1 status {run} = {want_status}/{want_outcome}', t['exit'] == 0 and t['body']['status'] == want_status and t['body']['outcome'] == want_outcome, (t['body'] or {}).get('status'))
t = trace(unc, 'lost')
check('1 lost is uncertain with one UNCERTAIN derive and the adapter named', t['exit'] == 0 and t['body']['status'] == 'uncertain' and len(t['body']['uncertain']) == 1 and t['body']['calls'][-1]['intent'].get('adapter') == 'scrutiny2-adapter-v1', (t['body'] or {}).get('status'))

# ------------------------------------------------------------------ (2) wrong-type JSON in identity columns and other tampered rows
import re
MARK = re.compile(r'SCR-[A-Z]+-\d+')
ident_values = {'string': '"s"', 'list': '[]', 'int': '7', 'null': 'null', 'true': 'true', 'float': '3.5', 'json-string-braces': '"{}"', 'nested-list': '[{"inputs":{}}]', 'empty': '', 'garbage': '{not json', 'sqlnull': None}
for label, value in ident_values.items():
    for table, run, store_src, update in (('g_runs', 'add-1', apps, "UPDATE g_runs SET identity=? WHERE id='add-1'"), ('g_intents', 'lost', unc, "UPDATE g_intents SET identity=? WHERE run='lost'")):
        try:
            copy = tampered_copy(store_src, f'{table}-{label}', update, value)
        except sqlite3.IntegrityError as exc:
            check(f'2 {table}.identity={label}: schema refuses the tamper itself ({exc})', True, 'NOT NULL constraint')
            continue
        for mode in ('json', 'text'):
            t = trace(copy, run) if mode == 'json' else trace_text(copy, run)
            if mode == 'json':
                ok = t['exit'] == 1 and t['code'] == 'E_JOURNAL' and not t['traceback'] and 'Malformed' in (t['message'] or '')
                check(f'2 {table}.identity={label} ({mode}): E_JOURNAL, no traceback', ok, (t['exit'], t['code'], (t['message'] or '')[:80], t['stderr'][-100:]))
            else:
                ok = t['exit'] == 1 and t['stderr'].startswith('E_JOURNAL') and not t['traceback']
                check(f'2 {table}.identity={label} ({mode}): E_JOURNAL on stderr, no traceback', ok, (t['exit'], t['stderr'][:120]))
# dict identities of odd shape: must not crash
for label, value in {'inputs-string': '{"inputs":"x"}', 'closure-int': '{"closure_hash":5,"inputs":{}}', 'inputs-list': '{"inputs":[1,2]}', 'everything-null': '{"semantics":null,"closure_hash":null,"entry":null,"adapter":null,"inputs":null}'}.items():
    copy = tampered_copy(apps, 'g_runs-' + label, "UPDATE g_runs SET identity=? WHERE id='add-1'", value)
    t = trace(copy, 'add-1', '--source', str(APPS / 'inventory.prm'), '--root', str(APPS))
    tt = trace_text(copy, 'add-1')
    check(f'2 g_runs.identity dict {label}: traced without traceback (json+text, with --source)', t['exit'] == 0 and not t['traceback'] and tt['exit'] == 0 and not tt['traceback'], (t['exit'], t['code'], t['stderr'][-100:], tt['stderr'][-100:]))
for label, value in {'endpoint-url-string': '{"kind":"foreign","endpoint":"https://u:p@h.invalid/?token=SCR-INTENT-URL"}', 'endpoint-list': '{"kind":"foreign","endpoint":["https://h.invalid/?token=SCR-INTENT-LIST"]}',
                     'operation-int': '{"kind":"foreign","operation":5,"endpoint":{"name":"n","transport":"python","argv":["SCR-INTENT-ARGV"]}}', 'source-int': '{"source":7,"input_hash":[1]}', 'empty-dict': '{}'}.items():
    copy = tampered_copy(unc, 'g_intents-' + label, "UPDATE g_intents SET identity=? WHERE run='lost'", value)
    t = trace(copy, 'lost')
    tt = trace_text(copy, 'lost')
    leaked = [m for m in ('SCR-INTENT-URL', 'SCR-INTENT-LIST', 'SCR-INTENT-ARGV', 'u:p@') if m in t['stdout'] or m in tt['stdout']]
    check(f'2 g_intents.identity dict {label}: traced without traceback and without leaking intent secrets', t['exit'] == 0 and not t['traceback'] and tt['exit'] == 0 and not tt['traceback'] and not leaked, (t['exit'], t['code'], leaked, t['stderr'][-100:], tt['stderr'][-100:]))
# other columns of the same journal
others = {
    'g_runs.result=[]': (apps, 'add-1', "UPDATE g_runs SET result='[]' WHERE id='add-1'"),
    'g_runs.result="str"': (apps, 'add-1', "UPDATE g_runs SET result='\"str\"' WHERE id='add-1'"),
    'g_runs.result=garbage': (apps, 'add-1', "UPDATE g_runs SET result='{x' WHERE id='add-1'"),
    'g_events.result=garbage': (apps, 'add-1', "UPDATE g_events SET result='{x' WHERE run='add-1'"),
    'g_events.result="s"': (apps, 'add-1', "UPDATE g_events SET result='\"s\"' WHERE run='add-1'"),
    'g_events.result=SQL NULL': (apps, 'add-1', "UPDATE g_events SET result=NULL WHERE run='add-1'"),
    'g_events.input_hash=int 5': (apps, 'add-1', "UPDATE g_events SET input_hash=5 WHERE run='add-1'"),
    'g_events.input_hash=SQL NULL': (apps, 'add-1', "UPDATE g_events SET input_hash=NULL WHERE run='add-1'"),
    'g_events.op=SQL NULL': (apps, 'add-1', "UPDATE g_events SET op=NULL WHERE run='add-1'"),
    'g_events.op=int': (apps, 'add-1', "UPDATE g_events SET op=3 WHERE run='add-1'"),
    'g_events.address=SQL NULL': (apps, 'add-1', "UPDATE g_events SET address=NULL WHERE run='add-1'"),
    'g_events.address=int': (apps, 'add-1', "UPDATE g_events SET address=9 WHERE run='add-1'"),
    'g_provider_receipts.body=7': (unc, 'vend', "UPDATE g_provider_receipts SET body='7' WHERE run='vend'"),
    'g_provider_receipts.body=url-string': (unc, 'vend', "UPDATE g_provider_receipts SET body='\"https://h.invalid/?token=SCR-BODYURL\"' WHERE run='vend'"),
    'g_provider_receipts.body=list-with-token': (unc, 'vend', "UPDATE g_provider_receipts SET body='[{\"token\":\"SCR-BODYLIST\"}]' WHERE run='vend'"),
    'g_provider_receipts.body=garbage': (unc, 'vend', "UPDATE g_provider_receipts SET body='{x' WHERE run='vend'"),
    'g_provider_receipts.address=SQL NULL': (unc, 'vend', "UPDATE g_provider_receipts SET address=NULL WHERE run='vend'"),
    'g_outbox.text=SQL NULL': (apps, 'add-1', "UPDATE g_outbox SET text=NULL WHERE run='add-1'"),
    'artifacts.body=garbage': (unc, 'vend', "UPDATE artifacts SET body='{x'"),
    'artifacts.body=7': (unc, 'vend', "UPDATE artifacts SET body='7'"),
    'g_intents.address=SQL NULL': (unc, 'lost', "UPDATE g_intents SET address=NULL WHERE run='lost'"),
    'g_children row with NULL source': (apps, 'add-1', "INSERT INTO g_children VALUES ('add-1','child-x',NULL,'done')"),
    'g_children row with int source': (apps, 'add-1', "INSERT INTO g_children VALUES ('add-1','child-y',5,'done')"),
    'g_reconciliations.evidence="s"': (unc, 'vend', "INSERT INTO g_reconciliations VALUES ('rid-1','vend',(SELECT address FROM g_events WHERE run='vend' AND op='derive'),'\"s\"')"),
    'g_reconciliations.evidence=[]': (unc, 'vend', "INSERT INTO g_reconciliations VALUES ('rid-2','vend',(SELECT address FROM g_events WHERE run='vend' AND op='derive'),'[]')"),
    'g_reconciliations.evidence=garbage': (unc, 'vend', "INSERT INTO g_reconciliations VALUES ('rid-3','vend',(SELECT address FROM g_events WHERE run='vend' AND op='derive'),'{x')"),
    'g_reconciliations.evidence secret-bearing authority': (unc, 'vend', "INSERT INTO g_reconciliations VALUES ('rid-4','vend',(SELECT address FROM g_events WHERE run='vend' AND op='derive'),'{\"authority_kind\":\"operator-attestation\",\"authority\":\"https://o.invalid/?token=SCR-RECON-AUTH\",\"provider_verified\":false,\"receipt\":{\"text\":\"SCR-RECON-TEXT\",\"intent\":{\"source\":\"sha256:ab\"},\"evidence\":{\"token\":\"SCR-RECON-EVIDENCE\"}}}')"),
}
for label, (src, run, statement) in others.items():
    try:
        copy = tampered_copy(src, 'other-' + hashlib.sha1(label.encode()).hexdigest()[:8], statement)
    except sqlite3.IntegrityError as exc:
        check(f'2 other: {label}: schema refuses the tamper ({exc})', True, 'constraint')
        continue
    except sqlite3.OperationalError as exc:
        check(f'2 other: {label}: SQL refused ({exc})', True, 'operational')
        continue
    extra = ('--source', str(APPS / 'inventory.prm'), '--root', str(APPS)) if src == apps else ()
    t = trace(copy, run, *extra)
    tt = trace_text(copy, run, *extra)
    clean = (not t['traceback'] and not tt['traceback'] and (t['exit'] == 0 or t['code'] is not None) and (tt['exit'] == 0 or tt['stderr'].startswith('E_')))
    leaked = [m for m in ('SCR-BODYURL', 'SCR-BODYLIST', 'SCR-RECON-TEXT', 'SCR-RECON-EVIDENCE', 'SCR-RECON-AUTH') if m in t['stdout'] or m in tt['stdout']]
    check(f'2 other: {label}: no traceback in json or text view; status/code json={t["body"]["status"] if t["body"] else None}/{t["code"]} text_exit={tt["exit"]}; leaked={leaked}', clean and not leaked,
          (t['exit'], t['code'], (t['message'] or '')[:80], t['stderr'][-160:].replace('\n', ' | '), tt['exit'], tt['stderr'][-160:].replace('\n', ' | ')))
    results['observations'][label] = {'json_exit': t['exit'], 'json_code': t['code'], 'json_status': (t['body'] or {}).get('status'), 'text_exit': tt['exit'], 'json_stderr_tail': t['stderr'][-200:], 'text_stderr_tail': tt['stderr'][-200:], 'leaked': leaked}

# ------------------------------------------------------------------ (3) redaction: vendor headers, cookies, bearer, URL secrets; JSON and text; --show-receipts scope
vend_default = trace(unc, 'vend')
vend_text = trace_text(unc, 'vend')
vend_receipts = trace(unc, 'vend', '--show-receipts')
vend_receipts_text = trace_text(unc, 'vend', '--show-receipts')
vend_bodies = trace(unc, 'vend', '--show-bodies')
secret_markers = sorted({m for v in SECRETS.values() for m in MARK.findall(v)})
assert len(secret_markers) == len(SECRETS), (len(secret_markers), len(SECRETS))
url_markers = ['SCR-URLQ-U1', 'SCR-URLSIG-U2', 'SCR-USERINFO-U3', 'SCR-FRAG-U4', 'SCR-INTEXT-U5', 'SCR-URLLIST-U6', 'SCR-NESTED-U7', 'SCR%2DPCT%2DU8', 'SCR-UPPER-U9', 'SCR-TWO-A-U10', 'SCR-TWO-B-U11', 'SCR-PG-U13', 'SCR-REDIS-U14']
visible_default = [m for m in secret_markers if m in vend_default['stdout']]
visible_text = [m for m in secret_markers if m in vend_text['stdout']]
check('3 vendor/cookie/bearer/credential header markers absent from default JSON', vend_default['exit'] == 0 and not visible_default, visible_default)
check('3 same markers absent from default text view', vend_text['exit'] == 0 and not visible_text, visible_text)
url_visible = [m for m in url_markers if m in vend_default['stdout'] or m in vend_text['stdout']]
check('3 URL query/userinfo/fragment/embedded/list/nested/two-URL markers absent from default views', not url_visible, url_visible)
stored_body = json.loads(sql(unc, "SELECT body FROM g_provider_receipts WHERE run='vend'")[0][0])
shown = vend_receipts['body']['provider_receipts'][0]['body']
check('3 --show-receipts JSON body equals the stored row exactly', shown == stored_body == RECEIPT, len(json.dumps(shown)))
check('3 --show-receipts JSON shows every secret and URL marker', all(m in vend_receipts['stdout'] for m in secret_markers + url_markers), [m for m in secret_markers + url_markers if m not in vend_receipts['stdout']])
check('3 --show-receipts text view shows the markers too', all(m in vend_receipts_text['stdout'] for m in secret_markers + url_markers), [m for m in secret_markers + url_markers if m not in vend_receipts_text['stdout']])
check('3 --show-receipts does NOT reveal bodies (run input text, artifact text)', INPUT_MARKER not in vend_receipts['stdout'] and 'DERIVED<' not in vend_receipts['stdout'] and 'value' not in vend_receipts['body']['run']['identity']['inputs'], '')
check('3 --show-bodies does NOT reveal receipt secrets but reveals the input value', INPUT_MARKER in vend_bodies['stdout'] and not [m for m in secret_markers + url_markers if m in vend_bodies['stdout']], '')
check('3 default view hides the input text and artifact text', INPUT_MARKER not in vend_default['stdout'] and 'DERIVED<' not in vend_default['stdout'], '')
body = vend_default['body']['provider_receipts'][0]['body']
innocent_ok = (body.get('Content-Type') == 'application/json' and body.get('model') == 'fixture-model' and body.get('request_id') == 'req-INNOCENT-1' and body.get('finish_reason') == 'stop'
               and body.get('latency_ms') == 12 and body.get('idempotency_key') == 'IDEMPOTENCY-VISIBLE-9' and body.get('usage') == {'tokens': 7, 'prompt_tokens': 3, 'total_tokens': 10} and body.get('max_output') == 65536)
check('3 innocent keys stay visible verbatim (Content-Type, model, request_id, finish_reason, latency_ms, idempotency_key, usage.*, max_output)', innocent_ok, {k: body.get(k) for k in INNOCENT})
check('3 redacted_fields lists every header key hidden', set(SECRETS) <= set(vend_default['body']['provider_receipts'][0]['redacted_fields']), sorted(set(SECRETS) - set(vend_default['body']['provider_receipts'][0]['redacted_fields'])))
check('3 sha256 of the receipt is the same in default and --show-receipts views and equals sha256(canonical(stored))', vend_default['body']['provider_receipts'][0]['sha256'] == vend_receipts['body']['provider_receipts'][0]['sha256'] ==
      hashlib.sha256(json.dumps(stored_body, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest(), vend_default['body']['provider_receipts'][0]['sha256'][:16])
urls_view = body['urls']
results['observations']['url_shapes_default_view'] = urls_view
check('3 URL shapes: query/fragment stripped to ?$redacted, userinfo to $redacted@, plain URL kept', urls_view['u_query'] == 'https://p.invalid/v1?$redacted' and urls_view['u_sig'] == 'https://b.invalid/blob?$redacted' and urls_view['u_userinfo'] == 'https://$redacted@m.invalid/v1'
      and urls_view['u_fragment'] == 'https://f.invalid/p?$redacted' and urls_view['u_plain'] == 'https://plain.invalid/v1/complete' and urls_view['u_list'][0] == 'https://l.invalid/?$redacted' and urls_view['u_nested']['inner']['deep'] == 'https://n.invalid/?$redacted'
      and 'SCR-TWO' not in urls_view['u_two'] and 'SCR-INTEXT' not in urls_view['u_text'], urls_view)
probe_view = body['probe']
probe_visible = {k: v for k, v in probe_view.items() if not (isinstance(v, dict) and '$redacted' in v)}
results['observations']['probe_keys_visible_by_default'] = probe_visible
say(f"OBSERVATION probe keys visible by default: {json.dumps(probe_visible)}")
check('3 (observation recorded, not a verdict) probe keys outside the documented heuristic', True, probe_visible)
# the uncertain intent of a model call: redacted view shows adapter only; show-receipts shows the whole identity
lost_default = trace(unc, 'lost')
lost_shown = trace(unc, 'lost', '--show-receipts')
intent_row = json.loads(sql(unc, "SELECT identity FROM g_intents WHERE run='lost'")[0][0])
call = lost_default['body']['calls'][-1]
check('3 lost intent default view: kind/adapter/idempotency_key only, no input text', call['intent'].get('adapter') == 'scrutiny2-adapter-v1' and INPUT_MARKER not in lost_default['stdout'] and set(call['intent']) <= {'kind', 'adapter', 'idempotency_key', 'endpoint'}, call['intent'])
check('3 lost intent --show-receipts view equals the stored intent on the shown keys', all(lost_shown['body']['calls'][-1]['intent'][k] == intent_row[k] for k in lost_shown['body']['calls'][-1]['intent']), sorted(lost_shown['body']['calls'][-1]['intent']))

# ------------------------------------------------------------------ (4) reconciled, not resumed: real `reconcile --attest`, then resume
recon = WORK / 'recon'
recon.mkdir()
rstore = recon / 'uncertain.sqlite'
shutil.copyfile(unc, rstore)
address, identity = sql(rstore, "SELECT address, identity FROM g_intents WHERE run='lost'")[0]
RTEXT = 'SCRUTINY-RECON-TEXT-5151 observed on the console'
receipt = {'receipt_id': 'scrutiny-attest-1', 'intent': json.loads(identity), 'text': RTEXT,
           'evidence': {'kind': 'operator-observation', 'authority': 'scrutiny-operator', 'statement': 'the operator saw the provider answer on the console',
                        'observed_output_sha256': hashlib.sha256(RTEXT.encode()).hexdigest()}}
(recon / 'receipt.json').write_text(json.dumps(receipt))
r = cli('reconcile', '--store', str(rstore), '--run-id', 'lost', '--address', address, '--receipt', str(recon / 'receipt.json'), '--attest', '--json')
check('4 reconcile --attest through the CLI: attested, operator-attestation, provider_verified false', r['exit'] == 0 and r['status'] == 'attested' and r['body']['authority_kind'] == 'operator-attestation' and r['body']['provider_verified'] is False, (r['status'], r['code']))
t = trace(rstore, 'lost')
tt = trace_text(rstore, 'lost')
derive = [c for c in t['body']['calls'] if c['address'] == address]
check('4 status reconciled with the documented reason', t['exit'] == 0 and t['body']['status'] == 'reconciled' and 'operator-attestation' in t['body']['status_reason'] and 'provider_verified false' in t['body']['status_reason'] and 'awaits resume' in t['body']['status_reason'] and t['body']['outcome'] is None, (t['body'] or {}).get('status_reason'))
check('4 the adjudicated derive call carries reconciliation {receipt_id, authority_kind, provider_verified}', len(derive) == 1 and derive[0]['state'] == 'complete' and derive[0]['op'] == 'derive' and derive[0]['reconciliation'] == {'receipt_id': 'scrutiny-attest-1', 'authority_kind': 'operator-attestation', 'provider_verified': False}, derive[0].get('reconciliation') if derive else None)
check('4 no other call carries a reconciliation; uncertain list empty', all('reconciliation' not in c for c in t['body']['calls'] if c['address'] != address) and t['body']['uncertain'] == [], '')
check('4 reconciliations[] lists the attestation (authority, kind, provider_verified, intent_source, text summary only)', t['body']['reconciliations'][0]['authority'] == 'scrutiny-operator' and t['body']['reconciliations'][0]['authority_kind'] == 'operator-attestation'
      and t['body']['reconciliations'][0]['provider_verified'] is False and 'intent_source' in t['body']['reconciliations'][0] and 'text' in t['body']['reconciliations'][0] and 'text' not in t['body']['reconciliations'][0]['text']
      and t['body']['reconciliations'][0]['text']['sha256'] == hashlib.sha256(RTEXT.encode()).hexdigest(), t['body']['reconciliations'])
check('4 reconciliation text hidden by default in both views, shown with --show-bodies', RTEXT not in t['stdout'] and RTEXT not in tt['stdout'] and RTEXT in trace(rstore, 'lost', '--show-bodies')['stdout'], '')
check('4 text view: "status: reconciled" and "reconciled=scrutiny-attest-1" on the call line', tt['exit'] == 0 and 'status: reconciled' in tt['stdout'] and 'reconciled=scrutiny-attest-1' in tt['stdout'] and 'reconciliations (1)' in tt['stdout'], tt['stdout'][:400])
check('4 the artifact the attestation created is referenced and integrity ok', any(a['integrity'] == 'ok' for a in t['body']['artifacts']) and len(t['body']['artifacts']) >= 2, [a['integrity'] for a in t['body']['artifacts']])
insp = cli('runtime-inspect', '--store', str(rstore), '--run-id', 'lost', '--json')
check('4 runtime-inspect agrees: address in provider_uncertain, not in uncertain', insp['exit'] == 0 and address in insp['body']['provider_uncertain'] and address not in insp['body']['uncertain'], (insp['body'] or {}).get('provider_uncertain'))
# variants from the same journal
v1 = tampered_copy(rstore, 'recon-extra-checkpoint', "INSERT INTO g_events VALUES ('lost', 'entry:main/main:999:0', 'checkpoint', 'h', 'null')")
t1 = trace(v1, 'lost')
check('4 variant: a later checkpoint after the reconciled call -> paused, derive still shows its reconciliation', t1['exit'] == 0 and t1['body']['status'] == 'paused' and [c for c in t1['body']['calls'] if c['address'] == address][0].get('reconciliation', {}).get('receipt_id') == 'scrutiny-attest-1', (t1['body'] or {}).get('status'))
v2 = tampered_copy(rstore, 'recon-extra-remember', "INSERT INTO g_events VALUES ('lost', 'entry:main/main:999:0', 'remember', 'h', '\"x\"')")
t2 = trace(v2, 'lost')
check('4 variant: a later non-checkpoint call after the reconciled call -> error (resumed run failed before its next call looks the same)', t2['exit'] == 0 and t2['body']['status'] == 'error', (t2['body'] or {}).get('status'))
v3 = tampered_copy(rstore, 'recon-derive-deleted', "DELETE FROM g_events WHERE run='lost' AND op='derive'")
t3 = trace(v3, 'lost')
check('4 variant: derive event deleted after reconciliation -> uncertain again, reconciliation still listed', t3['exit'] == 0 and t3['body']['status'] == 'uncertain' and len(t3['body']['reconciliations']) == 1, (t3['body'] or {}).get('status'))
# resume for real through the library (same inputs) and trace again
resume = r'''
import sys; sys.path.insert(0, %r)
from primordial.general import check_source
from primordial.general_runtime import execute_general, runtime_intrinsics, Capabilities
from primordial.providers import OfflineProvider
src = 'module main; task main(x: Text) -> Text effects [store.write,store.read,model.call] { let a=remember(x); let b=derive(a); return artifact_text(b); }'
program = check_source(src, intrinsics=runtime_intrinsics())
grants = Capabilities.unrestricted_names(['store.write', 'store.read', 'model.call'])
class Never(OfflineProvider):
    identity = 'scrutiny2-adapter-v1'
    def derive(self, text, **kw): raise AssertionError('the provider must not be called again on resume')
print(execute_general(program, {'x': %r}, %r, 'lost', grants, adapter=Never())['status'])
'''
p = subprocess.run([PY, '-c', resume % (str(LANG), 'lost ' + INPUT_MARKER, str(rstore))], capture_output=True, text=True, env=ENV, timeout=120)
check('4 resume completes without calling the provider again', p.stdout.strip() == 'complete', (p.stdout.strip(), p.stderr[-300:]))
t = trace(rstore, 'lost')
derive = [c for c in t['body']['calls'] if c['address'] == address]
check('4 after resume: complete/value, the derive call still shows its reconciliation, result text is the attested text', t['exit'] == 0 and t['body']['status'] == 'complete' and t['body']['outcome'] == 'value' and derive[0]['reconciliation']['receipt_id'] == 'scrutiny-attest-1'
      and t['body']['run']['result']['sha256'] == hashlib.sha256(RTEXT.encode()).hexdigest(), ((t['body'] or {}).get('status'), (t['body'] or {}).get('run', {}).get('result')))
check('4 resumed run text view: status complete and the reconciled marker kept', 'status: complete' in trace_text(rstore, 'lost')['stdout'] and 'reconciled=scrutiny-attest-1' in trace_text(rstore, 'lost')['stdout'], '')

# ------------------------------------------------------------------ (5) read-only
check('5 stores byte-identical after every trace', all(sha(s) == h for s, h in hashes.items()), '')
check('5 no file created next to the stores', sorted(os.listdir(stores)) == listing, sorted(os.listdir(stores)))
missing = trace(stores / 'absent.sqlite', 'x')
check('5 absent store: E_HOST_IO and still absent', missing['exit'] == 1 and missing['code'] == 'E_HOST_IO' and not (stores / 'absent.sqlite').exists(), missing['code'])

results['summary'] = {'checks': len(results['checks']), 'failed': [c['name'] for c in results['checks'] if not c['ok']]}
say(f"SUMMARY {results['summary']}")
(LANE / 'results' / f'{LABEL}.json').write_text(json.dumps(results, indent=1, ensure_ascii=False).replace(HOME, '~'))
(LANE / 'logs' / f'{LABEL}.log').write_text('\n'.join(log).replace(HOME, '~') + '\n')
