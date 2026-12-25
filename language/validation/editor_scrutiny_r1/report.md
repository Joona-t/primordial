# Independent editor scrutiny r1 — 2026-10-26

**Overall FAIL.** VAL-F-FORMAT and VAL-F-DIAGNOSTICS pass the bounded audit; VAL-F-LSP fails because an invalid open overlay disables checking/help for unrelated valid documents. The failure is reproduced both on initial didOpen and after ordinary filesystem changes to a previously valid open file.

The exact actual request, three contracts, their prerequisites, validation guide and shared-wave coordination note were read. Mission and ops contract copies match (`contracts.json`). No product, implementation tests, prior validation evidence, contracts or runtime state was edited. All 25 inspected product/specification files remained byte-identical (`snapshot-before.json`, `snapshot-after.json`, `verification.json`).

## Per-target verdicts

| Target | Verdict | Evidence |
|---|---|---|
| VAL-F-FORMAT | PASS | Actual CLI exact golden output, stdout/JSON/check/write modes, idempotence, file mode preservation, malformed input rejection without writes, independent original-lexeme/comment scanner and evaluate-before/after corpus. Includes legacy and general syntax, imports, nested generics and contextual >= splitting, strings/escapes/non-BMP text, comment boundaries, conditional/list/Outcome expressions. Formatting changes source identity and old durable replay rejects E_RUN_MISMATCH without store changes. MODULES prerequisite was independently accepted at r2; current import/root/overlay checks and full regressions confirm affected integration. |
| VAL-F-LSP | FAIL | Real raw framed stdio sessions otherwise pass initialize/initialized/open/full-change/ranged-change/close/hover/shutdown/exit, errors clearing, imported overlays, UTF-16 diagnostics, invalid surrogate and stale-version rejection, unsupported requests and malformed framing. However finding L1 below corrupts unrelated checking/help when a missing/directory overlay enters or remains in the open-document table. FORMAT prerequisite passes, but LSP behavior does not. |
| VAL-F-DIAGNOSTICS | PASS | Independent actual CLI syntax/type/effect/runtime/authority/UTF-8 fixtures assert stable schema/code/severity/source/span fields and exact scalar anchors. Non-BMP call-argument error matches CLI and LSP data, with independently computed UTF-16 range. Locationless permission/encoding errors retain span=null. Direct static Diagnostic/fail literal codes are all present in the documented registry. SEMANTICS prerequisite had independent r2 acceptance; current core/runtime regression and exact source/runtime diagnostics were rerun. L1's wrong-document publication is retained as a blocking LSP integration defect, not excused by serializer success. |

## L1 — Invalid overlay poisons unrelated documents

Relevant implementation:

- `language/primordial/lsp.py:90–100`: checked_path resolves/root-checks but does not require an existing regular file; overlays returns every open document.
- `lsp.py:246–252`: didOpen inserts the document into the table before checker/loader admission.
- `lsp.py:102–109`: refresh clears every checked program, then checks each entry using the entire global overlay mapping.
- `language/primordial/general/checker.py:184` onward: the rooted loader correctly rejects any missing/non-file overlay key, even one unrelated to the current entry's import closure.

### Exact initial-admission reproduction

1. Start `PYTHONPATH=language python3 -m primordial lsp --root <temporary-root>`.
2. initialize; didOpen an existing valid main module importing an existing valid dep module.
3. hover over `dep::value` returns `I64`; diagnostics are empty.
4. didOpen an in-root nonexistent `absent.prm` with otherwise valid source. Repeat separately using the root directory URI as the document.
5. The server retains the invalid overlay. It publishes E_IMPORT on the **valid main document**, then hover on the same previously working expression returns null.

Expected under the documented existing-file model: reject the invalid document admission and leave the valid document checked/usable. This does not request support for creating unsaved files. Root escapes, symlink escapes and duplicate aliases were separately observed rejecting without harming valid hover.

Exact framed requests/replies and decoded data are in `admission-missing-{input,output}.bin`, `admission-missing.json`, and corresponding `admission-directory` files. The four failed independent assertions are preserved in `lsp-checks.json`.

### Related normal filesystem lifecycle reproduction

Two interactive sessions begin with **two existing, valid, unrelated files** open. `main.prm` is:

```
module main; task main()->I64 effects[]{return 17;}
```

After initial hover returns I64, the fixture deletes the other open file. In a separate session it deletes that file and creates a directory at its old path. A normal didChange on main triggers refresh:

- main receives E_IMPORT (`Missing or escaping overlay module` / `Overlay module must be an existing file`), anchored at0:0 with source=main and span=null;
- main's hover becomes null;
- didClose on the invalid other document restores main's hover to I64.

