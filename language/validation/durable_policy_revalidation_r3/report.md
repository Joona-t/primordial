# Independent revalidation (round 3): lane `durable_policy_revalidation_r3`

Validator: Claude (Fable 5.1), 2026-10-29 (09:55–10:55 local), on `claude/primordial-language-continue`, HEAD `510e7db`
("Night round 2"), working tree clean at the start (`git status --short` empty). Revalidation of
`validation/durable_policy_revalidation_r2/report.md` after the repair receipted in `reports/durable_policy_r1_repair_3.md`,
which round 2's integration left **unvalidated**. Targets: **VAL-F-MIGRATION**, **VAL-F-LOCK**, **VAL-E-REPLAY**. Earlier defects
reproduced against HEAD on both engines: **W1**, **M1**, the **`--timeout` text** (r2), **N4**, **N5** (r1), **N1**, **N2**, **N3**
(scrutiny_r1), **O1** (`native_revalidation_r1`), **D5** (`fgates_revalidation_r1`). Receipts (`reports/durable_policy_r1*.md`
and their evidence directories) were read as claims only; every verdict below rests on commands I ran in this session.

Product read-only: nothing under `primordial/`, `tests/`, `benchmarks/`, docs or receipts was edited; earlier reports untouched.
Everything here is under `language/validation/durable_policy_revalidation_r3/` (this report, two new probes, two by-hand probe
logs, round-3 copies of the seven round-2 probes and the shell script with only the lane path and the git reference changed,
logs and JSON results) and scratch under `/private/tmp/durable_policy_revalidation_r3/` (left in place, about 150 MB). No
commit, no network, no paid API, no live trial, no full suite, no Lean. Toolchain: `~/.local/bin/python3.11` (3.11.17, SQLite
3.53.1), `.venv/bin/python` (**3.15.2**, SQLite 3.54.1; the receipts say 3.15.1, the venv has moved on), Homebrew cargo/rustc
1.99.1 with `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`, `--offline --locked`; the binary links
Apple's `/usr/lib/libsqlite3.dylib` (3.54.0). Home path written as `~` in every saved file (swept with sed at the end). This
document was written early and extended as the work proceeded.

## Verdict per target

