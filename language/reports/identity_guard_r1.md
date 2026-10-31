# identity_guard r1: a content-based guard against stale published benchmark identities

Lane `identity_guard`, Primordial night round 4 phase A, 2026-10-31, on HEAD `de4712b`
(branch `claude/primordial-language-continue`). Implementer. No commit made; the integrator commits.

## Verdict

Delivered: `tests/test_benchmark_identity.py` (7 tests) fails whenever the identities recorded in
`benchmarks/report.json` differ from what the current tree would build, naming the stale file set,
each published/tree pair and the republish command. At HEAD it passes: 6 ok, 1 skipped on Python
3.11.17 and on 3.15.2 (`reports/identity_guard_r1/head-py3.11.17.log`, `head-py3.15.2.log`). Four red
demonstrations on a scratch copy of the tree each fail with the intended message and go green on
revert (`reports/identity_guard_r1/demo{1,2,3,4}-{red,green}.log`). `run.py` records one new key,
`candidates.primordial.native_backend_sha256`; nothing else it writes changed. Rule paragraph added to
`design/benchmarks.md` ("Stale-identity guard").

## Problem (from VALIDATION.md and plan.md)

Five times across rounds 2 and 3 a lane edited `primordial/native_src/` or `primordial/native_backend.py`
after the protocol run that published `benchmarks/report.json`/`report.md`, so the report described binaries
no longer buildable from the tree (`VALIDATION.md` "Open defects after round 3", lines 592–596 at HEAD;
`plan.md` line 240 proposes an mtime check). Mtimes do not survive clones and checkouts, so the guard here is
content-based.

## What the report records and how the tree is recomputed

Found by walking `benchmarks/report.json` (`report.py:461` writes the run record with `sort_keys=True`;
`run.py:647` `record()` passes `self.candidates` through unchanged) and reading
`native_backend.compile_program` (`native_backend.py:534–611`), whose receipt `run.py:496–508` copies into
the report.

| key path in `benchmarks/report.json` | written by | recomputed in the test from |
|---|---|---|
| `candidates.primordial.runtime_sources_sha256` | `run.py:507` from the receipt's `runtime_sources_sha256` (`native_backend.py:608`, `runtime_hash(root)` at `:429`: Cargo.toml, Cargo.lock, every `.rs`, `STAGING_IGNORE` dirs skipped) | `native_backend.runtime_hash(language/primordial/native_src)` |
| `candidates.primordial.workloads.<family>.source_sha256` | `run.py:481` | sha256 of `benchmarks/workloads/<family>.prm` |
| `…workloads.<family>.{entry_path, closure_hash, ir_sha256, generated_source_sha256}` | `run.py:502–504` from the receipt (`native_backend.py:603–607`) | `general.load` → `general_ir.encode` → `native_backend.Emitter(ir, entry_path).emit()`, with `lockfile.resolve_root` giving the entry path exactly as `__main__.py:139` does |
| `…workloads.<family>.receipts.<timed_root>.{release_profile, rustflags_channel}` | full receipt kept at `run.py:495` (`native_backend.py:610`) | `native_backend.RELEASE_PROFILE`, `RUSTFLAGS_CHANNEL` |
| `candidates.rust.{cargo_toml_sha256, cargo_lock_sha256, source_sha256[<path>]}` | `run.py:428–430` | `benchmarks/baseline/{Cargo.toml, Cargo.lock, src/**/*.rs}`, file set included |
| `candidates.primordial.identity_agrees`, `…workloads.<family>.{identity_agrees, binary_sha256_by_root}` | `run.py:511–521` | must agree; a disagreeing run is never the published one |
| `candidates.primordial.native_backend_sha256` (**new**) | `run.py` `compile_primordial`, `sha256_file(LANGUAGE / "primordial" / "native_backend.py")` | sha256 of `primordial/native_backend.py` |
| `report.md` | `report.py:314, 322` | must contain the runtime hash and every workload `binary_sha256` of `report.json` |

