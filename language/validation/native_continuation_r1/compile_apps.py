"""Compile the three applications through the public CLI into validator-owned paths, retaining IR, generated Rust and the
compile receipt. The shared Cargo target was emptied by a host reboot, so the first build is a cold offline --locked build;
if the product's 300 s cargo timeout trips, the attempt is retained and retried once (cargo keeps partial progress)."""
import sys; sys.path.insert(0, __import__('os').path.expanduser('~/Documents/primordial/language/validation/native_continuation_r1'))
from common import *
import hashlib
BIN.mkdir(exist_ok=True)
for name in ['indexer', 'inventory', 'worker']:
    for attempt in (1, 2):
        out = BIN/name
        for stale in (out, OUT/f'build/{name}.ir.json', OUT/f'build/{name}.rs'):
            if stale.exists(): stale.unlink()  # the compiler refuses to overwrite any of its three outputs (observed: E_HOST_IO 'Native output already exists')
        r = command([PY, '-m', 'primordial', 'compile', APPS/(name+'.prm'), '--root', APPS, '--output', out,
                     '--emit-ir', OUT/f'build/{name}.ir.json', '--emit-rust', OUT/f'build/{name}.rs', '--json'], timeout=1200)
        (OUT/f'build/{name}-compile-attempt{attempt}.json').write_text(json.dumps(r, indent=1, ensure_ascii=True))
        if r.get('status') == 'compiled':
            (OUT/f'build/{name}-compile.json').write_text(json.dumps(r, indent=1, ensure_ascii=True)); break
        print(name, 'attempt', attempt, 'failed:', str(r)[:300], flush=True)
    check(f'compile/{name}/status', r.get('status'), 'compiled')
    if r.get('status') != 'compiled': continue
    check(f'compile/{name}/toolchain_is_1.99.1', r.get('toolchain', '').startswith('rustc 1.99.1'), True)
    check(f'compile/{name}/binary_sha_matches_file', hashlib.sha256(out.read_bytes()).hexdigest(), r.get('binary_sha256'))
    check(f'compile/{name}/ir_sha_matches_file', hashlib.sha256((OUT/f'build/{name}.ir.json').read_bytes()).hexdigest(), r.get('ir_sha256'))
    check(f'compile/{name}/rust_sha_matches_file', hashlib.sha256((OUT/f'build/{name}.rs').read_bytes()).hexdigest(), r.get('generated_source_sha256'))
    ftype = subprocess.run(['file', '-b', str(out)], capture_output=True, text=True).stdout.strip()
    libs = subprocess.run(['otool', '-L', str(out)], capture_output=True, text=True).stdout
    strs = subprocess.run(['strings', '-', str(out)], capture_output=True).stdout.decode('utf-8', 'replace')
    src = (OUT/f'build/{name}.rs').read_text()
    info = {'file': ftype, 'otool_L': [l.strip().split(' ')[0] for l in libs.splitlines()[1:]],
            'size': out.stat().st_size,
            'binary_strings_mentioning_python': sorted({s for s in strs.splitlines() if 'python' in s.lower()})[:20],
            'binary_mentions_libpython': 'libpython' in strs.lower(),
            'generated_rs_mentions': {k: src.count(k) for k in ['python', 'subprocess', 'Command::new', 'eval(', 'include_str', 'include_bytes', 'fn main', 'primordial_native::']},
            'generated_rs_lines': src.count('\n'), 'generated_fn_count': src.count('\nfn ') + src.count('\npub fn ')}
    (OUT/f'build/{name}-binary-inspection.json').write_text(json.dumps(info, indent=1, ensure_ascii=True))
    check(f'compile/{name}/mach_o_arm64', 'Mach-O 64-bit executable arm64' in ftype, True)
    check(f'compile/{name}/no_libpython_linked', any('python' in l.lower() for l in info['otool_L']), False)
    check(f'compile/{name}/generated_source_has_no_python_or_subprocess', (info['generated_rs_mentions']['python'], info['generated_rs_mentions']['subprocess'], info['generated_rs_mentions']['Command::new']), (0, 0, 0))
    check(f'compile/{name}/generated_source_has_functions', info['generated_fn_count'] > 3, True)
save('compile-checks')
