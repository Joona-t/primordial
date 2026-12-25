# Independent editor scrutiny r2 — 2026-10-26

**PASS for all three assigned F targets.** The exact L1 failures and all original formatter, diagnostic, loader and protocol assertions were independently rerun on the stable repaired snapshot. All **220 assertions pass**. Earlier editor_scrutiny_r1 FAIL evidence is preserved; a successful repair does not rewrite that history.

The actual request, unchanged contracts/Needs, guide, repair design and implementation receipt were read. Contracts still match the mission copies and round1 byte-for-byte. Product remains read-only: all25 inspected files remained unchanged during this audit and all120 prior evidence files retained their hashes. Comparing the round1 snapshot to this round showed only `language/primordial/lsp.py` and its design document changed among the audited product/docs.

## Per-target verdicts

| Target | Verdict | Current independent evidence |
|---|---|---|
| VAL-F-FORMAT | PASS | Byte-identical original CLI probe rerun: exact golden, check/write/stdout/JSON modes, idempotence, mode preservation, independent token/comment stream preservation, semantic before/after checks for legacy/general/imported/generic/Unicode sources, malformed checker errors without writes. Formatting invalidates old durable identity with E_RUN_MISMATCH and unchanged store. MODULES prerequisite remains accepted and its affected rooted overlay/import checks are freshly rerun. |
| VAL-F-LSP | PASS | Exact old admission messages replayed with only temporary root URI substitution; original actual deletion/directory lifecycle script is byte-identical. All former collateral hover/diagnostic failures now pass. New interactive checks demonstrate real dependants fail, unrelated files remain usable, retained unsaved text restores after path recovery, and close exposes disk content. No-root independent packages and invalid source/version atomicity pass. Entire original raw framing/lifecycle/Unicode/import/help/error corpus rerun. FORMAT prerequisite passes. |
| VAL-F-DIAGNOSTICS | PASS | Byte-identical original CLI/LSP scalar-vs-UTF16 and schema/code/span assertions rerun. Syntax/type/effect/runtime/authority/invalid-encoding cases retain documented fields and null-span behavior; CLI/LSP correspondence holds. Every direct static Diagnostic/fail code is still registered. SEMANTICS prerequisite had independent foundation acceptance; current shared core/runtime regressions and exact diagnostic source/runtime paths pass. |

## L1 repair evidence

### Exact original initial-admission frames

`repair_probe.py` reads the original admission session messages from preserved round1 JSON and replaces only temporary root URI strings, recalculating frame byte lengths. Original method order, numeric IDs and source text remain. It reconstructs the original valid main/import files under fresh roots.

For both nonexistent in-root file and directory didOpen:

- hover before and after invalid admission returns I64;
- main's diagnostic stream remains empty;
- one invalid notification is logged;
- shutdown/exit returns0 with no stderr.

Exact new input/output bytes and decoded results are `exact-missing-*` and `exact-directory-*`. The original failed frames remain untouched in editor_scrutiny_r1.

### Original actual filesystem lifecycle probe

`lifecycle_path_probe.py` is byte-identical to round1 and executes in this new evidence directory. It opens two valid unrelated files, acknowledges working hover, then really deletes the other file or replaces it with a directory before triggering refresh.

All eight original assertions now pass: unrelated hover remains I64 and diagnostics remain empty after invalidation, and close continues to work. The raw `lifecycle-delete-*` / `lifecycle-directory-*` sessions preserve exact filesystem mutation timing. These are actual OS mutations during acknowledged stdio sessions, not mocked path results.

### Dependency, restoration and close behavior

Two independently authored interactive scenarios use an importer, its open dependency and an unrelated module. The dependency has an unsaved I64-returning buffer.

| Transition | Importer | Unrelated module |
|---|---|---|
| All files valid | I64 hover, clear diagnostics | I64 hover, clear diagnostics |
| Dependency deleted or replaced by directory | No typed hover; missing/non-file import diagnostic | I64 hover and clear diagnostics retained |
| Dependency restored on disk with Text-returning function, unsaved I64 buffer still open | I64 hover and no error: retained overlay is used | Unaffected |
| Dependency closed | No typed hover; E_TYPE from Text disk implementation | Unaffected |
| Disk fixed to I64, subsequent refresh | I64 hover restored | Unaffected |

