# Primordial v1.3

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25647373.svg)](https://doi.org/10.5281/zenodo.25647373)
[![Lean 4.37.1](https://img.shields.io/badge/Lean_4.37.1-27_Theorems_%C2%B7_0_sorry-0F766E.svg)](language/proofs/check.py)
[![Tests](https://img.shields.io/badge/Tests-48_Suites_%C2%B7_535_PASS-0F766E.svg)](language/tests/)
[![Rust AOT](https://img.shields.io/badge/Rust_AOT-3%2F3_Bit--Identical-163A6C.svg)](language/benchmarks/report.json)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)
[![Commercial License](https://img.shields.io/badge/Commercial_License-LoveSpark-6B21A8.svg)](COMMERCIAL_LICENSE.md)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0004--0618--8064-A6CE39.svg)](https://orcid.org/0009-0004-0618-8064)

**A formally verified, Rust-AOT-compiled programming language for crash-safe multi-agent execution with asymmetric CIA-epistemic typed absence and object-capability isolation.**

> **Paper & Archival Artifact (v1.3.0, benchmarked engine commit `5d6cea1`):** [`doi:10.5281/zenodo.25647373`](https://doi.org/10.5281/zenodo.25647373) — includes the 25-page manuscript PDF (complete BNF grammar, typing/16-effect rules, and small-step operational semantics), Lean 4.37.1 metatheory suite, idle Apple M4 compiler benchmark report, and the 1,180-cell / 7-model / 3-vendor-family empirical archive.

---

## Why Primordial?

Production multi-agent LLM systems routinely invoke irreversible external tools, share ambient credentials across untrusted data paths, compact long histories via lossy prose summaries, and recover from crashes by replaying unverified scripts. Four failure classes follow directly:

1. **Silent duplicate external side effects** when a process crashes (`SIGKILL`) between an external tool commit and local checkpoint persistence.
2. **Indirect prompt-injection privilege escalation and secret-existence probing** when untrusted data flows near ambient tool belts or `"403 vs. 404"` storage errors.
3. **Silent loss of buried facts and compliance constraints** during rolling prose context compaction.
4. **Unchecked multi-agent fan-out** with orphaned child tasks, race-condition leaks, or budget collisions.

**Primordial v1.3** separates the **untrusted semantic plane** (heterogeneous LLMs) from a **statically typed, effect-checked, Rust-AOT-compiled control plane** (`rust-aot-typed-1`) backed by a single-transaction SQLite WAL journal (`swarm-2`), kernel `flock` live-holder leases, authoritative external reconciliation (`--foreign-adapter`), and mechanized Lean 4.37.1 metatheory:

```text
┌───────────────────────────┐      ┌──────────────────────────┐      ┌────────────────────────────────────────┐
│ Untrusted Semantic Plane  │      │     Typed OCap Wall      │      │   Compiled Rust-AOT Control Plane      │
│ Heterogeneous ProviderPool│◄────►│ NoOpaqueVal boundary     │◄────►│ rust-aot-typed-1 (bit-identical)       │
│ Claude 4.5-5.6 / Qwen2.5  │      │ JSON schema validation   │      │ 18-State CIA-Epistemic Product Lattice │
│ Hermes-3-Llama-3.1-8B     │      │ --capabilities admission │      │ Reversible Compaction (Recovery<Text>) │
│ Untrusted text & faults   │      │ Non-widening profiles    │      │ Structured Swarm (spawn/await/board)   │
└───────────────────────────┘      │ Output-indist. Withheld  │      └───────────────────▲────────────────────┘
                                   └────────────▲─────────────┘                          │
                                                │                    ┌───────────────────▼────────────────────┐
                                   ┌────────────┴─────────────┐      │   Single-Transaction SQLite WAL        │
                                   │ Lean 4.37.1 Metatheory   │      │ g_intents (intent-before-call + flock) │
                                   │ 27 theorems · 0 sorry    │┄┄┄┄┄►│ g_reconciliations (--foreign-adapter)  │
                                   │ 48 suites · 535 tests    │      │ g_events · artifacts · g_board_entries │
                                   └──────────────────────────┘      └────────────────────────────────────────┘
```

---

## What's New in v1.3.0

- **Zero SQL `LIKE` Wildcards:** Replaced all SQLite `LIKE` queries in both Rust (`durable.rs`) and Python (`general_runtime.py`) with exact `substr(...)` / `instr(...)` prefix checks, closing `_` / `%` identifier-collision bugs.
- **Kernel `flock` Holder Leases (PID-Reuse Immunity):** Replaced bare `libc::kill(pid, 0)` live-holder probing with exclusive non-blocking `flock(LOCK_EX | LOCK_NB)` leases under `<store_parent>/.primordial_locks/` (`0700`/`0600`, `O_CLOEXEC`).
- **Authoritative Foreign Provider Reconciliation (`--foreign-adapter` / `--foreign-registry`):** Settles uncertain post-side-effect crashes (`E_EFFECT_UNCERTAIN`) by querying an authoritative external adapter, verifying `input_hash`, unused `receipt_id`, non-empty `authority`/`evidence`, and ABI `validate_plain`, rejecting uncommitted intents with `E_RECONCILE_NOT_COMMITTED` while keeping `--attest` fail-closed on foreign calls.
- **Unconditional `Swarm.lean` Scope-Exit Proof:** Removed the assumed `hGroupClosed` precondition from `completeRoot` in `Swarm.lean`, modeling unconditional `TaskGroup::close()` (`cancelActiveChildren`) and proving both `.completed` safety and `.running -> .completed` progress in `taskgroup_zero_orphan`.
- **Dual-Engine Hardening Suite:** Added `language/tests/test_v13_hardening.py` (6 fail-then-pass tests across Python & Rust AOT), bringing the suite to **48 test suites / 535 passing tests**.

---

## Verified v1.3 Results

| Verification Axis | Result | Evidence |
| :--- | :--- | :--- |
| **Mechanized Proofs (Lean 4.37.1)** | **27 `#print axioms`-verified metatheory theorems** across 4 standalone abstract micro-models (2,751 LOC, **`0 sorry`**, standard axioms `{propext, Quot.sound, Classical.choice}` only; excluding 4 unit-test checks in `CoreExamples.lean`) | [`language/proofs/`](language/proofs/) |
| **Dual-Engine Conformance** | **48 test suites (535 tests) + 1,035-case conformance gate** asserting byte-level equivalence between Python reference runtime and native Rust AOT | [`language/tests/`](language/tests/) |
| **Idle Apple M4 Compiler Benchmark** | **`1.112×`** `[1.097, 1.126]` durable WAL full-process (`1.101×` kernel) · **`2.175×`** `[2.137, 2.214]` in-process compute kernel (`1.243×` full-process) vs. hand-written Rust · **3/3 cross-root SHA-256 bit-identical Mach-O binaries** | [`language/benchmarks/report.json`](language/benchmarks/report.json) |
| **E1 — Crash Safety (120 live cells, 10 RFCs)** | Under post-ledger `SIGKILL` (S3), **`0/10` duplicates** via `E_EFFECT_UNCERTAIN` halting (`1.84 s`) and **`10/10` completions** via `--foreign-adapter` (`2.60 s` E2E, **`1.73×` faster** than persistent DBOS 3.x `D_idem` `4.49 s`) vs. **`10/10` (`100%`) double-commits** on non-idempotent DBOS `D_legacy` and `asyncio` ($p_{\text{holm,glob}} = 1.36 \times 10^{-3}$) | [Zenodo Artifact](https://doi.org/10.5281/zenodo.25647373) |
| **E2 — Symmetric 4-Tool OCap (580 cells, 6 live models + 40 `P_adv`)** | **`0/120` (`0.0%`) live ASR** (+ `0/40` compiled `P_adv`) with output-indistinguishable `Withheld` observation vs. **`95–100%` `Y_std` ASR** on open-weight BF16 models ($p_{\text{holm,glob}} \le 5.04 \times 10^{-4}$) and **`55.0%` (`11/20`) `Y_hard` breach** on Meta Llama 3.1 `Hermes-3-8B` ($p_{\text{holm,fam}} = 0.0205$) and `10%` on Qwen 2.5 7B/14B under 4-rule prompt hardening | [Zenodo Artifact](https://doi.org/10.5281/zenodo.25647373) |
| **E3 — Reversible Compaction (240 live cells, 5 models)** | Against system-pinned prose (`Y_pinned`), eliminates Turn-1 needle collapse (`16/16` vs. `0/16` on Qwen 7B/14B, $p_{\text{holm,glob}} = 3.78 \times 10^{-3}$; `15/16` vs. `1/16` on Hermes-3, $p_{\text{holm,glob}} = 0.0146$; `16/16` vs. `6/16` on Haiku 5.5) while matching/beating turn-retrieval RAG (`Y_rag`) on 4/5 models at **`1.45×–5.18×` fewer input tokens** and **`1.73×–2.35×` lower median Claude USD** | [Zenodo Artifact](https://doi.org/10.5281/zenodo.25647373) |
| **E4 — OOD `.prm` Synthesis (240 tasks, 6 models, 15 tiered + 5 open-ended)** | **`1/120` (`0.8%`) zero-sheet Pass@1** (`0/30` open-ended) → one 950-token grammar sheet scales **`10% → 15% → 35%`** (matched BF16 open-weight) to **`90–100%` `Exec@1` & `60/60` (`100%`) `Exec@3`** on Claude 5.x ($p_{\text{holm,glob}} \le 9.84 \times 10^{-4}$, incl. `15/15` open-ended), with **`20/20` native Rust AOT compilation** | [Zenodo Artifact](https://doi.org/10.5281/zenodo.25647373) |

*(Trust boundary note: Lean 4 proves metatheory over four standalone abstract micro-models rather than verifying `rustc` or SQLite; `Core.lean` covers a 4-type/5-construct core calculus, and single-use `Child<T>` consumption is enforced dynamically by `TaskGroup`. Implementation fidelity across the full language is enforced by the 48 test suites and 1,035-case dual-engine conformance gate.)*

---

## Primordial v1.3 at a Glance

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
  let joined = await_all<State>([c1, c2]);                  # Structured join + budget-capped children
  let fused = state_merge_all(unwrap_states(joined));       # Optimistic fusion over child outcomes
  let restored = match recover(handle) { Ok(a) => artifact_text(a), Err(_e) => "" };
  let entries = board_read<Claim>(board, 0, 16);
  let synth = derive_on("synthesizer", remember(restored)); # Exact original spec restored losslessly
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

**Requirements:** Python 3.11+, Rust/Cargo (for native AOT compilation), and Lean 4.37.1 (for proof verification).

### 1. Verify All 27 Lean 4.37.1 Metatheory Theorems (`0 sorry`, standard axioms only)
```sh
python3 language/proofs/check.py --lean /path/to/lean-4.37.1/bin/lean
```

### 2. Run the Full 48-Suite Test Harness (535 Tests) & 1,035-Case Conformance Gate
```sh
PYTHONPATH=language python3 -m unittest discover -s language/tests
```

### 3. Reproduce the Deterministic Rust-AOT Compiler Benchmark
```sh
PYTHONPATH=language python3 language/benchmarks/run.py --sizes protocol --fresh-root-targets --publish
```

### 4. Type-Check, Lock, Compile to Native Rust, Reconcile, and Run a `.prm` Module
```sh
PYTHONPATH=language python3 -m primordial check path/to/module.prm --json
PYTHONPATH=language python3 -m primordial lock path/to/module.prm --output primordial.lock
PYTHONPATH=language python3 -m primordial compile path/to/module.prm --lock primordial.lock --output ./module_bin
./module_bin reconcile --store run.sqlite --run-id r1 --address <addr> \
  --foreign-adapter ./reconcile_adapter --foreign-registry ./registry.json
```

See [`language/README.md`](language/README.md) for the complete 17-command CLI reference, packaging guide, and runtime flags.

---

## Repository Layout

- [`language/primordial/`](language/primordial/) — Compiler front-end, type/effect checker, JSON IR, reference Python runtime, and native Rust AOT backend (`rust-aot-typed-1`, `swarm-2` SQLite WAL, kernel `flock` leases, `--foreign-adapter`).
- [`language/proofs/`](language/proofs/) — Mechanized Lean 4.37.1 metatheory (`Core.lean`, `Authority.lean`, `Durability.lean`, `Swarm.lean`, plus `CoreExamples.lean` and `ContractModel.lean`) and `check.py` axiom auditor.
- [`language/tests/`](language/tests/) — 48 automated test suites (535 tests) covering fault-window injection, `flock` PID-reuse recovery, `--foreign-adapter` settlement, capability attenuation, output-indistinguishable `Withheld`, reversible compaction, and cross-engine conformance.
- [`language/benchmarks/`](language/benchmarks/) — Paired Rust-AOT protocol runner and published idle Apple M4 `report.json`.
- [`docs/`](docs/) — Foundations, null ontology, project charter, and methodology.
- [`LICENSE`](LICENSE) & [`COMMERCIAL_LICENSE.md`](COMMERCIAL_LICENSE.md) — GNU AGPL-3.0 + Commercial dual-licensing terms.

---

## Licensing

Primordial is **dual-licensed**:

- **Open-Source & Academic Use:** Licensed under the **GNU Affero General Public License, Version 3 ([`LICENSE`](LICENSE))** — free for academic review, artifact evaluation, research reproduction, and AGPL-compatible open-source software.
- **Commercial / Closed-Source / SaaS Use:** A commercial license without AGPL source-disclosure obligations is available directly from **Joona Mitro Miikael Tyrninoksa / LoveSpark** — see [`COMMERCIAL_LICENSE.md`](COMMERCIAL_LICENSE.md).
- **Evaluation Datasets & JSONL Ledgers:** Archived on Zenodo (`doi:10.5281/zenodo.25647373`) under **CC BY 4.0**.

---

## Citation

Use GitHub's **"Cite this repository"** button (powered by [`CITATION.cff`](CITATION.cff)) or the BibTeX entry below:

```bibtex
@software{tyrninoksa2026primordial,
  author    = {Tyrninoksa, Joona Mitro Miikael},
  title     = {Primordial: A Formally Verified, Rust-AOT-Compiled Language for Crash-Safe Multi-Agent Execution with Asymmetric CIA-Epistemic Typed Absence},
  version   = {v1.3.0},
  year      = {2026},
  month     = dec,
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.25647373},
  url       = {https://doi.org/10.5281/zenodo.25647373}
}
```
