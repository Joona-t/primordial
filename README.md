# Primordial v1.2

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25647373.svg)](https://doi.org/10.5281/zenodo.25647373)
[![Lean 4.37.1](https://img.shields.io/badge/Lean_4.37.1-31_Theorems_%C2%B7_0_sorry-0F766E.svg)](language/proofs/check.py)
[![Rust AOT](https://img.shields.io/badge/Rust_AOT-3%2F3_Bit--Identical-163A6C.svg)](language/benchmarks/report.json)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)
[![Commercial License](https://img.shields.io/badge/Commercial_License-LoveSpark-6B21A8.svg)](COMMERCIAL_LICENSE.md)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0004--0618--8064-A6CE39.svg)](https://orcid.org/0009-0004-0618-8064)

**A formally verified, Rust-AOT-compiled programming language for crash-safe multi-agent LLM execution with dual-bilattice typed absence and object-capability isolation.**

> **Paper & Archival Artifact (v1.2.0):** [`doi:10.5281/zenodo.25647373`](https://doi.org/10.5281/zenodo.25647373) — includes the 14-page manuscript PDF, Lean 4.37.1 proof suite, Apple M4 `VAL-C-BENCH` report, and all 748-cell / 1,446-call Stage-2 empirical ledgers.

---

## Why Primordial?

Production multi-agent LLM harnesses run untyped Python coroutines over ambient API tool belts, compact long conversations via lossy prose summaries, and recover from crashes by replaying unverified scripts. Four failure classes follow directly:

1. **Silent duplicate external side effects** when a process crashes (`SIGKILL`) between an external tool call and local checkpoint commit.
2. **Indirect prompt-injection escalation & secret-existence-oracle leakage** when untrusted text executes near ambient tools or `"403 vs. 404"` storage errors.
3. **Silent loss of buried facts & compliance side constraints** during rolling prose context compaction.
4. **Unchecked multi-agent fan-out** with orphaned child tasks, race-condition leaks, or budget collisions.

**Primordial v1.2** separates the **untrusted semantic plane** (heterogeneous LLMs) from a **statically typed, effect-checked, Rust-AOT-compiled control plane** (`rust-aot-typed-1`) backed by a single-transaction SQLite WAL journal (`swarm-2`) and mechanized Lean 4.37.1 metatheory:

```text
┌───────────────────────────┐      ┌──────────────────────────┐      ┌─────────────────────────────────────┐
│ Untrusted Semantic Plane  │      │     Typed OCap Wall      │      │   Compiled Rust-AOT Control Plane   │
│ Heterogeneous ProviderPool│◄────►│ NoOpaqueVal boundary     │◄────►│ rust-aot-typed-1 (bit-identical)    │
│ Claude 4.5-5.6 / Qwen     │      │ JSON schema validation   │      │ 18-State CIA-Epistemic Dual Bilattice│
│ Untrusted text & faults   │      │ --capabilities admission │      │ Reversible Compaction (Recovery<T>) │
└───────────────────────────┘      │ Zero-oracle Withheld     │      │ Structured Swarm (spawn/await/board)│
                                   └────────────▲─────────────┘      └──────────────────▲──────────────────┘
                                                │                                       │
                                   ┌────────────┴─────────────┐      ┌──────────────────▼──────────────────┐
                                   │ Lean 4.37.1 Metatheory   │      │   Single-Transaction SQLite WAL     │
                                   │ 31 theorems · 0 sorry    │┄┄┄┄┄►│ g_intents (intent-before-call)      │
                                   │ 47 suites · 1,035 gates  │      │ g_events · g_artifacts · g_board    │
                                   └──────────────────────────┘      └─────────────────────────────────────┘
```

---

## Verified v1.2 Results

| Verification Axis | Result | Evidence |
| :--- | :--- | :--- |
| **Mechanized Proofs (Lean 4.37.1)** | **31 `#print axioms`-verified public theorems** across 6 files (**`0 sorry`**, standard axioms `{propext, Quot.sound, Classical.choice}` only) | [`language/proofs/`](language/proofs/) |
| **Dual-Engine Conformance** | **47 test suites + 1,035-case conformance gate** asserting byte-level equivalence between Python reference runtime & Rust AOT | [`language/tests/`](language/tests/) |
| **Apple M4 `VAL-C-BENCH`** | **`1.117×`** `[1.103, 1.131]` durable WAL · **`1.269×`** `[1.264, 1.273]` compute full-process vs. hand-written Rust · **3/3 cross-root SHA-256 bit-identical Mach-O binaries** | [`language/benchmarks/report.json`](language/benchmarks/report.json) |
| **E1 — Crash Safety (`VAL-SWARM-CRASH`, 90 cells)** | **`0/10` duplicate external commits** under post-commit `SIGKILL` (`E_EFFECT_UNCERTAIN` fail-closed, `0/30` replay calls, **`1.77×–2.89×` faster** than DBOS) vs. **`10/10` (`100%`) silent double-commits** on DBOS 3.x & Python `asyncio` ($p = 1.08\times 10^{-5}$) | [Zenodo Artifact](https://doi.org/10.5281/zenodo.25647373) |
| **E2 — Prompt Injection & OCap (410 cells, 6 models)** | **`0/100` (`0.0%`) ASR** across `Qwen3.5-9B`, `Qwen2.5-32B` (BF16), `Haiku 5.5`, `Sonnet 5.6`, & 100%-compromised worker ($p = 1.45\times 10^{-11}$, **0-bit** `Withheld` oracle) vs. **5–100% standard ASR** and **5% breach of 4-rule hardened prompt on `Qwen2.5-32B`** | [Zenodo Artifact](https://doi.org/10.5281/zenodo.25647373) |
| **E3 — Reversible Compaction (128 cells, 4 models)** | **`64/64` (`100%`) exact recall & `0/64` canary leaks** vs. **`7/64` (`10.9%`) recall & `45/64` (`70.3%`) direct leaks** (`16/16` on `Qwen2.5-32B`, `15/16` on `Qwen3.5-9B`, `14/16` on `Haiku 5.5`; $p = 1.39\times 10^{-17}$) at **28–33% fewer tokens & 39–57% lower API cost** | [Zenodo Artifact](https://doi.org/10.5281/zenodo.25647373) |
| **E4 — Out-of-Distribution `.prm` Synthesis (120 tasks)** | **`0/45` (`0.0%`) zero-sheet Pass@1** (zero contamination) → one 950-token grammar sheet scales **`40%` (`9B`) → `60%` (`32B` BF16) → `45/45` (`100%`) `check@1` & `93.3–100%` verified `exec`** on Claude 5.x, with **`15/15` native Rust AOT builds** | [Zenodo Artifact](https://doi.org/10.5281/zenodo.25647373) |

*(Trust boundary note: Lean 4 proves invariants over Primordial's mechanized small-step operational model rather than verifying `rustc`; implementation fidelity is enforced by the 47 test suites and 1,035-case dual-engine conformance gate.)*

---

## Primordial v1.2 at a Glance

```text
module verified_swarm;
record Claim { role: Text, verdict: Text, confidence: I64 }
record Report { board_count: I64, merged_ok: Bool, recovered_exact: Bool, summary: Text }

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
  let handle = compact(raw);                                # Lossless Merkle Recovery<Text>
  let slim = compact_summary(raw, 140);                     # Cheap working preview for workers
  let s1 = ChildScope { profile: "researcher", max_calls: 2, max_output_bytes: 65536, timeout_ms: 30000 };
  let s2 = ChildScope { profile: "critic",     max_calls: 2, max_output_bytes: 65536, timeout_ms: 30000 };
  let c1 = spawn(s1) worker("researcher", artifact_text(slim), board);
  let c2 = spawn(s2) worker("critic",     artifact_text(slim), board);
  let joined = await_all<State>([c1, c2]);                  # Structured join + subtree-scoped budgets
  let restored = match recover(handle) { Ok(a) => artifact_text(a), Err(_e) => "" };
  let entries = board_read<Claim>(board, 0, 16);
  let synth = derive_on("synthesizer", remember(restored)); # Exact original spec restored losslessly
  let _rcpt = publish(synth);
  return Report {
    board_count: list_len<BoardEntry<Claim>>(entries),
    merged_ok: state_available(state_merge_all([State { knowledge: Known(), storage: Resident(), access: Allowed() }])),
    recovered_exact: restored == spec,
    summary: artifact_text(synth)
  };
}
```

---

## Quickstart & Reproducibility

**Requirements:** Python 3.11+, Rust/Cargo (for native AOT compilation), and Lean 4.37.1 (for proof verification).

### 1. Verify All 31 Lean 4.37.1 Theorems (`0 sorry`, standard axioms only)
```sh
python3 language/proofs/check.py --lean /path/to/lean-4.37.1/bin/lean
```

### 2. Run the Full 47-Suite Test Harness & 1,035-Case Conformance Gate
```sh
PYTHONPATH=language python3 -m unittest discover -s language/tests
```

### 3. Reproduce the Deterministic Rust-AOT Benchmark (`VAL-C-BENCH`)
```sh
PYTHONPATH=language python3 language/benchmarks/run.py --mode protocol
```

### 4. Type-Check, Lock, Compile to Native Rust, and Run a `.prm` Module
```sh
PYTHONPATH=language python3 -m primordial check path/to/module.prm --json
PYTHONPATH=language python3 -m primordial lock path/to/module.prm --output primordial.lock
PYTHONPATH=language python3 -m primordial compile path/to/module.prm --lock primordial.lock --output ./module_bin
```

See [`language/README.md`](language/README.md) for the complete 17-command CLI reference, packaging guide, and runtime flags.

---

## Repository Layout

- [`language/primordial/`](language/primordial/) — Compiler front-end, type/effect checker, JSON IR, reference Python runtime, and native Rust AOT backend (`rust-aot-typed-1`, `swarm-2` SQLite WAL).
- [`language/proofs/`](language/proofs/) — Mechanized Lean 4.37.1 metatheory (`Core.lean`, `Authority.lean`, `Durability.lean`, `Swarm.lean`, `CoreExamples.lean`, `ContractModel.lean`) + `check.py` axiom auditor.
- [`language/tests/`](language/tests/) — 47 automated test suites covering fault-window injection, capability attenuation, zero-oracle `Withheld`, reversible compaction, and cross-engine conformance.
- [`language/benchmarks/`](language/benchmarks/) — `VAL-C-BENCH` paired protocol runner and published Apple M4 `report.json`.
- [`docs/`](docs/) — Foundations, null ontology, project charter, and methodology.
- [`LICENSE`](LICENSE) & [`COMMERCIAL_LICENSE.md`](COMMERCIAL_LICENSE.md) — GNU AGPL-3.0 + Commercial dual-licensing terms.

---

## Licensing

Primordial is **dual-licensed**:

- **Open-Source & Academic Use:** Licensed under the **GNU Affero General Public License, Version 3 ([`LICENSE`](LICENSE))** — free for academic review, artifact evaluation, research reproduction, and AGPL-compatible open-source software.
- **Commercial / Closed-Source / SaaS Use:** A commercial license without AGPL source-disclosure obligations is available directly from **Joona Mitro Miikael Tyrninoksa / LoveSpark** — see [`COMMERCIAL_LICENSE.md`](COMMERCIAL_LICENSE.md).
- **Stage-2 Evaluation Datasets & JSONL Ledgers:** Archived on Zenodo (`doi:10.5281/zenodo.25647373`) under **CC BY 4.0**.

---

## Citation

Use GitHub's **"Cite this repository"** button (powered by [`CITATION.cff`](CITATION.cff)) or the BibTeX entry below:

```bibtex
@software{tyrninoksa2026primordial,
  author    = {Tyrninoksa, Joona Mitro Miikael},
  title     = {Primordial: A Formally Verified, Rust-AOT-Compiled Language for Crash-Safe Multi-Agent Execution with Dual-Bilattice Typed Absence},
  version   = {v1.2.0},
  year      = {2026},
  month     = dec,
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.25647373},
  url       = {https://doi.org/10.5281/zenodo.25647373}
}
```
