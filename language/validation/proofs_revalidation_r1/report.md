# proofs_revalidation_r1 — revalidation of VAL-D-PURE, VAL-D-AUTHORITY, VAL-D-CONTRACTS after repair

Validator lane: `proofs_revalidation_r1` (product read-only; this directory and scratch under
`/private/tmp/proofs_revalidation_r1/` are the only places written). Date: 2026-10-27 (04:19–04:35
local). Branch `claude/primordial-language-continue`, checkout `~/Documents/primordial`, Python
`~/.local/bin/python3.11` (3.11.17). Inputs read as claims: `reports/proofs_r2.md`,
`reports/proofs_repair_1.md`, the earlier report `validation/proofs_scrutiny_r1/report.md`. The
earlier lane's probe scripts were reused (copied into `probes/`, paths changed, one parser fix) and
**every observation below comes from running them again now**; nothing from the earlier logs is
cited as evidence. The earlier report is unmodified.

## Verdict table

| Target | Verdict | One-line reason |
|---|---|---|
| VAL-D-PURE | **PASS** | Pinned Lean 4.35.0 (sha256 `d1d9c26a…8fcf`, commit `eb6cafb7`) executed by me through `proofs/check.py`: Core/Authority/ContractModel/CoreExamples compile with warnings as errors; all 14 expected theorems print, every axiom set is `[propext]` or empty; 10 deliberately false or weakened scratch mutants are rejected (6 of them by the kernel/elaborator after the linter was silenced), `sorry` and a custom axiom are refused by the runner; model↔evaluator mapping re-checked at 43 + 9 points, only the two documented divergences (depth fuel vs budget, unbounded `Int` literals). |
| VAL-D-AUTHORITY | **PASS** | Five authority theorems kernel-checked (`propext`/none); 3 Authority mutants rejected once the statement is kept and only the definition weakened; `Capabilities.admit/delegate` vs an independent transcription of the model: 5248 cases, 0 mismatches. Scope limits stated in §4. |
| VAL-D-CONTRACTS | **PASS, with one new product defect (D3, completeness, fail-closed)** | Real CLI, real Lean, independent program: proof-backed `prove`/`approve`/`check` succeed (20-, 128- and the roadmap's 35-point obligations); wrong spec, wrong code and a violated output refinement are rejected by `decide`; program/dependency/spec/verifier edits and the receipt-era verifier identity invalidate approvals before Lean runs; forged signatures, key-holder misuse, copied approvals, Lean-binary substitution, 8-way race and SIGINT/SIGKILL during Lean all fail closed; out-of-domain inputs are labelled `proof_applies_to_input: false`. D3: the translator refuses *true* obligations whenever a generated binder is unused (constant `expected`, unused parameter, unused `let`) because Lean's `unusedVariables` lint is promoted to an error — reported as `E_CONTRACT_PROOF: Lean rejected…`. |

Earlier defects: **D1 (unregistered codes) closed in the working tree, still open at `HEAD`** (uncommitted); **D2 (Lean absent) closed** — the pinned toolchain is back at the documented path and was executed here. Details in §6.

## 0. Prerequisites (`logs/lean-binary.log`, `logs/check-py.json`)

```
/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean  (49968 bytes, dated Oct 12)
sha256 d1d9c26a539f54fe839d2aa7760bf1ac1dd76a30b26e2c9684bebf2900038fcf
Lean (version 4.35.0, arm64-apple-darwin24.6.0, commit eb6cafb7290e8bd5f2937522d8d804f58f02bafc, Release)
PRIMORDIAL_LEAN unset (tests use the default path)
```
Disk free during the lane: 16–20 GiB. `PRIMORDIAL_CARGO_TARGET_DIR` was set for every test run
(nothing in this lane builds Rust). No network, no model provider, no live test, no full suite.

## 1. VAL-D-PURE

### 1.1 Kernel execution (`logs/check-py.json`, 2.5 s wall)
`python3.11 language/proofs/check.py --lean <pinned>` → `status: checked`. Per file, exit 0 and:

| File | Theorems printed | Axioms |
|---|---|---|
| Core.lean | `substitution_environment`, `parameter_substitution`, `typed_evaluation_safety`, `no_stuck`, `result_preservation` | all `[propext]` |
| Authority.lean | `execution_requires_grant`, `ungranted_cannot_execute`, `delegation_nonwidening`, `repeated_delegation_nonwidening`, `descendant_execution_requires_root_grant` | `[propext]`, `[propext]`, none, none, `[propext]` |
| ContractModel.lean | (no theorems; definitions only) | — |
| CoreExamples.lean | `exampleProgram_typed`, `example_yes`, `example_no`, `example_recursion_exhausts` | all `[propext]` |

No `sorryAx`, `Classical.choice`, `Quot.sound`, native-evaluation or custom axiom appears. The lane's
test file (`logs/test-contracts-py311.log`): `python -m unittest tests.test_contracts -v` → **18 run,
18 OK, exit 0, 7.8 s** (the earlier lane saw 8/18 with 10 toolchain refusals).

### 1.2 Kernel rejection of false/weakened statements (`probes/lean_mutants.py`, `logs/lean-mutants.log`, `lean-mutants.json`; `probes/lean_mutants_linter_off.py`, `probes/auth_mutant_precise.py`)
Scratch COPIES only; pristine copies compile in the same scratch (baseline exit 0 ×4), so every
failure below is the mutation. Important methodological point found on the way: with
`-DwarningAsError=true` Lean's `unusedVariables` linter fires *before* the kernel verdict when a
mutation leaves a binder unused ("Variable name `v` is not explicitly referenced"). Three mutants
were first rejected for that reason only; I re-ran them with `set_option linter.unusedVariables
false` so the verdict is the elaborator/kernel's.

| Mutant (file) | Exit | Genuine reason |
|---|---|---|
| `theorem false_claim : (1:Nat) = 2 := by decide` appended (Core) | 1 | `decide` evaluates to false |
| `no_stuck` body replaced by `sorry` (Core) | 1 | "declaration uses `sorry`" is an error under warnings-as-errors; runner mirror → `failed` |
| `call` body evaluated in caller `env` instead of `[v]` (Core) | 1 (linter) → 1 with linter off | "Application type mismatch" at `ih (parameter_substitution hv) …`: the safety proof depends on the fresh-parameter-environment rule |
| `Typed.branch` accepts any condition type (Core) | 1 | "Application type mismatch" in the non-Bool contradiction steps |
| `no_stuck` strengthened to `≠ .exhausted` (termination) (Core) | 1 | unsolved goals |
| custom `axiom cheat : ∀ P, P` used by a new theorem (Core) | **0 (kernel accepts)** | `#print axioms` shows `[propext, cheat]`; **`check.py` mirror → `failed`** (axiom filter) |
| unbound variable yields `.value .unit` instead of `.stuck` (Core) | **0** | not a false statement: typed programs never reach that branch, so all five theorems remain true. Shows the theorems constrain only well-typed programs (§4) |
| `DelegationAccepted` allows a child wildcard (Authority) | 1 | "Function expected" — `delegation_nonwidening` no longer proves |
| `monitor` always returns `some` (Authority) | 1 (linter) → 1 with linter off | `split` finds no `if`; `execution_requires_grant` fails |
| `Admitted` drops `effect ∈ declared` — first attempt replaced both the definition and the theorem statement (my `str.replace` hit two occurrences) | 0 | weaker **true** theorem; not evidence. Redone precisely: |
| `Admitted` weakened, theorem statement kept (Authority, linter off) | **1** | "Type mismatch … expected `effect ∈ declared ∧ Granted …`"; `#print axioms` shows `sorryAx` on the two dependent theorems |
| `example_yes` expects `"no"` (CoreExamples) | 1 | `decide` proved the proposition false |
| `example_recursion_exhausts` claims `.value (.int 0)` (CoreExamples) | 1 | `decide` proved the proposition false |
| `checked` upper bound off by one (ContractModel) | **0** | ContractModel has no theorems; a wrong model compiles. Only `verifier_identity()` (hash of this file) protects approvals — confirmed in §3.6 |
| runner mirror: extra theorem with `#print axioms` added | runner `failed` | exact expected-name set enforced |
| runner with `--lean /usr/bin/true` | exit 1 "Pinned Lean 4.35.0 required" | version gate |

### 1.3 Mapping claims vs the real evaluator (`probes/evaluator_vs_model.py`, `logs/evaluator-vs-model.log`, `evaluator-vs-model.json`; `logs/pure-scope-vs-examples.log`; `probes/strictness_unconfounded.py`)
The 43 evaluator points of the earlier lane were re-run: identical outcomes (lexical shadowing 7/7,
callee cannot see caller locals `E_UNBOUND`, Bool-only conditions `E_TYPE`, checked I64 `E_OVERFLOW`
at MAX+1 / −MIN / 2^32·2^32, `MIN−0 = MIN`, strict unused let/argument, lazy `&&`/`||`,
`text_len("🜂é") = 2`, Outcome equality `E_TYPE`, `/` and `%` truncate toward zero and are excluded
from the translator). Fuel: minimum evaluator `budget` 3 / 11 / 15 for `main(x)=x`, `id(id(x))`,
`id(id(id(x)))` versus Core depth fuel 2 / 3 / 4; unbounded recursion stops as `E_RECURSION`
(depth limit) or `E_BUDGET` (budget 20) where the model has one `.exhausted`. Literal
`9223372036854775808` → `E_OVERFLOW` at load while Core admits every `Int`. Both divergences are
the ones `design/verification.md` documents; **no undocumented divergence found.**

New this lane, under the real kernel with every binder referenced (so the lint is silent): the
ContractModel and the evaluator agree at all 9 fresh points — `false && (MAX+1==0)` and
`true || …` proved / `False`,`True`; `true && (MAX+1==0)` at MAX rejected by `decide` /
`E_OVERFLOW`, at 0 proved / `False`; an argument that is computed but never used (`k2(x, x+1)` at
MAX) rejected / `E_OVERFLOW` (strict), at 1 proved / 1; a dead `let x+1` at MAX rejected /
`E_OVERFLOW`, at 1 proved; an untaken `if` arm containing `x+1` at MAX proved / MAX (lazy).

`proofs/examples/pure_scope.prm` loads in declaration order `identity, choose, loop, binding, main`
= the positions 0..4 of `exampleProgram`; the evaluator gives `main(true)="yes"`, `main(false)="no"`,
`identity(42)=42`, `loop(0)` → `E_RECURSION` (default) / `E_BUDGET` (budget 20), matching the three
kernel-reduced facts (`example_yes`, `example_no`, `example_recursion_exhausts`).

## 2. VAL-D-AUTHORITY
Kernel: §1.1 (five theorems, `propext`/none). Mutants: §1.2 (three rejected; the precise
no-declaration mutant shows the statement really requires `effect ∈ declared`). Implementation
mapping (`probes/authority_mapping.py`, `logs/authority-mapping.log`): independent transcription of
`Granted`/`Admitted`/`DelegationAccepted` vs `capabilities.py:Capabilities.admit/delegate`, two
effects × resource subsets of {a,b,*} × three declaration sets × three resources, plus every
parent/child grant pair and, for each accepted delegation, every child admission against the parent
→ **5248 cases, 0 mismatches**; `E_EFFECT` when undeclared, `E_PERMISSION` when ungranted,
`E_DELEGATION` when widening. Boundary observations unchanged from the earlier lane:
`admit(..., declared=None)` skips the declaration premise (callers pass `declared`); host Python
can mutate a frozen `Capabilities` via `object.__setattr__` (host is trusted); unknown effect →
`E_GRANT_UNKNOWN`, empty/invalid scopes → `E_SCOPE`. I did not audit that every effectful runtime
path calls the monitor; the design says hostile runtime tests are the evidence for that.

## 3. VAL-D-CONTRACTS — real CLI, real Lean, independent program
Probe `probes/contract_cli_lean.py` → `logs/contract-cli-lean.log`, `contract-cli-lean.json`
(every command, exit, stdout/stderr, seconds, expectation, verdict): **110 scenarios, 80 CLI
invocations**. Program `/private/tmp/proofs_revalidation_r1/cli/root/shop.prm` (imports
`helper.prm`; `clamp_discount`, `tricky`, `shadow`, `arms`, `lazy`, `eager`, `same`, `echo`,
`neg`, `dec`, `unused`, `k`/`drop_second`, `flag`, recursive `count`, effectful task `leak`), run
as `python3.11 -m primordial contract … --json` from an unrelated cwd with `PYTHONPATH=language`.
5 recorded "mismatches": one is my wrong expectation (`pct = 2^63−1` is `Err` by the program's own
range check, so `contract_checked`, not `E_OVERFLOW`), four are the `lazy` case that exposed D3.

### 3.1 Proof-backed success (contract's "one successful proof-backed example")
- `prove clamp_proof` (4 price × 5 pct = 20 points) → `proved`, `cases: 20`, 20 `obligation_n`
  axiom lines (`[propext]`), `lean_sha256` = the binary's sha above, `scope: exact finite input
  product only`; 3.0 s. `approve clamp-proof` → `approved`; the approval payload carries
  `proof.{proof_sha256, lean_sha256, cases}` and `verifier_hash 5ba2bf1a…`; file holds only
  `payload` + `signature`, no key bytes.
- `check` 50/50 → `Ok 2500`, `proof_applies_to_input: true`; 1000/101 → `Err`, `true`; **7/10 →
  `Ok 630`, `proof_applies_to_input: false`**; 50/10 (price in domain, pct not) → `false`;
  price −1 → `E_REFINEMENT`; without `--lean` → `E_PROOF_TOOL`.
- Roadmap application (`apps/inventory.prm`, `proofs/examples/inventory-reserve.json`): `prove`
  → 35 cases, **`proof_sha256 42964955d464…e55e` = the receipt's recorded hash = the committed
  `reports/proofs_r2/inventory-obligation.lean` = my `--output` file** (saved as
  `inventory-obligation-lean-checked.lean`); `--output` to an existing path → `E_HOST_IO`, file
  untouched. `approve inventory-v1` → `approved`; `check` 5/2 → `Ok 3` covered; 4/2 → `Ok 2`
  **not covered**; MAX/MAX → `Ok 0` covered; 0/MIN → `Err "quantity must be positive"`; −1/2 →
  `E_REFINEMENT`.
- 128-point product → `proved` in 2.1 s; 129 → `E_CONTRACT_LIMIT` before Lean.

### 3.2 Kernel rejection of wrong spec, wrong code, wrong refinement
- Wrong spec (`expected … ok: price`) → `prove` **`E_CONTRACT_PROOF`**, message carries Lean's
  "`decide` proved that the proposition … is false" for a named obligation; `approve` with it →
  refused, **no approval file**.
- Wrong code: `helper.prm` changed to `99 - pct` with the correct spec → `E_CONTRACT_PROOF`.
- Output refinement `ok.min 1` with `Ok 0` at pct 100 in the domain → `E_CONTRACT_PROOF`.
- `tricky` (`0` at x=7, else `x`) with spec `expected = x`: domain `[0,1,2,3]` → **`approved`
  (proved)**, `check x=7` → `E_CONTRACT_POST` at runtime — finite points do not establish an
  all-input theorem, exactly as the design says; domain `[0,7]` → `E_CONTRACT_PROOF`.
- `neg(MIN)`, `dec(MIN)` in domain → `E_CONTRACT_PROOF`; `neg` with domain `[−MAX, 5]` proved and
  `check neg(MIN)` → `E_OVERFLOW`. Spec-side arithmetic overflow in `expected` at runtime →
  `E_CONTRACT_PREDICATE`.

### 3.3 Edits invalidate approval; changed spec cannot self-approve
Dependency edit → `check` **`E_CONTRACT_APPROVAL: … program_hash` in 0.1 s, before Lean runs**;
restored → valid. Inventory spec with one domain value changed, checked under `inventory-v1` →
`E_CONTRACT_APPROVAL` (`spec_hash`); `approve` of the edited spec under the **same** name →
`E_HOST_IO` (O_EXCL), original bytes unchanged. Verifier identity (`logs/verifier-identity-drift.log`,
`probes/verifier_scope.py`): `verifier_identity()` now = `5ba2bf1a…` ≠ receipt `facdf8a8…`;
recomputed from `HEAD` blobs = `facdf8a8…` exactly, because `general/checker.py` and
`general/evaluator.py` carry uncommitted edits (another lane's). An approval signed with the
receipt-era hash → `E_CONTRACT_APPROVAL: … verifier_hash`. So every approval made before those edits
is invalid in this tree — the designed behaviour ("verifier edits invalidate approvals"), observed
for real. Package-copy probe: a one-comment edit to any of `contracts.py`, `general/model.py`,
`general/parser.py`, `general/checker.py`, `general/evaluator.py`, `proof_resources/ContractModel.lean`
→ `E_CONTRACT_APPROVAL`; edits to `general/__init__.py`, `frontend.py`, `general_runtime.py`,
`contract_cli.py`, `__main__.py`, `capabilities.py` → still `contract_checked`; byte-identical copy →
valid (content-based).

### 3.4 Forged / tampered approvals and Lean identity
`proof.cases` edited with signature kept → `E_CONTRACT_APPROVAL`; key-holder signs a wrong
`proof_sha256` → `Approved proof identity mismatch`; key-holder approves a proof-bearing spec with
`proof: null` → `Missing approved proof metadata`; approval copied to a second authority →
signature mismatch; approval signed for another `verifier_hash` → rejected. **Lean binary
substitution:** a `#!/bin/sh exec <real lean>` wrapper (identical output, different bytes) →
`E_CONTRACT_APPROVAL: Approved proof identity mismatch` (`lean_sha256`); a symlink to the real
binary (resolves to the same bytes) → accepted; a key-holder who approves *with* the wrapper can
check with it (the host chooses its Lean — TCB, as documented). Truncated proof approval →
`E_CONTRACT_SCHEMA`. Hard link to a valid approval (same inode, not a symlink) → accepted —
indistinguishable from the file itself and inside the authority directory; a hard link to the
key keeps mode 0600 and the same bytes (host-level, not language-level exposure).

### 3.5 Concurrency and interruption with Lean running
8 parallel proof-backed `approve` on one name → **exactly one `approved`, seven `E_HOST_IO`**;
the winner verifies. SIGINT 1.2 s into `approve` (Lean running) → exit −2, **no approval file**,
no leftover temp dir; SIGKILL → exit −9, no approval file, one orphan `primordial-proof-*` temp
dir in `$TMPDIR` (kernel-level kill skips Python cleanup; harmless). Both names could be approved
afterwards (nothing half-written).

### 3.6 Schema/translator refusals, now with the real Lean path
Recursive `count` → `E_CONTRACT_RECURSION`; effectful task `leak` → `E_CONTRACT_UNSUPPORTED`
(with or without proof); lone surrogate in spec text → `E_CONTRACT_SCHEMA` before Lean; Lean-source
injection through an `err` string is encoded char-by-char (`Char.ofNat`), obligation count
unchanged (`verifier-scope.json`). Text equality and `max_length 2` with `"🜂é"` (2 scalars, 6
bytes) proved and checked identically on both sides.

### 3.7 HMAC secret unreachable through language values
Contract entries must be nongeneric pure `fn` (`leak` refused), so no contract evaluation performs an
effect; the authority must be outside and not an ancestor of `--root`. The secret's hex appears in
**none of the 80 CLI outputs and none of the approval/proof files** written (string search). The
host that runs `approve`/`check` reads the key by design; a `file.read` grant pointing into the
authority directory would be the host's own choice (trusted base). Not tested: an unrestricted
process running as the key's OS user (explicitly outside the design's claims).

