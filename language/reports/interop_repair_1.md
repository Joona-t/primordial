# Interop repair 1 — 2026-10-26

## Summary

Resolved the source-inferred direct-script alias/hash consistency gap under the
original four ABI contracts. Implementation selftests pass; independent revalidation
is still the next gate. The historical scrutiny finding was inferred from source,
not an executed pre-repair changed-alias result. Its administrative interruption
and the separate passing surface audit remain recorded without edits.

## Implemented

`Registry` now replaces direct script argv references with their absolute resolved
hashed path, anchored at registration cwd. This includes Python/MCP relative paths
and extensionless Python scripts after interpreter flags. Additional recognized
script arguments and argv references to explicit dependencies are canonicalized too.
Python `-c`/`-m` are not confused with direct file paths; dynamically loaded modules
remain the host's explicit dependency responsibility.

Explicit noncanonical dependency paths gain an identity-bound `path_bindings` map
from absolute lexical path to resolved target. Before invocation or recorded-result
use, each binding must still resolve to that target. All canonical hashed files must
still resolve to themselves and match their bytes. Missing files and resolution
failures report E_FOREIGN_IDENTITY. Missing direct scripts reject registration with
E_FOREIGN_CONFIG.

Loaded script registrations retain their canonical original target if a former
alias changes. Reconstructing a registry from a changed alias changes its identity
and rejects old-run resume with E_RUN_MISMATCH. Dependency alias changes reject even
on a loaded registry, before a call or journal mutation.

Compatibility policy: already-canonical absolute configurations retain byte-exact
prior descriptors and hashes, tested against the former descriptor construction.
No empty binding field or unconditional ABI version bump is introduced. Old
relative/script-alias or dependency-alias descriptors necessarily differ under the
corrected normalization/binding rules and cannot silently resume. No journal is
rewritten, migrated or replaced by another run. The value ABI remains
primordial-foreign-1. No runtime/CLI/store/effect/budget semantics were changed.

## Left Undone

No requested path-binding case remains omitted. This repair does not make execution
an atomic snapshot or sandbox foreign code. A trusted filesystem owner can still
change files between preflight checks and process opens. Native semantic-descriptor
portability, remote HTTP implementation identity and undeclared dynamic imports
remain separate limitations. No external investigation, network target, real model
or paid API was used; fixtures are harmless temporary local scripts and the existing
loopback HTTP server.

## Files Changed

- `language/primordial/interop.py`: canonical invocation paths and checked dependency bindings.
- `language/tests/test_interop.py`: five additional regression methods.
- `language/design/interop/repair-1-plan.md`: preimplementation reasoning and plan.
- `language/design/interop.md`: path semantics and explicit compatibility policy.
- `language/reports/interop-repair-1/`: preserved initial fixture assertion failure,
  passing selftest/fullsuite/legacy logs.
- This implementation receipt.

No shared CLI/runtime, contracts, validation evidence, runtime cursors, unrelated
files or commits were changed by this repair worker. Other workers' changes remain.

## Verification

1. Actual Python and MCP tasks pause at checkpoint after the first call. For both
   absolute and relative script aliases, the alias then changes from benign A to
   benign B. Loaded registration resumes with A, performs exactly one remaining
   call, and never selects B. Reloaded configuration rejects the same run identity.
2. Extensionless relative Python/MCP scripts after `-I` execute through canonical
   bound argv and return the expected observation.
3. A relative explicit dependency alias is also passed as an argv file reference.
   Its argv is canonicalized; changing the alias rejects replay with
   E_FOREIGN_IDENTITY, identical database bytes and no additional invocation.
   Reconstructing the registry rejects E_RUN_MISMATCH, also without mutation.
4. A canonical script path is replaced with an alias to identical file bytes.
   Resolution drift still rejects E_FOREIGN_IDENTITY before any new call/mutation.
5. Existing canonical descriptor serialization/digest matches the former format
   exactly; missing direct script registration rejects before invocation.

Commands and observed results:

- `python3 -m unittest discover -s language/tests -p test_interop.py -v`:
  **14 passed in 6.957s**; `interop-repair-1/selftest.log`.
- `python3 -m unittest discover -s language/tests -v`:
  **135 passed in 18.711s**, no skips; `interop-repair-1/language-suite.log`.
  This is the previous 130 plus five new methods, including the real Rust/MCP/HTTP
  fixtures, runtime authority/budget repair cases, apps, editor and native checks.
- `PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q`:
  **122 passed in 0.111s**; `interop-repair-1/legacy-suite.log`.
- `git diff --check`: passed. Disk free remained 2.0GiB, above the 1GiB reserve.

The loopback suite used normal tool escalation because the default sandbox blocks
bind. No test was skipped or substituted. Initial repair selftest expected a
relative dependency lexical key under macOS `/var`; actual registration cwd was
canonical `/private/var`. The test expectation was corrected to the documented
registration-cwd rule, without relaxing product checks. That failed test log is
preserved in `interop-repair-1/initial-selftest.log`.

## Guidance Suggestions

Revalidate Python/MCP identity using actual loaded registration/checkpoint resume,
then inspect old-run rejection under a reconstructed changed registry. Treat the
historic audit concern as source-inferred and these as postrepair benign observations.
Retain exact canonical-descriptor compatibility and fail-closed old alias identity
policy in release/migration docs. Do not infer atomic execution or native-port
readiness from this repair.
