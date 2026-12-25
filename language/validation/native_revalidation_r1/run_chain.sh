#!/bin/zsh
# Runs the reused probes in order; one log per probe; stops nothing on failure (each probe records its own checks).
cd ~/Documents/primordial
NEW=language/validation/native_revalidation_r1
export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
PY=~/.local/bin/python3.11
for p in compile_apps apps_probe apps_probe_corrected pure_probe depth_probe build_durable_probe foreign_probe ir_probe staging_probe; do
  echo "=== $p start $(date -u +%H:%M:%SZ)"
  $PY $NEW/$p.py > $NEW/logs/$p.log 2>&1; echo "=== $p rc=$? end $(date -u +%H:%M:%SZ)"
  tail -1 $NEW/logs/$p.log
done
$PY $NEW/summarize.py > $NEW/logs/summarize.log 2>&1
echo CHAIN_DONE
