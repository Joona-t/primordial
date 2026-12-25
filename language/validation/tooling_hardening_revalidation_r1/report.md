# Independent revalidation: lane `tooling_hardening_revalidation_r1` — VAL-F-TRACE and VAL-D-CONTRACTS after `reports/tooling_hardening_r1_repair_1.md`

Validator: Claude (independent, product read-only), 2026-10-27, branch `claude/primordial-language-continue`,
checkout `~/Documents/primordial`, macOS arm64. Interpreters: `~/.local/bin/python3.11` (3.11.17) and the project
`.venv/bin/python` (3.15.1); every probe below ran under both and the outcomes are identical unless a row says
otherwise. Pinned Lean 4.35.0 at `/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean`
(sha256 `d1d9c26a539f54fe839d2aa7760bf1ac1dd76a30b26e2c9684bebf2900038fcf`, commit `eb6cafb7`), executed by me for
every proof claim. `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` for every command
(nothing in this lane built Rust). No paid API, no network, no live provider, no `PRIMORDIAL_LIVE_TRIAL`, no full
suite, no commit. Disk free 18 GiB at start.

Read as claims, not evidence: `reports/tooling_hardening_r1.md`, `reports/tooling_hardening_r1_repair_1.md` and
their evidence directories, the earlier report `validation/tooling_hardening_scrutiny_r1/report.md` (unmodified),
`validation/trace_revalidation_r1/report.md`, `validation/proofs_revalidation_r1/report.md`, `design/contracts.md`,
the two 2026-10-27 notes in `design/trace.md`. Nothing from their logs is cited below; every observation is from
this session. Product files were not edited: SHA-256 of `trace.py`, `trace_cli.py`, `contracts.py`,
`contract_cli.py`, `interop.py`, `providers.py`, `lsp.py`, `general/checker.py`, `general_runtime.py`,
`runtime.py`, `runtime_cli.py`, `__main__.py`, `capabilities.py`, `ContractModel.lean`, the five lane test files,
`design/editor/diagnostic-codes.json` and both receipts are in `results/product-hashes-at-start.txt` and
`results/product-hashes-at-end.txt`. Only this directory and `/private/tmp/tooling_hardening_revalidation_r1/`
(left in place) were written. My probes are new programs for this lane (`probes/`), not the earlier lane's scripts.

Two facts the hashes establish before any probe: `contracts.py` (`1798ad77…5236d`) and `tests/test_contracts.py`
(`139aa7ee…8dfc`) are byte-identical to the earlier scrutiny lane's start hashes, so repair round 1 did not touch
the VAL-D-CONTRACTS code path; `trace.py`, `general_runtime.py`, `runtime.py`, `capabilities.py`,
`tests/test_trace.py` and `tests/test_tooling_hardening.py` differ from the earlier lane's hashes (the repair).

## Verdict

| Target | Verdict | One-line reason |
|---|---|---|
| VAL-D-CONTRACTS | **PASS** | On my own 12-function program (plus an imported helper), 11 true obligations whose generated Lean leaves binders unused (constant Bool / Ok-outcome / I64 results, unused I64/Text/Bool parameters, an unused `let` beside a used chain, three dependent unused `let`s, an imported callee ignoring both parameters, a unary result with an unused flag, a constant `expected` over `&&`, an unused `let` before a refined `Ok<Text>`, an unused `let` before `<`, an `if` with identical arms) prove, approve and check through the real CLI with the real Lean on both interpreters (axioms `propext`, plus `Classical.choice`/`Quot.sound` for the Text case, all admitted). 15 FALSE obligations of the same shapes (wrong constants, wrong parameter, overflow in a used chain at MAX, `Err` vs `Ok`, violated I64 and Text output refinements, wrong comparison, and a Lean-syntax injection through a Text `expected`) are `E_CONTRACT_PROOF` with a `decide` verdict, never a linter message, and write no approval. The generated Lean differs from the HEAD generator by exactly `+set_option linter.unusedVariables false` (5 cases); run directly through Lean the HEAD text fails only on the linter and proves without `-DwarningAsError`, the false texts fail under both generators with and without the flag; the option flipped back, or deleted, yields the "linter promoted to an error (not a kernel verdict)" message through `run_lean`; `sorry`, a custom axiom, an extra obligation line and `set_option warningAsError false` are refused. The command line still carries `-DwarningAsError=true` (recorded by a wrapper), the inventory obligation hashes to `98c6c71c…e331` (unchanged since the earlier validation, one line from the committed `proofs_r2` record), stale/forged/edited approvals fail closed, SIGINT during Lean leaves no approval and no temp dir, a 4-way race yields one approval, and 20 symlink-loop sites are clean. 160/160 checks per interpreter. |
| VAL-F-TRACE | **PASS** (one new low finding, same family as the closed T1; no contract clause fails) | On stores I built through the real `run` CLI and the library runtime with my own adapter: wrong-type JSON in `g_runs.identity`/`g_intents.identity` (10 shapes) is `E_JOURNAL` in both views; SQL `NULL` in `g_events.address`, `g_intents.address`, `g_provider_receipts.address`, `g_reconciliations.receipt_id`/`address`, `g_outbox.address`/`artifact` is `E_JOURNAL "Malformed <row>: <column> is not text"` in both views (T1 and its siblings closed); 43 credential markers (18 header spellings, `passphrase`/`jwt`/`assertion`/`otp` in 14 spellings, URL query/fragment/userinfo/list, six URL-shaped dict keys) are hidden by default in JSON and text, `redacted_fields` carries only stripped key forms, `--show-receipts` equals the stored row and reveals no bodies, `--show-bodies` reveals the input and no receipt marker (T2 closed); a run reconciled by the real `reconcile --attest` reads `reconciled` with the documented reason and call marker, `runtime-inspect` agrees, a real resume completes without calling the provider and keeps the marker, a CLI resume under a different adapter identity is `E_RUN_MISMATCH`; stores byte-identical. New low **B1**: a BLOB (the one non-text storage class SQLite keeps in a TEXT column) in `g_events.op`/`input_hash`, `g_outbox.text`, `g_children.id`/`source`/`state` is still a `TypeError`/`AttributeError` traceback. 109/116 checks per interpreter; the 7 non-passes are the six B1 sites and one check of mine whose expectation was wrong (§2.2). |

