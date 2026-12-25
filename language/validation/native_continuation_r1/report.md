# Independent validation — lane `native_continuation_r1`

Targets: VAL-C-NATIVE, VAL-C-PARITY, VAL-C-IR-VALIDATION. Validator: Claude (Fable 5.1), 2026-10-27, second
machine (macOS arm64, rustc 1.99.1 Homebrew, Python 3.11.17; the earlier audits ran on rustc 1.93.1).
Product read-only. Everything this lane created is in this directory and `/private/tmp/native_continuation_r1/`.
Earlier audit directories (`native_scrutiny`, `native_surface`) were read, never edited.

| Target | Verdict | One-line basis |
|---|---|---|
| VAL-C-NATIVE | **PASS** | Three applications compiled to Mach-O arm64 binaries by the public CLI, inspected (no Python library, no launcher, direct per-function Rust, no AST walk, no precomputed results), executed under `PATH=/nonexistent` on 467 fresh invocations with validator-computed goldens, variable inputs and exact source-mapped diagnostics. |
| VAL-C-PARITY | **PASS** (with one disclosed, recorded deviation) | 637 fresh checks, 633 agreeing with SPEC-derived goldens on both engines: checked I64 boundaries, Unicode scalars, list bounds, nested matches, generics incl. type-expanding recursion, two-module programs, fuel to the exact unit, both paused-journal replay directions for inventory, worker, a model-call program and two foreign transports, uncertain-intent crash windows, revoked grants, corrupt ancestors, registry1/2 identity. The 4 non-agreeing checks are one phenomenon: the **reference** evaluator's recursion depth is host-stack bound (123 on Python 3.11) below the language bound 256 that native honours; the reference says so in its message and the receipt discloses it (see Finding F1). |
| VAL-C-IR-VALIDATION | **PASS** | Independently compiled Rust checker rejected 31 forged-claim/resolution/effect/span/hash/version/schema/opcode/limit mutations of real application IR and of validator IR, accepted the unmodified IR and the IR of a transitively imported program, rejected a direct call into a module the entry module never imports, rejected malformed JSON framing (2049-deep arrays, 100000-deep arrays without crashing, duplicate keys, NaN, unpaired surrogate, empty, non-object), matched all 34 canonical codec vectors against a Python re-derivation; the public `verify` and `compile` paths reject the same forgeries and produce no binary. TCB published in `design/native.md` §"IR and trust boundaries". Gap recorded as Finding F2 (E_IR_* codes unregistered). |

All verdicts rest on evidence produced in this run (section 4), reconciled against the earlier audits' preserved raw
observations (section 3). Nothing from the interrupted first attempt of this lane is cited; its artifacts are under
`first-attempt/` with a README saying so.

## 1. Environment, and what differs from the earlier audits

`logs/environment.txt`: the host had been up 11 minutes when this run started. `/private/tmp` had been emptied by
that reboot: the shared Cargo target `/private/tmp/primordial-native-readiness/target` and the pinned Lean under
`/private/tmp/primordial-proof-tools` **did not exist** (I did not delete them; both audits before me and the resume
note assumed they were present). `~/.cargo/registry` (182 crates, 367 MB) survived, so the first `primordial compile`
rebuilt the shared target from scratch, offline and `--locked`, in about one minute (the product's 300 s cargo
timeout did not trip). Lean is not needed by this lane. Disk free stayed between 24 and 29 GiB (reserve is 1 GiB).

Toolchain: `rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)`, `cargo 1.99.1`; every compile receipt in `build/*-compile.json`
reports that string. Python for the reference engine: `~/.local/bin/python3.11` (3.11.17); `.venv/bin/python` (3.15.1)
was used once, for the depth comparison in F1. `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`
was set on every build and every test. Native binaries and the checker ran with `PATH=/nonexistent` (`common.py`,
`native=True`), so no interpreter, cargo or shell helper could be found at run time.

### 1.1 Snapshot provenance: which of the snapshotted product files changed

`snapshot_compare.py` → `snapshot-compare.json`, `logs/snapshot-compare.log`. Recomputed SHA-256 of every file in
both earlier audits' `snapshot.json` (scrutiny: 50 files; surface: 51, it also lists `proof_resources/ContractModel.lean`).
**47/50 and 48/51 unchanged; the same three files changed in both:**

