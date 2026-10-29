#!/bin/zsh
# Baseline reproduction of the four items BEFORE any product change (durable_policy_r1).
set -u
REPO=~/Documents/primordial
PY=~/.local/bin/python3.11
export PYTHONPATH=$REPO/language
export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
W=/private/tmp/durable_policy_r1/baseline/work
rm -rf $W; mkdir -p $W; cd $W
echo "== git head: $(git -C $REPO rev-parse --short HEAD)"
cat > main.prm <<'P'
module main; import util; task main(x: I64) -> Artifact<Text> effects [store.write] { return remember(util::label(x)); }
P
cat > util.prm <<'P'
module util; fn label(x: I64) -> Text { return "v"; }
P
echo "== (2) new identity without --lock is accepted today"
$PY -m primordial run main.prm --inputs '{"x":1}' --store nolock.sqlite --run-id r1 --allow store.write --json; echo "rc=$?"; ls -la nolock.sqlite
echo "== (3) O1 reference: --fuel 0 opens the store and leaves a g_runs row"
$PY -m primordial run main.prm --inputs '{"x":1}' --store o1.sqlite --run-id r1 --allow store.write --fuel 0 --json; echo "rc=$?"; ls -la o1.sqlite 2>&1; sqlite3 o1.sqlite 'select count(*) from g_runs;' 2>&1
echo "== (3) O1 reference: --depth-limit 257"
$PY -m primordial run main.prm --inputs '{"x":1}' --store o1b.sqlite --run-id r1 --allow store.write --depth-limit 257 --json; echo "rc=$?"; ls -la o1b.sqlite 2>&1
echo "== (3) O1 reference: bad run id"
$PY -m primordial run main.prm --inputs '{"x":1}' --store o1c.sqlite --run-id '-bad' --allow store.write --json; echo "rc=$?"; ls -la o1c.sqlite 2>&1
echo "== (1) semantics not enforced by the general engine today"
$PY -m primordial migrate --store nolock.sqlite --to meta-1 --json | head -c 300; echo
sqlite3 nolock.sqlite "update store_meta set value='alien-semantics-9' where key='semantics';"
shasum -a 256 nolock.sqlite
$PY -m primordial run main.prm --inputs '{"x":1}' --store nolock.sqlite --run-id r1 --allow store.write --json; echo "rc=$?"
$PY -m primordial run main.prm --inputs '{"x":1}' --store nolock.sqlite --run-id r2 --allow store.write --json; echo "rc=$? (new identity minted into alien-declared store)"
shasum -a 256 nolock.sqlite
echo "== (1) legacy engine"
cp $REPO/language/tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite legacy.sqlite
$PY -m primordial migrate --store legacy.sqlite --to meta-1 --json | head -c 200; echo
sqlite3 legacy.sqlite "update store_meta set value='alien-semantics-9' where key='semantics';"
shasum -a 256 legacy.sqlite
$PY -m primordial run $REPO/language/examples/remembrance.prm --store legacy.sqlite --run-id remembrance --allow store.read,store.write,model.call,outbox.write --json; echo "rc=$?"
shasum -a 256 legacy.sqlite
echo "== (4) D5: migrate --backup <store>-journal accepted, backup gone after commit"
cp $REPO/language/tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite d5.sqlite
$PY -m primordial migrate --store d5.sqlite --to meta-1 --backup d5.sqlite-journal --json; echo "rc=$?"; ls -la d5.sqlite* 2>&1
echo "== native baseline: compile workflow fixture (no --lock) and run against the alien-declared general store"
$PY -m primordial compile $REPO/language/tests/native_durable/fixtures/workflow.prm --root $REPO/language/tests/native_durable/fixtures --output workflow-native --json | head -c 400; echo
echo '{"grants":{"store.read":["*"],"store.write":["*"],"model.call":["*"],"outbox.write":["*"]}}' > caps.json
./workflow-native --store nolock.sqlite --run-id native-1 --capabilities caps.json --inputs '{"text":"abc"}' --json; echo "rc=$? (native minted into alien-declared store)"
shasum -a 256 nolock.sqlite
echo "== native O1: --fuel 0 on a fresh store"
./workflow-native --store native-o1.sqlite --run-id n1 --capabilities caps.json --inputs '{"text":"abc"}' --fuel 0 --json; echo "rc=$?"; ls -la native-o1.sqlite 2>&1; sqlite3 native-o1.sqlite 'select count(*) from g_runs;' 2>&1
