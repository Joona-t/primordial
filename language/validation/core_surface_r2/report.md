# Core surface revalidation 2 — 2026-10-26

**Overall PASS: all eight assigned targets pass on the stable post-core/runtime-repair snapshot.** This is bounded reference-core acceptance, not native execution, formal soundness, live-provider, race/budget admission, or full-roadmap completion.

The actual `core_surface_r2` request, current validation guide, language instructions, all eight current assertions/prerequisites, current SPEC-v1, updated public docs, feature records and core/runtime repair receipts were read. `contracts.json` confirms all eight ops assertions match authoritative mission copies byte-for-byte. No product, test, contract or runtime orchestration file was changed. Prior validator evidence remains intact.

## Executed evidence

All **481 observations pass** on the current snapshot:

- `probe.py` / `results.json`: 429 original independent core observations rerun through the actual public CLI, including variable inputs, arithmetic and typing failures, exhaustive matches, all 324 state joins and 18 availability values, source closure hashes and durable module identity.
- `supplement.py` / `supplement-results.json`: 20 additional observations rerun, including actual checkpoint pause, rejected changed-module resume, exact restoration/replay, errors before store creation, runtime nominal input validation and path-independent source identity.
- `repair_probes.py` / `repair-results.json`: 32 targeted public-CLI observations with intended rejection expectations for F1–F3, valid neighboring programs, the docs-based repair exercise and the documented collection walkthrough.
- `snapshot.json`: SHA256 of core implementation, general runtime, specification and relevant documentation before execution. `snapshot-after.json` confirms they remained unchanged throughout this audit.

These are independent validator probes, not a reuse of worker selftests as acceptance evidence. The reported 92-test implementation suite is supporting context only and is not included in the 481 count.

Reproduction, from repository root:

```
python3 language/validation/core_surface_r2/probe.py
python3 language/validation/core_surface_r2/supplement.py
python3 language/validation/core_surface_r2/repair_probes.py
```

The first-round harness's three protocol-expectation mismatches remain preserved in `core_surface/`. Only the new r2 copy uses the already-established durable `result` field and `E_RUN_MISMATCH` diagnostic; there is no rewritten historical result or changed semantic oracle. All programs, commands, stdout/stderr, exit codes and expected results are in the new evidence directory.

## Exact repair findings

| Finding | Current independent result |
|---|---|
| F1, truncated record lookahead | Exact prior source `module main; task main()->I64 effects[]{return Foo {` now exits 1 with JSON E_PARSE and no traceback. Six nearby truncated record/list/match/generic-call expressions also reject E_PARSE. Parser.peek bounds lookahead at the EOF sentinel. |
| F2, builtin constructor shadowing | Exact prior local `fn Ok` program now rejects E_DUPLICATE. Err/Known/I64/text_len declarations and representative parameter/generic/local/constructor/pattern shadowing also reject. Record field `Ok` remains valid and returns runtime input 17; ordinary local shadowing still returns 9. The current specification explicitly states these reserved namespaces. |
| F3, list/union pattern aliases | Exact `nil()/cons(...)` patterns on a list and bracket patterns on union Pretend now both reject E_MATCH. Ordinary union constructors named nil/cons still work with constructor patterns and return 11. Canonical list patterns execute empty/singleton/longer lists correctly; Bool patterns execute both branches. Frozen Pattern.kind survives parser/checker/evaluator and is reflected in the integration API. |
| F4, simplicity documentation | `design/core-feature-records.md` now has ten separate rows, each giving a concrete blocked program/example, library insufficiency, a particular negative case, and effect/evidence interaction. README describes current general/reference capabilities and links the current spec/records; REMEMBRANCE clearly labels superseded seed limitations as historical. No prior stale statement is being presented as the current capability guide. |

## Per-target verdicts

