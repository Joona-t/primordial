# Bugs & Iterations

## 2026-10-26 — Additive executable language seed

**Problem:** The research grammar describes typed absence and provenance, but it
does not define an executable language, mediate effects, or guarantee recovery from
source IDs alone.
**Change:** Added `language/` with a finite typed DSL, immutable bindings, checked
host grants, content-addressed evidence, transitive integrity checks, durable step
receipts, uncertain-model-call gates, a transactional local outbox, and independent
Python/Rust IR validators. Existing research modules and GPD state are preserved.
**Learned during implementation:** Structural token matching must distinguish
quoted text from keywords. Journal corruption must produce structured diagnostics.
Local effects and receipts must share a transaction; external/model effects need
a durable intent before invocation. The native checker is not a native executor.
**Validation:** See `language/VALIDATION.md`; no live model or paid API was invoked.
**Existing repository check limitation:** `ls-check .` flags preexisting Anthropic
SDK construction in `tools/compaction_experiment.py` and
`tools/genuine_compaction_runner.py`, plus missing repository license. The new
language has no paid API call site; no licensing decision is invented here.

## : |2026-03-16|||compute(03-02): execute D1-D9 injection campaign and clean campaign on real data

**Problem:** |2026-03-16|||compute(03-02): execute D1-D9 injection campaign and clean campaign on real data
**Details:** - 90 injections (9 types x 10 each) with three-tier comparison
- Forge detects 4/9 types: D1 (null collapse), D2 (broken provenance),
  D5 (missing state label), D9 (post-seal registration)
- 5 gaps: D3 (hash), D4 (ref correctness), D6 (transition), D7 (trace
  compression data loss), D8 (context pressure truncation)
**Files:** data/campaign/campaign-report.json,data/campaign/clean-results.json,data/campaign/injection-results.json,tools/run_campaign.py
**Commit:** 0c07e35

## : |2026-03-15|||setup(01-02): install hypothesis/mutmut and create test skeleton

**Problem:** |2026-03-15|||setup(01-02): install hypothesis/mutmut and create test skeleton
**Details:** - hypothesis 6.151.9 and mutmut 3.5.0 installed for Python 3.14
- test_forge_ontology.py skeleton with correct imports verified
- All 103 existing tests still pass (verified before changes)
**Files:** tools/test_forge_ontology.py
**Commit:** 1e320be

## : |2026-03-15|||docs(01-01): complete ontology formalization plan summary

**Problem:** |2026-03-15|||docs(01-01): complete ontology formalization plan summary
**Details:** - 64-entry transition table with 45 legal, 19 illegal transitions
- validate_transition() function with ValueError for invalid states
- Documentation discrepancy resolved (CC-001)
- FORM-03 decisions documented (CC-002, CC-003)
- All 103 tests pass, all contract claims satisfied
**Files:** GPD/phases/01-ontology-formalization-and-verification/01-01-SUMMARY.md
**Commit:** 336312c

## : |2026-03-16|||validate(05-01): add synthesis test suite with 39 tests, all passing

**Problem:** |2026-03-16|||validate(05-01): add synthesis test suite with 39 tests, all passing
**Details:** - tools/test_synthesis.py: 6 test classes covering data loading,
  table completeness, consistency, anchors, gap arithmetic, integration
- Data loading: structure validation for all 3 JSON sources,
  error handling for missing/corrupt files (5 + 3 + 3 + 2 = 13 tests)
- Table completeness: 12 rows, no None values, all 9 columns present,
**Files:** tools/test_synthesis.py
**Commit:** 3dfff7f

## : |2026-03-16|||validate(04-01): add 49 unit tests for compaction measurement harness

**Problem:** |2026-03-16|||validate(04-01): add 49 unit tests for compaction measurement harness
**Details:** Test coverage across 9 categories (7 required + 2 bonus):
1. Snapshot construction (6): empty, Phase 2, hash determinism, refs, IDs
2. BFS reachability (8): pre-compaction=1.0 (Phase 2 anchor confirmed),
   single root, linear chain, diamond DAG, empty chamber, depth, bounds
