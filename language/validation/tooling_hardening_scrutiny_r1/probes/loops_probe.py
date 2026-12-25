"""Symlink-loop probe at every interop / provider / contracts-adjacent / LSP path site reachable through the real CLI
(plus the library sites no CLI reaches), for lane tooling_hardening_scrutiny_r1. Run under each interpreter:

    loops_probe.py <python> <label>

Every case records exit code, diagnostic code (JSON) or stderr head (text), and whether a Python traceback appeared.
A traceback is never acceptable. Expected codes are the ones the receipt claims; mismatches are reported, not hidden.
"""
import errno
import io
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
FIXTURE = LANG / 'tests/fixtures/interop/python_endpoint.py'
WORK = Path('/private/tmp/tooling_hardening_scrutiny_r1/loops') / LABEL
if WORK.exists():
    shutil.rmtree(WORK)
WORK.mkdir(parents=True)
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
ENV['PYTHONPATH'] = str(LANG)
results = {'interpreter': subprocess.run([PY, '--version'], capture_output=True, text=True).stdout.strip(), 'cases': []}
log = []


def say(line):
    log.append(line)
    print(line, flush=True)


def record(area, name, outcome, expect_codes, lane_owned=True):
    ok = (not outcome['traceback']) and outcome['exit'] != 0 and (outcome['code'] in expect_codes if expect_codes else True)
    outcome.update(area=area, name=name, expected=sorted(expect_codes) if expect_codes else None, ok=ok, lane_owned=lane_owned)
    results['cases'].append(outcome)
    say(f"{'PASS' if ok else 'FAIL'}  [{area}] {name}: exit={outcome['exit']} code={outcome['code']} traceback={outcome['traceback']} {outcome['stderr_tail'][:140]}" + ('' if lane_owned else '  (outside the lane files; observation)'))


def cli(*args, env=None, cwd=None, inp=None, timeout=120):
    p = subprocess.run([PY, '-m', 'primordial', *args], cwd=str(cwd or WORK), env=env or ENV, capture_output=True, timeout=timeout, input=inp)
    stdout = p.stdout.decode('utf-8', 'replace')
    stderr = p.stderr.decode('utf-8', 'replace')
    try:
        body = json.loads(stdout)
    except ValueError:
        body = None
    code = (body or {}).get('diagnostic', {}).get('code') if isinstance(body, dict) else None
    if code is None and stderr.startswith('E_'):
        code = stderr.split(' ')[0]
    return {'exit': p.returncode, 'code': code, 'status': (body or {}).get('status') if isinstance(body, dict) else None,
            'traceback': 'Traceback' in stderr, 'stderr_tail': stderr.strip()[-300:], 'stdout_head': stdout[:300]}


def loop(path):
    path = Path(path)
    if path.exists() or path.is_symlink():
        path.unlink()
    path.symlink_to(path.name)
    return path


L = loop(WORK / 'loop')
LD = loop(WORK / 'loopdir')
inv = str(APPS / 'inventory.prm')
lock = WORK / 'inventory.lock'
cli('lock', inv, '--root', str(APPS), '--output', str(lock), '--json')
LOCK = ['--lock', str(lock)]
CAPS = ['--capabilities', str(FIX / 'capabilities.json')]

