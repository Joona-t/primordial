# Research — Primordial Integration into Hermes/OpenClaw Systems

Date: 2026-05-26
Repo audited: https://github.com/Joona-t/primordial
Audited HEAD: 554598b
Scope: Determine what Primordial can become inside Hermes Agent, OpenClaw, Chamber-style multi-agent systems, and LoveSpark build/audit workflows.

---

## 1. Executive finding

Primordial should not be imported wholesale as a production dependency yet. It should be treated as a protocol blueprint and mined for a small hardened kernel.

The durable core is:

1. Typed absence: absence is represented as an explicit state, not generic `None`, empty string, empty list, or omitted field.
2. Explicit provenance: artifacts carry source references and lineage.
3. Recoverable compaction: summaries and compressed context preserve grounded return paths.
4. Chamber traces: multi-step/multi-agent work is stored as stages inside a sealed, auditable container.
5. Structural validation: validators detect null collapse, missing refs, duplicate IDs, illegal transitions, dangling refs, and post-seal mutation.

The thesis maps directly onto Hermes and OpenClaw:

> Do not let important things vanish silently.

For our systems, that means every missing output, skipped tool, failed subagent, compacted memory, pruned context, withheld secret, deleted state, and unresolved task should be typed, traceable, and reviewable.

---

## 2. Repo state and implementation maturity

### Observed structure

Primordial contains:

- `tools/forge_nulls.py` — absence states, transition table, absent object helpers, record validation.
- `tools/forge_chamber.py` — chamber container, stage registration, context views, validation, JSON/SQLite persistence.
- `tools/forge_reversible_summary.py` — grounded summaries with source refs.
- `tools/forge_trace_codec.py` — trace encoding/decoding, shared-structure dedupe, hash verification.
- `tools/forge_stage_output.py` — stage artifact/summary creation and validation.
- `tools/extended_validator.py` — extra checks for hash tampering, fake refs, illegal transitions, content truncation, seal violations.
- `tools/openclaw_adapter.py` — OpenClaw queue ledger adapter.
- `tools/ag2_integration_harness.py` and `tools/langgraph_integration_harness.py` — cross-architecture adapters/harnesses.
- `integration_samples/openclaw/` — queue worker sample and ledger sample.
- `docs/*report.md` — baseline, compaction, mutation, cross-architecture, violation campaign reports.
- `.gpd/` — full research process artifacts.

### Verified locally

- Clone succeeded at `~/primordial`.
- Python syntax compilation passed on the audited temporary clone:
  - `python3 -m compileall -q tools integration_samples/openclaw`
- Approximate non-data size:
  - Python: 65 files, ~40,592 lines
  - Markdown: 93 files, ~24,762 lines
  - JSON: 6 files, ~1,752 lines

### Blockers to direct vendoring

1. Packaging incomplete.
   - `setup.cfg` exists but is effectively empty.
   - No dependency manifest was found.
   - No explicit license file was found.

2. Missing internal modules.
   Several files import modules absent from the repo:
   - `findings_ledger`
   - `semantic_provenance_fidelity`
   - `compaction_experiment`

3. Tests cannot run cleanly without installing dependencies.
   - `pytest` missing locally.
   - `hypothesis` missing locally.

4. Some research claims are mock/dry-run bounded.
   - Genuine LLM compaction report states dry-run proxy violation.
   - Structural reachability and semantic fidelity under genuine compaction remain weak/unproven.

Conclusion: extract the protocol kernel; do not add this repo as a runtime dependency yet.

---

## 3. Primordial primitives worth preserving

### 3.1 Typed absence

Canonical absence states:

- `not_generated`
- `not_invoked`
- `unknown`
- `unresolved`
- `withheld`
- `invalid`
- `deleted`
- `pruned_recoverable`

Meaning for Hermes/OpenClaw:

