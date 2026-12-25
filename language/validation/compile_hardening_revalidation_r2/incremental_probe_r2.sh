#!/bin/zsh
# Follow-up to X6: is the CARGO_INCREMENTAL / build.incremental effect deterministic, does the config-file spelling
# ([build] incremental = true above the target root) do the same, and what does the result claim meanwhile?
set -u
R=/private/tmp/compile_hardening_scrutiny_r1/revalidation_r2
PY=$HOME/.local/bin/python3.11
W=$R/d10; cd $W/cwd
export PYTHONPATH=$HOME/Documents/primordial/language PRIMORDIAL_CARGO_TARGET_DIR=$W/target
report() { $PY -c "
import json; d=json.load(open('$2')); print('$1', 'status', d.get('status'), 'binary', (d.get('binary_sha256') or '')[:16], 'cleared', d.get('cleared_environment'), 'release_profile.incremental =', (d.get('release_profile') or {}).get('incremental'))
if d.get('diagnostic'): print('   diagnostic', json.dumps(d['diagnostic'])[:300])"; }
rm -f $W/.cargo/config.toml
echo "== I0 control (clean env) $(date -u +%T)"; $PY -m primordial compile y.prm --output i0 --json > i0.json; echo "exit=$?"; report I0 i0.json
echo "== I1 CARGO_INCREMENTAL=1 (first)"; env CARGO_INCREMENTAL=1 $PY -m primordial compile y.prm --output i1 --json > i1.json; echo "exit=$?"; report I1 i1.json
echo "== I2 CARGO_INCREMENTAL=1 (second, warm incremental cache)"; env CARGO_INCREMENTAL=1 $PY -m primordial compile y.prm --output i2 --json > i2.json; echo "exit=$?"; report I2 i2.json
echo "== I3 CARGO_INCREMENTAL=1 after wiping the incremental dir (cold incremental)"; rm -rf $W/target/release/incremental; env CARGO_INCREMENTAL=1 $PY -m primordial compile y.prm --output i3 --json > i3.json; echo "exit=$?"; report I3 i3.json
echo "== I4 CARGO_INCREMENTAL=0 (explicit off)"; env CARGO_INCREMENTAL=0 $PY -m primordial compile y.prm --output i4 --json > i4.json; echo "exit=$?"; report I4 i4.json
echo "== I5 config file above the target root: [build] incremental = true"; printf '[build]\nincremental = true\n' > $W/.cargo/config.toml; $PY -m primordial compile y.prm --output i5 --json > i5.json; echo "exit=$?"; report I5 i5.json; rm -f $W/.cargo/config.toml
echo "== I6 CARGO_INCREMENTAL=1 on Python 3.15"; env CARGO_INCREMENTAL=1 $HOME/Documents/primordial/.venv/bin/python -m primordial compile y.prm --output i6 --json > i6.json; echo "exit=$?"; report I6 i6.json
echo "== I7 control again"; $PY -m primordial compile y.prm --output i7 --json > i7.json; echo "exit=$?"; report I7 i7.json
echo "== hashes"; shasum -a 256 i0 i1 i2 i3 i4 i5 i6 i7
echo "== incremental build evidence"; ls $W/target/release/incremental 2>/dev/null | head -3
echo "== strings census of i1 (does incremental embed any path?)"; printf 'rootpath=%s tmp=%s home=%s\n' "$(strings -a i1 | grep -c -F $W)" "$(strings -a i1 | grep -c -F /private/tmp)" "$(strings -a i1 | grep -c -F $HOME)"
echo "== all i*.json claim incremental=false and cleared [] ?"; $PY -c "
import json
for n in ('i1','i2','i3','i5','i6'):
    d=json.load(open(n+'.json')); print(n, 'release_profile.incremental', d['release_profile']['incremental'], 'cleared', d['cleared_environment'], 'binary==clean', d['binary_sha256']==json.load(open('i0.json'))['binary_sha256'])"
echo "== both binaries compute 7"; env PATH=/nonexistent ./i0 --json; env PATH=/nonexistent ./i1 --json
echo "done $(date -u +%T)"
