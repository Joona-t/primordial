# Owner decision sheet — 2026-10-31 (round 4, phase B)

Written by Claude on `claude/primordial-language-continue` after round 4 phase A (commit `03fbe35`),
**before any implementation**. Every item below has waited for the owner through rounds 2–4; this
sheet gathers them in one place with their evidence, the options the lanes named, the cost of each,
and the default Claude would take if told "take your defaults". Nothing here is a completion claim and
nothing is built until the owner annotates and says "implement it all" (or names the items).

**Goal reset, 2026-10-31 (owner, in chat, after this sheet was written):** the goal is "an agent can write a
Primordial program for a real task, run it on a real model, be killed mid-run, and resume with nothing lost and
nothing duplicated", shown by VAL-E-LIVE and VAL-X-EVAL. Order of work: (1) live gate, (2) quiet benchmark,
(3) comparison VAL-X-EVAL against plain Python and one durable framework, (4) preprint draft. "No new repair rounds
on low defects until step 1 has a verdict"; lows are recorded in VALIDATION.md unless they block steps 1–3;
performance work only when it blocks a step, "the 1.25x target is parked, not cancelled". The owner's answers
below are quoted from that message; items without an answer stay at their default ("implement as defaults; do
not pause on them again"), in the order the reset gives.

How to annotate: write the choice after **Owner:** on each item, in your words. Leave an item blank
to take the default. Cross an item out to keep it open.

Phase A left the records current: `language/plan.md` ("Night session round 3", open items),
`language/VALIDATION.md` ("2026-10-31 — Night round 4, phase A"), `reports/round4_phase_a_2026-10-31.md`.

## A. Cross-engine envelope (reference CLI vs compiled binary)

### A1. argparse surfaces on the reference `run` family

Question: the reference parses `run` options with argparse; the binary with `cli.rs`. After repair 2 of
the perf lane (`host_options.py`, `Once`, parse inside the diagnostic boundary), 1 188/1 188 swept
shapes agree and 117/134 of the validator's grammar probe agree. What is left is argparse itself:

- **argparse's own refusals** keep usage text on stderr and exit status 2 on the reference, against a
  JSON `E_ARGUMENT` on the binary: an unknown option, a missing value, a value beginning with `-`
  (`--run-id -x`, `--timeout -nan`), an unambiguous abbreviation (`--dep 5`), and the
  `--inputs`/`--input-file` mutual exclusion. `reports/native_perf_r1_iter1_repair_2.md:109-113`;
  `validation/bench_scrutiny_r2_iter1_revalidation_r2/report.md:46` (iv).
- **Double faults** (`--fuel NaN --entry nope`: reference `E_BUDGET`, binary `E_ENTRY`): the reference
  judges the budget spelling before the entry lookup and input admission, the binary after. Same
  receipt `:95-104`.
- **Text mode**: without `--json` the reference prints `E_ARGUMENT at 0:0: Duplicate option` on stderr,
  the binary always prints the compact JSON document (it has no text mode). Report `:46` (v).
- **N2 budget order** (`--max-calls abc --timeout abc`: reference names calls, binary names the
  deadline): a pure ordering inside `budget_from_args` vs `cli.rs:365-376`. Report `:78`.
- NaN and the C0-whitespace cases (N1) are closed (boundary repair 3: 21/21; `host_options.py`).

Options:
1. **Catch argparse at the boundary** (default). Subclass the parser so `error()` raises
   `Diagnostic('E_ARGUMENT', <argparse's message>)`, set `allow_abbrev=False`, and let the existing
   diagnostic boundary print JSON and exit 1. Code and exit status then agree on every shape; the
   message text stays argparse's (recorded as a known difference, one pin per shape). Also reorder
   `budget_from_args` to deadline → output → calls (N2, one line). Reference only, no native change,
   no republish. About a day including pins on both interpreters.
2. **Replace argparse for the `run` family** with the shared `host_options` grammar so messages
   agree too. Larger surface (17 subcommands share the parser), the simplicity lane's inventory
   (41 option names, 76 `add_argument`) would move; the validators' option inventory is pinned.
3. **Document** the argparse envelope as a stated limit of the reference CLI and change nothing.

Double faults and text mode stay documented under every option: making the double-fault order
identical means admitting 16 MiB inputs twice on the pure path or letting the library accept text
budgets, and the binary has no text mode by design.

Default: option 1, with double faults and text mode documented in README and SPEC.

Owner (2026-10-31): **"Wrap argparse's own refusals as E_ARGUMENT on both engines so envelopes match; exit code 2 stays."**

### A2. `diagnostic.source` (reference prints the `.prm` path, binary `null`)

Evidence: `reports/boundary_r1_repair_2.md:68-69` (validator finding 3, `product_defect: false`);
every parity corpus sets the field aside by design (`bench_scrutiny_r2_iter1_revalidation_r2` "keys
sorted; `diagnostic.source` set aside"). Since O2 the binary carries its compile-time `entry_path`
(`main_entry(<ir>, Some("desk.prm"), dispatch)`), so it *could* fill `source` with that string.

Options: (1) **document** the field as "the path the engine loaded from; a binary loaded nothing"
(default, SPEC one sentence); (2) fill it from `entry_path` on the binary (native change, republish).

Default: document.

Owner:

### A3. `E_HOST_IO` OS strings

Evidence: same code, same order on both engines; the message is each host's OS text
(`[Errno 2] No such file or directory: '…'` vs `No such file or directory (os error 2)`),
`reports/native_perf_r1_iter1_repair_2.md:105-108`; the durable_policy tests already set it aside.

Options: (1) **document** (default); (2) normalise both to one spelling table (both engines, republish;
loses the OS detail users debug with).

Default: document.

Owner:

### A4. `E_LOCK_ENTRY` vs `E_LOCK_MISMATCH` for a foreign lock — closed, no decision

The round-2 difference (`validation/boundary_revalidation_r2/report.md:195`) was closed by O2 in
round 3: the binary now states its (file, root) pair and answers `E_LOCK_ENTRY` word for word with
the reference (`bench_scrutiny_r2_iter1_revalidation_r2/report.md:46`, O2, 20 cases). Listed so the
plan.md entry can be struck.

## B. Performance (VAL-C-BENCH fails honestly at 4.038x against the unratified 1.25x)

### B1. Durable `committed_output` is O(n²) on both engines

Evidence: `general_runtime.py:152-168` `_committed_output_bytes` re-reads every prior `derive` row
and loads each artifact closure on every `derive`; `durable.rs:523-557` `committed_output` does the
same (about 1M statement executions at 1000 events, `design/native-performance.md:212-216`). The
note explains why a memo keyed on row count was not taken: another process may alter already-read
rows, the case R2 in `design/runtime.md` is about.

Options:
1. **Fix both engines together, after a research note** (default): a running total kept in the
   journal (one column or one derived row per `derive`, written in the same transaction as the event,
   verified against the artifact length when the row is read), so the total is one `SELECT`. It is a
   three-engine schema change (legacy, reference, native) with a migration, the same class as
   `store_meta`. The note decides the column vs a recomputation-on-mismatch rule. Then one lane, three
   repair rounds, republish last. Durable geomean 2.26x is the gate's smallest gap, so this is the item
   most likely to move a published number.
2. Accept and document (durable workloads at 1000 events are the protocol's largest; nothing failed).

Default: option 1, research.md first, not before the quiet-machine baseline (B3).

Owner (2026-10-31): **"Fix on both engines together, after step 3"** (the comparison, VAL-X-EVAL).

### B2. Process-start floor (about 1.1 ms of 3.0 ms per small run)

Evidence: an empty `main` linking the runtime crate costs 2.8 ms of process CPU against 1.7 ms
without it, because `reqwest`/`hyper-tls` bring `Security`, `CoreFoundation` and
`SystemConfiguration` into every compiled program's load set, foreign calls or not
(`design/native-performance.md:205-211`, 30 runs, p50). Removing them for programs without foreign
externs means a per-program dependency graph: two build shapes, two notice bundles, two
reproducibility receipts.

Options:
1. **Feature-gate the provider and network dependencies** (default to research first): the emitter
   turns the `http` feature on only when the program declares a foreign HTTP extern; `compile`
   records which shape it built; the notice bundle and `test_reproducibility` run per shape. Design
   decision with a test-matrix cost; needs `research.md` before a plan.
2. Split the runtime crate (core / net) — same consequence, larger diff.
3. Accept the floor: it matters only to the n=1000 cases; at 100k the kernel (24x) dominates.

Default: write the research note; build nothing until the owner reads it. Lean: option 3 until the
kernel is under 5x, because the floor caps nothing the gate measures at 100k.

Owner (2026-10-31): **"Accept it for now; record the 1.1 ms in the perf design doc and move on. Revisit only if step 3 shows start time matters."**

### B3. Quiet-machine benchmark run — needs a window, not a decision

Every published run so far was under load (1.5–18 in round 2, 2.1–7.3 in round 3, 2.6–6.9 in round
4, `reports/arena_r1/apply.md:55`). The protocol's intervals are disclosed with the load; a quiet run
would tell whether the 4.038x [4.012, 4.064] is the machine or the runtime. Ask: name an idle window
on this machine (about 12 minutes, nothing else running) or say "use the mini" once `ashley-mini`
resolves again (it has not since 2026-10-29; 40 ledger rows are queued).

Owner (2026-10-31): step 2 of the goal reset: **"One protocol run with nothing else on the machine (load under 1.5 for the whole run, logged before and after). Publish it last."**

### B4. Perf iteration 2, item 2 — no decision needed

The emitter's per-literal `Vec::from([x])` (66 900 allocations in lists-100k,
`reports/arena_r1.md:145`) is the next measured item and is already authorised under the standing
"optimization permitted, three repair rounds per lane" decision. It will be bundled with C3 so the
native tree is republished once. Say here only if you want performance work to stop.

Owner (2026-10-31): **"Performance work only when it blocks one of those steps; the 1.25x target is parked, not cancelled."** B4 waits.

## C. Lock integrity (S13 corpus, round 4)

### C1. Q1 — three reference-only disk statements the records call "the one"

Evidence: `lock.rs:14-17` and `design/lockfile.md:315-318` say one statement is about the disk; the
simplicity validator counts four (absent phantom, symlink escape `E_LOCK_ESCAPE`, not-a-file
`E_LOCK_MISSING`, inode collision `E_LOCK_COLLISION`), `validation/simplicity_revalidation_r3/report.md:133`.
A binary given the same lock after the disk changes runs to `complete` (its embedded sources match).
`lock`/`compile --lock` refuse all four layouts up front; reaching them needs write access to the
package after locking.

Options: (1) **document the four and pin each with a `LockModuleStatements` row** (default; two
sentences plus three tests, no engine change; the `lock.rs` comment edit is a native-tree change, so
it rides with C3's republish); (2) make the binary refuse them (impossible: it reads no module file).
Also: should README's literally-true "the binary reads no module files" name them? Default: one clause.

Default: option 1 with the README clause.

Owner (2026-10-31): **"The binary refuses the same three disk lock statements as the reference."** (Implementation note: this needs a package root at binary run time, which `--lock` can supply; recorded as a design input for the lane, not re-asked.)

### C2. F2 — the reference's JSON parser is laxer than serde

Evidence: `json.loads` (`lockfile.py:91`) accepts `NaN`/`Infinity`, lone surrogate escapes and deep
nesting (about 985 levels on 3.11, unbounded on 3.15); `serde_json` (`lock.rs:72`) accepts none and
nests to 128. A hand-edited lock with `Infinity` in `imports` runs on the reference and is
`E_LOCK_INVALID` on the binary; at one depth on 3.11 the reference tracebacks
(`reports/lock_corpus_r1.md:195-243`, diff included there). `lock` never writes such a document. Held
by `test_lock_corpus` as an expected failure.

Decision needed on the **depth bound** (the rest of the diff is uncontroversial, reference-side):
(a) **one number on both engines** (default: 128, serde's default, by a lexical pre-scan in
`read_lock`; `lock.rs` unchanged); (b) unbounded on both (`disable_recursion_limit` plus a stack-safe
canonicaliser on the reference); (c) record `imports` as unexamined and accept the drift.

Default: apply the receipt's diff and (a) at 128. Reference only; flips the F2 row to passing.

Owner (2026-10-31): **"The reference adopts serde's JSON rules in read_lock; depth bound 128."**

### C3. F3 — the set statement's quoting of a module name containing `'`

Evidence: `lockfile.py:181` uses Python `repr` (double quotes when the name holds `'`),
`lock.rs:51-59` always single quotes (`reports/lock_corpus_r1.md:244-255`, two-line diff included).
No `.prm` source can declare such a module; only a hand-written lock reaches it.

Options: (1) **take the two-line `lock.rs` change** (default), bundled with B4 and C1 so the native
tree is republished once, last; (2) leave it as an expected failure.

Default: option 1.

Owner (2026-10-31): **"Fix at the next native republish (step 2)."**

### C4. L18 — check 18 has no test row

"Locked module is not a file" (a module path resolving to a directory) is in the written list as
`[unverified]`; a row needs the package to change under the test and is reference-only
(`reports/lock_corpus_r1.md` §5). Default: add the row with C1's three. No decision unless you object.

Owner:

## D. Documentation lows whose lane has spent its repair rounds (docs r3)

These need an owner go only because the docs lane's three repair rounds are spent
(`ops/decisions/owner-decisions-2026-10-27.md`, "Up to three repair rounds per lane"). All four are
in `validation/docs_revalidation_r3/report.md:221-250`; none blocked a step.

### D1. DOCS-R3-3 — zero-field constructor spelled `Read` or `Read()` (product question)

Evidence: `union Request { Read, Add(I64) }` (shipped `apps/inventory.prm:4`) and
`union Request { Read(), Add(I64) }` both check; `fmt` rewrites neither, `fmt --check` passes both;
use sites and patterns require `Read()` (`Read =>` is `E_PARSE`, `return Read;` is `E_UNBOUND`).
SPEC-v1 says "each construct has one spelling".

Options: (1) **`fmt` normalises the declaration to `Read()`** (default: the spelling use sites already
require; `apps/inventory.prm:4` and any shipped program change; a `Read` declaration becomes
`changed: true` under `fmt --check`, so programs formatted before this would need one `fmt`);
(2) normalise to `Read` (declaration and use then differ by design; say so in SPEC);
(3) document both as canonical and amend the "one spelling" sentence.

Default: option 1, grammar unchanged (both still parse), formatter and SPEC only, pinned in
`test_docs` and `test_editor`.

Owner (2026-10-31): **"`Read()` is canonical, `fmt` normalises, docs show one spelling."**

### D2. DOCS-R3-1 — one `E_LOCK_MISMATCH` message quoted for two conditions

README compile section and SPEC-v1 lock paragraph quote "Closure hash differs from lock" for both the
hash and the module-set case ("Closure differs from lock; unlocked: […], unused: […]"). One clause
each. Default: fix.

Owner (2026-10-31): **"The three remaining doc lows DOCS-R3-1/2/4: fix, one clause each."**

### D3. DOCS-R3-2 — SPEC-v1 "one exception" is two

A lock entry for a module outside the closure is `E_LOCK_MISSING` on the reference (disk check) and
`E_LOCK_MISMATCH` on the binary (embedded set). One clause. Default: fix (and fold in C1's count).

Owner (2026-10-31): fix, one clause (same answer as D2).

### D4. DOCS-R3-4 — "only a PEP 517 front end enforces that line"

`pip wheel --no-build-isolation` built with setuptools 79.0.1; the sentence needs "(with build
isolation, their default)". Default: fix.

Owner (2026-10-31): fix, one clause (same answer as D2).

## E. Small items carried since round 2

### E1. Pin `--target <host>` in `compile`

Evidence: `reports/compile_hardening_r1_repair_2.md:25-28,41,77`: a build through the explicit triple
hashes differently (`355d4aec…` vs `792861da…`), so pinning moves the reproducibility baseline and
forces a cold rebuild of the release graph in every cache. The stale-binary bug itself is closed
(`CARGO_BUILD_TARGET` cleared, Cargo's artifact report checked). What stays is a stated limit: a
`[build] target` in a Cargo config file still selects the triple.

Options: (1) **keep the stated limit** (default); (2) pin, move the baseline once, republish.

Owner:

### E2. `read_text` 1 MiB

Evidence: both engines judge at 1 MiB (`general_runtime.py:475-476`, `durable.rs:1045-1047`); the
16 MiB decision covered host *input* files only (`validation/boundary_revalidation_r2/report.md:101`).
Options: (1) **keep 1 MiB** (default; three engines agree, no user has hit it); (2) raise to 16 MiB in
both (two engines, republish, SPEC row).

Owner:

### E3. `trace` and a persisted diagnostic row

Evidence: `reports/trace_r1.md:124-128`: the one thing a trace cannot answer is why a run stopped on a
`Diagnostic` (code, message, position, last committed address); persisting it is a coordinated
three-engine schema change that belongs with the `store_meta` migration machinery (which now exists:
`meta-1`). Options: (1) **defer until B1's schema change, do both in one migration** (default);
(2) do it now as its own migration; (3) never (trace stays journal-only).

Owner:

### E4. A distinct `E_CONTRACT_SCHEMA` message for wrong `--inputs` keys

Evidence: "Unexpected or missing contract fields" is emitted both for a malformed specification and
for wrong input keys; README carries a hedge (`reports/docs_repair_3.md:241-243`). Reference only
(contracts are not native). Default: yes, "Inputs do not match the contract's parameters", README
hedge removed, pinned.

Owner:

### E5. Re-approval of proof-bearing approvals after the generator change

Evidence: `reports/tooling_hardening_r1.md:60-66`: every generated obligation changed by one line, so
approvals made before it fail `check` with `E_CONTRACT_APPROVAL` until re-approved; the committed
`reports/proofs_r2/inventory-obligation.lean` is the earlier generator's record. No approval artifact
ships in the repo (`init-authority` creates them per host), so nothing a user installs is stale.
Options: (1) **append a correction note to `proofs_r2.md` naming the new `proof_sha256` and leave
the historical `.lean`** (default; evidence is never edited); (2) also commit a fresh
`prove --output` beside it under a new name.

Owner:

### E6. A durable home for Lean (and the shared Cargo target)

Evidence: `/private/tmp` was wiped by the 2026-10-28 reboot (`VALIDATION.md:350`); Lean 4.35.0
(2.8 GiB) and the shared Cargo target live there again; the receipt
`ops/lean-toolchain-receipt-second-machine.json` says "temporary location". Options:
(1) **`~/.local/share/primordial/` for both** (default: `lean-4.35.0-darwin_aarch64/` and
`cargo-target/`; receipt and `AGENTS.md` paths updated, written as `~/…`, never an absolute home
path); (2) a path you name; (3) leave them in `/private/tmp` and re-provision after each reboot.

Owner (2026-10-31): **"~/.primordial/toolchains, with the receipt updated."**

### E7. Partial notice bundle directory after a refused `notices` run

Evidence: carried since `license_scrutiny_r1` defect 4; every refused case leaves the output directory
it created (`reports/licensing_closeout_r1_repair_2.md:89-91`). Options: (1) **remove on refusal the
directory this run created, never a pre-existing one** (default; the concurrent-writer refusal
"Notice bundle output already exists" is unaffected); (2) document as is.

Owner:

### E8. VAL-E-LIVE and VAL-X-EVAL

Still "Not tonight" (2026-10-27). Both need live model calls on your subscription; the agent-facing
claim is unproven end to end until they run. Options: (1) **stay excluded** (default); (2) name a
session for them (about one evening; `PRIMORDIAL_LIVE_TRIAL` is set only by you, in that session).

Owner (2026-10-31): **"VAL-X-EVAL and VAL-E-LIVE are no longer excluded"**; step 1 authorises VAL-E-LIVE with `PRIMORDIAL_LIVE_TRIAL=1`, local `claude` and `codex` subprocesses only, no paid API; step 3 is VAL-X-EVAL.

### C5. Native `derive` retry at restart (queued for the next republish) — **done 2026-11-04 evening**, republished last

Added 2026-11-04 after the owner's "Add derive retry" decision. The reference runtime now retries a receipt-less model-call intent once
its holder is gone (`general_runtime.py` `_derive`, `holder_alive`); the binary still refuses (`durable.rs:619`) and records neither
`attempts` nor `holder`, as does the benchmark baseline mirror (`benchmarks/baseline/src/bin/durable.rs:221`). Options: (1) **port with the
next native republish, together with C3-style items, and republish last** (default; the identity guard re-stales the quiet publish on any
`native_src` edit); (2) port now and republish now on a loaded host. The port needs: `attempts` and `holder` in the intent JSON (`pid`,
`token`), a `kill(pid, 0)` liveness check plus a process-local live-host table, the budget as the sum of attempts, and the native tests
`test_native_transport_integration` 125/130 and `tests/native_durable/run.py` 193/247 flipped to the new rule.

## Build order if the defaults stand

1. Reference-only, no republish: A1, C2, D2–D4, E4, E5, E7 (one lane, one commit each or grouped).
2. One native republish, last: B4 + C3 + C1's `lock.rs` comment + D1 if it touches the emitter (it
   does not; formatter only), then `run.py --fresh-root-targets --publish`.
3. Research notes before any plan: B1 (with E3), B2.
4. Yours: B3 window, E6 path, E8.

Every lane keeps the standing rules: branch only, no PR, three repair rounds, records updated in the
same commit, "not independently validated" until a validator says otherwise.
