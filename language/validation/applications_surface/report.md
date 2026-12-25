# Independent application surface validation — 2026-10-26

**Overall PASS: VAL-B-APP-INDEXER, VAL-B-APP-SERVICE and VAL-B-APP-WORKER.** This is reference application acceptance only. No native, formal-proof, live-model, remote delivery, performance or whole-roadmap completion is inferred.

Read the actual applications_surface request, validation guide, all assigned assertions, language instructions, application README/source and audit coordination decision. All three ops contracts match authoritative mission copies exactly (`contracts.json`). The three `.prm` files and imported `apputil.prm` contain the indexing/edit/query, stock request/validation and job parsing/computation logic. The harness supplies typed inputs, calls the public CLI, observes results/stores and injects process death; it does not supply an alternative host implementation of the business logic.

No product, product test, contract or orchestration state was edited. Stores and synthetic inputs exist only within this audit evidence directory. The deliberate database corruptions are confined to those new audit stores. Source hashes and modification times are captured in `snapshot.json` and `snapshot-after.json` and remain unchanged across those captures. Original earlier validation evidence remains untouched.

## Per-target verdicts

| Target | Verdict | Independent current evidence |
|---|---|---|
| VAL-B-APP-INDEXER | PASS | Actual public `run --input-file --json` executes distinct nominal document/edit/query inputs. Exact golden final documents, posting term order, document order and query answers pass after replacement, deletion and readdition. Case/punctuation/Unicode preserved; ASCII whitespace splits but NBSP remains inside a token; per-document repetition deduplicates. Empty input works. Duplicate/empty IDs, missing deletion after an earlier valid edit, empty upsert and wrong runtime field type produce explicit failures. A separate process rebuild returns the identical result. A 256-document input produces one posting containing every ID in input order with no linear-recursion failure. |
| VAL-B-APP-SERVICE | PASS | Independent CLI requests begin at stock0/version0, add19, reserve7 and yield stock12/version2. Checkpoint/resume/replay does not duplicate writes. Stale versions, zero/negative quantities, insufficient stock, overflow, invalid identity/version and malformed stored stock return exact explicit Outcome errors. Wrong payload type, out-of-scope key and changed input reject with specific runtime diagnostics. Real process deaths before/after state_put commit respectively leave no state or stock23/version1, then both recover to one committed write. Two independent processes synchronized after their second version observation yield one successful CAS and one E_VERSION_CONFLICT, final version1 and exactly one state_put event. A separate reader held after its first version observation detects an intervening writer and returns "state changed while reading". Imported helper editing rejects a paused run; exact restoration resumes without another write. |
| VAL-B-APP-WORKER | PASS | Actual enqueue/worker CLI processes consume jobs, calculate signed sum/count/empty sum, return explicit complete/rejected status and publish exact local output. Malformed number/leading zero/left-to-right overflow produce rejected WorkReceipts; invalid envelope/operation inputs reject explicitly. Every normal job traverses consume pause, publish pause, complete and replay with exactly one receive and one publication. Identical identity/evidence deduplicates before and after consumption; conflicting evidence, stale mailbox version, full capacity and changed input reject. Jobs are consumed by insertion sequence rather than lexical ID. Forced process deaths before/after receive and publication commits recover with one consumption/publication. Tampered replay source rejects E_INTEGRITY before output; missing source rejects E_SOURCE_MISSING while leaving the message unconsumed and outbox empty. Receipt source/output handles match the persisted message/outbox evidence, with honest root-artifact limitations. |

## Prerequisites and current regression checks

The foundation gates were independently accepted in core_surface_r2 and runtime_surface_r2 before this wave. Their recorded FUNCTIONS, DATA, GENERICS, MODULES and REPLAY verdicts were reviewed; REPLAY's COMPAT dependency was also reviewed. They are not treated as sufficient evidence for subsequently modified code.

For the current shared application/interop/editor snapshot, this audit ran:

```
python3 -m unittest discover -s language/tests -v
PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q
```

Results: **130 language tests passed in 18.875s**, including actual local loopback HTTP/protocol tests and existing native IR checker tests; **122 legacy tests passed in 0.108s**. No skips are reported. The language suite used the normal approved sandbox escalation required for loopback listeners; no HTTP check was skipped or replaced. SQLite ResourceWarnings/legacy deprecation output are retained in the logs and did not fail the runs.

Current application CLI probes independently exercise the needed typed functions, nominal data, generics, imported helpers and durable replay. The current CLI also resumed and replayed a copy of the preserved independently baseline-produced `5e709ec` paused store, retaining exactly one publication (`boundary-commands.json`). This is current compatibility reexecution of a known prechange artifact, not a claim that this audit newly generated that baseline artifact. General changed-input and changed-import identities reject on current stores. Shared-suite results supplement the application goldens and actual death-window evidence; they are not the sole acceptance oracle.

