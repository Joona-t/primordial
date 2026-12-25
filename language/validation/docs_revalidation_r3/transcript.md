# VAL-F-DOCS revalidation r3: transcript

Every command this lane ran, in order, with its full output (outputs over 20 000 bytes are cut at that
point). Labels (`1a`, `L1`, `W1`, ...) are the ones `report.md` cites. Commands ran through a small
wrapper (`/private/tmp/docs_r3/tr.sh LABEL CWD 'command'`) that unset `PYTHONPATH`, ran the command in
`CWD` under `bash`, and appended the command and its output here. `$P` is the installed CLI
`/private/tmp/docs_r3/venv/bin/primordial`; `$B` is the compiled `desk-native`. Home directories are
written as `~`. Two entries labelled `N1` precede the final `N1`: they are the two failed extractions of the
README's `notes.prm` block (my `awk` toggled on every bare fence, then anchored on a line the README
splits); they are kept as failed attempts and the third `N1` is the one the report cites.

# VAL-F-DOCS revalidation r3 transcript (raw), 2026-10-31

### [1a] (cwd: /private/tmp/docs_r3/language)
```sh
python3.11 -c "from setuptools import build_meta; build_meta.build_wheel(\"dist\")" 2>&1 | grep -nE "absent from|would be ignored|warning|error|Successfully|primordial_language|setuptools" | head -30; ls -la dist/; python3.11 -c "import setuptools; print(\"setuptools\", setuptools.__version__)"; which python3.11
```
```
45:creating primordial_language.egg-info
46:writing primordial_language.egg-info/PKG-INFO
47:writing dependency_links to primordial_language.egg-info/dependency_links.txt
48:writing entry points to primordial_language.egg-info/entry_points.txt
49:writing top-level names to primordial_language.egg-info/top_level.txt
50:writing manifest file 'primordial_language.egg-info/SOURCES.txt'
51:reading manifest file 'primordial_language.egg-info/SOURCES.txt'
58:warning: no previously-included files matching '*.pyc' found anywhere in distribution
59:warning: no previously-included files matching '*.pyo' found anywhere in distribution
60:warning: no previously-included files matching '*.sqlite' found anywhere in distribution
61:warning: no previously-included files matching '*.sqlite-wal' found anywhere in distribution
62:warning: no previously-included files matching '*.sqlite-shm' found anywhere in distribution
63:warning: no previously-included files matching '.DS_Store' found anywhere in distribution
64:warning: no previously-included files matching '__pycache__/*' found anywhere in distribution
67:writing manifest file 'primordial_language.egg-info/SOURCES.txt'
68:~/.local/share/uv/python/cpython-3.11.17-macos-aarch64-none/lib/python3.11/site-packages/setuptools/command/build_py.py:215: _Warning: Package 'primordial.native_src' is absent from the `packages` configuration.
73:        # Package would be ignored #
76:        but it is absent from setuptools' `packages` configuration.
82:        Alternatively, you can also rely on setuptools' discovery methods
86:        You can read more about "package discovery" on setuptools documentation page:
88:        - https://setuptools.pypa.io/en/latest/userguide/package_discovery.html
96:        You can read more about "package data files" on setuptools documentation page:
98:        - https://setuptools.pypa.io/en/latest/userguide/datafiles.html
109:~/.local/share/uv/python/cpython-3.11.17-macos-aarch64-none/lib/python3.11/site-packages/setuptools/command/build_py.py:215: _Warning: Package 'primordial.native_src.src' is absent from the `packages` configuration.
114:        # Package would be ignored #
117:        but it is absent from setuptools' `packages` configuration.
123:        Alternatively, you can also rely on setuptools' discovery methods
127:        You can read more about "package discovery" on setuptools documentation page:
129:        - https://setuptools.pypa.io/en/latest/userguide/package_discovery.html
137:        You can read more about "package data files" on setuptools documentation page:
total 512
drwxr-xr-x@  3 joona  staff      96 Oct 31 07:54 .
drwxr-xr-x@ 37 joona  staff    1184 Oct 31 07:54 ..
-rw-r--r--@  1 joona  staff  259198 Oct 31 07:54 primordial_language-0.1.0-py3-none-any.whl
setuptools 84.0.0
~/.local/bin/python3.11
(exit 0)
```

### [1b] (cwd: /private/tmp/docs_r3/language)
```sh
python3.11 -c "from setuptools import build_meta; build_meta.build_wheel(\"dist2\")" 2>&1 | grep -oE "Package .primordial[a-z_.]*. is absent from the .packages. configuration" | sort | uniq -c; unzip -l dist/primordial_language-*.whl | grep -c native_src; unzip -l dist/primordial_language-*.whl | grep -E "proof_resources|notice_resources" | head -3; unzip -l dist/primordial_language-*.whl | grep -cE "(^| )(design|proofs|examples|apps)/"; python3.11 -c "from setuptools import build_meta; build_meta.build_sdist(\"dist\")" >/dev/null 2>&1; ls dist; tar tzf dist/primordial_language-0.1.0.tar.gz | grep -E "/(README|SPEC|SPEC-v1)\.md$|/apps/README.md$|/examples/|/apps/.*\.prm$" | head; echo "design/proofs in sdist:"; tar tzf dist/primordial_language-0.1.0.tar.gz | grep -cE "/(design|proofs)/"
```
```
   1 Package 'primordial.native_src' is absent from the `packages` configuration
   1 Package 'primordial.native_src.src' is absent from the `packages` configuration
   1 Package 'primordial.native_src.src.bin' is absent from the `packages` configuration
   1 Package 'primordial.notice_resources' is absent from the `packages` configuration
23
     1571  10-26-2026 22:59   primordial/notice_resources/rust-std-1.99.1/COPYRIGHT
     9723  10-26-2026 22:59   primordial/notice_resources/rust-std-1.99.1/LICENSE-APACHE
     1068  10-26-2026 22:59   primordial/notice_resources/rust-std-1.99.1/LICENSE-MIT
0
primordial_language-0.1.0-py3-none-any.whl
primordial_language-0.1.0.tar.gz
primordial_language-0.1.0/README.md
primordial_language-0.1.0/SPEC-v1.md
primordial_language-0.1.0/SPEC.md
primordial_language-0.1.0/apps/README.md
primordial_language-0.1.0/apps/apputil.prm
primordial_language-0.1.0/apps/indexer.prm
primordial_language-0.1.0/apps/inventory.prm
primordial_language-0.1.0/apps/worker.prm
primordial_language-0.1.0/examples/
primordial_language-0.1.0/examples/general/
design/proofs in sdist:
0
(exit 1)
```

### [1c] (cwd: /private/tmp/docs_r3/language)
```sh
unzip -l dist/primordial_language-*.whl | grep -E "proof_resources"; python3.11 -m venv /private/tmp/docs_r3/venv && /private/tmp/docs_r3/venv/bin/pip install --no-index --no-deps dist/primordial_language-*.whl 2>&1 | tail -2 && /private/tmp/docs_r3/venv/bin/primordial --version
```
```
     1686  10-26-2026 21:16   primordial/proof_resources/ContractModel.lean
      117  10-27-2026 03:39   primordial/proof_resources/__init__.py
Installing collected packages: primordial-language
Successfully installed primordial-language-0.1.0
0.1.0
(exit 0)
```

### [1d] (cwd: /private/tmp)
```sh
echo "PYTHONPATH=<${PYTHONPATH-unset}>"; P=/private/tmp/docs_r3/venv/bin/primordial; $P --version; $P --help; echo "--- subcommand count:"; $P --help | python3.11 -c "import sys,re; t=sys.stdin.read(); m=re.search(r\"\\{([^}]*)\\}\", t); names=m.group(1).split(\",\") if m else []; print(len(names)); print(names)"
```
```
PYTHONPATH=<unset>
0.1.0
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
--- subcommand count:
17
['check', 'run', 'inspect', 'compile', 'verify', 'lock', 'runtime-inspect', 'reconcile', 'fmt', 'lsp', 'contract', 'notices', 'package', 'package-compare', 'store-info', 'migrate', 'trace']
(exit 0)
```

### [1e] (cwd: /private/tmp)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; for n in check run inspect compile verify lock runtime-inspect reconcile fmt lsp contract notices package package-compare store-info migrate trace; do printf "%-16s " $n; $P $n --help >/dev/null 2>&1 && echo "help ok" || echo "help FAILED"; done
```
```
check            help ok
run              help ok
inspect          help ok
compile          help ok
verify           help ok
lock             help ok
runtime-inspect  help ok
reconcile        help ok
fmt              help ok
lsp              help ok
contract         help ok
notices          help ok
package          help ok
package-compare  help ok
store-info       help ok
migrate          help ok
trace            help ok
(exit 0)
```

### [2-sources] app/queue_util.prm, app/desk.prm, app/actions.json, app/sweep.json
```
module queue_util;

record Ticket { id: Text, priority: I64 }

fn urgent(ticket: Ticket) -> Bool {
  return ticket.priority >= 8;
}

fn label(ticket: Ticket) -> Text {
  return text_concat(text_concat(ticket.id, "/p"), i64_text(ticket.priority));
}
---
module desk;
import queue_util;

union Action { Open(Text, I64), Close(Text), Sweep() }

fn count_urgent(tickets: List<queue_util::Ticket>) -> I64 {
  return match tickets {
    [] => 0,
    [head, ..tail] => if queue_util::urgent(head) {
      return 1 + count_urgent(tail);
    } else {
      return count_urgent(tail);
    }
  };
}

fn apply(tickets: List<queue_util::Ticket>, action: Action) -> List<queue_util::Ticket> {
  return match action {
    Open(id, priority) => list_push<queue_util::Ticket>(tickets, queue_util::Ticket { id: id, priority: priority }),
    Close(id) => drop(tickets, id),
    Sweep() => []
  };
}

fn drop(tickets: List<queue_util::Ticket>, id: Text) -> List<queue_util::Ticket> {
  return match tickets {
    [] => [],
    [head, ..tail] => if head.id == id {
      return drop(tail, id);
    } else {
      return list_concat<queue_util::Ticket>([head], drop(tail, id));
    }
  };
}

fn fold(tickets: List<queue_util::Ticket>, actions: List<Action>) -> List<queue_util::Ticket> {
  return match actions {
    [] => tickets,
    [head, ..tail] => fold(apply(tickets, head), tail)
  };
}

fn summary(tickets: List<queue_util::Ticket>) -> Text {
  let open: I64 = list_len<queue_util::Ticket>(tickets);
  let hot: I64 = count_urgent(tickets);
  let verdict: Text = if hot > 0 {
    return "escalate";
  } else {
    return "calm";
  };
  return text_concat(text_concat(text_concat(i64_text(open), " open, "), text_concat(i64_text(hot), " urgent: ")), verdict);
}

task main(actions: List<Action>) -> Text effects [] {
  return summary(fold([], actions));
}

task persist(actions: List<Action>) -> Receipt effects [store.read, store.write, outbox.write] {
  let evidence: Artifact<Text> = remember(summary(fold([], actions)));
  let paused: Unit = checkpoint();
  return publish(evidence);
}
---
{"actions": [
  {"$type": "desk::Action", "tag": "Open", "values": ["t-1", 9]},
  {"$type": "desk::Action", "tag": "Open", "values": ["t-2", 3]},
  {"$type": "desk::Action", "tag": "Close", "values": ["t-2"]},
  {"$type": "desk::Action", "tag": "Open", "values": ["t-3", 8]}
]}
---
{"actions": [
  {"$type": "desk::Action", "tag": "Open", "values": ["t-1", 9]},
  {"$type": "desk::Action", "tag": "Sweep", "values": []}
]}
```

### [2a] (cwd: /private/tmp/docs_r3/work)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; $P check app/desk.prm --json; echo; $P run app/desk.prm --input-file app/actions.json --json; echo; $P run app/desk.prm --input-file app/sweep.json --json; echo; $P fmt app/desk.prm --check --json; echo; $P fmt app/queue_util.prm --check --json
```
```
{"status": "checked", "module": "desk", "semantics": "primordial-general-1", "closure_hash": "dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440", "functions": ["desk::apply", "desk::count_urgent", "desk::drop", "desk::fold", "desk::main", "desk::persist", "desk::summary", "queue_util::label", "queue_util::urgent"], "modules": ["desk", "queue_util"]}

{"status": "complete", "value": "2 open, 2 urgent: escalate", "semantics": "primordial-general-1", "closure_hash": "dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440"}

{"status": "complete", "value": "0 open, 0 urgent: calm", "semantics": "primordial-general-1", "closure_hash": "dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440"}

{"status": "formatted", "changed": false, "source": "module desk;\nimport queue_util;\n\nunion Action { Open(Text, I64), Close(Text), Sweep() }\n\nfn count_urgent(tickets: List<queue_util::Ticket>) -> I64 {\n  return match tickets {\n    [] => 0,\n    [head, ..tail] => if queue_util::urgent(head) {\n      return 1 + count_urgent(tail);\n    } else {\n      return count_urgent(tail);\n    }\n  };\n}\n\nfn apply(tickets: List<queue_util::Ticket>, action: Action) -> List<queue_util::Ticket> {\n  return match action {\n    Open(id, priority) => list_push<queue_util::Ticket>(tickets, queue_util::Ticket { id: id, priority: priority }),\n    Close(id) => drop(tickets, id),\n    Sweep() => []\n  };\n}\n\nfn drop(tickets: List<queue_util::Ticket>, id: Text) -> List<queue_util::Ticket> {\n  return match tickets {\n    [] => [],\n    [head, ..tail] => if head.id == id {\n      return drop(tail, id);\n    } else {\n      return list_concat<queue_util::Ticket>([head], drop(tail, id));\n    }\n  };\n}\n\nfn fold(tickets: List<queue_util::Ticket>, actions: List<Action>) -> List<queue_util::Ticket> {\n  return match actions {\n    [] => tickets,\n    [head, ..tail] => fold(apply(tickets, head), tail)\n  };\n}\n\nfn summary(tickets: List<queue_util::Ticket>) -> Text {\n  let open: I64 = list_len<queue_util::Ticket>(tickets);\n  let hot: I64 = count_urgent(tickets);\n  let verdict: Text = if hot > 0 {\n    return \"escalate\";\n  } else {\n    return \"calm\";\n  };\n  return text_concat(text_concat(text_concat(i64_text(open), \" open, \"), text_concat(i64_text(hot), \" urgent: \")), verdict);\n}\n\ntask main(actions: List<Action>) -> Text effects [] {\n  return summary(fold([], actions));\n}\n\ntask persist(actions: List<Action>) -> Receipt effects [store.read, store.write, outbox.write] {\n  let evidence: Artifact<Text> = remember(summary(fold([], actions)));\n  let paused: Unit = checkpoint();\n  return publish(evidence);\n}\n"}

{"status": "formatted", "changed": false, "source": "module queue_util;\n\nrecord Ticket { id: Text, priority: I64 }\n\nfn urgent(ticket: Ticket) -> Bool {\n  return ticket.priority >= 8;\n}\n\nfn label(ticket: Ticket) -> Text {\n  return text_concat(text_concat(ticket.id, \"/p\"), i64_text(ticket.priority));\n}\n"}
(exit 0)
```

### [3-sources] diffs of app_broken, app_fix1, app_fix2 against app
```
--- app/desk.prm	2026-10-31 07:55:48
+++ app_broken/desk.prm	2026-10-31 07:56:10
@@ -1,7 +1,7 @@
 module desk;
 import queue_util;
 
-union Action { Open(Text, I64), Close(Text), Sweep() }
+union Action { Open(Text, Text), Close(Text), Sweep() }
 
 fn count_urgent(tickets: List<queue_util::Ticket>) -> I64 {
   return match tickets {
--- app/actions.json	2026-10-31 07:55:48
+++ app_broken/actions.json	2026-10-31 07:56:10
@@ -1,6 +1,6 @@
 {"actions": [
-  {"$type": "desk::Action", "tag": "Open", "values": ["t-1", 9]},
-  {"$type": "desk::Action", "tag": "Open", "values": ["t-2", 3]},
+  {"$type": "desk::Action", "tag": "Open", "values": ["t-1", "9"]},
+  {"$type": "desk::Action", "tag": "Open", "values": ["t-2", "3"]},
   {"$type": "desk::Action", "tag": "Close", "values": ["t-2"]},
-  {"$type": "desk::Action", "tag": "Open", "values": ["t-3", 8]}
+  {"$type": "desk::Action", "tag": "Open", "values": ["t-3", "8"]}
 ]}
--- app_broken/desk.prm	2026-10-31 07:56:10
+++ app_fix1/desk.prm	2026-10-31 07:56:10
@@ -16,7 +16,9 @@
 
 fn apply(tickets: List<queue_util::Ticket>, action: Action) -> List<queue_util::Ticket> {
   return match action {
-    Open(id, priority) => list_push<queue_util::Ticket>(tickets, queue_util::Ticket { id: id, priority: priority }),
+    Open(id, priority) => match parse_i64(priority) {
+      Ok(level) => list_push<queue_util::Ticket>(tickets, queue_util::Ticket { id: id, priority: level })
+    },
     Close(id) => drop(tickets, id),
     Sweep() => []
   };
--- app_fix1/desk.prm	2026-10-31 07:56:10
+++ app_fix2/desk.prm	2026-10-31 07:56:10
@@ -17,7 +17,8 @@
 fn apply(tickets: List<queue_util::Ticket>, action: Action) -> List<queue_util::Ticket> {
   return match action {
     Open(id, priority) => match parse_i64(priority) {
-      Ok(level) => list_push<queue_util::Ticket>(tickets, queue_util::Ticket { id: id, priority: level })
+      Ok(level) => list_push<queue_util::Ticket>(tickets, queue_util::Ticket { id: id, priority: level }),
+      Err(reason) => tickets
     },
     Close(id) => drop(tickets, id),
     Sweep() => []
```

### [3a] (cwd: /private/tmp/docs_r3/work)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; echo "--- broken:"; $P check app_broken/desk.prm --json; echo; sed -n 19p app_broken/desk.prm | cut -c1-120; echo "--- fix1 (Ok arm only):"; $P check app_fix1/desk.prm --json; echo; echo "--- fix2 (Err arm added):"; $P check app_fix2/desk.prm --json; echo; $P run app_fix2/desk.prm --input-file app_fix2/actions.json --json; echo; $P fmt app_fix2/desk.prm --check --json | cut -c1-60
```
```
--- broken:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_TYPE", "message": "Expected I64, received Text", "severity": "error", "line": 19, "column": 105, "module": "desk", "source": "/private/tmp/docs_r3/work/app_broken/desk.prm", "span": {"start": {"line": 19, "column": 105, "offset": 555}, "end": {"line": 19, "column": 113, "offset": 563}}}}

    Open(id, priority) => list_push<queue_util::Ticket>(tickets, queue_util::Ticket { id: id, priority: priority }),
--- fix1 (Ok arm only):
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_EXHAUSTIVE", "message": "Missing cases: Err", "severity": "error", "line": 19, "column": 27, "module": "desk", "source": "/private/tmp/docs_r3/work/app_fix1/desk.prm", "span": {"start": {"line": 19, "column": 27, "offset": 477}, "end": {"line": 19, "column": 32, "offset": 482}}}}

