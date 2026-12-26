# Primordial v1.4

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25647372.svg)](https://doi.org/10.5281/zenodo.25647372)
[![Lean 4.37.1](https://img.shields.io/badge/Lean_4.37.1-27_Theorems_%C2%B7_0_sorry-0F766E.svg)](language/proofs/check.py)
[![Tests](https://img.shields.io/badge/Tests-49_Suites_%C2%B7_551_PASS-0F766E.svg)](language/tests/)
[![Rust AOT](https://img.shields.io/badge/Rust_AOT-3%2F3_Bit--Identical-163A6C.svg)](language/benchmarks/report.json)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)
[![Commercial License](https://img.shields.io/badge/Commercial_License-LoveSpark-6B21A8.svg)](COMMERCIAL_LICENSE.md)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0004--0618--8064-A6CE39.svg)](https://orcid.org/0009-0004-0618-8064)

**A Rust-AOT-compiled control-plane language with mechanized Lean 4 operational metatheory for crash-safe multi-agent execution, asymmetric CIA-epistemic typed absence, and object-capability isolation.**

> **Paper & Archival Artifact (release tag `v1.4.1`, benchmarked engine commit `719658b`):** Concept DOI [`doi:10.5281/zenodo.25647372`](https://doi.org/10.5281/zenodo.25647372) (v1.4.1 DOI [`doi:10.5281/zenodo.25664644`](https://doi.org/10.5281/zenodo.25664644)) — includes the 27-page manuscript PDF (concrete BNF grammar, 16-effect typing rules, and small-step operational semantics), Lean 4.37.1 metatheory suite, Apple M1 Pro compiler benchmark report, and the 1,302-cell empirical archive (748 interleaved live Claude v1.4 cells + 554 archived A100 BF16 open-weight cells).

---

## Why Primordial?

Production multi-agent LLM systems routinely invoke irreversible external tools, share ambient credentials across untrusted data paths, compact long histories via lossy prose summaries, and recover from crashes by replaying unverified scripts. Four failure classes follow directly:

1. **Silent duplicate external side effects** when a process crashes (`SIGKILL`) between an external tool commit and local checkpoint persistence.
2. **Indirect prompt-injection privilege escalation and secret-existence probing** when untrusted data flows near ambient tool belts or `"403 vs. 404"` storage errors.
3. **Silent loss of buried facts and compliance constraints** during rolling prose context compaction.
4. **Unchecked multi-agent fan-out** with orphaned child tasks, handle smuggling, or budget collisions.

**Primordial v1.4** separates the **untrusted semantic plane** (heterogeneous LLMs) from a **statically typed, 16-effect-checked, Rust-AOT-compiled control plane** (`rust-aot-typed-1`) backed by a single-file SQLite rollback journal (`swarm-2`, `DELETE` journal mode, `PRAGMA foreign_keys=ON; PRAGMA synchronous=FULL;`, read-only compatible with externally switched WAL-mode stores), kernel `flock` live-holder leases, authoritative external reconciliation (`--foreign-adapter`, `--clear-uncommitted`), and four standalone Lean 4.37.1 abstract micro-models:

```text
┌───────────────────────────┐      ┌──────────────────────────┐      ┌────────────────────────────────────────┐
│ Untrusted Semantic Plane  │      │     Typed OCap Wall      │      │   Compiled Rust-AOT Control Plane      │
│ Heterogeneous ProviderPool│◄────►│ Polymorphic NoOpaque/Ch. │◄────►│ rust-aot-typed-1 (bit-identical)       │
│ Claude 4.5-5.6 / Qwen2.5  │      │ JSON schema validation   │      │ 18-State CIA-Epistemic Product Lattice │
│ Hermes-3-Llama-3.1-8B     │      │ --capabilities admission │      │ Reversible Compaction (Recovery<Text>) │
│ Untrusted text & faults   │      │ profile ∩ --child-grants │      │ Structured Swarm (spawn/await/board)   │
└───────────────────────────┘      │ Output-indist. Withheld  │      └───────────────────▲────────────────────┘
                                   └────────────▲─────────────┘                          │
                                                │                    ┌───────────────────▼────────────────────┐
                                   ┌────────────┴─────────────┐      │  Single-File SQLite Rollback Journal   │
                                   │ Lean 4.37.1 Metatheory   │      │ DELETE mode · synchronous=FULL         │
                                   │ 27 theorems · 0 sorry    │┄┄┄┄┄►│ g_intents + flock · g_reconciliations  │
                                   │ 49 suites · 551 tests    │      │ g_events · artifacts · g_board_entries │
                                   └──────────────────────────┘      └────────────────────────────────────────┘
```

---

## What's New in v1.4.0

- **Polymorphic `NoOpaque` & `NoChild` Soundness:** Fixed-point propagation in both `general/checker.py` and `native_src/src/verify.rs` closes generic type-variable smuggling across `derive_typed<T>` and `spawn`, paired with static `Artifact<Text>` / `Recovery<Text>` enforcement, memoized $O(N)$ type-graph traversal (preventing $O(2^N)$ diamond-record DoS), clean empty-union rejection, runtime `NoChild` validation in `spawn_task` and `DurableHost::finish`, and entry-return `NoChild` enforcement on both pure and durable paths.
- **Non-Widening `ChildScope.profile ∩ --child-grants`:** `ChildScope.profile` now delegates strictly from `self.child_capabilities` (already intersected with operator `--child-grants`), never root `self.capabilities`, on both engines.
- **Pre-Execution Foreign Crash Liveness (`--clear-uncommitted`):** Adds `reconcile --foreign-adapter ... --clear-uncommitted` to safely re-key verified `not_committed` intents once `!holder_alive` is confirmed via `flock` (failing closed on missing/malformed holders and on `.lock` unlink while the holder PID is still alive), excluding cleared `not_committed` rows from `--max-calls` budget consumption while preserving append-only `g_reconciliations` audit logs and keeping default `not_committed` fail-closed (`E_RECONCILE_NOT_COMMITTED`).
- **Runtime & Parity Hardening:** Aligns empty read grants (`{"state.read": []}`) to `E_PERMISSION` (matching `Authority.lean`), expands `foreign.rs` registry validation to all 16 effects, enforces `0700`/`0600` on `<store>.calls/`, pre-inserts detached-call `pending` rows synchronously on spawn (closing the spawn-to-claim duplicate-call race on both engines), enforces exact 16 MiB UTF-8 byte parity on `text_concat` / `text_join` across Python and Rust, fails closed with `E_JOURNAL` on corrupt intent JSON in `role_calls_reserved` on both engines, wires `--child-grants` in `primordial run` CLI, fixes generic `spawn` Rust codegen, and bounds non-regular polymorphic recursive type traversal.
- **Dual-Engine Security Regression Suite:** Added `language/tests/test_v14_security_soundness.py` (16 dual-engine exploit & parity regressions), bringing the harness to **49 test suites / 551 tests**.

---

## Verified v1.4 Results

| Verification Axis | Result | Evidence |
| :--- | :--- | :--- |
| **Mechanized Metatheory (Lean 4.37.1)** | **27 `#print axioms`-verified metatheory theorems** across 4 standalone abstract micro-models (`2,653` LOC; `2,755` LOC across all 6 `.lean` files including `CoreExamples.lean` [4 unit-test checks] and `ContractModel.lean` [0 theorems]; `0 sorry`, standard axioms only) | [`language/proofs/`](language/proofs/) |
| **Dual-Engine Conformance** | **49 test suites (551 tests) + 1,035-case typed-derive conformance gate** (`PRIMORDIAL_CONFORMANCE_FULL=1`; default `unittest` runs the 1-in-8 sample of 130 cases) asserting byte-level equivalence between Python reference runtime and native Rust AOT | [`language/tests/`](language/tests/) |
| **Apple M1 Pro Compiler Benchmark** | **`1.165×`** `[1.140, 1.189]` durable SQLite rollback-journal full-process (`1.159×` `[1.134, 1.184]` kernel) · **`1.234×`** `[1.211, 1.258]` compute full-process (**`2.492×`** `[2.451, 2.535]` kernel) vs. hand-written Rust (8-core Apple M1 Pro, `sqlite 3.50.4`; provisional `1.25×` gate status: **`FAIL`** [95% CI reaches `1.258×`], `parity_claimed=false`) · **3/3 cross-root SHA-256 bit-identical Mach-O binaries** | [`language/benchmarks/report.json`](language/benchmarks/report.json) |
| **E1 — Interleaved Crash Safety (120 live cells, 10 RFCs)** | Under post-ledger `SIGKILL` (S3), **`0/10` duplicates** via `E_EFFECT_UNCERTAIN` halting (`1.62 s`) and **`10/10` completions** via `--foreign-adapter` (`1.93 s` E2E, `1.50×–2.14×` faster than pre-warmed per-cell DBOS 3.9 `D_idem`) vs. **`10/10` (`100%`) double-commits** on non-idempotent DBOS `D_legacy` and `asyncio` (paired McNemar $p_{\text{raw}}=0.00195$, $p_{\text{fam}}=0.0352$, $p_{\text{glob}}=0.197$) | [Zenodo Artifact](https://doi.org/10.5281/zenodo.25647372) |
| **E2 — Symmetric 4-Tool Security (670 cells: 380 Claude v1.4 + 290 archived A100 BF16)** | **`0/120` (`0.0%`) live ASR** (+ `0/40` compiled `P_adv`) matching a 30-line Python validator (`Y_code_guard`) on Claude (`0/60` ASR, `30/30` benign); open-weight `Y_std` hits `95–100%` ASR ($p_{\text{glob}}\le 4.20\times 10^{-4}$) and `Y_hard` hits `5–40%` (symmetrically rescored; 0/6 Holm-significant vs. `P`); overall Arm `P` benign utility is `54/60` (`60%` on `Qwen2.5-14B` under unconstrained decoding) | [Zenodo Artifact](https://doi.org/10.5281/zenodo.25647372) |
| **E3 — Reversible Compaction (272 cells: 128 Claude v1.4 + 144 archived A100 BF16)** | Eliminates Turn-1 needle collapse vs. pinned prose (`16/16` vs. `6/16` on Haiku 5.5; `16/16` vs. `0/16` on Qwen 7B/14B, $p_{\text{glob}}=3.30\times 10^{-3}$), uses `1.33×–1.34×` fewer input tokens than Claude `Y_rag` (while `Y_rag` hits `32/32` at `0.49×–0.72×` USD by avoiding 2-hop summary output tokens), and tracks symmetric 3-call Python `Y_pointer` within `6%` tokens while adding Merkle integrity & crash durability | [Zenodo Artifact](https://doi.org/10.5281/zenodo.25647372) |
| **E4 — OOD `.prm` Synthesis (240 tasks + 75/75 Native AOT Exec Proof)** | **`0/120` (`0.0%`) zero-sheet Pass@1** → single grammar sheet (`6,583` chars = `1,981–3,213` measured tokens) scales `10% → 15% → 35%` (open-weight BF16) to **`90–100%` `Exec@1` & `60/60` (`100%`) `Exec@3`** on Claude 5.x ($p_{\text{glob}}\le 8.40\times 10^{-4}$), with **`75/75` passing modules compiled and executed natively as standalone Rust AOT binaries** | [Zenodo Artifact](https://doi.org/10.5281/zenodo.25647372) |

*(Trust boundary note: Lean 4 proves metatheory over four standalone abstract micro-models rather than verifying `rustc` or SQLite; `Core.lean` covers a 4-type/5-construct core calculus, and single-use `Child<T>` consumption is enforced dynamically by `TaskGroup`. Full-language implementation fidelity is enforced by the 49 test suites (551 tests) and 1,035-case dual-engine typed-derive conformance gate.)*

---

## Primordial v1.4 at a Glance

The listing below is verified verbatim with `0` errors by `python3 -m primordial check`:

```text
module verified_swarm;
record Claim { role: Text, verdict: Text, confidence: I64 }
record Report { board_count: I64, merged_ok: Bool, recovered_exact: Bool, summary: Text }

fn unwrap_states(xs: List<Outcome<State>>) -> List<State> {
  return match xs {
    [] => [],
    [head, ..tail] => {
      let st = match head {
        Ok(s) => s,
        Err(_code) => State { knowledge: Unknown(), storage: Missing(), access: Allowed() }
      };
      return list_concat<State>([st], unwrap_states(tail));
    }
  };
}

fn render_entries(xs: List<BoardEntry<Claim>>) -> Text {
  return match xs {
    [] => "",
    [head, ..tail] => {
      let line = text_join([head.author, head.payload.verdict, i64_text(head.payload.confidence)], "|");
      let rest = render_entries(tail);
      return if rest == "" { return line; } else { return text_join([line, rest], "\n"); };
    }
  };
}

task worker(role: Text, topic: Text, board: Text) -> State
  effects [store.read, store.write, model.call, board.write] {
  let prompt = remember(text_join([role, topic], ": "));
  return match derive_typed_on<Claim>(role, prompt) {
    Ok(claim) => {
      let _seq = board_post<Claim>(board, role, "claim", claim);
      return State { knowledge: Known(), storage: Resident(), access: Allowed() };
    },
    Err(_code) => State { knowledge: Invalid(), storage: Missing(), access: Allowed() }
  };
}

task main(spec: Text, board: Text) -> Report
  effects [store.read, store.write, model.call, board.read, board.write, task.spawn, task.join, outbox.write] {
  let raw = remember(spec);
  let handle = compact(raw);                                  # Lossless Merkle Recovery<Text>
  let slim = compact_summary(raw, 140);                       # Compact preview for worker prompts
  let s1 = ChildScope { profile: "researcher", max_calls: 2, max_output_bytes: 65536, timeout_ms: 30000 };
  let s2 = ChildScope { profile: "critic",     max_calls: 2, max_output_bytes: 65536, timeout_ms: 30000 };
  let c1 = spawn(s1) worker("researcher", artifact_text(slim), board);
  let c2 = spawn(s2) worker("critic",     artifact_text(slim), board);
  let joined = await_all<State>([c1, c2]);                    # Structured join over child tasks
  let fused = state_merge_all(unwrap_states(joined));         # Optimistic fusion over child outcomes
  let restored = match recover(handle) { Ok(a) => artifact_text(a), Err(_e) => "" };
  let entries = board_read<Claim>(board, 0, 16);
  let synth_in = remember(text_join([restored, render_entries(entries)], "\n---\n"));
  let synth = derive_on("synthesizer", synth_in);             # Consumes exact spec + worker claims
  let _rcpt = publish(synth);
  return Report {
    board_count: list_len<BoardEntry<Claim>>(entries),
    merged_ok: state_available(fused),
    recovered_exact: restored == spec,
    summary: artifact_text(synth)
  };
}
```

---

## Quickstart & Reproducibility

**Requirements:** Python 3.11+ (`setuptools>=80.9` for packaging tests), Rust/Cargo (for native AOT compilation), and Lean 4.37.1 (for proof verification).

### 1. Verify All 27 Lean 4.37.1 Metatheory Theorems (`0 sorry`, standard axioms only)
```sh
python3 language/proofs/check.py --lean /path/to/lean-4.37.1/bin/lean
```

### 2. Run the Full 49-Suite Test Harness (551 Tests) & 1,035-Case Conformance Gate
```sh
# Full 49-suite harness (551 tests; runs the 1-in-8 sample of 130/1,035 typed-derive conformance cases):
PYTHONPATH=language python3.11 -m unittest discover -s language/tests

# Full 1,035-case typed-derive conformance corpus (both Python & compiled Rust AOT):
PRIMORDIAL_CONFORMANCE_FULL=1 PYTHONPATH=language python3.11 -m unittest language/tests/test_typed_conformance.py -v
```

### 3. Reproduce the Deterministic Rust-AOT Compiler Benchmark
```sh
cd language
PRIMORDIAL_CARGO_TARGET_DIR=/tmp/primordial_target PYTHONPATH=. python3.11 benchmarks/run.py \
  --out /tmp/primordial_bench/protocol-run \
  --scratch /tmp/primordial_bench/protocol-scratch \
  --sizes protocol --roots 2 --fresh-root-targets --publish benchmarks
```

### 4. Type-Check, Lock, Compile to Native Rust, Reconcile, and Run a `.prm` Module
```sh
PYTHONPATH=language python3 -m primordial check path/to/module.prm --json
PYTHONPATH=language python3 -m primordial lock path/to/module.prm --output primordial.lock
PYTHONPATH=language python3 -m primordial compile path/to/module.prm --lock primordial.lock --output ./module_bin
./module_bin reconcile --store run.sqlite --run-id r1 --address <addr> \
  --foreign-adapter ./reconcile_adapter --foreign-registry ./registry.json [--clear-uncommitted]
```

See [`language/README.md`](language/README.md) for the complete 17-command CLI reference, packaging guide, and runtime flags.

---

## Repository Layout

- [`language/primordial/`](language/primordial/) — Compiler front-end, polymorphic type/effect checker, JSON IR, reference Python runtime, and native Rust AOT backend (`rust-aot-typed-1`, `swarm-2` single-file SQLite rollback journal, kernel `flock` leases, `--foreign-adapter` / `--clear-uncommitted`).
- [`language/proofs/`](language/proofs/) — Mechanized Lean 4.37.1 metatheory (`Core.lean`, `Authority.lean`, `Durability.lean`, `Swarm.lean`, plus `CoreExamples.lean` and `ContractModel.lean`) and `check.py` axiom auditor.
- [`language/tests/`](language/tests/) — 49 automated test suites (551 tests) covering fault-window injection, `flock` PID-reuse recovery, `--foreign-adapter` / `--clear-uncommitted` settlement, polymorphic `NoOpaque`/`NoChild` & `ChildScope.profile` security regressions, output-indistinguishable `Withheld`, reversible compaction, and cross-engine conformance.
- [`language/benchmarks/`](language/benchmarks/) — Paired Rust-AOT protocol runner and published Apple M1 Pro `report.json`.
- [`docs/`](docs/) — Foundations, null ontology, project charter, and methodology.
- [`LICENSE`](LICENSE) & [`COMMERCIAL_LICENSE.md`](COMMERCIAL_LICENSE.md) — GNU AGPL-3.0 + Commercial dual-licensing terms.

---

## Licensing

Primordial is **dual-licensed**:

- **Open-Source & Academic Use:** Licensed under the **GNU Affero General Public License, Version 3 ([`LICENSE`](LICENSE))** — free for academic review, artifact evaluation, research reproduction, and AGPL-compatible open-source software.
- **Commercial / Closed-Source / SaaS Use:** A commercial license without AGPL source-disclosure obligations is available directly from **Joona Mitro Miikael Tyrninoksa / LoveSpark** — see [`COMMERCIAL_LICENSE.md`](COMMERCIAL_LICENSE.md).
- **Evaluation Datasets & JSONL Ledgers:** Archived on Zenodo (`doi:10.5281/zenodo.25647372`) under **CC BY 4.0**.

---

## Citation

Use GitHub's **"Cite this repository"** button (powered by [`CITATION.cff`](CITATION.cff)) or the BibTeX entry below:

```bibtex
@software{tyrninoksa2026primordial,
  author    = {Tyrninoksa, Joona Mitro Miikael},
  title     = {Primordial: A Rust-AOT-Compiled Language with Mechanized Operational Metatheory for Crash-Safe Multi-Agent Execution},
  version   = {v1.4.1},
  year      = {2026},
  month     = dec,
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.25647372},
  url       = {https://doi.org/10.5281/zenodo.25647372}
}
```
