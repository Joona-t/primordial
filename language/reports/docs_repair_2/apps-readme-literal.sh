set -eu
PY=~/.local/bin/python3.11
echo "## setup+locks run 1"
export PYTHONPATH=language
mkdir -p language/out
$PY -m primordial lock language/apps/inventory.prm --output language/out/inventory.lock
$PY -m primordial lock language/apps/worker.prm --output language/out/worker.lock

echo "## indexer run 1"
$PY -m primordial run language/apps/indexer.prm \
  --input-file language/apps/fixtures/index.json --json

echo "## add-1 run 1"
$PY -m primordial run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-add.json \
  --store language/out/inventory.sqlite --run-id add-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json

echo "## add-1 run 2"
$PY -m primordial run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-add.json \
  --store language/out/inventory.sqlite --run-id add-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json

echo "## add-1 run 3"
$PY -m primordial run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-add.json \
  --store language/out/inventory.sqlite --run-id add-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json

echo "## reserve-1 run 1"
$PY -m primordial run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-reserve.json \
  --store language/out/inventory.sqlite --run-id reserve-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json

echo "## reserve-1 run 2"
$PY -m primordial run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-reserve.json \
  --store language/out/inventory.sqlite --run-id reserve-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json

echo "## read-1 run 1"
$PY -m primordial run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-read.json \
  --store language/out/inventory.sqlite --run-id read-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json

echo "## enqueue-1 run 1"
$PY -m primordial run language/apps/worker.prm --entry enqueue \
  --input-file language/apps/fixtures/enqueue.json \
  --store language/out/worker.sqlite --run-id enqueue-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/worker.lock --json

echo "## worker-1 run 1"
$PY -m primordial run language/apps/worker.prm \
  --input-file language/apps/fixtures/worker.json \
  --store language/out/worker.sqlite --run-id worker-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/worker.lock --json

echo "## worker-1 run 2"
$PY -m primordial run language/apps/worker.prm \
  --input-file language/apps/fixtures/worker.json \
  --store language/out/worker.sqlite --run-id worker-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/worker.lock --json

echo "## worker-1 run 3"
$PY -m primordial run language/apps/worker.prm \
  --input-file language/apps/fixtures/worker.json \
  --store language/out/worker.sqlite --run-id worker-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/worker.lock --json

