# Receipt — lane `compile_hardening_r1`, repair round 1 (Claude, 2026-10-27, second machine)

Repairs the product defects of `validation/compile_hardening_scrutiny_r1/report.md` (D7, D8, D9).
Branch `claude/primordial-language-continue`, working tree only; nothing committed, added,
stashed or pushed by this lane. Design recorded first in `design/compile-hardening.md` §5 and a
dated section of `design/reproducibility.md`. Evidence under `reports/compile_hardening_r1_repair_1/`
(logs and JSON produced in this session; the home directory is written as `~`). No earlier
receipt of this repair existed when the lane started. Toolchain: `~/.local/bin/python3.11`
(3.11.17), `.venv/bin/python` (3.15.1), `cargo 1.99.1 (Homebrew)`, `rustc 1.99.1 (58cf8f9c3)`,
shared cache `/private/tmp/primordial-native-readiness/target`, scratch
`/private/tmp/compile_hardening_r1_repair_1/` (left in place,  94M). No network, no paid
API, no live trial, no full-suite run. No new diagnostic code (nothing to register; the registry
was re-read and is valid, 154 codes).

## Summary

- **D7 fixed (medium-low).** `CARGO_PROFILE_*` variables are cleared from every Cargo child
  environment and named under `cleared_environment`; Cargo runs from the staged manifest's
  directory, not the operator's cwd; the release profile is one explicit table
  (`native_backend.RELEASE_PROFILE`) written into the manifest and pinned again through
  `--config profile.release.<key>=<value>`, the source that outranks variables and config
  files; the compile result records it as `release_profile`. The validator's three channels
  (variable, cwd config file) plus a config file above the target root all give the clean
  binary now. Pinning `codegen-units` and `split-debuginfo` explicitly moves the baseline hash
  once (Cargo hashes explicit profile values into `-C metadata`); identity across roots is
  unchanged and `test_reproducibility` passes on both interpreters.
- **D8 fixed (low).** `write_notices` claims the bundle directory with an exclusive `mkdir`,
  builds the bundle in a `.staging` child of the directory it created and moves the contents
  up; only a directory that call created is ever removed. The validator's deterministic probe
  now leaves `keep.txt` and `sub/more.txt` intact, with the correct refusal and no binary.
  `notices.build_bundle` is unchanged; the bundle's content hash is unchanged (`52f19d9e…`).
- **D9 not reproducible in the working tree; no product change.** `--no-notices` is accepted on
  3.11 and 3.15 (`"notices": null`, no directory, `--help` lists it). The wiring in `__main__.py`
  was done by lane `licensing_closeout_r1_repair_1` after the validator's snapshot (recorded in
  `design/distribution.md` and `design/compile-hardening.md` §2). The existing CLI test covers it.

## Reproduced (before any change; shared cache; `PYTHONPATH=~/Documents/primordial/language`)

Program: `tiny.prm` = `module main; task main()->I64 effects[]{return 41+1;}`.

| Probe | Command (cwd `/private/tmp/compile_hardening_r1_repair_1`) | Observed |
|---|---|---|
| D7 baseline | `python3.11 -m primordial compile tiny.prm --output d7-base --json` | `compiled`, binary `ff927d7d19b52b0c…`, `cleared_environment []`, runtime sources `364d8495…` |
| D7 P1 | `CARGO_PROFILE_RELEASE_OPT_LEVEL=1 python3.11 -m primordial compile tiny.prm --output d7-p1 --json` | `compiled`, binary **`1a8d3404104c218a…`**, `cleared_environment []` |
| D7 P2 | `work/.cargo/config.toml` = `[profile.release] opt-level = 1`; `cd work && python3.11 -m primordial compile ../tiny.prm --output ../d7-p2 --json` | binary **`1a8d3404…`** (same as P1: the profile channel), `cleared_environment []` |
| D8 | `python3.11 toctou_repro.py t8-before` (holds the build lock, starts `compile`, creates `t8-before.notices/{keep.txt,sub/more.txt}` while it waits, releases) | `E_HOST_IO "Notice bundle output already exists"` (correct), then **`t8-before.notices`, `keep.txt`, `sub/more.txt` all gone** |
| D9 | `python3.11 -m primordial compile tiny.prm --output d9-nn --no-notices --json`; same with `.venv/bin/python` | exit 0, `"notices": null`, no `d9-nn.notices`; `compile --help` lists `--no-notices` → **not reproducible** |

