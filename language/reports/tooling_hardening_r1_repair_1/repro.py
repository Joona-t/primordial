# SPDX-License-Identifier: Apache-2.0
"""Repair-round-1 reproduction for lane tooling_hardening_r1 (defects T1, T2, L1 of
validation/tooling_hardening_scrutiny_r1/report.md). Usage: repro.py <python> <label>.
Builds its own stores through the real CLI / library under /private/tmp/tooling_hardening_r1_repair_1/<label>/
and prints one line per case; the JSON summary is the last line."""
import json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path

PY, LABEL = sys.argv[1], sys.argv[2]
REPO = Path(__file__).resolve().parents[3]
LANG = REPO / 'language'
APPS = LANG / 'apps'
FIX = APPS / 'fixtures'
WORK = Path('/private/tmp/tooling_hardening_r1_repair_1') / LABEL
shutil.rmtree(WORK, ignore_errors=True)
WORK.mkdir(parents=True)
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
ENV['PYTHONPATH'] = str(LANG)
results = {}


def cli(*args):
    p = subprocess.run([PY, '-m', 'primordial', *args], cwd=REPO, env=ENV, capture_output=True, text=True, timeout=120)
    code = None
    try:
        body = json.loads(p.stdout)
        code = body.get('diagnostic', {}).get('code') if isinstance(body, dict) else None
        status = body.get('status') if isinstance(body, dict) else None
    except ValueError:
        body, status = None, None
    return {'exit': p.returncode, 'code': code, 'status': status, 'traceback': 'Traceback' in p.stderr,
            'stderr_tail': p.stderr.strip().splitlines()[-1] if p.stderr.strip() else ''}


def record(name, outcome):
    results[name] = outcome
    print(name, '->', json.dumps(outcome))


inv = str(APPS / 'inventory.prm')
lock = WORK / 'inventory.lock'
cli('lock', inv, '--root', str(APPS), '--output', str(lock), '--json')
LOCK = ['--lock', str(lock)]
CAPS = ['--capabilities', str(FIX / 'capabilities.json')]
apps = WORK / 'apps.sqlite'
for _ in range(2):
    cli('run', inv, *LOCK, '--input-file', str(FIX / 'inventory-add.json'), '--store', str(apps), '--run-id', 'add-1', *CAPS, '--json')

# Library-built store: a lost receipt (intent without receipt) and a receipted run with probe keys.
PROBE = {'passphrase': 'RP-PASSPHRASE-1', 'jwt': 'RP-JWT-2', 'assertion': 'RP-ASSERTION-3', 'otp': 'RP-OTP-4',
         'https://k.invalid/?token=RP-URLKEY-5': 'value-under-url-key', 'model': 'fixture', 'usage': {'tokens': 2}}
unc = WORK / 'uncertain.sqlite'
builder = r'''
import json, sys
sys.path.insert(0, %r)
from primordial.general import check_source
from primordial.general_runtime import execute_general, runtime_intrinsics, Capabilities
from primordial.providers import OfflineProvider, ProviderResult
from primordial.frontend import Diagnostic
PROBE = json.loads(%r)
class Probe(OfflineProvider):
    identity = 'repair-probe-v1'
    def derive(self, text, **kw):
        return ProviderResult(text.upper(), PROBE)
src = 'module main; task main(x: Text) -> Text effects [store.write,store.read,model.call] { let a=remember(x); let b=derive(a); return artifact_text(b); }'
program = check_source(src, intrinsics=runtime_intrinsics())
grants = Capabilities.unrestricted_names(['store.write', 'store.read', 'model.call'])
def lose(phase, address):
    if phase == 'after_response': raise RuntimeError('receipt lost')
try:
    execute_general(program, {'x': 'hello lost'}, %r, 'lost', grants, adapter=Probe(), fault=lose)
except Diagnostic as exc:
    assert exc.code == 'E_EFFECT_UNCERTAIN', exc.code
execute_general(program, {'x': 'hello probe'}, %r, 'probe', grants, adapter=Probe())
''' % (str(LANG), json.dumps(PROBE), str(unc), str(unc))
subprocess.run([PY, '-c', builder], check=True, env=ENV, cwd=REPO)


def tamper(src, name, sql):
    copy = WORK / (name + '.sqlite')
    shutil.copyfile(src, copy)
    db = sqlite3.connect(str(copy))
    db.execute(sql)
    db.commit()
    db.close()
    return copy


