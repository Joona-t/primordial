#!/bin/zsh
cd $HOME/Documents/primordial
export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target PYTHONPATH=language PRIMORDIAL_LEAN=/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean
R=/private/tmp/compile_hardening_revalidation_r3
for t in test_compile_hardening test_native_build test_native_general_ir test_reproducibility test_editor test_general_core; do
  for py in "$HOME/.local/bin/python3.11:py311" ".venv/bin/python:py315"; do
    bin=${py%%:*}; tag=${py##*:}
    echo "== $t $tag start $(date -u +%T)"
    ( time $bin -m unittest language/tests/$t.py -v ) > $R/$t-$tag.log 2>&1; echo "   exit=$? $(tail -3 $R/$t-$tag.log | tr '\n' ' ')"
  done
done
echo "all done $(date -u +%T)"
