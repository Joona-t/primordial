# Summary

Lane: documentation repair after the independent VAL-F-DOCS first-use trial
(`validation/docs_r1/report.md`, eight defects). Date 2026-10-27. Agent: Claude.

All eight defects are addressed in the public documents (`README.md`, `SPEC-v1.md`,
`apps/README.md`); no product code, test, assertion or shared record was edited. Every
documented command, flag, diagnostic code and message in the new text was executed on
this machine through a wheel built and installed exactly as the README says, from a
directory outside the checkout with `PYTHONPATH` unset, and the compiled binary was
run with `env -i PATH=/nonexistent`. Evidence files (probe programs, grant files,
sanitized build and test logs) are under `reports/docs_repair_1/`; scratch remains at
`/private/tmp/docs_repair_1/`.

This is a documentation repair, not a VAL-F-DOCS pass: the lane's verdict requires a
fresh-context tester to redo the first-use workflow from the revised documents.

# Reproduced

Each defect was reproduced before writing, with the installed CLI (`primordial`
0.1.0 from the freshly built wheel, Python 3.11.17, setuptools 84.0.0, cargo/rustc
1.99.1 Homebrew, `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`):

1. `compile notes.prm --output notes-native --json` → `"status": "compiled"`,
   backend `rust-aot-erased-1`, 4,398,368-byte Mach-O arm64 executable. The README
   sentence "General `compile` currently rejects E_NATIVE_UNAVAILABLE" was false.
2. `inspect --store notes.sqlite --run-id notes-1 --json` on a general store →
   exit 1, `E_STORE_SCHEMA` "Store schema is not Primordial Core v1"; the same
   store answers `runtime-inspect` and `trace`. No public sentence said so.
3. `SPEC-v1.md` named no builtin or host operation; the registry lives in
   `primordial/general/checker.py` (`defaults()`) and `primordial/general_runtime.py`
   (`SIGNATURES`), which a user of the wheel cannot be expected to read.
4. `./notes-native --help` → `E_ARGUMENT` "Unknown or incomplete option --help",
   exit 1; no arguments or stdin → `E_INPUT`; `--inputs` / `--input-file` work. No
   public document described this.
5. Grant names and the `--capabilities` shape appeared only in `apps/README.md` and
   the fixture; ungranted run → `E_PERMISSION` "Host has not granted: outbox.write,
   store.read, store.write".
6. `unzip -l primordial_language-0.1.0-py3-none-any.whl` → 76 files, no `examples/`,
   `apps/`, `SPEC*.md` or `README.md`; the sdist (`build_sdist`) does contain them.
