#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# CLI entry-point probe (revalidation r2): a copy of primordial/ with tampered records, run with
# `python -m primordial notices --json` from the copy's directory so diagnostics reach stdout as JSON.
# New shapes for the fields repair round 2 validates, plus deeply nested JSON (RecursionError on 3.11)
# and whole-record atomicity through the CLI. Usage: cli_malformed_r2.sh <scratch> <python>
set -u
S="$1"; PY="$2"; C="$S/cli-r2-$(basename "$PY")"; rm -rf "$C"; mkdir -p "$C"
export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
cp -R ~/Documents/primordial/language/primordial "$C/pkg-primordial"; mkdir -p "$C/pkg"; mv "$C/pkg-primordial" "$C/pkg/primordial"
find "$C/pkg" -name __pycache__ -prune -exec rm -rf {} +
STD="$C/pkg/primordial/notice_resources/rust-std-1.99.1/SOURCE.json"; CR="$C/pkg/primordial/notice_resources/system-configuration-0.5.1/SOURCE.json"
cp "$STD" "$C/std.orig"; cp "$CR" "$C/crate.orig"
printf 'planted by validator r2\n' > "$C/planted.txt"; DIG=$(shasum -a 256 "$C/planted.txt" | cut -c1-64)
patch() { "$PY" - "$1" "$2" <<'PY'
import json,sys
p=sys.argv[1]; d=json.load(open(p)); exec(sys.argv[2]); json.dump(d, open(p,'w'))
PY
}
run() { (cd "$C" && PYTHONPATH="$C/pkg" "$PY" -m primordial notices --output "$C/bundle-$1" --json > "$C/$1.stdout" 2> "$C/$1.stderr"); rc=$?
  echo "[$1] exit $rc; stdout: $(head -c 300 "$C/$1.stdout" | tr '\n' ' ')"; echo "[$1] stderr bytes: $(wc -c < "$C/$1.stderr" | tr -d ' ') $(tail -2 "$C/$1.stderr" | tr '\n' ' ' | head -c 300)"
  echo "[$1] bundle dir: $([ -e "$C/bundle-$1" ] && echo "exists ($(ls "$C/bundle-$1" | wc -l | tr -d ' ') entries; rust-std dir: $([ -e "$C/bundle-$1/rust-std-1.99.1" ] && echo yes || echo no); system-configuration dir: $([ -e "$C/bundle-$1/system-configuration-0.5.1" ] && echo yes || echo no))" || echo absent)"; }
echo "== baseline (copy untampered)"; run baseline
echo "== std limits: dict"; patch "$STD" "d['limits']={'a':1}"; run std-limits-dict; cp "$C/std.orig" "$STD"
echo "== std limits: string"; patch "$STD" "d['limits']='text'"; run std-limits-string; cp "$C/std.orig" "$STD"
echo "== std limits: [['nested']]"; patch "$STD" "d['limits']=[['nested']]"; run std-limits-nested; cp "$C/std.orig" "$STD"
echo "== std limits: [true]"; patch "$STD" "d['limits']=[True]"; run std-limits-bool-item; cp "$C/std.orig" "$STD"
echo "== std limits: [] (empty)"; patch "$STD" "d['limits']=[]"; run std-limits-empty; cp "$C/std.orig" "$STD"
echo "== std notes: dict"; patch "$STD" "d['notes']={'n':1}"; run std-notes-dict; cp "$C/std.orig" "$STD"
echo "== crate limits: 5 (crate records carry no limits)"; patch "$CR" "d['limits']=5"; run crate-limits-int; cp "$C/crate.orig" "$CR"
echo "== crate ref.matches_cargo_vcs_info: 1"; patch "$CR" "d['ref']['matches_cargo_vcs_info']=1"; run crate-vcs-int-1; cp "$C/crate.orig" "$CR"
echo "== crate ref.matches_cargo_vcs_info: null"; patch "$CR" "d['ref']['matches_cargo_vcs_info']=None"; run crate-vcs-null; cp "$C/crate.orig" "$CR"
echo "== std ref.matches_cargo_vcs_info: 'true'"; patch "$STD" "d['ref']['matches_cargo_vcs_info']='true'"; run std-vcs-string-true; cp "$C/std.orig" "$STD"
echo "== crate path: true (bool)"; patch "$CR" "d['files'].append({'path':True,'sha256':'$DIG','url':'u'})"; run crate-path-bool; cp "$C/crate.orig" "$CR"
echo "== std atomicity: good entries then ../../../planted.txt"; patch "$STD" "d['files'].append({'path':'../../../planted.txt','sha256':'$DIG','url':'u'})"; run std-atomicity-escape; cp "$C/std.orig" "$STD"
echo "== std record deep JSON array 1000"; "$PY" -c "open('$STD','w').write('['*1000+']'*1000)"; run std-json-deep-1000; cp "$C/std.orig" "$STD"
echo "== crate record deep JSON object value 1000"; "$PY" -c "open('$CR','w').write('{\"schema\": \"primordial-notice-resource-1\", \"x\": '+'['*1000+']'*1000+'}')"; run crate-json-deep-object-1000; cp "$C/crate.orig" "$CR"
echo "== crate record deep JSON array 100000"; "$PY" -c "open('$CR','w').write('['*100000+']'*100000)"; run crate-json-deep-100000; cp "$C/crate.orig" "$CR"
echo "== crate record UTF-8 BOM"; "$PY" -c "b=open('$CR','rb').read(); open('$CR','wb').write(b'\xef\xbb\xbf'+b)"; run crate-json-bom; cp "$C/crate.orig" "$CR"
echo "== crate record trailing garbage"; printf '\n{}' >> "$CR"; run crate-json-trailing; cp "$C/crate.orig" "$CR"
echo "== restored identical: $(cmp "$CR" "$C/crate.orig" && cmp "$STD" "$C/std.orig" && echo yes)"; run restored
echo "== planted copies anywhere under scratch (expect only the original): $(find "$S" -name 'planted.txt' -newer "$C/std.orig" | grep -v "^$C/planted.txt$" | tr '\n' ' ')"
echo "== files written outside bundle dirs and pkg: $(find "$S" -newer "$C/std.orig" -type f 2>/dev/null | grep -v "$C/bundle-" | grep -v "$C/pkg/" | grep -v "$C/[a-z0-9-]*\.std" | grep -v "\.orig" | grep -v planted.txt | grep -v cli-r2 | tr '\n' ' ')"
