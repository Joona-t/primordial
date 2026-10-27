# Independent revalidation — lane `fgates_revalidation_r1`

Targets: VAL-F-PACKAGE, VAL-F-REPRO, VAL-F-LOCK, VAL-F-MIGRATION. This is the revalidation after the repair
receipt `reports/fgates_repair_1.md`, which answered the four defects D1–D4 of the earlier independent report
`validation/fgates_scrutiny_r1/report.md`. Both were read as claims. Every observation below comes from
commands run in this session (2026-10-27, 04:20–04:45 local); nothing from the earlier lane's logs is cited
as evidence, and the earlier report was not modified.

Validator: Claude (Fable 5.1) on macOS arm64 (Darwin 27.0.0). Checkout `~/Documents/primordial`, branch
`claude/primordial-language-continue`, HEAD `d5a657e`, working tree carrying other lanes' uncommitted edits
(the repair's five product files and four test files among them, plus `__main__.py`, `native_backend.py`,
`native_src/src/cli.rs`, `distribution_cli.py`, `notices.py`, docs). The product was read-only for me; the only
paths I created are this directory and `/private/tmp/fgates_revalidation_r1/` (left in place, ~2.9 GiB; disk
stayed above 16 GiB free). Toolchain: `~/.local/bin/python3.11` = 3.11.17 (setuptools 84.0.0); `.venv/bin/python`
= 3.15.1; `cargo`/`rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)`; system `/usr/bin/python3` = 3.9.6. No
network, no paid API, no live trial, no git commit/push/branch change, no full-suite run. Lean not needed.
The four lane test files were run (allowed for this lane); the integrator runs the full suite.

## Verdicts

