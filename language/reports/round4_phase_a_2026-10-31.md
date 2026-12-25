# Night round 4, phase A: integration receipt (2026-10-31)

Owner launch ("Launch phase A", 2026-10-31), run as one workflow of six agents (five lanes in parallel, one
serial tail), 40 minutes, on `claude/primordial-language-continue` at `de4712b`. Integrator: Claude, solo,
afterwards. **Not independently validated** except where a lane below is itself a validator. Phase B (the
owner-decision items) has not started.

| Lane | Kind | Verdict / result | Report |
|---|---|---|---|
| docs_revalidation_r3 (VAL-F-DOCS) | independent validator | **PASS**: seven first-use steps from the public documents alone, wheel built and installed, all eight r2 lows closed and re-verified with the validator's own inputs (lows 1 and 3 on a binary compiled in the session). Four new lows, none blocking (below). `tests/test_docs.py` would have caught none of them | `validation/docs_revalidation_r3/report.md`, `transcript.md` |
| simplicity_revalidation_r3 (VAL-X-SIMPLICITY) | independent validator | **PASS**: P1 closed (r2 source + 24 fresh comment placements, 25/25; 20 r2 bracket forms and 8 documented sources canonical); P2 closed (32 tampered-`bytes` documents, same code and message on both engines, only the disclosed beyond-u64 class differs); surface unchanged vs r2 (flags byte-identical, 154 codes, 0 unregistered); repair commit touched exactly its 16 files. New low Q1 and observation O4 (below) | `validation/simplicity_revalidation_r3/report.md` |
| identity_guard | implementer | Delivered: `tests/test_benchmark_identity.py` (7 tests, no Cargo) compares the tree's runtime, workload, Cargo and emitter identities with `benchmarks/report.json` and names the stale set and the republish command; `run.py` records one new key `candidates.primordial.native_backend_sha256`; four red/green demonstrations on a scratch copy; rule paragraph in `design/benchmarks.md`. 7 OK after the republish | `reports/identity_guard_r1.md`, `reports/identity_guard_r1/` |
| lock_corpus (S13) | implementer | Delivered: 22 numbered lock integrity checks in one list (`design/lockfile.md` "Integrity checks, one list") and `tests/test_lock_corpus.py` (24 tests, 82 document runs through both engines). Found F1 (medium, reference traceback), F2, F3 (below), held as `expectedFailure` rows | `reports/lock_corpus_r1.md`, `reports/lock_corpus_r1/` |
| arena_r1 (performance iteration 2, item 1) | implementer, scratch copy with its own Cargo target | Pooled list buffers (`value.rs` `ListValue` over a bounded per-thread pool, `ListBuilder` at three intrinsic sites in `execution.rs`; 196-line patch; no emitter, Cargo, profile, IR, diagnostic or test change). Micro-harness: text −10 to −11 %, lists-100k −8 % full-process CPU outside the noise band, ints inside it; allocations −45 % (text) / −80 % (lists); 66/66 byte-identical outputs, diagnostics and journal rows; twelve native test files 125 OK in the copy. recommend_apply true | `reports/arena_r1.md`, `reports/arena_r1/arena.patch`, `measurements/` |
| apply_and_publish | serial tail | Patch applied to the product tree; the twelve files 125 OK on 3.11; protocol rerun with `--fresh-root-targets --publish` LAST (08:22–08:30 local): compute geomean **4.197x [4.144, 4.246] → 4.038x [4.012, 4.064]** (intervals disjoint), measured-kernel 26.12x → 24.16x [23.76, 24.59] (disjoint), durable 2.258x → 2.282x [2.267, 2.298] (overlap, moved with its baselines); 30/30 valid, 0 failed; identity agrees across the checkout and two fresh roots; runtime sources `8a6d503e…` → `5f69e2e4…`, `native_backend_sha256` now recorded; nothing native newer than the publish; `test_benchmark_identity` 7 OK. **Not a quiet machine**: 1-minute loads 2.6–6.9 during the run (WindowServer and the Claude app busy); the quiet-machine item stays open | `reports/arena_r1/apply.md`, `protocol-run/`, `protocol-load-*.txt` |

## New findings this round and what happened to each

