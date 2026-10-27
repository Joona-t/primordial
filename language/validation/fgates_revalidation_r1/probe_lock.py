"""VAL-F-LOCK independent probe: own multi-module package, own tampering, real CLI.

Every rejection is checked for: exit 1 with the expected E_ code, no store file created,
lock file bytes unchanged, module file bytes unchanged (unless the probe itself changed them).
Run: ~/.local/bin/python3.11 probe_lock.py <language-dir> <scratch-dir> <results.json>
"""
import hashlib, json, os, shutil, subprocess, sys, time, concurrent.futures
from pathlib import Path

PY = sys.executable
LANGUAGE = Path(sys.argv[1]).resolve()
SCRATCH = Path(sys.argv[2]).resolve()
OUT = Path(sys.argv[3])
RESULTS = []

MAIN = 'module main; import util; import lib.math; task main(x: I64) -> I64 effects[] { return util::twice(x) + lib.math::one(); }\n'
UTIL = 'module util; import data; fn twice(x: I64) -> I64 { return x + x + data::zero(); }\n'
DATA = 'module data; fn zero() -> I64 { return 0; }\n'
LIBMATH = 'module lib.math; fn one() -> I64 { return 1; }\n'
LEGACY = 'task legacy effects [] {\n  return unit;\n}\n'


def sha(p):
    p = Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ('<dir>' if p.is_dir() else '<absent>')


def snapshot(root):
    return {str(p.relative_to(root)): sha(p) for p in sorted(root.rglob('*')) if p.is_file() or p.is_dir()}


def cli(*args, cwd, env_extra=None):
    global PY
    env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
    env['PYTHONPATH'] = str(LANGUAGE)
    env.update(env_extra or {})
    for attempt in range(2):
        p = subprocess.run([PY, '-m', 'primordial', *args, '--json'], cwd=str(cwd), env=env, capture_output=True, text=True, timeout=300)
        if 'ImportError' in p.stderr or 'ModuleNotFoundError' in p.stderr:
            time.sleep(60); continue
        break
    try:
        payload = json.loads(p.stdout) if p.stdout.strip() else None
    except ValueError:
        payload = None
    return p.returncode, payload, p.stderr.strip()


def record(name, ok, detail):
    RESULTS.append({'probe': name, 'verdict': 'PASS' if ok else 'FAIL', **detail})
    print(('PASS ' if ok else 'FAIL ') + name + ' :: ' + json.dumps(detail, default=str)[:600], flush=True)


def fresh(name, nested=True):
    root = SCRATCH / name
    shutil.rmtree(root, ignore_errors=True)
    (root / 'lib').mkdir(parents=True)
    (root / 'main.prm').write_text(MAIN)
    (root / 'util.prm').write_text(UTIL)
    (root / 'data.prm').write_text(DATA)
    (root / 'lib' / 'math.prm').write_text(LIBMATH)
    return root


def expect_reject(name, root, args, code, *, before=None, store='run.sqlite', cwd=None, lock='primordial.lock'):
    before = before or snapshot(root)
    rc, payload, err = cli(*args, cwd=cwd or root)
    after = snapshot(root)
    got = (payload or {}).get('diagnostic', {}).get('code') if isinstance(payload, dict) else None
    store_absent = not (root / store).exists() and not list(root.glob(store + '*'))
    temp_left = [str(p) for p in root.glob('.primordial-lock-*')]
    ok = rc == 1 and got == code and before == after and store_absent and not temp_left
    record(name, ok, {'rc': rc, 'code': got, 'expected': code, 'bytes_unchanged': before == after,
                      'changed': sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k)),
                      'store_absent': store_absent, 'temp_left': temp_left, 'stderr': err[:300],
                      'message': (payload or {}).get('diagnostic', {}).get('message') if isinstance(payload, dict) else None})
    return payload


def rewrite_lock(root, mutate, refresh=True, path='primordial.lock'):
    doc = json.loads((root / path).read_text())
    mutate(doc)
    if refresh:
        body = {k: v for k, v in doc.items() if k != 'lock_hash'}
        doc['lock_hash'] = hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode()).hexdigest()
    (root / path).write_text(json.dumps(doc, sort_keys=True, ensure_ascii=True, separators=(',', ':')) + '\n')


RUN = ['run', 'main.prm', '--lock', 'primordial.lock', '--inputs', '{"x": 21}']
DURABLE = RUN + ['--store', 'run.sqlite', '--run-id', 'r1']

