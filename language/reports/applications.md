# Applications implementation receipt — 2026-10-26

## Summary

Implemented all three assigned reference-language applications: local document indexer,
versioned inventory service, and resumable mailbox worker. Business computation is in
Primordial source. The Python harness invokes the language and supplies independent
expected results, synthetic fixtures and fault injection. Independent validation remains
pending; this receipt does not certify the complete roadmap.

## Implemented

- **VAL-B-APP-INDEXER:** variable typed document/edit/query inputs; deterministic exact
  term postings; upsert/delete; nonempty unique initial IDs; invalid edit outcomes;
  case-sensitive Unicode-preserving ASCII-whitespace tokenization and deduplication.
  Fresh CLI processes reproduce the same full JSON result. Empty inputs and 256
  documents are checked. Divide/conquer bounds recursion depth; quadratic work is
  explicitly disclosed rather than presented as a fast search engine.
- **VAL-B-APP-SERVICE:** typed Read/Add/Reserve requests over host-scoped durable keys;
  positive quantities, insufficient stock and checked overflow; version read before
  data and recheck after data; conditional write against supplied version. Actual
  competing subprocesses both observe version zero and exactly one commits. A separate
  interleaving probe changes data between reads and is rejected. Checkpoint/replay and
  process death before/after state commit preserve exactly one local write.
- **VAL-B-APP-WORKER:** typed enqueue/main/version entries, bounded named mailbox,
  evidence-bearing job envelope and sum/count computation, explicit accepted/rejected
  receipts, source/output/local publication handles. Repeated IDs deduplicate, changed
  evidence conflicts, and capacity/version failures remain visible. Actual subprocess
  death before/after receive and publish commits resumes to one consumed message and
  one local outbox row. Invalid numeric/envelope payloads publish rejected results;
  corrupt source evidence stops replay before publication. A 2,048-element sum exercises
  logarithmic recursion. Changed replay inputs fail instead of changing the job.

No core, runtime, central CLI, foreign interface or editor source was changed by this task.

## Left Undone

No assigned application behavior is knowingly omitted. These are reference-executor
applications with public runnable commands, not native binary evidence. Native parity,
Rust performance comparison, live provider results and formal proofs remain separate
roadmap gates. The service is one CLI JSON request per invocation, not an HTTP daemon.
The indexer operates on supplied local documents, not web crawling. Worker publication
is a local SQLite outbox, not an exactly-once remote action.

The worker returns an auditable source/output pair plus journal, but `remember(output)`
creates a root artifact: it does not assert a stored derivation edge. Public helper entry
points are not an independent authorization boundary. Capabilities and trusted source
remain the host boundary. Replaying a run returns that run's original response; each
new logical request/observation needs a fresh run ID.

## Files Changed

- `language/apps/apputil.prm`: shared pure tokenizer, deduplication and checked sum.
- `language/apps/indexer.prm`, `inventory.prm`, `worker.prm`: complete application logic.
- `language/apps/README.md`: executable walkthroughs, input formats and exact limits.
- `language/apps/fixtures/`: seven synthetic input/capability JSON files.
- `language/apps/benchmark-smoke.json`: correctness-checked reference smoke timings.
- `language/tests/test_applications.py`: 17 methods with independent expected fixtures,
  actual CLI subprocesses, interleavings and crash windows.
- `language/design/applications.md`: preimplementation research/design/test plan.
- `language/reports/applications.md`: this implementation receipt.

## Verification

Commands run from repository root:

```sh
python3.11 -m unittest discover -s language/tests -p test_applications.py -q
python3 -m unittest discover -s language/tests -v
PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q
git diff --check
```

Results: all 17 application methods pass on Python 3.11 in 3.248s; all 130 current
language methods pass on Python 3.15 in 19.832s; all 122 legacy methods pass in 0.118s;
diff whitespace check passes. The first full-suite run had four interop HTTP fixture
failures because the sandbox denied localhost socket binds. No assertion changed;
the authorized repeat with loopback fixtures enabled passed all 130. This preserves
the failed environmental attempt rather than counting it as a pass.

Tests assert exact document/posting/query values, inventory stock/version values,
message consumption counts, journal effect counts, output texts, receipt handles,
replay input identity and explicit diagnostics. Process exits are real `os._exit`
windows, separate from ordinary checkpoint pauses. Expected outputs are authored
independently of application logic. No production computation is precomputed by tests.

Three warm in-process indexer smoke trials measured medians of 0.0261s for 32 documents
and 0.9949s for 256 documents, with exact posting correctness. The JSON artifact records
all samples, CPU times, platform, interpreter and source closure hash. Startup and RSS
are excluded; no Rust baseline or speed claim is made. This is not VAL-C-BENCH evidence.

## Guidance Suggestions

Integration owner can add: “Three runnable Primordial applications now exist under
`language/apps`: document indexer, durable inventory service and resumable worker.
Reference self-tests cover variable input, domain failures, concurrency and actual
process crash/restart. Independent application validation and native parity remain
separate gates.” Shared README/VALIDATION/REMEMBRANCE were intentionally left to their
integration owner during parallel work.

Native/tooling owners should reuse these source files and synthetic JSON fixtures as
a parity corpus. Nominal JSON types are `indexer::Document/Edit`, `inventory::Request`
and their module-qualified results; opaque handles originate only from runtime calls.
Pure CLI outputs use `value`, durable outputs use `result`. All app entry signatures,
effects and checkpoint ordering are present in source and the README. Keep exact
source/import/input/entry identity for resume. Preserve left-to-right sum overflow,
version-before-data ordering, send sequence versus mailbox version distinction, and
the disclosed source/output evidence limitation.
