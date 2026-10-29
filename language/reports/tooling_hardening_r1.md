# Receipt: lane `tooling_hardening_r1`

Implementer receipt written by Claude on 2026-10-27 on `claude/primordial-language-continue`
(second machine). Scope: the four open defects the task named, in the files this lane owns.
Design first: `design/contracts.md` (new) and a dated section in `design/trace.md`. Evidence
under `reports/tooling_hardening_r1/`. No commit, no push, no full suite, no live or paid
call, no `PRIMORDIAL_LIVE_TRIAL`, no native build by this lane. Every claim below is one I
executed in this session; the integrator's full suite is still to run.

# Summary

- **D3 (proofs_revalidation_r1, medium) closed at root cause.** The finite-proof translator
  refused *true* obligations whose generated Lean left a binder unused because Lean's
  `unusedVariables` linter warning was promoted by `-DwarningAsError=true` before any kernel
  verdict. The generated source now carries `set_option linter.unusedVariables false` as its
  first option line; the command line keeps `-DwarningAsError=true`, so `sorry` and every
  other warning still fail, and the axiom check is untouched. The validator's six cases now
  prove and approve through the real CLI and the pinned Lean 4.35.0; the three wrong
  spec/code variants are still `E_CONTRACT_PROOF` with a kernel/elaborator message. The
  diagnostic now says when a linter, not the kernel, rejected a source.
- **Three trace lows closed.** Wrong-type JSON in `g_runs.identity`/`g_intents.identity` is
  `E_JOURNAL` (was `AttributeError` traceback); a reconciled, not yet resumed run reads
  `reconciled` (was `error`) and the adjudicated call carries its reconciliation; vendor
  API-key header spellings, spaced keys, unseparated compounds and URLs embedded in free text
  are redacted by a documented list, part set and compound-word set, with `idempotency_key`
  the one documented exception.
- **Symlink loops.** `contracts.py` (source, root, spec, authority, Lean), `providers.py`
  (Claude executable), `interop.py` (dependency, direct script, executable, registered file)
  and `lsp.py` (document URI, root URI, `--root`, imported-source paths) resolve through
  `general.checker.resolve_path`/`resolve_existing`, so Python 3.11/3.12 give the same
  diagnostic 3.13+ already gave: `E_HOST_IO` through the contract CLI, `OSError(ELOOP)` from
  the provider constructor, `E_FOREIGN_CONFIG`/`E_FOREIGN_IDENTITY` in interop, an error
  reply or the CLI's `E_HOST_IO` from the LSP. No accepted behaviour changed; a static test
  keeps a bare `resolve(strict=True)` out of the five modules.
- Two owned test files needed `--lock` for CLI-minted run identities because lane
  `durable_policy_r1` landed the owner's lock decision in the working tree while this lane
  ran; recorded under Verification.

# Implemented

## (1) contracts.py — unused binders (D3)

`proof_source` emits `set_option linter.unusedVariables false` immediately after
`namespace PrimordialContract`, before `maxRecDepth`/`maxHeartbeats` and every generated
`def`. `run_lean` is unchanged in what it runs (`lean -DwarningAsError=true Obligation.lean`,
60 s, `#print axioms` parsed, only `propext`/`Quot.sound`/`Classical.choice` admitted). Its
`E_CONTRACT_PROOF` message now begins "Lean rejected the generated source on a linter promoted
to an error (not a kernel verdict)" when Lean's output carries a linter note, and keeps "Lean
rejected the finite obligation" otherwise.

Why this cannot admit a false obligation (also in `design/contracts.md`): a linter is a
message pass over elaborated declarations and produces no proof term; each
`theorem obligation_n : (…) = true := by decide` is accepted only when `decide` evaluates the
proposition to `true` and the kernel checks the term, which no linter option influences. The
option lives in the generated text, so `proof_sha256` covers it and approvals bind the exact
source that was checked. Verified: with the option present, a false statement and a `sorry`
are still refused (`test_warnings_stay_errors_and_the_kernel_verdict_is_unchanged`); with the
option flipped back to `true`, the unused-binder case is refused with the new linter wording.