The regeneration step costs 0.02 s for the four workloads (probe in-session) and needs no Cargo; the
IR and generated source matched the published report for all four families (`entry_path`, `ir_sha256`,
`generated_source_sha256`, `closure_hash`, `source_sha256` all equal) before the test was written.

### The emitter-identity gap and how it is closed

The recorded identities cover the emitter's *output* (`generated_source_sha256`) and the build settings
that reach the receipt (`release_profile`, `rustflags_channel`), but not `native_backend.py` itself: the
staging manifest template (`native_backend.py:567`), the Cargo argument list (`:574–575`), `BUILD_CONFIG`
(`:45`) and the remap table (`:444`) change binaries without changing any recorded hash. The smallest sound
change is in `run.py`, not `native_backend.py`: one key, `candidates.primordial.native_backend_sha256`, the
sha256 of the module's bytes, computed from the checkout (`LANGUAGE`; the timed root is a `copytree` of it,
so the bytes are equal). Every other key the report writes is untouched. Diff at HEAD:

```
@@ -455,7 +455,10 @@ class Harness:
                      "compile_command": "python -m primordial compile benchmarks/workloads/<family>.prm --json --output <bin>",
-                     "cargo_target_dir": tilde(self.target_dir), "workloads": {}})
+                     "cargo_target_dir": tilde(self.target_dir), "workloads": {},
+                     # Content identity of the emitter and build-settings module, beside the runtime crate hash the
+                     # compile receipt reports; tests/test_benchmark_identity.py compares both against the tree.
+                     "native_backend_sha256": sha256_file(LANGUAGE / "primordial" / "native_backend.py")})
```

