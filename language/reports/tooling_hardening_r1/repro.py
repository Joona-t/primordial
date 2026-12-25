"""Reproduce the four open defects for lane tooling_hardening_r1 through the real CLI (and the library where
no CLI path reaches the site). Usage: repro.py <python> <label>. Writes <label>.json and <label>.log beside this
script and copies them (home path replaced by ~) into language/reports/tooling_hardening_r1/."""
import json, os, shutil, sqlite3, subprocess, sys, tempfile
from pathlib import Path
PY, LABEL = sys.argv[1], sys.argv[2]
HOME = os.path.expanduser('~')
REPO = Path(HOME) / 'Documents/primordial'; LANG = REPO / 'language'
LEAN = os.environ.get('PRIMORDIAL_LEAN', '/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean')
WORK = Path('/private/tmp/tooling_hardening_r1') / LABEL
if WORK.exists(): shutil.rmtree(WORK)
WORK.mkdir(parents=True)
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME', 'LEAN_PATH', 'LEAN_SRC_PATH'}}
ENV['PYTHONPATH'] = str(LANG)
results, log = {}, []

def cli(*args, cwd=None, env=None, timeout=180):
    p = subprocess.run([PY, '-m', 'primordial', *args], cwd=cwd or WORK, env=env or ENV, capture_output=True, text=True, timeout=timeout)
    try: body = json.loads(p.stdout)
    except ValueError: body = None
    code = (body or {}).get('diagnostic', {}).get('code') if isinstance(body, dict) else None
    status = (body or {}).get('status') if isinstance(body, dict) else None
    traceback = 'Traceback' in p.stderr
    last = p.stderr.strip().splitlines()[-1] if p.stderr.strip() else ''
    return {'exit': p.returncode, 'code': code, 'status': status, 'traceback': traceback, 'stderr_last': last[:300], 'stdout_head': p.stdout[:300]}

def record(section, name, outcome):
    results.setdefault(section, {})[name] = outcome
    log.append(f'{section:>10} {name:<44} exit={outcome.get("exit")} code={outcome.get("code")} status={outcome.get("status")} traceback={outcome.get("traceback")} {outcome.get("stderr_last","")[:160]}')
    print(log[-1])

def loop(path):
    path = Path(path)
    if path.exists() or path.is_symlink(): path.unlink()
    path.symlink_to(path.name)
    return path

