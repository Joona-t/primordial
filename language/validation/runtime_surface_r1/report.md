# Independent runtime surface validation — runtime_surface_r1

Audit completed 2026-10-26 against the post-core-repair reference runtime. **Overall FAIL.**
No product code, product tests, contract files, mission state, or existing evidence was edited by this validator. All provider executions were explicitly local deterministic fixtures. The installed Claude executable was queried with `--help` only; no live provider request or credential inspection occurred.

## Per-target verdicts

| Target | Verdict | Evidence and dependency disposition |
|---|---|---|
| VAL-E-COMPAT | PASS | Independently extracted the Python package from git `5e709ec`, ran its actual CLI to create a paused SQLite store, then resumed with the current CLI without hash rewriting. Exactly one publication; stored legacy version remains `0.1.0`. Separate general schema2/`primordial-general-1`; changed module, input, adapter and persisted semantics reject without persisted mutation. General runtime rejects the legacy store. Required current 89-method suite and bounded 122-method legacy suite both pass. |
| VAL-E-REPLAY | PASS | Separate CLI processes exercise recursive repeated calls and both branch paths, producing exactly 5/7 distinct publication addresses and unchanged replay state. Real `os._exit(77)` at seven model/publication transaction windows preserves uncertainty or produces one publication on safe resume. Additional recursive, branched model workflow dies before intent, after intent, before commit and after commit: safe completion yields exactly three provider calls and three publications with prompts `edge, middle, edge`; pending outcomes never relaunch. COMPAT prerequisite passes. |
| VAL-E-PROVIDER | PASS | Actual CLI `--provider claude` resolves an executable local fixture through a dedicated PATH. Success, hang, nonzero exit, malformed JSON, oversized output, truncated JSON and process death each use real subprocesses. Each failed launch retains one uncertain intent and restart does not launch again. Provider itself queries its fixture store and observes one committed intent and zero derive receipts before responding. stdin, isolated empty cwd, fixed safe/restricted/no-tools argv, synthetic API/helper environment exclusion and process reaping verified. Installed `claude --help` confirms controls. Both adapter support flags are explicitly false in the audited source. COMPAT passes. This is not live-provider authentication evidence. |
| VAL-E-RECONCILE | PASS | Actual crash after response precedes explicit CLI reconciliation. No attestation flag, wrong intent/adapter binding, malformed evidence and reused receipt reject; named output-digest-bound attestation permits resume while `provider_uncertain` remains populated. A separate trusted local-fixture verifier returns `provider-receipt` authority and clears provider uncertainty. Original intents remain stored; no new provider action occurs. PROVIDER passes. No production receipt authentication or provider lookup is claimed. |
| VAL-E-SCOPES | **FAIL** | File-name grants, traversal and escaping symlink rejection, revoked file grant replay, fresh child narrowing, and widening rejection pass. **R1 below reproduces stale child success after authority revocation.** COMPAT passes. Native authority preservation is owned by the separate C-PARITY gate under the clarified contract. |
| VAL-E-CONCURRENCY | **FAIL** | Actual source tasks launch overlapping provider subprocesses; cancel, parent error and unjoined return terminate/reap observed child PIDs. Shared one-call budget, output budget, deadline, durable cancellation and replay-without-relaunch probes pass. SCOPES prerequisite fails on R1. Independent scrutiny also reports cross-runner budget bypass; that evidence is explicitly external to this validator, not counted as a surface reproduction. |
| VAL-E-MAILBOX | **FAIL (prerequisite)** | All direct mailbox surface probes pass: separate CLI processes test identity deduplication before/after consumption, insertion order despite reversed lexical IDs, conflicting identity/content, stale expected versions, capacity overflow, restart, two concurrent consumers with exactly one success, explicit empty outcome, corrupt replay evidence and dangling ancestor lineage. No message is consumed on rejected lineage. Required CONCURRENCY prerequisite fails. |