## Earlier defects: closed or open

| Earlier defect | Source | Re-run now (my inputs, both interpreters) | Status |
|---|---|---|---|
| T1: SQL `NULL` in `g_events`/`g_intents`/`g_provider_receipts.address` → `TypeError` traceback | `tooling_hardening_scrutiny_r1` §5 | §2.1 A2: the three columns plus `g_reconciliations.receipt_id`, `g_reconciliations.address`, `g_outbox.address`, `g_outbox.artifact` → `E_JOURNAL "Malformed <general receipt|intent|provider receipt|reconciliation|outbox entry>: <column> is not text"` in JSON (exit 1) and text (stderr `E_JOURNAL at 0:0: …`), no traceback; 7 × 2 views × 2 interpreters | **Closed** (a BLOB sibling in other columns is new low B1) |
| T2: `passphrase`/`jwt` (and `assertion`/`otp`) visible by default; URL-shaped dict key printed verbatim | `tooling_hardening_scrutiny_r1` §5 | §2.2: `passphrase`, `Passphrase`, `PASSPHRASE`, `x-passphrase`, `jwt`, `JWT`, `id_jwt`, `x-jwt-assertion`, `assertion`, `client_assertion`, `clientAssertion`, `otp`, `otp_code`, `OTP` all `{"$redacted": key}`; six URL-shaped keys (query, `sig=`, userinfo, URL embedded in key text, nested dict value, unparseable IPv6 URL) printed as `…?$redacted`, `https://$redacted@h.invalid/p`, `see https://k.invalid/x?$redacted now`, `$redacted`; no marker in either view or in `redacted_fields`; `--show-receipts` shows the raw keys | **Closed** |
| L1: `runtime-inspect --store <loop>`, `inspect --store <loop>` traceback on 3.11; capabilities `root` loop traceback on 3.11 / silently accepted on 3.15 | `tooling_hardening_scrutiny_r1` §5 | §3: both store sites `E_HOST_IO` on 3.11 and 3.15 (also with the store inside a loop directory); loop root accepted like an absent root on both interpreters, a run that reads no file `paused`, every read under it `Err(E_FILE_READ)` equal to the absent-root control; a relative loop root in a capabilities file behaves the same | **Closed** |
| D3: translator refuses true obligations with unused binders | `proofs_revalidation_r1` §5 (closed by `tooling_hardening_r1`, confirmed by the earlier scrutiny) | §1.1–1.3 on new shapes: 11 true shapes prove/approve/check; HEAD generator text fails only on the lint; `contracts.py` byte-identical to the validated version | **Closed** (unchanged code, re-confirmed) |
| A/B/C of `trace_revalidation_r1` (wrong-type identity JSON; reconciled run reads `error`; vendor API-key spellings) | `trace_revalidation_r1` | §2.1 A1, §2.3, §2.2 | **Closed** (re-confirmed) |
| O1 (info): operator `authority` string with a URL query printed verbatim in `reconciliations[].authority` | earlier §5 | §2.3: `reval-operator https://ops.invalid/?ticket=RV-OPSQ-TICKET` printed verbatim | unchanged, info (the repair receipt lists it as untouched by design) |
| O2 (info): SIGKILL during `approve` leaves a temp dir | earlier §5 | not re-run (SIGINT only this time, §1.5) | not re-tested |

Repair-receipt claims not covered by the earlier defects, checked here: the `test_trace.py` fixture repoint
(`bad-1` → permission-stopped run; a mistyped input leaves no row) is what my own stores show (`perm-1` →
`E_PERMISSION`, identity row with `NULL` result, trace `error`; `mistyped-1` → `E_INPUT_TYPE`, trace
`E_RUN_MISSING`); the receipt's "no new diagnostic code" claim holds against the registry test (§4); the
`test_applications` lock failures the receipt leaves to its owner were not run by me (not a lane file).

## 1. VAL-D-CONTRACTS — `probes/contracts_probe.py` → `logs/contracts-py3{11,15}.log`, `results/contracts-py3{11,15}.json`

160 checks per interpreter, **160 PASS** on 3.11 and on 3.15 (five expectation mistakes of mine were corrected
before the recorded runs and are listed in §5). Program `/private/tmp/tooling_hardening_revalidation_r1/contracts/<label>/root/binders.prm`
(imports `helper.prm`, `helper::ignore_all(p, q) = 3`):

```
fn konst_bool(x: I64) -> Bool { return true; }                 fn konst_ok(x: Text) -> Outcome<I64> { return Ok<I64>(4); }
fn pick_second(a: I64, b: I64) -> I64 { return b; }           fn shadow(x: I64) -> I64 { let y = x; let y2 = y + 1; let z = 100; return y2 - 1; }
fn triple_let(x: I64) -> I64 { let a = 5; let b = a * 2; let c = b + 1; return x; }
fn deep(x: I64) -> I64 { return helper::ignore_all(x, x + 1); }   fn neg_unused(x: I64, flag: Bool) -> I64 { return -x; }
fn lazy_and(a: Bool, b: Bool) -> Bool { return a && b; }       fn text_ok(t: Text) -> Outcome<Text> { let unused = 7; return Ok<Text>("ok"); }
fn cmp(a: I64, b: I64) -> Bool { let d = a - b; return a < b; }  fn ifconst(x: I64) -> I64 { return if x == 0 { return 10; } else { return 10; }; }
```

