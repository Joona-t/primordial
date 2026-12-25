#!/bin/zsh
set -u
S=/private/tmp/compile_hardening_scrutiny_r1
PY=~/.local/bin/python3.11
export PYTHONPATH=~/Documents/primordial/language PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
W=$S/race; rm -rf $W; mkdir -p $W; cd $W
printf 'module main;\ntask main()->I64 effects[]{return 41+1;}\n' > tiny.prm
echo "== R0: warm the shared target with one tiny compile (timing reference)"
time $PY -m primordial compile tiny.prm --output warm --json > r0.json; echo "exit=$?"; $PY -c "import json;d=json.load(open('r0.json'));print(d['status'], d['binary_sha256'][:16], d['notices'])"

echo "== R1: TOCTOU — create <output>.notices (with operator data) while the build is running, after the pre-build check"
$PY -m primordial compile tiny.prm --output t1 --json > r1.json 2> r1.err & pid=$!
sleep 1.5; mkdir t1.notices && echo "operator data" > t1.notices/keep.txt && echo "created t1.notices/keep.txt at +1.5s while compile pid $pid runs"
wait $pid; echo "compile exit=$?"; cat r1.json; echo; echo "stderr: $(cat r1.err | tail -2)"
echo "after: t1 binary exists? $([ -e t1 ] && echo yes || echo no); t1.notices exists? $([ -e t1.notices ] && echo yes || echo no); keep.txt exists? $([ -e t1.notices/keep.txt ] && echo yes || echo no)"

echo "== R2: two concurrent compiles to the same output path (both pass the pre-build check)"
$PY -m primordial compile tiny.prm --output t2 --json > r2a.json 2>&1 & pa=$!
$PY -m primordial compile tiny.prm --output t2 --json > r2b.json 2>&1 & pb=$!
wait $pa; ea=$?; wait $pb; eb=$?; echo "exits a=$ea b=$eb"; echo "a: $(cat r2a.json | cut -c1-300)"; echo "b: $(cat r2b.json | cut -c1-300)"
echo "after: t2 exists? $([ -e t2 ] && echo yes || echo no); t2.notices complete? $([ -e t2.notices/third-party-notices.json ] && echo yes || echo no) files=$(find t2.notices -type f 2>/dev/null | wc -l | tr -d ' ')"
[ -e t2 ] && ./t2 --json

echo "== R3: SIGTERM during the Cargo build (no output may remain)"
$PY -m primordial compile tiny.prm --output t3 --json > r3.json 2> r3.err & pid=$!
sleep 1.5; kill -TERM $pid; wait $pid; echo "compile exit=$?"; echo "stdout: $(cat r3.json)"; echo "stderr tail: $(tail -1 r3.err)"
echo "after: t3 exists? $([ -e t3 ] && echo yes || echo no); t3.notices exists? $([ -e t3.notices ] && echo yes || echo no)"
ls /private/tmp/primordial-native-readiness/target/release/primordial-program >/dev/null 2>&1 && echo "(cached release binary present in shared target, as expected)"

echo "== R4: SIGKILL the moment the binary appears (between binary copy and bundle completion)"
$PY -m primordial compile tiny.prm --output t4 --json > r4.json 2> r4.err & pid=$!
for i in $(seq 1 400); do if [ -e t4 ]; then kill -KILL $pid; echo "killed at first sight of t4 (poll $i)"; break; fi; sleep 0.02; done
wait $pid; echo "compile exit=$?"; echo "stdout: $(cat r4.json)"
echo "after: t4 exists? $([ -e t4 ] && echo yes || echo no) size=$(stat -f %z t4 2>/dev/null); t4.notices exists? $([ -e t4.notices ] && echo yes || echo no) files=$(find t4.notices -type f 2>/dev/null | wc -l | tr -d ' ') json=$([ -e t4.notices/third-party-notices.json ] && echo yes || echo no)"
echo "== R5: a second compile to the same output after R4 (does the leftover block it, and is anything repaired?)"
$PY -m primordial compile tiny.prm --output t4 --json; echo "exit=$?"
echo "done $(date -u +%T)"
