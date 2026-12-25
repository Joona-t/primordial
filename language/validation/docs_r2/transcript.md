# VAL-F-DOCS second trial: raw transcript (2026-10-27)

All commands run with PYTHONPATH unset, using the venv-installed `primordial` (`/private/tmp/docs_r2/venv/bin/primordial`, abbreviated `$P`), from unrelated directories.

## Step 1: build and install (done before the logger existed; recorded verbatim)

```sh
$ rsync -a --exclude out/ --exclude "*.sqlite*" --exclude __pycache__ ~/Documents/primordial/language/ /private/tmp/docs_r2/language/
$ cd /private/tmp/docs_r2/language
$ python3.11 -c "from setuptools import build_meta; build_meta.build_wheel('dist')"
# ... setuptools _Warning: Package primordial.native_src is absent from the packages configuration ... (as the README predicts)
$ ls dist/
primordial_language-0.1.0-py3-none-any.whl
$ python3.11 -m venv /private/tmp/docs_r2/venv
$ /private/tmp/docs_r2/venv/bin/pip install --no-index --no-deps dist/primordial_language-*.whl
Successfully installed primordial-language-0.1.0
$ cd /private/tmp && env -u PYTHONPATH /private/tmp/docs_r2/venv/bin/primordial --version
0.1.0
exit=0
$ env -u PYTHONPATH /private/tmp/docs_r2/venv/bin/primordial --help
# lists 18 subcommands in the choices braces; only fmt, lsp, contract, notices, package, package-compare, store-info, migrate, trace carry one-line descriptions
```

## Step 2: write a new application

```sh
$ env -u PYTHONPATH $P check /private/tmp/docs_r2/app/ledger.prm --json
```
```
{"status": "checked", "module": "ledger", "semantics": "primordial-general-1", "closure_hash": "55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1", "functions": ["ledger::apply", "ledger::fold", "ledger::main", "ledger::persist", "ledger::summary", "money::add", "money::negate", "money::render"], "modules": ["ledger", "money"]}
exit=0
```

```sh
$ env -u PYTHONPATH $P run /private/tmp/docs_r2/app/ledger.prm --input-file /private/tmp/docs_r2/app/entries.json --json
```
```
{"status": "complete", "value": {"$type": "Outcome<Text>", "tag": "Ok", "values": ["balance 9.45 EUR"]}, "semantics": "primordial-general-1", "closure_hash": "55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1"}
exit=0
```

Err path and inline --inputs:

```sh
$ env -u PYTHONPATH $P run /private/tmp/docs_r2/app/ledger.prm --inputs '{"entries":[{"$type":"ledger::Entry","tag":"Deposit","values":[{"$type":"money::Amount","fields":{"cents":100,"currency":"USD"}}]}]}' --json
```
```
{"status": "complete", "value": {"$type": "Outcome<Text>", "tag": "Err", "values": ["currency mismatch: EUR vs USD"]}, "semantics": "primordial-general-1", "closure_hash": "55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1"}
exit=0
```

## Step 3: deliberate type error and repair

Copy of the app with `Note(text)` wrongly used as an I64 amount (`cents: text`):

```sh
$ env -u PYTHONPATH $P check /private/tmp/docs_r2/app_broken/ledger.prm --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_TYPE", "message": "Expected I64, received Text", "severity": "error", "line": 10, "column": 62, "module": "ledger", "source": "/private/tmp/docs_r2/app_broken/ledger.prm", "span": {"start": {"line": 10, "column": 62, "offset": 390}, "end": {"line": 10, "column": 66, "offset": 394}}}}
exit=1
```

```sh
$ env -u PYTHONPATH $P check /private/tmp/docs_r2/app_broken/ledger.prm
```
```
E_TYPE at 10:62: Expected I64, received Text
exit=1
```

Repair following the guide row "E_TYPE expected I64, received Text -> Supply an integer or explicitly parse text and match its Outcome": replace the arm with `match parse_i64(text) { Ok(cents) => money::add(...), Err(reason) => Err<money::Amount>(reason) }`.

```sh
$ env -u PYTHONPATH $P check /private/tmp/docs_r2/app_broken/ledger.prm --json
```
```
{"status": "checked", "module": "ledger", "semantics": "primordial-general-1", "closure_hash": "52d17a55d4a90ec52b436091bab26022a9ab3ef4df8175e63504794dba300db3", "functions": ["ledger::apply", "ledger::fold", "ledger::main", "ledger::persist", "ledger::summary", "money::add", "money::negate", "money::render"], "modules": ["ledger", "money"]}
exit=0
```

```sh
$ env -u PYTHONPATH $P run /private/tmp/docs_r2/app_broken/ledger.prm --input-file /private/tmp/docs_r2/app_broken/entries.json --json
```
```
{"status": "complete", "value": {"$type": "Outcome<Text>", "tag": "Err", "values": ["Invalid I64 text"]}, "semantics": "primordial-general-1", "closure_hash": "52d17a55d4a90ec52b436091bab26022a9ab3ef4df8175e63504794dba300db3"}
exit=0
```

Second deliberate error: drop the `Note` arm (missing union case):

```sh
$ env -u PYTHONPATH $P check /private/tmp/docs_r2/app_broken2/ledger.prm --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_EXHAUSTIVE", "message": "Missing cases: Note", "severity": "error", "line": 7, "column": 10, "module": "ledger", "source": "/private/tmp/docs_r2/app_broken2/ledger.prm", "span": {"start": {"line": 7, "column": 10, "offset": 193}, "end": {"line": 7, "column": 15, "offset": 198}}}}
exit=1
```

Third: wrong import name (import monies;) to see E_IMPORT wording:

```sh
$ env -u PYTHONPATH $P check /private/tmp/docs_r2/app_broken2/ledger.prm --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_IMPORT", "message": "Missing or escaping module", "severity": "error", "line": 0, "column": 0, "module": null, "source": "/private/tmp/docs_r2/app_broken2/ledger.prm", "span": null}}
exit=1
```

Fourth: run the pure entry with --store missing while calling a host op (E_HOST_REQUIRED per guide):

```sh
$ env -u PYTHONPATH $P run /private/tmp/docs_r2/app/ledger.prm --entry persist --input-file /private/tmp/docs_r2/app/entries.json --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_REQUIRED", "message": "remember requires a granted host runtime", "severity": "error", "line": 40, "column": 38, "module": "ledger", "source": "/private/tmp/docs_r2/app/ledger.prm", "span": {"start": {"line": 40, "column": 38, "offset": 1286}, "end": {"line": 40, "column": 46, "offset": 1294}}}}
exit=1
```

## Step 4: native compile and run the binary with an empty environment

The README says to set PRIMORDIAL_CARGO_TARGET_DIR optionally; this machine uses the shared cache at /private/tmp/primordial-native-readiness/target.

```sh
$ cd /private/tmp/docs_r2 && time env -u PYTHONPATH PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target $P compile app/ledger.prm --output ledger-native --json
```
```
{"status": "compiled", "output": "ledger-native", "format": "primordial-ir-1", "closure_hash": "55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1", "semantics": "primordial-general-1", "backend": "rust-aot-erased-1", "binary_sha256": "f420292cc24ef2f4f20092a718a9f132be33f5795c20b58c8f14a00856267caf", "ir_sha256": "5c7b9d5a878aa5834a0a3535b6860d1291c8e3848fbd0f5709b1d3ddc4244b91", "generated_source_sha256": "8d77884c2b55ce7dcc08a81c5e1987b433df0b5ca465ad2569e5d98cf337671d", "runtime_sources_sha256": "5ec399989310f92c70869c088e9f5082d8d33142397a7d680b3c16245ba411e2", "path_remap": {"/private/tmp/docs_r2/venv/lib/python3.11/site-packages/primordial/native_src": "/primordial-build/native_src", "/private/tmp/primordial-native-readiness/target/program-build": "/primordial-build/program", "~/.cargo/registry/src": "/primordial-build/registry"}, "rustflags_channel": "CARGO_ENCODED_RUSTFLAGS", "cleared_environment": [], "notices": {"path": "ledger-native.notices", "status": "complete", "sha256": "52f19d9ee9c3b379440eab9b8e8e5be20a1e4614f6fe4e301f0af261109e784e", "packages": 116, "unresolved": 0}, "toolchain": "rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)"}
  91.38s user 7.58s system 704% cpu 14.038 total
exit=0
```

