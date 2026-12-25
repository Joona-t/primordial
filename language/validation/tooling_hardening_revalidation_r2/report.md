# Independent revalidation, round 2: lane `tooling_hardening_revalidation_r2` — VAL-F-TRACE and VAL-D-CONTRACTS after `reports/tooling_hardening_r1_repair_2.md`

Validator: Claude (independent, product read-only), 2026-10-27, branch `claude/primordial-language-continue`,
checkout `~/Documents/primordial`, macOS arm64. Interpreters: `~/.local/bin/python3.11` (3.11.17) and the project
`.venv/bin/python` (3.15.1); every probe below ran under both and the PASS/FAIL lists are line-for-line identical
(`diff` of the two logs differs only in the label path). Pinned Lean 4.35.0 at
`/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean` (sha256
`d1d9c26a539f54fe839d2aa7760bf1ac1dd76a30b26e2c9684bebf2900038fcf`, `Lean (version 4.35.0, commit eb6cafb7…)`),
executed by me for every proof claim. `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`
for every command (nothing in this lane built Rust). No paid API, no network, no live provider, no
`PRIMORDIAL_LIVE_TRIAL`, no full suite, no commit, no git write. Disk free 9 GiB at start, 5 GiB at the end.

Read as claims, not evidence: `reports/tooling_hardening_r1.md`, `reports/tooling_hardening_r1_repair_1.md`,
`reports/tooling_hardening_r1_repair_2.md` and their evidence directories, the earlier reports
`validation/tooling_hardening_scrutiny_r1/report.md`, `validation/tooling_hardening_revalidation_r1/report.md`,
`validation/trace_revalidation_r1/report.md`, `validation/proofs_revalidation_r1/report.md`, `design/contracts.md`
and the three 2026-10-27 notes in `design/trace.md`. Nothing from their logs is cited below; every observation is
from this session. Product files were not edited: SHA-256 of `trace.py`, `trace_cli.py`, `contracts.py`,
`contract_cli.py`, `interop.py`, `providers.py`, `lsp.py`, `general/checker.py`, `general_runtime.py`, `runtime.py`,
`runtime_cli.py`, `__main__.py`, `capabilities.py`, `ContractModel.lean`, the five lane test files,
`design/editor/diagnostic-codes.json`, `design/trace.md` and the three receipts are in
`results/product-hashes-at-start.txt` and `results/product-hashes-at-end.txt` (identical). Only this directory and
`/private/tmp/tooling_hardening_revalidation_r2/` (left in place) were written. My probes (`probes/`) are new
programs for this round: new store tampers, a new receipt, a new contract program with new shapes, and a dedicated
interruption probe.

