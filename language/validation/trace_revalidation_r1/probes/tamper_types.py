"""Valid-JSON-but-wrong-type rows in a tampered copy: does `trace` give a clean diagnostic or a traceback?
Usage: python tamper_types.py <stores-dir> <results-dir> <scratch-dir>"""
import json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[4]; LANG = REPO / 'language'; PY = os.path.expanduser('~/.local/bin/python3.11')
S, OUT, SCR = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]) / 'tamper-types'; OUT.mkdir(parents=True, exist_ok=True); SCR.mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}; env['PYTHONPATH'] = str(LANG)
cases = {
 'g_runs.identity = []': (S / 'apps.sqlite', 'add-1', "update g_runs set identity='[]' where id='add-1'"),
 'g_runs.identity = "str"': (S / 'apps.sqlite', 'add-1', "update g_runs set identity='\"s\"' where id='add-1'"),
 'g_runs.result = "str"': (S / 'apps.sqlite', 'add-1', "update g_runs set result='\"s\"' where id='add-1'"),
 'g_runs.result = 7': (S / 'apps.sqlite', 'add-1', "update g_runs set result='7' where id='add-1'"),
 'g_events.result = "str"': (S / 'apps.sqlite', 'add-1', "update g_events set result='\"s\"' where run='add-1'"),
 'g_intents.identity = []': (S / 'foreign.sqlite', 'f-lost', "update g_intents set identity='[]' where run='f-lost'"),
 'g_intents.identity = "str"': (S / 'foreign.sqlite', 'f-lost', "update g_intents set identity='\"s\"' where run='f-lost'"),
 'g_intents.identity = {} (no keys)': (S / 'foreign.sqlite', 'f-lost', "update g_intents set identity='{}' where run='f-lost'"),
 'g_provider_receipts.body = "str"': (S / 'uncertain.sqlite', 'ok', "update g_provider_receipts set body='\"https://h/p?t=RCPT-STR\"' where run='ok'"),
 'g_provider_receipts.body = [..]': (S / 'uncertain.sqlite', 'ok', "update g_provider_receipts set body='[{\"token\":\"RCPT-LIST\"}]' where run='ok'"),
 'artifacts.body = "str"': (S / 'apps.sqlite', 'worker-1', "update artifacts set body='\"s\"'"),
 'legacy steps.result = 7': (S / 'legacy.sqlite', 'remembrance', "update steps set result='7'"),
 'legacy steps.result = "str"': (S / 'legacy.sqlite', 'remembrance', "update steps set result='\"s\"'"),
}
rows = []
for i, (name, (src, run, sql)) in enumerate(cases.items()):
    copy = SCR / f'case{i}.sqlite'; shutil.copyfile(src, copy)
    db = sqlite3.connect(str(copy)); db.execute(sql); db.commit(); db.close()
    p = subprocess.run([PY, '-m', 'primordial', 'trace', '--store', str(copy), '--run-id', run, '--json'], cwd=str(REPO), env=env, capture_output=True, text=True)
    tb = 'Traceback' in p.stderr
    try: d = json.loads(p.stdout); code = d.get('diagnostic', {}).get('code') if d.get('status') == 'error' and 'diagnostic' in d else f"trace status={d.get('status')}"
    except ValueError: code = '(no json)'
    leak = any(m in p.stdout for m in ('RCPT-STR', 'RCPT-LIST'))
    rows.append((name, p.returncode, tb, code, leak))
    (OUT / f'tamper-type-{i}.out.txt').write_text(f'# {name}\n$ primordial trace --store {copy} --run-id {run} --json\nexit={p.returncode}\n--- stdout ---\n{p.stdout}\n--- stderr ---\n{p.stderr}'.replace(str(Path.home()), '~'))
print(f"{'case':40} exit traceback outcome leak")
for r in rows: print(f"{r[0]:40} {r[1]:<4} {str(r[2]):9} {r[3]} {'LEAK' if r[4] else ''}")
print('tracebacks:', sum(r[2] for r in rows), 'of', len(rows))
