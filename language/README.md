# Primordial Language & Runtime (`v1.4 Swarm Core`)

> **Status (`v1.4.1`, December 2026 — [`doi:10.5281/zenodo.25647372`](https://doi.org/10.5281/zenodo.25647372)):**
> Primordial v1.4 hardens both engines (`rust-aot-typed-1` and Python reference) with polymorphic fixed-point `NoOpaque`/`NoChild` checking across generic instantiations, static `Artifact<Text>`/`Recovery<Text>` enforcement, memoized $O(N)$ type-graph traversal, clean empty-union rejection, non-widening `ChildScope.profile` intersection against `--child-grants`, entry-return `NoChild` enforcement, empty-grant `E_PERMISSION` parity with `Authority.lean`, `--clear-uncommitted` liveness for pre-execution foreign crashes (with live-holder `flock`/PID unlink hardening, missing-holder fail-closed checks, and non-penalizing `--max-calls` accounting), exact 16 MiB UTF-8 byte parity on text intrinsics, atomic `--detached-calls` pre-claim rows on spawn, 16-effect foreign registry parity, exact `substr`/`instr` SQLite prefix checks (0 SQL `LIKE`), and `0700`/`0600` detached-call permissions.
> It ships with **27 `#print axioms`-verified Lean 4.37.1 metatheory theorems** across 4 standalone abstract micro-models (`2,653` LOC; `2,755` LOC across all 6 `.lean` files including `CoreExamples.lean` and `ContractModel.lean`; `0 sorry`, standard axioms only),
> **49 test suites (551 tests) + 1,035-case Python/Rust typed-derive conformance gate** (`PRIMORDIAL_CONFORMANCE_FULL=1`; default `unittest` runs the 1-in-8 sample of 130 cases), deterministic **Rust-AOT compilation (`3/3` cross-root SHA-256 bit-identical Mach-O binaries)**,
> and published **Apple M1 Pro compiler benchmarks** (`1.165×` `[1.140, 1.189]` durable SQLite rollback-journal full-process / `1.159×` `[1.134, 1.184]` kernel; `2.492×` `[2.451, 2.535]` compute kernel / `1.234×` `[1.211, 1.258]` full-process vs. hand-written Rust; `VAL-C-BENCH` provisional `1.25×` gate status: `FAIL` [95% CI reaches `1.258×`], `parity_claimed=false`).
> Code is dual-licensed under **GNU AGPL-3.0** ([`../LICENSE`](../LICENSE)) with commercial licensing via LoveSpark ([`../COMMERCIAL_LICENSE.md`](../COMMERCIAL_LICENSE.md)).
> See the root [`README.md`](../README.md) for quickstart verification commands and empirical evaluation summaries.

Primordial is a statically typed, effect-checked control-plane language for durable, capability-confined multi-agent LLM systems.
Its general core provides checked `I64` arithmetic, nominal records, tagged unions, lists, explicit generics, exhaustive `match`, closed modules, the 18-element CIA-Epistemic product lattice with asymmetric join/merge operators (`Knowledge × Storage × Access`), output-indistinguishable `Withheld` observation under non-empty read grants, content-addressed Merkle provenance with lossless reversible compaction (`compact`, `compact_summary`, `recover`), single-transaction SQLite durability (`swarm-2` in single-file `DELETE` rollback-journal mode with `PRAGMA foreign_keys=ON; PRAGMA synchronous=FULL;` and read-only compatibility with externally switched WAL-mode stores, linearizable `foreign_at_most_once`, `--foreign-adapter` / `--clear-uncommitted` reconciliation, and kernel `flock` holder leases), and structured concurrency (`spawn`, `await_all`, `await_any`, `cancel_all` over runtime-checked single-use child handles, subtree-scoped `ChildScope` budgets, and typed blackboards).
The original **v0.1 finite workflow grammar and IR remain compatible**.

## Install as a package (optional)

The `language/` tree is a self-contained Python project (`pyproject.toml`). Building
needs Python 3.11+ and setuptools; `pyproject.toml` declares `setuptools>=80.9` (the
shipped build receipts record 84.0.0), and only a PEP 517 front end (`pip wheel`,
`python -m build`) enforces that line. The direct `build_meta` call below
and `primordial package` use whatever setuptools the interpreter has (`package` refuses
only its absence, `E_PACKAGE_TOOLCHAIN`, and records the version in its receipt); a
build with 79.0.1 has been observed to succeed. The wheel carries the
reference implementation, the native runtime's Rust sources, the Lean contract
model and the bundled notice texts as package data. It does not carry the examples,
applications, specifications or design notes: the first three are in this repository
and in the sdist that `build_meta.build_sdist('dist')` produces, the `design/*.md`
notes linked from this README and from SPEC-v1 and the `proofs/` directory (the Lean
model sources, [proofs/README.md](proofs/README.md) and the example contract
specification `proofs/examples/inventory-reserve.json`) are in the repository only;
the wheel's `primordial/proof_resources/` holds only the `.lean` contract model the
`contract` command needs. The `language/examples/...` and `language/apps/...` paths in
this README and in [apps/README.md](apps/README.md), and every `design/` and `proofs/`
link, refer to a checkout. Compiling to a native executable additionally needs Cargo with
the pinned crates available offline (`cargo fetch --locked` once, from
`primordial/native_src`).

```sh
cd language
python3.11 -c "from setuptools import build_meta; build_meta.build_wheel('dist')"
python3.11 -m venv /path/to/venv
/path/to/venv/bin/pip install --no-index --no-deps dist/primordial_language-*.whl
/path/to/venv/bin/primordial --version
```

The build step prints setuptools warnings that `primordial.native_src`,
`primordial.native_src.src`, `primordial.native_src.src.bin` and
`primordial.notice_resources` are "absent from the `packages` configuration" and
"would be ignored". They are expected: those directories hold Rust sources and
license texts, not importable Python modules, and they are shipped as package data
(`unzip -l dist/primordial_language-*.whl | grep native_src` lists them). Build from
a copy of `language/` if `build/` and `*.egg-info` should stay out of the checkout.

From any directory, with `PYTHONPATH` unset, the installed `primordial` command
behaves as the `python3 -m primordial` commands below. `primordial --help` lists
the seventeen subcommands with a one-line description each; the inventory below says
what each one is for, and every one answers `primordial NAME --help` with its options:

- `check FILE`: parse, resolve imports and type-check a v0.1 workflow or general program.
- `run FILE`: evaluate it; pure without `--store`, durable with `--store`, `--run-id`
  and grants (a new general run identity also needs `--lock`, below).
- `inspect --store S --run-id R`: step-by-step dump of a v0.1 (schema-1) run.
- `compile FILE --output PATH`: a v0.1 workflow becomes checked IR (`.pir`); a general
  program becomes a native executable.
- `verify FILE`: independently re-check a `.pir` file or general IR saved with
  `compile --emit-ir`.
- `lock FILE`: write `primordial.lock` for the program's module closure.
- `runtime-inspect --store S --run-id R`: dump of one general (schema-2) run.
- `reconcile --store S --run-id R --address A --receipt FILE [--attest]`: supply the
  receipt for an intent whose outcome is uncertain instead of letting the next run retry it.
- `fmt`, `lsp`, `contract`, `notices`, `package`, `package-compare`, `store-info`,
  `migrate`, `trace`: described by `--help` and in the paragraphs below.

Three inspection commands are not interchangeable:
`inspect` reads v0.1 workflow stores only (schema 1) and rejects a general-program
store with `E_STORE_SCHEMA`; `runtime-inspect` dumps one general-program run (schema
2); `trace` is the read-only view of one run in either schema. `primordial notices
--output DIR` assembles the third-party license bundle a compiled binary must ship
with; see [design/distribution.md](design/distribution.md). `tests/test_distribution.py`
exercises this path end to end.

A lockfile pins a general program's module closure, and starting a durable run
requires one. `primordial lock FILE` writes `primordial.lock` beside the entry file
(`--output PATH` elsewhere; a second program locked to the same path is
`E_LOCK_EXISTS` unless `--update` replaces it) and prints the modules it covers.
`run --store S --run-id R` for an R that does not yet exist in S is refused without
`--lock PATH` as `E_LOCK_REQUIRED` ("A new durable run identity requires --lock with a
verified lockfile; run R does not exist in this store and nothing was created"), before
the store is opened or created. Resuming or replaying an existing run ID needs no
`--lock`; `check`, `run` without a store and `compile` accept `--lock` optionally.
Verification happens before anything is loaded, stored or built; an edited, missing or
escaping module rejects with an `E_LOCK_*` diagnostic and nothing else happens. The
rule is the same on both engines: v0.1 workflows take no lockfile (`--lock` is
`E_ARGUMENT`), and a compiled binary takes `--lock` and requires it for a new run
identity exactly as `primordial run` does (see "Compile a general program to a native
executable"). See [design/lockfile.md](design/lockfile.md) (repository only).

`primordial fmt FILE [--root R] [--check | --write]` prints, checks or rewrites a
module in the canonical layout described in SPEC-v1 (two-space indentation, multi-line
blocks, one match arm per line, tight generics). `fmt` formats a program that
checks, and every program in the four shipped locations that checks passes `fmt --check`
(`examples/general/collections.prm`, `examples/remembrance.prm` and `apps/*.prm` with
`--root apps`); on the three `examples/rejected/*.prm` it returns their intended
diagnostics (`E_TYPE`, `E_EFFECT_MISSING`, `E_CONSUMED`) instead of a layout verdict.
The repository-only `proofs/examples/pure_scope.prm` is a proof-mapping fixture kept at
its recorded bytes and is not in canonical layout (`fmt --check` reports `E_FORMAT`).

`primordial contract` binds a program to a separately approved specification
([design/verification.md](design/verification.md); the fuller walkthrough is
[proofs/README.md](proofs/README.md), repository only). `contract init-authority
--authority-dir D` creates a host signing authority: a new directory with mode 0700
holding the signing key and, later, the approvals. `D` must not exist yet (an existing
path is `E_HOST_IO` "File exists"; a directory made by hand without mode 0700 fails
every later command with `E_CONTRACT_AUTHORITY` "Authority directory must be private
(0700)") and must lie outside the program's `--root` (`E_CONTRACT_AUTHORITY` "Authority
directory must be outside and separate from implementation root"). `contract approve
FILE --root R --spec S.json --authority-dir D --approval-name NAME` records an approval
bound to the exact source closure, specification bytes and verifier (`status: approved`
with the `program_hash` and `spec_hash`). `contract check FILE --root R --spec S.json
--authority-dir D --approval-name NAME --inputs JSON` evaluates the specification's
`entry` function under that approval and checks the inputs and the output against the
specification's refinements: `--inputs` is an object naming exactly that entry's
parameters, not the program's `main` input (`{"stock":12,"amount":5}` for
`reserve_stock`, which answers `status: contract_checked` with the value `Ok(7)`); an
object with other or missing keys is `E_CONTRACT_SCHEMA` "Unexpected or missing
contract fields", a message that names the specification although the inputs are what
to fix. `E_REFINEMENT` "Input violates refinement: stock" reports a violated input
refinement, and `E_CONTRACT_APPROVAL` "Approval does not match current program_hash"
follows any source change. `contract prove FILE --root R --spec S.json --lean PATH`
generates the finite Lean obligation of a specification that carries a `proof` section,
checks it and reports the case count (35 for the example) and the axioms each obligation
depends on (`--output` saves the generated Lean source). The package installs no Lean:
`--lean` names a Lean 4.35.0 executable you provide, whose `lean --version` must report
4.35.0 (`E_PROOF_TOOL` "Lean 4.35.0 is required" otherwise); the project pins the
official release archive `lean-4.35.0-darwin_aarch64.tar.zst` from
`https://github.com/leanprover/lean4/releases/download/v4.35.0/`. To install it,
download that archive, verify its checksum, extract the `.tar.zst` with a zstd-aware
`tar` (`bsdtar -xf …` on macOS; GNU tar with `--use-compress-program=unzstd`) and
pass `<extracted directory>/bin/lean` as `--lean`; [proofs/README.md](proofs/README.md)
runs the Lean model the same way. A proof-bearing
specification needs `--lean` on `approve` and `check` as
well (`E_PROOF_TOOL` "Proof-bearing approval requires explicit pinned Lean path"
otherwise). The specification schema is `primordial-contract-1`;
`proofs/examples/inventory-reserve.json` in the repository (not in the wheel or sdist)
is the example against `apps/inventory.prm`, and `tests/test_contracts.py` runs the whole
workflow. `primordial reconcile --store S --run-id R --address A --receipt FILE
--attest` records the receipt of an intent whose outcome is uncertain (a journaled
provider call that never received its receipt): `A` is the intent's address as
`runtime-inspect` or `trace` prints it, `FILE` holds the receipt JSON (`receipt_id`,
`intent`, `text`, `evidence`), and `--attest` is the operator's explicit statement that
the host verified that evidence; without it the command is `E_RECEIPT_UNVERIFIED`.
A provider failure before any response (exit, timeout, output limit, malformed output) is re-issued
in the same process up to `--max-provider-faults` more times (default 2), journaled as
`provider-fault` marker rows and counted against `--max-calls`, so a transient fault costs no
restart; `--max-invalid-answers` (default 2) is the same bound for a typed call's rejected answers.
Both are host budgets like `--max-calls`, not part of the run identity: every attempt is a journal
row, so a changed bound hides nothing. Without a reconciliation, the next
`run` re-issues a model call whose intent has no receipt, once per run and counted against `--max-calls` (retry at restart, 2026-11-04: a
model call's only side effect is its spend); a foreign call is never retried. The
compiled binary has the same `reconcile` subcommand and the same retry at restart (ported
2026-11-04; `tests/test_fault_windows_native.py` asserts every window on both engines).

Typed model calls (reference engine first, 2026-11-04): `derive_i64(prompt)` returns
`Outcome<I64>`, `derive_bool(prompt)` returns `Outcome<Bool>` and `derive_choice(prompt,
["a", "b"])` returns `Outcome<Text>` holding one of the options. The runtime appends one fixed
sentence to the prompt naming the expected shape, hands the provider a JSON schema for one object
`{"answer": …}` (the CLI's `--json-schema`, per call), validates the answer at the boundary (trimmed,
case-insensitive for `true`/`false` and for options), journals a rejected answer as an
`invalid-answer` marker row with its text and re-issues the call up to two more times in the same
run, each counted against `--max-calls`; after that the result is `Err("E_MODEL_SHAPE")` and the
program decides. Nothing is coerced, the raw answer is kept as an artifact named in the receipt,
and replay returns the typed value without a call. The compiled binary implements the same three
operations (`tests/test_typed_derive_native.py`; the fault-window matrix has their rows on both engines). The typed-call
conformance corpus (`tests/test_typed_conformance.py`) generates every terminating fault/invalid/valid sequence for the three
typed calls and untyped `derive` at bounds 0–2 and three budgets each (1,035 cases) and holds both engines to one oracle of the rules, row by row; the suite runs a one-in-eight
sample, `PRIMORDIAL_CONFORMANCE_FULL=1` runs all of them; a third test runs a sample with `--detached-calls` on both engines, since
the option changes which process runs the provider and never the journal.

`--detached-calls` (both engines, non-stub providers) runs each model call in a worker process that outlives the program and
writes the response row itself (`<store>.calls/results.sqlite`), so a program killed with calls in flight loses none of them: the restart
commits the workers' rows with no new call (`tests/test_detached_calls.py`, four scenarios on each engine; design in
`design/detached-calls.md`).

Stores are never migrated on open. `primordial store-info --store S` reports a store's
version, format and declared semantics read-only; `primordial migrate --store S --to meta-1`
backs the store up and adds explicit metadata and migration receipts in one
transaction, leaving `user_version` as it was; `primordial migrate --store S --to swarm-2`
additively adds the v1.2 typed blackboard tables (`g_boards`, `g_board_entries`) to a
schema-2 store and composes cleanly with `meta-1`. See [design/migration.md](design/migration.md).

**Primordial v1.2 Swarm Core** extends both the Python reference engine and the compiled
Rust AOT engine (`rust-aot-typed-1`) with heterogeneous named provider pools
(`--providers-config FILE` using schema `primordial-providers-1` with per-role
`model.call` scoping, durable per-role call/output budgets, `derive_on`, `derive_try_on`,
and `derive_typed_on<T>`), dual-bilattice state folds (`state_join_all`, `state_merge`,
`state_merge_all`), typed append-only blackboards (`board_post<T>`, `board_read<T>`,
`board_wait<T>`, `board_seq`, and zero-existence-oracle `board_observe`), and structured
arbitrary child task spawning (`spawn` / `spawn(scope)` with `ChildScope`, `ReadyChild<T>`,
`await_child<T>`, `await_all<T>`, `await_any<T>`, `cancel_task<T>`, `cancel_all<T>`,
non-widening `child_profiles`, and `--max-concurrency N`). See
`examples/general/sync_swarm.prm` for a full multi-agent coordination workflow.

For a release-grade build use `primordial package --source language --output DIR`:
it stages only the allowlisted inputs, builds with a fixed `SOURCE_DATE_EPOCH`
(`--epoch N` sets another),
rewrites the sdist with normalized metadata (the raw backend output is kept under
`DIR/raw/`), and writes `build-receipt.json` with every input and artifact hash.
`primordial package-compare A/build-receipt.json B/build-receipt.json` reports
whether two clean roots produced byte-identical artifacts and names any input
that differs. Native `compile` remaps build paths so binaries from different
roots agree on one toolchain; see [design/reproducibility.md](design/reproducibility.md)
for what that does and does not establish.

To see what a durable run actually did, `primordial trace --store S --run-id R` reads
that one run with a read-only connection: its status derived from the journal
(complete, paused, uncertain, error), every call in journal order with its address and
input hash, intents without receipts marked `UNCERTAIN`, referenced artifacts by id,
size and integrity, outbox entries, children and provider receipts. Bodies and
inputs stay hidden unless `--show-bodies` is passed (they may hold user data), and
environment/argv-like, host-path and credential-like fields of provider receipts and
unreceipted intents are redacted (URL queries stripped) unless `--show-receipts`. With
`--source FILE [--root R]` the program is loaded (never evaluated) and, when its
closure hash equals the run identity, each call is mapped to `module:line:column`;
otherwise the output says `source does not match this run`. Legacy schema-1 stores
trace by step; their journals record no run result, so without `--source` a finished
schema-1 run reports `status: undetermined` (a paused one still reports `paused`), and
`--source FILE` with the matching v0.1 program distinguishes `complete` ("every
declared step has a receipt and the last is return") from interrupted. The journal
records no diagnostic, so an error run's code comes only from the CLI that ran it; see
[design/trace.md](design/trace.md).

## Run a general program

Requires Python3.11+ with SQLite. From the repository root:

```sh
export PYTHONPATH=language
python3 -m primordial check language/examples/general/collections.prm --json
python3 -m primordial run language/examples/general/collections.prm \
  --inputs '{"input":[1,2,3]}' --json
```

The result is 6; change the runtime list to change the result. Supplying `true` as a
list member rejects with E_INPUT_TYPE. See [SPEC-v1.md](SPEC-v1.md) for the grammar,
the builtin function and host operation table, checked Outcome examples and the
diagnostic repair guide, and [feature records](design/core-feature-records.md) for
each core addition's rationale.

### Running the tests

`PYTHONPATH=language python3 -m unittest discover -s language/tests` is the gate (serial, about five
minutes per interpreter). `PYTHONPATH=language python3 language/tests/run_parallel.py --workers 4`
runs the same modules in parallel processes in about half the time and prints per-module wall
times; the two build-heavy modules share the Cargo target's build lock and set the floor.

## Durable general programs

A task that declares effects needs a host. Without `--store` the reference evaluator
runs pure code only, and the first host operation fails with `E_HOST_REQUIRED`. A
durable run takes a host-selected SQLite store, a run ID and grants. Save this as
`notes.prm`:

```
module notes;

fn render(title: Text, body: Text) -> Text {
  return text_concat(text_concat(title, ": "), body);
}

task main(title: Text, body: Text) -> Text effects [] {
  return render(title, body);
}

task persist(title: Text, body: Text) -> Receipt effects [store.read, store.write, outbox.write] {
  let evidence: Artifact<Text> = remember(render(title, body));
  let paused: Unit = checkpoint();
  return publish(evidence);
}
```

```sh
mkdir -p out
python3 -m primordial lock notes.prm
python3 -m primordial run notes.prm --entry persist \
  --inputs '{"title":"groceries","body":"milk"}' \
  --store out/notes.sqlite --run-id notes-1 \
  --allow store.read,store.write,outbox.write \
  --lock primordial.lock --json
```

`lock` writes `primordial.lock` beside `notes.prm` (status `created`, modules
`["notes"]`) and is needed once per program version. Without `--lock` the `run`
command is refused with `E_LOCK_REQUIRED` and no store file is created: a new durable
run identity requires a verified lockfile. The store's directory must exist
(`E_HOST_IO` otherwise); the file is created. The first invocation journals
`remember`, stops at `checkpoint()` and prints `{"status": "paused", ...}` with exit
status 0. The identical second invocation resumes after the checkpoint, publishes to
the local SQLite outbox and prints `"status": "complete"` with the `Receipt`; further
identical invocations replay that result without writing again, with or without
`--lock`, because `notes-1` now exists in the store. A second run ID in the same store
needs `--lock` again. Editing `notes.prm` after locking makes `run --lock`
`E_LOCK_MISMATCH` "Locked module notes has changed"; run `lock notes.prm --update`
when the change is intended. Changing the inputs, entry or source under the same run
ID is `E_RUN_MISMATCH`; give a new request a new run ID. Without grants the run is
refused before the store is opened: `E_PERMISSION` "Host has not granted:
outbox.write, store.read, store.write".

Grants name effects. `--allow a,b,c` grants the listed effects on every resource; it
is a host convenience, not a default. `--capabilities FILE` is the scoped form, a JSON
object with up to four keys:

```json
{"grants": {"store.read": ["default"], "store.write": ["default"], "outbox.write": ["default"],
            "state.read": ["warehouse"], "state.write": ["warehouse"],
            "mailbox.read": ["jobs"], "mailbox.send": ["jobs"], "mailbox.receive": ["jobs"],
            "file.read": ["config"]},
 "mailboxes": {"jobs": 4},
 "files": {"config": "config.txt"},
 "root": "."}
```

Effect names are `store.read`, `store.write`, `outbox.write`, `model.call`,
`file.read`, `state.read`, `state.write`, `mailbox.read`, `mailbox.send`,
`mailbox.receive`, `board.read`, `board.write`, `task.spawn`, `task.join`, `task.cancel`
and `foreign.call`; any other name is `E_GRANT_UNKNOWN`. Each grant lists resource names.
For `state.*`, `mailbox.*`, `board.*` and `file.read` the resource is the operation's
first argument (the state key, mailbox name, board name or file resource name); for
`model.call` the resource is the target role name (`default` or the role name from
`--providers-config`); every other effect is admitted on the single resource `default`,
so `{"store.read": ["other"]}` does not admit `remember` (`E_PERMISSION` "Host did not
grant store.write on default"). Capabilities files also accept optional `boards`
capacities and non-widening `child_profiles` for `spawn(ChildScope { ... })`. The two
refusals happen
at different times: `--allow` and the effect names of a capabilities file are checked
before the store is opened ("Host has not granted: ..." creates nothing), while a
resource-scoped refusal is decided at the first host operation that needs the resource,
after the store and the run row exist; `trace` then shows that run as `status: error`
with no calls, and a later invocation of the same run ID with sufficient grants resumes
it (it pauses and completes as a fresh run would). `mailboxes` fixes each
mailbox's capacity and is required for any `mailbox.*` operation on that name;
`files` maps file resource names to paths under `root`, which is resolved relative to
the capabilities file. `--allow` and `--capabilities` together are `E_CONFIG`.
[apps/README.md](apps/README.md) runs three applications with
`apps/fixtures/capabilities.json`; [design/runtime.md](design/runtime.md) records the
runtime boundaries. `primordial runtime-inspect --store S --run-id R` dumps a run's
identity, journal, outbox and uncertainty lists; `trace` (above) is the read-only
view with source positions. Runtime data is local, not encrypted, and remains in the
host-selected store.

### Compile a general program to a native executable

```sh
export PRIMORDIAL_CARGO_TARGET_DIR=/path/to/cargo-cache   # optional, see below
python3 -m primordial compile notes.prm --output notes-native --json
./notes-native --inputs '{"title":"groceries","body":"milk"}'
```

`compile` checks the program, lowers it to general IR, verifies that IR with the
independently written Rust checker, emits Rust and builds a release binary with
`cargo build --offline --locked`. The JSON result records the backend
(`rust-aot-typed-1`), the closure hash, the SHA-256 of the IR, generated source,
runtime sources and binary, the path remapping, the notice bundle and the `rustc`
version. Cargo runs with the operator's rustc-flag variables (`RUSTFLAGS`,
`CARGO_ENCODED_RUSTFLAGS`, `CARGO_BUILD_RUSTFLAGS`, `CARGO_TARGET_*_RUSTFLAGS`), profile
overrides (`CARGO_PROFILE_*`), `CARGO_BUILD_TARGET`, `CARGO_INCREMENTAL` and
`CARGO_BUILD_INCREMENTAL` removed from its environment, so they can neither displace the path
remapping that makes binaries reproducible, nor change the release profile, nor move the build
to another target triple, nor turn on incremental compilation (which changes the bytes); the
result lists the names that were removed under `cleared_environment` (never their values),
names the one channel the backend uses (`rustflags_channel`) and records the release profile
it pinned (`release_profile`: Cargo's release defaults with debuginfo and incremental off,
passed as `--config` together with `build.incremental=false`, so no `.cargo/config.toml` can
change those keys or re-enable incremental compilation). The binary that is copied and
hashed is the one Cargo reports having built for this program (`--message-format=json`),
never a path the backend assumed, so a stale artifact from an earlier compile is never
served. Cargo runs from the build's own staging directory, not from your current directory;
a `[profile.release.package.<crate>]` or `[build] target` key in `$CARGO_HOME/config.toml`
(the latter changes the binary's hash and, for a foreign triple, its platform, with nothing
in the result naming it), and `RUSTC` or `RUSTC_WRAPPER`, are the stated limits. By default the third-party notice bundle that `primordial
notices` produces is also written to `<output>.notices/` beside the binary
(`notes-native.notices/` above); `notices` in the result records its path, status
(`complete` or `incomplete`: an incomplete bundle is recorded, not a failure) and
content hash. `compile --no-notices` (library: `compile_program(..., notices=False)`)
skips the bundle and records `"notices": null`; the binary is the same. It needs
Cargo and the pinned crates offline (`E_NATIVE_TOOLCHAIN` / `E_NATIVE_BUILD`
otherwise), at least 1 GiB of free disk (`E_NATIVE_SPACE`) and a fresh output path
(`E_HOST_IO` "Native output already exists"). Build products go to
`PRIMORDIAL_CARGO_TARGET_DIR` when that variable is set, otherwise to
`primordial-native-cache/<uid>/target` under the system temporary directory. The
first build into an empty cache compiles the runtime and its dependencies; later
builds reuse them (the program above compiled in about 14 s on an Apple Silicon
laptop with a warm cache). `--emit-ir PATH` and `--emit-rust PATH` also save the
checked IR and the generated Rust source.

The binary embeds the checked IR and the Primordial runtime and needs no Python at
run time (it was exercised with `env -i PATH=/nonexistent`). Its `run` (the default
subcommand) takes these options for its one program, and no others: `--inputs JSON` or
`--input-file FILE` (an object matching the entry's parameters exactly; there is no
stdin input), `--entry NAME` (default `main`), `--fuel N`, `--depth-limit N`, `--lock
PATH`; for durable runs `--store`, `--run-id`, `--allow` or `--capabilities`,
`--foreign-registry FILE`, `--child-grants FILE` (grants delegated to spawned children,
[design/host-input-boundary.md](design/host-input-boundary.md)) and the provider
budgets `--provider stub|generic_cli|codex|gemini|openai_http`, `--provider-executable PATH`
(for `generic_cli`, `codex`, or `gemini`), `--provider-url URL` (for `openai_http`),
`--provider-model MODEL`, `--providers-config FILE` (`primordial-providers-1` named role
pool, mutually exclusive with `--provider*`), `--max-concurrency N` (1..64, default 8),
`--max-calls N`,
`--max-output-bytes N`, `--timeout SECONDS`; `--timing` (one JSON line of kernel CPU and
wall time on stderr, [design/benchmarks.md](design/benchmarks.md)); `--fault-config
FILE` (test-only injected failure points); and `--json`, which is accepted and changes
nothing. Its other subcommands are `runtime-inspect --store S --run-id R` and
`reconcile --store S --run-id R --address A [--receipt FILE --attest | --foreign-adapter EXEC --foreign-registry REG [--clear-uncommitted]]`. It has no
`--help`: an unknown option is `E_ARGUMENT` "Unknown or incomplete option --root" (the
reference's `--root` and `--stop-after` do not exist here: the closure was resolved
when the binary was built, and `--stop-after` is a v0.1 option) and missing inputs are
`E_INPUT`. The lock rule is the one `primordial run` applies: a new durable run
identity needs `--lock` with a lockfile that verifies, `E_LOCK_REQUIRED` otherwise with
nothing created (`./notes-native --entry persist ... --store out/native.sqlite --run-id
native-1 --allow ...` is refused; with `--lock primordial.lock` it prints
`"status":"paused"`), and resuming an existing identity needs no lock. The binary
verifies the lockfile's integrity (the reference's `E_LOCK_MISSING`, `E_LOCK_INVALID`
and `E_LOCK_SCHEMA` checks with the same codes and messages; an unreadable lockfile path
is `E_LOCK_MISSING` on both engines, but after `Lockfile cannot be read: ` each engine
prints its own OS error text), compares each locked module's `bytes` and `sha256` with
the module source text it embeds (`E_LOCK_MISMATCH` "Locked module notes has changed"
otherwise) and requires the lock's module set and closure hash to be the closure it
embeds (`E_LOCK_MISMATCH` "Closure hash differs from lock" otherwise); it reads no module
files, which were checked when `lock` wrote the file and, with `compile --lock`, when the
binary was built. Output is always
one JSON line; exit status is 0 for `complete` and `paused` and 1 for `error`. A run
paused by the binary resumes under the reference CLI and the reverse, and `trace`
reads either store; both engines refuse an ungranted run with the same
`E_PERMISSION` text. Compiled binaries link third-party Rust
crates: ship the `<output>.notices/` bundle that `compile` writes beside them (the same
bundle `primordial notices` produces; see [NOTICE](NOTICE)).
Byte-identical binaries across checkouts hold on one toolchain installation only;
see [design/reproducibility.md](design/reproducibility.md).

## Run the v0.1 example

Requires Python 3.11+ with SQLite. No Python packages, model credentials, network,
paid API, or installation step is required. Run from the repository root:

```sh
export PYTHONPATH=language
python3 -m primordial check language/examples/remembrance.prm --json
mkdir -p language/out
python3 -m primordial run language/examples/remembrance.prm \
  --store language/out/remembrance.sqlite --run-id remembrance \
  --allow store.read,store.write,model.call,outbox.write --json
```

Run the same `run` command twice more. The first invocation pauses after compaction;
the second pauses after publication; the third returns its receipt. Further
invocations replay the completed run. There is one publication in the **local
SQLite outbox**, not an email, website or network service.

```sh
python3 -m primordial inspect --store language/out/remembrance.sqlite \
  --run-id remembrance --json
```

`inspect` reads v0.1 (schema-1) stores such as this one, step by step. On a
general-program store it rejects with `E_STORE_SCHEMA` "Store schema is not
Primordial Core v1"; use `runtime-inspect` or `trace` there (see above).

The model is explicitly `extractive-stub-v1`: it keeps the first 240 characters.
This demonstrates the execution protocol, not model quality or live compaction.
Runtime data is local, not encrypted, and remains in the host-selected store.

## Compile and independently check v0.1 IR

```sh
python3 -m primordial compile language/examples/remembrance.prm \
  --output language/out/remembrance.pir --json
python3 -m primordial verify language/out/remembrance.pir --json
rustc --edition=2021 -D warnings -O language/native/checker.rs \
  -o language/out/primordial-check
language/out/primordial-check language/out/remembrance.pir
```

`compile` refuses to overwrite an existing output. The `.pir` file contains checked
instructions, not a native executable. Both verifiers infer operand types from
instructions and reject missing effects, invalid lifetimes and malformed payloads.
Runtime execution also crosses the Python IR verification boundary.

## See invalid programs fail

```sh
python3 -m primordial check language/examples/rejected/absence-is-not-evidence.prm --json
python3 -m primordial check language/examples/rejected/use-after-compaction.prm --json
python3 -m primordial check language/examples/rejected/undeclared-publication.prm --json
```

Each intentionally returns exit status 1 and a machine-readable diagnostic.

## Verify and measure

```sh
python3 -m unittest discover -s language/tests -v
python3 language/bench.py --rounds 30
```

Native conformance tests compile the standalone checker with `rustc`. They skip if
Rust is absent; release verification must require Rust and must not count that skip
as native validation. Test subprocesses include process death, independent restart,
concurrent runners, and fault injection around the transaction boundary.

The benchmark reports the Python reference implementation only. See
[VALIDATION.md](VALIDATION.md) for measured results and check limitations.

## Design and inheritance

- [SPEC.md](SPEC.md): v0.1 grammar, semantics, trust boundary and IR format.
- [SPEC-v1.md](SPEC-v1.md): current general reference language and repair guide.
- [core API](design/core-api.md): evaluator, host callback, typed AST and values.
- [ROADMAP.md](ROADMAP.md): native performance, minimal design, strict verification,
  general programming, agent interoperability and release gates.
- [research.md](research.md), [plan.md](plan.md): rationale and acceptance contract.
- [REMEMBRANCE.md](REMEMBRANCE.md): authorship, decisions, known gaps and continuation.
- [AGENTS.md](AGENTS.md): scoped implementation instructions for future agents.

Primordial (including this `language/` implementation) is publicly dual-licensed
under **GNU AGPL-3.0** ([`LICENSE`](LICENSE) and [`../LICENSE`](../LICENSE)) for
open-source and academic use, or a **Commercial License** from LoveSpark / Joona
Mitro Miikael Tyrninoksa ([`../COMMERCIAL_LICENSE.md`](../COMMERCIAL_LICENSE.md)).
See [`NOTICE`](NOTICE) for third-party Rust crate notice requirements.

Contributing: changes to `language/` are accepted under the repository's dual-license
terms with a Developer Certificate of Origin 1.1 `Signed-off-by:` line on each commit,
no CLA and no copyright assignment; agent-assisted work is signed off by the human who
submits it, and `Co-Authored-By` lines are not used. The terms and the repository's working
rules are in [CONTRIBUTING.md](CONTRIBUTING.md).
