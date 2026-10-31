# VAL-F-DOCS revalidation r3: fresh-context first-use test after the third and last documentation repair

Date: 2026-10-31. Lane: VAL-F-DOCS (`ops/contracts/VAL-F-DOCS.md`), revalidation round 3 after
`reports/docs_simplicity_repair_3_2026-10-29.md` (HEAD `de4712b`). Tester: a fresh-context agent (Claude)
that read only the public documents a new user sees (`language/README.md`, `SPEC.md`, `SPEC-v1.md`,
`apps/README.md`, `ROADMAP.md`, `LICENSE`, `NOTICE`, `CONTRIBUTING.md`, `pyproject.toml`, `MANIFEST.in`
and the sources and fixtures they link: `examples/general/collections.prm`, `examples/remembrance.prm`,
`examples/rejected/*.prm`, `apps/*.prm`, `apps/fixtures/*.json`, `proofs/README.md`,
`proofs/examples/inventory-reserve.json`, `proofs/examples/pure_scope.prm`), plus, as the lane instruction
required, the earlier report `validation/docs_revalidation_r2/report.md` and the repair receipt
`reports/docs_simplicity_repair_3_2026-10-29.md`. No other receipt, REMEMBRANCE, ops/, design/ or
validation/ file was read, with two mechanical exceptions disclosed below (an `ls`/`grep -c sha256` on
`ops/lean-toolchain-receipt.json`, which the README tells the user to consult, and one `grep -l` count over
`reports/**/build-receipt.json` for a README claim); `tests/test_docs.py` was read only after the trial, to
compare. Work directory: `/private/tmp/docs_r3/` (left in place; `language/` there is an `rsync` copy of the
checkout's `language/` taken at the start). The full command log is in [transcript.md](transcript.md);
labels such as `4c` or `L9` below refer to it.

**Verdict: PASS. All seven first-use steps were completed from the public documents alone, with no detour
and no statement that misled a step. Every one of the eight r2 lows is closed: each repaired sentence was
re-verified against the installed CLI with this session's own inputs, and the native halves (lows 1 and 3)
against a binary compiled in this session. The README `notes.prm` block, the apps/README walkthrough and the
SPEC-v1 syntax inventory run as printed. A fresh adversarial pass over every sentence the repair wrote or
rewrote found the quoted messages and claimed behaviours as stated, with two imprecisions at the edge of the
lock paragraph (one quoted message that covers one of the two cases it is attached to, and a second
reference/binary code divergence next to a sentence that says "one exception") and one shipped-source
inconsistency with the SPEC's "one spelling" rule. Four new lows in all; none affected a step.**

The two imprecisions, stated up front so the owner can read the gate as strictly as they wish:

- README compile section and SPEC-v1 lock paragraph attach one quoted message, `E_LOCK_MISMATCH` "Closure
  hash differs from lock", to two conditions ("the lock's module set and closure hash"). A forged closure
  hash prints exactly that on both engines (L9 `f1`). A lock whose module set differs prints
  `E_LOCK_MISMATCH` "Closure differs from lock; unlocked: ['queue_util'], unused: []" on both engines (L9
  `f2`). The code and the meaning agree; the quotation fits one of the two cases. As in r2's low 1, I do not
  count this as a wrong statement; it is defect 1 below with a one-clause fix.
- SPEC-v1 says the binary applies the same rule "with the same codes and messages (one exception: an
  unreadable lockfile path ...)". A consistent lock carrying an entry for a module that is not in the
  closure is `E_LOCK_MISSING` "Locked module phantom is missing at phantom.prm" on the reference (which
  reads the disk) and `E_LOCK_MISMATCH` "Closure differs from lock; unlocked: [], unused: ['phantom']" on
  the binary (which, as the same paragraph says, reads no module files) (L9 `f3`). The paragraph's own
  description lets a reader derive the divergence, and it needs a forged lock to reach; defect 2 below.

## Toolchain actually used

- Python: `~/.local/bin/python3.11` (3.11.17, setuptools 84.0.0 in that interpreter) for the build and the
  venv; the README's install block was run as written (1a, 1c). The venv that `python3.11 -m venv` created
  carries setuptools 79.0.1 (K1), which is what `primordial package` then recorded.
- Installed CLI: `/private/tmp/docs_r3/venv/bin/primordial` 0.1.0 (`$P` below), always with `PYTHONPATH`
  unset (the wrapper unsets it; 1d prints `PYTHONPATH=<unset>`), from `/private/tmp` or the work directory.
- Cargo 1.99.1 (Homebrew), `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`,
  `--offline --locked`; rustc 1.99.1 (4a). Two binaries were compiled: my `desk-native` (4a, 15.4 s wall)
  and the README's `notes-native` (N1, 15.3 s wall).
- Lean 4.35.0 at `/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean` for the contract
  step (C1) and `proofs/check.py` (C3). Per the brief, that path was used only to confirm what the README's
  install sentence leads to (low 5), never as the instruction.
- Documents and sources: the `rsync` copy at `/private/tmp/docs_r3/language/` (README: build from a copy to
  keep `build/` and `*.egg-info` out of the checkout).
- Disk: 11 GiB free at launch, 9 GiB at the end; scratch used 395 MiB (`du -sh /private/tmp/docs_r3`), the
  largest part the copied `language/` tree (345 MiB, of which `reports/` and `validation/` are 328 MiB).

## Closure of the r2 lows (validation/docs_revalidation_r2)

