# Summary

Repaired L1 from editor_scrutiny_r1 without weakening loader rejection. Invalid
initial admissions and later-invalidated open paths no longer poison unrelated
checking or hover. This is a targetless integration repair under unchanged F
contracts; independent editor revalidation remains the next gate.

# Implemented

- didOpen validates existing regular-file eligibility before inserting shared state.
  Root/alias/source-size/UTF-8 checks remain enforced before admission. Rejected opens
  do not reserve the URI/version or erase another document's checked program.
- Refresh classifies eligible open paths and individual errors. Missing/non-file
  documents remain open with E_IMPORT and no typed help, but their invalid overlays
  are omitted from unrelated checks. Actual missing imports continue failing via
  the original strict loader; no core/checker rule was changed or error suppressed.
- Per-entry effective roots prevent unrelated package directories from interfering
  when initialize/CLI supplies no workspace root. Formatting uses the same selection.
- Restoring the file restores its retained unsaved overlay on refresh. Closing an
  admitted URI succeeds even after invalidation and restores disk-backed dependants.
- Same-class source-size/invalid-scalar opens and edits were checked and already
  rejected atomically before this repair; explicit regression coverage preserves
  their URI/version and unaffected-document behavior.

# Left Undone

No assigned repair remains knowingly incomplete. No filesystem watching was added:
open/change/close trigger refresh, as before. Eligibility is a bounded filesystem
observation, not an atomic snapshot against concurrent external filesystem mutation.
Full F gate acceptance requires independent revalidation. Native execution, proof,
other roadmap work and unrelated LSP features remain outside this repair.

# Files Changed

Product: language/primordial/lsp.py only.
Tests: language/tests/test_editor_isolation.py (five methods, nine parameterized
interactive/process scenarios). Design: language/design/editor/repair-1.md records
research/plan before product code; language/design/editor.md documents lifecycle.
Receipt/evidence: language/reports/editor_repair_1.md and editor_repair_1/.
No checker/frontend/CLI/formatter/diagnostic edits, commits, contract edits, runtime
state edits or changes to old validator evidence. Shared-file hashes are retained
in before-snapshot.json, after-snapshot.json and verification.json.

# Verification

Before repair the five new tests reproduced seven failures across four methods;
size/Unicode atomicity already passed. The failures were null hover on an unrelated
valid document after missing/directory admission or filesystem invalidation, plus
independent package roots when no workspace root was supplied. Retained before.log
and before/* actual wire frames preserve the observed failures.

After repair:

- `EDITOR_REPAIR_EVIDENCE=language/reports/editor_repair_1/after python3 -m unittest discover -s language/tests -p 'test_editor_isolation.py' -v`:
  five methods / nine scenarios passed (after.log, after/* raw input/output/events).
- `python3 language/reports/editor_repair_1/replay_original_admission.py`:
  exact historical missing/directory admission messages replayed, replacing only
  temporary root URI strings. Both before/after hover responses are I64, no collateral
  diagnostic, invalid admission logged. Original numeric IDs and source preserved.
  exact-admission-*-input/output.bin and exact-admission-results.json retain results.
- `python3 language/reports/editor_repair_1/original_lifecycle_probe.py`:
  byte-identical copy of the original validator's lifecycle probe, run in this new
  evidence directory: eight assertions passed (originally four passed/four failed).
  lifecycle-*-input/output.bin and lifecycle-path-checks.json retain real deletion/
  directory mutation timing, unaffected diagnostics/hover and close behavior.
- New dependent-import scenarios show unrelated I64 help retained, real importers
  rejected while dep missing/directory, the retained I64 overlay restored even when
  restored disk declares Text, and close correctly exposing that disk type error.
  Restoring compatible disk source recovers dependent checking on the next refresh.
- Oversize/invalid-Unicode opens fail without occupying the URI; subsequent valid
  open version1 succeeds. Invalid edits preserve version1 and typed help; valid
  version2 then succeeds. No replacement of actual protocol traffic by mocks.
- `python3 -m unittest discover -s language/tests -v`: **140 passed**,20.656s,
  no skips; language-suite.log. Normal sandbox escalation allowed actual local
  loopback HTTP fixtures. Original135 tests plus five repair methods all executed.
- `PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q`:
  **122 passed**,0.115s; legacy-suite.log (existing deprecation warnings retained).
- `python3.11 -m unittest discover -s language/tests -p 'test_editor*.py' -v`:
  **17 passed**,1.765s; editor-python311.log.
- `git diff --check`: passed. No credentials/state databases/generated native
  binaries added. No paid API, external service or publication.

# Guidance Suggestions

Re-run both independent editor lanes on this stable snapshot, especially the exact
L1 sessions and affected dependency interactions. Preserve editor_scrutiny_r1 FAIL
and editor_surface_r1's missed interaction; do not rewrite their prior verdicts.
Integration owner should link this repair and observed140+122 regression result in
REMEMBRANCE/VALIDATION/root iteration history after acceptance. Keep the existing
file model and strict source_overrides loader contract unchanged.
