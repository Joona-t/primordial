# proofs_scrutiny_r1 — independent validation of VAL-D-PURE, VAL-D-AUTHORITY, VAL-D-CONTRACTS

Validator lane: `proofs_scrutiny_r1` (read-only on the product; this directory is the only
place I wrote under the repository, plus scratch under `/private/tmp/proofs_scrutiny_r1/`).
Date: 2026-10-27 (UTC 00:27–00:50). Branch `claude/primordial-language-continue`, checkout
`~/Documents/primordial`. Receipt read as a claim: `language/reports/proofs_r2.md` and its
`reports/proofs_r2/*` evidence. An earlier attempt at this lane was interrupted; its partial
logs were **not** reused as evidence. Every observation below comes from commands run now
(the earlier probe scripts were re-read, patched and re-executed; the re-executed logs replaced
the old ones, and the three stale logs of the earlier attempt were deleted).

## Verdict table

| Target | Verdict | One-line reason |
|---|---|---|
| VAL-D-PURE | **INCOMPLETE (not passed)** | The pinned Lean 4.35.0 is absent from this machine; no kernel check, axiom audit or false-statement rejection could be executed. Static inspection and evaluator mapping checks were done and found no undocumented gap. |
| VAL-D-AUTHORITY | **INCOMPLETE (not passed)** | Same missing kernel. Implementation↔model mapping checked exhaustively in Python (5248 cases, 0 mismatches); the formal theorems themselves were not re-checked. |
| VAL-D-CONTRACTS | **INCOMPLETE (not passed)** | Approval/tamper/forgery/boundary workflow exercised through the real CLI on an independent program (102 scenarios, all fail closed as designed, one 8-way concurrency race, one interrupted-write case). The contract's required "one successful proof-backed example" and the kernel rejection of wrong code/spec could not be executed; proof-bearing paths correctly refuse without Lean. |

A missing prerequisite is not a pass. None of the three targets is passed by this validation.

## 0. Prerequisite: the pinned Lean toolchain is gone

`logs/lean-prerequisite.log`. The repository's second-machine receipt
(`ops/lean-toolchain-receipt-second-machine.json`) places Lean at
`/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean` and warns
"Temporary location; the toolchain can disappear with /private/tmp". It has disappeared:

```
ls: /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean: No such file or directory
lean not found / elan not found / lake not found; ~/.elan absent; mdfind and find for
lean-4.35.0* or *.tar.zst under ~, /private/tmp, /opt, /usr/local: nothing
```

`PRIMORDIAL_LEAN` is unset. My own earlier scratch directory under `/private/tmp` was gone as
well, consistent with a reboot between the interrupted attempt and now. I did not download the
570 MB release archive: fetching and executing a toolchain is outside what the relayed user
request ("resume") authorises for an automated validator, and the task text itself is not user
authority. Re-provisioning from `ops/lean-toolchain-receipt.json` (archive SHA-256
`c0c6f34f…77c2`) is the owner's call. Until then every kernel claim in `reports/proofs_r2.md` and
in VALIDATION.md's second-machine entry is **unreproduced on this host today**.

Consequence for the lane's test file (`logs/test-contracts-py311.log`, Python 3.11.17,
`python -m unittest tests.test_contracts -v`): **18 run, 8 passed, 2 failures, 8 errors; exit 1**.
All ten non-passing methods fail on the toolchain path
(`Pinned real Lean toolchain is required; no proof skip` / `FileNotFoundError:
'/private/tmp/primordial-proof-tools'`). That is the designed refusal, reported here as a
failure, not a skip and not a pass.

## 1. VAL-D-PURE — what was and was not established

### 1.1 Not done (requires the kernel)
- Executing `language/proofs/check.py --lean <pinned>`; theorem presence and transitive axiom
  output from the real kernel.
- Mutating a scratch copy of `Core.lean` with a false statement and showing rejection. (My
  interrupted attempt had prepared five mutants; their logs are not evidence and were deleted.)
- Compiling `ContractModel.lean` and `CoreExamples.lean`.

