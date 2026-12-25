#!/bin/zsh
# (X1) the config-file spelling of CARGO_BUILD_TARGET: [build] target in $CARGO_HOME/config.toml, warm root-B target
# (X2) a tampered extracted crate source compiled COLD (fresh target) with the same CARGO_HOME copy: does the tamper land?
set -u
R=/private/tmp/compile_hardening_scrutiny_r1/revalidation_r1
B=$R/deeper/other/rootB
PY=$HOME/.local/bin/python3.11
printf 'module main;\ntask main()->I64 effects[]{return 7;}\n' > $B/work/seven.prm
B_ENV=(env CARGO_HOME=$B/cargo-home TMPDIR=$B/tmp PYTHONPATH=$B/language PRIMORDIAL_CARGO_TARGET_DIR=$B/target)
cd $B/work
echo "== X0: control: compile seven.prm (7) in root B, warm"
$B_ENV $PY -m primordial compile seven.prm --output $B/out/x0 --json > $R/X0.json; echo "exit=$?"; $PY -c "import json;d=json.load(open('$R/X0.json'));print(d['status'], d['binary_sha256'][:16], d['closure_hash'][:16])"; env PATH=/nonexistent $B/out/x0 --json
echo "== X1: \$CARGO_HOME/config.toml gains [build] target = \"aarch64-apple-darwin\"; compile tiny.prm (42) after the warm seven (7)"
cp $R/rootB-cargo-home-config.original.toml $B/cargo-home/config.toml
printf '\n[build]\ntarget = "aarch64-apple-darwin"\n' >> $B/cargo-home/config.toml
# the original already has a [build] table; merge instead of duplicating
$PY - $B/cargo-home/config.toml <<'PYE'
import sys; p=sys.argv[1]; s=open(p).read()
s = s.replace('\n[build]\ntarget = "aarch64-apple-darwin"\n', '')
s = s.replace('[build]\n', '[build]\ntarget = "aarch64-apple-darwin"\n', 1)
open(p,'w').write(s); print(s)
PYE
$B_ENV $PY -m primordial compile tiny.prm --output $B/out/x1 --json > $R/X1.json 2> $R/X1.err; echo "exit=$?"; $PY -c "import json;d=json.load(open('$R/X1.json'));print(d.get('status'), (d.get('binary_sha256') or '')[:16], (d.get('closure_hash') or '')[:16], 'cleared', d.get('cleared_environment'), d.get('diagnostic'))"; tail -3 $R/X1.err
echo "-- what does x1 compute? (tiny.prm says 42; the previous build in this target was seven = 7)"; [ -e $B/out/x1 ] && env PATH=/nonexistent $B/out/x1 --json
[ -e $B/out/x1 ] && cmp $B/out/x1 $B/out/x0 && echo "IDENTICAL TO THE PREVIOUS PROGRAM'S BINARY (stale artifact via config file)"
ls -la $B/target/release/primordial-program $B/target/aarch64-apple-darwin/release/primordial-program 2>/dev/null
cp $R/rootB-cargo-home-config.original.toml $B/cargo-home/config.toml
echo "== X2: cold build with a tampered extracted crate source (ahash random_state.rs black_box marker), fresh target $B/target-cold"
CRATE=$(ls -d $B/cargo-home/registry/src/*/ahash-0.8.* | head -1)
$PY - "$CRATE/src/random_state.rs" <<'PYE'
import sys
p = sys.argv[1]; s = open(p).read()
new = s.replace('pub fn new() -> RandomState {', 'pub fn new() -> RandomState { let _validator_marker: u64 = core::hint::black_box(0x5641_4c49_4441_544f);', 1)
print('patched' if new != s else 'PATTERN NOT FOUND'); open(p, 'w').write(new)
PYE
env CARGO_HOME=$B/cargo-home TMPDIR=$B/tmp PYTHONPATH=$B/language PRIMORDIAL_CARGO_TARGET_DIR=$B/target-cold $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/x2 --no-notices --json > $R/X2.json 2> $R/X2.err; echo "exit=$?"
$PY -c "import json;d=json.load(open('$R/X2.json'));b=json.load(open('$R/B-compile.json'));print(d.get('status'), 'binary', (d.get('binary_sha256') or '')[:16], 'same as root-B baseline', d.get('binary_sha256')==b['binary_sha256'], 'runtime', (d.get('runtime_sources_sha256') or '')[:8], d.get('diagnostic'))"; tail -3 $R/X2.err
cp $R/ahash-random_state.rs.original $CRATE/src/random_state.rs; cmp $R/ahash-random_state.rs.original $CRATE/src/random_state.rs && echo "crate source restored"
echo "-- cargo's own view: does the extracted crate dir carry a checksum file?"; ls -la $CRATE | head -5; ls $CRATE/.cargo-ok 2>/dev/null && cat $CRATE/.cargo-ok; echo
echo "done $(date -u +%T)"; df -h /private/tmp | tail -1