| # | r2 low | Status | Evidence this session (repaired sentence AND installed CLI, own inputs) |
|---|---|---|---|
| 1 | (imprecise) "same messages" for the binary's `E_LOCK_MISSING` | **closed** | README and SPEC-v1 now say the codes and messages are shared except that after `Lockfile cannot be read: ` each engine prints its own OS error text. Observed on both engines for three unreadable shapes: nonexistent path, reference `[Errno 2] No such file or directory: 'app/nonexistent.lock'`, binary `No such file or directory (os error 2)`; a directory, `[Errno 21] Is a directory: 'app'` vs `Is a directory (os error 21)`; a mode-000 file, `[Errno 13] Permission denied: 'out/unreadable.lock'` vs `Permission denied (os error 13)`; no store created (L1). `E_LOCK_INVALID` "Lockfile hash does not match its content" (four corruptions), `E_LOCK_INVALID` "Lockfile is not valid JSON" and `E_LOCK_SCHEMA` "Unsupported lockfile schema" byte-identical on both engines, no store created (6b). The sentence's new module clauses hold too: the binary with a lock of the pre-edit program → `E_LOCK_MISMATCH` "Locked module notes has changed" (N1) / "Locked module desk has changed" (4c); a binary and a lock copied alone into an empty directory start a new identity (`paused`), where the reference with the same lock and no module files is `E_LOCK_MISSING` (L9). |
| 2 | (missing) `undetermined` for a schema-1 store | **closed** | README names `undetermined`, the `paused` exception and the `--source` remedy. `examples/remembrance.prm` run to `complete` in a fresh store (paused 4/8, paused 7/8, complete, replay; `user_version 1`, `primordial-core-1`): `trace` without `--source` → "status: undetermined — legacy journals record no run result; pass --source to distinguish complete from interrupted" (`--json`: `status undetermined`, `outcome None`); with `--source` → "status: complete — every declared step has a receipt and the last is return"; a store with one invocation → "status: paused — the last receipted step returned Unit, which only checkpoint does"; a checking but different v0.1 source → `undetermined` plus "source does not match this run — no mapping given" (L2, A1). |
| 3 | (missing) where a scoped refusal happens | **closed** | README states both timings, the `trace` view and the later resume. Both engines, fresh stores: a capabilities file lacking `outbox.write` → `E_PERMISSION` "Host has not granted: outbox.write", no store file; `--allow store.read` → "Host has not granted: outbox.write, store.write", no store (4c); a file granting all three effects on resource `other` → `E_PERMISSION` "Host did not grant store.write on default", exit 1, store file present (102400 bytes), `trace` → "status: error — no result, no pending intent and no journaled call", `calls (0 journaled)`; the same run ID with `--allow store.read,store.write,outbox.write` and no `--lock` → `paused`, then `complete` (L3; reference and `desk-native` alike). |
| 4 | (missing) worker at version 2 needs `expected` 2 | **closed** | apps/README quotes `{"queue":"jobs","expected":2}` and names `E_VERSION_CONFLICT`. Walkthrough run literally from the document's blocks: enqueue `Ok 0`; `worker.json` ×3 → paused, paused, complete (`WorkReceipt` job `sum-1`, status `complete`); fourth → replay; `--entry version {"queue":"jobs"}` → 2; the shipped `worker.json` under `worker-2` → `E_VERSION_CONFLICT` "Mailbox version differs from expected version", exit 1; `{"queue":"jobs","expected":2}` under `worker-3` → `complete`, `Err ["E_MAILBOX_EMPTY"]`, exit 0, and replays (W1). |
| 5 | (missing) Lean install step | **closed** | README now says: download the archive, check its SHA-256 against the receipt, extract the `.tar.zst` with a zstd-aware `tar` (`bsdtar -xf …` on macOS; GNU tar with `--use-compress-program=unzstd`), pass `<extracted directory>/bin/lean`. Checked from the archive name forward: the receipt the sentence points at exists (`ops/lean-toolchain-receipt.json`, 423 bytes, one `sha256` field; not otherwise read); macOS `bsdtar 3.5.3 - libarchive 3.7.4` lists the local `lean.tar.zst` (18 534 members) and extracts from it (`bsdtar -xf … lean-4.35.0-darwin_aarch64/bin/lean`, exit 0), so "zstd-aware" holds here although `bsdtar --help` never says zstd; the archive's top-level directory is `lean-4.35.0-darwin_aarch64/` and it contains `bin/lean`, so `<extracted directory>/bin/lean` is `lean-4.35.0-darwin_aarch64/bin/lean`; `unzstd` is on PATH (Homebrew) for the GNU form. The already-extracted toolchain at that relative path answers `lean --version` 4.35.0 and drove `contract approve/check/prove` (35 cases) and `proofs/check.py` (green, 3.6 s) with the `--lean <dir>/bin/lean` shape `proofs/README.md` shows (C1, C2, C3). A full extraction was not repeated (about 1 GiB, five lanes sharing 9 GiB); extracting `bin/lean` alone yields a binary that aborts for lack of `lib/`, which is my shortcut, not the sentence. |
| 6 | (ambiguous) `fmt` sentence vs `pure_scope.prm` | **closed** | README: "every program in the four shipped locations that checks passes `fmt --check`" and one sentence on the repository-only fixture. Observed: `changed: false` on `collections.prm`, `remembrance.prm`, four `apps/*.prm --root language/apps`; the three `examples/rejected/*.prm` → `E_TYPE`, `E_EFFECT_MISSING`, `E_CONSUMED`; `proofs/examples/pure_scope.prm` checks and `fmt --check` → `E_FORMAT` "Source requires canonical formatting" (L6). The SPEC-v1 inventory extracted literally (with a two-line `utilities.prm`): checks, `changed: false`, `main {"input":[7]}` → 7, `sign {"n":-4}` → -1, `cents` with a `Product` → 199 (L6). |
| 7 | (missing) `E_TYPE` orientation at a binary operator | **closed** | SPEC-v1 row now states the rule with the `copies - who` example. Own modules: `copies - who` → `E_TYPE` "Expected Text, received I64" at 4:17, the `-`; `who - copies` → "Expected I64, received Text" at 4:14, the `-`; the rule also holds for `who == copies` ("Expected I64, received Text" at the `=`) and `a && n` ("Expected I64, received Bool" at the `&`) (L7). |
| 8 | (observation) setuptools 80.9+ vs a 79.0.1 build | **closed** | README now says which: the minimum is declared and enforced only by a PEP 517 front end; the direct call and `package` use the interpreter's setuptools, `package` refuses only its absence and records the version. Observed: `pyproject.toml:6` `requires = ["setuptools>=80.9"]`; direct `build_meta` builds with 84.0.0 (1a) and 84.2.1 (K2); `primordial package` in the venv (setuptools 79.0.1) → `built` with `"setuptools": "79.0.1"` in `build-receipt.json` (K1); `pip wheel` (isolated, offline) → "Could not find a version that satisfies the requirement setuptools>=80.9", so a front end does enforce it; a venv without setuptools → `E_PACKAGE_TOOLCHAIN` "setuptools is required in the building interpreter: ..." and no output directory (K2, K3). One nuance is defect 4. |

