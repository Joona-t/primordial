#!/bin/zsh
# D11 revalidation: each incremental spelling alone, against a clean control, in root A's warm target.
set -u
R=/private/tmp/compile_hardening_revalidation_r3; A=$R/rootA; B=$R/x/y/z/rootB
PY=$HOME/.local/bin/python3.11; PY315=$HOME/Documents/primordial/.venv/bin/python
D=$R/d11; mkdir -p $D; cd $A
BASE=(env -u CARGO_HOME -u CARGO_TARGET_DIR -u RUSTFLAGS -u CARGO_INCREMENTAL -u CARGO_BUILD_INCREMENTAL TMPDIR=$A/tmp PYTHONPATH=$A/language PRIMORDIAL_CARGO_TARGET_DIR=$A/tgt/target)
mv $A/.cargo/config.toml $A/.cargo/config.toml.off
run() { local tag=$1; shift; rm -f $D/$tag $D/$tag.notices; rm -rf $D/$tag.notices
  "$@" $PY -m primordial compile tiny.prm --output $D/$tag --json --no-notices > $D/$tag.json 2> $D/$tag.err; local rc=$?
  printf '%-6s exit=%s hash=%s cleared=%s incremental_entries=%s\n' $tag $rc "$($PY -c "import json;d=json.load(open('$D/$tag.json'));print(d.get('binary_sha256','-')[:16])" 2>/dev/null)" "$($PY -c "import json;d=json.load(open('$D/$tag.json'));print(d.get('cleared_environment'))" 2>/dev/null)" "$(ls $A/tgt/target/release/incremental | wc -l | tr -d ' ')"; }
echo "P0 control: no config, clean environment"; run p0 $BASE
echo "P1 CARGO_INCREMENTAL=1"; run p1 $BASE CARGO_INCREMENTAL=1
echo "P2 CARGO_BUILD_INCREMENTAL=true"; run p2 $BASE CARGO_BUILD_INCREMENTAL=true
echo "P3 CARGO_PROFILE_RELEASE_INCREMENTAL=true"; run p3 $BASE CARGO_PROFILE_RELEASE_INCREMENTAL=true
mv $A/.cargo/config.toml.off $A/.cargo/config.toml
echo "P4 [build] incremental = true (+ profile table, rustflags, target-dir) in .cargo/config.toml above the target root, clean environment"; run p4 $BASE
mv $A/.cargo/config.toml $A/.cargo/config.toml.off
printf '[build]\nincremental = true\n' > $A/.cargo/config.toml
echo "P5 ONLY [build] incremental = true above the target root"; run p5 $BASE
mv $A/.cargo/config.toml $A/.cargo/config.toml.off2
echo "P6 CARGO_HOME config.toml with [build] incremental = true (root B's CARGO_HOME), clean environment"; run p6 $BASE CARGO_HOME=$B/ch
printf '[env]\nCARGO_INCREMENTAL = "1"\nCARGO_BUILD_INCREMENTAL = "true"\n[build]\nincremental = true\n' > $A/.cargo/config.toml
echo "P7 config [env] table setting CARGO_INCREMENTAL/CARGO_BUILD_INCREMENTAL plus [build] incremental"; run p7 $BASE
rm $A/.cargo/config.toml
echo "P8 CARGO_INCREMENTAL=1 under Python 3.15"; rm -f $D/p8; env -u CARGO_HOME -u CARGO_TARGET_DIR TMPDIR=$A/tmp PYTHONPATH=$A/language PRIMORDIAL_CARGO_TARGET_DIR=$A/tgt/target CARGO_INCREMENTAL=1 $PY315 -m primordial compile tiny.prm --output $D/p8 --json --no-notices > $D/p8.json 2> $D/p8.err; echo "p8 exit=$? $($PY -c "import json;d=json.load(open('$D/p8.json'));print(d['binary_sha256'][:16], d['cleared_environment'])")"
echo "P9 case variant Cargo_Incremental=1 (not a Cargo variable; expect: not cleared, hash unchanged)"; run p9 $BASE Cargo_Incremental=1
echo "P10 CARGO_INCREMENTAL=1 CARGO_BUILD_INCREMENTAL=true CARGO_PROFILE_RELEASE_INCREMENTAL=true together"; run p10 $BASE CARGO_INCREMENTAL=1 CARGO_BUILD_INCREMENTAL=true CARGO_PROFILE_RELEASE_INCREMENTAL=true
echo "release/incremental entries now: $(ls $A/tgt/target/release/incremental | wc -l | tr -d ' ')"
echo "P11 negative control: the same Cargo build run by hand WITHOUT the backend's clearing and without --config build.incremental=false, CARGO_INCREMENTAL=1 (detection power of this probe)"
STAGE=$A/tgt/target/program-build
FLAGS=$($PY -c "
import json; d=json.load(open('$D/p0.json'))
import sys; sys.path.insert(0,'$A/language')
from primordial import native_backend as nb
from pathlib import Path
remap=nb.path_remap(Path('$A/language/primordial/native_src'), Path('$STAGE'))
print('\x1f'.join('--remap-path-prefix='+s+'='+m for s,m in remap.items()))")
PROF=($($PY -c "
import sys; sys.path.insert(0,'$A/language')
from primordial import native_backend as nb; print(' '.join(nb.release_profile_config()))"))
(cd $STAGE && env -u CARGO_HOME CARGO_INCREMENTAL=1 CARGO_ENCODED_RUSTFLAGS="$FLAGS" cargo build --offline --locked --release --manifest-path $STAGE/Cargo.toml --target-dir $A/tgt/target $PROF > $D/p11.cargo.log 2>&1); echo "cargo exit=$?"
echo "p11 by-hand incremental binary hash: $(shasum -a 256 $A/tgt/target/release/primordial-program | cut -c1-16)   release/incremental entries now: $(ls $A/tgt/target/release/incremental | wc -l | tr -d ' ')"
echo "P12 backend compile again after the by-hand incremental build poisoned the target (control must return)"; run p12 $BASE
echo "P13 restore root A config for the record"; mv $A/.cargo/config.toml.off $A/.cargo/config.toml; rm -f $A/.cargo/config.toml.off2
echo "hashes:"; shasum -a 256 $D/p0 $D/p1 $D/p2 $D/p3 $D/p4 $D/p5 $D/p6 $D/p7 $D/p8 $D/p9 $D/p10 $D/p12 $A/tiny $B/out/tiny | awk '{print substr($1,1,16), $2}'
echo "p0 runs:"; $D/p0 --json; echo; echo "errs:"; cat $D/p*.err | head -5
