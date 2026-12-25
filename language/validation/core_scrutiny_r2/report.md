# Independent core scrutiny, round 2 — 2026-10-26

**PASS for all eight assigned reference-core targets.** This bounded revalidation closes the original F1–F4 findings on the inspected post-repair snapshot. It does not erase round-1 failures or establish completion of native, proof, live-provider, performance, application or release gates.

The actual mission request and all assertion/Needs files were reread. Mission and ops copies match byte-for-byte (`contracts.json`). The original implementation/repair receipts were treated as claims. No product, implementation tests, contracts or runtime cursor were edited. All 83 files in the original scrutiny evidence directory remained byte-identical; all 12 inspected product/specification files retained their before/after SHA256 (`verification.json`).

## Exact finding closure

| Original finding | Independent current result |
|---|---|
| F1: truncated record causes IndexError | The exact original source now returns exit 1 and JSON E_PARSE without stderr/traceback. Six neighboring bounded EOF cases also return E_PARSE. Inspection confirms parser lookahead uses an EOF sentinel. |
| F2: function Ok shadows builtin constructor | Exact original source returns exit 1 / E_DUPLICATE. Additional union-constructor, generic-parameter, function-parameter, local, pattern-binder and runtime-intrinsic-name cases reject E_DUPLICATE. Nominal field labels named Ok/Known remain valid; field test returns 8. One reserved-name set now covers these checker entry points. |
| F3: list/union patterns become aliases | Both exact original cross-kind examples reject E_MATCH. Parser retains frozen Pattern.kind; checker checks it against scrutinee before coverage; evaluator consumes the updated representation. Valid nominal nil/cons union matching returns 13; ordinary Bool/list matches remain valid. |
| F4: stale guide and missing feature records | README now identifies current reference capabilities and separate open native/proof/live/release work; REMEMBRANCE marks the seed account historical and includes the current continuation. Ten individual feature records supply a concrete blocked program/example, library insufficiency, negative case and effect/evidence interaction. Current public example and diagnostic repair instructions execute. |

Exact current outputs and sources are in `repair-results.json` and the copied/repaired-expectation original corpus `results.json`. Original F1/F2/F3 source text was read directly from preserved round-1 files; the files were not modified.

## Per-target verdicts

| Target | Verdict | Current independent coverage |
|---|---|---|
| VAL-B-SEMANTICS | PASS | SPEC-v1 and `primordial-general-1` map to parser, checker, evaluator and semantic identity. Fresh CLI goldens confirm evaluation order, lexical scope, selected branches, I64 boundaries, negative quotient/remainder, short circuit, budget/recursion diagnostics and explicit Outcome branches. F1/F2 fixed. Prior independent filesystem chronology supports specification-before-implementation as described below. |
| VAL-B-FUNCTIONS | PASS | Reexecuted all original variable-input/arity/type/unbound-name cases; signed extrema and checked add/subtract/multiply/divide/remainder/negation; divide by zero; -17/5=-3, -17%5=-2, 17/-5=-3, 17%-5=2; lexical scope; left-first operand/argument/record failure; short circuit; E_BUDGET and E_RECURSION. |
| VAL-B-DATA | PASS | Nested generic record/list values and tagged unions; missing/extra/duplicate/wrong fields; absent projection and nominal mismatch; wrong constructor payload. Exact runtime schema and nested opaque-input rejections still hold after reserve-set changes. Field-label namespace is preserved. |
| VAL-B-MATCH | PASS | DATA prerequisite passes. Nested generic/list cases, both Outcome paths, missing/duplicate/unknown/incompatible arms and implicit success consumption rerun. F3 exact cases now reject. Invalid match after a declared/granted remember rejects before store creation. New Pattern representation executes through actual durable CLI success/failure branches and replay. |
| VAL-B-GENERICS | PASS | FUNCTIONS prerequisite passes. I64/Text instantiations; nested record/list substitution through generic functions; annotated and contextual empty lists; mixed/unannotated empty rejection; type argument arity and lower/upper index bounds. |
| VAL-B-MODULES | PASS | Fresh temporary multi-module execution, independently computed exact closure SHA256, missing/cyclic/mismatched/symlink-escaping import rejection, inaccessible transitive import rejection. Actual durable first run/replay succeeds; imported comment edit rejects E_RUN_MISMATCH. Native build remains separately allocated. |
| VAL-B-ABSENCE | PASS | DATA prerequisite passes. All 18 states and all 324 pairwise joins rerun through ordinary source/public CLI against independent product-order expectations; exactly Known/Resident/Allowed is available. Unknown/Withheld cannot coerce to Text. Contract explicitly allocates native preservation to VAL-C-PARITY. |
| VAL-X-SIMPLICITY | PASS | Ten concept families retained, with no Go-equivalence claim. Current feature records satisfy the required per-addition fields; guide/parser audit below and two bounded agent repair exercises succeed. F2/F3 undocumented alternate meanings reject. No casts/macros/alias syntax added by repair. |

