# Plan — first executable Primordial slice

Authorized by Darkfire's “go forth” on 2026-10-26. Working copy:
`/Users/darkfire/Documents/ChatGPT/Art/primordial-language`.
Branch: `codex/primordial-language-core`; additive `language/` experiment.

## Acceptance contract

Implement the bounded language described in `research.md`. Preserve existing
research source and results. Deliver runnable examples, falsification tests, a
precise specification, and an honest continuation record signed as Codex.

## Tasks

- [x] Write grammar, static semantics, effect signatures and failure contract.
- [x] Implement lexer/parser, immutable typed IR and structured diagnostics.
- [x] Implement content-addressed storage and transitive integrity verification.
- [x] Implement execution journal, checkpoints, host grants, uncertain-effect gate,
      and transactional local outbox.
- [x] Expose check/run/inspect through a dependency-free module CLI.
- [x] Add successful workflow and intentionally rejected programs.
- [x] Encode a canonical bounded IR and independently verify it in Python and Rust.
- [x] Add differential malformed-IR tests and a repeatable reference benchmark.
- [x] Map performance, minimal design, and strict verification to release gates in
      a broader full-language roadmap, beyond the current workflow slice.
- [x] Test parser/type/effect rejection, corruption, recovery, real process restart,
      model crash ambiguity, source identity, and publication idempotency.
- [x] Run the original 122 bounded tests and applicable repository checks.
      Legacy checks passed; repository-wide lint has inherited failures recorded
      in VALIDATION.md. Scoped language lint has no failures.
- [x] Record exact validation, limitations, next steps, and durable remembrance.

## Result

The first executable semantic slice is complete and tested. The full-language
roadmap remains open, including native execution and formal verification. See
VALIDATION.md for bounded evidence; REMEMBRANCE.md is the continuation record.

## Implementation sequence

Specification → frontend → store/runtime → CLI/examples → tests and adversarial
review → handoff. No remote writes, paid model calls, new GitHub repositories, or
publication are required for this local implementation.

## Full roadmap execution — active mission

User requested all milestones on 2026-10-26. The old slice remains complete; this mission
is NOT complete. Scope is in language/mission.md and the Zenith inventory/contracts.

- [x] Adversarial contract review (two sequential passes) and full task submission.
  41 acceptance assertions, 51 runtime tasks; first core/runtime workers dispatched.
- [ ] General core and native execution, with application and parity evidence.
- [ ] Durable runtime, provider, scoped authority, reconciliation, mailboxes and ABI.
- [ ] Mechanized model/contracts; ecosystem and packaging.
- [ ] Independent validation, held-out comparison and first-use evidence.
- [ ] Owner licensing decision and any remaining external evidence gates.
- [ ] Final contract review, runtime closure, updated handoff and local commit.

No time-based scope cuts are authorized. Unmet requirements remain visible.

### First independent validation cycle

Core/runtime implementation receipts: language/reports/core.md and runtime.md.
Joint86 language tests and122 bounded legacy tests passed, but independent core
scrutiny found EOF diagnostic, builtin-name and pattern-kind defects; both audits
found stale/incomplete simplicity documentation. The core gate has NOT passed.
Runtime patch001 schedules explicit repair then fresh core/runtime validation;
original reports remain under language/validation/. No acceptance was weakened.

### Runtime validation cycle

Both independent runtime r1 reports passed compatibility/replay/provider/reconciliation
but found saved-child authority revocation bypass; scrutiny also reproduced aggregate
call-budget bypass across simultaneous runners. Scope/concurrency/mailbox gates remain
blocked. Patch002 schedules atomic runtime repair and fresh audits on one stable tree.
The core repair already passes89 full-language and122 legacy selftests; independent
revalidation remains pending. Reference/native ownership wording was clarified without
removing native obligations; separate reviewer confirmed no scope shrink/cycle.

### Reference core gate cleared

Both independent core r2 lanes pass all8assigned targets (450 and481 observations).
Zenith core_gate_r1 cleared after source/contract snapshot review. Runtime repair1
selfchecks92language+122legacy pass; separate runtime r2 audits are now running.
This is not general-native, mechanized proof, live-provider, application or release
completion. Native dependency readiness (Rust JSON/SQLite/SHA) compiled offline.

