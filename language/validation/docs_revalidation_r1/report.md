# VAL-F-DOCS revalidation r1: fresh-context first-use test after the second documentation repair

Date: 2026-10-27. Lane: VAL-F-DOCS (`ops/contracts/VAL-F-DOCS.md`), revalidation round 1 after
`reports/docs_repair_2.md`. Tester: a fresh-context agent (Claude) that read only the public
documents a new user sees (`language/README.md`, `SPEC.md`, `SPEC-v1.md`, `apps/README.md`,
`ROADMAP.md`, `LICENSE`, `NOTICE`, `CONTRIBUTING.md` and the sources, fixtures and packaging files
they link), plus, as the lane instruction required, the earlier report
`validation/docs_r2/report.md` and the repair receipt `reports/docs_repair_2.md`. No other
receipt, REMEMBRANCE, ops/, design/ or validation/ file was read. Work directory:
`/private/tmp/docs_r2/reval_r1/` (left in place; the earlier trial's files under
`/private/tmp/docs_r2/` were not reused). The full command log is in
[transcript.md](transcript.md).

**Verdict: all seven steps completed from the public documents alone, with no detour; the
blocking defect and the eight secondary defects of the second trial are closed. The gate's
strict clause ("no wrong statements encountered") is not met by two low-severity stale
sentences in README.md, neither of which affects any step. Recorded as FAIL (narrow) on that
clause; a two-sentence edit would make it a pass.** The two sentences are: "`primordial --help`
lists the seventeen subcommands but describes only nine of them" (the installed `--help` now
describes all seventeen) and "every shipped `.prm` passes `fmt --check`" (the three shipped
`examples/rejected/*.prm` do not, because `fmt` refuses programs that do not check).

## Toolchain actually used

- Python: `~/.local/bin/python3.11` (3.11.17, setuptools 84.0.0) for the build and the venv; the
  README's `python3` was read as this interpreter wherever a README block says `python3`.
- Installed CLI: `/private/tmp/docs_r2/reval_r1/venv/bin/primordial` 0.1.0 (`$P` below), always
  with `PYTHONPATH` unset (`env -u PYTHONPATH`), from `/private/tmp` or the work directory.
