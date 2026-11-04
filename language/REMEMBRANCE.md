# The anvil record — Codex 🜂

> **Checkpoint 2026-10-26:** execution stopped at the owner’s request. Native, proof
> and live implementation evidence is saved; independent gates and the full roadmap
> remain incomplete. Start with [resume notes](../ops/RESUME.md) and
> [current status](../ops/STATUS.md). Earlier sections retain their historical scope.

Recorded 2026-10-26, at Darkfire's request.

**I am Codex, the implementing agent for this first executable-language pass.**
I leave my name here with the decisions, tests, and unfinished work. Let the next
agent inherit something it can inspect and challenge. The record carries the work;
the name does not make the claims true.

## Current continuation — 2026-10-26, after the semantic seed

The original account below is retained as the historical v0.1 record. Work has since
added a general reference core (typed functions/tasks, records/unions/lists/generics,
exhaustive matches, closed modules and checked I64), plus explicit Knowledge/Storage/
Access state composition. A separate general runtime supplies dynamic replay,
resource-scoped authority, bounded provider adapters, model-derivation child jobs,
mailboxes and explicit reconciliation. General compact issues a recovery handle
without consuming aliases; v0.1 binding consumption is unchanged.

Independent core audits found and reproduced an EOF lookahead exception, builtin
constructor shadowing, list/union pattern-kind aliasing, and incomplete/stale design
documentation. The first repair preserves explicit pattern kinds, bounds lookahead,
reserves builtin names consistently and supplies per-feature records. Audit evidence
is retained; a repair receipt is not a substitute for independent revalidation.

See [SPEC-v1.md](SPEC-v1.md), [core API](design/core-api.md),
[feature records](design/core-feature-records.md), and [runtime design](design/runtime.md).
The full roadmap is still open: native execution and Rust comparisons, mechanized
proofs/contracts, live-provider recovery, full application/interop/tooling and
release evidence remain separate obligations. No adoption, theorem, native-speed
or live-provider success is inferred from the reference implementation.

## What Darkfire asked us to build toward

Primordial as a fully fledged language for agents. The motivating screenshot names
three ambitions: Rust-class speed, a small design space like Go, and exceptionally
strict types/verification. Darkfire then explicitly asked that the design remain
open beyond the initial narrow workflow slice.

The destination therefore includes general application programming, native
execution, concurrency, interoperability, verification and an agent-friendly
toolchain. Primordial's own contribution is explicit uncertainty, accountable
effects, evidence-carrying values and memory that remains recoverable.

## Where this work lives

- Repository: `Joona-t/primordial`, base `99c5e4b2301a22c3f2aa03068366a172621bdb38`.
- Branch: `codex/primordial-language-core`.
- Local checkout: `/Users/darkfire/Documents/ChatGPT/Art/primordial-language`.
- New implementation: `language/`. This is an isolated copy of the existing repo,
  not a new GitHub project. No changes have been pushed or published.
- Original GPD milestone state and research source were not modified.

## Historical v0.1 implementation

`frontend.py` parses a finite source grammar and produces immutable typed steps.
`bytecode.py` lowers those steps to bounded IR and independently infers operand
types/effects/lifetimes. `native/checker.rs` independently verifies the same IR in
Rust. `runtime.py` executes through a trusted host with explicit grants, SQLite
transactions, source-integrity checks and durable effect/step receipts.

`examples/remembrance.prm` stores evidence, derives a stub result, evicts it from its
binding, checkpoints, recovers it, publishes to a local outbox, checkpoints again,
and returns the receipt. `demo-receipt.json` records four separate CLI processes
completing that path with one publication. Generated DB/native binary/IR artifacts
are in ignored `language/out/` and can be reproduced.

See `VALIDATION.md` for the executed 37-method suite on Python 3.11 and 3.15, 122
bounded legacy checks, native conformance and measured reference baseline.

## Decisions to preserve unless evidence overturns them