Files: `d7-base.json`, `d7-p1.json`, `d7-p2.json`, `d8-before.log`, `toctou_repro.py`.

## Fixed

### D7 — `language/primordial/native_backend.py`

- `RUSTFLAGS_VARIABLES` → `CLEARED_VARIABLES`, pattern extended with `CARGO_PROFILE_[A-Za-z0-9_]+`.
  `cargo_environment` is otherwise unchanged (names sorted, values never recorded).
- `RELEASE_PROFILE = {opt-level: 3, debug: 0, split-debuginfo: "off", strip: "debuginfo",
  debug-assertions: false, overflow-checks: false, lto: false, panic: "unwind", incremental: false,
  codegen-units: 16, rpath: false}` with `toml_value`, `release_manifest_profile()` (the staged
  manifest's `[profile.release]`) and `release_profile_config()` (`--config` arguments). One table,
  two consumers.
- `cargo(args, cwd, rustflags=None)`: `cwd` is now required and every call passes the directory of
  the manifest it builds (`root` for the checker, `stage` for `generate-lockfile` and the release
  build). The release build adds `*release_profile_config()`.
- Result gains `release_profile` (the table).

Measured (bisect over the shared cache, `bisect.log`, `bisect2.log`): with only the old
`debug`/`incremental` keys pinned through the new channel and cwd, the binary is byte-identical to
the pre-change baseline `ff927d7d…` — the channel and cwd changes are hash-neutral. Explicit
`opt-level`, `strip`, `debug-assertions`, `overflow-checks`, `lto`, `panic`, `rpath`: hash-neutral.
Explicit `codegen-units=16`: `92b03bae…`; plus explicit `split-debuginfo`: `cf8c5003…` (with
`"unpacked"`); the final table with `"off"`: **`e7a67edc8355b15c…`**, the new baseline for runtime
sources `364d8495…`. These are the same codegen settings; Cargo hashes an explicitly set profile
value into `-C metadata` differently from an unset one, which is exactly why a config file setting
them changed the binary before. `split-debuginfo` is pinned to `"off"` because there is no
debuginfo to split (`debug=0`) and the value is valid on every platform.

After the fix (`d7-after.log`, `fix-*.json`): baseline `e7a67edc…`, `cleared []`; P1 with
`CARGO_PROFILE_RELEASE_OPT_LEVEL=1 CARGO_PROFILE_RELEASE_DEBUG=2` → `e7a67edc…`, `cleared
['CARGO_PROFILE_RELEASE_DEBUG', 'CARGO_PROFILE_RELEASE_OPT_LEVEL']`; P2 with a cwd config file
setting `opt-level=1`, `debug=2`, `codegen-units=1` and `[build] rustflags` → `e7a67edc…`; notices
hash `52f19d9e…` in all three; `strings`: 0 registry, 0 home, 0 `/private/tmp`; the binary runs
(`42`). The channel only the pins can hold, a `.cargo/config.toml` above a fresh target root
(`opt-level=1`, `debug=2`, `lto=true`, `codegen-units=1`, `panic="abort"`, `strip="none"`,
`split-debuginfo="packed"`, rustflags), is exercised by the new test as a cold build and gives the
clean hash on 3.11 and 3.15.

Stated limits (design §5): `[profile.release.package.<crate>]` and `build-override` tables in a
config file Cargo still reads (`$CARGO_HOME/config.toml`, ancestors of the target root) are not
pinned; other config keys there are read as before; `RUSTC*` as before.

### D8 — `language/primordial/native_backend.py`

- `write_notices(bundle)`: `bundle.mkdir()` (exclusive; `FileExistsError` → `E_HOST_IO "Notice
  bundle output already exists"`), then `build_bundle(bundle/'.staging')`, children renamed up,
  `.staging` removed, `output` rewritten to `.`; any failure after the `mkdir` removes the directory
  this call created and re-raises. The bundle layout and `tree_hash` are unchanged.
- `compile_program`: the `except BaseException` cleanup after `write_notices` no longer calls
  `shutil.rmtree(bundle)`; it unlinks the binary and `--emit-*` files only.

After the fix (`d8-after.log`): same probe → `E_HOST_IO "Notice bundle output already exists"`,
`t8-after` absent, `t8-after.notices/keep.txt` and `sub/more.txt` present with their content.

### Tests — `language/tests/test_compile_hardening.py` (lane file; 13 → 17 tests)

- `test_cargo_environment_clears_profile_overrides_and_records_names_only`: three `CARGO_PROFILE_*`
  spellings cleared, `CARGO_PROFILES`/`CARGO_HOME` kept; every pinned key reaches the command line;
  manifest profile and `--config` pins come from the one table.
- `test_operator_profile_overrides_do_not_change_the_binary_and_are_recorded`: in-process clean
  compile, then CLI compile under `CARGO_PROFILE_RELEASE_{OPT_LEVEL,DEBUG,LTO}` with a cwd
  `.cargo/config.toml`, then a cold-build CLI compile with the config file above a fresh target
  root; all three hashes equal, names recorded (not values), `release_profile` recorded, remap intact.
- `test_bundle_directory_appearing_during_the_build_is_refused_and_left_intact`: the rival directory
  is created inside a patched `build_lock` (deterministic, no sleeps); refusal, binary and emitted IR
  removed, the directory's two files intact and nothing added; `write_notices` alone on a foreign
  directory refuses and leaves it.
- `test_failed_bundle_write_removes_only_what_this_compile_created`: a patched `build_bundle` that
  writes a file then raises; the claimed directory, binary and emitted source are gone.
- `test_default_notice_bundle…` additionally asserts no `.staging` child remains. The import of the
  renamed constant was updated. No assertion was weakened.

## Not fixed and why

- **D9**: not a defect of the current working tree (see Reproduced); the fix came from lane
  `licensing_closeout_r1_repair_1`. Verified here through the CLI on both interpreters; nothing changed.
- **D7 residue** (recorded, not closed): per-package and build-override profile tables, and the rest
  of `$CARGO_HOME/config.toml`, remain inputs Cargo reads; closing them would mean enumerating the
  dependency graph into `--config` or refusing to build when such a table exists, both larger than a
  repair round. The design note and README state them beside `RUSTC*`.
- The validator's observations that are not defects (SIGKILL leftovers, the raw `[Errno 17]` text on
  a concurrent binary collision) were not touched.