# ------------------------------------------------------------------ providers
lib = subprocess.run([PY, '-c', f"import sys; sys.path.insert(0, {str(LANG)!r})\nfrom primordial.providers import LocalCLIProvider\ntry:\n    LocalCLIProvider.claude({str(L)!r})\nexcept BaseException as e:\n    print(type(e).__name__, getattr(e, 'errno', None), e)"], capture_output=True, text=True, env=ENV)
is_eloop = lib.stdout.startswith('OSError') and str(errno.ELOOP) in lib.stdout
results['cases'].append({'area': 'providers', 'name': 'library LocalCLIProvider.claude(executable=loop)', 'exit': lib.returncode, 'code': lib.stdout.strip()[:80], 'traceback': 'Traceback' in lib.stderr, 'stderr_tail': lib.stderr[-200:], 'ok': is_eloop, 'expected': ['OSError ELOOP'], 'lane_owned': True})
say(f"{'PASS' if is_eloop else 'FAIL'}  [providers] library claude(executable=loop): {lib.stdout.strip()[:100]}")
bindir = WORK / 'bin'
bindir.mkdir()
loop(bindir / 'claude')
env_loop = dict(ENV, PATH=str(bindir))
r = cli('run', inv, *LOCK, '--input-file', str(FIX / 'inventory-add.json'), '--store', str(WORK / 'p1.sqlite'), '--run-id', 'p-1', *CAPS, '--provider', 'claude', '--json', env=env_loop)
record('providers', 'run --provider claude, PATH holds only a self-loop `claude`', r, {'E_PROVIDER_CONFIG'})
results['cases'][-1]['store_created'] = (WORK / 'p1.sqlite').exists()
env_loopdir = dict(ENV, PATH=str(LD))
r = cli('run', inv, *LOCK, '--input-file', str(FIX / 'inventory-add.json'), '--store', str(WORK / 'p2.sqlite'), '--run-id', 'p-2', *CAPS, '--provider', 'claude', '--json', env=env_loopdir)
record('providers', 'run --provider claude, PATH is itself a loop directory', r, {'E_PROVIDER_CONFIG'})
bindir2 = WORK / 'bin2'
bindir2.mkdir()
(bindir2 / 'claude').symlink_to(L)
r = cli('run', inv, *LOCK, '--input-file', str(FIX / 'inventory-add.json'), '--store', str(WORK / 'p3.sqlite'), '--run-id', 'p-3', *CAPS, '--provider', 'claude', '--json', env=dict(ENV, PATH=str(bindir2)))
record('providers', 'run --provider claude, PATH `claude` is a symlink into a loop', r, {'E_PROVIDER_CONFIG'})
check_no_store = not any((WORK / f'p{i}.sqlite').exists() for i in (1, 2, 3))
say(f"{'PASS' if check_no_store else 'FAIL'}  [providers] no store created by the refused provider runs")
results['cases'].append({'area': 'providers', 'name': 'no store created by the refused provider runs', 'ok': check_no_store, 'exit': None, 'code': None, 'traceback': False, 'stderr_tail': '', 'expected': None, 'lane_owned': True})

# ------------------------------------------------------------------ interop
ir = WORK / 'interop'
ir.mkdir()
(ir / 'main.prm').write_text('module main; task main(input: Text) -> Text effects [foreign.call] { return foreign_echo(input); }')
marker = ir / 'marker'


def reg(path, **entry):
    body = {'abi': 'primordial-foreign-1', 'entries': [{'name': 'foreign_echo', 'params': ['Text'], 'result': 'Text', 'revision': 'scr-v1', **entry}]}
    Path(path).write_text(json.dumps(body))
    return str(path)