3. Three-tier ref classification (6): all-resolved, degraded, broken,
**Files:** tools/test_compaction_harness.py
**Commit:** 60bdbc9

## : |2026-03-16|||document(02-01): resolve Zarathustra identity as OpenClaw on separate VM

**Problem:** |2026-03-16|||document(02-01): resolve Zarathustra identity as OpenClaw on separate VM
**Details:** - Decision CC-005: Zarathustra IS OpenClaw, confirmed by user
- Runtime is queue-based task processor (not conversational LLM session)
- Pure Python stdlib, directly importable for adapter wrapping
- Integration samples from commit 028d235 provide ground truth
**Files:** docs/zarathustra-identity.md
**Commit:** 71f12be

## : |2026-03-15|||docs(01-01): resolve FORM-03 open questions with documented rationale

**Problem:** |2026-03-15|||docs(01-01): resolve FORM-03 open questions with documented rationale
**Details:** - Mark FORM-03 Q1 as RESOLVED: timed_out/interrupted NOT added as
  distinct states; use metadata enrichment instead (CC-002)
- Mark FORM-03 Q2 as RESOLVED: recoverability stays binary for
  Phase 1; graded deferred to Phase 4 as metadata (CC-003)
- Update convention #3 from skeleton to complete (delivered)
**Files:** GPD/CONVENTIONS.md
**Commit:** 8975287

## : |2026-03-16|||docs(05-02): complete cross-reference synthesis plan with SUMMARY

**Problem:** |2026-03-16|||docs(05-02): complete cross-reference synthesis plan with SUMMARY
**Details:** - RQ verdicts rendered: RQ1=PASS, RQ2=PARTIAL, RQ3=PARTIAL
- All gaps explained, forbidden proxy audit honest (fp-short-tasks=unresolved)
- Stop/rethink evaluated: none triggered, compaction inconclusive
- Researcher approved at checkpoint gate
**Files:** GPD/phases/05-cross-reference-and-synthesis/05-02-SUMMARY.md
**Commit:** 8c9d724

## : |2026-03-15|||docs(01-01): reconcile resolved/not_generated discrepancy

**Problem:** |2026-03-15|||docs(01-01): reconcile resolved/not_generated discrepancy
**Details:** - Update PROJECT.md absence state list: replace 'resolved' with
  'not_generated' to match forge_nulls.py V1_ABSENCE_STATES
- Document semantic distinction: absence states (value absence
  reasons) vs ref states (source_ref link status) are orthogonal
- Mark CONVENTIONS.md known discrepancy as RESOLVED (CC-001)
**Files:** GPD/CONVENTIONS.md,GPD/PROJECT.md
**Commit:** 904d65b

## : |2026-03-16|||docs(05-02): write cross-reference report with RQ verdicts, gap analysis, proxy audit, stop/rethink evaluation

**Problem:** |2026-03-16|||docs(05-02): write cross-reference report with RQ verdicts, gap analysis, proxy audit, stop/rethink evaluation
**Details:** - RQ1 Ontology Formalization: PASS (8 states, 10K+ Hypothesis, 99% mutation score)
- RQ2 Violation Detection: PARTIAL (44.4% on injected, 0 natural violations)
- RQ3 Compaction Survival: PARTIAL (simulated LLM compaction only, genuine pending)
- Gap analysis: D1-D6 gap architectural (3 types, post-hoc vs registration-time)
- Forbidden proxy audit: fp-synthetic-only avoided, fp-short-tasks UNRESOLVED, fp-shallow-traces avoided
**Files:** docs/cross-reference-report.md
**Commit:** 9d92d5d

## : |2026-03-15|||validate(01-02): Hypothesis RuleBasedStateMachine + negative transition tests

**Problem:** |2026-03-15|||validate(01-02): Hypothesis RuleBasedStateMachine + negative transition tests
**Details:** - AbsenceStateMachine: 10K examples x 30 steps = 300K+ transition attempts
  - 5 invariants: state validity, no illegal accepted, terminal respected,
    initial unreachable, transition log consistency
