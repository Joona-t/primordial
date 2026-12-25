# Receipt: lock_corpus_r1 — one list of lock integrity checks and one corpus for both engines (2026-10-31)

Lane `lock_corpus` (implementer), Primordial night round 4 phase A, S13 of `validation/simplicity_revalidation_r2/report.md`.
Tree: `~/Documents/primordial`, branch `claude/primordial-language-continue`, HEAD `de4712b`, other lanes' uncommitted edits
present and untouched (`language/benchmarks/run.py`, `design/benchmarks.md`, `reports/identity_guard_r1*`,
`tests/test_benchmark_identity.py`, `validation/simplicity_revalidation_r3/`). No commit made. Toolchain:
`~/.local/bin/python3.11` (3.11.17) with `PYTHONPATH=language`; `./.venv/bin/python` (3.15.2); Homebrew cargo 1.99.1,
offline, shared `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`; Lean 4.35.0 present at the
pinned path (not needed, not run). No `PRIMORDIAL_LIVE_TRIAL`, no network, no native source edited, no file under
`native_src/` touched. Scratch `/private/tmp/lock_corpus/` (55 MB at the end, two compiled binaries and ~110 lock variants;
disk went from 12 GiB free at start to 9.1 GiB with five lanes building; this lane's share is the 55 MB plus whatever cargo
added to the shared target for two small program crates). Ledger: the mini does not resolve; four rows appended to
`~/.claude/data/ledger-pending.jsonl` — **queued, not recorded**.

Files written: `language/design/lockfile.md` (new dated section, appended, nothing above it changed),
`language/tests/test_lock_corpus.py` (new), this receipt and `language/reports/lock_corpus_r1/` (evidence).

## Summary

