# Distribution readiness investigation

Observed 2026-10-26. Preparation only: no package built/installed, product edited,
license selected, or release published. Scope: VAL-F-PACKAGE, LOCK, REPRO,
MIGRATION, DOCS and LICENSE. Their native/runtime prerequisites still apply.

## Boundary and ownership

Use `language/` as the build project root; do not convert the repository root into
a distribution. Its existing `setup.cfg` configures mutmut for older `tools/`
research and contains no package metadata. There is currently no pyproject,
setup.py, MANIFEST.in or discovered license file. `primordial.VERSION` is `0.1.0`.

The F implementation worker should own new `language/pyproject.toml`, explicit
sdist inclusion rules, package/lock/migration CLI modules and integration tests,
and public installation documentation. Coordinate changes to `__main__.py` with
the native owner. This investigation owns only this readiness note.

Wheel allowlist: `primordial` and `primordial.general`, plus explicitly declared
runtime resources. Console entry point: `primordial = primordial.__main__:main`.
Set Python floor 3.11 consistently with current docs; runtime currently uses the
standard library. If the native compiler needs templates/runtime Rust sources,
the native and packaging owners must place them in an installed package resource
namespace, load them with `importlib.resources`, and exercise that installed path.
`language/native/checker.rs` alone is a legacy checker, not the future backend.

Sdist allowlist: package code/resources, manifest/build configuration, public
language specs/readme, apps/examples and their small fixtures, relevant tests,
and native source/lock/build inputs actually required. Include approved notices
only after owner decision. Explicitly exclude GPD/, root tools/, data/, docs/,
experiments/, integration_samples/, .git/, orchestration state, caches, target/,
out/, validation stores/logs and generated binaries. No broad repository discovery.
Inspect both archive member lists; reject symlinks or members escaping the root.
A pure wheel containing compiler sources can remain platform independent; bundling
a compiled executable would require honest platform tags and another build path.

## Available local prerequisites

- Python 3.11.15: `/Users/darkfire/.local/bin/python3.11`; pip 26.0.1 and
  setuptools 80.9.0 installed. `setuptools.build_meta`, `command/bdist_wheel.py`
  and vendored wheel support exist. Standalone `build`, `wheel`, hatchling and
  flit_core distributions are absent. Backend calls can avoid new dependencies.
- Default Python is 3.15.0 with pip 26.2.1, venv and ensurepip, but no setuptools.
  Use 3.11 for the first pinned build; test 3.15 as a separate supported runtime.
- Pip's usual cache is unavailable; no cached wheelhouse was found. Do not make
  an offline build rely on pip resolving an isolated backend from that cache.
- rustc 1.93.1, LLVM 21.1.8, host aarch64-apple-darwin; Xcode clang is installed.
  Native readiness smoke has a 35-package lock and an 81 MiB target directory at
  `/private/tmp/primordial-native-readiness`. Cached sources include serde_json
  1.0.150, rusqlite 0.32.1, sha2 0.10.9, libsqlite3-sys 0.30.1. Cache presence is
  not proof that a future complete backend builds offline; use its exact lock.
- Available filesystem space at inspection: 2,289,664,000 bytes (~2.13 GiB).
  Code is small: primordial/ 948 KiB including caches; apps 60 KiB; native 8 KiB.

## Build procedure to implement and then execute

Suggested backend pin in the future pyproject: `setuptools==80.9.0`,
`build-backend = "setuptools.build_meta"`. No new runtime dependency is needed
for packaging. Distribution name/version require explicit project metadata;
a local name does not imply a public registry name is available. Keep release
version distinct from stored semantics identifiers.

After the worker creates and freezes that manifest, stage allowlisted inputs in
two fresh roots under `/private/tmp/primordial-dist-check/`, named `a/src` and
`b/src`. Hash all inputs and compiler/backend identities. Do not copy the whole
checkout or any toolchain/cache. From each staged `src`, use the pinned interpreter:

```sh
PYTHONHASHSEED=0 SOURCE_DATE_EPOCH=1792972800 python3.11 - <<'PY'
from pathlib import Path
from setuptools import build_meta
Path('../dist').mkdir(exist_ok=True)
print(build_meta.build_wheel('../dist'))
print(build_meta.build_sdist('../dist'))
PY
```

The epoch is a fixed experimental value, not a claim about a release timestamp;
freeze the chosen value in the build receipt. Build directly from backend hooks
only in the disposable stage: they generate egg-info/build files. Production
instructions can use a normal frontend once its dependencies are provisioned.

**Sdist reproducibility requires additional implementation.** Inspected
setuptools 80.9.0 `_distutils/archive_util.py:make_tarball` uses
`tarfile.open(..., 'w|gz')` and filesystem owner/times without consulting
SOURCE_DATE_EPOCH. Do not claim identical sdists from the variable alone. A
documented deterministic archive step must sort entries, normalize uid/gid,
uname/gname, modes and timestamps, and set gzip mtime and filename explicitly.
Preserve bytes and relative paths; compare extracted member contents before and
after normalization. Build a wheel from the normalized sdist in a new root too.
If normalization is the release procedure, compare the final release artifacts
and retain raw backend outputs as diagnostic evidence.