- LegalTransitionExplorer: 5K examples x 50 steps for reachability
- 19 parametrized illegal transition tests (all correctly rejected)
**Files:** tools/test_forge_ontology.py
**Commit:** abb3b12

## : |2026-03-16|||compute(05-02): produce machine-readable RQ verdict JSON

**Problem:** |2026-03-16|||compute(05-02): produce machine-readable RQ verdict JSON
**Details:** - rq1: PASS (HIGH confidence) - ontology formalization complete
- rq2: PARTIAL (HIGH confidence) - mechanism validated, 0 natural violations
- rq3: PARTIAL (MEDIUM confidence) - simulated LLM compaction only
- Forbidden proxy audit: fp-short-tasks = unresolved (honest)
- Stop/rethink: NOT_TRIGGERED, NOT_TRIGGERED, INCONCLUSIVE
**Files:** data/synthesis/rq-verdicts.json
**Commit:** f145c1c

## : |2026-03-16|||implement(04-01): build compaction measurement harness

**Problem:** |2026-03-16|||implement(04-01): build compaction measurement harness
**Details:** - CompactionSnapshot dataclass: from_chamber() captures artifact IDs,
  SHA-256 content hashes, and ref_graph from forge chambers
- Three-tier ref classification: resolved/degraded/broken based on
  content hash comparison pre/post LLM compaction
- BFS reachability: stdlib collections.deque, no networkx dependency.
**Files:** tools/compaction_harness.py
**Commit:** f9d902a

## 2026-06-12: ITER — Migrate legacy .gpd/ layout to GPD/ and repair project contract for GPD v1.2.2

**Problem:** GPD tooling (now v1.2.2) no longer recognized the project: `init new-milestone` reported `project_exists: false`, blocking the v3.0 milestone kickoff.
**Root cause:** The project was scaffolded under the legacy `.gpd/` planning directory; GPD v1.2.2 canonicalized `PLANNING_DIR_NAME = "GPD"` with no auto-migration from `.gpd/`. Additionally the stored project contract failed new semantic integrity gates: (a) the anchor string "6/6 violations" matched the path-like heuristic (slash regex) and failed file resolution; (b) `ref-mock-experiment` had a prose locator instead of a concrete artifact path.
**Fix:** `git mv .gpd GPD` (history-preserving); swept `.gpd/` → `GPD/` references in planning docs, `docs/research-v2.md`, `BUGS_AND_ITERATIONS.md`, `tools/seed_ledger.py` (left `data/` untouched — historical refs inside hash-relevant records); repaired `GPD/state.json` contract: slash-free anchor prose with corrected Convention-7 metrics (compression_ratio ~1.096x, ~87% smaller vs vanilla — not "87% compression ratio"), `ref-mock-experiment.locator` → `tools/experiment_results.json`, `must_include_prior_outputs` → `tools/`-prefixed resolvable paths, added `data/baselines/baseline-report.json` to known-good baselines. Contract gate now `authoritative: true`, validation `valid: true`.

<!-- Format:
## YYYY-MM-DD: Short Title

**Problem:** What went wrong or needed changing
**Root cause:** Why it happened
**Fix:** What was done to resolve it
-->

## 2026-10-26: ITER — Preserve language implementation at owner-requested checkpoint

**Reason:** The owner requested “push and commit we will come back to this,” stopping
roadmap execution for a later return. Current-branch commit/push is now authorized;
this entry does not assert those operations have already succeeded.

**State:** Five reference gates are accepted: core/simplicity, durable runtime,
applications, editor tooling and checked foreign interfaces. Native/proof/live
implementation receipts were submitted. Latest native shared regression run:
206 discovered methods, 205 passed and 1 explicit live opt-in skip; 122 original
regressions passed. Separate authorized live work recorded four actual provider
responses. Independent native audits were interrupted at the owner's request;
no C/D/E independent gate pass or full-roadmap completion is claimed.

**Preserved lessons:** Native float precision and shortest-decimal ties, deep JSON
identity handling, build concurrency and cross-engine replay failures remain in
retained reports with their repairs and permanent regressions. Source/IR/native
correspondence remains unproved. Worker tests do not replace independent audits.
Historical reports and prior failed observations remain unchanged.