The invalidated dependency itself receives E_IMPORT. This establishes that isolation does not suppress actual import failures or silently discard retained unsaved text. Tests trigger refresh through ordinary document changes; no filesystem watcher is assumed.

### Admission atomicity and independent package roots

Three sessions independently reject oversize source, invalid Unicode scalar source and invalid/stale version values. Rejected opens do not occupy URI/version, so valid version1 opens succeed. Rejected edits retain old source/version and hover, so a valid version2 update succeeds. Unrelated diagnostics remain empty and each invalid notification is logged.

A server started without CLI root or initialize rootUri opens valid sources in two separate package directories. Both retain I64 hover/empty diagnostics and each document-formatting request succeeds. This exercises the repaired per-entry effective-root selection without widening a configured host root.

## Source review

The repair validates existing regular-file eligibility before didOpen mutation. `document_paths()` classifies invalidated paths and aliases per document. Refresh excludes ineligible overlays from other entries while retaining an own-document E_IMPORT and unsaved buffer. The strict loader remains unchanged and still rejects real missing, directory, escaping, cyclic or mismatched imports. Eligible overlays are filtered by workspace or entry-parent root. Close removes already-admitted state before rechecking path eligibility. Formatting uses the same eligible overlay selection.

Reviewed scope is limited to LSP integration; checker, formatter, diagnostic serializer, central CLI and runtime hashes are unchanged from round1. No new syntax, root privilege, file creation ability, error suppression or source execution was introduced by the inspected repair. Filesystem eligibility remains a bounded observation rather than an atomic snapshot, as documented.

## Original coverage repeated, without altered expectations

Four independent round1 probe scripts were copied byte-for-byte and rerun on fresh roots; identity is recorded in `verification.json`:

- `cli_probe.py`: **91/91 assertions**,73 actual CLI invocations. Canonical exact output, comments/strings, checked semantics, imports, legacy artifacts, invalid-write refusal, diagnostic goldens and durable source-identity rejection.
- `lsp_probe.py`: **37/37 assertions**. Initialization, notifications, full/ranged UTF16 changes, invalid surrogate/stale update handling, hover, error clear, imported/closed-import diagnostics, root/symlink/alias rejection, legacy diagnostics, unsupported methods, malformed JSON/headers/body, shutdown/exit and the original initial-admission isolation cases.
- `loader_probe.py`: **15/15 assertions**. Correct unsaved import value and distinct closure identity without disk changes; missing/directory/outside/symlink/duplicate/mismatched/cyclic/oversize/non-text/invalid-scalar rejection; diagnostic registry coverage.
- `lifecycle_path_probe.py`: **8/8 assertions**, formerly4/8; exact original deletion/directory invalidation behavior.
- New `repair_probe.py`: **69/69 assertions** for exact frame replay, affected imports/restoration/close, independent no-root packages and admission atomicity.

Total: **220/220 assertions**,73 ordinary CLI invocations and25 actual recorded stdio sessions. Current raw `*-input.bin`, `*-output.bin` and decoded JSON files retain protocol evidence. Snapshot/contract/old-evidence hashes are in this directory. Initial round1 oracle corrections remain recorded there; no expectation changes were made to the copied scripts in this round.

## Shared regressions and limits

`python3 -m unittest discover -s language/tests -v` ran **140 tests in20.378s, OK**, no skips, with normal approved loopback fixture binding. The bounded legacy command ran **122 tests in0.131s, OK**. Logs preserve existing warning output. These are supporting checks, not substitutes for independent wire/probe evidence.

No external service/provider calls, product edits, commits or unrelated audit campaign occurred. Passing these reference editor gates does not establish native execution/parity, formal proof, release readiness, every possible LSP behavior, or whole-language roadmap completion.
