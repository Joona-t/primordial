#!/bin/sh
# VAL-F-MIGRATION follow-ups: --backup aimed at the store itself (same path / hard link / symlink), and the
# differing pre-existing backup case on a fresh copy (the probe_migration.py ordering had already migrated its copy).
set -u
S=/private/tmp/fgates_scrutiny_r1/migration; PY=~/.local/bin/python3.11; L=~/Documents/primordial/language
run() { env -u PYTHONPATH PYTHONPATH=$L $PY -m primordial "$@" --json; }
cd $S || exit 1
echo "== A. --backup equal to the store path"
cp seed-store.sqlite self.sqlite; shasum -a 256 self.sqlite
run migrate --store self.sqlite --to meta-1 --backup self.sqlite | head -c 600; echo; echo "exit=$?"
ls self.sqlite*; run store-info --store self.sqlite | $PY -c "import json,sys; d=json.load(sys.stdin); print('tables:', d['tables']); print('receipt backup field:', d['migrations'][0]['backup'], '| backup_sha256:', d['migrations'][0]['backup_sha256'])"
echo "== B. --backup is a hard link to the store"
cp seed-store.sqlite hl2.sqlite; ln hl2.sqlite hl2-backup.bak; ls -li hl2.sqlite hl2-backup.bak
run migrate --store hl2.sqlite --to meta-1 --backup hl2-backup.bak | head -c 300; echo; echo "exit=$?"; ls -li hl2.sqlite hl2-backup.bak; sqlite3 hl2-backup.bak ".tables"
echo "== C. --backup is a symlink to the store"
cp seed-store.sqlite sl2.sqlite; ln -s sl2.sqlite sl2-backup.bak; run migrate --store sl2.sqlite --to meta-1 --backup sl2-backup.bak; echo "exit=$?"; sqlite3 sl2.sqlite ".tables"
echo "== D. pre-existing differing backup at the default path, fresh copy"
cp seed-store.sqlite pre2.sqlite; cp seed-store.sqlite pre2.sqlite.pre-meta-1.bak; sqlite3 pre2.sqlite.pre-meta-1.bak "UPDATE runs SET adapter='x'"; shasum -a 256 pre2.sqlite > pre2.sha
run migrate --store pre2.sqlite --to meta-1; echo "exit=$?"; shasum -a 256 -c pre2.sha; sqlite3 pre2.sqlite ".tables"
echo "== E. new run add-3 on the migrated general store: native binary first, reference second, results compared"
A=$L/apps; B=$S/inventory-native; G=$S/inventory.sqlite
env -i PATH=/nonexistent $B --input-file $A/fixtures/inventory-add.json --store $G --run-id add-4 --capabilities $A/fixtures/capabilities.json --json > add4-native.json; echo "native exit=$?"
run run $A/inventory.prm --input-file $A/fixtures/inventory-add.json --store $G --run-id add-4 --capabilities $A/fixtures/capabilities.json > add4-ref.json; echo "ref exit=$?"
$PY -c "
import json; n=json.load(open('add4-native.json')); r=json.load(open('add4-ref.json')); print('native', n.get('status'), json.dumps(n.get('result'))); print('ref   ', r.get('status'), json.dumps(r.get('result'))); print('results equal:', n.get('result')==r.get('result'))"
echo "== F. committed fixture sha vs its receipt claim vs my own seed-built store"
shasum -a 256 $L/tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite seed-store.sqlite; grep '"sha256"' $L/tests/fixtures/stores/seed-5e709ec-remembrance-paused.receipt.json
