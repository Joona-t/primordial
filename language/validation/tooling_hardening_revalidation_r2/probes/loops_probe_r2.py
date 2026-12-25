# SPDX-License-Identifier: Apache-2.0
"""Symlink-loop probe, round 2 (lane tooling_hardening_revalidation_r2): every interop / provider / contracts-adjacent /
LSP / store / capabilities path site reachable through the real CLI, on the interpreter given.

    loops_probe_r2.py <python> <label>

A traceback is never acceptable. An exit-0 outcome is acceptable only where the design says so (a capabilities root
is kept lazily like an absent root; a tolerant interpreter's LSP serves under a loop root). The contract CLI's own
sites are covered by contracts_probe_r2.py.
"""
import errno
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

PY, LABEL = sys.argv[1], sys.argv[2]
HOME = os.path.expanduser('~')
REPO = Path(HOME) / 'Documents/primordial'
LANG = REPO / 'language'
LANE = LANG / 'validation/tooling_hardening_revalidation_r2'
APPS = LANG / 'apps'
FIX = APPS / 'fixtures'
PYFIX = LANG / 'tests/fixtures/interop/python_endpoint.py'
WORK = Path('/private/tmp/tooling_hardening_revalidation_r2/loops') / LABEL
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


def cli(*args, env=None, timeout=120):
    p = subprocess.run([PY, '-m', 'primordial', *args], cwd=str(WORK), env=env or ENV, capture_output=True, text=True, timeout=timeout)
    try:
        body = json.loads(p.stdout)
    except ValueError:
        body = None
    code = (body or {}).get('diagnostic', {}).get('code') if isinstance(body, dict) else None
    if code is None and p.stderr.startswith('E_'):
        code = p.stderr.split(' ')[0]
    return {'exit': p.returncode, 'code': code, 'status': (body or {}).get('status') if isinstance(body, dict) else None,
            'traceback': 'Traceback' in p.stderr, 'stderr_tail': p.stderr.strip()[-300:], 'stdout_head': p.stdout[:300], 'body': body}


def record(area, name, r, codes, accept_exit0=False):
    ok = (not r['traceback']) and ((r['exit'] == 0) if accept_exit0 else (r['exit'] != 0 and (r['code'] in codes if codes else r['code'] is not None)))
    r.pop('body', None)
    r.update(area=area, name=name, expected=sorted(codes) if codes else ('exit 0' if accept_exit0 else 'any E_ code'), ok=ok)
    results['cases'].append(r)
    say(f"{'PASS' if ok else 'FAIL'}  [{area}] {name}: exit={r['exit']} code={r['code']} traceback={r['traceback']} {r['stderr_tail'][-100:]}")
    return ok


def loop(path):
    path = Path(path)
    if path.exists() or path.is_symlink():
        path.unlink()
    path.symlink_to(path.name)
    return path


L = loop(WORK / 'loop')
LD = loop(WORK / 'loopdir')
behaviour = subprocess.run([PY, '-c', f"from pathlib import Path\ntry:\n    Path({str(L)!r}).resolve(); print('tolerant')\nexcept (RuntimeError, OSError) as e:\n    print('strict', type(e).__name__)"], capture_output=True, text=True).stdout.strip()
results['loop_resolve_behaviour'] = behaviour
say(f'this interpreter: non-strict Path.resolve on a loop -> {behaviour}')
inv = str(APPS / 'inventory.prm')
lock = WORK / 'inventory.lock'
cli('lock', inv, '--root', str(APPS), '--output', str(lock), '--json')
LOCK = ['--lock', str(lock)]
CAPS = ['--capabilities', str(FIX / 'capabilities.json')]
ADD = ['--input-file', str(FIX / 'inventory-add.json')]

