# Native lane repair 1 — reference recursion depth is host-stack bound (validator F1)

Repair agent for lane `native`, 2026-10-27, second machine (macOS arm64, Python 3.11.17 at
`~/.local/bin/python3.11`, Python 3.15.1 in `.venv`, rustc 1.99.1 Homebrew). Input: the
independent report `validation/native_continuation_r1/report.md`, finding F1. Evidence for
this repair is under `reports/native_repair_1/` (logs, probe scripts, the validator's depth
checks re-run after the fix). Nothing was committed; no other lane's file was edited.

## Summary

F1 was a real product defect of the reference evaluator, not a validator fixture error. The
reference evaluated each language frame with 8 + 2·D CPython frames (D = expression nesting
above the call), so under CPython's default recursion limit of 1000 it ran out of host stack at
language depth 123 for a plain self-recursive function, 133 frames short of the SPEC bound 256
that native honours; it then reported the honest but non-parity message `Host stack bound
reached before language recursion limit` at the entry's token, while native reported
`Function recursion limit exceeded` at the callee's declaration. The repair makes the
reference reach the language bound first for every program the frontend accepts: `evaluate`
raises the interpreter recursion limit for its own duration by a bound derived from the
program (`host_recursion_frames`) and restores it afterwards. The reference CLI gained
`--depth-limit` on both the pure and the durable path, matching the native binary, and
`SPEC-v1.md` now states the bound, its counting, the host-adjustable range and the guarantee.
Tests were strengthened, not weakened: the native parity test no longer accepts the host-stack
message, and new tests pin the exact boundary on both engines and on a program nested far
deeper than any shipped one.

## Reproduced

Validator program: `/private/tmp/native_continuation_r1/pure/pure.prm` (source in
`validation/native_continuation_r1/pure_probe.py`), entry `recurse(n) → count(n)`, native
binary `/private/tmp/native_continuation_r1/pure-bin` (built by the validator; I did not rebuild).

Before any change (transcribed from the terminal; the validator's `depth-checks.json` preserves
the same numbers):

| Engine | n=122 | n=123 | n=255 | n=256 |
|---|---|---|---|---|
| native (`PATH=/nonexistent`) | – | – | `255` | `E_RECURSION` "Function recursion limit exceeded", pure.prm 20:1 |
| reference, Python 3.11.17 | `122` | `E_RECURSION` "Host stack bound reached before language recursion limit", 21:1 | same | same |
| reference, Python 3.15.1 | – | `123` | `E_RECURSION` host-stack message, 21:1 | same |

Independent calibration (`probes/calibrate.py`, `logs/calibrate_py3.11.log`, `…py3.15.log`):
the minimal CPython recursion limit for `count(n)` to complete grows by exactly 8 host frames
per language frame when the recursive call is directly in the body, and by 2 more per nesting
level of `1+(…)` around the call, identically on 3.11 and 3.15 (D=0: 8/frame; D=1: 10; D=10:
28; D=100: 208; D=400: 808). The frontend accepts about 490 nesting levels in this body shape
before `E_LIMIT "Source nesting exceeds parser limit"` (`logs/max_nesting_stress_*.log`), so a
fixed constant would not do; the bound has to come from the program.

## Fixed

`primordial/general/evaluator.py`

- `expression_nesting(program)`: deepest expression chain in any function body, computed with
  an explicit stack (no host recursion).
- `host_recursion_frames(program, depth_limit)` = `(depth_limit+1) · (3·nesting + 8) + 2048`.
  3 per nesting level over-approximates the measured 2 (3 where a 3.11 list comprehension sits
  between call/list arguments); 8 per call is the measured constant; the slack covers value
  validation and copying (value nesting ≤ 128), intrinsics and host callbacks below the deepest
  frame.
- `host_stack(frames)`: context manager that raises `sys.setrecursionlimit` to
  `max(current, current_depth + frames)` and restores the previous limit in `finally`.
- `evaluate` runs the invocation inside `host_stack(host_recursion_frames(program, depth_limit))`.
  The `RecursionError → E_RECURSION "Host stack bound …"` fallback stays as the last resort for
  an unaccounted host path; no shipped program or test reaches it any more (the mutation check
  below shows what reaching it looks like).

`primordial/general_runtime.py`: `execute_general(..., depth_limit=256, ...)` forwards the bound
to `evaluate` on the durable path (default unchanged; all existing callers keep working).

`primordial/__main__.py`: `run --depth-limit N` (default 256) on both the pure and the durable
path, the same flag the native binary already had. Out-of-range values are `E_BUDGET` with the
same message and empty span as native (`Positive fuel and depth1..256 required`).

`SPEC-v1.md` (evaluation paragraph): depth counting (entry is depth 0, each nested call adds
one, a call deeper than 256 is `E_RECURSION` at the callee's declaration; `count(255)` completes,
`count(256)` does not), the host-adjustable range 1..256 via `depth_limit`/`--depth-limit` on
both engines, and the guarantee that every engine reports the language bound before any host
stack limit, with how the reference achieves it.

