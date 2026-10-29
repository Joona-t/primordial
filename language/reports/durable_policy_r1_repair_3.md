# Repair receipt: lane `durable_policy_r1`, repair round 3

Written by Claude (Fable 5.1) on 2026-10-27 (11:40–12:10 local) on `claude/primordial-language-continue`, in a
working tree holding every lane's uncommitted edits (this repair touched only the files under Files Changed; other
lanes were idle). Input: `validation/durable_policy_revalidation_r2/report.md` (W1, M1, the `--timeout` text), read
as a claim and reproduced first. Binding texts: `ops/decisions/owner-decisions-2026-10-27.md`, `language/AGENTS.md`,
`ops/guides/implementation.md`, `ops/contracts/VAL-F-MIGRATION.md`, `VAL-F-LOCK.md`, `VAL-E-REPLAY.md`. Receipts
`reports/durable_policy_r1_repair_1.md` and `reports/durable_policy_r1_repair_2.md` read as claims. No earlier attempt
of this round had written anything (`reports/durable_policy_r1_repair_3.md` did not exist; no scratch directory existed).

Toolchain: `~/.local/bin/python3.11` (3.11.17, SQLite 3.53.1, Unicode 14.0) and `.venv/bin/python` (3.15.1, SQLite
3.54.1, Unicode 17.0); Homebrew cargo/rustc 1.99.1 with `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
`--offline --locked`; the native binary links the system `/usr/lib/libsqlite3.dylib` (3.54.0 Apple build). No network,
no paid API, no live trial, no git write, no full suite, no Lean. Scratch left under `/private/tmp/durable_policy_r1_repair_3/`
(two native binaries, the validator's package copied, per-case stores; about 12 MB). Disk stayed at 4 GiB free. Home
path written as `~` in every file saved under the repository (checked by grep). No new diagnostic code; the registry
was not edited. Evidence: `reports/durable_policy_r1_repair_3/`.

## Summary

All three defects reproduced against the working tree and all three are closed in it at root cause, with regression
tests on both engines (the legacy engine where it shares the code) and no assertion, oracle or contract weakened.
All three were product defects, not fixture errors; one of them (M1) also showed that the validator's implied oracle,
Python's `repr(str)`, is not stable between the two reference interpreters, so the fix defines the rendering instead
of imitating `repr`.

- **W1** The read-only surfaces of both engines (`run_exists`, which the lock policy consults before a lockless
  resume, and `runtime-inspect`) open a WAL-mode store that has no live WAL index `immutable=1`, the trace lane's
  rule, now one predicate `trace.no_live_wal_index`. A hand-made WAL store resumes on the native binary without a
  lock (was `E_HOST_IO "unable to open database file"`: the Apple SQLite build refuses a plain read-only open of a WAL
  store with no `-shm`), and `runtime-inspect` on either engine creates no `-wal`/`-shm`.
- **M1** One documented rendering for a valid text declaration on every engine (`runtime.declaration_repr`,
  `durable.rs::text_repr`): repr's quote choice, backslash/quote/tab/newline/return escaped, other C0 controls, DEL
  and C1 controls as `\xhh`, everything else literal. Fifteen texts render identically on reference 3.11, reference
  3.15 and native (two of fifteen did before).
- **`--timeout`** `cli.rs` says `"Positive deadline required"`, the reference `Budget`'s words (and the binary's own
  `process::Budget::new`), for `0`, `-1`, `inf`, `nan` and an unparsable value.

## Reproduced

Script `reports/durable_policy_r1_repair_3/repro.py` (one store per section, SHA-256 before/after, directory listing;
the validator's package copied from `/private/tmp/durable_policy_revalidation_r2/pkg`). Native binary compiled from
the working tree before any edit: `a914095d5a831ba6…`, the validator's own hash (`compile-before.log` in scratch
`logs/`). Output `repro-before.log`:

| Defect | Observed before the repair |
|---|---|
| W1 | General store minted by native with a lock, `migrate --to meta-1`, `PRAGMA journal_mode=WAL` (header bytes 18/19 = 2,2; Python's sqlite3 closed cleanly, no side files). Reference lockless resume `complete`, identical artifact; **native lockless resume `E_HOST_IO "unable to open database file"`**; native resume with `--lock` `complete` (and the Apple build keeps `-wal`/`-shm` after the read-write connection closes); **reference `runtime-inspect` rc 0 but leaves `-wal`/`-shm`**; **native `runtime-inspect` `E_HOST_IO`**. New identities with locks on both engines fine; the reference resumes native's identity, native cannot resume the reference's without a lock. With an undecodable declaration: reference `E_STORE_SEMANTICS`, native resume and inspect `E_HOST_IO` (before the declaration). Main-file bytes unchanged throughout. Root cause confirmed outside the product: `/usr/bin/sqlite3 -readonly w.sqlite 'SELECT …'` (Apple 3.54.0, the library the binary links) → `unable to open database file (14)` on the same store; `-readonly "file:…?immutable=1"` → succeeds, creates nothing; after any read-write open the Apple build keeps `-wal`/`-shm`, and with `-shm` present the plain read-only open succeeds. Python 3.11's SQLite 3.53.1 `mode=ro` succeeds and leaves `-wal`/`-shm` (a read-only connection cannot remove them). |
| M1 | General store minted by the reference, migrated; `semantics` set to each of 15 texts via `CAST(X'…' AS TEXT)` (`typeof` asserted `text`). `runtime-inspect` on reference 3.11, native and reference 3.15: `E_STORE_SEMANTICS` everywhere, **messages identical in 2 of 15** (`😀`, `other-engine`). Reference `repr`: `'\n'`, `'\\'`, `'\x7f'`, `'\x00'`, `'\x85'`, `"''"`, `'\t\r'`, `'\xa0'`, `'​'`, `' '`; native raw. **Reference 3.11 and 3.15 disagree with each other** on `U+1FA89` (`'\U0001fa89'` on 3.11, the character on 3.15: Unicode 14 vs 17), so `repr(str)` is not a cross-engine oracle. |
| `--timeout` | Fresh path, `--timeout 0`/`-1`/`nan`/`inf`, with and without `--lock`: reference `E_BUDGET "Positive deadline required"`, **native `E_BUDGET "Finite positive timeout required"`**; no file on either engine. (`abc`: reference argparse rc 2, native `E_BUDGET`; pre-existing, the validators' observation (a), not in this round.) |

## Fixed

**W1, reference (`primordial/trace.py`, `primordial/general_runtime.py`).** The trace lane's rule is factored into
`trace.no_live_wal_index(path)`: header bytes 18/19 say WAL, no `-shm`, no or an empty `-wal` → no connection is open
on the store, so an `immutable=1` read is consistent and creates no side file; `trace.open_read_only` uses it (same
behaviour as before). `general_runtime.read_only_uri(path)` builds `mode=ro` on the resolved path plus `&immutable=1`
under that predicate; `run_exists` and `inspect_general` connect through it. A missing file or a symlink loop is
left to sqlite3/`resolve_path` to refuse exactly as before (`test_tooling_hardening`'s loop test on 3.11 and 3.15).

**W1, native (`native_src/src/durable.rs`).** `open_read_only(path)`: the same rule (header read, `-wal` size, `-shm`
presence), opening `file:<percent-encoded canonical path>?immutable=1` with `SQLITE_OPEN_READ_ONLY | SQLITE_OPEN_URI`
when it holds and plain read-only otherwise; `run_exists` and `inspect_general` use it. Nothing changes for the
rollback-journal stores the engines write (they never take the immutable path).

**M1 (`primordial/runtime.py`, `native_src/src/durable.rs`).** `runtime.declaration_repr(declared)`: for `str` the
documented rendering; for anything else `repr` (so `UndecodableText` bytes stay `repr(bytes)`, byte-equal to native
since repair 2). `check_declared_meta` (legacy and general reference engines) uses it. Native: `python_repr(units,
prefix, escape_to)` over code units now yields both `bytes_repr` (`"b"`, escape to `0xff`) and `text_repr` (`""`,
escape to `0x9f`); `check_declared_meta` renders a valid text with `text_repr` instead of `format!("'{text}'")`.

**`--timeout` (`native_src/src/cli.rs`).** Both rejection sites say `"Positive deadline required"`.

**Tests (`tests/test_durable_policy.py`).** `clear_side_files` helper (removes `-wal`/`-shm` no connection holds,
with the reason). New `test_wal_mode_store_is_read_by_both_engines_without_creating_side_files`: both engines'
`runtime-inspect` on a WAL store with no live index create no file and change no byte; lockless resume on both
engines with the identical artifact, also with the side files a read-write connection left behind (the live-index
path); the lock policy still refuses a new identity without a lock with no file; an undecodable declaration is
`E_STORE_SEMANTICS` with one message on four surfaces, the read-only ones creating no file; `g_runs` and
`journal_mode` unchanged. New `test_valid_text_declaration_is_rendered_identically_by_every_engine`: fourteen texts,
the expected message computed in the test from the rule (not read from either engine), four surfaces per text, bytes
untouched; the legacy engine on the migrated seed with `"it's\n"`. New
`test_timeout_rejection_names_the_deadline_on_both_engines`: `0`, `-1`, `inf`, `nan` × lock/no lock, one code and
one message on both engines, no store.

A first version of the WAL test expected no `-wal`/`-shm` after the *resume* refusals on the undecodable declaration
too; the native resume is refused inside the engine's own read-write open (by design: inside the transaction, no page
written), whose WAL files the Apple build keeps, so the listing held `store.sqlite-shm`/`-wal`. The test now asserts
no file for the read-only inspections and bytes/identity for all four surfaces. The failing run is retained
(`test_durable_policy_and_migration-py311-first.log`), the rerun beside it.

**Design notes.** `design/migration.md` "Repair 3 (durable_policy_revalidation_r2 M1)" and `design/lockfile.md`
"Repair 3 (durable_policy_revalidation_r2 W1 and the `--timeout` text)".

Repro after all edits, binary `467a64986beebb71…` (`compile-after.log`, `repro-after.log`): W1 native lockless resume
`complete` with the identical artifact; reference and native `runtime-inspect` rc 0 and the directory unchanged
(`w.sqlite`, its backup); cross-engine resumes both ways; undecodable declaration `E_STORE_SEMANTICS` on all four
surfaces with one message; M1 **15/15** texts one message on reference 3.11, native and reference 3.15; `--timeout`
`0`/`-1`/`nan`/`inf` `"Positive deadline required"` on both engines, no file.

## Not fixed and why

- After a **read-write** connection (the resume itself, a new identity) the Apple SQLite build keeps `-wal`/`-shm`
  beside a WAL-mode store where Python's SQLite removes them. They belong to a WAL store and SQLite's rules forbid
  removing them while another connection may hold them; the product does not delete them. Documented in
  `design/lockfile.md`; the test clears them between phases and says why.
- A WAL store whose `-wal` holds frames but has no `-shm` is still read `mode=ro` on both engines (the only consistent
  read, as in the trace lane); on the Apple build in a read-only directory that open may fail `E_HOST_IO`. Not
  reachable from a store the engines wrote.
- Zero-width, format and unassigned code points in a valid text declaration are now shown literally on every engine
  (Python's `repr` escaped some of them on some interpreters). Deliberate: the rule is Unicode-database independent.
- Reference argparse `rc 2` for an unparsable `--timeout`/`--fuel`/`--max-calls` and a leading-dash run id vs native
  `E_BUDGET`/`E_RUN_ID`; NaN inputs; run-id/budget order; the `2**64` budgets: the validators' observations (a), (b),
  (e), unchanged and not in this round's list.
- `store-info`, `reconcile`, the legacy `inspect` and `trace` were not changed for W1: `trace` already applied the
  rule; the others were not named by the defect (`store-info` and `migrate` open read-write by design).

## Files Changed

- `language/primordial/trace.py` (`no_live_wal_index`; `open_read_only` uses it)
- `language/primordial/general_runtime.py` (`read_only_uri`; `run_exists`, `inspect_general` connect through it)
- `language/primordial/runtime.py` (`declaration_repr`; `check_declared_meta` uses it)
- `language/primordial/native_src/src/durable.rs` (`python_repr`, `bytes_repr`, `text_repr`, `open_read_only`;
  `check_declared_meta`, `run_exists`, `inspect_general` use them; imports)
- `language/primordial/native_src/src/cli.rs` (`--timeout` rejection text)
- `language/tests/test_durable_policy.py` (`clear_side_files`; three new tests)
- `language/design/migration.md`, `language/design/lockfile.md` (dated Repair 3 sections)
- New: `language/reports/durable_policy_r1_repair_3.md`, `language/reports/durable_policy_r1_repair_3/` (repro script,
  before/after logs, test logs including the retained failing first run)

Not touched: shared records (`VALIDATION.md`, `REMEMBRANCE.md`, `plan.md`, `BUGS_AND_ITERATIONS.md`, `ops/STATUS.md`,
`ops/RESUME.md`), the registry (no new code), validator evidence, fixtures, other lanes' files beyond the hunks above.

## Verification

`PY=~/.local/bin/python3.11`, `PY315=.venv/bin/python`, `PYTHONPATH=language`,
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`, from the repository root. Logs under
`reports/durable_policy_r1_repair_3/` unless noted.

