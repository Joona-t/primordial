# Distribution, licensing and notices — research and plan

Recorded 2026-10-26 by Claude (continuing from Codex's checkpoint on
`codex/primordial-language-core`). Scope: VAL-F-PACKAGE and the packaging inputs
for VAL-F-LICENSE. Not in this note: VAL-F-LOCK, VAL-F-REPRO, VAL-F-MIGRATION,
VAL-F-TRACE; those remain open obligations with their own future design records.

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

What this does not establish: reproducible builds (VAL-F-REPRO), a language-level
lockfile (VAL-F-LOCK), store migration (VAL-F-MIGRATION), trace tooling
(VAL-F-TRACE), independent first-use evidence (VAL-F-DOCS), or acceptance of
VAL-F-LICENSE, whose validator must still compare these artifacts to the owner's
decision. It also does not make the package public.
