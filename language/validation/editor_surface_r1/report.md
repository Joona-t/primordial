# Independent editor surface validation — 2026-10-26

**Overall PASS: VAL-F-FORMAT, VAL-F-LSP and VAL-F-DIAGNOSTICS** on the stable shared CLI/diagnostic snapshot after the accepted interop repair. This is finite reference tooling validation, not native execution, a proof of parser completeness, or whole-roadmap completion.

The actual editor_surface_r1 request, assigned assertions, guide, editor design/code registry, implementation receipt and shared CLI/parser/checker surfaces were inspected. All three ops assertions match authoritative mission copies (`contracts.json`). No product source, product test, contract, earlier validator evidence or orchestration state was changed. New programs, raw wire data, logs and stores remain under this evidence directory; outside-root fixtures used temporary directories. `snapshot.json` and `snapshot-after.json` show unchanged SHA256 values for the inspected product Python files and editor documentation throughout the audit.

## Verdicts

| Target | Verdict | Independent evidence |
|---|---|---|
| VAL-F-FORMAT | PASS | Real `fmt`, `fmt --json`, `fmt --check` and `fmt --write` execute separately. Exact manually authored golden source covers comments with trailing spaces, Unicode/hash/escaped-newline/escaped-quote string lexemes, generic record/function declarations, construction, nested lexical scopes and if/else. Additional exact fixtures cover signed division, adjacent generic `>=`/empty-list syntax and legacy grammar. Formatting twice is identical; real execution returns the same 5,3,0 and legacy artifact result before/after. Dirty check returns E_FORMAT; clean check passes. E_TYPE and E_PARSE block --write without changing invalid source. Formatting actual durable source changes identity and resumed execution rejects E_RUN_MISMATCH. |
| VAL-F-LSP | PASS | Actual Content-Length-framed JSON-RPC subprocess sessions initialize with UTF-16 and incremental-sync capabilities, open/change/close, publish and clear diagnostics, return inferred hover types, resolve an inner lexical definition, provide declared/intrinsic completions and formatting, and shut down/exit0. Both full and ranged UTF-16 edits are tested after astral characters. Imported unsaved errors publish on the open import URI; closing it restores disk source and dependent hover. Closed-import errors anchor entry at0:0 while retaining the imported source/true anchor span in data. Unsupported requests reject -32601; malformed framing/JSON/request/parameters and lifecycle errors return exact documented protocol codes. Invalid notifications log without id responses. Surrogate-splitting edits, stale versions, outside/symlink escapes, duplicate URI aliases and unsaved nonexistent overlays reject as documented. |
| VAL-F-DIAGNOSTICS | PASS | Exact schema/code/severity/module/source/scalar-span expectations are checked for E_TYPE, E_UNBOUND, E_PARSE at EOF, E_EFFECT_MISSING, E_DIV_ZERO and E_OVERFLOW. E_ENCODING and runtime E_PERMISSION retain null spans. CLI static diagnostics match LSP data field-for-field except the documented path-to-URI representation; independently computed zero-based UTF-16 ranges account for astral characters. Imported return-type mismatch agrees on the exact function-body anchor token in both views. Runtime arithmetic and host permission failures remain CLI runtime errors; static LSP produces no such execution diagnostics or effects. |

## Prerequisites and current shared checks

B-MODULES and B-SEMANTICS had passed independent foundation revalidation. Current source changes were not accepted solely from old receipts: current imported-overlay/rooted-loader behavior, changed-source durable identity, syntax/type/effect/runtime cases and the current complete regression suite were exercised here. F-FORMAT passes before its dependent F-LSP verdict.

Executed from repository root:

```
python3 -m unittest discover -s language/tests -v
PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q
```

**135 language tests passed in19.409s and122 legacy tests passed in0.111s.** No skips or failures are reported. The full language suite used the normal approved sandbox escalation for actual local loopback HTTP fixtures. The HTTP tests and existing native IR verifier tests were not skipped or replaced. The latter establish verifier regressions only, not native source execution. Logs retain existing SQLite/deprecation warnings. These implementation tests are supporting evidence; the independent CLI/protocol goldens below are the acceptance evidence.

## Independent protocol and diagnostic observations

The harness builds UTF-8 frames itself with byte-count Content-Length and parses output frames independently. It imports no product framing, formatter, diagnostic-position or expected-output helpers. Raw requests and responses are retained as `.input.bin`/`.output.bin`, with parsed `.replies.json`.