good = reg(ir / 'good.json', transport='python', argv=[PY, str(FIXTURE), str(marker)])
r = cli('check', str(ir / 'main.prm'), '--foreign-registry', good, '--json')
say(f"control check with a good registry: exit={r['exit']} status={r['status']}")
r = cli('check', str(ir / 'main.prm'), '--foreign-registry', str(L), '--json')
record('interop', '--foreign-registry is a loop', r, {'E_HOST_IO'})
r = cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'dep.json', transport='python', argv=[PY, str(FIXTURE), str(marker)], dependencies=[str(L)]), '--json')
record('interop', 'dependency is a loop', r, {'E_FOREIGN_CONFIG'})
r = cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'depdir.json', transport='python', argv=[PY, str(FIXTURE), str(marker)], dependencies=[str(LD / 'x.txt')]), '--json')
record('interop', 'dependency inside a loop directory', r, {'E_FOREIGN_CONFIG'})
sl = loop(ir / 'script.py')
r = cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'script.json', transport='python', argv=[PY, str(sl), str(marker)]), '--json')
record('interop', 'direct script is a loop', r, {'E_FOREIGN_CONFIG'})
r = cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'argv0.json', transport='python', argv=[str(L), str(FIXTURE)]), '--json')
record('interop', 'argv[0] absolute path is a loop', r, {'E_FOREIGN_CONFIG'})
r = cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'argv0name.json', transport='python', argv=['claude', str(FIXTURE)]), '--json', env=env_loop)
record('interop', 'argv[0] bare name resolved through a PATH holding only a loop', r, {'E_FOREIGN_CONFIG'})
r = cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'rust.json', transport='rust', argv=[str(L)]), '--json')
record('interop', 'rust transport argv[0] is a loop', r, {'E_FOREIGN_CONFIG'})
r = cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'mcp.json', transport='mcp', argv=[str(L)], tool='echo', parameter_names=['input']), '--json')
record('interop', 'mcp transport argv[0] is a loop', r, {'E_FOREIGN_CONFIG'})
r = cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'extra.json', transport='python', argv=[PY, str(FIXTURE), str(marker), str(L / 'x.py')]), '--json')
record('interop', 'extra argv entry under a loop with a .py suffix (not declared, not direct): resolution outcome recorded', r, {'E_FOREIGN_CONFIG'} if r['exit'] else set())
# verify_files: dependency and alias retargeted to loops between registration and the run
lk = cli('lock', str(ir / 'main.prm'), '--foreign-registry', good, '--output', str(ir / 'main.lock'), '--json')
ILOCK = ['--lock', str(ir / 'main.lock')]
dep = ir / 'dep.txt'
dep.write_text('x')
real = ir / 'real.txt'
real.write_text('y')
alias = ir / 'alias.txt'
alias.symlink_to('real.txt')
vf = reg(ir / 'vf.json', transport='python', argv=[PY, str(FIXTURE), str(marker)], dependencies=[str(dep), str(alias)])
r = cli('run', str(ir / 'main.prm'), *ILOCK, '--foreign-registry', vf, '--inputs', '{"input":"a"}', '--store', str(ir / 's.sqlite'), '--run-id', 'r1', '--allow', 'foreign.call', '--json')
say(f"control run with registered dependency + alias: exit={r['exit']} status={r['status']} code={r['code']} {r['stderr_tail'][:120]}")
results['cases'].append({'area': 'interop', 'name': 'control run r1 with dependency and alias', 'exit': r['exit'], 'code': r['code'], 'traceback': r['traceback'], 'stderr_tail': r['stderr_tail'], 'ok': r['exit'] == 0 and r['status'] == 'complete', 'expected': ['complete'], 'lane_owned': True})
dep.unlink()
loop(dep)
r = cli('run', str(ir / 'main.prm'), *ILOCK, '--foreign-registry', vf, '--inputs', '{"input":"b"}', '--store', str(ir / 's.sqlite'), '--run-id', 'r2', '--allow', 'foreign.call', '--json')
record('interop', 'run after a registered dependency became a loop (verify_files)', r, {'E_FOREIGN_IDENTITY', 'E_FOREIGN_CONFIG'})
dep.unlink()
dep.write_text('x')
alias.unlink()
loop(alias)
r = cli('run', str(ir / 'main.prm'), *ILOCK, '--foreign-registry', vf, '--inputs', '{"input":"c"}', '--store', str(ir / 's.sqlite'), '--run-id', 'r3', '--allow', 'foreign.call', '--json')
record('interop', 'run after a registered path-binding alias became a loop (verify_files)', r, {'E_FOREIGN_IDENTITY', 'E_FOREIGN_CONFIG'})
alias.unlink()
alias.symlink_to('real.txt')
lib = subprocess.run([PY, '-c', f"""
import sys, json; sys.path.insert(0, {str(LANG)!r})
from pathlib import Path
from primordial.interop import Registry
from primordial.frontend import Diagnostic
registry = Registry(json.loads(Path({vf!r}).read_text())['entries'])
dep = Path({str(dep)!r}); dep.unlink(); dep.symlink_to(dep.name)
try:
    registry.endpoints['foreign_echo'].verify_files(); print('ACCEPTED')
except Diagnostic as e:
    print(e.code)
"""], capture_output=True, text=True, env=ENV)
ok = lib.stdout.strip() == 'E_FOREIGN_IDENTITY' and 'Traceback' not in lib.stderr
results['cases'].append({'area': 'interop', 'name': 'library verify_files after the dependency became a loop', 'exit': lib.returncode, 'code': lib.stdout.strip()[:40], 'traceback': 'Traceback' in lib.stderr, 'stderr_tail': lib.stderr[-200:], 'ok': ok, 'expected': ['E_FOREIGN_IDENTITY'], 'lane_owned': True})
say(f"{'PASS' if ok else 'FAIL'}  [interop] library verify_files after loop: {lib.stdout.strip()[:60]} {lib.stderr[-100:]}")

