#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Installed-CLI check of the repaired durable test's premise (revalidation r1): a new durable identity without
# --lock is E_LOCK_REQUIRED and creates no store; `lock` then `--lock` runs paused, then Ok, then identical.
# Usage: cli_lock.sh <scratch with cli/venv from cli_tamper_rerun.sh>
set -u
S="$1"; C="$S/cli"; W="$S/lockwork"; rm -rf "$W"; mkdir -p "$W"
export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
export PATH="$C/venv/bin:/opt/homebrew/bin:/usr/bin:/bin"; unset PYTHONPATH
cp -R ~/Documents/primordial/language/apps "$W/apps"; rm -f "$W/apps/primordial.lock"; cd "$W" || exit 2
echo "which primordial: $(which primordial)"
ARGS="run apps/inventory.prm --input-file apps/fixtures/inventory-add.json --store $W/inventory.sqlite --run-id add-1 --capabilities apps/fixtures/capabilities.json --json"
echo "== unlocked"; primordial $ARGS > "$W/unlocked.json"; echo "exit $?"; head -c 400 "$W/unlocked.json"; echo; echo "store exists: $(test -e "$W/inventory.sqlite" && echo yes || echo no)"
echo "== lock"; primordial lock apps/inventory.prm --json | tee "$W/lock.json"; echo "exit $?"
echo "== locked run 1"; primordial $ARGS --lock apps/primordial.lock > "$W/run1.json"; echo "exit $?"; head -c 200 "$W/run1.json"; echo
echo "== locked run 2"; primordial $ARGS --lock apps/primordial.lock > "$W/run2.json"; echo "exit $?"; head -c 300 "$W/run2.json"; echo
echo "== locked run 3"; primordial $ARGS --lock apps/primordial.lock > "$W/run3.json"; echo "exit $?"; cmp "$W/run2.json" "$W/run3.json" && echo "run2 == run3"
echo "== tampered lockfile (flip one hash char)"; cp apps/primordial.lock "$W/lock.orig"; "$C/venv/bin/python" - <<'PY'
import re,pathlib
p=pathlib.Path('apps/primordial.lock'); t=p.read_text(); m=re.search(r'[0-9a-f]{64}', t); h=m.group(0); n=('0' if h[0]!='0' else '1')+h[1:]; p.write_text(t.replace(h,n,1))
PY
primordial run apps/inventory.prm --input-file apps/fixtures/inventory-add.json --store "$W/inventory2.sqlite" --run-id add-2 --capabilities apps/fixtures/capabilities.json --lock apps/primordial.lock --json > "$W/tampered.json"; echo "exit $?"; head -c 300 "$W/tampered.json"; echo; echo "store2 exists: $(test -e "$W/inventory2.sqlite" && echo yes || echo no)"; cp "$W/lock.orig" apps/primordial.lock
echo "== resume existing identity without --lock"; primordial $ARGS > "$W/resume-unlocked.json"; echo "exit $?"; head -c 300 "$W/resume-unlocked.json"; echo