Consequence: every generated obligation changes by one line, so proof-bearing approvals made
before this change fail `check` with `E_CONTRACT_APPROVAL` (proof identity) until re-approved,
and `verifier_identity()` changed because `contracts.py` changed. The inventory obligation's
`proof_sha256` is now `98c6c71c…e331` (35 cases, proved); the committed
`reports/proofs_r2/inventory-obligation.lean` (`42964955…e55e`) is the earlier generator's
record and no longer equals a fresh `prove --output`.

## (2) trace.py — three lows

- `load_json(text, what, expect=None)`: a parsed value of the wrong type is
  `E_JOURNAL "Malformed <what>: expected a JSON object"`. Used for the run identity and each
  intent identity. Tested with `"s"`, `[]`, `7`, `null` in both tables.
- Status `reconciled`: `g_reconciliations` rows are indexed by address; a journaled call at a
  reconciled address carries `reconciliation: {receipt_id, authority_kind, provider_verified}`
  (text view: `reconciled=<receipt_id>`); when there is no result, no pending intent and the
  last journaled call's address was reconciled, status is `reconciled` with a reason naming
  the authority kind, `provider_verified`, "awaits resume" and the same-journal caveat shared
  with `paused`. After a real resume the run is `complete` and the call still shows its
  reconciliation. Documented in `design/trace.md`.
- Redaction: `normalize_key` folds whitespace and strips edge `_`; `REDACTED_KEYS` gains
  `x_goog_api_key`, `ocp_apim_subscription_key`, `anthropic_api_key`, `openai_api_key`,
  `x_auth_token`, `x_amz_security_token`, `subscription_key`, `signature`, `pin`;
  `REDACTED_PARTS` gains `key`, `keys`, `signature`; new `COMPOUND_WORDS` (`apikey`,
  `accesstoken`, `authtoken`, `sessiontoken`, `securitytoken`, `idtoken`, `refreshtoken`,
  `secretkey`, `privatekey`, `subscriptionkey`, `clientsecret`, `setcookie`) match the key
  with separators removed; `VISIBLE_KEYS = {'idempotency_key'}` keeps the documented
  exception. `redact_url` now strips userinfo, query and fragment from every URL inside a
  string value, whole or embedded in free text. `usage.tokens` stays visible. The store path
  in `open_read_only` goes through `resolve_path` too (unreachable hazard; canonical anyway).

## (3) Symlink loops

- `contracts.py`: `prepare` (root, source, spec), `run_lean` (Lean binary) and
  `authority_path` use `resolve_existing`; the CLI maps the resulting `OSError` to
  `E_HOST_IO` as on 3.13+. No approval is written.
- `providers.py`: `LocalCLIProvider.claude` uses `resolve_existing`; a loop is
  `OSError(errno.ELOOP)` on 3.11 as on 3.15 (library site; through the CLI `--provider claude`
  with only a self-referential `claude` on `PATH` is `E_PROVIDER_CONFIG` before any store or
  process, unchanged).
- `interop.py`: `verify_files` (aliases and registered files), dependency resolution, the
  executable and direct scripts use `resolve_existing`; the `except` clauses narrow from
  `(OSError, RuntimeError)` to `OSError` because the helper does the mapping (a genuine
  `RecursionError` now propagates instead of being labelled `E_FOREIGN_CONFIG`). The
  executable site, previously unguarded after `shutil.which`, now reports
  `E_FOREIGN_CONFIG "Executable unavailable"` on an unresolvable path.

## (4) lsp.py