| File | Change since the snapshots (fresh `git diff 71c4c16`, retained as `diff-*.patch`) | Can it affect the earlier evidence? |
|---|---|---|
| `native_src/Cargo.toml` | `license = "Apache-2.0"` and `description` metadata only; `Cargo.lock` unchanged. | Not the generated code or semantics. It does change `runtime_sources_sha256` (the embedded runtime-resource identity hashes `Cargo.toml`), so binary hashes recorded by the earlier audits (`native_surface/binary-manifest.json`) are not reproducible today; identity evidence, not behaviour. Fresh builds here record `4f1eb0ed…` for the runtime tree. |
| `native_backend.py` | Reproducibility slice: the program workspace is now a fixed `<target>/program-build/` holding a hashed copy of the runtime crate (`native_src`) as an in-workspace path dependency; `--remap-path-prefix` flags for the runtime, the staging dir and the Cargo registry; `path_remap` in the receipt. IR lowering (`general_ir.py`) and the Rust `Emitter` are unchanged. | Yes for **build-concurrency and tamper** evidence: the earlier audits' concurrent builds used a fresh `TemporaryDirectory` per build; now two builds share one staging directory protected only by the product's own lock. Re-tested fresh here (§4.6, §4.9): identities retained, staged copy refreshed after tampering. No effect on run-time semantics evidence. |
| `__main__.py` | New subcommands (`lock`, `notices`/`package`, `migrate`/`store-info`, `trace`; the `trace` hook is an uncommitted edit by a concurrent lane) and the `--lock` option on check/run/compile. | None unless `--lock` is passed; the `compile`/`run`/`verify` code paths the earlier audits exercised are byte-for-byte the same lines. No probe of this lane hit an import error from the concurrent edit. |

Outside the snapshot sets, the native code path also depends on `general_ir.py` and all `native_src/src/*.rs`: unchanged.

## 2. Contract obligations → evidence (coverage reconciliation)

E = earlier audits' preserved raw evidence (file::check names, read as claims and re-counted from the JSON by
`count_prior_evidence.py` → `prior-evidence-recount.json`: scrutiny 853 assertions, surface 812). F = fresh evidence
from this run (§4). Every row has at least one F entry; the earlier audits are confirmation, not the basis.

| Obligation (contract / `validation-cde.md`) | E | F |
|---|---|---|
| NATIVE: CPU binary, executes variable inputs with Python unavailable | scrutiny core 525, surface pure 439 (`PATH=/nonexistent`) | §4.1 compile-checks 27 (Mach-O arm64, `otool -L` links only system SQLite/Security/CoreFoundation/libiconv/libSystem, no `libpython`, no `python`/`subprocess`/`Command::new` in generated source); 467 native invocations with `PATH=/nonexistent` |
| NATIVE: no launcher / precompute shortcut | surface `pure.rs`, scrutiny `core.rs` inspection | `build/*.rs` read: one `fn f_N` per source function with direct `ctx.spend`/`ctx.intrinsic`/match code; the only embedded JSON is the verified IR metadata handed to `cli::main_entry`; no evaluator, no string of results; outputs vary with every input (seeded 70-document index, 2**63-1 arithmetic, etc.) |
| NATIVE: source maps on values/collections/calls/errors | scrutiny core Unicode spans; surface pure | native diagnostics carry `primordial-source://<closure>/<module>.prm` plus scalar line/column/offset identical to the reference's (e.g. E_RECURSION at pure.prm 20:1 vs reference 21:1 — the reference reports the callee's declaration token, native the call-site span; both exact, both documented as span conventions; recorded in `commands.jsonl`) |
| NATIVE Needs: APP-INDEXER / APP-SERVICE / APP-WORKER | scrutiny apps 36 + followup, surface apps 55 | §4.2 apps-checks 128 + apps-checks-corrected 98, all three compiled apps, validator oracle written from `apps/README.md` |
| PARITY: overflow, Unicode, list bounds, nested matches, generics, modules, recovery | scrutiny core/followup, surface pure | §4.3 pure-checks 167 (incl. exact minimal fuel 51 agreeing on both engines, expanding generic recursion to depth 40, `U+1F702` vs `U+10000` ordering, `-7 / 3 = -2`, `-7 % 3 = -1`, `MIN / -1` → E_OVERFLOW) |
| PARITY: both journal replay directions | scrutiny durable/transport/apps, surface apps/durable/foreign | §4.2 inventory and worker native-first and reference-first (pause → other engine resumes → first engine replays the same receipt; exact `g_state`, `g_outbox`, `g_messages` rows); §4.4 model-call program; §4.5 Python and HTTP transports both directions |
| PARITY: uncertain replay / intent before invocation / no retry | scrutiny durable 64, surface durable 57 + foreign | §4.4 after_intent and after_response native process kills (exit 81/82): one intent row, zero outbox rows, E_EFFECT_UNCERTAIN on native, reference and native again, counts unchanged, `inspect` shows the pending intent; §4.5 dropped HTTP response and 302: exactly one request on the wire across three replays |
| PARITY: local publication + receipt atomic | scrutiny/surface before/after commit | §4.4 before_commit → 0 outbox rows then exactly 1 after completion; after_commit → 1 row and still exactly 1 after completion |
| PARITY: scoped admission, current grants on replay, identity | surface durable/foreign, scrutiny transport | §4.2 `other_key_denied` E_PERMISSION; §4.4 revoked `outbox.write` blocks native and reference replay, restored grant replays; changed input same run → E_RUN_MISMATCH with events unchanged; §4.5 revoked `foreign.call`, changed registry revision → E_RUN_MISMATCH |
| PARITY: corrupt ancestors | both | §4.4 edited artifact body → E_INTEGRITY on both engines, restored → replays |
| PARITY: state CAS / mailbox dedup, version, backpressure | surface mailbox/host races, scrutiny durable | §4.2 stale versions → E_VERSION_CONFLICT, duplicate identical evidence → same sequence, conflicting evidence → E_MESSAGE_CONFLICT, 5th message → E_BACKPRESSURE, FIFO consumption flags; separate-process CAS races: **E only** (surface `races.jsonl`, scrutiny host) — not re-run here, see Limits |
| PARITY: native dynamic effects without a Python broker (registry2); registry1 refusal before store; v1 default preserved; no journal rewrite | scrutiny transport 58, surface foreign 83 + http-confirm 11 | §4.5 foreign-checks 57: HTTP transport executed by the native binary with `PATH=/nonexistent`; exact raw path/query `/a/../b/%2F?q=%2f&q=2` on the wire; registry1 → native E_FOREIGN_VERSION with no store file; reference registry1 journal pauses, then v2 resume → E_RUN_MISMATCH on both engines with `g_intents` byte-identical |
| PARITY: invalid-input boundary (`native-input-boundaries.md`) | scrutiny followup, surface pure | §4.4 `NaN` → native E_INPUT with no store created, reference E_INPUT_TYPE; duplicate CLI keys last-wins on both; `null` envelope → E_INPUT (missing input) on both; §4.3 fuel 0/negative → E_BUDGET, `--depth-limit` 0/257/1000 → E_BUDGET |
| PARITY: finite host accounting (u64 saturation, direct API rejection, deadline) | scrutiny host 31 + final, surface host 23 | **E only** — not re-run here (needs the test-only host driver), see Limits |
| PARITY: children (terminal states, cancel, cleanup, budgets) | scrutiny durable/host, surface durable/closing | **E only**, see Limits |
| PARITY: v0.1 compatibility explicit | surface final `legacy_compile/verify/lifecycle`; scrutiny regression | **E only** plus `AGENTS.md`/`VALIDATION.md` statements; not re-run |
| IR: wrong operand types, invalid functions/control flow/fields/effects, source maps; annotations not trusted; checker executed independently | scrutiny ir 68, surface ir 25 | §4.7 ir-checks 50 (checker binary invoked directly with `PATH=/nonexistent`, and through public `verify`/`compile`) |
| IR: schema/depth bounds, builtin shadowing, visibility, exhaustiveness | both | §4.7: 2049/2048/100000-deep arrays, 129-deep type, 520-deep expression → E_IR_LIMIT; `list_len` shadowing → E_IR_SCOPE; `c::g` from `a` (imports only `b`) → E_IR_CALL; removed arm (surface) / forged arm (here) |
| IR: TCB published | — | `design/native.md` §"IR and trust boundaries" names compiler, checker, toolchain, OS/SQLite/TLS/provider/foreign boundary as trusted and states correspondence is unproved; `reports/native_r1.md` "Left Undone" 1 repeats it |
| Build concurrency retains requested identity; resources installable | scrutiny final, surface final | §4.6 two simultaneous public builds; §4.9 staging tamper; `importlib.resources` root used by the product (`native_backend.resource_root`) |

