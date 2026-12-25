# Independent validation — lane `fgates_scrutiny_r1`

Targets: VAL-F-PACKAGE, VAL-F-REPRO, VAL-F-LOCK, VAL-F-MIGRATION.
Validator: Claude (Fable 5.1), 2026-10-27, on the second machine (macOS arm64, Darwin 27.0.0).
Checkout: `~/Documents/primordial`, branch `claude/primordial-language-continue`, HEAD `d5a657e`, with
uncommitted edits from other lanes present in the working tree (MANIFEST.in, pyproject.toml, `__main__.py`,
distribution_cli.py, notices.py, notice_resources/, trace*.py). The product was read-only for me; the only
paths I created are this directory and `/private/tmp/fgates_scrutiny_r1/` (left in place, ~1.6 GiB).
An earlier attempt of this lane had died; its directory was empty, so nothing from it is reused or cited.

Toolchain observed: `~/.local/bin/python3.11` = Python 3.11.17 with setuptools 84.0.0; project `.venv` =
Python 3.15.1 with setuptools 84.2.1 (used once, below); `cargo 1.99.1 (5f94df478 2026-08-27) (Homebrew)`,
`rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)`, host `aarch64-apple-darwin`; system `/usr/bin/python3`
= 3.9.6. Lean was not needed by these targets and was not run. No network calls, no paid API, no live
trial, no git commit/push, no full-suite run; no product tests were run by me (my probes drive the real
CLI with my own inputs).

The receipts `reports/{distribution,reproducibility,lockfile,migration}_r1.md` and their evidence
directories were read as claims. Every observation below comes from commands I ran in this session; the
probe scripts, their logs and JSON results sit next to this file.

## Verdicts

