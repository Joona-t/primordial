# Independent revalidation (round 1): lane `durable_policy_revalidation_r1`

Validator: Claude (Fable 5.1), 2026-10-27 (08:45–09:30 local), on `claude/primordial-language-continue` (HEAD `8f8b89b`,
working tree holding every lane's uncommitted edits). Revalidation of `validation/durable_policy_scrutiny_r1/report.md`
after the repair receipted in `reports/durable_policy_r1_repair_1.md`. Targets: **VAL-F-MIGRATION**, **VAL-F-LOCK**,
**VAL-E-REPLAY** as affected by the owner decisions of 2026-10-27 ("Store semantics enforcement": enforce it; "Lockfile
policy for durable runs": require `--lock` for new identities), plus defects **O1** (`native_revalidation_r1`) and **D5**
(`fgates_revalidation_r1`) and the earlier lane's **N1, N2, N3**. Receipts read as claims: `reports/durable_policy_r1.md`,
`reports/durable_policy_r1_repair_1.md` and their evidence directories.

Product read-only: nothing under `primordial/`, `tests/`, `benchmarks/`, docs or receipts was edited; the earlier report
was not modified. Everything here is under `language/validation/durable_policy_revalidation_r1/` (this report, five probe
scripts, one shell script, logs and JSON results) and scratch under `/private/tmp/durable_policy_revalidation_r1/` (left
in place, about 130 MB including a 17 MiB input file and the compiled binary). No commit, no network, no paid API, no
live trial, no full suite. Toolchain: `~/.local/bin/python3.11` (3.11.17), `.venv/bin/python` (3.15.1), Homebrew
cargo/rustc 1.99.1 with the shared target dir, `--offline --locked`. Home path written as `~` in every saved file.

## Verdict per target

| Target | Verdict | Basis (my own probes on the real CLI, the legacy runtime and a freshly compiled native binary) |
|---|---|---|
| VAL-F-MIGRATION | **PASS** | **N1/D5 closed**: 13 folded sidecar spellings (`S.SQLITE-journal`, `s.sqlite-JOURNAL`, `s.sqlite-Journal`, `S.sqlite-wal`, `s.sqlite-WAL`, `s.SQLITE-shm`, `s.sqlite-SHM`, `S.SQLITE-JOURNAL` on 3.15, NFC store/NFD backup for all three suffixes, NFD store/NFC backup, NFD+upper-case), the exact spellings, `./`, `../`, an upper-cased *directory* component, a symlinked store with the folded real-name sidecar and a symlinked directory alias are all `E_MIGRATION_BACKUP` **before any write** (seed bytes, no sidecar, directory unchanged: 24/24). Non-sidecar siblings (`-backup`, `-journal2`, `_journal`, `-journa`, `.-journal`, same name in another directory) still migrate with a backup that exists and matches the receipt row. A backup deleted or modified *inside* the transaction rolls back (`E_MIGRATION_BACKUP`, seed bytes, no `store_meta`). `--fault after-backup`/`before-commit` leave the seed bytes and a reusable backup; four concurrent migrations yield exactly one `migrated`, a `known` store and a receipt row naming an existing backup. **N2 closed**: `store-info` describes BLOB (`{"blob_hex": …}`), BLOB key (`repr`), INTEGER, REAL and NULL declarations with exit 0, no stderr, `status: unknown`, `semantics_conflict: true`; engines still refuse them. Semantics enforcement re-verified on nine `store_meta` tamperings × 11 surfaces across the legacy, reference and native engines (one code, word-for-word identical message for text values, bytes unchanged, no identity minted, 176/194 checks; the 18 "FAIL" marks are my own wrong expectation, §3). Never-migrated fixture and Codex dump **byte-identical** between `git archive HEAD` and the working tree (§5). New low **N5** (§4): a non-UTF-8 TEXT declaration is `E_HOST_IO` on the reference and a caught `E_NATIVE_PANIC` on native; bytes unchanged, no sidecar, so the refusal-without-mutation requirement holds and the target passes with the defect recorded. |
| VAL-F-LOCK | **PASS** | Both engines now apply the policy (per `simplicity_repair_1`; the repair receipt's "native does not enforce" sentence is stale). New identity without `--lock` → `E_LOCK_REQUIRED`, one message on both engines, no file of any name (fresh path, existing store, legacy store, directory path, dangling symlink, 8 concurrent lockless processes per engine). Verified lock → `complete`; resume with and without `--lock` on either engine and across engines returns the identical artifact with unchanged bytes. 16 tampered-lock arrangements: stale `lock_hash`, zeroed, other closure, wrong schema, extra field, alien semantics, empty, `{}`, `[]`, 2 MiB, missing, `/dev/null`, a directory → `E_LOCK_INVALID`/`E_LOCK_MISMATCH`/`E_LOCK_SCHEMA`/`E_LOCK_MISSING`, same code on both engines, no store (13/16 one code; the three divergences are the documented binary limit and one code-name difference, §6). Edited module under a valid lock: reference `E_LOCK_MISMATCH` (new id and resume), without lock `E_RUN_MISMATCH`. `compile --lock` valid compiles, tampered/other-closure → no binary; `compile`/`check` without lock unchanged; legacy `--lock` stays `E_ARGUMENT`, legacy minting without lock unchanged. 8 racers (both engines, half locked) for one id → exactly one identity. 114/125 checks pass; the 5 "FAIL" marks are §6. |
| VAL-E-REPLAY | **PASS** | **O1 closed on native**, **N3 closed on both engines**: 27 rejected invocations (`--fuel 0/-3/abc`, `--depth-limit 0/257/-1`, `--max-calls -1`, `--max-output-bytes -1`, `--timeout 0/nan/inf`, three malformed run ids, nine malformed `--inputs` including `null`, a list, an opaque handle, non-JSON, NaN, a 17 MiB input file, non-UTF-8 and missing input files, unknown entry) × both engines × with/without `--lock` on a fresh path: **no store file and no other file created in 108/108 runs**; the corrected invocation under the same run id then completes on each engine (and cross-engine: a reference rejection does not burn the id for native and vice versa). On an existing store every rejection leaves the bytes unchanged and `g_runs` exactly `['ok']` on both engines. Codes agree between engines for 23 of 27 cases; the four differences are an argparse usage error (rc 2) for a non-integer `--fuel` and a leading-dash run id on the reference, NaN (documented in `native-input-boundaries.md`), and the disclosed run-id/budget order. New low **N4** (§4): native validates `--max-calls` after the lock policy, so lockless + negative `--max-calls` is `E_LOCK_REQUIRED` on native and `E_BUDGET` on the reference; no store either way. Replay identity holds (resume identical; changed inputs `E_RUN_MISMATCH`). Python 3.15 spot checks agree. 247/259 checks; the 11 "FAIL" marks are the four divergences above (§4, §7). |

## Earlier defects: closed or open

| Defect | Status | What I observed |
|---|---|---|
| **N1** (`durable_policy_scrutiny_r1`): case/NFD sidecar spellings migrate and lose the backup | **Closed** | 13 folded spellings + directory-case + symlink variants refused before any write with the seed bytes and an empty directory (`sidecar_n1.log` F1–F3). A backup that vanishes or changes inside the transaction now rolls back (F7, F7b). Non-sidecar siblings still migrate (F4). |
| **N2**: `store-info` traceback on a BLOB `store_meta` value | **Closed** | BLOB value, BLOB key, BLOB `store_migrations` columns, INTEGER, REAL, NULL: exit 0, no stderr, `blob_hex`/`repr`/raw values, `status: unknown` with `semantics_conflict` (`storeinfo_n2.log` H1–H6). A non-UTF-8 TEXT value is `E_HOST_IO` (a diagnostic, no traceback) — see N5. |
| **N3**: rejected `--inputs` mints a dead identity on both engines | **Closed** | Nine malformed inputs on both engines, with and without lock: no file; corrected invocation completes; existing store bytes and `g_runs` unchanged (`inputs_o1_n3.log` I14–I26, E*, X1–X2, P). |
| **O1** (`native_revalidation_r1`): rejected host bounds open the store | **Closed on native** (reference was closed in round 1) | `--fuel 0/-3/abc`, `--depth-limit 0/257/-1`, `--max-output-bytes -1`, `--timeout 0/nan/inf`, `--max-calls -1`: no file on a fresh path; bytes and `g_runs` unchanged on an existing store (`inputs_o1_n3.log` I0–I10, E0–E10 native). Remaining nit N4 (order, not creation). |
| **D5** (`fgates_revalidation_r1`): `--backup <store>-journal` accepted, deleted by the commit | **Closed** | Exact and folded spellings refused before any write; pre-commit verification rolls back a lost backup; the case-variant self-alias `--backup S.SQLITE` is "Backup path is the store itself" with seed bytes (ad hoc, §3). |

## 1. What I read, and what I treated as claims

`language/AGENTS.md`, `ops/decisions/owner-decisions-2026-10-27.md`, `ops/guides/validation.md`, the three contracts,
`REMEMBRANCE.md`/`VALIDATION.md` latest sections, the earlier report and its probes, both receipts, the dated sections of
`design/migration.md` and `design/lockfile.md` (including "The binary applies the rule (repair `simplicity_repair_1`)"),
and the product code: `migration.py` (`folded`, `is_sidecar`, `displayable`, the pre-`COMMIT` backup check),
`general_runtime.execute_general`/`run_exists`, `general/evaluator.validate_inputs`, `runtime.check_declared_meta`/`Store`,
`__main__.py`, `cli.rs::admit_inputs`/`budgets`/`execute`, `durable.rs::check_declared_meta`/`validate_run_id`/`run_exists`.

Receipt claims re-run as claim checks (not my verdict basis): `test_durable_policy` on 3.11 → 5 tests OK
(`lane_test_durable_policy_py311.log`); `test_migration` on 3.11 → 12 tests OK (`lane_test_migration_py311.log`);
`test_durable_policy` on 3.15 → 5 tests OK (`lane_test_durable_policy_py315.log`).

## 2. Setup

`/private/tmp/durable_policy_revalidation_r1/pkg/`: the earlier lane's `main.prm` (`task main(text: Text) -> Artifact<Text>
effects [store.write] { return remember(util::label(text)); }`), `util.prm`, `caps.json` (`store.write: ["*"]`). `check` →
closure `d9fcf6f0…cdf98`; `lock` → `primordial.lock` (`lock_hash e9e44585…7b50`); `compile --lock` → `main-native`,
SHA-256 `ac558896…05ff`, `runtime_sources_sha256 5625338b…8cb9`, built from the working tree's `native_src`
(`logs/setup_compile.log` in scratch; the build was a cache hit in the shared target dir, so the binary equals the one the
working tree's sources produce). The binary always runs with `PATH=/nonexistent`.

## 3. VAL-F-MIGRATION

**Sidecar names (`probe_sidecar_n1.py` → `sidecar_n1.log`, `sidecar_n1_results.json`; 68/68 PASS, 6 NOTE).** The volume
is confirmed case- and normalization-insensitive (F0). Every refusal message is "Backup path is an SQLite sidecar of the
store (-journal/-wal/-shm); choose another name"; after every refusal `sha256(store) == bffc5f60…5380`, no
`store_meta`/`store_migrations`, and the directory lists only the store. Observations (F5): `straße.sqlite` with
`--backup strasse.sqlite-journal` and `İs.sqlite` with the casefold of `İ` are also refused; `casefold` maps `ß→ss` where
APFS does not, so the rule over-refuses a harmless name — deliberate per the design note ("does not depend on how the
filesystem folds"), recorded, not a defect. F7: with `migration.logical_hash` wrapped so the backup is unlinked (F7) or
appended to (F7b) at the third call (inside the transaction), the result is `E_MIGRATION_BACKUP "… vanished or changed
during the migration; the transaction was rolled back and nothing was changed"`, the store keeps the seed bytes and has no
`store_meta`. F8: four `migrate` processes at once → one `migrated`, three `unchanged`, `store-info` `known`, one receipt
row whose backup exists with the recorded hash, no sidecar. Ad hoc: `--backup S.SQLITE` (case variant of the store
itself) → "Backup path is the store itself", seed bytes.

**`store-info` on non-text declarations (`probe_storeinfo_n2.py` → `storeinfo_n2.log`, `storeinfo_n2_results.json`;
59/63 PASS, 1 FAIL = N5, 2 NOTE).** H1 BLOB semantics → `declared.semantics = {"blob_hex": "302e312e30"}`,
`semantics_conflict: true`, exit 0, empty stderr; the legacy engine (`run`, `inspect`) refuses it `E_STORE_SEMANTICS`, the
general engines `E_STORE_SCHEMA` (integer first), `migrate` `E_STORE_SEMANTICS`, bytes unchanged throughout. H2 BLOB in
`store_migrations.backup`/`backup_sha256` → rendered as hex, `status: known`. H3 BLOB key → `b'migrated_by'`. H4/H5/H6
INTEGER 7, REAL 1.5, NULL (table rebuilt without `NOT NULL`) → described and refused the same way. H7 is §4 N5.

**Semantics enforcement, three engines (`probe_semantics.py` → `semantics.log`, `semantics_results.json`; 176/194).**
General store minted by the reference (`ref-1`, lock) and the native binary (`nat-1`, lock): same artifact
`sha256:cb2a450c…`; `migrate --to meta-1` declares `primordial-general-2`/`primordial-general-1`. Nine tamperings (alien
semantics, the legacy engine's `0.1.0`, the legacy format `primordial-core-1`, alien format, case variant, trailing space,
empty, Cyrillic homoglyph, BLOB of the right bytes), each across reference `run` (resume), `run` (new id, verified lock),
`runtime-inspect`, `reconcile --attest`; native the same four; legacy `run` and `inspect` on the general store; `migrate`:
every surface refuses with bytes unchanged and no sidecar, no identity minted, `store-info` still describes the store as
`unknown`/`semantics_conflict`; reference and native messages are word-for-word identical for every text value. Restored,
both engines resume with the identical artifact. `semantics` row deleted → engines open (design: missing row passes),
`migrate` refuses. `user_version=7` + alien → `E_STORE_SCHEMA` on both. Legacy fixture migrated then declared as the
general engine's values or alien: legacy `run` (resume and new id) and `inspect` → `E_STORE_SEMANTICS`; reference and
native → `E_STORE_SCHEMA`; restored, `inspect` equals the baseline and the run resumes `paused`.

The 18 "FAIL" marks in `semantics.log` are all "legacy run/inspect on the **general** store" answering `E_STORE_SCHEMA`
where my script expected `E_STORE_SEMANTICS`: the general store has `user_version` 2 and the legacy `Store` checks the
integer before `check_declared_meta` (`runtime.py` lines 72–78), so the code is the documented one; bytes unchanged in
every case. My expectation was wrong, not the product.

## 4. Defects found in this pass (all low; none fails a target)

**N4 — native validates `--max-calls` after the lock policy (VAL-E-REPLAY, parity of codes).** `cli.rs::execute` checks
`--timeout` and `--max-output-bytes` before grants, but `counter(&options, "--max-calls", 100)` is evaluated while
building `host_options` (line ~413), after the `E_LOCK_REQUIRED` check (line ~407). So `--max-calls -1` without `--lock`
on a fresh path is `E_LOCK_REQUIRED` on native and `E_BUDGET` on the reference (`budget_from_args` runs before
`execute_general`); with `--lock` both say `E_BUDGET`. No store is created in any of the four runs (`inputs_o1_n3.log`
I6), so the O1 requirement holds; only the code differs for a doubly faulty invocation. Fix shape: evaluate the
`--max-calls` counter beside `--max-output-bytes`. Severity low. `product_defect: true`.

**N5 — a non-UTF-8 TEXT `store_meta` value panics the native engine (caught) and is `E_HOST_IO` on the reference
(VAL-F-MIGRATION, parity of codes and robustness).** `UPDATE store_meta SET value=CAST(X'ff00fe' AS TEXT) WHERE
key='semantics'` on a migrated store. Reference `run`/`runtime-inspect`, legacy `run`/`inspect`, `store-info` and
`migrate`: `E_HOST_IO "Could not decode to UTF-8 column 'value' with text '�'"` (a diagnostic, no traceback, bytes
unchanged). Native `run` (resume) and `runtime-inspect`: `E_NATIVE_PANIC "Native runtime panicked"`, stderr `panicked at
…/rusqlite-0.32.1/src/types/from_sql.rs:251:18: invalid UTF-8: Utf8Error { valid_up_to: 0, error_len: Some(1) }`
(`durable.rs::check_declared_meta` reads the column as `rusqlite::types::Value`, whose `Text` arm requires valid UTF-8);
bytes unchanged, no sidecar, exit 1 with a diagnostic JSON (`storeinfo_n2.log` H7, H7g). The owner's decision names a
*mismatching semantics string*; an undecodable value is not a string, and every engine refuses before mutation, so the
target passes. But the engines disagree, neither says `E_STORE_SEMANTICS`, and the native path is a panic rather than a
decision. Fix shape: read the column as `ValueRef`/bytes on native and treat anything that is not exactly the expected
UTF-8 text as a mismatch; on the reference, decode `store_meta` values with `text_factory=bytes` (or catch the decode
error) in `check_declared_meta` and `describe_connection` and report `E_STORE_SEMANTICS`. Severity low.
`product_defect: true`.

**Observations, not defects.** (a) Reference `--fuel abc` and `--run-id -x` are argparse usage errors (rc 2, no JSON);
native answers `E_BUDGET` / `E_RUN_ID`; `--run-id=-x` is `E_RUN_ID` on the reference and `E_ARGUMENT "Unknown or
incomplete option"` on native (no `=` syntax). No file in any case; pre-existing CLI surface, outside the owner decisions.
(b) `{"text": NaN}`: reference `E_INPUT_TYPE` (Python's JSON accepts NaN), native `E_INPUT "Inputs must be valid JSON"` —
`ops/decisions/native-input-boundaries.md` records this. (c) `--fuel 0` with a malformed run id: reference `E_RUN_ID`,
native `E_BUDGET` — the disclosed order difference. (d) The lock items in §6.

## 5. Never-migrated stores behave exactly as before (`probe_legacy_unchanged.sh` → `legacy_unchanged.log`)

`git archive HEAD language` exported to scratch and the same commands run there and on the working tree, each on its own
copy of the committed fixture (`bffc5f60…5380`): `store-info` read-only (file SHA unchanged, logical `2a2644cd…131e`
both); resume 1 → `paused` 7/8; resume 2 → `complete` 8/8, receipt `sha256:c226a9d8…59db` step 5; replay 3 identical;
`inspect` JSON **identical** (`528564b7…2cca`), `.dump` **identical** (`76d8a89e…fa07`), resulting store files
**byte-identical** (`cmp`; `edaa6a24…0590` on both). Codex's SQL dump rebuilt on both sides (`66157bc0…797c`): `legacy`
resumes to `complete` 4/4, a new id `second` on the never-migrated store → `paused` 2/4 on both, dumps identical
(`dc873139…8c8e`). `store-info` on the committed fixture itself leaves it at `bffc5f60…5380`.

## 6. VAL-F-LOCK details (`probe_lock.py` → `lock.log`, `lock_results.json`)

| Probe | Observed (both engines unless stated) |
|---|---|
| L1 new id, no lock, fresh path | `E_LOCK_REQUIRED`, one message on both engines ("A new durable run identity requires --lock with a verified lockfile; run r1 does not exist in this store and nothing was created"), directory stays empty |
| L2 new id, verified lock | `complete`, `Artifact<Text>` handle |
| L3 resume without / with lock; the other engine resumes | identical artifact, bytes unchanged (6/6) |
| L4 existing store, new id, no lock (same or other inputs); resume with changed inputs | `E_LOCK_REQUIRED` ×2 (bytes unchanged); `E_RUN_MISMATCH`; `g_runs == ['r1']` |
| T1 stale `lock_hash` after flipping a module sha / T2 zeroed `lock_hash` | `E_LOCK_INVALID` both |
| T3 module sha flipped **and `lock_hash` recomputed** / T9 module entry removed and recomputed | reference `E_LOCK_MISMATCH` ("Locked module util has changed" / "Closure differs from lock; unlocked: ['util']"); **native accepts and mints** — the documented limit ("A binary has no module sources, so the per-module byte hashes are not re-read at run time"; the lock's `closure_hash` and `entry` equal the embedded IR's). Recorded as a limit of the design, not a defect; the owner may want it in the lockfile doc's user-facing text. |
| T4 other closure, recomputed | `E_LOCK_MISMATCH` both |
| T5 wrong schema | `E_LOCK_SCHEMA` both |
| T6 extra field (recomputed) / T8 alien semantics (recomputed) | `E_LOCK_SCHEMA` both / `E_LOCK_SCHEMA` both |
| T7 `entry` renamed to `util` (recomputed) | reference `E_LOCK_INVALID` ("Lock entry for util points at util.prm instead of main.prm"), native `E_LOCK_MISMATCH` ("Closure hash differs from lock") — both refuse, no store; code-name difference only (observation) |
| T10 empty / T11 `{}` / T12 `[]` / T13 2 MiB | `E_LOCK_INVALID`/`E_LOCK_SCHEMA` identical per case on both |
| T14 missing / T15 `/dev/null` / T16 a directory | `E_LOCK_MISSING` / `E_LOCK_INVALID` / `E_LOCK_MISSING`, identical on both |
| M1–M6 module edited on disk | reference: valid lock new id `E_LOCK_MISMATCH`, no lock `E_LOCK_REQUIRED`, resume with lock `E_LOCK_MISMATCH`, resume without `E_RUN_MISMATCH`, restored resumes; native with the edited source on disk and a valid lock runs (binary embeds its closure; documented) |
| C1–C6 `compile --lock` valid / tampered / other closure / none; `check`; `lock` | compiled / `E_LOCK_INVALID` no binary / `E_LOCK_MISMATCH` no binary / compiled / checked / ok |
| G1–G2 legacy `run` without lock mints; legacy `--lock` | `paused`; `E_ARGUMENT`, bytes unchanged |
| G3 legacy store, general program, new id, no lock / with lock | `E_LOCK_REQUIRED` (bytes unchanged) / `E_STORE_SCHEMA` (bytes unchanged), both engines |
| G4–G6 store path is a directory / dangling symlink / unwritable directory | no lock → `E_LOCK_REQUIRED`, nothing created; with lock → `E_HOST_IO` on both, no traceback, no panic, nothing created |
| G7 `runtime-inspect --lock` | native `E_ARGUMENT`; reference argparse rc 2 (option not defined there) |
| G8 hand-forged `g_runs`-only file, no lock | `E_STORE_SCHEMA` both, bytes unchanged |
| K1/K2 8 concurrent lockless / locked new ids per engine | all `E_LOCK_REQUIRED` + no file / 8 identities all `complete` |
| K3 8 racers for one id, both engines, 4 locked 4 lockless | exactly one identity; all eight `complete` (the lockless ones resumed what a locked one minted, inside the documented TOCTOU window) |

## 7. VAL-E-REPLAY / O1 / N3 details (`probe_inputs_o1_n3.py` → `inputs_o1_n3.log`, `inputs_o1_n3_results.json`)

The full code table (reference/native × lock/no lock) is printed at the end of `inputs_o1_n3.log`. Every one of the 27
cases on both engines, with and without `--lock`, left `store_exists_after=False` and `dir_unchanged=True` on a fresh
path (108 runs). The corrected `{"text": "a"}` under the same run id then completed on the engine that had refused (and
X1/X2: across engines, after which the other engine resumes without a lock with unchanged bytes). On an existing store
minted with `ok`, all 24 applicable rejections on each engine left the bytes unchanged, no sidecar and `g_runs == ['ok']`.
Python 3.15: `--fuel 0`, `{"text": 5}`, `[]` on a fresh path → no file. The 11 "FAIL" marks are: `fuel abc` and
leading-dash run id (argparse rc 2 on the reference, codes on native; §4 obs. a), `max-calls -1` (N4), NaN (obs. b),
`fuel 0 + bad run id` (obs. c).

## Shared record snippets

For `VALIDATION.md` (independent validation table): `durable_policy_revalidation_r1` — VAL-F-MIGRATION **PASS** (N1/D5
closed: 24 folded, relative, directory-case and symlink sidecar spellings refused before any write; in-transaction backup
loss rolls back; N2 closed for BLOB/INTEGER/REAL/NULL; semantics enforcement re-verified on three engines; never-migrated
fixture and Codex dump byte-identical HEAD vs working tree; low N5: non-UTF-8 `store_meta` text is `E_HOST_IO` on the
reference and a caught `E_NATIVE_PANIC` on native, bytes unchanged); VAL-F-LOCK **PASS** (both engines enforce; 16
tampered-lock arrangements, concurrency, odd paths; native cannot re-read module bytes, as documented); VAL-E-REPLAY
**PASS** (O1 closed on native, N3 closed on both engines: 108 rejected invocations leave no file, corrected invocation
completes, existing stores unchanged; low N4: native checks `--max-calls` after the lock policy).

For root `BUGS_AND_ITERATIONS.md`: N1, N2, N3, D5 and native O1 revalidated closed 2026-10-27. Open low: N4 native
`--max-calls` order vs lock policy (`E_LOCK_REQUIRED` vs reference `E_BUDGET`, no store either way); N5 non-UTF-8
`store_meta` value → reference `E_HOST_IO`, native caught panic `E_NATIVE_PANIC`, neither `E_STORE_SEMANTICS`, bytes
unchanged.

For `REMEMBRANCE.md`: "The second pass found the folding where the first had found the folds: `ß` and `ss` are one name
to `casefold` and two files to APFS, and the rule refuses both because it was written not to ask the filesystem. The
cost is a harmless name an operator cannot use; the gain is one rule on every volume. What remained was not in the
names at all: a value that is not text reaches the native check as a panic, and a budget counter read one line too late
answers with the lock's words."

## Limits

- One machine, one default APFS volume (case- and normalization-insensitive). The folded refusal is filesystem-independent
  by construction; a case-sensitive volume or Linux was not tried.
- One rustc (Homebrew 1.99.1); the native binary came from the shared target cache (a hit on identical sources), not a
  cold build; its `runtime_sources_sha256` is recorded in `logs/setup_compile.log` (scratch).
- The in-transaction backup-loss check (F7/F7b) was exercised through the API with `logical_hash` wrapped, not by a
  racing process; the concurrency run (F8) started its four processes serially (Python start-up spaces them), so it shows
  no corruption but is not a tight race.
- K3 exercised the documented TOCTOU window once with eight racers; the outcome (one identity, lockless racers resume) is
  the documented one, not a proof that nothing else can happen.
- WAL-mode stores were not re-tested in this round (the earlier report's D2 limit stands).
- Message-text identity was asserted for `run`/`runtime-inspect`/`reconcile` on text values; `migrate` and legacy messages
  were compared by code.
- `test_durable_policy` and `test_migration` were run on 3.11 as claim checks; `test_durable_policy` also on 3.15; the full
  suite was not run.
- Nothing is committed; every finding is against the working tree at the time of the run.

## Files in this directory

`harness.py` (shared runner: SHA-256 before/after, sidecars, directory listings, codes); `probe_sidecar_n1.py` →
`sidecar_n1.log`, `sidecar_n1_results.json`; `probe_storeinfo_n2.py` → `storeinfo_n2.log`, `storeinfo_n2_results.json`;
`probe_inputs_o1_n3.py` → `inputs_o1_n3.log`, `inputs_o1_n3_results.json`; `probe_lock.py` → `lock.log`,
`lock_results.json`; `probe_semantics.py` → `semantics.log`, `semantics_results.json`; `probe_legacy_unchanged.sh` →
`legacy_unchanged.log`; `lane_test_durable_policy_py311.log`, `lane_test_migration_py311.log`,
`lane_test_durable_policy_py315.log` (receipt claim checks). Wrong expectations of mine (semantics D1 legacy rows; the
argparse rows) are retained in the logs as "FAIL" marks and explained above, not deleted.
