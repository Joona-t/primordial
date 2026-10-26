# Independent core scrutiny — 2026-10-26

**Overall FAIL.** Completed the eight assigned targets against current reference implementation; five pass and three fail. No product, implementation test, contract, or runtime-state changes were made. The validator wrote only this evidence directory and temporary probes. The actual runtime and ops contract copies match byte-for-byte (`contracts.json`).

## Target verdicts

| Target | Verdict | Evidence and limits |
|---|---|---|
| VAL-B-SEMANTICS | FAIL | Versioned rules exist and numeric/order/scope/Outcome golden cases execute, but the implementation violates the published builtin-name rule and fails to return a structured diagnostic for truncated record source. F1/F2 below. The implementation receipt asserts specification-before-code chronology; this audit did not independently establish that chronology. |
| VAL-B-FUNCTIONS | PASS | Public CLI: signed limits; add/subtract/multiply/divide/remainder/negation overflow; division by zero; -17/5=-3, -17%5=-2, 17/-5=-3, 17%-5=2; left-first operand/argument/record evaluation; short circuit; lexical branch shadowing; three variable inputs; static arity/type/unbound errors; fuel and recursion errors. |
| VAL-B-DATA | PASS | Nested generic nominal records and unions; exact missing/extra/duplicate/wrong fields; absent projection and wrong nominal argument rejection; constructor payload rejection. Runtime union schemas reject non-string tags, Bool as I64, and extra keys. Opaque handles reject even nested in input lists. F1 is classified under the general structured-diagnostic obligation rather than counted repeatedly here. |
| VAL-B-MATCH | FAIL | Normal exhaustive matches, nested generic/list matches, both Outcome paths, duplicate/missing/unknown/incompatible arms and unchecked Outcome consumption behaved correctly. Missing Err rejects before an earlier declared+granted remember call (no SQLite store created). However list/union pattern identity is erased: malformed cross-kind patterns execute, contrary to the published syntax and malformed-source surface requirement. F3 below. DATA prerequisite passes. |
| VAL-B-GENERICS | PASS | FUNCTIONS prerequisite passes. Multiple I64/Text instantiations; nested record/list substitution through generic function; explicitly annotated nested empty list; contextual empty lists; mixed and unannotated empty lists reject; wrong type argument count and both index bounds reject. No implicit casts observed. |
| VAL-B-MODULES | PASS | Temporary multi-module public CLI fixture: qualified access; missing/cycle/mismatched declaration/symlink escape rejection; inaccessible transitive-only import rejection. Independent SHA256 reconstruction from exact source strings and logical names agrees. Durable execution/replay works, and changing only an imported comment rejects resume with E_RUN_MISMATCH. Native build is separately owned and not claimed here. |
| VAL-B-ABSENCE | PASS | DATA prerequisite passes. All 18 state combinations and 324 pairwise joins executed from ordinary Primordial source through separate public CLI processes, compared against independently enumerated per-axis maximum tables. Exactly Known/Resident/Allowed is available. Unknown and Withheld cannot coerce to Text. Native preservation remains separate VAL-C-PARITY. |
| VAL-X-SIMPLICITY | FAIL | Ten concept families are disclosed without a Go-equivalence claim. Scalar/binding/function/task/record/union/list/generic/module/effect syntax largely maps to parser branches. F2/F3 violate the advertised reserved-name and single-pattern grammar. F4: public teaching documents contradict current implementation, and per-addition feature records omit required concrete blocked programs/library insufficiency/effect-evidence interactions. A bounded diagnostic repair trial succeeded but does not cure these gaps. |

## Reproduced defects

### F1 — Truncated record source escapes structured diagnostics

File: `language/primordial/general/parser.py:192`.

```
module main; task main()->I64 effects[]{return Foo {
```

Run from repository root:

```
PYTHONPATH=language python3 -m primordial check language/validation/core_scrutiny/truncated_record.prm --json
```

Observed exit 1, empty stdout, Python `IndexError: list index out of range` traceback. The record lookahead reads `tokens[i+2]` past EOF. Expected a stable JSON source diagnostic with code/message/position. Exact source and output: `truncated_record.prm`, `truncated_record.json`.

