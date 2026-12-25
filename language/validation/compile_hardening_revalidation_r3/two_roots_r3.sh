#!/bin/zsh
# Revalidation round 3, lane compile_hardening_revalidation_r3: two clean roots.
# Different cwd / TMPDIR / CARGO_HOME / target per root. In each root RUSTFLAGS, CARGO_BUILD_RUSTFLAGS,
# CARGO_ENCODED_RUSTFLAGS, CARGO_INCREMENTAL, CARGO_BUILD_INCREMENTAL, CARGO_BUILD_TARGET and
# CARGO_PROFILE_RELEASE_* carry DIFFERENT values (rival --remap-path-prefix markers; root A's
# CARGO_BUILD_TARGET is a FOREIGN triple that would fail the build if it reached Cargo), plus a cwd
# .cargo/config.toml with [build] and [profile.release] tables (A: cwd is also an ancestor of the target
# root; B: cwd config, a second config above the target root and a third in CARGO_HOME).
set -u
R=/private/tmp/compile_hardening_revalidation_r3
PY=$HOME/.local/bin/python3.11
SRC=$HOME/Documents/primordial/language
A=$R/rootA
B=$R/x/y/z/rootB
rm -rf $A $B
mkdir -p $A/tmp $A/tgt $A/.cargo $B/tmp $B/work/.cargo $B/.cargo $B/out $B/ch
echo "snapshot at $(date -u +%FT%TZ)"
rsync -a --exclude target --exclude __pycache__ --exclude validation --exclude reports --exclude live-trials --exclude out --exclude '*.sqlite*' --exclude '.pytest_cache' $SRC/ $A/language/
cp -R $A/language $B/language
echo "language tree hash A: $(cd $A/language && find . -type f | LC_ALL=C sort | xargs shasum -a 256 | shasum -a 256)"
echo "language tree hash B: $(cd $B/language && find . -type f | LC_ALL=C sort | xargs shasum -a 256 | shasum -a 256)"
echo "runtime sources (native_src) hash A: $(cd $A/language/primordial/native_src && find . -type f -not -path './target/*' | LC_ALL=C sort | xargs shasum -a 256 | shasum -a 256)"
echo "copying cargo registry to root B CARGO_HOME"
cp -R $HOME/.cargo/registry $B/ch/registry; du -sh $B/ch
printf 'module main;\ntask main()->I64 effects[]{return 6*7;}\n' > $A/tiny.prm; cp $A/tiny.prm $B/work/tiny.prm
# Root A config: cwd AND ancestor of the target root (Cargo runs from <target>/program-build).
cat > $A/.cargo/config.toml <<CFG
[build]
incremental = true
rustflags = ["-Cdebuginfo=2", "--remap-path-prefix=$A=/CFGA_LEAK"]
target-dir = "$A/decoy-target"
[target.aarch64-apple-darwin]
rustflags = ["-Copt-level=1", "--remap-path-prefix=$A=/TCFGA_LEAK"]
[profile.release]
opt-level = 0
debug = 2
incremental = true
lto = "fat"
codegen-units = 1
panic = "abort"
strip = "none"
CFG
# Root B: cwd config (not an ancestor of the target), config above the target root, CARGO_HOME config.
cat > $B/work/.cargo/config.toml <<'CFG'
[build]
incremental = true
[profile.release]
opt-level = 1
debug = true
CFG
cat > $B/.cargo/config.toml <<CFG
[build]
incremental = true
rustflags = ["--remap-path-prefix=$B=/CFGB_LEAK"]
[profile.release]
codegen-units = 1
strip = "symbols"
incremental = true
CFG
cat > $B/ch/config.toml <<CFG
[build]
incremental = true
rustflags = ["-Cdebuginfo=1", "--cap-lints=allow", "--remap-path-prefix=$B=/CHB_LEAK"]
[profile.release]
opt-level = 2
debug = 1
lto = "thin"
codegen-units = 2
overflow-checks = true
incremental = true
CFG
ENC_A=$(printf -- '-Copt-level=0\x1f--remap-path-prefix=%s=/ENCA_LEAK' "$A")
ENC_B=$(printf -- '-Cdebuginfo=2\x1f--remap-path-prefix=%s=/ENCB_LEAK' "$B")
A_ENV=(env -u CARGO_HOME -u CARGO_TARGET_DIR TMPDIR=$A/tmp PYTHONPATH=$A/language PRIMORDIAL_CARGO_TARGET_DIR=$A/tgt/target
  RUSTFLAGS="-Cdebuginfo=2 --remap-path-prefix=$A=/RFA_LEAK -Copt-level=1" CARGO_BUILD_RUSTFLAGS="-Cdebuginfo=1 --remap-path-prefix=$A=/BRFA_LEAK" CARGO_ENCODED_RUSTFLAGS="$ENC_A"
  CARGO_INCREMENTAL=1 CARGO_BUILD_INCREMENTAL=false CARGO_BUILD_TARGET=x86_64-unknown-linux-gnu
  CARGO_PROFILE_RELEASE_OPT_LEVEL=0 CARGO_PROFILE_RELEASE_DEBUG=2 CARGO_PROFILE_RELEASE_INCREMENTAL=true CARGO_PROFILE_RELEASE_LTO=fat)