`uri_path`, `Server.__init__` (`--root`) and the two imported-source resolves in `refresh`
use `resolve_path`. On 3.11 a loop document URI is now answered with `window/logMessage`
(notification) or a `-32602` error reply (request) and the server keeps serving; a loop
`rootUri` gets a `-32602` initialize error and the server stays alive, uninitialized; a loop
`--root` is the CLI's own `E_HOST_IO` before the server starts. On 3.13+ the non-strict
resolve tolerates a loop and the previous behaviour (document refused as not a regular file,
root accepted) is unchanged. Tests branch on the interpreter's behaviour explicitly.

# Left Undone

- `design/verification.md` still lists lexical bindings and named calls without mentioning the
  former linter exclusion or the new option line; it is not this lane's file. One sentence
  pointing at `design/contracts.md` is suggested for its owner.
- `reports/proofs_r2/inventory-obligation.lean` and `reports/proofs_r2.md` record the earlier
  generator's `proof_sha256`; left as history (another lane's receipt).
- `general_runtime.inspect_general` opens the store with a bare `Path(path).resolve()` (same
  3.11 hazard, unreachable in practice because the store must exist); not this lane's file.
- `capabilities.py` was named by `fgates_repair_1` as another `resolve(strict=True)` site; not
  in this lane's file list, not touched.
- LSP behaviour for a loop root differs by interpreter (3.11 refuses, 3.13+ accepts a root that
  is a loop); both are clean, neither crashes, and the tests pin each. Unifying would change
  3.13+ behaviour, which the task forbade.
- `trace_cli.py`, `contract_cli.py` and `ContractModel.lean` needed no change.
- Not run: the full suite (integrator), any live provider, VAL-E-LIVE, VAL-X-EVAL.

# Files Changed

Product: `language/primordial/contracts.py`, `language/primordial/trace.py`,
`language/primordial/interop.py`, `language/primordial/providers.py`, `language/primordial/lsp.py`.
Tests: `language/tests/test_contracts.py` (+3 tests), `language/tests/test_trace.py` (+3 tests,
vendor fixture, `--lock` on CLI-built stores), `language/tests/test_interop.py` (+1 test,
`--lock` on the two CLI runs), new `language/tests/test_providers.py` (3 tests), new
`language/tests/test_tooling_hardening.py` (3 tests).
Design: new `language/design/contracts.md`; dated section appended to `language/design/trace.md`.
Evidence: `language/reports/tooling_hardening_r1/` (`repro.py`, `repro-{before,after}-py{311,315}.{log,json}`,
seven unittest logs). No change to `design/editor/diagnostic-codes.json`: no new code is emitted
(`tests.test_editor.DiagnosticTests.test_every_code_the_python_package_raises_is_registered` → OK).

# Verification