--- fix2 (Err arm added):
{"status": "checked", "module": "desk", "semantics": "primordial-general-1", "closure_hash": "f0e8a8ecfd5011dabb163e3fc70b1043b62dffa30a7a713682b173fb39ee74a2", "functions": ["desk::apply", "desk::count_urgent", "desk::drop", "desk::fold", "desk::main", "desk::persist", "desk::summary", "queue_util::label", "queue_util::urgent"], "modules": ["desk", "queue_util"]}

{"status": "complete", "value": "2 open, 2 urgent: escalate", "semantics": "primordial-general-1", "closure_hash": "f0e8a8ecfd5011dabb163e3fc70b1043b62dffa30a7a713682b173fb39ee74a2"}

{"status": "formatted", "changed": false, "source": "module 
(exit 0)
```

### [4a] (cwd: /private/tmp/docs_r3/work)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; df -g /private/tmp | tail -1; $P lock app/desk.prm --json; echo; cat app/primordial.lock | head -c 900; echo; export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target; /usr/bin/time -p $P compile app/desk.prm --output desk-native --json 2>compile.time; echo; cat compile.time; ls -la desk-native desk-native.notices | head -5
```
```
/dev/disk3s5       228  188        11    95% 2010271 116227480    2%   /System/Volumes/Data
{"status": "created", "lockfile": "app/primordial.lock", "lock_hash": "a49f51480f8a067bec874fa72029b97fe56c23816f0391061712398a0412086f", "closure_hash": "dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440", "modules": ["desk", "queue_util"], "added": ["desk", "queue_util"], "removed": [], "changed": []}

{"closure_hash":"dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440","entry":"desk","entry_path":"desk.prm","lock_hash":"a49f51480f8a067bec874fa72029b97fe56c23816f0391061712398a0412086f","modules":{"desk":{"bytes":1822,"imports":["queue_util"],"path":"desk.prm","sha256":"276a4b9ad68a6594b9c31ed75dff414057c3358f8bd2a2d7bca110b92a1a4dd9"},"queue_util":{"bytes":249,"imports":[],"path":"queue_util.prm","sha256":"9b92009d826ef9315b78a5bf6a09c6628434169e1c2c92bac72f902db4af1570"}},"schema":"primordial-lock-1","semantics":"primordial-general-1"}

{"status": "compiled", "output": "desk-native", "format": "primordial-ir-1", "closure_hash": "dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440", "semantics": "primordial-general-1", "entry_path": "desk.prm", "backend": "rust-aot-erased-1", "binary_sha256": "7acae8c960ecd3a456ed215d9c2533c286009765649082e893dc9b297840c4d6", "ir_sha256": "cd3429d92a36b5ae6644a03f57950ac45cfc1b4784a3d29412b4640a6ac519bc", "generated_source_sha256": "886d48dee0fe109ad9cb3ad90af3dcd22fcacf638a2bf08b348938b92fca65b1", "runtime_sources_sha256": "8a6d503e92f04a75a94c288c59016996a6615bffcead6b2357c2707eeb736135", "path_remap": {"/private/tmp/docs_r3/venv/lib/python3.11/site-packages/primordial/native_src": "/primordial-build/native_src", "/private/tmp/primordial-native-readiness/target/program-build": "/primordial-build/program", "~/.cargo/registry/src": "/primordial-build/registry"}, "rustflags_channel": "CARGO_ENCODED_RUSTFLAGS", "cleared_environment": [], "release_profile": {"opt-level": 3, "debug": 0, "split-debuginfo": "off", "strip": "debuginfo", "debug-assertions": false, "overflow-checks": false, "lto": false, "panic": "unwind", "incremental": false, "codegen-units": 16, "rpath": false}, "notices": {"path": "desk-native.notices", "status": "complete", "sha256": "52f19d9ee9c3b379440eab9b8e8e5be20a1e4614f6fe4e301f0af261109e784e", "packages": 116, "unresolved": 0}, "toolchain": "rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)"}

real 15.43
user 90.54
sys 8.31
-rwxr-xr-x@ 1 joona  wheel  4578512 Oct 31 07:56 desk-native

desk-native.notices:
total 216
drwxr-xr-x@ 123 joona  wheel   3936 Oct 31 07:56 .
(exit 0)
```

### [4b] (cwd: /private/tmp/docs_r3/work)
```sh
B=./desk-native; echo "--- --inputs, env -i PATH=/nonexistent:"; env -i PATH=/nonexistent $B --inputs "$(cat app/actions.json)"; echo "(exit $?)"; echo "--- --input-file --json:"; env -i $B --input-file app/actions.json --json; echo "(exit $?)"; echo "--- --entry main sweep:"; env -i $B --entry main --input-file app/sweep.json; echo "--- --timing (stderr to file):"; env -i $B --input-file app/actions.json --timing 2>timing.err; echo "stderr:"; cat timing.err; echo "--- --help:"; env -i $B --help; echo "(exit $?)"; echo "--- --root:"; env -i $B --root app --input-file app/actions.json; echo "(exit $?)"; echo "--- --stop-after:"; env -i $B --stop-after 1 --input-file app/actions.json; echo "(exit $?)"; echo "--- no inputs:"; env -i $B; echo "(exit $?)"; echo "--- --fuel 10:"; env -i $B --fuel 10 --input-file app/actions.json; echo "(exit $?)"; echo "--- --depth-limit 1:"; env -i $B --depth-limit 1 --input-file app/actions.json; echo "(exit $?)"; echo "--- --depth-limit 0:"; env -i $B --depth-limit 0 --input-file app/actions.json; echo "(exit $?)"; echo "--- wrong input shape:"; env -i $B --inputs "{\"actions\":[true]}"; echo "(exit $?)"
```
```
--- --inputs, env -i PATH=/nonexistent:
{"closure_hash":"dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440","semantics":"primordial-general-1","status":"complete","value":"2 open, 2 urgent: escalate"}
(exit 0)
--- --input-file --json:
{"closure_hash":"dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440","semantics":"primordial-general-1","status":"complete","value":"2 open, 2 urgent: escalate"}
(exit 0)
--- --entry main sweep:
{"closure_hash":"dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440","semantics":"primordial-general-1","status":"complete","value":"0 open, 0 urgent: calm"}
--- --timing (stderr to file):
{"closure_hash":"dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440","semantics":"primordial-general-1","status":"complete","value":"2 open, 2 urgent: escalate"}
stderr:
{"timing":{"kernel_cpu_seconds":0.000028999999999999512,"kernel_wall_seconds":0.000028084,"schema":"primordial-timing-1","startup_cpu_seconds":0.005582}}
--- --help:
{"diagnostic":{"code":"E_ARGUMENT","column":0,"line":0,"message":"Unknown or incomplete option --help","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
--- --root:
{"diagnostic":{"code":"E_ARGUMENT","column":0,"line":0,"message":"Unknown or incomplete option --root","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
--- --stop-after:
{"diagnostic":{"code":"E_ARGUMENT","column":0,"line":0,"message":"Unknown or incomplete option --stop-after","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
--- no inputs:
{"diagnostic":{"code":"E_INPUT","column":1,"line":54,"message":"Input object must match entry parameter names exactly","module":"desk","schema":"primordial-diagnostic-1","severity":"error","source":"primordial-source://dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440/desk.prm","span":{"end":{"column":5,"line":54,"offset":1499},"start":{"column":1,"line":54,"offset":1495}}},"status":"error"}
(exit 1)
--- --fuel 10:
{"diagnostic":{"code":"E_BUDGET","column":23,"line":39,"message":"Evaluation fuel exhausted","module":"desk","schema":"primordial-diagnostic-1","severity":"error","source":"primordial-source://dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440/desk.prm","span":{"end":{"column":27,"line":39,"offset":1084},"start":{"column":23,"line":39,"offset":1080}}},"status":"error"}
(exit 1)
--- --depth-limit 1:
{"diagnostic":{"code":"E_RECURSION","column":1,"line":17,"message":"Function recursion limit exceeded","module":"desk","schema":"primordial-diagnostic-1","severity":"error","source":"primordial-source://dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440/desk.prm","span":{"end":{"column":3,"line":17,"offset":338},"start":{"column":1,"line":17,"offset":336}}},"status":"error"}
(exit 1)
--- --depth-limit 0:
{"diagnostic":{"code":"E_BUDGET","column":0,"line":0,"message":"Positive fuel and depth1..256 required","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
--- wrong input shape:
{"diagnostic":{"code":"E_INPUT_TYPE","column":1,"line":54,"message":"Runtime value does not match desk::Action","module":"desk","schema":"primordial-diagnostic-1","severity":"error","source":"primordial-source://dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440/desk.prm","span":{"end":{"column":5,"line":54,"offset":1499},"start":{"column":1,"line":54,"offset":1495}}},"status":"error"}
(exit 1)
(exit 0)
```

### [4c] (cwd: /private/tmp/docs_r3/work)
```sh
B=./desk-native; P=/private/tmp/docs_r3/venv/bin/primordial; A="--entry persist --input-file app/actions.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write"; echo "--- binary, new identity, no --lock:"; env -i $B $A; echo "(exit $?)"; ls out/; echo "--- binary with --lock:"; env -i $B $A --lock app/primordial.lock; echo "(exit $?)"; ls out/; echo "--- CLI resumes (no lock):"; $P run app/desk.prm $A --json; echo "(exit $?)"; echo "--- binary replays (no lock):"; env -i $B $A; echo "(exit $?)"; echo "--- binary replays (with lock):"; env -i $B $A --lock app/primordial.lock; echo "(exit $?)"; echo "--- binary new id with foreign closure lock (app_fix2):"; $P lock app_fix2/desk.prm --json >/dev/null; env -i $B --entry persist --input-file app/actions.json --store out/native.sqlite --run-id native-2 --allow store.read,store.write,outbox.write --lock app_fix2/primordial.lock; echo "(exit $?)"; echo "--- ungranted, both engines, fresh store paths:"; env -i $B --entry persist --input-file app/actions.json --store out/ung-native.sqlite --run-id u-1 --allow store.read --lock app/primordial.lock; echo "(exit $?)"; $P run app/desk.prm --entry persist --input-file app/actions.json --store out/ung-cli.sqlite --run-id u-1 --allow store.read --lock app/primordial.lock --json; echo "(exit $?)"; ls out/; echo "--- binary runtime-inspect:"; env -i $B runtime-inspect --store out/native.sqlite --run-id native-1 | head -c 1500; echo
```
```
--- binary, new identity, no --lock:
{"diagnostic":{"code":"E_LOCK_REQUIRED","column":0,"line":0,"message":"A new durable run identity requires --lock with a verified lockfile; run native-1 does not exist in this store and nothing was created","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
--- binary with --lock:
{"result":null,"run_id":"native-1","semantics":"primordial-general-1","status":"paused"}
(exit 0)
native.sqlite
--- CLI resumes (no lock):
{"status": "complete", "run_id": "native-1", "result": {"$opaque": "Receipt", "id": "90cc105b73931dca2a5171693fdf1b6d8611bee630da3540f663509467bdbd35"}, "semantics": "primordial-general-1"}
(exit 0)
--- binary replays (no lock):
{"result":{"$opaque":"Receipt","id":"90cc105b73931dca2a5171693fdf1b6d8611bee630da3540f663509467bdbd35"},"run_id":"native-1","semantics":"primordial-general-1","status":"complete"}
(exit 0)
--- binary replays (with lock):
{"result":{"$opaque":"Receipt","id":"90cc105b73931dca2a5171693fdf1b6d8611bee630da3540f663509467bdbd35"},"run_id":"native-1","semantics":"primordial-general-1","status":"complete"}
(exit 0)
--- binary new id with foreign closure lock (app_fix2):
{"diagnostic":{"code":"E_LOCK_MISMATCH","column":0,"line":0,"message":"Locked module desk has changed","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
--- ungranted, both engines, fresh store paths:
{"diagnostic":{"code":"E_PERMISSION","column":0,"line":0,"message":"Host has not granted: outbox.write, store.write","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PERMISSION", "message": "Host has not granted: outbox.write, store.write", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}
(exit 1)
native.sqlite
--- binary runtime-inspect:
{"children":[],"events":[{"address":"entry:desk::persist/desk:1719:0","input_hash":"0527ee72148f3abf05d469a03577aad6d22941c68ea311989ef6f3bc9c37799b","op":"remember","result":"{\"$opaque\":\"Artifact<Text>\",\"id\":\"sha256:a0922fd646b481720539e05de7ae45f1a6259aaf152bfc0a668dba487e70cf2a\"}","run":"native-1"},{"address":"entry:desk::persist/desk:1778:0","input_hash":"4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945","op":"checkpoint","result":"null","run":"native-1"},{"address":"entry:desk::persist/desk:1801:0","input_hash":"a5d40195104ec9789f18ade022e39dbe4b076e7e1a1364511077d437aaba6d93","op":"publish","result":"{\"$opaque\":\"Receipt\",\"id\":\"90cc105b73931dca2a5171693fdf1b6d8611bee630da3540f663509467bdbd35\"}","run":"native-1"}],"intents":[],"outbox":[{"address":"entry:desk::persist/desk:1801:0","artifact":"sha256:a0922fd646b481720539e05de7ae45f1a6259aaf152bfc0a668dba487e70cf2a","run":"native-1","text":"2 open, 2 urgent: escalate"}],"provider_receipts":[],"provider_uncertain":[],"reconciliations":[],"run":{"id":"native-1","identity":"{\"adapter\":\"extractive-stub-v1\",\"closure_hash\":\"dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440\",\"entry\":\"persist\",\"inputs\":{\"actions\":[{\"$type\":\"desk::Action\",\"tag\":\"Open\",\"values\":[\"t-1\",9]},{\"$type\":\"desk::Action\",\"tag\":\"Open\",\"values\":[\"t-2\",3]},{\"$type\":\"desk::Action\",\"tag\":\"Close\",\"values\":[\"t-2\"]},{\"$type\":\"desk::Action\",\"tag\":\"Open\",\"values\
(exit 0)
```

### [5a] (cwd: /private/tmp/docs_r3/work)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; A="--entry persist --input-file app/actions.json --store out/desk.sqlite --run-id desk-1 --allow store.read,store.write,outbox.write"; echo "--- no --lock:"; $P run app/desk.prm $A --json; echo "(exit $?)"; ls out/desk.sqlite 2>&1; echo "--- with --lock (1):"; $P run app/desk.prm $A --lock app/primordial.lock --json; echo "(exit $?)"; echo "--- with --lock (2):"; $P run app/desk.prm $A --lock app/primordial.lock --json; echo "(exit $?)"; echo "--- replay without lock:"; $P run app/desk.prm $A --json; echo "(exit $?)"; echo "--- changed inputs same id:"; $P run app/desk.prm --entry persist --input-file app/sweep.json --store out/desk.sqlite --run-id desk-1 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json; echo "(exit $?)"; echo "--- changed entry same id:"; $P run app/desk.prm --entry main --input-file app/actions.json --store out/desk.sqlite --run-id desk-1 --allow store.read,store.write,outbox.write --json; echo "(exit $?)"; echo "--- second id without lock:"; $P run app/desk.prm --entry persist --input-file app/sweep.json --store out/desk.sqlite --run-id desk-2 --allow store.read,store.write,outbox.write --json; echo "(exit $?)"; echo "--- runtime-inspect:"; $P runtime-inspect --store out/desk.sqlite --run-id desk-1 | head -c 1800; echo; echo "--- inspect:"; $P inspect --store out/desk.sqlite --run-id desk-1 --json; echo "(exit $?)"; echo "--- trace:"; $P trace --store out/desk.sqlite --run-id desk-1; echo "--- trace --source:"; $P trace --store out/desk.sqlite --run-id desk-1 --source app/desk.prm; echo "--- trace with non-matching source:"; $P trace --store out/desk.sqlite --run-id desk-1 --source app_fix2/desk.prm | head -8; echo "--- trace --show-bodies --show-receipts --json:"; $P trace --store out/desk.sqlite --run-id desk-1 --show-bodies --show-receipts --json | head -c 1500; echo; echo "--- paused run traced (desk-2 with lock, once):"; $P run app/desk.prm --entry persist --input-file app/sweep.json --store out/desk.sqlite --run-id desk-2 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json; $P trace --store out/desk.sqlite --run-id desk-2 | head -6; echo "--- trace of the binary store:"; $P trace --store out/native.sqlite --run-id native-1 --source app/desk.prm
```
```
--- no --lock:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_REQUIRED", "message": "A new durable run identity requires --lock with a verified lockfile; run desk-1 does not exist in this store and nothing was created", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}
(exit 1)
ls: out/desk.sqlite: No such file or directory
--- with --lock (1):
{"status": "paused", "run_id": "desk-1", "result": null, "semantics": "primordial-general-1"}
(exit 0)
--- with --lock (2):
{"status": "complete", "run_id": "desk-1", "result": {"$opaque": "Receipt", "id": "762dd28b711df6467664a64802bd6061afa28a8f9777a43369531c5d10cdf203"}, "semantics": "primordial-general-1"}
(exit 0)
--- replay without lock:
{"status": "complete", "run_id": "desk-1", "result": {"$opaque": "Receipt", "id": "762dd28b711df6467664a64802bd6061afa28a8f9777a43369531c5d10cdf203"}, "semantics": "primordial-general-1"}
(exit 0)
--- changed inputs same id:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_RUN_MISMATCH", "message": "Run source/modules/inputs/entry/semantics/adapter differ", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}
(exit 1)
--- changed entry same id:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_RUN_MISMATCH", "message": "Run source/modules/inputs/entry/semantics/adapter differ", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}
(exit 1)
--- second id without lock:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_REQUIRED", "message": "A new durable run identity requires --lock with a verified lockfile; run desk-2 does not exist in this store and nothing was created", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}
(exit 1)
--- runtime-inspect:
{
  "run": {
    "id": "desk-1",
    "identity": "{\"adapter\":\"extractive-stub-v1\",\"closure_hash\":\"dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440\",\"entry\":\"persist\",\"inputs\":{\"actions\":[{\"$type\":\"desk::Action\",\"tag\":\"Open\",\"values\":[\"t-1\",9]},{\"$type\":\"desk::Action\",\"tag\":\"Open\",\"values\":[\"t-2\",3]},{\"$type\":\"desk::Action\",\"tag\":\"Close\",\"values\":[\"t-2\"]},{\"$type\":\"desk::Action\",\"tag\":\"Open\",\"values\":[\"t-3\",8]}]},\"semantics\":\"primordial-general-1\"}",
    "result": "{\"$opaque\":\"Receipt\",\"id\":\"762dd28b711df6467664a64802bd6061afa28a8f9777a43369531c5d10cdf203\"}"
  },
  "events": [
    {
      "run": "desk-1",
      "address": "entry:desk::persist/desk:1719:0",
      "op": "remember",
      "input_hash": "0527ee72148f3abf05d469a03577aad6d22941c68ea311989ef6f3bc9c37799b",
      "result": "{\"$opaque\":\"Artifact<Text>\",\"id\":\"sha256:a0922fd646b481720539e05de7ae45f1a6259aaf152bfc0a668dba487e70cf2a\"}"
    },
    {
      "run": "desk-1",
      "address": "entry:desk::persist/desk:1778:0",
      "op": "checkpoint",
      "input_hash": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
      "result": "null"
    },
    {
      "run": "desk-1",
      "address": "entry:desk::persist/desk:1801:0",
      "op": "publish",
      "input_hash": "a5d40195104ec9789f18ade022e39dbe4b076e7e1a1364511077d437aaba6d93",
      "result": "{\"$opaque\":\"Receipt\",\"id\":\"762dd28b711df6467664a64802bd6061afa28a8f9777a43369531c5d10cdf203\"}"
    }
  ],
  "intents": [],
  "provider_receipts": [],
  "reconciliations": [],
  "outbox": [
    {
      "run": "desk-1",
      "address": "entry:desk::persist/desk:1801:0",
      "artifact": "sha256:a0922fd646b481720539e05de7ae45f1a6259aaf152bfc0a668db
--- inspect:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_STORE_SCHEMA", "message": "Store schema is not Primordial Core v1", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
(exit 1)
--- trace:
run desk-1  store out/desk.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 a3583f71db9cf27c…)
status: complete (value) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=dbf9a05996c0363f…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['actions'] sha256=d31b3eb1fdd50508…
result: Receipt 762dd28b711df6467664a64802bd6061afa28a8f9777a43369531c5d10cdf203
calls (3 journaled, 0 uncertain):
    0  remember         entry:desk::persist/desk:1719:0  in=0527ee72148f…  -> Artifact<Text> sha256:a0922fd646b481720539e05de7ae45f1a6259aaf152bfc0a668dba487e70cf2a
    1  checkpoint       entry:desk::persist/desk:1778:0  in=4f53cda18c2b…  -> Unit
    2  publish          entry:desk::persist/desk:1801:0  in=a5d40195104e…  -> Receipt 762dd28b711df6467664a64802bd6061afa28a8f9777a43369531c5d10cdf203
artifacts (1 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
  sha256:a0922fd646b481720539e05de7ae45f1a6259aaf152bfc0a668dba487e70cf2a  integrity=ok  bytes=26  sources=0
outbox (1):
  entry:desk::persist/desk:1801:0  artifact=sha256:a0922fd646b481720539e05de7ae45f1a6259aaf152bfc0a668dba487e70cf2a  bytes=26  sha256=2aed1ba327d677e7…
children (0):
provider receipts (0; environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)):
source: not provided (pass --source FILE [--root R] to map addresses)
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote no row.
--- trace --source:
run desk-1  store out/desk.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 a3583f71db9cf27c…)
status: complete (value) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=dbf9a05996c0363f…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['actions'] sha256=d31b3eb1fdd50508…
result: Receipt 762dd28b711df6467664a64802bd6061afa28a8f9777a43369531c5d10cdf203
calls (3 journaled, 0 uncertain):
    0  remember         entry:desk::persist/desk:1719:0  in=0527ee72148f…  -> Artifact<Text> sha256:a0922fd646b481720539e05de7ae45f1a6259aaf152bfc0a668dba487e70cf2a
        desk:59:34  let evidence: Artifact<Text> = remember(summary(fold([], actions)));
    1  checkpoint       entry:desk::persist/desk:1778:0  in=4f53cda18c2b…  -> Unit
        desk:60:22  let paused: Unit = checkpoint();
    2  publish          entry:desk::persist/desk:1801:0  in=a5d40195104e…  -> Receipt 762dd28b711df6467664a64802bd6061afa28a8f9777a43369531c5d10cdf203
        desk:61:10  return publish(evidence);
artifacts (1 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
  sha256:a0922fd646b481720539e05de7ae45f1a6259aaf152bfc0a668dba487e70cf2a  integrity=ok  bytes=26  sources=0
outbox (1):
  entry:desk::persist/desk:1801:0  artifact=sha256:a0922fd646b481720539e05de7ae45f1a6259aaf152bfc0a668dba487e70cf2a  bytes=26  sha256=2aed1ba327d677e7…
children (0):
provider receipts (0; environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)):
source: matched dbf9a05996c0363f…
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote no row.
--- trace with non-matching source:
run desk-1  store out/desk.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 a3583f71db9cf27c…)
status: complete (value) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=dbf9a05996c0363f…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['actions'] sha256=d31b3eb1fdd50508…
result: Receipt 762dd28b711df6467664a64802bd6061afa28a8f9777a43369531c5d10cdf203
calls (3 journaled, 0 uncertain):
    0  remember         entry:desk::persist/desk:1719:0  in=0527ee72148f…  -> Artifact<Text> sha256:a0922fd646b481720539e05de7ae45f1a6259aaf152bfc0a668dba487e70cf2a
    1  checkpoint       entry:desk::persist/desk:1778:0  in=4f53cda18c2b…  -> Unit
--- trace --show-bodies --show-receipts --json:
{"status": "complete", "status_reason": "g_runs.result is recorded", "outcome": "value", "run": {"id": "desk-1", "identity": {"semantics": "primordial-general-1", "closure_hash": "dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440", "entry": "persist", "adapter": "extractive-stub-v1", "inputs": {"keys": ["actions"], "sha256": "d31b3eb1fdd5050815e0b979e09366ca4460fbdb69c3599c1fc95a1883299993", "value": {"actions": [{"$type": "desk::Action", "tag": "Open", "values": ["t-1", 9]}, {"$type": "desk::Action", "tag": "Open", "values": ["t-2", 3]}, {"$type": "desk::Action", "tag": "Close", "values": ["t-2"]}, {"$type": "desk::Action", "tag": "Open", "values": ["t-3", 8]}]}}}, "result": {"kind": "opaque", "type": "Receipt", "id": "762dd28b711df6467664a64802bd6061afa28a8f9777a43369531c5d10cdf203"}}, "calls": [{"index": 0, "state": "complete", "op": "remember", "address": "entry:desk::persist/desk:1719:0", "input_hash": "0527ee72148f3abf05d469a03577aad6d22941c68ea311989ef6f3bc9c37799b", "result": {"kind": "opaque", "type": "Artifact<Text>", "id": "sha256:a0922fd646b481720539e05de7ae45f1a6259aaf152bfc0a668dba487e70cf2a"}}, {"index": 1, "state": "complete", "op": "checkpoint", "address": "entry:desk::persist/desk:1778:0", "input_hash": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945", "result": {"kind": "unit"}}, {"index": 2, "state": "complete", "op": "publish", "address": "entry:desk::persist/desk:1801:0", "input_hash": "a5d40195104ec9789f18ade022e39dbe4b0
--- paused run traced (desk-2 with lock, once):
{"status": "paused", "run_id": "desk-2", "result": null, "semantics": "primordial-general-1"}
run desk-2  store out/desk.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 fd973c1e6f1b7b61…)
status: paused — no result recorded and the last journaled call is a checkpoint; a resumed run that failed before its next call looks the same
identity: semantics=primordial-general-1  closure_hash=dbf9a05996c0363f…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['actions'] sha256=1adab76c59d41641…
calls (2 journaled, 0 uncertain):
    0  remember         entry:desk::persist/desk:1719:0  in=60645a931fa4…  -> Artifact<Text> sha256:29705c26391fa3bcb4a79b8a763f9c95d1fcfd9a6487a917e9008878e9cbe5ee
--- trace of the binary store:
run native-1  store out/native.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 cc6daca98ffd4354…)
status: complete (value) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=dbf9a05996c0363f…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['actions'] sha256=d31b3eb1fdd50508…
result: Receipt 90cc105b73931dca2a5171693fdf1b6d8611bee630da3540f663509467bdbd35
calls (3 journaled, 0 uncertain):
    0  remember         entry:desk::persist/desk:1719:0  in=0527ee72148f…  -> Artifact<Text> sha256:a0922fd646b481720539e05de7ae45f1a6259aaf152bfc0a668dba487e70cf2a
        desk:59:34  let evidence: Artifact<Text> = remember(summary(fold([], actions)));
    1  checkpoint       entry:desk::persist/desk:1778:0  in=4f53cda18c2b…  -> Unit
        desk:60:22  let paused: Unit = checkpoint();
    2  publish          entry:desk::persist/desk:1801:0  in=a5d40195104e…  -> Receipt 90cc105b73931dca2a5171693fdf1b6d8611bee630da3540f663509467bdbd35
        desk:61:10  return publish(evidence);
artifacts (1 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
  sha256:a0922fd646b481720539e05de7ae45f1a6259aaf152bfc0a668dba487e70cf2a  integrity=ok  bytes=26  sources=0
outbox (1):
  entry:desk::persist/desk:1801:0  artifact=sha256:a0922fd646b481720539e05de7ae45f1a6259aaf152bfc0a668dba487e70cf2a  bytes=26  sha256=2aed1ba327d677e7…
children (0):
provider receipts (0; environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)):
source: matched dbf9a05996c0363f…
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote no row.
(exit 0)
```

### [6a] (cwd: /private/tmp/docs_r3/work)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target; $P lock app_lock/desk.prm --json; echo; $P lock app_lock/desk.prm --json; echo; grep -c "/private\|/Users" app_lock/primordial.lock; $P check app_lock/desk.prm --lock app_lock/primordial.lock --json | cut -c1-40; echo "--- edit queue_util (8 -> 7):"; sed -i "" "s/priority >= 8/priority >= 7/" app_lock/queue_util.prm; echo "check:"; $P check app_lock/desk.prm --lock app_lock/primordial.lock --json; echo; echo "pure run:"; $P run app_lock/desk.prm --input-file app_lock/actions.json --lock app_lock/primordial.lock --json; echo; echo "durable run:"; $P run app_lock/desk.prm --entry persist --input-file app_lock/actions.json --store out/lock.sqlite --run-id k-1 --allow store.read,store.write,outbox.write --lock app_lock/primordial.lock --json; echo; ls out/lock.sqlite 2>&1; echo "compile --lock:"; $P compile app_lock/desk.prm --output lock-native --lock app_lock/primordial.lock --json; echo; ls lock-native 2>&1; echo "--- without --lock the edited program runs:"; $P run app_lock/desk.prm --input-file app_lock/actions.json --json; echo; echo "--- lock --update:"; $P lock app_lock/desk.prm --update --json; echo; echo "--- moved module:"; mv app_lock/queue_util.prm app_lock/queue_util.moved; $P check app_lock/desk.prm --lock app_lock/primordial.lock --json; echo; mv app_lock/queue_util.moved app_lock/queue_util.prm; echo "--- second program at default path:"; sed "s/^module desk;/module other;/" app_lock/desk.prm > app_lock/other.prm; $P lock app_lock/other.prm --json; echo; $P lock app_lock/other.prm --output app_lock/other.lock --json | cut -c1-80; echo; echo "--- v0.1 with --lock:"; $P check /private/tmp/docs_r3/language/examples/remembrance.prm --lock app_lock/primordial.lock --json; echo
```
```
{"status": "created", "lockfile": "app_lock/primordial.lock", "lock_hash": "a49f51480f8a067bec874fa72029b97fe56c23816f0391061712398a0412086f", "closure_hash": "dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440", "modules": ["desk", "queue_util"], "added": ["desk", "queue_util"], "removed": [], "changed": []}

{"status": "unchanged", "lockfile": "app_lock/primordial.lock", "lock_hash": "a49f51480f8a067bec874fa72029b97fe56c23816f0391061712398a0412086f", "closure_hash": "dbf9a05996c0363f038e873cc59f885bd19fac856b554e2789ec86ac1516d440", "modules": ["desk", "queue_util"]}

0
{"status": "checked", "module": "desk", 
--- edit queue_util (8 -> 7):
check:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module queue_util has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/desk.prm", "span": null}}

pure run:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module queue_util has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/desk.prm", "span": null}}

durable run:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module queue_util has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/desk.prm", "span": null}}

ls: out/lock.sqlite: No such file or directory
compile --lock:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module queue_util has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/desk.prm", "span": null}}

ls: lock-native: No such file or directory
--- without --lock the edited program runs:
{"status": "complete", "value": "2 open, 2 urgent: escalate", "semantics": "primordial-general-1", "closure_hash": "9e110f5b796a1f596fe633e8bcea169b7b2999b15e9d517d42a00d6edead1732"}

--- lock --update:
{"status": "updated", "lockfile": "app_lock/primordial.lock", "lock_hash": "b656ef20fa68cc53612c3fccd58d5dc791f815ad7fc83ffcad6deec81c75ab77", "closure_hash": "9e110f5b796a1f596fe633e8bcea169b7b2999b15e9d517d42a00d6edead1732", "modules": ["desk", "queue_util"], "added": [], "removed": [], "changed": ["queue_util"]}

--- moved module:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISSING", "message": "Locked module queue_util is missing at queue_util.prm", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/desk.prm", "span": null}}

--- second program at default path:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_EXISTS", "message": "Lockfile exists and differs; pass --update to replace it", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/other.prm", "span": null}}

{"status": "created", "lockfile": "app_lock/other.lock", "lock_hash": "b96f71eaa

--- v0.1 with --lock:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_ARGUMENT", "message": "Lockfiles apply to general module programs, not v0.1 workflows", "severity": "error", "line": 0, "column": 0, "module": null, "source": "/private/tmp/docs_r3/language/examples/remembrance.prm", "span": null}}
(exit 0)
```

### [6b] (cwd: /private/tmp/docs_r3/work)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; B=./desk-native; python3.11 - <<EOF
import json, pathlib
src = json.loads(pathlib.Path("app/primordial.lock").read_text())
def flip(s): return ("0" if s[0] != "0" else "1") + s[1:]
variants = {}
d = json.loads(json.dumps(src)); d["closure_hash"] = flip(d["closure_hash"]); variants["c1_closure"] = d
d = json.loads(json.dumps(src)); d["modules"]["queue_util"]["sha256"] = flip(d["modules"]["queue_util"]["sha256"]); variants["c2_sha"] = d
d = json.loads(json.dumps(src)); d["lock_hash"] = flip(d["lock_hash"]); variants["c3_lockhash"] = d
d = json.loads(json.dumps(src)); d["modules"]["queue_util"]["path"] = "lib/queue_util.prm"; variants["c4_path"] = d
d = json.loads(json.dumps(src)); d["schema"] = "primordial-lock-9"; variants["c5_schema"] = d
for name, v in variants.items():
    pathlib.Path(f"app_lock/{name}.lock").write_text(json.dumps(v, sort_keys=True, separators=(",", ":")))
pathlib.Path("app_lock/c6_garbage.lock").write_text("not json {")
print("written")
EOF
for c in c1_closure c2_sha c3_lockhash c4_path c5_schema c6_garbage; do echo "--- $c CLI check:"; $P check app/desk.prm --lock app_lock/$c.lock --json; echo; echo "--- $c binary new id:"; env -i $B --entry persist --input-file app/actions.json --store out/corrupt-$c.sqlite --run-id c-1 --allow store.read,store.write,outbox.write --lock app_lock/$c.lock; echo "(exit $?)"; done; ls out/ | grep corrupt || echo "no corrupt-* store created"
```
```
written
--- c1_closure CLI check:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_INVALID", "message": "Lockfile hash does not match its content", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}

--- c1_closure binary new id:
{"diagnostic":{"code":"E_LOCK_INVALID","column":0,"line":0,"message":"Lockfile hash does not match its content","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
--- c2_sha CLI check:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_INVALID", "message": "Lockfile hash does not match its content", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}

--- c2_sha binary new id:
{"diagnostic":{"code":"E_LOCK_INVALID","column":0,"line":0,"message":"Lockfile hash does not match its content","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
--- c3_lockhash CLI check:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_INVALID", "message": "Lockfile hash does not match its content", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}

--- c3_lockhash binary new id:
{"diagnostic":{"code":"E_LOCK_INVALID","column":0,"line":0,"message":"Lockfile hash does not match its content","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
--- c4_path CLI check:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_INVALID", "message": "Lockfile hash does not match its content", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}

--- c4_path binary new id:
{"diagnostic":{"code":"E_LOCK_INVALID","column":0,"line":0,"message":"Lockfile hash does not match its content","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
--- c5_schema CLI check:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_SCHEMA", "message": "Unsupported lockfile schema", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}

--- c5_schema binary new id:
{"diagnostic":{"code":"E_LOCK_SCHEMA","column":0,"line":0,"message":"Unsupported lockfile schema","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
--- c6_garbage CLI check:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_INVALID", "message": "Lockfile is not valid JSON", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}

--- c6_garbage binary new id:
{"diagnostic":{"code":"E_LOCK_INVALID","column":0,"line":0,"message":"Lockfile is not valid JSON","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
no corrupt-* store created
(exit 0)
```

### [L1] (cwd: /private/tmp/docs_r3/work)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; B=./desk-native; echo "--- nonexistent lock path, CLI check:"; $P check app/desk.prm --lock app/nonexistent.lock --json; echo; echo "--- nonexistent lock path, CLI durable run new id:"; $P run app/desk.prm --entry persist --input-file app/actions.json --store out/l1-cli.sqlite --run-id l-1 --allow store.read,store.write,outbox.write --lock app/nonexistent.lock --json; echo; echo "--- nonexistent lock path, binary new id:"; env -i $B --entry persist --input-file app/actions.json --store out/l1-native.sqlite --run-id l-1 --allow store.read,store.write,outbox.write --lock app/nonexistent.lock; echo "(exit $?)"; echo "--- directory as lock path, both:"; $P check app/desk.prm --lock app --json; echo; env -i $B --entry persist --input-file app/actions.json --store out/l1-native.sqlite --run-id l-1 --allow store.read,store.write,outbox.write --lock app; echo "(exit $?)"; echo "--- mode 000 lock file, both:"; cp app/primordial.lock out/unreadable.lock; chmod 000 out/unreadable.lock; $P check app/desk.prm --lock out/unreadable.lock --json; echo; env -i $B --entry persist --input-file app/actions.json --store out/l1-native.sqlite --run-id l-1 --allow store.read,store.write,outbox.write --lock out/unreadable.lock; echo "(exit $?)"; chmod 644 out/unreadable.lock; ls out/ | grep l1- || echo "no l1-* store created"; echo "--- lock_hash algorithm probe:"; python3.11 - <<EOF
import json, hashlib, pathlib
d = json.loads(pathlib.Path("app/primordial.lock").read_text()); want = d.pop("lock_hash")
for ea in (True, False):
    for sk in (True, False):
        s = json.dumps(d, sort_keys=sk, separators=(",", ":"), ensure_ascii=ea)
        print(ea, sk, hashlib.sha256(s.encode()).hexdigest() == want)
EOF
```
```
--- nonexistent lock path, CLI check:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISSING", "message": "Lockfile cannot be read: [Errno 2] No such file or directory: 'app/nonexistent.lock'", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}

--- nonexistent lock path, CLI durable run new id:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISSING", "message": "Lockfile cannot be read: [Errno 2] No such file or directory: 'app/nonexistent.lock'", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}

--- nonexistent lock path, binary new id:
{"diagnostic":{"code":"E_LOCK_MISSING","column":0,"line":0,"message":"Lockfile cannot be read: No such file or directory (os error 2)","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
--- directory as lock path, both:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISSING", "message": "Lockfile cannot be read: [Errno 21] Is a directory: 'app'", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}

{"diagnostic":{"code":"E_LOCK_MISSING","column":0,"line":0,"message":"Lockfile cannot be read: Is a directory (os error 21)","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
--- mode 000 lock file, both:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISSING", "message": "Lockfile cannot be read: [Errno 13] Permission denied: 'out/unreadable.lock'", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}

{"diagnostic":{"code":"E_LOCK_MISSING","column":0,"line":0,"message":"Lockfile cannot be read: Permission denied (os error 13)","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
no l1-* store created
--- lock_hash algorithm probe:
True True True
True False True
False True True
False False True
(exit 0)
```

### [7a] (cwd: /private/tmp/docs_r3/work)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; B=./desk-native; echo "--- store-info text:"; $P store-info --store out/native.sqlite; echo "--- store-info json:"; $P store-info --store out/native.sqlite --json; echo; echo "--- migrate meta-1:"; $P migrate --store out/native.sqlite --to meta-1; echo "(exit $?)"; ls -la out/ | grep native; echo "--- store-info after:"; $P store-info --store out/native.sqlite --json; echo; echo "--- migrate again:"; $P migrate --store out/native.sqlite --to meta-1 --json; echo "(exit $?)"; echo "--- meta-2:"; $P migrate --store out/native.sqlite --to meta-2 --json; echo "(exit $?)"; echo "--- nonexistent store:"; $P migrate --store out/nothere.sqlite --to meta-1 --json; echo "(exit $?)"; ls out/nothere.sqlite 2>&1; echo "--- both engines replay native-1 on the migrated store:"; $P run app/desk.prm --entry persist --input-file app/actions.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write --json; echo; env -i $B --entry persist --input-file app/actions.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write; echo "(exit $?)"; $P trace --store out/native.sqlite --run-id native-1 | head -2
```
```
--- store-info text:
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
  "logical_sha256": "00f56544e2c00450f40f3da4b2f3207ae62a830bbd1660f3e3d919bba81e6de1",
  "store": "out/native.sqlite",
  "file_sha256": "cc6daca98ffd435466a1e4b8b7d556adf2b40cfd35a1fa9c0fd2aba01d421cd8"
}
--- store-info json:
{"user_version": 2, "tables": ["artifacts", "g_children", "g_events", "g_intents", "g_mailboxes", "g_messages", "g_outbox", "g_provider_receipts", "g_reconciliations", "g_runs", "g_state"], "rows": {"artifacts": 1, "g_children": 0, "g_events": 3, "g_intents": 0, "g_mailboxes": 0, "g_messages": 0, "g_outbox": 1, "g_provider_receipts": 0, "g_reconciliations": 0, "g_runs": 1, "g_state": 0}, "migrations": [], "declared": {}, "status": "known", "format": "primordial-general-2", "semantics": "primordial-general-1", "logical_sha256": "00f56544e2c00450f40f3da4b2f3207ae62a830bbd1660f3e3d919bba81e6de1", "store": "out/native.sqlite", "file_sha256": "cc6daca98ffd435466a1e4b8b7d556adf2b40cfd35a1fa9c0fd2aba01d421cd8"}

--- migrate meta-1:
{
  "status": "migrated",
  "store": "out/native.sqlite",
  "migration": "meta-1",
  "format": "primordial-general-2",
  "semantics": "primordial-general-1",
  "user_version": 2,
  "pre_logical_sha256": "00f56544e2c00450f40f3da4b2f3207ae62a830bbd1660f3e3d919bba81e6de1",
  "post_logical_sha256": "be872c5213648017471bed7b67bf811b5d5b874c8c31e77c7470cd4dd80934b6",
  "backup": "out/native.sqlite.pre-meta-1.bak",
  "backup_sha256": "2c1850cff3cb93508258fba42cb5f8617fb531f5afb88fea321284521693f40f",
  "backup_status": "created",
  "migrations": [
    {
      "name": "meta-1",
      "format": "primordial-general-2",
      "pre_logical_sha256": "00f56544e2c00450f40f3da4b2f3207ae62a830bbd1660f3e3d919bba81e6de1",
      "backup": "out/native.sqlite.pre-meta-1.bak",
      "backup_sha256": "2c1850cff3cb93508258fba42cb5f8617fb531f5afb88fea321284521693f40f",
      "tool_version": "0.1.0",
      "applied_at": "2026-10-31T05:59:39+00:00"
    }
  ]
}
(exit 0)
-rw-------@  1 joona  wheel  118784 Oct 31 07:59 native.sqlite
-rw-r--r--@  1 joona  wheel  102400 Oct 31 07:59 native.sqlite.pre-meta-1.bak
--- store-info after:
{"user_version": 2, "tables": ["artifacts", "g_children", "g_events", "g_intents", "g_mailboxes", "g_messages", "g_outbox", "g_provider_receipts", "g_reconciliations", "g_runs", "g_state", "store_meta", "store_migrations"], "rows": {"artifacts": 1, "g_children": 0, "g_events": 3, "g_intents": 0, "g_mailboxes": 0, "g_messages": 0, "g_outbox": 1, "g_provider_receipts": 0, "g_reconciliations": 0, "g_runs": 1, "g_state": 0, "store_meta": 4, "store_migrations": 1}, "migrations": [{"name": "meta-1", "format": "primordial-general-2", "pre_logical_sha256": "00f56544e2c00450f40f3da4b2f3207ae62a830bbd1660f3e3d919bba81e6de1", "backup": "out/native.sqlite.pre-meta-1.bak", "backup_sha256": "2c1850cff3cb93508258fba42cb5f8617fb531f5afb88fea321284521693f40f", "tool_version": "0.1.0", "applied_at": "2026-10-31T05:59:39+00:00"}], "declared": {"schema": "2", "format": "primordial-general-2", "semantics": "primordial-general-1", "migrated_by": "0.1.0"}, "status": "known", "format": "primordial-general-2", "semantics": "primordial-general-1", "logical_sha256": "be872c5213648017471bed7b67bf811b5d5b874c8c31e77c7470cd4dd80934b6", "store": "out/native.sqlite", "file_sha256": "f868952deae47ec478ac61e01b61bc46be2593822af398248e26dbf338e357bd"}

--- migrate again:
{"status": "unchanged", "store": "out/native.sqlite", "migration": "meta-1", "format": "primordial-general-2", "logical_sha256": "be872c5213648017471bed7b67bf811b5d5b874c8c31e77c7470cd4dd80934b6", "migrations": [{"name": "meta-1", "format": "primordial-general-2", "pre_logical_sha256": "00f56544e2c00450f40f3da4b2f3207ae62a830bbd1660f3e3d919bba81e6de1", "backup": "out/native.sqlite.pre-meta-1.bak", "backup_sha256": "2c1850cff3cb93508258fba42cb5f8617fb531f5afb88fea321284521693f40f", "tool_version": "0.1.0", "applied_at": "2026-10-31T05:59:39+00:00"}]}
(exit 0)
--- meta-2:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_MIGRATION_UNKNOWN", "message": "Unknown migration meta-2; supported: meta-1", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
(exit 1)
--- nonexistent store:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "Store does not exist: out/nothere.sqlite", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
(exit 1)
ls: out/nothere.sqlite: No such file or directory
--- both engines replay native-1 on the migrated store:
{"status": "complete", "run_id": "native-1", "result": {"$opaque": "Receipt", "id": "90cc105b73931dca2a5171693fdf1b6d8611bee630da3540f663509467bdbd35"}, "semantics": "primordial-general-1"}

{"result":{"$opaque":"Receipt","id":"90cc105b73931dca2a5171693fdf1b6d8611bee630da3540f663509467bdbd35"},"run_id":"native-1","semantics":"primordial-general-1","status":"complete"}
(exit 0)
run native-1  store out/native.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 f868952deae47ec4…)
status: complete (value) — g_runs.result is recorded
(exit 0)
```

### [L2] (cwd: /private/tmp/docs_r3/work)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; R=/private/tmp/docs_r3/language/examples/remembrance.prm; A="--store out/rem.sqlite --run-id remembrance --allow store.read,store.write,model.call,outbox.write --json"; for i in 1 2 3 4; do echo "--- run $i:"; $P run $R $A | cut -c1-160; done; echo "--- store-info:"; $P store-info --store out/rem.sqlite --json; echo; echo "--- trace without --source:"; $P trace --store out/rem.sqlite --run-id remembrance; echo "--- trace with --source:"; $P trace --store out/rem.sqlite --run-id remembrance --source $R | head -4; echo "--- trace with a non-matching v0.1 source (rejected example):"; $P trace --store out/rem.sqlite --run-id remembrance --source /private/tmp/docs_r3/language/examples/rejected/use-after-compaction.prm | head -3; echo "--- paused schema-1 run (fresh store, one invocation):"; $P run $R --store out/rem-paused.sqlite --run-id remembrance --allow store.read,store.write,model.call,outbox.write --json | cut -c1-120; $P trace --store out/rem-paused.sqlite --run-id remembrance | head -3; echo "--- trace --json status fields:"; $P trace --store out/rem.sqlite --run-id remembrance --json | python3.11 -c "import sys,json; d=json.load(sys.stdin); print({k:d[k] for k in d if k in (\"status\",\"status_reason\",\"outcome\")})"; echo "--- inspect reads it:"; $P inspect --store out/rem.sqlite --run-id remembrance --json | cut -c1-200; echo; echo "--- runtime-inspect on it:"; $P runtime-inspect --store out/rem.sqlite --run-id remembrance --json 2>&1 | cut -c1-200
```
```
--- run 1:
{"status": "paused", "run_id": "remembrance", "completed_steps": 4, "total_steps": 8, "result": null}
--- run 2:
{"status": "paused", "run_id": "remembrance", "completed_steps": 7, "total_steps": 8, "result": null}
--- run 3:
{"status": "complete", "run_id": "remembrance", "completed_steps": 8, "total_steps": 8, "result": {"type": "Receipt", "data": {"artifact": "sha256:c226a9d800380
--- run 4:
{"status": "complete", "run_id": "remembrance", "completed_steps": 8, "total_steps": 8, "result": {"data": {"artifact": "sha256:c226a9d800380c0af48956637a3e3040
--- store-info:
{"user_version": 1, "tables": ["artifacts", "effects", "outbox", "runs", "steps"], "rows": {"artifacts": 2, "effects": 1, "outbox": 1, "runs": 1, "steps": 8}, "migrations": [], "declared": {}, "status": "known", "format": "primordial-core-1", "semantics": "0.1.0", "logical_sha256": "7b13c31e4c8b3e1514cc62afcb6556b8b9d56a9a9616b284e5887d7955eb9797", "store": "out/rem.sqlite", "file_sha256": "edaa6a24bd5037f20ac244811e52c2ea1c3b08e77de736708374e05635ed0590"}

--- trace without --source:
run remembrance  store out/rem.sqlite  (schema 1, primordial-core-1, mode=ro, sha256 edaa6a24bd5037f2…)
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
artifacts (2 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
  sha256:593c4def3eed5b7f71b15bdece25c6bc4892529c908d5eccd2e875597d3e981a  integrity=ok  bytes=119  sources=0
  sha256:c226a9d800380c0af48956637a3e30407d374707f79d4371cfdfb1cf0feb59db  integrity=ok  bytes=119  sources=1
outbox (1):
  step 5  artifact=sha256:c226a9d800380c0af48956637a3e30407d374707f79d4371cfdfb1cf0feb59db  bytes=119  sha256=f548a0d079502ca7…
children (0):
provider receipts (0; environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)):
source: not provided (pass --source FILE [--root R] to map addresses)
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote no row.
--- trace with --source:
run remembrance  store out/rem.sqlite  (schema 1, primordial-core-1, mode=ro, sha256 edaa6a24bd5037f2…)
status: complete — every declared step has a receipt and the last is return
identity: semantics=0.1.0  source_hash=a9562456f9aa60d3…  adapter=extractive-stub-v1
calls (8 journaled, 0 uncertain):
--- trace with a non-matching v0.1 source (rejected example):
E_CONSUMED at 4:25: 'evidence' was consumed by compact
--- paused schema-1 run (fresh store, one invocation):
{"status": "paused", "run_id": "remembrance", "completed_steps": 4, "total_steps": 8, "result": null}
run remembrance  store out/rem-paused.sqlite  (schema 1, primordial-core-1, mode=ro, sha256 bffc5f60461f4f9e…)
status: paused — the last receipted step returned Unit, which only checkpoint does
identity: semantics=0.1.0  source_hash=a9562456f9aa60d3…  adapter=extractive-stub-v1
--- trace --json status fields:
{'status': 'undetermined', 'status_reason': 'legacy journals record no run result; pass --source to distinguish complete from interrupted', 'outcome': None}
--- inspect reads it:
{"run": {"id": "remembrance", "source_hash": "a9562456f9aa60d3e57f07347629c6fb6f47f65e99a5a100d68f8a44736e85f7", "version": "0.1.0", "adapter": "extractive-stub-v1"}, "steps": [{"step": 0, "result": {

--- runtime-inspect on it:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_STORE_SCHEMA", "message": "Expected general schema2 store", "severity": "error", "line": 0, "column": 0, "module": nu
(exit 0)
```

### [L3] (cwd: /private/tmp/docs_r3/work)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; B=./desk-native; cat caps-other.json caps-missing.json; echo "=== CLI: effect names missing (capabilities file), new store:"; $P run app/desk.prm --entry persist --input-file app/actions.json --store out/sc-cli-missing.sqlite --run-id s-1 --capabilities caps-missing.json --lock app/primordial.lock --json; echo; ls out/sc-cli-missing.sqlite 2>&1; echo "=== CLI: resource-scoped refusal:"; $P run app/desk.prm --entry persist --input-file app/actions.json --store out/sc-cli.sqlite --run-id s-1 --capabilities caps-other.json --lock app/primordial.lock --json; echo "(exit $?)"; ls -la out/sc-cli.sqlite; $P trace --store out/sc-cli.sqlite --run-id s-1 | head -6; echo "=== CLI: same run ID, sufficient grants, no --lock:"; $P run app/desk.prm --entry persist --input-file app/actions.json --store out/sc-cli.sqlite --run-id s-1 --allow store.read,store.write,outbox.write --json; echo; $P run app/desk.prm --entry persist --input-file app/actions.json --store out/sc-cli.sqlite --run-id s-1 --allow store.read,store.write,outbox.write --json; echo; echo "=== binary: effect names missing:"; env -i $B --entry persist --input-file app/actions.json --store out/sc-nat-missing.sqlite --run-id s-1 --capabilities caps-missing.json --lock app/primordial.lock; echo "(exit $?)"; ls out/sc-nat-missing.sqlite 2>&1; echo "=== binary: resource-scoped refusal:"; env -i $B --entry persist --input-file app/actions.json --store out/sc-nat.sqlite --run-id s-1 --capabilities caps-other.json --lock app/primordial.lock; echo "(exit $?)"; ls -la out/sc-nat.sqlite; $P trace --store out/sc-nat.sqlite --run-id s-1 | head -6; echo "=== binary: same run ID, sufficient grants, no --lock:"; env -i $B --entry persist --input-file app/actions.json --store out/sc-nat.sqlite --run-id s-1 --allow store.read,store.write,outbox.write; echo "(exit $?)"; env -i $B --entry persist --input-file app/actions.json --store out/sc-nat.sqlite --run-id s-1 --allow store.read,store.write,outbox.write; echo "(exit $?)"; echo "=== CLI: --allow with --capabilities:"; $P run app/desk.prm --entry persist --input-file app/actions.json --store out/sc-cli.sqlite --run-id s-9 --allow store.read --capabilities caps-other.json --json; echo; echo "=== CLI: unknown effect:"; $P run app/desk.prm --entry persist --input-file app/actions.json --store out/sc-cli.sqlite --run-id s-9 --allow store.read,network.send --json
```
```
{"grants": {"store.read": ["other"], "store.write": ["other"], "outbox.write": ["other"]}}
{"grants": {"store.read": ["default"], "store.write": ["default"]}}
=== CLI: effect names missing (capabilities file), new store:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PERMISSION", "message": "Host has not granted: outbox.write", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}

ls: out/sc-cli-missing.sqlite: No such file or directory
=== CLI: resource-scoped refusal:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PERMISSION", "message": "Host did not grant store.write on default", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}
(exit 1)
-rw-------@ 1 joona  wheel  102400 Oct 31 07:59 out/sc-cli.sqlite
run s-1  store out/sc-cli.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 864c09143fbefd9f…)
status: error — no result, no pending intent and no journaled call; The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
identity: semantics=primordial-general-1  closure_hash=dbf9a05996c0363f…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['actions'] sha256=d31b3eb1fdd50508…
calls (0 journaled, 0 uncertain):
artifacts (0 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
=== CLI: same run ID, sufficient grants, no --lock:
{"status": "paused", "run_id": "s-1", "result": null, "semantics": "primordial-general-1"}

{"status": "complete", "run_id": "s-1", "result": {"$opaque": "Receipt", "id": "bb2aa554fa8a9156f302cdcf2d4b8a3a0c6c47d8a298ad3d7aa124a85f76b66b"}, "semantics": "primordial-general-1"}

=== binary: effect names missing:
{"diagnostic":{"code":"E_PERMISSION","column":0,"line":0,"message":"Host has not granted: outbox.write","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
ls: out/sc-nat-missing.sqlite: No such file or directory
=== binary: resource-scoped refusal:
{"diagnostic":{"code":"E_PERMISSION","column":0,"line":0,"message":"Host did not grant store.write on default","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
-rw-------@ 1 joona  wheel  102400 Oct 31 07:59 out/sc-nat.sqlite
run s-1  store out/sc-nat.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 97280176b78ab60a…)
status: error — no result, no pending intent and no journaled call; The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
identity: semantics=primordial-general-1  closure_hash=dbf9a05996c0363f…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['actions'] sha256=d31b3eb1fdd50508…
calls (0 journaled, 0 uncertain):
artifacts (0 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
=== binary: same run ID, sufficient grants, no --lock:
{"result":null,"run_id":"s-1","semantics":"primordial-general-1","status":"paused"}
(exit 0)
{"result":{"$opaque":"Receipt","id":"bb2aa554fa8a9156f302cdcf2d4b8a3a0c6c47d8a298ad3d7aa124a85f76b66b"},"run_id":"s-1","semantics":"primordial-general-1","status":"complete"}
(exit 0)
=== CLI: --allow with --capabilities:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONFIG", "message": "Use either scoped capabilities or --allow, not both", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}

=== CLI: unknown effect:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_GRANT_UNKNOWN", "message": "Unknown effect: network.send", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/desk.prm", "span": null}}
(exit 1)
```

### [W-sources] appsrun/blocks-extracted.sh (awk-extracted sh blocks of apps/README.md) and appsrun/run.sh
```
export PYTHONPATH=language
mkdir -p language/out
python3 -m primordial lock language/apps/inventory.prm --output language/out/inventory.lock
python3 -m primordial lock language/apps/worker.prm --output language/out/worker.lock
python3 -m primordial run language/apps/indexer.prm \
  --input-file language/apps/fixtures/index.json --json
python3 -m primordial run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-add.json \
  --store language/out/inventory.sqlite --run-id add-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json
python3 -m primordial run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-reserve.json \
  --store language/out/inventory.sqlite --run-id reserve-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json
python3 -m primordial run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-read.json \
  --store language/out/inventory.sqlite --run-id read-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json
python3 -m primordial run language/apps/worker.prm --entry enqueue \
  --input-file language/apps/fixtures/enqueue.json \
  --store language/out/worker.sqlite --run-id enqueue-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/worker.lock --json
python3 -m primordial run language/apps/worker.prm \
  --input-file language/apps/fixtures/worker.json \
  --store language/out/worker.sqlite --run-id worker-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/worker.lock --json
python3 -m unittest discover -s language/tests -p 'test_applications.py' -v
--- run.sh ---
# apps/README.md walkthrough: the commands below are the document's sh blocks (appsrun/blocks-extracted.sh),
# with `python3 -m primordial` replaced by the installed CLI ($P) and the `export PYTHONPATH=language`
# line dropped (installed package, PYTHONPATH unset); repeat counts follow the prose.
P=/private/tmp/docs_r3/venv/bin/primordial
set -u
mkdir -p language/out
echo "== lock inventory"; $P lock language/apps/inventory.prm --output language/out/inventory.lock
echo "== lock worker"; $P lock language/apps/worker.prm --output language/out/worker.lock
echo "== indexer"; $P run language/apps/indexer.prm \
  --input-file language/apps/fixtures/index.json --json | python3.11 -c "import sys,json; d=json.load(sys.stdin); v=d['value']; print(d['status'], v['tag']); print([ (q['fields']['term'], q['fields']['documents']) for q in v['values'][0]['fields']['queries']])"
for i in 1 2; do echo "== add-1 ($i)"; $P run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-add.json \
  --store language/out/inventory.sqlite --run-id add-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json; echo; done
for i in 1 2; do echo "== reserve-1 ($i)"; $P run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-reserve.json \
  --store language/out/inventory.sqlite --run-id reserve-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json; echo; done
echo "== read-1"; $P run language/apps/inventory.prm \
  --input-file language/apps/fixtures/inventory-read.json \
  --store language/out/inventory.sqlite --run-id read-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/inventory.lock --json; echo
echo "== inventory version entry"; $P run language/apps/inventory.prm --entry version --inputs '{"key":"warehouse"}' --store language/out/inventory.sqlite --run-id ver-1 --capabilities language/apps/fixtures/capabilities.json --lock language/out/inventory.lock --json; echo
echo "== enqueue-1"; $P run language/apps/worker.prm --entry enqueue \
  --input-file language/apps/fixtures/enqueue.json \
  --store language/out/worker.sqlite --run-id enqueue-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/worker.lock --json; echo
for i in 1 2 3; do echo "== worker-1 ($i)"; $P run language/apps/worker.prm \
  --input-file language/apps/fixtures/worker.json \
  --store language/out/worker.sqlite --run-id worker-1 \
  --capabilities language/apps/fixtures/capabilities.json \
  --lock language/out/worker.lock --json | cut -c1-400; echo; done
echo "== worker-1 (4, replay)"; $P run language/apps/worker.prm --input-file language/apps/fixtures/worker.json --store language/out/worker.sqlite --run-id worker-1 --capabilities language/apps/fixtures/capabilities.json --json | cut -c1-120; echo
echo "== worker version entry {\"queue\":\"jobs\"}"; $P run language/apps/worker.prm --entry version --inputs '{"queue":"jobs"}' --store language/out/worker.sqlite --run-id wver-1 --capabilities language/apps/fixtures/capabilities.json --lock language/out/worker.lock --json; echo
echo "== shipped worker.json (expected 1) under new run ID worker-2"; $P run language/apps/worker.prm --input-file language/apps/fixtures/worker.json --store language/out/worker.sqlite --run-id worker-2 --capabilities language/apps/fixtures/capabilities.json --lock language/out/worker.lock --json; echo "(exit $?)"
echo "== {\"queue\":\"jobs\",\"expected\":2} under new run ID worker-3"; $P run language/apps/worker.prm --inputs '{"queue":"jobs","expected":2}' --store language/out/worker.sqlite --run-id worker-3 --capabilities language/apps/fixtures/capabilities.json --lock language/out/worker.lock --json; echo "(exit $?)"
echo "== worker-3 again (replay)"; $P run language/apps/worker.prm --inputs '{"queue":"jobs","expected":2}' --store language/out/worker.sqlite --run-id worker-3 --capabilities language/apps/fixtures/capabilities.json --json; echo "(exit $?)"
echo "== store-info worker (mailbox rows)"; $P store-info --store language/out/worker.sqlite --json | python3.11 -c "import sys,json; d=json.load(sys.stdin); print(d['rows'])"
```

### [W1] (cwd: /private/tmp/docs_r3)
```sh
bash appsrun/run.sh
```
```
== lock inventory
{
  "status": "created",
  "lockfile": "language/out/inventory.lock",
  "lock_hash": "5a9b7de3fa8625681ff19df5b299f022c95d95bf2c78ded14b6247bdfd314939",
  "closure_hash": "cd7de5532921c04e3431d33cfff7c1243b99d1883dc80dc31d3221457e6287af",
  "modules": [
    "apputil",
    "inventory"
  ],
  "added": [
    "apputil",
    "inventory"
  ],
  "removed": [],
  "changed": []
}
== lock worker
{
  "status": "created",
  "lockfile": "language/out/worker.lock",
  "lock_hash": "a0d3822f669ee4992f7927e689292bb3f4995a29f31b44b7a35b8772cffa6244",
  "closure_hash": "7b64a3e673b39b6752280af2d474eb36d5d1bb81a5768793e72b168abf6d3a59",
  "modules": [
    "apputil",
    "worker"
  ],
  "added": [
    "apputil",
    "worker"
  ],
  "removed": [],
  "changed": []
}
== indexer
complete Ok
[('green', ['doc-a', 'doc-c']), ('blue', []), ('🜂', ['doc-a']), ('red', ['doc-c'])]
== add-1 (1)
{"status": "paused", "run_id": "add-1", "result": null, "semantics": "primordial-general-1"}

== add-1 (2)
{"status": "complete", "run_id": "add-1", "result": {"$type": "Outcome<inventory::Snapshot>", "tag": "Ok", "values": [{"$type": "inventory::Snapshot", "fields": {"key": "warehouse", "stock": 12, "version": 1, "operation": "add"}}]}, "semantics": "primordial-general-1"}

== reserve-1 (1)
{"status": "paused", "run_id": "reserve-1", "result": null, "semantics": "primordial-general-1"}

== reserve-1 (2)
{"status": "complete", "run_id": "reserve-1", "result": {"$type": "Outcome<inventory::Snapshot>", "tag": "Ok", "values": [{"$type": "inventory::Snapshot", "fields": {"key": "warehouse", "stock": 7, "version": 2, "operation": "reserve"}}]}, "semantics": "primordial-general-1"}

== read-1
{"status": "complete", "run_id": "read-1", "result": {"$type": "Outcome<inventory::Snapshot>", "tag": "Ok", "values": [{"$type": "inventory::Snapshot", "fields": {"key": "warehouse", "stock": 7, "version": 2, "operation": "read"}}]}, "semantics": "primordial-general-1"}

== inventory version entry
{"status": "complete", "run_id": "ver-1", "result": 2, "semantics": "primordial-general-1"}

== enqueue-1
{"status": "complete", "run_id": "enqueue-1", "result": {"$type": "Outcome<I64>", "tag": "Ok", "values": [0]}, "semantics": "primordial-general-1"}

== worker-1 (1)
{"status": "paused", "run_id": "worker-1", "result": null, "semantics": "primordial-general-1"}

== worker-1 (2)
{"status": "paused", "run_id": "worker-1", "result": null, "semantics": "primordial-general-1"}

== worker-1 (3)
{"status": "complete", "run_id": "worker-1", "result": {"$type": "Outcome<worker::WorkReceipt>", "tag": "Ok", "values": [{"$type": "worker::WorkReceipt", "fields": {"job": "sum-1", "status": "complete", "source": {"$opaque": "Artifact<Text>", "id": "sha256:748b0a9ea56dd9119a8dc63794383d2488c5186142728f5b67f0c9c6a6dabc54"}, "output": {"$opaque": "Artifact<Text>", "id": "sha256:a9e572433ddcff026eb96

== worker-1 (4, replay)
{"status": "complete", "run_id": "worker-1", "result": {"$type": "Outcome<worker::WorkReceipt>", "tag": "Ok", "values": 

== worker version entry {"queue":"jobs"}
{"status": "complete", "run_id": "wver-1", "result": 2, "semantics": "primordial-general-1"}

== shipped worker.json (expected 1) under new run ID worker-2
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_VERSION_CONFLICT", "message": "Mailbox version differs from expected version", "severity": "error", "line": 0, "column": 0, "module": null, "source": "language/apps/worker.prm", "span": null}}
(exit 1)
== {"queue":"jobs","expected":2} under new run ID worker-3
{"status": "complete", "run_id": "worker-3", "result": {"$type": "Outcome<worker::WorkReceipt>", "tag": "Err", "values": ["E_MAILBOX_EMPTY"]}, "semantics": "primordial-general-1"}
(exit 0)
== worker-3 again (replay)
{"status": "complete", "run_id": "worker-3", "result": {"$type": "Outcome<worker::WorkReceipt>", "tag": "Err", "values": ["E_MAILBOX_EMPTY"]}, "semantics": "primordial-general-1"}
(exit 0)
== store-info worker (mailbox rows)
{'artifacts': 2, 'g_children': 0, 'g_events': 10, 'g_intents': 0, 'g_mailboxes': 1, 'g_messages': 1, 'g_outbox': 1, 'g_provider_receipts': 0, 'g_reconciliations': 0, 'g_runs': 5, 'g_state': 0}
(exit 0)
```

### [L6] (cwd: /private/tmp/docs_r3)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; for f in language/examples/general/collections.prm language/examples/remembrance.prm; do printf "%-55s " $f; $P fmt $f --check --json | cut -c1-45; echo; done; for f in language/apps/*.prm; do printf "%-55s " $f; $P fmt $f --root language/apps --check --json | cut -c1-45; echo; done; for f in language/examples/rejected/*.prm; do printf "%-55s " $f; $P fmt $f --check --json | python3.11 -c "import sys,json; d=json.load(sys.stdin); print(d.get(\"status\"), d.get(\"diagnostic\",{}).get(\"code\"))"; done; printf "%-55s " language/proofs/examples/pure_scope.prm; $P fmt language/proofs/examples/pure_scope.prm --check --json | python3.11 -c "import sys,json; d=json.load(sys.stdin); print(d.get(\"status\"), d.get(\"diagnostic\",{}).get(\"code\"), d.get(\"diagnostic\",{}).get(\"message\"))"; echo "--- pure_scope checks:"; $P check language/proofs/examples/pure_scope.prm --json | cut -c1-60; echo; echo "--- SPEC-v1 inventory extracted and checked/formatted:"; mkdir -p /private/tmp/docs_r3/work/inv; awk "/^## Syntax and concept inventory/{f=1} f&&/^\`\`\`\$/{if(g){exit} g=1; next} g" language/SPEC-v1.md > /private/tmp/docs_r3/work/inv/example.prm; printf "module utilities;\n\nfn noop(value: I64) -> I64 {\n  return value;\n}\n" > /private/tmp/docs_r3/work/inv/utilities.prm; head -3 /private/tmp/docs_r3/work/inv/example.prm; $P check /private/tmp/docs_r3/work/inv/example.prm --json | cut -c1-80; echo; $P fmt /private/tmp/docs_r3/work/inv/example.prm --check --json | cut -c1-45; echo; $P run /private/tmp/docs_r3/work/inv/example.prm --inputs "{\"input\":[7]}" --json | cut -c1-60; echo; $P run /private/tmp/docs_r3/work/inv/example.prm --entry sign --inputs "{\"n\":-4}" --json | cut -c1-60; echo; $P run /private/tmp/docs_r3/work/inv/example.prm --entry cents --inputs "{\"item\":{\"\$type\":\"example::Item\",\"tag\":\"Product\",\"values\":[\"milk\",199]}}" --json | cut -c1-60; echo
```
```
language/examples/general/collections.prm               {"status": "formatted", "changed": false, "so

language/examples/remembrance.prm                       {"status": "formatted", "changed": false, "so

language/apps/apputil.prm                               {"status": "formatted", "changed": false, "so

language/apps/indexer.prm                               {"status": "formatted", "changed": false, "so

language/apps/inventory.prm                             {"status": "formatted", "changed": false, "so

language/apps/worker.prm                                {"status": "formatted", "changed": false, "so

language/examples/rejected/absence-is-not-evidence.prm  error E_TYPE
language/examples/rejected/undeclared-publication.prm   error E_EFFECT_MISSING
language/examples/rejected/use-after-compaction.prm     error E_CONSUMED
language/proofs/examples/pure_scope.prm                 error E_FORMAT Source requires canonical formatting
--- pure_scope checks:
{"status": "checked", "module": "pure_scope", "semantics": "

--- SPEC-v1 inventory extracted and checked/formatted:
module example;
import utilities;

{"status": "checked", "module": "example", "semantics": "primordial-general-1", 

{"status": "formatted", "changed": false, "so

{"status": "complete", "value": 7, "semantics": "primordial-

{"status": "complete", "value": -1, "semantics": "primordial

{"status": "complete", "value": 199, "semantics": "primordia
(exit 0)
```

### [L7] (cwd: /private/tmp/docs_r3/work/t7)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; for m in lr rl tt bb; do echo "--- $m: $(sed -n 4p $m.prm)"; $P check $m.prm --json | python3.11 -c "import sys,json; d=json.load(sys.stdin)[\"diagnostic\"]; print(d[\"code\"], repr(d[\"message\"]), f\"{d[\"line\"]}:{d[\"column\"]}\")"; done; echo "col 17 of line 4 in lr:"; sed -n 4p lr.prm | cut -c17; echo "col 14 of line 4 in rl:"; sed -n 4p rl.prm | cut -c14
```
```
--- lr:   return copies - who;
  File "<string>", line 1
    import sys,json; d=json.load(sys.stdin)["diagnostic"]; print(d["code"], repr(d["message"]), f"{d["line"]}:{d["column"]}")
                                                                                                      ^^^^
SyntaxError: f-string: unmatched '['
Exception ignored in: <_io.TextIOWrapper name='<stdout>' mode='w' encoding='utf-8'>
BrokenPipeError: [Errno 32] Broken pipe
--- rl:   return who - copies;
  File "<string>", line 1
    import sys,json; d=json.load(sys.stdin)["diagnostic"]; print(d["code"], repr(d["message"]), f"{d["line"]}:{d["column"]}")
                                                                                                      ^^^^
SyntaxError: f-string: unmatched '['
Exception ignored in: <_io.TextIOWrapper name='<stdout>' mode='w' encoding='utf-8'>
BrokenPipeError: [Errno 32] Broken pipe
--- tt:   return who == copies;
  File "<string>", line 1
    import sys,json; d=json.load(sys.stdin)["diagnostic"]; print(d["code"], repr(d["message"]), f"{d["line"]}:{d["column"]}")
                                                                                                      ^^^^
SyntaxError: f-string: unmatched '['
Exception ignored in: <_io.TextIOWrapper name='<stdout>' mode='w' encoding='utf-8'>
BrokenPipeError: [Errno 32] Broken pipe
--- bb:   return a && n;
  File "<string>", line 1
    import sys,json; d=json.load(sys.stdin)["diagnostic"]; print(d["code"], repr(d["message"]), f"{d["line"]}:{d["column"]}")
                                                                                                      ^^^^
SyntaxError: f-string: unmatched '['
Exception ignored in: <_io.TextIOWrapper name='<stdout>' mode='w' encoding='utf-8'>
BrokenPipeError: [Errno 32] Broken pipe
col 17 of line 4 in lr:
-
col 14 of line 4 in rl:
-
(exit 0)
```

### [L7] (cwd: /private/tmp/docs_r3/work/t7)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; for m in lr rl tt bb; do echo "--- $m: $(sed -n 4p $m.prm)"; $P check $m.prm --json | python3.11 -c "import sys,json; d=json.load(sys.stdin)[\"diagnostic\"]; print(d[\"code\"], repr(d[\"message\"]), str(d[\"line\"])+\":\"+str(d[\"column\"]))"; done; echo "col 17 of line 4 in lr: [$(sed -n 4p lr.prm | cut -c17)]"; echo "col 14 of line 4 in rl: [$(sed -n 4p rl.prm | cut -c14)]"; echo "col 14 of line 4 in tt: [$(sed -n 4p tt.prm | cut -c14)]"; echo "col 12 of line 4 in bb: [$(sed -n 4p bb.prm | cut -c12)]"
```
```
--- lr:   return copies - who;
E_TYPE 'Expected Text, received I64' 4:17
--- rl:   return who - copies;
E_TYPE 'Expected I64, received Text' 4:14
--- tt:   return who == copies;
E_TYPE 'Expected I64, received Text' 4:14
--- bb:   return a && n;
E_TYPE 'Expected I64, received Bool' 4:12
col 17 of line 4 in lr: [-]
col 14 of line 4 in rl: [-]
col 14 of line 4 in tt: [=]
col 12 of line 4 in bb: [&]
(exit 0)
```

### [C1] (cwd: /private/tmp/docs_r3)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; LEAN=/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean; $LEAN --version; echo "--- Lean install sentence check: archive name -> directory name -> bin/lean"; ls -d /private/tmp/primordial-proof-tools/* ; ls /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/ | head; which bsdtar tar; bsdtar --version; echo "bsdtar zstd support:"; bsdtar --help 2>&1 | grep -ci zstd; otool -L $(which bsdtar) 2>/dev/null | grep -iE "archive|zstd"; echo "--- receipt the sentence points at (existence and that it carries a sha256 field only):"; ls -la ~/Documents/primordial/ops/lean-toolchain-receipt.json; grep -c sha256 ~/Documents/primordial/ops/lean-toolchain-receipt.json; echo "=== contract: init-authority"; mkdir -p work/ctr/pre; $P contract init-authority --authority-dir work/ctr/pre --json; echo; mkdir -m 755 work/ctr/hand; $P contract approve language/apps/inventory.prm --root language/apps --spec language/proofs/examples/inventory-reserve.json --authority-dir work/ctr/hand --approval-name inv-r3 --lean $LEAN --json; echo; $P contract init-authority --authority-dir language/apps/authority --json; echo; $P contract init-authority --authority-dir work/ctr/auth --json; echo; ls -ld work/ctr/auth; ls -la work/ctr/auth; echo "=== approve without --lean:"; $P contract approve language/apps/inventory.prm --root language/apps --spec language/proofs/examples/inventory-reserve.json --authority-dir work/ctr/auth --approval-name inv-r3 --json; echo; echo "=== approve with --lean:"; $P contract approve language/apps/inventory.prm --root language/apps --spec language/proofs/examples/inventory-reserve.json --authority-dir work/ctr/auth --approval-name inv-r3 --lean $LEAN --json; echo; echo "=== check, my inputs {stock:30,amount:11}:"; $P contract check language/apps/inventory.prm --root language/apps --spec language/proofs/examples/inventory-reserve.json --authority-dir work/ctr/auth --approval-name inv-r3 --inputs "{\"stock\":30,\"amount\":11}" --lean $LEAN --json; echo; echo "=== check, {stock:12,amount:5} (README):"; $P contract check language/apps/inventory.prm --root language/apps --spec language/proofs/examples/inventory-reserve.json --authority-dir work/ctr/auth --approval-name inv-r3 --inputs "{\"stock\":12,\"amount\":5}" --lean $LEAN --json | cut -c1-200; echo; echo "=== check, main-shaped inputs:"; $P contract check language/apps/inventory.prm --root language/apps --spec language/proofs/examples/inventory-reserve.json --authority-dir work/ctr/auth --approval-name inv-r3 --inputs "$(cat language/apps/fixtures/inventory-reserve.json)" --lean $LEAN --json; echo; echo "=== check, stock -3:"; $P contract check language/apps/inventory.prm --root language/apps --spec language/proofs/examples/inventory-reserve.json --authority-dir work/ctr/auth --approval-name inv-r3 --inputs "{\"stock\":-3,\"amount\":1}" --lean $LEAN --json; echo; echo "=== check, amount 0 (expected Err by the spec):"; $P contract check language/apps/inventory.prm --root language/apps --spec language/proofs/examples/inventory-reserve.json --authority-dir work/ctr/auth --approval-name inv-r3 --inputs "{\"stock\":4,\"amount\":0}" --lean $LEAN --json | cut -c1-300; echo; echo "=== check without --lean:"; $P contract check language/apps/inventory.prm --root language/apps --spec language/proofs/examples/inventory-reserve.json --authority-dir work/ctr/auth --approval-name inv-r3 --inputs "{\"stock\":30,\"amount\":11}" --json; echo; echo "=== prove:"; $P contract prove language/apps/inventory.prm --root language/apps --spec language/proofs/examples/inventory-reserve.json --lean $LEAN --output work/ctr/inventory-proof.lean --json | cut -c1-600; echo; echo "=== prove with a wrong lean:"; $P contract prove language/apps/inventory.prm --root language/apps --spec language/proofs/examples/inventory-reserve.json --lean /usr/bin/true --json; echo; echo "=== approval after a source edit (copy of apps with a changed comment-free byte):"; rm -rf work/ctr/apps2; cp -r language/apps work/ctr/apps2; sed -i "" "s/insufficient stock/not enough stock/" work/ctr/apps2/inventory.prm; $P contract check work/ctr/apps2/inventory.prm --root work/ctr/apps2 --spec language/proofs/examples/inventory-reserve.json --authority-dir work/ctr/auth --approval-name inv-r3 --inputs "{\"stock\":30,\"amount\":11}" --lean $LEAN --json; echo
```
```
Lean (version 4.35.0, arm64-apple-darwin24.6.0, commit eb6cafb7290e8bd5f2937522d8d804f58f02bafc, Release)
--- Lean install sentence check: archive name -> directory name -> bin/lean
/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64
/private/tmp/primordial-proof-tools/lean.tar.zst
/private/tmp/primordial-proof-tools/provision.log
LICENSE
LICENSES
bin
include
lib
share
src
/usr/bin/bsdtar
/usr/bin/tar
bsdtar 3.5.3 - libarchive 3.7.4 zlib/1.2.12 liblzma/5.4.3 bz2lib/1.0.8 
bsdtar zstd support:
0
	/usr/lib/libarchive.2.dylib (compatibility version 9.0.0, current version 9.2.0)
--- receipt the sentence points at (existence and that it carries a sha256 field only):
-rw-r--r--@ 1 joona  staff  423 Oct 26 23:16 ~/Documents/primordial/ops/lean-toolchain-receipt.json
1
=== contract: init-authority
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "[Errno 17] File exists: 'work/ctr/pre'", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}

{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONTRACT_AUTHORITY", "message": "Authority directory must be private (0700)", "severity": "error", "line": 0, "column": 0, "module": null, "source": "language/apps/inventory.prm", "span": null}}

{"status": "authority_created", "directory": "/private/tmp/docs_r3/language/apps/authority"}

{"status": "authority_created", "directory": "/private/tmp/docs_r3/work/ctr/auth"}

drwx------@ 3 joona  wheel  96 Oct 31 08:01 work/ctr/auth
total 8
drwx------@ 3 joona  wheel   96 Oct 31 08:01 .
drwxr-xr-x@ 5 joona  wheel  160 Oct 31 08:01 ..
-rw-------@ 1 joona  wheel   32 Oct 31 08:01 signing.key
=== approve without --lean:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PROOF_TOOL", "message": "Proof-bearing approval requires explicit pinned Lean path", "severity": "error", "line": 0, "column": 0, "module": null, "source": "language/apps/inventory.prm", "span": null}}

=== approve with --lean:
{"status": "approved", "approval": "/private/tmp/docs_r3/work/ctr/auth/inv-r3.json", "binding": {"schema": "primordial-contract-approval-1", "semantics": "primordial-general-1", "program_hash": "cd7de5532921c04e3431d33cfff7c1243b99d1883dc80dc31d3221457e6287af", "spec_hash": "060ef750c909d534503b507d0e9edf29d701c04495beedc93dea82ec1de6bc77", "verifier_hash": "0fedbed7a168913e2fcc588fc67839ca7867e67a47893dac1e2803583a31bae6", "proof": {"toolchain": "Lean (version 4.35.0, arm64-apple-darwin24.6.0, commit eb6cafb7290e8bd5f2937522d8d804f58f02bafc, Release)", "lean_sha256": "d1d9c26a539f54fe839d2aa7760bf1ac1dd76a30b26e2c9684bebf2900038fcf", "proof_sha256": "98c6c71cf67dff98f2b4fda501c520c965b7fad6ec930e76a0b49e9e4365e331", "cases": 35, "axiom_output": "'PrimordialContract.obligation_1' depends on axioms: [propext]\n'PrimordialContract.obligation_2' depends on axioms: [propext]\n'PrimordialContract.obligation_3' depends on axioms: [propext]\n'PrimordialContract.obligation_4' depends on axioms: [propext]\n'PrimordialContract.obligation_5' depends on axioms: [propext]\n'PrimordialContract.obligation_6' depends on axioms: [propext]\n'PrimordialContract.obligation_7' depends on axioms: [propext]\n'PrimordialContract.obligation_8' depends on axioms: [propext]\n'PrimordialContract.obligation_9' depends on axioms: [propext]\n'PrimordialContract.obligation_10' depends on axioms: [propext]\n'PrimordialContract.obligation_11' depends on axioms: [propext]\n'PrimordialContract.obligation_12' depends on axioms: [propext]\n'PrimordialContract.obligation_13' depends on axioms: [propext]\n'PrimordialContract.obligation_14' depends on axioms: [propext]\n'PrimordialContract.obligation_15' depends on axioms: [propext]\n'PrimordialContract.obligation_16' depends on axioms: [propext]\n'PrimordialContract.obligation_17' depends on axioms: [propext]\n'PrimordialContract.obligation_18' depends on axioms: [propext]\n'PrimordialContract.obligation_19' depends on axioms: [propext]\n'PrimordialContract.obligation_20' depends on axioms: [propext]\n'PrimordialContract.obligation_21' depends on axioms: [propext]\n'PrimordialContract.obligation_22' depends on axioms: [propext]\n'PrimordialContract.obligation_23' depends on axioms: [propext]\n'PrimordialContract.obligation_24' depends on axioms: [propext]\n'PrimordialContract.obligation_25' depends on axioms: [propext]\n'PrimordialContract.obligation_26' depends on axioms: [propext]\n'PrimordialContract.obligation_27' depends on axioms: [propext]\n'PrimordialContract.obligation_28' depends on axioms: [propext]\n'PrimordialContract.obligation_29' depends on axioms: [propext]\n'PrimordialContract.obligation_30' depends on axioms: [propext]\n'PrimordialContract.obligation_31' depends on axioms: [propext]\n'PrimordialContract.obligation_32' depends on axioms: [propext]\n'PrimordialContract.obligation_33' depends on axioms: [propext]\n'PrimordialContract.obligation_34' depends on axioms: [propext]\n'PrimordialContract.obligation_35' depends on axioms: [propext]\n", "scope": "exact finite input product only"}}}

=== check, my inputs {stock:30,amount:11}:
{"status": "contract_checked", "value": {"$type": "Outcome<I64>", "tag": "Ok", "values": [19]}, "program_hash": "cd7de5532921c04e3431d33cfff7c1243b99d1883dc80dc31d3221457e6287af", "spec_hash": "060ef750c909d534503b507d0e9edf29d701c04495beedc93dea82ec1de6bc77", "proof_applies_to_input": false, "proof_scope": "exact finite input product only"}

=== check, {stock:12,amount:5} (README):
{"status": "contract_checked", "value": {"$type": "Outcome<I64>", "tag": "Ok", "values": [7]}, "program_hash": "cd7de5532921c04e3431d33cfff7c1243b99d1883dc80dc31d3221457e6287af", "spec_hash": "060ef75

=== check, main-shaped inputs:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONTRACT_SCHEMA", "message": "Unexpected or missing contract fields", "severity": "error", "line": 0, "column": 0, "module": null, "source": "language/apps/inventory.prm", "span": null}}

=== check, stock -3:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_REFINEMENT", "message": "Input violates refinement: stock", "severity": "error", "line": 0, "column": 0, "module": null, "source": "language/apps/inventory.prm", "span": null}}

=== check, amount 0 (expected Err by the spec):
{"status": "contract_checked", "value": {"$type": "Outcome<I64>", "tag": "Err", "values": ["quantity must be positive"]}, "program_hash": "cd7de5532921c04e3431d33cfff7c1243b99d1883dc80dc31d3221457e6287af", "spec_hash": "060ef750c909d534503b507d0e9edf29d701c04495beedc93dea82ec1de6bc77", "proof_applie

=== check without --lean:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PROOF_TOOL", "message": "Proof-bearing check requires explicit pinned Lean path", "severity": "error", "line": 0, "column": 0, "module": null, "source": "language/apps/inventory.prm", "span": null}}

=== prove:
{"toolchain": "Lean (version 4.35.0, arm64-apple-darwin24.6.0, commit eb6cafb7290e8bd5f2937522d8d804f58f02bafc, Release)", "lean_sha256": "d1d9c26a539f54fe839d2aa7760bf1ac1dd76a30b26e2c9684bebf2900038fcf", "proof_sha256": "98c6c71cf67dff98f2b4fda501c520c965b7fad6ec930e76a0b49e9e4365e331", "cases": 35, "axiom_output": "'PrimordialContract.obligation_1' depends on axioms: [propext]\n'PrimordialContract.obligation_2' depends on axioms: [propext]\n'PrimordialContract.obligation_3' depends on axioms: [propext]\n'PrimordialContract.obligation_4' depends on axioms: [propext]\n'PrimordialContract.obli

=== prove with a wrong lean:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PROOF_TOOL", "message": "Lean 4.35.0 is required", "severity": "error", "line": 0, "column": 0, "module": null, "source": "language/apps/inventory.prm", "span": null}}

=== approval after a source edit (copy of apps with a changed comment-free byte):
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONTRACT_APPROVAL", "message": "Approval does not match current program_hash", "severity": "error", "line": 0, "column": 0, "module": null, "source": "work/ctr/apps2/inventory.prm", "span": null}}
(exit 0)
```

### [N1] (cwd: /private/tmp/docs_r3/readme_notes)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; echo "--- extracted notes.prm:"; cat notes.prm; echo "--- extracted durable-run.sh:"; cat durable-run.sh; echo "--- extracted compile.sh:"; cat compile.sh; sed -e "s#python3 -m primordial#$P#" durable-run.sh > run1.sh; echo "=== run without --lock first (README: refused, no store):"; mkdir -p out; $P run notes.prm --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/notes.sqlite --run-id notes-1 --allow store.read,store.write,outbox.write --json; echo; ls out/; echo "=== block as written (1):"; bash run1.sh; echo "=== block as written (2):"; bash run1.sh | tail -1; echo "=== (3, replay):"; bash run1.sh | tail -1; echo "=== without grants:"; $P run notes.prm --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/notes2.sqlite --run-id notes-1 --lock primordial.lock --json; echo; ls out/; echo "=== edit notes.prm (body -> body2 in render), run --lock:"; cp notes.prm notes.prm.orig; sed -i "" "s/title, \": \"), body)/title, \" - \"), body)/" notes.prm; $P run notes.prm --entry persist --inputs "{\"title\":\"x\",\"body\":\"y\"}" --store out/notes.sqlite --run-id notes-2 --allow store.read,store.write,outbox.write --lock primordial.lock --json; echo; $P lock notes.prm --update --json; echo; echo "=== compile block as written (output path notes-native here):"; export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target; sed -e "s#python3 -m primordial#$P#" -e "/^export PRIMORDIAL_CARGO_TARGET_DIR/d" compile.sh > run2.sh; cat run2.sh; /usr/bin/time -p bash run2.sh 2>time.err; cat time.err; echo "=== binary lock rule from the README sentence:"; env -i ./notes-native --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write; echo "(exit $?)"; env -i ./notes-native --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write --lock primordial.lock; echo "(exit $?)"; echo "=== binary with the lock of the pre-edit program (module text differs from the embedded one):"; $P lock notes.prm.orig --output old.lock --json >/dev/null 2>&1 || cp primordial.lock old.lock; env -i ./notes-native --entry persist --inputs "{\"title\":\"a\",\"body\":\"b\"}" --store out/native.sqlite --run-id native-2 --allow store.read,store.write,outbox.write --lock old.lock; echo "(exit $?)"
```
```
--- extracted notes.prm:
module notes;

fn render(title: Text, body: Text) -> Text {
  return text_concat(text_concat(title, ": "), body);
}

task main(title: Text, body: Text) -> Text effects [] {
  return render(title, body);
}

task persist(title: Text, body: Text) -> Receipt effects [store.read, store.write, outbox.write] {
  let evidence: Artifact<Text> = remember(render(title, body));
  let paused: Unit = checkpoint();
  return publish(evidence);
}

`lock` writes `primordial.lock` beside `notes.prm` (status `created`, modules
`["notes"]`) and is needed once per program version. Without `--lock` the `run`
command is refused with `E_LOCK_REQUIRED` and no store file is created: a new durable
run identity requires a verified lockfile. The store's directory must exist
(`E_HOST_IO` otherwise); the file is created. The first invocation journals
`remember`, stops at `checkpoint()` and prints `{"status": "paused", ...}` with exit
status 0. The identical second invocation resumes after the checkpoint, publishes to
the local SQLite outbox and prints `"status": "complete"` with the `Receipt`; further
identical invocations replay that result without writing again, with or without
`--lock`, because `notes-1` now exists in the store. A second run ID in the same store
needs `--lock` again. Editing `notes.prm` after locking makes `run --lock`
`E_LOCK_MISMATCH` "Locked module notes has changed"; run `lock notes.prm --update`
when the change is intended. Changing the inputs, entry or source under the same run
ID is `E_RUN_MISMATCH`; give a new request a new run ID. Without grants the run is
refused before the store is opened: `E_PERMISSION` "Host has not granted:
outbox.write, store.read, store.write".

Grants name effects. `--allow a,b,c` grants the listed effects on every resource; it
is a host convenience, not a default. `--capabilities FILE` is the scoped form, a JSON
object with up to four keys:

```json
{"grants": {"store.read": ["default"], "store.write": ["default"], "outbox.write": ["default"],
            "state.read": ["warehouse"], "state.write": ["warehouse"],
            "mailbox.read": ["jobs"], "mailbox.send": ["jobs"], "mailbox.receive": ["jobs"],
            "file.read": ["config"]},
 "mailboxes": {"jobs": 4},
 "files": {"config": "config.txt"},
 "root": "."}
--- extracted durable-run.sh:
mkdir -p out
python3 -m primordial lock notes.prm
python3 -m primordial run notes.prm --entry persist \
  --inputs '{"title":"groceries","body":"milk"}' \
  --store out/notes.sqlite --run-id notes-1 \
  --allow store.read,store.write,outbox.write \
  --lock primordial.lock --json
--- extracted compile.sh:
export PRIMORDIAL_CARGO_TARGET_DIR=/path/to/cargo-cache   # optional, see below
python3 -m primordial compile notes.prm --output notes-native --json
./notes-native --inputs '{"title":"groceries","body":"milk"}'
=== run without --lock first (README: refused, no store):
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_TOKEN", "message": "Unexpected character '`'", "severity": "error", "line": 17, "column": 1, "module": null, "source": "notes.prm", "span": {"start": {"line": 17, "column": 1, "offset": 435}, "end": {"line": 17, "column": 2, "offset": 436}}}}

=== block as written (1):
E_TOKEN at 17:1: Unexpected character '`'
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_TOKEN", "message": "Unexpected character '`'", "severity": "error", "line": 17, "column": 1, "module": null, "source": "notes.prm", "span": {"start": {"line": 17, "column": 1, "offset": 435}, "end": {"line": 17, "column": 2, "offset": 436}}}}
=== block as written (2):
E_TOKEN at 17:1: Unexpected character '`'
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_TOKEN", "message": "Unexpected character '`'", "severity": "error", "line": 17, "column": 1, "module": null, "source": "notes.prm", "span": {"start": {"line": 17, "column": 1, "offset": 435}, "end": {"line": 17, "column": 2, "offset": 436}}}}
=== (3, replay):
E_TOKEN at 17:1: Unexpected character '`'
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_TOKEN", "message": "Unexpected character '`'", "severity": "error", "line": 17, "column": 1, "module": null, "source": "notes.prm", "span": {"start": {"line": 17, "column": 1, "offset": 435}, "end": {"line": 17, "column": 2, "offset": 436}}}}
=== without grants:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_TOKEN", "message": "Unexpected character '`'", "severity": "error", "line": 17, "column": 1, "module": null, "source": "notes.prm", "span": {"start": {"line": 17, "column": 1, "offset": 435}, "end": {"line": 17, "column": 2, "offset": 436}}}}

=== edit notes.prm (body -> body2 in render), run --lock:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_TOKEN", "message": "Unexpected character '`'", "severity": "error", "line": 17, "column": 1, "module": null, "source": "notes.prm", "span": {"start": {"line": 17, "column": 1, "offset": 436}, "end": {"line": 17, "column": 2, "offset": 437}}}}

{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_TOKEN", "message": "Unexpected character '`'", "severity": "error", "line": 17, "column": 1, "module": null, "source": "notes.prm", "span": {"start": {"line": 17, "column": 1, "offset": 436}, "end": {"line": 17, "column": 2, "offset": 437}}}}

=== compile block as written (output path notes-native here):
/private/tmp/docs_r3/venv/bin/primordial compile notes.prm --output notes-native --json
./notes-native --inputs '{"title":"groceries","body":"milk"}'
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_TOKEN", "message": "Unexpected character '`'", "severity": "error", "line": 17, "column": 1, "module": null, "source": "notes.prm", "span": {"start": {"line": 17, "column": 1, "offset": 436}, "end": {"line": 17, "column": 2, "offset": 437}}}}
run2.sh: line 2: ./notes-native: No such file or directory
real 0.04
user 0.03
sys 0.00
=== binary lock rule from the README sentence:
env: ./notes-native: No such file or directory
(exit 127)
env: ./notes-native: No such file or directory
(exit 127)
=== binary with the lock of the pre-edit program (module text differs from the embedded one):
cp: primordial.lock: No such file or directory
env: ./notes-native: No such file or directory
(exit 127)
(exit 0)
```

### [K1] (cwd: /private/tmp/docs_r3)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; df -g /private/tmp | tail -1; rm -rf pkgA; /usr/bin/time -p $P package --source language --output pkgA --json 2>pkg.time | cut -c1-400; echo; cat pkg.time; ls pkgA pkgA/raw 2>/dev/null | head -12; python3.11 -c "import json; r=json.load(open(\"pkgA/build-receipt.json\")); print({k: r[k] for k in r if \"setuptools\" in k.lower() or k in (\"python\",\"toolchain\",\"schema\")}); print([k for k in r])"; echo "--- venv setuptools:"; /private/tmp/docs_r3/venv/bin/python -c "import setuptools; print(setuptools.__version__)"; echo "--- pyproject line:"; grep -n "setuptools" language/pyproject.toml; echo "--- an interpreter with setuptools 79.0.1? (r2 venv, if present)"; for py in /private/tmp/docs_r2/reval_r2/venv/bin/python ~/Documents/primordial/.venv/bin/python; do [ -x $py ] && $py -c "import setuptools,sys; print(sys.executable, sys.version.split()[0], setuptools.__version__)"; done; echo "--- PEP 517 front end offline (pip wheel --no-index) to see whether it enforces the line without network:"; cd /private/tmp/docs_r3/language && /private/tmp/docs_r3/venv/bin/pip wheel --no-index --no-deps -w /private/tmp/docs_r3/pipwheel . 2>&1 | tail -4
```
```
/dev/disk3s5       228  190         9    96% 2018621 98812800    2%   /System/Volumes/Data
{"status": "built", "output": "pkgA", "epoch": 1792972800, "artifacts": {"primordial_language-0.1.0-py3-none-any.whl": {"sha256": "bd756dbb8858bd0ee14385266f6a6164e4276829d9db6b16da9a690bcdd68c99", "bytes": 259199, "members": 78}, "primordial_language-0.1.0.tar.gz": {"sha256": "516458a5cbb0fa051b81082ca0866f31372f1624fa268737ba931fed57c39210", "bytes": 247725, "members": 120, "content_sha256": "20

real 0.53
user 0.35
sys 0.14
pkgA:
build-receipt.json
primordial_language-0.1.0-py3-none-any.whl
primordial_language-0.1.0.tar.gz
raw

pkgA/raw:
primordial_language-0.1.0.tar.gz
{'setuptools': '79.0.1'}
['artifacts', 'epoch', 'inputs', 'inputs_sha256', 'interpreter', 'kind', 'limits', 'normalization', 'platform', 'raw_sdist_sha256', 'setuptools']
--- venv setuptools:
79.0.1
--- pyproject line:
6:requires = ["setuptools>=80.9"]
7:build-backend = "setuptools.build_meta"
40:[tool.setuptools.dynamic]
43:[tool.setuptools.packages.find]
48:[tool.setuptools.package-data]
--- an interpreter with setuptools 79.0.1? (r2 venv, if present)
~/Documents/primordial/.venv/bin/python 3.15.2 84.2.1
--- PEP 517 front end offline (pip wheel --no-index) to see whether it enforces the line without network:
│ exit code: 1
╰─> See above for output.

note: This error originates from a subprocess, and is likely not a problem with pip.
(exit 0)
```

### [N1] (cwd: /private/tmp/docs_r3/readme_notes)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; echo "--- extracted notes.prm:"; cat notes.prm; echo "--- extracted durable-run.sh:"; cat durable-run.sh; echo "--- extracted compile.sh:"; cat compile.sh; sed -e "s#python3 -m primordial#$P#" durable-run.sh > run1.sh; echo "=== run without --lock first (README: refused, no store):"; mkdir -p out; $P run notes.prm --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/notes.sqlite --run-id notes-1 --allow store.read,store.write,outbox.write --json; echo; ls out/; echo "=== block as written (1):"; bash run1.sh; echo "=== block as written (2):"; bash run1.sh | tail -1; echo "=== (3, replay):"; bash run1.sh | tail -1; echo "=== replay without --lock:"; $P run notes.prm --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/notes.sqlite --run-id notes-1 --allow store.read,store.write,outbox.write --json; echo; echo "=== without grants, fresh store path:"; $P run notes.prm --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/notes2.sqlite --run-id notes-1 --lock primordial.lock --json; echo; ls out/; echo "=== store dir missing:"; $P run notes.prm --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store nodir/notes.sqlite --run-id notes-9 --allow store.read,store.write,outbox.write --lock primordial.lock --json; echo; cp primordial.lock old.lock; echo "=== edit notes.prm (separator), run --lock under a new id:"; sed -i "" "s/title, \": \"), body)/title, \" - \"), body)/" notes.prm; $P run notes.prm --entry persist --inputs "{\"title\":\"x\",\"body\":\"y\"}" --store out/notes.sqlite --run-id notes-2 --allow store.read,store.write,outbox.write --lock primordial.lock --json; echo; $P lock notes.prm --update --json; echo; echo "=== compile block as written (edited notes.prm, updated lock):"; export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target; sed -e "s#python3 -m primordial#$P#" -e "/^export PRIMORDIAL_CARGO_TARGET_DIR/d" compile.sh > run2.sh; cat run2.sh; /usr/bin/time -p bash run2.sh 2>time.err | cut -c1-300; cat time.err; echo "=== binary lock rule from the README sentence:"; env -i ./notes-native --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write; echo "(exit $?)"; ls out/; env -i ./notes-native --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write --lock primordial.lock; echo "(exit $?)"; echo "=== binary with the pre-edit lock (module text differs from the embedded source):"; env -i ./notes-native --entry persist --inputs "{\"title\":\"a\",\"body\":\"b\"}" --store out/native.sqlite --run-id native-2 --allow store.read,store.write,outbox.write --lock old.lock; echo "(exit $?)"; echo "=== CLI resumes the binary run, binary replays:"; $P run notes.prm --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write --json; echo; env -i ./notes-native --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write; echo "(exit $?)"
```
```
--- extracted notes.prm:
--- extracted durable-run.sh:
mkdir -p out
python3 -m primordial lock notes.prm
python3 -m primordial run notes.prm --entry persist \
  --inputs '{"title":"groceries","body":"milk"}' \
  --store out/notes.sqlite --run-id notes-1 \
  --allow store.read,store.write,outbox.write \
  --lock primordial.lock --json
--- extracted compile.sh:
export PRIMORDIAL_CARGO_TARGET_DIR=/path/to/cargo-cache   # optional, see below
python3 -m primordial compile notes.prm --output notes-native --json
./notes-native --inputs '{"title":"groceries","body":"milk"}'
=== run without --lock first (README: refused, no store):
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PARSE", "message": "Expected 'task', found ''", "severity": "error", "line": 1, "column": 1, "module": null, "source": "notes.prm", "span": {"start": {"line": 1, "column": 1, "offset": 0}, "end": {"line": 1, "column": 1, "offset": 0}}}}

=== block as written (1):
E_ARGUMENT at 0:0: Lockfiles apply to general module programs, not v0.1 workflows
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_ARGUMENT", "message": "Lockfiles apply to general module programs, not v0.1 workflows", "severity": "error", "line": 0, "column": 0, "module": null, "source": "notes.prm", "span": null}}
=== block as written (2):
E_ARGUMENT at 0:0: Lockfiles apply to general module programs, not v0.1 workflows
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_ARGUMENT", "message": "Lockfiles apply to general module programs, not v0.1 workflows", "severity": "error", "line": 0, "column": 0, "module": null, "source": "notes.prm", "span": null}}
=== (3, replay):
E_ARGUMENT at 0:0: Lockfiles apply to general module programs, not v0.1 workflows
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_ARGUMENT", "message": "Lockfiles apply to general module programs, not v0.1 workflows", "severity": "error", "line": 0, "column": 0, "module": null, "source": "notes.prm", "span": null}}
=== replay without --lock:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PARSE", "message": "Expected 'task', found ''", "severity": "error", "line": 1, "column": 1, "module": null, "source": "notes.prm", "span": {"start": {"line": 1, "column": 1, "offset": 0}, "end": {"line": 1, "column": 1, "offset": 0}}}}

=== without grants, fresh store path:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_ARGUMENT", "message": "Lockfiles apply to general module programs, not v0.1 workflows", "severity": "error", "line": 0, "column": 0, "module": null, "source": "notes.prm", "span": null}}

=== store dir missing:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_ARGUMENT", "message": "Lockfiles apply to general module programs, not v0.1 workflows", "severity": "error", "line": 0, "column": 0, "module": null, "source": "notes.prm", "span": null}}

cp: primordial.lock: No such file or directory
=== edit notes.prm (separator), run --lock under a new id:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_ARGUMENT", "message": "Lockfiles apply to general module programs, not v0.1 workflows", "severity": "error", "line": 0, "column": 0, "module": null, "source": "notes.prm", "span": null}}

{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_ARGUMENT", "message": "Lockfiles apply to general module programs, not v0.1 workflows", "severity": "error", "line": 0, "column": 0, "module": null, "source": "notes.prm", "span": null}}

=== compile block as written (edited notes.prm, updated lock):
/private/tmp/docs_r3/venv/bin/primordial compile notes.prm --output notes-native --json
./notes-native --inputs '{"title":"groceries","body":"milk"}'
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PARSE", "message": "Expected 'task', found ''", "severity": "error", "line": 1, "column": 1, "module": null, "source": "notes.prm", "span": {"start": {"line": 1, "column": 1, "offset": 0}, "end": {"line": 1, "column":
run2.sh: line 2: ./notes-native: No such file or directory
real 0.03
user 0.02
sys 0.00
=== binary lock rule from the README sentence:
env: ./notes-native: No such file or directory
(exit 127)
env: ./notes-native: No such file or directory
(exit 127)
=== binary with the pre-edit lock (module text differs from the embedded source):
env: ./notes-native: No such file or directory
(exit 127)
=== CLI resumes the binary run, binary replays:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PARSE", "message": "Expected 'task', found ''", "severity": "error", "line": 1, "column": 1, "module": null, "source": "notes.prm", "span": {"start": {"line": 1, "column": 1, "offset": 0}, "end": {"line": 1, "column": 1, "offset": 0}}}}

env: ./notes-native: No such file or directory
(exit 127)
(exit 0)
```

### [C2] (cwd: /private/tmp/docs_r3)
```sh
LEAN=/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean; echo "--- does macOS bsdtar read the .tar.zst (list only):"; bsdtar -tf /private/tmp/primordial-proof-tools/lean.tar.zst 2>&1 | head -3; echo "(exit ${PIPESTATUS[0]})"; echo "--- member count and bin/lean member:"; bsdtar -tf /private/tmp/primordial-proof-tools/lean.tar.zst 2>/dev/null | grep -c . ; bsdtar -tf /private/tmp/primordial-proof-tools/lean.tar.zst 2>/dev/null | grep -E "^[^/]+/bin/lean$"; echo "--- GNU tar form named in the README (is unzstd present?):"; which unzstd zstd || echo "no zstd binary on PATH"; echo "--- archive sha256 (local file; not compared with the ops receipt, which this lane does not read):"; shasum -a 256 /private/tmp/primordial-proof-tools/lean.tar.zst | cut -c1-64; echo "--- proofs/README.md: proofs/check.py with the pinned lean (timeout 240 s):"; cd /private/tmp/docs_r3 && /usr/bin/time -p timeout 240 python3.11 language/proofs/check.py --lean $LEAN 2>&1 | tail -15
```
```
--- does macOS bsdtar read the .tar.zst (list only):
lean-4.35.0-darwin_aarch64/
lean-4.35.0-darwin_aarch64/LICENSE
lean-4.35.0-darwin_aarch64/bin/
(exit 0)
--- member count and bin/lean member:
18534
lean-4.35.0-darwin_aarch64/bin/lean
--- GNU tar form named in the README (is unzstd present?):
/opt/homebrew/bin/unzstd
/opt/homebrew/bin/zstd
--- archive sha256 (local file; not compared with the ops receipt, which this lane does not read):
c0c6f34f35ba1dcc5c4a5fd106fefab9eb5e8469712624dd2c868d51b63177c2
--- proofs/README.md: proofs/check.py with the pinned lean (timeout 240 s):
time: timeout: No such file or directory
real 0.00
user 0.00
sys 0.00
(exit 0)
```

### [K2] (cwd: /private/tmp/docs_r3)
```sh
echo "--- pip wheel (PEP 517 front end) offline, the lines that name setuptools:"; cd /private/tmp/docs_r3/language && /private/tmp/docs_r3/venv/bin/pip wheel --no-index --no-deps -w /private/tmp/docs_r3/pipwheel . 2>&1 | grep -iE "setuptools|Could not find|build dependencies|isolation" | head -6; cd /private/tmp/docs_r3; echo "--- pip wheel --no-build-isolation with setuptools 79.0.1 in the venv:"; cd /private/tmp/docs_r3/language && /private/tmp/docs_r3/venv/bin/pip wheel --no-index --no-deps --no-build-isolation -w /private/tmp/docs_r3/pipwheel . 2>&1 | grep -iE "setuptools|Successfully|error" | head -5; ls /private/tmp/docs_r3/pipwheel 2>/dev/null; cd /private/tmp/docs_r3; echo "--- package with setuptools unimportable (E_PACKAGE_TOOLCHAIN claim):"; /private/tmp/docs_r3/venv/bin/python - <<EOF
import sys, json
sys.modules["setuptools"] = None
from primordial.__main__ import main
sys.argv = ["primordial", "package", "--source", "language", "--output", "/private/tmp/docs_r3/pkgB", "--json"]
try:
    rc = main()
except SystemExit as e:
    rc = e.code
print("rc", rc)
EOF
echo "--- shipped build receipts under reports/: count recording setuptools 84.0.0 (grep only; files not read):"; grep -l "\"setuptools\": \"84.0.0\"" $(find /private/tmp/docs_r3/language/reports -name "build-receipt.json") 2>/dev/null | wc -l; find /private/tmp/docs_r3/language/reports -name "build-receipt.json" | wc -l; echo "--- README install block with the 3.15.2 interpreter (setuptools 84.2.1) builds too:"; cd /private/tmp/docs_r3/language && ~/Documents/primordial/.venv/bin/python -c "from setuptools import build_meta; build_meta.build_wheel(\"dist315\")" >/dev/null 2>&1; ls dist315
```
```
--- pip wheel (PEP 517 front end) offline, the lines that name setuptools:
  Installing build dependencies: started
  Installing build dependencies: finished with status 'error'
  × pip subprocess to install build dependencies did not run successfully.
      ERROR: Could not find a version that satisfies the requirement setuptools>=80.9 (from versions: none)
      ERROR: No matching distribution found for setuptools>=80.9
× pip subprocess to install build dependencies did not run successfully.
--- pip wheel --no-build-isolation with setuptools 79.0.1 in the venv:
Successfully built primordial-language
primordial_language-0.1.0-py3-none-any.whl
--- package with setuptools unimportable (E_PACKAGE_TOOLCHAIN claim):
{"status": "built", "output": "/private/tmp/docs_r3/pkgB", "epoch": 1792972800, "artifacts": {"primordial_language-0.1.0-py3-none-any.whl": {"sha256": "bd756dbb8858bd0ee14385266f6a6164e4276829d9db6b16da9a690bcdd68c99", "bytes": 259199, "members": 78}, "primordial_language-0.1.0.tar.gz": {"sha256": "516458a5cbb0fa051b81082ca0866f31372f1624fa268737ba931fed57c39210", "bytes": 247725, "members": 120, "content_sha256": "201afeb0e25a592286022bac2174a3459a544c8c0fecd2bd84b3ecec47c64580"}}, "inputs_sha256": "ebb899719d35a77d1e1f49cfdfec07657f2c3b9e648ba17bda6ba20f85d1abd5", "setuptools": "79.0.1", "interpreter": "3.11.17"}
rc 0
--- shipped build receipts under reports/: count recording setuptools 84.0.0 (grep only; files not read):
       1
       1
--- README install block with the 3.15.2 interpreter (setuptools 84.2.1) builds too:
primordial_language-0.1.0-py3-none-any.whl
(exit 0)
```

### [L9] (cwd: /private/tmp/docs_r3/work)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; B=./desk-native; python3.11 - <<EOF
import json, hashlib, pathlib
src = json.loads(pathlib.Path("app/primordial.lock").read_text())
def seal(d):
    d = json.loads(json.dumps(d)); d.pop("lock_hash", None)
    d["lock_hash"] = hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return d
v = {}
d = json.loads(json.dumps(src)); d["closure_hash"] = "0"*64; v["f1_closure_sealed"] = seal(d)
d = json.loads(json.dumps(src)); del d["modules"]["queue_util"]; v["f2_dropped_sealed"] = seal(d)
d = json.loads(json.dumps(src)); d["modules"]["phantom"] = {"bytes": 1, "imports": [], "path": "phantom.prm", "sha256": "a"*64}; v["f3_phantom_sealed"] = seal(d)
d = json.loads(json.dumps(src)); d["modules"]["queue_util"]["path"] = "../queue_util.prm"; v["f4_escape_sealed"] = seal(d)
d = json.loads(json.dumps(src)); d["modules"]["queue_util"]["path"] = "desk.prm"; v["f5_collision_sealed"] = seal(d)
d = json.loads(json.dumps(src)); d["modules"]["queue_util"]["bytes"] = 250; v["f6_bytes_sealed"] = seal(d)
for name, lock in v.items():
    pathlib.Path(f"app_lock/{name}.lock").write_text(json.dumps(lock, sort_keys=True, separators=(",", ":")))
print("written", list(v))
EOF
for c in f1_closure_sealed f2_dropped_sealed f3_phantom_sealed f4_escape_sealed f5_collision_sealed f6_bytes_sealed; do echo "--- $c CLI check --lock:"; $P check app/desk.prm --lock app_lock/$c.lock --json | python3.11 -c "import sys,json; d=json.load(sys.stdin); print(d[\"status\"], d.get(\"diagnostic\",{}).get(\"code\"), repr(d.get(\"diagnostic\",{}).get(\"message\")))"; echo "--- $c binary new id:"; env -i $B --entry persist --input-file app/actions.json --store out/forged-$c.sqlite --run-id f-1 --allow store.read,store.write,outbox.write --lock app_lock/$c.lock | python3.11 -c "import sys,json; d=json.load(sys.stdin); print(d[\"status\"], d.get(\"diagnostic\",{}).get(\"code\"), repr(d.get(\"diagnostic\",{}).get(\"message\")))"; done; ls out | grep forged || echo "no forged-* store created"; echo "=== reads no module files: binary + lock copied to an empty directory, new identity:"; mkdir -p /private/tmp/docs_r3/work/nomods/out; cp app/primordial.lock /private/tmp/docs_r3/work/nomods/only.lock; cp desk-native /private/tmp/docs_r3/work/nomods/; cd /private/tmp/docs_r3/work/nomods && ls; env -i ./desk-native --entry persist --inputs "{\"actions\":[]}" --store out/n.sqlite --run-id n-1 --allow store.read,store.write,outbox.write --lock only.lock; echo "(exit $?)"; echo "=== CLI with the same lock but no module files beside the entry (reference reads files):"; cd /private/tmp/docs_r3/work && mkdir -p nomods2 && cp app/desk.prm nomods2/ && cp app/primordial.lock nomods2/ && $P check nomods2/desk.prm --lock nomods2/primordial.lock --json | cut -c1-200
```
```
written ['f1_closure_sealed', 'f2_dropped_sealed', 'f3_phantom_sealed', 'f4_escape_sealed', 'f5_collision_sealed', 'f6_bytes_sealed']
--- f1_closure_sealed CLI check --lock:
error E_LOCK_MISMATCH 'Closure hash differs from lock'
--- f1_closure_sealed binary new id:
error E_LOCK_MISMATCH 'Closure hash differs from lock'
--- f2_dropped_sealed CLI check --lock:
error E_LOCK_MISMATCH "Closure differs from lock; unlocked: ['queue_util'], unused: []"
--- f2_dropped_sealed binary new id:
error E_LOCK_MISMATCH "Closure differs from lock; unlocked: ['queue_util'], unused: []"
--- f3_phantom_sealed CLI check --lock:
error E_LOCK_MISSING 'Locked module phantom is missing at phantom.prm'
--- f3_phantom_sealed binary new id:
error E_LOCK_MISMATCH "Closure differs from lock; unlocked: [], unused: ['phantom']"
--- f4_escape_sealed CLI check --lock:
error E_LOCK_ESCAPE 'Lock entry for queue_util is not a safe relative path'
--- f4_escape_sealed binary new id:
error E_LOCK_ESCAPE 'Lock entry for queue_util is not a safe relative path'
--- f5_collision_sealed CLI check --lock:
error E_LOCK_INVALID 'Lock entry for queue_util points at desk.prm instead of queue_util.prm'
--- f5_collision_sealed binary new id:
error E_LOCK_INVALID 'Lock entry for queue_util points at desk.prm instead of queue_util.prm'
--- f6_bytes_sealed CLI check --lock:
error E_LOCK_MISMATCH 'Locked module queue_util has changed'
--- f6_bytes_sealed binary new id:
error E_LOCK_MISMATCH 'Locked module queue_util has changed'
no forged-* store created
=== reads no module files: binary + lock copied to an empty directory, new identity:
desk-native
only.lock
out
{"result":null,"run_id":"n-1","semantics":"primordial-general-1","status":"paused"}
(exit 0)
=== CLI with the same lock but no module files beside the entry (reference reads files):
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISSING", "message": "Locked module queue_util is missing at queue_util.prm", "severity": "error", "line": 0, "c
(exit 0)
```

### [A1] (cwd: /private/tmp/docs_r3/work/ctor)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; for m in c1 c2 c3 c4; do echo "--- $m: $(sed -n 3p $m.prm) / $(sed -n 7p $m.prm)"; $P check $m.prm --json | cut -c1-150; echo; $P fmt $m.prm --check --json | python3.11 -c "import sys,json; d=json.load(sys.stdin); print(\"fmt:\", d.get(\"status\"), d.get(\"changed\"), d.get(\"diagnostic\",{}).get(\"code\"), repr(d.get(\"diagnostic\",{}).get(\"message\")))"; done; echo "--- fmt output of c1 (does the formatter rewrite Read to Read()?):"; $P fmt c1.prm --json | python3.11 -c "import sys,json; print(json.load(sys.stdin)[\"source\"].splitlines()[2])"; echo "--- trace: checking but non-matching sources, schema 2 and schema 1:"; cd /private/tmp/docs_r3/work; $P trace --store out/desk.sqlite --run-id desk-1 --source app_fix2/desk.prm | grep -E "^source:"; cp /private/tmp/docs_r3/language/examples/remembrance.prm rem2.prm; sed -i "" "s/Keep the source/Keep it/; s/The Forge records/The forge records/" rem2.prm; $P check rem2.prm --json | cut -c1-40; echo; $P trace --store out/rem.sqlite --run-id remembrance --source rem2.prm | grep -E "^(status|source):"
```
```
--- c1: union Request { Read, Add(I64) } /     Read() => 0,
{"status": "checked", "module": "c1", "semantics": "primordial-general-1", "closure_hash": "912fbed16470dd5c060a52835ddf63e8ccce7f240bcd60f09d2f7b8796

fmt: formatted False None None
--- c2: union Request { Read(), Add(I64) } /     Read() => 0,
{"status": "checked", "module": "c2", "semantics": "primordial-general-1", "closure_hash": "f228382a909cc83c7d7c1e0f25fe653212ed57be0ebcf5f3f748d4ac9e

fmt: formatted False None None
--- c3: union Request { Read, Add(I64) } /     Read => 0,
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PARSE", "message": "Expected '(', found '=>'", "severity": "error",

fmt: error None E_PARSE "Expected '(', found '=>'"
--- c4: union Request { Read, Add(I64) } / }
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_UNBOUND", "message": "Unknown binding Read", "severity": "error", "

fmt: error None E_UNBOUND 'Unknown binding Read'
--- fmt output of c1 (does the formatter rewrite Read to Read()?):
union Request { Read, Add(I64) }
--- trace: checking but non-matching sources, schema 2 and schema 1:
source: source does not match this run — no mapping given
{"status": "checked", "task": "remembran

status: undetermined — legacy journals record no run result; pass --source to distinguish complete from interrupted
source: source does not match this run — no mapping given
(exit 0)
```

### [N1] (cwd: /private/tmp/docs_r3/readme_notes)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; echo "--- extracted notes.prm:"; cat notes.prm; echo "--- extracted durable-run.sh:"; cat durable-run.sh; echo "--- extracted compile.sh:"; cat compile.sh; sed -e "s#python3 -m primordial#$P#" durable-run.sh > run1.sh; echo "=== run without --lock first (README: refused, no store):"; mkdir -p out; $P run notes.prm --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/notes.sqlite --run-id notes-1 --allow store.read,store.write,outbox.write --json; echo; ls out/; echo "=== block as written (1):"; bash run1.sh; echo "=== block as written (2):"; bash run1.sh | tail -1; echo "=== (3, replay):"; bash run1.sh | tail -1; echo "=== replay without --lock:"; $P run notes.prm --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/notes.sqlite --run-id notes-1 --allow store.read,store.write,outbox.write --json; echo; echo "=== without grants, fresh store path:"; $P run notes.prm --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/notes2.sqlite --run-id notes-1 --lock primordial.lock --json; echo; ls out/; echo "=== store dir missing:"; $P run notes.prm --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store nodir/notes.sqlite --run-id notes-9 --allow store.read,store.write,outbox.write --lock primordial.lock --json; echo; cp primordial.lock old.lock; echo "=== edit notes.prm (separator), run --lock under a new id:"; sed -i "" "s/title, \": \"), body)/title, \" - \"), body)/" notes.prm; grep -n "title, " notes.prm; $P run notes.prm --entry persist --inputs "{\"title\":\"x\",\"body\":\"y\"}" --store out/notes.sqlite --run-id notes-2 --allow store.read,store.write,outbox.write --lock primordial.lock --json; echo; $P lock notes.prm --update --json; echo; echo "=== compile block as written (edited notes.prm, updated lock):"; export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target; sed -e "s#python3 -m primordial#$P#" -e "/^export PRIMORDIAL_CARGO_TARGET_DIR/d" compile.sh > run2.sh; cat run2.sh; /usr/bin/time -p bash run2.sh 2>time.err | cut -c1-300; cat time.err; echo "=== binary lock rule from the README sentence:"; env -i ./notes-native --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write; echo "(exit $?)"; ls out/; env -i ./notes-native --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write --lock primordial.lock; echo "(exit $?)"; echo "=== binary with the pre-edit lock (module text differs from the embedded source):"; env -i ./notes-native --entry persist --inputs "{\"title\":\"a\",\"body\":\"b\"}" --store out/native.sqlite --run-id native-2 --allow store.read,store.write,outbox.write --lock old.lock; echo "(exit $?)"; echo "=== CLI resumes the binary run, binary replays:"; $P run notes.prm --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write --json; echo; env -i ./notes-native --entry persist --inputs "{\"title\":\"groceries\",\"body\":\"milk\"}" --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write; echo "(exit $?)"; ls notes-native.notices | wc -l
```
```
--- extracted notes.prm:
module notes;

fn render(title: Text, body: Text) -> Text {
  return text_concat(text_concat(title, ": "), body);
}

task main(title: Text, body: Text) -> Text effects [] {
  return render(title, body);
}

task persist(title: Text, body: Text) -> Receipt effects [store.read, store.write, outbox.write] {
  let evidence: Artifact<Text> = remember(render(title, body));
  let paused: Unit = checkpoint();
  return publish(evidence);
}
--- extracted durable-run.sh:
mkdir -p out
python3 -m primordial lock notes.prm
python3 -m primordial run notes.prm --entry persist \
  --inputs '{"title":"groceries","body":"milk"}' \
  --store out/notes.sqlite --run-id notes-1 \
  --allow store.read,store.write,outbox.write \
  --lock primordial.lock --json
--- extracted compile.sh:
export PRIMORDIAL_CARGO_TARGET_DIR=/path/to/cargo-cache   # optional, see below
python3 -m primordial compile notes.prm --output notes-native --json
./notes-native --inputs '{"title":"groceries","body":"milk"}'
=== run without --lock first (README: refused, no store):
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_REQUIRED", "message": "A new durable run identity requires --lock with a verified lockfile; run notes-1 does not exist in this store and nothing was created", "severity": "error", "line": 0, "column": 0, "module": null, "source": "notes.prm", "span": null}}

=== block as written (1):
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
=== block as written (2):
{"status": "complete", "run_id": "notes-1", "result": {"$opaque": "Receipt", "id": "f27ecd719b951aafc34085472d1ea456935ce716246e9b8546b590c095d476d9"}, "semantics": "primordial-general-1"}
=== (3, replay):
{"status": "complete", "run_id": "notes-1", "result": {"$opaque": "Receipt", "id": "f27ecd719b951aafc34085472d1ea456935ce716246e9b8546b590c095d476d9"}, "semantics": "primordial-general-1"}
=== replay without --lock:
{"status": "complete", "run_id": "notes-1", "result": {"$opaque": "Receipt", "id": "f27ecd719b951aafc34085472d1ea456935ce716246e9b8546b590c095d476d9"}, "semantics": "primordial-general-1"}

=== without grants, fresh store path:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PERMISSION", "message": "Host has not granted: outbox.write, store.read, store.write", "severity": "error", "line": 0, "column": 0, "module": null, "source": "notes.prm", "span": null}}

notes.sqlite
=== store dir missing:
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "[Errno 2] No such file or directory: 'nodir/notes.sqlite'", "severity": "error", "line": 0, "column": 0, "module": null, "source": "notes.prm", "span": null}}

=== edit notes.prm (separator), run --lock under a new id:
4:  return text_concat(text_concat(title, " - "), body);
8:  return render(title, body);
12:  let evidence: Artifact<Text> = remember(render(title, body));
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module notes has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "notes.prm", "span": null}}

{"status": "updated", "lockfile": "primordial.lock", "lock_hash": "ffc24ef3887dcef15e8438ddaf11d010d95b727d7d0b6334f851c4ae01d1ef0c", "closure_hash": "c973ca573793f6f2978ae107dc58d78009fe12dfd27f546414b4d85a6e56e5ea", "modules": ["notes"], "added": [], "removed": [], "changed": ["notes"]}

=== compile block as written (edited notes.prm, updated lock):
/private/tmp/docs_r3/venv/bin/primordial compile notes.prm --output notes-native --json
./notes-native --inputs '{"title":"groceries","body":"milk"}'
{"status": "compiled", "output": "notes-native", "format": "primordial-ir-1", "closure_hash": "c973ca573793f6f2978ae107dc58d78009fe12dfd27f546414b4d85a6e56e5ea", "semantics": "primordial-general-1", "entry_path": "notes.prm", "backend": "rust-aot-erased-1", "binary_sha256": "e2e90eaa39f5fcbd5bce8b90
{"closure_hash":"c973ca573793f6f2978ae107dc58d78009fe12dfd27f546414b4d85a6e56e5ea","semantics":"primordial-general-1","status":"complete","value":"groceries - milk"}
real 15.32
user 91.99
sys 8.48
=== binary lock rule from the README sentence:
{"diagnostic":{"code":"E_LOCK_REQUIRED","column":0,"line":0,"message":"A new durable run identity requires --lock with a verified lockfile; run native-1 does not exist in this store and nothing was created","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
notes.sqlite
{"result":null,"run_id":"native-1","semantics":"primordial-general-1","status":"paused"}
(exit 0)
=== binary with the pre-edit lock (module text differs from the embedded source):
{"diagnostic":{"code":"E_LOCK_MISMATCH","column":0,"line":0,"message":"Locked module notes has changed","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
(exit 1)
=== CLI resumes the binary run, binary replays:
{"status": "complete", "run_id": "native-1", "result": {"$opaque": "Receipt", "id": "91fa6249a3e315acc48b089c7fb6cb0d9b14847e07b15a39d2a0d66e1a9ccc11"}, "semantics": "primordial-general-1"}

{"result":{"$opaque":"Receipt","id":"91fa6249a3e315acc48b089c7fb6cb0d9b14847e07b15a39d2a0d66e1a9ccc11"},"run_id":"native-1","semantics":"primordial-general-1","status":"complete"}
(exit 0)
     121
(exit 0)
```

### [C3] (cwd: /private/tmp/docs_r3)
```sh
LEAN=/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean; df -g /private/tmp | tail -1; echo "--- bsdtar -xf of the bin/lean member only, into scratch:"; mkdir -p /private/tmp/docs_r3/leanx && cd /private/tmp/docs_r3/leanx && bsdtar -xf /private/tmp/primordial-proof-tools/lean.tar.zst lean-4.35.0-darwin_aarch64/bin/lean; echo "(exit $?)"; ls -la lean-4.35.0-darwin_aarch64/bin/; ./lean-4.35.0-darwin_aarch64/bin/lean --version; echo "(exit $?)"; cd /private/tmp/docs_r3; rm -rf /private/tmp/docs_r3/leanx; echo "--- proofs/check.py with the pinned lean (alarm 300 s):"; /usr/bin/time -p perl -e "alarm 300; exec @ARGV" python3.11 language/proofs/check.py --lean $LEAN 2>&1 | tail -12
```
```
/dev/disk3s5       228  190         9    96% 2019885 95711240    2%   /System/Volumes/Data
--- bsdtar -xf of the bin/lean member only, into scratch:
(exit 0)
total 104
drwxr-xr-x@ 3 joona  wheel     96 Oct 31 08:05 .
drwxr-xr-x@ 3 joona  wheel     96 Oct 31 08:05 ..
-rwxr-xr-x@ 1 joona  wheel  49968 Oct 12 19:06 lean
dyld[79409]: Library not loaded: @rpath/libInit_shared.dylib
  Referenced from: <4C4C4468-5555-3144-A1B1-78B72A172964> /private/tmp/docs_r3/leanx/lean-4.35.0-darwin_aarch64/bin/lean
  Reason: tried: '/private/tmp/docs_r3/leanx/lean-4.35.0-darwin_aarch64/lib/libInit_shared.dylib' (no such file), '/private/tmp/docs_r3/leanx/lean-4.35.0-darwin_aarch64/lib/lean/libInit_shared.dylib' (no such file), '/private/tmp/docs_r3/leanx/lean-4.35.0-darwin_aarch64/lib/libInit_shared.dylib' (no such file), '/private/tmp/docs_r3/leanx/lean-4.35.0-darwin_aarch64/lib/lean/libInit_shared.dylib' (no such file), '/usr/local/lib/libInit_shared.dylib' (no such file), '/usr/lib/libInit_shared.dylib' (no such file, not in dyld cache)
bash: line 1: 79409 Abort trap: 6           ./lean-4.35.0-darwin_aarch64/bin/lean --version
(exit 134)
--- proofs/check.py with the pinned lean (alarm 300 s):
      "output": ""
    },
    {
      "file": "CoreExamples.lean",
      "exit_code": 0,
      "output": "'Primordial.exampleProgram_typed' depends on axioms: [propext]\n'Primordial.example_yes' depends on axioms: [propext]\n'Primordial.example_no' depends on axioms: [propext]\n'Primordial.example_recursion_exhausts' depends on axioms: [propext]\n"
    }
  ]
}
real 3.60
user 1.33
sys 0.73
(exit 0)
```

### [K3] (cwd: /private/tmp/docs_r3)
```sh
echo "--- venv without pip/setuptools; run the installed package from its site-packages via PYTHONPATH (probe of E_PACKAGE_TOOLCHAIN only):"; python3.11 -m venv --without-pip /private/tmp/docs_r3/venv-nosetup; /private/tmp/docs_r3/venv-nosetup/bin/python -c "import setuptools" 2>&1 | tail -1; PYTHONPATH=/private/tmp/docs_r3/venv/lib/python3.11/site-packages /private/tmp/docs_r3/venv-nosetup/bin/python -m primordial package --source language --output /private/tmp/docs_r3/pkgC --json; echo "(exit $?)"; ls /private/tmp/docs_r3/pkgC 2>&1 | head -3
```
```
--- venv without pip/setuptools; run the installed package from its site-packages via PYTHONPATH (probe of E_PACKAGE_TOOLCHAIN only):
ModuleNotFoundError: No module named 'setuptools'
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PACKAGE_TOOLCHAIN", "message": "setuptools is required in the building interpreter: Traceback (most recent call last):\n  File \"<string>\", line 1, in <module>\nModuleNotFoundError: No module named 'setuptools'", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
(exit 1)
ls: /private/tmp/docs_r3/pkgC: No such file or directory
(exit 0)
```

### [A2] (cwd: /private/tmp/docs_r3/work/ctor)
```sh
P=/private/tmp/docs_r3/venv/bin/primordial; for m in c5 c6; do echo "--- $m: $(sed -n 3p $m.prm) / $(sed -n 6p $m.prm)"; $P check $m.prm --json | cut -c1-60; echo; $P fmt $m.prm --check --json | cut -c1-50; echo; done; echo "--- the shipped inventory.prm declaration line and its fmt verdict:"; grep -n "^union Request" /private/tmp/docs_r3/language/apps/inventory.prm; $P fmt /private/tmp/docs_r3/language/apps/inventory.prm --root /private/tmp/docs_r3/language/apps --check --json | cut -c1-50; echo; echo "--- SPEC-v1 sentence:"; grep -n "declares zero or more positional fields" /private/tmp/docs_r3/language/SPEC-v1.md | cut -c1-160; grep -n "Each construct has one spelling" /private/tmp/docs_r3/language/SPEC-v1.md | cut -c1-120
```
```
--- c5: union Request { Read, Add(I64) } /   return Read();
{"status": "checked", "module": "c5", "semantics": "primordi

{"status": "formatted", "changed": false, "source"

--- c6: union Request { Read(), Add(I64) } /   return Read();
{"status": "checked", "module": "c6", "semantics": "primordi

{"status": "formatted", "changed": false, "source"

--- the shipped inventory.prm declaration line and its fmt verdict:
4:union Request { Read, Add(I64), Reserve(I64) }
{"status": "formatted", "changed": false, "source"

--- SPEC-v1 sentence:
48:formatter paragraph at the end). Each construct has one spelling: comma-separated
(exit 0)
```
