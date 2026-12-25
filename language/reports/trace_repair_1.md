# Summary

Repair receipt for lane `trace` (VAL-F-TRACE), written by Claude on 2026-10-27 on
`claude/primordial-language-continue`, second machine, after the independent validation
`validation/trace_scrutiny_r1/report.md` returned **FAIL** with three product defects. All
three reproduced here with the validator's own probe builders before any change. All three
are fixed in `primordial/trace.py` at the point the validator named, with four new tests in
`tests/test_trace.py` and no existing assertion weakened. The design note, README and
SPEC paragraphs that described the old behaviour were corrected. This is a worker receipt;
re-validation is the validator's call. No commit, no push, no full suite, no live or paid
call, no native build.

# Reproduced

Scratch under `/private/tmp/trace_repair_1/` (left in place). `~/.local/bin/python3.11`
(3.11.17, SQLite 3.53.1), `PYTHONPATH=language`, repository root as cwd.

| Defect | Command | Observed before the fix |
|---|---|---|
| 1. Unreceipted intent endpoint unredacted | `validation/trace_scrutiny_r1/probes/build_foreign_store.py …/stores/foreign.sqlite …/foreign-marker`; `primordial trace --store …/foreign.sqlite --run-id f-lost --json` | `calls[0].intent.endpoint.argv` printed the interpreter's absolute path, the fixture's absolute path, the marker path and `--token=ARGV-ENDPOINT-SECRET-3141`; `files` keyed by two absolute paths; `grep -c ARGV-ENDPOINT-SECRET-3141` → 1, while `visibility.receipts` said argv-like fields were redacted |
| 2. Redaction key list too narrow | `probes/build_uncertain_store.py …/stores/uncertain.sqlite`; `primordial trace --store …/uncertain.sqlite --run-id ok --json` | `url: …?token=URL-SECRET-9021`, `headers.Cookie: sid=COOKIE-SECRET-6617`, `api-key: HYPHEN-SECRET-1188`, `bearer: BEARER-SECRET-2299` printed; `redacted_fields == [Authorization, argv, env]` |
| 3. WAL-mode store | copy of the validator's `apps.sqlite`, `sqlite3 … 'pragma journal_mode=wal; …'`, side files removed; `primordial trace … --run-id add-1 --json` | writable directory: exit 0, directory afterwards holds `apps.sqlite-shm` (32768 B) and `apps.sqlite-wal` (0 B), main file SHA-256 `72b39dcb…817c` unchanged; same store in a `chmod 0555` directory: exit 1, `E_HOST_IO: attempt to write a readonly database` |

Note on defect 3: my first attempt did not reproduce because the macOS `sqlite3` shell
(3.54.0, Apple build) keeps the `-wal`/`-shm` files after closing, so the trace found an
index and succeeded in the read-only directory. Removing the side files first reproduced
the validator's result exactly. Python's own SQLite (3.53.1) deletes them on the last
close, which matters for how the tests build their fixtures (below).

# Fixed

All in `language/primordial/trace.py` unless stated.

1. **Unreceipted intents go through `redact`.** The `intent` view (`kind`, `adapter`,
   `idempotency_key`, `endpoint`) is redacted by default and carries
   `intent_redacted_fields`; `--show-receipts` shows it whole, `--show-bodies` does not.
   For a python-transport endpoint `argv` and `files` become `{"$redacted": …}` while
   `name`, `transport`, `revision`, `params`, `result`, `scopes`, `timeout`, `max_output`
   and `abi` stay (nothing in them is a host path). `path_bindings` and `dependencies` are
   in the redacted set for the other transports. The text view now names
   `endpoint=<name>/<transport>` or `adapter=<id>` on the `UNCERTAIN` line (it never
   printed argv). The `visibility.receipts` sentence now states what is redacted and that
   it covers unreceipted intents.
