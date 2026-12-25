#!/bin/zsh
# Build the complete/paused/error stores with the shipped apps through the real CLI.
# Usage: build_apps_store.sh <store-path> <log-path>
set -u
REPO=${0:A:h:h:h:h:h}  # repository root
PY=$HOME/.local/bin/python3.11
export PYTHONPATH=$REPO/language
export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
STORE=$1; LOG=$2
APPS=$REPO/language/apps; FX=$APPS/fixtures
CAPS=(--capabilities $FX/capabilities.json)
cli() { echo "\$ primordial $*" | sed "s#$HOME#~#g" >> $LOG; $PY -m primordial "$@" >> $LOG 2>&1; echo "exit=$?" >> $LOG; }
: > $LOG
cd $REPO
# add-1 twice: paused, then complete (stock 12, version 1)
cli run $APPS/inventory.prm --input-file $FX/inventory-add.json --store $STORE --run-id add-1 $CAPS --json
cli run $APPS/inventory.prm --input-file $FX/inventory-add.json --store $STORE --run-id add-1 $CAPS --json
# reserve-1 twice: stock 7, version 2
cli run $APPS/inventory.prm --input-file $FX/inventory-reserve.json --store $STORE --run-id reserve-1 $CAPS --json
cli run $APPS/inventory.prm --input-file $FX/inventory-reserve.json --store $STORE --run-id reserve-1 $CAPS --json
# err-1: Reserve 100 with expected 2 -> Outcome Err "insufficient stock" (complete, program-level error)
cli run $APPS/inventory.prm --inputs '{"key":"warehouse","expected":2,"request":{"$type":"inventory::Request","tag":"Reserve","values":[100]}}' --store $STORE --run-id err-1 $CAPS --json
# bad-1: Text where I64 expected -> E_INPUT_TYPE before any call (error run)
cli run $APPS/inventory.prm --inputs '{"key":"warehouse","expected":"two","request":{"$type":"inventory::Request","tag":"Read","values":[]}}' --store $STORE --run-id bad-1 $CAPS --json
# pause-1: Add 3 with expected 2 -> commits stock 10 version 3 and pauses (left paused)
cli run $APPS/inventory.prm --inputs '{"key":"warehouse","expected":2,"request":{"$type":"inventory::Request","tag":"Add","values":[3]}}' --store $STORE --run-id pause-1 $CAPS --json
# read-1: Read with expected 3 -> complete Ok Snapshot{stock 10, version 3, operation read}
cli run $APPS/inventory.prm --inputs '{"key":"warehouse","expected":3,"request":{"$type":"inventory::Request","tag":"Read","values":[]}}' --store $STORE --run-id read-1 $CAPS --json
# worker: enqueue then three invocations of the worker (paused, paused, complete)
cli run $APPS/worker.prm --entry enqueue --input-file $FX/enqueue.json --store $STORE --run-id enqueue-1 $CAPS --json
cli run $APPS/worker.prm --input-file $FX/worker.json --store $STORE --run-id worker-1 $CAPS --json
cli run $APPS/worker.prm --input-file $FX/worker.json --store $STORE --run-id worker-1 $CAPS --json
cli run $APPS/worker.prm --input-file $FX/worker.json --store $STORE --run-id worker-1 $CAPS --json
# a second queue job left paused in the worker after its first invocation (another paused run)
cli run $APPS/worker.prm --entry enqueue --inputs '{"queue":"jobs","id":"count-1","operation":"count","payload":"alpha beta gamma","expected":1}' --store $STORE --run-id enqueue-2 $CAPS --json
cli run $APPS/worker.prm --inputs '{"queue":"jobs","expected":2}' --store $STORE --run-id worker-2 $CAPS --json
