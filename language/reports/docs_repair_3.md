# Summary

Lane: documentation repair, round 2 after the VAL-F-DOCS revalidation r1
(`validation/docs_revalidation_r1/report.md`, verdict FAIL (narrow), seven low-severity
documentation defects). Date 2026-10-27. Agent: Claude.

All seven defects were reproduced on this machine through a wheel built from the current
working tree and installed into a fresh venv (`PYTHONPATH` unset, run from outside the
checkout), then fixed in `README.md`, `SPEC-v1.md` and `apps/README.md`. Every statement
added or changed was checked by running the documented command and quoting what it printed;
the revised SPEC-v1 syntax inventory was extracted from the edited file and checked,
formatted and run before and after the edit. No product code, test, registry or shared
record was edited; no new diagnostic code was introduced. `tests/test_editor.py` (which
reads the SPEC-v1 inventory and the README `notes.prm` block) and
`tests/test_distribution.py` (which stages README into the package) were run: 15 and 10
passed. This is a documentation repair, not a VAL-F-DOCS pass: the gate needs a
fresh-context rerun of step 1 at least. `reports/docs_repair_3.md` did not exist when
this session started; nothing of an earlier attempt was found. Evidence files are under
`reports/docs_repair_3/`; scratch is left at `/private/tmp/docs/r3/` (tree copy, wheel,
sdist, venv, binaries, stores, contract authority).

# Reproduced

