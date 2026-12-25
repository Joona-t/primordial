# SPDX-License-Identifier: Apache-2.0
"""Repair-round-2 reproduction for lane tooling_hardening_r1 (defect B1 of
validation/tooling_hardening_revalidation_r1/report.md: a BLOB in a NOT NULL text column of the journal).
Usage: repro.py <python> <label>. Builds its own stores through the real CLI / library under
/private/tmp/tooling_hardening_r1_repair_2/<label>/, tampers a copy per case exactly as the validator did
(UPDATE/INSERT with X'..' literals), runs `trace` in both views and prints one line per case; the JSON
summary is the last line. The six validator sites come first, then siblings the validator did not list
(g_children.id NULL/BLOB, artifacts.body BLOB, the schema-1 tables) and two controls that already passed."""
import json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path

PY, LABEL = sys.argv[1], sys.argv[2]
REPO = Path(__file__).resolve().parents[3]
LANG = REPO / 'language'
APPS = LANG / 'apps'
FIX = APPS / 'fixtures'
SEED = LANG / 'tests' / 'fixtures' / 'stores' / 'seed-5e709ec-remembrance-paused.sqlite'
WORK = Path('/private/tmp/tooling_hardening_r1_repair_2') / LABEL
shutil.rmtree(WORK, ignore_errors=True)
WORK.mkdir(parents=True)
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
ENV['PYTHONPATH'] = str(LANG)
results = {}


def cli(*args):
    p = subprocess.run([PY, '-m', 'primordial', *args], cwd=REPO, env=ENV, capture_output=True, text=True, timeout=120)
    code = message = status = body = None
    try:
        body = json.loads(p.stdout)
        if isinstance(body, dict):
            code = body.get('diagnostic', {}).get('code')
            message = body.get('diagnostic', {}).get('message')
            status = body.get('status')
    except ValueError:
        pass
    out = {'exit': p.returncode, 'code': code, 'message': message, 'status': status, 'traceback': 'Traceback' in p.stderr,
           'stderr_tail': p.stderr.strip().splitlines()[-1][:160] if p.stderr.strip() else ''}
    if isinstance(body, dict) and isinstance(body.get('artifacts'), list):
        out['artifacts'] = [{k: a.get(k) for k in ('id', 'integrity', 'bytes')} for a in body['artifacts']]
    return out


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

# Library-built store: a lost receipt (intent without receipt) and a receipted run.
unc = WORK / 'uncertain.sqlite'
builder = r'''
import sys
sys.path.insert(0, %r)
from primordial.general import check_source
from primordial.general_runtime import execute_general, runtime_intrinsics, Capabilities
from primordial.providers import OfflineProvider, ProviderResult
from primordial.frontend import Diagnostic
class Probe(OfflineProvider):
    identity = 'repair-probe-v2'
    def derive(self, text, **kw):
        return ProviderResult(text.upper(), {'model': 'fixture'})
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
''' % (str(LANG), str(unc), str(unc))
subprocess.run([PY, '-c', builder], check=True, env=ENV, cwd=REPO)
legacy = WORK / 'legacy.sqlite'
shutil.copyfile(SEED, legacy)


def tamper(src, name, *sqls):
    copy = WORK / (name + '.sqlite')
    shutil.copyfile(src, copy)
    db = sqlite3.connect(str(copy))
    for sql in sqls:
        db.execute(sql)
    db.commit()
    db.close()
    return copy


