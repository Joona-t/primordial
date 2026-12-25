# Independent validation: lane `trace_scrutiny_r1` — VAL-F-TRACE

Validator: Claude (independent, product read-only), 2026-10-27, branch
`claude/primordial-language-continue`, macOS arm64, `~/.local/bin/python3.11` (3.11.17),
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`, Rust 1.99.1
(used once, to compile the inventory app for the native-store extension). No paid API, no
network, no live provider test, no full suite. Receipt read as a claim:
`language/reports/trace_r1.md`. Nothing under `language/primordial`, `language/tests` or
`language/reports` was edited; `git status` on those paths shows only the worker lanes'
own changes (`__main__.py` modified, `trace.py`/`trace_cli.py`/`test_trace.py` untracked),
and the tracked fixture store hashes `bffc5f60…5380` before and after.

Resume note: an earlier attempt of this lane died after building probes. Those probe
scripts were reused (`probes/`), but every store was rebuilt and every probe re-run in
this session; all files from the earlier attempt in `results/` and `logs/` were deleted
before the new runs (listed in the shell transcript; nothing from them is cited here).

## Verdict

| Target | Verdict | One-line reason |
|---|---|---|
| VAL-F-TRACE | **FAIL** | Every required evidence item was exercised and the read-only, status, scoping, body-hiding, source-mapping and legacy claims hold; but the JSON view of an **uncertain foreign run** prints the unreceipted intent's full endpoint descriptor (`argv` with a token-like argument, absolute host paths, interpreter path) by default, while the same output states "environment/argv-like fields redacted (pass --show-receipts)". The contract's behaviour is "inspect … paused/uncertain state without … exposing unrelated secrets"; the uncertain-state view is exactly where it leaks. Secondary: the receipt redaction is a fixed key list and leaves `Cookie`, `api-key`, `bearer` values and a URL query token in the default view. |

Everything else in the contract passed (sections below). The fix for the primary finding is
small (route `intent.endpoint` through the existing `redact`, or gate it behind
`--show-receipts`), so a re-validation after the fix should be quick.

## What I built (independently, not from the receipt's tests)

All stores under `/private/tmp/trace_scrutiny_r1/stores/` (left in place), SHA-256 in
`results/store-hashes-before.txt`; the hashes are identical in `results/store-hashes-after.txt`
after every probe in this report.

| Store | How | Runs |
|---|---|---|
| `apps.sqlite` `dbe776a0…c2a5` | `probes/build_apps_store.sh`: 14 real `primordial run` invocations of `apps/inventory.prm` and `apps/worker.prm` (log `logs/build-apps-store.log`: 12 exit 0, `bad-1` → `E_INPUT_TYPE`, `enqueue-2` → `E_VERSION_CONFLICT`) | `add-1` (paused → complete), `reserve-1` (paused → complete), `err-1` (`Outcome::Err "insufficient stock"`), `bad-1` (error, 0 calls), `pause-1` (left paused), `read-1`, `enqueue-1`, `worker-1` (3 invocations), `enqueue-2` (error after one `remember`), `worker-2` (`Err E_MAILBOX_EMPTY`) |
| `uncertain.sqlite` `4b68cea0…e323` | `probes/build_uncertain_store.py`: my own adapter `scrutiny-adapter-v1`, fault injected `after_response` so the receipt is lost → `E_EFFECT_UNCERTAIN`; two complete runs whose receipts carry `argv`, `env`, `url?token=`, `headers.Authorization`, `headers.Cookie`, `api-key`, `bearer` marker values | `lost` (uncertain), `ok`, `ok2` |
| `foreign.sqlite` `6da2c5fd…f5e2` | `probes/build_foreign_store.py`: real python-transport foreign call (`tests/fixtures/interop/python_endpoint.py`) with `--token=ARGV-ENDPOINT-SECRET-3141` in the endpoint argv; second run loses the observation after the endpoint answered | `f-ok` (complete), `f-lost` (uncertain foreign intent) |
| `legacy.sqlite` `bffc5f60…5380` | byte copy of `tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite` | `remembrance` (schema 1) |
| `native/native.sqlite` `1cfa75b0…5b81` | extension: `primordial compile apps/inventory.prm` (binary `1b89ca35…8ddc`, 2.8 s from the shared cache), then 7 invocations of the **native binary** with `PATH=/nonexistent` (`logs/native-store-build.log`) | `add-1`, `reserve-1`, `err-1`, `bad-1` (`E_INPUT_TYPE`), `pause-1` |

## Evidence per contract item

Main harness: `probes/probe_trace.py` → `logs/probe-trace-run2.log`,
`results/probe-results.json` (226 checks: 219 PASS, 7 FAIL; the 7 are triaged below) and one
`results/trace-*.out.txt` per CLI call (command, exit code, seconds, stdout, stderr).
Expectations were computed from SQL rows and source bytes inside the harness, not copied
from the receipt.

### 1. Trace over success / error / pause / uncertain runs — PASS

- Status derived by my own rule from `g_runs.result`, `g_events`, `g_intents` equals the
  trace's status/outcome for all 13 runs in `apps.sqlite` and `uncertain.sqlite`:
  `add-1`/`reserve-1`/`read-1`/`worker-1` complete/ok; `err-1` and `worker-2` complete/error
  with the `Err` reason shown (`"insufficient stock"`, `"E_MAILBOX_EMPTY"`); `bad-1`
  error with zero calls and `status_reason` containing "records no diagnostic";
  `enqueue-2` error with exactly one `remember` call; `pause-1`, `enqueue-1` paused with
  `checkpoint` last; `lost` uncertain with exactly one `UNCERTAIN derive` carrying
  `adapter: scrutiny-adapter-v1`, `result: null`, no provider receipts; `ok`/`ok2`
  complete/value. Journaled ops and addresses equal `select op/address from g_events
  where run=? order by rowid` for every run. Text rendering exits 0 and prints the status.
- Independently predicted values: `add-1` result `Snapshot{stock 12, version 1}`;
  `read-1` `stock 10, version 3` (after the paused `pause-1` committed its `state_put`).
- Foreign store (`results/trace-foreign-*.json/.txt`): `f-ok` complete/value, one
  `foreign_echo` call; `f-lost` uncertain, `0 journaled, 1 uncertain`, op `foreign_echo`.
- Native store (`results/trace-native-*.json`): the five native-written runs trace as
  complete/ok, complete/ok, complete/error, error (0 calls), paused, and a field-by-field
  comparison of status, outcome, calls (op, address, input hash, result summary), run
  result and identity against the reference-runtime traces of the same inputs in
  `apps.sqlite` printed `EQUAL` for all five. `--source apps/inventory.prm --root apps` on
  the native `pause-1` maps every call (`results/trace-native-pause-1-source.txt`).
- Tampered copies (`results/trace-tampered-*`): artifact body edited → `integrity:
  hash-mismatch`; artifact row deleted → `integrity: missing`; malformed event JSON and
  malformed identity JSON → `E_JOURNAL`; `user_version 7` → `E_STORE_SCHEMA`; `g_outbox`
  dropped, empty file, non-SQLite bytes → clean diagnostic, exit 1, no traceback; a
  complete run with an inserted unreceipted intent → `complete` with that address in
  `uncertain`; legacy `pending` effect without a step → `uncertain` with `UNCERTAIN` step 4;
  legacy `user_version 3` → `E_STORE_SCHEMA`.
- Limit confirmed, as the receipt says: the journal holds no diagnostic, so `bad-1` cannot
  say `E_INPUT_TYPE` and a resumed run that failed before its next call is reported as
  paused with that caveat in `status_reason`.

### 2. Read-only DB check — PASS (with a WAL-mode caveat, see defect 3)

- SHA-256, mtime and size of all four stores unchanged after ~120 traces; directory
  listing unchanged (no `-journal`/`-wal`/`-shm`) for the shipped `journal_mode=delete`
  stores; identical again after the native-store and odd-input probes
  (`results/store-hashes-after.txt`).
- Nonexistent store and store in a nonexistent directory → `E_HOST_IO`, exit 1, nothing
  created (`results/trace-missing-store.out.txt`, `trace-missing-dir.out.txt`); a
  directory given as `--store` → `E_HOST_IO` (`results/odd/`).
- Unknown and SQL-injection-shaped run id (`nope' OR 1=1 --`), empty run id, Unicode run
  id, 5000-character run id → `E_RUN_MISSING` on every schema, no traceback.
