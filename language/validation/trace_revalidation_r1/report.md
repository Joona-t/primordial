# Independent re-validation: lane `trace_revalidation_r1` — VAL-F-TRACE after `reports/trace_repair_1.md`

Validator: Claude (independent, product read-only), 2026-10-27, branch
`claude/primordial-language-continue`, macOS arm64, `~/.local/bin/python3.11` (3.11.17),
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`, Rust 1.99.1 (one
`primordial compile` for the native extension). No paid API, no network, no live provider test,
no full suite, no commit. Read as claims: `reports/trace_r1.md`, `reports/trace_repair_1.md`
and the earlier report `validation/trace_scrutiny_r1/report.md` (not modified). Product files
were not edited: `trace.py` `6308f8df…937d`, `trace_cli.py` `dc2c4123…02dc`,
`tests/test_trace.py` `1fe4aa81…4216` are identical at the start and end of this lane
(`results/product-hashes-at-start.txt`, `results/product-hashes-at-end.txt`); nothing under
`language/primordial`, `language/tests`, `language/reports` or `validation/trace_scrutiny_r1`
was written. Everything cited here was produced in this session; nothing from the earlier
lane's logs is cited as evidence. The earlier lane's probe scripts were copied into
`probes/` and reused after one fix each to `probe_trace.py` and `odd_inputs.py` (a `LANG`
definition that had been folded into a comment); no expectation was changed.

## Verdict

| Target | Verdict | One-line reason |
|---|---|---|
| VAL-F-TRACE | **PASS** | All three earlier defects are closed on my own freshly built stores: the uncertain foreign intent's `endpoint.argv`/`files` are `{"$redacted"}` by default with no token, interpreter, fixture, marker or home path anywhere in the JSON or text view; all seven credential markers of the receipt probe (`Cookie`, `api-key`, `bearer`, URL query, `Authorization`, `argv`, `env`) are hidden by default and all present under `--show-receipts`; WAL stores trace `ro-immutable` with no side file in writable and `0555` directories, `ro` beside a live writer, read uncheckpointed frames (reporting the `-shm` they create) and refuse cleanly when they cannot. Status derivation, one-run scoping, body hiding, source mapping (incl. refusal of edited sources), the legacy fixture and a native-written store all held again. New findings are low severity (tracebacks on wrong-type JSON in tampered rows; a reconciled-but-not-resumed run reads as `error`; some vendor API-key header names escape the key heuristic) and are listed under Defects. |

## Earlier defects: closed?

| Earlier defect (`trace_scrutiny_r1`) | Re-run now | Closed? |
|---|---|---|
| 1. Unreceipted foreign intent `endpoint` printed unredacted in default JSON (`argv` token, interpreter/fixture/marker absolute paths, `files` keyed by host paths) | `probes/revalidation_probes.py` section "Defect 1" on my fresh `foreign.sqlite` (`029c143a…63ed`): default JSON `calls[0].intent.endpoint` = `{"abi": "primordial-foreign-1", "argv": {"$redacted": "argv"}, "files": {"$redacted": "files"}, "max_output": 65536, "name": "foreign_echo", "params": ["Text"], "result": "Text", "revision": "scrutiny-v1", "scopes": {"foreign.call": "foreign_echo"}, "timeout": 10, "transport": "python"}`, `intent_redacted_fields == ["argv", "files"]`; the six markers (`ARGV-ENDPOINT-SECRET-3141`, `sys.executable`, its resolved path, the fixture path, the marker path, the home directory) are absent from the default JSON, the text view and `--show-bodies`; the token appears exactly once under `--show-receipts` with `argv` equal to the stored `g_intents` row, which still holds the token. Text view: `UNCERTAIN foreign_echo … endpoint=foreign_echo/python`. `visibility.receipts` now states that unreceipted intents are covered. Outputs: `results/d1-f-lost-*.out.txt`. | **Yes** |
| 2. Receipt redaction key allowlist missed `Cookie`, `api-key`, `bearer`, URL query | Section "Defect 2" on my fresh `uncertain.sqlite` (`4b68cea0…e323`): default body `{"api-key": {"$redacted"…}, "argv": …, "bearer": …, "env": …, "fixture": true, "headers": {"Authorization": …, "Cookie": …}, "url": "https://provider.invalid/v1?$redacted", "usage": {"tokens": 11}}`, `redacted_fields == ["Authorization", "Cookie", "api-key", "argv", "bearer", "env", "url:query"]`; none of `ARGV-SECRET-7731`, `ENV-SECRET-4410`, `URL-SECRET-9021`, `HDR-SECRET-5583`, `COOKIE-SECRET-6617`, `HYPHEN-SECRET-1188`, `BEARER-SECRET-2299`, `/Users/scrutiny-home`, `/opt/fake/provider` in the default JSON or text; all seven under `--show-receipts` with the body equal to the stored row and the same `sha256` (= `sha256(canonical(stored body))`) in both views. Outputs: `results/d2-ok-*.out.txt`. | **Yes** |
| 3. WAL-mode store grew `-shm`/`-wal` and failed `E_HOST_IO` in a `0555` directory | Section "Defect 3": (a) WAL copy, no side files, writable dir → exit 0, `mode: "ro-immutable"`, `journal: "wal"`, no `side_files_created`, status/run/calls/artifacts identical to the rollback trace, directory still `['apps.sqlite']`, SHA-256 unchanged, note discloses `immutable=1` and the unnoticed-writer race, text header `mode=ro-immutable`; (b) same inside a `chmod 0555` directory → exit 0, same, nothing created. Outputs: `results/d3a-*`, `results/d3b-*`. | **Yes** |

## What I built (fresh, in this session)

All stores under `/private/tmp/trace_revalidation_r1/stores/` (left in place), SHA-256 in
`results/store-hashes-before.txt`; identical in `results/store-hashes-after.txt` (after the
main probe script) and `results/store-hashes-final.txt` (after every probe in this report),
with directory listing and mtimes unchanged (04:22, no `-wal`/`-shm`/`-journal`).

| Store | How | Runs |
|---|---|---|
| `apps.sqlite` `dbe776a0…c2a5` | `probes/build_apps_store.sh`: 14 real `primordial run` CLI invocations of `apps/inventory.prm` and `apps/worker.prm` (`logs/build-apps-store.log`: 12 exit 0, `bad-1` → `E_INPUT_TYPE`, `enqueue-2` → `E_VERSION_CONFLICT`) | `add-1`, `reserve-1` (paused then complete), `err-1` (`Err "insufficient stock"`), `bad-1` (error, 0 calls), `pause-1` (paused), `read-1`, `enqueue-1` (paused), `worker-1`, `enqueue-2` (error after one call), `worker-2` (`Err E_MAILBOX_EMPTY`) |
| `uncertain.sqlite` `4b68cea0…e323` | `probes/build_uncertain_store.py`: own adapter `scrutiny-adapter-v1`, fault `after_response` so the receipt is lost → `E_EFFECT_UNCERTAIN`; two complete runs whose receipts carry argv/env/url-query/Authorization/Cookie/api-key/bearer markers (`logs/build-uncertain-store.log`) | `lost` (uncertain), `ok`, `ok2` |
| `foreign.sqlite` `029c143a…63ed` | `probes/build_foreign_store.py`: real python-transport foreign call via `tests/fixtures/interop/python_endpoint.py` with `--token=ARGV-ENDPOINT-SECRET-3141` in the endpoint argv; second run loses the observation after the endpoint answered (`logs/build-foreign-store.log`) | `f-ok` (complete), `f-lost` (uncertain foreign intent) |
| `legacy.sqlite` `bffc5f60…5380` | byte copy of `tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite` (same hash as the tracked fixture before and after) | `remembrance` (schema 1) |
| `leaky2.sqlite` (scratch) | `revalidation_probes.py`: own adapter `revalidation-leaky-v1`, receipt with 25 credential/host key spellings, 8 innocent keys, 9 probe keys, 8 URL shapes and a 71-deep nesting | `leaky` |
| `recon/uncertain.sqlite` (scratch) | copy of `uncertain.sqlite`; `reconcile()` of `lost` with an operator attestation, then a real resume | `lost` (attested, then complete) |
| `native/native.sqlite` `1cfa75b0…5b81` | `primordial compile language/apps/inventory.prm --root language/apps` (binary `94fbbfbf…b311`, `logs/native-compile-run1.log`), then 7 invocations of the native binary under `env -i PATH=/nonexistent HOME=/nonexistent` (`logs/native-store-build.log`: 6 exit 0, `bad-1` → `E_INPUT_TYPE`) | `add-1`, `reserve-1`, `err-1`, `bad-1`, `pause-1` |
| WAL / tampered copies (scratch) | `wal-a` … `wal-e`, `hot-journal`, `tampered/`, `tamper-types/` under `/private/tmp/trace_revalidation_r1/` | copies of the above |

## Evidence per contract item

Main harness (reused): `probes/probe_trace.py` → `logs/probe-trace-run1.log`,
`results/probe-results.json`: **222 PASS, 4 FAIL of 226**; the 4 are the harness artefacts
already identified in the earlier report (`"ok"` substring = `"integrity": "ok"` twice; a
v0.1 source against a general run exits 1 with a clean `E_PARSE`; `primordial inspect` is
schema-1 only). The three checks that recorded the earlier defects now pass. New probes:
`probes/revalidation_probes.py` → `logs/revalidation-probes-run2.log`,
`results/revalidation-results.json`: **86 PASS, 3 FAIL of 89**; the 3 are triaged below (two
wrong expectations of mine, one real low-severity finding). `probes/odd_inputs.py` →
`logs/odd-inputs-run1.log`, `results/odd/`. `probes/tamper_types.py` →
`logs/tamper-types-run1.log`, `results/tamper-types/`. `probes/native_compare.py` →
`logs/native-compare-run1.log`, `results/trace-native-*`, `results/trace-reference-*`.
One `results/*.out.txt` per CLI call (command, exit code, seconds, stdout, stderr).

### 1. Trace over success / error / pause / uncertain runs — PASS

- Harness: status and outcome derived by my own rule from `g_runs.result`, `g_events`,
  `g_intents` equal the trace for all 13 runs of `apps.sqlite` and `uncertain.sqlite` (16/16
  status checks); journaled ops and addresses equal `g_events` order; `add-1` →
  `Snapshot{stock 12, version 1}` and `read-1` → `stock 10, version 3` as predicted; text
  rendering exit 0 with the status line.
- Foreign: `f-ok` complete/value with one `foreign_echo` call; `f-lost` uncertain, 0
  journaled, 1 uncertain, op `foreign_echo`, intent redacted (above).
- Reconciliation path (never exercised before): `reconcile(lost)` with an operator
  attestation → `attested`; the trace then lists `reconciliations[0]` with
  `authority_kind operator-attestation`, `authority validator-operator`,
  `provider_verified false`, text hidden by default (sha256 only, shown with
  `--show-bodies`), `intent_source` among the referenced artifacts; the derive appears as a
  complete call with the attested artifact and `uncertain == []`. After a real resume the run
  is complete/value with the result text `sha256` equal to the attested text's digest. Text
  view prints `reconciliations (1) … operator-attestation/validator-operator`.
  **Observation:** between attestation and resume the status is `error` ("no result, no
  pending intent and the last journaled call is not a checkpoint") although the run is
  resumable; see defect B.
- Native: the five runs written by the freshly compiled binary trace as complete/ok,
  complete/ok, complete/error, error (0 calls), paused, and status, outcome, calls (index,
  state, op, address, input hash, result), run result, identity, uncertain list and artifact
  ids are `EQUAL` to the reference-runtime traces of the same inputs; `--source
  language/apps/inventory.prm --root language/apps` on native `pause-1` → `matched`, all five
  calls mapped (`state_version@inventory:39:18`, `state_get@41:19`, `state_version@42:19`,
  `state_put@32:17`, `checkpoint@33:15`). Native store hash unchanged.
- Tampered copies (harness): artifact body edited → `hash-mismatch`; row deleted → `missing`;
  malformed event/identity JSON → `E_JOURNAL`; `user_version 7` → `E_STORE_SCHEMA`;
  `g_outbox` dropped, empty file, non-SQLite bytes → clean diagnostic, exit 1; complete run
  with an inserted unreceipted intent → `complete` with the address in `uncertain`; legacy
  `pending` effect without a step → `uncertain`; legacy `user_version 3` → `E_STORE_SCHEMA`.
- **New (tamper_types.py):** rows that are valid JSON of the wrong type: `g_runs.result`
  as a string or number, `g_events.result` as a string, `g_provider_receipts.body` as a
  URL string or a list, `artifacts.body` as a string, legacy `steps.result` as a number or
  string, `g_intents.identity = {}` → all handled (status reported, URL query and list
  `token` still redacted, no leak, no traceback). But `g_runs.identity` as `[]` or `"s"` and
  `g_intents.identity` as `[]` or `"s"` → Python traceback (`AttributeError: 'str' object
  has no attribute 'get'`), exit 1, no diagnostic JSON. 4 of 13 cases. Defect A.

### 2. Read-only DB check — PASS

- Four stores byte-identical (SHA-256), same size and mtime, directory listing unchanged
  after every probe of this lane (~200 traces): `results/store-hashes-{before,after,final}.txt`.
- Nonexistent store, store in a nonexistent directory → `E_HOST_IO`, exit 1, nothing created
  (`results/ro-missing-*.out.txt`); directory as `--store` → `E_HOST_IO` (`results/odd/`).
- Unknown / injection-shaped (`nope' OR 1=1 --`) / Unicode / 5000-char run id →
  `E_RUN_MISSING`, no traceback.
- Harness: `0444` store in `0555` directory traced with no file created; symlink and
  URI-hostile paths traced without stray files; store held `EXCLUSIVE` → clean `E_HOST_IO`
  after the timeout; held `RESERVED` → still reads; 20 `SIGKILL`s at random points and 8
  concurrent traces → hashes and listing unchanged, identical outputs; after tracing `lost`
  a real retry still raises `E_EFFECT_UNCERTAIN` and `g_intents` rows are unchanged.
- WAL (defect 3 re-run plus new cases, `results/d3*`): (a)/(b) above; (c) a writer holding
  `BEGIN IMMEDIATE` with an uncommitted `ghost` run inserted → trace of `add-1` exit 0,
  `mode: "ro"`, no `side_files_created`, same calls; trace of `ghost` → `E_RUN_MISSING`
  (uncommitted rows invisible); listing and main file unchanged while the writer is open;
  (d) store + non-empty `-wal` (committed `walrun`, autocheckpoint off, 12 KiB of frames) and
  no `-shm`: writable → `walrun` is found (frames are read, not ignored), `mode: "ro"`,
  `side_files_created == ["apps.sqlite-shm"]`, note names it, main file unchanged;
  `chmod 0555` → exit 1, `E_HOST_IO` "has uncheckpointed frames in its -wal file and no WAL
  index can be created", nothing created; (e) stale `-shm` + empty `-wal`, no connection →
  `mode: "ro"`, same calls, no new file, store unchanged; (f) rollback store with a journal
  left by a `SIGKILL`ed writer mid-transaction: the leftover `apps.sqlite-journal` (12824 B)
  has a zeroed header (not hot), the trace reads `complete` for `add-1`, `mode ro`, and
  leaves the file and store bytes unchanged. A truly hot journal was not produced (limit).

### 3. Scoping: no other run's data — PASS

Harness: for each of the 13 runs the artifact id set equals the ids referenced by that
run's own rows; no other run id, none of `g_state`, `g_mailboxes`, `g_messages` appear; the
shared state key `warehouse` and the mailbox payload are absent from `worker-1`; `ok`'s
derived text absent from `lost`; `ok2`'s text absent from `ok`. The `ghost` and `walrun`
cases above also show no cross-run or uncommitted leakage.

### 4. Bodies and receipt fields hidden by default — PASS

- Bodies (harness): default views of `worker-1` carry no envelope/outbox/input values;
  artifacts carry `bytes`/`chars`/`text_sha256`/`integrity` only; inputs `keys`/`sha256`
  only; `--show-bodies` reveals exactly texts and inputs and not receipt secrets;
  `--show-receipts` reveals receipts and not bodies; both flags together reveal both
  (`results/odd/show-bodies-and-receipts`).
- Receipts and intents: defects 1 and 2 closed as tabled above. `lost`'s intent view shows
  `adapter: scrutiny-adapter-v1` with `intent_redacted_fields` and no input text.
- Fresh adversarial pass (`leaky2`, `results/adv-leaky-*`): all 25 expected-hidden spellings
  redacted (`X-Api-Key`, `accessToken`, `SECRET_TOKEN`, `Set-Cookie`, `Proxy-Authorization`,
  `client_secret`, `private_key`, `PASSWORD`, `passwd`, `sessionId`, `oauth_token`,
  `HTTP_AUTHORIZATION`, `X-Auth-Token`, `x-amz-security-token`, `Secret-Key`, `apiKey`,
  `home_dir`, `cwd`, `PATH`, `args`, `command`, `credentials`, `authorization`,
  `refresh_token`, `id_token`); innocent keys kept verbatim (`Content-Type`, `model`,
  `finish_reason`, `request_id`, `latency_ms`, `max_output`, `idempotency_key`,
  `usage.{tokens,total_tokens,prompt_tokens}`); 71-deep nesting ends in
  `{"$redacted": "depth"}` and the deep secret is hidden; URL shapes: userinfo →
  `https://$redacted@h.invalid/p`, fragment-only → `…?$redacted`, `postgres://u:pw@…` and
  `redis://:pw@…` → `$redacted@`, URL in a list stripped, URL with trailing text stripped,
  plain URL kept; `--show-receipts` body equals the stored row exactly; text view hides
  every marker. (Harness FAIL `u_upper`: my expectation kept the upper-case scheme;
  `urlunsplit` lower-cases it to `https://H.INVALID/P?$redacted`; the query is stripped, so
  this is my artefact, not a leak.)
- Tampered foreign intent shaped like an http/mcp endpoint (`results/adv-tampered-*`):
  `url` loses userinfo, query and fragment; `headers.Authorization`, `cwd`, `path_bindings`,
  `dependencies`, `command`, `environment` all `{"$redacted"}`; `Content-Type`, `timeout`,
  `max_output` kept; text view `endpoint=remote/http` with no marker; a string-valued
  endpoint is URL-stripped without a crash.
- **Observations, not fixed expectations** (`results/adv-probe-key-observations.json`): keys
  whose names contain no listed word stay visible by default: `x-goog-api-key`,
  `Ocp-Apim-Subscription-Key`, `api key` (space), `token ` (trailing space), `signature`,
  `pin`, a `dsn` connection string with `Password=`, a secret inside free text (`message`),
  and a URL that does not start the string (`note: see https://…?token=…`). The design
  (`design/trace.md`, module comment) states the heuristic is by key name and value shape
  and that free-text secrets are not detected; the two vendor header names are the only
  ones I would call realistic carriers. Defect C (low).

### 5. Source mapping — PASS

Harness (18 PASS): for `worker-1`, `add-1`, `err-1`, `pause-1`, `enqueue-1` with the matching
program every call's `module:line:column` and every `stack` frame equals an independent
line/column computation from the address offsets against the actual source bytes, pointing
at the op name; a byte-identical copy in another directory → `matched`. Refusals: wrong
program → `mismatch` with no `source` on any call; `worker.prm` edited by a trailing comment,
one extra space, one changed string literal, or CRLF line endings → `mismatch`; edited
imported `apputil.prm` with the entry unchanged → `mismatch`; absent file → `E_IMPORT`;
binary file → clean diagnostic; `--root` making the entry escape → `E_IMPORT "Entry source
escapes package root"`; directory as `--source` → `E_HOST_IO`; source needing a foreign
registry → `E_EFFECT_UNKNOWN` (stated limit). Native `pause-1` mapping above. Stores unchanged
by every `--source` trace.

### 6. Legacy fixture — PASS

Harness (14 PASS, `results/trace-legacy*`): schema 1 / `primordial-core-1` / `paused`; call
indexes equal the `steps` table; result types from the step receipts; effect state at step 1;
two artifacts `integrity: ok`; remembrance text hidden by default and visible with
`--show-bodies`; `--source examples/remembrance.prm` → `matched`, 8 declared steps, ops
`remember/derive/compact/checkpoint` on lines 3–6 computed from the source; wrong sources
(`tests/fixtures/legacy-5e709ec.prm`, `apps/worker.prm`) and a copy with one added space →
`mismatch`, no mapping; copy byte-identical to the tracked fixture after all traces; tampered
`pending` effect → `uncertain`; `user_version 3` → `E_STORE_SCHEMA`.

### 7. Shipped tests and docs (claims reproduced, not evidence by themselves)

`python3.11 -m unittest language.tests.test_trace -v`: 13 passed, 8.2 s
(`logs/test_trace-validator-run1.log`). `design/trace.md` has the "Repair note" section
(line 186) and the `immutable=1` decision text; `SPEC-v1.md` line 50 and the README trace
paragraph (lines 95–107) describe the redaction of unreceipted intents and URL queries as
observed. The full suite was not run (lane rule).

## Defects (new, all low; none fails the contract)

A. **Wrong-type JSON in `g_runs.identity` or `g_intents.identity` produces a traceback** —
   `language/primordial/trace.py`, `trace_general`: `identity.get(...)` and `body.get(...)`
   assume a dict after `load_json`; a tampered row holding `[]` or `"s"` raises
   `AttributeError` (exit 1, traceback on stderr, no diagnostic JSON) instead of the
   `E_JOURNAL` that malformed JSON gets. Reproduce: `probes/tamper_types.py` cases 0, 1, 5, 6
   (`results/tamper-types/tamper-type-{0,1,5,6}.out.txt`). Product change required (a dict
   check in `load_json` or at the two use sites). Severity low: requires a hand-edited store;
   no leak.
B. **A reconciled, not yet resumed run is reported as `error`** — after `reconcile()` adds
   the derive event the status rule sees "no result, no pending intent, last call is not a
   checkpoint" and prints `error` with the no-diagnostic note, while `reconciliations` in the
   same output shows the attestation and the run resumes normally. Reproduce:
   `results/recon-after-attest-default.out.txt`. A status rule that recognises a last event
   with a `g_reconciliations` row (e.g. `reconciled`, "awaiting resume") or a documented
   caveat in `design/trace.md`/README is required. Severity low.
C. **Vendor API-key header names escape the key heuristic** — `x-goog-api-key` and
   `Ocp-Apim-Subscription-Key` (and keys with embedded spaces) are shown by default because
   no `_`-separated part is in `REDACTED_PARTS` and the whole key is not in `REDACTED_KEYS`.
   Reproduce: `results/adv-leaky-default.out.txt` (`P-GOOG-01`, `P-OCP-02` visible),
   `results/adv-tampered-http-intent.out.txt` (`T-GOOG-04`). Within the disclosed limit of
   a key-name heuristic; closing it needs a list addition (e.g. a `key` part when preceded by
   `api`/`subscription`, or those names). Severity low.

Not defects (my own expectation errors, recorded for honesty): `u_upper` scheme case; the
resumed `lost` run has three calls (`remember, derive, artifact_text`), not two.

## Limits

- No live provider, no network, no Lean; nothing here concerns proofs.
- Native evidence covers one app (`inventory`) written by one native binary and traced by the
  Python `trace`; there is no native `trace`, so no cross-engine trace comparison exists.
- `g_children` was never populated by my stores; that rendering path was not exercised.
  `g_reconciliations` was exercised with an operator attestation only, not a provider receipt.
- The immutable-read race (a writer opening a WAL store during a ~50 ms immutable read) was
  not reproduced; the output's note discloses it. A truly hot rollback journal was not
  produced (the killed writer's journal header was zeroed), so behaviour on a hot journal
  under `mode=ro` is not established.
- Concurrency: 8 readers and single lock holders; no host writing to the same store during
  a trace other than the open-transaction cases (c) and (d).
- Store sizes small (≤ 115 KiB); no performance or very-large-journal probe.
- The 13 trace tests passing is a worker claim I reproduced, not a gate; the full suite was
  not run (lane rule).

## Files

- `probes/build_apps_store.sh`, `probes/build_uncertain_store.py`, `probes/build_foreign_store.py`
  (reused unchanged), `probes/probe_trace.py`, `probes/odd_inputs.py` (reused, `LANG` fix),
  `probes/revalidation_probes.py`, `probes/tamper_types.py`, `probes/native_compare.py` (new)
- `logs/build-*.log`, `logs/probe-trace-run1.log`, `logs/revalidation-probes-run{1,2}.log`
  (run 1 crashed on my own `KeyError` and is kept), `logs/odd-inputs-run1.log`,
  `logs/tamper-types-run1.log`, `logs/native-compile-run1.log`, `logs/native-store-build.log`,
  `logs/native-compare-run1.log`, `logs/test_trace-validator-run1.log`
- `results/probe-results.json`, `results/revalidation-results.json`, `results/*.out.txt`,
  `results/odd/`, `results/tamper-types/`, `results/adv-probe-key-observations.json`,
  `results/store-hashes-{before,after,final}.txt`, `results/native-hashes-before.txt`,
  `results/product-hashes-at-{start,end}.txt`
- Scratch (left in place): `/private/tmp/trace_revalidation_r1/` (stores, leaky2, recon,
  wal-a…e, wal-d-src/rw/ro, hot-journal, tampered, tamper-types, native).

## Shared record snippets

For `language/VALIDATION.md`:

> ## 2026-10-27 — Re-validation of the trace slice (VAL-F-TRACE) after the repair, lane `trace_revalidation_r1` (Claude)
>
> Report: `validation/trace_revalidation_r1/report.md`. **PASS.** The three defects of
> `trace_scrutiny_r1` are closed on freshly built stores: the uncertain foreign intent's
> `argv`/`files` are redacted with no token or host path in any default view; all seven
> credential markers (`Cookie`, `api-key`, `bearer`, URL query, `Authorization`, `argv`,
> `env`) hidden by default and shown under `--show-receipts`; WAL stores trace
> `ro-immutable` with no side file (also in a `0555` directory), `ro` beside a live writer,
> read uncheckpointed frames and report the `-shm` they must create, and refuse with
> `E_HOST_IO` when they cannot. 222/226 harness checks and 86/89 new checks pass; the 7
> non-passes are validator expectation artefacts except one. Also held: status derivation
> for 13 runs, scoping, bodies hidden, source mapping and its refusals, legacy fixture,
> a native-written store traced `EQUAL` to reference runs, and a first exercise of the
> reconciliation path. New low findings: wrong-type JSON in `g_runs.identity`/
> `g_intents.identity` gives a traceback; a reconciled-not-resumed run reads as `error`;
> `x-goog-api-key`/`Ocp-Apim-Subscription-Key` escape the key heuristic.

For `BUGS_AND_ITERATIONS.md`:

> - Trace (VAL-F-TRACE re-validation): repair confirmed; remaining low items in
>   `trace.py`: non-dict `identity` rows raise `AttributeError` instead of `E_JOURNAL`;
>   status after `reconcile()` but before resume is `error`; vendor API-key header names
>   (`x-goog-api-key`, `Ocp-Apim-Subscription-Key`) are not in the redaction heuristic.
>   Report `validation/trace_revalidation_r1/report.md`.

For `ops/STATUS.md` / `ops/RESUME.md`:

> VAL-F-TRACE re-validated after the repair (`language/validation/trace_revalidation_r1/report.md`):
> PASS; all three earlier defects closed; three new low-severity items recorded for a later
> trace iteration, none blocking.
