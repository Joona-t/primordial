#!/bin/sh
# VAL-F-REPRO adversarial: RUSTFLAGS in the operator's environment. Cargo lets the RUSTFLAGS env var take precedence over
# build.rustflags from --config, which would drop the --remap-path-prefix flags and make two roots disagree.
set -u
S=/private/tmp/fgates_revalidation_r1; PY=~/.local/bin/python3.11; R1=$S/root-one/language
echo "== baseline hash"; shasum -a 256 $S/root-one/indexer-native
echo "== RUSTFLAGS='--cap-lints=warn' (codegen-neutral) set in the environment, root-one, own target dir"
rm -f $S/root-one/rustflags-out
( cd $R1 && env -u PYTHONPATH PYTHONPATH=$R1 PRIMORDIAL_CARGO_TARGET_DIR=$S/root-one/target RUSTFLAGS='--cap-lints=warn' $PY -m primordial compile apps/indexer.prm --output $S/root-one/rustflags-out --json | head -c 1200 ); echo; echo "exit=$?"
shasum -a 256 $S/root-one/rustflags-out 2>&1
echo "-- absolute path prefixes embedded (grouped):"; strings -n 8 $S/root-one/rustflags-out 2>/dev/null | grep -o '^/[A-Za-z0-9_.-]*/[A-Za-z0-9_.-]*' | sort | uniq -c | sort -rn | head -8
echo "-- occurrences of the root path and of the registry's real path:"; strings -n 8 $S/root-one/rustflags-out 2>/dev/null | grep -c "fgates_revalidation_r1"; strings -n 8 $S/root-one/rustflags-out 2>/dev/null | grep -c "/.cargo/registry"
echo "== the same with RUSTFLAGS set to the empty string"
rm -f $S/root-one/rustflags-empty-out
( cd $R1 && env -u PYTHONPATH PYTHONPATH=$R1 PRIMORDIAL_CARGO_TARGET_DIR=$S/root-one/target RUSTFLAGS='' $PY -m primordial compile apps/indexer.prm --output $S/root-one/rustflags-empty-out --json | head -c 300 ); echo; echo "exit=$?"
shasum -a 256 $S/root-one/rustflags-empty-out 2>&1; strings -n 8 $S/root-one/rustflags-empty-out 2>/dev/null | grep -c "fgates_revalidation_r1"
echo "== CARGO_BUILD_RUSTFLAGS='--cap-lints=warn' (lower precedence than --config? cargo doc: CARGO_BUILD_RUSTFLAGS env beats config file; --config is a CLI config)"
rm -f $S/root-one/cbr-out
( cd $R1 && env -u PYTHONPATH PYTHONPATH=$R1 PRIMORDIAL_CARGO_TARGET_DIR=$S/root-one/target CARGO_BUILD_RUSTFLAGS='--cap-lints=warn' $PY -m primordial compile apps/indexer.prm --output $S/root-one/cbr-out --json | head -c 300 ); echo; echo "exit=$?"
shasum -a 256 $S/root-one/cbr-out 2>&1; strings -n 8 $S/root-one/cbr-out 2>/dev/null | grep -c "fgates_revalidation_r1"
echo "== control: no RUSTFLAGS, same target dir again -> baseline hash expected"
rm -f $S/root-one/control-out
( cd $R1 && env -u PYTHONPATH PYTHONPATH=$R1 PRIMORDIAL_CARGO_TARGET_DIR=$S/root-one/target $PY -m primordial compile apps/indexer.prm --output $S/root-one/control-out --json | head -c 200 ); echo; shasum -a 256 $S/root-one/control-out $S/root-one/indexer-native
