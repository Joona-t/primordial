# proofs_repair_1 — repair receipt for lane "proofs" (VAL-D-PURE / VAL-D-AUTHORITY / VAL-D-CONTRACTS)

Date: 2026-10-27. Branch `claude/primordial-language-continue`, checkout `~/Documents/primordial`.
Input: `language/validation/proofs_scrutiny_r1/report.md`, one product defect assigned (D1,
severity low): fourteen contract/proof diagnostic codes raised by `primordial/contracts.py` and
`primordial/contract_cli.py` are absent from `design/editor/diagnostic-codes.json`.
Python: `~/.local/bin/python3.11` (3.11.17). No commit, no push, no branch change. Scratch:
`/private/tmp/proofs_repair_1/` (empty; everything I kept is under `reports/proofs_repair_1/`).

## Summary

The defect is real against the committed tree: `HEAD` registers 117 codes and all fourteen named
codes are missing. It is already closed in the working tree, not by me: the `fgates_repair_1`
lane's uncommitted D4 fix (`reports/fgates_repair_1.md` §D4) added twenty codes to the registry,
including exactly these fourteen, and added
`tests/test_editor.py::DiagnosticTests::test_every_code_the_python_package_raises_is_registered`,
which scans every `Diagnostic(`/`fail(`/`error(` emission site under `primordial/**/*.py` and
fails on any unregistered code. I reproduced the defect at `HEAD`, verified the working-tree
fix independently (same scan, both registries), confirmed that the scan covers the lane's
`error(...)` helper in `contracts.py` and the direct `Diagnostic(...)` raises in
`contract_cli.py`, ran the test file that guards the registry, and changed no product file.
Re-adding the same fourteen lines would have been a no-op or an overwrite of another lane's
file, both forbidden by the lane rules.

The proof lane's larger finding (D2: pinned Lean 4.35.0 absent from `/private/tmp`) is an
environment prerequisite, not a product defect, and was not assigned to me; it is still true on
this host today (see Verification) and `tests/test_contracts.py` still refuses 10 of 18 methods
by design. That is reported below as not done, not as passed.

## Reproduced

Validator's command, run by me against the committed registry (`git show HEAD:…`):

```
for c in $(grep -oh "'E_[A-Z_]*'" language/primordial/contracts.py language/primordial/contract_cli.py | tr -d "'" | sort -u); do
  grep -q "\"$c\"" <HEAD copy of diagnostic-codes.json> || echo MISSING-AT-HEAD $c; done
```

Output: fourteen lines — `E_CONTRACT_APPROVAL E_CONTRACT_AUTHORITY E_CONTRACT_LIMIT
E_CONTRACT_POST E_CONTRACT_PREDICATE E_CONTRACT_PROOF E_CONTRACT_RECURSION E_CONTRACT_SCHEMA
E_CONTRACT_SCOPE E_CONTRACT_UNSUPPORTED E_PROOF_AXIOM E_PROOF_TIMEOUT E_PROOF_TOOL E_REFINEMENT`.
`HEAD` registry size: 117 codes (the validator counted 118 because one other lane's
`E_NATIVE_TOOLCHAIN` line was already in the working tree when it ran). Defect confirmed.

The same command against the working-tree registry prints nothing (0 missing, 138 codes).
`git log -- language/design/editor/diagnostic-codes.json` shows no commit after `d5a657e`
(store migration), so the closure is the uncommitted `git diff` on that file: +21 lines, all
`"runtime-or-host"`, among them the fourteen above plus `E_FOREIGN_VERSION`, `E_IR_LIMIT`,
`E_IR_OPCODE`, `E_NATIVE_BUILD`, `E_NATIVE_CHECKER`, `E_NATIVE_RESOURCES`, `E_NATIVE_TOOLCHAIN`.
`reports/fgates_repair_1.md` (02:56 today) claims the first twenty of those plus the registry
test; `reports/licensing_r1.md` claims `E_NATIVE_TOOLCHAIN`. Read as claims, then verified below.