### 1.2 Done without the kernel (static, `logs/static-theorem-inspection.log`)
- `proofs/Core.lean` (sha256 `52805b20cac92eb9…`) declares exactly the five theorems
  `check.py` expects (`substitution_environment`, `parameter_substitution`,
  `typed_evaluation_safety`, `no_stuck`, `result_preservation`) each followed by `#print axioms`;
  one helper theorem `empty_environment` is unlisted (no `#print axioms`), which is consistent
  with `check.py`'s exact match on printed names.
- `Authority.lean` (5 theorems), `CoreExamples.lean` (4 theorems), `ContractModel.lean` (0):
  the `#print axioms` lines match `check.py`'s `EXPECTED` table name for name.
- No occurrence of `sorry`, `axiom`, `native_decide`, `admit`, `unsafe`, `implemented_by`
  or `extern` in any of the four files (the only grep hit is the word "oracle" in a doc comment).
- `check.py` resolves `--lean` strictly, requires `version 4.35.0`, runs with
  `-DwarningAsError=true`, strips `LEAN_PATH`/`LEAN_SRC_PATH`, accepts only
  `propext`/`Quot.sound`/`Classical.choice`, and fails unless the printed theorem set equals the
  expected set. Text review only; it was not executed to completion here.

### 1.3 Mapping claims vs the actual Python evaluator (`probes/evaluator_vs_model.py`, `logs/evaluator-vs-model.log`, `evaluator-vs-model.json`)
43 point checks through `primordial.general.load/evaluate` on fresh programs under
`/private/tmp/proofs_scrutiny_r1/eval/`. The question: does `Core.lean`/`ContractModel.lean`
model checked I64, fuel and lexical scoping the way the evaluator behaves?

| Model rule | Evaluator observation | Agreement |
|---|---|---|
| `letE`: rhs in current env, body in `v :: env` | `let x = x; return x;` with x=7 → 7; nested shadowing → 7 | yes |
| `call`: body evaluated in `[v]` (fresh env) | callee referencing a caller local → `E_UNBOUND` at load | yes (stronger: rejected statically) |
| functions indexed separately from variables | `let identity = x; return identity(x);` → 5 (call resolves to the function, name to the binding) | yes |
| `branch` requires Bool condition | `if x {…}` with I64 → `E_TYPE` | yes |
| arms are expressions; no block scoping modelled | binding inside an if-arm not visible after it → `E_UNBOUND` | excluded construct, consistent |
| `checked` I64 arithmetic → `.fault` | `MAX+1`, `-MIN`, `2^32·2^32` → `E_OVERFLOW`; `MIN-0` → MIN | yes |
| `bind` is strict (unused faulting let/arg still faults) | unused `let dead = x+1` at MAX → `E_OVERFLOW`; faulting unused argument → `E_OVERFLOW` | yes |
| `both`/`either` are lazy | `false && (MAX+1==0)` → false; `true \|\| …` → true; `true && (MAX+1==0)` → `E_OVERFLOW` | yes |
| Text length = Unicode scalar count | `text_len("🜂é")` → 2 (Lean `String.length` is also 2) | yes |
| equality over scalars only | `Ok(x) == Ok(1)` → `E_TYPE`; Text/Bool equality fine | translator receives checked AST only; consistent |
| Text order comparison | evaluator accepts `"a" < "b"` → true; translator rejects (`E_CONTRACT_UNSUPPORTED`, §3.6) | fail-closed, not a divergence in proven programs |
| `/`, `%` not modelled | evaluator truncates toward zero (-7/2 → -3, -7%2 → -1); translator rejects | excluded construct |

**Fuel (documented divergence, now quantified).** `Core.lean` fuel is derivation depth; the
evaluator has a global expression/call budget plus a recursion-depth limit:

