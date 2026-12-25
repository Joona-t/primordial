# VAL-F-DOCS revalidation r1: transcript

Date: 2026-10-27. Fresh-context first-use tester (Claude), working in `/private/tmp/docs_r2/reval_r1/`
(the earlier trial's files under `/private/tmp/docs_r2/` were left untouched). Public documents read
before any command: `language/README.md`, `SPEC.md`, `SPEC-v1.md`, `apps/README.md`, `ROADMAP.md`,
`LICENSE`, `NOTICE`, `CONTRIBUTING.md`, plus `examples/general/collections.prm`, `apps/*.prm`,
`apps/fixtures/*.json`, `pyproject.toml`, `MANIFEST.in`. Per the lane instruction the only
non-public files read were the earlier report `validation/docs_r2/report.md` and the repair receipt
`reports/docs_repair_2.md`.

The documents were an `rsync` copy of the working tree's `language/` (excluding `out/`, stores,
`__pycache__`, `build/`, `dist/`), taken at the start of the session. `python3.11` is
`~/.local/bin/python3.11` (3.11.17); `$P` in the labels below is
`/private/tmp/docs_r2/reval_r1/venv/bin/primordial`, always run with `env -u PYTHONPATH`.
Compiles used `PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target`.
Every command below was run by this agent in this session through a small helper (`t.sh`) that
records the command and its combined stdout/stderr; the `[exit N]` line is the exit status of the
last command in each labelled block. Home directory paths are written as `~`.

## Program written for steps 2 to 7

`app/pricing.prm`:

```
module pricing;

record Price { cents: I64, currency: Text }

fn add(a: Price, b: Price) -> Price {
  return Price { cents: a.cents + b.cents, currency: a.currency };
}

fn show(p: Price) -> Text {
  return text_concat(text_concat(i64_text(p.cents), " "), p.currency);
}
```

`app/cart.prm`:

```
module cart;
import pricing;

union Item { Product(Text, I64), Coupon(I64), Note(Text) }

fn value(item: Item) -> pricing::Price {
  return match item {
    Product(name, cents) => pricing::Price { cents: cents, currency: "EUR" },
    Coupon(off) => pricing::Price { cents: -off, currency: "EUR" },
    Note(text) => pricing::Price { cents: 0, currency: "EUR" }
  };
}

fn total(items: List<Item>) -> pricing::Price {
  return match items {
    [] => pricing::Price { cents: 0, currency: "EUR" },
    [head, ..tail] => pricing::add(value(head), total(tail))
  };
}

task main(items: List<Item>) -> Text effects [] {
  return pricing::show(total(items));
}

task persist(items: List<Item>) -> Receipt effects [store.read, store.write, outbox.write] {
  let evidence: Artifact<Text> = remember(pricing::show(total(items)));
  let paused: Unit = checkpoint();
  return publish(evidence);
}
```

`app/items.json`:

```json
{"items": [
  {"$type": "cart::Item", "tag": "Product", "values": ["milk", 199]},
  {"$type": "cart::Item", "tag": "Product", "values": ["bread", 350]},
  {"$type": "cart::Item", "tag": "Coupon", "values": [100]},
  {"$type": "cart::Item", "tag": "Note", "values": ["paper bag"]}
]}
```

## Command log

### 1a build wheel (README Install, python3.11)
```sh
$ cd /private/tmp/docs_r2/reval_r1/language && python3.11 -c "from setuptools import build_meta; build_meta.build_wheel(\"dist\")"
```
```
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
~/.local/share/uv/python/cpython-3.11.17-macos-aarch64-none/lib/python3.11/site-packages/setuptools/command/build_py.py:215: _Warning: Package 'primordial.native_src.src' is absent from the `packages` configuration.
!!

        ********************************************************************************
        ############################
        # Package would be ignored #
        ############################
        Python recognizes 'primordial.native_src.src' as an importable package[^1],
        but it is absent from setuptools' `packages` configuration.

        This leads to an ambiguous overall configuration. If you want to distribute this
        package, please make sure that 'primordial.native_src.src' is explicitly added
        to the `packages` configuration field.

        Alternatively, you can also rely on setuptools' discovery methods
        (for example by using `find_namespace_packages(...)`/`find_namespace:`
        instead of `find_packages(...)`/`find:`).

        You can read more about "package discovery" on setuptools documentation page:

        - https://setuptools.pypa.io/en/latest/userguide/package_discovery.html

        If you don't want 'primordial.native_src.src' to be distributed and are
        already explicitly excluding 'primordial.native_src.src' via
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
~/.local/share/uv/python/cpython-3.11.17-macos-aarch64-none/lib/python3.11/site-packages/setuptools/command/build_py.py:215: _Warning: Package 'primordial.native_src.src.bin' is absent from the `packages` configuration.
!!

        ********************************************************************************
        ############################
        # Package would be ignored #
        ############################
        Python recognizes 'primordial.native_src.src.bin' as an importable package[^1],
        but it is absent from setuptools' `packages` configuration.

        This leads to an ambiguous overall configuration. If you want to distribute this
        package, please make sure that 'primordial.native_src.src.bin' is explicitly added
        to the `packages` configuration field.

        Alternatively, you can also rely on setuptools' discovery methods
        (for example by using `find_namespace_packages(...)`/`find_namespace:`
        instead of `find_packages(...)`/`find:`).

        You can read more about "package discovery" on setuptools documentation page:

        - https://setuptools.pypa.io/en/latest/userguide/package_discovery.html

        If you don't want 'primordial.native_src.src.bin' to be distributed and are
        already explicitly excluding 'primordial.native_src.src.bin' via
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
~/.local/share/uv/python/cpython-3.11.17-macos-aarch64-none/lib/python3.11/site-packages/setuptools/command/build_py.py:215: _Warning: Package 'primordial.notice_resources' is absent from the `packages` configuration.
!!

        ********************************************************************************
        ############################
        # Package would be ignored #
        ############################
        Python recognizes 'primordial.notice_resources' as an importable package[^1],
        but it is absent from setuptools' `packages` configuration.

        This leads to an ambiguous overall configuration. If you want to distribute this
        package, please make sure that 'primordial.notice_resources' is explicitly added
        to the `packages` configuration field.

        Alternatively, you can also rely on setuptools' discovery methods
        (for example by using `find_namespace_packages(...)`/`find_namespace:`
        instead of `find_packages(...)`/`find:`).

        You can read more about "package discovery" on setuptools documentation page:

        - https://setuptools.pypa.io/en/latest/userguide/package_discovery.html

        If you don't want 'primordial.notice_resources' to be distributed and are
        already explicitly excluding 'primordial.notice_resources' via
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
creating build/lib/primordial/native_src
copying primordial/native_src/Cargo.lock -> build/lib/primordial/native_src
copying primordial/native_src/Cargo.toml -> build/lib/primordial/native_src
creating build/lib/primordial/native_src/src
copying primordial/native_src/src/artifacts.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/capabilities.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/children.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/cli.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/codec.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/diagnostic.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/durable.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/execution.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/foreign.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/http.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/ir.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/lib.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/lock.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/mailbox.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/mcp.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/process.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/providers.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/types.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/value.rs -> build/lib/primordial/native_src/src
copying primordial/native_src/src/verify.rs -> build/lib/primordial/native_src/src
creating build/lib/primordial/native_src/src/bin
copying primordial/native_src/src/bin/checker.rs -> build/lib/primordial/native_src/src/bin
creating build/lib/primordial/notice_resources/rust-std-1.99.1
copying primordial/notice_resources/rust-std-1.99.1/COPYRIGHT -> build/lib/primordial/notice_resources/rust-std-1.99.1
copying primordial/notice_resources/rust-std-1.99.1/LICENSE-APACHE -> build/lib/primordial/notice_resources/rust-std-1.99.1
copying primordial/notice_resources/rust-std-1.99.1/LICENSE-MIT -> build/lib/primordial/notice_resources/rust-std-1.99.1
copying primordial/notice_resources/rust-std-1.99.1/SOURCE.json -> build/lib/primordial/notice_resources/rust-std-1.99.1
creating build/lib/primordial/notice_resources/system-configuration-0.5.1
copying primordial/notice_resources/system-configuration-0.5.1/LICENSE-APACHE -> build/lib/primordial/notice_resources/system-configuration-0.5.1
copying primordial/notice_resources/system-configuration-0.5.1/LICENSE-MIT -> build/lib/primordial/notice_resources/system-configuration-0.5.1
copying primordial/notice_resources/system-configuration-0.5.1/SOURCE.json -> build/lib/primordial/notice_resources/system-configuration-0.5.1
creating build/lib/primordial/notice_resources/system-configuration-sys-0.5.0
copying primordial/notice_resources/system-configuration-sys-0.5.0/LICENSE-APACHE -> build/lib/primordial/notice_resources/system-configuration-sys-0.5.0
copying primordial/notice_resources/system-configuration-sys-0.5.0/LICENSE-MIT -> build/lib/primordial/notice_resources/system-configuration-sys-0.5.0
copying primordial/notice_resources/system-configuration-sys-0.5.0/SOURCE.json -> build/lib/primordial/notice_resources/system-configuration-sys-0.5.0
copying primordial/proof_resources/ContractModel.lean -> build/lib/primordial/proof_resources
warning: build_py: byte-compiling is disabled, skipping.

installing to build/bdist.macosx-11.0-arm64/wheel
running install
running install_lib
creating build/bdist.macosx-11.0-arm64/wheel
creating build/bdist.macosx-11.0-arm64/wheel/primordial
copying build/lib/primordial/editor_cli.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/trace.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/formatter.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
creating build/bdist.macosx-11.0-arm64/wheel/primordial/native_src
copying build/lib/primordial/native_src/Cargo.toml -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src
copying build/lib/primordial/native_src/Cargo.lock -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src
creating build/bdist.macosx-11.0-arm64/wheel/primordial/native_src/src
copying build/lib/primordial/native_src/src/ir.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/types.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
creating build/bdist.macosx-11.0-arm64/wheel/primordial/native_src/src/bin
copying build/lib/primordial/native_src/src/bin/checker.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src/bin
copying build/lib/primordial/native_src/src/children.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/execution.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/lib.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/durable.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/foreign.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/verify.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/value.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/artifacts.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/codec.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/lock.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/http.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/process.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/mailbox.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/providers.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/diagnostic.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/capabilities.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/mcp.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/native_src/src/cli.rs -> build/bdist.macosx-11.0-arm64/wheel/./primordial/native_src/src
copying build/lib/primordial/lockfile.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/runtime_cli.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/interop_cli.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
creating build/bdist.macosx-11.0-arm64/wheel/primordial/general
copying build/lib/primordial/general/__init__.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial/general
copying build/lib/primordial/general/model.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial/general
copying build/lib/primordial/general/parser.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial/general
copying build/lib/primordial/general/evaluator.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial/general
copying build/lib/primordial/general/checker.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial/general
copying build/lib/primordial/diagnostics.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/native_backend.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/general_ir.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/concurrency.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/frontend.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/__init__.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/general_runtime.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/runtime.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/distribution_cli.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/notices.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/trace_cli.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/lsp.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/providers.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/interop.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/interop_broker.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/capabilities.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/packaging.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/contract_cli.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/migration_cli.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/contracts.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/mailbox.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
creating build/bdist.macosx-11.0-arm64/wheel/primordial/proof_resources
copying build/lib/primordial/proof_resources/__init__.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial/proof_resources
copying build/lib/primordial/proof_resources/ContractModel.lean -> build/bdist.macosx-11.0-arm64/wheel/./primordial/proof_resources
creating build/bdist.macosx-11.0-arm64/wheel/primordial/notice_resources
creating build/bdist.macosx-11.0-arm64/wheel/primordial/notice_resources/rust-std-1.99.1
copying build/lib/primordial/notice_resources/rust-std-1.99.1/LICENSE-APACHE -> build/bdist.macosx-11.0-arm64/wheel/./primordial/notice_resources/rust-std-1.99.1
copying build/lib/primordial/notice_resources/rust-std-1.99.1/SOURCE.json -> build/bdist.macosx-11.0-arm64/wheel/./primordial/notice_resources/rust-std-1.99.1
copying build/lib/primordial/notice_resources/rust-std-1.99.1/COPYRIGHT -> build/bdist.macosx-11.0-arm64/wheel/./primordial/notice_resources/rust-std-1.99.1
copying build/lib/primordial/notice_resources/rust-std-1.99.1/LICENSE-MIT -> build/bdist.macosx-11.0-arm64/wheel/./primordial/notice_resources/rust-std-1.99.1
creating build/bdist.macosx-11.0-arm64/wheel/primordial/notice_resources/system-configuration-0.5.1
copying build/lib/primordial/notice_resources/system-configuration-0.5.1/LICENSE-APACHE -> build/bdist.macosx-11.0-arm64/wheel/./primordial/notice_resources/system-configuration-0.5.1
copying build/lib/primordial/notice_resources/system-configuration-0.5.1/SOURCE.json -> build/bdist.macosx-11.0-arm64/wheel/./primordial/notice_resources/system-configuration-0.5.1
copying build/lib/primordial/notice_resources/system-configuration-0.5.1/LICENSE-MIT -> build/bdist.macosx-11.0-arm64/wheel/./primordial/notice_resources/system-configuration-0.5.1
creating build/bdist.macosx-11.0-arm64/wheel/primordial/notice_resources/system-configuration-sys-0.5.0
copying build/lib/primordial/notice_resources/system-configuration-sys-0.5.0/LICENSE-APACHE -> build/bdist.macosx-11.0-arm64/wheel/./primordial/notice_resources/system-configuration-sys-0.5.0
copying build/lib/primordial/notice_resources/system-configuration-sys-0.5.0/SOURCE.json -> build/bdist.macosx-11.0-arm64/wheel/./primordial/notice_resources/system-configuration-sys-0.5.0
copying build/lib/primordial/notice_resources/system-configuration-sys-0.5.0/LICENSE-MIT -> build/bdist.macosx-11.0-arm64/wheel/./primordial/notice_resources/system-configuration-sys-0.5.0
copying build/lib/primordial/bytecode.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/migration.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
copying build/lib/primordial/__main__.py -> build/bdist.macosx-11.0-arm64/wheel/./primordial
warning: install_lib: byte-compiling is disabled, skipping.

running install_egg_info
Copying primordial_language.egg-info to build/bdist.macosx-11.0-arm64/wheel/./primordial_language-0.1.0-py3.11.egg-info
running install_scripts
creating build/bdist.macosx-11.0-arm64/wheel/primordial_language-0.1.0.dist-info/WHEEL
creating '/private/tmp/docs_r2/reval_r1/language/dist/.tmp-2rdimx9e/primordial_language-0.1.0-py3-none-any.whl' and adding 'build/bdist.macosx-11.0-arm64/wheel' to it
adding 'primordial/__init__.py'
adding 'primordial/__main__.py'
adding 'primordial/bytecode.py'
adding 'primordial/capabilities.py'
adding 'primordial/concurrency.py'
adding 'primordial/contract_cli.py'
adding 'primordial/contracts.py'
adding 'primordial/diagnostics.py'
adding 'primordial/distribution_cli.py'
adding 'primordial/editor_cli.py'
adding 'primordial/formatter.py'
adding 'primordial/frontend.py'
adding 'primordial/general_ir.py'
adding 'primordial/general_runtime.py'
adding 'primordial/interop.py'
adding 'primordial/interop_broker.py'
adding 'primordial/interop_cli.py'
adding 'primordial/lockfile.py'
adding 'primordial/lsp.py'
adding 'primordial/mailbox.py'
adding 'primordial/migration.py'
adding 'primordial/migration_cli.py'
adding 'primordial/native_backend.py'
adding 'primordial/notices.py'
adding 'primordial/packaging.py'
adding 'primordial/providers.py'
adding 'primordial/runtime.py'
adding 'primordial/runtime_cli.py'
adding 'primordial/trace.py'
adding 'primordial/trace_cli.py'
adding 'primordial/general/__init__.py'
adding 'primordial/general/checker.py'
adding 'primordial/general/evaluator.py'
adding 'primordial/general/model.py'
adding 'primordial/general/parser.py'
adding 'primordial/native_src/Cargo.lock'
adding 'primordial/native_src/Cargo.toml'
adding 'primordial/native_src/src/artifacts.rs'
adding 'primordial/native_src/src/capabilities.rs'
adding 'primordial/native_src/src/children.rs'
adding 'primordial/native_src/src/cli.rs'
adding 'primordial/native_src/src/codec.rs'
adding 'primordial/native_src/src/diagnostic.rs'
adding 'primordial/native_src/src/durable.rs'
adding 'primordial/native_src/src/execution.rs'
adding 'primordial/native_src/src/foreign.rs'
adding 'primordial/native_src/src/http.rs'
adding 'primordial/native_src/src/ir.rs'
adding 'primordial/native_src/src/lib.rs'
adding 'primordial/native_src/src/lock.rs'
adding 'primordial/native_src/src/mailbox.rs'
adding 'primordial/native_src/src/mcp.rs'
adding 'primordial/native_src/src/process.rs'
adding 'primordial/native_src/src/providers.rs'
adding 'primordial/native_src/src/types.rs'
adding 'primordial/native_src/src/value.rs'
adding 'primordial/native_src/src/verify.rs'
adding 'primordial/native_src/src/bin/checker.rs'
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
[exit 0]
```

