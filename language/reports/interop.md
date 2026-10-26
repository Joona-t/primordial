# Interop implementation receipt — 2026-10-26

## Summary

Implemented the four assigned checked ABI targets through real local executables
and typed Primordial tasks. This is an implementation/selftest receipt, not an
independent validation verdict and not whole-roadmap completion.

## Implemented

| Contract | Actual execution evidence |
|---|---|
| VAL-E-ABI-PYTHON | Real Python JSON subprocess called by typed source; valid output, malformed I64-as-Text, forged Artifact object, protocol/nonzero errors, denial, revoked replay, bounds and no duplicate invocation |
| VAL-E-ABI-RUST | Real compiled Rust executable (serde_json 1.0.150, offline Cargo), same typed program/error/provenance/authority/bounds matrix; not a Python launcher |
| VAL-E-ABI-MCP | Real stdio JSON-RPC fixture enforcing initialize -> initialized -> tools/call; fixed registered tool and argument names; same negative/authority/uncertainty matrix |
| VAL-E-ABI-HTTP | Real loopback HTTP subprocess server, fixed registered POST URL and JSON schema; same matrix plus redirect refusal and changed endpoint identity rejection |

The host registry supplies closed primitive/List/Outcome parameter/result types,
fixed named scopes, executable/adapter configuration, semantic revision, bounds
and content hashes. The general checker sees these as ordinary Intrinsic entries.
The runtime checks the Program signature manifest and adds the canonical registry
digest to run identity. No source syntax, arbitrary import, URL/argv construction,
new grant expression, or opaque foreign handle type was added.

Authority is checked before fresh invocation and recorded-result use. Foreign
intents reuse the atomic SQLite external-call reservation invariant repaired in
runtime_repair_1, and output admission reuses aggregate retained-output accounting.
Responses are typed before observation; no foreign result becomes verified evidence.
Every successful foreign receipt declares verified_provenance=false and opaque
external effects. Unknown outcomes remain inspectable and block automatic retry.
The model attestation helper explicitly refuses foreign reconciliation.

Additional probes cover actual central CLI check/run across processes, a concurrent
two-process same-run invocation (one external launch), extra fixed resource scopes,
duplicate JSON keys, executable/script/schema/effect/argv/revision drift, strict
Bool/I64 distinction, and nested plain List/Outcome values. Legacy/general runs
without a registry retain their previous identity and schema.

## Left Undone

No assigned ABI transport is substituted with a mock or omitted. Scope limits are
explicit in design/interop.md: this ABI supports plain primitives/List/Outcome,
not nominal records or opaque evidence handles; MCP is the documented 2025-03-26
stdio subset with one JSON text result, not the entire MCP feature set. Foreign
side effects remain opaque and the selected executables are trusted, not OS
sandboxed. Dynamically loaded dependencies must be listed by the host; filesystem
owners can still race executable replacement. HTTP pins endpoint/protocol semantics,
not the remote implementation's changing contents or truthfulness. No foreign
reconciliation/idempotency guarantee, real remote account, model, or paid API was
used. These limits are not claims of broader verification.

## Files Changed

- `language/primordial/interop.py`: registry, identity, plain ABI schema, subprocess adapter.
- `language/primordial/interop_broker.py`: bounded exact HTTP and actual stdio MCP.
- `language/primordial/interop_cli.py`: host-only manifest loader.
- `language/primordial/general_runtime.py`: optional registry signatures, typed foreign
  dispatch, run identity, durable intent/observation/budgets, foreign attestation refusal.
- `language/tests/test_interop.py`: nine methods with parameterized four-transport matrix.
- `language/tests/fixtures/interop/`: Python/MCP/HTTP fixtures and Rust source/Cargo lock.
- `language/design/interop.md`, `language/design/interop/{research,plan}.md`.
- `language/reports/interop/`: selftest/fullsuite/legacy/Python3.11 logs and small benchmark.

Central `__main__.py` registry insertion was performed by editor_worker after
coordination, not edited by this worker. No validators, contracts, GPD state,
shared summaries, unrelated changes or commits were modified by this worker.

## Verification

- `python3 -m unittest discover -s language/tests -p test_interop.py -v`: 9 passed,
  four real transport paths,6.274s. Log: interop/selftest.log.
- `python3 -m unittest discover -s language/tests -v`: 129 passed in 18.283s,
  including existing native checks, runtime repair regressions, apps and editor.
  Log: interop/language-suite.log.
- `PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q`:
  122 passed in 0.118s; existing deprecation warnings preserved. Log: interop/legacy-suite.log.
- `python3.11 -m unittest discover -s language/tests -p test_interop.py -v`: 9 passed in 5.552s. Log: interop/python311.log.
- `python3 language/bench.py --rounds 5`: original v0.1 microbenchmark executed;
  median fresh 52.412ms/replay 3.695ms, parse 1.088ms/verify 0.158ms. This is a small
  continuity check, not a foreign-boundary benchmark or Rust performance claim.
  Historical 30-round baseline fresh 53.972ms/replay 3.587ms is not a controlled
  like-for-like performance experiment. Raw result: interop/reference-benchmark.json.
- `git diff --check`: passed. No fixture binaries/store databases were retained.
  Disk remained 2.2GiB free, above the 1GiB reserve.

Environment note: the default execution sandbox denies loopback bind with
PermissionError. Normal tool escalation allowed the local HTTP suite; no skip or
stub replaced that test. The earlier editor sandbox-failure evidence remains in
`language/reports/editor/language-suite-final.log`. The fixture harness now emits
bounded startup stderr and returncode so validators see this setup failure directly.
Initial selftest mistakes (missing return syntax, expected wrong diagnostic layer)
were corrected before the passing receipts; no language rule was loosened for them.

## Guidance Suggestions

Independent validators should run the matrix with loopback bind permission and
inspect g_intents/events/provider_receipts after failed calls. Use the actual
registry loader, not raw host stubs, to test schema/endpoint drift. A nominal foreign
schema or verified lineage adapter requires its own design and tests; never accept
an arbitrary returned Artifact dictionary. Native owners should preserve the same
registry digest, dynamic addresses, effects, JSON canonicalization and uncertainty
semantics when adding foreign call support. Release/docs integrator should merge
these constraints and executed results into shared VALIDATION/REMEMBRANCE/BUGS.