`design/core-api.md`: the `evaluate` entry documents the raised-and-restored host limit and the
measured constants.

Tests

- `tests/test_general_core.py`: `test_depth_bound_reached_before_host_stack` (plain and
  400-deep-nested bodies: 255 completes, 256 is `E_RECURSION "Function recursion limit
  exceeded"` at `count`'s declaration token; explicit `depth_limit` 1, 2, 100 boundaries; 0,
  257 and a string are `E_BUDGET`; `sys.getrecursionlimit()` is unchanged after every run,
  including failing ones) and `test_cli_depth_limit_pure_and_durable` (the real CLI: default
  255/256, `--depth-limit 10` at 9/10, 0 and 257 rejected, the same on `--store/--run-id`).
- `tests/test_native_execution.py`: `fn count`/`task depth` added to the fixture;
  `test_deep_recursion_language_and_reference_host_bounds` now requires the reference to report
  `Function recursion limit exceeded` with the same code, line and column as native (the former
  `assertIn` over two messages is gone), and compares both engines at n=255/256 under the default
  bound, at n=limit−1/limit for `--depth-limit` 1, 2, 100, 256, and for the rejected values 0 and
  257.

## Not fixed and why

- The frontend's own nesting limit (`E_LIMIT "Source nesting exceeds parser limit"`, about 490
  nested binary expressions on this host) is still host-recursion bound, while the native IR
  checker rejects at 512 (`E_IR_LIMIT`). It is a disclosed, separate boundary (`parser.py`,
  `checker.py` map `RecursionError` to `E_LIMIT`), not part of F1, and I did not touch it.
