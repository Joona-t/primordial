"""Shared helpers for the native_continuation_r1 probes. Every subprocess is logged to commands.jsonl."""
import json, os, subprocess, sys, time, sqlite3, re
from pathlib import Path
ROOT = Path('~/Documents/primordial').expanduser()
OUT = ROOT/'language/validation/native_continuation_r1'
TMP = Path('/private/tmp/native_continuation_r1'); TMP.mkdir(exist_ok=True)
BIN = TMP/'bin'
PY = str(Path('~/.local/bin/python3.11').expanduser())
TARGET = '/private/tmp/primordial-native-readiness/target'
CHECKER = Path(TARGET)/'debug/primordial-native-checker'
ENV = dict(os.environ, PYTHONPATH=str(ROOT/'language'), PRIMORDIAL_CARGO_TARGET_DIR=TARGET)
APPS = ROOT/'language/apps'; CAPS = APPS/'fixtures/capabilities.json'
checks = []
def redact(s):
    return s.replace(str(Path.home()), '~') if isinstance(s, str) else s
def check(name, got, want):
    ok = got == want
    checks.append({'name': name, 'actual': got, 'expected': want, 'pass': ok})
    print(('PASS ' if ok else 'FAIL ') + name, flush=True)
    return ok
def command(args, *, native=False, payload=None, timeout=240, env_extra=None):
    args = [redact(str(a)) if False else str(a) for a in args]
    env = dict(ENV, PATH='/nonexistent') if native else dict(ENV)
    if env_extra: env.update(env_extra)
    start = time.monotonic()
    p = subprocess.run(args, input=payload, capture_output=True, text=True, timeout=timeout, env=env, cwd=ROOT)
    row = {'argv': [redact(a) for a in args], 'native_python_absent': native, 'rc': p.returncode,
           'stdout': redact(p.stdout), 'stderr': redact(p.stderr), 'seconds': round(time.monotonic()-start, 3)}
    with (OUT/'commands.jsonl').open('a') as f: f.write(json.dumps(row, ensure_ascii=True)+'\n')
    try: return json.loads(p.stdout)
    except ValueError: return {'raw': p.stdout, 'stderr': p.stderr, 'rc': p.returncode}
def save(name):
    (OUT/(name+'.json')).write_text(json.dumps(checks, indent=1, ensure_ascii=True))
    bad = [c['name'] for c in checks if not c['pass']]
    print(json.dumps({'file': name, 'checks': len(checks), 'failed': bad}))
def app_run(name, inputs, engine='native', entry='main', db=None, rid='x', extra=(), native_extra=()):
    inp = json.dumps(inputs, ensure_ascii=False)
    if engine == 'native':
        args = [BIN/name, '--entry', entry, '--inputs', inp, '--json', '--fuel', '5000000']
    else:
        args = [PY, '-m', 'primordial', 'run', APPS/(name+'.prm'), '--root', APPS, '--entry', entry, '--inputs', inp, '--json', '--fuel', '5000000']
    if db: args += ['--store', db, '--run-id', rid, '--capabilities', CAPS]
    args += list(extra)
    return command(args, native=(engine == 'native'))
def val(r):
    if 'result' in r: return r['result']
    if 'value' in r: return r['value']
    if 'diagnostic' in r: return r['diagnostic'].get('code')
    return r
def union(t, tag, *v): return {'$type': t, 'tag': tag, 'values': list(v)}
def rec(t, **f): return {'$type': t, 'fields': f}
def rows(db, sql):
    with sqlite3.connect(db) as c: return c.execute(sql).fetchall()
