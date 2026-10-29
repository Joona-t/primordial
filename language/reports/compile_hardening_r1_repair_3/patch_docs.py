"""Exact-match edits to design/compile-hardening.md (§7), design/reproducibility.md (dated section) and README.md (compile paragraph)."""
from pathlib import Path
L = Path.home() / 'Documents/primordial/language'

def patch(path, pairs):
    text = path.read_text()
    for old, new in pairs:
        assert text.count(old) == 1, (path, old[:80], text.count(old))
        text = text.replace(old, new)
    path.write_text(text)
    print('patched', path)

patch(L / 'design/compile-hardening.md', [
("""nesting exceeds 128"`, at the token), equal to the native checker's type bound, so the two
agree exactly there: 128 nested `List<…>` pass both, 129 fail both. The speculative
`name<…>` parse in `expr` restores the type depth when it backs out.
""",
 """nesting exceeds 128"`, at the token), equal to the native checker's type bound, so the two
agree exactly there: 128 nested `List<…>` pass both, 129 fail both. The speculative
`name<…>` parse in `expr` restores the type depth when it backs out. (This held for
annotations only; §7 D12 extends the same bound to inferred types.)
"""),
("""cleared, named, clean host hash, prints 7; config spelling in a fresh target root with the previous
program's real binary planted at the assumed path: cold build succeeds from an empty cache, the
output is the new program's binary, the decoy is untouched, the artifact exists where Cargo put it).
""",
 """cleared, named, clean host hash, prints 7; config spelling in a fresh target root with the previous
program's real binary planted at the assumed path: cold build succeeds from an empty cache, the
output is the new program's binary, the decoy is untouched, the artifact exists where Cargo put it).

## 7. Repair round 3 (2026-10-27, lane `compile_hardening_r1_repair_3`) — D11, D12

Findings of `validation/compile_hardening_revalidation_r2/report.md`, each reproduced before any
change (`reports/compile_hardening_r1_repair_3.md` has the commands and hashes).

### D11 — incremental compilation outranks the pinned profile

Research. Cargo's profile reference says the `incremental` key "can be overridden globally with
the `CARGO_INCREMENTAL` environment variable or the `build.incremental` config variable"; the
config reference lists `build.incremental` with environment spelling `CARGO_BUILD_INCREMENTAL`.
So the one profile key §5 pinned both in the manifest and through `--config
profile.release.incremental=false` had two channels above it, neither cleared, neither pinned.
Reproduced in a fresh target root (`repro_d11.log`, runtime sources `d9778146…`): control
`1ba88753…`; `CARGO_INCREMENTAL=1`, `CARGO_BUILD_INCREMENTAL=true` and `[build] incremental =
true` in a `.cargo/config.toml` above the target root each gave `b31d6288…`, every result saying
`release_profile.incremental: false` and `cleared_environment: []`, with `target/release/
incremental/` appearing. Both binaries compute 7; the program is right and the receipt is wrong.

Decision, two parts, the §5 pattern:

1. `CARGO_INCREMENTAL` and `CARGO_BUILD_INCREMENTAL` join `CLEARED_VARIABLES`: removed from every
   Cargo child environment and named under `cleared_environment`, values never recorded.
2. `BUILD_CONFIG = {'incremental': False}` and `build_config()` → `--config
   build.incremental=false`, passed to the program build beside `release_profile_config()`.
   `--config` outranks every config file for the same key, so a `[build] incremental` table in
   `$CARGO_HOME/config.toml` or above the target root cannot re-enable it. The `release_profile`
   table in the result is now the build's profile, not only the manifest's.

The checker's own debug build is not pinned (its bytes are not part of the result; the dev
profile keeps Cargo's default), but it runs with the same cleared environment.

Measured after the change (`after_d11.log`, same target root, warm): the clean control is
byte-identical to the pre-change control (`1ba88753…`: the pin is hash-neutral, no baseline move,
warm caches stay warm); `CARGO_INCREMENTAL=1` → `1ba88753…`, `cleared ['CARGO_INCREMENTAL']`;
`CARGO_BUILD_INCREMENTAL=true` → `1ba88753…`, `cleared ['CARGO_BUILD_INCREMENTAL']`; the config
spelling above the target root → `1ba88753…`, `cleared []`; `target/release/incremental/` keeps
only the two entries the pre-change probe wrote (mtimes 12:11 local; nothing after the fix touched
it). A config file is still not an environment variable, so the config spelling is defeated, not
recorded; that is the same disclosure as §5's profile tables.

Tests (`tests/test_compile_hardening.py`): `test_cargo_environment_clears_incremental_spellings_and_pins_build_incremental`
(unit: both spellings cleared and named, neighbours kept, `build_config()` is the one pin) and
`test_operator_profile_overrides_do_not_change_the_binary_and_are_recorded` gains the two
variables and `incremental = true` in both config files (cwd and above a fresh target root), asserts
the clean hash, the names, and that no `release/incremental/` directory exists after the cold build.

### D12 — the type bound guarded annotations, not inferred types

Research. §4 says the type bound is "equal to the native checker's"; the receipt said "128 passes
both, 129 fails both". That was true of annotations, which `Parser.type_` bounds as it parses
them, and false of types the checker infers: `let v = [[[…]]]` 129 deep has no annotation, so no
parser counter sees its `List<List<…>>` type; `check` accepted it, both interpreters ran it to
`value 1`, and `compile` was refused by the native checker (`E_IR_LIMIT "Type nesting exceeds128"`,
exit 1, nothing written), because the native checker bounds every node's `type` field. Reproduced
(`repro_d12.log`): 128 checks, runs and compiles; 129 checks and runs on 3.11.17 and 3.15.1 and
is `E_IR_LIMIT` at compile.

Decision. One check at the one place every IR type passes through: `Checker.expr` ends by
calling `parser.check_type_nesting(ty, token)` before it stores `e.typ`. Every `type` field the IR
carries is either an expression's type (now bounded there) or a parsed annotation (bounded by
`Parser.type_`); declaration members, results and explicit type arguments are annotations. The
walk is a stack loop, counts like `Parser.type_` and the native checker (outer type at depth 0,
a node at depth 129 is refused), and reports `E_LIMIT "Type nesting exceeds 128"` at the
expression's token, the annotation's code and message, so the two spellings of one limit read
the same. No new diagnostic code. The alternative the validator named, documenting the native
bound as binding for unannotated values, would have left `check` accepting programs `compile`
refuses; the reference checker is supposed to be the stricter of the two, so it was not taken.

Measured after the change (`after_d12.log`): 128 checks, runs on both interpreters and compiles;
129 is `E_LIMIT "Type nesting exceeds 128"` from `check`, `run` (both interpreters) and `compile`
alike, empty stderr, nothing written. Cost: one walk of each expression's type; types are a few
nodes deep except in programs built to probe the bound.

Tests (`tests/test_compile_hardening.py`): `test_inferred_type_nesting_is_bounded_like_annotations`
(three inferred shapes: bare list literal, an at-bound annotated parameter wrapped one more level,
a generic call whose result is one level deeper than its explicit type argument; at the bound ok and
the IR passes the native checker; one past it `E_LIMIT` with the annotation's message and a span
from the API and from `check` and `run` on every interpreter, empty stderr).
"""),
])

