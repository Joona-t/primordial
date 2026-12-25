"""Re-validation probes for VAL-F-TRACE after reports/trace_repair_1.md.
Re-runs the three earlier defects with the lane's own stores and adds a fresh adversarial pass:
redaction key spellings and URL shapes, deep nesting, a tampered foreign intent descriptor, WAL stores in
five configurations (immutable, read-only directory, live writer, uncheckpointed frames rw/ro), and the
reconciliation code path. Expectations are computed here from SQL rows and from the lane's own markers.
Usage: python revalidation_probes.py <stores-dir> <results-dir> <scratch-dir>"""
import hashlib, json, os, shutil, sqlite3, subprocess, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
LANG = REPO / 'language'
PY = os.path.expanduser('~/.local/bin/python3.11')
STORES, OUT, SCRATCH = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True); SCRATCH.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(LANG))
checks = []
HOME = str(Path.home())


def record(name, ok, detail=''):
    checks.append({'name': name, 'verdict': 'PASS' if ok else 'FAIL', 'detail': tilde(str(detail))[:1500]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  :: ' + tilde(str(detail))[:500]))


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def tilde(s): return s.replace(HOME, '~')


def cli(*args, save=None, timeout=120):
    env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
    env['PYTHONPATH'] = str(LANG); env['PRIMORDIAL_CARGO_TARGET_DIR'] = '/private/tmp/primordial-native-readiness/target'
    t0 = time.time()
    p = subprocess.run([PY, '-m', 'primordial', *map(str, args)], cwd=str(REPO), env=env, capture_output=True, text=True, timeout=timeout)
    if 'ImportError' in p.stderr or 'ModuleNotFoundError' in p.stderr:  # another lane may be mid-edit; retry once after a minute
        time.sleep(60)
        p = subprocess.run([PY, '-m', 'primordial', *map(str, args)], cwd=str(REPO), env=env, capture_output=True, text=True, timeout=timeout)
    dt = time.time() - t0
    if save:
        (OUT / (save + '.out.txt')).write_text(tilde(f"$ primordial {' '.join(map(str, args))}\nexit={p.returncode} seconds={dt:.2f}\n--- stdout ---\n{p.stdout}\n--- stderr ---\n{p.stderr}"))
    return p


def trace(store, run, *extra, save=None, expect=0):
    p = cli('trace', '--store', store, '--run-id', run, *extra, '--json', save=save)
    if p.returncode != expect:
        record(f'exit code {expect} for {save or run}', False, f'exit={p.returncode} stdout={p.stdout[:300]} stderr={p.stderr[:300]}')
    try:
        return json.loads(p.stdout)
    except ValueError:
        return {'_raw': p.stdout, '_stderr': p.stderr, '_exit': p.returncode}


def rows(store, sql, *a):
    db = sqlite3.connect(f'file:{Path(store).resolve()}?mode=ro', uri=True)
    try: return db.execute(sql, a).fetchall()
    finally: db.close()


def walk(value, found, path=''):
    """Every (path, scalar) pair in a JSON value."""
    if isinstance(value, dict):
        for k, v in value.items(): walk(v, found, f'{path}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value): walk(v, found, f'{path}[{i}]')
    else:
        found.append((path, value))


apps, unc, foreign, legacy = (STORES / n for n in ('apps.sqlite', 'uncertain.sqlite', 'foreign.sqlite', 'legacy.sqlite'))
before = {str(p): sha(p) for p in (apps, unc, foreign, legacy)}
listing_before = sorted(os.listdir(STORES))

# ================================================================ Defect 1: unreceipted foreign intent
print('\n## Defect 1: unreceipted foreign intent (f-lost)')
import primordial  # noqa  (for sys.executable / fixture path only)
FIXTURE = str(LANG / 'tests/fixtures/interop/python_endpoint.py')
marker_path = str(Path(sys.argv[3]).parent / 'foreign-marker')
intent_row = rows(foreign, "select identity from g_intents where run='f-lost'")
record('f-lost: exactly one intent row', len(intent_row) == 1, len(intent_row))
stored = json.loads(intent_row[0][0]) if intent_row else {}
argv_stored = stored.get('endpoint', {}).get('argv', [])
record('f-lost: stored intent still holds the argv token (trace must not have altered it)', '--token=ARGV-ENDPOINT-SECRET-3141' in argv_stored, argv_stored)
leak_markers = ['ARGV-ENDPOINT-SECRET-3141', sys.executable, str(Path(sys.executable).resolve()), FIXTURE, marker_path, HOME]
t = trace(foreign, 'f-lost', save='d1-f-lost-default')
raw = json.dumps(t)
for m in leak_markers:
    record(f'f-lost default JSON hides {tilde(m)!r}', m not in raw)
record('f-lost default: status uncertain, 0 journaled, 1 uncertain, op foreign_echo', t.get('status') == 'uncertain' and t['uncertain'] == [stored.get('address', t['uncertain'][0] if t.get('uncertain') else None)] and len(t['calls']) == 1 and t['calls'][0]['op'] == 'foreign_echo' and t['calls'][0]['state'] == 'UNCERTAIN', (t.get('status'), t.get('uncertain'), [c.get('op') for c in t.get('calls', [])]))
intent = t['calls'][0].get('intent', {})
ep = intent.get('endpoint', {})
record('f-lost default: endpoint.argv and endpoint.files are {$redacted}', ep.get('argv') == {'$redacted': 'argv'} and ep.get('files') == {'$redacted': 'files'}, ep)
record('f-lost default: intent_redacted_fields == [argv, files]', t['calls'][0].get('intent_redacted_fields') == ['argv', 'files'], t['calls'][0].get('intent_redacted_fields'))
kept = {k: ep.get(k) for k in ('name', 'transport', 'revision', 'params', 'result')}
record('f-lost default: name/transport/revision/params/result kept and equal to the stored descriptor', all(ep.get(k) == stored['endpoint'].get(k) for k in kept) and ep.get('name') == 'foreign_echo' and ep.get('transport') == 'python', kept)
_vals = []; walk(ep, _vals)
record('f-lost default: no host path anywhere in endpoint values', not any(isinstance(v, str) and ('/Users/' in v or '/private/' in v or '/opt/' in v or v.startswith('/')) for _, v in _vals), _vals)
record('f-lost default: visibility.receipts names unreceipted intents', 'unreceipted intents' in t['visibility']['receipts'], t['visibility']['receipts'])
p = cli('trace', '--store', foreign, '--run-id', 'f-lost', save='d1-f-lost-text')
record('f-lost text view: exit 0, UNCERTAIN line names endpoint=foreign_echo/python, no marker', p.returncode == 0 and 'UNCERTAIN foreign_echo' in p.stdout and 'endpoint=foreign_echo/python' in p.stdout and not any(m in p.stdout for m in leak_markers), p.stdout[:600])
tb = trace(foreign, 'f-lost', '--show-bodies', save='d1-f-lost-show-bodies')
record('f-lost --show-bodies: still no marker/path (bodies flag is not the receipts flag)', not any(m in json.dumps(tb) for m in leak_markers) and 'FOREIGN-LOST-INPUT' in json.dumps(tb))
tr = trace(foreign, 'f-lost', '--show-receipts', save='d1-f-lost-show-receipts')
rawr = json.dumps(tr)
record('f-lost --show-receipts: token present exactly once, argv equals the stored row, no intent_redacted_fields', rawr.count('ARGV-ENDPOINT-SECRET-3141') == 1 and tr['calls'][0]['intent']['endpoint']['argv'] == argv_stored and 'intent_redacted_fields' not in tr['calls'][0])
record('f-lost --show-receipts: input text still hidden', 'FOREIGN-LOST-INPUT' not in rawr)
t2 = trace(foreign, 'f-ok', save='d1-f-ok-default')
record('f-ok default: complete/value, one foreign_echo call, no marker', t2.get('status') == 'complete' and t2.get('outcome') == 'value' and [c['op'] for c in t2['calls']] == ['foreign_echo'] and not any(m in json.dumps(t2) for m in leak_markers), (t2.get('status'), t2.get('outcome')))
record('f-ok default: identity.foreign_registry carries no argv/path (it is a hash or absent)', not any(m in json.dumps(t2['run']['identity'].get('foreign_registry')) for m in leak_markers), t2['run']['identity'].get('foreign_registry'))

# ================================================================ Defect 2: receipt redaction key set
print('\n## Defect 2: receipt redaction (uncertain.sqlite run ok)')
markers2 = ['ARGV-SECRET-7731', 'ENV-SECRET-4410', 'URL-SECRET-9021', 'HDR-SECRET-5583', 'COOKIE-SECRET-6617', 'HYPHEN-SECRET-1188', 'BEARER-SECRET-2299', '/Users/scrutiny-home', '/opt/fake/provider']
t = trace(unc, 'ok', save='d2-ok-default'); raw = json.dumps(t)
for m in markers2:
    record(f'ok default JSON hides {m!r}', m not in raw)
rec = t['provider_receipts'][0]; body = rec['body']
record('ok default: url query stripped to ?$redacted', body.get('url') == 'https://provider.invalid/v1?$redacted', body.get('url'))
record('ok default: Authorization and Cookie both {$redacted}', body.get('headers', {}).get('Authorization') == {'$redacted': 'Authorization'} and body.get('headers', {}).get('Cookie') == {'$redacted': 'Cookie'}, body.get('headers'))
record('ok default: api-key and bearer {$redacted}', body.get('api-key') == {'$redacted': 'api-key'} and body.get('bearer') == {'$redacted': 'bearer'})
record('ok default: usage.tokens == 11 and fixture flag kept', body.get('usage') == {'tokens': 11} and body.get('fixture') is True, body)
record('ok default: redacted_fields lists all seven carriers', set(rec.get('redacted_fields', [])) >= {'argv', 'env', 'url:query', 'Authorization', 'Cookie', 'api-key', 'bearer'}, rec.get('redacted_fields'))
stored_body = json.loads(rows(unc, "select body from g_provider_receipts where run='ok'")[0][0])
from primordial.runtime import canonical, digest
record('ok default: receipt sha256 equals sha256(canonical(stored body))', rec['sha256'] == digest(canonical(stored_body)))
p = cli('trace', '--store', unc, '--run-id', 'ok', save='d2-ok-text')
record('ok text view hides all seven markers', p.returncode == 0 and not any(m in p.stdout for m in markers2), p.stdout[-400:])
tr = trace(unc, 'ok', '--show-receipts', save='d2-ok-show-receipts'); rawr = json.dumps(tr)
record('ok --show-receipts: all seven markers present, body equals stored row, same sha256', all(m in rawr for m in markers2) and tr['provider_receipts'][0]['body'] == stored_body and tr['provider_receipts'][0]['sha256'] == rec['sha256'])
t = trace(unc, 'lost', save='d2-lost-default'); raw = json.dumps(t)
unc_call = [c for c in t['calls'] if c['state'] == 'UNCERTAIN'][0]
record('lost default: uncertain, intent adapter named, no input text, no marker', t['status'] == 'uncertain' and unc_call['intent'].get('adapter') == 'scrutiny-adapter-v1' and 'intent_redacted_fields' in unc_call and 'LOST-INPUT-TEXT' not in raw and not any(m in raw for m in markers2), unc_call)
p = cli('trace', '--store', unc, '--run-id', 'lost', save='d2-lost-text')
record('lost text view: UNCERTAIN derive line shows adapter=scrutiny-adapter-v1', 'UNCERTAIN derive' in p.stdout and 'adapter=scrutiny-adapter-v1' in p.stdout, p.stdout)

# ================================================================ Fresh adversarial redaction pass: leaky2 store
print('\n## Adversarial redaction: leaky2.sqlite (own adapter, many key spellings and URL shapes)')
from primordial.general import check_source
from primordial.general_runtime import execute_general, runtime_intrinsics, Capabilities
from primordial.providers import OfflineProvider, ProviderResult
SRC = ('module main; task main(x: Text) -> Text effects [store.write,store.read,model.call] '
       '{ let a=remember(x); let b=derive(a); return artifact_text(b); }')
deep = {'v': 'DEEP-SECRET-7777'}
for _ in range(70): deep = {'n': deep}
EXPECT_HIDDEN = {  # key -> marker value; all should be absent by default
    'X-Api-Key': 'K-XAPIKEY-01', 'accessToken': 'K-ACCESSTOKEN-02', 'SECRET_TOKEN': 'K-SECRETTOKEN-03', 'Set-Cookie': 'K-SETCOOKIE-04',
    'Proxy-Authorization': 'K-PROXYAUTH-05', 'client_secret': 'K-CLIENTSECRET-06', 'private_key': 'K-PRIVATEKEY-07', 'PASSWORD': 'K-PASSWORD-08',
    'passwd': 'K-PASSWD-09', 'sessionId': 'K-SESSIONID-10', 'oauth_token': 'K-OAUTHTOKEN-11', 'HTTP_AUTHORIZATION': 'K-HTTPAUTH-12',
    'X-Auth-Token': 'K-XAUTHTOKEN-13', 'x-amz-security-token': 'K-AMZ-14', 'Secret-Key': 'K-SECRETKEY-15', 'apiKey': 'K-APIKEY-16',
    'home_dir': '/Users/leaky-home-17', 'cwd': '/Users/leaky-cwd-18', 'PATH': '/usr/leaky-path-19', 'args': ['--pw=K-ARGS-20'], 'command': ['/opt/leaky/cmd-21'],
    'credentials': {'user': 'K-CRED-22'}, 'authorization': 'K-AUTHLOWER-23', 'refresh_token': 'K-REFRESH-24', 'id_token': 'K-IDTOKEN-25',
}
EXPECT_KEPT = {'Content-Type': 'application/json', 'model': 'fixture-model', 'finish_reason': 'stop', 'request_id': 'req-kept-01',
               'latency_ms': 42, 'max_output': 100, 'idempotency_key': 'idem-kept-02', 'usage': {'tokens': 5, 'total_tokens': 9, 'prompt_tokens': 4}}
PROBE_KEYS = {  # realistic credential carriers whose key does not contain a listed word: observations, not fixed expectations
    'x-goog-api-key': 'P-GOOG-01', 'Ocp-Apim-Subscription-Key': 'P-OCP-02', 'api key': 'P-SPACEKEY-03', 'token ': 'P-TRAILSPACE-04',
    'signature': 'P-SIG-05', 'pin': 'P-PIN-06', 'dsn': 'Server=h;Password=P-DSN-07', 'message': 'the token is P-FREETEXT-08',
    'note': 'see https://h.invalid/p?token=P-MIDURL-09 for details',
}
URLS = {'u_userinfo': 'https://user:P-URLPW-10@h.invalid/p', 'u_fragment': 'https://h.invalid/p#P-FRAG-11', 'u_upper': 'HTTPS://H.INVALID/P?Q=P-UPPER-12',
        'u_pg': 'postgres://u:P-PGPW-13@db.invalid/x', 'u_redis': 'redis://:P-REDISPW-14@h.invalid:6379/0', 'u_plain': 'https://h.invalid/plain/path',
        'u_list': ['https://h.invalid/a?t=P-LIST-15', 'https://h.invalid/b'], 'u_trailing': 'https://h.invalid/p?token=P-TRAIL-16 and text'}


class LeakyAdapter(OfflineProvider):
    identity = 'revalidation-leaky-v1'

    def derive(self, text, **kw):
        meta = {}
        meta.update(EXPECT_HIDDEN); meta.update(EXPECT_KEPT); meta.update(PROBE_KEYS); meta.update(URLS); meta['deep'] = deep
        return ProviderResult('DERIVED<' + text + '>', meta)


leaky = SCRATCH / 'leaky2.sqlite'
if leaky.exists(): leaky.unlink()
program = check_source(SRC, intrinsics=runtime_intrinsics())
caps = Capabilities.unrestricted_names(['store.write', 'store.read', 'model.call'])
res = execute_general(program, {'x': 'LEAKY-INPUT'}, str(leaky), 'leaky', caps, adapter=LeakyAdapter())
record('leaky2 store built: run leaky complete', res['status'] == 'complete', res)
leaky_before = sha(leaky)
t = trace(leaky, 'leaky', save='adv-leaky-default'); raw = json.dumps(t); body = t['provider_receipts'][0]['body']
hidden_leaks = {k: v for k, v in EXPECT_HIDDEN.items() if json.dumps(v) [1:-1] in raw or (isinstance(v, str) and v in raw)}
record('leaky default: every expected-hidden key is redacted (25 spellings)', not hidden_leaks and all(body.get(k) == {'$redacted': k} for k in EXPECT_HIDDEN), hidden_leaks or {k: body.get(k) for k in EXPECT_HIDDEN if body.get(k) != {'$redacted': k}})
kept_wrong = {k: body.get(k) for k, v in EXPECT_KEPT.items() if body.get(k) != v}
record('leaky default: innocent keys kept verbatim (Content-Type, usage.tokens, idempotency_key, max_output...)', not kept_wrong, kept_wrong)
record('leaky default: deep nesting (>64) ends in {$redacted: depth} and DEEP-SECRET hidden', 'DEEP-SECRET-7777' not in raw and '"$redacted": "depth"' in json.dumps(body.get('deep')), json.dumps(body.get('deep'))[-120:])
url_expect = {'u_userinfo': 'https://$redacted@h.invalid/p', 'u_fragment': 'https://h.invalid/p?$redacted', 'u_upper': 'HTTPS://H.INVALID/P?$redacted',
              'u_pg': 'postgres://$redacted@db.invalid/x', 'u_redis': 'redis://$redacted@h.invalid:6379/0', 'u_plain': 'https://h.invalid/plain/path',
              'u_list': ['https://h.invalid/a?$redacted', 'https://h.invalid/b'], 'u_trailing': 'https://h.invalid/p?$redacted'}
url_wrong = {k: body.get(k) for k, v in url_expect.items() if body.get(k) != v}
record('leaky default: URL shapes (userinfo, fragment, upper scheme, postgres, redis, list, trailing text) stripped; plain URL kept', not url_wrong, url_wrong)
probe_obs = {k: ('HIDDEN' if (v if isinstance(v, str) else json.dumps(v)) not in raw else 'VISIBLE') for k, v in PROBE_KEYS.items()}
(OUT / 'adv-probe-key-observations.json').write_text(json.dumps(probe_obs, indent=1))
print('probe-key observations (not pass/fail):', probe_obs)
record('leaky default: redacted_fields non-empty and sorted', t['provider_receipts'][0]['redacted_fields'] == sorted(set(t['provider_receipts'][0]['redacted_fields'])) and len(t['provider_receipts'][0]['redacted_fields']) >= 25, len(t['provider_receipts'][0]['redacted_fields']))
tr = trace(leaky, 'leaky', '--show-receipts', save='adv-leaky-show-receipts')
stored_leaky = json.loads(rows(leaky, "select body from g_provider_receipts where run='leaky'")[0][0])
record('leaky --show-receipts: body equals stored row exactly (deep included)', tr['provider_receipts'][0]['body'] == stored_leaky)
p = cli('trace', '--store', leaky, '--run-id', 'leaky', save='adv-leaky-text')
record('leaky text view hides every expected-hidden marker', p.returncode == 0 and not any((v if isinstance(v, str) else json.dumps(v)[1:-1]) in p.stdout for v in EXPECT_HIDDEN.values()))
record('leaky2 store unchanged after traces', sha(leaky) == leaky_before)

# ================================================================ Tampered foreign intent descriptor (http/mcp shapes)
print('\n## Tampered intent descriptor shapes (copy of foreign.sqlite)')
tdir = SCRATCH / 'tampered'; tdir.mkdir(exist_ok=True)
tcopy = tdir / 'foreign-http.sqlite'; shutil.copyfile(foreign, tcopy)
desc = {'name': 'remote', 'transport': 'http', 'revision': 'r1', 'params': ['Text'], 'result': 'Text',
        'url': 'https://svc:T-URLPW-01@api.invalid/v1/run?key=T-URLKEY-02#frag',
        'headers': {'Authorization': 'Bearer T-HDR-03', 'X-Goog-Api-Key': 'T-GOOG-04', 'Content-Type': 'application/json'},
        'cwd': '/Users/tamper/proj', 'path_bindings': {'/Users/tamper/data': '/mnt/data'}, 'dependencies': ['/Users/tamper/lib.py'],
        'command': ['/Users/tamper/bin/mcp', '--secret', 'T-CMD-05'], 'environment': {'TOKEN': 'T-ENV-06'}, 'timeout': 3, 'max_output': 10}
db = sqlite3.connect(str(tcopy)); ident = json.loads(db.execute("select identity from g_intents where run='f-lost'").fetchone()[0]); ident['endpoint'] = desc
db.execute("update g_intents set identity=? where run='f-lost'", (json.dumps(ident),)); db.commit(); db.close()
t = trace(tcopy, 'f-lost', save='adv-tampered-http-intent'); raw = json.dumps(t); ep = t['calls'][0]['intent']['endpoint']
record('tampered http intent: url stripped of userinfo/query/fragment', ep.get('url') == 'https://$redacted@api.invalid/v1/run?$redacted', ep.get('url'))
record('tampered http intent: Authorization/cwd/path_bindings/dependencies/command/environment redacted', all(ep.get(k) == {'$redacted': k} for k in ('cwd', 'path_bindings', 'dependencies', 'command', 'environment')) and ep['headers'].get('Authorization') == {'$redacted': 'Authorization'}, ep)
record('tampered http intent: markers T-URLPW/T-URLKEY/T-HDR/T-CMD/T-ENV and /Users/tamper absent', not any(m in raw for m in ('T-URLPW-01', 'T-URLKEY-02', 'T-HDR-03', 'T-CMD-05', 'T-ENV-06', '/Users/tamper')))
print('observation: X-Goog-Api-Key in tampered intent is', 'HIDDEN' if 'T-GOOG-04' not in raw else 'VISIBLE')
record('tampered http intent: Content-Type and timeout/max_output kept', ep['headers'].get('Content-Type') == 'application/json' and ep.get('timeout') == 3 and ep.get('max_output') == 10)
p = cli('trace', '--store', tcopy, '--run-id', 'f-lost', save='adv-tampered-http-intent-text')
record('tampered http intent text view: endpoint=remote/http, no marker', 'endpoint=remote/http' in p.stdout and not any(m in p.stdout for m in ('T-URLPW-01', 'T-URLKEY-02', 'T-HDR-03', 'T-CMD-05', 'T-ENV-06', '/Users/tamper')), p.stdout[:500])
# endpoint that is not a dict, and an intent body that is a bare string: must not crash
tcopy2 = tdir / 'foreign-odd.sqlite'; shutil.copyfile(foreign, tcopy2)
db = sqlite3.connect(str(tcopy2)); ident['endpoint'] = 'https://u:p@h.invalid/x?t=T-STRING-07'; db.execute("update g_intents set identity=? where run='f-lost'", (json.dumps(ident),)); db.commit(); db.close()
t = trace(tcopy2, 'f-lost', save='adv-tampered-string-endpoint')
record('tampered string endpoint: no crash, URL stripped in JSON, text view exit 0', t.get('status') == 'uncertain' and 'T-STRING-07' not in json.dumps(t) and cli('trace', '--store', tcopy2, '--run-id', 'f-lost').returncode == 0, t.get('calls', [{}])[0].get('intent'))
tcopy3 = tdir / 'foreign-badintent.sqlite'; shutil.copyfile(foreign, tcopy3)
db = sqlite3.connect(str(tcopy3)); db.execute("update g_intents set identity='\"just a string\"' where run='f-lost'"); db.commit(); db.close()
p = cli('trace', '--store', tcopy3, '--run-id', 'f-lost', '--json', save='adv-tampered-nondict-intent')
record('intent identity that is a JSON string: clean diagnostic or handled, no traceback', 'Traceback' not in p.stderr, p.stderr[-300:] + p.stdout[:200])

# ================================================================ Defect 3: WAL-mode stores
print('\n## Defect 3: WAL-mode stores')
ref = trace(apps, 'add-1', save='d3-ref-rollback-add-1')
record('reference rollback store: mode ro, journal rollback, no side_files_created', ref['store']['mode'] == 'ro' and ref['store']['journal'] == 'rollback' and 'side_files_created' not in ref['store'], ref['store'])


def wal_copy(directory):
    directory.mkdir(parents=True, exist_ok=True)
    store = directory / 'apps.sqlite'; shutil.copyfile(apps, store)
    db = sqlite3.connect(str(store), isolation_level=None)
    assert db.execute('PRAGMA journal_mode=wal').fetchone()[0] == 'wal'; db.close()
    for suffix in ('-wal', '-shm'):
        side = directory / ('apps.sqlite' + suffix)
        if side.exists():
            assert suffix == '-shm' or side.stat().st_size == 0, 'non-empty -wal after close'
            side.unlink()
    return store


def same_run(a, b):
    return (a['status'], a['run'], a['calls'], a['artifacts']) == (b['status'], b['run'], b['calls'], b['artifacts'])


# (a) WAL, no side files, writable directory
wa = SCRATCH / 'wal-a'; store = wal_copy(wa); h = sha(store)
record('wal-a: header says WAL (bytes 18/19 == 2)', store.read_bytes()[18:20] == b'\x02\x02')
t = trace(store, 'add-1', save='d3a-wal-immutable')
record('wal-a: mode ro-immutable, journal wal, no side_files_created', t['store'].get('mode') == 'ro-immutable' and t['store'].get('journal') == 'wal' and 'side_files_created' not in t['store'], t.get('store'))
record('wal-a: status/run/calls/artifacts identical to the rollback trace', same_run(t, ref))
record('wal-a: directory still holds only apps.sqlite; sha unchanged', sorted(os.listdir(wa)) == ['apps.sqlite'] and sha(store) == h, os.listdir(wa))
record('wal-a: note discloses immutable=1 and the unnoticed-writer race', any('immutable=1' in n and 'would not have been noticed' in n for n in t['notes']), t['notes'])
p = cli('trace', '--store', store, '--run-id', 'add-1', save='d3a-wal-immutable-text')
record('wal-a text header prints mode=ro-immutable; still no side files', 'mode=ro-immutable' in p.stdout and sorted(os.listdir(wa)) == ['apps.sqlite'])
# (b) same store in a read-only directory
wb = SCRATCH / 'wal-b'; store_b = wal_copy(wb); os.chmod(wb, 0o555)
try:
    t = trace(store_b, 'add-1', save='d3b-wal-readonly-dir')
    record('wal-b (0555 dir): exit 0, ro-immutable, same calls, nothing created', t.get('store', {}).get('mode') == 'ro-immutable' and same_run(t, ref) and sorted(os.listdir(wb)) == ['apps.sqlite'], (t.get('store'), os.listdir(wb)))
finally:
    os.chmod(wb, 0o755)
# (c) live writer holding BEGIN IMMEDIATE with an uncommitted ghost run
wc = SCRATCH / 'wal-c'; store_c = wal_copy(wc)
writer = subprocess.Popen([PY, '-c', f'''
import sqlite3, sys, time
db = sqlite3.connect({str(store_c)!r}, isolation_level=None)
db.execute("BEGIN IMMEDIATE")
row = db.execute("select * from g_runs where id='add-1'").fetchone()
db.execute("insert into g_runs values (?,?,?)", ("ghost", row[1], row[2])) if len(row) == 3 else None
print("held", flush=True)
time.sleep(40)
'''], stdout=subprocess.PIPE, text=True)
try:
    line = writer.stdout.readline().strip()
    record('wal-c: writer holds BEGIN IMMEDIATE (side files present)', line == 'held' and (wc / 'apps.sqlite-shm').exists(), (line, os.listdir(wc)))
    before_c = sorted(os.listdir(wc)); h_c = sha(store_c)
    t = trace(store_c, 'add-1', save='d3c-wal-live-writer')
    record('wal-c: trace beside a live writer: exit 0, mode ro (locks honoured), no side_files_created, same calls', t.get('store', {}).get('mode') == 'ro' and 'side_files_created' not in t.get('store', {}) and same_run(t, ref), t.get('store'))
    g = trace(store_c, 'ghost', save='d3c-wal-ghost-uncommitted', expect=1)
    record('wal-c: the writer\'s uncommitted ghost run is invisible (E_RUN_MISSING)', g.get('diagnostic', {}).get('code') == 'E_RUN_MISSING', g)
    record('wal-c: listing and main file unchanged while the writer is open', sorted(os.listdir(wc)) == before_c and sha(store_c) == h_c)
finally:
    writer.kill(); writer.wait()
# (d) store + non-empty -wal, no -shm: committed frames not yet checkpointed
wd_src = SCRATCH / 'wal-d-src'; store_d = wal_copy(wd_src)
holder = subprocess.Popen([PY, '-c', f'''
import sqlite3, time, json
db = sqlite3.connect({str(store_d)!r}, isolation_level=None)
db.execute("PRAGMA wal_autocheckpoint=0")
row = db.execute("select * from g_runs where id='add-1'").fetchone()
cols = [d[1] for d in db.execute("pragma table_info(g_runs)")]
vals = list(row); vals[cols.index('id')] = 'walrun'
db.execute("insert into g_runs values (" + ",".join("?"*len(vals)) + ")", vals)
print("committed", flush=True)
time.sleep(40)
'''], stdout=subprocess.PIPE, text=True)
try:
    line = holder.stdout.readline().strip()
    wal_size = (wd_src / 'apps.sqlite-wal').stat().st_size if (wd_src / 'apps.sqlite-wal').exists() else -1
    record('wal-d: a committed row lives in a non-empty -wal (autocheckpoint off)', line == 'committed' and wal_size > 0, (line, wal_size))
    for name in ('wal-d-rw', 'wal-d-ro'):
        d = SCRATCH / name; d.mkdir(exist_ok=True)
        shutil.copyfile(store_d, d / 'apps.sqlite'); shutil.copyfile(wd_src / 'apps.sqlite-wal', d / 'apps.sqlite-wal')
finally:
    holder.kill(); holder.wait()
rw = SCRATCH / 'wal-d-rw'; h_rw = sha(rw / 'apps.sqlite')
t = trace(rw / 'apps.sqlite', 'walrun', save='d3d-frames-rw-walrun')
record('wal-d rw: the run committed only in the -wal is found (frames are read, not ignored)', t.get('run', {}).get('id') == 'walrun' and t.get('status') == ref['status'], (t.get('status'), t.get('store')))
record('wal-d rw: mode ro and side_files_created == [apps.sqlite-shm], note names it, main file unchanged', t.get('store', {}).get('mode') == 'ro' and t.get('store', {}).get('side_files_created') == ['apps.sqlite-shm'] and any('apps.sqlite-shm' in n for n in t.get('notes', [])) and sha(rw / 'apps.sqlite') == h_rw, t.get('store'))
ro = SCRATCH / 'wal-d-ro'; os.chmod(ro, 0o555)
try:
    listing = sorted(os.listdir(ro)); h_ro = sha(ro / 'apps.sqlite')
    g = trace(ro / 'apps.sqlite', 'add-1', save='d3d-frames-ro-refused', expect=1)
    record('wal-d ro: refused with E_HOST_IO naming uncheckpointed frames / -shm index; nothing created', g.get('diagnostic', {}).get('code') == 'E_HOST_IO' and 'uncheckpointed frames' in g.get('diagnostic', {}).get('message', '') and sorted(os.listdir(ro)) == listing and sha(ro / 'apps.sqlite') == h_ro, (g.get('diagnostic'), os.listdir(ro)))
finally:
    os.chmod(ro, 0o755)
# (e) WAL store with a stale -shm but no live connection: mode ro, no new file
we = SCRATCH / 'wal-e'; store_e = wal_copy(we); (we / 'apps.sqlite-shm').write_bytes(b'\x00' * 32768); (we / 'apps.sqlite-wal').write_bytes(b'')
listing = sorted(os.listdir(we)); h_e = sha(store_e)
t = trace(store_e, 'add-1', save='d3e-wal-stale-shm')
record('wal-e (stale -shm, empty -wal): mode ro, same calls, no file created, store unchanged', t.get('store', {}).get('mode') == 'ro' and 'side_files_created' not in t.get('store', {}) and same_run(t, ref) and sorted(os.listdir(we)) == listing and sha(store_e) == h_e, (t.get('store'), os.listdir(we)))
# (f) rollback store with a hot journal left by a killed writer
wf = SCRATCH / 'hot-journal'; wf.mkdir(exist_ok=True); store_f = wf / 'apps.sqlite'; shutil.copyfile(apps, store_f)
killer = subprocess.Popen([PY, '-c', f'''
import sqlite3, time
db = sqlite3.connect({str(store_f)!r}, isolation_level=None)
db.execute("BEGIN IMMEDIATE")
db.execute("update g_runs set result=NULL where id='add-1'")
db.execute("delete from g_events where run='reserve-1'")
print("dirty", flush=True)
time.sleep(40)
'''], stdout=subprocess.PIPE, text=True)
line = killer.stdout.readline().strip(); killer.kill(); killer.wait()
hot = (wf / 'apps.sqlite-journal').exists()
record('hot-journal: killed writer left apps.sqlite-journal (precondition; if False the case is INCOMPLETE)', line == 'dirty' and hot, (line, os.listdir(wf)))
if hot:
    h_f = sha(store_f); listing = sorted(os.listdir(wf))
    g = trace(store_f, 'add-1', save='d3f-hot-journal')
    print('observation hot-journal:', g.get('status'), g.get('diagnostic'), 'files after:', sorted(os.listdir(wf)))
    record('hot-journal: no traceback; store bytes and listing unchanged (ro connection must not roll back)', '_raw' not in g and sha(store_f) == h_f and sorted(os.listdir(wf)) == listing, (g.get('status'), g.get('diagnostic'), sorted(os.listdir(wf))))

# ================================================================ Reconciliation path (never exercised before)
print('\n## Reconciliation path (copy of uncertain.sqlite)')
from primordial.general_runtime import reconcile, verify_operator_attestation
rdir = SCRATCH / 'recon'; rdir.mkdir(exist_ok=True); rstore = rdir / 'uncertain.sqlite'; shutil.copyfile(unc, rstore)
intent_row = rows(rstore, "select address, identity from g_intents where run='lost'")[0]
addr, intent_body = intent_row[0], json.loads(intent_row[1])
text = 'RECON-OBSERVED-OUTPUT-5150'
receipt = {'receipt_id': 'revalidation-receipt-1', 'intent': intent_body, 'text': text,
           'evidence': {'kind': 'operator-observation', 'authority': 'validator-operator', 'statement': 'observed the provider output by hand', 'observed_output_sha256': digest(text)}}
out = reconcile(str(rstore), 'lost', addr, receipt, verify_receipt=verify_operator_attestation)
record('reconcile(lost) attested via operator attestation', out['status'] == 'attested' and out['provider_verified'] is False, out)
t = trace(rstore, 'lost', save='recon-after-attest-default'); raw = json.dumps(t)
print('observation: status right after reconciliation (no resume yet):', t['status'], '-', t['status_reason'][:120])
record('recon: reconciliation listed with authority_kind operator-attestation / validator-operator / provider_verified false', len(t['reconciliations']) == 1 and t['reconciliations'][0]['authority_kind'] == 'operator-attestation' and t['reconciliations'][0]['authority'] == 'validator-operator' and t['reconciliations'][0]['provider_verified'] is False, t['reconciliations'])
record('recon: reconciliation text hidden by default (sha256 only) and intent_source referenced among artifacts', text not in raw and t['reconciliations'][0]['text'].get('sha256') == digest(text) and t['reconciliations'][0].get('intent_source') in [a['id'] for a in t['artifacts']], t['reconciliations'])
record('recon: the derive now appears as a complete call with the attested artifact; no UNCERTAIN left', t['uncertain'] == [] and [c['op'] for c in t['calls']] == ['remember', 'derive'] and t['calls'][1]['result']['kind'] == 'opaque')
tb = trace(rstore, 'lost', '--show-bodies', save='recon-after-attest-show-bodies')
record('recon --show-bodies: reconciliation text and attested artifact text shown', tb['reconciliations'][0]['text'].get('text') == text and any(a.get('text') == text for a in tb['artifacts']))
p = cli('trace', '--store', rstore, '--run-id', 'lost', save='recon-after-attest-text')
record('recon text view prints a reconciliations section with authority', 'reconciliations (1)' in p.stdout and 'operator-attestation/validator-operator' in p.stdout, p.stdout[-500:])

class ScrutinyAdapter(OfflineProvider):  # same identity as the lane's build_uncertain_store.py adapter so the run can resume
    identity = 'scrutiny-adapter-v1'

    def derive(self, text, **kw):
        return ProviderResult('DERIVED<' + text + '>', {'fixture': True, 'usage': {'tokens': 11}})


resumed = execute_general(program, {'x': 'LOST-INPUT-TEXT alpha'}, str(rstore), 'lost', caps, adapter=ScrutinyAdapter())
record('recon: resumed run completes after attestation', resumed['status'] == 'complete', resumed)
t = trace(rstore, 'lost', save='recon-after-resume-default'); raw = json.dumps(t)
record('recon resumed: status complete/value, calls remember/derive, reconciliation still listed, text hidden', t['status'] == 'complete' and t['outcome'] == 'value' and [c['op'] for c in t['calls']] == ['remember', 'derive'] and len(t['reconciliations']) == 1 and text not in raw and 'LOST-INPUT-TEXT' not in raw, (t['status'], t['outcome'], [c['op'] for c in t['calls']]))
record('recon resumed: run result text equals sha256 of the attested text (artifact_text of the reconciled artifact)', t['run']['result'].get('sha256') == digest(text), t['run']['result'])
rh = sha(rstore)
trace(rstore, 'lost'); trace(rstore, 'lost', '--show-bodies'); trace(rstore, 'lost', '--show-receipts')
record('recon store unchanged by three more traces', sha(rstore) == rh)

# ================================================================ Read-only re-checks on the four stores
print('\n## Read-only')
g = trace(STORES / 'does-not-exist.sqlite', 'add-1', save='ro-missing-store', expect=1)
record('nonexistent store: E_HOST_IO, exit 1, nothing created', g.get('diagnostic', {}).get('code') == 'E_HOST_IO' and not (STORES / 'does-not-exist.sqlite').exists(), g)
g = trace(STORES / 'no-such-dir' / 'x.sqlite', 'add-1', save='ro-missing-dir', expect=1)
record('store in nonexistent directory: E_HOST_IO, directory not created', g.get('diagnostic', {}).get('code') == 'E_HOST_IO' and not (STORES / 'no-such-dir').exists(), g)
g = trace(apps, "nope' OR 1=1 --", save='ro-injection-run-id', expect=1)
record('injection-shaped run id: E_RUN_MISSING', g.get('diagnostic', {}).get('code') == 'E_RUN_MISSING', g)
after = {str(p): sha(p) for p in (apps, unc, foreign, legacy)}
record('all four stores byte-identical after every probe', after == before, {k: (before[k][:12], after[k][:12]) for k in before if before[k] != after[k]})
record('stores directory listing unchanged (no -wal/-shm/-journal, no new file)', sorted(os.listdir(STORES)) == listing_before, os.listdir(STORES))
(OUT / 'store-hashes-after.txt').write_text('\n'.join(f'{v}  {Path(k).name}' for k, v in after.items()) + '\n')
(OUT / 'revalidation-results.json').write_text(json.dumps(checks, indent=1))
n_pass = sum(c['verdict'] == 'PASS' for c in checks)
print(f'\n{n_pass} PASS, {len(checks) - n_pass} FAIL of {len(checks)}')
