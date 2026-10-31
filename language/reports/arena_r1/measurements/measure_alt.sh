#!/bin/zsh
# usage: measure_alt.sh <label> <bindirA> <bindirB> [n] [sessions]: alternating sessions A,B,A,B,...
LABEL=$1; A=$2; B=$3; N=${4:-15}; S=${5:-3}
OUT=/private/tmp/arena_r1/measurements/$LABEL.txt; PY=~/.local/bin/python3.11
{
echo "# $LABEL: alternating sessions A=$A B=$B, n=$N per case, $S sessions each, fresh process per run, CPU from wait4 (bench.py)"
shasum -a 256 $A/ints $A/lists $A/text $B/ints $B/lists $B/text | sed 's#/private/tmp/arena_r1/##'
for s in $(seq 1 $S); do
  for D in $A $B; do
    echo "## session $s ${D##*/}  $(date '+%Y-%m-%d %H:%M:%S')  $(uptime | sed 's/.*load averages: /load /')"
    for f in ints lists text; do $PY /private/tmp/arena_r1/bench.py $D/$f $f-n1000,$f-n10000,$f-n100000 $N | sed "s/^/${D##*/} /"; done
  done
done
echo "## end $(date '+%H:%M:%S') $(uptime | sed 's/.*load averages: /load /')"
} > $OUT 2>&1; cat $OUT
