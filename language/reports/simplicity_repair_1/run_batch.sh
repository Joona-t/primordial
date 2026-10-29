#!/bin/zsh
cd ~/Documents/primordial
export PYTHONPATH=language PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
P=~/.local/bin/python3.11
OUT=/private/tmp/simplicity_repair_1/tests
for t in test_durable_policy test_native_applications test_native_execution test_native_durable test_applications test_trace test_benchmarks test_lockfile test_migration test_providers test_contracts test_compile_hardening test_distribution; do
  echo "=== $t start $(date +%T)" >> $OUT/batch.log
  $P -m unittest language.tests.$t > $OUT/$t.log 2>&1
  echo "=== $t exit=$? $(date +%T) :: $(tail -1 $OUT/$t.log)" >> $OUT/batch.log
done
echo "=== BATCH DONE $(date +%T)" >> $OUT/batch.log