```sh
$ ls -la /private/tmp/docs_r2/ledger-native /private/tmp/docs_r2/ledger-native.notices | head -20
```
```
-rwxr-xr-x@ 1 joona  wheel  4521968 Oct 27 05:50 /private/tmp/docs_r2/ledger-native

/private/tmp/docs_r2/ledger-native.notices:
total 216
drwxr-xr-x@ 123 joona  wheel   3936 Oct 27 05:50 .
drwxr-xr-x@  12 joona  wheel    384 Oct 27 05:50 ..
-rw-r--r--@   1 joona  wheel  11358 Oct 27 05:50 LICENSE
-rw-r--r--@   1 joona  wheel   2179 Oct 27 05:50 NOTICE
-rw-r--r--@   1 joona  wheel  14650 Oct 27 05:50 THIRD-PARTY-NOTICES.md
drwxr-xr-x@   4 joona  wheel    128 Oct 27 05:50 ahash-0.8.12
drwxr-xr-x@   4 joona  wheel    128 Oct 27 05:50 base64-0.21.7
drwxr-xr-x@   4 joona  wheel    128 Oct 27 05:50 bitflags-1.3.2
drwxr-xr-x@   4 joona  wheel    128 Oct 27 05:50 bitflags-2.13.0
drwxr-xr-x@   4 joona  wheel    128 Oct 27 05:50 block-buffer-0.10.4
drwxr-xr-x@   3 joona  wheel     96 Oct 27 05:50 bytes-1.11.1
drwxr-xr-x@   4 joona  wheel    128 Oct 27 05:50 cfg-if-1.0.4
drwxr-xr-x@   4 joona  wheel    128 Oct 27 05:50 core-foundation-0.10.1
drwxr-xr-x@   4 joona  wheel    128 Oct 27 05:50 core-foundation-0.9.4
drwxr-xr-x@   4 joona  wheel    128 Oct 27 05:50 core-foundation-sys-0.8.7
drwxr-xr-x@   4 joona  wheel    128 Oct 27 05:50 cpufeatures-0.2.17
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -i PATH=/nonexistent ./ledger-native --inputs '{"entries":[{"$type":"ledger::Entry","tag":"Deposit","values":[{"$type":"money::Amount","fields":{"cents":1250,"currency":"EUR"}}]},{"$type":"ledger::Entry","tag":"Withdrawal","values":[{"$type":"money::Amount","fields":{"cents":305,"currency":"EUR"}}]}]}'
```
```
{"closure_hash":"55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1","semantics":"primordial-general-1","status":"complete","value":{"$type":"Outcome<Text>","tag":"Ok","values":["balance 9.45 EUR"]}}
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -i ./ledger-native --input-file app/entries.json; echo rc=$?
```
```
{"closure_hash":"55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1","semantics":"primordial-general-1","status":"complete","value":{"$type":"Outcome<Text>","tag":"Ok","values":["balance 9.45 EUR"]}}
rc=0
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -i ./ledger-native --help; echo rc=$?
```
```
{"diagnostic":{"code":"E_ARGUMENT","column":0,"line":0,"message":"Unknown or incomplete option --help","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
rc=1
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -i ./ledger-native; echo rc=$?
```
```
{"diagnostic":{"code":"E_INPUT","column":1,"line":32,"message":"Input object must match entry parameter names exactly","module":"ledger","schema":"primordial-diagnostic-1","severity":"error","source":"primordial-source://55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1/ledger.prm","span":{"end":{"column":5,"line":32,"offset":963},"start":{"column":1,"line":32,"offset":959}}},"status":"error"}
rc=1
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -i ./ledger-native --inputs '{"entries":[true]}'; echo rc=$?
```
```
{"diagnostic":{"code":"E_INPUT_TYPE","column":1,"line":32,"message":"Runtime value does not match ledger::Entry","module":"ledger","schema":"primordial-diagnostic-1","severity":"error","source":"primordial-source://55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1/ledger.prm","span":{"end":{"column":5,"line":32,"offset":963},"start":{"column":1,"line":32,"offset":959}}},"status":"error"}
rc=1
exit=0
```

Durable run under the binary with no grants, then with --allow (pause), then resume under the reference CLI (README: "A run paused by the binary resumes under the reference CLI"):

```sh
$ cd /private/tmp/docs_r2 && env -i ./ledger-native --entry persist --input-file app/entries.json --store out/native.sqlite --run-id native-1; echo rc=$?
```
```
{"diagnostic":{"code":"E_PERMISSION","column":0,"line":0,"message":"Host has not granted: outbox.write, store.read, store.write","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
rc=1
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -i ./ledger-native --entry persist --input-file app/entries.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write; echo rc=$?
```
```
{"result":null,"run_id":"native-1","semantics":"primordial-general-1","status":"paused"}
rc=0
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P run app/ledger.prm --entry persist --input-file app/entries.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write --json
```
```
{"status": "complete", "run_id": "native-1", "result": {"$type": "Outcome<Receipt>", "tag": "Ok", "values": [{"$opaque": "Receipt", "id": "9b6b19a4a2fe8e6819094e18c849a07061a77caa888848a89102c295af650a62"}]}, "semantics": "primordial-general-1"}
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -i ./ledger-native --entry persist --input-file app/entries.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write; echo rc=$?
```
```
{"result":{"$type":"Outcome<Receipt>","tag":"Ok","values":[{"$opaque":"Receipt","id":"9b6b19a4a2fe8e6819094e18c849a07061a77caa888848a89102c295af650a62"}]},"run_id":"native-1","semantics":"primordial-general-1","status":"complete"}
rc=0
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -i ./ledger-native runtime-inspect --store out/native.sqlite --run-id native-1 | head -c 1500; echo; echo rc=$?
```
```
{"children":[],"events":[{"address":"entry:ledger::persist/ledger:1286:0","input_hash":"ac63218cd225e867bffa0499d7d35cedf8ac8e0ff9af5bc430e076db23ee3a44","op":"remember","result":"{\"$opaque\":\"Artifact<Text>\",\"id\":\"sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e\"}","run":"native-1"},{"address":"entry:ledger::persist/ledger:1327:0","input_hash":"4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945","op":"checkpoint","result":"null","run":"native-1"},{"address":"entry:ledger::persist/ledger:1366:0","input_hash":"9d3ad269a369270206f08a9487db1697fc688e38bda591f227a9655965e51677","op":"publish","result":"{\"$opaque\":\"Receipt\",\"id\":\"9b6b19a4a2fe8e6819094e18c849a07061a77caa888848a89102c295af650a62\"}","run":"native-1"}],"intents":[],"outbox":[{"address":"entry:ledger::persist/ledger:1366:0","artifact":"sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e","run":"native-1","text":"balance 9.45 EUR"}],"provider_receipts":[],"provider_uncertain":[],"reconciliations":[],"run":{"id":"native-1","identity":"{\"adapter\":\"extractive-stub-v1\",\"closure_hash\":\"55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1\",\"entry\":\"persist\",\"inputs\":{\"entries\":[{\"$type\":\"ledger::Entry\",\"tag\":\"Deposit\",\"values\":[{\"$type\":\"money::Amount\",\"fields\":{\"cents\":1250,\"currency\":\"EUR\"}}]},{\"$type\":\"ledger::Entry\",\"tag\":\"Note\",\"values\":[\"rent share\"]},{\"$type\":\"ledger::Entry\",\"tag\":
rc=0
exit=0
```

## Step 5: durable run with pause, resume, replay; runtime-inspect and trace

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P run app/ledger.prm --entry persist --input-file app/entries.json --store out/ledger.sqlite --run-id ledger-1 --json; echo rc=$?
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PERMISSION", "message": "Host has not granted: outbox.write, store.read, store.write", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/ledger.prm", "span": null}}
rc=1
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P run app/ledger.prm --entry persist --input-file app/entries.json --store out/ledger.sqlite --run-id ledger-1 --allow store.read,store.write,outbox.write --json; echo rc=$?
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_REQUIRED", "message": "A new durable run identity requires --lock with a verified lockfile; run ledger-1 does not exist in this store and nothing was created", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/ledger.prm", "span": null}}
rc=1
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P run app/ledger.prm --entry persist --input-file app/entries.json --store out/ledger.sqlite --run-id ledger-1 --allow store.read,store.write,outbox.write --json; echo rc=$?
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_REQUIRED", "message": "A new durable run identity requires --lock with a verified lockfile; run ledger-1 does not exist in this store and nothing was created", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/ledger.prm", "span": null}}
rc=1
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P run app/ledger.prm --entry persist --input-file app/entries.json --store out/ledger.sqlite --run-id ledger-1 --allow store.read,store.write,outbox.write --json; echo rc=$?
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_REQUIRED", "message": "A new durable run identity requires --lock with a verified lockfile; run ledger-1 does not exist in this store and nothing was created", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/ledger.prm", "span": null}}
rc=1
exit=0
```

Changed input under the same run ID (README: E_RUN_MISMATCH):

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P run app/ledger.prm --entry persist --inputs '{"entries":[]}' --store out/ledger.sqlite --run-id ledger-1 --allow store.read,store.write,outbox.write --json; echo rc=$?
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_REQUIRED", "message": "A new durable run identity requires --lock with a verified lockfile; run ledger-1 does not exist in this store and nothing was created", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/ledger.prm", "span": null}}
rc=1
exit=0
```