7. `build_meta.build_wheel('dist')` printed four "Package would be ignored" blocks
   (`primordial.native_src`, `.native_src.src`, `.native_src.src.bin` and, since the
   licensing lane's `notice_resources` package data, `primordial.notice_resources`);
   the wheel nevertheless carried 22 `native_src` and 10 `notice_resources` members and
   native compile worked from site-packages.
8. The banner linked `../ops/RESUME.md` and `../ops/STATUS.md`, which are outside
   `language/` and absent from both archives.

# Fixed

`language/README.md`

- Banner: the `ops/` links are kept for repository readers and labelled as outside
  `language/` and the archives; package users are sent to "Install as a package".
- Install section: states what the wheel does and does not carry (examples, apps and
  specs are in the checkout and the sdist, so `language/...` paths refer to a
  checkout); explains the expected setuptools "would be ignored" warnings and how to
  confirm the package data is present; replaces "`check|run|compile|inspect`" with the
  actual rule (`primordial --help` lists every subcommand) and distinguishes `inspect`
  (schema 1 only, `E_STORE_SCHEMA` on a general store), `runtime-inspect` (schema 2)
  and `trace` (either).
- "Run a general program": the false `E_NATIVE_UNAVAILABLE` sentence is gone. Two new
  subsections follow. "Durable general programs" gives a twelve-line `notes.prm`, the
  `run --entry persist --store --run-id --allow` command (with `mkdir -p out`, because
  a missing store directory is `E_HOST_IO`), the observed pause/resume/replay
  behaviour, `E_RUN_MISMATCH`, `E_PERMISSION`, the complete effect-name list, the
  `--capabilities` JSON shape with all four keys, the resource rule (`state.*`,
  `mailbox.*`, `file.read` use the first argument; everything else is admitted on
  `default`), `E_GRANT_UNKNOWN`, `E_CONFIG` for mixing `--allow` with `--capabilities`,
  and `runtime-inspect`. "Compile a general program to a native executable" gives the
  `compile` command and what it does, its requirements and refusals
  (`E_NATIVE_TOOLCHAIN`, `E_NATIVE_BUILD`, `E_NATIVE_SPACE`, `E_HOST_IO`), the
  `PRIMORDIAL_CARGO_TARGET_DIR` variable and the default cache path, `--emit-ir` /
  `--emit-rust`, and the binary's interface: accepted options, no stdin, no `--help`
  (`E_ARGUMENT`), `E_INPUT`, one JSON line of output, exit statuses, cross-engine
  resume and trace, and the notices obligation.
- v0.1 section: `inspect` is marked as the schema-1 tool with the exact rejection on a
  general store.

`language/SPEC-v1.md`

- New section "Builtin functions and host operations": a table of the 13 pure
  builtins (signature, behaviour, Err texts, limits) and a table of the 17 host
  operations (signature, required effects, behaviour, Err texts, `checkpoint()` as the
  pause point), followed by the opaque-handle rule, the grant resource rule and the
  foreign-registry note. Signatures were copied from `checker.py` and
  `general_runtime.SIGNATURES`; behaviours were observed with the probe programs.
- Trace paragraph: `inspect` is schema-1 only; `runtime-inspect` dumps a schema-2 run.
- Repair guide: rows for `E_HOST_REQUIRED`, `E_PERMISSION` and `E_RUN_MISMATCH`.
- Closing paragraph: the "supplied by their later roadmap owners" sentence is
  replaced by pointers to the README's durable and native sections and a description
  of `primordial fmt` (`--check` → `E_FORMAT`, `--write`) and `primordial lsp`.

`language/apps/README.md`

- A paragraph after the run-ID note explains `apps/fixtures/capabilities.json`:
  which effect covers which resource (`warehouse`, `jobs`, `default`), that
  `mailboxes` fixes the capacity of `jobs` at 4, that the indexer needs no grants,
  and that `--allow` is the unscoped alternative that cannot be combined.

# Not fixed and why

- The wheel still ships no examples, apps or specifications. Changing `pyproject.toml`
  or `MANIFEST.in` is product packaging owned by the distribution lane; the README now
  says where those files are instead.
- The setuptools warning is explained, not silenced; silencing it means a
  `pyproject.toml` change (same reason).
- The compiled binary still has no `--help`; adding one is product code. The README
  documents the interface instead.
- A compile without `PRIMORDIAL_CARGO_TARGET_DIR` and a first build into an empty
  cache were not run (the machine rule fixes the shared cache). The README states the
  default path from `native_backend.target_root()` and gives only the warm-cache
  timing that was observed.
- `derive`, `spawn_derive`, `await_derive`, `cancel_child`, `mailbox_send`,
  `compact`, `recover` and `artifact_text` were not exercised by the probes; their
  table rows come from `SIGNATURES` and the runtime source (`_local`, child and
  mailbox code paths) and from `apps/README.md`. The pure builtins, `remember`,
  `checkpoint`, `publish`, `read_text`, `state_get`, `state_version`, `state_put`,
  `mailbox_version` and `mailbox_receive` were observed.
- No fresh-context rerun of VAL-F-DOCS was performed; that is the validator's step.

# Files Changed

- `language/README.md` (edited; banner, install section, general-program section
  with two new subsections, v0.1 inspect note)
- `language/SPEC-v1.md` (edited; builtin/host-operation section, trace note, three
  repair-guide rows, closing paragraph)
- `language/apps/README.md` (edited; capabilities paragraph)
- `language/reports/docs_repair_1.md` (this receipt)
- `language/reports/docs_repair_1/` (new): `notes.prm`, `builtins.prm`,
  `stateprobe.prm`, `caps.json`, `caps-state.json`, `caps-nobox.json`,
  `build-wheel.log`, `test_distribution.log`

No product code, tests, `diagnostic-codes.json`, `VALIDATION.md`, `REMEMBRANCE.md`,
`plan.md`, `BUGS_AND_ITERATIONS.md`, `ops/STATUS.md` or `ops/RESUME.md` were touched.
Other lanes' uncommitted edits to `README.md` and `SPEC-v1.md` (trace paragraphs,
recursion-depth paragraph) were left in place; all edits here were anchored string
replacements, not rewrites.

# Verification

Everything below was executed by this agent on 2026-10-27; commands and outputs are in
the conversation and, for the build and the test file, in `reports/docs_repair_1/`.

