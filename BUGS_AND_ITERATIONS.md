# Bugs & Iterations

## 2026-12-10 — Four-pillar SOTA pass (`gemini/sota`): typed AOT (`VAL-C-BENCH: PASS`), O(1) durable runtime, generic `derive_typed<T>`, and Lean 4 durability proofs

**Problem:** Under `claude/primordial-language-continue` (`94155a6`), compiled Primordial binaries used a type-erased `Val` backend (`rust-aot-erased-1`) that failed `VAL-C-BENCH` at 4.111× published (3.899× same-machine baseline) compute geomean / 23.66×–26.04× measured-kernel geomean; durable execution suffered from an $O(n^2)$ `committed_output` scan and per-call 280 KB identity cloning/canonicalization (2.088×–2.256× durable geomean, 5.76× at `durable-n1000`); typed model calls were restricted to 3 fixed primitives (`derive_i64`, `derive_bool`, `derive_choice`); and Lean 4 proofs covered only pure core evaluation and capability delegation.

**Change:**
1. **Monomorphized unboxed typed Rust AOT (`rust-aot-typed-1`):** Implemented closed-type monomorphization in `language/primordial/native_backend.py` and `language/primordial/native_src/src/typed.rs` (`i64`/`bool`/`()`, pooled `Rc<String>` `TextValue`, pooled `Rc<Vec<T>>` `TypedList<T>`, nominal structs/enums, `&[T]` slice borrowing, DPS `list_concat` lowering, self-TCO, 1-byte ASCII replace-chain fusion, exact batched fuel spans, constant-divisor arithmetic, optional `http` Cargo feature, compile-time verified `ProgramMeta` fast startup, single-pass JSON input parsing, and seamless erased-`Val` interop for generic/deeply-nested types).
2. **Durable runtime SOTA (both engines):** Added SQLite `PRAGMA data_version`-guarded O(1) incremental `committed_output` caching (automatically invalidating on external connection writes/tampering — R2-safe), pre-canonicalized `identity_canonical` with streaming `idempotency_key` SHA-256 in `native_src/src/durable.rs` and `primordial/general_runtime.py`, and macOS `libSystem` hardware `CC_SHA256` in `native_src/src/codec.rs` (`sha2` fallback on non-macOS).
3. **Generic `derive_typed<T>` (both engines):** Added `derive_typed<T>(prompt: Artifact<Text>) -> Outcome<T>` for arbitrary user-defined records, nullary/payload/recursive unions, lists, generic wrappers, and primitives across `checker.py`, `evaluator.py`, `general_runtime.py`, `verify.rs`, `execution.rs`, `durable.rs`, and `native_backend.py`, with static opaque-handle rejection, automatic JSON Schema generation, strict zero-coercion validation, bounded re-issue, and bidirectional cross-engine zero-call replay (`tests/test_derive_typed_generic.py`).
4. **Mechanized Lean 4 durability proofs:** Added `language/proofs/Durability.lean` proving 7 trace invariants (`foreign_at_most_once`, `replay_determinism_no_reexecution`, `live_holder_no_duplicate_model_call`, `call_budget_soundness`, `detached_call_zero_loss`, `outbox_exact_once_publication`, `typed_boundary_soundness`) with `-DwarningAsError=true`, zero `sorry`, and standard axioms only, wired into `language/proofs/check.py` (`tests/test_durability_proof.py`).

**Validation:**
- Frozen `VAL-C-BENCH` protocol republish (`benchmarks/run.py --fresh-root-targets --publish benchmarks`, 20 pairs after 3 warmups, 30/30 valid, 3/3 fresh-root identity agreement, conformance gate OK): **VAL-C-BENCH: PASS** — compute geomean **1.203× `[1.173, 1.233]`**, measured-kernel compute geomean **2.469× `[2.367, 2.579]`**, durable geomean **1.124× `[1.102, 1.146]`**, `0/12` per-case ratios > 2×, `text-n100000` RSS `0.957×`.
- Test suite: 43/44 modules passing including `PRIMORDIAL_CONFORMANCE_FULL=1`, `test_benchmark_identity` (8/8), `test_compile_hardening` (23/23), `test_reproducibility` (6/6), `test_fault_windows_native` (2/2), `test_derive_typed_generic` (5/5), `test_durable_sota` (3/3), `test_durability_proof` (1/1), `test_spdx_headers` (146/146 compliant), `test_editor` (16/16), `test_docs` (8/8). (`test_contracts` requires pinned Lean 4.35.0; this host has Lean 4.36.0, where `proofs/check.py` verifies all 5 proof files cleanly.) No paid LLM API invoked.
- **RSI:** Compute geomean 3.899×→1.203× (kernel 26.04×→2.469×), durable geomean 2.088×→1.124×, 43/44 suites green -> remaining top loss is kernel checked-int/range-recursion/JSON-decode overhead on `ints-n100000` (4.324× kernel CPU) and `durable-n1000` full-input intent hashing (1.413× CPU, structurally disclosed in `report.md`) -> fixed boxed `Val` + $O(n^2)$ journal + 3-primitive `derive_*` + unverified durability at architecture level (`rust-aot-typed-1`, `PRAGMA data_version` O(1) cache + streaming `CC_SHA256`, generic `derive_typed<T>`, 7 Lean 4 durability theorems) with permanent regression tests (`test_durable_sota`, `test_derive_typed_generic`, `test_durability_proof`).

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

## 2026-10-29: ITER — Night session round 2: owner decisions implemented, validated and repaired (Claude)