# ---- T1: SQL NULL address
for name, src, run, sql in (('t1-events', apps, 'add-1', "UPDATE g_events SET address=NULL WHERE run='add-1' AND rowid=(SELECT MIN(rowid) FROM g_events WHERE run='add-1')"),
                            ('t1-intents', unc, 'lost', "UPDATE g_intents SET address=NULL WHERE run='lost'"),
                            ('t1-receipts', unc, 'probe', "UPDATE g_provider_receipts SET address=NULL WHERE run='probe'"),
                            ('t1-reconciliations', unc, 'probe', "INSERT INTO g_reconciliations VALUES (NULL,'probe',(SELECT address FROM g_events WHERE run='probe' AND op='derive'),'{}')")):
    copy = tamper(src, name, sql)
    record('T1 ' + name + ' json', cli('trace', '--store', str(copy), '--run-id', run, '--json'))
    record('T1 ' + name + ' text', cli('trace', '--store', str(copy), '--run-id', run))

# ---- T2: probe keys in the default view
p = subprocess.run([PY, '-m', 'primordial', 'trace', '--store', str(unc), '--run-id', 'probe', '--json'], cwd=REPO, env=ENV, capture_output=True, text=True)
visible = [m for m in ('RP-PASSPHRASE-1', 'RP-JWT-2', 'RP-ASSERTION-3', 'RP-OTP-4', 'RP-URLKEY-5') if m in p.stdout]
record('T2 default json: markers visible', {'exit': p.returncode, 'visible': visible})
p = subprocess.run([PY, '-m', 'primordial', 'trace', '--store', str(unc), '--run-id', 'probe'], cwd=REPO, env=ENV, capture_output=True, text=True)
record('T2 default text: markers visible', {'exit': p.returncode, 'visible': [m for m in ('RP-PASSPHRASE-1', 'RP-JWT-2', 'RP-ASSERTION-3', 'RP-OTP-4', 'RP-URLKEY-5') if m in p.stdout]})
p = subprocess.run([PY, '-m', 'primordial', 'trace', '--store', str(unc), '--run-id', 'probe', '--json', '--show-receipts'], cwd=REPO, env=ENV, capture_output=True, text=True)
record('T2 --show-receipts: markers visible', {'exit': p.returncode, 'visible': [m for m in ('RP-PASSPHRASE-1', 'RP-JWT-2', 'RP-ASSERTION-3', 'RP-OTP-4', 'RP-URLKEY-5') if m in p.stdout]})

# ---- L1: symlink loops
loop = WORK / 'loop'
loop.symlink_to('loop')
loopdir = WORK / 'loopdir'
loopdir.symlink_to('loopdir')
record('L1 runtime-inspect --store loop', cli('runtime-inspect', '--store', str(loop), '--run-id', 'add-1', '--json'))
record('L1 inspect --store loop', cli('inspect', '--store', str(loop), '--run-id', 'x', '--json'))
caps = WORK / 'caps-loop-root.json'
caps.write_text(json.dumps({'grants': {'state.read': ['warehouse'], 'state.write': ['warehouse'], 'file.read': ['data']}, 'files': {'data': 'x.txt'}, 'root': str(loopdir)}))
record('L1 run with capabilities root = loop dir (no file read)', cli('run', inv, *LOCK, '--input-file', str(FIX / 'inventory-add.json'), '--store', str(WORK / 'c4.sqlite'), '--run-id', 'c-4', '--capabilities', str(caps), '--json'))
# The same loop root when the program does read a file: the read must fail closed, never traceback.
reader = WORK / 'reader.prm'
reader.write_text('module main; task main() -> Outcome<Text> effects [file.read] { return read_text("data"); }')
rlock = WORK / 'reader.lock'
cli('lock', str(reader), '--root', str(WORK), '--output', str(rlock), '--json')
record('L1 run with capabilities root = loop dir (file read)', cli('run', str(reader), '--lock', str(rlock), '--inputs', '{}', '--store', str(WORK / 'c5.sqlite'), '--run-id', 'c-5', '--capabilities', str(caps), '--json'))
# Control: a missing root is accepted lazily and the read fails closed (behaviour that must not change).
caps_missing = WORK / 'caps-missing-root.json'
caps_missing.write_text(json.dumps({'grants': {'file.read': ['data']}, 'files': {'data': 'x.txt'}, 'root': str(WORK / 'absent')}))
record('L1 control: capabilities root absent (file read)', cli('run', str(reader), '--lock', str(rlock), '--inputs', '{}', '--store', str(WORK / 'c6.sqlite'), '--run-id', 'c-6', '--capabilities', str(caps_missing), '--json'))
print(json.dumps({'label': LABEL, 'python': PY, 'results': results}))
