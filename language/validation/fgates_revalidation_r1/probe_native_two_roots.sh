#!/bin/sh
# VAL-F-REPRO: compile apps/indexer.prm from two clean roots with separate target dirs,
# different cwd, different TMPDIR and a different CARGO_HOME (a copy of the registry),
# then from the installed wheel (venv-one) into the shared target dir.
set -u
PY=~/.local/bin/python3.11
S=/private/tmp/fgates_revalidation_r1
rm -f $S/root-one/indexer-native $S/root-two/indexer-native $S/work/indexer-native
echo "== root-one: cwd=root-one/language, relative paths, default CARGO_HOME, default TMPDIR"
( cd $S/root-one/language && env -u PYTHONPATH PYTHONPATH=$S/root-one/language PRIMORDIAL_CARGO_TARGET_DIR=$S/root-one/target \
  $PY -m primordial compile apps/indexer.prm --output ../indexer-native --json ) > $S/root-one/compile.json 2> $S/root-one/compile.err
echo "exit=$?"; cat $S/root-one/compile.json; head -c 2000 $S/root-one/compile.err
echo "== root-two: cwd=$S, absolute paths, CARGO_HOME=$S/cargo-home-two, TMPDIR=$S/tmp-two"
( cd $S && env -u PYTHONPATH PYTHONPATH=$S/root-two/language PRIMORDIAL_CARGO_TARGET_DIR=$S/root-two/target CARGO_HOME=$S/cargo-home-two TMPDIR=$S/tmp-two \
  $PY -m primordial compile $S/root-two/language/apps/indexer.prm --output $S/root-two/indexer-native --json ) > $S/root-two/compile.json 2> $S/root-two/compile.err
echo "exit=$?"; cat $S/root-two/compile.json; head -c 2000 $S/root-two/compile.err
echo "== venv-one (installed wheel): cwd=$S/work, shared target dir"
( cd $S/work && env -u PYTHONPATH PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target \
  $S/venv-one/bin/primordial compile indexer.prm --output indexer-native --json ) > $S/work/compile.json 2> $S/work/compile.err
echo "exit=$?"; cat $S/work/compile.json; head -c 2000 $S/work/compile.err
echo "== hashes"
shasum -a 256 $S/root-one/indexer-native $S/root-two/indexer-native $S/work/indexer-native
echo "== uuids"
for b in $S/root-one/indexer-native $S/root-two/indexer-native $S/work/indexer-native; do dwarfdump --uuid $b 2>/dev/null || otool -l $b | grep -A2 LC_UUID; done
echo "== embedded path prefixes (strings, absolute, grouped by first two components)"
for b in $S/root-one/indexer-native $S/root-two/indexer-native; do echo "-- $b"; strings -n 8 $b | grep -o '^/[A-Za-z0-9_.-]*/[A-Za-z0-9_.-]*' | sort | uniq -c | sort -rn | head; strings -n 8 $b | grep -c "fgates_revalidation_r1"; strings -n 8 $b | grep -c "~"; done