# ------------------------------------------------------------------ providers
lib = subprocess.run([PY, '-c', f"import sys; sys.path.insert(0, {str(LANG)!r})\nfrom primordial.providers import LocalCLIProvider\ntry:\n    LocalCLIProvider.claude({str(L)!r})\nexcept BaseException as e:\n    print(type(e).__name__, getattr(e, 'errno', None), e)"], capture_output=True, text=True, env=ENV)
ok = lib.stdout.startswith('OSError') and str(errno.ELOOP) in lib.stdout and 'Traceback' not in lib.stderr
results['cases'].append({'area': 'providers', 'name': 'library LocalCLIProvider.claude(executable=loop)', 'exit': lib.returncode, 'code': lib.stdout.strip()[:80], 'traceback': 'Traceback' in lib.stderr, 'ok': ok, 'expected': ['OSError ELOOP']})
say(f"{'PASS' if ok else 'FAIL'}  [providers] library claude(executable=loop): {lib.stdout.strip()[:100]}")
bindir = WORK / 'bin'
bindir.mkdir()
loop(bindir / 'claude')
bindir2 = WORK / 'bin2'
bindir2.mkdir()
(bindir2 / 'claude').symlink_to(L)
for i, (name, path_env) in enumerate((('PATH holds only a self-loop `claude`', str(bindir)), ('PATH is itself a loop directory', str(LD)), ('PATH `claude` is a symlink into a loop', str(bindir2)))):
    store = WORK / f'p-{i}.sqlite'
    r = cli('run', inv, *LOCK, *ADD, '--store', str(store), '--run-id', f'p-{i}', *CAPS, '--provider', 'claude', '--json', env=dict(ENV, PATH=path_env))
    record('providers', f'run --provider claude, {name} (store created: {store.exists()})', r, {'E_PROVIDER_CONFIG'})
    if store.exists():
        say('FAIL  [providers] a store was created before the provider refused')

# ------------------------------------------------------------------ interop
ir = WORK / 'interop'
ir.mkdir()
(ir / 'main.prm').write_text('module main; task main(input: Text) -> Text effects [foreign.call] { return foreign_echo(input); }')
marker = ir / 'marker'


def reg(path, **entry):
    Path(path).write_text(json.dumps({'abi': 'primordial-foreign-1', 'entries': [{'name': 'foreign_echo', 'params': ['Text'], 'result': 'Text', 'revision': 'r2-v1', **entry}]}))
    return str(path)