| Target | Verdict | Basis (my own probes on the real CLI, the legacy runtime and a freshly compiled native binary) |
|---|---|---|
| VAL-F-MIGRATION | **PASS** | **M1 closed** (§3): 34 valid-text declarations (the receipt's 15 plus quotes-only, ANSI escape, every C1 control, the C1/NBSP boundary, RLO, BOM, U+FFFD, private use, U+10FFFF, NFD, 5 000 characters, every C0 control, empty, a mixed string) render as **one message on reference 3.11, reference 3.15 and native**, byte-equal to a message I computed from the rule in `design/migration.md` (not read from any engine), on `runtime-inspect` for all 34 and additionally on `run` (resume), `run` (new id with lock) and `reconcile --attest` on both engines for 12 of them; the `format` cell too; the legacy engine on the migrated seed on 3.11 and 3.15 (`this engine is 0.1.0`); Python's `repr` differs from the rule for 10 of the 34, so the receipt's point that `repr` is not the oracle is confirmed. **N5 still closed**: 15 undecodable byte strings → `E_STORE_SEMANTICS` with one `repr(bytes)` message on every surface (659/693 marks explained in §7). **N1/D5, N2 still closed** (68/68, 60/60). Fresh sidecar pass on APFS (§5): the volume folds the `ﬁ` ligature and the Kelvin sign onto `fi`/`k` (so the casefold refusals are exact, not over-refusals); fullwidth hyphen and trailing-space names are not sidecars and migrate with a verified backup; a foreign file, a directory, another database, a hard link to the store, a dangling symlink, a missing parent and a 300-character name as `--backup` are all refused with a diagnostic, the seed bytes and the foreign object untouched. **Fixtures** (§6): `seed-5e709ec` and Codex's SQL dump behave byte-identically under `git archive 510e7db^` and HEAD (`inspect` `528564b7…`, `.dump` `76d8a89e…`, resulting store `edaa6a24…`, Codex dump `dc873139…`; fixture bytes `bffc5f60…` before and after `store-info`). |
| VAL-F-LOCK | **PASS** | Round-1 lock matrix unchanged on the fresh binary (114/125, the 5 marks the documented native limit T3/T9 and the code-name difference T7, §7). **`E_LOCK_REQUIRED` ordering** (§4): 13 single and double pre-open faults × both engines × lock/no lock name **one code on both engines and create no file** (`E_PERMISSION`, `E_INPUT_TYPE`, `E_INPUT`, `E_RUN_ID`, `E_BUDGET`, `E_ENTRY`, `E_HOST_IO` for a missing caps file, `E_CONFIG` for a malformed one); a zeroed lock beats a missing grant on both; `--store`/`--run-id` half-specified → `E_ARGUMENT` on both. On a WAL store the lock policy's read-only `run_exists` refuses a lockless new identity with no file created (A2). Odd targets: a directory, a missing parent, a 0-byte file, garbage bytes, a foreign SQLite database and a legacy schema-1 store all leave bytes and listings unchanged with one code per case on both engines (§4 E). Two low observations: the reference accepts numeric spellings the binary refuses (L1, §8) and a hot rollback journal makes the lockless resume fail `E_HOST_IO` where `--lock` recovers (H1, §8). |
| VAL-E-REPLAY | **PASS** | **W1 closed** (§2): on a WAL-mode store with no live index both engines' `runtime-inspect` (3.11, native, 3.15) answer rc 0 with **no file created** and no byte changed; the **native lockless resume completes** with the identical artifact (was `E_HOST_IO`); new identities on both engines and cross-engine lockless resumes agree; 8 concurrent lockless resumes (4 reference + 4 native) all complete, `integrity_check` ok; undecodable declaration on the WAL store → one `E_STORE_SEMANTICS` message on four surfaces, the read-only ones creating nothing. **`--timeout` text closed**: `0`, `-1`, `nan`, `inf`, `-0`, `0.0`, `1e400`, `1e-400`, `infinity`, `NaN` → `E_BUDGET "Positive deadline required"` on both engines with and without lock, no file. **N4, N3, O1 still closed** (inputs probe 249/259: one more row agrees than in round 2, the NaN input literal). Replay identity: a run interrupted by `E_DEADLINE` (`--timeout 0.5`) leaves an identity row without result and **resumes lockless to the identical artifact** on both engines; a genuine uncommitted-transaction snapshot resumes on both. Low H1 (§8): a hot journal SQLite must roll back makes the lockless resume `E_HOST_IO` on both engines; `--lock` recovers the same identity. |

## Earlier defects: closed or open

| Defect | Status | What I observed on HEAD `510e7db` (binary `467a6498…`) |
|---|---|---|
| **W1** (r2): WAL store resumes on the reference, not lockless on native; `runtime-inspect` leaves `-wal`/`-shm` | **Closed** | `r3_wal_decl.log` A1–A4: `runtime-inspect` on 3.11, native and 3.15 → rc 0, `dir_unchanged=True`; native lockless resume `complete`, identical artifact; `E_LOCK_REQUIRED` for a lockless new id with no file (A2). Apple `sqlite3 -readonly` plain open still fails `unable to open database file (14)` and `immutable=1` succeeds (A0: the library, not the product). Remaining, documented: after the engines' **read-write** opens the Apple build keeps `-wal`/`-shm` (A3/A4 notes); an empty `-shm` beside the store takes the `mode=ro` path and both engines then create `-wal` (A6); a `-wal` with frames and no `-shm` is read `mode=ro`, both engines create `-shm` and read the frames consistently (`r3_wal_frames.log`: a `mode=ro` reader afterwards sees the frame's value). |
| **M1** (r2): valid-text declaration rendered `repr(str)` on the reference, raw on native | **Closed** | `r3_wal_decl.log` B1 34/34, B2 (format cell), B5 (legacy engine, 3.11 and 3.15): every surface equals my oracle `my_repr` written from the design text. |
| **`--timeout` text** (r2) | **Closed** | `r3_wal_decl.log` C1: one code and one message on both engines for every rejected spelling; `n4_n5.log` N4.2/N4.3 no longer marked. |
| **N4** (r1): native judged `--max-calls` after the lock policy | **Still closed** | `n4_n5.log` N4.0–N4.7, `inputs_o1_n3.log` row `max-calls -1`: `E_BUDGET` on both engines, no file; `r3_args_sidecar.log` D1 `--max-calls -1 + missing grant` → `E_BUDGET` ×4. |
| **N5** (r1): undecodable `store_meta` text → `E_HOST_IO` / native panic | **Still closed** | `n4_n5.log` N5.0–N5.15, N5.B, N5.L, N5.U; `r3_wal_decl.log` A8 on a WAL store: `E_STORE_SEMANTICS`, one `repr(bytes)` message, empty stderr. |
| **N1 / D5** (scrutiny_r1 / fgates): folded sidecar spellings as `--backup` | **Still closed** | `sidecar_n1.log` 68/68; `r3_args_sidecar.log` F1, F2, F11, F13: ligature, Kelvin sign, NFD+upper-case `-WAL`, folded store spelling with exact sidecar all refused before any write. |
| **N2** (scrutiny_r1): `store-info` traceback on BLOB | **Still closed** | `storeinfo_n2.log` 60/60. |
| **N3** (scrutiny_r1) / **O1** (`native_revalidation_r1`): rejected inputs/bounds mint or create | **Still closed** | `inputs_o1_n3.log` 108/108 rejected invocations leave no file; `r3_args_sidecar.log` D1 (56 rejections, `dir_unchanged=True` in every one) and E1–E6. |