FIRST = "rowid=(SELECT MIN(rowid) FROM g_events WHERE run='add-1')"
OUT_ADDR = "'entry:main::main/main:1:0'"
cases = [
    # --- the six B1 sites, as the validator tampered them
    ('B1 g_events.op BLOB', apps, 'add-1', "UPDATE g_events SET op=X'6465726976' WHERE run='add-1' AND " + FIRST),
    ('B1 g_events.input_hash BLOB', apps, 'add-1', "UPDATE g_events SET input_hash=X'00' WHERE run='add-1' AND " + FIRST),
    ('B1 g_outbox.text BLOB', unc, 'probe', "INSERT INTO g_outbox VALUES ('probe'," + OUT_ADDR + ",'sha256:abc',X'00')"),
    ('B1 g_children.source BLOB', unc, 'probe', "INSERT INTO g_children VALUES ('probe','c1',X'00','running')"),
    ('B1 g_children.state BLOB', unc, 'probe', "INSERT INTO g_children VALUES ('probe','c2','sha256:abc',X'00')"),
    ('B1 g_children.id BLOB', unc, 'probe', "INSERT INTO g_children VALUES ('probe',X'00','sha256:abc','running')"),
    # --- siblings the validator did not list
    ('sibling g_children.id NULL', unc, 'probe', "INSERT INTO g_children VALUES ('probe',NULL,'sha256:abc','running')"),
    ('sibling artifacts.body BLOB (general, referenced by outbox)', unc, 'probe',
     "INSERT INTO artifacts VALUES ('sha256:blob', X'00')", "INSERT INTO g_outbox VALUES ('probe'," + OUT_ADDR + ",'sha256:blob','t')"),
    ('sibling g_events.result BLOB holding valid JSON', apps, 'add-1', "UPDATE g_events SET result=X'7b7d' WHERE run='add-1' AND " + FIRST),
    ('sibling legacy outbox.text BLOB', legacy, 'remembrance',
     "INSERT INTO outbox VALUES ('remembrance', 3, 'sha256:593c4def3eed5b7f71b15bdece25c6bc4892529c908d5eccd2e875597d3e981a', X'00')"),
    ('sibling legacy runs.adapter BLOB', legacy, 'remembrance', "UPDATE runs SET adapter=X'00' WHERE id='remembrance'"),
    ('sibling legacy runs.version BLOB', legacy, 'remembrance', "UPDATE runs SET version=X'00' WHERE id='remembrance'"),
    ('sibling legacy artifacts.body BLOB', legacy, 'remembrance',
     "UPDATE artifacts SET body=X'00' WHERE id='sha256:593c4def3eed5b7f71b15bdece25c6bc4892529c908d5eccd2e875597d3e981a'"),
    # --- controls that already passed (must stay E_JOURNAL)
    ('control g_events.address BLOB', apps, 'add-1', "UPDATE g_events SET address=X'00ff' WHERE run='add-1' AND " + FIRST),
    ('control g_events.result BLOB invalid UTF-8', apps, 'add-1', "UPDATE g_events SET result=X'ff' WHERE run='add-1' AND " + FIRST),
    ('control legacy steps.result BLOB invalid UTF-8', legacy, 'remembrance', "UPDATE steps SET result=X'ff' WHERE run='remembrance' AND step=0"),
]
for index, (name, src, run, *sqls) in enumerate(cases):
    copy = tamper(src, f'case-{index}', *sqls)
    record(name + ' | json', cli('trace', '--store', str(copy), '--run-id', run, '--json'))
    record(name + ' | text', cli('trace', '--store', str(copy), '--run-id', run))
# The one legacy text column left unchecked: effects.state is bounded by CHECK(state IN ('pending','complete')),
# so a BLOB is refused by SQLite itself; record that refusal rather than assume it.
try:
    tamper(legacy, 'effects-blob', "INSERT INTO effects VALUES ('remembrance', 2, X'00')")
    record('observation legacy effects.state BLOB', {'refused_by_schema': False})
except sqlite3.IntegrityError as exc:
    record('observation legacy effects.state BLOB', {'refused_by_schema': True, 'error': str(exc)})
# Untampered controls: the stores still trace.
record('control untampered apps add-1 | json', cli('trace', '--store', str(apps), '--run-id', 'add-1', '--json'))
record('control untampered legacy | json', cli('trace', '--store', str(legacy), '--run-id', 'remembrance', '--json'))
print(json.dumps({'label': LABEL, 'python': PY, 'tracebacks': sorted(k for k, v in results.items() if v.get('traceback')),
                  'results': results}))