- `0444` store in a `0555` directory → traced, no file created. Symlinked store path →
  traced. Path with spaces, `#` and `?` → traced via URI, no stray file.
- Store held `EXCLUSIVE` by another process → clean `E_HOST_IO` after the 10 s timeout, no
  traceback; held `RESERVED` (writer mid-transaction) → trace still reads.
- 20 `SIGKILL`s of `trace` at random points and 8 concurrent traces of the uncertain run:
  hashes and listing unchanged, 8 identical outputs.
- After tracing `lost`, `g_intents` rows are unchanged and a real retry of the same run via
  `execute_general` still raises `E_EFFECT_UNCERTAIN` (the trace neither cleared nor
  replayed anything).
- Cross-check against another reader: `primordial inspect` is schema-1 only
  (`E_STORE_SCHEMA` on a general store), so the independent cross-check is the SQL
  comparison above.

### 3. Scoping: no other run's data — PASS

For each of the 13 runs the artifact id set in the trace equals the ids referenced by that
run's own `g_events`/`g_runs.result`/`g_outbox`/`g_children`/unreceipted-intent `source`;
no other artifact id, no other run's id, and none of `g_state`, `g_mailboxes`, `g_messages`
appear in any trace. The shared state key `warehouse` and the mailbox payload hash are
absent from `worker-1`; `ok`'s derived artifact is absent from `lost`; `ok2`'s text is
absent from `ok`. (The harness's "no other run id" check flagged `"ok"` in `lost`/`ok2`;
inspection shows the only occurrence is `"integrity": "ok"`, a harness false positive.)

