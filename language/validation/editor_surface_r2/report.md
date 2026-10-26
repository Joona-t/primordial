# Independent editor surface revalidation 2 — 2026-10-26

**Overall PASS: VAL-F-FORMAT, VAL-F-LSP and VAL-F-DIAGNOSTICS**, including the previously missed L1 document-isolation interaction. This accepts the bounded reference editor contracts only; it does not establish native execution, formal completeness or whole-roadmap completion.

The actual r2 assignment, all three current contracts/prerequisites, validation guide, editor design, L1 scrutiny report and targetless repair receipt were read. All ops contract copies match the authoritative mission files (`contracts.json`). Product Python files and editor design/registry stayed byte-identical throughout this audit (`snapshot.json`, `snapshot-after.json`). No product, implementation test, contract, prior evidence or orchestration state was edited. New evidence is confined to this directory and temporary outside-root fixtures.

The previous editor_surface_r1 PASS omitted the interaction between an invalid overlay and another open document. It is preserved as an incomplete interaction audit; editor_scrutiny_r1's L1 FAIL remains authoritative historical evidence. This round exercises that interaction directly through actual long-lived stdio processes and filesystem mutations after acknowledged responses.

## Per-target verdicts

| Target | Verdict | Current independent evidence |
|---|---|---|
| VAL-F-FORMAT | PASS | All prior exact manually authored format goldens rerun through public stdout/JSON/check/write CLI and documentFormatting. General comments, Unicode/escaped strings, generic records/functions, nested scopes, signed arithmetic, adjacent generic >=/empty list and legacy source retain exact token/comment expectations. Twice-format idempotence and execution before/after pass. E_TYPE/E_PARSE prevent writes; E_FORMAT identifies dirty source; formatted durable source rejects old-run resume with E_RUN_MISMATCH. Formatting a valid package also succeeds while another package is open with no explicit workspace root. B-MODULES prerequisite remains supported by current import/root and source-identity probes plus complete current regressions. |
| VAL-F-LSP | PASS | Original lifecycle/framing/Unicode/help/error corpus rerun. New independent interactive sessions show missing/directory didOpen rejected before shared state changes: unrelated imported main keeps I64 hover, no collateral diagnostics, and later valid open at version1 succeeds. After an admitted dependency is deleted/replaced by a directory, unrelated roots remain clean/helpful, the invalidated document gets E_IMPORT, and real importers still fail. Restoring the path reactivates retained unsaved content even when disk has an incompatible return type; closing the overlay exposes that disk type error. Closing after invalidation succeeds and leaves genuine missing-import errors intact. No-root independent packages, format selection, size/invalid-scalar/version admission and change atomicity pass. F-FORMAT passes. |
| VAL-F-DIAGNOSTICS | PASS | Original CLI/static-LSP schema/code/module/source/span correspondence reruns unchanged, including astral UTF-16 ranges, scalar anchor offsets, EOF, type/effect/runtime/encoding/permission cases and imported-source anchors. Runtime effects are not executed by LSP. New isolation checks verify diagnostic ownership: unrelated documents never receive another path's failure; invalidated own document has E_IMPORT; true missing imports have E_IMPORT; a true disk-directory import has documented E_HOST_IO consistently in CLI and LSP, with null source span. Exact notification reasons for size, invalid Unicode and version rejection are retained and checked. B-SEMANTICS prerequisite is exercised by current source/runtime probes and the complete shared regression suite. |

## Exact L1 interactions

Eight new independently authored interactive sessions run actual `primordial lsp` processes. The client implements framing and response parsing without importing product protocol or position helpers. Requests are read through their matching response before any filesystem mutation; action records bind each mutation to the number of already observed messages. Full input/output frames, decoded messages, PIDs, commands and exits are retained.

1. **Initial missing path and directory, separately.** An existing valid main importing an existing valid dep first returns I64 hover. didOpen then targets an in-root missing `.prm` path or directory. It logs `Document must be an existing regular file`, emits no collateral publishDiagnostics and leaves main's hover I64. Creating/replacing that path with a real file permits valid open version1, proving the rejection did not reserve URI/version state.
2. **Later deletion and directory replacement, separately.** Unrelated `other`, real importer `main`, and dependency `dep` are open. After acknowledged I64 help, dep is deleted or replaced with a directory. A normal didChange on other triggers refresh. Other has empty diagnostics/I64 help; dep has E_IMPORT/no usable overlay; main fails its actual import and loses typed help. The importer receives E_IMPORT for missing source and E_HOST_IO for an on-disk directory. Neither is suppressed to manufacture isolation.
3. **Restore and close semantics.** Dep's retained unsaved buffer returns I64. Its path is restored with disk source returning Text. Refresh restores the I64 overlay and clean importer without overwriting disk. Closing dep then exposes disk Text and the importing I64 task gets E_TYPE/no hover. Restoring compatible disk source restores importer help on refresh. A second open/delete/close cycle proves close succeeds for an invalidated URI, clears its own diagnostic and leaves the true missing-import error in place while unrelated help survives.
4. **No explicit root.** Two separate package directories each open a same-named valid main module. Both retain clean checking/help; documentFormatting on one returns the exact canonical golden. Deleting the other package's open source gives only that document E_IMPORT. The first package remains clean/helpful after refresh.
5. **Size, Unicode and version admission, separately.** A >1MiB source, an unpaired surrogate and a boolean version are rejected on initial open without affecting an unrelated valid document or occupying the candidate's URI/version. Subsequent valid version1 opens work. Invalid changes preserve accepted content/version; a valid version2 change still succeeds. Exact logged messages distinguish `Document exceeds 1 MiB`, UTF-8 `surrogates not allowed`, duplicate/invalid admission and `Document version must increase`. No accepted buffer is written to disk.

