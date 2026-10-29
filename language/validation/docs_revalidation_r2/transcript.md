# VAL-F-DOCS revalidation r2: transcript

Fresh-context first-use trial after `reports/docs_repair_3.md`, 2026-10-27. Every command below was
run by the tester in this session from `/private/tmp/docs_r2/reval_r2` (the work directory) unless
the command changes directory; `PYTHONPATH` was unset for every command (`env -u PYTHONPATH`).
`$P` or the literal venv path `/private/tmp/docs_r2/reval_r2/venv/bin/primordial` is the installed
CLI (0.1.0). Labels in brackets are the ones the report cites. Output longer than needed was cut
with `cut`/`head` as shown in the command. The documents were an `rsync` copy of the working
tree's `language/` (minus `reports/`, `validation/`, `design/`, `out/`, `REMEMBRANCE.md`,
`VALIDATION.md`, `plan.md`, `research.md`, `live-trials/`) at
`/private/tmp/docs_r2/reval_r2/language/`, taken at the start of the session.

Probes whose command text was malformed by the tester's own shell quoting (W1's indexer field
extraction, C2's `--inputs` quoting, V2's wrong relative path, the no-op `sed` corruption in 6d
and L1 corrupt1) are kept as they ran; each was redone (W4, C3, V2b, L2) and the redo is what
the report cites.

# VAL-F-DOCS revalidation r2 raw transcript (2026-10-27T08:44Z)

### [1a] $ cd language && ~/.local/bin/python3.11 --version && ~/.local/bin/python3.11 -c "import setuptools; print(setuptools.__version__)" && ~/.local/bin/python3.11 -c "from setuptools import build_meta; build_meta.build_wheel(\"dist\")" 2>&1 | tail -20 && ls dist
```
Python 3.11.17
84.0.0
adding 'primordial/notice_resources/rust-std-1.99.1/COPYRIGHT'
adding 'primordial/notice_resources/rust-std-1.99.1/LICENSE-APACHE'
adding 'primordial/notice_resources/rust-std-1.99.1/LICENSE-MIT'
adding 'primordial/notice_resources/rust-std-1.99.1/SOURCE.json'
adding 'primordial/notice_resources/system-configuration-0.5.1/LICENSE-APACHE'
adding 'primordial/notice_resources/system-configuration-0.5.1/LICENSE-MIT'
adding 'primordial/notice_resources/system-configuration-0.5.1/SOURCE.json'
adding 'primordial/notice_resources/system-configuration-sys-0.5.0/LICENSE-APACHE'
adding 'primordial/notice_resources/system-configuration-sys-0.5.0/LICENSE-MIT'
adding 'primordial/notice_resources/system-configuration-sys-0.5.0/SOURCE.json'
adding 'primordial/proof_resources/ContractModel.lean'
adding 'primordial/proof_resources/__init__.py'
adding 'primordial_language-0.1.0.dist-info/licenses/LICENSE'
adding 'primordial_language-0.1.0.dist-info/licenses/NOTICE'
adding 'primordial_language-0.1.0.dist-info/METADATA'
adding 'primordial_language-0.1.0.dist-info/WHEEL'
adding 'primordial_language-0.1.0.dist-info/entry_points.txt'
adding 'primordial_language-0.1.0.dist-info/top_level.txt'
adding 'primordial_language-0.1.0.dist-info/RECORD'
removing build/bdist.macosx-11.0-arm64/wheel
primordial_language-0.1.0-py3-none-any.whl
exit=0
```

### [1b] $ cd language && ~/.local/bin/python3.11 -c "from setuptools import build_meta; build_meta.build_wheel(\"dist2\")" 2>&1 | grep -iE "warning|absent|ignored" | sort -u; ~/.local/bin/python3.11 -c "from setuptools import build_meta; build_meta.build_sdist(\"dist\")" >/dev/null 2>&1; ls dist; unzip -l dist/primordial_language-*.whl | grep -c native_src; unzip -l dist/primordial_language-*.whl | grep -cE "design/|proofs/"; tar tzf dist/*.tar.gz | grep -cE "design/|proofs/"; tar tzf dist/*.tar.gz | grep -E "README|SPEC|apps/|examples/" | head -20
```
        # Package would be ignored #
        but it is absent from setuptools' `packages` configuration.
~/.local/share/uv/python/cpython-3.11.17-macos-aarch64-none/lib/python3.11/site-packages/setuptools/command/build_py.py:215: _Warning: Package 'primordial.native_src' is absent from the `packages` configuration.
~/.local/share/uv/python/cpython-3.11.17-macos-aarch64-none/lib/python3.11/site-packages/setuptools/command/build_py.py:215: _Warning: Package 'primordial.native_src.src' is absent from the `packages` configuration.
~/.local/share/uv/python/cpython-3.11.17-macos-aarch64-none/lib/python3.11/site-packages/setuptools/command/build_py.py:215: _Warning: Package 'primordial.native_src.src.bin' is absent from the `packages` configuration.
~/.local/share/uv/python/cpython-3.11.17-macos-aarch64-none/lib/python3.11/site-packages/setuptools/command/build_py.py:215: _Warning: Package 'primordial.notice_resources' is absent from the `packages` configuration.
warning: build_py: byte-compiling is disabled, skipping.
warning: install_lib: byte-compiling is disabled, skipping.
warning: no previously-included files matching '*.pyc' found anywhere in distribution
warning: no previously-included files matching '*.pyo' found anywhere in distribution
warning: no previously-included files matching '*.sqlite' found anywhere in distribution
warning: no previously-included files matching '*.sqlite-shm' found anywhere in distribution
warning: no previously-included files matching '*.sqlite-wal' found anywhere in distribution
warning: no previously-included files matching '.DS_Store' found anywhere in distribution
warning: no previously-included files matching '__pycache__/*' found anywhere in distribution
primordial_language-0.1.0-py3-none-any.whl
primordial_language-0.1.0.tar.gz
23
0
0
primordial_language-0.1.0/README.md
primordial_language-0.1.0/SPEC-v1.md
primordial_language-0.1.0/SPEC.md
primordial_language-0.1.0/apps/
primordial_language-0.1.0/apps/README.md
primordial_language-0.1.0/apps/apputil.prm
primordial_language-0.1.0/apps/benchmark-smoke.json
primordial_language-0.1.0/apps/fixtures/
primordial_language-0.1.0/apps/fixtures/capabilities.json
primordial_language-0.1.0/apps/fixtures/enqueue.json
primordial_language-0.1.0/apps/fixtures/index.json
primordial_language-0.1.0/apps/fixtures/inventory-add.json
primordial_language-0.1.0/apps/fixtures/inventory-read.json
primordial_language-0.1.0/apps/fixtures/inventory-reserve.json
primordial_language-0.1.0/apps/fixtures/worker.json
primordial_language-0.1.0/apps/indexer.prm
primordial_language-0.1.0/apps/inventory.prm
primordial_language-0.1.0/apps/worker.prm
primordial_language-0.1.0/examples/
primordial_language-0.1.0/examples/general/
exit=0
```

### [1c] $ ~/.local/bin/python3.11 -m venv /private/tmp/docs_r2/reval_r2/venv && /private/tmp/docs_r2/reval_r2/venv/bin/pip install --no-index --no-deps language/dist/primordial_language-*.whl 2>&1 | tail -3 && cd /private/tmp && /private/tmp/docs_r2/reval_r2/venv/bin/primordial --version && echo PYTHONPATH=[$PYTHONPATH] && /private/tmp/docs_r2/reval_r2/venv/bin/primordial --help
```
Processing ./language/dist/primordial_language-0.1.0-py3-none-any.whl
Installing collected packages: primordial-language
Successfully installed primordial-language-0.1.0
0.1.0
zsh:1: no matches found: PYTHONPATH=[]
exit=1
```

### [1d] $ cd /private/tmp && echo "PYTHONPATH=<$PYTHONPATH>" && /private/tmp/docs_r2/reval_r2/venv/bin/primordial --help
```
PYTHONPATH=<>
usage: primordial [-h] [--version]
                  {check,run,inspect,compile,verify,lock,runtime-inspect,reconcile,fmt,lsp,contract,notices,package,package-compare,store-info,migrate,trace}
                  ...

Primordial — typed programs and durable agent workflows

positional arguments:
  {check,run,inspect,compile,verify,lock,runtime-inspect,reconcile,fmt,lsp,contract,notices,package,package-compare,store-info,migrate,trace}
    check               Parse, resolve imports and type-check a v0.1 workflow
                        or general program
    run                 Evaluate a program: pure without --store, durable with
                        --store, --run-id and grants
    inspect             Step-by-step dump of one v0.1 (schema-1) run
    compile             v0.1 workflow to checked IR (.pir); general program to
                        a native executable
    verify              Independently re-check a .pir file or general IR saved
                        with compile --emit-ir
    lock                Write primordial.lock for the module closure of a
                        general program
    runtime-inspect     Dump one general (schema-2) run: identity, journal,
                        outbox, uncertain intents
    reconcile           Record the receipt of an intent whose outcome is
                        uncertain; nothing is retried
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

### [1e] $ cd /private/tmp && for s in check run inspect compile verify lock runtime-inspect reconcile fmt lsp contract notices package package-compare store-info migrate trace; do /private/tmp/docs_r2/reval_r2/venv/bin/primordial $s --help >/dev/null 2>&1 && echo "$s --help ok" || echo "$s --help FAILED rc=$?"; done
```
check --help ok
run --help ok
inspect --help ok
compile --help ok
verify --help ok
lock --help ok
runtime-inspect --help ok
reconcile --help ok
fmt --help ok
lsp --help ok
contract --help ok
notices --help ok
package --help ok
package-compare --help ok
store-info --help ok
migrate --help ok
trace --help ok
exit=0
```

### [2-sources] app/shelf.prm, app/library.prm, app/events.json
```
module shelf;

record Book { title: Text, copies: I64 }

fn available(book: Book) -> Bool {
  return book.copies > 0;
}

fn describe(book: Book) -> Text {
  return text_concat(text_concat(book.title, " x"), i64_text(book.copies));
}
---
module library;
import shelf;

union Event { Borrow(Text, I64), Return(Text), Audit() }

fn apply(copies: I64, event: Event) -> I64 {
  return match event {
    Borrow(who, count) => copies - count,
    Return(who) => copies + 1,
    Audit() => copies
  };
}

fn fold(copies: I64, events: List<Event>) -> I64 {
  return match events {
    [] => copies,
    [head, ..tail] => fold(apply(copies, head), tail)
  };
}

fn status(copies: I64) -> Text {
  return if copies < 0 {
    return "overdrawn";
  } else {
    return "ok";
  };
}

fn report(book: shelf::Book, events: List<Event>) -> Text {
  let left: I64 = fold(book.copies, events);
  let summary: shelf::Book = shelf::Book { title: book.title, copies: left };
  return text_concat(text_concat(shelf::describe(summary), " "), status(left));
}

task main(book: shelf::Book, events: List<Event>) -> Text effects [] {
  return report(book, events);
}

task persist(book: shelf::Book, events: List<Event>) -> Receipt effects [store.read, store.write, outbox.write] {
  let evidence: Artifact<Text> = remember(report(book, events));
  let paused: Unit = checkpoint();
  return publish(evidence);
}
---
{"book": {"$type": "shelf::Book", "fields": {"title": "Dune", "copies": 3}},
 "events": [
  {"$type": "library::Event", "tag": "Borrow", "values": ["ann", 2]},
  {"$type": "library::Event", "tag": "Audit", "values": []},
  {"$type": "library::Event", "tag": "Return", "values": ["bob"]},
  {"$type": "library::Event", "tag": "Borrow", "values": ["cy", 3]}
 ]}
```

### [2a] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial check app/library.prm --json
```
{"status": "checked", "module": "library", "semantics": "primordial-general-1", "closure_hash": "8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3", "functions": ["library::apply", "library::fold", "library::main", "library::persist", "library::report", "library::status", "shelf::available", "shelf::describe"], "modules": ["library", "shelf"]}
exit=0
```

### [2b] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --input-file app/events.json --json
```
{"status": "complete", "value": "Dune x-1 overdrawn", "semantics": "primordial-general-1", "closure_hash": "8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3"}
exit=0
```

### [2c] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial fmt app/library.prm --check --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial fmt app/shelf.prm --check --json
```
{"status": "formatted", "changed": false, "source": "module library;\nimport shelf;\n\nunion Event { Borrow(Text, I64), Return(Text), Audit() }\n\nfn apply(copies: I64, event: Event) -> I64 {\n  return match event {\n    Borrow(who, count) => copies - count,\n    Return(who) => copies + 1,\n    Audit() => copies\n  };\n}\n\nfn fold(copies: I64, events: List<Event>) -> I64 {\n  return match events {\n    [] => copies,\n    [head, ..tail] => fold(apply(copies, head), tail)\n  };\n}\n\nfn status(copies: I64) -> Text {\n  return if copies < 0 {\n    return \"overdrawn\";\n  } else {\n    return \"ok\";\n  };\n}\n\nfn report(book: shelf::Book, events: List<Event>) -> Text {\n  let left: I64 = fold(book.copies, events);\n  let summary: shelf::Book = shelf::Book { title: book.title, copies: left };\n  return text_concat(text_concat(shelf::describe(summary), \" \"), status(left));\n}\n\ntask main(book: shelf::Book, events: List<Event>) -> Text effects [] {\n  return report(book, events);\n}\n\ntask persist(book: shelf::Book, events: List<Event>) -> Receipt effects [store.read, store.write, outbox.write] {\n  let evidence: Artifact<Text> = remember(report(book, events));\n  let paused: Unit = checkpoint();\n  return publish(evidence);\n}\n"}
{"status": "formatted", "changed": false, "source": "module shelf;\n\nrecord Book { title: Text, copies: I64 }\n\nfn available(book: Book) -> Bool {\n  return book.copies > 0;\n}\n\nfn describe(book: Book) -> Text {\n  return text_concat(text_concat(book.title, \" x\"), i64_text(book.copies));\n}\n"}
exit=0
```

### [3a] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial check app_broken/library.prm --json
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_TYPE", "message": "Expected Text, received I64", "severity": "error", "line": 8, "column": 34, "module": "library", "source": "/private/tmp/docs_r2/reval_r2/app_broken/library.prm", "span": {"start": {"line": 8, "column": 34, "offset": 190}, "end": {"line": 8, "column": 35, "offset": 191}}}}
exit=1
```