- `reports/native_r1.md` "Left Undone 5" (the earlier receipt's disclosure of this limit) is a
  historical receipt; I did not rewrite it. This report supersedes that item.
- F2 (unregistered `E_IR_*` codes) and F3 (environment) in the validator's report were not
  assigned to this repair. I note that the working tree already carries another lane's
  additions to `design/editor/diagnostic-codes.json`; I added no diagnostic code.
- `tests/test_contracts.py` (contracts.py calls `evaluate`) was not run: the pinned Lean at
  `/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean` is absent on this
  machine after the reboot the validator recorded (F3). Reported as not done.
- The full suite was not run (integrator's step).

## Files changed

- `language/primordial/general/evaluator.py` (product)
- `language/primordial/general_runtime.py` (product)
- `language/primordial/__main__.py` (product; shared file, only the three `--depth-limit` lines added)
- `language/SPEC-v1.md` (spec; shared file, one paragraph extended)
- `language/design/core-api.md` (design note)
- `language/tests/test_general_core.py`, `language/tests/test_native_execution.py` (tests)
- New: `language/reports/native_repair_1.md`, `language/reports/native_repair_1/` (this receipt and evidence)

## Verification (exact commands run, from the repository root, `PYTHONPATH=language`)

Reproduction after the fix (`logs/repro_after_fix.log`), both interpreters, n ∈ {122, 123, 255, 256}:

```
~/.local/bin/python3.11 -m primordial run /private/tmp/native_continuation_r1/pure/pure.prm --root /private/tmp/native_continuation_r1/pure --entry recurse --inputs '{"n": N}' --json --fuel 10000000
.venv/bin/python        -m primordial run … (same arguments)
```
Observed: 122 → 122, 123 → 123, 255 → 255, 256 → `E_RECURSION "Function recursion limit
exceeded"` at pure.prm 20:1 (span offsets 1399–1401), identical on 3.11.17 and 3.15.1 and equal
to native's diagnostic.

Validator's own bisection probe, re-run from an untouched copy whose output directory and
interpreter were redirected (`/private/tmp/native/probe/`, nothing written under
`validation/native_continuation_r1/`): `logs/depth_probe_py311.log`, `logs/depth_probe_py315.log`,
`depth-checks-after-fix.json`. Observed: **14 checks, 0 failed** on each interpreter; the three
that failed for the validator (`depth/reference_boundary` 123→**256**,
`depth/engines_agree_on_boundary`, `depth/boundaries`) now pass.

Test files touching the change:

```
PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
~/.local/bin/python3.11 -m unittest language/tests/test_general_core.py        # Ran 33 tests, OK (1.573 s)
.venv/bin/python        -m unittest language/tests/test_general_core.py        # Ran 33 tests, OK (1.607 s)
~/.local/bin/python3.11 -m unittest -v language/tests/test_native_execution.py # Ran 9 tests, OK (3.586 s; compiles the fixture binary)
.venv/bin/python        -m unittest language/tests/test_native_execution.py    # Ran 9 tests, OK (3.346 s)
~/.local/bin/python3.11 -m unittest language/tests/test_runtime_v1.py          # Ran 24 tests, OK (1.249 s; execute_general signature)
~/.local/bin/python3.11 -m unittest language/tests/test_applications.py        # Ran 17 tests, OK (2.130 s; reference `run` CLI)
```
Logs: `logs/test_*.log`.

Mutation check (`logs/mutation_check_py3.11.log`): running the new core test with
`evaluator.host_stack` replaced by a no-op (pre-fix behaviour) fails with
`GeneralDiagnostic: Host stack bound reached before language recursion limit` (errors=2), so
the assertions are load-bearing.

Stress at the largest nesting the frontend accepts (`probes/max_nesting_stress.py`,
`logs/max_nesting_stress_py3.11.log`, `…py3.15.log`): D=490/491, expression nesting 497/498,
raised limit 387 291 / 388 062 host frames; n=255 → 255 in 0.23 s / 0.18 s, n=256 →
`E_RECURSION "Function recursion limit exceeded"`; limit back to 1000 afterwards; peak RSS
221 MiB / 243 MiB for the whole probe process. No interpreter crash on either version.

Nested evaluation (`logs/nested_evaluate_py3.11.log`): an `evaluate` called from inside a host
callback of another `evaluate` sees the outer raised limit (6421), completes `count(255)`, and
the process limit is 1000 again afterwards.

Not run: `tests/test_contracts.py` (pinned Lean absent), the full suite, any native rebuild of
the validator's binary.

## Limits of this repair

The constants (8 per call, 3 per nesting level, 2048 slack) are measured on CPython 3.11.17 and
3.15.1 and over-approximate what was observed; a future interpreter that spends more host
frames per Python call would again hit the fallback, which the new tests would catch rather than
hide. The raised limit is process-wide for the duration of one evaluation (CPython has no
per-thread limit); the reference has no concurrent in-process evaluations today. The guarantee
is about reaching the language bound first; it is not a claim about memory or time isolation,
which remain host boundaries as `SPEC-v1.md` already says.

## Shared record snippets

**For `VALIDATION.md`** (new section):

> ## 2026-10-27 — Native lane repair 1: reference recursion depth (validator F1), second machine (Claude)
>
> Receipt: `reports/native_repair_1.md`. The independent validator (`validation/native_continuation_r1/report.md`, F1) found the reference evaluator host-stack bound at language depth 123 (Python 3.11) against the SPEC bound 256 that native honours.
>
> | Check | Observed result |
> |---|---|
> | Validator program `recurse(n)`, reference, Python 3.11.17 and 3.15.1, after fix | n=255 → 255; n=256 → `E_RECURSION "Function recursion limit exceeded"` at pure.prm 20:1, identical to native |
> | Validator `depth_probe.py` re-run (redirected copy) | **14 checks, 0 failed** on both interpreters (was 3 failed) |
> | Calibration | 8 host frames per language frame + 2 per nested expression, identical on 3.11 and 3.15; bound now derived from the program (`host_recursion_frames`) |
> | Largest frontend-accepted nesting (~490) at n=255/256 | completes / `E_RECURSION` language message, < 0.4 s, no crash, limit restored |
> | `tests/test_general_core.py` (3.11, 3.15) | **33 passed** each (two new tests) |
> | `tests/test_native_execution.py` (3.11, 3.15, Rust) | **9 passed** each; parity test now requires the language message and exact boundary on both engines |
> | `tests/test_runtime_v1.py`, `tests/test_applications.py` (3.11) | 24 and 17 passed |
> | `tests/test_contracts.py`, full suite | **not run** (pinned Lean absent; integrator runs the suite) |
>
> Limits: constants measured on two CPython versions; frontend nesting limit (`E_LIMIT`) remains host-bound and separate; no independent re-validation of this repair yet.

**For `REMEMBRANCE.md`** (append):

> ### 2026-10-27 — Reference depth bound made real
>
> The validator's F1 was right and simple: the reference spent eight CPython frames per language frame and never told the interpreter, so a plain recursion died at 123 while native went to 256 as the SPEC says. Measuring first paid off again — the cost per frame was exactly linear in the body's nesting on both interpreters, so the bound could be derived from the program instead of guessed. `evaluate` now raises the host recursion limit by that bound for its own duration and puts it back; `run` has `--depth-limit` like the native binary; the SPEC states how depth is counted. I kept the old host-stack message as a last resort and made the tests refuse to accept it, because an honest fallback that tests tolerate becomes the behaviour. Not done: the frontend's own nesting limit is still the interpreter's, and the proof-side tests could not run without Lean.

**For `plan.md` / `ops/STATUS.md`** (one line): native lane — F1 from `native_continuation_r1` closed by `reports/native_repair_1.md` (reference reaches depth 256 before host stack; `--depth-limit` on reference CLI; SPEC states the bound); F2 (`E_IR_*` registry) and the frontend nesting limit remain open items for their owners.

**For `BUGS_AND_ITERATIONS.md`**: Bug — reference evaluator `E_RECURSION` fired from CPython's `RecursionError` at language depth 123 (3.11) / 200-ish (3.15, shape dependent) instead of the language bound 256; message and span differed from native. Root cause — host recursion limit never sized for the language bound. Fix — program-derived `host_recursion_frames` with raise-and-restore in `evaluate`; tests pin 255/256 parity and reject the fallback message. Iteration note — the parser/checker still inherit the interpreter's limit for source nesting (`E_LIMIT`), native IR bounds at 512.
