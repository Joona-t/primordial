# Summary

Lane: documentation repair, round 1 after the second independent VAL-F-DOCS trial
(`validation/docs_r2/report.md`, verdict FAIL, eight defects). Date 2026-10-27. Agent: Claude.

The blocking defect was that every documented durable walkthrough for a general program
(README `notes.prm`, apps/README inventory and worker) fails on its first command with
`E_LOCK_REQUIRED`, a rule the owner decided tonight ("Require --lock for new identities",
`ops/decisions/owner-decisions-2026-10-27.md`) and that the runtime lane implemented while
no public document named it. All eight defects are now addressed in `README.md`, `SPEC-v1.md`
and `apps/README.md`; the three that are product defects (formatter layout, compiled binary
not taking `--lock`, `E_IMPORT` without a module name, `--help` without descriptions) are
documented as they behave today rather than hidden. No product code, test, assertion,
registry or shared record was edited. Every documented command in the new text was executed
on this machine through a wheel built from the current working tree and installed into a
fresh venv (`PYTHONPATH` unset, run from outside the checkout), and the revised README and
apps/README code blocks were then extracted from the edited files and executed literally.
A ninth defect found while doing so (the SPEC-v1 syntax inventory does not check) is fixed too.

This is a documentation repair, not a VAL-F-DOCS pass: the gate needs a fresh-context tester
to redo the first-use workflow from the revised documents. Evidence files are under
`reports/docs_repair_2/`; scratch is left at `/private/tmp/docs_repair_2/` (wheel, venv,
binaries, stores, locks). No earlier attempt of this repair had written anything
(`reports/docs_repair_2.md` did not exist when this session started).

# Reproduced

Toolchain: `~/.local/bin/python3.11` (3.11.17, setuptools 84.0.0) built the wheel from an
`rsync` copy of the working tree's `language/` at `/private/tmp/docs_repair_2/tree/language`
(`build_meta.build_wheel('dist')`, four expected "would be ignored" warnings, exit 0);
`/private/tmp/docs_repair_2/venv/bin/primordial` 0.1.0 is `$P` below, always under
`env -u PYTHONPATH`. Cargo 1.99.1, `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
`--offline --locked`. The validator's own copy at `/private/tmp/docs_r2/` was not reused.

1. **Durable runs need `--lock`.** README `notes.prm` command as it stood →
   `E_LOCK_REQUIRED` "A new durable run identity requires --lock with a verified lockfile;
   run notes-1 does not exist in this store and nothing was created", exit 1, `out/` empty.
   apps/README inventory `add-1` command, literally, in the copied tree with
   `PYTHONPATH=language python3.11 -m primordial` → the same code. `grep LOCK_REQUIRED` over
   README.md, SPEC-v1.md, SPEC.md, apps/README.md → nothing. After `$P lock notes.prm`
   (status `created`, modules `["notes"]`, writes `primordial.lock` beside the entry) and
   `--lock primordial.lock`: paused → complete with `Receipt` → identical replay. Further
   observations that the new text relies on: resuming the existing `notes-1` without
   `--lock` replays (exit 0); a second new ID (`notes-2`) in the same store without `--lock`
   is `E_LOCK_REQUIRED` again; with neither grants nor lock the refusal is `E_PERMISSION`
   (grants are judged first); `check`, pure `run` and `compile` accept `--lock` and work
   without it; an edited module under `--lock` is `E_LOCK_MISMATCH` "Locked module notes has
   changed" and `lock --update` reports `changed: ["notes"]`; a nonexistent lock path is
   `E_LOCK_MISSING`; `lock` run twice is `unchanged`; a lock written with `--output` to
   another directory verifies from another cwd (paths in the lock are relative to the root);
   the v0.1 `remembrance.prm` walkthrough pauses/pauses/completes with no lock, and `--lock`
   on it is `E_ARGUMENT` "Lockfiles apply to general module programs, not v0.1 workflows".
   For the apps: `lock language/apps/inventory.prm` without `--output` writes
   `language/apps/primordial.lock`; `lock language/apps/worker.prm` then is `E_LOCK_EXISTS`
   "Lockfile exists and differs; pass --update to replace it" (hence `--output` per program
   in the new text). The inventory walkthrough with `--lock language/out/inventory.lock`:
   paused, `Snapshot{stock:12,version:1,"add"}`, replay; reserve → paused, stock 7/version 2;
   read → stock 7/version 2. Worker: enqueue → `Ok(0)`; worker ×3 → paused, paused,
   `WorkReceipt{job:"sum-1",status:"complete",...}`.
2. **Binary vs CLI on the lock rule.** `$P compile notes.prm --output notes-native --json`
   (compiled, `rust-aot-erased-1`, 15.1 s warm). `env -i ./notes-native --entry persist
   ... --store out/native.sqlite --run-id native-1 --allow ...` → `"status":"paused"`, exit 0,
   new run created with no lockfile; `... --lock primordial.lock` → `E_ARGUMENT` "Unknown or
   incomplete option --lock". `$P run ... --run-id native-2` on the same store without
   `--lock` → `E_LOCK_REQUIRED`. The CLI resumed `native-1` without a lock (complete), the
   binary replayed it, and the binary replayed the CLI-created `notes-1`. `trace` of the
   binary's store maps `notes:12:34`.
3. **`--no-notices` note.** The working tree's README already carried a corrected sentence
   from another lane (the validator's copy had the left-undone note); verified: installed
   `compile --help` lists `--no-notices "Do not write the third-party notice bundle beside
   the binary"`; `compile ... --no-notices --json` → `"notices": null`, no `.notices/`
   directory, and the binary is byte-identical (`cmp`) to the one built with the bundle.
   Left as it stands.