B_ENV=(env -u CARGO_TARGET_DIR CARGO_HOME=$B/ch TMPDIR=$B/tmp PYTHONPATH=$B/language PRIMORDIAL_CARGO_TARGET_DIR=$B/tgt
  RUSTFLAGS="-Copt-level=2 --remap-path-prefix=$B=/RFB_LEAK" CARGO_BUILD_RUSTFLAGS="--cap-lints=allow --remap-path-prefix=$B=/BRFB_LEAK" CARGO_ENCODED_RUSTFLAGS="$ENC_B" CARGO_TARGET_AARCH64_APPLE_DARWIN_RUSTFLAGS="-Cdebuginfo=2 --remap-path-prefix=$B=/TRFB_LEAK"
  CARGO_INCREMENTAL=0 CARGO_BUILD_INCREMENTAL=true CARGO_BUILD_TARGET=aarch64-apple-darwin
  CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1 CARGO_PROFILE_RELEASE_PANIC=abort CARGO_PROFILE_RELEASE_STRIP=symbols CARGO_PROFILE_RELEASE_OVERFLOW_CHECKS=true)

echo; echo "== ROOT A: cwd $A (own .cargo/config.toml, also ancestor of target $A/tgt/target), relative paths, no CARGO_HOME, TMPDIR $A/tmp"
echo "   env: RUSTFLAGS CARGO_BUILD_RUSTFLAGS CARGO_ENCODED_RUSTFLAGS (rival remap markers) CARGO_INCREMENTAL=1 CARGO_BUILD_INCREMENTAL=false CARGO_BUILD_TARGET=x86_64-unknown-linux-gnu (foreign) CARGO_PROFILE_RELEASE_{OPT_LEVEL=0,DEBUG=2,INCREMENTAL=true,LTO=fat}"
cd $A
time $A_ENV $PY -m primordial package --source language --output dist --json > $R/A-package.json 2> $R/A-package.err; echo "package exit=$?"
time $A_ENV $PY -m primordial compile language/apps/indexer.prm --output indexer --json > $R/A-compile.json 2> $R/A-compile.err; echo "compile exit=$?"
time $A_ENV $PY -m primordial compile tiny.prm --output tiny --json > $R/A-tiny.json 2> $R/A-tiny.err; echo "tiny compile exit=$?"
echo "A target listing:"; ls $A/tgt/target; ls -d $A/decoy-target 2>/dev/null || echo "(no decoy-target: config [build] target-dir did not win over --target-dir)"
echo "A release/incremental entries: $(ls $A/tgt/target/release/incremental 2>/dev/null | wc -l | tr -d ' ')"

echo; echo "== ROOT B: cwd $B/work (own .cargo/config.toml), absolute paths, CARGO_HOME=$B/ch (config.toml), config above target at $B/.cargo, target $B/tgt, TMPDIR $B/tmp"
echo "   env: RUSTFLAGS CARGO_BUILD_RUSTFLAGS CARGO_ENCODED_RUSTFLAGS CARGO_TARGET_AARCH64_APPLE_DARWIN_RUSTFLAGS (markers) CARGO_INCREMENTAL=0 CARGO_BUILD_INCREMENTAL=true CARGO_BUILD_TARGET=aarch64-apple-darwin CARGO_PROFILE_RELEASE_{CODEGEN_UNITS=1,PANIC=abort,STRIP=symbols,OVERFLOW_CHECKS=true}"
cd $B/work
time $B_ENV $PY -m primordial package --source $B/language --output $B/out/dist --json > $R/B-package.json 2> $R/B-package.err; echo "package exit=$?"
time $B_ENV $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/indexer --json > $R/B-compile.json 2> $R/B-compile.err; echo "compile exit=$?"
time $B_ENV $PY -m primordial compile $B/work/tiny.prm --output $B/out/tiny --json > $R/B-tiny.json 2> $R/B-tiny.err; echo "tiny compile exit=$?"
echo "B target listing:"; ls $B/tgt; ls -d $B/tgt/aarch64-apple-darwin 2>/dev/null || echo "(no aarch64-apple-darwin dir in B target: CARGO_BUILD_TARGET was cleared)"
echo "B release/incremental entries: $(ls $B/tgt/release/incremental 2>/dev/null | wc -l | tr -d ' ')"
echo "done at $(date -u +%FT%TZ)"; df -h /private/tmp | tail -1; du -sh $A/tgt/target $B/tgt
