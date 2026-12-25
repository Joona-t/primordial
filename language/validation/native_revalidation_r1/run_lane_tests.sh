#!/bin/zsh
cd ~/Documents/primordial
export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
NEW=language/validation/native_revalidation_r1
for t in test_native_general_ir test_native_execution test_native_build test_native_applications test_native_durable test_native_transport test_general_core; do
  echo "=== 3.11 $t $(date -u +%H:%M:%SZ)"; ~/.local/bin/python3.11 -m unittest language.tests.$t -v 2>&1 | tail -4
done
echo "=== 3.11 test_native_transport_integration (discover -p) $(date -u +%H:%M:%SZ)"; ~/.local/bin/python3.11 -m unittest discover -s language/tests -p test_native_transport_integration.py -v 2>&1 | tail -4
for t in test_native_execution test_general_core; do
  echo "=== 3.15 $t $(date -u +%H:%M:%SZ)"; .venv/bin/python -m unittest language.tests.$t -v 2>&1 | tail -4
done
echo TESTS_DONE
