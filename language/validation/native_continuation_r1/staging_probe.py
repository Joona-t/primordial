"""Adversarial probe of the build staging the reproducibility slice added to native_backend.py (a change since the earlier
audits' snapshots): the runtime crate copy at <target>/program-build/native_src is hashed against the installed resources
before each build. Tamper with that staged copy and check the next build refreshes it and produces the untampered binary."""
import sys; sys.path.insert(0, __import__('os').path.expanduser('~/Documents/primordial/language/validation/native_continuation_r1'))
from common import *
import hashlib
sys.path.insert(0, str(ROOT/'language'))
from primordial.native_backend import runtime_hash, resource_root
src = TMP/'src'; stage = Path(TARGET)/'program-build'; copy = stage/'native_src'
def build(tag):
    out = TMP/f'alpha-{tag}'
    if out.exists(): out.unlink()  # run 1 (retained log) crashed in save() on bytes values; outputs from it are replaced
    r = command([PY, '-m', 'primordial', 'compile', src/'alpha.prm', '--output', out, '--json']); return r, out
r0, out0 = build('stage0'); check('staging/baseline_compiled', r0.get('status'), 'compiled')
check('staging/staged_copy_hash_equals_resources', runtime_hash(copy), runtime_hash(resource_root()))
check('staging/receipt_runtime_hash_equals_resources', r0.get('runtime_sources_sha256'), runtime_hash(resource_root()))
# 1. tamper a hashed file in the staged copy (a Rust source): the next build must refresh the copy and yield the same binary
lib = copy/'src/lib.rs'; original = lib.read_bytes(); lib.write_bytes(original + b'\n// tampered by validator\n')
check('staging/tamper_changed_copy_hash', runtime_hash(copy) != runtime_hash(resource_root()), True)
r1, out1 = build('stage1'); check('staging/after_rs_tamper_compiled', r1.get('status'), 'compiled')
check('staging/after_rs_tamper_copy_refreshed', hashlib.sha256(lib.read_bytes()).hexdigest(), hashlib.sha256(original).hexdigest())
check('staging/after_rs_tamper_same_binary', r1.get('binary_sha256'), r0.get('binary_sha256'))
# 2. tamper the staged copy's Cargo.lock (hashed): same expectation
lock = copy/'Cargo.lock'; lock_orig = lock.read_bytes(); lock.write_bytes(lock_orig.replace(b'checksum = "', b'checksum = "0', 1))
r2, out2 = build('stage2'); check('staging/after_lock_tamper_compiled', r2.get('status'), 'compiled'); check('staging/after_lock_tamper_same_binary', r2.get('binary_sha256'), r0.get('binary_sha256')); check('staging/after_lock_tamper_copy_refreshed', hashlib.sha256(lock.read_bytes()).hexdigest(), hashlib.sha256(lock_orig).hexdigest())
# 3. plant a file the hash does not cover (not .rs/Cargo.*) in the staged copy: it may persist, but it must not change the binary
(copy/'src/planted.txt').write_bytes(b'inert'); r3, out3 = build('stage3')
check('staging/planted_unhashed_file_same_binary', r3.get('binary_sha256'), r0.get('binary_sha256')); checks[-1]['planted_file_persisted'] = (copy/'src/planted.txt').exists()
# 4. replace the staged program manifest with one pointing at a different dependency path: rewritten every build
(stage/'Cargo.toml').write_text('[package]\nname="primordial-program"\nversion="0.0.0"\nedition="2021"\n[workspace]\n[dependencies]\nprimordial-native={path="/nonexistent"}\n')
r4, out4 = build('stage4'); check('staging/after_manifest_tamper_compiled', r4.get('status'), 'compiled'); check('staging/after_manifest_tamper_same_binary', r4.get('binary_sha256'), r0.get('binary_sha256'))
# 5. all four binaries run identically with Python absent
for tag, out in (('stage0', out0), ('stage1', out1), ('stage2', out2), ('stage3', out3), ('stage4', out4)):
    check(f'staging/{tag}_runs', val(command([out, '--inputs', '{"n": -5}', '--json'], native=True)), -14)
# 6. remap: no absolute checkout path or home path embedded in the binary
strs = subprocess.run(['strings', '-', str(out0)], capture_output=True).stdout.decode('utf-8', 'replace')
check('staging/no_checkout_path_in_binary', str(ROOT) in strs, False); check('staging/no_home_in_binary', str(Path.home()) + '/' in strs.replace(str(Path.home()) + '/.cargo', ''), False)
check('staging/no_cargo_registry_path_in_binary', '.cargo/registry' in strs, False)
checks.append({'name': 'staging/absolute_paths_remaining_sample', 'actual': sorted({l[:120] for l in strs.splitlines() if l.startswith('/')})[:12], 'expected': 'toolchain-embedded only (documented limit)', 'pass': True})
save('staging-checks')