Toolchain: `~/.local/bin/python3.11` (3.11.17) built wheel and sdist from an `rsync` copy
of the working tree's `language/` at `/private/tmp/docs/r3/tree/language` (exit 0, the
four expected "would be ignored" warnings; `build.log`); `/private/tmp/docs/r3/venv/bin/primordial`
0.1.0 is `$P` below, always under `env -u PYTHONPATH`. Cargo 1.99.1 with
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`; Lean 4.35.0
at the pinned `/private/tmp/primordial-proof-tools/...` path. The validator's scratch under
`/private/tmp/docs_r2/` was not reused.

1. **`--help` describes all seventeen.** `cd /private/tmp && $P --help`: 17 subcommands
   (`check … trace`), each with a one-line description. README said "describes only nine".
2. **`fmt --check` on the rejected examples.** `$P fmt examples/rejected/X.prm --check
   --json` → `status: error` with `E_TYPE` "Expected Artifact<Text>, received
   Knowledge<Text>" (absence-is-not-evidence), `E_EFFECT_MISSING` "Declare effects:
   outbox.write, store.read" (undeclared-publication), `E_CONSUMED` "'evidence' was consumed
   by compact" (use-after-compaction); the sdist ships all three (`tar tzf … | grep
   rejected`). `fmt --check` → `changed: false` on `collections.prm`, `remembrance.prm`
   and the four `apps/*.prm` (`--root apps`). README's "every shipped `.prm` passes" was
   false for the rejected three.
3. **`proofs/` not shipped.** `tar tzf dist/…tar.gz | grep -c proofs/` → 0; `unzip -l
   dist/…whl | grep -c proofs/` → 0; the wheel's `primordial/proof_resources/` holds
   `ContractModel.lean` and `__init__.py` only. README called the specification "the
   shipped example" and the install caveat omitted `proofs/`.
4. **`if` is an expression only.** `ifstmt.prm` (block beginning `if n == 0 { return 0; }
   else { return count(n - 1); }`) → `E_PARSE` "Expected 'return', found 'if'" at 4:3, exit
   1. `ifexpr.prm` (`return if … { return 0; } else { return count(n - 1); };`) → checked,
   `fmt --check` `changed: false`, `run --inputs '{"n":5}'` → 0. Also probed for the new
   text: `let label: Text = if … ;` checks and runs (`iflet.prm` → "negative"); `if`
   without `else` → `E_PARSE` "Expected 'else', found ';'" (`ifnoelse.prm`); a bare-value
   branch `{ 1 }` → `E_PARSE` "Expected 'return', found '1'" (`ifbare.prm`). SPEC-v1 had no
   `if` example and no repair row.
5. **Multi-field union constructors.** `cart.prm` with `union Item { Product(Text, I64),
   Coupon(I64), Note(Text) }` and pattern `Product(name, price)` → checked, `fmt --check`
   passes, `run` with `{"$type":"cart::Item","tag":"Product","values":["milk",199]}` plus a
   Coupon and a Note → 149. Constructing `Product(name, 199)` in source returns
   `"values": ["milk", 199]` (`cart2.prm`). `Read()` with `"values":[]` → "read"
   (`cart3.prm`). Wrong `values` count (one or three) → `E_INPUT_TYPE` "Runtime value does
   not match cart::Item"; wrong pattern arity `Product(name)` → `E_ARITY` "Pattern payload
   arity mismatch" at 7:5 (`cart4.prm`). SPEC-v1 showed only `Found(T)`.
6. **Contract paragraph.** `mkdir ctr/pre` then `contract init-authority --authority-dir
   ctr/pre` → `E_HOST_IO` "[Errno 17] File exists"; `approve` and `check` against that
   0755 directory → `E_CONTRACT_AUTHORITY` "Authority directory must be private (0700)".
   `init-authority --authority-dir ctr/authority` (fresh) → `authority_created`,
   `drwx------`, `signing.key` 0600. `init-authority` inside the root (`ctr/apps/auth`)
   creates, but `approve` → `E_CONTRACT_AUTHORITY` "Authority directory must be outside and
   separate from implementation root". `approve` without `--lean` → `E_PROOF_TOOL`
   "Proof-bearing approval requires explicit pinned Lean path"; with `--lean` → `approved`,
   `program_hash cd7de553…`, `spec_hash 060ef750…`. `check --inputs "$(cat
   apps/fixtures/inventory-reserve.json)"` (the program's `main` input) → `E_CONTRACT_SCHEMA`
   "Unexpected or missing contract fields"; so do `{"stock":12}` and
   `{"stock":12,"amount":5,"extra":1}`. `--inputs '{"stock":12,"amount":5}'` →
   `contract_checked`, `Ok(7)`, `proof_applies_to_input: false`; `{"stock":-1,"amount":5}`
   → `E_REFINEMENT` "Input violates refinement: stock"; `check` without `--lean` →
   `E_PROOF_TOOL` "Proof-bearing check requires explicit pinned Lean path"; after `echo '#
   edit' >> inventory.prm` → `E_CONTRACT_APPROVAL` "Approval does not match current
   program_hash". `prove` → toolchain "Lean (version 4.35.0 …)", 35 cases. `--lean
   /usr/bin/true` → `E_PROOF_TOOL` "Lean 4.35.0 is required" (`contracts.py` checks `lean
   --version`); `--lean /nonexistent/lean` → `E_HOST_IO`. The pinned archive's URL and
   SHA-256 are in `ops/lean-toolchain-receipt.json`
   (`…/releases/download/v4.35.0/lean-4.35.0-darwin_aarch64.tar.zst`, `c0c6f34f…`); no
   public document said where Lean comes from.
7. **apps/README "separate roadmap gate".** `compile tree/language/apps/indexer.prm --root
   tree/language/apps --output native/indexer-native --json` → `compiled`, 18.1 s wall;
   `inventory.prm` likewise, 2.1 s (cached build). `env -i PATH=/nonexistent
   ./indexer-native --input-file …/index.json` → `complete`, value byte-equal to the
   reference CLI's (`indexer-native-output.json`). Inventory binary with
   `--lock out/inventory.lock` and the capabilities fixture: `add-1` paused then complete
   `Snapshot{stock:12,version:1,"add"}`; binary pauses `reserve-1`, the CLI completes it
   (stock 7, version 2), the binary replays it; the CLI starts `read-2` under `--lock`, the
   binary replays it. The sentence read as if general-program compilation did not exist.

# Fixed

`language/README.md`

- Install caveat: `proofs/` (Lean model sources, `proofs/README.md`, the example contract
  specification) added to the repository-only list; the wheel's `proof_resources/` holds
  only the `.lean` contract model; `proofs/` links refer to a checkout.
- Subcommand inventory lead-in: `--help` "lists the seventeen subcommands with a one-line
  description each; the inventory below says what each one is for".
- `fmt` sentence: `fmt` formats a program that checks, so every shipped program that
  checks passes `fmt --check` (the four locations named); the three
  `examples/rejected/*.prm` return their intended diagnostics instead.
- Contract paragraph rewritten (now its own paragraph): `init-authority` creates a new 0700
  directory that must not exist (`E_HOST_IO` "File exists"; hand-made non-0700 directory →
  `E_CONTRACT_AUTHORITY` "must be private (0700)"), outside `--root` ("outside and
  separate from implementation root"); `check --inputs` is the specification entry's
  parameters, not `main`'s input, with the `{"stock":12,"amount":5}` → `Ok(7)` example and
  the `E_CONTRACT_SCHEMA` "Unexpected or missing contract fields" message named as
  pointing at the specification although the inputs are what to fix; `E_REFINEMENT` and
  `E_CONTRACT_APPROVAL` messages quoted; `prove` reports 35 cases for the example; the
  package installs no Lean, `--lean` names a Lean 4.35.0 executable (`lean --version` must
  report 4.35.0; `E_PROOF_TOOL` "Lean 4.35.0 is required"), the pinned release archive
  and `ops/lean-toolchain-receipt.json` named; `E_PROOF_TOOL` "Proof-bearing approval
  requires explicit pinned Lean path" quoted; "the shipped example" → "in the repository
  (not in the wheel or sdist)"; link to `proofs/README.md`.

`language/SPEC-v1.md`

- Syntax inventory: `union Item { Product(Text, I64), Note(Text) }`, `fn cents` with a
  two-binding pattern, and `fn sign` with `return if … { return -1; } else { return 1; };`.
  Verified before the edit (`spec/example.prm` + `utilities.prm`: checked, `fmt --check`
  `changed: false`, `run --inputs '{"input":[7]}'` → 7, `--entry sign {"n":-4}` → -1,
  `--entry cents` with a Product → 199) and after it (first fenced block extracted from the
  edited file is byte-identical to the verified program; `test_editor` passes).
- Prose after the inventory: `if` is an expression, not a statement (both branches blocks,
  `else` required, returned or bound), with the three `E_PARSE` messages observed; union
  constructors carry zero or more positional fields, values built with that many
  arguments, patterns bind that many names, `E_ARITY` "Pattern payload arity mismatch".
- Expressions paragraph: `if` marked as an expression with no statement form; union
  pattern paragraph: one binding per declared field (`Product(name, price)`, `Read()`).
- Boundary encoding: `values` has one member per constructor field in declaration order,
  with the `example::Item` JSON, `"values":[]` for a field-less constructor, wrong count
  `E_INPUT_TYPE`.
- Repair guide: new rows `E_PARSE "Expected 'return', found 'if'"` and `E_ARITY "Pattern
  payload arity mismatch"`.

`language/apps/README.md`

- Opening paragraph: each program also compiles to a native executable (the `compile
  --root language/apps` command, pointer to the README binary section), a binary and the
  reference CLI resume each other's stores, the walkthroughs use the reference CLI, and
  native performance against the roadmap target is a separate gate (VALIDATION.md) not
  established by compiling.

`language/CONTRIBUTING.md`: read; every file it names exists in the checkout
(`tests/test_spdx_headers.py`, `tools/spdx_headers.py`, `LICENSE`, `NOTICE`,
`LICENSE-PROPOSAL.md`, `design/editor/diagnostic-codes.json`, `notice_resources/`); no
defect named it; unchanged.

# Not fixed and why

- `E_CONTRACT_SCHEMA` "Unexpected or missing contract fields" for wrong `--inputs` keys
  still names the specification rather than the inputs (`contracts.py`, product text, low);
  the README now says so beside the message. Owner/implementation lane item.
- `contract init-authority` still refuses an existing directory with the raw
  `[Errno 17] File exists` text under `E_HOST_IO` (product text); documented as it behaves.
- The validator's observation 8 (compile time "about 14 s with a warm cache"): the README
  sentence was left as it stands; tonight's two app compiles took 18.1 s (runtime crate
  partly rebuilt) and 2.1 s (cached), so the README's qualified figure is neither confirmed
  nor contradicted for `notes.prm`, which was not recompiled in this session.
- Not run: the full suite (integrator), `test_contracts.py`, `test_native_applications.py`,
  `test_applications.py` (they exercise product code this lane did not touch), any live or
  paid call, the fresh-context VAL-F-DOCS rerun.

# Files Changed

- `language/README.md` (edited: install caveat, `--help` lead-in, `fmt` sentence, contract
  paragraph)
- `language/SPEC-v1.md` (edited: syntax inventory, prose after it, Expressions and Union
  pattern paragraphs, boundary encoding, two repair-guide rows)
- `language/apps/README.md` (edited: opening paragraph)
- `language/reports/docs_repair_3.md` (this receipt)
- `language/reports/docs_repair_3/` (new): `ifstmt.prm`, `ifexpr.prm`, `iflet.prm`,
  `ifnoelse.prm`, `ifbare.prm`, `cart.prm`, `cart2.prm`, `cart3.prm`, `cart4.prm`,
  `example.prm` (the revised inventory), `utilities.prm`, `build.log`, `test_editor.log`,
  `test_distribution.log`, `compile-times.txt`, `indexer-native-output.json`

No product code, tests, `design/editor/diagnostic-codes.json`, `VALIDATION.md`,
`REMEMBRANCE.md`, `plan.md`, `BUGS_AND_ITERATIONS.md`, `ops/STATUS.md` or `ops/RESUME.md`
were touched. Other lanes' uncommitted edits were left in place; every edit was an anchored
exact-string replacement asserted to match exactly once. Nothing was committed, added,
stashed or checked out.

# Verification

All commands were executed by this agent on 2026-10-27 (`$P` = the venv's `primordial`,
`PYTHONPATH` unset; `L` = the tree copy's `language/`).

| Check | Command (abbreviated) | Observed |
|---|---|---|
| Build wheel + sdist from tree copy | `python3.11 -c "from setuptools import build_meta; build_meta.build_wheel('dist'); build_meta.build_sdist('dist')"` | exit 0, 4 expected warnings (`build.log`) |
| Install, version, help from `/private/tmp` | `pip install --no-index --no-deps dist/*.whl`; `$P --version`; `$P --help` | `0.1.0`; 17 subcommands, 17 descriptions |
| Package contents | `tar tzf … | grep -c proofs/`; `unzip -l … | grep -c proofs/`; `grep -c design/`; `grep rejected` | 0; 0; 0; three `examples/rejected/*.prm` present |
| `fmt --check` rejected / shipped | `$P fmt examples/rejected/*.prm --check --json`; collections, remembrance, `apps/*.prm --root apps` | `E_TYPE`/`E_EFFECT_MISSING`/`E_CONSUMED`; `changed: false` ×6 |
| `if` forms | `$P check ifstmt.prm`; `check/fmt --check/run ifexpr.prm`; `iflet.prm`; `ifnoelse.prm`; `ifbare.prm` | `E_PARSE` "Expected 'return', found 'if'" 4:3 exit 1; checked, unchanged, 0; "negative"; `E_PARSE` "Expected 'else', found ';'"; `E_PARSE` "Expected 'return', found '1'" |
| Multi-field constructors | `cart.prm` check/fmt/run; `cart2.prm`; `cart3.prm`; wrong `values` count; `cart4.prm` | checked, unchanged, 149; `"values": ["milk", 199]`; "read"; `E_INPUT_TYPE`; `E_ARITY` "Pattern payload arity mismatch" |
| Contract workflow | `init-authority` on existing dir / fresh dir / inside root; `approve` without and with `--lean`; `check` with `main` fixture, `{"stock":12,"amount":5}`, `{"stock":-1,…}`, extra key, missing key, without `--lean`, after edit, against 0755 dir; `prove`; `--lean /usr/bin/true`; `--lean /nonexistent/lean` | `E_HOST_IO` File exists / `authority_created` 0700 + key 0600 / `E_CONTRACT_AUTHORITY` outside root; `E_PROOF_TOOL` / `approved`; `E_CONTRACT_SCHEMA`, `contract_checked` `Ok(7)`, `E_REFINEMENT` stock, `E_CONTRACT_SCHEMA`, `E_CONTRACT_SCHEMA`, `E_PROOF_TOOL` check, `E_CONTRACT_APPROVAL`, `E_CONTRACT_AUTHORITY` 0700; 35 cases, Lean 4.35.0; `E_PROOF_TOOL` "Lean 4.35.0 is required"; `E_HOST_IO` |
| Apps compile natively | `$P compile $L/apps/indexer.prm --root $L/apps --output …`; same for `inventory.prm`; apps/README command literally from the copied checkout root (`python3.11 -m primordial compile language/apps/indexer.prm --root language/apps --output …`) | `compiled` 18.1 s; `compiled` 2.1 s; `compiled`, binary runs under `env -i` |
| Binary vs CLI | indexer binary `env -i` vs `$P run`; inventory binary `add-1` ×2 with `--lock`; binary pauses `reserve-1`, CLI completes, binary replays; CLI starts `read-2` with `--lock`, binary replays | values equal; paused, complete (12, v1); paused / complete (7, v2) / complete; complete both |
| Revised SPEC-v1 inventory | `spec/example.prm` + `utilities.prm`: check, `fmt --check`, run `{"input":[7]}`, `--entry sign {"n":-4}`, `--entry cents` Product; first fenced block of edited SPEC-v1 diffed against it | checked; `changed: false`; 7; -1; 199; IDENTICAL |
| Links and paths | relative link targets in the four docs; grep for the home directory path over them and the evidence dir | 0 missing; none |
| `tests/test_editor.py` | `PYTHONPATH=language python3.11 -m unittest language/tests/test_editor.py -v` | **15 passed**, 1.3 s (`test_editor.log`) |
| `tests/test_distribution.py` | same form | **10 passed**, 22.0 s (`test_distribution.log`) |

# Shared record snippets

For `language/VALIDATION.md` (lane VAL-F-DOCS, after the docs_revalidation_r1 entry):

"docs_repair_3 (2026-10-27, Claude): the seven `validation/docs_revalidation_r1` defects
are addressed in `README.md`, `SPEC-v1.md` and `apps/README.md`, each reproduced first
through a freshly built and installed wheel. The two stale README sentences that failed
the gate's strict clause are corrected (`--help` describes all seventeen subcommands;
`fmt --check` passes on every shipped program that checks, the rejected examples return
their diagnostics). `proofs/` is listed as repository-only. The contract paragraph now
states the `init-authority` directory rule, that `check --inputs` takes the specification
entry's parameters (with the misleading `E_CONTRACT_SCHEMA` message named), and where the
pinned Lean 4.35.0 comes from. SPEC-v1's inventory gains a multi-field union constructor
and an `if` expression (verified canonical, checked and run), the prose says `if` is an
expression only, and the repair guide has rows for that `E_PARSE` and for `E_ARITY`.
apps/README states that the apps compile natively (indexer and inventory compiled and
cross-resumed tonight) and that performance is the separate gate. `test_editor.py` 15
passed, `test_distribution.py` 10 passed. Not a VAL-F-DOCS pass: a fresh-context rerun is
required. Receipt: `reports/docs_repair_3.md`."

For `language/REMEMBRANCE.md` (night-session continuation):

"Third docs repair: the remaining defects were sentences that had been true and became
false as other lanes improved the product (`--help` descriptions), or statements wider
than the thing they described ("every shipped `.prm`" when three shipped programs are
meant to fail). The fix in each case was to say exactly what the command does and name
the set it applies to, so the sentence stays true when the product moves. The SPEC's
inventory now shows the two shapes a first program needs and the shipped apps already
used, `if` as an expression and a constructor with two fields, and the test that keeps
the inventory canonical kept them honest while they were added."

For the owner (decision inputs, not decisions):

1. `E_CONTRACT_SCHEMA` "Unexpected or missing contract fields" is emitted both for a
   malformed specification and for wrong `--inputs` keys; a distinct message for the
   inputs case would remove the hedge the README now carries.