Inspection commands:

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P runtime-inspect --store out/ledger.sqlite --run-id ledger-1 --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "unable to open database file", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
exit=1
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P inspect --store out/ledger.sqlite --run-id ledger-1 --json; echo rc=$?
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "unable to open database file", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
rc=1
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P trace --store out/ledger.sqlite --run-id ledger-1
```
```
E_HOST_IO at 0:0: Store does not exist: out/ledger.sqlite
exit=1
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P trace --store out/ledger.sqlite --run-id ledger-1 --source app/ledger.prm
```
```
E_HOST_IO at 0:0: Store does not exist: out/ledger.sqlite
exit=1
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P trace --store out/ledger.sqlite --run-id ledger-1 --source app/ledger.prm --show-bodies --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "Store does not exist: out/ledger.sqlite", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
exit=1
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P trace --store out/ledger.sqlite --run-id ledger-1 --source app_broken/ledger.prm | head -5
```
```
E_HOST_IO at 0:0: Store does not exist: out/ledger.sqlite
exit=0
```

A paused run seen by trace (new run ID, first invocation only):

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P run app/ledger.prm --entry persist --input-file app/entries.json --store out/ledger.sqlite --run-id ledger-2 --allow store.read,store.write,outbox.write --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_REQUIRED", "message": "A new durable run identity requires --lock with a verified lockfile; run ledger-2 does not exist in this store and nothing was created", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/ledger.prm", "span": null}}
exit=1
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P trace --store out/ledger.sqlite --run-id ledger-2 --source app/ledger.prm
```
```
E_HOST_IO at 0:0: Store does not exist: out/ledger.sqlite
exit=1
```

## Step 5 (continued): reproducing the documented durable walkthroughs literally

`run --help` of the installed CLI, to look for any mention of the lock requirement:

```sh
$ cd /private/tmp && env -u PYTHONPATH $P run --help
```
```
usage: primordial run [-h] [--json] [--root ROOT]
                      [--foreign-registry FOREIGN_REGISTRY] [--lock LOCK]
                      [--store STORE] [--run-id RUN_ID] [--allow ALLOW]
                      [--stop-after STOP_AFTER] [--entry ENTRY]
                      [--inputs INPUTS | --input-file INPUT_FILE]
                      [--fuel FUEL] [--depth-limit DEPTH_LIMIT]
                      [--capabilities CAPABILITIES] [--provider {stub,claude}]
                      [--max-calls MAX_CALLS]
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
  --depth-limit DEPTH_LIMIT
                        Function recursion bound 1..256, reached before any
                        host stack limit
  --capabilities CAPABILITIES
                        Host JSON capability map (grants/files/root/mailboxes)
  --provider {stub,claude}
  --max-calls MAX_CALLS
  --max-output-bytes MAX_OUTPUT_BYTES
  --timeout TIMEOUT
exit=0
```

README "Durable general programs": notes.prm exactly as printed, commands exactly as printed (python3.11 in place of python3, PYTHONPATH pointing at the checkout copy):

```sh
$ cd /private/tmp/docs_r2/readme_notes && mkdir -p out && env -u PYTHONPATH $P run notes.prm --entry persist --inputs '{"title":"groceries","body":"milk"}' --store out/notes.sqlite --run-id notes-1 --allow store.read,store.write,outbox.write --json; echo rc=$?; ls out/
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_REQUIRED", "message": "A new durable run identity requires --lock with a verified lockfile; run notes-1 does not exist in this store and nothing was created", "severity": "error", "line": 0, "column": 0, "module": null, "source": "notes.prm", "span": null}}
rc=1
exit=0
```

Same, via the checkout form `export PYTHONPATH=language; python3 -m primordial ...` from the copied checkout root:

```sh
$ cd /private/tmp/docs_r2 && PYTHONPATH=language ~/.local/bin/python3.11 -m primordial run readme_notes/notes.prm --entry persist --inputs '{"title":"groceries","body":"milk"}' --store readme_notes/out/notes.sqlite --run-id notes-1 --allow store.read,store.write,outbox.write --json; echo rc=$?
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_REQUIRED", "message": "A new durable run identity requires --lock with a verified lockfile; run notes-1 does not exist in this store and nothing was created", "severity": "error", "line": 0, "column": 0, "module": null, "source": "readme_notes/notes.prm", "span": null}}
rc=1
exit=0
```

apps/README "Durable inventory service", first command as printed:

```sh
$ cd /private/tmp/docs_r2 && mkdir -p language/out && PYTHONPATH=language ~/.local/bin/python3.11 -m primordial run language/apps/inventory.prm --input-file language/apps/fixtures/inventory-add.json --store language/out/inventory.sqlite --run-id add-1 --capabilities language/apps/fixtures/capabilities.json --json; echo rc=$?
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_REQUIRED", "message": "A new durable run identity requires --lock with a verified lockfile; run add-1 does not exist in this store and nothing was created", "severity": "error", "line": 0, "column": 0, "module": null, "source": "language/apps/inventory.prm", "span": null}}
rc=1
exit=0
```

apps/README "Local document indexer" (no store), as printed:

```sh
$ cd /private/tmp/docs_r2 && PYTHONPATH=language ~/.local/bin/python3.11 -m primordial run language/apps/indexer.prm --input-file language/apps/fixtures/index.json --json | head -c 600; echo
```
```
{"status": "complete", "value": {"$type": "Outcome<indexer::Index>", "tag": "Ok", "values": [{"$type": "indexer::Index", "fields": {"documents": [{"$type": "indexer::Document", "fields": {"id": "doc-a", "text": "green \ud83d\udf02"}}, {"$type": "indexer::Document", "fields": {"id": "doc-c", "text": "green red"}}], "postings": [{"$type": "indexer::Posting", "fields": {"term": "green", "documents": ["doc-a", "doc-c"]}}, {"$type": "indexer::Posting", "fields": {"term": "\ud83d\udf02", "documents": ["doc-a"]}}, {"$type": "indexer::Posting", "fields": {"term": "red", "documents": ["doc-c"]}}], "que
exit=0
```

README "Run the v0.1 example", as printed:

```sh
$ cd /private/tmp/docs_r2 && PYTHONPATH=language ~/.local/bin/python3.11 -m primordial check language/examples/remembrance.prm --json; PYTHONPATH=language ~/.local/bin/python3.11 -m primordial run language/examples/remembrance.prm --store language/out/remembrance.sqlite --run-id remembrance --allow store.read,store.write,model.call,outbox.write --json; echo rc=$?
```
```
{"status": "checked", "task": "remembrance", "version": "0.1.0", "effects": ["model.call", "outbox.write", "store.read", "store.write"], "steps": 8, "source_hash": "a9562456f9aa60d3e57f07347629c6fb6f47f65e99a5a100d68f8a44736e85f7"}
{"status": "paused", "run_id": "remembrance", "completed_steps": 4, "total_steps": 8, "result": null}
rc=0
exit=0
```

README "Run a general program" collections walkthrough and the E_INPUT_TYPE claim:

```sh
$ cd /private/tmp/docs_r2 && PYTHONPATH=language ~/.local/bin/python3.11 -m primordial run language/examples/general/collections.prm --inputs '{"input":[1,2,3]}' --json; PYTHONPATH=language ~/.local/bin/python3.11 -m primordial run language/examples/general/collections.prm --inputs '{"input":[1,true,3]}' --json; echo rc=$?
```
```
{"status": "complete", "value": 6, "semantics": "primordial-general-1", "closure_hash": "cfca29989c253defabffefa4f9229223811f15916c7faa3b9586fc3eaa7fd570"}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_INPUT_TYPE", "message": "Runtime value does not match I64", "severity": "error", "line": 11, "column": 1, "module": "collections", "source": "language/examples/general/collections.prm", "span": {"start": {"line": 11, "column": 1, "offset": 278}, "end": {"line": 11, "column": 5, "offset": 282}}}}
rc=1
exit=0
```

Does the apps walkthrough work once a lock is added (not documented there)?

