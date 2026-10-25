# Primordial-to-Systems Integration Implementation Plan

> **For Hermes:** Use subagent-driven-development skill to implement this plan task-by-task only after the required approval phrase is given.

**Goal:** Turn Primordial's typed absence, provenance, reversible compaction, and chamber validation ideas into a hardened integration path for Hermes Agent, OpenClaw, Chamber-style multi-agent runs, and LoveSpark workflow audits.

**Architecture:** Extract a small protocol kernel rather than vendoring this full research repo. Add it first at stable system boundaries: delegation, memory/compression, run chambers, findings ledgers, and OpenClaw queue events. Keep all new records backward compatible and validator-gated.

**Tech Stack:** Python 3.11+, Hermes Agent internals, SQLite/JSONL/JSON where already used, pytest, Hypothesis for state-machine validation, existing Hermes session/memory/skill/cron/delegation systems.

**Approval Gate:** Do not implement yet. Implementation may begin only after Darkfire explicitly says: `implement it all`.

---

## Guardrails

- Do not import Primordial wholesale into Hermes.
- Do not write production code before this plan is approved.
- Do not change Hermes memory behavior to auto-learn every turn.
- Do not store raw sensitive payloads when refs/hashes are enough.
- Do not claim semantic truth from structural provenance alone.
- Preserve backward compatibility for existing Hermes sessions, memories, skills, and cron jobs.
- Every implementation task must include tests before or alongside code.
- Any visible LoveSpark UI work must follow AGENTS.md hard rules, but this plan does not start UI work.

---

## Phase 0 — Confirm target repository and baseline

### Task 0.1: Choose first implementation target

**Objective:** Decide where code will be written before implementation begins.

**Candidate targets:**
- Hermes source: `~/.hermes/hermes-agent/`
- OpenClaw source/workspace if separate
- A new standalone `forge-lite` package/repo
- Primordial itself

**Recommended target:** Hermes source first, because Hermes has delegation, memory, compression, cron, skills, and session storage in one runtime.

**Implementation gate:** Stop and confirm target before creating or modifying code files.

**Verification:** Target path exists, is a git repo, and has clean or intentionally noted dirty state.

---

### Task 0.2: Baseline Hermes internals

**Objective:** Map exact integration seams before writing code.

**Read-only discovery targets in Hermes:**
- `run_agent.py`
- `model_tools.py`
- `hermes_state.py`
- `agent/` compression/memory/prompt modules
- `tools/` delegation, cron, file, terminal, skill, memory tool handlers
- `cron/`
- `tests/`

**Expected output:** Add a short implementation-local note identifying exact files and functions to modify.

**Verification:** No code changes; only notes if approved for docs.

---

## Phase 1 — Forge-lite protocol kernel

### Task 1.1: Add typed absence model

**Objective:** Create a small internal absence-state module.

**Files:**
- Create: `agent/primordial/absence.py` or equivalent target path
- Create/modify tests: `tests/agent/primordial/test_absence.py`

**Behavior:**
- Define the 8 canonical states:
  - `not_generated`
  - `not_invoked`
  - `unknown`
  - `unresolved`
  - `withheld`
  - `invalid`
  - `deleted`
  - `pruned_recoverable`
- Provide helper to create absent objects.
- Validate absence objects.
- Reject ambiguous empty semantic values unless explicitly exempted.
- Normalize legacy aliases only at ingress boundaries.

**Tests:**
- Valid states pass.
- Invalid states fail.
- Raw `None`/empty values fail when used in semantic fields without state.
- Exempt containers such as source refs can be empty where semantically valid.

**Verification command:**
- `python -m pytest tests/agent/primordial/test_absence.py -q -o 'addopts='`

---

### Task 1.2: Add transition validation

**Objective:** Encode lifecycle rules for absence states.

**Files:**
- Modify: `agent/primordial/absence.py`
- Modify: `tests/agent/primordial/test_absence.py`

