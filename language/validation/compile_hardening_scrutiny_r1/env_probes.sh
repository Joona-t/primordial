#!/bin/zsh
set -u
S=/private/tmp/compile_hardening_scrutiny_r1
PY=~/.local/bin/python3.11
PY315=~/Documents/primordial/.venv/bin/python
A=$S/rootA
B=$S/deeper/other/rootB
BASE=f2cdf989fd85203b44858ad62ef92f0f7e75107dadb71218d4c36377730e5647
report() { # name json
  $PY -c "
import json,sys; d=json.load(open('$2'))
print('$1', 'status', d.get('status'), 'binary', d.get('binary_sha256','')[:16], 'same_as_two_root_baseline', d.get('binary_sha256')=='$BASE', 'cleared', d.get('cleared_environment'), 'notices', (d.get('notices') or {}).get('status'), (d.get('notices') or {}).get('sha256','')[:16])
if d.get('diagnostic'): print('   diagnostic', d['diagnostic'])
"
}
echo "== P1: CARGO_PROFILE_RELEASE_OPT_LEVEL=1 in root A environment (no rustc-flag variable set)"
cd $A
env -u CARGO_HOME TMPDIR=$A/tmp PYTHONPATH=$A/language PRIMORDIAL_CARGO_TARGET_DIR=$A/target CARGO_PROFILE_RELEASE_OPT_LEVEL=1 \
  $PY -m primordial compile language/apps/indexer.prm --output indexer-p1 --json > $S/P1-compile.json; echo "exit=$?"; report P1 $S/P1-compile.json
echo "== P1b: CARGO_PROFILE_RELEASE_DEBUG=2 in root A environment (debuginfo through the profile, not rustflags)"
env -u CARGO_HOME TMPDIR=$A/tmp PYTHONPATH=$A/language PRIMORDIAL_CARGO_TARGET_DIR=$A/target CARGO_PROFILE_RELEASE_DEBUG=2 \
  $PY -m primordial compile language/apps/indexer.prm --output indexer-p1b --json > $S/P1b-compile.json; echo "exit=$?"; report P1b $S/P1b-compile.json
for f in indexer-p1 indexer-p1b; do printf '%s strings: registry=%s rootA=%s home=%s\n' $f "$(strings -a $A/$f | grep -c -F /.cargo/registry)" "$(strings -a $A/$f | grep -c -F $A)" "$(strings -a $A/$f | grep -c -F $HOME)"; done
echo "== P2: .cargo/config.toml in the operator cwd (root B work dir) with [profile.release] opt-level=1 and rustflags in both config channels"
mkdir -p $B/work/.cargo
cat > $B/work/.cargo/config.toml <<'CFG'
[build]
rustflags = ["-Cdebuginfo=2"]
[target.aarch64-apple-darwin]
rustflags = ["-Cdebuginfo=2"]
[profile.release]
opt-level = 1
CFG
cd $B/work
env CARGO_HOME=$B/cargo-home TMPDIR=$B/tmp PYTHONPATH=$B/language PRIMORDIAL_CARGO_TARGET_DIR=$B/target \
  $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/indexer-p2 --json > $S/P2-compile.json; echo "exit=$?"; report P2 $S/P2-compile.json
printf 'indexer-p2 strings: registry=%s rootB=%s home=%s\n' "$(strings -a $B/out/indexer-p2 | grep -c -F /.cargo/registry)" "$(strings -a $B/out/indexer-p2 | grep -c -F $B)" "$(strings -a $B/out/indexer-p2 | grep -c -F $HOME)"
echo "== P2b: .cargo/config.toml with rustflags only (no profile change): the channel must beat both config channels"
cat > $B/work/.cargo/config.toml <<'CFG'
[build]
rustflags = ["-Cdebuginfo=2"]
[target.aarch64-apple-darwin]
rustflags = ["-Cdebuginfo=2"]
CFG
env CARGO_HOME=$B/cargo-home TMPDIR=$B/tmp PYTHONPATH=$B/language PRIMORDIAL_CARGO_TARGET_DIR=$B/target \
  $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/indexer-p2b --json > $S/P2b-compile.json; echo "exit=$?"; report P2b $S/P2b-compile.json
printf 'indexer-p2b strings: registry=%s rootB=%s home=%s\n' "$(strings -a $B/out/indexer-p2b | grep -c -F /.cargo/registry)" "$(strings -a $B/out/indexer-p2b | grep -c -F $B)" "$(strings -a $B/out/indexer-p2b | grep -c -F $HOME)"
rm -rf $B/work/.cargo
echo "== P3: Python 3.15 compile in root B environment (interpreter independence)"
env CARGO_HOME=$B/cargo-home TMPDIR=$B/tmp PYTHONPATH=$B/language PRIMORDIAL_CARGO_TARGET_DIR=$B/target RUSTFLAGS='-Cdebuginfo=2' \
  $PY315 -m primordial compile $B/language/apps/indexer.prm --output $B/out/indexer-py315 --json > $S/P3-compile.json; echo "exit=$?"; report P3 $S/P3-compile.json
echo "== P4: incomplete bundle: remove the license files of one crate from root B's CARGO_HOME registry copy"
CRATE=$(ls -d $B/cargo-home/registry/src/*/ahash-0.8.* | head -1); echo "crate dir $CRATE"; ls $CRATE | grep -i -E 'licen|copying|notice' ; 
mkdir -p $S/removed-license && cp $CRATE/LICENSE-* $S/removed-license/ && rm $CRATE/LICENSE-*
ls $CRATE | grep -i -E 'licen|copying|notice' || echo "(no license files left in crate)"
env CARGO_HOME=$B/cargo-home TMPDIR=$B/tmp PYTHONPATH=$B/language PRIMORDIAL_CARGO_TARGET_DIR=$B/target \
  $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/indexer-inc --json > $S/P4-compile.json; echo "exit=$?"; report P4 $S/P4-compile.json
$PY -c "import json; d=json.load(open('$S/P4-compile.json')); print(json.dumps(d.get('notices')))"
echo "-- human (non-JSON) output of the same compile, to see whether the incomplete status is visible"
env CARGO_HOME=$B/cargo-home TMPDIR=$B/tmp PYTHONPATH=$B/language PRIMORDIAL_CARGO_TARGET_DIR=$B/target \
  $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/indexer-inc2 > $S/P4-compile-human.txt; echo "exit=$?"; grep -n -A6 '"notices"' $S/P4-compile-human.txt
$PY -c "import json; d=json.load(open('$B/out/indexer-inc.notices/third-party-notices.json')); print('bundle status', d['status'], 'unresolved', d['unresolved'])"
grep -n -i "unresolved\|Status:" $B/out/indexer-inc.notices/THIRD-PARTY-NOTICES.md | head -5
echo "-- restore the license files"; cp $S/removed-license/LICENSE-* $CRATE/ && ls $CRATE | grep -c LICENSE
echo "done $(date -u +%T)"; df -h /private/tmp | tail -1