```sh
$ cd /private/tmp/docs_r2 && PYTHONPATH=language ~/.local/bin/python3.11 -m primordial lock language/apps/inventory.prm --json; PYTHONPATH=language ~/.local/bin/python3.11 -m primordial run language/apps/inventory.prm --input-file language/apps/fixtures/inventory-add.json --store language/out/inventory.sqlite --run-id add-1 --capabilities language/apps/fixtures/capabilities.json --lock language/apps/primordial.lock --json; echo rc=$?; PYTHONPATH=language ~/.local/bin/python3.11 -m primordial run language/apps/inventory.prm --input-file language/apps/fixtures/inventory-add.json --store language/out/inventory.sqlite --run-id add-1 --capabilities language/apps/fixtures/capabilities.json --lock language/apps/primordial.lock --json; echo rc=$?
```
```
{"status": "created", "lockfile": "language/apps/primordial.lock", "lock_hash": "9e5ff68ce9e21e0a6e7f8d671e5ce801dc9f5646c56788b4cdbeada65ccbb148", "closure_hash": "d32a091019fc77f9d3eeaaf22a4c64430b83dc26de08d43cedf0dc0c1c1b8e05", "modules": ["apputil", "inventory"], "added": ["apputil", "inventory"], "removed": [], "changed": []}
{"status": "paused", "run_id": "add-1", "result": null, "semantics": "primordial-general-1"}
rc=0
{"status": "complete", "run_id": "add-1", "result": {"$type": "Outcome<inventory::Snapshot>", "tag": "Ok", "values": [{"$type": "inventory::Snapshot", "fields": {"key": "warehouse", "stock": 12, "version": 1, "operation": "add"}}]}, "semantics": "primordial-general-1"}
rc=0
exit=0
```

## Step 5 (redo with --lock): pause, resume, replay, then runtime-inspect and trace

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P lock app/ledger.prm --json
```
```
{"status": "created", "lockfile": "app/primordial.lock", "lock_hash": "a8161a16e2ec02d117f30ecc86fb11a66cb2054da00e83b472bcf8c237737464", "closure_hash": "55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1", "modules": ["ledger", "money"], "added": ["ledger", "money"], "removed": [], "changed": []}
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P run app/ledger.prm --entry persist --input-file app/entries.json --store out/ledger.sqlite --run-id ledger-1 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json; echo rc=$?
```
```
{"status": "paused", "run_id": "ledger-1", "result": null, "semantics": "primordial-general-1"}
rc=0
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P run app/ledger.prm --entry persist --input-file app/entries.json --store out/ledger.sqlite --run-id ledger-1 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json; echo rc=$?
```
```
{"status": "complete", "run_id": "ledger-1", "result": {"$type": "Outcome<Receipt>", "tag": "Ok", "values": [{"$opaque": "Receipt", "id": "4f7619c61fc1abd774101a1493fe8c98626f62a0a51f3e3c95fc814cc92e83d1"}]}, "semantics": "primordial-general-1"}
rc=0
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P run app/ledger.prm --entry persist --input-file app/entries.json --store out/ledger.sqlite --run-id ledger-1 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json; echo rc=$?
```
```
{"status": "complete", "run_id": "ledger-1", "result": {"$type": "Outcome<Receipt>", "tag": "Ok", "values": [{"$opaque": "Receipt", "id": "4f7619c61fc1abd774101a1493fe8c98626f62a0a51f3e3c95fc814cc92e83d1"}]}, "semantics": "primordial-general-1"}
rc=0
exit=0
```

Is --lock needed to resume an existing run?

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P run app/ledger.prm --entry persist --input-file app/entries.json --store out/ledger.sqlite --run-id ledger-1 --allow store.read,store.write,outbox.write --json; echo rc=$?
```
```
{"status": "complete", "run_id": "ledger-1", "result": {"$type": "Outcome<Receipt>", "tag": "Ok", "values": [{"$opaque": "Receipt", "id": "4f7619c61fc1abd774101a1493fe8c98626f62a0a51f3e3c95fc814cc92e83d1"}]}, "semantics": "primordial-general-1"}
rc=0
exit=0
```

Changed input under the same run ID (README: E_RUN_MISMATCH):

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P run app/ledger.prm --entry persist --inputs '{"entries":[]}' --store out/ledger.sqlite --run-id ledger-1 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json; echo rc=$?
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_RUN_MISMATCH", "message": "Run source/modules/inputs/entry/semantics/adapter differ", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/ledger.prm", "span": null}}
rc=1
exit=0
```

Inspection commands:

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P runtime-inspect --store out/ledger.sqlite --run-id ledger-1 --json
```
```
{"run": {"id": "ledger-1", "identity": "{\"adapter\":\"extractive-stub-v1\",\"closure_hash\":\"55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1\",\"entry\":\"persist\",\"inputs\":{\"entries\":[{\"$type\":\"ledger::Entry\",\"tag\":\"Deposit\",\"values\":[{\"$type\":\"money::Amount\",\"fields\":{\"cents\":1250,\"currency\":\"EUR\"}}]},{\"$type\":\"ledger::Entry\",\"tag\":\"Note\",\"values\":[\"rent share\"]},{\"$type\":\"ledger::Entry\",\"tag\":\"Withdrawal\",\"values\":[{\"$type\":\"money::Amount\",\"fields\":{\"cents\":305,\"currency\":\"EUR\"}}]}]},\"semantics\":\"primordial-general-1\"}", "result": "{\"$type\":\"Outcome<Receipt>\",\"tag\":\"Ok\",\"values\":[{\"$opaque\":\"Receipt\",\"id\":\"4f7619c61fc1abd774101a1493fe8c98626f62a0a51f3e3c95fc814cc92e83d1\"}]}"}, "events": [{"run": "ledger-1", "address": "entry:ledger::persist/ledger:1286:0", "op": "remember", "input_hash": "ac63218cd225e867bffa0499d7d35cedf8ac8e0ff9af5bc430e076db23ee3a44", "result": "{\"$opaque\":\"Artifact<Text>\",\"id\":\"sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e\"}"}, {"run": "ledger-1", "address": "entry:ledger::persist/ledger:1327:0", "op": "checkpoint", "input_hash": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945", "result": "null"}, {"run": "ledger-1", "address": "entry:ledger::persist/ledger:1366:0", "op": "publish", "input_hash": "9d3ad269a369270206f08a9487db1697fc688e38bda591f227a9655965e51677", "result": "{\"$opaque\":\"Receipt\",\"id\":\"4f7619c61fc1abd774101a1493fe8c98626f62a0a51f3e3c95fc814cc92e83d1\"}"}], "intents": [], "provider_receipts": [], "reconciliations": [], "outbox": [{"run": "ledger-1", "address": "entry:ledger::persist/ledger:1366:0", "artifact": "sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e", "text": "balance 9.45 EUR"}], "children": [], "uncertain": [], "provider_uncertain": []}
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P inspect --store out/ledger.sqlite --run-id ledger-1 --json; echo rc=$?
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_STORE_SCHEMA", "message": "Store schema is not Primordial Core v1", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
rc=1
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P trace --store out/ledger.sqlite --run-id ledger-1; echo rc=$?
```
```
run ledger-1  store out/ledger.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 9af91492bc52abd8…)
status: complete (ok) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=55ae46d3b02af17e…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['entries'] sha256=d652b8372427d5db…
result: Outcome<Receipt>::Ok(Receipt 4f7619c61fc1abd774101a1493fe8c98626f62a0a51f3e3c95fc814cc92e83d1)
calls (3 journaled, 0 uncertain):
    0  remember         entry:ledger::persist/ledger:1286:0  in=ac63218cd225…  -> Artifact<Text> sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e
    1  checkpoint       entry:ledger::persist/ledger:1327:0  in=4f53cda18c2b…  -> Unit
    2  publish          entry:ledger::persist/ledger:1366:0  in=9d3ad269a369…  -> Receipt 4f7619c61fc1abd774101a1493fe8c98626f62a0a51f3e3c95fc814cc92e83d1
artifacts (1 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
  sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e  integrity=ok  bytes=16  sources=0
outbox (1):
  entry:ledger::persist/ledger:1366:0  artifact=sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e  bytes=16  sha256=f797efb5733df418…
children (0):
provider receipts (0; environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)):
source: not provided (pass --source FILE [--root R] to map addresses)
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote no row.
rc=0
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P trace --store out/ledger.sqlite --run-id ledger-1 --source app/ledger.prm; echo rc=$?
```
```
run ledger-1  store out/ledger.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 9af91492bc52abd8…)
status: complete (ok) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=55ae46d3b02af17e…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['entries'] sha256=d652b8372427d5db…
result: Outcome<Receipt>::Ok(Receipt 4f7619c61fc1abd774101a1493fe8c98626f62a0a51f3e3c95fc814cc92e83d1)
calls (3 journaled, 0 uncertain):
    0  remember         entry:ledger::persist/ledger:1286:0  in=ac63218cd225…  -> Artifact<Text> sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e
        ledger:40:38  let evidence: Artifact<Text> = remember(text);
    1  checkpoint       entry:ledger::persist/ledger:1327:0  in=4f53cda18c2b…  -> Unit
        ledger:41:26  let paused: Unit = checkpoint();
    2  publish          entry:ledger::persist/ledger:1366:0  in=9d3ad269a369…  -> Receipt 4f7619c61fc1abd774101a1493fe8c98626f62a0a51f3e3c95fc814cc92e83d1
        ledger:42:26  return Ok<Receipt>(publish(evidence));
artifacts (1 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
  sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e  integrity=ok  bytes=16  sources=0
outbox (1):
  entry:ledger::persist/ledger:1366:0  artifact=sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e  bytes=16  sha256=f797efb5733df418…
children (0):
provider receipts (0; environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)):
source: matched 55ae46d3b02af17e…
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote no row.
rc=0
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P trace --store out/ledger.sqlite --run-id ledger-1 --source app/ledger.prm --show-bodies --json; echo rc=$?
```
```
{"status": "complete", "status_reason": "g_runs.result is recorded", "outcome": "ok", "run": {"id": "ledger-1", "identity": {"semantics": "primordial-general-1", "closure_hash": "55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1", "entry": "persist", "adapter": "extractive-stub-v1", "inputs": {"keys": ["entries"], "sha256": "d652b8372427d5db73aeef6e11453393bf19bab84071f047cf6b6d004004ea7e", "value": {"entries": [{"$type": "ledger::Entry", "tag": "Deposit", "values": [{"$type": "money::Amount", "fields": {"cents": 1250, "currency": "EUR"}}]}, {"$type": "ledger::Entry", "tag": "Note", "values": ["rent share"]}, {"$type": "ledger::Entry", "tag": "Withdrawal", "values": [{"$type": "money::Amount", "fields": {"cents": 305, "currency": "EUR"}}]}]}}}, "result": {"kind": "variant", "type": "Outcome<Receipt>", "tag": "Ok", "values": [{"kind": "opaque", "type": "Receipt", "id": "4f7619c61fc1abd774101a1493fe8c98626f62a0a51f3e3c95fc814cc92e83d1"}]}}, "calls": [{"index": 0, "state": "complete", "op": "remember", "address": "entry:ledger::persist/ledger:1286:0", "input_hash": "ac63218cd225e867bffa0499d7d35cedf8ac8e0ff9af5bc430e076db23ee3a44", "result": {"kind": "opaque", "type": "Artifact<Text>", "id": "sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e"}, "source": {"module": "ledger", "line": 40, "column": 38, "text": "let evidence: Artifact<Text> = remember(text);", "stack": []}}, {"index": 1, "state": "complete", "op": "checkpoint", "address": "entry:ledger::persist/ledger:1327:0", "input_hash": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945", "result": {"kind": "unit"}, "source": {"module": "ledger", "line": 41, "column": 26, "text": "let paused: Unit = checkpoint();", "stack": []}}, {"index": 2, "state": "complete", "op": "publish", "address": "entry:ledger::persist/ledger:1366:0", "input_hash": "9d3ad269a369270206f08a9487db1697fc688e38bda591f227a9655965e51677", "result": {"kind": "opaque", "type": "Receipt", "id": "4f7619c61fc1abd774101a1493fe8c98626f62a0a51f3e3c95fc814cc92e83d1"}, "source": {"module": "ledger", "line": 42, "column": 26, "text": "return Ok<Receipt>(publish(evidence));", "stack": []}}], "uncertain": [], "artifacts": [{"id": "sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e", "bytes": 16, "chars": 16, "text_sha256": "f797efb5733df418f3ad2cb4bf42f2ba5e5b626955efb299e7600c92abd0926b", "sources": [], "integrity": "ok", "text": "balance 9.45 EUR"}], "outbox": [{"address": "entry:ledger::persist/ledger:1366:0", "artifact": "sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e", "kind": "text", "chars": 16, "bytes": 16, "sha256": "f797efb5733df418f3ad2cb4bf42f2ba5e5b626955efb299e7600c92abd0926b", "text": "balance 9.45 EUR"}], "children": [], "provider_receipts": [], "reconciliations": [], "source": {"status": "matched", "closure_hash": "55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1", "entry_module": "ledger", "modules": ["ledger", "money"]}, "store": {"path": "out/ledger.sqlite", "schema": 2, "format": "primordial-general-2", "mode": "ro", "journal": "rollback", "file_sha256": "9af91492bc52abd8f834c4bc91d87c87bacbd083ac0b47b02643451af2065078"}, "visibility": {"bodies": "shown", "receipts": "environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)"}, "notes": ["The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.", "This trace read one run with a read-only connection; it replayed nothing and wrote no row."]}
rc=0
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P trace --store out/ledger.sqlite --run-id ledger-1 --source app_broken/ledger.prm; echo rc=$?
```
```
run ledger-1  store out/ledger.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 9af91492bc52abd8…)
status: complete (ok) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=55ae46d3b02af17e…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['entries'] sha256=d652b8372427d5db…
result: Outcome<Receipt>::Ok(Receipt 4f7619c61fc1abd774101a1493fe8c98626f62a0a51f3e3c95fc814cc92e83d1)
calls (3 journaled, 0 uncertain):
    0  remember         entry:ledger::persist/ledger:1286:0  in=ac63218cd225…  -> Artifact<Text> sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e
    1  checkpoint       entry:ledger::persist/ledger:1327:0  in=4f53cda18c2b…  -> Unit
    2  publish          entry:ledger::persist/ledger:1366:0  in=9d3ad269a369…  -> Receipt 4f7619c61fc1abd774101a1493fe8c98626f62a0a51f3e3c95fc814cc92e83d1
artifacts (1 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
  sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e  integrity=ok  bytes=16  sources=0
outbox (1):
  entry:ledger::persist/ledger:1366:0  artifact=sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e  bytes=16  sha256=f797efb5733df418…
children (0):
provider receipts (0; environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)):
source: source does not match this run — no mapping given
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote no row.
rc=0
exit=0
```