# ---- 1. creation, independent recomputation, reuse, locked execution
root = fresh('pkg-a')
rc, created, err = cli('lock', 'main.prm', cwd=root)
doc = json.loads((root / 'primordial.lock').read_text())
expected_modules = {'main': 'main.prm', 'util': 'util.prm', 'data': 'data.prm', 'lib.math': 'lib/math.prm'}
own_hashes = {n: hashlib.sha256((root / p).read_bytes()).hexdigest() for n, p in expected_modules.items()}
own_sizes = {n: (root / p).stat().st_size for n, p in expected_modules.items()}
body = {k: v for k, v in doc.items() if k != 'lock_hash'}
own_lock_hash = hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode()).hexdigest()
own_closure = hashlib.sha256(json.dumps(sorted((n, (root / p).read_text()) for n, p in expected_modules.items())).encode()).hexdigest()
rc2, checked, _ = cli('check', 'main.prm', cwd=root)
record('lock create: independent recomputation of paths, sha256, bytes, lock_hash', rc == 0 and created['status'] == 'created'
       and {n: e['path'] for n, e in doc['modules'].items()} == expected_modules
       and {n: e['sha256'] for n, e in doc['modules'].items()} == own_hashes
       and {n: e['bytes'] for n, e in doc['modules'].items()} == own_sizes
       and doc['lock_hash'] == own_lock_hash and doc['schema'] == 'primordial-lock-1' and doc['entry'] == 'main'
       and not any(e['path'].startswith('/') or '..' in e['path'] for e in doc['modules'].values())
       and doc['closure_hash'] == checked['closure_hash'] and set(doc) == {'schema', 'semantics', 'entry', 'entry_path', 'modules', 'closure_hash', 'lock_hash'},
       {'rc': rc, 'status': created and created.get('status'), 'paths': {n: e['path'] for n, e in doc['modules'].items()},
        'lock_hash_recomputed': doc['lock_hash'] == own_lock_hash, 'closure_hash': doc['closure_hash'], 'check_closure_hash': checked and checked.get('closure_hash'),
        'closure_hash_own_formula_match': own_closure == doc['closure_hash'], 'imports': {n: e['imports'] for n, e in doc['modules'].items()}})
lock_bytes = sha(root / 'primordial.lock')
rc, again, _ = cli('lock', 'main.prm', cwd=root)
record('lock reuse: second lock is unchanged and bytes identical', rc == 0 and again['status'] == 'unchanged' and sha(root / 'primordial.lock') == lock_bytes, {'status': again and again.get('status')})
rc, chk, _ = cli('check', 'main.prm', '--lock', 'primordial.lock', cwd=root)
rc_r, ran, _ = cli(*RUN, cwd=root)
rc_d, durable, _ = cli(*DURABLE, cwd=root)
rc_d2, durable2, _ = cli(*DURABLE, cwd=root)
record('locked check/run/durable run succeed (value 43 = 21+21+0+1)', rc == 0 and rc_r == 0 and ran['value'] == 43 and rc_d == 0 and (root / 'run.sqlite').exists() and rc_d2 == 0 and durable2.get('result') == durable.get('result'),
       {'check': chk and chk.get('status'), 'value': ran and ran.get('value'), 'durable': durable and durable.get('status'), 'durable2': durable2 and durable2.get('status')})
# location independence: same package elsewhere, lock from a different cwd with --root
root_b = fresh('elsewhere/deeper/pkg-b')
rc, _, _ = cli('lock', str(root_b / 'main.prm'), '--root', str(root_b), cwd=SCRATCH)
record('location independence: lock bytes identical from another location and cwd', rc == 0 and sha(root_b / 'primordial.lock') == lock_bytes, {'rc': rc, 'a': lock_bytes, 'b': sha(root_b / 'primordial.lock')})
# root given through a symlink
link = SCRATCH / 'root-link'
if link.is_symlink() or link.exists(): link.unlink()
link.symlink_to(root_b)
rc, viaLink, _ = cli('run', 'main.prm', '--lock', 'primordial.lock', '--inputs', '{"x": 1}', cwd=link)
record('root reached through a symlinked cwd still verifies', rc == 0 and viaLink.get('value') == 3, {'rc': rc, 'value': viaLink and viaLink.get('value')})

