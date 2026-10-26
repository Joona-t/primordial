# Primordial Core 🜂

An experimental executable language for agent state, evidence, and actions.
Built as an additive branch of Primordial's research repository. The broader
destination is a full programming language; this is its first semantic core.

**Implemented:** a parser and static type/effect checker; immutable bindings;
explicit failure propagation; checked host grants; durable artifacts with verified
source chains; context eviction/recovery; checkpoint/restart; transactional local
publication; uncertain model-effect handling; canonical IR; independent Python and
Rust IR verification; structured CLI diagnostics.

**Not yet implemented:** general functions/modules, exhaustive pattern matching,
concurrency, live model integration, external delivery/reconciliation, a native
execution backend, a proof kernel, or a package ecosystem. The Rust checker does
not execute programs. No Rust-performance or formal-soundness claim is made.

## Run the example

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

## Compile and independently check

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

- [SPEC.md](SPEC.md): source grammar, semantics, trust boundary and IR format.
- [ROADMAP.md](ROADMAP.md): native performance, minimal design, strict verification,
  general programming, agent interoperability and release gates.
- [research.md](research.md), [plan.md](plan.md): rationale and acceptance contract.
- [REMEMBRANCE.md](REMEMBRANCE.md): authorship, decisions, known gaps and continuation.
- [AGENTS.md](AGENTS.md): scoped implementation instructions for future agents.

The repository has no license file at the reviewed base. This branch does not
invent an ownership or licensing decision; settle distribution terms with the owner
before packaging a public language release.
