# VAL-F-DOCS revalidation r2: fresh-context first-use test after the third documentation repair

Date: 2026-10-27. Lane: VAL-F-DOCS (`ops/contracts/VAL-F-DOCS.md`), revalidation round 2 after
`reports/docs_repair_3.md`. Tester: a fresh-context agent (Claude) that read only the public
documents a new user sees (`language/README.md`, `SPEC.md`, `SPEC-v1.md`, `apps/README.md`,
`ROADMAP.md`, `LICENSE`, `NOTICE`, `CONTRIBUTING.md`, `pyproject.toml`, `MANIFEST.in` and the
sources and fixtures they link), plus, as the lane instruction required, the earlier report
`validation/docs_revalidation_r1/report.md` and the repair receipt `reports/docs_repair_3.md`.
No other receipt, REMEMBRANCE, ops/, design/ or validation/ file was read. Work directory:
`/private/tmp/docs_r2/reval_r2/` (left in place; nothing from the earlier trials under
`/private/tmp/docs_r2/` was reused). The full command log is in [transcript.md](transcript.md);
labels such as `4e` or `L2` below refer to it.

**Verdict: PASS. All seven first-use steps were completed from the public documents alone, with
no detour and no wrong statement encountered. Every defect of revalidation r1 (seven defects and
one observation) is closed and was re-verified against a wheel built and installed in this
session. A fresh adversarial pass over the repaired sentences (the `if` rules, multi-field
constructors, the contract paragraph, the `fmt` sentence, the `proofs/` caveat, the apps/README
compile paragraph) found every quoted message and claimed behavior as stated. Eight low-severity
documentation gaps remain (one imprecision, the rest missing detail); none affected a step.**