## Files Changed

- `language/primordial/native_backend.py` — D7 (cleared pattern, `RELEASE_PROFILE`, `--config`
  pins, Cargo cwd, `release_profile` result field) and D8 (`write_notices` ownership, cleanup).
- `language/tests/test_compile_hardening.py` — four new tests, one extended, import rename (lane file).
- `language/design/compile-hardening.md` — §5 (repair round 1: research, decisions, measurements, limits).
- `language/design/reproducibility.md` — dated section 2026-10-27 (D7/D8, explicit assumptions).
- `language/design/distribution.md` — one bullet extended (bundle claim and ownership).
- `language/README.md` — the `compile` paragraph: `CARGO_PROFILE_*`, `release_profile`, Cargo cwd, limits.
- `language/reports/compile_hardening_r1_repair_1.md` (this receipt) and
  `language/reports/compile_hardening_r1_repair_1/` (evidence: `toctou_repro.py`, `d8-before.log`,
  `d8-after.log`, `d7-base.json`, `d7-p1.json`, `d7-p2.json`, `d7-after.log`, `fix-base.json`,
  `fix-p1.json`, `fix-p2.json`, `bisect.log`, `bisect2.log`, five test logs).

Not touched: `notices.py`, `distribution_cli.py`, `__main__.py`, `diagnostic-codes.json`, the shared
record files, any other lane's files.

## Verification (exact commands, all run in this session from `~/Documents/primordial`)

Environment for every command: `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target PYTHONPATH=language`.

| Command | Result | Log |
|---|---|---|
| `~/.local/bin/python3.11 -m unittest language/tests/test_compile_hardening.py -v` | 17 tests OK, 43.8 s | `test_compile_hardening-py311-run1.log` |
| `.venv/bin/python -m unittest language/tests/test_compile_hardening.py -v` | 17 tests OK, 44.4 s | `test_compile_hardening-py315-run1.log` |
| `~/.local/bin/python3.11 -m unittest language/tests/test_reproducibility.py -v` | 6 tests OK, 52.7 s | `test_reproducibility-py311-run1.log` |
| `~/.local/bin/python3.11 -m unittest language/tests/test_native_build.py -v` | 4 tests OK, 1.9 s | `test_native_build-py311-run1.log` |
| `.venv/bin/python -m unittest language/tests/test_reproducibility.py language/tests/test_native_build.py -v` | 10 tests OK, 55.8 s | `test_reproducibility_native_build-py315-run1.log` |
| D7 CLI probes after the fix (baseline, P1 variables, P2 cwd config; `strings` census; run) | one hash `e7a67edc…`, names recorded, 0 path strings, value 42 | `d7-after.log`, `fix-*.json` |
| D8 probe after the fix: `python3.11 toctou_repro.py t8-after` | refusal, binary absent, operator files intact | `d8-after.log` |
| `python3.11 -c "import json; json.load(open('language/design/editor/diagnostic-codes.json'))"` | valid, 154 codes (unchanged by this lane) | — |