## Fixed

Nothing further to fix in product for D1. What I verified about the fix that is in the tree:

1. **Completeness for this lane.** Independent scan (`reports/proofs_repair_1/registry-before-after.log`)
   using the new test's regex over `language/primordial/**/*.py`: 134 distinct codes raised;
   all 15 codes that appear as string literals in `contracts.py` + `contract_cli.py` (the
   fourteen plus `E_INPUT`) are found by the scan, so the test genuinely guards them. Against
   `HEAD`: 14 lane codes missing, 21 raised codes missing overall. Against the working tree:
   0 and 0.
2. **Coverage of the lane's raise paths.** `contracts.py:33` defines `def error(code, message):
   raise Diagnostic(code, message)` and every `E_CONTRACT_*`/`E_PROOF_*`/`E_REFINEMENT` site in
   that file goes through `error('E_…', …)`; `contract_cli.py` raises `Diagnostic('E_PROOF_TOOL', …)`
   and `Diagnostic('E_INPUT', …)` directly. The test's pattern `(?:Diagnostic|fail|error)\(\s*['"]E_…`
   matches both forms.
3. **Category.** All fourteen are registered as `runtime-or-host`. That matches the registry's
   existing convention for host-side CLI refusals carried without a source span (`E_HOST_IO`,
   `E_INPUT_TYPE`, `E_LOCK_*`, `E_PACKAGE_*`) and `design/editor.md`'s rule that runtime/host
   errors have `span=null`; `contracts.py` constructs `Diagnostic(code, message)` with no span.
   The registry's six categories (`effect, format, module, runtime-or-host, syntax, type`) are
   unchanged. The registry stays sorted (the new test asserts this) and parses as JSON.
4. **Design text.** `design/verification.md` §"check" already says failures carry structured
   `E_CONTRACT_*`, `E_REFINEMENT` or `E_PROOF_*` diagnostics; `design/editor.md` points to the
   registry as the code list. No design file enumerates the codes individually, so no doc edit
   is owed beyond the registry itself.

No assertion, oracle or contract was weakened; I edited no product or test file.

## Not fixed and why

- **D2 (pinned Lean absent).** Not a product defect and not in my assignment. On this host today
  `/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean` does not exist and
  `PRIMORDIAL_LEAN` is unset. Re-provisioning is the owner's call
  (`ops/lean-toolchain-receipt.json`, SHA-256 `c0c6f34f…77c2`); I did not download a toolchain.
  Consequence: every kernel-dependent claim in `reports/proofs_r2.md` and VALIDATION.md's
  second-machine entry remains unreproduced here, and `tests/test_contracts.py` refuses as
  designed (below).
- **Rust-emitted codes.** The new registry test scans the Python package only; codes emitted by
  the native checker/runtime are outside it (noted as open by `fgates_repair_1`). Not in my lane.
- **Committing the fix.** Not permitted for repair agents; the working-tree change belongs to
  `fgates_repair_1` and the integrator.

## Files Changed

- `language/reports/proofs_repair_1.md` (this receipt, new)
- `language/reports/proofs_repair_1/test-editor-py311.log` (new)
- `language/reports/proofs_repair_1/registry-before-after.log` (new)
- `language/reports/proofs_repair_1/test-contracts-py311.log` (new)

No product, test, design or shared-record file was modified by this lane. The registry and
`tests/test_editor.py` diffs present in the working tree are `fgates_repair_1`'s (and one
`licensing_r1` line) and were left exactly as found.

## Verification (exact commands, run from `~/Documents/primordial` unless noted)

| Command | Observed |
|---|---|
| `git show HEAD:language/design/editor/diagnostic-codes.json \| python3.11 -c "import json,sys;print(len(json.load(sys.stdin)['codes']))"` | `117` |
| validator's loop (above) against the `HEAD` copy | 14 `MISSING-AT-HEAD` lines (defect reproduced) |
| validator's loop against the working-tree registry | no output (0 missing) |
| `git diff language/design/editor/diagnostic-codes.json` / `git log --oneline -5 -- …` | +21 lines, uncommitted; last commit touching the file `d5a657e` |
| `python3.11 - <<EOF` scan script (saved output `reports/proofs_repair_1/registry-before-after.log`) | 134 codes raised in `language/primordial`; lane codes all found by scan; HEAD missing 14 lane / 21 total; working tree missing 0 / 0; sorted `True`; lane categories `['runtime-or-host']` |
| `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target ~/.local/bin/python3.11 -m unittest discover -s language/tests -p 'test_editor.py' -v` | **13 tests, OK**, 0.877 s; includes `test_every_code_the_python_package_raises_is_registered … ok`. `reports/proofs_repair_1/test-editor-py311.log` |
| `cd language && PRIMORDIAL_CARGO_TARGET_DIR=… ~/.local/bin/python3.11 -m unittest tests.test_contracts -v` | **18 run, 8 passed, 2 failures, 8 errors, exit 1**, 0.167 s. All ten non-passing methods stop on the toolchain path (`Pinned real Lean toolchain is required; no proof skip` / `FileNotFoundError: '/private/tmp/primordial-proof-tools'`). Designed refusal; **not a pass, not done**. `reports/proofs_repair_1/test-contracts-py311.log` |
| `ls -la /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean; echo $PRIMORDIAL_LEAN` | `No such file or directory`; empty |
| `git diff --check language/design/editor/diagnostic-codes.json language/tests/test_editor.py` | clean |
| `python3.11 -c "import json;json.load(open('language/design/editor/diagnostic-codes.json'))"` | parses |
| `df -g /private/tmp` | 24 GiB free (≥ 1 GiB rule kept) |

Not run: the full suite (integrator's job), any Lean kernel check, any native build, the
3.15 `.venv` interpreter, the live provider test. No network calls, no paid API.

## Shared record snippets

**For VALIDATION.md** (append to the proofs/validation entries):
> proofs_repair_1 (2026-10-27): validator D1 (fourteen `E_CONTRACT_*`/`E_PROOF_*`/`E_REFINEMENT`
> codes unregistered) reproduced against `HEAD` (117-code registry, 14 missing) and found already
> closed in the working tree by `fgates_repair_1`'s registry fix (+20 codes) and its new
> `test_editor` registry-completeness test, which scans `Diagnostic(`/`fail(`/`error(` sites
> and covers `contracts.py`'s `error()` helper. `test_editor.py`: 13 passed on Python 3.11.
> `test_contracts.py`: 8/18, ten toolchain refusals — pinned Lean 4.35.0 still absent from
> `/private/tmp` on this host; kernel evidence remains unreproduced here.

**For REMEMBRANCE.md:**
> Two lanes fixing one registry at once is a sign the registry needed a test, not two editors.
> `fgates_repair_1` added that test; after this, "register your codes" is a failing test, not a
> reminder. The repair agent for a lane should check the working tree, not just `HEAD`, before
> re-fixing a finding: here the fix had landed from a neighbouring lane an hour earlier.

**For BUGS_AND_ITERATIONS.md:**
> proofs D1 (unregistered contract/proof codes): closed by the shared registry fix and the
> emission-site registry test in `tests/test_editor.py`; the test does not yet cover codes
> emitted by the Rust checker/runtime. proofs D2 (Lean 4.35.0 missing from `/private/tmp`):
> open, environment; re-provision from `ops/lean-toolchain-receipt.json` to a durable path.

**For plan.md / ops/STATUS.md** (one line):
> proofs lane — D1 closed (registry complete, test-guarded, verified by `proofs_repair_1`);
> D2 open: pinned Lean absent on this host, proof evidence unreproduced since 2026-10-26.
