# Primordial Core 🜂

> **Checkpoint 2026-10-26:** execution stopped at the owner’s request. Native, proof
> and live implementation evidence is saved; independent gates and the full roadmap
> remain incomplete. Start with [resume notes](../ops/RESUME.md) and
> [current status](../ops/STATUS.md). Earlier sections retain their historical scope.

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
reference implementation, the native runtime's Rust sources and the Lean contract
model as package data. Compiling to a native executable additionally needs Cargo
with the pinned crates available offline (`cargo fetch --locked` once, from
`primordial/native_src`).

```sh
cd language
python3.11 -c "from setuptools import build_meta; build_meta.build_wheel('dist')"
python3.11 -m venv /path/to/venv
/path/to/venv/bin/pip install --no-index --no-deps dist/primordial_language-*.whl
/path/to/venv/bin/primordial --version
```

From any directory, with `PYTHONPATH` unset, `primordial check|run|compile|inspect`
behave as the `python3 -m primordial` commands below. `primordial notices --output DIR`
assembles the third-party license bundle a compiled binary must ship with; see
[design/distribution.md](design/distribution.md). `tests/test_distribution.py`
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
for what that does and does not establish. Trace tooling remains open (VAL-F-TRACE).

## Run a general program

Requires Python3.11+ with SQLite. From the repository root:

```sh
export PYTHONPATH=language
python3 -m primordial check language/examples/general/collections.prm --json
python3 -m primordial run language/examples/general/collections.prm \
  --inputs '{"input":[1,2,3]}' --json
```

The result is6; change the runtime list to change the result. Supplying `true` as a
list member rejects with E_INPUT_TYPE. See [SPEC-v1.md](SPEC-v1.md) for the grammar,
checked Outcome examples and diagnostic repair guide, and
[feature records](design/core-feature-records.md) for each core addition's rationale.
General `compile` currently rejects E_NATIVE_UNAVAILABLE; it does not emit a fake
native executable. Durable general programs additionally use a host-selected store,
run ID and grants; see [runtime design](design/runtime.md) for those boundaries.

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
