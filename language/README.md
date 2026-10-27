# Primordial Core 🜂

> **Checkpoint 2026-10-26:** execution stopped at the owner’s request. Native, proof
> and live implementation evidence is saved; independent gates and the full roadmap
> remain incomplete. Repository readers can start with the [resume notes](../ops/RESUME.md)
> and [current status](../ops/STATUS.md); both live outside `language/` and are not
> part of the installed package or its archives. Package users start at
> [Install as a package](#install-as-a-package-optional) below. Earlier sections
> retain their historical scope.

An experimental executable language for agent state, evidence, and actions.
Built as an additive branch of Primordial's research repository. The full-language
roadmap is active; the reference general core and durable runtime now execute.

**Current reference implementation (2026-10-26):** typed functions/tasks, checked
I64 arithmetic, records, tagged unions, lists, explicit generics, exhaustive match,
closed modules and orthogonal knowledge/storage/access states. The runtime provides
scoped host grants, verified artifact source chains, dynamic replay/checkpoints,
explicit uncertainty/reconciliation, bounded provider adapters, structured model-job
children and durable mailboxes. Child jobs currently derive artifacts; arbitrary
user task-closure spawning is not implemented. Live provider recovery has a separate
validation gate; adapter code and offline tests do not establish that result.

The original **v0.1 finite workflow grammar and IR remain compatible**. Its independent
Python/Rust IR checkers are implemented; the Rust checker does not execute programs.
General compact creates a non-consuming recovery handle; v0.1 compact consumes its
source binding. Neither establishes measured LLM context-memory savings.

**Still open:** three complete roadmap applications, checked Python/Rust/MCP/HTTP
interop, general native execution/IR verification and comparable Rust performance,
mechanized proofs and approved contracts, live-provider crash/recovery validation,
formatter/LSP/package ecosystem, full release/first-use evidence and owner licensing.
No full-language completion, Rust-performance or formal-soundness claim is made.

## Install as a package (optional)

The `language/` tree is a self-contained Python project (`pyproject.toml`). Building
needs setuptools 80.9+ and Python 3.11+; nothing else. The wheel carries the
reference implementation, the native runtime's Rust sources, the Lean contract
model and the bundled notice texts as package data. It does not carry the examples,
applications or specifications: those are in this repository (and in the sdist that
`build_meta.build_sdist('dist')` produces), so the `language/examples/...` and
`language/apps/...` paths in this README and in [apps/README.md](apps/README.md)
refer to a checkout. Compiling to a native executable additionally needs Cargo with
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
behaves as the `python3 -m primordial` commands below; `primordial --help` lists
every subcommand. Three inspection commands are not interchangeable:
`inspect` reads v0.1 workflow stores only (schema 1) and rejects a general-program
store with `E_STORE_SCHEMA`; `runtime-inspect` dumps one general-program run (schema
2); `trace` is the read-only view of one run in either schema. `primordial notices
--output DIR` assembles the third-party license bundle a compiled binary must ship
with; see [design/distribution.md](design/distribution.md). `tests/test_distribution.py`
exercises this path end to end.

To pin a program's module closure, run `primordial lock language/apps/indexer.prm`
(writes `primordial.lock` beside it) and pass `--lock` to `check`, `run` or `compile`.
Verification happens before anything is loaded, stored or built; an edited, missing
or escaping module rejects with an `E_LOCK_*` diagnostic and nothing else happens.
See [design/lockfile.md](design/lockfile.md).

Stores are never migrated on open. `primordial store-info --store S` reports a store's
version, format and declared semantics read-only; `primordial migrate --store S --to meta-1`
backs the store up and adds explicit metadata and migration receipts in one
transaction, leaving `user_version` as it was. See [design/migration.md](design/migration.md).

For a release-grade build use `primordial package --source language --output DIR`:
it stages only the allowlisted inputs, builds with a fixed `SOURCE_DATE_EPOCH`,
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
trace by step. The journal records no diagnostic, so an error run's code comes only
from the CLI that ran it; see [design/trace.md](design/trace.md).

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

### Durable general programs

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
python3 -m primordial run notes.prm --entry persist \
  --inputs '{"title":"groceries","body":"milk"}' \
  --store out/notes.sqlite --run-id notes-1 \
  --allow store.read,store.write,outbox.write --json
```

The store's directory must exist (`E_HOST_IO` otherwise); the file is created. The
first invocation journals `remember`, stops at `checkpoint()` and prints
`{"status": "paused", ...}` with exit status 0. The identical second invocation
resumes after the checkpoint, publishes to the local SQLite outbox and prints
`"status": "complete"` with the `Receipt`; further identical invocations replay that
result without writing again. Changing the inputs, entry or source under the same run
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
`mailbox.receive`, `task.spawn`, `task.join`, `task.cancel` and `foreign.call`; any
other name is `E_GRANT_UNKNOWN`. Each grant lists resource names. For `state.*`,
`mailbox.*` and `file.read` the resource is the operation's first argument (the state
key, mailbox name or file resource name); every other effect is admitted on the single
resource `default`, so `{"store.read": ["other"]}` does not admit `remember`
(`E_PERMISSION` "Host did not grant store.write on default"). `mailboxes` fixes each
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
(`rust-aot-erased-1`), the closure hash, the SHA-256 of the IR, generated source,
runtime sources and binary, the path remapping and the `rustc` version. It needs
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
run time (it was exercised with `env -i PATH=/nonexistent`). It takes the same
options as `primordial run` for its one program: `--inputs JSON` or `--input-file
FILE` (an object matching the entry's parameters exactly; there is no stdin input),
`--entry NAME` (default `main`), `--fuel N`, `--depth-limit N`, and for durable runs
`--store`, `--run-id` and `--allow` or `--capabilities`, plus the `runtime-inspect
--store S --run-id R` and `reconcile` subcommands. It has no `--help`: an unknown
option is `E_ARGUMENT` and missing inputs are `E_INPUT`. Output is always one JSON
line (`--json` is accepted and changes nothing); exit status is 0 for `complete` and
`paused` and 1 for `error`. A run paused by the binary resumes under the reference
CLI and the reverse, and `trace` reads either store; both engines refuse an ungranted
run with the same `E_PERMISSION` text. Compiled binaries link third-party Rust
crates: ship the `primordial notices` bundle with them (see [NOTICE](NOTICE)).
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

The repository root has no license file at the reviewed base, and this branch does
not add one there. The owner selected Apache-2.0 on 2026-10-26 for the new language
implementation only; [LICENSE](LICENSE) and [NOTICE](NOTICE) in this directory
record that choice and its scope. Original research outside `language/`, third-party
crates and user-authored programs are not covered. No public release is authorized.
