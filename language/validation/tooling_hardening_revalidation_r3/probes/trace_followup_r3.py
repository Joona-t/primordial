# SPDX-License-Identifier: Apache-2.0
"""Follow-up to trace_probe_r3.py: records formally what the first run's non-PASS lines turned out to be — SQLite
affinity coercions the probe had mis-predicted (controls), two new tracebacks (receipts beyond the declared steps with
--source; artifacts.body NULL through a NOT NULL bypass, both schemas), the pass_phrase family of key spellings, and
the intent projection under --show-receipts. Usage: trace_followup_r3.py <python> <label> (after trace_probe_r3.py)."""
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

PY, LABEL = sys.argv[1], sys.argv[2]
HOME = os.path.expanduser('~')
LANG = Path(HOME) / 'Documents/primordial/language'
WORK = Path('/private/tmp/tooling_hardening_revalidation_r3/trace') / LABEL
SEED = LANG / 'tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite'
SRC = str(LANG / 'examples/remembrance.prm')
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
ENV['PYTHONPATH'] = str(LANG)
results = {'checks': [], 'observations': {}}
log = []


def say(line):
    log.append(line)
    print(line, flush=True)


def check(name, ok, detail=''):
    results['checks'].append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:900]})
    say(f"{'PASS' if ok else 'FAIL'}  {name}  {str(detail)[:400]}")


def trace(store, run, *extra):
    p = subprocess.run([PY, '-m', 'primordial', 'trace', '--store', str(store), '--run-id', run, *extra], cwd=str(WORK), env=ENV, capture_output=True, text=True, timeout=120)
    body = None
    try:
        body = json.loads(p.stdout)
    except ValueError:
        pass
    last = p.stderr.strip().splitlines()[-1] if p.stderr.strip() else ''
    where = [l.strip() for l in p.stderr.splitlines() if 'trace.py' in l]
    return {'exit': p.returncode, 'body': body, 'tb': 'Traceback' in p.stderr, 'last': last, 'where': where[-1].replace(HOME, '~') if where else '', 'stdout': p.stdout}


VIEWS = {'json': ('--json',), 'text': (), 'json+source': ('--json', '--source', SRC), 'text+source': ('--source', SRC)}
apps = WORK / 'stores/apps.sqlite'
A0 = sqlite3.connect(str(apps)).execute("select address from g_events where run='add-1' order by rowid").fetchone()[0]

# 1. affinity coercions (controls): the first probe predicted E_JOURNAL; SQLite stored an int
for name, sql in (('coerce-lead-space', "UPDATE steps SET step=' 2' WHERE run='remembrance' AND step=2"), ('coerce-neg-zero', "UPDATE steps SET step=-0.0 WHERE run='remembrance' AND step=0")):
    copy = WORK / (name + '.sqlite')
    shutil.copyfile(SEED, copy)
    db = sqlite3.connect(str(copy))
    db.execute(sql)
    db.commit()
    typed = db.execute("SELECT typeof(step), step FROM steps WHERE run='remembrance' ORDER BY step").fetchall()
    db.close()
    outs = {v: (r['exit'], r['tb']) for v, r in ((v, trace(copy, 'remembrance', *e)) for v, e in VIEWS.items())}
    check(f'C1 {name}: SQLite INTEGER affinity stored an integer ({typed}); traced exit 0 in 4 views, no traceback', all(t == 'integer' for t, _ in typed) and all(o == (0, False) for o in outs.values()), outs)
for value in ('7', '1.5'):
    copy = WORK / f'coerce-state-{value}.sqlite'
    shutil.copyfile(SEED, copy)
    db = sqlite3.connect(str(copy))
    db.execute('PRAGMA ignore_check_constraints=ON')
    db.execute(f"UPDATE effects SET state={value} WHERE run='remembrance'")
    db.commit()
    typed = db.execute("SELECT typeof(state), state FROM effects").fetchall()
    db.close()
    r = trace(copy, 'remembrance', '--json')
    check(f'C1 effects.state={value}: TEXT affinity stored text ({typed}); E_JOURNAL "state is not pending or complete"', typed[0][0] == 'text' and r['exit'] == 1 and r['body']['diagnostic']['message'] == 'Malformed effect: state is not pending or complete', (typed, r['body'] and r['body'].get('diagnostic')))

