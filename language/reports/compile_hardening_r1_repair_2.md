# Receipt — lane `compile_hardening_r1`, repair round 2 (Claude, 2026-10-27, second machine)

Repairs D10 of `validation/compile_hardening_revalidation_r1/report.md` (`CARGO_BUILD_TARGET` /
`[build] target` made `compile` copy a stale `target/release/primordial-program` and certify it as the
new program's; an empty cache gave a raw `[Errno 2]`). Branch `claude/primordial-language-continue`,
working tree only; nothing committed, added, stashed or pushed. No earlier receipt of this round
existed when the lane started. Design recorded in `design/compile-hardening.md` §6 and a dated section
of `design/reproducibility.md`. Evidence under `reports/compile_hardening_r1_repair_2/` (home written as
`~`). Toolchain: `~/.local/bin/python3.11` (3.11.17), `cargo 1.99.1 (Homebrew)`, `rustc 1.99.1
(58cf8f9c3)`, host `aarch64-apple-darwin`; scratch `/private/tmp/compile_hardening_r1_repair_2/` (left
in place, two fresh targets, about 1.8 GiB; disk ended at 9.8 GiB free). No network, no paid API, no
live trial, no full-suite run. No new diagnostic code (registry re-read: valid, 154 entries, untouched
by this lane).

## Summary

- **D10 reproduced and fixed at root cause (medium).** The backend assumed the artifact path
  (`<target>/release/primordial-program`, `<target>/debug/primordial-native-checker`). Now every Cargo
  build runs with `--message-format=json-render-diagnostics` and the backend copies the executable
  Cargo reports for the binary it built (`built_executable`), checked to lie under this build's
  `--target-dir`; zero/several/absent/outside/non-JSON reports are `E_NATIVE_BUILD` with a named cause.
  `CARGO_BUILD_TARGET` joins `CLEARED_VARIABLES` (cleared, name recorded, value never). The change is
  hash-neutral: the normal compile is byte-identical before and after, so no baseline move and warm
  caches stay warm.
- Pinning `--target <host>` (the other option the validator named) was measured and **not taken**: a
  build through the triple hashes differently (`355d4aec…` vs `792861da…` for the same program), so it
  would move the baseline and force a cold rebuild of the release graph in every cache. Recorded as the
  owner's option in §6.
- **Verification in this session:** `test_compile_hardening.py` 20/20 OK on Python 3.11 (78.8 s, log
  beside this receipt). The 3.15 run and the other backend-touching test files were not run before the
  session had to end; they are listed under Not fixed for the next hand and the integrator.

## Reproduced (before any change; fresh target; `repro_d10.sh`, `repro_d10.log`, `x1_and_neutrality.log`)

| Probe | Observed |
|---|---|
| C1 fresh target, `CARGO_BUILD_TARGET=aarch64-apple-darwin`, compile `x.prm` (42) | exit 1, `E_HOST_IO "[Errno 2] No such file or directory: …/target/debug/primordial-native-checker"`; Cargo had built into `target/aarch64-apple-darwin/debug/` |
| C2 normal compile of `x.prm` | `compiled`, binary `1013ea38…`, runtime sources `5f04b06c…`, runs → 42 |
| C3 compile `y.prm` (7) with the variable | **`compiled`, binary `1013ea38…` (x's), closure `fb8daaab…` (y's), `cleared []`; `./c3y` prints 42; `cmp c3y c2x` identical**; y's real binary in `target/aarch64-apple-darwin/release/` |
| X1-style: `.cargo/config.toml` above the target root with `[build] target = "aarch64-apple-darwin"`, compile `y.prm` | same stale result (`1013ea38…`, prints 42, identical to `c2x`) |
| hash neutrality of the triple | y via the triple `355d4aec…`; y via the default target `792861da…` (`c5y`) → `--target <host>` is **not** hash-neutral |

## Fixed — `language/primordial/native_backend.py`

- `CLEARED_VARIABLES` gains `CARGO_BUILD_TARGET`; `cargo_environment` docstring extended.
- `ARTIFACT_REPORT = '--message-format=json-render-diagnostics'`; `built_executable(report, name, target)`
  parses Cargo's `compiler-artifact` lines, picks the one `bin` unit named `name`, requires exactly one,
  requires the path under `target` and existing; `E_NATIVE_BUILD` otherwise (existing code).
- `checker_binary()` and the release build in `compile_program` pass `ARTIFACT_REPORT` and copy
  `built_executable(...)`; `cargo()` and its `E_NATIVE_BUILD` stderr text are unchanged.

After the fix (`after_d10.sh`, `after_d10.log`, `a*.json`): A1 normal compile byte-identical to C2
(`1013ea38…`, hash-neutral); A3 `y.prm` with the variable → `792861da…` = clean y, `cleared
['CARGO_BUILD_TARGET']`, prints 7; AX1 config spelling → `355d4aec…`, prints 7, not x's binary; A-C1
fresh target with the variable from the start → compiles, 42 (no errno); A-DECOY fresh target with the
config file and x's real binary planted at the assumed path → y's binary, prints 7, decoy untouched.

### Tests — `language/tests/test_compile_hardening.py` (17 → 20 tests; none weakened)

- `test_cargo_environment_clears_the_build_target_variable_and_records_its_name_only` (unit).
- `test_built_executable_is_the_one_cargo_reports_and_nothing_else` (synthetic reports; five refusals).
- `test_build_target_settings_never_yield_a_stale_binary` (variable on the shared cache; config spelling
  in a fresh target root with a planted decoy; cold build).
- Header docstring extended; imports `ARTIFACT_REPORT`, `built_executable`; `host_triple()` helper.

## Not fixed and why

- **Verification not completed on every interpreter and file** (not a product gap): the lane file
  passed on 3.11 (20/20). Not run in this session: the same file under `.venv/bin/python` (3.15),
  `test_native_build.py`, `test_reproducibility.py`, `test_native_general_ir.py`,
  `test_native_execution.py`, `test_native_applications.py`, `test_input_boundary.py` (all call the
  backend's `compile_program` or `checker_binary`). The integrator's full-suite run covers them; no
  claim is made for them here.
- New stated limit (disclosed in §6, README, reproducibility note): `[build] target` in a config file
  Cargo reads still selects the triple; the binary is then this program's, but a host triple spelled
  that way hashes differently from the default build, and a foreign triple would yield a foreign
  binary reported as compiled. Closing it = pin `--target <host>` at the measured cost; owner decision.

## Files Changed

- `language/primordial/native_backend.py` — D10 (cleared variable, `ARTIFACT_REPORT`, `built_executable`, both builds).
- `language/tests/test_compile_hardening.py` — three new tests, helper, imports, header.
- `language/design/compile-hardening.md` — §6. `language/design/reproducibility.md` — dated section.
- `language/README.md` — `compile` paragraph (cleared variable, artifact from Cargo's report, new limit).
- `language/reports/compile_hardening_r1_repair_2.md` (this) and `language/reports/compile_hardening_r1_repair_2/`
  (`repro_d10.sh/.log`, `x1_and_neutrality.log`, `after_d10.sh/.log`, `c2x/c3y/x1y/c5y/a1x/a3y/ax1y/ac1x/adecoy.json`,
  `test_compile_hardening-py311-run1.log`).

Not touched: `diagnostic-codes.json`, shared record files, any other lane's files.

## Verification (exact commands, from `~/Documents/primordial`)

Environment: `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target PYTHONPATH=language`.

| Command | Result |
|---|---|
| `/private/tmp/compile_hardening_r1_repair_2/repro_d10.sh` (fresh target) | D10 reproduced: C1 errno, C3 stale binary (above) |
| `/private/tmp/compile_hardening_r1_repair_2/after_d10.sh` (warm + fresh target) | all five probes as described under Fixed |
| `~/.local/bin/python3.11 -m unittest language/tests/test_compile_hardening.py -v` | **20 tests OK, 78.8 s** (`test_compile_hardening-py311-run1.log`) |
| `python3.11 -c "import json; json.load(open('language/design/editor/diagnostic-codes.json'))"` | valid, 154 entries (unchanged by this lane) |
| `python3.11 -c "import ast; ast.parse(...)"` on both edited `.py` files | syntax ok |

Not run: the 3.15 interpreter and the other backend-touching files listed under Not fixed. Nothing here
claims a test passed that was not seen passing.

## Shared record snippets

For `language/VALIDATION.md`:

> **2026-10-27 — Repair of `compile_hardening_revalidation_r1` D10 (lane `compile_hardening_r1_repair_2`).**
> Reproduced in a fresh target (variable and config spellings: y's compile returned x's bytes with y's
> closure hash, `cleared []`; empty cache → raw `[Errno 2]`). Fixed: every Cargo build runs with
> `--message-format=json-render-diagnostics` and the backend copies the executable Cargo reports for this
> build (under its own target dir; `E_NATIVE_BUILD` otherwise), for the checker and the program; `CARGO_BUILD_TARGET`
> cleared and named. Hash-neutral (normal compile byte-identical before/after). `--target <host>` pinning
> measured not hash-neutral (`355d4aec…` vs `792861da…`) and not taken. New stated limit: config-file
> `[build] target`. Tests: `test_compile_hardening` 20/20 on 3.11 (17 → 20); 3.15 and `test_native_build`,
> `test_reproducibility`, `test_native_general_ir` not run by the lane — integrator's full suite covers them.

For `language/REMEMBRANCE.md`:

> The third layer of the same lesson: the backend knew where Cargo "always" puts a binary, and a triple
> from the shell or the home config moved it one directory over, so the copy certified last night's
> program with today's hash. The fix asks Cargo which file it just made and copies that one; nothing is
> assumed, nothing is pinned, and the bytes did not change. The pin was measured and declined because it
> would have moved the baseline for a problem the report already solves.

For root `BUGS_AND_ITERATIONS.md`:

> - 2026-10-27 D10 (`compile_hardening_revalidation_r1`): `CARGO_BUILD_TARGET` / `[build] target` → stale
>   `target/release/primordial-program` copied and reported as the new program's binary; fresh cache → raw
>   `[Errno 2]`. Fixed in `native_backend` (artifact path from Cargo's JSON report, `CARGO_BUILD_TARGET`
>   cleared and recorded). Open: config-file `[build] target` changes the hash silently (stated limit).