## Per-step table

| # | Step | Done | Docs sufficient | Docs wrong | Docs missing | Notes |
|---|---|---|---|---|---|---|
| 1 | Build wheel, install into a fresh venv, run the CLI from an unrelated directory without PYTHONPATH | yes | yes | no | no | README install block verbatim with `python3.11`: wheel built; exactly the four predicted "absent from the `packages` configuration" warnings; `unzip -l … | grep native_src` lists 23 members; wheel holds `proof_resources/ContractModel.lean` and `notice_resources/` only, no `design/`, `proofs/`, `examples/` or `apps/`; sdist carries README, SPEC, SPEC-v1, apps, examples and no `design/`/`proofs/` (1a, 1b). Venv + `pip install --no-index --no-deps`; `primordial --version` → `0.1.0`; `--help` from `/private/tmp` with `PYTHONPATH=<unset>` lists 17 subcommands with one-line descriptions; every `NAME --help` answers (1c, 1d, 1e). |
| 2 | New application with a record, a union, a match and an imported module | yes | yes | no | minor | `queue_util.prm` (record `Ticket`, two functions) imported by `desk.prm` (union `Action { Open(Text, I64), Close(Text), Sweep() }`, union and list matches, `if` expressions returned and bound with `let`, qualified `queue_util::Ticket` type and record literal, pure `main`, durable `persist`). Checked, ran ("2 open, 2 urgent: escalate"; with a `Sweep` "0 open, 0 urgent: calm") and passed `fmt --check` at the first attempt, written from SPEC-v1 alone (2a). Missing (low, observation): nothing in SPEC-v1 says a function may call one declared later (`apply` calls `drop`); it worked. |
| 3 | Deliberate type error, repaired with the documented guide only | yes | yes | no | no | `Open(Text, Text)` with `priority: priority` in the record literal → `E_TYPE` "Expected I64, received Text" at the field (19:105) (3a). Guide row ("explicitly parse text and match its Outcome"): `match parse_i64(priority)` with only an `Ok` arm → `E_EXHAUSTIVE` "Missing cases: Err" (guide row); `Err` arm added → checked, ran, `fmt --check` passes (3a). The repaired row's operator clause was then tested separately (low 7). |
| 4 | Compile natively; run the binary with an empty environment exactly as the docs say | yes | yes | no | no | `compile app/desk.prm --output desk-native --json` → `compiled`, `rust-aot-erased-1`, `cleared_environment: []`, `rustflags_channel`, pinned `release_profile`, notices `complete` (116 packages), 15.4 s wall (4a). `env -i PATH=/nonexistent ./desk-native --inputs …` → one JSON line, exit 0; `--input-file`, `--json`, `--entry main`, `--timing` (one JSON line on stderr), `--fuel 10` → `E_BUDGET`, `--depth-limit 1` → `E_RECURSION`, `--depth-limit 0` → `E_BUDGET` "Positive fuel and depth1..256 required", `--help`/`--root`/`--stop-after` → `E_ARGUMENT` "Unknown or incomplete option …", no inputs → `E_INPUT`, wrong member → `E_INPUT_TYPE` (4b). Lock rule on the binary: `E_LOCK_REQUIRED` with the quoted message and no store (4c), `--lock app/primordial.lock` → `paused`, the CLI resumes → `complete`, the binary replays with and without the lock, a foreign lock → `E_LOCK_MISMATCH` "Locked module desk has changed", `--allow store.read` → the same `E_PERMISSION` text on both engines, `runtime-inspect` subcommand (4c). |
| 5 | Durable general run: pause, resume, replay; inspection and trace commands | yes | yes | no | no | Without `--lock`: `E_LOCK_REQUIRED` exit 1, no store file (5a). With `--lock`: `paused` → `complete` with Receipt → replay without `--lock`. Changed inputs or entry → `E_RUN_MISMATCH`; second ID without lock → `E_LOCK_REQUIRED`. `runtime-inspect` dumps identity/journal/outbox; `inspect` → `E_STORE_SCHEMA` "Store schema is not Primordial Core v1". `trace`: status, three calls, hidden-bodies and redaction notes, journal-holds-no-diagnostic note; `--source app/desk.prm` maps `desk:59:34`, `60:22`, `61:10`; a checking non-matching source → "source does not match this run — no mapping given"; `--show-bodies --show-receipts --json`; a paused run → `paused` with its explanation; the binary's store traced with positions (5a, A1). README `notes.prm` block extracted and run literally: `E_LOCK_REQUIRED` first, `created`/`paused`, `complete`, replay with and without lock, `E_PERMISSION` "Host has not granted: outbox.write, store.read, store.write" with the store untouched, `E_HOST_IO` for a missing store directory, `E_LOCK_MISMATCH` "Locked module notes has changed" after an edit, `lock --update` `changed: ["notes"]` (N1). apps/README blocks run literally: add-1 paused/12 v1, reserve-1 paused/7 v2, read-1 7 v2, `version` → 2, indexer `green`→doc-a/doc-c, `blue`→none, `🜂`→doc-a, `red`→doc-c (W1). |
| 6 | Create and verify a lockfile; see a tampered module rejected | yes | yes | imprecise (defects 1, 2) | no | `lock` → `created`, `primordial.lock` beside the entry, modules `["desk","queue_util"]`, no absolute paths, `schema primordial-lock-1`; again → `unchanged` (4a, 6a). After editing `queue_util.prm`: `check`, pure `run`, durable `run` and `compile --lock` all `E_LOCK_MISMATCH` "Locked module queue_util has changed"; no store and no binary created (6a). Without `--lock` the edited program runs (6a). `lock --update` → `updated`, `changed: ["queue_util"]`. Moved module → `E_LOCK_MISSING` "Locked module queue_util is missing at queue_util.prm"; second program at the default path → `E_LOCK_EXISTS` "Lockfile exists and differs; pass --update to replace it", `--output` resolves it; v0.1 `--lock` → `E_ARGUMENT` "Lockfiles apply to general module programs, not v0.1 workflows" (6a). Corrupted and forged locks on both engines: 6b, L1, L9 (closure row 1 and the adversarial pass). |
| 7 | `store-info` and `migrate` on my store | yes | yes | no | no | `store-info` (text and `--json`) on the binary-created store: `user_version 2`, `primordial-general-2`, eleven tables with row counts, `migrations: []` (7a). `migrate --to meta-1` → `migrated`, backup `out/native.sqlite.pre-meta-1.bak` with hash, `user_version` unchanged, `store_meta` (4 rows) and `store_migrations` (1) added; repeat → `unchanged`; `--to meta-2` → `E_MIGRATION_UNKNOWN` "Unknown migration meta-2; supported: meta-1"; nonexistent store → `E_HOST_IO` "Store does not exist: …", nothing created (7a). Both engines replayed `native-1` on the migrated store and `trace` read it (7a). v0.1 store → `user_version 1`, `primordial-core-1` (L2). |

