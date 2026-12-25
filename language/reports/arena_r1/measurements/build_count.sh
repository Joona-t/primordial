#!/bin/zsh
# usage: build_count.sh <srcdir with text.rs lists.rs> <label>   -> /private/tmp/arena_r1/count/<label>-{text,lists}
set -e
SRC=$1; LABEL=$2; cd /private/tmp/arena_r1; mkdir -p count
for f in text lists; do
  d=count/src-$LABEL-$f; mkdir -p $d/src
  { sed -n 1,2p $SRC/$f.rs; cat alloc_count.rs; sed -n '3,$p' $SRC/$f.rs | sed 's/^fn main(){/fn main(){alloc_count::install();/'; } > $d/src/main.rs
  printf '[package]\nname="count-%s-%s"\nversion="0.0.0"\nedition="2021"\n[workspace]\n[dependencies]\nprimordial-native={path="/private/tmp/arena_r1/tree/language/primordial/native_src"}\n[profile.release]\nopt-level=3\ndebug=0\nincremental=false\n' $LABEL $f > $d/Cargo.toml
  cp tree/language/primordial/native_src/Cargo.lock $d/Cargo.lock
  (cd $d && cargo generate-lockfile --offline -q && cargo build --release --offline --locked --target-dir /private/tmp/arena_r1/prof-target 2>&1 | grep -E 'Finished|error' )
  cp prof-target/release/count-$LABEL-$f count/$LABEL-$f
done
