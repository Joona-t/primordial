# Core implementation receipt

## Summary

Implemented general semantics1 alongside unchanged v0.1 frontend/IR. This is the
reference language core; native execution and formal soundness remain later targets.

## Implemented

- VAL-B-SEMANTICS: SPEC-v1.md precedes implementation and defines typing/evaluation,
  explicit Outcome, checked numeric rules, scope, errors and host trust boundaries.
- VAL-B-FUNCTIONS: typed first-order recursive functions/tasks, runtime JSON inputs,
  immutable lexical bindings, exact calls, checked I64, boolean short circuit and
  fuel/depth failure. CLI executes independently varied inputs.
- VAL-B-DATA: exact nominal records/unions with substituted nested generics and
  module-qualified identities. Runtime schemas reject extra fields, malformed
  constructor tags/payloads and Python booleans passed as I64.
- VAL-B-MATCH: exhaustive union/list/Bool arms, payload binders, duplicate/missing/
  wrong-type rejection, explicit Outcome elimination, nested matches.
- VAL-B-GENERICS: homogeneous lists, contextual empty literals, explicit type args,
  first-order generic records/unions/functions, bounds errors and typed list_get.
- VAL-B-MODULES: closed host-rooted imports, qualified declarations, exact source
  closure identity, cycle/missing/conflicting module and symlink escape rejection;
  actual imported-source edit rejects existing durable run identity.
- VAL-B-ABSENCE: independent Knowledge/Storage/Access union axes, State record,
  conservative product composition, all18 states and324 pairwise joins exercised.
- VAL-X-SIMPLICITY: one grammar, ten disclosed concept families, feature rationale,
  negative cases and a concise teaching/diagnostic repair guide. No Go-equivalence
  or agent-productivity claim inferred from the inventory.

## Left Undone

Native execution/expanded independent IR validation, proofs, formatter/LSP,
packaging and other roadmap-owned work remain separate. General `compile` currently
returns E_NATIVE_UNAVAILABLE rather than a fake native artifact. Independent contract
validation and fresh-context repair assessment follow this implementation handoff.
No full-language completion, live-provider or benchmark superiority is claimed.

## Files Changed

New primordial/general/{model,parser,checker,evaluator,__init__}.py; central
primordial/__main__.py general/runtime routing; SPEC-v1.md; design/core.md and
core-api.md; examples/general/collections.prm; tests/test_general_core.py.
No v0.1 frontend.py/bytecode.py or original research files changed by this worker.

## Verification

- New28 test methods passed on Python3.15 and3.11, including324 product-state joins.
- Full language suite at first joint snapshot:80 methods passed on Python3.15;
  native original verifier tests executed. Legacy tests emitted preexisting SQLite
  ResourceWarnings during garbage collection; no failure.
- Full language suite after runtime worker added probes:86 methods passed on
  Python3.11 (4.579s). Source/checker/runtime integration exercised together.
- Bounded original convergence/adapter suite:122 passed; expected legacy absence
  deprecation warnings only.
- Actual CLI subprocesses: remember/checkpoint/artifact_text paused on first run,
  resumed returning `evidence` on second, changed input rejected E_RUN_MISMATCH.
- Actual module-resume test: identical closure replays, edited imported function
  produces E_RUN_MISMATCH under the same durable run.
- Seed26026 source mutation probe:2000 finite mutations,1992 structured diagnostics,
  8 accepted valid variants; no unhandled exception. This is finite testing, no proof.
- Legacy microbenchmark3 rounds: parse0.991ms, verifier0.155ms, durable49.464ms,
  replay3.665ms medians. Smoke measurement only; no Rust execution comparison.
- git diff --check passed. Temporary test stores cleaned through temporary dirs.

A transient ENOSPC interrupted the first evaluator write; parent removed only its
incomplete proof-toolchain extraction. No partial evaluator source remained; the
write was retried and all subsequent checks used the complete files.

## Guidance Suggestions

Downstream owners should read design/core-api.md. Program AST is trusted checked
Python data, not independent IR. Source positions are scalar offsets; LSP must
convert UTF-16. Runtime intrinsics override default signatures under host authority.
General compact does not consume bindings; legacy compact still does. Opaque entry
inputs are rejected even when nested; host-created handles require integrity at use.
Do not change semantic version or registry meaning silently for persisted runs.