**Delivered: 22 numbered integrity checks in one list, and a corpus of 82 document runs on both engines, 24 tests, OK on
3.11.17 (7.5 s) and 3.15.2 (38.7 s, cold program-crate build) with 3 expected failures that hold three new findings.** Every
check the reference makes about a lock document (`read_lock` 1–12, `verify_lock` 13–20, `locked_load` 21–22) now has a number,
a code, an exact message, the engine(s) that make it, and a test row on both engines; checks 16–19 are statements about the
disk that the binary cannot make and are listed as reference-only with the documented reason. Of the 82 document runs,
71 answer identically on both engines; the 11 that do not are the three documented differences (OS text after
`Lockfile cannot be read: `; the set statement where the reference says `E_LOCK_MISSING`/`E_LOCK_COLLISION`; `bytes` = 2^70)
pinned as differences, and the findings below pinned by `expectedFailure` tests that assert parity and will fail the suite the
day either engine changes. **Drift found, not fixed (owner's call, diffs below):** F1 the reference tracebacks (`TypeError`)
on a list or object `entry`; F2 the reference's JSON parser accepts `NaN`/`Infinity`, lone surrogates and deep nesting that
serde refuses, so a hand-edited lock can run on the reference and be `E_LOCK_INVALID` on the binary, and on 3.11 one nesting
depth tracebacks (`RecursionError` in the canonical re-encoding); F3 the set statement spells a module name containing `'`
differently. No engine, message or order was changed; `lockfile.py`, `lock.rs` and all native sources are byte-identical to
`de4712b`.

## 1. The list

`language/design/lockfile.md`, section "2026-10-31 — Integrity checks, one list". Compact form (the section carries the exact
messages, line numbers and the test that pins each one):

| # | Code | Statement | Engines | Pinned by |
|---|---|---|---|---|
| 1 | `E_LOCK_MISSING` | Lockfile cannot be read: *OS text* | both, suffix differs (documented 1) | `LockCorpus.test_01` |
| 2 | `E_LOCK_INVALID` | Lockfile exceeds 4 MiB | both | `test_02` |
| 3 | `E_LOCK_INVALID` | Lockfile is not valid JSON | both (parser tolerances differ: F2) | `test_03` |
| 4 | `E_LOCK_INVALID` | Lockfile must be a JSON object | both | `test_04` |
| 5 | `E_LOCK_SCHEMA` | Unsupported lockfile schema | both | `test_05`, `test_lockfile` |
| 6 | `E_LOCK_SCHEMA` | Lockfile semantics do not match this implementation | both | `test_06` |
| 7 | `E_LOCK_INVALID` | Lockfile has unexpected or missing fields | both | `test_07` |
| 8 | `E_LOCK_INVALID` | Lockfile hash does not match its content | both | `test_08`, `test_durable_policy` |
| 9 | `E_LOCK_INVALID` | Lockfile lists no modules | both | `test_09` |
| 10 | `E_LOCK_INVALID` | Malformed lock entry for *name* | both; 2^70 is check 8 on the binary (documented 3) | `test_10`, `LockEntryParity`, `test_lockfile` |
| 11 | `E_LOCK_INVALID` | Lockfile entry module is not listed | both (list/object entry: F1) | `test_11` |
| 12 | `E_LOCK_INVALID` | Lockfile entry path must be text | both | `test_12`, `LockEntryParity` |
| 13 | `E_LOCK_ENTRY` | Lockfile was created for entry *a*, not *b* | both when the binary embeds an entry path | `test_13`, `LockEntryParity` |
| 14 | `E_LOCK_ESCAPE` | Lock entry for *name* is not a safe relative path | both | `test_14`, `LockEntryParity` |
| 15 | `E_LOCK_INVALID` | Lock entry for *name* points at *p* instead of *q* | both | `test_15`, `LockEntryParity`, `test_lockfile` |
| 16 | `E_LOCK_MISSING` | Locked module *name* is missing at *p* | reference only: the binary reads no file; set statement instead (documented 2) | `LockModuleStatements.test_phantom_module_absent…`, `test_lockfile` |
| 17 | `E_LOCK_ESCAPE` | Locked module *name* escapes the package root | reference only (disk) | `test_lockfile` |
| 18 | `E_LOCK_MISSING` | Locked module *name* is not a file | reference only (disk) | none [unverified by a test] |
| 19 | `E_LOCK_COLLISION` | Locked modules *a* and *b* resolve to one file | reference only (disk); binary: set statement | `test_19`, `test_lockfile` |
| 20 | `E_LOCK_MISMATCH` | Locked module *name* has changed | both (file bytes vs embedded source) | `LockModuleStatements`, `test_20_21` |
| 21 | `E_LOCK_MISMATCH` | Closure differs from lock; unlocked: […], unused: […] | both (quote spelling: F3) | `LockModuleStatements`, `test_20_21` |
| 22 | `E_LOCK_MISMATCH` | Closure hash differs from lock | both | `test_22`, `test_durable_policy` |

Order rows in the corpus establish the sequence (each pair of faults is answered by the earlier check on both engines):
5 before 6, 6 before 7, 7 before 8, 8 before 9, 9 before 11, 10 before 11, 10 in key order, 11 before 12, 11 before the
module loop, 12 before 13's neighbours, 13 before 14, 14 before 15, 15 before 20, loop in key order (14 on `data` before 20
on `util`; 20 on `main` before 14 on `util`), 20 before 21, 21 before 22. `imports` is examined by neither engine
(`test_imports_is_unexamined_by_both_engines` runs a lock whose `imports` is an object with numbers, null and non-ASCII text).

## 2. The corpus

82 document runs through `LockCorpus` (recorded from one run on 3.11.17 with the three `expectedFailure` decorators
stripped, `lock_corpus_r1/table.py` → `corpus_table.json`). "Reference" is `primordial run main.prm --lock … --store … --run-id …`;
"Binary" is the binary compiled from the same package with `compile --lock`, same options. For every refused row the test
also asserts exit 1 on both, no `Traceback`/`panicked` on stderr, no store file for either engine, and that the reference's
`compile --lock` answers the same diagnostic and writes no binary; for the completing rows it asserts result 6 and a store for
each engine. Rows the existing classes already hold are not repeated here (see the list).

