# Summary

Implementation receipt for VAL-F-TRACE (trace/debug inspection), written by Claude on
2026-10-27 on `claude/primordial-language-continue`, finished on resume after the first
session died with everything but this receipt in place. `primordial trace --store S
--run-id R` is a read-only view of one durable run: status derived from journal rows
(complete / paused / uncertain / error), every call in journal order with op, address,
input hash and a result summary, intents without receipts marked `UNCERTAIN`, referenced
artifacts by id/size/integrity without their bodies, outbox, children and provider
receipts with environment/argv-like fields redacted, and source mapping to
`module:line:column` only when the loaded program's closure hash equals the run identity.
The store is opened `mode=ro`; nothing is created, written, evaluated or replayed. The
legacy schema-1 journal is traced by step. Worker receipt with self-test evidence; not an
independent gate verdict.

# Implemented

- `primordial/trace.py` (530 lines): `open_read_only` (`file:` URI with `mode=ro`,
  `PRAGMA query_only=1`, one deferred `BEGIN` for a consistent snapshot; a missing file is
  `E_HOST_IO` and is never created), `trace_general` (schema 2: `g_runs`, `g_events` by
  rowid, `g_intents` read only to detect uncertainty, `g_provider_receipts`,
  `g_reconciliations`, `g_outbox`, `g_children`, all filtered by `run=?`; artifacts looked
  up by id only for ids this run's rows reference; shared `g_state`/`g_mailboxes`/
  `g_messages` are never listed), `trace_legacy` (schema 1: `runs`, `steps`, `effects`,
  `outbox`; `pending` effect without a step is `UNCERTAIN`; a trailing `Unit` step is
  paused; complete vs interrupted needs `--source`), `summarize` (Text becomes
  `{chars, bytes, sha256}`; lists their length; records/variants their type and tag; an
  `Err` payload string up to 256 chars is shown as the program's own reason), `redact`
  (recursive, case-insensitive key set `env/environ/environment/argv/args/arguments/
  command/cmd/cwd/path/home/token/secret/api_key/apikey/authorization/password/
  credentials/session_id/sessionid`, removed keys listed, full-body SHA-256 kept so the
  redacted view is checkable), `describe_artifact` (bytes, chars, text SHA-256, source
  count, recomputed `integrity` of `sha256:`+canonical body), `parse_address`/`locate`/
  `map_general_address` (addresses `entry:m::f/m:offset:n[/…][/child]` map through
  `diagnostics.scalar_position` to line/column; outer frames become a `stack`), `trace`
  (dispatch by `PRAGMA user_version`; unknown → `E_STORE_SCHEMA`; appends store
  file SHA-256, visibility and notes) and `render_text`.
- `primordial/trace_cli.py` (23 lines): `register_trace` (`--store`, `--run-id`,
  `--source`, `--root`, `--show-bodies`, `--show-receipts`, `--json`) and
  `dispatch_trace`; `--show-bodies` help text says bodies may hold user data.
- `primordial/__main__.py`: three lines, the same shape as `distribution_cli`/
  `migration_cli` (`optional_module`, `register_trace`, dispatch).
- Status derivation (schema 2): result recorded → `complete` with `outcome` `ok`/`error`
  by the `Outcome` tag or `value`; no result and an intent without a receipt →
  `uncertain`; no result and the last call is `checkpoint` → `paused`; otherwise `error`.
  A complete run that still holds an unreceipted intent is `complete` with that intent
  listed `UNCERTAIN`. The `error` reason and a standing note say the journal records no
  diagnostic and that a resumed run that failed before its next call is indistinguishable
  from a paused one.
- How failures persist (verified in `general_runtime.execute_general`/`DurableHost.finish`):
  the `g_runs` row is inserted when the host is constructed; `finish` writes `result`
  only on normal completion; `Pause` returns `paused` after the checkpoint event
  committed; every `Diagnostic` propagates and nothing about it is stored, the CLI prints
  it and exits 1. Recoverable from the journal: identity, committed calls and their
  receipts, intents, outbox, children, provider receipts, run result. Not recoverable:
  diagnostic code/message/position, the failing expression, fuel spent, anything after
  the last committed call. A program-level `Outcome` `Err` is a normal completion and is
  in `g_runs.result`.
- `tests/test_trace.py` (9 methods, real CLI through `python -m primordial`), stores
  built in a temporary directory from the shipped apps: inventory `add-1` (paused then
  complete), `reserve-1`, `err-1` (`Outcome` `Err "insufficient stock"`), `bad-1`
  (`E_INPUT_TYPE`: run row, zero calls), `add-paused`; worker `enqueue-1` and `worker-1`
  across three invocations; an `uncertain.sqlite` with run `lost` produced by
  `execute_general` fault injection after the provider response (exactly as
  `test_runtime_v1`) and run `ok` whose fixture adapter receipt carries `argv`/`env`
  fields; a byte copy of `tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite`.
- `design/trace.md`: research (schema, addresses, failure persistence, legacy journal,
  existing readers), nine decisions, plan and tests, limits, resume note.
- README paragraph (after the reproducibility paragraph, replacing "Trace tooling
  remains open") and SPEC-v1 paragraph next to the migrate paragraph.

# Left Undone

1. **Native-written stores were not traced.** `native_src/src/durable.rs` writes the same
   schema-2 tables, so the trace should apply, but no native binary was built or run in
   this lane (the shared Cargo cache held a freshly rebuilt binary another lane was using;
   left untouched). Recorded as a limit, not a claim.
2. **Diagnostics are not in the journal.** An error run's code and position exist only
   in the CLI output of the run that failed. Making the host record a diagnostic row would
   be a schema change across three engines; not done here, raised under guidance.
3. Programs that need a `--foreign` registry cannot be loaded for source mapping by this
   command (it loads with the default runtime intrinsics only); the trace still works
   without `--source`.
4. No independent VAL-F-TRACE validation has run; this is a worker receipt.

# Files Changed

- New: `language/primordial/trace.py`, `language/primordial/trace_cli.py`,
  `language/tests/test_trace.py`, `language/design/trace.md`, `language/reports/trace_r1.md`,
  `language/reports/trace_r1/` (evidence, listed under Verification).
- Edited: `language/primordial/__main__.py` (+3 lines), `language/README.md` (one
  paragraph), `language/SPEC-v1.md` (one paragraph).
- Not changed by this lane: `language/design/editor/diagnostic-codes.json`. The trace
  raises only codes that were already registered (`E_HOST_IO`, `E_RUN_MISSING`,
  `E_JOURNAL`, `E_STORE_SCHEMA`, `E_LIMIT`, `E_ENCODING`; the loader's `E_IMPORT`). The
  `E_NATIVE_TOOLCHAIN` entry visible in the working-tree diff belongs to another lane.

# Verification

All commands from the repository root on macOS arm64 with
`~/.local/bin/python3.11` (3.11.17) and
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` set (no
build was triggered by these tests). Home paths are written as `~` in the logs.

| Check | Observed result |
|---|---|
| `python3.11 -m unittest language.tests.test_trace -v`, first run (previous session) | **8 passed, 1 failed**: the absent-source case expected `E_HOST_IO`, the loader reports `E_IMPORT`. Test corrected to the loader's code. `reports/trace_r1/test_trace-run1.log` |
| Same, second run (previous session) | **9 passed**, 2.28 s. `reports/trace_r1/test_trace-run2.log` |
| Same, third run (this resume, no code change) | **9 passed**, 2.10 s. `reports/trace_r1/test_trace-run3-resume.log` |
| `python3.11 -m unittest language.tests.test_runtime_v1 language.tests.test_general_core -v` | **55 passed** (previous session, `regression-runtime_v1-general_core.log`) and **55 passed** on resume (`regression-runtime_v1-general_core-resume.log`) |
| Read-only, in tests | SHA-256 of `apps.sqlite`, `uncertain.sqlite` and the legacy copy equal before and after every trace in every test; the temporary directory listing is unchanged (no file created); `trace` of a nonexistent store → `E_HOST_IO`, exit 1, file still absent; unknown run → `E_RUN_MISSING` on both schemas |
| Read-only, fresh CLI check on resume (`/private/tmp/trace_r1/legacy.sqlite`, a copy of the fixture) | SHA-256 `bffc5f60…5380` before and after text and JSON traces with `--source`; mismatched source → `source does not match this run — no mapping given`; absent store → `E_HOST_IO`, exit 1, not created. `reports/trace_r1/selftest-resume-readonly-check.log` |
| Uncertain run left untouched | After tracing `lost`, `g_intents` rows are identical and a second `execute_general` of the same run still raises `E_EFFECT_UNCERTAIN` |
| Status per scenario | `add-paused` → `paused` (calls `state_version, state_get, state_version, state_put, checkpoint`); `add-1` → `complete`/`ok` with `Snapshot{stock: 12, version: 1}`; `err-1` → `complete`/`error`, result `Outcome::Err("insufficient stock")`; `bad-1` → `error`, zero calls, reason says the journal records no diagnostic, run row present; `lost` → `uncertain`, calls `[complete, UNCERTAIN]`, the marked call carries op `derive`, adapter `trace-test-fixture-v1`, `result: null`, note "no automatic retry"; `ok` → `complete`/`value`. Scenario outputs: `trace-error-bad-1.json`, `trace-uncertain-lost.json`, `trace-ok-redacted-receipt.txt`, `trace-worker-1-with-source.json`, `trace-legacy-fixture.txt`, `selftest-cli-scenarios.log` |
| One-run scoping | `enqueue-1` lists exactly its `remember` artifact and no outbox; `worker-1` lists the envelope and its output artifact and one outbox row; the call address list equals `select address from g_events where run=? order by rowid` for both; `ok`'s derived artifact never appears in `lost`'s trace; `g_state` is not mentioned |
| Bodies hidden | Default JSON for `worker-1` contains neither `3,-1,7` nor `sum-1:9`; artifacts carry `bytes`, `integrity: ok` and no `text`; outbox has `bytes: 7` and no `text`; inputs have `keys` and `sha256` but no `value`. With `--show-bodies`: artifact texts `{envelope, "sum-1:9"}`, outbox text, inputs `{"expected": 1, "queue": "jobs"}` |
| Receipts redacted | Default output for `ok` contains none of `/usr/bin/fake-provider`, `should-not-print`, `/Users/someone`; `redacted_fields == ["argv", "env"]`; `usage` kept. With `--show-receipts` the argv list and `SECRET_TOKEN` value appear; `sha256` of the body is equal in both views |
| Source mapping | `--source apps/worker.prm --root apps` on `worker-1`: `mailbox_receive` → worker:50, `checkpoint` → 53 and 44, `artifact_text` → 54, `remember` → 42, `publish` → 43, each column pointing at the op name; nested `emit` calls carry `main`'s call site (line 59) as the outer stack frame; the paused-time trace mapped the same first call. `--source apps/inventory.prm` and an edited copy of `worker.prm` (one added comment) → `mismatch`, no call carries `source`. Absent source → `E_IMPORT` |
| Legacy fixture | Schema 1 / `primordial-core-1`; `paused`; steps 0–3 typed `Artifact<Text>, Artifact<Text>, Recovery<Text>, Unit`; effect at step 1 `complete`; 2 artifacts, integrity ok, no text; `--source examples/remembrance.prm` → matched, ops `remember, derive, compact, checkpoint` at lines 3–6; `tests/fixtures/legacy-5e709ec.prm` and `apps/worker.prm` → mismatch; the copy is byte-identical to the tracked fixture after all traces |
| `git diff --check` on README, SPEC-v1, `__main__.py` | Clean |
| Not run | The full suite (left to the integrator per the lane rules); any native build or native-written store; any live provider test |

# Guidance Suggestions

- Decide whether the durable host should persist a diagnostic row (code, message,
  position, address of the last committed call) when a run stops on a `Diagnostic`. It
  is the one thing a user asks of a trace that the journal cannot answer today, and it
  is a coordinated three-engine schema change, so it belongs with the `store_meta`
  semantics decision from the migration lane.
- A validator should try to make `trace` write: a store on a read-only filesystem, a
  WAL-mode store, a store locked by a running host, and a run whose rows reference an
  artifact that is absent or whose body hash mismatches (the trace reports
  `integrity: missing`/`hash-mismatch` and still writes nothing).
- When a native binary is available, trace a store it wrote and compare with the
  reference runtime's trace of a replay of the same run.

# Shared record snippets

For `language/VALIDATION.md`:

> ## 2026-10-27 — Read-only trace slice (VAL-F-TRACE), second machine (Claude)
>
> Receipt: `reports/trace_r1.md`; design: `design/trace.md`.
>
> | Check | Observed result |
> |---|---|
> | `tests/test_trace.py` (Python 3.11) | **9 passed**, 2.1 s on the final run; the first run failed one assertion (absent `--source` is the loader's `E_IMPORT`, not `E_HOST_IO`), retained |
> | Read-only | Store SHA-256 identical before and after every trace; no file created; missing store → `E_HOST_IO` without creating it; after tracing an uncertain run the intent is unchanged and a retry still refuses with `E_EFFECT_UNCERTAIN` |
> | Scenarios | Complete (`Ok`), complete with `Outcome` `Err`, paused at a checkpoint, uncertain (fault after provider response) and error (`E_INPUT_TYPE`, zero calls) runs each report the derived status; the error reason says the journal records no diagnostic |
> | Scoping and hiding | Calls equal the run's `g_events` rows in rowid order; another run's artifacts never appear; artifact/outbox text and inputs hidden unless `--show-bodies`; `argv`/`env` receipt fields redacted unless `--show-receipts` |
> | Source mapping | `worker.prm` calls map to the exact lines and columns with the outer call frame; `inventory.prm` and an edited `worker.prm` → `source does not match this run`, no mapping |
> | Legacy fixture `seed-5e709ec-remembrance-paused.sqlite` | Traced by step as paused; `examples/remembrance.prm` maps steps to lines 3–6; the wrong source is refused; bytes unchanged |
> | `test_runtime_v1` + `test_general_core` | **55 passed** |
>
> Limits: the journal holds no diagnostic, so an error run's code comes only from the CLI
> that ran it; native-written stores were not traced; no independent validation yet.

For `language/REMEMBRANCE.md`:

> ### 2026-10-27 — Read-only trace
>
> VAL-F-TRACE. The useful discovery was how little the journal says about failure: a run
> that stops on a diagnostic keeps its committed calls and a NULL result, and nothing
> else. The trace therefore derives status from rows and says plainly when it cannot
> tell a diagnostic stop from an interruption, rather than guessing. Addresses turned out
> to be call stacks of source offsets, so mapping them to lines needed no new metadata,
> only proof that the source is the one the run was built from; without that proof the
> command gives no mapping at all. Bodies and environment-like receipt fields stay hidden
> by default because a debugging view is not a reason to print user data. The first
> session died after the tests passed and before the receipt was written; the resume
> re-ran everything unchanged.

For `BUGS_AND_ITERATIONS.md`:

> - Trace (VAL-F-TRACE): the first test run expected `E_HOST_IO` for a missing `--source`
>   file; the loader reports `E_IMPORT`, as `run` does. Test corrected, failing log kept.
>   Open: the durable journal records no diagnostic for failed runs; native-written stores
>   not yet traced.

For `ops/STATUS.md` / `ops/RESUME.md`:

> VAL-F-TRACE implemented (worker receipt `language/reports/trace_r1.md`): `primordial
> trace` reads one run `mode=ro`, derives complete/paused/uncertain/error, marks
> unreceipted intents `UNCERTAIN`, hides bodies and redacts receipts by default, maps
> addresses to source only on closure-hash match, traces schema-1 stores by step. Awaits
> integrator full-suite run and independent validation. Remaining: native-store trace,
> persisted diagnostics (three-engine decision).