### 2.1 Classification of the 29 retained mismatches of the earlier audits

Read from the raw JSON (`prior-evidence-recount.json`), not from the reports. **None is a product defect; all are
validator oracle or fixture errors, 27 of them against documented behaviour, and every one has either corrective
evidence in its own lane or fresh confirmation here.**

| # | Lane :: check | Observed vs expected | Classification | Fresh confirmation here |
|---|---|---|---|---|
| 1-2 | scrutiny core :: `null-envelope/{native,reference}` | both engines completed with the default input, validator expected E_INPUT | oracle error; engines agree | `cli/null_envelope_is_missing_input/*`: for an entry **with** parameters `null` → E_INPUT on both |
| 3-4 | scrutiny durable :: `childterminal{False,True}` | `null` — the reference CLI has no child-grant flag | fixture error; reran through the host API in `host-results.json` | not re-run (children, see Limits) |
| 5-8 | scrutiny apps :: `{native,reference}/{jobstatus,published}` | `rejected` / `error:Invalid I64 text` for a space-separated sum | fixture error (README: comma-separated); both engines identical | `worker*/…/bad` payload `1,2 ,3` → `rejected`, outbox text exactly `error:Invalid I64 text` on both engines, both directions |
| 9 | scrutiny host :: `no-verifier` | E_RECONCILE_UNSUPPORTED vs E_RECEIPT_UNVERIFIED | code guess; fails closed either way | not re-run |
| 10-11 | surface pure :: `golden_20_{native,reference}` | validator believed U+1F702 < U+10000 | oracle error (code-point order) | `unicode/cmp/surrogate_order_trap/*` with Python-computed golden: both engines `[False, False, True, False, True, True]` |
| 12 | surface durable :: `file_denied` | E_SCOPE vs E_PERMISSION | code guess; E_SCOPE is registered in `diagnostic-codes.json` | not re-run |
| 13-14 | surface durable :: `child_cancelled`, `unjoined_cleanup` | E_CHILD_CONSUMED / E_CHILD_UNJOINED vs guesses | code guesses; both codes registered | not re-run |
| 15-22 | surface foreign :: `http{native,reference}{pause,resume,replay,receipt_once}` | E_EFFECT_UNCERTAIN because the validator's server omitted `Content-Type: application/json` | fixture error; the product correctly kept the sent request uncertain; corrected fixture passed 11 checks in that lane | §4.5 HTTP endpoint with the header: both directions complete, one receipt, exact path |
| 23 | surface host :: `child_authority_widen` | E_DELEGATION vs E_CAPABILITY_WIDEN (unregistered guess) | code guess | not re-run |
| 24, 27 | surface supplement/interaction :: `*receipt_identity` | E_RECEIPT_IDENTITY vs E_RECEIPT_MISMATCH / E_RECEIPT_REUSE | code guesses; identity is checked before reuse | not re-run |
| 25-26 | surface supplement :: `actual_symlink_escape_{native,reference}` | E_SCOPE vs E_PATH_ESCAPE (unregistered) | code guess; engines agree | not re-run |
| 28 | surface mailbox :: `backpressure` | E_BACKPRESSURE vs E_MAILBOX_FULL (unregistered) | code guess | `worker*/…/over_capacity` → E_BACKPRESSURE on both engines |
| 29 | surface mailbox :: `job_output0` | `error:Invalid I64 text` vs `error:invalid integer` | text guess | same exact text observed on both engines |