4. **Formatter vs shipped sources.** `$P fmt --check` → `E_FORMAT` "Source requires
   canonical formatting", exit 1, on `examples/general/collections.prm`, `apps/apputil.prm`,
   `apps/indexer.prm`, `apps/inventory.prm`, `apps/worker.prm`, on the README `notes.prm` and
   on the SPEC-v1 syntax inventory. `fmt` output: four-space indentation, `Selection < T >`,
   `List < I64 >`, `Selected < I64 >(...)`, record fields and match arms on one indented
   line, blank lines dropped. The output is idempotent (`fmt` of the output is byte-equal,
   `--check` → `changed: false`) and the formatted `collections.prm` checks and runs to 6 with
   a different closure hash.
5. **`design/` links.** `unzip -l` of the wheel → 0 `design/` members; `tar tzf` of the
   sdist → 0; MANIFEST.in has no `design` line. README links eight `design/*.md`, SPEC-v1
   links `design/editor.md`; the caveat covered examples, apps and specs only.
6. **Default module root.** Two-module probe (`app/ledger.prm` importing `money`).
   `cd / && $P check .../app/ledger.prm` → checked (root = entry directory, unstated);
   `--root app/..` → `E_IMPORT` "Missing or escaping module" at 0:0, `module: null`;
   `--root app` → checked; `--root other` → `E_IMPORT` "Entry source escapes package root";
   `import lib.money;` with `lib/money.prm` → runs; the same file declaring `module cash;` →
   `E_IMPORT` "Expected module lib.money, found cash". `fmt`, `lock`, `trace` take `--root`
   (help output).
7. **`--help` descriptions.** Installed `$P --help` lists 17 subcommands (`check, run,
   inspect, compile, verify, lock, runtime-inspect, reconcile, fmt, lsp, contract, notices,
   package, package-compare, store-info, migrate, trace`; the validator wrote 18) and
   describes 9; `check`, `run`, `inspect`, `compile`, `verify`, `lock`, `runtime-inspect`,
   `reconcile` have none. Each `NAME --help` works. `verify` was run on IR saved with
   `compile --emit-ir` (`verified`, `primordial-ir-1`) and on a v0.1 `.pir` (`verified`,
   `ir_version` 1) to describe it correctly.