2. **Redaction by normalized key and by value shape.** Keys are normalized (camelCase
   split, lower case, `-` and `.` to `_`) and matched as a whole against `REDACTED_KEYS`
   (now also `cookie`/`cookies`/`set_cookie`, `api_key`/`apikey`/`x_api_key`, `bearer`,
   `auth`/`oauth`, `proxy_authorization`, `passwd`/`pwd`, `credential`, `session`,
   `access_token`/`refresh_token`/`id_token`, `client_secret`, `private_key`,
   `secret_key`, `files`, `dependencies`, `path_bindings`) and part by part against
   `REDACTED_PARTS` (`token`, `secret`, `password`, `credential`, `cookie`, `auth`,
   `bearer`, `env`, `argv`, `cwd`, `home`, `path`, …), so `SECRET_TOKEN`, `api-key`,
   `Set-Cookie` and `accessToken` are hidden while `usage.tokens`, `idempotency_key`,
   `Content-Type` and `max_output` are not. URL-shaped string values lose userinfo,
   query and fragment: `https://h/p?q=…` → `https://h/p?$redacted`,
   `https://u:p@h/` → `https://$redacted@h/`, listed in `redacted_fields` as
   `<key>:query`; a URL without query or userinfo is unchanged. The depth limit
   (64) now returns `{"$redacted": "depth"}` instead of passing the remainder through
   unredacted. The limit stays explicit in the module comment and `design/trace.md`:
   redaction is by key name and value shape, a secret under an innocent key in free
   text is not detected, and `--show-receipts` is the complete view.
3. **WAL-mode stores.** `journal_kind` reads header bytes 18/19 before SQLite opens the
   file. For a WAL store with no `-shm` and no or an empty `-wal` (which means no
   connection is open on it) the URI gains `immutable=1`: no side file, no lock,
   `store.mode == "ro-immutable"`, `store.journal == "wal"`, and a note says a writer
   that appeared during the read would not have been noticed. With a live index
   (`-shm` present) `mode=ro` is kept, which honours locks and reads committed WAL
   frames. A `-wal` holding frames but no `-shm` cannot be read consistently without
   an index: in a writable directory SQLite creates one and the output lists it under
   `store.side_files_created` with a note; in a read-only directory the command refuses
   with `E_HOST_IO` naming the cause (uncheckpointed frames, no index can be created)
   and the remedy, carrying SQLite's own message. `created_side_files` compares the
   side files before and after, so the output never claims "no file" when one appeared.
   The standing note now reads "wrote no row" (what the connection guarantees) instead
   of "wrote nothing"; the text header prints the actual `mode`. Rollback-journal
   stores (what every engine writes) are unchanged: `mode: "ro"`, `journal:
   "rollback"`, nothing created, byte-identical in every existing test.

Tests added (`tests/test_trace.py`, 9 → 13 methods, real CLI through
`python -m primordial`): `LeakyFixture` adapter and run `leaky` for the credential-like
keys and URLs; an uncertain foreign run `f-lost` built with a real python-transport
endpoint (`tests/fixtures/interop/python_endpoint.py`) whose argv carries
`--token=TRACE-TEST-ARGV-TOKEN`, asserting the token, `sys.executable`, its resolved
path, the fixture path and the marker path are absent by default and in the text and
`--show-bodies` views, present under `--show-receipts`, and that the stored intent row
still holds the token; a WAL copy with no side files traced `ro-immutable` with the
same `status`/`run`/`calls` as the rollback store, listing unchanged, SHA-256 unchanged,
then again inside a `chmod 0555` directory; a WAL copy with a writer holding an open
`BEGIN IMMEDIATE` traced `ro` under locks with no file created, then a copy of store +
non-empty `-wal` without `-shm`: `E_HOST_IO` mentioning the `-shm index` in a read-only
directory with nothing created, and `side_files_created == ["apps.sqlite-shm"]` in a
writable one. The fixture helper `wal_copy` tolerates both SQLite behaviours (side
files deleted on close, or kept by a persistent-WAL build, in which case it asserts the
`-wal` is empty before removing it). The `chmod` assertions are skipped for uid 0.

Documentation: `design/trace.md` decision 2 and 7 amended and a "Repair note" section
added; README trace paragraph (one sentence) and SPEC-v1 trace paragraph (two
sentences) corrected; `trace_cli.py` help for `--store` and `--show-receipts`. The
README and SPEC edits touched only the trace lane's own sentences.

# Not fixed and why

- The validator's optional suggestion to document the key set in README/SPEC was taken
  only as far as naming the categories; the full list lives in `design/trace.md` and the
  module comment, since the list will grow.
- Secrets embedded in free-text values under innocent keys (for example a token inside
  a `message` string) are not detected. This is a stated limit, not a claim; detecting
  secrets by content would be guesswork and the design says so.
- `immutable=1` reads take no lock. They are used only when the side files prove no
  connection was open at that instant; a writer that opens the store during the ~50 ms
  read is a race the output's note discloses rather than hides. A locked (lock-honouring)
  read of a WAL store without an index is impossible without creating one.
