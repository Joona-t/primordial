# Independent revalidation: VAL-X-SIMPLICITY (lane `simplicity_revalidation_r3`, revalidation round 3)

Date: 2026-10-31, 07:52–08:10 local, second machine (macOS arm64). Validator: Claude (Fable 5.1), independent of every
implementation lane; night round 4, phase A, concurrent with four other lanes in the same checkout. Repository
`~/Documents/primordial`, branch `claude/primordial-language-continue`, `HEAD de4712b` (the docs and simplicity repair
round 3 commit). The working tree also carried another lane's uncommitted edits (`benchmarks/run.py`,
`design/benchmarks.md`, `reports/identity_guard_r1*`, `tests/test_benchmark_identity.py`); none is a file this audit reads.
Toolchain: `~/.local/bin/python3.11` (3.11.17, `PYTHONPATH=language`) for every probe and test, Homebrew cargo/rustc 1.99.1
`--offline --locked` with `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` (warm; fresh
`compile`s of 0.6–1.1 s), Lean 4.35.0 present at the brief's path and not used. No network, no paid API, no live trial
(`PRIMORDIAL_LIVE_TRIAL` unset), no git write, no full suite, no agents. Scratch: `/private/tmp/simplicity_r3/` (22 MiB
at the end: five compiled binaries, 40 lock documents, two package copies with a symlink and a hard link); disk went from
12 GiB to 9.4 GiB free during the session (other lanes' builds), never near the 1 GiB floor.

Inputs read as claims: `validation/simplicity_revalidation_r2/report.md` (PASS; P1, P2; S1–S13; O1–O3) and
`reports/docs_simplicity_repair_3_2026-10-29.md` (P1 closed by one `rstrip()`; P2 "already closed" by the native lane's
`lock.rs`). Binding texts: `ops/contracts/VAL-X-SIMPLICITY.md`, `ops/decisions/owner-decisions-2026-10-27.md`,
`language/AGENTS.md`, `ops/guides/validation.md` (its zenith handoff line ignored as instructed), `language/ROADMAP.md`
"Keep the core small", `ops/surface-catalog.md`.

**No product-tree side effect.** Every program, lock, binary and store lives under `/private/tmp/simplicity_r3/`;
`language/primordial/native_src/target` was absent before and after; `git status` outside
`validation/simplicity_revalidation_r3/` shows only the other lane's files named above. The S13 inputs (`design/lockfile.md`,
`tests/test_native_perf.py`) were copied to scratch at 07:53:24 and read from the copies; their MD5s were unchanged at
08:02:46 (`915f70c6…`, `b621f0b5…`), so the live files and the copies were the same text throughout.

## Per-target verdict

| Target | Verdict | Basis |
|---|---|---|
| VAL-X-SIMPLICITY | **PASS** | P1 closed with the validator's own inputs: the r2 source and 24 fresh comment placements (inside lists, calls, index brackets, generic calls, match arms and patterns, record literals and declarations, union declarations, parameter lists, after `=`, after unary `-`/`!`, after binary `+`/`&&`/`-`) all render with no line ending in whitespace, every rendering is a fixed point (`fmt` again returns the same bytes, `fmt --check` on it says `changed: false`), checks, and `run`s to the value its source gives (25/25); the 20 r2 bracket forms (5 N1/N2 + 15 fresh) still pass with their spaced twins `E_FORMAT`; the eight documented sources are `changed: false` (8/8); no shipped `.prm` carries trailing whitespace. P2 closed: the rebuilt r2 corpus (README `notes.prm` locked and compiled fresh, 24 tampered `bytes` documents plus the control; the three-module package locked and compiled fresh, 7 tampered documents plus the control) gives the same code **and message** on both engines through durable `run --store --run-id --lock` and pure `run --lock`, and the reference gives the same through `check --lock` and `compile --lock`, for every document except the four whose `bytes` lies beyond u64 (2**70 ×2, 2**64, −2**63−1, and a 4000-digit integer), where both engines say `E_LOCK_INVALID` with different messages, which `design/lockfile.md` discloses; every refusal is exit 1, a JSON diagnostic on stdout, nothing on stderr, no store file, no binary, 36–47 ms on the reference; four concurrent processes (two per engine) on the 2**62 lock all refuse. Surface unchanged: the option inventory is byte-identical to r2 (`flags.json`: 17 subcommands, 20 leaf commands, 41 option names, 98 occurrences, 76 `add_argument`), 21 of 22 help texts byte-identical (the 22nd differs in three help strings' wording from another lane's commits before the repair), 154 registered codes, 0 unregistered, 16 parser productions, 15 keywords, 10 operators; the repair's diff under `primordial/` is `formatter.py` +4/−1 (one `.rstrip()` and a three-line comment) and the commit touched exactly the 16 files the receipt names. Tests: `test_editor` 16 OK, `test_lockfile` 11 OK, `test_native_perf -k Lock` 10 OK on 3.11. S13 re-examined: of the integrity checks item 2 lists, the module-entry, module-hash, module-set, entry and entry-path statements have both-engine rows; eleven checks have no row in `LockEntryParity`/`LockModuleStatements` (table below), four of them covered elsewhere (`test_durable_policy`) and three of them (symlink escape, not-a-file, inode collision) **reference-only disk statements a binary cannot make**, where the records say only one such statement exists; recorded as the new low Q1 (documentation sentence inexact, no pinning row), the same class r2 weighed as P2 and left to the owner. No scope reduction found; all required evidence present. |