# ---------------------------------------------------------------- (1) D3: unused binders in generated Lean
root = WORK / 'd3root'; root.mkdir()
(root / 'u.prm').write_text('''module u;
fn lazy(x: I64) -> Bool { return false && x + 1 == 0; }
fn ignore(a: I64, b: I64) -> I64 { return a; }
fn k(a: I64, b: I64) -> I64 { return a; }
fn via_k(x: I64) -> I64 { return k(x, 1); }
fn unused_let(x: I64) -> I64 { let dead = x * 2; return x; }
fn const_fn(x: I64) -> I64 { return 5; }
fn fine(x: I64) -> I64 { return x + 1; }
''')
S = 'primordial-contract-1'
cases = {
 'constant_expected_term': {'schema': S, 'entry': 'fine', 'inputs': {'x': {}}, 'output': {}, 'expected': 2, 'proof': {'kind': 'finite', 'domains': {'x': [1]}}},
 'lazy_and_constant_false': {'schema': S, 'entry': 'lazy', 'inputs': {'x': {}}, 'output': {}, 'expected': False, 'proof': {'kind': 'finite', 'domains': {'x': [9223372036854775807, 0]}}},
 'entry_unused_parameter': {'schema': S, 'entry': 'ignore', 'inputs': {'a': {}, 'b': {}}, 'output': {}, 'expected': {'input': 'a'}, 'proof': {'kind': 'finite', 'domains': {'a': [1, 2], 'b': [0]}}},
 'callee_unused_parameter': {'schema': S, 'entry': 'via_k', 'inputs': {'x': {}}, 'output': {}, 'expected': {'input': 'x'}, 'proof': {'kind': 'finite', 'domains': {'x': [1, 2]}}},
 'unused_let_binding': {'schema': S, 'entry': 'unused_let', 'inputs': {'x': {}}, 'output': {}, 'expected': {'input': 'x'}, 'proof': {'kind': 'finite', 'domains': {'x': [1, 2]}}},
 'constant_function_body': {'schema': S, 'entry': 'const_fn', 'inputs': {'x': {}}, 'output': {}, 'expected': 5, 'proof': {'kind': 'finite', 'domains': {'x': [1]}}},
 'control_all_used': {'schema': S, 'entry': 'fine', 'inputs': {'x': {}}, 'output': {}, 'expected': {'op': 'add', 'args': [{'input': 'x'}, 1]}, 'proof': {'kind': 'finite', 'domains': {'x': [1, 2]}}},
 # wrong spec / wrong code must stay rejected whatever the fix does to the linter
 'WRONG_entry_unused_param_wrong_spec': {'schema': S, 'entry': 'ignore', 'inputs': {'a': {}, 'b': {}}, 'output': {}, 'expected': {'input': 'b'}, 'proof': {'kind': 'finite', 'domains': {'a': [1, 2], 'b': [0]}}},
 'WRONG_constant_function_wrong_value': {'schema': S, 'entry': 'const_fn', 'inputs': {'x': {}}, 'output': {}, 'expected': 6, 'proof': {'kind': 'finite', 'domains': {'x': [1]}}},
 'WRONG_constant_expected_wrong_value': {'schema': S, 'entry': 'fine', 'inputs': {'x': {}}, 'output': {}, 'expected': 3, 'proof': {'kind': 'finite', 'domains': {'x': [1]}}},
}
for name, spec in cases.items():
    sp = root / (name + '.json'); sp.write_text(json.dumps(spec))
    record('d3', name, cli('contract', 'prove', str(root / 'u.prm'), '--root', str(root), '--spec', str(sp), '--lean', LEAN, '--json'))

# ---------------------------------------------------------------- (2) trace: wrong-type identity, reconciled status, vendor headers
stores = WORK / 'stores'; stores.mkdir()
apps = stores / 'apps.sqlite'
fixtures = LANG / 'apps/fixtures'
record('trace', 'lock inventory.prm', cli('lock', str(LANG / 'apps/inventory.prm'), '--root', str(LANG / 'apps'), '--output', str(stores / 'inventory.lock'), '--json'))
LOCK = ['--lock', str(stores / 'inventory.lock')]
r = cli('run', str(LANG / 'apps/inventory.prm'), *LOCK, '--input-file', str(fixtures / 'inventory-add.json'), '--store', str(apps), '--run-id', 'add-1', '--capabilities', str(fixtures / 'capabilities.json'), '--json')
record('trace', 'build apps store', r)
for label, value in (('identity_str', '"s"'), ('identity_list', '[]'), ('identity_int', '7')):
    copy = stores / f'apps-{label}.sqlite'; shutil.copyfile(apps, copy)
    db = sqlite3.connect(str(copy)); db.execute('UPDATE g_runs SET identity=? WHERE id=?', (value, 'add-1')); db.commit(); db.close()
    record('trace', f'g_runs.identity={value}', cli('trace', '--store', str(copy), '--run-id', 'add-1', '--json'))
