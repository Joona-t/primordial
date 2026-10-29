# Independent revalidation, round 3: lane `tooling_hardening_revalidation_r3` — VAL-F-TRACE and VAL-D-CONTRACTS after `reports/tooling_hardening_r1_repair_3.md` (receipt reconstructed by the integrator)

Validator: Claude (independent, product read-only), 2026-10-29, branch `claude/primordial-language-continue`,
checkout `~/Documents/primordial`, HEAD `510e7db` ("Night round 2"), working tree clean of product changes before
and after (the only untracked paths are this lane's directory and the four sibling `*_revalidation_r3/` directories of
the validators running beside me; `git status --short` recorded at the end). macOS arm64. Interpreters:
`~/.local/bin/python3.11` (3.11.17, SQLite 3.53.1) and the project `.venv/bin/python` (**3.15.2** today, SQLite
3.54.1; the 2026-10-29 records say 3.15.1 — the venv interpreter moved a patch level since integration). Every probe
ran under both; the PASS/FAIL lines are identical except where noted. Pinned Lean 4.35.0 at
`/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean` (sha256
`d1d9c26a539f54fe839d2aa7760bf1ac1dd76a30b26e2c9684bebf2900038fcf`, `Lean (version 4.35.0, commit eb6cafb7…)`), run by
me for every proof claim (`lean_sha256` in every prove result equals that hash). `PRIMORDIAL_CARGO_TARGET_DIR=
/private/tmp/primordial-native-readiness/target` exported for every command; nothing in this lane built Rust. No paid
API, no network, no live provider, no `PRIMORDIAL_LIVE_TRIAL`, no full suite, no git write of any kind (no commit, add,
stash, checkout or restore). Disk free 19 GiB at start, 17 GiB at the end; scratch 15 MB under
`/private/tmp/tooling_hardening_revalidation_r3/` (left in place).

