#!/bin/zsh
S=/private/tmp/compile_hardening_scrutiny_r1; W=$S/sigterm; rm -rf $W; mkdir -p $W/target; cd $W
printf 'module main;\ntask main()->I64 effects[]{return 41+1;}\n' > tiny.prm
export PYTHONPATH=~/Documents/primordial/language PRIMORDIAL_CARGO_TARGET_DIR=$W/target
echo "== SIGTERM 12 s into a cold-target compile (runtime crates compiling)"
~/.local/bin/python3.11 -m primordial compile tiny.prm --output t6 --json > out.json 2> err.txt & pid=$!
sleep 12; echo "children of $pid before TERM:"; pgrep -P $pid | xargs -I{} ps -o pid=,comm= -p {} ; kill -TERM $pid; wait $pid; echo "compile exit=$?"
echo "stdout: $(cat out.json)"; echo "stderr tail: $(tail -3 err.txt)"
sleep 2; echo "after: t6 exists? $([ -e t6 ] && echo yes || echo no); t6.notices exists? $([ -e t6.notices ] && echo yes || echo no); leftover cargo/rustc processes: $(pgrep -l -f "$W/target" | wc -l | tr -d ' ')"
pgrep -fl "$W/target" | head -3
echo "== then a normal compile into the same (partially built) target must still succeed with the baseline tiny hash fa2aa862..."
~/.local/bin/python3.11 -m primordial compile tiny.prm --output t7 --json | cut -c1-200; echo "exit=$?"
du -sh $W/target; echo "done $(date -u +%T)"