| Test | Document | Reference | Binary | Same |
|---|---|---|---|---|
| `00_own_lockfile_completes_on_both_engines` | `control` | `complete`, exit 0 | `complete`, exit 0 | yes |
| `01_unreadable_lockfile_is_E_LOCK_MISSING_with_each_engines_os_text` | `absent` | `E_LOCK_MISSING` Lockfile cannot be read: [Errno 2] No such file or directory: '/var/folders/ch/lps1rhc94bl6709l2r0__qd00000gn/T/lock-corpus-8tow17pz/absent.lock' | `E_LOCK_MISSING` Lockfile cannot be read: No such file or directory (os error 2) | no |
| `01_unreadable_lockfile_is_E_LOCK_MISSING_with_each_engines_os_text` | `directory` | `E_LOCK_MISSING` Lockfile cannot be read: [Errno 21] Is a directory: '/var/folders/ch/lps1rhc94bl6709l2r0__qd00000gn/T/lock-corpus-8tow17pz' | `E_LOCK_MISSING` Lockfile cannot be read: Is a directory (os error 21) | no |
| `02_size_limit` | `four-mib-plus-one` | `E_LOCK_INVALID` Lockfile exceeds 4 MiB | `E_LOCK_INVALID` Lockfile exceeds 4 MiB | yes |
| `02_size_limit` | `four-mib-exactly` | `E_LOCK_INVALID` Lockfile is not valid JSON | `E_LOCK_INVALID` Lockfile is not valid JSON | yes |
| `03_not_json` | `empty` | `E_LOCK_INVALID` Lockfile is not valid JSON | `E_LOCK_INVALID` Lockfile is not valid JSON | yes |
| `03_not_json` | `unterminated` | `E_LOCK_INVALID` Lockfile is not valid JSON | `E_LOCK_INVALID` Lockfile is not valid JSON | yes |
| `03_not_json` | `invalid-utf8` | `E_LOCK_INVALID` Lockfile is not valid JSON | `E_LOCK_INVALID` Lockfile is not valid JSON | yes |
| `03_not_json` | `bom` | `E_LOCK_INVALID` Lockfile is not valid JSON | `E_LOCK_INVALID` Lockfile is not valid JSON | yes |
| `03_not_json` | `trailing-bytes` | `E_LOCK_INVALID` Lockfile is not valid JSON | `E_LOCK_INVALID` Lockfile is not valid JSON | yes |
| `04_not_an_object` | `array` | `E_LOCK_INVALID` Lockfile must be a JSON object | `E_LOCK_INVALID` Lockfile must be a JSON object | yes |
| `04_not_an_object` | `string` | `E_LOCK_INVALID` Lockfile must be a JSON object | `E_LOCK_INVALID` Lockfile must be a JSON object | yes |
| `04_not_an_object` | `null` | `E_LOCK_INVALID` Lockfile must be a JSON object | `E_LOCK_INVALID` Lockfile must be a JSON object | yes |
| `05_schema` | `schema-other` | `E_LOCK_SCHEMA` Unsupported lockfile schema | `E_LOCK_SCHEMA` Unsupported lockfile schema | yes |
| `05_schema` | `schema-absent` | `E_LOCK_SCHEMA` Unsupported lockfile schema | `E_LOCK_SCHEMA` Unsupported lockfile schema | yes |
| `05_schema` | `schema-number` | `E_LOCK_SCHEMA` Unsupported lockfile schema | `E_LOCK_SCHEMA` Unsupported lockfile schema | yes |
| `05_schema` | `schema-before-semantics` | `E_LOCK_SCHEMA` Unsupported lockfile schema | `E_LOCK_SCHEMA` Unsupported lockfile schema | yes |
| `06_semantics` | `semantics-other` | `E_LOCK_SCHEMA` Lockfile semantics do not match this implementation | `E_LOCK_SCHEMA` Lockfile semantics do not match this implementation | yes |
| `06_semantics` | `semantics-absent` | `E_LOCK_SCHEMA` Lockfile semantics do not match this implementation | `E_LOCK_SCHEMA` Lockfile semantics do not match this implementation | yes |
| `06_semantics` | `semantics-before-fields` | `E_LOCK_SCHEMA` Lockfile semantics do not match this implementation | `E_LOCK_SCHEMA` Lockfile semantics do not match this implementation | yes |
| `07_field_set` | `extra-field` | `E_LOCK_INVALID` Lockfile has unexpected or missing fields | `E_LOCK_INVALID` Lockfile has unexpected or missing fields | yes |
| `07_field_set` | `modules-absent` | `E_LOCK_INVALID` Lockfile has unexpected or missing fields | `E_LOCK_INVALID` Lockfile has unexpected or missing fields | yes |
| `07_field_set` | `lock-hash-absent` | `E_LOCK_INVALID` Lockfile has unexpected or missing fields | `E_LOCK_INVALID` Lockfile has unexpected or missing fields | yes |
| `07_field_set` | `fields-before-hash` | `E_LOCK_INVALID` Lockfile has unexpected or missing fields | `E_LOCK_INVALID` Lockfile has unexpected or missing fields | yes |
| `08_lock_hash` | `hash-stale` | `E_LOCK_INVALID` Lockfile hash does not match its content | `E_LOCK_INVALID` Lockfile hash does not match its content | yes |
| `08_lock_hash` | `hash-number` | `E_LOCK_INVALID` Lockfile hash does not match its content | `E_LOCK_INVALID` Lockfile hash does not match its content | yes |
| `08_lock_hash` | `hash-upper-case` | `E_LOCK_INVALID` Lockfile hash does not match its content | `E_LOCK_INVALID` Lockfile hash does not match its content | yes |
| `08_lock_hash` | `duplicate-key-last-wins` | `E_LOCK_INVALID` Lockfile hash does not match its content | `E_LOCK_INVALID` Lockfile hash does not match its content | yes |
| `08_lock_hash` | `hash-before-modules` | `E_LOCK_INVALID` Lockfile hash does not match its content | `E_LOCK_INVALID` Lockfile hash does not match its content | yes |
| `09_no_modules` | `modules-empty` | `E_LOCK_INVALID` Lockfile lists no modules | `E_LOCK_INVALID` Lockfile lists no modules | yes |
| `09_no_modules` | `modules-array` | `E_LOCK_INVALID` Lockfile lists no modules | `E_LOCK_INVALID` Lockfile lists no modules | yes |
| `09_no_modules` | `modules-null` | `E_LOCK_INVALID` Lockfile lists no modules | `E_LOCK_INVALID` Lockfile lists no modules | yes |
| `09_no_modules` | `modules-before-entry` | `E_LOCK_INVALID` Lockfile lists no modules | `E_LOCK_INVALID` Lockfile lists no modules | yes |
| `10_malformed_entry` | `entry-not-object` | `E_LOCK_INVALID` Malformed lock entry for data | `E_LOCK_INVALID` Malformed lock entry for data | yes |
| `10_malformed_entry` | `entry-extra-field` | `E_LOCK_INVALID` Malformed lock entry for data | `E_LOCK_INVALID` Malformed lock entry for data | yes |
| `10_malformed_entry` | `entry-missing-imports` | `E_LOCK_INVALID` Malformed lock entry for data | `E_LOCK_INVALID` Malformed lock entry for data | yes |
| `10_malformed_entry` | `path-number` | `E_LOCK_INVALID` Malformed lock entry for data | `E_LOCK_INVALID` Malformed lock entry for data | yes |
| `10_malformed_entry` | `sha256-number` | `E_LOCK_INVALID` Malformed lock entry for data | `E_LOCK_INVALID` Malformed lock entry for data | yes |
| `10_malformed_entry` | `bytes-bool` | `E_LOCK_INVALID` Malformed lock entry for data | `E_LOCK_INVALID` Malformed lock entry for data | yes |
| `10_malformed_entry` | `bytes-text` | `E_LOCK_INVALID` Malformed lock entry for data | `E_LOCK_INVALID` Malformed lock entry for data | yes |
| `10_malformed_entry` | `bytes-null` | `E_LOCK_INVALID` Malformed lock entry for data | `E_LOCK_INVALID` Malformed lock entry for data | yes |
| `10_malformed_entry` | `bytes-float` | `E_LOCK_INVALID` Malformed lock entry for data | `E_LOCK_INVALID` Malformed lock entry for data | yes |
| `10_malformed_entry` | `bytes-exponent` | `E_LOCK_INVALID` Malformed lock entry for data | `E_LOCK_INVALID` Malformed lock entry for data | yes |
| `10_malformed_entry` | `bytes-i64-max-plus-one` | `E_LOCK_INVALID` Malformed lock entry for data | `E_LOCK_INVALID` Malformed lock entry for data | yes |
| `10_malformed_entry` | `first-key-judged-first` | `E_LOCK_INVALID` Malformed lock entry for data | `E_LOCK_INVALID` Malformed lock entry for data | yes |
| `10_malformed_entry` | `malformed-before-entry-listed` | `E_LOCK_INVALID` Malformed lock entry for data | `E_LOCK_INVALID` Malformed lock entry for data | yes |
| `11_entry_not_listed` | `entry-unlisted` | `E_LOCK_INVALID` Lockfile entry module is not listed | `E_LOCK_INVALID` Lockfile entry module is not listed | yes |
| `11_entry_not_listed` | `entry-null` | `E_LOCK_INVALID` Lockfile entry module is not listed | `E_LOCK_INVALID` Lockfile entry module is not listed | yes |
| `11_entry_not_listed` | `entry-number` | `E_LOCK_INVALID` Lockfile entry module is not listed | `E_LOCK_INVALID` Lockfile entry module is not listed | yes |
| `11_entry_not_listed` | `entry-listed-before-entry-path-text` | `E_LOCK_INVALID` Lockfile entry module is not listed | `E_LOCK_INVALID` Lockfile entry module is not listed | yes |
| `11_entry_not_listed` | `entry-listed-before-module-loop` | `E_LOCK_INVALID` Lockfile entry module is not listed | `E_LOCK_INVALID` Lockfile entry module is not listed | yes |
| `12_entry_path_text` | `entry-path-null` | `E_LOCK_INVALID` Lockfile entry path must be text | `E_LOCK_INVALID` Lockfile entry path must be text | yes |
| `12_entry_path_text` | `entry-path-text-before-entry-statement` | `E_LOCK_INVALID` Lockfile entry path must be text | `E_LOCK_INVALID` Lockfile entry path must be text | yes |
| `13_entry_path_precedes_the_module_loop` | `entry-path-escapes` | `E_LOCK_ENTRY` Lockfile was created for entry ../main.prm, not main.prm | `E_LOCK_ENTRY` Lockfile was created for entry ../main.prm, not main.prm | yes |
| `13_entry_path_precedes_the_module_loop` | `entry-before-escape` | `E_LOCK_ENTRY` Lockfile was created for entry other.prm, not main.prm | `E_LOCK_ENTRY` Lockfile was created for entry other.prm, not main.prm | yes |
| `14_unsafe_relative_path` | `path-absolute` | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | yes |
| `14_unsafe_relative_path` | `path-backslash` | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | yes |
| `14_unsafe_relative_path` | `path-empty` | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | yes |
| `14_unsafe_relative_path` | `path-dot-segment` | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | yes |
| `14_unsafe_relative_path` | `path-empty-segment` | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | yes |
| `14_unsafe_relative_path` | `path-trailing-slash` | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | yes |
| `14_unsafe_relative_path` | `path-parent-segment` | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | yes |
| `14_unsafe_relative_path` | `escape-before-points-at` | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | yes |
| `14_unsafe_relative_path` | `sorted-data-before-util` | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | `E_LOCK_ESCAPE` Lock entry for data is not a safe relative path | yes |
| `15_path_derived_from_the_name` | `entry-is-a-listed-dependency` | `E_LOCK_INVALID` Lock entry for util points at util.prm instead of main.prm | `E_LOCK_INVALID` Lock entry for util points at util.prm instead of main.prm | yes |
| `15_path_derived_from_the_name` | `nested-path` | `E_LOCK_INVALID` Lock entry for data points at sub/data.prm instead of data.prm | `E_LOCK_INVALID` Lock entry for data points at sub/data.prm instead of data.prm | yes |
| `15_path_derived_from_the_name` | `points-at-before-changed` | `E_LOCK_INVALID` Lock entry for data points at util.prm instead of data.prm | `E_LOCK_INVALID` Lock entry for data points at util.prm instead of data.prm | yes |
| `15_path_derived_from_the_name` | `empty-name` | `E_LOCK_INVALID` Lock entry for  points at x.prm instead of .prm | `E_LOCK_INVALID` Lock entry for  points at x.prm instead of .prm | yes |
| `19_collision_is_a_disk_statement_the_binary_answers_with_the_set` | `collision` | `E_LOCK_COLLISION` Locked modules data and other resolve to one file | `E_LOCK_MISMATCH` Closure differs from lock; unlocked: [], unused: ['other'] | no |
| `20_21_module_hash_before_a_later_escape_and_the_set_before_the_closure_hash` | `sorted-main-hash-before-util-escape` | `E_LOCK_MISMATCH` Locked module main has changed | `E_LOCK_MISMATCH` Locked module main has changed | yes |
| `20_21_module_hash_before_a_later_escape_and_the_set_before_the_closure_hash` | `set-before-closure-hash` | `E_LOCK_MISMATCH` Closure differs from lock; unlocked: ['data'], unused: [] | `E_LOCK_MISMATCH` Closure differs from lock; unlocked: ['data'], unused: [] | yes |
| `22_closure_hash` | `closure-hash-other` | `E_LOCK_MISMATCH` Closure hash differs from lock | `E_LOCK_MISMATCH` Closure hash differs from lock | yes |
| `22_closure_hash` | `closure-hash-number` | `E_LOCK_MISMATCH` Closure hash differs from lock | `E_LOCK_MISMATCH` Closure hash differs from lock | yes |
| `documented_difference_bytes_beyond_u64` | `bytes-beyond-u64` | `E_LOCK_INVALID` Malformed lock entry for data | `E_LOCK_INVALID` Lockfile hash does not match its content | no |
| `finding_f1_unhashable_entry_is_check_11_on_both_engines` | `entry-array` | no diagnostic, exit 1, **Traceback on stderr** | `E_LOCK_INVALID` Lockfile entry module is not listed | no |
| `finding_f1_unhashable_entry_is_check_11_on_both_engines` | `entry-object` | no diagnostic, exit 1, **Traceback on stderr** | `E_LOCK_INVALID` Lockfile entry module is not listed | no |
| `finding_f2_both_parsers_accept_the_same_documents` | `infinity-in-imports` | `complete`, exit 0 | `E_LOCK_INVALID` Lockfile is not valid JSON | no |
| `finding_f2_both_parsers_accept_the_same_documents` | `lone-surrogate-in-imports` | `complete`, exit 0 | `E_LOCK_INVALID` Lockfile is not valid JSON | no |
| `finding_f2_both_parsers_accept_the_same_documents` | `nesting-200-in-imports` | `complete`, exit 0 | `E_LOCK_INVALID` Lockfile is not valid JSON | no |
| `finding_f2_both_parsers_accept_the_same_documents` | `nan-as-bytes` | `E_LOCK_INVALID` Malformed lock entry for data | `E_LOCK_INVALID` Lockfile is not valid JSON | no |
| `finding_f3_set_statement_spells_a_quoted_name_alike` | `quoted-name` | `E_LOCK_MISMATCH` Closure differs from lock; unlocked: [], unused: ["a'b"] | `E_LOCK_MISMATCH` Closure differs from lock; unlocked: [], unused: ['a'b'] | no |
| `imports_is_unexamined_by_both_engines` | `imports-anything` | `complete`, exit 0 | `complete`, exit 0 | yes |

Where a row above says "no" the reason is one of: documented difference 1 (`absent`, `directory`: prefix equal, suffix is the
OS), documented difference 2 (`collision`), documented difference 3 (`bytes-beyond-u64`), or findings F1–F3
(`entry-array`, `entry-object`, `infinity-in-imports`, `lone-surrogate-in-imports`, `nesting-200-in-imports`, `nan-as-bytes`,
`quoted-name`). The findings' rows fail their parity assertion for exactly the stated reason (`table.py` output: 7 failures,
0 errors, all in the three finding tests; the assertion messages are in `lock_corpus_r1/`).

