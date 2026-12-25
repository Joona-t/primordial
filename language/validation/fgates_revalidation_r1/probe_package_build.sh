#!/bin/sh
# VAL-F-PACKAGE / VAL-F-REPRO: build the distribution in two clean roots with `primordial package`.
set -u
PY=~/.local/bin/python3.11
S=/private/tmp/fgates_revalidation_r1
for r in root-one root-two; do
  rm -rf $S/$r/dist
  echo "== $r package build (cwd=$S/$r)"
  ( cd $S/$r && env -u PYTHONPATH PYTHONPATH=$S/$r/language $PY -m primordial package --source language --output dist --json )
  echo "exit=$?"
done
echo "== sha256 of artifacts"
shasum -a 256 $S/root-one/dist/*.whl $S/root-one/dist/*.tar.gz $S/root-one/dist/raw/*.tar.gz $S/root-two/dist/*.whl $S/root-two/dist/*.tar.gz $S/root-two/dist/raw/*.tar.gz
echo "== cmp"
cmp $S/root-one/dist/*.whl $S/root-two/dist/*.whl && echo "wheel byte-identical"
cmp $S/root-one/dist/primordial_language-0.1.0.tar.gz $S/root-two/dist/primordial_language-0.1.0.tar.gz && echo "normalized sdist byte-identical"
cmp $S/root-one/dist/raw/*.tar.gz $S/root-two/dist/raw/*.tar.gz || echo "raw sdists differ (expected)"
echo "== package-compare"
( cd $S && env -u PYTHONPATH PYTHONPATH=$S/root-one/language $PY -m primordial package-compare root-one/dist/build-receipt.json root-two/dist/build-receipt.json --json )