The lifecycle fixture uses an inner `let x=13` shadowing an outer x and includes two astral characters before its task callsite. Hover returns I64 at the call and local reference, and definition navigation resolves the inner binding's exact UTF-16 range. A full edit introduces `choose("bad")`, producing E_TYPE; a ranged edit replaces the argument and clears diagnostics. Close emits an empty diagnostic set. Completion contains choose,main,text_len. An unsupported request returns -32601; shutdown returns null and exit returns0 with empty stderr.

Opening/importing `maths` uses an existing disk file. An unsaved bad return creates E_TYPE on the imported URI and suppresses dependent hover because the closure does not check. Closing the import restores disk content and I64 hover. A closed bad import produces the documented entry range0:0, with true module `maths`, imported URI and one-character body-brace anchor preserved in diagnostic data. A direct CLI check confirms the same anchor.

Malformed cases include missing, nonnumeric, duplicate and oversized Content-Length, LF-only headers and truncated body: each emits -32700 and exits1. Malformed JSON within a valid frame emits -32700 but the next valid initialize/shutdown session completes. Invalid boolean request id gives -32600; preinitialize request gives -32002; repeated initialization/missing parameters give -32602; exit without shutdown returns1.

A position inside an astral surrogate pair rejects -32602 with "Position splits a UTF-16 surrogate pair". Invalid didChange notifications produce window/logMessage without response ids. A stale version specifically reports "Document version must increase". Neither changes the accepted document or its hover result. Outside-root and symlink-escaping opens log "Document escapes workspace root"; duplicate alias open logs its explicit duplicate-open rejection. Source-level symlink import and nonexistent-file overlays produce E_IMPORT; missing paths are not created.

Static diagnostic values use schema `primordial-diagnostic-1`, severity `error`, one-based scalar line/column and half-open scalar offsets. LSP maps these to zero-based UTF-16 without losing the scalar data. Runtime division/overflow sources are valid statically, so LSP publishes no runtime failure: the CLI run alone executes and reports those errors. A declared but ungranted remember similarly produces runtime E_PERMISSION with no SQLite store creation; editor checking grants no authority and performs no call.

## Preserved validator corrections

The initial harness stopped while trying to JSON-serialize empty stderr bytes. This was validator evidence logging, not a product crash: the LSP process exited0 with empty stderr. `initial-attempt/` preserves source, records, streams and fixtures before the logging correction.

The next attempt exposed overly loose whitespace assumptions in the hand-authored formatter golden: call parentheses and the empty-list bracket after the combined type-closing `>=` lexeme are tight. Expected literal strings were revised explicitly, retaining all token/comment/semantic assertions. The imported return-type error was initially expected at the returned literal, but this checker's documented anchor-token model uses the function-body opening brace. That expectation was changed to the exact brace offset and independently cross-checked against CLI/LSP correspondence. `second-attempt/` and `harness-correction.md` preserve those mismatches and their reasons. No product behavior or rejection condition was changed, and no expected output is computed by calling the production formatter.

The final evidence is **194/194 assertions passing across59 recorded subprocess invocations**. These are assertion and invocation counts, not194 distinct workflows. Prior attempts are not silently counted as clean runs.

## Evidence index and rerun

- `probe.py`, `results.json`, `commands.json`:136 final assertions over39 CLI/protocol subprocesses; exact formatting, schema/span cases, lifecycle and imports.
- `protocols.py`, `protocol-results.json`, `protocol-commands.json`:42 assertions over13 protocol sessions; framing/lifecycle/Unicode/root/alias errors.
- `supplement.py`, `supplement-results.json`, `supplement-commands.json`:16 assertions over7 subprocesses; exact imported CLI/LSP anchor agreement, malformed fmt non-write and legacy semantics.
- `fixtures/*.prm`, including `main.expected.prm`: independently authored source/format goldens.
- Wire `.input.bin`/`.output.bin`/`.replies.json`: actual UTF-8 frames and observed replies for every final session.
- `selftests.log`, `legacytests.log`: complete regression output.
- `contracts.json`, `snapshot.json`, `snapshot-after.json`: contract equality and stable product identity.
- `initial-attempt/`, `second-attempt/`, `harness-correction.md`: retained validator mistakes/corrections.

Commands from repository root:

```
python3 language/validation/editor_surface_r1/probe.py
python3 language/validation/editor_surface_r1/protocols.py
python3 language/validation/editor_surface_r1/supplement.py
```

For another clean audit, copy these harnesses into a fresh sibling validation directory so prior wire records/stores remain intact. All commands and flags, including fmt modes and LSP --root, are recorded in the corresponding command logs. No provider, external account or public action was invoked.
