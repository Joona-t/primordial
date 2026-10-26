# Primordial

Primordial is a research project exploring whether **typed absence**, **explicit provenance**, and **recoverable compaction** can improve the reliability of long-horizon agentic systems.

This project begins from a philosophical claim and attempts to turn it into a formal, falsifiable systems program.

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