## 4. What the proofs do NOT cover (prominent)
1. **Core:** unary, scalar, first-order functions only; no arithmetic (so no overflow theorem; the
   model admits every `Int` literal); no records/unions/lists/generics/match/modules/intrinsics/
   effects; depth fuel ≠ runtime budget/recursion limit (2/3/4 vs 3/11/15 observed); parser,
   checker, translator, IR, native code and storage are unproved. The theorems constrain only
   **well-typed** programs: the model's behaviour on ill-typed terms is unconstrained (the
   `.stuck → .value .unit` mutant still proves everything). `Typed` is hand-written, not derived
   from `checker.py`; `CoreExamples` is a by-position hand correspondence with `pure_scope.prm`.
2. **Authority:** strings for effects and resources; not a proof that every runtime path calls the
   monitor; nothing about path resolution, URL origins, journals, quotas, cancellation or scheduling.
3. **Contracts:** a finite proof is exactly the declared product (≤128 points) of the generated
   translation — not all-input correctness, not specification correctness (a wrong spec is
   approvable and provable off its defect, §3.2), not translator correctness. `ContractModel.lean`
   has no theorems of its own (§1.2); its identity is bound by hash only. Trusted: Lean binary
   chosen by the host, OS user holding the key, Python toolchain, translator. Verifier identity
   binds six files only (§3.3).
