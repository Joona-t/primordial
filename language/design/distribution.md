# Distribution, licensing and notices — research and plan

Recorded 2026-10-26 by Claude (continuing from Codex's checkpoint on
`codex/primordial-language-core`). Scope: VAL-F-PACKAGE and the packaging inputs
for VAL-F-LICENSE. Not in this note: VAL-F-TRACE, which remains an open obligation with its own future
design record. VAL-F-REPRO is in `design/reproducibility.md`, VAL-F-LOCK in
`design/lockfile.md`, VAL-F-MIGRATION in `design/migration.md`.

## Research

- `ops/decisions/distribution-readiness.md` fixes the project root at `language/`,
  the console entry `primordial = primordial.__main__:main`, a Python floor of 3.11,
  and `setuptools.build_meta` as the backend. It warns that the research root
  (`GPD/`, `tools/`, `docs/`, `data/`) must not be swept into the package.
- `native_backend.py` resolves its Rust sources with
  `importlib.resources.files('primordial').joinpath('native_src')`, so the wheel
  must carry `native_src/Cargo.toml`, `Cargo.lock` and `src/**/*.rs` as package
  data. `contracts.py` resolves `proof_resources/ContractModel.lean` relative to
  its own file, so that resource must ship too.
- Setuptools 84.0.0 is installed for Python 3.11.17 on this machine and builds
  wheels without the separate `wheel` distribution. The `build` frontend is not
  installed; the test calls the backend hooks directly in a disposable staging copy
  so no `egg-info` lands in the checkout.
- The owner selected Apache-2.0 for the new language implementation only
  (`ops/decisions/license-choice.md`). `license-implementation-readiness.md`
  requires: unmodified license text at a scoped location, a scoped NOTICE, package
  metadata consistent between `pyproject.toml` and `Cargo.toml`, and a dependency
  notice bundle built from the actual resolved Cargo graph, including the AND
  components (`encoding_rs` BSD-3-Clause/WHATWG, `unicode-ident` Unicode-3.0, the
  ICU Unicode-3.0 crates) and MIT texts, never a generic Apache file alone.
- Compiled applications link the Primordial runtime and its Rust dependencies, so
  third-party notices are an obligation of the compiled binary, not of the wheel.
  The wheel redistributes only Primordial's own Rust sources; Cargo fetches
  dependencies on the building machine.

## Decisions

1. Distribution name `primordial-language`, import package `primordial`, console
   script `primordial`. The distribution name is a local identifier; no registry
   name is claimed or reserved.
2. Version stays `0.1.0` from `primordial.VERSION`; it is a package version, not
   the stored semantics identifiers (`0.1.0` legacy, `primordial-general-1`).
3. `language/LICENSE` is the byte-exact Apache-2.0 text
   (SHA-256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`).
   `language/NOTICE` states the copyright line and the scope boundary: the
   `language/` implementation only, not the original research, the owner's prior
   essays, user-authored `.prm` programs, or third-party dependencies.
4. `Cargo.toml` gains `license = "Apache-2.0"` so native metadata matches. This
   changes the runtime resource hash embedded in freshly compiled binaries and the
   frozen-source snapshot the interrupted native audits recorded. It is a metadata
   change, recorded here, not a semantic change.
5. A `notices` CLI subcommand (`primordial/notices.py`) generates the third-party
   notice bundle from `cargo metadata --offline --locked --filter-platform` and the
   local registry sources: one Markdown inventory (name, version, declared license,
   chosen alternative, included notice files, source hash) plus the verbatim license
   and notice files per crate. It refuses to run without Cargo and never guesses a
   license when the manifest declares none. The Rust standard library notice is
   referenced by toolchain path and version, not copied, because it is installed
   rather than redistributed by this package; a compiled-binary distribution must
   still include it (open obligation, recorded in VALIDATION.md).

## Plan and tests

`tests/test_distribution.py`:

- Build sdist and wheel from a staged copy of `language/` under a temporary root
  using `setuptools.build_meta`. Inspect every archive member: no absolute paths,
  no `..`, no symlinks, no `.sqlite`, `out/`, `validation/`, `reports/`,
  `live-trials/` or `GPD/` members; `LICENSE`, `NOTICE`, `native_src/Cargo.lock`
  and `proof_resources/ContractModel.lean` present.
- Create a fresh venv, `pip install --no-index --no-deps` the wheel, then from an
  unrelated working directory with `PYTHONPATH` removed: `primordial --version`,
  `check`, `run` (indexer), durable `run` + `runtime-inspect` (inventory, two
  invocations, one commit; legacy `inspect` must refuse the general store with
  `E_STORE_SCHEMA`), and `python -I -c 'import primordial'` resolving inside the venv.
  Note: `distribution-readiness.md` names `inspect` for this; the general-store
  command is `runtime-inspect`.
- With Cargo present, `primordial compile` the indexer through the installed CLI,
  run the binary with `PATH=/nonexistent`, and compare its output to the reference
  evaluator. Cargo absence is an error, not a skip, matching the native suite.
- `primordial notices` over the installed package's `native_src` produces an
  inventory whose package set equals the resolved Cargo graph and whose named
  notice files exist; `encoding_rs` must list `LICENSE-WHATWG`.

What this does not establish: trace tooling
(VAL-F-TRACE), independent first-use evidence (VAL-F-DOCS), or acceptance of
VAL-F-LICENSE, whose validator must still compare these artifacts to the owner's
decision. It also does not make the package public.

## 2026-10-27 — The notice bundle is written beside every compiled binary by default

Owner decision (`ops/decisions/owner-decisions-2026-10-27.md`, Licensing 4): "Yes, by
default". Design and tests in `design/compile-hardening.md` §2. Decisions recorded here
for the distribution surface:

- `compile_program(program, output, ..., notices=True)` writes the bundle that
  `primordial notices` produces into the sibling directory `<output>.notices/`
  (`indexer` → `indexer.notices/`), by calling `notices.build_bundle`; `notices.py` is not
  changed. The directory is claimed with the other outputs: if it exists, `E_HOST_IO
  "Native output already exists"` before any build, and no binary is written. The claim
  itself is `write_notices`' exclusive `mkdir` after the build; a directory that appeared in
  between is refused (`E_HOST_IO "Notice bundle output already exists"`) and left as found,
  and only a directory that call created is ever removed (repair of
  `compile_hardening_scrutiny_r1` D8, 2026-10-27; `design/compile-hardening.md` §5).
- The compile result's `notices` field records `path` (as the output was given), `status`
  (`complete`/`incomplete`), `sha256` (content hash of the tree), `packages` and
  `unresolved` counts. An incomplete bundle is a recorded fact, not a build failure;
  `null` records that the bundle was skipped.
- Skipping: `notices=False` in the library; the CLI option `--no-notices` is defined by
  `distribution_cli.configure_compile` with `notices_enabled(args)` for the dispatch. The
  `compile` parser in `__main__.py` calls `configure_compile` and passes
  `notices=notices_enabled(args)` (wired 2026-10-27 by `licensing_closeout_r1_repair_1`
  after validator `licensing_closeout_scrutiny_r1` found the flag unrecognized).
- The bundle is deterministic across roots and output names (`output` rewritten to `.`);
  its hash is part of the two-root identity test. About 0.35 s and 1.5 MB per compile on
  this host.
- `tests/test_distribution.py` is untouched; its installed-CLI compile now also writes
  `indexer-native.notices/` in its scratch directory, which it does not inspect.
