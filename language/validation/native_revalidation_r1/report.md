# Independent revalidation — lane `native_revalidation_r1`

Targets: VAL-C-NATIVE, VAL-C-PARITY, VAL-C-IR-VALIDATION. Validator: Claude (Fable 5.1), 2026-10-27, second machine
(macOS 27.0.1 arm64, rustc 1.99.1 Homebrew, Python 3.11.17 at `~/.local/bin/python3.11`, Python 3.15.1 in `.venv`).
This is the **revalidation after repair** of the earlier lane `native_continuation_r1` (report read, not modified) against the
repair receipt `reports/native_repair_1.md` (read as a claim). Product read-only. Everything this lane created is in this
directory and `/private/tmp/native_revalidation_r1/`. The earlier lane's scratch `/private/tmp/native_continuation_r1/` and
its directory were not touched.

| Target | Verdict | One-line basis |
|---|---|---|
| VAL-C-NATIVE | **PASS** | Fresh builds of all three applications through the public CLI on the *current* runtime (cli.rs changed since the earlier audit): Mach-O arm64, system libraries only, direct per-function Rust, no interpreter/launcher/precomputed results; 423 native invocations with `PATH=/nonexistent` against validator goldens with variable inputs; source-mapped diagnostics. |
| VAL-C-PARITY | **PASS** (deviation of the earlier report **closed**) | 838 fresh checks; 831 agree with validator goldens on both engines. The 7 disagreements are 5 validator mistakes (1 oracle, 4 API misuse, all retained and superseded) and 2 recorded observations (a rejected host bound leaves a run row on *both* engines). The earlier F1 (reference recursion depth host-bound at 123) is **closed**: both engines now stop at exactly 256 frames with the same code, message and span for nine recursion shapes incl. a 450-deep body, on Python 3.11 and 3.15. |
| VAL-C-IR-VALIDATION | **PASS** (F2 **still open**, registry gap only) | Independently compiled checker rejected 31 forged-claim/resolution/effect/span/hash/version/schema/opcode/limit mutations and all malformed framing cases, accepted valid IR, enforced module visibility; public `verify`/`compile` reject the same forgeries. 14 of the 16 `E_IR_*` codes the checker emits are still unregistered in `diagnostic-codes.json` (only `E_IR_LIMIT`, `E_IR_OPCODE` were added). |

All verdicts rest on evidence produced in this run. The earlier lane's probe scripts were reused (copied with one path
substitution, see `probes-reused/README.md`) and **re-run**; nothing from the earlier logs is cited. New probes:
`adv_depth_probe.py`, `adv_durable_depth_probe.py`, `adv_inprocess_probe.py`, `adv_registry_check.py`, plus the
shell log `logs/adv-bound-after-complete.log`.

## 1. Status of the earlier report's defects

| Earlier finding | Repair claim | Fresh observation here | Status |
|---|---|---|---|
| **F1** — reference evaluator `E_RECURSION "Host stack bound reached…"` at depth 123 (Py 3.11) vs native 256 | `evaluate` raises the interpreter recursion limit by a program-derived bound and restores it; reference CLI gained `--depth-limit`; SPEC states the bound | `depth-checks.json` 14/14 (was 3 failed): bisection gives smallest failing n = **256 on both engines**. `adv-depth-checks.json`: nine shapes (plain, match-arm, let/record/list chain, generic intrinsic argument, short-circuit operand, text round trip, 450-deep nested body, mutual recursion across a module boundary, type-expanding generic recursion) all complete at 255 and fail at 256 with `E_RECURSION "Function recursion limit exceeded"` at the **same line/column on both engines**, on Python 3.11.17 **and** 3.15.1; no "Host stack" message appeared anywhere (0 of 810 logged commands). `--depth-limit` 1/2/7/100/255/256 agree on both engines at limit-1/limit; 0/257/-1/1000 → `E_BUDGET` on both. Durable path (`--store`): both replay directions at 255/256 and under `--depth-limit 10` at 9/10 (`adv-ddur-checks.json`). In-process: `sys.getrecursionlimit()` is 1000 again after success, `E_RECURSION`, `E_BUDGET`, `E_INPUT_TYPE`, a durable Pause and completion (`adv-inprocess-checks.json`, 15 cases). | **CLOSED** |
| **F2** — `E_IR_*` codes unregistered in `design/editor/diagnostic-codes.json` | not assigned to the repair (receipt says so) | `registry-check.json`: registered `E_IR`, `E_IR_LIMIT`, `E_IR_OPCODE`; the Rust checker/CLI can emit 16 `E_IR_*` codes, **14 unregistered**: `E_IR_CALL E_IR_EFFECT E_IR_EXHAUSTIVE E_IR_EXTERN E_IR_FIELDS E_IR_HASH E_IR_MATCH E_IR_MODULE E_IR_SCHEMA E_IR_SCOPE E_IR_SPAN E_IR_TYPE E_IR_VALUE E_IR_VERSION`; also `E_NATIVE_PANIC`. Nine of them were emitted to me in this run (`ir-checks.json`). | **OPEN** (low, registry/documentation) |
| **F3** — shared caches absent after reboot | environmental | `/private/tmp/primordial-native-readiness/target` and the pinned Lean are present (`logs/environment.txt`); the Cargo target was reused, not rebuilt from scratch. | resolved (environmental) |