**Behavior:**
- Initial states: `not_invoked`, `not_generated`.
- Terminal state: `deleted`.
- Self-transition always legal.
- No transition into initial states except self.
- No transition out of deleted except self.
- All other non-terminal to non-initial transitions legal.

**Tests:**
- Full 8x8 matrix coverage.
- Illegal transitions rejected.
- Timeout/interruption represented as reasons unless later proven to require distinct transition behavior.

**Verification command:**
- `python -m pytest tests/agent/primordial/test_absence.py -q -o 'addopts='`

---

### Task 1.3: Add source reference model

**Objective:** Define minimal source refs without coupling to any one storage backend.

**Files:**
- Create: `agent/primordial/refs.py`
- Create: `tests/agent/primordial/test_refs.py`

**Behavior:**
- Support source ref kinds:
  - `session_message`
  - `tool_call`
  - `tool_result`
  - `delegate_run`
  - `cron_tick`
  - `memory_entry`
  - `skill_version`
  - `file_artifact`
  - `openclaw_event`
  - `manual_note`
- Include ref id, kind, optional path/hash/metadata.
- Validate shape and required fields.

**Tests:**
- Valid refs pass.
- Missing ids fail.
- Unknown ref kinds either fail or map to `manual_note` only by explicit caller choice.

**Verification command:**
- `python -m pytest tests/agent/primordial/test_refs.py -q -o 'addopts='`

---

### Task 1.4: Add reversible summary object

**Objective:** Make summaries source-backed by default.

**Files:**
- Create: `agent/primordial/summary.py`
- Create: `tests/agent/primordial/test_summary.py`

**Behavior:**
- Summary requires non-empty `source_refs` unless explicitly marked with typed absence.
- Summary can store text, hash, created_at, producer, and refs.
- Ungrounded summaries fail validation.

**Tests:**
- Summary with refs passes.
- Summary without refs fails.
- Summary with redacted/withheld source uses typed absence instead of raw missing refs.

**Verification command:**
- `python -m pytest tests/agent/primordial/test_summary.py -q -o 'addopts='`

---

## Phase 2 — Chamber run recorder

### Task 2.1: Add chamber/stage schema

**Objective:** Create a lightweight run chamber container.

**Files:**
- Create: `agent/primordial/chamber.py`
- Create: `tests/agent/primordial/test_chamber.py`

**Behavior:**
- Create chamber with id, schema version, created_at, status, stages, artifact index.
- Register stages with artifact id, producer/seat, payload summary, source refs, and typed absence where relevant.
- Seal chamber to prevent mutation.
- Validate duplicate stage ids, dangling refs, missing refs, and post-seal registration.

**Tests:**
- Happy path chamber validates.
- Duplicate artifact id fails.
- Dangling source ref fails.
- Registering after seal fails.
- Stage with missing summary uses typed absence, not raw `None`.

**Verification command:**
- `python -m pytest tests/agent/primordial/test_chamber.py -q -o 'addopts='`

---

### Task 2.2: Add persistence adapter

**Objective:** Persist chambers without disrupting current Hermes session storage.

**Files:**
- Create: `agent/primordial/store.py`
- Create: `tests/agent/primordial/test_store.py`

**Behavior:**
- Store chambers under Hermes home/profile-safe path using existing Hermes path helpers.
- JSON is acceptable for first milestone.
- Optional SQLite index can follow after JSON works.
- Never hardcode `~/.hermes`; use Hermes path helpers.

**Tests:**
- Saves chamber to temp Hermes home.
- Loads chamber back with same id/stage count.
- Does not write to real user home during tests.

**Verification command:**
- `python -m pytest tests/agent/primordial/test_store.py -q -o 'addopts='`

---

## Phase 3 — Delegation verification integration

### Task 3.1: Define child artifact manifest

**Objective:** Require delegated work to return verifiable handles when side effects are claimed.

**Files:**
- Create or modify target after discovery, likely under delegation/tool result handling.
- Tests under delegation/tool tests.

