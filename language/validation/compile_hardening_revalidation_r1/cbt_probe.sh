#!/bin/zsh
# CARGO_BUILD_TARGET (an operator variable the backend does not clear) against a fresh target directory:
# (1) cold compile with the variable set from the start; (2) a normal compile of program X, then program Y with the variable set.
set -u
R=/private/tmp/compile_hardening_scrutiny_r1/revalidation_r1
PY=$HOME/.local/bin/python3.11
W=$R/cbt; rm -rf $W; mkdir -p $W; cd $W
export PYTHONPATH=$HOME/Documents/primordial/language PRIMORDIAL_CARGO_TARGET_DIR=$W/target
printf 'module main;\ntask main()->I64 effects[]{return 41+1;}\n' > x.prm
printf 'module main;\ntask main()->I64 effects[]{return 7;}\n' > y.prm
echo "== C1: fresh target, CARGO_BUILD_TARGET=aarch64-apple-darwin set from the start, compile x.prm $(date -u +%T)"
env CARGO_BUILD_TARGET=aarch64-apple-darwin $PY -m primordial compile x.prm --output c1 --json > c1.json 2> c1.err; echo "exit=$?"; cut -c1-400 c1.json; echo "stderr tail:"; tail -5 c1.err
ls -d c1* 2>/dev/null; ls $W/target 2>/dev/null; ls $W/target/aarch64-apple-darwin 2>/dev/null
echo "== C2: same fresh target, normal compile of x.prm (42) $(date -u +%T)"
$PY -m primordial compile x.prm --output c2x --json > c2x.json 2> c2x.err; echo "exit=$?"; $PY -c "import json;d=json.load(open('c2x.json'));print(d['status'], d['binary_sha256'][:16], d['closure_hash'][:16])" || tail -3 c2x.err
env PATH=/nonexistent ./c2x --json
echo "== C3: compile y.prm (7) with CARGO_BUILD_TARGET=aarch64-apple-darwin $(date -u +%T)"
env CARGO_BUILD_TARGET=aarch64-apple-darwin $PY -m primordial compile y.prm --output c3y --json > c3y.json 2> c3y.err; echo "exit=$?"; $PY -c "import json;d=json.load(open('c3y.json'));print(d['status'], 'binary', d['binary_sha256'][:16], 'closure', d['closure_hash'][:16], 'cleared', d['cleared_environment'])" || tail -3 c3y.err
echo "-- what does the binary named c3y compute? (y.prm says 7)"; [ -e c3y ] && env PATH=/nonexistent ./c3y --json
echo "-- is c3y byte-identical to c2x (the previous program's binary)?"; [ -e c3y ] && cmp c3y c2x && echo "IDENTICAL TO THE PREVIOUS PROGRAM'S BINARY (stale artifact)"
ls -la $W/target/release/primordial-program $W/target/aarch64-apple-darwin/release/primordial-program 2>/dev/null
echo "-- reference run of y.prm"; $PY -m primordial run y.prm --json
echo "== C4: CARGO_BUILD_TARGET_DIR / CARGO_TARGET_DIR set to elsewhere (the backend passes --target-dir explicitly)"
env CARGO_TARGET_DIR=$W/elsewhere CARGO_BUILD_TARGET_DIR=$W/elsewhere2 $PY -m primordial compile y.prm --output c4 --json > c4.json 2> c4.err; echo "exit=$?"; $PY -c "import json;d=json.load(open('c4.json'));print(d['status'], d['binary_sha256'][:16], 'cleared', d['cleared_environment'])" || tail -3 c4.err; env PATH=/nonexistent ./c4 --json; ls -d $W/elsewhere* 2>/dev/null || echo "(no elsewhere dirs created)"
echo "done $(date -u +%T)"; du -sh $W/target
