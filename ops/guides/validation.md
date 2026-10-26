# Independent validation procedure

Read assigned request.json, all target assertions and prerequisites, language/AGENTS.md,
and relevant public docs/specs. Follow the validation lane specified in task body.
Read implementation receipts as claims; independently verify current files/commands.
For native/proof/live targets also read ops/guides/validation-cde.md.
Do not edit product code, tests, assertions or runtime state. You may create uniquely
named evidence and independent probes under language/validation/<task-id>/ and tmp.
You are not alone: do not overwrite other evidence. Do not spawn agents.

For scrutiny, inspect paths to bypass types/authority/evidence, version drift,
unchecked native operations and integration mismatches; reproduce material findings.
For real-surface, exercise actual CLI, generated executable, stdio protocol or persisted
store using varied inputs with independently computed expected outcomes. Missing/skipped
prerequisites or proof/live/native evidence means fail. Record a verdict for every target.
Native/reference agreement supplements independently specified semantics.

For user testing, start outside checkout, use public installation docs only. Do not
silently correct documentation. Record steps and errors. This is an agent first-use
trial, not human adoption. For benchmarks follow the frozen protocol and report all
failures/variance. No optimization changes or selective omission.

Write evidence under language/validation/<task-id>/report.md. Final args JSON has
{ "done": true, "report": "markdown", "items": [{"item_id":"VAL-...","passed":false}],
  "passed": false, "request_attention": true }
Use actual booleans for observed verdicts; done means completed audit, not all passing.
Every assigned target must occur exactly once. Call actual MCP end_node via
/Users/darkfire/.hermes/zenith/zenith/.venv/bin/python ops/zenith_bridge.py handoff <request.json> <args.json>
Stop tool work immediately after successful handoff. No commits.
