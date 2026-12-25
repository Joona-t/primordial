# Native helper A implementation receipt

Status: assigned native durable-host implementation complete and source frozen;
full native milestone acceptance remains with the native owner and independent
validator. No standalone Zenith handoff is asserted by this helper.

## Scope and integration

Owned product modules are `durable.rs`, `capabilities.rs`, `artifacts.rs`, and
`mailbox.rs` under `language/primordial/native_src/src/`. Design and plan were
persisted in `language/design/native/durable.md` before implementation. These
modules implement the accepted schema2 journal, scoped capabilities and descriptor
file reads, complete artifact ancestry verification/recovery, transactional local
publication/state/mailboxes, checkpoints and replay, shared process-safe external
intent/output budget admission, and persisted structured child lifecycle rules.

The host pins source closure, inputs, entry, adapter, semantics and foreign
registry identity. Provider/registry identity mismatch is rejected before store
open. Existing receipts still require current grants and valid source closure.
Pending external intents block retry. Local changes and receipts share a SQLite
BEGIN IMMEDIATE transaction. Database locks do not span provider calls or joins.

`inspect_general` and `reconcile_operator` are wired into the actual native CLI.
The public `reconcile` callback boundary accepts an explicit trusted-host
`ReceiptAuthority`. Operator attestation remains visibly different from provider
confirmation; the builtin Claude adapter has no authoritative reconciliation
lookup. The tests label their custom verifier synthetic.

The canonical journal decoder uses the shared codec with its explicit nesting
bound and finite-float round-trip parser. Full-u64 host budgets and larger decimal
CLI budget admission are covered. The native CLI owner handles the latter by
saturating values above u64::MAX, a representational accounting limit rather than
a smaller source-program budget. No syntax or reference semantics were changed
by this helper.

## Final verification

Command, with the shared target selected to avoid duplicate build caches:

```sh
PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target \
python3 language/tests/native_durable/run.py \
  --report language/reports/native_r1/durable-tests-final.json
```

Result: **16 methods passed in 18.406 seconds**. Exact transcript:
`durable-tests-final-after-lock.log`; structured command, exit, stdout, stderr and
observation evidence: `durable-tests-final.json`. Production compiler records in
that JSON retain binary, generated-source, IR, and runtime-source hashes. This run
includes the final shared decoder and float_roundtrip feature change. The fixture
Cargo.lock was refreshed offline first, recorded in `durable-lock-refresh.log`.
The unittest wrapper `language/tests/test_native_durable.py` includes the same
methods in the required full-suite discovery.

Coverage includes:

- Actual generated native programs resuming reference paused journals and the
  reverse, with Unicode source evidence and one durable intent/outbox record.
- Actual process exit before local commit, after local commit, and after external
  intent; rollback or receipt replay without repeating committed actions.
- Independent OS-process races for shared call/output budgets and state CAS.
- Artifact ancestor corruption, missing source recovery, malformed typed receipts,
  readonly missing-store inspection and unchanged unsupported schemas.
- Current grant admission for cached receipts and successful children; terminal
  failed children do not relaunch; cancellation, consumption and unjoined-child
  checkpoint rules.
- Mailbox ordering/history, deduplication, versions, capacity/backpressure and
  fingerprint validation; mixed-engine state/mailbox replay.
- Scoped descriptor file reads, traversal/escape refusal, missing files and grants.
- Unknown external outcome preservation, receipt binding/reuse rejection, explicit
  operator uncertainty, and synthetic provider authority in both engine directions.
- An actual recursive source value deeper than 128 JSON containers: reference
  pause, native intent crash, native reconciliation/inspection, native second
  pause, and reference completion.
- Full unsigned host budgets, above-u64 decimal CLI budgets, negative budget and
  malformed seconds refusal before store creation.

## Failed evidence retained

Earlier logs remain available. Initial suite failures identified the native CLI's
missing completion envelope (fixed by its owner) and a test oracle that attempted
recovery after unrelated corrupted derive history had already correctly blocked
startup (probe moved to an isolated store). Helper B's real compiled transport
integration found an incorrect scopes-map interpretation in helper A; it was
fixed to admit each effect/resource string once, and helper B reran all four
transports in both replay directions successfully. Those transport results belong
to helper B's receipt, not this focused sixteen-method claim.

`durable-tests-final-codec.log/json` retain a zero-test locked-build refusal after
the shared manifest changed. Refreshing the owned fixture lock offline resolved
it; the final-after-lock transcript above is the accepted final focused run.
Earlier pass logs represent earlier source snapshots and are not substituted for
this final run.

## Limits and remaining integration

Tests are evidence, not a formal proof of this Rust runtime. SQLite/OS durability,
the native compiler/checker/codec, trusted host configuration, registry descriptors
and launched executables are part of the trust boundary. Scoped file access is
not an OS sandbox for a malicious host. Source provenance proves identity and
recoverability, not truth. External side effects still have uncertain outcomes;
no cross-service exactly-once claim is made. No paid provider or real external
service was required by these tests. Synthetic callback authority is not proof of
an actual provider receipt.

No known helper-A implementation blocker remains. Complete language discovery,
legacy compatibility, application coverage, performance comparison, stable binary
receipt, independent validation and native Zenith handoff belong to the native
owner/parent. Source hashes in `durable-helper-a-hashes.json` bind this helper's
product, fixtures, test wrapper, design and final evidence snapshot.
