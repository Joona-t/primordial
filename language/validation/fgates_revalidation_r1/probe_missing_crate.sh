#!/bin/sh
# VAL-F-REPRO: a pinned crate (ahash 0.8.12) really removed from the CARGO_HOME copy's src and cache.
# 3a: root-two's existing target dir (holds compiled artifacts from the good build). 3b: a fresh target dir.
set -u
S=/private/tmp/fgates_revalidation_r1; PY=~/.local/bin/python3.11; R2=$S/root-two/language
rm -rf "${S:?}"/cargo-home-two/registry/src/*/ahash-0.8.12 "${S:?}"/cargo-home-two/registry/cache/*/ahash-0.8.12.crate
ls -d $S/cargo-home-two/registry/src/*/ahash-0.8.12 $S/cargo-home-two/registry/cache/*/ahash-0.8.12.crate 2>&1
echo "== 3a. existing target dir (stale compiled artifacts present)"
rm -f $S/root-two/missing-crate-out
( cd $S && env -u PYTHONPATH PYTHONPATH=$R2 PRIMORDIAL_CARGO_TARGET_DIR=$S/root-two/target CARGO_HOME=$S/cargo-home-two $PY -m primordial compile $R2/apps/indexer.prm --output $S/root-two/missing-crate-out --json | head -c 700 ); echo; echo "exit=$?"
ls -la $S/root-two/missing-crate-out 2>&1
echo "== 3b. fresh target dir"
rm -rf "${S:?}"/target-fresh; mkdir -p $S/target-fresh; rm -f $S/root-two/missing-crate-out2
( cd $S && env -u PYTHONPATH PYTHONPATH=$R2 PRIMORDIAL_CARGO_TARGET_DIR=$S/target-fresh CARGO_HOME=$S/cargo-home-two $PY -m primordial compile $R2/apps/indexer.prm --output $S/root-two/missing-crate-out2 --json | head -c 700 ); echo; echo "exit=$?"
ls -la $S/root-two/missing-crate-out2 2>&1
echo "== restore the crate into the copy and confirm the build works again with the fresh target dir"
cp -R ~/.cargo/registry/src/*/ahash-0.8.12 $S/cargo-home-two/registry/src/index.crates.io-1949cf8c6b5b557f/ && cp ~/.cargo/registry/cache/*/ahash-0.8.12.crate $S/cargo-home-two/registry/cache/index.crates.io-1949cf8c6b5b557f/
( cd $S && env -u PYTHONPATH PYTHONPATH=$R2 PRIMORDIAL_CARGO_TARGET_DIR=$S/target-fresh CARGO_HOME=$S/cargo-home-two $PY -m primordial compile $R2/apps/indexer.prm --output $S/root-two/missing-crate-out2 --json | head -c 300 ); echo; echo "exit=$?"
shasum -a 256 $S/root-two/missing-crate-out2 $S/root-one/indexer-native
