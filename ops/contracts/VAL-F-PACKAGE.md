# VAL-F-PACKAGE: Fresh isolated installation

Surface: CLI/package.
Needs: VAL-C-NATIVE.
Behavior: Installable local package provides primordial entry point outside checkout without PYTHONPATH, with clear platform/toolchain prerequisites and examples.
Evidence: Build package and install into fresh venv; run check/interpret/compile/inspect from unrelated cwd.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.