Audit of my own run: 4 of the 29 are the pattern I repeated once myself (code names from memory instead of the spec:
E_DIVISION/E_INDEX/E_FUEL/E_DEPTH — the spec says E_DIV_ZERO/E_BOUNDS/E_BUDGET/E_RECURSION, `SPEC-v1.md` 98-105).
Retained in `logs/pure-checks-run1-wrong-code-names.json`; corrected and re-run (§4.3). Three IR expectations were
likewise code guesses (`logs/ir_probe-run1-…log`); the checker rejected each mutation, with the code recorded (§4.7).

## 3. Fresh probes: files, counts, how to read them

Every subprocess is one line of `commands.jsonl` (1248 lines: argv with `~` for the home directory, whether `PATH` was
`/nonexistent`, rc, stdout, stderr, seconds). Each probe writes `<name>-checks.json` (name, actual, expected, pass).
`summary.json` (from `summarize.py`) tallies **637 checks, 4 not matching the validator's expectation**, all four
being F1. Probe scripts are reused from the first attempt where noted and were all re-run here; their first-run
logs that ended in validator bugs are kept under `logs/*-run1-*`.

| File | Checks | Not matching | What it exercises |
|---|---|---|---|
| `compile_apps.py` → `compile-checks.json`, `build/` | 27 | 0 | §4.1 |
| `apps_probe.py` → `apps-checks.json` | 128 | 0 | §4.2 |
| `apps_probe_corrected.py` → `apps-checks-corrected.json` | 98 | 0 | §4.2 |
| `pure_probe.py` → `pure-checks.json` | 167 | 1 (F1) | §4.3 |
| `depth_probe.py` → `depth-checks.json` | 14 | 3 (F1) | §4.3 |
| `build_durable_probe.py` → `build-durable-checks.json`, `inspect-after_*.json` | 74 | 0 | §4.4, §4.6 |
| `foreign_probe.py` → `foreign-checks.json`, `foreign-http-observations.json` | 57 | 0 | §4.5 |
| `ir_probe.py` → `ir-checks.json`, `ir-cases/` | 50 | 0 | §4.7 |
| `staging_probe.py` → `staging-checks.json` | 22 | 0 | §4.9 |
| lane test files (supporting, not basis) → `logs/lane-tests*.log` | 47 methods | 0 | §4.8 |

## 4. Fresh observations

### 4.1 Compile and inspect the three applications (`compile-checks.json`, `build/`)

Public CLI: `python3.11 -m primordial compile language/apps/<app>.prm --root language/apps --output
/private/tmp/native_continuation_r1/bin/<app> --emit-ir build/<app>.ir.json --emit-rust build/<app>.rs --json`.
All three: `status: compiled`, toolchain `rustc 1.99.1`, and the receipt's `binary_sha256`/`ir_sha256`/
`generated_source_sha256` equal my own SHA-256 of the files. Binary prefixes: indexer `7ff1c3fb…`, inventory
`1b89ca35…`, worker `74ee50d3…`; embedded runtime tree `4f1eb0ed…` (differs from the earlier audits'
`6bd38499…` because `Cargo.toml` gained metadata, §1.1). `file`: `Mach-O 64-bit executable arm64`. `otool -L`:
SystemConfiguration, libsqlite3, Security, CoreFoundation, libiconv, libSystem — no Python. `strings`: no line
mentioning python. Generated Rust (`build/indexer.rs`, 23 functions): direct `fn f_N(ctx,types,args,path,depth)` bodies
with `ctx.enter`/`ctx.spend` at the original spans and `ctx.intrinsic(...)` for builtins; no `python`, `subprocess`,
`Command::new`, `eval(`, `include_*`; dispatch by entry name; `main` hands the verified IR JSON to
`primordial_native::cli::main_entry`. Observed on the way: the compiler refuses to overwrite **any** of its three
outputs (`E_HOST_IO "Native output already exists"` when only the `--emit-*` files pre-existed;
`logs/compile_apps-emit-collision-refused.log`).