Read as claims, not evidence: `reports/tooling_hardening_r1_repair_3.md` (written by the integrator from the dead
agent's evidence directory `reports/tooling_hardening_r1_repair_3/`), the agent's `repro.py` and its logs, the
round-3 note in `design/trace.md`, and the earlier verdicts `validation/tooling_hardening_revalidation_r2` (B2),
`_r1` (B1), `tooling_hardening_scrutiny_r1` (T1, T2, L1). Nothing from their logs is cited as evidence below; every
observation is from this session. Product hashes at start and end are identical (`results/product-hashes-at-start.txt`,
`results/product-hashes-at-end.txt`: `trace.py` `43557c86…31af`, `tests/test_trace.py` `7c3161a0…6f0c`,
`contracts.py` `1798ad77…236d` and `tests/test_contracts.py` `139aa7ee…8dfc` — the last two byte-identical to what
the round-1 scrutiny, revalidation 1 and revalidation 2 exercised, so no repair round touched the VAL-D-CONTRACTS
code; `ContractModel.lean` `647477e1…77bf`). My probes (`probes/`) are new programs for this round: new legacy and
general tampers (including NULL into NOT NULL columns through a `PRAGMA writable_schema` rewrite, which no earlier
round used), a new 58-marker receipt and a new foreign intent, a new eleven-function contract program with new
shapes, and a dedicated interruption probe.

## Verdict

| Target | Verdict | One-line reason |
|---|---|---|
| VAL-F-TRACE | **PASS** (B2 closed; two new lows B3, B4 and the carried low O3 open, product change needed for each) | Repair 3 holds exactly as the reconstructed receipt describes it: 22 step-column tampers (text, empty text, REAL, BLOB, negative, I64 MIN, NULL through a schema rewrite; in `steps`, `effects` and `outbox`) and 13 `effects.state` tampers (BLOB, number, NULL, six texts outside the set, past the CHECK by `PRAGMA ignore_check_constraints` and by schema rewrite) are `E_JOURNAL` with the receipt's two messages in all four views (`--json`, text, `--json --source`, text `--source`) on both interpreters; values SQLite's affinity coerces to an int (`'3'`, `' 2'`, `-0.0`, `7.0`) are traced as controls. B1/T1 re-confirmed on new shapes, including NULL in every NOT NULL text column of both schemas. 58 credential markers in 30 header spellings, 14 passphrase/jwt/assertion/otp spellings, URL values and four URL-shaped keys hidden by default, `--show-receipts` equal to the stored row. New: with `--source`, a legacy run holding **more step receipts than the program declares** is an `IndexError` traceback (`trace.py:624`, B3); `artifacts.body` **NULL** (only reachable past NOT NULL by a schema rewrite) is a `TypeError` traceback in both schemas (`trace.py:308`, B4); `pass_phrase`/`passPhrase`/`PassPhrase`/`pass-phrase` stay visible by default (O3, carried). Hand-edited stores, no leak, no wrong status, no write. |
| VAL-D-CONTRACTS | **PASS** | Code byte-identical to the validated version; re-exercised on a new eleven-function program (plus an imported helper): 10 true obligations of new shapes (unary minus under an `if`, a nested clamp, `&&`/`||`/`!` written in the spec language as nested ifs, an imported call feeding a let chain, an `Outcome` with a guard, Text selection on a Bool with length refinements, a three-input `!=` chain, a let-threaded sum) prove with the real pinned Lean (73 obligations, every `#print axioms` line `[propext]` except the Text case's three standard foundations), approve under a host authority outside the root and check with values I computed, including `proof_applies_to_input` false outside the domain; 16 false obligations of the same shapes (wrong constants, swapped bounds, wrong branch constants, overflow at MIN/MAX, a violated `ok` refinement, a violated Text output refinement, a wrong `Err` text, a Lean-injection `Err` text) are `E_CONTRACT_PROOF` by `decide` with no `--output` file and no approval; wrong implementation (callee, whitespace), another closure, changed contract (domain, term, whitespace), rewritten payload, zeroed signature, cross-authority copy, self-approval from inside the root, an ancestor authority and six bad approval names refused; input refinement, wrong-typed, non-finite, oversize and malformed inputs and nine malformed specs are structured diagnostics; the roadmap inventory obligation proves to `proof_sha256 98c6c71c…e331` byte-identical on both interpreters and equal to the round-2 value; `E_PROOF_TOOL` without `--lean` and for a 4.34.0 impostor; direct Lean on a saved obligation accepts it and refuses the `by sorry` and the made-false variants; SIGINT during `approve` 6/6 clean per interpreter. |

## Earlier defects: closed or open

| Earlier defect | Source | Re-run now (my inputs, both interpreters) | Status |
|---|---|---|---|
| **B2**: legacy `steps.step`/`effects.step`/`outbox.step` text, REAL, BLOB → `TypeError` in `calls.sort`/`program.steps[…]`; `effects.state` BLOB past its CHECK → `TypeError` in JSON serialization, `effect=b'\x00'` in text | `tooling_hardening_revalidation_r2` §2.3 | §1.1: 22 step tampers × 4 views → `E_JOURNAL "Malformed <step receipt|effect|outbox entry>: step is not a non-negative integer"`, JSON views with empty stderr, text views with empty stdout; §1.2: 13 state tampers × 4 views → `"… state is not text"` / `"… state is not pending or complete"`; the untampered fixture and the coerced controls still trace `paused` | **Closed** |
| B1: BLOB in general text columns → traceback | `tooling_hardening_revalidation_r1` | §1.4: BLOB spellings of valid text (`'checkpoint'`, `'null'`, `{}`) and invalid UTF-8 in `g_runs.identity/result`, `g_events.op`, `g_intents.identity`, `g_provider_receipts.body` → `E_JOURNAL … is not text` both views; general `artifacts.body` BLOB referenced from `g_outbox` → `not-text` verdict | **Closed** (re-confirmed) |
| T1: SQL NULL in nullable key columns → traceback | `tooling_hardening_scrutiny_r1` | `probes/t1_nullable_keys_r3.py`: 7 nullable-key NULLs (`g_events/g_intents/g_provider_receipts/g_reconciliations/g_outbox.address`, `g_outbox.artifact`, `g_children.id`) → `E_JOURNAL` both views (`logs/t1-py3{11,15}.log`); plus §1.3/§1.4: NULL written into **NOT NULL** columns through a `writable_schema` rewrite (legacy `runs.*`, `steps.result`, `outbox.*`, `effects.state`, every step column; general `g_runs.identity`, `g_events.op/input_hash/result`, `g_intents.identity`, `g_provider_receipts.body`, `g_reconciliations.receipt_id/evidence`, `g_outbox.text`, `g_children.source/state`) → `E_JOURNAL` | **Closed** (re-confirmed, widened) |
| T2: `passphrase`/`jwt`/`assertion`/`otp` visible; URL-shaped key printed verbatim | `tooling_hardening_scrutiny_r1` | §1.6: `passphrase`, `Passphrase`, `jwt`, `JWT`, `jwt_token`, `id_jwt`, `assertion`, `client_assertion`, `saml_assertion`, `clientAssertion`, `otp`, `OTP`, `otp_code` → `{"$redacted"}`; four URL-shaped keys (query, userinfo, fragment, `wss://` query) printed stripped | **Closed** for the listed spellings; the split spellings of `passphrase` are O3 below |
| L1: symlink-loop tracebacks at store/root sites | `tooling_hardening_scrutiny_r1` | not re-run this round (no change to those paths since r2's 69-site PASS; `trace.py` still routes through `resolve_path`, diff §0) | not re-tested |
| D3: translator refuses true obligations with unused binders | `proofs_revalidation_r1` | §2.1: the ten new true shapes, several with unused binders (`clamp`'s untaken branches, `text_pick`'s unused `t` when `f` is false), prove; `set_option linter.unusedVariables false` present once in every saved obligation | **Closed** (re-confirmed) |
| O2 (info): SIGKILL during `approve` leaves a temp dir and an orphaned `lean` | `tooling_hardening_scrutiny_r1`, r2 | §2.7: SIGKILL 3/3 per interpreter → one `primordial-proof-*` dir left, `lean` child still `R` after 0.5 s (killed by the probe), no approval written; SIGINT 6/6 clean | **Confirmed, info** |
| O3 (info): `pass phrase`/`passPhrase` visible by default | `tooling_hardening_revalidation_r1` | §1.6: `pass_phrase`, `pass-phrase`, `passPhrase`, `PassPhrase`, `pass phrase` visible in both views by default; `passphrase`/`Passphrase` hidden. Cause in `trace.py:normalize_key`/`sensitive_key`: the camelCase split and separator folding turn every spelling into `pass_phrase`, whose parts `pass`/`phrase` are in no list and whose squashed form `passphrase` is not in `COMPOUND_WORDS` (which exists for exactly this case: `apikey`, `accesstoken`, …) | **Open, low** (§4) |
| O4 (info): URL-shaped key equal to its stripped form gets a `#` suffix | `tooling_hardening_revalidation_r1` | not re-run | not re-tested |
| O6 (info): `trace` does not consult `store_meta.semantics` | `tooling_hardening_revalidation_r2` | not re-run (owner design question) | unchanged |

## 0. The reconstructed receipt against the actual diff

`git diff 8f8b89b 510e7db -- language/primordial/trace.py language/tests/test_trace.py` (the whole night's change to
the two files; repairs 1–3 were never committed separately). Everything in the `trace.py` hunk set is attributable to
a receipt: the SPDX line (`spdx_headers_r1`), `resolve_path` import and `no_live_wal_index` (`durable_policy_r1`
repair 3, W1), `load_json(expect)`, `require_text`, `describe_artifact` `not-text`, the reconciliation rows and
`reconciled` status (`tooling_hardening_r1` and its repairs 1–2), the redaction rework (`COMPOUND_WORDS`,
`VISIBLE_KEYS`, `URL_ANY`, `strip_url`, URL-shaped keys; repair 1), and — the round-3 part — `require_step` (lines
154–163 of the tree) and the `trace_legacy` block (lines 543–556) that calls `require_text('run', …)`,
`require_step`/`require_text` on `steps`, `effect_rows` and `outbox`, and checks `state in ('pending','complete')`.
The reconstructed receipt's description of that part is exact: the function name, the two messages, "no new
diagnostic code" (`E_JOURNAL` reused; the registry test passes, §3), and the test
`test_legacy_step_columns_and_effect_state_are_e_journal_not_tracebacks` (`tests/test_trace.py:752–806`: ten
tampers, the validator's six cases first, three views each, an `assertRaises(sqlite3.IntegrityError)` for the
un-bypassed CHECK, `assert_unchanged()` at the end). `design/trace.md` carries the round-3 note at line 333. Nothing in
the diff goes beyond what the receipts describe; nothing the receipt describes is missing from the diff.

What I could not reproduce from git: the receipt's "test red against the pre-fix product (`failures=10`)" refers to a
tree state between two uncommitted repairs. I rebuilt that state by mutation instead (§3): a copy of the package with
the three `require_step` calls and the state block removed makes the new test fail 10/10 subtests on both
interpreters, quoting the `TypeError` tracebacks the receipt names. The agent's `repro.py` was read, not rerun; my
probes cover its ten cases and 25 more.

## 1. VAL-F-TRACE — `probes/trace_probe_r3.py` → `logs/trace-py3{11,15}.log`, `results/trace-py3{11,15}.json`; `probes/trace_followup_r3.py` → `logs/trace-followup-py3{11,15}.log`; `probes/t1_nullable_keys_r3.py` → `logs/t1-py3{11,15}.log`

135 checks per interpreter in the main probe, 119 PASS, 16 non-PASS lines, identical on 3.11 and 3.15 (the two
logs differ only in the exit code of a trace killed after 50 ms: 3.11 had already finished, 3.15 died on the
signal). The 16 are resolved in the follow-up probe (21 checks): 7 were my expectation mistakes (SQLite coercions
and a wrong message prefix, §1.1–1.2, §1.4), 2 are B3, 4 are B4, 3 are O3. The follow-up itself has two FAIL lines by
construction: one inverted label (the "control" that records the schema rewrite *did* admit NULL, as intended) and the
`PassPhrase` spelling, which extends O3 to PascalCase. All mistakes are retained in the recorded logs.

Stores (`/private/tmp/tooling_hardening_revalidation_r3/trace/<label>/stores/`): `apps.sqlite` written by the real
CLI (`lock`, then `run apps/inventory.prm --lock …`: `add-1` twice → complete, 5 events; `reserve-1` → paused, 5
events; no `artifacts` row, no receipt, no intent — the inventory app writes none, so receipt/intent rows below are
my inserts and say so); `legacy.sqlite` = a copy of `tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite`
(4 receipts for 8 declared steps, one `complete` effect at step 1). Baseline: `add-1` complete, `reserve-1` paused,
`remembrance` paused, with `--source examples/remembrance.prm` matched, `total_steps 8`. Every tamper is one or two
statements on a fresh copy with `rowcount ≥ 1` asserted; "schema rewrite" means `PRAGMA writable_schema=ON; UPDATE
sqlite_master SET sql=…` dropping `NOT NULL`/`CHECK`, after which a second connection accepts the NULL. The four
legacy views are `--json`, text, `--json --source <prm>`, text `--source <prm>`; "E_JOURNAL ×4" means exit 1 in all,
the exact message, empty stderr in JSON views, empty stdout in text views, no traceback anywhere.

### 1.1 B2 — the three legacy INTEGER step columns (both interpreters)

| # | Column | Stored value (typeof) | Result |
|---|---|---|---|
| B2[0]–[2], [7]–[8] | `steps.step` | `'x'`, `''`, `'2x'` (text); `X''`, `X'33'` (blob) | `E_JOURNAL "Malformed step receipt: step is not a non-negative integer"` ×4 |
| B2[4], [6] | `steps.step` | `0.5`, `1e300` (real) | same ×4 |
| B2[9]–[10] | `steps.step` | `-2`, `-9223372036854775808` | same ×4 |
| B2[11] | `steps.step` | NULL (schema rewrite) | same ×4 |
| B2[12]–[16] | `effects.step` | `'one'`, `1.25`, `X'01'`, `-1`, NULL (rewrite) | `"Malformed effect: step …"` ×4 |
| B2[17]–[21] | `outbox.step` | `'five'`, `5.5`, `X'05'`, `-5`, NULL (rewrite) | `"Malformed outbox entry: step …"` ×4 |
| B2[3], [5] (my mistake) | `steps.step` | `' 2'` → stored integer 2; `-0.0` → stored integer 0 | traced `paused`, exit 0 ×4: SQLite's INTEGER affinity coerced both; recorded as controls in the follow-up (C1) |

Controls: `steps.step = '3'` → integer 3, traced `paused` ×4; `effects.step = 7.0` → integer 7, `complete` effect at
an unreceipted step → traced, no call carries an effect; `steps.step = 9223372036854775807` → traced ×4, with
`--source` the call has no source site and the run is `paused` (observation: a non-negative int beyond the declared
steps is accepted by the rule; the `--source` mapping guards `step < len(program.steps)`).

### 1.2 B2 — `effects.state` past its CHECK (both interpreters)

An ordinary `UPDATE effects SET state='done'` is refused by SQLite (`CHECK constraint failed`, store bytes unchanged);
behind `PRAGMA ignore_check_constraints=ON` or after a schema rewrite:

| Stored | Result ×4 views |
|---|---|
| `X'00'`, `X'636f6d706c657465'` (BLOB spelling `complete`), `X''` | `E_JOURNAL "Malformed effect: state is not text"` |
| NULL (schema rewrite) | `"… state is not text"` |
| `'done'`, `''`, `'PENDING'`, `'complete '`, `'pending\n'`, `'pendingcomplete'`, `'done'` by rewrite instead of the pragma | `"Malformed effect: state is not pending or complete"` |
| `7`, `1.5` (my mistake: TEXT affinity stores `'7'`, `'1.5'`) | `"… state is not pending or complete"` (correct; I had predicted "not text") |

Control: `state='pending', step=4` (runtime shape, unreceipted) → `uncertain` ×4.

### 1.3 B2-adjacent — counts the step rule does not bound (both interpreters) → **B3**

| Tamper (copy of the fixture) | `--json`, text | `--json --source`, text `--source` |
|---|---|---|
| 5 extra receipts at steps 4–8 (9 receipts, 8 declared) | traced `paused`, exit 0 | **`IndexError: tuple index out of range`** traceback, exit 1 — `trace.py:624` `elif steps and program.steps[len(steps) - 1].op == 'checkpoint'` |
| 10 receipts | same | same traceback |
| exactly 8 receipts (= declared) | traced | `complete` (the last declared step is `return`), exit 0 |
| step 1 deleted (a gap) | traced ×4, no traceback | |
| receipt at declared step 7 with 4–6 missing | traced ×4; with `--source` status `error` ("receipts stop before the declared return and not at a checkpoint") | |

The status logic indexes `program.steps` by the receipt **count**, not by the receipt indices the step rule just
checked; a count beyond the declared steps is unreachable for a store the runtime wrote and a traceback for a
tampered one. Same family as B2, low, product change needed (§4).

### 1.4 B1/T1 family — NULL and BLOB in every text column, both schemas (both interpreters)

- Legacy (LT[0]–[8], ×4 views): `runs.source_hash/version/adapter` NULL (rewrite), `runs.adapter` `X'ff'`,
  `steps.result` NULL (rewrite) and `X'ff'`, `outbox.artifact` NULL, `outbox.text` NULL and `X'7b7d'` →
  `E_JOURNAL "Malformed <run|step receipt|outbox entry>: <column> is not text"`.
- Legacy `artifacts.body`: `X'00'` → `integrity not-text, bytes 1`, exit 0 ×4; `7` → `invalid-envelope`, exit 0 ×4;
  **NULL (rewrite) → `TypeError: object of type 'NoneType' has no len()` traceback ×4, `trace.py:308`
  `item.update(integrity='not-text', bytes=len(row['body']))`** (B4).
- General (G[0]–[15], JSON + text): NULL through the rewrite in `g_runs.identity`, `g_events.op/input_hash/result`,
  `g_intents.identity`, `g_provider_receipts.body`, `g_reconciliations.receipt_id/evidence`, `g_outbox.text`,
  `g_children.source/state`; BLOBs `X'ff'`, `X'636865636b706f696e74'` (`checkpoint`), `X'6e756c6c'` (`null`),
  `X'7b7d'` → `E_JOURNAL "Malformed <row>: <column> is not text"` in both views. General `artifacts.body` referenced
  from a `g_outbox` row: `X'0001'` → `not-text, bytes 2`, exit 0; **NULL (rewrite) → the same `TypeError`
  traceback in both views** (B4 is in the shared `describe_artifact`, so both schemas). A valid envelope whose text
  does not hash to its id → `hash-mismatch` verdict (recorded).
- Wrong-type JSON in text columns (GJ[0]–[5]): `g_runs.identity` `[]`, `"s"` → `E_JOURNAL "Malformed run identity:
  expected a JSON object"`, `nul` → `"Malformed run identity"`; `g_intents.identity` `[1]` → `"… expected a JSON
  object"`, `{` → `"Malformed intent identity at <address>"`; `g_events.result` `{` → `"Malformed general receipt
  at <address>"` (my probe predicted the message without "at": the code and the absence of a traceback are as
  expected). All exit 1, both views.
- Nullable-key NULLs (T1, `probes/t1_nullable_keys_r3.py`): 7/7 `E_JOURNAL` both views, both interpreters.

### 1.5 Schema-level tampers (both interpreters)

General store relabelled `user_version=1` → `E_HOST_IO "no such table: runs"` (JSON and text, exit 1, no traceback);
legacy relabelled `user_version=2` → `E_HOST_IO "no such table: g_runs"`; `user_version=0` → `E_STORE_SCHEMA`;
`effects` table dropped → `E_HOST_IO`; `steps.step` renamed → `E_HOST_IO`; `steps` recreated with **TEXT** affinity
(every step now text `'0'`–`'3'`) → `E_JOURNAL "Malformed step receipt: step is not a non-negative integer"` (the
new rule catches a whole-column affinity change, not only a row).

### 1.6 T2 — redaction, both views, both interpreters

Receipt inserted for `add-1` at its second event address (58 markers `R3-<tag>-<10 hex>`, 57 secret + the visible
`idempotency_key`): `headers` with 30 spellings (`x-goog-api-key`, `X-Goog-Api-Key`, `ocp-apim-subscription-key`,
`Anthropic-Api-Key`, `OpenAI-Api-Key`, `x-api-key`, `X_API_KEY`, `ApiKey`, `api.key`, `API KEY`, `apikey`,
`Authorization: Bearer`, `AUTHORIZATION: Basic`, `Proxy-Authorization`, `Cookie`, `Set-Cookie`,
`X-Amz-Security-Token`, `X-Vault-Token`, `X-Auth-Token`, `x-subscription-key`, `X-Signature`, `X-Hub-Signature`,
`Client-Secret`, `x-access-token`, `session-token`, `Private-Key`, `Secret-Key`, `x-refresh-token`, `id-token`,
`PIN`); 14 passphrase/jwt/assertion/otp spellings plus `pass_phrase`; URL values (`url` query, `endpoint` fragment,
`mirror` userinfo, a `links` list, `note` with an embedded `https://…?token=` and an embedded `ftp://u:…@`), a plain
URL; four URL-shaped keys (query, userinfo, fragment, `wss://` query); `totp` outside the heuristic.

- Default JSON and default text: **56 of the 57 secret markers absent**; all 30 header keys `{"$redacted": key}`;
  the 14 listed-name spellings `{"$redacted"}`; `url` → `https://p.invalid/v1?$redacted`, `endpoint` →
  `https://p.invalid/v2?$redacted`, `mirror` → `https://$redacted@m.invalid/v1`, `links[0]` stripped and
  `links[1]` kept, `note` → `see https://t.invalid/x?$redacted and ftp://$redacted@f.invalid/ for details`,
  `plain_url` kept; the four URL-shaped keys print as `https://k.invalid/?$redacted`, `https://$redacted@h.invalid/p`,
  `https://frag.invalid/p?$redacted`, `wss://sock.invalid/ws?$redacted`; `idempotency_key` visible;
  `redacted_fields` carries no marker and names the `:key` forms. **The one visible marker is `pass_phrase`** (O3),
  identical in both views and with `--show-bodies` (which otherwise reveals no receipt marker).
- `--show-receipts` (JSON): `provider_receipts[0].body` **equals the inserted dict**, no `redacted_fields`; the text
  view shows the markers.
- Key-spelling matrix (follow-up): visible = `pass_phrase`, `pass-phrase`, `passPhrase`, `PassPhrase`, `pass phrase`,
  `totp`; hidden = `passphrase`, `Passphrase`, `otp`, `one_time_password`, `jwt`, `json_web_token`, `assertion`,
  `client_assertion`.
- Foreign intent inserted for the paused `reserve-1` (`kind: foreign`, `operation: call`, endpoint with `url?api_key=`,
  headers `Authorization`/`x-goog-api-key`/`Cookie`/`otp`/`passphrase`, `argv`, `env`, `cwd`, `files`, `jwt`,
  `client_assertion`; 13 markers): run `uncertain` in both views, **0 of 13 markers** by default; endpoint shows
  `name`/`transport`/`timeout_ms`, `url` stripped, every header and `argv`/`env`/`cwd`/`files`/`jwt`/`client_assertion`
  `{"$redacted"}`. `--show-receipts`: the endpoint equals the stored descriptor byte-for-byte. Observation: the
  intent view projects `adapter`, `endpoint`, `idempotency_key`, `kind` (my `operation` key is not shown) — a
  projection, not a leak.

### 1.7 Concurrency, interruption, read-only (both interpreters)

A second connection holding `BEGIN IMMEDIATE` with an uncommitted `g_runs` insert: `add-1` traced `complete` at once,
the uncommitted run `E_RUN_MISSING`; bytes unchanged after rollback. 8 concurrent `trace --json --source` of the
legacy store: all exit 0, identical JSON, empty stderr. A trace killed with SIGTERM and with SIGKILL 50 ms in: store
bytes and directory listing unchanged (on 3.11 the trace had already completed; on 3.15 it died on the signal).
SHA-256 of `apps.sqlite` and `legacy.sqlite` unchanged after every trace of the lane (tampers are separate copies);
no `-wal`/`-shm`/`-journal` created; absent store → `E_HOST_IO`, still absent.

## 2. VAL-D-CONTRACTS — `probes/contracts_probe_r3.py` → `logs/contracts-py3{11,15}.log`, `results/contracts-py3{11,15}.json`; `probes/axioms_check_r3.py` → `logs/axioms-py3{11,15}.log`; `probes/interrupt_probe_r3.py` → `logs/interrupt-py3{11,15}.log`, `results/interrupt-py3{11,15}.json`

141 checks per interpreter; 3.11: 139 PASS, 3.15: 140 PASS. The non-PASS lines: one expectation mistake in both
(my probe read `axioms`; the result's field is `axiom_output`, re-checked by `axioms_check_r3.py`), and on 3.11 one
SIGINT run whose `lean` child was still in the process table at the instant after the parent died (re-run by the
dedicated probe: 6/6 clean per interpreter, §2.7). The two contracts logs differ only in the scratch label inside
Lean's file paths.

Program `/private/tmp/tooling_hardening_revalidation_r3/contracts/<label>/root/r3.prm` (imports `helper.prm`,
`helper::dbl(p) = p * 2`; `check` → 11 functions, closure `7fd7e8b0…3005`):

```
fn neg_abs(x: I64) -> I64 { return if x < 0 { return -x; } else { return x; }; }
fn clamp(x: I64, lo: I64, hi: I64) -> I64 { return if x < lo { return lo; } else { return if x > hi { return hi; } else { return x; }; }; }
fn both_pos(a: I64, b: I64) -> Bool { return a > 0 && b > 0; }
fn either_zero(a: I64, b: I64) -> Bool { return a == 0 || b == 0; }
fn not_eq(a: I64, b: I64) -> Bool { return !(a == b); }
fn twice_plus(x: I64) -> I64 { let d = helper::dbl(x); let e = d + 1; return e; }
fn guarded_mul(n: I64, d: I64) -> Outcome<I64> { return if d == 0 { return Err<I64>("zero"); } else { return Ok<I64>(n * d); }; }
fn text_pick(t: Text, f: Bool) -> Text { return if f { return t; } else { return "none"; }; }
fn ne_chain(a: I64, b: I64, c: I64) -> Bool { return a != b && b != c; }
fn sum3(a: I64, b: I64, c: I64) -> I64 { let s = a + b; return s + c; }
```

Every command is `python -m primordial contract {prove|approve|check} r3.prm --root root --spec <spec> --lean <pinned>
--json [--output F] [--authority-dir A --approval-name N] [--inputs J]`; `TMPDIR` points into the lane scratch.
`init-authority` created `authority/` (0700) with `signing.key` (0600) outside the root.

### 2.1 True obligations — prove, approve, check (both interpreters)

| Case | Entry, expected (spec language), domains | Cases | check point → value, `proof_applies_to_input` |
|---|---|---|---|
| neg_abs_unary_minus_under_if | `neg_abs`, `if lt(x,0) then sub(0,x) else x`, out `{min:0}`, x∈{−5,−1,0,1,7} | 5 | −5→5 ✓; 7→7 ✓; −100→100, **false** |
| clamp_nested_if | `clamp`, nested `if lt/gt`, x∈{−10,0,5,10,20}, lo∈{0}, hi∈{10} | 5 | 20→10; −10→0; 5→5, all true |
| and_as_nested_if | `both_pos`, `if gt(a,0) then gt(b,0) else false`, a∈{−1,0,1}, b∈{−1,0,2} | 9 | (1,2)→true; (1,0)→false; (−1,2)→false |
| or_as_nested_if | `either_zero`, `if eq(a,0) then true else eq(b,0)`, a∈{0,3,MIN}, b∈{0,4} | 6 | (3,4)→false; (0,4)→true; (MIN,0)→true |
| not_as_ne | `not_eq`, `ne(a,b)`, a∈{0,1,MAX}, b∈{0,1,MIN} | 9 | (1,1)→false; (MAX,MIN)→true |
| imported_call_then_let_chain | `twice_plus`, `add(mul(x,2),1)`, x∈{0,1,−3,100} | 4 | 100→201; −3→−5; 4→9, **false** |
| outcome_with_guard | `guarded_mul`, `if eq(d,0) then err "zero" else ok mul(n,d)`, out `{ok:{}}`, n∈{0,3,−2}, d∈{0,1,5} | 9 | (3,5)→Ok 15; (1,0)→Err zero, **false**; (−2,0)→Err zero |
| text_select_on_bool_with_lengths | `text_pick`, `if f then t else "none"`, t `{max_length:2}`, out `{max_length:4}`, t∈{"","a","🜂🜂"}, f∈{true,false} | 6 | ("a",false)→"none"; ("🜂🜂",true)→"🜂🜂"; ("b",true)→"b", **false** |
| ne_chain_three_inputs | `ne_chain`, `if ne(a,b) then ne(b,c) else false`, a,b,c∈{0,1} | 8 | (0,1,0)→true; (0,1,1)→false |
| let_threaded_sum | `sum3`, `add(add(a,b),c)`, a∈{0,1,−1}, b∈{0,2}, c∈{0,3} | 12 | (1,2,3)→6; (−1,0,0)→−1 |

Each `prove`: `proved`, `cases` as computed, `proof_sha256` = sha256 of the `--output` file, the file holds
`set_option linter.unusedVariables false` once and exactly `cases` `theorem obligation_` lines, no `sorry`;
`axiom_output` has exactly `cases` lines, each `depends on axioms: [propext]` — except the Text case, whose six lines
read `[propext, Classical.choice, Quot.sound]` (the three standard foundations `design/verification.md` permits;
recorded as O9). Each `approve` → `approved`, file written; each `check` → `contract_checked`, the value I computed,
`program_hash` = the `check` command's `closure_hash`. `proof_sha256` values identical on both interpreters.

### 2.2 False obligations of the same shapes — refused, no approval (both interpreters)

`neg_abs_identity_wrong_at_negatives` (expected `x`), `neg_abs_faults_at_min` (true shape, x∈{MIN}: `-MIN` faults),
`clamp_bounds_swapped`, `and_else_true`, `or_then_false`, `not_as_eq`, `imported_call_plus_two`,
`imported_call_overflows_at_max` (x∈{MAX}), `outcome_wrong_err_text` (`"Zero"`), `outcome_ok_add_instead_of_mul`,
`outcome_ok_refinement_violated` (`ok ≥ 1` at (0,5) → Ok 0), `text_output_refinement_violated` (`max_length 3` vs
`"none"`), `text_wrong_constant` (`"nil"`), `ne_chain_else_true`, `sum3_wrong_last_term`,
`lean_injection_in_err_text_is_data` (`Err` text `zero") = true := by sorry\ntheorem obligation_2 : True :=
trivial\n#print axioms obligation_2\n--`): all 16 → exit 1, `E_CONTRACT_PROOF`, message `Lean rejected the finite
obligation …` containing `decide` and not `linter`, no traceback, no `--output` file; `approve` of each →
`E_CONTRACT_PROOF`, authority listing unchanged (16 checks). Runtime agreement: `run --entry neg_abs x=MIN` →
`E_OVERFLOW`; `twice_plus x=MAX` → `E_OVERFLOW`; `guarded_mul (0,5)` → `Ok 0` (so the `ok ≥ 1` refinement, not the
value, refused that case).

### 2.3 Approval binding (both interpreters)

- Wrong implementation: `helper::dbl` → `p * 3` with the entry byte-identical → `check` `E_CONTRACT_APPROVAL
  "Approval does not match current program_hash"` before any proof or evaluation; a whitespace-only edit of the entry
  (`d  +  1`) → the same (formatting is identity); the same function texts with `helper.prm` reformatted → a different
  `closure_hash` and the same `program_hash` refusal (the binding is the closure).
- Changed contract: a domain value appended, the expected term re-ordered (`mul(2,x)`), whitespace-only → `spec_hash`
  mismatch each; `approve` of each under the approved name refused, approval bytes unchanged.
- Forged approvals (the document is `{payload, signature}`): payload `program_hash` rewritten to the other closure,
  signature kept → `Approval signature mismatch`; signature zeroed → the same; an approval of the same true contract
  signed by a second authority and copied in → the same.
- `init-authority` inside the root succeeds, `approve` from it → `E_CONTRACT_AUTHORITY`, nothing written; an
  authority dir that is an ancestor of the root → `E_CONTRACT_AUTHORITY`; approval names `../escape`, `a/b`,
  `<name>.json`, `""`, 65 chars, `ünï` → refused, nothing outside the authority, the approved file byte-identical
  after every refusal.

### 2.4 Boundary predicates and malformed inputs (both interpreters, no traceback)

`text_pick` check with `t="abc"` (`max_length 2`) → `E_REFINEMENT`; `t=5`, a missing `f`, `f="true"`, an extra
input → diagnostics. `neg_abs` check inputs `1e400`, `NaN`, `9223372036854775808`, `MIN` (the proof-backed value
faults), `[1]`, `{"x": 1` (truncated), `true` → diagnostics. Malformed specs at `prove`: `min > max`, 129 product
points, an empty domain, a duplicate domain value, an unknown op (`div`), an unknown input name, a missing parameter,
a 4097-char Text domain value, a recursive entry → structured `E_*` diagnostics, no proof.

### 2.5 The roadmap obligation (both interpreters)

`apps/inventory.prm` + `proofs/examples/inventory-reserve.json`: `prove --output` → `proved`, 35 cases, 35 axiom
lines `[propext]`, `proof_sha256 98c6c71cf67dff98f2b4fda501c520c965b7fad6ec930e76a0b49e9e4365e331` = sha256 of
the output (`results/inventory-obligation-py3{11,15}.lean`, byte-identical across interpreters) = the value the
round-2 report recorded. `approve inventory-r3` → approved; `check` 5/2 → `Ok 3` covered; 2/0 → `Err "quantity must
be positive"`; 1/2 → `Err "insufficient stock"`; 4/1 → `Ok 3` not covered (`proof_applies_to_input false`);
stock=−3 → `E_REFINEMENT`.

### 2.6 Tool identity and direct Lean (both interpreters)

`prove` without `--lean` → `E_PROOF_TOOL`; a proof-bearing `check` without `--lean` → `E_PROOF_TOOL` (no silent
skip); a shell impostor reporting 4.34.0 → `E_PROOF_TOOL`; a missing Lean path → diagnostic. Direct pinned Lean
`-DwarningAsError=true` on the saved `imported_call_then_let_chain.lean`: exit 0, `propext` printed, no `sorry`; the
same text with one `by decide` → `by sorry`: exit ≠ 0, `sorry` named; the same text with `(V.int 201)` → `(V.int
202)`: exit ≠ 0 naming `decide`. The saved obligation begins with the byte-identical model (`def checked`, `binary`,
`unary`, `select`, `bind`, `both`, …) and carries the option line once.

### 2.7 Interruption (dedicated probe, both interpreters)

128-case `clamp` obligation (uninterrupted `prove` 2.0 s). The probe waits until `ps` lists a `lean … Obligation.lean`
child of the `approve` process, confirms it 50 ms later, then signals. **SIGINT 6/6 per interpreter**: exit −2
(`KeyboardInterrupt`), no approval file, no `primordial-proof-*` directory left, no `lean` process at once or after
0.5 s. **SIGKILL 3/3**: exit −9, no approval file, one temp directory left and the `lean` child still running
after 0.5 s (killed by the probe) — O2 confirmed as information (a killed process cannot clean up; nothing is
approved).

## 3. Shipped tests (claims reproduced; lane files only) — `logs/unittest-*.log`, `logs/mutant-new-test-*.log`

| File | 3.11.17 | 3.15.2 |
|---|---|---|
| `tests.test_trace` (20 tests; 19 earlier + the round-3 test) | 20 passed, 12.2 s | 20 passed, 17.5 s |
| `tests.test_tooling_hardening` | 5 passed | 5 passed |
| `tests.test_contracts` (pinned Lean, never skipped) | 21 passed, 29.2 s | 21 passed, 19.6 s |
| `tests.test_editor.DiagnosticTests.test_every_code_the_python_package_raises_is_registered` (the receipt claims no new code) | OK | not run |
| the round-3 test against a **mutant** package copy with the three `require_step` calls and the `state` block removed (7 lines; `/private/tmp/tooling_hardening_revalidation_r3/mutant/`) | `FAILED (failures=10)`, 10/10 subtests, 14 quoted tracebacks | `FAILED (failures=10)` |

The reconstructed receipt's "Ran 25 tests, OK" (test_trace + test_tooling_hardening) and "failures=10 against the
pre-fix product" are reproduced in substance (20 + 5; the mutant stands in for the unrecoverable pre-fix tree).

## 4. Defects and observations

| # | Finding | Severity | Product change needed? |
|---|---|---|---|
| **B3** (new) | `trace.py:624` (`trace_legacy` status logic): `program.steps[len(steps) - 1]` indexes the declared steps by the receipt **count**. A legacy run with more step receipts than the program declares (9 or 10 rows for the 8-step `remembrance.prm`) is an `IndexError: tuple index out of range` traceback with `--source`, in the JSON and text views, on both interpreters; without `--source` it traces. The per-row `require_step` rule (non-negative int) and the `--source` site guard (`step < len(program.steps)`) do not bound the count. Reproduce: copy the seed fixture, `INSERT INTO steps VALUES ('remembrance', N, '{"data":null,"type":"Unit"}')` for N in 4..8, `trace --store copy --run-id remembrance --source language/examples/remembrance.prm`. (`probes/trace_followup_r3.py` §2; `logs/trace-followup-py3{11,15}.log`.) | low (hand-edited legacy store, no leak, no wrong status, no write) | **yes** — refuse (`E_JOURNAL`, e.g. "more step receipts than declared steps") or report a `mismatch` status instead of indexing; a test |
| **B4** (new) | `trace.py:308` (`describe_artifact`): `bytes=len(row['body'])` for a non-`str` body assumes bytes; a NULL body (`artifacts.body` is `NOT NULL` in both schemas, so only reachable after a `PRAGMA writable_schema` rewrite or an engine that ignores the constraint) is `TypeError: object of type 'NoneType' has no len()` in all four legacy views and both general views, on both interpreters. Reproduce: rewrite `sqlite_master.sql` for `artifacts` without `NOT NULL`, `UPDATE artifacts SET body=NULL`, trace a run that references the artifact (the fixture's `remembrance`; or a `g_outbox` row for a general run). (`probes/trace_followup_r3.py` §3.) | low (requires a schema-level tamper; no leak, no write) | **yes** — a `not-text` (or `missing`) verdict for `None`, as the BLOB case already has; a test |
| **O3** (carried from `tooling_hardening_revalidation_r1`, re-measured) | `trace.py:normalize_key`/`sensitive_key`: `pass_phrase`, `pass-phrase`, `passPhrase`, `PassPhrase` and `pass phrase` all normalise to `pass_phrase`; neither part is in `REDACTED_PARTS`, and `COMPOUND_WORDS` — the list that exists for split spellings (`apikey`, `accesstoken`, `clientsecret`, …) — lacks `passphrase`, so the value prints verbatim by default in both views (1 of 57 secret markers in §1.6). `passphrase`/`Passphrase` are hidden. `design/trace.md` says credential names without a generic word "are listed outright" and handles split spellings through `COMPOUND_WORDS`; this is a gap in that stated mechanism rather than the documented free-text limit. | low | **yes** (one token in `COMPOUND_WORDS` and a test), unless the owner rules split spellings out of scope — then a sentence in `design/trace.md` |
| O2 | (earlier info, confirmed) SIGKILL during `approve` leaves one `primordial-proof-*` temp dir and a running `lean`; no approval is written; SIGINT is clean 6/6. | info | no |
| O9 | Text obligations' `#print axioms` lines read `[propext, Classical.choice, Quot.sound]` (String equality/length decidability); I64/Bool/Outcome obligations read `[propext]`. `design/verification.md` permits exactly these three. | info | no |
| O10 | `totp` and other names outside the documented lists stay visible by default (documented limit, as in r1's O3/r2's O5). The uncertain-intent view projects `adapter`, `endpoint`, `idempotency_key`, `kind`; other identity keys (`operation` in my descriptor) are not shown (a projection, not a leak). | info | no |
| O11 | A non-negative `steps.step` beyond the declared steps (e.g. I64 MAX) passes the step rule and traces without a source site; the run's status is then computed from the receipt count (B3's logic), here `paused`. Not a traceback; recorded because the rule accepts a value the mapping cannot place. | info | no (folds into B3's fix) |
| O12 | Environment drift: the project `.venv` interpreter reports 3.15.2 where the 2026-10-29 records say 3.15.1. All claims above are for 3.15.2. | info | no (record) |

Probe artefacts kept in the recorded logs: 7 expectation mistakes in `trace-py3*.log` (SQLite affinity coercions of
`' 2'`, `-0.0`, `7`, `1.5`; a message-prefix guess; two checks whose fail lines are O3 and the intent projection),
1 inverted control label and 1 widened-O3 line in `trace-followup-py3*.log`, the `axioms` field name in
`contracts-py3*.log`, and the 3.11 SIGINT line whose orphan check ran in the kill window. None changes a verdict.

## 5. Limits

- No native trace exists; no native-written store was traced. The inventory app writes no `artifacts`, receipts or
  intents, so every general receipt/intent/artifact row in §1.4–1.6 is my own `INSERT` (the trace cannot tell).
  Reconciliation (`reconcile --attest`, `reconciled` status) and the symlink-loop sites (L1) were not re-run this
  round; their code paths are unchanged since r2's PASS (hash of `trace.py` moved only by repair 3's diff, §0).
- NULL into `NOT NULL` columns needed `PRAGMA writable_schema`; this is a stronger tamper than the earlier rounds'
  and is what reaches B4. B3 needs only ordinary inserts.
- The pre-repair-3 tree cannot be rebuilt without `git stash` (forbidden); the receipt's before/after logs remain
  claims, and the mutant copy (§3) is my substitute evidence that the new test discriminates.
- Lean was run through `python -m primordial` from the checkout and directly for §2.6; one Lean binary (wrappers
  around it only); `E_PROOF_TIMEOUT` not reached; the Lean impostor that *proves* a false obligation (r2's O7) was
  not re-run. Concurrency on contracts: SIGINT/SIGKILL only (no racing approves this round).
- Only the lane test files, one registry test and the mutant run were executed; the full suite is the integrator's.
  VAL-E-LIVE and VAL-X-EVAL excluded by the owner, untouched. 3.15 is the project `.venv` interpreter (3.15.2), not
  a second machine. Four sibling validators ran in the same checkout during this session; none of them writes
  product, and my product hashes are unchanged start to end.

## 6. Files

- `probes/trace_probe_r3.py`, `probes/trace_followup_r3.py`, `probes/t1_nullable_keys_r3.py`,
  `probes/contracts_probe_r3.py`, `probes/axioms_check_r3.py`, `probes/interrupt_probe_r3.py` (each
  `<python> <label> […]`, run from the repository root with the lane's `PYTHONPATH`)
- `logs/trace-py3{11,15}.log`, `logs/trace-followup-py3{11,15}.log`, `logs/t1-py3{11,15}.log`,
  `logs/contracts-py3{11,15}.log`, `logs/axioms-py3{11,15}.log`, `logs/interrupt-py3{11,15}.log`,
  `logs/unittest-{test_trace,test_tooling_hardening,test_contracts}-py3{11,15}.log`,
  `logs/unittest-test_editor-registry-py311.log`, `logs/mutant-new-test-py3{11,15}.log`
- `results/trace-py3{11,15}.json`, `results/trace-followup-py3{11,15}.json`, `results/contracts-py3{11,15}.json`,
  `results/interrupt-py3{11,15}.json`, `results/inventory-obligation-py3{11,15}.lean`,
  `results/product-hashes-at-{start,end}.txt`
- Scratch (left): `/private/tmp/tooling_hardening_revalidation_r3/{trace,contracts}/<label>/`, `mutant/`,
  `stores/`, `*.stdout`.

## Shared record snippets

For `language/VALIDATION.md` (after the `tooling_hardening_r1` repair-3 row):

> ### Revalidation of `tooling_hardening_r1` repair 3 (lane `tooling_hardening_revalidation_r3`, Claude, 2026-10-29) — `validation/tooling_hardening_revalidation_r3/report.md`
>
> **VAL-F-TRACE PASS, VAL-D-CONTRACTS PASS.** The integrator-reconstructed receipt matches the diff of `trace.py` and
> `tests/test_trace.py` in `510e7db` exactly. B2 closed on the validator's own tampers on Python 3.11.17 and 3.15.2:
> 22 step-column values (text, empty, REAL, BLOB, negative, MIN, NULL through a `writable_schema` rewrite) and 13
> `effects.state` values (BLOB, number, NULL, six texts outside the set; past the CHECK by pragma and by schema
> rewrite) → `E_JOURNAL` in `--json`, text, `--json --source` and text `--source`; affinity-coerced values traced as
> controls; a TEXT-affinity `steps` table refused by the rule. B1/T1 re-confirmed including NULL in every NOT NULL text
> column of both schemas. 56/57 secret markers (30 header spellings, 13 listed-name spellings, URL values, four
> URL-shaped keys, a foreign intent's endpoint) hidden by default, `--show-receipts` equal to the stored row. New lows:
> **B3** `trace.py:624` `IndexError` when a legacy run holds more step receipts than the program declares (with
> `--source`); **B4** `trace.py:308` `TypeError` on an `artifacts.body` NULL written past NOT NULL (both schemas);
> **O3** (carried) `pass_phrase`/`passPhrase`/`PassPhrase`/`pass-phrase` visible by default (`COMPOUND_WORDS` lacks
> `passphrase`). Contracts code byte-identical to the validated version: 10 new true shapes (73 obligations) prove,
> approve and check with Lean 4.35.0; 16 false shapes refused by `decide`; binding, forgery, authority-placement,
> name and boundary refusals; inventory obligation `98c6c71c…e331` identical on both interpreters; SIGINT 6/6 clean,
> SIGKILL leaves a temp dir (O2). Lane tests: `test_trace` 20, `test_tooling_hardening` 5, `test_contracts` 21 on both
> interpreters; the round-3 test fails 10/10 against a mutant with the checks removed.

For `BUGS_AND_ITERATIONS.md`:

> - Trace (after `tooling_hardening_r1` repair 3, validated by `validation/tooling_hardening_revalidation_r3`): B2
>   closed. New lows, same family (tampered stores, no leak, no write), product change needed: **B3** — `trace_legacy`
>   computes the run status from `program.steps[len(steps) - 1]`; a legacy run with more step receipts than declared
>   steps is an `IndexError` traceback with `--source` (`trace.py:624`). **B4** — `describe_artifact` calls
>   `len(row['body'])` for a non-text body; a NULL body (NOT NULL bypassed by a schema rewrite) is a `TypeError`
>   traceback in both schemas (`trace.py:308`). **O3** (carried from revalidation r1) — split spellings of
>   `passphrase` (`pass_phrase`, `passPhrase`, `PassPhrase`, `pass-phrase`, `pass phrase`) are not redacted by
>   default; `COMPOUND_WORDS` lacks `passphrase`.

For `REMEMBRANCE.md`:

> The third revalidation found the third repair where its reconstructed receipt put it, line for line against the
> diff: the integer step keys have their sentence now, and the constraint that SQLite would set aside is read as
> bytes. What remains is one level up: the rule checks every row and the mapping guards every index, but the status
> is still computed from how many rows there are, and a count is a value too. And a body that is neither text nor
> bytes — a NULL where the schema promised none — found the one branch written for bytes alone.

For `ops/STATUS.md` / `ops/RESUME.md`:

> `tooling_hardening_r1` repair 3 independently revalidated (`language/validation/tooling_hardening_revalidation_r3/report.md`):
> VAL-D-CONTRACTS PASS, VAL-F-TRACE PASS; B2 closed on both interpreters; the reconstructed receipt verified against
> the committed diff. Three lows open for a later repair (B3 receipt-count `IndexError` with `--source`; B4
> `artifacts.body` NULL `TypeError`; O3 `pass_phrase` spellings visible) — the owner's three-repair-round policy for
> this lane is exhausted, so they are recorded as open with evidence. `.venv` Python is now 3.15.2. Nothing committed.