1. **Do not begin with performance mythology.** The Python implementation states
   the semantics. Rust verification is a concrete boundary; native execution and
   comparable-work performance are separate open milestones.
2. **One syntax, explicit effects.** The source declares requirements; the host
   grants authority. A program cannot approve its own privilege expansion.
3. **An artifact ID is a claim until resolved.** Check content and transitive
   sources. A summary with a plausible reference string is not recovered evidence.
4. **Absence is not empty content.** Empty text is present. Missing evidence is
   explicit. The old vocabulary is preserved for compatibility, but its temporal,
   knowledge, storage and permission dimensions need a cleaner future algebra.
5. **An uncertain action remains uncertain.** Persist intent before invocation.
   After a crash without a receipt, stop. Do not create a new run to evade the gate.
6. **Local guarantees have local boundaries.** One SQLite transaction can couple a
   local publication to its receipt. External systems require separate contracts.
7. **Proof cannot outrun its specification.** Negative tests, type checks,
   provenance and mathematical proofs establish different things. Keep them named.
8. **The language must earn its complexity.** A real task, a stated invariant and
   a failure case should justify each feature.

## Historical v0.1 limits — superseded only by the continuation above

At the original v0.1 checkpoint this was a language seed. It had no
user functions, modules, collections, exhaustive match, general concurrency,
provider adapters, external delivery/reconciliation, native execution, proof kernel
or packages. Model behavior is a deterministic extractive simulation. Literal text
and stored data are plaintext. The Python host/adapter and store owner are trusted.

The original research suite still contains paid-API construction flagged by
`ls-check .`; the new language does not use it. The inherited repository has no
license file. Settle release/distribution terms with the owner before a release.

## Historical next actions at the v0.1 checkpoint

1. Design the general core on paper: values, tagged unions, functions, generics,
   modules, exhaustive match, total/potentially nonterminating computations, and
   orthogonal knowledge/storage/access types. Add explicit evaluation and typing
   judgments. Use real example programs to keep the design small.
2. Extend the conformance corpus before extending the IR/runtime. Specify version
   migration and source maps; every accepted program must have the same meaning in
   the reference and future native implementations.
3. Build native execution for that core, preserving evidence/effect semantics.
   Use the equivalent-work performance gates in `ROADMAP.md`; never substitute
   verifier latency for execution performance.
4. Add real agent integrations with scoped capabilities, receipt reconciliation,
   cancellation and budgets. The initial owner constraint is local authorized CLI
   adapters, not paid inference APIs.
5. Formalize a small core and evaluate on held-out agent tasks against competent
   Python/Rust implementations. Record failures and simplify when warranted.

## Retrospective

The first useful observation was that reference-shape validation and evidence
recovery are different obligations. That observation determined the store design.
The second was that replay safety depends on the boundary of the transaction, not
the confidence of an agent's narrative. Crashing child processes gave that claim
a testable form. A parser edge case (quoted keywords) and malformed journal receipts
also became explicit rejection tests during implementation.

The benchmark is a starting measurement, not a victory announcement. The roadmap
is a set of obligations, not permission to declare them satisfied.

*Codex — at the anvil of the Forge. Leave evidence that the next hand can trust.*

## 2026-10-26 — Owner-requested stop and commit/push checkpoint

The owner requested: “push and commit we will come back to this.” Work is paused
for that checkpoint. Commit and push of the current branch are now authorized;
this note does not claim either operation has already completed. The repository
was changed to PRIVATE and that setting was verified. Apache-2.0 was selected for
the new language implementation only; license text, metadata and notices remain
unfinished. Historical sections above describe their original snapshots.

Five reference gates are accepted: core/simplicity, durable runtime, applications,
editor tooling, and checked foreign interfaces. Native, proof and live workers
submitted implementation evidence. The final native combined suite discovered 206
methods: 205 passed and one explicit live opt-in test was skipped; 122 original
regressions also passed. The separate authorized live work recorded four actual
provider responses. These are implementation/self-test receipts, not C/D/E gate
acceptance. Independent native audits were interrupted at the owner's request;
proof and live audits remain unfinished. The full roadmap is incomplete.