# uncertain run + attested reconciliation + intent identity tamper, built with the lane interpreter
builder = r'''
import json, sys, sqlite3
sys.path.insert(0, %r)
from primordial.frontend import Diagnostic
from primordial.general import check_source
from primordial.general_runtime import execute_general, runtime_intrinsics, Capabilities
from primordial.providers import OfflineProvider, ProviderResult
class Vendor(OfflineProvider):
    identity = 'tooling-hardening-vendor-v1'
    def derive(self, text, **kw):
        return ProviderResult(text.upper(), {'fixture': True, 'usage': {'tokens': 2},
            'headers': {'x-goog-api-key': 'TH-GOOG-1', 'Ocp-Apim-Subscription-Key': 'TH-OCP-2', 'anthropic-api-key': 'TH-ANTH-3',
                        'openai-api-key': 'TH-OAI-4', 'X-Auth-Token': 'TH-XAUTH-5', 'api key': 'TH-SPACE-6', 'token ': 'TH-TRAIL-7',
                        'X-Amz-Security-Token': 'TH-AMZ-8', 'Content-Type': 'application/json'},
            'apiKey': 'TH-CAMEL-9', 'API_KEY': 'TH-UPPER-10', 'signature': 'TH-SIG-11', 'note': 'see https://p.invalid/x?token=TH-URL-12 later'})
src = 'module main; task main(x: Text) -> Text effects [store.write,store.read,model.call] { let a=remember(x); let b=derive(a); return artifact_text(b); }'
program = check_source(src, intrinsics=runtime_intrinsics())
grants = Capabilities.unrestricted_names(['store.write', 'store.read', 'model.call'])
store = %r
def lose(phase, address):
    if phase == 'after_response': raise RuntimeError('simulated receipt loss')
try:
    execute_general(program, {'x': 'hello'}, store, 'lost', grants, adapter=Vendor(), fault=lose); print('NO-UNCERTAIN')
except Diagnostic as exc: print(exc.code)
execute_general(program, {'x': 'leaky'}, store, 'leaky', grants, adapter=Vendor())
db = sqlite3.connect(store)
address, identity = db.execute("select address, identity from g_intents where run='lost'").fetchone()
print(json.dumps({'address': address, 'identity': json.loads(identity)}))
'''
unc = stores / 'uncertain.sqlite'
p = subprocess.run([PY, '-c', builder % (str(LANG), str(unc))], capture_output=True, text=True, env=ENV, timeout=120)
print(p.stdout, p.stderr[-500:])
lines = p.stdout.strip().splitlines()
intent_row = json.loads(lines[-1])
record('trace', 'leaky vendor headers (default view)', cli('trace', '--store', str(unc), '--run-id', 'leaky', '--json'))
leak_json = subprocess.run([PY, '-m', 'primordial', 'trace', '--store', str(unc), '--run-id', 'leaky', '--json'], capture_output=True, text=True, env=ENV).stdout
visible = [m for m in ('TH-GOOG-1', 'TH-OCP-2', 'TH-ANTH-3', 'TH-OAI-4', 'TH-XAUTH-5', 'TH-SPACE-6', 'TH-TRAIL-7', 'TH-AMZ-8', 'TH-CAMEL-9', 'TH-UPPER-10', 'TH-SIG-11', 'TH-URL-12') if m in leak_json]
results.setdefault('trace', {})['vendor_markers_visible_by_default'] = visible
log.append(f'     trace vendor markers visible by default: {visible}'); print(log[-1])
# wrong-type intent identity
for label, value in (('intent_identity_str', '"s"'), ('intent_identity_list', '[]')):
    copy = stores / f'uncertain-{label}.sqlite'; shutil.copyfile(unc, copy)
    db = sqlite3.connect(str(copy)); db.execute("UPDATE g_intents SET identity=? WHERE run='lost'", (value,)); db.commit(); db.close()
    record('trace', f'g_intents.identity={value}', cli('trace', '--store', str(copy), '--run-id', 'lost', '--json'))
# reconcile with an operator attestation through the real CLI, then trace before any resume
import hashlib
text = 'HELLO'
receipt = {'receipt_id': 'th-attest-1', 'intent': intent_row['identity'], 'text': text,
           'evidence': {'kind': 'operator-observation', 'authority': 'tooling-hardening-operator', 'statement': 'observed the provider output on the console',
                        'observed_output_sha256': hashlib.sha256(text.encode()).hexdigest()}}