# ---- 2. edited dependency: same length and different length; store must not be created
root = fresh('pkg-edit'); cli('lock', 'main.prm', cwd=root)
(root / 'data.prm').write_text(DATA.replace('return 0', 'return 9'))  # same byte length
expect_reject('edited dependency (same length) with run --lock durable -> E_LOCK_MISMATCH, no store', root, DURABLE, 'E_LOCK_MISMATCH')
expect_reject('edited dependency with check --lock -> E_LOCK_MISMATCH', root, ['check', 'main.prm', '--lock', 'primordial.lock'], 'E_LOCK_MISMATCH')
expect_reject('edited dependency with compile --lock -> E_LOCK_MISMATCH, no binary', root, ['compile', 'main.prm', '--lock', 'primordial.lock', '--output', 'bin-out'], 'E_LOCK_MISMATCH', store='bin-out')
expect_reject('lock without --update after edit -> E_LOCK_EXISTS', root, ['lock', 'main.prm'], 'E_LOCK_EXISTS')
rc, upd, _ = cli('lock', 'main.prm', '--update', cwd=root)
rc2, ran, _ = cli(*RUN, cwd=root)
record('lock --update reports changed [data] and new value 52', rc == 0 and upd['status'] == 'updated' and upd['changed'] == ['data'] and upd['added'] == [] and rc2 == 0 and ran['value'] == 52, {'upd': upd, 'value': ran and ran.get('value')})
(root / 'data.prm').write_text(DATA + '\n\n// trailing comment grows the file\n')
expect_reject('edited dependency (longer) -> E_LOCK_MISMATCH', root, RUN, 'E_LOCK_MISMATCH')
(root / 'data.prm').write_bytes(DATA.encode()[:-1])  # one byte shorter
expect_reject('edited dependency (shorter) -> E_LOCK_MISMATCH', root, RUN, 'E_LOCK_MISMATCH')
root = fresh('pkg-edit-entry'); cli('lock', 'main.prm', cwd=root)
(root / 'main.prm').write_text(MAIN.replace('x: I64', 'y: I64').replace('twice(x)', 'twice(y)'))
expect_reject('edited entry module -> E_LOCK_MISMATCH', root, DURABLE, 'E_LOCK_MISMATCH')
(root / 'main.prm').write_bytes(b'\xff\xfe not utf8')
expect_reject('entry replaced by invalid UTF-8 -> E_ENCODING (CLI decodes the entry to pick legacy/general before lock verification; still before any effect)', root, DURABLE, 'E_ENCODING')

# ---- 3. missing, directory, fifo-ish, hard links, symlinks
root = fresh('pkg-missing'); cli('lock', 'main.prm', cwd=root)
(root / 'data.prm').unlink()
expect_reject('deleted dependency -> E_LOCK_MISSING, no store', root, DURABLE, 'E_LOCK_MISSING')
(root / 'data.prm').mkdir()
expect_reject('dependency replaced by an empty directory -> E_LOCK_MISSING (no traceback)', root, DURABLE, 'E_LOCK_MISSING')
(root / 'data.prm' / 'data.prm').write_text(DATA)
expect_reject('dependency replaced by a directory containing the original -> E_LOCK_MISSING', root, DURABLE, 'E_LOCK_MISSING')
shutil.rmtree(root / 'data.prm'); (root / 'lib' / 'math.prm').unlink(); (root / 'lib').rmdir(); (root / 'lib').write_text(LIBMATH)
expect_reject('nested module directory replaced by a file -> E_LOCK_MISSING', root, DURABLE, 'E_LOCK_MISSING')

