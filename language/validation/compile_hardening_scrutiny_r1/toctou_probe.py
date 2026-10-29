"""Deterministic TOCTOU: hold the backend's build lock so `compile` has passed its pre-build claim checks and waits;
create <output>.notices with operator data; release the lock; observe what compile does to that directory."""
import fcntl, json, os, subprocess, time
from pathlib import Path
S = Path('/private/tmp/compile_hardening_scrutiny_r1/race'); os.chdir(S)
TARGET = Path('/private/tmp/primordial-native-readiness/target')
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
ENV.update(PYTHONPATH='~/Documents/primordial/language', PRIMORDIAL_CARGO_TARGET_DIR=str(TARGET))
PY = '~/.local/bin/python3.11'
for p in ('t5', 't5.notices'):
    subprocess.run(['rm', '-rf', p])
lock = open(TARGET / '.primordial-build.lock', 'a+b')
fcntl.flock(lock, fcntl.LOCK_EX); print('validator holds the build lock')
proc = subprocess.Popen([PY, '-m', 'primordial', 'compile', 'tiny.prm', '--output', 't5', '--json'], env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
time.sleep(4)   # compile: load, pre-build checks, native checker, then blocks on the lock
print('compile still running (blocked on lock)?', proc.poll() is None)
Path('t5.notices').mkdir(); Path('t5.notices/keep.txt').write_text('operator data\n')
Path('t5.notices/sub').mkdir(); Path('t5.notices/sub/more.txt').write_text('more operator data\n')
print('created t5.notices/{keep.txt,sub/more.txt} while compile waits; releasing lock')
fcntl.flock(lock, fcntl.LOCK_UN); lock.close()
out, err = proc.communicate(timeout=600)
print('compile exit', proc.returncode); print('stdout:', out.strip()[:600]); print('stderr tail:', err.strip()[-300:])
print('after: t5 exists?', Path('t5').exists(), '| t5.notices exists?', Path('t5.notices').exists(),
      '| keep.txt exists?', Path('t5.notices/keep.txt').exists(), '| sub/more.txt exists?', Path('t5.notices/sub/more.txt').exists())
