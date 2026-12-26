# Primordial

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25647373.svg)](https://doi.org/10.5281/zenodo.25647373)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)
[![Commercial License](https://img.shields.io/badge/Commercial_License-LoveSpark-purple.svg)](COMMERCIAL_LICENSE.md)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0004--0618--8064-A6CE39.svg)](https://orcid.org/0009-0004-0618-8064)

Primordial is a formally verified, Rust-AOT-compiled programming language and durable control plane for multi-agent LLM systems exploring **dual-bilattice typed absence**, **object-capability isolation**, **explicit provenance**, and **reversible compaction**.

- **Paper & Archival Artifact (v1.2.0):** [`doi:10.5281/zenodo.25647373`](https://doi.org/10.5281/zenodo.25647373) (14-page manuscript PDF, 31 Lean 4.37.1 verified theorems, Apple M4 `VAL-C-BENCH`, and 748-cell cross-family Stage-2 empirical ledgers).
- **Licensing:** Code is dual-licensed under [GNU AGPL-3.0](LICENSE) for open-source and academic use, with [commercial licensing](COMMERCIAL_LICENSE.md) available via LoveSpark for proprietary deployments. Evaluation datasets/ledgers are licensed under CC BY 4.0.

This project begins from a philosophical claim and turns it into a formal, falsifiable systems program.

## Core thesis

> Zero is not mere emptiness. It is structured capacity.

In practical systems terms, this means agent runtimes should distinguish different kinds of absence—unknown, not invoked, unresolved, deleted, withheld, pruned but recoverable—instead of collapsing them into generic null-like states.

## Initial research stack

- `docs/PROJECT_CHARTER.md`
- `docs/FOUNDATIONS.md`
- `docs/NULL_ONTOLOGY.md`
- `docs/METHODOLOGY.md`

## Status

Early-stage research scaffold. Experimental. Not yet a validated theory.

## Executable language experiment

The additive [Primordial Core experiment](language/README.md) implements a small
typed workflow language, durable evidence/recovery, checked effects, and independent
Python/Rust IR validation. See the [full-language roadmap](language/ROADMAP.md) for
native execution, general programming constructs, and verification milestones.
This experiment does not change the status of the existing research claims.