A paused run seen by trace (new run ID, first invocation only):

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P run app/ledger.prm --entry persist --input-file app/entries.json --store out/ledger.sqlite --run-id ledger-2 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json
```
```
{"status": "paused", "run_id": "ledger-2", "result": null, "semantics": "primordial-general-1"}
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P trace --store out/ledger.sqlite --run-id ledger-2 --source app/ledger.prm; echo rc=$?
```
```
run ledger-2  store out/ledger.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 deba5450901aff15…)
status: paused — no result recorded and the last journaled call is a checkpoint; a resumed run that failed before its next call looks the same
identity: semantics=primordial-general-1  closure_hash=55ae46d3b02af17e…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['entries'] sha256=d652b8372427d5db…
calls (2 journaled, 0 uncertain):
    0  remember         entry:ledger::persist/ledger:1286:0  in=ac63218cd225…  -> Artifact<Text> sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e
        ledger:40:38  let evidence: Artifact<Text> = remember(text);
    1  checkpoint       entry:ledger::persist/ledger:1327:0  in=4f53cda18c2b…  -> Unit
        ledger:41:26  let paused: Unit = checkpoint();
artifacts (1 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
  sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e  integrity=ok  bytes=16  sources=0
outbox (0):
children (0):
provider receipts (0; environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)):
source: matched 55ae46d3b02af17e…
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote no row.
rc=0
exit=0
```

The compiled binary with --lock (undocumented; does it accept it?):

```sh
$ cd /private/tmp/docs_r2 && env -i ./ledger-native --entry persist --input-file app/entries.json --store out/native.sqlite --run-id native-2 --allow store.read,store.write,outbox.write --lock app/primordial.lock; echo rc=$?
```
```
{"diagnostic":{"code":"E_ARGUMENT","column":0,"line":0,"message":"Unknown or incomplete option --lock","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
rc=1
exit=0
```

## Step 6: lockfile, verification, tampered module rejected

Work on a copy of the app so the lock test does not disturb the durable-run app.

```sh
$ cd /private/tmp && env -u PYTHONPATH $P lock /private/tmp/docs_r2/app_lock/ledger.prm; echo rc=$?
```
```
{
  "status": "created",
  "lockfile": "/private/tmp/docs_r2/app_lock/primordial.lock",
  "lock_hash": "a8161a16e2ec02d117f30ecc86fb11a66cb2054da00e83b472bcf8c237737464",
  "closure_hash": "55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1",
  "modules": [
    "ledger",
    "money"
  ],
  "added": [
    "ledger",
    "money"
  ],
  "removed": [],
  "changed": []
}
rc=0
exit=0
```

```sh
$ ls /private/tmp/docs_r2/app_lock/; cat /private/tmp/docs_r2/app_lock/primordial.lock
```
```
entries.json
ledger.prm
money.prm
primordial.lock
{"closure_hash":"55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1","entry":"ledger","entry_path":"ledger.prm","lock_hash":"a8161a16e2ec02d117f30ecc86fb11a66cb2054da00e83b472bcf8c237737464","modules":{"ledger":{"bytes":1399,"imports":["money"],"path":"ledger.prm","sha256":"1a5b1c7c0f448807390035e1071cc83223edf1dec1034e90117cb92c2f4df5f0"},"money":{"bytes":780,"imports":[],"path":"money.prm","sha256":"a85122c678ef4ef11f581e81674612082268ed832e7a124b6fcf569e77269a71"}},"schema":"primordial-lock-1","semantics":"primordial-general-1"}
exit=0
```

```sh
$ cd /private/tmp && env -u PYTHONPATH $P check /private/tmp/docs_r2/app_lock/ledger.prm --lock /private/tmp/docs_r2/app_lock/primordial.lock --json; echo rc=$?
```
```
{"status": "checked", "module": "ledger", "semantics": "primordial-general-1", "closure_hash": "55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1", "functions": ["ledger::apply", "ledger::fold", "ledger::main", "ledger::persist", "ledger::summary", "money::add", "money::negate", "money::render"], "modules": ["ledger", "money"]}
rc=0
exit=0
```

```sh
$ cd /private/tmp && env -u PYTHONPATH $P run /private/tmp/docs_r2/app_lock/ledger.prm --lock /private/tmp/docs_r2/app_lock/primordial.lock --input-file /private/tmp/docs_r2/app_lock/entries.json --json; echo rc=$?
```
```
{"status": "complete", "value": {"$type": "Outcome<Text>", "tag": "Ok", "values": ["balance 9.45 EUR"]}, "semantics": "primordial-general-1", "closure_hash": "55ae46d3b02af17e5a9ef3cf38dec1a4dc7b283293780f9b7c353d39d71d75a1"}
rc=0
exit=0
```

Tamper with the imported module (change render to drop the currency):

```sh
$ sed -i "" "s/text_concat(\" \", a.currency)/\"\"/" /private/tmp/docs_r2/app_lock/money.prm && grep -n "frac)" /private/tmp/docs_r2/app_lock/money.prm
```
```
21:  return text_concat(text_concat(text_concat(i64_text(whole), "."), frac), "");
exit=0
```

```sh
$ cd /private/tmp && env -u PYTHONPATH $P check /private/tmp/docs_r2/app_lock/ledger.prm --lock /private/tmp/docs_r2/app_lock/primordial.lock --json; echo rc=$?
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module money has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "/private/tmp/docs_r2/app_lock/ledger.prm", "span": null}}
rc=1
exit=0
```

```sh
$ cd /private/tmp && env -u PYTHONPATH $P run /private/tmp/docs_r2/app_lock/ledger.prm --lock /private/tmp/docs_r2/app_lock/primordial.lock --input-file /private/tmp/docs_r2/app_lock/entries.json --json; echo rc=$?
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module money has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "/private/tmp/docs_r2/app_lock/ledger.prm", "span": null}}
rc=1
exit=0
```

```sh
$ cd /private/tmp && env -u PYTHONPATH $P compile /private/tmp/docs_r2/app_lock/ledger.prm --lock /private/tmp/docs_r2/app_lock/primordial.lock --output /private/tmp/docs_r2/app_lock/never --json; echo rc=$?; ls /private/tmp/docs_r2/app_lock/
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module money has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "/private/tmp/docs_r2/app_lock/ledger.prm", "span": null}}
rc=1
entries.json
ledger.prm
money.prm
primordial.lock
exit=0
```

Without --lock the tampered program still runs (the lock is opt-in):

```sh
$ cd /private/tmp && env -u PYTHONPATH $P run /private/tmp/docs_r2/app_lock/ledger.prm --input-file /private/tmp/docs_r2/app_lock/entries.json --json; echo rc=$?
```
```
{"status": "complete", "value": {"$type": "Outcome<Text>", "tag": "Ok", "values": ["balance 9.45"]}, "semantics": "primordial-general-1", "closure_hash": "bf697781c11c65b708b62a3cf0434929b4c65c7552b097c2a9c06eb26255c46b"}
rc=0
exit=0
```

Missing module (E_LOCK_MISSING) and the `--update` option named by the repair guide:

```sh
$ mv /private/tmp/docs_r2/app_lock/money.prm /private/tmp/docs_r2/app_lock/money.prm.moved && cd /private/tmp && env -u PYTHONPATH $P check /private/tmp/docs_r2/app_lock/ledger.prm --lock /private/tmp/docs_r2/app_lock/primordial.lock --json; echo rc=$?; mv /private/tmp/docs_r2/app_lock/money.prm.moved /private/tmp/docs_r2/app_lock/money.prm
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISSING", "message": "Locked module money is missing at money.prm", "severity": "error", "line": 0, "column": 0, "module": null, "source": "/private/tmp/docs_r2/app_lock/ledger.prm", "span": null}}
rc=1
exit=0
```

```sh
$ cd /private/tmp && env -u PYTHONPATH $P lock --help
```
```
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