| Target | Verdict | Basis (all reproduced here; logs next to this file) |
|---|---|---|
| VAL-F-PACKAGE | **PASS** | Wheel I built (`bb98b9d3…3fe6`) installed into a fresh 3.11 venv with `pip --no-index --no-deps`; from an unrelated cwd with `PYTHONPATH` unset: `--version`, `check`, `run` (byte-identical to the checkout's reference evaluator), typed `E_TYPE` diagnostic, durable `run` x3 on a general store (paused → complete, stock 12, identical replay), `runtime-inspect`, legacy `inspect` refusing the general store (`E_STORE_SCHEMA`), `compile` through the installed CLI and the binary running with `env -i PATH=/nonexistent` matching the reference. `Requires-Python >=3.11` refuses the 3.9 interpreter; no Cargo on PATH → `E_NATIVE_TOOLCHAIN`, no output. `native_src` and `proof_resources` in the wheel identical to the checkout; sdist has 0 forbidden members. `installed-cli.log`, `package-build.log`. |
| VAL-F-REPRO | **FAIL** (new defect D6; every previously claimed piece of evidence holds) | Two clean roots, different cwd, `TMPDIR`, `CARGO_HOME` (367 MB registry copy) and target dirs: wheel, normalized sdist and native indexer binary byte-identical (`bb98b9d3…`, `9f704e49…`, `b3c6a20e…`, Mach-O UUID `110BFEA6-B10F-3927-905B-98BA86AA2DC2`); a third build from the installed wheel into the shared target dir and a fourth into a fresh target dir give the same binary. Tampered `Cargo.lock` checksum with a stale `release/primordial-program` present, empty `CARGO_HOME`, registry copy with `ahash 0.8.12` really removed (existing and fresh target dir), existing output path: all `E_NATIVE_BUILD`/`E_HOST_IO`, no output written. Edited `NOTICE` and a different `--epoch` → different hashes, `package-compare` names them. **But** with `RUSTFLAGS` set in the operator's environment (even to the empty string) Cargo drops the `--config build.rustflags` remap: the binary differs (`ce621dde…`, `1b00ce28…`), embeds the real registry path 255 times, and `compile --json` still reports `status: compiled` and the full `path_remap` table as if it had applied. The contract requires environment assumptions to be explicit; this one is stated nowhere and the receipt is false under it. `native-two-roots.log`, `native-venv.log`, `repro-tamper.log`, `missing-crate.log`, `rustflags.log`. |
| VAL-F-LOCK | **PASS** (D3 closed) | Own four-module package (`main` → `util` → `data`, `main` → `lib.math`); 90 probes against the real CLI: independent recomputation of lock entries (paths, SHA-256, byte counts, `lock_hash`, `closure_hash`), reuse, location independence, edited/missing/directory/symlink/hard-link/dangling cases (both hard-link arrangements: `E_LOCK_MISMATCH` when the first-visited module's bytes changed, `E_LOCK_COLLISION` when they did not), 27 lock-document tamperings (BOM, CRLF, empty, array, >4 MiB, stale/refreshed hashes, bad `bytes`, seven unsafe paths, redirected and case-changed paths, schema/semantics, extra/missing fields, removed/added modules, wrong entry, wrong `--root`), unicode names (ASCII-only grammar), legacy sources, creation hazards, 12 concurrent creators, 10 racing `--update` writers. Twenty-two symlink-loop probes (module file, two-hop chain, directory, entry, `--root`, `--lock` path; Python 3.11 and 3.15) all end in a JSON diagnostic with empty stderr. Every rejection left every file's bytes unchanged, created no store, binary or lock, and left no temp file. `lock-probe.log`, `lock-results.json`. |
| VAL-F-MIGRATION | **PASS** (D1 closed; new low-severity defect D5 recorded) | Own prechange store built by running the seed commit's own code from `git archive 5e709ec` — byte-identical (`bffc5f60…5380`) to the committed fixture and its receipt claim. `store-info` read-only (bytes identical; works on a read-only file in a read-only directory). `migrate` → backup equal to the pre-store under my own digest, `user_version` unchanged, original tables untouched, resume paused 7 → complete 8 → identical replay, second migrate `unchanged`. Both fault points, a real lock held by another process (10.5 s → rolled back), eight concurrent migrates (one receipt), tampered backup, WAL mode, Codex's SQL dump. Rejections (`user_version` 7/2/9, extra/missing table, zero bytes, garbage, truncated, unknown migration, edited semantics/format, missing semantics row, differing backup, backup = store in nine spellings, hard link to the store in two arrangements, symlink): file bytes identical and no backup created in every one. A general inventory store migrated, then replayed by the reference runtime and by a freshly compiled Rust binary with `PATH=/nonexistent`, identical results; a new run started by the native binary and continued by the reference agrees. `migration-probe.log`, `migration-results.json`, `migration-extra.log`. |

## Earlier defects: closed or not

| Earlier defect | Status | What I observed now |
|---|---|---|
| D1 `migrate --backup` naming the store (same path or hard link) migrated with no backup | **Closed** | `--backup self.sqlite` → `E_MIGRATION_BACKUP` "Backup path is the store itself", exit 1, `shasum -c` OK, no `.bak`, tables still the legacy five. Same for `sub/s.sqlite`, `./sub/s.sqlite`, `sub/../sub/s.sqlite`, through a symlinked directory (`sublink/s.sqlite`), absolute with `./` and `link/..` components, and from `cwd=sub`. Hard link next to the store and a hard link in another directory with the store given through a symlinked dir: refused, one inode, bytes unchanged. A real separate backup is still `created`; a symlink is still refused. The new test fails on HEAD's `migration.py` (`failures=5`, "Diagnostic not raised") and passes on the working tree. `migration-extra.log` A–C, `old-code-tests.log`. |
| D2 `primordial package` dereferenced symlinks | **Closed** | File link `primordial/evil.py` → `E_PACKAGE_INPUT` naming it; directory link `apps/vendored` → same; dangling link, top-level `NOTICE` as a link, a relative link three levels deep, `apps/self → .`: all `E_PACKAGE_INPUT`, no output directory, source tree unchanged. Links under ignored names (`native_src/target`, `*.sqlite`, `.DS_Store`, inside `__pycache__`, a dir named `out`, an unstaged top-level name) are not inputs: build proceeds and the wheel equals the clean reference hash. The new test fails on HEAD's `packaging.py` and passes now. `repro-tamper.log` §9, `d2-variants.log`, `old-code-tests.log`. |
| D3 symlink loop → `RuntimeError` traceback on Python 3.11 | **Closed** | Loop at `data.prm`: `run --lock`/`check --lock`/`compile --lock` → `E_LOCK_MISSING`; plain `check`/`run`/`lock` → `E_IMPORT`; two-hop loop and a loop at the directory `lib` likewise; `--root` loop → `E_LOCK_ENTRY` / `E_IMPORT`; `--lock` path loop → `E_LOCK_MISSING`. All with empty stderr, exit 1, no store/binary/lock, bytes unchanged; same under Python 3.15. A loop at the *entry* `main.prm` is `E_HOST_IO` "[Errno 62] Too many levels of symbolic links" (the CLI reads the entry to pick legacy vs general before the loader runs) — a clean diagnostic, not the codes I guessed, recorded as an observation. The new test fails on HEAD (`failures=5, errors=1`, tracebacks) and passes now. `lock-probe.log` §3b, `old-code-tests.log`. |
| D4 `E_NATIVE_BUILD`, `E_NATIVE_RESOURCES` unregistered | **Closed** | My own scan (`probe_registry.py`, wider than the repair's: any `E_` literal in `primordial/**/*.py`): 138 registered codes, kept sorted; 134 Python emission-site codes, 0 unregistered; 137 any-literal codes, 0 unregistered. 15 Rust-emitted codes (`E_IR_*`, `E_NATIVE_PANIC`) remain unregistered exactly as the repair discloses. The new registry test fails on HEAD's registry and passes now. `registry-check.log`. |

## New defects found in this pass

**D6 — `RUSTFLAGS` in the operator's environment silently defeats path remapping and the compile receipt
misreports it (VAL-F-REPRO).** `native_backend.cargo` runs Cargo with the inherited environment and passes the
`--remap-path-prefix` flags through `--config build.rustflags=[…]`. Cargo gives the `RUSTFLAGS` environment
variable precedence over that config, so when it is set the remap flags are not passed at all. Reproduced in
`rustflags.log`: baseline `b3c6a20e…`; `RUSTFLAGS='--cap-lints=warn'` → `status: compiled`, `binary_sha256
ce621dde…`, `strings` shows 231 home-directory-prefixed strings and 255 occurrences of `/.cargo/registry` (the
baseline has 0 and remaps them to `/primordial-build/registry`); `RUSTFLAGS=''` → `1b00ce28…`, also 255
registry paths. In both cases the JSON result still prints the complete `path_remap` table, so a receipt
comparison across two roots would show matching `path_remap` fields and differing binaries with nothing
in the receipt explaining why; two roots with different `CARGO_HOME` (as root-two here) would disagree.
`CARGO_BUILD_RUSTFLAGS` does not override `--config` (binary identical to baseline). A control build without
the variable returns to `b3c6a20e…`. No document states the assumption that `RUSTFLAGS` must be unset;
`design/reproducibility.md` says "The compile result records the mapping". Severity: medium. Fix: run Cargo
with `RUSTFLAGS`, `CARGO_ENCODED_RUSTFLAGS` and `CARGO_TARGET_<triple>_RUSTFLAGS` removed from the child
environment (or pass the remap through `CARGO_ENCODED_RUSTFLAGS`, which has the highest precedence), record
the effective rustflags in the result, state the assumption in the design note, and add a test that sets
`RUSTFLAGS` and asserts the binary hash is unchanged. `product_defect: true`.

**D5 — `migrate --backup` at the store's SQLite sidecar name is accepted, written, then deleted by the
migration's own commit; the receipt records a backup that does not exist (VAL-F-MIGRATION).** `migrate --store
j2.sqlite --to meta-1 --backup j2.sqlite-journal` → `status: migrated`; immediately afterwards `ls j2.sqlite*`
shows only the store (SQLite removes `<db>-journal` when the rollback journal commits), while `store-info`
reports `migrations[0].backup = 'j2.sqlite-journal'` with a `backup_sha256`. The repair's boundary note
anticipated an *existing* sidecar being refused by hash mismatch but not the absent-sidecar case. Severity:
low (explicit operator misuse; default path unaffected). Fix: refuse backup paths `store + '-journal'`,
`'-wal'`, `'-shm'` (or any sibling whose name starts with the store's name followed by `-`) in `make_backup`,
and verify the backup still exists after commit before writing its row; add a test. `migration-extra.log` G.
`product_defect: true`.

## Observations that are not defects

- Lock: an entry loop is `E_HOST_IO`, not `E_LOCK_ENTRY`/`E_IMPORT` (see D3 row). Entry replaced by invalid
  UTF-8 → `E_ENCODING`; a module replaced by a directory at lock creation → `E_HOST_IO` "Is a directory". All
  before any effect, bytes unchanged.
- Package: a FIFO at `primordial/fifo.py` → `E_HOST_IO` "is a named pipe" from `copytree`, no hang, no
  output, tree unchanged (`d2-variants.log` 10k). `--source` given as a symlink to the tree builds the
  reference wheel. A hard link inside the tree builds (a hard link is a file); its wheel differs because it
  is an extra member.
- Migration: `--backup /dev/null`, `--backup <dir>` and `--backup j.sqlite-journal` after a *successful*
  migration return `unchanged` (the store already carries meta-1) — the backup argument is not consulted on
  an already migrated store. Two copies of one store: `--backup` naming the other copy is a `reused` backup
  by equal logical hash, as the repair's note describes; the other copy is only read.
- Repro: the binary hash `b3c6a20e…` differs from the earlier lane's `7ff1c3fb…` because another lane
  changed `native_src/src/cli.rs` since; the wheel/sdist hashes differ from the repair receipt's `9af67cdc…`
  because the working tree moved on. Remaining absolute prefixes in the baseline binary are exactly the
  disclosed toolchain ones (`/rustc/<commit>` 78, `/opt/homebrew` 39, `/rust/deps` 9, `/dev/null` 1,
  `/primordial-build/registry` 231); 0 occurrences of either root path.
- My shell logs print `exit=$?` after a `| head -c N` pipe in several places; that number is `head`'s exit
  status, not the CLI's. The JSON `status`/`diagnostic` and the `ls` of the output path on the next line are
  the evidence in those places. The Python probes record the real return code.
- Repair-receipt test counts reproduced: 3.11 — `test_lockfile` 10 OK, `test_migration` 9 OK, `test_editor`
  13 OK, `test_reproducibility` 6 OK (108 s); 3.15 — 10/9/13 OK. `lane-tests-py311.log`,
  `lane-test-repro-py311.log`, `lane-tests-py315.log`.

## What I ran (summary; full outputs in the named logs)

1. `probe_package_build.sh` → `package-build.log`: rsync of the working tree's `language/` into `root-one`
   and `root-two` (excluding caches, stores, `target`, `validation`, `reports`, `live-trials`), `primordial
   package` in each, `shasum`, `cmp`, `package-compare` → `identical`.
2. Fresh venv `venv-one` from the root-one wheel; `probe_installed_cli.sh` → `installed-cli.log` (cwd
   `/private/tmp/fgates_revalidation_r1/work`, `PYTHONPATH` unset; also the README `build_meta.build_wheel`
   path into a second venv, and the 3.9 refusal).
3. `probe_native_two_roots.sh` → `native-two-roots.log` (root-one: relative paths, default `CARGO_HOME`, own
   target; root-two: other cwd, absolute paths, `CARGO_HOME` copy, `TMPDIR`, own target) and
   `probe_native_venv.sh` → `native-venv.log` (installed wheel, shared target dir); hashes, `dwarfdump --uuid`,
   `strings` prefix census.
4. `probe_repro_tamper.sh` → `repro-tamper.log` (tampered `Cargo.lock` with stale artifact, empty
   `CARGO_HOME`, existing output, no cargo, edited `NOTICE`, other `--epoch`, existing output dir, missing
   `LICENSE`, D2 file and directory links). Its case 3 did not remove the crate (the removal had been manual in
   the earlier lane), so `probe_missing_crate.sh` → `missing-crate.log` reruns it with `ahash 0.8.12` really
   deleted from `src` and `cache`, against the existing and a fresh target dir, then restores it and rebuilds
   to the baseline hash. Case 10 of the tamper script printed nothing because macOS has no `timeout`;
   `probe_d2_variants.py` → `d2-variants.log` holds those thirteen cases with real timeouts.
5. `probe_lock.py` → `lock-probe.log`, `lock-results.json` (90 probes; three "FAIL" lines are the entry-loop
   `E_HOST_IO` expectation differences discussed above; the file is the earlier lane's probe with its three
   expectation errors corrected to the observed codes and a §3b D3 block added).
6. `probe_migration.py` → `migration-probe.log`, `migration-results.json` (48 probes, 0 FAIL);
   `probe_migration_extra.sh` → `migration-extra.log` (D1 spellings and hard links, `-journal`/`/dev/null`/
   directory backups, twin stores, native-first run, fixture hash comparison, and §G for D5).
7. `probe_registry.py` → `registry-check.log` (D4).
8. `probe_old_code.sh` → `old-code-tests.log`: copy of `language/` with the five repaired product files
   restored from `HEAD` via `git show`; each new test run with `-k` fails there (the migration one after the
   fixture store was copied in, since my rsync excluded `*.sqlite`) and passes on the working tree.
9. `probe_rustflags.sh` → `rustflags.log` (D6), plus the four lane test files on 3.11 and three on 3.15.

## Limits

- Identity is shown on one toolchain installation and one machine (Homebrew rustc 1.99.1); not across rustc
  builds, rustup vs Homebrew, or machines. Not claimed by the receipts either.
- The RUSTFLAGS finding was exercised in one root; the two-root disagreement under `RUSTFLAGS` is inferred
  from the embedded registry path differing between `CARGO_HOME` locations, not built twice.
- `CARGO_ENCODED_RUSTFLAGS` and `CARGO_TARGET_<triple>_RUSTFLAGS` were not tried; only `RUSTFLAGS` (two values)
  and `CARGO_BUILD_RUSTFLAGS`.
- The installed-sdist path (`pip install` of the normalized `.tar.gz`) was not exercised (needs a build
  backend in the venv or network).
- Python 3.12 was not used; D3's closure is observed on 3.11.17 and 3.15.1.
- Only the additive `meta-1` migration exists; no row-rewriting migration could be exercised. `applied_at`
  was not compared.
- The verify-then-load race in the lockfile was not reproduced dynamically (code analysis only, as before).
- Concurrency probes used threads launching processes on one machine and one filesystem.
- The full test suite was not run (lane rule); other lanes' `Path.resolve(strict=True)` sites that the repair
  lists as still loop-sensitive (`capabilities.py`, `interop.py`, `providers.py`, `contracts.py`, `lsp.py`)
  were not probed here (out of these four targets).
- Other lanes edited the checkout while I worked; my roots are a snapshot taken at 04:23 local and their
  hashes describe that snapshot, not HEAD `d5a657e` and not the final working tree.

## Shared record snippets

For `language/VALIDATION.md` (dated section, by the integrator):

> **2026-10-27 — Revalidation of VAL-F-PACKAGE, VAL-F-REPRO, VAL-F-LOCK, VAL-F-MIGRATION after
> `reports/fgates_repair_1.md` (lane `fgates_revalidation_r1`).** D1–D4 are closed: each refusal reproduced
> with the validator's own inputs (nine spellings and two hard-link arrangements for D1; six link placements
> plus six ignored-name placements for D2; twenty-two loop placements on Python 3.11 and 3.15 for D3; an
> independent registry scan for D4), and each new test fails on `HEAD`'s code and passes on the working tree.
> PACKAGE, LOCK and MIGRATION PASS on fresh evidence (own wheel and venv, own four-module package, own
> seed-built store byte-identical to the fixture). REPRO FAILS on one new finding: `RUSTFLAGS` in the operator's
> environment (even empty) makes Cargo drop the `--config build.rustflags` remap, the binary differs and
> embeds the registry path, and `compile --json` still reports the full `path_remap`; the assumption is
> undocumented. Also new, low severity: `migrate --backup <store>-journal` is accepted and the backup is
> deleted by the migration's own commit while the receipt records it. Details and fixes in
> `validation/fgates_revalidation_r1/report.md`.

For `language/REMEMBRANCE.md`:

> The repair held everywhere the first report pointed, including the corners it did not list. What the second
> pass found was the environment itself: a `RUSTFLAGS` variable that Cargo honours over the remap we hand it,
> so the receipt says "remapped" about a binary that is not, and a backup name that SQLite treats as its own
> journal and deletes on commit. Both are the same lesson as before — a check is only as good as the place it
> runs — now applied to the process environment and to the filesystem conventions of the database engine.

For root `BUGS_AND_ITERATIONS.md`: D1–D4 marked verified closed 2026-10-27 by independent revalidation; two new
entries D5 (`-journal` backup) and D6 (`RUSTFLAGS` defeats remap, receipt misreports) with the repro commands
from `migration-extra.log` §G and `rustflags.log`.