rp = stores / 'receipt.json'; rp.write_text(json.dumps(receipt))
record('trace', 'reconcile --attest', cli('reconcile', '--store', str(unc), '--run-id', 'lost', '--address', intent_row['address'], '--receipt', str(rp), '--attest', '--json'))
after = cli('trace', '--store', str(unc), '--run-id', 'lost', '--json'); record('trace', 'trace after attest, before resume', after)
results['trace']['status_after_attest'] = json.loads(subprocess.run([PY, '-m', 'primordial', 'trace', '--store', str(unc), '--run-id', 'lost', '--json'], capture_output=True, text=True, env=ENV).stdout).get('status')
log.append(f"     trace status after attest before resume: {results['trace']['status_after_attest']}"); print(log[-1])

# ---------------------------------------------------------------- (3) symlink loops: contracts, providers, interop
cr = WORK / 'croot'; cr.mkdir()
(cr / 'example.prm').write_text('module example; fn main(x: I64) -> I64 { return x; }')
spec = {'schema': S, 'entry': 'main', 'inputs': {'x': {'min': 0, 'max': 9}}, 'output': {'min': 0, 'max': 9}, 'expected': {'input': 'x'}}
(cr / 'contract.json').write_text(json.dumps(spec))
auth = WORK / 'authority'
record('contracts', 'init-authority', cli('contract', 'init-authority', '--authority-dir', str(auth), '--json'))
common = ['--root', str(cr), '--spec', str(cr / 'contract.json'), '--authority-dir', str(auth), '--approval-name', 'v1', '--json']
record('contracts', 'approve (control)', cli('contract', 'approve', str(cr / 'example.prm'), *common))
L = loop(WORK / 'loop')
def ap(name, source=None, root_=None, spec_=None, auth_=None):
    return cli('contract', 'approve', str(source or cr / 'example.prm'), '--root', str(root_ or cr), '--spec', str(spec_ or cr / 'contract.json'), '--authority-dir', str(auth_ or auth), '--approval-name', name, '--json')
record('contracts', 'approve source=loop', ap('v2', source=L))
record('contracts', 'approve --root loop', ap('v3', root_=L))
record('contracts', 'approve --spec loop', ap('v4', spec_=L))
record('contracts', 'approve --authority-dir loop', cli('contract', 'approve', str(cr / 'example.prm'), '--root', str(cr), '--spec', str(cr / 'contract.json'), '--authority-dir', str(L), '--approval-name', 'v5', '--json'))
record('contracts', 'check --lean loop (proof spec)', cli('contract', 'prove', str(root / 'u.prm'), '--root', str(root), '--spec', str(root / 'control_all_used.json'), '--lean', str(L), '--json'))
record('contracts', 'check (control)', cli('contract', 'check', str(cr / 'example.prm'), *common, '--inputs', '{"x":3}'))
# providers: no CLI path reaches claude(executable=...) with a path; the library site is the hazard
pr = subprocess.run([PY, '-c', 'import sys; sys.path.insert(0, %r)\nfrom primordial.providers import LocalCLIProvider\ntry:\n LocalCLIProvider.claude(%r)\nexcept BaseException as e: print(type(e).__name__, e)' % (str(LANG), str(L))], capture_output=True, text=True, env=ENV)
record('providers', 'LocalCLIProvider.claude(executable=loop)', {'exit': pr.returncode, 'code': None, 'status': pr.stdout.strip()[:120], 'traceback': 'Traceback' in pr.stderr, 'stderr_last': pr.stderr.strip().splitlines()[-1][:200] if pr.stderr.strip() else ''})
bindir = WORK / 'bin'; bindir.mkdir(); loop(bindir / 'claude')
env2 = dict(ENV, PATH=str(bindir))
record('providers', 'run --provider claude, PATH has only a loop claude', cli('run', str(LANG / 'apps/inventory.prm'), *LOCK, '--input-file', str(fixtures / 'inventory-add.json'), '--store', str(stores / 'prov.sqlite'), '--run-id', 'p-1', '--capabilities', str(fixtures / 'capabilities.json'), '--provider', 'claude', '--json', env=env2))
# interop through check --foreign-registry
ir = WORK / 'interop'; ir.mkdir()
(ir / 'main.prm').write_text('module main; task main(input: Text) -> Text effects [foreign.call] { return foreign_echo(input); }')
fixture = LANG / 'tests/fixtures/interop/python_endpoint.py'
def reg(path, **entry):
    body = {'abi': 'primordial-foreign-1', 'entries': [{'name': 'foreign_echo', 'params': ['Text'], 'result': 'Text', 'revision': 'th-v1', 'transport': 'python', **entry}]}
    Path(path).write_text(json.dumps(body)); return str(path)
