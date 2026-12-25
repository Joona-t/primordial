# SPDX-License-Identifier: Apache-2.0
"""T1 re-run (tooling_hardening_scrutiny_r1): SQL NULL in the nullable composite-key columns of the general schema
(no schema rewrite needed) -> E_JOURNAL in both views. Usage: t1_nullable_keys_r3.py <python> <label>"""
import json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
PY, LABEL = sys.argv[1], sys.argv[2]
HOME = os.path.expanduser('~')
LANG = Path(HOME) / 'Documents/primordial/language'
WORK = Path('/private/tmp/tooling_hardening_revalidation_r3/trace') / LABEL
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
ENV['PYTHONPATH'] = str(LANG)
apps = WORK / 'stores/apps.sqlite'
A0 = sqlite3.connect(str(apps)).execute("select address from g_events where run='add-1' order by rowid").fetchone()[0]
cases = [('general receipt', 'address', f"UPDATE g_events SET address=NULL WHERE run='add-1' AND address='{A0}'"),
         ('intent', 'address', "INSERT INTO g_intents VALUES ('add-1', NULL, '{}')"),
         ('provider receipt', 'address', "INSERT INTO g_provider_receipts VALUES ('add-1', NULL, '{}')"),
         ('reconciliation', 'address', "INSERT INTO g_reconciliations VALUES ('rc-t1', 'add-1', NULL, '{}')"),
         ('outbox entry', 'address', "INSERT INTO g_outbox VALUES ('add-1', NULL, 'sha256:x', 't')"),
         ('outbox entry', 'artifact', f"INSERT INTO g_outbox VALUES ('add-1', '{A0}', NULL, 't')"),
         ('child', 'id', "INSERT INTO g_children VALUES ('add-1', NULL, 'sha256:x', 'running')")]
log = []
ok_all = True
for i, (what, col, sql) in enumerate(cases):
    copy = WORK / f't1-{i}.sqlite'
    shutil.copyfile(apps, copy)
    db = sqlite3.connect(str(copy)); n = db.execute(sql).rowcount; db.commit(); db.close()
    outs = []
    for view in (('--json',), ()):
        p = subprocess.run([PY, '-m', 'primordial', 'trace', '--store', str(copy), '--run-id', 'add-1', *view], capture_output=True, text=True, env=ENV, cwd=str(WORK))
        msg = f'Malformed {what}: {col} is not text'
        good = p.returncode == 1 and 'Traceback' not in p.stderr and ((json.loads(p.stdout)['diagnostic']['message'] == msg and p.stderr == '') if view else (msg in p.stderr and p.stdout == ''))
        outs.append(good)
    ok = n >= 1 and all(outs)
    ok_all &= ok
    line = f"{'PASS' if ok else 'FAIL'}  T1[{i}] {what}.{col} NULL -> E_JOURNAL both views  rows={n} {outs}"
    log.append(line); print(line)
print('SUMMARY T1', LABEL, 'all ok' if ok_all else 'FAIL present')
(LANG / 'validation/tooling_hardening_revalidation_r3/logs' / f't1-{LABEL}.log').write_text('\n'.join(log + ['SUMMARY T1 ' + LABEL + (' all ok' if ok_all else ' FAIL present')]).replace(HOME, '~') + '\n')