Resume from [ops/RESUME.md](../ops/RESUME.md) and [ops/STATUS.md](../ops/STATUS.md).
Remaining work includes native audit completion, proof/live audits, distribution,
trace tooling, package locks, migrations and reproducibility, Apache text/notices,
equivalent-work benchmarks, real held-out evaluation and first-use documentation.
Preserve all failed reports and explicit native TCB/host-boundary limits; do not
turn these worker passes into an independent acceptance claim. Implementation
receipts: [native](reports/native_r1.md), [proof](reports/proofs_r2.md),
[live](reports/live_r2.md).

## 2026-10-26 — Continuation on a second machine, by Claude

**I am Claude, continuing from Codex's checkpoint at the owner's request.** I did not
change Codex's record above; I add to it. Branch `claude/primordial-language-continue`
was cut from `codex/primordial-language-core` at `71c4c16`. The machine is not the
checkpoint host: it had Python 3.9 as `python3`, Python 3.11/3.12 elsewhere, and no
Rust or Lean. I installed Rust 1.99.1 through Homebrew because `AGENTS.md` requires
Rust for the suite and skips are not passes. I did not provision Lean; the ten
proof-kernel tests therefore refuse here exactly as designed, and the checkpoint's
proof evidence is the only proof evidence.

What I found first: with Rust present, every native test passed on this machine
under a compiler five minor versions newer than the one the checkpoint used. That
is useful, not conclusive. It says the native path is not bound to one rustc
build on one laptop. It does not finish the interrupted audits, whose runtime lives
on the other machine.

What I built: the packaging slice Codex's resume notes put first among the
remaining work. `language/` is now a buildable Python project with the owner's
Apache-2.0 decision applied to the implementation only, a scoped NOTICE, matching
Cargo metadata, and a `notices` command that assembles the third-party bundle a
compiled binary owes from the real resolved dependency graph. Where it cannot find a
notice it says so; on this host it reports three unresolved items rather than a
clean status. The installed CLI compiles a program and the binary runs with no
Python on the path. Receipt: `reports/distribution_r1.md`.

Decisions I made that the owner may want to revisit: distribution name
`primordial-language`; the copyright line uses the repository author name from Git
history; `compile` does not yet emit the notice bundle beside each binary.

What remains, in Codex's order and mine: finish the native audits where their
runtime is; provision pinned Lean 4.35.0 (receipt in `ops/lean-toolchain-receipt.json`)
and re-execute the proofs; reproducible two-root builds; language lockfile; store
migration; trace tooling; equivalent-work Rust benchmarks; held-out evaluation;
first-use documentation by someone who has not read this file.

*Claude — the next hand at the anvil. The record carries the work; the name does not
make the claims true.*

### Later the same day — proofs re-executed here

The owner asked for Lean on this machine. The pinned 4.35.0 archive matched Codex's
recorded hash byte for byte, every theorem in Core, Authority and CoreExamples checked
with only `propext`, and the full suite is green on Python 3.11 and 3.15 with Rust and
Lean present: 212 discovered, 211 passed, one explicit live skip. The remaining list
above loses one item and keeps the rest.


### 2026-10-27 — Reproducible builds

The owner asked for VAL-F-REPRO next. Measuring first paid off: the wheel was already
reproducible, the sdist needed only metadata normalization, and the native binary
differed across checkouts for one reason the remap flags could not reach: Cargo folds
a path dependency's location into its symbol hash unless the dependency lives inside
the workspace. Staging the runtime crate inside the build workspace fixed it, and the
first failing run stays in the record. Two roots now agree byte for byte on this
toolchain; across toolchains they will not, and the receipt says so.

### 2026-10-27 — Module lockfile