Toolchain: `~/.local/bin/python3.11` (3.11.17), `.venv/bin/python` (3.15.1), pinned Lean
4.35.0 at `/private/tmp/primordial-proof-tools/…/bin/lean` (commit `eb6cafb7`), Rust/Cargo
1.99.1 for the interop fixture, `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
`PYTHONPATH=language`, repository root as cwd. Scratch: `/private/tmp/tooling_hardening_r1/`
(left in place). Disk free 14–17 GiB throughout.

Reproduction before any change (`reports/tooling_hardening_r1/repro.py <python> <label>`, real CLI,
real Lean), `repro-before-py311.log` / `repro-before-py315.log`:

| Site | 3.11 before | 3.15 before |
|---|---|---|
| D3: 6 true unused-binder cases, `contract prove` | all `E_CONTRACT_PROOF` | all `E_CONTRACT_PROOF` |
| D3: control / 3 wrong specs | `proved` / `E_CONTRACT_PROOF` | same |
| trace `g_runs.identity` = `"s"`, `[]`, `7`; `g_intents.identity` = `"s"`, `[]` | `AttributeError` traceback, exit 1 | same |
| trace after `reconcile --attest`, before resume | status `error` | `error` |
| vendor receipt markers visible by default | 8 of 12 (`x-goog-api-key`, `Ocp-Apim-Subscription-Key`, `anthropic-api-key`, `openai-api-key`, `api key`, `token `, `signature`, URL in free text) | same |
| contract `approve` with loop at source / root / spec / authority; `prove --lean loop` | `RuntimeError: Symlink loop` traceback ×5 | `E_HOST_IO` ×5 |
| `LocalCLIProvider.claude(executable=loop)` | `RuntimeError` | `OSError ELOOP` |
| interop registry: dependency / direct script / argv[0] loop; dependency became loop before a run; `verify_files` after loop | `E_FOREIGN_CONFIG` ×4, `E_FOREIGN_IDENTITY` (already clean) | same |
| LSP: didOpen loop doc; hover loop URI; loop `rootUri`; `--root loop` | `RuntimeError` traceback ×4, server dead | clean replies ×4 |

After the change (`repro-after-py311.log` / `repro-after-py315.log`): D3 six cases `proved`
(20 obligations in all), control `proved`, three wrong `E_CONTRACT_PROOF`; tampered identities
`E_JOURNAL` ×5; status after attest `reconciled`; vendor markers visible `[]`; contract loops
`E_HOST_IO` ×5 on both interpreters, no traceback; provider loop `OSError [Errno 62]` on both;
interop unchanged and clean; LSP: 3.11 didOpen/hover answered (4 and 3 replies, exit 0), loop
`rootUri` error reply (exit 1, no traceback), `--root loop` → `E_HOST_IO` (text mode, exit 1);
3.15 unchanged (exit 0 ×4).

Lane tests (exact commands; each log in `reports/tooling_hardening_r1/`):

| Command | Result |
|---|---|
| `python3.11 -m unittest tests.test_contracts -v` | **21 passed**, 19.4 s (`test-contracts-py311.log`) |
| `python3.11 -m unittest tests.test_trace -v` | **16 passed**, 3.6 s (`test-trace-py311.log`) |
| `python3.11 -m unittest tests.test_interop -v` (alone) | first run **1 failure**: pre-existing `test_extra_scope_duplicate_json_and_same_run_process_race` → both racing hosts `E_LOCK_REQUIRED` (lane `durable_policy_r1`'s working-tree policy, not this lane's change); after adding `lock` + `--lock` to that test: **15 passed**, 6.4 s (`test-interop-py311.log`, second run; the first run's log was overwritten by the second, the failure text is quoted here) |
| `python3.11 -m unittest tests.test_providers tests.test_tooling_hardening -v` | first run **2 failures**, both wrong expectations of mine (hover text is `x: I64`; `lsp --root loop` prints `E_HOST_IO` as text to stderr, not JSON); corrected, rerun **6 passed**, 0.25 s (`test-providers-tooling-py311.log`, second run) |
| `.venv/bin/python -m unittest tests.test_contracts -v` | **21 passed**, 18.5 s (`test-contracts-py315.log`) |
| `.venv/bin/python -m unittest tests.test_trace tests.test_providers tests.test_tooling_hardening -v` | **22 passed**, 6.6 s (`test-trace-providers-tooling-py315.log`) |
| `.venv/bin/python -m unittest tests.test_interop -v` (alone) | **15 passed**, 6.4 s (`test-interop-py315.log`) |
| `python3.11 -m unittest tests.test_editor.DiagnosticTests.test_every_code_the_python_package_raises_is_registered` | OK (registry unchanged; read-only safeguard, not a lane test file) |

The HTTP fixture's 3 s startup window was not hit in any run. `tests.test_contracts` refuses
without Lean (first test asserts the pinned binary; every proof call passes `LEAN`), it does
not skip. `language/apps` received no lockfile (tests write locks to their temp dirs with
`lock --output`).

# Guidance Suggestions

- When promoting warnings to errors in a proof toolchain, decide per linter what a warning
  means for soundness; `unusedVariables` has no soundness role and belongs inside the hashed
  generated source, not on the command line, so the proof identity records it.
- A policy change in one lane (`--lock` for new identities) silently broke CLI-driven tests in
  other lanes' files; a lane that changes CLI preconditions should list the CLI-driving tests
  it did not own in its Left Undone, and the integrator should expect such repairs.
- Status derivations from a journal should enumerate every writer of that journal
  (`reconcile()` was a writer the trace rule did not know).
- A redaction heuristic needs a documented exception list as much as a documented match list;
  `idempotency_key` is the example.

# Shared record snippets

For `VALIDATION.md` (new subsection under the night-session entry):

> ### Tooling hardening (lane `tooling_hardening_r1`, Claude) — receipt `reports/tooling_hardening_r1.md`
>
> | Check | Observed result |
> |---|---|
> | D3 (`proofs_revalidation_r1`): six unused-binder obligations through `contract prove` with Lean 4.35.0 | before: all `E_CONTRACT_PROOF`; after `set_option linter.unusedVariables false` in the generated source: all `proved`, 20 obligations, axioms `propext` only; wrong spec/code variants still `E_CONTRACT_PROOF`; `sorry` and a false statement still refused under `-DwarningAsError=true` |
> | Trace lows (`trace_revalidation_r1`) | tampered `identity` rows `E_JOURNAL` (no traceback); reconciled-not-resumed run `reconciled`; 12 vendor/compound/embedded-URL markers hidden by default, shown with `--show-receipts`; `idempotency_key` kept visible by documented exception |
> | Symlink loops on Python 3.11.17 through the real CLI | contracts ×5 `E_HOST_IO`; provider `OSError(ELOOP)`; interop `E_FOREIGN_CONFIG`/`E_FOREIGN_IDENTITY`; LSP answers instead of dying; identical to 3.15.1 where 3.15 already passed |
> | Lane tests, Python 3.11 / 3.15, Rust, Lean | `test_contracts` 21/21 both; `test_trace` 16/16 both; `test_interop` 15/15 both (alone); `test_providers` 3/3 and `test_tooling_hardening` 3/3 both |
>
> Limits: existing proof-bearing approvals are invalidated by the generator change (designed);
> `verifier_identity` changed; full suite not run by the lane; no independent validation yet.

For `REMEMBRANCE.md`:

> Tooling hardening (per `reports/tooling_hardening_r1.md`): the proofs validator's D3 was a
> lint, not the kernel, refusing true theorems; the fix is one option line inside the hashed
> generated source, with the argument for why a linter cannot admit a false obligation written
> down before the code. The trace learned that `reconcile()` is a journal writer its status rule
> had not met, and that a redaction list needs its exceptions documented as carefully as its
> matches. Four modules that still called `Path.resolve(strict=True)` directly now share the one
> resolver `fgates_repair_1` put in the checker, and a static test keeps it that way.

For `BUGS_AND_ITERATIONS.md`:

> - Contracts: finite-proof translator refused true obligations with unused binders
>   (`unusedVariables` lint under `warningAsError`); fixed in the generated source, D3 closed,
>   approvals re-bound (`reports/tooling_hardening_r1.md`).
> - Trace: non-dict `identity` rows → `E_JOURNAL`; reconciled-not-resumed → `reconciled`;
>   vendor API-key spellings, spaced keys, compounds and embedded URL queries redacted.
> - Symlink loops on Python 3.11/3.12 in `contracts.py`, `providers.py`, `interop.py`, `lsp.py`
>   now take the OSError path via `general.checker.resolve_path`. Still open outside the lane:
>   `general_runtime.inspect_general`, `capabilities.py`.

For `ops/STATUS.md` / `ops/RESUME.md`:

> Lane `tooling_hardening_r1` (Claude): D3 of VAL-D-CONTRACTS and the three VAL-F-TRACE lows
> closed; symlink-loop tracebacks removed from contracts/providers/interop/lsp; lane tests green
> on 3.11 and 3.15; `test_trace.py`/`test_interop.py` updated for the `--lock` policy. Not
> committed; integrator runs the full suite; re-validation is the validator's call.
