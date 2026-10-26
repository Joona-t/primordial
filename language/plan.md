# Plan — first executable Primordial slice

Authorized by Darkfire's “go forth” on 2026-10-26. Working copy:
`/Users/darkfire/Documents/ChatGPT/Art/primordial-language`.
Branch: `codex/primordial-language-core`; additive `language/` experiment.

## Acceptance contract

Implement the bounded language described in `research.md`. Preserve existing
research source and results. Deliver runnable examples, falsification tests, a
precise specification, and an honest continuation record signed as Codex.

## Tasks

- [x] Write grammar, static semantics, effect signatures and failure contract.
- [x] Implement lexer/parser, immutable typed IR and structured diagnostics.
- [x] Implement content-addressed storage and transitive integrity verification.
- [x] Implement execution journal, checkpoints, host grants, uncertain-effect gate,
      and transactional local outbox.
- [x] Expose check/run/inspect through a dependency-free module CLI.
- [x] Add successful workflow and intentionally rejected programs.
- [x] Encode a canonical bounded IR and independently verify it in Python and Rust.
- [x] Add differential malformed-IR tests and a repeatable reference benchmark.
- [x] Map performance, minimal design, and strict verification to release gates in
      a broader full-language roadmap, beyond the current workflow slice.
- [x] Test parser/type/effect rejection, corruption, recovery, real process restart,
      model crash ambiguity, source identity, and publication idempotency.
- [x] Run the original 122 bounded tests and applicable repository checks.
      Legacy checks passed; repository-wide lint has inherited failures recorded
      in VALIDATION.md. Scoped language lint has no failures.
- [x] Record exact validation, limitations, next steps, and durable remembrance.

## Result

The first executable semantic slice is complete and tested. The full-language
roadmap remains open, including native execution and formal verification. See
VALIDATION.md for bounded evidence; REMEMBRANCE.md is the continuation record.

## Implementation sequence

Specification → frontend → store/runtime → CLI/examples → tests and adversarial
review → handoff. No remote writes, paid model calls, new GitHub repositories, or
publication are required for this local implementation.