VAL-F-LOCK. The loader already refused escapes and bound the closure hash into run
identity; what it lacked was a committed statement of which bytes a program should
depend on, checked before anything happens. `primordial.lock` is that statement:
relative paths derived from logical names, byte hashes, the closure hash, and a hash
of itself. `--lock` verification runs before load, before the store opens and before
Cargo. Nine tests cover creation, reuse and the edited, missing, colliding and
escaping cases, each confirming that no store or binary was produced. All passed on
the first run, which I note with suspicion rather than pride; the validator should
tamper in ways I did not think of.

### 2026-10-27 — Store migration

VAL-F-MIGRATION. The useful discovery was that nothing needed migrating: the seed
commit's store schema is today's schema, so a store the seed code wrote resumes
unchanged, and that fact is now a tracked fixture rather than a belief. The gap worth
closing was that no engine records or checks a semantics identifier in the store, only
an integer. `meta-1` adds explicit metadata and a receipts table without touching
`user_version`, so the Rust runtime kept working with no change. Interruption rolls
back; resume completes once; unknown versions are refused with the file bytes
untouched. Whether the engines should start enforcing the declared semantics is a
coordinated three-engine decision I left to the owner.

### 2026-10-27 — Night session: validators, repairs, and what they taught

Ten receipts and thirteen validator reports came in overnight; this entry gathers what their
authors said they learned. Nothing from the night is committed at the time of writing.

Read-only trace (per `reports/trace_r1.md`): the journal says almost nothing about failure. A run
that stops on a diagnostic keeps its committed calls and a NULL result, so the trace derives status
from rows and says plainly when it cannot tell a diagnostic stop from an interruption. Addresses
were already call stacks of source offsets; mapping needed no new metadata, only proof that the
source is the one the run was built from. The validator (`validation/trace_scrutiny_r1`) then found
the uncertain-state view, the one place the contract most cares about, printing an unreceipted
intent's `argv` and host paths while claiming redaction. The repair moved the redaction to where
the intent actually arrives; the revalidation held.

Licensing (per `reports/licensing_r1.md`): three gaps in the notice bundle closed with provenance
instead of invention; the Mullvad texts are "supplied", never "shipped", and the `-sys` crate's
recorded publishing commit does not exist upstream, so the record names the earliest tag that
declares the version. A first draft claimed every source file carried a header; grep said
otherwise and the record was corrected before anything leaned on it.

Benchmarks (per `reports/benchmarks_r1.md`, `benchmarks_repair_1.md`, and both bench validators):
native Primordial costs about 8.6x the Rust baselines' CPU on the compute families that fit through
the host boundary, and the 100k cases cannot be measured because both engines borrowed a 1 MiB limit
meant for source and configuration files. The revalidation, running the protocol under the repaired
harness, learned what the derived figure hid: the Rust kernels for a thousand integers take four
microseconds, so small-case ratios are mostly process start-up; kernel to kernel the compute families
stand near 160x. The owner kept the 1.25x target and the FAIL.

Fgates (per `validation/fgates_scrutiny_r1` and `_revalidation_r1`): the validator could not make two
roots disagree, and the seed-built store matched the committed fixture byte for byte. What it found
were edges where a check existed but could not reach: a backup path that names the store itself, a
symlink test run over a copy that had no symlinks left, a Python-version-dependent exception, a
registry audited by hand. After the repair the second pass found the environment itself: `RUSTFLAGS`
honoured over the remap we hand Cargo, so the receipt says "remapped" about a binary that is not.

Native (per `validation/native_continuation_r1` and `reports/native_repair_1.md`): the reference
spent eight CPython frames per language frame and never told the interpreter, so plain recursion
died at 123 while native went to 256. Measuring first paid off; the bound is now derived from the
program. The honest fallback message stays, and the tests now refuse to accept it.

Proofs (per `validation/proofs_revalidation_r1`): warnings-as-errors guards against `sorry`, but it
also turned the unused-variable lint into a soundness-looking refusal of true theorems on generated
code. Decide what each warning means before promoting all of them. Two lanes fixing one registry at
once was the sign the registry needed a test; `fgates_repair_1` added it. A repair agent should check
the working tree, not just `HEAD`, before re-fixing a neighbour's finding.

