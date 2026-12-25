#!/bin/zsh
set -u
R=/private/tmp/compile_hardening_scrutiny_r1/revalidation_r2
cd $HOME/Documents/primordial
export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target PYTHONPATH=language
PY=$HOME/.local/bin/python3.11; PY315=$HOME/Documents/primordial/.venv/bin/python
t() { echo "== $1 $(date -u +%T) free=$(df -h /private/tmp | tail -1 | awk '{print $4}')"; shift; "$@"; echo "exit=$?"; }
t "test_compile_hardening py311" $PY -m unittest language/tests/test_compile_hardening.py -v > $R/test_compile_hardening-py311.log 2>&1; tail -3 $R/test_compile_hardening-py311.log
t "test_compile_hardening py315" $PY315 -m unittest language/tests/test_compile_hardening.py -v > $R/test_compile_hardening-py315.log 2>&1; tail -3 $R/test_compile_hardening-py315.log
t "test_native_build py311" $PY -m unittest language/tests/test_native_build.py -v > $R/test_native_build-py311.log 2>&1; tail -3 $R/test_native_build-py311.log
t "test_native_build py315" $PY315 -m unittest language/tests/test_native_build.py -v > $R/test_native_build-py315.log 2>&1; tail -3 $R/test_native_build-py315.log
t "test_reproducibility py311" $PY -m unittest language/tests/test_reproducibility.py -v > $R/test_reproducibility-py311.log 2>&1; tail -3 $R/test_reproducibility-py311.log
FREE=$(df -k /private/tmp | tail -1 | awk '{print $4}'); echo "free KiB after repro 3.11: $FREE"
if [ "$FREE" -gt 3500000 ]; then t "test_reproducibility py315" $PY315 -m unittest language/tests/test_reproducibility.py -v > $R/test_reproducibility-py315.log 2>&1; tail -3 $R/test_reproducibility-py315.log; else echo "SKIPPED test_reproducibility py315: disk reserve"; fi
echo "done $(date -u +%T) free=$(df -h /private/tmp | tail -1 | awk '{print $4}')"