**Next:** Complete native/proof/live audits, distribution/trace/package-lock/
migration/reproducibility work, Apache-2.0 text and notices for the new language only,
equivalent-work benchmarks, real held-out evaluation and first-use documentation.
The repository was changed to PRIVATE and verified. See [ops/STATUS.md](ops/STATUS.md),
[ops/RESUME.md](ops/RESUME.md), [native receipt](language/reports/native_r1.md),
[proof receipt](language/reports/proofs_r2.md) and [live receipt](language/reports/live_r2.md).

## 2026-10-26: ITER — Resume on a second machine; package the language implementation

**Reason:** The owner asked to continue from Codex's checkpoint. New branch
`claude/primordial-language-continue` from `codex/primordial-language-core` (`71c4c16`).

**Problem:** The checkpoint's toolchain (Rust 1.93.1, Lean 4.35.0, Zenith runtime) was
on another machine. Here `python3` was 3.9 and the suite could not even import the
package. Nothing was packaged; no license text existed despite the owner's decision.

**Fix:** Installed Rust 1.99.1 (Homebrew) and fetched the pinned crates once. Ran the
suite before changes: 206 discovered, 195 passed, all native tests green, only the ten
Lean-dependent tests refusing. Added `language/pyproject.toml`, `MANIFEST.in`,
`LICENSE` (exact Apache-2.0), `NOTICE` (scoped), Cargo license metadata, a `notices`
CLI that builds the third-party notice bundle from the resolved Cargo graph, and
`tests/test_distribution.py` (fresh venv install, installed CLI from an unrelated cwd,
installed native compile and run without Python). After changes: 212 discovered, 201
passed, same ten Lean refusals, one live skip; 122 legacy tests pass.

**Preserved failures:** two failing iterations of the distribution test are retained
(sdist written into the staging tree when built after the wheel in one process; `/var`
symlink comparison; wrong inspect subcommand; `IndexError` in the SPDX reader). The
notice bundle is honestly `incomplete` on this host: two crates ship no license file
and Homebrew rustc has no standard-library copyright inventory.

**Next:** independent VAL-F-PACKAGE/LICENSE validation, pinned Lean here, native audit
completion where its runtime lives, VAL-F-REPRO/LOCK/MIGRATION/TRACE/DOCS, benchmarks.
See [language/reports/distribution_r1.md](language/reports/distribution_r1.md).

## 2026-10-26: ITER — Pinned Lean 4.35.0 and Python 3.15 on the second machine

**Problem:** Ten proof-kernel tests refused on this host (no Lean); the default `python3`
was 3.9 and could not import the package; Homebrew 3.12 lacked setuptools.
**Fix:** Downloaded the Lean 4.35.0 release named in `ops/lean-toolchain-receipt.json`,
verified its SHA-256 against Codex's receipt, extracted to `/private/tmp/primordial-proof-tools`.
Installed Homebrew Python 3.15.1 (now default `python3`), upgraded 3.12, created a
gitignored project `.venv` on 3.15 with setuptools. `proofs/check.py` reports every
expected theorem with only `propext`. Full suite: 212 discovered, 211 passed, 1 live
skip, on both 3.11 and 3.15 with Rust and Lean. Evidence: `language/reports/proofs_second_machine/`,
`ops/lean-toolchain-receipt-second-machine.json`.
**Limits:** `/private/tmp` is disposable; proofs check only the encoded propositions.


## 2026-10-27: ITER — Reproducible package and native builds (VAL-F-REPRO)