```sh
$ cd /private/tmp && env -u PYTHONPATH $P lock /private/tmp/docs_r2/app_lock/ledger.prm --update; echo rc=$?
```
```
{
  "status": "updated",
  "lockfile": "/private/tmp/docs_r2/app_lock/primordial.lock",
  "lock_hash": "df00b8303cf4ecce8b450fadbc73c03cbea7e623961b13a35fd1061d7cc98040",
  "closure_hash": "bf697781c11c65b708b62a3cf0434929b4c65c7552b097c2a9c06eb26255c46b",
  "modules": [
    "ledger",
    "money"
  ],
  "added": [],
  "removed": [],
  "changed": [
    "money"
  ]
}
rc=0
exit=0
```

```sh
$ cd /private/tmp && env -u PYTHONPATH $P lock /private/tmp/docs_r2/app_lock/ledger.prm; echo rc=$?; cd /private/tmp && env -u PYTHONPATH $P check /private/tmp/docs_r2/app_lock/ledger.prm --lock /private/tmp/docs_r2/app_lock/primordial.lock --json; echo rc=$?
```
```
{
  "status": "unchanged",
  "lockfile": "/private/tmp/docs_r2/app_lock/primordial.lock",
  "lock_hash": "df00b8303cf4ecce8b450fadbc73c03cbea7e623961b13a35fd1061d7cc98040",
  "closure_hash": "bf697781c11c65b708b62a3cf0434929b4c65c7552b097c2a9c06eb26255c46b",
  "modules": [
    "ledger",
    "money"
  ]
}
rc=0
{"status": "checked", "module": "ledger", "semantics": "primordial-general-1", "closure_hash": "bf697781c11c65b708b62a3cf0434929b4c65c7552b097c2a9c06eb26255c46b", "functions": ["ledger::apply", "ledger::fold", "ledger::main", "ledger::persist", "ledger::summary", "money::add", "money::negate", "money::render"], "modules": ["ledger", "money"]}
rc=0
exit=0
```

