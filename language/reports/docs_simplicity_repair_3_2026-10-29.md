# Repair round 3: docs (VAL-F-DOCS) and simplicity (VAL-X-SIMPLICITY), 2026-10-29

Solo repair by the integrator (Claude) on `claude/primordial-language-continue` after `85d69c1`, the
third and last repair round these two lanes may have (`ops/decisions/owner-decisions-2026-10-27.md`:
three repair rounds per lane). Inputs: `validation/docs_revalidation_r2/report.md` (PASS, eight lows)
and `validation/simplicity_revalidation_r2/report.md` (PASS, P1 and P2). **Not independently
validated**: no fresh-context first-use rerun and no simplicity revalidation ran after these edits.
No file under `primordial/native_src/` and no emitter changed, so the published benchmark identities
(runtime sources `8a6d503e…`) are still current and no republish was needed. No `PRIMORDIAL_LIVE_TRIAL`.

Toolchain: `~/.local/bin/python3.11` (3.11.17) for every probe, `.venv/bin/python` (3.15.2) for the
second suite run, Homebrew cargo with `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
Lean 4.35.0 at the path in `ops/lean-toolchain-receipt-second-machine.json` (present, not re-provisioned).
Probes ran from the session scratch directory and left nothing in the product tree.

## Docs: the eight lows

Each sentence below was re-derived from the reference CLI in this session before it was written, and
the behaviour is pinned in the new `tests/test_docs.py` (`FirstUseClaims`, eight tests; each test also
asserts the sentence it pins, so the text and the behaviour cannot drift apart silently).

| Low | Where | Observed in this session | What changed | Status |
|---|---|---|---|---|
| 1 "same messages" for the binary's lock checks | `README.md` compile section, `SPEC-v1.md` lock paragraph | reference: `E_LOCK_MISSING "Lockfile cannot be read: [Errno 2] No such file or directory: '…'"`; the binary's text after the prefix is Rust's OS error (validator L1; `test_durable_policy.py:443` already excludes the suffix from its parity assertion) | both sentences now say the codes and messages are shared except that after `Lockfile cannot be read: ` each engine prints its own OS error text. While there, the same two sentences still said the binary "has no module sources to hash" / "carries no module sources", which N5 (closed 2026-10-29, `lock.rs` compares each module's `bytes` and `sha256` with the embedded source) made false; both now describe the module statement, the module-set statement and that the binary reads no module files. `design/lockfile.md` carried the same stale sentence at its rule paragraph; corrected with a pointer to the N5 section | closed |
| 2 `undetermined` for a schema-1 store | `README.md` trace paragraph | `examples/remembrance.prm` run to `complete` (4 invocations) in a fresh store (`user_version` 1); `trace` without `--source`: `status: undetermined — legacy journals record no run result; pass --source to distinguish complete from interrupted`; with `--source examples/remembrance.prm`: `status: complete — every declared step has a receipt and the last is return`; a paused schema-1 run (the tracked seed fixture) still reports `paused` | one sentence naming `undetermined`, the `paused` exception and the `--source` remedy | closed |
| 3 where a scoped refusal happens | `README.md` grants paragraph | README `notes.prm`, locked; `--allow store.read` → `E_PERMISSION "Host has not granted: outbox.write, store.write"`, no store file; `--capabilities` granting all three effects on resource `other` → `E_PERMISSION "Host did not grant store.write on default"`, store file present, `trace` → `status: error`, no calls; the same run ID with `--allow store.read,store.write,outbox.write` and no `--lock` → `paused`, then `complete` | the paragraph now states both timings: effect names before the store is opened, resource scope at the first host operation after the store and run row exist, the `trace` view, and that the identity later resumes | closed |
| 4 worker at version 2 | `apps/README.md` worker section | enqueue → `Ok 0`; `worker.json` ×3 → paused, paused, complete; `version` → 2; `worker.json` (`expected: 1`) under `worker-2` → `E_VERSION_CONFLICT "Mailbox version differs from expected version"` (runtime diagnostic, exit 1); `{"queue":"jobs","expected":2}` under `worker-3` → `complete`, `Err E_MAILBOX_EMPTY` | the sentence quotes the request with `expected: 2` and names `E_VERSION_CONFLICT` as what the shipped `worker.json` produces | closed |
| 5 Lean install step | `README.md` contract paragraph | `proofs/README.md` shows `--lean /path/to/lean-4.35.0/bin/lean` but neither document said how to get there | one sentence: download the pinned archive, check its SHA-256 against the receipt, extract the `.tar.zst` with a zstd-aware `tar` (`bsdtar -xf` on macOS, GNU tar with `--use-compress-program=unzstd`), pass `<extracted directory>/bin/lean`; pointer to `proofs/README.md` | closed (the extraction commands follow `ops/lean-toolchain-receipt-second-machine.json`, "bsdtar + unzstd"; not re-executed in this session) |
| 6 `fmt` sentence vs `proofs/examples/pure_scope.prm` | `README.md` `fmt` paragraph | the six programs in the four named locations: `changed: false`; `pure_scope.prm`: `E_FORMAT`. Its bytes are recorded (`reports/proofs_r2/source-hashes.json`) and `test_contracts.py` loads it, so it is kept as is | "every shipped program that checks" → "every program in the four shipped locations that checks", plus one sentence saying the repository-only proof fixture is kept at its recorded bytes and is not canonical | closed |
| 7 `E_TYPE` at a binary operator | `SPEC-v1.md` repair guide | `copies - who` (`copies: I64`, `who: Text`) → `E_TYPE "Expected Text, received I64"` at 4:17 (the `-`); `who - copies` → `"Expected I64, received Text"` at 4:14; `checker.py:80` formats `Expected {want}, received {got}` after unifying the left operand into the right | the row gains a clause: at an operator the message names the right operand's type as expected and the left operand's as received and points at the operator; read both operands | closed (documentation; the product alternative, naming the offending operand, was not taken: a message change would move every pinned `E_TYPE` text in both engines for a low) |
| 8 setuptools 80.9+ vs a build with 79.0.1 | `README.md` install section | `pyproject.toml` `requires = ["setuptools>=80.9"]`; `packaging.setuptools_version` only probes `import setuptools` (`E_PACKAGE_TOOLCHAIN` when absent) and records the version in the receipt; the direct `build_meta` call bypasses PEP 517 front ends; the three shipped receipts under `reports/` record 84.0.0; the validator's 79.0.1 build succeeded (K2, K3) | the sentence now says which: the minimum is declared and enforced only by a PEP 517 front end; the direct call and `package` use the interpreter's setuptools and record it | closed (as a documented fact; whether `package` should enforce the declared minimum is left as it is) |

Not done, by design: no fresh-context first-use rerun (a fourth validation of this lane is the owner's call;
the round budget is spent), and `pure_scope.prm` was not reformatted.

## Simplicity: P1 and P2

**P1 (closed, product).** `primordial/formatter.py` `flush()` now `rstrip`s the line it emits. Cause as the
validator stated: the `,` branch appends its separating space before the next token is seen, and a comment
token flushes the line as is. Before: the validator's source (`[[1], # one` / `[2]]`) rendered
`  let xs: List<List<I64>> = [[1], ` with a trailing space (1 line, reproduced here before the edit). After:
`  let xs: List<List<I64>> = [[1],` / `  # one` / `  [2]];`, a fixed point of `fmt`, and the formatted
program checks. The eight documented sources (`examples/general/collections.prm`, `examples/remembrance.prm`,
the four `apps/*.prm`, the README and SPEC-v1 examples through `test_editor`) are unchanged (`changed: false`
on each; `test_shipped_sources_and_documented_examples_are_canonical` passes). Pinned by
`test_editor.FormatterTests.test_comment_after_a_comma_inside_a_bracket_leaves_no_trailing_space` (list and
call brackets, no line ends with whitespace, fixed point, the source itself is not canonical). No syntax, flag
or code was added; one `rstrip()` call and a comment.

**P2 (already closed; recorded, not edited).** The validator found on the tree of 2026-10-27 that the module
`bytes` bound (`0..=1 MiB`) existed in `lockfile.read_lock` only, so nine i64-fitting out-of-range values
were `E_LOCK_INVALID` on the reference and `paused` on a binary. Evidence that the round-3 `lock.rs` closes it:

- `primordial/native_src/src/lock.rs:34` `const MAX_SOURCE_BYTES: i64 = 1048576;` with the comment "frontend.MAX_SOURCE_BYTES: no module is larger, so a locked size outside 0..=limit describes…"; `:125-127` the entry is malformed unless `entry["bytes"].as_i64().is_some_and(|bytes| (0..=MAX_SOURCE_BYTES).contains(&bytes))`; `:181-182` each locked module's `bytes` and `sha256` are compared with the embedded source (`E_LOCK_MISMATCH "Locked module … has changed"`). Introduced by the native lane's repair 3 (`design/lockfile.md` "2026-10-29 — The binary makes every static module-entry statement", N3/N4) and N5 (`b748055`).
- `tests/test_native_perf.py` `LockEntryParity.test_module_entry_statements_are_made_by_both_engines` feeds `bytes = -1` and `bytes = 1048577` with a recomputed `lock_hash` to both engines and asserts `E_LOCK_INVALID "Malformed lock entry for one"` on each; `LockModuleStatements` (3 tests) covers the wrong-`bytes`/wrong-`sha256`/phantom/dropped shapes. Run in this session on 3.11 with Rust: 1 + 3 tests, OK (`docs_simplicity_repair_3_2026-10-29/p2-native-tests.log`).
- The two sentences P2 named as inexact (README compile section, `design/lockfile.md` rule paragraph) were the ones low 1 rewrote; `design/lockfile.md` now also records that the bound is made by both engines and where it is pinned. The validator's S13 (one written list of integrity checks plus one malformed-lock corpus fed to both engines) is what `LockEntryParity`/`LockModuleStatements` now are for the module-entry statements; the remaining reference-only statement is the on-disk existence of a module absent from the embedded closure (`test_phantom_module_absent_from_disk_is_the_remaining_native_limit`), disclosed in `design/lockfile.md`.

Observations O1–O3 of the simplicity report were not in scope and are unchanged.

## Tests

Targeted, before the suites: `test_docs` (8) and `test_editor` (16, one new) on 3.11.17 and 3.15.2, 24 OK each;
`test_native_perf.LockModuleStatements` (3) and `-k module_entry_statements` (1) on 3.11.17 with Rust, OK.

Full suites, serial, Rust and Lean present (logs beside this receipt):

| Interpreter | Result | Time | Log |
|---|---|---|---|
| Python 3.11.17 (`~/.local/bin/python3.11`) | 399 tests, 398 passed, 1 skipped (`test_provider_live`, needs `PRIMORDIAL_LIVE_TRIAL`), 0 failures | 273 s | `docs_simplicity_repair_3_2026-10-29/suite-py3.11.17.log` |
| Python 3.15.2 (`.venv`) | 399 tests, 398 passed, 1 skipped (same test), 0 failures | 278 s | `docs_simplicity_repair_3_2026-10-29/suite-py3.15.2.log` |

The nine new tests are the eight of `test_docs.FirstUseClaims` and `test_editor.FormatterTests.test_comment_after_a_comma_inside_a_bracket_leaves_no_trailing_space` (390 at `85d69c1` → 399). Serial runs, 19:51–20:01 local, Rust and the pinned Lean present, first run on each interpreter green.

## Files changed

`language/README.md`, `language/SPEC-v1.md`, `language/apps/README.md`, `language/design/lockfile.md`,
`language/primordial/formatter.py`, `language/tests/test_docs.py` (new), `language/tests/test_editor.py`,
this receipt and its folder, `language/VALIDATION.md`, `language/plan.md`, `ops/STATUS.md`, `ops/RESUME.md`,
root `BUGS_AND_ITERATIONS.md`.

## Limits

Not independently validated. The documentation sentences were checked against the reference CLI only; the
native halves of lows 1 and 3 rest on the validator's L1/G1 rows and on `test_durable_policy`, not on a binary
built in this session. The Lean extraction commands in low 5 were taken from the toolchain receipt and were
not re-executed. The Mac mini ledger was unreachable from this network; rows are queued in
`~/.claude/data/ledger-pending.jsonl` ("queued, not recorded").
