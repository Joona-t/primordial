"""D2 adversarial variants for `primordial package`: links under ignored names, dangling, nested, FIFO, hard link.
Every case: exit code, diagnostic, whether an output directory appeared, and whether the source tree is unchanged.
Run: python3.11 probe_d2_variants.py <language-dir-for-PYTHONPATH> <scratch>"""
import hashlib, json, os, shutil, subprocess, sys
from pathlib import Path
PY = sys.executable; L = Path(sys.argv[1]).resolve(); S = Path(sys.argv[2]).resolve()
SRC = S / 'linksrc2'; OUT = S / 'linksrc2-out'; OUTSIDE = S / 'outside'
shutil.rmtree(SRC, ignore_errors=True); shutil.copytree(S / 'root-two' / 'language', SRC, symlinks=True)
(OUTSIDE / 'sub').mkdir(parents=True, exist_ok=True); (OUTSIDE / 'secret.txt').write_text('outside secret\n')

def tree_state(root):
    out = {}
    for p in sorted(root.rglob('*')):
        rel = p.relative_to(root).as_posix()
        if p.is_symlink(): out[rel] = 'link:' + os.readlink(p)
        elif p.is_file(): out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
        elif p.is_dir(): out[rel] = 'dir'
        else: out[rel] = 'special'
    return out

def run(label, expect_code, plant, cleanup):
    shutil.rmtree(OUT, ignore_errors=True)
    plant(); before = tree_state(SRC)
    env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}; env['PYTHONPATH'] = str(L)
    try:
        p = subprocess.run([PY, '-m', 'primordial', 'package', '--source', str(SRC), '--output', str(OUT), '--json'], env=env, capture_output=True, text=True, timeout=180)
        rc, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        rc, out, err = 'TIMEOUT', '', 'timed out after 180 s'
    try: payload = json.loads(out)
    except ValueError: payload = None
    code = (payload or {}).get('diagnostic', {}).get('code') if payload else None
    status = (payload or {}).get('status') if payload else None
    after = tree_state(SRC)
    wheel = None
    if OUT.exists():
        whl = list(OUT.glob('*.whl')); wheel = hashlib.sha256(whl[0].read_bytes()).hexdigest() if whl else None
    got = code or status
    ok = (got == expect_code) and before == after and ((expect_code == 'built') == OUT.exists())
    print(('PASS ' if ok else 'FAIL ') + label, json.dumps({'rc': rc, 'code': code, 'status': status, 'expected': expect_code, 'message': (payload or {}).get('diagnostic', {}).get('message') if payload else err[-300:], 'output_dir_exists': OUT.exists(), 'wheel_sha256': wheel, 'source_tree_unchanged': before == after}), flush=True)
    cleanup()

