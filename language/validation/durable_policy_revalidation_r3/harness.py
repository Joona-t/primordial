# SPDX-License-Identifier: Apache-2.0
"""Validator harness for lane durable_policy_revalidation_r3 (revalidation round 3 after reports/durable_policy_r1_repair_3.md).
Runs the real CLI / native binary, records return code, stdout JSON, stderr, store SHA-256 before/after, SQLite
sidecars and directory listings. Independent of the lane's tests; read-only on the product. Adapted from the
earlier lane's harness (validation/durable_policy_scrutiny_r1/harness.py) with new paths."""
# Round-3 copy of validation/durable_policy_revalidation_r2/harness.py: only the lane path and this header changed.
import hashlib, json, os, subprocess, sys, time
from pathlib import Path

REPO = Path('~/Documents/primordial').expanduser()
LANG = REPO / 'language'
PY = str(Path('~/.local/bin/python3.11').expanduser())
PY315 = str(REPO / '.venv/bin/python')
SCRATCH = Path('/private/tmp/durable_policy_revalidation_r3')
PKG = SCRATCH / 'pkg'
NATIVE = SCRATCH / 'main-native'
OUT = LANG / 'validation' / 'durable_policy_revalidation_r3'
SEED = LANG / 'tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite'
SEED_SHA = 'bffc5f60461f4f9e13da14244064e1f21992b08c48120e69c012fc7083f85380'
SIDECARS = ('-journal', '-wal', '-shm')
RESULTS = []
HOME = str(Path.home())


def tilde(text):
    return text.replace(HOME, '~') if isinstance(text, str) else text


def sha(path):
    p = Path(path)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def sidecars(path):
    return [str(path) + s for s in SIDECARS if Path(str(path) + s).exists()]


def listing(directory):
    return sorted(p.name for p in Path(directory).iterdir())


def env_for(extra=None):
    env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME', 'PRIMORDIAL_LIVE_TRIAL'}}
    env['PYTHONPATH'] = str(LANG)
    env['PRIMORDIAL_CARGO_TARGET_DIR'] = '/private/tmp/primordial-native-readiness/target'
    if extra:
        env.update(extra)
    return env


def command_for(argv, interpreter=PY):
    if argv[0] == 'native':
        return [str(NATIVE), *argv[1:], '--json'], {'PATH': '/nonexistent'}
    return [interpreter, '-m', 'primordial', *argv, '--json'], None


def run(label, argv, *, cwd=PKG, store=None, env_extra=None, interpreter=PY, expect=None, watch_dir=None, timeout=300):
    """argv: list; if argv[0]=='native' the binary is used; else `python -m primordial`."""
    cmd, forced = command_for(argv, interpreter)
    env = env_for(env_extra)
    if forced:
        env.update(forced)
    before = sha(store) if store else None
    before_dir = listing(watch_dir) if watch_dir else None
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    after = sha(store) if store else None
    after_dir = listing(watch_dir) if watch_dir else None
    try:
        out = json.loads(proc.stdout) if proc.stdout.strip() else None
    except ValueError:
        out = {'_raw_stdout': proc.stdout[:2000]}
    code = out.get('diagnostic') if isinstance(out, dict) else None
    if isinstance(code, dict):
        code = code.get('code')
    message = None
    if isinstance(out, dict):
        d = out.get('diagnostic')
        message = d.get('message') if isinstance(d, dict) else out.get('message')
    rec = {'label': label, 'cmd': [tilde(c) for c in cmd], 'returncode': proc.returncode, 'code': code,
           'message': tilde(message), 'status': out.get('status') if isinstance(out, dict) else None,
           'stderr': tilde(proc.stderr[-800:]), 'seconds': round(time.time() - t0, 2)}
    if store:
        rec.update(store=tilde(str(store)), sha_before=before, sha_after=after, bytes_unchanged=(before == after),
                   store_exists_after=Path(store).is_file(), sidecars_after=[tilde(s) for s in sidecars(store)])
    if watch_dir:
        rec.update(dir_before=before_dir, dir_after=after_dir, dir_unchanged=(before_dir == after_dir))
    if expect is not None:
        rec['expected'] = expect
        rec['verdict'] = 'PASS' if _matches(rec, expect) else 'FAIL'
    rec['stdout_json'] = out
    RESULTS.append(rec)
    flag = rec.get('verdict', '----')
    print(f"[{flag}] {label}: rc={proc.returncode} code={code} status={rec['status']} "
          f"bytes_unchanged={rec.get('bytes_unchanged')} exists={rec.get('store_exists_after')} sidecars={rec.get('sidecars_after')}"
          + (f" dir_unchanged={rec.get('dir_unchanged')}" if watch_dir else ''), flush=True)
    if proc.stderr.strip():
        print('   stderr:', tilde(proc.stderr[-300:]).strip().replace('\n', ' | '), flush=True)
    return rec


def _matches(rec, expect):
    for key, value in expect.items():
        if rec.get(key) != value:
            return False
    return True


def check(label, condition, detail=''):
    rec = {'label': label, 'verdict': 'PASS' if condition else 'FAIL', 'detail': tilde(str(detail))}
    RESULTS.append(rec)
    print(f"[{rec['verdict']}] {label} {tilde(str(detail))}", flush=True)
    return condition


def note(label, detail=''):
    rec = {'label': label, 'verdict': 'NOTE', 'detail': tilde(str(detail))}
    RESULTS.append(rec)
    print(f"[NOTE] {label} {tilde(str(detail))}", flush=True)


def save(name):
    out = OUT / name
    out.write_text(json.dumps(RESULTS, indent=1, ensure_ascii=True, default=str) + '\n')
    fails = [r['label'] for r in RESULTS if r.get('verdict') == 'FAIL']
    print(f"\n{len(RESULTS)} records, {len([r for r in RESULTS if r.get('verdict')=='PASS'])} PASS, {len(fails)} FAIL -> {tilde(str(out))}")
    for f in fails:
        print('  FAIL:', f)
