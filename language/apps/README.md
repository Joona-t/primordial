# Three Primordial applications

These programs contain their own business logic in `.prm` source. Python is the
reference executor and test harness, not a hidden implementation of these applications.
Each program also compiles to a native executable (`python3 -m primordial compile
language/apps/indexer.prm --root language/apps --output PATH`; the README section
"Compile a general program to a native executable" describes the binary's options), and
a binary and the reference CLI resume each other's stores; the walkthroughs below use
the reference CLI. Native performance against the roadmap target is a separate gate
(VALIDATION.md), not established by compiling. Commands below run from the repository
root with Python 3.11+; no model, credentials, network or paid API is needed.

```sh
export PYTHONPATH=language
mkdir -p language/out
python3 -m primordial lock language/apps/inventory.prm --output language/out/inventory.lock
python3 -m primordial lock language/apps/worker.prm --output language/out/worker.lock
```

The two `lock` commands write one lockfile per durable program (`inventory` with
`apputil`, `worker` with `apputil`). Starting a durable run under a run ID that does not
yet exist in the store requires `--lock` with a verified lockfile; without it the first
command of each walkthrough below is refused with `E_LOCK_REQUIRED` and no store is
created. `--output` keeps the two locks apart: both programs live in `apps/`, so the
default path `language/apps/primordial.lock` would be shared and the second `lock`
there is `E_LOCK_EXISTS`. The indexer declares no effects and runs without a store or
lock. Repeat `lock ... --update` after editing a program.

Use fresh database filenames for the first walkthrough. Repeating the same run ID
means resuming/replaying **exactly the same source, imports, entry and input**. Give a
new logical request a new run ID; changing an existing run's input fails E_RUN_MISMATCH.
All examples use local data. Publication means the SQLite outbox, not remote delivery.

`language/apps/fixtures/capabilities.json` is the host grant file the service and
worker below run with. `grants` maps effect names to the resource names they cover:
`state.read`/`state.write` on the state key `warehouse`, `mailbox.read`/`mailbox.send`/
`mailbox.receive` on the mailbox `jobs`, and `store.read`, `store.write` and
`outbox.write` on `default`, the single resource every effect without a key argument
uses. `mailboxes` fixes the capacity of `jobs` at 4 messages; a mailbox operation on a
name without a capacity is refused. The indexer declares no effects and needs no
grants. `--allow store.read,...` is the unscoped alternative (every resource of the
named effects); it cannot be combined with `--capabilities`. The full list of effect
names and the resource rule are in the README section "Durable general programs";
the operations themselves are tabulated in SPEC-v1.md.

## Local document indexer

```sh
python3 -m primordial run language/apps/indexer.prm \
  --input-file language/apps/fixtures/index.json --json
```

The fixture replaces doc-a, deletes doc-b and adds doc-c. The result is
`Outcome<indexer::Index>`: final documents, inverted term postings and query answers.
`green` matches doc-a/doc-c, `blue` matches nothing, `🜂` matches doc-a, and `red`
matches doc-c. Re-run in a new process to rebuild the same deterministic local JSON
index. Change document text, edit list or queries to exercise different computation.

Documents are exact nominal values:

```json
{"$type":"indexer::Document","fields":{"id":"doc-a","text":"red red blue"}}
```

Edits are `Upsert(Document)` or `Delete(Text)` within `indexer::Edit`; see the fixture
for their JSON encoding. Initial IDs must be nonempty/unique. Upsert replaces in place
or appends a new ID; deleting a missing ID is an Outcome error. Edits apply in order;
invalid input returns an error instead of a partial index. Empty documents/lists work.

Token matching is exact and case-sensitive. Separators are ASCII space, tab, newline,
carriage return, vertical tab and form feed. Unicode text and punctuation are preserved;
there is no stemming, case folding or web crawling. Terms retain first-occurrence order,
IDs retain document order, and repeated terms within one document create one posting.
Queries are exact terms, not a query language. The JSON output can be stored locally.

The implementation uses range divide/conquer for logarithmic recursion depth, but
list-based deduplication/index construction can be quadratic. It is a semantic example,
not a claimed high-performance search engine. Larger legitimate inputs may need
`--fuel 5000000`; the example is tested on 256 documents without a linear recursion stack.

## Durable inventory service

This is a local JSON-request service: each CLI invocation processes one request
against persistent state. It is not an HTTP server. The host capabilities fixture
restricts state access to `warehouse`, mailboxes to `jobs`, and permits no model,
network, arbitrary file or process operation.

```sh
python3 -m primordial run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-add.json \
  --store language/out/inventory.sqlite --run-id add-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json
```

Run that command twice: the first commits 12 units and pauses, the second returns
`Snapshot {stock:12, version:1, operation:"add"}`. Further identical invocations replay
that receipt without adding 12 again. Then run the following command twice:

```sh
python3 -m primordial run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-reserve.json \
  --store language/out/inventory.sqlite --run-id reserve-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json
```

It reserves 5 units and returns stock 7/version 2. Read it once:

```sh
python3 -m primordial run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-read.json \
  --store language/out/inventory.sqlite --run-id read-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json
```

Request variants are `Read()`, `Add(I64)` and `Reserve(I64)` in `inventory::Request`.
Positive quantities are required; insufficient stock, overflow, malformed stored
stock and an already-observed stale version return explicit Outcome errors. Unknown
stock starts at 0/version 0. The service reads version before data and rechecks version
afterward; separate reads are **not** an atomic snapshot. A race reaching the actual
conditional write fails with runtime E_VERSION_CONFLICT. No silent retry occurs.

The `version` entry accepts `{"key":"warehouse"}` and returns the observed I64 version.
Use a fresh run ID for each new observation. After a known version-conflict rejection,
a caller may explicitly obtain a fresh version and submit a new request. This is not
permission to retry an uncertain external action. Public helper functions are not a
separate authorization boundary; host code/source and allowed state writes are trusted.

## Resumable task worker

Enqueue the synthetic sum job once:

```sh
python3 -m primordial run language/apps/worker.prm --entry enqueue \
  --input-file language/apps/fixtures/enqueue.json \
  --store language/out/worker.sqlite --run-id enqueue-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/worker.lock --json
```

It returns sequence 0; mailbox version becomes 1. Now run this command **three times**:

```sh
python3 -m primordial run language/apps/worker.prm \
  --input-file language/apps/fixtures/worker.json \
  --store language/out/worker.sqlite --run-id worker-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/worker.lock --json
```

First: consume and checkpoint. Second: calculate 9, publish `sum-1:9` into the local
outbox and checkpoint. Third: return WorkReceipt with job/status/source/output/local
publication handles. Later identical runs replay one receipt and one publication.
Mailbox version is 2 after consumption. The `version` entry accepts `{"queue":"jobs"}`
for a separately journaled observation; a new worker request at version 2 under a new
run ID, with `expected` set to the observed version (`{"queue":"jobs","expected":2}`),
receives Outcome Err E_MAILBOX_EMPTY until another job is sent. Reusing the shipped
`worker.json` (`expected: 1`) for that request is the runtime diagnostic
E_VERSION_CONFLICT "Mailbox version differs from expected version", not an Outcome.

The enqueue entry accepts queue/id/operation/payload/expected. Jobs support `sum`
(comma-separated signed decimal I64, checked left-to-right sum; empty payload=0)
and `count` (ASCII-whitespace token count). Integers accept an optional minus sign,
no spaces/plus sign/leading zeroes except 0; `-0` is accepted as 0 by parse_i64.
IDs are nonempty, at most 128 scalar
characters, and cannot contain newline/CR; payload cannot contain newline because
the durable envelope is exactly `id\noperation\npayload`. The queue stores the job
identity in both message identity and evidence text. Invalid operation/envelope input
rejects before enqueue; malformed numeric payload is consumed and published as a
`rejected` WorkReceipt with explicit error text. Runtime completion does not mean the
application job succeeded: inspect the receipt's status. Empty mailbox is an Outcome.

Identical message ID and identical evidence deduplicate, even after consumption.
Conflicting evidence rejects; expected versions and host-fixed capacity enforce
conflict handling/backpressure. A failed send may leave its earlier remembered input
artifact/journal event; the entire application is not one global database transaction.

**Evidence limit:** source and computed output handles are returned together, and
all uses validate artifact integrity. `remember(computed_text)` creates a new root
artifact; it does not create a stored derivation edge to source. The pair and run
journal are auditable correspondence, not a fabricated DAG lineage or proof of truth.
A corrupt source stops replay before publication. No exactly-once remote delivery
or live-provider behavior is claimed.

## Verification

```sh
python3 -m unittest discover -s language/tests -p 'test_applications.py' -v
```

The tests use independently specified outputs, actual CLI processes, source/module
identity, competing service writers, and `os._exit` before/after state, receive and
publication commits. They inspect exact durable event/action counts. Checkpoints
provide convenient restarts; they do not stand in for those forced-crash probes.
