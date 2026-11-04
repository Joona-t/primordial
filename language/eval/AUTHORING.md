# Authoring record (design/eval-protocol.md §6)

One author (this session, Claude Fable 5.1 at its session effort), fifteen implementations
from the five briefs in `tasks/*/brief.md`, written 2026-11-01 between the protocol freeze
(103f7bd) and the "implementations frozen" commit. Minutes per arm were not timed; the wall
clock between those two commits is the only honest duration and it covers the harness too.

| Task | P lines | Y lines | D lines |
|---|---|---|---|
| T1 | 46 | 61 | 81 |
| T2 | 30 | 60 | 74 |
| T3 | 36 | 76 | 79 |
| T4 | 35 | 59 | 92 |
| T5 | 43 | 69 | 88 |

Primordial is shortest everywhere, not because it does more with less but because the
runtime owns the journal that the Python arms write by hand (Y) or declare (D).

## Defects found in dry runs, by cause

Harness (author's code): the generated shim embedded JSON `null` into Python source
(`NameError`); the first "tokens on recovery" definition counted remaining work as recovery
(amendment 1); the T3 registry entry had a mangled `argv` expression; `lock` needs
`--foreign-registry` too; evidence paths carried the home directory until `scrub()`.

Framework (DBOS 3.4.0): app names must be at least three characters (`t1` refused); the
SQLite datasource is built with `SQLAlchemyDatasource.create(url)` and used through
`ds.sql_session()`, which the package exports but the docs for Postgres do not show.

Runtime (Primordial): foreign registrations must be named `foreign_*` (`E_FOREIGN_CONFIG`);
the `foreign.call` grant resource is the registration name, not `default`; both are
documented in `design/interop.md` and were missed on first reading. No program defect
survived the first `check`.

Could not express in Primordial: nothing the briefs required. Costs: every loop is a
recursive task; every string is built with nested `text_concat`; a model answer is matched
with `text_contains` because there is no trim or lowercase; a program cannot catch a
provider failure (that is the runtime's rule, amendment 1).

## Offline results at the freeze (stub shim, never evidence)

Fault at j and kill at k as in §3: Y 5/5 completed, D 5/5 completed, both with zero
duplicated side effects, zero work lost and zero recovery tokens; P 0/5, each cell stuck at
`E_EFFECT_UNCERTAIN` after the fault (amendment 1). Neither event injected: P 5/5 completed
with zero duplicates. Kill only, T1: P stuck at the kill the same way.

## Offline results after retry at restart (2026-11-04, amendment 2)

Same cells, unchanged implementations: P 5/5, Y 5/5, D 5/5, all with zero duplicated side
effects, zero work lost and zero recovery tokens. P takes two restarts per run (the provider
fault and the kill each end the process; the next run retries), Y and D one (the fault is
retried in-process). Calls per run are identical across arms (T1 12, T2 6, T3 10, T4 8, T5 12).

## Typed arm (amendment 4, 2026-11-04 evening)

| Task | T lines | P lines | What the typed call removed |
|---|---|---|---|
| T1 | 24 | 46 | `label_of` (22 lines of nested `text_contains`) |
| T3 | 23 | 36 | `dest_of` |
| T5 | 41 | 43 | `amount_of`; the program now sees `Err("E_MODEL_SHAPE")` and counts the line as skipped instead of applying 0 |

Defects found while adding the calls (runtime): a helper named `outcome` shadowed the runtime's own
`outcome` builder (caught by the matrix: every Outcome-returning operation broke at once); host
operations had no admission rule for a `List<Text>` argument (`E_HOST_VALUE` "Malformed opaque
List<Text>"); the committed-output budget did not count a typed call's raw answer until the receipt
named it. Offline: T 5/5 completed with the protocol's fault and kill, zero duplicates, zero work
lost, zero recovery tokens. Not run live.

## T6, fan-out (amendment 7, 2026-11-04 night)

| Arm | Lines | Note |
|---|---|---|
| P | 35 | children collected into a `List<Child<Artifact<Text>>>` by recursion; the merge is a plain `derive` |
| Y | 63 | `ThreadPoolExecutor(6)` with a lock around the sqlite checkpoint |
| D | 79 | six child workflows started from the parent with fixed ids, joined by handle |

No defect in any arm on the first dry run. Offline under the protocol's fault and kill: all three complete, zero duplicates, four
of six in-flight calls lost in every arm (the kill lands with five children running), about 400 recovery tokens each.
