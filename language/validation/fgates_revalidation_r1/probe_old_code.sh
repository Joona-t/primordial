#!/bin/sh
# Do the four new regression tests fail on the pre-repair code? Copy of language/ with the five product files restored from HEAD.
set -u
S=/private/tmp/fgates_revalidation_r1; PY=~/.local/bin/python3.11; REPO=~/Documents/primordial
rm -rf "${S:?}"/oldcode; mkdir -p $S/oldcode
rsync -a --exclude '__pycache__' --exclude 'out' --exclude 'target' --exclude 'validation' --exclude 'reports' --exclude 'live-trials' --exclude '*.sqlite' $REPO/language/ $S/oldcode/language/
cd $REPO
for f in primordial/migration.py primordial/packaging.py primordial/general/checker.py primordial/lockfile.py design/editor/diagnostic-codes.json; do git show HEAD:language/$f > $S/oldcode/language/$f; done
cd $S/oldcode && git -C $REPO diff --quiet HEAD -- language/primordial/migration.py && echo "WARNING: working tree migration.py equals HEAD" || echo "restored HEAD versions of 5 files (differ from working tree)"
for t in "test_lockfile.py -k loop" "test_migration.py -k aliasing" "test_editor.py -k registered" "test_reproducibility.py -k symlinked"; do
  set -- $t; echo "== OLD CODE: $t"; ( cd $S/oldcode && env -u PYTHONPATH PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target $PY -m unittest $S/oldcode/language/tests/$1 $2 $3 2>&1 | tail -6 )
done
echo "== NEW CODE (working tree), same four tests"
for t in "test_lockfile.py -k loop" "test_migration.py -k aliasing" "test_editor.py -k registered" "test_reproducibility.py -k symlinked"; do
  set -- $t; echo "== NEW CODE: $t"; ( cd $REPO && env -u PYTHONPATH PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target $PY -m unittest language/tests/$1 $2 $3 2>&1 | tail -4 )
done