ref = hashlib.sha256((S / 'root-one' / 'dist' / 'primordial_language-0.1.0-py3-none-any.whl').read_bytes()).hexdigest()
print('reference wheel (root-one):', ref)
run('10a dangling link examples/dangling.prm -> E_PACKAGE_INPUT', 'E_PACKAGE_INPUT', lambda: (SRC / 'examples' / 'dangling.prm').symlink_to(S / 'nowhere.prm'), lambda: (SRC / 'examples' / 'dangling.prm').unlink())
def plant_notice(): (SRC / 'NOTICE').rename(OUTSIDE / 'NOTICE'); (SRC / 'NOTICE').symlink_to(OUTSIDE / 'NOTICE')
def clean_notice(): (SRC / 'NOTICE').unlink(); (OUTSIDE / 'NOTICE').rename(SRC / 'NOTICE')
run('10b top-level NOTICE is a link -> E_PACKAGE_INPUT', 'E_PACKAGE_INPUT', plant_notice, clean_notice)
def plant_deep(): (SRC / 'examples' / 'deep' / 'er').mkdir(parents=True); (SRC / 'examples' / 'deep' / 'er' / 'rel.py').symlink_to('../../../primordial/__main__.py')
run('10c relative link three levels deep pointing inside the tree -> E_PACKAGE_INPUT', 'E_PACKAGE_INPUT', plant_deep, lambda: shutil.rmtree(SRC / 'examples' / 'deep'))
run('10d link under IGNORED name primordial/native_src/target -> built (not an input), wheel equals reference', 'built', lambda: (SRC / 'primordial' / 'native_src' / 'target').symlink_to(OUTSIDE), lambda: (SRC / 'primordial' / 'native_src' / 'target').unlink())
run('10e link matching IGNORED pattern *.sqlite -> built', 'built', lambda: (SRC / 'primordial' / 'notes.sqlite').symlink_to(OUTSIDE / 'secret.txt'), lambda: (SRC / 'primordial' / 'notes.sqlite').unlink())
run('10f link named .DS_Store (ignored) -> built', 'built', lambda: (SRC / 'primordial' / '.DS_Store').symlink_to(OUTSIDE / 'secret.txt'), lambda: (SRC / 'primordial' / '.DS_Store').unlink())
def plant_pyc(): (SRC / 'primordial' / '__pycache__').mkdir(); (SRC / 'primordial' / '__pycache__' / 'x.py').symlink_to(OUTSIDE / 'secret.txt')
run('10g link inside ignored dir __pycache__ -> built', 'built', plant_pyc, lambda: shutil.rmtree(SRC / 'primordial' / '__pycache__'))
run("10h directory link named 'out' (ignored name) -> built", 'built', lambda: (SRC / 'primordial' / 'out').symlink_to(OUTSIDE), lambda: (SRC / 'primordial' / 'out').unlink())
run("10i directory link apps/self -> '.' (loops if followed) -> E_PACKAGE_INPUT", 'E_PACKAGE_INPUT', lambda: (SRC / 'apps' / 'self').symlink_to('.'), lambda: (SRC / 'apps' / 'self').unlink())
run('10j link at top level under an unstaged name README.md.bak -> built (not an input)', 'built', lambda: (SRC / 'README.md.bak').symlink_to(OUTSIDE / 'secret.txt'), lambda: (SRC / 'README.md.bak').unlink())
run('10k FIFO at primordial/fifo.py (180 s timeout; hang or traceback is a finding)', 'E_PACKAGE_INPUT', lambda: os.mkfifo(SRC / 'primordial' / 'fifo.py'), lambda: (SRC / 'primordial' / 'fifo.py').unlink())
run('10l hard link inside the tree primordial/hard.py -> built (a hard link is a file)', 'built', lambda: os.link(SRC / 'primordial' / '__main__.py', SRC / 'primordial' / 'hard.py'), lambda: (SRC / 'primordial' / 'hard.py').unlink())
run('10m --source itself is a symlink to the tree -> ?', 'built', lambda: (S / 'linksrc2-alias').symlink_to(SRC), lambda: (S / 'linksrc2-alias').unlink()) if False else None
# --source given through a symlinked directory
alias = S / 'linksrc2-alias'
if alias.is_symlink(): alias.unlink()
alias.symlink_to(SRC)
env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}; env['PYTHONPATH'] = str(L)
shutil.rmtree(OUT, ignore_errors=True)
p = subprocess.run([PY, '-m', 'primordial', 'package', '--source', str(alias), '--output', str(OUT), '--json'], env=env, capture_output=True, text=True, timeout=180)
pl = json.loads(p.stdout) if p.stdout.strip() else None
print('INFO 10m --source given as a symlink to the tree:', p.returncode, (pl or {}).get('status'), (pl or {}).get('diagnostic', {}).get('code'), 'wheel==reference:', bool(pl) and pl.get('artifacts', {}).get('primordial_language-0.1.0-py3-none-any.whl', {}).get('sha256') == ref)
alias.unlink()
# clean tree builds the reference wheel
shutil.rmtree(OUT, ignore_errors=True)
p = subprocess.run([PY, '-m', 'primordial', 'package', '--source', str(SRC), '--output', str(OUT), '--json'], env=env, capture_output=True, text=True, timeout=180)
pl = json.loads(p.stdout); print('clean tree wheel == reference:', pl['artifacts']['primordial_language-0.1.0-py3-none-any.whl']['sha256'] == ref, pl['artifacts']['primordial_language-0.1.0-py3-none-any.whl']['sha256'])