Not run: the full suite (integrator), `test_distribution.py` (its installed-CLI compile writes a
bundle it does not inspect; the `--config` pins and cwd change are exercised through the same
`compile_program` by the files above), `test_editor.py` (no code added). Disk never fell below
18 GiB free.

## Shared record snippets

For `language/VALIDATION.md` (dated section, by the integrator):

> **2026-10-27 — Repair of `compile_hardening_scrutiny_r1` D7/D8/D9 (lane `compile_hardening_r1_repair_1`).**
> D7 reproduced (`CARGO_PROFILE_RELEASE_OPT_LEVEL=1` and a cwd `.cargo/config.toml` `[profile.release]`
> both turned `ff927d7d…` into `1a8d3404…` with `cleared_environment []`), then closed: `CARGO_PROFILE_*`
> cleared and named; Cargo run from the staged manifest's directory; one explicit release profile
> (`RELEASE_PROFILE`) in the manifest and as `--config` pins, recorded as `release_profile`. Variables,
> cwd config and a config file above a fresh target root now give one hash; pinning `codegen-units` and
> `split-debuginfo` moves the baseline once (`e7a67edc…` for runtime `364d8495…`; Cargo hashes explicit
> profile values). D8 reproduced with the validator's lock-held probe (operator files deleted), closed:
> `write_notices` claims with an exclusive `mkdir`, builds in a staging child, removes only what it
> created; bundle hash unchanged `52f19d9e…`. D9 not reproducible in the working tree (wired by
> `licensing_closeout_r1_repair_1`; verified on 3.11 and 3.15). Tests: `test_compile_hardening` 17/17 on
> 3.11 and 3.15, `test_reproducibility` 6/6 and `test_native_build` 4/4 on both. Stated limits: per-package
> and build-override profile tables in `$CARGO_HOME/config.toml` or above the target root. Receipt
> `reports/compile_hardening_r1_repair_1.md`.

For `language/REMEMBRANCE.md`:

> The profile lesson was the D6 lesson one layer out: Cargo reads its config from wherever it is
> started and from the home directory, and the manifest we wrote was the lowest voice in the room.
> The fix gave the build one explicit profile and said it through the channel nothing outranks; the
> surprise was that saying a default out loud changes the binary's hash, because Cargo hashes "set"
> differently from "unset". A reproducibility baseline is allowed to move once for a reason that is
> written down. And a cleanup that deletes "the bundle" now first knows that it made it: the claim is
> the `mkdir`, and the function that claims is the function that cleans.

For root `BUGS_AND_ITERATIONS.md`:

> - 2026-10-27 D7 (`compile_hardening_scrutiny_r1`): `CARGO_PROFILE_*` and config-file `[profile.release]`
>   tables changed compiled binaries with nothing recorded. Fixed in `native_backend` (cleared + recorded,
>   Cargo cwd = staged manifest, `RELEASE_PROFILE` pinned via `--config`, `release_profile` in the result);
>   baseline hash moved once. Open: per-package/build-override tables in config files Cargo still reads.
> - 2026-10-27 D8 (`compile_hardening_scrutiny_r1`): `compile` deleted a `<output>.notices/` directory it
>   had not created when it appeared during the build. Fixed: `write_notices` owns the directory it `mkdir`s.
> - 2026-10-27 D9 (`compile_hardening_scrutiny_r1`): `--no-notices` unrecognized. Already fixed in the
>   working tree by `licensing_closeout_r1_repair_1`; verified.

For `ops/STATUS.md` / `ops/RESUME.md` (one line):

> compile_hardening_r1_repair_1: D7 and D8 closed with tests (17/17 both interpreters; repro 6/6), D9 verified
> already closed; binary baseline moved once by the explicit profile; receipt `language/reports/compile_hardening_r1_repair_1.md`.