# ------------------------------------------------------------------ generic CLI path arguments (sites outside the four modules are observations)
r = cli('check', str(L), '--json')
record('cli', 'check <file> is a loop', r, {'E_IMPORT', 'E_HOST_IO'}, lane_owned=False)
r = cli('check', inv, '--root', str(L), '--json')
record('cli', 'check --root is a loop', r, {'E_IMPORT', 'E_HOST_IO'}, lane_owned=False)
r = cli('check', inv, '--root', str(APPS), '--lock', str(L), '--json')
record('cli', 'check --lock is a loop', r, {'E_LOCK_MISSING', 'E_HOST_IO'}, lane_owned=False)
r = cli('run', inv, *LOCK, '--input-file', str(L), '--store', str(WORK / 'c1.sqlite'), '--run-id', 'c-1', *CAPS, '--json')
record('cli', 'run --input-file is a loop', r, {'E_HOST_IO'}, lane_owned=False)
r = cli('run', inv, *LOCK, '--input-file', str(FIX / 'inventory-add.json'), '--store', str(WORK / 'c2.sqlite'), '--run-id', 'c-2', '--capabilities', str(L), '--json')
record('cli', 'run --capabilities is a loop', r, {'E_HOST_IO', 'E_CONFIG'}, lane_owned=False)
r = cli('run', inv, *LOCK, '--input-file', str(FIX / 'inventory-add.json'), '--store', str(L), '--run-id', 'c-3', *CAPS, '--json')
record('cli', 'run --store is a loop', r, {'E_HOST_IO'}, lane_owned=False)
caps_loop_root = WORK / 'caps-loop-root.json'
caps_loop_root.write_text(json.dumps({'grants': {'state.read': ['warehouse'], 'state.write': ['warehouse'], 'file.read': ['data']}, 'files': {'data': 'x.txt'}, 'root': str(LD)}))
r = cli('run', inv, *LOCK, '--input-file', str(FIX / 'inventory-add.json'), '--store', str(WORK / 'c4.sqlite'), '--run-id', 'c-4', '--capabilities', str(caps_loop_root), '--json')
record('cli', 'capabilities.json root is a loop directory (capabilities.py, not a lane file)', r, set(), lane_owned=False)
r = cli('lock', inv, '--root', str(APPS), '--output', str(L), '--json')
record('cli', 'lock --output is a loop', r, {'E_HOST_IO', 'E_LOCK_MISMATCH', 'E_LOCK_MISSING'}, lane_owned=False)
r = cli('trace', '--store', str(L), '--run-id', 'x', '--json')
record('trace', 'trace --store is a loop', r, {'E_HOST_IO'})
store = WORK / 'apps.sqlite'
for _ in range(2):
    cli('run', inv, *LOCK, '--input-file', str(FIX / 'inventory-add.json'), '--store', str(store), '--run-id', 'add-1', *CAPS, '--json')
r = cli('trace', '--store', str(store), '--run-id', 'add-1', '--source', str(L), '--json')
record('trace', 'trace --source is a loop', r, {'E_IMPORT', 'E_HOST_IO'})
r = cli('trace', '--store', str(store), '--run-id', 'add-1', '--source', inv, '--root', str(L), '--json')
record('trace', 'trace --root is a loop', r, {'E_IMPORT', 'E_HOST_IO'})
r = cli('trace', '--store', str(LD / 'apps.sqlite'), '--run-id', 'add-1', '--json')
record('trace', 'trace --store inside a loop directory', r, {'E_HOST_IO'})
r = cli('runtime-inspect', '--store', str(L), '--run-id', 'add-1', '--json')
record('cli', 'runtime-inspect --store is a loop (general_runtime.inspect_general, not a lane file; receipt calls it unreachable)', r, {'E_HOST_IO'}, lane_owned=False)
r = cli('inspect', '--store', str(L), '--run-id', 'x', '--json')
record('cli', 'inspect --store is a loop (legacy runtime.inspect_store, not a lane file)', r, {'E_HOST_IO'}, lane_owned=False)
r = cli('reconcile', '--store', str(L), '--run-id', 'x', '--address', 'a', '--receipt', str(L), '--attest', '--json')
record('cli', 'reconcile --receipt is a loop', r, {'E_HOST_IO'}, lane_owned=False)
r = cli('fmt', str(L), '--json')
record('cli', 'fmt <file> is a loop (editor_cli, not a lane file)', r, {'E_HOST_IO', 'E_IMPORT'}, lane_owned=False)

# ------------------------------------------------------------------ LSP
sys.path.insert(0, str(LANG))
from primordial.lsp import read_message  # noqa: E402


def frame(v):
    body = json.dumps(v).encode()
    return f'Content-Length: {len(body)}\r\n\r\n'.encode() + body


