#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Repair round 3 probe: deeply nested SOURCE.json through the CLI entry point.
# Copies language/primordial/ to a scratch package dir, overwrites one record per case, runs
# `python -m primordial notices --json` from the copy, logs exit, stdout, stderr size/tail, bundle state.
# Usage: deep_cli.sh <phase: before|after> <python>
set -u
PHASE="$1"; PY="$2"; S=/private/tmp/licensing_closeout_r1_repair_3; C="$S/work-$PHASE-$(basename "$PY")"; rm -rf "$C"; mkdir -p "$C"
export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
cp -R ~/Documents/primordial/language/primordial "$C/pkg-primordial"; mkdir -p "$C/pkg"; mv "$C/pkg-primordial" "$C/pkg/primordial"
find "$C/pkg" -name __pycache__ -prune -exec rm -rf {} +
STD="$C/pkg/primordial/notice_resources/rust-std-1.99.1/SOURCE.json"; CR="$C/pkg/primordial/notice_resources/system-configuration-0.5.1/SOURCE.json"
cp "$STD" "$C/std.orig"; cp "$CR" "$C/crate.orig"
echo "phase=$PHASE python=$PY ($("$PY" -c 'import sys;print(sys.version.split()[0])')) recursionlimit=$("$PY" -c 'import sys;print(sys.getrecursionlimit())')"
run() { (cd "$C" && PYTHONPATH="$C/pkg" "$PY" -m primordial notices --output "$C/bundle-$1" --json > "$C/$1.stdout" 2> "$C/$1.stderr"); rc=$?
  echo "[$1] exit $rc; stdout: $(head -c 320 "$C/$1.stdout" | tr '\n' ' ')"
  echo "[$1] stderr bytes: $(wc -c < "$C/$1.stderr" | tr -d ' ') $(tail -1 "$C/$1.stderr" | head -c 200)"
  echo "[$1] bundle dir: $([ -e "$C/bundle-$1" ] && echo "exists ($(ls "$C/bundle-$1" | wc -l | tr -d ' ') entries; rust-std dir: $([ -e "$C/bundle-$1/rust-std-1.99.1" ] && echo yes || echo no); system-configuration dir: $([ -e "$C/bundle-$1/system-configuration-0.5.1" ] && echo yes || echo no))" || echo absent)"; }
echo "== baseline (copy untampered)"; run baseline
echo "== std record deep JSON array 1000"; "$PY" -c "open('$STD','w').write('['*1000+']'*1000)"; run std-json-deep-1000; cp "$C/std.orig" "$STD"
echo "== crate record deep JSON object value 1000 (schema matches)"; "$PY" -c "open('$CR','w').write('{\"schema\": \"primordial-notice-resource-1\", \"x\": '+'['*1000+']'*1000+'}')"; run crate-json-deep-object-1000; cp "$C/crate.orig" "$CR"
echo "== crate record deep JSON array 100000"; "$PY" -c "open('$CR','w').write('['*100000+']'*100000)"; run crate-json-deep-100000; cp "$C/crate.orig" "$CR"
echo "== crate record: full matching record with deep repository value"; "$PY" - "$CR" <<'PYX'
import json,sys
p=sys.argv[1]; d=json.load(open(p)); text=json.dumps(d).replace(json.dumps(d['repository']), '['*1000+']'*1000, 1); open(p,'w').write(text)
PYX
run crate-json-deep-repository-1000; cp "$C/crate.orig" "$CR"
echo "== restored identical: $(cmp "$CR" "$C/crate.orig" && cmp "$STD" "$C/std.orig" && echo yes)"
echo "== files written outside bundle dirs and pkg: $(find "$C" -newer "$C/std.orig" -type f 2>/dev/null | grep -v "$C/bundle-" | grep -v "$C/pkg/" | grep -v '\.stdout$' | grep -v '\.stderr$' | grep -v '\.orig$' | tr '\n' ' ')"