## Step 7: store-info and migrate (on the store the compiled binary created)

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P store-info --store out/native.sqlite; echo rc=$?
```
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
  "logical_sha256": "4c3c37d7dd8df0e78e3eb3fb136e76eeb9809ebfbbc9228f66a142ef555e5739",
  "store": "out/native.sqlite",
  "file_sha256": "97d61da4a5de2e65fa6d2d862de27a3b94d93fa6835f68a39d6a1e45abdbde46"
}
rc=0
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P store-info --store out/native.sqlite --json; echo rc=$?
```
```
{"user_version": 2, "tables": ["artifacts", "g_children", "g_events", "g_intents", "g_mailboxes", "g_messages", "g_outbox", "g_provider_receipts", "g_reconciliations", "g_runs", "g_state"], "rows": {"artifacts": 1, "g_children": 0, "g_events": 3, "g_intents": 0, "g_mailboxes": 0, "g_messages": 0, "g_outbox": 1, "g_provider_receipts": 0, "g_reconciliations": 0, "g_runs": 1, "g_state": 0}, "migrations": [], "declared": {}, "status": "known", "format": "primordial-general-2", "semantics": "primordial-general-1", "logical_sha256": "4c3c37d7dd8df0e78e3eb3fb136e76eeb9809ebfbbc9228f66a142ef555e5739", "store": "out/native.sqlite", "file_sha256": "97d61da4a5de2e65fa6d2d862de27a3b94d93fa6835f68a39d6a1e45abdbde46"}
rc=0
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P migrate --help
```
```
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

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P migrate --store out/native.sqlite --to meta-1; echo rc=$?; ls -la out/
```
```
{
  "status": "migrated",
  "store": "out/native.sqlite",
  "migration": "meta-1",
  "format": "primordial-general-2",
  "semantics": "primordial-general-1",
  "user_version": 2,
  "pre_logical_sha256": "4c3c37d7dd8df0e78e3eb3fb136e76eeb9809ebfbbc9228f66a142ef555e5739",
  "post_logical_sha256": "95a55ccdb14a7c2892c753387deebee6b86c85c2d51d94eeaaba316508874ce8",
  "backup": "out/native.sqlite.pre-meta-1.bak",
  "backup_sha256": "b92122cb34596a1ead2c274e17cdc5dd1d09bb78b49991f097f2af981f3c7153",
  "backup_status": "created",
  "migrations": [
    {
      "name": "meta-1",
      "format": "primordial-general-2",
      "pre_logical_sha256": "4c3c37d7dd8df0e78e3eb3fb136e76eeb9809ebfbbc9228f66a142ef555e5739",
      "backup": "out/native.sqlite.pre-meta-1.bak",
      "backup_sha256": "b92122cb34596a1ead2c274e17cdc5dd1d09bb78b49991f097f2af981f3c7153",
      "tool_version": "0.1.0",
      "applied_at": "2026-10-27T03:52:10+00:00"
    }
  ]
}
rc=0
total 728
drwxr-xr-x@  5 joona  wheel     160 Oct 27 05:52 .
drwxr-xr-x@ 20 joona  wheel     640 Oct 27 05:52 ..
-rw-------@  1 joona  wheel  102400 Oct 27 05:52 ledger.sqlite
-rw-------@  1 joona  wheel  118784 Oct 27 05:52 native.sqlite
-rw-r--r--@  1 joona  wheel  102400 Oct 27 05:52 native.sqlite.pre-meta-1.bak
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P store-info --store out/native.sqlite --json; echo rc=$?
```
```
{"user_version": 2, "tables": ["artifacts", "g_children", "g_events", "g_intents", "g_mailboxes", "g_messages", "g_outbox", "g_provider_receipts", "g_reconciliations", "g_runs", "g_state", "store_meta", "store_migrations"], "rows": {"artifacts": 1, "g_children": 0, "g_events": 3, "g_intents": 0, "g_mailboxes": 0, "g_messages": 0, "g_outbox": 1, "g_provider_receipts": 0, "g_reconciliations": 0, "g_runs": 1, "g_state": 0, "store_meta": 4, "store_migrations": 1}, "migrations": [{"name": "meta-1", "format": "primordial-general-2", "pre_logical_sha256": "4c3c37d7dd8df0e78e3eb3fb136e76eeb9809ebfbbc9228f66a142ef555e5739", "backup": "out/native.sqlite.pre-meta-1.bak", "backup_sha256": "b92122cb34596a1ead2c274e17cdc5dd1d09bb78b49991f097f2af981f3c7153", "tool_version": "0.1.0", "applied_at": "2026-10-27T03:52:10+00:00"}], "declared": {"schema": "2", "format": "primordial-general-2", "semantics": "primordial-general-1", "migrated_by": "0.1.0"}, "status": "known", "format": "primordial-general-2", "semantics": "primordial-general-1", "logical_sha256": "95a55ccdb14a7c2892c753387deebee6b86c85c2d51d94eeaaba316508874ce8", "store": "out/native.sqlite", "file_sha256": "6cda925abddd2592584ae721ece28fd30a2e5d0024949f9d753075fc97de3f27"}
rc=0
exit=0
```

Second migrate to the same target, and an unknown target:

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P migrate --store out/native.sqlite --to meta-1 --json; echo rc=$?
```
```
{"status": "unchanged", "store": "out/native.sqlite", "migration": "meta-1", "format": "primordial-general-2", "logical_sha256": "95a55ccdb14a7c2892c753387deebee6b86c85c2d51d94eeaaba316508874ce8", "migrations": [{"name": "meta-1", "format": "primordial-general-2", "pre_logical_sha256": "4c3c37d7dd8df0e78e3eb3fb136e76eeb9809ebfbbc9228f66a142ef555e5739", "backup": "out/native.sqlite.pre-meta-1.bak", "backup_sha256": "b92122cb34596a1ead2c274e17cdc5dd1d09bb78b49991f097f2af981f3c7153", "tool_version": "0.1.0", "applied_at": "2026-10-27T03:52:10+00:00"}]}
rc=0
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P migrate --store out/native.sqlite --to meta-2 --json; echo rc=$?
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_MIGRATION_UNKNOWN", "message": "Unknown migration meta-2; supported: meta-1", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
rc=1
exit=0
```

Engines still read the migrated store (replay of native-1 by both engines):

```sh
$ cd /private/tmp/docs_r2 && env -i ./ledger-native --entry persist --input-file app/entries.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write; echo rc=$?
```
```
{"result":{"$type":"Outcome<Receipt>","tag":"Ok","values":[{"$opaque":"Receipt","id":"9b6b19a4a2fe8e6819094e18c849a07061a77caa888848a89102c295af650a62"}]},"run_id":"native-1","semantics":"primordial-general-1","status":"complete"}
rc=0
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P run app/ledger.prm --entry persist --input-file app/entries.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write --json; echo rc=$?
```
```
{"status": "complete", "run_id": "native-1", "result": {"$type": "Outcome<Receipt>", "tag": "Ok", "values": [{"$opaque": "Receipt", "id": "9b6b19a4a2fe8e6819094e18c849a07061a77caa888848a89102c295af650a62"}]}, "semantics": "primordial-general-1"}
rc=0
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P trace --store out/native.sqlite --run-id native-1 --source app/ledger.prm; echo rc=$?
```
```
run native-1  store out/native.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 6cda925abddd2592…)
status: complete (ok) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=55ae46d3b02af17e…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['entries'] sha256=d652b8372427d5db…
result: Outcome<Receipt>::Ok(Receipt 9b6b19a4a2fe8e6819094e18c849a07061a77caa888848a89102c295af650a62)
calls (3 journaled, 0 uncertain):
    0  remember         entry:ledger::persist/ledger:1286:0  in=ac63218cd225…  -> Artifact<Text> sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e
        ledger:40:38  let evidence: Artifact<Text> = remember(text);
    1  checkpoint       entry:ledger::persist/ledger:1327:0  in=4f53cda18c2b…  -> Unit
        ledger:41:26  let paused: Unit = checkpoint();
    2  publish          entry:ledger::persist/ledger:1366:0  in=9d3ad269a369…  -> Receipt 9b6b19a4a2fe8e6819094e18c849a07061a77caa888848a89102c295af650a62
        ledger:42:26  return Ok<Receipt>(publish(evidence));
artifacts (1 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
  sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e  integrity=ok  bytes=16  sources=0
outbox (1):
  entry:ledger::persist/ledger:1366:0  artifact=sha256:7cfa3c6d01d75fae778b0465603d9e3cac56b66339339b4045dd244aff47064e  bytes=16  sha256=f797efb5733df418…
children (0):
provider receipts (0; environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)):
source: matched 55ae46d3b02af17e…
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote no row.
rc=0
exit=0
```

store-info on a missing store and on a non-SQLite file:

```sh
$ cd /private/tmp/docs_r2 && env -u PYTHONPATH $P store-info --store out/nope.sqlite --json; echo rc=$?; ls out/ | grep nope; echo "--"; env -u PYTHONPATH $P store-info --store app/entries.json --json; echo rc=$?
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "Store does not exist: out/nope.sqlite", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
rc=1
--
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "file is not a database", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
rc=1
exit=0
```

## Extra checks

Where do the public docs mention E_LOCK_REQUIRED?

```sh
$ cd /private/tmp/docs_r2/language && grep -rn "LOCK_REQUIRED" README.md SPEC.md SPEC-v1.md apps/README.md CONTRIBUTING.md ROADMAP.md NOTICE LICENSE; echo "grep rc=$? (1 = no match)"
```
```
grep rc=1 (1 = no match)
exit=0
```

README links into design/: present in the checkout? shipped in the sdist allowlist (MANIFEST.in)?

```sh
$ cd /private/tmp/docs_r2/language && for f in design/distribution.md design/lockfile.md design/migration.md design/reproducibility.md design/trace.md design/runtime.md design/core-api.md design/core-feature-records.md design/editor.md; do test -f $f && echo "exists: $f" || echo "MISSING: $f"; done; grep -n design MANIFEST.in; echo "manifest grep rc=$?"; unzip -l dist/primordial_language-0.1.0-py3-none-any.whl | grep -c "design/" 
```
```
exists: design/distribution.md
exists: design/lockfile.md
exists: design/migration.md
exists: design/reproducibility.md
exists: design/trace.md
exists: design/runtime.md
exists: design/core-api.md
exists: design/core-feature-records.md
exists: design/editor.md
manifest grep rc=1
0
exit=1
```

README compile section says --no-notices "takes effect once the compile parser wires it":

```sh
$ cd /private/tmp && env -u PYTHONPATH $P compile --help
```
```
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

SPEC-v1 `primordial fmt FILE` / `--check` on the new app:

```sh
$ cd /private/tmp && env -u PYTHONPATH $P fmt --check /private/tmp/docs_r2/app/ledger.prm; echo rc=$?; env -u PYTHONPATH $P fmt /private/tmp/docs_r2/app/money.prm | head -8
```
```
E_FORMAT at 0:0: Source requires canonical formatting
rc=1
module money;
record Amount {
    cents: I64, currency: Text
}
fn add(a: Amount, b: Amount) -> Outcome < Amount > {
    return if a.currency != b.currency {
        return Err < Amount >(text_concat(text_concat("currency mismatch: ", a.currency), text_concat(" vs ", b.currency)));
    } else {
exit=0
```