def req(method, params=None, ident=None):
    d = {'jsonrpc': '2.0', 'method': method, 'params': params or {}}
    if ident is not None:
        d['id'] = ident
    return d


def session(messages, *root_args):
    p = subprocess.run([PY, '-m', 'primordial', 'lsp', *root_args], input=b''.join(frame(m) for m in messages), capture_output=True, env=ENV, timeout=60)
    replies, stream = [], io.BytesIO(p.stdout)
    try:
        while True:
            raw = read_message(stream)
            if raw is None:
                break
            replies.append(json.loads(raw))
    except ValueError:
        pass
    return p, replies


def lsp_case(name, messages, root_args, judge):
    p, replies = session(messages, *root_args)
    stderr = p.stderr.decode('utf-8', 'replace')
    by_id = {x['id']: x for x in replies if 'id' in x}
    logs = [x['params']['message'] for x in replies if x.get('method') == 'window/logMessage']
    diags = {x['params']['uri']: x['params']['diagnostics'] for x in replies if x.get('method') == 'textDocument/publishDiagnostics'}
    verdict, detail = judge(p, by_id, logs, diags, stderr)
    ok = verdict and 'Traceback' not in stderr
    results['cases'].append({'area': 'lsp', 'name': name, 'exit': p.returncode, 'code': None, 'traceback': 'Traceback' in stderr, 'stderr_tail': stderr[-300:], 'ok': ok, 'expected': None, 'lane_owned': True,
                             'detail': str(detail)[:500], 'replies': len(replies)})
    say(f"{'PASS' if ok else 'FAIL'}  [lsp] {name}: exit={p.returncode} replies={len(replies)} traceback={'Traceback' in stderr} {str(detail)[:200]} {stderr.strip()[-120:]}")


lsp_root = WORK / 'lsp'
lsp_root.mkdir()
ok_doc = lsp_root / 'main.prm'
SRC = 'module main; fn main(x: I64) -> I64 { return x; }'
ok_doc.write_text(SRC)
ldoc = loop(lsp_root / 'loop.prm')
ldir = loop(lsp_root / 'ldir')
(lsp_root / 'importer.prm').write_text('module importer; import looped; fn main(x: I64) -> I64 { return x; }')
loop(lsp_root / 'looped.prm')
init = [req('initialize', {'rootUri': lsp_root.as_uri()}, 1), req('initialized')]
open_ok = req('textDocument/didOpen', {'textDocument': {'uri': ok_doc.as_uri(), 'version': 1, 'languageId': 'primordial', 'text': SRC}})
hover_ok = req('textDocument/hover', {'textDocument': {'uri': ok_doc.as_uri()}, 'position': {'line': 0, 'character': SRC.index('x: I64')}}, 90)
tail = [req('shutdown', {}, 99), req('exit')]
served = lambda by_id: by_id.get(90, {}).get('result', {}) and by_id[90]['result']['contents']['value'] == 'x: I64' and by_id.get(99, {}).get('result', 'missing') is None  # noqa: E731

lsp_case('didOpen loop document: logMessage, no diagnostics for it, server keeps serving',
         init + [req('textDocument/didOpen', {'textDocument': {'uri': ldoc.as_uri(), 'version': 1, 'languageId': 'primordial', 'text': 'module loop;'}}), open_ok, hover_ok] + tail, ['--root', str(lsp_root)],
         lambda p, by_id, logs, diags, err: (p.returncode == 0 and any(m.startswith('textDocument/didOpen:') for m in logs) and ldoc.as_uri() not in diags and served(by_id), logs))
for method, params in (('hover', {'position': {'line': 0, 'character': 0}}), ('definition', {'position': {'line': 0, 'character': 0}}), ('completion', {'position': {'line': 0, 'character': 0}}),
                       ('formatting', {'options': {}}), ('didChange', {'contentChanges': [{'text': 'module x;'}]}), ('didClose', {})):
    doc = {'uri': ldoc.as_uri()}
    if method == 'didChange':
        doc['version'] = 2
    msg = req('textDocument/' + method, {'textDocument': doc, **params}, None if method.startswith('did') else 5)
    lsp_case(f'{method} on a loop URI never opened: error reply -32602 (or logMessage for a notification), server keeps serving',
             init + [msg, open_ok, hover_ok] + tail, ['--root', str(lsp_root)],
             lambda p, by_id, logs, diags, err, m=method: (p.returncode == 0 and served(by_id) and ((5 in by_id and 'error' in by_id[5] and by_id[5]['error']['code'] == -32602) if not m.startswith('did') else any(x.startswith('textDocument/' + m) for x in logs)), (by_id.get(5, {}).get('error'), logs)))
