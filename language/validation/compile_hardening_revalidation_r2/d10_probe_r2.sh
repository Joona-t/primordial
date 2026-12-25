#!/bin/zsh
# Revalidation round 2 of D10 (stale binary under CARGO_BUILD_TARGET / [build] target) on a FRESH target directory,
# plus a fresh adversarial pass on the artifact-report path: decoy at the old assumed path, two triples, a foreign triple,
# Cargo terminal settings that could disturb the JSON report, and CARGO_INCREMENTAL (not in CLEARED_VARIABLES).
set -u
R=/private/tmp/compile_hardening_scrutiny_r1/revalidation_r2
PY=$HOME/.local/bin/python3.11
W=$R/d10; rm -rf $W; mkdir -p $W/.cargo $W/cwd; cd $W/cwd
export PYTHONPATH=$HOME/Documents/primordial/language PRIMORDIAL_CARGO_TARGET_DIR=$W/target
HOST=$(rustc -vV | awk '/^host:/{print $2}'); echo "host triple: $HOST"
printf 'module main;\ntask main()->I64 effects[]{return 41+1;}\n' > x.prm
printf 'module main;\ntask main()->I64 effects[]{return 7;}\n' > y.prm
report() { $PY -c "
import json,sys
try: d=json.load(open('$2'))
except Exception as e: print('$1', 'NO JSON', e); sys.exit()
n=d.get('notices'); print('$1', 'status', d.get('status'), 'binary', (d.get('binary_sha256') or '')[:16], 'closure', (d.get('closure_hash') or '')[:16], 'cleared', d.get('cleared_environment'))
if d.get('diagnostic'): print('   diagnostic', json.dumps(d['diagnostic'])[:700])"; }
runbin() { [ -x "$1" ] && env PATH=/nonexistent "$1" --json || echo "(no binary $1)"; }

echo "== C1: fresh target, CARGO_BUILD_TARGET=$HOST from the start, compile x.prm (expected: compiled, 42, name recorded) $(date -u +%T)"
env CARGO_BUILD_TARGET=$HOST $PY -m primordial compile x.prm --output c1 --json > c1.json 2> c1.err; echo "exit=$?"; report C1 c1.json; tail -2 c1.err; runbin ./c1
echo "target layout:"; ls $W/target; ls -d $W/target/$HOST 2>/dev/null || echo "(no per-triple dir: the variable was cleared)"
echo "== C2: normal compile of x.prm $(date -u +%T)"
$PY -m primordial compile x.prm --output c2x --json > c2x.json 2> c2x.err; echo "exit=$?"; report C2 c2x.json; runbin ./c2x
cmp c1 c2x && echo "C1 == C2 (variable had no effect on bytes)"
echo "== C3: compile y.prm (7) with CARGO_BUILD_TARGET=$HOST (the D10 trigger) $(date -u +%T)"
env CARGO_BUILD_TARGET=$HOST $PY -m primordial compile y.prm --output c3y --json > c3y.json 2> c3y.err; echo "exit=$?"; report C3 c3y.json; tail -2 c3y.err; runbin ./c3y
cmp -s c3y c2x && echo "STALE: c3y identical to x's binary" || echo "c3y differs from x's binary (expected)"
echo "reference:"; $PY -m primordial run y.prm --json

echo "== X1: [build] target = \"$HOST\" in a config file above the target root ($W/.cargo/config.toml; Cargo runs from target/program-build) — stated limit: hash changes, binary must still be y's $(date -u +%T)"
printf '[build]\ntarget = "%s"\n' $HOST > $W/.cargo/config.toml
$PY -m primordial compile y.prm --output x1y --json > x1y.json 2> x1y.err; echo "exit=$?"; report X1 x1y.json; tail -2 x1y.err; runbin ./x1y
cmp -s x1y c2x && echo "STALE: x1y identical to x's binary" || echo "x1y is not x's binary"
cmp -s x1y c3y && echo "x1y == c3y (same bytes as the default-target build)" || echo "x1y != c3y (triple-spelled build hashes differently: the stated limit)"
echo "target layout now:"; ls $W/target; ls $W/target/$HOST 2>/dev/null
echo "== X2: decoy: plant x's binary at the old assumed path target/release/primordial-program while [build] target is in effect; compile y again under a new name $(date -u +%T)"
mkdir -p $W/target/release; cp c2x $W/target/release/primordial-program; shasum -a 256 $W/target/release/primordial-program | cut -c1-16
$PY -m primordial compile y.prm --output x2y --json > x2y.json 2> x2y.err; echo "exit=$?"; report X2 x2y.json; runbin ./x2y
cmp -s x2y c2x && echo "STALE: decoy was copied" || echo "decoy not copied (x2y is y's)"; echo "decoy still in place: $(shasum -a 256 $W/target/release/primordial-program | cut -c1-16)"
echo "== X3: two triples: [build] target = [\"$HOST\", \"x86_64-apple-darwin\"] (expected: a named E_NATIVE_BUILD, never 'compiled' with wrong bytes) $(date -u +%T)"
printf '[build]\ntarget = ["%s", "x86_64-apple-darwin"]\n' $HOST > $W/.cargo/config.toml
$PY -m primordial compile y.prm --output x3y --json > x3y.json 2> x3y.err; echo "exit=$?"; report X3 x3y.json; tail -3 x3y.err | cut -c1-300; ls -d x3y* 2>/dev/null || echo "(nothing written)"
echo "== X4: foreign triple alone: [build] target = \"x86_64-apple-darwin\" $(date -u +%T)"
printf '[build]\ntarget = "x86_64-apple-darwin"\n' > $W/.cargo/config.toml
$PY -m primordial compile y.prm --output x4y --json > x4y.json 2> x4y.err; echo "exit=$?"; report X4 x4y.json; tail -3 x4y.err | cut -c1-300; [ -e x4y ] && file x4y || echo "(nothing written)"
rm -f $W/.cargo/config.toml
echo "== X5: Cargo terminal settings around the JSON report: CARGO_TERM_QUIET=true, CARGO_TERM_VERBOSE=true, CARGO_TERM_PROGRESS_WHEN=always, CARGO_TERM_COLOR=always $(date -u +%T)"
env CARGO_TERM_QUIET=true $PY -m primordial compile y.prm --output x5q --json > x5q.json 2> x5q.err; echo "quiet exit=$?"; report X5q x5q.json; runbin ./x5q
env CARGO_TERM_VERBOSE=true CARGO_TERM_PROGRESS_WHEN=always CARGO_TERM_COLOR=always $PY -m primordial compile y.prm --output x5v --json > x5v.json 2> x5v.err; echo "verbose exit=$?"; report X5v x5v.json; runbin ./x5v
printf '[term]\nquiet = true\nverbose = true\n' > $W/.cargo/config.toml
$PY -m primordial compile y.prm --output x5c --json > x5c.json 2> x5c.err; echo "config exit=$?"; report X5c x5c.json; runbin ./x5c; rm -f $W/.cargo/config.toml
echo "== X6: CARGO_INCREMENTAL=1 and CARGO_BUILD_INCREMENTAL=true (profile pins incremental=false; the env var is documented to override the profile) $(date -u +%T)"
env CARGO_INCREMENTAL=1 $PY -m primordial compile y.prm --output x6a --json > x6a.json 2> x6a.err; echo "exit=$?"; report X6a x6a.json; runbin ./x6a
cmp -s x6a c3y && echo "x6a == c3y (CARGO_INCREMENTAL=1 hash-neutral)" || echo "x6a != c3y: CARGO_INCREMENTAL CHANGED THE BINARY with nothing recorded"
ls -d $W/target/release/incremental 2>/dev/null && echo "(incremental dir present under release)" || echo "(no release/incremental dir)"
env CARGO_BUILD_INCREMENTAL=true $PY -m primordial compile y.prm --output x6b --json > x6b.json 2> x6b.err; echo "exit=$?"; report X6b x6b.json
cmp -s x6b c3y && echo "x6b == c3y (CARGO_BUILD_INCREMENTAL hash-neutral)" || echo "x6b != c3y: CARGO_BUILD_INCREMENTAL CHANGED THE BINARY"
echo "== X7: control after everything (y again, must equal c3y)"; $PY -m primordial compile y.prm --output x7y --json > x7y.json 2> x7y.err; echo "exit=$?"; report X7 x7y.json; cmp -s x7y c3y && echo "x7y == c3y" || echo "x7y != c3y (cache poisoned?)"
echo "== all hashes"; shasum -a 256 c1 c2x c3y x1y x2y x5q x5v x5c x6a x6b x7y 2>/dev/null
echo "done $(date -u +%T)"; du -sh $W/target; df -h /private/tmp | tail -1