**Behavior:**
- Child summary can include artifact manifest.
- Manifest entries can be file path, URL, issue id, PR id, command output, or typed absence.
- Parent treats manifest as claims until verified.

**Tests:**
- Valid manifest parses.
- Missing claimed artifact becomes `unresolved` or `invalid`.
- Empty manifest allowed only when no side effect claimed.

**Verification:**
- Existing delegation tests still pass.
- New manifest tests pass.

---

### Task 3.2: Verify delegated artifacts before final answer

**Objective:** Prevent false “done” claims from unverified child summaries.

**Files:**
- Modify exact delegation parent handling file after Phase 0 discovery.
- Add tests for parent verification behavior.

**Behavior:**
- If child says file written, parent stats/reads file or records unresolved if unavailable.
- If child says URL/PR/issue created, parent fetches or records unresolved if unavailable.
- Final answer cites verified refs or states unresolved claims plainly.

**Tests:**
- Verified file claim becomes resolved source ref.
- Missing file claim becomes invalid/unresolved.
- Final response path does not claim success for unresolved child artifact.

**Verification:**
- Targeted delegation tests pass.
- Chamber validation passes for child result stage.

---

## Phase 4 — Memory and skill provenance

### Task 4.1: Add memory proposal source refs

**Objective:** Ensure durable memories are evidence-backed.

**Files:**
- Exact memory module path after Phase 0 discovery.
- Tests under memory test area.

**Behavior:**
- Memory additions/replacements can carry source refs.
- Memory deletion/replacement uses lifecycle state and reason.
- No auto-commit from multi-agent chamber discussion without explicit policy.

**Tests:**
- Memory proposal with source refs validates.
- Memory proposal without refs is allowed only if manually entered or explicitly typed as unknown source.
- Replacement chain preserves prior id/hash.

**Verification:**
- Memory tests pass.
- Existing memory behavior remains backward compatible.

---

### Task 4.2: Add skill mutation provenance

**Objective:** Make skill changes auditable.

**Files:**
- Exact skill management module path after Phase 0 discovery.
- Tests under skill tests.

**Behavior:**
- Skill patch/write/delete records old hash, new hash, reason, source refs.
- Pinned deletion protection remains unchanged.
- No `Co-Authored-By` behavior is introduced anywhere.

**Tests:**
- Skill patch records provenance.
- Skill delete records absorbed_into or explicit prune state.
- Existing skill commands still work.

**Verification:**
- Skill tests pass.

---

## Phase 5 — Compression and reversible summaries

### Task 5.1: Wrap context compression output

**Objective:** Make compressed context recoverable and auditable.

**Files:**
- Exact compression module path after Phase 0 discovery.
- Tests under compression/session tests.

**Behavior:**
- Compression summary includes source message/tool ids.
- Removed source context is marked `pruned_recoverable` if refs remain.
- If refs are unavailable, state is `unknown` or `unresolved` with reason.

**Tests:**
- Compression produces source-backed summary.
- Summary without refs fails validation in strict mode.
- Existing compression still produces usable prompt context.

**Verification:**
- Compression tests pass.
- Session resume tests pass if present.

---

## Phase 6 — Findings ledger

### Task 6.1: Implement append-only findings ledger

**Objective:** Fill the practical gap left by Primordial's missing `findings_ledger` module.

**Files:**
- Create: `agent/primordial/findings.py` or equivalent.
- Create: `tests/agent/primordial/test_findings.py`

**Behavior:**
- Append-only finding records.
- Fields: id, severity, code, message, source_refs, status, created_at, resolved_at, metadata.
- Use typed absence for missing optional evidence.
- Store in JSONL or existing Hermes DB after design confirmation.

**Tests:**
- Append finding.
- Read findings.
- Resolve finding.
- Invalid finding without source/ref policy fails.

**Verification:**
- Findings tests pass.

---

## Phase 7 — OpenClaw queue adapter