## 1. What I read, what I treated as claims, and the setup

`language/AGENTS.md`, `ops/decisions/owner-decisions-2026-10-27.md`, `ops/guides/validation.md`, the three contracts, the
2026-10-29 sections of `VALIDATION.md` and `ops/RESUME.md`, the r1, r2 and scrutiny_r1 reports and their probes, the repair-3
receipt and its evidence (`repro.py`, before/after logs, test logs), the dated "Repair 3" sections of `design/migration.md` and
`design/lockfile.md`, and the product code the receipt names: `trace.no_live_wal_index`/`open_read_only`,
`general_runtime.read_only_uri`/`run_exists`/`execute_general`, `runtime.declaration_repr`/`check_declared_meta`,
`durable.rs::python_repr`/`bytes_repr`/`text_repr`/`open_read_only`/`check_declared_meta`/`run_exists`/`inspect_general`,
`cli.rs::execute`/`counter`/`budgets`, `concurrency.Budget`, `migration.make_backup`/`is_sidecar`/`folded`.

Setup (`/private/tmp/durable_policy_revalidation_r3/pkg/`, `logs/setup_*.log`): the earlier lanes' package re-created from the
sources quoted in `tests/test_durable_policy.py` (`main.prm` `9c99a195…`, `util.prm` `2018c3b9…`, `caps.json` `{"grants":
{"store.write": ["*"]}}`); `check --json` → `checked`, closure `d9fcf6f0…cdf98`; `lock` → `primordial.lock`, `lock_hash
e9e44585…7b50` (the same closure and lock hash as rounds 1 and 2). `compile main.prm --lock primordial.lock --output
../main-native` → `binary_sha256` **`467a64986beebb713eb5320071f2f25574a594e4cbb50d0b399d636fffcb6946`**,
`runtime_sources_sha256 d97781462ba8ed4e…`, `rustc 1.99.1`, notices bundle complete (116 packages) — the hash the repair
receipt records for its post-fix binary, so the binary I exercised is the one HEAD's `native_src` produces. The build took
1.45 s: a hit in the shared target cache, which the 2026-10-28 reboot wiped and the integrator rebuilt from HEAD's sources on
2026-10-29 (`.rustc_info.json` 09:52); not a cold build (Limits). The binary always runs with `PATH=/nonexistent`.

Receipt claims re-run as claim checks (not my verdict basis), see §9.

## 2. W1: WAL-mode store (`probe_r3_wal_decl.py` §A → `r3_wal_decl.log`, `r3_wal_decl_results.json`; `r3_wal_frames.log`)

General store minted by the native binary with a lock, `migrate --to meta-1`, `PRAGMA journal_mode=WAL` through Python's
sqlite3 (closed cleanly: header bytes 18/19 = 2, no side files). Side files left by a read-write open were removed between
phases and each removal is logged with its reason.

