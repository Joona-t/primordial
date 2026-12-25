# VAL-E-RECONCILE: Explicit uncertainty reconciliation

Surface: CLI/data.
Needs: VAL-E-PROVIDER.
Behavior: Reconciliation appends receipt evidence bound to run/program/effect/adapter/input; wrong or replayed receipts reject; no evidence leaves outcome uncertain without auto-retry.
Evidence: Crash after response before receipt, valid receipt recovery and negative identity/reuse cases; pending history preserved.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.

Unsupported-provider lookup and absent receipt preserve uncertainty. Idempotency tokens and receipts must bind original intent and cannot authorize a new action; never infer success from no response.
