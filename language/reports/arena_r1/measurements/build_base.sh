#!/bin/zsh
set -u
cd /private/tmp/arena_r1/tree/language
export PYTHONPATH=/private/tmp/arena_r1/tree/language
export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/arena_r1/target
PY=~/.local/bin/python3.11
OUT=${1:-/private/tmp/arena_r1/base}
for f in ints lists text durable; do
  if [ ! -f /private/tmp/arena_r1/locks/$f.lock ]; then
    $PY -m primordial lock benchmarks/workloads/$f.prm --json --output /private/tmp/arena_r1/locks/$f.lock
  fi
  echo "== compile $f -> $OUT/$f ($(date +%H:%M:%S))"
  $PY -m primordial compile benchmarks/workloads/$f.prm --json --output $OUT/$f --emit-rust $OUT/$f.rs --no-notices
  echo "rc=$? ($(date +%H:%M:%S))"
done
shasum -a 256 $OUT/ints $OUT/lists $OUT/text $OUT/durable
