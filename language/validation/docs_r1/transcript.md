# VAL-F-DOCS docs_r1 transcript

Fresh-context first-use trial, 2026-10-27. Every command below was run by the tester; outputs are verbatim (truncated at 6000 bytes), home path replaced by `~`.

### Step 1a: copy the public language/ tree out of the checkout (excluding reports/validation/benchmarks, which a user would not need) so the build writes nothing into the repository

cwd: /private/tmp/docs_r1

```sh
$ mkdir -p /private/tmp/docs_r1/src && rsync -a --exclude reports --exclude validation --exclude benchmarks --exclude dist --exclude build --exclude "*.egg-info" ~/Documents/primordial/language /private/tmp/docs_r1/src/ && ls /private/tmp/docs_r1/src/language && du -sh /private/tmp/docs_r1/src/language
```

```text
AGENTS.md
LICENSE
LICENSE-PROPOSAL.md
MANIFEST.in
NOTICE
README.md
REMEMBRANCE.md
ROADMAP.md
SPEC-v1.md
SPEC.md
VALIDATION.md
apps
bench.py
benchmark-reference.json
demo-receipt.json
design
examples
live-trials
mission.md
native
plan.md
primordial
proofs
pyproject.toml
research.md
tests
3.1M	/private/tmp/docs_r1/src/language
exit=0
```

### Step 1b: build the wheel exactly as README 'Install as a package' says (python3.11 = ~/.local/bin/python3.11, setuptools 84.0.0)

cwd: /private/tmp/docs_r1/src/language

```sh
$ ~/.local/bin/python3.11 -c "from setuptools import build_meta; build_meta.build_wheel(\"dist\")" && ls -la dist
```

```text
running bdist_wheel
running build
running build_py
creating build/lib/primordial
copying primordial/editor_cli.py -> build/lib/primordial
copying primordial/trace.py -> build/lib/primordial
copying primordial/formatter.py -> build/lib/primordial
copying primordial/lockfile.py -> build/lib/primordial
copying primordial/runtime_cli.py -> build/lib/primordial
copying primordial/interop_cli.py -> build/lib/primordial
copying primordial/diagnostics.py -> build/lib/primordial
copying primordial/native_backend.py -> build/lib/primordial
copying primordial/general_ir.py -> build/lib/primordial
copying primordial/concurrency.py -> build/lib/primordial
copying primordial/frontend.py -> build/lib/primordial
copying primordial/__init__.py -> build/lib/primordial
copying primordial/general_runtime.py -> build/lib/primordial
copying primordial/runtime.py -> build/lib/primordial
copying primordial/distribution_cli.py -> build/lib/primordial
copying primordial/notices.py -> build/lib/primordial
copying primordial/trace_cli.py -> build/lib/primordial
copying primordial/lsp.py -> build/lib/primordial
copying primordial/providers.py -> build/lib/primordial
copying primordial/interop.py -> build/lib/primordial
copying primordial/interop_broker.py -> build/lib/primordial
copying primordial/capabilities.py -> build/lib/primordial
copying primordial/packaging.py -> build/lib/primordial
copying primordial/contract_cli.py -> build/lib/primordial
copying primordial/migration_cli.py -> build/lib/primordial
copying primordial/contracts.py -> build/lib/primordial
copying primordial/mailbox.py -> build/lib/primordial
copying primordial/bytecode.py -> build/lib/primordial
copying primordial/migration.py -> build/lib/primordial
copying primordial/__main__.py -> build/lib/primordial
creating build/lib/primordial/general
copying primordial/general/__init__.py -> build/lib/primordial/general
copying primordial/general/model.py -> build/lib/primordial/general
copying primordial/general/parser.py -> build/lib/primordial/general
copying primordial/general/evaluator.py -> build/lib/primordial/general
copying primordial/general/checker.py -> build/lib/primordial/general
creating build/lib/primordial/proof_resources
copying primordial/proof_resources/__init__.py -> build/lib/primordial/proof_resources
running egg_info
creating primordial_language.egg-info
writing primordial_language.egg-info/PKG-INFO
writing dependency_links to primordial_language.egg-info/dependency_links.txt
writing entry points to primordial_language.egg-info/entry_points.txt
writing top-level names to primordial_language.egg-info/top_level.txt
writing manifest file 'primordial_language.egg-info/SOURCES.txt'
reading manifest file 'primordial_language.egg-info/SOURCES.txt'
reading manifest template 'MANIFEST.in'
no previously-included directories found matching 'primordial/native_src/target'
no previously-included directories found matching 'out'
no previously-included directories found matching 'reports'
no previously-included directories found matching 'validation'
no previously-included directories found matching 'live-trials'
warning: no previously-included files matching '*.pyc' found anywhere in distribution
warning: no previously-included files matching '*.pyo' found anywhere in distribution
warning: no previously-included files matching '*.sqlite' found anywhere in distribution
warning: no previously-included files matching '*.sqlite-wal' found anywhere in distribution
warning: no previously-included files matching '*.sqlite-shm' found anywhere in distribution
warning: no previously-included files matching '.DS_Store' found anywhere in distribution
warning: no previously-included files matching '__pycache__/*' found anywhere in distribution
adding license file 'LICENSE'
adding license file 'NOTICE'
writing manifest file 'primordial_language.egg-info/SOURCES.txt'
~/.local/share/uv/python/cpython-3.11.17-macos-aarch64-none/lib/python3.11/site-packages/setuptools/command/build_py.py:215: _Warning: Package 'primordial.native_src' is absent from the `packages` configuration.
!!

        ********************************************************************************
        ############################
        # Package would be ignored #
        ############################
        Python recognizes 'primordial.native_src' as an importable package[^1],
        but it is absent from setuptools' `packages` configuration.

        This leads to an ambiguous overall configuration. If you want to distribute this
        package, please make sure that 'primordial.native_src' is explicitly added
        to the `packages` configuration field.

        Alternatively, you can also rely on setuptools' discovery methods
        (for example by using `find_namespace_packages(...)`/`find_namespace:`
        instead of `find_packages(...)`/`find:`).

        You can read more about "package discovery" on setuptools documentation page:

        - https://setuptools.pypa.io/en/latest/userguide/package_discovery.html

        If you don't want 'primordial.native_src' to be distributed and are
        already explicitly excluding 'primordial.native_src' via
        `find_namespace_packages(...)/find_namespace` or `find_packages(...)/find`,
        you can try to use `exclude_package_data`, or `include-package-data=False` in
        combination with a more fine grained `package-data` configuration.

        You can read more about "package data files" on setuptools documentation page:

        - https://setuptools.pypa.io/en/latest/userguide/datafiles.html


        [^1]: For Python, any directory (with suitable naming) can be imported,
              even if it does not contain any `.py` files.
              On the other hand, currently there is no concept of package data
              directory, all directories are treated like packages.
        ********************************************************************************

!!
  check.warn(importable)
/Users/joexit=0
```

### Step 1c: list built wheel

cwd: /private/tmp/docs_r1/src/language

```sh
$ ls -la dist
```