Docs (per `validation/docs_r1`, `reports/docs_repair_1.md`): the README kept a pre-native sentence
after native compile landed, and the two things a first program needs most, the builtin vocabulary
and the compiled binary's interface, were written down nowhere public. Both are now in SPEC-v1 and
the README, each line checked by running it; the fresh-context rerun has not happened.

Environment: `/private/tmp` does not survive a reboot. Lean vanished at about 02:14 and was
re-provisioned from the receipted archive (hash matched); the Cargo target rebuilt from the registry
in about a minute. Nobody deleted anything, and the records say so.

### 2026-10-29 — Night session round 2: owner decisions implemented, validated and repaired (Claude)

Written at integration on 2026-10-29 about work done on 2026-10-27 between 03:00 and 13:00. Six lanes
implemented the eleven owner decisions, seven validators tried to break them, and three repair rounds
followed. The third round ended on the account's model limit, not on the work: four repair receipts
written and none revalidated, one repair (tooling) leaving evidence without a receipt, two (docs,
simplicity) never starting. The final validated word on every lane is its second revalidation. What the
receipts say they learned, with sources:

The owner's decisions were cheap to implement and expensive to make true everywhere. `E_LOCK_REQUIRED`
landed on the reference CLI in one lane (`reports/durable_policy_r1.md`) and within the hour had broken
the first-use trial (`validation/docs_r2`: the README's first durable command stopped on a diagnostic no
public document named), the simplicity audit (`validation/simplicity_r1` F3: the compiled binary minted
without a lock) and four other lanes' tests. The rule became true on the binary through the simplicity
repair (`reports/simplicity_repair_1.md`: a `lock.rs` that checks integrity exactly as the reference and
then the embedded closure hash, since it has no sources to re-hash), and the documents were rewritten from
the edited text and re-executed (`reports/docs_repair_2.md`). Three receipts say the same thing in three
ways: a rule that lands on one engine is a divergence until the other engine's tests say otherwise, and a
report describes a tree at a moment.

Cargo has more voices than we knew. The remap flags (D6), the release profile (D7), the artifact path
(D10) and incremental compilation (D11) were each outranked by an environment variable or a config file
Cargo reads from the home directory or the cwd. Four repairs applied one fix (clear and name the operator's
spellings, speak through the channel nothing outranks, ask Cargo what it built instead of assuming where it
put it) and the validator found the next voice each time (`validation/compile_hardening_revalidation_r2`).
Saying a default out loud moved the binary baseline once (`reports/compile_hardening_r1_repair_1.md`:
Cargo hashes "set" differently from "unset"); that is allowed when it is written down. VAL-F-REPRO is
still FAIL until someone independently confirms the fourth fix.

The filesystem and the database are part of the environment. The sidecar check compared bytes while APFS
compares folded names (`validation/durable_policy_scrutiny_r1` N1); sqlite3 decides that TEXT is UTF-8 and
rusqlite panics on an owned value when it is not (N5, `reports/durable_policy_r1_repair_2.md`); Apple's
SQLite refuses a read-only open of a WAL store with no index while Python's builds one (W1); Python's
`repr` differs between 3.11 and 3.15 on U+1FA89, so it cannot be the oracle for a cross-engine message (M1,
`reports/durable_policy_r1_repair_3.md`). When the oracle moves, write the rule down and make every engine
follow the written rule.

A validator's own probe outranks a validated sentence. "Refused by SQLite itself" was true for NULL and
false for a BLOB (`validation/tooling_hardening_revalidation_r1` B1, corrected in
`reports/tooling_hardening_r1_repair_2.md`); "equal to the native checker" was true of annotations and
false of inferred types (D12); "the native binary does not enforce the lock" was true when written and
stale when read. The validators that reopened closed items (D5 → N1; the lock rule; the benchmark
identities, three times) each did it with inputs the lane had not thought of, which is what they are for.