## 3. Drift found (recorded, not fixed)

Nothing was changed: `lockfile.py`'s words are pinned by `test_lockfile`, `test_durable_policy`, `test_native_perf` and now this
file, and `lock.rs` is the arena lane's file this round. Each finding is held by an `expectedFailure` test in
`test_lock_corpus.py` that asserts the rule (same code, same message, no traceback); when either side changes, unittest
reports an unexpected success and the suite fails until the decorator is removed and the row joins the corpus.

**F1 — reference traceback on an unhashable `entry` (product defect, reference).** `lockfile.py:119`
`if document['entry'] not in modules:` with `entry` = `[]` or `{}` (and `lock_hash` recomputed) raises
`TypeError: unhashable type: 'list'` / `'dict'`, uncaught by `__main__.py:168` (`except (Diagnostic,OSError,sqlite3.Error)`):
exit 1, traceback on stderr, no JSON diagnostic (probe `probe.log` `entry_list`, `entry_dict`; `corpus_table.json`
`entry-array`, `entry-object`). The binary (`lock.rs:132-135`, `as_str().unwrap_or("")`) says check 11. No store or binary is
written on either engine. Diff for the owner (`lockfile.py`):

```
-    if document['entry'] not in modules:
+    if not isinstance(document['entry'], str) or document['entry'] not in modules:
```