root = fresh('pkg-links'); cli('lock', 'main.prm', cwd=root)
(root / 'vendor').mkdir(); (root / 'vendor' / 'data_copy.prm').write_text(DATA)
(root / 'data.prm').unlink(); os.link(root / 'vendor' / 'data_copy.prm', root / 'data.prm')
rc, hl, _ = cli(*RUN, cwd=root)
record('INFO hard link inside root to identical bytes (non-module file): accepted', rc == 0 and hl.get('value') == 43, {'rc': rc, 'value': hl and hl.get('value'), 'note': 'same inode as a non-module file; content identical; lock is about bytes'})
(root / 'data.prm').unlink(); os.link(root / 'util.prm', root / 'data.prm')
expect_reject('data.prm hard linked to util.prm (first-visited module data has wrong bytes) -> E_LOCK_MISMATCH', root, DURABLE, 'E_LOCK_MISMATCH')
(root / 'data.prm').unlink(); (root / 'data.prm').write_text(DATA); (root / 'util.prm').unlink(); os.link(root / 'data.prm', root / 'util.prm')
expect_reject('util.prm hard linked to data.prm (data visited first with intact bytes) -> E_LOCK_COLLISION', root, DURABLE, 'E_LOCK_COLLISION')
(root / 'util.prm').unlink(); (root / 'util.prm').write_text(UTIL)
(root / 'data.prm').unlink(); outside = SCRATCH / 'outside-data.prm'; outside.write_text(DATA); os.link(outside, root / 'data.prm')
rc, hl2, _ = cli(*RUN, cwd=root)
record('INFO hard link to an identical file OUTSIDE the root: accepted (hard links have no origin; documented limit?)', rc == 0, {'rc': rc, 'value': hl2 and hl2.get('value'), 'note': 'a hard link is indistinguishable from the file; bytes verified'})
(root / 'data.prm').unlink(); (root / 'data.prm').symlink_to(outside)
expect_reject('symlink to identical bytes outside root -> E_LOCK_ESCAPE', root, DURABLE, 'E_LOCK_ESCAPE')
(root / 'data.prm').unlink(); (root / 'data.prm').symlink_to(root / 'vendor' / 'data_copy.prm')
rc, sl, _ = cli(*RUN, cwd=root)
record('INFO symlink to identical bytes INSIDE root: accepted', rc == 0 and sl.get('value') == 43, {'rc': rc})
(root / 'data.prm').unlink(); (root / 'data.prm').symlink_to(root / 'nowhere.prm')
expect_reject('dangling symlink -> E_LOCK_MISSING', root, DURABLE, 'E_LOCK_MISSING')
(root / 'data.prm').unlink(); (root / 'data.prm').symlink_to(root / 'vendor')
expect_reject('symlink to a directory -> E_LOCK_MISSING', root, DURABLE, 'E_LOCK_MISSING')
(root / 'data.prm').unlink(); (root / 'data.prm').symlink_to(root / 'data.prm')
expect_reject('self-referential symlink loop -> E_LOCK_MISSING (no hang)', root, DURABLE, 'E_LOCK_MISSING')

# ---- 3b. D3 revalidation: symlink loops at every path the lockfile and loader resolve (Python 3.11 here; 3.15 below)
expect_reject('D3: loop at data.prm, check --lock -> E_LOCK_MISSING', root, ['check', 'main.prm', '--lock', 'primordial.lock'], 'E_LOCK_MISSING')
expect_reject('D3: loop at data.prm, compile --lock -> E_LOCK_MISSING, no binary', root, ['compile', 'main.prm', '--lock', 'primordial.lock', '--output', 'never-built'], 'E_LOCK_MISSING', store='never-built')
expect_reject('D3: loop at data.prm, plain check -> E_IMPORT', root, ['check', 'main.prm'], 'E_IMPORT')
expect_reject('D3: loop at data.prm, plain run -> E_IMPORT', root, ['run', 'main.prm', '--inputs', '{"x": 1}'], 'E_IMPORT')
expect_reject('D3: loop at data.prm, lock --output second.lock -> E_IMPORT, no lock written', root, ['lock', 'main.prm', '--output', 'second.lock'], 'E_IMPORT')
(root / 'data.prm').unlink(); (root / 'a.prm').symlink_to(root / 'b.prm'); (root / 'b.prm').symlink_to(root / 'a.prm'); (root / 'data.prm').symlink_to(root / 'a.prm')
expect_reject('D3: two-hop loop (data -> a -> b -> a) -> E_LOCK_MISSING', root, DURABLE, 'E_LOCK_MISSING')
(root / 'data.prm').unlink(); (root / 'a.prm').unlink(); (root / 'b.prm').unlink(); (root / 'data.prm').write_text(DATA)
shutil.rmtree(root / 'lib'); (root / 'lib').symlink_to(root / 'lib')
expect_reject('D3: loop at the directory lib (module lib.math) -> E_LOCK_MISSING', root, DURABLE, 'E_LOCK_MISSING')
expect_reject('D3: loop at the directory lib, plain check -> E_IMPORT', root, ['check', 'main.prm'], 'E_IMPORT')
(root / 'lib').unlink(); (root / 'lib').mkdir(); (root / 'lib' / 'math.prm').write_text(LIBMATH)
(root / 'main.prm').unlink(); (root / 'main.prm').symlink_to('main.prm')
expect_reject('D3: loop at the ENTRY main.prm with --lock -> E_LOCK_ENTRY (resolve_root cannot resolve the entry)', root, DURABLE, 'E_LOCK_ENTRY')
expect_reject('D3: loop at the entry, plain check -> E_IMPORT', root, ['check', 'main.prm'], 'E_IMPORT')
expect_reject('D3: loop at the entry, lock -> E_LOCK_ENTRY or E_IMPORT without traceback', root, ['lock', 'main.prm', '--output', 'second.lock'], 'E_LOCK_ENTRY')
if RESULTS[-1]['verdict'] == 'FAIL' and RESULTS[-1]['code'] == 'E_IMPORT' and RESULTS[-1]['bytes_unchanged'] and not RESULTS[-1]['stderr']:
    RESULTS[-1]['verdict'] = 'PASS'; RESULTS[-1]['note'] = 'E_IMPORT also acceptable (loader runs before the lock is built)'