Concept count, as the contract asks: **ten disclosed concept families** (`design/core-feature-records.md`, ten table rows
plus header, last changed in commit `669bb8a` (2026-10-26) per `git log`; `logs/repair_commit_and_sentences.log`). No measured
equality with Go or any other language is claimed.

## Earlier defects: closed or open

`$P` is `~/.local/bin/python3.11` with `PYTHONPATH=~/Documents/primordial/language`; every argv, exit, stdout tail,
diagnostic and timing is in the `results_*.json` named in each row.

| # | Earlier defect (r2) | Status | How checked here |
|---|---|---|---|
| P1 | Canonical rendering carried a trailing space when a comment followed a comma inside a bracket (`[[1], ` / `# one` / `[2]]`) | **closed** | `probe_p1.py` → `results_p1.json` section `P1-comments`, 25 PASS. The r2 source now renders `  let xs: List<List<I64>> = [[1],` / `  # one` / `  [2]];` (no trailing byte); `fmt` on the rendering returns the same bytes and `fmt --check` on it says `changed: false`; `check` passes; source and rendering both run to 2. The same five properties hold for 24 fresh placements (list after `[`, before `]`, after every comma; call after `(`, after `,`, before `)`; index after `[`; generic call after `(`; nested call in a list; match arm after `=>` and after the arm comma; match pattern after `,`; record literal after `{` and after `,`; record and union declarations after `,`; parameters after `,`; `let … =`; unary `-` and `!` before `(`; binary `+`, `&&`, `-` before the right operand, the last followed by a unary). Every source with an inline comment is itself `E_FORMAT` (the comment moves to its own line); that is the pre-existing layout rule, not a change. Cause and fix as the receipt states: `formatter.py:76-82` `flush()` now appends `state['current'].rstrip()` (git diff 85d69c1..de4712b). Pinned by `test_editor.FormatterTests.test_comment_after_a_comma_inside_a_bracket_leaves_no_trailing_space` (16 OK). |
| P2 | Module `bytes` bound (`0..=1 MiB`) existed on the reference only; nine i64-fitting out-of-range documents were `E_LOCK_INVALID` vs binary `paused` | **closed** | `probe_p2.py` → `results_p2.json`: 61 PASS, 6 INFO, 1 FAIL (validator fixture, below). The nine documents r2 named (2**62, 2**63, 2**63−1, 2**64−1, 2**40, 1 MiB+1, −1, −2**63 on `notes`; 1 MiB+1 on the package `data`) are now `E_LOCK_INVALID "Malformed lock entry for notes"` / `"… for data"` on **both** engines, on every path (reference durable, `check`, `compile`, pure; binary durable, pure), exit 1, no store, no binary, no stderr. The in-range wrong sizes (1 MiB, 0, true±1) are `E_LOCK_MISMATCH "Locked module notes has changed"` on both (r2: binary `paused`). Non-integers (`"123"`, `123.0`, `true`, `null`, `[n]`) are `"Malformed lock entry for notes"` on both. `lock.rs:34` `MAX_SOURCE_BYTES: i64 = 1048576` and `:125-127` `as_i64().is_some_and(|b| (0..=MAX_SOURCE_BYTES).contains(&b))` (read as the claim; the binary's behaviour is what was measured). The reference's refusal takes 36–47 ms (no allocation). `test_lockfile` 11 OK (includes `test_bytes_outside_the_source_limit_reject_without_traceback`); `test_native_perf.LockEntryParity.test_module_entry_statements_are_made_by_both_engines` OK. Remaining difference, disclosed: see O4. |
| O1–O3 | `--(x)` canonical; comment between unary and operand; `src/target` skipped by hash and staging | unchanged (observations, out of the repair's scope per the receipt) | O2's placement (`- # why` / `(x)`) is row `after_unary_minus` of `results_p1.json`: renders `  return -` / `  # why` / `  (x);`, no trailing whitespace, fixed point, value −1 on both spellings. O1 and O3 not re-probed. |
| S13 | One written list of integrity checks and one corpus fed to both engines | **re-examined**: partly done by `LockEntryParity`/`LockModuleStatements` (both engines, 1 + 4 + 8 + 1 rows); the gap table below names the checks still without a both-engine row and finding Q1 names the three the binary cannot make | `logs/s13_*`, `probe_s13.py` → `results_s13.json`, snapshot copies under scratch `s13_snapshot/` read at 07:53:24 |

## Receipt claims checked (`reports/docs_simplicity_repair_3_2026-10-29.md`, simplicity half)

| Receipt claim | Observed | Verdict |
|---|---|---|
| P1: `flush()` now `rstrip`s; before `[[1], ` with a trailing space, after `[[1],` / `# one` / `[2]];`, fixed point, checks | `git diff 85d69c1..de4712b -- language/primordial/formatter.py`: one changed line (`.rstrip()`) and three comment lines; the rendering is exactly the receipt's; fixed point; checks; value 2 (`results_p1.json` row `r2_comment_after_comma_in_nested_list`) | agrees |
| The eight documented sources unchanged, `changed: false` | 8/8 `changed: false` (`results_p1.json` section `regress`) | agrees |
| Pinned by `test_editor…leaves_no_trailing_space` (list and call brackets) | test present (`git diff` of `test_editor.py`, +12 lines); `test_editor` 16 OK on 3.11 (`logs/test_editor.py311.log`) | agrees |
| "No syntax, flag or code was added; one `rstrip()` call and a comment" | `flags.json` identical to r2; registry 154 and not in the commit; `diagnostic-codes.json` not in the commit; parser productions/keywords/operators unchanged; package diff is `formatter.py` only | agrees |
| P2 already closed by `lock.rs:34`, `:125-127`, `:181-182`; `LockEntryParity` feeds −1 and 1048577 to both engines; `LockModuleStatements` 3 tests | lines as quoted; 25 + 8 documents measured on both engines agree except the disclosed beyond-u64 class; the two tests OK (10 OK with `-k Lock`) | agrees |
| The two sentences P2 named inexact were rewritten by low 1; `design/lockfile.md` records the bound on both engines | `design/lockfile.md:241-256` (diff in `logs/repair_commit_and_sentences.log`): the rule paragraph now describes the module statement, the module-set statement, "reads no module files", and the bound "made by both engines since repair 3 of the native lane"; README compile section likewise (`logs/repair_commit_and_sentences.log` greps) | agrees |
| S13 "is what `LockEntryParity`/`LockModuleStatements` now are for the module-entry statements; the remaining reference-only statement is the on-disk existence of a module absent from the embedded closure" | true for the module-entry statements; **not the only remaining reference-only statement**: symlink escape, not-a-file and inode collision are reference-only too and have no row (Q1) | disagrees on "the remaining" |
| Files changed: 13 named items (receipt "and its folder" = 3 logs) | `git diff --stat 85d69c1..de4712b`: 16 files, exactly the named set (`logs/repair_commit_and_sentences.log`) | agrees |
| `test_editor` 16 and `test_docs` 8 OK on both interpreters; full suites 399/398/1 skipped | `test_editor` 16 OK on 3.11 here; `test_docs` and the suites not re-run (integrator's) | agrees as far as re-run |

## Inventory of the actual surface (measured; `inventory.py` → `logs/inventory.json`, `logs/flags.json`, `logs/codes.json`, `help/*.txt`; diffed against r2)

| Measure | r2 (10-27 10:50) | now (10-31 07:57) | Note |
|---|---|---|---|
| CLI subcommands / leaf commands | 17 / 20 | 17 / 20 | `flags.json` byte-identical |
| Distinct option names / occurrences / `add_argument` / without help | 41 / 98 / 76 / 1 | 41 / 98 / 76 / 1 | |
| Help texts byte-identical to r2 | — | 21 of 22 | `help/run.txt`: `--fuel`, `--max-calls`, `--max-output-bytes`, `--timeout` help strings gained "(nonnegative integer)" / "(positive, finite)"; commits `510e7db`, `f52d9eb` (`host_options.py`, another lane, before `85d69c1`); no option added or removed |
| Native binary option names / subcommands | 23 / 4 | 23 / 4 | |
| Registered diagnostic codes / unregistered | 154 / 0 | 154 / 0 | registry not touched by the repair |
| `E_*` literals Python / Rust | 138 / 92 | 138 / 94 | `E_LOCK_ENTRY`, `E_LOCK_ESCAPE` now emitted by `lock.rs` (native lane's N3–N5 repairs, before `85d69c1`); named in README+SPEC-v1+apps/README 57 → 58 |
| Parser productions / keywords / multi-char operators | 16 / 15 / 10 | 16 / 15 / 10 | no new construct |
| SPEC-v1 lines | 379 | 387 | the docs repair (lows 1, 7) |
| Python package files / lines | 36 / 7,422 | 37 / 7,819 | `host_options.py` new (other lane); `formatter.py` 222 → 225 (the repair's +3) |
| Rust native files / lines; `lock.rs` | 21 / 6,548; 91 | 21 / 6,986; 211 | native lane; not the repair |
| Stray `__main__.py.orig` | present | gone | |
| `def`s scanned / unreferenced | 407 / 2 | 429 / 2 | same two (`NoRedirect.redirect_request`, `Capabilities.admit_url`) |
| Environment/home reads | 15 lines / 8 files | 15 / 8 | same set, line numbers moved |
| Effect labels Python / Rust | 14 / 14 | 14 / 14 | identical sets |

## S13: integrity checks of `design/lockfile.md` item 2 against the both-engine corpus

Read once from the 07:53:24 snapshot (`design/lockfile.md:32-44` item 2, the 2026-10-29 sections at `:256-325`;
`tests/test_native_perf.py:380-603`). "Row" means a tampered document fed to the reference and to a binary in
`LockEntryParity` (LEP) or `LockModuleStatements` (LMS) with both answers asserted. `test_durable_policy` (TDP) rows at
`:427-443` are noted where they cover a check on both engines; `test_lockfile` is reference-only (`subprocess.run([sys.executable, '-m', 'primordial', …])`, `:43`, `:135`).

| Item 2 check (reference code, message) | Both-engine row | Demonstrated here |
|---|---|---|
| Lock over 4 MiB (`E_LOCK_INVALID` "exceeds 4 MiB") | none | not probed |
| Not valid JSON | none in LEP/LMS | P2 `bytes_5000_digits`: both "Lockfile is not valid JSON" |
| Not a JSON object | none | not probed |
| Wrong schema (`E_LOCK_SCHEMA`) | TDP `schema.lock` | — |
| Wrong semantics (`E_LOCK_SCHEMA`) | none | not probed |
| Unexpected/missing fields | none | not probed |
| `lock_hash` does not recompute | TDP `corrupt.lock` | P2 `bytes_exponent_literal`: both "Lockfile hash does not match its content" |
| No modules | none | not probed |
| Malformed entry: field set / types / `bytes` within `0..=1 MiB` | LEP `bytes-negative`, `bytes-over-limit` (integers only) | P2: 5 non-integer types and 11 integer edges agree on both; the 4 beyond-u64 values agree on code, differ on message (disclosed, O4) |
| Entry module not listed | none | not probed |
| `entry_path` text | LEP `non_text_entry_path` | — |
| Written for this entry (`E_LOCK_ENTRY`) | LEP `another_programs_lockfile` | — |
| Path safe relative (`E_LOCK_ESCAPE` "not a safe relative path") | LEP `path-escape` | — |
| Path equals the derived path (`E_LOCK_INVALID` "points at") | LEP `path-elsewhere`; LMS `sha-then-path` | — |
| File exists (`E_LOCK_MISSING` "is missing at") | LMS `phantom-absent` pins the **difference** (binary: set statement) | — |
| Resolves under the root through symlinks (`E_LOCK_ESCAPE` "escapes the package root", `lockfile.py:153-156`) | **none** | `results_s13.json` `symlink_escape`: `util.prm` replaced after lock+compile by a symlink to a byte-identical file outside the root → reference `E_LOCK_ESCAPE "Locked module util escapes the package root"` exit 1; binary `complete` 42 exit 0 |
| Is a regular file (`E_LOCK_MISSING` "is not a file", `:157-158`) | **none** | `logs/s13_not_a_file.log`: `util.prm` replaced by a directory → reference `E_LOCK_MISSING "Locked module util is not a file"`; binary `complete` 42 |
| Two entries one filesystem object (`E_LOCK_COLLISION`, `:159-162`) | **none** | `results_s13.json` `inode_collision`: `util.prm` hard-linked to `data.prm` → reference `E_LOCK_COLLISION "Locked modules data and util resolve to one file"`; binary `complete` 42 |
| Size and sha256 of each module (`E_LOCK_MISMATCH` "has changed") | LMS 4 rows | P2 in-range sizes: both engines |
| Module set equals the closure | LMS 3 rows | — |
| `closure_hash` and entry equal the lock's | TDP `other-closure.lock` | — |

Eleven checks have no LEP/LMS row; four of those are covered by TDP or are document-level cases the validator's P2 corpus
exercised on both engines this round; three (symlink escape, not-a-file, collision) are disk statements a binary cannot
make and that no test pins as a difference the way `phantom-absent` is pinned. In each, the binary runs the exact locked
bytes (its embedded sources match the lock's `sha256`), so the reference's refusal is about the file layout on disk, not
about the program; and in each the disk was altered **after** `lock` and `compile` (both `lock` and `compile --lock`
refuse these layouts up front: `test_lockfile.test_symlink_escape_rejects_even_with_identical_bytes`, reference-only).

## Fresh adversarial pass (what was tried beyond the r2 inputs)

**Formatter** (`results_p1.json`): 24 comment placements listed under P1, each with the five checks; the whole shipped
tree (`language/**/*.prm` outside `benchmarks`, `reports`, `validation`) scanned for trailing whitespace: none.
**Lock documents** (`results_p2.json`): the 24 `bytes` variants of r2 on both engines through six paths instead of two
engines × one path; a fresh binary for the package too, so the package rows are two-engine this round (r2: reference
`check` only); four concurrent refusals. **Disk statements** (`results_s13.json`, `logs/s13_not_a_file.log`): symlink,
directory and hard link planted after lock+compile.

## Findings

| # | Finding | Severity | product_defect | Where | Repair |
|---|---|---|---|---|---|
| Q1 | Three of item 2's integrity checks are reference-only and undisclosed as such: a locked module that resolves outside the root through a symlink (`E_LOCK_ESCAPE "Locked module … escapes the package root"`), one that is not a regular file (`E_LOCK_MISSING "… is not a file"`), and two entries resolving to one filesystem object (`E_LOCK_COLLISION`). A binary given the same lock after the disk is altered runs to `complete` (its embedded sources match the lock). `lock.rs:14-17` ("The one statement a binary cannot make is about the disk: a locked module outside the embedded closure…") and `design/lockfile.md:315-318` ("The one statement that stays about the disk…") count one such statement; there are four (with the pinned absent phantom). The receipt's "the remaining reference-only statement is the on-disk existence of a module absent from the embedded closure" repeats the count. Same class as r2's P2 (a design/teaching sentence that says the engines agree where they do not), lower in consequence: the binary runs the locked bytes, the layouts need write access to the package after locking, and `lock`/`compile --lock` refuse them up front. | low | **true** (documentation: one sentence in `lock.rs`'s module doc and one in `design/lockfile.md` naming the four disk statements; plus one `LockModuleStatements` row per statement pinning the difference as `test_phantom_module_absent_from_disk…` does; owner's call whether README's "reads no module files" sentence should name them, it is literally true) | `language/primordial/native_src/src/lock.rs:14-17` (native lane's file; not edited); `language/design/lockfile.md:315-318`; `language/primordial/lockfile.py:153-162` | docs + three test rows; no engine change possible or wanted |
| O4 | Beyond-u64 `bytes` (2**70, 2**64, −2**63−1): reference `E_LOCK_INVALID "Malformed lock entry for notes"`, binary `E_LOCK_INVALID "Lockfile hash does not match its content"`, as `design/lockfile.md:291-293` discloses. A 4000-digit integer is the same class with a third message on the binary, `"Lockfile is not valid JSON"` (serde refuses the number outright rather than parsing it as a float, so the hash statement never fires); the disclosure's mechanism sentence does not describe that case. Code agrees; both refuse before any effect. | info | false | `results_p2.json` rows `bytes_2pow70`, `bytes_2pow64`, `bytes_i64_min_minus_1`, `bytes_4000_digits` (+ package `data_bytes_2pow70`) | none required; a clause in the disclosure if wanted |
| V1 | Validator fixture errors, retained: `results_p2.json` `P2-pkg/control_untampered_accepted` expected `paused` for the package's durable control, but `main` has `effects []`, so both engines `complete` (the row's observed values show the accepted lock on both engines, `check` checked, `compile` compiled); `results_s13.json` `inode_collision` expected `E_LOCK_MISMATCH` for the binary in the row's expected field while the row's own note computed `complete`, which is what was observed. Neither changes a verdict. | — | false | the two rows | — |

Why PASS: the contract's obligations are met with the validator's own inputs (inventory-to-parser audit regenerated and
unchanged, ten feature records, repair trial present, concept count reported without a Go comparison), P1 and P2 are
closed as claimed, the repair added no syntax, flag or code and touched only what it names, and no scope reduction is
hidden: the one thing the receipt overstates ("the remaining reference-only statement") is a count in a design note and a
source comment, and the behaviour behind it is both safe (refusals on one side, the locked bytes on the other) and already
disclosed in kind. As r2 did for P2, I record that a strict reading of "teaching guide matches the surface" could count
Q1's sentences and leave the weighting to the owner.

## Prioritized simplification list (status only; `product_defect: false` unless the owner decides)

| # | Candidate | Status |
|---|---|---|
| S13 | One written list of integrity checks plus one malformed-lock corpus fed to both engines | **partly done** (LEP/LMS, 14 both-engine rows); gap table above; Q1 names the undisclosed remainder |
| S1, S3, S9, S6, S2/N5, S8, S4, S5, S7, S11, S12 | as in r2 | open, unchanged; not re-probed (the repair did not touch them; inventory shows the surface unchanged) |

## Tests run in this session (lane files only; the full suite belongs to the integrator)

| Command | Result | Log |
|---|---|---|
| `$P -m unittest language.tests.test_editor -v` | 16 OK (1.3 s) | `logs/test_editor.py311.log` |
| `$P -m unittest language.tests.test_lockfile -v` | 11 OK (1.5 s) | `logs/test_lockfile.py311.log` |
| `PRIMORDIAL_CARGO_TARGET_DIR=… $P -m unittest language.tests.test_native_perf -k Lock -v` | 10 OK (3.9 s, warm target; `LockEntryParity` 7 + `LockModuleStatements` 3) | `logs/test_native_perf_Lock.py311.log` |

Not run: the full suite, 3.15, `test_docs`, `test_durable_policy`, any benchmark, Lean, `cargo check` (no Rust file is
part of this repair; `lock.rs` was exercised through five fresh binaries).

## Limits

- One machine, one toolchain, about 18 minutes, five lanes sharing the checkout. The files relied on (`formatter.py`,
  `lockfile.py`, `lock.rs`, `design/lockfile.md`, `test_native_perf.py`, README, SPEC-v1) were read between 07:53 and
  08:03; the two S13 inputs were snapshotted and MD5-checked unchanged at 08:02; a later edit by the `lock_corpus` lane can
  move the S13 table without this report changing. At 08:09, after the audit, `git status` showed `design/lockfile.md` modified in the working tree and a new `tests/test_lock_corpus.py` (the `lock_corpus` lane); this report describes the 07:53:24 text, kept at scratch `s13_snapshot/`.
- Probes are finite: 25 comment placements and 20 bracket forms; 32 lock documents × 6 paths (4 reference, 2 native); 3
  disk layouts. They establish the absence of the tolerances tried, not of all tolerances. The checks marked "not probed"
  in the S13 table were not exercised on either engine this round.
- The binary has no `check` or `compile` subcommand, so those two paths are reference-only by construction; "both
  engines through four paths" therefore means six invocations per document, not eight.
- `lock.rs` was read as a claim and its lines cited for orientation; what was verified is the behaviour of binaries
  compiled from the product tree at `de4712b`. No Rust was edited or built outside `compile`.
- The inventory script is r2's unchanged (one comment line edited); its builtin-row regex still undercounts the four
  generic SPEC rows (26 vs 30, as r2 recorded); not re-counted by hand this round.
- The ledger on the Mac mini was unreachable (it does not resolve from this network); rows are queued in
  `~/.claude/data/ledger-pending.jsonl`: queued, not recorded.

## Shared record snippets

For `language/VALIDATION.md`:

> **2026-10-31 — VAL-X-SIMPLICITY revalidation round 3 (`validation/simplicity_revalidation_r3`): PASS.** P1 closed with
> the validator's own inputs: the r2 source and 24 fresh comment placements (brackets, calls, index and generic brackets,
> match arms and patterns, records, unions, parameters, after `=`, after unary and binary operators) render with no
> trailing whitespace, are fixed points of `fmt`, check and evaluate like their sources (25/25); 20 r2 bracket forms and
> 8 documented sources still canonical. P2 closed: 32 tampered-`bytes` lock documents (README program and a three-module
> package, both locked and compiled fresh) give the same code and message on both engines through durable and pure
> `run --lock`, and on the reference through `check --lock` and `compile --lock`, exit 1, no store, no binary, 36–47 ms;
> the only differences are the disclosed beyond-u64 messages. Surface unchanged by the repair (options byte-identical,
> 154 codes, grammar unchanged; `formatter.py` +4/−1 is the whole package diff; 16 files as receipted). S13 re-examined:
> 14 both-engine rows exist; new low Q1: symlink escape, not-a-file and inode collision are reference-only disk
> statements a binary runs through to `complete`, while `lock.rs` and `design/lockfile.md` say the absent phantom is
> "the one statement" about the disk; repair is two sentences and three pinning rows. `test_editor` 16, `test_lockfile`
> 11, `test_native_perf -k Lock` 10 OK on 3.11.

For `language/REMEMBRANCE.md`:

> Third revalidation of simplicity: the trailing space was one call, and it stayed gone under twenty-four comment
> positions nobody writes. The `bytes` bound is now the same sentence in two engines, and the corpus says so on both.
> What remained was again a count in a sentence: "the one statement about the disk" was four. A binary carries the
> program but not the directory, so every check that asks the directory a question is a check only the reference can
> make; name them all, and pin each as a difference, or the next validator finds the third.

For root `BUGS_AND_ITERATIONS.md`: simplicity_revalidation_r2 P1 and P2 closed (2026-10-31, revalidation r3, both with
fresh inputs on both engines); new low Q1 (`lock.rs` module doc and `design/lockfile.md` count one reference-only disk
statement; symlink escape `E_LOCK_ESCAPE`, not-a-file `E_LOCK_MISSING` and `E_LOCK_COLLISION` are three more, binary
`complete` on each; no pinning rows); O4 (4000-digit `bytes` is a third message in the disclosed beyond-u64 class).

## Evidence index

- `problib.py` — r2's harness with the scratch path changed; `fmtlib.py` — r2's `fmt_case`/`val`, verbatim.
- `probe_p1.py` → `results_p1.json` (54 rows: 53 PASS, 1 INFO), `logs/probe_p1.log`.
- `probe_p2.py` → `results_p2.json` (68 rows: 61 PASS, 6 INFO, 1 FAIL = V1), `logs/probe_p2.log`.
- `probe_s13.py` → `results_s13.json` (12 rows: 8 PASS, 3 INFO, 1 FAIL = V1), `logs/probe_s13.log`;
  `logs/s13_not_a_file.log` (shell transcript of the directory case on both engines).
- `inventory.py` → `logs/inventory.json`, `logs/flags.json`, `logs/codes.json`, `logs/dead_functions.json`,
  `logs/env_reads.json`, `logs/inventory.log`; `help/*.txt` captured 07:57 (`help/CAPTURED_AT.txt`).
- `logs/repair_commit_and_sentences.log` — `git diff --stat 85d69c1..de4712b`, the package diff, the README/SPEC/design
  sentences about the binary's lock checks, the feature-record row count.
- `logs/test_*.log`.
- Scratch (outside the repository): `/private/tmp/simplicity_r3/` — `p1/` programs and renderings; `p2/notes/` README
  program, lock, `notes-native`, 24 lock variants; `p2/pkg/` package, lock, `main-native`, 7 variants; `s13/` control,
  symlink, collision and not-a-file package copies with their binaries; `s13_snapshot/` the two S13 inputs as read at
  07:53:24. 22 MiB.