### [3b] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial check app_broken/library.prm --json
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_EXHAUSTIVE", "message": "Missing cases: Err", "severity": "error", "line": 8, "column": 27, "module": "library", "source": "/private/tmp/docs_r2/reval_r2/app_broken/library.prm", "span": {"start": {"line": 8, "column": 27, "offset": 183}, "end": {"line": 8, "column": 32, "offset": 188}}}}
exit=1
```

### [3c] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial check app_broken/library.prm --json && /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app_broken/library.prm --input-file app_broken/events.json --json && /private/tmp/docs_r2/reval_r2/venv/bin/primordial fmt app_broken/library.prm --check --json | cut -c1-80
```
{"status": "checked", "module": "library", "semantics": "primordial-general-1", "closure_hash": "9a3281c3ecc7c3b561d8161b17d68538b9fe869905cc31165a610e50195ff70d", "functions": ["library::apply", "library::fold", "library::main", "library::persist", "library::report", "library::status", "shelf::available", "shelf::describe"], "modules": ["library", "shelf"]}
{"status": "complete", "value": "Dune x-1 overdrawn", "semantics": "primordial-general-1", "closure_hash": "9a3281c3ecc7c3b561d8161b17d68538b9fe869905cc31165a610e50195ff70d"}
{"status": "formatted", "changed": false, "source": "module library;\nimport she
exit=0
```

### [4a] $ export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target; time /private/tmp/docs_r2/reval_r2/venv/bin/primordial compile app/library.prm --output library-native --json
```
{"status": "compiled", "output": "library-native", "format": "primordial-ir-1", "closure_hash": "8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3", "semantics": "primordial-general-1", "backend": "rust-aot-erased-1", "binary_sha256": "d53030790569aa44add125a7d27bdfe07c3e455ceadd594c97ccbb138e5ca5c1", "ir_sha256": "166e9f614fd76640d946284f611bc2b1e94689163004c2ec3f63b04043567ee8", "generated_source_sha256": "fac2f372c26b72283e77f751da7a3d53610ad5bd181a914a9fe14427594364f6", "runtime_sources_sha256": "5f04b06c3f0266197720b5c5eb2db7f08c9282aecd7a9fd9848549fdef2565a9", "path_remap": {"/private/tmp/docs_r2/reval_r2/venv/lib/python3.11/site-packages/primordial/native_src": "/primordial-build/native_src", "/private/tmp/primordial-native-readiness/target/program-build": "/primordial-build/program", "~/.cargo/registry/src": "/primordial-build/registry"}, "rustflags_channel": "CARGO_ENCODED_RUSTFLAGS", "cleared_environment": [], "release_profile": {"opt-level": 3, "debug": 0, "split-debuginfo": "off", "strip": "debuginfo", "debug-assertions": false, "overflow-checks": false, "lto": false, "panic": "unwind", "incremental": false, "codegen-units": 16, "rpath": false}, "notices": {"path": "library-native.notices", "status": "complete", "sha256": "52f19d9ee9c3b379440eab9b8e8e5be20a1e4614f6fe4e301f0af261109e784e", "packages": 116, "unresolved": 0}, "toolchain": "rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)"}
/private/tmp/docs_r2/reval_r2/venv/bin/primordial compile app/library.prm     91.19s user 8.41s system 408% cpu 24.385 total
exit=0
```

### [4b] $ env -i PATH=/nonexistent ./library-native --inputs "$(cat app/events.json)"; echo rc=$?; env -i ./library-native --input-file app/events.json --json; echo rc=$?; env -i ./library-native --help; echo rc=$?; env -i ./library-native; echo rc=$?; env -i ./library-native --root app --input-file app/events.json; echo rc=$?; env -i ./library-native --input-file app/events.json --timing --fuel 100000 --depth-limit 64 2>timing.err; echo rc=$?; cat timing.err; env -i ./library-native --entry status --inputs '{"copies":-4}'; echo rc=$?; ls library-native.notices | head -3; ls library-native.notices | wc -l
```
{"closure_hash":"8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3","semantics":"primordial-general-1","status":"complete","value":"Dune x-1 overdrawn"}
rc=0
{"closure_hash":"8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3","semantics":"primordial-general-1","status":"complete","value":"Dune x-1 overdrawn"}
rc=0
{"diagnostic":{"code":"E_ARGUMENT","column":0,"line":0,"message":"Unknown or incomplete option --help","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
rc=1
{"diagnostic":{"code":"E_INPUT","column":1,"line":35,"message":"Input object must match entry parameter names exactly","module":"library","schema":"primordial-diagnostic-1","severity":"error","source":"primordial-source://8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3/library.prm","span":{"end":{"column":5,"line":35,"offset":803},"start":{"column":1,"line":35,"offset":799}}},"status":"error"}
rc=1
{"diagnostic":{"code":"E_ARGUMENT","column":0,"line":0,"message":"Unknown or incomplete option --root","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
rc=1
{"closure_hash":"8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3","semantics":"primordial-general-1","status":"complete","value":"Dune x-1 overdrawn"}
rc=0
{"timing":{"kernel_cpu_seconds":0.00007699999999999981,"kernel_wall_seconds":0.000074542,"schema":"primordial-timing-1","startup_cpu_seconds":0.007462}}
{"closure_hash":"8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3","semantics":"primordial-general-1","status":"complete","value":"overdrawn"}
rc=0
LICENSE
NOTICE
THIRD-PARTY-NOTICES.md
     121
exit=0
```

### [4c] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial lock app/library.prm --json; cat app/primordial.lock | head -c 600; echo; /private/tmp/docs_r2/reval_r2/venv/bin/primordial lock app/library.prm --json
```
{"status": "created", "lockfile": "app/primordial.lock", "lock_hash": "ab33961fed1c3eeaa651b95272dcc3c369484e31525b9823d484db953cae139b", "closure_hash": "8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3", "modules": ["library", "shelf"], "added": ["library", "shelf"], "removed": [], "changed": []}
{"closure_hash":"8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3","entry":"library","entry_path":"library.prm","lock_hash":"ab33961fed1c3eeaa651b95272dcc3c369484e31525b9823d484db953cae139b","modules":{"library":{"bytes":1148,"imports":["shelf"],"path":"library.prm","sha256":"0621fc1a94fe830c9b2f9b9543962df8c6c8f778fdbdf14be9cd767c2f07ad2d"},"shelf":{"bytes":233,"imports":[],"path":"shelf.prm","sha256":"af82d661d139d81a0a15a07845e09555bb3529caba1f8eeb057a2030e695f710"}},"schema":"primordial-lock-1","semantics":"primordial-general-1"}

{"status": "unchanged", "lockfile": "app/primordial.lock", "lock_hash": "ab33961fed1c3eeaa651b95272dcc3c369484e31525b9823d484db953cae139b", "closure_hash": "8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3", "modules": ["library", "shelf"]}
exit=0
```

### [4d] $ env -i ./library-native --entry persist --input-file app/events.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write; echo rc=$?; ls out/
```
{"diagnostic":{"code":"E_LOCK_REQUIRED","column":0,"line":0,"message":"A new durable run identity requires --lock with a verified lockfile; run native-1 does not exist in this store and nothing was created","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
rc=1
exit=0
```

### [4e] $ env -i ./library-native --entry persist --input-file app/events.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write --lock app/primordial.lock; echo rc=$?; ls out/
```
{"result":null,"run_id":"native-1","semantics":"primordial-general-1","status":"paused"}
rc=0
native.sqlite
exit=0
```

### [4f] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write --json; echo rc=$?
```
{"status": "complete", "run_id": "native-1", "result": {"$opaque": "Receipt", "id": "a173058fe86d55156f4ce3319bf150aaa0a09da78ca14554d596a9993e6251a5"}, "semantics": "primordial-general-1"}
rc=0
exit=0
```

### [4g] $ env -i ./library-native --entry persist --input-file app/events.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write; echo rc=$?
```
{"result":{"$opaque":"Receipt","id":"a173058fe86d55156f4ce3319bf150aaa0a09da78ca14554d596a9993e6251a5"},"run_id":"native-1","semantics":"primordial-general-1","status":"complete"}
rc=0
exit=0
```

### [4h] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial lock app_broken/library.prm --json | cut -c1-120; env -i ./library-native --entry persist --input-file app/events.json --store out/native.sqlite --run-id native-2 --allow store.read,store.write,outbox.write --lock app_broken/primordial.lock; echo rc=$?; env -i ./library-native --entry persist --input-file app/events.json --store out/native.sqlite --run-id native-2 --allow store.read,store.write,outbox.write --lock app/nonexistent.lock; echo rc=$?; env -i ./library-native --entry persist --input-file app/events.json --store out/native.sqlite --run-id native-2 --lock app/primordial.lock; echo rc=$?; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/native.sqlite --run-id native-2 --lock app/primordial.lock --json; echo rc=$?
```
{"status": "created", "lockfile": "app_broken/primordial.lock", "lock_hash": "71db747f1a82f2c1ab20a814b59279da9b72fce7da
{"diagnostic":{"code":"E_LOCK_MISMATCH","column":0,"line":0,"message":"Closure hash differs from lock","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
rc=1
{"diagnostic":{"code":"E_LOCK_MISSING","column":0,"line":0,"message":"Lockfile cannot be read: No such file or directory (os error 2)","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
rc=1
{"diagnostic":{"code":"E_PERMISSION","column":0,"line":0,"message":"Host has not granted: outbox.write, store.read, store.write","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
rc=1
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PERMISSION", "message": "Host has not granted: outbox.write, store.read, store.write", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/library.prm", "span": null}}
rc=1
exit=0
```

### [4i] $ env -i ./library-native runtime-inspect --store out/native.sqlite --run-id native-1 | head -c 1500; echo; echo rc=$?
```
{"children":[],"events":[{"address":"entry:library::persist/library:1051:0","input_hash":"a3cd9a857231e02e886823a024602d4bda12fe955f71096265aea71baa22243f","op":"remember","result":"{\"$opaque\":\"Artifact<Text>\",\"id\":\"sha256:ced3eb66c1c80d355a53d05bebe2a2282dfd06909b0e98517364757df6fb7bf5\"}","run":"native-1"},{"address":"entry:library::persist/library:1104:0","input_hash":"4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945","op":"checkpoint","result":"null","run":"native-1"},{"address":"entry:library::persist/library:1127:0","input_hash":"b72b972fe23786198d2dbf7f865d33d1417f066351934810a2e5955d5e31afa1","op":"publish","result":"{\"$opaque\":\"Receipt\",\"id\":\"a173058fe86d55156f4ce3319bf150aaa0a09da78ca14554d596a9993e6251a5\"}","run":"native-1"}],"intents":[],"outbox":[{"address":"entry:library::persist/library:1127:0","artifact":"sha256:ced3eb66c1c80d355a53d05bebe2a2282dfd06909b0e98517364757df6fb7bf5","run":"native-1","text":"Dune x-1 overdrawn"}],"provider_receipts":[],"provider_uncertain":[],"reconciliations":[],"run":{"id":"native-1","identity":"{\"adapter\":\"extractive-stub-v1\",\"closure_hash\":\"8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3\",\"entry\":\"persist\",\"inputs\":{\"book\":{\"$type\":\"shelf::Book\",\"fields\":{\"copies\":3,\"title\":\"Dune\"}},\"events\":[{\"$type\":\"library::Event\",\"tag\":\"Borrow\",\"values\":[\"ann\",2]},{\"$type\":\"library::Event\",\"tag\":\"Audit\",\"values\":[]},{\"$type\":\"library::Event
rc=0
exit=0
```

### [6a] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial lock app_lock/library.prm --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check app_lock/library.prm --lock app_lock/primordial.lock --json | cut -c1-60; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app_lock/library.prm --input-file app_lock/events.json --lock app_lock/primordial.lock --json
```
{"status": "created", "lockfile": "app_lock/primordial.lock", "lock_hash": "ab33961fed1c3eeaa651b95272dcc3c369484e31525b9823d484db953cae139b", "closure_hash": "8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3", "modules": ["library", "shelf"], "added": ["library", "shelf"], "removed": [], "changed": []}
{"status": "checked", "module": "library", "semantics": "pri
{"status": "complete", "value": "Dune x-1 overdrawn", "semantics": "primordial-general-1", "closure_hash": "8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3"}
exit=0
```

### [6b] $ grep -n copies= app_lock/shelf.prm; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check app_lock/library.prm --lock app_lock/primordial.lock --json; echo rc=$?; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app_lock/library.prm --input-file app_lock/events.json --lock app_lock/primordial.lock --json; echo rc=$?; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app_lock/library.prm --entry persist --input-file app_lock/events.json --store out/lock.sqlite --run-id lock-1 --allow store.read,store.write,outbox.write --lock app_lock/primordial.lock --json; echo rc=$?; ls out/lock.sqlite 2>&1; PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target /private/tmp/docs_r2/reval_r2/venv/bin/primordial compile app_lock/library.prm --output lock-native --lock app_lock/primordial.lock --json; echo rc=$?; ls lock-native 2>&1
```
10:  return text_concat(text_concat(book.title, " copies="), i64_text(book.copies));
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module shelf has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/library.prm", "span": null}}
rc=1
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module shelf has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/library.prm", "span": null}}
rc=1
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module shelf has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/library.prm", "span": null}}
rc=1
ls: out/lock.sqlite: No such file or directory
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module shelf has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/library.prm", "span": null}}
rc=1
ls: lock-native: No such file or directory
exit=1
```

### [6c] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app_lock/library.prm --input-file app_lock/events.json --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial lock app_lock/library.prm --update --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check app_lock/library.prm --lock app_lock/primordial.lock --json | cut -c1-40
```
{"status": "complete", "value": "Dune copies=-1 overdrawn", "semantics": "primordial-general-1", "closure_hash": "f0f5f5bfcb18343b428d69f2daa224203f683ba809787cad39d6be7ad73114e3"}
{"status": "updated", "lockfile": "app_lock/primordial.lock", "lock_hash": "cc519333c6a834ec9accff46ae7624493126502733eef1c50a856def19d366e1", "closure_hash": "f0f5f5bfcb18343b428d69f2daa224203f683ba809787cad39d6be7ad73114e3", "modules": ["library", "shelf"], "added": [], "removed": [], "changed": ["shelf"]}
{"status": "checked", "module": "library
exit=0
```

### [6d] $ mv app_lock/shelf.prm app_lock/shelf_moved.prm; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check app_lock/library.prm --lock app_lock/primordial.lock --json; mv app_lock/shelf_moved.prm app_lock/shelf.prm; cp app/library.prm app_lock/other.prm; sed -i '' 's/module library;/module other;/' app_lock/other.prm; /private/tmp/docs_r2/reval_r2/venv/bin/primordial lock app_lock/other.prm --json; echo rc=$?; /private/tmp/docs_r2/reval_r2/venv/bin/primordial lock app_lock/other.prm --output app_lock/other.lock --json | cut -c1-100; cp app_lock/primordial.lock app_lock/corrupt.lock; sed -i '' 's/"closure_hash": "[0-9a-f]/"closure_hash": "f/' app_lock/corrupt.lock; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check app_lock/library.prm --lock app_lock/corrupt.lock --json; env -i ./library-native --entry persist --input-file app/events.json --store out/native.sqlite --run-id native-9 --allow store.read,store.write,outbox.write --lock app_lock/corrupt.lock; echo rc=$?; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run language/examples/remembrance.prm --store out/v01.sqlite --run-id r --allow store.read,store.write,model.call,outbox.write --lock app/primordial.lock --json
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISSING", "message": "Locked module shelf is missing at shelf.prm", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/library.prm", "span": null}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_EXISTS", "message": "Lockfile exists and differs; pass --update to replace it", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/other.prm", "span": null}}
rc=1
{"status": "created", "lockfile": "app_lock/other.lock", "lock_hash": "471df295f78bfc7846606f4f339b9
{"status": "checked", "module": "library", "semantics": "primordial-general-1", "closure_hash": "f0f5f5bfcb18343b428d69f2daa224203f683ba809787cad39d6be7ad73114e3", "functions": ["library::apply", "library::fold", "library::main", "library::persist", "library::report", "library::status", "shelf::available", "shelf::describe"], "modules": ["library", "shelf"]}
{"diagnostic":{"code":"E_LOCK_MISMATCH","column":0,"line":0,"message":"Closure hash differs from lock","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
rc=1
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_ARGUMENT", "message": "Lockfiles apply to general module programs, not v0.1 workflows", "severity": "error", "line": 0, "column": 0, "module": null, "source": "language/examples/remembrance.prm", "span": null}}
exit=1
```

### [A1] $ for f in ifstmt ifnoelse ifbare arity missing trailing; do echo "-- $f"; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check adv/$f.prm --json; done; echo '-- iflet'; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run adv/iflet.prm --inputs '{"n":-3}' --json; echo '-- ctor'; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run adv/ctor.prm --inputs '{"name":"milk"}' --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run adv/ctor.prm --entry read --inputs '{"name":"x"}' --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run adv/arity.prm --inputs '{"item":{"$type":"arity::Item","tag":"Note","values":["a",1]}}' --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run adv/ctor.prm --inputs '{"name":1}' --json
```
-- ifstmt
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PARSE", "message": "Expected 'return', found 'if'", "severity": "error", "line": 4, "column": 3, "module": "ifstmt", "source": "/private/tmp/docs_r2/reval_r2/adv/ifstmt.prm", "span": {"start": {"line": 4, "column": 3, "offset": 44}, "end": {"line": 4, "column": 5, "offset": 46}}}}
-- ifnoelse
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PARSE", "message": "Expected 'else', found ';'", "severity": "error", "line": 6, "column": 4, "module": "ifnoelse", "source": "/private/tmp/docs_r2/reval_r2/adv/ifnoelse.prm", "span": {"start": {"line": 6, "column": 4, "offset": 94}, "end": {"line": 6, "column": 5, "offset": 95}}}}
-- ifbare
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PARSE", "message": "Expected 'return', found '1'", "severity": "error", "line": 4, "column": 22, "module": "ifbare", "source": "/private/tmp/docs_r2/reval_r2/adv/ifbare.prm", "span": {"start": {"line": 4, "column": 22, "offset": 75}, "end": {"line": 4, "column": 23, "offset": 76}}}}
-- arity
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_ARITY", "message": "Pattern payload arity mismatch", "severity": "error", "line": 7, "column": 5, "module": "arity", "source": "/private/tmp/docs_r2/reval_r2/adv/arity.prm", "span": {"start": {"line": 7, "column": 5, "offset": 130}, "end": {"line": 7, "column": 12, "offset": 137}}}}
-- missing
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_DUPLICATE", "message": "Binding/declaration shadows builtin Missing", "severity": "error", "line": 3, "column": 1, "module": "missing", "source": "/private/tmp/docs_r2/reval_r2/adv/missing.prm", "span": {"start": {"line": 3, "column": 1, "offset": 17}, "end": {"line": 3, "column": 6, "offset": 22}}}}
-- trailing
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PARSE", "message": "Expected identifier", "severity": "error", "line": 3, "column": 40, "module": "trailing", "source": "/private/tmp/docs_r2/reval_r2/adv/trailing.prm", "span": {"start": {"line": 3, "column": 40, "offset": 57}, "end": {"line": 3, "column": 41, "offset": 58}}}}
-- iflet
{"status": "complete", "value": "negative", "semantics": "primordial-general-1", "closure_hash": "320ad06e575dc154fbd746edbbc999478f49511af2621e5d30460bc14c4d226c"}
-- ctor
{"status": "complete", "value": {"$type": "ctor::Item", "tag": "Product", "values": ["milk", 199]}, "semantics": "primordial-general-1", "closure_hash": "31c8c495cd3b85b65bb56e26b974b605d64c6903438c6181b6b7cacf38c7195b"}
{"status": "complete", "value": {"$type": "ctor::Item", "tag": "Read", "values": []}, "semantics": "primordial-general-1", "closure_hash": "31c8c495cd3b85b65bb56e26b974b605d64c6903438c6181b6b7cacf38c7195b"}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_ARITY", "message": "Pattern payload arity mismatch", "severity": "error", "line": 7, "column": 5, "module": "arity", "source": "/private/tmp/docs_r2/reval_r2/adv/arity.prm", "span": {"start": {"line": 7, "column": 5, "offset": 130}, "end": {"line": 7, "column": 12, "offset": 137}}}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_INPUT_TYPE", "message": "Runtime value does not match Text", "severity": "error", "line": 5, "column": 1, "module": "ctor", "source": "adv/ctor.prm", "span": {"start": {"line": 5, "column": 1, "offset": 69}, "end": {"line": 5, "column": 5, "offset": 73}}}}
exit=1
```

### [A2] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial check app/library.prm --root app/.. --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check app/library.prm --root app --json | cut -c1-40; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check app/library.prm --root /private/tmp --json | cut -c1-200; sed 's/import shelf;/import shelf2;/' app/library.prm > adv/badimport.prm; cp app/shelf.prm adv/shelf.prm; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check adv/badimport.prm --json; sed 's/module shelf;/module shelfx;/' app/shelf.prm > adv/shelf.prm; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check adv/badimport.prm --json | cut -c1-200; sed 's/import shelf2;/import shelf;/' adv/badimport.prm > adv/badimport2.prm; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check adv/badimport2.prm --json; rm adv/shelf.prm
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_IMPORT", "message": "Missing or escaping module", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/library.prm", "span": null}}
{"status": "checked", "module": "library
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_IMPORT", "message": "Missing or escaping module", "severity": "error", "line": 0, "column": 0, "module": null, "sourc
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_IMPORT", "message": "Missing or escaping module", "severity": "error", "line": 0, "column": 0, "module": null, "source": "adv/badimport.prm", "span": null}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_IMPORT", "message": "Missing or escaping module", "severity": "error", "line": 0, "column": 0, "module": null, "sourc
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_IMPORT", "message": "Expected module shelf, found shelfx", "severity": "error", "line": 0, "column": 0, "module": null, "source": "adv/badimport2.prm", "span": null}}
exit=0
```

### [A3] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --json; echo '{"grants":{"store.read":["other"],"store.write":["other"],"outbox.write":["default"]}}' > adv/caps.json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/perm.sqlite --run-id p1 --capabilities adv/caps.json --lock app/primordial.lock --json; ls out/perm.sqlite 2>&1; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/perm.sqlite --run-id p1 --allow store.read --lock app/primordial.lock --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/perm.sqlite --run-id p1 --allow store.read,network.send --lock app/primordial.lock --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/perm.sqlite --run-id p1 --allow store.read --capabilities adv/caps.json --lock app/primordial.lock --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store nodir/perm.sqlite --run-id p1 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_REQUIRED", "message": "remember requires a granted host runtime", "severity": "error", "line": 40, "column": 34, "module": "library", "source": "app/library.prm", "span": {"start": {"line": 40, "column": 34, "offset": 1051}, "end": {"line": 40, "column": 42, "offset": 1059}}}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PERMISSION", "message": "Host did not grant store.write on default", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/library.prm", "span": null}}
out/perm.sqlite
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PERMISSION", "message": "Host has not granted: outbox.write, store.write", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/library.prm", "span": null}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_GRANT_UNKNOWN", "message": "Unknown effect: network.send", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/library.prm", "span": null}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONFIG", "message": "Use either scoped capabilities or --allow, not both", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/library.prm", "span": null}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "[Errno 2] No such file or directory: 'nodir/perm.sqlite'", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/library.prm", "span": null}}
exit=1
```

### [5a] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/library.sqlite --run-id lib-1 --allow store.read,store.write,outbox.write --json; echo rc=$?; ls out/library.sqlite 2>&1
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_REQUIRED", "message": "A new durable run identity requires --lock with a verified lockfile; run lib-1 does not exist in this store and nothing was created", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/library.prm", "span": null}}
rc=1
ls: out/library.sqlite: No such file or directory
exit=1
```

### [5b] $ for i in 1 2; do /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/library.sqlite --run-id lib-1 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json; echo rc=$?; done; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/library.sqlite --run-id lib-1 --allow store.read,store.write,outbox.write --json; echo rc=$?
```
{"status": "paused", "run_id": "lib-1", "result": null, "semantics": "primordial-general-1"}
rc=0
{"status": "complete", "run_id": "lib-1", "result": {"$opaque": "Receipt", "id": "ecb9d579e8400495c9a23ce491687bf48b74ebb16f376a5557b589b9d296d060"}, "semantics": "primordial-general-1"}
rc=0
{"status": "complete", "run_id": "lib-1", "result": {"$opaque": "Receipt", "id": "ecb9d579e8400495c9a23ce491687bf48b74ebb16f376a5557b589b9d296d060"}, "semantics": "primordial-general-1"}
rc=0
exit=0
```

### [5c] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --inputs '{"book":{"$type":"shelf::Book","fields":{"title":"Dune","copies":9}},"events":[]}' --store out/library.sqlite --run-id lib-1 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry main --input-file app/events.json --store out/library.sqlite --run-id lib-1 --allow store.read,store.write,outbox.write --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/library.sqlite --run-id lib-2 --allow store.read,store.write,outbox.write --json
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_RUN_MISMATCH", "message": "Run source/modules/inputs/entry/semantics/adapter differ", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/library.prm", "span": null}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_RUN_MISMATCH", "message": "Run source/modules/inputs/entry/semantics/adapter differ", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/library.prm", "span": null}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_REQUIRED", "message": "A new durable run identity requires --lock with a verified lockfile; run lib-2 does not exist in this store and nothing was created", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/library.prm", "span": null}}
exit=1
```

### [5d] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial runtime-inspect --store out/library.sqlite --run-id lib-1 | head -40; echo ...; /private/tmp/docs_r2/reval_r2/venv/bin/primordial inspect --store out/library.sqlite --run-id lib-1 --json; echo rc=$?
```
{
  "run": {
    "id": "lib-1",
    "identity": "{\"adapter\":\"extractive-stub-v1\",\"closure_hash\":\"8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3\",\"entry\":\"persist\",\"inputs\":{\"book\":{\"$type\":\"shelf::Book\",\"fields\":{\"copies\":3,\"title\":\"Dune\"}},\"events\":[{\"$type\":\"library::Event\",\"tag\":\"Borrow\",\"values\":[\"ann\",2]},{\"$type\":\"library::Event\",\"tag\":\"Audit\",\"values\":[]},{\"$type\":\"library::Event\",\"tag\":\"Return\",\"values\":[\"bob\"]},{\"$type\":\"library::Event\",\"tag\":\"Borrow\",\"values\":[\"cy\",3]}]},\"semantics\":\"primordial-general-1\"}",
    "result": "{\"$opaque\":\"Receipt\",\"id\":\"ecb9d579e8400495c9a23ce491687bf48b74ebb16f376a5557b589b9d296d060\"}"
  },
  "events": [
    {
      "run": "lib-1",
      "address": "entry:library::persist/library:1051:0",
      "op": "remember",
      "input_hash": "a3cd9a857231e02e886823a024602d4bda12fe955f71096265aea71baa22243f",
      "result": "{\"$opaque\":\"Artifact<Text>\",\"id\":\"sha256:ced3eb66c1c80d355a53d05bebe2a2282dfd06909b0e98517364757df6fb7bf5\"}"
    },
    {
      "run": "lib-1",
      "address": "entry:library::persist/library:1104:0",
      "op": "checkpoint",
      "input_hash": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
      "result": "null"
    },
    {
      "run": "lib-1",
      "address": "entry:library::persist/library:1127:0",
      "op": "publish",
      "input_hash": "b72b972fe23786198d2dbf7f865d33d1417f066351934810a2e5955d5e31afa1",
      "result": "{\"$opaque\":\"Receipt\",\"id\":\"ecb9d579e8400495c9a23ce491687bf48b74ebb16f376a5557b589b9d296d060\"}"
    }
  ],
  "intents": [],
  "provider_receipts": [],
  "reconciliations": [],
  "outbox": [
    {
      "run": "lib-1",
      "address": "entry:library::persist/library:1127:0",
      "artifact": "sha256:ced3eb66c1c80d355a53d05bebe2a2282dfd06909b0e98517364757df6fb7bf5",
      "text": "Dune x-1 overdrawn"
    }
  ],
...
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_STORE_SCHEMA", "message": "Store schema is not Primordial Core v1", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
rc=1
exit=0
```

### [5e] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial trace --store out/library.sqlite --run-id lib-1; echo rc=$?; echo ----source; /private/tmp/docs_r2/reval_r2/venv/bin/primordial trace --store out/library.sqlite --run-id lib-1 --source app/library.prm; echo ----mismatch; /private/tmp/docs_r2/reval_r2/venv/bin/primordial trace --store out/library.sqlite --run-id lib-1 --source app_broken/library.prm | head -8; echo ----bodies-json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial trace --store out/library.sqlite --run-id lib-1 --show-bodies --show-receipts --json | head -c 1800; echo
```
run lib-1  store out/library.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 dbefe63b6b40156c…)
status: complete (value) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=8a2c423e1243581c…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['book', 'events'] sha256=d3ac548aeef57e5d…
result: Receipt ecb9d579e8400495c9a23ce491687bf48b74ebb16f376a5557b589b9d296d060
calls (3 journaled, 0 uncertain):
    0  remember         entry:library::persist/library:1051:0  in=a3cd9a857231…  -> Artifact<Text> sha256:ced3eb66c1c80d355a53d05bebe2a2282dfd06909b0e98517364757df6fb7bf5
    1  checkpoint       entry:library::persist/library:1104:0  in=4f53cda18c2b…  -> Unit
    2  publish          entry:library::persist/library:1127:0  in=b72b972fe237…  -> Receipt ecb9d579e8400495c9a23ce491687bf48b74ebb16f376a5557b589b9d296d060
artifacts (1 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
  sha256:ced3eb66c1c80d355a53d05bebe2a2282dfd06909b0e98517364757df6fb7bf5  integrity=ok  bytes=18  sources=0
outbox (1):
  entry:library::persist/library:1127:0  artifact=sha256:ced3eb66c1c80d355a53d05bebe2a2282dfd06909b0e98517364757df6fb7bf5  bytes=18  sha256=18f9731259308dfa…
children (0):
provider receipts (0; environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)):
source: not provided (pass --source FILE [--root R] to map addresses)
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote no row.
rc=0
----source
run lib-1  store out/library.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 dbefe63b6b40156c…)
status: complete (value) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=8a2c423e1243581c…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['book', 'events'] sha256=d3ac548aeef57e5d…
result: Receipt ecb9d579e8400495c9a23ce491687bf48b74ebb16f376a5557b589b9d296d060
calls (3 journaled, 0 uncertain):
    0  remember         entry:library::persist/library:1051:0  in=a3cd9a857231…  -> Artifact<Text> sha256:ced3eb66c1c80d355a53d05bebe2a2282dfd06909b0e98517364757df6fb7bf5
        library:40:34  let evidence: Artifact<Text> = remember(report(book, events));
    1  checkpoint       entry:library::persist/library:1104:0  in=4f53cda18c2b…  -> Unit
        library:41:22  let paused: Unit = checkpoint();
    2  publish          entry:library::persist/library:1127:0  in=b72b972fe237…  -> Receipt ecb9d579e8400495c9a23ce491687bf48b74ebb16f376a5557b589b9d296d060
        library:42:10  return publish(evidence);
artifacts (1 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
  sha256:ced3eb66c1c80d355a53d05bebe2a2282dfd06909b0e98517364757df6fb7bf5  integrity=ok  bytes=18  sources=0
outbox (1):
  entry:library::persist/library:1127:0  artifact=sha256:ced3eb66c1c80d355a53d05bebe2a2282dfd06909b0e98517364757df6fb7bf5  bytes=18  sha256=18f9731259308dfa…
children (0):
provider receipts (0; environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)):
source: matched 8a2c423e1243581c…
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote no row.
----mismatch
run lib-1  store out/library.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 dbefe63b6b40156c…)
status: complete (value) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=8a2c423e1243581c…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['book', 'events'] sha256=d3ac548aeef57e5d…
result: Receipt ecb9d579e8400495c9a23ce491687bf48b74ebb16f376a5557b589b9d296d060
calls (3 journaled, 0 uncertain):
    0  remember         entry:library::persist/library:1051:0  in=a3cd9a857231…  -> Artifact<Text> sha256:ced3eb66c1c80d355a53d05bebe2a2282dfd06909b0e98517364757df6fb7bf5
    1  checkpoint       entry:library::persist/library:1104:0  in=4f53cda18c2b…  -> Unit
----bodies-json
{"status": "complete", "status_reason": "g_runs.result is recorded", "outcome": "value", "run": {"id": "lib-1", "identity": {"semantics": "primordial-general-1", "closure_hash": "8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3", "entry": "persist", "adapter": "extractive-stub-v1", "inputs": {"keys": ["book", "events"], "sha256": "d3ac548aeef57e5d82469deeb952becf418638cf019105f2c94f9eba20053510", "value": {"book": {"$type": "shelf::Book", "fields": {"copies": 3, "title": "Dune"}}, "events": [{"$type": "library::Event", "tag": "Borrow", "values": ["ann", 2]}, {"$type": "library::Event", "tag": "Audit", "values": []}, {"$type": "library::Event", "tag": "Return", "values": ["bob"]}, {"$type": "library::Event", "tag": "Borrow", "values": ["cy", 3]}]}}}, "result": {"kind": "opaque", "type": "Receipt", "id": "ecb9d579e8400495c9a23ce491687bf48b74ebb16f376a5557b589b9d296d060"}}, "calls": [{"index": 0, "state": "complete", "op": "remember", "address": "entry:library::persist/library:1051:0", "input_hash": "a3cd9a857231e02e886823a024602d4bda12fe955f71096265aea71baa22243f", "result": {"kind": "opaque", "type": "Artifact<Text>", "id": "sha256:ced3eb66c1c80d355a53d05bebe2a2282dfd06909b0e98517364757df6fb7bf5"}}, {"index": 1, "state": "complete", "op": "checkpoint", "address": "entry:library::persist/library:1104:0", "input_hash": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945", "result": {"kind": "unit"}}, {"index": 2, "state": "complete", "op": "publish", "address": "entry:library::persist/library:1127:0", "input_hash": "b72b972fe23786198d2dbf7f865d33d1417f066351934810a2e5955d5e31afa1", "result": {"kind": "opaque", "type": "Receipt", "id": "ecb9d579e8400495c9a23ce491687bf48b74ebb16f376a5557b589b9d296d060"}}], "uncertain": [], "artifacts": [{"id": "
exit=0
```

### [5f] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/library.sqlite --run-id lib-3 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial trace --store out/library.sqlite --run-id lib-3 --source app/library.prm; /private/tmp/docs_r2/reval_r2/venv/bin/primordial trace --store out/library.sqlite --run-id nope --json; echo rc=$?; /private/tmp/docs_r2/reval_r2/venv/bin/primordial trace --store out/native.sqlite --run-id native-1 --source app/library.prm | head -12
```
{"status": "paused", "run_id": "lib-3", "result": null, "semantics": "primordial-general-1"}
run lib-3  store out/library.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 24bb296516bef216…)
status: paused — no result recorded and the last journaled call is a checkpoint; a resumed run that failed before its next call looks the same
identity: semantics=primordial-general-1  closure_hash=8a2c423e1243581c…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['book', 'events'] sha256=d3ac548aeef57e5d…
calls (2 journaled, 0 uncertain):
    0  remember         entry:library::persist/library:1051:0  in=a3cd9a857231…  -> Artifact<Text> sha256:ced3eb66c1c80d355a53d05bebe2a2282dfd06909b0e98517364757df6fb7bf5
        library:40:34  let evidence: Artifact<Text> = remember(report(book, events));
    1  checkpoint       entry:library::persist/library:1104:0  in=4f53cda18c2b…  -> Unit
        library:41:22  let paused: Unit = checkpoint();
artifacts (1 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
  sha256:ced3eb66c1c80d355a53d05bebe2a2282dfd06909b0e98517364757df6fb7bf5  integrity=ok  bytes=18  sources=0
outbox (0):
children (0):
provider receipts (0; environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)):
source: matched 8a2c423e1243581c…
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote no row.
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_RUN_MISSING", "message": "No general run nope", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
rc=1
run native-1  store out/native.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 0831bfda57e0ab62…)
status: complete (value) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=8a2c423e1243581c…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['book', 'events'] sha256=d3ac548aeef57e5d…
result: Receipt a173058fe86d55156f4ce3319bf150aaa0a09da78ca14554d596a9993e6251a5
calls (3 journaled, 0 uncertain):
    0  remember         entry:library::persist/library:1051:0  in=a3cd9a857231…  -> Artifact<Text> sha256:ced3eb66c1c80d355a53d05bebe2a2282dfd06909b0e98517364757df6fb7bf5
        library:40:34  let evidence: Artifact<Text> = remember(report(book, events));
    1  checkpoint       entry:library::persist/library:1104:0  in=4f53cda18c2b…  -> Unit
        library:41:22  let paused: Unit = checkpoint();
    2  publish          entry:library::persist/library:1127:0  in=b72b972fe237…  -> Receipt a173058fe86d55156f4ce3319bf150aaa0a09da78ca14554d596a9993e6251a5
        library:42:10  return publish(evidence);
exit=0
```

### [7a] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial store-info --store out/native.sqlite; echo rc=$?; /private/tmp/docs_r2/reval_r2/venv/bin/primordial store-info --store out/native.sqlite --json
```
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
  "logical_sha256": "53733cea26e7e067c86a1b4684179082be8c354e04c54087d7e421a299d949ca",
  "store": "out/native.sqlite",
  "file_sha256": "0831bfda57e0ab6288c3a720bb28ac8cf51bd10e4724f9ce664085f1eb0d90f4"
}
rc=0
{"user_version": 2, "tables": ["artifacts", "g_children", "g_events", "g_intents", "g_mailboxes", "g_messages", "g_outbox", "g_provider_receipts", "g_reconciliations", "g_runs", "g_state"], "rows": {"artifacts": 1, "g_children": 0, "g_events": 3, "g_intents": 0, "g_mailboxes": 0, "g_messages": 0, "g_outbox": 1, "g_provider_receipts": 0, "g_reconciliations": 0, "g_runs": 1, "g_state": 0}, "migrations": [], "declared": {}, "status": "known", "format": "primordial-general-2", "semantics": "primordial-general-1", "logical_sha256": "53733cea26e7e067c86a1b4684179082be8c354e04c54087d7e421a299d949ca", "store": "out/native.sqlite", "file_sha256": "0831bfda57e0ab6288c3a720bb28ac8cf51bd10e4724f9ce664085f1eb0d90f4"}
exit=0
```

### [7b] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial migrate --store out/native.sqlite --to meta-1; echo rc=$?; ls out/; /private/tmp/docs_r2/reval_r2/venv/bin/primordial store-info --store out/native.sqlite --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial migrate --store out/native.sqlite --to meta-1 --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial migrate --store out/native.sqlite --to meta-2 --json; echo rc=$?; /private/tmp/docs_r2/reval_r2/venv/bin/primordial migrate --store out/nope.sqlite --to meta-1 --json; ls out/ | grep nope; echo rc=$?
```
{
  "status": "migrated",
  "store": "out/native.sqlite",
  "migration": "meta-1",
  "format": "primordial-general-2",
  "semantics": "primordial-general-1",
  "user_version": 2,
  "pre_logical_sha256": "53733cea26e7e067c86a1b4684179082be8c354e04c54087d7e421a299d949ca",
  "post_logical_sha256": "14c7ffa792e09eb5e341940e15b0fa8d3162d6f554f5f45b48dd290f98d92489",
  "backup": "out/native.sqlite.pre-meta-1.bak",
  "backup_sha256": "82df3cdd38f58f7d1603b0c27ba99110f994061e421d387727711b40052b1425",
  "backup_status": "created",
  "migrations": [
    {
      "name": "meta-1",
      "format": "primordial-general-2",
      "pre_logical_sha256": "53733cea26e7e067c86a1b4684179082be8c354e04c54087d7e421a299d949ca",
      "backup": "out/native.sqlite.pre-meta-1.bak",
      "backup_sha256": "82df3cdd38f58f7d1603b0c27ba99110f994061e421d387727711b40052b1425",
      "tool_version": "0.1.0",
      "applied_at": "2026-10-27T08:48:48+00:00"
    }
  ]
}
rc=0
library.sqlite
native.sqlite
native.sqlite.pre-meta-1.bak
perm.sqlite
{"user_version": 2, "tables": ["artifacts", "g_children", "g_events", "g_intents", "g_mailboxes", "g_messages", "g_outbox", "g_provider_receipts", "g_reconciliations", "g_runs", "g_state", "store_meta", "store_migrations"], "rows": {"artifacts": 1, "g_children": 0, "g_events": 3, "g_intents": 0, "g_mailboxes": 0, "g_messages": 0, "g_outbox": 1, "g_provider_receipts": 0, "g_reconciliations": 0, "g_runs": 1, "g_state": 0, "store_meta": 4, "store_migrations": 1}, "migrations": [{"name": "meta-1", "format": "primordial-general-2", "pre_logical_sha256": "53733cea26e7e067c86a1b4684179082be8c354e04c54087d7e421a299d949ca", "backup": "out/native.sqlite.pre-meta-1.bak", "backup_sha256": "82df3cdd38f58f7d1603b0c27ba99110f994061e421d387727711b40052b1425", "tool_version": "0.1.0", "applied_at": "2026-10-27T08:48:48+00:00"}], "declared": {"schema": "2", "format": "primordial-general-2", "semantics": "primordial-general-1", "migrated_by": "0.1.0"}, "status": "known", "format": "primordial-general-2", "semantics": "primordial-general-1", "logical_sha256": "14c7ffa792e09eb5e341940e15b0fa8d3162d6f554f5f45b48dd290f98d92489", "store": "out/native.sqlite", "file_sha256": "be73d0cfc4ba72b0aa7e801f359a9af143501531bd2738b867844255b841039f"}
{"status": "unchanged", "store": "out/native.sqlite", "migration": "meta-1", "format": "primordial-general-2", "logical_sha256": "14c7ffa792e09eb5e341940e15b0fa8d3162d6f554f5f45b48dd290f98d92489", "migrations": [{"name": "meta-1", "format": "primordial-general-2", "pre_logical_sha256": "53733cea26e7e067c86a1b4684179082be8c354e04c54087d7e421a299d949ca", "backup": "out/native.sqlite.pre-meta-1.bak", "backup_sha256": "82df3cdd38f58f7d1603b0c27ba99110f994061e421d387727711b40052b1425", "tool_version": "0.1.0", "applied_at": "2026-10-27T08:48:48+00:00"}]}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_MIGRATION_UNKNOWN", "message": "Unknown migration meta-2; supported: meta-1", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
rc=1
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "Store does not exist: out/nope.sqlite", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
rc=1
exit=0
```

### [7c] $ env -i ./library-native --entry persist --input-file app/events.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial trace --store out/native.sqlite --run-id native-1 | head -5; /private/tmp/docs_r2/reval_r2/venv/bin/primordial store-info --store out/library.sqlite; /private/tmp/docs_r2/reval_r2/venv/bin/primordial migrate --store out/library.sqlite --to meta-1 --json | cut -c1-200
```
{"result":{"$opaque":"Receipt","id":"a173058fe86d55156f4ce3319bf150aaa0a09da78ca14554d596a9993e6251a5"},"run_id":"native-1","semantics":"primordial-general-1","status":"complete"}
{"status": "complete", "run_id": "native-1", "result": {"$opaque": "Receipt", "id": "a173058fe86d55156f4ce3319bf150aaa0a09da78ca14554d596a9993e6251a5"}, "semantics": "primordial-general-1"}
run native-1  store out/native.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 be73d0cfc4ba72b0…)
status: complete (value) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=8a2c423e1243581c…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['book', 'events'] sha256=d3ac548aeef57e5d…
result: Receipt a173058fe86d55156f4ce3319bf150aaa0a09da78ca14554d596a9993e6251a5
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
    "g_events": 5,
    "g_intents": 0,
    "g_mailboxes": 0,
    "g_messages": 0,
    "g_outbox": 1,
    "g_provider_receipts": 0,
    "g_reconciliations": 0,
    "g_runs": 2,
    "g_state": 0
  },
  "migrations": [],
  "declared": {},
  "status": "known",
  "format": "primordial-general-2",
  "semantics": "primordial-general-1",
  "logical_sha256": "496f61f3ed103b7344b666e4797372ac7424de1afd59e83cc9ed89fe9473302b",
  "store": "out/library.sqlite",
  "file_sha256": "24bb296516bef2166974fc3b3b362c3006ceb14cfb7934ec5dc68b3f810fa642"
}
{"status": "migrated", "store": "out/library.sqlite", "migration": "meta-1", "format": "primordial-general-2", "semantics": "primordial-general-1", "user_version": 2, "pre_logical_sha256": "496f61f3ed
exit=0
```

### [L1] $ head -c 200 app_lock/primordial.lock; echo; python3 -c "
import json;p='app_lock/primordial.lock';d=json.load(open(p));d['closure_hash']='f'+d['closure_hash'][1:];json.dump(d,open('app_lock/corrupt1.lock','w'),separators=(',',':'),sort_keys=True)
d=json.load(open(p));d['modules']['shelf']['sha256']='0'*64;json.dump(d,open('app_lock/corrupt2.lock','w'),separators=(',',':'),sort_keys=True)
d=json.load(open(p));d['lock_hash']='0'*64;json.dump(d,open('app_lock/corrupt3.lock','w'),separators=(',',':'),sort_keys=True)
d=json.load(open(p));d['modules']['shelf']['path']='../shelf.prm';json.dump(d,open('app_lock/corrupt4.lock','w'),separators=(',',':'),sort_keys=True)
d=json.load(open(p));d['schema']='primordial-lock-9';json.dump(d,open('app_lock/corrupt5.lock','w'),separators=(',',':'),sort_keys=True)
"; for i in 1 2 3 4 5; do echo "-- corrupt$i reference"; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check app_lock/library.prm --lock app_lock/corrupt$i.lock --json; echo "-- corrupt$i binary"; env -i ./library-native --entry persist --input-file app/events.json --store out/native.sqlite --run-id native-7 --allow store.read,store.write,outbox.write --lock app_lock/corrupt$i.lock; done; echo '-- missing lock path, reference'; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check app/library.prm --lock app/nonexistent.lock --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/library.sqlite --run-id lib-7 --allow store.read,store.write,outbox.write --lock app/nonexistent.lock --json; echo '-- missing lock path, binary'; env -i ./library-native --entry persist --input-file app/events.json --store out/native.sqlite --run-id native-7 --allow store.read,store.write,outbox.write --lock app/nonexistent.lock; echo; ls out | grep -c native-7
```
{"closure_hash":"f0f5f5bfcb18343b428d69f2daa224203f683ba809787cad39d6be7ad73114e3","entry":"library","entry_path":"library.prm","lock_hash":"cc519333c6a834ec9accff46ae7624493126502733eef1c50a856def19d
-- corrupt1 reference
{"status": "checked", "module": "library", "semantics": "primordial-general-1", "closure_hash": "f0f5f5bfcb18343b428d69f2daa224203f683ba809787cad39d6be7ad73114e3", "functions": ["library::apply", "library::fold", "library::main", "library::persist", "library::report", "library::status", "shelf::available", "shelf::describe"], "modules": ["library", "shelf"]}
-- corrupt1 binary
{"diagnostic":{"code":"E_LOCK_MISMATCH","column":0,"line":0,"message":"Closure hash differs from lock","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
-- corrupt2 reference
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_INVALID", "message": "Lockfile hash does not match its content", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/library.prm", "span": null}}
-- corrupt2 binary
{"diagnostic":{"code":"E_LOCK_INVALID","column":0,"line":0,"message":"Lockfile hash does not match its content","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
-- corrupt3 reference
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_INVALID", "message": "Lockfile hash does not match its content", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/library.prm", "span": null}}
-- corrupt3 binary
{"diagnostic":{"code":"E_LOCK_INVALID","column":0,"line":0,"message":"Lockfile hash does not match its content","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
-- corrupt4 reference
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_INVALID", "message": "Lockfile hash does not match its content", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/library.prm", "span": null}}
-- corrupt4 binary
{"diagnostic":{"code":"E_LOCK_INVALID","column":0,"line":0,"message":"Lockfile hash does not match its content","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
-- corrupt5 reference
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_SCHEMA", "message": "Unsupported lockfile schema", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/library.prm", "span": null}}
-- corrupt5 binary
{"diagnostic":{"code":"E_LOCK_SCHEMA","column":0,"line":0,"message":"Unsupported lockfile schema","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
-- missing lock path, reference
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISSING", "message": "Lockfile cannot be read: [Errno 2] No such file or directory: 'app/nonexistent.lock'", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/library.prm", "span": null}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISSING", "message": "Lockfile cannot be read: [Errno 2] No such file or directory: 'app/nonexistent.lock'", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/library.prm", "span": null}}
-- missing lock path, binary
{"diagnostic":{"code":"E_LOCK_MISSING","column":0,"line":0,"message":"Lockfile cannot be read: No such file or directory (os error 2)","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}

0
exit=1
```

### [G1] $ echo '-- Host has not granted: fresh store path?'; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/fresh1.sqlite --run-id g1 --lock app/primordial.lock --json; ls out/fresh1.sqlite 2>&1; echo '-- scoped refusal: fresh store path?'; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/fresh2.sqlite --run-id g2 --capabilities adv/caps.json --lock app/primordial.lock --json; ls out/fresh2.sqlite 2>&1; /private/tmp/docs_r2/reval_r2/venv/bin/primordial trace --store out/fresh2.sqlite --run-id g2; echo '-- rerun g2 with full grants, same id'; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/fresh2.sqlite --run-id g2 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --entry persist --input-file app/events.json --store out/fresh2.sqlite --run-id g2 --allow store.read,store.write,outbox.write --json; echo '-- binary: scoped refusal, fresh store'; env -i ./library-native --entry persist --input-file app/events.json --store out/fresh3.sqlite --run-id g3 --capabilities adv/caps.json --lock app/primordial.lock; echo; ls out/fresh3.sqlite 2>&1; echo '-- binary: Host has not granted, fresh store'; env -i ./library-native --entry persist --input-file app/events.json --store out/fresh4.sqlite --run-id g4 --lock app/primordial.lock; echo; ls out/fresh4.sqlite 2>&1
```
-- Host has not granted: fresh store path?
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PERMISSION", "message": "Host has not granted: outbox.write, store.read, store.write", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/library.prm", "span": null}}
ls: out/fresh1.sqlite: No such file or directory
-- scoped refusal: fresh store path?
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PERMISSION", "message": "Host did not grant store.write on default", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/library.prm", "span": null}}
out/fresh2.sqlite
run g2  store out/fresh2.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 9b79312ca431088d…)
status: error — no result, no pending intent and no journaled call; The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
identity: semantics=primordial-general-1  closure_hash=8a2c423e1243581c…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['book', 'events'] sha256=d3ac548aeef57e5d…
calls (0 journaled, 0 uncertain):
artifacts (0 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
outbox (0):
children (0):
provider receipts (0; environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)):
source: not provided (pass --source FILE [--root R] to map addresses)
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote no row.
-- rerun g2 with full grants, same id
{"status": "paused", "run_id": "g2", "result": null, "semantics": "primordial-general-1"}
{"status": "complete", "run_id": "g2", "result": {"$opaque": "Receipt", "id": "828cb2b924d627cff17afee18e0ba27b7178f37c75280bd5cdab43e0544cc2e3"}, "semantics": "primordial-general-1"}
-- binary: scoped refusal, fresh store
{"diagnostic":{"code":"E_PERMISSION","column":0,"line":0,"message":"Host did not grant store.write on default","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}

out/fresh3.sqlite
-- binary: Host has not granted, fresh store
{"diagnostic":{"code":"E_PERMISSION","column":0,"line":0,"message":"Host has not granted: outbox.write, store.read, store.write","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}

ls: out/fresh4.sqlite: No such file or directory
exit=1
```

### [F1] $ cd language; for f in examples/general/collections.prm examples/remembrance.prm; do /private/tmp/docs_r2/reval_r2/venv/bin/primordial fmt $f --check --json | cut -c1-60; done; for f in apps/*.prm; do /private/tmp/docs_r2/reval_r2/venv/bin/primordial fmt $f --root apps --check --json | cut -c1-60; done; for f in examples/rejected/*.prm; do /private/tmp/docs_r2/reval_r2/venv/bin/primordial fmt $f --check --json | cut -c1-150; done; cp apps/indexer.prm /tmp/docs_r2_fmtprobe.prm 2>/dev/null; /private/tmp/docs_r2/reval_r2/venv/bin/primordial fmt proofs/examples/pure_scope.prm --check --json | cut -c1-120
```
{"status": "formatted", "changed": false, "source": "module 
{"status": "formatted", "changed": false, "source": "# Primo
{"status": "formatted", "changed": false, "source": "module 
{"status": "formatted", "changed": false, "source": "module 
{"status": "formatted", "changed": false, "source": "module 
{"status": "formatted", "changed": false, "source": "module 
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_TYPE", "message": "Expected Artifact<Text>, received Knowledge<Text
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_EFFECT_MISSING", "message": "Declare effects: outbox.write, store.r
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONSUMED", "message": "'evidence' was consumed by compact", "severi
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_FORMAT", "message": "Source requires 
exit=0
```

### [F2] $ mkdir -p spec; awk '/^## Syntax and concept inventory/{f=1;next} f&&/^```$/{if(s){exit}s=1;next} s{print}' language/SPEC-v1.md > spec/example.prm; head -3 spec/example.prm; printf 'module utilities;

fn noop(n: I64) -> I64 {
  return n;
}
' > spec/utilities.prm; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check spec/example.prm --json | cut -c1-80; /private/tmp/docs_r2/reval_r2/venv/bin/primordial fmt spec/example.prm --check --json | cut -c1-60; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run spec/example.prm --inputs '{"input":[7]}' --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run spec/example.prm --entry sign --inputs '{"n":-4}' --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run spec/example.prm --entry cents --inputs '{"item":{"$type":"example::Item","tag":"Product","values":["milk",199]}}' --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run spec/example.prm --entry cents --inputs '{"item":{"$type":"example::Item","tag":"Product","values":["milk"]}}' --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run spec/example.prm --inputs '{"input":[]}' --json; printf 'module lz;

task main(n: I64) -> I64 effects [] {
  return 007;
}
' > adv/lz.prm; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check adv/lz.prm --json | cut -c1-160; printf 'module ge;

task main(n: I64) -> List<I64> effects [] {
  let xs: List<I64>= [];
  return xs;
}
' > adv/ge.prm; /private/tmp/docs_r2/reval_r2/venv/bin/primordial fmt adv/ge.prm --check --json | cut -c1-60
```
module example;
import utilities;

{"status": "checked", "module": "example", "semantics": "primordial-general-1", 
{"status": "formatted", "changed": false, "source": "module 
{"status": "complete", "value": 7, "semantics": "primordial-general-1", "closure_hash": "9887ba0fc17e8af834e73fdc3e744ffe800a86849e71f9a25a024d77e8839373"}
{"status": "complete", "value": -1, "semantics": "primordial-general-1", "closure_hash": "9887ba0fc17e8af834e73fdc3e744ffe800a86849e71f9a25a024d77e8839373"}
{"status": "complete", "value": 199, "semantics": "primordial-general-1", "closure_hash": "9887ba0fc17e8af834e73fdc3e744ffe800a86849e71f9a25a024d77e8839373"}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_INPUT_TYPE", "message": "Runtime value does not match example::Item", "severity": "error", "line": 18, "column": 1, "module": "example", "source": "spec/example.prm", "span": {"start": {"line": 18, "column": 1, "offset": 273}, "end": {"line": 18, "column": 3, "offset": 275}}}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_BOUNDS", "message": "List index out of bounds", "severity": "error", "line": 34, "column": 20, "module": "example", "source": "spec/example.prm", "span": {"start": {"line": 34, "column": 20, "offset": 548}, "end": {"line": 34, "column": 25, "offset": 553}}}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PARSE", "message": "Integer literal has a leading zero", "severity": "error",
{"status": "formatted", "changed": false, "source": "module 
exit=0
```

### [N1] $ mkdir -p readme_notes && cd readme_notes && awk '/^### Durable general programs/{f=1} f&&/^```$/{c++; if(c==1){s=1;next} if(c==2){exit}} s{print}' ../language/README.md > notes.prm; cat notes.prm | head -3; awk '/^### Durable general programs/{f=1} f&&/^```sh$/{s=1;next} s&&/^```$/{exit} s{print}' ../language/README.md > durable-run.sh; cat durable-run.sh; sed -i '' 's/python3 -m primordial/$P/' durable-run.sh; export P=/private/tmp/docs_r2/reval_r2/venv/bin/primordial; zsh durable-run.sh; echo rc=$?; zsh durable-run.sh | tail -1; zsh durable-run.sh | tail -1; ls; echo '-- edit then run --lock'; echo '# edit' >> notes.prm; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run notes.prm --entry persist --inputs '{"title":"groceries","body":"milk"}' --store out/notes.sqlite --run-id notes-2 --allow store.read,store.write,outbox.write --lock primordial.lock --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial lock notes.prm --update --json | cut -c1-60; echo '-- compile notes.prm, timing'; export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target; time /private/tmp/docs_r2/reval_r2/venv/bin/primordial compile notes.prm --output notes-native --json | cut -c1-120; ./notes-native --inputs '{"title":"groceries","body":"milk"}'; echo; ./notes-native --entry persist --inputs '{"title":"groceries","body":"milk"}' --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write; echo; ./notes-native --entry persist --inputs '{"title":"groceries","body":"milk"}' --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write --lock primordial.lock; echo
```
module notes;

fn render(title: Text, body: Text) -> Text {
mkdir -p out
python3 -m primordial lock notes.prm
python3 -m primordial run notes.prm --entry persist \
  --inputs '{"title":"groceries","body":"milk"}' \
  --store out/notes.sqlite --run-id notes-1 \
  --allow store.read,store.write,outbox.write \
  --lock primordial.lock --json
{
  "status": "created",
  "lockfile": "primordial.lock",
  "lock_hash": "889a9855a811fe9cac32b53305cac1d32db8c884a64083fab763ebf44d6cd63b",
  "closure_hash": "a69abd9e4da2e3463b674f7986a237bae3ceb628b63c509becd1a200987daf8a",
  "modules": [
    "notes"
  ],
  "added": [
    "notes"
  ],
  "removed": [],
  "changed": []
}
{"status": "paused", "run_id": "notes-1", "result": null, "semantics": "primordial-general-1"}
rc=0
{"status": "complete", "run_id": "notes-1", "result": {"$opaque": "Receipt", "id": "f27ecd719b951aafc34085472d1ea456935ce716246e9b8546b590c095d476d9"}, "semantics": "primordial-general-1"}
{"status": "complete", "run_id": "notes-1", "result": {"$opaque": "Receipt", "id": "f27ecd719b951aafc34085472d1ea456935ce716246e9b8546b590c095d476d9"}, "semantics": "primordial-general-1"}
durable-run.sh
notes.prm
out
primordial.lock
-- edit then run --lock
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module notes has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "notes.prm", "span": null}}
{"status": "updated", "lockfile": "primordial.lock", "lock_h
-- compile notes.prm, timing
{"status": "compiled", "output": "notes-native", "format": "primordial-ir-1", "closure_hash": "59ac37acefac7fbb7c80306e5
/private/tmp/docs_r2/reval_r2/venv/bin/primordial compile notes.prm --output   94.38s user 8.55s system 720% cpu 14.278 total
cut -c1-120  0.00s user 0.00s system 0% cpu 14.277 total
{"closure_hash":"59ac37acefac7fbb7c80306e5c546e1a4f00a5c00acfcd82eaeb729cf718d62b","semantics":"primordial-general-1","status":"complete","value":"groceries: milk"}

{"diagnostic":{"code":"E_LOCK_REQUIRED","column":0,"line":0,"message":"A new durable run identity requires --lock with a verified lockfile; run native-1 does not exist in this store and nothing was created","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}

{"result":null,"run_id":"native-1","semantics":"primordial-general-1","status":"paused"}

exit=0
```

### [V1] $ cd language && mkdir -p out && /private/tmp/docs_r2/reval_r2/venv/bin/primordial check examples/remembrance.prm --json | cut -c1-80 && for i in 1 2 3 4; do /private/tmp/docs_r2/reval_r2/venv/bin/primordial run examples/remembrance.prm --store out/remembrance.sqlite --run-id remembrance --allow store.read,store.write,model.call,outbox.write --json | cut -c1-160; done; /private/tmp/docs_r2/reval_r2/venv/bin/primordial inspect --store out/remembrance.sqlite --run-id remembrance --json | head -c 400; echo; /private/tmp/docs_r2/reval_r2/venv/bin/primordial store-info --store out/remembrance.sqlite --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial trace --store out/remembrance.sqlite --run-id remembrance | head -12; /private/tmp/docs_r2/reval_r2/venv/bin/primordial runtime-inspect --store out/remembrance.sqlite --run-id remembrance --json | cut -c1-200; /private/tmp/docs_r2/reval_r2/venv/bin/primordial compile examples/remembrance.prm --output out/remembrance.pir --json | cut -c1-200; /private/tmp/docs_r2/reval_r2/venv/bin/primordial verify out/remembrance.pir --json; rustc --edition=2021 -D warnings -O native/checker.rs -o out/primordial-check && out/primordial-check out/remembrance.pir; echo rc=$?; for f in examples/rejected/*.prm; do /private/tmp/docs_r2/reval_r2/venv/bin/primordial check $f --json | cut -c1-140; echo rc=$?; done; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run examples/general/collections.prm --inputs '{"input":[1,2,true]}' --json | cut -c1-160; /private/tmp/docs_r2/reval_r2/venv/bin/primordial notices --output out/notices --json | cut -c1-200
```
{"status": "checked", "task": "remembrance", "version": "0.1.0", "effects": ["mo
{"status": "paused", "run_id": "remembrance", "completed_steps": 4, "total_steps": 8, "result": null}
{"status": "paused", "run_id": "remembrance", "completed_steps": 7, "total_steps": 8, "result": null}
{"status": "complete", "run_id": "remembrance", "completed_steps": 8, "total_steps": 8, "result": {"type": "Receipt", "data": {"artifact": "sha256:c226a9d800380
{"status": "complete", "run_id": "remembrance", "completed_steps": 8, "total_steps": 8, "result": {"data": {"artifact": "sha256:c226a9d800380c0af48956637a3e3040
{"run": {"id": "remembrance", "source_hash": "a9562456f9aa60d3e57f07347629c6fb6f47f65e99a5a100d68f8a44736e85f7", "version": "0.1.0", "adapter": "extractive-stub-v1"}, "steps": [{"step": 0, "result": {"data": "sha256:593c4def3eed5b7f71b15bdece25c6bc4892529c908d5eccd2e875597d3e981a", "type": "Artifact<Text>"}}, {"step": 1, "result": {"data": "sha256:c226a9d800380c0af48956637a3e30407d374707f79d4371cf
{"user_version": 1, "tables": ["artifacts", "effects", "outbox", "runs", "steps"], "rows": {"artifacts": 2, "effects": 1, "outbox": 1, "runs": 1, "steps": 8}, "migrations": [], "declared": {}, "status": "known", "format": "primordial-core-1", "semantics": "0.1.0", "logical_sha256": "7b13c31e4c8b3e1514cc62afcb6556b8b9d56a9a9616b284e5887d7955eb9797", "store": "out/remembrance.sqlite", "file_sha256": "edaa6a24bd5037f20ac244811e52c2ea1c3b08e77de736708374e05635ed0590"}
run remembrance  store out/remembrance.sqlite  (schema 1, primordial-core-1, mode=ro, sha256 edaa6a24bd5037f2…)
status: undetermined — legacy journals record no run result; pass --source to distinguish complete from interrupted
identity: semantics=0.1.0  source_hash=a9562456f9aa60d3…  adapter=extractive-stub-v1
calls (8 journaled, 0 uncertain):
    0  Artifact<Text>   step 0  -> Artifact<Text> sha256:593c4def3eed5b7f71b15bdece25c6bc4892529c908d5eccd2e875597d3e981a
    1  Artifact<Text>   step 1  -> Artifact<Text> sha256:c226a9d800380c0af48956637a3e30407d374707f79d4371cfdfb1cf0feb59db  effect=complete
    2  Recovery<Text>   step 2  -> Recovery<Text> sha256:c226a9d800380c0af48956637a3e30407d374707f79d4371cfdfb1cf0feb59db
    3  Unit             step 3  -> Unit
    4  Artifact<Text>   step 4  -> Artifact<Text> sha256:c226a9d800380c0af48956637a3e30407d374707f79d4371cfdfb1cf0feb59db
    5  Receipt          step 5  -> {"kind": "object", "keys": ["artifact", "destination", "run_id", "step"]}
    6  Unit             step 6  -> Unit
    7  Receipt          step 7  -> {"kind": "object", "keys": ["artifact", "destination", "run_id", "step"]}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_STORE_SCHEMA", "message": "Expected general schema2 store", "severity": "error", "line": 0, "column": 0, "module": nu
{"status": "compiled", "task": "remembrance", "version": "0.1.0", "effects": ["model.call", "outbox.write", "store.read", "store.write"], "steps": 8, "source_hash": "a9562456f9aa60d3e57f07347629c6fb6f
{"status": "verified", "ir_version": 1, "steps": 8, "effects": ["store.read", "store.write", "model.call", "outbox.write"]}
{"status":"verified","ir_version":1,"steps":8}
rc=0
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_TYPE", "message": "Expected Artifact<Text>, received Know
rc=0
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_EFFECT_MISSING", "message": "Declare effects: outbox.writ
rc=0
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONSUMED", "message": "'evidence' was consumed by compact
rc=0
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_INPUT_TYPE", "message": "Runtime value does not match I64", "severity": "erro
{"status": "complete", "output": "out/notices", "target": "aarch64-apple-darwin", "packages": 116, "unresolved": [], "caveats": [{"package": "rust-std", "caveat": "Repository COPYRIGHT and license tex
exit=0
```

### [V2] $ cd language && /private/tmp/docs_r2/reval_r2/venv/bin/primordial compile app/../../app/library.prm --emit-ir out/library.ir --no-notices --output out/lib2-native --lock ../app/primordial.lock --json | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d["status"], d["notices"], d["binary_sha256"])'; ls out/lib2-native.notices 2>&1; /private/tmp/docs_r2/reval_r2/venv/bin/primordial verify out/library.ir --json; cmp out/lib2-native ../library-native && echo BYTE-IDENTICAL; /private/tmp/docs_r2/reval_r2/venv/bin/primordial compile ../app/library.prm --output out/lib2-native --json | cut -c1-200
```
Traceback (most recent call last):
  File "<string>", line 1, in <module>
    import json,sys; d=json.load(sys.stdin); print(d["status"], d["notices"], d["binary_sha256"])
                                                                ~^^^^^^^^^^^
KeyError: 'notices'
ls: out/lib2-native.notices: No such file or directory
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "[Errno 2] No such file or directory: 'out/library.ir'", "severity": "error", "line": 0, "column": 0, "module": null, "source": "out/library.ir", "span": null}}
cmp: out/lib2-native: No such file or directory
{"status": "compiled", "output": "out/lib2-native", "format": "primordial-ir-1", "closure_hash": "8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3", "semantics": "primordial-general-1"
exit=0
```

### [W1] $ mkdir -p appsrun && cd appsrun && rsync -a ../language/apps/ language/apps/ && mkdir -p language/out && export P=/private/tmp/docs_r2/reval_r2/venv/bin/primordial && cat ../language/apps/README.md | awk '/^```sh$/{s=1;next} s&&/^```$/{s=0;print "#----";next} s{print}' | sed 's/python3 -m primordial/$P/; /^export PYTHONPATH/d' > blocks.sh; cat blocks.sh; echo '=== run blocks'; mkdir -p language/out; $P lock language/apps/inventory.prm --output language/out/inventory.lock --json | cut -c1-100; $P lock language/apps/worker.prm --output language/out/worker.lock --json | cut -c1-100; $P lock language/apps/worker.prm --json; $P run language/apps/indexer.prm --input-file language/apps/fixtures/index.json --json | python3 -c 'import json,sys; d=json.load(sys.stdin); v=d["value"]; print(d["status"], v["tag"], json.dumps(v["values"][0]["fields"]["answers"])[:400])'
```
mkdir -p language/out
$P lock language/apps/inventory.prm --output language/out/inventory.lock
$P lock language/apps/worker.prm --output language/out/worker.lock
#----
$P run language/apps/indexer.prm \
  --input-file language/apps/fixtures/index.json --json
#----
$P run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-add.json \
  --store language/out/inventory.sqlite --run-id add-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json
#----
$P run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-reserve.json \
  --store language/out/inventory.sqlite --run-id reserve-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json
#----
$P run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-read.json \
  --store language/out/inventory.sqlite --run-id read-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json
#----
$P run language/apps/worker.prm --entry enqueue \
  --input-file language/apps/fixtures/enqueue.json \
  --store language/out/worker.sqlite --run-id enqueue-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/worker.lock --json
#----
$P run language/apps/worker.prm \
  --input-file language/apps/fixtures/worker.json \
  --store language/out/worker.sqlite --run-id worker-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/worker.lock --json
#----
python3 -m unittest discover -s language/tests -p 'test_applications.py' -v
#----
=== run blocks
{"status": "created", "lockfile": "language/out/inventory.lock", "lock_hash": "5a9b7de3fa8625681ff19
{"status": "created", "lockfile": "language/out/worker.lock", "lock_hash": "a0d3822f669ee4992f7927e6
{"status": "created", "lockfile": "language/apps/primordial.lock", "lock_hash": "a0d3822f669ee4992f7927e689292bb3f4995a29f31b44b7a35b8772cffa6244", "closure_hash": "7b64a3e673b39b6752280af2d474eb36d5d1bb81a5768793e72b168abf6d3a59", "modules": ["apputil", "worker"], "added": ["apputil", "worker"], "removed": [], "changed": []}
Traceback (most recent call last):
  File "<string>", line 1, in <module>
    import json,sys; d=json.load(sys.stdin); v=d["value"]; print(d["status"], v["tag"], json.dumps(v["values"][0]["fields"]["answers"])[:400])
                                                                                                   ~~~~~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^
KeyError: 'answers'
exit=1
```

### [W2] $ cd appsrun && export P=/private/tmp/docs_r2/reval_r2/venv/bin/primordial; INV='$P run language/apps/inventory.prm --store language/out/inventory.sqlite --capabilities language/apps/fixtures/capabilities.json --lock language/out/inventory.lock --json'; eval $INV --input-file language/apps/fixtures/inventory-add.json --run-id add-1; eval $INV --input-file language/apps/fixtures/inventory-add.json --run-id add-1; eval $INV --input-file language/apps/fixtures/inventory-add.json --run-id add-1; eval $INV --input-file language/apps/fixtures/inventory-reserve.json --run-id reserve-1; eval $INV --input-file language/apps/fixtures/inventory-reserve.json --run-id reserve-1; eval $INV --input-file language/apps/fixtures/inventory-read.json --run-id read-1; eval $INV --input-file language/apps/fixtures/inventory-read.json --run-id read-1; $P run language/apps/inventory.prm --entry version --inputs '{"key":"warehouse"}' --store language/out/inventory.sqlite --run-id v-1 --capabilities language/apps/fixtures/capabilities.json --lock language/out/inventory.lock --json; echo '-- without --lock first:'; eval $INV --input-file language/apps/fixtures/inventory-add.json --run-id add-2 | cut -c1-120; $P run language/apps/inventory.prm --input-file language/apps/fixtures/inventory-add.json --store language/out/inventory2.sqlite --run-id add-1 --capabilities language/apps/fixtures/capabilities.json --json | cut -c1-120; ls language/out/
```
{"status": "paused", "run_id": "add-1", "result": null, "semantics": "primordial-general-1"}
{"status": "complete", "run_id": "add-1", "result": {"$type": "Outcome<inventory::Snapshot>", "tag": "Ok", "values": [{"$type": "inventory::Snapshot", "fields": {"key": "warehouse", "stock": 12, "version": 1, "operation": "add"}}]}, "semantics": "primordial-general-1"}
{"status": "complete", "run_id": "add-1", "result": {"$type": "Outcome<inventory::Snapshot>", "tag": "Ok", "values": [{"$type": "inventory::Snapshot", "fields": {"key": "warehouse", "stock": 12, "version": 1, "operation": "add"}}]}, "semantics": "primordial-general-1"}
{"status": "paused", "run_id": "reserve-1", "result": null, "semantics": "primordial-general-1"}
{"status": "complete", "run_id": "reserve-1", "result": {"$type": "Outcome<inventory::Snapshot>", "tag": "Ok", "values": [{"$type": "inventory::Snapshot", "fields": {"key": "warehouse", "stock": 7, "version": 2, "operation": "reserve"}}]}, "semantics": "primordial-general-1"}
{"status": "complete", "run_id": "read-1", "result": {"$type": "Outcome<inventory::Snapshot>", "tag": "Ok", "values": [{"$type": "inventory::Snapshot", "fields": {"key": "warehouse", "stock": 7, "version": 2, "operation": "read"}}]}, "semantics": "primordial-general-1"}
{"status": "complete", "run_id": "read-1", "result": {"$type": "Outcome<inventory::Snapshot>", "tag": "Ok", "values": [{"$type": "inventory::Snapshot", "fields": {"key": "warehouse", "stock": 7, "version": 2, "operation": "read"}}]}, "semantics": "primordial-general-1"}
{"status": "complete", "run_id": "v-1", "result": 2, "semantics": "primordial-general-1"}
-- without --lock first:
{"status": "complete", "run_id": "add-2", "result": {"$type": "Outcome<inventory::Snapshot>", "tag": "Err", "values": ["
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_REQUIRED", "message": "A new dur
inventory.lock
inventory.sqlite
worker.lock
exit=0
```

### [W3] $ cd appsrun && export P=/private/tmp/docs_r2/reval_r2/venv/bin/primordial; W='$P run language/apps/worker.prm --store language/out/worker.sqlite --capabilities language/apps/fixtures/capabilities.json --lock language/out/worker.lock --json'; eval $W --entry enqueue --input-file language/apps/fixtures/enqueue.json --run-id enqueue-1; for i in 1 2 3 4; do eval $W --input-file language/apps/fixtures/worker.json --run-id worker-1 | cut -c1-400; done; $P run language/apps/worker.prm --entry version --inputs '{"queue":"jobs"}' --store language/out/worker.sqlite --run-id wv-1 --capabilities language/apps/fixtures/capabilities.json --lock language/out/worker.lock --json; eval $W --input-file language/apps/fixtures/worker.json --run-id worker-2 | cut -c1-300; $P trace --store language/out/worker.sqlite --run-id worker-1 --source language/apps/worker.prm --root language/apps | sed -n '1,16p'
```
{"status": "complete", "run_id": "enqueue-1", "result": {"$type": "Outcome<I64>", "tag": "Ok", "values": [0]}, "semantics": "primordial-general-1"}
{"status": "paused", "run_id": "worker-1", "result": null, "semantics": "primordial-general-1"}
{"status": "paused", "run_id": "worker-1", "result": null, "semantics": "primordial-general-1"}
{"status": "complete", "run_id": "worker-1", "result": {"$type": "Outcome<worker::WorkReceipt>", "tag": "Ok", "values": [{"$type": "worker::WorkReceipt", "fields": {"job": "sum-1", "status": "complete", "source": {"$opaque": "Artifact<Text>", "id": "sha256:748b0a9ea56dd9119a8dc63794383d2488c5186142728f5b67f0c9c6a6dabc54"}, "output": {"$opaque": "Artifact<Text>", "id": "sha256:a9e572433ddcff026eb96
{"status": "complete", "run_id": "worker-1", "result": {"$type": "Outcome<worker::WorkReceipt>", "tag": "Ok", "values": [{"$type": "worker::WorkReceipt", "fields": {"job": "sum-1", "status": "complete", "source": {"$opaque": "Artifact<Text>", "id": "sha256:748b0a9ea56dd9119a8dc63794383d2488c5186142728f5b67f0c9c6a6dabc54"}, "output": {"$opaque": "Artifact<Text>", "id": "sha256:a9e572433ddcff026eb96
{"status": "complete", "run_id": "wv-1", "result": 2, "semantics": "primordial-general-1"}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_VERSION_CONFLICT", "message": "Mailbox version differs from expected version", "severity": "error", "line": 0, "column": 0, "module": null, "source": "language/apps/worker.prm", "span": null}}
run worker-1  store language/out/worker.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 ce040a4aeb4c194e…)
status: complete (ok) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=7b64a3e673b39b67…  entry=main  adapter=extractive-stub-v1
inputs: keys=['expected', 'queue'] sha256=045a21a987c616e7…
result: Outcome<worker::WorkReceipt>::Ok(worker::WorkReceipt {job: Text(chars=5, sha256=a09e88fec9ef…), output: Artifact<Text> sha256:a9e572433ddcff026eb963b3b87ca5501f9874f4d6c51922eda868bc262ec397, publication: Receipt 22949fa70bbf979501f4c7c9afb5a2d973e60697887e54675d04be5689a2ff69, source: Artifact<Text> sha256:748b0a9ea56dd9119a8dc63794383d2488c5186142728f5b67f0c9c6a6dabc54, status: Text(chars=8, sha256=eebbf6457e46…)})
calls (6 journaled, 0 uncertain):
    0  mailbox_receive  entry:worker::main/worker:2305:0  in=241d1f29e505…  -> Outcome<Artifact<Text>>::Ok(Artifact<Text> sha256:748b0a9ea56dd9119a8dc63794383d2488c5186142728f5b67f0c9c6a6dabc54)
        worker:63:18  return match mailbox_receive(queue, expected) {
    1  checkpoint       entry:worker::main/worker:2432:0  in=4f53cda18c2b…  -> Unit
        worker:66:24  let received = checkpoint();
    2  artifact_text    entry:worker::main/worker:2465:0  in=ecc39de13874…  -> Text(chars=16, sha256=5b75acbb2402…)
        worker:67:20  let text = artifact_text(source);
    3  remember         entry:worker::main/worker:2777:0/worker:1856:0  in=d6a712b140cc…  -> Artifact<Text> sha256:a9e572433ddcff026eb963b3b87ca5501f9874f4d6c51922eda868bc262ec397
        worker:53:16  let output = remember(text);
        called from worker:72:26  Ok(value) => emit(job.id, "complete", text_concat(text_concat(job.id, ":"), i64_text(value)), source)
    4  publish          entry:worker::main/worker:2777:0/worker:1892:0  in=55de0a742369…  -> Receipt 22949fa70bbf979501f4c7c9afb5a2d973e60697887e54675d04be5689a2ff69
exit=0
```

### [C1] $ mkdir -p ctr && cp -R language/apps ctr/apps && cp language/proofs/examples/inventory-reserve.json ctr/spec.json && python3 -c "import json; d=json.load(open('ctr/spec.json')); print(d.get('schema'), d.get('entry'), list(d.keys()))"; mkdir -p ctr/pre && /private/tmp/docs_r2/reval_r2/venv/bin/primordial contract init-authority --authority-dir ctr/pre --json; chmod 755 ctr/pre; mkdir -p ctr/handmade && /private/tmp/docs_r2/reval_r2/venv/bin/primordial contract approve ctr/apps/inventory.prm --root ctr/apps --spec ctr/spec.json --authority-dir ctr/handmade --approval-name inv --lean /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial contract init-authority --authority-dir ctr/apps/auth --json | cut -c1-80; /private/tmp/docs_r2/reval_r2/venv/bin/primordial contract approve ctr/apps/inventory.prm --root ctr/apps --spec ctr/spec.json --authority-dir ctr/apps/auth --approval-name inv --lean /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial contract init-authority --authority-dir ctr/authority --json; ls -ld ctr/authority; ls -l ctr/authority
```
primordial-contract-1 reserve_stock ['schema', 'entry', 'inputs', 'output', 'expected', 'proof']
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "[Errno 17] File exists: 'ctr/pre'", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONTRACT_AUTHORITY", "message": "Authority directory must be private (0700)", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}
{"status": "authority_created", "directory": "/private/tmp/docs_r2/reval_r2/ctr/
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONTRACT_AUTHORITY", "message": "Authority directory must be outside and separate from implementation root", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}
{"status": "authority_created", "directory": "/private/tmp/docs_r2/reval_r2/ctr/authority"}
drwx------@ 3 joona  wheel  96 Oct 27 10:50 ctr/authority
total 8
-rw-------@ 1 joona  wheel  32 Oct 27 10:50 signing.key
exit=0
```

### [C2] $ /private/tmp/docs_r2/reval_r2/venv/bin/primordial contract approve ctr/apps/inventory.prm --root ctr/apps --spec ctr/spec.json --authority-dir ctr/authority --approval-name inv --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial contract approve ctr/apps/inventory.prm --root ctr/apps --spec ctr/spec.json --authority-dir ctr/authority --approval-name inv --lean /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean --json; CHK='/private/tmp/docs_r2/reval_r2/venv/bin/primordial contract check ctr/apps/inventory.prm --root ctr/apps --spec ctr/spec.json --authority-dir ctr/authority --approval-name inv --lean /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean --json'; eval $CHK --inputs "$(cat language/apps/fixtures/inventory-reserve.json)"; eval $CHK --inputs '{"stock":12,"amount":5}'; eval $CHK --inputs '{"stock":-1,"amount":5}'; eval $CHK --inputs '{"stock":12}'; /private/tmp/docs_r2/reval_r2/venv/bin/primordial contract check ctr/apps/inventory.prm --root ctr/apps --spec ctr/spec.json --authority-dir ctr/authority --approval-name inv --inputs '{"stock":12,"amount":5}' --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial contract prove ctr/apps/inventory.prm --root ctr/apps --spec ctr/spec.json --lean /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean --json | cut -c1-500; /private/tmp/docs_r2/reval_r2/venv/bin/primordial contract prove ctr/apps/inventory.prm --root ctr/apps --spec ctr/spec.json --lean /usr/bin/true --json; echo '# edit' >> ctr/apps/inventory.prm; eval $CHK --inputs '{"stock":12,"amount":5}'
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PROOF_TOOL", "message": "Proof-bearing approval requires explicit pinned Lean path", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}
{"status": "approved", "approval": "/private/tmp/docs_r2/reval_r2/ctr/authority/inv.json", "binding": {"schema": "primordial-contract-approval-1", "semantics": "primordial-general-1", "program_hash": "cd7de5532921c04e3431d33cfff7c1243b99d1883dc80dc31d3221457e6287af", "spec_hash": "060ef750c909d534503b507d0e9edf29d701c04495beedc93dea82ec1de6bc77", "verifier_hash": "a99288eaae823f01ef17f5bd3438467dbaa8ce47eea682d5f377490cf00adbde", "proof": {"toolchain": "Lean (version 4.35.0, arm64-apple-darwin24.6.0, commit eb6cafb7290e8bd5f2937522d8d804f58f02bafc, Release)", "lean_sha256": "d1d9c26a539f54fe839d2aa7760bf1ac1dd76a30b26e2c9684bebf2900038fcf", "proof_sha256": "98c6c71cf67dff98f2b4fda501c520c965b7fad6ec930e76a0b49e9e4365e331", "cases": 35, "axiom_output": "'PrimordialContract.obligation_1' depends on axioms: [propext]\n'PrimordialContract.obligation_2' depends on axioms: [propext]\n'PrimordialContract.obligation_3' depends on axioms: [propext]\n'PrimordialContract.obligation_4' depends on axioms: [propext]\n'PrimordialContract.obligation_5' depends on axioms: [propext]\n'PrimordialContract.obligation_6' depends on axioms: [propext]\n'PrimordialContract.obligation_7' depends on axioms: [propext]\n'PrimordialContract.obligation_8' depends on axioms: [propext]\n'PrimordialContract.obligation_9' depends on axioms: [propext]\n'PrimordialContract.obligation_10' depends on axioms: [propext]\n'PrimordialContract.obligation_11' depends on axioms: [propext]\n'PrimordialContract.obligation_12' depends on axioms: [propext]\n'PrimordialContract.obligation_13' depends on axioms: [propext]\n'PrimordialContract.obligation_14' depends on axioms: [propext]\n'PrimordialContract.obligation_15' depends on axioms: [propext]\n'PrimordialContract.obligation_16' depends on axioms: [propext]\n'PrimordialContract.obligation_17' depends on axioms: [propext]\n'PrimordialContract.obligation_18' depends on axioms: [propext]\n'PrimordialContract.obligation_19' depends on axioms: [propext]\n'PrimordialContract.obligation_20' depends on axioms: [propext]\n'PrimordialContract.obligation_21' depends on axioms: [propext]\n'PrimordialContract.obligation_22' depends on axioms: [propext]\n'PrimordialContract.obligation_23' depends on axioms: [propext]\n'PrimordialContract.obligation_24' depends on axioms: [propext]\n'PrimordialContract.obligation_25' depends on axioms: [propext]\n'PrimordialContract.obligation_26' depends on axioms: [propext]\n'PrimordialContract.obligation_27' depends on axioms: [propext]\n'PrimordialContract.obligation_28' depends on axioms: [propext]\n'PrimordialContract.obligation_29' depends on axioms: [propext]\n'PrimordialContract.obligation_30' depends on axioms: [propext]\n'PrimordialContract.obligation_31' depends on axioms: [propext]\n'PrimordialContract.obligation_32' depends on axioms: [propext]\n'PrimordialContract.obligation_33' depends on axioms: [propext]\n'PrimordialContract.obligation_34' depends on axioms: [propext]\n'PrimordialContract.obligation_35' depends on axioms: [propext]\n", "scope": "exact finite input product only"}}}
(eval):10: parse error near `}'
usage: primordial [-h] [--version]
                  {check,run,inspect,compile,verify,lock,runtime-inspect,reconcile,fmt,lsp,contract,notices,package,package-compare,store-info,migrate,trace}
                  ...
primordial: error: unrecognized arguments: amount:5
usage: primordial [-h] [--version]
                  {check,run,inspect,compile,verify,lock,runtime-inspect,reconcile,fmt,lsp,contract,notices,package,package-compare,store-info,migrate,trace}
                  ...
primordial: error: unrecognized arguments: amount:5
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_INPUT", "message": "Contract inputs must be valid JSON", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PROOF_TOOL", "message": "Proof-bearing check requires explicit pinned Lean path", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}
{"toolchain": "Lean (version 4.35.0, arm64-apple-darwin24.6.0, commit eb6cafb7290e8bd5f2937522d8d804f58f02bafc, Release)", "lean_sha256": "d1d9c26a539f54fe839d2aa7760bf1ac1dd76a30b26e2c9684bebf2900038fcf", "proof_sha256": "98c6c71cf67dff98f2b4fda501c520c965b7fad6ec930e76a0b49e9e4365e331", "cases": 35, "axiom_output": "'PrimordialContract.obligation_1' depends on axioms: [propext]\n'PrimordialContract.obligation_2' depends on axioms: [propext]\n'PrimordialContract.obligation_3' depends on axioms:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PROOF_TOOL", "message": "Lean 4.35.0 is required", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}
usage: primordial [-h] [--version]
                  {check,run,inspect,compile,verify,lock,runtime-inspect,reconcile,fmt,lsp,contract,notices,package,package-compare,store-info,migrate,trace}
                  ...
primordial: error: unrecognized arguments: amount:5
exit=2
```

### [V2b] $ cd language && /private/tmp/docs_r2/reval_r2/venv/bin/primordial compile ../app/library.prm --emit-ir out/library.ir --no-notices --output out/lib3-native --lock ../app/primordial.lock --json | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d["status"], d["notices"], d["binary_sha256"])'; ls out/lib3-native.notices 2>&1; /private/tmp/docs_r2/reval_r2/venv/bin/primordial verify out/library.ir --json; cmp out/lib3-native ../library-native && echo BYTE-IDENTICAL-3; cmp out/lib2-native ../library-native && echo BYTE-IDENTICAL-2; shasum -a 256 ../library-native | cut -c1-20
```
compiled None d53030790569aa44add125a7d27bdfe07c3e455ceadd594c97ccbb138e5ca5c1
ls: out/lib3-native.notices: No such file or directory
{"closure_hash": "8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d3", "format": "primordial-ir-1", "functions": ["library::apply", "library::fold", "library::main", "library::persist", "library::report", "library::status", "shelf::available", "shelf::describe"], "semantics": "primordial-general-1", "status": "verified"}
BYTE-IDENTICAL-3
BYTE-IDENTICAL-2
d53030790569aa44add1
exit=0
```

### [L2] $ python3 -c "
import json;p='app_lock/primordial.lock';d=json.load(open(p));d['closure_hash']='0'*64;json.dump(d,open('app_lock/corrupt1b.lock','w'),separators=(',',':'),sort_keys=True)"; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check app_lock/library.prm --lock app_lock/corrupt1b.lock --json; env -i ./library-native --entry persist --input-file app/events.json --store out/native.sqlite --run-id native-7 --allow store.read,store.write,outbox.write --lock app_lock/corrupt1b.lock; echo; /private/tmp/docs_r2/reval_r2/venv/bin/primordial check language/proofs/examples/pure_scope.prm --json | cut -c1-100; /private/tmp/docs_r2/reval_r2/venv/bin/primordial fmt language/proofs/examples/pure_scope.prm --check --json | cut -c1-200; /private/tmp/docs_r2/reval_r2/venv/bin/primordial trace --store language/out/remembrance.sqlite --run-id remembrance --source language/examples/remembrance.prm | head -3
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_INVALID", "message": "Lockfile hash does not match its content", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/library.prm", "span": null}}
{"diagnostic":{"code":"E_LOCK_INVALID","column":0,"line":0,"message":"Lockfile hash does not match its content","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}

{"status": "checked", "module": "pure_scope", "semantics": "primordial-general-1", "closure_hash": "
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_FORMAT", "message": "Source requires canonical formatting", "severity": "error", "line": 0, "column": 0, "module": nu
run remembrance  store language/out/remembrance.sqlite  (schema 1, primordial-core-1, mode=ro, sha256 edaa6a24bd5037f2…)
status: complete — every declared step has a receipt and the last is return
identity: semantics=0.1.0  source_hash=a9562456f9aa60d3…  adapter=extractive-stub-v1
exit=0
```

### [K1] $ cd ~/Documents/primordial && for f in language/tests/test_spdx_headers.py language/tools/spdx_headers.py language/LICENSE-PROPOSAL.md language/design/editor/diagnostic-codes.json language/primordial/notice_resources language/tests/test_distribution.py language/tests/test_contracts.py language/tests/test_editor.py language/tests/test_applications.py ops/decisions/owner-decisions-2026-10-27.md ops/lean-toolchain-receipt.json ops/RESUME.md ops/STATUS.md language/design/distribution.md language/design/lockfile.md language/design/verification.md language/design/migration.md language/design/reproducibility.md language/design/trace.md language/design/core-feature-records.md language/design/runtime.md language/design/host-input-boundary.md language/design/benchmarks.md language/design/core-api.md language/design/editor.md language/research.md language/plan.md language/REMEMBRANCE.md language/AGENTS.md language/VALIDATION.md language/proofs/README.md; do [ -e $f ] && echo "ok $f" || echo "MISSING $f"; done; grep -oE '\]\(([^)#]+)' language/README.md language/SPEC-v1.md language/apps/README.md language/CONTRIBUTING.md | sed 's/\](//' | sort -u
```
ok language/tests/test_spdx_headers.py
ok language/tools/spdx_headers.py
ok language/LICENSE-PROPOSAL.md
ok language/design/editor/diagnostic-codes.json
ok language/primordial/notice_resources
ok language/tests/test_distribution.py
ok language/tests/test_contracts.py
ok language/tests/test_editor.py
ok language/tests/test_applications.py
ok ops/decisions/owner-decisions-2026-10-27.md
ok ops/lean-toolchain-receipt.json
ok ops/RESUME.md
ok ops/STATUS.md
ok language/design/distribution.md
ok language/design/lockfile.md
ok language/design/verification.md
ok language/design/migration.md
ok language/design/reproducibility.md
ok language/design/trace.md
ok language/design/core-feature-records.md
ok language/design/runtime.md
ok language/design/host-input-boundary.md
ok language/design/benchmarks.md
ok language/design/core-api.md
ok language/design/editor.md
ok language/research.md
ok language/plan.md
ok language/REMEMBRANCE.md
ok language/AGENTS.md
ok language/VALIDATION.md
ok language/proofs/README.md
language/CONTRIBUTING.md:AGENTS.md
language/CONTRIBUTING.md:LICENSE
language/CONTRIBUTING.md:LICENSE-PROPOSAL.md
language/CONTRIBUTING.md:NOTICE
language/README.md:../ops/RESUME.md
language/README.md:../ops/STATUS.md
language/README.md:AGENTS.md
language/README.md:CONTRIBUTING.md
language/README.md:LICENSE
language/README.md:NOTICE
language/README.md:REMEMBRANCE.md
language/README.md:ROADMAP.md
language/README.md:SPEC-v1.md
language/README.md:SPEC.md
language/README.md:VALIDATION.md
language/README.md:apps/README.md
language/README.md:design/benchmarks.md
language/README.md:design/core-api.md
language/README.md:design/core-feature-records.md
language/README.md:design/distribution.md
language/README.md:design/host-input-boundary.md
language/README.md:design/lockfile.md
language/README.md:design/migration.md
language/README.md:design/reproducibility.md
language/README.md:design/runtime.md
language/README.md:design/trace.md
language/README.md:design/verification.md
language/README.md:plan.md
language/README.md:proofs/README.md
language/README.md:research.md
language/SPEC-v1.md:design/editor.md
exit=0
```

### [W4] $ cd appsrun && /private/tmp/docs_r2/reval_r2/venv/bin/primordial run language/apps/indexer.prm --input-file language/apps/fixtures/index.json --json | python3 -c 'import json,sys; d=json.load(sys.stdin); v=d["value"]; print(d["status"], v["tag"]); idx=v["values"][0]; print(list(idx["fields"].keys())); print(json.dumps(idx["fields"])[:900])'; cat language/apps/fixtures/worker.json; echo; cat language/apps/fixtures/enqueue.json; echo; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run language/apps/worker.prm --inputs '{"queue":"jobs","expected":2}' --store language/out/worker.sqlite --run-id worker-3 --capabilities language/apps/fixtures/capabilities.json --lock language/out/worker.lock --json
```
complete Ok
['documents', 'postings', 'queries']
{"documents": [{"$type": "indexer::Document", "fields": {"id": "doc-a", "text": "green \ud83d\udf02"}}, {"$type": "indexer::Document", "fields": {"id": "doc-c", "text": "green red"}}], "postings": [{"$type": "indexer::Posting", "fields": {"term": "green", "documents": ["doc-a", "doc-c"]}}, {"$type": "indexer::Posting", "fields": {"term": "\ud83d\udf02", "documents": ["doc-a"]}}, {"$type": "indexer::Posting", "fields": {"term": "red", "documents": ["doc-c"]}}], "queries": [{"$type": "indexer::QueryResult", "fields": {"term": "green", "documents": ["doc-a", "doc-c"]}}, {"$type": "indexer::QueryResult", "fields": {"term": "blue", "documents": []}}, {"$type": "indexer::QueryResult", "fields": {"term": "\ud83d\udf02", "documents": ["doc-a"]}}, {"$type": "indexer::QueryResult", "fields": {"term": "red", "documents": ["doc-c"]}}]}
{
  "queue": "jobs",
  "expected": 1
}

{
  "queue": "jobs",
  "id": "sum-1",
  "operation": "sum",
  "payload": "3,-1,7",
  "expected": 0
}

{"status": "complete", "run_id": "worker-3", "result": {"$type": "Outcome<worker::WorkReceipt>", "tag": "Err", "values": ["E_MAILBOX_EMPTY"]}, "semantics": "primordial-general-1"}
exit=0
```

### [R1] $ echo '{"receipt_id":"r1","intent":"x","text":"t","evidence":"e"}' > adv/receipt.json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial reconcile --store out/library.sqlite --run-id lib-1 --address 'entry:library::persist/library:1051:0' --receipt adv/receipt.json --json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial reconcile --store out/library.sqlite --run-id lib-1 --address 'entry:library::persist/library:1051:0' --receipt adv/receipt.json --attest --json; env -i ./library-native reconcile --store out/library.sqlite --run-id lib-1 --address 'entry:library::persist/library:1051:0' --receipt adv/receipt.json; echo
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_RECEIPT_UNVERIFIED", "message": "Provider lookup unsupported; explicit host attestation required", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_RECEIPT_IDENTITY", "message": "Receipt does not bind this original intent", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
{"diagnostic":{"code":"E_RECEIPT_UNVERIFIED","column":0,"line":0,"message":"Provider lookup unsupported; explicit host attestation required","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}

exit=0
```

### [X1] $ python3 - <<'EOF'
import json
base={'book':{'$type':'shelf::Book','fields':{'title':'Dune','copies':3}},'events':[{'$type':'library::Event','tag':'Return','values':['PAD']}]}
s=json.dumps(base)
target=16*1048576
pad='x'*(target-len(s)+3)
s=s.replace('PAD',pad)
assert len(s)==target, len(s)
open('adv/big16.json','w').write(s)
open('adv/big16p1.json','w').write(s[:-1]+'x}')
EOF
wc -c adv/big16.json adv/big16p1.json; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --input-file adv/big16.json --json | cut -c1-80; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run app/library.prm --input-file adv/big16p1.json --json | cut -c1-200; env -i ./library-native --input-file adv/big16.json | cut -c1-80; env -i ./library-native --input-file adv/big16p1.json | cut -c1-200; echo; rm adv/big16.json adv/big16p1.json
printf 'module rec;

fn count(n: I64) -> I64 {
  return if n == 0 {
    return 0;
  } else {
    return count(n - 1);
  };
}

task main(n: I64) -> I64 effects [] {
  return count(n);
}
' > adv/rec.prm; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run adv/rec.prm --inputs '{"n":255}' --json | cut -c1-60; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run adv/rec.prm --inputs '{"n":256}' --json | cut -c1-160; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run adv/rec.prm --inputs '{"n":5}' --depth-limit 0 --json | cut -c1-160; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run adv/rec.prm --inputs '{"n":5}' --depth-limit 3 --json | cut -c1-120
```
 16777216 adv/big16.json
 16777217 adv/big16p1.json
 33554433 total
{"status": "complete", "value": "Dune x4 ok", "semantics": "primordial-general-1
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LIMIT", "message": "Host input file exceeds 16 MiB", "severity": "error", "line": 0, "column": 0, "module": null, "so
{"closure_hash":"8a2c423e1243581c43fecdf2d72a67d0ed912df661703f11027d8236009360d
{"diagnostic":{"code":"E_LIMIT","column":0,"line":0,"message":"Host input file exceeds 16 MiB","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"

{"status": "complete", "value": 0, "semantics": "primordial-
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_RECURSION", "message": "Function recursion limit exceeded", "severity": "erro
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_BUDGET", "message": "Positive fuel and depth1..256 required", "severity": "er
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_RECURSION", "message": "Function recu
exit=0
```

### [C3] $ cp language/apps/inventory.prm ctr/apps/inventory.prm; cat > ctr/check.sh <<'EOF'
P=/private/tmp/docs_r2/reval_r2/venv/bin/primordial
LEAN=/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean
chk() { $P contract check ctr/apps/inventory.prm --root ctr/apps --spec ctr/spec.json --authority-dir ctr/authority --approval-name inv --lean $LEAN --inputs "$1" --json; }
echo '-- main fixture shape'; chk "$(cat language/apps/fixtures/inventory-reserve.json)"
echo '-- stock 12 amount 5'; chk '{"stock":12,"amount":5}'
echo '-- stock -1'; chk '{"stock":-1,"amount":5}'
echo '-- missing key'; chk '{"stock":12}'
echo '-- extra key'; chk '{"stock":12,"amount":5,"extra":1}'
echo '-- amount 20 > stock'; chk '{"stock":12,"amount":20}'
echo '# edit' >> ctr/apps/inventory.prm
echo '-- after edit'; chk '{"stock":12,"amount":5}'
EOF
zsh ctr/check.sh; cat language/apps/fixtures/inventory-reserve.json
```
-- main fixture shape
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONTRACT_SCHEMA", "message": "Unexpected or missing contract fields", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}
-- stock 12 amount 5
{"status": "contract_checked", "value": {"$type": "Outcome<I64>", "tag": "Ok", "values": [7]}, "program_hash": "cd7de5532921c04e3431d33cfff7c1243b99d1883dc80dc31d3221457e6287af", "spec_hash": "060ef750c909d534503b507d0e9edf29d701c04495beedc93dea82ec1de6bc77", "proof_applies_to_input": false, "proof_scope": "exact finite input product only"}
-- stock -1
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_REFINEMENT", "message": "Input violates refinement: stock", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}
-- missing key
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONTRACT_SCHEMA", "message": "Unexpected or missing contract fields", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}
-- extra key
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONTRACT_SCHEMA", "message": "Unexpected or missing contract fields", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}
-- amount 20 > stock
{"status": "contract_checked", "value": {"$type": "Outcome<I64>", "tag": "Err", "values": ["insufficient stock"]}, "program_hash": "cd7de5532921c04e3431d33cfff7c1243b99d1883dc80dc31d3221457e6287af", "spec_hash": "060ef750c909d534503b507d0e9edf29d701c04495beedc93dea82ec1de6bc77", "proof_applies_to_input": false, "proof_scope": "exact finite input product only"}
-- after edit
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONTRACT_APPROVAL", "message": "Approval does not match current program_hash", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}
{
  "key": "warehouse",
  "expected": 1,
  "request": {
    "$type": "inventory::Request",
    "tag": "Reserve",
    "values": [
      5
    ]
  }
}
exit=0
```

### [K2] $ rm -rf pkg && /private/tmp/docs_r2/reval_r2/venv/bin/primordial package --source language --output pkg --json | cut -c1-600; echo rc=$?; ls pkg pkg/raw 2>&1 | head; python3 -c "import json; d=json.load(open('pkg/build-receipt.json')); print(list(d.keys())[:12])"; rm -rf pkg2 && /private/tmp/docs_r2/reval_r2/venv/bin/primordial package --source language --output pkg2 --json >/dev/null; /private/tmp/docs_r2/reval_r2/venv/bin/primordial package-compare pkg/build-receipt.json pkg2/build-receipt.json --json | cut -c1-400
```
{"status": "built", "output": "pkg", "epoch": 1792972800, "artifacts": {"primordial_language-0.1.0-py3-none-any.whl": {"sha256": "4bee4e3f456b79d711293fa4cc72f80f70889f6eff352e1796d958848766d184", "bytes": 243391, "members": 77}, "primordial_language-0.1.0.tar.gz": {"sha256": "7ee7e2111e3854a6bca8f225d9a277efcf08e9978385db5be2bf8ebad13d4d5a", "bytes": 231485, "members": 119, "content_sha256": "d38e309d98a7dec84e4f7e0f061cc9a17d821875ba2aa36ce4c9f0bee497185a"}}, "inputs_sha256": "ca844b20d457cb67d7d0bd4c032beb180910d13197d08a59856eb20ec8b3f214", "setuptools": "79.0.1", "interpreter": "3.11.17"}
rc=0
pkg:
build-receipt.json
primordial_language-0.1.0-py3-none-any.whl
primordial_language-0.1.0.tar.gz
raw

pkg/raw:
primordial_language-0.1.0.tar.gz
['artifacts', 'epoch', 'inputs', 'inputs_sha256', 'interpreter', 'kind', 'limits', 'normalization', 'platform', 'raw_sdist_sha256', 'setuptools']
{"status": "identical", "identical": true, "artifact_differences": [], "input_differences": [], "environment_differences": {}, "raw_sdist_identical": false}
exit=0
```

### [W5] $ cd appsrun && export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target && time /private/tmp/docs_r2/reval_r2/venv/bin/primordial compile language/apps/indexer.prm --root language/apps --output indexer-native --json | cut -c1-160; env -i PATH=/nonexistent ./indexer-native --input-file language/apps/fixtures/index.json > native-out.json; echo rc=$?; /private/tmp/docs_r2/reval_r2/venv/bin/primordial run language/apps/indexer.prm --input-file language/apps/fixtures/index.json --json > ref-out.json; python3 -c 'import json; a=json.load(open("native-out.json")); b=json.load(open("ref-out.json")); print("values equal:", a["value"]==b["value"])'; time /private/tmp/docs_r2/reval_r2/venv/bin/primordial compile language/apps/inventory.prm --root language/apps --output inventory-native --json | cut -c1-100; env -i ./inventory-native --input-file language/apps/fixtures/inventory-read.json --store language/out/inventory.sqlite --run-id read-1 --capabilities language/apps/fixtures/capabilities.json; echo; env -i ./inventory-native --input-file language/apps/fixtures/inventory-read.json --store language/out/inventory.sqlite --run-id read-2 --capabilities language/apps/fixtures/capabilities.json; echo; env -i ./inventory-native --input-file language/apps/fixtures/inventory-read.json --store language/out/inventory.sqlite --run-id read-2 --capabilities language/apps/fixtures/capabilities.json --lock language/out/inventory.lock; echo
```
{"status": "compiled", "output": "indexer-native", "format": "primordial-ir-1", "closure_hash": "eaa8ca5b8f7ecf05c291ff89a8dd1509eba9af38ba71a205aca9f0bdcdd54cc
/private/tmp/docs_r2/reval_r2/venv/bin/primordial compile  --root  --output    95.81s user 8.34s system 564% cpu 18.463 total
cut -c1-160  0.00s user 0.00s system 0% cpu 18.462 total
rc=0
values equal: True
{"status": "compiled", "output": "inventory-native", "format": "primordial-ir-1", "closure_hash": "c
/private/tmp/docs_r2/reval_r2/venv/bin/primordial compile  --root  --output    2.44s user 0.47s system 107% cpu 2.703 total
cut -c1-100  0.00s user 0.00s system 0% cpu 2.703 total
{"result":{"$type":"Outcome<inventory::Snapshot>","tag":"Ok","values":[{"$type":"inventory::Snapshot","fields":{"key":"warehouse","operation":"read","stock":7,"version":2}}]},"run_id":"read-1","semantics":"primordial-general-1","status":"complete"}

{"diagnostic":{"code":"E_LOCK_REQUIRED","column":0,"line":0,"message":"A new durable run identity requires --lock with a verified lockfile; run read-2 does not exist in this store and nothing was created","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}

{"result":{"$type":"Outcome<inventory::Snapshot>","tag":"Ok","values":[{"$type":"inventory::Snapshot","fields":{"key":"warehouse","operation":"read","stock":7,"version":2}}]},"run_id":"read-2","semantics":"primordial-general-1","status":"complete"}

exit=0
```

### [K3] $ /private/tmp/docs_r2/reval_r2/venv/bin/python -c 'import setuptools,sys; print(sys.version.split()[0], setuptools.__version__)'; /private/tmp/docs_r2/reval_r2/venv/bin/pip list 2>/dev/null | grep -i setuptools; df -h /private/tmp | tail -1; du -sh /private/tmp/docs_r2/reval_r2 | cut -f1
```
3.11.17 79.0.1
setuptools          79.0.1
/dev/disk3s5   228Gi   197Gi   5.7Gi    98%    2.0M   60M    3%   /System/Volumes/Data
 86M
exit=0
```