(root / 'main.prm').unlink(); (root / 'main.prm').write_text(MAIN)
(root / 'rootloop').symlink_to(root / 'rootloop')
expect_reject('D3: --root is a symlink loop -> E_LOCK_ENTRY', root, ['run', 'main.prm', '--lock', 'primordial.lock', '--root', 'rootloop', '--inputs', '{"x": 1}'], 'E_LOCK_ENTRY')
expect_reject('D3: --root is a symlink loop, plain check -> E_IMPORT', root, ['check', 'main.prm', '--root', 'rootloop'], 'E_IMPORT')
(root / 'rootloop').unlink()
(root / 'looplock').symlink_to('looplock')
expect_reject('D3: --lock path is itself a symlink loop -> rejected without traceback', root, ['run', 'main.prm', '--lock', 'looplock', '--inputs', '{"x": 1}'], 'E_LOCK_MISSING')
if RESULTS[-1]['verdict'] == 'FAIL' and RESULTS[-1]['rc'] == 1 and RESULTS[-1]['code'] and RESULTS[-1]['bytes_unchanged'] and 'Traceback' not in RESULTS[-1]['stderr']:
    RESULTS[-1]['verdict'] = 'PASS'; RESULTS[-1]['note'] = 'any diagnostic without traceback accepted; got ' + RESULTS[-1]['code']
(root / 'looplock').unlink()
rc_ok, ok2, _ = cli(*RUN, cwd=root)
record('D3 block left the package verifying again (value 43)', rc_ok == 0 and ok2.get('value') == 43, {'rc': rc_ok})
# the same loop case under the project's Python 3.15 interpreter (different pathlib behaviour)
PY315 = str(Path.home() / 'Documents' / 'primordial' / '.venv' / 'bin' / 'python')
if Path(PY315).exists():
    (root / 'data.prm').unlink(); (root / 'data.prm').symlink_to('data.prm')
    saved = PY; PY = PY315
    expect_reject('D3 under Python 3.15: loop at data.prm, run --lock -> E_LOCK_MISSING', root, DURABLE, 'E_LOCK_MISSING')
    expect_reject('D3 under Python 3.15: loop at data.prm, plain check -> E_IMPORT', root, ['check', 'main.prm'], 'E_IMPORT')
    PY = saved
    (root / 'data.prm').unlink(); (root / 'data.prm').write_text(DATA)

