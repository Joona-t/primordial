# Host input file boundary — research, decisions, plan and tests (lane `boundary_r1`)

Recorded 2026-10-27 by Claude on `claude/primordial-language-continue`, lane
`boundary_r1`, before any product code was edited. Binding input:
`ops/decisions/owner-decisions-2026-10-27.md` § "Host input boundary":

> Owner: **"Raise to 16 MiB in both engines."** Decision inputs: the limit becomes 16 MiB
> (16 × 1048576 bytes) for host input files in the Python reference runtime and the Rust
> native runtime alike, matching the existing 16 MiB text value limit; documented in
> `ops/decisions/native-input-boundaries.md` and SPEC; tests on both sides; the benchmark
> protocol's 100k cases become measurable. Source, provider and IR limits are not changed by
> this decision.

## Research: where the 1 MiB bound actually lives

Read in this session (not taken from the earlier receipts, which say the same):

- **Native CLI** (`primordial/native_src/src/cli.rs`): one function `read(path)` bounds
  every host file it opens at 1 048 576 bytes (`take(1048577)`, then
  `E_LIMIT "Host file exceeds 1 MiB"`). It is used by `config()` for `--capabilities`,
  `--foreign-registry`, `--child-grants`, `--fault-config`, `--receipt`, and directly for
  `--input-file`. The input file is read *before* `codec::parse_inputs`, before the
  `--store`/`--run-id` check and before `DurableHost::open`, so a refusal creates no store.
- **Reference CLI** (`primordial/__main__.py`): `--input-file` is read through
  `read_source`, the *source-file* reader (`MAX_SOURCE_BYTES`, message
  `"Source exceeds 1 MiB"`), then `json.loads`, then `execute_general` opens the store.
  `__main__.py` is not owned by this lane (another lane is working there tonight); see
  decision 4.
- **Host file resources** (`primordial/capabilities.py`): `Capabilities.read_file(name,
  declared, limit=1048576)` reads `limit + 1` bytes through `O_NOFOLLOW` descriptors. Its
  callers decide what the length means: `general_runtime.py` (`read_text`) returns
  `Err "E_LIMIT"` when `len(raw) > 1024 * 1024`; the native `durable.rs` `read_text`
  passes `1048576` explicitly and checks `raw.len() > 1048576`. So the observable
  `read_text` bound is set by the callers, not by the default argument.
- **Everything else at 1 MiB stays**: source (`MAX_SOURCE_BYTES`, `verify.rs:760`), a text
  literal (`artifacts.rs`), provider input (`process.rs`), foreign arguments
  (`foreign.rs`), HTTP worker input (`http.rs`), `--max-output-bytes` default. IR stays
  2 MiB (`MAX_IR_BYTES`). Text *values* are already 16 MiB (`value.rs`, `execution.rs`,
  SPEC-v1 "text values to 16 MiB UTF-8").
- **`Path.resolve(strict=True)` on a symlink loop** raises `RuntimeError` on Python
  3.11/3.12 and `OSError(ELOOP)` on 3.13+. `general/checker.py` already carries
  `resolve_path`/`resolve_existing` that map the `RuntimeError` (except `RecursionError`)
  to `OSError(errno.ELOOP, ...)` (fgates_repair_1 D3). `capabilities.file_path` still
  calls `path.resolve(strict=True)` directly; its caller `read_text` catches `OSError`
  (→ `Err "E_FILE_READ"`), so on 3.11 a looping file resource is a traceback instead.
- **Why the 16 MiB figure is safe for the input path**: the file bytes become one JSON
  document; a text value inside it is bounded at 16 MiB anyway, and lists at 1 000 000
  items. The durable runtime embeds the whole input in every intent identity (the
  benchmark finding), so a 7 MB input means 7 MB per intent row; that is a cost the owner
  accepted with the decision, not a semantics change, and it is restated in the decision
  record.

## Decisions

1. **One constant, one message, both engines.** `HOST_INPUT_FILE_LIMIT = 16 * 1048576`
   lives in `primordial/capabilities.py` (host-owned authority module) and
   `HOST_INPUT_FILE_LIMIT` in `cli.rs`. A file of exactly 16 777 216 bytes is read; one
   byte more is `E_LIMIT` with the message **`Host input file exceeds 16 MiB`** in both
   engines, before any store is opened. No new diagnostic code; `E_LIMIT` is already
   registered.
2. **Only the input-file path moves.** `cli.rs` splits `read()` into `read_limited(path,
   limit, what)`; configuration files keep 1 MiB and the message
   `Host file exceeds 1 MiB`; `--input-file` uses the 16 MiB bound. Nothing else in
   `cli.rs` changes.
3. **`Capabilities.read_file` default limit becomes `HOST_INPUT_FILE_LIMIT`** as the task
   directs. Observable `read_text` behaviour does not change: its callers in both engines
   still refuse over 1 MiB (`general_runtime.py`, `durable.rs`, neither owned here), so
   SPEC-v1's `read_text` row ("Err E_LIMIT over 1 MiB") stays true and is not edited.
