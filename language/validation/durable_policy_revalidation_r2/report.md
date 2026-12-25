# Independent revalidation (round 2): lane `durable_policy_revalidation_r2`

Validator: Claude (Fable 5.1), 2026-10-27 (10:45–11:05 local), on `claude/primordial-language-continue` (HEAD `8f8b89b`,
working tree holding every lane's uncommitted edits). Revalidation of
`validation/durable_policy_revalidation_r1/report.md` after the repair receipted in `reports/durable_policy_r1_repair_2.md`.
Targets: **VAL-F-MIGRATION**, **VAL-F-LOCK**, **VAL-E-REPLAY** as affected by the owner decisions of 2026-10-27 ("Store
semantics enforcement": enforce it; "Lockfile policy for durable runs": require `--lock` for new identities), plus defects
**O1** (`native_revalidation_r1`), **D5** (`fgates_revalidation_r1`), and the earlier lanes' **N1–N5**. Receipts read as
claims, never as evidence: `reports/durable_policy_r1.md`, `reports/durable_policy_r1_repair_1.md`,
`reports/durable_policy_r1_repair_2.md` and their evidence directories.

Product read-only: nothing under `primordial/`, `tests/`, `benchmarks/`, docs or receipts was edited; the earlier reports
were not modified. Everything here is under `language/validation/durable_policy_revalidation_r2/` (this report, two new
probes `probe_n4_n5.py` and `probe_adhoc.py`, round-2 copies of the five round-1 probes and the shell script with only the
lane path changed, logs and JSON results) and scratch under `/private/tmp/durable_policy_revalidation_r2/` (left in place,
about 146 MB including a 16 MiB input file and the compiled binary). No commit, no network, no paid API, no live trial, no
full suite. Toolchain: `~/.local/bin/python3.11` (3.11.17), `.venv/bin/python` (3.15.1), Homebrew cargo/rustc 1.99.1 with
the shared target dir, `--offline --locked`. Disk never went below 5 GiB free. Home path written as `~` in every saved file.

## Verdict per target

| Target | Verdict | Basis (my own probes on the real CLI, the legacy runtime and a freshly compiled native binary) |
|---|---|---|
| VAL-F-MIGRATION | **PASS** | **N5 closed on all three engines** (§3): 15 undecodable byte strings (receipt's `ff00fe`, quote mixes, lone continuation, truncated, overlong NUL, UTF-8-encoded surrogate, over-range, five-byte, right value ± one bad byte, all 256 byte values, 1 KiB of `ff`) in the `semantics` cell and `ff00fe` in the `format` cell: reference `run` (resume), `run` (new id, verified lock), `runtime-inspect`, `reconcile --attest` and native the same four surfaces all `E_STORE_SEMANTICS`, every message byte-equal to `'Store declares <key> ' + repr(bytes) + '; this engine is …'` computed by my script (not read from the product), empty stderr, bytes unchanged, no sidecar, no identity minted; `store-info` exit 0 with `{"invalid_utf8_hex": …}`, `status: unknown`, `semantics_conflict`; `migrate` `E_STORE_SEMANTICS` without traceback; legacy engine on the migrated seed the same with `this engine is 0.1.0`; restored, both engines resume with the identical artifact and `store-info` equals the baseline (logical hash included). A BLOB and an undecodable text of the same bytes get distinct renderings and distinct logical hashes. Undecodable keys and `store_migrations` cells are described; a never-migrated store with an undecodable *data* cell still migrates with a verified, reusable backup (`--fault before-commit` leaves the seed bytes). The adjacent `require_migratable` traceback is gone (BLOB/undecodable/NULL declaration on an unknown-schema store → `E_STORE_SEMANTICS`/`E_STORE_SCHEMA`, no `TypeError`). Round-1 probes re-run unchanged: 9 text/BLOB tamperings × 11 surfaces × 3 engines (176/194; the 18 marks are my known wrong expectation, §5 (g)), 24 folded/relative/symlink sidecar spellings refused before any write and in-transaction backup loss rolled back (68/68), `store-info` on BLOB/INTEGER/REAL/NULL (60/60), never-migrated fixture and Codex dump **byte-identical** `git archive HEAD` vs working tree (§6). |
| VAL-F-LOCK | **PASS** | Round-1 lock probe re-run on both engines against the fresh binary: new identity without `--lock` → `E_LOCK_REQUIRED`, one message, no file (fresh path, existing store, legacy store, directory, dangling symlink, 8 concurrent lockless processes per engine); verified lock → `complete`; resume with/without lock on either engine and across engines identical; 16 tampered-lock arrangements refuse with no store; `compile --lock` valid compiles, tampered/other-closure → no binary; `check`/`compile` without lock unchanged; legacy `--lock` `E_ARGUMENT`; 8 racers for one id → one identity. 114/125; the 5 marks are the documented native limit (a binary cannot re-read module bytes: T3/T9) and one code-name difference (T7), identical to round 1 (§7). Native `--fault-config`/`--child-grants` are read after the lock policy and before the store opens: malformed → `E_CONFIG`/`E_HOST_IO` with a lock, `E_LOCK_REQUIRED` without, no store either way (§4 F). |
| VAL-E-REPLAY | **PASS** | **N4 closed** (§2): `--max-calls -1` is `E_BUDGET "Nonnegative integer budgets required"` on both engines with and without `--lock`, no file on a fresh path (also `--max-output-bytes -1`, `--timeout 0/-1`, `--max-calls -1` + bad run id, `--max-calls -1` + `--fuel 0`: one code on both engines); 32 rejections per engine on an existing store leave bytes unchanged, no sidecar, `g_runs == ['ok']`, and `ok` still resumes; Python 3.15 agrees. Round-1 inputs probe re-run: 27 rejected invocations × both engines × with/without lock → no store file and no other file in 108/108 runs; corrected invocation completes; cross-engine rejections do not burn the id; codes agree for 24 of 27 (`max-calls -1` now agrees; the three remaining are the pre-existing argparse `rc 2` for `--fuel abc` and a leading-dash run id, NaN, and the disclosed run-id/budget order). Replay identity holds (resume identical; changed inputs `E_RUN_MISMATCH`); after an undecodable refusal, each engine resumes the other's identity with identical artifacts (§4 X). New low **W1** (§5) concerns a hand-made WAL store and does not fail the target. |

## Earlier defects: closed or open

| Defect | Status | What I observed |
|---|---|---|
| **N4** (`durable_policy_revalidation_r1`): native judged `--max-calls` after the lock policy | **Closed** | `n4_n5.log` N4.0: `--max-calls -1` without `--lock` on a fresh path → `E_BUDGET` on native (was `E_LOCK_REQUIRED`), same message as the reference; four runs, no file; `inputs_o1_n3.log` code table row `max-calls -1` all four columns `E_BUDGET`; doubly faulty invocations (`+ bad run id`, `+ fuel 0`) name `E_BUDGET` on both engines. |
| **N5** (`durable_policy_revalidation_r1`): non-UTF-8 TEXT `store_meta` value → `E_HOST_IO` on the reference, caught `E_NATIVE_PANIC` on native | **Closed** | `n4_n5.log` N5.0–N5.15, N5.B, N5.L, N5.U; `storeinfo_n2.log` H7/H7g: `E_STORE_SEMANTICS` on reference, native and legacy engines with one byte-equal message, empty stderr (no panic text), bytes unchanged, `store-info` rc 0 describing `invalid_utf8_hex`, `migrate` refuses. |
| Adjacent (repair 2): `require_migratable` `TypeError` on a dict-rendered declaration on an unknown-schema store | **Closed** | `n4_n5.log` N5.U: BLOB and undecodable declarations on a store with an extra table → `migrate` `E_STORE_SEMANTICS`, empty stderr; NULL → `E_STORE_SCHEMA` (declaration `None` passes the semantics guard; schema unknown), empty stderr. |
| **N1** (`durable_policy_scrutiny_r1`): folded sidecar spellings | **Still closed** | `sidecar_n1.log` 68/68: 13 folded spellings, exact, relative, directory-case, symlink variants refused before any write; non-sidecar siblings migrate; in-transaction backup loss rolls back; four concurrent migrations → one `migrated`. |
| **N2**: `store-info` traceback on a BLOB value | **Still closed** | `storeinfo_n2.log` 60/60: BLOB value/key/columns, INTEGER, REAL, NULL described with rc 0 and empty stderr. |
| **N3**: rejected `--inputs` mints a dead identity | **Still closed** | `inputs_o1_n3.log`: nine malformed inputs × both engines × with/without lock → no file; corrected invocation completes; existing store unchanged. |
| **O1** (`native_revalidation_r1`): rejected host bounds open the store | **Still closed** on both engines | `inputs_o1_n3.log` I0–I10/E0–E10, `n4_n5.log` N4.*: no file on a fresh path, bytes and `g_runs` unchanged on an existing store. |
| **D5** (`fgates_revalidation_r1`): `--backup <store>-journal` accepted | **Still closed** | `sidecar_n1.log` F1–F3, F7: exact and folded spellings refused before any write; a backup that vanishes or changes inside the transaction rolls back. |

## 1. What I read, what I treated as claims, and the setup

`language/AGENTS.md`, `ops/decisions/owner-decisions-2026-10-27.md`, `ops/guides/validation.md`, the three contracts, the
latest sections of `REMEMBRANCE.md` and `VALIDATION.md`, the round-1 report and its probes, the three receipts, the dated
"Repair 2" sections of `design/migration.md` and `design/lockfile.md`, and the product code the repair names:
`runtime.UndecodableText`/`tolerant_text`/`check_declared_meta`, `migration.displayable`/`describe_connection`/
`logical_hash`/`require_migratable`, `cli.rs::execute` (budget order), `durable.rs::bytes_repr`/`check_declared_meta`.

Receipt claims re-run as claim checks (not my verdict basis): `test_durable_policy` + `test_migration` → 19 tests OK on 3.11
(30.5 s, `lane_test_durable_policy_migration_py311.log`) and on 3.15 (36.9 s, `…_py315.log`); `test_native_durable` → 16
tests OK on 3.11 (9.0 s, `lane_test_native_durable_py311.log`). Not re-run: `test_native_execution`, `test_runtime_v1`, the
registry test, the full suite.

Setup (`/private/tmp/durable_policy_revalidation_r2/pkg/`): the round-1 package copied unchanged (`main.prm` sha
`9c99a195…`, `util.prm` `2018c3b9…`, `caps.json`, `primordial.lock` with `lock_hash e9e44585…7b50`); `check --lock` →
`checked`, closure `d9fcf6f0…cdf98`. `compile --lock` from the working tree → `main-native`, SHA-256
**`a914095d5a831ba6…1bb2`** — the same hash the repair receipt records for its post-fix binary (`compile-after.log`), so
the binary I exercised is the one the working tree's sources produce (`runtime_sources_sha256 5f04b06c…65a9`;
`logs/setup_compile.log` in scratch). The binary always runs with `PATH=/nonexistent`.

## 2. N4 (`probe_n4_n5.py` → `n4_n5.log`, `n4_n5_results.json`; the N4 "FAIL" marks are explained below)

Fresh path, both engines, with and without `--lock`, directory listing before/after:

| Invocation | reference lock / no lock | native lock / no lock | file created |
|---|---|---|---|
| `--max-calls -1` | `E_BUDGET` / `E_BUDGET` | `E_BUDGET` / `E_BUDGET` ("Nonnegative integer budgets required" on all four) | none |
| `--max-output-bytes -1` | `E_BUDGET` ×2 | `E_BUDGET` ×2, same message | none |
| `--timeout 0`, `--timeout -1` | `E_BUDGET` ×2 ("Positive deadline required") | `E_BUDGET` ×2 ("Finite positive timeout required") | none |
| `--max-calls -1` + run id `bad id` | `E_BUDGET` ×2 | `E_BUDGET` ×2 | none |
| `--max-calls -1 --fuel 0` | `E_BUDGET` ×2 | `E_BUDGET` ×2 | none |
| `--max-calls 1.5`, `--max-calls abc` (record) | argparse usage error, rc 2 | `E_BUDGET` | none |
| `--max-calls 2**64`, `--max-output-bytes 2**64` (record) | accepted (`complete` with lock; `E_LOCK_REQUIRED` without) | accepted (native `counter` saturates at `u64::MAX`) | with lock only |

Existing store minted with `ok` on each engine: the first four rows × run id `ok`/`new` × lock/no lock (32 rejections per
engine) leave the bytes unchanged, no sidecar, `g_runs == ['ok']`, and `ok` then resumes `complete` without a lock.
Python 3.15: `--max-calls -1` without lock, fresh path → `E_BUDGET`, no file.

The two "FAIL" marks N4.2/N4.3 are my check demanding one *message* for `--timeout`: the codes agree (`E_BUDGET`), the
texts differ ("Positive deadline required" vs "Finite positive timeout required"); pre-existing, outside N4 (observation
(d) in §5). The four marks N4.8/N4.9 are my "record" expectation of no file for `2**64`, which both engines accept (and
then create the store, as any accepted locked run does); engines agree, no defect.

## 3. N5 (`probe_n4_n5.py` → `n4_n5.log`; 657 PASS in the file, the 5 N5 "FAIL" marks are explained below)

General store minted by the reference (`ref-1`, lock) and the native binary (`nat-1`, lock), same artifact; `migrate --to
meta-1`; `store-info` baseline `known`. For each byte string, `UPDATE store_meta SET value=CAST(X'…' AS TEXT)` (my script
asserts `typeof` = `text` and that the bytes are *not* valid UTF-8 before judging), then eight engine surfaces, `store-info`,
`migrate`, the legacy engine, restore.

| Byte string (hex) | 8 engine surfaces | message = computed `repr` | `store-info` | `migrate` |
|---|---|---|---|---|
| `ff00fe`, `27225c09ff`, `22ff`, `0a0d7f80`, `80`, `c3`, `c080`, `eda080`, `f4908080`, `f888808080`, `primordial-general-1`+`ff`, `ff`+`primordial-general-1`, all 256 byte values, `ff`×1024 (semantics); `ff00fe` (format) | `E_STORE_SEMANTICS`, rc 1, empty stderr, bytes unchanged, no sidecar, `g_runs` unchanged (15 × 8 = 120 runs) | byte-equal on reference and native, including the 256-byte and 1 KiB strings | rc 0, `{"invalid_utf8_hex": …}`, `unknown`, `semantics_conflict: true`, empty stderr | `E_STORE_SEMANTICS`, no traceback |
| both cells (`format` `fe`, `semantics` `ff`) | `E_STORE_SEMANTICS`, one message naming `format b'\xfe'` first on both engines | — | — | — |
| `5c5c2722` (my mistake: `\\'"` **is** valid UTF-8) | `E_STORE_SEMANTICS` on all eight | reference `repr(str)` vs native raw: differ (see §5 (c)) | describes the text, conflict flagged | refuses |

The legacy engine on the general store answers `E_STORE_SCHEMA` (user_version 2 checked first) for every case, bytes
unchanged. Restored: reference and native resume with and without lock → identical artifact; `store-info` identical to the
baseline except `file_sha256` (my UPDATEs rewrote pages; `logical_sha256` and every other field equal — the N5.C "FAIL"
mark). BLOB vs undecodable text of `ff00fe`: `blob_hex` vs `invalid_utf8_hex`, logical hashes `9a8007ee…` vs `521e19c0…`
(distinct, as the design note claims); the BLOB is refused by both engines.

**Keys.** `semantics`+`ff` as an undecodable key and `semantics` as a BLOB key: both engines open and resume (the row is not
the engine's key; design: a missing row passes), the two engines agree, `store-info` lists the key as its `repr`
(`b'semantics\xff'`, `b'semantics'`), sets `semantics_conflict: true`, and `migrate` refuses `E_STORE_SEMANTICS`.

**Legacy store.** Seed migrated, then `semantics` `ff00fe` and `format` `c080`: legacy `run` (resume), `run` (new id),
`inspect` → `E_STORE_SEMANTICS` with the computed message (`this engine is 0.1.0` / `primordial-core-1`), no traceback;
reference and native general surfaces `E_STORE_SCHEMA` (user_version 1 first); `store-info` describes; `migrate` refuses;
restored `inspect` equals the baseline and the run resumes `paused`. Undecodable `migrated_by` key and
`store_migrations.backup`/`tool_version`: `store-info` rc 0 (`b'\xff'`, `invalid_utf8_hex`), `status: known`; legacy
`inspect` opens; `migrate` reports `unchanged`.

**Data cells.** Never-migrated seed with `artifacts.body` set to `ff00fe` as TEXT: `store-info` rc 0, `known`, empty stderr
(`logical_hash` runs under `tolerant_text`); `migrate --fault before-commit` → `E_MIGRATION_INTERRUPTED`, seed bytes, a
reusable `.pre-meta-1.bak` only; `migrate` → `migrated`, `backup_status: reused`, backup exists with the receipt's hash,
post logical hash equals `store-info`'s. Legacy `inspect` still opens (it does not read bodies).

**Unknown schema** (extra table, `store_migrations` emptied): BLOB and undecodable declarations → `migrate`
`E_STORE_SEMANTICS` with empty stderr (the `TypeError` traceback of the repair's "found beside N5" is gone); NULL (table
rebuilt without `NOT NULL`) → `migrate` `E_STORE_SCHEMA` (the N5.U "FAIL" mark: my expectation; `declared is None` passes
the semantics guard by design and the schema is unknown; both refuse without mutation). Legacy `inspect`
`E_STORE_SEMANTICS`, reference/native `runtime-inspect` `E_STORE_SCHEMA`, no traceback or panic anywhere.

**Python 3.15** (`.venv`): mint, migrate, `ff00fe` → `run` resume `E_STORE_SEMANTICS` with the computed message,
`store-info` `invalid_utf8_hex`, `migrate` refuses.

## 4. Fresh adversarial pass (`probe_adhoc.py` → `adhoc.log`, `adhoc_results.json`; 74 PASS, 0 FAIL, 19 NOTE)

**W — WAL-mode store** (round 1 left WAL untested). General store migrated, then `PRAGMA journal_mode=WAL` (sqlite3
closed cleanly, no sidecars). Valid declaration: reference resume `complete`; **native lockless resume `E_HOST_IO "unable
to open database file"`** (the read-only `run_exists` open of a WAL store with no `-shm`); reference and native
`runtime-inspect` succeed and **leave `-wal`/`-shm` behind**. Undecodable declaration: reference resume/new id
`E_STORE_SEMANTICS` with no sidecars left; native resume `E_HOST_IO` (same open failure, before the declaration); native
new id with lock `E_STORE_SEMANTICS` (the lock path skips `run_exists`); `runtime-inspect` on both `E_STORE_SEMANTICS`
with `-wal`/`-shm` left; `store-info` and `migrate` refuse with them present. Main-file bytes unchanged in every run. The
product never creates a WAL store; recorded as **W1** in §5.

**R — read-only file (0444) with an undecodable declaration**: reference and native `run` resume `E_HOST_IO` (cannot
open read-write; before the declaration), `runtime-inspect` on both `E_STORE_SEMANTICS`, `store-info` rc 0, `migrate`
`E_STORE_SEMANTICS`; no traceback, no panic, bytes unchanged, directory unchanged.

**F — native-only `--fault-config` / `--child-grants`**: not-JSON → `E_CONFIG`, missing file → `E_HOST_IO`, each with a
lock and no store created; without a lock `E_LOCK_REQUIRED` (config files are read after the lock policy, before
`DurableHost::open`); on an existing identity a malformed config leaves bytes and `g_runs` unchanged. The reference CLI
has no such flags (argparse rc 2, no file).

**V — `store_meta` as a VIEW** over a table with alien rows: both engines open and resume (the check keys on
`sqlite_master type='table'`; engines agree), `store-info` lists the extra table and `status: unknown`, `migrate`
`E_STORE_SCHEMA`. No crash. Observation only: a view is not a declaration either engine writes.

**X — cross-engine identities around an undecodable refusal**: native mints `n1`, reference mints `p1`, migrate, `format`
= `eda080`: reference resuming `n1`, native resuming `p1`, and new identities with locks on both → `E_STORE_SEMANTICS`,
`g_runs == ['n1', 'p1']`; restored, reference resumes `n1` and native `p1` with the identical artifacts, and native mints
`q2`.

## 5. Defects and observations from this pass

**W1 — a WAL-mode store cannot be resumed by the native binary without a lock, and `runtime-inspect` on either engine
leaves `-wal`/`-shm` behind (VAL-E-REPLAY parity; low; pre-existing; outside the owner decisions).** `durable::run_exists`
opens the store read-only; on a WAL database with no `-shm` that open fails (`E_HOST_IO "unable to open database file"`)
while the reference's `mode=ro` open succeeds, so a valid WAL store resumes on the reference and not on native (with
`--lock` the native path skips `run_exists` and resumes). Both engines' `runtime-inspect` create and keep `-wal`/`-shm`.
The engines never put a store into WAL mode themselves; the trace lane handled WAL for its own surface. Fix shape: open
`run_exists` read-write (as the engine is about to anyway) or document that stores must stay in rollback-journal mode.
Severity low. `product_defect: true` (a code or doc change closes it).

**Observations, not defects.** (a) Reference `--fuel abc`, `--max-calls 1.5/abc` and `--run-id -x` are argparse usage
errors (rc 2, no JSON); native answers `E_BUDGET`/`E_RUN_ID`; no file in any case (round 1 (a)). (b) `{"text": NaN}` and the
run-id/budget order: unchanged from round 1. (c) **Valid** text declarations containing `'`, `\n`, `\\`, `\x7f`, `\x00`,
`\x85` or the right value plus a trailing NUL: same code `E_STORE_SEMANTICS` on both engines, reference message
`repr(str)` (escaped), native raw text; the repair's "Not fixed" names only the quote case, the class is any non-printable
or escaped character; an emoji renders identically. Recorded as low defect **M1** in the structured verdict because only a
product change closes it; the repair receipt knowingly declined the quote case. (d) `--timeout 0/-1`: `E_BUDGET` on both,
texts differ. (e) `--max-calls`/`--max-output-bytes` ≥ 2**64 accepted by both (native saturates); budgets are not identity.
(f) NULL declaration on an unknown-schema store: `migrate` `E_STORE_SCHEMA` where a known schema answers
`E_STORE_SEMANTICS`; both refuse before mutation. (g) The `semantics.log` 18 marks: legacy engine on the general store
answers `E_STORE_SCHEMA` (user_version first) where my inherited script expected `E_STORE_SEMANTICS` — my wrong
expectation, retained.

## 6. Never-migrated stores behave exactly as before (`probe_legacy_unchanged.sh` → `legacy_unchanged.log`)

`git archive HEAD language` and the working tree, each on its own copy of the committed fixture (`bffc5f60…5380`):
`store-info` read-only (file SHA unchanged, logical `2a2644cd…131e` both); resume 1 → `paused` 7/8; resume 2 →
`complete` 8/8 receipt `sha256:c226a9d8…59db` step 5; replay 3 identical; `inspect` **identical** (`528564b7…2cca`),
`.dump` **identical** (`76d8a89e…fa07`), resulting store files **byte-identical** (`cmp`; `edaa6a24…0590`). Codex's SQL dump
rebuilt (`66157bc0…797c`): `legacy` resumes to `complete` 4/4; new id `second` on the never-migrated store → `paused` 2/4;
dumps identical (`dc873139…8c8e`). `store-info` on the committed fixture itself leaves it at `bffc5f60…5380`.

## 7. Round-1 probes re-run against the fresh binary

| Probe | Result | Change since round 1 |
|---|---|---|
| `probe_semantics.py` → `semantics.log` | 176/194 (18 marks §5 (g)) | none; messages word-for-word identical for text values |
| `probe_lock.py` → `lock.log` | 114/125 (T3/T9 native cannot re-read module bytes, documented; T7 code-name) | none |
| `probe_inputs_o1_n3.py` → `inputs_o1_n3.log` | 248/259 (10 marks: argparse rc 2 ×6 lines, NaN, order; `max-calls -1` now agrees) | **N4 row closed**; 17 MiB input → `E_LIMIT "Host input file exceeds 16 MiB"` on both engines (owner decision) |
| `probe_sidecar_n1.py` → `sidecar_n1.log` | 68/68 | none |
| `probe_storeinfo_n2.py` → `storeinfo_n2.log` | 60/60 (H7 was the N5 mark; now `E_STORE_SEMANTICS` on every surface) | **N5 closed** |

## Shared record snippets

For `VALIDATION.md` (independent validation table): `durable_policy_revalidation_r2` — VAL-F-MIGRATION **PASS** (N5
closed: 15 undecodable byte strings + format cell → `E_STORE_SEMANTICS` on legacy, reference and native with one message
equal to a validator-computed `repr(bytes)`, `store-info` describes, `migrate` refuses; adjacent `require_migratable`
traceback gone; N1/N2/D5 still closed; never-migrated fixture and Codex dump byte-identical HEAD vs working tree);
VAL-F-LOCK **PASS** (round-1 matrix unchanged on the fresh binary; native config files read after the lock policy, no
store); VAL-E-REPLAY **PASS** (N4 closed: `--max-calls -1` `E_BUDGET` on both engines, no store; 108 rejected invocations
leave no file; O1/N3 still closed). New low W1: a WAL-mode store resumes on the reference but not lockless on native
(`E_HOST_IO`), and `runtime-inspect` leaves `-wal`/`-shm` on both engines; the product never writes WAL stores. Low M1:
valid-text declaration rendering differs between engines for escaped or non-printable characters (same code).

For root `BUGS_AND_ITERATIONS.md`: N4 and N5 revalidated closed 2026-10-27 (round 2). Open low: W1 native read-only
`run_exists` fails on a WAL store without `-shm`; M1 valid-text declaration rendering differs between engines for escaped
or non-printable characters (same code); `--timeout` message text differs (same code).

For `REMEMBRANCE.md`: "The third look found the two engines saying the same sentence about bytes that were never text,
and found the sentence still differing about text that merely looked odd: a newline is `\n` to one renderer and a line
break to the other. What was left to find was not in the declaration at all but in how a store is opened: a journal
switched to WAL by hand is readable by the reference's read-only handle and not by the binary's, so the same store resumes
on one engine and asks for a lock on the other."

## Limits

- One machine, one default APFS volume (case- and normalization-insensitive); a case-sensitive volume or Linux was not
  tried.
- One rustc (Homebrew 1.99.1); the binary came from the shared target cache (a hit on identical sources, hash equal to the
  repair's post-fix binary), not a cold build.
- Message identity was asserted byte-for-byte for `run`/`runtime-inspect`/`reconcile`; the legacy engine's message was
  asserted against the same computed text; `migrate`'s message was compared by code.
- WAL findings come from a store switched to WAL by hand after the engines created it; the engines' own stores are
  rollback-journal and were not affected. The `-wal`/`-shm` left behind were not analysed further.
- Concurrency and interruption were re-exercised only through the round-1 probes (four concurrent migrations, eight racers
  per engine); no new race around N4/N5 was meaningful (both are pre-open decisions).
- `test_native_execution`, `test_runtime_v1`, the registry test and the full suite were not run here (integrator).
- Nothing is committed; every finding is against the working tree at the time of the run.

## Files in this directory

`harness.py` (round-1 harness, lane path changed); `probe_n4_n5.py` → `n4_n5.log`, `n4_n5_results.json` (new);
`probe_adhoc.py` → `adhoc.log`, `adhoc_results.json` (new; the first run crashed at W3 on a missing `result` key after the
native WAL `E_HOST_IO`, the probe was relaxed to record W instead of asserting it and re-run — the log is the re-run, the
crash is described in §4 W); `probe_semantics.py` → `semantics.log`, `semantics_results.json`; `probe_lock.py` →
`lock.log`, `lock_results.json`; `probe_inputs_o1_n3.py` → `inputs_o1_n3.log`, `inputs_o1_n3_results.json`;
`probe_sidecar_n1.py` → `sidecar_n1.log`, `sidecar_n1_results.json`; `probe_storeinfo_n2.py` → `storeinfo_n2.log`,
`storeinfo_n2_results.json`; `probe_legacy_unchanged.sh` → `legacy_unchanged.log`;
`lane_test_durable_policy_migration_py311.log`, `lane_test_durable_policy_migration_py315.log`,
`lane_test_native_durable_py311.log` (receipt claim checks). Wrong expectations of mine (N4.2/N4.3/N4.8/N4.9, N5.13, N5.C,
N5.U NULL, the semantics legacy rows, the argparse rows) are retained in the logs as "FAIL" marks and explained above,
not deleted.
