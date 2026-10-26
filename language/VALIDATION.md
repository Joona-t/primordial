# Validation receipt — 2026-10-26

> **Checkpoint 2026-10-26:** execution stopped at the owner’s request. Native, proof
> and live implementation evidence is saved; independent gates and the full roadmap
> remain incomplete. Start with [resume notes](../ops/RESUME.md) and
> [current status](../ops/STATUS.md). Earlier sections retain their historical scope.

Base research commit: `99c5e4b2301a22c3f2aa03068366a172621bdb38`.
Implementation branch: `codex/primordial-language-core`.
Platform observed: macOS 27.0.1, arm64. No live model/API/provider calls.

## Executed checks

| Check | Observed result |
|---|---|
| `python3 -m unittest discover -s language/tests -v` | 37 test methods passed, Python 3.15.0; native tests ran |
| `python3.11 -m unittest discover -s language/tests -q` | Same 37 passed, Python 3.11.15; native tests ran |
| `PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q` | 122 existing tests passed; expected legacy deprecation warnings |
| Rust checker build | rustc 1.93.1, edition 2021, `-D warnings -O`; successful |
| Differential IR corpus | Both verifiers agree on 170 truncated prefixes + 200 seeded mutations; separate 19-case malformed corpus rejected |
| Native valid corpus | Demo and four explicit absence programs accepted |
| Four-process CLI demo | Paused at steps 4, 6, 7; completed at step 8; one local outbox entry and one completed simulated model effect |
| Process death during model call | Exit 23 after invocation; pending intent persisted; restart failed with E_EFFECT_UNCERTAIN, no publication |
| Process death before local commit | Exit 24 after uncommitted outbox insert; SQLite rollback observed; resume published once |
| Concurrent runners | Four independent processes, one run/store; one publication |
| Corrupt or missing evidence | Recovery failed before publication, including corruption of an ancestor |
| Corrupt journal | E_JOURNAL; no silent reinterpretation of malformed receipt |
| Source/adapter change, revoked grant | Resume rejected before executing further operations |
| `git diff --check` | Passed before final documentation/commit review |

The 37 count is unittest methods, not the total number of parameterized cases. The
370 differential samples are finite tests, not a proof. “Agrees” does not mean every
mutation is invalid: edits to valid literal text may correctly remain acceptable.
The original repository's entire research suite was not run.

## Measured reference baseline

See `benchmark-reference.json` and reproduce with:

```sh
python3 language/bench.py --rounds 30
```

105 statements, 3,653 source bytes, Python 3.15.0, deterministic stub, local SQLite:

| Operation | Median |
|---|---:|
| Parse + source check | 1.124 ms |
| Python IR verification | 0.162 ms |
| Fresh durable run | 53.972 ms |
| Replay completed run | 3.587 ms |

Fresh runs use 20 samples; other measurements use 30. Each fresh run uses a new
database. Startup is excluded, filesystem caching is not controlled, host load is
not isolated, and this is a microbenchmark rather than an agent productivity study.
No native execution backend or Rust execution comparison exists yet. These values
cannot support a “as fast as Rust” claim.

## Repository quality checks

`ls-check .` ran and failed on **preexisting** paid-API construction in
`tools/compaction_experiment.py:300` and `tools/genuine_compaction_runner.py:426`.
It also warned that the repository lacks a license. Those legacy research paths
were not invoked or rewritten by this language implementation.

`ls-check language` ran with **4 passes, 0 failures, 3 warnings**. It found no paid
API patterns. Warnings: license absent; subtree lacks its own `.gitignore` and
`BUGS_AND_ITERATIONS.md` (both are maintained at the parent repository root).
No claim that the repository-wide check is green.

UI contrast checks are inapplicable: this change has no graphical UI. The parent
instructions' `~/.Codex/docs/toolkit.md` was absent. The retrospective is preserved
in `REMEMBRANCE.md` and the root bug/iteration log.

## Remaining proof and product gaps

- Runtime and native checker are independently tested, not formally verified.
- Local outbox transactionality does not imply exactly-once external delivery.
- Stub-model interruption tests do not validate a live provider integration.
- Compact evicts a language binding; it is not measured LLM context compaction.
- The store is local/trusted, not encrypted, authenticated or resilient to a
  malicious owner replacing both the evidence and its journal references.
- No untrusted-adapter isolation, resource-scoped capabilities, reconciliation,
  concurrency language construct, complete absence algebra, or general functions.
- The native checker requires rustc for rebuilding; the Python interpreter has no
  third-party runtime dependencies. Native conformance is skipped if rustc is absent.
- CI/remote integration has not been run; this branch is local.

## 2026-10-26 — Paused checkpoint; independent native/proof/live gates open

This dated update preserves the earlier historical validation snapshots above.
The owner requested a stop, current-branch commit and push, then later resumption.
Five reference gates are accepted: core/simplicity, durable runtime, applications,
editor tooling and checked foreign interfaces. Native/proof/live implementation
receipts exist; none constitutes an independently accepted C/D/E gate.

Latest combined native-worker regression evidence is206 discovered language methods:
**205 passed,1 explicit live opt-in test skipped**, plus **122 original regressions
passed**. See [native receipt](reports/native_r1.md) and its retained post-codec log.
The separate authorized [live receipt](reports/live_r2.md) records **four actual
provider responses**; the default suite skip is not a substitute for those trials.
[Proof evidence](reports/proofs_r2.md) remains bounded by its documented model and
correspondence limits. Independent native audits were interrupted at the owner's
request; native audit completion and proof/live audits remain required.

Also unfinished: distribution, trace tooling, package locks, migrations,
reproducibility, Apache-2.0 text/notices for the new language only, equivalent-work
benchmarks, real held-out evaluation and first-use documentation. Repository PRIVATE
status was verified; current-branch commit/push is authorized but not asserted as
completed here. No public release or whole-roadmap acceptance follows from this
checkpoint. Follow [resume instructions](../ops/RESUME.md) and
[current status](../ops/STATUS.md); preserve all old failures and explicit limits.