- The validator's harness under `validation/trace_scrutiny_r1/probes/` was not re-run:
  it writes into that lane's `results/` directory. Its checks on `visibility.receipts`
  text and `mode == "ro"` for WAL copies will see the new wording and the new mode on
  re-validation; that is expected, not a regression.
- No native build, no native-written store, no live provider, no full suite (lane rule).

# Files Changed

- `language/primordial/trace.py` (530 → 651 lines): module docstring; `REDACTED_KEYS`,
  `REDACTED_PARTS`, `URL_SCHEME`, `WAL_FORMAT`; new `side_files`, `journal_kind`,
  `created_side_files`, `normalize_key`, `sensitive_key`, `redact_url`; `open_read_only`
  returns `(db, access)` and handles WAL; `redact` normalized/URL/depth; intent view
  redacted in `trace_general`; `trace` reports `mode`, `journal`, `side_files_created`
  and notes; `render_text` prints the mode and the intent endpoint/adapter.
- `language/primordial/trace_cli.py`: two help strings.
- `language/tests/test_trace.py` (9 → 13 tests): `LeakyFixture`, foreign uncertain store
  in `setUpClass`, `wal_copy` helper, four new test methods; the module docstring.
- `language/design/trace.md`: decisions 2 and 7 amended; "Repair note" section.
- `language/README.md`: one sentence in the trace paragraph.
- `language/SPEC-v1.md`: two sentences in the trace paragraph.
- New: `language/reports/trace_repair_1.md` (this file),
  `language/reports/trace_repair_1/` (`test_trace-run1.log` with the one failed run,
  `test_trace-run2.log`, `test_trace-run3-py315.log`, `d1-default.json`,
  `d1-default.txt`, `d2-default.json`, `d3-wal-immutable.json`; home paths written as `~`).
- Not changed: `design/editor/diagnostic-codes.json` (no new code; `E_HOST_IO` is
  registered), `VALIDATION.md`, `REMEMBRANCE.md`, `plan.md`, `BUGS_AND_ITERATIONS.md`,
  `ops/*`, anything under `validation/trace_scrutiny_r1/`.

# Verification

All from the repository root, `PYTHONPATH=language`,
`PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target` (no build
was triggered). Home paths are `~` in the saved logs.