(A related edge, not pinned: the binary maps a non-text `entry` to `""`, so a lock with a module literally named `""` and
`entry: 7` passes check 11 on the binary and not on the reference; with the diff above the reference keeps refusing it and
the binary would need `object.get("entry").and_then(Value::as_str)` to be `None`-refusing to match. Marginal; both engines
then refuse the `""` module at check 15 anyway, `test_15 empty-name`.)

**F2 — the two JSON parsers accept different documents.** `json.loads` (`lockfile.py:91`) accepts `NaN`/`Infinity`
literals (`parse_constant` default), lone surrogate escapes (`"\ud800"`) and nesting to about 985 levels on 3.11 (unbounded
on 3.15: depths to 50 000 accepted, `depthscan`); `serde_json::from_slice` (`lock.rs:72`) accepts none of these and nests to
128 levels counting the document's own four (`deep_127` refused, `deep_100` accepted, `probe2b.log`). Consequences
(`probe.log`, `probe2b.log`, `corpus_table.json`): a lock with `Infinity`, a lone surrogate or 200-deep nesting in `imports`
**runs to `complete` on the reference and is `E_LOCK_INVALID "Lockfile is not valid JSON"` on the binary**; `NaN` as `bytes`
is check 10 on the reference and check 3 on the binary. On 3.11 only, at one depth (985 under `check`, `probe2c.log`;
`json.loads` succeeds and the C encoder in `canonical(body)` at `lockfile.py:105` raises `RecursionError`, which only the
`json.loads` call catches) the reference tracebacks. `lock` never writes any of these documents (canonical JSON, identifier
names, no floats); only a hand-edited lock reaches them. Both engines' canonical encoders agree on every float, non-ASCII
string and duplicate-key document tried (`float_imports`, `nonascii_imports`, `dup_key*`, `bytes_1e30`, `bytes_float`), so
check 8 is not a source of drift. serde cannot be made to accept `NaN` or lone surrogates, so parity is a reference-side
change; the smallest one that closes the `NaN`/`Infinity`, lone-surrogate and `RecursionError` symptoms (`lockfile.py`
`read_lock`; the depth bound is discussed after it):