## Independent golden cases

Indexer ordered fixture starts with IDs z,a,m. It replaces z, deletes a, readds a, then replaces z again. Expected final order is z,m,a; final text is `Blue Blue\n🜃`, empty, and `red blue 🜃` respectively (the middle separator in `red blue` is NBSP). Expected posting order is Blue, 🜃, red blue, with IDs [z], [z,a], [a]. Exact queries for red/blue/empty find nothing; Blue/🜃/red blue use those postings. Those values are explicitly authored in the validator, not imported from production algorithms.

Inventory uses values19 and7 to expect12, plus a separate crash value23. A two-writer race uses11 and29; either may win, but exactly one must win with version1 and its exact stock, while the other receives E_VERSION_CONFLICT. The interleaved reader sees a writer commit31 and must return an explicit read-version mismatch rather than a stale successful snapshot.

Worker expected outputs include:

| Input | Expected application result |
|---|---|
| sum `14,-9,0,-0,3` | complete, `signed:8` |
| count `\tα\r🜃\vα\fX Y` | complete, `count:5` |
| sum empty string | complete, `empty:0` |
| sum `2,+3` or `01` | rejected, `error:Invalid I64 text` |
| sum `9223372036854775807,1,-1` | rejected, `error:integer overflow`; left-to-right overflow is preserved |
| another producer's `broken envelope` | unparsed/rejected, `error:invalid job envelope` |
| forced-crash job `17,-4,8` | one final output `crash-job:21` |

Computation results are paired with source and output artifact handles. Both are persisted roots (`sources: []`), consistent with the documented limitation that `remember(computed_text)` does not create a derivation edge. This audit does not mistake a pair of handles for a proven content DAG derivation.

## Actual process death and contention

`fault_runner.py` executes unchanged application sources through the reference runtime's explicit host fault callback. A source-derived callsite identifies state_put/mailbox_receive/publish. At the exact before_commit or after_commit hook it writes PID/phase/address evidence and calls `os._exit(71)` or `os._exit(72)`. These are six actual interpreter deaths, not thrown exceptions or checkpoint simulations. Parent queries inspect the database after termination, then new public CLI processes resume and replay the same identity.

| Boundary | Before-commit death | After-commit death | Final recovery oracle |
|---|---|---|---|
| state_put | No state row | stock23/version1 | stock23/version1 and one state_put event |
| mailbox_receive | consumed0 | consumed1 | consumed1, one receive event, one publication |
| publish | empty outbox | one `crash-job:21` row | exactly one same output row |

For CAS, both processes use separate connections and run IDs and wait at a file gate after committing their second state_version observation. The parent releases both, so they compete at the actual conditional write. Exactly one succeeds and one rejects; no lost update or silent retry is accepted. For the read race, a different process is held after its first version observation while the public CLI commits a write. Releasing it yields the specified explicit changed-while-reading error.

## Evidence and reproduction

**297/297 independent assertions pass across 137 recorded process invocations.** Counts include command exit/diagnostic checks and exact data/action checks, not 297 distinct business scenarios.

- `probe.py`, `commands.json`, `results.json`: 204 assertions, 91 public CLI processes; indexer/service/worker data, failures, restart, ordering, deduplication, capacity and corruption.
- `fault_runner.py`, `crashes.py`, `crash-commands.json`, `crash-results.json`, `*.death.json`: 78 assertions and 39 processes, including six process deaths and independent service interleavings.
- `boundaries.py`, `boundary-commands.json`, `boundary-results.json`: 15 assertions and seven processes; missing source, changed imported helper/restoration, current baseline compatibility.
- Audit-created JSON inputs and SQLite stores preserve exact requests, messages, journal rows, state and outbox evidence.
- `selftests.log`, `legacytests.log`: complete shared regression logs, including warnings.
- `contracts.json`, `snapshot.json`, `snapshot-after.json`: authoritative assertion agreement and recorded source identity.

Commands used, from repository root:

```
python3 language/validation/applications_surface/probe.py
python3 language/validation/applications_surface/crashes.py
python3 language/validation/applications_surface/boundaries.py
```

The harnesses deliberately refuse to overwrite an existing audit store. For another run, copy the harnesses to a new sibling directory under the validation evidence tree and run there, or use a fresh audit workspace. Do not delete retained stores to make a repeated run appear fresh. Public application commands and exact inputs/flags are recorded individually in the command JSON files; store/run identities and capability scopes follow language/apps/README.md.

Limits: pure index rebuild is deterministic rather than a durable indexing service; inventory uses version rechecks/CAS rather than claiming separate reads form an atomic snapshot; worker publication is local SQLite only. No external accounts, paid APIs or real model calls were used. All assigned targets and prerequisites were accounted for, without widening acceptance to separately owned native/proof/live gates.
