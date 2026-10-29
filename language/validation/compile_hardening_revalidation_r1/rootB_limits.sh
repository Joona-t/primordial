#!/bin/zsh
# Stated-limit and truthfulness probes in root B (own target, own CARGO_HOME copy): per-package profile table,
# build-override table, incomplete bundle (missing license files), tampered extracted crate source.
set -u
R=/private/tmp/compile_hardening_scrutiny_r1/revalidation_r1
B=$R/deeper/other/rootB
PY=$HOME/.local/bin/python3.11
BASE=$($PY -c "import json;print(json.load(open('$R/B-compile.json'))['binary_sha256'])")
report() { $PY -c "
import json; d=json.load(open('$2'))
n=d.get('notices'); print('$1', 'status', d.get('status'), 'binary', (d.get('binary_sha256') or '')[:16], 'same_as_rootB_baseline', d.get('binary_sha256')=='$BASE', 'cleared', d.get('cleared_environment'), 'notices', None if n is None else (n.get('status'), n.get('sha256','')[:16], n.get('unresolved')))
if d.get('diagnostic'): print('   diagnostic', json.dumps(d['diagnostic'])[:600])"; }
B_ENV=(env CARGO_HOME=$B/cargo-home TMPDIR=$B/tmp PYTHONPATH=$B/language PRIMORDIAL_CARGO_TARGET_DIR=$B/target)
cd $B/work; rm -rf .cargo
cp $B/cargo-home/config.toml $R/rootB-cargo-home-config.original.toml
echo "== L0: control in root B with the identity-run CARGO_HOME config still in place, no variables"
$B_ENV $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/l0 --json > $R/L0.json; echo "exit=$?"; report L0 $R/L0.json
echo "== L1: \$CARGO_HOME/config.toml gains [profile.release.package.\"*\"] opt-level=1 (stated limit: per-package table not pinned)"
cat >> $B/cargo-home/config.toml <<'CFG'
[profile.release.package."*"]
opt-level = 1
CFG
$B_ENV $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/l1 --json > $R/L1.json; echo "exit=$?"; report L1 $R/L1.json
printf 'l1 strings: registry=%s cargo-home=%s rootB=%s\n' "$(strings -a $B/out/l1 | grep -c -F /.cargo/registry)" "$(strings -a $B/out/l1 | grep -c -F $B/cargo-home)" "$(strings -a $B/out/l1 | grep -c -F $B)"
cp $R/rootB-cargo-home-config.original.toml $B/cargo-home/config.toml
echo "== L2: \$CARGO_HOME/config.toml gains [profile.release.build-override] opt-level=0 debug=true (stated limit)"
cat >> $B/cargo-home/config.toml <<'CFG'
[profile.release.build-override]
opt-level = 0
debug = true
CFG
$B_ENV $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/l2 --json > $R/L2.json; echo "exit=$?"; report L2 $R/L2.json
cp $R/rootB-cargo-home-config.original.toml $B/cargo-home/config.toml
echo "== L3: \$CARGO_HOME/config.toml with [profile.release.package.primordial-native] opt-level=1 (the runtime crate itself)"
cat >> $B/cargo-home/config.toml <<'CFG'
[profile.release.package.primordial-native]
opt-level = 1
CFG
$B_ENV $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/l3 --json > $R/L3.json; echo "exit=$?"; report L3 $R/L3.json
cp $R/rootB-cargo-home-config.original.toml $B/cargo-home/config.toml
echo "== L4: control again after restoring the config (must return to baseline)"
$B_ENV $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/l4 --json > $R/L4.json; echo "exit=$?"; report L4 $R/L4.json
echo "== L5: incomplete bundle: remove the license files of ahash from root B's CARGO_HOME registry copy"
CRATE=$(ls -d $B/cargo-home/registry/src/*/ahash-0.8.* | head -1); echo "crate dir $CRATE"; ls $CRATE | grep -i -E 'licen|copying|notice'
mkdir -p $R/removed-license && cp $CRATE/LICENSE-* $R/removed-license/ && rm $CRATE/LICENSE-*
ls $CRATE | grep -i -E 'licen|copying|notice' || echo "(no license files left in crate)"
$B_ENV $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/l5 --json > $R/L5.json; echo "exit=$?"; report L5 $R/L5.json
$PY -c "import json; d=json.load(open('$R/L5.json')); print('result.notices =', json.dumps(d.get('notices')))"
$PY -c "import json; d=json.load(open('$B/out/l5.notices/third-party-notices.json')); print('bundle status', d['status'], 'unresolved', json.dumps(d['unresolved'])[:300])"
grep -n -i "unresolved\|Status:" $B/out/l5.notices/THIRD-PARTY-NOTICES.md | head -5
echo "-- human output of the same compile"
$B_ENV $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/l5h > $R/L5-human.txt; echo "exit=$?"; grep -n -A6 '"notices"' $R/L5-human.txt
echo "-- --no-notices with the incomplete registry: no bundle, no status (nothing to report)"
$B_ENV $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/l5n --no-notices --json > $R/L5n.json; echo "exit=$?"; report L5n $R/L5n.json; ls -d $B/out/l5n* 
echo "-- restore the license files"; cp $R/removed-license/LICENSE-* $CRATE/ && ls $CRATE | grep -c LICENSE
echo "== L6: tamper one extracted crate source in root B's registry copy (append a comment to ahash lib.rs): is it detected?"
cp $CRATE/src/lib.rs $R/ahash-lib.rs.original; printf '\n// validator tamper line\n' >> $CRATE/src/lib.rs
$B_ENV $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/l6 --json > $R/L6.json; echo "exit=$?"; report L6 $R/L6.json
echo "-- tamper a crate source with a semantic change (ahash: make a public fn panic) to see whether the binary silently changes"
cp $R/ahash-lib.rs.original $CRATE/src/lib.rs
grep -n "^pub fn\|^    pub fn" $CRATE/src/random_state.rs | head -3
cp $CRATE/src/random_state.rs $R/ahash-random_state.rs.original
$PY - "$CRATE/src/random_state.rs" <<'PYE'
import sys, re
p = sys.argv[1]; s = open(p).read()
# insert a side-effect-free but codegen-visible change: a black_box'd constant in RandomState::new
new = s.replace('pub fn new() -> RandomState {', 'pub fn new() -> RandomState { let _validator_marker: u64 = core::hint::black_box(0x5641_4c49_4441_544f);', 1)
print('patched' if new != s else 'PATTERN NOT FOUND'); open(p, 'w').write(new)
PYE
$B_ENV $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/l6b --json > $R/L6b.json; echo "exit=$?"; report L6b $R/L6b.json
printf 'l6b marker present in binary? %s\n' "$(strings -a $B/out/l6b | grep -c VALIDATO)"
cp $R/ahash-random_state.rs.original $CRATE/src/random_state.rs; cmp $R/ahash-random_state.rs.original $CRATE/src/random_state.rs && echo "crate source restored"
echo "== L7: control after restoring everything"
$B_ENV $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/l7 --json > $R/L7.json; echo "exit=$?"; report L7 $R/L7.json
echo "done $(date -u +%T)"; df -h /private/tmp | tail -1
