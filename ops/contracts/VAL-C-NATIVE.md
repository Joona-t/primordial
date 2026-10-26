# VAL-C-NATIVE: True native execution

Surface: binary.
Needs: VAL-B-APP-INDEXER, VAL-B-APP-SERVICE, VAL-B-APP-WORKER.
Behavior: Compiler produces CPU binaries that execute variable inputs without Python or precomputed results; native values/collections/calls/errors have source maps.
Evidence: Build then run with Python unavailable and multiple runtime inputs; inspect binary and generated source for launcher/precompute shortcuts.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.