| Check | Observed |
|---|---|
| `build_meta.build_wheel('dist')` from a copy of `language/` (python3.11, setuptools 84.0.0) | exit 0; 438 log lines; four "Package would be ignored" warnings; wheel 76 files, 22 `native_src`, 10 `notice_resources`, `LICENSE`/`NOTICE` in `dist-info/licenses/`, no examples/apps/specs |
| `build_meta.build_sdist('dist')` | exit 0; archive contains `README.md`, `SPEC.md`, `SPEC-v1.md`, `apps/**`, `examples/**`, `LICENSE`, `NOTICE` |
| venv + `pip install --no-index --no-deps`; `primordial --version` from an unrelated dir, `PYTHONPATH` unset | `0.1.0`; `check`/`run` of `collections.prm` → 6 |
| `run notes.prm` (pure `main`) | `"groceries: milk"` |
| `run notes.prm --entry persist` without `--store` | `E_HOST_REQUIRED` "remember requires a granted host runtime", exit 1 |
| durable `persist`, no grants | `E_PERMISSION` "Host has not granted: outbox.write, store.read, store.write", exit 1 |
| durable `persist` with `--allow`, three identical invocations | paused (exit 0) → complete with `Receipt` (exit 0) → identical replay |
| same run ID, changed input | `E_RUN_MISMATCH` |
| `--capabilities` with `default` resources / with `other` / with `--allow` too / unknown effect | paused / `E_PERMISSION` "Host did not grant store.write on default" / `E_CONFIG` "Use either scoped capabilities or --allow, not both" / `E_GRANT_UNKNOWN` "Unknown effect: store.rea" |
| `--store out/notes.sqlite` with `out/` absent | `E_HOST_IO` (hence `mkdir -p out` in the README) |
| README durable snippet verbatim in a fresh directory (`mkdir -p out`, three runs) | paused, complete, replay |
| README capabilities JSON example verbatim (`files`/`root` included) | paused (accepted) |
| `inspect` on the general store / `runtime-inspect` / `trace --source notes.prm` | `E_STORE_SCHEMA` exit 1 / full dump exit 0 / 3 calls mapped to `notes:12:34`, `13:22`, `14:10`, `source: matched` |
| `builtins.prm` probe | `["42","List index out of bounds","a+b+c","7","2","yes"]`; `"abc"` → "Invalid I64 text"; `"-0"` → "0"; 20-digit → "I64 overflow" |
| `stateprobe.prm` probe (state, mailbox, file ops) | `["E_STATE_MISSING","0","1","first","E_MAILBOX_EMPTY","hello config\n","E_FILE_READ"]`; `state_put` with wrong expectation → `E_VERSION_CONFLICT`; mailbox without capacity → `E_SCOPE` "Unknown host mailbox"; `mailbox_receive` without `store.read` declared → `E_EFFECT_MISSING` |
| `compile notes.prm --output notes-native --json` (installed CLI, shared cache) | compiled, `rust-aot-erased-1`, 14.1 s and 13.0 s on two runs; Mach-O 64-bit arm64, 4,398,368 bytes; second compile onto the same path → `E_HOST_IO` "Native output already exists" |
| binary, `env -i PATH=/nonexistent` | `--help` → `E_ARGUMENT` exit 1; no args / stdin → `E_INPUT` exit 1; `--inputs`, `--input-file`, `run --input-file` → complete exit 0, identical with and without `--json`; wrong type → `E_INPUT_TYPE`; `--entry persist` without store → `E_HOST_REQUIRED`; `--fuel 3` → `E_BUDGET`; `--depth-limit 0` → `E_BUDGET` "Positive fuel and depth1..256 required" |
| binary durable runs | no grants → same `E_PERMISSION` text; `--allow` three runs → paused/complete/replay; `--capabilities caps.json` → paused; `runtime-inspect` subcommand → dump; reference `trace` of the binary's store → matched source; reference resumed the binary-paused run and the binary resumed a reference-paused run, both → complete |
| `notices --output DIR --json` | 116 packages, 0 unresolved, 2 caveats, 121 entries written |
| `primordial fmt notes.prm --check --json` / `fmt notes.prm` | `E_FORMAT` "Source requires canonical formatting" exit 1 / canonical source printed |
| `python3.11 -m unittest language/tests/test_distribution.py -v` (Rust present, shared cache) | **8 passed**, 20.6 s, exit 0 (`reports/docs_repair_1/test_distribution.log`) |
| Link check over the three edited files | every relative link target exists; README anchors `#install-as-a-package-optional`, "Durable general programs", "Compile a general program to a native executable" present |

Not run: the full test suite (integrator's step), any Lean or live test, a build
without `PRIMORDIAL_CARGO_TARGET_DIR`, a cold-cache compile, and the fresh-context
VAL-F-DOCS rerun.

# Shared record snippets

For `VALIDATION.md` (lane VAL-F-DOCS, after the docs_r1 entry):

"docs_repair_1 (2026-10-27, Claude): the eight docs_r1 defects are addressed in
`README.md`, `SPEC-v1.md` and `apps/README.md` with text verified by executing every
documented command through a freshly built and installed wheel: the false
`E_NATIVE_UNAVAILABLE` sentence is replaced by a verified native-compile section
including the binary's options, `E_ARGUMENT` on `--help`, `E_INPUT`, exit statuses and
cross-engine resume; `inspect` is documented as schema-1 only with `runtime-inspect`
and `trace` for general stores; SPEC-v1 gained a 13-row pure-builtin table and a
17-row host-operation table (signatures from the checker/runtime registries, Err
texts observed); grant names, the `--capabilities` shape and the `default` resource
rule are in the README; the wheel's contents versus the sdist, the expected setuptools
warnings and the repository-only `ops/` links are stated. `test_distribution.py`: 8
passed. Not a VAL-F-DOCS pass: requires a fresh-context rerun from the revised
documents. Receipt: `reports/docs_repair_1.md`."

For `REMEMBRANCE.md` (continuation section):

"Documentation repair after the first-use trial: the README had kept a pre-native
sentence after native compile landed, and the two things a first program needs most
(the builtin/host-operation vocabulary and the compiled binary's interface) were
written down nowhere public. Both are now in SPEC-v1 and the README, each line checked
by running it. Still open: a `--help` for compiled binaries, shipping examples in the
wheel or silencing the package-data warning (packaging decisions), and the
fresh-context VAL-F-DOCS rerun."
