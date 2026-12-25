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

## 2026-10-26 — Resumed on a second machine; packaging slice (Claude)

The owner asked to continue from the checkpoint. Branch
`claude/primordial-language-continue` from `codex/primordial-language-core` at
`71c4c16`. Host: macOS arm64, **a different machine from the checkpoint host**:
Python 3.11.17 (uv) and 3.12.15 (Homebrew), Homebrew rustc/cargo **1.99.1**
(installed for this work; the checkpoint used 1.93.1), **no Lean**, no Zenith
runtime. Pinned crates fetched once with `cargo fetch --locked`; every build after
that ran `--offline --locked` against
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`.

| Check | Observed result |
|---|---|
| System `python3` (3.9.6) `unittest discover` | Not supported: 3.9 cannot import the `X \| None` annotations; 56 discovered, 12 failures, 25 errors. The package floor is 3.11; this is a prerequisite, not a defect. |
| Python 3.11, **no Rust, no Lean**, before changes | 148 discovered (native classes error in `setUpClass`); 2 failures + 16 errors, all toolchain refusals ("absence is not a skip"); 4 skips |
| Python 3.11, Rust 1.99.1, no Lean, **before changes** | **206 discovered, 195 passed**, 2 failures + 8 errors = the 10 Lean-dependent `test_contracts` methods, 1 explicit live opt-in skip. **Every native test passed** under a different rustc than the checkpoint. 70.0 s |
| Python 3.11, Rust 1.99.1, no Lean, **after changes** | **212 discovered, 201 passed**, same 10 Lean refusals, 1 live skip. 58.4 s. `reports/distribution_r1/language-suite-after-changes.log` |
| Python 3.12.15 (Homebrew), Rust 1.99.1, no Lean, after changes | 206 discovered: the 10 Lean refusals, `test_distribution` `setUpClass` error because Homebrew 3.12 has no setuptools (prerequisite, not a defect), and **4 `test_interop` HTTP failures: the loopback fixture missed its 3 s startup window under full-suite load and the test killed it (signal 9)**. `test_interop.py` alone under 3.12 and 3.11: **14 passed** each. Timing sensitivity under load, not reproduced in isolation; `reports/distribution_r1/language-suite-after-changes-py312.log`. 88.5 s |
| `tests/test_distribution.py` (Python 3.11, Rust) | **6 passed**, 11.2 s: sdist/wheel build and member inspection, fresh venv install, installed CLI from an unrelated cwd without `PYTHONPATH`, durable run/replay/`runtime-inspect`, installed `compile` + binary run with `PATH=/nonexistent`, notice bundle, SPDX selection. Two earlier failing iterations retained |
| `PYTHONPATH=tools python3.11 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q` | **122 passed** |
| `primordial notices` on this host | 116 crates for `aarch64-apple-darwin`; status **incomplete**: `system-configuration@0.5.1` and `system-configuration-sys@0.5.0` ship no license file in crate source; Homebrew rustc has no `share/doc/rust/COPYRIGHT*` inventory. Recorded, not resolved |
| `git diff --check` | Clean |

Artifact identities are in `reports/distribution_r1/build-receipt.json`
(wheel 60 members, sdist 98 members). The wheel's `METADATA` carries
`License-Expression: Apache-2.0`, both license files and `Requires-Python: >=3.11`.

What this does **not** establish: the Lean theorems were not re-executed here (no
pinned Lean 4.35.0 on this host; the checkpoint's proof evidence stands as recorded
there). Reproducible builds, the language lockfile, store migration, trace tooling,
first-use documentation and independent VAL-F-PACKAGE/VAL-F-LICENSE verdicts remain
open. Codex's interrupted native audits were not continued: their Zenith runtime is
not on this machine. The full native suite passing here under rustc 1.99.1 is
additional second-machine evidence for the native implementation, not an audit
verdict. `Cargo.toml` gained license metadata, so the frozen-source snapshot hash
those audits recorded no longer matches; the change is metadata only and
`Cargo.lock` is unchanged. See `reports/distribution_r1.md`.

## 2026-10-26 — Pinned Lean provisioned on the second machine; proofs re-executed (Claude)

The owner asked for Lean here. The release archive named in
`ops/lean-toolchain-receipt.json` was downloaded and its SHA-256 matched Codex's
recorded value exactly (`c0c6f34f…77c2`, 570,422,530 bytes); it was extracted in
full to `/private/tmp/primordial-proof-tools` (receipt:
`ops/lean-toolchain-receipt-second-machine.json`). Homebrew Python 3.15.1 was also
installed and is now the default `python3`; a gitignored `.venv` on 3.15 carries
setuptools for the packaging test.

| Check | Observed result |
|---|---|
| `lean --version` | `Lean (version 4.35.0, arm64-apple-darwin24.6.0, commit eb6cafb7…, Release)` |
| `python3.11 language/proofs/check.py --lean <pinned>` | `status: checked`. Core: 5 theorems, Authority: 5, CoreExamples: 4, all reporting only `propext` or no axioms; ContractModel compiles. `reports/proofs_second_machine/proofs-check.json` |
| `test_contracts.py` (Python 3.11, Rust, Lean) | **18 passed**, 10.0 s; the ten previously refusing methods now run. `reports/proofs_second_machine/test-contracts.log` |
| Full suite, Python 3.11.17, Rust 1.99.1, Lean 4.35.0 | **212 discovered, 211 passed, 1 explicit live opt-in skip, 0 failures.** 68.3 s. `reports/proofs_second_machine/language-suite-py311-rust-lean.log` |
| Full suite, Python 3.15.1 (Homebrew, project `.venv` with setuptools 84.2.1), Rust 1.99.1, Lean 4.35.0 | **212 discovered, 211 passed, 1 explicit live opt-in skip, 0 failures.** 77.0 s. `reports/proofs_second_machine/language-suite-py315-rust-lean.log` |

What this establishes: the checked theorems and the contract kernel reproduce on a
second machine with the same pinned Lean and a newer rustc. What it does not: a
proof only checks the proposition encoded (`proofs/README.md`); source-to-IR and
IR-to-native correspondence remain unproved; no live provider trial ran here; the
Lean install is in a temporary location and may vanish.

## 2026-10-27 — Reproducible builds slice (VAL-F-REPRO), second machine (Claude)

Receipt: `reports/reproducibility_r1.md`; design: `design/reproducibility.md`.

| Check | Observed result |
|---|---|
| Two clean roots, `primordial package` | Wheel and normalized sdist **byte-identical**; `package-compare` → identical, no input differences; raw sdists differ (diagnostic only) |
| Two clean roots, `primordial compile apps/indexer.prm`, separate fresh target dirs | **Identical binary SHA-256 and Mach-O UUID**; neither root path nor the Cargo registry path embedded; remaining absolute prefixes are toolchain-embedded `/rustc/…` and `/opt/homebrew/Cellar/rust/…` plus the fixed `/primordial-build/…` mapping. `reports/reproducibility_r1/two-root-evidence.json` |
| First native two-root attempt | **Different** hashes with remapping alone; cause was Cargo's path-dependency metadata hash; fixed by staging the runtime crate inside the build workspace. Failing log retained |
| Tamper / missing dependency | Flipped `Cargo.lock` checksum → `E_NATIVE_BUILD`, no output; empty `CARGO_HOME` offline → `E_NATIVE_BUILD`, no output; existing output → refused |
| `tests/test_reproducibility.py` (Python 3.11, Rust) | **5 passed**, 62.3 s |
| `test_native_*.py` after the staging change | All passed |
| Full suite, Python 3.11.17, Rust 1.99.1, Lean 4.35.0 | **217 discovered, 216 passed, 1 explicit live opt-in skip.** 166.2 s |
| Full suite, Python 3.15.1 (project `.venv`), Rust 1.99.1, Lean 4.35.0 | **217 discovered, 216 passed, 1 explicit live opt-in skip.** 140.2 s. `reports/reproducibility_r1/language-suite-py315-rust-lean.log` |

Limits: identity is shown across roots on one toolchain installation, not across
machines or rustc builds (the toolchain embeds its own paths); receipts are unsigned;
the epoch is an experimental constant, not a release timestamp; no independent
VAL-F-REPRO validation has run.

## 2026-10-27 — Module lockfile slice (VAL-F-LOCK), second machine (Claude)

Receipt: `reports/lockfile_r1.md`; design: `design/lockfile.md`.

| Check | Observed result |
|---|---|
| `tests/test_lockfile.py` (Python 3.11) | **9 passed**, 1.1 s, first run. Temporary three-module package through the real CLI: create, `unchanged` reuse, `check/run --lock`, durable `run --lock`; location-independent identical locks |
| Edited / missing / escaping dependency with `--lock` | `E_LOCK_MISMATCH` / `E_LOCK_MISSING` / `E_LOCK_ESCAPE`; in each case the requested store file was never created and `compile --lock` produced no binary |
| Tampered lock | `../outside.prm` → `E_LOCK_ESCAPE`; redirected path → `E_LOCK_INVALID`; two entries hard linked to one file → `E_LOCK_COLLISION`; digest edited without self-hash → `E_LOCK_INVALID`; wrong schema → `E_LOCK_SCHEMA`; other entry → `E_LOCK_ENTRY` |
| Diagnostic registry | `E_LOCK_*`, `E_PACKAGE_*`, `E_NATIVE_SPACE` added to `design/editor/diagnostic-codes.json` (the latter two groups had been unregistered) |
| Full suite, Python 3.11.17, Rust 1.99.1, Lean 4.35.0 | **226 discovered, 225 passed, 1 explicit live opt-in skip.** 143.2 s. `reports/lockfile_r1/language-suite-py311-rust-lean.log` |
| Full suite, Python 3.15.1 (project `.venv`), Rust 1.99.1, Lean 4.35.0 | **226 discovered, 225 passed, 1 explicit live opt-in skip.** 138.478 s. `reports/lockfile_r1/language-suite-py315-rust-lean.log` |

Limits: locks cover Primordial modules only, are unsigned, and have not been
independently validated.

## 2026-10-27 — Store migration slice (VAL-F-MIGRATION), second machine (Claude)

Receipt: `reports/migration_r1.md`; design: `design/migration.md`. Prechange fixture
built by the seed commit's own code: `tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite`
(SHA-256 `bffc5f60…5380`, paused at step 4 of 8).

| Check | Observed result |
|---|---|
| Seed store under today's engine (before any change) | `inspect` equals the seed's own inspect output; resume → paused at 7, complete at 8, identical replay; 1 outbox, 1 effect, 8 steps |
| `store-info` on the fixture | read-only; `primordial-core-1`, `user_version` 1, no declared semantics, logical hash stable across calls |
| `migrate --to meta-1` | backup created with equal logical hash; `user_version` still 1; inspect unchanged; resume to completion with 1 outbox row and identical replay; second `migrate` → `unchanged`, one receipt, backup untouched |
| Interrupted (`--fault before-commit`) | `E_MIGRATION_INTERRUPTED`; logical hash equal to the fixture; no `store_meta`; next `migrate` → `migrated`, `backup: reused`, one receipt |
| Unknown version 7 / empty file / `--to meta-2` / edited `semantics` / differing backup | `E_STORE_SCHEMA` (file bytes identical, no backup) / `E_STORE_EMPTY` / `E_MIGRATION_UNKNOWN` / `E_STORE_SEMANTICS` / `E_MIGRATION_BACKUP`; no change in each case |
| General inventory store | migrates (`user_version` 2); reference runtime and a freshly compiled native binary replay it identically |
| `tests/test_migration.py` (Python 3.11, Rust) | **8 passed**, 4.1 s |
| Full suite, Python 3.11.17, Rust 1.99.1, Lean 4.35.0 | **234 discovered, 233 passed, 1 explicit live opt-in skip.** 144.5 s. `reports/migration_r1/language-suite-py311-rust-lean.log` |
| Full suite, Python 3.15.1 (project `.venv`), Rust 1.99.1, Lean 4.35.0 | **234 discovered, 233 passed, 1 explicit live opt-in skip.** 141.942 s. `reports/migration_r1/language-suite-py315-rust-lean.log` |

Limits: engines do not enforce `store_meta.semantics`; only one additive migration
exists; no independent validation yet.

## 2026-10-27 — Night session: trace, licensing, benchmarks, independent validation and repairs, second machine (Claude)

Ten lane receipts and thirteen independent validator reports landed tonight; this section
transcribes their claims with sources. Nothing below is committed at the time of writing.
Owner decisions taken tonight are in `ops/decisions/owner-decisions-2026-10-27.md`; they are
decisions, not implementations. VAL-E-LIVE and VAL-X-EVAL were excluded by the owner ("Not
tonight"); Zenith runtime bookkeeping stays on the other machine.

Environment note: the pinned Lean 4.35.0 vanished from `/private/tmp` after a host reboot at
about 02:14 (`validation/proofs_scrutiny_r1/report.md` §0, `validation/native_continuation_r1` F3)
and was re-provisioned from the receipted source with matching archive hash
`c0c6f34f35ba1dcc5c4a5fd106fefab9eb5e8469712624dd2c868d51b63177c2` before the proofs
revalidation (`validation/proofs_revalidation_r1/report.md` §0, binary sha `d1d9c26a…8fcf`).

### Final verdicts after revalidation

| Target | Verdict | Source | Open items |
|---|---|---|---|
| VAL-F-PACKAGE | **PASS** | `validation/fgates_revalidation_r1` | — |
| VAL-F-REPRO | **FAIL** | `validation/fgates_revalidation_r1` | new D6 (medium): environment `RUSTFLAGS` (even empty) makes Cargo drop the `--config build.rustflags` remap; binary differs and embeds the registry path while `compile --json` still reports the full `path_remap`; assumption undocumented |
| VAL-F-LOCK | **PASS** (D3 closed) | `validation/fgates_revalidation_r1` | — |
| VAL-F-MIGRATION | **PASS** (D1 closed) | `validation/fgates_revalidation_r1` | new D5 (low): `migrate --backup <store>-journal` accepted; SQLite deletes it on commit while the receipt records it |
| VAL-C-NATIVE | **PASS** | `validation/native_revalidation_r1` | — |
| VAL-C-PARITY | **PASS** (F1 closed) | `validation/native_revalidation_r1` | — |
| VAL-C-IR-VALIDATION | **PASS** | `validation/native_revalidation_r1` | F2 open (low): 14 of 16 `E_IR_*` codes and `E_NATIVE_PANIC` unregistered in `design/editor/diagnostic-codes.json` |
| VAL-D-PURE | **PASS** | `validation/proofs_revalidation_r1` | — |
| VAL-D-AUTHORITY | **PASS** | `validation/proofs_revalidation_r1` | — |
| VAL-D-CONTRACTS | **PASS** with new D3 (medium) | `validation/proofs_revalidation_r1` | finite-proof translator refuses true obligations with unused binders (Lean `unusedVariables` lint under `warningAsError`) |
| VAL-F-TRACE | **PASS** | `validation/trace_revalidation_r1` | three low leftovers: non-dict `identity` rows traceback; reconciled-not-resumed run reads `error`; `x-goog-api-key`/`Ocp-Apim-Subscription-Key` escape the redaction heuristic |
| VAL-F-LICENSE | **PASS** | `validation/licensing_revalidation_r1` | one low: `notices.py` `copy_supplied` does not confine `SOURCE.json` paths (`..` entry copied outside the bundle, status complete) |
| VAL-C-BENCH | **FAIL** (honest, incomplete) | `validation/benchmarks_revalidation_r1` | 100k cases blocked by the 1 MiB host input limit; published `benchmarks/report.md`/`report.json` stale (run 1, schema 1); VAL-C-PARITY record was missing at that lane's time; three lows (duplicate `--timing` accepted by baseline; `parse_timing` accepts NaN/negative; baseline `E_CAPABILITY` unregistered) |
| VAL-F-DOCS | **not passed** in `validation/docs_r1`; repaired by `reports/docs_repair_1.md` | `validation/docs_r1` | eight doc defects addressed; **no second independent first-use trial yet** |
| VAL-E-LIVE, VAL-X-EVAL | **excluded**, open | owner decisions | not run tonight |

### Implementation receipts (lane self-tests; claims per receipt)

| Lane | Receipt | Observed result as claimed |
|---|---|---|
| Trace (VAL-F-TRACE) | `reports/trace_r1.md` | `tests/test_trace.py` 9 passed (first run failed one assertion: absent `--source` is `E_IMPORT`, not `E_HOST_IO`; log retained); store SHA-256 identical before/after every trace; complete/err/paused/uncertain/error statuses derived from rows; bodies and `argv`/`env` hidden by default; source mapping only on closure-hash match; legacy fixture traced by step; `test_runtime_v1` + `test_general_core` 55 passed |
| Trace repair | `reports/trace_repair_1.md` | three `trace_scrutiny_r1` defects reproduced then fixed (intent endpoint through `redact`; normalized key/part redaction plus URL userinfo/query stripping; WAL stores `immutable=1` when no live index, `side_files_created` reported); `tests/test_trace.py` 13 passed on 3.11 and 3.15 |
| Licensing inputs | `reports/licensing_r1.md` | `primordial notices`: complete, 116 crates, 0 unresolved, 2 caveats (Mullvad texts supplied with URL/tag/hash; rust-std supplied); hidden resource dir → incomplete; `tests/test_distribution.py` 7 passed |
| Licensing repair | `reports/licensing_repair_1.md` | NOTICE std-inventory sentence qualified; notices output race → `E_HOST_IO "Notice bundle output already exists"`; `compile --json` `path_remap` shows home as `~` (binary SHA-256 unchanged); `test_native_build` 4, `test_distribution` 8, `test_reproducibility` 6 passed; NOTICE SHA-256 `a4e85088…ba04` |
| Benchmarks (VAL-C-BENCH) | `reports/benchmarks_r1.md` | 30 cases, 27 valid, 3 failed (`ints/lists/text-n100000`, `E_LIMIT` > 1 MiB, both engines); compute CPU geometric mean **8.645x [8.578, 8.709]** the Rust baseline over 6 valid cases (2.5x–39x per case); durable 2.901x (1.18/1.97/10.5x at 10/100/1000 events; store 495 MB vs 3.9 MB at 1000); `tests/test_benchmarks.py` 19 passed. No parity claim |
| Benchmarks repair | `reports/benchmarks_repair_1.md` | type-strict comparator; `text` baseline `checked_add`; opt-in `--timing` measured kernel in native CLI and baselines (schema 2); `test_benchmarks` 25 passed; native execution/build/applications/durable 32 passed; scratch trial at a 64 MiB bound: 100k cases complete, ~19x/38x/53x (not product, not protocol evidence); 1 MiB bound left to the owner |
| Fgates repair | `reports/fgates_repair_1.md` | D1–D4 fixed with one regression test each: `--backup` naming the store → `E_MIGRATION_BACKUP`; `package` refuses symlinks (`E_PACKAGE_INPUT`); symlink loop → `E_IMPORT`/`E_LOCK_MISSING` on 3.11 and 3.15; +20 registry codes with a `test_editor` completeness test; `test_lockfile` 10/10, `test_migration` 9/9, `test_reproducibility` 6/6, `test_editor` 13/13 on both interpreters |
| Native repair | `reports/native_repair_1.md` | F1 closed: program-derived `host_recursion_frames`, raise-and-restore in `evaluate`; n=255 completes, n=256 `E_RECURSION` identical to native on 3.11 and 3.15; validator `depth_probe.py` 14 checks, 0 failed; `test_general_core` 33, `test_native_execution` 9 passed each; `test_contracts` and full suite not run (Lean absent at that time) |
| Proofs repair | `reports/proofs_repair_1.md` | D1 reproduced against `HEAD` (14 missing) and found already closed in the working tree by `fgates_repair_1`; `test_editor` 13 passed; `test_contracts` 8/18 with ten toolchain refusals (Lean absent at that time) |
| Docs repair | `reports/docs_repair_1.md` | eight `docs_r1` defects addressed in `README.md`, `SPEC-v1.md`, `apps/README.md`, each command executed through a freshly built and installed wheel; 13-row builtin and 17-row host-operation tables added; `test_distribution.py` 8 passed. Not a VAL-F-DOCS pass |

### Independent validation, first round (before repairs)

| Lane | Verdicts | Defects |
|---|---|---|
| `fgates_scrutiny_r1` | PACKAGE, REPRO, LOCK, MIGRATION all PASS on contract evidence | D1 `--backup` = store migrates with no real backup; D2 `package` dereferences symlinks; D3 symlink loop traceback on 3.11; D4 `E_NATIVE_BUILD`/`E_NATIVE_RESOURCES` unregistered |
| `native_continuation_r1` | NATIVE PASS, PARITY PASS with recorded deviation, IR-VALIDATION PASS; 637 checks, 467 native invocations; the 29 retained mismatches of the interrupted first-machine audits classified as validator oracle/fixture errors | F1 reference depth host-bound at 123 (Py 3.11) vs native 256; F2 `E_IR_*` unregistered; F3 caches gone after reboot (environmental) |
| `proofs_scrutiny_r1` | PURE, AUTHORITY, CONTRACTS **INCOMPLETE (not passed)**: no kernel on the host; static inspection, 5248-case authority mapping (0 mismatches) and 102 CLI scenarios done; `test_contracts` 8/18 | D1 fourteen `E_CONTRACT_*`/`E_PROOF_*`/`E_REFINEMENT` codes unregistered; D2 Lean absent |
| `trace_scrutiny_r1` | **FAIL** on one clause; 219/226 harness checks | uncertain foreign intent `endpoint` printed unredacted while claiming redaction; `Cookie`/`api-key`/`bearer`/URL query not redacted; WAL stores grow `-shm`/`-wal`, fail in a `0555` dir |
| `license_scrutiny_r1` | **PASS**; LICENSE byte-exact; 116/116 crates, supplied texts match fresh fetches | three lows: NOTICE std-inventory sentence false on Homebrew rustc; concurrent `notices` leaks raw `[Errno 17]`; owner items then unanswered |
| `bench_scrutiny_r1` | **FAIL** (honest, incomplete); statistics, identities, goldens reproduced exactly | 100k cases unmeasured (boundary exact at 1 048 577 bytes); `text.rs` unchecked `+=`; kernel derived not measured; `normalize()` equates `true`/`1`; PARITY record missing |
| `docs_r1` | **not passed**; all eight first-use actions completed and implementation matched behaviour | README false `E_NATIVE_UNAVAILABLE` sentence; `inspect` v0.1-only unstated; no builtin/host inventory; compiled-binary interface undocumented; grants, cwd assumption, build warning, `ops/` links |

### Second round (after repairs)

`fgates_revalidation_r1`: D1–D4 closed with the validator's own inputs (nine spellings and two
hard-link arrangements; six link placements; twenty-two loop placements on 3.11 and 3.15;
independent registry scan: 138 codes, 0 Python emission sites unregistered); new D6 and D5 above.
`native_revalidation_r1`: 838 checks, 423 native invocations; both engines stop at exactly 256
frames with identical code/message/span for nine recursion shapes; F2 still open.
`proofs_revalidation_r1`: Lean executed by the validator; 14 theorems, axioms `propext`/none;
10 scratch mutants rejected (3 only after silencing the lint); `test_contracts` 18/18; 110 CLI
scenarios with real Lean; D1 closed in the working tree but still missing at `HEAD`; new D3.
`trace_revalidation_r1`: all three defects closed; 222/226 and 86/89 checks; native-written store
traced `EQUAL`. `licensing_revalidation_r1`: three defects closed; one new low.
`benchmarks_revalidation_r1`: findings 2–4 closed; full protocol under the repaired harness
reproduced every statistic (27/30 valid, 647/647 timing lines); measured kernel-to-kernel compute
ratio **162.6 [158.7, 166.4]** beside full-process 7.74 at load 10–12; defect 1 open by owner
decision; target stays FAIL. Owner: "Keep 1.25x, report FAIL honestly."

### Full suite (integrator)

Full suite after all repairs (integrator, this machine, serial runs with Rust and the re-provisioned Lean present; logs in `reports/integration_round1_2026-10-27/`):

| Interpreter | Command | Result |
|---|---|---|
| Python 3.11.17 | `PRIMORDIAL_CARGO_TARGET_DIR=... PRIMORDIAL_LEAN=... PYTHONPATH=language python3.11 -m unittest discover -s language/tests -v` | 281 tests, 280 passed, 1 skipped (the explicit live subscription test), 151 s |
| Python 3.15.1 (`.venv`) | same command with `.venv/bin/python` | 281 tests, 280 passed, 1 skipped (same test), 157 s |

The count rose from 234 to 281 with the trace, benchmarks, repair and registry tests added tonight.

Limits: every row above is a lane's or validator's claim as written in its report; this section
re-verifies none of them. Identity and parity evidence is one machine, one toolchain
(Homebrew rustc 1.99.1, macOS arm64). Lean still lives under `/private/tmp` and can vanish again.
VAL-F-DOCS has no fresh-context rerun after the repair. The owner decisions (16 MiB input limit,
semantics enforcement, `--lock` for new durable identities, SPDX headers, default notice bundle,
CONTRIBUTING with DCO) are not implemented. No live provider trial ran. Nothing is committed.

## 2026-10-29 — Night session round 2: owner decisions implemented, validated and repaired (Claude)

Round 2 of the 2026-10-27 night session (03:00–13:00 local) implemented the eleven owner decisions in
`ops/decisions/owner-decisions-2026-10-27.md` and repaired the defects round 1 left open. This section was
written at integration on 2026-10-29 and transcribes receipts and validator reports with their sources; it
re-verifies none of them. Workflow `wf_f19fd481-62a`: six implementation lanes (`boundary_r1`,
`durable_policy_r1`, `licensing_closeout_r1`, `compile_hardening_r1`, `tooling_hardening_r1`, then
`spdx_headers_r1` serially), seven independent validators (five lane scrutinies, `docs_r2` as a fresh
first-use trial, `simplicity_r1`), then repair and revalidation rounds. VAL-E-LIVE and VAL-X-EVAL stay
excluded ("Not tonight"). Branch only, no PR.

How far the rounds got: the first attempt died at 06:30 on 2026-10-27 when every repair agent hit the
account's session limit; the integrator patched the orchestration script to tolerate a missing agent result
and resumed from cache. Repair and revalidation rounds 1 and 2 completed for all seven lanes. In round 3 the
repair receipts for `boundary_r1`, `compile_hardening_r1`, `durable_policy_r1` and `licensing_closeout_r1`
were written but their revalidations died on the model limit; repair 3 for docs and simplicity never ran;
repair 3 for `tooling_hardening_r1` edited `trace.py` and `test_trace.py`, left evidence under
`reports/tooling_hardening_r1_repair_3/` and died before writing its receipt. The integrator wrote
`reports/tooling_hardening_r1_repair_3.md` from that evidence and says so in it. **The final validated state
of every lane is its `*_revalidation_r2` report; every round-3 repair is unvalidated.**

Environment: the machine rebooted on 2026-10-28, which wiped `/private/tmp` (Lean, the shared Cargo target
and every lane's scratch). The integrator re-provisioned Lean 4.35.0 from the pinned URL on 2026-10-29
before running the suite; the archive hash
`c0c6f34f35ba1dcc5c4a5fd106fefab9eb5e8469712624dd2c868d51b63177c2` matches
`ops/lean-toolchain-receipt-second-machine.json`. The machine was shared and loaded (recorded loads 1.5–18)
during every benchmark run; each published report discloses its load.

### Final verdicts (revalidation round 2; round-3 repairs unvalidated)

| Target | Verdict | Source | Open after r2, and round-3 repair status |
|---|---|---|---|
| Owner 16 MiB host input boundary | **PASS**, both engines | `validation/boundary_revalidation_r2` | exactly 16 777 216 B complete, +1 B `E_LIMIT "Host input file exceeds 16 MiB"` with no store; native, 3.11.17 and 3.15.1 agree on 18 shapes; named pipe, SIGTERM during stall, 8 concurrent runs, 19 malformed JSON shapes clean |
| VAL-C-BENCH | **FAIL** (honest) | `validation/boundary_revalidation_r2` | compute geomean **13.575x [13.480, 13.672]** vs the unratified 1.25x, kernel 172.2x, durable 3.00x; 30/30 valid incl. 100k, 183/183 recomputation checks; published identities stale a third time (`native_src/src/cli.rs`, `durable.rs` edited 09:40:44 after the 09:21–09:31 run). Repair 3 reran and republished last (11:25–11:34; 13.40x [13.29, 13.51], kernel 173.7x, durable 2.93x, 23/23 identity checks; `reports/boundary_r1_repair_3.md`) — **unvalidated** |
| VAL-F-REPRO | **FAIL** | `validation/compile_hardening_revalidation_r2` | D6, D7, D8, D10 closed (one wheel `e0d42fe1…`, sdist `7ee7e211…`, binary `4e288e7d…`, bundle `52f19d9e…` across two cold roots with rival flags, profile and target spellings). FAIL on new D11: `CARGO_INCREMENTAL` / `CARGO_BUILD_INCREMENTAL` / config `[build] incremental` change the binary (`792861da…` → `ed49d4b7…`) while the result says `cleared_environment: []`, `release_profile.incremental: false`. Repair 3 claims D11 closed, hash-neutral (`reports/compile_hardening_r1_repair_3.md`) — **unvalidated** |
| VAL-F-DIAGNOSTICS | **PASS** | `validation/compile_hardening_revalidation_r2` | registry 154 codes, 0 unregistered (Python 138; Rust 91 quoted literals, 352 constructor sites); F2 closed; `E_NATIVE_UNAVAILABLE` registered, never emitted (observation) |
| VAL-C-IR-VALIDATION | **PASS** | `validation/compile_hardening_revalidation_r2` | bounds identical on 3.11.17 and 3.15.1 (127/254/128 by shape), explicit `E_LIMIT` at 700 and 2000 levels, native checker 513 accepted / 514 `E_IR_LIMIT`. Low D12: unannotated nesting > 128 passes `check`/`run`, `compile` refused `E_IR_LIMIT`. Repair 3 claims closed — **unvalidated** |
| COMPILE-NOTICES-DEFAULT (owner item 4) | **PASS** | `validation/compile_hardening_revalidation_r2` | `<output>.notices/` by default (213 files, output field `.`), `--no-notices` accepted on 3.11 and 3.15 (D9 closed), pre-existing dir/file/symlink refused before any build, D8 TOCTOU reprobe refused, incomplete bundle reported |
| VAL-F-MIGRATION (incl. owner semantics decision) | **PASS** | `validation/durable_policy_revalidation_r2` | `E_STORE_SEMANTICS` on legacy, reference and native before any write; never-migrated fixture byte-identical HEAD vs tree; N1 (D5 reopened), N2, N5 closed; 24 sidecar spellings refused before any write. Lows W1, M1 repaired in repair 3 (`reports/durable_policy_r1_repair_3.md`) — **unvalidated** |
| VAL-F-LOCK (incl. owner `--lock` decision) | **PASS** | `validation/durable_policy_revalidation_r2` | new identity without `--lock` → `E_LOCK_REQUIRED`, one message, no file, on both engines (native per `reports/simplicity_repair_1.md`); 16 tampered locks refused; 8 racers mint one identity; 114/125 with the 5 documented marks (binary cannot re-read module bytes; one code-name difference) |
| VAL-E-REPLAY | **PASS** | `validation/durable_policy_revalidation_r2` | O1, N3, N4 closed; 27 rejected invocations × 2 engines × lock/no lock leave no file in 108/108 runs; codes agree 24/27 (argparse rc 2, NaN, run-id/budget order remain). `--timeout` text low repaired in repair 3 — **unvalidated** |
| VAL-F-LICENSE (owner items 1–3) | **PASS** | `validation/licensing_closeout_revalidation_r2` | `CONTRIBUTING.md` states the adopted terms; LICENSE `cfc7749b…3d30` and NOTICE `a4e85088…ba04` equal HEAD; 106/106 in-scope sources headed, guard fails when headers are stripped; A closed. Low B (deep `SOURCE.json` RecursionError on 3.11) repaired in repair 3 (`reports/licensing_closeout_r1_repair_3.md`) — **unvalidated**; partial bundle dir after a refusal open by owner policy |
| VAL-F-DOCS | **PASS** | `validation/docs_revalidation_r2` | FAIL at `docs_r2` (8 defects, two high) and `docs_revalidation_r1` (7 lows, narrow); PASS at r2: seven first-use steps from the public documents alone, no wrong statement; eight low gaps listed (below). Repair 3 never ran |
| VAL-X-SIMPLICITY | **PASS** | `validation/simplicity_revalidation_r2` | FAIL at `simplicity_r1` (F1–F8); PASS at r1 and r2; surface 17 subcommands / 41 options / 154 codes; lows P1, P2 and carried N5 open. Repair 3 never ran |
| VAL-D-CONTRACTS | **PASS** | `validation/tooling_hardening_revalidation_r2` | D3 closed (`set_option linter.unusedVariables false` in the hashed generated source; `-DwarningAsError=true` kept; false obligations still `E_CONTRACT_PROOF` by `decide`); 156/157 probe checks per interpreter, the one FAIL a validator timing race; `test_contracts` 21/21 both interpreters |
| VAL-F-TRACE | **PASS** | `validation/tooling_hardening_revalidation_r2` | T1, T2, L1, B1 closed; 42 credential markers hidden by default; 69 symlink-loop sites clean. Low B2 (legacy `steps.step` / `effects.state` tracebacks) repaired per agent evidence in repair 3; receipt reconstructed by the integrator — **unvalidated** |
| VAL-C-PARITY | no round-2 claim | `validation/native_revalidation_r1` (round 1) | `reports/boundary_r1.md` said no record existed; `validation/boundary_scrutiny_r1` marks that outdated (contradiction, validator's side holds) |
| VAL-E-LIVE, VAL-X-EVAL | **excluded**, open | owner decision | not run |

### Verdict history per lane

| Lane | Scrutiny (round 1) | Revalidation 1 | Revalidation 2 | Round 3 |
|---|---|---|---|---|
| boundary_r1 | 16 MiB **FAIL** (reference still 1 MiB), BENCH FAIL | 16 MiB PASS, BENCH FAIL (identities stale, 2nd) | 16 MiB PASS, BENCH FAIL (stale, 3rd) | repair written, revalidation died |
| compile_hardening_r1 | REPRO PASS (D7, D8, D9 new), DIAG PASS, IR PASS | REPRO **FAIL** (D10), DIAG PASS, IR PASS | REPRO **FAIL** (D11), DIAG PASS, IR PASS (D12), NOTICES PASS | repair written, revalidation died |
| durable_policy_r1 | MIGRATION **FAIL** (N1), LOCK PASS, REPLAY **FAIL** (O1 native, N3) | all three PASS (N4, N5 new) | all three PASS (W1, M1, timeout text new) | repair written, revalidation died |
| licensing_closeout_r1 | LICENSE PASS (5 defects) | PASS (A new) | PASS (B new) | repair written, revalidation died |
| docs | `docs_r2` **FAIL** | **FAIL** (narrow) | **PASS** (8 lows) | repair never ran |
| simplicity | `simplicity_r1` **FAIL** | PASS (N1–N4) | PASS (P1, P2) | repair never ran |
| tooling_hardening_r1 | CONTRACTS PASS, TRACE PASS (T1, T2, L1) | both PASS (B1) | both PASS (B2) | repair applied without receipt; integrator wrote it from evidence |

### Implementation receipts (lane self-tests; claims per receipt)

| Lane | Receipt | Observed result as claimed |
|---|---|---|
| boundary_r1 | `reports/boundary_r1.md` | native `cli.rs` input file 16 MiB, config files still 1 MiB; `capabilities.py` `HOST_INPUT_FILE_LIMIT`, `read_input_file`; reference `__main__.py` switch left as a dry-run-clean patch (another lane's file), so the reference still answered `E_LIMIT "Source exceeds 1 MiB"` and `test_input_boundary` failed its reference half by design; protocol rerun 30/30 valid incl. 100k (18.5x/42.6x/49.3x), compute geomean 12.79x [12.68, 12.90], kernel 171.5x, durable 2.97x, gate FAIL; revalidation lows closed (duplicate `--timing` → `E_ARGUMENT`, `parse_timing` rejects NaN/negative/Inf, durable baseline up-front `E_PERMISSION`); `test_benchmarks` 29 passed on 3.11 and 3.15, `test_native_execution` 9 |
| compile_hardening_r1 | `reports/compile_hardening_r1.md` | D6 reproduced (`b3c6a20e…` → `ce621dde…`, 255 registry paths, receipt unchanged) then closed: RUSTFLAGS family cleared and recorded, remap via `CARGO_ENCODED_RUSTFLAGS`; bundle by default `<output>.notices/`; F2: 15 Rust codes registered, registry test scans `native_src/src/*.rs`; `MAX_NESTING=256`, `MAX_TYPE_NESTING=128`; `test_compile_hardening` 13/13, `test_editor` 13/13, `test_native_execution` 10/10, `test_reproducibility` 6/6 on both interpreters (first two runs failed on the lane's own expectations, logs kept). Left: `--no-notices` wiring (two lines in `__main__.py`) |
| durable_policy_r1 | `reports/durable_policy_r1.md` | `check_declared_meta` in legacy Store, GeneralStore, both inspectors and `durable.rs`; same tampered store refused on three engines, identical message, bytes unchanged (`parity.json`); `E_LOCK_REQUIRED` registered, refused before any file on the reference CLI; O1 on the reference; D5 sidecars `E_MIGRATION_BACKUP`; `test_migration` 10/10, `test_runtime_v1` 25/25, `test_native_durable` 16/16 on 3.11 and 3.15; `test_durable_policy` 4 native O1 subtests failing pending a `cli.rs` patch; `test_general_core` one error from another lane's parser bound. Declared impact: other lanes' tests minting identities without `--lock` now fail |
| licensing_closeout_r1 | `reports/licensing_closeout_r1.md` | `CONTRIBUTING.md` (Apache-2.0 §5 inbound = outbound, DCO 1.1, no CLA, no assignment, human signs off agent-assisted work), `LICENSE-PROPOSAL.md` §2 adopted, README paragraph; copyright line unchanged; `notices.py` `confined_path` refuses `SOURCE.json` paths that escape (`E_PACKAGE_INPUT`), reproduced first; `test_distribution` 9/9 on 3.11 and 3.15; installed wheel from a scratch venv: tampered records exit 1, restored complete 116/116 |
| spdx_headers_r1 | `reports/spdx_headers_r1.md` | 103 `.py`/`.rs` files headed by `tools/spdx_headers.py` (idempotent, second apply 0 changes, refuses BOM/coding files, shebang-aware); `tests/test_spdx_headers.py` 6 tests pin LICENSE `cfc7749b…3d30` and the NOTICE copyright line; line-1 readers verified through the real CLI; editor 13/13, reproducibility 6/6, native_execution 10/10, bytecode 7/7, native_transport 7/7, native_durable 16/16, interop 15/15, benchmarks 29/29; `test_distribution` 8/9 (durable test `E_LOCK_REQUIRED`, reproduced identically with every header stripped) |
| tooling_hardening_r1 | `reports/tooling_hardening_r1.md` | D3: `set_option linter.unusedVariables false` in the generated Lean, `-DwarningAsError=true` kept, six validator cases prove, false variants still `E_CONTRACT_PROOF`; existing proof-bearing approvals invalidated by design, inventory obligation `proof_sha256` `42964955…` → `98c6c71c…`; trace lows closed (identity rows `E_JOURNAL`, `reconciled` status, vendor key redaction); `contracts.py`, `providers.py`, `interop.py`, `lsp.py` resolve through `general.checker.resolve_path`; `test_contracts` 21/21, `test_trace` 16/16, `test_interop` 15/15, `test_providers` 3/3, `test_tooling_hardening` 3/3 on both interpreters |

### Repairs (claims per receipt; validator verdicts above)

| Lane, round | Receipt | Closed | Tests claimed |
|---|---|---|---|
| boundary 1 | `reports/boundary_r1_repair_1.md` | reference `--input-file` switch found already applied by the dead first attempt and verified equal to the patch; non-UTF-8 input `E_ENCODING` on both engines (native was `E_INPUT`); config bound message unified `"Host file exceeds 1 MiB"`; republished 13.24x [13.12, 13.37] | `test_input_boundary` 6/6 both; 8 related failures shown pre-existing and outside the lane |
| boundary 2 | `reports/boundary_r1_repair_2.md` | lane test hands the native half the lockfile it already minted; republished 13.58x [13.48, 13.67] with `run_flags` showing `--lock`, 22/22 identity checks | `test_input_boundary` 6/6, `test_benchmarks` 29/29 both |
| boundary 3 (unvalidated) | `reports/boundary_r1_repair_3.md` | `capabilities.parse_inputs` gives the reference the native codec's rules (2048 containers, non-finite and lone-surrogate refused as `E_INPUT`, decoder under `host_stack`): 21 malformed shapes × 3 engines 10/21 → 21/21; `report.py` lockfile sentence names both engines; republished 13.40x | `test_input_boundary` 8/8 both; `test_benchmarks` 29/29 |
| compile_hardening 1 | `reports/compile_hardening_r1_repair_1.md` | D7 (`CARGO_PROFILE_*` cleared, Cargo cwd = staged manifest, `RELEASE_PROFILE` pinned via `--config`, recorded as `release_profile`; baseline moved once `ff927d7d…` → `e7a67edc…`); D8 (`write_notices` owns only the directory it mkdirs); D9 found already wired by `licensing_closeout_r1_repair_1` | `test_compile_hardening` 17/17 both; `test_reproducibility` 6/6; `test_native_build` 4/4 |
| compile_hardening 2 | `reports/compile_hardening_r1_repair_2.md` | D10: artifact path taken from Cargo's `--message-format=json-render-diagnostics` report, `CARGO_BUILD_TARGET` cleared; hash-neutral; `--target <host>` pin measured not hash-neutral and declined | `test_compile_hardening` 20/20 on 3.11 only |
| compile_hardening 3 (unvalidated) | `reports/compile_hardening_r1_repair_3.md` | D11 (`CARGO_INCREMENTAL`, `CARGO_BUILD_INCREMENTAL` cleared, `--config build.incremental=false`; hash-neutral); D12 (`Checker.expr` applies the 128 type bound to inferred types) | `test_compile_hardening` 22/22 both; `test_native_build` 5/5 both; `test_native_general_ir` 7/7; `test_reproducibility` 6/6 |
| durable_policy 1 | `reports/durable_policy_r1_repair_1.md` | N1 (NFC-folded sidecar names, backup verified inside the transaction); N2 (`blob_hex`); N3 (`validate_inputs` / `admit_inputs` before the store opens); native O1 (`cli.rs::budgets` before `DurableHost::open`, superseding the patch) | `test_durable_policy` 5/5, `test_migration` 12/12 both; `test_native_execution` 10/10, `test_native_durable` 16/16, `test_runtime_v1` 25/25 |
| durable_policy 2 | `reports/durable_policy_r1_repair_2.md` | N4 (`--max-calls` with the other budgets); N5 (undecodable `store_meta` text → `E_STORE_SEMANTICS`, byte-identical message, `store-info` `invalid_utf8_hex`); adjacent `require_migratable` TypeError | `test_durable_policy` 6/6, `test_migration` 13/13 both; native_durable 16/16, native_execution 10/10, runtime_v1 25/25 on 3.11 |
| durable_policy 3 (unvalidated) | `reports/durable_policy_r1_repair_3.md` | W1 (read-only opens of a WAL store with no live index are `immutable=1` via one predicate `trace.no_live_wal_index`); M1 (one documented declaration rendering, `declaration_repr` / `text_repr`, 15/15 texts identical); `--timeout` says `"Positive deadline required"` on both engines | `test_durable_policy` + `test_migration` 22/22 both; native_durable + native_execution 26/26; runtime_v1 + trace 44/44 |
| licensing_closeout 1 | `reports/licensing_closeout_r1_repair_1.md` | durable test asserts `E_LOCK_REQUIRED` then locks; `compile --no-notices` wired in `__main__.py`; malformed `SOURCE.json` shapes → `E_PACKAGE_INPUT` (validator probe 43 cases, 0 tracebacks); SPDX sentences in CONTRIBUTING §5 and LICENSE-PROPOSAL §1 | `test_distribution` 10/10, `test_compile_hardening` 13/13, `test_spdx_headers` 6/6, `test_editor` 13/13 both |
| licensing_closeout 2 | `reports/licensing_closeout_r1_repair_2.md` | A: `validate_resource_record` checks `limits`/`notes` lists of strings and `ref.matches_cargo_vcs_info` boolean | `test_distribution` 10/10, `test_editor` 15/15, `test_spdx_headers` 6/6 both; validator probes rerun |
| licensing_closeout 3 (unvalidated) | `reports/licensing_closeout_r1_repair_3.md` | B: `supplied_resource` catches `RecursionError` → `E_PACKAGE_INPUT "not valid JSON"` on 3.11; 3.15 unchanged | `test_distribution` 10/10, `test_editor` 15/15, `test_spdx_headers` 6/6 both |
| docs 1 | `reports/docs_repair_2.md` | the eight `docs_r2` defects plus a ninth (`Missing` shadowed a builtin constructor in the SPEC inventory); `E_LOCK_REQUIRED` rule stated once per document, walkthroughs re-executed literally from the edited files | `test_distribution` 10 |
| docs 2 | `reports/docs_repair_3.md` | the seven `docs_revalidation_r1` defects (stale `--help` and `fmt` sentences, `proofs/` repository-only, contract paragraph, `if` expression and multi-field constructor in SPEC-v1, apps compile natively) | `test_editor` 15, `test_distribution` 10 |
| simplicity 1 | `reports/simplicity_repair_1.md` | F3 (native `lock.rs` verifies `--lock` and refuses to mint without it, reference's codes and messages); F7 (formatter rewritten to the documented layout, six shipped `.prm` rewritten layout-only); F8 (trailing commas and leading zeros refused); F5/F6 (every option documented, every argument has help); F1/F2/F4 confirmed closed by other lanes | `test_durable_policy` 5/5, `test_native_durable` 16/16, `test_native_applications` 3/3 both; `test_editor` 15/15; `test_applications` 17/17 after per-program locks |
| simplicity 2 | `reports/simplicity_repair_2.md` | N1/N2 (brackets tight after unary or bracket, one emission line); N3 (`read_lock` bounds module `bytes` to 0..=1 MiB → `E_LOCK_INVALID`); N4 (`STAGING_IGNORE` shared by `runtime_hash` and staging) | `test_editor` 15, `test_lockfile` 11, `test_native_build` 5 both |
| tooling_hardening 1 | `reports/tooling_hardening_r1_repair_1.md` | T1 (nullable key columns checked for text → `E_JOURNAL`); T2 (passphrase/jwt/assertion/otp, URL-shaped keys); L1 (`inspect_general`, `inspect_store`, capabilities root through `resolve_path`; loop root accepted like an absent root as native does) | `test_trace` 18/18, `test_tooling_hardening` 5/5 both |
| tooling_hardening 2 | `reports/tooling_hardening_r1_repair_2.md` | B1 (`require_text` over every column read in both schemas; artifact-body BLOB → verdict `not-text`); round-1 design sentence corrected | `test_trace` 19/19, `test_tooling_hardening` 5/5 both; registry + SPDX 7/7 |
| tooling_hardening 3 (unvalidated; receipt by the integrator) | `reports/tooling_hardening_r1_repair_3.md` | B2 per agent evidence: `require_step` (non-negative int) for legacy step columns, `effects.state` checked as text and as `pending`/`complete`; `repro-before-*` logs end `TRACEBACKS 11 of 30`, `repro-after-*` end `TRACEBACKS 0 of 30` | agent logs: `test_trace` + `test_tooling_hardening` `Ran 25 tests … OK` on 3.11 and 3.15; new test red against the pre-fix product (`failures=10`). Not rerun by the integrator |

### Documentation gaps still open after VAL-F-DOCS PASS (`validation/docs_revalidation_r2`, all low)

README/SPEC-v1 "same messages" for the binary's `E_LOCK_MISSING` (OS-error suffix differs); README trace
paragraph omits the `undetermined` status of a schema-1 store without `--source`; README grants paragraph
does not say a scoped `E_PERMISSION` fires after the store and run row exist; apps/README worker
`E_MAILBOX_EMPTY` sentence needs `expected: 2` (shipped `worker.json` gives `E_VERSION_CONFLICT`); README
names the Lean archive but gives no install step; README `fmt` sentence vs repository-only
`proofs/examples/pure_scope.prm`; SPEC-v1 `E_TYPE` row points at the wrong operand for a Text right
operand; `primordial package` recorded setuptools 79.0.1 while README and pyproject say 80.9+.
All eight closed 2026-10-29 in repair round 3 (`reports/docs_simplicity_repair_3_2026-10-29.md`; round-3 section
"Docs and simplicity repair round 3" below); not independently validated.

### Contradictions between receipts and validator reports

1. `reports/durable_policy_r1.md` says the native binary does not enforce the lock policy and a test asserts
   that; `validation/durable_policy_revalidation_r1` says both engines apply it (native per
   `reports/simplicity_repair_1.md`) and calls the receipt sentence stale. True when written, overtaken
   within the session; the validator's side holds.
2. `reports/boundary_r1.md` says VAL-C-PARITY has no validation record; `validation/boundary_scrutiny_r1`
   marks that outdated (`validation/native_revalidation_r1` exists). Validator's side holds.
3. `reports/compile_hardening_r1.md` claims `MAX_TYPE_NESTING=128` "matching the native checker";
   `validation/compile_hardening_revalidation_r2` D12 shows this true for annotations only. Repair 3 claims
   to close it; unvalidated.
4. `reports/tooling_hardening_r1_repair_1.md` claimed NOT NULL columns "are refused by SQLite itself";
   `validation/tooling_hardening_revalidation_r1` B1 shows a BLOB passes TEXT affinity. Repair 2 corrected
   the sentence in `design/trace.md`.
5. `reports/licensing_closeout_r1.md` claims `test_distribution` 9/9; `validation/licensing_closeout_scrutiny_r1`
   could not reproduce it (`E_LOCK_REQUIRED` from the durable-policy lane landed in between). Both true at
   their moments.
6. `validation/licensing_closeout_revalidation_r2` says `__main__.py` line 134 already catches
   `RecursionError`; `reports/licensing_closeout_r1_repair_3.md` finds no such handler in the tree (the
   pattern lives in `capabilities.py`, `contracts.py`, `interop.py`, `lockfile.py`, `lsp.py`,
   `contract_cli.py`). Receipt's side checked against the tree by its author; not re-verified by the
   integrator.
7. `reports/docs_repair_2.md` documented that the compiled binary "neither accepts nor enforces `--lock`";
   `reports/simplicity_repair_1.md` later made it enforce, and `docs_revalidation_r1`/`r2` confirm the
   documents were corrected and the engines agree. Sequencing, not error.
8. Three times a receipt published a benchmark report whose pinned hashes a later `native_src` edit
   invalidated before the validator ran (`boundary_scrutiny_r1`, `boundary_revalidation_r1`,
   `boundary_revalidation_r2`). No claim was false when written; parallel lanes make any identity claim
   perishable. The repair-3 run was taken last and reports no later `native_src` edit; no validator has
   checked that.
9. SPDX scope counted 103 files (receipt), 105 (scrutiny), 106 (revalidations): lanes added sources after
   the header lane ran; the guard test covers scope, not a number. Not a contradiction.

### Full suite (integrator, 2026-10-29)

| Interpreter | Command | Result | Log |
|---|---|---|---|
| Python 3.15.1 (`.venv`) | `PRIMORDIAL_CARGO_TARGET_DIR=… PRIMORDIAL_LEAN=… PYTHONPATH=language python -m unittest discover -s language/tests -v` | 362 tests, 361 passed, 1 skipped (`test_provider_live`, needs `PRIMORDIAL_LIVE_TRIAL`), 0 failures, 286 s | `reports/integration_round2_2026-10-29/suite-py3.15.1.log` |
| Python 3.11.17 | same command | 362 tests, 361 passed, 1 skipped (same live test), 0 failures, 254 s | `reports/integration_round2_2026-10-29/suite-py3.11.17.log` |

Discovered test count rose from 281 (round 1) to 362. Runs were serial, Rust (Homebrew cargo 1.99.1) and the
re-provisioned Lean 4.35.0 present, on 2026-10-29 after the two test fixes recorded in
`reports/integration_round2_2026-10-29.md`.

Limits: every row above is a lane's or validator's claim as written; this section re-verifies none of them.
Identity and parity evidence is one machine, one toolchain (Homebrew rustc 1.99.1, macOS arm64, Apple
system SQLite for the native binary). All benchmark runs were on a shared, loaded machine. Round-3 repairs
to five lanes have no independent verdict; VAL-F-REPRO's standing depends on one. Lean lives under
`/private/tmp` and has now vanished twice. Every lane's scratch under `/private/tmp` is gone with the
2026-10-28 reboot; the receipts' evidence directories under `reports/` are what remains. Nothing is
committed at the time of writing; the integrator commits after the suite.

## 2026-10-29 — Night session round 3: revalidations final, native optimization (Claude)

Round 3 of the night session ran on 2026-10-29 from about 07:00 to 14:16 local (workflow `wf_56175e4b-7be`, 13
agents, all completed). This section was written at integration on 2026-10-29 and transcribes validator reports and
receipts with their sources; it re-verifies none of them. Phase 1: five independent read-only revalidators on
committed HEAD `510e7db` of the round-3 repairs that round 2 left unvalidated (`boundary_r1`, `durable_policy_r1`,
`compile_hardening_r1`, `licensing_closeout_r1`) and of the integrator-reconstructed `tooling_hardening_r1` repair.
Those lanes had spent their three repair rounds, so these verdicts are **final for the branch**. Phases 2 and 3: one
implementation lane, `native_perf_r1` (iteration 1), optimized the native runtime under the frozen protocol
`ops/evaluation-protocol.md` revision 1; validator `bench_scrutiny_r2_iter1` judged it; three repairs followed, each
revalidated (`bench_scrutiny_r2_iter1_revalidation_r1`, `_r2`, `_r3`). The loop stopped after iteration 1 because a
product defect (N5) remained open after the third repair; no iteration 2 ran. VAL-E-LIVE and VAL-X-EVAL stay
excluded. Branch only, no PR. Nothing is committed at the time of writing; the integrator commits after the suite.

Environment: Python 3.11.17 and Python 3.15.2 (`.venv`, Homebrew python@3.15 upgraded from 3.15.1 since round 2);
Homebrew rustc 1.99.1, macOS arm64; Lean 4.35.0 at the pinned path. The round-2 records and the perf lane's
iteration-1 receipt say 3.15.1; every round-3 validator and the three repair receipts observed 3.15.2
(`validation/tooling_hardening_revalidation_r3` O12). The licensing validator's 16 GiB probe filled the disk between
about 10:16 and 10:25 (free fell from 17–19 GiB to 0.86–1.3 GiB); the compile and durable validators lost test and
probe runs to `E_NATIVE_SPACE`, kept them as failed attempts and reran once the reserve returned. The Mac mini ledger
was unreachable from this machine; entries are queued in `~/.claude/data/ledger-pending.jsonl`, not recorded. The
machine was shared by concurrent lanes during every benchmark run (loads 2.1–7.3 recorded in the reports).

### Final verdicts (revalidation round 3)

| Target | Verdict | Report | Evidence (one line, as the validator states it) |
|---|---|---|---|
| Owner 16 MiB host input boundary | **PASS**, both engines | `validation/boundary_revalidation_r3/report.md` | 16 777 216 B complete with byte-identical stdout on native, 3.11.17 and 3.15.2; 16 777 217 B `E_LIMIT "Host input file exceeds 16 MiB"` with no store, with or without `--lock`; `/dev/zero`, symlink loops (`E_HOST_IO`, no traceback), invalid UTF-8 at exactly 16 MiB, FIFO at 16 MiB+1, SIGTERM during a stalled read, 8 concurrent runs; `test_input_boundary` 8/8 on both interpreters; 252 CLI runs, 0 tracebacks; host-JSON 61/63 shapes agree on three engines (two new lows below) |
| VAL-C-BENCH | **FAIL** (honest, owner decision 2026-10-27) | `validation/boundary_revalidation_r3/report.md` (HEAD), then `validation/bench_scrutiny_r2_iter1_revalidation_r3/report.md` (optimized tree) | at HEAD `510e7db`: compute geomean **13.396x [13.289, 13.510]**, kernel 173.7x, durable 2.93x, 183/183 recomputation checks, but published identities stale a fourth time (8/39 unequal; `native_src/src/cli.rs` and `durable.rs` mtime 11:49:58 after the 11:34:44 publish; medium). After the perf lane: **4.149x [4.110, 4.193]** vs the unratified 1.25x, eight compute cases above 2x; identities current 39/39 incl. `entry_path`, two fresh roots equal the pins, `find -newer report.json` over every emitter and runtime source empty; the stale-identity defect is closed (N0) |
| VAL-F-REPRO | **PASS** | `validation/compile_hardening_revalidation_r3/report.md`; re-confirmed on the optimized tree by `bench_scrutiny_r2_iter1_revalidation_r3` | D11 closed: two cold roots with rival remap, incremental, target and profile spellings give wheel `6f270f1f…`, normalized sdist `0e91f51a…`, indexer `20f9f8d9…`, tiny `21ccf5be…`, 213-file bundle `52f19d9e…` byte-identical; `cleared_environment` exactly the 10/11 names; twelve incremental spellings give the control hash and a by-hand build without the pin differs (`13ca6b90…`); `test_reproducibility` 6/6, `test_compile_hardening` 22/22 on both interpreters. Optimized tree: ints `0a16758d…`, lists `f4d02cd1…`, text `23f59d0d…`, durable `3815ca6c…` identical across roots and equal to the pins; wheel `40baaec9…`, sdist `543e949f…`; 57/57 |
| VAL-F-DIAGNOSTICS | **PASS** | `validation/compile_hardening_revalidation_r3/report.md` | independent rescan: registry 154 codes, sorted, no duplicate keys; 91 quoted Rust codes (288 constructor sites, 74 distinct), 138 Python codes, 0 unregistered; `E_NATIVE_UNAVAILABLE` registered, never emitted; `test_editor` 15/15 on both interpreters |
| VAL-C-IR-VALIDATION | **PASS** | `validation/compile_hardening_revalidation_r3/report.md` | D12 closed: five inferred shapes check/run at 128 on 3.11.17 and 3.15.2 with identical JSON and compile natively; at 129 `E_LIMIT "Type nesting exceeds 128"` with a span, nothing written; native checker refuses hand-deepened IR (129 and 600 `E_IR_LIMIT`, 2028 `E_IR_SCHEMA`). New D13 (low-medium): explicit type argument depth 127–128 fails `compile` on rustc's `vec!` recursion limit; closed by `native_perf_r1` repair 1 per `bench_scrutiny_r2_iter1_revalidation_r1` (`rustvec_probe` 34/34, nest127 and nest128 compile). `test_compile_hardening` 22/22, `test_native_general_ir` 7/7, `test_native_build` 5/5, `test_general_core` 34/34 on both |
| COMPILE-NOTICES-DEFAULT (owner item 4) | **PASS** | `validation/compile_hardening_revalidation_r3/report.md` | `<output>.notices/` by default (213 files, output `.`, hash `52f19d9e…`) for relative and absolute outputs; `--no-notices` before or after the file argument gives `notices null`, no directory, binary hash unchanged; `--no-notices=0` refused; pre-existing dir/file/dangling symlink refused before any build; D9 stays closed |
| VAL-F-MIGRATION (owner semantics decision) | **PASS** | `validation/durable_policy_revalidation_r3/report.md` | M1 closed: 34 valid-text declarations render one message on reference 3.11, reference 3.15 and native, byte-equal to a message computed from the design rule; N5, N1/D5, N2 still closed; fresh APFS sidecar pass (ligature and Kelvin-sign casefolds exact, verified backups, foreign file/dir/db, hard link, symlink refused without mutation); fixture seed and Codex SQL dump byte-identical between `510e7db^` and HEAD; `test_durable_policy` + `test_migration` 22/22 on 3.11 and 3.15, `test_native_durable` 16/16 (second attempt; the first hit `E_NATIVE_SPACE` during the disk incident) |
| VAL-F-LOCK (owner `--lock` decision) | **PASS** | `validation/durable_policy_revalidation_r3/report.md` | round-1 lock matrix unchanged on fresh binary `467a6498…` (114/125, the 5 documented marks); `E_LOCK_REQUIRED` ordering: 13 single and double pre-open faults × both engines × lock/no lock name one code and create no file; a zeroed lock beats a missing grant; half-specified `--store`/`--run-id` `E_ARGUMENT` on both; odd store targets leave bytes and listings unchanged. Lows L1 and H1 recorded, not failing the target |
| VAL-E-REPLAY | **PASS** | `validation/durable_policy_revalidation_r3/report.md` | W1 closed: WAL store with no live index, `runtime-inspect` on 3.11, native and 3.15 creates no file, native lockless resume completes with the identical artifact, 8 concurrent lockless resumes intact; `--timeout` text closed: `0, -1, nan, inf, -0, 0.0, 1e400, 1e-400, infinity, NaN` give `E_BUDGET "Positive deadline required"` on both engines, no file; N3/N4/O1 still closed (249/259, one more row agrees than r2). Low H1: a hot rollback journal makes the lockless resume `E_HOST_IO` on both engines while `--lock` recovers the same identity |
| VAL-F-LICENSE (owner items 1–3) | **PASS** | `validation/licensing_closeout_revalidation_r3/report.md` | B closed: every deeply nested `SOURCE.json` shape (arrays and object chains 1000/100000 deep, under schema, `ref`, files item, notes/limits/repository) is one `E_PACKAGE_INPUT "not valid JSON"` line, stderr 0 bytes, 128/128 CLI runs and 54 function-level cases on 3.11.17, 0 tracebacks; negative control with the pre-repair handler still tracebacks, so the repair is the difference; 3.15.2: 128 CLI runs and 54 cases, 0 tracebacks, planted victims unchanged; LICENSE `cfc7749b…3d30`, NOTICE `a4e85088…ba04` equal HEAD; 106/106 sources headed; `test_distribution` 10/10, `test_editor` 15/15 on both. New low C (3.15 only); partial bundle dir after a refusal open by owner policy |
| VAL-F-TRACE | **PASS** | `validation/tooling_hardening_revalidation_r3/report.md` | the integrator-reconstructed repair-3 receipt matches the committed diff of `trace.py`/`test_trace.py` exactly; B2 closed on the validator's own tampers on 3.11.17 and 3.15.2: 22 legacy step-column values and 13 `effects.state` values are `E_JOURNAL` with the receipt's two messages in all four views; B1/T1 re-confirmed incl. NULL in every NOT NULL text column; 56/57 secret markers hidden by default; `test_trace` 20/20, `test_tooling_hardening` 5/5 on both; the round-3 test fails 10/10 against a mutant with the checks removed. Lows B3, B4 new, O3 carried |
| VAL-D-CONTRACTS | **PASS** | `validation/tooling_hardening_revalidation_r3/report.md` | `contracts.py` and `test_contracts.py` byte-identical to rounds 1 and 2; new eleven-function program: 10 true obligations (73 cases) prove with Lean 4.35.0 and approve under a host authority outside the root, 16 false obligations refused by `decide` with no output and no approval; wrong implementation, other closure, changed contract, rewritten payload, zeroed signature, cross-authority copy, self-approval, ancestor authority and six bad names refused; `proof_sha256` `98c6c71c…e331` identical on both interpreters and equal to round 2; `E_PROOF_TOOL` for a 4.34.0 impostor; SIGINT during approve 6/6 clean, SIGKILL leaves a temp dir and a running `lean` (O2, info); `test_contracts` 21/21 on both |
| VAL-C-PARITY | **PASS** (optimized tree) | `validation/bench_scrutiny_r2_iter1_revalidation_r3/report.md` | FAIL at `bench_scrutiny_r2_iter1` (P1 high, introduced by optimization O2; P2 medium), PASS at revalidations 1, 2 and 3. Final: `WHITE_SPACE` equals Rust's `White_Space` set (computed over all code points), 25 whitespace + 8 C0 + 4 non-whitespace spellings, 12/12 budget permutations, every scoped tampered-lock shape one code, message and exit status on both engines; corpus `core_parity` 161/161, sweeps 1188/1188, nesting 72/72, rustvec 34/34, foreign budget 3/3, durable 26/26; tests 70 + 34 OK on 3.11.17, lane list 152 OK on 3.15.2. New N5 (medium) open |
| VAL-F-DOCS, VAL-X-SIMPLICITY | **PASS** at round-2 revalidation 2, not revisited | `validation/docs_revalidation_r2`, `validation/simplicity_revalidation_r2` | repair round 3 done 2026-10-29 after the commit (eight docs lows, P1 closed, P2 found already closed; `reports/docs_simplicity_repair_3_2026-10-29.md`, not independently validated; see "Docs and simplicity repair round 3" below) |
| VAL-E-LIVE, VAL-X-EVAL | **excluded**, open | owner decision | not run |

### Verdict history per lane

Round-2 lanes (the round-3 column is their final verdict on this branch):

| Lane | Scrutiny (round 1) | Revalidation 1 | Revalidation 2 | Revalidation 3 (final) |
|---|---|---|---|---|
| boundary_r1 | 16 MiB **FAIL**, BENCH FAIL | 16 MiB PASS, BENCH FAIL (stale, 2nd) | 16 MiB PASS, BENCH FAIL (stale, 3rd) | 16 MiB **PASS**; BENCH FAIL (13.396x; stale, 4th; two new host-JSON lows). The stale pins were closed afterwards by the perf lane's republish |
| compile_hardening_r1 | REPRO PASS (D7, D8, D9), DIAG PASS, IR PASS | REPRO **FAIL** (D10), DIAG PASS, IR PASS | REPRO **FAIL** (D11), DIAG PASS, IR PASS (D12), NOTICES PASS | REPRO **PASS** (D11 closed), DIAG PASS, IR PASS (D12 closed; D13 new, closed later by `native_perf_r1` repair 1), NOTICES PASS; one new low (129-deep type argument `E_PARSE`) |
| durable_policy_r1 | MIGRATION **FAIL** (N1), LOCK PASS, REPLAY **FAIL** (O1, N3) | all three PASS (N4, N5) | all three PASS (W1, M1, `--timeout`) | all three **PASS** (W1, M1, `--timeout` closed; lows H1, L1 new) |
| licensing_closeout_r1 | LICENSE PASS (5 defects) | PASS (A) | PASS (B) | **PASS** (B closed; low C new, 3.15 only) |
| docs | `docs_r2` **FAIL** | **FAIL** (narrow) | **PASS** (8 lows) | not revisited; repair 3 done 2026-10-29 (eight lows closed, not independently validated) |
| simplicity | `simplicity_r1` **FAIL** | PASS (N1–N4) | PASS (P1, P2) | not revisited; repair 3 done 2026-10-29 (P1 closed, P2 already closed by the native lane's `lock.rs`; not independently validated) |
| tooling_hardening_r1 | CONTRACTS PASS, TRACE PASS (T1, T2, L1) | both PASS (B1) | both PASS (B2) | both **PASS** (B2 closed; lows B3, B4 new; O3 carried) |

Performance lane (`native_perf_r1`, iteration 1; three repair rounds spent):

| Round | VAL-C-BENCH | VAL-C-PARITY | VAL-F-REPRO | Report |
|---|---|---|---|---|
| Scrutiny of iteration 1 | **FAIL** (honest): 4.047x [4.016, 4.080] from 13.396x; identities current for the first time in four rounds (39/39, two fresh roots 4/4) | **FAIL**: P1 (high, O2 `scalar_list_valid` fast path skips the depth-129 check), P2 (medium, codegen bound one level lower, widens D13); lows O1–O3 | PASS (four binaries, wheel `73af35b6…`, sdist `211a23f0…` identical across roots) | `validation/bench_scrutiny_r2_iter1` |
| Revalidation 1 (after repair 1) | **FAIL** (honest): 4.121x [4.080, 4.157]; identities current 39/39; 183/183 | PASS: P1, P2, O1 closed (nesting 72/72, rustvec 34/34, D13 closed); O2, O3 open, O4 unverified | PASS (wheel `767feeee…`, sdist `34309b50…`) | `validation/bench_scrutiny_r2_iter1_revalidation_r1` |
| Revalidation 2 (after repair 2) | **FAIL** on two counts: owner decision (4.121x unmoved) and N0 (high): `report.*` stale, 27/39 identities, receipt sections "(in progress)", design record claims a republish that did not happen | PASS: O2, O3 closed (lock shapes 10/10, sweeps 1188/1188); N1–N4 new lows | PASS (wheel `e757c003…`, sdist `4f924230…`; hashes rightly differ from the stale pins) | `validation/bench_scrutiny_r2_iter1_revalidation_r2` |
| Revalidation 3 (after repair 3; final for iteration 1) | **FAIL** by owner decision only: 4.149x [4.110, 4.193]; N0 closed (39/39 incl. `entry_path`, `find -newer` empty) | PASS: N1–N4 closed; **N5 new (medium)**: `lock.rs` makes no module-set or module-hash statement though the embedded IR carries every module's source | PASS (wheel `40baaec9…`, sdist `543e949f…`) | `validation/bench_scrutiny_r2_iter1_revalidation_r3` |

### Implementation receipts (performance lane; claims per receipt, corrected where a later validator disagreed)

| Lane | Receipt | Observed result as claimed |
|---|---|---|
| native_perf_r1 (iteration 1) | `reports/native_perf_r1_iter1.md` | profiles taken before optimizing (`sample`, debuginfo scratch builds; malloc/free over 50% of kernel time, address `format!` + SipHash 10–16%, out-of-line helpers 8–14%; `reports/native_perf_r1_iter1/profiles/`); five mechanism-only optimizations one at a time (O1 lazy event addresses via `execution::Frame`; O2 inline scalars in `Value` with `Arc` heap data; O3 `BinOp`/`UnOp` enums, static span and type tables; O4 zero-copy text slices and byte-order comparison; O5 boxed `Control::Error`, one-buffer canonical JSON, `prepare_cached`), each checked for byte-identical stdout, journal rows and diagnostics against the pre-change binary; listed test files 137/137 on 3.11.17 and on the `.venv` interpreter (the receipt writes 3.15.1; the interpreter was 3.15.2) incl. new `test_native_perf` (5); protocol rerun and republished last: compute geomean **4.047x [4.016, 4.080]** (was 13.396 [13.289, 13.510]), kernel 25.42x [24.89, 25.90] (was 173.7x), durable 2.293x [2.268, 2.321] (was 2.934x); per case ints 2.07/2.38/3.61x, lists 2.25/3.22/7.27x, text 3.88/7.93/10.10x, durable 1.10/1.54/7.11x; kernel CPU at 100k ints 62.8 → 8.3 ms, lists 168 → 25 ms, text 2174 → 442 ms; 30/30 valid, identity 3/3. Validator: numbers reproduced to the sample and identities current, but **VAL-C-PARITY FAIL** on P1 (introduced by O2) and P2 (`validation/bench_scrutiny_r2_iter1`) |
| native_perf_r1 repair 1 | `reports/native_perf_r1_iter1_repair_1.md` | P1 (high): `value::validate` scalar-list fast path guarded by `depth < 128`; validator's 16 nesting edge cases 14/16 → 16/16 equal on shipped-compile binaries. P2 (medium): emitter renders every `Vec` as `Vec::from([…])`/`Vec::new()` (`rust_vec`), no `vec!` in generated programs; type nesting 127 and 128 compile (D13 closed, codegen bound = checker bound). O1 (low): `durable.rs::reserve` takes the caller's `E_BUDGET` text, derive path says `model-call` like the reference. Four new pins in `test_native_perf` (`NestingBounds` 3, `BudgetDiagnostics` 1); lane list + new file 141/141 on 3.11.17 and 3.15.2. Protocol rerun and republished last: compute geomean **4.121x [4.080, 4.157]** (movement vs 4.047 not isolated, loads differed), kernel 25.87x [25.42, 26.31], durable 2.318x [2.305, 2.330], 30/30 valid, identity 3/3, runtime `89829b73…`. Validated closed by `bench_scrutiny_r2_iter1_revalidation_r1` |
| native_perf_r1 repair 2 | `reports/native_perf_r1_iter1_repair_2.md` | O2 (T7 lock code name): `compile` embeds the entry path relative to the package root into the generated main; `lock.rs` makes the reference's `E_LOCK_ENTRY` statement word for word at the reference's position; non-text `entry_path` refused `E_LOCK_INVALID` on both engines (was a reference TypeError). O3 (CLI argument shapes): one host-option grammar (`primordial/host_options.py` after `cli.rs`); duplicate options `E_ARGUMENT "Duplicate option"`; `parse_args` inside the diagnostic boundary; repro 36/39 equal after. Binary identity now includes the compile-time entry path. The receipt was forced with Summary, Verification and Shared-record sections "(in progress)" and **no protocol rerun**: its "Files Changed" and `design/native-performance.md` announced a republish that did not happen (N0, high, `bench_scrutiny_r2_iter1_revalidation_r2`). The sections were completed as dated addenda by the repair-3 agent. O2 and O3 validated closed by revalidation 2 |
| native_perf_r1 repair 3 | `reports/native_perf_r1_iter1_repair_3.md` | N1: `host_options.counter` strips Rust's `White_Space` set only (the sets differ in exactly U+001C..U+001F). N2: `budget_from_args` judges `--timeout` → `--max-output-bytes` → `--max-calls` like `cli.rs`; `deadline` carries the finite/positive statement. N3: `lock.rs` makes the static module-entry statements (`bytes` range, `E_LOCK_ESCAPE`, "points at … instead of …") with the reference's words. N4: compile receipt and published candidates record `entry_path`. Repro 26 cases 8 → 24 equal; 2 new tests + 4 shapes in `test_native_perf` (20/20); related files 187/187 on 3.11.17 and 3.15.2. Repair-2 receipt completed, design record's false republish sentence corrected in place. Protocol rerun and republished last (13:45–13:53): compute geomean **4.149x [4.110, 4.193]** (kernel 26.06x [25.62, 26.48], durable 2.287x [2.271, 2.304]), per case ints 1.96/2.41/3.68x, lists 2.39/3.35/7.54x, text 4.05/8.28/10.32x, durable 1.10/1.53/7.09x; 30/30 valid, 818 samples, identity 3/3 per workload and 24/24 against a fresh compile, runtime `c848ad1e…`; `benchmarks/report.*` byte-identical to the evidence run. Validated by `bench_scrutiny_r2_iter1_revalidation_r3` (N0–N4 closed) **except** its limit sentence "a wrong module `sha256` stays the documented native limit (the binary carries no module bytes)", which N5 shows false |

### Open defects after round 3

| Defect | Severity | File | Lane, report | What closes it |
|---|---|---|---|---|
| N5: a binary accepts a tampered lock with a phantom or dropped module and a wrong module `sha256`/`bytes`; `lock.rs` makes no module-set or module-hash statement although the embedded IR carries every module's exact source text (sha256 and length equal the lock's) | **closed 2026-10-29** (was medium; closure hash intact in every case) | `language/primordial/native_src/src/lock.rs` | native_perf_r1, `bench_scrutiny_r2_iter1_revalidation_r3` | Closed the same day by the integrator, after the round's commit: `lock.rs` makes `E_LOCK_MISMATCH "Locked module … has changed"` from `ir.modules[].source` and `locked_load`'s `"Closure differs from lock; unlocked: […], unused: […]"` statement in the reference's order; `design/lockfile.md` and `design/native-performance.md` corrected in place with a dated N5 section, the repair-3 receipt given a correction note; `tests/test_native_perf.LockModuleStatements` pins eight tampered shapes equal on both engines and the one remaining disk statement (absent phantom: reference `E_LOCK_MISSING`, binary set statement). Republished last: compute geomean **4.197x [4.144, 4.246]** (repair 3: 4.149x [4.110, 4.193]; the intervals overlap and the only runtime change is one sha256 of each module's embedded source per `--lock` process start), kernel 26.12x [25.69, 26.54], durable 2.258x [2.223, 2.288]; 30/30 valid, 0 failed, 818 samples; identity agrees across the checkout and two fresh roots with fresh targets, runtime sources `8a6d503e…`; 17:04–17:12 local on 2026-10-29, load 2.95 → 3.13; `benchmarks/report.*` byte-identical to `reports/n5_lock_repair_2026-10-29/protocol-run/`; no `native_src`, backend, grammar or harness file newer than the publish. Suites: 385 tests on Python 3.11.17 (255 s) and 3.15.2 (263 s), 384 passed, 1 skipped (`test_provider_live`), 0 failures on both; the three new tests are `LockModuleStatements`; logs `reports/n5_lock_repair_2026-10-29/suite-py3.11.17.log`, `suite-py3.15.2.log` |
| 309–4300-digit integer literal in host JSON: `E_INPUT` on native (serde_json infinite f64) vs `E_INPUT_TYPE` on the reference (Python int) | **closed 2026-10-29** (was low) | `language/primordial/capabilities.py`, `native_src/src/codec.rs` | boundary, `boundary_revalidation_r3` | either `parse_inputs` refuses integer literals beyond f64 range as `E_INPUT`, or `codec.rs` stops treating them as non-finite |
| `{"n":-0}` for an `I64` parameter completes (0) on the reference, `E_INPUT_TYPE` on native (serde_json keeps `-0` as the float `-0.0`) | **closed 2026-10-29** (was low) | `native_src/src/codec.rs` | boundary, `boundary_revalidation_r3` | fold `-0` to the integer 0 in `codec.rs`, or refuse it in `parse_inputs` |
| H1: a hot rollback journal beside the store makes the lockless resume `E_HOST_IO "attempt to write a readonly database"` on both engines; `--lock` recovers the identity and removes the journal | **closed 2026-10-29** (was low) | `general_runtime.py` (`run_exists`/`read_only_uri`), `native_src/src/durable.rs` (`open_read_only`/`run_exists`), `design/lockfile.md` | durable_policy, `durable_policy_revalidation_r3` | decide whether the read-only `run_exists` open may roll a hot journal back, or document the `--lock` path as the recovery; both engines already agree |
| L1: the reference accepts numeric option spellings (`' 5'`, `'5 '`, `'5_0'`, `'٥'`, `'-0'`) that native refuses `E_BUDGET` | **closed 2026-10-29** (was low) | `__main__.py` (argparse `type=int/float`), `native_src/src/cli.rs` | durable_policy, `durable_policy_revalidation_r3` | observed on HEAD `510e7db` before the perf lane's `host_options.py` grammar landed; whether that grammar closes these spellings is not validated [unverified] |
| 129-deep explicit type argument reports `E_PARSE "Expected expression"` instead of the type bound's `E_LIMIT` (speculative generic-call parse swallows the Diagnostic and rewinds) | **closed 2026-10-29** (was low) | `language/primordial/general/parser.py:219-226` | compile_hardening, `compile_hardening_revalidation_r3` | let the type-argument Diagnostic propagate instead of rewinding; precision only, honest refusal today |
| Defect C: unvalidated extra keys under `ref` are copied verbatim into `third-party-notices.json`; on 3.15 a 100000-deep value there writes about 2·D² bytes (16 GiB observed until the disk was full), then `E_HOST_IO` ENOSPC honestly | **closed 2026-10-29** (was low) | `language/primordial/notices.py` | licensing_closeout, `licensing_closeout_revalidation_r3` | validate or drop keys `validate_resource_record` does not read |
| B3: `trace --source` on a legacy run with more step receipts than declared steps is an `IndexError` traceback | **closed 2026-10-29** (was low) | `language/primordial/trace.py:624` | tooling_hardening, `tooling_hardening_revalidation_r3` | bound the step index, refuse as `E_JOURNAL` |
| B4: `artifacts.body` NULL (NOT NULL bypassed by a schema rewrite) is a `TypeError` traceback in `describe_artifact`, both schemas | **closed 2026-10-29** (was low) | `language/primordial/trace.py:308` | tooling_hardening, `tooling_hardening_revalidation_r3` | `require_text` on the body before `len` |
| O3 (carried): split passphrase spellings (`pass_phrase`, `pass-phrase`, `passPhrase`, `PassPhrase`, `pass phrase`) not redacted by default | **closed 2026-10-29** (was low) | `language/primordial/trace.py` (`COMPOUND_WORDS` lacks `passphrase`) | tooling_hardening, `tooling_hardening_revalidation_r3` | add `passphrase` to `COMPOUND_WORDS`, or the owner rules split spellings out of scope |
| Perf-lane lows left undone by repair 3: double faults with a malformed budget spelling judged in different order; argparse's own refusals (unknown option, missing value, leading-dash value, abbreviation) exit 2 with usage text; `E_HOST_IO` OS text; reference text-mode format without `--json`; `bytes = 2^70` same code, different message | low | `runtime_cli.py`, `__main__.py`, `native_src/src/cli.rs`, `lock.rs` | native_perf_r1, `reports/native_perf_r1_iter1_repair_3.md`; itemised in `bench_scrutiny_r2_iter1_revalidation_r3` (`host_grammar_probe` 124/134) | owner decision on argparse surfaces; otherwise one grammar and one order on both engines |
| D13 | closed | `native_backend.py` | found by `compile_hardening_revalidation_r3`, closed by `native_perf_r1` repair 1 per `bench_scrutiny_r2_iter1_revalidation_r1` | none |

Carried owner-decision items (validators mark them `product_defect: false` or "owner decision pending"):
`diagnostic.source` differs on every error envelope (reference `.prm` path, native null or
`primordial-source://<closure>/<file>`); `E_HOST_IO` messages carry engine-specific OS strings; the wrong-program
lockfile `E_LOCK_MISMATCH` (native) vs `E_LOCK_ENTRY` (reference), observed on HEAD by `boundary_revalidation_r3`
and closed on the optimized tree by `native_perf_r1` repair 2 per `bench_scrutiny_r2_iter1_revalidation_r2`
(`lock_entry_probe` 10/10 word for word), the boundary validator's over-limit-input shape itself not re-run
[unverified]; partial notice bundle directory after a refused or interrupted run; the process-start floor (about
1.1 ms of the 3.0 ms per-process cost is the Security/CoreFoundation/SystemConfiguration/libsqlite3 frameworks
linked via reqwest/hyper-tls; now the floor of every n = 1000 ratio; removing it needs a per-program dependency
graph or a split runtime crate); durable `committed_output` O(n²) in derive count on both engines (the reference
`_committed_output_bytes` does the same; a memo would differ only under concurrent external modification of
already-read rows). Proposal from the perf lane, not implemented: a check that fails when any file under
`language/primordial/native_src` or `native_backend.py` is newer than `benchmarks/report.json` (stale identities
happened five times across rounds 2 and 3: `boundary_scrutiny_r1`, `boundary_revalidation_r1`,
`boundary_revalidation_r2`, `boundary_revalidation_r3`, `bench_scrutiny_r2_iter1_revalidation_r2`).

#### N5 closed after the round (integrator, 2026-10-29)

The validator's recommendation was followed as written. `lock.rs` finishes the reference's `verify_lock` module loop
(byte count and sha256 of each locked module against the embedded source text, the same bytes the lock hashed since
the frontend decodes strictly with no normalization) and makes `locked_load`'s module-set statement before the closure
hash. A library-built binary (no entry path) given another program's lock now answers with the set statement, the
reference's first statement at that point; `LockEntryParity` updated accordingly. The one statement left to the disk is
pinned, not hidden: an absent phantom file is `E_LOCK_MISSING` on the reference and the set statement on a binary,
which has no package root at run time. `lock.rs` is a runtime source, so the protocol was rerun with
`--fresh-root-targets --publish` as the last step (`reports/n5_lock_repair_2026-10-29/`): compute geomean **4.197x [4.144, 4.246]** (repair 3: 4.149x [4.110, 4.193]; the intervals overlap and the only runtime change is one sha256 of each module's embedded source per `--lock` process start), kernel 26.12x [25.69, 26.54], durable 2.258x [2.223, 2.288]; 30/30 valid, 0 failed, 818 samples; identity agrees across the checkout and two fresh roots with fresh targets, runtime sources `8a6d503e…`; 17:04–17:12 local on 2026-10-29, load 2.95 → 3.13; `benchmarks/report.*` byte-identical to `reports/n5_lock_repair_2026-10-29/protocol-run/`; no `native_src`, backend, grammar or harness file newer than the publish. Full suite:
385 tests on Python 3.11.17 (255 s) and 3.15.2 (263 s), 384 passed, 1 skipped (`test_provider_live`), 0 failures on both; the three new tests are `LockModuleStatements`; logs `reports/n5_lock_repair_2026-10-29/suite-py3.11.17.log`, `suite-py3.15.2.log`. Not independently validated (no validator ran after this fix); VAL-C-PARITY's N5 line above is the
integrator's claim with tests, not a validator's verdict.

#### The nine lows closed after the round (integrator, 2026-10-29)

Done solo the same evening, after N5, in the lanes' own test files; not independently validated. No `native_src`
file changed, so the published benchmark identities (`8a6d503e…`) are still current and no republish was needed.

| Low | What changed | Pinned by |
|---|---|---|
| 309–4300-digit integer, `-0` | The reference moved: `capabilities.parse_inputs` reads integer literals as serde_json does (`_integer_like_native`: `-0` is the float -0.0, a literal outside i64..u64 is an f64, one beyond f64 is non-finite and `E_INPUT`). The native codec cannot see the literal's text, so folding `-0` there would also accept `-0.0`; the reference's docstring already promised the native codec's strictness. `{"n":-0}` is now `E_INPUT_TYPE` on both | `test_input_boundary` (20/309/400/4300/5000-digit shapes and `-0` through both CLIs; the I64 `-0` case) |
| H1 hot journal | Documented, not changed: the read-only existence check cannot roll a hot journal back, that is the lockless policy working; `--lock` once recovers | `design/lockfile.md` 2026-10-29 H1 section |
| L1 numeric spellings | Already closed by the perf lane's `host_options.py` grammar (repair 3); verified now: all 16 of the validator's spellings answer identically on both engines | `test_native_perf.HostOptionGrammar` (L1 spellings added to `SHAPES` and `DURABLE`) |
| 129-deep explicit type argument | `parser.py`: the speculative `name<` parse lets an `E_LIMIT` propagate instead of rewinding to read `<` as a comparison | `test_compile_hardening.NestingBoundTests` (128 ok, 129 `E_LIMIT` with span on every interpreter; comparisons still parse) |
| Licensing defect C | `notices.validate_resource_record`: `ref` may carry only `kind`, `name`, `commit`, `matches_cargo_vcs_info`, `tag_object` (the keys the three shipped records use); `tag_object` must be a string; anything else is `E_PACKAGE_INPUT "… ref carries unexpected keys: …"` | `test_distribution` malformed-record cases (3 new × 2 record kinds) |
| B3 | `trace_legacy`: with a matched program, more receipts than declared steps or a step at or beyond them is `E_JOURNAL "Malformed step receipts: …"` before any indexing (O11 folds in) | `test_trace` (count, beyond, I64 MAX; both views; traces without `--source`) |
| B4 | `describe_artifact`: a NULL body is the `not-text` verdict with 0 bytes, as a BLOB is | `test_trace` (in-memory table and the legacy fixture with NOT NULL rewritten away, both views) |
| O3 | `passphrase` added to `COMPOUND_WORDS` | `test_trace` (seven split spellings hidden, four non-secrets visible) |

Full suite after these changes: 390 tests on Python 3.11.17 (264 s) and 3.15.2 (277 s), 389 passed, 1 skipped (`test_provider_live`), 0 failures on both; the five new tests are in `test_input_boundary`, `test_compile_hardening`, `test_trace` (3); logs `reports/lows_repair_2026-10-29/suite-py3.11.17.log`, `suite-py3.15.2.log`. Still open: the perf-lane lows (owner decision on argparse surfaces),
docs and simplicity repair round 3 (done below), the owner-decision inputs in `plan.md`.

#### Docs and simplicity repair round 3 (integrator, 2026-10-29)

The third and last repair round these two lanes may have (owner decision: three per lane), done solo after the
nine lows; receipt `reports/docs_simplicity_repair_3_2026-10-29.md`. **Not independently validated**: no
fresh-context first-use rerun and no simplicity revalidation followed. No `native_src` or emitter change, so the
published identities (`8a6d503e…`) are still current. Every sentence written was first re-derived from the
reference CLI in the session; the new `tests/test_docs.py` (`FirstUseClaims`, 8 tests) pins each behaviour and
the sentence that states it.

| Low | What changed | Pinned by |
|---|---|---|
| Docs 1 "same messages" | README compile section and SPEC-v1 lock paragraph: codes and messages shared except each engine's own OS text after `Lockfile cannot be read: `; the same sentences still claimed the binary "has no module sources", false since N5, and now describe the module and module-set statements; `design/lockfile.md` rule paragraph likewise | `test_docs` (reference prefix and `[Errno 2]`); native half `test_durable_policy:443` |
| Docs 2 `undetermined` | README trace paragraph names `undetermined` for a finished schema-1 run without `--source`, `paused` stays `paused`, `--source` distinguishes `complete` | `test_docs` (remembrance run to `complete`, both traces) |
| Docs 3 scoped refusal timing | README grants paragraph: effect names judged before the store opens (creates nothing); resource scope at the first host operation after the store and run row exist; `trace` shows `error` with no calls; the identity resumes later without `--lock` | `test_docs` (README `notes.prm`, both refusals, trace, resume to `complete`) |
| Docs 4 worker version 2 | apps/README quotes `{"queue":"jobs","expected":2}` and names `E_VERSION_CONFLICT` for the shipped `worker.json` | `test_docs` (enqueue, three worker runs, `version` = 2, both requests) |
| Docs 5 Lean install | README: download, check SHA-256, extract the `.tar.zst`, pass `<dir>/bin/lean`; pointer to `proofs/README.md` | `test_docs` (text) |
| Docs 6 `fmt` sentence | "every program in the four shipped locations that checks"; the repository-only `proofs/examples/pure_scope.prm` is named as a fixture kept at its recorded bytes, `E_FORMAT` | `test_docs` (six programs `changed: false`, fixture `E_FORMAT`) |
| Docs 7 `E_TYPE` row | SPEC-v1 repair guide: at an operator the message names the right operand's type as expected and the left's as received, points at the operator | `test_docs` (`copies - who` 4:17 and the mirror 4:14) |
| Docs 8 setuptools | README: `pyproject.toml` declares `setuptools>=80.9` (receipts record 84.0.0); only a PEP 517 front end enforces it; the direct call and `package` use the interpreter's setuptools and record it | `test_docs` (pyproject line, README text, `packaging.py` enforces no minimum) |
| Simplicity P1 | `formatter.py` `flush()` strips the line: a comment after a comma inside a bracket no longer leaves a trailing space; the eight documented sources unchanged | `test_editor.FormatterTests.test_comment_after_a_comma_inside_a_bracket_leaves_no_trailing_space` |
| Simplicity P2 | Already closed by the native lane's repair 3 and N5: `lock.rs:34,125-127` bound `bytes` to `0..=MAX_SOURCE_BYTES`, `:181-182` compare `bytes`/`sha256` with the embedded source. Recorded in `design/lockfile.md`; nothing edited in `native_src` | `test_native_perf.LockEntryParity.test_module_entry_statements_are_made_by_both_engines` (`bytes` −1 and 1 MiB+1 on both engines), `LockModuleStatements` (3); run this session: 4 OK |

Full suite after these changes: 399 tests on Python 3.11.17 (273 s) and 3.15.2 (278 s), 398 passed, 1 skipped (`test_provider_live`), 0 failures on both; the nine new tests are `test_docs` (8) and `test_editor` (1); logs `reports/docs_simplicity_repair_3_2026-10-29/suite-py3.11.17.log`, `suite-py3.15.2.log`.

### Contradictions between receipts and validator reports

1. `reports/native_perf_r1_iter1_repair_2.md` ("Files Changed") and `design/native-performance.md` ("Repair 2")
   said the protocol was rerun with `--publish` last. `validation/bench_scrutiny_r2_iter1_revalidation_r2` (N0)
   found `report.json` at 12:23 and `lock.rs`/`cli.rs`/`native_backend.py` at 12:56, no `protocol-run/` in the
   evidence, 27/39 identities. Validator's side held; repair 3 completed the receipt as dated addenda, corrected the
   design sentence in place and republished last; revalidation 3 confirms 39/39.
2. `reports/native_perf_r1_iter1_repair_3.md`, `design/native-performance.md:334` and `design/lockfile.md:266,282`
   say a binary carries no module sources or bytes (T3/T9), so a wrong module `sha256` cannot be checked natively.
   `validation/bench_scrutiny_r2_iter1_revalidation_r3` (N5) shows `compile --emit-ir` carries each module's exact
   source text and its sha256 and length equal the lock's. Validator's side holds; the three records are not yet
   corrected (open, N5).
3. The round-2 records, the round-2 suite log name `suite-py3.15.1.log` and `reports/native_perf_r1_iter1.md` say
   Python 3.15.1; every round-3 validator and the repair receipts observed 3.15.2. Integrator's reading: the
   project `.venv` was created from Homebrew python@3.15 3.15.1 (`.venv/pyvenv.cfg` says `version = 3.15.1` and
   names the 3.15.1 Cellar executable) but `.venv/bin/python` is a symlink that resolves through
   `/opt/homebrew/opt/python@3.15` to the Cellar's current 3.15.2, so a Homebrew upgrade between round 2 and round 3
   moved the interpreter without any change to the venv. Every 3.15 claim in round 3 is for 3.15.2.
4. `reports/boundary_r1_repair_3.md` (round 2) said its 11:25–11:34 publish was taken after the last `native_src`
   edit. `validation/boundary_revalidation_r3` found `cli.rs` and `durable.rs` with mtime 11:49:58
   (`durable_policy_r1` repair 3) and 8/39 identities stale. True when written, overtaken by a sibling lane within
   the quarter hour; fourth occurrence; closed only by the perf lane's republish.
5. `reports/compile_hardening_r1_repair_3.md` reported a pre-existing `test_general_core` error;
   `validation/compile_hardening_revalidation_r3` finds it gone after the integration fixture fix of
   `reports/integration_round2_2026-10-29.md`. Sequencing, not error.
6. The computed task text for `bench_scrutiny_r2_iter1` said the working tree was clean at the start of the round;
   the validator found the perf lane's uncommitted work, which is the expected state for validating it. Noted by
   the validator, not an error in the product.
7. Compute geomean movement across the perf lane's publishes (4.047 → 4.121 → 4.149) is called "not isolated from
   host load" by every receipt and every revalidation alike; no source claims it as an improvement. Recorded so the
   numbers are not read as one.

### Full suite (integrator, 2026-10-29, round 3)

| Interpreter | Command | Result | Log |
|---|---|---|---|
| Python 3.11.17 | `PRIMORDIAL_CARGO_TARGET_DIR=… PRIMORDIAL_LEAN=… PYTHONPATH=language python3.11 -m unittest discover -s language/tests -v` | 382 tests, 381 passed, 1 skipped (`test_provider_live`, needs `PRIMORDIAL_LIVE_TRIAL`), 0 failures, 262 s | `reports/integration_round3_2026-10-29/suite-py3.11.17.log` |
| Python 3.15.2 (`.venv`) | same command | 382 tests, 381 passed, 1 skipped (same live test), 0 failures, 268 s | `reports/integration_round3_2026-10-29/suite-py3.15.2.log` |

Serial runs on 2026-10-29 after the round's agents finished, Rust (Homebrew cargo 1.99.1) and the pinned Lean 4.35.0 present; the first run on each interpreter was green (no cross-lane leftovers this round). The 20 new tests are `tests/test_native_perf.py`. Receipt: `reports/integration_round3_2026-10-29.md`.

The integration receipt for this round is `reports/integration_round3_2026-10-29.md`.

Limits: every row above is a lane's or validator's claim as written; this section re-verifies none of them.
Identity and parity evidence is one machine, one toolchain (Homebrew rustc 1.99.1, macOS arm64, Apple system
SQLite for the native binary). No benchmark run was on a quiet machine; no revalidation re-timed a case (samples
were recomputed, not re-measured). The five round-2 lanes and `native_perf_r1` iteration 1 have spent their three
repair rounds; N5 and the lows above are open on the branch with no further repair round allowed under the owner's
rule. Scratch for this round is under `/private/tmp/<lane>/` (about 2.4 GB compile, 1.5–2.3 GiB per bench
validator, 489 MB licensing, 326 MB boundary, 150 MB durable, 15 MB tooling) and will vanish at the next reboot;
the receipts' evidence directories under `reports/` and `validation/` are what remains. Nothing is committed at
the time of writing.

## 2026-10-31 — Night round 4, phase A (Claude; owner launch "Launch phase A")

One workflow, six agents, 40 minutes, from `de4712b`; integration receipt `reports/round4_phase_a_2026-10-31.md`.
Phase B (the owner-decision items in `plan.md`) has not started.

### Verdicts

| Lane | Verdict | Evidence | Open after |
|---|---|---|---|
| VAL-F-DOCS revalidation r3 | **PASS** (fresh-context first-use from an installed wheel; eight r2 lows closed and re-verified) | `validation/docs_revalidation_r3` | four lows: DOCS-R3-1/2/4 (doc) and DOCS-R3-3 (product: zero-field constructor spelt `Read` or `Read()`); the lane's three repair rounds are spent, so they are recorded, not repaired |
| VAL-X-SIMPLICITY revalidation r3 | **PASS** (P1 25/25 fresh placements; P2 32 documents equal on both engines; surface unchanged vs r2) | `validation/simplicity_revalidation_r3` | Q1 (three reference-only disk lock statements documented as "the one"), O4 |
| Stale-identity guard | delivered, green at the republish | `reports/identity_guard_r1.md`, `tests/test_benchmark_identity.py` (7), `design/benchmarks.md` | the guard cannot see a change that leaves every hash equal |
| S13 lock corpus | delivered | `reports/lock_corpus_r1.md`, `design/lockfile.md` "Integrity checks, one list" (22 checks), `tests/test_lock_corpus.py` (24, 82 document runs) | F2, F3, L18 open and held by `expectedFailure` rows; **F1 closed** by the integrator (`lockfile.py` `entry` type guard) |
| Performance iteration 2, item 1 (pooled list buffers) | applied and republished last: compute geomean **4.038x [4.012, 4.064]** (from 4.197x, intervals disjoint), kernel 24.16x [23.76, 24.59] (from 26.12x), durable 2.282x [2.267, 2.298] (overlap); 30/30 valid; identities agree; runtime sources `5f69e2e4…`; `native_backend_sha256` now in the report | `reports/arena_r1.md`, `reports/arena_r1/apply.md`, `protocol-run/` | not independently validated (next bench scrutiny); the gate still fails against 1.25x; not a quiet machine (loads 2.6–6.9) |

### Open defects after round 4 phase A

DOCS-R3-1..4, Q1, O4, F2, F3, L18 as in the receipt's table; the perf-lane lows and every owner-decision item of
round 3 carry. Closed this round by the integrator after the lanes: F1 (medium) and the test loader path.

Full suite after the round: 430 tests on Python 3.11.17 (258 s) and 3.15.2 (450 s), 427 passed, 1 skipped (`test_provider_live`), 2 expected failures (`test_lock_corpus` F2, F3), 0 failures on both; the 31 new tests are `test_benchmark_identity` (7) and `test_lock_corpus` (24); logs `reports/round4_phase_a_2026-10-31/suite-py3.11.17.log`, `suite-py3.15.2.log`.

Phase B decision sheet: `ops/decisions/owner-decisions-2026-10-31.md` (2026-10-31), 24 owner items gathered from rounds 2–4
with evidence pointers and defaults; no code change, no validation claim, build waits for annotations.

Environment note, 2026-10-31 11:22–11:41: before the decision-sheet commit both full suites were red (3.11: 9 failures, 22 errors;
3.15: 31) with no source change since `03fbe35`: every natively compiling test failed in `setUpClass` with `E_NATIVE_BUILD`, libsqlite3-sys's
`bindgen.rs` missing from the shared Cargo target under `/private/tmp` (its build-script `out/` was emptied at 11:23 while the suite ran; other
build dirs in that target were touched at 08:45 and 10:38 by processes outside this session). Repaired with `cargo clean -p libsqlite3-sys`
in both profiles; the 14 affected modules rerun green on 3.11.17 and 3.15.2 (161 tests each, OK, 2 expected failures). Logged as an open
failure (prevention: owner decision E6, a target outside `/private/tmp`, and a lock on the target root before a suite builds).

## 2026-10-31 — VAL-E-LIVE live gate r1 (owner-authorised, goal reset step 1)

Owner goal reset (chat, 2026-10-31): the goal is a real-task agent program that survives a kill mid-run with nothing lost
and nothing duplicated, shown by VAL-E-LIVE and VAL-X-EVAL; order of work: live gate, quiet benchmark, VAL-X-EVAL comparison,
preprint; no repair rounds on lows until step 1 has a verdict; 1.25x parked. VAL-E-LIVE and VAL-X-EVAL are no longer excluded.

| Target | Verdict | Source | Notes |
|---|---|---|---|
| VAL-E-LIVE | **PASS** (attempt 1 of 3; self-run, **not independently validated**) | `reports/live_gate_r1.md`, evidence `live-trials/evidence/run-003/` | 23/23 assertions; two real calls to the installed Claude CLI 2.1.308 (first-party `claude.ai`, `max`), both `PRIMORDIAL_LIVE_OK: 7`, model `claude-opus-5-5`; provider wall 3.3 s + 2.5 s, gate 7.9 s; restarts and replays made no further call; no paid API, no Codex adapter exists; Python 3.11.17; load about 4 |

## 2026-10-31 — Goal reset step 2: quiet benchmark (`quiet_bench_r1`)

One protocol run started with nothing else on the machine (1-minute load 1.15 at start after a 40-minute wait for four
consecutive samples under 1.5; the run's own fresh-root builds then took the load to 5.23 for two minutes and the timed phase ran at
1.69–1.94; logged before, during and after in `reports/quiet_bench_r1/`). Published last with the owner's F3 fix on it.
**VAL-C-BENCH: FAIL** against the parked 1.25x: compute geomean **4.152x [4.134, 4.170]** (loaded publish earlier that day: 4.038x
[4.012, 4.064], disjoint), measured kernel 23.67x [23.37, 24.01], durable 2.271x [2.243, 2.299]; 30/30 valid; identities agree on
checkout and two fresh roots (runtime sources `fc2f76bb…`). Load moves the published ratios by a few percent in both directions; this
run is the reference point. Receipt `reports/quiet_bench_r1.md`. Self-run, not independently validated. F3 closed (corpus row passes on
both interpreters; F2 remains the one expected failure).

## 2026-11-01 — Goal reset step 3: VAL-X-EVAL protocol frozen, implementations frozen, finding before any live run

Protocol `design/eval-protocol.md` drafted 2026-10-31 (9da0286) and frozen 2026-11-01 (103f7bd) at the owner's delegation; DBOS 3.4.0
on SQLite over Temporal (in-process durability, so the kill means the same thing in every arm); five tasks; one generated `claude` shim
first on PATH injects the kill at the start of call k and a provider exit at call j identically in every arm and logs every call's usage;
one supervisor (restart the same command, at most three times). Harness and fifteen implementations in `eval/` (`FROZEN.md` hashes,
`requirements.lock`, `AUTHORING.md`, offline test `tests/test_eval_harness.py`).

| Target | Verdict | Source | Notes |
|---|---|---|---|
| VAL-X-EVAL | **not run live**; offline dry runs only (stub shim, never evidence) | `eval/AUTHORING.md` | Y 5/5, D 5/5 complete through fault and kill, zero duplicates, zero work lost, zero recovery tokens; **P 0/5**, every cell stuck at `E_EFFECT_UNCERTAIN` after the fault; P 5/5 with neither event injected; kill-only T1: stuck the same way |

Finding (protocol amendment 1): a restart that finds a `derive` intent without a receipt returns `E_EFFECT_UNCERTAIN` and never retries
(`general_runtime.py:331-332`); every provider failure, a non-zero exit included, becomes that retained intent (`general_runtime.py:350-351`);
`reconcile --attest` records an observed response and never permits a retry (`runtime_cli.py:76-80`). A kill that lands during a model
call, the common case for an agent whose run time is mostly model time, therefore leaves the run stuck. This is the runtime's uncertainty
rule, not a program defect, and it stands against the goal statement ("be killed mid-run, and resume with nothing lost and nothing
duplicated"). Owner decision pending before live runs: `derive` retry-at-restart (one duplicated model call possible in the
response-to-commit window; foreign calls and publish keep at-most-once), or run as the runtime stands and report P as not completed.
Self-run, not independently validated.

## 2026-11-04 — Retry at restart for `derive` (owner decision "Add derive retry"); VAL-E-LIVE r2

Owner decision (chat, 2026-11-04) on the step-3 finding: a model call whose intent has no receipt is retried by a later run once the
host that issued it is gone. Implemented in the reference runtime (`general_runtime.py`, `_derive`): the intent records `attempts` and
`holder` (pid plus a per-host token); `holder_alive` checks the pid on this machine, or the live-host table for this process; a live
holder's call is never duplicated (`E_EFFECT_UNCERTAIN` as before, so two concurrent runners still stop at the pending intent); each
attempt counts against `--max-calls`; a malformed holder is never retried; foreign calls keep at-most-once; `reconcile` still supplies an
observed receipt instead of a retry; a child's recorded failed await stays terminal. Docs: SPEC-v1 `derive` row, README, design/runtime.md,
design/trace.md, design/live.md, live-trials/README.md. Tests: `test_runtime_v1` (two new: retry once with attempts 2; retry counted
against the budget), `test_trace` (second run retries on a copy of the traced store), the crash matrix (restart completes with one call),
the live harness, `test_eval_harness` (the P cell through fault and kill is now the guard).

| Target | Verdict | Source | Notes |
|---|---|---|---|
| VAL-E-LIVE r2 | **PASS** (attempt 2 of 3; self-run, **not independently validated**) | `reports/live_gate_r2.md`, evidence `live-trials/evidence/run-004/` (attempt 1 kept in `run-004-attempt-1/`) | 27/27; three real calls (3.4 s, 3.5 s, 3.0 s), model `claude-opus-5-5`; the restart after exit 74 retried once, committed one receipt, published once, no third call; attempt 1 failed on the harness's one-call budget (`E_BUDGET` on the retry: the budget working) |
| VAL-X-EVAL offline (stub shim, never evidence) | P 5/5, Y 5/5, D 5/5; zero duplicates, zero work lost, zero recovery tokens | `eval/AUTHORING.md` | unchanged implementations; P two restarts per run, Y and D one |

**Pinned engine difference (closed the same evening by the port below; kept as recorded):** the compiled binary still refuses a receipt-less intent on restart
(`durable.rs:619`, "no automatic retry") and does not record `attempts`/`holder`; the benchmark baseline mirror (`benchmarks/baseline/src/bin/durable.rs:221`)
likewise. A store with a pending model-call intent is retried by the reference and refused by the binary until then. The native tests
(`test_native_transport_integration`, `tests/native_durable/run.py`) still assert the old rule for the binary on purpose. The v0.1 runtime
(`runtime.py`, schema-1 workflows) is unchanged and keeps reconciliation-only. Owner decision sheet item C5 queues the native change for the
next republish (identity guard: any `native_src` edit re-stales the quiet publish).

## 2026-11-04 — VAL-X-EVAL r1 live (goal reset step 3, owner-authorised "Run live now")

| Target | Verdict | Source | Notes |
|---|---|---|---|
| VAL-X-EVAL | **run; tie at zero** (self-run, **not independently validated**) | `reports/eval_r1.md`, evidence `eval/evidence/run-001/` | 45 cells (5 tasks × P/Y/D × 3 replications), all completed; duplicated side effects 0, work lost 0, recovery tokens 0 in every cell; 342 real calls plus 45 faults and 45 kills; 33 minutes; P two restarts per run, Y and D one; P about 22 % fewer tokens, attributed to the adapter's isolated working directory, not durability; one answer-format event (T5 D rep2, amendment 3) and one call unlogged after the arm's own timeout (T2 D rep2, tokens unknown) |

Wins and losses as the protocol requires: P wins on zero duplicates without author-ordered effects, fewest lines, and tokens (adapter
isolation); P loses on two restarts per run instead of one, on authoring cost, and on having needed the retry at all (amendment 1);
the primary measures separate nothing at n = 3. Limits in the report §6. Next is goal reset step 4, the preprint draft.

## 2026-11-04 (evening) — RSI pass: fault-window matrix on both engines (B3 instrument)

Owner: "you decide everything; set a dynamic workflow for the next 2 hours". Built the instrument that would have found the retry gap
in round 1: `tests/test_fault_windows.py` generates one row per journaled host operation × interruptible phase from the runtime's
effect table (37 rows, two documented non-windows) and asserts interrupt, restart, replay with the expected journal, outbox, state,
mailbox and call counts; `tests/test_fault_windows_native.py` runs the same rows against the compiled binary. `design/fault-windows.md`
is the generated table.

| Target | Verdict | Source | Notes |
|---|---|---|---|
| Fault-window matrix, reference | 37/37 rows pass | `tests/test_fault_windows.py` | one semantics finding encoded as a row: a child model call's receipt loss or provider fault is a terminal `Err` with no retry while its intent stays uncertain (B2 open question); `await_derive`/`cancel_child` have no post-commit hook (benign) |
| Fault-window matrix, binary | 33/37 match the reference; 4 rows differ exactly as C5 predicts | `tests/test_fault_windows_native.py`, `DIVERGENCE` | the binary's pre-retry rule on `derive` × {after_intent, after_response, provider_fault} and `spawn_derive` × after_intent; nothing else differs |

Also: the eval runner writes `timings.json` per cell (harness stage costs were the one unmeasured row of the RSI budget). Self-run,
not independently validated.

## 2026-11-04 (late evening) — C5 done: the compiled engine retries at restart; republished last from a quiet host

Owner: "you decide everything; set a dynamic workflow for the next 2 hours". The binary's `reserve` now carries the reference rule:
an intent without a receipt whose last holder is gone is re-issued, each retry journaled as a marker row `<address>/retry/<n>` with the
new holder (the budget stays a row count on both engines; the first port's `attempts` field summed by parsing every intent was
quadratic and timed out `durable-n1000`, caught by the republish's validity check), a live holder's call is never duplicated, foreign
calls keep at-most-once, stored intents are parsed with the unbounded parser (a deep input fixture caught serde's default depth).

| Target | Verdict | Source | Notes |
|---|---|---|---|
| Fault-window matrix, binary | **37/37 semantics rows match the reference** | `tests/test_fault_windows_native.py` (`DIVERGENCE` empty) | one row differs by injection only (`spawn_derive × after_response`: process exit vs in-process exception; the binary retries after a real kill, which both engines do) |
| Native suites after the port | 47 OK | transport, transport integration, durable, applications, execution, general IR | `native_durable` reconciliation test no longer restarts before reconciling |
| VAL-C-BENCH (republish r2) | **FAIL** against the parked 1.25x; 30/30 valid on attempt 2 | `reports/quiet_bench_r2.md` | compute 4.111x [4.076, 4.144], kernel 23.66x, durable 2.256x; quiet throughout (1.38–1.78); attempt 1 kept (`attempt-1/`) |

Both engines now agree on every window of the matrix; the pinned difference above is closed. Self-run, not independently validated.

## 2026-11-04 (second evening window) — B1 on the reference engine: typed model results

Owner: "proceed another 2 hours you take over again". Three typed model calls in the reference runtime (`derive_i64`, `derive_bool`,
`derive_choice`; SPEC-v1 rows, README paragraph): the prompt carries one fixed shape sentence, the answer is validated at the boundary,
a rejected answer is journaled as an `invalid-answer` marker row (text kept up to 4 KiB) and the call re-issued up to twice in the same
run, each attempt counted against `--max-calls`; after that `Err("E_MODEL_SHAPE")`; nothing coerced; the raw answer is an artifact
named in the receipt; replay returns the typed value. `test_typed_derive.py` (7 tests) covers valid, invalid-then-valid, exhausted
bound, budget, case-insensitive bool and choice, option checks, and a lost receipt followed by a shape failure (both marker kinds).
The fault-window matrix has the three new rows × four phases (49 rows on the reference). The compiled engine rejected the calls at
compile for about an hour; the port landed the same evening (next entry).

| Target | Verdict | Source | Notes |
|---|---|---|---|
| Typed model results, reference | tests green; matrix 49/49 | `tests/test_typed_derive.py`, `tests/test_fault_windows.py` | ported to the binary the same evening (next entry) |
| Eval arm T (typed Primordial), offline | 5/5 complete, zero duplicates / work lost / recovery tokens | `eval/AUTHORING.md`, protocol amendment 4 | T1, T3 use `derive_choice`, T5 `derive_i64`; not run live (new spend, owner's call) |

Self-run, not independently validated.

## 2026-11-04 (second window, later) — typed model calls on the compiled engine; republish r3

The three typed calls are ported to the binary (`durable.rs`: intrinsic and verify tables, `List<Text>` admission, `Outcome<I64>`/`Outcome<Bool>`
result kinds, the shape tail and validation, invalid-answer marker rows with the same re-issue bound, typed answers in the output budget).
`tests/test_typed_derive_native.py` (3 tests through the eval shim with scripted answers: re-issue then typed, exhausted bound and
budget, case-insensitive choice; replay reuses the run's shim because the provider identity pins the executable's bytes). The fault-window
matrix has the three operations' rows on both engines (49/49 each). Native suites after the port: 68 tests OK with the matrix and the
harness test. **Not republished tonight:** the quiet-host condition cannot be met while the Claude desktop app is open (its
renderer, GPU helper and WindowServer hold the one-minute load at 1.8–3.1 with nothing else running; `reports/quiet_bench_r3/load-watch.txt`),
the owner ruled out waiting and rejected a loaded-host publish (an attempt started by that rejected command was killed at
`durable-n100` and is kept as `reports/quiet_bench_r3/attempt-1-aborted/`; nothing was published). The published r2 report is
therefore stale on purpose and says so: `benchmarks/PENDING_REPUBLISH.json` pins the exact tree it is stale against,
`benchmarks/report.md` carries a PENDING REPUBLISH section, and `tests/test_benchmark_identity.py` accepts exactly that tree
(a declaration for another tree, or one left behind after a publish, fails as before); `run.py --publish` deletes the declaration.
The next quiet-host protocol run republishes last into `reports/quiet_bench_r3/`. Self-run, not independently validated.

## 2026-11-04 (night) — B2 step 1: in-process re-issue of a provider failure, both engines

A provider failure before any response (`E_PROVIDER_*`: exit, timeout, output limit, malformed output) is re-issued in the same process
up to twice, each attempt journaled as a `provider-fault` marker row and counted against `--max-calls`; after the bound, or after any
response, the call is `E_EFFECT_UNCERTAIN` and handled at restart as before. Children inherit it, so a transient fault in a child is no
longer terminal (the matrix's `provider_fault` rows complete in the first run on both engines; the terminal case narrows to an
in-process failure after a child's response). The eval's P arm now takes one restart per run under the protocol's fault and kill, like
Y and D (`test_eval_harness`; protocol amendment 6: the live `eval_r1` result stands as the record of the earlier runtime). The
program-declared bound of `design/retry-policy-research.md` remains the plan. Reference: `test_fault_windows`, `test_runtime_v1`
(the provider fault matrix still ends uncertain after three failures), `test_typed_derive`; binary: native suites (the zero-output test
now expects two provider-fault markers). Pending republish re-declared for the new tree. Self-run, not independently validated.

## 2026-11-04 (night) — T6 fan-out task, offline; work lost counted by process

| Target | Verdict | Source | Notes |
|---|---|---|---|
| Eval T6 (six concurrent model calls, then merge), offline | P, Y, D all complete; duplicates 0; work lost 4 of 6 in every arm | `eval/AUTHORING.md`, protocol amendment 7 | the calls in flight at the kill are lost in every arm, a cost of fan-out width that no arm avoids; `measure.py` now counts lost work by the calling process, not log order (the frozen phrasing undercounted it by half) |

Not run live. Self-run.

## 2026-11-04 (night) — VAL-E-LIVE r3: the in-process provider-fault re-issue, live

| Target | Verdict | Source | Notes |
|---|---|---|---|
| VAL-E-LIVE r3 | **PASS** (attempt 2 of 3; self-run, **not independently validated**) | `reports/live_gate_r3.md`, evidence `live-trials/evidence/run-005/` (attempt 1 kept in `run-005-attempt-1/`) | 32/32; the new case injects one provider exit through the eval shim in live mode and sees the run re-issue the call in the same process (one `provider-fault` marker, one receipt, nothing uncertain), then publish once on resume; attempt 1 caught an off-by-one in both engines' marker helper (budget checked after the marker was written, so a budget of two refused the one re-issue it should allow), fixed before attempt 2 |

Failure recorded: the off-by-one was missed because the unit tests used budgets of two with three failures, where the order does not
change the outcome; the live gate's `--max-calls 2` with one fault did. Prevention: `test_typed_derive` and the native variant now
pass by the corrected order; a budget-of-two-one-fault case is now in `test_runtime_v1` and `test_typed_derive_native` (closed the same night).

## 2026-11-04 (night) — B2 step 2: the re-issue bounds as host budgets; the matrix snapshot; repeatability

`--max-provider-faults` and `--max-invalid-answers` (defaults 2) on both CLIs, judged with the other budgets (`Budget` on both engines;
native harness option keys `provider_faults`, `invalid_answers`); decision at the owner's delegation: host-level, not run identity,
because every attempt is a journal row and `--max-calls` is already the ceiling. Bound-zero tests on both engines.
`design/fault-windows.json` is the matrix as data (49 rows, two declared non-windows); `test_fault_windows` fails on any undeclared
change (proven on a one-row mutation). Offline eval repeatability (stub shim, never evidence): 6 tasks × 4 arms (P, T, Y, D) × 3 replications = 72 cells, all completed,
zero duplicated side effects everywhere, exactly one restart per run in every arm (the provider fault is re-issued in-process on
every arm now), work lost 0 on T1–T5 and 4 on T6 in every arm and replication (the in-flight calls at the kill). Deterministic
across replications. Self-run, not independently validated.

## 2026-11-04 (night) — typed calls hand the provider a JSON schema (B1, provider-side half), both engines

`shape_schema` builds one object schema with an `answer` member (integer, boolean, or an enum of the options); the Claude adapter
passes it per call as `--json-schema` on both engines (one exploratory live call confirmed the CLI returns the JSON text in `result`
and the parsed object in `structured_output`); `shape_value` accepts that JSON object or plain text, so the stub shim and other
providers keep working. Tests on both engines (`test_typed_derive`, `test_typed_derive_native`: schema handed over, structured
answer accepted, a string or float in the `answer` member rejected as not an I64). Not yet exercised live by a typed call; the eval's
typed arm T would be the first. Self-run, not independently validated.

## 2026-11-04 (night) — VAL-E-LIVE r4: a typed model call with the CLI's structured output, live

| Target | Verdict | Source | Notes |
|---|---|---|---|
| VAL-E-LIVE r4 | **PASS** (attempt 1; self-run, **not independently validated**) | `reports/live_gate_r4.md`, evidence `live-trials/evidence/run-006/` | 37/37; `derive_i64` on "Compute 3 + 4" with the real CLI: integer schema handed over, answer `{"answer":7}`, typed value `Ok(7)`, receipt with shape and raw-answer artifact, replay without a call; six real calls in the gate |

The typed-call contract is shown live on both engines: the reference in the gate, the binary in the addendum of `reports/live_gate_r4.md`
(`live-trials/evidence/run-007-native-typed/`: one real call through the shim, `--json-schema` in the argv, `Ok(7)`, replay without a call).

## 2026-11-04 (late night) — suite repeatability

The full 3.11 suite run three times in a row on the final tree of the night (460 tests): OK, OK, OK (2 skips including the declared
benchmark skip, 1 expected failure each; 311 s, 293 s, 281 s). No flaky test in three runs after the `cancel_child` rows learned to
tolerate a cancelled child's pending intent.

## 2026-11-04 (late night) — the suite's own cost: per-module timing, a parallel runner, a compile cache

Per-module wall (3.11, serial, 39 modules, 287 s): the six slowest are listed in `design/rsi-2026-11-04.md` pass 3. `tests/run_parallel.py`
(4 workers, one interpreter per module) runs the same 39 modules in 142–150 s on both interpreters, all green; the limiter is the shared
Cargo target's build lock under `test_compile_hardening` and `test_reproducibility`. `test_fault_windows_native` caches its binaries
across runs (32 s → 15 s warm). The serial `unittest discover` remains the canonical gate and was green three times in a row.

## 2026-11-05 (early) — independent read of the night's runtime changes: eight findings, all fixed on both engines

A fresh-context reviewer agent (read-only; single agent, not a lane) read the diff 5ec98d5..01dcc44 on both engines and confirmed two
parity divergences by running the same program through the same shim on both: (1) the reference's `for` loop advanced the invalid-answer
counter on a provider fault, so faults consumed answer slots on one engine only and an untyped call with no slots left reached the commit
without a response (`E_EFFECT_UNCERTAIN` instead of the documented re-issue); (2) trimming differed (`str.strip` vs Rust `trim`: control
characters U+001C–U+001F stripped on the reference only). Also: budget judged before the holder on the reference (different diagnostic for
a second runner under an exhausted budget); the kept answer text was bytes on one engine and characters on the other; `NaN` in a JSON
answer gave different marker reasons; the binary lacked the reconcile guard for marker addresses; the final invalid-answer marker was
written uncharged on both; an out-of-range pid raised a traceback on the reference. Fixed: `while` loop counting answers only (the
binary's form), both bounds charged on every marker, trimming is exactly the language's whitespace set on both, strict JSON on both,
holder judged before budget on both, 4 KiB cut on a character boundary on both, reconcile guard on both, `OverflowError` treated as
alive. Tests added for every finding on both engines (mixed fault and invalid answer, trimming, charged markers, a live holder in the
same process, marker kinds asserted per row in both matrices). The reviewer's remaining notes are recorded: pid reuse delays a retry
(documented), `--json-schema` splicing assumes the constructor's trailing `-p` (true of both constructors). Self-run after review.

## 2026-11-05 (early) — second independent read, of the fix diff: four divergences and one design flaw, fixed on both engines

A second fresh-context reviewer ran 50 scripted cases through one shim on both engines (journals compared row by row) and found: a
provider-fault marker refused by an exhausted budget surfaced as `E_EFFECT_UNCERTAIN` on the reference and `E_BUDGET` on the binary
(the reference journaled the marker inside its uncertainty wrapper); `derive_choice` option validation still trimmed with each
engine's own whitespace; the binary's reconcile guard for marker addresses sat before the receipt checks where the reference's sits
after them; pids above 2^31−1 (hand-edited journals) read as alive on the reference and were truncated on the binary. And a design flaw
both engines shared since the first pass: charging the final rejected answer could strand a typed call at the budget edge with the
answer already received (`E_BUDGET`, intent uncertain, every restart `E_BUDGET` again). Fixed on both: the fault marker is journaled
outside the wrapper so the budget refusal is `E_BUDGET`; option validation uses the language's whitespace set; the reconcile guard is
in the reference's position; inexpressible pids read as alive on both; and the last rejected answer is no longer a marker: it is
recorded by the receipt (`shape`, `reason`, `answer_artifact`) and costs nothing, so every marker is a charged re-issue. SPEC-v1 pins
it. The reviewer's clean categories: loop bounds and marker order over 14 mixed sequences, in-memory versus durable budget pairing,
trimming on every branch, the 4 KiB cut, no regression on the untyped, child and replay paths. Tests for each finding on both engines.
Not re-verified live: the `--json-schema` path (gate r4 and the binary addendum cover it). Self-run after review.

Offline eval after the second pass (stub shim): 6 tasks × 4 arms, 24 cells, all completed, zero duplicates, work lost 0 on T1–T5 and 4
on T6 in every arm, as before.

## 2026-11-05 (early) — third independent read, of the second fix diff: no divergence; two lows fixed

A third fresh-context reviewer built both engines from the tree at 16161f8 and ran 399 scripted cases through one shim (journals
compared row by row): zero divergences. Two lows: an unreachable `attempt += 1;` after the shape match on the binary (a cargo
warning; both engines' loop guards were dead because every path exits by `break` or a raised diagnostic), and a pre-existing
receipt difference: the reference wraps every non-object provider receipt as `{"observation": …}` for every operation, the binary
only for typed ones (visible only with the stub provider's null receipt). Fixed: both loops are `loop`/`while True` with the bound
applied where `attempt` moves (the binary's loop yields the response it commits; zero cargo warnings); the binary wraps for every
operation, with a test on the binary. Recorded from the reviewer's design observation: a budget refusal inside a child is the
child's terminal `Err("E_BUDGET")` on both engines (`design/runtime.md`). Self-run after review.

## 2026-11-05 (early) — typed-call conformance corpus in the repository (B3's instrument for the retry rules)

`tests/test_typed_conformance.py`: every terminating provider sequence of faults, invalid answers and a valid answer for
`derive_i64` and untyped `derive`, at `--max-invalid-answers` × `--max-provider-faults` in {0, 1, 2}, each at the default budget,
the exact row count the run needs and one less: 399 cases by construction. One oracle states the journal afterwards (marker kinds
and attempt numbers, receipt shape and reason, result or diagnostic, uncertain intents, provider calls); both engines must equal
it. Full run: 798 engine runs, all equal, 47 s; the suite's one-in-eight sample 6 s. Proof the instrument sees the class: with pass
two's budget-edge flaw reintroduced on the reference (the final rejected answer charged as a marker) four sample cases fail; on
the fixed code it is green. The shim gained `fault_calls` (a set of failing sequence numbers) for it. Self-run.

Extended the same night to `derive_bool` and `derive_choice` (same oracle, each call's own valid answer and rejection reason):
1,035 cases, 2,070 engine runs, all equal, 127 s; the one-in-eight sample is 130 cases. Self-run.

## 2026-11-05 (early) — detached calls: T6's in-flight loss goes to zero on the reference engine

`--detached-calls` (`design/detached-calls.md`, `primordial/callworker.py`): each model call runs in a worker process that
outlives the program, claims the call by an exclusive row in a results database beside the store (`<store>.calls/results.sqlite`) and writes the response into it; the
runtime, or its restart, commits the receipt from the row. Offline eval, stub shim, arms P and W (frozen P programs with the
option), T1–T6: every cell complete, duplicates 0 everywhere; work lost 0 on T1–T5 in both arms; **T6: P 4 lost and 395 recovery
tokens in 13 calls, W 0 lost and 0 recovery tokens in 9 calls**. The shim killed the program process (supervisor process 1) in
both arms. Unit tests (`tests/test_detached_calls.py`, 4): a call through a worker and its replay; the program killed while the
call is in flight, then a restart that commits the worker's row with no call and no marker; a worker killed mid-call re-issued as a
provider fault; the option refused with the stub provider. The compiled engine refuses the option (`E_ARGUMENT`, not ported). Amendment 7's "no durability design can avoid" is withdrawn by amendment 8. Not run live.
Self-run.

## 2026-11-05 (early) — detached calls ported to the compiled engine

`callworker.rs`: the worker is the program's own binary invoked as `--primordial-call-worker <config>`; it claims the call in the
same results database with the same row shapes, runs the provider through `providers.rs`, writes the response or fault, and hands
the provider `PRIMORDIAL_PROGRAM_PID` through the allowlisted environment. `durable.rs` gained the same call loop and the same
restart rule (a finished row is committed with no call and no marker; a live worker is waited for; a dead one is a provider
fault). `tests/test_detached_calls.py` runs its four scenarios on both engines (8 tests): on the binary too, a program killed
mid-call restarts with zero new calls, no marker and one receipt. The option is refused with the stub provider on both. The
fault-window matrix, the typed native tests and the conformance corpus sample are unchanged with the option off. Declaration
re-pinned (native sources changed). Self-run.

Conformance corpus with `--detached-calls` (same night): the same oracle holds with a worker in the loop on both engines, faults,
invalid answers and budget edges included: all 1,035 cases on the reference (96 s) and all 1,035 on the binary (79 s); the suite
runs a one-in-sixteen sample of it on both. Self-run.

## 2026-11-05 (early) — fourth independent read, of detached calls on both engines: two highs and three mediums, fixed

A fresh-context reviewer ran the i64 and untyped corpus with and without the option on both engines (1,596 runs: zero
divergences, and the option changed no journal row) and a dozen kill scenarios per engine. Confirmed by running: (F1, binary) the
worker's own budget deadline equalled the provider timeout, so a timed-out call wrote `E_DEADLINE` where the reference wrote
`E_PROVIDER_TIMEOUT` and the binary's restart stayed uncertain; (F2, both) a fault row that could not be re-issued, or a dead
worker's claim, was permanent: every restart skipped the retry marker and re-raised the fault; (F3, both) with no marker written
at restart, two runtimes restarting after a dead worker could both re-issue (seen 1 in 8 on the binary); (F4, both) the wait
loop's timeout was unreachable behind the run deadline; (F5, low) a corrupt results database is `E_HOST_IO` with no recovery but
deleting it. By reading: zombies per completed call on the binary, the reference worker inherited the full environment, per-call
config and log files never removed. Fixed on both: the worker's budget deadline lies far beyond the provider timeout; only an
answer row or a live worker's claim settles a call at restart, everything else takes the retry path (whose marker fences F3);
the wait ends as `E_PROVIDER_TIMEOUT` after the timeout plus one second and consults only cancellation; the worker is reaped and
its files removed when the row is final; the reference worker gets the allowlisted environment plus the package path. Not
changed, recorded: `--timeout` is both the provider timeout and the run's deadline on both engines, so a run never outlives a
timed-out call and the restart is the recovery path (the tests pin this); a corrupt results database still needs deleting. Four
tests added, each on both engines (16 in the module). Self-run after review.

Offline eval after review pass four (stub shim, T1–T6, arms P and W): unchanged. Every cell complete, duplicates 0; W work lost 0
on every task; P loses 4 on T6 (393 recovery tokens, 13 calls) against W's 0 (9 calls). Self-run.

The matrix's `after_response` window in detached mode, both engines (same night): a crash after the response is read and
before the commit (the reference's fault hook; the binary's `--fault-config`) leaves the worker's row; the restart commits it
with no marker and no call (in-process this window costs a `retry` marker and a second call). `tests/test_detached_calls.py`
(18 tests, 9 per engine). The other windows with the option on are not yet rows. Self-run.

And the `after_intent` window in detached mode, both engines: no worker exists yet at that crash, so the restart re-issues with
a `retry` marker exactly as in-process (20 tests in the module, 10 per engine). The two external windows are now rows with the
option on; the remaining (non-external) windows cannot differ by construction and are not rows. Self-run.

## 2026-11-05 (early) — fifth independent read, of the pass-four fix diff: one medium, two lows

A fresh-context reviewer ran the restart, timeout, kill and foreign-holder scenarios on both engines (concurrent restarts after a
dead claim 16 of 16 with exactly one call; timeouts at three provider delays; venv interpreter with a space in the path) and found
no correctness divergence. Fixed on both: the per-call config and log were removed only by the runtime that started the worker,
so every restart path left them (now removed by whoever reads the final row; the kill test asserts the directory). Corrected: the
comments and the test claimed a timed-out call is re-issued in-process under the CLI; it is not, since charging the marker trips
the run deadline (`E_DEADLINE`, intent uncertain, fault row in place) and the restart re-issues it; the test now asserts
`E_DEADLINE`. Recorded, not changed: in library use with a provider timeout shorter than the run deadline and a worker that
starts more than a second late, the loop's own timeout can charge a fault and start a second worker while the first is alive
(its late row is wasted); `worker.wait()` after a final row and the results database's 10 s busy timeout are the only waits
beyond the timeout plus one second. Self-run after review.

Publish gate (same night): `benchmarks/run.py --publish` now refuses to publish unless `tests/test_typed_conformance.py` passes
on the tree (both engines, with and without detached calls); the gate runs after the timed phase and costs the measurement
nothing. Exercised in isolation on the current tree: passed in 27 s. The quiet republish the owner runs will exercise it for
real. Self-run.

## 2026-11-05 (afternoon) — live attempt run-002/run-003 (T6 in P and W; T on T1–T5): FAILED, two causes, one a defect

Owner-authorised ("Yes, run them"). Preflight passed (first-party `max` login, CLI 2.1.308), then every real call in T6 arm P
answered `Failed to authenticate: OAuth session expired and could not be refreshed` (33 calls, 3 restarts, gave up); the arm T
run was refused at preflight minutes later (`loggedIn: false`). The CLI session expired mid-attempt; the owner must log the CLI in
again before any live run. Arm W in the same attempt made no provider call at all, which is a defect, not the login: the eval
hands the runtime a repo-relative `--store`, the worker runs in the calls directory and was handed that relative path for its
config and results database, so it exited 4 before any call and every attempt ended uncertain. The offline W result stood only
because its evidence directory lay outside the repository, where the eval's path helper yields absolute paths. Fixed on both
engines (the calls directory is absolute whatever the host gave) with a relative-store test on each (22 in the module). The
evidence of the failed attempt is kept under `eval/evidence/run-002` (T6 P and W) and `run-003` (preflight only); it is not a
comparison result. Self-run.

## 2026-11-05 (afternoon) — quiet republish r3: PASS, 30/30 valid, declaration cleared

`quiet_publish.sh` found its window at 14:56Z (four 30 s samples at 1.47–1.48) and published at 15:04Z after the conformance
gate passed on both engines. Compute geomean 4.137x [4.118, 4.154] (r2 4.111x [4.076, 4.144]), kernel 23.50x [23.23, 23.82]
(r2 23.66x), durable 2.225x [2.206, 2.244] (r2 2.256x; `durable-n1000` 8.577 s against 8.996 s). Timed-phase load 2.1–2.9
with the desktop app open (r2: 1.7–1.9); compute and kernel intervals overlap r2's. VAL-C-BENCH still FAIL against the parked
1.25x. Receipt `reports/quiet_bench_r3.md`; `test_benchmark_identity` passes with the declaration gone. Self-run.