No `native_backend.py` change is needed or proposed, so nothing is left for the integrator's apply step on
that side. What *is* left: the published report at HEAD predates the key, so
`test_native_backend_module_matches_published_identity` skips with the message "report predates
candidates.primordial.native_backend_sha256; the next republish records it". The first `--publish` with this
`run.py` (the arena lane's, in the Apply phase, if it runs after this `run.py` lands) turns that skip into a
live comparison; the test reads the value from the report, never from a constant, so a republished report
passes as long as the tree it describes is the tree committed.

## Before / after

| | before (HEAD `de4712b`) | after |
|---|---|---|
| guard | none; validators found the stale report by hand five times | `tests/test_benchmark_identity.py`, 7 tests, in the discovered suite |
| what an edit to `native_src/*.rs`, `Cargo.{toml,lock}` does | nothing until a validator compares | fails `test_runtime_crate_matches_published_identity` naming the set and the command |
| an emitter change in `native_backend.py` | nothing | fails `test_workload_ir_and_generated_rust_match_published_identity` (four `generated_source_sha256` rows) |
| a frontend/IR change, a workload edit | nothing | same test, `ir_sha256`/`closure_hash`/`source_sha256` rows |
| a comment-only or build-argument edit to `native_backend.py` | nothing | fails `test_native_backend_module_matches_published_identity` once the report carries the key; skipped with a message until then |
| a baseline edit | nothing | fails `test_rust_baselines_match_published_identity` |
| `report.md` from another run than `report.json` | nothing | fails `test_report_markdown_is_from_the_same_run` |
| `report.json` keys | as published 2026-10-29 | one key added on the next publish; all others byte-identical |

## Red demonstrations (scratch copy `/private/tmp/identity_guard/tree/language/`, never the product tree)

The copy was made with rsync excluding `__pycache__`, `target`, `reports`, `validation`, `out`,
`live-trials`; the test was run with `PYTHONPATH` pointing at the copy so that `LANGUAGE` resolves there.

1. `printf '\n// …\n' >> primordial/native_src/src/cli.rs` → `FAILED (failures=1, skipped=1)`, message
   "Stale file set: language/primordial/native_src/{Cargo.toml,Cargo.lock,src/**/*.rs}",
   `runtime_sources_sha256: published 8a6d503e…, tree f0ea3a23…`, then the republish command
   (`demo1-red.log`). Reverted → `OK (skipped=1)` (`demo1-green.log`).
2. Emitter change (`'#![allow(unused_variables,unused_mut)]'` → `… // identity_guard` in `native_backend.py`)
   → fails with four rows, one `generated_source_sha256` per family (`demo2-red.log`); reverted → OK.
3. The report given the key `run.py` now writes (`native_backend_sha256` injected into the scratch
   `report.json` from the scratch module's bytes) → `OK`, 7 ok, no skip (`demo3-green-with-key.log`).
   A comment-only line appended to `native_backend.py` (emitter output unchanged, so demo 2's test stays
   green) → fails `test_native_backend_module_matches_published_identity`, `published 66dd3b13…, tree
   b0f754b9…` (`demo3-red.log`); reverted → OK (`demo3-green.log`).
4. Comment into `benchmarks/baseline/src/common.rs` → fails naming `candidates.rust.source_sha256[src/common.rs]`
   (`demo4-red.log`); reverted → OK.

After the reverts `cmp` found `cli.rs`, `native_backend.py`, `common.rs` and `report.json` in the scratch
copy byte-equal to the product tree.

## Verification

- `PYTHONPATH=language ~/.local/bin/python3.11 -m unittest language/tests/test_benchmark_identity.py -v`:
  `Ran 7 tests`, `OK (skipped=1)`; the same with `./.venv/bin/python` (3.15.2): `Ran 7 tests`, `OK (skipped=1)`.
- `tests/test_benchmarks.py` after the `run.py` edit: 29/29 on 3.11.17 (1.34 s) and 29/29 on 3.15.2 (1.35 s);
  `py_compile language/benchmarks/run.py` clean.
- a grep for home-directory paths over the new test, the design section and `run.py`: empty; the evidence logs carry
  only `/private/tmp/identity_guard/…` paths.

## Not done, and limits

- **No protocol run.** The new key is exercised only by the injected-key demonstration, not by a live
  `run.py --publish` (which builds with Cargo in the shared target that the arena lane owns this round).
  That `run.py` still produces a complete report with the key is therefore [unverified] by execution; the
  edit is one dictionary entry using the module's own `sha256_file`, and `test_benchmarks` imports and
  exercises the module.
- The guard cannot see a change that leaves every recorded hash equal: the Rust toolchain
  (`candidates.primordial.toolchain` is recorded but not compared, so the suite stays green on a machine
  with another `rustc`), the Cargo registry contents behind `Cargo.lock`, `benchmarks/goldens.py` and the
  generated inputs (`cases[].input_sha256`, already pinned for determinism by `test_benchmarks`),
  `workloads/capabilities.json`, `run.py`/`report.py` themselves, and the host. It says the report is
  consistent with the tree, not that the timings are current or were taken on a quiet machine.
- `report.md` is checked by substring (runtime hash and four binary hashes), not re-rendered.
- The failure message names the file *set* for the runtime crate; the report stores only the aggregate
  `runtime_sources_sha256`, so the exact `.rs` file is not named (git shows it).
- `plan.md` line 240 (the open checkbox) and `VALIDATION.md` were not edited: the brief restricts this lane
  to the test, `run.py`, the protocol document and this receipt; the integrator closes the item.
- Scratch used: 31 MiB under `/private/tmp/identity_guard/` (tree copy 17 MiB plus evidence); disk free
  stayed at 11 GiB.
- Ledger: one deliveries row appended to `~/.claude/data/ledger-pending.jsonl` (the mini does not resolve):
  queued, not recorded.

## Files

- new `language/tests/test_benchmark_identity.py`
- edited `language/benchmarks/run.py` (one key, diff above)
- edited `language/design/benchmarks.md` (section "Stale-identity guard (2026-10-31, lane `identity_guard`)")
- new `language/reports/identity_guard_r1.md` (this receipt) and `language/reports/identity_guard_r1/`
  (11 logs: HEAD runs on both interpreters, four red/green demonstrations)