| Step | reference 3.11 | native | reference 3.15 |
|---|---|---|---|
| A1 `runtime-inspect`, no side files present | rc 0, directory unchanged | rc 0, directory unchanged | rc 0, directory unchanged |
| A2 lockless **new** identity | `E_LOCK_REQUIRED`, directory unchanged | same, same message | — |
| A3 lockless resume of `r1` | `complete`, identical artifact, no side files after | `complete`, identical artifact, **`-wal`/`-shm` left** (Apple build; documented) | `complete`, identical |
| A4 new ids `r2` (ref, lock) / `r3` (nat, lock); cross-engine lockless resumes | ref resumes `r3` identical | nat resumes `r2` identical | — |
| A4 after | `g_runs == [r1, r2, r3]`, `journal_mode wal`, `integrity_check ok` | | |
| A5 8 concurrent lockless resumes (4+4) | 8/8 `complete`, identical artifact; store intact | | |
| A6 empty `-shm` beside the store (not the immutable path) | inspect rc 0 but creates `-wal`; resume `complete` | inspect rc 0, creates `-wal`; resume `complete` | — |
| A7 (`r3_wal_frames.log`) `-wal` with one committed frame set, no `-shm` | inspect rc 0, creates `-shm`, bytes unchanged; resume `complete` | inspect rc 0, creates `-shm`; resume `complete`; lockless new id `E_LOCK_REQUIRED` | — |
| A8 undecodable declaration `ff00fe` | inspect and resume `E_STORE_SEMANTICS`, inspect creates nothing | same, one message (`b'\xff\x00\xfe'`) on all four surfaces | — |

A7 also checks consistency: the frame changed `migrated_by` to `validator-touched` while the main file still says `0.1.0`; a
`mode=ro` reader after each engine's open sees `validator-touched`, so the engines read the WAL frames (no stale read). The first
A7 inside the probe produced a 0-byte `-wal` because SQLite optimised my no-change `UPDATE` away; it is retained in the log as a
NOTE and the by-hand rerun uses a changing update.

## 3. M1: declaration rendering (`probe_r3_wal_decl.py` §B)

Oracle written by me from `design/migration.md` "Repair 3": repr's quote choice (double only when the text holds `'` and no
`"`); backslash, the quote, tab, newline and return escaped; other C0 controls, DEL and U+0080–U+009F as `\xhh`; everything
else literal; message `Store declares <key> <repr>; this engine is <expected>. Nothing was changed`. Each text was written
to the `semantics` cell with `CAST(X'…' AS TEXT)` (typeof asserted `text`). **34/34** texts: one message on `runtime-inspect`
across reference 3.11, native and reference 3.15, and for 12 texts also `run` (resume, no lock), `run` (new id, lock) and
`reconcile --attest` on both engines — 10 surfaces, all byte-equal to the oracle, bytes unchanged, no sidecar, no identity
minted. The `format` cell with `\n` is named first on every engine (B2). Restored, both engines resume with the identical
artifact (B3). Python 3.11's `repr(str)` disagrees with the rule for 10 of the 34 (NBSP, ZWSP, U+2028, U+1FA89, U+009F/U+00A0,
RLO, BOM, U+E000, U+10FFFF, the mixed string), which is why `repr` cannot be the oracle (B4). Legacy engine on the migrated seed
(`"it's\n"`, `'\x85\'"\\'`, U+1FA89) on 3.11 and 3.15: `run` and `inspect` → the oracle message with `this engine is 0.1.0` (B5).

## 4. Fresh adversarial pass on arguments and store targets (`probe_r3_args_sidecar.py` §D, §E → `r3_args_sidecar.log`)

**D. `E_LOCK_REQUIRED` ordering.** Fresh path, both engines, lockless and locked, directory listing before/after:

| Fault(s) | code, all four columns | file created |
|---|---|---|
| missing grant | `E_PERMISSION` | none |
| typed input `{"text": 1}` | `E_INPUT_TYPE` | none |
| unknown input key | `E_INPUT` | none |
| run id `bad id` | `E_RUN_ID` | none |
| `--fuel 0`; `--depth-limit 300` | `E_BUDGET` | none |
| `--entry nope` | `E_ENTRY` | none |
| caps file missing; caps file not JSON | `E_HOST_IO`; `E_CONFIG` | none |
| missing grant + typed mismatch; typed mismatch + bad run id | `E_PERMISSION`; `E_INPUT_TYPE` | none |
| `--timeout 0` + missing grant; `--max-calls -1` + missing grant | `E_BUDGET` | none |
| bad run id + `--fuel 0` | ref `E_RUN_ID`, nat `E_BUDGET` (the disclosed order difference, unchanged) | none |
| everything at once (grant, input, run id, fuel, timeout, max-calls, entry) | ref `E_BUDGET`, nat `E_ENTRY` (new order observation, §8 (c)) | none |
| zeroed `lock_hash` + missing grant | `E_LOCK_INVALID` on both (lock first) | none |
| `--store` without `--run-id`, and the reverse | `E_ARGUMENT` on both | none |

