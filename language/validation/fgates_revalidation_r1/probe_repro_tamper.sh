#!/bin/sh
# VAL-F-REPRO tamper / missing-dependency / stale-artifact / input-edit probes (re-runnable; logs everything).
set -u
S=/private/tmp/fgates_revalidation_r1; PY=~/.local/bin/python3.11
R1=$S/root-one/language; R2=$S/root-two/language
echo "== 1. flipped Cargo.lock checksum in root-one; target/release/primordial-program already exists from the good build (stale-artifact test)"
ls -la $S/root-one/target/release/primordial-program
cp $R1/primordial/native_src/Cargo.lock $S/Cargo.lock.orig
$PY - <<'PYEOF'
import re
p='/private/tmp/fgates_revalidation_r1/root-one/language/primordial/native_src/Cargo.lock'
s=open(p).read(); m=re.search(r'checksum = "([0-9a-f])', s); c=m.group(1)
open(p,'w').write(s[:m.start(1)]+('0' if c!='0' else '1')+s[m.end(1):]); print('flipped one hex digit of the first checksum')
PYEOF
rm -f $S/root-one/tampered-out
( cd $R1 && env -u PYTHONPATH PYTHONPATH=$R1 PRIMORDIAL_CARGO_TARGET_DIR=$S/root-one/target $PY -m primordial compile apps/indexer.prm --output $S/root-one/tampered-out --json ); echo "exit=$?"
ls -la $S/root-one/tampered-out 2>&1
cp $S/Cargo.lock.orig $R1/primordial/native_src/Cargo.lock
echo "== 2. empty CARGO_HOME (no registry at all)"
mkdir -p $S/empty-cargo-home; rm -f $S/root-one/nohome-out
( cd $R1 && env -u PYTHONPATH PYTHONPATH=$R1 PRIMORDIAL_CARGO_TARGET_DIR=$S/root-one/target CARGO_HOME=$S/empty-cargo-home $PY -m primordial compile apps/indexer.prm --output $S/root-one/nohome-out --json ); echo "exit=$?"
ls -la $S/root-one/nohome-out 2>&1
echo "== 3. CARGO_HOME copy with one pinned crate (ahash 0.8.12) removed from src and cache"
ls -d $S/cargo-home-two/registry/src/*/ahash-0.8.12 $S/cargo-home-two/registry/cache/*/ahash-0.8.12.crate 2>&1 | head -2
rm -f $S/root-two/missing-crate-out
( cd $S && env -u PYTHONPATH PYTHONPATH=$R2 PRIMORDIAL_CARGO_TARGET_DIR=$S/root-two/target CARGO_HOME=$S/cargo-home-two $PY -m primordial compile $R2/apps/indexer.prm --output $S/root-two/missing-crate-out --json ); echo "exit=$?"
ls -la $S/root-two/missing-crate-out 2>&1
echo "== 4. existing output path"
( cd $R1 && env -u PYTHONPATH PYTHONPATH=$R1 PRIMORDIAL_CARGO_TARGET_DIR=$S/root-one/target $PY -m primordial compile apps/indexer.prm --output $S/root-one/indexer-native --json ); echo "exit=$?"
shasum -a 256 $S/root-one/indexer-native
echo "== 5. no cargo on PATH (installed CLI)"
( cd $S/work && rm -f no-cargo-out && env -i PATH=/usr/bin:/bin HOME=$HOME $S/venv-one/bin/primordial compile indexer.prm --output no-cargo-out --json ); echo "exit=$?"; ls $S/work/no-cargo-out 2>&1
echo "== 6. edited NOTICE in root-two -> different wheel; package-compare names NOTICE"
cp $R2/NOTICE $S/NOTICE.orig; printf '\n# validator edit\n' >> $R2/NOTICE; rm -rf $S/root-two/dist-edited
( cd $S/root-two && env -u PYTHONPATH PYTHONPATH=$R2 $PY -m primordial package --source language --output dist-edited --json ); echo "exit=$?"
env -u PYTHONPATH PYTHONPATH=$R2 $PY -m primordial package-compare $S/root-one/dist/build-receipt.json $S/root-two/dist-edited/build-receipt.json --json
cp $S/NOTICE.orig $R2/NOTICE
echo "== 7. different --epoch -> different artifacts; compare reports environment difference"
rm -rf $S/root-two/dist-epoch
( cd $S/root-two && env -u PYTHONPATH PYTHONPATH=$R2 $PY -m primordial package --source language --output dist-epoch --epoch 1700000000 --json ); echo "exit=$?"
env -u PYTHONPATH PYTHONPATH=$R2 $PY -m primordial package-compare $S/root-one/dist/build-receipt.json $S/root-two/dist-epoch/build-receipt.json --json
echo "== 8. package output already exists / source missing LICENSE"
( cd $S/root-two && env -u PYTHONPATH PYTHONPATH=$R2 $PY -m primordial package --source language --output dist --json ); echo "exit=$?"
rm -rf $S/badsrc $S/badsrc-out && cp -R $R2 $S/badsrc && rm $S/badsrc/LICENSE && env -u PYTHONPATH PYTHONPATH=$R2 $PY -m primordial package --source $S/badsrc --output $S/badsrc-out --json; echo "exit=$?"; ls $S/badsrc-out 2>&1
echo "== 9. D2 revalidation: symlink to a file and to a directory inside the source tree (claimed: E_PACKAGE_INPUT before any copy)"
mkdir -p $S/outside/sub && printf 'outside secret\n' > $S/outside/secret.txt && printf 'module lib.math; fn one() -> I64 { return 1; }\n' > $S/outside/sub/math.prm
rm -rf $S/linksrc $S/linksrc-out && cp -R $R2 $S/linksrc && ln -s $S/outside/secret.txt $S/linksrc/primordial/evil.py && ln -s $S/outside $S/linksrc/apps/vendored
ls -la $S/linksrc/primordial/evil.py $S/linksrc/apps/vendored
env -u PYTHONPATH PYTHONPATH=$R2 $PY -m primordial package --source $S/linksrc --output $S/linksrc-out --json; echo "exit=$?"; ls -d $S/linksrc-out 2>&1
rm $S/linksrc/primordial/evil.py
env -u PYTHONPATH PYTHONPATH=$R2 $PY -m primordial package --source $S/linksrc --output $S/linksrc-out --json; echo "exit=$? (directory link alone)"; ls -d $S/linksrc-out 2>&1
rm $S/linksrc/apps/vendored
echo "== 10. D2 adversarial variants"
t() { label=$1; shift; echo "-- $label"; rm -rf $S/linksrc-out; env -u PYTHONPATH PYTHONPATH=$R2 timeout 120 $PY -m primordial package --source $S/linksrc --output $S/linksrc-out --json | head -c 400; echo " exit=$?"; ls -d $S/linksrc-out 2>&1 | sed 's#^#   out: #'; }
ln -s $S/nowhere.prm $S/linksrc/examples/dangling.prm; t "10a dangling link examples/dangling.prm"; rm $S/linksrc/examples/dangling.prm
mv $S/linksrc/NOTICE $S/outside/NOTICE && ln -s $S/outside/NOTICE $S/linksrc/NOTICE; t "10b top-level NOTICE is a link"; rm $S/linksrc/NOTICE && mv $S/outside/NOTICE $S/linksrc/NOTICE
mkdir -p $S/linksrc/examples/deep/er && ln -s ../../../primordial/__main__.py $S/linksrc/examples/deep/er/rel.py; t "10c relative link three levels deep (points inside tree)"; rm -r $S/linksrc/examples/deep
ln -s $S/outside $S/linksrc/primordial/native_src/target; t "10d link under IGNORED name primordial/native_src/target (claimed: not an input, build proceeds)"; rm $S/linksrc/primordial/native_src/target
ln -s $S/outside/secret.txt $S/linksrc/primordial/notes.sqlite; t "10e link under IGNORED pattern *.sqlite"; rm $S/linksrc/primordial/notes.sqlite
ln -s $S/outside/secret.txt "$S/linksrc/primordial/.DS_Store"; t "10f link named .DS_Store (ignored)"; rm "$S/linksrc/primordial/.DS_Store"
mkdir $S/linksrc/primordial/__pycache__ && ln -s $S/outside/secret.txt $S/linksrc/primordial/__pycache__/x.py; t "10g link inside ignored dir __pycache__"; rm -r $S/linksrc/primordial/__pycache__
ln -s $S/outside $S/linksrc/primordial/out; t "10h directory link named 'out' (ignored name)"; rm $S/linksrc/primordial/out
ln -s . $S/linksrc/apps/self; t "10i directory link to '.' (would loop if followed)"; rm $S/linksrc/apps/self
ln -s $S/outside/secret.txt $S/linksrc/README.md.bak 2>/dev/null; t "10j link at top level under a name that is not staged (README.md.bak)"; rm $S/linksrc/README.md.bak
mkfifo $S/linksrc/primordial/fifo.py; t "10k FIFO at primordial/fifo.py (timeout 120 s; a hang here is a finding)"; rm $S/linksrc/primordial/fifo.py
ln $S/linksrc/primordial/__main__.py $S/linksrc/primordial/hard.py; t "10l hard link inside the tree (not a symlink; expected to build)"; rm $S/linksrc/primordial/hard.py
echo "== 11. clean copy of the same tree builds and matches root-one wheel"
rm -rf $S/linksrc-out; env -u PYTHONPATH PYTHONPATH=$R2 $PY -m primordial package --source $S/linksrc --output $S/linksrc-out --json | head -c 300; echo; shasum -a 256 $S/linksrc-out/*.whl $S/root-one/dist/*.whl
