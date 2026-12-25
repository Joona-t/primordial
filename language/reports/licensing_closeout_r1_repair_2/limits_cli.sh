#!/bin/sh
# Repair-2 probe: tampered copy of language/primordial, `python -m primordial notices` through the CLI.
# Usage: limits_cli.sh <phase>   (phase = before | after); writes <phase>-<py>-<case>.{stdout,stderr} here.
set -u
PHASE="$1"; S=/private/tmp/licensing_closeout_r1_repair_2; W="$S/work-$PHASE"; rm -rf "$W"; mkdir -p "$W/pkg"
export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
cp -R ~/Documents/primordial/language/primordial "$W/pkg/primordial"; find "$W/pkg" -name __pycache__ -prune -exec rm -rf {} +
STD="$W/pkg/primordial/notice_resources/rust-std-1.99.1/SOURCE.json"; CR="$W/pkg/primordial/notice_resources/system-configuration-0.5.1/SOURCE.json"
cp "$STD" "$W/std.orig"; cp "$CR" "$W/crate.orig"
patch() { "$3" - "$1" "$2" <<'PY'
import json,sys
p=sys.argv[1]; d=json.load(open(p)); exec(sys.argv[2]); json.dump(d, open(p,'w'))
PY
}
for PY in ~/.local/bin/python3.11 ~/Documents/primordial/.venv/bin/python; do
  V=$("$PY" -c 'import sys;print("py%d%d"%sys.version_info[:2])')
  run() { (cd "$W" && PYTHONPATH="$W/pkg" "$PY" -m primordial notices --output "$W/bundle-$V-$1" --json > "$W/$V-$1.stdout" 2> "$W/$V-$1.stderr"); rc=$?
    echo "[$V $1] exit $rc; stdout: $(head -c 300 "$W/$V-$1.stdout" | tr '\n' ' ')"
    echo "[$V $1] stderr bytes: $(wc -c < "$W/$V-$1.stderr" | tr -d ' ') $(tail -1 "$W/$V-$1.stderr" | head -c 200)"
    echo "[$V $1] bundle dir exists: $([ -e "$W/bundle-$V-$1" ] && echo yes || echo no)"; }
  echo "== $V baseline"; run baseline
  for c in "std-limits-int:d['limits']=5" "std-limits-null:d['limits']=None" "std-limits-item-int:d['limits']=[7]" \
           "std-notes-int:d['notes']=5" "std-notes-item-null:d['notes']=[None]"; do
    n=${c%%:*}; e=${c#*:}; echo "== $V $n"; patch "$STD" "$e" "$PY"; run "$n"; cp "$W/std.orig" "$STD"; done
  for c in "crate-notes-str:d['notes']='x'" "crate-vcs-str:d['ref']['matches_cargo_vcs_info']='no'"; do
    n=${c%%:*}; e=${c#*:}; echo "== $V $n"; patch "$CR" "$e" "$PY"; run "$n"; cp "$W/crate.orig" "$CR"; done
  echo "== $V restored identical: $(cmp "$CR" "$W/crate.orig" && cmp "$STD" "$W/std.orig" && echo yes)"
done
