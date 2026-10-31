#!/bin/zsh
# usage: run_count.sh <label>
LABEL=$1; cd /private/tmp/arena_r1
echo "# allocation counts ($LABEL): Rust global-allocator calls for the whole process (counting wrapper over System, scratch build only)"
for c in text-n1000 text-n10000 text-n100000 lists-n1000 lists-n10000 lists-n100000 lists-n1000000; do
  f=${c%%-*}
  r=$(./count/$LABEL-$f --json --input-file inputs/$c.json --fuel 1000000000000 --lock locks/$f.lock --timing 2>/private/tmp/arena_r1/logs/count.err >/dev/null; grep alloc_count /private/tmp/arena_r1/logs/count.err)
  echo "$c $r"
done