### 1b venv + pip install (README)
```sh
$ python3.11 -m venv /private/tmp/docs_r2/reval_r1/venv && /private/tmp/docs_r2/reval_r1/venv/bin/pip install --no-index --no-deps /private/tmp/docs_r2/reval_r1/language/dist/primordial_language-*.whl
```
```
Processing ./language/dist/primordial_language-0.1.0-py3-none-any.whl
Installing collected packages: primordial-language
Successfully installed primordial-language-0.1.0
[exit 0]
```

### 1c --version from /private/tmp, PYTHONPATH unset
```sh
$ cd /private/tmp && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial --version
```
```
0.1.0
[exit 0]
```

### 1d --help (README: seventeen subcommands, nine described)
```sh
$ cd /private/tmp && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial --help
```
```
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
[exit 0]
```

### 1e wheel contents: design/ and native_src
```sh
$ unzip -l /private/tmp/docs_r2/reval_r1/language/dist/primordial_language-*.whl | grep -c "design/"; unzip -l /private/tmp/docs_r2/reval_r1/language/dist/primordial_language-*.whl | grep -c native_src
```
```
0
23
[exit 0]
```

### 2a check new app (two modules, record, union, match)
```sh
$ cd /private/tmp && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check /private/tmp/docs_r2/reval_r1/app/cart.prm --json
```
```
{"status": "checked", "module": "cart", "semantics": "primordial-general-1", "closure_hash": "dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0", "functions": ["cart::main", "cart::persist", "cart::total", "cart::value", "pricing::add", "pricing::show"], "modules": ["cart", "pricing"]}
[exit 0]
```

### 2b run pure main
```sh
$ cd /private/tmp && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run /private/tmp/docs_r2/reval_r1/app/cart.prm --input-file /private/tmp/docs_r2/reval_r1/app/items.json --json
```
```
{"status": "complete", "value": "449 EUR", "semantics": "primordial-general-1", "closure_hash": "dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0"}
[exit 0]
```

### 2c fmt --check on my app (SPEC-v1 canonical layout)
```sh
$ cd /private/tmp && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial fmt /private/tmp/docs_r2/reval_r1/app/cart.prm --check; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial fmt /private/tmp/docs_r2/reval_r1/app/pricing.prm --check
```
```

[exit 0]
```

### 3a deliberate type error: Text where I64 expected
```sh
$ cd /private/tmp && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check /private/tmp/docs_r2/reval_r1/app_broken/cart.prm --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_TYPE", "message": "Expected I64, received Text", "severity": "error", "line": 8, "column": 53, "module": "cart", "source": "/private/tmp/docs_r2/reval_r1/app_broken/cart.prm", "span": {"start": {"line": 8, "column": 53, "offset": 205}, "end": {"line": 8, "column": 57, "offset": 209}}}}
[exit 1]
```

### 3a' same, text form
```sh
$ cd /private/tmp && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check /private/tmp/docs_r2/reval_r1/app_broken/cart.prm
```
```
E_TYPE at 8:53: Expected I64, received Text
[exit 1]
```

### 3b repair attempt 1 (guide: parse text and match its Outcome) with missing Err arm
```sh
$ cd /private/tmp && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check /private/tmp/docs_r2/reval_r1/app_broken/cart.prm --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_EXHAUSTIVE", "message": "Missing cases: Err", "severity": "error", "line": 9, "column": 25, "module": "cart", "source": "/private/tmp/docs_r2/reval_r1/app_broken/cart.prm", "span": {"start": {"line": 9, "column": 25, "offset": 207}, "end": {"line": 9, "column": 30, "offset": 212}}}}
[exit 1]
```

### 3c repair attempt 2 (guide: add an Err arm)
```sh
$ cd /private/tmp && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check /private/tmp/docs_r2/reval_r1/app_broken/cart.prm --json
```
```
{"status": "checked", "module": "cart", "semantics": "primordial-general-1", "closure_hash": "c63298b47d0baeeb0039e763d045fb63005dea61aa6bf1c6b42f662b7a13e39f", "functions": ["cart::main", "cart::persist", "cart::total", "cart::value", "pricing::add", "pricing::show"], "modules": ["cart", "pricing"]}
[exit 0]
```

### 3d run repaired program
```sh
$ cd /private/tmp && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run /private/tmp/docs_r2/reval_r1/app_broken/cart.prm --input-file /private/tmp/docs_r2/reval_r1/app_broken/items.json --json
```
```
{"status": "complete", "value": "449 EUR", "semantics": "primordial-general-1", "closure_hash": "c63298b47d0baeeb0039e763d045fb63005dea61aa6bf1c6b42f662b7a13e39f"}
[exit 0]
```

### 3e fmt --check on repaired program
```sh
$ cd /private/tmp && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial fmt /private/tmp/docs_r2/reval_r1/app_broken/cart.prm --check --json
```
```
{"status": "formatted", "changed": false, "source": "module cart;
import pricing;

union Item { Product(Text, I64), Coupon(I64), Note(Text) }

fn value(item: Item) -> pricing::Price {
  return match item {
    Product(name, cents) => {
      let parsed: I64 = match parse_i64(name) {
        Ok(n) => n,
        Err(reason) => cents
      };
      return pricing::Price { cents: parsed, currency: \"EUR\" };
    },
    Coupon(off) => pricing::Price { cents: -off, currency: \"EUR\" },
    Note(text) => pricing::Price { cents: 0, currency: \"EUR\" }
  };
}

fn total(items: List<Item>) -> pricing::Price {
  return match items {
    [] => pricing::Price { cents: 0, currency: \"EUR\" },
    [head, ..tail] => pricing::add(value(head), total(tail))
  };
}

task main(items: List<Item>) -> Text effects [] {
  return pricing::show(total(items));
}

task persist(items: List<Item>) -> Receipt effects [store.read, store.write, outbox.write] {
  let evidence: Artifact<Text> = remember(pricing::show(total(items)));
  let paused: Unit = checkpoint();
  return publish(evidence);
}
"}
[exit 0]
```

### 3f adversarial: import of missing module
```sh
$ cd /private/tmp && mkdir -p /private/tmp/docs_r2/reval_r1/app_imp && cp /private/tmp/docs_r2/reval_r1/app/*.prm /private/tmp/docs_r2/reval_r1/app_imp/ && sed -i '' 's/import pricing;/import pricing2;/' /private/tmp/docs_r2/reval_r1/app_imp/cart.prm && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check /private/tmp/docs_r2/reval_r1/app_imp/cart.prm --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_IMPORT", "message": "Missing or escaping module", "severity": "error", "line": 0, "column": 0, "module": null, "source": "/private/tmp/docs_r2/reval_r1/app_imp/cart.prm", "span": null}}
[exit 1]
```

### 3g adversarial: SPEC-v1 --root app/.. example
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check app/cart.prm --root app/.. --json; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check app/cart.prm --root app --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_IMPORT", "message": "Missing or escaping module", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/cart.prm", "span": null}}
{"status": "checked", "module": "cart", "semantics": "primordial-general-1", "closure_hash": "dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0", "functions": ["cart::main", "cart::persist", "cart::total", "cart::value", "pricing::add", "pricing::show"], "modules": ["cart", "pricing"]}
[exit 0]
```

### 3h adversarial: host op outside durable run -> E_HOST_REQUIRED
```sh
$ cd /private/tmp && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run /private/tmp/docs_r2/reval_r1/app/cart.prm --entry persist --input-file /private/tmp/docs_r2/reval_r1/app/items.json --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_REQUIRED", "message": "remember requires a granted host runtime", "severity": "error", "line": 26, "column": 34, "module": "cart", "source": "/private/tmp/docs_r2/reval_r1/app/cart.prm", "span": {"start": {"line": 26, "column": 34, "offset": 783}, "end": {"line": 26, "column": 42, "offset": 791}}}}
[exit 1]
```

### 4a compile natively (README compile section)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target && time env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial compile app/cart.prm --output cart-native --json
```
```
{"status": "compiled", "output": "cart-native", "format": "primordial-ir-1", "closure_hash": "dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0", "semantics": "primordial-general-1", "backend": "rust-aot-erased-1", "binary_sha256": "fb1c5121fc025c7c46d96775dae54ee19846f0e06c43d16e9fd79a08bd211e4b", "ir_sha256": "084088787b1063e053edd21187441c909fe53f2568a800fc279824a5ad126146", "generated_source_sha256": "e0e959b7d18e85804707e9c5b5f391a6acba6ab9b1f258dca69b73be9fa9ee74", "runtime_sources_sha256": "5625338b43ab2d5201207fad1b3a425ca88d2d80019bc174804afa03425c8cb9", "path_remap": {"/private/tmp/docs_r2/reval_r1/venv/lib/python3.11/site-packages/primordial/native_src": "/primordial-build/native_src", "/private/tmp/primordial-native-readiness/target/program-build": "/primordial-build/program", "~/.cargo/registry/src": "/primordial-build/registry"}, "rustflags_channel": "CARGO_ENCODED_RUSTFLAGS", "cleared_environment": [], "release_profile": {"opt-level": 3, "debug": 0, "split-debuginfo": "off", "strip": "debuginfo", "debug-assertions": false, "overflow-checks": false, "lto": false, "panic": "unwind", "incremental": false, "codegen-units": 16, "rpath": false}, "notices": {"path": "cart-native.notices", "status": "complete", "sha256": "52f19d9ee9c3b379440eab9b8e8e5be20a1e4614f6fe4e301f0af261109e784e", "packages": 116, "unresolved": 0}, "toolchain": "rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)"}
env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial compile    92.06s user 8.52s system 274% cpu 36.595 total
[exit 0]
```

