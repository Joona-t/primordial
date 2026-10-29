#!/bin/zsh
# D10 reproduction before any product change: fresh target, C1 (variable set from the start), C2 (x=42 normal), C3 (y=7 with CARGO_BUILD_TARGET).
set -u
R=/private/tmp/compile_hardening_r1_repair_2
PY=$HOME/.local/bin/python3.11
W=$R/before; rm -rf $W; mkdir -p $W; cd $W
export PYTHONPATH=$HOME/Documents/primordial/language PRIMORDIAL_CARGO_TARGET_DIR=$W/target
printf 'module main;\ntask main()->I64 effects[]{return 41+1;}\n' > x.prm
printf 'module main;\ntask main()->I64 effects[]{return 7;}\n' > y.prm
echo "== C1: fresh target, CARGO_BUILD_TARGET=aarch64-apple-darwin, compile x.prm $(date -u +%T)"
env CARGO_BUILD_TARGET=aarch64-apple-darwin $PY -m primordial compile x.prm --output c1 --json > c1.json 2> c1.err; echo "exit=$?"; cut -c1-400 c1.json; ls -d c1* ; ls $W/target; ls $W/target/aarch64-apple-darwin 2>/dev/null
echo "== C2: normal compile of x.prm (42) $(date -u +%T)"
$PY -m primordial compile x.prm --output c2x --json > c2x.json 2> c2x.err; echo "exit=$?"; $PY -c "import json;d=json.load(open('c2x.json'));print(d['status'], 'binary', d['binary_sha256'][:16], 'closure', d['closure_hash'][:16], 'runtime', d['runtime_sources_sha256'][:16])" || tail -3 c2x.err
env PATH=/nonexistent ./c2x --json
echo "== C3: compile y.prm (7) with CARGO_BUILD_TARGET=aarch64-apple-darwin $(date -u +%T)"
env CARGO_BUILD_TARGET=aarch64-apple-darwin $PY -m primordial compile y.prm --output c3y --json > c3y.json 2> c3y.err; echo "exit=$?"; $PY -c "import json;d=json.load(open('c3y.json'));print(d['status'], 'binary', d['binary_sha256'][:16], 'closure', d['closure_hash'][:16], 'cleared', d['cleared_environment'])" || tail -3 c3y.err
echo "-- c3y computes:"; [ -e c3y ] && env PATH=/nonexistent ./c3y --json
echo "-- cmp c3y c2x:"; [ -e c3y ] && cmp c3y c2x && echo "IDENTICAL TO THE PREVIOUS PROGRAM'S BINARY (stale artifact)"
ls -la $W/target/release/primordial-program $W/target/aarch64-apple-darwin/release/primordial-program 2>/dev/null
echo "-- reference run of y.prm"; $PY -m primordial run y.prm --json
echo "done $(date -u +%T)"; du -sh $W/target
