# VAL-F-DOCS second trial: fresh-context first-use test of the public documentation

Date: 2026-10-27. Lane: VAL-F-DOCS (second trial, after a documentation repair).
Tester: a fresh-context agent (Claude) that deliberately read only the public documents a new
user sees: `language/README.md`, `language/SPEC.md`, `language/SPEC-v1.md`, `language/apps/README.md`,
`language/ROADMAP.md`, `language/LICENSE`, `language/NOTICE`, `language/CONTRIBUTING.md`, plus the
sources they link that ship in the sdist (`examples/general/collections.prm`, `apps/*.prm`,
`apps/fixtures/*.json`, `pyproject.toml`, `MANIFEST.in`). No receipt, REMEMBRANCE, ops/, design/,
validation/ or reports/ file was read. Work directory: `/private/tmp/docs_r2/` (left in place).
The full command log is in [transcript.md](transcript.md).

**Verdict: FAIL.** Six of seven steps were completed from the public documents alone, but
step 5 (a durable general run) could not be completed as the documents describe it: every
documented durable-run walkthrough for a general program (README `notes.prm`, apps/README
inventory and worker) fails on its first invocation with `E_LOCK_REQUIRED`, a diagnostic that no
public document mentions. The step was then completed by following the error message and
`run --help`, not the documentation. VAL-F-DOCS requires "no wrong statements encountered", so
the gate does not pass.

## Toolchain actually used

- Python: `~/.local/bin/python3.11` (3.11.17, setuptools 84.0.0) for the build and the venv.
- The installed CLI: `/private/tmp/docs_r2/venv/bin/primordial`, version 0.1.0, always run with
  `PYTHONPATH` unset (`env -u PYTHONPATH`) from `/private/tmp` or `/private/tmp/docs_r2`.
- Cargo 1.99.1 (Homebrew), `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`
  (shared warm cache), builds `--offline --locked`.
- The documents and sources were a copy of the checkout's `language/` tree
  (`rsync` into `/private/tmp/docs_r2/language/`, excluding `out/`, `*.sqlite*`, `__pycache__`),
  because the README says to build from a copy to keep `build/` and `*.egg-info` out of the checkout.

## Per-step table

