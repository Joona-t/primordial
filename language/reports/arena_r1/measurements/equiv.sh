#!/bin/zsh
# Byte equivalence of base vs new2 binaries on every protocol case: JSON mode and text mode (stdout, stderr, exit code),
# durable store dumps (all tables, ordered), fuel-exhaustion and split-limit diagnostics.
A=/private/tmp/arena_r1/base; B=/private/tmp/arena_r1/new2; IN=/private/tmp/arena_r1/inputs; L=/private/tmp/arena_r1/locks
CAPS=/private/tmp/arena_r1/tree/language/benchmarks/workloads/capabilities.json; FUEL=1000000000000
W=/private/tmp/arena_r1/equiv; rm -rf $W; mkdir -p $W; pass=0; fail=0
cmpcase() { # name, then two commands as strings
  local name=$1 ca=$2 cb=$3
  eval "$ca" > $W/$name.a.out 2> $W/$name.a.err; echo "rc=$?" >> $W/$name.a.err
  eval "$cb" > $W/$name.b.out 2> $W/$name.b.err; echo "rc=$?" >> $W/$name.b.err
  if cmp -s $W/$name.a.out $W/$name.b.out && cmp -s $W/$name.a.err $W/$name.b.err; then pass=$((pass+1)); echo "same  $name  $(tail -1 $W/$name.a.err) $(head -c 90 $W/$name.a.err | tr '\n' ' ')"; else fail=$((fail+1)); echo "DIFF  $name"; fi
}
dump() { sqlite3 $1 "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name" | while read t; do echo "== $t"; sqlite3 $1 "SELECT * FROM \"$t\" ORDER BY 1,2"; done; }
for f in $IN/*.json; do
  c=$(basename $f .json); case $c in *.golden) continue;; esac; fam=${c%%-*}
  [ "$c" = "lists-n1000000" ] && continue
  if [ $fam = durable ]; then
    size=$(echo $c | sed -n 's/.*-n\([0-9]*\)$/\1/p'); size=${size:-0}
    rm -f $W/$c.a.sqlite $W/$c.b.sqlite
    cmpcase $c-json "$A/durable --json --input-file $f --fuel $FUEL --lock $L/durable.lock --store $W/$c.a.sqlite --run-id bench --capabilities $CAPS --max-calls $((size+1))" \
                    "$B/durable --json --input-file $f --fuel $FUEL --lock $L/durable.lock --store $W/$c.b.sqlite --run-id bench --capabilities $CAPS --max-calls $((size+1))"
    dump $W/$c.a.sqlite > $W/$c.a.dump; dump $W/$c.b.sqlite > $W/$c.b.dump
    if cmp -s $W/$c.a.dump $W/$c.b.dump; then pass=$((pass+1)); echo "same  $c-store  $(grep -c . $W/$c.a.dump) dump lines, tables: $(grep '^== ' $W/$c.a.dump | tr -d '=' | tr '\n' ' ')"; else fail=$((fail+1)); echo "DIFF  $c-store"; fi
  else
    cmpcase $c-json "$A/$fam --json --input-file $f --fuel $FUEL --lock $L/$fam.lock" "$B/$fam --json --input-file $f --fuel $FUEL --lock $L/$fam.lock"
    cmpcase $c-text "$A/$fam --input-file $f --fuel $FUEL --lock $L/$fam.lock" "$B/$fam --input-file $f --fuel $FUEL --lock $L/$fam.lock"
  fi
done
cmpcase fuel-text-n1000-20000 "$A/text --json --input-file $IN/text-n1000.json --fuel 20000 --lock $L/text.lock" "$B/text --json --input-file $IN/text-n1000.json --fuel 20000 --lock $L/text.lock"
cmpcase fuel-lists-n10000-5000 "$A/lists --json --input-file $IN/lists-n10000.json --fuel 5000 --lock $L/lists.lock" "$B/lists --json --input-file $IN/lists-n10000.json --fuel 5000 --lock $L/lists.lock"
cmpcase fuel-ints-n1000-1 "$A/ints --input-file $IN/ints-n1000.json --fuel 1 --lock $L/ints.lock" "$B/ints --input-file $IN/ints-n1000.json --fuel 1 --lock $L/ints.lock"
cmpcase splitlimit-text "$A/text --json --input-file $IN/text-splitlimit.json --fuel $FUEL --lock $L/text.lock" "$B/text --json --input-file $IN/text-splitlimit.json --fuel $FUEL --lock $L/text.lock"
echo "RESULT pass=$pass fail=$fail"
