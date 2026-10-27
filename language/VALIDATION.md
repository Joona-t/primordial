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
