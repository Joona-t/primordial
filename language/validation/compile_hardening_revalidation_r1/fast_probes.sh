#!/bin/zsh
# D7 re-probes and D9/default-location probes on the shared cache (warm), tiny program.
set -u
R=/private/tmp/compile_hardening_scrutiny_r1/revalidation_r1
PY=$HOME/.local/bin/python3.11
PY315=$HOME/Documents/primordial/.venv/bin/python
export PYTHONPATH=$HOME/Documents/primordial/language PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
W=$R/fast; rm -rf $W; mkdir -p $W/work/.cargo $W/sub/dir; cd $W
printf 'module main;\ntask main()->I64 effects[]{return 41+1;}\n' > tiny.prm; cp tiny.prm work/tiny.prm
report() { $PY -c "
import json,sys; d=json.load(open('$2'))
n=d.get('notices'); print('$1', 'status', d.get('status'), 'binary', (d.get('binary_sha256') or '')[:16], 'runtime', (d.get('runtime_sources_sha256') or '')[:8], 'cleared', d.get('cleared_environment'), 'release_profile_keys', len(d.get('release_profile') or {}), 'notices', None if n is None else (n.get('path'), n.get('status'), n.get('sha256','')[:16]))
if d.get('diagnostic'): print('   diagnostic', d['diagnostic'])
"; }
echo "== B0 baseline (no overrides) $(date -u +%T)"
$PY -m primordial compile tiny.prm --output b0 --json > b0.json; echo "exit=$?"; report B0 b0.json
echo "== P1: CARGO_PROFILE_RELEASE_OPT_LEVEL=1"
env CARGO_PROFILE_RELEASE_OPT_LEVEL=1 $PY -m primordial compile tiny.prm --output p1 --json > p1.json; echo "exit=$?"; report P1 p1.json
echo "== P1b: CARGO_PROFILE_RELEASE_DEBUG=2 CARGO_PROFILE_RELEASE_LTO=fat CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1 CARGO_PROFILE_RELEASE_PANIC=abort CARGO_PROFILE_RELEASE_STRIP=none"
env CARGO_PROFILE_RELEASE_DEBUG=2 CARGO_PROFILE_RELEASE_LTO=fat CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1 CARGO_PROFILE_RELEASE_PANIC=abort CARGO_PROFILE_RELEASE_STRIP=none $PY -m primordial compile tiny.prm --output p1b --json > p1b.json; echo "exit=$?"; report P1b p1b.json
echo "== P1c: CARGO_PROFILE_RELEASE_OPT_LEVEL='' (empty) and CARGO_PROFILE_RELEASE_PACKAGE_AHASH_OPT_LEVEL=0 and CARGO_PROFILE_RELEASE_BUILD_OVERRIDE_OPT_LEVEL=0"
env CARGO_PROFILE_RELEASE_OPT_LEVEL='' CARGO_PROFILE_RELEASE_PACKAGE_AHASH_OPT_LEVEL=0 CARGO_PROFILE_RELEASE_BUILD_OVERRIDE_OPT_LEVEL=0 $PY -m primordial compile tiny.prm --output p1c --json > p1c.json; echo "exit=$?"; report P1c p1c.json
echo "== P2: cwd .cargo/config.toml with [profile.release] opt-level=1 debug=2 codegen-units=1 lto=true panic=abort + rustflags in both config channels"
cat > work/.cargo/config.toml <<'CFG'
[build]
rustflags = ["-Cdebuginfo=2"]
[target.aarch64-apple-darwin]
rustflags = ["-Cdebuginfo=2"]
[profile.release]
opt-level = 1
debug = 2
codegen-units = 1
lto = true
panic = "abort"
CFG
(cd work && $PY -m primordial compile tiny.prm --output p2 --json > ../p2.json); echo "exit=$?"; report P2 p2.json
echo "== P3: Python 3.15 with CARGO_PROFILE_RELEASE_OPT_LEVEL=1 RUSTFLAGS=-Cdebuginfo=2"
env CARGO_PROFILE_RELEASE_OPT_LEVEL=1 RUSTFLAGS=-Cdebuginfo=2 $PY315 -m primordial compile tiny.prm --output p3 --json > p3.json; echo "exit=$?"; report P3 p3.json
echo "== hashes"; shasum -a 256 b0 p1 p1b p1c work/p2 p3
echo "== strings census (b0, p1b, work/p2): registry / home / private-tmp"
for f in b0 p1b work/p2; do printf '%s registry=%s home=%s tmp=%s primordial-build=%s\n' $f "$(strings -a $f | grep -c -F /.cargo/registry)" "$(strings -a $f | grep -c -F $HOME)" "$(strings -a $f | grep -c -F /private/tmp)" "$(strings -a $f | grep -c -F /primordial-build/)"; done
echo "== values must not appear in results"; grep -c -E "fat|abort|AHASH|debuginfo" b0.json p1.json p1b.json p1c.json p2.json p3.json
echo "== run b0"; env PATH=/nonexistent ./b0 --json

echo; echo "== D9: --no-notices on both interpreters"
$PY -m primordial compile tiny.prm --output nn311 --no-notices --json > nn311.json; echo "exit=$?"; report NN311 nn311.json; ls -d nn311* 
$PY315 -m primordial compile tiny.prm --output nn315 --no-notices --json > nn315.json; echo "exit=$?"; report NN315 nn315.json; ls -d nn315*
echo "-- human output with --no-notices"; $PY -m primordial compile tiny.prm --output nn-human --no-notices | grep -n -i notices; ls -d nn-human*
echo "-- --help lists it:"; $PY -m primordial compile --help | grep -n -A1 no-notices
echo "-- flag order: before file"; $PY -m primordial compile --no-notices tiny.prm --output nn-order --json | cut -c1-80; ls -d nn-order*
echo "-- misspelling is refused"; $PY -m primordial compile tiny.prm --output nn-bad --no-notice --json; echo "exit=$?"; ls -d nn-bad* 2>/dev/null || echo "(nothing written)"
echo; echo "== default bundle location"
$PY -m primordial compile tiny.prm --output sub/dir/prog --json > loc1.json; echo "exit=$?"; report LOC1 loc1.json; ls -d sub/dir/*; 
$PY -m primordial compile tiny.prm --output $W/abs.bin --json > loc2.json; echo "exit=$?"; report LOC2 loc2.json; ls -d $W/abs.bin*
$PY -m primordial compile tiny.prm --output ./dotted.name.ext --json > loc3.json; echo "exit=$?"; report LOC3 loc3.json; ls -d dotted*
echo "-- bundle content hashes equal across locations:"; $PY -c "
import json
for f in ('b0','loc1','loc2','loc3','p2'): d=json.load(open(f+'.json')); print(f, d['notices']['sha256'][:16], d['notices']['packages'], d['notices']['unresolved'], d['notices']['status'])"
echo "-- bundle json output field and path census"; $PY -c "import json; d=json.load(open('sub/dir/prog.notices/third-party-notices.json')); print('output field:', repr(d['output']), 'status', d['status'])"
grep -r -l -F "$HOME" sub/dir/prog.notices | head -3; echo "home mentions (files): $(grep -r -l -F $HOME sub/dir/prog.notices | wc -l | tr -d ' ')"; echo "private/tmp mentions: $(grep -r -c -F /private/tmp sub/dir/prog.notices | grep -v ':0' | wc -l | tr -d ' ')"; echo ".staging present? $([ -e sub/dir/prog.notices/.staging ] && echo yes || echo no)"; echo "files in bundle: $(find sub/dir/prog.notices -type f | wc -l | tr -d ' ')"
echo "-- a pre-existing bundle directory is refused before any build (and left alone)"; mkdir pre.notices; echo keep > pre.notices/keep.txt; $PY -m primordial compile tiny.prm --output pre --json; echo "exit=$?"; ls pre.notices; [ -e pre ] && echo "BINARY WRITTEN (bad)" || echo "no binary"
echo "-- a pre-existing bundle *file* is refused"; touch prefile.notices; $PY -m primordial compile tiny.prm --output prefile --json; echo "exit=$?"; ls -la prefile.notices
echo "-- emit-ir path equal to the bundle path is refused"; $PY -m primordial compile tiny.prm --output eq --emit-ir eq.notices --json; echo "exit=$?"; ls -d eq* 2>/dev/null || echo "(nothing written)"
echo "done $(date -u +%T)"