good = reg(ir / 'good.json', transport='python', argv=[PY, str(PYFIX), str(marker)])
record('interop', 'control: check with a good registry', cli('check', str(ir / 'main.prm'), '--foreign-registry', good, '--json'), set(), accept_exit0=True)
record('interop', '--foreign-registry is a loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', str(L), '--json'), {'E_HOST_IO'})
record('interop', '--foreign-registry inside a loop directory', cli('check', str(ir / 'main.prm'), '--foreign-registry', str(LD / 'r.json'), '--json'), {'E_HOST_IO'})
record('interop', 'dependency is a loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'dep.json', transport='python', argv=[PY, str(PYFIX), str(marker)], dependencies=[str(L)]), '--json'), {'E_FOREIGN_CONFIG'})
record('interop', 'dependency inside a loop directory', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'depdir.json', transport='python', argv=[PY, str(PYFIX), str(marker)], dependencies=[str(LD / 'x.txt')]), '--json'), {'E_FOREIGN_CONFIG'})
sl = loop(ir / 'script.py')
record('interop', 'direct python script is a loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'script.json', transport='python', argv=[PY, str(sl), str(marker)]), '--json'), {'E_FOREIGN_CONFIG'})
record('interop', 'direct python script inside a loop directory', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'scriptdir.json', transport='python', argv=[PY, str(LD / 's.py'), str(marker)]), '--json'), {'E_FOREIGN_CONFIG'})
record('interop', 'python argv[0] (interpreter) is a loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'argv0.json', transport='python', argv=[str(L), str(PYFIX)]), '--json'), {'E_FOREIGN_CONFIG'})
record('interop', 'python argv[0] bare name through a PATH holding only a loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'argv0name.json', transport='python', argv=['claude', str(PYFIX)]), '--json', env=dict(ENV, PATH=str(bindir))), {'E_FOREIGN_CONFIG'})
record('interop', 'rust transport argv[0] is a loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'rust.json', transport='rust', argv=[str(L)]), '--json'), {'E_FOREIGN_CONFIG'})
record('interop', 'mcp transport argv[0] is a loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'mcp.json', transport='mcp', argv=[str(L)], tool='echo', parameter_names=['input']), '--json'), {'E_FOREIGN_CONFIG'})
record('interop', 'mcp transport argv[0] inside a loop directory', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'mcpdir.json', transport='mcp', argv=[str(LD / 'server')], tool='echo', parameter_names=['input']), '--json'), {'E_FOREIGN_CONFIG'})
cli('lock', str(ir / 'main.prm'), '--foreign-registry', good, '--output', str(ir / 'main.lock'), '--json')
ILOCK = ['--lock', str(ir / 'main.lock')]
dep = ir / 'dep.txt'
dep.write_text('x')
alias = ir / 'alias.txt'
(ir / 'real.txt').write_text('y')
alias.symlink_to('real.txt')
vf = reg(ir / 'vf.json', transport='python', argv=[PY, str(PYFIX), str(marker)], dependencies=[str(dep), str(alias)])
record('interop', 'control run r1 with a registered dependency and alias -> complete', cli('run', str(ir / 'main.prm'), *ILOCK, '--foreign-registry', vf, '--inputs', '{"input":"a"}', '--store', str(ir / 's.sqlite'), '--run-id', 'r1', '--allow', 'foreign.call', '--json'), set(), accept_exit0=True)
dep.unlink()
loop(dep)
record('interop', 'run after the registered dependency became a loop', cli('run', str(ir / 'main.prm'), *ILOCK, '--foreign-registry', vf, '--inputs', '{"input":"b"}', '--store', str(ir / 's.sqlite'), '--run-id', 'r2', '--allow', 'foreign.call', '--json'), {'E_FOREIGN_IDENTITY', 'E_FOREIGN_CONFIG'})
dep.unlink()
dep.write_text('x')
alias.unlink()
loop(alias)
record('interop', 'run after the registered alias became a loop', cli('run', str(ir / 'main.prm'), *ILOCK, '--foreign-registry', vf, '--inputs', '{"input":"c"}', '--store', str(ir / 's.sqlite'), '--run-id', 'r3', '--allow', 'foreign.call', '--json'), {'E_FOREIGN_IDENTITY', 'E_FOREIGN_CONFIG'})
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
results['cases'].append({'area': 'interop', 'name': 'library verify_files after the dependency became a loop', 'exit': lib.returncode, 'code': lib.stdout.strip()[:40], 'traceback': 'Traceback' in lib.stderr, 'ok': ok, 'expected': ['E_FOREIGN_IDENTITY']})
say(f"{'PASS' if ok else 'FAIL'}  [interop] library verify_files after loop: {lib.stdout.strip()[:60]} {lib.stderr[-100:]}")
record('interop', 'fmt --foreign-registry is a loop', cli('fmt', str(ir / 'main.prm'), '--foreign-registry', str(L), '--json'), {'E_HOST_IO'})
record('interop', 'lock --foreign-registry is a loop', cli('lock', str(ir / 'main.prm'), '--foreign-registry', str(L), '--output', str(ir / 'x.lock'), '--json'), {'E_HOST_IO'})
record('interop', 'run --foreign-registry is a loop (no store created)', cli('run', str(ir / 'main.prm'), *ILOCK, '--foreign-registry', str(L), '--inputs', '{"input":"d"}', '--store', str(ir / 'none.sqlite'), '--run-id', 'r4', '--allow', 'foreign.call', '--json'), {'E_HOST_IO'})
if (ir / 'none.sqlite').exists():
    say('FAIL  [interop] run --foreign-registry loop created a store')

# ------------------------------------------------------------------ trace, inspect, store-info, migrate, reconcile and other CLI path arguments
store = WORK / 'apps.sqlite'
for _ in range(2):
    cli('run', inv, *LOCK, *ADD, '--store', str(store), '--run-id', 'add-1', *CAPS, '--json')
record('trace', 'trace --store is a loop (JSON)', cli('trace', '--store', str(L), '--run-id', 'x', '--json'), {'E_HOST_IO'})
record('trace', 'trace --store is a loop (text)', cli('trace', '--store', str(L), '--run-id', 'x'), {'E_HOST_IO'})
record('trace', 'trace --store inside a loop directory', cli('trace', '--store', str(LD / 'apps.sqlite'), '--run-id', 'add-1', '--json'), {'E_HOST_IO'})
record('trace', 'trace --source is a loop', cli('trace', '--store', str(store), '--run-id', 'add-1', '--source', str(L), '--json'), {'E_IMPORT', 'E_HOST_IO'})
record('trace', 'trace --root is a loop', cli('trace', '--store', str(store), '--run-id', 'add-1', '--source', inv, '--root', str(L), '--json'), {'E_IMPORT', 'E_HOST_IO'})
record('trace', 'trace --source inside a loop directory', cli('trace', '--store', str(store), '--run-id', 'add-1', '--source', str(LD / 'inventory.prm'), '--root', str(LD), '--json'), {'E_IMPORT', 'E_HOST_IO'})
sl_store = WORK / 'store-link.sqlite'
sl_store.symlink_to(store)
r = cli('trace', '--store', str(sl_store), '--run-id', 'add-1', '--json')
record('trace', 'control: --store through a plain (non-loop) symlink traces', r, set(), accept_exit0=True)
record('L1', 'runtime-inspect --store is a loop', cli('runtime-inspect', '--store', str(L), '--run-id', 'add-1', '--json'), {'E_HOST_IO'})
record('L1', 'runtime-inspect --store inside a loop directory', cli('runtime-inspect', '--store', str(LD / 'a.sqlite'), '--run-id', 'add-1', '--json'), {'E_HOST_IO'})
record('L1', 'inspect --store is a loop', cli('inspect', '--store', str(L), '--run-id', 'x', '--json'), {'E_HOST_IO'})
record('L1', 'inspect --store inside a loop directory', cli('inspect', '--store', str(LD / 'a.sqlite'), '--run-id', 'x', '--json'), {'E_HOST_IO'})
record('cli', 'store-info --store is a loop', cli('store-info', '--store', str(L), '--json'), {'E_HOST_IO'})
record('cli', 'migrate --store is a loop', cli('migrate', '--store', str(L), '--to', 'meta-1', '--json'), {'E_HOST_IO'})
shutil.copyfile(store, WORK / 'copy.sqlite')
record('cli', 'migrate --backup is a loop (real store)', cli('migrate', '--store', str(WORK / 'copy.sqlite'), '--to', 'meta-1', '--backup', str(L), '--json'), set())
record('cli', 'reconcile --store is a loop', cli('reconcile', '--store', str(L), '--run-id', 'x', '--address', 'a', '--receipt', str(FIX / 'inventory-add.json'), '--attest', '--json'), set())
record('cli', 'reconcile --receipt is a loop', cli('reconcile', '--store', str(store), '--run-id', 'add-1', '--address', 'a', '--receipt', str(L), '--attest', '--json'), {'E_HOST_IO'})
record('cli', 'check <file> is a loop', cli('check', str(L), '--json'), {'E_IMPORT', 'E_HOST_IO'})
record('cli', 'check --root is a loop', cli('check', inv, '--root', str(L), '--json'), {'E_IMPORT', 'E_HOST_IO'})
record('cli', 'check --lock is a loop', cli('check', inv, '--root', str(APPS), '--lock', str(L), '--json'), {'E_LOCK_MISSING', 'E_HOST_IO'})
record('cli', 'run --lock is a loop', cli('run', inv, '--lock', str(L), *ADD, '--store', str(WORK / 'c0.sqlite'), '--run-id', 'c-0', *CAPS, '--json'), {'E_LOCK_MISSING', 'E_HOST_IO'})
record('cli', 'run --input-file is a loop', cli('run', inv, *LOCK, '--input-file', str(L), '--store', str(WORK / 'c1.sqlite'), '--run-id', 'c-1', *CAPS, '--json'), {'E_HOST_IO'})
record('cli', 'run --capabilities is a loop', cli('run', inv, *LOCK, *ADD, '--store', str(WORK / 'c2.sqlite'), '--run-id', 'c-2', '--capabilities', str(L), '--json'), {'E_HOST_IO', 'E_CONFIG'})
record('cli', 'run --store is a loop', cli('run', inv, *LOCK, *ADD, '--store', str(L), '--run-id', 'c-3', *CAPS, '--json'), {'E_HOST_IO'})
record('cli', 'run --store inside a loop directory', cli('run', inv, *LOCK, *ADD, '--store', str(LD / 's.sqlite'), '--run-id', 'c-3b', *CAPS, '--json'), {'E_HOST_IO'})
record('cli', 'lock --output is a loop', cli('lock', inv, '--root', str(APPS), '--output', str(L), '--json'), {'E_HOST_IO', 'E_LOCK_MISMATCH', 'E_LOCK_MISSING'})
record('cli', 'lock <file> is a loop', cli('lock', str(L), '--output', str(WORK / 'l.lock'), '--json'), {'E_IMPORT', 'E_HOST_IO'})
record('cli', 'fmt <file> is a loop', cli('fmt', str(L), '--json'), {'E_HOST_IO', 'E_IMPORT'})
record('cli', 'verify <file> is a loop', cli('verify', str(L), '--json'), {'E_HOST_IO'})
record('cli', 'compile <file> is a loop', cli('compile', str(L), '--output', str(WORK / 'bin.out'), '--json'), {'E_HOST_IO', 'E_IMPORT'})

# ------------------------------------------------------------------ L1: capabilities root that is a loop
reader = WORK / 'reader.prm'
reader.write_text('module main; task main() -> Outcome<Text> effects [file.read] { return read_text("data"); }')
rlock = WORK / 'reader.lock'
cli('lock', str(reader), '--root', str(WORK), '--output', str(rlock), '--json')


def caps(name, **body):
    path = WORK / (name + '.json')
    path.write_text(json.dumps(body))
    return str(path)


def run_reader(tag, capabilities):
    return cli('run', str(reader), '--lock', str(rlock), '--inputs', '{}', '--store', str(WORK / (tag + '.sqlite')), '--run-id', tag, '--capabilities', capabilities, '--json')


def result_of(r):
    return (r.get('body') or {}).get('result') if isinstance(r.get('body'), dict) else None


r_loop = run_reader('c-5', caps('caps-loop-root', grants={'file.read': ['data']}, files={'data': 'x.txt'}, root=str(LD)))
r_absent = run_reader('c-6', caps('caps-absent-root', grants={'file.read': ['data']}, files={'data': 'x.txt'}, root=str(WORK / 'absent')))
same = result_of(r_loop) == result_of(r_absent) and 'E_FILE_READ' in json.dumps(result_of(r_loop))
record('L1', 'capabilities root is a loop directory, program reads a file -> exit 0, Err(E_FILE_READ), equal to the absent-root control: ' + str(same), r_loop, set(), accept_exit0=True)
if not same:
    say(f'FAIL  [L1] loop root result {result_of(r_loop)} != absent root {result_of(r_absent)}')
    results['cases'][-1]['ok'] = False
realroot = WORK / 'realroot'
realroot.mkdir()
(realroot / 'ok.txt').write_text('hello')
loop(realroot / 'loopfile.txt')
(realroot / 'loopsub').symlink_to('loopsub')
r = run_reader('c-7', caps('caps-real-ok', grants={'file.read': ['data']}, files={'data': 'ok.txt'}, root=str(realroot)))
record('L1', 'control: real root, real file -> complete with Ok("hello"): ' + str('hello' in json.dumps(result_of(r))), r, set(), accept_exit0=True)
for tag, files, what in (('c-8', {'data': 'loopfile.txt'}, 'file resource is a loop under a real root'), ('c-9', {'data': 'loopsub/x.txt'}, 'file resource inside a loop subdirectory'), ('c-10', {'data': str(L)}, 'file resource is an absolute loop outside the root')):
    r = run_reader(tag, caps('caps-' + tag, grants={'file.read': ['data']}, files=files, root=str(realroot)))
    err = 'E_FILE_READ' in json.dumps(result_of(r)) or 'E_SCOPE' in json.dumps(result_of(r))
    record('L1', what + ' -> exit 0 and Err: ' + str(err), r, set(), accept_exit0=True)
    if not err:
        results['cases'][-1]['ok'] = False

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


def lsp_case(name, messages, root_args, judge):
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
    stderr = p.stderr.decode('utf-8', 'replace')
    by_id = {x['id']: x for x in replies if 'id' in x}
    logs = [x['params']['message'] for x in replies if x.get('method') == 'window/logMessage']
    diags = {x['params']['uri']: x['params']['diagnostics'] for x in replies if x.get('method') == 'textDocument/publishDiagnostics'}
    verdict, detail = judge(p, by_id, logs, diags, stderr)
    ok = bool(verdict) and 'Traceback' not in stderr
    results['cases'].append({'area': 'lsp', 'name': name, 'exit': p.returncode, 'code': None, 'traceback': 'Traceback' in stderr, 'stderr_tail': stderr[-300:], 'ok': ok, 'detail': str(detail)[:500], 'replies': len(replies)})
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
served = lambda by_id: bool(by_id.get(90, {}).get('result')) and by_id[90]['result']['contents']['value'] == 'x: I64' and by_id.get(99, {}).get('result', 'missing') is None  # noqa: E731
lsp_case('didOpen loop document: logMessage, no diagnostics for it, server keeps serving',
         init + [req('textDocument/didOpen', {'textDocument': {'uri': ldoc.as_uri(), 'version': 1, 'languageId': 'primordial', 'text': 'module loop;'}}), open_ok, hover_ok] + tail, ['--root', str(lsp_root)],
         lambda p, by_id, logs, diags, err: (p.returncode == 0 and any(m.startswith('textDocument/didOpen:') for m in logs) and ldoc.as_uri() not in diags and served(by_id), logs))
for method, params in (('hover', {'position': {'line': 0, 'character': 0}}), ('definition', {'position': {'line': 0, 'character': 0}}), ('completion', {'position': {'line': 0, 'character': 0}}), ('formatting', {'options': {}}), ('didChange', {'contentChanges': [{'text': 'module x;'}]}), ('didClose', {})):
    doc = {'uri': ldoc.as_uri()}
    if method == 'didChange':
        doc['version'] = 2
    msg = req('textDocument/' + method, {'textDocument': doc, **params}, None if method.startswith('did') else 5)
    lsp_case(f'{method} on a loop URI never opened: -32602 error (notification: logMessage), server keeps serving',
             init + [msg, open_ok, hover_ok] + tail, ['--root', str(lsp_root)],
             lambda p, by_id, logs, diags, err, m=method: (p.returncode == 0 and served(by_id) and ((5 in by_id and 'error' in by_id[5] and by_id[5]['error']['code'] == -32602) if not m.startswith('did') else any(x.startswith('textDocument/' + m) for x in logs)), (by_id.get(5, {}).get('error'), logs)))
lsp_case('didOpen a document whose directory is a loop: logMessage, server keeps serving',
         init + [req('textDocument/didOpen', {'textDocument': {'uri': (ldir / 'x.prm').as_uri(), 'version': 1, 'languageId': 'primordial', 'text': 'module x;'}}), open_ok, hover_ok] + tail, ['--root', str(lsp_root)],
         lambda p, by_id, logs, diags, err: (p.returncode == 0 and any(m.startswith('textDocument/didOpen:') for m in logs) and served(by_id), logs))
lsp_case('open document imports a module that is a loop: E_IMPORT/E_HOST_IO published, server keeps serving',
         init + [req('textDocument/didOpen', {'textDocument': {'uri': (lsp_root / 'importer.prm').as_uri(), 'version': 1, 'languageId': 'primordial', 'text': (lsp_root / 'importer.prm').read_text()}}), open_ok, hover_ok] + tail, ['--root', str(lsp_root)],
         lambda p, by_id, logs, diags, err: (p.returncode == 0 and served(by_id) and any(d.get('code') in {'E_IMPORT', 'E_HOST_IO'} for d in diags.get((lsp_root / 'importer.prm').as_uri(), [])), {u: [d.get('code') for d in ds] for u, ds in diags.items()}))
lsp_case('initialize with a loop rootUri: strict interpreter -> -32602 then -32002; tolerant -> result',
         [req('initialize', {'rootUri': ldir.as_uri()}, 1), req('textDocument/hover', {'textDocument': {'uri': ok_doc.as_uri()}, 'position': {'line': 0, 'character': 0}}, 2), req('shutdown', {}, 3), req('exit')], [],
         lambda p, by_id, logs, diags, err: ((('error' in by_id.get(1, {}) and by_id[1]['error']['code'] == -32602 and by_id.get(2, {}).get('error', {}).get('code') == -32002 and p.returncode == 1) if behaviour.startswith('strict') else ('result' in by_id.get(1, {}) and p.returncode == 0)), {k: v.get('error') or 'result' for k, v in by_id.items()}))
lsp_case('--root is a loop: strict -> E_HOST_IO text diagnostic, no server; tolerant -> serves',
         [req('initialize', {}, 1), req('initialized'), open_ok, hover_ok] + tail, ['--root', str(ldir)],
         lambda p, by_id, logs, diags, err: (((p.returncode == 1 and err.startswith('E_HOST_IO') and not by_id) if behaviour.startswith('strict') else (p.returncode == 0 and 1 in by_id)), (p.returncode, err[:80], sorted(by_id))))
lsp_case('lsp --foreign-registry is a loop: E_HOST_IO before the server starts',
         [req('initialize', {}, 1)] + tail, ['--foreign-registry', str(L)],
         lambda p, by_id, logs, diags, err: (p.returncode == 1 and err.startswith('E_HOST_IO') and not by_id, (p.returncode, err[:80])))

results['summary'] = {'cases': len(results['cases']), 'failed': [c['name'] for c in results['cases'] if not c['ok']]}
say(f"SUMMARY {results['summary']}")
(LANE / 'results' / f'{LABEL}.json').write_text(json.dumps(results, indent=1, ensure_ascii=False).replace(HOME, '~'))
(LANE / 'logs' / f'{LABEL}.log').write_text('\n'.join(log).replace(HOME, '~') + '\n')
