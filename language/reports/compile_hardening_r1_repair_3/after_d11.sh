#!/bin/zsh
# D11 after the fix (same probes as repro_d11.sh, outputs a*): CARGO_INCREMENTAL, CARGO_BUILD_INCREMENTAL and a config-file
# [build] incremental = true above a fresh target root, against a clean control. Program y.prm returns 7.
set -u
R=/private/tmp/compile_hardening_r1_repair_3
PY=$HOME/.local/bin/python3.11
cd $R/cwd
printf 'module main;\ntask main()->I64 effects[]{return 7;}\n' > y.prm
export PYTHONPATH=$HOME/Documents/primordial/language PRIMORDIAL_CARGO_TARGET_DIR=$R/target
report() { $PY -c "
import json; d=json.load(open('$2')); print('$1', 'status', d.get('status'), 'binary', (d.get('binary_sha256') or '')[:16], 'cleared', d.get('cleared_environment'), 'release_profile.incremental =', (d.get('release_profile') or {}).get('incremental'), 'runtime', (d.get('runtime_sources_sha256') or '')[:8])
if d.get('diagnostic'): print('   diagnostic', json.dumps(d['diagnostic'])[:300])"; }
rm -f $R/.cargo/config.toml
echo "== R0 control (clean env, cold target) $(date -u +%T)"; $PY -m primordial compile y.prm --output a0 --no-notices --json > a0.json; echo "exit=$?"; report A0 a0.json
echo "== R1 CARGO_INCREMENTAL=1 $(date -u +%T)"; env CARGO_INCREMENTAL=1 $PY -m primordial compile y.prm --output a1 --no-notices --json > a1.json; echo "exit=$?"; report A1 a1.json
echo "== R2 CARGO_BUILD_INCREMENTAL=true"; env CARGO_BUILD_INCREMENTAL=true $PY -m primordial compile y.prm --output a2 --no-notices --json > a2.json; echo "exit=$?"; report A2 a2.json
echo "== R3 config file above the target root: [build] incremental = true"; mkdir -p $R/.cargo; printf '[build]\nincremental = true\n' > $R/.cargo/config.toml; $PY -m primordial compile y.prm --output a3 --no-notices --json > a3.json; echo "exit=$?"; report A3 a3.json; rm -f $R/.cargo/config.toml
echo "== R4 control again"; $PY -m primordial compile y.prm --output a4 --no-notices --json > a4.json; echo "exit=$?"; report A4 a4.json
echo "== hashes"; shasum -a 256 r0 a0 a1 a2 a3 a4
echo "== incremental dir"; ls $R/target/release/incremental 2>/dev/null | head -3
echo "== a0 and a3 compute 7"; env PATH=/nonexistent ./a0 --json; env PATH=/nonexistent ./a3 --json
echo "done $(date -u +%T)"; df -h /private/tmp | tail -1