| Command | Result | Log |
|---|---|---|
| `cd /private/tmp/durable_policy_r1_repair_3/pkg && $PY -m primordial compile main.prm --lock primordial.lock --output ../main-native-before --json` (before edits) | compiled, `binary_sha256 a914095d5a831ba6…` (the validator's) | scratch `logs/compile-before.log` |
| `$PY language/reports/durable_policy_r1_repair_3/repro.py before /private/tmp/durable_policy_r1_repair_3/main-native-before` | W1 native lockless resume and `runtime-inspect` `E_HOST_IO`, reference inspect leaves `-wal`/`-shm`; M1 2/15 identical; `--timeout` two texts; Apple `sqlite3 -readonly` fails on the same store | `repro-before.log` |
| same `compile` → `../main-native-after` (after edits) | compiled, `binary_sha256 467a64986beebb71…`, `runtime_sources_sha256 d97781462ba8ed4e…` | scratch `logs/compile-after.log` |
| `$PY … repro.py after … main-native-after` | W1 both engines resume and inspect, no file created by inspect; M1 15/15 identical (3.11, native, 3.15); `--timeout` one text; no store on rejection | `repro-after.log` |
| `$PY -m unittest language.tests.test_durable_policy language.tests.test_migration -v` (first run) | 22 tests, failures=1: my WAL test expected no WAL side files after the native resume refusal (see Fixed) | `test_durable_policy_and_migration-py311-first.log` |
| same, after the test correction | 22 tests OK (9 + 13) in 15.6 s | `test_durable_policy_and_migration-py311.log` |
| `$PY315 -m unittest language.tests.test_durable_policy language.tests.test_migration -v` | 22 tests OK in 23.3 s | `test_durable_policy_and_migration-py315.log` |
| `$PY -m unittest language.tests.test_native_durable language.tests.test_native_execution -v` | 26 tests OK (16 + 10) | `test_native_durable_and_execution-py311.log` |
| `$PY -m unittest language.tests.test_runtime_v1 language.tests.test_trace -v` | 44 tests OK (25 + 19) | `test_runtime_v1_and_trace-py311.log` |
| `$PY -m unittest language.tests.test_tooling_hardening -v` | 5 tests OK (the symlink-loop inspect test among them) | `test_tooling_hardening-py311.log` |
| `$PY315 -m unittest language.tests.test_tooling_hardening language.tests.test_trace -v` | 24 tests OK (5 + 19; 3.13+ loop path) | `test_tooling_hardening_and_trace-py315.log` |
| `$PY -m unittest language.tests.test_editor -k test_every_code_the_python_package_raises_is_registered -v` | 1 test OK (no new code emitted) | `test_editor-registry-py311.log` |

Not run: the full suite (integrator), Python 3.15 for the native and runtime_v1 files, `test_general_core`,
`test_applications`/`test_interop`/`test_distribution`, any Lean.

## Guidance Suggestions

- Validators comparing declaration messages across engines: the oracle for valid text is the rule in
  `design/migration.md` (Repair 3) / `runtime.declaration_repr`, not Python's `repr(str)`; for undecodable bytes it
  stays `repr(bytes)`.
- WAL probes: distinguish the read-only surfaces (`run_exists`, `runtime-inspect`, `trace`: no file created when the
  store has no live index) from the engines' read-write opens, after which the system SQLite may keep `-wal`/`-shm`.
  `/usr/bin/sqlite3 -readonly` on the same store shows which behaviour belongs to the library.

## Shared record snippets

For `VALIDATION.md` (implementation receipts table):

| Durable policy repair 3 (W1, M1, `--timeout` text of `durable_policy_revalidation_r2`) | `reports/durable_policy_r1_repair_3.md` | Both engines' read-only surfaces (`run_exists`, `runtime-inspect`) open a WAL-mode store with no live WAL index `immutable=1` (the trace lane's rule, one predicate `trace.no_live_wal_index`): a hand-made WAL store resumes on the native binary without a lock (was `E_HOST_IO` from the Apple SQLite build) and `runtime-inspect` creates no `-wal`/`-shm` on either engine; one documented rendering of a valid text declaration on legacy, reference and native (`declaration_repr`/`text_repr`; Python's `repr` differs between 3.11 and 3.15 and is not the oracle), 15/15 texts one message; `--timeout` rejection says `"Positive deadline required"` on both engines. Repro before/after on the real CLI and fresh native binaries; `test_durable_policy` 9/9 (three new tests) and `test_migration` 13/13 on 3.11 and 3.15; `test_native_durable` 16/16, `test_native_execution` 10/10, `test_runtime_v1` 25/25, `test_trace` 19/19, `test_tooling_hardening` 5/5 on 3.11 (`test_trace` and `test_tooling_hardening` also on 3.15) |

For `VALIDATION.md` (independent validation table, status column of `durable_policy_revalidation_r2`): W1, M1 and the
`--timeout` text addressed in the working tree by `reports/durable_policy_r1_repair_3.md`; awaiting revalidation.

For root `BUGS_AND_ITERATIONS.md`: W1 closed 2026-10-27 (read-only opens of a WAL store with no live index are
`immutable=1` on both engines; the Apple SQLite build keeps `-wal`/`-shm` after read-write opens, documented); M1
closed (one declaration rendering on every engine, Unicode-database independent); `--timeout` text closed. Open low:
Apple SQLite keeps WAL side files after the engines' read-write connections; argparse `rc 2` vs native `E_BUDGET`
for unparsable numbers.

For `REMEMBRANCE.md`:

### 2026-10-27 — Repair 3: whose behaviour is it

Three small things from the second revalidation, each a lesson in locating a difference. The WAL store that the
reference could resume and the binary could not was not a line of ours at all: the two engines link two SQLite
libraries, and Apple's refuses to open a WAL database read-only when nobody has built its index yet, while Python's
builds the index and leaves it lying there. Asking `/usr/bin/sqlite3` the same question settled it in one line. The
fix was already in the tree, written by the trace lane for its own surface: a store that has no index and an empty
log has no reader, so read it `immutable` and create nothing. It is now one predicate three callers share. The
rendering of a text declaration was the opposite kind of lesson: the validator took Python's `repr` as the thing the
binary should match, and `repr` turned out not to agree even with itself, because the two reference interpreters
carry different Unicode databases. When the oracle moves, write the rule down and make everyone follow the written
rule. The timeout text was simply two sentences for one refusal; the reference's `Budget` and the binary's own
`Budget` already agreed, and the CLI now says what they say.
