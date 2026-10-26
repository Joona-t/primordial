# Primordial proof and contract checks

These are executed Lean 4.35.0 proofs with a bounded, explicit claim. Read
[verification design](../design/verification.md) for the source mapping, trust
boundary, excluded constructs and finite-domain limitations.

Run the model, authority and mapped examples using the pinned Lean binary:

```sh
python3 language/proofs/check.py --lean /path/to/lean-4.35.0/bin/lean
```

The runner builds into a temporary directory, checks warnings as errors, prints
axiom dependencies and leaves no compiled theorem artifacts in the repository.
`ops/lean-toolchain-receipt.json` records this mission's official archive hash and
actual platform installation. A toolchain is required; missing Lean is not a pass.

The existing inventory application has an optional finite contract:

```sh
PYTHONPATH=language python3 -m primordial contract prove language/apps/inventory.prm \
  --root language/apps --spec language/proofs/examples/inventory-reserve.json \
  --lean /path/to/lean-4.35.0/bin/lean --output /tmp/inventory-proof.lean --json
```

This proves 35 points from the actual function AST. It does not prove universal
inventory correctness. Output includes the exact generated proof hash and axiom
reports. `--output` creates a new file and never overwrites an existing one.

A host approves the exact program/specification pair in its separate authority:

```sh
PYTHONPATH=language python3 -m primordial contract init-authority \
  --authority-dir /tmp/primordial-host-authority --json
PYTHONPATH=language python3 -m primordial contract approve language/apps/inventory.prm \
  --root language/apps --spec language/proofs/examples/inventory-reserve.json \
  --authority-dir /tmp/primordial-host-authority --approval-name inventory-v1 \
  --lean /path/to/lean-4.35.0/bin/lean --json
PYTHONPATH=language python3 -m primordial contract check language/apps/inventory.prm \
  --root language/apps --spec language/proofs/examples/inventory-reserve.json \
  --authority-dir /tmp/primordial-host-authority --approval-name inventory-v1 \
  --inputs '{"stock":5,"amount":2}' --lean /path/to/lean-4.35.0/bin/lean --json
```

Choose a fresh authority directory. Keep it outside implementation write access.
The authority owner is trusted; this is not protection against an unrestricted
process running as that owner. Program/spec/verifier edits invalidate approvals.
Input `{ "stock": -1, "amount": 2 }` fails the input refinement. Input stock 4 is
valid at runtime but outside the declared proof domain, reported explicitly.
General recursion is supported by the language but excluded from finite proof
translation. No proof request can silently change the source or grant effects.