```
+def _reject_constant(token):
+    # json.loads accepts NaN/Infinity/-Infinity by default; serde (the binary) does not, and the canonical
+    # encoder would emit them as non-JSON. Refuse them where the binary refuses them.
+    raise ValueError(token)
+
+
 def read_lock(lock_path):
 ...
     try:
-        document = json.loads(raw.decode('utf-8'))
-    except (UnicodeDecodeError, ValueError, RecursionError):
+        document = json.loads(raw.decode('utf-8'), parse_constant=_reject_constant)
+        # A lone surrogate escape ("\ud800") survives json.loads; it is not UTF-8 text and serde refuses it.
+        json.dumps(document, ensure_ascii=False).encode('utf-8')
+    except (UnicodeDecodeError, UnicodeEncodeError, ValueError, RecursionError):
         raise Diagnostic('E_LOCK_INVALID', 'Lockfile is not valid JSON')
 ...
-    if not isinstance(recorded, str) or sha256(canonical(body).encode('utf-8')) != recorded:
+    try:
+        digest = sha256(canonical(body).encode('utf-8'))
+    except RecursionError:
+        raise Diagnostic('E_LOCK_INVALID', 'Lockfile is not valid JSON')
+    if not isinstance(recorded, str) or digest != recorded:
         raise Diagnostic('E_LOCK_INVALID', 'Lockfile hash does not match its content')
```

