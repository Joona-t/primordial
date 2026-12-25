# Runtime scrutiny r1 — independent bounded audit

Overall verdict: **FAIL**. Four targets pass, two fail directly, and the mailbox target fails its required prerequisite. Audit completed 2026-10-26 against the post-core-repair snapshot; no product, test, contract, or production-store edits were made. Evidence files and synthetic stores were confined to this evidence directory and temporary directories. No live provider request was made. The installed Claude executable was invoked only with `--help`.

## Findings

### R1 — child authority revocation is ignored by a saved await receipt (high)

`python3 language/validation/runtime_scrutiny_r1/scope_probe.py`

Observed in `scope_probe.json`: the first full-grant Primordial execution returns `Ok(Artifact)`. A fresh execution with child grants narrowed to only `store.read` and `store.write` returns `Err("E_PERMISSION")`. Resuming the completed first run with those same narrowed child grants still returns the old `Ok(Artifact)` and reports complete. Expected: current child admission must reject or return the permission error before exposing the recorded child result.

Cause: `general_runtime.py` `_spawn` reconstructs the child and checks child authority inside its asynchronous `_derive`; `_child` lines 320–324 returns the saved await result without observing that future's admission failure. Marking it consumed also permits normal finish. This is an actual language program through `execute_general`, not direct forged calls into the host. It does not make a new external request; it bypasses the specified current-authority check on replay.

Required repair: re-admit the relevant child operation under current delegated grants synchronously before returning any replayed success, preserving child lifetime/consumption rules and uncertainty. Fresh narrow, completed replay narrow, and pending/failed child paths need independent regression coverage.

### R2 — concurrent runners exceed a durable run's call budget (high)

`python3 language/validation/runtime_scrutiny_r1/budget_race_probe.py`

Observed in `budget_race_probe.json`: two simultaneous `execute_general` invocations use the same source, inputs, adapter identity, SQLite store and run ID, each with `Budget(calls=1)`. Both complete. Two distinct model-child addresses launch their provider fixture and two durable intents are stored. Expected: at most one admitted external call for that durable run.

The probe uses real typed `spawn_derive`/`await_derive` source and separate host/store instances. Supported fault callbacks only coordinate a legal interleaving: runner A pauses after `remember` commits; B constructs with zero prior intents, launches its first child and waits; A resumes, sees B's first child intent uncertain, and launches the second child under its stale zero-count budget. No product monkeypatch or forged journal is involved. Fixture adapters are local, deterministic and explicitly not a live provider.

Cause: `DurableHost.__init__` lines 139–149 snapshots durable usage into per-instance counters. `_derive` charges only that counter before inserting its own intent. The SQLite transaction protects each event, but does not atomically recheck aggregate durable usage. A Python lock local to one host cannot repair this across independent runners/processes.

Required repair: enforce aggregate call admission atomically with durable intent insertion across runners, or explicitly exclude a second active runner with a safe durable ownership protocol. Output accounting follows a similar snapshot design, but this audit did **not** reproduce an output-limit or deadline violation; no separate failure is claimed for those.

## Per-target decisions