### 4.2 Run the applications natively with variable inputs and my own goldens (`apps-checks*.json`)

Indexer: oracle written from `apps/README.md` (ASCII separators, first-occurrence term order, document order, one
posting per term per document, edit semantics, error texts), run on 12 input families on native (`PATH=/nonexistent`)
and reference: the shipped fixture, Unicode/tab/VT/FF separators with `🜂`/`café`/`naïve`, empty everything,
whitespace-only query terms, delete-then-reinsert, delete-missing after a valid edit, empty ids on initial/upsert/
delete, duplicate initial ids, case/punctuation sensitivity, and a seeded 70-document corpus with 7 edits (`random.Random(20261027)`).
All 24 results equal the oracle; wrong field type and an extra top-level input → E_INPUT_TYPE / E_INPUT on both.

Inventory, both directions (`native-first` then `reference-first`, separate stores): Add 1000 → Reserve 999 →
Add 9223372036854775806 (stock exactly 2**63-1, version 3), each as pause / other-engine resume giving the computed
Snapshot / first-engine replay giving the identical Snapshot; `g_state` row `('9223372036854775807', 3)`; then
Add 1 → `integer overflow`, Reserve all → stock 0 version 4, Reserve -4 and Add 0 → `quantity must be positive`,
stale version → `version conflict`, `version` entry 4, changed input on an existing run id → E_RUN_MISMATCH,
`other` key → E_PERMISSION. Second store: Add 7 then six domain failures leave `('7', 1)` untouched; empty key and
negative version → `invalid request identity or version`.

Worker, both directions: jobs `sum "-0,5,-12,9223372036854775807,-9223372036854775807"` → `s🜂:-7`;
`count " über\tx\x0b🜂 \x0c y "` → `c:4`; `sum "1,2 ,3"` → rejected `error:Invalid I64 text`;
`sum "9223372036854775807,1"` → rejected `error:integer overflow`; enqueues alternate engines; unsupported op and a
newline payload are rejected before enqueue; 5th message → E_BACKPRESSURE (capacity 4); identical evidence
deduplicates to the original sequence, conflicting evidence → E_MESSAGE_CONFLICT, stale enqueue → E_VERSION_CONFLICT.
Each job: receive-pause on one engine, publish-pause on the other, receipt on the first, byte-identical replay on both;
`g_outbox` exactly the expected texts in order; `g_messages.consumed` flags; exactly one `mailbox_receive` event per job;
drained queue → `Err E_MAILBOX_EMPTY`; final mailbox version 8.

### 4.3 Pure-semantics parity on a validator-written two-module program (`pure-checks.json`, `depth-checks.json`)

`/private/tmp/native_continuation_r1/pure/{pure,helper}.prm` (source in `pure_probe.py`): checked arithmetic at all four
I64 edges (`MAX+1`, `MIN-1`, `MIN/-1`, `MIN%-1`, `-MIN` → E_OVERFLOW; `/0`, `%0` → E_DIV_ZERO; `-7/3=-2`, `-7%3=-1`,
`7/-3=-2`, `7%-3=1`; `-(2**31)*2**32 = MIN`), out-of-range/float/bool/unknown-variant/wrong-union inputs → E_INPUT_TYPE;
Unicode comparisons by code point and lengths in scalars (`ü` is 1, `🜂🜂 x` is 4); `xs[i]` → E_BOUNDS past end /
negative / empty, `list_get` → `Err "List index out of bounds"`, `||`/`&&` short-circuit hides or exposes E_BOUNDS;
`Outcome<Outcome<List<I64>>>` nested matches with list head/tail patterns; a recursive generic union across the
module boundary; **type-expanding generic recursion** `wrap<T>(xs, n) → wrap<List<T>>([xs], n-1)` to n=40; record
swap, missing/extra fields → E_INPUT_TYPE; `parse_i64` boundary texts with byte-identical `Err` text on both engines;
fuel: smallest fuel that completes `recurse(3)` is **51 on the reference, native completes at 51 and fails E_BUDGET at
50** exactly like the reference; fuel 0/-5 → E_BUDGET; unknown entry → E_ENTRY; malformed JSON / unknown flag → E_INPUT /
E_ARGUMENT; duplicate JSON keys last-wins on both. 166 of 167 checks agree; the one that does not is F1.

### 4.4 Durable model-call program: both directions, crash windows, recovery (`build-durable-checks.json`)