8. **`E_IMPORT` names no module.** `import monies;` → `{"code":"E_IMPORT","message":"Missing
   or escaping module","line":0,"column":0,"module":null}`; text form `E_IMPORT at 0:0:
   Missing or escaping module`.
9. **New: the SPEC-v1 syntax inventory does not check.** Extracted literally,
   `union Result<T> { Found(T), Missing(Text) }` → `E_DUPLICATE` "Binding/declaration shadows
   builtin Missing" (4:1): `Missing` is a constructor of the builtin `Storage` union. Probed
   the registry: `Outcome`, `State`, `Knowledge`, `Storage`, `Access`, `Artifact`,
   `Recovery`, `Child`, `Receipt` as type names and `Ok`, `Err`, `Known`, `Unknown`,
   `Invalid`, `Resident`, `Recoverable`, `Missing`, `Allowed`, `Withheld` as constructors
   are all `E_DUPLICATE`; `Result`, `Found`, `Absent` are free.

# Fixed

`language/README.md`

- Install section: the wheel also lacks the `design/` notes; every `design/` link in the
  README and SPEC-v1 refers to a checkout (the sdist has examples, apps and specs only).
- New subcommand inventory after "`primordial --help` lists the seventeen subcommands but
  describes only nine": one line each for `check`, `run`, `inspect`, `compile`, `verify`,
  `lock`, `runtime-inspect`, `reconcile`; the nine described ones are named.
- The "pin a program's module closure" paragraph is replaced by the rule: a lockfile is
  required to start a durable general run; `lock FILE` (`--output`, `--update`,
  `E_LOCK_EXISTS`); `run --store S --run-id R` for a new R without `--lock` is
  `E_LOCK_REQUIRED` with the exact message, before the store is opened or created; resuming
  needs no lock; `check`, pure `run`, `compile` optional; v0.1 takes no lock (`E_ARGUMENT`);
  the compiled binary neither accepts nor requires one.
- "Durable general programs": `python3 -m primordial lock notes.prm` added before the run
  command, `--lock primordial.lock` added to it; the paragraph explains what `lock` wrote,
  that the command without `--lock` is `E_LOCK_REQUIRED` with no store created, that
  replay of the existing ID works with or without `--lock`, that a second run ID needs the
  lock again, and the `E_LOCK_MISMATCH` / `lock --update` path.
- "Compile a general program": "takes the same options as `primordial run`" becomes "takes
  these `primordial run` options"; a new passage states the difference: `--lock` is
  `E_ARGUMENT` on the binary, the binary mints a new durable identity with store, run ID
  and grants alone where `primordial run` refuses with `E_LOCK_REQUIRED`, the closure was
  fixed at build time (`compile --lock` verifies it then), and whether both engines should
  share one run-time rule is an open decision recorded in `validation/docs_r2`.
- The `--no-notices` sentence (already corrected in the working tree) was verified and kept.

`language/SPEC-v1.md`

- Syntax inventory: `Missing(Text)` → `Absent(Text)`; the reserved builtin type,
  constructor and function names are listed with the `E_DUPLICATE` code.
- Module root: `--root` when given (`check`, `run`, `compile`, `lock`, `fmt`,
  `trace --source`), otherwise the entry file's directory; entry must lie under the root
  (`E_IMPORT` "Entry source escapes package root"); "Missing or escaping module" is reported
  at line 0 without the module's name, with the `--root app/..` example; "Expected module
  X, found Y".
- Lockfile paragraph: `--output`, `E_LOCK_EXISTS`/`--update`; `E_LOCK_REQUIRED` rule with
  message and ordering (after grants and inputs, before the store); the optional cases;
  v0.1 `E_ARGUMENT`; the native binary's behaviour.