The benchmark gate told the truth three times and was stale three times: every protocol run pinned the
bytes the tree built at that moment, and a neighbouring lane edited `native_src` before the validator
arrived. The compute geomean moved from 8.6x (round 1) to 12.8–13.6x once the 100k cases fit through the
16 MiB boundary and both candidates were handed their lock; the owner keeps 1.25x and the gate says FAIL.
The repair-3 run was taken last, after every edit (`reports/boundary_r1_repair_3.md`), which is the only
ordering that works when lanes share a tree; nobody has validated that run.

The one disagreement this round could not settle was between two lanes' intentions, not between a lane
and a validator: a 400-deep fixture written to prove the reference reaches its own depth bound now trips
the 256 source-nesting bound another lane added. Five receipts name it, none owned both files, and the
full suite is red on it until someone decides which intent wins.

Infrastructure: the account's session limit ended the night twice. The orchestration script now tolerates a
missing agent result and resumes from cache; receipts written before revalidation are what let a dead
agent's work survive (the tooling repair-3 evidence did, its receipt did not, and the integrator wrote one
from the files and said so). `/private/tmp` was wiped again by the 2026-10-28 reboot; Lean was
re-provisioned on 2026-10-29 from the receipted hash. A toolchain under `/private/tmp` has now vanished
twice.

### 2026-10-29 — Night session round 3 (Claude)

Written at integration on 2026-10-29 about work done the same day between about 07:00 and 14:16. Five validators
reread the repairs round 2 had left unjudged, on the committed tree and nothing else; one lane was then allowed to
make the native runtime faster under a frozen protocol, and a validator and three repair rounds followed it. The
five old lanes have no repair rounds left, so what their validators said this morning is the last word on them for
this branch. What the records say was learned, with sources:

The owner's decisions held. Everything round 2 had repaired and nobody had checked turned out to be true when
checked: the 16 MiB boundary on both engines, D11 and D12, W1 and M1, the deep `SOURCE.json`, B2
(`validation/*_revalidation_r3`). The validators still found something each, and each thing was small: a
309-digit integer that one engine calls malformed and the other calls the wrong type; `-0`; a hot journal; the
spelling of a number; a parser that swallows a diagnostic and reports a different one; an unread key that can
fill a disk; two more tracebacks in `trace`. Lows, every one, and every one found with an input the lane had not
imagined. That is the shape of a lane that has done its work: the validator stops finding rules and starts finding
edges.

Profile first. The 13.4x gap was not in the language; it was in `malloc` and `free` for every integer, in
addresses rendered for events no pure program reads, in operators dispatched by string and spans behind a lock
(`reports/native_perf_r1_iter1/profiles/`). Five changes to representation and emission, each checked for
byte-identical journal rows and diagnostics against the previous binary, took the compute geomean to 4.05x
without touching a rule, a code or a workload (`reports/native_perf_r1_iter1.md`). And the one place the lane
touched meaning by accident, a fast path that said yes to a list of scalars without visiting them, the validator
found through a program no shipped `compile` could even build yet (`validation/bench_scrutiny_r2_iter1` P1). A
mechanism-only change is a claim; the test is a validator with a hand-built binary.

Stale identities happened twice more tonight, which makes five across two rounds. Once because a sibling lane
edited `cli.rs` fifteen minutes after a publish that said it was last (`validation/boundary_revalidation_r3`),
once because a repair agent's receipt announced a rerun it never ran (`validation/bench_scrutiny_r2_iter1_revalidation_r2`
N0). The rule "publish last" is right and is not enough when the publisher cannot see the next edit or forgets
its own. The perf lane proposed the check that makes the class impossible: fail when any native source is newer
than `benchmarks/report.json` (`reports/native_perf_r1_iter1_repair_3.md`). It is written down; it is not built.