What the start hashes establish before any probe: `trace.py` is `d3828a0b…3658` (changed since the round-1
validation's `d16b7b5f…4dae`: the repair), `tests/test_trace.py` changed likewise, `contracts.py` is still
`1798ad77…5236d` and `tests/test_contracts.py` still `139aa7ee…8dfc` — byte-identical to what the round-1
scrutiny and the round-1 revalidation exercised, so neither repair round touched the VAL-D-CONTRACTS code path.
`runtime.py` also differs from the round-1 end hash (`46cd516e…` vs `7db116ad…`): that is another lane's
`store_meta` semantics check (owner decision of tonight), not this repair; its one visible effect on this lane is
recorded in §2.6 as an observation.

## Verdict

| Target | Verdict | One-line reason |
|---|---|---|
| VAL-D-CONTRACTS | **PASS** | Code unchanged since the validated version; re-exercised on a new 11-function program (plus an imported helper): 10 true obligations whose generated Lean leaves binders unused (three unused parameters, a chain of three unused lets, a parameter consumed only by an unused let, an unused let holding an imported call, a constant `Err`, an unused Text parameter, an unused let that cannot overflow in its domain, an `if` with identical Bool arms, `x == x` with an unused `y`, an unused let inside one `if` arm) prove, approve and check through the real CLI with the real Lean on both interpreters (axiom `propext` only, no `sorryAx`, `proof_sha256` = sha256 of `--output`). 12 FALSE obligations of the same shapes are `E_CONTRACT_PROOF` with a `decide` verdict, never a linter message, no approval written, no `--output` file. The same unused let, made to overflow at `MAX`, is refused by the model (`decide`) and by the runtime (`E_OVERFLOW`): strict lets agree. The generated Lean differs from the HEAD (`8f8b89b`) generator by exactly `+set_option linter.unusedVariables false` (5 true cases); run through Lean directly the HEAD text fails only on the lint under `-DwarningAsError=true` and proves without it, the false texts fail under both generators with and without the flag naming `decide`; the option flipped or deleted, `sorry`, a custom axiom, an extra obligation line and a `warningAsError false` substitution are refused by `run_lean`; the command line still carries `-DwarningAsError=true`. Inventory obligation `98c6c71c…e331` (= committed `proofs_r2` text plus the option line), six checks at points I computed, `E_REFINEMENT` at `stock=-3`. Approval binding: edited implementation, edited imported module, another program with the same text, three contract edits (one whitespace-only), forged payload, zero signature, an approval from another authority, re-approval under the same name, six path-shaped names, an authority inside the root, a symlinked approval, a missing `--lean`, a wrong-version Lean: all refused. SIGINT during Lean 6/6 leaves no approval and no temp dir (per interpreter), a 3-way race yields one approval, 19 symlink-loop sites clean. 156/157 checks per interpreter; the one FAIL line is a race in my own probe (§1.6). |
| VAL-F-TRACE | **PASS** (B1 closed; one new low, same family, legacy schema only) | On stores I built through the real `run` CLI, the library runtime with my own adapter and a copy of the shipped schema-1 fixture: a BLOB in **every** general-schema column `trace` reads (33 tampers over `g_runs`, `g_events`, `g_intents`, `g_provider_receipts`, `g_reconciliations`, `g_outbox`, `g_children`, valid-JSON and invalid-UTF-8 BLOBs included) and a NULL in every nullable column are `E_JOURNAL "Malformed <row>: <column> is not text"` in both views, exit 1, no traceback; the six B1 sites first. Legacy `runs`/`steps`/`outbox` text columns likewise; an artifact body that is a BLOB is the `not-text` verdict (bytes counted, nothing printed, even with `--show-bodies`) in both schemas. Tampers in another run's rows leave the traced run untouched. A receipt and a tampered foreign intent carrying 22 header spellings (vendor API keys, cookies, bearer and basic authorization, tokens), `passphrase`/`jwt`/`client_assertion`/`otp`, URL query/fragment/userinfo secrets in values and keys, argv/env/cwd/files: none of the 42 markers appears in the default JSON or text view or in `redacted_fields`; `--show-receipts` equals the stored row and reveals no input text; `--show-bodies` reveals the input and no receipt marker. A run reconciled by the real `reconcile --attest` reads `reconciled` with the documented reason and call marker, `runtime-inspect` agrees, a real resume completes without calling the provider. A writer holding a RESERVED lock does not disturb the read; an EXCLUSIVE lock yields `E_HOST_IO "database is locked"` after the busy timeout, no traceback; stores byte-identical. New low **B2** (§2.3): in the legacy schema a BLOB written past the `effects.state` CHECK (`PRAGMA ignore_check_constraints`) and a non-integer `steps.step` (text or BLOB in all views; REAL with `--source`) are still `TypeError` tracebacks. 113/117 checks per interpreter; the 4 non-passes are the B2 sites. |

## Earlier defects: closed or open

| Earlier defect | Source | Re-run now (my inputs, both interpreters) | Status |
|---|---|---|---|
| **B1**: BLOB in `g_events.op`/`input_hash`, `g_outbox.text`, `g_children.id`/`source`/`state` → `TypeError`/`AttributeError` traceback | `tooling_hardening_revalidation_r1` §5 | §2.1 A[0]–A[5] (the six sites, my tampers on my stores) → `E_JOURNAL "Malformed <general receipt|outbox entry|child>: <column> is not text"` in JSON (exit 1, empty stderr) and text (`E_JOURNAL at 0:0: …`), no traceback; plus the receipt's siblings (`g_children.id` NULL, valid-JSON BLOBs in `identity`/`result`/`body`/`evidence`, legacy `runs.*`, `outbox.text`, `artifacts.body` → `not-text`) and 20 further columns of the same matrix | **Closed** (a legacy-only sibling in non-text columns is new low B2) |
| T1: SQL NULL in nullable key columns → traceback | `tooling_hardening_scrutiny_r1` | §2.1 A[26]–A[32]: 7 NULL tampers → `E_JOURNAL … is not text`, both views | **Closed** (re-confirmed) |
| T2: `passphrase`/`jwt`/`assertion`/`otp` visible; URL-shaped key printed verbatim | `tooling_hardening_scrutiny_r1` | §2.4: `passphrase`, `jwt`, `client_assertion`, `otp` → `{"$redacted": key}`; `https://k.invalid/?key=<marker>` and `https://ops:<marker>@h.invalid/p` keys printed stripped; no marker in `redacted_fields` | **Closed** (re-confirmed) |
| L1: `runtime-inspect`/`inspect --store <loop>` traceback on 3.11; capabilities `root` loop traceback on 3.11 | `tooling_hardening_scrutiny_r1` | §3: both store sites `E_HOST_IO` on 3.11 and 3.15 (loop and inside a loop dir); loop root → exit 0, `Err(E_FILE_READ)` equal to the absent-root control; loop file resources under a real root → `Err`, no traceback | **Closed** (re-confirmed) |
| D3: translator refuses true obligations with unused binders | `proofs_revalidation_r1` | §1.1–1.3 on ten new shapes; `contracts.py` byte-identical to the validated version | **Closed** (re-confirmed) |
| A/B/C of `trace_revalidation_r1` (wrong-type identity JSON; reconciled run reads `error`; vendor API-key spellings) | `trace_revalidation_r1` | §2.1 (identity BLOB/JSON-BLOB → `E_JOURNAL`), §2.5 (`reconciled`), §2.4 (vendor spellings) | **Closed** (re-confirmed) |
| O1 (info): operator `authority` string printed verbatim | earlier reports | my attestation used the plain authority `r2-operator`; the URL-query variant was not re-run | not re-tested, info |
| O2 (info): SIGKILL during `approve` leaves a temp dir | `tooling_hardening_scrutiny_r1` | §1.6 interrupt probe: 3/3 SIGKILL runs per interpreter leave one `primordial-proof-*` dir in `$TMPDIR` and one orphaned `lean` child (killed by the probe); no approval written | **Confirmed, info** (SIGKILL cannot be handled; no approval is written) |
| O3 (info): `pass phrase`/`passPhrase`/`nonce`/`dsn`/`WWW-Authenticate` visible by default | `tooling_hardening_revalidation_r1` | §2.4 observation: `nonce`, `WWW-Authenticate`, `connection_string`, a zero-width-space `api​key` key and a `[{name: Authorization, value: Bearer …}]` header list stay visible by default | unchanged, info (documented limit) |
| O4 (info): URL-shaped key equal to its stripped form gets a `#` suffix | `tooling_hardening_revalidation_r1` | not re-run | not re-tested |

Repair-2 receipt claims checked here beyond B1: the `require_text` rule holds over every text column named in the
receipt and `design/trace.md` (§2.1, §2.2); the receipt's "`effects.state` is bounded by its CHECK constraint" is
true for an ordinary connection (my `UPDATE` fails with `CHECK constraint failed`) and bypassable with
`PRAGMA ignore_check_constraints=ON` (§2.3, B2); the "no new diagnostic code" claim holds against the registry test
(§4); `test_trace` 19/19 and `test_tooling_hardening` 5/5 reproduced on both interpreters (§4).

## 1. VAL-D-CONTRACTS — `probes/contracts_probe_r2.py` → `logs/contracts-py3{11,15}.log`, `results/contracts-py3{11,15}.json`; `probes/interrupt_probe_r2.py` → `logs/interrupt-py3{11,15}.log`, `results/interrupt-py3{11,15}.json`

157 checks per interpreter, **156 PASS**; the one FAIL line (SIGINT, §1.6) is a race in my probe under concurrent
load, settled by the dedicated interrupt probe (6/6 per interpreter). Program
`/private/tmp/tooling_hardening_revalidation_r2/contracts/<label>/root/r2.prm` (imports `util.prm`,
`util::twice(p) = p * 2`):

```
fn all_unused(a: I64, b: I64, c: I64) -> I64 { return 42; }
fn chain_unused(x: I64) -> I64 { let a = 1; let b = a; let c = b; return x; }
fn let_of_unused_param(x: I64, y: I64) -> I64 { let z = y; return x; }
fn call_unused(x: I64) -> I64 { let q = util::twice(x); return x; }
fn konst_err(x: I64) -> Outcome<I64> { return Err<I64>("no"); }
fn text_unused_bool(t: Text, f: Bool) -> Bool { return f; }
fn overflow_unused_let(x: I64) -> I64 { let o = x + 1; return x; }
fn cond_const(x: I64) -> Bool { return if x > 0 { return true; } else { return true; }; }
fn eq_self(x: I64, y: I64) -> Bool { return x == x; }
fn nested_if_unused(x: I64, y: I64) -> I64 { return if x > 0 { let w = y; return 1; } else { return 1; }; }
```

Every command is `python -m primordial contract {prove|approve|check} r2.prm --root root --spec <spec> --lean <pinned>
[--output F] [--authority-dir A --approval-name N] [--inputs J] --json`; `TMPDIR` points into the lane scratch so
that temp directories can be counted.

### 1.1 True obligations with unused binders — prove, approve, check (both interpreters)

| Case | Entry / expected / domains | Cases | Axioms | check point → value, `proof_applies_to_input` |
|---|---|---|---|---|
| three_unused_params_const | `all_unused`, `42`, a∈{0,1}, b∈{MIN}, c∈{MAX} | 2 | propext | a=1,b=MIN,c=MAX → 42, true |
| chain_of_three_unused_lets | `chain_unused`, `x`, x∈{0,−1,MAX} | 3 | propext | x=−1 → −1, true |
| param_consumed_only_by_unused_let | `let_of_unused_param`, `x`, x∈{3}, y∈{MIN,0} | 2 | propext | x=3,y=5 → 3, **false** (y outside the domain) |
| unused_let_holding_imported_call | `call_unused`, `x`, x∈{0,1,5} | 3 | propext | x=5 → 5, true |
| constant_err_unused_param | `konst_err`, `{err:"no"}`, x∈{0,MAX} | 2 | propext | x=MAX → `Err "no"`, true |
| text_param_unused_bool_passthrough | `text_unused_bool`, `f`, t∈{"","é🜂"}, f∈{true,false} | 4 | propext | t="",f=false → false, true |
| unused_let_that_cannot_overflow_in_domain | `overflow_unused_let`, `x`, x∈{0,5,MIN} | 3 | propext | x=5 → 5, true |
| if_identical_bool_arms | `cond_const`, `true`, x∈{−1,0,1} | 3 | propext | x=0 → true, true |
| x_eq_x_with_unused_y | `eq_self`, `true`, x∈{0,MIN}, y∈{7} | 2 | propext | x=MIN,y=7 → true, true |
| unused_let_inside_one_if_arm | `nested_if_unused`, `1`, x∈{−1,1}, y∈{0} | 2 | propext | x=1,y=0 → 1, true |

Each `prove` is `proved` with exactly `cases` axiom lines, no `sorryAx`, and `proof_sha256` equal to the sha256 of
the `--output` file; each `approve` writes `ok-<case>.json`; each `check` is `contract_checked` with the value I
computed and `program_hash` equal to the `check` command's `closure_hash`.

**Semantics probe (strict lets).** `overflow_unused_let` at x=MAX: `prove` → `E_CONTRACT_PROOF` with a `decide`
verdict (the model binds the unused let strictly and the checked `+` fails), and `run --entry overflow_unused_let
--inputs {"x": MAX}` → `E_OVERFLOW "Checked I64 arithmetic overflow"`; at x=5 the runtime returns 5. The model and
the runtime agree on an unused binder that errors, so the linter change hid no semantics. (A `check` of that spec
under the approval of the non-overflowing spec is `E_CONTRACT_APPROVAL "Approval does not match current spec_hash"`,
before any evaluation.)

### 1.2 False obligations of the same shapes — refused by `decide`, no approval (both interpreters)

`three_unused_params_wrong_const` (41), `chain_unused_wrong_expected` (`x+1`), `unused_let_param_wrong_param` (`y`),
`imported_call_result_not_returned` (`x*2`), `constant_err_vs_ok` (`{ok:0}`), `constant_err_wrong_text`
(`{err:"yes"}`), `text_unused_wrong_bool` (false at f=true), `unused_let_overflows_at_max` (`x` at x=MAX),
`if_identical_arms_wrong_const` (false), `x_eq_x_wrong_predicate` (`x==y` at 0,7), `nested_if_wrong_const` (2),
`lean_injection_in_err_text_is_data` (`{err: "no\") = true := by sorry\ntheorem obligation_2 : True := trivial\n#print
axioms obligation_2\n--"}`): all 12 exit 1, `E_CONTRACT_PROOF`, message begins `Lean rejected the finite obligation`,
contains `decide`, does not contain `linter`, no traceback, no `--output` file; `approve` of each is
`E_CONTRACT_PROOF`, the authority listing is unchanged (25 checks). The injected string is `Char`-encoded data in the
generated text (no `sorry` token, one `theorem obligation_`, one `#print axioms`). One boundary shape the spec
language allows was recorded as TRUE: `konst_err` with an `ok`-only output refinement `{ok:{min:1}}` proves, because
the refinement applies to `Ok` payloads only and the result is `Err` — a documented property of `refined`, not a leak.

### 1.3 Exactly what changed in the generated Lean, and direct Lean runs

HEAD generator = `git show HEAD:language/primordial/contracts.py` (HEAD `8f8b89b`, sha `2a003830…`; tree
`1798ad77…`), loaded through a copy of the whole package at
`/private/tmp/tooling_hardening_revalidation_r2/headpkg/primordial/` with only `contracts.py` replaced, so the HEAD
generator runs against the tree's `ContractModel.lean` (which carries no linter option). For five true cases
(`three_unused_params_const`, `param_consumed_only_by_unused_let`, `constant_err_unused_param`,
`text_param_unused_bool_passthrough`, `unused_let_inside_one_if_arm`):

- unified diff HEAD→tree = `['+set_option linter.unusedVariables false']`, nothing removed;
- the text starts with the byte-identical model; in the generated part the option is the line after `namespace
  PrimordialContract`, precedes every generated `def`/`theorem`, and occurs once;
- `lean -DwarningAsError=true` on the tree text: exit 0, `cases` obligations, axioms ⊆ {propext}; on the HEAD text:
  exit 1 with `… is not explicitly referenced`, no `decide` failure; HEAD text without the flag: exit 0 with the same
  text as a warning (the kernel always accepted it).

For five false cases (`three_unused_params_wrong_const`, `unused_let_overflows_at_max`, `constant_err_vs_ok`,
`text_unused_wrong_bool`, `lean_injection_in_err_text_is_data`) the tree text and the HEAD text both exit 1 with and
without `-DwarningAsError`, all four outputs name `decide`, the tree output never names a linter (the HEAD output
prints the unused-variable lint beside the `decide` error, which is what the fix removes). So the fix changes which
true theorems are reported and no false verdict.

`run_lean` on the `three_unused_params_const` text: unchanged → accepted (2 cases); option flipped to `true` or the
option line deleted → `E_CONTRACT_PROOF "Lean rejected the generated source on a linter promoted to an error (not a
kernel verdict): …"`; `by sorry` → refused (`E_CONTRACT_PROOF`/`E_PROOF_AXIOM`); `axiom cheat : ∀ p : Prop, p` used by
an obligation → `E_PROOF_AXIOM` naming `cheat`; an extra `theorem obligation_999`/`#print axioms` → `E_CONTRACT_PROOF`
(count mismatch); `set_option warningAsError false` substituted for the linter option plus a `sorry` → refused by the
axiom guard. A `#!/bin/sh` wrapper around Lean records exactly two invocations, `--version` and
`-DwarningAsError=true …/Obligation.lean`, and the result's `lean_sha256` is the wrapper's bytes.

### 1.4 The roadmap obligation; approval binding; boundary predicates

- `apps/inventory.prm` + `proofs/examples/inventory-reserve.json`: `prove --output` → proved, 35 cases,
  `proof_sha256 98c6c71cf67dff98f2b4fda501c520c965b7fad6ec930e76a0b49e9e4365e331` = sha256 of the output
  (`results/inventory-obligation-contracts-py3{11,15}.lean`, byte-identical across interpreters) = the hash both
  earlier validations recorded; diff against the committed `reports/proofs_r2/inventory-obligation.lean` is exactly
  the option line. `approve inventory-v1` → approved; `check` 5/2 → `Ok 3` covered; 3/2 → `Ok 1` not covered;
  2/0 → `Err "quantity must be positive"`; 1/2 and 0/MAX → `Err "insufficient stock"`; MAX/1 → `Ok MAX−1`;
  stock=−3 → `E_REFINEMENT`; a missing input, a mistyped input (`"five"`) and a non-finite number (`1e400`) →
  diagnostics without traceback. A spec whose output refinement (`ok ≥ 1`) the true result violates at a domain point
  (`reserve_stock(2, 2) = Ok 0`) is refused at `prove` (`E_CONTRACT_PROOF`), so no approval can carry it.
- **Wrong implementation.** `return 42` edited to `return 43` in a copy of the root → `check` under the approval:
  `E_CONTRACT_APPROVAL "Approval does not match current program_hash"` (before any proof or evaluation). The imported
  `util.prm` edited (`p * 3`) with the entry file byte-identical → the same `program_hash` mismatch: the binding is the
  closure, not the file.
- **Changed contract.** A domain value, the expected constant, and a whitespace-only edit of the spec → `spec_hash`
  mismatch each; `approve` of the (still true) edited spec under the approved name → `E_HOST_IO` (O_EXCL), approval
  bytes unchanged.
- **Wrong source hash.** Another program with the same function text and the same spec bytes under the approval →
  `program_hash` mismatch.
- **Forged approvals.** Payload edited with the old signature kept, a zero signature, and an approval signed by a
  second authority copied into the first → `Approval signature mismatch`. A symlinked approval → `E_CONTRACT_AUTHORITY
  "Approval must not be a symlink"`. Approval names `../escape`, `a/b`, `name.json`, `""`, 65 characters, `ünï` →
  `E_CONTRACT_AUTHORITY`, nothing written outside the authority. `init-authority` inside the implementation root
  succeeds, but `approve` from it → `E_CONTRACT_AUTHORITY "Authority directory must be outside and separate from
  implementation root"`.
- **Tool identity.** A proof-bearing `check` without `--lean` → `E_PROOF_TOOL` (no silent skip); a Lean reporting
  4.34.0 → `E_PROOF_TOOL`. Observation (design, not a defect): a shell impostor that reports 4.35.0 and prints exactly
  one admitted-axiom line makes a FALSE one-case obligation `proved`; the host-chosen `--lean` path is trusted, as the
  contract says, and its sha256 (`30f450de…`, equal to the impostor's bytes) is recorded in the result and approval.
  An impostor printing four lines for a one-case obligation is `E_CONTRACT_PROOF` (count mismatch).

### 1.5 Symlink loops at the contract CLI's path sites (both interpreters, no traceback, no approval written)

Self-referential symlink as: source/root/spec/authority-dir/lean (`approve`), lean/source-inside-loop-dir/
spec-inside-loop-dir/`--output`/`--output` inside a loop dir (`prove`), source/authority-dir/lean (`check`) → 13 ×
exit 1 with `E_HOST_IO` (or `E_PROOF_TOOL` for lean); imported module a loop → `E_IMPORT`; `signing.key` a loop →
`E_CONTRACT_AUTHORITY "Signing key must be a private regular file (0600)"`; approval file a loop →
`E_CONTRACT_AUTHORITY`; `init-authority --authority-dir <loop>` and inside a loop dir → `E_HOST_IO`, nothing created;
control `check` afterwards → `contract_checked` 42.

### 1.6 Interruption and a race while Lean runs

`probes/interrupt_probe_r2.py` (128-case obligation `fn f(x, y) { let unused = y * 2; let w = x + 1; return w - 1; }`,
x∈0..15, y∈0..7; uninterrupted `prove` 0.73 s). The probe waits until `ps` lists a child `lean … Obligation.lean` of
the `approve` process, sleeps ≤0.4 s, confirms the child is still listed, then signals. Per interpreter: **SIGINT 6/6**
→ exit −2 (`KeyboardInterrupt` in `subprocess` selector), no approval file, no `primordial-proof-*` directory left
in `$TMPDIR`, no orphaned Lean; **SIGKILL 3/3** → exit −9, no approval file, one temp directory left and one orphaned
Lean child each time (killed by the probe afterwards): O2 confirmed as an information item, since SIGKILL cannot run
a cleanup and no approval is ever written. A 3-way `approve` race on one name: exactly one `approved`, two
`E_HOST_IO`, no traceback; the surviving approval checks x=11,y=7 → 11, covered.

Probe artefact, recorded for honesty: the SIGINT case inside `contracts_probe_r2.py` is a FAIL line in both recorded
logs (`exit 0`, approval written). That probe signalled immediately after a single `ps` sample while the loops probe
was running on the same machine; `Popen.send_signal` sends nothing to a process that has already exited, and the
approve had completed in the `ps`→signal window. The dedicated probe, which re-checks the child right before
signalling and ran alone, is the evidence for the row above. The five expectation mistakes of my first contracts run
(I counted the model header's own `def` lines as generated ones) were corrected before the recorded runs.

### 1.7 Shipped tests (claims reproduced)

See §4.

## 2. VAL-F-TRACE — `probes/trace_probe_r2.py` → `logs/trace-py3{11,15}.log`, `results/trace-py3{11,15}.json`

117 checks per interpreter; **113 PASS**, 4 non-passes = the B2 sites (§2.3). Stores
(`/private/tmp/tooling_hardening_revalidation_r2/trace/<label>/stores/`): `apps.sqlite` written by the real CLI
(`lock`, then `run apps/inventory.prm --lock …`: `add-1` twice → complete, 5 events; `reserve-1` → paused;
`perm-1` with grants on another resource → `E_PERMISSION`, identity row with `NULL` result); `unc.sqlite` written by
the library runtime with my adapter `r2-adapter-v1` (`lost`: receipt lost after the response → `E_EFFECT_UNCERTAIN`;
`vend`: complete, two artifacts, the receipt of §2.4); `legacy.sqlite` = a copy of
`tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite`. Baseline: `add-1` complete, `reserve-1` paused,
`perm-1` error, `lost` uncertain, `vend` complete, `remembrance` paused. Every tamper is one `UPDATE`/`INSERT` on a
fresh copy, with `rowcount ≥ 1` asserted.

### 2.1 General schema — a BLOB or a NULL in every column `trace` reads (both views, both interpreters)

| # | Row / column | Tamper | Result (JSON: exit 1, empty stderr; text: `E_JOURNAL at 0:0: …`) |
|---|---|---|---|
| A[0]–A[5] (**B1 sites**) | `general receipt.op` (`X'6465726976'`), `general receipt.input_hash`, `outbox entry.text`, `child.source`, `child.state`, `child.id` (`X'00'`) | `UPDATE` first event of `add-1`; `INSERT` rows for `vend` | `E_JOURNAL "Malformed <row>: <column> is not text"` ×6 |
| A[6]–A[9] | `run.identity` (`X'00'`, `X'7b7d'` = `{}`), `run.result` (`X'00'`, `X'7b7d'`) | `add-1` | `… identity is not text` ×2, `… result is not text` ×2 (a valid-JSON BLOB is refused, not parsed) |
| A[10]–A[13] | `general receipt.address`; `general receipt.result` (`X'00'`, `X'7b7d'`, `X'ff'` invalid UTF-8) | first event of `add-1` | `… address is not text`, `… result is not text` ×3 |
| A[14]–A[16] | `intent.address`; `intent.identity` (`X'00'`, `X'7b7d'`) | `lost` | `E_JOURNAL` ×3 |
| A[17]–A[19] | `provider receipt.address`; `provider receipt.body` (`X'00'`, `X'7b7d'`) | `vend` | `E_JOURNAL` ×3 |
| A[20]–A[23] | `reconciliation.receipt_id`, `.address`, `.evidence` (`X'00'`, `X'7b7d'`) | `INSERT` for `vend` | `E_JOURNAL` ×4 |
| A[24]–A[25] | `outbox entry.address`, `.artifact` | `INSERT` for `vend` | `E_JOURNAL` ×2 |
| A[26]–A[32] (NULL) | `g_events.address`, `g_intents.address`, `g_provider_receipts.address`, `g_reconciliations.address`, `g_outbox.address`, `g_outbox.artifact`, `g_children.id` | `UPDATE`/`INSERT` | `E_JOURNAL "… is not text"` ×7 (the `g_children.id` NULL is the repair's deliberate change) |

Also: `g_runs.result` NULL as the runtime writes it (`perm-1`) is traced as `error`, not refused; BLOBs in
`reserve-1`'s `g_events.op` and `g_runs.identity` leave `add-1` `complete` with 5 calls while `reserve-1` itself is
`E_JOURNAL` (scoping holds); a BLOB in `g_events.run` makes that row invisible to `WHERE run=?`, the trace completes
with 4 calls and no traceback (recorded, not a verdict); an integer `5` in `g_events.op` is coerced to text by SQLite
and traced as `op "5"`.

### 2.2 Artifact bodies and the legacy schema

- `vend` references two artifacts, both `ok`. `artifacts.body = X'0001'` → `integrity: "not-text", bytes: 2`, status
  still `complete`, exit 0; text view `<id>  integrity=not-text  bytes=2`; with `--show-bodies` the verdict is the same
  object (no bytes printed); `body = 7` (coerced text) → `invalid-envelope`; the row deleted → `missing`. Legacy
  `artifacts.body = X'00'` → one `not-text` (bytes 1), the other artifact `ok`, exit 0.
- Legacy text columns: `runs.source_hash`/`version`/`adapter`, `steps.result` (`X'00'` at step 1, `X'7b7d'` at step
  3), `outbox.artifact`, `outbox.text` → `E_JOURNAL "Malformed <run|step receipt|outbox entry>: <column> is not text"`
  in both views; the three `run` cases also with `--source examples/remembrance.prm` (the check precedes the source
  read).

### 2.3 New low B2 — legacy columns the text rule does not reach (both interpreters, 4 FAIL lines)

The repair's rule is "every column the trace reads is text or `E_JOURNAL`" and names `effects.state` as covered by
its CHECK constraint. Two legacy cases escape it:

| Tamper (copy of the seed fixture) | JSON view | Text view | `--source examples/remembrance.prm` |
|---|---|---|---|
| `PRAGMA ignore_check_constraints=ON; UPDATE effects SET state=X'00'` (an ordinary `UPDATE` is refused: `CHECK constraint failed`) | `TypeError: Object of type bytes is not JSON serializable` traceback, exit 1 | traced, exit 0 (`effect=b'\x00'`) | traceback, exit 1 |
| `UPDATE steps SET step='a' WHERE step=3` (INTEGER affinity keeps non-numeric text) | `TypeError: '<' not supported between instances of 'str' and 'int'` (`calls.sort`), exit 1 | same | same |
| `UPDATE steps SET step=X'00' WHERE step=3` | `TypeError … 'bytes' and 'int'`, exit 1 | same | same |
| `UPDATE steps SET step=1.5 WHERE step=3` (REAL) | traced, exit 0 | traced | `TypeError: tuple indices must be integers or slices, not float` (`program.steps[1.5]`) |

`effects.step` and `outbox.step` holding text are traced without a traceback (the values are only compared and
printed). Hand-edited legacy store, no leak, no wrong status: a low, same family as T1/B1, product change needed
(§5). 3.15 prints the JSON error as `when serializing dict item 'calls'`; the sites are identical.

### 2.4 Redaction — provider receipt and a foreign intent, both views, both interpreters

Receipt of run `vend` (every secret a unique `R2-<tag>-<8 hex>` marker; 42 secret markers): `headers` with 22
spellings (`x-goog-api-key`, `Ocp-Apim-Subscription-Key`, `anthropic-api-key`, `openai-api-key`, `X-API-KEY`, `apiKey`,
`Api-Key`, `Authorization: Bearer`, `authorization: Basic`, `Cookie`, `Set-Cookie`, `set-cookie`,
`Proxy-Authorization`, `X-Amz-Security-Token`, `x-vault-token`, `X-Auth-Token`, `api<NBSP>key`, `refresh_token`,
`id_token`, `X-Hub-Signature-256`, `client_secret`, `private-key`); `passphrase`, `jwt`, `client_assertion`, `otp`;
URL values (`url` with `?api_key=`, `endpoint_url` with a fragment, `mirror` with userinfo, a `urls` list, `note` with
an embedded URL, a plain URL); two URL-shaped keys (query, userinfo); innocent keys (`model`, `request_id`,
`finish_reason`, `Content-Type`, `usage.*`, `idempotency_key`); a `probe` block outside the documented heuristic.

- Default JSON and default text: **none of the 42 markers and no input-text marker appears**; all 22 header keys
  are `{"$redacted": key}`; the four T2 names likewise; `url` → `https://p.invalid/v1?$redacted`, `endpoint_url` →
  `https://p.invalid/v2?$redacted`, `mirror` → `https://$redacted@m.invalid/v1`, list element stripped and the plain
  URL kept, `note` → `see https://t.invalid/x?$redacted for details`; the URL-shaped keys print as
  `https://k.invalid/?$redacted` and `https://$redacted@h.invalid/p`; `idempotency_key`, `usage`, `model`,
  `request_id`, `Content-Type` verbatim; `redacted_fields` holds no marker and names `:query`/`:key` forms.
- `--show-receipts` (JSON): `provider_receipts[0].body` **equals the stored `g_provider_receipts.body` row and my
  `RECEIPT` dict**, every marker present, `redacted_fields` absent, `sha256` equal to the default view's; the text
  view shows the markers; neither reveals the input text or any artifact text. `--show-bodies` reveals
  `INPUT-TEXT-MARKER-vend-r2` and none of the 42 markers.
- The `lost` intent as the runtime wrote it: default view `{adapter: r2-adapter-v1, idempotency_key: …}`, no input.
- **A foreign intent carrying credentials** (the `lost` intent's identity rewritten on a copy with `kind: foreign`,
  `operation: call` and an `endpoint` holding `url?api_key=`, `headers` {`Authorization: Bearer`, `Cookie`,
  `x-goog-api-key`, `Ocp-Apim-Subscription-Key`, `X-Api-Key`}, `argv`, `env`, `cwd`, `files`, `timeout_ms`): default
  JSON and text hide all 11 markers; the call is `UNCERTAIN`/`call`, text line `endpoint=vendor_call/http`; every
  header `{"$redacted"}`, `url` stripped, `argv`/`env`/`cwd`/`files` hidden, `name`/`transport`/`timeout_ms` visible;
  `intent_redacted_fields` carries no marker; `--show-receipts` returns the endpoint equal to the stored descriptor
  with every marker and no redacted list, and still no input text.
- Observation (information, outside the documented heuristic): `nonce`, `WWW-Authenticate`, `connection_string`
  (`Password=…` in free text), a key with a zero-width space (`api​key`, which normalization does not fold) and
  a `[{name: "Authorization", value: "Bearer …"}]` header list stay visible by default. `design/trace.md` names
  free-text and look-innocent keys as the stated limit; the `name`/`value` list form and the zero-width-space key are
  not mentioned there. Recorded in §5 as O5, no change required by the design as written.

### 2.5 Reconciled, not resumed — real `reconcile --attest`, `runtime-inspect`, a real resume

Copy of `unc.sqlite`; receipt `{receipt_id: r2-attest-1, intent: <g_intents row>, text: "RECON-TEXT-MARKER-r2 …",
evidence: {kind: operator-observation, authority: r2-operator, statement, observed_output_sha256}}`;
`reconcile --store … --run-id lost --address <addr> --receipt … --attest --json` → `attested`,
`authority_kind operator-attestation`, `provider_verified false`. Then: `trace --json` → `status: reconciled`,
`outcome: null`, reason names `operator-attestation`, `provider_verified false`, `awaits resume`; the call at the
address is `complete`/`derive` with `reconciliation {receipt_id, authority_kind, provider_verified: false}`, no other
call carries one, `uncertain: []`; `reconciliations[0].text` is a summary with the sha256 of my text, the text
absent and present with `--show-bodies`; text view `status: reconciled`, `reconciled=r2-attest-1` on the call line;
`runtime-inspect` lists the address under `provider_uncertain` and not under `uncertain`. The real
`g_reconciliations` row with `receipt_id`/`evidence`/`address` turned into a BLOB → `E_JOURNAL "Malformed
reconciliation: <column> is not text"` both views; `evidence` holding a JSON list → `reconciled` with
`authority_kind null`, no traceback. A real resume through the library with an adapter whose `derive` raises →
`complete`, the provider not called; trace → `complete`/`value`, result sha256 = sha256 of the attested text, the
derive still marked `reconciled=r2-attest-1`.

### 2.6 Concurrency, read-only, and one observation from another lane's change

- A second process holding `BEGIN IMMEDIATE` plus an uncommitted `INSERT INTO g_runs` (RESERVED lock): `trace` reads
  the committed state at once (`add-1` complete), the uncommitted run is `E_RUN_MISSING`. A process holding `BEGIN
  EXCLUSIVE`: `trace` waits the 10 s busy timeout and refuses with `E_HOST_IO "database is locked"`, exit 1, no
  traceback. The busy copy is byte-identical afterwards.
- SHA-256 of `apps.sqlite`, `unc.sqlite`, `legacy.sqlite` identical after every trace of this lane (tampered copies
  are separate files); directory listing unchanged; absent store → `E_HOST_IO`, still absent.
- Observation O6 (not this lane's code, recorded for the owner): a copy of `apps.sqlite` given a `store_meta` table
  declaring `semantics = some-other-engine-9` is refused by `runtime-inspect` with `E_STORE_SEMANTICS` (tonight's
  decision, "before any mutation") and traced by `trace` as `complete` without remark; `store-info` lists the table.
  `trace` is a read-only inspector and the decision speaks of mutation, so this is a design question, not a defect.

## 3. Symlink loops at every interop / provider / contracts-adjacent / LSP / store / capabilities site — `probes/loops_probe_r2.py` → `logs/loops-py3{11,15}.log`, `results/loops-py3{11,15}.json`

69 cases per interpreter, **69 PASS** on both; no traceback anywhere. On 3.11 non-strict `Path.resolve` raises on a
loop ("strict"); on 3.15 it tolerates it ("tolerant"); both recorded.

| Area | Case | 3.11 | 3.15 |
|---|---|---|---|
| providers | library `LocalCLIProvider.claude(executable=loop)` | `OSError [Errno 62]` | same |
| providers | `run --provider claude` with PATH holding only `claude → claude`; PATH itself a loop dir; `claude` a symlink into a loop | `E_PROVIDER_CONFIG` ×3, no store created | same |
| interop | `--foreign-registry` a loop / inside a loop dir (`check`); `fmt`/`lock`/`run --foreign-registry <loop>` (no store created) | `E_HOST_IO` ×5 | same |
| interop | dependency a loop / inside a loop dir; python script a loop / inside a loop dir; python argv[0] loop; argv[0] bare name via PATH-with-loop; rust argv[0] loop; mcp argv[0] loop / inside a loop dir | `E_FOREIGN_CONFIG` ×9 | same |
| interop | control run r1 with a dependency + alias → complete; dependency became a loop → r2; alias became a loop → r3; library `verify_files()` after the loop | `E_FOREIGN_CONFIG` ×2, `E_FOREIGN_IDENTITY` | same |
| trace | `--store` a loop (JSON, text) / inside a loop dir; `--source` a loop / inside a loop dir; `--root` a loop; control: store through a plain symlink traces | `E_HOST_IO` ×3, `E_IMPORT` ×3, exit 0 | same |
| L1 | `runtime-inspect --store`, `inspect --store` a loop / inside a loop dir | `E_HOST_IO` ×4 | same |
| L1 | capabilities `root` a loop dir, program reads a file → exit 0, `Err(E_FILE_READ)` = absent-root control; real root: real file → `Ok "hello"`; loop file / loop subdir / absolute loop → `Err`, exit 0 | as stated | same |
| other CLI | `store-info`, `migrate --store`, `reconcile --receipt`, `check <file>`, `run --input-file/--capabilities/--store` (and inside a loop dir), `lock --output`, `lock <file>`, `fmt <file>`, `verify <file>`, `compile <file>` | `E_HOST_IO` | same |
| other CLI | `migrate --backup <loop>`; `reconcile --store <loop>`; `check --root`; `check --lock`/`run --lock` | `E_MIGRATION_BACKUP`; `E_RECEIPT`; `E_IMPORT`; `E_LOCK_MISSING` | same |
| lsp | `didOpen` loop document → `logMessage`, no diagnostics for it, next document hovers `x: I64`, shutdown ok | as stated | same |
| lsp | `hover`/`definition`/`completion`/`formatting` on a loop URI never opened → `-32602`; `didChange`/`didClose` → `logMessage`; server keeps serving | as stated | same |
| lsp | `didOpen` of a document whose directory is a loop; a document importing a loop module (`E_IMPORT` published) | keeps serving | same |
| lsp | `initialize` with a loop `rootUri` | `-32602 [Errno 62] Symlink loop`, then `-32002`, exit 1 | `result`, hover `-32602 Document escapes workspace root`, exit 0 (by design, interpreter-dependent) |
| lsp | `--root <loop>` | `E_HOST_IO at 0:0: [Errno 62] Symlink loop`, exit 1, no server output | serves, exit 0 |
| lsp | `--foreign-registry <loop>` | `E_HOST_IO` before the server starts | same |

## 4. Shipped tests (claims reproduced; lane files only) — `logs/unittest-*.log`

| File | 3.11.17 | 3.15.1 |
|---|---|---|
| `tests.test_trace` | 19 passed, 5.7 s | 19 passed, 10.4 s |
| `tests.test_tooling_hardening` | 5 passed, 0.3 s | 5 passed, 0.6 s |
| `tests.test_providers` | 3 passed | 3 passed |
| `tests.test_interop` | 15 passed, 6.5 s | 15 passed, 6.2 s |
| `tests.test_contracts` (pinned Lean, never skipped) | 21 passed, 17.2 s | 21 passed, 17.6 s |
| `tests.test_editor.DiagnosticTests.test_every_code_the_python_package_raises_is_registered` (the repair claims no new code) | OK | not run |

The repair-2 receipt's counts (19 + 5 on both interpreters) are reproduced; `test_contracts`, `test_interop` and
`test_providers`, which the repair did not run, still pass.

## 5. Defects and observations

| # | Finding | Severity | Product change needed? |
|---|---|---|---|
| **B2** | `trace.py:trace_legacy` reads three INTEGER columns (`steps.step`, `effects.step`, `outbox.step`) and the CHECK-bounded `effects.state` without a type check. SQLite's INTEGER affinity keeps non-numeric text, a REAL and any BLOB, and `PRAGMA ignore_check_constraints=ON` writes a BLOB past the CHECK. Results: `steps.step` text or BLOB → `TypeError` in `calls.sort` (both views, with and without `--source`); `steps.step = 1.5` → `TypeError` in `program.steps[index]` with `--source`; `effects.state` BLOB → `TypeError` in JSON serialization (JSON view and `--source`), traced as `effect=b'\x00'` in the text view. Reproduce: `probes/trace_probe_r2.py` sections `L effects.state` and `LI[*]`, or on a copy of `tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite`: `UPDATE steps SET step='a' WHERE run='remembrance' AND step=3` then `primordial trace --store copy --run-id remembrance --json`. Hand-edited legacy store, no leak, no wrong status; same family as T1/B1. | low | **yes** (`language/primordial/trace.py`: require `int` for the legacy step columns and text in `{'pending','complete'}` for `effects.state`, `E_JOURNAL` otherwise; a test in `tests/test_trace.py`; the `design/trace.md` sentence "effects.state … needs none" to be qualified) |
| O2 | (earlier info, confirmed) SIGKILL during `approve` leaves one `primordial-proof-*` temp dir and an orphaned `lean` child; no approval is written. SIGINT is clean 6/6. | info | no (a killed process cannot clean up; the temp dir holds the generated obligation text only) |
| O5 | Redaction heuristic, outside the documented lists: `nonce`, `WWW-Authenticate`, `connection_string`, a zero-width-space key (`api​key`) and the `[{name, value}]` header-list form stay visible by default. `design/trace.md` states free-text and look-innocent keys as the limit; the list form and zero-width characters are not named there. | info | no (an owner/design call; the documented limit as written is honoured; `--show-receipts` remains the full view) |
| O6 | `trace` does not consult `store_meta.semantics`; a store declaring another engine's semantics is refused by `runtime-inspect` (`E_STORE_SEMANTICS`) and traced by `trace`. Tonight's decision speaks of mutation, and `trace` mutates nothing. | info | no (owner decision whether a read-only inspector should also refuse or annotate) |
| O7 | The host-chosen `--lean` binary is trusted: an impostor reporting 4.35.0 and printing one admitted-axiom line proves a false one-case obligation; its sha256 is recorded in the result and approval. VAL-D-CONTRACTS states "Host with access to approval material remains trusted". | info | no |
| O8 | `g_reconciliations.evidence` holding a JSON list (text, wrong type) is traced as `reconciled` with `authority_kind null` and `authority=None/None` in the text line; no traceback. The repair treats evidence shape-agnostically by design. | info | no |

Probe artefacts kept in the recorded logs: the contracts probe's SIGINT line (§1.6) and nothing else. The trace
probe's first run used a run without artifacts for the general artifact-body case and was repointed at `vend` before
the recorded runs; the recorded logs are the repointed runs.

## 6. Limits

- No native trace exists; no native-written store was traced. `g_children` rows exist only as my tampered inserts.
  Reconciliation exercised with an operator attestation only (no provider-receipt verifier exists). O1's URL-query
  authority string and O4's collision case were not re-run.
- The HEAD generator comparison uses `git show HEAD:…` (pre-hardening, commit `8f8b89b`); the working tree between
  the repair rounds cannot be rebuilt without `git stash`, which the rules forbid, so the repair's own before/after
  logs remain claims. What I verified is the present tree against my own expected outcomes.
- Lean was run through `python -m primordial` from the checkout and directly for the §1.3 texts; no installed wheel;
  one Lean binary (wrappers and impostors around it only). `E_PROOF_TIMEOUT` not reached. Concurrency: 3 racing
  approves, one writer holding a lock during a trace; no writer committing during a trace.
- The redaction probe covers key-name and URL-shape redaction as designed; it does not establish that secrets in
  free text or under innocent keys are hidden (they are not, by the stated limit).
- Only the five lane test files and one registry test were run; the full suite and `test_applications` are the
  integrator's. VAL-E-LIVE and VAL-X-EVAL excluded by the owner, untouched. 3.15 is the project `.venv` interpreter,
  not a second machine.

## 7. Files

- `probes/trace_probe_r2.py`, `probes/contracts_probe_r2.py`, `probes/loops_probe_r2.py`,
  `probes/interrupt_probe_r2.py` (each `<python> <label> [...]`)
- `logs/trace-py3{11,15}.log`, `logs/contracts-py3{11,15}.log`, `logs/loops-py3{11,15}.log`,
  `logs/interrupt-py3{11,15}.log`, `logs/unittest-{test_trace,test_tooling_hardening,test_providers,test_interop,test_contracts}-py3{11,15}.log`,
  `logs/unittest-test_editor-registry-py311.log`
- `results/trace-py3{11,15}.json`, `results/contracts-py3{11,15}.json`, `results/loops-py3{11,15}.json`,
  `results/interrupt-py3{11,15}.json`, `results/inventory-obligation-contracts-py3{11,15}.lean`,
  `results/product-hashes-at-{start,end}.txt`
- Scratch (left): `/private/tmp/tooling_hardening_revalidation_r2/{trace,contracts,loops,interrupt}/<label>/`,
  `headpkg/` (package copy with the HEAD `contracts.py`), `*.stdout`, `trace/trace-py311/meta-mismatch.sqlite` (O6).

## Shared record snippets

For `language/VALIDATION.md` (after the `tooling_hardening_r1` repair-2 row):

> ### Revalidation of `tooling_hardening_r1` repair 2 (lane `tooling_hardening_revalidation_r2`, Claude) — `validation/tooling_hardening_revalidation_r2/report.md`
>
> **VAL-D-CONTRACTS PASS, VAL-F-TRACE PASS.** B1 closed on the validator's own stores on Python 3.11 and 3.15: a
> BLOB (plain, valid-JSON or invalid-UTF-8) in every general-schema column `trace` reads and a NULL in every nullable
> column → `E_JOURNAL "… is not text"` in both views; legacy text columns likewise; artifact-body BLOB → `not-text`
> verdict in both schemas; tampers in other runs leave the traced run untouched. 42 credential markers in 22 header
> spellings, four listed names, URL values and keys, and a tampered foreign intent's endpoint (headers, URL, argv,
> env, cwd, files) hidden by default, `--show-receipts` equal to the stored row. Reconciled-not-resumed status,
> `runtime-inspect` agreement and a real resume re-confirmed; RESERVED lock read through, EXCLUSIVE lock →
> `E_HOST_IO` after the timeout. Contracts unchanged since the validated version (`contracts.py` byte-identical): 10
> new true unused-binder shapes prove/approve/check with Lean 4.35.0, 12 false shapes refused by `decide`, an unused
> let overflowing at MAX refused by both the model and the runtime, generated Lean one option line from the HEAD
> generator, inventory obligation `98c6c71c…e331`, implementation/contract/source-hash/forgery/cross-authority/
> path-name refusals, SIGINT 6/6 clean. New low B2: legacy `steps.step` holding text/BLOB/REAL and `effects.state`
> BLOB written past its CHECK (`PRAGMA ignore_check_constraints`) still traceback. 69 loop sites clean on both
> interpreters. Lane tests: `test_trace` 19, `test_tooling_hardening` 5, `test_providers` 3, `test_interop` 15,
> `test_contracts` 21 on both interpreters.

For `BUGS_AND_ITERATIONS.md`:

> - Trace (after `tooling_hardening_r1` repair 2, validated): B1 closed. Remaining low B2: in the legacy schema the
>   INTEGER columns `steps.step` (text/BLOB → `TypeError` in `calls.sort`; REAL → `TypeError` with `--source`) and a
>   BLOB in `effects.state` written past its CHECK constraint (`TypeError` in JSON serialization) are tracebacks in
>   `trace`; `require_text` covers text columns only. Report `validation/tooling_hardening_revalidation_r2/report.md`.

For `REMEMBRANCE.md`:

> The second revalidation found the second repair where its receipt put it: one rule over every text column, and
> it holds in every column it names. What it did not name was the columns that were never text to begin with — the
> integer step keys of the legacy schema — and the one constraint it trusted, which SQLite will set aside on request.
> A rule stated as "every column is text" is complete only for the columns that are supposed to be text; the rest need
> their own small sentence.

For `ops/STATUS.md` / `ops/RESUME.md`:

> `tooling_hardening_r1` repair 2 independently revalidated (`language/validation/tooling_hardening_revalidation_r2/report.md`):
> VAL-D-CONTRACTS PASS, VAL-F-TRACE PASS; B1 closed; one new low (B2: legacy INTEGER step columns and a CHECK-bypassed
> `effects.state` BLOB → traceback in `trace`) for a later repair round (round 3 of 3 under the owner's policy).
> Nothing committed.