| Check | Command | Observed result |
|---|---|---|
| Defect 1 after fix | `python3.11 -m primordial trace --store /private/tmp/trace_repair_1/stores/foreign.sqlite --run-id f-lost --json` then `grep -c -E 'ARGV-ENDPOINT-SECRET-3141\|/Users/…\|…/foreign-marker'` | **0**; `intent.endpoint.argv == {"$redacted": "argv"}`, `files == {"$redacted": "files"}`, `intent_redacted_fields == ["argv", "files"]`; name/transport/revision/params/result/scopes/timeout/max_output/abi kept. Saved: `trace_repair_1/d1-default.json`, `d1-default.txt` |
| Defect 1 flags | same with `--show-receipts` / `--show-bodies` | token count **1** / **0**; text view shows `UNCERTAIN foreign_echo … endpoint=foreign_echo/python` and no argv |
| Defect 2 after fix | `… --store …/uncertain.sqlite --run-id ok --json`, grep for the seven marker values and `/Users/scrutiny-home`, `/opt/fake` | **0** matches; `url == "https://provider.invalid/v1?$redacted"`, `redacted_fields == ["Authorization", "Cookie", "api-key", "argv", "bearer", "env", "url:query"]`, `usage.tokens == 11` kept; `--show-receipts` shows all **7** markers. Saved: `trace_repair_1/d2-default.json` |
| Defect 3 (a) writable dir, WAL, no side files | `…/wal3/apps.sqlite` | exit 0, `mode ro-immutable`, `journal wal`, no `side_files_created`, SHA-256 `72b39dcb…` unchanged, directory still holds only `apps.sqlite`; text header `mode=ro-immutable`. Saved: `trace_repair_1/d3-wal-immutable.json` |
| Defect 3 (b) `chmod 0555` dir, WAL, no side files | `…/ro3/apps.sqlite` | exit 0, `ro-immutable`, 5 calls, nothing created |
| Defect 3 (c) live writer with open `BEGIN IMMEDIATE` (`-wal`/`-shm` present) | `…/live3/apps.sqlite` | exit 0, `mode ro`, no `side_files_created`, 5 calls; files unchanged while the writer was open |
| Defect 3 (d) store + non-empty `-wal` (12392 B), no `-shm`, `chmod 0555` | `…/frames-ro/apps.sqlite` | exit 1, `E_HOST_IO` "…has uncheckpointed frames in its -wal file and no WAL index can be created…"; directory unchanged. First attempt of this case showed only SQLite's "unable to open database file", so the condition was widened to that message too |
| Defect 3 (d) same store, writable | `…/frames-rw/apps.sqlite` | exit 0, `mode ro`, `side_files_created == ["apps.sqlite-shm"]`, note names it, 5 calls |
| `tests/test_trace.py`, first run after adding tests | `python3.11 -m unittest language.tests.test_trace -v` | **12 passed, 1 failed**: my new assertion that the temp directory path is absent was wrong, because `store.path` echoes the store path the caller passed; narrowed to the marker-file argv element. `trace_repair_1/test_trace-run1.log` |
| Same, second run | same | **13 passed**, 2.6 s. `trace_repair_1/test_trace-run2.log` |
| Same on Python 3.15 | `.venv/bin/python -m unittest language.tests.test_trace` | **13 passed**, 4.8 s. `trace_repair_1/test_trace-run3-py315.log` |
| Same after the `trace_cli.py` help edit | `python3.11 -m unittest language.tests.test_trace` | **13 passed** |
| Existing nine tests before any new test | `python3.11 -m unittest language.tests.test_trace -v` right after the product patch | **9 passed** (byte-identity, scoping, hiding, mapping, legacy all unchanged) |
| Whitespace | `git diff --check -- language/README.md language/SPEC-v1.md`; grep for trailing spaces in the untracked files | clean |
| Saved evidence hygiene | `grep -c SECRET` on `d1-default.json`, `d2-default.json`; `grep -rn joona` on the saved files and edited sources | **0** / no match |
| Disk | `df -h /private/tmp` | 21 GiB free |
| Not run | full suite (integrator), validator harness (other lane's results directory), native, live, proofs | not done |

# Shared record snippets

For `language/VALIDATION.md`:

> ## 2026-10-27 — Trace repair after independent validation (VAL-F-TRACE), second machine (Claude)
>
> Receipt: `reports/trace_repair_1.md`; validator report: `validation/trace_scrutiny_r1/report.md`.
>
> | Check | Observed result |
> |---|---|
> | Validator defect 1 (unreceipted foreign intent printed `argv`/`files` with host paths and a token) | Reproduced with the validator's probe; intent now passes through `redact`, `intent_redacted_fields` listed, `--show-receipts` reveals; **0** marker/path matches in the default JSON and text views |
> | Validator defect 2 (`Cookie`, `api-key`, `bearer`, URL query not redacted) | Reproduced; redaction is now by normalized whole key and key part plus URL userinfo/query stripping (`?$redacted`); **0** of seven markers in the default view, all seven under `--show-receipts`; `usage.tokens` kept |
> | Validator defect 3 (WAL store grows `-shm`/`-wal`, fails in a `0555` directory) | Reproduced; WAL detected from the header, `immutable=1` when no live index exists (`mode: ro-immutable`, no file created, works in a read-only directory), `mode=ro` kept beside a live writer, `side_files_created` reported when SQLite must build an index, clear `E_HOST_IO` when it cannot |
> | `tests/test_trace.py` (Python 3.11 and 3.15) | **13 passed** on both (9 → 13; the first run of the new tests failed one of my own expectations, log retained) |
>
> Limits: redaction is heuristic by key name and URL shape, `--show-receipts` is the only complete view; immutable reads take no lock and are used only when the side files show no open connection; full suite and re-validation not run here.

For `BUGS_AND_ITERATIONS.md`:

> - Trace (VAL-F-TRACE repair): the three validator findings reproduced and are fixed in
>   `trace.py` (intent endpoint redacted; normalized key/part redaction with URL query
>   stripping; WAL stores opened `immutable=1` when no live index exists, side files and
>   refusals reported truthfully). The redaction depth limit used to pass deep content
>   through unredacted; it now redacts. One new test expectation was wrong on first run
>   (`store.path` legitimately echoes the caller's path); corrected, log kept.

For `ops/STATUS.md` / `ops/RESUME.md`:

> VAL-F-TRACE repaired after the independent FAIL (`language/reports/trace_repair_1.md`):
> intent endpoints and credential-like receipt fields redacted by default, WAL stores
> read without side files. 13 trace tests pass on 3.11 and 3.15. Awaits the integrator's
> full suite and a re-validation of `trace_scrutiny_r1`.