4. **Reference `--input-file` reader.** `capabilities.read_input_file(path)` is added:
   reads `HOST_INPUT_FILE_LIMIT + 1` bytes, raises `E_LIMIT "Host input file exceeds 16
   MiB"`, decodes UTF-8 (`E_ENCODING` as `read_source` does), returns text. The one-line
   switch in `__main__.py` (`read_source(args.input_file)` → `read_input_file(args.input_file)`)
   belongs to the file's owner; a ready patch is left in
   `reports/boundary_r1/main-input-file.patch` and the receipt lists it under Left Undone.
   Until it lands, the reference CLI still answers `E_LIMIT "Source exceeds 1 MiB"` for an
   input file above 1 MiB, and the new test says so by failing, not by skipping.
5. **Symlink loop in `file_path`.** Use `general.checker.resolve_existing` (the existing
   canonical helper) so the loop is `OSError(ELOOP)` on every supported Python; `read_text`
   then yields `Err "E_FILE_READ"`, the same outcome an unreadable file produces. No
   import cycle: `general/checker.py` imports only `model` and `parser`.
6. **Records.** `ops/decisions/native-input-boundaries.md` gets a dated section quoting the
   owner decision; SPEC-v1 gets one sentence beside the value limits stating the host input
   file bound. `ROADMAP`, `SPEC.md` (source/IR/literal limits) are untouched.

## Plan