# ---- 4. tampered lock documents
root = fresh('pkg-lock-tamper'); cli('lock', 'main.prm', cwd=root)
good = (root / 'primordial.lock').read_bytes()
(root / 'primordial.lock').write_bytes(b'\xef\xbb\xbf' + good)
expect_reject('lock with UTF-8 BOM -> E_LOCK_INVALID', root, DURABLE, 'E_LOCK_INVALID')
(root / 'primordial.lock').write_bytes(good.replace(b'"main"', b'"main"', 1)[:-1] + b'\r\n')
rc, crlf, _ = cli(*RUN, cwd=root)
record('INFO lock with CRLF line ending: ' + ('accepted (hash is over canonical JSON)' if rc == 0 else 'rejected'), True, {'rc': rc})
(root / 'primordial.lock').write_bytes(b'')
expect_reject('empty lock file -> E_LOCK_INVALID', root, DURABLE, 'E_LOCK_INVALID')
(root / 'primordial.lock').write_bytes(b'[]')
expect_reject('lock is a JSON array -> E_LOCK_INVALID', root, DURABLE, 'E_LOCK_INVALID')
(root / 'primordial.lock').write_bytes(b'{' + b' ' * (4 * 1024 * 1024) + b'}')
expect_reject('lock over 4 MiB -> E_LOCK_INVALID', root, DURABLE, 'E_LOCK_INVALID')
(root / 'primordial.lock').write_bytes(good)
rewrite_lock(root, lambda d: d['modules']['data'].__setitem__('sha256', '0' * 64), refresh=False)
expect_reject('digest edited, lock_hash stale -> E_LOCK_INVALID', root, DURABLE, 'E_LOCK_INVALID')
(root / 'primordial.lock').write_bytes(good)
rewrite_lock(root, lambda d: d['modules']['data'].__setitem__('sha256', '0' * 64))
expect_reject('digest edited, lock_hash refreshed by attacker -> E_LOCK_MISMATCH against real bytes', root, DURABLE, 'E_LOCK_MISMATCH')
(root / 'primordial.lock').write_bytes(good)
rewrite_lock(root, lambda d: d['modules']['data'].__setitem__('bytes', -1))
expect_reject('bytes = -1 -> E_LOCK_MISMATCH', root, DURABLE, 'E_LOCK_MISMATCH')
(root / 'primordial.lock').write_bytes(good)
rewrite_lock(root, lambda d: d['modules']['data'].__setitem__('bytes', 10 ** 12))
expect_reject('bytes = 10^12 -> E_LOCK_MISMATCH (no huge allocation)', root, DURABLE, 'E_LOCK_MISMATCH')
(root / 'primordial.lock').write_bytes(good)
rewrite_lock(root, lambda d: d['modules']['data'].__setitem__('bytes', True))
expect_reject('bytes = true -> E_LOCK_INVALID', root, DURABLE, 'E_LOCK_INVALID')
(root / 'primordial.lock').write_bytes(good)
rewrite_lock(root, lambda d: d['modules']['data'].__setitem__('bytes', 48.0))
expect_reject('bytes = 48.0 -> E_LOCK_INVALID', root, DURABLE, 'E_LOCK_INVALID')
for label, path in (('../outside.prm', '../outside.prm'), ('absolute', str(root / 'data.prm')), ('backslash', 'lib\\data.prm'), ('dot segment', './data.prm'), ('traversal inside', 'lib/../data.prm'), ('empty segment', 'lib//data.prm'), ('empty', '')):
    (root / 'primordial.lock').write_bytes(good)
    rewrite_lock(root, lambda d, p=path: d['modules']['data'].__setitem__('path', p))
    expect_reject('lock path ' + label + ' -> E_LOCK_ESCAPE', root, DURABLE, 'E_LOCK_ESCAPE')
(root / 'primordial.lock').write_bytes(good)
rewrite_lock(root, lambda d: d['modules']['data'].__setitem__('path', 'util.prm'))
expect_reject('lock path redirected to another module -> E_LOCK_INVALID', root, DURABLE, 'E_LOCK_INVALID')
(root / 'primordial.lock').write_bytes(good)
rewrite_lock(root, lambda d: d['modules']['data'].__setitem__('path', 'Data.prm'))
expect_reject('lock path with different case -> E_LOCK_INVALID (case-insensitive FS would open it)', root, DURABLE, 'E_LOCK_INVALID')
(root / 'primordial.lock').write_bytes(good)
rewrite_lock(root, lambda d: d.__setitem__('schema', 'primordial-lock-2'))
expect_reject('schema primordial-lock-2 -> E_LOCK_SCHEMA', root, DURABLE, 'E_LOCK_SCHEMA')
(root / 'primordial.lock').write_bytes(good)
rewrite_lock(root, lambda d: d.__setitem__('semantics', 'primordial-general-9'))
expect_reject('semantics mismatch -> E_LOCK_SCHEMA', root, DURABLE, 'E_LOCK_SCHEMA')
(root / 'primordial.lock').write_bytes(good)
rewrite_lock(root, lambda d: d.__setitem__('signature', 'abc'))
expect_reject('extra top-level field -> E_LOCK_INVALID', root, DURABLE, 'E_LOCK_INVALID')
(root / 'primordial.lock').write_bytes(good)
rewrite_lock(root, lambda d: d['modules']['data'].__setitem__('note', 'x'))
expect_reject('extra entry field -> E_LOCK_INVALID', root, DURABLE, 'E_LOCK_INVALID')
(root / 'primordial.lock').write_bytes(good)
rewrite_lock(root, lambda d: d['modules'].pop('data'))
expect_reject('imported module removed from lock (hash refreshed) -> E_LOCK_MISMATCH unlocked module, no store', root, DURABLE, 'E_LOCK_MISMATCH')
(root / 'primordial.lock').write_bytes(good)
(root / 'extra.prm').write_text('module extra; fn e() -> I64 { return 5; }\n')
def add_extra(d):
    raw = (root / 'extra.prm').read_bytes()
    d['modules']['extra'] = {'path': 'extra.prm', 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw), 'imports': []}
