# Read-only source analysis — repaired interop path binding

This lane runs no new language programs, fixture executables, process tests or network tests. It reviews source and saved evidence, then relies on the separately assigned independent `interop_surface_r2` lane for fresh executable observations. The prior administrative-only restriction remains in force.

## Prior finding and repair

The original Python/MCP finding was source-inferred, not an observed pre-repair alias result. It concerned a discrepancy between the path stored in a hash map and the script path actually passed to an interpreter. It did not establish a type/provenance/grant exploit and did not assume foreign code could be OS-sandboxed.

Current `language/primordial/interop.py` resolves that discrepancy for the intended registered script paths:

1. `direct_script_index` (lines79–94) identifies direct Python/PyPy scripts after interpreter flags, including extensionless paths, while separating `-c`/`-m` execution from direct-file discovery. Other recognized script arguments remain subject to explicit normalization. Dynamically loaded imports are still a host dependency responsibility.
2. Registry lines193–204 map explicit dependency lexical absolute paths to resolved targets. Only noncanonical spellings add `path_bindings`, and this field is serialized into endpoint and registry identity.
3. Registry lines209–226 canonicalize argv0 and replace each declared/direct/recognized script argv reference with the same target added to the hashed-file set. A loaded direct-script registration therefore invokes the original canonical file rather than a former alias's later target.
4. `verify_files` lines122–132 checks every explicit dependency alias still resolves to its recorded target; every canonical hashed file still resolves to itself; then content hashes must match. Missing/looping paths reject `E_FOREIGN_IDENTITY`.
5. Existing `general_runtime._foreign` checks those files before using a saved foreign observation as well as before launching a fresh invocation. Endpoint invocation checks them again. Current resource grants are still checked by `_admit` before that dispatch.
6. Reconstructing a registry from a changed alias changes canonical argv/files or dependency binding data. The existing registry-digest run identity therefore rejects old-run resume. The repair does not rewrite any journal or silently choose a new run.

These are source conclusions. The independent surface lane must supply fresh observations of loaded registration resume, changed-registry rejection and the remaining four-ABI behavior before final acceptance.

## Compatibility assessment

The compatibility policy is conditional and explicit. Already-canonical absolute script/dependency configuration retains its prior descriptor: no empty binding map, no unconditional ABI bump, and unchanged canonical encoding. Noncanonical script or dependency configurations may acquire corrected canonical argv or nonempty binding fields and therefore intentionally get new identity; old journals reject rather than migrate automatically. `primordial-foreign-1`, store schema, typed value envelope, authority, intents, output accounting and uncertainty semantics are not changed by this repair.

Canonical descriptor equality is an executable-evidence obligation as well as a source argument. Worker14/135/122 passing logs support the review, but are self-verification claims and cannot alone close this lane.

## Remaining boundaries

This is preflight consistency, not atomic executable/dependency snapshots or an OS sandbox. A trusted filesystem owner can still change files between checks and process opens. Explicitly undeclared dynamic imports, remote HTTP implementation identity, and native semantic-descriptor portability remain outside the claimed repair. The documented reference HTTP/MCP broker is not evidence of general native Primordial execution.

No unresolved concern in this bounded read-only review presently contradicts the intended direct-script/dependency repair. Final verdicts remain pending fresh independent surface evidence, attributed to its executing lane.

Final disposition: fresh independent surface evidence was reviewed and matched this source analysis. See report.md and evidence-review.json; all four reference-ABI targets pass. No tests were executed in this source/evidence lane.