In no case did `E_LOCK_REQUIRED` pre-empt another fault, and every lockless rejection equals the locked one.

**E. Odd store targets.** Store path is a directory: lockless `E_LOCK_REQUIRED`, locked `E_HOST_IO` (Errno 21 / os error 21),
nothing created inside or beside it, both engines. Parent directory missing: `E_LOCK_REQUIRED` / `E_HOST_IO`, nothing created.
0-byte file: lockless `E_LOCK_REQUIRED` and still 0 bytes; with a lock both engines adopt it as a new database (SQLite semantics)
and the other engine resumes the identity with the identical artifact. Garbage bytes: lockless, locked, `runtime-inspect`,
`store-info`, `migrate`, `trace`, legacy `inspect` → `E_HOST_IO "file is not a database"`, bytes and listing unchanged, no
traceback or panic (my first `trace` call lacked `--run-id`, argparse rc 2, my mistake; rerun in `r3_hot_journal_run2.log`'s
tail). Foreign SQLite database (`CREATE TABLE foo`, `user_version 0`): lockless `E_LOCK_REQUIRED`, locked **`E_STORE_SCHEMA`
on both engines**, the foreign row survives, `store-info` `unknown`. Legacy schema-1 seed: lockless `E_LOCK_REQUIRED`, locked
`E_STORE_SCHEMA`, seed bytes intact, both engines. Garbage hot `-journal` beside a rollback store: see H1 (§8).

## 5. Sidecar backup names on this APFS volume (`probe_r3_args_sidecar.py` §F; `sidecar_n1.log` 68/68)

| Case | Result |
|---|---|
| F1 `ﬁle.sqlite-journal` for store `file.sqlite` | APFS says `ﬁle.probe` **is** `file.probe`; refused as a sidecar before any write (exact, not an over-refusal) |
| F2 `K.sqlite-journal` (Kelvin sign) for `k.sqlite` | APFS folds them too; refused |
| F3 `s.sqlite－journal` (fullwidth hyphen) | not a sidecar: `migrated`, backup created, `backup_sha256` equals the file, logical hash equals the seed's `2a2644cd…` |
| F4 `s.sqlite-journal ` (trailing space) | a different name on APFS: `migrated`, backup created and verified the same way |
| F5 existing text file | `E_HOST_IO "file is not a database"`, foreign file byte-identical, seed intact |
| F6 existing directory | `E_HOST_IO "Store does not exist: …/adir"` (message names the backup path as a store; a decision, no traceback), directory untouched |
| F7 parent missing | `E_MIGRATION_BACKUP "Backup directory does not exist"` |
| F8 hard link to the store | `E_MIGRATION_BACKUP "… the store itself"` |
| F9 300-character name | `E_HOST_IO "[Errno 63] File name too long"`, nothing created |
| F10 another valid database | `E_MIGRATION_BACKUP "A backup already exists … and does not match the store"`, other database untouched |
| F11 `éTUDE.SQLITE-WAL` for `Étude.sqlite` | refused as a sidecar |
| F12 dangling symlink | `E_MIGRATION_BACKUP "Backup path is a symbolic link"`, target not created |
| F13 store given as `STORE.SQLITE`, backup `store.sqlite-shm` | refused as a sidecar |
| F14 control `backup.sqlite` | `migrated`, backup verified, `store-info` `known` with the receipt row |