Every command is `python -m primordial contract {prove|approve|check} binders.prm --root root --spec <spec> --lean <pinned>
[--authority-dir A --approval-name N] [--inputs J] --json`.

### 1.1 True obligations with unused binders — prove, approve, check (both interpreters)

| Case | Entry / expected / domains | Cases | Axioms | check point → value, `proof_applies_to_input` |
|---|---|---|---|---|
| const_bool_unused_i64_param | `konst_bool`, `true`, x∈{0,1,MIN} | 3 | propext | x=1 → true, true |
| const_ok_outcome_unused_text_param_with_refinement | `konst_ok`, `{ok:4}`, output `{ok:{min:4,max:4}}`, x∈{"", "a", "héllo🜂"} | 3 | propext | x="zz" → `Ok 4`, false |
| first_param_unused | `pick_second`, `b`, a∈{1,2}, b∈{3,−3} | 4 | propext | a=1,b=−3 → −3, true |
| unused_let_beside_used_chain | `shadow`, `x`, x∈{0,1,MAX−1} | 3 | propext | x=MAX−1 → MAX−1, true |
| three_dependent_unused_lets | `triple_let`, `x`, x∈{7,−7} | 2 | propext | x=−7 → −7, true |
| imported_callee_ignores_both_params | `deep`, `3`, x∈{1,2} | 2 | propext | x=2 → 3, true |
| unary_result_unused_bool_param | `neg_unused`, `0−x`, x∈{1,−1,0}, flag∈{true,false} | 6 | propext | x=−1 → 1, true |
| constant_expected_over_short_circuit | `lazy_and`, `false`, a∈{false}, b∈{true,false} | 2 | propext | → false, true |
| unused_let_before_const_ok_text_refined | `text_ok`, `{ok:"ok"}`, output `{ok:{min_length:2,max_length:2}}`, t∈{"x",""} | 2 | propext, Classical.choice, Quot.sound | → `Ok "ok"`, true |
| unused_let_before_comparison | `cmp`, `a<b`, a∈{1,2}, b∈{2} | 2 | propext | a=1 → true, true |
| if_both_arms_same_constant | `ifconst`, `10`, x∈{0,1,−5} | 3 | propext | x=−5 → 10, true |

Each `prove` is `proved` with exactly `cases` axiom lines and no `sorryAx`; each `approve` writes `ok-<case>.json`;
each `check` is `contract_checked` with the value I computed.

### 1.2 False obligations of the same shapes — refused by `decide`, no approval (both interpreters)

`const_bool_wrong` (expected false), `const_ok_wrong_value` (`{ok:5}`), `const_ok_refinement_violated` (output
`{ok:{min:5}}`), `const_ok_vs_err` (`{err:"x"}`), `first_param_unused_wrong_input` (`a` at a=1,b=2),
`used_chain_overflows_at_max` (`shadow` at x=MAX: `y+1` overflows under strict lets), `three_lets_wrong_expected`
(`x+1`), `imported_callee_wrong_const` (`x`), `unary_wrong_sign` (`x`), `short_circuit_wrong_const` (true at
a=false), `const_ok_text_wrong` (`{ok:"no"}`), `const_ok_text_refinement_violated` (`min_length:3`),
`comparison_wrong_at_equal` (true at a=b=2), `if_const_wrong` (11), `text_injection_in_expected_is_data` (`{ok:
"ok\") = true := by sorry\ntheorem obligation_2 : True := trivial\n#print axioms obligation_2\n--"}`): all 15 exit 1,
`E_CONTRACT_PROOF`, message begins `Lean rejected the finite obligation`, contains `decide`, does not contain
`linter`, no traceback; `approve` of each is `E_CONTRACT_PROOF` and the authority listing is unchanged (30 checks).
The injected string is `Char.ofNat`-encoded data: the generated text contains no `sorry` token, one `theorem
obligation_`, one `#print axioms`.

### 1.3 Exactly what changed in the generated Lean, and direct Lean runs

HEAD generator = `git show HEAD:language/primordial/contracts.py` (HEAD `8f8b89b`, "Night round 1") loaded from
`/private/tmp/tooling_hardening_revalidation_r1/contracts_head.py` with `PROOFS` pointed at the tree's
`ContractModel.lean` (which carries no linter option; `git diff HEAD --stat -- proof_resources/` lists only
`__init__.py`). For five true cases (`const_bool_unused_i64_param`, `three_dependent_unused_lets`,
`constant_expected_over_short_circuit`, `unused_let_before_const_ok_text_refined`, `if_both_arms_same_constant`):

- unified diff HEAD→tree = `['+set_option linter.unusedVariables false']`, case counts equal;
- the option line follows `namespace PrimordialContract`, precedes every generated `def f*`/`def expected`/`def
  outputRefinement`/`theorem obligation_*`, and the text above the namespace line starts with the byte-identical
  `ContractModel.lean`;
- `lean -DwarningAsError=true` on the HEAD text: exit 1, `error: Variable name v1/v8/x0 is not explicitly
  referenced`, no `decide`; on the tree text: exit 0, `cases` obligations with the admitted axioms; HEAD text
  without the flag: exit 0 with the same text as a warning (the kernel always accepted it);
- the tree text with the option flipped to `true`: exit 1 with `this linter can be disabled`; through
  `run_lean`: `E_CONTRACT_PROOF "Lean rejected the generated source on a linter promoted to an error (not a kernel
  verdict): … not explicitly referenced"`;