`dur.prm`: `remember → checkpoint → derive (model.call) → compact → recover → publish → checkpoint`, compiled natively.
Baseline: native pause, reference pause, native completes with the derived text, reference replays it; one intent, one
outbox row. **Uncertain-intent windows with the native binary**: `--fault-config {"phase":"after_intent"|"after_response",
"address":"entry:dur::main/dur:166:0","exit_code":81|82}` kills the native process at the derive address; afterwards
`g_intents` has 1 row and `g_outbox` 0; native, reference and native again each stop with **E_EFFECT_UNCERTAIN**, counts
unchanged; native `inspect --store … --run-id r` lists the pending intent with its identity envelope
(`inspect-after_intent.json`, `inspect-after_response.json`); a new run id in the same store pauses normally and the old
one stays uncertain; an unknown fault phase is E_CONFIG with no new events. **Publication windows**: `before_commit` →
0 outbox rows, `after_commit` → 1; in both cases the reference resumes with a pause and native completes with the
baseline text and **exactly one** publication and one model intent. Identity: changed input on the same run → E_RUN_MISMATCH,
`g_events` unchanged. Grants: removing `outbox.write` from the capabilities file blocks native **and** reference replay
with E_PERMISSION; restoring replays. Integrity: overwriting the root artifact body → E_INTEGRITY on both; restoring
replays. Input boundary: `{"text": NaN}` → native E_INPUT and **no store file**, reference E_INPUT_TYPE. Without
`--store` the durable program reports E_HOST_REQUIRED.

### 4.5 Foreign transports under registry2, both directions (`foreign-checks.json`)

Registry2 entries for an explicitly registered external Python endpoint and a loopback HTTP endpoint run by the probe
(`Content-Type: application/json`). `foreign.prm` calls `foreign_transform(text)` then checkpoints; compiled with
`--foreign-registry`. For each transport and each direction: pause, other-engine resume `echo:é🜂 validator`, first-engine
replay, one intent, one receipt; revoked `foreign.call` → E_PERMISSION; changed `revision` → E_RUN_MISMATCH; intent count
unchanged. The HTTP server saw exactly `/a/../b/%2F?q=%2f&q=2` twice (once per direction) — raw path, no normalisation,
no re-request on replay — and the native binary made its request with `PATH=/nonexistent`, so no Python broker was
involved. Registry1: native → E_FOREIGN_VERSION and the store file is never created; the reference accepts registry1 and
pauses; switching that journal to registry2 → E_RUN_MISMATCH on both engines with `g_intents` byte-identical before and
after. Dropped response and 302 redirect: E_EFFECT_UNCERTAIN on native, then reference, then native, with exactly one
request on the wire in total, `/forbidden` never requested, one intent row. A program calling a name absent from the
registry fails at compile (`E_CALL`) and no binary is written.

### 4.6 One concurrent two-binary build (`build-durable-checks.json`, `build/…`)

Two `primordial compile` processes started simultaneously for `alpha.prm` (`n*3+1`) and `beta.prm`
(`text_concat("beta:", i64_text(n-1000))`): both `compiled`, distinct closure hashes and distinct binary hashes, each
receipt hash equal to the file's hash, `alpha(14)=43`, `beta(14)="beta:-986"` under `PATH=/nonexistent`; sequential
rebuilds reproduce the same binary and IR hashes as the concurrent builds; existing output and a missing parent
directory are refused with E_HOST_IO. This exercised the post-snapshot shared staging directory (§1.1).

### 4.7 IR checker against forged claims and malformed input (`ir-checks.json`, `ir-cases/`)