Step "contract with the pinned Lean" (folded into the lane's step list by the brief): existing dir →
`E_HOST_IO` "[Errno 17] File exists: 'work/ctr/pre'"; hand-made 0755 dir → `E_CONTRACT_AUTHORITY`
"Authority directory must be private (0700)"; fresh dir → `authority_created`, `drwx------`, `signing.key`
0600; `approve` without `--lean` → `E_PROOF_TOOL` "Proof-bearing approval requires explicit pinned Lean
path"; with it → `approved`, `program_hash cd7de553…`, `spec_hash 060ef750…`, 35 cases, `[propext]` only;
`check --inputs {"stock":30,"amount":11}` → `contract_checked`, `Ok(19)`, `proof_applies_to_input: false`;
`{"stock":12,"amount":5}` → `Ok(7)`; the `main` fixture → `E_CONTRACT_SCHEMA` "Unexpected or missing
contract fields"; `{"stock":-3,…}` → `E_REFINEMENT` "Input violates refinement: stock"; `{"stock":4,
"amount":0}` → `Err("quantity must be positive")` as the spec's `expected` says; without `--lean` →
`E_PROOF_TOOL` "Proof-bearing check requires explicit pinned Lean path"; after a source edit →
`E_CONTRACT_APPROVAL` "Approval does not match current program_hash"; `prove` → 35 cases, "Lean (version
4.35.0 …)"; `--lean /usr/bin/true` → `E_PROOF_TOOL` "Lean 4.35.0 is required" (C1). One thing the README's
contract paragraph does not say and I hit: `init-authority --authority-dir language/apps/authority`, inside
a program root, succeeded (`authority_created`); the "must lie outside the program's `--root`" rule is
judged by `approve`/`check`, not by `init-authority` (C1). Not a wrong statement (the README attributes the
message to "every later command"), noted as an observation.

## Exact commands (abbreviated; the transcript has every command with its full output)

`$P` = `/private/tmp/docs_r3/venv/bin/primordial`, `PYTHONPATH` unset; cwd `/private/tmp/docs_r3/work`
unless shown. The application sources (`app/queue_util.prm`, `app/desk.prm`, `app/actions.json`,
`app/sweep.json`) and the three repair-stage diffs are printed in the transcript under `[2-sources]` and
`[3-sources]`.

```sh
# 1. build + install (README "Install as a package", run as written with python3.11)
cd /private/tmp/docs_r3/language
python3.11 -c "from setuptools import build_meta; build_meta.build_wheel('dist')"
python3.11 -m venv /private/tmp/docs_r3/venv
/private/tmp/docs_r3/venv/bin/pip install --no-index --no-deps dist/primordial_language-*.whl
cd /private/tmp && $P --version && $P --help          # 0.1.0; 17 subcommands with descriptions