The depth bound is the part that needs a decision: the binary's 128 is serde's default (`lock.rs` does not use
`codec::parse_json`, whose lexical bound is 2048); the reference has no bound but the interpreter's. Options: (a) bound both
at one number by a lexical pre-scan on the reference and `codec::parse_inputs`-style scanning in `lock.rs`; (b) leave depth
unbounded on both by `Deserializer::disable_recursion_limit` (the `unbounded_depth` feature is already on in `Cargo.toml:10`)
and a stack-safe canonicalisation on the reference; (c) record `imports` as unexamined and accept that a document `lock` never
writes may differ. The owner's weighting; the corpus holds the three symptoms either way.

**F3 — the set statement's spelling of a name containing `'`.** `lockfile.py:179` uses `str(list)` (Python `repr`: a name
with `'` and no `"` is printed in double quotes); `lock.rs:51-59` `python_list` always writes single quotes (its comment:
"module names are identifiers"). With a file `a'b.prm` on disk holding the locked bytes, the reference says
`unused: ["a'b"]` and the binary `unused: ['a'b']` (`probe2d.log`, `corpus_table.json` `quoted-name`). No source can declare
such a module, so only a hand-written lock reaches it. Diff for the arena lane's `lock.rs`, if wanted:

```
-            .map(|name| format!("'{name}'"))
+            .map(|name| if name.contains('\'') && !name.contains('"') { format!("\"{name}\"") } else { format!("'{name}'") })
```