The one imprecision, stated up front so the owner can read the gate as strictly as they wish:
README and SPEC-v1 say the compiled binary performs the reference's `E_LOCK_MISSING` /
`E_LOCK_INVALID` / `E_LOCK_SCHEMA` checks with the "same messages". The codes are the same and
`E_LOCK_INVALID` ("Lockfile hash does not match its content") and `E_LOCK_SCHEMA` ("Unsupported
lockfile schema") are byte-identical on both engines; `E_LOCK_MISSING` for an unreadable lockfile
path shares its stem ("Lockfile cannot be read: ") but carries each engine's own OS-error text
(`[Errno 2] No such file or directory: 'app/nonexistent.lock'` from the reference, `No such file
or directory (os error 2)` from the binary) (L1). I do not count this as a wrong statement, since
the code, the meaning and the stem agree and nothing in the documents quotes the suffix; it is
listed as defect 1 below with a one-clause fix.

## Toolchain actually used

- Python: `~/.local/bin/python3.11` (3.11.17, setuptools 84.0.0) for the build and the venv; the
  README's `python3.11` block was run as written.
- Installed CLI: `/private/tmp/docs_r2/reval_r2/venv/bin/primordial` 0.1.0 (`$P` below), always
  with `PYTHONPATH` unset, from `/private/tmp` or the work directory (1c, 1d).
- Cargo 1.99.1 (Homebrew), `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
  `--offline --locked`; rustc 1.99.1 (4a).
- Lean 4.35.0 at `/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean` for
  the contract probe only. The README names the pinned release archive and its URL but gives no
  install step, so the executable's location came from the lane instruction (defect 5).
- Documents and sources: an `rsync` copy of the working tree's `language/` at
  `/private/tmp/docs_r2/reval_r2/language/`, taken at the start of the session (README: build
  from a copy to keep `build/` and `*.egg-info` out of the checkout).

## Closure of the r1 defects (validation/docs_revalidation_r1)

| # | r1 defect | Status | Evidence this session |
|---|---|---|---|
| 1 | (wrong) README: "`--help` ... describes only nine" | **closed** | README now says "lists the seventeen subcommands with a one-line description each". Installed `primordial --help` from `/private/tmp`: 17 subcommands, 17 descriptions; every `primordial NAME --help` answers (1d, 1e). |
| 2 | (wrong) README: "every shipped `.prm` passes `fmt --check`" | **closed** | README now: "every shipped program that checks passes `fmt --check`" naming the four locations, and the three `examples/rejected/*.prm` return their diagnostics. Verified: `changed: false` on `collections.prm`, `remembrance.prm`, four `apps/*.prm --root apps`; `E_TYPE`, `E_EFFECT_MISSING`, `E_CONSUMED` on the rejected three (F1). Residual ambiguity only (defect 6): the repository-only `proofs/examples/pure_scope.prm` checks but is `E_FORMAT` (L2). |
| 3 | (ambiguous) README called `proofs/examples/inventory-reserve.json` "the shipped example" | **closed** | Install caveat lists `proofs/` as repository-only; contract paragraph says "in the repository (not in the wheel or sdist)". Wheel and sdist: 0 `design/` or `proofs/` members; wheel holds `primordial/proof_resources/ContractModel.lean` only (1a, 1b). |
| 4 | (missing) `if` is an expression, not a statement | **closed** | SPEC-v1 inventory has `fn sign` with `return if ... ;`; prose states the rule and three `E_PARSE` messages; repair row added. Observed exactly: block beginning `if` → `E_PARSE` "Expected 'return', found 'if'" (4:3); no `else` → "Expected 'else', found ';'"; bare `{ 1 }` → "Expected 'return', found '1'"; `let label: Text = if ...` checks and runs ("negative") (A1). My own program used the `return if` form first time (2a). |
| 5 | (missing) multi-field union constructors | **closed** | Inventory has `union Item { Product(Text, I64), Note(Text) }` and `fn cents`; prose covers zero-or-more fields, `E_ARITY`, encoding. Observed: `Product(name, 199)` → `"values": ["milk", 199]`; `Read()` → `"values": []`; pattern `Product(name)` → `E_ARITY` "Pattern payload arity mismatch" (7:5); wrong `values` count → `E_INPUT_TYPE` "Runtime value does not match example::Item" (A1, F2). My program's `Borrow(Text, I64)`/`Audit()` worked first time (2a, 2b). |
| 6 | (missing) contract paragraph: `--inputs` shape, Lean source, `init-authority` rule | **closed** (install-step residual, defect 5) | Every new statement observed: existing dir → `E_HOST_IO` "[Errno 17] File exists: 'ctr/pre'"; hand-made 0755 dir → `E_CONTRACT_AUTHORITY` "Authority directory must be private (0700)"; dir inside `--root` → "...must be outside and separate from implementation root"; fresh dir → `authority_created`, `drwx------`, `signing.key` 0600 (C1). `approve` without `--lean` → `E_PROOF_TOOL` "Proof-bearing approval requires explicit pinned Lean path"; with it → `approved`, `program_hash cd7de553…`, `spec_hash 060ef750…`, 35 cases (C2). `check --inputs` with the `main` fixture, a missing key or an extra key → `E_CONTRACT_SCHEMA` "Unexpected or missing contract fields"; `{"stock":12,"amount":5}` → `contract_checked`, `Ok(7)`; `{"stock":-1,...}` → `E_REFINEMENT` "Input violates refinement: stock"; without `--lean` → `E_PROOF_TOOL` "Proof-bearing check requires explicit pinned Lean path"; after a source edit → `E_CONTRACT_APPROVAL` "Approval does not match current program_hash" (C3, C2). `prove` → 35 cases, toolchain "Lean (version 4.35.0 ...)"; `--lean /usr/bin/true` → `E_PROOF_TOOL` "Lean 4.35.0 is required" (C2). |
| 7 | (stale hedge) apps/README: "The native compiler is a separate roadmap gate" | **closed** | New opening paragraph says each program compiles natively and names the command. Run literally: `compile language/apps/indexer.prm --root language/apps --output indexer-native` → `compiled` (18.5 s); `env -i PATH=/nonexistent ./indexer-native --input-file .../index.json` → value equal to the reference CLI's; `inventory.prm` → `compiled` (2.7 s, cached); the binary replays `read-1` from the CLI's store, refuses new `read-2` without `--lock`, completes it with `--lock language/out/inventory.lock` (W5). |
| 8 | (observation) "about 14 s ... with a warm cache" | **confirmed** | README's `notes.prm` compiled in 14.28 s wall (N1). My two-module program took 24.4 s as the session's first compile (4a); the indexer 18.5 s; a cached recompile 2.7 s (W5). |

## Per-step table

| # | Step | Done | Docs sufficient | Docs wrong | Docs missing | Notes |
|---|---|---|---|---|---|---|
| 1 | Build wheel, install into fresh venv, run CLI from an unrelated directory without PYTHONPATH | yes | yes | no | no | README install block verbatim with `python3.11`: wheel built, the four predicted "absent from the `packages` configuration" warnings appeared, `unzip -l ... | grep native_src` lists 23 members (1a, 1b). Venv + `pip install --no-index --no-deps`; `primordial --version` → `0.1.0` and `--help` from `/private/tmp` with `PYTHONPATH=<>` (1c, 1d). sdist carries README, SPEC, SPEC-v1, apps, examples and no `design/`/`proofs/` (1b). |
| 2 | New application with a record, a union, a match and an imported module | yes | yes | no | minor | `shelf.prm` (record `Book`, two functions) imported by `library.prm` (union `Event { Borrow(Text, I64), Return(Text), Audit() }`, union and list matches, an `if` expression, qualified `shelf::Book` type and record literal, pure `main`, durable `persist`). Checked, ran ("Dune x-1 overdrawn") and passed `fmt --check` at the first attempt, written from the SPEC-v1 inventory alone (2a–2c). Missing (low): nothing the SPEC says about qualified record literals (`shelf::Book { ... }`); it worked as guessed. |
| 3 | Deliberate type error, repaired with the documented guide only | yes | yes | no | minor | `copies - who` (Text operand) → `E_TYPE` "Expected Text, received I64" at the `-` (8:34) (3a). Repair per the guide row ("explicitly parse text and match its Outcome"): `parse_i64(who)` with only an `Ok` arm → `E_EXHAUSTIVE` "Missing cases: Err" (guide row) (3b); `Err` arm added → checked, ran, `fmt --check` passes (3c). Minor (defect 7): the guide row reads "expected I64, received Text"; a binary operator with a Text right operand reports the mirror image at the operator, which points the reader at the wrong operand. |
| 4 | Compile natively; run the binary with an empty environment exactly as the docs say | yes | yes | no | no | `compile app/library.prm --output library-native --json` → `compiled`, `rust-aot-erased-1`, `cleared_environment: []`, `rustflags_channel`, pinned `release_profile`, notices `complete` (116 packages, 121 files) (4a). `env -i PATH=/nonexistent ./library-native --inputs '...'` → one JSON line, exit 0; `--input-file`, `--json` (same output), `--entry status`, `--timing` (one JSON line on stderr), `--fuel`, `--depth-limit` as documented; `--help` → `E_ARGUMENT` "Unknown or incomplete option --help"; `--root` → the README's exact message; no inputs → `E_INPUT` (4b). Lock rule on the binary as README states: `E_LOCK_REQUIRED` with nothing created (4d), `--lock app/primordial.lock` → `paused` (4e), CLI resumes → `complete` (4f), binary replays without lock (4g); wrong closure → `E_LOCK_MISMATCH` "Closure hash differs from lock"; ungranted → same `E_PERMISSION` text on both engines (4h); `runtime-inspect` subcommand (4i). `--no-notices --emit-ir --lock` → `notices: null`, no `.notices/`, IR `verified`, binary byte-identical to the first and to a third compile (V2b). |
| 5 | Durable general run: pause, resume, replay; inspection and trace commands | yes | yes | no | minor | Without `--lock`: `E_LOCK_REQUIRED` exit 1, no store file (5a). With `--lock`: `paused` → `complete` with Receipt → replay with and without `--lock` (5b). Changed inputs or entry → `E_RUN_MISMATCH`; second ID without lock → `E_LOCK_REQUIRED` (5c). `runtime-inspect` dumps identity/journal/outbox; `inspect` → `E_STORE_SCHEMA` "Store schema is not Primordial Core v1" as documented (5d). `trace`: status, calls, hidden bodies note, redaction note, journal-holds-no-diagnostic note; `--source app/library.prm` maps `library:40:34`, `41:22`, `42:10`; a non-matching source gives no positions; `--show-bodies --show-receipts --json`; a paused run → `paused` with its explanation; the binary's store traced with positions (5e, 5f). README `notes.prm` block extracted and run literally: `created`, `paused`, `complete`, replay, `E_LOCK_MISMATCH` "Locked module notes has changed" after an edit, `lock --update` (N1). apps/README blocks run literally (W2, W3, W4): add-1 paused/12 v1/replay; reserve-1 paused/7 v2; read-1 7 v2; `version` → 2; enqueue `Ok(0)`; worker paused/paused/`WorkReceipt`/replay; mailbox version 2; a request with `expected` 2 → `Err E_MAILBOX_EMPTY`; indexer answers `green`→doc-a/doc-c, `blue`→none, `🜂`→doc-a, `red`→doc-c. Missing (defects 2, 3): a v0.1 store without `--source` traces as `undetermined`, a status the README does not list; a scoped-grant refusal happens after the store and run row exist. |
| 6 | Create and verify a lockfile; see a tampered module rejected | yes | yes | imprecise (defect 1) | no | `lock` → `created`, `primordial.lock` beside the entry, modules `["library","shelf"]`, relative paths only, `schema primordial-lock-1`; again → `unchanged` (4c). After editing `shelf.prm`: `check`, pure `run`, durable `run` and `compile --lock` all `E_LOCK_MISMATCH` "Locked module shelf has changed"; no store and no binary created (6b). Without `--lock` the edited program runs: the lock is optional for pure runs (6c). `lock --update` → `updated`, `changed: ["shelf"]` (6c). Moved module → `E_LOCK_MISSING` "Locked module shelf is missing at shelf.prm"; second program at the default path → `E_LOCK_EXISTS` "Lockfile exists and differs; pass --update to replace it"; `--output` resolves it; v0.1 `--lock` → `E_ARGUMENT` "Lockfiles apply to general module programs, not v0.1 workflows" (6d). Corrupted `closure_hash`, module `sha256`, `lock_hash` or module `path` → `E_LOCK_INVALID` "Lockfile hash does not match its content" on both engines; unknown `schema` → `E_LOCK_SCHEMA` "Unsupported lockfile schema" on both (L1, L2). |
| 7 | `store-info` and `migrate` on my store | yes | yes | no | no | `store-info` (text and `--json`) on the binary-created store: `user_version 2`, `primordial-general-2`, eleven tables with row counts, `migrations: []` (7a). `migrate --to meta-1` → `migrated`, backup `out/native.sqlite.pre-meta-1.bak` with hash, `user_version` unchanged, `store_meta` (4 rows) and `store_migrations` (1) added; repeat → `unchanged`; `--to meta-2` → `E_MIGRATION_UNKNOWN` "Unknown migration meta-2; supported: meta-1"; nonexistent store → `E_HOST_IO` "Store does not exist", nothing created (7b). Both engines replayed `native-1` on the migrated store and `trace` read it (7c). v0.1 store → `user_version 1`, `primordial-core-1` (V1). |

## Exact commands (abbreviated; the transcript has every command with its full output)

`$P` = `/private/tmp/docs_r2/reval_r2/venv/bin/primordial`, always with `PYTHONPATH` unset; cwd
`/private/tmp/docs_r2/reval_r2` unless shown. The application sources (`app/shelf.prm`,
`app/library.prm`, `app/events.json`) are printed in the transcript under `[2-sources]`.

```sh
# 1. build + install (README "Install as a package", run as written with python3.11)
cd language
python3.11 -c "from setuptools import build_meta; build_meta.build_wheel('dist')"
python3.11 -m venv /private/tmp/docs_r2/reval_r2/venv
/private/tmp/docs_r2/reval_r2/venv/bin/pip install --no-index --no-deps dist/primordial_language-*.whl
cd /private/tmp && $P --version && $P --help          # 0.1.0; 17 subcommands with descriptions

# 2. new application
$P check app/library.prm --json                      # checked, modules [library, shelf]
$P run app/library.prm --input-file app/events.json --json   # "Dune x-1 overdrawn"
$P fmt app/library.prm --check --json; $P fmt app/shelf.prm --check --json   # changed: false

# 3. type error and repair (copy under app_broken/): `copies - count` -> `copies - who`
$P check app_broken/library.prm --json               # E_TYPE Expected Text, received I64 (8:34)
# guide row: parse the text and match its Outcome; first with only an Ok arm
$P check app_broken/library.prm --json               # E_EXHAUSTIVE Missing cases: Err
# add the Err arm
$P check app_broken/library.prm --json && $P run app_broken/library.prm --input-file app_broken/events.json --json

# 4. native compile and empty-environment run
export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
$P compile app/library.prm --output library-native --json          # compiled, 24.4 s wall
env -i PATH=/nonexistent ./library-native --inputs "$(cat app/events.json)"   # one JSON line, exit 0
env -i ./library-native --input-file app/events.json --json
env -i ./library-native --help                                     # E_ARGUMENT ... --help
env -i ./library-native                                            # E_INPUT
env -i ./library-native --input-file app/events.json --timing 2>timing.err
$P lock app/library.prm --json                                     # created, app/primordial.lock
env -i ./library-native --entry persist --input-file app/events.json --store out/native.sqlite \
  --run-id native-1 --allow store.read,store.write,outbox.write    # E_LOCK_REQUIRED, exit 1, no store
env -i ./library-native ... --run-id native-1 --allow ... --lock app/primordial.lock   # paused, exit 0
$P run app/library.prm --entry persist --input-file app/events.json --store out/native.sqlite \
  --run-id native-1 --allow store.read,store.write,outbox.write --json   # complete (CLI resumes)
env -i ./library-native ... --run-id native-1 --allow ...          # complete (binary replays, no lock)
env -i ./library-native ... --run-id native-2 --allow ... --lock app_broken/primordial.lock   # E_LOCK_MISMATCH
env -i ./library-native runtime-inspect --store out/native.sqlite --run-id native-1
cd language && $P compile ../app/library.prm --emit-ir out/library.ir --no-notices \
  --output out/lib3-native --lock ../app/primordial.lock --json && $P verify out/library.ir --json
cmp out/lib3-native ../library-native                              # byte-identical

# 5. durable run under the reference CLI, inspection, trace
$P run app/library.prm --entry persist --input-file app/events.json --store out/library.sqlite \
  --run-id lib-1 --allow store.read,store.write,outbox.write --json          # E_LOCK_REQUIRED, no store
$P run ... --run-id lib-1 --allow ... --lock app/primordial.lock --json      # paused; again: complete
$P run ... --run-id lib-1 --allow ... --json                                 # complete (replay, no lock)
$P run ... --inputs '{...,"events":[]}' --run-id lib-1 --lock ... --json     # E_RUN_MISMATCH
$P runtime-inspect --store out/library.sqlite --run-id lib-1
$P inspect --store out/library.sqlite --run-id lib-1 --json                  # E_STORE_SCHEMA (documented)
$P trace --store out/library.sqlite --run-id lib-1 [--source app/library.prm] [--show-bodies --show-receipts --json]
$P trace --store out/library.sqlite --run-id lib-1 --source app_broken/library.prm   # no positions
# README notes.prm block and apps/README blocks: extracted from the copied documents with awk,
# `python3 -m primordial` replaced by $P, run literally (readme_notes/durable-run.sh, appsrun/)

# 6. lockfile and tamper (copy under app_lock/)
$P lock app_lock/library.prm --json
$P check app_lock/library.prm --lock app_lock/primordial.lock --json          # checked
# edit app_lock/shelf.prm (" x" -> " copies="), then:
$P check|run|run --store|compile ... --lock app_lock/primordial.lock          # E_LOCK_MISMATCH Locked module shelf has changed
$P run app_lock/library.prm --input-file app_lock/events.json --json          # runs (lock optional without --lock)
$P lock app_lock/library.prm --update --json                                  # updated, changed [shelf]
# corrupt copies of the lock (closure_hash, module sha256, lock_hash, module path, schema):
$P check app_lock/library.prm --lock app_lock/corruptN.lock --json            # E_LOCK_INVALID / E_LOCK_SCHEMA
env -i ./library-native ... --lock app_lock/corruptN.lock                     # same codes and messages

# 7. store-info and migrate
$P store-info --store out/native.sqlite [--json]
$P migrate --store out/native.sqlite --to meta-1                              # migrated, backup .pre-meta-1.bak
$P migrate --store out/native.sqlite --to meta-1 --json                       # unchanged
$P migrate --store out/native.sqlite --to meta-2 --json                       # E_MIGRATION_UNKNOWN
$P store-info --store language/out/remembrance.sqlite --json                  # user_version 1, primordial-core-1
```

## Fresh adversarial pass (beyond the seven steps)

Each statement below was taken from the repaired text and tested; "as stated" means the observed
code, message or value is the one the document gives.

- SPEC-v1 syntax inventory extracted literally (plus a two-line `utilities.prm`): checked, `fmt
  --check` `changed: false`, `main` with `{"input":[7]}` → 7, `--entry sign {"n":-4}` → -1,
  `--entry cents` with a `Product` → 199, one-value `Product` → `E_INPUT_TYPE`, empty list →
  `E_BOUNDS` "List index out of bounds" (F2). As stated.
- `007` → `E_PARSE` "Integer literal has a leading zero"; trailing comma in a record declaration →
  `E_PARSE` ("Expected identifier"); `List<I64>= []` kept by `fmt`; a user union with a `Missing`
  case → `E_DUPLICATE` "Binding/declaration shadows builtin Missing" (A1, F2). As stated.
- Imports: `--root app/..` → `E_IMPORT` "Missing or escaping module" at 0:0 with `module: null`;
  `--root app` checks; a root that does not contain the entry → `E_IMPORT` "Missing or escaping
  module" (the SPEC's "Entry source escapes package root" was not the message I saw for that
  case, but the SPEC's main rule, "resolves to no file under the root", also covers it, since the
  entry itself is then outside the root); `import shelf2;` → "Missing or escaping module"; a file
  declaring another name → `E_IMPORT` "Expected module shelf, found shelfx" (A2). As stated.
- Grants: `remember` without a store → `E_HOST_REQUIRED` "remember requires a granted host
  runtime"; `{"store.read": ["other"]}` → `E_PERMISSION` "Host did not grant store.write on
  default"; `--allow store.read` only → "Host has not granted: outbox.write, store.write";
  unknown effect → `E_GRANT_UNKNOWN` "Unknown effect: network.send"; `--allow` with
  `--capabilities` → `E_CONFIG` "Use either scoped capabilities or --allow, not both"; missing
  store directory → `E_HOST_IO` (A3). As stated. The README's "refused before the store is
  opened" for the unscoped `E_PERMISSION` holds: no store file for a fresh path on either engine
  (G1). The scoped refusal is different and undocumented (defect 3).
- Recursion bound: `count(255)` completes, `count(256)` → `E_RECURSION`; `--depth-limit 0` →
  `E_BUDGET` "Positive fuel and depth1..256 required"; `--depth-limit 3` → `E_RECURSION` (X1).
  As stated.
- `--input-file` of exactly 16 MiB is read by both engines; 16 MiB + 1 byte → `E_LIMIT` "Host
  input file exceeds 16 MiB" on both (X1). As stated.
- `reconcile` without `--attest` → `E_RECEIPT_UNVERIFIED` on both engines; with `--attest`
  against a receipted address → `E_RECEIPT_IDENTITY` "Receipt does not bind this original
  intent" (R1). As stated (the README's "without it the command is `E_RECEIPT_UNVERIFIED`").
- v0.1 walkthrough: `check`, paused 4/8, paused 7/8, complete, replay; `inspect` reads it;
  `runtime-inspect` on it → `E_STORE_SCHEMA` "Expected general schema2 store"; `compile` to
  `.pir`, `verify`, `rustc` checker → `verified`; the three rejected examples exit 1 with their
  diagnostics; `collections.prm` with `true` → `E_INPUT_TYPE`; `notices --output` → `complete`,
  116 packages (V1). As stated.
- `package --source language --output DIR` → `built`, wheel + sdist + `raw/` + `build-receipt.json`;
  `package-compare` of two runs → `identical: true` (`raw_sdist_identical: false`, as README's
  "raw backend output is kept" implies) (K2). As stated. Observation: the receipt records
  `setuptools 79.0.1` (the venv's), although README and `pyproject.toml` require 80.9+; the build
  still succeeded (defect 8).
- Every relative link in README, SPEC-v1, apps/README and CONTRIBUTING resolves in the checkout
  (31 targets, including `../ops/RESUME.md`, `../ops/STATUS.md`, twelve `design/*.md`,
  `proofs/README.md`); every file CONTRIBUTING names exists; `ops/lean-toolchain-receipt.json`
  exists (K1). LICENSE is Apache-2.0; NOTICE's scope matches the README licensing paragraph.

## Prioritized documentation defects

All are documentation changes (one notes a product detail the documents could name); none is
environmental and none blocked a step. Severity is low throughout.

1. **(low, imprecise) README compile section and SPEC-v1 lock paragraph: the binary performs the
   reference's `E_LOCK_MISSING`, `E_LOCK_INVALID`, `E_LOCK_SCHEMA` checks with "same messages" /
   "the same codes and messages".** `E_LOCK_INVALID` and `E_LOCK_SCHEMA` are byte-identical on
   both engines. `E_LOCK_MISSING` for an unreadable lockfile path is "Lockfile cannot be read:
   [Errno 2] No such file or directory: 'app/nonexistent.lock'" on the reference and "Lockfile
   cannot be read: No such file or directory (os error 2)" on the binary (L1). Fix: "same codes
   and messages (an unreadable lockfile path carries each engine's own OS error text after
   `Lockfile cannot be read:`)".
2. **(low, missing) README trace paragraph: a v0.1 (schema-1) store traced without `--source`
   reports `status: undetermined`.** The README lists complete, paused, uncertain and error and
   says "Legacy schema-1 stores trace by step"; SPEC-v1 says "with the same rules". Observed:
   "status: undetermined — legacy journals record no run result; pass --source to distinguish
   complete from interrupted"; with `--source language/examples/remembrance.prm` → "status:
   complete — every declared step has a receipt and the last is return" (V1, L2). Fix: one
   sentence naming `undetermined` and the `--source` remedy for schema-1 stores.
3. **(low, missing) README grants paragraph: a scoped (`--capabilities`) refusal is decided at the
   first host operation, after the store and the run identity exist.** The unscoped refusal
   ("Host has not granted: ...") happens before the store is opened, as README says, on both
   engines (G1). The scoped refusal `E_PERMISSION` "Host did not grant store.write on default"
   leaves a store file with a run row that `trace` reports as `status: error` with zero calls; a
   later invocation of the same run ID with full grants then pauses and completes normally (G1,
   both engines). Fix: state where the scoped check happens and that the run row is created.
4. **(low, missing) apps/README worker section: "a new worker request at version 2 receives
   Outcome Err E_MAILBOX_EMPTY" needs the request's `expected` to be 2.** Reusing the shipped
   `worker.json` (`expected: 1`) under a new run ID gives the runtime diagnostic
   `E_VERSION_CONFLICT` "Mailbox version differs from expected version", not the Outcome (W3);
   `{"queue":"jobs","expected":2}` gives `Err E_MAILBOX_EMPTY` as the sentence says (W4). Fix:
   quote the request (`{"queue":"jobs","expected":2}`) and name `E_VERSION_CONFLICT` as what a
   stale `expected` produces.
5. **(low, missing) README contract paragraph names the pinned Lean archive and its URL but no
   install step.** A new user has the archive name and the SHA-256 location but not "extract it
   and pass `<dir>/bin/lean` as `--lean`"; this tester took the path from the lane instruction.
   Fix: one sentence on extracting the `.tar.zst` and the `bin/lean` path, or a pointer to
   `proofs/README.md` if it has one.
6. **(low, ambiguous) README `fmt` sentence: "every shipped program that checks passes `fmt
   --check`".** The parenthetical names the four shipped locations and those pass. The
   repository-only `proofs/examples/pure_scope.prm` checks but is `E_FORMAT` (L2). Under the
   README's own vocabulary (`proofs/` is "in the repository only") it is not shipped, so the
   sentence holds; a reader who treats the checkout as "shipped" will find a counterexample.
   Fix: "every program in those four locations" or format `pure_scope.prm`.
7. **(low, missing) SPEC-v1 repair guide: the `E_TYPE` row covers "expected I64, received Text",
   but a binary operator with a Text right operand reports the mirror image at the operator.**
   `copies - who` with `who: Text` → `E_TYPE` "Expected Text, received I64" at the `-` (3a),
   which points the reader at `copies` rather than `who`. The row's repair still applied. Fix:
   a clause that for operators the message names the right operand's type as expected, or
   (product, low) report the offending operand.
8. **(observation) `primordial package` built with the venv's setuptools 79.0.1** and recorded
   it in the receipt, although README says "Building needs setuptools 80.9+" and
   `pyproject.toml` declares `setuptools>=80.9` (K2, K3). The README's install block itself ran
   with 84.0.0. Either the stated minimum is conservative or `package` does not enforce the
   declared build requirement; the documents could say which.

Observations that are not defects: the "about 14 s" compile figure was reproduced exactly for
`notes.prm` (14.28 s); a first compile of a two-module program in this session took 24.4 s
and a cached recompile 2.7 s. `E_IMPORT` for an entry outside `--root` printed "Missing or
escaping module" rather than the SPEC's "Entry source escapes package root"; both are E_IMPORT
and the SPEC's import rule covers the case, so I did not count it as wrong, but the SPEC names a
message I did not manage to provoke (A2).

## What the docs got right (verified in this session)

- Install block verbatim; the four predicted setuptools warnings; `unzip -l | grep native_src`;
  installed command from `/private/tmp` with `PYTHONPATH` unset; 17 subcommands, 17 descriptions,
  every `NAME --help`; wheel and sdist contents exactly as the install caveat describes (no
  `design/`, no `proofs/`, `proof_resources/ContractModel.lean` only).
- The lock rule, in README, SPEC-v1 and apps/README, is what both engines do: `E_LOCK_REQUIRED`
  with the quoted message and nothing created; resume and replay need no lock; `check`, pure
  `run` and `compile` take it optionally; v0.1 → `E_ARGUMENT` with the quoted message; `lock`
  writes beside the entry, `--output` elsewhere, `E_LOCK_EXISTS` with the quoted message,
  `--update` reports `changed`; `E_LOCK_MISMATCH` ("Locked module X has changed" / "Closure hash
  differs from lock"), `E_LOCK_MISSING`, `E_LOCK_INVALID`, `E_LOCK_SCHEMA` on both engines; the
  lock holds relative paths only.
- README `notes.prm` and apps/README walkthroughs, extracted from the documents and run
  literally, produce the documented statuses and values, including the indexer's four query
  answers, stock 12 v1 and 7 v2, sequence 0, mailbox version 2, `WorkReceipt`, `E_MAILBOX_EMPTY`
  at `expected` 2, and the apps compiling natively with a binary and the CLI resuming each
  other's stores.
- SPEC-v1: the repaired inventory checks, formats and runs; the `if` rules and their three
  `E_PARSE` messages; multi-field constructors, their encoding, `E_ARITY` and `E_INPUT_TYPE`; the
  reserved-name list; leading zero and trailing comma; default module root and the `--root
  app/..` example; `E_IMPORT` without a module name and "Expected module X, found Y"; recursion
  bound and `--depth-limit`; `E_BOUNDS` for `xs[i]`; the 16 MiB input-file limit on both engines.
- Repair guide rows for `E_TYPE`, `E_PARSE` (if), `E_ARITY`, `E_EXHAUSTIVE`, `E_IMPORT`,
  `E_LOCK_*`, `E_HOST_REQUIRED`, `E_PERMISSION` (both messages), `E_RUN_MISMATCH`,
  `E_STORE_SCHEMA`, `E_MIGRATION_UNKNOWN` matched the diagnostics and their repairs worked.
- Compile section in detail: backend, JSON fields, `cleared_environment`, `rustflags_channel`,
  `release_profile`, notices `complete` with 116 packages, `--no-notices` → `null` and the same
  binary, `--emit-ir` + `verify`, `--lock` on compile, binary options including `--timing`,
  `--fuel`, `--depth-limit`, `--json`, `runtime-inspect` and `reconcile` subcommands,
  `E_ARGUMENT` for `--help` and `--root`, `E_INPUT`, exit statuses, cross-engine resume/replay,
  identical `E_PERMISSION` text; byte-identical binaries across three compiles on one toolchain.
- `inspect`/`runtime-inspect`/`trace` as described (read-only mode line, hidden bodies, redaction
  note, `paused` explanation, source positions only when the closure matches, journal holds no
  diagnostic); `store-info`/`migrate` as described, including the backup, unchanged
  `user_version`, `unchanged` on repeat, `E_MIGRATION_UNKNOWN` and `E_HOST_IO`.
- Contract paragraph: every quoted message and the `Ok(7)` / 35-case figures; `reconcile`
  without `--attest` → `E_RECEIPT_UNVERIFIED`; `package`/`package-compare` as described.
- LICENSE/NOTICE/CONTRIBUTING consistent with the README's licensing paragraph; all links resolve.

## Limits

- One machine (Apple Silicon macOS, Darwin 27.0.0), one Python (3.11.17), one Rust toolchain
  (Homebrew 1.99.1), the shared Cargo cache; cold-cache build time not measured.
- Only the offline `extractive-stub-v1` adapter was in play; my program used `remember`,
  `checkpoint`, `publish` only. `derive`, child jobs, `read_text`, `--foreign-registry`,
  `--child-grants`, `--provider claude`, a genuine uncertain intent for `reconcile`, `lsp`,
  `--emit-rust`, `--stop-after`, crash injection, `E_LOCK_ESCAPE` and `E_LOCK_COLLISION` were
  not exercised. `state.*` and `mailbox.*` were exercised only through the apps/README
  walkthrough and the compiled inventory binary.
- The documents were copied at the start of the session; concurrent edits by other lanes after
  that point are not reflected.
- The Lean executable's location came from the lane instruction, not from the documents
  (defect 5).
- No test file under `language/tests/` was run by this lane; nothing was committed; no file
  outside `language/validation/docs_revalidation_r2/` was written in the repository. Scratch
  (venv, wheel, sdist, binaries, stores, locks, probes, contract authority, raw transcript)
  remains under `/private/tmp/docs_r2/reval_r2/`. Disk free at the end: 5.7 GiB.

## Shared record snippets

For `language/VALIDATION.md` (not edited by this lane):

> **VAL-F-DOCS revalidation r2 (2026-10-27): PASS.** A fresh-context tester completed all seven
> first-use steps (install from a built wheel into a fresh venv, a new two-module application
> with a record, a two-field union, matches and an `if` expression, a type error repaired from
> the guide, native compile and `env -i` run, durable pause/resume/replay with `runtime-inspect`
> and `trace`, lockfile and tamper rejection, `store-info` and `migrate`) from the public
> documents alone, and found no wrong statement. All seven r1 defects and the compile-time
> observation are closed and re-verified; the README `notes.prm` and apps/README walkthroughs,
> the SPEC-v1 inventory and the apps' native compiles run as printed. Eight low gaps remain,
> the first an imprecision ("same messages" for the binary's `E_LOCK_MISSING`, whose OS-error
> suffix differs by engine) and the rest missing detail (`undetermined` trace status on schema-1
> stores, where a scoped grant refusal happens, the worker's `expected` 2, a Lean install step,
> the `E_TYPE` operator orientation, `package` building with setuptools 79.0.1 against a stated
> 80.9+ minimum). Report: `language/validation/docs_revalidation_r2/report.md`, transcript
> beside it.

For `language/REMEMBRANCE.md` (not edited by this lane):

> 2026-10-27, VAL-F-DOCS revalidation r2 (fresh-context tester): the third repair held. Every
> sentence it rewrote now says what the command does and names the set it applies to, and the
> rewritten sentences survived an adversarial pass that tried each quoted message. What a new
> user still has to guess is small and at the edges: a status word the trace prints for legacy
> stores, the moment a scoped grant is checked, the one field a fixture must carry to reach a
> documented Outcome, and how to put the pinned Lean on disk. The pattern from r1 repeats in
> miniature: "same messages" was true for the messages the author had in mind and one engine
> appends its own OS text to a third; say exactly which messages, or say "same codes".
