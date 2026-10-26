# Primordial language: instructions for inheriting agents

Read `REMEMBRANCE.md`, `SPEC.md`, `ROADMAP.md`, and `VALIDATION.md` before changes.
The scope here is the executable language experiment. Do not relabel GPD's earlier
research evidence or modify its active milestone as a side effect of language work.

## Preserve these boundaries

- Write/update `research.md` and `plan.md` before nontrivial implementation.
- Treat the full-language roadmap as direction, not as completed capability.
- Keep one canonical source syntax and explicit state/effect rules. New syntax needs
  a real blocked program, semantics, negative tests and a simplicity review.
- Source programs cannot evaluate Python, import host code, choose DB paths, or
  grant themselves effects. Future foreign interfaces must preserve that boundary.
- Every stored artifact commits to its direct sources. Resolve the full source
  closure before use. A valid reference string is not a recovery guarantee.
- Model/tool intent precedes invocation. Unknown outcomes block retry. Do not “fix”
  pending effects by clearing rows or silently starting a replacement run.
- Local publication and its receipt share one transaction. Do not export this as an
  exactly-once guarantee for services that lack reconciliation/idempotency support.
- Preserve the distinction between context eviction, evidence storage and access
  policy. Do not conflate future knowledge/storage/permission states.
- No paid API or live external action is necessary for the core test suite.
- Native checker != native execution. Tests != proof. Provenance != truth.
- Keep source/IR/runtime versioning aligned; do not silently resume an old journal
  under changed semantics. Existing stores need an explicit migration policy.
- No Co-Authored-By lines in commits, per the owner's instructions. Attribution in
  implementation records is descriptive, not a claim to own the user's project.

## Required checks

Run `python3 -m unittest discover -s language/tests -v`. For IR changes Rust must
be installed; native conformance skips are not passes. Update both verifiers and
their differential corpus together. Do not weaken a test merely to obtain agreement.

For interop with original forge modules, also run the bounded legacy command in
`VALIDATION.md`. Use `python3 language/bench.py` after runtime/performance changes;
compare like-for-like and retain the limits of each measurement. Inspect the diff
for state databases, generated binaries, credentials and unrelated research changes.

Update `REMEMBRANCE.md`, `VALIDATION.md` and the root `BUGS_AND_ITERATIONS.md` with
new decisions, actual results and remaining limitations. Preserve failed experiments.