good = reg(ir / 'good.json', argv=[PY, str(fixture), str(ir / 'marker')])
record('interop', 'lock main.prm', cli('lock', str(ir / 'main.prm'), '--foreign-registry', good, '--output', str(ir / 'main.lock'), '--json'))
ILOCK = ['--lock', str(ir / 'main.lock')]
record('interop', 'check registry (control)', cli('check', str(ir / 'main.prm'), '--foreign-registry', good, '--json'))
record('interop', 'dependency = loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'dep.json', argv=[PY, str(fixture), str(ir / 'marker')], dependencies=[str(L)]), '--json'))
lp = loop(ir / 'script.py')
record('interop', 'direct script = loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'script.json', argv=[PY, str(lp), str(ir / 'marker')]), '--json'))
record('interop', 'argv[0] = loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'argv0.json', argv=[str(L), str(fixture)]), '--json'))
# verify_files: register a real dependency then replace it by a loop before a run invokes the endpoint
dep = ir / 'dep.txt'; dep.write_text('x')
vf = reg(ir / 'vf.json', argv=[PY, str(fixture), str(ir / 'marker')], dependencies=[str(dep)])
record('interop', 'run with registered dependency (control)', cli('run', str(ir / 'main.prm'), *ILOCK, '--foreign-registry', vf, '--inputs', '{"input":"a"}', '--store', str(ir / 's.sqlite'), '--run-id', 'r1', '--allow', 'foreign.call', '--json'))
dep.unlink(); loop(dep)
record('interop', 'run after dependency became a loop', cli('run', str(ir / 'main.prm'), *ILOCK, '--foreign-registry', vf, '--inputs', '{"input":"b"}', '--store', str(ir / 's.sqlite'), '--run-id', 'r2', '--allow', 'foreign.call', '--json'))

vf_lib = r'''
import sys, json; sys.path.insert(0, %r)
from pathlib import Path
from primordial.interop import Registry
from primordial.frontend import Diagnostic
dep = Path(%r); dep.unlink(missing_ok=True); dep.write_text("x")
registry = Registry(json.loads(Path(%r).read_text())['entries'])
dep.unlink(); dep.symlink_to(dep.name)
try: registry.endpoints['foreign_echo'].verify_files(); print('ACCEPTED')
except Diagnostic as e: print(e.code)
'''
pr = subprocess.run([PY, '-c', vf_lib % (str(LANG), str(dep), vf)], capture_output=True, text=True, env=ENV)
record('interop', 'verify_files after dependency became a loop (library)', {'exit': pr.returncode, 'code': pr.stdout.strip()[:60], 'status': None, 'traceback': 'Traceback' in pr.stderr, 'stderr_last': pr.stderr.strip().splitlines()[-1][:200] if pr.stderr.strip() else ''})

# ---------------------------------------------------------------- (4) LSP: loop document URI and loop root
def frame(v):
    body = json.dumps(v).encode(); return f'Content-Length: {len(body)}\r\n\r\n'.encode() + body
def req(method, params=None, ident=None):
    d = {'jsonrpc': '2.0', 'method': method, 'params': params or {}}
    if ident is not None: d['id'] = ident
    return d
lsp_root = WORK / 'lsp'; lsp_root.mkdir()
ok_doc = lsp_root / 'main.prm'; ok_doc.write_text('module main; fn main(x: I64) -> I64 { return x; }')
ldoc = loop(lsp_root / 'loop.prm')
def lsp_session(messages, root):
    p = subprocess.run([PY, '-m', 'primordial', 'lsp', '--root', str(root)], input=b''.join(frame(m) for m in messages), capture_output=True, env=ENV, timeout=30)
    replies = [l for l in p.stdout.decode('utf-8', 'replace').split('\r\n\r\n') if l.startswith('{')]
    return {'exit': p.returncode, 'code': None, 'status': f'{len(replies)} replies', 'traceback': b'Traceback' in p.stderr, 'stderr_last': p.stderr.decode('utf-8', 'replace').strip().splitlines()[-1][:200] if p.stderr.strip() else '', 'stdout_head': p.stdout.decode('utf-8','replace')[-400:]}
record('lsp', 'didOpen loop document then shutdown', lsp_session([req('initialize', {'rootUri': lsp_root.as_uri()}, 1), req('initialized'),
    req('textDocument/didOpen', {'textDocument': {'uri': ldoc.as_uri(), 'version': 1, 'languageId': 'primordial', 'text': 'module loop;'}}),
    req('textDocument/hover', {'textDocument': {'uri': ok_doc.as_uri()}, 'position': {'line': 0, 'character': 0}}, 2), req('shutdown', {}, 3), req('exit')], lsp_root))
record('lsp', 'hover on loop uri (never opened)', lsp_session([req('initialize', {'rootUri': lsp_root.as_uri()}, 1), req('initialized'),
    req('textDocument/hover', {'textDocument': {'uri': ldoc.as_uri()}, 'position': {'line': 0, 'character': 0}}, 2), req('shutdown', {}, 3), req('exit')], lsp_root))
record('lsp', 'initialize with loop rootUri (no --root)', (lambda p: {'exit': p.returncode, 'code': None, 'status': '', 'traceback': b'Traceback' in p.stderr, 'stderr_last': p.stderr.decode('utf-8','replace').strip().splitlines()[-1][:200] if p.stderr.strip() else '', 'stdout_head': p.stdout.decode('utf-8','replace')[-300:]})(
    subprocess.run([PY, '-m', 'primordial', 'lsp'], input=b''.join(frame(m) for m in [req('initialize', {'rootUri': L.as_uri()}, 1), req('shutdown', {}, 2), req('exit')]), capture_output=True, env=ENV, timeout=30)))
record('lsp', 'lsp --root loop, didOpen ok doc', lsp_session([req('initialize', {}, 1), req('initialized'),
    req('textDocument/didOpen', {'textDocument': {'uri': ok_doc.as_uri(), 'version': 1, 'languageId': 'primordial', 'text': ok_doc.read_text()}}), req('shutdown', {}, 2), req('exit')], L))

results['interpreter'] = subprocess.run([PY, '--version'], capture_output=True, text=True).stdout.strip()
out = Path(__file__).parent
(out / f'{LABEL}.json').write_text(json.dumps(results, indent=1).replace(HOME, '~'))
(out / f'{LABEL}.log').write_text('\n'.join(log).replace(HOME, '~') + '\n')
dest = LANG / 'reports/tooling_hardening_r1'
shutil.copyfile(out / f'{LABEL}.json', dest / f'{LABEL}.json'); shutil.copyfile(out / f'{LABEL}.log', dest / f'{LABEL}.log')
print('written', dest / f'{LABEL}.log')