```text
total 416
drwxr-xr-x@  3 joona  staff      96 Oct 27 02:24 .
drwxr-xr-x@ 31 joona  staff     992 Oct 27 02:24 ..
-rw-r--r--@  1 joona  staff  210450 Oct 27 02:24 primordial_language-0.1.0-py3-none-any.whl
exit=0
```

### Step 1d: fresh venv (python3.11) and pip install per README

cwd: /private/tmp/docs_r1

```sh
$ ~/.local/bin/python3.11 -m venv /private/tmp/docs_r1/venv && /private/tmp/docs_r1/venv/bin/pip install --no-index --no-deps /private/tmp/docs_r1/src/language/dist/primordial_language-*.whl && /private/tmp/docs_r1/venv/bin/primordial --version
```

```text
Processing ./src/language/dist/primordial_language-0.1.0-py3-none-any.whl
Installing collected packages: primordial-language
Successfully installed primordial-language-0.1.0
0.1.0
exit=0
```

### Step 2a: CLI from unrelated dir, PYTHONPATH unset: --help

cwd: /private/tmp/docs_r1

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial --help
```

```text
usage: primordial [-h] [--version]
                  {check,run,inspect,compile,verify,lock,runtime-inspect,reconcile,fmt,lsp,contract,notices,package,package-compare,store-info,migrate,trace}
                  ...

Primordial — typed programs and durable agent workflows

positional arguments:
  {check,run,inspect,compile,verify,lock,runtime-inspect,reconcile,fmt,lsp,contract,notices,package,package-compare,store-info,migrate,trace}
    fmt                 Check and format canonical source
    lsp                 Serve LSP over framed stdin/stdout
    contract            Approve and check source-bound contracts
    notices             Assemble third-party license notices for compiled
                        programs
    package             Build sdist and wheel reproducibly with a hashed
                        receipt
    package-compare     Compare two build receipts for identical artifacts
    store-info          Describe a store read-only: schema, format, declared
                        semantics, migrations
    migrate             Apply one explicit, transactional store migration
                        after a backup
    trace               Read-only trace of one durable run: calls, source
                        positions, artifacts, outbox, paused/uncertain state

options:
  -h, --help            show this help message and exit
  --version             show program's version number and exit
exit=0
```

### Step 2b: README 'Run a general program' check via installed CLI (examples copied beside; PYTHONPATH unset)

cwd: /private/tmp/docs_r1/work

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial check examples/general/collections.prm --json
```

```text
{"status": "checked", "module": "collections", "semantics": "primordial-general-1", "closure_hash": "cfca29989c253defabffefa4f9229223811f15916c7faa3b9586fc3eaa7fd570", "functions": ["collections::identity", "collections::main", "collections::total"], "modules": ["collections"]}
exit=0
```

### Step 2c: README run with inputs [1,2,3] (README says result is 6)

cwd: /private/tmp/docs_r1/work

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial run examples/general/collections.prm --inputs "{\"input\":[1,2,3]}" --json
```

```text
{"status": "complete", "value": 6, "semantics": "primordial-general-1", "closure_hash": "cfca29989c253defabffefa4f9229223811f15916c7faa3b9586fc3eaa7fd570"}
exit=0
```

### Step 2d: README says true as list member rejects with E_INPUT_TYPE

cwd: /private/tmp/docs_r1/work

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial run examples/general/collections.prm --inputs "{\"input\":[1,true,3]}" --json
```

```text
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_INPUT_TYPE", "message": "Runtime value does not match I64", "severity": "error", "line": 11, "column": 1, "module": "collections", "source": "examples/general/collections.prm", "span": {"start": {"line": 11, "column": 1, "offset": 278}, "end": {"line": 11, "column": 5, "offset": 282}}}}
exit=1
```

### Help text: primordial check --help

cwd: /private/tmp/docs_r1/work

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial check --help
```

```text
usage: primordial check [-h] [--json] [--root ROOT]
                        [--foreign-registry FOREIGN_REGISTRY] [--lock LOCK]
                        file

positional arguments:
  file

options:
  -h, --help            show this help message and exit
  --json                Emit machine-readable output
  --root ROOT           Host-selected package root
  --foreign-registry FOREIGN_REGISTRY
                        Host-selected typed foreign registry
  --lock LOCK           Verify the module closure against this lockfile before
                        any effect
exit=0
```

### Help text: primordial run --help

cwd: /private/tmp/docs_r1/work

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial run --help
```

```text
usage: primordial run [-h] [--json] [--root ROOT]
                      [--foreign-registry FOREIGN_REGISTRY] [--lock LOCK]
                      [--store STORE] [--run-id RUN_ID] [--allow ALLOW]
                      [--stop-after STOP_AFTER] [--entry ENTRY]
                      [--inputs INPUTS | --input-file INPUT_FILE]
                      [--fuel FUEL] [--capabilities CAPABILITIES]
                      [--provider {stub,claude}] [--max-calls MAX_CALLS]
                      [--max-output-bytes MAX_OUTPUT_BYTES]
                      [--timeout TIMEOUT]
                      file

positional arguments:
  file

options:
  -h, --help            show this help message and exit
  --json                Emit machine-readable output
  --root ROOT           Host-selected package root
  --foreign-registry FOREIGN_REGISTRY
                        Host-selected typed foreign registry
  --lock LOCK           Verify the module closure against this lockfile before
                        any effect
  --store STORE
  --run-id RUN_ID
  --allow ALLOW         Comma-separated host grants; defaults to none
  --stop-after STOP_AFTER
  --entry ENTRY
  --inputs INPUTS       JSON object of typed entry parameters
  --input-file INPUT_FILE
  --fuel FUEL
  --capabilities CAPABILITIES
                        Host JSON capability map (grants/files/root/mailboxes)
  --provider {stub,claude}
  --max-calls MAX_CALLS
  --max-output-bytes MAX_OUTPUT_BYTES
  --timeout TIMEOUT
exit=0
```

### Help text: primordial compile --help

cwd: /private/tmp/docs_r1/work

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial compile --help
```

```text
usage: primordial compile [-h] [--json] [--root ROOT]
                          [--foreign-registry FOREIGN_REGISTRY] [--lock LOCK]
                          --output OUTPUT [--emit-ir EMIT_IR]
                          [--emit-rust EMIT_RUST]
                          file

positional arguments:
  file

options:
  -h, --help            show this help message and exit
  --json                Emit machine-readable output
  --root ROOT           Host-selected package root
  --foreign-registry FOREIGN_REGISTRY
                        Host-selected typed foreign registry
  --lock LOCK           Verify the module closure against this lockfile before
                        any effect
  --output OUTPUT
  --emit-ir EMIT_IR     Save independently checked general IR
  --emit-rust EMIT_RUST
                        Save direct generated native source
exit=0
```

### Help text: primordial lock --help

cwd: /private/tmp/docs_r1/work

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial lock --help
```

```text
usage: primordial lock [-h] [--json] [--root ROOT]
                       [--foreign-registry FOREIGN_REGISTRY] [--output OUTPUT]
                       [--update]
                       file

positional arguments:
  file

options:
  -h, --help            show this help message and exit
  --json                Emit machine-readable output
  --root ROOT           Host-selected package root
  --foreign-registry FOREIGN_REGISTRY
                        Host-selected typed foreign registry
  --output OUTPUT       Lockfile path; defaults to <root>/primordial.lock
  --update              Replace a lockfile that differs
exit=0
```