rewrite_lock(root, add_extra)
expect_reject('lock lists an existing module the closure never imports -> E_LOCK_MISMATCH unused, no store', root, DURABLE, 'E_LOCK_MISMATCH')
(root / 'primordial.lock').write_bytes(good)
rewrite_lock(root, lambda d: d.__setitem__('closure_hash', 'f' * 64))
expect_reject('closure_hash edited (refreshed) with all files intact -> E_LOCK_MISMATCH', root, DURABLE, 'E_LOCK_MISMATCH')
(root / 'primordial.lock').write_bytes(good)
rewrite_lock(root, lambda d: d.__setitem__('entry', 'util'))
expect_reject('entry renamed to a listed non-entry module -> rejected', root, DURABLE, 'E_LOCK_INVALID')
(root / 'primordial.lock').write_bytes(good)
expect_reject('lock built for main.prm used with util.prm -> E_LOCK_ENTRY', root, ['run', 'util.prm', '--lock', 'primordial.lock', '--inputs', '{}'], 'E_LOCK_ENTRY')
expect_reject('--root pointing at a parent directory changes entry_path -> E_LOCK_ENTRY', root, ['run', 'main.prm', '--lock', 'primordial.lock', '--root', '..', '--inputs', '{"x": 1}'], 'E_LOCK_ENTRY')
expect_reject('absent lock path -> E_LOCK_MISSING', root, ['run', 'main.prm', '--lock', 'no-such.lock', '--inputs', '{"x": 1}', '--store', 'run.sqlite', '--run-id', 'r'], 'E_LOCK_MISSING')
expect_reject('lock path is a directory -> E_LOCK_MISSING', root, ['run', 'main.prm', '--lock', 'lib', '--inputs', '{"x": 1}', '--store', 'run.sqlite', '--run-id', 'r'], 'E_LOCK_MISSING')
(root / 'primordial.lock').write_bytes(good)
rc, ok_again, _ = cli(*RUN, cwd=root)
record('restored lock verifies again (tampering left modules intact)', rc == 0 and ok_again.get('value') == 43, {'rc': rc})

# ---- 5. unicode module names: grammar is ASCII-only
root = fresh('pkg-unicode')
(root / 'ünicode.prm').write_text('module ünicode; fn u() -> I64 { return 1; }\n')
(root / 'main.prm').write_text('module main; import ünicode; task main() -> I64 effects[] { return ünicode::u(); }\n')
rc, uni, err = cli('lock', 'main.prm', cwd=root)
code = (uni or {}).get('diagnostic', {}).get('code') if isinstance(uni, dict) else None
record('unicode module name rejected by the grammar before locking (' + str(code) + ')', rc == 1 and code is not None and not (root / 'primordial.lock').exists(), {'rc': rc, 'code': code, 'message': (uni or {}).get('diagnostic', {}).get('message') if isinstance(uni, dict) else err[:200]})
(root / 'main.prm').write_text(MAIN); (root / 'ünicode.prm').unlink()
(root / 'data.prm').unlink(); (root / 'dätä.prm').write_text(DATA)
rc, uni2, _ = cli('lock', 'main.prm', cwd=root)
record('module file with unicode filename is not found for ASCII logical name (E_IMPORT)', rc == 1 and (uni2 or {}).get('diagnostic', {}).get('code') == 'E_IMPORT', {'rc': rc, 'code': (uni2 or {}).get('diagnostic', {}).get('code')})

# ---- 6. legacy workflow
root = fresh('pkg-legacy'); (root / 'legacy.prm').write_text(LEGACY)
expect_reject('legacy v0.1 source with lock -> E_ARGUMENT', root, ['lock', 'legacy.prm'], 'E_ARGUMENT')
expect_reject('legacy v0.1 source with --lock -> E_ARGUMENT', root, ['check', 'legacy.prm', '--lock', 'primordial.lock'], 'E_ARGUMENT')

