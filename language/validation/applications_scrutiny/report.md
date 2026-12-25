# Independent application scrutiny — 2026-10-26

**PASS: all three assigned reference-application targets.** No material defect was reproduced in this bounded audit. Business computation is in the actual checked `.prm` application modules; Python was used as reference executor, independent oracle, CLI driver and crash/interleaving fixture. No product, implementation tests, contracts, prior evidence or runtime cursor was edited.

## Targets and prerequisites

| Target | Verdict | Independent current evidence |
|---|---|---|
| VAL-B-APP-INDEXER | PASS | Exact full nominal output compared to a separate simple ordered-map/token oracle for empty, Unicode/punctuation/case, repeated terms, ordered edits and seeded variable inputs, including 257 documents. Invalid IDs, duplicate IDs, missing deletion and an invalid edit after a valid edit return exact errors. Wrong nominal type, Bool-as-Text and extra fields reject E_INPUT_TYPE. Restart produces identical full output; forced E_BUDGET followed by a fresh public invocation rebuilds the correct index. |
| VAL-B-APP-SERVICE | PASS | Fresh public CLI processes apply Read/Add/Reserve with independently calculated stock/version results, checkpoint/resume and no repeated writes. Domain/type/scope/identity failures, malformed stored stock, max-I64 overflow and replay of an old request after later writes are verified. Two distinct gated OS processes both observe v0 before writing; exactly one CAS commits and the other returns E_VERSION_CONFLICT. Controlled version/data interleaving rejects inconsistent observations. Actual process death before/after state commit safely resumes to one state_put event. |
| VAL-B-APP-WORKER | PASS | Public enqueue/worker/versioned mailbox operations execute real `.prm` sum/count logic and return explicit complete/rejected receipts. Exact output, source/output handles, publication receipt, one receive, one outbox row and identical replay are checked. Actual death before/after receive and publication commits preserves one consumption/publication after restart. Empty, malformed envelope/numeric job, overflow, invalid enqueue, typed input, conflicting identity, dedup after consumption and backpressure behave explicitly. Corrupt source after receive and missing ancestor before receive stop publication. |

All three contracts and their direct prerequisite assertions were read and compared byte-for-byte with the authoritative mission copies (`contracts.json`). The core prerequisites FUNCTIONS/DATA/GENERICS/MODULES and runtime REPLAY (including its COMPAT prerequisite) already have independently accepted r2 foundation reports. Those reports were read as earlier evidence, not as proof of modified code: this audit reran the current 130-test shared suite and 122 legacy regressions, and independently exercised the application-relevant type/generic/module and replay paths on the current snapshot. There are no skipped prerequisites or unavailable fixtures counted as passes. Native execution is not an assigned application prerequisite.

## Source scrutiny and independent oracles

- `indexer.prm`: validation, sequential edit composition, tokenization, stable deduplication, postings and query logic are source functions. `apputil.prm` supplies pure tokenizer and range helpers. Oracle uses a separate ordinary ordered mapping and an explicit six-character ASCII whitespace regex; it does not import production application algorithms. NBSP remains part of a token; composed/decomposed Unicode, case and punctuation remain distinct. Upsert retains existing position, delete removes it, and reinsert appends. Exact outputs include documents, postings and repeated/missing query results, not merely counts.
- `inventory.prm`: reads version before data, rechecks version after data, validates canonical nonnegative stock, computes checked mutations in source and commits through expected-version state_put. The host enforces the actual conditional write transaction. The read sequence is accurately documented as non-atomic. Same-run replay returns old recorded observations and response; a new request requires new run identity.
- `worker.prm`: validates enqueue envelope/identity in source; consumes, checkpoints, decodes and computes sum/count, remembers and publishes output, checkpoints, then returns the receipt. Invalid numeric jobs are explicitly rejected application receipts despite runtime completion. `apputil::sum_range` preserves left-to-right accumulation: max,1,-1 and min,-1,1 reject at the overflowing intermediate sum.

No app-specific Python production implementation or new syntax/intrinsic was introduced. Public helper entries are exported language functions, not an independent authority boundary; scope is supplied by host capabilities. The public README gives runnable commands and accurately states reference-only, local JSON/index, local state and local outbox behavior.