(Python's repr also escapes `\`, control characters and a name holding both quote kinds; `safe_relative` refuses `\` in
paths, and the rest is out of reach of any `.prm` file name a lock could derive.)

## 4. Tests run

| Command | Interpreter | Result | Log |
|---|---|---|---|
| `python -m unittest language.tests.test_lock_corpus -v` (shared cargo target) | 3.11.17 | **24 tests, OK (expected failures=3), 7.5 s** wall (one `compile --lock`, 82 document runs × 3 processes) | `lock_corpus_r1/test_lock_corpus.py311.log` |
| same | 3.15.2 | **24 tests, OK (expected failures=3), 38.7 s** (100 s user: the program crate rebuilt cold under this interpreter's first compile; the Rust answers are identical) | `lock_corpus_r1/test_lock_corpus.py315.log` |
| `python -m unittest language.tests.test_native_perf.LockEntryParity language.tests.test_native_perf.LockModuleStatements -v` (the referenced rows) | 3.11.17 | **10 tests, OK, 3.7 s** | `lock_corpus_r1/test_native_perf_lock_classes.py311.log` |
| `python -m unittest language.tests.test_lockfile` (the referenced reference-only rows) | 3.11.17 | **11 tests, OK, 1.7 s** | stdout only |
| `table.py` (decorators stripped, recording every `both()`) | 3.11.17 | 82 rows; 7 failures, 0 errors, all in the three finding tests | `lock_corpus_r1/table.py`, `corpus_table.json` |

Not run: the full suite (the integrator's), `test_native_perf` as a whole, `test_durable_policy`, any benchmark, Lean,
`cargo check` (no Rust file changed). The 3.15 run compiled through the same shared target as the 3.11 run; the binary
answers were byte-for-byte the same codes and messages on both (the test asserts them).

## 5. What was not covered

- Check 18 (`is not a file`: a module path that resolves to a directory) has no test row on any engine; adding one needs the
  package on disk to change under the test and is a reference-only statement — left as `[unverified]` in the list.
- Checks 17 and 18 are not fed to the binary at all: they are provoked by the disk, not the document, and a binary given the
  same document and package runs (it reads no module file). The list says so; `LockModuleStatements` pins that the own lock
  completes.
- Library-built binaries (no entry path) are covered only by `LockEntryParity.test_library_build_without_a_source_path…`;
  the corpus compiles through the CLI only.
- The 3.11 `RecursionError` window is recorded from the probe (depth 985 under `check`, one depth), not held by a test: the
  depth moves with the call stack and the interpreter (none on 3.15), so a fixed-depth row would be flaky across the two
  interpreters the suite runs on. A fix of F2's depth bound removes the window; the receipt is its record.
- Concurrency, interruption, `--root` variants and v0.1 (`E_ARGUMENT`) are outside S13 and unchanged.
- The ledger rows are queued, not recorded.
- Another lane (`simplicity_revalidation_r3`) reads `design/lockfile.md` and the tests at its start, as the brief said; the
  section was appended before this receipt was written and not changed after.

## 6. Evidence index (`language/reports/lock_corpus_r1/`, home paths scrubbed to `~`)

- `probe.py` → `probe.log`: 70 documents on the one-module README-style program (first pass; includes the F1 tracebacks,
  F2 shapes, dup keys, floats, BOM, 4 MiB files).
- `probe2.py` → `probe2c.log` (ordering rows, path shapes, non-identifier names, depth 981–989 on `check`),
  `probe2b.log` (hand-built nesting 100…100 000 on both engines, plus `compile --lock`/`check --lock` per depth),
  `probe2d.log` (quoted and spaced module names present on disk).
- `test_lock_corpus.py311.log`, `test_lock_corpus.py315.log`, `test_native_perf_lock_classes.py311.log`.
- `table.py` → `corpus_table.json`: the 82 rows of §2 with both engines' status, code, message, exit and traceback flag.
- Scratch (outside the repository, left in place): `/private/tmp/lock_corpus/` — `one.prm`/`one`/`one.lock` and `pkg/`
  (`main`, `main.lock`, ~110 `*.lock` variants, `depthscan.py`, its 3.15 depth files).