- `not_invoked`: tool/subagent/action was never called.
- `not_generated`: action ran but produced no output artifact.
- `unknown`: state cannot be determined from available evidence.
- `unresolved`: work started but did not reach a terminal valid result.
- `withheld`: value exists or may exist, but cannot be exposed at this layer.
- `invalid`: value exists but failed validation.
- `deleted`: value was intentionally removed and is not ordinarily recoverable.
- `pruned_recoverable`: value was removed from active context but has source refs/recovery path.

Implementation lesson:

- Empty values are not enough.
- Every absence needs a typed state plus optional reason.
- For ambiguous empty semantic fields, validators should fail unless a state label exists.

### 3.2 Transition discipline

Primordial uses a small transition table:

- Initial states: `not_invoked`, `not_generated`.
- Terminal state: `deleted`.
- Self-transitions are legal.
- Nothing should transition into initial states except self.
- Nothing should transition out of deleted except self.

Implementation lesson:

- State lifecycle should be auditable, especially for memory deletion, compaction, cron skips, and subagent failure.
- `timed_out` and `interrupted` should be reasons/metadata unless they need distinct transition behavior.

### 3.3 Provenance refs

A final answer is weaker than a traceable answer.

Useful source-ref targets:

- session message id
- tool call id
- tool result id
- file path + hash
- commit sha
- delegated child run id
- cron job id + tick id
- memory id + version
- skill id + version/hash
- OpenClaw ledger event id
- LoveSpark build artifact path/hash

Implementation lesson:

- Every generated artifact should answer: where did I come from?
- Every summary should answer: what did I compress, and can it be recovered?

### 3.4 Chamber container

A chamber is a structured run object with stages.

Useful Hermes mapping:

- chamber = one agent run / task / cross-agent session
- stage = user prompt, skill load, tool call, tool result, subagent output, patch, test run, validation, final answer
- seat = agent/tool role, e.g. Hermes, OpenClaw, Codex, Reviewer, Validator, Cron
- artifact = full structured output
- summary = compact grounded summary
- source_refs = prior artifacts used
- seal = no further mutation after finalization

Implementation lesson:

- The Chamber vision needs a real append-only conversation bus, not just prettier chat output.
- Each participant should read prior source refs and emit source-backed artifacts.

### 3.5 Reversible summaries

The useful rule:

> No summary without source refs.

This should apply to:

- context compression
- memory proposal
- skill update explanation
- code review summary
- cron digest
- final answer
- postmortem

Implementation lesson:

- Compaction is safe only when the compacted object can point back to its source.
- Summary text alone is semantic amnesia.

### 3.6 Structural validation

Primordial validation classes to preserve conceptually:

- null collapse / missing absence state
- missing source refs
- dangling refs
- duplicate artifact ids
- artifact index desync
- illegal state transition
- post-seal mutation
- hash mismatch / content corruption where source content is available
- missing metadata for invalid/withheld/pruned states

Implementation lesson:

- Completion claims should be validator-gated.
- Subagent self-report should be treated as untrusted until artifact refs resolve.

---

## 4. System integration opportunities

### 4.1 Hermes Agent core

Build a small internal `primordial`/`forge_lite` kernel inside Hermes, not a vendor import.

Targets:

- tool call records
- tool result records
- background process lifecycle
- delegated subagent lifecycle
- cron job ticks
- memory writes/replacements/deletions
- skill writes/patches/deletions
- context compression
- final response provenance

High-value behavior:

- distinguish “tool did not run” from “tool ran and returned empty”
- distinguish “memory deleted” from “memory pruned but recoverable”
- distinguish “cron silent because no output” from “cron failed before producing output”
- distinguish “subagent interrupted” from “subagent completed with invalid artifact”

### 4.2 Delegation protocol

Hermes delegation currently warns that child summaries are self-reports.

Primordial upgrade:

- child returns structured artifact manifest
- parent validates claimed files/URLs/IDs before accepting
- missing claims become typed absence, not silent gaps
- final parent answer cites verified child artifact refs

This directly reduces false “done” claims.

