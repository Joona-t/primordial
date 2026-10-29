#!/bin/zsh
# Copy probe scripts, logs and JSON (not binaries, targets, registry copies or bundles) beside the report; spell home as ~.
set -u; setopt NULL_GLOB
S=/private/tmp/compile_hardening_revalidation_r3; D=$HOME/Documents/primordial/language/validation/compile_hardening_revalidation_r3
mkdir -p $D/d11 $D/d12 $D/d13 $D/notices $D/d12-checkrun $D/space-exhausted-run $D/space-exhausted-run-2
copy() { # $1 src file, $2 dest dir
  case "$1" in *.sh|*.py|*.log|*.json|*.txt|*.err|*.out|*.prm|*.rs) sed "s#$HOME#~#g" "$1" > "$2/$(basename $1)";; esac; }
for f in $S/*.sh $S/*.py $S/*.log $S/*.json $S/*.err $S/*.txt; do [ -f "$f" ] && copy "$f" $D; done
for f in $S/d11/*.json $S/d11/*.err $S/d11/*.log; do [ -f "$f" ] && copy "$f" $D/d11; done
for f in $S/d12/*.json; do [ -f "$f" ] && copy "$f" $D/d12; done
for f in $S/d12-checkrun/*.prm; do [ -f "$f" ] && copy "$f" $D/d12-checkrun; done
for f in $S/d13/*.prm $S/d13/*.rs; do [ -f "$f" ] && copy "$f" $D/d13; done
for f in $S/notices/*.json $S/notices/*.err $S/notices/*.txt $S/notices/*.out; do [ -f "$f" ] && copy "$f" $D/notices; done
for f in $S/space-exhausted-run/*.log $S/space-exhausted-run/d11/*.json; do [ -f "$f" ] && copy "$f" $D/space-exhausted-run; done
for f in $S/space-exhausted-run-2/*.log $S/space-exhausted-run-2/d11/*.json; do [ -f "$f" ] && copy "$f" $D/space-exhausted-run-2; done
# the D12 full-probe programs and emitted IR (small text) from the mkdtemp work dir
W=$(ls -d $S/d12-*/ | grep -v checkrun | head -1); mkdir -p $D/d12/programs; for f in $W/*.prm $W/*.ir.json; do [ -f "$f" ] && copy "$f" $D/d12/programs; done
echo "copied: $(find $D -type f | wc -l | tr -d ' ') files, $(du -sh $D | cut -f1)"; grep -rl "/Users/" $D | head -3 || true; echo "home-path hits: $(grep -rl "/Users/" $D | wc -l | tr -d ' ')"
