#!/bin/zsh
# Probe both engines on the four defect shapes. Usage: probe.sh <label>
set -u
P=/private/tmp/boundary_r1_repair_1/probe
LANG_DIR=~/Documents/primordial/language
PY311=~/.local/bin/python3.11
PY315=~/Documents/primordial/.venv/bin/python
LOG=/private/tmp/boundary_r1_repair_1/probe-$1.log
: > $LOG
run() { # name, cmd...
  local name=$1; shift
  local out; out=$("$@" 2>/tmp/boundary_r1_repair_1_stderr); local code=$?
  local err; err=$(cat /tmp/boundary_r1_repair_1_stderr)
  printf '%s | exit %s | %s | stderr=%q\n' "$name" "$code" "$(echo "$out" | tail -1 | cut -c1-200)" "$err" | tee -a $LOG
}
for f in exact16 over16 invalid-utf8; do
  run "native   $f" $P/native --json --input-file $P/$f.json
  (cd $LANG_DIR && run "ref3.11  $f" $PY311 -m primordial run $P/main.prm --json --input-file $P/$f.json)
  (cd $LANG_DIR && run "ref3.15  $f" $PY315 -m primordial run $P/main.prm --json --input-file $P/$f.json)
done
for c in caps-exact caps-over; do
  rm -f $P/store-*.sqlite
  run "native   $c" $P/native --json --input-file $P/small.json --store $P/store-n.sqlite --run-id r --capabilities $P/$c.json
  ls $P/store-n.sqlite 2>/dev/null | sed "s|^|  store: |" | tee -a $LOG
  (cd $LANG_DIR && run "ref3.11  $c" $PY311 -m primordial run $P/main.prm --json --input-file $P/small.json --store $P/store-a.sqlite --run-id r --capabilities $P/$c.json --lock $P/main-311.lock)
  ls $P/store-a.sqlite 2>/dev/null | sed "s|^|  store: |" | tee -a $LOG
  (cd $LANG_DIR && run "ref3.15  $c" $PY315 -m primordial run $P/main.prm --json --input-file $P/small.json --store $P/store-b.sqlite --run-id r --capabilities $P/$c.json --lock $P/main-315.lock)
  ls $P/store-b.sqlite 2>/dev/null | sed "s|^|  store: |" | tee -a $LOG
done
rm -f $P/store-*.sqlite