# 2. new traceback B3: more step receipts than declared steps, with --source
copy = WORK / 'b3-nine-receipts.sqlite'
shutil.copyfile(SEED, copy)
db = sqlite3.connect(str(copy))
for i in range(4, 9):
    db.execute("INSERT INTO steps VALUES ('remembrance', ?, '{\"data\":null,\"type\":\"Unit\"}')", (i,))
db.commit()
db.close()
for view, extra in VIEWS.items():
    r = trace(copy, 'remembrance', *extra)
    if 'source' in view:
        check(f'B3 9 receipts / 8 declared, {view}: Python traceback (IndexError) — a defect', r['tb'] and 'IndexError' in r['last'], (r['exit'], r['last'][:80], r['where']))
    else:
        check(f'B3 9 receipts / 8 declared, {view}: without --source the run traces (exit 0, no traceback)', r['exit'] == 0 and not r['tb'], (r['exit'], r['body'] and r['body']['status']))
for n, label in ((8, 'exactly 8 receipts (= declared)'), (10, '10 receipts')):
    copy = WORK / f'b3-{n}.sqlite'
    shutil.copyfile(SEED, copy)
    db = sqlite3.connect(str(copy))
    for i in range(4, n):
        db.execute("INSERT INTO steps VALUES ('remembrance', ?, '{\"data\":null,\"type\":\"Unit\"}')", (i,))
    db.commit()
    db.close()
    r = trace(copy, 'remembrance', '--json', '--source', SRC)
    results['observations'][f'B3 {label} with --source'] = (r['exit'], r['tb'], r['last'][:60], r['body'] and r['body'].get('status'))
    say(f"OBS   B3 {label} with --source -> exit {r['exit']} tb={r['tb']} {r['last'][:60]} status={r['body'] and r['body'].get('status')}")

# 3. new traceback B4: artifacts.body NULL through a NOT NULL bypass (writable_schema), both schemas
ART = 'sha256:593c4def3eed5b7f71b15bdece25c6bc4892529c908d5eccd2e875597d3e981a'
copy = WORK / 'b4-legacy.sqlite'
shutil.copyfile(SEED, copy)
db = sqlite3.connect(str(copy))
db.execute('PRAGMA writable_schema=ON')
db.execute("UPDATE sqlite_master SET sql='CREATE TABLE artifacts (id TEXT PRIMARY KEY, body TEXT)' WHERE name='artifacts'")
db.commit()
db.close()
db = sqlite3.connect(str(copy))
try:
    db.execute("UPDATE artifacts SET body=NULL WHERE id=?", (ART,))
    db.commit()
    check('B4 control: NULL refused by an ordinary connection before the schema rewrite?', False, 'applied after rewrite (expected)')
except sqlite3.IntegrityError as exc:
    check('B4 schema rewrite did not take', False, exc)
db.close()
guard = sqlite3.connect(str(SEED))
try:
    guard.execute("UPDATE artifacts SET body=NULL WHERE id=?", (ART,))
    check('B4 control: NOT NULL refuses NULL on the untouched schema', False, 'applied')
except sqlite3.IntegrityError as exc:
    check('B4 control: NOT NULL refuses NULL on the untouched schema', True, exc)
guard.rollback()
guard.close()
for view, extra in VIEWS.items():
    r = trace(copy, 'remembrance', *extra)
    check(f'B4 legacy artifacts.body NULL, {view}: Python traceback (TypeError len(None)) — a defect', r['tb'] and 'TypeError' in r['last'], (r['exit'], r['last'][:80], r['where']))
copy = WORK / 'b4-general.sqlite'
shutil.copyfile(apps, copy)
db = sqlite3.connect(str(copy))
db.execute('PRAGMA writable_schema=ON')
db.execute("UPDATE sqlite_master SET sql='CREATE TABLE artifacts (id TEXT PRIMARY KEY,body TEXT)' WHERE name='artifacts'")
db.commit()
db.close()
db = sqlite3.connect(str(copy))
db.execute("INSERT INTO artifacts VALUES ('sha256:r3art', NULL)")
db.execute("INSERT INTO g_outbox VALUES ('add-1', ?, 'sha256:r3art', 'outbox text')", (A0,))
db.commit()
db.close()
for view, extra in (('json', ('--json',)), ('text', ())):
    r = trace(copy, 'add-1', *extra)
    check(f'B4 general artifacts.body NULL (referenced from g_outbox), {view}: Python traceback — a defect', r['tb'] and 'TypeError' in r['last'], (r['exit'], r['last'][:80], r['where']))
