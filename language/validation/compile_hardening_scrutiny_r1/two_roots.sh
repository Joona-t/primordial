#!/bin/zsh
# Two clean roots, different cwd/TMPDIR/CARGO_HOME/target, remap-defeating rustc flag variables in each.
set -u
S=/private/tmp/compile_hardening_scrutiny_r1
PY=~/.local/bin/python3.11
SRC=~/Documents/primordial/language
A=$S/rootA
B=$S/deeper/other/rootB
rm -rf $A $B
mkdir -p $A/tmp $B/tmp $B/work $B/out
echo "snapshot at $(date -u +%FT%TZ)"
rsync -a --exclude target --exclude __pycache__ --exclude validation --exclude reports --exclude live-trials --exclude '*.sqlite*' --exclude '.pytest_cache' --exclude '.mypy_cache' $SRC/ $A/language/
cp -R $A/language $B/language
echo "language tree hash A: $(cd $A/language && find . -type f | LC_ALL=C sort | xargs shasum -a 256 | shasum -a 256)"
echo "language tree hash B: $(cd $B/language && find . -type f | LC_ALL=C sort | xargs shasum -a 256 | shasum -a 256)"
echo "copying cargo registry to root B CARGO_HOME"
mkdir -p $B/cargo-home && cp -R $HOME/.cargo/registry $B/cargo-home/registry
du -sh $B/cargo-home
ENC_B=$(printf -- '-Copt-level=2\x1f-Cdebuginfo=2')

echo; echo "== ROOT A: cwd $A, relative paths, default CARGO_HOME, own target, TMPDIR $A/tmp"
echo "   RUSTFLAGS='--cap-lints=warn -Cdebuginfo=2' CARGO_BUILD_RUSTFLAGS='-Copt-level=1' CARGO_ENCODED_RUSTFLAGS='-Cdebuginfo=2'"
cd $A
time env -u CARGO_HOME TMPDIR=$A/tmp PYTHONPATH=$A/language PRIMORDIAL_CARGO_TARGET_DIR=$A/target \
  RUSTFLAGS='--cap-lints=warn -Cdebuginfo=2' CARGO_BUILD_RUSTFLAGS='-Copt-level=1' CARGO_ENCODED_RUSTFLAGS='-Cdebuginfo=2' \
  $PY -m primordial package --source language --output dist --json > $S/A-package.json; echo "package exit=$?"
time env -u CARGO_HOME TMPDIR=$A/tmp PYTHONPATH=$A/language PRIMORDIAL_CARGO_TARGET_DIR=$A/target \
  RUSTFLAGS='--cap-lints=warn -Cdebuginfo=2' CARGO_BUILD_RUSTFLAGS='-Copt-level=1' CARGO_ENCODED_RUSTFLAGS='-Cdebuginfo=2' \
  $PY -m primordial compile language/apps/indexer.prm --output indexer --json > $S/A-compile.json; echo "compile exit=$?"

echo; echo "== ROOT B: cwd $B/work, absolute paths, CARGO_HOME=$B/cargo-home, own target, TMPDIR $B/tmp"
echo "   RUSTFLAGS='-Cdebuginfo=1' CARGO_BUILD_RUSTFLAGS='--cap-lints=allow' CARGO_ENCODED_RUSTFLAGS='-Copt-level=2<US>-Cdebuginfo=2' CARGO_TARGET_AARCH64_APPLE_DARWIN_RUSTFLAGS='-Cdebuginfo=2'"
cd $B/work
time env CARGO_HOME=$B/cargo-home TMPDIR=$B/tmp PYTHONPATH=$B/language PRIMORDIAL_CARGO_TARGET_DIR=$B/target \
  RUSTFLAGS='-Cdebuginfo=1' CARGO_BUILD_RUSTFLAGS='--cap-lints=allow' CARGO_ENCODED_RUSTFLAGS="$ENC_B" CARGO_TARGET_AARCH64_APPLE_DARWIN_RUSTFLAGS='-Cdebuginfo=2' \
  $PY -m primordial package --source $B/language --output $B/out/dist --json > $S/B-package.json; echo "package exit=$?"
time env CARGO_HOME=$B/cargo-home TMPDIR=$B/tmp PYTHONPATH=$B/language PRIMORDIAL_CARGO_TARGET_DIR=$B/target \
  RUSTFLAGS='-Cdebuginfo=1' CARGO_BUILD_RUSTFLAGS='--cap-lints=allow' CARGO_ENCODED_RUSTFLAGS="$ENC_B" CARGO_TARGET_AARCH64_APPLE_DARWIN_RUSTFLAGS='-Cdebuginfo=2' \
  $PY -m primordial compile $B/language/apps/indexer.prm --output $B/out/indexer --json > $S/B-compile.json; echo "compile exit=$?"
echo "done at $(date -u +%FT%TZ)"; df -h /private/tmp | tail -1