Work done 2026-10-27 (03:00–13:00), integrated 2026-10-29. Transcribed from six lane receipts, nineteen
repair receipts (one reconstructed by the integrator) and twenty-one validator reports under
`language/reports/` and `language/validation/`; claims are the authors' own. Status words: **closed** =
repaired and confirmed by a later independent revalidation; **unvalidated** = repaired in round 3, no
revalidation ran (the round-3 revalidators died on the account's model limit); **open** = recorded, not
fixed. Final validated state of every lane is its `*_revalidation_r2` report. Uncommitted at the time of
writing.

**Owner decisions implemented (all eleven, `ops/decisions/owner-decisions-2026-10-27.md`):**
16 MiB host input bound in `cli.rs` and `capabilities.py` (`reports/boundary_r1.md`, reference half
`boundary_r1_repair_1.md`); `E_STORE_SEMANTICS` in legacy, general and native engines
(`durable_policy_r1.md`); `E_LOCK_REQUIRED` for new durable identities on the reference
(`durable_policy_r1.md`) and the binary (`simplicity_repair_1.md`, new `lock.rs`); `CONTRIBUTING.md` with
Apache-2.0 §5 inbound = outbound and DCO 1.1 (`licensing_closeout_r1.md`); copyright line confirmed
unchanged; SPDX headers on 103 sources with `tools/spdx_headers.py` and a guard test
(`spdx_headers_r1.md`); notice bundle beside each binary by default (`compile_hardening_r1.md`) with
`--no-notices` wired (`licensing_closeout_r1_repair_1.md`); 1.25x kept, VAL-C-BENCH FAIL reported;
VAL-E-LIVE/VAL-X-EVAL excluded; branch only; three repair rounds per lane honoured (round 3 cut short by
the limit, not by policy).

**Closed (repaired and independently confirmed):**
- boundary D1 (high): reference `--input-file` still bounded at 1 MiB (owner's "both engines" landed in
  one; `__main__.py` was another lane's file, left as a patch). Root cause: lane file ownership during
  parallel work. Fixed `boundary_r1_repair_1.md` (the dead first attempt had applied the patch; verified
  equal). Closed per `validation/boundary_revalidation_r1`.
- boundary D3/D4 (low): non-UTF-8 input file `E_INPUT` (native) vs `E_ENCODING` (reference); config bound
  message typo `"exceeds1MiB"`. Fixed `boundary_r1_repair_1.md`; closed per `boundary_revalidation_r1`.
- boundary (revalidation 1, medium): `tests/test_input_boundary.py` red 1/6 because the native binary
  started requiring `--lock` (08:24) and the test passed it to the reference only. Fixed
  `boundary_r1_repair_2.md`; 6/6 per `boundary_revalidation_r2`.
- benchmarks: native created the store before `E_BUDGET` for `--fuel 0`/`--depth-limit` (pre-existing,
  found by `boundary_r1_repair_1.md`); closed by `durable_policy_r1_repair_1.md` (`cli.rs::budgets` before
  `DurableHost::open`), confirmed `durable_policy_revalidation_r1` (O1).
- compile D6 (medium, from round 1): `RUSTFLAGS` and relatives defeated `--remap-path-prefix` while the
  receipt reported `path_remap`. Root cause: remap flags handed to Cargo through the lowest channel. Fixed
  `compile_hardening_r1.md` (cleared + recorded, `CARGO_ENCODED_RUSTFLAGS`); closed per
  `compile_hardening_scrutiny_r1`.
- native F2 (low, from round 1): 15 Rust-emitted codes unregistered. Fixed `compile_hardening_r1.md`;
  registry test now scans `native_src/src/*.rs`; VAL-F-DIAGNOSTICS PASS in all three validations.
- compile (found by the lane): `compile` at IR depth 512 died with an uncaught RecursionError while
  `check` accepted it; type annotations fell to the parser's RecursionError backstop at host-dependent
  depth. Fixed with `MAX_NESTING=256` / `MAX_TYPE_NESTING=128` (`compile_hardening_r1.md`); confirmed
  `compile_hardening_scrutiny_r1` and both revalidations.
- compile D7 (medium-low): `CARGO_PROFILE_*` and config-file `[profile.release]` changed the binary with
  nothing recorded. Fixed `compile_hardening_r1_repair_1.md` (cleared + recorded, Cargo cwd = staged
  manifest, `RELEASE_PROFILE` pinned via `--config`); binary baseline moved once (`ff927d7d…` →
  `e7a67edc…`, Cargo hashes explicit profile values). Closed per `compile_hardening_revalidation_r1`.
- compile D8 (low): `compile` ran `rmtree` on a `<output>.notices/` it had not created. Fixed
  `compile_hardening_r1_repair_1.md` (exclusive `mkdir` claims; staging child); TOCTOU reprobe refused per
  `compile_hardening_revalidation_r2`.
- compile D9 / licensing D2 / simplicity F4 (medium): `--no-notices` defined but not wired in `__main__.py`
  (another lane's file). Fixed `licensing_closeout_r1_repair_1.md`; verified by `compile_hardening_r1_repair_1.md`
  and all later validators.
- compile D10 (medium): `CARGO_BUILD_TARGET` / config `[build] target` moved Cargo's output to
  `<target>/<triple>/`, so the backend copied the previous program's `target/release` binary and reported it
  as compiled with the new closure hash; fresh cache → raw `[Errno 2]`. Fixed `compile_hardening_r1_repair_2.md`
  (artifact path from Cargo's JSON report, variable cleared); hash-neutral. Closed per
  `compile_hardening_revalidation_r2`.
- durable D5 (low, from round 1) → reopened as N1 (medium): `is_sidecar` compared bytes while APFS compares
  case-folded, NFD-normalized names, so `S.SQLITE-journal` migrated the store and SQLite deleted the
  "backup" inside the transaction. Fixed `durable_policy_r1_repair_1.md` (folded comparison, backup
  re-verified before COMMIT); 24 spellings refused per `durable_policy_revalidation_r1`.
- durable N2 (low): `store-info` traceback on a BLOB `store_meta` row. Fixed (`blob_hex`); closed r1.
- durable N3 (medium): rejected typed `--inputs` created the store and minted an identity carrying the
  rejected inputs on both engines; the corrected invocation was then `E_RUN_MISMATCH`. Root cause: the
  evaluator was the only place that knew whether inputs fit the entry. Fixed `durable_policy_r1_repair_1.md`
  (`validate_inputs` / `admit_inputs` before the store opens); 108/108 no-file per r1 and r2.
- durable O1 native (low): `--fuel 0` / `--depth-limit 0,257,-1` created the store on the binary. Fixed
  `durable_policy_r1_repair_1.md`; closed r1.
- durable N4 (low): native read `--max-calls` after the lock policy. Fixed `durable_policy_r1_repair_2.md`
  (one line moved); closed r2.
- durable N5 (low): non-UTF-8 TEXT in `store_meta` was `E_HOST_IO` (sqlite3 text factory) on the reference
  and a caught rusqlite panic on native. Fixed `durable_policy_r1_repair_2.md` (`tolerant_text`;
  `ValueRef` read; `repr(bytes)` rendering shared), plus adjacent `require_migratable` TypeError; closed
  r2 (16 byte strings × 5 surfaces × 3 engines).
- licensing (round-1 low): `copy_supplied` did not confine `SOURCE.json` paths. Fixed
  `licensing_closeout_r1.md` (`confined_path`, `E_PACKAGE_INPUT`); 43 cases clean per scrutiny.
- licensing D1 (medium): `test_distribution` durable test `E_LOCK_REQUIRED`. Fixed
  `licensing_closeout_r1_repair_1.md` (asserts the refusal, then locks); closed r1.
- licensing D3 (low): malformed `SOURCE.json` (NUL, non-string path, bad shapes) tracebacked. Fixed
  `licensing_closeout_r1_repair_1.md` (`validate_resource_record`); closed r1.
- licensing D5 (low): CONTRIBUTING/LICENSE-PROPOSAL silent on SPDX. Fixed repair 1; closed r1.
- licensing A (low): rust-std `limits` non-list → TypeError. Root cause: round 1 validated the fields the
  copier reads, not the fields the writer reads. Fixed `licensing_closeout_r1_repair_2.md`; closed r2.
- docs `docs_r2` (two high, two medium, four low): `E_LOCK_REQUIRED` undocumented and every public durable
  walkthrough failing on its first command; binary and reference disagreeing on the lock rule; README
  `--no-notices` left-undone note; `fmt` canonical form contradicting SPEC; `design/` links not in the
  wheel; default module root undocumented; `--help` describing 9 of 18; nameless `E_IMPORT`; plus a ninth
  found by the repair (SPEC inventory `Missing` shadowed a builtin constructor). Fixed `docs_repair_2.md`
  (docs), `simplicity_repair_1.md` (binary lock rule, formatter, help texts); confirmed closed in
  `docs_revalidation_r1`.
- docs `docs_revalidation_r1` (seven low): stale `--help` "only nine", `fmt` "every shipped .prm",
  `proofs/` "shipped", `if` and multi-field constructors absent from SPEC-v1, contract paragraph gaps,
  apps/README "separate roadmap gate". Fixed `docs_repair_3.md`; VAL-F-DOCS PASS per `docs_revalidation_r2`.
- simplicity F1–F8: F1/F2 closed by `docs_repair_2.md`; F3 (engines diverge on minting without `--lock`)
  closed by `simplicity_repair_1.md` (`lock.rs`); F5/F6 (undocumented binary options, `reconcile`,
  `contract`, 40 arguments without help) and F7 (every shipped `.prm` failed `fmt --check`; formatter
  rewritten to the documented layout, sources rewritten layout-only) and F8 (trailing commas at 6 of 11
  sites, leading zeros, undocumented block-bodied arms) closed by `simplicity_repair_1.md`; PASS per
  `simplicity_revalidation_r1`.
- simplicity N1–N4 (low): formatter `- (x + 1)` / `[ [1], [2]]` (one emission line ignored
  `tight_left`); `lockfile.read_lock` OverflowError/MemoryError on a huge `bytes` (now bounded 0..=1 MiB,
  `E_LOCK_INVALID`; out-of-range sizes that were `E_LOCK_MISMATCH` are now `E_LOCK_INVALID`, disclosed);
  `runtime_hash` counted `native_src/target/**/*.rs` that staging dropped, so a stray `cargo check`
  broke every `compile` with `E_NATIVE_RESOURCES`. Fixed `simplicity_repair_2.md`; PASS per
  `simplicity_revalidation_r2`.
- tooling D3 (medium, from round 1): Lean `unusedVariables` under `warningAsError` refused true
  obligations. Fixed `tooling_hardening_r1.md` (lint option inside the hashed generated source; `sorry` and
  every other warning still fatal). Consequence by design: all existing proof-bearing approvals
  invalidated; inventory obligation `proof_sha256` `42964955…` → `98c6c71c…`. VAL-D-CONTRACTS PASS three
  times.
- tooling trace lows (round 1): non-dict identity rows, `reconciled` status, vendor key names. Fixed
  `tooling_hardening_r1.md`; confirmed scrutiny.
- tooling symlink loops in `contracts.py`, `providers.py`, `interop.py`, `lsp.py` (3.11/3.12). Fixed
  `tooling_hardening_r1.md` via `general.checker.resolve_path` with a static test; confirmed scrutiny.
- tooling T1/T2/L1 (low): SQL NULL in address columns tracebacked; `passphrase`/`jwt`/`assertion`/`otp`
  and URL-shaped keys visible; loops at `inspect_general`, `inspect_store`, capabilities root. Fixed
  `tooling_hardening_r1_repair_1.md` (loop root accepted like an absent root, as native does); closed r1.
- tooling B1 (low): BLOB in NOT NULL text columns tracebacked (round 1's "refused by SQLite itself" was
  false for BLOB). Fixed `tooling_hardening_r1_repair_2.md` (`require_text` over every read column); closed r2.
- benchmark harness lows (round 1): duplicate `--timing` accepted; `parse_timing` accepted NaN/negative;
  baseline `E_CAPABILITY` unregistered. Fixed `boundary_r1.md`; confirmed `boundary_scrutiny_r1`.

**Repaired in round 3, unvalidated (no revalidation ran):**
- boundary (low): reference host JSON lenient where native is strict (NaN/Infinity/lone surrogates
  `E_INPUT_TYPE` vs `E_INPUT`; nesting bound at the interpreter's recursion limit, differing between 3.11
  and 3.15). Repaired `boundary_r1_repair_3.md` (`capabilities.parse_inputs`, 2048 containers, decoder
  under `host_stack`); 21/21 shapes agree per the receipt.
- boundary (low): `report.py` lockfile sentence named the reference only. Repaired `boundary_r1_repair_3.md`.
- boundary (medium, third occurrence): published benchmark identities stale after a `native_src` edit.
  Republished 11:25–11:34 (`boundary_r1_repair_3.md`, 13.40x, 23/23 identity checks, no later `native_src`
  edit per the receipt). Any further `native_src` edit before commit re-opens this.
- compile D11 (medium-low): `CARGO_INCREMENTAL` / `CARGO_BUILD_INCREMENTAL` / `[build] incremental`
  changed the binary while the result reported `incremental: false` and `cleared []`. Repaired
  `compile_hardening_r1_repair_3.md` (cleared + recorded, `--config build.incremental=false`, hash-neutral).
  VAL-F-REPRO stays FAIL until revalidated.
- compile D12 (low): inferred type nesting unbounded by the frontend (`check`/`run` accept, `compile`
  `E_IR_LIMIT`). Repaired `compile_hardening_r1_repair_3.md` (`Checker.expr` applies the 128 bound).
- durable W1 (low): hand-made WAL store resumed on the reference, `E_HOST_IO` lockless on native (Apple
  SQLite 3.54.0 refuses a plain read-only open without `-shm`); `runtime-inspect` left `-wal`/`-shm`.
  Repaired `durable_policy_r1_repair_3.md` (`trace.no_live_wal_index`, `immutable=1`, one predicate three
  callers).
- durable M1 (low): valid-text declaration rendering differed between engines; Python's `repr` differs
  between 3.11 and 3.15 (Unicode 14 vs 17) and is not the oracle. Repaired `durable_policy_r1_repair_3.md`
  (`declaration_repr` / `text_repr`, one written rule, 15/15 identical). Subsumes repair 2's quote nit.
- durable (low): `--timeout` rejection text differed. Repaired `durable_policy_r1_repair_3.md`.
- licensing B (low): deeply nested `SOURCE.json` → RecursionError traceback at the CLI on 3.11. Repaired
  `licensing_closeout_r1_repair_3.md` (`supplied_resource` catches it → `E_PACKAGE_INPUT`).
- tooling B2 (low): legacy `steps.step` text/BLOB/REAL and `effects.state` BLOB past its CHECK tracebacked
  in `trace`. Repaired per agent evidence (`require_step`, state check; `repro-after-*` logs
  `TRACEBACKS 0 of 30`); receipt `tooling_hardening_r1_repair_3.md` written by the integrator from the
  evidence directory, nothing rerun.

**Open (recorded, not fixed):**
- **Closed at integration (2026-10-29):** `test_general_core.test_depth_bound_reached_before_host_stack`
  (nested=True) errored on 3.11 and 3.15: `native_repair_1`'s 400-deep parenthesis fixture vs
  `compile_hardening_r1`'s `MAX_NESTING=256`. In lane logs since 05:19 per `compile_hardening_r1_repair_3.md`; five receipts and one validator report name it; none
  owned both files. Root cause: two lanes' intents on one fixture. Fix: the fixture nests 100 (each `1+(` costs two
  parser levels, about 200 of the 256), still far deeper than any shipped program; the bound stays 256
  (`reports/integration_round2_2026-10-29.md`). Green on both interpreters.
- VAL-C-BENCH FAIL by owner decision: compute geomean 13.4–13.6x (full process), 170–174x kernel, ~3x
  durable against the unratified 1.25x; every run under load (1.5–18 recorded); no profiling or
  optimization attempted. Durable intent identity still embeds full run inputs (round 1).
- `benchmarks/workloads/*.prm` not in canonical `fmt` layout (goldens and run identities depend on their
  closure hashes; `simplicity_repair_1.md`).
- Reproducibility stated limits (`design/compile-hardening.md`, `design/reproducibility.md`): per-package
  and build-override profile tables in config files Cargo reads; config-file `[build] target` changes the
  hash silently (pinning `--target <host>` measured not hash-neutral, declined, owner option);
  `RUSTC`, `RUSTC_WRAPPER`, `CARGO_BUILD_RUSTC*`, `CARGO_HOME` not cleared; extracted registry source a
  trusted input; `general_ir.encode` still host-bound for foreign IR deeper than the host limit.
- Cross-engine envelope differences, `product_defect: false`, awaiting an owner decision:
  `diagnostic.source` (reference `.prm` path vs native null); `E_HOST_IO` OS strings; wrong-lock code
  `E_LOCK_MISMATCH` (native) vs `E_LOCK_ENTRY` (reference); `--inputs` with `--input-file` argparse exit 2
  vs native `E_ARGUMENT` JSON; argparse rc 2 for non-integer `--fuel` or leading-dash run id; NaN inputs;
  run-id vs budget rejection order; 2**64 budgets accepted.
- durable: `-wal`-named backup with the name check bypassed is adopted by SQLite and deleted at close
  (unreachable through the CLI); Apple SQLite keeps `-wal`/`-shm` after the engines' read-write
  connections; a legacy store forged on both axes gains general tables (observation); native `lock.rs`
  accepts any `i64` for module `bytes` (simplicity P2; README and `design/lockfile.md` say "same checks",
  now inexact); `tests/test_native_execution.py` carries two unused imports.
- licensing: refused or interrupted `notices`/`compile` run leaves a partial, unmarked bundle directory
  that blocks a rerun (owner policy since scrutiny defect 4); hard link or directory at a record's
  destination written through at function level; 3.11 vs 3.15 ENAMETOOLONG/loop behaviour (`incomplete`
  exit 0 on 3.15); unread `SOURCE.json` keys unchecked (inert); unsigned records rewritable (known).
- docs: eight low gaps listed in `validation/docs_revalidation_r2` (see `language/VALIDATION.md`); product
  items the docs now compensate for: nameless `E_IMPORT` (`general/checker.py`), `E_CONTRACT_SCHEMA`
  message shared by malformed spec and wrong `--inputs` keys, init-authority raw `[Errno 17]`, wheel ships
  no `design/` notes; `design/verification.md` silent on the lint exclusion; `reports/proofs_r2.md` and its
  `.lean` record the pre-change `proof_sha256` (`42964955…`), existing approvals need re-approval.
- simplicity: P1 formatter trailing whitespace when a comment follows a comma inside a bracket (and it is
  the canonical fixed point); glued `List<I64>= []` lexes as `>=` and is kept (disclosed in SPEC-v1);
  test-only hooks on public surfaces (`--fault-config`, `migrate --fault`, `notices --native-root`); four
  read-only views of one store; `--json` with three meanings; dead surface `E_NATIVE_UNAVAILABLE`,
  `Capabilities.admit_url`; registry category for `E_IR_*` ("runtime-or-host", "format" would fit).
- tooling: redaction heuristic leaves `nonce`, `WWW-Authenticate`, `connection_string`, two-word
  `passphrase` spellings, a zero-width-space key and the `[{name, value}]` header-list form visible (O3,
  O5); `trace` does not consult `store_meta.semantics` (O6, owner decision); the host-chosen `--lean`
  binary is trusted (O7, by design); SIGKILL during `approve` leaves a temp dir and an orphan `lean` (O2);
  LSP loop-root behaviour differs by interpreter (pinned by tests, unifying would change 3.13+);
  `runtime_cli.py:49` bare `resolve()` (reached only after a successful read).
- boundary: `read_text` host operation stays 1 MiB in both engines (undecided); the 2048-container bound is
  verified on 3.11.17 and 3.15.1 only; 16 MiB of brackets costs the reference ~1 s (accepted).
- **Closed at integration (2026-10-29):** `test_native_transport_integration` (both tests) failed `E_LOCK_REQUIRED`
  in the integrator's first full run, as `boundary_r1_repair_1.md` had named: the tests minted new durable
  identities without a lock. Fix: a `lock()` helper writes `primordial.lock` through the real CLI and both runs
  pass `--lock`; no assertion weakened (`reports/integration_round2_2026-10-29.md`). Green on both interpreters.
- Stray untracked `language/primordial/__main__.py.orig` (05:39, a patch tool's residue) flagged by five
  receipts; removed by the integrator on 2026-10-29, not committed.

**Infrastructure and process:**
- The first workflow attempt died at 06:30 when every repair agent hit the account's session limit; the
  integrator patched the orchestration script to tolerate a missing agent result and resumed from cache.
  Round 3 died the same way (seven agents). Root cause: account limit, not the work; prevention: the
  script change, and receipts written before revalidation so evidence survives a dead agent (the tooling
  repair-3 agent left evidence but no receipt; the integrator reconstructed it and says so).
- Parallel lanes on one tree: five receipts report another lane's edit landing mid-run (`E_LOCK_REQUIRED`
  breaking tests in four lanes; `cargo(cwd)` signature breaking the durable harness, fixed by
  `simplicity_repair_1.md`; benchmark identities stale three times). Prevention adopted by the lanes:
  prove a failure is not yours by stripping your change (`spdx_headers_r1.md`); take the benchmark report
  last, after every edit (`boundary_r1_repair_3.md`); check the working tree before re-fixing a
  neighbour's finding.
- A repair agent's `sed -i` over logs still being written truncated two stdout copies
  (`boundary_r1_repair_3.md`, kept and named; the harness's own log is complete).
- Lane first-run test expectations wrong and corrected with logs kept: `compile_hardening_r1` (two),
  `compile_hardening_r1_repair_3` (two), `tooling_hardening_r1` (two), `durable_policy_r1_repair_2` (one,
  the product correctly refused to overwrite a differing backup), `durable_policy_r1_repair_3` (one),
  `simplicity_repair_2` (one), `tooling_hardening_revalidation_r1` (one validator expectation).
- **Environment:** the machine rebooted on 2026-10-28 and wiped `/private/tmp` (Lean, the shared Cargo
  target, every lane's scratch). Lean 4.35.0 re-provisioned 2026-10-29 from the pinned URL, archive
  hash `c0c6f34f…77c2` equal to `ops/lean-toolchain-receipt-second-machine.json`. Second loss of the same
  toolchain; a durable location is an owner decision.

## 2026-10-29: ITER — Night session round 3: revalidations final, native runtime 13.4x → 4.15x (Claude)

Work done and integrated 2026-10-29 (about 07:00–14:16; workflow `wf_56175e4b-7be`, 13 agents, all completed).
Transcribed from five final revalidation reports on HEAD `510e7db`, one implementation receipt, three repair
receipts and four `bench_scrutiny` reports under `language/validation/` and `language/reports/`; claims are the
authors' own. Status words: **closed** = repaired and confirmed by a later independent revalidation; **open** =
recorded, not fixed. The five round-2 lanes and `native_perf_r1` iteration 1 have spent their three repair rounds;
nothing below is unvalidated except where a row says so. Interpreters: Python 3.11.17 and Python 3.15.2 (`.venv`,
Homebrew python@3.15 upgraded from 3.15.1 since round 2). Uncommitted at the time of writing.

**Closed (round-2 repairs confirmed by the final revalidations, all on HEAD `510e7db`):**
- boundary (low): reference host JSON lenient where native is strict. Repaired `boundary_r1_repair_3.md`
  (`capabilities.parse_inputs` with the codec's rules). Closed per `boundary_revalidation_r3`: every shape the
  repair named agrees on all three engines (61/63; the two residuals are new lows below). `report.py` lockfile
  sentence names both engines: closed.
- boundary 16 MiB (owner decision): `test_input_boundary` 8/8 on both interpreters run by the validator; 252 CLI
  runs, 0 tracebacks; PASS final.
- compile D11 (medium-low): `CARGO_INCREMENTAL` family changed the binary while the result said `incremental:
  false`. Repaired `compile_hardening_r1_repair_3.md`. Closed per `compile_hardening_revalidation_r3` (twelve
  incremental spellings give the control hash; a by-hand build without the pin differs, `13ca6b90…`, so the probe
  discriminates). **VAL-F-REPRO PASS** for the first time since round 1's D6.
- compile D12 (low): inferred type nesting unbounded by the frontend. Repaired `compile_hardening_r1_repair_3.md`
  (`Checker.expr` applies the 128 bound). Closed per `compile_hardening_revalidation_r3` (five inferred shapes,
  bounds coincide at 128 on 3.11.17, 3.15.2 and the native checker).
- durable W1 (low): WAL store with no live index. Repaired `durable_policy_r1_repair_3.md`. Closed per
  `durable_policy_revalidation_r3` (`runtime-inspect` creates no file on three engines; lockless resume identical).
- durable M1 (low): declaration rendering differed by interpreter. Repaired `durable_policy_r1_repair_3.md`.
  Closed per `durable_policy_revalidation_r3` (34 declarations, one message on three engines, byte-equal to the
  design rule).
- durable `--timeout` text (low). Closed per `durable_policy_revalidation_r3` (ten spellings incl. `nan`, `inf`,
  `1e400`, `-0` give `E_BUDGET "Positive deadline required"` on both engines, no file).
- licensing B (low): deep `SOURCE.json` RecursionError traceback on 3.11. Repaired
  `licensing_closeout_r1_repair_3.md`. Closed per `licensing_closeout_revalidation_r3` (128/128 CLI runs and 54
  function-level cases, 0 tracebacks; a negative control with the pre-repair handler restored still tracebacks, so
  the repair is the difference).
- tooling B2 (low): legacy `steps.step` and `effects.state` tampers tracebacked in `trace`. Repaired per agent
  evidence, receipt reconstructed by the integrator. Closed per `tooling_hardening_revalidation_r3`: the
  reconstructed receipt matches the committed diff exactly; 22 + 13 tampers are `E_JOURNAL` in all four views on
  both interpreters; the round-3 test fails 10/10 against a mutant with the checks removed.

**Performance lane `native_perf_r1`, iteration 1 (fixed and validated):**
- Root cause of the 13.4x compute gap: per-node `Arc` boxing of scalars, per-call address `format!` + `HashMap`,
  string-dispatched operators, out-of-line helpers without LTO, `LazyLock` spans, per-call `Type` construction;
  malloc/free over half of kernel CPU (profiles in `language/reports/native_perf_r1_iter1/profiles/`). Fixed by
  representation and emission changes with identical journal rows and diagnostics (lazy event addresses via
  `execution::Frame`; inline scalars in `Value`; `BinOp`/`UnOp` enums and static span/type tables; zero-copy text
  slices; boxed `Control::Error`, one-buffer canonical JSON, `prepare_cached`); republished 4.047x [4.016, 4.080]
  (`reports/native_perf_r1_iter1.md`). Validated by `bench_scrutiny_r2_iter1`: numbers reproduced to the sample,
  identities current for the first time in four rounds (39/39). Status: **closed** as a measurement; VAL-C-BENCH
  stays FAIL by owner decision while above 1.25x.
- P1 (high, introduced by the lane): the O2 `scalar_list_valid` fast path returned `Ok` for a list of scalars
  without visiting the elements, so the `depth > 128` check never ran for elements at depth 129; the reference
  and the HEAD binary refuse `E_VALUE_LIMIT`, the optimized runtime completed. Root cause: a success-only fast
  path judged at the list's depth instead of the elements'. Fixed `native_perf_r1_iter1_repair_1.md` (taken only
  while `depth < 128`), pinned `test_native_perf.NestingBounds`. Closed per `bench_scrutiny_r2_iter1_revalidation_r1`
  (nesting 72/72 across I64/Text/Bool leaves, 161/161 core parity).
- P2 (medium) and D13 (low-medium, found by `compile_hardening_revalidation_r3`): nested `vec!` macros in the
  generated Rust counted against rustc's recursion limit (128), capping type nesting at 126 after the static
  tables (127 at HEAD) against the checker's 128. Fixed repair 1 (every `Vec` rendered as `Vec::from([…])` /
  `Vec::new()`, no macro budget remains); nest127 and nest128 compile. Closed per revalidation 1 (`rustvec_probe`
  34/34; no `vec!` in any generated program).
- O1 (low): native `E_BUDGET` derive text said `external-call`, reference `model-call`. Fixed repair 1
  (`durable.rs::reserve` takes the caller's text). Closed per revalidation 1 (derive and foreign paths identical).
- O2 (low, documented T7 since round 2): another program's lockfile was `E_LOCK_MISMATCH` on the binary,
  `E_LOCK_ENTRY` on the reference, because the binary had no entry path. Fixed `native_perf_r1_iter1_repair_2.md`
  (`compile` embeds the entry path relative to the package root; `lock.rs` makes the reference's statement word
  for word; non-text `entry_path` refused `E_LOCK_INVALID` on both, was a reference TypeError). Closed per
  `bench_scrutiny_r2_iter1_revalidation_r2` (`lock_entry_probe` 10/10).
- O3 (low, documented since round 2): `--fuel NaN`/`1.5`/`-5`, `--depth-limit ten`, duplicate options gave
  argparse exit 2 or last-wins on the reference vs `E_BUDGET`/`E_ARGUMENT` JSON on the binary. Fixed repair 2 (one
  host-option grammar in `primordial/host_options.py` after `cli.rs`; duplicates `E_ARGUMENT "Duplicate option"`;
  `parse_args` inside the diagnostic boundary). Closed per revalidation 2 (sweeps 1188/1188, was 1183).
- N0 (high): repair 2 changed `lock.rs`, `cli.rs` and the emitter at 12:56 and did not republish; `benchmarks/report.*`
  stayed at the 12:23 repair-1 publish (27/39 identities); its receipt was forced with three sections "(in
  progress)" and `design/native-performance.md` claimed a rerun that did not happen. Root cause: a repair agent
  stopped before its last step and its records announced the step as done. Fixed `native_perf_r1_iter1_repair_3.md`
  (receipt completed as dated addenda, design sentence corrected in place, protocol rerun with
  `--fresh-root-targets --publish` as the last step, 13:45–13:53). Closed per revalidation 3 (39/39 incl.
  `entry_path`, two fresh roots equal the pins, `find -newer report.json` empty, byte-identical to the evidence run).
- N1 (low): `host_options.counter` used `str.strip()`, which treats U+001C–U+001F as whitespace where Rust's
  `trim()` does not; the reference completed and created a store where the binary refused. Fixed repair 3
  (explicit `WHITE_SPACE` equal to Rust's set). Closed per revalidation 3 (set equality computed over all code
  points with the validator's own rustc program; 25 + 8 + 4 spellings agree).
- N2 (low): two bad host budgets named in a different order by the two engines. Fixed repair 3
  (`budget_from_args` judges `--timeout` → `--max-output-bytes` → `--max-calls` like `cli.rs`). Closed per
  revalidation 3 (12/12 permutations).
- N3 (low, pre-existing): tampered lock with wrong module `path`, negative or over-limit `bytes` ran on a binary.
  Fixed repair 3 for the static statements (`bytes` range, `E_LOCK_ESCAPE`, "points at … instead of …" with the
  reference's words). Closed for every scoped statement per revalidation 3; the sha256 residue became N5 (open).
- N4 (low): the embedded entry path is a binary-identity input and the compile receipt did not record it. Fixed
  repair 3 (`entry_path` in the receipt and the published candidates). Closed per revalidation 3.
- boundary stale identities, fourth occurrence (medium, `boundary_revalidation_r3`): `cli.rs`/`durable.rs` edited
  at 11:49:58 by `durable_policy_r1` repair 3 after `boundary_r1_repair_3`'s 11:34:44 publish, committed as
  `510e7db` without a rerun. Closed by the perf lane's republishes (identities current at `bench_scrutiny_r2_iter1`
  and again at revalidation 3).

**Open after round 3 (recorded, not fixed; no repair round left for these lanes):**
- **N5 (medium)** `native_src/src/lock.rs`: no module-set or module-hash statement, so a lock with a phantom module
  (reference `E_LOCK_MISSING`), a dropped module (`E_LOCK_MISMATCH "Closure differs from lock; unlocked: ['data']"`)
  or a wrong module `sha256` (`E_LOCK_MISMATCH "Locked module … has changed"`) runs to `complete` on a binary;
  the closure hash is intact in every case. The records' "a binary carries no module sources" limit is false:
  `compile --emit-ir` carries each module's exact source text with sha256 and length equal to the lock's. Fix:
  make the statements from `ir.modules` with the reference's words; correct `design/lockfile.md:266,282`,
  `design/native-performance.md:334` and the repair-3 receipt's limit sentence; pin phantom/dropped/sha-wrong on
  both engines (`bench_scrutiny_r2_iter1_revalidation_r3`).
- boundary (low): 309–4300-digit integer literal `E_INPUT` on native (serde_json infinite f64) vs `E_INPUT_TYPE`
  on the reference (`capabilities.py` / `codec.rs`); `{"n":-0}` for an `I64` parameter completes on the reference,
  `E_INPUT_TYPE` on native (`codec.rs` keeps `-0` as `-0.0`). One engine must move each time.
- durable H1 (low): hot rollback journal makes the lockless resume `E_HOST_IO "attempt to write a readonly
  database"` on both engines; `--lock` recovers the same identity and removes the journal
  (`general_runtime.py` `run_exists`/`read_only_uri`, `durable.rs` `open_read_only`/`run_exists`).
- durable L1 (low): reference accepts `' 5'`, `'5 '`, `'5_0'`, `'٥'`, `'-0'` for numeric options that native
  refuses `E_BUDGET`; native trims for `--max-calls` but not `--fuel`/`--depth-limit`. Observed on HEAD before the
  perf lane's `host_options.py` grammar landed; whether that grammar closes it is not validated [unverified].
- compile (low): 129-deep explicit type argument reports `E_PARSE "Expected expression"` instead of `E_LIMIT`
  (`general/parser.py:219-226` speculative generic-call parse swallows the Diagnostic). Honest refusal; precision.
- licensing C (low, 3.15 only): unvalidated extra keys under `ref` copied verbatim into `third-party-notices.json`
  with `indent=2`; a 100000-deep value writes about 2·D² bytes (16 GiB observed until the disk was full), then
  `E_HOST_IO` ENOSPC without a traceback (`notices.py`). Partial bundle directory after a refusal stays an owner
  policy item.
- tooling B3 (low): `trace --source` with more step receipts than declared steps is an `IndexError` at
  `trace.py:624`. B4 (low): `artifacts.body` NULL past NOT NULL (schema rewrite) is a `TypeError` at `trace.py:308`,
  both schemas. O3 (low, carried): `pass_phrase`/`passPhrase`/`PassPhrase`/`pass-phrase`/`pass phrase` not
  redacted by default (`COMPOUND_WORDS` lacks `passphrase`). O2 (info): SIGKILL during `approve` leaves a temp dir
  and a running `lean`; no approval written; no product change required.
- perf lane lows left undone by repair 3 (`host_grammar_probe` 124/134 itemised in revalidation 3): double faults
  with a malformed budget spelling judged in different order (`E_BUDGET` vs `E_ENTRY`/`E_INPUT_TYPE`); argparse's
  own refusals (unknown option, missing value, leading-dash value, abbreviation) exit 2 with usage text;
  `E_HOST_IO` OS error text; reference text-mode format without `--json`; `bytes = 2^70` refused by both with
  `E_LOCK_INVALID` and different messages.
- Carried owner-decision items: `diagnostic.source` (reference `.prm` path vs native null or
  `primordial-source://…`); `E_HOST_IO` OS strings; `E_LOCK_MISMATCH` vs `E_LOCK_ENTRY` on HEAD (closed on the
  optimized tree by repair 2 per revalidation 2; the boundary validator's own shape not re-run [unverified]);
  partial notice bundle after a refusal; process-start floor (about 1.1 ms of 3.0 ms per process is the
  Security/CoreFoundation/SystemConfiguration/libsqlite3 frameworks linked via reqwest/hyper-tls; owner decision
  on a per-program dependency graph or a split runtime crate; now the floor of every n = 1000 ratio, 1.96–3.88x);
  durable `committed_output` O(n²) in derive count on both engines (reference `_committed_output_bytes` does the
  same; durable stays 7.1x at 1000 events).
- VAL-C-BENCH FAIL by owner decision: compute geomean 4.149x [4.110, 4.193] (from 13.396x at HEAD), kernel 26.06x
  (from 173.7x), durable 2.287x (from 2.93x) against the unratified 1.25x; eight compute cases above 2x; every run
  under load (2.1–7.3 recorded); movement between publishes (4.047 → 4.121 → 4.149) not isolated from load.
- Proposal, not implemented (`native_perf_r1_iter1_repair_3.md`): a check that fails when any file under
  `language/primordial/native_src` or `native_backend.py` is newer than `benchmarks/report.json`. Stale identities
  happened five times across rounds 2 and 3.
- Still pending from round 2: repair round 3 for docs (eight lows) and simplicity (P1, P2); `benchmarks/workloads/*.prm`
  not in canonical `fmt` layout; reproducibility stated limits; `read_text` 1 MiB.

**Perf lane's and validators' own tooling mistakes, retained in evidence:**
- iteration 1: a micro-harness golden check ignored the record envelope (tooling only, fixed in minutes,
  `measurements/base.txt`); a zsh unquoted `$FILES` test invocation loaded no module
  (`tests/o5-py3.11-invocation-error.log`).
- repair 1: a zsh unsplit `$ARGS` reproduction attempt, same class as iteration 1's, kept in evidence.
- repair 2: receipt forced with Summary, Verification and Shared-record sections "(in progress)", test reruns in
  flight, no republish (N0 above).
- repair 3: `test_native_transport_integration` imports its sibling by bare name and loads only under
  `discover -s language/tests` (one loader error in the non-discover run, all 187 real tests ok); not changed, not
  a product defect.
- `bench_scrutiny_r2_iter1_revalidation_r3`: first chain run of `core_parity`/`sweeps`/`durable_probe` failed on the
  validator's omission of the probes' `programs/` directory (`*-run1-missing-programs.log`, rerun);
  `recompute_stats` carried a stale "nine cases above 2x" expectation (eight this run; verified by hand).
  Revalidation 2: `host_grammar_probe` first crashed on a `5\x00` argv case (removed, rerun).
- `boundary_revalidation_r3`: probe programs first lacked a module header (`E_TOKEN`), the probe first crashed on
  bare-integer expected values, 15 expectation rows used the malformed-JSON message for valid-JSON-wrong-shape
  inputs; all kept in logs.
- `compile_hardening_revalidation_r3`: two lane-test runs and two D11 probe runs lost to `E_NATIVE_SPACE`, archived
  as `space-exhausted-run*/`; `durable_policy_revalidation_r3`: first lane-test attempt lost the same way
  (`lane_test_…-attempt1-E_NATIVE_SPACE.log`); `licensing_closeout_revalidation_r3`: its own first
  `test_distribution` run failed on the disk it had filled.

**Infrastructure and process:**
- Disk: the licensing validator's 16 GiB probe took free space from 17–19 GiB to 0.86–1.3 GiB between about 10:16
  and 10:25; two sibling lanes (compile, durable) and the licensing lane itself hit the product's 1 GiB reserve
  (`E_NATIVE_SPACE`) and reran. Root cause:
  validators share one disk and no lane budgets its scratch. Prevention: not built; a hazard for any round that
  runs validators concurrently on one volume.
- Interpreter: the `.venv` interpreter is Python 3.15.2 where the round-2 records and the iteration-1 receipt say
  3.15.1 (round-2 suite log `suite-py3.15.1.log`). Integrator's reading: `.venv/pyvenv.cfg` says 3.15.1 and
  `.venv/bin/python` resolves through `/opt/homebrew/opt/python@3.15` to the Cellar's current 3.15.2; Homebrew
  upgraded between rounds without a venv change.
- Ledger: the Mac mini did not resolve from this machine; repair agents queued their rows in
  `~/.claude/data/ledger-pending.jsonl` ("queued, not recorded").
- Loop rule: the optimization loop stopped after iteration 1 because N5 remained open after the third repair; no
  iteration 2 on top of a correctness defect.
- Stale identities: five occurrences across rounds 2–3 (`boundary_scrutiny_r1`, `boundary_revalidation_r1`,
  `boundary_revalidation_r2`, `boundary_revalidation_r3`, `bench_scrutiny_r2_iter1_revalidation_r2`); "publish
  last" held only when the publisher was also the last editor and finished its last step.
- Integration: full suite on 3.11.17 and 3.15.2 by the integrator after this record; results in
  `language/VALIDATION.md` and `language/reports/integration_round3_2026-10-29.md`.

## 2026-10-29: FIX — N5: the binary makes the lock's module-hash and module-set statements (Claude)

**Defect** (`validation/bench_scrutiny_r2_iter1_revalidation_r3`, medium): a compiled binary ran to `complete` under a
tampered lock (recomputed `lock_hash`) that listed a phantom module, dropped a module of the closure, or carried a wrong
module `sha256` or a statically valid wrong `bytes`; the reference refused every one. `native_src/src/lock.rs` ended its
module loop "where the reference reads the file" and never compared the locked module set to the embedded closure.

**Root cause**: a false belief, written into `lock.rs`'s module doc, `design/lockfile.md` and `design/native-performance.md`
by the round-3 repairs, that "a binary carries no module sources". The embedded IR has carried each module's exact source
text since 71c4c16 (`general_ir.py` `'source'`), and the frontend decodes files as strict UTF-8 with no normalization, so
re-encoding gives the locked bytes back. Nobody checked the IR before writing the limit down; three repairs built on it.

**Fix**: `lock.rs` makes `E_LOCK_MISMATCH "Locked module … has changed"` from `ir.modules[].source` (byte count and
sha256) in the reference's loop position, then `locked_load`'s `"Closure differs from lock; unlocked: […], unused: […]"`
(Python `str(list)` spelling) before the closure hash. A locked module outside the closure has no source in the binary and
is left to the set statement. Remaining, pinned as a documented difference: an absent phantom file is `E_LOCK_MISSING` on
the reference (it resolves the package root at run time) and the set statement on a binary (no package root). Design
records corrected in place with a dated N5 section; the repair-3 receipt carries a correction note, its text unchanged.

**Tests**: `tests/test_native_perf.LockModuleStatements` (3 tests, 8 tampered shapes equal on both engines plus the
absent-phantom pin); `LockEntryParity.test_library_build_without_a_source_path_keeps_the_closure_statement` now expects
the set statement. Protocol republished last (`reports/n5_lock_repair_2026-10-29/`): compute geomean **4.197x [4.144, 4.246]** (repair 3: 4.149x [4.110, 4.193]; the intervals overlap and the only runtime change is one sha256 of each module's embedded source per `--lock` process start), kernel 26.12x [25.69, 26.54], durable 2.258x [2.223, 2.288]; 30/30 valid, 0 failed, 818 samples; identity agrees across the checkout and two fresh roots with fresh targets, runtime sources `8a6d503e…`; 17:04–17:12 local on 2026-10-29, load 2.95 → 3.13; `benchmarks/report.*` byte-identical to `reports/n5_lock_repair_2026-10-29/protocol-run/`; no `native_src`, backend, grammar or harness file newer than the publish. Full suite: 385 tests on Python 3.11.17 (255 s) and 3.15.2 (263 s), 384 passed, 1 skipped (`test_provider_live`), 0 failures on both; the three new tests are `LockModuleStatements`; logs `reports/n5_lock_repair_2026-10-29/suite-py3.11.17.log`, `suite-py3.15.2.log`.
Not independently validated. Ledger: Mac mini unreachable, rows queued in `~/.claude/data/ledger-pending.jsonl`.

## 2026-10-29: FIX — The nine itemised lows of round 3 (Claude)

Closed solo, after N5, each in its lane's test file; not independently validated; no `native_src` change, so the
published benchmark identities stay current. Detail per item in `language/VALIDATION.md` "The nine lows closed after
the round".

- **Boundary, 309–4300-digit integer and `-0`** (`boundary_revalidation_r3`): the reference's `parse_inputs` read a
  JSON integer literal with Python's `int` while the native codec reads it as serde_json does (an integer beyond u64
  is an f64, beyond f64 non-finite, `-0` the float -0.0). Root cause: the reference's promise "the typed check only
  ever sees values both engines parse alike" was implemented for floats, constants, nesting and surrogates but not
  for integer literals. Fix: `parse_int=_integer_like_native` in `capabilities.py`. The reference moved because the
  native codec cannot see the literal's text and folding `-0.0` there would also accept `-0.0`. Both shapes now one
  code on both engines (`test_input_boundary`, 5 new shapes + the I64 `-0` case).
- **Durable H1**: documented in `design/lockfile.md` (the read-only existence check cannot roll a hot journal back;
  that is the lockless policy; `--lock` once recovers). No engine changed; both agree.
- **Durable L1**: already closed by `host_options.py` (perf repair 3); verified with the validator's 16 spellings on
  both engines and pinned in `HostOptionGrammar`.
- **Compile, 129-deep explicit type argument** (`compile_hardening_revalidation_r3`): the speculative `name<` parse
  caught every Diagnostic and rewound, so the type bound's `E_LIMIT` became `E_PARSE "Expected expression"`.
  Fix: `E_LIMIT` propagates (`parser.py`); comparisons still parse. Pinned on every interpreter.
- **Licensing defect C** (`licensing_closeout_revalidation_r3`): `ref` was copied verbatim into the JSON summary with
  only its three label keys validated, so an unvalidated key under it carried arbitrary bytes (a 100000-deep value
  wrote 16 GiB until the disk was full). Fix: `ref` may carry only `kind`, `name`, `commit`,
  `matches_cargo_vcs_info`, `tag_object` (the keys the shipped records use); others are `E_PACKAGE_INPUT`.
- **Trace B3** (`tooling_hardening_revalidation_r3`): `trace_legacy` indexed the declared steps by receipt count;
  more receipts than steps was an IndexError traceback with `--source`. Fix: a matched program bounds the count and
  the highest step; `E_JOURNAL "Malformed step receipts: …"` (O11 folds in).
- **Trace B4**: `describe_artifact` took `len()` of a NULL body (reachable past NOT NULL by a schema rewrite),
  a TypeError traceback. Fix: the `not-text` verdict with 0 bytes.
- **Trace O3**: `passphrase` added to `COMPOUND_WORDS`; the five split spellings are hidden by default.

Full suite: 390 tests on Python 3.11.17 (264 s) and 3.15.2 (277 s), 389 passed, 1 skipped (`test_provider_live`), 0 failures on both; the five new tests are in `test_input_boundary`, `test_compile_hardening`, `test_trace` (3); logs `reports/lows_repair_2026-10-29/suite-py3.11.17.log`, `suite-py3.15.2.log`. Ledger: Mac mini unreachable, rows queued in `~/.claude/data/ledger-pending.jsonl`.

## 2026-10-29: FIX — Docs and simplicity repair round 3 (Claude)

The last repair round for VAL-F-DOCS and VAL-X-SIMPLICITY (three per lane, owner decision), done solo after the
nine lows; receipt `language/reports/docs_simplicity_repair_3_2026-10-29.md`; not independently validated; no
`native_src` change, so the published benchmark identities stay current. Detail per item in `language/VALIDATION.md`
"Docs and simplicity repair round 3".

- **Docs, eight lows of `docs_revalidation_r2`**: all documentation, each re-derived from the reference CLI before it
  was written and pinned with its sentence in the new `tests/test_docs.py` (8 tests). README: the binary's lock
  checks share codes and messages except the OS text after `Lockfile cannot be read: ` (and the same sentence's
  "no module sources to hash", false since N5, replaced by the module statements; SPEC-v1 and `design/lockfile.md`
  likewise); `trace` of a finished schema-1 store without `--source` is `undetermined`; a resource-scoped
  `E_PERMISSION` fires after the store and run row exist, an effect-name refusal before the store opens; the Lean
  archive's install step; the `fmt` sentence scoped to the four shipped locations with `proofs/examples/pure_scope.prm`
  named as a non-canonical fixture; the setuptools minimum stated as declared (pyproject) and not enforced by the
  direct build or `package`. apps/README: the worker request at version 2 needs `expected: 2`; the shipped
  `worker.json` gives `E_VERSION_CONFLICT`. SPEC-v1: the `E_TYPE` row says the operator message names the right
  operand's type as expected.
- **Simplicity P1** (`formatter.py`): `flush()` emitted the line with the separating space the `,` branch had
  already appended, so a comment after a comma inside a bracket left a trailing space in the canonical rendering.
  Root cause: the space is appended before the next token is known. Fix: `rstrip()` in `flush()`; documented
  sources unchanged; pinned in `test_editor`.
- **Simplicity P2** (`lock.rs` `bytes` bound): found already closed by the native lane's repair 3 and N5
  (`lock.rs:34,125-127,181-182`; `test_native_perf` parity tests, 4 OK this session); recorded in
  `design/lockfile.md`, nothing in `native_src` edited.

Full suite after these changes: 399 tests on Python 3.11.17 (273 s) and 3.15.2 (278 s), 398 passed, 1 skipped (`test_provider_live`), 0 failures on both; the nine new tests are `test_docs` (8) and `test_editor` (1); logs `reports/docs_simplicity_repair_3_2026-10-29/suite-py3.11.17.log`, `suite-py3.15.2.log`.

## 2026-10-31: ITER — Night round 4, phase A: revalidations r3, stale-identity guard, lock corpus, pooled list buffers (Claude)

Owner launch; one workflow of six agents from `de4712b`; receipt `language/reports/round4_phase_a_2026-10-31.md`;
not independently validated except the two validator lanes. Phase B (owner decisions) not started.

- **VAL-F-DOCS revalidation r3 PASS**, **VAL-X-SIMPLICITY revalidation r3 PASS** (`language/validation/*_revalidation_r3`):
  the round-3 repairs hold with the validators' own inputs. New lows recorded, not repaired (repair rounds spent): README
  and SPEC-v1 quote one `E_LOCK_MISMATCH` message where the module-set statement prints another; SPEC-v1's "one
  exception" misses the phantom-entry difference; a zero-field constructor has two accepted declaration spellings
  (`Read`, `Read()`, product); "only a PEP 517 front end enforces" needs "with build isolation"; Q1 three reference-only
  disk lock statements documented as "the one".
- **Stale-identity guard** (`tests/test_benchmark_identity.py`, `benchmarks/run.py`, `design/benchmarks.md`): root cause
  of five stale publishes across rounds 2–3 was that nothing compared the tree's native identity with the published
  report. The test recomputes runtime, workload, Cargo and emitter hashes from the tree and fails naming the stale set
  and the republish command; `run.py` now records the emitter's own sha256. Status: enforced in the suite.
- **S13 lock corpus** (`design/lockfile.md`, `tests/test_lock_corpus.py`): the two lock verifiers now have one written
  list of 22 checks and one corpus asserted on both engines. Found **F1 (medium)**: `lockfile.py` raised a TypeError
  traceback for a list or object `entry` (the `in modules` test on an unhashable value). Root cause: the field's type was
  never checked before membership. Fix (integrator): `isinstance(…, str)` guard, the binary's message. F2 (Python json
  laxer than serde: NaN, lone surrogates, depth) and F3 (`lock.rs` quoting of a name containing `'`) are open and held by
  `expectedFailure` rows.
- **Pooled list buffers** (`native_src/src/value.rs`, `execution.rs`; `reports/arena_r1.md`): list containers were about
  58 % of 8.2 M allocations per text-100k run; a bounded per-thread pool (256 buffers × ≤ 1024 elements) reuses them.
  Published last: compute geomean 4.197x → **4.038x [4.012, 4.064]**, kernel 26.12x → 24.16x, durable unchanged within
  intervals; 66/66 byte-identical outputs; the gate still fails against 1.25x. Loads 2.6–6.9 during the run: not quiet.
- **Test loader** (`tests/test_native_transport_integration.py`): the sibling helper import failed under
  `-m unittest language.tests.<module>`; the test directory is now put on `sys.path` by the module itself.

Full suite after the round: 430 tests on Python 3.11.17 (258 s) and 3.15.2 (450 s), 427 passed, 1 skipped (`test_provider_live`), 2 expected failures (`test_lock_corpus` F2, F3), 0 failures on both; the 31 new tests are `test_benchmark_identity` (7) and `test_lock_corpus` (24); logs `reports/round4_phase_a_2026-10-31/suite-py3.11.17.log`, `suite-py3.15.2.log`.

## 2026-10-31: FIX — F3: `lock.rs` spells a quoted module name as the reference does (Claude)

`lock.rs::python_list` always wrote single quotes; Python's `repr` writes double quotes around a name containing `'` and no `"`, so
the set statement (check 21) differed between engines for a hand-written lock naming such a module (`reports/lock_corpus_r1.md` F3).
Root cause: the Rust helper was written for identifier names only. Fix: the one branch `repr` takes. Owner decision 2026-10-31:
"fix at the next native republish"; shipped on `quiet_bench_r1`'s publish. `tests/test_lock_corpus.py` F3 row now passes on both
interpreters.

## 2026-10-31: ITER — Goal reset steps 1 and 2: VAL-E-LIVE PASS, quiet benchmark published (Claude)

Owner goal reset (`ops/decisions/owner-decisions-2026-10-31.md`). Step 1: VAL-E-LIVE PASS on attempt 1 (`language/reports/live_gate_r1.md`,
two real Claude CLI calls, 23/23). Step 2: one protocol run started on a quiet host and published last (`language/reports/quiet_bench_r1.md`,
compute geomean 4.152x [4.134, 4.170] vs 4.038x [4.012, 4.064] on the loaded host, kernel 23.67x, durable 2.271x; VAL-C-BENCH FAIL,
1.25x parked). Environment: the shared Cargo target under `/private/tmp` was damaged by an outside process (VALIDATION.md note).
Both self-run, not independently validated. Step 3 protocol: `language/design/eval-protocol.md` drafted 2026-10-31 and frozen
2026-11-01 at the owner's delegation (DBOS over Temporal; five tasks; one shim injects crash and fault in all arms; measures,
pins, limits, pre-registered expectations); nothing run at the freeze. Implementations frozen the same day (`language/eval/`, fifteen
arms, offline dry runs green for Y and D, P 5/5 clean) with amendment 1: under the protocol's kill-during-call and provider fault, a
Primordial run is stuck at `E_EFFECT_UNCERTAIN` on every restart (`general_runtime.py:331-332, 350-351`), so P is 0/5 offline. Not a
program defect; the runtime's no-retry rule. Owner decision pending before live runs.

## 2026-11-04: FIX — `derive` retries at restart; a receipt-less model call no longer strands the run (Claude)

**Problem:** A Primordial run killed during a model call, or whose provider call failed, returned `E_EFFECT_UNCERTAIN` on every restart
(`general_runtime.py` `_derive`: an existing intent without a receipt raised; every provider failure retained the intent). Found while
building VAL-X-EVAL (protocol amendment 1): the P arm was 0/5 offline while plain Python and DBOS were 5/5. **Root cause:** at-most-once
external calls by design, with no distinction between a model call (whose only side effect is spend) and a foreign call (a real side
effect), and no sanctioned retry path; `reconcile` only records an observed response. The live gate had tested kills after commit and after
response, never a kill during the call. **Fix (owner decision "Add derive retry"):** the intent records `attempts` and `holder` (pid + host
token); a later run re-issues the call once the holder is gone, each attempt counted against `--max-calls`; a live holder's call is never
duplicated (two concurrent runners still stop, as `test_independent_processes_atomically_reserve_calls_and_commit_output` requires: the
first version of the retry without liveness duplicated an in-flight call in that test); foreign calls keep at-most-once. Guard:
`test_eval_harness` runs the T1 Primordial cell through fault and kill; `test_runtime_v1` has the retry and budget tests. Verified: five
affected modules 103 OK, full suites on 3.11 and 3.15 (counts in the commit), offline eval 15/15 complete, VAL-E-LIVE r2 PASS with three
real calls. The compiled binary keeps the old rule until its next republish (VALIDATION.md pinned difference; decision sheet C5).

## 2026-11-04: ITER — Goal reset step 3 run live: VAL-X-EVAL r1 (Claude)

Owner-authorised live run of the frozen protocol (`language/reports/eval_r1.md`, evidence `language/eval/evidence/run-001/`): 45 cells, all
completed, zero duplicated side effects, zero work lost, zero recovery tokens on every arm; 342 real calls in 33 minutes. Primordial: two
restarts per run (fault and kill each end the process), about 22 % fewer tokens (the adapter runs the CLI in an empty temp directory
outside the home, so no instruction files load; a structural attribution, not a controlled rerun), fewest lines. Amendment 3: the T5
check now applies the arms' shared parse rule (one cell re-measured, originals kept) and the shim writes a start row before each real
call (one call in T2 D rep2 was killed by the arm's own timeout and never logged; tokens unknown for that cell). Self-run, not
independently validated. Step 3 done; step 4 (preprint) next.

## 2026-11-04: ITER — Fault-window matrix generated from the effect table, on both engines (Claude)

RSI pass (`language/design/rsi-2026-11-04.md`): the top loss of the stretch was a window nobody had tested (a kill during a model call).
Class fix: `tests/test_fault_windows.py` generates every operation × phase row from `general_runtime.SIGNATURES` and the runtime's fault
hooks and asserts interrupt, restart, replay; `tests/test_fault_windows_native.py` runs the same rows on the compiled binary through
`--fault-config` with the eval shim as provider (v2 registry for foreign calls). Reference 37/37; binary 33/37 with the four pre-retry
rows documented as `DIVERGENCE` (decision sheet C5). Findings encoded as rows: a child model call's receipt loss or provider fault is a
terminal `Err` with no retry (open, B2); `await_derive`/`cancel_child` have no post-commit hook (benign). Harness defects on the way:
mailbox sequence starts at 0; await/cancel rows must target their own event; `cancel_child` consumes the handle; dry runs must be
cached per operation or a replay reports zero calls. The eval runner now writes per-cell `timings.json`.

## 2026-11-04: FIX — C5: the compiled engine retries a receipt-less model call at restart; quadratic budget check caught and removed (Claude)

**Problem:** After the reference gained retry at restart (5ec98d5) the binary still refused (`durable.rs` `reserve`), so the engines
disagreed on four fault-window rows. **Fix:** `reserve` ported the rule: a retry journals a marker row `<address>/retry/<n>` with the
new holder, holder liveness via `kill(pid, 0)` plus a process-local live-host table, foreign calls unchanged, stored intents parsed with
the unbounded parser. **Found on the way:** (1) the first port summed an `attempts` field by parsing every intent on every reserve;
intents embed the run identity with its inputs (486 KB each in `durable-n1000`), so the quiet republish timed that case out at 60 s;
the reference had the same cost. Root cause: a budget computed by parsing rows instead of counting them; the benchmark checklist was
not applied to a journal-path change. Both engines now count rows and journal one small marker per retry. (2) serde's default
recursion limit rejected a deep-input intent (`test_deep_structured_identity_reconciles_and_inspects`); `parse_strict` is the parser
for stored rows. **Verified:** matrix 37/37 on both engines, native suites 47 OK, affected modules 111 OK, full suites on 3.11 and
3.15: 440 tests OK each (1 skip, 1 expected failure; the commit message of be73724 says 437, which is wrong), republish r2 30/30
valid from a quiet host (`reports/quiet_bench_r2.md`). Self-run.

## 2026-11-04: ITER — B1: typed model results on the reference engine (Claude)

Second evening window (owner: "proceed another 2 hours you take over again"). Three typed model calls validated at the boundary with
journaled invalid answers and a bounded re-issue (SPEC-v1, README, `tests/test_typed_derive.py`, matrix rows); eval arm T rewrites
T1/T3/T5 without parse functions and completes 5/5 offline (protocol amendment 4). Defects on the way: a helper shadowed the runtime's
`outcome` builder (the matrix caught every Outcome operation breaking at once); no admission rule existed for a `List<Text>` host
argument; the output budget missed typed answers until the receipt named the artifact. Compiled engine rejects the calls at compile
(`E_IR_CALL`) until ported. Not run live. Suites: 447 OK on 3.11 and 3.15 (1 skip, 1 expected failure each).

## 2026-11-04: ITER — typed model calls ported to the compiled engine; republish r3 (Claude)

Same evening as B1 on the reference: `durable.rs` gained the three typed calls with the reference's contract (shape tail, validation,
invalid-answer markers, re-issue bound 2, `E_MODEL_SHAPE`, typed answers in the output budget), `verify.rs` the signatures; the eval
shim gained scripted stub answers and a first-line stub kind for the tests. Defect on the way: a replay in the native test regenerated
the shim, which changes the provider identity (executable bytes) and so the run identity; the test reuses the run's shim. Matrix 49/49
on both engines. Republish r3: not tonight. With nothing else running, the Claude desktop app alone holds the one-minute
load at 1.8–3.1 (renderer 220 %, WindowServer 45 %), so the quiet condition cannot be met while the session is open; the owner
ruled out waiting and rejected a loaded-host publish (the attempt that rejected command had started was killed at `durable-n100`,
kept as `reports/quiet_bench_r3/attempt-1-aborted/`, nothing published). Class fix for the day's top loss (about two hours of
quiet-host waits across r1, r2 and r3): a committed, tree-pinned `benchmarks/PENDING_REPUBLISH.json` plus a PENDING REPUBLISH
section in `report.md`, accepted by the identity guard for exactly that tree and deleted by the next publish; native edits can
now land declared-stale instead of waiting, and staleness is never silent. Suites: counts in the commit.

## 2026-11-04: ITER — B2 step 1: a provider failure before any response is re-issued in-process on both engines (Claude)

Closes the measured loss of `eval_r1` §4.3 (two restarts per run for Primordial) and the child-terminal finding of the fault-window
matrix: `_derive` / `durable.rs derive` re-issue a model call whose provider failed before any response up to twice in the same process,
journaling `provider-fault` marker rows (same rows as retries and invalid answers) and charging the budget; after the bound or after
any response the uncertain rule stands. Matrix `provider_fault` rows now complete in the first run on both engines; eval harness
asserts P restarts 1. Protocol amendment 6 records that the runtime under the frozen P arm changed. Pending republish re-declared.
Suites: counts in the commit.

## 2026-11-04: ITER — T6 fan-out task in the eval (offline); work lost counted by process (Claude)

Six concurrent model calls then a merge, in all three arms; kill at the start of the fourth call with five in flight. Offline: all
arms complete, zero duplicates, four in-flight calls lost in every arm (about 400 recovery tokens), the same for Primordial, plain
Python and DBOS: in-flight loss is a cost of fan-out width, not of the runtime. Found and fixed in the measure: "work lost" used log
order, but a shim in flight when its parent dies logs after the kill row; it now counts by the calling process (amendment 7).

## 2026-11-04: FIX — marker row written before the budget check refused the one re-issue a budget of two allows (Claude)

**Problem:** VAL-E-LIVE r3 attempt 1: with `--max-calls 2` and one injected provider exit, the in-process re-issue was refused with
`E_BUDGET` inside the retry and the run ended `E_EFFECT_UNCERTAIN`. **Root cause:** `_journal_marker` (reference) and `journal_marker`
(binary) inserted the marker row, then checked `count(*) >= max_calls`; the marker is the reservation for the re-issue, so the check
counted it against itself. **Why missed:** the unit tests used a budget of two against three failures, where either order ends in
`E_BUDGET`. **Fix:** check before writing the marker, on both engines; declaration re-pinned. **Verified:** 53 tests in the affected
modules, then VAL-E-LIVE r3 attempt 2 PASS 32/32 (`reports/live_gate_r3.md`). Guard added the same night: a unit case with budget two and one fault on both engines.

## 2026-11-04: ITER — re-issue bounds as host budgets (B2 step 2); matrix snapshot as the conformance corpus (Claude)

Both CLIs take `--max-provider-faults` and `--max-invalid-answers` (defaults 2) and both engines read them from the budget; bound-zero
tests on both. `design/fault-windows.json` pins the matrix's rows; a semantics change must change the snapshot in the same commit.
Suites: counts in the commit.

## 2026-11-04: ITER — typed model calls pass a JSON schema to the provider (Claude)

B1's provider-side half on both engines: per-call `--json-schema` for `derive_i64`/`derive_bool`/`derive_choice` (never part of the
pinned identity), structured JSON answers accepted by the same boundary validation, plain text still accepted. One exploratory live
call established the CLI's response shape. Suites: 460 OK on 3.11 and 3.15.

## 2026-11-04: ITER — VAL-E-LIVE r4 PASS: typed call with the real CLI's structured output (Claude)

`typed.prm` (`derive_i64`) through the live harness: schema handed to the adapter, `{"answer":7}` from the CLI, `Ok(7)` as a typed
value, receipt with the raw-answer artifact, replay without a call. 37/37 on attempt 1, six real calls (`reports/live_gate_r4.md`).

## 2026-11-04: ITER — suite waiting measured and halved: per-module timing, `tests/run_parallel.py`, native matrix compile cache (Claude)

RSI pass 3: 17 serial suite runs cost 90 min of the night. Instrument: per-module wall times. Fixes: a parallel module runner (287 s →
142–150 s, n = 3 across both interpreters; limiter is the Cargo build lock under the two build-heavy modules) and a persistent compile
cache for the native fault-window matrix (32 s → 15 s). The serial discover stays the canonical gate.

## 2026-11-05: FIX — eight findings from an independent read of the night's runtime changes, fixed on both engines (Claude)

**Problem:** a fresh-context reviewer confirmed, by running one program through one shim on both engines, that the reference consumed an
invalid-answer slot on every provider fault (a `for` loop advancing on `continue`) while the binary did not, and that trimming differed
(`str.strip` strips C0 controls the Rust `trim` keeps); it also found the budget judged before the holder on the reference, a bytes-vs-
characters bound on the kept answer, different `NaN` reasons, no reconcile guard for marker addresses on the binary, the last invalid-answer
marker uncharged on both, and a pid overflow traceback. **Root cause:** the Python loop was rewritten as a `for` when the typed re-issue
was added and the fault path reused its `continue`; the other items are engine-local defaults never pinned by a shared rule. **Why
missed:** no test mixed a fault with an invalid answer, and the matrices compared events, not marker rows. **Fix:** see VALIDATION.md,
same date; tests for each on both engines; SPEC-v1 pins the whitespace set, the strict JSON and the charged markers. Suites: counts in the
commit.

## 2026-11-05: FIX — second review pass: four more divergences and a budget-edge flaw, fixed on both engines (Claude)

Reference journaled the provider-fault marker inside its uncertainty wrapper (budget refusal became `E_EFFECT_UNCERTAIN`; binary said
`E_BUDGET`); `derive_choice` option trimming differed; binary's reconcile marker guard was ordered before the receipt checks; pids above
2^31−1 diverged; and charging the final rejected answer (the first pass's fix) could strand a run at the budget edge. Fixed: marker
journaled outside the wrapper, shared whitespace set for options, guard order aligned, inexpressible pids alive on both, final rejected
answer recorded by the receipt instead of a marker. Tests on both engines; SPEC pinned. Suites: counts in the commit.

## 2026-11-05: FIX — third review pass: no divergence in 399 cases; dead loop guards and a receipt-wrapping difference (Claude)

Root cause: after the second pass the typed-call loops on both engines exit only by `break` or a raised diagnostic, so the `while`
bounds were dead and the binary kept an unreachable `attempt += 1;` (cargo warning). Separately, the reference wrapped every
non-object provider receipt as `{"observation": …}` while the binary wrapped only typed ops. Fixed: explicit loops with the bound
where `attempt` moves (binary loop yields the committed response, zero warnings); wrapping aligned on the binary with a test. Child
`E_BUDGET` terminality documented. Suites: counts in the commit.

## 2026-11-05: ITER — typed-call conformance corpus (Claude)

Three review passes found nine engine divergences by one method, scripted sequences through one shim compared row by row, that
460+ author-written tests did not; the method is now `tests/test_typed_conformance.py` (399 generated cases, one oracle, both
engines). Verified to fail on pass two's reintroduced budget-edge flaw and pass on the fixed code. Shim: `fault_calls`.

## 2026-11-05: ITER — conformance corpus extended to derive_bool and derive_choice (Claude)

1,035 cases (was 399), 2,070 engine runs equal to the oracle in 127 s. The sample the suite runs is 130 cases.

## 2026-11-05: ITER — detached model calls (reference engine, `--detached-calls`) (Claude)

Loss: T6 lost 4 of 6 calls to the kill in every arm (the answers returned to a dead parent). Limiter: the committing process is the
killed one. Class fix: the call runs in a worker that outlives the program and writes its own response row (`<store>.calls/results.sqlite`,
claimed by primary key so at most one worker issues a call); the runtime commits from the row; the restart commits a finished
row with no call and no marker. Offline T6: lost 4 → 0, recovery tokens 395 → 0. Arm W added (amendment 8); binary not ported
(refuses the option). Mistakes on the way: the worker inherited a relative `PYTHONPATH` (fixed: absolute package parent in its
environment); a killed worker is a zombie that a signal probe reads as alive (fixed: the parent reaps its own worker, probes only
orphans); a new table broke the store's declared format (migration and store-info refuse it), so the rows moved to a side database.

## 2026-11-05: ITER — detached calls on the compiled engine (Claude)

Same design, same database, same rows: the worker is the binary in worker mode. Four native twin tests, all green, including the
kill-mid-call restart with no call. One compile fix on the way: the shared runtime derives Clone, so the lazily opened results
connection is held behind an `Arc<Mutex<_>>`.

## 2026-11-05: ITER — conformance corpus gains a detached-calls dimension (Claude)

`test_both_engines_match_the_oracle_with_detached_calls`: 65-case sample in the suite; the full 1,035 cases were run once on each
engine, all equal to the oracle (96 s reference, 79 s binary).

## 2026-11-05: FIX — review pass 4 of detached calls: five findings fixed on both engines (Claude)

Root causes: the binary's worker budget deadline equalled the provider timeout (E_DEADLINE row); the restart check treated any
row as settling the call, so fault rows and dead claims were permanent and concurrent restarts were not fenced by a marker; the
wait loop deferred to the run deadline; zombies and per-call files. Fixed with four tests on both engines. Left as recorded
behaviour: `--timeout` is also the run deadline; a corrupt results database needs deleting.

## 2026-11-05: ITER — the after_response window pinned in detached mode on both engines (Claude)

Crash between response and commit: detached, the restart commits the worker's row with no marker and no call, on both engines.
One harness lesson: a crash simulated in-process on the reference leaves the test process as the live holder, so the restart
must run in the same process (the matrix's way), not in a subprocess.

## 2026-11-05: ITER — after_intent window pinned in detached mode; RSI pass 6 budget table (Claude)

Both external windows of the matrix now have detached-mode rows on both engines. Pass 6 measured the night from the commit log:
the full suite's wall time (nine runs, about 35 minutes) is the largest cost; the limiter is the Cargo build lock under the two
compile modules.

## 2026-11-05: FIX — review pass 5: per-call files leaked on every restart path; a false comment (Claude)

Root cause: file removal was gated on the runtime owning the worker. Fixed on both engines (removal keyed on the row, not the
spawner); comments and the test corrected to the run-deadline rule. Two lows recorded.

## 2026-11-05: ITER — the conformance corpus is a publish gate (Claude)

`run.py --publish` refuses unless the corpus passes on both engines (preprint §8's policy step, now a check). Exercised in
isolation: 27 s, OK.

## 2026-11-05: FIX — detached calls broke under a relative --store; live attempt failed on an expired CLI session (Claude)

Root cause: the worker's config and results paths were derived from the store path as given; with the eval's repo-relative
`--store` and the worker's cwd in the calls directory, the worker could not read its config (exit 4, silent). Why missed: the
tests and the offline eval used absolute paths (the offline evidence lay outside the repository). Fixed on both engines; a
relative-store test on each. Separately, the live attempt's real calls all failed on an expired OAuth session and the second run
was refused at preflight: the owner must log the CLI in before a rerun. Evidence kept as a failed attempt (run-002, run-003).

## 2026-11-05: ITER — quiet republish r3 published (Claude)

30/30 valid, compute 4.137x, kernel 23.50x, durable 2.225x; the pending-republish declaration is cleared; the publish gate ran
the conformance corpus on both engines first. One ledger row was wrong for a minute (it said the waiter was alive at 15 min
when it had already found its window and run); corrected by a second row.