lsp_case('didOpen a document whose directory is a loop: logMessage, server keeps serving',
         init + [req('textDocument/didOpen', {'textDocument': {'uri': (ldir / 'x.prm').as_uri(), 'version': 1, 'languageId': 'primordial', 'text': 'module x;'}}), open_ok, hover_ok] + tail, ['--root', str(lsp_root)],
         lambda p, by_id, logs, diags, err: (p.returncode == 0 and any(m.startswith('textDocument/didOpen:') for m in logs) and served(by_id), logs))
lsp_case('open document imports a module that is a loop: E_IMPORT diagnostic published, server keeps serving',
         init + [req('textDocument/didOpen', {'textDocument': {'uri': (lsp_root / 'importer.prm').as_uri(), 'version': 1, 'languageId': 'primordial', 'text': (lsp_root / 'importer.prm').read_text()}}), open_ok, hover_ok] + tail, ['--root', str(lsp_root)],
         lambda p, by_id, logs, diags, err: (p.returncode == 0 and served(by_id) and any(d.get('code') in {'E_IMPORT', 'E_HOST_IO'} for d in diags.get((lsp_root / 'importer.prm').as_uri(), [])), {u: [d.get('code') for d in ds] for u, ds in diags.items()}))
tolerant = subprocess.run([PY, '-c', f"from pathlib import Path\ntry:\n    Path({str(L)!r}).resolve(); print('tolerant')\nexcept (RuntimeError, OSError) as e:\n    print('strict', type(e).__name__)"], capture_output=True, text=True).stdout.strip()
results['loop_resolve_behaviour'] = tolerant
say(f'this interpreter: non-strict Path.resolve on a loop -> {tolerant}')
lsp_case('initialize with a loop rootUri: 3.11 -> -32602 error and the server stays uninitialized (-32002 next); 3.13+ -> result',
         [req('initialize', {'rootUri': ldir.as_uri()}, 1), req('textDocument/hover', {'textDocument': {'uri': ok_doc.as_uri()}, 'position': {'line': 0, 'character': 0}}, 2), req('shutdown', {}, 3), req('exit')], [],
         lambda p, by_id, logs, diags, err: ((('error' in by_id.get(1, {}) and by_id[1]['error']['code'] == -32602 and by_id.get(2, {}).get('error', {}).get('code') == -32002 and by_id.get(3, {}).get('error', {}).get('code') == -32002 and p.returncode == 1) if tolerant.startswith('strict')
                                              else ('result' in by_id.get(1, {}) and p.returncode == 0)), {k: v.get('error') or 'result' for k, v in by_id.items()}))
lsp_case('initialize with a rootUri whose parent is a loop: same handling',
         [req('initialize', {'rootUri': (ldir / 'ws').as_uri()}, 1), req('shutdown', {}, 3), req('exit')], [],
         lambda p, by_id, logs, diags, err: ((('error' in by_id.get(1, {}) and by_id[1]['error']['code'] == -32602) if tolerant.startswith('strict') else 'result' in by_id.get(1, {})), {k: v.get('error') or 'result' for k, v in by_id.items()}))
lsp_case('--root is a loop: 3.11 -> E_HOST_IO text diagnostic before the server starts; 3.13+ -> serves',
         [req('initialize', {}, 1), req('initialized'), open_ok, hover_ok] + tail, ['--root', str(ldir)],
         lambda p, by_id, logs, diags, err: (((p.returncode == 1 and err.startswith('E_HOST_IO') and not by_id) if tolerant.startswith('strict') else (p.returncode == 0 and 1 in by_id)), (p.returncode, err[:80], sorted(by_id))))

results['summary'] = {'cases': len(results['cases']), 'failed': [c['name'] for c in results['cases'] if not c['ok']], 'failed_lane_owned': [c['name'] for c in results['cases'] if not c['ok'] and c.get('lane_owned', True)]}
say(f"SUMMARY {results['summary']}")
(LANE / 'results' / f'{LABEL}.json').write_text(json.dumps(results, indent=1, ensure_ascii=False).replace(HOME, '~'))
(LANE / 'logs' / f'{LABEL}.log').write_text('\n'.join(log).replace(HOME, '~') + '\n')
