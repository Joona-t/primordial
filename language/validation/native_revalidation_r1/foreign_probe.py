"""Fresh registry2 foreign-transport probe on rustc 1.99.1: an explicitly registered external Python endpoint and a
validator-run loopback HTTP endpoint (which sends Content-Type: application/json, the omission that misled the surface
audit's first fixture). Both paused-journal replay directions per transport, revoked grant, revision identity, native
registry1 refusal before store creation, reference registry1 preserved and v1/v2 identity mismatch without rewrite,
dropped HTTP response -> uncertain with exactly one request and no retry on either engine, no redirect following.
Native runs use PATH=/nonexistent, so the native HTTP transport cannot be a Python broker."""
import sys; sys.path.insert(0, __import__('os').path.expanduser('~/Documents/primordial/language/validation/native_revalidation_r1'))
from common import *
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
fdir = TMP/'foreign'; fdir.mkdir(exist_ok=True)
seen = []
class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        seen.append(self.requestline.split(' ')[1])
        payload = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if self.path.startswith('/drop'): self.close_connection = True; return
        if self.path.startswith('/redirect'):
            self.send_response(302); self.send_header('Location', '/forbidden'); self.end_headers(); return
        raw = json.dumps({'value': 'echo:' + payload['arguments'][0]}).encode()
        self.send_response(200); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def log_message(self, *a): pass
server = ThreadingHTTPServer(('127.0.0.1', 0), Handler); thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
port = server.server_port
script = fdir/'endpoint.py'; script.write_text('import json,sys\nr=json.load(sys.stdin)\nprint(json.dumps({"value":"echo:"+r["arguments"][0]}))\n')
base = {'name': 'foreign_transform', 'params': ['Text'], 'result': 'Text', 'revision': 'validator-r1'}
entries = {'python': dict(base, transport='python', argv=[PY, str(script)]),
           'http': dict(base, transport='http', url=f'http://127.0.0.1:{port}/a/../b/%2F?q=%2f&q=2')}
registry = fdir/'registry.json'; caps = fdir/'caps.json'
def grant(on=True): caps.write_text(json.dumps({'grants': {'foreign.call': ['foreign_transform']} if on else {}}))
def setreg(entry, v2=True): registry.write_text(json.dumps({'abi': 'primordial-foreign-1', **({'registry': 'primordial-registry-2'} if v2 else {}), 'entries': [entry]}))
grant(); setreg(entries['python'])
src = fdir/'foreign.prm'; src.write_text('module foreign;\ntask main(text: Text) -> Text effects [foreign.call] { let x = foreign_transform(text); let stop = checkpoint(); return x; }\n')
fbin = fdir/'foreign-bin'
r = command([PY, '-m', 'primordial', 'compile', src, '--foreign-registry', registry, '--output', fbin, '--emit-rust', OUT/'build/foreign.rs', '--emit-ir', OUT/'build/foreign.ir.json', '--json'])
check('foreign/compiled', r.get('status'), 'compiled')
def call(db, engine='native', rid='same', text='é🜂 validator'):
    args = ([fbin] if engine == 'native' else [PY, '-m', 'primordial', 'run', src]) + ['--entry', 'main', '--inputs', json.dumps({'text': text}, ensure_ascii=False), '--store', db, '--run-id', rid, '--foreign-registry', registry, '--capabilities', caps, '--max-calls', '1', '--json']
    return command(args, native=(engine == 'native'))