## R1 — Child replay returns success after its authority is revoked

**Independently reproduced, high priority.** `supplement.py` executes a real Primordial task containing `spawn_derive` and `await_derive`, through fresh host subprocesses and a persisted SQLite store:

1. Full parent/child grants produce `Outcome::Ok(Artifact)`.
2. A fresh store with child `store.read`/`store.write` grants but no `model.call` produces `Outcome::Err("E_PERMISSION")`.
3. Resume the completed full-grant store with those same reduced child grants: it returns the previous `Ok` artifact instead of rejecting or exposing the authority failure.

See `child-replay-observation.json` for exact outputs and `supplement-commands.json` for actual processes. The original result and resumed result have the same artifact ID. The `_child` saved-receipt path in `language/primordial/general_runtime.py:320` marks the child consumed and returns its previous receipt without observing the replayed child's permission failure. `_spawn` launches the child's revalidation separately. Replay admission therefore does not consistently enforce the current child grants.

The inherited full suites pass despite this failure. They are supporting evidence, not a substitute for the independent probe.

## Other known evidence

`language/validation/runtime_scrutiny_r1/budget_race_probe.json` reports two runners of one durable run, each configured with a one-call budget, completing after two provider calls/two intents. Its author independently reproduced this with synchronized host runners. This validator read the reproduction and result but did not rerun it; no surface-pass claim overrides that known concurrency defect.

## Evidence and reproducibility

- `probe.py`, `results.json`, `commands.json`: nine main independently authored probe groups, actual argv, stdout/stderr and results. Commands execute outside the checkout with only the explicit package path and benign PATH configuration.
- `supplement.py`, `supplement-results.json`, `supplement-commands.json`: child revocation failure, shared output/deadline checks, semantics mismatch, launch-time intent witness and installed command-control audit.
- `branched_crash.py`, `branched-crash-results.json`, `branched-model.prm`: combined recursive/branch/crash cases, with exactly computed action counts.
- `baseline-source.prm`, `baseline-prechange.sqlite`: independently generated prechange fixture, before current execution.
- `selftests.log`: `python3 -m unittest discover -s language/tests -v` — 89 methods, OK, no skipped native checker tests.
- `legacytests.log`: `PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q` — 122 methods, OK.
- `manifest.json`, `final-snapshot.json`, `contracts.json`: source identity, audit environment, exact final contract text and hashes, and final stability check. Temporary audit database/fixture location is recorded in the manifest; none are product stores.

The first harness attempt used a general-only CLI flag on the old baseline, a timeout too short to require the fixture to reach its startup log, and an incorrectly prefixed attestation digest. Initial commands/results/log remain as `initial-*`; these were harness errors, corrected before the passing fresh rerun. The dangling-lineage fixture's fingerprint was also corrected to the documented raw digest so the final test exercises actual missing ancestry, not merely fingerprint mismatch. No product fix was made to obtain a pass.

## Contract allocation and limits

At first read, E-SCOPES said: “Admission is exercised through Primordial applications and on resume; native behavior must preserve the same host authority boundary.” The orchestrator clarified the accepted allocation during this audit: E targets validate the reference runtime; native authority preservation remains separately mandatory under C-PARITY. The revised E-SCOPES text was reread and captured in `contracts.json`. General CLI compilation was actually attempted and returned `E_NATIVE_UNAVAILABLE`; this audit makes **no native execution pass**. The scope verdict remains FAIL because of R1, regardless of this allocation clarification.

Crash injection uses the documented trusted-host fault hook in a separate process because the public CLI intentionally exposes no fault switch; every subsequent resume uses the actual public CLI. Local-provider receipt verification is a fixture of the verifier integration boundary. Proof, live-provider authentication, native execution, and guarantees against a malicious host are not inferred from these results. F1–F4 core parser/checker repairs are assigned to core validators; this report checks runtime integration only.