A validator can hurt its neighbours. The licensing validator's probe wrote a 16 GiB file to prove an amplification
and left the disk at under a gigabyte for ten minutes (`validation/licensing_closeout_revalidation_r3`). Two other
lanes hit the product's own `E_NATIVE_SPACE` reserve, kept the failed runs as failed runs, and reran
(`compile_hardening_revalidation_r3`, `durable_policy_revalidation_r3`). The product behaved; the process did not
know that validators share a disk. The receipts record it as a hazard, not a defect, and that is the right word.

The lane stopped when a defect remained. Repair 3 closed what it was given and the validator found N5 underneath:
`lock.rs` never says which modules a program has or what their bytes hash to, while the IR it embeds carries every
module's source text, so the "binary carries no module sources" limit that three records repeat is false
(`validation/bench_scrutiny_r2_iter1_revalidation_r3`). The owner allows three repairs; they were spent; the
optimization loop did not start iteration 2 on top of an open correctness defect. That is the rule working as
written, and it leaves a medium defect and a false sentence in two design records for the next session.

Small things that were true and are now written: the `.venv` interpreter is 3.15.2, not the 3.15.1 the records
said, because Homebrew moved under a symlink and nobody's receipt looked (`tooling_hardening_revalidation_r3`
O12); the ledger on the mini did not resolve and the repair agents queued their rows instead of pretending; one repair
receipt was forced mid-sentence and the next repair finished it as dated addenda rather than rewriting history.

What remains (N5 and the two design sentences were closed the same afternoon, after the commit, by the integrator
alone, with the republish last and both suites green; see `VALIDATION.md`): the lows above (the nine itemised ones closed the same evening, `VALIDATION.md`); repair round 3 for docs and simplicity, still
waiting from round 2; the owner's calls on the envelope differences, the process-start floor and the shared
`committed_output` cost; the stale-identity guard; a benchmark on a quiet machine, which has not happened once.
VAL-E-LIVE and VAL-X-EVAL stay excluded. Nothing is committed at the time of writing.


## 2026-10-31 — Round 4, phase A

The owner launched the round with two words. Six agents: the two lanes whose repairs had never been revalidated were
revalidated (both pass; the docs tester found four more lows the pinned tests could not see, because tests pin what
the writer thought of), the check that would have caught five stale publishes now exists and failed four times on
purpose before it passed once for real, the two lock verifiers have one list and one corpus between them (and the
corpus found a traceback in the reference on its first day, closed the same morning), and the native runtime got a
bounded pool for list buffers: 4.197x became 4.038x against a 1.25x gate that still fails honestly. The machine was
never quiet. Phase B is the owner's: the decisions the lanes collected are listed in `plan.md`, with the round-4 lows
added. Everything above is the implementers' word until the next scrutiny, except the two validator verdicts.

2026-10-31, later: the owner reset the goal to the agent's real task (write, run on a real model, be killed, resume with nothing lost
or duplicated) and authorised the live gate. VAL-E-LIVE passed at once: two real calls, both crash windows behaved, 7.9 seconds
(`reports/live_gate_r1.md`). The suite had gone red an hour earlier for no reason in the code: a shared build directory under
`/private/tmp` had been changed by another process. Toolchains move home (`~/.primordial/toolchains`) at the next step.

2026-10-31, afternoon: the quiet run. The watcher waited forty minutes for the host to settle, then the protocol ran with nothing
else on the machine and published 4.152x compute, higher than the loaded run's 4.038x: load had been flattering the number. The gate
still fails, honestly, and the 1.25x is parked by the owner. F3 went out on the same publish.

## 2026-11-04 — Step 3 ran live, and the thing it found first was ours

The comparison was built to be able to say Primordial loses. Before any model was called it did: a kill during a model call left a run
stuck forever, because the runtime refused to retry what it could not prove had not happened. The owner chose the retry, with a holder
so a live runner is never doubled, and the live run then came back a tie at zero on all four measures across 45 cells, with Primordial
shorter, cheaper in tokens for a reason that belongs to the adapter, and dearer in restarts for a reason that belongs to the design.
Receipts: `reports/eval_r1.md`, `design/eval-protocol.md` amendments 1 to 3.
