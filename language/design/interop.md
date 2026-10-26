# Checked foreign ABI — semantics and trust boundary

Implementation: `primordial.interop`, `interop_broker`, `interop_cli`, and the
registry hooks in `general_runtime`. Research and preimplementation plan are in
`design/interop/research.md` and `design/interop/plan.md`.

## One language surface

Foreign registrations add ordinary intrinsic signatures; there is no source
import, eval, URL, subprocess, dynamic tool name, or grant expression:

```primordial
module main;
task main(input: Text) -> Text effects [foreign.call] {
    return foreign_echo(input);
}
```

The trusted host supplies `--foreign-registry registry.json` to check/run. A registry
has `{ "abi": "primordial-foreign-1", "entries": [...] }`. For example an entry is:

```json
{
  "name": "foreign_echo",
  "params": ["Text"],
  "result": "Text",
  "revision": "echo-v1",
  "transport": "python",
  "argv": ["/absolute/python3", "/absolute/echo.py"],
  "dependencies": [],
  "timeout": 10,
  "max_output": 65536
}
```

Paths and revision are host configuration, not values provided by source. The
Python/Rust executable reads one UTF-8 JSON object from stdin:
`{"abi":"primordial-foreign-1","arguments":["hello"]}` and writes exactly
`{"value":"observed:hello"}` to stdout. Diagnostics belong on bounded stderr.
The local fixtures implement this protocol and Rust is compiled/executed directly.

`transport: rust` uses the same process ABI. `transport: mcp` adds a fixed `tool`
and unique `parameter_names` matching the positional types. `transport: http`
uses a fixed `url`, no argv, and always POSTs the same ABI envelope with JSON
Content-Type/Accept. HTTP permits HTTPS or loopback HTTP, forbids credentials in
URLs/fragments/control characters, disables proxies and refuses redirects. There
is no interpolation of source data into URL, method, headers, argv, import or tool.

The mandatory effect is `foreign.call`, scoped to the registered intrinsic name.
Optional `scopes` maps additional existing effect names to fixed host resource
names. The function's effects are exactly those keys plus foreign.call. Every
required effect must be declared by the task and granted for its registered
resource before invocation, including use of a recorded result. For instance
`{"grants":{"foreign.call":["foreign_echo"]}}` grants that single registration.
This grants invocation of a trusted adapter; it is not a sandbox for foreign code.

## Typing and evaluation rules

ABI types are Text, checked signed I64, Bool, Unit, List<T>, and Outcome<T>.
Signatures are closed (no polymorphic foreign type variables). Values use the
same JSON representation as the core, with strict complete field sets for
Outcome, exact Boolean/integer distinctions, valid UTF-8 and recursion/size
bounds. Duplicate JSON keys, nonfinite numbers, bad envelopes and wrong output
types fail closed. Input values are checked statically at calls and independently
at the host before creating an intent; returned values are checked before commit
and before becoming observable to the evaluator. Nominal record/union foreign
schemas are not part of this first ABI; callers may explicitly translate their
pure records to these plain types.

A registered call has type T precisely when its actual arguments match the host
parameter types and its required effects are a subset of its enclosing task's
effects. Runtime admission additionally requires every registered resource grant.
The checked Program manifest must equal the execution registry signatures; no
host may silently swap a pure/typed signature for a different runtime binding.

Artifact, Recovery, Receipt and Child (including nested forms) are forbidden ABI
types. Foreign code cannot manufacture verified evidence or pass opaque handles.
Returned text remains an observation; text that claims it is verified is still
only text. An explicit later `remember` records a local text artifact, not proof
that the foreign claim is true. Foreign receipts state `verified_provenance:false`
and `opaque_external_effects:true`. Separate trusted host lineage validation would
be needed to create an evidence-aware bridge; no such promotion is implicit here.

## Durable identity, authority and bounds

The run identity adds the canonical registry digest only when a registry is
supplied. Unregistered existing runs retain exactly their previous identity.
The digest binds all entries: name, types, scopes, semantic revision, transport,
argv/tool/URL, timeout/output bounds, ABI and MCP protocol revision. Executable
bytes, recognized direct script arguments, explicit dependency paths and bytes,
and the HTTP/MCP broker plus interpreter bytes are pinned. Reopening the same
configuration after a pinned file change changes the run identity; reusing an
already-loaded registry checks pinned files before every fresh or replayed call.

Hosts must enumerate dynamically loaded dependencies and maintain the semantic
revision. This is not a hermetic build or an OS guarantee against a trusted store/
filesystem owner replacing executable files between hash verification and exec.
Foreign executables and their ambient OS permissions remain trusted. Host argv is
journaled: do not embed credentials in it. HTTP remote implementation bytes cannot
be pinned; fixed endpoint and protocol identity mean the observation is bound to
that configured endpoint, not that a server's implementation or claims are proven.

