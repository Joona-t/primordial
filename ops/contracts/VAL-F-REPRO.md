# VAL-F-REPRO: Reproducible builds

Surface: artifact.
Needs: VAL-F-PACKAGE, VAL-F-LOCK.
Behavior: Pinned source/dependency/compiler identities yield byte-identical artifacts across two clean directory roots. Environment assumptions and any platform limits are explicit.
Evidence: Two clean builds, compiler and lock hashes, artifact hash equality and tamper/missing dependency rejection; no stale artifacts.
Fail: Missing required evidence or undisclosed scope reduction is not a pass.