# 2. new application
$P check app/desk.prm --json                          # checked, modules [desk, queue_util]
$P run app/desk.prm --input-file app/actions.json --json      # "2 open, 2 urgent: escalate"
$P fmt app/desk.prm --check --json; $P fmt app/queue_util.prm --check --json   # changed: false

# 3. type error and repair (copies app_broken/, app_fix1/, app_fix2/)
$P check app_broken/desk.prm --json                   # E_TYPE Expected I64, received Text (19:105)
$P check app_fix1/desk.prm --json                     # E_EXHAUSTIVE Missing cases: Err
$P check app_fix2/desk.prm --json && $P run app_fix2/desk.prm --input-file app_fix2/actions.json --json

# 4. lock, native compile, empty-environment run
$P lock app/desk.prm --json                           # created, app/primordial.lock
export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
$P compile app/desk.prm --output desk-native --json   # compiled, 15.4 s wall
env -i PATH=/nonexistent ./desk-native --inputs "$(cat app/actions.json)"
env -i ./desk-native --help | --root | --stop-after   # E_ARGUMENT; no args -> E_INPUT
env -i ./desk-native --entry persist --input-file app/actions.json --store out/native.sqlite \
  --run-id native-1 --allow store.read,store.write,outbox.write           # E_LOCK_REQUIRED, no store
env -i ./desk-native ... --run-id native-1 --allow ... --lock app/primordial.lock   # paused
$P run app/desk.prm --entry persist ... --store out/native.sqlite --run-id native-1 --allow ... --json  # complete
env -i ./desk-native ... --run-id native-1 --allow ...                    # complete (replay)

# 5. durable run under the reference CLI, inspection, trace
$P run app/desk.prm --entry persist --input-file app/actions.json --store out/desk.sqlite \
  --run-id desk-1 --allow store.read,store.write,outbox.write [--lock app/primordial.lock] --json
$P runtime-inspect|inspect|trace --store out/desk.sqlite --run-id desk-1 [--source app/desk.prm] [--show-bodies --show-receipts --json]
# README notes.prm block and apps/README blocks extracted with awk and run literally (readme_notes/, appsrun/)

# 6. lockfile and tamper (copy under app_lock/; corrupt and forged locks app_lock/c*.lock, app_lock/f*_sealed.lock)
$P check|run|run --store|compile ... --lock app_lock/primordial.lock      # E_LOCK_MISMATCH after an edit
$P lock app_lock/desk.prm --update --json                                 # updated, changed [queue_util]
$P check app/desk.prm --lock app_lock/<corrupt>.lock --json; env -i ./desk-native ... --lock app_lock/<corrupt>.lock

# 7. store-info and migrate
$P store-info --store out/native.sqlite [--json]
$P migrate --store out/native.sqlite --to meta-1 [--json]                 # migrated, then unchanged
$P migrate --store out/native.sqlite --to meta-2 --json                   # E_MIGRATION_UNKNOWN

# contract (cwd /private/tmp/docs_r3), LEAN=/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean
$P contract init-authority --authority-dir work/ctr/auth --json
$P contract approve language/apps/inventory.prm --root language/apps --spec language/proofs/examples/inventory-reserve.json \
  --authority-dir work/ctr/auth --approval-name inv-r3 --lean $LEAN --json
