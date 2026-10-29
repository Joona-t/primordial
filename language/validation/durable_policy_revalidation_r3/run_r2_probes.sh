#!/bin/zsh
# Runs the round-2 probes (copied, lane path changed) sequentially against HEAD 510e7db and the fresh binary.
set -u
cd ~/Documents/primordial
OUT=language/validation/durable_policy_revalidation_r3
PY=~/.local/bin/python3.11
for p in semantics lock inputs_o1_n3 sidecar_n1 storeinfo_n2 n4_n5 adhoc; do
  echo "== $(date '+%H:%M:%S') start $p"
  $PY $OUT/probe_$p.py > $OUT/$p.log 2>&1; echo "   rc=$? $(tail -n 1 $OUT/$p.log)"
done
echo "== $(date '+%H:%M:%S') start legacy_unchanged"
zsh $OUT/probe_legacy_unchanged.sh > $OUT/legacy_unchanged.log 2>&1; echo "   rc=$?"
echo "== $(date '+%H:%M:%S') all done"
