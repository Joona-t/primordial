# Independent revalidation: VAL-X-SIMPLICITY (lane `simplicity_r1`, revalidation round 2)

Date: 2026-10-27, 10:46–11:05 local, second machine (macOS arm64). Validator: Claude (Fable 5.1), independent
of every implementation lane. Repository `~/Documents/primordial`, branch `claude/primordial-language-continue`,
`HEAD 8f8b89b` with the night's uncommitted edits from every lane in the working tree (119 files changed against
`HEAD`, 192 status rows; this audit reads and exercises the tree as it stood between 10:46 and 11:05, not `HEAD`).
Toolchain: `~/.local/bin/python3.11` (3.11) for every probe, `.venv/bin/python` (3.15) for two test files, Homebrew
cargo/rustc 1.99.1 with `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`, `--offline
--locked` (three warm `compile`s of 0.7 s each). No network, no paid API, no live trial (`PRIMORDIAL_LIVE_TRIAL`
unset), no Lean, no git write, no full suite. Scratch left under `/private/tmp/simplicity_r1/reval_r2/` (21 MB: four
compiled binaries, lock variants, stores, two scratch copies of the `primordial` package). Disk went from 9 GiB to
5 GiB free during the session (another lane's build), never below the 1 GiB floor.

Inputs read as claims: `validation/simplicity_revalidation_r1/report.md` (PASS with N1–N4 `product_defect: true`,
N5–N7 observations, S1–S12) and `reports/simplicity_repair_2.md` with `reports/simplicity_repair_2/` (before/after
logs, fixtures, test logs). Binding texts: `ops/contracts/VAL-X-SIMPLICITY.md`, `ops/decisions/owner-decisions-2026-10-27.md`,
`language/AGENTS.md`, `ops/guides/validation.md`, `language/ROADMAP.md` "Keep the core small", `ops/surface-catalog.md`.

**No product-tree side effect.** The N4 reproduction needs a `target/` directory inside `native_src`; the repair lane
planted one by hand in the product tree. This validator instead copied the whole `primordial` package to scratch, planted
the generated files in the copy and ran the real `compile` with `PYTHONPATH` pointing at the copy (`resource_root()` is
`files('primordial')/native_src`, so the copy's `native_src` is the resource root; `path_remap` in the compile output
confirms it). `language/primordial/native_src/target` was absent before and after every probe (asserted in
`results_n4.json`). Nothing under `language/` outside `validation/simplicity_revalidation_r2/` was created or changed by
this session.

## Per-target verdict

| Target | Verdict | Basis |
|---|---|---|
| VAL-X-SIMPLICITY | **PASS** | All four `product_defect` findings of round 1 are closed in the tree with the validator's own inputs (table below): the formatter keeps a bracket tight after a unary operator or another opening bracket (`-(x + 1)`, `!(b && true)`, `[[1], [2, 3]]`, `[[[1]]]`, `f([1])`, `((x))`), each is a fixed point of `fmt`, its spaced twin is `E_FORMAT` and formats to the same bytes, and both spellings evaluate alike (5/5 re-run, 15/15 fresh bracket forms, 8/8 documented sources still canonical); the reference refuses a lock whose module `bytes` is outside `0..=1 MiB` as `E_LOCK_INVALID "Malformed lock entry for <name>"` in 41–76 ms with no traceback for 25 integer/non-integer edges on `run`, `check`, pure `run`, `compile --lock` (no binary written), two concurrent processes and a three-module package (140/140 expectations met), and the in-range cases stay `E_LOCK_MISMATCH`; `runtime_hash` and the staging copy share one ignore set, so a `compile` whose resource root carries `target/**/out/*.rs` succeeds and produces a byte-identical binary to one built from the clean tree (17/17). The fresh binary applies the lock rule as before (`E_LOCK_REQUIRED` / `paused` / `complete`). Inventory-to-parser audit, feature records (10 families × 4 fields, unchanged) and repair trial are present; the surface is unchanged since round 1 (help texts byte-identical, 154 codes, 0 unregistered); the repair touched exactly the eight files its receipt names, added no syntax, no code, no flag. The fresh pass found two low product defects (P1 a trailing space in one comment placement, P2 the `bytes` bound exists on the reference only, so the README's "same `E_LOCK_INVALID` checks" is now inexact) and three observations; none adds a second spelling, alias or cast, breaks a documented walkthrough or hides a scope reduction, so they are reported for repair rather than as contract failures (reasoning under Findings). |

