# VAL-B-SEMANTICS: Versioned evaluation and typing rules

Surface: specification/CLI.
Needs: none.
Behavior: Before implementation, publish evaluation order, value and type rules, errors, recursion/budgets and explicit Outcome success/failure elimination; unchecked outcome consumption rejects.
Evidence: Versioned rules and independent golden cases including short circuit, checked I64 limits/negative division, lexical scope and Outcome branches; semantics maps to implementation. See ops/surface-catalog.md.
Fail: Missing required evidence or undisclosed scope reduction is not a pass.