- `--output` of the CLI equals the library text and `proof_sha256` = sha256 of that text (the option is inside the
  hashed source).

For six false cases (`const_bool_wrong`, `used_chain_overflows_at_max`, `const_ok_vs_err`,
`const_ok_text_refinement_violated`, `short_circuit_wrong_const`, `text_injection_in_expected_is_data`): the tree
text and the HEAD text both exit 1 with and without `-DwarningAsError`, all four outputs name `decide`, the tree
text never mentions a linter (the HEAD text without the flag prints the unused-variable *warning* beside the
`decide` error, which is what the fix removes). So the fix changes which true theorems are reported and no false
verdict. `run_lean` on the `const_bool_unused_i64_param` text: `by sorry` → `E_CONTRACT_PROOF` naming `sorry` (and
without the flag the same text compiles with `sorryAx`: why the flag must stay); `axiom cheat … := cheat _` →
`E_PROOF_AXIOM "Unexpected theorem axiom: cheat, propext"`; an extra `theorem obligation_999`/`#print axioms` →
`E_CONTRACT_PROOF` (count mismatch); the option line deleted → the linter message; `set_option warningAsError
false` substituted for the linter option plus a `sorry` → `E_PROOF_AXIOM "propext, sorryAx"` (the axiom check is
the second guard).

### 1.4 The Lean command line, the roadmap obligation, stale approvals

- `#!/bin/sh` wrapper logging `"$@"`: `prove --lean wrapper` → proved; argv = `--version`, then
  `-DwarningAsError=true …/Obligation.lean` (exactly two invocations); `lean_sha256` in the result is the wrapper's
  bytes.
- `apps/inventory.prm` + `proofs/examples/inventory-reserve.json`: `prove --output` → proved, 35 cases,
  `proof_sha256 98c6c71cf67dff98f2b4fda501c520c965b7fad6ec930e76a0b49e9e4365e331` = sha256 of the output file
  (`results/inventory-obligation-contracts-py3{11,15}.lean`, byte-identical across interpreters) = the hash the
  earlier validation recorded; diff against the committed `reports/proofs_r2/inventory-obligation.lean`
  (`42964955…e55e`) is exactly `+set_option linter.unusedVariables false`. `approve inventory-v1` → approved;
  `check` 5/2 → `Ok 3` covered; 3/2 → `Ok 1` not covered; 2/0 → `Err "quantity must be positive"` covered; 1/2 →
  `Err "insufficient stock"` covered; −3/1 → `E_REFINEMENT`.
- The key holder's own envelope re-signed (real HMAC key; I am the host) over `proof_sha256 = 42964955…` → `check`
  `E_CONTRACT_APPROVAL: Approved proof identity mismatch`; `proof.cases` edited with the old signature → `Approval
  signature mismatch`; a spec with one domain value changed under `inventory-v1` → `Approval does not match current
  spec_hash`; `approve` of that (true) edited spec under the same name → `E_HOST_IO` (O_EXCL), original bytes
  unchanged; a spec with a changed `err` text under a new name → `E_CONTRACT_PROOF`, no file.

### 1.5 Interruption and a race while Lean runs

A 128-point obligation (`fn f(a,b) { let unused = b*2; return a; }`, a∈0..15, b∈0..7). The probe waits until the
`approve` process has a child whose command line is `lean … Obligation.lean`, then SIGINT: exit −2, no approval
file, no new `primordial-proof-*` directory in `$TMPDIR`. 4 parallel `approve` on one name: exactly one
`approved`, three `E_HOST_IO`; the winner's `check` at a=11,b=7 → 11, covered. Same on both interpreters.

### 1.6 Symlink loops at the contract CLI's path sites — both interpreters, no traceback, no approval written

Self-referential symlink at: source/root/spec/authority-dir/lean (`approve`), lean/source/spec (`prove`),
source/authority-dir/lean (`check`) → 11 × `E_HOST_IO`, exit 1, empty stderr; loop as a directory component of the
source path → `E_HOST_IO`; imported module a loop → `E_IMPORT`; `prove --output <loop>` → `E_HOST_IO`, the link
untouched; `--output` inside a loop directory → `E_HOST_IO`; `signing.key` a loop → `E_CONTRACT_AUTHORITY`;
approval file a loop → `E_CONTRACT_AUTHORITY`; `init-authority --authority-dir <loop>` and inside a loop
directory → `E_HOST_IO`, nothing created; control `approve` afterwards → approved.

### 1.7 Shipped tests (claims reproduced)

See §4.

## 2. VAL-F-TRACE — `probes/trace_probe.py` → `logs/trace-py3{11,15}.log`, `results/trace-py3{11,15}.json`

116 checks per interpreter; **109 PASS**, 7 non-passes = the six B1 sites (§2.1 A3) and one wrong expectation of
mine (§2.2, kept in the log). Stores (`/private/tmp/tooling_hardening_revalidation_r1/trace/<label>/stores/`):
`apps.sqlite` written by the real CLI (`lock`, then `run apps/inventory.prm --lock …`: `add-1` twice → complete,
`reserve-1` → paused, `perm-1` with grants on another resource → `E_PERMISSION` (identity row, `NULL` result),
`mistyped-1` → `E_INPUT_TYPE` before the store opens, no row); `unc.sqlite` written by the library runtime with my
adapter `reval-adapter-v1` (`lost`: receipt lost after the response → `E_EFFECT_UNCERTAIN`; `vend`: complete, the
receipt below). Baseline: `add-1` complete, `reserve-1` paused, `perm-1` error, `lost` uncertain, `vend` complete,
`mistyped-1` → `E_RUN_MISSING`.

### 2.1 Tampered rows — `E_JOURNAL` or a traceback, both interpreters