| Target | Verdict | Current evidence |
|---|---|---|
| VAL-B-SEMANTICS | PASS | Versioned primordial-general-1 rules map to current parser/checker/evaluator; F1/F2 structured-diagnostic/reserved-name violations are repaired. Rerun short circuit, selected branches, operand/argument order, signed limits/negative division and remainder, lexical scope, Unicode scalar behavior, and both Outcome paths all match independent expectations. Unchecked success consumption rejects. Original local creation-time/spec-first evidence remains recorded in core_surface; no immutable historical publication claim is inferred. |
| VAL-B-FUNCTIONS | PASS | Runtime numeric/list inputs, typed calls and lexical immutable scopes remain correct. Checked add/subtract/multiply/divide/remainder/negation boundaries reject E_OVERFLOW or E_DIV_ZERO as specified. Wrong arity/type/unbound/duplicate names reject statically. Fuel and recursion bounds report E_BUDGET/E_RECURSION. New reserve checks preserve ordinary user-variable shadowing. |
| VAL-B-DATA | PASS | Nested generic nominal record/union values execute. Missing/extra/duplicate fields, wrong payload types/arity, absent projection and wrong nominal arguments reject. Runtime record schemas reject extra fields, wrong nominal identity and nested Bool-as-I64; malformed union payload rejects. Reserved builtin field labels remain legal within their record namespace, avoiding overbroad repair. |
| VAL-B-MATCH | PASS | DATA prerequisite passes. Empty/nonempty and nested generic list/union matches, both Outcome branches, missing/duplicate/wildcard/incompatible arms and unchecked Outcome use are rerun. All four invalid match/Outcome programs with preceding declared+granted remember reject before a store is created. F3's exact cross-kind forms reject while valid list/union/Bool patterns work. |
| VAL-B-GENERICS | PASS | FUNCTIONS prerequisite passes. Multiple I64/Text instantiations, nested lists/nominal types and annotated empty lists work; wrong type arguments, mixed lists, unconstrained empty lists, attempted casts and both index bounds reject. Updated reserved type-parameter rule also rejects the targeted shadowing case. |
| VAL-B-MODULES | PASS | Rooted imports, exact closure hashes, relocation identity, missing/mismatched/cyclic/escaping/symlink imports and changed-source durable replay rerun correctly. The independent hash oracle remains `19b4d42cf600d9e5e9866eaae08248d1dcc9db874c92afc8452027c9353ce89b`, changing to `144f94408fcce85828335a35113559dd6cfc6b5e45d5822fa4504963e1a1ba27` after imported source editing. Actual checkpoint pause rejects changed import with E_RUN_MISMATCH, resumes only after exact restoration, and replays the original result. This verifies reference closure/replay identity; native artifact/build preservation remains owned by the separate native targets. |
| VAL-B-ABSENCE | PASS | DATA prerequisite passes. All 18 knowledge/storage/access combinations and all 324 pairwise joins rerun from ordinary source through the CLI and match independent table expectations. Exactly Known/Resident/Allowed is available. Unknown/Withheld to Text conversion rejects; present empty text remains valid data. Native preservation is explicitly separate VAL-C-PARITY. |
| VAL-X-SIMPLICITY | PASS | Ten disclosed families still map to parser/checker constructs. Per-family records now provide all four required rationale fields. Updated docs match the current general source/CLI. F2/F3 reserve/pattern fixes eliminate the observed ambiguity without introducing convenience aliases/casts/macros. Both the docs-based repair trial and documented variable-input walkthrough pass. No numerical equality with Go or adoption/productivity claim is made. |

Prerequisites were not assumed: DATA and FUNCTIONS passed current CLI reexecution before the dependent targets were accepted. No assigned target is omitted; no separate native/proof/live gate is silently marked passed.

## Inventory and documentation audit

The ten published families map to: scalar literal/unary/binary expressions; block let bindings; fn/task declarations and call signatures; nominal record construction/projection; union constructors/Outcome; homogeneous list literals/indexing; explicit type parameters/substitution; match/if and typed patterns; module/import/qualified names; task effect sets and call-subset checks. State axes remain ordinary builtin unions plus a record and pure helpers, not extra syntax. Each corresponding row in core-feature-records supplies its blocked example, library insufficiency, negative diagnostic and effect/evidence interaction. The Pattern integration record matches the repaired AST consumer code.

The guide's example `collections.prm` returns 6 for [1,2,3], 13 for [-4,10,7], and rejects [true] with E_INPUT_TYPE. This exercises real runtime inputs, not constants substituted into source.

Docs-only repair exercise: a validator-authored Outcome match lacks Err. The CLI returns E_EXHAUSTIVE, naming the missing case. Following SPEC-v1's repair table, adding `Err(reason)=>0` yields runtime input 27 through the Ok branch. One repair iteration; no product edits or escape hatch. This is a focused agent exercise after reading assigned docs, not a fresh human installation trial.

The at-most-one admission and revoked-child runtime repairs are assigned to the runtime validation lane. This core audit reruns their relevant integration surface (durable checkpoint/module replay) and does not claim independent concurrency/provider validation.