**Problem:** sdists carried filesystem timestamps and owner fields; native binaries
from two checkouts differed even with `--remap-path-prefix`, because Cargo hashes a
path dependency's absolute location into `-C metadata` unless it is inside the
workspace root.
**Fix:** `primordial package` stages allowlisted inputs, builds under a fixed epoch,
rewrites the sdist with normalized tar/gzip metadata (raw kept as evidence) and writes
a hashed receipt; `package-compare` diffs receipts. `compile` now builds in a workspace
at `<target root>/program-build/` holding its own copy of `native_src`, with remapping
of the resource root, stage and registry paths. Two clean roots: identical wheel,
sdist and binary (same Mach-O UUID). Tampered lockfile and empty registry reject with
no output. Full suite: 217 discovered, 216 passed, 1 live skip (Python 3.11, Rust,
Lean).
**Preserved failure:** `language/reports/reproducibility_r1/test-reproducibility-initial-failed.log`.
**Limits:** one toolchain installation; Homebrew rustc embeds its Cellar path.

## 2026-10-27: ITER — Module lockfile with pre-effect verification (VAL-F-LOCK)

**Problem:** An edited dependency silently became a new run identity on the first
run; nothing let a program commit to exact dependency bytes and refuse otherwise.
**Fix:** `primordial lock` writes a canonical, location-independent `primordial.lock`
(relative derived paths, SHA-256, sizes, imports, closure hash, self-hash).
`check/run/compile --lock` verify every module on disk before loading, before any
store is opened and before Cargo: `E_LOCK_MISMATCH`, `E_LOCK_MISSING`, `E_LOCK_ESCAPE`
(wins over a matching hash), `E_LOCK_COLLISION` (device/inode), `E_LOCK_INVALID`,
`E_LOCK_SCHEMA`, `E_LOCK_ENTRY`, `E_LOCK_EXISTS`. Codes registered in the diagnostic
registry along with the earlier `E_PACKAGE_*` and `E_NATIVE_SPACE`, which had not
been. Tests: 9 passed. Receipt: `language/reports/lockfile_r1.md`.
**Limits:** Primordial modules only; unsigned; no independent validation yet.

## 2026-10-27: ITER — Explicit transactional store migration (VAL-F-MIGRATION)

**Problem:** Stores recorded only SQLite `user_version`; semantics were nowhere in the
store, so unknown semantics could not be detected, and no documented upgrade path or
prechange fixture existed.
**Fix:** Built a legacy store with the seed commit's own code (`5e709ec`) and tracked it
as a fixture with its receipt; confirmed today's engine resumes it unchanged. Added
`primordial store-info` (read-only) and `primordial migrate --to meta-1` (online backup,
one transaction, `store_meta` + `store_migrations`, `user_version` unchanged). Unknown
version/semantics/migration reject before any write; `--fault` points demonstrate
rollback and single-receipt resume; the Rust runtime replays migrated stores identically.
Tests: 8 passed. Receipt: `language/reports/migration_r1.md`.
**Limits:** engines do not enforce declared semantics; only an additive migration exists.

## 2026-10-27: ITER — Night session: trace, licensing, benchmarks, independent validation and repairs

Transcribed from ten lane receipts and thirteen validator reports under `language/reports/` and
`language/validation/`; claims are the lanes' own. Uncommitted at the time of writing.

**Repaired and independently verified closed (2026-10-27):**
- fgates D1 `migrate --backup` equal or hard-linked to the store → `E_MIGRATION_BACKUP`; D2 `package`
  dereferenced symlinks → `E_PACKAGE_INPUT` before copying; D3 symlink loop traceback on Py 3.11 →
  `E_IMPORT`/`E_LOCK_MISSING`; D4 `E_NATIVE_BUILD`/`E_NATIVE_RESOURCES` unregistered → +20 codes and
  a `test_editor` emission-site completeness test. `reports/fgates_repair_1.md`; closed per
  `validation/fgates_revalidation_r1`.
- native F1 reference `E_RECURSION` host-bound at 123 (3.11) instead of 256 → program-derived
  `host_recursion_frames`, raise-and-restore in `evaluate`, `--depth-limit` on the reference CLI; tests
  pin 255/256 parity and reject the fallback message. `reports/native_repair_1.md`; closed per
  `validation/native_revalidation_r1`.
- proofs D1 fourteen `E_CONTRACT_*`/`E_PROOF_*`/`E_REFINEMENT` codes unregistered → closed by the
  shared registry fix in the working tree (still missing at `HEAD`); D2 Lean absent → re-provisioned.