There is no claim of filesystem watching: explicit open/change/close messages trigger every observed refresh. The fixture does not infer an atomic filesystem snapshot against arbitrary concurrent filesystem mutations.

## Original F-target evidence rerun

The copied final r1 harnesses run in this new directory with fresh fixtures and stores. The only changed protocol expectation reflects the repair: didOpen for a nonexistent path is now rejected with a log and no admitted diagnostic publication; it is not treated as an open buffer with E_IMPORT. Its lack of collateral effects is separately asserted in the interactive sessions above. Old r1 scripts, outputs and failures remain unchanged.

The **195 rerun assertions all pass**:136 core formatter/diagnostic/lifecycle/import checks,43 protocol/error checks,16 supplemental imported-anchor/malformed-write/legacy checks. The same independent expected canonical source is retained from the resolved r1 golden; no product formatter is called to calculate an oracle. Cases cover full/ranged change, diagnostic clearing, inner lexical definition, completion, hover, stdout and formatting response, malformed JSON/headers/truncation, unsupported/preinitialize/invalid requests, surrogate splitting, stale versions, rooted/symlink/alias rejection and orderly shutdown.

## Preserved precise-code oracle correction

The first new interactive run matched **112 of113 assertions**. Its single mismatch was the expected code for a *real importing program* whose disk dependency became a directory: the oracle assumed E_IMPORT but observed E_HOST_IO. This did not affect the required isolation/rejection outcome: unrelated documents were clean, the invalidated document itself reported E_IMPORT, and the importer correctly had no help.

Inspection confirms the unchanged strict disk loader attempts to open that directory, raising IsADirectoryError, which the documented host error serializer maps to E_HOST_IO. This repair did not alter the loader. A separate current CLI check confirms the exact E_HOST_IO/null-span result, and a fresh complete directory lifecycle checks **20/20 assertions** with that precise expectation. `isolation-checks.json` retains the original mismatch; `oracle-note.md`, `directory-cli-confirmation.json` and `directory-confirmation/` retain the rationale and fresh evidence. No expected success, isolation property or actual importer rejection was weakened to any-error acceptance. Three exact payload-message checks also pass.

## Current regressions and prerequisite support

Executed from repository root on the same stable snapshot:

```
python3 -m unittest discover -s language/tests -v
PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q
```

**140 language tests passed in19.595s;122 legacy tests passed in0.117s.** No skips or failures are reported. Normal approved sandbox escalation enabled actual local loopback HTTP fixtures; none was skipped or mocked. Existing native IR checker tests ran, which does not mean native source execution was validated. Complete logs retain existing SQLite/deprecation warnings.

Independent core foundation gates had already accepted B-MODULES/B-SEMANTICS; current imported-overlay/strict-root tests, exact source identity rejection and diagnostic source/runtime cases reexercise their affected integration here. Regression receipts supplement, rather than replace, the current independent editor corpus. Every assigned target and prerequisite is accounted for.

## Evidence and reproduction

- `probe.py`, `results.json`, `commands.json`:136 passing assertions.
- `protocols.py`, `protocol-results.json`, `protocol-commands.json`:43 passing assertions, with changed missing-open expectation explicitly limited to admission.
- `supplement.py`, `supplement-results.json`, `supplement-commands.json`:16 passing assertions.
- `isolation.py`, `isolation-checks.json`, `isolation-processes.json`, `<scenario>-input/output.bin`, `<scenario>-messages/actions.json`: eight interactive sessions and retained112/113 initial comparisons.
- `isolation_confirmation.py`, `directory-confirmation/`: fresh20-check directory lifecycle, all pass.
- `directory-cli-confirmation.json`, `payload-exact-diagnostics.json`, `oracle-note.md`: exact code and notification checks, with preserved oracle rationale.
- `fixtures/`, exact `.expected.prm` and audit-local stores: current source/golden/input artifacts.
- `selftests.log`, `legacytests.log`, `contracts.json`, `snapshot.json`, `snapshot-after.json`: complete regression/contract/snapshot evidence.

The accepted corpus uses **69 recorded public CLI/stdio processes**, excluding shared selftest subprocesses:59 repeated original-surface processes,8 new interactive isolation processes,1 fresh directory-confirmation process and1 direct CLI confirmation. Counts are evidence inventory, not a completeness theorem.

Run from repository root with fresh evidence directory paths:

```
python3 language/validation/editor_surface_r2/probe.py
python3 language/validation/editor_surface_r2/protocols.py
python3 language/validation/editor_surface_r2/supplement.py
python3 language/validation/editor_surface_r2/isolation.py
python3 language/validation/editor_surface_r2/isolation_confirmation.py
```

Preserve this audit directory; several fixture-directory creations intentionally require fresh paths. Copy harnesses into a new sibling validation directory for another run. The original113-comparison script intentionally retains its single documented directory-code mismatch for transparency; acceptance uses the exact-code confirmation instead. No provider, external account or public action was used.
