# Owner decisions — 2026-10-27 (night session, second machine)

Recorded by Claude on `claude/primordial-language-continue` from the owner's answers in
chat, before implementation. Each item quotes the option the owner selected. These are
decision inputs for implementation lanes and validators; nothing here is a completion claim.

## Live model gates

Question: run VAL-E-LIVE and VAL-X-EVAL tonight on the owner's Claude CLI subscription?
Owner: **"Not tonight."** Both gates stay excluded from unattended work. No live trial is
run, `PRIMORDIAL_LIVE_TRIAL` is not set, and the exclusion is reported, not inferred away.

## Host input boundary

Question: the 1 MiB host input file limit blocks the three 100k benchmark cases in both engines.
Owner: **"Raise to 16 MiB in both engines."** Decision inputs: the limit becomes 16 MiB
(16 × 1048576 bytes) for host input files in the Python reference runtime and the Rust
native runtime alike, matching the existing 16 MiB text value limit; documented in
`ops/decisions/native-input-boundaries.md` and SPEC; tests on both sides; the benchmark
protocol's 100k cases become measurable. Source, provider and IR limits are not changed by
this decision.

## Store semantics enforcement

Question: should the Python and Rust engines refuse a store whose declared
`store_meta.semantics` does not match them (today only `user_version` is checked)?
Owner: **"Yes, enforce it."** Decision inputs: a declared, mismatching semantics string is
`E_STORE_SEMANTICS` in every engine before any mutation; a store with no `store_meta`
(never migrated) keeps opening exactly as before; `user_version` checks are unchanged.
Three-engine change (legacy runtime, general runtime, native `durable.rs`) with parity tests.

## Lockfile policy for durable runs

Question: should a durable run with a store require a lockfile when it mints a new run identity?
Owner: **"Require --lock for new identities."** Decision inputs: minting a new durable run
identity without `--lock` is rejected before the store is opened (diagnostic registered);
resuming an existing run identity is unchanged; `check`, `run` without a store, and
`compile` keep the lock optional as today.

## Licensing

1. Copyright holder line: owner confirms **"Copyright 2026 Joona Tyrninoksa"** is correct for
   `language/NOTICE` and the package metadata.
2. Contribution terms: owner **adopts** inbound = outbound under Apache-2.0 §5 with a
   Developer Certificate of Origin 1.1 sign-off, no CLA, no copyright assignment
   (`language/LICENSE-PROPOSAL.md` §2). To implement as `language/CONTRIBUTING.md`.
3. SPDX headers: owner says **"Yes, add them"** — `SPDX-License-Identifier: Apache-2.0` on
   every Python and Rust source file under `language/`, with a test that keeps them present.
4. Notice bundle: owner says **"Yes, by default"** — `compile` writes the third-party notice
   bundle beside each native binary unless `--no-notices` is passed.

## Still excluded or unchanged

No public release, repository stays private, no paid API, no Zenith runtime on this
machine. The provisional 1.25x performance ratio remains unratified; no performance claim is
published.

## Performance gate

Question: measured native CPU is about 8.6x a hand-written Rust baseline on compute workloads
against a provisional 1.25x roadmap figure.
Owner: **"Keep 1.25x, report FAIL honestly."** The target is unchanged and unratified as a
published claim; VAL-C-BENCH reports its measurements beside it and fails while the gap stands.
Native optimization work pointed at by the measurements is permitted; no re-scoping.

## Branch and iteration policy for the night session

- Commits land on `claude/primordial-language-continue` only; nothing is merged to `main`
  and no pull request is opened. Owner: **"Keep pushing to my branch."**
- A lane still failing after a repair may receive **up to three repair rounds**, then is
  recorded as open with its evidence. Owner: **"Up to three repair rounds per lane."**