## Inventory-to-parser and repair evidence

The ten disclosed families map to existing implementation rules: scalar literals/operators (`expr`), immutable `let`/return blocks (`block`), typed `fn`/`task` (`declaration` plus call checking), record construction/projection, union constructor calls, list literals/indexing, type parameters/explicit type arguments, `if` and kind-preserving `match`, logical module/import declarations plus rooted loader, and task effect lists plus static subset checking. State axes remain ordinary builtin records/unions; helper operations add no grammar family. The three Pattern kinds distinguish already documented syntax rather than introduce a new concept family.

Fresh repair trial 1: omit Err, receive E_EXHAUSTIVE / Missing cases: Err, add explicit Err arm, obtain 23. Trial 2: follow README collection example [1,2,3], obtain 6; replace member with true, receive E_INPUT_TYPE; restore I64, obtain 6. These are bounded agent exercises after documentation review, not human adoption or fresh-user productivity studies.

## Chronology, execution and evidence limits

`historical-chronology.json` preserves the prior independent `core_surface/snapshot.json` receipt, including its SHA256. It recorded SPEC-v1 birthtime 1793005372.5210767 and earliest general implementation file birthtime 1793005498.0608485, with the design document preceding both. This supports the stated local specification-first sequence. It is filesystem sequencing evidence, not immutable publication/content-history proof. The current versioned rules and their executable mapping were independently reread and tested in this round.

- `probe.py` / `results.json`: **417 observations**, all matched. Copied original harness changes only three expectations, from defect acceptance to E_DUPLICATE/E_MATCH; original evidence is immutable. Includes 416 CLI invocations and one independent closure-hash calculation.
- `supplement.py` / `supplement.json`: **7 CLI cases**, verified expected exit/code/value and no store creation for pre-effect rejection cases.
- `repair_probes.py` / `repair-results.json`: **26 CLI cases**, all matched, covering exact failures, bounded neighbors, valid namespace preservation, current guide, and actual durable match/replay integration.
- Total: **450 observations (449 CLI invocations plus one hash calculation)**, no mismatch or skipped observation.
- `selftests.log`: full existing suite ran **92 tests in 6.515s, OK**, no skips reported. This includes implementation-owned runtime repair regressions and original native IR-verifier tests; it is supporting evidence, not substitute independent proof or native execution.
- `snapshot-before.json`, `snapshot-after.json`, `old-evidence-hashes.json`, `verification.json`: stable inspected snapshot and unchanged original evidence.

No additional unrelated audit campaign was conducted. Runtime concurrency/call-budget acceptance remains with the assigned runtime validators; this core audit independently rechecks only affected general-runtime integration. Finite reference probes do not establish formal soundness, complete parser correctness, native parity, remote at-most-once behavior or release readiness.