Checker: `/private/tmp/primordial-native-readiness/target/debug/primordial-native-checker`, built by the product's own
`checker_binary()` during the first compile and run here directly on files and on stdin, `PATH=/nonexistent`. Base IR:
the indexer IR the compiler emitted (`build/indexer.ir.json`, accepted, closure hash equal to the compile receipt's).
Rejected with the code shown (exact message in `commands.jsonl`): literal `false` claimed I64, binary result claimed
I64, call result claimed Text, field projection claimed I64, declaration result forged, parameter type forged, generic
instantiation of `list_concat` forged, name claim forged, record constructor type claimed `Document`, Bool operand to `-`
→ **E_IR_TYPE**; match arm renamed `Upsert→Delete` → E_IR_TYPE on the arm body (binding typed by the real payload);
union member payload removed → E_IR_SCHEMA "Union member shape"; resolution of a private function to the intrinsic
`text_len` → **E_IR_CALL**; resolution to an imported function with incompatible arguments → E_IR_TYPE; undeclared
`remember` effect in a pure task → **E_IR_EFFECT**; span offset past source / unknown module / line-column mismatch →
**E_IR_SPAN**; closure hash forged, module source edited with hash kept → **E_IR_HASH**; `semantics`/`format` bumped →
**E_IR_VERSION**; duplicate declaration, `list_len` shadowed → **E_IR_SCOPE**; unknown top-level field → **E_IR_SCHEMA**;
`kind: "syscall"` → **E_IR_OPCODE**; 129-deep type and 520-deep expression → **E_IR_LIMIT**. Framing: 2049-deep and
2048-deep arrays, 100000-deep arrays (no stack overflow, bounded verdict), duplicate keys, `NaN`, `"\udc00"`, empty
input, `[]` → E_IR_SCHEMA. Visibility on a fresh three-module program `a→b→c`: valid IR accepted; `a` calling `c::g`
directly → E_IR_CALL; call to a nonexistent `a::gone` → E_IR_CALL. Public surface: `check`/`compile` of a source whose
annotation lies (`let x: Text = 5`) → E_TYPE and no binary; `verify` accepts the emitted IR and rejects the forged copy
with E_IR_TYPE. Canonical codec: all 34 `ops/decisions/canonical-codec-vectors.json` positives match the checker's
`--canonical` bytes and SHA-256 **and** my independent `json.dumps(sort_keys, ensure_ascii, compact)` + `hashlib`.

### 4.8 Lane test files (supporting evidence only)

`logs/lane-tests.log`, `logs/lane-tests-transport-integration-rerun.log`, `PRIMORDIAL_CARGO_TARGET_DIR` set, Python 3.11:
`test_native_general_ir` 7 OK, `test_native_execution` 9 OK, `test_native_build` 3 OK, `test_native_applications` 3 OK,
`test_native_durable` 16 OK, `test_native_transport` 7 OK, `test_native_transport_integration` 2 OK (the first
invocation of that file by module name failed to import its sibling module — my invocation, re-run with `discover -p`).
The full suite was not run (integrator's job).

### 4.9 Adversarial: tamper the post-snapshot build staging (`staging-checks.json`)

The staged runtime copy `<target>/program-build/native_src` is what the generated program now links against. Appending to
its `src/lib.rs` → next build refreshes the copy (hash equal to the installed resources) and produces the **same binary
hash** as before; corrupting its `Cargo.lock` checksum → same; replacing the staged program `Cargo.toml` with a
dependency on `/nonexistent` → rewritten, same binary; a planted non-Rust file in the staged copy persists (the hash
covers `.rs`, `Cargo.toml`, `Cargo.lock`) and does not change the binary. All five binaries run `n=-5 → -14` with
`PATH=/nonexistent`. No checkout path, home path or `.cargo/registry` path is embedded; `/rustc/<commit>` (78 strings)
and `/opt/homebrew/Cellar` (38) remain, the documented toolchain limit.

## 5. Findings

**F1 — Reference evaluator's recursion depth is host-stack bound below the language limit (disclosed; recorded as a
defect of the reference/documentation, not of native).** `depth_probe.py` bisected the smallest failing `n` for
`recurse(n) → count(n)` (one language frame per level): **native 256** (`E_RECURSION "Function recursion limit
exceeded"`, exactly the SPEC's depth 256); **reference on Python 3.11: 123** with the message
`"Host stack bound reached before language recursion limit"` (`evaluator.py:159` maps `RecursionError`); on Python 3.15.1
the reference completes 123 but fails 200 with the same message. Programs recursing 123–255 deep therefore complete
natively and fail on the reference with the language's `E_RECURSION` code. The receipt (`reports/native_r1.md`, Left
Undone 5) discloses this; `SPEC-v1.md` 98 and `VALIDATION.md` do not. Native honours the versioned semantics; the
reference, which is the parity oracle, does not on this host, and `--depth-limit` exists only on the native CLI.
Severity medium for the reference as an oracle; product change required to close (raise the host recursion limit or
make the host-bound outcome a distinct code, and state the limit in SPEC/VALIDATION). This is why PARITY carries a
recorded deviation rather than failing: the deviation is disclosed, explicit in the diagnostic message, and on the
reference side.

**F2 — The native checker's `E_IR_*` codes are not registered.** `design/editor/diagnostic-codes.json` ("Codes are
stable") lists a single `E_IR`; the checker and the public `verify`/`compile` commands emit `E_IR_TYPE`, `E_IR_CALL`,
`E_IR_EFFECT`, `E_IR_SPAN`, `E_IR_HASH`, `E_IR_VERSION`, `E_IR_SCOPE`, `E_IR_SCHEMA`, `E_IR_OPCODE`, `E_IR_LIMIT`,
`E_IR_MATCH`, `E_IR_EXHAUSTIVE`, `E_IR_FIELDS` (all observed here or in the earlier audits), which appear only in
`verify.rs` and `test_native_general_ir.py`. Low severity, documentation/registry; product (design file) change required.

**F3 — Shared build cache and pinned Lean were absent at start (environmental, not a product defect).** The reboot
emptied `/private/tmp`. Native rebuilt offline from `~/.cargo/registry` in about a minute; proof lanes will find no Lean
until it is re-provisioned. Recorded so nobody attributes the missing directories to a lane deleting them.

Not defects, noted: the reference CLI has no `--depth-limit` (the native CLI does); the `compile` refusal on pre-existing
`--emit-*` files is stricter than its message suggests ("Native output already exists" also covers IR/Rust emit paths).

## 6. Verdict reasoning

VAL-C-NATIVE PASS: the contract's evidence clause (build, run with Python unavailable and multiple inputs, inspect binary
and generated source for shortcuts) is met in full by fresh evidence on a compiler the earlier audits never used, and
the three Needs are exercised through the compiled applications themselves with validator goldens.

