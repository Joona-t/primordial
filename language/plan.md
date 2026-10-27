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