| Program | Lean minimum fuel (from `eval`'s definition) | Evaluator minimum `budget` observed |
|---|---|---|
| `main(x) = x` | 2 | 3 |
| `id(id(x))` | 3 | 11 |
| `id(id(id(x)))` | 4 | 15 |
| unbounded recursion | `.exhausted` (one outcome) | `E_RECURSION` by default (`depth_limit`), `E_BUDGET` with `budget=20` — two distinct stops |

`design/verification.md` states exactly this ("Model fuel is derivation-depth fuel; production
uses a global expression/call counter and recursion limit … Safety does not establish exact
step-budget parity"). **Literal range** is the second documented divergence: the frontend
rejects `9223372036854775808` (`E_OVERFLOW: Integer literal outside I64`) while the Core model
admits every `Int`, and the design says so. Result: **no undocumented divergence found after the
43 specific checks above**; two documented divergences confirmed with concrete numbers.

### 1.4 What the pure-core theorems do NOT cover (from reading the model, independent of the kernel)
Unary functions only; no arithmetic at all in `Core.lean` (so no overflow theorem); no records,
unions, lists, generics, matching, modules, intrinsics, effects, parser, type checker (the Lean
`Typed` judgement is independent and hand-written, not derived from `checker.py`), the
translator, IR, native code, storage, or the real fuel counter. `CoreExamples.lean` proves four
facts about one five-function table that the receipt maps by position to
`proofs/examples/pure_scope.prm`; that mapping is a hand correspondence, not a translation.

## 2. VAL-D-AUTHORITY

### 2.1 Not done
Kernel execution of `Authority.lean`; axiom output for its five theorems.

### 2.2 Done (`probes/authority_mapping.py`, `logs/authority-mapping.log`, `authority-mapping.json`)
An independent transcription of `Granted`/`Admitted`/`DelegationAccepted` from `Authority.lean`
was compared exhaustively against `capabilities.py:Capabilities.admit/delegate` over two
effects × resource subsets of {a, b, *} × three declaration sets × three requested resources,
plus every parent/child grant pair for `delegate`, and for each accepted delegation every child
admission was checked against the parent's grants (non-widening). **5248 cases, 0 mismatches.**
Observed Python codes match the model's two premises: `E_EFFECT` when `effect ∉ declared`,
`E_PERMISSION` when not granted, `E_DELEGATION` when the child would widen.

Boundary observations:
- `admit(effect, resource, declared=None)` skips the declaration premise entirely (observed:
  admitted with no declaration). The model's `Admitted` always requires `effect ∈ declared`.
  Runtime call sites pass `declared` (`general_runtime.py:166–189`, `interop.py:122`), so this
  is an API convenience; the theorem's premise is only as strong as each caller's `declared`.
  Not proved by the model; the design says hostile runtime tests remain separate evidence.
- Host-side Python can still mutate a frozen `Capabilities` via `object.__setattr__` (observed).
  The host is trusted by design; source programs cannot reach this.
- `Capabilities({'bogus.effect': …})` → `E_GRANT_UNKNOWN`; empty resource name → `E_SCOPE`;
  non-collection scopes → `E_SCOPE`. Real validation is stricter than the string-abstract model.

The enforcement points named in `design/verification.md` exist at the stated places
(`general_runtime.py:_admit/__call__/_derive/_spawn/_child`, `interop.py` endpoint admission,
`capabilities.py:admit/delegate`). I did not audit that *every* effectful runtime path routes
through them; the receipt does not claim that either.

### 2.3 What the authority theorems do NOT cover
Effects and resources are strings; path resolution, URL-origin matching, journal integrity,
cancellation, quotas, the scheduler, and whether each runtime entry point actually calls the
monitor are outside the model. `descendant_execution_requires_root_grant` is about the modelled
`monitor`, not about `DurableHost`.

## 3. VAL-D-CONTRACTS — real CLI on an independent program

Probe: `probes/contract_cli.py` → `logs/contract-cli.log`, `contract-cli.json` (every command,
exit code, stdout/stderr, my expectation, match). Program under
`/private/tmp/proofs_scrutiny_r1/cli/root/`: `shop.prm` (imports `helper.prm`; functions
`clamp_discount`, `tricky`, `greet`, `half`, `count`, `before`; one effectful task `leak`) and a
non-imported sibling `unrelated.prm`. Specs under `…/cli/specs/`. CLI invoked as
`python3.11 -m primordial contract … --json` from an unrelated cwd with `PYTHONPATH=language`.
102 scenarios; 12 "mismatches" in the JSON are my pre-guessed code being off
(`E_INPUT_TYPE` not `E_INPUT`, `E_HOST_IO` not `E_CONTRACT_AUTHORITY` for a duplicate
name, `E_CONTRACT_LIMIT` for a 33-byte key, `E_CONTRACT_SCOPE` for a non-`.prm` program path,
and three cases where my expected value was wrong: `pct=2^63-1` is `Err` by the program's own
range check, the wrong spec disagrees at `pct=0` too since `price·100 ≠ price`, and `//` is not
the comment syntax). In every one of the 102 the CLI either succeeded on correct input or
refused with a structured diagnostic. None is a bypass.

### 3.1 Authority
- `init-authority` → `authority_created`; directory 0700, `signing.key` 0600, 32 bytes.
- Second `init-authority` on the same path → `E_HOST_IO` (File exists); key bytes unchanged.
- An authority created inside the implementation root, or equal to an ancestor of the root →
  `approve` refuses with `E_CONTRACT_AUTHORITY` (creation itself is not refused; use is).
- Directory 0750 → `E_CONTRACT_AUTHORITY`; key 0640 → `E_CONTRACT_AUTHORITY`; key replaced by a
  symlink → `E_CONTRACT_AUTHORITY`; key of 33 bytes → `E_CONTRACT_LIMIT`; restored → valid.

### 3.2 Approve / check on my program (runtime-only spec)
`clamp_discount(price, pct)` approved as `clamp-v1`. Checks: `500/10` → `Ok 45000`,
`proof_applies_to_input: false`, `proof_scope: null`; `500/101` → `Err "percent out of range"`
(output refinement `ok.min 0` correctly not applied to `Err`); `0/100` → `Ok 0`;
`price -1` → `E_REFINEMENT`. Malformed inputs: `"5"`, `true`, `5.0`, `2^63`, `NaN` →
`E_INPUT_TYPE`; missing/extra key, list instead of object → `E_CONTRACT_SCHEMA`; non-JSON and
200 000-deep nesting → `E_INPUT`. The approval file contains only `payload` and `signature`
(64 lowercase hex); the key's hex never appears in it or in any of the 102 outputs.

### 3.3 Wrong specification
- A spec whose postcondition is wrong **can be approved** (no proof) — `clamp-wrong`,
  `approved`. Runtime then catches it: `check` → `E_CONTRACT_POST`. Specification correctness is
  not established by approval; the design says so.
- `tricky(x)` = `0` when `x == 7` else `x`, spec `expected = x`: `x=3` → `contract_checked`;
  `x=7` → `E_CONTRACT_POST`. With the proof variant (domain `[0,1,2,3]`) the kernel would
  accept all four points and the x=7 defect would remain — "finite points do not establish an
  all-input theorem". The kernel run itself could not be performed here (§0).

### 3.4 Edits invalidate approval
Dependency `helper.prm` semantic edit → `E_CONTRACT_APPROVAL: Approval does not match current
program_hash`; comment-only edit (`# …`, the real comment syntax; rerun by hand, recorded in
this report) → `E_CONTRACT_APPROVAL`; program text edit (one extra space inside a string
literal) → `E_CONTRACT_APPROVAL`; spec with one trailing newline → `E_CONTRACT_APPROVAL`
(`spec_hash`); editing the non-imported sibling `unrelated.prm` → still `contract_checked`
(closure-only binding, as designed); all restored → `contract_checked` again.

### 3.5 Forged / tampered approvals
Random signature; uppercase hex of the genuine signature; payload `program_hash` edited with the
signature kept; genuine payload signed with an attacker-generated key; genuine approval copied
into a second authority with a different key → all `E_CONTRACT_APPROVAL`. Envelope with an
extra field → `E_CONTRACT_SCHEMA`. Truncated approval (simulated interrupted write) →
`E_CONTRACT_SCHEMA`. Approval that is a symlink to a valid approval → `E_CONTRACT_AUTHORITY`.
Approval name `../clamp-v1` or 65 characters → `E_CONTRACT_AUTHORITY`; missing approval →
`E_HOST_IO`. Key-holder misuse: a no-proof spec signed with proof metadata →
`E_CONTRACT_APPROVAL: Unexpected approved proof`.

### 3.6 Proof-bearing paths without Lean (must fail closed)
`approve` with a proof-bearing spec and no `--lean` → `E_PROOF_TOOL`, **no approval file
created**; `prove` without `--lean` → `E_PROOF_TOOL`; `--lean /usr/bin/true` → `E_PROOF_TOOL`
(version check); `--lean` nonexistent or the absent pinned path → `E_HOST_IO`; `check` of a
proof-bearing spec against a no-proof approval → `E_CONTRACT_APPROVAL: Missing approved proof
metadata`. Translator and schema refusals that happen before Lean is invoked were all reached
with `--lean /usr/bin/true`: recursive `count` → `E_CONTRACT_RECURSION`; builtin `text_concat`
→ `E_CONTRACT_UNSUPPORTED`; integer division → `E_CONTRACT_UNSUPPORTED`; Text `<` →
`E_CONTRACT_UNSUPPORTED`; effectful task entry → `E_CONTRACT_UNSUPPORTED`; 129 product points
→ `E_CONTRACT_LIMIT`; duplicate domain value / value outside I64 / empty domain →
`E_CONTRACT_SCHEMA`; domain violating the input refinement → `E_REFINEMENT`; unknown proof kind
→ `E_CONTRACT_UNSUPPORTED`.

### 3.7 Malformed specs
Duplicate JSON key, `NaN`, unknown op, `eval`-like key, unknown input reference, Text bound on
an I64 input, empty refinement interval → `E_CONTRACT_SCHEMA`; > 262 144 bytes and expression
depth 40 → `E_CONTRACT_LIMIT`; unknown entry → `E_CONTRACT_UNSUPPORTED`; program outside
`--root` → `E_CONTRACT_SCOPE`. Text refinement counts code points: `"🜂é"` (2 scalars, 6 bytes)
passes `max_length 2`; `"abc"` → `E_REFINEMENT`; a lone surrogate escape → `E_INPUT_TYPE`.

### 3.8 Concurrency and interruption
Eight parallel `approve` processes on one new name: **exactly one** `approved`, seven
`E_HOST_IO` (O_EXCL). A duplicate sequential `approve` → `E_HOST_IO` with the original bytes
unchanged. A half-written approval fails as `E_CONTRACT_SCHEMA` (§3.5).

### 3.9 HMAC secret is unreachable through language values
- A contract entry must be a nongeneric pure `fn` (`E_CONTRACT_UNSUPPORTED` for the
  `file.read` task `leak`), so no contract evaluation runs an effect.
- The runtime intrinsic set (`runtime_intrinsics()`: artifact/state/mailbox/derive/
  `read_text`/…) has no environment or arbitrary-path read; `read_text` requires a host-named
  file resource under the host root, and the authority must be outside and not an ancestor of
  the implementation root (§3.1), so no host file binding can point into it without the host
  deliberately configuring one.
- No CLI output, approval file or diagnostic contained the key bytes (hex search over all 102
  outputs: zero hits).
- The host that runs `check`/`approve` reads the key by design; an implementation-only agent
  must not be given that path. Nothing here protects against the key's own OS user.

### 3.10 Which implementation files an approval binds (`probes/verifier_scope.py`, `logs/verifier-scope.log`, `verifier-scope.json`)
Package copies in scratch with a one-comment edit to one file each; approval made with a
pristine copy, `check` run with the edited copy:

| Edited file | `check` result |
|---|---|
| `contracts.py`, `general/model.py`, `general/parser.py`, `general/checker.py`, `general/evaluator.py`, `proof_resources/ContractModel.lean` | `E_CONTRACT_APPROVAL` (verifier_hash) |
| `general/__init__.py`, `frontend.py`, `general_runtime.py`, `contract_cli.py`, `__main__.py`, `capabilities.py` | `contract_checked` (approval still valid) |
| byte-identical second copy | `contract_checked` (content-based, not path-based) |

This matches the list in `design/verification.md` ("generator + formal model +
checker/evaluator"). It means "verifier edits invalidate approvals" is precisely those six
files; the loader, CLI wrapper, intrinsic registry and capability code are not bound. Pure
contract entries cannot reach intrinsics or capabilities, so I did not find a way to change a
checked result through the unbound files; recorded as an observation, not a defect.

### 3.11 Generated obligation for the roadmap application (no kernel)
`contracts.prepare` + `proof_source` on the unchanged `apps/inventory.prm` with
`proofs/examples/inventory-reserve.json` regenerates **35 obligations** with `#print axioms` for
each, no `native_decide`, no `sorry`, and function definitions over the AST (`def f12 (v1 : V)
(v2 : V) : V := (select (bind v2 …` — the program body, not a value table). Generation is
deterministic and its SHA-256 `42964955d464…e55e` equals both the receipt's recorded
`proof_sha256` and the committed `reports/proofs_r2/inventory-obligation.lean`. The current
`verifier_identity()` (`facdf8a8…7e9f`) equals the receipt's binding. So the source the receipt
says Lean checked is the source this checkout generates; whether Lean accepts it was **not**
re-established here. Saved as `inventory-obligation-regenerated.lean`.

Lean-source injection through spec text (an `err` string containing newlines, `end
PrimordialContract`, a fake theorem and `#print axioms`): the generated file encodes every
character as `Char.ofNat n`; the raw text does not appear and the obligation count stays 2.

### 3.12 Host-selected binary is trusted (documented TCB, demonstrated with a labelled mock)
`logs/fake-lean-tcb-demo.log`. A shell script named `lean` that prints
`Lean (version 4.35.0, FAKE-validator-mock …)` and fabricates one `depends on axioms: [propext]`
line per obligation makes `prove` return `status: proved` for the deliberately wrong
`tricky` spec. The same mock printing one line too few → `E_CONTRACT_PROOF`; printing `sorryAx`
→ `E_PROOF_AXIOM`. This is a **mock and is not evidence of anything proved**; it confirms the
design statement that "version/hash reporting is not a proof against a malicious host-selected
executable". The host choosing `--lean` is inside the trusted base.

## 4. What the proofs do NOT cover (prominent summary)
1. **Nothing was kernel-checked on this host today.** All theorem claims rest on the Codex
   checkpoint's and the 2026-10-26 second-machine logs, which this lane could not reproduce.
2. Core: unary scalar functions, no arithmetic, no data structures, depth fuel ≠ runtime budget,
   `Int` literals unbounded. Not a parser, checker, translator, IR, native or storage theorem.
3. Authority: string-abstract monitor; not a proof that every runtime path calls it; not about
   paths, origins, journals, quotas or scheduling.
4. Contracts: a finite proof is exactly the declared Cartesian product (≤128 points); approval
   binds identities, not specification correctness; a wrong spec can be approved and only a
   runtime `check` on a disagreeing input reveals it; the Lean binary, the OS user holding the
   key, the Python toolchain and the translator are trusted.

## 5. Defects and observations
| # | Finding | Severity | Product change needed? |
|---|---|---|---|
| D1 | Fourteen diagnostic codes raised by `contracts.py`/`contract_cli.py` are **not registered** in `design/editor/diagnostic-codes.json`: `E_CONTRACT_APPROVAL, E_CONTRACT_AUTHORITY, E_CONTRACT_LIMIT, E_CONTRACT_POST, E_CONTRACT_PREDICATE, E_CONTRACT_PROOF, E_CONTRACT_RECURSION, E_CONTRACT_SCHEMA, E_CONTRACT_SCOPE, E_CONTRACT_UNSUPPORTED, E_PROOF_AXIOM, E_PROOF_TIMEOUT, E_PROOF_TOOL, E_REFINEMENT` (`logs/unregistered-codes.log`; the registry holds 118 codes incl. `E_HOST_IO`, `E_INPUT_TYPE`). The lockfile slice treated the same gap for `E_PACKAGE_*` as something to fix. | low | yes (registry/docs) |
| D2 | Pinned Lean 4.35.0 absent at the documented path; proof evidence not reproducible on this host; `test_contracts` fails 10/18 by design. | high for this lane | no (environment; re-provision per `ops/lean-toolchain-receipt.json`) |
| O1 | Verifier identity binds six files only (§3.10); loader/CLI/runtime/capability edits keep approvals valid. Matches the design text; worth stating explicitly wherever "implementation edits invalidate approval" is paraphrased. | info | no |
| O2 | `Capabilities.admit(..., declared=None)` bypasses the model's declaration premise; callers supply `declared`. Documented as separate hostile-test territory. | info | no |
| O3 | `init-authority` will create an authority inside the implementation root; only its later use is refused. Fail-closed, slightly confusing. | info | no |

## 6. Limits
- No Lean kernel execution of any kind; no false-statement rejection; no axiom output; no
  proof-backed `approve`/`check`; no kernel rejection of wrong code/spec. These are the
  contracts' core evidence and they are **not done**.
- Python 3.11.17 only; the 3.15 venv was not used for this lane's tests.
- I did not audit every effectful runtime path for monitor use, did not test a second genuine
  Lean binary (lean_sha256 mismatch path), and did not test hard-linked approvals or key files.
- Evaluator probes used the library API (`load`/`evaluate`) rather than `primordial run`; CLI
  probes used `python -m primordial` from the checkout, not an installed wheel.
- Another lane was editing `trace*.py`/`__main__.py` concurrently; no import error occurred in
  any CLI run, so the one-minute retry path in the probe was never taken.

## 7. Files in this directory
`report.md` (this), `probes/evaluator_vs_model.py`, `probes/authority_mapping.py`,
`probes/contract_cli.py`, `probes/verifier_scope.py`; `logs/lean-prerequisite.log`,
`logs/static-theorem-inspection.log`, `logs/test-contracts-py311.log`,
`logs/evaluator-vs-model.log`, `logs/authority-mapping.log`, `logs/contract-cli.log`,
`logs/verifier-scope.log`, `logs/fake-lean-tcb-demo.log`, `logs/diagnostic-registry.log`,
`logs/unregistered-codes.log`; `evaluator-vs-model.json`, `authority-mapping.json`,
`contract-cli.json`, `verifier-scope.json`, `inventory-obligation-regenerated.lean`.
Stale files from the interrupted attempt (`logs/check-py.json`, `logs/check-py.stderr`,
`logs/mutants.log`) were deleted before this report was written so that nothing here predates
this run. Scratch: `/private/tmp/proofs_scrutiny_r1/` (left in place).

## Shared record snippets

For VALIDATION.md: "proofs_scrutiny_r1 (independent, 2026-10-27): VAL-D-PURE, VAL-D-AUTHORITY
and VAL-D-CONTRACTS all INCOMPLETE — the pinned Lean 4.35.0 had vanished from `/private/tmp`,
so no kernel check ran; `test_contracts` 8/18 pass, 10 toolchain refusals. Without the kernel:
evaluator↔Core/ContractModel mapping checked at 43 points with no undocumented divergence (depth
fuel vs budget quantified: 2/3/4 vs 3/11/15); Capabilities↔Authority.lean exhaustive over 5248
cases, 0 mismatches; contract CLI exercised in 102 adversarial scenarios on an independent
program (forgery, copy to another authority, truncated/symlinked approvals, 0750/0640/symlink/33-
byte key, dependency and whitespace edits, 8-way approve race → one winner), all fail closed;
proof-bearing paths refuse without Lean and create no approval; regenerated inventory obligation
hash equals the receipt's. Fourteen `E_CONTRACT_*`/`E_PROOF_*`/`E_REFINEMENT` codes are
unregistered in `design/editor/diagnostic-codes.json`."

For REMEMBRANCE.md: "A toolchain in `/private/tmp` is evidence with an expiry date: the proofs
re-executed on 2026-10-26 could not be re-executed on 2026-10-27 because the directory was gone.
Keep the pinned Lean somewhere durable (or record how to re-provision and do it before each
proof lane), and treat every kernel claim as unreproduced until a validator runs it again."

For BUGS_AND_ITERATIONS.md: "Register the contract/proof diagnostic codes; `verifier_identity`
binds exactly six files — say so where approvals are described."
