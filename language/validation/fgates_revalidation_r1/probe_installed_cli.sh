#!/bin/sh
# VAL-F-PACKAGE: fresh venv from the root-one wheel, exercised from an unrelated cwd with PYTHONPATH unset.
set -u
S=/private/tmp/fgates_revalidation_r1; PY=~/.local/bin/python3.11; A=$S/root-one/language/apps
cd $S/work || exit 1
echo "== wheel installed"; shasum -a 256 $S/root-one/dist/primordial_language-0.1.0-py3-none-any.whl; env -u PYTHONPATH $S/venv-one/bin/pip list 2>/dev/null | grep -i primordial
echo "== version / import location"; env -u PYTHONPATH $S/venv-one/bin/primordial --version; env -u PYTHONPATH $S/venv-one/bin/python -I -c "import primordial; print(primordial.__file__)"
echo "== check"; env -u PYTHONPATH $S/venv-one/bin/primordial check indexer.prm --json | head -c 300; echo
echo "== run indexer (installed) vs reference evaluator (checkout copy)"
env -u PYTHONPATH $S/venv-one/bin/primordial run indexer.prm --input-file $A/fixtures/index.json --fuel 5000000 --json > run-indexer-installed.json; echo "exit=$?"
( cd $S/root-one/language && env -u PYTHONPATH PYTHONPATH=$S/root-one/language $PY -m primordial run apps/indexer.prm --input-file apps/fixtures/index.json --fuel 5000000 --json > $S/work/run-indexer-reference.json ); echo "exit=$?"
cmp run-indexer-installed.json run-indexer-reference.json && echo "installed run output == reference run output"; shasum -a 256 run-indexer-installed.json
echo "== type error diagnostic"; env -u PYTHONPATH $S/venv-one/bin/primordial check $S/root-one/language/examples/rejected/absence-is-not-evidence.prm --json | head -c 200; echo; echo "exit=$?"
echo "== durable inventory run x3 (general store), runtime-inspect, legacy inspect refusal"
rm -f inv.sqlite inv.sqlite-journal
for i in 1 2 3; do env -u PYTHONPATH $S/venv-one/bin/primordial run $A/inventory.prm --input-file $A/fixtures/inventory-add.json --store inv.sqlite --run-id add-1 --capabilities $A/fixtures/capabilities.json --json > inv-run-$i.json; echo "run $i exit=$?: $(head -c 260 inv-run-$i.json)"; done
cmp inv-run-2.json inv-run-3.json && echo "replay identical"
env -u PYTHONPATH $S/venv-one/bin/primordial runtime-inspect --store inv.sqlite --run-id add-1 --json | head -c 300; echo
env -u PYTHONPATH $S/venv-one/bin/primordial inspect --store inv.sqlite --run-id add-1 --json; echo "legacy inspect exit=$?"
echo "== compiled binary (built earlier by the installed CLI into the shared target dir) runs with PATH=/nonexistent"
shasum -a 256 indexer-native; env -i PATH=/nonexistent ./indexer-native --input-file $A/fixtures/index.json --fuel 5000000 --json > native-run.json; echo "exit=$?"
$PY -c "
import json; n=json.load(open('native-run.json')); r=json.load(open('run-indexer-reference.json')); print('native value == reference value:', n['value']==r['value'], '| closure_hash equal:', n['closure_hash']==r['closure_hash'])"
echo "== prerequisites enforced: Python 3.9 refused; cargo absent refused"
/usr/bin/python3 --version; rm -rf $S/venv39 && /usr/bin/python3 -m venv $S/venv39 && $S/venv39/bin/pip install --no-index --no-deps $S/root-one/dist/primordial_language-0.1.0-py3-none-any.whl 2>&1 | grep -i "requires a different Python"
( env -i PATH=/usr/bin:/bin HOME=$HOME $S/venv-one/bin/primordial compile indexer.prm --output no-cargo-out --json | head -c 160 ); echo
echo "== README-documented build path (build_meta.build_wheel('dist')) in a copy, then install into another fresh venv"
rm -rf $S/readme-copy $S/venv-readme && cp -R $S/root-two/language $S/readme-copy && ( cd $S/readme-copy && env -u PYTHONPATH $PY -c "from setuptools import build_meta; print(build_meta.build_wheel('dist'))" 2>&1 | tail -1 )
$PY -m venv $S/venv-readme && $S/venv-readme/bin/pip install --no-index --no-deps $S/readme-copy/dist/primordial_language-*.whl 2>&1 | tail -1; ( cd /private/tmp && env -u PYTHONPATH $S/venv-readme/bin/primordial --version )
shasum -a 256 $S/readme-copy/dist/*.whl; echo "(README path sets no SOURCE_DATE_EPOCH; its wheel is not expected to equal the 'primordial package' wheel)"
echo "== wheel members: native_src / proof_resources identical to checkout; sdist excludes stores/reports/tests"
rm -rf $S/wheel-x && mkdir $S/wheel-x && unzip -q -o $S/root-one/dist/primordial_language-0.1.0-py3-none-any.whl -d $S/wheel-x
diff -r $S/wheel-x/primordial/native_src ~/Documents/primordial/language/primordial/native_src --exclude target --exclude .DS_Store && echo "native_src identical to checkout"
diff -r $S/wheel-x/primordial/proof_resources ~/Documents/primordial/language/primordial/proof_resources && echo "proof_resources identical to checkout"
unzip -l $S/root-one/dist/primordial_language-0.1.0-py3-none-any.whl | tail -1; tar -tzf $S/root-one/dist/primordial_language-0.1.0.tar.gz | wc -l
tar -tzf $S/root-one/dist/primordial_language-0.1.0.tar.gz | grep -cE "sqlite|/reports/|/validation/|/tests/|GPD|\.\." ; echo "(count of forbidden sdist members above)"
unzip -p $S/root-one/dist/primordial_language-0.1.0-py3-none-any.whl primordial_language-0.1.0.dist-info/METADATA | grep -E "^(Requires-Python|License-Expression|License-File|Name|Version)"