### 6a lock the program (README: writes primordial.lock beside the entry)
```sh
$ cd /private/tmp && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial lock /private/tmp/docs_r2/reval_r1/app/cart.prm --json
```
```
{"status": "created", "lockfile": "/private/tmp/docs_r2/reval_r1/app/primordial.lock", "lock_hash": "1a6cc924d3c6d4a2e0b190673726c3235fa83704e12de32bac9c1de65f728a53", "closure_hash": "dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0", "modules": ["cart", "pricing"], "added": ["cart", "pricing"], "removed": [], "changed": []}
[exit 0]
```

### 6a' lock file contents
```sh
$ cat /private/tmp/docs_r2/reval_r1/app/primordial.lock
```
```
{"closure_hash":"dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0","entry":"cart","entry_path":"cart.prm","lock_hash":"1a6cc924d3c6d4a2e0b190673726c3235fa83704e12de32bac9c1de65f728a53","modules":{"cart":{"bytes":887,"imports":["pricing"],"path":"cart.prm","sha256":"183d3d1a862313cc86436423f3d9b4dc6f39e0638a50771ea9b9f6637e761fbb"},"pricing":{"bytes":271,"imports":[],"path":"pricing.prm","sha256":"3de70db87ec61aac79e057f82e9afa23326ab9e57b890966aa26389a6ed7acc5"}},"schema":"primordial-lock-1","semantics":"primordial-general-1"}
[exit 0]
```

### 6a'' lock again -> unchanged?
```sh
$ cd /private/tmp && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial lock /private/tmp/docs_r2/reval_r1/app/cart.prm --json
```
```
{"status": "unchanged", "lockfile": "/private/tmp/docs_r2/reval_r1/app/primordial.lock", "lock_hash": "1a6cc924d3c6d4a2e0b190673726c3235fa83704e12de32bac9c1de65f728a53", "closure_hash": "dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0", "modules": ["cart", "pricing"]}
[exit 0]
```

### 4b binary, empty environment, --inputs (README)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -i PATH=/nonexistent ./cart-native --inputs '{"items":[{"$type":"cart::Item","tag":"Product","values":["milk",199]},{"$type":"cart::Item","tag":"Coupon","values":[100]}]}'
```
```
{"closure_hash":"dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0","semantics":"primordial-general-1","status":"complete","value":"99 EUR"}
[exit 0]
```

### 4c binary, env -i, --input-file
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -i ./cart-native --input-file app/items.json --json
```
```
{"closure_hash":"dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0","semantics":"primordial-general-1","status":"complete","value":"449 EUR"}
[exit 0]
```

