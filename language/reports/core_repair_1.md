# Core repair1 receipt — 2026-10-26

## Summary

Implemented the four bounded repairs requested after independent core scrutiny and
surface validation. Original audit artifacts remain unchanged. This receipt is
implementation evidence; independent revalidation must decide the eight core targets.

## Implemented

- F1: parser peek returns the existing EOF sentinel for out-of-range lookahead.
  Truncated record source now returns E_PARSE JSON with no Python traceback.
  Regression tests cover every truncated prefix of five expression families plus
  the exact public-CLI reproduction.
- F2: one reserve set includes builtin types, intrinsic functions and builtin union
  constructors. Public declarations, user union constructors, type parameters,
  function parameters, local bindings and pattern bindings reject shadowing.
  Nominal record field labels stay separate; `Record {Ok:3}.Ok` is valid.
- F3: frozen Pattern(kind,name,bindings,token) retains list/bool/constructor syntax.
  The checker rejects wrong pattern kinds before coverage checking. The evaluator
  and core API agree on the new representation. User union nil/cons constructors
  remain valid with constructor patterns; they cannot alias list patterns.
- F4: core-feature-records.md records all ten families individually with concrete
  blocked programs/examples, why a library cannot supply their core rule, a specific
  negative case and effect/evidence interaction. README now distinguishes current
  general/reference-runtime capabilities from open native/proof/live/ecosystem work.
  REMEMBRANCE retains the seed account as historical and adds a dated continuation.

## Left Undone

Independent revalidation, native backend, formal proofs, live-provider validation,
three full applications, complete interop/tooling/distribution and the remaining
roadmap gates are not claimed complete. No new syntax or acceptance scope was added.

## Files Changed

- primordial/general/model.py, parser.py, checker.py, evaluator.py, __init__.py
- tests/test_general_core.py
- SPEC-v1.md, design/core.md, design/core-api.md, design/core-feature-records.md
- README.md and REMEMBRANCE.md under language/

No runtime implementation, contract, validator fixture/report or runtime cursor was
edited. Research and the bounded repair plan were recorded before code changes.

## Verification

- Targeted general suite:31 methods passed; exact F1/F2/F3 regressions included.
- Full language suite:89 methods passed on Python3.15 in6.363s. Original native IR
  verifier tests ran. Existing SQLite ResourceWarnings were reported, not failures.
- Original convergence/adapter suite:122 passed; expected absence deprecations only.
- `git diff --check` passed.

Tests preserve the original validator fixtures rather than modifying them to pass.
Finite source-prefix tests establish these rejection paths, not parser correctness
for all possible sources or formal soundness.

## Guidance Suggestions

Downstream AST consumers must use Pattern fields instead of unpacking the old
three-tuple. The separate kind discriminator is required, including in independent
IR verification and native lowering. See design/core-api.md. Lexical builtin reserve
names depend on the trusted intrinsic registry used when checking the program.