### F2 — Public declaration can shadow a builtin constructor

Files: `language/primordial/general/checker.py:44`, `:61`, call resolution in `:98` onward.

```
module main;
fn Ok(x:I64)->I64{return x;}
task main()->I64 effects[]{return Ok(7);}
```

Public CLI accepts this and returns plain I64 7. SPEC-v1 says public declarations cannot shadow builtins. The declaration reserve set excludes builtin constructor names, and constructor collision checks compare unqualified builtin keys against module-qualified function keys. `Ok` therefore resolves as the local function. This is a namespace/specification failure; it is **not** evidence of an actual unchecked Outcome unwrap. Exact source: `nominal_constructor_shadow.prm`; output in `results.json` under the same label.

### F3 — List and nominal-union pattern forms become aliases

Files: `language/primordial/general/parser.py:209` onward; `checker.py:141–160`.

```
module main;
task main()->I64 effects[]{return match [4] {nil()=>0,cons(h,t)=>h};}
```

Returns 4. The documented list patterns are `[]` and `[head, ..tail]`; there are no source list constructors `nil`/`cons`. Conversely:

```
module main;
union Pretend {nil,cons(I64,List<I64>)}
task main()->I64 effects[]{return match nil() {[]=>7,[h,..t]=>h};}
```

Returns 7, allowing list patterns over a nominal union. Parser emits the same string discriminants for syntactically different pattern kinds; checker compares only those names. Expected rejection of the wrong pattern kind. These examples do not demonstrate a bypass of coverage checking; they demonstrate acceptance of undocumented aliases and failure of nominal/pattern-kind discrimination. Exact files: `constructor_pattern_on_list.prm`, `list_pattern_on_union.prm`; outputs in `results.json`.

### F4 — Required simplicity evidence is incomplete and public guidance is stale

`language/README.md` says general functions/modules and exhaustive matching are unimplemented. `language/REMEMBRANCE.md` likewise says there are no functions/modules/collections. These contradict the public general CLI and SPEC-v1. `language/design/core.md` has a feature-budget paragraph and a generic statement that features need language rules, but lacks the contract's per-addition concrete blocked program, why a library cannot supply it, negative case, and effect/evidence interaction. SPEC-v1 provides a useful repair table and ten-family count, but does not fill those feature records.

The agent repair trial in `supplement.json` deliberately omitted Err, observed E_EXHAUSTIVE / Missing cases: Err, added an explicit Err branch, and obtained 23. This is a single validator's bounded repair trial after reading the docs; no human adoption or fresh-context productivity result is claimed.

## Evidence index and reproducibility

- `probe.py`: independent public-CLI harness and embedded source fixtures. `results.json`: 417 records, including 324 joins, 18 availability calls, one independently computed exact closure hash, and three **deliberately expected defect acceptances**. “417 matched” means matching recorded expectations, not 417 acceptance passes.
- `supplement.py` / `supplement.json`: seven additional public-CLI cases: reject-before-effects, repair failure/success, annotated nested empty list, generic nested substitution, undeclared authority, declared but ungranted authority. Both authority checks fail before store creation with E_EFFECT_MISSING/E_PERMISSION.
- `truncated_record.json`: separate uncaught-parser-exception reproduction. Total: 425 observations (424 CLI invocations plus one independent closure-hash calculation).
- `snapshot.json`: SHA256 hashes and modification timestamps of inspected implementation/specification files. This binds evidence to a snapshot; it is not historical proof of implementation order.
- `selftests.log`: `python3 -m unittest discover -s language/tests -v` ran 86 tests in 6.409s, OK; no skipped test reported. Existing tests are supporting evidence and missed the reproduced defects.
- `contracts.json`: exact assigned assertion text, SHA256 hashes and equality with actual mission contract files.

No proof, live provider, performance, or native execution success is inferred from this reference-core audit. None of those separately owned acceptance targets is silently marked passed here. Full source/type/authority safety remains beyond finite probes; these verdicts are bounded to the assigned assertions and inspected snapshot.
