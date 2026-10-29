# SPDX-License-Identifier: Apache-2.0
"""Reproduction of durable_policy_revalidation_r1 N4 and N5 against the working tree.
Usage: repro.py <label> <native-binary>. Runs the real CLI (python3.11) and the given binary; records codes,
messages, store SHA-256 before/after and sidecars. Home path replaced by ~."""
import hashlib, json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
LABEL, NATIVE = sys.argv[1], Path(sys.argv[2]).resolve()
REPO = Path('~/Documents/primordial').expanduser(); LANG = REPO / 'language'
PY = str(Path('~/.local/bin/python3.11').expanduser())
SCRATCH = Path('/private/tmp/durable_policy_r1_repair_2'); PKG = SCRATCH / 'pkg'
W = SCRATCH / LABEL; shutil.rmtree(W, ignore_errors=True); W.mkdir()
SEED = LANG / 'tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite'
REM = LANG / 'examples/remembrance.prm'; GR = 'store.read,store.write,model.call,outbox.write'
HOME = str(Path.home())
def tilde(t): return t.replace(HOME, '~') if isinstance(t, str) else t
def sha(p): p = Path(p); return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
def sidecars(p): return [s for s in ('-journal', '-wal', '-shm') if Path(str(p) + s).exists()]
def run(label, argv, store=None):
    env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME', 'PRIMORDIAL_LIVE_TRIAL'}}
    env['PYTHONPATH'] = str(LANG)
    if argv[0] == 'native':
        cmd = [str(NATIVE), *argv[1:], '--json']; env['PATH'] = '/nonexistent'
    else:
        cmd = [PY, '-m', 'primordial', *argv, '--json']
    before = sha(store) if store else None
    p = subprocess.run(cmd, cwd=PKG, env=env, capture_output=True, text=True, timeout=300)
    after = sha(store) if store else None
    try: out = json.loads(p.stdout) if p.stdout.strip() else None
    except ValueError: out = {'_raw': p.stdout[:500]}
    d = out.get('diagnostic') if isinstance(out, dict) else None
    code = d.get('code') if isinstance(d, dict) else None
    msg = d.get('message') if isinstance(d, dict) else None
    print(f"{label}: rc={p.returncode} code={code} status={out.get('status') if isinstance(out, dict) else None}"
          + (f" bytes_unchanged={before == after} exists={Path(store).is_file()} sidecars={sidecars(store)}" if store else '')
          + (f"\n    message={tilde(msg)!r}" if msg else '') + (f"\n    stderr={tilde(p.stderr.strip())[-300:]!r}" if p.stderr.strip() else ''), flush=True)
    return out
print(f"## {LABEL} (binary sha256 {sha(NATIVE)[:16]}..., {sha(NATIVE)})")
print("### N4: --max-calls -1 on a fresh path, lock / no lock, both engines")
for engine in ('reference', 'native'):
    for lock in (True, False):
        s = W / f'n4-{engine}-{"lock" if lock else "nolock"}.sqlite'
        if engine == 'reference':
            argv = ['run', 'main.prm', *(['--lock', 'primordial.lock'] if lock else []), '--inputs', '{"text": "a"}', '--store', str(s), '--run-id', 'job', '--capabilities', 'caps.json', '--max-calls', '-1']
        else:
            argv = ['native', *(['--lock', 'primordial.lock'] if lock else []), '--inputs', '{"text": "a"}', '--store', str(s), '--run-id', 'job', '--capabilities', 'caps.json', '--max-calls', '-1']
        run(f"N4 {engine} {'lock' if lock else 'no lock'} --max-calls -1", argv, store=s)
        print(f"    store exists after: {s.exists()}")
print("### N5: non-UTF-8 TEXT store_meta.semantics")
# general store minted by the reference with a lock, migrated, tampered
gs = W / 'g5.sqlite'
run('N5g mint (reference, lock)', ['run', 'main.prm', '--lock', 'primordial.lock', '--inputs', '{"text": "a"}', '--store', str(gs), '--run-id', 'r1', '--capabilities', 'caps.json'], store=gs)
run('N5g migrate meta-1', ['migrate', '--store', str(gs), '--to', 'meta-1'], store=gs)
db = sqlite3.connect(gs); db.execute("UPDATE store_meta SET value=CAST(X'ff00fe' AS TEXT) WHERE key='semantics'"); db.commit()
print('    typeof(value) after tamper:', db.execute("SELECT typeof(value), hex(value) FROM store_meta WHERE key='semantics'").fetchall()); db.close()
run('N5g reference run (resume)', ['run', 'main.prm', '--inputs', '{"text": "a"}', '--store', str(gs), '--run-id', 'r1', '--capabilities', 'caps.json'], store=gs)
run('N5g reference run (new id, lock)', ['run', 'main.prm', '--lock', 'primordial.lock', '--inputs', '{"text": "a"}', '--store', str(gs), '--run-id', 'r2', '--capabilities', 'caps.json'], store=gs)
run('N5g reference runtime-inspect', ['runtime-inspect', '--store', str(gs), '--run-id', 'r1'], store=gs)
run('N5g native run (resume)', ['native', '--inputs', '{"text": "a"}', '--store', str(gs), '--run-id', 'r1', '--capabilities', 'caps.json'], store=gs)
run('N5g native run (new id, lock)', ['native', '--lock', 'primordial.lock', '--inputs', '{"text": "a"}', '--store', str(gs), '--run-id', 'r2', '--capabilities', 'caps.json'], store=gs)
run('N5g native runtime-inspect', ['native', 'runtime-inspect', '--store', str(gs), '--run-id', 'r1'], store=gs)
run('N5g store-info', ['store-info', '--store', str(gs)], store=gs)
run('N5g migrate again', ['migrate', '--store', str(gs), '--to', 'meta-1'], store=gs)
db = sqlite3.connect(gs); print('    g_runs:', db.execute('SELECT id FROM g_runs ORDER BY id').fetchall()); db.close()
# legacy store
ls = W / 'l5.sqlite'; shutil.copy(SEED, ls)
run('N5l migrate meta-1', ['migrate', '--store', str(ls), '--to', 'meta-1'], store=ls)
db = sqlite3.connect(ls); db.execute("UPDATE store_meta SET value=CAST(X'ff00fe' AS TEXT) WHERE key='semantics'"); db.commit(); db.close()
run('N5l legacy run', ['run', str(REM), '--store', str(ls), '--run-id', 'remembrance', '--allow', GR], store=ls)
run('N5l legacy inspect', ['inspect', '--store', str(ls), '--run-id', 'remembrance'], store=ls)
run('N5l store-info', ['store-info', '--store', str(ls)], store=ls)
run('N5l migrate again', ['migrate', '--store', str(ls), '--to', 'meta-1'], store=ls)
# undecodable key too (store-info must describe it)
ks = W / 'k5.sqlite'; shutil.copy(SEED, ks)
run('N5k migrate meta-1', ['migrate', '--store', str(ks), '--to', 'meta-1'], store=ks)
db = sqlite3.connect(ks); db.execute("UPDATE store_meta SET key=CAST(X'ff' AS TEXT) WHERE key='migrated_by'"); db.execute("UPDATE store_migrations SET backup=CAST(X'fe' AS TEXT)"); db.commit(); db.close()
run('N5k store-info (undecodable key and migrations.backup)', ['store-info', '--store', str(ks)], store=ks)
run('N5k legacy inspect (semantics still valid)', ['inspect', '--store', str(ks), '--run-id', 'remembrance'], store=ks)
