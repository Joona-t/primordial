# VAL-E-COMPAT: Durable identity and legacy compatibility

Surface: CLI/data.
Needs: none.
Behavior: Legacy 0.1 journals resume under their original semantics while new semantics pin source/module/input/adapter identity; changes reject without mutation or duplicate actions.
Evidence: Existing 37+122 regression commands, legacy prechange store, changed module/input/adapter fixtures, separate semantics/version checks.
Fail: Missing required evidence, mocked live/proof/native behavior, or undisclosed scope reduction is not a pass.

Baseline: git 5e709ec; python3 -m unittest discover -s language/tests -v (original37 methods retained); PYTHONPATH=tools python3 -m unittest tools.test_forge_v1_convergence tools.test_forge_adapter -q (122 methods). Generate a prechange SQLite fixture from detached baseline and resume it under documented semantics without hash rewriting.
