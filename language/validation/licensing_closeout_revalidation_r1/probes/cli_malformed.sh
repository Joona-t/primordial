#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# CLI entry-point probe (revalidation r1): a copy of primordial/ with tampered rust-std / crate records,
# run with `python -m primordial notices` so the diagnostics reach stdout as JSON. Usage: cli_malformed.sh <scratch> <python>
set -u
S="$1"; PY="$2"; C="$S/cli-malformed-$(basename "$PY")"; rm -rf "$C"; mkdir -p "$C"
export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
cp -R ~/Documents/primordial/language/primordial "$C/pkg-primordial"; mkdir -p "$C/pkg"; mv "$C/pkg-primordial" "$C/pkg/primordial"
find "$C/pkg" -name __pycache__ -prune -exec rm -rf {} +
STD="$C/pkg/primordial/notice_resources/rust-std-1.99.1/SOURCE.json"; CR="$C/pkg/primordial/notice_resources/system-configuration-0.5.1/SOURCE.json"
cp "$STD" "$C/std.orig"; cp "$CR" "$C/crate.orig"
patch() { "$PY" - "$1" "$2" <<'PY'
import json,sys
p=sys.argv[1]; d=json.load(open(p)); exec(sys.argv[2]); json.dump(d, open(p,'w'))
PY
}
run() { (cd "$C" && PYTHONPATH="$C/pkg" "$PY" -m primordial notices --output "$C/bundle-$1" --json > "$C/$1.stdout" 2> "$C/$1.stderr"); rc=$?
  echo "[$1] exit $rc; stdout: $(head -c 330 "$C/$1.stdout" | tr '\n' ' ')"; echo "[$1] stderr bytes: $(wc -c < "$C/$1.stderr" | tr -d ' ') $(tail -2 "$C/$1.stderr" | tr '\n' ' ' | head -c 300)"; }
echo "== baseline (copy untampered)"; run baseline
echo "== std limits: 5"; patch "$STD" "d['limits']=5"; run std-limits-int; cp "$C/std.orig" "$STD"
echo "== std limits: null"; patch "$STD" "d['limits']=None"; run std-limits-null; cp "$C/std.orig" "$STD"
echo "== std notes: 5"; patch "$STD" "d['notes']=5"; run std-notes-int; cp "$C/std.orig" "$STD"
echo "== crate notes: 'str'"; patch "$CR" "d['notes']='x'"; run crate-notes-str; cp "$C/crate.orig" "$CR"
echo "== crate ref.matches_cargo_vcs_info: 'no'"; patch "$CR" "d['ref']['matches_cargo_vcs_info']='no'"; run crate-vcs-str; cp "$C/crate.orig" "$CR"
echo "== crate path 1024 chars"; patch "$CR" "d['files'].append({'path':'x'*1024,'sha256':'0'*64,'url':'u'})"; run crate-name-too-long; cp "$C/crate.orig" "$CR"
echo "== crate path 6000 chars nested"; patch "$CR" "d['files'].append({'path':'/'.join(['a'*200]*30),'sha256':'0'*64,'url':'u'})"; run crate-path-too-long; cp "$C/crate.orig" "$CR"
echo "== crate symlink loop"; ln -s loop-b "$(dirname "$CR")/loop-a"; ln -s loop-a "$(dirname "$CR")/loop-b"; patch "$CR" "d['files'].append({'path':'loop-a/x','sha256':'0'*64,'url':'u'})"; run crate-symlink-loop; rm "$(dirname "$CR")/loop-a" "$(dirname "$CR")/loop-b"; cp "$C/crate.orig" "$CR"
echo "== crate record invalid JSON"; printf '{"schema": ' > "$CR"; run crate-bad-json; cp "$C/crate.orig" "$CR"
echo "== crate record is a JSON list"; printf '[]' > "$CR"; run crate-json-list; cp "$C/crate.orig" "$CR"
echo "== crate record empty file"; : > "$CR"; run crate-empty; cp "$C/crate.orig" "$CR"
echo "== crate record is a directory"; rm "$CR"; mkdir "$CR"; run crate-record-dir; rmdir "$CR"; cp "$C/crate.orig" "$CR"
echo "== crate record unreadable (mode 000)"; chmod 000 "$CR"; run crate-record-unreadable; chmod 644 "$CR"
echo "== crate record non-UTF-8"; printf '\xff\xfe{}' > "$CR"; run crate-record-latin; cp "$C/crate.orig" "$CR"
echo "== restored identical: $(cmp "$CR" "$C/crate.orig" && cmp "$STD" "$C/std.orig" && echo yes)"; run restored
echo "== files written outside bundle dirs and pkg: $(find "$S" -newer "$C/std.orig" -type f 2>/dev/null | grep -v "$C/bundle-" | grep -v "$C/pkg/" | grep -v "$C/[a-z-]*\.std" | grep -v "\.orig" | grep -v cli-malformed.log | tr '\n' ' ')"