Concept count, as the contract asks: **ten disclosed concept families** (`design/core-feature-records.md`, header plus
ten rows with the four required fields, mtime 2026-10-26 23:16, unchanged). No measured equality with Go or any other
language is claimed.

## Earlier defects: closed or open

Every reproduction below was run by this validator against the current tree; the receipt's logs were not used as
evidence. `$P` is `~/.local/bin/python3.11` with `PYTHONPATH=~/Documents/primordial/language`; every argv, exit, stdout
tail and diagnostic is in the `results_*.json` files named in each row.

| # | Earlier defect (r1) | Status | How checked here |
|---|---|---|---|
| N1 | Formatter spaced a unary operator from `(`: `-(x + 1)` → `- (x + 1)`, `!(b && true)` → `! (b && true)` | **closed** | `results_n12.json` N1: `fmt --check --json` on `return -(x + 1);` and `return !(b && true);` → `changed: false`; `fmt` returns the input bytes; the formatted text is a fixed point and checks; the spaced spellings `- (x + 1)` / `! (b && true)` → `E_FORMAT` and format to exactly the tight bytes; `run --inputs` gives the same value for both spellings (−5 / true). The receipt's sibling forms `list_concat<I64>([1], [x])`, `((x))`, `-list_len<I64>([1])` likewise (one row). |
| N2 | Nested list literals rendered `[ [1], [2, 3]]`, `[ [ [1]]]` | **closed** | `results_n12.json` N2: `[[1], [2, 3]]` and `[[[1]]]` → `changed: false`, fixed points, check; `[ [1], [2, 3]]` and `[ [ [1]]]` → `E_FORMAT` and format to the tight bytes; same values (2 / 1). |
| N3 | Reference lock verifier tracebacked on module `bytes` = 2**70 (`OverflowError`) and 2**62 (`MemoryError`) from `lockfile.py` `stream.read(bytes + 1)` | **closed** | `results_n3.json` N3 (`probe_n3.py`): README `notes.prm` locked and compiled fresh (0.7 s); 25 `bytes` variants rehashed with a correct `lock_hash` and given to `run … --store --run-id --lock` on both engines, each refusal checked for a JSON diagnostic on stdout, exit 1, nothing on stderr and no store file. Reference: 2**70, 2**64, 2**64−1, 2**63, 2**63−1, 2**62, 2**40, 1 MiB+1, −1, −2**63, −2**63−1 → `E_LOCK_INVALID "Malformed lock entry for notes"` in 45–76 ms (the 2**62 case allocated 4 GiB before); exactly 1 MiB, 0, true±1 → `E_LOCK_MISMATCH "Locked module notes has changed"` (in range, so a content mismatch, as the receipt discloses for the changed 2**40/−1 answers); `"123"`, `123.0`, `true`, `null`, `[n]` → `E_LOCK_INVALID`; `1e30` and a 4000-digit integer → `E_LOCK_INVALID "Lockfile hash does not match its content"` (the hash check fires first); a 5000-digit integer → `E_LOCK_INVALID "Lockfile is not valid JSON"` (CPython's int-string limit, caught). Same documents through `check --lock`, pure `run --lock` and `compile --lock` → same code, no binary written, before cargo. Two reference processes on the 2**62 lock at once → both `E_LOCK_INVALID`, no file, no traceback. Three-module package (`main`/`util`/`data`, the receipt's shape rebuilt): `data.bytes` 2**70, 2**62, 1 MiB+1, −1 → `E_LOCK_INVALID "Malformed lock entry for data"`; 1 MiB → `E_LOCK_MISMATCH "Locked module data has changed"`; untampered → `checked` and a durable run creates its store; every refusal leaves no `run.sqlite`. `tests/test_lockfile.py` 11 OK on 3.11 and 3.15 (includes the new bound test). The binary's answers and the resulting engine difference are finding P2. |
| N4 | `runtime_hash` counted `native_src/target/**/*.rs` that the staging `copytree` drops, so a `cargo check` run inside `native_src` broke every later `compile` with `E_NATIVE_RESOURCES` | **closed** | `results_n4.json` (`probe_n4.py`). Function level on scratch copies of `native_src`: planted `target/debug/build/{libsqlite3-sys,serde}-*/out/{bindgen,private}.rs`, `target/Cargo.toml`, `target/Cargo.lock`, `__pycache__/x.rs`, `src/__pycache__/y.rs` → digest unchanged; `copytree` with `STAGING_IGNORE` → same digest, no `target/`, no `__pycache__`; a `src/target/hidden.rs` → skipped by both (consistent; observation O3); a root file `target.rs` → counted and copied by both; a plain file named `target` → ignored by both; editing `src/lib.rs` or `Cargo.lock` → digest changes. Real CLI: a scratch copy of the `primordial` package with the planted `target/**/out/*.rs`, `PYTHONPATH` at the copy, `compile probe.prm --no-notices --json` → `compiled` (`path_remap` names the copy's `native_src`), the binary prints `7`; the same program compiled from the product tree → identical `runtime_sources_sha256`, identical `binary_sha256`, identical bytes on disk. `tests/test_native_build.py` 5 OK on 3.11 (includes the new hash test). `native_src/target` absent before and after. |
| N5 | `--inputs`+`--input-file`: reference argparse exit 2 vs binary `E_ARGUMENT "Use only one input option"` | **open, unchanged** (observation; owner/docs call, receipt: out of scope) | Re-run on the fresh binary and the reference: exit 2 "not allowed with" vs `E_ARGUMENT`, exit 1 (shell output in this session, not in a results file). |
| N6 | Both engines accept a lock whose `imports` is not a list | **open, unchanged** (observation) | `imports: "x"` rehashed → `paused` on both engines (same session). |
| N7 | Source-level lock checks are reference-only; README/SPEC-v1 disclose it | **unchanged** (disclosed) | Confirmed again by the in-range mismatch rows (reference `E_LOCK_MISMATCH`, binary `paused`); still disclosed. P2 below is a *schema-level* check that has now joined this class without being disclosed in the README. |

Earlier simplification candidates S1–S12 were not re-probed individually this round (the repair did not touch them; the
inventory below shows the surface unchanged). They stay as listed in round 1, with one addition (S13) under the list below.

## Receipt claims checked (`reports/simplicity_repair_2.md`)

| Receipt claim | Observed | Verdict |
|---|---|---|
| N1/N2 one cause, one fix; `-(x + 1)`, `!(b)`, `[[1], [2]]`, `f([1])`, `((x))` canonical fixed points; `-x`, `-f(1)`, `-xs[0]`, `!b`, `2 * -3`, `a < b`, glued `>=` unchanged | all six forms canonical; `test_editor` 15 OK on both interpreters covers the unchanged forms; fresh pass adds 15 more bracket forms | agrees |
| N3: `read_lock` refuses `bytes` outside `0..=MAX_SOURCE_BYTES` as `E_LOCK_INVALID "Malformed lock entry for <name>"` before any file is opened; 2**70/2**62/2**40/−1 all answer that; in-range wrong size still `E_LOCK_MISMATCH`; untampered verifies | confirmed for the four values and 21 more; refusal time 41–76 ms (no allocation); `MAX_SOURCE_BYTES` is the limit `__main__.py`, `frontend.py` and `trace.py` apply to sources | agrees |
| N3 disclosed behaviour change: out-of-range sizes that were `E_LOCK_MISMATCH` are now `E_LOCK_INVALID` | 2**40 and −1 → `E_LOCK_INVALID` | agrees |
| "The compiled binary already answered `E_LOCK_INVALID` for 2**70, so the engines now agree there" | true for 2**70, 2**64, −2**63−1 and every non-integer; **not** for any out-of-range value that fits i64/u64 (nine documents: reference `E_LOCK_INVALID`, binary `paused`) — the receipt's "Not fixed" paragraph discloses exactly this | agrees as qualified; recorded as P2 |
| N4: `STAGING_IGNORE = ('target', '__pycache__')` shared by `runtime_hash` (skips files whose directory path contains one of the names) and `copytree` (`ignore_patterns`) | `native_backend.py:330-344, 466`; six planted layouts behave identically on both sides | agrees |
| Files changed: three product files, three test files, two design notes, the receipt and its directory | `find -newermt 10:30 -not -newermt 10:46` under `language/` (reports/validation excluded) lists exactly those eight files | agrees |
| No new diagnostic code; registry not edited | 154 codes, sorted, valid; 0 unregistered in Python (138) or Rust (92) | agrees |
| `test_editor` 15 OK, `test_lockfile` 11 OK, `test_native_build` 5 OK on 3.11 and 3.15 | 15/11/5 OK on 3.11; 15/11 OK on 3.15 (`test_native_build` on 3.15 not repeated here) | agrees |
| First test fixture mistyped a generic and failed once; retained | the receipt says so; the final test passes; not independently reproducible from the tree | noted |
| `lock.rs` left unchanged: "no crash or wrong answer follows", native lane's file, would require rebuilding fixtures | no crash; whether a `paused` run under a lock the reference calls malformed is a "wrong answer" is the owner's call — the README sentence it contradicts is P2 | disagrees on the classification only |

## Inventory of the actual surface (measured; `logs/inventory.json`, `logs/flags.json`, `logs/codes.json`, `help/*.txt`)

| Measure | r1 (09:10) | now (10:50) | Note |
|---|---|---|---|
| CLI subcommands / leaf commands | 17 / 20 | 17 / 20 | `--help` of the top level, 17 subcommands and 4 `contract` actions byte-identical to the r1 capture (22 files) |
| Distinct option names / occurrences | 41 / 98 | 41 / 98 | |
| `add_argument` calls / without `help=` | 76 / 1 | 76 / 1 | the 1 is argparse's `--version` |
| Native binary option names / subcommands | 23 / 4 | 23 / 4 | `cli.rs` changed at 09:40 (another lane) without a new option |
| Registered diagnostic codes | 154 | 154 | sorted, valid; 57 named in README+SPEC-v1+apps/README (was 54) |
| `E_*` literals: Python / Rust distinct; unregistered | 138 / 92; 0 | 138 / 92; 0 | `E_NATIVE_UNAVAILABLE` still emitted nowhere (S7) |
| Parser methods beyond token plumbing | 16 | 16 | no new construct |
| Lexer keywords / multi-character operators | 15 / 10 | 15 / 10 | |
| SPEC-v1 builtin table rows | 30 | 30 | 13 pure (9 monomorphic + 4 generic) + 17 host operations; the inventory script's regex counts 26 because the four generic rows are now spelled `list_len<T>` etc.; counted by hand from the table |
| Effect labels, Python / Rust | 14 / 14 | 14 / 14 | identical sets |
| `general_runtime.SIGNATURES` / `checker.defaults` SPEC names | 17 / 15 | 17 / 15 | S6 unchanged |
| Python package files / lines | 36 / 7,287 | 36 / 7,422 | other lanes (input boundary, providers); `formatter.py` 220 → 222 (one line plus a two-line comment, as the receipt says) |
| Rust native files / lines | 21 / 6,521 | 21 / 6,548 | `lock.rs` 91 unchanged (mtime 08:24) |
| SPEC-v1 lines | 345 | 379 | docs changes at 10:28 by another lane; the formatter paragraph is unchanged in substance |
| `def`s scanned / unreferenced | 402 / 2 | 407 / 2 | still `interop_broker.NoRedirect.redirect_request` (urllib hook) and `capabilities.Capabilities.admit_url` |
| Environment/home reads in product code | 15 lines / 8 files | 15 / 8 | unchanged set; none reachable from a source program |
| Test hooks on the public CLI (regex) | 3 | 2 (regex) | the same three hooks exist (`migrate --fault`, `notices --native-root`, binary `--fault-config`); the r1 regex no longer matches one help string's wording |
| Catalog commands not named literally | 7 | 7 | `lsp`, `migrate`, `notices`, `package-compare`, `reconcile`, `runtime-inspect`, `store-info` (README documents each) |
| Stray file `language/primordial/__main__.py.orig` | present | present (05:39, untracked) | another lane's patch artefact; not mine to remove |

## Fresh adversarial pass

**Formatter** (`probe_n12.py` → `results_n12.json`: 25 PASS, 2 FAIL, 7 INFO; `probe_n12b.py` → `results_n12b.json`:
3 PASS, 1 FAIL, 1 INFO). One step past the repaired rule, each with its spaced twin and a value comparison:
`-(-(x))`, `!(!(b))`, `-[1, 2][0]`, `[(1), (2), -1, -2]`, `[[], []]`, `[f(1), ys[0], [3][0]]`, `f((x), !(b)) + f(-(x), b)`,
`xs[(0)] + xs[-(0)] + xs[[0][0]]`, `list_len<List<I64>>([[1], [2]])`, `[P { a: [[1]] }, P { a: [] }]`,
`id<I64>((1)) + id<List<I64>>([(2)])[0]`, `a < (b) && (a) > -(b)`, `(` after `if`/`return`/`match`/`=>` (spaced, a keyword is
not a callable), unary after `=>`, after a binary operator and after another unary (`h - -(y) * -(y)`), in list and union
arms — all canonical, fixed points, checked, the spaced twins `E_FORMAT` and re-rendered to the same bytes, same values.
The two FAIL rows in `results_n12.json` are **validator fixture errors**: they used integer patterns in `match`
(`0 => …`, `_ => …`), which the grammar does not have (`E_PARSE "Expected identifier"` on both spellings); retained,
re-asked with list/union patterns in `probe_n12b.py` and PASS. Observations: `--(x)` is canonical as written (two unary
minuses, SPEC-v1 does not describe it; O1); a comment between a unary operator and its operand renders as `-` / `# why` /
`(x)` on three lines (parses, fixed point; O2); a comment between nested list elements renders with a **trailing space**
after the comma (P1). The eight documented sources r1 verified (README `notes.prm`, SPEC-v1 example, `collections.prm`,
`remembrance.prm`, four `apps/*.prm`) are still `changed: false`; the four `benchmarks/workloads/*.prm` are still
`E_FORMAT` (S12, benchmarks lane). `fmt --json`'s `source` equals plain `fmt` output.

**Lock documents on both engines** (`probe_n3.py` → `results_n3.json`: 140 PASS, 13 INFO, 0 FAIL). Listed under N3
above. The thirteen INFO rows are the twelve predicted engine differences (reference `E_LOCK_INVALID`/`E_LOCK_MISMATCH`
vs binary `paused` for every integer value that fits i64/u64) and the docs observation; none was unexpected given the two
files' stated rules, and they are weighed as P2.

**Staging hash** (`probe_n4.py` → `results_n4.json`: 17 PASS, 1 INFO). Listed under N4 above. Observation O3: a `.rs`
under `native_src/src/target/` is neither hashed nor staged, so a `mod` that referenced it would fail only at cargo time
inside the stage; consistent on both sides, never fails `E_NATIVE_RESOURCES`.

## Findings

| # | Finding | Severity | product_defect | Where |
|---|---|---|---|---|
| P1 | The canonical rendering carries trailing whitespace when a comment follows a comma inside a list (or call/index) bracket: `let xs: List<List<I64>> = [[1], # one\n[2]];` formats to `  let xs: List<List<I64>> = [[1], ` (trailing space) / `  # one` / `  [2]];`, and that text is a fixed point `fmt --check` demands. Cause: the `,` branch appends `' '` to the current line (`formatter.py:163`) and the comment branch flushes the line as is (`flush()` at `:117`, `:76-79` does not `rstrip`). Elsewhere trailing whitespace is `E_FORMAT` and removed (r1). One construct with a layout the documents' "one canonical layout" does not intend; no shipped source contains the form. Repair: `rstrip()` in `flush()` (one call). | low | **true** (`primordial/formatter.py`; a `test_editor.py` case with a comment after a comma in a list) | `language/primordial/formatter.py:76-79,117,163` |
| P2 | The `bytes` bound added to `read_lock` exists in the reference only: nine rehashed documents whose module `bytes` fits i64/u64 but not `0..=1 MiB` (2**62, 2**63, 2**63−1, 2**64−1, 2**40, 1 MiB+1, −1, −2**63; also 1 MiB+1 in the package) are `E_LOCK_INVALID "Malformed lock entry for notes"` on the reference and `paused` (integrity passed) on the fresh binary. README §"Compile a general program…" (lines 361–362) says the binary "verifies the lockfile's integrity (the reference's `E_LOCK_MISSING`, `E_LOCK_INVALID` and `E_LOCK_SCHEMA` checks, same messages)", and `design/lockfile.md` (lines 208–210) says it "runs the integrity checks of `lockfile.read_lock` … module entries"; both sentences were true before the repair and are now inexact for one `E_LOCK_INVALID` check that needs no module sources (the bound is a constant, so the "binary has no sources" disclosure does not cover it). The receipt discloses the gap and names the two-line `lock.rs` repair. One malformed document, two outcomes by engine, one of them documented as impossible. | low | **true** (either `native_src/src/lock.rs` `bytes <= 1_048_576` with a parity row in `tests/test_durable_policy.py`/`test_native_durable.py`, or a qualifying clause in README and `design/lockfile.md`; the owner picks which — the native lane owns `lock.rs`) | `language/primordial/native_src/src/lock.rs:76`; `language/README.md:361-362`; `language/design/lockfile.md:208-210` |
| O1 | `--(x)` (two unary minuses before a parenthesis) is canonical as written and SPEC-v1's layout paragraph does not mention repeated unary operators; the parser accepts `--0` and `--(x)`. Observation; one spelling exists. | info | false | `formatter.py:195-198` |
| O2 | A comment between a unary operator and its operand (`- # why` newline `(x)`) renders the operator alone on a line; parses to the same program, fixed point. Observation; nobody writes it. | info | false | `formatter.py:116-122` |
| O3 | `runtime_hash` and the staging copy both skip any directory named `target` or `__pycache__` at any depth, including `native_src/src/target/`; a real source placed there would be dropped silently and fail only in cargo inside the stage. Consistent on both sides; recorded so a future `src/target` module is not a surprise. | info | false | `native_backend.py:330-344` |

Why PASS despite P1 and P2: the contract's obligations are that the inventory and teaching guide match the parser and
public surface, that each core addition carries its four-field record, that there is one syntax/error path with no
convenience alias, cast or macro, and that the evidence (inventory-to-parser audit, feature records, repair trial, concept
count) is present without undisclosed scope reduction. The round-1 defects are closed with the validator's own inputs,
every documented source and example is canonical, the surface is unchanged and fully documented, and the repair touched
nothing but what it names. P1 is a one-character layout quirk reachable only through a comment placement no document
uses; P2 is an engine difference on a malformed artifact that the receipt discloses and that the README's sentence predates
— a teaching-guide/surface mismatch of one sentence, the same class r1 recorded for N1 and left to the owner's weighting.
A strict reading of "teaching guide matches the surface" could count P2 against the README sentence; I record that reading
here and leave the weighting to the owner, as round 1 did.

## Prioritized simplification list (not contract defects; `product_defect: false` unless the owner decides)

| # | Candidate | Status |
|---|---|---|
| S13 (new) | The lock entry schema is stated twice (`lockfile.read_lock`, `lock.rs::verify_lock`) and drifted once within a day (P2). One written list of integrity checks in `design/lockfile.md` item 2 plus a parity test that feeds one corpus of malformed lock documents to both engines (the `both()` helper of `probe_n3.py` is that corpus) would make a future drift a test failure rather than a validator finding. | new, low |
| S1 | Four read-only store views (`inspect`, `runtime-inspect`, `trace`, `store-info`) | open, unchanged |
| S3 | `--json` means indentation (most commands), text-vs-JSON (`trace`), no-op (binary) | open, unchanged |
| S9 | Two grammars, two IR formats, two Rust checkers for v0.1/general | open, disclosed legacy |
| S6 | `checker.defaults` repeats 15 of 30 intrinsic signatures beside `general_runtime.SIGNATURES`, `durable.rs`, `verify.rs` | open, consistent today |
| S2 / N5 | Two grant paths and two input paths; the input pair's refusal differs by engine (exit 2 vs `E_ARGUMENT`) | open, unchanged |
| S8 | Provider executable: `PATH` lookup (reference) vs `--provider-executable` (binary) | open, documented |
| S4 | Test hooks on the public surface (`migrate --fault`, `notices --native-root`, binary `--fault-config`) | open, documented as test-only |
| S5 | `--stop-after` on the shared `run` parser, legal for v0.1 only | open |
| S7 | `E_NATIVE_UNAVAILABLE` registered, never emitted; `Capabilities.admit_url` unreferenced | open |
| S11 | Glued `>=` after a generic close kept as written (SPEC-v1 discloses) | open, low |
| S12 | `benchmarks/workloads/*.prm` not in canonical layout (goldens depend on their bytes) | open, benchmarks lane |

## Tests run in this session (lane-relevant files only; the full suite belongs to the integrator)

| Command | Result | Log |
|---|---|---|
| `$P -m unittest language.tests.test_editor` | 15 OK (2.2 s) | `logs/test_editor.py311.log` |
| `.venv/bin/python -m unittest language.tests.test_editor` | 15 OK | `logs/test_editor.py315.log` |
| `$P -m unittest language.tests.test_lockfile` | 11 OK | `logs/test_lockfile.py311.log` |
| `.venv/bin/python -m unittest language.tests.test_lockfile` | 11 OK | `logs/test_lockfile.py315.log` |
| `PRIMORDIAL_CARGO_TARGET_DIR=… $P -m unittest language.tests.test_native_build` | 5 OK (34 s, compiles two binaries) | `logs/test_native_build.py311.log` |
| `PRIMORDIAL_CARGO_TARGET_DIR=… $P -m unittest language.tests.test_durable_policy` | 6 OK (12 s; r1 had 5 — another lane added `test_rejected_arguments_leave_no_store_on_either_engine`) | `logs/test_durable_policy.py311.log` |

Not run: the full suite, any benchmark, `test_general_core` (not touched by this repair; r1 ran it), `test_native_build`
on 3.15, the live provider test, Lean, `cargo check` (no Rust file changed since r1's clean check; `lock.rs` mtime 08:24,
`cli.rs`/`durable.rs` 09:40 belong to another lane and were exercised through the fresh binary).

## Limits

- One machine, one toolchain, about 20 minutes; the working tree held every lane's uncommitted edits. The files I relied
  on (`formatter.py`, `lockfile.py`, `native_backend.py`, `lock.rs`, `cli.rs`, README, SPEC-v1, both design notes) did not
  change between 10:39 and 11:05 by mtime; a later edit can move any row here without this report changing.
- Probes are finite: 23 formatter programs (×2 spellings), 25 lock documents on two engines plus 6 on a package, 8 staging
  layouts, one concurrent pair. They establish the absence of the tolerances tried, not of all tolerances. The dead-function
  scan is textual. S1–S12 were not re-probed individually.
- N4 was exercised through the real `compile` on a scratch copy of the package, not on the product tree; the copy is
  byte-identical (same `runtime_sources_sha256`, same binary bytes), but the product tree itself was never polluted in
  this session. The repair's own in-tree reproduction is the receipt's claim.
- N5 and N6 were re-run by hand in the shell (outputs quoted above), not through a results file.
- Native agreement was checked on the lock documents and the lock rule only; VAL-C-PARITY owns full parity. Interruption
  (SIGKILL mid-run) was not attempted: these runs finish in milliseconds and the durable lane owns crash probes.
- The inventory script is r1's unchanged; its builtin-row regex undercounts the four generic rows now spelled with `<T>`
  (26 vs 30); the 30 is counted by hand from the SPEC-v1 table and recorded here.

## Shared record snippets

For `language/VALIDATION.md`:

> **2026-10-27 — VAL-X-SIMPLICITY revalidation round 2 (`validation/simplicity_revalidation_r2`): PASS.** N1–N4 of
> round 1 closed with the validator's own inputs: brackets after unary operators and other brackets are tight fixed points
> (5 re-run + 15 fresh forms, spaced twins `E_FORMAT`, same values); `read_lock` refuses `bytes` outside `0..=1 MiB` as
> `E_LOCK_INVALID` in ≤76 ms with no traceback for 25 edges across `run`/`check`/`compile --lock`/concurrency and a
> three-module package; `runtime_hash` and staging share one ignore set — a `compile` from a resource root carrying
> `target/**/out/*.rs` succeeds with a byte-identical binary (exercised on a scratch copy of the package, product tree
> untouched). Surface unchanged: 17/20/41/98, help texts byte-identical, 154 codes, 0 unregistered, 10 concept families.
> Two new lows for repair: a trailing space in the canonical rendering when a comment follows a comma inside a list
> (`formatter.py` `flush()`), and the `bytes` bound exists on the reference only (nine i64-fitting out-of-range documents
> are `E_LOCK_INVALID` vs binary `paused`; README "same `E_LOCK_INVALID` checks" now inexact; receipt disclosed it).

For `language/REMEMBRANCE.md`:

> Second revalidation of simplicity: the repair held under the documents' forms and under twenty bracket shapes they never
> show. What remained sat at the seams again — a comma that promised a space to a token that never came because a comment
> arrived first, and a schema check added to one engine while the sentence saying "same checks" stayed in the README. When
> two engines state one rule in two files, the sentence that says they agree is itself a claim to test. And a validator can
> reproduce a resource-root bug without touching the resource root: copy the package, point the interpreter at the copy.

For root `BUGS_AND_ITERATIONS.md`: simplicity_revalidation_r1 N1–N4 closed (2026-10-27, revalidation r2); new low P1
(`formatter.py` trailing space before a comment after a comma) and P2 (`lock.rs` lacks the `bytes` bound; README/design
"same checks" sentence inexact); S13 (one lock-schema corpus for both engines) added to the simplification list.

## Evidence index

- `problib.py` — shared harness (r1's with the scratch path changed); `fmtlib.py` — `fmt_case`/`val` lifted verbatim
  from `probe_n12.py` so the retry could reuse them.
- `probe_n12.py` → `results_n12.json` (34 rows: 25 PASS, 2 FAIL [validator fixture errors, retained], 7 INFO),
  `logs/probe_n12.log`; `probe_n12b.py` → `results_n12b.json` (5 rows: 3 PASS, 1 FAIL = P1, 1 INFO), `logs/probe_n12b.log`.
- `probe_n3.py` → `results_n3.json` (153 rows: 140 PASS, 13 INFO; every argv, exit, stdout tail, diagnostic, seconds),
  `logs/probe_n3.log`.
- `probe_n4.py` → `results_n4.json` (18 rows: 17 PASS, 1 INFO), `logs/probe_n4.log`.
- `inventory.py` → `logs/inventory.json`, `logs/flags.json`, `logs/codes.json`, `logs/dead_functions.json`,
  `logs/env_reads.json`, `logs/inventory.log`.
- `help/*.txt` — `--help` of the top level, every subcommand and every `contract` action (captured 10:48; byte-identical
  to r1's capture).
- `logs/test_*.log`, `logs/tests-driver.log`.
- Scratch (outside the repository): `/private/tmp/simplicity_r1/reval_r2/` — `n12/`, `n12b/` formatter programs and their
  formatted and spaced twins; `n3/notes/` README program, lock, `notes-native` binary, 25 lock variants, `in.json`,
  `imports_x.lock`, `st/` stores; `n3/pkg/` three-module package; `n4/` scratch copies of `native_src` and of the
  `primordial` package (`pkgcopy`, `pkgcopy2`) with planted `target/` files, `out_copy`, `out_real`, `out_copy2` binaries.
