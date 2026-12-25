# Independent validation: lane `durable_policy_scrutiny_r1`

Validator: Claude (Fable 5.1), 2026-10-27, on `claude/primordial-language-continue` (HEAD `8f8b89b`, working tree
with other lanes' uncommitted edits). Targets: **VAL-F-MIGRATION**, **VAL-F-LOCK**, **VAL-E-REPLAY** as affected
by the owner decisions of 2026-10-27 ("Store semantics enforcement": enforce it; "Lockfile policy for durable
runs": require `--lock` for new identities), plus defects **O1** (`native_revalidation_r1`) and **D5**
(`fgates_revalidation_r1`). Receipt read as a claim: `reports/durable_policy_r1.md` and `reports/durable_policy_r1/`.

Product read-only: nothing under `primordial/`, `tests/`, `benchmarks/`, docs or receipts was edited. Everything
here is under `language/validation/durable_policy_scrutiny_r1/` (this report, five probe scripts, their logs and
JSON results) and scratch under `/private/tmp/durable_policy_scrutiny_r1/` (left in place, 120 MB). No commit, no
network, no paid API, no live trial, no full suite. Toolchain: `~/.local/bin/python3.11` (3.11.17) and
`.venv/bin/python` (3.15.1), Homebrew cargo/rustc 1.99.1 with the shared target dir, `--offline --locked`.
Home path is written as `~` in every saved file.

## Verdict per target

| Target | Verdict | Basis (my own probes; counts are my checks, not the lane's tests) |
|---|---|---|
| VAL-F-MIGRATION | **FAIL** | Semantics enforcement holds on all three engines (242/277 checks pass; every one of the 35 "FAIL" marks is either my own over-strict comparison or a recorded observation, see §3). Never-migrated stores are byte-identical between `git archive HEAD` and the working tree (§5). **But D5 is reopened**: on the default case-insensitive, normalization-insensitive APFS, `migrate --backup S.SQLITE-journal`, `s.sqlite-JOURNAL`, `s.sqlite-Journal`, `S.sqlite-wal`, `s.sqlite-WAL` and the NFD spelling of a non-ASCII store name + `-journal`/`-wal` all pass `is_sidecar`, the store **is migrated**, SQLite deletes the backup during the migration's own transaction, and the committed `store_migrations` row names a backup that does not exist (new defect **N1**, §4). The post-commit re-verification the lane added does fire (`E_MIGRATION_BACKUP`, exit 1), so the failure is reported, but the migration cannot be undone and no backup exists. `-shm` case variants migrate "successfully" with the backup written at a name SQLite owns. Plus a low: `store-info` prints a Python traceback on a BLOB-valued `store_meta` row (**N2**). |
| VAL-F-LOCK | **PASS** | New identity without `--lock` → `E_LOCK_REQUIRED` with no file (fresh path, directory path, dangling symlink, legacy store, 8 concurrent lockless processes, Python 3.11 and 3.15); with a verified lock → runs; nine tampered-lock arrangements (flipped hash, zeroed `lock_hash`, empty file, missing, `/dev/null`, `{}`, edited module under valid lock on new id and on resume, a lock belonging to another program) all `E_LOCK_INVALID`/`E_LOCK_MISSING`/`E_LOCK_SCHEMA`/`E_LOCK_MISMATCH`, no store created, existing store bytes unchanged; resume with and without `--lock` identical result and bytes; `compile --lock` verifies (tampered → no binary); `check`, pure `run`, `compile` without lock unchanged; legacy `--lock` stays `E_ARGUMENT`; a lockless run with the *same* id racing ten locked runs mints exactly one identity. The native binary mints without a lock exactly as the design note says (documented non-enforcement; `compile` lock optional by the owner's decision). 71/88 checks pass; the 17 "FAIL" marks belong to O1 (below), one bug in my own check (re-run clean as G4) and one observation (B10f). `lock_o1.log`, `lock_o1_results.json`. |
| VAL-E-REPLAY | **FAIL** | Replay identity itself holds: resume of an existing identity returns the identical artifact with unchanged bytes on both engines, with or without `--lock`; changed inputs or an edited module under the same id → `E_RUN_MISMATCH`; the same tampered store is refused by reference, native and legacy engines with one code and (for text values) one message before any write. **But the O1 footprint is still open**: (a) on the native binary `--fuel 0/-3`, `--depth-limit 0/257/-1` create the store and a `g_runs` row (disclosed by the receipt; `cli.rs` patch not applied; 4 lane subtests fail as the receipt says); (b) **new, both engines**: a typed-input rejection (`{"text": 5}`, unknown field, missing field, `[]`; `E_INPUT_TYPE`/`E_INPUT`) creates the store and mints an identity row carrying the rejected inputs; the corrected invocation under the same run id is then `E_RUN_MISMATCH` on either engine, so an operator typo permanently burns the run id (**N3**, §4). Native refuses `NaN` before the store (input-boundaries decision) but not a wrong type. |

## 1. What I read, and what I treated as claims

`language/AGENTS.md`, `ops/decisions/owner-decisions-2026-10-27.md`, `REMEMBRANCE.md` and `VALIDATION.md` (latest
sections), `ops/guides/validation.md`, `ops/contracts/VAL-F-MIGRATION.md`, `VAL-F-LOCK.md`, `VAL-E-REPLAY.md`, the
receipt and its evidence directory, O1 in `validation/native_revalidation_r1/report.md` §5 and D5 in
`validation/fgates_revalidation_r1/report.md`, the dated sections of `design/migration.md` and `design/lockfile.md`,
and the product code the receipt names: `runtime.check_declared_meta`, `Store.__init__`, `inspect_store`,
`general_runtime.run_exists`/`execute_general`/`GeneralStore.__init__`/`inspect_general`/`reconcile`, the durable
branch of `__main__.py`, `migration.is_sidecar`/`make_backup`/`migrate`, `durable.rs::check_declared_meta`/
`Journal::open`, and `cli.rs::execute` (confirmed: `DurableHost::open` still precedes `evaluate`'s budget check; the
seven-line patch in `reports/durable_policy_r1/cli-rs-o1.patch` is **not** applied in the working tree).

Receipt claims re-run by me as claim checks (not my verdict basis): `test_durable_policy` on 3.11 → 5 tests,
**failures=4**, all four the native O1 subtests the receipt discloses (`lane_test_durable_policy_py311.log`);
`test_migration` on 3.11 → 10 OK (`lane_test_migration_py311.log`). Both match the receipt.

## 2. Setup (own package, own lock, fresh native binary)

`/private/tmp/durable_policy_scrutiny_r1/pkg/`: `main.prm` (`task main(text: Text) -> Artifact<Text> effects
[store.write] { return remember(util::label(text)); }`), `util.prm`, `caps.json` (`store.write: ["*"]`).
`check` → closure `d9fcf6f0…cdf98`; `lock` → `primordial.lock` (`lock_hash e9e44585…7b50`); `compile` → fresh
binary `main-native`, SHA-256 `5a99e7e5…57d1`, built from the working tree's `durable.rs`/`cli.rs` (setup log in
the session; the compile result is quoted in `report.md` only). The native binary is always run with
`PATH=/nonexistent`.

## 3. Store semantics enforcement (`probe_semantics.py` → `semantics.log`, `semantics_results.json`, `semantics_analysis.log`)

General store `g.sqlite` written by the reference (`ref-1`, under lock) and the native binary (`nat-1`): same
artifact `sha256:cb2a450c…d890`. `migrate --to meta-1` → `store_meta` = `{schema: 2, format: primordial-general-2,
semantics: primordial-general-1, migrated_by: …}`, `user_version` still 2. Positive controls after migration: both
engines resume with unchanged bytes; both `runtime-inspect` succeed; both `reconcile` reach the store
(`E_RECEIPT_IDENTITY`).

Each tampering below was applied, every surface run, SHA-256 and sidecars checked, then the good bytes restored and
the reference shown to resume again. Surfaces: reference `run` (resume), `run` (new id, verified lock), `run` (new
id, no lock), `runtime-inspect`, `reconcile --attest`, `migrate`, `store-info`; native `run` (resume), `run` (new
id), `runtime-inspect`, `reconcile --attest`.

| Tampering of `store_meta` | Reference + native engine code (all engine surfaces) | Lockless new id | Bytes / sidecars | Message identical? |
|---|---|---|---|---|
| D1a `semantics='alien-semantics-9'` | `E_STORE_SEMANTICS` | `E_LOCK_REQUIRED` (policy precedes open, per design §2) | unchanged / none | yes |
| D1b `semantics='0.1.0'` (the legacy engine's value) | `E_STORE_SEMANTICS` | `E_LOCK_REQUIRED` | unchanged / none | yes |
| D1c `format='primordial-core-1'` (legacy value) | `E_STORE_SEMANTICS` | `E_LOCK_REQUIRED` | unchanged / none | yes |
| D1d `format='alien-format'` | `E_STORE_SEMANTICS` | `E_LOCK_REQUIRED` | unchanged / none | yes |
| D1e `'Primordial-General-1'` (case) | `E_STORE_SEMANTICS` | `E_LOCK_REQUIRED` | unchanged / none | yes |
| D1f trailing space | `E_STORE_SEMANTICS` | `E_LOCK_REQUIRED` | unchanged / none | yes |
| D1g empty string | `E_STORE_SEMANTICS` | `E_LOCK_REQUIRED` | unchanged / none | yes |
| D1h `'primordial-general-1\x00'` | `E_STORE_SEMANTICS` | `E_LOCK_REQUIRED` | unchanged / none | **no** (Python prints the NUL, Rust prints `\x00`) |
| D1i Cyrillic `а` homoglyph | `E_STORE_SEMANTICS` | `E_LOCK_REQUIRED` | unchanged / none | yes |
| D1j integer 7 through TEXT affinity (`'7'`) | `E_STORE_SEMANTICS` | `E_LOCK_REQUIRED` | unchanged / none | yes |
| D1k both keys alien | `E_STORE_SEMANTICS` naming `format` first on both | `E_LOCK_REQUIRED` | unchanged / none | yes |
| D1l BLOB of the right bytes | `E_STORE_SEMANTICS` | `E_LOCK_REQUIRED` | unchanged / none | no (`b'…'` vs `Blob([…])`, disclosed in receipt) — **`store-info` crashes, N2** |
| D1m NULL (table rebuilt without NOT NULL) | `E_STORE_SEMANTICS` | `E_LOCK_REQUIRED` | unchanged / none | no (`None` vs `Null`, disclosed) |
| D1n INTEGER 7 (no affinity) | `E_STORE_SEMANTICS` | `E_LOCK_REQUIRED` | unchanged / none | no (`7` vs `Integer(7)`, disclosed) |
| D1o duplicate rows, one right one alien | `E_STORE_SEMANTICS` on the alien row | `E_LOCK_REQUIRED` | unchanged / none | yes |
| D1p `store_meta` with columns `k, v` | `E_HOST_IO` "no such column: value" on both engines and `store-info`/`migrate` | `E_LOCK_REQUIRED` | unchanged / none | yes |
| D1q `user_version=1` + alien semantics | `E_STORE_SCHEMA` on both (integer first) | — | unchanged / none | — |
| D1r same store opened by the **legacy** engine (`run`, `inspect`) | `E_STORE_SEMANTICS` (declaration refused before legacy DDL could be written into a general store) | — | unchanged / none | — |
| D1s `schema` row edited to `'7'` | opens (row not checked; observation) | — | unchanged | — |
| D1t `semantics` row deleted | engines open (design: missing row passes); `migrate` refuses `E_STORE_SEMANTICS` | — | unchanged | — |
| D1u `store_meta` replaced by a VIEW declaring alien | engines open (only `type='table'` counts; `store-info` ignores it the same way) | — | unchanged | — |

Codes agree between the engines for every row (`semantics_analysis.log`); the 16 "codes agree" FAIL marks in
`semantics.log` are my harness including the lockless-new-id surface, which the lock policy answers first, and
D1p where I supplied no expected code. Message text is word-for-word identical for every text value; it differs
only for non-text values and the NUL case (Python `repr` vs Rust `Debug`), the first three disclosed by the receipt.

**D2 WAL-mode store** (`journal_mode=WAL` set by me, then `semantics='alien'`): every engine refuses with
`E_STORE_SEMANTICS` and the main file's bytes are unchanged, but after the read-only `runtime-inspect` (`mode=ro`
cannot checkpoint) `wal.sqlite-wal` (0 bytes) and `wal.sqlite-shm` (32 KiB) remain, and the native `run` /
`runtime-inspect` leave them too. The design note discloses this as SQLite's file handling. Recorded as a limit
(the "write no sidecar" requirement is not met for operator-created WAL stores), not as a product defect.

**D3 legacy fixture** (copy of `seed-5e709ec-remembrance-paused.sqlite`, SHA `bffc5f60…5380` verified): `migrate
--to meta-1` declares `primordial-core-1`/`0.1.0`; `inspect` still works. Tampered to the general engine's values
(`semantics='primordial-general-1'`, `format='primordial-general-2'`) and to alien values: legacy `run` (resume and
new id) and `inspect` → `E_STORE_SEMANTICS`, bytes unchanged, no sidecar; reference and native `run` →
`E_STORE_SCHEMA` (integer first); `store-info` still describes it (`status: unknown`). Restored, the legacy run
resumes (`paused`, 7 of 8 steps, as the earlier validators recorded). **D3e observation:** a legacy store forged on
*both* axes (`user_version=2` **and** the general declarations) is accepted by both general engines and the
reference adds the general tables beside the legacy ones. That is outside the owner's decision (a *mismatching*
declaration is refused; a consistently forged one cannot be told apart by a string comparison) — recorded as a
limit of the check, not a defect.

## 4. Defects found in this pass

**N1 — D5 reopened through case- and normalization-insensitive spellings (VAL-F-MIGRATION).** `is_sidecar`
compares `os.path.realpath(backup)` with `realpath(store) + '-journal'|'-wal'|'-shm'` as byte strings; macOS APFS
(this volume: confirmed case-insensitive and Unicode-normalization-insensitive by probe F0) resolves
`S.SQLITE-journal`, `s.sqlite-JOURNAL`, `s.sqlite-Journal`, `S.sqlite-wal`, `s.sqlite-WAL` and the NFD spelling of
`café.sqlite-journal`/`-wal` to the very file SQLite owns. With a fresh copy of the seed fixture per spelling
(`probe_sidecar_case.py`, `sidecar_case.log`): the backup is written at that name, the migration transaction
runs, SQLite deletes/overwrites the file (rollback journal; or, for `-wal`, `pagerOpenWalIfPresent` removes a stray
WAL from a rollback-mode database), `COMMIT` succeeds, the post-commit verification raises `E_MIGRATION_BACKUP`
"The store was migrated but its backup … is missing", exit 1 — and the store now has `store_meta`,
`store_migrations` naming `…/S.SQLITE-journal` with a SHA-256 of a file that no longer exists, and **no backup
anywhere**. For `s.SQLITE-shm` / `s.sqlite-SHM` the migration returns `status: migrated` and the backup survives
at a name SQLite will clobber the moment the store is used in WAL mode. Exact spellings (`-journal`, `-wal`,
`-shm`, `./`, `../`, through a symlinked directory, store given through a symlink with the backup at the real
file's `-journal`) are all refused before any write with bytes equal to the seed (`sidecar.log` E1–E2; 9 of 9).
Fix shape: the fgates revalidation's own suggestion, refuse any backup whose *parent is the store's directory and
whose name casefolds/NFC-normalizes to the store's name plus `-journal|-wal|-shm`* (or more simply any sibling
whose normalized name starts with the store's normalized name followed by `-`), plus a regression test with the
case and NFD spellings; and make the post-commit check run **before** `COMMIT` is irreversible — i.e. verify the
backup still exists inside the transaction and `ROLLBACK` if it does not. Severity: medium (operator misuse, but
the result is an irreversible migration with a receipt row that lies and no backup; the default path is
unaffected). `product_defect: true`.

**N2 — `store-info` prints a Python traceback on a BLOB-valued `store_meta` row (VAL-F-MIGRATION).**
`describe_connection` copies `store_meta` values into `declared`; `json.dumps` then fails with `TypeError: Object
of type bytes is not JSON serializable`, exit 1, no JSON diagnostic (`semantics.log` D1l, store-info row). Bytes
unchanged. Every engine refuses the same store cleanly with `E_STORE_SEMANTICS`. Low. `product_defect: true`.

**N3 — a rejected `--inputs` creates the store and mints the identity, then the corrected invocation is refused
(VAL-E-REPLAY, O1 class, both engines).** `probe_lock_o1.py` C rows and `probe_inputs_followup.py`: `--inputs
'{"text": 5}'` (`E_INPUT_TYPE`), `{"text":"a","extra":1}`, `{}`, `[]` (`E_INPUT`) on a fresh path create the store
with one `g_runs` row whose identity carries the rejected inputs and no events, on the reference (3.11 and 3.15)
and on the native binary; the native binary refuses `{"text": NaN}` before the store (the input-boundaries
decision) but not a wrong type. The corrected `--inputs '{"text": "a"}'` under the same run id is then
`E_RUN_MISMATCH` on the reference, on native, and across engines (reference burns, native cannot use). Fuel,
depth and run-id are validated before the store on the reference (the lane's O1 fix holds: 6/6 fresh-path cases
leave no file; existing-store cases leave bytes unchanged). Typed-input validation lives in `evaluate`, after the
store opened, on both engines. Fix shape: validate the entry's typed parameters against `inputs` in
`execute_general` (and in `cli.rs` before `DurableHost::open`) with the evaluator's own predicate, as the lane did
for budgets. Severity: medium (an operator typo permanently burns a durable run id; the identity row is honest but
useless). `product_defect: true`.

**O1 on native (open, disclosed).** `--fuel 0`, `--fuel -3`, `--depth-limit 0`, `257`, `-1` on a fresh path
create the store with a `g_runs` row on the native binary (`lock_o1.log` C native rows); `--fuel 0` with a new id
on an existing store adds a row; `--run-id "bad id"` is refused before the store on native too. The receipt
discloses this, the patch exists and is not applied, the lane's own 4 subtests fail exactly as stated.
`product_defect: true` (apply `cli-rs-o1.patch` or its lines in the lane that owns `cli.rs`).

## 5. Never-migrated stores behave exactly as before (`probe_legacy_unchanged.sh` → `legacy_unchanged.log`)

`git archive HEAD language` exported to scratch; the same commands run on the exported package and on the working
tree, each on its own copy of the committed fixture: `store-info` read-only (file SHA unchanged, logical SHA
`2a2644cd…131e` on both); resume 1 → `paused` 7/8; resume 2 → `complete` 8/8 with receipt `sha256:c226a9d8…59db`
step 5; replay 3 → identical; `inspect` JSON **identical** (`528564b7…2cca`); `.dump` **identical**
(`76d8a89e…fa07`); the resulting store files are **byte-identical** (`cmp`). Codex's SQL dump
(`tests/fixtures/legacy-5e709ec.sql`) rebuilt into a store on both sides (`66157bc0…797c`): `inspect legacy`
identical, resume with the fixture program → `complete` 4/4, a new id `second` on the never-migrated store →
`paused` 2/4 on both, dumps identical. `store-info` on the committed fixture itself leaves it at
`bffc5f60…5380` with no sidecar.

## 6. Lock policy details (`probe_lock_o1.py` → `lock_o1.log`, `lock_o1_results.json`; `probe_inputs_followup.py` G4)

| Probe | Observed |
|---|---|
| B1 new id, no lock, fresh path (3.11 and 3.15) | `E_LOCK_REQUIRED`, directory stays empty |
| B2 new id, verified lock | `complete`, artifact `sha256:cb2a450c…d890` |
| B4 resume without / with lock | `complete`, same artifact, bytes unchanged |
| B5 existing store, new id, no lock (same or different inputs) | `E_LOCK_REQUIRED`, bytes unchanged, `g_runs` = `['r1']` |
| B5c resume with changed inputs, no lock | `E_RUN_MISMATCH` (identity, not lock) |
| B3a–f flipped module hash / zeroed `lock_hash` / empty / missing / `/dev/null` / `{}` | `E_LOCK_INVALID` ×4, `E_LOCK_MISSING`, `E_LOCK_SCHEMA`; no store |
| B3g–h module edited under a valid lock, new id and resume | `E_LOCK_MISMATCH`; no store / bytes unchanged |
| B3i module edited, no lock, resume | `E_RUN_MISMATCH` (closure hash in identity) |
| B3k lock of another program | `E_LOCK_MISMATCH`; no store |
| B6 `compile --lock` valid / tampered / none | compiled / `E_LOCK_INVALID` with no binary / compiled |
| B7 `check`; pure `run` of an effectful task; pure `run` of an effect-free program | checked; `E_HOST_REQUIRED` (not lock); complete |
| B8 legacy `run` without lock; legacy `run --lock` | mints (`paused`); `E_ARGUMENT` "Lockfiles apply to general module programs", no store |
| B9 native binary, new id, no lock | `complete` (documented non-enforcement; result equals the reference's) |
| B10a/e store path is a directory / dangling symlink, no lock | `E_LOCK_REQUIRED`, nothing created; with lock the directory is `E_HOST_IO`, no traceback |
| B10c/d legacy store, general program, new id, no lock / with lock | `E_LOCK_REQUIRED` / `E_STORE_SCHEMA`, bytes unchanged |
| B10f hand-forged `g_runs` row for the id, no lock | `E_RUN_MISMATCH` — but the open completes the schema (`CREATE TABLE IF NOT EXISTS`), so bytes change; pre-existing behaviour, observation |
| B11/G4 8 concurrent lockless new ids | all `E_LOCK_REQUIRED`, no file; 8 concurrent locked → 8 identities; 10 runs (5 locked, 5 lockless) racing for one id → exactly 1 identity, every process `complete` (the lockless ones resumed what a locked one minted, within the documented TOCTOU window) |

## Earlier defects: closed or open

| Defect | Status | What I observed |
|---|---|---|
| O1 (`native_revalidation_r1`): a rejected host bound opens the store | **Closed on the reference** for `--fuel`, `--depth-limit`, run id (6/6 fresh-path cases leave no file; existing-store cases leave bytes unchanged; 3.11 and 3.15). **Open on native** (5/5 budget cases create the store; disclosed, patch unapplied). **Open on both engines for `--inputs`** (N3, new scope the task named). |
| D5 (`fgates_revalidation_r1`): `--backup <store>-journal` accepted, deleted by the commit, receipt names a missing backup | **Closed for the exact spellings** (`-journal`, `-wal`, `-shm`, relative, `./`, `../`, symlinked directory, real-name through a symlinked store: 9/9 `E_MIGRATION_BACKUP` before any write). **Reopened as N1** for case-variant and NFD spellings on the default APFS volume. The second line of defence (post-commit verification) reports the loss but cannot prevent it. |

## Shared record snippets

For `VALIDATION.md` (independent validation table): `durable_policy_scrutiny_r1` — VAL-F-LOCK **PASS** (nine tampered-lock arrangements, concurrency, both interpreters; native non-enforcement as documented); VAL-F-MIGRATION **FAIL** (semantics enforcement verified on legacy, general and native engines with one code and unchanged bytes over 21 tamperings; never-migrated fixture and Codex dump byte-identical between HEAD and working tree; **N1** D5 reopened by case/NFD spellings on APFS: store migrated, backup destroyed, receipt row names a missing file; **N2** `store-info` traceback on a BLOB value); VAL-E-REPLAY **FAIL** (replay identity holds on both engines; O1 open on native for budgets as disclosed; **N3** typed-input rejection mints a dead identity on both engines).

For root `BUGS_AND_ITERATIONS.md`: N1 `migrate --backup` with a case-folded or NFD-normalized sidecar name migrates and loses the backup (APFS); N2 `store-info` crashes on BLOB `store_meta`; N3 rejected `--inputs` creates the store and burns the run id on both engines; O1 native still open pending `cli.rs`.

For `REMEMBRANCE.md`: "The sidecar check compared bytes; the filesystem compares names. On APFS a backup spelled `S.SQLITE-journal` is the journal, and the post-commit check could only announce the loss. The other lesson is older: `evaluate` is the wrong place to learn that the inputs were never valid, because by then the identity row exists."

## Limits

- One machine, one filesystem (APFS, case- and normalization-insensitive). N1 does not reproduce on a
  case-sensitive volume; it is the default macOS configuration that was tested. Not tried: a case-sensitive APFS
  volume, Linux.
- One rustc (Homebrew 1.99.1), one native binary built from the working tree at the time of the probe; the lane's
  `cli.rs` patch was not applied by me and its scratch build was not re-verified.
- The TOCTOU window between `run_exists` and the store open was exercised with ten racing processes once; the
  outcome (one identity, lockless racers resume) is the documented one, not a proof that nothing else can happen.
- WAL-mode stores were only tested as operator-created (`PRAGMA journal_mode=WAL`); the engines never set WAL.
- Message-text identity was compared for `run` and `runtime-inspect`; `reconcile` and `migrate` messages were
  compared only by code.
- The lane's test files were run once each on 3.11 as claim checks, not on 3.15; the full suite was not run.
- `store-info` on the D1l BLOB case was observed through the CLI only; the API path (`migration.store_info`) returns
  the bytes object without error and was not separately asserted.
- Nothing is committed; every finding is against the working tree at the time of the run (05:50–06:20 local).

## Files in this directory

`harness.py` (shared runner: SHA-256 before/after, sidecars, codes), `probe_lock_o1.py` → `lock_o1.log`,
`lock_o1_results.json`; `probe_semantics.py` → `semantics.log`, `semantics_results.json`, `semantics_analysis.log`;
`probe_sidecar.py` → `sidecar.log`, `sidecar_results.json` (first pass; E3/E4 there are confounded by the E2
symlink migration having already migrated `s.sqlite`, which is why `probe_sidecar_case.py` exists);
`probe_sidecar_case.py` → `sidecar_case.log`, `sidecar_case_results.json` (clean, one store per spelling);
`probe_legacy_unchanged.sh` → `legacy_unchanged.log`; `probe_inputs_followup.py` → `inputs_followup.log`,
`inputs_followup_results.json`; `lane_test_durable_policy_py311.log`, `lane_test_migration_py311.log` (receipt
claim checks). Failed or confounded attempts are retained, not deleted.