| Target | Actual evidence and prerequisite assessment | Verdict |
|---|---|---|
| VAL-E-COMPAT | `independent_checks.py/json` extracts detached git `5e709ecbabd040387cf1a8b3e9564291ec137562` source, uses its real CLI to create a new paused legacy store, resumes with the current CLI, and observes one publication with unchanged legacy identity/version. `independent-baseline.sql` preserves that generated baseline. Imported module, input, adapter and separate semantic changes all raise `E_RUN_MISMATCH` with byte-identical store hash. Full current89 and legacy122 suites pass. No prerequisites. | **PASS** |
| VAL-E-REPLAY | Requires COMPAT, passed. Independent recursive/branched actual process exits on second publication before/after commit leave respectively1/2 publications; resume produces exactly4 unique dynamic-address publications, and changed input rejects without a fifth. Supporting runtime tests exercise real process death after intent and after response; each preserves one uncertain intent and blocks a new adapter call. Repeated calls, checkpoint/branch replay, op/argument receipt binding inspected. R1 concerns the stronger scope-specific re-admission guarantee and does not demonstrate misassociation of dynamic event identity. | **PASS** |
| VAL-E-PROVIDER | Requires COMPAT, passed. Real local fixture subprocess reads the committed intent before doing work, receives exact stdin, observes empty isolated cwd and none of five forbidden environment keys. Full runtime suite exercises hang, nonzero, malformed, oversized and truncated output, each remaining uncertain and rejecting retry. Actual installed Claude2.1.310 help supports the configured safe/restricted/no-tools/strict-empty-MCP/no-session controls; `claude-help.txt` and configured executable hash/argv retained. No permission-bypass flag; idempotency and reconciliation explicitly false. Process cancellation/reaping exercised by runtime tests. No live authentication or external invocation claimed/required for this target. | **PASS** |
| VAL-E-RECONCILE | Requires PROVIDER, passed. Independent response-loss scenario blocks retry; independently wrong adapter/address/idempotency key/input hash/program/run/source reject `E_RECEIPT_IDENTITY`; absent verifier rejects. Bound explicit operator observation appends evidence, preserves original intent and provider uncertainty, enables replay, and rejects reuse. Supporting real process crash test covers response-before-receipt death; selftest verifies invalid CLI `--attest` JSON rejection and explicit fixture receipt-authority return semantics. A fixture verifier is not represented as real provider verification. | **PASS** |
| VAL-E-SCOPES | Requires COMPAT, passed. Path traversal/symlink escape, scope revocation on actual CLI resume, child narrowing and attempted wildcard widening pass supporting tests. **R1 directly fails repeated delegated admission on resume.** Current clarified contract was reread; reference application reachability belongs here, native preservation remains mandatory under downstream VAL-C-PARITY. No native authority pass is inferred. | **FAIL** |
| VAL-E-CONCURRENCY | Requires SCOPES, failed. Typed Primordial child overlap, consumed-handle rejection, actual subprocess cancellation/deadline/parent-failure cleanup, and sequential restart call budgets pass supporting tests; normal-return/checkpoint unjoined-child rejection was inspected in source. **R2 directly fails cross-runner durable call budgets.** This target fails both its own behavior and the scope prerequisite. | **FAIL** |
| VAL-E-MAILBOX | Requires CONCURRENCY, failed. Own mechanisms passed bounded checks: actual source-driven send/receive/dedup/conflict/version/backpressure/restart/concurrent consumer tests; CLI child→mailbox replay; independent correctly hashed child artifact with missing ancestor rejects `E_SOURCE_MISSING` before consumption (`consumed=0`). Fingerprint and full closure verification paths inspected. No separate mailbox implementation failure reproduced. **Target fails because its explicit concurrency prerequisite is unmet.** | **FAIL** |

## Commands, records and limits

- `python3 -m unittest discover -s language/tests -v`: **89 passed**,6.284s; output `language-suite.log`. This includes21 runtime methods, original37 language tests, and31 repaired core tests. No skipped native checker evidence was promoted to general native execution.
- `PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q`: **122 passed**,0.114s; output `legacy-suite.log`. Existing deprecation/resource warnings retained.
- `python3 language/validation/runtime_scrutiny_r1/independent_checks.py`: all seven bounded independent sections passed; command/output source retained along with JSON receipts. Fresh baseline creation did not trust the implementation's pre-generated SQL fixture or rewrite source hashes.
- The two defect probes exit successfully because they record observations; their JSON outcomes are **failures of the contract**, not acceptance tests passing.
- Core F1–F4 integration: repaired parser/reserved names/Pattern representation are present; current general and runtime suites passed including source `match` consumers and runtime intrinsic reservation. Detailed core repair acceptance belongs to the core validators. No runtime failure here is attributed to those repairs.
- Runtime implementation receipt was treated as claims. No formal proof, general native execution, real subscription invocation, arbitrary executable OS sandbox, or exactly-once external delivery is claimed. Local process fixtures exercise the assigned provider controls without paid/live calls.
- Source and contract SHA256 values are captured in `snapshot.json`. The E-SCOPES wording changed during the audit to clarify accepted reference/native allocation; the final revised contract was reread before this report. Product sources were not edited during this audit.

No further hunting or product fixes were performed. Revalidation must preserve these failures and rerun their exact reproductions after repair.