README v0.1 walkthrough continued (two more runs, then inspect):

```sh
$ cd /private/tmp/docs_r2 && for i in 1 2 3; do PYTHONPATH=language ~/.local/bin/python3.11 -m primordial run language/examples/remembrance.prm --store language/out/remembrance.sqlite --run-id remembrance --allow store.read,store.write,model.call,outbox.write --json | head -c 300; echo; done
```
```
{"status": "paused", "run_id": "remembrance", "completed_steps": 7, "total_steps": 8, "result": null}

{"status": "complete", "run_id": "remembrance", "completed_steps": 8, "total_steps": 8, "result": {"type": "Receipt", "data": {"artifact": "sha256:c226a9d800380c0af48956637a3e30407d374707f79d4371cfdfb1cf0feb59db", "destination": "local-outbox", "run_id": "remembrance", "step": 5}}}

{"status": "complete", "run_id": "remembrance", "completed_steps": 8, "total_steps": 8, "result": {"data": {"artifact": "sha256:c226a9d800380c0af48956637a3e30407d374707f79d4371cfdfb1cf0feb59db", "destination": "local-outbox", "run_id": "remembrance", "step": 5}, "type": "Receipt"}}
exit=0
```

```sh
$ cd /private/tmp/docs_r2 && PYTHONPATH=language ~/.local/bin/python3.11 -m primordial inspect --store language/out/remembrance.sqlite --run-id remembrance --json | head -c 400; echo; PYTHONPATH=language ~/.local/bin/python3.11 -m primordial store-info --store language/out/remembrance.sqlite --json
```
```
{"run": {"id": "remembrance", "source_hash": "a9562456f9aa60d3e57f07347629c6fb6f47f65e99a5a100d68f8a44736e85f7", "version": "0.1.0", "adapter": "extractive-stub-v1"}, "steps": [{"step": 0, "result": {"data": "sha256:593c4def3eed5b7f71b15bdece25c6bc4892529c908d5eccd2e875597d3e981a", "type": "Artifact<Text>"}}, {"step": 1, "result": {"data": "sha256:c226a9d800380c0af48956637a3e30407d374707f79d4371cf
{"user_version": 1, "tables": ["artifacts", "effects", "outbox", "runs", "steps"], "rows": {"artifacts": 2, "effects": 1, "outbox": 1, "runs": 1, "steps": 8}, "migrations": [], "declared": {}, "status": "known", "format": "primordial-core-1", "semantics": "0.1.0", "logical_sha256": "7b13c31e4c8b3e1514cc62afcb6556b8b9d56a9a9616b284e5887d7955eb9797", "store": "language/out/remembrance.sqlite", "file_sha256": "edaa6a24bd5037f20ac244811e52c2ea1c3b08e77de736708374e05635ed0590"}
exit=0
```

Is --root documented for check/run? (SPEC-v1 only names it for lock/trace.) Behaviour when the entry file is given by a path from another directory with no --root:

```sh
$ cd / && env -u PYTHONPATH $P check /private/tmp/docs_r2/app/ledger.prm --json | head -c 120; echo; cd / && env -u PYTHONPATH $P check /private/tmp/docs_r2/app/ledger.prm --root /private/tmp/docs_r2 --json; echo rc=$?
```
```
{"status": "checked", "module": "ledger", "semantics": "primordial-general-1", "closure_hash": "55ae46d3b02af17e5a9ef3cf
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_IMPORT", "message": "Missing or escaping module", "severity": "error", "line": 0, "column": 0, "module": null, "source": "/private/tmp/docs_r2/app/ledger.prm", "span": null}}
rc=1
exit=0
```

```sh
$ df -h /private/tmp | tail -1
```
```
/dev/disk3s5   228Gi   191Gi    12Gi    95%    1.8M  126M    1%   /System/Volumes/Data
exit=0
```

Does `fmt --check` accept the repository's own documented examples?

```sh
$ cd /private/tmp/docs_r2/language && for f in examples/general/collections.prm apps/indexer.prm apps/inventory.prm apps/worker.prm apps/apputil.prm; do printf "%s: " $f; env -u PYTHONPATH $P fmt --check $f; echo " rc=$?"; done
```
```
examples/general/collections.prm: E_FORMAT at 0:0: Source requires canonical formatting
 rc=1
apps/indexer.prm: E_FORMAT at 0:0: Source requires canonical formatting
 rc=1
apps/inventory.prm: E_FORMAT at 0:0: Source requires canonical formatting
 rc=1
apps/worker.prm: E_FORMAT at 0:0: Source requires canonical formatting
 rc=1
apps/apputil.prm: E_FORMAT at 0:0: Source requires canonical formatting
 rc=1
exit=0
```

```sh
$ cd /private/tmp/docs_r2/language && env -u PYTHONPATH $P fmt examples/general/collections.prm
```
```
module collections;
record Entry {
    title: Text, hits: I64
}
union Selection < T > {
    Selected(T), Empty(Text)
}
fn identity < T >(value: T) -> T {
    return value;
}
fn total(values: List < I64 >) -> I64 {
    return match values {
        [] => 0, [head, ..tail] => head + total(tail)
    };
}
task main(input: List < I64 >) -> I64 effects [] {
    let chosen: Selection < I64 > = Selected < I64 >(total(input));
    return match chosen {
        Selected(value) => identity < I64 >(value), Empty(reason) => 0
    };
}
exit=0
```

## Appendix: sources of the new application (as written in step 2)

`/private/tmp/docs_r2/app/money.prm`:
```
module money;

record Amount { cents: I64, currency: Text }

fn add(a: Amount, b: Amount) -> Outcome<Amount> {
  return if a.currency != b.currency {
    return Err<Amount>(text_concat(text_concat("currency mismatch: ", a.currency), text_concat(" vs ", b.currency)));
  } else {
    return Ok<Amount>(Amount { cents: a.cents + b.cents, currency: a.currency });
  };
}

fn negate(a: Amount) -> Amount {
  return Amount { cents: -a.cents, currency: a.currency };
}

fn render(a: Amount) -> Text {
  let whole: I64 = a.cents / 100;
  let part: I64 = a.cents % 100;
  let frac: Text = if part < 10 { return text_concat("0", i64_text(part)); } else { return i64_text(part); };
  return text_concat(text_concat(text_concat(i64_text(whole), "."), frac), text_concat(" ", a.currency));
}
```

`/private/tmp/docs_r2/app/ledger.prm`:
```
module ledger;
import money;

union Entry { Deposit(money::Amount), Withdrawal(money::Amount), Note(Text) }

fn apply(balance: money::Amount, entry: Entry) -> Outcome<money::Amount> {
  return match entry {
    Deposit(amount) => money::add(balance, amount),
    Withdrawal(amount) => money::add(balance, money::negate(amount)),
    Note(text) => Ok<money::Amount>(balance)
  };
}

fn fold(balance: money::Amount, entries: List<Entry>) -> Outcome<money::Amount> {
  return match entries {
    [] => Ok<money::Amount>(balance),
    [head, ..tail] => match apply(balance, head) {
      Ok(next) => fold(next, tail),
      Err(reason) => Err<money::Amount>(reason)
    }
  };
}

fn summary(entries: List<Entry>) -> Outcome<Text> {
  let start: money::Amount = money::Amount { cents: 0, currency: "EUR" };
  return match fold(start, entries) {
    Ok(total) => Ok<Text>(text_concat("balance ", money::render(total))),
    Err(reason) => Err<Text>(reason)
  };
}

task main(entries: List<Entry>) -> Outcome<Text> effects [] {
  return summary(entries);
}

task persist(entries: List<Entry>) -> Outcome<Receipt> effects [store.read, store.write, outbox.write] {
  return match summary(entries) {
    Err(reason) => Err<Receipt>(reason),
    Ok(text) => {
      let evidence: Artifact<Text> = remember(text);
      let paused: Unit = checkpoint();
      return Ok<Receipt>(publish(evidence));
    }
  };
}
```

`/private/tmp/docs_r2/app/entries.json`:
```json
{"entries": [
  {"$type":"ledger::Entry","tag":"Deposit","values":[{"$type":"money::Amount","fields":{"cents":1250,"currency":"EUR"}}]},
  {"$type":"ledger::Entry","tag":"Note","values":["rent share"]},
  {"$type":"ledger::Entry","tag":"Withdrawal","values":[{"$type":"money::Amount","fields":{"cents":305,"currency":"EUR"}}]}
]}
```

Step 3 broken arm (app_broken/ledger.prm before repair): `Note(text) => money::add(balance, money::Amount { cents: text, currency: "EUR" })`; after repair, lines 10-13:
```
    Note(text) => match parse_i64(text) {
      Ok(cents) => money::add(balance, money::Amount { cents: cents, currency: "EUR" }),
      Err(reason) => Err<money::Amount>(reason)
    }
```