For native artifacts, the native owner supplies the real compiler command once
implemented. Each root must independently run its generated Cargo project with
`cargo build --offline --locked --release`, its own CARGO_TARGET_DIR, fixed
rustc/linker versions, no incremental build and a documented common remapping
of source paths (`--remap-path-prefix=<root>=/primordial-build`). Compare actual
executable hashes; investigate timestamps, UUIDs, embedded paths and signatures
if they differ. Do not assume remapping guarantees identical Mach-O output.
Never use `language/native/checker.rs` as evidence for native execution.

## Fresh installation and first-use evidence

In an unrelated scratch working directory, create a fresh environment and install
the already-built wheel without backend resolution, indexes or dependencies:

```sh
python3.11 -m venv /private/tmp/primordial-dist-check/venv
/private/tmp/primordial-dist-check/venv/bin/python -m pip install \
  --no-index --no-deps --no-compile /absolute/path/to/the-built-wheel.whl
env -u PYTHONPATH /private/tmp/primordial-dist-check/venv/bin/primordial --version
env -u PYTHONPATH /private/tmp/primordial-dist-check/venv/bin/python -I \
  -c 'import primordial; print(primordial.__file__)'
```

The wheel pathname is an output of the build, not a presently existing artifact.
Require the import path to be inside that venv, never the checkout. Copy only
published example assets to the scratch directory. Existing reference commands:

```sh
primordial check apps/indexer.prm --json
primordial run apps/indexer.prm --input-file apps/fixtures/index.json --json
primordial run apps/inventory.prm --input-file apps/fixtures/inventory-add.json \
  --store inventory.sqlite --run-id add-1 \
  --capabilities apps/fixtures/capabilities.json --json
primordial inspect --store inventory.sqlite --run-id add-1 --json
```

Run with the venv bin on PATH and PYTHONPATH absent; repeat the durable invocation
to resume, checking exact state/action counts. Add a deliberate source type error
and repair using the public diagnostic/tooling docs. General `compile` currently
returns E_NATIVE_UNAVAILABLE; native build and execution evidence remains blocked
until C-NATIVE lands. Later compile a variable-input program through the installed
CLI and run its binary without Python on the runtime path. The fresh-context
tester must use the published walkthrough alone, not this internal handoff.

## Identity, lock and migration obligations

Current legacy schema is 1, fixed `LEGACY_SEMANTICS = "0.1.0"`; general schema is
2 and `SEMANTICS = "primordial-general-1"`. These are separate formats; do not
reinterpret schema1 rows as schema2. General identity binds sorted logical
module/source closure, inputs, entry, semantics, adapter, and foreign registry
when present. Modules resolve under the host root with escape checks. Preserve
that behavior and pin logical dependencies/content in the new language lockfile;
do not conflate it with Cargo.lock or Python package metadata. Test missing,
changed, colliding, traversal and symlink dependencies before any effect occurs.

Important relocation hazard: current HTTP/MCP registry descriptors include
absolute paths and hashes of interop_broker.py and the Python executable. A
checkout-to-venv move can change registry identity despite identical source code.
These installation-owned broker/interpreter paths are distinct from user-registered
executables, argv and dependency/resource identities. Do not normalize away or
weaken those user-selected authority and code bindings to make relocation pass.
Document refusal to resume under a changed registry; never rewrite old identity
hashes to force compatibility. Any future portable descriptor needs explicit
versioning and separately reviewed migration policy with the interop/native owner.

Create the required prechange store using baseline 5e709ec in a small temporary
source extraction, not a full worktree. Close SQLite connections before comparing
files; preserve source fixture and backup plus logical row/content hashes. Test
unchanged legacy resume under installation, unknown schema/semantics rejection
without mutation, explicit supported upgrade, injected interruption/rollback,
and resumed receipts without duplicates. Existing schema separation is not by
itself the requested migration implementation; no migration command exists yet.
Keep pending intent/uncertainty history and all provenance references intact.

## Space budget and genuine blockers

Reserve at least 1 GiB free on the shared volume. Use at most 768 MiB new scratch,
rechecking `shutil.disk_usage(...).free` before staging, build, install and each
native build. Run roots sequentially, retaining A's source manifest, final
artifacts and logs while removing only A's own generated target/build/venv before
building B. Separate clean targets remain mandatory; share only read-only Cargo
source cache. Stop before reserve breach; do not delete other workers' caches,
toolchains, reports or scratch. Future native build size is not established.
No two-root proof is obtained merely by copying one artifact into both roots.

Blockers: packaging manifest/entry-point installation, lockfile behavior, explicit
migrations and reproducibility machinery are not implemented; general native
compiler remains unavailable; independent installed first-use evidence remains
uncollected. Existing license-choice.md is a proposal only. No owner response or
license grant is recorded by this investigation; do not add a license classifier,
SPDX expression or copied license text as if approved. Record actual selected
dependency manifest license metadata/notices when final native dependencies are
frozen, without inferring rights for the original research or generated programs.
Owner licensing and public release authorization remain separate pending gates.

## Integration update from proof/native implementation

Native resources are being placed under primordial/native_src; include required
Cargo sources/manifest/lock as package data, never target outputs. Runtime contract
model has one authoritative copy at primordial/proof_resources/ContractModel.lean
with package namespace. Include the .lean resource explicitly in wheel/sdist and
exercise installed proof/approval/check path. Host-run check reads host signing
material; an implementation-only agent is not entrusted with that key. General
metatheory source remains under language/proofs for published source verification.

Explicit host-selected registry2 policy is in ops/decisions/native-registry-v2.md.
Default registry1 reference compatibility remains unchanged. Cross-engine identity
must not normalize user-selected resources merely to pass relocation checks.
