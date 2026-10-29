# Independent revalidation: VAL-X-SIMPLICITY (lane `simplicity_r1`, revalidation round 1)

Date: 2026-10-27, 08:45–09:20 local, second machine (macOS arm64). Validator: Claude (Fable 5.1),
independent of every implementation lane. Repository `~/Documents/primordial`, branch
`claude/primordial-language-continue`, `HEAD 8f8b89b` with the night's uncommitted edits from every lane
in the working tree (58 modified files under `language/primordial`, docs and tests; this audit reads and
exercises the tree as it stood between 08:45 and 09:20, not `HEAD`). Toolchain: `~/.local/bin/python3.11`
(3.11.17) for every probe, `.venv/bin/python` (3.15.1) for two test files, Homebrew cargo/rustc 1.99.1 with
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`, `--offline --locked`.
No network, no paid API, no live trial (`PRIMORDIAL_LIVE_TRIAL` unset), no Lean needed, no git write, no
full suite. Scratch left under `/private/tmp/simplicity_r1/reval_r1/` (146 MB: three compiled binaries,
one notice bundle, stores, lock variants, a cargo-check target). Disk stayed above 12 GiB free.

Inputs read as claims: `validation/simplicity_r1/report.md` (the FAIL with F1–F8 and S1–S10) and
`reports/simplicity_repair_1.md` with its `reports/simplicity_repair_1/` logs. Binding texts:
`ops/contracts/VAL-X-SIMPLICITY.md`, `ops/decisions/owner-decisions-2026-10-27.md`, `language/AGENTS.md`,
`ops/guides/validation.md`, `language/ROADMAP.md` "Keep the core small", `ops/surface-catalog.md`.

**One product-tree side effect, disclosed.** The first run of `probe_g.py` executed `cargo check` from
`language/primordial/native_src` without `CARGO_TARGET_DIR`, which created the git-ignored directory
`language/primordial/native_src/target/` (my artefact, 09:04). I removed that directory at 09:12 and re-ran
the check with `CARGO_TARGET_DIR` under scratch. Nothing else under `language/` outside
`validation/simplicity_revalidation_r1/` and the ignored `language/out/simplicity_reval_r1/` was created or
changed by this session. The incident exposed a product defect (N4 below).

## Per-target verdict

| Target | Verdict | Basis |
|---|---|---|
| VAL-X-SIMPLICITY | **PASS** | All eight earlier defects are closed in the tree (table below): the README durable walkthrough, all eight `apps/README.md` commands and the SPEC-v1 repair rows run as written on the reference (39/39 probes); SPEC-v1's own inventory example checks, runs (7) and is canonical; the compiled binary applies the lock rule with the reference's codes and messages on every documented path and on fourteen tampered or malformed lock documents (52/52, one disclosed path-level difference); `compile --no-notices` works; every binary option and every CLI argument is documented with help; the six shipped sources are fixed points of `fmt` and each equals `fmt` of its `HEAD` version; the eleven trailing-comma sites, leading zeros and the block-bodied arm behave as SPEC-v1 now states (33/33). Inventory-to-parser audit, feature records (10 rows × 4 fields) and repair trial are present; concept count stays at ten families with no Go claim. The fresh adversarial pass found four low-severity product defects at the formatter, lockfile-reader and build-staging edges (N1–N4), none of which adds a second syntax, alias or cast, breaks a documented walkthrough or hides a scope reduction; they are reported for repair rather than as contract failures, with the reasoning under Findings. |

Concept count, as the contract asks: **ten disclosed concept families** (`design/core-feature-records.md`,
10 rows × 4 required fields, unchanged); the repair added no syntax (the block-bodied arm existed and is now
documented) and removed two tolerances. No measured equality with Go or any other language is claimed.

## Earlier defects: closed or open

Every reproduction below was run by this validator against the current tree; the receipt's logs were not
used as evidence. `$P` is `~/.local/bin/python3.11` with `PYTHONPATH=~/Documents/primordial/language`;
probes and argv are in `results_f.json` (section F1–F8) and `logs/probe_f.log`.

| # | Earlier defect (r1) | Status | How checked here |
|---|---|---|---|
| F1 | Teaching guide contradicted the `--lock` rule (README walkthrough, apps/README, SPEC-v1 `E_HOST_REQUIRED` row → `E_LOCK_REQUIRED`) | **closed** | README `notes.prm` block extracted verbatim; `lock notes.prm` → `created`, entry `notes`; the documented `run … --lock primordial.lock --json` → `paused` (exit 0), again → `complete`, a third time **without** `--lock` → `complete` with the identical `Receipt`; second run id without lock → `E_LOCK_REQUIRED`; fresh store without lock → `E_LOCK_REQUIRED` and the directory stays empty; without grants → exactly `E_PERMISSION "Host has not granted: outbox.write, store.read, store.write"` and no file; editing `notes.prm` → `E_LOCK_MISMATCH "Locked module notes has changed"`; `lock --update` → `updated`; then `paused`. SPEC-v1 row: `run --entry persist` without store → `E_HOST_REQUIRED`; the row's repair (store, run id, grants, `--lock`) → `paused`; an `E_LOCK_REQUIRED` row exists. `E_LOCK_REQUIRED` is named in README, SPEC-v1 and apps/README. apps/README: all 8 `python3 -m primordial` commands (2 `lock --output`, indexer, 3 inventory, 2 worker) parsed from the file and run with `language/out/` → `language/out/simplicity_reval_r1/` (ignored dir, so as not to touch another lane's stores): locks `created`; indexer `complete` without store or lock; inventory add `paused` then `complete` with `Snapshot {key: warehouse, stock: 12, version: 1, operation: add}`; reserve `paused`/`complete` with stock 7 version 2; read `paused` (first invocation); worker enqueue `complete` (0); worker `paused`, `paused`, `complete` with `WorkReceipt`; the same inventory command without `--lock` → `E_LOCK_REQUIRED`, no store; the documented `E_LOCK_EXISTS` for a second lock at the default path reproduced in a copy of `apps/`. |
| F2 | SPEC-v1 inventory example refused (`Missing` reserved) | **closed** | Fenced block starting `module example;` extracted with a regex, `utilities.prm` stub beside it: `check --root` → `checked`; `run --inputs '{"input":[7,8]}'` → 7; `fmt --check` → `changed: false`; the block says `Absent(Text)`; the `Missing` spelling still → `E_DUPLICATE` as SPEC-v1 line 23 says. |
| F3 | Engines diverged on minting without `--lock` | **closed** | `compile notes.prm --output notes-native --no-notices --json` (0.7 s warm). Binary, fresh store, new id, no lock → `E_LOCK_REQUIRED` with the reference's message word for word, `native/` empty; with `--lock primordial.lock` → `paused` (exit 0); resume without lock → `complete`; the reference replays that store → `complete` with the same `Receipt`; second id without lock → `E_LOCK_REQUIRED`; the reference mints `ref-1` and the binary resumes it → `complete`; `--run-id 'bad id'` → `E_RUN_ID` and `--fuel 0` → `E_BUDGET` before the policy, no file. Eight tampered documents on both engines (other closure rehashed → `E_LOCK_MISMATCH`; module hash edited without rehash → `E_LOCK_INVALID`; wrong schema → `E_LOCK_SCHEMA`; extra field rehashed, empty `modules`, `bytes` as string, non-object → `E_LOCK_INVALID`): same code **and** message on seven; the eighth (a second entry on the same path, rehashed) is `E_LOCK_COLLISION` on the reference and `E_LOCK_MISMATCH` on the binary, a path-level check the binary cannot make (README/SPEC-v1 say it has no sources). Absent lock → `E_LOCK_MISSING` both (OS text differs, as disclosed); empty file → `E_LOCK_INVALID` both; a directory → `E_LOCK_MISSING` both; a symlink to the lock → `paused` both; 4 MiB + 17 bytes → `E_LOCK_INVALID "Lockfile exceeds 4 MiB"` both; no store created by any refusal. Binary `runtime-inspect --lock` → `E_ARGUMENT`; reference → argparse exit 2. `compile --lock` with the tampered lock → `E_LOCK_MISMATCH`, no binary written. `tests/test_durable_policy.py` holds `test_native_binary_enforces_the_lock_policy_like_the_reference` (the non-enforcement test is gone); 5/5 on 3.11 (`logs/test_durable_policy.py311.log`). |
| F4 | `compile --no-notices` not accepted | **closed** | `compile … --no-notices --json` → `compiled`, `"notices": null`, no `notes-native.notices/`; the default compile writes `notes-native-2.notices/`. |
| F5 | Binary options undocumented | **closed** | 23 `"--…"` names in `cli.rs`; every one appears in README §"Compile a general program…"; `--root` and `--stop-after` are named there as reference-only; the binary accepts `--child-grants`, `--fault-config`, `--provider-executable`, `--timing` (no "Unknown option") and refuses `--root` with exactly `E_ARGUMENT "Unknown or incomplete option --root"`. |
| F6 | `reconcile`/`contract` undocumented; 40 arguments without help | **closed** | `primordial reconcile`, `contract approve`, `contract check`, `contract init-authority` (line-wrapped in README), `contract prove`, `primordial fmt`, `--address`, `--approval-name`, `--authority-dir`, `--epoch`, `--lean`, `--spec` each appear in README (public document); `grep add_argument *.py \| grep -v help=` → 1 (`--version`, argparse's own action); `primordial --help` describes all 17 subcommands. |
| F7 | Every shipped `.prm` failed `fmt --check` | **closed** | `fmt --check --json` → `changed: false` on `examples/general/collections.prm`, `apps/{apputil,indexer,inventory,worker}.prm` (`--root language/apps`), `examples/remembrance.prm`, the README `notes.prm` and the SPEC-v1 example; `fmt FILE` output equals each file byte for byte (fixed point). Independently: `fmt` of each file's **`HEAD` version** (`git show HEAD:…` into scratch) equals the working-tree file byte for byte for all five rewritten sources, so the rewrite changed layout only (80→110, 161→218, 65→86, 69→82, 17→24 lines). The four `benchmarks/workloads/*.prm` still fail `fmt --check` (receipt discloses; benchmarks lane with its goldens). |
| F8 | Tolerated spellings (trailing commas at 6/11 sites, leading zeros, undocumented block arm) | **closed** | All eleven trailing-comma sites plus a twelfth (union constructor arguments) → `E_PARSE`; `007`, `-007`, `00`, `-00`, `0123456789`, `00000000000000000001` → `E_PARSE "Integer literal has a leading zero"`; `0`, `-0`, `10 - 1`, I64 max accepted, I64 max + 1 → `E_OVERFLOW`; `parse_i64("007")` → `Err` at run time (SPEC-v1 says the same rule applies to text), `"0"`, `"-0"`, `"12"` → 0, 0, 12; the block-bodied arm evaluates (2), is canonical under `fmt`, and SPEC-v1 names both the arm form and the trailing-comma rule. |

Earlier simplification candidates S1–S10 (not defects) revisited: S1 four read-only store views (`inspect`,
`runtime-inspect`, `trace`, `store-info`) **unchanged**; S2 two grant paths and two input paths **unchanged**
(both engines agree: `E_CONFIG` for `--allow`+`--capabilities`, `E_ARGUMENT "Provide both --store and
--run-id…"` for a lone `--store`/`--run-id`); S3 `--json` still means indentation on `check` (plain output is
already JSON), text-vs-JSON on `trace`, no-op on the binary (byte-identical output confirmed) **unchanged**;
S4 test hooks `migrate --fault`, `notices --native-root`, binary `--fault-config` **unchanged, now documented
as test-only** (receipt); S5 `--stop-after` still on the shared `run` parser **unchanged**; S6
`checker.defaults` still repeats 15 of the 30 SPEC-table names beside `general_runtime.SIGNATURES` (17 host
operations) **unchanged**; S7 `E_NATIVE_UNAVAILABLE` still registered and emitted nowhere,
`Capabilities.admit_url` still unreferenced **unchanged**; S8 `PATH` lookup vs `--provider-executable`
**unchanged** (README now explains it); S9 two grammars/two IR formats/two Rust checkers **unchanged**; S10
help text **closed** (1 of 76 without help, argparse's `--version`).

## Receipt claims checked

| Receipt claim | Observed | Verdict |
|---|---|---|
| F1, F2, F4 already closed by other lanes | confirmed as above | agrees |
| Binary refuses a new identity without `--lock` "before any file", same text as the reference | `E_LOCK_REQUIRED`, byte-identical message, directory empty after each refusal (also under two concurrent lock-less processes) | agrees |
| Four tampered locks refused "with one code each and, except the OS-error text, one message" | 7 of 8 tamper classes one code and one message; the path-collision class differs by code (disclosed category) | agrees, with the one noted difference |
| `fmt --check` passes on six shipped files and both documented examples; `tests/test_editor.py` keeps it so | all eight `changed: false`; `test_editor` 15 OK on 3.11 and 3.15 | agrees |
| Rewritten apps: "no token changed" | `fmt(HEAD version) == working tree` for all five files, and `fmt` enforces lexeme identity (`E_FORMAT_INTERNAL` otherwise) | agrees |
| Trailing commas refused at all eleven sites; leading zeros refused; `test_general_core` 34 tests with one pre-existing `nested=True` error | 12 sites refused; 34 tests, errors=1 (`E_LIMIT "Source nesting exceeds 256"`, `test_depth_bound_reached_before_host_stack (nested=True)`) on 3.11 and 3.15 | agrees |
| Every `add_argument` has help except `--version`; README documents binary options, `reconcile`, `contract`, `fmt`, `--epoch` | confirmed by grep and by running the binary with each option | agrees |
| "No new diagnostic code; registry 154, sorted, valid" | 154 codes, sorted, valid JSON; the 5 `E_LOCK_*` codes in `lock.rs` registered; 0 unregistered codes in Python (138) or Rust (92) | agrees |
| `cargo check --offline --locked` clean | `--all-targets`, 0 warnings, exit 0 (`logs/cargo-check.log`) | agrees |
| `test_durable_policy` 5/5 | 5 OK on 3.11 (compiles two fixture binaries, 5.5 s) | agrees |
| Not fixed: glued `>=`, `E_LOCK_MISSING` OS text, workloads layout, `.orig` file, test hooks | each observed as described (`glued_ge_kept`, `absent_lock_*`, `fmt_check_workload_*`, `stray_orig_file`, inventory hooks) | agrees |

## Inventory of the actual surface (measured; `logs/inventory.json`, `logs/flags.json`, `logs/codes.json`)

| Measure | r1 (05:40) | now (09:10) | Note |
|---|---|---|---|
| CLI subcommands / leaf commands | 17 / 20 | 17 / 20 | `contract` has 4 actions |
| Distinct option names / occurrences | 40 / 97 | 41 / 98 | +`--no-notices` on `compile` |
| `add_argument` calls / without `help=` | 76 / 40 | 76 / 1 | the 1 is argparse's `--version` |
| Native binary option names / subcommands | 22 / 4 | 23 / 4 | +`--lock`; run, runtime-inspect, inspect, reconcile |
| Registered diagnostic codes | 154 | 154 | 127 runtime-or-host, 12 type, 6 effect, 5 syntax, 2 format, 2 module; sorted |
| `E_*` literals: Python / Rust distinct; unregistered | 138 / 86; 0 | 138 / 92; 0 | Rust gained the 5 lock codes (+1); `E_NATIVE_UNAVAILABLE` still emitted nowhere |
| Codes named in README+SPEC-v1+apps/README | 43 | 54 | |
| Parser methods beyond token plumbing | 11 | 16 | the repair factored `member`, `param`, `field`, `arm`; `integer` and `effect` are now methods; no new construct |
| Lexer keywords / multi-character operators | 15 / 10 | 15 / 10 | |
| SPEC-v1 builtin table rows | 30 | 30 | 7 monomorphic + 4 generic pure builtins, 2 `State` helpers, 17 host operations; `general_runtime.SIGNATURES` 17, `durable.rs::signature` 17, `verify.rs` names all 30 |
| Effect labels, Python / Rust | 14 / 14 | 14 / 14 | identical sets |
| Python package files / lines | 36 / 6,962 | 36 / 7,287 | general core 789→806, CLI registration 468→484, `formatter.py` 220 (rewritten) |
| Rust native files / lines | 20 / 6,356 | 21 / 6,521 | +`lock.rs` 91 lines; legacy `native/checker.rs` 177 unchanged |
| SPEC-v1 lines | 284 | 345 | lock rule, layout, one-spelling rules |
| `def`s scanned / unreferenced anywhere under `language/` (195 files, reports and validation excluded) | 381 / 2 | 402 / 2 | `interop_broker.NoRedirect.redirect_request` (urllib hook), `capabilities.Capabilities.admit_url` |
| Environment/home reads in product code | 8 files | 15 lines in 8 files | `PRIMORDIAL_CARGO_TARGET_DIR`, `CARGO_HOME`/home remap, `LEAN_PATH`/`LEAN_SRC_PATH` removal, `PYTHONPATH`/`PYTHONHOME` removal, the provider allowlist (`providers.py`/`process.rs`), `capabilities.rs`/`foreign.rs`/`http.rs` (`std::env` for the broker); none reachable from a source program; unchanged from r1 |
| Test hooks on the public surface | 3 | 3 | `migrate --fault`, `notices --native-root`, binary `--fault-config`; documented as test-only |
| Catalog (`ops/surface-catalog.md`) vs commands | 7 commands not named literally | 7 | `lsp` (catalog: "LSP stdio"), `migrate`, `notices`, `package-compare`, `reconcile` (catalog: "reconciliation"), `runtime-inspect`, `store-info`; the catalog's "have documented commands" sentence is now true for every one (README) |

Stray file: `language/primordial/__main__.py.orig` (another lane's patch artefact, named in the receipt) is
still present and untracked. Not mine to remove.

## Fresh adversarial pass (`probe_g.py`, `probe_g2.py` → `results_g.json`, `results_g2.json`)

Formatter (34 PASS, 4 FAIL, 1 INFO): spaced comparison vs tight generic call (`a < b`, `id<I64>(1)`,
`1 < 2 && 2 > 1`), nested generic type `List<List<I64>>` and `list_len<List<I64>>`, a comparison written
tight and a generic written spaced both re-rendered, glued `>=` kept as SPEC-v1 discloses, real `>=`,
unary `-` before literal/name/call/index, `!` before name/call, parenthesised binary, strings containing
`{ # ; < >`, Unicode text, comments at every level (kept where they stood), `record Empty {}`, nullary
constructor arms, CRLF/tabs/trailing whitespace/no or two final newlines/missing blank lines/one-line
`if … else` all `E_FORMAT` and re-rendered; empty file `E_PARSE`, invalid UTF-8 `E_ENCODING`, missing file
`E_HOST_IO`, `--check --write` exit 2, `--write` then `--write` → `changed` true then false, `--write` on a
parse error leaves the bytes untouched, a formatted program evaluates to the same value (41) with a new
closure hash. Every formatted output was a fixed point and checked. The four failures are N1/N2 below.

Parser (27 PASS after the retry; 1 environmental FAIL explained under N4): `[,]`, `[1,,2]`, `[,1]`,
`R { a: 1,, b: 2 }`, `match … {}` (`E_EXHAUSTIVE`), a single arm with a trailing comma, `effects
[store.read,, store.write]`, `- 007`, `0 0`, `1.5`, `0x10`, `0b1`, `1e3`, `1_000`, `+1`,
`09223372036854775807`, a block arm without `return` or with two, a block as a plain expression → all
refused with `E_PARSE` (or the named code); `[]`, `f()`, `effects []`, `- 0`, `--0`,
`-9223372036854775808`, nested `if` inside a block arm → accepted; a program using every accepted form
compiled and gave 1 on both engines.

Lock documents on both engines (47 PASS, 7 INFO, 4 FAIL = N3): whitespace/key-order variants → `paused`
both (hash is over canonical form); `semantics` wrong → `E_LOCK_SCHEMA` both; `bytes` as float or bool →
`E_LOCK_INVALID` both; NaN → `E_LOCK_INVALID` both (messages differ: Python's `json` parses NaN, serde does
not); UTF-8 BOM → `E_LOCK_INVALID "Lockfile is not valid JSON"` both; duplicate JSON key → both accept
(last value wins in both parsers); `imports: "x"` (not a list) → both accept (the field is not
type-checked in either engine; observation N6); exactly 4 MiB → `paused` both, 4 MiB + 1 → `E_LOCK_INVALID`
both; `compile --lock` refuses a tampered lock before cargo. Source-level checks only the reference can make
(and README/SPEC-v1 say so): `entry_path` edited and rehashed → reference `E_LOCK_ENTRY`, binary `paused`;
module `bytes` or `sha256` edited and rehashed, or `bytes: -1` → reference `E_LOCK_MISMATCH "Locked module
notes has changed"`, binary `paused`.

Concurrency (4 PASS): two binaries, binary+reference and two references minting the same new identity at
once with the lock → one process `paused` and the other `complete` (it resumed past the first's
checkpoint), no panic or traceback, and a later resume on either engine gives the same `Receipt`; two
lock-less binaries on a fresh store → both `E_LOCK_REQUIRED`, no file.

Duplicated configuration paths across engines (8 PASS, 3 INFO): `--allow`+`--capabilities` → `E_CONFIG`
with one message on both; `--store` without `--run-id` and the reverse → `E_ARGUMENT` with one message on
both; `--lock` on a pure run → `complete` both; capabilities file + input file → `paused` both; `--json` on
the binary is a byte-level no-op; unknown option → argparse exit 2 vs `E_ARGUMENT` (README discloses);
`--inputs`+`--input-file` → argparse "not allowed with" exit 2 vs binary `E_ARGUMENT "Use only one input
option"` (same class, not named for this pair; N5).

## Findings

| # | Finding | Severity | product_defect | Where |
|---|---|---|---|---|
| N1 | The formatter spaces a unary operator from an opening parenthesis: `-(x + 1)` → `- (x + 1)`, `!(b && true)` → `! (b && true)` (`fmt --check` on the tight spelling is `E_FORMAT`). SPEC-v1's formatter paragraph says unary `-`/`!` are tight, and `-x`, `-f(1)`, `-xs[0]`, `!b` are. Root cause: `formatter.py` line 171 decides `(`/`[` spacing from `callable_end()`/`operand_end()` only and never consults the `previous['unary']` flag that `tight_left` honours. The teaching guide and the surface disagree on one spacing rule for one construct; no shipped source or document example contains the form. | low | **true** (`primordial/formatter.py`; `tests/test_editor.py` should cover `-(`, `!(`) | `language/primordial/formatter.py:171` |
| N2 | Nested list literals render asymmetrically: `[[1], [2, 3]]` → `[ [1], [2, 3]]`, `[[[1]]]` → `[ [ [1]]]`. Same root cause as N1 (`[` after `[` is not an operand end, so the inner bracket gets a leading space while `]` is always tight). Canonical form is unique but is one nobody would write; SPEC-v1 describes brackets as tight. | low | **true** (`primordial/formatter.py`) | `language/primordial/formatter.py:171` |
| N3 | The reference lock verifier crashes with a Python traceback on a lockfile whose module `bytes` is a huge integer with a recomputed `lock_hash`: `2**70` → `OverflowError: cannot fit 'int' into an index-sized integer`, `2**62` → `MemoryError`, both from `lockfile.py:158 stream.read(entry['bytes'] + 1)`; exit 1, no JSON diagnostic. The binary answers `E_LOCK_INVALID` (2^70) or passes integrity (2^62, no sources to read). `2**40` and `-1` are handled (`E_LOCK_MISMATCH`). One malformed input, two error paths, one of them uncontrolled; the surface catalog asks for stable diagnostics on invalid artifacts. Repair: bound `bytes` (e.g. `0 <= bytes <= MAX_SOURCE_BYTES`) in `read_lock`'s entry check, or read `min(bytes, limit) + 1`. | low | **true** (`primordial/lockfile.py`; a test in `tests/test_lockfile.py`) | `language/primordial/lockfile.py:158` |
| N4 | `native_backend.runtime_hash()` hashes every `*.rs` under the resource root recursively, while the staging `copytree` ignores `target/`. A `target/` directory inside `native_src` (what plain `cargo check`/`cargo build` run from that directory creates; git-ignored) holds generated `.rs` files (`build/*/out/bindgen.rs`, `private.rs`), so every later `compile` fails `E_NATIVE_RESOURCES "Native runtime resources could not be staged intact"` until the directory is deleted; the message blames the resources. Reproduced in this session by accident (`probe_g.py` first run, 09:04) and confirmed by a retry (`probe_g2.py`) after removal. Repair: apply the same ignore set in `runtime_hash` (or hash only `src/**/*.rs`, `Cargo.toml`, `Cargo.lock`). | low | **true** (`primordial/native_backend.py:285`) | `language/primordial/native_backend.py:285-289` |
| N5 | `--inputs` with `--input-file`: reference argparse usage error (exit 2, text) vs binary `E_ARGUMENT "Use only one input option"` (exit 1, JSON). Same class as the unknown-option difference the README discloses, but README names only the unknown-option case. Observation; one line in the README or an `E_CONFIG` on the reference would close it. | low | false (owner/docs call; disclosed class) | `language/primordial/runtime_cli.py` mutually exclusive group; `cli.rs:304` |
| N6 | Both engines accept a lock whose `imports` field is not a list (`"x"`), and both accept a duplicate JSON key (last value wins). They agree, so no divergence; the schema is looser than `lock_from_program` writes. Observation. | info | false | `lockfile.py:111`, `lock.rs` module entry check |
| N7 | Source-level lock checks (`entry_path`, per-module `bytes`/`sha256`, path collision) are made by the reference only; the binary verifies integrity and the closure hash. README and SPEC-v1 state this limit; recorded here so a native-parity validator does not count the five divergent probes as defects. | info | false (disclosed) | README §Compile; SPEC-v1 lock paragraph |

Why PASS despite N1–N4: the contract's obligations are that the inventory and teaching guide match the parser
and public surface, that each core addition carries its four-field record, that there is one syntax/error
path with no convenience alias, cast or macro, and that the evidence (inventory-to-parser audit, feature
records, repair trial, concept count) is present without undisclosed scope reduction. Every documented
walkthrough and repair row runs as written, both engines agree on every documented error path, 39
undocumented or doubled spellings were refused, and the evidence is complete. N1/N2 are a spacing choice
inside the single canonical layout (both spellings parse to the same program; only one passes `fmt
--check`), N3 is a robustness hole on a pathological lock, N4 a build-staging check that over-counts; none
adds a way to say one thing twice or breaks a reader's path through the documents. A strict reading of
"teaching guide matches the surface" could count N1 against the SPEC-v1 sentence "tight … unary `-`/`!`";
I record that reading here and leave the weighting to the owner.

## Prioritized simplification list (not contract defects; `product_defect: false` unless the owner decides)

| # | Candidate | Status |
|---|---|---|
| S1 | Four read-only store views (`inspect`, `runtime-inspect`, `trace`, `store-info`); `runtime-inspect` and `trace --json` give one run's journal in two JSON shapes | open, unchanged |
| S3 | `--json` means indentation (17 commands always print JSON), text-vs-JSON (`trace`), no-op (binary) | open, unchanged |
| S9 | Two grammars, two IR formats, two Rust checkers for v0.1/general; `verify` sniffs the first byte | open, disclosed legacy |
| S6 | `checker.defaults` repeats 15 of 30 intrinsic signatures beside `general_runtime.SIGNATURES`, `durable.rs::signature` and `verify.rs` | open, consistent today |
| S2 | Two grant paths and two input paths; N5 shows the input pair's refusal differs by engine | open; a one-line README disclosure or `E_CONFIG` would align it |
| S8 | Provider executable: `PATH` lookup (reference) vs `--provider-executable` (binary) | open, now documented |
| S4 | Test hooks on the public surface (`migrate --fault`, `notices --native-root`, binary `--fault-config`) | open, now documented as test-only |
| S5 | `--stop-after` on the shared `run` parser, legal for v0.1 only | open |
| S7 | `E_NATIVE_UNAVAILABLE` registered, never emitted; `Capabilities.admit_url` unreferenced | open |
| S11 (new) | Glued `>=` after a generic close is the one spelling `fmt` keeps as written (SPEC-v1 discloses); the parser splits the token (`parser.py:110`) while the formatter must not; a lexer rule (`>` followed by `=` inside a type context) would remove the exception | new, low |
| S12 (new) | `benchmarks/workloads/*.prm` are the only shipped sources not in canonical layout (goldens depend on their closure hashes) | new, benchmarks lane with goldens |

## Tests run in this session (lane-relevant files only; the full suite belongs to the integrator)

| Command | Result | Log |
|---|---|---|
| `$P -m unittest language.tests.test_editor` | 15 OK (1.4 s) | `logs/test_editor.py311.log` |
| `.venv/bin/python -m unittest language.tests.test_editor` | 15 OK | `logs/test_editor.py315.log` |
| `$P -m unittest language.tests.test_general_core` | 34 tests, errors=1: `test_depth_bound_reached_before_host_stack (nested=True)` → `E_LIMIT "Source nesting exceeds 256"` (pre-existing, another lane's bound; receipt discloses) | `logs/test_general_core.py311.log` |
| `.venv/bin/python -m unittest language.tests.test_general_core` | same 34/1 | `logs/test_general_core.py315.log` |
| `$P -m unittest language.tests.test_durable_policy` | 5 OK (5.5 s, compiles fixtures) | `logs/test_durable_policy.py311.log` |
| `CARGO_TARGET_DIR=/private/tmp/simplicity_r1/reval_r1/cargo-target cargo check --offline --locked --all-targets` in `native_src` | `Finished dev` 5.7 s, 0 warnings | `logs/cargo-check.log` |

Not run: the full suite, any benchmark, `test_native_durable`/`test_native_applications`/`test_applications`
(their behaviour was exercised directly through the CLI and binary above), the live provider test, Lean.

## Limits

- One machine, one toolchain, 35 minutes; the working tree held every lane's uncommitted edits and another
  lane's build consumed 6 GiB of disk during the session (18 → 12 GiB free). Files I relied on
  (`native_src/src/*.rs`, `formatter.py`, `parser.py`, README, SPEC-v1) did not change between 08:24 and
  09:20 by mtime; a later edit can move any row here without this report changing.
- Probes are finite: 30 formatter programs, 27 parser programs, 22 lock documents, 3 concurrent pairs. They
  establish the absence of the tolerances tried, not of all tolerances. The dead-function scan is textual.
- `apps/README.md` commands were run with `language/out/` redirected to `language/out/simplicity_reval_r1/`
  (same ignored directory, one level down) to avoid another lane's stores; every other character was the
  file's own. The README `notes.prm` walkthrough ran from a scratch copy of the block.
- Native agreement was checked on the documented durable paths, fourteen lock documents, six
  configuration pairs and one accepted-forms program; VAL-C-PARITY owns full parity. Interruption (SIGKILL
  mid-run) was not attempted: these runs finish in milliseconds and the durable lane owns crash probes.
- The validator's own `cargo check` polluted `native_src/target/` for eight minutes (09:04–09:12); the
  `E_NATIVE_RESOURCES` seen in that window by any other process on this machine was caused by it. The
  directory is removed; `compile` works again (`probe_g2.py`).
- `test_durable_policy` was run on 3.11 only; the receipt's 3.15 run of it was not repeated.

## Shared record snippets

For `language/VALIDATION.md`:

> **2026-10-27 — VAL-X-SIMPLICITY revalidation round 1 (`validation/simplicity_revalidation_r1`): PASS.**
> F1–F8 of `simplicity_r1` closed: README, apps/README (8 commands) and SPEC-v1 repair rows run as written;
> SPEC-v1's example checks, runs and is canonical; the compiled binary applies the lock rule with the
> reference's codes and messages on every documented path and on 14 tampered/malformed locks (one disclosed
> path-level difference); six shipped sources are `fmt` fixed points equal to `fmt` of their `HEAD` versions;
> 12 trailing-comma sites, leading zeros and block arms behave as SPEC-v1 states. Surface: 17 subcommands /
> 20 leaf / 41 option names (98 occurrences, 1 without help); 154 codes, 0 unregistered (Python 138, Rust
> 92), 1 never emitted; 30 SPEC-table intrinsics and 14 effects agreeing across engines; Python 7,287 lines,
> Rust 6,521 (+`lock.rs` 91); 10 concept families. Four new low findings for repair: formatter spaces unary
> before `(` and nests lists as `[ [1]]` (vs SPEC-v1 "tight"), `lockfile.py` tracebacks on a huge `bytes`
> field, `runtime_hash` counts `target/*.rs` so a stray cargo `target/` in `native_src` breaks `compile`.

For `language/REMEMBRANCE.md`:

> Revalidating simplicity: the repair held under every documented path and under tampering the documents
> never mention. What the fresh pass found sat one step past the documents: a formatter rule that forgot
> the operator before a parenthesis, a lock reader that trusted a byte count it was about to allocate, and a
> resource hash that counted files the copy would drop. Two lessons: when a layout is "the one the documents
> use", probe the spellings the documents never use; and a validator who runs `cargo` inside the product
> tree is editing it — point the target directory at scratch first.

For root `BUGS_AND_ITERATIONS.md`: simplicity_r1 F1–F8 closed (2026-10-27, revalidation r1); open low items
N1–N4 above with their files; S1–S9, S11, S12 as simplification candidates.

## Evidence index

- `problib.py` — shared harness; `probe_f.py` → `results_f.json` (172 rows: 167 PASS, 5 INFO; every argv,
  exit, stdout tail, diagnostic), `logs/probe_f.log`.
- `probe_g.py` → `results_g.json` (148 rows: 124 PASS, 9 FAIL [N1 ×2, N2 ×2, N3 ×4, N4 ×1], 15 INFO),
  `logs/probe_g.log`; `probe_g2.py` → `results_g2.json` (retry after N4, 2 PASS, 1 INFO), `logs/probe_g2.log`.
- `inventory.py` → `logs/inventory.json`, `logs/flags.json`, `logs/codes.json`, `logs/dead_functions.json`,
  `logs/env_reads.json`, `logs/inventory.log`.
- `help/*.txt` — `--help` of the top level, every subcommand and every `contract` action (captured 08:46).
- `logs/test_*.log`, `logs/cargo-check.log`.
- Scratch (outside the repository): `/private/tmp/simplicity_r1/reval_r1/` — `f/f1` README walkthrough and
  stores, `f/f2` SPEC-v1 example package, `f/f3` `notes-native` (no notices) and `notes-native-2` (with
  bundle), tampered locks and stores, `f/f8` parser programs, `g/fmt` formatter programs and their formatted
  twins, `g/parse` programs and `acc-native`, `g/lock` lock variants, `g/conc` concurrent stores, `g/dup`,
  `head/` the `HEAD` versions of the five rewritten sources and their `fmt` output, `cargo-target/`.
  Ignored in-repo: `language/out/simplicity_reval_r1/` (apps/README stores and locks).