### Help text: primordial trace --help

cwd: /private/tmp/docs_r1/work

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial trace --help
```

```text
usage: primordial trace [-h] --store STORE --run-id RUN_ID [--source SOURCE]
                        [--root ROOT] [--show-bodies] [--show-receipts]
                        [--json]

options:
  -h, --help       show this help message and exit
  --store STORE    Existing store; opened mode=ro, never created or written
  --run-id RUN_ID  The single run to trace; other runs are never read
  --source SOURCE  Program source whose closure must match the run identity
                   for address mapping
  --root ROOT      Package root for --source imports
  --show-bodies    Print artifact, outbox and reconciliation text and run
                   inputs (may hold user data)
  --show-receipts  Print provider receipts unredacted (environment/argv-like
                   fields included)
  --json           Emit one machine-readable object instead of the text
                   rendering
exit=0
```

### Help text: primordial store-info --help

cwd: /private/tmp/docs_r1/work

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial store-info --help
```

```text
usage: primordial store-info [-h] --store STORE [--json]

options:
  -h, --help     show this help message and exit
  --store STORE
  --json         Emit machine-readable output
exit=0
```

### Help text: primordial migrate --help

cwd: /private/tmp/docs_r1/work

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial migrate --help
```

```text
usage: primordial migrate [-h] --store STORE --to MIGRATION [--backup BACKUP]
                          [--fault {after-backup,before-commit}] [--json]

options:
  -h, --help            show this help message and exit
  --store STORE
  --to MIGRATION        Migration name; supported: meta-1
  --backup BACKUP       Backup path; defaults to <store>.pre-<migration>.bak
  --fault {after-backup,before-commit}
                        Test-only injected failure point
  --json                Emit machine-readable output
exit=0
```

### Help text: primordial inspect --help

cwd: /private/tmp/docs_r1/work

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial inspect --help
```

```text
usage: primordial inspect [-h] [--json] --store STORE --run-id RUN_ID

options:
  -h, --help       show this help message and exit
  --json           Emit machine-readable output
  --store STORE
  --run-id RUN_ID
exit=0
```

### Help text: primordial notices --help

cwd: /private/tmp/docs_r1/work

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial notices --help
```

```text
usage: primordial notices [-h] --output OUTPUT [--target TARGET]
                          [--native-root NATIVE_ROOT] [--json]

options:
  -h, --help            show this help message and exit
  --output OUTPUT       New directory for the notice bundle
  --target TARGET       Rust target triple; defaults to the installed rustc
                        host
  --native-root NATIVE_ROOT
                        Alternative native runtime source root (testing)
  --json                Emit machine-readable output
exit=0
```

### Step 3a: my own program ledger.prm (record Entry/Summary, union Line, match, import ledgerlib) — sources

cwd: /private/tmp/docs_r1/app

```sh
$ cat ledgerlib.prm; echo =====; cat ledger.prm; echo =====; cat input.json
```

```text
module ledgerlib;

# Small text/arith helpers reused by the ledger program.

fn checked_add(a: I64, b: I64) -> Outcome<I64> {
  return if b > 0 {
    return if a > 9223372036854775807 - b { return Err<I64>("integer overflow"); } else { return Ok<I64>(a + b); };
  } else {
    return if b < 0 {
      return if a < -9223372036854775808 - b { return Err<I64>("integer overflow"); } else { return Ok<I64>(a + b); };
    } else { return Ok<I64>(a); };
  };
}

fn describe(label: Text, amount: I64) -> Text {
  return text_concat(text_concat(label, "="), i64_text(amount));
}
=====
module ledger;
import ledgerlib;

record Entry { label: Text, amount: I64 }
union Line { Credit(Entry), Debit(Entry), Note(Text) }
record Summary { balance: I64, notes: I64, report: Text }

fn apply(balance: I64, line: Line) -> Outcome<I64> {
  return match line {
    Credit(entry) => ledgerlib::checked_add(balance, entry.amount),
    Debit(entry) => if entry.amount > balance { return Err<I64>("overdraft"); } else { return Ok<I64>(balance - entry.amount); },
    Note(text) => Ok<I64>(balance)
  };
}

fn count_notes(lines: List<Line>) -> I64 {
  return match lines {
    [] => 0,
    [head, ..tail] => match head {
      Credit(entry) => count_notes(tail),
      Debit(entry) => count_notes(tail),
      Note(text) => 1 + count_notes(tail)
    }
  };
}

fn fold(balance: I64, lines: List<Line>) -> Outcome<I64> {
  return match lines {
    [] => Ok<I64>(balance),
    [head, ..tail] => match apply(balance, head) {
      Err(reason) => Err<I64>(reason),
      Ok(next) => fold(next, tail)
    }
  };
}

fn summarize(opening: I64, lines: List<Line>) -> Outcome<Summary> {
  return match fold(opening, lines) {
    Err(reason) => Err<Summary>(reason),
    Ok(balance) => Ok<Summary>(Summary {
      balance: balance,
      notes: count_notes(lines),
      report: ledgerlib::describe("balance", balance)
    })
  };
}

task main(opening: I64, lines: List<Line>) -> Outcome<Summary> effects [] {
  return summarize(opening, lines);
}

task persist(opening: I64, lines: List<Line>) -> Outcome<Receipt> effects [store.write, store.read, outbox.write] {
  return match summarize(opening, lines) {
    Err(reason) => Err<Receipt>(reason),
    Ok(summary) => {
      let evidence = remember(summary.report);
      let paused = checkpoint();
      let receipt = publish(evidence);
      return Ok<Receipt>(receipt);
    }
  };
}
=====
{
  "opening": 100,
  "lines": [
    {"$type":"ledger::Line","tag":"Credit","values":[{"$type":"ledger::Entry","fields":{"label":"salary","amount":250}}]},
    {"$type":"ledger::Line","tag":"Note","values":["rent due friday"]},
    {"$type":"ledger::Line","tag":"Debit","values":[{"$type":"ledger::Entry","fields":{"label":"rent","amount":300}}]}
  ]
}
exit=0
```

### Step 3b: check my program

cwd: /private/tmp/docs_r1/app

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial check ledger.prm --json
```

```text
{"status": "checked", "module": "ledger", "semantics": "primordial-general-1", "closure_hash": "37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760", "functions": ["ledger::apply", "ledger::count_notes", "ledger::fold", "ledger::main", "ledger::persist", "ledger::summarize", "ledgerlib::checked_add", "ledgerlib::describe"], "modules": ["ledger", "ledgerlib"]}
exit=0
```

### Step 3c: run my program (expected balance 100+250-300=50, notes 1)

cwd: /private/tmp/docs_r1/app

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial run ledger.prm --input-file input.json --json
```

```text
{"status": "complete", "value": {"$type": "Outcome<ledger::Summary>", "tag": "Ok", "values": [{"$type": "ledger::Summary", "fields": {"balance": 50, "notes": 1, "report": "balance=50"}}]}, "semantics": "primordial-general-1", "closure_hash": "37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760"}
exit=0
```

### Step 4a: deliberate type error — Summary.notes given Text "one" instead of I64 (diff vs good source)

cwd: /private/tmp/docs_r1/app/broken

```sh
$ diff ../ledger.prm ledger.prm; echo; env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial check ledger.prm --json
```

```text
42c42
<       notes: count_notes(lines),
---
>       notes: "one",

