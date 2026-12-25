#!/bin/zsh
# After the fix: warm `before` target (C2 hash neutrality, C3 variable, X1 config), then a fresh target (C1 cold with the variable; config spelling with a planted decoy at the formerly assumed path).
set -u
R=/private/tmp/compile_hardening_r1_repair_2
PY=$HOME/.local/bin/python3.11
export PYTHONPATH=$HOME/Documents/primordial/language
show() { $PY -c "import json,sys;d=json.load(open(sys.argv[1]));print(d['status'], 'binary', d['binary_sha256'][:16], 'closure', d['closure_hash'][:16], 'runtime', d['runtime_sources_sha256'][:16], 'cleared', d['cleared_environment'])" $1 || tail -3 ${1%.json}.err; }
cd $R/before; export PRIMORDIAL_CARGO_TARGET_DIR=$R/before/target
echo "== A1 (warm, hash neutrality of the artifact report): normal compile of x.prm, expect C2's 1013ea38 $(date -u +%T)"
$PY -m primordial compile x.prm --output a1x --no-notices --json > a1x.json 2> a1x.err; echo "exit=$?"; show a1x.json; cmp a1x c2x && echo "IDENTICAL TO C2 (message-format flag is hash-neutral)"
echo "== A3 (warm): compile y.prm (7) with CARGO_BUILD_TARGET=aarch64-apple-darwin $(date -u +%T)"
env CARGO_BUILD_TARGET=aarch64-apple-darwin $PY -m primordial compile y.prm --output a3y --no-notices --json > a3y.json 2> a3y.err; echo "exit=$?"; show a3y.json
echo "-- a3y computes:"; env PATH=/nonexistent ./a3y --json; echo "-- cmp a3y c5y (clean y):"; cmp a3y c5y && echo "IDENTICAL TO THE CLEAN HOST BUILD OF y (variable cleared, host default)"
echo "== AX1 (warm): .cargo/config.toml above the target root with [build] target = host; release/ holds x; compile y.prm (7) $(date -u +%T)"
mkdir -p .cargo && printf '[build]\ntarget = "aarch64-apple-darwin"\n' > .cargo/config.toml
$PY -m primordial compile y.prm --output ax1y --no-notices --json > ax1y.json 2> ax1y.err; echo "exit=$?"; show ax1y.json
echo "-- ax1y computes:"; env PATH=/nonexistent ./ax1y --json; echo "-- cmp ax1y c2x (stale x?):"; cmp ax1y c2x || echo "NOT the previous program's binary"; shasum -a 256 ax1y target/aarch64-apple-darwin/release/primordial-program
rm .cargo/config.toml; rmdir .cargo
W=$R/after; rm -rf $W; mkdir -p $W; cd $W; export PRIMORDIAL_CARGO_TARGET_DIR=$W/target
cp $R/before/x.prm $R/before/y.prm .
echo "== A-C1 (fresh target, cold): CARGO_BUILD_TARGET=aarch64-apple-darwin from the start, compile x.prm $(date -u +%T)"
env CARGO_BUILD_TARGET=aarch64-apple-darwin $PY -m primordial compile x.prm --output ac1x --no-notices --json > ac1x.json 2> ac1x.err; echo "exit=$?"; show ac1x.json; env PATH=/nonexistent ./ac1x --json; ls $W/target
echo "== A-DECOY (same target): plant a decoy at target/release/primordial-program? it is x's real binary now; config [build] target = host; compile y.prm (7) $(date -u +%T)"
mkdir -p .cargo && printf '[build]\ntarget = "aarch64-apple-darwin"\n' > .cargo/config.toml
shasum -a 256 target/release/primordial-program
$PY -m primordial compile y.prm --output adecoy --no-notices --json > adecoy.json 2> adecoy.err; echo "exit=$?"; show adecoy.json
echo "-- adecoy computes:"; env PATH=/nonexistent ./adecoy --json; echo "-- cmp adecoy ac1x:"; cmp adecoy ac1x || echo "NOT the previous program's binary"; shasum -a 256 target/release/primordial-program target/aarch64-apple-darwin/release/primordial-program
rm .cargo/config.toml; rmdir .cargo
echo "done $(date -u +%T)"; du -sh $W/target; df -h /private/tmp | tail -1