### Second-machine continuation (Claude, 2026-10-26)

Owner resumed. Packaging inputs for VAL-F-PACKAGE/VAL-F-LICENSE implemented and
self-tested on a second macOS host with Rust 1.99.1 and no Lean: pyproject, exact
Apache-2.0 text, scoped NOTICE, Cargo metadata, `notices` bundle command, fresh-venv
install test with installed native compile. Full native suite passed here before and
after. Independent validation, REPRO/LOCK/MIGRATION/TRACE/DOCS, proofs re-execution
and the interrupted native audits remain open. Receipt: reports/distribution_r1.md.

### Reproducible builds (Claude, 2026-10-27)

VAL-F-REPRO implemented and self-tested: `package`/`package-compare` with normalized
sdist and hashed receipts; native builds staged inside the target-root workspace with
path remapping; two clean roots byte-identical for wheel, sdist and binary on one
toolchain; tamper/missing-dependency rejections exercised. Independent validation
and VAL-F-LOCK/MIGRATION/TRACE/DOCS remain open. Receipt: reports/reproducibility_r1.md.

### Module lockfile (Claude, 2026-10-27)

VAL-F-LOCK implemented and self-tested: `primordial lock` and `--lock` on
check/run/compile, verified before load, store or native build; edited, missing,
colliding and escaping dependencies reject with no effect. Independent validation
and VAL-F-MIGRATION/TRACE/DOCS remain open. Receipt: reports/lockfile_r1.md.

### Store migration (Claude, 2026-10-27)

VAL-F-MIGRATION implemented and self-tested: seed-built prechange fixture, read-only
`store-info`, explicit transactional `migrate --to meta-1` with backup, rollback on
interruption, single-receipt resume, unknown version/semantics rejection without
mutation, native replay of migrated stores. Independent validation and VAL-F-TRACE/DOCS
remain open. Receipt: reports/migration_r1.md.

### Night session: validation, repairs, owner decisions (Claude, 2026-10-27)

VAL-F-TRACE, VAL-F-LICENSE packaging inputs and VAL-C-BENCH implemented and self-tested
(`reports/trace_r1.md`, `licensing_r1.md`, `benchmarks_r1.md`). Thirteen independent validator
reports ran; six repair receipts followed. Final verdicts: PACKAGE, LOCK, MIGRATION, NATIVE,
PARITY (F1 closed), IR-VALIDATION (F2 open), PURE, AUTHORITY, CONTRACTS (new D3), TRACE and
LICENSE PASS; REPRO **FAIL** (new D6, `RUSTFLAGS` defeats remap while the receipt reports
`path_remap`); BENCH **FAIL** honestly (100k cases blocked by the 1 MiB host input limit; native
CPU geomean 8.645x [8.578, 8.709] the Rust baseline on compute, 2.901x durable; owner keeps the
provisional 1.25x). DOCS not passed in `validation/docs_r1`, repaired by `reports/docs_repair_1.md`,
no second first-use trial yet. Lean re-provisioned after a reboot removed it (hash matched).

Owner decisions taken tonight (`ops/decisions/owner-decisions-2026-10-27.md`), none implemented
yet: VAL-E-LIVE and VAL-X-EVAL "Not tonight"; host input limit "Raise to 16 MiB in both engines";
store semantics "Yes, enforce it" (`E_STORE_SEMANTICS` in every engine, never-migrated stores open
as before); durable runs "Require --lock for new identities"; licensing: copyright line
"Copyright 2026 Joona Tyrninoksa" confirmed, inbound = outbound under Apache-2.0 §5 with DCO 1.1
sign-off as `CONTRIBUTING.md`, SPDX headers "Yes, add them" with a guarding test, notice bundle
beside each binary "Yes, by default" (`--no-notices` opts out); performance "Keep 1.25x, report
FAIL honestly"; "Keep pushing to my branch", no `main` merge, no PR; "Up to three repair rounds
per lane". Remaining: implement the decisions, fix D6/D5/D3/F2, rerun and publish the benchmark
protocol, fresh-context VAL-F-DOCS, integrator full suite. Uncommitted at the time of writing.

### Night session round 2: owner decisions implemented, validated and repaired (Claude, 2026-10-29)