### 4.3 Memory system

Add lifecycle and provenance to durable memories.

Possible memory states:

- proposed
- accepted/resolved
- superseded
- withheld
- invalid
- deleted
- pruned_recoverable

Each memory should carry:

- source refs
- confidence / evidence type
- created_by
- updated_by
- version/hash
- replacement chain
- deletion/rejection reason

This supports Darkfire’s preference: agents propose durable learnings with evidence rather than silently learning every turn.

### 4.4 Skill system

Skills are procedural memory; they need provenance.

Each skill mutation can record:

- triggering task/ref
- old skill hash
- new skill hash
- validation result
- reason for patch
- evidence refs

This creates a durable evolution trail for agent-created skills.

### 4.5 Context compression

Hermes already has compression settings.

Primordial upgrade:

- compressed blocks become `pruned_recoverable`
- summaries carry source message ids
- source refs are validated before relying on compressed context
- failed recovery becomes `unresolved` or `invalid`, not generic missing context

Metric to track:

- source-ref completeness
- recovery success rate
- orphan summary count
- answer source coverage after compression

### 4.6 Cron jobs

Each cron tick can become a chamber stage.

Record:

- scheduled time
- actual start time
- script/agent mode
- prompt hash
- output artifact
- delivery result
- no-output reason
- failure/timeout state
- context_from refs

This prevents autonomous work from becoming unverifiable background fog.

### 4.7 OpenClaw queue adapter

Primordial already identified hook points:

- `append_ledger()` wrapper
- `next_task()` wrapper
- `advance_cursor_after_ledger()` wrapper
- post-hoc ledger parser

Map queue events to stages:

- `task.start` -> task artifact begins unresolved
- `task.done` -> resolved/invalid depending outcome
- `patch.proposed` -> patch artifact
- `patch.applied` -> resolved patch stage
- `patch.failed` -> invalid/unresolved with reason
- `patch.rejected` -> withheld/invalid depending semantics
- cursor advancement -> provenance boundary

### 4.8 Chamber multi-agent experience

The Chamber should include:

- shared append-only transcript
- vessel adapters for Hermes/Zarathustra/OpenClaw/Codex/etc.
- deterministic cross-read policy
- bounded pass count
- synthesis message with source ids
- memory candidates with evidence refs
- no automatic memory commit without policy approval

This is exactly the class of feature where display/identity normalization is insufficient. A real conversation bus is required.

### 4.9 LoveSpark workflow validator

AGENTS.md hard rules can become stages/invariants:

- research.md exists before plan.md
- plan.md exists before code
- implementation only after exact phrase “implement it all”
- Sparky present in UI
- `--ls-bg-gradient` used
- manifest patch version bumped after extension changes
- permission audit run before submission
- no `Co-Authored-By`
- `BUGS_AND_ITERATIONS.md` updated
- Chrome/Firefox zips produced after extension build

This turns project discipline into machine-checkable trace structure.

---

## 5. Risks and constraints

### 5.1 Over-instrumentation risk

If every tiny internal step becomes a huge artifact, the system gets noisy and slow.

Mitigation:

- start with high-value boundaries only
- use compact stage summaries
- preserve refs, not full duplicated payloads
- add sampling/verbosity levels

### 5.2 Semantic correctness gap

Primordial validates structure, not truth.

A perfectly valid chamber can still contain a wrong answer.

Mitigation:

- frame validators as structural integrity gates
- combine with tests/reviews/domain checks where needed
- never claim semantic correctness from provenance alone

### 5.3 Migration risk

Existing Hermes session, memory, cron, and skill schemas may not have source refs.

Mitigation:

- add optional fields first
- support legacy records as `unknown`/`not_generated` with reasons
- avoid breaking existing session search

### 5.4 Privacy/security risk

More provenance can store more sensitive paths/content.

Mitigation:

- store hashes and refs where possible
- redact secrets before chamber serialization if configured
- support `withheld` for inaccessible/sensitive values
- separate private full artifacts from public summaries

