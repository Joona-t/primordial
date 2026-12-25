# VAL-F-DOCS first-use report — docs_r1 (rerun 2026-10-27)

Lane: VAL-F-DOCS (ops/contracts/VAL-F-DOCS.md). Tester: fresh-context agent. This is a full rerun;
an earlier docs_r1 report existed in this directory but its scratch evidence under `/private/tmp/docs_r1/`
was gone, so every step below was executed again from scratch and both files were rewritten from
what was actually observed. Evidence: `transcript.md` beside this file (45 captured commands with
verbatim output and exit codes, home path replaced by `~`); scratch left at `/private/tmp/docs_r1/`
(copied `language/` tree, built wheel, venv, `app/` sources and native binary, `durable/` store and
backup, `notices/` bundle). Nothing in the repository was modified except this directory.

Documents used, by the lane's rule: `language/README.md`, `SPEC.md`, `SPEC-v1.md`, `apps/README.md`,
`ROADMAP.md`, `LICENSE`, `NOTICE`, the public `.prm`/fixture files those docs name
(`examples/general/collections.prm`, `examples/remembrance.prm`, `apps/*.prm`, `apps/fixtures/*.json`)
and `primordial <cmd> --help`. The README links `design/*.md` for native builds, runtime grants,
lockfiles, migration and trace, and `../ops/RESUME.md` / `../ops/STATUS.md` in its banner; the lane
forbade opening `design/` and `ops/`, so this trial measures what the top-level public docs plus the
shipped sources establish on their own.