## Actual crash, race and failure observations

`process_runner.py` loads unchanged application sources and calls the real runtime with its supported fault hook. At the target transaction boundary it calls `os._exit`, terminating the OS process rather than raising a recoverable exception. Restart uses fresh public CLI processes.

| Window | Persisted state immediately after death | Fresh restart result |
|---|---|---|
| state_put before commit | No stock row | stock23/version1, one state_put event |
| state_put after commit | stock23/version1 | same response, one state_put event |
| mailbox_receive before commit | Message unconsumed; no outbox | one consumed message, one publication |
| mailbox_receive after commit | Message consumed; no outbox | one consumed message, one publication |
| publish before commit | Message consumed; no outbox | one publication of exact job-id:15 |
| publish after commit | Message consumed; one outbox row | same publication/receipt, no duplicate |

All six deaths returned their expected distinct exit codes 81/82; raw phase/address/PID and resumed CLI results are retained. These are separate from ordinary checkpoint pauses.

For true competing CAS, two independent processes reached a file gate after their second committed state_version observation. Both recorded version0 and no state row existed before release. After simultaneous release, one process paused after committing stock29 or stock41/version1; the other returned E_VERSION_CONFLICT. The winner's resumed exact response matched the persisted row; exactly one state_put event exists. This tests a race that reaches the write, not merely sequential stale-request detection.

For version/data consistency, a writer committed stock31/version1 between the reader's initial version and data reads. Reader returned `Err("state changed while reading")`; it did not return mixed stock/version data.

Worker failure/evidence tests include:

- Malformed and overflowing sum payloads are consumed once and publish exact rejection text; valid Unicode count and empty/-0 sums have exact outputs.
- Invalid enqueue requests create zero artifacts/messages. A Bool expected version rejects before consuming a pending message.
- Identical evidence/ID deduplicates even after consumption and when the queue is full; different evidence under the same ID rejects E_MESSAGE_CONFLICT. A third message under capacity2 rejects E_BACKPRESSURE with two messages/version2 retained.
- After committed receive, changing source artifact bytes causes E_INTEGRITY with no publication. An alternate synthetic producer creates a genuine two-level artifact using the explicitly offline extractive stub; deleting its ancestor causes E_SOURCE_MISSING before consumption/publication. No live provider was used.
- A malformed envelope from another producer becomes an explicit rejected `unparsed` receipt and exact `error:invalid job envelope` outbox text.
- Source/output handles point to the actual message/outbox artifacts. Their bodies are root artifacts with empty sources, as publicly disclosed. The publication receipt hash binds run/address/output artifact. This is auditable correspondence, not a claimed stored derivation edge or proof of computed truth.

## Evidence and validation limits

- `cli_probes.py` / `cli-results.json`: **109 matched independent assertions**, exact CLI commands/typed inputs/outputs/exit codes and queried state.
- `process_runner.py`, `durable_probes.py` / `durable-results.json`: **60 matched assertions**, six forced deaths, two competing processes, controlled read interleaving, real persisted corruption/ancestor failure and capacity behavior.
- `edge_probes.py` / `edge-results.json`: **14 matched assertions**, fuel failure/restart, max-stock overflow, old response after later mutation, typed worker input, source/output limit and receipt binding.
- Total: **183 assertions, all matched; 149 recorded public CLI invocations plus 8 fault/CAS OS processes**. Runtime-API fixture calls and state observations are additional supporting operations, not counted as public CLI calls.
- `selftests.log`: current **130 tests passed in 18.226s**, no skipped tests. Loopback fixture binding was allowed through the normal escalation mechanism; no sandbox setup failure was treated as a pass.
- `legacy.log`: **122 tests passed in 0.113s**; existing deprecation output retained.
- `snapshot-before.json`, `snapshot-after.json`, `verification.json`: **28 inspected product/source/document files unchanged** throughout the audit.

Evidence is finite and platform-local. It does not establish full parser/type soundness, native/reference parity, Rust performance, live-provider recovery, formal proof, remote exactly-once delivery, production service scale or whole-roadmap completion. Required application behavior is implemented and independently observed through the reference surface without undisclosed host-language substitution.