Work 2026-10-27 03:00–13:00, integrated 2026-10-29 (workflow `wf_f19fd481-62a`). All eleven owner
decisions of `ops/decisions/owner-decisions-2026-10-27.md` are implemented: 16 MiB host input bound in
both engines; `E_STORE_SEMANTICS` in three engines; `--lock` required for new durable identities on both
engines; `CONTRIBUTING.md` (Apache-2.0 §5 inbound = outbound, DCO 1.1); SPDX headers with a guard test;
notice bundle beside each binary by default with `--no-notices`; copyright line confirmed; 1.25x kept and
VAL-C-BENCH reported FAIL; VAL-E-LIVE/VAL-X-EVAL excluded; branch only, no PR; three repair rounds per
lane. Final validated verdicts (second revalidations, `language/VALIDATION.md`): 16 MiB boundary,
VAL-F-DIAGNOSTICS, VAL-C-IR-VALIDATION, COMPILE-NOTICES-DEFAULT, VAL-F-MIGRATION, VAL-F-LOCK,
VAL-E-REPLAY, VAL-F-LICENSE, VAL-F-DOCS, VAL-X-SIMPLICITY, VAL-D-CONTRACTS, VAL-F-TRACE PASS;
VAL-F-REPRO **FAIL** (D11, incremental compilation); VAL-C-BENCH **FAIL** honestly (13.575x compute
geomean; identities stale a third time). Round-3 repairs for boundary (host-JSON parity, republished at
13.40x), compile hardening (D11, D12), durable policy (W1, M1, `--timeout`), licensing (deep
`SOURCE.json`) and tooling (B2; receipt reconstructed by the integrator) are written but unvalidated; repair
3 never ran for docs (eight lows) and simplicity (P1, P2). Uncommitted at the time of writing.

Next, in order:
- [x] Integrator full suite on 3.11 and 3.15 with Rust and the re-provisioned Lean; the two cross-lane test
      leftovers (`test_depth_bound_reached_before_host_stack` fixture inside `MAX_NESTING=256`,
      `test_native_transport_integration` passing `--lock`) fixed at integration
      (`reports/integration_round2_2026-10-29.md`).
- [x] Stray `language/primordial/__main__.py.orig` removed; public-path grep; commit to
      `claude/primordial-language-continue` and push (no `main` merge, no PR).
- [x] Revalidate the five round-3 repairs (boundary, compile_hardening, durable_policy,
      licensing_closeout, tooling_hardening) when the account limit allows; VAL-F-REPRO's verdict waits on it.
      Any `native_src` edit before then re-stales the published benchmark identities: rerun last.
      (Done 2026-10-29 round 3: all five PASS on their targets, VAL-F-REPRO PASS; see below.)