Toolchain: `~/.local/bin/python3.11` (3.11.17, setuptools 84.0.0), cargo/rustc 1.99.1 (Homebrew),
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` set for `compile` and
`notices` because the machine note requires the shared cache (no public doc mentions this variable; the
compile was not tried without it).

## Verdict

**VAL-F-DOCS: not passed** as a strict "every step from public docs alone" item.

Every requested action completed and the implementation behaved correctly at every behavioral check
(wheel build/install, CLI without PYTHONPATH, own program with record/union/match/import, E_TYPE and
E_EXHAUSTIVE diagnostics and repair, native compile and run with `PATH=/nonexistent`, durable pause /
resume / replay / trace, lockfile create / verify / tamper detection, `store-info` / `migrate meta-1`).
But three steps could not have been completed from the public documents alone, and the README contains
one false statement about the very feature being tested:

1. The README says general `compile` "currently rejects E_NATIVE_UNAVAILABLE" — it produced a working
   4.5 MB Mach-O binary.
2. `primordial inspect`, presented by the README as a general CLI command, fails on a general-program
   store with `E_STORE_SCHEMA` "Store schema is not Primordial Core v1"; no public doc says it is
   v0.1-only or that `trace` is the general-program tool.
3. The builtin function and host-operation vocabulary a program needs (`text_concat`, `i64_text`,
   `list_len<T>`, `parse_i64`, `remember`, `publish`, `checkpoint`, `state_*`, `mailbox_*`,
   `artifact_text`, …) and the compiled binary's command-line interface (`--input-file` / `--inputs` /
   `--json`, no `--help`, no stdin) appear in no public document; both were obtained by reading shipped
   application sources or by guessing.

## Per-step table

| # | Step | Result | Documentation | Notes |
|---|---|---|---|---|
| 1 | Build wheel, install into fresh python3.11 venv | done | sufficient (with noise) | README commands worked verbatim; build printed a long setuptools "Package would be ignored" warning for `primordial.native_src` that the README does not mention; wheel was nevertheless complete (native compile later worked from site-packages). Built in a copy of `language/` so `build/` and `*.egg-info` did not land in the checkout. |
| 2 | Run CLI from unrelated dir, PYTHONPATH unset | done | sufficient, partly misleading | `primordial --version`, `check`, `run` worked; README example (`[1,2,3]` → 6, `true` → `E_INPUT_TYPE`) confirmed. The README says the installed CLI behaves "from any directory" as the repo commands "below", but the wheel ships no `examples/`, `apps/` or docs (76 files, package code only), so those commands need the checkout. |
| 3 | Write own app (record, union, match, import) | done | **missing** | `ledger.prm` + `ledgerlib.prm` checked and ran first time (balance 50, notes 1). Grammar in SPEC-v1 was enough for syntax, but every library/host function name and signature had to be read out of `apps/worker.prm`, `apps/apputil.prm`, `apps/inventory.prm`. |
| 4 | Deliberate type error, read diagnostic, repair via guide | done | sufficient | `E_TYPE` "Expected I64, received Text" at 42:14 with span; SPEC-v1 row "Supply an integer" applied, program checked clean. Also `E_EXHAUSTIVE` "Missing cases: Note" matched its row. |
| 5 | Compile natively, run with PATH=/nonexistent | done | **wrong + missing** | `compile --output ledger-native` succeeded in 44 s (backend `rust-aot-erased-1`). README says general compile rejects `E_NATIVE_UNAVAILABLE` (false). Binary ran with `env -i PATH=/nonexistent` and matched the reference on good, overdraft and bool-typed inputs, but its flags were guessed: `--help` → `E_ARGUMENT`, stdin → `E_INPUT`. `notices --output` produced the 116-package bundle NOTICE asks for. |
| 6 | Durable run, pause, resume, inspect, trace | done | **wrong + missing** | `--entry persist --allow store.read,store.write,outbox.write` paused at `checkpoint()`, second run completed (`Receipt`), third replayed. `trace` (text and `--json --show-bodies`) worked and mapped calls to `ledger:56:22` etc. `inspect` failed `E_STORE_SCHEMA` on this store and only worked on the v0.1 `remembrance` store. Grant syntax for general programs (`--allow` names; `--capabilities` JSON with resource lists) is shown only in `apps/README.md` + fixture, not in README/SPEC-v1; the no-grant refusal `E_PERMISSION` listed the missing grants, which is how a user would discover them. |
| 7 | Create and verify lockfile | done | sufficient | `lock ledger.prm` wrote `primordial.lock` beside it; `check --lock` passed; appending a comment to `ledgerlib.prm` made `run --lock` reject `E_LOCK_MISMATCH` "Locked module ledgerlib has changed" and nothing else happened; restoring the file passed again. |
| 8 | store-info / migrate | done | sufficient | `store-info` (text and `--json`) showed `user_version 2`, format `primordial-general-2`, no migrations. `migrate --to meta-1` created `ledger.sqlite.pre-meta-1.bak`, added `store_meta` (4 rows) and `store_migrations` (1 receipt), `user_version` stayed 2 (checked with sqlite3 in both files). Second `migrate` → `unchanged`; `--to meta-2` → `E_MIGRATION_UNKNOWN` before any write. Run still traced and replayed after migration. |

## Documentation defects, prioritized

1. **README.md — false statement about native compile (high).** "General `compile` currently rejects
   E_NATIVE_UNAVAILABLE; it does not emit a fake native executable." (section "Run a general program").
   Observed: `primordial compile ledger.prm --output ledger-native --json` → `"status": "compiled"`,
   `"backend": "rust-aot-erased-1"`, a Mach-O arm64 executable that ran. The sentence contradicts the
   same README's install section, which says compiling "additionally needs Cargo". Fix: delete or replace
   with the actual behavior and requirements.

2. **README.md — `inspect` presented as general but v0.1-only (high).** "`primordial check|run|compile|inspect`
   behave as the `python3 -m primordial` commands below." and the "Run the v0.1 example" `inspect`
   command carry no scope note. Observed on a general store: `E_STORE_SCHEMA` "Store schema is not
   Primordial Core v1" (exit 1). `primordial inspect --help` says nothing either. Fix: state that
   `inspect` reads schema-1 (v0.1) stores only and that `trace` is the read-only view for general runs
   (SPEC-v1's trace paragraph could say the same).

3. **SPEC-v1.md — no builtin / host-operation inventory (high).** "Text/list primitives are library
   operations, not extra syntax." and "Host supplies intrinsic signatures and grants independently."
   name no operation. A first program cannot be written without `text_concat`, `i64_text`,
   `list_len<T>`, `list_concat<T>`, `text_split`, `text_join`, `text_len`, `text_contains`,
   `parse_i64`, `remember`, `publish`, `checkpoint`, `artifact_text`, `state_get/put/version`,
   `mailbox_send/receive/version`, and the Outcome shapes they return (`parse_i64` → `Outcome<I64>`,
   `state_get` → `Outcome<Text>` with `E_STATE_MISSING` text, `checkpoint()` → `Unit` and pauses the
   run). SPEC.md has such a table for v0.1 only. Fix: add a signature/effects table to SPEC-v1 (or a
   linked public page) covering the general builtins and host operations, including that `checkpoint()`
   is where a durable run pauses and that an identical invocation resumes it.

4. **README.md / SPEC-v1.md — compiled binary interface undocumented (medium).** SPEC-v1 ends with
   "Native build and editor instructions are supplied by their later roadmap owners."; the README's only
   native paragraphs point to `design/distribution.md` and `design/reproducibility.md`. Observed: the
   binary accepts `--input-file FILE`, `--inputs JSON`, `--json`; `--help` → `E_ARGUMENT` "Unknown or
   incomplete option --help"; no arguments or stdin → `E_INPUT`. Fix: one public paragraph on how to run
   a compiled program (flags, exit codes, JSON output) and the optional `PRIMORDIAL_CARGO_TARGET_DIR`
   variable if it is meant for users.

5. **README.md — general durable grants not documented at top level (medium).** "Durable general
   programs additionally use a host-selected store, run ID and grants; see [runtime design]" (design/
   link). The `--allow` grant names for general programs (`store.read`, `store.write`, `outbox.write`,
   `state.*`, `mailbox.*`) and the `--capabilities` JSON shape (`{"grants": {"store.read": ["default"]}}`)
   are learnable only from `apps/README.md` plus `apps/fixtures/capabilities.json`, and the resource
   names (`default`, `warehouse`, `jobs`) are never explained. Observed: `--allow` worked; `--capabilities`
   with `"default"` resources worked; no grants → `E_PERMISSION` "Host has not granted: outbox.write,
   store.read, store.write". Fix: list the grant names and the capability JSON schema in README or SPEC-v1.

6. **README.md — "from any directory" assumes the checkout (low).** "From any directory, with
   `PYTHONPATH` unset, `primordial check|run|compile|inspect` behave as the `python3 -m primordial`
   commands below." The commands below use `language/examples/...` paths; the wheel contains no
   examples, apps, SPEC or README. Fix: say the examples live in the repository, or ship them.

7. **README.md — build warning not mentioned (low).** "Building needs setuptools 80.9+ and Python
   3.11+; nothing else." The documented build prints a multi-screen setuptools warning that
   `primordial.native_src` "would be ignored"; a new user cannot tell from the README whether the wheel
   is usable for native compile (it was). Fix: a sentence that the warning is expected, or a
   `pyproject.toml` change that silences it.

8. **README.md banner links outside the public tree (low).** "Start with [resume notes](../ops/RESUME.md)
   and [current status](../ops/STATUS.md)." Those files are not part of the `language/` package or
   wheel; a package user following the first line of the README has nowhere to go.

## What the docs got right

SPEC-v1's grammar, record/union JSON encodings, repair-guide rows for `E_TYPE` and `E_EXHAUSTIVE`,
lockfile semantics (`E_LOCK_MISMATCH`, "nothing else happens"), migration semantics (backup,
`store_meta`/`store_migrations`, `user_version` unchanged, unknown name rejects before any write) and
the trace description (status derivation, hidden bodies, source mapping by closure hash) all matched
observed behavior exactly. `apps/README.md`'s `--entry`, `--input-file`, `--capabilities` and
"run twice: first pauses, second returns" wording transferred directly to my own program.

## Limits

- This is an agent first-use trial with a copy of the checkout available for reading shipped sources;
  it does not establish human adoption, nor what a user with only the wheel could do.
- `design/*.md` and `ops/*.md`, which the README links for native, runtime, lockfile, migration and
  trace details, were deliberately not opened. Several "missing" findings may be documented there; the
  finding is that the top-level public docs do not carry or summarize them.
- The native compile ran with `PRIMORDIAL_CARGO_TARGET_DIR` set and pinned crates already fetched (machine
  constraint); the README's `cargo fetch --locked` step and a build without that variable were not tried.
- "Interrupt" in step 6 is the program's own `checkpoint()` pause as the docs describe; no process was
  killed mid-write.
- No test file from `language/tests/` was run; `tests/test_distribution.py` and `test_applications.py`
  mentioned by the docs were not executed in this lane.
- One rerun of each command; no timing or repeat measurements beyond the single 44 s compile.

## Shared record snippets

For VALIDATION.md (lane VAL-F-DOCS): "docs_r1 rerun (2026-10-27, fresh-context agent): all eight
first-use actions completed from README/SPEC/SPEC-v1/apps/README plus shipped `.prm` sources and
`--help`; implementation matched documented behavior at every check (wheel, CLI, own program,
E_TYPE/E_EXHAUSTIVE repair, native compile + PATH=/nonexistent run, pause/resume/replay/trace,
lock tamper detection, store-info/migrate meta-1). Not passed as a docs-only item: README falsely
says general `compile` rejects `E_NATIVE_UNAVAILABLE`; `inspect` fails `E_STORE_SCHEMA` on general
stores with no public note; builtin/host-operation inventory, compiled-binary flags and general
grant names are absent from top-level public docs. Evidence: `language/validation/docs_r1/`."

For REMEMBRANCE.md: "README 'Run a general program' still carries the pre-native
`E_NATIVE_UNAVAILABLE` sentence; `inspect` is schema-1 only while `trace` is the general tool and
neither doc says so; SPEC-v1 needs a builtin/host-operation signature table before any first-use
claim; the wheel ships no examples although the README tells wheel users to run them."