try:
    for kind, entry in entries.items():
        setreg(entry)
        for first, second in (('native', 'reference'), ('reference', 'native')):
            db = fdir/f'{kind}-{first}-first.sqlite'
            check(f'foreign/{kind}/{first}-first/pause', call(db, first).get('status'), 'paused')
            check(f'foreign/{kind}/{first}-first/resume_other_engine', val(call(db, second)), 'echo:é🜂 validator')
            check(f'foreign/{kind}/{first}-first/replay_first_engine', val(call(db, first)), 'echo:é🜂 validator')
            check(f'foreign/{kind}/{first}-first/one_intent', rows(db, 'select count(*) from g_intents'), [(1,)])
            check(f'foreign/{kind}/{first}-first/one_receipt', rows(db, 'select count(*) from g_provider_receipts'), [(1,)])
            grant(False); check(f'foreign/{kind}/{first}-first/revoked_grant_blocks_replay', val(call(db, second)), 'E_PERMISSION'); grant()
            setreg(dict(entry, revision='other')); check(f'foreign/{kind}/{first}-first/changed_revision_is_identity_mismatch', val(call(db, first)), 'E_RUN_MISMATCH'); setreg(entry)
            check(f'foreign/{kind}/{first}-first/intent_count_unchanged_after_rejections', rows(db, 'select count(*) from g_intents'), [(1,)])
    check('foreign/http/exact_raw_path_and_query_sent_twice_only', seen, ['/a/../b/%2F?q=%2f&q=2'] * 2)
    # registry1: native refuses before any store exists; reference keeps registry1; switching to v2 is an identity change, not a rewrite
    setreg(entries['python'], v2=False)
    db = fdir/'registry1-native.sqlite'; check('foreign/registry1/native_refuses', val(call(db)), 'E_FOREIGN_VERSION'); check('foreign/registry1/native_no_store_created', db.exists(), False)
    db = fdir/'registry1-reference.sqlite'; check('foreign/registry1/reference_pauses', call(db, 'reference').get('status'), 'paused')
    before = rows(db, 'select * from g_intents'); setreg(entries['python'])
    check('foreign/registry1/v2_resume_of_v1_journal_is_identity_mismatch', val(call(db)), 'E_RUN_MISMATCH')
    check('foreign/registry1/v2_resume_of_v1_journal_reference_too', val(call(db, 'reference')), 'E_RUN_MISMATCH')
    check('foreign/registry1/journal_not_rewritten', rows(db, 'select * from g_intents'), before)
    # dropped response / redirect: exactly one request, uncertainty retained on both engines, no retry, no redirect following
    for route in ('drop', 'redirect'):
        setreg(dict(entries['http'], url=f'http://127.0.0.1:{port}/{route}')); db = fdir/f'http-{route}.sqlite'; n = len(seen)
        check(f'foreign/http/{route}/native_uncertain', val(call(db)), 'E_EFFECT_UNCERTAIN'); check(f'foreign/http/{route}/one_request', len(seen) - n, 1)
        check(f'foreign/http/{route}/reference_replay_uncertain_no_retry', val(call(db, 'reference')), 'E_EFFECT_UNCERTAIN'); check(f'foreign/http/{route}/still_one_request', len(seen) - n, 1)
        check(f'foreign/http/{route}/native_replay_uncertain_no_retry', val(call(db)), 'E_EFFECT_UNCERTAIN'); check(f'foreign/http/{route}/still_one_request_2', len(seen) - n, 1)
        check(f'foreign/http/{route}/intent_persisted_once', rows(db, 'select count(*) from g_intents'), [(1,)])
    check('foreign/http/no_redirect_followed', '/forbidden' in seen, False)
    # a registry entry with a scope the program did not declare, and a program calling an unregistered foreign name, never compile
    setreg(dict(entries['python'], name='foreign_other'))
    r = command([PY, '-m', 'primordial', 'compile', src, '--foreign-registry', registry, '--output', fdir/'never', '--json'])
    check('foreign/unregistered_name_rejected_at_compile', isinstance(val(r), str) and val(r).startswith('E_'), True); checks[-1]['observed_code'] = val(r)
    check('foreign/unregistered_name_no_binary', (fdir/'never').exists(), False)
    setreg(entries['python'])
finally:
    server.shutdown(); server.server_close(); thread.join(); (OUT/'foreign-http-observations.json').write_text(json.dumps(seen, indent=1)); save('foreign-checks')