### 4d binary --help (README: E_ARGUMENT)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -i ./cart-native --help
```
```
{"diagnostic":{"code":"E_ARGUMENT","column":0,"line":0,"message":"Unknown or incomplete option --help","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
[exit 1]
```

### 4e binary with no inputs (README: E_INPUT)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -i ./cart-native
```
```
{"diagnostic":{"code":"E_INPUT","column":1,"line":21,"message":"Input object must match entry parameter names exactly","module":"cart","schema":"primordial-diagnostic-1","severity":"error","source":"primordial-source://dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0/cart.prm","span":{"end":{"column":5,"line":21,"offset":570},"start":{"column":1,"line":21,"offset":566}}},"status":"error"}
[exit 1]
```

### 4e' binary --root (README: E_ARGUMENT Unknown or incomplete option --root)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -i ./cart-native --root app --input-file app/items.json
```
```
{"diagnostic":{"code":"E_ARGUMENT","column":0,"line":0,"message":"Unknown or incomplete option --root","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
[exit 1]
```

### 4f binary new durable identity WITHOUT --lock (README: E_LOCK_REQUIRED, nothing created)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -i ./cart-native --entry persist --input-file app/items.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write; ls out/
```
```
{"diagnostic":{"code":"E_LOCK_REQUIRED","column":0,"line":0,"message":"A new durable run identity requires --lock with a verified lockfile; run native-1 does not exist in this store and nothing was created","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
[exit 0]
```

### 4g binary new durable identity WITH --lock (README: paused)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -i ./cart-native --entry persist --input-file app/items.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write --lock app/primordial.lock; ls out/
```
```
{"result":null,"run_id":"native-1","semantics":"primordial-general-1","status":"paused"}
native.sqlite
[exit 0]
```

### 4h reference CLI resumes the binary's run, no lock
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app/cart.prm --entry persist --input-file app/items.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write --json
```
```
{"status": "complete", "run_id": "native-1", "result": {"$opaque": "Receipt", "id": "ef5e3f018f87fa0058672f3f3f527b469266e52a03e0d2d18776b176dd7607b6"}, "semantics": "primordial-general-1"}
[exit 0]
```

### 4i binary replays, no lock (README: resuming needs no lock)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -i ./cart-native --entry persist --input-file app/items.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write
```
```
{"result":{"$opaque":"Receipt","id":"ef5e3f018f87fa0058672f3f3f527b469266e52a03e0d2d18776b176dd7607b6"},"run_id":"native-1","semantics":"primordial-general-1","status":"complete"}
[exit 0]
```

### 4j binary ungranted durable run (README: same E_PERMISSION text as CLI)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -i ./cart-native --entry persist --input-file app/items.json --store out/native2.sqlite --run-id native-2 --lock app/primordial.lock; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app/cart.prm --entry persist --input-file app/items.json --store out/native2.sqlite --run-id native-2 --lock app/primordial.lock --json; ls out/
```
```
{"diagnostic":{"code":"E_PERMISSION","column":0,"line":0,"message":"Host has not granted: outbox.write, store.read, store.write","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PERMISSION", "message": "Host has not granted: outbox.write, store.read, store.write", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/cart.prm", "span": null}}
native.sqlite
[exit 0]
```

### 4k binary --lock with a lock of a different closure (README: E_LOCK_MISMATCH Closure hash differs from lock)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial lock app_broken/cart.prm --json >/dev/null && env -i ./cart-native --entry persist --input-file app/items.json --store out/native3.sqlite --run-id native-3 --allow store.read,store.write,outbox.write --lock app_broken/primordial.lock; ls out/
```
```
{"diagnostic":{"code":"E_LOCK_MISMATCH","column":0,"line":0,"message":"Closure hash differs from lock","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
native.sqlite
[exit 0]
```

### 4l binary --lock nonexistent (README: E_LOCK_MISSING same messages)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -i ./cart-native --entry persist --input-file app/items.json --store out/native3.sqlite --run-id native-3 --allow store.read,store.write,outbox.write --lock nope.lock; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app/cart.prm --entry persist --input-file app/items.json --store out/native3.sqlite --run-id native-3 --allow store.read,store.write,outbox.write --lock nope.lock --json
```
```
{"diagnostic":{"code":"E_LOCK_MISSING","column":0,"line":0,"message":"Lockfile cannot be read: No such file or directory (os error 2)","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISSING", "message": "Lockfile cannot be read: [Errno 2] No such file or directory: 'nope.lock'", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/cart.prm", "span": null}}
[exit 1]
```

### 4m binary runtime-inspect subcommand
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -i ./cart-native runtime-inspect --store out/native.sqlite --run-id native-1 | head -c 700
```
```
{"children":[],"events":[{"address":"entry:cart::persist/cart:783:0","input_hash":"0b7b626a2b2b83a0b717c34a8bdd21440ad9f35ddf698324688202abee1230d9","op":"remember","result":"{\"$opaque\":\"Artifact<Text>\",\"id\":\"sha256:ff03e3f68cd30cad556b9960478abb857972ddc82426bd8fbf209943375f4a4d\"}","run":"native-1"},{"address":"entry:cart::persist/cart:843:0","input_hash":"4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945","op":"checkpoint","result":"null","run":"native-1"},{"address":"entry:cart::persist/cart:866:0","input_hash":"2c58cdbfc94d07f1be09160cf97cdfdbb64f2dc4b9106ec2913c9283ed8055bf","op":"publish","result":"{\"$opaque\":\"Receipt\",\"id\":\"ef5e3f018f87fa0058672f3f3f527b4
[exit 0]
```

### 4f' exit status of binary E_LOCK_REQUIRED and E_PERMISSION alone
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -i ./cart-native --entry persist --input-file app/items.json --store out/nolock.sqlite --run-id x-1 --allow store.read,store.write,outbox.write; echo rc=$?; env -i ./cart-native --entry persist --input-file app/items.json --store out/nolock.sqlite --run-id x-1 --lock app/primordial.lock; echo rc=$?; ls out/
```
```
{"diagnostic":{"code":"E_LOCK_REQUIRED","column":0,"line":0,"message":"A new durable run identity requires --lock with a verified lockfile; run x-1 does not exist in this store and nothing was created","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
rc=1
{"diagnostic":{"code":"E_PERMISSION","column":0,"line":0,"message":"Host has not granted: outbox.write, store.read, store.write","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
rc=1
native.sqlite
[exit 0]
```

### 5a reference CLI, new durable identity without --lock (README: E_LOCK_REQUIRED, no store created)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app/cart.prm --entry persist --input-file app/items.json --store out/cart.sqlite --run-id cart-1 --allow store.read,store.write,outbox.write --json; echo rc=$?; ls out/
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_REQUIRED", "message": "A new durable run identity requires --lock with a verified lockfile; run cart-1 does not exist in this store and nothing was created", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/cart.prm", "span": null}}
rc=1
native.sqlite
[exit 0]
```

### 5b first invocation with --lock (README: paused, exit 0)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app/cart.prm --entry persist --input-file app/items.json --store out/cart.sqlite --run-id cart-1 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json; echo rc=$?
```
```
{"status": "paused", "run_id": "cart-1", "result": null, "semantics": "primordial-general-1"}
rc=0
[exit 0]
```

### 5c identical second invocation (README: complete with Receipt)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app/cart.prm --entry persist --input-file app/items.json --store out/cart.sqlite --run-id cart-1 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json
```
```
{"status": "complete", "run_id": "cart-1", "result": {"$opaque": "Receipt", "id": "fed3c7d98a4922e8fc38d0feb3bdf437c15b1611b02487cd490d56069ab4fe9a"}, "semantics": "primordial-general-1"}
[exit 0]
```

### 5d replay without --lock (README: works for an existing ID)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app/cart.prm --entry persist --input-file app/items.json --store out/cart.sqlite --run-id cart-1 --allow store.read,store.write,outbox.write --json
```
```
{"status": "complete", "run_id": "cart-1", "result": {"$opaque": "Receipt", "id": "fed3c7d98a4922e8fc38d0feb3bdf437c15b1611b02487cd490d56069ab4fe9a"}, "semantics": "primordial-general-1"}
[exit 0]
```

### 5e changed input under same run ID (README: E_RUN_MISMATCH)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app/cart.prm --entry persist --inputs '{"items":[]}' --store out/cart.sqlite --run-id cart-1 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_RUN_MISMATCH", "message": "Run source/modules/inputs/entry/semantics/adapter differ", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/cart.prm", "span": null}}
[exit 1]
```

### 5f second run ID in same store without --lock (README: E_LOCK_REQUIRED again)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app/cart.prm --entry persist --inputs '{"items":[]}' --store out/cart.sqlite --run-id cart-2 --allow store.read,store.write,outbox.write --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_REQUIRED", "message": "A new durable run identity requires --lock with a verified lockfile; run cart-2 does not exist in this store and nothing was created", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/cart.prm", "span": null}}
[exit 1]
```

### 5f' cart-3 paused once (for trace of a paused run)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app/cart.prm --entry persist --inputs '{"items":[]}' --store out/cart.sqlite --run-id cart-3 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json
```
```
{"status": "paused", "run_id": "cart-3", "result": null, "semantics": "primordial-general-1"}
[exit 0]
```

### 5g runtime-inspect
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial runtime-inspect --store out/cart.sqlite --run-id cart-1 --json | head -c 900
```
```
{"run": {"id": "cart-1", "identity": "{\"adapter\":\"extractive-stub-v1\",\"closure_hash\":\"dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0\",\"entry\":\"persist\",\"inputs\":{\"items\":[{\"$type\":\"cart::Item\",\"tag\":\"Product\",\"values\":[\"milk\",199]},{\"$type\":\"cart::Item\",\"tag\":\"Product\",\"values\":[\"bread\",350]},{\"$type\":\"cart::Item\",\"tag\":\"Coupon\",\"values\":[100]},{\"$type\":\"cart::Item\",\"tag\":\"Note\",\"values\":[\"paper bag\"]}]},\"semantics\":\"primordial-general-1\"}", "result": "{\"$opaque\":\"Receipt\",\"id\":\"fed3c7d98a4922e8fc38d0feb3bdf437c15b1611b02487cd490d56069ab4fe9a\"}"}, "events": [{"run": "cart-1", "address": "entry:cart::persist/cart:783:0", "op": "remember", "input_hash": "0b7b626a2b2b83a0b717c34a8bdd21440ad9f35ddf698324688202abee1230d9", "result": "{\"$opaque\":\"Artifact<Text>\",\"id\":\"sha256:ff03e3f68cd30cad556b9
[exit 0]
```

### 5h inspect on a schema-2 store (README: E_STORE_SCHEMA Store schema is not Primordial Core v1)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial inspect --store out/cart.sqlite --run-id cart-1 --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_STORE_SCHEMA", "message": "Store schema is not Primordial Core v1", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
[exit 1]
```

### 5i trace plain
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial trace --store out/cart.sqlite --run-id cart-1
```
```
run cart-1  store out/cart.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 19f56dbbcd9351f5…)
status: complete (value) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=dac8231716c0974b…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['items'] sha256=1773e275e3cc6b45…
result: Receipt fed3c7d98a4922e8fc38d0feb3bdf437c15b1611b02487cd490d56069ab4fe9a
calls (3 journaled, 0 uncertain):
    0  remember         entry:cart::persist/cart:783:0  in=0b7b626a2b2b…  -> Artifact<Text> sha256:ff03e3f68cd30cad556b9960478abb857972ddc82426bd8fbf209943375f4a4d
    1  checkpoint       entry:cart::persist/cart:843:0  in=4f53cda18c2b…  -> Unit
    2  publish          entry:cart::persist/cart:866:0  in=2c58cdbfc94d…  -> Receipt fed3c7d98a4922e8fc38d0feb3bdf437c15b1611b02487cd490d56069ab4fe9a
artifacts (1 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
  sha256:ff03e3f68cd30cad556b9960478abb857972ddc82426bd8fbf209943375f4a4d  integrity=ok  bytes=7  sources=0
outbox (1):
  entry:cart::persist/cart:866:0  artifact=sha256:ff03e3f68cd30cad556b9960478abb857972ddc82426bd8fbf209943375f4a4d  bytes=7  sha256=be796e0c105d45c4…
children (0):
provider receipts (0; environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)):
source: not provided (pass --source FILE [--root R] to map addresses)
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote no row.
[exit 0]
```

### 5j trace --source (README: module:line:column when closure matches)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial trace --store out/cart.sqlite --run-id cart-1 --source app/cart.prm
```
```
run cart-1  store out/cart.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 19f56dbbcd9351f5…)
status: complete (value) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=dac8231716c0974b…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['items'] sha256=1773e275e3cc6b45…
result: Receipt fed3c7d98a4922e8fc38d0feb3bdf437c15b1611b02487cd490d56069ab4fe9a
calls (3 journaled, 0 uncertain):
    0  remember         entry:cart::persist/cart:783:0  in=0b7b626a2b2b…  -> Artifact<Text> sha256:ff03e3f68cd30cad556b9960478abb857972ddc82426bd8fbf209943375f4a4d
        cart:26:34  let evidence: Artifact<Text> = remember(pricing::show(total(items)));
    1  checkpoint       entry:cart::persist/cart:843:0  in=4f53cda18c2b…  -> Unit
        cart:27:22  let paused: Unit = checkpoint();
    2  publish          entry:cart::persist/cart:866:0  in=2c58cdbfc94d…  -> Receipt fed3c7d98a4922e8fc38d0feb3bdf437c15b1611b02487cd490d56069ab4fe9a
        cart:28:10  return publish(evidence);
artifacts (1 referenced; hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)):
  sha256:ff03e3f68cd30cad556b9960478abb857972ddc82426bd8fbf209943375f4a4d  integrity=ok  bytes=7  sources=0
outbox (1):
  entry:cart::persist/cart:866:0  artifact=sha256:ff03e3f68cd30cad556b9960478abb857972ddc82426bd8fbf209943375f4a4d  bytes=7  sha256=be796e0c105d45c4…
children (0):
provider receipts (0; environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)):
source: matched dac8231716c0974b…
note: The journal records no diagnostic: a run that stopped on a host diagnostic or an interrupted process keeps its committed calls and a NULL result only. The diagnostic code, message and position were printed by the CLI that ran it and are not recoverable here.
note: This trace read one run with a read-only connection; it replayed nothing and wrote no row.
[exit 0]
```

### 5k trace --show-bodies --json
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial trace --store out/cart.sqlite --run-id cart-1 --show-bodies --json | head -c 1200
```
```
{"status": "complete", "status_reason": "g_runs.result is recorded", "outcome": "value", "run": {"id": "cart-1", "identity": {"semantics": "primordial-general-1", "closure_hash": "dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0", "entry": "persist", "adapter": "extractive-stub-v1", "inputs": {"keys": ["items"], "sha256": "1773e275e3cc6b45b5d98f49e6c890c67d9cd6206cff9b9e66be088ff9c98355", "value": {"items": [{"$type": "cart::Item", "tag": "Product", "values": ["milk", 199]}, {"$type": "cart::Item", "tag": "Product", "values": ["bread", 350]}, {"$type": "cart::Item", "tag": "Coupon", "values": [100]}, {"$type": "cart::Item", "tag": "Note", "values": ["paper bag"]}]}}}, "result": {"kind": "opaque", "type": "Receipt", "id": "fed3c7d98a4922e8fc38d0feb3bdf437c15b1611b02487cd490d56069ab4fe9a"}}, "calls": [{"index": 0, "state": "complete", "op": "remember", "address": "entry:cart::persist/cart:783:0", "input_hash": "0b7b626a2b2b83a0b717c34a8bdd21440ad9f35ddf698324688202abee1230d9", "result": {"kind": "opaque", "type": "Artifact<Text>", "id": "sha256:ff03e3f68cd30cad556b9960478abb857972ddc82426bd8fbf209943375f4a4d"}}, {"index": 1, "state": "complete", "op": "checkpoint", "a
[exit 0]
```

### 5l trace with mismatched source (README: source does not match this run)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial trace --store out/cart.sqlite --run-id cart-1 --source app_broken/cart.prm | head -5
```
```
run cart-1  store out/cart.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 19f56dbbcd9351f5…)
status: complete (value) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=dac8231716c0974b…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['items'] sha256=1773e275e3cc6b45…
result: Receipt fed3c7d98a4922e8fc38d0feb3bdf437c15b1611b02487cd490d56069ab4fe9a
[exit 0]
```

### 5m trace of a paused run
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial trace --store out/cart.sqlite --run-id cart-3 | head -4
```
```
run cart-3  store out/cart.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 19f56dbbcd9351f5…)
status: paused — no result recorded and the last journaled call is a checkpoint; a resumed run that failed before its next call looks the same
identity: semantics=primordial-general-1  closure_hash=dac8231716c0974b…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['items'] sha256=eef46741adfc3a9f…
[exit 0]
```

### 5m' trace of the binary's store
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial trace --store out/native.sqlite --run-id native-1 --source app/cart.prm | head -8
```
```
run native-1  store out/native.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 ffa3bc30bf06428f…)
status: complete (value) — g_runs.result is recorded
identity: semantics=primordial-general-1  closure_hash=dac8231716c0974b…  entry=persist  adapter=extractive-stub-v1
inputs: keys=['items'] sha256=1773e275e3cc6b45…
result: Receipt ef5e3f018f87fa0058672f3f3f527b469266e52a03e0d2d18776b176dd7607b6
calls (3 journaled, 0 uncertain):
    0  remember         entry:cart::persist/cart:783:0  in=0b7b626a2b2b…  -> Artifact<Text> sha256:ff03e3f68cd30cad556b9960478abb857972ddc82426bd8fbf209943375f4a4d
        cart:26:34  let evidence: Artifact<Text> = remember(pricing::show(total(items)));
[exit 0]
```

### 5n README notes.prm durable block, literally (python3 -> python3.11, PYTHONPATH=language, cwd = copied checkout's language/ parent)
```sh
$ cd /private/tmp/docs_r2/reval_r1/language && export PYTHONPATH=/private/tmp/docs_r2/reval_r1/language && PATH=$HOME/.local/bin:$PATH && alias python3=python3.11 && sed 's/python3 /python3.11 /' /private/tmp/docs_r2/reval_r1/readme_notes/durable.sh > /private/tmp/docs_r2/reval_r1/readme_notes/durable-run.sh && zsh /private/tmp/docs_r2/reval_r1/readme_notes/durable-run.sh && echo '--- second' && zsh /private/tmp/docs_r2/reval_r1/readme_notes/durable-run.sh && echo '--- third' && zsh /private/tmp/docs_r2/reval_r1/readme_notes/durable-run.sh && ls out/ && cat primordial.lock | head -c 300
```
```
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
--- second
{
  "status": "unchanged",
  "lockfile": "primordial.lock",
  "lock_hash": "889a9855a811fe9cac32b53305cac1d32db8c884a64083fab763ebf44d6cd63b",
  "closure_hash": "a69abd9e4da2e3463b674f7986a237bae3ceb628b63c509becd1a200987daf8a",
  "modules": [
    "notes"
  ]
}
{"status": "complete", "run_id": "notes-1", "result": {"$opaque": "Receipt", "id": "f27ecd719b951aafc34085472d1ea456935ce716246e9b8546b590c095d476d9"}, "semantics": "primordial-general-1"}
--- third
{
  "status": "unchanged",
  "lockfile": "primordial.lock",
  "lock_hash": "889a9855a811fe9cac32b53305cac1d32db8c884a64083fab763ebf44d6cd63b",
  "closure_hash": "a69abd9e4da2e3463b674f7986a237bae3ceb628b63c509becd1a200987daf8a",
  "modules": [
    "notes"
  ]
}
{"status": "complete", "run_id": "notes-1", "result": {"$opaque": "Receipt", "id": "f27ecd719b951aafc34085472d1ea456935ce716246e9b8546b590c095d476d9"}, "semantics": "primordial-general-1"}
notes.sqlite
{"closure_hash":"a69abd9e4da2e3463b674f7986a237bae3ceb628b63c509becd1a200987daf8a","entry":"notes","entry_path":"notes.prm","lock_hash":"889a9855a811fe9cac32b53305cac1d32db8c884a64083fab763ebf44d6cd63b","modules":{"notes":{"bytes":434,"imports":[],"path":"notes.prm","sha256":"524806808335a68a3957389
[exit 0]
```

### 5o apps/README walkthrough, literally, from the copied checkout root (python3 -> python3.11)
```sh
$ cd /private/tmp/docs_r2/reval_r1/appsrun && export PATH=$HOME/.local/bin:$PATH && zsh -c 'source ./setup.sh; echo --- indexer; zsh ./indexer.sh | head -c 400; echo; echo --- add x3; zsh ./add.sh; zsh ./add.sh; zsh ./add.sh; echo --- reserve x2; zsh ./reserve.sh; zsh ./reserve.sh; echo --- read; zsh ./read.sh; echo --- enqueue; zsh ./enqueue.sh; echo --- worker x3; zsh ./worker.sh; zsh ./worker.sh; zsh ./worker.sh; ls language/out; ls language/apps | grep lock || echo no-lock-under-apps'
```
```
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
--- indexer
{"status": "complete", "value": {"$type": "Outcome<indexer::Index>", "tag": "Ok", "values": [{"$type": "indexer::Index", "fields": {"documents": [{"$type": "indexer::Document", "fields": {"id": "doc-a", "text": "green 

### 5o apps/README walkthrough, literally, from the copied checkout root (python3 -> python3.11)
```sh
$ cd /private/tmp/docs_r2/reval_r1/appsrun && export PATH=$HOME/.local/bin:$PATH && source ./setup.sh && echo --- indexer && zsh ./indexer.sh > indexer.out; echo rc=$?; python3.11 -c "import json;d=json.load(open('indexer.out'));print(d['status']);v=d['value'];print(v['tag'], [x for x in str(v)[:0]]);print(json.dumps(v['values'][0]['fields']['answers'])[:400])"; echo --- add x3; zsh ./add.sh; zsh ./add.sh; zsh ./add.sh; echo --- reserve x2; zsh ./reserve.sh; zsh ./reserve.sh; echo --- read; zsh ./read.sh; echo --- enqueue; zsh ./enqueue.sh; echo --- worker x3; zsh ./worker.sh; zsh ./worker.sh; zsh ./worker.sh; ls language/out; ls language/apps | grep lock || echo no-lock-under-apps
```
```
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
--- indexer
rc=0
Traceback (most recent call last):
  File "<string>", line 1, in <module>
KeyError: 'answers'
complete
Ok []
--- add x3
{"status": "paused", "run_id": "add-1", "result": null, "semantics": "primordial-general-1"}
{"status": "complete", "run_id": "add-1", "result": {"$type": "Outcome<inventory::Snapshot>", "tag": "Ok", "values": [{"$type": "inventory::Snapshot", "fields": {"key": "warehouse", "stock": 12, "version": 1, "operation": "add"}}]}, "semantics": "primordial-general-1"}
{"status": "complete", "run_id": "add-1", "result": {"$type": "Outcome<inventory::Snapshot>", "tag": "Ok", "values": [{"$type": "inventory::Snapshot", "fields": {"key": "warehouse", "stock": 12, "version": 1, "operation": "add"}}]}, "semantics": "primordial-general-1"}
--- reserve x2
{"status": "paused", "run_id": "reserve-1", "result": null, "semantics": "primordial-general-1"}
{"status": "complete", "run_id": "reserve-1", "result": {"$type": "Outcome<inventory::Snapshot>", "tag": "Ok", "values": [{"$type": "inventory::Snapshot", "fields": {"key": "warehouse", "stock": 7, "version": 2, "operation": "reserve"}}]}, "semantics": "primordial-general-1"}
--- read
{"status": "complete", "run_id": "read-1", "result": {"$type": "Outcome<inventory::Snapshot>", "tag": "Ok", "values": [{"$type": "inventory::Snapshot", "fields": {"key": "warehouse", "stock": 7, "version": 2, "operation": "read"}}]}, "semantics": "primordial-general-1"}
--- enqueue
{"status": "complete", "run_id": "enqueue-1", "result": {"$type": "Outcome<I64>", "tag": "Ok", "values": [0]}, "semantics": "primordial-general-1"}
--- worker x3
{"status": "paused", "run_id": "worker-1", "result": null, "semantics": "primordial-general-1"}
{"status": "paused", "run_id": "worker-1", "result": null, "semantics": "primordial-general-1"}
{"status": "complete", "run_id": "worker-1", "result": {"$type": "Outcome<worker::WorkReceipt>", "tag": "Ok", "values": [{"$type": "worker::WorkReceipt", "fields": {"job": "sum-1", "status": "complete", "source": {"$opaque": "Artifact<Text>", "id": "sha256:748b0a9ea56dd9119a8dc63794383d2488c5186142728f5b67f0c9c6a6dabc54"}, "output": {"$opaque": "Artifact<Text>", "id": "sha256:a9e572433ddcff026eb963b3b87ca5501f9874f4d6c51922eda868bc262ec397"}, "publication": {"$opaque": "Receipt", "id": "22949fa70bbf979501f4c7c9afb5a2d973e60697887e54675d04be5689a2ff69"}}}]}, "semantics": "primordial-general-1"}
inventory.lock
inventory.sqlite
worker.lock
worker.sqlite
no-lock-under-apps
[exit 0]
```

### 6b lock copy, verify with check/run/compile --lock
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial lock app_lock/cart.prm --json && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check app_lock/cart.prm --lock app_lock/primordial.lock --json && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app_lock/cart.prm --input-file app_lock/items.json --lock app_lock/primordial.lock --json
```
```
{"status": "created", "lockfile": "app_lock/primordial.lock", "lock_hash": "1a6cc924d3c6d4a2e0b190673726c3235fa83704e12de32bac9c1de65f728a53", "closure_hash": "dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0", "modules": ["cart", "pricing"], "added": ["cart", "pricing"], "removed": [], "changed": []}
{"status": "checked", "module": "cart", "semantics": "primordial-general-1", "closure_hash": "dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0", "functions": ["cart::main", "cart::persist", "cart::total", "cart::value", "pricing::add", "pricing::show"], "modules": ["cart", "pricing"]}
{"status": "complete", "value": "449 EUR", "semantics": "primordial-general-1", "closure_hash": "dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0"}
[exit 0]
```

### 6c tamper the imported module, then check/run/compile with --lock (SPEC-v1: E_LOCK_MISMATCH before load/store/build)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && sed -i '' 's/" "), p.currency/" "), "USD"/' app_lock/pricing.prm && grep -n USD app_lock/pricing.prm && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check app_lock/cart.prm --lock app_lock/primordial.lock --json; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app_lock/cart.prm --input-file app_lock/items.json --lock app_lock/primordial.lock --json; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app_lock/cart.prm --entry persist --input-file app_lock/items.json --store out/tamper.sqlite --run-id t-1 --allow store.read,store.write,outbox.write --lock app_lock/primordial.lock --json; ls out/ | grep tamper || echo no-tamper-store; PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial compile app_lock/cart.prm --output tamper-native --lock app_lock/primordial.lock --json; ls tamper-native* 2>&1
```
```
10:  return text_concat(text_concat(i64_text(p.cents), " "), "USD");
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module pricing has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/cart.prm", "span": null}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module pricing has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/cart.prm", "span": null}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module pricing has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/cart.prm", "span": null}}
no-tamper-store
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISMATCH", "message": "Locked module pricing has changed", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/cart.prm", "span": null}}
zsh:1: no matches found: tamper-native*
[exit 1]
```

### 6d tampered program without --lock runs (lock optional for pure run)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app_lock/cart.prm --input-file app_lock/items.json --json
```
```
{"status": "complete", "value": "449 USD", "semantics": "primordial-general-1", "closure_hash": "9de3954142ca1a20fda151e2985930c50e918baf1914b5b9f5de4756e77d1519"}
[exit 0]
```

### 6e lock --update after intended change (repair guide)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial lock app_lock/cart.prm --update --json && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check app_lock/cart.prm --lock app_lock/primordial.lock --json
```
```
{"status": "updated", "lockfile": "app_lock/primordial.lock", "lock_hash": "6e8d3f06723d304c99a7e7d31c6f0dedfccf2471f227bed3c619c4c88fae82d9", "closure_hash": "9de3954142ca1a20fda151e2985930c50e918baf1914b5b9f5de4756e77d1519", "modules": ["cart", "pricing"], "added": [], "removed": [], "changed": ["pricing"]}
{"status": "checked", "module": "cart", "semantics": "primordial-general-1", "closure_hash": "9de3954142ca1a20fda151e2985930c50e918baf1914b5b9f5de4756e77d1519", "functions": ["cart::main", "cart::persist", "cart::total", "cart::value", "pricing::add", "pricing::show"], "modules": ["cart", "pricing"]}
[exit 0]
```

### 6f missing module -> E_LOCK_MISSING; E_LOCK_EXISTS for second program at same path
```sh
$ cd /private/tmp/docs_r2/reval_r1 && mv app_lock/pricing.prm app_lock/pricing.prm.bak && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check app_lock/cart.prm --lock app_lock/primordial.lock --json; mv app_lock/pricing.prm.bak app_lock/pricing.prm; cp readme_notes/notes.prm app_lock/notes.prm && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial lock app_lock/notes.prm --json; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial lock app_lock/notes.prm --output app_lock/notes.lock --json | head -3
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_MISSING", "message": "Locked module pricing is missing at pricing.prm", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/cart.prm", "span": null}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_EXISTS", "message": "Lockfile exists and differs; pass --update to replace it", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app_lock/notes.prm", "span": null}}
{"status": "created", "lockfile": "app_lock/notes.lock", "lock_hash": "889a9855a811fe9cac32b53305cac1d32db8c884a64083fab763ebf44d6cd63b", "closure_hash": "a69abd9e4da2e3463b674f7986a237bae3ceb628b63c509becd1a200987daf8a", "modules": ["notes"], "added": ["notes"], "removed": [], "changed": []}
[exit 0]
```

### 6g lock on a v0.1 workflow (README: E_ARGUMENT)
```sh
$ cd /private/tmp/docs_r2/reval_r1/language && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run examples/remembrance.prm --store out/v01.sqlite --run-id r --allow store.read,store.write,model.call,outbox.write --lock primordial.lock --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_ARGUMENT", "message": "Lockfiles apply to general module programs, not v0.1 workflows", "severity": "error", "line": 0, "column": 0, "module": null, "source": "examples/remembrance.prm", "span": null}}
[exit 1]
```

### 7a store-info on the binary-created store (text and --json)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial store-info --store out/native.sqlite; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial store-info --store out/native.sqlite --json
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
  "logical_sha256": "a15f9e32b072eaedbb94d977237688f815875e2f302b5b9b2b87c1d47406d51c",
  "store": "out/native.sqlite",
  "file_sha256": "ffa3bc30bf06428f0f8662553f48084ec22c315ece279f95cf8a355b5588008c"
}
{"user_version": 2, "tables": ["artifacts", "g_children", "g_events", "g_intents", "g_mailboxes", "g_messages", "g_outbox", "g_provider_receipts", "g_reconciliations", "g_runs", "g_state"], "rows": {"artifacts": 1, "g_children": 0, "g_events": 3, "g_intents": 0, "g_mailboxes": 0, "g_messages": 0, "g_outbox": 1, "g_provider_receipts": 0, "g_reconciliations": 0, "g_runs": 1, "g_state": 0}, "migrations": [], "declared": {}, "status": "known", "format": "primordial-general-2", "semantics": "primordial-general-1", "logical_sha256": "a15f9e32b072eaedbb94d977237688f815875e2f302b5b9b2b87c1d47406d51c", "store": "out/native.sqlite", "file_sha256": "ffa3bc30bf06428f0f8662553f48084ec22c315ece279f95cf8a355b5588008c"}
[exit 0]
```

### 7b migrate --to meta-1 (README: backup, store_meta + store_migrations, user_version unchanged)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial migrate --store out/native.sqlite --to meta-1; ls out/ | grep native; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial store-info --store out/native.sqlite --json
```
```
{
  "status": "migrated",
  "store": "out/native.sqlite",
  "migration": "meta-1",
  "format": "primordial-general-2",
  "semantics": "primordial-general-1",
  "user_version": 2,
  "pre_logical_sha256": "a15f9e32b072eaedbb94d977237688f815875e2f302b5b9b2b87c1d47406d51c",
  "post_logical_sha256": "bed91acfccb45c1e70fdac94bc42a86c60481b4e1f2c816557de8ed1a1f3f6c4",
  "backup": "out/native.sqlite.pre-meta-1.bak",
  "backup_sha256": "913db796f400e0576c7d79281a7366e268c884789c89528f7834589bcf8fd9b3",
  "backup_status": "created",
  "migrations": [
    {
      "name": "meta-1",
      "format": "primordial-general-2",
      "pre_logical_sha256": "a15f9e32b072eaedbb94d977237688f815875e2f302b5b9b2b87c1d47406d51c",
      "backup": "out/native.sqlite.pre-meta-1.bak",
      "backup_sha256": "913db796f400e0576c7d79281a7366e268c884789c89528f7834589bcf8fd9b3",
      "tool_version": "0.1.0",
      "applied_at": "2026-10-27T06:52:11+00:00"
    }
  ]
}
native.sqlite
native.sqlite.pre-meta-1.bak
{"user_version": 2, "tables": ["artifacts", "g_children", "g_events", "g_intents", "g_mailboxes", "g_messages", "g_outbox", "g_provider_receipts", "g_reconciliations", "g_runs", "g_state", "store_meta", "store_migrations"], "rows": {"artifacts": 1, "g_children": 0, "g_events": 3, "g_intents": 0, "g_mailboxes": 0, "g_messages": 0, "g_outbox": 1, "g_provider_receipts": 0, "g_reconciliations": 0, "g_runs": 1, "g_state": 0, "store_meta": 4, "store_migrations": 1}, "migrations": [{"name": "meta-1", "format": "primordial-general-2", "pre_logical_sha256": "a15f9e32b072eaedbb94d977237688f815875e2f302b5b9b2b87c1d47406d51c", "backup": "out/native.sqlite.pre-meta-1.bak", "backup_sha256": "913db796f400e0576c7d79281a7366e268c884789c89528f7834589bcf8fd9b3", "tool_version": "0.1.0", "applied_at": "2026-10-27T06:52:11+00:00"}], "declared": {"schema": "2", "format": "primordial-general-2", "semantics": "primordial-general-1", "migrated_by": "0.1.0"}, "status": "known", "format": "primordial-general-2", "semantics": "primordial-general-1", "logical_sha256": "bed91acfccb45c1e70fdac94bc42a86c60481b4e1f2c816557de8ed1a1f3f6c4", "store": "out/native.sqlite", "file_sha256": "a09834352ab6abd5e3b7c47b8890ec3f6c0652b88330aaccfc88bad292687631"}
[exit 0]
```

### 7c repeat migrate; unknown migration (SPEC-v1: rejects before any write)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial migrate --store out/native.sqlite --to meta-1 --json; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial migrate --store out/native.sqlite --to meta-2 --json; shasum -a 256 out/native.sqlite
```
```
{"status": "unchanged", "store": "out/native.sqlite", "migration": "meta-1", "format": "primordial-general-2", "logical_sha256": "bed91acfccb45c1e70fdac94bc42a86c60481b4e1f2c816557de8ed1a1f3f6c4", "migrations": [{"name": "meta-1", "format": "primordial-general-2", "pre_logical_sha256": "a15f9e32b072eaedbb94d977237688f815875e2f302b5b9b2b87c1d47406d51c", "backup": "out/native.sqlite.pre-meta-1.bak", "backup_sha256": "913db796f400e0576c7d79281a7366e268c884789c89528f7834589bcf8fd9b3", "tool_version": "0.1.0", "applied_at": "2026-10-27T06:52:11+00:00"}]}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_MIGRATION_UNKNOWN", "message": "Unknown migration meta-2; supported: meta-1", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
a09834352ab6abd5e3b7c47b8890ec3f6c0652b88330aaccfc88bad292687631  out/native.sqlite
[exit 0]
```

### 7d both engines and trace read the migrated store
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -i ./cart-native --entry persist --input-file app/items.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app/cart.prm --entry persist --input-file app/items.json --store out/native.sqlite --run-id native-1 --allow store.read,store.write,outbox.write --json; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial trace --store out/native.sqlite --run-id native-1 | head -2
```
```
{"result":{"$opaque":"Receipt","id":"ef5e3f018f87fa0058672f3f3f527b469266e52a03e0d2d18776b176dd7607b6"},"run_id":"native-1","semantics":"primordial-general-1","status":"complete"}
{"status": "complete", "run_id": "native-1", "result": {"$opaque": "Receipt", "id": "ef5e3f018f87fa0058672f3f3f527b469266e52a03e0d2d18776b176dd7607b6"}, "semantics": "primordial-general-1"}
run native-1  store out/native.sqlite  (schema 2, primordial-general-2, mode=ro, sha256 a09834352ab6abd5…)
status: complete (value) — g_runs.result is recorded
[exit 0]
```

### 7e store-info on a nonexistent store; store-info on the reference-CLI store
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial store-info --store out/none.sqlite --json; ls out/ | grep none || echo not-created; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial store-info --store out/cart.sqlite --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "Store does not exist: out/none.sqlite", "severity": "error", "line": 0, "column": 0, "module": null, "source": null, "span": null}}
not-created
{"user_version": 2, "tables": ["artifacts", "g_children", "g_events", "g_intents", "g_mailboxes", "g_messages", "g_outbox", "g_provider_receipts", "g_reconciliations", "g_runs", "g_state"], "rows": {"artifacts": 2, "g_children": 0, "g_events": 5, "g_intents": 0, "g_mailboxes": 0, "g_messages": 0, "g_outbox": 1, "g_provider_receipts": 0, "g_reconciliations": 0, "g_runs": 2, "g_state": 0}, "migrations": [], "declared": {}, "status": "known", "format": "primordial-general-2", "semantics": "primordial-general-1", "logical_sha256": "1c451e54e67c9eff353e9ad1293ca8fd7da04c3b45bddd47722dbc3012814af1", "store": "out/cart.sqlite", "file_sha256": "19f56dbbcd9351f55c62cb88e0b257c3fbaf92018b418901f2dd84aab9eb03b1"}
[exit 0]
```

### 8a fmt --check on every shipped .prm (README: every shipped .prm passes; SPEC-v1 names collections, apps --root apps, remembrance)
```sh
$ cd /private/tmp/docs_r2/reval_r1/language && for f in examples/general/collections.prm examples/remembrance.prm examples/rejected/*.prm; do printf '%s: ' $f; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial fmt $f --check --json | head -c 60; echo; done; for f in apps/*.prm; do printf '%s: ' $f; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial fmt $f --root apps --check --json | head -c 60; echo; done; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial fmt apps/inventory.prm --check --json | head -c 80
```
```
examples/general/collections.prm: {"status": "formatted", "changed": false, "source": "module 
examples/remembrance.prm: {"status": "formatted", "changed": false, "source": "# Primo
examples/rejected/absence-is-not-evidence.prm: {"status": "error", "diagnostic": {"schema": "primordial-dia
examples/rejected/undeclared-publication.prm: {"status": "error", "diagnostic": {"schema": "primordial-dia
examples/rejected/use-after-compaction.prm: {"status": "error", "diagnostic": {"schema": "primordial-dia
apps/apputil.prm: {"status": "formatted", "changed": false, "source": "module 
apps/indexer.prm: {"status": "formatted", "changed": false, "source": "module 
apps/inventory.prm: {"status": "formatted", "changed": false, "source": "module 
apps/worker.prm: {"status": "formatted", "changed": false, "source": "module 
{"status": "formatted", "changed": false, "source": "module inventory;
import a
[exit 0]
```

### 8b SPEC-v1 syntax inventory: check, fmt --check, run
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check spec/example.prm --json && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial fmt spec/example.prm --check --json | head -c 60 && echo && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run spec/example.prm --inputs '{"input":[7]}' --json
```
```
{"status": "checked", "module": "example", "semantics": "primordial-general-1", "closure_hash": "8fd4601ff6648354fc7b1bdefc0df020ccacb58b60c2338e99b587fe7974560c", "functions": ["example::hits", "example::identity", "example::main", "utilities::noop"], "modules": ["example", "utilities"]}
{"status": "formatted", "changed": false, "source": "module 
{"status": "complete", "value": 7, "semantics": "primordial-general-1", "closure_hash": "8fd4601ff6648354fc7b1bdefc0df020ccacb58b60c2338e99b587fe7974560c"}
[exit 0]
```

### 8c README collections walkthrough (6; true -> E_INPUT_TYPE)
```sh
$ cd /private/tmp/docs_r2/reval_r1/language/.. && export PYTHONPATH=language && cd /private/tmp/docs_r2/reval_r1/language/.. && ls language >/dev/null && cd /private/tmp/docs_r2/reval_r1 && PYTHONPATH=language ~/.local/bin/python3.11 -m primordial check language/examples/general/collections.prm --json && PYTHONPATH=language ~/.local/bin/python3.11 -m primordial run language/examples/general/collections.prm --inputs '{"input":[1,2,3]}' --json; PYTHONPATH=language ~/.local/bin/python3.11 -m primordial run language/examples/general/collections.prm --inputs '{"input":[1,true,3]}' --json
```
```
{"status": "checked", "module": "collections", "semantics": "primordial-general-1", "closure_hash": "0f5c08ec7c5257ca34b25c40fab25f7c5993e30f9cd532edc54df6a38b0538db", "functions": ["collections::identity", "collections::main", "collections::total"], "modules": ["collections"]}
{"status": "complete", "value": 6, "semantics": "primordial-general-1", "closure_hash": "0f5c08ec7c5257ca34b25c40fab25f7c5993e30f9cd532edc54df6a38b0538db"}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_INPUT_TYPE", "message": "Runtime value does not match I64", "severity": "error", "line": 18, "column": 1, "module": "collections", "source": "language/examples/general/collections.prm", "span": {"start": {"line": 18, "column": 1, "offset": 285}, "end": {"line": 18, "column": 5, "offset": 289}}}}
[exit 1]
```

### 8d README v0.1 remembrance walkthrough (check, run x3, replay, inspect)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && export PYTHONPATH=language && PY=~/.local/bin/python3.11 && $PY -m primordial check language/examples/remembrance.prm --json && mkdir -p language/out && for i in 1 2 3 4; do $PY -m primordial run language/examples/remembrance.prm --store language/out/remembrance.sqlite --run-id remembrance --allow store.read,store.write,model.call,outbox.write --json | head -c 160; echo; done; $PY -m primordial inspect --store language/out/remembrance.sqlite --run-id remembrance --json | head -c 300
```
```
{"status": "checked", "task": "remembrance", "version": "0.1.0", "effects": ["model.call", "outbox.write", "store.read", "store.write"], "steps": 8, "source_hash": "a9562456f9aa60d3e57f07347629c6fb6f47f65e99a5a100d68f8a44736e85f7"}
{"status": "paused", "run_id": "remembrance", "completed_steps": 4, "total_steps": 8, "result": null}

{"status": "paused", "run_id": "remembrance", "completed_steps": 7, "total_steps": 8, "result": null}

{"status": "complete", "run_id": "remembrance", "completed_steps": 8, "total_steps": 8, "result": {"type": "Receipt", "data": {"artifact": "sha256:c226a9d800380
{"status": "complete", "run_id": "remembrance", "completed_steps": 8, "total_steps": 8, "result": {"data": {"artifact": "sha256:c226a9d800380c0af48956637a3e3040
{"run": {"id": "remembrance", "source_hash": "a9562456f9aa60d3e57f07347629c6fb6f47f65e99a5a100d68f8a44736e85f7", "version": "0.1.0", "adapter": "extractive-stub-v1"}, "steps": [{"step": 0, "result": {"data": "sha256:593c4def3eed5b7f71b15bdece25c6bc4892529c908d5eccd2e875597d3e981a", "type": "Artifact
[exit 0]
```

### 8e README v0.1 IR: compile, verify, rustc checker
```sh
$ cd /private/tmp/docs_r2/reval_r1 && export PYTHONPATH=language && PY=~/.local/bin/python3.11 && $PY -m primordial compile language/examples/remembrance.prm --output language/out/remembrance.pir --json && $PY -m primordial verify language/out/remembrance.pir --json && rustc --edition=2021 -D warnings -O language/native/checker.rs -o language/out/primordial-check && language/out/primordial-check language/out/remembrance.pir; echo rc=$?; $PY -m primordial compile language/examples/remembrance.prm --output language/out/remembrance.pir --json
```
```
{"status": "compiled", "task": "remembrance", "version": "0.1.0", "effects": ["model.call", "outbox.write", "store.read", "store.write"], "steps": 8, "source_hash": "a9562456f9aa60d3e57f07347629c6fb6f47f65e99a5a100d68f8a44736e85f7", "output": "language/out/remembrance.pir", "ir_bytes": 170}
{"status": "verified", "ir_version": 1, "steps": 8, "effects": ["store.read", "store.write", "model.call", "outbox.write"]}
{"status":"verified","ir_version":1,"steps":8}
rc=0
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "[Errno 17] File exists: 'language/out/remembrance.pir'", "severity": "error", "line": 0, "column": 0, "module": null, "source": "language/examples/remembrance.prm", "span": null}}
[exit 1]
```

### 8f README rejected examples (exit 1 each)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && export PYTHONPATH=language && PY=~/.local/bin/python3.11 && for f in absence-is-not-evidence use-after-compaction undeclared-publication; do $PY -m primordial check language/examples/rejected/$f.prm --json | head -c 200; echo " rc=$?"; done
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_TYPE", "message": "Expected Artifact<Text>, received Knowledge<Text>", "severity": "error", "line": 3, "column": 23,  rc=0
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONSUMED", "message": "'evidence' was consumed by compact", "severity": "error", "line": 4, "column": 25, "module": n rc=0
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_EFFECT_MISSING", "message": "Declare effects: outbox.write, store.read", "severity": "error", "line": 3, "column": 17 rc=0
[exit 0]
```

### 8a' fmt --check on the shipped rejected examples (README: every shipped .prm passes fmt --check)
```sh
$ cd /private/tmp/docs_r2/reval_r1/language && for f in examples/rejected/*.prm; do env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial fmt $f --check --json | python3.11 -c 'import json,sys; d=json.load(sys.stdin); print(d["status"], d.get("diagnostic",{}).get("code"), d.get("diagnostic",{}).get("message"))'; done
```
```
error E_TYPE Expected Artifact<Text>, received Knowledge<Text>
error E_EFFECT_MISSING Declare effects: outbox.write, store.read
error E_CONSUMED 'evidence' was consumed by compact
[exit 0]
```

### 8f' rejected examples exit statuses
```sh
$ cd /private/tmp/docs_r2/reval_r1 && export PYTHONPATH=language && for f in absence-is-not-evidence use-after-compaction undeclared-publication; do ~/.local/bin/python3.11 -m primordial check language/examples/rejected/$f.prm --json >/dev/null; echo "$f rc=$?"; done
```
```
absence-is-not-evidence rc=1
use-after-compaction rc=1
undeclared-publication rc=1
[exit 0]
```

### 8h store directory missing (README: E_HOST_IO)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app/cart.prm --entry persist --input-file app/items.json --store nodir/x.sqlite --run-id n-1 --allow store.read,store.write,outbox.write --lock app/primordial.lock --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "[Errno 2] No such file or directory: 'nodir/x.sqlite'", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/cart.prm", "span": null}}
[exit 1]
```

### 8i grants: --allow with --capabilities (E_CONFIG); unknown effect (E_GRANT_UNKNOWN); wrong resource (E_PERMISSION on default)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && echo '{"grants": {"store.read": ["default"], "store.write": ["default"], "outbox.write": ["default"]}}' > caps-ok.json && echo '{"grants": {"store.read": ["default"], "store.wrte": ["default"]}}' > caps-bad.json && echo '{"grants": {"store.read": ["other"], "store.write": ["other"], "outbox.write": ["other"]}}' > caps-other.json && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app/cart.prm --entry persist --input-file app/items.json --store out/caps.sqlite --run-id c-1 --allow store.read --capabilities caps-ok.json --lock app/primordial.lock --json; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app/cart.prm --entry persist --input-file app/items.json --store out/caps.sqlite --run-id c-1 --capabilities caps-bad.json --lock app/primordial.lock --json; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app/cart.prm --entry persist --input-file app/items.json --store out/caps.sqlite --run-id c-1 --capabilities caps-other.json --lock app/primordial.lock --json; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run app/cart.prm --entry persist --input-file app/items.json --store out/caps.sqlite --run-id c-1 --capabilities caps-ok.json --lock app/primordial.lock --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONFIG", "message": "Use either scoped capabilities or --allow, not both", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/cart.prm", "span": null}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_GRANT_UNKNOWN", "message": "Unknown effect: store.wrte", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/cart.prm", "span": null}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PERMISSION", "message": "Host did not grant store.write on default", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/cart.prm", "span": null}}
{"status": "paused", "run_id": "c-1", "result": null, "semantics": "primordial-general-1"}
[exit 0]
```

### 8j compile onto an existing output (README: E_HOST_IO Native output already exists)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial compile app/cart.prm --output cart-native --json
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "Native output already exists", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/cart.prm", "span": null}}
[exit 1]
```

### 8s store-info on the v0.1 store
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial store-info --store language/out/remembrance.sqlite --json
```
```
{"user_version": 1, "tables": ["artifacts", "effects", "outbox", "runs", "steps"], "rows": {"artifacts": 2, "effects": 1, "outbox": 1, "runs": 1, "steps": 8}, "migrations": [], "declared": {}, "status": "known", "format": "primordial-core-1", "semantics": "0.1.0", "logical_sha256": "7b13c31e4c8b3e1514cc62afcb6556b8b9d56a9a9616b284e5887d7955eb9797", "store": "language/out/remembrance.sqlite", "file_sha256": "edaa6a24bd5037f20ac244811e52c2ea1c3b08e77de736708374e05635ed0590"}
[exit 0]
```

### 8u binary --timing (README: one JSON line of CPU/wall time on stderr)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -i ./cart-native --input-file app/items.json --timing 2>timing.err; echo '--- stderr:'; cat timing.err
```
```
{"closure_hash":"dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0","semantics":"primordial-general-1","status":"complete","value":"449 EUR"}
--- stderr:
{"timing":{"kernel_cpu_seconds":0.00003199999999999991,"kernel_wall_seconds":0.000032292,"schema":"primordial-timing-1","startup_cpu_seconds":0.004414}}
[exit 0]
```

### 8y corrupted lockfile (SPEC-v1: E_LOCK_INVALID, both engines)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && sed 's/"bytes":887/"bytes":888/' app/primordial.lock > bad.lock && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check app/cart.prm --lock bad.lock --json; env -i ./cart-native --entry persist --input-file app/items.json --store out/bad.sqlite --run-id b-1 --allow store.read,store.write,outbox.write --lock bad.lock; ls out | grep bad || echo no-bad-store
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LOCK_INVALID", "message": "Lockfile hash does not match its content", "severity": "error", "line": 0, "column": 0, "module": null, "source": "app/cart.prm", "span": null}}
{"diagnostic":{"code":"E_LOCK_INVALID","column":0,"line":0,"message":"Lockfile hash does not match its content","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
no-bad-store
[exit 0]
```

### 8k compile with --lock, --no-notices and --emit-ir; verify the IR; compare binaries (README: the binary is the same)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial compile app/cart.prm --output cart-native2 --lock app/primordial.lock --no-notices --emit-ir out/cart.ir --json && ls -d cart-native2* && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial verify out/cart.ir --json && cmp cart-native cart-native2 && echo identical
```
```
{"status": "compiled", "output": "cart-native2", "format": "primordial-ir-1", "closure_hash": "dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0", "semantics": "primordial-general-1", "backend": "rust-aot-erased-1", "binary_sha256": "fb1c5121fc025c7c46d96775dae54ee19846f0e06c43d16e9fd79a08bd211e4b", "ir_sha256": "084088787b1063e053edd21187441c909fe53f2568a800fc279824a5ad126146", "generated_source_sha256": "e0e959b7d18e85804707e9c5b5f391a6acba6ab9b1f258dca69b73be9fa9ee74", "runtime_sources_sha256": "5625338b43ab2d5201207fad1b3a425ca88d2d80019bc174804afa03425c8cb9", "path_remap": {"/private/tmp/docs_r2/reval_r1/venv/lib/python3.11/site-packages/primordial/native_src": "/primordial-build/native_src", "/private/tmp/primordial-native-readiness/target/program-build": "/primordial-build/program", "~/.cargo/registry/src": "/primordial-build/registry"}, "rustflags_channel": "CARGO_ENCODED_RUSTFLAGS", "cleared_environment": [], "release_profile": {"opt-level": 3, "debug": 0, "split-debuginfo": "off", "strip": "debuginfo", "debug-assertions": false, "overflow-checks": false, "lto": false, "panic": "unwind", "incremental": false, "codegen-units": 16, "rpath": false}, "notices": null, "toolchain": "rustc 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew)"}
cart-native2
{"closure_hash": "dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0", "format": "primordial-ir-1", "functions": ["cart::main", "cart::persist", "cart::total", "cart::value", "pricing::add", "pricing::show"], "semantics": "primordial-general-1", "status": "verified"}
identical
[exit 0]
```

### 8l SPEC-v1 syntax claims: trailing comma, leading zero, Missing shadows builtin, glued >= kept by fmt
```sh
$ cd /private/tmp/docs_r2/reval_r1/probes && for f in trailing leadzero shadow; do env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check $f.prm --json | head -c 230; echo; done; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check glued.prm --json | head -c 120; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial fmt glued.prm --check --json | head -c 60; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial fmt glued.prm | grep List
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PARSE", "message": "Expected identifier", "severity": "error", "line": 3, "column": 31, "module": "trailing", "source": "/private/tmp/docs_r2/reval
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PARSE", "message": "Integer literal has a leading zero", "severity": "error", "line": 4, "column": 14, "module": "leadzero", "source": "/private/tm
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_DUPLICATE", "message": "Binding/declaration shadows builtin Missing", "severity": "error", "line": 3, "column": 1, "module": "shadow", "source": "/
{"status": "checked", "module": "glued", "semantics": "primordial-general-1", "closure_hash": "f763a8d5526e3373d49108eec
{"status": "formatted", "changed": false, "source": "module 
  let xs: List<I64>= [];
  let ys: List<I64> = [1, 2];
[exit 0]
```

### 8m recursion bound (SPEC-v1: count(255) completes, count(256) is E_RECURSION; --depth-limit 1..256 else E_BUDGET)
```sh
$ cd /private/tmp/docs_r2/reval_r1/probes && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run recur.prm --inputs '{"n":255}' --json; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run recur.prm --inputs '{"n":256}' --json | head -c 200; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run recur.prm --inputs '{"n":5}' --depth-limit 0 --json | head -c 200; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run recur.prm --inputs '{"n":5}' --depth-limit 3 --json | head -c 200
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PARSE", "message": "Expected 'return', found 'if'", "severity": "error", "line": 4, "column": 3, "module": "recur", "source": "/private/tmp/docs_r2/reval_r1/probes/recur.prm", "span": {"start": {"line": 4, "column": 3, "offset": 43}, "end": {"line": 4, "column": 5, "offset": 45}}}}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PARSE", "message": "Expected 'return', found 'if'", "severity": "error", "line": 4, "column": 3, "module": "recur", "
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PARSE", "message": "Expected 'return', found 'if'", "severity": "error", "line": 4, "column": 3, "module": "recur", "
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PARSE", "message": "Expected 'return', found 'if'", "severity": "error", "line": 4, "column": 3, "module": "recur", "
[exit 0]
```

### 8n builtins: text_split empty sep (E_ARGUMENT), parse_i64(-0)=0, list_get OOB Err, xs[i] E_BOUNDS
```sh
$ cd /private/tmp/docs_r2/reval_r1/probes && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run builtins.prm --inputs '{"sep":",","idx":1}' --json; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run builtins.prm --inputs '{"sep":",","idx":7}' --json; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run builtins.prm --inputs '{"sep":"","idx":1}' --json | head -c 220; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run builtins.prm --entry index --inputs '{"idx":7}' --json | head -c 220
```
```
{"status": "complete", "value": 1, "semantics": "primordial-general-1", "closure_hash": "a5bd5e3eb771f80999690594a971fe2525c6b4111cf4c6b36f22b9d5edb8e940"}
{"status": "complete", "value": 24, "semantics": "primordial-general-1", "closure_hash": "a5bd5e3eb771f80999690594a971fe2525c6b4111cf4c6b36f22b9d5edb8e940"}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_ARGUMENT", "message": "text_split separator cannot be empty", "severity": "error", "line": 4, "column": 27, "module": "builtins", "source
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_BOUNDS", "message": "List index out of bounds", "severity": "error", "line": 19, "column": 10, "module": "builtins", "source": "builtins.
[exit 0]
```

### 8p opaque handle in input (SPEC-v1: E_INPUT_OPAQUE)
```sh
$ cd /private/tmp/docs_r2/reval_r1/probes && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run opaque.prm --inputs '{"a":{"$opaque":"Artifact<Text>","id":"sha256:ff03e3f68cd30cad556b9960478abb857972ddc82426bd8fbf209943375f4a4d"}}' --json | head -c 250
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_INPUT_OPAQUE", "message": "Opaque handles cannot be supplied as program inputs", "severity": "error", "line": 3, "column": 1, "module": "opaque", "source": "opaque.prm
[exit 0]
```

### 8z --input-file over 16 MiB (SPEC-v1: E_LIMIT Host input file exceeds 16 MiB; exactly 16 MiB read)
```sh
$ cd /private/tmp/docs_r2/reval_r1/probes && python3.11 -c "
import json
body=json.dumps({'items':[]})
for name,size in (('big-exact.json',16*1048576),('big-over.json',16*1048576+1)):
    pad=' '*(size-len(body))
    open(name,'w').write(body+pad)
" && ls -l big-*.json | awk '{print $5, $9}' && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run ../app/cart.prm --input-file big-exact.json --json; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run ../app/cart.prm --input-file big-over.json --json; env -i ../cart-native --input-file big-exact.json; env -i ../cart-native --input-file big-over.json
```
```
16777216 big-exact.json
16777217 big-over.json
{"status": "complete", "value": "0 EUR", "semantics": "primordial-general-1", "closure_hash": "dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0"}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_LIMIT", "message": "Host input file exceeds 16 MiB", "severity": "error", "line": 0, "column": 0, "module": null, "source": "../app/cart.prm", "span": null}}
{"closure_hash":"dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0","semantics":"primordial-general-1","status":"complete","value":"0 EUR"}
{"diagnostic":{"code":"E_LIMIT","column":0,"line":0,"message":"Host input file exceeds 16 MiB","module":null,"schema":"primordial-diagnostic-1","severity":"error","source":null,"span":null},"status":"error"}
[exit 1]
```

### 8m' if is an expression: 'return if ... ;' form; recursion bound 255/256; --depth-limit 0 and 3
```sh
$ cd /private/tmp/docs_r2/reval_r1/probes && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check recur2.prm --json | head -c 100; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial fmt recur2.prm --check --json | head -c 60; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run recur2.prm --inputs '{"n":255}' --json; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run recur2.prm --inputs '{"n":256}' --json | head -c 220; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run recur2.prm --inputs '{"n":5}' --depth-limit 0 --json | head -c 220; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run recur2.prm --inputs '{"n":5}' --depth-limit 3 --json | head -c 220; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run recur2.prm --inputs '{"n":2}' --depth-limit 3 --json
```
```
{"status": "checked", "module": "recur2", "semantics": "primordial-general-1", "closure_hash": "c5aa
{"status": "formatted", "changed": false, "source": "module 
{"status": "complete", "value": 0, "semantics": "primordial-general-1", "closure_hash": "c5aa943ede20856b3781cb374cd59d5792a0f81411b38811cae7ba48e64bdcdd"}
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_RECURSION", "message": "Function recursion limit exceeded", "severity": "error", "line": 3, "column": 1, "module": "recur2", "source": "r
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_BUDGET", "message": "Positive fuel and depth1..256 required", "severity": "error", "line": 0, "column": 0, "module": null, "source": "rec
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_RECURSION", "message": "Function recursion limit exceeded", "severity": "error", "line": 3, "column": 1, "module": "recur2", "source": "r
{"status": "complete", "value": 0, "semantics": "primordial-general-1", "closure_hash": "c5aa943ede20856b3781cb374cd59d5792a0f81411b38811cae7ba48e64bdcdd"}
[exit 0]
```

### 8m'' statement-level if (natural reading of SPEC-v1) is E_PARSE
```sh
$ cd /private/tmp/docs_r2/reval_r1/probes && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial check recur.prm
```
```
E_PARSE at 4:3: Expected 'return', found 'if'
[exit 1]
```

### 8w sdist contents (README: examples, apps, specs in sdist; design/ repository only; proofs/examples 'shipped'?)
```sh
$ cd /private/tmp/docs_r2/reval_r1/language && PATH=$HOME/.local/bin:$PATH python3.11 -c "from setuptools import build_meta; print(build_meta.build_sdist('dist'))" 2>/dev/null | tail -1 && tar tzf dist/primordial_language-0.1.0.tar.gz | grep -E 'README|SPEC|apps/|examples/' | sed 's#^[^/]*/##' | sort | head -30; echo design: $(tar tzf dist/primordial_language-0.1.0.tar.gz | grep -c 'design/'); echo proofs: $(tar tzf dist/primordial_language-0.1.0.tar.gz | grep -c 'proofs/'); echo wheel-proofs: $(unzip -l dist/primordial_language-0.1.0-py3-none-any.whl | grep -c 'proofs/'); echo wheel-notices-dirs: $(unzip -l dist/primordial_language-0.1.0-py3-none-any.whl | grep -c notice_resources)
```
```
primordial_language-0.1.0.tar.gz
README.md
SPEC-v1.md
SPEC.md
apps/
apps/README.md
apps/apputil.prm
apps/benchmark-smoke.json
apps/fixtures/
apps/fixtures/capabilities.json
apps/fixtures/enqueue.json
apps/fixtures/index.json
apps/fixtures/inventory-add.json
apps/fixtures/inventory-read.json
apps/fixtures/inventory-reserve.json
apps/fixtures/worker.json
apps/indexer.prm
apps/inventory.prm
apps/worker.prm
examples/
examples/general/
examples/general/collections.prm
examples/rejected/
examples/rejected/absence-is-not-evidence.prm
examples/rejected/undeclared-publication.prm
examples/rejected/use-after-compaction.prm
examples/remembrance.prm
design: 0
proofs: 0
wheel-proofs: 0
wheel-notices-dirs: 10
[exit 0]
```

### 8q notices --output DIR (README/NOTICE)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial notices --output out/notices-bundle --json | head -c 400; echo; ls out/notices-bundle | head -5
```
```
{"status": "complete", "output": "out/notices-bundle", "target": "aarch64-apple-darwin", "packages": 116, "unresolved": [], "caveats": [{"package": "rust-std", "caveat": "Repository COPYRIGHT and license texts at the matching tag; not the generated per-component COPYRIGHT-library.html inventory, which the Homebrew sysroot does not ship and which was not obtained."}, {"package": "system-configurati
LICENSE
NOTICE
THIRD-PARTY-NOTICES.md
ahash-0.8.12
base64-0.21.7
[exit 0]
```

### 8t' binary accepts --fuel and --depth-limit; CLI trace --show-receipts; indexer --fuel 5000000
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -i ./cart-native --input-file app/items.json --fuel 100000 --depth-limit 10; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial trace --store out/cart.sqlite --run-id cart-1 --show-receipts | grep -c receipts; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial run language/apps/indexer.prm --input-file language/apps/fixtures/index.json --fuel 5000000 --json | head -c 80
```
```
{"closure_hash":"dac8231716c0974bf38c93652afadf7e98c6df2aa3fc28435f14d46765ff55f0","semantics":"primordial-general-1","status":"complete","value":"449 EUR"}
1
{"status": "complete", "value": {"$type": "Outcome<indexer::Index>", "tag": "Ok"
[exit 0]
```

### 8v CONTRIBUTING references exist in a checkout
```sh
$ cd /private/tmp/docs_r2/reval_r1/language && ls tests/test_spdx_headers.py tools/spdx_headers.py tests/test_distribution.py tests/test_contracts.py tests/test_editor.py proofs/examples/inventory-reserve.json design/editor/diagnostic-codes.json AGENTS.md LICENSE-PROPOSAL.md
```
```
AGENTS.md
LICENSE-PROPOSAL.md
design/editor/diagnostic-codes.json
proofs/examples/inventory-reserve.json
tests/test_contracts.py
tests/test_distribution.py
tests/test_editor.py
tests/test_spdx_headers.py
tools/spdx_headers.py
[exit 0]
```

### 8x apps/README: version entries and E_MAILBOX_EMPTY at mailbox version 2
```sh
$ cd /private/tmp/docs_r2/reval_r1/appsrun && export PATH=$HOME/.local/bin:$PATH PYTHONPATH=language && python3.11 -m primordial run language/apps/inventory.prm --entry version --inputs '{"key":"warehouse"}' --store language/out/inventory.sqlite --run-id ver-1 --capabilities language/apps/fixtures/capabilities.json --lock language/out/inventory.lock --json; python3.11 -m primordial run language/apps/worker.prm --entry version --inputs '{"queue":"jobs"}' --store language/out/worker.sqlite --run-id qver-1 --capabilities language/apps/fixtures/capabilities.json --lock language/out/worker.lock --json; sed 's/"expected": *[0-9]*/"expected": 2/' language/apps/fixtures/worker.json > worker2.json; cat worker2.json; python3.11 -m primordial run language/apps/worker.prm --input-file worker2.json --store language/out/worker.sqlite --run-id worker-2 --capabilities language/apps/fixtures/capabilities.json --lock language/out/worker.lock --json
```
```
{"status": "complete", "run_id": "ver-1", "result": 2, "semantics": "primordial-general-1"}
{"status": "complete", "run_id": "qver-1", "result": 2, "semantics": "primordial-general-1"}
{
  "queue": "jobs",
  "expected": 2
}
{"status": "complete", "run_id": "worker-2", "result": {"$type": "Outcome<worker::WorkReceipt>", "tag": "Err", "values": ["E_MAILBOX_EMPTY"]}, "semantics": "primordial-general-1"}
[exit 0]
```

### 8c' README contract paragraph: init-authority, approve (no --lean -> E_PROOF_TOOL), approve --lean, check, E_CONTRACT_APPROVAL after edit, prove
```sh
$ cd /private/tmp/docs_r2/reval_r1 && rm -rf ctr && mkdir -p ctr/authority && cp -r /private/tmp/docs_r2/reval_r1/language/apps ctr/apps && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial contract init-authority --authority-dir ctr/authority --json | head -c 200; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial contract approve ctr/apps/inventory.prm --root ctr/apps --spec /private/tmp/docs_r2/reval_r1/language/proofs/examples/inventory-reserve.json --authority-dir ctr/authority --approval-name reserve --json | head -c 300; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial contract approve ctr/apps/inventory.prm --root ctr/apps --spec /private/tmp/docs_r2/reval_r1/language/proofs/examples/inventory-reserve.json --authority-dir ctr/authority --approval-name reserve --lean /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean --json | head -c 400; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial contract check ctr/apps/inventory.prm --root ctr/apps --spec /private/tmp/docs_r2/reval_r1/language/proofs/examples/inventory-reserve.json --authority-dir ctr/authority --approval-name reserve --lean /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean --inputs "$(cat /private/tmp/docs_r2/reval_r1/language/apps/fixtures/inventory-reserve.json)" --json | head -c 400; echo; echo '# edit' >> ctr/apps/inventory.prm; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial contract check ctr/apps/inventory.prm --root ctr/apps --spec /private/tmp/docs_r2/reval_r1/language/proofs/examples/inventory-reserve.json --authority-dir ctr/authority --approval-name reserve --lean /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean --inputs "$(cat /private/tmp/docs_r2/reval_r1/language/apps/fixtures/inventory-reserve.json)" --json | head -c 300; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial contract prove /private/tmp/docs_r2/reval_r1/language/apps/inventory.prm --root /private/tmp/docs_r2/reval_r1/language/apps --spec /private/tmp/docs_r2/reval_r1/language/proofs/examples/inventory-reserve.json --lean /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean --json | head -c 500
```
```
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_HOST_IO", "message": "[Errno 17] File exists: 'ctr/authority'", "severity": "error", "line": 0, "column": 0, "module"
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONTRACT_AUTHORITY", "message": "Authority directory must be private (0700)", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}

{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONTRACT_AUTHORITY", "message": "Authority directory must be private (0700)", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}

{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONTRACT_AUTHORITY", "message": "Authority directory must be private (0700)", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}

{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONTRACT_AUTHORITY", "message": "Authority directory must be private (0700)", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}

{"toolchain": "Lean (version 4.35.0, arm64-apple-darwin24.6.0, commit eb6cafb7290e8bd5f2937522d8d804f58f02bafc, Release)", "lean_sha256": "d1d9c26a539f54fe839d2aa7760bf1ac1dd76a30b26e2c9684bebf2900038fcf", "proof_sha256": "98c6c71cf67dff98f2b4fda501c520c965b7fad6ec930e76a0b49e9e4365e331", "cases": 35, "axiom_output": "'PrimordialContract.obligation_1' depends on axioms: [propext]
'PrimordialContract.obligation_2' depends on axioms: [propext]
'PrimordialContract.obligation_3' depends on axioms:
[exit 0]
```

### 8c'' contract workflow, authority dir created by init-authority (my earlier mkdir caused E_HOST_IO/E_CONTRACT_AUTHORITY)
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial contract init-authority --authority-dir ctr/authority --json | head -c 250; echo; ls -ld ctr/authority; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial contract approve ctr/apps/inventory.prm --root ctr/apps --spec /private/tmp/docs_r2/reval_r1/language/proofs/examples/inventory-reserve.json --authority-dir ctr/authority --approval-name reserve --json | head -c 300; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial contract approve ctr/apps/inventory.prm --root ctr/apps --spec /private/tmp/docs_r2/reval_r1/language/proofs/examples/inventory-reserve.json --authority-dir ctr/authority --approval-name reserve --lean /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean --json | head -c 400; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial contract check ctr/apps/inventory.prm --root ctr/apps --spec /private/tmp/docs_r2/reval_r1/language/proofs/examples/inventory-reserve.json --authority-dir ctr/authority --approval-name reserve --lean /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean --inputs "$(cat /private/tmp/docs_r2/reval_r1/language/apps/fixtures/inventory-reserve.json)" --json | head -c 500; echo; echo '# edit' >> ctr/apps/inventory.prm; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial contract check ctr/apps/inventory.prm --root ctr/apps --spec /private/tmp/docs_r2/reval_r1/language/proofs/examples/inventory-reserve.json --authority-dir ctr/authority --approval-name reserve --lean /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean --inputs "$(cat /private/tmp/docs_r2/reval_r1/language/apps/fixtures/inventory-reserve.json)" --json | head -c 300
```
```
{"status": "authority_created", "directory": "/private/tmp/docs_r2/reval_r1/ctr/authority"}

drwx------@ 3 joona  wheel  96 Oct 27 08:55 ctr/authority
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_PROOF_TOOL", "message": "Proof-bearing approval requires explicit pinned Lean path", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}

{"status": "approved", "approval": "/private/tmp/docs_r2/reval_r1/ctr/authority/reserve.json", "binding": {"schema": "primordial-contract-approval-1", "semantics": "primordial-general-1", "program_hash": "cd7de5532921c04e3431d33cfff7c1243b99d1883dc80dc31d3221457e6287af", "spec_hash": "060ef750c909d534503b507d0e9edf29d701c04495beedc93dea82ec1de6bc77", "verifier_hash": "a99288eaae823f01ef17f5bd34384
{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONTRACT_SCHEMA", "message": "Unexpected or missing contract fields", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}

{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONTRACT_APPROVAL", "message": "Approval does not match current program_hash", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}
[exit 0]
```

### 8c''' contract check with the entry's own inputs (stock, amount): contract_checked, E_REFINEMENT; then E_CONTRACT_APPROVAL after edit
```sh
$ cd /private/tmp/docs_r2/reval_r1 && env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial contract check ctr/apps/inventory.prm --root ctr/apps --spec /private/tmp/docs_r2/reval_r1/language/proofs/examples/inventory-reserve.json --authority-dir ctr/authority --approval-name reserve --lean /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean --inputs '{"stock":12,"amount":5}' --json | head -c 400; echo; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial contract check ctr/apps/inventory.prm --root ctr/apps --spec /private/tmp/docs_r2/reval_r1/language/proofs/examples/inventory-reserve.json --authority-dir ctr/authority --approval-name reserve --lean /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean --inputs '{"stock":-1,"amount":5}' --json | head -c 300; echo; echo '# edit' >> ctr/apps/inventory.prm; env -u PYTHONPATH /private/tmp/docs_r2/reval_r1/venv/bin/primordial contract check ctr/apps/inventory.prm --root ctr/apps --spec /private/tmp/docs_r2/reval_r1/language/proofs/examples/inventory-reserve.json --authority-dir ctr/authority --approval-name reserve --lean /private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean --inputs '{"stock":12,"amount":5}' --json | head -c 300
```
```
{"status": "contract_checked", "value": {"$type": "Outcome<I64>", "tag": "Ok", "values": [7]}, "program_hash": "cd7de5532921c04e3431d33cfff7c1243b99d1883dc80dc31d3221457e6287af", "spec_hash": "060ef750c909d534503b507d0e9edf29d701c04495beedc93dea82ec1de6bc77", "proof_applies_to_input": false, "proof_scope": "exact finite input product only"}

{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_REFINEMENT", "message": "Input violates refinement: stock", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}

{"status": "error", "diagnostic": {"schema": "primordial-diagnostic-1", "code": "E_CONTRACT_APPROVAL", "message": "Approval does not match current program_hash", "severity": "error", "line": 0, "column": 0, "module": null, "source": "ctr/apps/inventory.prm", "span": null}}
[exit 0]
```
