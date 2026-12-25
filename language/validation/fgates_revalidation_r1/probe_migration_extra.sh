#!/bin/sh
# VAL-F-MIGRATION follow-ups: --backup aimed at the store itself (same path / hard link / symlink), and the
# differing pre-existing backup case on a fresh copy (the probe_migration.py ordering had already migrated its copy).
set -u
S=/private/tmp/fgates_revalidation_r1/migration; PY=~/.local/bin/python3.11; L=~/Documents/primordial/language
run() { env -u PYTHONPATH PYTHONPATH=$L $PY -m primordial "$@" --json; }
cd $S || exit 1
echo "== A. D1: --backup equal to the store path (claimed now: E_MIGRATION_BACKUP, bytes unchanged, no backup)"
cp seed-store.sqlite self.sqlite; shasum -a 256 self.sqlite > self.sha
run migrate --store self.sqlite --to meta-1 --backup self.sqlite | head -c 400; echo; echo "exit=$?"
shasum -a 256 -c self.sha; ls self.sqlite*; sqlite3 self.sqlite ".tables"
echo "== A2. D1 spellings: relative, ./, dir/../, through a symlinked directory, absolute with trailing components"
mkdir -p sub; cp seed-store.sqlite sub/s.sqlite; shasum -a 256 sub/s.sqlite > sub.sha; ln -sfn sub sublink
for b in sub/s.sqlite ./sub/s.sqlite sub/../sub/s.sqlite sublink/s.sqlite "$PWD/sub/s.sqlite" "$PWD/sub/./s.sqlite" "$PWD/sublink/../sub/s.sqlite"; do
  printf '%-40s -> ' "$b"; run migrate --store sub/s.sqlite --to meta-1 --backup "$b" | $PY -c "import json,sys; d=json.load(sys.stdin); print(d.get('status'), d.get('diagnostic',{}).get('code'))"
done
( cd sub && printf '%-40s -> ' "(cwd=sub) s.sqlite" && env -u PYTHONPATH PYTHONPATH=$L $PY -m primordial migrate --store s.sqlite --to meta-1 --backup s.sqlite --json | $PY -c "import json,sys; d=json.load(sys.stdin); print(d.get('status'), d.get('diagnostic',{}).get('code'))" )
shasum -a 256 -c sub.sha; ls sub/; sqlite3 sub/s.sqlite ".tables"
echo "== B. D1: --backup is a hard link to the store"
cp seed-store.sqlite hl2.sqlite; ln hl2.sqlite hl2-backup.bak; ls -li hl2.sqlite hl2-backup.bak | awk '{print $1, $NF}'; shasum -a 256 hl2.sqlite > hl2.sha
run migrate --store hl2.sqlite --to meta-1 --backup hl2-backup.bak | head -c 300; echo; echo "exit=$?"; shasum -a 256 -c hl2.sha; sqlite3 hl2-backup.bak ".tables"; ls hl2*
echo "== B2. D1: hard link in another directory, store given through a symlinked dir"
mkdir -p hl3dir other; cp seed-store.sqlite hl3dir/s.sqlite; ln hl3dir/s.sqlite other/copy.bak; ln -sfn hl3dir hl3link; shasum -a 256 hl3dir/s.sqlite > hl3.sha
run migrate --store hl3link/s.sqlite --to meta-1 --backup other/copy.bak | head -c 300; echo; echo "exit=$?"; shasum -a 256 -c hl3.sha; ls hl3dir other
echo "== B3. D1: a real separate backup still works (created), and a hard link to the backup afterwards is 'reused'"
cp seed-store.sqlite real.sqlite; run migrate --store real.sqlite --to meta-1 --backup real-separate.bak | head -c 200; echo; sqlite3 real-separate.bak ".tables"; sqlite3 real.sqlite ".tables"
echo "== B4. --backup pointing at the store's -journal / -wal names and at a directory"
cp seed-store.sqlite j.sqlite; shasum -a 256 j.sqlite > j.sha
run migrate --store j.sqlite --to meta-1 --backup j.sqlite-journal | head -c 200; echo; shasum -a 256 -c j.sha; ls j.sqlite*; rm -f j.sqlite-journal
run migrate --store j.sqlite --to meta-1 --backup sub | head -c 250; echo; shasum -a 256 -c j.sha
run migrate --store j.sqlite --to meta-1 --backup /dev/null | head -c 250; echo; shasum -a 256 -c j.sha; sqlite3 j.sqlite ".tables"
echo "== B5. two stores that are copies: --backup naming the OTHER store (equal logical hash) is a legitimate reuse per the repair's boundary note"
cp seed-store.sqlite twin-a.sqlite; cp seed-store.sqlite twin-b.sqlite; run migrate --store twin-a.sqlite --to meta-1 --backup twin-b.sqlite | head -c 200; echo; sqlite3 twin-b.sqlite ".tables"; echo "(twin-b tables above: unchanged legacy set means it was only read)"
echo "== C. --backup is a symlink to the store"
cp seed-store.sqlite sl2.sqlite; ln -s sl2.sqlite sl2-backup.bak; run migrate --store sl2.sqlite --to meta-1 --backup sl2-backup.bak; echo "exit=$?"; sqlite3 sl2.sqlite ".tables"
echo "== D. pre-existing differing backup at the default path, fresh copy"
cp seed-store.sqlite pre2.sqlite; cp seed-store.sqlite pre2.sqlite.pre-meta-1.bak; sqlite3 pre2.sqlite.pre-meta-1.bak "UPDATE runs SET adapter='x'"; shasum -a 256 pre2.sqlite > pre2.sha
run migrate --store pre2.sqlite --to meta-1; echo "exit=$?"; shasum -a 256 -c pre2.sha; sqlite3 pre2.sqlite ".tables"
echo "== E. new run add-9 on the migrated general store: native binary first, reference second, results compared"
A=$L/apps; B=$S/inventory-native; G=$S/inventory.sqlite
env -i PATH=/nonexistent $B --input-file $A/fixtures/inventory-add.json --store $G --run-id add-9 --capabilities $A/fixtures/capabilities.json --json > add9-native.json; echo "native exit=$?"
run run $A/inventory.prm --input-file $A/fixtures/inventory-add.json --store $G --run-id add-9 --capabilities $A/fixtures/capabilities.json > add9-ref.json; echo "ref exit=$?"
$PY -c "
import json; n=json.load(open('add9-native.json')); r=json.load(open('add9-ref.json')); print('native', n.get('status'), json.dumps(n.get('result'))); print('ref   ', r.get('status'), json.dumps(r.get('result'))); print('results equal:', n.get('result')==r.get('result'))"
echo "== F. committed fixture sha vs its receipt claim vs my own seed-built store"
shasum -a 256 $L/tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite seed-store.sqlite; grep '"sha256"' $L/tests/fixtures/stores/seed-5e709ec-remembrance-paused.receipt.json
