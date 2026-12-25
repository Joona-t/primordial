"""D8 reproduction (repair lane): hold the backend's build lock so `compile` passes its pre-build claim checks
and waits; create <output>.notices with operator data; release; observe what compile does to that directory."""
import fcntl, os, subprocess, sys, time
from pathlib import Path
S = Path('/private/tmp/compile_hardening_r1_repair_1'); os.chdir(S)
TARGET = Path('/private/tmp/primordial-native-readiness/target')
name = sys.argv[1] if len(sys.argv) > 1 else 't8'
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
ENV.update(PYTHONPATH='~/Documents/primordial/language', PRIMORDIAL_CARGO_TARGET_DIR=str(TARGET))
PY = '~/.local/bin/python3.11'
for p in (name, name + '.notices'):
    subprocess.run(['rm', '-rf', p])
lock = open(TARGET / '.primordial-build.lock', 'a+b')
fcntl.flock(lock, fcntl.LOCK_EX); print('probe holds the build lock')
proc = subprocess.Popen([PY, '-m', 'primordial', 'compile', 'tiny.prm', '--output', name, '--json'], env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
time.sleep(4)
print('compile still running (blocked on lock)?', proc.poll() is None)
b = Path(name + '.notices'); b.mkdir(); (b / 'keep.txt').write_text('operator data\n'); (b / 'sub').mkdir(); (b / 'sub/more.txt').write_text('more operator data\n')
print('created', name + '.notices/{keep.txt,sub/more.txt} while compile waits; releasing lock')
fcntl.flock(lock, fcntl.LOCK_UN); lock.close()
out, err = proc.communicate(timeout=600)
print('compile exit', proc.returncode); print('stdout:', out.strip()[:600]); print('stderr tail:', err.strip()[-300:])
print('after:', name, 'exists?', Path(name).exists(), '|', name + '.notices exists?', b.exists(), '| keep.txt exists?', (b / 'keep.txt').exists(), '| sub/more.txt exists?', (b / 'sub/more.txt').exists())
