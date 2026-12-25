# Independent validation: lane `tooling_hardening_scrutiny_r1` — VAL-F-TRACE and VAL-D-CONTRACTS after `reports/tooling_hardening_r1.md`

Validator: Claude (independent, product read-only), 2026-10-27 (05:40–06:15 local), branch
`claude/primordial-language-continue`, checkout `~/Documents/primordial`, macOS arm64. Interpreters:
`~/.local/bin/python3.11` (3.11.17) and the project `.venv/bin/python` (3.15.1); every probe below ran under
both. Pinned Lean 4.35.0 at `/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean`
(sha256 `d1d9c26a539f54fe839d2aa7760bf1ac1dd76a30b26e2c9684bebf2900038fcf`, commit `eb6cafb7`), executed by me
for every proof claim. `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` set for
every command (nothing in this lane built Rust). No paid API, no network, no live provider, no
`PRIMORDIAL_LIVE_TRIAL`, no full suite, no commit. Disk free 14–21 GiB throughout.

Read as claims, not evidence: `reports/tooling_hardening_r1.md` and `reports/tooling_hardening_r1/`,
`validation/trace_revalidation_r1/report.md`, `validation/proofs_revalidation_r1/report.md`,
`design/contracts.md`, the hardening note in `design/trace.md`. Nothing from their logs is cited below; every
observation is from this session. Product files were not edited: SHA-256 of `trace.py`, `trace_cli.py`,
`contracts.py`, `contract_cli.py`, `interop.py`, `providers.py`, `lsp.py`, `general/checker.py`,
`general_runtime.py`, `runtime_cli.py`, `__main__.py`, `capabilities.py`, `ContractModel.lean`, the five lane
test files, `design/editor/diagnostic-codes.json` and the receipt are in `results/product-hashes-at-start.txt`
and identical in `results/product-hashes-at-end.txt`. Only this directory and
`/private/tmp/tooling_hardening_scrutiny_r1/` (left in place) were written.

## Verdict