{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_TYPE", "message": "Expected I64, received Text", "severity": "error", "line": 42, "column": 14, "module": "ledger", "source": "/private/tmp/docs_r1/app/broken/ledger.prm", "span": {"start": {"line": 42, "column": 14, "offset": 1233}, "end": {"line": 42, "column": 19, "offset": 1238}}}}
exit=1
```

### Step 4b: same error, human-readable (no --json)

cwd: /private/tmp/docs_r1/app/broken

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial check ledger.prm
```

```text
E_TYPE at 42:14: Expected I64, received Text
exit=1
```

### Step 4c: repair per SPEC-v1 guide row 'E_TYPE expected I64, received Text -> Supply an integer': restore count_notes(lines)

cwd: /private/tmp/docs_r1/app/broken

```sh
$ sed -i "" "s/notes: \"one\",/notes: count_notes(lines),/" ledger.prm && diff ../ledger.prm ledger.prm && echo IDENTICAL_TO_GOOD && env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial check ledger.prm --json
```

```text
IDENTICAL_TO_GOOD
{"status": "checked", "module": "ledger", "semantics": "primordial-general-1", "closure_hash": "37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760", "functions": ["ledger::apply", "ledger::count_notes", "ledger::fold", "ledger::main", "ledger::persist", "ledger::summarize", "ledgerlib::checked_add", "ledgerlib::describe"], "modules": ["ledger", "ledgerlib"]}
exit=0
```

### Step 4d: second deliberate error — match on Line missing the Note arm (module ledger2)

cwd: /private/tmp/docs_r1/app/broken

```sh
$ grep -n "Debit(entry) => if" ledger2.prm | head -2; env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial check ledger2.prm --json
```

```text
11:    Debit(entry) => if entry.amount > balance { return Err<I64>("overdraft"); } else { return Ok<I64>(balance - entry.amount); }
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_EXHAUSTIVE", "message": "Missing cases: Note", "severity": "error", "line": 9, "column": 10, "module": "ledger2", "source": "/private/tmp/docs_r1/app/broken/ledger2.prm", "span": {"start": {"line": 9, "column": 10, "offset": 253}, "end": {"line": 9, "column": 15, "offset": 258}}}}
exit=1
```

### Step 5a: native compile of my program (README: 'Compiling to a native executable additionally needs Cargo with the pinned crates available offline'; PRIMORDIAL_CARGO_TARGET_DIR per machine note; cargo 1.99.1 on PATH)

cwd: /private/tmp/docs_r1/app

```sh
$ cargo --version; rustc --version; export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target; time env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial compile ledger.prm --output ledger-native --json
```

```text
cargo 1.99.1 (5f94df478 2026-08-27) (Homebrew)
rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)
{"status": "compiled", "output": "ledger-native", "format": "primordial-ir-1", "closure_hash": "37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760", "semantics": "primordial-general-1", "backend": "rust-aot-erased-1", "binary_sha256": "4e3d2480eb31fa23759e7776fd3d36a065c0acd64bca2b64f811baa8fb39edeb", "ir_sha256": "4a0646d57ddbb69f42852a8b56d889928064a9880eee031679b59265955a6515", "generated_source_sha256": "7fdd748a95b80f464a85fd40adbd7e6e5e138d72af3dac09e81f7d8eae90d27b", "runtime_sources_sha256": "4f1eb0ed204cc0ed8bc1ecb05ff4686cc046d4db62a33a7926b0842766cead3a", "path_remap": {"~/.cargo/registry/src": "/primordial-build/registry", "/private/tmp/docs_r1/venv/lib/python3.11/site-packages/primordial/native_src": "/primordial-build/native_src", "/private/tmp/primordial-native-readiness/target/program-build": "/primordial-build/program"}, "toolchain": "rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)"}

real	0m43.851s
user	1m41.747s
sys	0m9.065s
exit=0
```

### Step 7a: create lockfile (README: 'primordial lock FILE writes primordial.lock beside it')

cwd: /private/tmp/docs_r1/app

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial lock ledger.prm --json; echo; cat primordial.lock
```

```text
{"status": "created", "lockfile": "primordial.lock", "lock_hash": "106b4234721fd74299b0d3fc3d9134a8499c68e96d362a1aaa6933179df88e11", "closure_hash": "37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760", "modules": ["ledger", "ledgerlib"], "added": ["ledger", "ledgerlib"], "removed": [], "changed": []}

{"closure_hash":"37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760","entry":"ledger","entry_path":"ledger.prm","lock_hash":"106b4234721fd74299b0d3fc3d9134a8499c68e96d362a1aaa6933179df88e11","modules":{"ledger":{"bytes":1825,"imports":["ledgerlib"],"path":"ledger.prm","sha256":"9447f9deb9dd176a277fca80db37994fcd1f2706ce3c09cee16e982b7097ae46"},"ledgerlib":{"bytes":572,"imports":[],"path":"ledgerlib.prm","sha256":"780e3cd2278807d8e586e2678922f976e15cc6b284c48ea556146b26da0bbe21"}},"schema":"primordial-lock-1","semantics":"primordial-general-1"}
exit=0
```

### Step 7b: verify lock with check --lock

cwd: /private/tmp/docs_r1/app

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial check ledger.prm --lock primordial.lock --json
```

```text
{"status": "checked", "module": "ledger", "semantics": "primordial-general-1", "closure_hash": "37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760", "functions": ["ledger::apply", "ledger::count_notes", "ledger::fold", "ledger::main", "ledger::persist", "ledger::summarize", "ledgerlib::checked_add", "ledgerlib::describe"], "modules": ["ledger", "ledgerlib"]}
exit=0
```

### Step 7c: edit imported module (append a comment) and verify README claim: edited module rejects E_LOCK_MISMATCH and nothing else happens

cwd: /private/tmp/docs_r1/app

```sh
$ cp ledgerlib.prm ledgerlib.prm.orig; echo "# edited" >> ledgerlib.prm; env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial run ledger.prm --input-file input.json --lock primordial.lock --json; echo; mv ledgerlib.prm.orig ledgerlib.prm; env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial check ledger.prm --lock primordial.lock --json
```

```text
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module ledgerlib has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ledger.prm", "span": null}}

{"status": "checked", "module": "ledger", "semantics": "primordial-general-1", "closure_hash": "37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760", "functions": ["ledger::apply", "ledger::count_notes", "ledger::fold", "ledger::main", "ledger::persist", "ledger::summarize", "ledgerlib::checked_add", "ledgerlib::describe"], "modules": ["ledger", "ledgerlib"]}
exit=0
```

### Step 6a: durable run of entry persist, first invocation (README v0.1 section uses --allow store.read,store.write,...; apps/README uses --capabilities JSON). Expect a pause at checkpoint()

cwd: /private/tmp/docs_r1/app

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial run ledger.prm --entry persist --input-file input.json --store /private/tmp/docs_r1/durable/ledger.sqlite --run-id ledger-1 --allow store.read,store.write,outbox.write --json
```

```text
{"status": "paused", "run_id": "ledger-1", "result": null, "semantics": "primordial-general-1"}
exit=0
```

### Step 6b: inspect the paused run with README 'primordial inspect'

cwd: /private/tmp/docs_r1/app

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial inspect --store /private/tmp/docs_r1/durable/ledger.sqlite --run-id ledger-1 --json
```

```text
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_STORE_SCHEMA", "message": "Store schema is not Primordial Core v1", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
exit=1
```

### Step 6c: trace the paused run (README/SPEC-v1 trace section)

cwd: /private/tmp/docs_r1/app

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial trace --store /private/tmp/docs_r1/durable/ledger.sqlite --run-id ledger-1 --source ledger.prm
```

```text
run ledger-1  store /private/tmp/docs_r1/durable/ledger.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 7bf0d0cba76b7931…)
status: paused — no result recorded and the last journaled call is a checkpoint; a resumed run that failed before its next call looks the same
identity: semantics=primordial-general-1  closure_hash=37b5b13506237c7f…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['lines', 'opening'] sha256=1934e770ef46e673…
calls (2 journaled, 0 uncertain):
    0  remember         entry:ledger::persist/ledger:1679:0  in=6eb14a5e6ced…  -> Artifact<Text> sha256:a92d59e1074675c4f40dc64e064c391ef8a39cfac907dff3a4f47441af26d3d4
        ledger:56:22  let evidence = remember(summary.report);
    1  checkpoint       entry:ledger::persist/ledger:1724:0  in=4f53cda18c2b…  -> Unit
        ledger:57:20  let paused = checkpoint();