| # | Step | Done | Docs sufficient | Docs wrong | Docs missing | Notes |
|---|---|---|---|---|---|---|
| 1 | Build wheel, install into fresh venv, run CLI from an unrelated directory without PYTHONPATH | yes | yes | no | no | Commands in README "Install as a package" worked verbatim (`python3.11` for `python3`). The predicted setuptools "absent from packages" warnings appeared. `primordial --version` → `0.1.0`; `--help` lists all 18 subcommands (only 9 carry a one-line description). |
| 2 | Write a new application with a record, a union, a match and an imported module | yes | yes | no | minor | `money.prm` (record `Amount`, `Outcome` helpers) imported by `ledger.prm` (union `Entry`, list/union `match`, pure `main`, durable `persist`). Checked and ran first time: `balance 9.45 EUR`. JSON encodings for records/unions from SPEC-v1 "boundary encodings" were enough. Default import root is undocumented (it is the entry file's directory). |
| 3 | Deliberate type error, repaired with the documented repair guide only | yes | yes | no | no | `E_TYPE` "Expected I64, received Text" matched the guide row verbatim; the row's repair (parse and match the Outcome) fixed it. Also tried `E_EXHAUSTIVE` ("Missing cases: Note"), `E_IMPORT`, `E_HOST_REQUIRED`: all as the guide describes. |
| 4 | Compile natively; run the binary with an empty environment exactly as the docs say | yes | yes | no | partial | `compile` → `rust-aot-erased-1`, 14.0 s on the warm cache (README: "about 14 s"), `ledger-native.notices/` written, `notices.status=complete`. `env -i ./ledger-native --inputs '...'` and `--input-file` returned one JSON line, exit 0. `--help` → `E_ARGUMENT`, no inputs → `E_INPUT`, bad member → `E_INPUT_TYPE`, exit 1, as documented. Ungranted durable run → the same `E_PERMISSION` text as the CLI. A run paused by the binary resumed under the reference CLI and replayed under the binary. **Undocumented difference:** the binary created a new durable run with no lockfile, while the reference CLI refuses that (step 5); the binary rejects `--lock` (`E_ARGUMENT`). |
| 5 | Durable general run: pause, resume, replay; then documented inspection and trace commands | yes, after a detour | no | **yes** | **yes** | First invocation with `--store`, `--run-id`, `--allow` → `E_LOCK_REQUIRED` "A new durable run identity requires --lock with a verified lockfile; run ledger-1 does not exist in this store and nothing was created". The README `notes.prm` walkthrough, the apps/README inventory walkthrough (reproduced literally from the copied checkout with `PYTHONPATH=language python3 -m primordial ...`) fail the same way. No public document mentions `E_LOCK_REQUIRED`; README presents `--lock` as optional pinning. After `primordial lock app/ledger.prm` and `--lock app/primordial.lock` (learned from the error text and `run --help`), pause → complete → replay → `E_RUN_MISMATCH` on changed input all behaved exactly as documented. `runtime-inspect`, `inspect` (`E_STORE_SCHEMA` on schema 2, as documented) and `trace` (plain, `--source`, `--show-bodies --json`, mismatched source → "source does not match this run", paused run → `paused`) all matched the README/SPEC-v1 descriptions. |
| 6 | Create and verify a lockfile; see a tampered module rejected | yes | yes | no | no | `lock` wrote `primordial.lock` beside the entry (status `created`, modules, hashes). `check --lock`/`run --lock` passed; after editing `money.prm`, `check`, `run` and `compile` all rejected with `E_LOCK_MISMATCH` "Locked module money has changed" before anything was loaded or built (no output path created). Moving the module → `E_LOCK_MISSING`. `lock --update` (named in the repair guide) exists and reported `changed: [money]`. Without `--lock` the tampered program ran (lock verification is opt-in for pure runs). |
| 7 | `store-info` and `migrate` on my store | yes | yes | no | minor | `store-info` (text and `--json`) on the binary-created store: `user_version 2`, format `primordial-general-2`, tables, row counts, no migrations. `migrate --to meta-1` → `migrated`, backup `out/native.sqlite.pre-meta-1.bak`, `user_version` unchanged, one receipt. `store-info` afterwards shows `store_meta`/`store_migrations` and `declared`. Both engines replayed the run on the migrated store; `trace` read it. Repeat `migrate` → `unchanged` (undocumented, harmless); `--to meta-2` → `E_MIGRATION_UNKNOWN` before any write, as documented. Also run on the v0.1 store: `user_version 1`, `primordial-core-1`. |

## Exact commands (abbreviated; the transcript has every command and its full output)

`$P` = `/private/tmp/docs_r2/venv/bin/primordial`, always under `env -u PYTHONPATH`.

```sh
# 1. build + install (README "Install as a package")
cd /private/tmp/docs_r2/language
python3.11 -c "from setuptools import build_meta; build_meta.build_wheel('dist')"
python3.11 -m venv /private/tmp/docs_r2/venv
/private/tmp/docs_r2/venv/bin/pip install --no-index --no-deps dist/primordial_language-*.whl
cd /private/tmp && env -u PYTHONPATH $P --version        # 0.1.0

# 2. new application (sources in the transcript)
$P check /private/tmp/docs_r2/app/ledger.prm --json
$P run /private/tmp/docs_r2/app/ledger.prm --input-file /private/tmp/docs_r2/app/entries.json --json

# 3. type error and repair (copy under app_broken/)
$P check /private/tmp/docs_r2/app_broken/ledger.prm --json   # E_TYPE Expected I64, received Text
# edit per the repair guide, then:
$P check /private/tmp/docs_r2/app_broken/ledger.prm --json   # checked

# 4. native compile and empty-environment run
PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target \
  $P compile app/ledger.prm --output ledger-native --json
env -i PATH=/nonexistent ./ledger-native --inputs '{"entries":[...]}'
env -i ./ledger-native --entry persist --input-file app/entries.json --store out/native.sqlite \
  --run-id native-1 --allow store.read,store.write,outbox.write           # paused (no lock needed)
$P run app/ledger.prm --entry persist --input-file app/entries.json --store out/native.sqlite \
  --run-id native-1 --allow store.read,store.write,outbox.write --json    # complete (resumed by CLI)

# 5. durable run as the README documents it -> fails
$P run app/ledger.prm --entry persist --input-file app/entries.json --store out/ledger.sqlite \
  --run-id ledger-1 --allow store.read,store.write,outbox.write --json    # E_LOCK_REQUIRED
# README notes.prm and apps/README inventory, literally -> E_LOCK_REQUIRED (see transcript)
# detour, learned from the error text and `run --help`:
$P lock app/ledger.prm --json
$P run ... --lock app/primordial.lock --json   # x3: paused, complete, complete (replay)
$P runtime-inspect --store out/ledger.sqlite --run-id ledger-1 --json
$P inspect --store out/ledger.sqlite --run-id ledger-1 --json              # E_STORE_SCHEMA (documented)
$P trace --store out/ledger.sqlite --run-id ledger-1 --source app/ledger.prm [--show-bodies --json]

# 6. lockfile and tamper (copy under app_lock/)
$P lock /private/tmp/docs_r2/app_lock/ledger.prm
$P check|run|compile ... --lock /private/tmp/docs_r2/app_lock/primordial.lock   # ok, then after edit: E_LOCK_MISMATCH
$P lock /private/tmp/docs_r2/app_lock/ledger.prm --update

# 7. store-info and migrate
$P store-info --store out/native.sqlite [--json]
$P migrate --store out/native.sqlite --to meta-1
$P store-info --store out/native.sqlite --json
```

## Prioritized documentation defects

All of these require a documentation (or product) change; none is environmental.

1. **(blocking) Durable general runs require a lockfile, and no public document says so.**
   A new durable run identity (`run --store S --run-id R` where R does not yet exist) is refused
   with `E_LOCK_REQUIRED` unless `--lock` names a verified lockfile. Consequences in the docs:
   - README "Durable general programs": "The first invocation journals `remember`, stops at
     `checkpoint()` and prints `{"status": "paused", ...}`" is false for the command as printed;
     it prints `E_LOCK_REQUIRED` and exits 1.
   - README "Install as a package": "To pin a program's module closure, run `primordial lock ...`
     and pass `--lock` to `check`, `run` or `compile`" frames the lock as optional pinning.
   - SPEC-v1: "`check`, `run` and `compile` accept `--lock PATH`" (optional framing); the repair
     guide has rows for `E_LOCK_MISMATCH/MISSING/ESCAPE` but none for `E_LOCK_REQUIRED`, and the
     `E_HOST_REQUIRED` row ("pass `--store` and `--run-id` with grants") leads straight into the
     refusal.
   - apps/README: the inventory and worker walkthroughs (`--store ... --run-id add-1 ...`) fail on
     their first command. With `primordial lock language/apps/inventory.prm` and
     `--lock language/apps/primordial.lock` added, the walkthrough behaves exactly as described.
   - `run --help` describes `--lock` only as "Verify the module closure against this lockfile
     before any effect"; it does not say it is required for a new run.
   Fix: state the rule once (where it applies: general programs, new run identities, reference
   CLI), add `lock` + `--lock` to every durable walkthrough, add an `E_LOCK_REQUIRED` row to the
   repair guide, and reword the "pin" paragraph. The v0.1 `remembrance.prm` walkthrough is not
   affected (it paused, completed and replayed as documented without a lock).

2. **(high) The two engines disagree on the lock rule and the docs do not say which applies.**
   The compiled binary created `native-1` without any lockfile and rejects `--lock` with
   `E_ARGUMENT`; the reference CLI refuses the same new run without `--lock`. README: the binary
   "takes the same options as `primordial run` for its one program" (then lists a subset). A user
   cannot learn from the docs that a program that is refused by `primordial run` is accepted by
   its own compiled binary. Either document the difference explicitly or align the engines; the
   documentation must at least not imply parity here.

3. **(medium) An internal left-undone note is in user-facing README text.** The compile section
   says `--no-notices` "is defined in `distribution_cli.configure_compile` and takes effect once
   the `compile` parser wires it (`reports/compile_hardening_r1.md`, Left Undone)". `compile --help`
   has no `--no-notices`; `reports/` is not shipped (MANIFEST.in prunes it). A new user cannot act
   on this sentence. Replace with a plain statement ("there is no CLI flag; the library call
   `compile_program(..., notices=False)` skips the bundle") or remove it.

4. **(medium) `primordial fmt --check` rejects every documented example, and its canonical form
   differs from every form the SPEC shows.** `fmt --check` reports `E_FORMAT` on
   `examples/general/collections.prm`, `apps/indexer.prm`, `apps/inventory.prm`, `apps/worker.prm`,
   `apps/apputil.prm` and on my app written in the SPEC's style; `fmt` prints
   `union Selection < T >`, `List < I64 >`, `Selected < I64 >(...)`, four-space indentation and
   several match arms on one line, while SPEC-v1 and every shipped example write `Selection<T>`.
   SPEC-v1 presents `fmt` as "the canonical formatting of a module". Either the formatter or the
   documents (and shipped examples) are not canonical; the docs should say which, and the shipped
   examples should pass `fmt --check` if the formatter is the standard.

5. **(low) README and SPEC-v1 link to `design/*.md` files that are not in the wheel or sdist.**
   `design/lockfile.md`, `design/migration.md`, `design/trace.md`, `design/runtime.md`,
   `design/distribution.md`, `design/reproducibility.md`, `design/editor.md`, `design/core-api.md`,
   `design/core-feature-records.md` exist in the checkout but MANIFEST.in has no `design/` entry
   and the wheel contains none. The README's "refer to a checkout" caveat covers examples, apps
   and specifications only. Extend the caveat or ship the referenced design notes.

6. **(low) The module root is undocumented for `check`/`run`/`compile`.** SPEC-v1 says imports are
   "host-rooted logical names" and names `--root` only for `lock` and `trace`. All three commands
   take `--root`; without it the root is the entry file's directory (observed: imports resolved
   from `/private/tmp` and `/`). Giving a parent directory as `--root` with a path to the entry
   fails `E_IMPORT` "Missing or escaping module" at `line 0`, naming neither the module nor the
   root. One sentence stating the default would prevent this.

7. **(low) `primordial --help` lists every subcommand but describes only nine.** `check`, `run`,
   `inspect`, `compile`, `verify`, `lock`, `runtime-inspect` and `reconcile` have no one-line help.
   README's claim ("lists every subcommand") is true; the gap is usability, not accuracy.

8. **(low, product) `E_IMPORT` does not name the missing module.** `import monies;` yields
   "Missing or escaping module" at `0:0`, `module: null`. The repair-guide row ("Use the logical
   module path under the host root") is right but the diagnostic gives nothing to repair from.

## What the docs got right (verified in this session)

- The package build and install commands work verbatim; the predicted setuptools warnings appear
  and are correctly explained; the installed command works from any directory with PYTHONPATH unset.
- SPEC-v1's syntax inventory, builtin table, JSON boundary encodings (`$type`/`fields`,
  `$type`/`tag`/`values`) and the shipped app sources were enough to write a two-module program
  with a record, a union, list and union matches, `Outcome` handling and a durable task on the
  first attempt.
- The repair guide's `E_TYPE` row matched the diagnostic text verbatim and its repair worked;
  `E_EXHAUSTIVE`, `E_IMPORT`, `E_HOST_REQUIRED`, `E_PERMISSION` ("Host has not granted: outbox.write,
  store.read, store.write", refused before the store is opened), `E_RUN_MISMATCH`, `E_INPUT_TYPE`,
  `E_LOCK_MISMATCH`, `E_LOCK_MISSING`, `E_STORE_SCHEMA`, `E_MIGRATION_UNKNOWN` all appeared where
  and as described.
- The compile section is accurate in detail: backend name, JSON fields, `cleared_environment`,
  `rustflags_channel`, `<output>.notices/` with `status: complete`, ~14 s warm build, binary with
  no `--help` (`E_ARGUMENT`), `E_INPUT` for missing inputs, one JSON line, exit 0/1, same
  `E_PERMISSION` text on both engines, cross-engine resume (binary pauses, CLI completes, binary
  replays) and the binary's `runtime-inspect` subcommand.
- `inspect`/`runtime-inspect`/`trace` are described exactly: `inspect` rejects schema 2 with the
  quoted `E_STORE_SCHEMA` message; `trace` is read-only, derives `complete (ok)`/`paused`, lists
  calls in journal order with address and input hash, hides bodies until `--show-bodies`, maps
  `module:line:column` only when the closure hash matches and says "source does not match this
  run" otherwise.
- Lockfile behaviour matches SPEC-v1: `primordial.lock` beside the entry, relative paths only,
  verification before load/store/build, `--update` exists.
- `store-info` and `migrate --to meta-1` match: read-only description, backup at
  `<store>.pre-meta-1.bak`, `store_meta` + `store_migrations` added in one step, `user_version`
  unchanged, both engines keep reading the store, unknown migration rejected before any write.
- The v0.1 `remembrance.prm` walkthrough (check, three runs: paused, paused, complete; replay;
  `inspect`) behaves exactly as the README says.
- LICENSE/NOTICE/CONTRIBUTING are consistent with the README's licensing paragraph (Apache-2.0,
  scope limited to `language/`, DCO sign-off, no `Co-Authored-By`).

## Limits

- One machine (Apple Silicon macOS, Darwin 27.0.0), one Python (3.11.17), one Rust toolchain
  (Homebrew 1.99.1), a warm shared Cargo cache; the cold-cache build time was not measured.
- Only the offline `extractive-stub-v1` adapter; no `model.call`, `derive`, child jobs, mailboxes,
  `state.*`, `file.read`, `--capabilities` or `--foreign-registry` in my own program (mailbox/state
  were exercised only through the apps/README inventory walkthrough once a lock was added).
- Not exercised: `reconcile`, `lsp`, `contract`, `package`/`package-compare`, `notices` as a
  standalone command, `verify`/`.pir` and the Rust `native/checker.rs` for v0.1, `--emit-ir`,
  `--emit-rust`, `--fuel`, `--depth-limit`, `--stop-after`, crash injection.
- The documents were read as they stood in the checkout at the start of this session and copied
  to `/private/tmp/docs_r2/language/`; if another lane edits them concurrently this report
  describes the copied text.
- Per the lane instruction I did not read `AGENTS.md`, contracts, design notes or earlier receipts,
  so I cannot say whether `E_LOCK_REQUIRED` is a decided policy whose documentation lagged or a
  regression; either way the public documents are wrong as written.
- No test file from `language/tests/` was run by this lane; nothing was committed. Scratch
  (`venv`, wheel, binary, stores, lock copies, raw transcript parts) remains under
  `/private/tmp/docs_r2/`.

## Shared record snippets

For `language/VALIDATION.md` (not edited by this lane):

> **VAL-F-DOCS second trial (2026-10-27): FAIL.** Fresh-context tester completed install, a new
> two-module application, type-error repair from the guide, native compile and empty-environment
> execution, lockfile creation/tamper rejection and store-info/migrate from the public documents
> alone. The durable general-run step failed as documented: README `notes.prm` and apps/README
> inventory/worker walkthroughs stop at `E_LOCK_REQUIRED`, which no public document names; the
> compiled binary does not enforce the same rule and rejects `--lock`. Completed only after a
> detour via the error text and `run --help`. Secondary: README carries an internal `--no-notices`
> left-undone note; `fmt --check` rejects every shipped example; design links are not in the
> package. Report: `language/validation/docs_r2/report.md`, transcript beside it.

For `language/REMEMBRANCE.md` (not edited by this lane):

> 2026-10-27, VAL-F-DOCS r2 (fresh-context tester): the durable-run documentation and the lock
> requirement for new run identities disagree, and the two engines disagree with each other on it.
> Decide one rule (lock required for new durable runs in both engines, or optional in both), then
> make README, SPEC-v1 repair guide, apps/README and `run --help` say it in one place each.
