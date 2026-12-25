# Repair receipt: lane `simplicity`, repair round 1

Written by Claude (Fable 5.1) on 2026-10-27 (08:13–08:45 local) on `claude/primordial-language-continue`, in a
working tree holding every lane's uncommitted edits (`git status` listed ~50 modified files when this session
started; this repair touched only the files under Files Changed). Input: `validation/simplicity_r1/report.md`
(F1–F8), read as a claim and reproduced first. Binding texts: `ops/decisions/owner-decisions-2026-10-27.md`,
`language/AGENTS.md`, `ops/guides/implementation.md`, `ops/contracts/VAL-X-SIMPLICITY.md`. No earlier attempt of
this repair had written anything (`reports/simplicity_repair_1.md` did not exist). Worker receipt with self-test
evidence; not an independent gate verdict.

Toolchain: `~/.local/bin/python3.11` (3.11.17) and `.venv/bin/python` (3.15.1); Homebrew cargo/rustc 1.99.1 with
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`, `--offline --locked`; pinned Lean
4.35.0 at its default path (used by `test_contracts` and the `contract prove` walkthrough only). No network, no paid
API, no live trial (`PRIMORDIAL_LIVE_TRIAL` unset), no git write of any kind, no full suite. Scratch left under
`/private/tmp/simplicity_repair_1/` (9.4 MB: two compiled binaries, stores, locks, formatter outputs, test logs).
Disk stayed above 18 GiB free. No new diagnostic code was introduced, so the registry was not edited (154 codes,
still sorted and valid; every `E_*` literal in the new Rust file is registered). Home path written as `~` in every
file saved under the repository. Evidence: `reports/simplicity_repair_1/` (test logs of every file run, both
interpreters where run, plus the batch script).

## Summary

Eight findings. Three (F1, F2, F4) had already been closed by other lanes between the validator's probes
(05:40–06:05) and this session, which I confirmed by rerunning the validator's reproductions; nothing was changed
for them. Five were open and are fixed at root cause, none by weakening an assertion:

- **F3 (medium)** — The compiled binary now applies the owner's lock rule exactly as the reference does: a new
  durable run identity without `--lock` is `E_LOCK_REQUIRED` with the reference's message before any store exists;
  `--lock PATH` is verified (the reference's integrity checks with the same codes and messages, then the lock must
  name the embedded closure, `E_LOCK_MISMATCH` otherwise); resuming needs no lock. The test that asserted
  non-enforcement is replaced by one asserting enforcement and word-for-word agreement on both engines.
- **F7 (low)** — The formatter's canonical layout is now the one SPEC-v1, the README and the shipped programs use
  (two-space indentation, multi-line blocks, one match arm per line, one-line declarations and record literals,
  tight generics via parser-recorded bracket roles, blank line between declarations). Every shipped `.prm` and the
  two documented example programs pass `fmt --check`, and a test keeps it so. The apps were rewritten by `fmt
  --write` (one-line `if { … } else { … }` became multi-line; nothing else changed; they check, run and pass their
  tests).
- **F8 (low)** — One spelling per construct: trailing commas are refused at all eleven sites (they were accepted at
  six), leading zeros on integer literals are refused (`parse_i64`'s rule applies to source too), and the
  block-bodied match arm the apps use is documented in SPEC-v1 instead of being an undocumented tolerance.
- **F5, F6 (low)** — The README's binary paragraph lists every option the binary accepts (23 names, now including
  `--lock`) and the two the reference has that it does not; `reconcile`, the four `contract` actions and their
  options, `fmt`, and `package --epoch` are documented in the README with commands I ran; every CLI argument carries
  `help=` (one `add_argument` without help remains: argparse's own `--version`, which has built-in help).

Two test files owned by other lanes had to change for the native lock rule (`test_native_applications`, the
`native_durable` harness) and `test_applications` was failing on the apps/README "Verification" command for the
reason F1 describes (CLI minting without a lock); all three now pass the lock the reference requires. The
`native_durable` harness was also unrunnable because the compile-hardening lane changed `native_backend.cargo`'s
signature; one keyword argument fixed it and the 16 tests pass again.

## Reproduced

All reproductions ran against the working tree as it stood at 08:13, before any edit. `$P` is
`~/.local/bin/python3.11` with `PYTHONPATH=language`.

| # | Validator's claim | Observed before this repair | Status |
|---|---|---|---|
| F1 | README/apps/README/SPEC-v1 durable commands fail `E_LOCK_REQUIRED` | README `notes.prm` command **as the validator ran it** (no `--lock`) → `E_LOCK_REQUIRED`, exit 1, `out/` empty. But the README in the tree already reads `lock notes.prm` + `run … --lock primordial.lock` (docs_repair_2): that sequence → `paused` / `complete` with `Receipt f27ecd71…` / identical replay without `--lock`. apps/README inventory command as documented (`--lock language/out/inventory.lock`) → `paused`, then `Snapshot{stock:12,version:1,"add"}`; the validator's lock-less spelling → `E_LOCK_REQUIRED`. SPEC-v1 repair table already has an `E_LOCK_REQUIRED` row and the `E_HOST_REQUIRED` row names `--lock`. | already closed by `docs_repair_2`; confirmed |
| F2 | SPEC-v1 inventory example refused (`Missing` reserved) | Fenced block extracted with `awk` into `pkg/example.prm` + stub `utilities.prm`: `check --root pkg` → `checked`, closure `746ddcd1…`. The example already says `Absent(Text)` (docs_repair_2). The validator's spelling (`Missing(Text)`) still → `E_DUPLICATE "Binding/declaration shadows builtin Missing"` at 4:1, as SPEC-v1 line 23 says. | already closed by `docs_repair_2`; confirmed |
| F3 | Engines diverge on minting without `--lock` | `compile notes.prm --output notes-native --no-notices` (13.5 s warm); `./notes-native --entry persist … --store native/notes-native.sqlite --run-id notes-1 --allow …` → `{"status":"paused"}`, exit 0, **store created**; the same with `--lock primordial.lock` → `E_ARGUMENT "Unknown or incomplete option --lock"`; reference with the same arguments on a fresh store → `E_LOCK_REQUIRED`, no file. | **open → fixed** |
| F4 | `compile --no-notices` not accepted | `compile --help` lists `--no-notices "Do not write the third-party notice bundle beside the binary"`; `compile notes.prm --output notes-native --no-notices --json` → `compiled`, `"notices": null`, no `notes-native.notices/` (`configure_compile` is called from `__main__` line 68). | already closed by `compile_hardening_r1_repair_1`; confirmed |
| F5 | Binary options undocumented | `grep -o '"--[a-z-]*"' cli.rs \| sort -u` → 22 names; README paragraph listed 9 and said the binary rejects `--lock`. | **open → fixed** |
| F6 | `reconcile`/`contract` undocumented; 40 arguments without help | `grep -l 'primordial reconcile' README SPEC* apps/README design/*.md` → README only (one inventory line from docs_repair_2); `contract approve/check/init-authority`, `--address --approval-name --authority-dir --epoch --lean --spec` → 0 files; `grep add_argument *.py \| grep -vc help=` → 40 (contract_cli 13, runtime_cli 9, editor_cli 9, `__main__` 9, migration_cli 2, distribution_cli 2). | **open → fixed** |
| F7 | Every shipped `.prm` fails `fmt --check` | `E_FORMAT "Source requires canonical formatting"` on `examples/general/collections.prm`, `apps/{apputil,indexer,inventory,worker}.prm` (`--root language/apps`) and `examples/remembrance.prm`. Canonical output had 4-space indentation, `List < Text >`, `low +(high - low)`, `! text_contains`, record fields and match arms joined on one line, blank lines dropped (`/private/tmp/simplicity_repair_1/f7/*.fmt`). | **open → fixed** |
| F8 | Tolerated spellings | `check` accepted `[1, 2,]`, `R { a: 1, }`, `record R { a: I64, }`, `union U { A(I64), B(), }`, `fn f(x: I64,)`, a trailing comma after the last arm, and `007` as 7; refused `f(1,)`, `id<I64,>`, `effects [store.read,]`, `fn id<T,>`, `Pair(a, b,)`; accepted block-bodied arms (used by `apps/indexer.prm:152`, `apps/worker.prm:52`). | **open → fixed** |

Also reproduced while running the affected tests (retained as failed attempts, see Verification): `test_applications`
17 tests, failures=1 errors=1 (`test_service_cli_mutations_read_domain_and_replay` → `(1, 'error')`,
`test_worker_cli_success_checkpoints_provenance_pair` → `KeyError: 'result'`; both CLI minting without `--lock`, as
`reports/durable_policy_r1.md` had recorded); `test_native_durable` → `TypeError: cargo() missing 1 required
positional argument: 'cwd'` in `setUpClass` (0 tests ran; `native_backend.cargo(args, cwd=None)` became
`cargo(args, cwd, rustflags=None)` in the compile-hardening lane's uncommitted edit, and
`tests/native_durable/run.py:49` still called it without `cwd`). After the native lock rule landed, the same harness
ran 16 tests with 7 failures, every one `E_LOCK_REQUIRED` from a fixture binary minting `run` without a lock.

## Fixed

**F3 — `native_src/src/lock.rs` (new), `cli.rs`, `durable.rs`, `lib.rs`.** `lock::verify_lock(path, program)`
reads at most 4 MiB (`E_LOCK_MISSING "Lockfile cannot be read: …"` on an OS error, `E_LOCK_INVALID "Lockfile exceeds 4
MiB"`), parses JSON (`E_LOCK_INVALID`), requires an object, schema `primordial-lock-1` and the program's semantics
(`E_LOCK_SCHEMA`, both messages as `lockfile.read_lock`), exactly the seven fields, a `lock_hash` that recomputes
over `codec::canonical` of the body (the crate's existing Python-compatible canonical JSON; `E_LOCK_INVALID
"Lockfile hash does not match its content"`), well-formed module entries and a listed entry module, and then
`closure_hash` and `entry` equal to the embedded IR's (`E_LOCK_MISMATCH "Closure hash differs from lock"`). A binary
has no module sources, so per-module byte hashes are not re-read at run time; the SPEC and README say so. In
`cli.rs`: `--lock` joins the valued options; `run` verifies it right after IR verification (before registry, entry
and inputs, as the reference verifies before loading); `runtime-inspect`/`reconcile` with `--lock` are
`E_ARGUMENT "Unknown or incomplete option --lock"` (the reference parser refuses it there too). In the durable
branch, after grants, typed inputs and budgets and before `DurableHost::open`: `durable::validate_run_id` (the
predicate factored out of `DurableHost::open`, so `E_RUN_ID` keeps preceding the policy with or without a lock),
then `!options.contains_key("--lock") && !durable::run_exists(store, run_id)` → `E_LOCK_REQUIRED` with the
reference's text. `run_exists` is the reference's predicate: missing file, missing `g_runs` table or no row mean
"new"; the connection is `SQLITE_OPEN_READ_ONLY` and opened only when the file exists, so nothing is created.
`cargo check --offline --locked` clean. Manual probe on a compiled fixture (`/private/tmp/simplicity_repair_1/f3`):
new id without lock → `E_LOCK_REQUIRED`, no file; with lock → `complete`; resume without lock → same result;
second id without lock → `E_LOCK_REQUIRED`; the reference resumes the identity the binary minted; `--run-id 'bad
id'` → `E_RUN_ID` and `--fuel 0` → `E_BUDGET` before the policy, no file; absent lock → `E_LOCK_MISSING`; lock with
another closure hash and a recomputed `lock_hash` → `E_LOCK_MISMATCH` on both engines; a module hash edited without
recomputing → `E_LOCK_INVALID` on both; wrong schema → `E_LOCK_SCHEMA`. The README `notes-native` command without
`--lock` is now refused and with `--lock` prints `"status":"paused"`; the reference then resumes `native-1` to
`complete` and the binary replays it.

**F3 tests — `tests/test_durable_policy.py`.** `native_args` gains `lock=True` (default mints with
`primordial.lock`; `lock=False` for resume and refusal). `test_native_binary_does_not_enforce_the_lock_policy` is
replaced by `test_native_binary_enforces_the_lock_policy_like_the_reference`: refusal code and message equal to the
reference's for the same run id, no file of any name appears, minting with the lock, resume with and without it,
refusal of a second identity on an existing store with unchanged bytes and no `g_runs` row, and four tampered locks
(other closure with recomputed hash, corrupt module hash, wrong schema, absent file) refused by both engines with
one code each and, except for the OS-error text of the absent file, one message; plus `runtime-inspect --lock` →
`E_ARGUMENT`. `test_rejected_arguments_leave_no_store_on_either_engine` now also asserts on native that every
argument error precedes the lock policy (`lock=False` variant), mirroring the reference half. The alien-declaration
test resumes `nat-1` without a lock and mints `nat-2` with one, as its reference half does. 5/5 on 3.11 and 3.15.

**F3 collateral — `tests/test_native_applications.py`, `tests/native_durable/run.py`, `tests/test_applications.py`,
`benchmarks/run.py`, `tests/test_benchmarks.py`.** Native applications: one lock per app written in `setUpClass`
with `lock_from_program`/`write_lock` and passed on every durable invocation (3/3). Native durable harness: one
lock per fixture via the real `primordial lock … --root FIXTURES --output …` and `--lock` on the five binary
invocation sites; plus `cargo([...], Path(__file__).parent)` for the changed signature (16/16 on both
interpreters). Applications: the CLI helper writes one lock per entry program on first durable use and passes it,
which is the apps/README "Verification" command (17/17 on both interpreters). Benchmarks: the compiled candidate
receives the same workload lock the reference already received (`command()`, `run_flags` metadata, the
`lock_workloads` docstring), and the harness test now asserts `--lock` on both Primordial engines and its absence on
the Rust baselines (29/29 on both interpreters). No benchmark was run.

**F7 — `primordial/formatter.py` (rewritten), `primordial/general/parser.py` (layout record),
`design/editor.md`, `SPEC-v1.md`, the five rewritten sources.** The parser records bracket roles by source offset
in `Parser.layout` (`'generic'` for type-argument/type-parameter `<`/`>`, `'decl'`, `'record'` and `'match'` for
the three non-block `{`), discarding records made during a rolled-back speculative `typeargs`. The formatter asks the
parser for these roles (no heuristic over the token stream: `a < b` is a comparison, `f<T>(x)` a call) and renders:
two-space indentation; `{` of a block or match ends the opening line and `}` starts its own (`} else {`); one arm
per line, the `,` between arms breaking the line only at the match's own brace level; declarations and record
literals on one line with spaces inside the braces (`record Empty {}` when empty); tight generics, calls, indexing,
`.`/`::`/`..`, and unary `-`/`!` (unary when no operand precedes); spaced binary operators, `->`, `=>`, `=`, `:`'s
right side; one blank line before each top-level declaration and before a top-level comment (comments attach to
what follows them; the first line never gets one); no other blank lines. The lexeme-identity check and the
check-after-format are unchanged. v0.1 sources get the same renderer with no bracket roles (`remembrance.prm` is
byte-identical to its canonical form, so the seed store fixture bound to it is untouched). `fmt --write` rewrote
`examples/general/collections.prm` (blank lines between declarations, multi-line bodies) and the four apps (the
one-line `if … { return …; } else { … }` spellings and `Job {id: …}` became the documented layout); all five are
idempotent fixed points, check and run as before (collections → 6; indexer fixture → the documented query answers;
`test_applications`, `test_native_applications`, `test_trace`, `test_contracts` on the rewritten apps pass). The
SPEC-v1 example gained the blank lines of the canonical form; the README `notes.prm` was already canonical. The
SPEC-v1 formatter paragraph now states the layout and that `fmt --check` passes on the inventory example and every
shipped source, replacing "which one is canonical is an open defect". `design/editor.md` describes the layout.
`tests/test_editor.py`: the fixture golden updated to the new layout (idempotence and evaluation assertions
unchanged), `test_canonical_layout_is_the_documented_one` (every construct in one program, fixed point, comparison vs
generic bracket), `test_shipped_sources_and_documented_examples_are_canonical` (`fmt --check` through the real CLI
on all six shipped files, plus the SPEC-v1 fenced example and the README `notes.prm` block formatted through
`format_source`). 15/15 on 3.11 and 3.15. The registry-completeness test in the same file still passes.

**F8 — `primordial/general/parser.py`, `SPEC-v1.md`, `tests/test_general_core.py`.** List literals, record
literals, record/union members, parameters and match arms are parsed as "first item, then `,` item" with no
trailing-comma exit, through small `member`/`param`/`field`/`arm` helpers (the five sites that already refused a
trailing comma are unchanged); `integer()` refuses a literal longer than one digit that starts with `0`
(`E_PARSE "Integer literal has a leading zero"`, before the I64 range check) and no longer strips zeros. SPEC-v1's
inventory states the three rules and the block-bodied arm form (`Found(value) => { let …; return …; }`), and the
pattern paragraph names it. `test_one_spelling_per_construct`: all eleven trailing-comma sites → `E_PARSE`; `007`,
`-007`, `00`, `-00`, `0123456789` → `E_PARSE` with the message; `0`, `-0`, `10 - 1` evaluate; the same lists without
the comma and a block-bodied arm evaluate. E_PARSE is an existing registered code; no registry edit.

**F5 — `README.md` "Compile a general program to a native executable".** The binary paragraph now lists all 23
option names grouped by purpose (`--lock`; `--provider-executable` explained against the reference's `PATH` lookup;
`--child-grants`, `--timing` and `--fault-config` with their design notes, the last marked test-only), the
subcommands, the two reference-only options (`--root`, `--stop-after`) with the reason, and the shared lock rule with
the exact behaviour of the `notes-native` command with and without `--lock`. The lockfile paragraph's "a compiled
binary neither accepts nor requires one" is replaced by the shared rule. Every claim was run on the recompiled
binary (`/private/tmp/simplicity_repair_1/f1`).

**F6 — `README.md` (new paragraph after the lockfile paragraph; `package --epoch`), six `*_cli.py`/`__main__.py`.**
`fmt`, `contract init-authority|approve|check|prove` (every option, statuses `approved`/`contract_checked`,
`E_REFINEMENT`, `E_CONTRACT_APPROVAL` after a source edit, `E_PROOF_TOOL` when a proof-bearing spec lacks `--lean`,
the shipped `proofs/examples/inventory-reserve.json`) and `reconcile` (address, receipt fields, `--attest`,
`E_RECEIPT_UNVERIFIED`) are documented from a walkthrough run in `/private/tmp/simplicity_repair_1/f6` (`clamp.prm`
+ `clamp.json`: `init-authority` → `authority_created`; `approve --lean` → `approved` with `program_hash
9d6bd06e…`; `check --inputs '{"x": -3}' --lean` → `contract_checked`, value 0; `{"x": 12}` → `E_REFINEMENT "Input
violates refinement: x"`; `prove --lean` → 5 cases, every obligation `[propext]`; after editing the source, `check` →
`E_CONTRACT_APPROVAL "Approval does not match current program_hash"`; `approve` without `--lean` on the proof-bearing
spec → `E_PROOF_TOOL`; a spec without `proof` approves and checks without Lean). `reconcile` was not exercised
against a live uncertain intent here (that needs a crashed provider call; `test_native_durable` and `test_trace`
exercise it); its paragraph states what `runtime_cli.dispatch_runtime` does. Help: every `add_argument` in
`__main__.py` (incl. a description for each of the six first-class subcommands), `runtime_cli.py`,
`contract_cli.py`, `editor_cli.py`, `migration_cli.py`, `distribution_cli.py` carries `help=`; the only remaining
one is `--version` (argparse's own action). `primordial --help` now describes all 17 subcommands.

## Not fixed and why

- **F1, F2, F4**: not product defects in the current tree; closed by `docs_repair_2` (F1, F2) and
  `compile_hardening_r1_repair_1` (F4) after the validator's probes, as the validator's own Limits section
  anticipated. Confirmed by rerunning the exact reproductions (table above). Nothing changed for them beyond the F3
  consequence that the README's binary paragraph and SPEC-v1's lockfile paragraph now describe one rule.
- **`test_general_core.test_depth_bound_reached_before_host_stack (nested=True)`** errors with `E_LIMIT "Source
  nesting exceeds 256"` on both interpreters: the test builds 400 nested parentheses and the compile-hardening lane's
  `MAX_NESTING=256` refuses them. Pre-existing (recorded in `reports/durable_policy_r1.md` as "one error from
  another lane's parser bound") and unrelated to the parser edits here, which touch comma lists and literals only.
  Deciding the test against the bound is the two lanes' call, not this one's.
- **`benchmarks/workloads/*.prm`** still fail `fmt --check` (observed: all four). They are the benchmark protocol's
  fixtures whose closure hashes the benchmark goldens and run identities depend on, not the teaching surface the
  finding names; reformatting them belongs to the benchmarks lane with its goldens.
- **Glued `>=`**: `let x: List<I64>= []` lexes the generic close and `=` as one `>=` token; the formatter never splits
  or merges tokens (the lexeme-identity check is a deliberate safety property), so this spelling is kept as written
  and `List<I64> = []` is canonical. Disclosed in SPEC-v1 and asserted by a test; two spellings pass `fmt --check`
  for this one case.
- **`E_LOCK_MISSING` message** for an absent lockfile differs between engines in the OS-error text only
  (`[Errno 2] No such file or directory: '…'` vs `No such file or directory (os error 2)`); codes agree, and the test
  compares messages for the other three lock failures.
- **Test hooks on the public binary** (`--fault-config`) and on the CLI (`migrate --fault`, `notices --native-root`)
  are now documented as test-only (the binary one) but not removed; the validator listed them as simplification
  candidates (S4), not defects.
- **`language/primordial/__main__.py.orig`** is an untracked file from another lane's patch tool, found at the
  start of this session and left alone.
- The surface catalog's sentence that these commands "have documented commands" (`ops/surface-catalog.md`) is now
  true; the file was not edited.

## Files Changed

Product: `language/primordial/native_src/src/lock.rs` (new), `language/primordial/native_src/src/cli.rs`,
`language/primordial/native_src/src/durable.rs`, `language/primordial/native_src/src/lib.rs`,
`language/primordial/general/parser.py`, `language/primordial/formatter.py`, `language/primordial/__main__.py`,
`language/primordial/runtime_cli.py`, `language/primordial/contract_cli.py`, `language/primordial/editor_cli.py`,
`language/primordial/migration_cli.py`, `language/primordial/distribution_cli.py`, `language/benchmarks/run.py`.

Shipped sources (canonical layout, no token changed): `language/apps/apputil.prm`, `language/apps/indexer.prm`,
`language/apps/inventory.prm`, `language/apps/worker.prm`, `language/examples/general/collections.prm`.

Documents: `language/README.md`, `language/SPEC-v1.md`, `language/design/editor.md`, `language/design/lockfile.md`
(a pointer in §4 and a dated section appended; the original record kept).

Tests: `language/tests/test_editor.py`, `language/tests/test_general_core.py`, `language/tests/test_durable_policy.py`,
`language/tests/test_native_applications.py`, `language/tests/test_applications.py`, `language/tests/test_benchmarks.py`,
`language/tests/native_durable/run.py`.

Evidence: `language/reports/simplicity_repair_1.md` (this file), `language/reports/simplicity_repair_1/` (test logs,
batch script). Not edited: `VALIDATION.md`, `REMEMBRANCE.md`, `plan.md`, `BUGS_AND_ITERATIONS.md`, `ops/STATUS.md`,
`ops/RESUME.md`, the diagnostic registry.

## Verification

Exact commands, from the repository root unless stated; `P=~/.local/bin/python3.11`, `V=.venv/bin/python`,
`export PYTHONPATH=language PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`.

| Command | Result | Log |
|---|---|---|
| `cd language/primordial/native_src && cargo check --offline --locked` | `Finished dev profile` in 0.65 s, no warnings | — |
| `$P -m primordial compile main.prm --output ../main-native --no-notices --json` then the binary with/without `--lock`, tampered locks, `--run-id 'bad id'`, `--fuel 0`, `runtime-inspect --lock` (scratch `f3`) | as in "Fixed F3"; `ls` shows no store after each refusal | observed in session |
| `$P -m primordial compile notes.prm --output notes-native --no-notices --json`; `./notes-native --entry persist … --run-id native-1 --allow …` without / with `--lock primordial.lock`; reference resume; binary replay; `./notes-native --inputs … --root .` (scratch `f1`) | `E_LOCK_REQUIRED` / `paused` / `complete` (Receipt `3d1d2dc8…`) / same / `E_ARGUMENT "Unknown or incomplete option --root"` | observed |
| `$P -m primordial fmt FILE [--root language/apps] --check --json` for the six shipped files | `"changed": false` on all six (was `E_FORMAT` on all six) | observed |
| Formatted apps in a scratch package: `fmt --check` idempotent on all five; `run collections.prm --inputs '{"input":[1,2,3]}'` → 6; `run indexer.prm --input-file apps/fixtures/index.json` → documented answers | as stated | observed |
| Parser probe script (eleven trailing-comma sites, leading zeros, block arm, `0`/`-0`, empty record, nested generics) | all eleven → `E_PARSE`; `007`/`-007`/`00` → `E_PARSE "Integer literal has a leading zero"`; the rest accepted; block arm evaluates to 2 | observed |
| `contract init-authority / approve / check / prove` walkthrough (scratch `f6`) | as in "Fixed F6" | observed |
| `$P -m unittest language.tests.test_editor` | 15 tests OK (first run: 1 failure on the old golden; second: 1 failure on my fixture's glued `>=`, corrected; then OK) | `test_editor.py315.log` (3.15: 15 OK); 3.11 run observed |
| `$V -m unittest language.tests.test_editor` | 15 OK | `test_editor.py315.log` |
| `$P -m unittest language.tests.test_general_core` / `$V …` | 34 tests, errors=1: the pre-existing `nested=True` nesting-bound case; `test_one_spelling_per_construct` passes | `test_general_core.py315.log` |
| `$P -m unittest language.tests.test_durable_policy` / `$V …` | 5 OK / 5 OK | `test_durable_policy.log`, `.py315.log` |
| `$P -m unittest language.tests.test_native_applications` / `$V …` | 3 OK / 3 OK | logs |
| `$P -m unittest language.tests.test_native_execution` | 10 OK | log |
| `$P -m unittest language.tests.test_native_durable` | first: `TypeError: cargo() missing … 'cwd'`, 0 tests (retained in the Reproduced section); after `cwd`: 16 tests, failures=7, all `E_LOCK_REQUIRED`; after per-fixture locks: 16 OK; `$V`: 16 OK | `test_native_durable.log`, `.py315.log` (final runs) |
| `$P -m unittest language.tests.test_applications` | first: failures=1 errors=1 (CLI minting without lock); after locks: 17 OK; `$V`: 17 OK | logs (final runs) |
| `$P -m unittest language.tests.test_trace` | 18 OK | log |
| `$P -m unittest language.tests.test_benchmarks` / `$V …` | 29 OK / 29 OK | logs |
| `$P -m unittest language.tests.test_lockfile` | 10 OK | log |
| `$P -m unittest language.tests.test_migration` | 12 OK | log |
| `$P -m unittest language.tests.test_providers` | 3 OK | log |
| `$P -m unittest language.tests.test_contracts` | 21 OK (real Lean) | log |
| `$P -m unittest language.tests.test_compile_hardening` | 17 OK | log |
| `$P -m unittest language.tests.test_distribution` | 10 OK | log |
| `grep -h add_argument language/primordial/*.py \| grep -vc help=` | 1 (`--version`) | observed |
| `grep -l` of `primordial reconcile`, `contract approve/check/prove`, `--address --approval-name --authority-dir --epoch --lean --spec --provider-executable --child-grants --fault-config --timing` over README, SPEC-v1, apps/README, design/*.md | every name in at least one public document (README) | observed |

Not run: the full suite (integrator), any benchmark, the live provider test, `test_reproducibility`, `test_native_build`
(builds not needed for the policy; `test_durable_policy`/`test_native_applications`/`test_native_durable` compiled
binaries from the changed runtime and passed). The fresh-context first-use test of the revised README belongs to
VAL-F-DOCS.

## Guidance Suggestions

- The integrator's full suite should see exactly one failure outside this lane: `test_general_core`'s
  `nested=True` case against `MAX_NESTING=256`. Whoever owns the bound should decide it with the test's author.
- A native parity validator may want to add the lock paths (`E_LOCK_REQUIRED`, the four tampered locks) to its
  corpus; `test_durable_policy` holds the oracle.
- If the benchmarks lane reformats `benchmarks/workloads/*.prm`, the goldens' run identities move with the closure
  hashes; do it with the goldens, not before.

## Shared record snippets

For `language/VALIDATION.md` (implementation receipts table):

| Simplicity repair 1 (`validation/simplicity_r1` F3, F5–F8; F1/F2/F4 confirmed closed by other lanes) | `reports/simplicity_repair_1.md` | Compiled binaries apply the owner's lock rule: `--lock` verified against the embedded closure, new identity without it `E_LOCK_REQUIRED` before any file, same codes and messages as the reference (`test_durable_policy` 5/5, `test_native_durable` 16/16, `test_native_applications` 3/3 on 3.11 and 3.15); formatter canonical layout = the documented one, all six shipped `.prm` and both documented examples pass `fmt --check` (`test_editor` 15/15); parser refuses trailing commas at all eleven sites and leading zeros, block-bodied arms documented (`test_general_core` 34, one pre-existing nesting error); every CLI argument has help, binary options and `contract`/`reconcile`/`fmt`/`--epoch` documented from runs; `test_applications` 17/17 after per-program locks |

For `language/REMEMBRANCE.md`:

### 2026-10-27 — One rule, one layout, one spelling

The simplicity audit found the core intact and the edges frayed: the lock rule the owner decided was true on one
engine, the formatter's "canonical" layout was one nobody wrote in, and the parser let six sites take a trailing
comma while five refused it. The repair made the binary verify a lock the way it can (integrity exactly as the
reference, then the closure hash it carries, since it has no sources to re-hash) and refuse to mint without one;
made the formatter render the layout the documents already used, taking bracket roles from the parser rather than
guessing which `<` is a comparison; and closed the comma and leading-zero tolerances. Two lessons worth keeping: a
rule that lands on one engine is a divergence until the other engine's tests say otherwise, and a formatter's
canonical form should be derived from what the project writes, not asserted against it. The shipped applications
grew by a third when their one-line conditionals unfolded; they read the same and run the same, and every one of
them now passes the check the documents promised.

For root `BUGS_AND_ITERATIONS.md`: simplicity_r1 F3 (native lock parity), F5–F8 closed 2026-10-27 by
`simplicity_repair_1`; F1/F2/F4 were already closed by `docs_repair_2` and `compile_hardening_r1_repair_1`; open:
`test_general_core.test_depth_bound_reached_before_host_stack (nested=True)` against `MAX_NESTING=256` (two lanes'
intents); `benchmarks/workloads/*.prm` not in canonical layout (benchmarks lane, with goldens).