**A1 (earlier defect A).** `g_runs.identity` (run `add-1`) and `g_intents.identity` (run `lost`) each set to
`"s"`, `[]`, `7`, `null`, `true`, `3.5`, `"{}"`, `[{"inputs":{}}]`, `""`, `{not json`: JSON view exit 1
`E_JOURNAL "Malformed run identity: expected a JSON object"` / `"Malformed intent identity at entry:main::main/main:111:0:
expected a JSON object"` (plain `Malformed …` for the two unparsable values), text view the same on stderr, no
traceback — 20 PASS per interpreter.

**A2 (earlier defect T1 and the receipt's siblings).** SQL `NULL` in `g_events.address` (first event of `add-1`),
`g_intents.address` (`lost`), `g_provider_receipts.address` (`vend`), an inserted `g_reconciliations` row with
`receipt_id NULL` and one with `address NULL`, an inserted `g_outbox` row with `address NULL` and one with
`artifact NULL`: all `E_JOURNAL "Malformed <general receipt|intent|provider receipt|reconciliation|outbox entry>:
<column> is not text"` in both views — 7 PASS per interpreter.

**A3 (fresh family).** SQLite coerces integers and reals to text in a TEXT-affinity column, so the only non-text
storage class a tampered row can keep is a BLOB. BLOB in each column, same runs and views:

| Tamper | JSON view | Text view |
|---|---|---|
| `g_events.address`, `g_intents.address`, `g_provider_receipts.address`, `g_reconciliations.receipt_id`, `g_outbox.artifact` = `X'00'` | `E_JOURNAL … is not text` (the repair's check catches a BLOB too) | same |
| `g_events.result`, `g_runs.identity`, `g_runs.result`, `g_provider_receipts.body` = `X'ff'` (invalid UTF-8) | `E_JOURNAL "Malformed …"` (`json.loads` raises a `ValueError` subclass) | same |
| `g_children.id` = SQL `NULL` | traced | traced |
| **`g_events.op` = `X'6465726976'`** | **`TypeError: Object of type bytes is not JSON serializable`** traceback, exit 1 | **`TypeError: unsupported format string passed to bytes.__format__`** traceback |
| **`g_events.input_hash` = `X'00'`** | **traceback** (JSON serialization) | traced (exit 0) |
| **`g_outbox.text` = `X'00'`** | **`AttributeError: 'bytes' object has no attribute 'encode'`** (`text_summary` → `digest`) | same traceback |
| **`g_children.source` = `X'00'`** | **`TypeError: '<' not supported between instances of 'str' and 'bytes'`** (`sorted(refs)`, `trace.py:487`) | same traceback |
| **`g_children.state` = `X'00'`**, **`g_children.id` = `X'00'`** | **traceback** (JSON serialization of the raw `children` rows, `trace.py:489`) | traced (exit 0) |

The six bold rows are defect **B1** (§5): the repair's text-column check covers the nullable key columns but not
the `NOT NULL` text columns (`op`, `input_hash`, `text`, `id`/`source`/`state`), and `NOT NULL` does not refuse a
BLOB. Same on 3.11 and 3.15 (3.15's JSON error text is `when serializing dict item 'calls'`/`'children'`). Hand-edited
store, no leak, no wrong status: a low.

**A4.** Odd-but-typed identity dicts (`inputs` a string, a list; `{}`; `closure_hash` an int) trace in both views.

### 2.2 Redaction — both views, both interpreters

Receipt of run `vend` (`RECEIPT` in the probe; every secret has a unique `RV-<tag>-<6 hex>` marker, 43 secret
markers in all): `headers` with 18 spellings (`x-goog-api-key`, `Ocp-Apim-Subscription-Key`, `anthropic-api-key`,
`openai-api-key`, `X-Api-Key`, `Authorization: Bearer …`, `Cookie`, `Set-Cookie`, `Proxy-Authorization`,
`X-Amz-Security-Token`, `x-vault-token`, `X-Goog-Api-Key`, `api key`, `token\t`, `api.key`, `sessionToken`,
`X-Hub-Signature-256`, `client_secret`); the T2 names in 14 spellings (listed in the closed-defects table); URL
values (`url` with a query, `note` with a fragment inside free text, `mirror` with userinfo, `urls` list, a plain
URL); seven URL-shaped dict keys (`https://k.invalid/?token=…`, `https://k.invalid/?sig=…`, the literal
`https://k.invalid/?$redacted`, `https://u:<marker>@h.invalid/p`, `see https://k.invalid/x?token=… now`,
`https://k.invalid/?token=…` holding `{holder, token}`, `http://[::1?x=…`); innocent keys (`model`, `request_id`,
`finish_reason`, `Content-Type`, `usage.{tokens,prompt_tokens,tokens_used}`, `idempotency_key`); a `probe` block
outside the documented heuristic.

- Default JSON and default text: **none of the 43 markers and no input-text marker appears**; `redacted_fields`
  holds only stripped forms (`…?$redacted#:key` etc.), no marker. All 18 header keys are `{"$redacted": key}`;
  all 14 T2 spellings are `{"$redacted": key}`; `url` → `https://p.invalid/v1?$redacted`; `note` → `retry
  https://t.invalid/x?$redacted later`; `mirror` → `https://$redacted@m.invalid/v1`; list element stripped and the
  plain URL kept; `idempotency_key`, `usage` (including `tokens_used`), `model`, `request_id`, `Content-Type`
  verbatim.
- URL-shaped keys as printed: `https://$redacted@h.invalid/p`, `see https://k.invalid/x?$redacted now`,
  `$redacted` (the unparseable IPv6 URL), and four distinct keys `https://k.invalid/?$redacted#` … `####` holding
  `legit-literal-key`, `under-url-key-2`, `under-url-key-1` and `{holder: <visible>, token: {"$redacted": "token"}}`
  (the value under a URL key is redacted by the ordinary key heuristic). My check expected one of the four to be
  printed without a `#`; because the literal key `https://k.invalid/?$redacted` is itself URL-shaped and equal to
  its own stripped form, the collision loop suffixes every variant — a cosmetic observation (no leak), and the FAIL
  line in the log is my expectation, not a product finding.
- `--show-receipts` (JSON): `provider_receipts[0].body` **equals the stored `g_provider_receipts.body` row and my
  `RECEIPT` dict**, every marker present, `redacted_fields` absent, `sha256` equal to the default view's; the text
  view shows the markers; neither reveals the input text. `--show-bodies` reveals `INPUT-TEXT-MARKER-vend-9c1e`
  and none of the 43 markers.
- The `lost` intent: default view `{"adapter": "reval-adapter-v1", "idempotency_key": "80f6…"}`, no input text.
- Observation (not a verdict): `pass phrase`, `passPhrase`, `one_time_passcode`, `nonce`, `dsn` (`Password=` in
  free text) and `WWW-Authenticate` stay visible by default. `design/trace.md` names `nonce`, `dsn`,
  `WWW-Authenticate` and free-text secrets as the stated limit; `pass phrase`/`passPhrase` normalize to
  `pass_phrase`, whose parts are not listed. Recorded in §5 as O3, no change required by the design as written.

### 2.3 Reconciled, not resumed — real `reconcile --attest`, `runtime-inspect`, a real resume

Copy of `unc.sqlite`; receipt `{receipt_id: reval-attest-1, intent: <g_intents row>, text: "RECON-TEXT-MARKER-4d2a …",
evidence: {kind: operator-observation, authority: "reval-operator https://ops.invalid/?ticket=RV-OPSQ-TICKET",
statement, observed_output_sha256}}`; `python -m primordial reconcile --store … --run-id lost --address <addr>
--receipt … --attest --json` → `attested`, `authority_kind operator-attestation`, `provider_verified false`. Then:

- `trace --json`: `status: reconciled`, `outcome: null`, `status_reason` names `operator-attestation`,
  `provider_verified false`, `awaits resume`; the call at the address is `complete`/`derive` with `reconciliation
  {receipt_id: reval-attest-1, authority_kind: operator-attestation, provider_verified: false}`; no other call
  carries one; `uncertain: []`; `reconciliations[0]` holds receipt_id, address, authority_kind, `authority`
  (verbatim, O1), `provider_verified false`, `text {kind, chars 42, bytes 42, sha256 = sha256(my text)}`; the text
  itself absent, present with `--show-bodies`.
- Text view: `status: reconciled — …`, the call line ends `reconciled=reval-attest-1`, text absent.
- `runtime-inspect`: the address is in `provider_uncertain` and not in `uncertain`.
- Variants: an extra `remember` event after the reconciled call → `error`; an extra `checkpoint` → `paused` with the
  derive still marked; the derive event deleted → `uncertain` again, the reconciliation still listed.
- Real resume through the library with an adapter whose `derive` raises → `complete`, the provider was not called;
  trace → `complete`/`value`, result sha256 = sha256 of the attested text, the derive still shows
  `reconciliation.receipt_id = reval-attest-1`; text view `status: complete` with the `reconciled=` marker kept.
- A CLI `run` of the same program and inputs against a fresh reconciled copy with the stub adapter →
  `E_RUN_MISMATCH "Run source/modules/inputs/entry/semantics/adapter differ"` (identity binds the adapter; no silent
  replacement run).

### 2.4 Read-only

SHA-256 of `apps.sqlite` and `unc.sqlite` identical after every trace of this lane (tampered copies are separate
files); directory listing unchanged (`apps.sqlite`, `caps-other.json`, `inventory.lock`, `unc.sqlite`); absent
store → `E_HOST_IO`, still absent.

## 3. Symlink loops at every interop / provider / contracts / LSP / store / capabilities site — `probes/loops_probe.py` → `logs/loops-py3{11,15}.log`, `results/loops-py3{11,15}.json`

74 cases per interpreter, **74 PASS** on both. On 3.11 non-strict `Path.resolve` raises `RuntimeError` on a loop
("strict"); on 3.15 it tolerates it ("tolerant"); both recorded in the results.

| Area | Case | 3.11 | 3.15 |
|---|---|---|---|
| providers | library `LocalCLIProvider.claude(executable=loop)` | `OSError [Errno 62] Symlink loop` | same |
| providers | `run --provider claude` with PATH holding only `claude → claude`; PATH itself a loop dir; `claude` a symlink into a loop | `E_PROVIDER_CONFIG` ×3, no store created | same |
| interop | `--foreign-registry` a loop / inside a loop dir | `E_HOST_IO` ×2 | same |
| interop | dependency a loop / inside a loop dir; direct script a loop / inside a loop dir; argv[0] absolute loop; argv[0] bare name via PATH-with-loop; rust argv[0] loop; mcp argv[0] loop | `E_FOREIGN_CONFIG` ×8 | same |
| interop | control run with a registered dependency + alias → complete; dependency replaced by a loop → `r2`; alias replaced by a loop → `r3` | `E_FOREIGN_CONFIG` ×2 (registry re-read before `verify_files`) | same |
| interop | library `verify_files()` after the dependency became a loop | `E_FOREIGN_IDENTITY` | same |
| interop | `fmt --foreign-registry <loop>`, `lock --foreign-registry <loop>` | `E_HOST_IO` ×2 | same |
| trace | `--store` a loop / inside a loop dir (JSON and text) | `E_HOST_IO` ×3 | same |
| trace | `--source` a loop / inside a loop dir; `--root` a loop | `E_IMPORT` ×3 | same |
| **L1** | `runtime-inspect --store` a loop / inside a loop dir | `E_HOST_IO` ×2 (was a `RuntimeError` traceback) | `E_HOST_IO` |
| **L1** | `inspect --store` a loop / inside a loop dir | `E_HOST_IO` ×2 (was a traceback) | `E_HOST_IO` |
| **L1** | capabilities `root` a loop dir, program reads no file | exit 0, `paused` (accepted like an absent root; was a traceback) | same (was accepted) |
| **L1** | capabilities `root` a loop dir, program calls `read_text("data")` | exit 0, `complete`, `Err(E_FILE_READ)`, equal to the absent-root control | same |
| L1 | real root: real file → `Ok "hello"`; file resource a loop / inside a loop subdir / an absolute loop outside the root | `Err(E_FILE_READ)` ×3, no traceback | same |
| L1 | relative root in a capabilities file → `Ok "rel"`; relative root that is a loop subdir → exit 0, `Err` on read; capabilities file reached through a symlink → `Ok "rel"` | as stated | same |
| other CLI | `store-info --store`, `migrate --store`, `reconcile --receipt`, `check <file>`, `run --input-file/--capabilities/--store` (and inside a loop dir), `lock --output`, `lock <file>`, `fmt <file>`, `verify <file>` | `E_HOST_IO` | same |
| other CLI | `migrate --backup <loop>`; `reconcile --store <loop>`; `check --root`/`fmt --root`; `check --lock`/`run --lock` | `E_MIGRATION_BACKUP`; `E_RECEIPT` (the receipt file is read first); `E_IMPORT`; `E_LOCK_MISSING` | same |
| lsp | `didOpen` loop document | `logMessage "textDocument/didOpen: [Errno 62] Symlink loop"`, no diagnostics for it, next document hovers `x: I64`, shutdown ok, exit 0 | same |
| lsp | `hover`/`definition`/`completion`/`formatting` on a loop URI never opened; `didChange`/`didClose` | `-32602` error reply / `logMessage`, server keeps serving | same |
| lsp | `didOpen` of a document whose directory is a loop; a document importing a loop module (`E_IMPORT` published, `definition` answered `null`) | keeps serving | same |
| lsp | `initialize` with a loop `rootUri` (and one under a loop) | `-32602`, then `-32002 Server not initialized`, exit 1 | `result`, exit 0 (by design, interpreter-dependent) |
| lsp | `--root <loop>` | `E_HOST_IO at 0:0: [Errno 62] Symlink loop` on stderr, exit 1, no server output | serves, exit 0 |
| lsp | `--foreign-registry <loop>` | `E_HOST_IO` before the server starts | same |

No traceback anywhere. The three L1 sites the earlier report named are closed on 3.11 and behave identically on
3.15.

## 4. Shipped tests (claims reproduced; lane files only) — `logs/unittest-*.log`

| File | 3.11.17 | 3.15.1 |
|---|---|---|
| `tests.test_trace` | 18 passed, 4.8 s | 18 passed, 6.9 s |
| `tests.test_tooling_hardening` | 5 passed, 0.4 s | 5 passed, 0.5 s |
| `tests.test_providers` | 3 passed | 3 passed |
| `tests.test_interop` | 15 passed, 6.5 s | 15 passed, 5.8 s |
| `tests.test_contracts` (pinned Lean, never skipped) | 21 passed, 17.5 s | 21 passed, 17.0 s |
| `tests.test_editor.DiagnosticTests.test_every_code_the_python_package_raises_is_registered` (read-only safeguard: the repair claims no new code) | OK | not run |

The repair receipt's counts (18/5 on both interpreters) are reproduced; `test_contracts`, `test_interop` and
`test_providers`, which the repair did not run, still pass.

## 5. Defects and observations

| # | Finding | Severity | Product change needed? |
|---|---|---|---|
| **B1** | `trace.py:trace_general` checks the nullable key columns for text (the T1 repair) but not the `NOT NULL` text columns, and `NOT NULL` does not refuse a BLOB: a tampered BLOB in `g_events.op` or `g_events.input_hash` is a `TypeError` traceback (JSON view; the text view also tracebacks for `op` on `bytes.__format__`), in `g_outbox.text` an `AttributeError` traceback in both views (`text_summary` → `digest(text)`), in `g_children.source` a `TypeError` in `sorted(refs)` (both views), in `g_children.id`/`state` a `TypeError` in the JSON view (raw `children` rows are serialized). Reproduce: `probes/trace_probe.py` section A3, or `UPDATE g_events SET op=X'6465726976' WHERE run='add-1' AND rowid=(SELECT MIN(rowid) FROM g_events WHERE run='add-1')` on a copy, then `primordial trace --store copy --run-id add-1 --json`. Hand-edited store, no leak, no wrong status; same family as the closed T1. | low | **yes** (`language/primordial/trace.py`: extend the text-column check to every text column it prints or hashes; a test in `tests/test_trace.py`) |
| O1 | (earlier info) `reconciliations[].authority` is the operator-supplied string printed verbatim, URL query included. The repair receipt lists it as untouched by design. | info | no |
| O3 | Redaction heuristic, outside the documented lists: `pass phrase`/`passPhrase` (normalize to `pass_phrase`), `one_time_passcode`, `nonce`, `dsn`, `WWW-Authenticate` are visible by default. `design/trace.md` states free-text and look-innocent keys as the limit; the two-word spellings of `passphrase` are not mentioned there. | info | no (an owner/design call; the documented limit as written is honoured) |
| O4 | A legitimate dict key that is itself URL-shaped and equal to its own stripped form (`https://k.invalid/?$redacted`) is printed with a `#` suffix because the collision loop tests `shown in value`. Cosmetic, no leak. | info | no |

Probe artefacts, recorded for honesty: in `contracts_probe.py` my first run read `generated_source` from the CLI
result (the CLI pops it; only `--output` gives the text), counted the model header's `def`s as generated ones,
asserted no `linter` word in the HEAD text's *warning* output, used a `check` point (`stock 9`) outside the proof
domain and an edited spec that was false (so Lean refused before O_EXCL) — all five were my expectations and were
corrected before the recorded runs (160/160). In `trace_probe.py` the one FAIL kept in the log is the URL-key
expectation of §2.2.

## 6. Limits

- No native trace exists; no native-written store was traced in this lane. `g_children` rows exist only as my
  tampered inserts. Reconciliation exercised with an operator attestation only (no provider-receipt verifier
  exists).
- The HEAD generator comparison uses `git show HEAD:…` (pre-hardening); the repair's own "before" state (the
  working tree between the two lanes) cannot be rebuilt without `git stash`, which the rules forbid, so the repair's
  before/after logs remain claims; what I verified is the present tree against my own expected outcomes and the
  earlier report's reproduction steps.
- Lean was run through `python -m primordial` from the checkout and directly for the §1.3 texts; no installed
  wheel; one Lean binary (a wrapper around it only). `E_PROOF_TIMEOUT` not reached. SIGKILL during `approve` not
  re-run (SIGINT only). Concurrency: 4 racing approves; no writer on a store during a trace.
- Only the five lane test files and one registry test were run; the full suite and `test_applications` are the
  integrator's. VAL-E-LIVE and VAL-X-EVAL excluded by the owner, untouched.

## 7. Files

- `probes/contracts_probe.py`, `probes/trace_probe.py`, `probes/loops_probe.py` (each `<python> <label>`)
- `logs/contracts-py3{11,15}.log`, `logs/trace-py3{11,15}.log`, `logs/loops-py3{11,15}.log`,
  `logs/unittest-{test_trace,test_tooling_hardening,test_providers,test_interop,test_contracts}-py3{11,15}.log`,
  `logs/unittest-test_editor-registry-py311.log`
- `results/contracts-py3{11,15}.json`, `results/trace-py3{11,15}.json`, `results/loops-py3{11,15}.json`,
  `results/inventory-obligation-contracts-py3{11,15}.lean`, `results/product-hashes-at-{start,end}.txt`
- Scratch (left): `/private/tmp/tooling_hardening_revalidation_r1/{contracts,trace,loops}/<label>/`,
  `contracts_head.py`, `trace_head.py` (HEAD copies), `*.stdout`.

## Shared record snippets

For `language/VALIDATION.md` (after the `tooling_hardening_r1` repair-1 row):

> ### Revalidation of `tooling_hardening_r1` repair 1 (lane `tooling_hardening_revalidation_r1`, Claude) — `validation/tooling_hardening_revalidation_r1/report.md`
>
> **VAL-D-CONTRACTS PASS, VAL-F-TRACE PASS.** T1, T2 and L1 of `tooling_hardening_scrutiny_r1` closed on the
> validator's own stores and programs on Python 3.11 and 3.15: SQL `NULL` in seven nullable key columns →
> `E_JOURNAL "… is not text"` both views; 43 credential markers in 18 header spellings, 14 `passphrase`/`jwt`/
> `assertion`/`otp` spellings and seven URL-shaped dict keys hidden by default, `--show-receipts` equal to the
> stored row; `runtime-inspect`/`inspect --store <loop>` → `E_HOST_IO`, a loop capabilities root accepted like an
> absent root with every read `Err(E_FILE_READ)`. Contracts unchanged since the earlier validation (`contracts.py`
> byte-identical): 11 new true unused-binder shapes prove/approve/check with Lean 4.35.0, 15 false shapes refused
> by `decide`, generated Lean one option line from the HEAD generator, inventory obligation `98c6c71c…e331`.
> New low B1: a BLOB in a `NOT NULL` text column (`g_events.op`/`input_hash`, `g_outbox.text`, `g_children.*`)
> still tracebacks. Lane tests: `test_trace` 18, `test_tooling_hardening` 5, `test_providers` 3, `test_interop` 15,
> `test_contracts` 21 on both interpreters (see the report's §4 for the recorded runs).

For `BUGS_AND_ITERATIONS.md`:

> - Trace (after `tooling_hardening_r1` repair 1, validated): T1/T2/L1 closed. Remaining low: BLOB values in
>   `NOT NULL` text columns (`g_events.op`, `g_events.input_hash`, `g_outbox.text`, `g_children.id/source/state`)
>   are `TypeError`/`AttributeError` tracebacks in `trace`; the text-column check covers the nullable key columns
>   only. Report `validation/tooling_hardening_revalidation_r1/report.md`.

For `REMEMBRANCE.md`:

> The revalidation found the three repairs where the receipt put them and the contracts path untouched by the
> repair, as its hash said. The one new thing it learned is the shape of the T1 family's last member: `NOT NULL`
> keeps out a `NULL`, not a BLOB, and a check written for the columns the schema leaves nullable stops exactly one
> storage class short of the columns it trusts.

For `ops/STATUS.md` / `ops/RESUME.md`:

> `tooling_hardening_r1` repair 1 independently revalidated (`language/validation/tooling_hardening_revalidation_r1/report.md`):
> VAL-D-CONTRACTS PASS, VAL-F-TRACE PASS; T1, T2, L1 closed; one new low (B1: BLOB in `NOT NULL` text columns →
> traceback in `trace`) for a later repair round. Nothing committed.
