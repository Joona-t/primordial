"""Exact-match edits for D11 (native_backend.py) and D12 (general/parser.py, general/checker.py). Each old text must occur once."""
from pathlib import Path
ROOT = Path.home() / 'Documents/primordial/language/primordial'

def patch(path, pairs):
    text = path.read_text()
    for old, new in pairs:
        assert text.count(old) == 1, (path, old[:60], text.count(old))
        text = text.replace(old, new)
    path.write_text(text)
    print('patched', path)

patch(ROOT / 'native_backend.py', [
    ("""# artifact into a per-triple directory; `compile` builds for Cargo's default target only.
CLEARED_VARIABLES = re.compile(r'^(RUSTFLAGS|CARGO_ENCODED_RUSTFLAGS|CARGO_BUILD_RUSTFLAGS|CARGO_TARGET_[A-Za-z0-9_]+_RUSTFLAGS|CARGO_PROFILE_[A-Za-z0-9_]+|CARGO_BUILD_TARGET)$')
""",
     """# artifact into a per-triple directory; `compile` builds for Cargo's default target only.
# CARGO_INCREMENTAL and CARGO_BUILD_INCREMENTAL (validation/compile_hardening_revalidation_r2 D11)
# outrank the profile's own `incremental` key, so they turned the pinned `incremental=false`
# into an incremental build whose bytes differ while the result still reported the pin.
CLEARED_VARIABLES = re.compile(r'^(RUSTFLAGS|CARGO_ENCODED_RUSTFLAGS|CARGO_BUILD_RUSTFLAGS|CARGO_TARGET_[A-Za-z0-9_]+_RUSTFLAGS|CARGO_PROFILE_[A-Za-z0-9_]+|CARGO_BUILD_TARGET|CARGO_INCREMENTAL|CARGO_BUILD_INCREMENTAL)$')
"""),
    ("""RELEASE_PROFILE = {'opt-level': 3, 'debug': 0, 'split-debuginfo': 'off', 'strip': 'debuginfo',
                   'debug-assertions': False, 'overflow-checks': False, 'lto': False, 'panic': 'unwind',
                   'incremental': False, 'codegen-units': 16, 'rpath': False}
""",
     """RELEASE_PROFILE = {'opt-level': 3, 'debug': 0, 'split-debuginfo': 'off', 'strip': 'debuginfo',
                   'debug-assertions': False, 'overflow-checks': False, 'lto': False, 'panic': 'unwind',
                   'incremental': False, 'codegen-units': 16, 'rpath': False}
# The `[build]` keys Cargo lets outrank the profile: `build.incremental` (config file or
# CARGO_BUILD_INCREMENTAL) and, above it, CARGO_INCREMENTAL decide incremental compilation
# whatever `profile.release.incremental` says. The variables are cleared; the config key is
# pinned here through `--config`, which outranks every config file, so the profile's answer
# is the build's answer.
BUILD_CONFIG = {'incremental': False}
"""),
    ("""def release_profile_config():
    \"\"\"`--config` arguments pinning every key of RELEASE_PROFILE above any variable or config file.\"\"\"
    return [arg for key, value in RELEASE_PROFILE.items() for arg in ('--config', 'profile.release.' + key + '=' + toml_value(value))]
""",
     """def release_profile_config():
    \"\"\"`--config` arguments pinning every key of RELEASE_PROFILE above any variable or config file.\"\"\"
    return [arg for key, value in RELEASE_PROFILE.items() for arg in ('--config', 'profile.release.' + key + '=' + toml_value(value))]


def build_config():
    \"\"\"`--config` arguments pinning every key of BUILD_CONFIG above any config file's `[build]` table.\"\"\"
    return [arg for key, value in BUILD_CONFIG.items() for arg in ('--config', 'build.' + key + '=' + toml_value(value))]
"""),
    ("""    pinned by `release_profile_config` on the command line. `CARGO_BUILD_TARGET` is dropped and
    recorded too: it would select the target triple, and with it where Cargo writes the artifact.
    \"\"\"
""",
     """    pinned by `release_profile_config` on the command line. `CARGO_BUILD_TARGET` is dropped and
    recorded too: it would select the target triple, and with it where Cargo writes the artifact.
    `CARGO_INCREMENTAL` and `CARGO_BUILD_INCREMENTAL` are dropped and recorded because Cargo lets
    them override the profile's `incremental`; the config-file spelling is pinned by `build_config`.
    \"\"\"
"""),
    ("""                       ARTIFACT_REPORT, *release_profile_config()], cwd=stage, rustflags=rustflags)
""",
     """                       ARTIFACT_REPORT, *release_profile_config(), *build_config()], cwd=stage, rustflags=rustflags)
"""),
])

patch(ROOT / 'general/parser.py', [
    ("""# Type annotation nesting bound, equal to the native checker's (verify.rs: "Type nesting exceeds128").
MAX_TYPE_NESTING=128
""",
     """# Type nesting bound, equal to the native checker's (verify.rs: "Type nesting exceeds128"). Parser.type_ applies it to
# annotations as they are parsed; check_type_nesting applies it to the type of every checked expression, so a type the
# checker infers (`[[[…]]]`, a generic call's result) is bounded the same way and check, run and compile agree.
MAX_TYPE_NESTING=128
"""),
    ("""class Parser:
    def __init__(self,source,module=''):
""",
     """def check_type_nesting(typ,token):
    \"\"\"Reject a type nested deeper than MAX_TYPE_NESTING at the expression's token; a stack walk, no host recursion.\"\"\"
    stack=[(typ,0)]
    while stack:
        t,n=stack.pop()
        if n>MAX_TYPE_NESTING:fail('E_LIMIT',f'Type nesting exceeds {MAX_TYPE_NESTING}',token)
        stack.extend((a,n+1) for a in t.args)

class Parser:
    def __init__(self,source,module=''):
"""),
])

patch(ROOT / 'general/checker.py', [
    ("""from .parser import parse
""",
     """from .parser import parse, check_type_nesting
"""),
    ("""        else:fail('E_INTERNAL','Unknown syntax node',t)
        e.typ=ty;return ty
""",
     """        else:fail('E_INTERNAL','Unknown syntax node',t)
        # Every type that reaches the IR is an expression's type or a parsed annotation; the parser bounded the latter.
        check_type_nesting(ty,t);e.typ=ty;return ty
"""),
])