### 4. Bodies and receipt fields hidden by default — PASS for bodies; FAIL for receipts/intents

- Default JSON and text views of `worker-1` contain none of the envelope `3,-1,7`, outbox
  `sum-1:9`, or input values; artifacts carry `bytes`/`chars`/`text_sha256`/`integrity`
  and no `text`; inputs carry `keys`/`sha256` only. `LOST-INPUT-TEXT`, `OK-INPUT-TEXT`,
  `DERIVED<` absent by default. The artifact summary `bytes=7`, `text_sha256` equals
  `sha256("sum-1:9")`. `--show-bodies` reveals exactly the texts and inputs; it does not
  reveal receipt secrets, and `--show-receipts` does not reveal bodies; both flags together
  reveal both.
- Receipt redaction (`results/trace-uncertain-ok.out.txt`): `argv`, `env` and nested
  `headers.Authorization` become `{"$redacted": …}`, `redacted_fields` lists them, `usage`
  is kept, and `sha256` equals `sha256(canonical(body))` of the stored row in both views.
  **Not redacted by default**: `url: "…?token=URL-SECRET-9021"`, `headers.Cookie:
  "sid=COOKIE-SECRET-6617"`, `api-key: "HYPHEN-SECRET-1188"` (the key set has `api_key`),
  `bearer: "BEARER-SECRET-2299"`. Defect 2.
- **Unreceipted intents are not redacted at all** (`results/trace-foreign-f-lost.json`):
  the default JSON `calls[0].intent.endpoint` contains `argv` with
  `--token=ARGV-ENDPOINT-SECRET-3141`, the interpreter's absolute path, the fixture's
  absolute path, a `files` map keyed by absolute paths, `scopes`, `timeout` — while
  `visibility.receipts` in the same document says "environment/argv-like fields redacted
  (pass --show-receipts)". `--show-receipts` and `--show-bodies` change nothing here. The
  text view prints only the address and note (no argv), so the leak is JSON-only. The
  same shows for the tampered inserted intent with `endpoint.url?k=ENDPOINT-SECRET`.
  Defect 1 (primary).

### 5. Source mapping — PASS