### Task 7.1: Map OpenClaw ledger events to chamber stages

**Objective:** Convert OpenClaw queue/patch lifecycle events into validated provenance stages.

**Files:**
- Exact OpenClaw path after target confirmation.
- Adapter tests using sample JSONL.

**Behavior:**
- `task.start` registers unresolved task stage.
- `task.done` resolves or invalidates task stage.
- `patch.proposed` registers patch artifact.
- `patch.applied` resolves patch artifact.
- `patch.failed` records invalid/unresolved with reason.
- `patch.rejected` records explicit rejected/invalid/withheld state according to policy.
- Cursor advancement becomes provenance boundary.

**Tests:**
- Sample ledger converts into valid chamber.
- Missing `task.done` leaves task unresolved.
- Patch failure carries reason.
- Cursor refs resolve.

**Verification:**
- Adapter tests pass.

---

## Phase 8 — Chamber multi-agent bus

### Task 8.1: Build deterministic fake chamber adapters first

**Objective:** Prove the shared conversation bus before real model adapters.

**Files:**
- Create exact module/tests after architecture confirmation.

**Behavior:**
- Shared append-only transcript.
- Vessel adapters read user message and prior vessel outputs.
- Bounded pass count.
- Synthesis message includes source message ids.
- Memory candidates are proposed, filtered, and not committed automatically.

**Tests:**
- Vessel A reads user message.
- Vessel B reads user message and A response.
- Synthesis cites both source ids.
- Memory candidate is emitted but not written.
- Invalid/missing vessel output uses typed absence.

**Verification:**
- Chamber bus tests pass with fake adapters.

---

## Phase 9 — LoveSpark workflow validator

### Task 9.1: Encode AGENTS.md hard rules as validation findings

**Objective:** Make LoveSpark process violations visible and machine-checkable.

**Files:**
- Separate validator script/module after target confirmation.
- Tests using tiny fixture projects.

**Rules to validate first:**
- `research.md` before `plan.md` for non-trivial work.
- No implementation before exact approval phrase.
- `BUGS_AND_ITERATIONS.md` exists.
- Manifest patch version bumped after extension changes.
- No `Co-Authored-By` in commits.
- Permission audit required before Chrome Web Store submission.

**Later UI-specific rules:**
- Sparky mascot present.
- `--ls-bg-gradient` background used.
- Theme selector is dropdown labeled “Change Theme”.
- Touch target/layout/accessibility rules.

**Tests:**
- Fixture violating each rule produces finding.
- Clean fixture passes.

**Verification:**
- Validator tests pass.

---

## Phase 10 — Measurement campaign

### Task 10.1: Add structural reliability metrics

**Objective:** Measure whether the integration improves reliability instead of adding ceremony.

**Metrics:**
- typed absence coverage
- raw null violation count
- source-ref completeness
- dangling ref count
- orphan artifact count
- chamber validation pass rate
- subagent claim verification rate
- unresolved child claim count
- reversible summary rate
- compaction recovery rate
- memory proposal evidence coverage

**Tests/verification:**
- Metrics computed on controlled fixture chambers.
- Regression fixture catches known invalid states.

---

## First milestone definition

Milestone 1 is complete when:

1. Typed absence kernel exists and is tested.
2. Source refs and reversible summaries exist and are tested.
3. Chamber register/seal/validate exists and is tested.
4. One live Hermes integration seam uses it, preferably delegation verification.
5. Existing Hermes tests for touched areas still pass.
6. A short report records before/after behavior on at least one failure scenario.

---

## Recommended first implementation slice

Implement only this first, after approval:

1. Phase 0 discovery.
2. Phase 1 forge-lite kernel.
3. Phase 2 chamber recorder.
4. Phase 3 delegation verification.

Do not start memory, compression, OpenClaw, Chamber bus, or LoveSpark validators until the first slice proves stable.

---

## Final gate

Plan complete.

Do not implement yet.

Wait for Darkfire to say exactly: `implement it all`.