The ordinary dynamic event address is used unchanged. Under BEGIN IMMEDIATE the
host rechecks saved events, refuses unresolved intents, atomically checks the
aggregate external-call reservation count, and appends the immutable foreign
intent before launch. Existing model and foreign calls share this budget, including
uncertain reservations. The response is strictly validated, then its canonical
JSON bytes count toward the same atomic retained-output limit as model output.
A valid response and the observation receipt commit together. Replayed completed
calls invoke nothing. Revoked grants deny old responses too.

Malformed/protocol/error/timeout/oversize responses, death after an intent, or
output-budget/persistence failure leave the original intent uncertain. No retry,
row deletion, automatic substitution, or invented exactly-once remote guarantee
is provided. Foreign reconciliation is explicitly unsupported by the model-output
attestation helper; it cannot convert arbitrary foreign receipts into Artifacts.
Inspection continues to expose these intents in uncertain/provider_uncertain.

Python/Rust run in bounded subprocesses with isolated temporary cwd and the
existing environment allowlist. HTTP/MCP run inside a bounded broker subprocess;
its descendants share the outer process group and are reaped on completion/error.
Combined stdout/stderr, JSON payload, protocol frame bytes, response bytes, wall
time and cancellation are bounded. Deadlines remain host-invocation-local, not
persistent elapsed walltime. The committed-output cap bounds retained values,
not all bytes or tokens generated outside the host.

## MCP supported subset

The broker uses stdio JSON-RPC2 and protocol2025-03-26. It waits for initialize,
validates protocolVersion/serverInfo/tools capability, sends initialized, then
one fixed tools/call. A successful result must contain one text content item
whose text is the JSON value envelope. Errors, mismatched ids, unexpected server
requests/notifications, sampling, roots, binary/resource contents, alternate
protocol versions and streaming HTTP MCP are unsupported and fail closed.
A new process is used per operation. Server instructions/annotations are never
executed as host instructions or treated as authority.

Primary protocol references checked during design:
[MCP lifecycle](https://modelcontextprotocol.io/specification/2025-03-26/basic/lifecycle)
and [MCP tools](https://modelcontextprotocol.io/specification/2025-03-26/server/tools).

## Verification and inheritance

`python3 -m unittest discover -s language/tests -p test_interop.py -v` compiles a
real Rust executable offline and invokes all four adapters from typed Primordial
programs. It checks each transport's valid result, malformed/forged value, protocol
failure, absent/revoked grants, replay, timeout and byte bounds; also actual CLI,
exact HTTP endpoint/redirect refusal, schema/effect/command/dependency drift,
extra scope restrictions, duplicate JSON and two independent CLI processes.
Local HTTP fixture startup requires loopback bind permission; a sandbox bind
failure is an environmental failure, never silently skipped or counted as a pass.
No test contacts an external service or real model/provider account.

## Path-binding repair 1 — identity compatibility

The first independent scrutiny lane withheld Python/MCP acceptance on a
source-inferred alias/hash mismatch; it did not execute a changed-alias case before
its interruption. The separate surface lane's executable matrix passed. Those
historical reports remain intact. The repair's benign local observations are in
`reports/interop_repair_1.md` and do not retroactively make the original finding a
reproduced pre-repair result.

At registration, direct script argv references become absolute resolved paths,
identical to the paths whose bytes are hashed. Python script discovery handles
interpreter flags and extensionless scripts; `-c`/`-m` are not interpreted as file
paths and dynamically loaded modules still require explicit dependencies. Existing
recognized script-file arguments also become canonical paths. Relative paths are
anchored at the host's registration working directory, not the source module or
registry JSON directory. Execution retains its isolated temporary cwd. Script
`__file__` and script-relative imports consequently use the canonical script path.

A loaded registration invokes its canonical original target even if a former
script alias later points elsewhere. Reconstructing the registry from that changed
alias binds a new target and changes run identity. Explicit dependency paths are
resolved at registration as well. For any noncanonical dependency spelling, the
descriptor records `path_bindings: {absolute_lexical_path: resolved_target}`.
Before fresh or replayed calls, each lexical binding must still resolve to its
recorded target. An argv argument that refers to a declared dependency is normalized
to that same target. Every hashed canonical path must itself still resolve to itself,
then pass its content hash check. Missing files, changed targets and resolution
failures reject with E_FOREIGN_IDENTITY before invocation.

Compatibility is deliberate and conditional: already-canonical absolute scripts
and dependencies produce exactly the prior descriptor bytes/digest; no empty
path_bindings field or global ABI bump is added. Relative/alias script arguments
now canonicalized, or dependency aliases requiring bindings, produce a different
identity than old descriptors. Resuming such an old journal returns E_RUN_MISMATCH.
There is no automatic journal rewrite, migration or replacement-run workaround.
The `primordial-foreign-1` value envelope, store schema, grants, intent and budget
semantics are unchanged. This is not native descriptor portability.

The trusted-filesystem limitation still applies: these are preflight consistency
checks, not an atomic snapshot or an OS sandbox. A filesystem owner may still change
files between verification and process file opens. No stronger claim is made.