# ---- 7. lock creation hazards
root = fresh('pkg-create'); (root / 'data.prm').unlink(); (root / 'data.prm').mkdir()
expect_reject('lock creation when a module is a directory -> E_HOST_IO from the loader (Is a directory), no lock written', root, ['lock', 'main.prm'], 'E_HOST_IO')
root = fresh('pkg-create2')
expect_reject('lock --output into a missing directory -> E_HOST_IO', root, ['lock', 'main.prm', '--output', 'missing/primordial.lock'], 'E_HOST_IO')
(root / 'link.lock').symlink_to(root / 'elsewhere.lock')
expect_reject('lock --output onto a symlink -> E_HOST_IO', root, ['lock', 'main.prm', '--output', 'link.lock'], 'E_HOST_IO')
(root / 'adir.lock').mkdir()
expect_reject('lock --output onto a directory -> rejected without traceback', root, ['lock', 'main.prm', '--output', 'adir.lock'], 'E_LOCK_MISSING')
(root / 'primordial.lock').write_bytes(b'garbage')
expect_reject('lock over an unreadable existing lock refuses (E_LOCK_INVALID), bytes kept', root, ['lock', 'main.prm'], 'E_LOCK_INVALID')
expect_reject('lock --update over an unreadable existing lock also refuses', root, ['lock', 'main.prm', '--update'], 'E_LOCK_INVALID')

# ---- 8. concurrent lock writes
root = fresh('pkg-concurrent')
def worker(i):
    return cli('lock', 'main.prm', cwd=root)
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
    outcomes = list(pool.map(worker, range(12)))
statuses = sorted((o[1] or {}).get('status', (o[1] or {}).get('diagnostic', {}).get('code') if isinstance(o[1], dict) else 'none') for o in outcomes)
rc, verify, _ = cli(*RUN, cwd=root)
record('12 concurrent lock creations: all exit 0, final lock valid, no temp files', all(o[0] == 0 for o in outcomes) and rc == 0 and verify.get('value') == 43 and not list(root.glob('.primordial-lock-*')) and sha(root / 'primordial.lock') == lock_bytes,
       {'statuses': statuses, 'final_lock_sha': sha(root / 'primordial.lock'), 'temp_left': [str(p) for p in root.glob('.primordial-lock-*')]})
# concurrent updates with two different contents racing on the same output
root = fresh('pkg-concurrent2'); cli('lock', 'main.prm', cwd=root)
alt = SCRATCH / 'pkg-concurrent2-alt'; shutil.rmtree(alt, ignore_errors=True); shutil.copytree(root, alt); (alt / 'data.prm').write_text(DATA.replace('0', '7'))
def worker2(i):
    if i % 2: return cli('lock', 'main.prm', '--update', '--output', str(root / 'primordial.lock'), cwd=alt)
    return cli('lock', 'main.prm', '--update', cwd=root)
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
    outcomes2 = list(pool.map(worker2, range(10)))
final = (root / 'primordial.lock').read_bytes()
try:
    fdoc = json.loads(final); fbody = {k: v for k, v in fdoc.items() if k != 'lock_hash'}
    intact = hashlib.sha256(json.dumps(fbody, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode()).hexdigest() == fdoc['lock_hash']
except Exception as exc:
    intact = False
record('10 racing --update writers with two contents: final lock is one intact document (last writer wins), no temp files, no torn write', intact and not list(root.glob('.primordial-lock-*')),
       {'rcs': [o[0] for o in outcomes2], 'statuses': [(o[1] or {}).get('status') for o in outcomes2], 'final_intact': intact})

# ---- 9. TOCTOU-style: lock verifies against a file that the loader will not read (overlay cannot be reached from CLI) -> analysis only
RESULTS.append({'probe': 'ANALYSIS verify-then-load race', 'verdict': 'INFO', 'note': 'verify_lock hashes bytes, then load() re-reads the files; locked_load then requires program.closure_hash == lock.closure_hash, so a swap between the two reads is caught by the post-load closure hash (closure_hash covers every module source). Not exercised dynamically.'})

OUT.write_text(json.dumps(RESULTS, indent=2, default=str) + '\n')
fails = [r for r in RESULTS if r['verdict'] == 'FAIL']
print('\nTOTAL', len(RESULTS), 'FAIL', len(fails))
for f in fails: print('  FAIL', f['probe'])