My checks F3/F4/F14 first demanded the backup be **byte**-equal to the seed; it is not (SQLite's backup API rewrites pages),
while the receipt's `backup_sha256` equals the file and the backup's logical hash equals the seed's. Wrong expectation of mine,
retained as FAIL marks in the log and corrected in the follow-up check recorded in this section.

## 6. Fixture stores unchanged (`probe_legacy_unchanged.sh` → `legacy_unchanged.log`)

The round-2 script with one change: the "head" side is `git archive 510e7db^ language` (the tree before round 2 landed), the
"wt" side is HEAD `510e7db`. Committed fixture `bffc5f60…5380` unchanged by `store-info`; resume 1 `paused` 7/8, resume 2
`complete` 8/8 (receipt `sha256:c226a9d8…`, step 5), replay 3 identical; `inspect` identical (`528564b7…2cca`), `.dump`
identical (`76d8a89e…fa07`), resulting store files byte-identical (`cmp`, `edaa6a24…0590`) on both sides. Codex's dump rebuilt
(`66157bc0…797c`): `legacy` resumes to `complete` 4/4, new id `second` on the never-migrated store `paused` 2/4, dumps identical
(`dc873139…8c8e`). `git diff --stat 510e7db^ 510e7db -- language/tests/fixtures/stores language/tests/fixtures/legacy-5e709ec.*
language/examples/remembrance.prm` is empty; the last commit touching them is `d5a657e`.

## 7. Round-2 probes re-run against HEAD and the fresh binary (copies, lane path changed)

| Probe | Result | Change since round 2 |
|---|---|---|
| `probe_semantics.py` → `semantics.log` | 176/194 (18 marks: legacy engine on the general store answers `E_STORE_SCHEMA`, `user_version` first; r1 §3) | none |
| `probe_lock.py` → `lock.log` | 114/125 (T3/T9 native cannot re-read module bytes; T7 code name) | none |
| `probe_inputs_o1_n3.py` → `inputs_o1_n3.log` | 249/259 (9 marks: argparse rc 2 for `--fuel abc` and a leading-dash run id ×6 lines, the run-id/fuel order) | **I22 NaN input literal now agrees** (`E_INPUT` on both; the boundary lane's repair 3) |
| `probe_sidecar_n1.py` → `sidecar_n1.log` | 68/68 | none |
| `probe_storeinfo_n2.py` → `storeinfo_n2.log` | 60/60 | none |
| `probe_n4_n5.py` → `n4_n5.log` | 659/693 (9 marks: N4.8/N4.9 `2**64` accepted by both, N5.13 my valid-UTF-8 string, N5.C `file_sha256` moved by my UPDATEs, N5.U NULL → `E_STORE_SCHEMA`) | **N4.2/N4.3 `--timeout` message marks gone** |
| `probe_adhoc.py` → `adhoc.log` | 74 PASS, 0 FAIL, 19 NOTE | W1 line now `nat resume … status=complete`; the probe does not clear side files, so its later inspect rows ran with `-shm` present and say nothing about file creation (my §2 does) |

## 8. Defects and observations from this pass

**H1 — a hot rollback journal makes the lockless resume fail `E_HOST_IO` on both engines; `--lock` recovers (VAL-E-REPLAY;
low; pre-existing; outside the owner decisions).** `r3_args_sidecar.log` E7 and `r3_hot_journal_e7_lock.log`: a `-journal` with
the rollback-journal magic beside a rollback-mode store (what a writer killed after the journal sync leaves) makes the lockless
resume and `runtime-inspect` answer `E_HOST_IO "attempt to write a readonly database"` on the reference and the binary alike:
`run_exists`/`inspect_general` open `mode=ro`, and SQLite cannot roll a hot journal back through a read-only connection. With
`--lock` the same resume completes with the original identity and artifact, the journal is rolled back and removed, and lockless
resumes work again; main-file bytes unchanged throughout. Nothing is misassociated, so the target holds, but the documented
"resuming an existing identity needs no lock" has an exception the message does not explain. Fix shape: when the read-only open
reports `SQLITE_READONLY_ROLLBACK`, fall through to the engine's read-write open (the lock policy's question is then answered by
that open) or say in the message that `--lock` recovers an interrupted store. A snapshot of an **uncommitted** transaction (journal
header not finalised, `r3_hot_journal_run2.log`) is not hot and resumes lockless on both engines with the identity row intact.
`product_defect: true` (a code or documentation change closes it).

**L1 — the reference accepts numeric option spellings the binary refuses (VAL-E-REPLAY parity; low; pre-existing).**
`r3_wal_decl.log` C1/C2: `--timeout " 5"`, `"5 "`, `"5_0"`; `--max-calls "5_0"`, `"٥"`, `"-0"`; `--max-output-bytes "5_0"`,
`"٥"`; `--fuel "7_0"`; `--depth-limit " 5"`, `"٥"` run to `complete` on the reference (Python's `float`/`int` accept
underscores, surrounding whitespace and non-ASCII digits) and are `E_BUDGET` on native, no store. The binary is also
inconsistent with itself: `counter` trims and accepts `+`, `budgets` (fuel, depth) does not, so `--max-calls " 5"` is accepted
and `--depth-limit " 5"` refused. Budgets are not identity, so no replay consequence; the reverse of the known argparse
observation (a): there the reference refuses with rc 2 where native says `E_BUDGET`, here it accepts. Both engines agree on every
plain decimal spelling and on every rejection of `0`, negatives, `nan`, `inf`, `abc`, `1.5`, `0x10`, the empty string.
`product_defect: true` (closing it needs a stricter reference parser or a documented acceptance rule).

**Observations, not defects.** (a) `--timeout -inf`, `--run-id -x`: argparse treats the leading dash as an option (rc 2), native
`E_BUDGET`/`E_RUN_ID`; `abc`, `0x10`, `""`: reference rc 2, native `E_BUDGET`; no file (round 1 (a)). (b) `--timeout 0.5`: both
engines create the store, mint the identity and fail `E_DEADLINE "Task deadline exceeded"` (the deadline is measured from the
budget's creation); the identity has no result and no events and a later lockless resume completes it on either engine. (c)
Order for a doubly faulty invocation with an unknown entry: reference parses budgets before loading the entry (`E_BUDGET`), native
resolves the entry first (`E_ENTRY`); no file. Same class as the disclosed run-id/fuel order. (d) `--max-calls`/`--max-output-bytes`
`2**64`: accepted by both (native saturates), unchanged. (e) An empty `-shm` or a `-wal` with frames beside a WAL store takes the
`mode=ro` path on both engines, which then create the other side file — the design's documented limit, consistent reads
confirmed. (f) A 0-byte file is adopted as a new database by both engines when a lock is present. (g) `store-info`/`migrate`
answer `E_HOST_IO "Store does not exist: <backup path>"` when `--backup` names a directory: the message calls the backup a store.
Cosmetic. (h) The `.venv` interpreter is 3.15.2 where every receipt says 3.15.1.

## 9. Receipt claim checks (lane tests, not my verdict basis)

| Command | Result | Log |
|---|---|---|
| `python3.11 -m unittest language.tests.test_durable_policy language.tests.test_migration -v` (first attempt) | setUpClass **`E_NATIVE_SPACE` "Native builds require at least 1 GiB free disk reserve"**: free space on the volume had fallen from 19 GiB at 09:55 to 1.3 GiB while another validator lane's scratch (`/private/tmp/licensing_closeout_revalidation_r3`, 16 GB) grew; 13 tests ran, 1 failure (`test_general_store_migrates_and_both_engines_replay`, same cause), 1 error. Environmental, retained | `lane_test_durable_policy_migration_py311-attempt1-E_NATIVE_SPACE.log` |
| `python3.11 -m unittest language.tests.test_native_durable -v` (first attempt) | setUpClass `E_NATIVE_SPACE`, 0 tests ran | `lane_test_native_durable_py311-attempt1-E_NATIVE_SPACE.log` |
| `python3.11 -m unittest language.tests.test_durable_policy language.tests.test_migration -v` (second attempt, 16–17 GiB free again) | **22 tests OK** (9 + 13) in 17.0 s | `lane_test_durable_policy_migration_py311.log` |
| `python3.11 -m unittest language.tests.test_native_durable -v` (second attempt) | **16 tests OK** in 7.7 s | `lane_test_native_durable_py311.log` |
| `.venv/bin/python -m unittest language.tests.test_durable_policy language.tests.test_migration -v` (3.15.2) | **22 tests OK** in 22.4 s | `lane_test_durable_policy_migration_py315.log` |

Not re-run: `test_native_execution`, `test_runtime_v1`, `test_trace`, `test_tooling_hardening`, the registry test, the full suite
(the integrator's 2026-10-29 suite, 362 tests, covers HEAD; claim).

## Shared record snippets

For `VALIDATION.md` (independent validation table): `durable_policy_revalidation_r3` — VAL-F-MIGRATION **PASS** (M1 closed:
34 valid-text declarations render one validator-computed message on reference 3.11, reference 3.15 and native across
`runtime-inspect`, `run` resume, `run` new id and `reconcile`, and on the legacy engine; N1/D5, N2, N5 still closed; APFS folds
`ﬁ`→`fi` and `K`→`k`, so the casefold sidecar refusals are exact; fixtures byte-identical `510e7db^` vs HEAD); VAL-F-LOCK
**PASS** (13 single/double pre-open faults name one code on both engines with and without lock and create no file; odd store
targets untouched; round-1 matrix unchanged 114/125); VAL-E-REPLAY **PASS** (W1 closed: WAL store with no live index inspected
by both engines with no file created, native lockless resume completes, 8 concurrent resumes intact; `--timeout` text one
message; N3/N4/O1 still closed; a deadline-interrupted identity resumes lockless on both engines). New lows: **H1** a hot
rollback journal makes the lockless resume `E_HOST_IO "attempt to write a readonly database"` on both engines where `--lock`
recovers; **L1** the reference accepts `5_0`, `" 5"`, `"٥"`, `"-0"` for numeric options that native refuses `E_BUDGET`.
Lane tests: see §9 of the report (first attempt failed on `E_NATIVE_SPACE`, environmental).

For `VALIDATION.md` (status column of `durable_policy_revalidation_r2`): W1, M1 and the `--timeout` text **revalidated closed**
by `validation/durable_policy_revalidation_r3` on HEAD `510e7db`.

For root `BUGS_AND_ITERATIONS.md`: W1, M1 and the `--timeout` text revalidated closed 2026-10-29 (round 3). Open low: H1 (hot
journal vs lockless resume, `--lock` recovers); L1 (reference numeric parsing accepts spellings native refuses); the argparse
`rc 2` rows and the run-id/fuel and entry/budget orders (observations).

For `REMEMBRANCE.md`: "The fourth look found the WAL store answered the same way by both engines and the sentence about a
declaration spoken in one voice by three interpreters, and then found the oldest file SQLite knows: a journal left by a killed
writer. A read-only handle may not roll it back, so the resume that needs no lock needs one after a crash; the engines agree,
the identity survives, and the message does not yet say so."

## Limits

- One machine, one default APFS volume (case- and normalization-insensitive); a case-sensitive volume or Linux was not tried.
- The native binary came from the shared target cache (rebuilt from HEAD's sources on 2026-10-29 by the integrator); its hash
  equals the receipt's post-fix binary. Not a cold build.
- The disk fell to 1.3 GiB free during the session because of another lane's scratch; my scratch is about 150 MB and nothing of
  another lane's was touched. The first lane-test attempt failed on the product's own 1 GiB reserve check (§9).
- Hot-journal evidence uses a hand-made journal (valid magic, zero-filled header) and a snapshot of an uncommitted transaction;
  a writer killed by signal at the exact moment between journal sync and page write was not reproduced.
- Interruption of effect replays (kill before/after intent/commit) was exercised only through the earlier lanes' probes carried
  forward (migration faults, deadline interruption, concurrency); no new kill-at-instant harness was written.
- Message identity was asserted byte-for-byte for `run`, `runtime-inspect`, `reconcile` and the legacy `run`/`inspect`;
  `migrate`'s message by code.
- Nothing is committed; every finding is against HEAD `510e7db` with a clean tree.

## Files in this directory

`harness.py` (round-2 harness, lane path changed); `probe_r3_wal_decl.py` → `r3_wal_decl.log`, `r3_wal_decl_results.json`
(new); `probe_r3_args_sidecar.py` → `r3_args_sidecar.log`, `r3_args_sidecar_results.json` (new); `r3_wal_frames.log`,
`r3_hot_journal_run2.log`, `r3_hot_journal_attempt1.log` (retained failed attempt), `r3_hot_journal_e7_lock.log` (by-hand
probes, commands inline); `run_r2_probes.sh`; round-3 copies `probe_semantics.py`, `probe_lock.py`, `probe_inputs_o1_n3.py`,
`probe_sidecar_n1.py`, `probe_storeinfo_n2.py`, `probe_n4_n5.py`, `probe_adhoc.py` with their `.log` and `_results.json`;
`probe_legacy_unchanged.sh` → `legacy_unchanged.log`; `lane_test_*.log` (claim checks, first attempts retained). Wrong
expectations of mine (C1/C2 acceptance marks that are L1, F3/F4/F14 byte-equality, the `trace` call without `--run-id`, the
inherited r2 marks) are retained in the logs as FAIL marks and explained above, not deleted.
