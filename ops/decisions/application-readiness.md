# Application readiness — investigation, not implementation

The current general/runtime APIs can express all three required applications without
new grammar: document indexer (edits/tokenization/postings/query), versioned inventory
service (add/reserve/read), and mailbox task worker (parse/compute/publish/receipt).
Use pure Primordial helper functions and typed inputs; host harness only invokes CLI
and checks results. Use index-range divide/conquer to keep recursion logarithmic for
large lists and avoid copying every list tail. Permit larger fuel for legitimate inputs.

Indexer: exact case-sensitive whitespace-token queries, deterministic ordering,
deduplicated per-document terms, update/delete, duplicate/invalid ID rejection and
Unicode/empty/large inputs. State service: expected-version CAS, domain validation,
checked arithmetic and post-write checkpoint; identical run replay cannot write twice.
Task worker: enqueue/main entries, explicit job identity/text grammar (sum/count),
receive checkpoint and publish checkpoint; source+output+receipt returned explicitly.

Important service ordering: read state_version BEFORE state_get, compare supplied
expected version, then conditional write using that expected version. Reading data
first and version second could pair stale data with a newer version and lose an update.
For a consistent read response, check version again after data and reject mismatches.
CAS conflicts are runtime diagnostics; an already-observed stale request can return
an application Outcome. Do not describe separate reads as an atomic transaction.

Opaque input handles cannot be injected through JSON; obtain them through intrinsics.
Nominal JSON carries module-qualified $type. Use --input-file, host capabilities and
new run_id per distinct request; identical input/source/imports/run_id resumes.
General durable results use result; pure executor results use value. runtime-inspect
is the general inspector. checkpoint() is general pause; --stop-after is legacy.

Mailbox send returns sequence, not mailbox version; version increments on new sends
and successful consumption. Identical message ID/evidence deduplicates even after
consumption, conflicting evidence rejects. Receive returns Outcome<Artifact<Text>>,
not message metadata, so put job identity in its payload.

remember(computed_text) creates a root artifact; it does not attest derivation from
an input artifact. Returning source and result handles preserves an auditable pair
but is not a stored DAG edge. If the actual example needs a persisted computation
lineage, request a narrowly scoped library intrinsic with validated source references;
do not invent provenance or add syntax. Every stored source closure must still verify.

Native execution remains a later required gate. Checkpoints alone do not prove all
crash windows; use runtime fault hooks/process death in separate tests as appropriate.
