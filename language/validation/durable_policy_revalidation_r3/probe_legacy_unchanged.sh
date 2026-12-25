#!/bin/zsh
# A never-migrated store must behave exactly as before: compare the working tree (HEAD 510e7db) against a `git archive 510e7db^` export
# Round-3 copy (validation/durable_policy_revalidation_r3): the "head" side is now `git archive 510e7db^` (the parent of HEAD 510e7db,
# i.e. the pre-round-2 tree), the "wt" side is the working tree at HEAD 510e7db; the receipt claims the fixtures and their behaviour are unchanged.
# of language/ on copies of the committed fixture and of a store rebuilt from Codex's SQL dump.
set -u
REPO=~/Documents/primordial; L=/private/tmp/durable_policy_revalidation_r3/legacy_unchanged; PY=~/.local/bin/python3.11
rm -rf $L; mkdir -p $L/head $L/wt $L/wt2 $L/head2
cd $REPO && git archive 510e7db^ language | tar -x -C $L/head
FIX=$REPO/language/tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite
PRM=$REPO/language/examples/remembrance.prm
GR=store.read,store.write,model.call,outbox.write
echo "fixture sha: $(shasum -a 256 $FIX | cut -c1-64)"
for side in head wt; do
  if [ $side = head ]; then PP=$L/head/language; else PP=$REPO/language; fi
  cp $FIX $L/$side/store.sqlite
  echo "== [$side] store-info (read-only) before"; PYTHONPATH=$PP $PY -m primordial store-info --store $L/$side/store.sqlite --json | $PY -c 'import json,sys; d=json.load(sys.stdin); print({k:d[k] for k in ("status","format","semantics","user_version","logical_sha256","file_sha256")})' 2>&1 || echo "(store-info not in $side)"
  echo "   sha after store-info: $(shasum -a 256 $L/$side/store.sqlite | cut -c1-64)"
  echo "== [$side] resume 1"; PYTHONPATH=$PP $PY -m primordial run $PRM --store $L/$side/store.sqlite --run-id remembrance --allow $GR --json
  echo "== [$side] resume 2"; PYTHONPATH=$PP $PY -m primordial run $PRM --store $L/$side/store.sqlite --run-id remembrance --allow $GR --json
  echo "== [$side] replay 3"; PYTHONPATH=$PP $PY -m primordial run $PRM --store $L/$side/store.sqlite --run-id remembrance --allow $GR --json
  echo "== [$side] inspect"; PYTHONPATH=$PP $PY -m primordial inspect --store $L/$side/store.sqlite --run-id remembrance --json > $L/$side/inspect.json; shasum -a 256 $L/$side/inspect.json | cut -c1-64
  echo "== [$side] sql dump"; sqlite3 $L/$side/store.sqlite .dump > $L/$side/dump.sql; shasum -a 256 $L/$side/dump.sql | cut -c1-64
  echo "== [$side] file sha after: $(shasum -a 256 $L/$side/store.sqlite | cut -c1-64)"
done
echo "== diff inspect head vs wt"; diff $L/head/inspect.json $L/wt/inspect.json && echo IDENTICAL_INSPECT
echo "== diff dump head vs wt"; diff $L/head/dump.sql $L/wt/dump.sql && echo IDENTICAL_DUMP
cmp $L/head/store.sqlite $L/wt/store.sqlite && echo IDENTICAL_FILE_BYTES
# Codex SQL dump -> store, run id 'legacy' on both sides
for side in head2 wt2; do
  if [ $side = head2 ]; then PP=$L/head/language; else PP=$REPO/language; fi
  sqlite3 $L/$side/codex.sqlite < $REPO/language/tests/fixtures/legacy-5e709ec.sql
  echo "== [$side] codex store sha: $(shasum -a 256 $L/$side/codex.sqlite | cut -c1-64)"
  echo "== [$side] inspect legacy before"; PYTHONPATH=$PP $PY -m primordial inspect --store $L/$side/codex.sqlite --run-id legacy --json
  echo "== [$side] resume legacy with fixture program"; PYTHONPATH=$PP $PY -m primordial run $REPO/language/tests/fixtures/legacy-5e709ec.prm --store $L/$side/codex.sqlite --run-id legacy --allow $GR --json
  echo "== [$side] new id on never-migrated store"; PYTHONPATH=$PP $PY -m primordial run $REPO/language/tests/fixtures/legacy-5e709ec.prm --store $L/$side/codex.sqlite --run-id second --allow $GR --json
  sqlite3 $L/$side/codex.sqlite .dump > $L/$side/dump.sql; echo "   dump sha $(shasum -a 256 $L/$side/dump.sql | cut -c1-64)"
done
echo "== diff codex dumps head vs wt"; diff $L/head2/dump.sql $L/wt2/dump.sql && echo IDENTICAL_CODEX_DUMP
echo "== store-info on the committed fixture itself (read-only; sha must not move)"
PYTHONPATH=$REPO/language $PY -m primordial store-info --store $FIX --json | head -c 400; echo
shasum -a 256 $FIX | cut -c1-64
ls $FIX* 