| Id | Severity | Where | Finding | Status |
|---|---|---|---|---|
| DOCS-R3-1 | low (doc) | README compile section, SPEC-v1 lock paragraph | Both quote only `E_LOCK_MISMATCH "Closure hash differs from lock"`; a dropped module entry prints `"Closure differs from lock; unlocked: […], unused: []"` on both engines | open (docs lane's repair rounds are spent; one-clause fix in the report) |
| DOCS-R3-2 | low (doc) | SPEC-v1 lock paragraph | "one exception" misses a lock entry for a module outside the closure: `E_LOCK_MISSING` (reference disk check) vs `E_LOCK_MISMATCH` (binary set statement) | open, same |
| DOCS-R3-3 | low, product_defect | SPEC-v1 "one spelling", `apps/inventory.prm:4` | A zero-field constructor may be declared `Read` or `Read()`; both check, both pass `fmt --check`, patterns and construction need `Read()` | open: owner picks the spelling (fmt normalisation is a product change) |
| DOCS-R3-4 | low (doc) | README install section | "only a PEP 517 front end enforces" holds with build isolation only | open, same as 1 |
| Q1 | low | `lock.rs:14-17`, `design/lockfile.md`, tests | Three reference-only disk statements (symlink escape `E_LOCK_ESCAPE`, not-a-file `E_LOCK_MISSING`, inode collision `E_LOCK_COLLISION`) run through to `complete` on a binary while the records call the absent phantom "the one statement" | open: same class as r2 P2; owner weighs |
| O4 | observation | `lock.rs`, `lockfile.py` | A 4000-digit `bytes` is a third message in the disclosed beyond-u64 class | open |
| F1 | medium | `lockfile.py` (was :119) | `entry` as a list or object reached `document['entry'] not in modules` as a TypeError traceback, no diagnostic; the binary said "not listed" | **closed by the integrator**: `isinstance(document['entry'], str)` guard, same message as the binary; the corpus test flipped from `expectedFailure` to a passing row (`test_lock_corpus` 24 OK, expected failures 2) |
| F2 | low | `lockfile.py` (`json.loads`) | Python's json accepts NaN/Infinity, lone surrogates and nesting past 128 that serde refuses; a hand-edited lock runs on the reference and is `E_LOCK_INVALID` on the binary; depth 985 on 3.11 is a RecursionError in `canonical()` | open: reference-side diff in the lane receipt; the depth bound is an owner call; held by `expectedFailure` |
| F3 | low | `lock.rs:51-59` | `python_list` single-quotes every name; Python's repr double-quotes a name containing `'`, so the set statement differs for a hand-written lock naming `a'b` | open: two-line native diff in the receipt; a native edit re-stales identities, so it waits for the next republish; held by `expectedFailure` |
| L18 | info | `design/lockfile.md` check 18 | `E_LOCK_MISSING "… is not a file"` has no test row | open |
| IG-1, IG-2 | low | `benchmarks/report.json`, `run.py` | the new emitter key predated the publish; not exercised live | **closed** by the apply lane's publish (key recorded, 7/7 OK) |
| Loader | low | `tests/test_native_transport_integration.py:13` | `import test_native_transport` by bare name failed under `-m unittest language.tests.<module>` (fine under discover) | **closed by the integrator**: the test's own directory is put on `sys.path` first |

## Integrator's own changes after the lanes

`language/primordial/lockfile.py` (F1 guard), `language/tests/test_lock_corpus.py` (F1 row no longer an expected failure),
`language/tests/test_native_transport_integration.py` (loader path). No `native_src`, emitter, Cargo or benchmark file
changed after the publish (`find … -newer benchmarks/report.json` empty; `test_benchmark_identity` in the suite).

## Suites

| Interpreter | Result | Time | Log |
|---|---|---|---|
| Python 3.11.17 (`~/.local/bin/python3.11`) | 430 tests, 427 passed, 1 skipped (`test_provider_live`), 2 expected failures (`test_lock_corpus` F2, F3), 0 failures | 258 s | `round4_phase_a_2026-10-31/suite-py3.11.17.log` |
| Python 3.15.2 (`.venv`) | 430 tests, 427 passed, 1 skipped, 2 expected failures, 0 failures | 450 s | `round4_phase_a_2026-10-31/suite-py3.15.2.log` |

399 at `de4712b` → 430: `test_benchmark_identity` (7) and `test_lock_corpus` (24). Serial, 08:35–08:47 local, Rust and the pinned Lean present, on the final tree (after the F1 and loader fixes), first run on each interpreter green.

## Limits

The arena change and the apply step are the implementers' and the integrator's claims; the next bench scrutiny
(VAL-C-PARITY / VAL-C-BENCH) validates them. Both validators ran on `de4712b` before any lane edited the tree; the
lock corpus and the design list are implementer claims. The machine was never quiet (loads 2.2–6.9). Lean was used
by the docs lane only. The Mac mini ledger did not resolve; the lanes appended 13 rows and the integrator 3 more to
`~/.claude/data/ledger-pending.jsonl` ("queued, not recorded"). Phase B is untouched.