- trace: intent `endpoint` not passed through `redact`; `cookie`/`api-key`/`bearer`/URL query missed;
  WAL stores grew `-shm`/`-wal` under `mode=ro` → fixed in `trace.py` (`reports/trace_repair_1.md`);
  one new test expectation was wrong on first run (`store.path` echoes the caller's path), log kept.
  First trace test run expected `E_HOST_IO` for a missing `--source`; loader reports `E_IMPORT`; test
  corrected, log kept (`reports/trace_r1.md`).
- licensing: NOTICE std-inventory sentence false on Homebrew rustc; notices output race leaked
  `[Errno 17]`; `compile --json` printed the home path in `path_remap` → fixed
  (`reports/licensing_repair_1.md`); `E_NATIVE_TOOLCHAIN` had been raised without a registry entry;
  registered (`reports/licensing_r1.md`).
- benchmarks: `run.py` `==` comparator equated `true`/`1` → type-strict; `text.rs` unchecked `+=` →
  `checked_add`; kernel CPU derived only → opt-in `--timing` measured kernel in both candidates,
  report schema 2 (`reports/benchmarks_repair_1.md`; closed per `validation/benchmarks_revalidation_r1`).

**Open (recorded, not fixed):**
- fgates D6 (medium): `RUSTFLAGS` in the environment, even empty, makes Cargo drop the
  `--config build.rustflags` remap; binary embeds registry paths while `compile --json` still reports
  the full `path_remap`. Repro `validation/fgates_revalidation_r1/rustflags.log`. VAL-F-REPRO FAIL.
- fgates D5 (low): `migrate --backup <store>-journal` accepted; SQLite deletes it on commit; receipt
  records a backup that does not exist (`migration-extra.log` §G).
- proofs D3 (medium): finite-proof translator emits named binders for unused parameters, `let`s and
  `expected` inputs; Lean `unusedVariables` under `-DwarningAsError=true` → `E_CONTRACT_PROOF` on true
  obligations. Use `_` binders or disable that lint; keep `sorry` fatal.
- native F2 (low): `E_IR_CALL E_IR_EFFECT E_IR_EXHAUSTIVE E_IR_EXTERN E_IR_FIELDS E_IR_HASH E_IR_MATCH
  E_IR_MODULE E_IR_SCHEMA E_IR_SCOPE E_IR_SPAN E_IR_TYPE E_IR_VALUE E_IR_VERSION` and `E_NATIVE_PANIC`
  unregistered; a rejected `--fuel`/`--depth-limit` leaves one `g_runs` row on both engines.
- trace (low): non-dict `identity` rows raise `AttributeError` not `E_JOURNAL`; status after
  `reconcile()` before resume reads `error`; `x-goog-api-key`/`Ocp-Apim-Subscription-Key` escape the
  heuristic. Durable journal still records no diagnostic for failed runs (three-engine decision).
- licensing (low): `notices.py` `copy_supplied` does not confine `SOURCE.json` paths; a `../` entry
  with a matching hash is copied outside the bundle, status complete.
- benchmarks: 1 MiB `--input-file` bound leaves 100k cases unmeasured (owner decided 16 MiB; not yet
  implemented); published `benchmarks/report.*` still run-1; baseline accepts duplicate `--timing`;
  `parse_timing` accepts NaN/negative; baseline `E_CAPABILITY` unregistered. Durable intent identity
  embeds full run inputs (486 MB of a 495 MB store at 1000 events). VAL-C-BENCH FAIL, honest.
- docs: eight `docs_r1` defects addressed by `reports/docs_repair_1.md`; no fresh-context rerun yet;
  compiled binaries have no `--help`; wheel ships no examples.
- Other lanes' strict `Path.resolve` sites (`capabilities.py`, `interop.py`, `providers.py`,
  `contracts.py`, `lsp.py`) still loop-sensitive on 3.11/3.12 (`reports/fgates_repair_1.md`).
**Environment:** Lean 4.35.0 vanished from `/private/tmp` after the ~02:14 reboot; re-provisioned,
archive hash matched `c0c6f34f…77c2`; still not durable.