- For `worker-1`, `add-1`, `err-1`, `pause-1`, `enqueue-1` with the matching program
  (`--source apps/<x>.prm --root apps`): every call's `module:line:column` and every outer
  `stack` frame equals an independent line/column computation from the `module:offset`
  segments of the address against the actual source bytes, and the column points at the
  start of the op name in that line (e.g. `state_put` → `inventory:32:17` called from
  `inventory:50:30`). Byte-identical copy of `worker.prm` + `apputil.prm` in another
  directory → `matched` (identity is content).
- Refusals: wrong program (`inventory.prm` for a worker run) → `mismatch`, no call carries
  `source`; edited `worker.prm` (trailing comment / one extra space / one string literal
  changed / CRLF line endings) → `mismatch`; edited imported dependency `apputil.prm` with
  entry unchanged → `mismatch`; absent file → `E_IMPORT`; binary file → clean diagnostic;
  `--root` making the entry escape → `E_IMPORT "Entry source escapes package root"`;
  directory as `--source` → `E_HOST_IO`; v0.1 workflow source against a general run →
  `E_PARSE` exit 1 (clean; the harness only expected exit 0, a harness expectation, not a
  defect). A program needing a foreign registry (`f-ok`'s source) → `E_EFFECT_UNKNOWN:
  Unknown effects: foreign.call` exit 1, matching the receipt's stated limit 3.
- Stores unchanged by every `--source` trace.

### 6. Legacy fixture — PASS

Schema 1 / `primordial-core-1` / `paused`; call indexes equal the `steps` table, result
types equal the step receipts (`Artifact<Text>, Artifact<Text>, Recovery<Text>, Unit`),
effect state shown at step 1; two artifacts `integrity: ok`, remembrance text hidden by
default and visible with `--show-bodies`. `--source examples/remembrance.prm` → `matched`,
8 declared steps, ops `remember, derive, compact, checkpoint` on lines 3–6 computed from
the source file; `tests/fixtures/legacy-5e709ec.prm`, `apps/worker.prm` and a copy with one
space added inside the remembered string → `mismatch`, no mapping. The copy is
byte-identical to the tracked fixture after all traces.

### 7. Shipped tests (not evidence by themselves)

`python3.11 -m unittest language.tests.test_trace -v`: 9 passed, 2.15 s
(`logs/test_trace-validator-run2.log`). The full suite was not run (lane rule).

## Defects

1. **Unreceipted intent endpoint printed unredacted in the default JSON view** —
   `language/primordial/trace.py`, `trace_general`, the `'intent': {k: body[k] for k in
   ('kind', 'adapter', 'idempotency_key', 'endpoint') if k in body}` line: `endpoint` is
   copied verbatim and never passed through `redact`, nor gated by `--show-receipts`.
   Reproduce: `probes/build_foreign_store.py S M` then `primordial trace --store S --run-id
   f-lost --json | grep ARGV-ENDPOINT-SECRET-3141` prints the token and absolute paths.
   Severity: medium (the contract's uncertain-state clause; the output's own visibility
   note is false for this field). Product change required.
2. **Receipt redaction is a key allowlist that misses common credential carriers** —
   `REDACTED_KEYS` lacks `cookie`, `api-key` (hyphen), `bearer`, `set-cookie`,
   `x-api-key`, and nothing redacts query strings in `url`-like values. Reproduce:
   `primordial trace --store uncertain.sqlite --run-id ok --json` shows
   `URL-SECRET-9021`, `COOKIE-SECRET-6617`, `HYPHEN-SECRET-1188`, `BEARER-SECRET-2299`.
   The receipt disclosed the key set, so this is a disclosed scope limit rather than a
   false claim; still a gap against "without exposing unrelated secrets". Severity: low.
   Product change (key set and/or a documented limit in README/SPEC) required.
3. **WAL-mode store: side files are created and a read-only directory fails** — on a
   copy switched to `journal_mode=wal`, `trace` leaves `apps.sqlite-shm` (32 KiB) and
   `apps.sqlite-wal` (0 B) beside the store (main file bytes unchanged, `72b39dcb…817c`
   before and after); in a `0555` directory without those files it fails `E_HOST_IO:
   attempt to write a readonly database`. The notes "wrote nothing"/"no file created" are
   therefore true only for rollback-journal stores (all engines currently write
   `journal_mode=delete`). Severity: low; a doc/note correction or an `immutable=1`
   fallback for read-only locations. Product/doc change required.

Not defects (harness artefacts, recorded for honesty): the `"ok"` substring check;
`inspect` being schema-1 only; `E_PARSE` exit 1 for a v0.1 source on a general run.

## Limits

- No live provider, no network, no Lean; nothing here concerns proofs.
- Native evidence covers one app (`inventory`) written by one native binary and traced by
  the Python `trace`; worker/indexer native stores and native-side foreign stores were
  not traced. There is no native `trace`, so no cross-engine trace comparison exists.
- Reconciliation rows (`g_reconciliations`) and `g_children` were never populated by my
  stores; the code paths that render them were not exercised.
- Concurrency was tested with 8 readers and single lock holders; no test with a live host
  writing to the same store while tracing.
- Store sizes were small (≤ 115 KiB); no performance or very-large-journal probe.
- I did not run the full suite (lane rule); the 9 trace tests passing is a worker claim
  I reproduced, not a gate.

## Files

- `probes/build_apps_store.sh`, `probes/build_uncertain_store.py`,
  `probes/build_foreign_store.py`, `probes/probe_trace.py`, `probes/odd_inputs.py`
- `logs/build-*.log`, `logs/probe-trace-run2.log`, `logs/odd-inputs-run2.log`,
  `logs/test_trace-validator-run2.log`, `logs/native-compile-run2.log`,
  `logs/native-store-build.log`
- `results/probe-results.json`, `results/trace-*.out.txt`, `results/trace-foreign-*`,
  `results/trace-native-*`, `results/odd/*.out.txt`, `results/store-hashes-before.txt`,
  `results/store-hashes-after.txt`
- Scratch (left in place): `/private/tmp/trace_scrutiny_r1/` (stores, wal/wal2/wal3,
  tampered, edited, misc, native binary and store).

## Shared record snippets

For `language/VALIDATION.md`:

> ## 2026-10-27 — Independent validation of the trace slice (VAL-F-TRACE), lane `trace_scrutiny_r1` (Claude)
>
> Report: `validation/trace_scrutiny_r1/report.md`. **FAIL** on one clause, everything
> else held. Own stores: 14 CLI runs of the shipped apps, fault-injected uncertain
> provider and foreign runs, the legacy fixture, and a store written by a freshly compiled
> native `inventory` binary. 226 harness checks (219 PASS; the 7 FAIL are 3 real findings
> and 4 harness artefacts) plus odd-input and native probes. Held: status for complete/
> error/paused/uncertain runs equals an independent derivation from rows; stores
> byte-identical after ~130 traces, SIGKILL, concurrency and locks; one-run scoping;
> bodies hidden; source mapping equals independent offset computation and refuses four
> kinds of edit, a wrong program, an edited dependency and a root escape; legacy fixture
> by step with lines 3–6; native-written runs trace identically to reference runs.
> Findings: (1) an uncertain foreign run's JSON view prints the intent `endpoint`
> unredacted (argv token, absolute paths) while claiming argv-like fields are redacted;
> (2) receipt redaction misses `Cookie`, `api-key`, `bearer` and URL query tokens;
> (3) WAL-mode stores get `-shm`/`-wal` side files and fail in a read-only directory.

For `BUGS_AND_ITERATIONS.md`:

> - Trace (VAL-F-TRACE, independent validation): unreceipted intent `endpoint` is not
>   passed through `redact` in `trace.py` (argv token and host paths visible by default in
>   JSON); the redaction key list misses `cookie`/`api-key`/`bearer`/URL query strings;
>   WAL-mode stores grow `-shm`/`-wal` files under `mode=ro`. Report
>   `validation/trace_scrutiny_r1/report.md`.

For `ops/STATUS.md` / `ops/RESUME.md`:

> VAL-F-TRACE independently validated (`language/validation/trace_scrutiny_r1/report.md`):
> FAIL on the secret-exposure clause for uncertain foreign intents (small fix in
> `trace.py`), all other contract evidence held including a native-written store.
> Re-validate after the redaction fix.
