#!/bin/zsh
set -u
R=/private/tmp/compile_hardening_revalidation_r3
PY=$HOME/.local/bin/python3.11
A=$R/rootA; B=$R/x/y/z/rootB
export PYTHONPATH=$HOME/Documents/primordial/language
echo "== package artifacts (shasum)"; shasum -a 256 $A/dist/*.whl $A/dist/*.tar.gz $B/out/dist/*.whl $B/out/dist/*.tar.gz
echo "== wheel cmp"; cmp $A/dist/*.whl $B/out/dist/*.whl && echo "wheel IDENTICAL"
echo "== normalized sdist cmp"; cmp $A/dist/*.tar.gz $B/out/dist/*.tar.gz && echo "sdist IDENTICAL" || echo "sdist DIFFERS"
echo "== raw sdists (pre-normalization, differences allowed by design)"; ls $A/dist/raw $B/out/dist/raw 2>/dev/null; cmp $A/dist/raw/*.tar.gz $B/out/dist/raw/*.tar.gz 2>/dev/null && echo "raw identical" || echo "raw differs or absent"
echo "== package-compare"; $PY -m primordial package-compare $A/dist/build-receipt.json $B/out/dist/build-receipt.json --json; echo "exit=$?"
echo "== package receipts"; $PY -c "
import json
for n in ('A-package','B-package'):
    d=json.load(open('$R/'+n+'.json')); print(n, d['status'], d['interpreter'], d['setuptools'], d['inputs_sha256'][:16], {k:(v['sha256'][:16], v['bytes'], v.get('content_sha256','')[:16]) for k,v in d['artifacts'].items()})"
echo "== indexer binaries"; shasum -a 256 $A/indexer $B/out/indexer; cmp $A/indexer $B/out/indexer && echo "indexer IDENTICAL"; ls -l $A/indexer $B/out/indexer | awk '{print $5, $9}'
echo "== tiny binaries"; shasum -a 256 $A/tiny $B/out/tiny; cmp $A/tiny $B/out/tiny && echo "tiny IDENTICAL"
echo "== Mach-O UUID"; dwarfdump --uuid $A/indexer $B/out/indexer 2>/dev/null || otool -l $A/indexer | grep -A2 LC_UUID
echo "== notice bundles"; diff -r $A/indexer.notices $B/out/indexer.notices && echo "indexer bundles IDENTICAL"; diff -r $A/tiny.notices $B/out/tiny.notices && echo "tiny bundles IDENTICAL"; diff -r $A/indexer.notices $A/tiny.notices && echo "indexer vs tiny bundle IDENTICAL (program-independent)"
echo "files in A bundle: $(find $A/indexer.notices -type f | wc -l | tr -d ' ')"; $PY -c "import json; d=json.load(open('$A/indexer.notices/third-party-notices.json')); print('output field:', repr(d['output']), 'status', d['status'], 'unresolved', len(d['unresolved']), 'packages', len(d['packages']))"
echo "== independent bundle hash recomputation (sorted relative paths + NUL + bytes) vs recorded"; $PY -c "
import json,hashlib
from pathlib import Path
for root,res in (('$A/indexer.notices','$R/A-compile.json'),('$B/out/indexer.notices','$R/B-compile.json')):
    r=Path(root); h=hashlib.sha256(b''.join(str(p.relative_to(r)).encode()+b'\0'+p.read_bytes() for p in sorted(r.rglob('*')) if p.is_file())).hexdigest()
    rec=json.load(open(res))['notices']; print(root.split('/')[-2], 'recomputed', h[:16], 'recorded', rec['sha256'][:16], 'equal', h==rec['sha256'], rec['status'], rec['packages'], rec['unresolved'])"
echo "== compile results field by field (A vs B, indexer and tiny)"; $PY -c "
import json
for pair in (('A-compile','B-compile'),('A-tiny','B-tiny')):
    a=json.load(open('$R/'+pair[0]+'.json')); b=json.load(open('$R/'+pair[1]+'.json'))
    for k in sorted(set(a)|set(b)):
        same = a.get(k)==b.get(k)
        if k in ('output','path_remap','cleared_environment','notices'): print(pair, k, 'A=', json.dumps(a.get(k))[:300]); print(' '*len(str(pair)), k, 'B=', json.dumps(b.get(k))[:300])
        elif not same: print(pair, k, 'DIFFERS', a.get(k), b.get(k))
        else: print(pair, k, 'same', str(a.get(k))[:72])
"
echo "== cleared_environment must be exactly the variables set (A: 10 names, B: 11 names), values never recorded; release_profile pinned keys"
$PY -c "
import json
a=json.load(open('$R/A-compile.json')); b=json.load(open('$R/B-compile.json'))
print('A cleared', a['cleared_environment']); print('B cleared', b['cleared_environment'])
expA=sorted(['RUSTFLAGS','CARGO_BUILD_RUSTFLAGS','CARGO_ENCODED_RUSTFLAGS','CARGO_INCREMENTAL','CARGO_BUILD_INCREMENTAL','CARGO_BUILD_TARGET','CARGO_PROFILE_RELEASE_OPT_LEVEL','CARGO_PROFILE_RELEASE_DEBUG','CARGO_PROFILE_RELEASE_INCREMENTAL','CARGO_PROFILE_RELEASE_LTO'])
expB=sorted(['RUSTFLAGS','CARGO_BUILD_RUSTFLAGS','CARGO_ENCODED_RUSTFLAGS','CARGO_TARGET_AARCH64_APPLE_DARWIN_RUSTFLAGS','CARGO_INCREMENTAL','CARGO_BUILD_INCREMENTAL','CARGO_BUILD_TARGET','CARGO_PROFILE_RELEASE_CODEGEN_UNITS','CARGO_PROFILE_RELEASE_PANIC','CARGO_PROFILE_RELEASE_STRIP','CARGO_PROFILE_RELEASE_OVERFLOW_CHECKS'])
print('A exact:', a['cleared_environment']==expA, 'B exact:', b['cleared_environment']==expB)
print('release_profile equal:', a['release_profile']==b['release_profile'], len(a['release_profile']), 'keys:', a['release_profile'])
print('result keys:', sorted(a))
print('names build.incremental pin anywhere in result?', 'build.incremental' in json.dumps(a), '| any key named build_config/build_profile:', [k for k in a if 'build' in k])
for n in ('A-compile','B-compile','A-tiny','B-tiny'):
    t=open('$R/'+n+'.json').read()
    leaks=[m for m in ('LEAK','fat','abort','cap-lints','Cdebuginfo','opt-level=','x86_64-unknown-linux-gnu','aarch64-apple-darwin','symbols','/private/tmp','/Users/','decoy') if m in t]
    print(n, 'value/path leaks in result JSON:', leaks)
"
echo "== staged manifest profile (root A and B)"; sed -n '/profile.release/,$p' $A/tgt/target/program-build/Cargo.toml; echo ---; sed -n '/profile.release/,$p' $B/tgt/program-build/Cargo.toml
echo "== strings census of the two indexer binaries"
for f in $A/indexer $B/out/indexer; do
  printf '%s\n  rootA=%s rootB=%s HOME=%s /Users/=%s /private/tmp=%s /.cargo/registry=%s cargo-home-B=%s LEAK-markers=%s primordial-build/registry=%s /rustc/=%s homebrew=%s\n' $f \
   "$(strings -a $f | grep -c -F $A)" "$(strings -a $f | grep -c -F $B)" "$(strings -a $f | grep -c -F $HOME)" "$(strings -a $f | grep -c -F /Users/)" "$(strings -a $f | grep -c -F /private/tmp)" "$(strings -a $f | grep -c -F /.cargo/registry)" "$(strings -a $f | grep -c -F $B/ch)" "$(strings -a $f | grep -c -E '[A-Z]+_LEAK')" "$(strings -a $f | grep -c -F /primordial-build/registry)" "$(strings -a $f | grep -c -F /rustc/)" "$(strings -a $f | grep -c -F /opt/homebrew)"
done
echo "== strings census of the bundles"
for d in $A/indexer.notices $B/out/indexer.notices; do printf '%s home=%s tmp=%s cargohomeB=%s LEAK=%s\n' $d "$(grep -r -l -F $HOME $d | wc -l | tr -d ' ')" "$(grep -r -l -F /private/tmp $d | wc -l | tr -d ' ')" "$(grep -r -l -F $B/ch $d | wc -l | tr -d ' ')" "$(grep -r -l LEAK $d | wc -l | tr -d ' ')"; done
echo "== the binaries run with PATH=/nonexistent"; env PATH=/nonexistent $A/tiny --json; echo " exit=$?"; env PATH=/nonexistent $B/out/tiny --json; echo " exit=$?"
echo "== incremental directories after the cold builds"; ls -la $A/tgt/target/release/incremental $B/tgt/release/incremental 2>&1 | head; find $A/tgt/target $B/tgt -type d -name incremental -exec sh -c 'echo "$1: $(ls "$1" | wc -l | tr -d " ") entries"' _ {} \;
