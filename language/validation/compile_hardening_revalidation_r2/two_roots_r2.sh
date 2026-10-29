#!/bin/zsh
# Revalidation round 2: two clean roots, different cwd/TMPDIR/CARGO_HOME/target; in each root RUSTFLAGS,
# CARGO_BUILD_RUSTFLAGS and CARGO_ENCODED_RUSTFLAGS carry DIFFERENT remap-defeating values (a rival
# --remap-path-prefix with a marker string plus -Cdebuginfo=2), profile overrides in variables and config files,
# and root B additionally carries CARGO_BUILD_TARGET=<host triple> (the D10 trigger) and a 4th spelling.
set -u
R=/private/tmp/compile_hardening_scrutiny_r1/revalidation_r2
PY=$HOME/.local/bin/python3.11
SRC=$HOME/Documents/primordial/language
A=$R/rootA
B=$R/deep/er/rootB
rm -rf $A $B
mkdir -p $A/tmp $A/build $A/.cargo $B/tmp $B/work/.cargo $B/out $B/cargo-home
echo "snapshot at $(date -u +%FT%TZ)"
rsync -a --exclude target --exclude __pycache__ --exclude validation --exclude reports --exclude live-trials --exclude '*.sqlite*' --exclude '.pytest_cache' --exclude '.mypy_cache' $SRC/ $A/language/
cp -R $A/language $B/language
echo "language tree hash A: $(cd $A/language && find . -type f | LC_ALL=C sort | xargs shasum -a 256 | shasum -a 256)"
echo "language tree hash B: $(cd $B/language && find . -type f | LC_ALL=C sort | xargs shasum -a 256 | shasum -a 256)"
echo "runtime sources (native_src) hash A: $(cd $A/language/primordial/native_src && find . -type f -not -path './target/*' | LC_ALL=C sort | xargs shasum -a 256 | shasum -a 256)"
echo "copying cargo registry to root B CARGO_HOME"
cp -R $HOME/.cargo/registry $B/cargo-home/registry; du -sh $B/cargo-home
printf 'module main;\ntask main()->I64 effects[]{return 41+1;}\n' > $A/tiny.prm; cp $A/tiny.prm $B/work/tiny.prm
cat > $A/.cargo/config.toml <<CFG
[build]
rustflags = ["-Cdebuginfo=2", "--remap-path-prefix=$A=/CFGA_LEAK"]
[target.aarch64-apple-darwin]
rustflags = ["-Cdebuginfo=2"]
[profile.release]
opt-level = 1
debug = 2
lto = true
codegen-units = 1
panic = "abort"
strip = "none"
split-debuginfo = "packed"
CFG
cat > $B/work/.cargo/config.toml <<'CFG'
[profile.release]
opt-level = 0
debug = true
CFG
cat > $B/cargo-home/config.toml <<CFG
[build]
rustflags = ["-Cdebuginfo=2", "--cap-lints=allow", "--remap-path-prefix=$B=/CFGB_LEAK"]
[profile.release]
opt-level = 1
debug = 1
lto = "thin"
codegen-units = 2
strip = "symbols"
overflow-checks = true
CFG
ENC_A=$(printf -- '-Cdebuginfo=2\x1f--remap-path-prefix=%s=/ENCA_LEAK' "$A")
ENC_B=$(printf -- '-Copt-level=2\x1f-Cdebuginfo=2\x1f--remap-path-prefix=%s=/ENCB_LEAK' "$B")
A_ENV=(env -u CARGO_HOME TMPDIR=$A/tmp PYTHONPATH=$A/language PRIMORDIAL_CARGO_TARGET_DIR=$A/build/target
  RUSTFLAGS="--cap-lints=warn -Cdebuginfo=2 --remap-path-prefix=$A=/RFA_LEAK" CARGO_BUILD_RUSTFLAGS="-Copt-level=1 --remap-path-prefix=$A=/BRFA_LEAK" CARGO_ENCODED_RUSTFLAGS="$ENC_A"
  CARGO_PROFILE_RELEASE_OPT_LEVEL=1 CARGO_PROFILE_RELEASE_DEBUG=2)
B_ENV=(env CARGO_HOME=$B/cargo-home TMPDIR=$B/tmp PYTHONPATH=$B/language PRIMORDIAL_CARGO_TARGET_DIR=$B/target
  RUSTFLAGS="-Cdebuginfo=1 --remap-path-prefix=$B=/RFB_LEAK" CARGO_BUILD_RUSTFLAGS="--cap-lints=allow --remap-path-prefix=$B=/BRFB_LEAK" CARGO_ENCODED_RUSTFLAGS="$ENC_B" CARGO_TARGET_AARCH64_APPLE_DARWIN_RUSTFLAGS="-Cdebuginfo=2 --remap-path-prefix=$B=/TRFB_LEAK"
  CARGO_PROFILE_RELEASE_LTO=fat CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1 CARGO_PROFILE_RELEASE_PANIC=abort CARGO_BUILD_TARGET=aarch64-apple-darwin)

echo; echo "== ROOT A: cwd $A, relative paths, default CARGO_HOME, target $A/build/target (ancestor $A holds .cargo/config.toml with profile+rustflags), TMPDIR $A/tmp"
echo "   RUSTFLAGS CARGO_BUILD_RUSTFLAGS CARGO_ENCODED_RUSTFLAGS (each with its own rival --remap-path-prefix marker) CARGO_PROFILE_RELEASE_OPT_LEVEL=1 CARGO_PROFILE_RELEASE_DEBUG=2"
cd $A
time $A_ENV $PY -m primordial package --source language --output dist --json > $R/A-package.json; echo "package exit=$?"
time $A_ENV $PY -m primordial compile language/apps/indexer.prm --output indexer --json > $R/A-compile.json 2> $R/A-compile.err; echo "compile exit=$?"
time $A_ENV $PY -m primordial compile tiny.prm --output tiny --json > $R/A-tiny.json 2> $R/A-tiny.err; echo "tiny compile exit=$?"

echo; echo "== ROOT B: cwd $B/work (own .cargo/config.toml profile), absolute paths, CARGO_HOME=$B/cargo-home (config.toml with profile+rustflags+rival remap), target $B/target, TMPDIR $B/tmp"
echo "   RUSTFLAGS CARGO_BUILD_RUSTFLAGS CARGO_ENCODED_RUSTFLAGS CARGO_TARGET_AARCH64_APPLE_DARWIN_RUSTFLAGS (each with a marker) CARGO_PROFILE_RELEASE_LTO=fat CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1 CARGO_PROFILE_RELEASE_PANIC=abort CARGO_BUILD_TARGET=aarch64-apple-darwin"
cd $B/work
time $B_ENV $PY -m primordial package --source $B/language --output $B/out/dist --json > $R/B-package.json; echo "package exit=$?"
time $B_ENV $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/indexer --json > $R/B-compile.json 2> $R/B-compile.err; echo "compile exit=$?"
time $B_ENV $PY -m primordial compile $B/work/tiny.prm --output $B/out/tiny --json > $R/B-tiny.json 2> $R/B-tiny.err; echo "tiny compile exit=$?"
echo "done at $(date -u +%FT%TZ)"; df -h /private/tmp | tail -1; du -sh $A/build/target $B/target