4. **Not re-established by this lane:** `E_PROOF_TIMEOUT` (never reached; 128 points take ~2 s);
   the 3.15 venv; the full suite; any native/live target.

## 5. Defects and observations
| # | Finding | Severity | Product change needed? |
|---|---|---|---|
| **D3 (new)** | Finite-proof translation refuses **true** obligations whenever a generated binder is unused: constant `expected` term (`expected: 2` for `fn fine(x)=x+1`), constant function body (`return 5;`), entry or callee with an unused parameter (`fn ignore(a,b)=a`), unused `let`. Lean's `unusedVariables` linter warns on the generated `def expected (x0 : V) …`/`def f2 (v1 v2 : V) := v1`/`fun v4 => v1`, `-DwarningAsError=true` promotes it, and `prove`/`approve` return `E_CONTRACT_PROOF: Lean rejected the finite obligation … Variable name `x0` is not explicitly referenced`. The same generated source **proves every obligation when Lean runs without warnings-as-errors** (`translator-unused-variable.json`: 6 refused cases, `lenient_all_obligations_proved: true` for all; 2 controls proved both ways). Fail-closed, so not a soundness problem, but `design/verification.md` lists lexical bindings and named calls as supported without this exclusion, the diagnostic misattributes a lint to the kernel, and `tests/test_contracts.py` has no unused-binder case (its functions use every parameter). Fix sketch: emit `_`-prefixed or `_` binders / `set_option linter.unusedVariables false` in the generated header, keep warnings-as-errors for `sorry`, add a test and a design note. | medium (completeness; blocks real specs such as "this function is constant on this domain") | **yes** |
| D1 (earlier) | 14 contract/proof codes unregistered. **Closed in the working tree**: registry has 138 codes, all 15 codes raised by `contracts.py`/`contract_cli.py` present; `tests.test_editor` 13/13 OK incl. `test_every_code_the_python_package_raises_is_registered`. **Still missing at `HEAD`** (14 `MISSING-AT-HEAD`); the fix is an uncommitted diff (+21/+20 lines) owned by `fgates_repair_1`. Closure is complete only once committed. | low | no further change; integrator commits |
| D2 (earlier) | Pinned Lean absent. **Closed**: present at the documented path, executed here (§0–§3). Still lives under `/private/tmp`; the earlier lane's durability warning stands. | — | no (environment) |
| O1 | Verifier identity drifted from the receipt (`facdf8a8…` → `5ba2bf1a…`) because `general/checker.py`/`evaluator.py` are edited in the working tree; `reports/proofs_r2/cli-workflow.json` approvals are therefore invalid against this tree. Designed behaviour; worth a line in the integrator's record so nobody treats the receipt's approval bytes as reusable. | info | no |
| O2 | A `str.replace`-style mutant that weakens definition *and* statement together compiles — my first Authority mutant did this; the precise one is rejected. Recorded so the mutant log is read correctly. | info (method) | no |
| O3 | SIGKILL during `approve` leaves one `primordial-proof-*` temp dir in `$TMPDIR`; SIGINT cleans up. | info | no |
| O4 | Hard-linked approval inside the authority dir is accepted (symlink is refused). Requires write access to the authority dir, i.e. the key holder. | info | no |

