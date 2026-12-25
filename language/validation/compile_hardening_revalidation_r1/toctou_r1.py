"""D8 revalidation: hold the backend's build lock so `compile` has passed its pre-build claim checks and waits;
make <output>.notices appear (as a directory, a file, a symlink to an operator directory, a dangling symlink);
release the lock; observe what compile does to that path and to the binary."""
import fcntl, json, os, subprocess, sys, time
from pathlib import Path
S = Path('/private/tmp/compile_hardening_scrutiny_r1/revalidation_r1/race'); S.mkdir(exist_ok=True); os.chdir(S)
TARGET = Path('/private/tmp/primordial-native-readiness/target')
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
ENV.update(PYTHONPATH=os.path.expanduser('~/Documents/primordial/language'), PRIMORDIAL_CARGO_TARGET_DIR=str(TARGET))
PY = os.path.expanduser('~/.local/bin/python3.11')
Path('tiny.prm').write_text('module main;\ntask main()->I64 effects[]{return 41+1;}\n')
Path('tiny.ir.json').unlink(missing_ok=True)

def listing(p):
    if p.is_symlink(): return 'symlink->' + os.readlink(p) + (' (target exists)' if p.exists() else ' (dangling)')
    if p.is_dir(): return 'dir ' + str(sorted(str(x.relative_to(p)) for x in p.rglob('*')))
    if p.is_file(): return 'file %d bytes' % p.stat().st_size
    return 'ABSENT'

def rival(kind, name):
    b = Path(name + '.notices')
    if kind == 'dir':
        b.mkdir(); (b/'keep.txt').write_text('operator data\n'); (b/'sub').mkdir(); (b/'sub/more.txt').write_text('more operator data\n')
    elif kind == 'file':
        b.write_text('operator file\n')
    elif kind == 'symlink_dir':
        od = Path(name + '-operator-dir'); od.mkdir(); (od/'precious.txt').write_text('precious\n'); b.symlink_to(od)
    elif kind == 'symlink_dangling':
        b.symlink_to(Path(name + '-nowhere'))
    return b

results = {}
for kind in ('dir', 'file', 'symlink_dir', 'symlink_dangling'):
    name = 'r1-' + kind
    for p in (name, name + '.notices', name + '-operator-dir', name + '.ir.json'):
        subprocess.run(['rm', '-rf', p])
    lock = open(TARGET / '.primordial-build.lock', 'a+b')
    fcntl.flock(lock, fcntl.LOCK_EX); print('==', kind, ': validator holds the build lock')
    proc = subprocess.Popen([PY, '-m', 'primordial', 'compile', 'tiny.prm', '--output', name, '--emit-ir', name + '.ir.json', '--json'],
                            env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(5)   # compile: load, pre-build checks, native checker, then blocks on the lock
    blocked = proc.poll() is None
    print('compile still running (blocked on lock)?', blocked)
    b = rival(kind, name)
    before = listing(b); print('created rival:', before, '; releasing lock')
    fcntl.flock(lock, fcntl.LOCK_UN); lock.close()
    out, err = proc.communicate(timeout=600)
    try: data = json.loads(out)
    except ValueError: data = {'raw': out[-300:]}
    after = listing(b)
    r = {'blocked_on_lock': blocked, 'exit': proc.returncode, 'status': data.get('status'), 'diagnostic': data.get('diagnostic'),
         'stderr_tail': err.strip()[-300:], 'rival_before': before, 'rival_after': after, 'rival_intact': before == after,
         'binary_left': Path(name).exists(), 'emitted_ir_left': Path(name + '.ir.json').exists()}
    if kind == 'symlink_dir':
        r['operator_dir_after'] = listing(Path(name + '-operator-dir'))
    results[kind] = r
    print(json.dumps(r, indent=1))
Path('/private/tmp/compile_hardening_scrutiny_r1/revalidation_r1/toctou_r1.json').write_text(json.dumps(results, indent=1))