| Target | Verdict | One-line reason |
|---|---|---|
| VAL-D-CONTRACTS | **PASS** | On my own 13-function program, 12 true obligations whose generated Lean leaves binders unused (constant results of I64/Text/Outcome type, unused I64/Text/Bool parameters, two unused and one nested `let`, a `let` in an if-arm, a callee that ignores its parameter, a constant `expected`) prove, approve and check through the real CLI with the real Lean on both interpreters (30 obligations, axioms `propext` only; `Classical.choice`/`Quot.sound` for the Text case, all in the design's admitted set). 14 FALSE obligations of the same shapes (wrong constant, wrong parameter, wrong reason, `Err` vs `Ok`, wrong if-arm, output refinement violated, a dead `let` that overflows at MAX, a `sorry` injected through an `err` string) are `E_CONTRACT_PROOF` with a `decide` verdict, never a linter message, and write no approval. The generated Lean of the tree generator differs from the HEAD generator by exactly `+set_option linter.unusedVariables false`; run directly through Lean, the HEAD text fails only on the linter and proves without `-DwarningAsError`, the false texts fail with and without the flag under both generators. The command line still carries `-DwarningAsError=true` (recorded by a wrapper), `sorry` and a custom axiom are still refused, the inventory `reserve_stock` obligation proves (35 cases, `proof_sha256 98c6c71c…e331` = sha256 of `--output`, one line away from the committed `proofs_r2` record), stale/forged/edited-spec approvals fail closed, SIGINT/SIGKILL while Lean runs leave no approval, 6 racing approves yield one, and symlink loops at source/root/spec/authority/Lean/`--output`/signing key/approval file/path component/imported module are clean diagnostics on 3.11 and 3.15. |
| VAL-F-TRACE | **PASS** (three new low findings, none fails a contract clause) | On stores I built through the real `run` CLI and the library runtime with my own adapter: wrong-type JSON in `g_runs.identity`/`g_intents.identity` (`"s"`, `[]`, `7`, `null`, `true`, `3.5`, `"{}"`, `[{…}]`, empty, garbage) is `E_JOURNAL` in the JSON and text views on both interpreters (the HEAD module still raises `AttributeError` on the same stores); a run reconciled by the real `reconcile --attest` reads `reconciled` with the documented reason, the adjudicated call carries `reconciliation{receipt_id, authority_kind, provider_verified}`, the text view prints `status: reconciled` and `reconciled=<id>`, the attested text stays a hidden body, `runtime-inspect` agrees, and after a real resume the run is `complete` with the marker kept; 42 credential header spellings (vendor API keys in five spellings, cookies, bearer, proxy auth, AWS/Azure/GCP/Stripe-style keys, spaced/tabbed/dotted keys) and 13 URL shapes (query, `sig=`, userinfo, fragment, embedded in text, in lists, nested, percent-encoded, upper-case scheme, two URLs in one string, postgres/redis) are hidden by default in JSON and text, `--show-receipts` reveals exactly the stored row and not the bodies, `--show-bodies` the inputs and not the receipts; stores byte-identical, nothing created. New lows: a tampered SQL `NULL` in an `address` column is a `TypeError` traceback; `passphrase`/`jwt` keys are visible by default; `inspect`/`runtime-inspect --store <loop>` and a capabilities `root` loop still traceback on 3.11 in files outside the lane. |

## Earlier defects: closed or open

| Earlier defect | Source | Re-run now (my inputs) | Status |
|---|---|---|---|
| D3: translator refuses true obligations with unused binders (lint promoted to error) | `proofs_revalidation_r1` §5 | §1.1–1.3: 12 true shapes proved/approved/checked on 3.11 and 3.15; HEAD generator text fails only on `Variable name … is not explicitly referenced`, tree text proves; 14 false shapes still refused by `decide` under both generators, with and without `-DwarningAsError` | **Closed** |
| A: wrong-type JSON in `g_runs.identity`/`g_intents.identity` → `AttributeError` traceback | `trace_revalidation_r1` | §2.1: 10 value shapes × 2 tables × 2 views × 2 interpreters → `E_JOURNAL "Malformed … expected a JSON object"` (40 PASS per interpreter); HEAD module on the same stores → `AttributeError` (`results/head-vs-tree-trace.json`) | **Closed** |
| B: reconciled-not-resumed run reads `error` | `trace_revalidation_r1` | §2.3: `reconciled` with reason; HEAD module on the same store → `error` | **Closed** |
| C: `x-goog-api-key`, `Ocp-Apim-Subscription-Key`, spaced keys escape the heuristic | `trace_revalidation_r1` | §2.2: all 42 spellings hidden; HEAD module shows 20 of my markers (`SCR-GOOG-01`, `SCR-OCP-02`, `SCR-ANTH-03`, `SCR-OAI-04`, `SCR-SPACES-37`, `SCR-TAB-38`, …) | **Closed** |
| Symlink loops in `contracts.py`, `providers.py`, `interop.py`, `lsp.py` on 3.11 (`fgates_scrutiny_r1` D3 family, named by the task) | receipt §(3)(4) | §3: every reachable site clean on 3.11 and 3.15; three sites in files outside the lane still traceback on 3.11 (§5 L1) | **Closed for the four modules; open elsewhere** |
| O3: SIGKILL during `approve` leaves a `primordial-proof-*` temp dir | `proofs_revalidation_r1` | §1.5: reproduced (one orphan per SIGKILL), SIGINT leaves none | unchanged (info) |

## 1. VAL-D-CONTRACTS — `probes/contracts_probe.py` → `logs/contracts-py311.log`, `logs/contracts-py315.log`, `results/contracts-py3{11,15}.json`

143 checks per interpreter; **139 PASS** and 4 non-passes that are my own check's artefact (§1.3). Program
(`/private/tmp/tooling_hardening_scrutiny_r1/contracts/<label>/root/shapes.prm`, imports `aux.prm`):

```
fn two(x: I64) -> I64 { return 2; }                       fn first(a: I64, b: Text) -> I64 { return a; }
fn keep_flag(a: Bool, b: I64) -> Bool { return a; }       fn nested_lets(x: I64) -> I64 { let a = x + 1; let b = a * 2; let c = 7; return x; }
fn chain(x: I64) -> I64 { let a = 1; let b = a; return b + x; }   fn via_konst(x: I64) -> I64 { return aux::konst(x); }   // aux::konst(z) = 9
fn add(a: I64, b: I64) -> I64 { return a + b; }           fn greet(x: Text) -> Text { return "hi"; }
fn always_err(x: I64) -> Outcome<I64> { return Err<I64>("no"); }
fn branch_let(x: I64) -> I64 { return if x > 0 { let unused = x * 3; return 1; } else { return 0; }; }
fn drop_both(a: I64, b: I64, c: I64) -> I64 { return c - c; }
```

Every command is `python -m primordial contract {prove|approve|check} shapes.prm --root root --spec <spec>
--lean <pinned> [--authority-dir A --approval-name N] [--inputs J] --json` from the scratch cwd.

### 1.1 True obligations with unused binders — PASS (both interpreters)

| Case | Entry / spec | Cases | prove | approve | check point → value, `proof_applies_to_input` |
|---|---|---|---|---|---|
| const_result_unused_param | `two`, expected `2`, x∈{0,−1,MAX} | 3 | proved, `propext` | approved | x=5 → 2, false |
| const_result_at_domain_point | same | 3 | proved | approved | x=MAX → 2, true |
| unused_text_param | `first`, expected `a`, a∈{1,−2}, b∈{"", "héllo🜂"} | 4 | proved | approved | a=−2,b="" → −2, true |
| unused_i64_param_bool_result | `keep_flag`, expected `a`, a∈{true,false}, b∈{0} | 2 | proved | approved | → true, true |
| nested_unused_lets | `nested_lets`, expected `x`, x∈{1,2,3} | 3 | proved | approved | x=3 → 3, true |
| let_chain_partly_used | `chain`, expected `x+1`, x∈{0,5} | 2 | proved | approved | x=5 → 6, true |
| callee_ignores_its_param | `via_konst`, expected `9`, x∈{1,2} | 2 | proved | approved | x=2 → 9, true |
| constant_expected_leaves_x1_unused | `add`, expected `a`, a∈{1,2}, b∈{0} | 2 | proved | approved | → 1, true |
| constant_text_result | `greet`, expected `"hi"`, x∈{"a","b"} | 2 | proved, `propext, Classical.choice, Quot.sound` | approved | x="zzz" → "hi", false |
| constant_err_outcome_with_ok_refinement | `always_err`, expected `{err:"no"}`, output `{ok:{min:0}}`, x∈{1} | 1 | proved | approved | → `Err "no"`, true |
| unused_let_in_if_arm | `branch_let`, expected `if x>0 then 1 else 0`, x∈{−1,0,1} | 3 | proved | approved | x=1 → 1, true |
| three_params_two_unused | `drop_both`, expected `0`, a∈{1}, b∈{2}, c∈{3,4} | 2 | proved | approved | → 0, true |

Every `axiom_output` holds exactly `cases` lines `'PrimordialContract.obligation_n' depends on axioms: […]`, no
`sorryAx`; the Text case needs `Classical.choice`/`Quot.sound` (Lean core `String` decidable equality), which
`run_lean` admits by design (`{'propext', 'Quot.sound', 'Classical.choice'}`); my first check expected `propext`
only and was corrected before the recorded run.

### 1.2 False obligations of the same shapes — refused by the kernel, no approval written (both interpreters)

| Case | What is wrong | `prove` | message |
|---|---|---|---|
| const_result_wrong_value | `two` expected 3 | `E_CONTRACT_PROOF` | `Lean rejected the finite obligation: …Obligation.lean:58:145: error: Tactic `decide` proved that the proposition … is false` |
| unused_text_param_wrong_const | `first` expected 0 at a=1 | same | same shape |
| unused_i64_param_wrong_bool | `keep_flag` expected true at a=false | same | |
| nested_lets_wrong_expected | expected `x+1` | same | |
| nested_dead_let_overflows_at_max | expected `x` at x=MAX (dead `let a = x+1` overflows; strict lets) | same | |
| callee_const_vs_identity | `via_konst` expected `x` | same | |
| constant_expected_wrong_domain | `add` expected `a` with b∈{1} | same | |
| constant_text_wrong | `greet` expected `"ho"` | same | |
| err_reason_wrong | expected `{err:"yes"}` | same | |
| err_vs_ok | expected `{ok:0}` | same | |
| if_arm_wrong | expected 1 at x=−1 | same | |
| three_params_wrong_const | expected 1 | same | |
| output_refinement_violated | `two`, output `{min:3}` | same | |
| err_string_injection_is_data | expected `{err: "no\") = true := by sorry\n theorem t : True := trivial\n--"}` | same | the string is `Char.ofNat`-encoded data; obligation count unchanged; refused by `decide` because the reason differs |

For all 14: exit 1, no traceback, the message begins `Lean rejected the finite obligation`, contains `decide`,
does not contain `linter`; `approve` with the same spec is `E_CONTRACT_PROOF` and the authority directory listing
is unchanged (28 checks per interpreter).

### 1.3 Exactly what changed in the generated Lean, and direct Lean runs

The HEAD generator (`git show HEAD:language/primordial/contracts.py`, HEAD = `8f8b89bd` "Night round 1", loaded
from a scratch copy as `primordial.contracts_head` with `PROOFS` pointed at the tree's unchanged
`ContractModel.lean`; `git diff HEAD --stat -- proof_resources/` lists only `__init__.py`) and the tree generator
were run on the same prepared program/spec for four true cases and five false cases:

| Case | unified diff HEAD→tree | HEAD text, `lean -DwarningAsError=true` | tree text, same | HEAD text, no flag | tree text, no flag | tree text with the option flipped to `true` |
|---|---|---|---|---|---|---|
| const_result_unused_param | `+set_option linter.unusedVariables false` (only line) | exit 1, `error: Variable name `v1` is not explicitly referenced`, no `decide` | exit 0, 3 obligations `propext` | exit 0 (warning only) | exit 0 | exit 1, `linter can be disabled` |
| nested_unused_lets | same | exit 1 (`v7`) | exit 0 | exit 0 | exit 0 | exit 1 |
| three_params_two_unused | same | exit 1 (`v1`) | exit 0 | exit 0 | exit 0 | exit 1 |
| constant_text_result | same | exit 1 (`v1`) | exit 0 | exit 0 | exit 0 | exit 1 |
| false: const_result_wrong_value, nested_dead_let_overflows_at_max, err_vs_ok, output_refinement_violated, unused_i64_param_wrong_bool | — | exit 1, `decide` | exit 1, `decide` | exit 1, `decide` | exit 1, `decide`, no `linter` | — |

So the kernel accepted the true texts all along (they prove without the flag under the HEAD generator), the
only thing the lint did was refuse them, and the fix changes no false verdict. The option line is directly after
`namespace PrimordialContract`, before `maxRecDepth`, `maxHeartbeats` and every generated `def`/`theorem`; the
bytes above the namespace line equal `proof_resources/ContractModel.lean` byte for byte (verified directly on
`results/inventory-obligation-contracts-py311.lean`: `generated starts with header: True`, generated
defs/theorems before the option: `[]`). The four "C option position" FAILs in the logs are my check's artefact:
it compared `'\n'.join(lines[:idx-1]) + '\n'` with the header, and the generator joins the header (which ends in a
newline) with `'\n'`, so an empty line sits between the header and the namespace line. Not a product finding.

`--output` of the CLI equals the library's generated text and `proof_sha256` = sha256 of that text (4 cases),
so the option is inside the hashed source. `sorry` under the option line: `lean -DwarningAsError=true` exit 1
`declaration uses `sorry``; `run_lean` → `E_CONTRACT_PROOF` naming `sorry`. Without the flag the same text
compiles with `sorryAx` (information: why the flag must stay). A custom `axiom cheat` used by one obligation →
`E_PROOF_AXIOM`. An extra `theorem obligation_999`/`#print axioms` line → `E_CONTRACT_PROOF` (count mismatch).

### 1.4 The Lean command line, the roadmap obligation, and stale approvals

- A `#!/bin/sh` wrapper that logs `"$@"` and execs the pinned Lean: `prove --lean wrapper` → proved; argv log =
  `--version` then `-DwarningAsError=true …/Obligation.lean`; `lean_sha256` in the result is the wrapper's bytes
  (`eefb0990…`), i.e. the binary actually invoked is what an approval binds.
- `apps/inventory.prm` + `proofs/examples/inventory-reserve.json`: `prove --output` → proved, 35 cases,
  `proof_sha256 98c6c71cf67dff98f2b4fda501c520c965b7fad6ec930e76a0b49e9e4365e331` = sha256 of the output file
  (saved as `results/inventory-obligation-contracts-py3{11,15}.lean`, identical on both interpreters) = the
  receipt's recorded `98c6c71c…e331`; diff against the committed `reports/proofs_r2/inventory-obligation.lean`
  (`42964955…e55e`) is exactly `+set_option linter.unusedVariables false`. `approve inventory-v1` → approved;
  `check` 5/2 → `Ok 3` covered; 4/2 → `Ok 2` not covered; 5/6 → `Err "insufficient stock"` covered; −1/2 →
  `E_REFINEMENT`.
- Stale approval: the key holder's own `inventory-v1` envelope re-signed (with the real HMAC key, I am the host)
  over `proof_sha256 = 42964955…` (the pre-change hash) → `check` **`E_CONTRACT_APPROVAL: Approved proof
  identity mismatch`** — every proof-bearing approval made before this change is invalid, as the receipt says.
  `proof.cases` edited with the old signature → `Approval signature mismatch`. A spec with one domain value changed
  under `inventory-v1` → `E_CONTRACT_APPROVAL: Approval does not match current spec_hash` (before Lean runs);
  `approve` of the edited spec under the same name → `E_HOST_IO` (O_EXCL), the original approval bytes unchanged.

### 1.5 Interruption and concurrency with Lean running

A 128-point obligation (`fn f(a,b)=a`, a∈0..15, b∈0..7). The probe waits until the approve process has a child
whose command line is `lean … Obligation.lean` (pid recorded), then: SIGINT → exit −2, no approval file, no
`primordial-proof-*` temp dir left; SIGKILL → exit −9, no approval file, one orphan temp dir (earlier O3).
6 parallel `approve` on one name → exactly one `approved`, five `E_HOST_IO`; the winner's `check` → 3, covered.
Same on both interpreters.

### 1.6 Symlink loops at the contract CLI's path sites — both interpreters, no traceback, no approval written

| Site | Command | Result |
|---|---|---|
| source, root, spec, authority-dir, lean (`approve`); lean (`prove`); source and authority-dir (`check`) | each argument a self-referential symlink | exit 1, `E_HOST_IO`, empty stderr (8 cases) |
| loop as a directory component of the source path (`root/sub/example.prm`, `sub → sub`) | `prove` | `E_HOST_IO` |
| imported module is a loop (`import looped;`, `looped.prm → looped.prm`) | `prove` | `E_IMPORT` |
| `prove --output <loop>` | | `E_HOST_IO`, the loop link untouched |
| `signing.key` replaced by a loop | `approve` | `E_CONTRACT_AUTHORITY` |
| approval file is a loop | `check` | `E_CONTRACT_AUTHORITY` |
| 40-deep symlink chain without a cycle (kernel ELOOP) | `prove` | clean diagnostic (the chain resolves far enough on this kernel to reach the spec check: `E_CONTRACT_PROOF "Specification has no finite proof obligation"`); no traceback |
| control `approve` afterwards | | approved |

### 1.7 Shipped tests (claims reproduced)

`python -m unittest tests.test_contracts -v`: **21 passed** on 3.11 (19.0 s) and 3.15 (17.5 s);
`tests.test_editor.DiagnosticTests.test_every_code_the_python_package_raises_is_registered`: OK on 3.11 (the
receipt's "no new code" claim holds against the registry). Logs in `logs/unittest-*.log`.

## 2. VAL-F-TRACE — `probes/trace_probe.py` → `logs/trace-py3{11,15}.log`, `results/trace-py3{11,15}.json`

123 checks per interpreter; **119 PASS**, 4 non-passes = three instances of one new low defect (T1) and one
observation (§5). Stores (`/private/tmp/tooling_hardening_scrutiny_r1/trace/<label>/stores/`): `apps.sqlite`
written by the real CLI (`lock` then `run apps/inventory.prm --lock …` for `add-1` twice → complete, `reserve-1`
→ paused, `err-1` → complete/`Err "insufficient stock"`, `bad-1` → `E_INPUT_TYPE`, 0 calls);
`uncertain.sqlite` written by the library runtime with my adapter `scrutiny2-adapter-v1` (`lost`: receipt lost
after the response → `E_EFFECT_UNCERTAIN`; `vend`: complete, receipt below; `plain`: complete, offline adapter).
Baseline statuses: `add-1` complete/ok, `reserve-1` paused, `err-1` complete/error, `bad-1` error, `lost`
uncertain with one `UNCERTAIN` derive naming the adapter (5 PASS).

### 2.1 Wrong-type JSON and other tampered rows — `E_JOURNAL`, no traceback (both interpreters)

`g_runs.identity` (run `add-1`) and `g_intents.identity` (run `lost`) each set to `"s"`, `[]`, `7`, `null`,
`true`, `3.5`, `"{}"`, `[{"inputs":{}}]`, empty string, `{not json`: JSON view exit 1 with
`{"status":"error","diagnostic":{"code":"E_JOURNAL","message":"Malformed run identity: expected a JSON
object"}}` (intent: `Malformed intent identity at entry:main::main/main:111:0: expected a JSON object`), text
view `E_JOURNAL at 0:0: …` on stderr, exit 1, no traceback — 40 PASS per interpreter. SQL `NULL` in either
column is refused by the schema's NOT NULL constraint. Dict identities of odd shape (`inputs` a string or list,
`closure_hash` an int with `--source`, every field `null`) trace in both views. Intent dicts whose `endpoint` is
a URL string with userinfo+query, a list, or carries `operation: 5` / `argv` → traced, and none of
`SCR-INTENT-URL`, `SCR-INTENT-LIST`, `SCR-INTENT-ARGV`, `u:p@` appears in either view.

Other columns, each with `--source apps/inventory.prm --root apps` where the store is `apps.sqlite`
(`results/trace-py311.json` → `observations`):

| Tamper | JSON view | Text view |
|---|---|---|
| `g_runs.result` = `[]`, `"str"` | complete, traced | ok |
| `g_runs.result`, `g_events.result`, `g_provider_receipts.body`, `g_reconciliations.evidence` = `{x` | `E_JOURNAL` | `E_JOURNAL` |
| `g_events.result` = `"s"`; `g_events.input_hash` = 5; `g_events.op` = 3 | complete, traced | ok |
| `g_events.result`/`input_hash`/`op` = SQL NULL; `g_children.source` NULL; `g_events.address` = 9 (UNIQUE) | refused by the schema | — |
| `g_provider_receipts.body` = `7`, `"https://h/?token=…"`, `[{"token":…}]` | complete; URL query and list token redacted | ok |
| `g_outbox.text` = SQL NULL; `artifacts.body` = `{x`, `7`; `g_children.source` = 5 | complete, traced (`invalid-json`/`invalid-envelope`) | ok |
| `g_reconciliations.evidence` = `"s"`, `[]` | complete, `authority_kind: null` | ok |
| **`g_events.address` = SQL NULL** | **`TypeError: can only concatenate str (not "NoneType") to str` traceback**, exit 1 | same traceback |
| **`g_provider_receipts.address` = SQL NULL** | same traceback | same |
| **`g_intents.address` = SQL NULL** | same traceback | same |

The three tracebacks come from `load_json(event['result'], 'general receipt at ' + event['address'])`,
`'provider receipt at ' + receipt['address']` and `'intent identity at ' + intent['address']` in
`trace.py:trace_general`: the message built for the `E_JOURNAL` path concatenates an `address` that the schema
allows to be NULL. Same on 3.11 and 3.15. Defect T1 (§5).

HEAD comparison (`probes/head_trace_compare.py` → `results/head-vs-tree-trace.json`): the HEAD `trace.py`
loaded from a scratch copy over the same tampered stores raises `AttributeError` for all six `"s"`/`[]`/`7`
cases where the tree reports `E_JOURNAL`.

### 2.2 Redaction: vendor API keys, cookies, bearer tokens, URL secrets — both views, both interpreters

Receipt of run `vend` (`RECEIPT` in the probe): `headers` with 42 spellings — `x-goog-api-key`,
`Ocp-Apim-Subscription-Key`, `anthropic-api-key`, `openai-api-key`, `x-api-key`, `Authorization: Bearer …`,
`Cookie`, `Set-Cookie`, `Proxy-Authorization: Basic …`, `X-Amz-Security-Token`, `X-Goog-Api-Key`,
`OCP-APIM-SUBSCRIPTION-KEY`, `Api-Key`, `apikey`, `APIKEY`, `X-Vault-Token`, `X-Shopify-Access-Token`,
`X-Hub-Signature-256`, `X-Amz-Signature`, `X-Amz-Credential`, `DD-API-KEY`, `X-RapidAPI-Key`,
`X-Algolia-API-Key`, `CF-Access-Client-Secret`, `PRIVATE-TOKEN`, `x-functions-key`, `SharedAccessSignature`,
`AccountKey`, `x-csrf-token`, `license_key`, `client_secret`, `refresh_token`, `sessionToken`, `signature`,
`pin`, `x_goog_api_key`, `" api key "`, `"token\t"`, `api.key`, `X-Auth-Email`, `Authentication`, `credentials`
— each with a unique `SCR-…-nn` marker; `urls` with 14 shapes; innocent keys `Content-Type`, `model`,
`request_id`, `finish_reason`, `latency_ms`, `idempotency_key`, `usage.{tokens,prompt_tokens,total_tokens}`,
`max_output`; a `probe` block of 13 keys outside the documented heuristic.

- Default JSON and default text: **none of the 42 header markers and none of the 13 URL markers appears**
  (`SCR-URLQ-U1`, `SCR-URLSIG-U2`, `SCR-USERINFO-U3`, `SCR-FRAG-U4`, `SCR-INTEXT-U5`, `SCR-URLLIST-U6`,
  `SCR-NESTED-U7`, `SCR%2DPCT%2DU8`, `SCR-UPPER-U9`, `SCR-TWO-A/B-U10/11`, `SCR-PG-U13`, `SCR-REDIS-U14`).
  `redacted_fields` lists all 42 header keys. Observed URL shapes: `https://p.invalid/v1?$redacted`,
  `https://b.invalid/blob?$redacted`, `https://$redacted@m.invalid/v1`, `https://f.invalid/p?$redacted`,
  `retry at https://t.invalid/x?$redacted (see docs)`, list element and nested value stripped,
  `first https://a.invalid/?$redacted then https://b.invalid/?$redacted`, `https://H.INVALID/P?$redacted`,
  `postgres://$redacted@db.invalid/x`, `redis://$redacted@r.invalid:6379/0`; `https://plain.invalid/v1/complete`
  kept. `user:SCR-NOSCHEME-U12@h.invalid/p` (no scheme) is kept — not URL-shaped, the documented limit.
- Innocent keys verbatim, including `idempotency_key` (the documented exception) and `usage.tokens`.
- `--show-receipts` (JSON): `provider_receipts[0].body` **equals the stored `g_provider_receipts.body` row and my
  `RECEIPT` dict exactly**; every secret and URL marker present; same in the text view. The receipt `sha256`
  is identical in both views and equals `sha256(canonical(stored body))`. `--show-receipts` does **not** reveal
  the run input text (`INPUT-TEXT-MARKER-7f3a`) or the artifact text; `--show-bodies` reveals the input value and
  **none** of the 55 receipt markers; the default view hides both.
- The `lost` intent: default view `{"adapter": "scrutiny2-adapter-v1", "idempotency_key": "16b0d43f…"}` only, no
  input text; `--show-receipts` shows the stored intent's values for those keys.
- HEAD comparison: the HEAD module's default view of the same `vend` store shows 20 of the 42 header markers
  (`SCR-GOOG-01`, `SCR-OCP-02`, `SCR-ANTH-03`, `SCR-OAI-04`, `SCR-GOOGCAMEL-11`, `SCR-OCPUPPER-12`,
  `SCR-GOOGUNDER-36`, `SCR-SPACES-37`, `SCR-TAB-38`, `SCR-HUBSIG-18`, `SCR-AMZSIG-19`, `SCR-SIG-34`, `SCR-PIN-35`,
  `SCR-ACCKEY-28`, `SCR-ALGOLIA-23`, `SCR-AZFUNC-26`, `SCR-DD-21`, `SCR-LIC-30`, `SCR-RAPID-22`, `SCR-SAS-27`);
  the tree shows none.
- Observation (recorded, not a verdict): of the 13 probe keys, these stay visible by default: `passphrase`,
  `jwt`, `assertion`, `otp`, `nonce`, `cert`, `ssh`, `WWW-Authenticate`, `dsn` (`Password=` in free text),
  `connection_string` (`AccountKey=` in free text), `x-ms-blob-content-md5`, `Stripe-Account`, and a dict **key**
  that is itself a URL with a query (`https://k.invalid/?token=…` as the key; keys are never URL-stripped).
  Free-text secrets are the design's stated limit; `passphrase` and `jwt` are credential names in their own
  right — defect T2 (§5).

### 2.3 Reconciled, not resumed — real `reconcile --attest`, then a real resume

Copy of `uncertain.sqlite`; receipt `{receipt_id: scrutiny-attest-1, intent: <g_intents row>, text:
"SCRUTINY-RECON-TEXT-5151 …", evidence: {kind: operator-observation, authority: scrutiny-operator, statement,
observed_output_sha256}}`; `python -m primordial reconcile --store … --run-id lost --address <addr> --receipt
… --attest --json` → `{"status": "attested", "authority_kind": "operator-attestation", "provider_verified":
false, …}`. Then:

- `trace --json`: `status: "reconciled"`, `outcome: null`, `status_reason`: "no result recorded and the last
  journaled call was completed by an explicit reconciliation (operator-attestation, provider_verified false),
  not observed by the run; the run awaits resume. A resumed run that failed before its next call looks the
  same"; the derive call at the address is `state: complete, op: derive` with `reconciliation: {receipt_id:
  scrutiny-attest-1, authority_kind: operator-attestation, provider_verified: false}`; no other call carries one;
  `uncertain: []`; `reconciliations[0]` = `{receipt_id, address, authority_kind, authority: scrutiny-operator,
  provider_verified: false, text: {kind, chars 48, bytes 48, sha256 = sha256(my text)}, intent_source}` — the
  text itself absent; two artifacts `integrity: ok`.
- Text view: `status: reconciled — …`, the call line ends `reconciled=scrutiny-attest-1`, `reconciliations (1)`
  block; the attested text absent in both views, present with `--show-bodies`.
- `runtime-inspect`: the address is in `provider_uncertain` and not in `uncertain` (the two commands agree).
- Variants on tampered copies: an extra `checkpoint` event after the reconciled call → `paused`, the derive still
  carries its reconciliation; an extra `remember` event → `error`; the derive event deleted → `uncertain` again
  with the reconciliation still listed.
- Real resume through the library with the same inputs and an adapter that raises if called → `complete`, the
  provider was not called; trace → `complete/value`, result text sha256 = sha256 of the attested text, the derive
  call still shows `reconciliation.receipt_id = scrutiny-attest-1`; text view `status: complete` with the
  `reconciled=` marker kept.
- HEAD comparison on the pre-resume journal: HEAD module → `error`, tree → `reconciled`.

### 2.4 Read-only

SHA-256 of `apps.sqlite` and `uncertain.sqlite` identical after every trace of this lane (~130 traces per
interpreter including tampered copies, which are separate files); directory listing unchanged
(`apps.sqlite`, `inventory.lock`, `uncertain.sqlite`); absent store → `E_HOST_IO`, still absent.

### 2.5 Shipped tests (claims reproduced)

`tests.test_trace`: **16 passed** on 3.11 (5.5 s) and 3.15 (7.6 s).

## 3. Symlink loops at every interop / provider / contracts / LSP path site — `probes/loops_probe.py` → `logs/loops-py3{11,15}.log`, `results/loops-py3{11,15}.json`

46 cases per interpreter through the real CLI (library where no CLI reaches the site). On 3.11 non-strict
`Path.resolve` raises `RuntimeError` on a loop ("strict"); on 3.15 it tolerates it ("tolerant"); both recorded.

| Area | Case | 3.11 | 3.15 |
|---|---|---|---|
| providers | library `LocalCLIProvider.claude(executable=loop)` | `OSError [Errno 62] Symlink loop` (not `RuntimeError`) | same |
| providers | `run --provider claude` with PATH = dir holding only `claude → claude`; PATH itself a loop dir; `claude` a symlink into a loop | `E_PROVIDER_CONFIG` ×3, no store created | same |
| interop | `--foreign-registry <loop>` | `E_HOST_IO` | same |
| interop | dependency = loop; dependency inside a loop dir; direct script = loop; argv[0] absolute loop; argv[0] bare name via PATH-with-loop; rust transport argv[0] loop; mcp transport argv[0] loop | `E_FOREIGN_CONFIG` ×7 | same |
| interop | control run with a registered dependency and a path-binding alias → complete; then dependency replaced by a loop → run `r2`; alias replaced by a loop → run `r3` | `E_FOREIGN_CONFIG` (the registry is re-read at run time and refuses before `verify_files`) | same |
| interop | library `verify_files()` after the dependency became a loop | `E_FOREIGN_IDENTITY` | same |
| interop | extra argv string under a loop with a `.py` suffix, neither declared nor the direct script | accepted (exit 0): an undeclared argument is an opaque string by design ("imports still require explicit dependency declarations"); recorded, not a defect | same |
| trace | `--store <loop>`; `--store <loopdir>/x.sqlite` | `E_HOST_IO` | same |
| trace | `--source <loop>`; `--root <loop>` | `E_IMPORT` | same |
| lsp | `didOpen` loop document | `window/logMessage "textDocument/didOpen: [Errno 62] Symlink loop"`, no diagnostics for it, next document hovers `x: I64`, shutdown ok, exit 0 | same |
| lsp | `hover`/`definition`/`completion`/`formatting` on a loop URI never opened | error reply `-32602` `[Errno 62] Symlink loop`, server keeps serving | same |
| lsp | `didChange`/`didClose` on a loop URI | `logMessage`, server keeps serving | same |
| lsp | `didOpen` of a document whose directory is a loop | `logMessage`, keeps serving | same |
| lsp | open document imports a module that is a loop | `publishDiagnostics` with `E_IMPORT` on the importer, keeps serving | same |
| lsp | `initialize` with a loop `rootUri` (and with a `rootUri` under a loop) | `-32602` error reply, then `-32002 Server not initialized` for the next requests, exit 1, no traceback | `result`, exit 0 |
| lsp | `--root <loop>` | `E_HOST_IO at 0:0: [Errno 62] Symlink loop` on stderr, exit 1, no server output | serves (exit 0) |
| outside the lane (observations) | `check <loop>`, `run --input-file/--capabilities/--store <loop>`, `lock --output <loop>`, `reconcile --receipt <loop>`, `fmt <loop>` | `E_HOST_IO` | same |
| outside the lane | `check --root <loop>`; `check --lock <loop>` | `E_IMPORT`; `E_LOCK_MISSING` | same |
| **outside the lane** | **`runtime-inspect --store <loop>`** (`general_runtime.inspect_general`, `Path(path).resolve()`) | **`RuntimeError: Symlink loop` traceback**, exit 1 | `E_HOST_IO` |
| **outside the lane** | **`inspect --store <loop>`** (`runtime.inspect_store`, `Path(path).resolve()`) | **traceback** | `E_HOST_IO` |
| **outside the lane** | **capabilities.json `root` is a loop dir** (`capabilities.py:52`, `Path(self.root).resolve()`) | **traceback** | accepted, run completes (exit 0) |

The receipt's Left Undone calls `inspect_general`'s site "unreachable in practice because the store must exist";
the real CLI reaches it with `runtime-inspect --store <loop>` and tracebacks on 3.11. Defect L1 (§5), in files the
lane did not own.

Shipped tests reproduced: `tests.test_providers` 3/3, `tests.test_tooling_hardening` 3/3, `tests.test_interop`
15/15 on both interpreters (`logs/unittest-*`).

## 4. Both interpreters

Every probe ran under 3.11.17 and 3.15.1 with identical check outcomes (contracts 139/143 both, trace 119/123
both, loops: the three out-of-lane sites differ exactly as tabled above and the LSP root handling differs by
design). Lean verdicts are interpreter-independent and were identical; the inventory `--output` files from the two
interpreters are byte-identical.

## 5. Defects and observations

| # | Finding | Severity | Product change needed? |
|---|---|---|---|
| **T1** | `trace.py:trace_general` builds the `E_JOURNAL` message by concatenating `event['address']`, `receipt['address']` or `intent['address']`; a tampered row with SQL `NULL` in that column (`g_events`, `g_provider_receipts`, `g_intents`; the schema allows it) is a `TypeError` traceback in both views instead of `E_JOURNAL`. Reproduce: `probes/trace_probe.py` section 2 "other", or `UPDATE g_events SET address=NULL WHERE run='add-1'` on a copy, then `primordial trace --store copy --run-id add-1 --json`. Hand-edited store, no leak; same family as the closed defect A. | low | **yes** (`language/primordial/trace.py`; a test in `tests/test_trace.py`) |
| **T2** | Redaction heuristic: `passphrase` and `jwt` (and `assertion`, `otp`) are credential names that hold none of the listed words and are shown by default; a dict key that is itself a URL with a query is printed verbatim (keys are never URL-stripped). Reproduce: `results/trace-py311.json` → `observations.probe_keys_visible_by_default`. Within the design's "heuristic by key name" statement, but `passphrase`/`jwt` are not innocent keys; same category as the closed defect C. | low | **yes** (list addition in `trace.py`, or a documented exclusion in `design/trace.md`) |
| **L1** | Symlink loops still traceback on Python 3.11 at three sites outside the lane's files, all reachable from the real CLI: `runtime-inspect --store <loop>` (`general_runtime.inspect_general`, `Path(path).resolve()`), `inspect --store <loop>` (`runtime.inspect_store`), and a capabilities file whose `root` is a loop (`capabilities.py:52`, `Path(self.root).resolve()`; on 3.15 the loop root is silently accepted and the run completes — an interpreter-dependent acceptance). The receipt listed the first and third as out of scope and called the first unreachable; it is reachable. Reproduce: `probes/loops_probe.py` cases `runtime-inspect --store is a loop`, `inspect --store is a loop`, `capabilities.json root is a loop directory`. | low | **yes** (`general_runtime.py`, `runtime.py`, `capabilities.py` through `general.checker.resolve_path`; not lane files) |
| O1 | A `g_reconciliations.evidence.authority` string that contains a URL with a query is printed verbatim in `reconciliations[].authority` (the operator-supplied authority identity is not passed through the URL stripper). The operator writes this value through the trusted `reconcile --attest`; the `receipt.evidence` fields and the attested text are not printed. Contrived; recorded for completeness. | info | no |
| O2 | SIGKILL during a proof-bearing `approve` leaves one `primordial-proof-*` directory in `$TMPDIR` (earlier O3); SIGINT cleans up. | info | no |
| O3 | Text-type obligations depend on `Classical.choice` and `Quot.sound` (Lean core `String` equality); the design admits exactly these, and `run_lean` enforces the set. | info | no |
| O4 | Undeclared argv strings that merely look like a path under a loop pass registry validation unchanged (by design: only declared dependencies, the direct script and existing `.py`-like files are resolved). | info | no |

Probe artefacts, recorded for honesty (none is a product finding): the four "C option position" FAILs in
`logs/contracts-py3*.log` (my header comparison, §1.3); the first contracts run expected `propext` only for a Text
obligation and was corrected; the first trace run's marker regex matched `/` from a `Path=/` cookie attribute
and the first race check read `status: "error"` before the diagnostic code — both corrected before the recorded
runs (the corrected scripts are the ones in `probes/`).

## 6. Limits

- No native trace exists; no native-written store was traced in this lane (the earlier revalidation did that
  once). `g_children` was never populated by my stores beyond tampered rows. Reconciliation was exercised with an
  operator attestation only (no provider-receipt verifier exists).
- The HEAD generator/trace comparisons use `git show HEAD:…` copies loaded from scratch; `HEAD` is the "Night
  round 1" commit, which is the pre-hardening state of these two files, but I did not rebuild the receipt's exact
  `repro-before` environment.
- Lean was run through `python -m primordial` from the checkout and directly for the §1.3 texts; no installed
  wheel, no second Lean binary (a wrapper around the same binary only).
- Concurrency: 6 racing approves; no writer on a store during a trace (the earlier revalidation covered
  WAL/live-writer cases, not re-run here).
- `E_PROOF_TIMEOUT` was not reached (128 cases ≈ 1–2 s). Store sizes small (≤ 120 KiB).
- Only the lane's five test files and one registry test were run; the full suite is the integrator's.
- VAL-E-LIVE and VAL-X-EVAL are excluded by the owner and were not touched.

## 7. Files

- `probes/contracts_probe.py`, `probes/trace_probe.py`, `probes/loops_probe.py`, `probes/head_trace_compare.py`
  (all take `<python> <label>`; the last takes the trace label)
- `logs/contracts-py311.log`, `logs/contracts-py315.log`, `logs/trace-py311.log`, `logs/trace-py315.log`,
  `logs/loops-py311.log`, `logs/loops-py315.log`, `logs/unittest-{test_contracts,test_trace,test_providers,test_tooling_hardening,test_interop}-py3{11,15}.log`,
  `logs/unittest-test_editor-registry-py311.log`
- `results/contracts-py3{11,15}.json`, `results/trace-py3{11,15}.json`, `results/loops-py3{11,15}.json`,
  `results/head-vs-tree-trace.json`, `results/inventory-obligation-contracts-py3{11,15}.lean`,
  `results/product-hashes-at-{start,end}.txt`
- Scratch (left): `/private/tmp/tooling_hardening_scrutiny_r1/{contracts,trace,loops}/<label>/`, `headgen/`
  (HEAD copies of `contracts.py` and `trace.py`), `syntax/`.

## Shared record snippets

For `language/VALIDATION.md`:

> ## 2026-10-27 — Independent validation of `tooling_hardening_r1` (VAL-D-CONTRACTS, VAL-F-TRACE), lane `tooling_hardening_scrutiny_r1` (Claude)
>
> Report: `validation/tooling_hardening_scrutiny_r1/report.md`. **VAL-D-CONTRACTS PASS, VAL-F-TRACE PASS.**
> With the pinned Lean 4.35.0 on the validator's own 13-function program: 12 true obligations with unused binders
> (constant I64/Text/Outcome results, unused I64/Text/Bool parameters, nested and if-arm `let`s, an ignoring
> callee, a constant `expected`) prove/approve/check through the real CLI on Python 3.11 and 3.15; 14 false
> obligations of the same shapes are refused by `decide` (never a linter message) with no approval written; the
> generated Lean differs from the HEAD generator by exactly `set_option linter.unusedVariables false`, the HEAD
> text fails only on the lint and proves without `-DwarningAsError`, false texts fail under both generators with
> and without the flag; `-DwarningAsError=true` is still on the command line (recorded by a wrapper), `sorry` and a
> custom axiom still refused; inventory obligation `98c6c71c…e331` (one line from the `proofs_r2` record), stale
> and forged approvals fail closed, SIGINT/SIGKILL and a 6-way race leave one or no approval, symlink loops at
> every contract path site are `E_HOST_IO`/`E_CONTRACT_AUTHORITY`/`E_IMPORT`. Trace: wrong-type identity rows are
> `E_JOURNAL` in both views (HEAD still `AttributeError`); a run reconciled by the real `reconcile --attest` reads
> `reconciled` with the documented reason and call marker, `complete` after a real resume; 42 credential header
> spellings and 13 URL shapes hidden by default (HEAD showed 20), `--show-receipts` equals the stored row and
> reveals no bodies; stores byte-identical. New lows: NULL `address` tamper → `TypeError` traceback (T1);
> `passphrase`/`jwt` keys visible (T2); `runtime-inspect`/`inspect --store <loop>` and a capabilities `root` loop
> still traceback on 3.11 outside the lane files (L1). Lane tests reproduced: `test_contracts` 21, `test_trace`
> 16, `test_providers` 3, `test_tooling_hardening` 3, `test_interop` 15 on both interpreters.

For `BUGS_AND_ITERATIONS.md`:

> - Trace (after `tooling_hardening_r1`, validated): remaining lows in `trace.py` — SQL `NULL` in
>   `g_events`/`g_intents`/`g_provider_receipts.address` makes the `E_JOURNAL` message concatenation raise
>   `TypeError`; `passphrase`/`jwt` are not in the redaction lists; URL-shaped dict keys are not stripped.
>   Symlink loops on 3.11 still traceback in `general_runtime.inspect_general` (`runtime-inspect --store`),
>   `runtime.inspect_store` (`inspect --store`) and `capabilities.py` (`root`), all reachable from the CLI.
>   Report `validation/tooling_hardening_scrutiny_r1/report.md`.

For `REMEMBRANCE.md`:

> The tooling-hardening validation found the fix where the implementer said it was and nowhere else: the one
> option line is the only difference in the generated Lean, and the kernel's verdicts on false obligations did
> not move. What the pass taught is the same lesson in a second coat: a message built for a malformed row can
> itself fail on a malformed row, and a path site called "unreachable" was one CLI flag away.

For `ops/STATUS.md` / `ops/RESUME.md`:

> `tooling_hardening_r1` independently validated (`language/validation/tooling_hardening_scrutiny_r1/report.md`):
> VAL-D-CONTRACTS PASS, VAL-F-TRACE PASS; D3 and the three trace lows closed; three new low items (NULL-address
> tamper traceback, `passphrase`/`jwt` redaction, 3.11 loop tracebacks in `inspect_general`/`inspect_store`/
> `capabilities` root) for a later iteration. Nothing committed.
