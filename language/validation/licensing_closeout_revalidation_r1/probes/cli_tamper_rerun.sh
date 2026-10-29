#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# (Re-run copy for revalidation, lane licensing_closeout_revalidation_r1; same steps as the scrutiny probe, plus the T4 NUL stderr/JSON check and lock checks appended by run_cli_extra.sh.)
# Installed-wheel CLI attack on `primordial notices` with tampered SOURCE.json records in the venv's own copy.
# Usage: cli_tamper.sh <scratch> <dist-dir> ; run from anywhere. Writes JSON/logs under <scratch>/cli/.
set -u
S="$1"; DIST="$2"; C="$S/cli"; rm -rf "$C"; mkdir -p "$C/unrelated-cwd"
PY=~/.local/bin/python3.11
export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
"$PY" -m venv "$C/venv" || exit 2
"$C/venv/bin/python" -m pip install --no-index --no-deps --no-compile --disable-pip-version-check "$DIST"/primordial_language-0.1.0-py3-none-any.whl > "$C/pip.log" 2>&1 || { cat "$C/pip.log"; exit 2; }
export PATH="$C/venv/bin:/opt/homebrew/bin:/usr/bin:/bin"; unset PYTHONPATH
cd "$C/unrelated-cwd" || exit 2
echo "which primordial: $(which primordial)"
RES=$("$C/venv/bin/python" -c "from primordial.notices import notice_resources_root; print(notice_resources_root())")
echo "installed resources: $RES"
REC="$RES/system-configuration-0.5.1/SOURCE.json"; cp "$REC" "$C/SOURCE.json.orig"
planted="$C/planted.txt"; printf 'planted by validator\n' > "$planted"
HASH=$(shasum -a 256 "$planted" | cut -d' ' -f1)
snap() { find "$S" -newer "$C/SOURCE.json.orig" \( -type f -o -type l \) 2>/dev/null | grep -v "/bundle-" | grep -v "$C/cli-" | grep -v "$C/SOURCE.json" | grep -v "/unrelated-cwd/" | sort; }
tamper() { # $1 = path value (JSON string already escaped)
  "$C/venv/bin/python" - "$REC" "$1" "$HASH" <<'PY'
import json,sys
rec=sys.argv[1]; d=json.load(open(rec)); d['files'].append({'path': json.loads(sys.argv[2]), 'sha256': sys.argv[3], 'url':'tampered'}); json.dump(d, open(rec,'w'))
PY
}
run() { # $1 label $2 output
  primordial notices --output "$2" --json > "$C/cli-$1.json" 2> "$C/cli-$1.stderr"; rc=$?
  echo "[$1] exit $rc; stdout head: $(head -c 300 "$C/cli-$1.json" | tr '\n' ' ')"; [ -s "$C/cli-$1.stderr" ] && echo "[$1] stderr: $(head -c 400 "$C/cli-$1.stderr" | tr '\n' ' ')"
  echo "[$1] output entries: $(ls "$2" 2>/dev/null | wc -l | tr -d ' '), summary files: $(ls "$2"/THIRD-PARTY-NOTICES.md "$2"/third-party-notices.json 2>/dev/null | wc -l | tr -d ' ')"
  echo "[$1] new files outside outputs: $(snap | tr '\n' ' ')"
}
echo "== clean"; run clean "$S/bundle-clean"
DEPTH=$(python3 -c "import sys,os; print(len(os.path.relpath(sys.argv[1], sys.argv[2]).split('/')))" "$RES/system-configuration-0.5.1" "$C" 2>/dev/null || echo 9)
UP=$("$C/venv/bin/python" -c "import os,sys; print(os.path.relpath(sys.argv[1], sys.argv[2]))" "$planted" "$RES/system-configuration-0.5.1")
echo "relative escape path: $UP"
echo "== T1 relative escape"; tamper "\"$UP\""; run t1-relative "$S/bundle-t1"
echo "== T1b rerun to same output after refusal"; run t1b-rerun "$S/bundle-t1"
cp "$C/SOURCE.json.orig" "$REC"
echo "== T2 absolute"; tamper "\"$planted\""; run t2-absolute "$S/bundle-t2"
cp "$C/SOURCE.json.orig" "$REC"
echo "== T3 symlink inside resource dir -> planted"; ln -s "$planted" "$RES/system-configuration-0.5.1/LINK"; tamper "\"LINK\""; run t3-symlink "$S/bundle-t3"; rm "$RES/system-configuration-0.5.1/LINK"
cp "$C/SOURCE.json.orig" "$REC"
echo "== T4 NUL byte"; tamper "\"LICENSE\\u0000MIT\""; run t4-nul "$S/bundle-t4"
cp "$C/SOURCE.json.orig" "$REC"
echo "== T5 symlink directory inside resource dir -> scratch"; ln -s "$C" "$RES/system-configuration-0.5.1/dirlink"; tamper "\"dirlink/planted.txt\""; run t5-symlinkdir "$S/bundle-t5"; rm "$RES/system-configuration-0.5.1/dirlink"
cp "$C/SOURCE.json.orig" "$REC"
echo "== restored record identical: $(cmp "$REC" "$C/SOURCE.json.orig" && echo yes)"
echo "== restored"; run restored "$S/bundle-restored"
echo "planted intact: $(cat "$planted")"
echo "== compile default notice bundle (owner item 4) via installed CLI"
cp -R ~/Documents/primordial/language/apps "$C/unrelated-cwd/apps"
primordial compile apps/indexer.prm --output "$C/indexer-native" --json > "$C/cli-compile.json" 2> "$C/cli-compile.stderr"; echo "compile exit $?"; head -c 600 "$C/cli-compile.json"; echo
ls "$C" | grep -i notices; ls "$C/indexer-native.notices" 2>/dev/null | wc -l; "$C/venv/bin/python" -c "import json,sys; d=json.load(open(sys.argv[1])); print('status',d['status'],'packages',len(d['packages']),'unresolved',d['unresolved'])" "$C/indexer-native.notices/third-party-notices.json" 2>/dev/null
primordial compile apps/indexer.prm --output "$C/indexer-native-nn" --no-notices --json > "$C/cli-compile-nn.json" 2>&1; echo "compile --no-notices exit $?; bundle dir exists: $(test -e "$C/indexer-native-nn.notices" && echo yes || echo no)"
