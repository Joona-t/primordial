# Receipt: lane `tooling_hardening_r1`, repair round 1

Repair agent Claude, 2026-10-27, branch `claude/primordial-language-continue`, checkout
`~/Documents/primordial` (second machine). Input: `validation/tooling_hardening_scrutiny_r1/report.md`
(VAL-D-CONTRACTS PASS, VAL-F-TRACE PASS, three low product defects T1, T2, L1). Every claim below was
executed in this session; the validator's probes and logs were read as claims and each defect was
reproduced here first. No commit, no push, no full suite, no live or paid call, no
`PRIMORDIAL_LIVE_TRIAL`, no Rust build, no change to `design/editor/diagnostic-codes.json` (no new
code is emitted). Interpreters `~/.local/bin/python3.11` (3.11.17) and `.venv/bin/python` (3.15.1);
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`; `PYTHONPATH=language`
from the repository root. Scratch `/private/tmp/tooling_hardening_r1_repair_1/` (left). Disk free 18 GiB.

# Summary

All three defects are product defects (not validator fixture errors) and all three are fixed at root
cause on both interpreters, with tests in the lane's own test files and a dated note in
`design/trace.md`. One sibling of T1 the validator did not list (`g_reconciliations.receipt_id`/`address`
and `g_outbox.address`/`artifact`, nullable for the same schema reason) is covered by the same check.
One fixture in `tests/test_trace.py` had to be repointed because another lane's working-tree change
(typed inputs validated before the store opens) made the `bad-1` run leave no identity row; the
test's intent (a run that stopped on a host diagnostic) is preserved with a permission-stopped run.

# Reproduced

`reports/tooling_hardening_r1_repair_1/repro.py <python> <label>` builds its own stores through the real
CLI (`lock`, `run` with `--lock` and the apps fixtures) and the library (an offline adapter whose receipt
carries the probe keys), then exercises each site. Before any change (`repro-before-py311.log`,
`repro-before-py315.log`):

| Case | 3.11 before | 3.15 before |
|---|---|---|
| T1 `UPDATE g_events SET address=NULL` (one row), `trace --json` and text | `TypeError: can only concatenate str (not "NoneType") to str` traceback, exit 1, no diagnostic | same |
| T1 `g_intents.address=NULL`, `g_provider_receipts.address=NULL` | same traceback ×2 views each | same |
| T1 sibling: `g_reconciliations` row with `receipt_id=NULL` | same traceback | same |
| T2 receipt `{passphrase, jwt, assertion, otp, "https://k.invalid/?token=…": v}` default JSON and text views | all five markers visible | same |
| T2 `--show-receipts` | all five visible (correct, full view) | same |
| L1 `runtime-inspect --store <loop>` | `RuntimeError: Symlink loop` traceback | `E_HOST_IO` |
| L1 `inspect --store <loop>` | `RuntimeError` traceback | `E_HOST_IO` |
| L1 `run --capabilities` with `"root": <loop dir>`, program reads no file | `RuntimeError` traceback | accepted, `paused` |
| L1 same root, program calls `read_text("data")` | `RuntimeError` traceback | `complete`, result `Err(E_FILE_READ)` |
| control: `"root"` absent directory, program reads a file | `complete`, `Err(E_FILE_READ)` | same |

The receipt of `tooling_hardening_r1` called the `inspect_general` site unreachable; it is reached by
`runtime-inspect --store <loop>` exactly as the validator said.

# Fixed

## T1 — `language/primordial/trace.py`

`trace_general` now checks, right after reading the rows and before any message is built, that the
nullable key columns are text: `g_events.address`, `g_intents.address`, `g_provider_receipts.address`,
`g_reconciliations.receipt_id` and `.address`, `g_outbox.address` and `.artifact` (the last would have
reached `sorted(refs)` with a `None`). A SQL `NULL` is `E_JOURNAL "Malformed <general receipt|intent|
provider receipt|reconciliation|outbox entry>: <column> is not text"` in both views, exit 1, no
traceback. `NOT NULL` columns are refused by SQLite itself (the validator's own probes recorded that)
and need no check. Root cause, not symptom: the message concatenation was only the first place a
non-text key column could blow up.

## T2 — `language/primordial/trace.py`

- `passphrase`, `jwt`, `assertion`, `otp` are added to `REDACTED_KEYS` and `REDACTED_PARTS` (so
  `client_assertion`, `otp_code`, `id_jwt` are caught as parts).
- `redact()` strips a dict **key** that is itself URL-shaped before the key is printed anywhere: the
  output key, the `{'$redacted': key}` marker and the `redacted_fields` entry (`<stripped key>:key`)
  all carry the stripped form; two keys that collapse to the same stripped form stay two keys
  (`…?$redacted`, `…?$redacted#`). Previously `sensitive_key` ran on the raw key and the raw key was
  copied into the output and into `redacted_fields`, so a query secret in a key was printed twice.
- The module comment and `design/trace.md` (new "Repair note" section) state the additions and the
  unchanged limit (free-text secrets under keys like `nonce`, `cert`, `dsn`, `connection_string`,
  `WWW-Authenticate` are not detected; `--show-receipts` is the full view).

## L1 — `general_runtime.py`, `runtime.py`, `capabilities.py` (not lane files; other lanes idle)

- `general_runtime.inspect_general` and `runtime.inspect_store` resolve the store path through
  `general.checker.resolve_path`; a loop is `OSError(ELOOP)` and the CLI prints `E_HOST_IO` on 3.11 as
  3.13+ already did (on 3.13+ the message is sqlite's "unable to open database file", on 3.11 "Symlink
  loop"; same code).
- `Capabilities.__post_init__` resolves `root` through `resolve_path` and, when that fails (absent or a
  loop), keeps the absolute path: the native engine's rule (`capabilities.rs`:
  `canonicalize().unwrap_or(absolute)`). Acceptance is now interpreter-independent and identical to an
  absent root: a run that reads no file is unaffected, every `file_path`/`read_file` under the loop
  root raises `OSError(ELOOP)` and the program sees `Err(E_FILE_READ)`. No accepted behaviour changed
  on 3.13+ or in the native engine; refusing the root outright would have changed both and is noted as
  the alternative not taken.
- `tests/test_tooling_hardening.py`: the static resolver test now also asserts no `.resolve(` at all in
  the three modules; new `StoreAndRootSymlinkLoopTests` drive `runtime-inspect`/`inspect` with a loop
  store (`E_HOST_IO`, nothing created) and run a one-task program through the real `run --capabilities`
  with a loop root and an absent root (both exit 0, stderr empty, `Err(E_FILE_READ)`, identical results),
  plus the library-level `file_path`/`read_file` `OSError`.

After the change (`repro-after-py311.log`, `repro-after-py315.log`): every T1 case `E_JOURNAL` with the
column named, both views, both interpreters; T2 default views show no marker, `--show-receipts` shows all
five; L1 `E_HOST_IO` ×2, loop root `paused` (no read) / `complete` + `Err(E_FILE_READ)` (read), equal to
the absent-root control, on both interpreters, no traceback anywhere.

## Fixture repair in `tests/test_trace.py` (not a validator finding)

`test_error_runs_from_diagnostic_and_from_outcome` and `test_reconciled_run_reports_reconciled_until_resumed`
failed on first run because `bad-1` (a mistyped `expected: "two"`) now yields `E_INPUT_TYPE` before the
store is opened and leaves no `g_runs` row (`general_runtime.execute_general`: "Every argument is
validated before the store is opened … native_revalidation_r1 O1 … durable_policy_scrutiny_r1 N3", another
lane's working-tree change; `trace` then says `E_RUN_MISSING`). The fixture's purpose is a run that
stopped on a host diagnostic after minting its identity; `bad-1` is now a `Read` whose capabilities
grant `state.read`/`state.write` on another resource, so the first state call is `E_PERMISSION` and the
journal keeps the identity row with a `NULL` result and no call (verified by hand before editing the
test). The test asserts `E_PERMISSION` for it and additionally pins the new behaviour for a mistyped
input (`mistyped-1`: `E_INPUT_TYPE`, then `E_RUN_MISSING`). No assertion was weakened; the trace
expectations (`error`, `[]` calls, `None` result, "records no diagnostic") are unchanged.

# Not fixed and why

- `tests/test_applications.py`: `test_service_cli_mutations_read_domain_and_replay` and
  `test_worker_cli_success_checkpoints_provenance_pair` fail on both interpreters with
  `E_LOCK_REQUIRED` (CLI runs that mint a new identity without `--lock`). Pre-existing and already
  recorded by lane `durable_policy_r1` as the expected impact of the owner's lock decision
  (`reports/durable_policy_r1.md`, "the two CLI minting tests"; `reports/durable_policy_r1_repair_1.md`
  Left Undone). Not this lane's file; reproduced by hand (`run … --store … --run-id add-x` without
  `--lock` → `E_LOCK_REQUIRED`, nothing created). Left to its owner / the integrator.
- Validator observations O1–O4 (reconciliation `authority` string not URL-stripped, SIGKILL temp
  directory, Lean axioms for Text, undeclared argv strings) were marked "no product change" by the
  validator and are untouched.
- `runtime_cli.py:49` (`Path(path).resolve().parent` for a relative capabilities `root`) is reached only
  after `read_json(path)` succeeded, so the file is not a loop; left as is.
- The `test_input_boundary` loop test still asserts `OSError` from `file_path`/`read_file`; it passes
  unchanged (the new root handling only affects construction).

# Files Changed

Product: `language/primordial/trace.py` (text-column check, redaction lists, URL-shaped keys, comment),
`language/primordial/general_runtime.py` (import + `inspect_general`), `language/primordial/runtime.py`
(import + `inspect_store`), `language/primordial/capabilities.py` (import + root resolution).
Tests: `language/tests/test_trace.py` (`ProbeFixture`, `PROBE_SECRETS`, +2 tests, `bad-1` fixture
repointed, `mistyped-1` added), `language/tests/test_tooling_hardening.py` (static test extended,
+1 class with 2 tests).
Design: `language/design/trace.md` (new section "Repair note (2026-10-27 … repair round 1)").
Evidence (new): `language/reports/tooling_hardening_r1_repair_1.md` (this file),
`language/reports/tooling_hardening_r1_repair_1/` (`repro.py`, `repro-{before,after}-py{311,315}.log`,
`test-trace-tooling-py{311,315}.log`, `test-adjacent-py{311,315}.log`, `test-registry-spdx-py311.log`).
Not changed: `design/editor/diagnostic-codes.json`, any shared record, any other lane's file.

# Verification

All commands from `~/Documents/primordial` with `PYTHONPATH=language` and
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`.

| Command | Result |
|---|---|
| `~/.local/bin/python3.11 language/reports/tooling_hardening_r1_repair_1/repro.py ~/.local/bin/python3.11 before-py311` | tracebacks ×8 (T1), 5 markers visible (T2), tracebacks ×4 (L1) — `repro-before-py311.log` |
| `.venv/bin/python …/repro.py …/.venv/bin/python before-py315` | T1/T2 as above; L1 `E_HOST_IO` ×2, loop root accepted — `repro-before-py315.log` |
| same two commands with labels `after-py311` / `after-py315` | T1 `E_JOURNAL` ×8, T2 `[]` visible by default / 5 with `--show-receipts`, L1 `E_HOST_IO` ×2 and loop root = absent root, no traceback — `repro-after-py3{11,15}.log` |
| `~/.local/bin/python3.11 -m unittest tests.test_trace tests.test_tooling_hardening -v` | first run **2 failures** (`bad-1` fixture, see above); after the fixture repair **23 passed**, 5.1 s — `test-trace-tooling-py311.log` (final run) |
| `.venv/bin/python -m unittest tests.test_trace tests.test_tooling_hardening -v` | first run **3 failures**, all my test expectations (3.15 message is sqlite's, `/var` → `/private/var`); pinned to the contract (code `E_HOST_IO`; root absolute and still named `loopdir`), rerun **23 passed**, 9.7 s — `test-trace-tooling-py315.log` (final run) |
| `~/.local/bin/python3.11 -m unittest tests.test_input_boundary tests.test_runtime_v1 tests.test_core tests.test_applications tests.test_durable_policy -v` | 83 tests, **81 passed, 1 failure + 1 error**, both the pre-existing `test_applications` `E_LOCK_REQUIRED` cases — `test-adjacent-py311.log` |
| `.venv/bin/python -m unittest` (same five files) | 83 tests, same two pre-existing failures — `test-adjacent-py315.log` |
| `~/.local/bin/python3.11 -m unittest tests.test_editor.DiagnosticTests.test_every_code_the_python_package_raises_is_registered tests.test_spdx_headers -v` | **7 passed** (registry unchanged; the new `repro.py` carries its SPDX header) — `test-registry-spdx-py311.log` |

The earlier failing logs were overwritten by the final runs; their failure texts are quoted above. Not
run: the full suite (integrator), `test_contracts`/`test_interop`/`test_providers` (no file they cover
changed), any live provider, VAL-E-LIVE, VAL-X-EVAL, any Rust build.

# Shared record snippets

For `VALIDATION.md` (under the night-session entry, after the `tooling_hardening_scrutiny_r1` row):

> ### Repair round 1 of `tooling_hardening_r1` (Claude) — receipt `reports/tooling_hardening_r1_repair_1.md`
>
> | Finding | Observed before (3.11 / 3.15) | After (both) |
> |---|---|---|
> | T1 SQL `NULL` in `g_events`/`g_intents`/`g_provider_receipts.address` (+ `g_reconciliations.receipt_id`) | `TypeError` traceback in both views | `E_JOURNAL "Malformed <row>: <column> is not text"` |
> | T2 `passphrase`/`jwt`/`assertion`/`otp`, URL-shaped dict key | visible by default | hidden; key printed as `…?$redacted`, listed as `…:key`; `--show-receipts` unchanged |
> | L1 `runtime-inspect`/`inspect --store <loop>` | `RuntimeError` traceback / `E_HOST_IO` | `E_HOST_IO` |
> | L1 capabilities `root` = loop dir | traceback / silently accepted | accepted like an absent root on every interpreter (native rule); every read under it `Err(E_FILE_READ)` |
> | Lane tests 3.11 / 3.15 | — | `test_trace` 18/18, `test_tooling_hardening` 5/5; adjacent `test_input_boundary`, `test_runtime_v1`, `test_core`, `test_durable_policy` green; `test_applications` keeps its two known `E_LOCK_REQUIRED` failures (durable_policy lane) |
>
> `tests/test_trace.py`'s `bad-1` fixture repointed to a permission-stopped run because typed inputs are
> now validated before the store opens (another lane); the mistyped case is pinned as `E_RUN_MISSING`.

For `BUGS_AND_ITERATIONS.md`:

> - Trace (repair after `tooling_hardening_scrutiny_r1`): nullable key columns (`address`, `receipt_id`,
>   `artifact`) are checked for text before any message is built → `E_JOURNAL`; `passphrase`/`jwt`/
>   `assertion`/`otp` redacted; URL-shaped dict keys stripped. Symlink loops: `inspect_general`,
>   `inspect_store` → `E_HOST_IO` on 3.11; a capabilities `root` loop is kept as an absolute path like the
>   native engine and fails closed on read. Still open: `test_applications`' two CLI minting tests need
>   `--lock` (durable_policy lane). Receipt `reports/tooling_hardening_r1_repair_1.md`.

For `REMEMBRANCE.md`:

> The repair round after the tooling-hardening validation closed three lows the same evening they were
> found, and each had the same shape: a check written for one malformed row (the JSON) stood next to a
> column the schema never promised to fill (the key), a redaction list that named generic words missed
> the credential names that contain none of them, and a path site called unreachable was one CLI flag
> away. The one judgement call — a capabilities root that is a symlink loop — went the way the native
> engine already goes: accept lazily, fail closed on every read, identical on every interpreter.

For `ops/STATUS.md` / `ops/RESUME.md`:

> `tooling_hardening_r1` repair 1 (Claude): T1, T2, L1 of `tooling_hardening_scrutiny_r1` fixed at root
> cause in `trace.py`, `general_runtime.py`, `runtime.py`, `capabilities.py`; lane tests green on 3.11
> and 3.15; `test_trace.py` fixture adapted to the typed-input change. Not committed; integrator runs
> the full suite; `test_applications` lock failures remain for the durable_policy lane.