1. `capabilities.py`: constant, `read_input_file`, default limit, `resolve_existing`.
2. `cli.rs`: `read_limited`; `config()` → 1 MiB; `--input-file` → 16 MiB.
3. `tests/test_input_boundary.py`: compile one small program natively (Cargo required;
   `RuntimeError` in `setUpClass` when absent, the suite's convention), then drive the real
   CLI of both engines with files of exactly 16 MiB and 16 MiB + 1 bytes; plus the
   configuration bound, the capabilities unit behaviour and the loop mapping.
4. Decision record and SPEC sentence; receipt with the `__main__.py` patch.

## Tests (decisive)

- Native binary, `--input-file` of exactly 16 777 216 bytes (`{"x":"aaa…"}`, trailing
  JSON whitespace not used): `status complete`, `value` = 16 777 208 (`text_len`), exit 0.
- Native binary, 16 777 217 bytes: `{"status":"error","diagnostic":{"code":"E_LIMIT",
  "message":"Host input file exceeds 16 MiB"}}`, exit 1, no stderr, and with
  `--store`/`--run-id` no store file is created.
- Reference CLI, the same two files: the same value / the same code and message, exit
  0 / 1. (Fails until the `__main__.py` switch lands; the assertion message names it.)
- Native `--capabilities` file of 1 048 577 bytes: still `E_LIMIT "Host file exceeds 1 MiB"`.
- `Capabilities.read_file` default reads 16 MiB + 1 bytes of a 17 MiB file (callers judge);
  `read_input_file` on 16 MiB / 16 MiB + 1 / invalid UTF-8 → text / `E_LIMIT` / `E_ENCODING`.
- `Capabilities.file_path` on a self-referential symlink raises `OSError`, never
  `RuntimeError`, on the running interpreter.

## Repair round 1 (2026-10-27, after `validation/boundary_scrutiny_r1`)

The validator found the `__main__.py` switch still pending (decision 4 above), one disagreement
the patch left open, and one pre-existing message difference. Decisions, recorded before the
edits:

7. **The switch lands.** `__main__.py` reads `--input-file` through `capabilities.read_input_file`;
   the ready patch was applied as written. Both engines now answer 16 MiB / 16 MiB + 1 byte
   identically through the real CLI (`tests/test_input_boundary.py`, reference half).
8. **A non-UTF-8 input file is `E_ENCODING "Input file must be valid UTF-8"` in both engines.**
   The reference has always answered `E_ENCODING` here (through `read_source` before the switch,
   through `read_input_file` after it, as decision 4 says); native answered
   `E_INPUT "Inputs must be valid JSON"` because `serde_json` met the bytes first. The reference
   is the semantics the native engine agrees with, the code is the precise one (encoding, not
   syntax), and the existing unit assertion already said `E_ENCODING`; so `cli.rs` checks UTF-8
   after the size bound and before `parse_inputs`. Inline `--inputs` is unaffected (Rust `String`
   arguments are already UTF-8; Python's `argv` decoding is the platform's).
9. **The host configuration bound says the same thing in both engines.** The reference's
   `runtime_cli.read_json` said `E_LIMIT "Host configuration exceeds1MiB"` (a typo, and a
   different noun from native's `Host file exceeds 1 MiB`); it now uses the native message, reads
   `limit + 1` bytes like every other host reader, and the limit is the shared constant
   `capabilities.HOST_CONFIG_FILE_LIMIT`. The bound itself (1 MiB, exact size accepted) is unchanged
   on both sides, as the owner decision left it.
10. **Republish the benchmark after the tree settles.** The published identities described a tree
   from 05:29; the SPDX headers (05:39) and the native store-semantics check changed every pinned
   hash. The protocol run is repeated unchanged (`--fresh-root-targets --publish benchmarks`) after
   the edits above, so the published hashes describe what gets committed. The gate stays FAIL.

Tests added: both engines on the non-UTF-8 file (code, message, exit); the reference on
configuration files of 1 048 576 and 1 048 577 bytes with a lock (same code and message as native,
no store file when refused); the unit reader's message beside its code.

## Repair round 2 (2026-10-27, after `validation/boundary_revalidation_r1`)

The revalidation found the boundary itself whole on all eighteen input shapes and both engines,
and two things that had moved underneath the lane while it ran:

11. **The lane test drives both engines' durable runs with the same lock.** The native lockfile
    lane (08:24) taught the compiled binary to answer `E_LOCK_REQUIRED` when a new durable run
    identity is minted without `--lock`, as the reference already did (owner decision 2026-10-27).
    `test_configuration_files_keep_their_one_mib_bound` passed `--lock` only to the reference, so
    its native exact-size configuration run turned red. The lockfile minted in `setUpClass` from
    `main.prm` names the closure the native binary embeds, so the same file now goes to both native
    durable configuration runs; nothing asserted was weakened (the over-size file is still `E_LIMIT`
    with no store, the exact-size file still completes). The input-bound refusal in
    `test_native_accepts_exactly_16_mib_and_refuses_one_more_byte` keeps running without `--lock`
    on purpose: it shows the 16 MiB bound is judged before the lock requirement and before any store.
12. **Republish the benchmark again after the tree settles, as in decision 10.** The 06:40–06:50 run
    pinned `ints 92965880…` and runtime sources `874ea8f0…`; the 08:24 `native_src` edits and the
    08:31 harness change (`--lock` to the native candidate) made the tree build `1a6caf4a…` /
    `5625338b…` and run the candidate with a flag the published `run_flags` do not show. The
    protocol run is repeated unchanged and republished. The gate stays FAIL by the owner's decision.

## Repair round 3 (2026-10-27, after `validation/boundary_revalidation_r2`)

The second revalidation found the boundary whole under pressure (pipes, a stalled read, a kill,
concurrency, nineteen malformed shapes) and three things beside it. Decisions, recorded before
the edits:

13. **The reference parses host JSON inputs with the native codec's strictness.** `__main__.py`
    used plain `json.loads`, which accepts `NaN`, `Infinity`, `-Infinity`, `1e999` and lone
    surrogate escapes (the typed check then refused them as `E_INPUT_TYPE` while native said
    `E_INPUT`), and which refuses nesting at the interpreter's recursion limit: CPython 3.11
    stopped near 1000 containers while 3.15 parsed 100 000, so the reference's answer depended
    on the Python version, and native (2048-container bound in `codec::parse_json`, the outer
    object counted) sat between them. One parser now, `capabilities.parse_inputs`, used for
    `--inputs` and `--input-file` alike: more than 2048 open containers (counted outside strings,
    as the native pre-scan does), a non-finite number or a lone surrogate (key or value, at any
    depth) is `E_INPUT "Inputs must be valid JSON"`; duplicate keys keep the last value, as
    `parse_inputs` on the native side does (`REJECT = false`); the decoder runs under the
    evaluator's `host_stack` so the shared bound, not the default recursion limit, decides. The
    native codec is unchanged. Cost: a regex pass over the text (about 0.07 s on a 16 MiB string
    value); the Python-level bracket walk runs only when more than 2048 containers are opened in
    total, and stops at the first excess (about 1 s on a 16 MiB input made of brackets, bounded,
    no crash). Tested on 3.11.17 and 3.15.1 through both CLIs; 3.12–3.14 were not available here.
14. **The lockfile sentence in the generated benchmark report names both engines.** `report.py`
    explained the per-workload lockfiles by the reference alone; since 08:24 the native candidate
    needs the lock too and `run_flags` show it. The sentence now says so (other lane's file, idle
    tonight; one string changed).
15. **Republish the benchmark a third time after the tree settles, as in decisions 10 and 12.**
    The 09:21–09:31 run pinned `ints 1a6caf4a…` and runtime sources `5625338b…`; the 09:40
    `cli.rs`/`durable.rs` edits (durable_policy_r1 repair 2) made the tree build `42e7cc52…` /
    `5f04b06c…`. The protocol run is repeated unchanged and republished as the last step of this
    repair, with no native edit after it. The gate stays FAIL by the owner's decision.

Tests added: `parse_inputs` directly (2047 nested lists accepted, 2048 refused, every non-finite
and surrogate shape refused, duplicate key last-wins, brackets inside strings not counted) and both
CLIs on eleven shapes (status, code, message, value and exit equal; inline `--inputs` too).
