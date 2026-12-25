# SPDX-License-Identifier: Apache-2.0
"""Symlink-loop probe at every interop / provider / contracts-adjacent / LSP / store / capabilities path site reachable
through the real CLI (library where no CLI reaches the site), lane tooling_hardening_revalidation_r1.

    loops_probe.py <python> <label>

Each case records exit code, diagnostic code (JSON, or the E_ prefix of a text diagnostic) and whether a Python
traceback appeared. A traceback is never acceptable; an accepted (exit 0) outcome is acceptable only where the
design says so (a capabilities root is kept lazily like an absent root). The contract CLI's own sites are covered
by contracts_probe.py.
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
LANE = LANG / 'validation/tooling_hardening_revalidation_r1'
APPS = LANG / 'apps'
FIX = APPS / 'fixtures'
FIXTURE = LANG / 'tests/fixtures/interop/python_endpoint.py'
WORK = Path('/private/tmp/tooling_hardening_revalidation_r1/loops') / LABEL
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


def record(area, name, outcome, expect_codes, accept_exit0=False):
    if accept_exit0:
        ok = (not outcome['traceback']) and outcome['exit'] == 0
    else:
        ok = (not outcome['traceback']) and outcome['exit'] != 0 and (outcome['code'] in expect_codes if expect_codes else outcome['code'] is not None)
    outcome.update(area=area, name=name, expected=sorted(expect_codes) if expect_codes else ('exit 0' if accept_exit0 else 'any E_ code'), ok=ok)
    results['cases'].append(outcome)
    say(f"{'PASS' if ok else 'FAIL'}  [{area}] {name}: exit={outcome['exit']} code={outcome['code']} status={outcome['status']} traceback={outcome['traceback']} {outcome['stderr_tail'][:140]}")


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
            'traceback': 'Traceback' in stderr, 'stderr_tail': stderr.strip()[-300:], 'stdout_head': stdout[:300], 'body': body}


def loop(path):
    path = Path(path)
    if path.exists() or path.is_symlink():
        path.unlink()
    path.symlink_to(path.name)
    return path


L = loop(WORK / 'loop')
LD = loop(WORK / 'loopdir')
tolerant = subprocess.run([PY, '-c', f"from pathlib import Path\ntry:\n    Path({str(L)!r}).resolve(); print('tolerant')\nexcept (RuntimeError, OSError) as e:\n    print('strict', type(e).__name__)"], capture_output=True, text=True).stdout.strip()
results['loop_resolve_behaviour'] = tolerant
say(f'this interpreter: non-strict Path.resolve on a loop -> {tolerant}')
inv = str(APPS / 'inventory.prm')
lock = WORK / 'inventory.lock'
cli('lock', inv, '--root', str(APPS), '--output', str(lock), '--json')
LOCK = ['--lock', str(lock)]
CAPS = ['--capabilities', str(FIX / 'capabilities.json')]
ADD = ['--input-file', str(FIX / 'inventory-add.json')]

# ------------------------------------------------------------------ providers
lib = subprocess.run([PY, '-c', f"import sys; sys.path.insert(0, {str(LANG)!r})\nfrom primordial.providers import LocalCLIProvider\ntry:\n    LocalCLIProvider.claude({str(L)!r})\nexcept BaseException as e:\n    print(type(e).__name__, getattr(e, 'errno', None), e)"], capture_output=True, text=True, env=ENV)
is_eloop = lib.stdout.startswith('OSError') and str(errno.ELOOP) in lib.stdout
results['cases'].append({'area': 'providers', 'name': 'library LocalCLIProvider.claude(executable=loop)', 'exit': lib.returncode, 'code': lib.stdout.strip()[:80], 'status': None, 'traceback': 'Traceback' in lib.stderr, 'stderr_tail': lib.stderr[-200:], 'ok': is_eloop, 'expected': ['OSError ELOOP']})
say(f"{'PASS' if is_eloop else 'FAIL'}  [providers] library claude(executable=loop): {lib.stdout.strip()[:100]}")
bindir = WORK / 'bin'
bindir.mkdir()
loop(bindir / 'claude')
for name, path_env in (('PATH holds only a self-loop `claude`', str(bindir)), ('PATH is itself a loop directory', str(LD))):
    store = WORK / ('p-' + str(len(results['cases'])) + '.sqlite')
    r = cli('run', inv, *LOCK, *ADD, '--store', str(store), '--run-id', 'p-1', *CAPS, '--provider', 'claude', '--json', env=dict(ENV, PATH=path_env))
    r['store_created'] = store.exists()
    record('providers', 'run --provider claude, ' + name + ' (no store created: ' + str(not store.exists()) + ')', r, {'E_PROVIDER_CONFIG'})
bindir2 = WORK / 'bin2'
bindir2.mkdir()
(bindir2 / 'claude').symlink_to(L)
store = WORK / 'p-3.sqlite'
r = cli('run', inv, *LOCK, *ADD, '--store', str(store), '--run-id', 'p-3', *CAPS, '--provider', 'claude', '--json', env=dict(ENV, PATH=str(bindir2)))
record('providers', 'run --provider claude, PATH `claude` is a symlink into a loop (no store created: ' + str(not store.exists()) + ')', r, {'E_PROVIDER_CONFIG'})

# ------------------------------------------------------------------ interop
ir = WORK / 'interop'
ir.mkdir()
(ir / 'main.prm').write_text('module main; task main(input: Text) -> Text effects [foreign.call] { return foreign_echo(input); }')
marker = ir / 'marker'


def reg(path, **entry):
    body = {'abi': 'primordial-foreign-1', 'entries': [{'name': 'foreign_echo', 'params': ['Text'], 'result': 'Text', 'revision': 'rv-v1', **entry}]}
    Path(path).write_text(json.dumps(body))
    return str(path)


good = reg(ir / 'good.json', transport='python', argv=[PY, str(FIXTURE), str(marker)])
r = cli('check', str(ir / 'main.prm'), '--foreign-registry', good, '--json')
record('interop', 'control: check with a good registry', r, set(), accept_exit0=True)
record('interop', '--foreign-registry is a loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', str(L), '--json'), {'E_HOST_IO'})
record('interop', '--foreign-registry inside a loop directory', cli('check', str(ir / 'main.prm'), '--foreign-registry', str(LD / 'r.json'), '--json'), {'E_HOST_IO'})
record('interop', 'dependency is a loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'dep.json', transport='python', argv=[PY, str(FIXTURE), str(marker)], dependencies=[str(L)]), '--json'), {'E_FOREIGN_CONFIG'})
record('interop', 'dependency inside a loop directory', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'depdir.json', transport='python', argv=[PY, str(FIXTURE), str(marker)], dependencies=[str(LD / 'x.txt')]), '--json'), {'E_FOREIGN_CONFIG'})
sl = loop(ir / 'script.py')
record('interop', 'direct script is a loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'script.json', transport='python', argv=[PY, str(sl), str(marker)]), '--json'), {'E_FOREIGN_CONFIG'})
record('interop', 'direct script inside a loop directory', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'scriptdir.json', transport='python', argv=[PY, str(LD / 's.py'), str(marker)]), '--json'), {'E_FOREIGN_CONFIG'})
record('interop', 'argv[0] absolute path is a loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'argv0.json', transport='python', argv=[str(L), str(FIXTURE)]), '--json'), {'E_FOREIGN_CONFIG'})
record('interop', 'argv[0] bare name through a PATH holding only a loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'argv0name.json', transport='python', argv=['claude', str(FIXTURE)]), '--json', env=dict(ENV, PATH=str(bindir))), {'E_FOREIGN_CONFIG'})
record('interop', 'rust transport argv[0] is a loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'rust.json', transport='rust', argv=[str(L)]), '--json'), {'E_FOREIGN_CONFIG'})
record('interop', 'mcp transport argv[0] is a loop', cli('check', str(ir / 'main.prm'), '--foreign-registry', reg(ir / 'mcp.json', transport='mcp', argv=[str(L)], tool='echo', parameter_names=['input']), '--json'), {'E_FOREIGN_CONFIG'})
# the registry is re-read at run time: dependency / alias retargeted to loops after lock
cli('lock', str(ir / 'main.prm'), '--foreign-registry', good, '--output', str(ir / 'main.lock'), '--json')
ILOCK = ['--lock', str(ir / 'main.lock')]
dep = ir / 'dep.txt'
dep.write_text('x')
real = ir / 'real.txt'
real.write_text('y')
alias = ir / 'alias.txt'
alias.symlink_to('real.txt')
vf = reg(ir / 'vf.json', transport='python', argv=[PY, str(FIXTURE), str(marker)], dependencies=[str(dep), str(alias)])
r = cli('run', str(ir / 'main.prm'), *ILOCK, '--foreign-registry', vf, '--inputs', '{"input":"a"}', '--store', str(ir / 's.sqlite'), '--run-id', 'r1', '--allow', 'foreign.call', '--json')
record('interop', 'control run r1 with a registered dependency and alias -> complete', r, set(), accept_exit0=True)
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
results['cases'].append({'area': 'interop', 'name': 'library verify_files after the dependency became a loop', 'exit': lib.returncode, 'code': lib.stdout.strip()[:40], 'status': None, 'traceback': 'Traceback' in lib.stderr, 'stderr_tail': lib.stderr[-200:], 'ok': ok, 'expected': ['E_FOREIGN_IDENTITY']})
say(f"{'PASS' if ok else 'FAIL'}  [interop] library verify_files after loop: {lib.stdout.strip()[:60]} {lib.stderr[-100:]}")
record('interop', 'fmt --foreign-registry is a loop', cli('fmt', str(ir / 'main.prm'), '--foreign-registry', str(L), '--json'), {'E_HOST_IO'})
record('interop', 'lock --foreign-registry is a loop', cli('lock', str(ir / 'main.prm'), '--foreign-registry', str(L), '--output', str(ir / 'x.lock'), '--json'), {'E_HOST_IO'})

# ------------------------------------------------------------------ trace, inspect, store-info, migrate, reconcile and other CLI path arguments
store = WORK / 'apps.sqlite'
for _ in range(2):
    cli('run', inv, *LOCK, *ADD, '--store', str(store), '--run-id', 'add-1', *CAPS, '--json')
record('trace', 'trace --store is a loop', cli('trace', '--store', str(L), '--run-id', 'x', '--json'), {'E_HOST_IO'})
record('trace', 'trace --store inside a loop directory', cli('trace', '--store', str(LD / 'apps.sqlite'), '--run-id', 'add-1', '--json'), {'E_HOST_IO'})
record('trace', 'trace --source is a loop', cli('trace', '--store', str(store), '--run-id', 'add-1', '--source', str(L), '--json'), {'E_IMPORT', 'E_HOST_IO'})
record('trace', 'trace --root is a loop', cli('trace', '--store', str(store), '--run-id', 'add-1', '--source', inv, '--root', str(L), '--json'), {'E_IMPORT', 'E_HOST_IO'})
record('trace', 'trace --source inside a loop directory', cli('trace', '--store', str(store), '--run-id', 'add-1', '--source', str(LD / 'inventory.prm'), '--root', str(LD), '--json'), {'E_IMPORT', 'E_HOST_IO'})
record('trace', 'trace text view, --store is a loop', cli('trace', '--store', str(L), '--run-id', 'x'), {'E_HOST_IO'})
record('L1', 'runtime-inspect --store is a loop (general_runtime.inspect_general)', cli('runtime-inspect', '--store', str(L), '--run-id', 'add-1', '--json'), {'E_HOST_IO'})
record('L1', 'runtime-inspect --store inside a loop directory', cli('runtime-inspect', '--store', str(LD / 'a.sqlite'), '--run-id', 'add-1', '--json'), {'E_HOST_IO'})
record('L1', 'inspect --store is a loop (runtime.inspect_store)', cli('inspect', '--store', str(L), '--run-id', 'x', '--json'), {'E_HOST_IO'})
record('L1', 'inspect --store inside a loop directory', cli('inspect', '--store', str(LD / 'a.sqlite'), '--run-id', 'x', '--json'), {'E_HOST_IO'})
record('cli', 'store-info --store is a loop', cli('store-info', '--store', str(L), '--json'), {'E_HOST_IO'})
record('cli', 'migrate --store is a loop', cli('migrate', '--store', str(L), '--to', 'meta-1', '--json'), {'E_HOST_IO'})
record('cli', 'migrate --backup is a loop (real store)', cli('migrate', '--store', str(WORK / 'copy.sqlite'), '--to', 'meta-1', '--backup', str(L), '--json') if shutil.copyfile(store, WORK / 'copy.sqlite') else None, set())
record('cli', 'reconcile --store is a loop', cli('reconcile', '--store', str(L), '--run-id', 'x', '--address', 'a', '--receipt', str(FIX / 'inventory-add.json'), '--attest', '--json'), set())
record('cli', 'reconcile --receipt is a loop', cli('reconcile', '--store', str(store), '--run-id', 'add-1', '--address', 'a', '--receipt', str(L), '--attest', '--json'), {'E_HOST_IO'})
record('cli', 'check <file> is a loop', cli('check', str(L), '--json'), {'E_IMPORT', 'E_HOST_IO'})
record('cli', 'check --root is a loop', cli('check', inv, '--root', str(L), '--json'), {'E_IMPORT', 'E_HOST_IO'})
record('cli', 'check --lock is a loop', cli('check', inv, '--root', str(APPS), '--lock', str(L), '--json'), {'E_LOCK_MISSING', 'E_HOST_IO'})
record('cli', 'run --lock is a loop', cli('run', inv, '--lock', str(L), *ADD, '--store', str(WORK / 'c0.sqlite'), '--run-id', 'c-0', *CAPS, '--json'), {'E_LOCK_MISSING', 'E_HOST_IO'})
record('cli', 'run --input-file is a loop', cli('run', inv, *LOCK, '--input-file', str(L), '--store', str(WORK / 'c1.sqlite'), '--run-id', 'c-1', *CAPS, '--json'), {'E_HOST_IO'})
record('cli', 'run --capabilities is a loop', cli('run', inv, *LOCK, *ADD, '--store', str(WORK / 'c2.sqlite'), '--run-id', 'c-2', '--capabilities', str(L), '--json'), {'E_HOST_IO', 'E_CONFIG'})
record('cli', 'run --capabilities inside a loop directory', cli('run', inv, *LOCK, *ADD, '--store', str(WORK / 'c2b.sqlite'), '--run-id', 'c-2b', '--capabilities', str(LD / 'caps.json'), '--json'), {'E_HOST_IO', 'E_CONFIG'})
record('cli', 'run --store is a loop', cli('run', inv, *LOCK, *ADD, '--store', str(L), '--run-id', 'c-3', *CAPS, '--json'), {'E_HOST_IO'})
record('cli', 'run --store inside a loop directory', cli('run', inv, *LOCK, *ADD, '--store', str(LD / 's.sqlite'), '--run-id', 'c-3b', *CAPS, '--json'), {'E_HOST_IO'})
record('cli', 'lock --output is a loop', cli('lock', inv, '--root', str(APPS), '--output', str(L), '--json'), {'E_HOST_IO', 'E_LOCK_MISMATCH', 'E_LOCK_MISSING'})
record('cli', 'lock <file> is a loop', cli('lock', str(L), '--output', str(WORK / 'l.lock'), '--json'), {'E_IMPORT', 'E_HOST_IO'})
record('cli', 'fmt <file> is a loop', cli('fmt', str(L), '--json'), {'E_HOST_IO', 'E_IMPORT'})
record('cli', 'fmt --root is a loop', cli('fmt', inv, '--root', str(L), '--json'), {'E_HOST_IO', 'E_IMPORT'})
record('cli', 'verify <file> is a loop', cli('verify', str(L), '--json'), {'E_HOST_IO'})

# ------------------------------------------------------------------ L1: capabilities root that is a loop; file resources under / through loops
reader = WORK / 'reader.prm'
reader.write_text('module main; task main() -> Outcome<Text> effects [file.read] { return read_text("data"); }')
rlock = WORK / 'reader.lock'
cli('lock', str(reader), '--root', str(WORK), '--output', str(rlock), '--json')
RL = ['--lock', str(rlock)]


def caps(name, **body):
    path = WORK / (name + '.json')
    path.write_text(json.dumps(body))
    return str(path)


def run_reader(tag, capabilities):
    return cli('run', str(reader), *RL, '--inputs', '{}', '--store', str(WORK / (tag + '.sqlite')), '--run-id', tag, '--capabilities', capabilities, '--json')


def result_of(r):
    return (r['body'] or {}).get('result') if isinstance(r.get('body'), dict) else None


r_loop_noread = cli('run', inv, *LOCK, *ADD, '--store', str(WORK / 'c4.sqlite'), '--run-id', 'c-4', '--capabilities', caps('caps-loop-root', grants={'state.read': ['warehouse'], 'state.write': ['warehouse'], 'file.read': ['data']}, files={'data': 'x.txt'}, root=str(LD)), '--json')
record('L1', 'capabilities root is a loop directory, program reads no file -> accepted like an absent root (design: native rule)', r_loop_noread, set(), accept_exit0=True)
r_loop_read = run_reader('c-5', caps('caps-loop-root', grants={'file.read': ['data']}, files={'data': 'x.txt'}, root=str(LD)))
r_absent_read = run_reader('c-6', caps('caps-absent-root', grants={'file.read': ['data']}, files={'data': 'x.txt'}, root=str(WORK / 'absent')))
record('L1', 'capabilities root is a loop directory, program reads a file -> exit 0, Err(E_FILE_READ) fail-closed', r_loop_read, set(), accept_exit0=True)
same = result_of(r_loop_read) == result_of(r_absent_read) and json.dumps(result_of(r_loop_read)).find('E_FILE_READ') >= 0
results['cases'].append({'area': 'L1', 'name': 'loop root result equals absent-root control and is Err(E_FILE_READ)', 'exit': r_loop_read['exit'], 'code': None, 'status': r_loop_read['status'], 'traceback': False, 'stderr_tail': '', 'ok': same, 'expected': 'equal results', 'detail': (result_of(r_loop_read), result_of(r_absent_read))})
say(f"{'PASS' if same else 'FAIL'}  [L1] loop root == absent root control: {result_of(r_loop_read)} vs {result_of(r_absent_read)}")
realroot = WORK / 'realroot'
realroot.mkdir()
(realroot / 'ok.txt').write_text('hello')
loop(realroot / 'loopfile.txt')
(realroot / 'loopsub').symlink_to('loopsub')
r = run_reader('c-7', caps('caps-real-ok', grants={'file.read': ['data']}, files={'data': 'ok.txt'}, root=str(realroot)))
ok7 = r['exit'] == 0 and r['status'] == 'complete' and 'hello' in json.dumps(result_of(r))
results['cases'].append({'area': 'L1', 'name': 'control: real root, real file -> Ok("hello")', 'exit': r['exit'], 'code': r['code'], 'status': r['status'], 'traceback': r['traceback'], 'stderr_tail': r['stderr_tail'], 'ok': ok7, 'expected': 'Ok hello'})
say(f"{'PASS' if ok7 else 'FAIL'}  [L1] control real root/file: {result_of(r)}")
for tag, files, what in (('c-8', {'data': 'loopfile.txt'}, 'file resource is a loop under a real root'), ('c-9', {'data': 'loopsub/x.txt'}, 'file resource inside a loop subdirectory of a real root'),
                         ('c-10', {'data': str(L)}, 'file resource is an absolute loop outside the root')):
    r = run_reader(tag, caps('caps-' + tag, grants={'file.read': ['data']}, files=files, root=str(realroot)))
    okx = r['exit'] == 0 and not r['traceback'] and ('E_FILE_READ' in json.dumps(result_of(r)) or 'E_SCOPE' in json.dumps(result_of(r)))
    results['cases'].append({'area': 'L1', 'name': what + ' -> Err, no traceback', 'exit': r['exit'], 'code': r['code'], 'status': r['status'], 'traceback': r['traceback'], 'stderr_tail': r['stderr_tail'], 'ok': okx, 'expected': 'Err(E_FILE_READ|E_SCOPE)', 'detail': str(result_of(r))[:200]})
    say(f"{'PASS' if okx else 'FAIL'}  [L1] {what}: exit={r['exit']} code={r['code']} result={str(result_of(r))[:120]} {r['stderr_tail'][:100]}")
# relative root in a capabilities file that itself sits next to a loop (runtime_cli resolves the capabilities file's parent)
capdir = WORK / 'capdir'
capdir.mkdir()
(capdir / 'data.txt').write_text('rel')
relcaps = capdir / 'rel.json'
relcaps.write_text(json.dumps({'grants': {'file.read': ['data']}, 'files': {'data': 'data.txt'}, 'root': '.'}))
r = run_reader('c-11', str(relcaps))
ok11 = r['exit'] == 0 and 'rel' in json.dumps(result_of(r))
results['cases'].append({'area': 'L1', 'name': 'control: relative root in a capabilities file -> Ok("rel")', 'exit': r['exit'], 'code': r['code'], 'status': r['status'], 'traceback': r['traceback'], 'stderr_tail': r['stderr_tail'], 'ok': ok11, 'expected': 'Ok rel'})
say(f"{'PASS' if ok11 else 'FAIL'}  [L1] relative root control: {result_of(r)}")
relloop = capdir / 'relloop.json'
relloop.write_text(json.dumps({'grants': {'file.read': ['data']}, 'files': {'data': 'x.txt'}, 'root': 'loopsub'}))
(capdir / 'loopsub').symlink_to('loopsub')
r = run_reader('c-12', str(relloop))
record('L1', 'relative root in a capabilities file that is a loop subdirectory -> accepted lazily, Err on read, no traceback', r, set(), accept_exit0=True)
# capabilities file reached through a symlink chain to a real file (not a loop): must still work
(capdir / 'via.json').symlink_to('rel.json')
r = run_reader('c-13', str(capdir / 'via.json'))
ok13 = r['exit'] == 0 and 'rel' in json.dumps(result_of(r))
results['cases'].append({'area': 'L1', 'name': 'control: capabilities file reached through a symlink, relative root -> Ok("rel")', 'exit': r['exit'], 'code': r['code'], 'status': r['status'], 'traceback': r['traceback'], 'stderr_tail': r['stderr_tail'], 'ok': ok13, 'expected': 'Ok rel'})
say(f"{'PASS' if ok13 else 'FAIL'}  [L1] capabilities via symlink: {result_of(r)}")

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
    ok = bool(verdict) and 'Traceback' not in stderr
    results['cases'].append({'area': 'lsp', 'name': name, 'exit': p.returncode, 'code': None, 'status': None, 'traceback': 'Traceback' in stderr, 'stderr_tail': stderr[-300:], 'ok': ok, 'expected': None, 'detail': str(detail)[:500], 'replies': len(replies)})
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
for method, params in (('hover', {'position': {'line': 0, 'character': 0}}), ('definition', {'position': {'line': 0, 'character': 0}}), ('completion', {'position': {'line': 0, 'character': 0}}),
                       ('formatting', {'options': {}}), ('didChange', {'contentChanges': [{'text': 'module x;'}]}), ('didClose', {})):
    doc = {'uri': ldoc.as_uri()}
    if method == 'didChange':
        doc['version'] = 2
    msg = req('textDocument/' + method, {'textDocument': doc, **params}, None if method.startswith('did') else 5)
    lsp_case(f'{method} on a loop URI never opened: -32602 error reply (notification: logMessage), server keeps serving',
             init + [msg, open_ok, hover_ok] + tail, ['--root', str(lsp_root)],
             lambda p, by_id, logs, diags, err, m=method: (p.returncode == 0 and served(by_id) and ((5 in by_id and 'error' in by_id[5] and by_id[5]['error']['code'] == -32602) if not m.startswith('did') else any(x.startswith('textDocument/' + m) for x in logs)), (by_id.get(5, {}).get('error'), logs)))
lsp_case('didOpen a document whose directory is a loop: logMessage, server keeps serving',
         init + [req('textDocument/didOpen', {'textDocument': {'uri': (ldir / 'x.prm').as_uri(), 'version': 1, 'languageId': 'primordial', 'text': 'module x;'}}), open_ok, hover_ok] + tail, ['--root', str(lsp_root)],
         lambda p, by_id, logs, diags, err: (p.returncode == 0 and any(m.startswith('textDocument/didOpen:') for m in logs) and served(by_id), logs))
lsp_case('open document imports a module that is a loop: E_IMPORT published, server keeps serving',
         init + [req('textDocument/didOpen', {'textDocument': {'uri': (lsp_root / 'importer.prm').as_uri(), 'version': 1, 'languageId': 'primordial', 'text': (lsp_root / 'importer.prm').read_text()}}), open_ok, hover_ok] + tail, ['--root', str(lsp_root)],
         lambda p, by_id, logs, diags, err: (p.returncode == 0 and served(by_id) and any(d.get('code') in {'E_IMPORT', 'E_HOST_IO'} for d in diags.get((lsp_root / 'importer.prm').as_uri(), [])), {u: [d.get('code') for d in ds] for u, ds in diags.items()}))
lsp_case('definition request on the importer document whose import is a loop: answered (null or error), server keeps serving',
         init + [req('textDocument/didOpen', {'textDocument': {'uri': (lsp_root / 'importer.prm').as_uri(), 'version': 1, 'languageId': 'primordial', 'text': (lsp_root / 'importer.prm').read_text()}}),
                 req('textDocument/definition', {'textDocument': {'uri': (lsp_root / 'importer.prm').as_uri()}, 'position': {'line': 0, 'character': 24}}, 6), open_ok, hover_ok] + tail, ['--root', str(lsp_root)],
         lambda p, by_id, logs, diags, err: (p.returncode == 0 and served(by_id) and 6 in by_id, by_id.get(6)))
lsp_case('initialize with a loop rootUri: strict interpreter -> -32602 then -32002; tolerant -> result',
         [req('initialize', {'rootUri': ldir.as_uri()}, 1), req('textDocument/hover', {'textDocument': {'uri': ok_doc.as_uri()}, 'position': {'line': 0, 'character': 0}}, 2), req('shutdown', {}, 3), req('exit')], [],
         lambda p, by_id, logs, diags, err: ((('error' in by_id.get(1, {}) and by_id[1]['error']['code'] == -32602 and by_id.get(2, {}).get('error', {}).get('code') == -32002 and p.returncode == 1) if tolerant.startswith('strict')
                                              else ('result' in by_id.get(1, {}) and p.returncode == 0)), {k: v.get('error') or 'result' for k, v in by_id.items()}))
lsp_case('initialize with a rootUri under a loop: same handling',
         [req('initialize', {'rootUri': (ldir / 'ws').as_uri()}, 1), req('shutdown', {}, 3), req('exit')], [],
         lambda p, by_id, logs, diags, err: ((('error' in by_id.get(1, {}) and by_id[1]['error']['code'] == -32602) if tolerant.startswith('strict') else 'result' in by_id.get(1, {})), {k: v.get('error') or 'result' for k, v in by_id.items()}))
lsp_case('--root is a loop: strict -> E_HOST_IO text diagnostic, no server; tolerant -> serves',
         [req('initialize', {}, 1), req('initialized'), open_ok, hover_ok] + tail, ['--root', str(ldir)],
         lambda p, by_id, logs, diags, err: (((p.returncode == 1 and err.startswith('E_HOST_IO') and not by_id) if tolerant.startswith('strict') else (p.returncode == 0 and 1 in by_id)), (p.returncode, err[:80], sorted(by_id))))
lsp_case('lsp --foreign-registry is a loop: E_HOST_IO before the server starts',
         [req('initialize', {}, 1)] + tail, ['--foreign-registry', str(L)],
         lambda p, by_id, logs, diags, err: (p.returncode == 1 and err.startswith('E_HOST_IO') and not by_id, (p.returncode, err[:80])))

results['summary'] = {'cases': len(results['cases']), 'failed': [c['name'] for c in results['cases'] if not c['ok']]}
say(f"SUMMARY {results['summary']}")
for c in results['cases']:
    c.pop('body', None)
(LANE / 'results' / f'{LABEL}.json').write_text(json.dumps(results, indent=1, ensure_ascii=False).replace(HOME, '~'))
(LANE / 'logs' / f'{LABEL}.log').write_text('\n'.join(log).replace(HOME, '~') + '\n')