- Repair guide: `E_IMPORT` row rewritten around the nameless diagnostic; new rows
  `E_LOCK_REQUIRED` and `E_LOCK_EXISTS`; `E_HOST_REQUIRED` row now says "(for a new run ID)
  `--lock`".
- Closing paragraph: `fmt` prints the formatter's layout (described: four spaces,
  `List < I64 >`, one-line fields and arms, no blank lines), idempotent, formatted program
  runs with a new closure hash; that layout differs from this document's and the shipped
  sources', which therefore fail `fmt --check`; which form is canonical is an open defect
  (`validation/docs_r2`); `design/editor.md` is checkout-only.

`language/apps/README.md`

- Setup block gains `lock language/apps/inventory.prm --output language/out/inventory.lock`
  and the worker equivalent, with a paragraph on why (`E_LOCK_REQUIRED`), why `--output`
  (shared `apps/primordial.lock` would be `E_LOCK_EXISTS`), the lock-free indexer, and
  `lock --update` after edits.
- `--lock language/out/inventory.lock` added to the three inventory commands,
  `--lock language/out/worker.lock` to the enqueue and worker commands.

`language/CONTRIBUTING.md`: read; no defect named it and nothing in it was found wrong;
unchanged.

# Not fixed and why

- The compiled binary still neither accepts nor enforces `--lock` while the reference CLI
  requires it for new identities. Aligning the engines is product code (`native_src/src/cli.rs`,
  `durable.rs`) and a coordinated decision; the documents now state the difference and
  name it as open. Snippet for the owner below.
- `primordial fmt` still prints `List < I64 >` and rejects every shipped source; the
  formatter (`formatter.py`, VAL-F-FORMAT) and the shipped examples are other lanes'
  files. SPEC-v1 now says what `fmt` prints and that the question is open.
- `primordial --help` still describes 9 of 17 subcommands and `E_IMPORT` still names no
  module (`__main__.py`, `general/checker.py`): product code. The README inventory and the
  SPEC-v1 repair row compensate.
- The wheel still ships no `design/` notes (packaging, `MANIFEST.in`); the README says so.
- apps/README's sentence "The native compiler is a separate roadmap gate" was left: not a
  named defect, and I did not compile the apps natively in this session.
- `run --help` still describes `--lock` only as "Verify the module closure against this
  lockfile before any effect" (product text, `__main__.py`).
- Not run: the full suite (integrator), any Lean or live test, a cold-cache compile, a
  compile without `PRIMORDIAL_CARGO_TARGET_DIR`, the fresh-context VAL-F-DOCS rerun.

# Files Changed

- `language/README.md` (edited: install caveat, subcommand inventory, lock rule paragraph,
  durable walkthrough, compiled-binary paragraph)
- `language/SPEC-v1.md` (edited: syntax inventory and reserved names, module root, lockfile
  paragraph, four repair-guide rows, closing paragraph)
- `language/apps/README.md` (edited: setup block and paragraph, five run commands)
- `language/reports/docs_repair_2.md` (this receipt)
- `language/reports/docs_repair_2/` (new): `notes.prm`, `ledger.prm`, `money.prm`,
  `spec-example.prm`, `collections.fmt.prm`, `readme-durable-literal.sh`,
  `readme-compile-literal.sh`, `apps-readme-literal.sh`, `build-wheel.log`,
  `test_distribution.log`

No product code, tests, `design/editor/diagnostic-codes.json`, `VALIDATION.md`,
`REMEMBRANCE.md`, `plan.md`, `BUGS_AND_ITERATIONS.md`, `ops/STATUS.md` or `ops/RESUME.md`
were touched. Other lanes' uncommitted edits to the same documents were left in place; every
edit was an anchored exact-string replacement asserted to match once. No `--lock` fixture
was added under `apps/`.

# Verification