## 2. Provenance: what changed in the product since the earlier audits

`snapshot_compare.py` → `snapshot-compare.json`, `logs/snapshot-compare.log`. Recomputed SHA-256 of every file in both earlier
audits' `snapshot.json` (scrutiny 50, surface 51): **43/50 and 44/51 unchanged; 7 changed** (the earlier report had seen 3).
Fresh `git diff` of the working tree retained as `diff-repair-files.patch` and `diff-other-lanes-native-relevant.patch`.

| File | Change | Effect on earlier evidence |
|---|---|---|
| `general/evaluator.py` | the repair: `expression_nesting`, `host_recursion_frames`, `host_stack`, `evaluate(... depth_limit)` wrapped | changes reference behaviour between depth 123 and 256 — the subject of this revalidation; everything else re-run (§4) |
| `general_runtime.py` | `execute_general(..., depth_limit=256)` forwarded to `evaluate` | durable reference path; re-run both directions |
| `__main__.py` | `--depth-limit` on `run` (pure and durable), `trace` subcommand hook | re-run; no import error observed from the concurrent lane |
| `native_src/src/cli.rs` | opt-in `--timing` (stderr JSON after the kernel; stdout unchanged) | changes the embedded runtime hash (`1c21b5f5…`, earlier audit `4f1eb0ed…`, original audits `6bd38499…`): every native binary here is built from a runtime the earlier audits never ran, so **all native evidence was regenerated**; `adv/timing/*` checks stdout identical with and without the flag, stderr schema `primordial-timing-1`, duplicate flag `E_ARGUMENT` |
| `native_src/Cargo.toml` | license/description metadata (already known) | identity only |
| `native_backend.py` | staging (known) + `reported_remap`: receipt spells home-rooted prefixes as `~` | receipt text only; rustc keeps exact prefixes. Checked: no home path in any compile receipt, remap keys `~/.cargo/registry/src`, `~/Documents/primordial/…/native_src`; no home or checkout path in the binary (`staging-checks`) |
| `general/checker.py` | `resolve_path`: symlink loop → `E_IMPORT` instead of a Python `RuntimeError` | load path only; all loads here succeeded; not exercised adversarially (symlink loops are the editor/lockfile lanes' subject) |

Also changed outside the snapshot set: `SPEC-v1.md` (depth paragraph + a builtin table), `design/core-api.md`, `design/editor/diagnostic-codes.json`
(other lanes' additions; see F2), tests `test_general_core.py`, `test_native_execution.py`, `test_native_build.py`.

## 3. Fresh probes: files, counts

Every subprocess is one line of `commands.jsonl` (810 lines: argv with `~` for the home directory, whether `PATH` was
`/nonexistent`, rc, stdout, stderr, seconds). **423 native invocations with `PATH=/nonexistent`**, 387 reference-CLI
invocations. `summary.json`: **838 checks, 7 not matching the validator's expectation** — classified in §5; none is a
product disagreement between the engines or with the SPEC.

| File | Checks | Not matching | Exercises |
|---|---|---|---|
| `compile_apps.py` → `compile-checks.json`, `build/` | 27 | 0 | §4.1 |
| `apps_probe.py` → `apps-checks.json` | 128 | 0 | §4.2 |
| `apps_probe_corrected.py` → `apps-checks-corrected.json` | 98 | 0 | §4.2 |
| `pure_probe.py` → `pure-checks.json` | 167 | 0 (earlier: 1, F1) | §4.3 |
| `depth_probe.py` → `depth-checks.json` | 14 | 0 (earlier: 3, F1) | §4.3 |
| `adv_depth_probe.py` → `adv-depth-checks.json` | 110 | 1 (validator oracle, §5) | §4.3 |
| `adv_durable_depth_probe.py` → `adv-ddur-checks.json` | 51 | 6 (4 validator API misuse, 2 observations, §5) | §4.4 |
| `adv_inprocess_probe.py` → `adv-inprocess-checks.json` | 40 | 0 | §4.4 |
| `build_durable_probe.py` → `build-durable-checks.json`, `inspect-after_*.json` | 74 | 0 | §4.5, §4.6 |
| `foreign_probe.py` → `foreign-checks.json`, `foreign-http-observations.json` | 57 | 0 | §4.7 |
| `ir_probe.py` → `ir-checks.json`, `ir-cases/` | 50 | 0 | §4.8 |
| `staging_probe.py` → `staging-checks.json` | 22 | 0 | §4.9 |
| `adv_registry_check.py` → `registry-check.json` | — | — | F2 |
| lane test files (supporting only) → `logs/lane-tests.log` | see §4.10 | | |

## 4. Fresh observations

### 4.1 Compile and inspect the three applications (`compile-checks.json`, `build/`)

Public CLI `python3.11 -m primordial compile language/apps/<app>.prm --root language/apps --output /private/tmp/native_revalidation_r1/bin/<app>
--emit-ir … --emit-rust … --json`, `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`. All three
`status: compiled`, toolchain `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)`, each receipt's `binary_sha256`/`ir_sha256`/
`generated_source_sha256` equal to my own SHA-256 of the files. Binaries: indexer `b3c6a20e…`, inventory `94fbbfbf…`, worker
`270c7f7e…`; embedded runtime tree `1c21b5f5…`. `file`: `Mach-O 64-bit executable arm64`. `otool -L`: SystemConfiguration,
libsqlite3, Security, CoreFoundation, libiconv, libSystem only. `strings`: no line mentioning python. Generated Rust
(`build/*.rs`: indexer 23 functions, inventory 16, worker 17): one `fn f_N(ctx,types,args,path,depth)` per source function,
`ctx.enter`/`ctx.spend` at the original spans, `ctx.intrinsic(...)` for builtins; counts of `python`, `subprocess`,
`Command::new`, `eval(`, `include_str`, `include_bytes` are all 0; one `fn main` handing the verified IR to
`primordial_native::cli::main_entry`. The first build after the `cli.rs` change recompiled the runtime crate (indexer build
~1.5 min); the next two reused it.

### 4.2 Run the applications natively, variable inputs, validator goldens, both replay directions (`apps-checks*.json`)

Indexer: oracle written from `apps/README.md` (ASCII separators, first-occurrence term order, document order, one posting per
term per document, edit semantics, error texts), 12 input families incl. Unicode/tab/VT/FF separators with `🜂`/`café`/`naïve`,
empty everything, whitespace-only query terms, delete-then-reinsert, delete-missing after a valid edit, empty ids,
duplicate ids, case/punctuation sensitivity, a seeded 70-document corpus with 7 edits (`random.Random(20261027)`): all 24
native/reference results equal the oracle; wrong field type → `E_INPUT_TYPE`, extra top-level input → `E_INPUT*` on both.

Inventory, native-first and reference-first on separate stores: Add 1000 → Reserve 999 → Add 9223372036854775806 (stock
exactly 2^63-1, version 3) each as pause / other-engine resume / first-engine replay with identical Snapshots; `g_state`
`('9223372036854775807', 3)`; Add 1 → `integer overflow`; Reserve all → stock 0 v4; Reserve -4 / Add 0 → `quantity must be
positive`; stale version → `version conflict`; `version` entry 4; changed input on an existing run id → `E_RUN_MISMATCH`;
other key → `E_PERMISSION`. Second store: Add 7 then six domain failures leave `('7', 1)`; empty key / negative version →
`invalid request identity or version`.

Worker, both directions: `sum "-0,5,-12,9223372036854775807,-9223372036854775807"` → `s🜂:-7`; `count " über\tx\x0b🜂 \x0c y "`
→ `c:4`; `sum "1,2 ,3"` → rejected `error:Invalid I64 text`; `sum "9223372036854775807,1"` → rejected `error:integer overflow`;
unsupported op and newline payload rejected before enqueue; 5th message → `E_BACKPRESSURE`; identical evidence dedups,
conflicting → `E_MESSAGE_CONFLICT`, stale → `E_VERSION_CONFLICT`; receive-pause on one engine, publish-pause on the other,
receipt on the first, byte-identical replay on both; `g_outbox` exact texts in order; `g_messages.consumed` flags; one
`mailbox_receive` event per job; drained → `Err E_MAILBOX_EMPTY`; final version 8.

### 4.3 Pure parity and the repaired recursion bound (`pure-checks.json`, `depth-checks.json`, `adv-depth-checks.json`)

`pure_probe.py` (validator two-module program; goldens computed in Python from SPEC-v1): checked I64 edges (`MAX+1`, `MIN-1`,
`MIN/-1`, `MIN%-1`, `-MIN` → `E_OVERFLOW`; `/0`, `%0` → `E_DIV_ZERO`; `-7/3=-2`, `-7%3=-1`, `7/-3=-2`, `7%-3=1`),
input-range/float/bool/variant/union-type rejections, Unicode comparison by code point (`U+1F702` vs `U+10000`) and scalar
lengths, `xs[i]` → `E_BOUNDS`, `list_get` → `Err "List index out of bounds"`, short-circuit, nested `Outcome<Outcome<List<I64>>>`
matches with list patterns, recursive generic union across modules, type-expanding `wrap<List<T>>` to n=40, record swap and
field errors, `parse_i64` boundary texts byte-identical, fuel: smallest completing fuel for `recurse(3)` is **51** on both
engines and 50 fails on both; fuel 0/-5 → `E_BUDGET`; `recurse(200)` → **200 on both engines** (the earlier F1 case);
`recurse(300)` → `E_RECURSION` on both. **167/167.**

`depth_probe.py` bisection on `recurse(n) → count(n)`: largest ok 255, smallest failing **256 on native and reference**,
failing value `E_RECURSION`; native `--depth-limit` 1/2/10/256 fail at d and pass at d-1; 257 and 0 → `E_BUDGET`. **14/14.**

`adv_depth_probe.py` (new program `adv.prm`+`advhelper.prm`, source in the script; compiled natively, receipt
`build/adv-compile.json`, binary `097d4869…`): for each of `t_count`, `t_match` (call inside a match arm under a match on an
`if`-expression with a list pattern), `t_lets` (call inside a record field inside a let chain with list indexing),
`t_generic_arg` (call inside `list_get<I64>([…], 0)` then match), `t_short` (call inside an `||` operand inside an `if`
condition), `t_text` (call through `parse_i64(text_concat("", i64_text(…)))`), `t_deep` (body nested **450** deep in
`0 + (…)`): n=255 → **255** and n=256 → `("E_RECURSION", "Function recursion limit exceeded")` on native, on the reference
under 3.11.17 and under 3.15.1; the native and reference spans for the 256 failure are **identical** (callee declaration line,
column 1: 3:1, 4:1, 7:1, 16:1, 19:1, 22:1, 25:1). Mutual recursion `pong ↔ pingback` across the module boundary: boundary
(255 ok, 256 fails) **identical on both engines**, failing diagnostic identical (6:1), language message on the reference
(the validator's own expected pair (254, 255) was a miscount of frames — §5). Type-expanding generic recursion `t_expand(n)`
for n in 100…255 → 1 on both engines; 256 → identical `E_RECURSION` 3:1 on both; no host fallback. `--depth-limit`
1/2/7/100/255/256 on `t_match`: both engines pass at limit-1 and fail at limit with the language message; 0/257/-1/1000 →
`E_BUDGET` on both. Non-numeric limits (`abc`, `1.5`, empty): native `E_BUDGET` (JSON), reference argparse usage error rc 2
(recorded, not a parity obligation).

### 4.4 Durable path and the interpreter limit (`adv-ddur-checks.json`, `adv-inprocess-checks.json`, `logs/adv-bound-after-complete.log`)

`ddur.prm`: `remember → checkpoint → count(n)` with `store.read/store.write`, compiled natively. Both directions: n=255
pause → other engine 255 → replay 255; n=256 pause → other engine `E_RECURSION "Function recursion limit exceeded"` → replay
same; with `--depth-limit 10`: 9 completes / 10 fails identically in both directions. A journal paused under `--depth-limit
100` and resumed under `--depth-limit 5` → `E_RECURSION` on both engines (the bound is a host ceiling, not run identity —
engines agree). `--depth-limit 0`/`257` with `--store` → `E_BUDGET` on both engines **but** both create the store file with one
`g_runs` row and nothing else (observation O1, §5); the same run id with the same inputs then pauses and completes on the
other engine normally; `--fuel 0` behaves the same way on both engines. (The earlier report's `NaN` case was re-run in §4.5:
native creates **no** store for an undecodable input, as the input-boundaries decision requires.)

In-process (`adv_inprocess_probe.py`, Python 3.11): `sys.getrecursionlimit()` equals its previous value (1000) after
`evaluate` success at 255, `E_RECURSION` at 256, `E_BUDGET` (fuel), `E_INPUT_TYPE`, `depth_limit=0` (`E_BUDGET`), the 450-deep
body at 255 (value 255) and 256 (`E_RECURSION`), and after `execute_general` Pause, completion, `E_RECURSION` on resume,
`depth_limit=3` failing and `depth_limit=4` completing for n=3. **40/40.**

Replay of a **completed** run under a smaller ceiling (`logs/adv-bound-after-complete.log`): complete `n=9` under
`--depth-limit 100` → 9; replay under `--depth-limit 5` → `E_RECURSION`; replay under `--fuel 20` → `E_BUDGET`; replay on
the other engine under `--depth-limit 5` → `E_RECURSION`. Identical on native and reference (observation O2, §5).

### 4.5 Durable model-call program: both directions, crash windows, recovery (`build-durable-checks.json`)

`dur.prm` (`remember → checkpoint → derive → compact → recover → publish → checkpoint`) compiled natively (`build/dur.*`).
Baseline: native pause, reference pause, native completes, reference replays the same text; one intent, one outbox row.
**Uncertain-intent windows with the native binary**: `--fault-config {"phase":"after_intent"|"after_response", …,
"exit_code":81|82}` kills the native process at the derive address (observed rc 81 / 82); afterwards `g_intents` 1, `g_outbox`
0; native, reference, native again each `E_EFFECT_UNCERTAIN`, counts unchanged; native `inspect` shows the pending intent
(`inspect-after_intent.json`, `inspect-after_response.json`); a new run id pauses normally while the old stays uncertain;
unknown fault phase → `E_*` with no new events. **Publication windows**: `before_commit` (rc 83) → 0 outbox rows,
`after_commit` (rc 84) → 1; reference resume pauses, native completes with the baseline text, exactly one publication and
one model intent in both cases. Identity: changed input → `E_RUN_MISMATCH`, events unchanged. Grants: revoking `outbox.write`
blocks native and reference replay (`E_PERMISSION`); restored → replays. Integrity: tampered root artifact body →
`E_INTEGRITY` on both; restored → replays. `{"text": NaN}` → native `E_INPUT` and **no store file**; reference
`E_INPUT_TYPE`. No `--store` → `E_HOST_REQUIRED`. **74/74.**

### 4.6 One concurrent two-binary build (`build-durable-checks.json`)

Two `primordial compile` processes started simultaneously for `alpha.prm` and `beta.prm`: both `compiled`, distinct closure
and binary hashes, receipt hashes equal to the files, `alpha(14)=43`, `beta(14)="beta:-986"` under `PATH=/nonexistent`;
sequential rebuilds reproduce the same binary and IR hashes; existing output and missing parent dir → `E_HOST_IO`.
In addition, `adv_depth_probe.py`'s compile ran while the chain was compiling (two independent processes on the shared staging
directory and build lock); both produced `compiled` receipts with hashes equal to their files.

### 4.7 Foreign transports under registry2, both directions (`foreign-checks.json`)

Explicitly registered external Python endpoint and a loopback HTTP endpoint run by the probe (`Content-Type:
application/json`). Per transport and direction: pause, other-engine resume `echo:é🜂 validator`, first-engine replay, one
intent, one receipt; revoked `foreign.call` → `E_PERMISSION`; changed `revision` → `E_RUN_MISMATCH`; intent count unchanged.
HTTP server saw exactly `/a/../b/%2F?q=%2f&q=2` twice, then `/drop` once and `/redirect` once — raw path, no normalisation,
one request across three replays, `/forbidden` never requested; the native binary made its requests with `PATH=/nonexistent`.
Registry1: native `E_FOREIGN_VERSION` with no store created; reference pauses; switching that journal to v2 →
`E_RUN_MISMATCH` on both engines with `g_intents` byte-identical. Unregistered name → compile `E_*`, no binary. **57/57.**

### 4.8 IR checker against forged claims and malformed input (`ir-checks.json`, `ir-cases/`)

Checker `/private/tmp/primordial-native-readiness/target/debug/primordial-native-checker` (built by the product during
the first compile of this run), invoked directly on files and stdin with `PATH=/nonexistent`. Base IR: the indexer IR emitted
here (accepted; closure hash equals the compile receipt's). Rejected, with the code observed: forged literal/binary/call/
field/declaration-result/parameter/generic-instantiation/name/record claims and a Bool operand to `-` → **E_IR_TYPE** (14);
renamed match arm → E_IR_TYPE on the arm body; union member payload removed → **E_IR_SCHEMA** "Union member shape"; private
function resolved to intrinsic, call into a module the entry never imports (`a→b→c`, `a` calling `c::g`), nonexistent
function → **E_IR_CALL**; undeclared `remember` effect → **E_IR_EFFECT**; span offset past source / unknown module /
line-column mismatch → **E_IR_SPAN**; forged closure hash, edited source with hash kept → **E_IR_HASH**; semantics/format
bumped → **E_IR_VERSION**; duplicate declaration, `list_len` shadowed → **E_IR_SCOPE**; unknown top-level field →
E_IR_SCHEMA; `kind: "syscall"` → **E_IR_OPCODE**; 129-deep type, 520-deep expression → **E_IR_LIMIT**. Framing: 2049- and
2048-deep arrays, 100000-deep arrays (no stack overflow), duplicate keys, `NaN`, `"\udc00"`, empty, `[]` → E_IR_SCHEMA.
Valid three-module IR and a 20-deep call chain accepted. Public surface: `check`/`compile` of `let x: Text = 5` → `E_TYPE`,
no binary; `verify` accepts the emitted IR and rejects the forged copy with `E_IR_TYPE`. All 34 canonical codec vectors match
the checker's `--canonical` bytes and SHA-256 and my independent Python re-derivation. **50/50.** TCB statement unchanged in
`design/native.md` §"IR and trust boundaries".

### 4.9 Build staging tamper (`staging-checks.json`)

Appending to the staged `src/lib.rs`, corrupting the staged `Cargo.lock` checksum, planting an unhashed file, and replacing
the staged program `Cargo.toml` with a dependency on `/nonexistent`: each next build refreshes the copy (hash equal to the
installed resources) and yields the **same binary hash** `9a4af023…`; all five binaries run `n=-5 → -14` with
`PATH=/nonexistent`; no checkout path, home path or `.cargo/registry` path in the binary. **22/22.**

### 4.10 Lane test files (supporting evidence only, `logs/lane-tests.log`)

`PRIMORDIAL_CARGO_TARGET_DIR` set. Python 3.11.17: `test_native_general_ir` 7 OK (0.8 s), `test_native_execution` 9 OK (7.4 s;
includes the repair's strengthened `test_deep_recursion_language_and_reference_host_bounds`), `test_native_build` 4 OK (3.9 s;
includes the new `reported_remap` test), `test_native_applications` 3 OK (24.1 s), `test_native_durable` 16 OK (10.6 s),
`test_native_transport` 7 OK (29.4 s), `test_general_core` 33 OK (2.3 s; includes the two new depth tests),
`test_native_transport_integration` 2 OK (7.6 s, `discover -p`). Python 3.15.1 (`.venv`): `test_native_execution` 9 OK (7.0 s),
`test_general_core` 33 OK (9.8 s). Total 123 test methods, 0 failures, 0 skips reported in these files. The full suite was
**not** run (integrator's job); `test_contracts.py` was not run by this lane.

## 5. Classification of the 7 non-matching checks and observations

| # | Check | Observed | Classification |
|---|---|---|---|
| 1 | `adv/t_mutual/boundary_native_is_255_frames` | both engines: pong(255) completes, pong(256) → E_RECURSION | **validator oracle error**: pong(n) nests n+1 calls regardless of alternation, so the boundary is the same 256 frames as `count`; both engines agree with SPEC; the companion checks (`boundary_agrees`, `failing_diag_identical`) pass |
| 2-5 | `ddur/inprocess/*` (4) | `AttributeError: 'dict' object has no attribute 'grants'` | **validator API misuse** (dict passed where `execute_general` takes a `Capabilities`); retained; superseded by `adv_inprocess_probe.py` (40/40) |
| 6-7 | `ddur/bad_limit_{0,257}/native/store_created` | store file exists with one `g_runs` row, 0 events/artifacts | **observation O1**, see below; the reference does the same; not a disagreement between engines |

**O1 — a rejected host bound opens the store.** `--depth-limit 0/257` and `--fuel 0` with `--store` return `E_BUDGET` on
both engines after creating the store and a `g_runs` identity row (no events, artifacts, intents or outbox). The same run id
with the same inputs proceeds normally afterwards. `ops/decisions/native-input-boundaries.md` requires "native rejects before
store mutation" for nonfinite/invalid-Unicode **input values** — which native honours (§4.5: no store for `NaN`) — and
documents that the reference "opens a run before that validation". A host budget argument is not an input value, and the
behaviour is identical on both engines, so this is not a parity or boundary violation; it is an empty-run footprint the owner
may want to remove (validate budgets before opening the store on both engines). Low severity; product change optional.

**O2 — fuel and depth ceilings are not part of run identity; a completed run replayed under a smaller ceiling re-evaluates
and fails.** Identical on both engines (§4.4). Consistent with SPEC ("Hosts may lower the bound") and with how `--fuel` has
always behaved; recorded because a reader might expect a journaled result to be served regardless of the ceiling. Not a defect
against any contract text; design note for the owner.

## 6. Reconciliation against the contracts and Needs

Every row of the earlier report's §2 obligation table has fresh evidence again in this run (§4), produced on the current
runtime. Rows that the earlier report could only support from the first audits' preserved raw observations remain so:
separate-process state-CAS and budget races, direct host-API counter/deadline rejections, structured children, Rust/MCP
transports, v0.1 legacy lifecycle — see Limits. The 29 retained mismatches of the first audits were classified by the earlier
report (none a product defect); nothing observed here contradicts that classification, and the two it confirmed with fresh
runs (`null` envelope, `1,2 ,3`/`E_BACKPRESSURE`/`Invalid I64 text`, `U+1F702 < U+10000`) reproduced again here.

## 7. Verdict reasoning

VAL-C-NATIVE PASS: build, run with Python unavailable on many inputs, binary and generated-source inspection — all fresh on a
runtime (`cli.rs`) the earlier audits never executed; the three Needs exercised through the compiled applications with
validator goldens.

VAL-C-PARITY PASS, earlier deviation closed: the one engine divergence the earlier report recorded (F1) no longer exists for
any shape tried, on either interpreter, and the repair did not weaken anything observable (fuel boundary 51, every other
pure/durable/foreign check unchanged). The remaining non-matching checks are validator mistakes or identical-on-both-engines
observations. v0.1 compatibility statements in `AGENTS.md`/`VALIDATION.md` are unchanged; the legacy lifecycle was not re-run.

VAL-C-IR-VALIDATION PASS with F2 open: the corpus and public-surface evidence reproduce in full; the only gap is the
registry (`diagnostic-codes.json` promises stable codes but lists 2 of the 16 `E_IR_*` codes the checker emits). That is a
documentation/registry defect, not a validation gap, and it is recorded as still open.

## 8. Limits

- Not re-run here (as in the earlier report): separate-process CAS/budget races, direct host-API counter/deadline rejections,
  structured children, Rust and MCP transports, v0.1 legacy lifecycle, deep-container/precision corpora. The lane test files
  cover some of these (§4.10) but tests are the implementer's claims.
- The depth repair was probed on nine recursion shapes and one 450-deep body on CPython 3.11.17 and 3.15.1; the receipt's
  constants (8 frames/call, 3/nesting level, 2048 slack) were not independently re-measured, only their consequence (the
  language bound fires first) was tested. A future interpreter spending more host frames per call could reintroduce the
  fallback; the product keeps the honest fallback message for that case and its tests now reject it.
- The frontend's own nesting limit (`E_LIMIT`, host-recursion bound, ~490 on this host) is a separate disclosed boundary; it
  applies to both engines through the shared Python frontend and was not probed here.
- Finite tests are not whole-language correctness; source→IR→Rust correspondence remains unproved; checker, compiler, rustc
  1.99.1, OS/SQLite/TLS and host files are trusted as `design/native.md` states. macOS arm64 only; one toolchain.
- "Python unavailable" is `PATH=/nonexistent` for the native process, not an interpreter-free host.
- Concurrency was two simultaneous builds (twice); staging tamper five cases; no live provider; loopback network only.
- `/private/tmp/native_revalidation_r1/` (binaries, stores) is ephemeral; the durable record is this directory.

## 9. Shared record snippets

**For `language/VALIDATION.md`:**
> 2026-10-27 — Independent native **revalidation after `reports/native_repair_1.md`**, lane `native_revalidation_r1` (second
> machine, rustc 1.99.1, Python 3.11.17 and 3.15.1): VAL-C-NATIVE **PASS**, VAL-C-PARITY **PASS** (the earlier reference-side
> depth deviation is **closed**), VAL-C-IR-VALIDATION **PASS** (F2 `E_IR_*` registry gap **still open**: 14 of 16 codes
> unregistered). 838 fresh checks, 810 logged commands, 423 native invocations with `PATH=/nonexistent`, all native binaries
> rebuilt on the current runtime (`cli.rs --timing` changed the runtime hash). Both engines stop at exactly 256 frames with
> identical code/message/span for nine recursion shapes incl. a 450-deep body, mutual and type-expanding recursion, on the
> pure and durable paths and both replay directions; interpreter limit restored after every outcome. Observations: a rejected
> `--fuel`/`--depth-limit` opens the store with one `g_runs` row on both engines; ceilings are not run identity (replay under a
> smaller ceiling re-evaluates and fails identically on both engines). Report: `language/validation/native_revalidation_r1/report.md`.

**For `language/REMEMBRANCE.md`:**
> The depth repair held up under shapes it had not been tested on; the reference and the compiled code now disagree on
> nothing I could find. What is left in the native lane is bookkeeping: the checker's diagnostic codes are still mostly
> missing from the registry that promises they are stable.

**For `BUGS_AND_ITERATIONS.md`:**
> Closed: reference `E_RECURSION` host-bound at 123 (native_repair_1; revalidated). Open: register `E_IR_CALL E_IR_EFFECT
> E_IR_EXHAUSTIVE E_IR_EXTERN E_IR_FIELDS E_IR_HASH E_IR_MATCH E_IR_MODULE E_IR_SCHEMA E_IR_SCOPE E_IR_SPAN E_IR_TYPE
> E_IR_VALUE E_IR_VERSION` and `E_NATIVE_PANIC` in `design/editor/diagnostic-codes.json`. Optional: validate `--fuel`/
> `--depth-limit` before opening the store so a rejected bound leaves no `g_runs` row (both engines).

## 10. File index

`report.md` (this), `summary.json`, `commands.jsonl`, `*-checks.json`, reused probes (`compile_apps.py apps_probe.py
apps_probe_corrected.py pure_probe.py depth_probe.py build_durable_probe.py foreign_probe.py ir_probe.py staging_probe.py
common.py summarize.py snapshot_compare.py`, see `probes-reused/README.md`), new probes (`adv_depth_probe.py
adv_durable_depth_probe.py adv_inprocess_probe.py adv_registry_check.py`), `run_chain.sh`, `run_lane_tests.sh`,
`snapshot-compare.json`, `registry-check.json`, `diff-*.patch`, `build/` (IR, generated Rust, compile receipts, binary
inspections for indexer/inventory/worker/pure/dur/foreign/adv), `ir-cases/`, `inspect-after_*.json`, `artifact-columns.json`,
`foreign-http-observations.json`, `logs/` (environment, git status/diff stat at start, every probe's stdout, chain log,
lane tests, `adv-bound-after-complete.log`).