### 5.5 Performance risk

Validation and trace encoding add overhead.

Mitigation:

- begin with lightweight validators
- gate expensive checks behind debug/audit mode
- cache artifact hashes
- validate at lifecycle boundaries, not every token/stream chunk

---

## 6. Recommended architecture

### Kernel modules

A minimal hardened kernel should contain:

1. `absence.py`
   - state enum
   - absent object helper
   - validation
   - transition table

2. `refs.py`
   - source ref model
   - artifact id helper
   - ref validation helpers

3. `chamber.py`
   - create/register/seal/list/load
   - stage object
   - artifact index

4. `summary.py`
   - reversible summary object
   - source-ref requirement
   - grounding validation

5. `validators.py`
   - structural checks
   - duplicate/dangling ref checks
   - post-seal mutation checks

6. `ledger.py`
   - append-only findings ledger
   - finding schema
   - severity/lifecycle

### Integration seams

Do not thread Primordial everywhere at once. Add wrappers at stable boundaries:

- tool dispatch boundary
- delegation return boundary
- memory write boundary
- skill mutation boundary
- compression boundary
- cron tick boundary
- final answer boundary
- OpenClaw queue ledger boundary

---

## 7. Evidence-derived priorities

### Priority 1: Typed absence kernel

Reason:
- Smallest useful piece.
- Directly fixes null collapse.
- Low coupling.

### Priority 2: Delegation verification artifacts

Reason:
- Existing explicit risk: child self-report cannot be trusted.
- Easy to validate with file/URL/path handles.

### Priority 3: Reversible summaries for compression/memory

Reason:
- Addresses long-horizon continuity.
- Aligns with Chamber and memory preferences.

### Priority 4: Chamber recorder for runs

Reason:
- Enables source-backed final answers and cross-agent conversation bus.

### Priority 5: Findings ledger

Reason:
- Missing module in Primordial but necessary for practical audits.
- Useful across code review, LoveSpark, OpenClaw, and Hermes self-audits.

### Priority 6: OpenClaw adapter

Reason:
- Primordial already contains a clear mapping.
- High value when OpenClaw autonomous queue work resumes.

---

## 8. Acceptance criteria for first integration milestone

The first milestone should be considered successful if:

1. Empty semantic outputs can no longer enter selected records without typed absence.
2. Delegated child results include source refs or typed absence for missing artifacts.
3. A compacted summary can point back to source message/tool ids.
4. A run chamber can be sealed and validated.
5. Validator catches at least:
   - raw null collapse
   - missing source refs on summaries
   - duplicate artifact ids
   - dangling refs
   - post-seal mutation
6. Existing Hermes behavior remains backward compatible.
7. No automatic memory write occurs solely because an agent said something memorable.
8. Tests cover both valid and invalid traces.

---

## 9. Open questions before implementation

1. Where should the first integration live?
   - Hermes source tree
   - OpenClaw tree
   - separate `forge-lite` package
   - Primordial itself

2. What is the canonical artifact id format?
   - `run:<id>` / `stage:<id>` / `tool:<id>` / `memory:<id>`

3. How much full payload should be stored vs hash/ref only?

4. Should chambers be persisted in SQLite, JSONL, JSON files, or all three?

5. Should source refs point to Hermes session DB message ids or external JSONL snapshot ids?

6. How should secret redaction interact with provenance?

7. What is the first live target?
   - delegation
   - memory
   - compression
   - cron
   - OpenClaw queue
   - LoveSpark validator

---

## 10. Research verdict

Proceed with a plan, but do not implement yet.

The correct first move is a small internal protocol kernel plus one high-value integration seam. The best first seam is delegation verification or reversible compression/memory summaries, because both address real reliability risks without requiring a full rewrite.

Do not vendor the full Primordial repo into Hermes yet.

Extract the invariant.
Harden the kernel.
Instrument the boundaries.
Measure the result.