artifacts (1 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
  sha256:a92d59e1074675c4f40dc64e064c391ef8a39cfac907dff3a4f47441af26d3d4  integrity=ok  bytes=10  sources=0
outbox (0):
children (0):
provider receipts (0; environment/argv-like fields redacted (pass --show-receipts)):
source: matched 37b5b13506237c7f…
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote nothing.
exit=0
```

### Step 6d: resume (second identical invocation)

cwd: /private/tmp/docs_r1/app

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial run ledger.prm --entry persist --input-file input.json --store /private/tmp/docs_r1/durable/ledger.sqlite --run-id ledger-1 --allow store.read,store.write,outbox.write --json
```

```text
{"status": "complete", "run_id": "ledger-1", "result": {"$type": "Outcome<Receipt>", "tag": "Ok", "values": [{"$opaque": "Receipt", "id": "44bac4514d4491c39296636b485443180234cff7b534e7e33e00463ec12d75a2"}]}, "semantics": "primordial-general-1"}
exit=0
```

### Step 6e: third invocation should replay the completed run

cwd: /private/tmp/docs_r1/app

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial run ledger.prm --entry persist --input-file input.json --store /private/tmp/docs_r1/durable/ledger.sqlite --run-id ledger-1 --allow store.read,store.write,outbox.write --json
```

```text
{"status": "complete", "run_id": "ledger-1", "result": {"$type": "Outcome<Receipt>", "tag": "Ok", "values": [{"$opaque": "Receipt", "id": "44bac4514d4491c39296636b485443180234cff7b534e7e33e00463ec12d75a2"}]}, "semantics": "primordial-general-1"}
exit=0
```

### Step 6f: trace completed run, text and --json with --show-bodies

cwd: /private/tmp/docs_r1/app

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial trace --store /private/tmp/docs_r1/durable/ledger.sqlite --run-id ledger-1 --source ledger.prm; echo ====; env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial trace --store /private/tmp/docs_r1/durable/ledger.sqlite --run-id ledger-1 --source ledger.prm --show-bodies --json
```

```text
run ledger-1  store /private/tmp/docs_r1/durable/ledger.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 02bcb0fb741f3d2a…)
status: complete (ok) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=37b5b13506237c7f…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['lines', 'opening'] sha256=1934e770ef46e673…
result: Outcome<Receipt>::Ok(Receipt 44bac4514d4491c39296636b485443180234cff7b534e7e33e00463ec12d75a2)
calls (3 journaled, 0 uncertain):
    0  remember         entry:ledger::persist/ledger:1679:0  in=6eb14a5e6ced…  -> Artifact<Text> sha256:a92d59e1074675c4f40dc64e064c391ef8a39cfac907dff3a4f47441af26d3d4
        ledger:56:22  let evidence = remember(summary.report);
    1  checkpoint       entry:ledger::persist/ledger:1724:0  in=4f53cda18c2b…  -> Unit
        ledger:57:20  let paused = checkpoint();
    2  publish          entry:ledger::persist/ledger:1758:0  in=e66dee361cfb…  -> Receipt 44bac4514d4491c39296636b485443180234cff7b534e7e33e00463ec12d75a2
        ledger:58:21  let receipt = publish(evidence);
artifacts (1 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
  sha256:a92d59e1074675c4f40dc64e064c391ef8a39cfac907dff3a4f47441af26d3d4  integrity=ok  bytes=10  sources=0
outbox (1):
  entry:ledger::persist/ledger:1758:0  artifact=sha256:a92d59e1074675c4f40dc64e064c391ef8a39cfac907dff3a4f47441af26d3d4  bytes=10  sha256=76a0cbc75566fe25…
children (0):
provider receipts (0; environment/argv-like fields redacted (pass --show-receipts)):
source: matched 37b5b13506237c7f…
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote nothing.
====
{"status": "complete", "status_reason": "g_runs.result is recorded", "outcome": "ok", "run": {"id": "ledger-1", "identity": {"semantics": "primordial-general-1", "closure_hash": "37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760", "entry": "persist", "adapter": "extractive-stub-v1", "inputs": {"keys": ["lines", "opening"], "sha256": "1934e770ef46e673ddf0dae31ff005bf7c86de0a85943cc0225ae8345381f050", "value": {"lines": [{"$type": "ledger::Line", "tag": "Credit", "values": [{"$type": "ledger::Entry", "fields": {"amount": 250, "label": "salary"}}]}, {"$type": "ledger::Line", "tag": "Note", "values": ["rent due friday"]}, {"$type": "ledger::Line", "tag": "Debit", "values": [{"$type": "ledger::Entry", "fields": {"amount": 300, "label": "rent"}}]}], "opening": 100}}}, "result": {"kind": "variant", "type": "Outcome<Receipt>", "tag": "Ok", "values": [{"kind": "opaque", "type": "Receipt", "id": "44bac4514d4491c39296636b485443180234cff7b534e7e33e00463ec12d75a2"}]}}, "calls": [{"index": 0, "state": "complete", "op": "remember", "address": "entry:ledger::persist/ledger:1679:0", "input_hash": "6eb14a5e6cedcd8395471f2bab2d309f284672c2fdf8c92a90c5f211bcc78fc1", "result": {"kind": "opaque", "type": "Artifact<Text>", "id": "sha256:a92d59e1074675c4f40dc64e064c391ef8a39cfac907dff3a4f47441af26d3d4"}, "source": {"module": "ledger", "line": 56, "column": 22, "text": "let evidence = remember(summary.report);", "stack": []}}, {"index": 1, "state": "complete", "op": "checkpoint", "address": "entry:ledger::persist/ledger:1724:0", "input_hash": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945", "result": {"kind": "unit"}, "source": {"module": "ledger", "line": 57, "column": 20, "text": "let paused = checkpoint();", "stack": []}}, {"index": 2, "state": "complete", "op": "publish", "address": "entry:ledger::persist/ledger:1758:0", "input_hash": "e66dee361cfba2aa7efd075a94787bb882477dc340708959011edff5d77d25e8", "result": {"kind": "opaque", "type": "Receipt", "id": "44bac4514d4491c39296636b485443180234cff7b534e7e33e00463ec12d75a2"}, "source": {"module": "ledger", "line": 58, "column": 21, "text": "let receipt = publish(evidence);", "stack": []}}], "uncertain": [], "artifacts": [{"id": "sha256:a92d59e1074675c4f40dc64e064c391ef8a39cfac907dff3a4f47441af26d3d4", "bytes": 10, "chars": 10, "text_sha256": "76a0cbc75566fe25193cb35e50048ea5daa7369798f2e41a51a992224255870d", "sources": [], "integrity": "ok", "text": "balance=50"}], "outbox": [{"address": "entry:ledger::persist/ledger:1758:0", "artifact": "sha256:a92d59e1074675c4f40dc64e064c391ef8a39cfac907dff3a4f47441af26d3d4", "kind": "text", "chars": 10, "bytes": 10, "sha256": "76a0cbc75566fe25193cb35e50048ea5daa7369798f2e41a51a992224255870d", "text": "balance=50"}], "children": [], "provider_receipts": [], "reconciliations": [], "source": {"status": "matched", "closure_hash": "37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760", "entry_module": "ledger", "modules": ["ledger", "ledgerlib"]}, "store": {"path": "/private/tmp/docs_r1/durable/ledger.sqlite", "schema": 2, "format": "primordial-general-2", "mode": "ro", "file_sha256": "02bcb0fb741f3d2a01c03bf4f6fa513a4d4f794e938cc34d60ca5c83962dea5f"}, "visibility": {"bodies": "shown", "receipts": "environment/argv-like fields redacted (pass --show-receipts)"}, "notes": ["The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.", "This trace read one run with a read-only connection; it replayed nothing and wrote nothing."]}
exit=0
```

### Step 5b: native binary — what is it, and does it describe its own interface? (no public doc says how a compiled binary takes input)

cwd: /private/tmp/docs_r1/app

```sh
$ ls -la ledger-native; file ledger-native; echo ====; env -i PATH=/nonexistent ./ledger-native --help; echo "---- no args:"; env -i PATH=/nonexistent ./ledger-native
```

```text
-rwxr-xr-x@ 1 joona  wheel  4536016 Oct 27 02:26 ledger-native
ledger-native: Mach-O 64-bit executable arm64
====
{"diagnostic":{"code":"E_ARGUMENT","column":0,"line":0,"message":"Unknown or incomplete option --help","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
---- no args:
{"diagnostic":{"code":"E_INPUT","column":1,"line":48,"message":"Input object must match entry parameter names exactly","module":"ledger","schema":"primordial-diagnostic-1","severity":"error","source":"primordial-source://37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760/ledger.prm","span":{"end":{"column":5,"line":48,"offset":1326},"start":{"column":1,"line":48,"offset":1322}}},"status":"error"}
exit=1
```

### Step 5c: run native binary with PATH=/nonexistent, guessing the CLI's own flags (--inputs JSON / --input-file)

cwd: /private/tmp/docs_r1/app

```sh
$ env -i PATH=/nonexistent ./ledger-native --input-file input.json --json; echo "---- --inputs:"; env -i PATH=/nonexistent ./ledger-native --inputs "$(cat input.json)" --json; echo "---- stdin:"; env -i PATH=/nonexistent ./ledger-native < input.json
```

```text
{"closure_hash":"37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760","semantics":"primordial-general-1","status":"complete","value":{"$type":"Outcome<ledger::Summary>","tag":"Ok","values":[{"$type":"ledger::Summary","fields":{"balance":50,"notes":1,"report":"balance=50"}}]}}
---- --inputs:
{"closure_hash":"37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760","semantics":"primordial-general-1","status":"complete","value":{"$type":"Outcome<ledger::Summary>","tag":"Ok","values":[{"$type":"ledger::Summary","fields":{"balance":50,"notes":1,"report":"balance=50"}}]}}
---- stdin:
{"diagnostic":{"code":"E_INPUT","column":1,"line":48,"message":"Input object must match entry parameter names exactly","module":"ledger","schema":"primordial-diagnostic-1","severity":"error","source":"primordial-source://37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760/ledger.prm","span":{"end":{"column":5,"line":48,"offset":1326},"start":{"column":1,"line":48,"offset":1322}}},"status":"error"}
exit=1
```

### Step 5d: native vs reference on a failing input (overdraft) and on a type-wrong input

cwd: /private/tmp/docs_r1/app

```sh
$ sed "s/\"amount\":300/\"amount\":900/" input.json > overdraft.json; env -i PATH=/nonexistent ./ledger-native --input-file overdraft.json --json; echo; env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial run ledger.prm --input-file overdraft.json --json; echo "---- bool amount:"; sed "s/\"amount\":300/\"amount\":true/" input.json > badtype.json; env -i PATH=/nonexistent ./ledger-native --input-file badtype.json --json; echo; env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial run ledger.prm --input-file badtype.json --json
```

```text
{"closure_hash":"37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760","semantics":"primordial-general-1","status":"complete","value":{"$type":"Outcome<ledger::Summary>","tag":"Err","values":["overdraft"]}}

{"status": "complete", "value": {"$type": "Outcome<ledger::Summary>", "tag": "Err", "values": ["overdraft"]}, "semantics": "primordial-general-1", "closure_hash": "37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760"}
---- bool amount:
{"diagnostic":{"code":"E_INPUT_TYPE","column":1,"line":48,"message":"Runtime value does not match I64","module":"ledger","schema":"primordial-diagnostic-1","severity":"error","source":"primordial-source://37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760/ledger.prm","span":{"end":{"column":5,"line":48,"offset":1326},"start":{"column":1,"line":48,"offset":1322}}},"status":"error"}

{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_INPUT_TYPE", "message": "Runtime value does not match I64", "severity": "error", "line": 48, "column": 1, "module": "ledger", "source": "ledger.prm", "span": {"start": {"line": 48, "column": 1, "offset": 1322}, "end": {"line": 48, "column": 5, "offset": 1326}}}}
exit=1
```

### Step 8a: store-info before migration (README: 'reports a store's version, format and declared semantics read-only')

cwd: /private/tmp/docs_r1/durable

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial store-info --store ledger.sqlite; echo ====; env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial store-info --store ledger.sqlite --json
```

```text
{
  "user_version": 2,
  "tables": [
    "artifacts",
    "g_children",
    "g_events",
    "g_intents",
    "g_mailboxes",
    "g_messages",
    "g_outbox",
    "g_provider_receipts",
    "g_reconciliations",
    "g_runs",
    "g_state"
  ],
  "rows": {
    "artifacts": 1,
    "g_children": 0,
    "g_events": 3,
    "g_intents": 0,
    "g_mailboxes": 0,
    "g_messages": 0,
    "g_outbox": 1,
    "g_provider_receipts": 0,
    "g_reconciliations": 0,
    "g_runs": 1,
    "g_state": 0
  },
  "migrations": [],
  "declared": {},
  "status": "known",
  "format": "primordial-general-2",
  "semantics": "primordial-general-1",
  "logical_sha256": "298863f63ead78c53d1e4f9c2073c4a13b07bafdf03ef0bcd9298e5dd0187105",
  "store": "ledger.sqlite",
  "file_sha256": "02bcb0fb741f3d2a01c03bf4f6fa513a4d4f794e938cc34d60ca5c83962dea5f"
}
====
{"user_version": 2, "tables": ["artifacts", "g_children", "g_events", "g_intents", "g_mailboxes", "g_messages", "g_outbox", "g_provider_receipts", "g_reconciliations", "g_runs", "g_state"], "rows": {"artifacts": 1, "g_children": 0, "g_events": 3, "g_intents": 0, "g_mailboxes": 0, "g_messages": 0, "g_outbox": 1, "g_provider_receipts": 0, "g_reconciliations": 0, "g_runs": 1, "g_state": 0}, "migrations": [], "declared": {}, "status": "known", "format": "primordial-general-2", "semantics": "primordial-general-1", "logical_sha256": "298863f63ead78c53d1e4f9c2073c4a13b07bafdf03ef0bcd9298e5dd0187105", "store": "ledger.sqlite", "file_sha256": "02bcb0fb741f3d2a01c03bf4f6fa513a4d4f794e938cc34d60ca5c83962dea5f"}
exit=0
```

### Step 8b: migrate --to meta-1 (README: backs up, adds metadata + receipts in one transaction, user_version unchanged)

cwd: /private/tmp/docs_r1/durable

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial migrate --store ledger.sqlite --to meta-1 --json; echo; ls -la
```

```text
{"status": "migrated", "store": "ledger.sqlite", "migration": "meta-1", "format": "primordial-general-2", "semantics": "primordial-general-1", "user_version": 2, "pre_logical_sha256": "298863f63ead78c53d1e4f9c2073c4a13b07bafdf03ef0bcd9298e5dd0187105", "post_logical_sha256": "4b2fe4bbc8eb2499543da998f4465596cc2ab0c008f7a75450a9dbd47c768be1", "backup": "ledger.sqlite.pre-meta-1.bak", "backup_sha256": "1c6c969029eab5948838d9ed89b5b631831ab1154cdb40c0cb2e220965917993", "backup_status": "created", "migrations": [{"name": "meta-1", "format": "primordial-general-2", "pre_logical_sha256": "298863f63ead78c53d1e4f9c2073c4a13b07bafdf03ef0bcd9298e5dd0187105", "backup": "ledger.sqlite.pre-meta-1.bak", "backup_sha256": "1c6c969029eab5948838d9ed89b5b631831ab1154cdb40c0cb2e220965917993", "tool_version": "0.1.0", "applied_at": "2026-10-27T00:27:51+00:00"}]}

total 528
drwxr-xr-x@ 4 joona  wheel     128 Oct 27 02:27 .
drwxr-xr-x@ 9 joona  wheel     288 Oct 27 02:26 ..
-rw-------@ 1 joona  wheel  118784 Oct 27 02:27 ledger.sqlite
-rw-r--r--@ 1 joona  wheel  102400 Oct 27 02:27 ledger.sqlite.pre-meta-1.bak
exit=0
```

### Step 8c: store-info after migration; user_version check with sqlite3; backup file info

cwd: /private/tmp/docs_r1/durable

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial store-info --store ledger.sqlite --json; echo; sqlite3 ledger.sqlite "PRAGMA user_version; SELECT name FROM sqlite_master WHERE type=\"table\" ORDER BY name;" ; echo ---- backup:; sqlite3 ledger.sqlite.pre-meta-1.bak "PRAGMA user_version; SELECT name FROM sqlite_master WHERE type=\"table\" ORDER BY name;"
```

```text
{"user_version": 2, "tables": ["artifacts", "g_children", "g_events", "g_intents", "g_mailboxes", "g_messages", "g_outbox", "g_provider_receipts", "g_reconciliations", "g_runs", "g_state", "store_meta", "store_migrations"], "rows": {"artifacts": 1, "g_children": 0, "g_events": 3, "g_intents": 0, "g_mailboxes": 0, "g_messages": 0, "g_outbox": 1, "g_provider_receipts": 0, "g_reconciliations": 0, "g_runs": 1, "g_state": 0, "store_meta": 4, "store_migrations": 1}, "migrations": [{"name": "meta-1", "format": "primordial-general-2", "pre_logical_sha256": "298863f63ead78c53d1e4f9c2073c4a13b07bafdf03ef0bcd9298e5dd0187105", "backup": "ledger.sqlite.pre-meta-1.bak", "backup_sha256": "1c6c969029eab5948838d9ed89b5b631831ab1154cdb40c0cb2e220965917993", "tool_version": "0.1.0", "applied_at": "2026-10-27T00:27:51+00:00"}], "declared": {"schema": "2", "format": "primordial-general-2", "semantics": "primordial-general-1", "migrated_by": "0.1.0"}, "status": "known", "format": "primordial-general-2", "semantics": "primordial-general-1", "logical_sha256": "4b2fe4bbc8eb2499543da998f4465596cc2ab0c008f7a75450a9dbd47c768be1", "store": "ledger.sqlite", "file_sha256": "f3e039537b8b1a71f808582be06653ed2f25c0203193f1eb169c6bcd5f99cc92"}

2
artifacts
g_children
g_events
g_intents
g_mailboxes
g_messages
g_outbox
g_provider_receipts
g_reconciliations
g_runs
g_state
store_meta
store_migrations
---- backup:
2
artifacts
g_children
g_events
g_intents
g_mailboxes
g_messages
g_outbox
g_provider_receipts
g_reconciliations
g_runs
g_state
exit=0
```

### Step 8d: migrate a second time (already migrated) and an unknown migration name; then confirm the run still traces and replays after migration

cwd: /private/tmp/docs_r1/durable

```sh
$ env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial migrate --store ledger.sqlite --to meta-1 --json; echo; env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial migrate --store ledger.sqlite --to meta-2 --json; echo; env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial trace --store ledger.sqlite --run-id ledger-1 --json | head -c 300; echo; cd /private/tmp/docs_r1/app && env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial run ledger.prm --entry persist --input-file input.json --store /private/tmp/docs_r1/durable/ledger.sqlite --run-id ledger-1 --allow store.read,store.write,outbox.write --json
```

```text
{"status": "unchanged", "store": "ledger.sqlite", "migration": "meta-1", "format": "primordial-general-2", "logical_sha256": "4b2fe4bbc8eb2499543da998f4465596cc2ab0c008f7a75450a9dbd47c768be1", "migrations": [{"name": "meta-1", "format": "primordial-general-2", "pre_logical_sha256": "298863f63ead78c53d1e4f9c2073c4a13b07bafdf03ef0bcd9298e5dd0187105", "backup": "ledger.sqlite.pre-meta-1.bak", "backup_sha256": "1c6c969029eab5948838d9ed89b5b631831ab1154cdb40c0cb2e220965917993", "tool_version": "0.1.0", "applied_at": "2026-10-27T00:27:51+00:00"}]}

{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_MIGRATION_UNKNOWN", "message": "Unknown migration meta-2; supported: meta-1", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}

{"status": "complete", "status_reason": "g_runs.result is recorded", "outcome": "ok", "run": {"id": "ledger-1", "identity": {"semantics": "primordial-general-1", "closure_hash": "37b5b13506237c7ff4f36a55b4c2e517dcd6aa9446a14aea7ff2acdde3e66760", "entry": "persist", "adapter": "extractive-stub-v1", "
{"status": "complete", "run_id": "ledger-1", "result": {"$type": "Outcome<Receipt>", "tag": "Ok", "values": [{"$opaque": "Receipt", "id": "44bac4514d4491c39296636b485443180234cff7b534e7e33e00463ec12d75a2"}]}, "semantics": "primordial-general-1"}
exit=0
```

### Step 5e: NOTICE/README say a compiled binary must ship with 'primordial notices --output DIR'

cwd: /private/tmp/docs_r1/app

```sh
$ export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target; env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial notices --output /private/tmp/docs_r1/notices --json | head -c 1500; echo; ls /private/tmp/docs_r1/notices | head -20
```

```text
{"status": "complete", "output": "/private/tmp/docs_r1/notices", "target": "aarch64-apple-darwin", "packages": 116, "unresolved": [], "caveats": [{"package": "rust-std", "caveat": "Repository COPYRIGHT and license texts at the matching tag; not the generated per-component COPYRIGHT-library.html inventory, which the Homebrew sysroot does not ship and which was not obtained."}, {"package": "system-configuration-sys@0.5.0", "caveat": "the crate's .cargo_vcs_info.json commit is not in the upstream repository; texts taken from tag v0.5.1 (see SOURCE notes)"}], "own_files_included": ["LICENSE", "NOTICE"], "rust_std": "supplied"}

LICENSE
NOTICE
THIRD-PARTY-NOTICES.md
ahash-0.8.12
base64-0.21.7
bitflags-1.3.2
bitflags-2.13.0
block-buffer-0.10.4
bytes-1.11.1
cfg-if-1.0.4
core-foundation-0.10.1
core-foundation-0.9.4
core-foundation-sys-0.8.7
cpufeatures-0.2.17
crypto-common-0.1.7
digest-0.10.7
displaydoc-0.2.5
encoding_rs-0.8.35
equivalent-1.0.2
errno-0.3.14
exit=0
```

### Step 6g: README v0.1 example via installed CLI, to see whether 'inspect' works on a v0.1 store (it failed E_STORE_SCHEMA on my general store)

cwd: /private/tmp/docs_r1/work

```sh
$ mkdir -p out; env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial check examples/remembrance.prm --json; for i in 1 2 3; do env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial run examples/remembrance.prm --store out/remembrance.sqlite --run-id remembrance --allow store.read,store.write,model.call,outbox.write --json | head -c 400; echo; done; env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial inspect --store out/remembrance.sqlite --run-id remembrance --json | head -c 600
```

```text
{"status": "checked", "task": "remembrance", "version": "0.1.0", "effects": ["model.call", "outbox.write", "store.read", "store.write"], "steps": 8, "source_hash": "a9562456f9aa60d3e57f07347629c6fb6f47f65e99a5a100d68f8a44736e85f7"}
{"status": "paused", "run_id": "remembrance", "completed_steps": 4, "total_steps": 8, "result": null}

{"status": "paused", "run_id": "remembrance", "completed_steps": 7, "total_steps": 8, "result": null}

{"status": "complete", "run_id": "remembrance", "completed_steps": 8, "total_steps": 8, "result": {"type": "Receipt", "data": {"artifact": "sha256:c226a9d800380c0af48956637a3e30407d374707f79d4371cfdfb1cf0feb59db", "destination": "local-outbox", "run_id": "remembrance", "step": 5}}}

{"run": {"id": "remembrance", "source_hash": "a9562456f9aa60d3e57f07347629c6fb6f47f65e99a5a100d68f8a44736e85f7", "version": "0.1.0", "adapter": "extractive-stub-v1"}, "steps": [{"step": 0, "result": {"data": "sha256:593c4def3eed5b7f71b15bdece25c6bc4892529c908d5eccd2e875597d3e981a", "type": "Artifact<Text>"}}, {"step": 1, "result": {"data": "sha256:c226a9d800380c0af48956637a3e30407d374707f79d4371cfdfb1cf0feb59db", "type": "Artifact<Text>"}}, {"step": 2, "result": {"data": "sha256:c226a9d800380c0af48956637a3e30407d374707f79d4371cfdfb1cf0feb59db", "type": "Recovery<Text>"}}, {"step": 3, "result":
exit=0
```

### Step 6h: durable run with --capabilities JSON (apps/README style) instead of --allow, new run id, and a run with no grants to see the refusal

cwd: /private/tmp/docs_r1/app

```sh
$ cat > caps.json <<EOF
{"grants":{"store.read":["default"],"store.write":["default"],"outbox.write":["default"]}}
EOF
env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial run ledger.prm --entry persist --input-file input.json --store /private/tmp/docs_r1/durable/ledger.sqlite --run-id ledger-2 --capabilities caps.json --json; echo; env -u PYTHONPATH /private/tmp/docs_r1/venv/bin/primordial run ledger.prm --entry persist --input-file input.json --store /private/tmp/docs_r1/durable/ledger.sqlite --run-id ledger-3 --json
```

```text
{"status": "paused", "run_id": "ledger-2", "result": null, "semantics": "primordial-general-1"}

{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PERMISSION", "message": "Host has not granted: outbox.write, store.read, store.write", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ledger.prm", "span": null}}
exit=1
```

### Check: does the installed wheel contain the examples/apps the README commands reference from 'any directory'?

cwd: /private/tmp/docs_r1

```sh
$ unzip -l src/language/dist/primordial_language-0.1.0-py3-none-any.whl | grep -E "examples|apps/|design/|\.md$" | head; echo; unzip -l src/language/dist/primordial_language-0.1.0-py3-none-any.whl | tail -1; ls /private/tmp/docs_r1/venv/lib/python3.11/site-packages/primordial/ | head -40
```

```text

   672028                     76 files
__init__.py
__main__.py
__pycache__
bytecode.py
capabilities.py
concurrency.py
contract_cli.py
contracts.py
diagnostics.py
distribution_cli.py
editor_cli.py
formatter.py
frontend.py
general
general_ir.py
general_runtime.py
interop.py
interop_broker.py
interop_cli.py
lockfile.py
lsp.py
mailbox.py
migration.py
migration_cli.py
native_backend.py
native_src
notice_resources
notices.py
packaging.py
proof_resources
providers.py
runtime.py
runtime_cli.py
trace.py
trace_cli.py
exit=0
```
