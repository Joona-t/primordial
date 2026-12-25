# VAL-E-MAILBOX: Durable bounded agent mailboxes

Surface: library/data.
Needs: VAL-E-CONCURRENCY.
Behavior: Messages have identity, ordering/version checks, deduplication, conflict handling and backpressure persisted across restart.
Evidence: Duplicate/reordered/version-conflicting messages, capacity overflow, restart and concurrent consumer probes.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.

Messages preserve source/evidence provenance across send/receive/restart and validate references at use time; forged/dangling lineage rejects. Run send/receive/conflict/backpressure from Primordial applications.