Raw interactive input/output, exact mutation timing, response sequence and process exits are preserved in `lifecycle-delete*`, `lifecycle-directory*` and `lifecycle-path-checks.json`. Both processes exit normally with no stderr. Four further failed assertions cover the collateral diagnostic and hover loss.

This distinguishes initial admission from invalidation of a previously valid file. Fixing didOpen alone is insufficient. Invalidated documents should not invalidate unrelated checked roots; a module whose actual import has disappeared may properly report the missing import. No product repair was made by this validator.

## Passing independent observations

### Formatter

The exact whitespace golden includes a non-BMP heading and a trailing comment with two preserved spaces. --check emits E_FORMAT and does not write; --write preserves mode0640 and installs exact canonical source; a second check reports unchanged. Eight expression families preserve independently expected values. Six separately authored token-boundary comment cases preserve token/comment sequence, canonical idempotence and result9. A module importing a generic function still returns27 and does not rewrite the imported file. Legacy execution before/after formatting produces the same stored artifact ID/body in separate fresh databases.

Invalid syntax, type and effect source returns the expected checker code through fmt --write and leaves file bytes unchanged. Formatting a completed durable general source causes E_RUN_MISMATCH on the original run and leaves the store hash unchanged. Source hashes are not claimed formatting-invariant.

### LSP, diagnostics and rooted loader

Seventeen current actual stdio subprocess sessions preserve raw framing. Requests use UTF-8 Content-Length, including source with two non-BMP characters. Ordinary lifecycle produces diagnostics empty/error/empty/empty and typed hover before/after repair, null hover while the module closure is invalid. An attempted edit splitting a surrogate pair is logged and does not advance version; the subsequent correct four-UTF16-unit replacement succeeds; stale version is rejected.

An open imported buffer with a type error publishes on the import URI and invalidates its dependant's typed help. Closing it restores disk-backed checking/help without writing disk. A closed bad import is reported at entry0:0 while diagnostic data retains its resolved source URI and real anchor span. Legacy sources receive open/change/repair/close diagnostics.

Unsupported request returns -32601; malformed JSON -32700; preinitialize request -32002; malformed request -32600; invalid params -32602. Duplicate/invalid/oversized/truncated Content-Length and LF-only headers return framed -32700 then exit1. Exit without shutdown returns1. Normal shutdown/exit returns0 with no stderr.

Direct actual loader probes verify unsaved imported source returns13 while disk version returns7; closure identity differs and disk hashes remain unchanged. Missing/directory/outside/symlink/duplicate-identity/mismatched-module/cyclic/oversized/non-text/invalid-scalar overlays reject their exact documented errors. These show that loader rejection is sound and L1 is the editor integration/state-isolation failure.

Diagnostic goldens assert `primordial-diagnostic-1`, unchanged code/message/line/column compatibility fields, additive severity/module/source/span, half-open Unicode-scalar offsets, exact EOF and operator/argument anchor ranges. Runtime division/overflow and host denial are distinguished. The registry audit found no missing direct static Diagnostic/fail codes; dynamic codes and full semantic soundness are not inferred from this static scan.

## Evidence, regressions and honest limits

- `cli_probe.py`, `cli-results.json`, `cli-checks.json`: **73 actual CLI invocations; 91 assertions pass**.
- `lsp_probe.py`, raw sessions and `lsp-checks.json`: **37 assertions; 33 pass, 4 fail on L1**.
- `loader_probe.py`, `loader-checks.json`, `code-registry-audit.json`: **15 assertions pass**.
- `lifecycle_path_probe.py` and corresponding raw sessions/checks: **8 assertions; 4 pass, 4 fail on L1**.
- Total current bounded corpus: **151 assertions, 143 pass and 8 fail**, all eight failures demonstrating one material isolation defect in four ordinary scenarios.
- `selftests.log`: **135 tests passed in18.660s**, no skips; required normal loopback escalation allowed local HTTP fixtures. This is supporting evidence and did not detect L1.
- `legacy.log`: **122 tests passed in0.106s**, existing deprecation output retained.
- `initial-observations/` and `oracle-corrections.md` preserve initial probe assumptions: function return-type errors anchor the opening body token, not necessarily the returned literal; macOS file URI identity resolves /var to /private/var. Those three mismatches were corrected as oracle errors, without product edits or hiding any real L1 failure. A wrong-call-argument fixture now provides an unambiguous exact Unicode literal anchor.

No external service/provider was called. Typed help uses actual checking, not source execution. This audit does not claim native execution, proof, release readiness, full LSP feature coverage beyond the advertised bounded surface, or whole-language completion.