- [x] Repair round 3 for docs (eight lows in `validation/docs_revalidation_r2`) and simplicity (P1 formatter
      trailing space, P2 `lock.rs` bytes bound), then a fresh-context first-use rerun. (Repairs done 2026-10-29
      after round 3, `reports/docs_simplicity_repair_3_2026-10-29.md`; the rerun did not happen: the lane's
      three repair rounds are spent, a fourth validation is the owner's call.)
- [ ] Owner decision inputs the lanes collected: cross-engine envelope differences (`diagnostic.source`,
      `E_HOST_IO` OS strings, `E_LOCK_MISMATCH` vs `E_LOCK_ENTRY`, argparse exit 2 vs `E_ARGUMENT`,
      run-id/budget order, NaN); partial notice bundle after a refused run; pin `--target <host>` (baseline
      move) or keep the stated limit; `read_text` 1 MiB; `trace` consulting `store_meta.semantics`; a
      distinct `E_CONTRACT_SCHEMA` message for wrong `--inputs` keys; re-approval of proof-bearing approvals
      after the generator change (`reports/proofs_r2` records the old `proof_sha256`); a durable home for
      Lean outside `/private/tmp`.
- [ ] Quiet-machine benchmark run (every run so far under load 1.5–18); native optimization pointed at by
      the measurements is permitted, no re-scoping.
- [ ] VAL-E-LIVE and VAL-X-EVAL stay excluded until the owner says otherwise.

### Night session round 3 (Claude, 2026-10-29)

Work and integration 2026-10-29, about 07:00–14:16 (workflow `wf_56175e4b-7be`, 13 agents, all completed). Five
read-only revalidators judged the round-3 repairs on committed HEAD `510e7db`; those lanes had spent their three
repair rounds, so the verdicts are final for this branch: 16 MiB boundary PASS; VAL-F-REPRO **PASS** (D11 closed);
VAL-F-DIAGNOSTICS, VAL-C-IR-VALIDATION (D12 closed), COMPILE-NOTICES-DEFAULT PASS; VAL-F-MIGRATION, VAL-F-LOCK,
VAL-E-REPLAY PASS; VAL-F-LICENSE PASS; VAL-F-TRACE, VAL-D-CONTRACTS PASS; VAL-C-BENCH **FAIL** honestly at
13.396x with identities stale a fourth time. Then one implementation lane, `native_perf_r1` iteration 1, profiled
and optimized the native runtime under `ops/evaluation-protocol.md` revision 1 with mechanism-only changes and
byte-identical journals, followed by one validator and three repairs each revalidated: compute geomean 13.396x →
4.047x → 4.121x → 4.149x [4.110, 4.193] (kernel 173.7x → 26.06x, durable 2.93x → 2.287x), identities current
39/39, VAL-C-PARITY and VAL-F-REPRO PASS on the optimized tree, VAL-C-BENCH still FAIL against the unratified 1.25x
by owner decision. The loop stopped after iteration 1: N5 (medium, `lock.rs` makes no module-set or module-hash
statement though the embedded IR carries every module's source) stayed open after the third repair. Interpreters:
3.11.17 and 3.15.2 (`.venv`, Homebrew python@3.15 upgraded from 3.15.1 since round 2). Full record:
`language/VALIDATION.md` round-3 section; integration receipt `reports/integration_round3_2026-10-29.md`.
Uncommitted at the time of writing.

Next, in order:
- [x] Fix N5 in `lock.rs` (module-set and per-module `sha256`/`bytes` statements from `ir.modules` with the
      reference's words; pin phantom, dropped and sha-wrong shapes on both engines) and correct the two design
      records (`design/lockfile.md:266,282`, `design/native-performance.md:334`) and the repair-3 receipt's limit
      sentence. Any `native_src` or emitter edit re-stales `benchmarks/report.*`: rerun
      `benchmarks/run.py --fresh-root-targets --publish benchmarks` last. Done 2026-10-29 by the integrator after
      the round-3 commit (`VALIDATION.md` "N5 closed after the round"; republished last, compute geomean **4.197x [4.144, 4.246]** (repair 3: 4.149x [4.110, 4.193]; the intervals overlap and the only runtime change is one sha256 of each module's embedded source per `--lock` process start), kernel 26.12x [25.69, 26.54], durable 2.258x [2.223, 2.288]; 30/30 valid, 0 failed, 818 samples; identity agrees across the checkout and two fresh roots with fresh targets, runtime sources `8a6d503e…`; 17:04–17:12 local on 2026-10-29, load 2.95 → 3.13; `benchmarks/report.*` byte-identical to `reports/n5_lock_repair_2026-10-29/protocol-run/`; no `native_src`, backend, grammar or harness file newer than the publish). Not
      independently validated.
- [x] The low parity, trace and licensing items from the final revalidations: 309–4300-digit integer and `-0`
      host-JSON parity (`capabilities.py` / `codec.rs`); durable H1 (hot journal vs lockless resume) and L1
      (numeric spellings; check whether `host_options.py` already closes it); 129-deep type argument `E_PARSE`
      vs `E_LIMIT` (`parser.py`); licensing C (extra keys under `ref`); trace B3 (`trace.py:624`), B4
      (`trace.py:308`), O3 (`passphrase` in `COMPOUND_WORDS`). Done 2026-10-29 (nine lows; `VALIDATION.md` "The
      nine lows closed after the round"; the reference moved for the two parity lows, H1 documented, L1 was
      already closed by `host_options.py` and is now pinned). Not independently validated.
- [ ] Perf-lane lows (double faults, argparse's own refusals, `E_HOST_IO` text, text-mode format, `bytes = 2^70`
      message): owner decision on the argparse surfaces first.
- [x] Repair round 3 for docs (eight lows in `validation/docs_revalidation_r2`) and simplicity (P1 formatter
      trailing space, P2 `lock.rs` bytes bound), then a fresh-context first-use rerun. Done 2026-10-29 solo
      (`reports/docs_simplicity_repair_3_2026-10-29.md`: eight docs lows closed in README, SPEC-v1, apps/README
      and `design/lockfile.md` and pinned by the new `tests/test_docs.py`; P1 closed in `formatter.py`; P2 was
      already closed by the native lane's `lock.rs` and is recorded with its evidence; no `native_src` change).
      Not independently validated at the time; revalidation r3 ran 2026-10-31 (round 4 phase A): **PASS** for both
      lanes, four docs lows and Q1 recorded as open (`reports/round4_phase_a_2026-10-31.md`).
- [ ] Owner decision inputs the lanes collected: cross-engine envelope differences (`diagnostic.source`,
      `E_HOST_IO` OS strings, argparse exit 2 vs `E_ARGUMENT`, run-id/budget order, NaN); partial notice bundle
      after a refused run; pin `--target <host>` (baseline move) or keep the stated limit; `read_text` 1 MiB;
      `trace` consulting `store_meta.semantics`; a distinct `E_CONTRACT_SCHEMA` message for wrong `--inputs`
      keys; re-approval of proof-bearing approvals after the generator change; a durable home for Lean outside
      `/private/tmp`; **new:** the process-start floor (about 1.1 ms per process from the TLS frameworks linked via
      reqwest/hyper-tls: a per-program dependency graph or a split runtime crate); durable `committed_output`
      O(n²) shared with the reference (change both engines together or accept).
- [ ] Performance iteration 2 candidates by measured size (`reports/native_perf_r1_iter1.md` Left Undone,
      `design/native-performance.md`): process start (1.1 ms of linked Security/CoreFoundation/SystemConfiguration
      per run; owner decision above), arena/pool allocation for list vectors (text still about 19x measured
      kernel), durable `committed_output` on both engines, hardware SHA-256 (a dependency change). Only after N5
      is closed; the owner's three repair rounds per lane apply again.
- [x] The stale-identity guard: a check that fails when any file under `language/primordial/native_src` or
      `native_backend.py` is newer than `benchmarks/report.json` (five occurrences across rounds 2–3). Done
      2026-10-31, content-based: `tests/test_benchmark_identity.py` (7) compares the tree's runtime, workload, Cargo
      and emitter identities with the published report; `run.py` records `native_backend_sha256`
      (`reports/identity_guard_r1.md`).
- [x] Performance iteration 2, item 1: pooled list buffers landed and republished last 2026-10-31 (compute geomean
      4.197x → 4.038x [4.012, 4.064], kernel 26.12x → 24.16x; `reports/arena_r1.md`, `apply.md`); not independently
      validated. Next candidates unchanged: the emitter's per-literal `Vec::from([x])` (66 900 in lists-100k), process
      start (owner decision), `committed_output` (owner decision), hardware SHA-256.
- [x] S13: one written list of lock integrity checks (`design/lockfile.md`, 22) and one corpus on both engines
      (`tests/test_lock_corpus.py`); F1 closed, F2/F3/L18 open (`reports/lock_corpus_r1.md`).
- [x] Quiet-machine benchmark run: done 2026-10-31 as goal reset step 2 (`reports/quiet_bench_r1.md`).
- [ ] Round-4 lows for the owner: zero-field constructor spelling `Read` vs `Read()` (DOCS-R3-3: pick one and have
      `fmt` normalise, or document both); Q1 (three reference-only disk lock statements: document or make the binary
      refuse them); F2 (reference json laxer than serde: adopt serde's rules in `read_lock`, depth bound to decide);
      F3 (`lock.rs` quoting, two lines, waits for the next native republish); the three doc lows DOCS-R3-1/2/4 (one
      clause each, docs lane's repair rounds are spent so they need an owner go).
- [ ] Phase B decision sheet written 2026-10-31: `ops/decisions/owner-decisions-2026-10-31.md` (24 items in five
      groups: envelope A1–A4, performance B1–B4, lock C1–C4, docs D1–D4, small items E1–E8; each with evidence, options,
      cost and a default). Nothing implemented; the build waits for the owner's annotations.
- [x] VAL-E-LIVE: owner authorised 2026-10-31 (goal reset step 1); **PASS** attempt 1, `reports/live_gate_r1.md`; self-run,
      independent validation open. VAL-X-EVAL is step 3 of the reset (protocol written and frozen before any run).
- [x] Goal reset step 2: quiet protocol run published last 2026-10-31 (`reports/quiet_bench_r1.md`: load 1.15 at start, the run's
      own builds raise it after; compute geomean 4.152x [4.134, 4.170], kernel 23.67x, durable 2.271x; 30/30 valid). F3 closed on the
      same republish; the Q1 `lock.rs` sentence is left as recorded (a low; any edit would re-stale the publish).
- [x] Goal reset step 3: VAL-X-EVAL, five real tasks × {Primordial, plain Python, Python + Temporal or DBOS}, one crash and
      one provider fault per run; protocol frozen first; wins and losses reported equally. **Protocol frozen 2026-11-01**
      (`design/eval-protocol.md`: DBOS over Temporal with reasons, five tasks, one shim injects the crash and the fault in
      every arm, the four measures defined, pins, limits, pre-registered expectations; §0 lists the decisions taken at the
      owner's delegation). Harness and fifteen implementations
      built and dry-run offline the same day (`eval/`, `eval/AUTHORING.md`): Y 5/5 and D 5/5 complete through fault and kill
      with nothing lost or duplicated; **P 0/5, stuck at `E_EFFECT_UNCERTAIN` after the fault or the kill** (protocol amendment 1,
      `general_runtime.py:331-332, 350-351`); P 5/5 when neither is injected. Owner decided 2026-11-04: **retry at restart** implemented in the
      reference runtime (holder liveness, attempts against the budget; foreign at-most-once); VAL-E-LIVE r2 PASS (`reports/live_gate_r2.md`);
      offline P 5/5, Y 5/5, D 5/5. Native binary keeps the old rule until its next republish (C5). Live run 2026-11-04 (`reports/eval_r1.md`): 45/45
      completed, zero duplicates, zero work lost, zero recovery tokens on every arm; P two restarts per run, fewer tokens (adapter
      isolation), fewest lines; amendment 3 (T5 check rule, shim start rows). Step 3 done; step 4 next.
- [ ] Goal reset step 4: preprint draft (question, system, measurements, limits; validator reports as appendix). **Draft 1 written
      2026-11-04** (`paper/preprint-draft-2026-11-04.md`, every number cites its receipt; related-work claims marked unverified);
      awaiting the owner's read; not submitted anywhere.
- [x] 2026-11-05: B3's conformance corpus (`tests/test_typed_conformance.py`, 1,035 cases, both engines) and detached calls
      (`design/detached-calls.md`, both engines; eval arm W, T6 lost 4 → 0) landed; the fault-window rows with the option on remain.
- [ ] RSI pass 2026-11-04 (`design/rsi-2026-11-04.md`): B3 conformance corpus + fault-window matrix for both engines; B1 `derive<T>`
      typed, validated, receipted model results; B2 retry as a declared effect property. B3's instrument built the same evening (owner: "you decide everything"): fault-window
      matrix on both engines; C5 ported the same evening (binary retries at restart, 37/37 rows match, republished last from a
      quiet host, `reports/quiet_bench_r2.md`); B1 research and plan written
      (`design/typed-derive-research.md`: `derive<T>` validated at the boundary with the foreign path's validator, invalid answers
      receipted and re-issued, CLI `--json-schema` as the provider-side half); B2 research and plan written (`design/retry-policy-research.md`). **B1 landed on the reference engine** the second evening
      window: `derive_i64`/`derive_bool`/`derive_choice` with invalid-answer markers and a re-issue bound; eval arm T offline 5/5;
      native port done the same night (49/49 matrix rows on both engines); republish declared pending (`benchmarks/PENDING_REPUBLISH.json`);
      a live run of T needs the owner's authorisation. **B2 step 1 landed** the same night on both engines (in-process re-issue of a
      provider failure before any response, bound 2, `provider-fault` markers); the bounds are host budgets on both CLIs (step 2, same night). B1 provider-side half: typed calls pass a JSON schema
      to the CLI per call, both engines; VAL-E-LIVE r4 PASS shows it live (`reports/live_gate_r4.md`). T6 fan-out task added to the eval offline (amendment 7). VAL-E-LIVE r3 PASS with the provider-fault case (`reports/live_gate_r3.md`).