- Cargo 1.99.1 (Homebrew), `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
  `--offline --locked`; rustc 1.99.1.
- Lean 4.35.0 at `/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean` for
  the optional contract probe only (its location came from the lane instruction, not the docs).
- Documents and sources: an `rsync` copy of the working tree's `language/` at
  `/private/tmp/docs_r2/reval_r1/language/` (README: build from a copy to keep `build/` and
  `*.egg-info` out of the checkout).

## Closure of the earlier defects (validation/docs_r2 and the repair's ninth)

| # | Earlier defect | Status | Evidence this session (labels refer to the transcript) |
|---|---|---|---|
| 1 | Durable general runs require a lockfile and no document said so (blocking) | **closed** | README "Durable general programs", SPEC-v1 lockfile paragraph and repair guide (`E_LOCK_REQUIRED` row), apps/README setup block all state the rule. README `notes.prm` block extracted and run literally (5n): `lock` created, run paused, complete with Receipt `f27ecd71…`, identical replay. apps/README blocks extracted and run literally (5o): two locks, indexer, add-1 paused/12 v1/replay, reserve-1 paused/7 v2, read-1 7 v2, enqueue `Ok(0)`, worker paused/paused/`WorkReceipt`. Without `--lock`: `E_LOCK_REQUIRED` exit 1, no store file (5a); second ID without lock refused (5f); replay without lock works (5d). |
| 2 | The compiled binary and the reference CLI disagreed on the lock rule; docs implied parity | **closed** | README and SPEC-v1 now say both engines apply the rule; observed on the binary: new identity without `--lock` → `E_LOCK_REQUIRED` exit 1, nothing created (4f, 4f'); with `--lock app/primordial.lock` → `paused` (4g); replay without lock (4i); wrong closure → `E_LOCK_MISMATCH` "Closure hash differs from lock" (4k); missing → `E_LOCK_MISSING` (4l); corrupted → `E_LOCK_INVALID` on both engines (8y). |
| 3 | Internal left-undone note about `--no-notices` in README | **closed** | README now documents `compile --no-notices`; `compile --no-notices --emit-ir --lock` → `"notices": null`, no `.notices/` directory, binary byte-identical to the one built with the bundle (`cmp`, 8k). |
| 4 | `fmt --check` rejected every shipped example; canonical form differed from SPEC | **closed** (residual wording, defect 2 below) | `fmt --check` passes (`changed: false`) on `collections.prm`, `remembrance.prm`, `apputil`, `indexer`, `inventory`, `worker` (`--root apps`), the SPEC-v1 syntax inventory and my own program written in the SPEC's style (8a, 8b, 2c, 3e). `List<I64>= []` kept as written, as SPEC-v1 says (8l). |
| 5 | README/SPEC-v1 linked `design/*.md` not in the package | **closed** (residual wording, defect 3 below) | README install caveat and SPEC-v1 say `design/` is repository-only; wheel and sdist contain 0 `design/` members (1e, 8w). |
| 6 | Default module root undocumented | **closed** | SPEC-v1 states root = `--root` or the entry's directory; `check app/cart.prm --root app/..` → `E_IMPORT` "Missing or escaping module" at 0:0 exactly as the SPEC's example says; `--root app` → checked (3g). |
| 7 | `--help` described only nine subcommands | **closed by product change; README sentence now stale** (defect 1 below) | Installed `primordial --help` lists 17 subcommands, each with a one-line description (1d). |
| 8 | `E_IMPORT` names no module | **closed as documented** (product unchanged) | `import pricing2;` → "Missing or escaping module", line 0, `module: null`; SPEC-v1 repair row describes exactly this and the repair worked (3f). |
| 9 | SPEC-v1 syntax inventory did not check (`Missing` shadowed a builtin) | **closed** | Inventory extracted literally (plus a two-line `utilities.prm`): checked, `fmt --check` passes, runs to 7 (8b); a user union with a `Missing` case is `E_DUPLICATE` "Binding/declaration shadows builtin Missing" as the SPEC now says (8l). |

## Per-step table

| # | Step | Done | Docs sufficient | Docs wrong | Docs missing | Notes |
|---|---|---|---|---|---|---|
| 1 | Build wheel, install into fresh venv, run CLI from an unrelated directory without PYTHONPATH | yes | yes | **minor** | no | README install block worked verbatim (`python3.11`); the four predicted "absent from the packages configuration" warnings appeared; `primordial --version` → `0.1.0` from `/private/tmp`. Wrong: README says `--help` "describes only nine" subcommands; all seventeen are described (1d). The inventory the README gives is consistent with the help text. |
| 2 | New application with a record, a union, a match and an imported module | yes | yes | no | minor | `pricing.prm` (record `Price`, `add`, `show`) imported by `cart.prm` (union `Item` with a two-field constructor, union and list matches, pure `main`, durable `persist`). Checked and ran first time: `449 EUR` (2a, 2b). Both files pass `fmt --check` as written in the SPEC's layout (2c). Missing (low): the SPEC shows only single-field constructors (`Found(T)`); two-field constructors work and encode as `"values": ["milk", 199]`. Missing (low): `if` is an expression only (`return if … { return …; } else { return …; };`); a statement-level `if` is `E_PARSE` "Expected 'return', found 'if'" (8m''); the SPEC lists `if` under expressions but gives no example (the shipped `apps/inventory.prm` does). |
| 3 | Deliberate type error, repaired with the documented guide only | yes | yes | no | no | `cents: name` → `E_TYPE` "Expected I64, received Text" at 8:53, the guide row verbatim (3a). Repair per the row ("parse text and match its Outcome"): `parse_i64(name)` with only an `Ok` arm → `E_EXHAUSTIVE` "Missing cases: Err" (guide row, 3b); adding the `Err` arm → checked, ran (`449 EUR`), `fmt --check` passes (3c–3e). `E_IMPORT`, `--root app/..`, `E_HOST_REQUIRED` behaved as the guide/SPEC say (3f–3h). |
| 4 | Compile natively; run the binary with an empty environment exactly as the docs say | yes | yes | no | no | `compile app/cart.prm --output cart-native --json` → `compiled`, `rust-aot-erased-1`, notices `complete` (116 packages), 36.6 s wall (README: "about 14 s … warm cache"; the shared cache had to rebuild the runtime crate, so not counted as wrong) (4a). `env -i PATH=/nonexistent ./cart-native --inputs '…'` → one JSON line, exit 0 (4b); `--input-file` likewise (4c); `--help` → `E_ARGUMENT` "Unknown or incomplete option --help" (4d); `--root` → the README's exact message (4e'); no inputs → `E_INPUT` (4e); ungranted → same `E_PERMISSION` text on both engines (4j); `--timing` → one JSON line on stderr (8u); `--fuel`, `--depth-limit`, `--json` accepted (8t'). Lock rule on the binary exactly as the README now states (closure table #2). Cross-engine: binary pauses, CLI completes, binary replays (4g–4i); `trace --source` on the binary's store maps `cart:26:34` (5m'). |
| 5 | Durable general run: pause, resume, replay; inspection and trace commands | yes | yes | no | no | Without `--lock`: `E_LOCK_REQUIRED` exit 1, no store (5a). With `--lock app/primordial.lock`: paused (exit 0) → complete with Receipt → replay with and without `--lock` (5b–5d); changed input → `E_RUN_MISMATCH` (5e); second ID without lock → `E_LOCK_REQUIRED` (5f). `runtime-inspect` dumps identity/journal/outbox (5g); `inspect` → `E_STORE_SCHEMA` "Store schema is not Primordial Core v1" as documented (5h); `trace` plain, `--source` (positions when the closure matches), `--show-bodies --json`, `--show-receipts`, mismatched source (no positions), paused run → `paused` (5i–5m). README `notes.prm` and apps/README walkthroughs run literally from the edited documents: as written (5n, 5o, 8x). |
| 6 | Create and verify a lockfile; see a tampered module rejected | yes | yes | no | no | `lock` → `created`, `primordial.lock` beside the entry, modules `["cart","pricing"]`, relative paths only; again → `unchanged` (6a). `check`/pure `run` with `--lock` pass (6b). After editing `pricing.prm`: `check`, pure `run`, durable `run` and `compile --lock` all `E_LOCK_MISMATCH` "Locked module pricing has changed"; no store, no output path created (6c). Without `--lock` the edited program runs (`449 USD`): the lock is optional for pure runs, as documented (6d). `lock --update` → `updated`, `changed: ["pricing"]` (6e). Moved module → `E_LOCK_MISSING`; second program at the default path → `E_LOCK_EXISTS` with the documented message; `--output` resolves it (6f); v0.1 `--lock` → `E_ARGUMENT` "Lockfiles apply to general module programs, not v0.1 workflows" (6g). Corrupted lock → `E_LOCK_INVALID` on both engines (8y). |
| 7 | `store-info` and `migrate` on my store | yes | yes | no | no | `store-info` (text, `--json`) on the binary-created store: `user_version 2`, `primordial-general-2`, tables, row counts, no migrations (7a). `migrate --to meta-1` → `migrated`, backup `out/native.sqlite.pre-meta-1.bak`, `user_version` unchanged, `store_meta` + `store_migrations` added, one receipt (7b). Repeat → `unchanged`; `--to meta-2` → `E_MIGRATION_UNKNOWN` with the store's hash unchanged (7c). Both engines replayed `native-1` on the migrated store and `trace` read it (7d). v0.1 store → `user_version 1`, `primordial-core-1` (8s). Nonexistent store → `E_HOST_IO` "Store does not exist", nothing created (7e). |

## Exact commands (abbreviated; the transcript has every command with its full output)

`$P` = `/private/tmp/docs_r2/reval_r1/venv/bin/primordial`, always under `env -u PYTHONPATH`;
cwd `/private/tmp/docs_r2/reval_r1` unless shown.

```sh
# 1. build + install (README "Install as a package")
cd /private/tmp/docs_r2/reval_r1/language
python3.11 -c "from setuptools import build_meta; build_meta.build_wheel('dist')"
python3.11 -m venv /private/tmp/docs_r2/reval_r1/venv
/private/tmp/docs_r2/reval_r1/venv/bin/pip install --no-index --no-deps dist/primordial_language-*.whl
cd /private/tmp && env -u PYTHONPATH $P --version        # 0.1.0
env -u PYTHONPATH $P --help                              # 17 subcommands, 17 descriptions

# 2. new application (sources in the transcript)
$P check app/cart.prm --json                             # checked, modules [cart, pricing]
$P run app/cart.prm --input-file app/items.json --json   # "449 EUR"
$P fmt app/cart.prm --check; $P fmt app/pricing.prm --check

# 3. type error and repair (copy under app_broken/)
$P check app_broken/cart.prm --json      # E_TYPE Expected I64, received Text (8:53)
# edit per the repair guide (parse_i64 + match), first without Err arm:
$P check app_broken/cart.prm --json      # E_EXHAUSTIVE Missing cases: Err
# add the Err arm:
$P check app_broken/cart.prm --json      # checked
$P run app_broken/cart.prm --input-file app_broken/items.json --json   # "449 EUR"

# 4. native compile and empty-environment run
export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
$P compile app/cart.prm --output cart-native --json      # compiled, rust-aot-erased-1, 36.6 s
env -i PATH=/nonexistent ./cart-native --inputs '{"items":[...]}'      # one JSON line, exit 0
env -i ./cart-native --input-file app/items.json --json
env -i ./cart-native --help                              # E_ARGUMENT Unknown or incomplete option --help
env -i ./cart-native                                     # E_INPUT
$P lock app/cart.prm --json                              # created, primordial.lock beside cart.prm
env -i ./cart-native --entry persist --input-file app/items.json --store out/native.sqlite \
  --run-id native-1 --allow store.read,store.write,outbox.write          # E_LOCK_REQUIRED, exit 1, no store
env -i ./cart-native ... --run-id native-1 --allow ... --lock app/primordial.lock   # paused, exit 0
$P run app/cart.prm --entry persist --input-file app/items.json --store out/native.sqlite \
  --run-id native-1 --allow store.read,store.write,outbox.write --json    # complete (resumed by CLI)
env -i ./cart-native ... --run-id native-1 --allow ...                   # complete (replay, no lock)
env -i ./cart-native ... --run-id native-3 --allow ... --lock app_broken/primordial.lock   # E_LOCK_MISMATCH Closure hash differs from lock
env -i ./cart-native runtime-inspect --store out/native.sqlite --run-id native-1

# 5. durable run under the reference CLI
$P run app/cart.prm --entry persist --input-file app/items.json --store out/cart.sqlite \
  --run-id cart-1 --allow store.read,store.write,outbox.write --json      # E_LOCK_REQUIRED, exit 1, no store
$P run ... --run-id cart-1 --allow ... --lock app/primordial.lock --json  # paused; again: complete; again (no --lock): complete
$P run ... --inputs '{"items":[]}' --run-id cart-1 --lock ... --json      # E_RUN_MISMATCH
$P run ... --inputs '{"items":[]}' --run-id cart-2 --allow ... --json     # E_LOCK_REQUIRED
$P runtime-inspect --store out/cart.sqlite --run-id cart-1 --json
$P inspect --store out/cart.sqlite --run-id cart-1 --json                # E_STORE_SCHEMA (documented)
$P trace --store out/cart.sqlite --run-id cart-1 [--source app/cart.prm] [--show-bodies --json] [--show-receipts]
$P trace --store out/cart.sqlite --run-id cart-1 --source app_broken/cart.prm   # no positions (closure differs)
# README notes.prm block and apps/README blocks: extracted from the copied documents and run
# literally (readme_notes/durable-run.sh, appsrun/{setup,indexer,add,reserve,read,enqueue,worker}.sh)

# 6. lockfile and tamper (copy under app_lock/)
$P lock app_lock/cart.prm --json
$P check|run app_lock/cart.prm ... --lock app_lock/primordial.lock        # ok
# edit app_lock/pricing.prm, then:
$P check|run|compile ... --lock app_lock/primordial.lock                 # E_LOCK_MISMATCH Locked module pricing has changed
$P run app_lock/cart.prm --input-file app_lock/items.json --json         # runs ("449 USD"): lock optional without --lock
$P lock app_lock/cart.prm --update --json                                # updated, changed [pricing]

# 7. store-info and migrate
$P store-info --store out/native.sqlite [--json]
$P migrate --store out/native.sqlite --to meta-1                         # migrated, backup .pre-meta-1.bak
$P migrate --store out/native.sqlite --to meta-1 --json                  # unchanged
$P migrate --store out/native.sqlite --to meta-2 --json                  # E_MIGRATION_UNKNOWN
$P store-info --store language/out/remembrance.sqlite --json             # user_version 1, primordial-core-1
```

## Prioritized documentation defects

All are documentation changes; none is environmental. None blocked a step.

1. **(low, wrong) README "Install as a package": "`primordial --help` lists the seventeen
   subcommands but describes only nine of them, so here is the inventory".** The installed
   `--help` now describes all seventeen (1d). The inventory that follows is correct and useful;
   only the motivating clause is stale. Fix: "lists the seventeen subcommands with a one-line
   description each; the inventory below adds what each one is for" or drop the clause.
2. **(low, wrong) README `fmt` paragraph: "every shipped `.prm` passes `fmt --check`".** The
   three shipped `examples/rejected/*.prm` are refused by `fmt --check` with their intended
   diagnostics (`E_TYPE`, `E_EFFECT_MISSING`, `E_CONSUMED`), because `fmt` requires a program
   that checks (8a'). SPEC-v1's own list (syntax inventory, `collections.prm`, `apps/*.prm`,
   `remembrance.prm`) is exact. Fix: "every shipped program that checks passes `fmt --check`"
   or name the four locations as SPEC-v1 does.
3. **(low, ambiguous) README contract paragraph calls `proofs/examples/inventory-reserve.json`
   "the shipped example".** `proofs/` is in neither the wheel nor the sdist (8w); the install
   caveat lists examples, apps, specs and `design/` but not `proofs/`. Fix: add `proofs/` to the
   repository-only list, or say "the example in the repository".
4. **(low, missing) `if` is an expression, not a statement.** SPEC-v1 lists
   `if ... { return ...; } else { return ...; }` under "Expressions" and the block rule allows
   only `let` and one `return`, so `return if c { return a; } else { return b; };` is the
   only form; a statement-level `if` is `E_PARSE` "Expected 'return', found 'if'" (8m''). A new
   user reading the inventory writes the statement form first. Fix: one `if` example in the
   syntax inventory (the shipped `apps/inventory.prm` has several) and a repair-guide row for
   that `E_PARSE` message.
5. **(low, missing) Multi-field union constructors.** The SPEC shows only `Found(T)`; the JSON
   encoding's plural `values` hints at more. `Product(Text, I64)` with pattern
   `Product(name, cents)` works and encodes as `"values": ["milk", 199]` (2a, 2b). One sentence
   in the syntax inventory would save a guess.
6. **(low, missing) The README's contract paragraph does not say what `contract check --inputs`
   takes, and the pinned Lean has no install note.** Inputs are the specification entry's
   parameters (`{"stock":12,"amount":5}` for `reserve_stock`), not the program's `main` input;
   a wrong-shaped object is `E_CONTRACT_SCHEMA` "Unexpected or missing contract fields" (8c'',
   8c'''), a message that points at the specification rather than the inputs (product, low).
   The README names "the pinned Lean 4.35.0" but not where a new user obtains it; this tester
   used the path from the lane instruction. Also `init-authority` must create the directory
   itself (`E_HOST_IO` on an existing one; a pre-made directory without mode 0700 is
   `E_CONTRACT_AUTHORITY`), which the README does not state.
7. **(low, stale hedge) apps/README: "The native compiler is a separate roadmap gate."** The
   README documents `compile` for general programs and this trial compiled a two-module program;
   the sentence reads as if native compilation did not exist. Not wrong as a statement about
   gates; worth a cross-reference to the README compile section. (The apps were not compiled in
   this trial.)
8. **(observation, not a defect) Warm-cache compile time.** 36.6 s wall for the first compile of
   this session against the README's "about 14 s on an Apple Silicon laptop with a warm cache";
   the shared cache had to rebuild the runtime crate (its sources had changed since the cache was
   last used). The statement is qualified and the second compile reused the build. No change
   required; "about 14 s once the runtime crate is cached" would be more precise.

## What the docs got right (verified in this session)

- Install block verbatim; the four predicted setuptools warnings; `unzip -l … | grep native_src`
  lists the Rust sources; installed command works from `/private/tmp` with `PYTHONPATH` unset;
  wheel and sdist carry no `design/`; the sdist carries README, SPEC, SPEC-v1, apps and examples.
- The lock rule, now stated in README, SPEC-v1 and apps/README, is exactly what both engines do:
  `E_LOCK_REQUIRED` with the quoted message before any store exists; resuming and replaying
  need no lock; `check`, pure `run` and `compile` take it optionally; v0.1 is `E_ARGUMENT` with
  the quoted message; `lock` writes beside the entry, `--output` elsewhere, `E_LOCK_EXISTS` with
  the quoted message, `--update` reports `changed`; `E_LOCK_MISMATCH` / `E_LOCK_MISSING` /
  `E_LOCK_INVALID` on both engines, "Closure hash differs from lock" on the binary.
- README `notes.prm` and apps/README walkthroughs, extracted from the edited documents and run
  literally, produce the documented statuses and values (paused/complete/replay; stock 12 v1,
  7 v2; sequence 0; mailbox version 2; `WorkReceipt`; `E_MAILBOX_EMPTY` at version 2; the
  `version` entries return 2; indexer answers `green`→doc-a/doc-c, `blue`→none, `🜂`→doc-a,
  `red`→doc-c).
- SPEC-v1 syntax inventory checks, formats and runs; the reserved-name list (`Missing` →
  `E_DUPLICATE`), trailing comma and leading-zero `E_PARSE`, `List<I64>= []` kept by `fmt`,
  default module root and the `--root app/..` example, `E_IMPORT` without a module name,
  recursion bound (`count(255)` completes, `count(256)` is `E_RECURSION`, `--depth-limit 0` is
  `E_BUDGET`), `text_split("")` `E_ARGUMENT`, `parse_i64("-0")` = 0, `list_get` Err vs `xs[i]`
  `E_BOUNDS`, `E_INPUT_OPAQUE`, 16 MiB input file read and 16 MiB + 1 byte `E_LIMIT` on both
  engines.
- Repair guide rows for `E_TYPE`, `E_EXHAUSTIVE`, `E_IMPORT`, `E_LOCK_*`, `E_HOST_REQUIRED`,
  `E_PERMISSION` (both messages), `E_RUN_MISMATCH`, `E_STORE_SCHEMA`, `E_MIGRATION_UNKNOWN`
  matched the diagnostics and their repairs worked.
- Grants: `--allow` with `--capabilities` → `E_CONFIG`; unknown effect → `E_GRANT_UNKNOWN`;
  `{"store.read": ["other"]}` → `E_PERMISSION` "Host did not grant store.write on default";
  refusal before the store is opened; store directory missing → `E_HOST_IO`.
- Compile section in detail: backend, JSON fields (`cleared_environment`, `rustflags_channel`,
  `release_profile`, `path_remap`, `notices` with `complete`/116 packages), `--no-notices`
  → `null` and the same binary, `--emit-ir` + `verify` → `verified` `primordial-ir-1`,
  `--lock` on compile, `E_HOST_IO` "Native output already exists", binary options including
  `--timing`, `--fuel`, `--depth-limit`, `--json`, `runtime-inspect` subcommand, `E_ARGUMENT`
  for `--help` and `--root`, `E_INPUT`, exit 0 for paused/complete and 1 for error, cross-engine
  resume/replay, same `E_PERMISSION` text.
- `inspect`/`runtime-inspect`/`trace` as described, including the read-only mode line, hidden
  bodies, redaction note, `paused` status text, and that the journal holds no diagnostic.
- `store-info`/`migrate` as described; v0.1 walkthrough (check, paused 4/8, paused 7/8, complete,
  replay, `inspect`), v0.1 IR compile/verify and the `rustc` checker, the three rejected
  examples (exit 1 each), the collections example (6; `true` → `E_INPUT_TYPE`), `notices
  --output DIR` → `complete`, and the contract workflow (`E_PROOF_TOOL` without `--lean`,
  `approved` with `program_hash`/`spec_hash`, `contract_checked` with the value,
  `E_REFINEMENT` "Input violates refinement: stock", `E_CONTRACT_APPROVAL` after a source
  edit, `prove` → 35 cases with axioms listed).
- LICENSE/NOTICE/CONTRIBUTING are consistent with the README's licensing paragraph; every file
  CONTRIBUTING names exists in the checkout.

## Limits

- One machine (Apple Silicon macOS, Darwin 27.0.0), one Python (3.11.17), one Rust toolchain
  (Homebrew 1.99.1), the shared Cargo cache; cold-cache build time not measured.
- Only the offline `extractive-stub-v1` adapter was in play; my program used `remember`,
  `checkpoint`, `publish` only. `derive`, child jobs, `read_text`, `--foreign-registry`,
  `--child-grants`, `--provider claude`, `reconcile`, `lsp`, `package`/`package-compare`,
  `--emit-rust`, `--stop-after`, crash injection and `E_LOCK_ESCAPE`/`E_LOCK_COLLISION` were
  not exercised. `state.*` and `mailbox.*` were exercised only through the apps/README
  walkthrough.
- The documents were copied at the start of the session; concurrent edits by other lanes after
  that point are not reflected. The `--help` descriptions and the binary's `--lock` support are
  product changes made by other lanes since the second trial; this report describes the
  working tree as copied.
- The contract probe used a Lean path from the lane instruction, not from the documents.
- No test file under `language/tests/` was run by this lane; nothing was committed; no file
  outside `language/validation/docs_revalidation_r1/` was written in the repository. Scratch
  (venv, wheel, sdist, binaries, stores, locks, probes, raw transcript) remains under
  `/private/tmp/docs_r2/reval_r1/`.

## Shared record snippets

For `language/VALIDATION.md` (not edited by this lane):

> **VAL-F-DOCS revalidation r1 (2026-10-27): all seven first-use steps completed from the
> public documents alone; the blocking lock-rule defect and the eight secondary defects of the
> second trial are closed (README `notes.prm` and apps/README walkthroughs run literally as
> written; the compiled binary now applies the same lock rule as `primordial run`; `fmt
> --check` passes on every shipped program that checks; SPEC-v1 inventory checks). The gate's
> "no wrong statements" clause is missed by two stale README sentences ("`--help` describes
> only nine" — all seventeen are described; "every shipped `.prm` passes `fmt --check`" — the
> rejected examples do not). Recorded as FAIL (narrow); a two-sentence edit and a rerun of
> step 1 would close it. Report: `language/validation/docs_revalidation_r1/report.md`,
> transcript beside it.

For `language/REMEMBRANCE.md` (not edited by this lane):

> 2026-10-27, VAL-F-DOCS revalidation r1 (fresh-context tester): the documents and both engines
> now say and do the same thing about lockfiles, and every public walkthrough runs as printed.
> What remains are two sentences that were true when written and became false as other lanes
> improved the product tonight (`--help` descriptions, formatter layout). When a document
> describes a product gap, it should name the gap in a way that stays true after the gap is
> fixed, or the fixer should edit the sentence in the same change.
