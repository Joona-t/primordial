# General core design and execution plan

Research: the existing finite Step IR cannot represent function calls, branches or
runtime inputs. Preserve it unchanged under v0.1 semantics. Introduce a separate
structural AST/type checker/reference evaluator, with host effects behind a callback.
No host evaluation, dynamic imports or implicit conversions.

Plan: freeze SPEC-v1.md first; implement bounded tokenizer/parser, structural types,
nominal declaration/module resolution, static checking and reference interpretation;
add runtime extension hooks and CLI; test independent golden values and rejection
cases, then existing v0.1 regressions. Native execution is a later separate target.

Integration API: Type(name,args=()), Intrinsic(name,params,result,effects,type_params).
load(path,root=None,intrinsics=None)->Program with closure_hash; check_source for a
single module. evaluate(program,entry='main',inputs={},host=None,budget=100000,
depth_limit=256). Callback host(op,args,address,declared_effects) returns a validated
value. Address includes invocation stack and lexical callsite/counter. Runtime pins
module closure and inputs. Generic instantiation is explicit; values are immutable
JSON-compatible trees. Opaque handles have no source constructor.

Feature budget: functions allow reusable indexer logic; records exact typed entries;
unions/Outcome explicit success/failure; lists collections; I64 counts/versions;
generics reusable list/result operations; modules reusable packages; match checked
elimination; effects tasks controlling host operations; orthogonal state axes preserve
knowledge/storage/access distinctions. Each has a negative type or authority test.
These need language rules; text splitting and list helpers remain standard intrinsics.

## Independent-audit repair plan — 2026-10-26

Research evidence: core_scrutiny F1 shows an unchecked two-token lookahead at EOF;
F2 shows the reserve set omitted builtin union constructors; F3 shows parser pattern
kind erased into nil/cons names, so unrelated syntactic forms became aliases. Both
core validators identified stale teaching docs and incomplete per-feature rationale.

Plan before edits: bound all parser lookahead with a non-consuming EOF sentinel;
use one builtin reserve set for public declarations, constructors, type parameters
and value binders (field labels remain their record namespace); retain explicit
list/bool/constructor Pattern kind through parsing/checking/evaluation. Add exact
reported programs and truncated expression-prefix regressions, plus valid nominal
nil/cons constructor cases. Update core API/spec, per-family feature records and
current README/remembrance status without deleting the v0.1 historical record. Run
targeted tests, full language suite and122 original tests. No validator fixtures,
runtime semantics, contract scope, new syntax or unrelated features change.

Detailed per-family decisions: [core-feature-records.md](core-feature-records.md).