## 6. Status of the earlier report's open items
- D1 unregistered codes → closed in working tree (uncommitted), verified independently (§5).
- D2 Lean absent → closed; all kernel-dependent evidence that the earlier lane listed as "not done"
  (check.py execution, axiom output, false-statement rejection, proof-backed approve/check,
  kernel rejection of wrong code/spec, inventory obligation under Lean) is now done and recorded.
- Earlier "Limits" items now covered: second Lean binary path (`lean_sha256` mismatch via wrapper,
  §3.4), hard-linked approvals and key (§3.4), proof-bearing paths with Lean present (§3.1–3.2).
  Still not covered: audit of every effectful runtime path for monitor use; Python 3.15 venv;
  `E_PROOF_TIMEOUT`.

## 7. Limits of this validation
- Only `tests.test_contracts` and `tests.test_editor` were run (lane files); the full suite is the
  integrator's.
- Python 3.11.17 only. CLI used `python -m primordial` from the checkout, not an installed wheel;
  evaluator probes used `load`/`evaluate`, not `primordial run`.
- No import error occurred in any of the 80 CLI runs, so the one-minute retry was never exercised.
- I did not re-provision or hash-verify the Lean *archive* against `ops/lean-toolchain-receipt.json`
  (only the binary's sha and version/commit were recorded); the toolchain was already installed.
- The `unusedVariables` interaction (D3) was found through my own fixtures; I did not survey
  `apps/` for functions that would hit it.

## 8. Files in this directory
`report.md`; `probes/` — `lean_mutants.py`, `lean_mutants_linter_off.py`, `auth_mutant_precise.py`,
`evaluator_vs_model.py`, `authority_mapping.py`, `verifier_scope.py`, `contract_cli_lean.py`,
`translator_unused_variable.py`, `strictness_unconfounded.py`; `logs/` — `lean-binary.log`,
`check-py.json`, `check-py.stderr`, `test-contracts-py311.log`, `test-editor-py311.log`,
`diagnostic-registry.log`, `lean-mutants.log`, `lean-mutants-linter-off.log`, `auth-mutant-precise.log`,
`evaluator-vs-model.log`, `pure-scope-vs-examples.log`, `authority-mapping.log`, `verifier-scope.log`,
`verifier-identity-drift.log`, `contract-cli-lean.log`, `linter-confound-scan.log`,
`translator-unused-variable.log`, `strictness-unconfounded.log`; JSON results `lean-mutants.json`,
`lean-mutants-linter-off.json`, `auth-mutant-precise.json`, `evaluator-vs-model.json`,
`authority-mapping.json`, `verifier-scope.json`, `contract-cli-lean.json`,
`translator-unused-variable.json`, `strictness-unconfounded.json`; Lean sources
`inventory-obligation-regenerated.lean` (generated without Lean) and
`inventory-obligation-lean-checked.lean` (the `--output` of the kernel-checked run; identical hash).
Scratch left in place: `/private/tmp/proofs_revalidation_r1/`.

## Shared record snippets

**For VALIDATION.md:** "proofs_revalidation_r1 (independent, 2026-10-27): VAL-D-PURE PASS,
VAL-D-AUTHORITY PASS, VAL-D-CONTRACTS PASS with defect D3. Pinned Lean 4.35.0 (binary sha
`d1d9c26a…8fcf`) executed by the validator: `proofs/check.py` checked, 14 theorems, axioms
`propext`/none; 10 scratch mutants rejected (three only after silencing the unusedVariables linter,
so the verdict is the kernel's), `sorry`/custom axiom/extra theorem refused by the runner;
`test_contracts` 18/18. Real CLI with real Lean on an independent program (110 scenarios):
proof-backed approve/check, out-of-domain labelling, inventory 35-point obligation hash equal to
the receipt, wrong spec/code/refinement rejected by `decide`, program/spec/verifier edits and the
receipt-era verifier hash invalidate approvals before Lean, Lean-binary wrapper caught by
`lean_sha256`, 8-way race → one approval, SIGINT/SIGKILL leave no approval. D1 closed in the
working tree (uncommitted); D2 closed. New D3: the translator refuses true obligations with unused
binders (constant expected, unused parameter, unused let) because the lint is an error."

**For REMEMBRANCE.md:** "Warnings-as-errors is a good guard against `sorry`, but it also made the
unused-variable lint a soundness-looking refusal of true theorems on generated code — and it hid
the real verdict of three of my mutants until I switched the lint off. Decide what each warning
means before promoting all of them. A mutant that rewrites every occurrence of a phrase can weaken
the statement along with the definition; check what the replacement actually touched."

**For BUGS_AND_ITERATIONS.md:** "proofs D3: `contracts.py:Translator`/`proof_source` emit named
binders for unused parameters, unused `let` bindings and unused `expected` inputs; Lean's
`unusedVariables` lint under `-DwarningAsError=true` turns these into `E_CONTRACT_PROOF`. Use `_`
binders or disable that lint in the generated header, keep `sorry` fatal, add tests. D1 closed in
tree, commit pending; D2 closed (Lean back under /private/tmp — still not durable)."

**For plan.md / ops/STATUS.md (one line):** "proofs lane — revalidated with the real kernel: all three
targets pass; one completeness defect (unused binders refused) to fix; D1 fix awaits commit."