VAL-C-PARITY PASS with F1 recorded: every obligation row has fresh agreeing evidence except children, separate-process
CAS/budget races, finite host-accounting APIs and the v0.1 legacy lifecycle, which rest on the earlier audits' preserved
raw observations (scrutiny durable/host/final, surface host/races/closing/final — re-counted, mismatches classified
above, none a product defect). The one observed divergence is on the reference side, disclosed in the receipt and in
the diagnostic message, so it is not an undisclosed scope reduction; it is recorded as F1 for the owner to close.

VAL-C-IR-VALIDATION PASS with F2 recorded: validity is derived by the independently compiled checker from the
representation (forged claims of every node kind tried were rejected on the derived type, not on the claim), the
corpus covers operand types, functions/visibility, fields, effects, control/pattern shape, source maps, schema and
depth bounds, the checker was executed directly and via the public CLI, and the TCB is published. The unregistered
codes are a registry gap, not a validation gap.

## 7. Limits

- Not re-run here, resting on the earlier audits' raw evidence: separate-process state-CAS and call/output-budget
  races, direct host-API counter/deadline rejections (test-only host driver), structured children (terminal states,
  cancel/consume/unjoined, cleanup, shared budgets), Rust and MCP transports (Python and HTTP were re-run), v0.1
  legacy lifecycle, deep-container/precision corpora. The lane's test files cover these and passed (§4.8) but tests
  are the implementer's claims.
- Finite tests on three applications and a few hundred validator inputs are not whole-language correctness;
  source→IR and IR→Rust correspondence remain unproved; checker, compiler, rustc 1.99.1, OS/SQLite/TLS and host files
  are trusted as `design/native.md` states.
- Platform is macOS arm64 only; one toolchain; binary identity across toolchains is out of scope (reproducibility
  lane). Build concurrency was two processes once; staging tamper was five cases.
- No live provider, no paid API, no network beyond loopback; synthetic verifier reconciliation was not re-run.
- Evidence of “Python unavailable” is `PATH=/nonexistent` for the native process, not an interpreter-free host.
- The reference engine itself is a parity oracle with a disclosed host limit (F1); I did not measure it beyond the
  one recursion shape on 3.11 and four points on 3.15.
- `/private/tmp/native_continuation_r1/` (binaries, stores, 66 MB) is ephemeral; scripts, raw command log, check
  files, IR, generated Rust and receipts in this directory are the durable record.

## 8. Shared record snippets

**For `language/VALIDATION.md`:**
> 2026-10-27 — Independent native validation, lane `native_continuation_r1` (second machine, rustc 1.99.1, Python
> 3.11.17): VAL-C-NATIVE **PASS**, VAL-C-PARITY **PASS** with one recorded reference-side deviation, VAL-C-IR-VALIDATION
> **PASS**. 637 fresh checks (467 native invocations with `PATH=/nonexistent`, 1248 logged commands), three compiled
> applications with validator goldens in both journal directions, uncertain-intent and publication crash windows,
> registry1/2 identity, Python/HTTP transports, 50 IR mutations, one concurrent two-binary build, build-staging tamper.
> The 29 retained mismatches of the interrupted `native_scrutiny`/`native_surface` audits are classified as validator
> oracle/fixture errors; none is a product defect. Findings: reference recursion depth is host-stack bound (123 on
> Python 3.11) below the language bound 256 that native honours — disclosed in `reports/native_r1.md` but not in
> SPEC/VALIDATION; `E_IR_*` checker codes are unregistered in `design/editor/diagnostic-codes.json`.
> Report: `language/validation/native_continuation_r1/report.md`.

**For `language/REMEMBRANCE.md`:**
> The native gate's independent audits, interrupted on the first machine, were finished on the second with a newer
> compiler: native passes; the one divergence found sits in the reference evaluator's host stack, not in the compiled
> code. The shared `/private/tmp` caches do not survive a reboot — the first compile after one rebuilds the Cargo
> target from the registry in about a minute, but Lean must be re-provisioned by hand.

**For `BUGS_AND_ITERATIONS.md`:**
> Reference `evaluate` reports `E_RECURSION "Host stack bound reached…"` at depth ~123 on Python 3.11 (native: 256 per
> SPEC); decide between raising the host recursion limit, a distinct diagnostic code, or stating the limit in SPEC-v1.
> Register `E_IR_TYPE … E_IR_LIMIT` in `design/editor/diagnostic-codes.json`.

## 9. File index

`report.md` (this), `summary.json`, `commands.jsonl`, `*-checks.json`, probes `compile_apps.py apps_probe.py
apps_probe_corrected.py pure_probe.py depth_probe.py build_durable_probe.py foreign_probe.py ir_probe.py staging_probe.py`
with `common.py`, `snapshot_compare.py snapshot-compare.json`, `count_prior_evidence.py prior-evidence-recount.json`,
`diff-*.patch`, `build/` (IR, generated Rust, compile receipts, binary inspections for indexer/inventory/worker/pure/
dur/foreign), `ir-cases/` (every mutated IR), `inspect-after_*.json`, `artifact-columns.json`, `foreign-http-observations.json`,
`logs/` (environment, every probe's stdout including retained first runs that ended in validator bugs, lane tests),
`first-attempt/` (interrupted attempt, not cited).