| Target | Verdict | Basis |
|---|---|---|
| VAL-F-PACKAGE | **PASS** | Wheel I built installed into a fresh 3.11 venv; from an unrelated cwd with `PYTHONPATH` unset: `--version`, `check`, `run` (output byte-identical to the checkout's reference evaluator), typed error diagnostic, durable `run` x3 (paused, stock 12, identical replay), `runtime-inspect`, legacy `inspect` refusing the general store with `E_STORE_SCHEMA`, `compile` through the installed CLI and the binary running with `PATH=/nonexistent` and matching the reference. Prerequisites are stated in README and enforced (`Requires-Python >=3.11` refuses the 3.9 interpreter; no Cargo → `E_NATIVE_TOOLCHAIN`). `native_src` and `proof_resources` in the wheel are identical to the checkout. `installed-cli.log`. |
| VAL-F-REPRO | **PASS** (two product defects recorded, D2 and D4) | Two clean roots, different cwd, different `TMPDIR`, different `CARGO_HOME` (a 367 MB copy of the registry), separate fresh target dirs: wheel, normalized sdist and native indexer binary byte-identical (`9af67cdc…`, `5eaeaf06…`, `7ff1c3fb…`, Mach-O UUID `85FD4159-…`); a third build from the installed wheel into the shared target dir gives the same binary. Neither root path appears in the binaries. Tampered `Cargo.lock` checksum (with a stale `release/primordial-program` present), empty `CARGO_HOME`, a registry missing one pinned crate, existing output: all `E_NATIVE_BUILD`/`E_HOST_IO` with no output written. Edited `NOTICE` → different hashes, `package-compare` names `NOTICE`. `package-build.log`, `native-two-roots.log`, `repro-tamper.log`, `two-root-evidence.json`. |
| VAL-F-LOCK | **PASS** (one pre-existing CLI defect recorded, D3) | Own four-module package (`main` → `util` → `data`, `main` → `lib.math`); lock entries recomputed independently (paths, SHA-256, byte counts, `lock_hash`, `closure_hash`); 72 probes: edited/missing/directory/symlink/hard-link/dangling/loop cases, 27 lock-document tamperings (BOM, CRLF, empty, array, >4 MiB, stale and refreshed hashes, bad `bytes`, seven unsafe paths, redirected and case-changed paths, schema/semantics, extra/missing fields, removed and added modules, wrong entry, wrong `--root`), unicode names, legacy sources, creation hazards, 12 concurrent creators and 10 racing `--update` writers. Every rejection left every file's bytes unchanged, created no store and no binary, and left no temp file. `lock-probe.log`, `lock-results.json`. |
| VAL-F-MIGRATION | **PASS** (one product defect recorded, D1) | Own prechange store built by running the seed commit's own code from `git archive 5e709ec` — byte-identical (`bffc5f60…`) to the committed fixture and to its receipt's claim. Today's `inspect` equals the seed's own. `store-info` read-only (bytes unchanged, works on a read-only file in a read-only directory). `migrate` → backup equal to the pre-store under my own digest, `user_version` unchanged, original tables untouched, resume paused 7 → complete 8 → identical replay, second migrate `unchanged` with one receipt. Both fault points, a real lock held by another process (10 s timeout → rolled back), eight concurrent migrates (one receipt), tampered backup, WAL mode, Codex's SQL dump. Nine rejection cases (`user_version` 7/2/9, extra table, missing table, zero bytes, garbage, truncated, unknown migration, edited semantics/format, missing semantics row, differing backup): file bytes identical and no backup created in every one. A general inventory store migrated, then replayed by the reference runtime and by a freshly compiled Rust binary with `PATH=/nonexistent`, identical results; a new run started by the native binary and continued by the reference agrees. `migration-probe.log`, `migration-results.json`, `migration-extra.log`. |

No target is INCOMPLETE. The four defects below are real product defects found while trying to break
the claims; none of them negates the contract behaviour that the receipts claim and that I reproduced,
but D1 and D2 contradict statements in the design notes/receipts and should be fixed before any release.

## Defects (all reproduced; commands in the named logs)

**D1 — `migrate --backup` aimed at the store itself is accepted and produces a migration with no backup.**
`migration.py::make_backup` treats an existing backup path whose logical hash equals the store's as
`reused`. When `--backup` is the store's own path, or a hard link to it, that test is trivially true: the
migration proceeds, `store_migrations.backup` records the store itself and `backup_sha256` records the
pre-migration file hash of a file that no longer has those bytes. The design's "backup first, then one
transaction" and "the backup is the way back" do not hold for this input. A symlink to the store is
refused (`is_symlink` check), so only the same-path and hard-link spellings get through.
Repro (`migration-extra.log` A and B): `migrate --store self.sqlite --to meta-1 --backup self.sqlite` →
`status: migrated`, `ls self.sqlite*` shows only the store; `ln hl2.sqlite hl2-backup.bak; migrate … --backup
hl2-backup.bak` → `migrated`, both names share one inode and both now contain `store_meta`.
Severity: medium (explicit operator misuse; default path is unaffected). Fix: refuse when the backup resolves
to the store's `(st_dev, st_ino)` or when `backup.resolve() == store.resolve()`; add a test.

**D2 — `primordial package` dereferences symlinks in the source tree instead of rejecting them.**
`packaging.stage_sources` copies with `shutil.copytree(..., symlinks=False)` and `shutil.copyfile`, which
follow links; the later `path.is_symlink()` check runs over the staged copy, where nothing is a symlink any
more, so it can never fire. The receipt and `design/reproducibility.md` claim "symlink rejection" for
staging, and `MANIFEST.in` says "Nothing outside language/ is reachable from here". Repro
(`repro-tamper.log` §9): `ln -s /etc/hosts linksrc/primordial/evil.py; ln -s <dir outside> linksrc/apps/vendored;
package --source linksrc` → `built`; the wheel contains `primordial/evil.py` holding `/etc/hosts` content
and the sdist contains `apps/vendored/…` from outside the tree; the receipt lists `primordial/evil.py` as an
input with a hash. Identity across roots is not affected (both roots would dereference alike), but the
input boundary and the stated rejection are not what the code does. Severity: medium-low. Fix: walk the
source tree before copying and raise `E_PACKAGE_INPUT` on any symlink, or copy with `symlinks=True` and
reject; add a test with a symlinked file and a symlinked directory.

**D3 — A symlink loop at a module path produces a Python traceback instead of a diagnostic (Python 3.11/3.12).**
`pathlib.Path.resolve(strict=True)` raises `RuntimeError("Symlink loop …")` on Python < 3.13;
`general/checker.py::load` catches only `(OSError, ValueError)` and `lockfile.py::verify_lock` only
`OSError`; `__main__.py` catches `Diagnostic, OSError, sqlite3.Error`. Repro (`lock-probe.log`, probe
"self-referential symlink loop"): `ln -s data.prm data.prm` (after removing the file), then `run main.prm
--lock primordial.lock` or plain `check main.prm` → traceback, exit 1, no JSON. Nothing is mutated and no
store is created. Under the project's Python 3.15 `.venv` the same input yields `E_IMPORT` because newer
pathlib raises `OSError`. Pre-existing in the loader; the lockfile inherits it. Severity: low. Fix: catch
`RuntimeError` alongside `OSError` in both resolve sites (or use `os.path.realpath` with explicit ELOOP
handling) and map to `E_IMPORT` / `E_LOCK_MISSING`.

**D4 — `E_NATIVE_BUILD` and `E_NATIVE_RESOURCES` are emitted but not registered in
`design/editor/diagnostic-codes.json`.** `E_NATIVE_SPACE`, `E_NATIVE_TOOLCHAIN` and `E_NATIVE_UNAVAILABLE`
are registered; the two codes that the REPRO tamper rejections actually emit (`E_NATIVE_BUILD`, five
emission sites in `native_backend.py`) are not. Severity: low (registry completeness; the lockfile receipt
says the registry was audited for the `E_PACKAGE_*`/`E_NATIVE_SPACE` groups and these were missed).

## Observations that are not defects (recorded so the receipts can be read precisely)

- Lock: an entry file replaced by invalid UTF-8 rejects with `E_ENCODING`, not `E_LOCK_MISMATCH`, because
  `__main__.py` reads and decodes the entry source to decide legacy vs general before lock verification.
  Still before any effect. A module replaced by a directory at lock *creation* time rejects with `E_HOST_IO`
  ("Is a directory") from the loader, not `E_IMPORT`; no lock is written.
- Lock: when two locked modules are hard-linked to one inode, the first module in sorted order fails the
  digest check before the second is reached, so the code is `E_LOCK_MISMATCH`, not `E_LOCK_COLLISION`.
  `E_LOCK_COLLISION` is reachable only when the first-visited module's bytes still match (the receipt's
  arrangement). Both reject; neither mutates.