$P contract check ... --inputs '{"stock":30,"amount":11}' --lean $LEAN --json    # Ok(19)
$P contract prove language/apps/inventory.prm --root language/apps --spec ... --lean $LEAN --output work/ctr/inventory-proof.lean --json
```

## Fresh adversarial pass (every sentence the repair wrote or rewrote)

The sentences come from the receipt's table and from `git diff 85d69c1..de4712b -- language/README.md
language/SPEC-v1.md language/apps/README.md` (52 insertions, 20 deletions, three files). "As stated" means
the observed code, message or value is the one the document gives.

- README install section (low 8): "`pyproject.toml` declares `setuptools>=80.9`" (line 6, K1); "the shipped
  build receipts record 84.0.0" (one `build-receipt.json` under `reports/`, and it does; grep count only,
  K2); "only a PEP 517 front end (`pip wheel`, `python -m build`) enforces that line" (isolated `pip wheel`
  offline: "Could not find a version that satisfies the requirement setuptools>=80.9"; `pip wheel
  --no-build-isolation` built with 79.0.1, defect 4); "the direct `build_meta` call … and `primordial
  package` use whatever setuptools the interpreter has" (84.0.0, 84.2.1, 79.0.1 all built; K1, K2);
  "`package` refuses only its absence, `E_PACKAGE_TOOLCHAIN`" (observed, with that code and "setuptools is
  required in the building interpreter", K3); "records the version in its receipt" (`"setuptools":
  "79.0.1"`, K1); "a build with 79.0.1 has been observed to succeed" (again, K1). As stated, with defect 4.
- README `fmt` paragraph (low 6): the four locations, the three rejected diagnostics, `pure_scope.prm`
  checks and is `E_FORMAT` (L6). As stated.
- README contract paragraph (low 5): the install sentence is actionable from the archive name (closure row
  5); `proofs/README.md` uses the same `--lean <dir>/bin/lean` shape and its `check.py` runs green (C3). As
  stated.
- README trace paragraph (low 2): `undetermined`, the `paused` exception, the `--source` text "every
  declared step has a receipt and the last is return" (L2). As stated.
- README grants paragraph (low 3): both timings, "creates nothing", `status: error` with no calls, the
  later resume that "pauses and completes as a fresh run would" (L3, both engines). As stated. `--allow`
  with `--capabilities` → `E_CONFIG` "Use either scoped capabilities or --allow, not both"; unknown effect →
  `E_GRANT_UNKNOWN` "Unknown effect: network.send" (L3). As stated.
- README compile section lock sentence (low 1 and the N5 rewrite): `E_LOCK_MISSING` with each engine's OS
  text (L1); `E_LOCK_INVALID`/`E_LOCK_SCHEMA` identical (6b); "compares each locked module's `bytes` and
  `sha256` with the module source text it embeds (`E_LOCK_MISMATCH` "Locked module notes has changed")":
  the binary with the pre-edit `notes` lock prints exactly that (N1), a sealed lock with `bytes` 250 →
  "Locked module queue_util has changed" on both engines (L9 `f6`); "requires the lock's module set and
  closure hash to be the closure it embeds (`E_LOCK_MISMATCH` "Closure hash differs from lock")": a sealed
  lock with a forged `closure_hash` → that message on both engines (L9 `f1`); a sealed lock with a dropped
  module → `E_LOCK_MISMATCH` "Closure differs from lock; unlocked: ['queue_util'], unused: []" on both
  (defect 1); "it reads no module files": binary + lock alone in an empty directory → `paused`, the
  reference there → `E_LOCK_MISSING` (L9). As stated except the quoted message of defect 1.
- SPEC-v1 lock paragraph (low 1): the same checks; "one exception" (defect 2: the phantom entry, L9 `f3`).
  Its unrepaired neighbours: "a path or symlink leaving the root E_LOCK_ESCAPE" → a sealed entry with
  `../queue_util.prm` → `E_LOCK_ESCAPE` "Lock entry for queue_util is not a safe relative path" on both
  engines (L9 `f4`); "two entries on one file E_LOCK_COLLISION" → a sealed entry pointing `queue_util` at
  `desk.prm` is `E_LOCK_INVALID` "Lock entry for queue_util points at desk.prm instead of queue_util.prm"
  on both engines, so the collision case was not reached by that shape (observation, L9 `f5`).
- SPEC-v1 repair guide `E_TYPE` row (low 7): both orders, the operator position, and two more operators
  (L7). As stated.
- apps/README worker sentence (low 4): the request with `expected` 2, `E_VERSION_CONFLICT` for the shipped
  `worker.json` (W1). As stated.
- Beyond the repaired text, exercised because the steps led there: the README `notes.prm` paragraph's
  every quoted status and message (N1); SPEC-v1's `if` rules in my own program (`return if`, `let … = if`);
  multi-field and field-less constructors (`Open(Text, I64)`, `Sweep()`, `"values": []`); `E_INPUT_TYPE`
  "Runtime value does not match desk::Action" for a `true` member (4b); the recursion and fuel options on
  the binary (4b); `trace` on a checking but non-matching source for both schemas (A1). As stated. One
  shipped-source inconsistency with SPEC-v1's "Each construct has one spelling" surfaced while reading
  `apps/inventory.prm` (defect 3).

## Prioritized documentation defects (new this round)

All are low; none blocked a step. `product_defect` marks the one whose fix may belong in the product.

1. **(low, imprecise, doc) README compile section and SPEC-v1 lock paragraph quote one message for two
   conditions.** Text (README): "requires the lock's module set and closure hash to be the closure it
   embeds (`E_LOCK_MISMATCH` "Closure hash differs from lock" otherwise)"; SPEC-v1: "requires the locked
   module set, `closure_hash` and entry to be the closure the binary embeds (E_LOCK_MISMATCH "Closure hash
   differs from lock" otherwise)". Observed: a forged `closure_hash` → that message on both engines; a lock
   whose module set differs (entry dropped, `lock_hash` recomputed) → `E_LOCK_MISMATCH` "Closure differs
   from lock; unlocked: ['queue_util'], unused: []" on both engines (L9). Fix: "(`E_LOCK_MISMATCH`: "Closure
   hash differs from lock" for the hash, "Closure differs from lock; unlocked: […], unused: […]" for the
   module set)".
2. **(low, imprecise, doc) SPEC-v1 lock paragraph: "the same codes and messages (one exception: an
   unreadable lockfile path …)".** A consistent lock with an entry for a module outside the closure is
   `E_LOCK_MISSING` "Locked module phantom is missing at phantom.prm" on the reference and `E_LOCK_MISMATCH`
   "Closure differs from lock; unlocked: [], unused: ['phantom']" on the binary (L9 `f3`): a second code
   divergence, which follows from the paragraph's own "the binary reads no module files" but contradicts
   "one exception". Fix: "two exceptions: … and a lock entry for a module outside the closure, E_LOCK_MISSING
   from the reference's disk check and E_LOCK_MISMATCH from the binary's embedded module set".
3. **(low, missing; product_defect) SPEC-v1 "Each construct has one spelling" and the zero-field constructor
   `Read()`: two declaration spellings are accepted and both are canonical.** `union Request { Read, Add(I64)
   }` (the shipped `apps/inventory.prm:4`) and `union Request { Read(), Add(I64) }` both check; `fmt --check`
   passes both unchanged and `fmt` rewrites neither; patterns and construction require `Read()` (`Read =>`
   is `E_PARSE` "Expected '(', found '=>'", `return Read;` is `E_UNBOUND` "Unknown binding Read") (A1, A2).
   Fix (doc): "a zero-field constructor is declared `Read` or `Read()`; use and patterns always write
   `Read()`"; or (product) have `fmt` normalise the declaration to one spelling and say which.
4. **(low, missing, doc) README install section: "only a PEP 517 front end (`pip wheel`, `python -m build`)
   enforces that line".** `pip wheel` enforces it only through build isolation, its default; `pip wheel
   --no-build-isolation` built the wheel with setuptools 79.0.1 (K2). Fix: "(with build isolation, their
   default)".

Observations that are not defects: compile wall time 15.4 s (mine) and 15.3 s (README's `notes.prm`)
against "about 14 s"; a function may call one declared later in the module (SPEC-v1 does not say); `trace
--source` with a v0.1 program that does not check prints that program's check diagnostic (`E_CONSUMED at
4:25`) rather than "source does not match this run", which follows from "the program is loaded"; `contract
init-authority` accepts a directory inside a program root and the outside rule is applied by `approve`/`check`
(the README attributes the message to "every later command"); `E_LOCK_COLLISION` was not reached by a
duplicate-path entry (L9 `f5`); "the shipped build receipts" (plural) matched one `build-receipt.json`
under `reports/` by name, not read.

## What the docs got right (verified in this session)

- Install block verbatim; the four predicted warnings; `unzip -l | grep native_src` (23); the installed
  command from `/private/tmp` with `PYTHONPATH` unset; 17 subcommands, 17 descriptions, every `NAME --help`;
  wheel and sdist contents exactly as the install caveat describes.
- The lock rule on both engines: `E_LOCK_REQUIRED` with the quoted message and nothing created; resume and
  replay need no lock; `check`, pure `run` and `compile` take it optionally; v0.1 → `E_ARGUMENT` with the
  quoted message; `lock` writes beside the entry, `--output` elsewhere, `E_LOCK_EXISTS` with the quoted
  message, `--update` reports `changed`; `E_LOCK_MISMATCH` (both quoted messages), `E_LOCK_MISSING`,
  `E_LOCK_INVALID`, `E_LOCK_SCHEMA`, `E_LOCK_ESCAPE` on both engines; the lock holds relative paths only;
  the binary reads no module files and compares each locked module with the source it embeds.
- README `notes.prm` and apps/README walkthroughs, extracted from the documents and run literally, produce
  the documented statuses and values, including stock 12 v1 and 7 v2, sequence 0, mailbox version 2,
  `WorkReceipt`, `E_VERSION_CONFLICT` for the shipped `worker.json`, `E_MAILBOX_EMPTY` at `expected` 2, and
  the indexer's four answers; the compiled `notes-native` runs the README's command and resumes under the
  CLI.
- SPEC-v1: the inventory checks, formats and runs; `if` as an expression; constructors with zero, one and
  two fields and their JSON encoding; the `E_TYPE` operator rule in four shapes; default module root;
  recursion bound and fuel on the binary; `E_INPUT_TYPE` and `E_INPUT`.
- Repair guide rows for `E_TYPE`, `E_EXHAUSTIVE`, `E_LOCK_*`, `E_PERMISSION` (both messages),
  `E_RUN_MISMATCH`, `E_STORE_SCHEMA`, `E_MIGRATION_UNKNOWN` matched the diagnostics and their repairs worked.
- Compile section: backend, JSON fields, `cleared_environment`, `rustflags_channel`, `release_profile`,
  notices `complete` with 116 packages, binary options including `--timing`, `--fuel`, `--depth-limit`,
  `--json`, `runtime-inspect`, `E_ARGUMENT` for `--help`/`--root`/`--stop-after`, `E_INPUT`, exit statuses,
  cross-engine resume/replay, identical `E_PERMISSION` text and identical scoped-refusal behaviour.
- `inspect`/`runtime-inspect`/`trace` as described, including `undetermined`, `paused` and "source does not
  match this run"; `store-info`/`migrate` as described, including the backup, unchanged `user_version`,
  `unchanged` on repeat, `E_MIGRATION_UNKNOWN` and `E_HOST_IO`.
- Contract paragraph: every quoted message, the `Ok(7)` / 35-case figures, the Lean install sentence;
  `proofs/README.md` consistent with it; `package` as described, `E_PACKAGE_TOOLCHAIN` when setuptools is
  absent.
- LICENSE (Apache-2.0), NOTICE and CONTRIBUTING consistent with the README's licensing paragraph.

## Comparison with tests/test_docs.py (read after the trial)

`FirstUseClaims` has eight tests, one per r2 low, each asserting a sentence and exercising the reference CLI
(`sys.executable -m primordial` with `PYTHONPATH=language`). Side by side with this trial:

- Lows 1, 2, 3, 4, 6, 7: the tests pin the same behaviours I observed on the reference (same codes,
  messages, statuses and, for low 7, the same columns 17 and 14) and the same sentences. They run the
  reference only; the native halves of lows 1 and 3 rest on `test_durable_policy` (low 1) and on nothing
  (low 3) there, whereas this trial ran both on a binary compiled in the session.
- Low 5 is a text assertion only (the three strings); it does not test that `bsdtar` reads the archive or
  that the directory layout matches. Low 8 asserts text, the `pyproject.toml` line and that `packaging.py`
  names `E_PACKAGE_TOOLCHAIN` and no `80.9`; it does not run `package` or a front end.
- Of this round's four defects, the tests would have caught none: no test covers the module-set clause of
  the lock sentence (defect 1), the phantom-entry divergence (defect 2), the constructor declaration
  spelling (defect 3) or the isolation nuance (defect 4). Nor the observations. A test for defect 1 is
  cheap (a sealed lock with one entry removed, fed to `check --lock`); defects 2 and 3 need a binary and
  `fmt` respectively.
- One difference in method: the tests install nothing and import the checkout; this trial used the wheel.
  The test's `readme_block('`notes.prm`:')` anchor is the one that made my third `notes.prm` extraction
  work; my first two attempts (kept in the transcript) are my own extraction bugs, not findings.

## Limits

- One machine (Apple Silicon macOS, Darwin 27.0.0), one Python (3.11.17; one extra `build_meta` call with
  3.15.2), one Rust toolchain (Homebrew 1.99.1), the shared Cargo cache; cold-cache build time not measured.
- Only the offline `extractive-stub-v1` adapter was in play; my program used `remember`, `checkpoint`,
  `publish` only. `derive`, child jobs, `read_text`, `--foreign-registry`, `--child-grants`, `--provider
  claude`, a genuine uncertain intent for `reconcile`, `lsp`, `--emit-rust`, `--emit-ir`+`verify` on general
  IR, `--stop-after`, crash injection, `package-compare` and `E_LOCK_COLLISION` were not exercised this
  round. `state.*` and `mailbox.*` were exercised only through the apps/README walkthrough.
- The Lean archive was not downloaded (no network) and not fully re-extracted (disk); the install sentence
  was checked by listing and extracting one member from the local archive and by the existing extracted
  toolchain, whose path came from the lane brief and was used only to confirm. The archive's SHA-256 was
  computed (`c0c6f34f…`) but not compared with the receipt, which this lane did not read.
- The `E_PACKAGE_TOOLCHAIN` probe ran the installed package from a venv without setuptools with `PYTHONPATH`
  pointing at the first venv's `site-packages` (the installed wheel, not the checkout); it is the only
  command of the trial with `PYTHONPATH` set.
- The documents were copied at the start of the session; concurrent edits by other lanes after that point
  are not reflected (the checkout shows other lanes' uncommitted changes to `design/lockfile.md`,
  `benchmarks/run.py` and new tests; none of them is a public first-use document).
- No test file under `language/tests/` was run by this lane; nothing was committed; no file outside
  `language/validation/docs_revalidation_r3/` was written in the repository. Scratch (venv, wheel, sdist,
  two binaries, stores, locks, forged locks, probes, contract authority, raw transcript) remains under
  `/private/tmp/docs_r3/` (395 MiB). Disk free at the end: 9 GiB. Ledger rows (one delivery, one own
  failure for the two bad extractions) were appended to `~/.claude/data/ledger-pending.jsonl`: queued, not
  recorded (the Mac mini does not resolve from this network).

## Shared record snippets

For `language/VALIDATION.md` (not edited by this lane):

> **VAL-F-DOCS revalidation r3 (2026-10-31): PASS.** After the third and last docs repair, a fresh-context
> tester completed all seven first-use steps (wheel built and installed into a fresh venv; a new two-module
> application with a record, a two-field union, a field-less constructor, list and union matches and `if`
> expressions; a type error repaired from the guide through `E_EXHAUSTIVE`; native compile and `env -i`
> run; durable pause/resume/replay with `runtime-inspect` and `trace`; lockfile, tamper, corrupt and forged
> locks on both engines; `store-info` and `migrate`; the contract workflow with the pinned Lean) from the
> public documents alone. All eight r2 lows are closed and were re-verified against the installed CLI with
> the tester's own inputs, lows 1 and 3 also against a binary compiled in the session. Four new lows: the
> lock sentence quotes "Closure hash differs from lock" for both the hash and the module-set condition, but
> a differing module set prints "Closure differs from lock; unlocked: […], unused: […]" on both engines;
> SPEC-v1's "one exception" to same-codes misses a lock entry for a module outside the closure
> (`E_LOCK_MISSING` on the reference, `E_LOCK_MISMATCH` on the binary); a zero-field constructor may be
> declared `Read` (shipped `apps/inventory.prm`) or `Read()` (SPEC-v1) and `fmt` keeps both, against "Each
> construct has one spelling"; `pip wheel` enforces `setuptools>=80.9` only with build isolation. None
> affected a step. `tests/test_docs.py` pins the eight repaired behaviours on the reference and would have
> caught none of the four. Report: `language/validation/docs_revalidation_r3/report.md`, transcript beside
> it.

For the root `BUGS_AND_ITERATIONS.md` (not edited by this lane):

> 2026-10-31, VAL-F-DOCS revalidation r3 (independent, fresh context): PASS; the third repair held under a
> wheel install, a new application, the README and apps walkthroughs run literally, and an adversarial pass
> over every rewritten sentence on both engines. Four lows remain, all at the edge of the lock paragraph
> and the formatter: a message quoted for two cases that fits one; a second reference/binary code
> divergence beside "one exception"; two accepted declaration spellings of a field-less constructor (`Read`
> in the shipped `apps/inventory.prm`, `Read()` in SPEC-v1) that `fmt` does not reconcile, against the
> one-spelling rule; and `pip wheel`'s enforcement depending on build isolation. Root cause of the first
> two: the repair re-derived each sentence from the reference CLI with a well-formed lock and did not forge a
> consistent lock to reach the module-set branch; prevention: `test_docs` (or `test_lock_corpus`) feeds a
> sealed lock with one entry dropped and one added to both engines and pins the two messages. Status: open.