# the BLOB sibling is a verdict in the general schema too (B1 rule holds)
copy = WORK / 'b4-general-blob.sqlite'
shutil.copyfile(apps, copy)
db = sqlite3.connect(str(copy))
db.execute("INSERT INTO artifacts VALUES ('sha256:r3art', X'0001')")
db.execute("INSERT INTO g_outbox VALUES ('add-1', ?, 'sha256:r3art', 'outbox text')", (A0,))
db.commit()
db.close()
r = trace(copy, 'add-1', '--json')
check('B4 sibling: general artifacts.body BLOB referenced from g_outbox -> integrity not-text, bytes 2, exit 0', r['exit'] == 0 and r['body']['artifacts'] == [{'id': 'sha256:r3art', 'integrity': 'not-text', 'bytes': 2}], r['body'] and r['body'].get('artifacts'))

# 4. pass_phrase family and the other listed names in split spellings
KEYS = {'pass_phrase': 'leak?', 'pass-phrase': 'leak?', 'passPhrase': 'leak?', 'pass phrase': 'leak?', 'passphrase': 'hidden', 'PassPhrase': 'hidden',
        'one_time_password': 'hidden', 'otp': 'hidden', 'jwt': 'hidden', 'json_web_token': 'hidden', 'assertion': 'hidden', 'client_assertion': 'hidden', 'totp': 'leak?'}
body = {k: 'R3F-' + hashlib.sha256(k.encode()).hexdigest()[:10] for k in KEYS}
copy = WORK / 'pass-phrase.sqlite'
shutil.copyfile(apps, copy)
db = sqlite3.connect(str(copy))
db.execute("INSERT INTO g_provider_receipts VALUES ('add-1', ?, ?)", (A0, json.dumps(body)))
db.commit()
db.close()
r = trace(copy, 'add-1', '--json')
shown = r['body']['provider_receipts'][0]['body']
visible = sorted(k for k in KEYS if shown.get(k) == body[k])
hidden = sorted(k for k in KEYS if shown.get(k) == {'$redacted': k})
say(f'OBS   redaction by key spelling: visible={visible} hidden={hidden}')
results['observations']['redaction by key spelling'] = {'visible': visible, 'hidden': hidden}
check('O3 the passphrase word split by a separator or case (pass_phrase, pass-phrase, passPhrase, "pass phrase") is visible by default', set(visible) >= {'pass_phrase', 'pass-phrase', 'passPhrase', 'pass phrase'}, visible)
check('O3 the whole-word spellings passphrase/PassPhrase/otp/jwt/assertion/client_assertion are hidden', {'passphrase', 'PassPhrase', 'otp', 'jwt', 'assertion', 'client_assertion'} <= set(hidden), hidden)
t = trace(copy, 'add-1')
check('O3 the text view agrees with the JSON view on the leaked spellings', all(body[k] in t['stdout'] for k in visible) and not any(body[k] in t['stdout'] for k in hidden))

# 5. intent projection under --show-receipts: the trace shows adapter/kind/idempotency_key/endpoint (operation and other keys are not projected)
r = trace(WORK / 'intent.sqlite', 'reserve-1', '--json', '--show-receipts')
unc = [c for c in r['body']['calls'] if c['state'] == 'UNCERTAIN'][0]
stored = json.loads(sqlite3.connect(str(WORK / 'intent.sqlite')).execute("select identity from g_intents where run='reserve-1'").fetchone()[0])
check('I --show-receipts: intent endpoint equals the stored descriptor byte-for-byte (every credential present); projected keys adapter/endpoint/idempotency_key/kind', unc['intent']['endpoint'] == stored['endpoint'] and sorted(unc['intent']) == ['adapter', 'endpoint', 'idempotency_key', 'kind'], sorted(unc['intent']))
results['observations']['intent keys not projected'] = sorted(set(stored) - set(unc['intent']))

passed = sum(1 for c in results['checks'] if c['ok'])
say(f"SUMMARY followup {LABEL}: {passed}/{len(results['checks'])} checks passed")
lane = LANG / 'validation/tooling_hardening_revalidation_r3'
(lane / 'logs' / f'trace-followup-{LABEL}.log').write_text('\n'.join(log).replace(HOME, '~') + '\n')
(lane / 'results' / f'trace-followup-{LABEL}.json').write_text(json.dumps(results, indent=1).replace(HOME, '~') + '\n')
