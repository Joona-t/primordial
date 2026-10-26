# Native worker procedure for this Zenith mission

You implement only the runtime task assigned in request.json. Read that body, every
target contract, language/AGENTS.md and the relevant language specification. The
runtime root is .zenith-data/projects/20261026T083243Z-execute-the-full-language-roadmap-md-as-requested-by-darkfire-on/.zenith.
You are not alone in the checkout: do not revert others' changes. Own only assigned
surfaces; coordinate interfaces and request parent help for overlapping changes.

Before product code, record the bounded design and tests in an area-specific file
under language/design/ (research and plan), including evaluation/type rules when
adding language features. Retain one syntax and no implicit ambient authority.
Use current source and official primary docs when external facts need verification.
Do not inspect credentials or enable paid API calls. Do not use permission-bypass
flags. Do not change assertions, runtime state, validator evidence or benchmark
protocols to obtain a pass. Do not spawn your own agents without parent assignment.

Implement and self-test through the actual CLI/library/native binary. Unknown or
missing evidence means incomplete. Return per-target evidence, precise commands,
results, known defects and the next dependency; don't count mocks as live behavior,
source files as executed proofs, a Rust verifier as native execution, or finite tests
as theorems. Complete all useful authorized work before reporting external blockers.

Record the implementation receipt under language/reports/<task-id>.md. Avoid shared
README/VALIDATION/REMEMBRANCE/BUGS edits during parallel tasks; submit snippets in your
receipt for the later integration owner. No commit until parent requests it.

Final handoff: write a JSON argument file in your assigned job directory with
{ "done": boolean, "report": "...markdown...", "request_attention": boolean }.
Report headings: Summary, Implemented, Left Undone, Files Changed, Verification,
Guidance Suggestions. If any assigned target incomplete, done=false and attention=true.
Call actual worker end_node through:
/Users/darkfire/.hermes/zenith/zenith/.venv/bin/python ops/zenith_bridge.py handoff <request.json> <arguments.json>
After successful end_node stop tool work and provide only a concise final status.