All commands were executed by this agent on 2026-10-27; outputs are quoted in the
conversation and, for the literal walkthroughs, the scripts are in `reports/docs_repair_2/`.

| Check | Observed |
|---|---|
| Wheel + sdist from the working-tree copy (python3.11, setuptools 84.0.0) | exit 0; 4 "would be ignored" warnings (`build-wheel.log`); wheel and sdist contain 0 `design/` files; sdist has README.md, SPEC.md, SPEC-v1.md, apps/README.md |
| `pip install --no-index --no-deps`; `primordial --version` from `/private/tmp`, PYTHONPATH unset | `0.1.0` |
| Revised README durable block, extracted and run literally (`readme-durable-literal.sh`) | `lock`: created, modules `["notes"]`; run: paused; run block again twice: complete with Receipt `f27ecd71…`, identical replay |
| Same program, fresh directory, run block without `--lock` | `E_LOCK_REQUIRED`, exit 1, `out/` empty |
| Existing ID without `--lock`; new ID without `--lock`; no grants with lock; no grants without lock | replay exit 0; `E_LOCK_REQUIRED`; `E_PERMISSION` "Host has not granted: outbox.write, store.read, store.write"; same `E_PERMISSION` |
| Edited source + `--lock`; `lock --update`; restore + `--update` | `E_LOCK_MISMATCH` "Locked module notes has changed"; `updated`, `changed: ["notes"]`; `updated` |
| `--lock nope.lock`; `lock` twice; `lock --output` elsewhere + run from `/private/tmp` | `E_LOCK_MISSING`; `unchanged`; `created` then paused |
| `check --lock`, pure `run` with/without `--lock` | checked / `"groceries: milk"` both |
| Revised README compile block literally (`readme-compile-literal.sh`, cache var pointed at the shared cache) | compiled `rust-aot-erased-1`; binary prints `"value":"groceries: milk"` (the `head` in my harness closed the pipe early; the binary's own output and exit were checked separately: exit 0) |
| Binary, `env -i`: new durable ID without lock; `--lock`; `--help` | paused exit 0; `E_ARGUMENT` "Unknown or incomplete option --lock"; `E_ARGUMENT` "Unknown or incomplete option --help" |
| CLI on the binary's store: resume `native-1` without lock; new `native-2` without lock | complete; `E_LOCK_REQUIRED` |
| Binary replays `native-1` and the CLI-created `notes-1`; `trace --source notes.prm` on the binary's store | complete both; status complete, `notes:12:34` mapped |
| `compile --help`; `compile --no-notices --json`; `cmp` of the two binaries | `--no-notices` listed; `notices: None`, no `.notices/`; identical |
| `compile --lock primordial.lock`; `compile --emit-ir` + `verify`; v0.1 `compile` + `verify` | compiled; `verified` `primordial-ir-1`; `verified` `ir_version` 1 |
| Revised apps/README blocks, extracted and run literally in a fresh tree copy (`apps-readme-literal.sh`, `python3` → python3.11) | two locks created (`apputil`+`inventory`, `apputil`+`worker`); indexer complete; add-1 paused/complete(12,v1)/replay; reserve-1 paused/complete(7,v2); read-1 (7,v2); enqueue-1 `Ok(0)`; worker-1 paused/paused/complete `WorkReceipt`; `language/out` holds `inventory.lock inventory.sqlite worker.lock worker.sqlite`; no lock under `apps/` |
| `lock inventory.prm` without `--output`, then `lock worker.prm`, then `--update` | `created language/apps/primordial.lock`; `E_LOCK_EXISTS` "Lockfile exists and differs; pass --update to replace it"; `updated` (removed inventory, added worker); file deleted afterwards |
| v0.1 `remembrance.prm` ×3 without lock; with `--lock` | paused 4/8, paused 7/8, complete 8/8; `E_ARGUMENT` "Lockfiles apply to general module programs, not v0.1 workflows" |
| Module root probes (C1–C8 in the conversation), incl. SPEC-v1's `--root app/..` example literally | as written in SPEC-v1: default root = entry directory; "Missing or escaping module" at 0:0, module null; "Entry source escapes package root"; "Expected module lib.money, found cash"; dotted import runs |
| Reserved names: 9 type names, 10 constructors, plus `Result`, `Found`, `Absent` | all `E_DUPLICATE` / all three free |
| Revised SPEC-v1 syntax snippet extracted literally (+ `utilities.prm`) | checked; `run --inputs '{"input":[7]}'` → 7 |
| `fmt --check` on 5 shipped files, README `notes.prm`, SPEC snippet; `fmt` idempotency; formatted `collections.prm` check/run | `E_FORMAT` each; byte-equal second pass, `changed: false`; checked, 6, new closure hash |
| `primordial --help` and each `NAME --help` | 17 names, 9 descriptions; all 17 answer `--help` |
| Link check over README.md, SPEC-v1.md, apps/README.md, CONTRIBUTING.md | 0 missing relative targets; anchor `#install-as-a-package-optional` present |
| grep for the home directory path over the three edited docs and the evidence directory | none |
| `python3.11 -m unittest language/tests/test_distribution.py -v` (Rust present, shared cache) | **10 passed**, 21.2 s, exit 0 (`test_distribution.log`) |

# Shared record snippets

For `language/VALIDATION.md` (lane VAL-F-DOCS, after the docs_r2 entry):

"docs_repair_2 (2026-10-27, Claude): the eight `validation/docs_r2` defects are addressed
in `README.md`, `SPEC-v1.md` and `apps/README.md`. The lock rule the owner decided
tonight is now public: `run --store S --run-id R` for a new R requires `--lock`
(`E_LOCK_REQUIRED`, before the store exists), resuming does not, `check`/pure `run`/`compile`
keep it optional, v0.1 takes none, and the compiled binary neither accepts nor enforces one
(stated as a difference and an open decision). README `notes.prm` and apps/README inventory
and worker walkthroughs now include `lock` and `--lock` and were re-executed literally from
the edited files: paused/complete/replay as written. Also documented: default module root
(entry directory) and the nameless `E_IMPORT`; `fmt`'s actual layout versus the spec's and
the shipped sources' (open defect); `design/` notes are checkout-only; a 17-subcommand
inventory; the SPEC-v1 syntax inventory now checks (`Missing` shadowed a builtin
constructor; renamed `Absent`, reserved names listed). `test_distribution.py`: 10 passed.
Not a VAL-F-DOCS pass: a fresh-context rerun from the revised documents is required.
Receipt: `reports/docs_repair_2.md`."

For `language/REMEMBRANCE.md` (night-session continuation):

"Second docs repair: the first-use tester hit the one rule nobody had written down. The
owner decided tonight that a new durable run identity needs a verified lockfile, the
runtime lane shipped it, and the three public walkthroughs that start durable runs were
still the pre-decision commands. The documents now say the rule once, in the place each
reader meets it, and every walkthrough was re-run from the edited text rather than from
memory. Two engines still disagree at run time: the reference CLI demands `--lock` for a
new identity, the compiled binary refuses the flag and starts the run. That is written down
as a difference, not smoothed over; deciding one rule belongs to the owner. The formatter's
layout and the spec's are two styles of one grammar; the spec now says which is which and
that the shipped examples fail `fmt --check` until someone decides."

For the owner (decision inputs, not decisions):

1. Should the compiled binary enforce the same new-identity lock rule as `primordial run`
   (which would need a `--lock` option or an embedded lock check in `native_src`), or should
   the build-time closure be accepted as the binary's lock? Documents currently state the
   difference.
2. Is `fmt`'s `List < I64 >` layout the canonical form (then reformat the shipped examples
   and SPEC listings), or should the formatter adopt the spec's `List<I64>` (then fix
   `formatter.py` under VAL-F-FORMAT)?
