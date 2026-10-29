# Bound contracts: hardening notes

The design of host-approved contracts and finite proof obligations lives in
`design/verification.md` (model, translator, approval binding, trusted components). This
file records later, dated hardening decisions for `primordial/contracts.py` and
`primordial/contract_cli.py`, each with the research that led to it, the decision, the
plan and the tests. It is additive; `verification.md` is not rewritten.

## 2026-10-27 — Unused binders in generated Lean (proofs_revalidation_r1 D3) and symlink loops

Recorded by Claude on `claude/primordial-language-continue`, lane `tooling_hardening_r1`,
before the code change. Evidence of the state before the change:
`reports/tooling_hardening_r1/repro-before-py311.log` and `repro-before-py315.log`.

### Research (verified by running the pinned Lean 4.35.0 and the real CLI)

- `run_lean` invokes `lean -DwarningAsError=true Obligation.lean`. The flag exists so that a
  warning such as `declaration uses 'sorry'` cannot pass silently; the axiom check on
  `#print axioms` (`E_PROOF_AXIOM`) is the second, independent guard against `sorryAx`.
- Lean's `unusedVariables` linter runs after elaboration of each declaration and emits a
  *warning* "Variable name `x0` is not explicitly referenced" for a binder the body does not
  mention. Under `warningAsError` that warning becomes an error, the file fails, and
  `run_lean` reports `E_CONTRACT_PROOF: Lean rejected the finite obligation …`. The kernel
  never pronounced on the theorem; the message attributes a lint to the kernel.
- The translator produces unused binders legitimately: `def expected (x0 : V) : V := (V.int 2)`
  for a constant `expected` term; `def f2 (v1 v2 : V) : V := v1` for a function that ignores
  a parameter; `(bind e (fun v4 => body))` for a `let` whose name the body never reads; and
  the `expected` parameters of an entry whose spec is a constant. Each of these is a *true*
  obligation the kernel would accept. Reproduced through `primordial contract prove` with
  the validator's six cases: all six refused on both interpreters; the two controls proved;
  the three deliberately wrong specs refused (`repro-before-*.log`, section `d3`).
- `design/verification.md` lists lexical bindings and named calls as supported without this
  exclusion, so the refusal was an undocumented completeness gap, not a documented limit.
- Symlink loops: `Path.resolve(strict=True)` raises `RuntimeError` on Python 3.11/3.12 and
  `OSError(ELOOP)` on 3.13+. `prepare` (source, root, spec), `run_lean` (the Lean path) and
  `authority_path` call it unguarded. Through the CLI a loop at any of those five sites is
  a Python traceback on 3.11 and `E_HOST_IO` on 3.15 (`repro-before-*.log`, section
  `contracts`). `general/checker.py` already owns the canonical mapping
  (`resolve_path`/`resolve_existing`, from `fgates_repair_1`).

### Decisions

1. **Disable only the `unusedVariables` linter inside the generated source**:
   `set_option linter.unusedVariables false` is emitted right after
   `namespace PrimordialContract`, before any generated definition. `-DwarningAsError=true`
   stays on the command line, so every other warning (including `declaration uses 'sorry'`)
   is still an error, and the axiom check is unchanged.
   *Why this cannot admit a false obligation.* A linter is a message pass over already
   elaborated declarations; it neither produces nor checks proof terms. Each
   `theorem obligation_n : (… ) = true := by decide` is accepted only when the elaborator
   evaluates the decidable proposition to `true` and the kernel type-checks the resulting
   term; when the proposition is false, `decide` fails with an elaboration error and the
   file exits nonzero whatever the linter settings are. The option therefore changes which
   *true* theorems are reported, never which *false* ones are rejected. The option is part of
   the generated text, so `proof_sha256` covers it and an approval records the exact source
   that was checked; a host cannot later remove or widen it without invalidating approvals.
   The alternative (computing binder usage in the translator and emitting `_`-prefixed names)
   was rejected because it adds analysis code whose only purpose is to satisfy a lint with no
   soundness role; a wrong analysis would merely reintroduce false refusals.
2. **Say what rejected the source.** When Lean's output carries the linter note
   (`this linter can be disabled with …`) the `E_CONTRACT_PROOF` message now begins
   "Lean rejected the generated source on a linter promoted to an error (not a kernel
   verdict)"; otherwise it keeps "Lean rejected the finite obligation". Codes are unchanged.
3. **Symlink loops map to the OSError path.** `prepare`, `run_lean` and `authority_path` use
   `general.checker.resolve_existing`, so a loop is `OSError(ELOOP)` on every supported
   Python and the CLI reports `E_HOST_IO`, exactly what 3.13+ already did. No accepted
   behaviour changes; `contract_cli.py` is untouched.

Consequences recorded honestly: every generated obligation's text changes by one line, so
`proof_sha256` of existing proof-bearing approvals no longer matches and `check` refuses
them with `E_CONTRACT_APPROVAL` until re-approved (the designed behaviour for a change to
the verification machinery; `verifier_hash` changes too because `contracts.py` changed).
The committed `reports/proofs_r2/inventory-obligation.lean` is a historical record of the
earlier generator, not of this one.

### Plan and tests (`tests/test_contracts.py`, pinned Lean required, never skipped)

- The validator's six unused-binder cases (constant `expected`, constant function body,
  entry with an unused parameter, callee with an unused parameter, unused `let`, `lazy`
  short-circuit with a constant `expected`) prove and approve through the library, and one
  of them through the real CLI `contract prove`.
- Wrong spec and wrong code on the same shapes stay `E_CONTRACT_PROOF`; the message
  names a kernel/elaborator failure, not a linter.
- A generated source with one `by decide` replaced by `by sorry` is refused (warnings are
  still errors), as is one whose theorem is made false; the generated text contains the
  option line and `run_lean` is still invoked with `-DwarningAsError=true`.
- Symlink loops at the source, root, spec, authority and Lean paths through the real CLI:
  `E_HOST_IO`, no traceback, no approval written, on the lane interpreter.
