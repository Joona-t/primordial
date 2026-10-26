# Independent real-surface core validation

Date: 2026-10-26. Assignment: core_surface, mission-001. Overall: FAIL (seven core behavior targets pass; VAL-X-SIMPLICITY fails its required feature-record/documentation evidence).

This audit used the actual `python3 -m primordial check/run` public CLI with separately authored fixture programs, runtime JSON inputs and SQLite stores. It did not modify product code, product tests, contracts or runtime orchestration state. Evidence is confined to this directory and a temporary external symlink target. No worker test pass was used as a substitute for these observations. No native, proof, live-provider or human-adoption claim is made; those are separate targets.

All eight `ops/contracts/` files were compared byte-for-byte with the authoritative mission contract copies and matched. Assigned prerequisites were evaluated here: DATA passes before MATCH/ABSENCE; FUNCTIONS passes before GENERICS. No prerequisite was skipped.

## Evidence and reproducibility

- `probe.py`: 429 independently specified observations, using the semantic rules as the oracle. `results.json` preserves every command, stdout, stderr, exit code, input and expected result.
- `supplement.py`: 20 additional observations, all passing, including paused durable resume, checking errors before effects, runtime nominal schemas and location-independent closure identity. `supplement-results.json` preserves the results.
- `fixtures/`: generated language programs. Scripts also retain exact initial module text, including the edits used to test changed-import rejection.
- `snapshot.json`: SHA256 and filesystem timestamps of the examined spec, implementation, design and receipt. Filesystem birth times support the receipt's stated spec-first sequence (SPEC-v1 existed before the general implementation files); this is local sequencing evidence, not an immutable historical publication proof.
- `durable.sqlite` and `paused.sqlite`: observed stores, retained only as audit evidence.

First pass: 426/429 harness predicates passed. Three were validator protocol assumptions, preserved rather than erased: durable success uses `result`, while nondurable success uses `value`; changed identity returns `E_RUN_MISMATCH`, not the validator's guessed `E_RUN_CONFLICT`. The actual initial outputs were successful 42, successful replay 42, and rejected changed import. Supplemental fresh cases use the documented format/name and pass. Thus there is no remaining observed behavior failure among the seven B targets. This distinction is not a deletion or reclassification of a product error.

Run from repository root:

```
python3 language/validation/core_surface/probe.py
python3 language/validation/core_surface/supplement.py
```

The first command deliberately preserves its original three protocol-expectation mismatches for audit transparency. Interpret them using the supplemental evidence above.

## Target verdicts