patch(L / 'design/reproducibility.md', [
("""Pinning `--target <host>` would close that at
the cost of a baseline move and a cold rebuild per cache (measured, not taken; owner decision).
""",
 """Pinning `--target <host>` would close that at
the cost of a baseline move and a cold rebuild per cache (measured, not taken; owner decision).

## 2026-10-27 — Incremental compilation (D11), repair round 3

`validation/compile_hardening_revalidation_r2` D11: `CARGO_INCREMENTAL=1`, `CARGO_BUILD_INCREMENTAL=true`
or `[build] incremental = true` in a config file Cargo reads changed the binary (`1ba88753…` →
`b31d6288…` in this lane's fresh target; the validator saw `792861da…` → `ed49d4b7…`) while the
result said `release_profile.incremental: false` and `cleared_environment: []`: Cargo lets those two
channels outrank the profile's `incremental` key that §D7 pinned. Now (details and measurements in
`design/compile-hardening.md` §7): both variables are cleared and named under `cleared_environment`
like the rustc-flag, profile and target spellings, and `build.incremental=false` is pinned through
`--config` (`native_backend.BUILD_CONFIG`, `build_config()`), which outranks every config file, so
the profile the result records is the profile the build used. Hash-neutral: the clean compile is
byte-identical before and after, so the baseline does not move. Environment assumption now
explicit: `compile` owns incremental compilation (off). The config-file spelling is defeated, not
recorded, like the `[profile.release]` tables of D7.
"""),
])

patch(L / 'README.md', [
("""version. Cargo runs with the operator's rustc-flag variables (`RUSTFLAGS`,
`CARGO_ENCODED_RUSTFLAGS`, `CARGO_BUILD_RUSTFLAGS`, `CARGO_TARGET_*_RUSTFLAGS`), profile
overrides (`CARGO_PROFILE_*`) and `CARGO_BUILD_TARGET` removed from its environment, so they
can neither displace the path remapping that makes binaries reproducible, nor change the
release profile, nor move the build to another target triple; the result lists the names
that were removed under `cleared_environment` (never their values), names the one channel
the backend uses (`rustflags_channel`) and records the release profile it pinned
(`release_profile`: Cargo's release defaults with debuginfo and incremental off, passed as
`--config` so no `.cargo/config.toml` can change those keys). The binary that is copied and
""",
 """version. Cargo runs with the operator's rustc-flag variables (`RUSTFLAGS`,
`CARGO_ENCODED_RUSTFLAGS`, `CARGO_BUILD_RUSTFLAGS`, `CARGO_TARGET_*_RUSTFLAGS`), profile
overrides (`CARGO_PROFILE_*`), `CARGO_BUILD_TARGET`, `CARGO_INCREMENTAL` and
`CARGO_BUILD_INCREMENTAL` removed from its environment, so they can neither displace the path
remapping that makes binaries reproducible, nor change the release profile, nor move the build
to another target triple, nor turn on incremental compilation (which changes the bytes); the
result lists the names that were removed under `cleared_environment` (never their values),
names the one channel the backend uses (`rustflags_channel`) and records the release profile
it pinned (`release_profile`: Cargo's release defaults with debuginfo and incremental off,
passed as `--config` together with `build.incremental=false`, so no `.cargo/config.toml` can
change those keys or re-enable incremental compilation). The binary that is copied and
"""),
])
