#!/bin/sh
# VAL-F-REPRO addendum: compile from the installed wheel (venv-one) into the shared target dir; cwd=work holds a copy of apps/*.prm
set -u
S=/private/tmp/fgates_revalidation_r1
cp $S/root-one/language/apps/*.prm $S/work/ 2>/dev/null; for d in $S/root-one/language/apps/*/; do case $d in *fixtures*) ;; *) cp -R $d $S/work/ ;; esac; done
ls $S/work
rm -f $S/work/indexer-native
( cd $S/work && env -u PYTHONPATH PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target \
  $S/venv-one/bin/primordial compile indexer.prm --output indexer-native --json ) > $S/work/compile.json 2> $S/work/compile.err
echo "exit=$?"; cat $S/work/compile.json; head -c 2000 $S/work/compile.err
echo "== hashes (root-one, root-two, venv-one/shared target)"
shasum -a 256 $S/root-one/indexer-native $S/root-two/indexer-native $S/work/indexer-native
dwarfdump --uuid $S/work/indexer-native
