#!/bin/zsh
# usage: measure.sh <bindir> <label> [n] [sessions]
BIN=$1; LABEL=$2; N=${3:-15}; S=${4:-3}
OUT=/private/tmp/arena_r1/measurements/$LABEL.txt
mkdir -p /private/tmp/arena_r1/measurements
PY=~/.local/bin/python3.11
{
echo "# $LABEL: binaries $BIN, n=$N per case, $S sessions, fresh process per run, CPU from wait4 (bench.py adapted from native_perf_r1_iter1)"
shasum -a 256 $BIN/ints $BIN/lists $BIN/text | sed 's#/private/tmp/arena_r1/##'
for s in $(seq 1 $S); do
  echo "## session $s  $(date '+%Y-%m-%d %H:%M:%S')  $(uptime | sed 's/.*load averages: /load /')"
  for f in ints lists text; do
    $PY /private/tmp/arena_r1/bench.py $BIN/$f $f-n1000,$f-n10000,$f-n100000 $N
  done
done
echo "## end $(date '+%H:%M:%S') $(uptime | sed 's/.*load averages: /load /')"
} > $OUT 2>&1
cat $OUT
