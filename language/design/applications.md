# Applications — research and implementation plan (2026-10-26)

The checked general core and scoped durable runtime are sufficient without new
syntax or intrinsics. Read ops/decisions/application-readiness.md before this plan.
Applications own their computation in Primordial. Python tests only build typed
fixtures, invoke the actual CLI/runtime, inject crash windows and assert independent
expected results; no host computes production index/service/worker outputs.

## Contracts and choices before implementation

Indexer: pure local JSON document index. Exact case-sensitive tokens separated by
six ASCII whitespace characters; Unicode scalar text/punctuation preserved. Validate
nonempty unique initial document IDs. Ordered edits upsert in place (append if new)
or delete an existing ID; invalid IDs/missing deletes return explicit Outcome errors.
An inverted postings list preserves first term occurrence and document order, with
one posting per term and each document ID once. Exact-term queries preserve request
order. No network/filesystem crawling is claimed. Index/source results are portable
local JSON; unchanged inputs rebuild the same index after process restart.

Inventory service: typed Read/Add/Reserve commands over one host-authorized key,
stock encoded as canonical I64 Text. Read version before data, check requested version,
read data, then recheck version. Writes use expected-version CAS; a concurrent race
at write is a runtime E_VERSION_CONFLICT, not silent retry. Domain failures are
Outcome errors (negative/nonpositive quantity, insufficient stock, invalid stored
value, overflow). Checkpoint after successful write exposes durable restart. Same
run/source/input replays its original response; each new request needs a new run ID.

Worker: typed enqueue and main entries, named bounded mailbox, explicit expected
version. Envelope text is exactly job-id/newline/operation/newline/payload. IDs and
payloads cannot contain newline; operations sum/count. Sum uses comma-separated
signed decimal I64 values (parse_i64 permits -0) and checked left-to-right accumulation; empty payload
sums 0. Count tokenizes with the indexer's whitespace rules. Receive checkpoints
before computation; publish checkpoints after local outbox commit. Invalid payloads
are consumed once and published as explicit error results. Empty mailbox is Outcome
Err. Return original source, output and local receipt handles in an auditable record.
remember(output) creates a root artifact, not a forged derivation edge: the returned
pair and journal record correspondence, without claiming stored DAG lineage.

Range divide/conquer keeps recursion logarithmic in list/document/edit counts. Fuel
may be raised explicitly for large inputs; no unmeasured performance claim. Source
programs never construct opaque handles or choose database/config paths.

## Execution/verification plan

1. Shared pure tokenizer; typed indexer, versioned service, task worker source.
2. Public synthetic JSON fixtures, scoped grants and exact CLI instructions.
3. Independent expected index/postings/query fixtures, updates/deletes/errors,
   Unicode/empty/large inputs and fresh-process deterministic rebuild.
4. Service reads/writes/domain/version errors, checkpoint/resume, changed-input
   rejection, actual competing CAS and process-death before/after write commit.
5. Worker enqueue/dedup/conflict/backpressure, success/invalid/empty jobs, exact
   receive/publication counts, paused resume, process-death at transaction windows
   and evidence corruption rejection before publication.
6. Run focused application tests, full language suite and original 122 regressions;
   report timings as smoke measurements only. No live model or external action.