| Target | Verdict | Independent evidence and scope |
|---|---|---|
| VAL-B-SEMANTICS | PASS | Versioned `primordial-general-1` rules cover types, left-to-right evaluation, lexical scope, error semantics, recursion/fuel and explicit Outcome elimination. CLI goldens cover selected branches, boolean short circuit, leftmost arithmetic/argument failure, checked boundaries, Unicode scalar count/order and both Outcome branches. Source map: parser.py grammar, checker.py `Checker.expr`, evaluator.py `Evaluator.expr`/`invoke`, model.py semantic identity. No unchecked Outcome consumption accepted. Local spec-first evidence described above. |
| VAL-B-FUNCTIONS | PASS | Varied numeric inputs include -19/6=-3, -19%6=-1, 19/-6=-3, 19%-6=1, both-negative cases, zero and signed limits. Max+1, min-1, multiplication, min/-1, min%-1 and negated min reject E_OVERFLOW; zero divisors reject E_DIV_ZERO. Lexical fixture returns 21; wrong arity/type/unbound/duplicate bindings reject during `check`. Recursive execution returns E_BUDGET at fuel 30 and E_RECURSION at the stack/depth bound. |
| VAL-B-DATA | PASS | Nested Shipment/Parcel/List projection returns runtime input 13. Missing/extra/duplicate fields reject E_FIELDS, bad field/payload types E_TYPE, absent projection E_FIELD, constructor arity E_ARITY, wrong nominal function argument E_TYPE. Runtime generic-record input accepts the exact nominal value and rejects extra fields, wrong nominal identity and nested Bool-as-I64. Runtime union payload validation also rejects Bool-as-I64. |
| VAL-B-MATCH | PASS | DATA prerequisite passed. Nested generic union/list cases run with empty, singleton and longer inputs and return 0/6/7. Missing arms reject E_EXHAUSTIVE; duplicate list/union arms E_MATCH; wildcard syntax E_PARSE; incompatible arm results E_TYPE. Runtime Outcome Ok(42) returns 42 and Err("denied") returns -6. `Ok<I64>(1)+2` rejects E_TYPE. Four invalid match/Outcome programs placing `remember` before their bad return reject before any SQLite store is created, with authority granted. |
| VAL-B-GENERICS | PASS | FUNCTIONS prerequisite passed. Explicit I64/Text function instantiations return 15; nested List<List<I64>> returns 8; annotated empty list returns length 0. Nested generic nominal records/unions also pass DATA/MATCH fixtures. Mixed lists reject E_TYPE, untyped empty list E_INFER, incorrect type-argument count E_TYPE_ARITY, attempted generic conversion E_TYPE, negative and high indices E_BOUNDS. |
| VAL-B-MODULES | PASS | Logical imported function produces 42 from runtime input 6. Missing, mismatched and symlink-escaping imports reject E_IMPORT; cycle rejects E_IMPORT_CYCLE; traversal syntax rejects E_PARSE. Independently calculated exact source closure SHA256 is `19b4d42cf600d9e5e9866eaae08248d1dcc9db874c92afc8452027c9353ce89b`; changed bytes produce `144f94408fcce85828335a35113559dd6cfc6b5e45d5822fa4504963e1a1ba27`. Relocated identical files retain identity. Completed replay succeeds unchanged; changed import rejects E_RUN_MISMATCH. More decisively, a real remember/checkpoint program pauses, rejects an edited imported module, then resumes to "v1 evidence" after exact restoration and replays identically. |
| VAL-B-ABSENCE | PASS | DATA prerequisite passed. All 18 explicit State values and all 324 pairwise combinations traverse ordinary source `state_join(a,b)` through the CLI. Expected values are independently computed from the three published ordered composition tables. Exactly Known/Resident/Allowed is available; all other 17 combinations are unavailable. Source construction of Known/Resident/Withheld is unavailable without conflating its other axes. Unknown/Withheld to Text coercions reject E_TYPE, while present empty Text remains ordinary data of length zero. |
| VAL-X-SIMPLICITY | FAIL | Ten disclosed concept families match the parser; focused docs-based repair succeeds. However, required per-addition feature records are missing: `language/design/core.md:21-26` is an aggregate list and assertion that rules are needed. It does not identify a concrete blocked program, why a library cannot supply that addition, its particular negative case, and effect/evidence interaction for each addition. The public README at lines 13-15 still says general functions/modules/exhaustive matching are unimplemented, contradicting the current implemented teaching surface. This is a gap against this target's own inventory/guide/feature-record requirements, not a failure of unrelated semantics or the downstream F-DOCS target. |

## Inventory-to-parser audit

The disclosed count is **10 families**, not a measured comparison with Go:

| Family | Implemented grammar or semantic path |
|---|---|
| Scalars and operators | Parser.expr literal/unary/binary; precedence table; exact scalar checks |
| Immutable lexical bindings | Parser.block let/final-return; checker/evaluator copied block environments |
| Typed functions/tasks | Parser.declaration fn/task, explicit parameter/result signatures |
| Nominal records | record declarations/construction, exact field set, projection |
| Tagged unions/Outcome | union declarations and constructor calls; builtin Outcome |
| Lists | literal/index expressions, nil/cons patterns and library helpers |
| First-order generic parameters | params/typeargs/type substitution, explicit call instantiations |
| Exhaustive match/if | Parser.pattern and Expr branches; checker case coverage/common type |
| Closed modules | module/import/qualified names; loader root/cycle/source closure |
| Declared effects | task effects syntax; call subset checking; independent runtime grants |

Absence uses ordinary nominal builtins rather than an additional source grammar. Text/list operations remain intrinsics. The inspected general parser has no macros, implicit cast syntax or alternate function/module spelling. Legacy v0.1 remains separately versioned; this audit does not demand its removal.

## Concise docs-based repair trial

Starting fixture: `match Ok<I64>(12){Ok(n)=>n}`. The CLI emits E_EXHAUSTIVE, "Missing cases: Err", at line 2 column 40 in module audit. Following only SPEC-v1's repair-table entry, add `Err(reason)=>0`; the repaired source runs and returns 12. Commands and exact output are in `repair_before`/`repair_after` records. One repair iteration, no implementation change or escape hatch. This was an agent repair exercise after reading the assigned docs, not a fresh human installation or productivity study.

To clear X-SIMPLICITY, provide the requested feature-by-feature records and make the current teaching entry point consistent. Do not infer completion from the passing repair exercise alone.
