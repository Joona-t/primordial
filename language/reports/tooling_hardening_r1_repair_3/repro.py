# SPDX-License-Identifier: Apache-2.0
"""Repair round 3 of lane tooling_hardening_r1: reproduce revalidation-r2 defect B2 (legacy INTEGER step columns
holding text/BLOB/REAL, effects.state written past its CHECK) through the real CLI, in three views, and record the
outcome per case. Usage: <python> repro.py <label>  (run from the repository root; writes <label>.log beside itself).

Every case copies the schema-1 seed fixture, applies one tamper (an UPDATE/INSERT with rowcount >= 1, optionally
behind PRAGMA ignore_check_constraints=ON) and traces the run with --json, as text, and with --json --source.
The script never edits product; it only observes. Siblings the validator did not list are included on purpose."""
import json
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LANGUAGE = ROOT / 'language'
SEED = LANGUAGE / 'tests' / 'fixtures' / 'stores' / 'seed-5e709ec-remembrance-paused.sqlite'
SOURCE = LANGUAGE / 'examples' / 'remembrance.prm'
ART = 'sha256:593c4def3eed5b7f71b15bdece25c6bc4892529c908d5eccd2e875597d3e981a'
SCRATCH = Path('/private/tmp/tooling_hardening_r1_repair_3') / sys.argv[1]
SCRATCH.mkdir(parents=True, exist_ok=True)
LOG = open(HERE / (sys.argv[1] + '.log'), 'w')


def say(*parts):
    line = ' '.join(str(p) for p in parts)
    print(line)
    LOG.write(line + '\n')


def tamper(name, sqls, pragmas=()):
    copy = SCRATCH / (name + '.sqlite')
    shutil.copyfile(SEED, copy)
    db = sqlite3.connect(str(copy))
    try:
        for pragma in pragmas:
            db.execute(pragma)
        for sql in sqls:
            count = db.execute(sql).rowcount
            if count < 1:
                raise RuntimeError('tamper hit no row: ' + sql)
        db.commit()
    finally:
        db.close()
    return copy


def trace(copy, *extra):
    env = {'PYTHONPATH': str(LANGUAGE), 'PATH': '/usr/bin:/bin'}
    p = subprocess.run([sys.executable, '-m', 'primordial', 'trace', '--store', str(copy), '--run-id', 'remembrance', *extra],
                       cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    out = {'exit': p.returncode, 'traceback': 'Traceback' in p.stderr, 'stderr_last': p.stderr.strip().splitlines()[-1][:140] if p.stderr.strip() else ''}
    if '--json' in extra and p.stdout.strip():
        body = json.loads(p.stdout)
        if 'diagnostic' in body:
            out['code'], out['message'] = body['diagnostic']['code'], body['diagnostic']['message']
        else:
            out['status'] = body['status']
            out['effects'] = [c.get('effect') for c in body['calls']]
    elif p.stdout.strip():
        out['status_line'] = next((l.strip()[:100] for l in p.stdout.splitlines() if 'status:' in l), '')
        out['effects'] = [l.strip()[:80] for l in p.stdout.splitlines() if 'effect=' in l]
    return out


CASES = [  # (name, sqls, pragmas)
    ('LI0-steps.step-text', ["UPDATE steps SET step='a' WHERE run='remembrance' AND step=3"], ()),
    ('LI1-steps.step-blob', ["UPDATE steps SET step=X'00' WHERE run='remembrance' AND step=3"], ()),
    ('LI2-effects.step-text', ["UPDATE effects SET step='a' WHERE run='remembrance'"], ()),
    ('LI3-outbox.step-text', ["INSERT INTO outbox VALUES ('remembrance','a','" + ART + "','t')"], ()),
    ('LI4-steps.step-real', ["UPDATE steps SET step=1.5 WHERE run='remembrance' AND step=3"], ()),
    ('L-effects.state-blob-past-check', ["UPDATE effects SET state=X'00' WHERE run='remembrance'"], ('PRAGMA ignore_check_constraints=ON',)),
    ('sibling-steps.step-negative', ["UPDATE steps SET step=-1 WHERE run='remembrance' AND step=3"], ()),
    ('sibling-effects.step-real', ["UPDATE effects SET step=1.5 WHERE run='remembrance'"], ()),
    ('sibling-effects.state-text-outside-set', ["UPDATE effects SET state='done' WHERE run='remembrance'"], ('PRAGMA ignore_check_constraints=ON',)),
    ('sibling-outbox.step-blob', ["INSERT INTO outbox VALUES ('remembrance',X'00','" + ART + "','t')"], ()),
]

say('label', sys.argv[1], 'python', sys.version.split()[0])
tracebacks = 0
for name, sqls, pragmas in CASES:
    copy = tamper(name, sqls, pragmas)
    views = {'json': trace(copy, '--json'), 'text': trace(copy), 'json+source': trace(copy, '--json', '--source', str(SOURCE))}
    tracebacks += sum(v['traceback'] for v in views.values())
    say('CASE', name, '|', ' ; '.join(sqls), ('| ' + ' ; '.join(pragmas)) if pragmas else '')
    for view, result in views.items():
        say('   ', view.ljust(12), json.dumps(result, sort_keys=True))

say('CONTROL effects.state BLOB without the pragma:')
try:
    tamper('control-check', ["UPDATE effects SET state=X'00' WHERE run='remembrance'"])
    say('    APPLIED (unexpected)')
except sqlite3.IntegrityError as exc:
    say('    refused by SQLite:', exc)
say('CONTROL untampered fixture:')
copy = tamper('control-untampered', ["UPDATE runs SET id=id WHERE id='remembrance'"])
for view, result in {'json': trace(copy, '--json'), 'text': trace(copy), 'json+source': trace(copy, '--json', '--source', str(SOURCE))}.items():
    say('   ', view.ljust(12), json.dumps(result, sort_keys=True))
say('TRACEBACKS', tracebacks, 'of', 3 * len(CASES), 'tampered views')
LOG.close()