- Lock: hard links are accepted when the bytes match, including a hard link to an identical file outside
  the root (a hard link has no origin to check); symlinks to identical bytes inside the root are accepted;
  symlinks outside the root are `E_LOCK_ESCAPE` as claimed. A lock with CRLF after the JSON is accepted
  (hash is over canonical JSON). These match the design ("the lock is a statement about bytes").
- Lock: the grammar is ASCII-only (`[A-Za-z_][A-Za-z_0-9]*`), so unicode module names are rejected by the
  lexer (`E_SYNTAX` family) before any lock exists; a unicode *filename* for an ASCII logical name is simply
  not found (`E_IMPORT`). "Unicode module names" therefore cannot be a lock case.
- Lock: verify-then-load is two reads; a swap between them is caught by the post-load `closure_hash`
  comparison in `locked_load` (analysis of the code, not exercised dynamically).
- Lock, concurrency: 12 simultaneous `lock` creators all exit 0 (`created`), the final file is byte-identical
  to a single-process lock and no `.primordial-lock-*` temp files remain; 10 racing `--update` writers with
  two different package contents leave one intact document (last writer wins) — the atomic `os.replace`
  claim holds; there is no inter-process lock, which the design does not claim.
- Migration: a store whose `store_meta.semantics` was edited to an unknown value is refused by `migrate`
  and reported `unknown`/`semantics_conflict` by `store-info`, but `run` on it proceeds (`paused`). The
  receipt discloses this ("engines still key on `user_version` alone", Left Undone #1).
- Migration: `--fault before-commit` and the externally held lock leave the store file *bytes* identical
  (not only the logical hash) on this SQLite; the backup created before the fault is left behind and reused
  on resume, as designed. `--fault after-backup` leaves bytes identical. Rolled-back files are compared for
  information; the contract requires logical identity.
- Migration: a store whose `store_migrations` row was deleted but whose `store_meta` remains rejects with
  `E_MIGRATION_BACKUP` (the default backup exists and differs), bytes unchanged. A garbage or truncated
  file is refused as `E_HOST_IO` ("file is not a database" / "database disk image is malformed"), bytes
  unchanged, no backup. A WAL-mode legacy store migrates and inspects unchanged (leaves `-wal`/`-shm`).
- Package: the README's documented build command (`build_meta.build_wheel('dist')`) works and installs,
  but produces a wheel with a different hash from `primordial package` because it sets no
  `SOURCE_DATE_EPOCH`; README says the release-grade path is `primordial package`. Not contradictory, but a
  first-time reader may expect the two to agree.
- Repro: remaining absolute prefixes in the binary are exactly those the receipt discloses:
  `/primordial-build/registry` (231 strings), `/rustc/58cf8f9c…` (78), `/opt/homebrew/Cellar/rust/1.99.1/…`
  (39), plus `/rust/deps/…` (9, rustc's vendored deps) and `/dev/null`. Zero occurrences of either root
  path or of `fgates_scrutiny_r1`. The binary hash `7ff1c3fb…` and UUID equal the worker receipt's values
  from 2026-10-26, i.e. the native build is also stable across two days and two different checkout copies;
  the wheel/sdist hashes differ from the receipt because other lanes changed the inputs since.
- Repro: identity held with a different `CARGO_HOME` because `path_remap` reads `CARGO_HOME`; I did not
  find a way to make two roots disagree with cwd, `TMPDIR`, `CARGO_HOME` or target-dir changes. The
  `target/program-build` staging and the explicit `[workspace]` behave as described. Not tried: a rustup
  toolchain, a different machine, `RUSTFLAGS` set in the environment (Cargo would merge or override the
  `--config build.rustflags` value — the backend does not clear `RUSTFLAGS`; an operator with `RUSTFLAGS`
  set could get a different binary without any receipt field saying so. Recorded as a limit below, not
  as a defect, since the contract names environment assumptions as something to make explicit.)

## What I ran (summary; full outputs in the logs)

1. `probe_package_build.sh` → `package-build.log`: rsync of `language/` into `root-one` and `root-two`
   (excluding `__pycache__`, `out`, stores, `target`, `validation`, `reports`, `live-trials`), then
   `primordial package --source language --output dist` in each; `shasum`, `cmp`, `package-compare`.
2. Fresh venv `venv-one` from the root-one wheel (`pip install --no-index --no-deps`), exercised by
   `probe_installed_cli.sh` → `installed-cli.log` (cwd `/private/tmp/fgates_scrutiny_r1/work`, `PYTHONPATH`
   unset, binary run with `env -i PATH=/nonexistent`).
3. `probe_native_two_roots.sh` → `native-two-roots.log`: three `compile apps/indexer.prm` runs (root-one:
   cwd inside the copy, relative paths, default `CARGO_HOME`, own target dir; root-two: cwd elsewhere,
   absolute paths, `CARGO_HOME=…/cargo-home-two`, `TMPDIR=…/tmp-two`, own target dir; venv-one: installed
   package, shared target dir `/private/tmp/primordial-native-readiness/target`), hashes, `dwarfdump --uuid`,
   `strings` prefix census, outputs with `PATH=/nonexistent` compared against the reference evaluator.
4. `probe_repro_tamper.sh` → `repro-tamper.log`: nine tamper/input cases listed in the REPRO row and D2.
   Also (interactive, in this session): `normalize_sdist` API rejections for symlink, hard-link, absolute
   and `..` members (`E_PACKAGE_MEMBER`, no output written); normalized sdist metadata verified with
   `tarfile`/gzip header (GNU format, all mtimes 1792972800, uid/gid 0, empty names, modes 0644/0755, sorted,
   gzip mtime 0 and no filename); extracted normalized and raw sdists `diff -r` identical; wheel member
   timestamps all `2026-10-26 00:00:00`.
5. `probe_lock.py` → `lock-probe.log`, `lock-results.json` (72 probes, 4 marked FAIL by my own expected
   codes; on review three are expectation errors, recorded above as observations, and one is D3).
6. `probe_migration.py` → `migration-probe.log`, `migration-results.json` (48 probes; the two FAIL lines are
   D1 and an ordering error of mine — that copy had already been migrated by the D1 case — rerun cleanly
   in `probe_migration_extra.sh` → `migration-extra.log`, which also holds the hard-link/symlink variants of
   D1, the fixture/receipt/own-store hash comparison and the native-first run comparison).
7. `compile main.prm --lock primordial.lock` on my package → `compiled`, the binary returns 43 with
   `PATH=/nonexistent`; after editing `data.prm` the same command → `E_LOCK_MISMATCH`, no second binary.
8. Diagnostic registry grep for every code these targets emit (D4).

## Limits

- Identity is shown across roots, cwds, temp dirs, Cargo homes and target dirs on **one** toolchain
  installation and one machine; not across rustc builds, rustup vs Homebrew, or machines (the binary embeds
  `/rustc/<commit>` and `/opt/homebrew/Cellar/rust/1.99.1` paths from the toolchain's own std build).
  Cross-machine identity is explicitly not claimed by the receipt and not established here.
- `RUSTFLAGS` / `CARGO_BUILD_RUSTFLAGS` / `CARGO_ENCODED_RUSTFLAGS` in the operator's environment were not
  tried; the backend neither clears them nor records them in the compile result.
- The installed-sdist path (`pip install` of the normalized `.tar.gz`) was not exercised; only the wheel was
  installed. pip would need a build backend in the venv or network, which this lane may not use.
- Lean-dependent behaviour was out of scope for these targets and was not run.
- Only the additive `meta-1` migration exists; no row-rewriting migration could be exercised. `applied_at`
  is wall-clock and was not compared.
- Engines do not enforce `store_meta.semantics` (disclosed by the receipt); I confirmed it but did not
  evaluate whether that is the right policy.
- The verify-then-load race in the lockfile was analysed from code, not reproduced.
- Concurrency probes used threads launching separate CLI processes on one machine; no NFS or
  cross-host filesystem semantics were tested.
- Python 3.12 was not used; D3 is inferred for 3.12 from CPython's pathlib history and observed on 3.11
  and 3.15 only.
- The full test suite was not run (per lane rules); the integrator runs it.
- Another lane edited files in the checkout while I worked. My roots are snapshots taken at ~02:20 local;
  their hashes describe that snapshot, not HEAD `d5a657e` and not the final working tree.

## Shared record snippets

For `language/VALIDATION.md` (dated section, by the integrator):

> **2026-10-27 — Independent validation of VAL-F-PACKAGE, VAL-F-REPRO, VAL-F-LOCK, VAL-F-MIGRATION
> (lane `fgates_scrutiny_r1`).** All four targets PASS on their contract evidence, reproduced from the
> validator's own wheel, two fresh roots with different cwd/TMPDIR/CARGO_HOME/target dirs, its own
> four-module package and its own seed-built store (byte-identical to the committed fixture). Four product
> defects recorded in `validation/fgates_scrutiny_r1/report.md`: `migrate --backup` equal to (or hard-linked
> to) the store migrates with no real backup; `primordial package` dereferences symlinks in the source tree
> instead of rejecting them; a symlink loop at a module path raises a traceback on Python 3.11; `E_NATIVE_BUILD`
> and `E_NATIVE_RESOURCES` are unregistered. Limits: one toolchain/machine; `RUSTFLAGS` not tried; sdist
> install not exercised.

For `language/REMEMBRANCE.md`:

> The validator could not make two roots disagree, and the seed-built store came out byte for byte the
> committed fixture, which is the kind of agreement that earns trust. What it did find were the edges the
> receipts had not walked: a backup path that names the store itself, a symlink that staging follows
> instead of refusing, and a Python-version-dependent traceback. Fix those before anyone calls these gates
> closed.

For root `BUGS_AND_ITERATIONS.md`: entries for D1–D4 above, each with the repro command from the named log.
