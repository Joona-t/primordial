# SPDX-License-Identifier: AGPL-3.0-or-later
"""Direct Rust AOT emission after independent executable-representation checking."""
from importlib.resources import files
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from .frontend import Diagnostic
from .general_ir import encode

# Operator spellings of rustc flags that Cargo would honour instead of the backend's remap
# flags (validation/fgates_revalidation_r1 D6), and operator profile overrides
# (CARGO_PROFILE_<name>_<key>) that change codegen with nothing in the result naming them
# (validation/compile_hardening_scrutiny_r1 D7). They are removed from every Cargo child
# environment; the compile result records their names, never their values. CARGO_BUILD_TARGET
# (validation/compile_hardening_revalidation_r1 D10) selects a target triple, which moves every
# artifact into a per-triple directory; `compile` builds for Cargo's default target only.
# CARGO_INCREMENTAL and CARGO_BUILD_INCREMENTAL (validation/compile_hardening_revalidation_r2 D11)
# outrank the profile's own `incremental` key, so they turned the pinned `incremental=false`
# into an incremental build whose bytes differ while the result still reported the pin.
CLEARED_VARIABLES = re.compile(r'^(RUSTFLAGS|CARGO_ENCODED_RUSTFLAGS|CARGO_BUILD_RUSTFLAGS|CARGO_TARGET_[A-Za-z0-9_]+_RUSTFLAGS|CARGO_PROFILE_[A-Za-z0-9_]+|CARGO_BUILD_TARGET|CARGO_INCREMENTAL|CARGO_BUILD_INCREMENTAL)$')
# The one channel the backend uses for its own flags: the highest-precedence source Cargo
# reads, so neither a variable nor a config file's [target.<triple>] rustflags displaces it.
RUSTFLAGS_CHANNEL = 'CARGO_ENCODED_RUSTFLAGS'
# The release profile every compiled binary is built with: Cargo's documented `release`
# defaults made explicit, with debuginfo and incremental compilation off. It is written into
# the staged manifest and handed to Cargo again as `--config` overrides, the source that
# outranks environment variables and every config file, so a `[profile.release]` table in
# `$CARGO_HOME/config.toml` or in a `.cargo/config.toml` above the build cannot change these
# keys either. The compile result records the table as `release_profile`.
RELEASE_PROFILE = {'opt-level': 3, 'debug': 0, 'split-debuginfo': 'off', 'strip': 'debuginfo',
                   'debug-assertions': False, 'overflow-checks': False, 'lto': False, 'panic': 'unwind',
                   'incremental': False, 'codegen-units': 16, 'rpath': False}
# The `[build]` keys Cargo lets outrank the profile: `build.incremental` (config file or
# CARGO_BUILD_INCREMENTAL) and, above it, CARGO_INCREMENTAL decide incremental compilation
# whatever `profile.release.incremental` says. The variables are cleared; the config key is
# pinned here through `--config`, which outranks every config file, so the profile's answer
# is the build's answer.
BUILD_CONFIG = {'incremental': False}


def toml_value(value):
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, int):
        return str(value)
    return json.dumps(value)


def release_manifest_profile():
    return '[profile.release]\n' + ''.join(key + '=' + toml_value(value) + '\n' for key, value in RELEASE_PROFILE.items())


def release_profile_config():
    """`--config` arguments pinning every key of RELEASE_PROFILE above any variable or config file."""
    return [arg for key, value in RELEASE_PROFILE.items() for arg in ('--config', 'profile.release.' + key + '=' + toml_value(value))]


def build_config():
    """`--config` arguments pinning every key of BUILD_CONFIG above any config file's `[build]` table."""
    return [arg for key, value in BUILD_CONFIG.items() for arg in ('--config', 'build.' + key + '=' + toml_value(value))]


def cargo_environment(rustflags=None, environ=None):
    """The child environment for Cargo and the sorted names of the variables removed from it.

    Cargo uses the first of CARGO_ENCODED_RUSTFLAGS, RUSTFLAGS, a config file's
    target.<triple>.rustflags and build.rustflags (also spelled CARGO_BUILD_RUSTFLAGS) that
    it finds, and ignores the rest, so an operator's variable silently replaced the remap
    flags handed over as --config. Every operator spelling is dropped here and the backend's
    flags, when given, travel in the highest-precedence channel joined by U+001F. Profile
    variables (`CARGO_PROFILE_*`) are dropped and recorded the same way; the profile itself is
    pinned by `release_profile_config` on the command line. `CARGO_BUILD_TARGET` is dropped and
    recorded too: it would select the target triple, and with it where Cargo writes the artifact.
    `CARGO_INCREMENTAL` and `CARGO_BUILD_INCREMENTAL` are dropped and recorded because Cargo lets
    them override the profile's `incremental`; the config-file spelling is pinned by `build_config`.
    """
    environ = os.environ if environ is None else environ
    cleared = sorted(name for name in environ if CLEARED_VARIABLES.match(name))
    env = {name: value for name, value in environ.items() if name not in set(cleared)}
    if rustflags is not None:
        env[RUSTFLAGS_CHANNEL] = '\x1f'.join(rustflags)
    return env, cleared


def resource_root():
    path = Path(str(files('primordial').joinpath('native_src')))
    if not path.is_dir():
        raise Diagnostic('E_NATIVE_RESOURCES', 'Installed native compiler resources are unavailable')
    return path


def target_root():
    override = os.environ.get('PRIMORDIAL_CARGO_TARGET_DIR')
    return Path(override).expanduser().resolve() if override else Path(tempfile.gettempdir())/'primordial-native-cache'/str(os.getuid())/'target'


@contextmanager
def build_lock():
    # Cargo releases its lock before the caller copies the requested artifact.
    # Keep the generated package name and its binary protected through the copy.
    target = target_root()
    target.mkdir(parents=True, exist_ok=True)
    with (target/'.primordial-build.lock').open('a+b') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            yield target
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def reserve():
    if shutil.disk_usage(tempfile.gettempdir()).free < 1024**3:
        raise Diagnostic('E_NATIVE_SPACE', 'Native builds require at least 1 GiB free disk reserve')


def cargo(args, cwd, rustflags=None):
    """Run Cargo from `cwd`, the directory of the manifest being built.

    Cargo discovers `.cargo/config.toml` files from its working directory upward, so running
    it from the operator's directory let that hierarchy's profile tables into the build. From
    the manifest's directory it reads the build's own hierarchy (the target root and its
    ancestors) and `$CARGO_HOME/config.toml`; the keys that matter for identity are pinned
    above all of them by `release_profile_config`.
    """
    reserve()
    if not shutil.which('cargo'):
        raise Diagnostic('E_NATIVE_TOOLCHAIN', 'Cargo and a Rust toolchain are required')
    env, _ = cargo_environment(rustflags)
    try:
        result = subprocess.run(['cargo', *args], cwd=cwd, env=env, capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired as exc:
        raise Diagnostic('E_NATIVE_BUILD', 'Native build exceeded 300 seconds') from exc
    reserve()
    if result.returncode:
        raise Diagnostic('E_NATIVE_BUILD', result.stderr[-12000:])
    return result


# Cargo reports every unit it built, or found up to date, as one JSON line on stdout while rustc's
# diagnostics stay rendered on stderr for `E_NATIVE_BUILD`.
ARTIFACT_REPORT = '--message-format=json-render-diagnostics'


def built_executable(report, name, target):
    """The executable Cargo itself reports for the binary target `name`, from a build run with ARTIFACT_REPORT.

    The backend used to assume the artifact at `<target>/release/<name>` (`debug` for the checker).
    A target triple from the operator's `CARGO_BUILD_TARGET` or a config file's `[build] target`
    moves Cargo's output to `<target>/<triple>/...`, and the assumed path then held whatever the
    previous build left there: that binary was copied and certified as this program's with a
    correct closure hash beside the wrong bytes, or, in an empty cache, a raw `[Errno 2]` escaped
    (validation/compile_hardening_revalidation_r1 D10). Cargo's own report is now the one source
    of the path; it names the artifact of the unit this build produced or found fresh, so the
    copied bytes belong to this build by construction. The path must lie under the target
    directory this build was given.
    """
    executables = []
    for line in report.splitlines():
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except ValueError as exc:
            raise Diagnostic('E_NATIVE_BUILD', 'Cargo artifact report is not JSON') from exc
        if message.get('reason') != 'compiler-artifact':
            continue
        unit = message.get('target') or {}
        if unit.get('name') == name and 'bin' in (unit.get('kind') or []) and message.get('executable'):
            executables.append(Path(message['executable']))
    if len(executables) != 1:
        raise Diagnostic('E_NATIVE_BUILD', 'Cargo reported ' + str(len(executables)) + ' built executables for ' + name + ', expected one')
    executable = executables[0]
    if not executable.resolve().is_relative_to(Path(target).resolve()):
        raise Diagnostic('E_NATIVE_BUILD', 'Cargo reported an executable outside the build target directory for ' + name)
    if not executable.is_file():
        raise Diagnostic('E_NATIVE_BUILD', 'Cargo reported an executable that does not exist for ' + name)
    return executable


def checker_binary():
    root = resource_root()
    target = target_root()
    built = cargo(['build', '--offline', '--locked', '--manifest-path', str(root/'Cargo.toml'),
                   '--target-dir', str(target), '--bin', 'primordial-native-checker', ARTIFACT_REPORT], cwd=root)
    return built_executable(built.stdout, 'primordial-native-checker', target)


def verify_bytes(raw):
    try:
        result = subprocess.run([str(checker_binary())], input=raw, capture_output=True, timeout=60)
        response = json.loads(result.stdout)
    except (ValueError, subprocess.TimeoutExpired) as exc:
        raise Diagnostic('E_NATIVE_CHECKER', 'Native checker failed to return a bounded JSON verdict') from exc
    if result.returncode:
        error = response.get('diagnostic', {})
        raise Diagnostic(error.get('code', 'E_NATIVE_CHECKER'), error.get('message', 'Native checker failed'), error.get('line', 0), error.get('column', 0))
    return response


def rust_string(value):
    chars = []
    for char in value:
        if char in {'"', '\\'}:
            chars.append('\\'+char)
        elif ord(char) < 32 or ord(char) >= 127:
            chars.append('\\u{'+format(ord(char), 'x')+'}')
        else:
            chars.append(char)
    return '"'+''.join(chars)+'"'


def rust_vec(items):
    """A `Vec` of the rendered expressions without the `vec!` macro.

    Every nested macro expansion counts against rustc's recursion limit (128 by default), so nested `vec!` capped
    the compilable nesting of types and list literals below the checker's own bounds (D13; the static type tables
    added one more level, P2 of `validation/bench_scrutiny_r2_iter1`). `Vec::from([...])` and `Vec::new()` are plain
    expressions: the generated program's acceptance by rustc no longer depends on a macro budget, and the native
    codegen bound is the checker's (type nesting 128, source nesting 256).
    """
    items = list(items)
    return 'Vec::from(['+','.join(items)+'])' if items else 'Vec::new()'


def rust_type(typ):
    return 'Type::new('+rust_string(typ['name'])+','+rust_vec(rust_type(t) for t in typ['args'])+')'


# The checked operators as the runtime's enums (execution::BinOp / UnOp): the generated code names
# the operation, the runtime no longer compares operator strings at every evaluation.
BINARY_OPS = {'+': 'Add', '-': 'Sub', '*': 'Mul', '/': 'Div', '%': 'Rem',
              '==': 'Eq', '!=': 'Ne', '<': 'Lt', '<=': 'Le', '>': 'Gt', '>=': 'Ge'}
UNARY_OPS = {'!': 'Not', '-': 'Neg'}
TYPED_ARITH_FN = {'+': 'add', '-': 'sub', '*': 'mul', '/': 'div', '%': 'rem'}
OPAQUE_NAMES = frozenset({'Artifact', 'Recovery', 'Receipt', 'Child'})
PURE_INTRINSICS = frozenset({
    'text_len', 'text_concat', 'text_contains', 'text_split', 'text_join',
    'i64_text', 'parse_i64', 'list_len', 'list_push', 'list_concat', 'list_get', 'list_range',
    'state_join', 'state_join_all', 'state_merge', 'state_merge_all', 'state_available',
})
BUILTIN_TYPE_DECLS = {
    'Outcome': {
        'kind': 'union', 'type_params': ['T'],
        'members': [
            {'name': 'Ok', 'type': None, 'payload': [{'name': 'T', 'args': []}]},
            {'name': 'Err', 'type': None, 'payload': [{'name': 'Text', 'args': []}]},
        ],
    },
    'Knowledge': {
        'kind': 'union', 'type_params': [],
        'members': [{'name': n, 'type': None, 'payload': []} for n in ('Known', 'Unknown', 'Invalid')],
    },
    'Storage': {
        'kind': 'union', 'type_params': [],
        'members': [{'name': n, 'type': None, 'payload': []} for n in ('Resident', 'Recoverable', 'Missing')],
    },
    'Access': {
        'kind': 'union', 'type_params': [],
        'members': [{'name': n, 'type': None, 'payload': []} for n in ('Allowed', 'Withheld')],
    },
    'State': {
        'kind': 'record', 'type_params': [],
        'members': [
            {'name': 'knowledge', 'type': {'name': 'Knowledge', 'args': []}, 'payload': None},
            {'name': 'storage', 'type': {'name': 'Storage', 'args': []}, 'payload': None},
            {'name': 'access', 'type': {'name': 'Access', 'args': []}, 'payload': None},
        ],
    },
    'BoardEntry': {
        'kind': 'record', 'type_params': ['T'],
        'members': [
            {'name': 'seq', 'type': {'name': 'I64', 'args': []}, 'payload': None},
            {'name': 'author', 'type': {'name': 'Text', 'args': []}, 'payload': None},
            {'name': 'kind', 'type': {'name': 'Text', 'args': []}, 'payload': None},
            {'name': 'payload', 'type': {'name': 'T', 'args': []}, 'payload': None},
        ],
    },
    'ChildScope': {
        'kind': 'record', 'type_params': [],
        'members': [
            {'name': 'profile', 'type': {'name': 'Text', 'args': []}, 'payload': None},
            {'name': 'max_calls', 'type': {'name': 'I64', 'args': []}, 'payload': None},
            {'name': 'max_output_bytes', 'type': {'name': 'I64', 'args': []}, 'payload': None},
            {'name': 'timeout_ms', 'type': {'name': 'I64', 'args': []}, 'payload': None},
        ],
    },
    'ReadyChild': {
        'kind': 'record', 'type_params': ['T'],
        'members': [
            {'name': 'index', 'type': {'name': 'I64', 'args': []}, 'payload': None},
            {'name': 'value', 'type': {'name': 'Outcome', 'args': [{'name': 'T', 'args': []}]}, 'payload': None},
        ],
    },
}


def mentions(typ, params):
    """Whether an IR type mentions any of the enclosing function's type parameters."""
    return typ['name'] in params or any(mentions(t, params) for t in typ['args'])


def type_display(typ):
    if not typ['args']:
        return typ['name']
    return typ['name'] + '<' + ','.join(type_display(a) for a in typ['args']) + '>'


def subst_type(typ, sub):
    if not sub:
        return typ
    if not typ['args']:
        return sub.get(typ['name'], typ)
    return {'name': typ['name'], 'args': [subst_type(a, sub) for a in typ['args']]}


def max_node_depth(node):
    best = 1
    stack = [(node, 1)]
    while stack:
        cur, d = stack.pop()
        if d > best:
            best = d
        for ch in cur.get('children') or ():
            stack.append((ch, d + 1))
    return best


def max_type_nesting(typ):
    best = 1
    stack = [(typ, 1)]
    while stack:
        cur, d = stack.pop()
        if d > best:
            best = d
        for a in cur.get('args') or ():
            stack.append((a, d + 1))
    return best


class Emitter:
    """Monomorphized unboxed Rust AOT emitter (`rust-aot-typed-1`) with erased `Val` fallback.

    Closed functions whose types have static nesting depth <= 64 compile to native Rust scalars
    (`i64`, `bool`, `()`), `TextValue`, `TypedList<T>`, generated `struct` records and `enum`
    unions, borrowed reference parameters, pure-function `Frame` elision, exact batched fuel
    deduction, general Destination-Passing Style (DPS) lowering for recursive `list_concat`
    builders, and pure `text_join(text_split(s, sep), rep)` fusion. Generic functions (including
    polymorphic recursion) and deeply-nested types (> 64) cleanly retain the erased `Val` ABI
    and interoperate seamlessly with typed functions.
    """

    MAX_TYPED_DEPTH = 64

    def __init__(self, ir, entry_path=None):
        self.ir = ir
        # The entry source path relative to the package root, as `compile` resolved it; the binary's
        # --lock check makes the reference's E_LOCK_ENTRY statement with it (lock.rs). None for a program
        # compiled through the library without a source path.
        self.entry_path = entry_path
        declarations = [d for d in ir['declarations'] if d['kind'] in {'fn', 'task'}]
        self.functions = {
            d['module'] + '::' + d['name']: (i, d)
            for i, d in enumerate(sorted(declarations, key=lambda d: (d['module'], d['name'])))
        }
        self.type_decls = dict(BUILTIN_TYPE_DECLS)
        for d in ir['declarations']:
            if d['kind'] in {'record', 'union'}:
                self.type_decls[d['module'] + '::' + d['name']] = d
        self.spans = []
        self.span_index = {}
        self.counter = 0
        # Closed (parameter-free) instantiated types and type-argument lists, in first-use order,
        # emitted once as static tables (used by erased functions and Val bridges).
        self.types = []
        self.type_index = {}
        self.type_lists = []
        self.type_list_index = {}
        self.params = []
        self.names = []
        self.name_index = {}
        self.sites = {}
        # Batched fuel-span groups: tuple of span indices -> group index.
        self.fuel_groups = []
        self.fuel_group_index = {}
        # Static 256-byte translation tables for fused 1-byte ASCII replace chains.
        self.byte_tables = []
        self.byte_table_index = {}
        # Emitted nominal Rust structs/enums for closed records and unions (deterministic order).
        self._depth_cache = {}
        self.rec_defs = {}   # type_display -> (struct_name, ir_type, fields_list, is_copy)
        self.rec_order = []
        self.uni_defs = {}   # type_display -> (enum_name, ir_type, variants_list, is_copy)
        self.uni_order = []
        self._analyze()

    # ------------------------------------------------------------------ Analysis

    def static_depth(self, typ, visiting=frozenset()):
        name = typ['name']
        if name in visiting:
            return None
        key = type_display(typ)
        if key in self._depth_cache:
            cached = self._depth_cache[key]
            if cached is not None or not visiting:
                return cached
        if name in {'I64', 'Bool', 'Unit', 'Text'} or name in OPAQUE_NAMES:
            res = 0
        elif name == 'List':
            inner = self.static_depth(typ['args'][0], visiting)
            res = None if inner is None else 1 + inner
        elif name in self.type_decls:
            decl = self.type_decls[name]
            sub = dict(zip(decl['type_params'], typ['args']))
            nv = visiting | {name}
            best = 0
            if decl['kind'] == 'record':
                for m in decl['members']:
                    d = self.static_depth(subst_type(m['type'], sub), nv)
                    if d is None:
                        res = None
                        break
                    if d > best:
                        best = d
                else:
                    res = 1 + best
            else:
                for m in decl['members']:
                    for p in m['payload']:
                        d = self.static_depth(subst_type(p, sub), nv)
                        if d is None:
                            res = None
                            break
                        if d > best:
                            best = d
                    else:
                        continue
                    break
                else:
                    res = 1 + best
        else:
            # Free type parameter
            res = None
        if res is not None or not visiting:
            self._depth_cache[key] = res
        return res

    def is_typed_type(self, typ):
        d = self.static_depth(typ)
        return d is not None and d <= self.MAX_TYPED_DEPTH

    def _walk_nodes(self, node):
        stack = [node]
        while stack:
            cur = stack.pop()
            yield cur
            for ch in cur.get('children') or ():
                stack.append(ch)

    def _analyze(self):
        self.is_typed_fn = {}
        self.fn_callees = {}
        self.fn_uses_host = {}
        self.spawned_fns = set()
        max_ast = 0
        max_ty = 0
        for name, (_, decl) in self.functions.items():
            body = decl['body']
            ast_d = max_node_depth(body)
            if ast_d > max_ast:
                max_ast = ast_d
            all_types = [m['type'] for m in decl['members']] + [decl['result']]
            callees = set()
            uses_host = bool(decl['effects'])
            for node in self._walk_nodes(body):
                all_types.append(node['type'])
                if node['kind'] == 'call':
                    ck, cname = node['data']['resolved']
                    if ck == 'function':
                        callees.add(cname)
                    elif ck == 'intrinsic' and cname not in PURE_INTRINSICS:
                        uses_host = True
                elif node['kind'] == 'spawn':
                    self.spawned_fns.add(node['data']['callee'])
                    uses_host = True
            for t in all_types:
                td = max_type_nesting(t)
                if td > max_ty:
                    max_ty = td
            self.fn_callees[name] = callees
            self.fn_uses_host[name] = uses_host
            self.is_typed_fn[name] = (
                not decl['type_params']
                and all(self.is_typed_type(t) for t in all_types)
            )
        # Fixed-point for pure_fast: typed, no host/checkpoint calls, and all callees are pure_fast.
        self.pure_fast = {
            name: (self.is_typed_fn[name] and not self.fn_uses_host[name])
            for name in self.functions
        }
        changed = True
        while changed:
            changed = False
            for name, ok in list(self.pure_fast.items()):
                if not ok:
                    continue
                if any(not self.pure_fast.get(c, False) for c in self.fn_callees[name]):
                    self.pure_fast[name] = False
                    changed = True
        # DPS analysis: pure_fast functions returning List<E> whose body has recursive list_concat.
        self.dps_fns = set()
        for name, (_, decl) in self.functions.items():
            if self.pure_fast[name] and decl['result']['name'] == 'List':
                if self._has_self_concat(decl['body'], name) and self._is_dps_expr(decl['body'], name):
                    self.dps_fns.add(name)
        # Fixed-point `&[T]` slice parameter analysis for pure_fast functions: a `List<T>` param
        # used exclusively in slice-reading positions (index, list_len, list_get, list_push,
        # text_join, or forwarded to another `&[T]` param) is passed directly as `&[T]`.
        self.slice_params = {
            name: (
                {i for i, m in enumerate(decl['members']) if m['type']['name'] == 'List'}
                if self.pure_fast[name] else set()
            )
            for name, (_, decl) in self.functions.items()
        }
        changed = True
        while changed:
            changed = False
            for name, (_, decl) in self.functions.items():
                if not self.slice_params[name]:
                    continue
                for i in list(self.slice_params[name]):
                    pname = decl['members'][i]['name']
                    if self._used_non_slice(decl['body'], pname):
                        self.slice_params[name].remove(i)
                        changed = True
        # Self-TCO analysis for non-DPS pure_fast functions: loop-transform tail self-calls.
        # Non-Copy, non-slice params updated across tail self-calls are promoted to owned (`T`).
        self.tco_fns = set()
        self.owned_params = {name: set() for name in self.functions}
        self.tco_invariant = {}
        for name, (_, decl) in self.functions.items():
            if not self.pure_fast[name] or name in self.dps_fns:
                continue
            tail_calls = []
            self._collect_tail_self_calls(decl['body'], name, frozenset(), tail_calls)
            if not tail_calls:
                continue
            ok = True
            invariant = set()
            owned = set()
            for i, m in enumerate(decl['members']):
                if self.is_copy_type(m['type']):
                    continue
                is_inv = all(
                    (ch['kind'] == 'name' and ch['data'] == m['name'] and m['name'] not in shadowed)
                    for chs, shadowed in tail_calls
                    for ch in (chs[i],)
                )
                if is_inv:
                    invariant.add(i)
                elif i in self.slice_params[name]:
                    # Cannot rebind a `&[T]` parameter to a loop-local slice.
                    ok = False
                    break
                else:
                    owned.add(i)
            if ok:
                self.tco_fns.add(name)
                self.tco_invariant[name] = invariant
                self.owned_params[name] = owned
        has_erased = any(not ok for ok in self.is_typed_fn.values())
        self.large_stack = (max_ast > 48) or (max_ty > 32) or has_erased

    def _used_non_slice(self, node, pname):
        k = node['kind']
        if k == 'name':
            return node['data'] == pname
        if k == 'block':
            for b, ch in zip(node['data'], node['children']):
                if self._used_non_slice(ch, pname):
                    return True
                if b['name'] == pname:
                    return False
            return self._used_non_slice(node['children'][-1], pname)
        if k == 'match':
            if self._used_non_slice(node['children'][0], pname):
                return True
            for pat, arm in zip(node['data'], node['children'][1:]):
                if pname in pat['bindings']:
                    continue
                if self._used_non_slice(arm, pname):
                    return True
            return False
        if k == 'index':
            ch0, ch1 = node['children']
            if ch0['kind'] == 'name' and ch0['data'] == pname:
                return self._used_non_slice(ch1, pname)
            return self._used_non_slice(ch0, pname) or self._used_non_slice(ch1, pname)
        if k == 'call':
            ck, cname = node['data']['resolved']
            chs = node['children']
            if ck == 'intrinsic' and cname in {'list_len', 'list_get', 'list_push', 'text_join'}:
                if chs and chs[0]['kind'] == 'name' and chs[0]['data'] == pname:
                    return any(self._used_non_slice(ch, pname) for ch in chs[1:])
                return any(self._used_non_slice(ch, pname) for ch in chs)
            if ck == 'function' and cname in self.slice_params:
                sp = self.slice_params[cname]
                for ci, ch in enumerate(chs):
                    if ci in sp and ch['kind'] == 'name' and ch['data'] == pname:
                        continue
                    if self._used_non_slice(ch, pname):
                        return True
                return False
        return any(self._used_non_slice(ch, pname) for ch in node.get('children') or ())

    def _collect_tail_self_calls(self, node, fn_name, shadowed, out):
        k = node['kind']
        if k == 'call' and node['data']['resolved'] == ['function', fn_name]:
            out.append((node['children'], shadowed))
            return
        if k == 'block':
            sh = set(shadowed)
            for b in node['data']:
                sh.add(b['name'])
            self._collect_tail_self_calls(node['children'][-1], fn_name, frozenset(sh), out)
        elif k == 'if':
            self._collect_tail_self_calls(node['children'][1], fn_name, shadowed, out)
            self._collect_tail_self_calls(node['children'][2], fn_name, shadowed, out)
        elif k == 'match':
            for pat, arm in zip(node['data'], node['children'][1:]):
                sh = shadowed | frozenset(pat['bindings'])
                self._collect_tail_self_calls(arm, fn_name, sh, out)
        elif k == 'binary' and node['data'] in {'&&', '||'}:
            self._collect_tail_self_calls(node['children'][1], fn_name, shadowed, out)

    def _refs_free(self, node, vname):
        k = node['kind']
        if k == 'name':
            return node['data'] == vname
        if k == 'block':
            for b, ch in zip(node['data'], node['children']):
                if self._refs_free(ch, vname):
                    return True
                if b['name'] == vname:
                    return False
            return self._refs_free(node['children'][-1], vname)
        if k == 'match':
            if self._refs_free(node['children'][0], vname):
                return True
            for pat, arm in zip(node['data'], node['children'][1:]):
                if vname in pat['bindings']:
                    continue
                if self._refs_free(arm, vname):
                    return True
            return False
        return any(self._refs_free(ch, vname) for ch in node.get('children') or ())

    def _is_dead_after(self, vname, rem_bindings, rem_children, tail_node):
        for b, ch in zip(rem_bindings, rem_children):
            if self._refs_free(ch, vname):
                return False
            if b['name'] == vname:
                return True
        return not self._refs_free(tail_node, vname)

    def _match_1byte_ascii_replace(self, node):
        if (node['kind'] == 'call'
                and node['data']['resolved'] == ['intrinsic', 'text_join']
                and node['children'][0]['kind'] == 'call'
                and node['children'][0]['data']['resolved'] == ['intrinsic', 'text_split']):
            sp = node['children'][0]
            sep_node = sp['children'][1]
            rep_node = node['children'][1]
            if (sep_node['kind'] == 'literal' and isinstance(sep_node['data'], str)
                    and rep_node['kind'] == 'literal' and isinstance(rep_node['data'], str)):
                sep_b = sep_node['data'].encode('utf-8')
                rep_b = rep_node['data'].encode('utf-8')
                if len(sep_b) == 1 and len(rep_b) == 1 and sep_b[0] < 128 and rep_b[0] < 128:
                    return (sp['children'][0], sep_node['data'], rep_node['data'], sp)
        return None

    def byte_table(self, table):
        key = tuple(table)
        idx = self.byte_table_index.get(key)
        if idx is None:
            idx = len(self.byte_tables)
            self.byte_tables.append(key)
            self.byte_table_index[key] = idx
        return 'BYTE_MAP_' + str(idx)

    def _has_self_concat(self, node, fn_name):
        for cur in self._walk_nodes(node):
            if cur['kind'] == 'call' and cur['data']['resolved'] == ['intrinsic', 'list_concat']:
                for ch in cur['children']:
                    if ch['kind'] == 'call' and ch['data']['resolved'] == ['function', fn_name]:
                        return True
        return False

    def _is_dps_expr(self, node, fn_name):
        k = node['kind']
        if k == 'list':
            return True
        if k == 'if':
            return self._is_dps_expr(node['children'][1], fn_name) and self._is_dps_expr(node['children'][2], fn_name)
        if k == 'block':
            return self._is_dps_expr(node['children'][-1], fn_name)
        if k == 'match':
            return all(self._is_dps_expr(arm, fn_name) for arm in node['children'][1:])
        if k == 'call':
            ck, cname = node['data']['resolved']
            if ck == 'function' and cname == fn_name:
                return True
            if ck == 'intrinsic' and cname in {'list_concat', 'list_push'}:
                return True
        # Any other List<E> expression can still be appended via extend_from_slice.
        return True

    # ------------------------------------------------------------------ Helpers & tables

    def fresh(self):
        self.counter += 1
        return 'v' + str(self.counter)

    def span_idx(self, span):
        key = (span['module'], span['line'], span['column'], span['offset'])
        idx = self.span_index.get(key)
        if idx is None:
            idx = len(self.spans)
            self.spans.append(span)
            self.span_index[key] = idx
        return idx

    def at(self, span):
        return '&SPANS[' + str(self.span_idx(span)) + ']'

    def fuel_group(self, indices):
        key = tuple(indices)
        idx = self.fuel_group_index.get(key)
        if idx is None:
            idx = len(self.fuel_groups)
            self.fuel_groups.append(key)
            self.fuel_group_index[key] = idx
        return 'FUEL_G' + str(idx)

    def flush_fuel(self, pending, lines, fuel_ref):
        if not pending:
            return
        if len(pending) == 1:
            lines.append('typed::spend(' + fuel_ref + ',&SPANS[' + str(pending[0]) + '])?;')
        else:
            grp = self.fuel_group(pending)
            lines.append('typed::spend_group(' + fuel_ref + ',&' + grp + ',&SPANS)?;')
        pending.clear()

    def intern_name(self, name):
        idx = self.name_index.get(name)
        if idx is None:
            idx = len(self.names)
            self.names.append(name)
            self.name_index[name] = idx
        return 'NAMES[' + str(idx) + ']'

    def typ(self, typ):
        """An owned instantiated Type: a static clone when closed, substituted otherwise."""
        if mentions(typ, self.params):
            return rust_type(typ) + '.substitute(&sub)'
        key = json.dumps(typ, sort_keys=True)
        idx = self.type_index.get(key)
        if idx is None:
            idx = len(self.types)
            self.types.append(key)
            self.type_index[key] = idx
        return 'TYPES[' + str(idx) + '].clone()'

    def typ_ref(self, typ):
        """A borrowed instantiated Type (no allocation when closed)."""
        owned = self.typ(typ)
        return '&' + owned[:-len('.clone()')] if owned.endswith('.clone()') and owned.startswith('TYPES[') else '&' + owned

    def type_list(self, typs):
        """A borrowed instantiated type-argument list (`&[Type]`), static when every type is closed."""
        if any(mentions(t, self.params) for t in typs):
            return '&' + rust_vec(rust_type(t) + '.substitute(&sub)' for t in typs)
        key = json.dumps(typs, sort_keys=True)
        idx = self.type_list_index.get(key)
        if idx is None:
            idx = len(self.type_lists)
            self.type_lists.append(key)
            self.type_list_index[key] = idx
        return '&TYPE_ARGS[' + str(idx) + ']'

    # ------------------------------------------------------------------ Typed Rust type registry

    def is_copy_type(self, typ):
        name = typ['name']
        if name in {'I64', 'Bool', 'Unit'}:
            return True
        if name in {'Text', 'List'} or name in OPAQUE_NAMES:
            return False
        key = type_display(typ)
        self.rust_typed(typ)
        if key in self.rec_defs:
            return self.rec_defs[key][3]
        if key in self.uni_defs:
            return self.uni_defs[key][3]
        return False

    def rust_typed(self, typ):
        name = typ['name']
        if name == 'I64':
            return 'i64'
        if name == 'Bool':
            return 'bool'
        if name == 'Unit':
            return '()'
        if name == 'Text':
            return 'TextValue'
        if name in OPAQUE_NAMES:
            return 'OpaqueHandle'
        if name == 'List':
            return 'TypedList<' + self.rust_typed(typ['args'][0]) + '>'
        key = type_display(typ)
        decl = self.type_decls[name]
        if decl['kind'] == 'record':
            if key not in self.rec_defs:
                sname = 'Rec_' + str(len(self.rec_order))
                sub = dict(zip(decl['type_params'], typ['args']))
                fields = [(m['name'], subst_type(m['type'], sub)) for m in decl['members']]
                # Reserve slot before recursing on field types for deterministic numbering.
                self.rec_defs[key] = (sname, typ, fields, False)
                self.rec_order.append(key)
                all_copy = all(self.is_copy_type(ft) for _, ft in fields)
                self.rec_defs[key] = (sname, typ, fields, all_copy)
            return self.rec_defs[key][0]
        if key not in self.uni_defs:
            ename = 'Uni_' + str(len(self.uni_order))
            sub = dict(zip(decl['type_params'], typ['args']))
            variants = [(m['name'], [subst_type(p, sub) for p in m['payload']]) for m in decl['members']]
            self.uni_defs[key] = (ename, typ, variants, False)
            self.uni_order.append(key)
            all_copy = all(self.is_copy_type(pt) for _, ps in variants for pt in ps)
            self.uni_defs[key] = (ename, typ, variants, all_copy)
        return self.uni_defs[key][0]

    def rust_param_type(self, typ):
        rt = self.rust_typed(typ)
        return rt if self.is_copy_type(typ) else '&' + rt

    def emit_from_json(self, typ, expr, at, depth, allow_opaque):
        name = typ['name']
        ao = 'true' if allow_opaque else 'false'
        if name == 'I64':
            return 'typed::from_json_i64(' + expr + ',' + at + ',' + depth + ')'
        if name == 'Bool':
            return 'typed::from_json_bool(' + expr + ',' + at + ',' + depth + ')'
        if name == 'Unit':
            return 'typed::from_json_unit(' + expr + ',' + at + ',' + depth + ')'
        if name == 'Text':
            return 'typed::from_json_text(' + expr + ',' + at + ',' + depth + ')'
        if name in OPAQUE_NAMES:
            return 'typed::from_json_opaque(' + expr + ',' + rust_string(type_display(typ)) + ',' + at + ',' + depth + ',' + ao + ')'
        if name == 'List':
            elem = typ['args'][0]
            if elem['name'] == 'I64':
                return 'typed::from_json_list_i64(' + expr + ',' + at + ',' + depth + ')'
            if elem['name'] == 'Text':
                return 'typed::from_json_list_text(' + expr + ',' + at + ',' + depth + ')'
            inner = self.emit_from_json(elem, '__v', '__at', '__d', allow_opaque)
            return 'typed::from_json_list(' + expr + ',' + rust_string(type_display(typ)) + ',' + at + ',' + depth + ',|__v,__at,__d|' + inner + ')'
        rt = self.rust_typed(typ)
        return rt + '::from_json(' + expr + ',' + at + ',' + depth + ',' + ao + ')'

    def emit_to_json(self, typ, expr):
        name = typ['name']
        if name == 'I64':
            return 'Json::from(' + expr + ')'
        if name == 'Bool':
            return 'Json::from(' + expr + ')'
        if name == 'Unit':
            return 'Json::Null'
        if name == 'Text':
            return 'Json::from((' + expr + ').as_str())'
        if name in OPAQUE_NAMES:
            return 'typed::to_json_opaque(' + rust_string(type_display(typ)) + ',&' + expr + ')'
        if name == 'List':
            elem = typ['args'][0]
            inner = self.emit_to_json(elem, '*__x' if self.is_copy_type(elem) else '__x')
            return 'typed::to_json_list(&' + expr + ',|__x|' + inner + ')'
        return '(' + expr + ').to_json()'

    def emit_to_val(self, typ, expr):
        name = typ['name']
        if name == 'I64':
            return 'value::integer(' + expr + ')'
        if name == 'Bool':
            return 'value::boolean(' + expr + ')'
        if name == 'Unit':
            return 'value::unit()'
        if name == 'Text':
            return 'Value::Text((' + expr + ').clone())'
        if name in OPAQUE_NAMES:
            return 'value::opaque(' + self.typ(typ) + ',(' + expr + ').as_str())'
        if name == 'List':
            elem = typ['args'][0]
            inner = self.emit_to_val(elem, '*__x' if self.is_copy_type(elem) else '__x')
            return 'typed::to_val_list(&' + expr + ',|__x|' + inner + ')'
        return '(' + expr + ').to_val()'

    def emit_from_val(self, typ, expr):
        name = typ['name']
        if name == 'I64':
            return 'value::as_i64(' + expr + ')'
        if name == 'Bool':
            return 'value::as_bool(' + expr + ')'
        if name == 'Unit':
            return '()'
        if name == 'Text':
            return 'value::as_text_value(' + expr + ').clone()'
        if name in OPAQUE_NAMES:
            return 'typed::from_val_opaque(' + expr + ')'
        if name == 'List':
            elem = typ['args'][0]
            inner = self.emit_from_val(elem, '__x')
            return 'typed::from_val_list(' + expr + ',|__x|' + inner + ')'
        rt = self.rust_typed(typ)
        return rt + '::from_val(' + expr + ')'

    def emit_type_definitions(self):
        out = []
        # Iterate dynamically because emitting to_val/from_val may register nested types.
        emitted_rec = set()
        emitted_uni = set()
        while len(emitted_rec) < len(self.rec_order) or len(emitted_uni) < len(self.uni_order):
            for key in list(self.rec_order):
                if key in emitted_rec:
                    continue
                emitted_rec.add(key)
                sname, ir_type, fields, is_copy = self.rec_defs[key]
                derive = '#[derive(Copy,Clone,Debug)]' if is_copy else '#[derive(Clone,Debug)]'
                fdefs = ','.join('f_' + str(i) + ':' + self.rust_typed(ft) for i, (_, ft) in enumerate(fields))
                # to_json
                to_json_fields = ''.join(
                    '__m.insert(' + rust_string(fn) + '.into(),' + self.emit_to_json(ft, 'self.f_' + str(i)) + ');'
                    for i, (fn, ft) in enumerate(fields)
                )
                # from_json
                fnames = ','.join(rust_string(fn) for fn, _ in fields)
                from_json_fields = ','.join(
                    'f_' + str(i) + ':' + self.emit_from_json(ft, '&__fs[' + rust_string(fn) + ']', 'at', 'depth+1', False) + '?'
                    for i, (fn, ft) in enumerate(fields)
                )
                from_json_fields_op = ','.join(
                    'f_' + str(i) + ':' + self.emit_from_json(ft, '&__fs[' + rust_string(fn) + ']', 'at', 'depth+1', True) + '?'
                    for i, (fn, ft) in enumerate(fields)
                )
                # to_val / from_val
                ty_expr = self.typ(ir_type)
                to_val_fields = ','.join(
                    '(' + self.intern_name(fn) + '.clone(),' + self.emit_to_val(ft, 'self.f_' + str(i)) + ')'
                    for i, (fn, ft) in enumerate(fields)
                )
                from_val_fields = ','.join(
                    'f_' + str(i) + ':' + self.emit_from_val(ft, '&__r.fields[' + rust_string(fn) + ']')
                    for i, (fn, ft) in enumerate(fields)
                )
                out.append(
                    derive + ' struct ' + sname + '{' + fdefs + '}'
                    'impl PoolElem for ' + sname + '{}'
                    'impl ' + sname + '{'
                    '#[inline] fn to_json(&self)->Json{let mut __m=serde_json::Map::new();' + to_json_fields +
                    'let mut __o=serde_json::Map::new();__o.insert("$type".into(),Json::from(' + rust_string(key) + '));__o.insert("fields".into(),Json::Object(__m));Json::Object(__o)}'
                    'fn from_json(v:&Json,at:&Span,depth:usize,allow_opaque:bool)->NResult<Self>{'
                    'typed::check_depth(depth,at)?;'
                    'if v.get("$type").and_then(Json::as_str)!=Some(' + rust_string(key) + ')||!typed::json_fields_equal(v,&["$type","fields"]){return Err(typed::err_input_type(' + rust_string(key) + ',at));}'
                    'let __fs=&v["fields"];'
                    'if !typed::json_fields_equal(__fs,&[' + fnames + ']){return Err(typed::err_input_type(' + rust_string(key) + ',at));}'
                    'if allow_opaque{Ok(Self{' + from_json_fields_op + '})}else{Ok(Self{' + from_json_fields + '})}}'
                    'fn to_val(&self)->Val{value::record(' + ty_expr + ',BTreeMap::from([' + to_val_fields + ']))}'
                    'fn from_val(v:&Val)->Self{if let Value::Record(__r)=v{Self{' + from_val_fields + '}}else{unreachable!("verified record")}}'
                    '}'
                )
            for key in list(self.uni_order):
                if key in emitted_uni:
                    continue
                emitted_uni.add(key)
                ename, ir_type, variants, is_copy = self.uni_defs[key]
                derive = '#[derive(Copy,Clone,Debug)]' if is_copy else '#[derive(Clone,Debug)]'
                vdefs = []
                to_json_arms = []
                from_json_arms_no = []
                from_json_arms_op = []
                to_val_arms = []
                from_val_arms = []
                ty_expr = self.typ(ir_type)
                for vi, (vname, ps) in enumerate(variants):
                    vtag = 'V_' + str(vi)
                    if ps:
                        vdefs.append(vtag + '(' + ','.join(self.rust_typed(p) for p in ps) + ')')
                        pvars = ['__p' + str(j) for j in range(len(ps))]
                        pat = 'Self::' + vtag + '(' + ','.join(pvars) + ')'
                        tj_items = ','.join(
                            self.emit_to_json(p, '*' + pv if self.is_copy_type(p) else pv)
                            for p, pv in zip(ps, pvars)
                        )
                        tv_items = ','.join(
                            self.emit_to_val(p, '*' + pv if self.is_copy_type(p) else pv)
                            for p, pv in zip(ps, pvars)
                        )
                        fj_no = ','.join(
                            self.emit_from_json(p, '&__xs[' + str(j) + ']', 'at', 'depth+1', False) + '?'
                            for j, p in enumerate(ps)
                        )
                        fj_op = ','.join(
                            self.emit_from_json(p, '&__xs[' + str(j) + ']', 'at', 'depth+1', True) + '?'
                            for j, p in enumerate(ps)
                        )
                        fv_items = ','.join(
                            self.emit_from_val(p, '&__u.values[' + str(j) + ']')
                            for j, p in enumerate(ps)
                        )
                        to_json_arms.append(pat + '=>(' + rust_string(vname) + ',Vec::from([' + tj_items + ']))')
                        to_val_arms.append(pat + '=>value::tagged(' + ty_expr + ',' + rust_string(vname) + ',Vec::from([' + tv_items + ']))')
                        from_json_arms_no.append(rust_string(vname) + ' if __xs.len()==' + str(len(ps)) + '=>Ok(Self::' + vtag + '(' + fj_no + '))')
                        from_json_arms_op.append(rust_string(vname) + ' if __xs.len()==' + str(len(ps)) + '=>Ok(Self::' + vtag + '(' + fj_op + '))')
                        from_val_arms.append(rust_string(vname) + '=>Self::' + vtag + '(' + fv_items + ')')
                    else:
                        vdefs.append(vtag)
                        to_json_arms.append('Self::' + vtag + '=>(' + rust_string(vname) + ',Vec::new())')
                        to_val_arms.append('Self::' + vtag + '=>value::tagged(' + ty_expr + ',' + rust_string(vname) + ',Vec::new())')
                        from_json_arms_no.append(rust_string(vname) + ' if __xs.is_empty()=>Ok(Self::' + vtag + ')')
                        from_json_arms_op.append(rust_string(vname) + ' if __xs.is_empty()=>Ok(Self::' + vtag + ')')
                        from_val_arms.append(rust_string(vname) + '=>Self::' + vtag)
                op_arms = ','.join(from_json_arms_op + ['_=>Err(typed::err_input_type(' + rust_string(key) + ',at))'])
                no_arms = ','.join(from_json_arms_no + ['_=>Err(typed::err_input_type(' + rust_string(key) + ',at))'])
                fv_arms = ','.join(from_val_arms + ['_=>unreachable!("verified union tag")'])
                out.append(
                    derive + ' enum ' + ename + '{' + ','.join(vdefs) + '}'
                    'impl PoolElem for ' + ename + '{}'
                    'impl ' + ename + '{'
                    '#[inline] fn to_json(&self)->Json{let (__tag,__vals):(&str,Vec<Json>)=match self{' + ','.join(to_json_arms) + '};'
                    'let mut __o=serde_json::Map::new();__o.insert("$type".into(),Json::from(' + rust_string(key) + '));__o.insert("tag".into(),Json::from(__tag));__o.insert("values".into(),Json::Array(__vals));Json::Object(__o)}'
                    'fn from_json(v:&Json,at:&Span,depth:usize,allow_opaque:bool)->NResult<Self>{'
                    'typed::check_depth(depth,at)?;'
                    'if v.get("$type").and_then(Json::as_str)!=Some(' + rust_string(key) + ')||!typed::json_fields_equal(v,&["$type","tag","values"]){return Err(typed::err_input_type(' + rust_string(key) + ',at));}'
                    'let (Some(__tag),Some(__xs))=(v["tag"].as_str(),v["values"].as_array()) else{return Err(typed::err_input_type(' + rust_string(key) + ',at));};'
                    'if allow_opaque{match __tag{' + op_arms + '}}'
                    'else{match __tag{' + no_arms + '}}}'
                    'fn to_val(&self)->Val{match self{' + ','.join(to_val_arms) + '}}'
                    'fn from_val(v:&Val)->Self{if let Value::Union(__u)=v{match __u.tag.as_str(){' + fv_arms + '}}else{unreachable!("verified union")}}'
                    '}'
                )
        return out

    # ------------------------------------------------------------------ Typed expression codegen

    def _fuel_expr(self, pure_fast):
        return 'fuel' if pure_fast else '&mut ctx.fuel'

    def _max_depth_expr(self, pure_fast):
        return 'max_depth' if pure_fast else 'ctx.max_depth'

    def _borrow_slice(self, node, env, effects, pure_fast, lines, pending):
        """Evaluate a `List<T>` node directly to `&[T]` (zero indirection for slice params)."""
        if node['kind'] == 'name' and env[node['data']][2] == 'slice':
            pending.append(self.span_idx(node['at']))
            return env[node['data']][0]
        xs_ref = self._borrow_typed(node, env, effects, pure_fast, lines, pending)
        return '(' + xs_ref + ').as_slice()'

    def _borrow_typed(self, node, env, effects, pure_fast, lines, pending):
        """Evaluate `node` to a borrowed reference `&T` (avoiding `.clone()` on names & indexed elements)."""
        ty = node['type']
        if self.is_copy_type(ty):
            return self._eval_typed(node, env, effects, pure_fast, lines, pending)
        k = node['kind']
        if k == 'name':
            pending.append(self.span_idx(node['at']))
            rvar, _, mode = env[node['data']]
            return rvar if mode == 'ref' else '&' + rvar
        if k == 'literal' and ty['name'] == 'Text':
            pending.append(self.span_idx(node['at']))
            return '&TextValue::from_static(' + rust_string(node['data']) + ')'
        if k == 'index':
            at_idx = self.span_idx(node['at'])
            pending.append(at_idx)
            sl = self._borrow_slice(node['children'][0], env, effects, pure_fast, lines, pending)
            idx_val = self._eval_typed(node['children'][1], env, effects, pure_fast, lines, pending)
            self.flush_fuel(pending, lines, self._fuel_expr(pure_fast))
            tmp = self.fresh()
            lines.append('let ' + tmp + '=typed::index_ref(' + sl + ',' + idx_val + ',&SPANS[' + str(at_idx) + '])?;')
            return tmp
        val = self._eval_typed(node, env, effects, pure_fast, lines, pending)
        tmp = self.fresh()
        lines.append('let ' + tmp + '=' + val + ';')
        return '&' + tmp

    def _emit_block_bindings(self, bindings, exprs, tail_node, env, effects, pure_fast, lines, pending):
        """Emit block `let` bindings with dead-local FBIP and fused 1-byte ASCII replace chains."""
        scope = dict(env)
        fuel_ref = self._fuel_expr(pure_fast)
        i = 0
        n = len(bindings)
        while i < n:
            m0 = self._match_1byte_ascii_replace(exprs[i])
            if m0 is not None:
                # Try extending into a consecutive dead-local chain of 1-byte ASCII replacements.
                chain = [(bindings[i], exprs[i], m0)]
                j = i + 1
                while j < n:
                    prev_name = chain[-1][0]['name']
                    if not self._is_dead_after(prev_name, bindings[j + 1:], exprs[j + 1:], tail_node):
                        break
                    mj = self._match_1byte_ascii_replace(exprs[j])
                    if mj is None or mj[0]['kind'] != 'name' or mj[0]['data'] != prev_name:
                        break
                    chain.append((bindings[j], exprs[j], mj))
                    j += 1
                if len(chain) >= 2:
                    src0, sep0, rep0, sp0 = m0
                    tbl = list(range(256))
                    for _, _, (_, ss, rs, _) in chain:
                        sb, rb = ord(ss), ord(rs)
                        for b in range(256):
                            if tbl[b] == sb:
                                tbl[b] = rb
                    tname = self.byte_table(tbl)
                    # Evaluate src0 with exact pre-src0 fuel order: join0, split0, src0...
                    pending.append(self.span_idx(exprs[i]['at']))
                    pending.append(self.span_idx(sp0['at']))
                    can_move = False
                    if src0['kind'] == 'name':
                        pending.append(self.span_idx(src0['at']))
                        rvar, _, mode = scope[src0['data']]
                        if mode == 'val' and self._is_dead_after(src0['data'], bindings[j:], exprs[j:], tail_node):
                            s0_var = rvar
                            s0_ref = '&' + rvar
                            can_move = True
                        else:
                            s0_ref = rvar if mode == 'ref' else '&' + rvar
                            s0_var = None
                    else:
                        s0_val = self._eval_typed(src0, scope, effects, pure_fast, lines, pending)
                        s0_var = self.fresh()
                        lines.append('let ' + s0_var + '=' + s0_val + ';')
                        s0_ref = '&' + s0_var
                        can_move = True
                    # Fast branch: byte_len < 1_000_000 -> flush all chain spans together + single-pass table.
                    fast_lines = []
                    fast_pend = list(pending)
                    fast_pend.append(self.span_idx(sp0['children'][1]['at']))
                    fast_pend.append(self.span_idx(exprs[i]['children'][1]['at']))
                    for _, cexpr, (_, _, _, csp) in chain[1:]:
                        fast_pend.append(self.span_idx(cexpr['at']))
                        fast_pend.append(self.span_idx(csp['at']))
                        fast_pend.append(self.span_idx(csp['children'][0]['at']))
                        fast_pend.append(self.span_idx(csp['children'][1]['at']))
                        fast_pend.append(self.span_idx(cexpr['children'][1]['at']))
                    self.flush_fuel(fast_pend, fast_lines, fuel_ref)
                    if can_move:
                        fast_expr = 'typed::text_replace_bytes_table_owned(' + s0_var + ',&' + tname + ')'
                    else:
                        fast_expr = 'typed::text_replace_bytes_table(' + s0_ref + ',&' + tname + ')'
                    # Slow fallback (>= 1_000_000 bytes): exact step-by-step checks & per-step spans.
                    slow_lines = []
                    slow_pend = list(pending)
                    slow_pend.append(self.span_idx(sp0['children'][1]['at']))
                    self.flush_fuel(slow_pend, slow_lines, fuel_ref)
                    c0 = self.fresh()
                    sp0_at = self.at(sp0['at'])
                    jn0_at = self.at(exprs[i]['at'])
                    slow_lines.append('let ' + c0 + '=typed::text_split_check(' + s0_ref + ',' + rust_string(sep0) + ',' + sp0_at + ')?;')
                    slow_pend.append(self.span_idx(exprs[i]['children'][1]['at']))
                    self.flush_fuel(slow_pend, slow_lines, fuel_ref)
                    cur_var = self.fresh()
                    if can_move:
                        slow_lines.append('let ' + cur_var + '=typed::text_join_after_split_owned(' + s0_var + ',' + rust_string(sep0) + ',' + c0 + ',' + rust_string(rep0) + ',' + jn0_at + ')?;')
                    else:
                        slow_lines.append('let ' + cur_var + '=typed::text_join_after_split(' + s0_ref + ',' + rust_string(sep0) + ',' + c0 + ',' + rust_string(rep0) + ',' + jn0_at + ')?;')
                    for _, cexpr, (_, ss, rs, csp) in chain[1:]:
                        slow_pend.append(self.span_idx(cexpr['at']))
                        slow_pend.append(self.span_idx(csp['at']))
                        slow_pend.append(self.span_idx(csp['children'][0]['at']))
                        slow_pend.append(self.span_idx(csp['children'][1]['at']))
                        self.flush_fuel(slow_pend, slow_lines, fuel_ref)
                        ck = self.fresh()
                        slow_lines.append('let ' + ck + '=typed::text_split_check(&' + cur_var + ',' + rust_string(ss) + ',' + self.at(csp['at']) + ')?;')
                        slow_pend.append(self.span_idx(cexpr['children'][1]['at']))
                        self.flush_fuel(slow_pend, slow_lines, fuel_ref)
                        nxt_var = self.fresh()
                        slow_lines.append('let ' + nxt_var + '=typed::text_join_after_split_owned(' + cur_var + ',' + rust_string(ss) + ',' + ck + ',' + rust_string(rs) + ',' + self.at(cexpr['at']) + ')?;')
                        cur_var = nxt_var
                    pending.clear()
                    out_var = self.fresh()
                    lines.append(
                        'let ' + out_var + '=if (' + s0_ref + ').byte_len()<1_000_000{'
                        + ''.join(fast_lines) + fast_expr
                        + '}else{' + ''.join(slow_lines) + cur_var + '};'
                    )
                    scope[bindings[j - 1]['name']] = (out_var, exprs[j - 1]['type'], 'val')
                    i = j
                    continue
            # Single dead-local FBIP `let v = text_join(text_split(dead_var, sep), rep)`.
            ch = exprs[i]
            if (ch['kind'] == 'call'
                    and ch['data']['resolved'] == ['intrinsic', 'text_join']
                    and ch['children'][0]['kind'] == 'call'
                    and ch['children'][0]['data']['resolved'] == ['intrinsic', 'text_split']
                    and ch['children'][0]['children'][0]['kind'] == 'name'):
                sp_node = ch['children'][0]
                src_name = sp_node['children'][0]['data']
                rvar, _, mode = scope[src_name]
                if (mode == 'val'
                        and not self._refs_free(sp_node['children'][1], src_name)
                        and not self._refs_free(ch['children'][1], src_name)
                        and self._is_dead_after(src_name, bindings[i + 1:], exprs[i + 1:], tail_node)):
                    pending.append(self.span_idx(ch['at']))
                    pending.append(self.span_idx(sp_node['at']))
                    pending.append(self.span_idx(sp_node['children'][0]['at']))
                    sep_ref = self._borrow_typed(sp_node['children'][1], scope, effects, pure_fast, lines, pending)
                    self.flush_fuel(pending, lines, fuel_ref)
                    cnt = self.fresh()
                    lines.append('let ' + cnt + '=typed::text_split_check(&' + rvar + ',(' + sep_ref + ').as_str(),' + self.at(sp_node['at']) + ')?;')
                    rep_ref = self._borrow_typed(ch['children'][1], scope, effects, pure_fast, lines, pending)
                    self.flush_fuel(pending, lines, fuel_ref)
                    tmp = self.fresh()
                    lines.append('let ' + tmp + '=typed::text_join_after_split_owned(' + rvar + ',(' + sep_ref + ').as_str(),' + cnt + ',(' + rep_ref + ').as_str(),' + self.at(ch['at']) + ')?;')
                    scope[bindings[i]['name']] = (tmp, ch['type'], 'val')
                    i += 1
                    continue
            val = self._eval_typed(ch, scope, effects, pure_fast, lines, pending)
            tmp = self.fresh()
            lines.append('let ' + tmp + '=' + val + ';')
            scope[bindings[i]['name']] = (tmp, ch['type'], 'val')
            i += 1
        return scope

    def _eval_typed(self, node, env, effects, pure_fast, lines, pending):
        """Evaluate `node` into an owned typed Rust expression, emitting statements into `lines`."""
        k, data, children, ty = node['kind'], node['data'], node['children'], node['type']
        sidx = self.span_idx(node['at'])
        at = '&SPANS[' + str(sidx) + ']'
        fuel_ref = self._fuel_expr(pure_fast)
        pending.append(sidx)

        def ev(ch, scope=env):
            v = self._eval_typed(ch, scope, effects, pure_fast, lines, pending)
            # Materialize complex/fallible expressions into locals to lock left-to-right eval order.
            if ch['kind'] in {'literal', 'name'}:
                return v
            tmp = self.fresh()
            lines.append('let ' + tmp + '=' + v + ';')
            return tmp

        if k == 'literal':
            if data is None:
                return '()'
            if type(data) is bool:
                return 'true' if data else 'false'
            if type(data) is int:
                return str(data) + 'i64'
            return 'TextValue::from_static(' + rust_string(data) + ')'
        if k == 'name':
            rvar, _, _ = env[data]
            if self.is_copy_type(ty):
                return rvar
            return rvar + '.clone()'
        if k == 'block':
            scope = self._emit_block_bindings(data, children[:-1], children[-1], env, effects, pure_fast, lines, pending)
            return self._eval_typed(children[-1], scope, effects, pure_fast, lines, pending)
        if k == 'list':
            elem_rt = self.rust_typed(ty['args'][0])
            if not children:
                return 'TypedList::<' + elem_rt + '>::empty()'
            items = [ev(ch) for ch in children]
            if len(items) == 1:
                return 'TypedList::<' + elem_rt + '>::from_single(' + items[0] + ')'
            return 'TypedList::<' + elem_rt + '>::from_vec(Vec::from([' + ','.join(items) + ']))'
        if k == 'record':
            sname = self.rust_typed(ty)
            _, _, decl_fields, _ = self.rec_defs[type_display(ty)]
            # Evaluate fields strictly in source order!
            evaluated = {}
            for fname, ch in zip(data['fields'], children):
                evaluated[fname] = ev(ch)
            inits = ','.join('f_' + str(i) + ':' + evaluated[fn] for i, (fn, _) in enumerate(decl_fields))
            return sname + '{' + inits + '}'
        if k == 'field':
            rec_ref = self._borrow_typed(children[0], env, effects, pure_fast, lines, pending)
            rec_ty = children[0]['type']
            self.rust_typed(rec_ty)
            _, _, decl_fields, _ = self.rec_defs[type_display(rec_ty)]
            fidx = next(i for i, (fn, _) in enumerate(decl_fields) if fn == data)
            access = '(' + rec_ref + ').f_' + str(fidx)
            return access if self.is_copy_type(ty) else access + '.clone()'
        if k == 'index':
            sl = self._borrow_slice(children[0], env, effects, pure_fast, lines, pending)
            idx_val = ev(children[1])
            self.flush_fuel(pending, lines, fuel_ref)
            helper = 'typed::index_copy' if self.is_copy_type(ty) else 'typed::index_clone'
            return helper + '(' + sl + ',' + idx_val + ',' + at + ')?'
        if k == 'unary':
            a = ev(children[0])
            if data == '!':
                return '!(' + a + ')'
            self.flush_fuel(pending, lines, fuel_ref)
            return 'typed::neg(' + a + ',' + at + ')?'
        if k == 'binary':
            if data in {'&&', '||'}:
                a = ev(children[0])
                self.flush_fuel(pending, lines, fuel_ref)
                b_lines = []
                b_pending = []
                b_res = self._eval_typed(children[1], env, effects, pure_fast, b_lines, b_pending)
                self.flush_fuel(b_pending, b_lines, fuel_ref)
                b_block = '{' + ''.join(b_lines) + b_res + '}'
                if data == '&&':
                    return 'if ' + a + b_block + 'else{false}'
                return 'if ' + a + '{true}else' + b_block
            if data in TYPED_ARITH_FN:
                a = ev(children[0])
                b = ev(children[1])
                if (data in {'/', '%'}
                        and children[1]['kind'] == 'literal'
                        and type(children[1]['data']) is int
                        and children[1]['data'] not in (0, -1)):
                    return '((' + a + ')' + data + '(' + b + '))'
                self.flush_fuel(pending, lines, fuel_ref)
                return 'typed::' + TYPED_ARITH_FN[data] + '(' + a + ',' + b + ',' + at + ')?'
            # Comparison on I64, Bool, or Text
            op_ty = children[0]['type']
            if op_ty['name'] == 'Text':
                # Fast path: `x == ""` / `x != ""` without cloning
                if data in {'==', '!='} and children[1]['kind'] == 'literal' and children[1]['data'] == '':
                    a_ref = self._borrow_typed(children[0], env, effects, pure_fast, lines, pending)
                    pending.append(self.span_idx(children[1]['at']))
                    return '(' + a_ref + ').is_empty()' if data == '==' else '!(' + a_ref + ').is_empty()'
                a_ref = self._borrow_typed(children[0], env, effects, pure_fast, lines, pending)
                b_ref = self._borrow_typed(children[1], env, effects, pure_fast, lines, pending)
                return '(' + a_ref + ') ' + data + ' (' + b_ref + ')'
            a = ev(children[0])
            b = ev(children[1])
            return '((' + a + ')' + data + '(' + b + '))'
        if k == 'if':
            cond = ev(children[0])
            self.flush_fuel(pending, lines, fuel_ref)
            t_lines, t_pend = [], []
            t_res = self._eval_typed(children[1], env, effects, pure_fast, t_lines, t_pend)
            self.flush_fuel(t_pend, t_lines, fuel_ref)
            e_lines, e_pend = [], []
            e_res = self._eval_typed(children[2], env, effects, pure_fast, e_lines, e_pend)
            self.flush_fuel(e_pend, e_lines, fuel_ref)
            return 'if ' + cond + '{' + ''.join(t_lines) + t_res + '}else{' + ''.join(e_lines) + e_res + '}'
        if k == 'match':
            scru_ty = children[0]['type']
            if scru_ty['name'] == 'Bool':
                scru = ev(children[0])
                self.flush_fuel(pending, lines, fuel_ref)
                arm_code = {}
                for pat, body in zip(data, children[1:]):
                    a_lines, a_pend = [], []
                    a_res = self._eval_typed(body, env, effects, pure_fast, a_lines, a_pend)
                    self.flush_fuel(a_pend, a_lines, fuel_ref)
                    arm_code[pat['name'].split('::')[-1]] = '{' + ''.join(a_lines) + a_res + '}'
                return 'if ' + scru + arm_code['true'] + 'else' + arm_code['false']
            if scru_ty['name'] == 'List':
                scru_ref = self._borrow_typed(children[0], env, effects, pure_fast, lines, pending)
                self.flush_fuel(pending, lines, fuel_ref)
                elem_ty = scru_ty['args'][0]
                nil_code = cons_code = ''
                for pat, body in zip(data, children[1:]):
                    tag = pat['name'].split('::')[-1]
                    scope = dict(env)
                    a_lines, a_pend = [], []
                    if tag == 'cons':
                        hvar = self.fresh()
                        tvar = self.fresh()
                        head_expr = '(' + scru_ref + ').as_slice()[0]' + ('' if self.is_copy_type(elem_ty) else '.clone()')
                        a_lines.append('let ' + hvar + '=' + head_expr + ';let ' + tvar + '=(' + scru_ref + ').tail();')
                        scope[pat['bindings'][0]] = (hvar, elem_ty, 'val')
                        scope[pat['bindings'][1]] = (tvar, scru_ty, 'val')
                    a_res = self._eval_typed(body, scope, effects, pure_fast, a_lines, a_pend)
                    self.flush_fuel(a_pend, a_lines, fuel_ref)
                    block = '{' + ''.join(a_lines) + a_res + '}'
                    if tag == 'nil':
                        nil_code = block
                    else:
                        cons_code = block
                return 'if (' + scru_ref + ').is_empty()' + nil_code + 'else' + cons_code
            # Closed union match!
            scru_ref = self._borrow_typed(children[0], env, effects, pure_fast, lines, pending)
            self.flush_fuel(pending, lines, fuel_ref)
            ename = self.rust_typed(scru_ty)
            _, _, variants, _ = self.uni_defs[type_display(scru_ty)]
            vmap = {vn: (vi, ps) for vi, (vn, ps) in enumerate(variants)}
            arms = []
            for pat, body in zip(data, children[1:]):
                short = pat['name'].split('::')[-1]
                vi, ps = vmap[short]
                scope = dict(env)
                pvars = []
                for bname, pt in zip(pat['bindings'], ps):
                    pv = self.fresh()
                    pvars.append(pv)
                    # Matching on `&Uni_k` binds `&T`; Copy payloads dereference with `*pv`!
                    scope[bname] = ('*' + pv if self.is_copy_type(pt) else pv, pt, 'val' if self.is_copy_type(pt) else 'ref')
                a_lines, a_pend = [], []
                a_res = self._eval_typed(body, scope, effects, pure_fast, a_lines, a_pend)
                self.flush_fuel(a_pend, a_lines, fuel_ref)
                pat_rust = ename + '::V_' + str(vi) + ('(' + ','.join(pvars) + ')' if pvars else '')
                arms.append(pat_rust + '=>{' + ''.join(a_lines) + a_res + '}')
            scru_expr = '&(' + scru_ref + ')' if self.is_copy_type(scru_ty) else scru_ref
            return 'match ' + scru_expr + '{' + ','.join(arms) + '}'
        if k == 'call':
            callkind, name = data['resolved']
            if callkind == 'constructor':
                ename = self.rust_typed(ty)
                _, _, variants, _ = self.uni_defs[type_display(ty)]
                short = name.split('::')[-1]
                vi = next(i for i, (vn, _) in enumerate(variants) if vn == short)
                args = [ev(ch) for ch in children]
                return ename + '::V_' + str(vi) + ('(' + ','.join(args) + ')' if args else '')
            if callkind == 'function':
                cidx, cdecl = self.functions[name]
                if self.pure_fast[name]:
                    args = []
                    sp = self.slice_params[name]
                    op = self.owned_params[name]
                    for ci, (ch, m) in enumerate(zip(children, cdecl['members'])):
                        if ci in sp:
                            args.append(self._borrow_slice(ch, env, effects, pure_fast, lines, pending))
                        elif self.is_copy_type(m['type']) or ci in op:
                            args.append(ev(ch))
                        else:
                            args.append(self._borrow_typed(ch, env, effects, pure_fast, lines, pending))
                    self.flush_fuel(pending, lines, fuel_ref)
                    return 'f_' + str(cidx) + '(' + fuel_ref + ',' + self._max_depth_expr(pure_fast) + ''.join(',' + a for a in args) + ',depth+1)?'
                if self.is_typed_fn[name]:
                    args = []
                    for ch, m in zip(children, cdecl['members']):
                        if self.is_copy_type(m['type']):
                            args.append(ev(ch))
                        else:
                            args.append(self._borrow_typed(ch, env, effects, pure_fast, lines, pending))
                    self.flush_fuel(pending, lines, fuel_ref)
                    addr = self._push_frame(node['at'], at, lines)
                    return 'f_' + str(cidx) + '(ctx' + ''.join(',' + a for a in args) + ',&' + addr + ',depth+1)?'
                # Typed function calling an erased (generic) function!
                args = [self.emit_to_val(ch['type'], ev(ch)) for ch in children]
                self.flush_fuel(pending, lines, fuel_ref)
                tas = self.type_list(data['type_args'])
                addr = self._push_frame(node['at'], at, lines)
                tmp = self.fresh()
                lines.append('let ' + tmp + '=f_' + str(cidx) + '(ctx,' + tas + ',&[' + ','.join(args) + '],&' + addr + ',depth+1)?;')
                return self.emit_from_val(ty, '&' + tmp)
            # Intrinsic call!
            if name == 'list_len':
                sl = self._borrow_slice(children[0], env, effects, pure_fast, lines, pending)
                return '(' + sl + ').len() as i64'
            if name == 'list_push':
                sl = self._borrow_slice(children[0], env, effects, pure_fast, lines, pending)
                item = ev(children[1])
                self.flush_fuel(pending, lines, fuel_ref)
                return 'typed::list_push(' + sl + ',' + item + ',' + at + ')?'
            if name == 'list_concat':
                a = ev(children[0])
                b = ev(children[1])
                self.flush_fuel(pending, lines, fuel_ref)
                return 'typed::list_concat(' + a + ',' + b + ',' + at + ')?'
            if name == 'list_range':
                a = ev(children[0])
                b = ev(children[1])
                self.flush_fuel(pending, lines, fuel_ref)
                return 'typed::list_range(' + a + ',' + b + ',' + at + ')?'
            if name == 'list_get':
                sl = self._borrow_slice(children[0], env, effects, pure_fast, lines, pending)
                sl_var = self.fresh()
                lines.append('let ' + sl_var + '=' + sl + ';')
                idx_val = ev(children[1])
                ename = self.rust_typed(ty)
                elem_ty = children[0]['type']['args'][0]
                get_expr = sl_var + '[' + idx_val + ' as usize]' + ('' if self.is_copy_type(elem_ty) else '.clone()')
                return 'if ' + idx_val + '>=0&&(' + idx_val + ' as usize)<' + sl_var + '.len(){' + ename + '::V_0(' + get_expr + ')}else{' + ename + '::V_1(TextValue::from_static("List index out of bounds"))}'
            if name == 'text_len':
                s_ref = self._borrow_typed(children[0], env, effects, pure_fast, lines, pending)
                return 'typed::text_len((' + s_ref + ').as_str())'
            if name == 'text_concat':
                a_ref = self._borrow_typed(children[0], env, effects, pure_fast, lines, pending)
                b_ref = self._borrow_typed(children[1], env, effects, pure_fast, lines, pending)
                self.flush_fuel(pending, lines, fuel_ref)
                return 'typed::text_concat(' + a_ref + ',' + b_ref + ',' + at + ')?'
            if name == 'text_contains':
                a_ref = self._borrow_typed(children[0], env, effects, pure_fast, lines, pending)
                b_ref = self._borrow_typed(children[1], env, effects, pure_fast, lines, pending)
                return 'typed::text_contains(' + a_ref + ',' + b_ref + ')'
            if name == 'text_split':
                a_ref = self._borrow_typed(children[0], env, effects, pure_fast, lines, pending)
                sep_ref = self._borrow_typed(children[1], env, effects, pure_fast, lines, pending)
                self.flush_fuel(pending, lines, fuel_ref)
                return 'typed::text_split(' + a_ref + ',(' + sep_ref + ').as_str(),' + at + ')?'
            if name == 'text_join':
                # Pure algebraic fusion: `text_join(text_split(s, sep), rep)`
                if (children[0]['kind'] == 'call'
                        and children[0]['data']['resolved'] == ['intrinsic', 'text_split']):
                    sp_node = children[0]
                    sp_sidx = self.span_idx(sp_node['at'])
                    sp_at = '&SPANS[' + str(sp_sidx) + ']'
                    pending.append(sp_sidx)
                    s_ref = self._borrow_typed(sp_node['children'][0], env, effects, pure_fast, lines, pending)
                    sep_ref = self._borrow_typed(sp_node['children'][1], env, effects, pure_fast, lines, pending)
                    self.flush_fuel(pending, lines, fuel_ref)
                    cnt = self.fresh()
                    lines.append('let ' + cnt + '=typed::text_split_check(' + s_ref + ',(' + sep_ref + ').as_str(),' + sp_at + ')?;')
                    rep_ref = self._borrow_typed(children[1], env, effects, pure_fast, lines, pending)
                    self.flush_fuel(pending, lines, fuel_ref)
                    return 'typed::text_join_after_split(' + s_ref + ',(' + sep_ref + ').as_str(),' + cnt + ',(' + rep_ref + ').as_str(),' + at + ')?'
                sl = self._borrow_slice(children[0], env, effects, pure_fast, lines, pending)
                sep_ref = self._borrow_typed(children[1], env, effects, pure_fast, lines, pending)
                self.flush_fuel(pending, lines, fuel_ref)
                return 'typed::text_join(' + sl + ',(' + sep_ref + ').as_str(),' + at + ')?'
            if name == 'i64_text':
                n_val = ev(children[0])
                return 'typed::i64_text(' + n_val + ')'
            if name == 'parse_i64':
                s_ref = self._borrow_typed(children[0], env, effects, pure_fast, lines, pending)
                ename = self.rust_typed(ty)
                return 'match typed::parse_i64_raw((' + s_ref + ').as_str()){Ok(__n)=>' + ename + '::V_0(__n),Err(__e)=>' + ename + '::V_1(TextValue::from_static(__e))}'
            if name == 'state_available':
                s_ref = self._borrow_typed(children[0], env, effects, pure_fast, lines, pending)
                k_en = self.rust_typed({'name': 'Knowledge', 'args': []})
                st_en = self.rust_typed({'name': 'Storage', 'args': []})
                ac_en = self.rust_typed({'name': 'Access', 'args': []})
                return '(matches!((' + s_ref + ').f_0,' + k_en + '::V_0)&&matches!((' + s_ref + ').f_1,' + st_en + '::V_0)&&matches!((' + s_ref + ').f_2,' + ac_en + '::V_0))'
            if name == 'state_join':
                a_ref = self._borrow_typed(children[0], env, effects, pure_fast, lines, pending)
                b_ref = self._borrow_typed(children[1], env, effects, pure_fast, lines, pending)
                s_rec = self.rust_typed({'name': 'State', 'args': []})
                k_en = self.rust_typed({'name': 'Knowledge', 'args': []})
                st_en = self.rust_typed({'name': 'Storage', 'args': []})
                ac_en = self.rust_typed({'name': 'Access', 'args': []})
                return (
                    s_rec + '{'
                    'f_0:match ((' + a_ref + ').f_0 as u8).max((' + b_ref + ').f_0 as u8){0=>' + k_en + '::V_0,1=>' + k_en + '::V_1,_=>' + k_en + '::V_2},'
                    'f_1:match ((' + a_ref + ').f_1 as u8).max((' + b_ref + ').f_1 as u8){0=>' + st_en + '::V_0,1=>' + st_en + '::V_1,_=>' + st_en + '::V_2},'
                    'f_2:match ((' + a_ref + ').f_2 as u8).max((' + b_ref + ').f_2 as u8){0=>' + ac_en + '::V_0,_=>' + ac_en + '::V_1}}'
                )
            if name == 'state_join_all':
                sl = self._borrow_slice(children[0], env, effects, pure_fast, lines, pending)
                s_rec = self.rust_typed({'name': 'State', 'args': []})
                k_en = self.rust_typed({'name': 'Knowledge', 'args': []})
                st_en = self.rust_typed({'name': 'Storage', 'args': []})
                ac_en = self.rust_typed({'name': 'Access', 'args': []})
                return (
                    '{let (mut __k,mut __s,mut __a)=(0u8,0u8,0u8);'
                    'for __x in ' + sl + '{__k=__k.max(__x.f_0 as u8);__s=__s.max(__x.f_1 as u8);__a=__a.max(__x.f_2 as u8);}'
                    + s_rec + '{'
                    'f_0:match __k{0=>' + k_en + '::V_0,1=>' + k_en + '::V_1,_=>' + k_en + '::V_2},'
                    'f_1:match __s{0=>' + st_en + '::V_0,1=>' + st_en + '::V_1,_=>' + st_en + '::V_2},'
                    'f_2:match __a{0=>' + ac_en + '::V_0,_=>' + ac_en + '::V_1}}}'
                )
            if name == 'state_merge':
                a_ref = self._borrow_typed(children[0], env, effects, pure_fast, lines, pending)
                b_ref = self._borrow_typed(children[1], env, effects, pure_fast, lines, pending)
                s_rec = self.rust_typed({'name': 'State', 'args': []})
                k_en = self.rust_typed({'name': 'Knowledge', 'args': []})
                st_en = self.rust_typed({'name': 'Storage', 'args': []})
                ac_en = self.rust_typed({'name': 'Access', 'args': []})
                return (
                    '{let __kr=|v:' + k_en + '|match v{' + k_en + '::V_1=>0u8,' + k_en + '::V_0=>1u8,_=>2u8};'
                    'let __sr=|v:' + st_en + '|match v{' + st_en + '::V_2=>0u8,' + st_en + '::V_1=>1u8,_=>2u8};'
                    + s_rec + '{'
                    'f_0:match __kr((' + a_ref + ').f_0).max(__kr((' + b_ref + ').f_0)){0=>' + k_en + '::V_1,1=>' + k_en + '::V_0,_=>' + k_en + '::V_2},'
                    'f_1:match __sr((' + a_ref + ').f_1).max(__sr((' + b_ref + ').f_1)){0=>' + st_en + '::V_2,1=>' + st_en + '::V_1,_=>' + st_en + '::V_0},'
                    'f_2:match ((' + a_ref + ').f_2 as u8).max((' + b_ref + ').f_2 as u8){0=>' + ac_en + '::V_0,_=>' + ac_en + '::V_1}}}'
                )
            if name == 'state_merge_all':
                sl = self._borrow_slice(children[0], env, effects, pure_fast, lines, pending)
                s_rec = self.rust_typed({'name': 'State', 'args': []})
                k_en = self.rust_typed({'name': 'Knowledge', 'args': []})
                st_en = self.rust_typed({'name': 'Storage', 'args': []})
                ac_en = self.rust_typed({'name': 'Access', 'args': []})
                return (
                    '{let (mut __k,mut __s,mut __a)=(0u8,0u8,0u8);'
                    'for __x in ' + sl + '{'
                    'let __xk=match __x.f_0{' + k_en + '::V_1=>0u8,' + k_en + '::V_0=>1u8,_=>2u8};'
                    'let __xs=match __x.f_1{' + st_en + '::V_2=>0u8,' + st_en + '::V_1=>1u8,_=>2u8};'
                    '__k=__k.max(__xk);__s=__s.max(__xs);__a=__a.max(__x.f_2 as u8);}'
                    + s_rec + '{'
                    'f_0:match __k{0=>' + k_en + '::V_1,1=>' + k_en + '::V_0,_=>' + k_en + '::V_2},'
                    'f_1:match __s{0=>' + st_en + '::V_2,1=>' + st_en + '::V_1,_=>' + st_en + '::V_0},'
                    'f_2:match __a{0=>' + ac_en + '::V_0,_=>' + ac_en + '::V_1}}}'
                )
            # Host intrinsic call (effectful or checkpoint)!
            jargs = [self.emit_to_json(ch['type'], ev(ch)) for ch in children]
            if name in {'derive_typed', 'derive_typed_on'}:
                spec_json = self.build_type_spec(data['type_args'][0], allow_durable_handles=False)
                jargs.append('serde_json::from_str::<Json>(' + rust_string(spec_json) + ').unwrap()')
            elif name in {'board_post', 'board_read', 'board_wait', 'await_child', 'await_all', 'await_any', 'cancel_task', 'cancel_all'}:
                spec_json = self.build_type_spec(data['type_args'][0], allow_durable_handles=True)
                jargs.append('serde_json::from_str::<Json>(' + rust_string(spec_json) + ').unwrap()')
            self.flush_fuel(pending, lines, fuel_ref)
            addr = self._push_frame(node['at'], at, lines)
            effs = ','.join(rust_string(e) for e in effects)
            jres = self.fresh()
            lines.append('let ' + jres + '=ctx.invoke_host_json(' + rust_string(name) + ',&[' + ','.join(jargs) + '],' + at + ',&' + addr + ',&[' + effs + '])?;')
            return self.emit_from_json(ty, '&' + jres, at, '0', True) + '?'
        if k == 'spawn':
            callee = data['callee']
            has_scope = data['has_scope']
            scope_expr = self.emit_to_json(children[0]['type'], ev(children[0])) if has_scope else 'Json::Null'
            arg_nodes = children[1:] if has_scope else children
            arg_jvals = [self.emit_to_json(ch['type'], ev(ch)) for ch in arg_nodes]
            tas_jvals = ['Json::from(' + rust_string(type_display(ta)) + ')' for ta in data['type_args']]
            ret_spec = self.build_type_spec(ty['args'][0], allow_durable_handles=True)
            self.flush_fuel(pending, lines, fuel_ref)
            addr = self._push_frame(node['at'], at, lines)
            effs = ','.join(rust_string(e) for e in effects)
            jres = self.fresh()
            lines.append(
                'let ' + jres + '=ctx.invoke_host_json("spawn_task",&['
                'Json::from(' + rust_string(callee) + '),'
                'Json::Array(' + rust_vec(tas_jvals) + '),'
                'Json::Array(' + rust_vec(arg_jvals) + '),'
                + scope_expr + ','
                'serde_json::from_str::<Json>(' + rust_string(ret_spec) + ').unwrap()'
                '],' + at + ',&' + addr + ',&[' + effs + '])?;'
            )
            return self.emit_from_json(ty, '&' + jres, at, '0', True) + '?'
        raise Diagnostic('E_IR_OPCODE', 'Unrecognized checked native node')

    def _type_contains_child(self, typ, visiting=frozenset(), seen=None):
        if seen is None:
            seen = set()
        name = typ['name']
        if name == 'Child':
            return True
        if name in {'List', 'Artifact', 'Recovery'}:
            return any(self._type_contains_child(a, visiting, seen) for a in typ['args'])
        if name in self.type_decls:
            if name in visiting:
                return any(self._type_contains_child(a, visiting, seen) for a in typ['args'])
            key = type_display(typ)
            if key in seen:
                return False
            seen.add(key)
            nv = visiting | {name}
            decl = self.type_decls[name]
            sub = dict(zip(decl['type_params'], typ['args']))
            if decl['kind'] == 'record':
                return any(self._type_contains_child(subst_type(m['type'], sub), nv, seen) for m in decl['members'])
            return any(self._type_contains_child(subst_type(p, sub), nv, seen) for m in decl['members'] for p in m['payload'])
        return False

    def build_type_spec(self, typ, *, allow_durable_handles=False):
        """Build the canonical self-contained TypeSpec JSON descriptor, byte-identical to
        `general/evaluator.py::build_type_spec`."""
        defs = {}

        def walk(t, depth=0):
            if depth > 128:
                raise Diagnostic('E_LIMIT', 'Type specification nesting exceeds limit')
            name = t['name']
            if name in OPAQUE_NAMES:
                if allow_durable_handles and name != 'Child':
                    return {'opaque': type_display(t)}
                msg = 'Child handles cannot cross task/board boundaries' if allow_durable_handles else 'Model result type cannot contain opaque handles'
                raise Diagnostic('E_TYPE', msg)
            if name in {'I64', 'Bool', 'Text', 'Unit'}:
                return name
            if name == 'List':
                return {'list': walk(t['args'][0], depth + 1)}
            key = type_display(t)
            if key not in defs:
                defs[key] = None
                decl = self.type_decls[name]
                sub = dict(zip(decl['type_params'], t['args']))
                if decl['kind'] == 'record':
                    defs[key] = {
                        'kind': 'record',
                        'fields': [[m['name'], walk(subst_type(m['type'], sub), depth + 1)] for m in decl['members']],
                    }
                else:
                    defs[key] = {
                        'kind': 'union',
                        'variants': [[m['name'], [walk(subst_type(p, sub), depth + 1) for p in m['payload']]] for m in decl['members']],
                    }
            return {'ref': key}

        root = walk(typ, 0)
        return json.dumps({'defs': defs, 'root': root, 'type': type_display(typ)}, ensure_ascii=True, sort_keys=True, separators=(',', ':'))

    def _push_frame(self, span, at, lines):
        site = (span['module'], span['offset'])
        if site not in self.sites:
            self.sites[site] = 'c' + str(len(self.sites))
        count = self.sites[site]
        addr = self.fresh()
        lines.append('let ' + addr + '=Frame::Call{parent:path,at:' + at + ',n:' + count + '};' + count + '+=1;')
        return addr

    # ------------------------------------------------------------------ DPS codegen

    def _emit_dps(self, node, fn_name, fn_idx, fn_decl, env, lines, pending):
        """Emit statements that append `node`'s List<E> result directly into `out: &mut Vec<E>`."""
        k, data, children = node['kind'], node['data'], node['children']
        sidx = self.span_idx(node['at'])
        at = '&SPANS[' + str(sidx) + ']'
        pending.append(sidx)

        if k == 'list':
            for ch in children:
                v = self._eval_typed(ch, env, [], True, lines, pending)
                tmp = self.fresh()
                lines.append('let ' + tmp + '=' + v + ';')
                lines.append('out.push(' + tmp + ');')
            return
        if k == 'block':
            scope = self._emit_block_bindings(data, children[:-1], children[-1], env, [], True, lines, pending)
            self._emit_dps(children[-1], fn_name, fn_idx, fn_decl, scope, lines, pending)
            return
        if k == 'if':
            cond = self._eval_typed(children[0], env, [], True, lines, pending)
            cvar = self.fresh()
            lines.append('let ' + cvar + '=' + cond + ';')
            self.flush_fuel(pending, lines, 'fuel')
            t_lines, t_pend = [], []
            self._emit_dps(children[1], fn_name, fn_idx, fn_decl, env, t_lines, t_pend)
            self.flush_fuel(t_pend, t_lines, 'fuel')
            e_lines, e_pend = [], []
            self._emit_dps(children[2], fn_name, fn_idx, fn_decl, env, e_lines, e_pend)
            self.flush_fuel(e_pend, e_lines, 'fuel')
            lines.append('if ' + cvar + '{' + ''.join(t_lines) + '}else{' + ''.join(e_lines) + '}')
            return
        if k == 'match':
            scru_ty = children[0]['type']
            if scru_ty['name'] == 'Bool':
                scru = self._eval_typed(children[0], env, [], True, lines, pending)
                svar = self.fresh()
                lines.append('let ' + svar + '=' + scru + ';')
                self.flush_fuel(pending, lines, 'fuel')
                arm_code = {}
                for pat, body in zip(data, children[1:]):
                    a_lines, a_pend = [], []
                    self._emit_dps(body, fn_name, fn_idx, fn_decl, env, a_lines, a_pend)
                    self.flush_fuel(a_pend, a_lines, 'fuel')
                    arm_code[pat['name'].split('::')[-1]] = '{' + ''.join(a_lines) + '}'
                lines.append('if ' + svar + arm_code['true'] + 'else' + arm_code['false'])
                return
            if scru_ty['name'] == 'List':
                scru_ref = self._borrow_typed(children[0], env, [], True, lines, pending)
                self.flush_fuel(pending, lines, 'fuel')
                elem_ty = scru_ty['args'][0]
                nil_code = cons_code = ''
                for pat, body in zip(data, children[1:]):
                    tag = pat['name'].split('::')[-1]
                    scope = dict(env)
                    a_lines, a_pend = [], []
                    if tag == 'cons':
                        hvar = self.fresh()
                        tvar = self.fresh()
                        head_expr = '(' + scru_ref + ').as_slice()[0]' + ('' if self.is_copy_type(elem_ty) else '.clone()')
                        a_lines.append('let ' + hvar + '=' + head_expr + ';let ' + tvar + '=(' + scru_ref + ').tail();')
                        scope[pat['bindings'][0]] = (hvar, elem_ty, 'val')
                        scope[pat['bindings'][1]] = (tvar, scru_ty, 'val')
                    self._emit_dps(body, fn_name, fn_idx, fn_decl, scope, a_lines, a_pend)
                    self.flush_fuel(a_pend, a_lines, 'fuel')
                    if tag == 'nil':
                        nil_code = '{' + ''.join(a_lines) + '}'
                    else:
                        cons_code = '{' + ''.join(a_lines) + '}'
                lines.append('if (' + scru_ref + ').is_empty()' + nil_code + 'else' + cons_code)
                return
            scru_ref = self._borrow_typed(children[0], env, [], True, lines, pending)
            self.flush_fuel(pending, lines, 'fuel')
            ename = self.rust_typed(scru_ty)
            _, _, variants, _ = self.uni_defs[type_display(scru_ty)]
            vmap = {vn: (vi, ps) for vi, (vn, ps) in enumerate(variants)}
            arms = []
            for pat, body in zip(data, children[1:]):
                short = pat['name'].split('::')[-1]
                vi, ps = vmap[short]
                scope = dict(env)
                pvars = []
                for bname, pt in zip(pat['bindings'], ps):
                    pv = self.fresh()
                    pvars.append(pv)
                    scope[bname] = ('*' + pv if self.is_copy_type(pt) else pv, pt, 'val' if self.is_copy_type(pt) else 'ref')
                a_lines, a_pend = [], []
                self._emit_dps(body, fn_name, fn_idx, fn_decl, scope, a_lines, a_pend)
                self.flush_fuel(a_pend, a_lines, 'fuel')
                pat_rust = ename + '::V_' + str(vi) + ('(' + ','.join(pvars) + ')' if pvars else '')
                arms.append(pat_rust + '=>{' + ''.join(a_lines) + '}')
            scru_expr = '&(' + scru_ref + ')' if self.is_copy_type(scru_ty) else scru_ref
            lines.append('match ' + scru_expr + '{' + ','.join(arms) + '}')
            return
        if k == 'call':
            ck, cname = data['resolved']
            if ck == 'function' and cname == fn_name:
                args = []
                sp = self.slice_params[fn_name]
                for ci, (ch, m) in enumerate(zip(children, fn_decl['members'])):
                    if ci in sp:
                        args.append(self._borrow_slice(ch, env, [], True, lines, pending))
                    elif self.is_copy_type(m['type']):
                        v = self._eval_typed(ch, env, [], True, lines, pending)
                        tmp = self.fresh()
                        lines.append('let ' + tmp + '=' + v + ';')
                        args.append(tmp)
                    else:
                        args.append(self._borrow_typed(ch, env, [], True, lines, pending))
                self.flush_fuel(pending, lines, 'fuel')
                lines.append('f_' + str(fn_idx) + '_into(fuel,max_depth,out' + ''.join(',' + a for a in args) + ',depth+1)?;')
                return
            if ck == 'intrinsic' and cname == 'list_concat':
                start = self.fresh()
                lines.append('let ' + start + '=out.len();')
                self._emit_dps(children[0], fn_name, fn_idx, fn_decl, env, lines, pending)
                self._emit_dps(children[1], fn_name, fn_idx, fn_decl, env, lines, pending)
                self.flush_fuel(pending, lines, 'fuel')
                lines.append('if out.len()-' + start + '>1_000_000{return Err(typed::err_list_limit(' + at + '));}')
                return
            if ck == 'intrinsic' and cname == 'list_push':
                start = self.fresh()
                lines.append('let ' + start + '=out.len();')
                self._emit_dps(children[0], fn_name, fn_idx, fn_decl, env, lines, pending)
                v = self._eval_typed(children[1], env, [], True, lines, pending)
                tmp = self.fresh()
                lines.append('let ' + tmp + '=' + v + ';')
                self.flush_fuel(pending, lines, 'fuel')
                lines.append('if out.len()-' + start + '>=1_000_000{return Err(typed::err_list_limit(' + at + '));}out.push(' + tmp + ');')
                return
        # Fallback for any arbitrary List<E> expression (pop the duplicate span we pushed above).
        pending.pop()
        val = self._eval_typed(node, env, [], True, lines, pending)
        tmp = self.fresh()
        lines.append('let ' + tmp + '=' + val + ';out.extend_from_slice(' + tmp + '.as_slice());')

    # ------------------------------------------------------------------ Self-TCO codegen

    def _emit_tail_typed(self, node, fn_name, fn_decl, param_vars, env, lines, pending):
        """Emit statements inside `'__tco: loop` that either return `Ok(res)` or loop via `continue '__tco`."""
        k, data, children = node['kind'], node['data'], node['children']
        sidx = self.span_idx(node['at'])
        if k == 'block':
            pending.append(sidx)
            scope = self._emit_block_bindings(data, children[:-1], children[-1], env, [], True, lines, pending)
            self._emit_tail_typed(children[-1], fn_name, fn_decl, param_vars, scope, lines, pending)
            return
        if k == 'if':
            pending.append(sidx)
            cond = self._eval_typed(children[0], env, [], True, lines, pending)
            cvar = self.fresh()
            lines.append('let ' + cvar + '=' + cond + ';')
            self.flush_fuel(pending, lines, 'fuel')
            t_lines, t_pend = [], []
            self._emit_tail_typed(children[1], fn_name, fn_decl, param_vars, env, t_lines, t_pend)
            e_lines, e_pend = [], []
            self._emit_tail_typed(children[2], fn_name, fn_decl, param_vars, env, e_lines, e_pend)
            lines.append('if ' + cvar + '{' + ''.join(t_lines) + '}else{' + ''.join(e_lines) + '}')
            return
        if k == 'match':
            pending.append(sidx)
            scru_ty = children[0]['type']
            if scru_ty['name'] == 'Bool':
                scru = self._eval_typed(children[0], env, [], True, lines, pending)
                svar = self.fresh()
                lines.append('let ' + svar + '=' + scru + ';')
                self.flush_fuel(pending, lines, 'fuel')
                arm_code = {}
                for pat, body in zip(data, children[1:]):
                    a_lines, a_pend = [], []
                    self._emit_tail_typed(body, fn_name, fn_decl, param_vars, env, a_lines, a_pend)
                    arm_code[pat['name'].split('::')[-1]] = '{' + ''.join(a_lines) + '}'
                lines.append('if ' + svar + arm_code['true'] + 'else' + arm_code['false'])
                return
            if scru_ty['name'] == 'List':
                scru_ref = self._borrow_typed(children[0], env, [], True, lines, pending)
                self.flush_fuel(pending, lines, 'fuel')
                elem_ty = scru_ty['args'][0]
                nil_code = cons_code = ''
                for pat, body in zip(data, children[1:]):
                    tag = pat['name'].split('::')[-1]
                    scope = dict(env)
                    a_lines, a_pend = [], []
                    if tag == 'cons':
                        hvar = self.fresh()
                        tvar = self.fresh()
                        head_expr = '(' + scru_ref + ').as_slice()[0]' + ('' if self.is_copy_type(elem_ty) else '.clone()')
                        a_lines.append('let ' + hvar + '=' + head_expr + ';let ' + tvar + '=(' + scru_ref + ').tail();')
                        scope[pat['bindings'][0]] = (hvar, elem_ty, 'val')
                        scope[pat['bindings'][1]] = (tvar, scru_ty, 'val')
                    self._emit_tail_typed(body, fn_name, fn_decl, param_vars, scope, a_lines, a_pend)
                    if tag == 'nil':
                        nil_code = '{' + ''.join(a_lines) + '}'
                    else:
                        cons_code = '{' + ''.join(a_lines) + '}'
                lines.append('if (' + scru_ref + ').is_empty()' + nil_code + 'else' + cons_code)
                return
            scru_ref = self._borrow_typed(children[0], env, [], True, lines, pending)
            self.flush_fuel(pending, lines, 'fuel')
            ename = self.rust_typed(scru_ty)
            _, _, variants, _ = self.uni_defs[type_display(scru_ty)]
            vmap = {vn: (vi, ps) for vi, (vn, ps) in enumerate(variants)}
            arms = []
            for pat, body in zip(data, children[1:]):
                short = pat['name'].split('::')[-1]
                vi, ps = vmap[short]
                scope = dict(env)
                pvars = []
                for bname, pt in zip(pat['bindings'], ps):
                    pv = self.fresh()
                    pvars.append(pv)
                    scope[bname] = ('*' + pv if self.is_copy_type(pt) else pv, pt, 'val' if self.is_copy_type(pt) else 'ref')
                a_lines, a_pend = [], []
                self._emit_tail_typed(body, fn_name, fn_decl, param_vars, scope, a_lines, a_pend)
                pat_rust = ename + '::V_' + str(vi) + ('(' + ','.join(pvars) + ')' if pvars else '')
                arms.append(pat_rust + '=>{' + ''.join(a_lines) + '}')
            scru_expr = '&(' + scru_ref + ')' if self.is_copy_type(scru_ty) else scru_ref
            lines.append('match ' + scru_expr + '{' + ','.join(arms) + '}')
            return
        if k == 'binary' and data in {'&&', '||'}:
            pending.append(sidx)
            a = self._eval_typed(children[0], env, [], True, lines, pending)
            avar = self.fresh()
            lines.append('let ' + avar + '=' + a + ';')
            self.flush_fuel(pending, lines, 'fuel')
            if data == '&&':
                lines.append('if !' + avar + '{return Ok(false);}')
            else:
                lines.append('if ' + avar + '{return Ok(true);}')
            self._emit_tail_typed(children[1], fn_name, fn_decl, param_vars, env, lines, pending)
            return
        if k == 'call' and data['resolved'] == ['function', fn_name]:
            pending.append(sidx)
            inv = self.tco_invariant[fn_name]
            updates = []
            for ci, (ch, pvar) in enumerate(zip(children, param_vars)):
                if ci in inv:
                    pending.append(self.span_idx(ch['at']))
                else:
                    v = self._eval_typed(ch, env, [], True, lines, pending)
                    tmp = self.fresh()
                    lines.append('let ' + tmp + '=' + v + ';')
                    updates.append((pvar, tmp))
            self.flush_fuel(pending, lines, 'fuel')
            for pvar, tmp in updates:
                lines.append(pvar + '=' + tmp + ';')
            lines.append('depth+=1;continue \'__tco;')
            return
        if k == 'name':
            rvar, _, mode = env[data]
            if mode == 'val':
                pending.append(sidx)
                self.flush_fuel(pending, lines, 'fuel')
                lines.append('return Ok(' + rvar + ');')
                return
        res = self._eval_typed(node, env, [], True, lines, pending)
        self.flush_fuel(pending, lines, 'fuel')
        lines.append('return Ok(' + res + ');')

    # ------------------------------------------------------------------ Erased fallback codegen

    def expr(self, node, env, effects):
        kind, data, children = node['kind'], node['data'], node['children']
        at = self.at(node['at'])
        lines = ['ctx.spend(' + at + ')?;']

        def ev(child, scope=env):
            name = self.fresh()
            lines.append('let ' + name + '=' + self.expr(child, scope, effects) + ';')
            return name

        if kind == 'literal':
            if data is None:
                result = 'value::unit()'
            elif type(data) is bool:
                result = 'value::boolean(' + str(data).lower() + ')'
            elif type(data) is int:
                result = 'value::integer(' + str(data) + 'i64)'
            else:
                result = 'value::text_static(' + rust_string(data) + ')'
        elif kind == 'name':
            result = env[data] + '.clone()'
        elif kind == 'block':
            scope = dict(env)
            for binding, child in zip(data, children):
                scope[binding['name']] = ev(child, scope)
            result = self.expr(children[-1], scope, effects)
        elif kind == 'list':
            result = 'value::list(' + rust_vec(ev(child) for child in children) + ')'
        elif kind == 'record':
            fields = []
            for name, child in zip(data['fields'], children):
                fields.append('(' + self.intern_name(name) + '.clone(),' + ev(child) + ')')
            result = 'value::record(' + self.typ(node['type']) + ',BTreeMap::from([' + ','.join(fields) + ']))'
        elif kind == 'field':
            result = 'value::field(&' + ev(children[0]) + ',' + rust_string(data) + ')'
        elif kind == 'index':
            a, b = ev(children[0]), ev(children[1])
            result = 'execution::index(&' + a + ',&' + b + ',' + at + ')?'
        elif kind == 'unary':
            result = 'execution::unary(execution::UnOp::' + UNARY_OPS[data] + ',&' + ev(children[0]) + ',' + at + ')?'
        elif kind == 'binary':
            a = ev(children[0])
            if data == '&&':
                result = 'if value::as_bool(&' + a + '){' + self.expr(children[1], env, effects) + '}else{value::boolean(false)}'
            elif data == '||':
                result = 'if value::as_bool(&' + a + '){value::boolean(true)}else{' + self.expr(children[1], env, effects) + '}'
            else:
                b = ev(children[1])
                result = 'execution::binary(execution::BinOp::' + BINARY_OPS[data] + ',&' + a + ',&' + b + ',' + at + ')?'
        elif kind == 'if':
            cond = ev(children[0])
            result = 'if value::as_bool(&' + cond + '){' + self.expr(children[1], env, effects) + '}else{' + self.expr(children[2], env, effects) + '}'
        elif kind == 'match':
            val = ev(children[0])
            arms = []
            for pattern, body in zip(data, children[1:]):
                scope = dict(env)
                bindings = []
                for index, name in enumerate(pattern['bindings']):
                    local = self.fresh()
                    bindings.append('let ' + local + '=value::match_payload(&' + val + ',' + str(index) + ');')
                    scope[name] = local
                arms.append(rust_string(pattern['name'].split('::')[-1]) + '=>{' + ''.join(bindings) + self.expr(body, scope, effects) + '}')
            arms.append('_=>return primordial_native::diagnostic::fail_at("E_INTERNAL","Missing checked match arm",' + at + ')')
            result = 'match value::match_tag(&' + val + '){' + ','.join(arms) + '}'
        elif kind == 'call':
            args = [ev(child) for child in children]
            tas = self.type_list(data['type_args'])
            addr = self._push_frame(node['at'], at, lines)
            callkind, name = data['resolved']
            if callkind == 'function':
                cidx, cdecl = self.functions[name]
                if self.pure_fast[name]:
                    targs = []
                    sp = self.slice_params[name]
                    op = self.owned_params[name]
                    for ci, (a, m) in enumerate(zip(args, cdecl['members'])):
                        conv = self.emit_from_val(m['type'], '&' + a)
                        if ci in sp:
                            tmp = self.fresh()
                            lines.append('let ' + tmp + '=' + conv + ';')
                            targs.append(tmp + '.as_slice()')
                        elif self.is_copy_type(m['type']) or ci in op:
                            targs.append(conv)
                        else:
                            tmp = self.fresh()
                            lines.append('let ' + tmp + '=' + conv + ';')
                            targs.append('&' + tmp)
                    res_tmp = self.fresh()
                    lines.append('let ' + res_tmp + '=f_' + str(cidx) + '(&mut ctx.fuel,ctx.max_depth' + ''.join(',' + ta for ta in targs) + ',depth+1)?;')
                    result = self.emit_to_val(cdecl['result'], res_tmp)
                elif self.is_typed_fn[name]:
                    targs = []
                    for a, m in zip(args, cdecl['members']):
                        conv = self.emit_from_val(m['type'], '&' + a)
                        if self.is_copy_type(m['type']):
                            targs.append(conv)
                        else:
                            tmp = self.fresh()
                            lines.append('let ' + tmp + '=' + conv + ';')
                            targs.append('&' + tmp)
                    res_tmp = self.fresh()
                    lines.append('let ' + res_tmp + '=f_' + str(cidx) + '(ctx' + ''.join(',' + ta for ta in targs) + ',&' + addr + ',depth+1)?;')
                    result = self.emit_to_val(cdecl['result'], res_tmp)
                else:
                    result = 'f_' + str(cidx) + '(ctx,' + tas + ',&[' + ','.join(args) + '],&' + addr + ',depth+1)?'
            elif callkind == 'constructor':
                result = 'value::tagged(' + self.typ(node['type']) + ',' + rust_string(name.split('::')[-1]) + ',' + rust_vec(args) + ')'
            else:
                result = 'ctx.intrinsic(' + rust_string(name) + ',&[' + ','.join(args) + '],' + tas + ',' + self.typ_ref(node['type']) + ',' + at + ',&' + addr + ',&[' + ','.join(rust_string(e) + '.into()' for e in effects) + '])?'
        elif kind == 'spawn':
            callee = data['callee']
            has_scope = data['has_scope']
            scope_expr = 'value::to_json(&' + ev(children[0]) + ')' if has_scope else 'Json::Null'
            arg_nodes = children[1:] if has_scope else children
            arg_jvals = ['value::to_json(&' + ev(ch) + ')' for ch in arg_nodes]
            tas_exprs = [
                'Json::from((' + rust_type(ta) + '.substitute(&sub)).to_string())' if mentions(ta, self.params)
                else 'Json::from(' + rust_string(type_display(ta)) + ')'
                for ta in data['type_args']
            ]
            addr = self._push_frame(node['at'], at, lines)
            effs = ','.join(rust_string(e) for e in effects)
            ret_ty_expr = self.typ(node['type']['args'][0])
            spec_var = self.fresh()
            lines.append('let ' + spec_var + '=execution::build_type_spec(&' + ret_ty_expr + ',ctx.program,' + at + ',true)?;')
            jres = self.fresh()
            lines.append(
                'let ' + jres + '=ctx.invoke_host_json("spawn_task",&['
                'Json::from(' + rust_string(callee) + '),'
                'Json::Array(' + rust_vec(tas_exprs) + '),'
                'Json::Array(' + rust_vec(arg_jvals) + '),'
                + scope_expr + ',' + spec_var
                + '],' + at + ',&' + addr + ',&[' + effs + '])?;'
            )
            result = 'value::from_json(&' + jres + ',' + self.typ_ref(node['type']) + ',ctx.program,' + at + ',0,true)?'
        else:
            raise Diagnostic('E_IR_OPCODE', 'Unrecognized checked native node')
        return '{' + ''.join(lines) + result + '}'

    # ------------------------------------------------------------------ Module emission

    def emit(self):
        functions = []
        typed_dispatch_arms = []
        erased_dispatch_arms = []
        child_dispatch_arms = []
        entry_metas = []
        for name, (index, decl) in self.functions.items():
            fn_sidx = self.span_idx(decl['at'])
            at = '&SPANS[' + str(fn_sidx) + ']'
            self.params = list(decl['type_params'])
            self.sites = {}
            is_self_rec = name in self.fn_callees[name]
            pnames_arr = '&[' + ','.join(rust_string(m['name']) for m in decl['members']) + ']'
            returns_child = self._type_contains_child(decl['result']) if not decl['type_params'] else False
            entry_metas.append(
                'EntryMeta{name:' + rust_string(name)
                + ',is_generic:' + ('true' if decl['type_params'] else 'false')
                + ',is_pure_fast:' + ('true' if self.pure_fast[name] else 'false')
                + ',returns_child:' + ('true' if returns_child else 'false')
                + ',params:' + pnames_arr
                + ',at:&SPANS[' + str(fn_sidx) + ']}'
            )
            if self.is_typed_fn[name]:
                pfast = self.pure_fast[name]
                is_tco = name in self.tco_fns
                sp = self.slice_params[name]
                op = self.owned_params[name]
                param_sigs = []
                param_vars = []
                env = {}
                for mi, m in enumerate(decl['members']):
                    var = self.fresh()
                    param_vars.append(var)
                    mty = m['type']
                    if mi in sp:
                        elem_rt = self.rust_typed(mty['args'][0])
                        param_sigs.append(var + ':&[' + elem_rt + ']')
                        env[m['name']] = (var, mty, 'slice')
                    elif self.is_copy_type(mty) or mi in op:
                        pref = 'mut ' if is_tco else ''
                        param_sigs.append(pref + var + ':' + self.rust_typed(mty))
                        env[m['name']] = (var, mty, 'val')
                    else:
                        param_sigs.append(var + ':&' + self.rust_typed(mty))
                        env[m['name']] = (var, mty, 'ref')
                ret_rt = self.rust_typed(decl['result'])
                if name in self.dps_fns:
                    elem_rt = self.rust_typed(decl['result']['args'][0])
                    dps_lines = ['typed::check_depth_limit(max_depth,depth,' + at + ')?;']
                    dps_pend = [fn_sidx]
                    self._emit_dps(decl['body'], name, index, decl, env, dps_lines, dps_pend)
                    self.flush_fuel(dps_pend, dps_lines, 'fuel')
                    functions.append(
                        'fn f_' + str(index) + '_into(fuel:&mut u64,max_depth:usize,out:&mut Vec<' + elem_rt + '>'
                        + ''.join(',' + p for p in param_sigs) + ',depth:usize)->NResult<()>{'
                        + ''.join(dps_lines) + 'Ok(())}'
                    )
                    pass_args = ''.join(',' + pv for pv in param_vars)
                    functions.append(
                        '#[inline] fn f_' + str(index) + '(fuel:&mut u64,max_depth:usize'
                        + ''.join(',' + p for p in param_sigs) + ',depth:usize)->NResult<' + ret_rt + '>{'
                        'let mut __b=TypedListBuilder::<' + elem_rt + '>::with_capacity(0);'
                        'f_' + str(index) + '_into(fuel,max_depth,__b.vec_mut()' + pass_args + ',depth)?;'
                        'Ok(__b.finish())}'
                    )
                elif is_tco:
                    tco_lines = ['typed::check_depth_limit(max_depth,depth,' + at + ')?;']
                    tco_pend = [fn_sidx]
                    self._emit_tail_typed(decl['body'], name, decl, param_vars, env, tco_lines, tco_pend)
                    functions.append(
                        'fn f_' + str(index) + '(fuel:&mut u64,max_depth:usize'
                        + ''.join(',' + p for p in param_sigs) + ',mut depth:usize)->NResult<' + ret_rt + '>{'
                        '\'__tco:loop{' + ''.join(tco_lines) + '}}'
                    )
                else:
                    fuel_ref = self._fuel_expr(pfast)
                    body_lines = ['typed::check_depth_limit(' + self._max_depth_expr(pfast) + ',depth,' + at + ')?;']
                    pend = [fn_sidx]
                    res_expr = self._eval_typed(decl['body'], env, decl['effects'], pfast, body_lines, pend)
                    self.flush_fuel(pend, body_lines, fuel_ref)
                    counters = ''.join('let mut ' + count + ':usize=0;' for count in self.sites.values())
                    if pfast:
                        inl = '#[inline] ' if not is_self_rec else ''
                        functions.append(
                            inl + 'fn f_' + str(index) + '(fuel:&mut u64,max_depth:usize'
                            + ''.join(',' + p for p in param_sigs) + ',depth:usize)->NResult<' + ret_rt + '>{'
                            + ''.join(body_lines) + 'Ok(' + res_expr + ')}'
                        )
                    else:
                        functions.append(
                            'fn f_' + str(index) + '(ctx:&mut Context'
                            + ''.join(',' + p for p in param_sigs) + ',path:&Frame,depth:usize)->NResult<' + ret_rt + '>{'
                            + counters + ''.join(body_lines) + 'Ok(' + res_expr + ')}'
                        )
                # Direct typed entry dispatch arm (decodes inputs before budget/context creation!)
                dec_lines = []
                call_args = []
                for mi, m in enumerate(decl['members']):
                    mvar = self.fresh()
                    mty = m['type']
                    dec_lines.append(
                        'let ' + mvar + '=' + self.emit_from_json(mty, '&inputs[' + rust_string(m['name']) + ']', at, '0', False) + '?;'
                    )
                    if mi in sp:
                        call_args.append(mvar + '.as_slice()')
                    elif self.is_copy_type(mty) or mi in op:
                        call_args.append(mvar)
                    else:
                        call_args.append('&' + mvar)
                if pfast:
                    dec_lines.append('let (mut __fuel,__max_depth)=primordial_native::cli::start_fast_budgets(options)?;')
                    dec_lines.append('let __res=f_' + str(index) + '(&mut __fuel,__max_depth' + ''.join(',' + a for a in call_args) + ',0)?;')
                else:
                    dec_lines.append('let mut ctx=primordial_native::cli::start_context(program.expect("verified"),options,host)?;')
                    dec_lines.append('let __res=f_' + str(index) + '(&mut ctx' + ''.join(',' + a for a in call_args) + ',&Frame::Root(name),0)?;')
                enc = self.emit_to_json(decl['result'], '__res')
                typed_dispatch_arms.append(rust_string(name) + '=>{' + ''.join(dec_lines) + 'Ok(' + enc + ')}')
                if name in self.spawned_fns:
                    c_dec_lines = []
                    c_call_args = []
                    for mi, m in enumerate(decl['members']):
                        mvar = self.fresh()
                        mty = m['type']
                        c_dec_lines.append(
                            'let ' + mvar + '=' + self.emit_from_json(mty, '&args[' + str(mi) + ']', at, '0', True) + '?;'
                        )
                        if mi in sp:
                            c_call_args.append(mvar + '.as_slice()')
                        elif self.is_copy_type(mty) or mi in op:
                            c_call_args.append(mvar)
                        else:
                            c_call_args.append('&' + mvar)
                    if pfast:
                        c_dec_lines.append('let (mut __fuel,__max_depth)=primordial_native::cli::start_fast_budgets(options)?;')
                        c_dec_lines.append('let __res=f_' + str(index) + '(&mut __fuel,__max_depth' + ''.join(',' + a for a in c_call_args) + ',0)?;')
                    else:
                        c_dec_lines.append('let mut ctx=primordial_native::cli::start_context(program.expect("verified"),options,host)?;')
                        c_dec_lines.append('let __res=f_' + str(index) + '(&mut ctx' + ''.join(',' + a for a in c_call_args) + ',root_frame,0)?;')
                    c_enc = self.emit_to_json(decl['result'], '__res')
                    child_dispatch_arms.append(rust_string(name) + '=>{' + ''.join(c_dec_lines) + 'Ok(' + c_enc + ')}')
            else:
                bindings = []
                env = {}
                for i, member in enumerate(decl['members']):
                    var = self.fresh()
                    bindings.append('let ' + var + '=args[' + str(i) + '].clone();')
                    env[member['name']] = var
                sub = (
                    'let sub:HashMap<String,Type>=HashMap::from(['
                    + ','.join('(' + rust_string(param) + '.into(),types[' + str(i) + '].clone())' for i, param in enumerate(decl['type_params']))
                    + ']);'
                ) if decl['type_params'] else ''
                body = self.expr(decl['body'], env, decl['effects'])
                counters = ''.join('let mut ' + count + ':usize=0;' for count in self.sites.values())
                functions.append(
                    'fn f_' + str(index) + '(ctx:&mut Context,types:&[Type],args:&[Val],path:&Frame,depth:usize)->NResult<Val>{ctx.enter(depth,' + at + ')?;'
                    + sub + counters + ''.join(bindings) + 'Ok(' + body + ')}'
                )
                if not decl['type_params']:
                    erased_dispatch_arms.append(rust_string(name) + '=>f_' + str(index) + '(ctx,&[],args,&Frame::Root(name),0)')
                    typed_dispatch_arms.append(
                        rust_string(name) + '=>primordial_native::cli::evaluate_erased(program.expect("verified"),dispatch_erased,name,inputs,options,host)'
                    )
                if name in self.spawned_fns:
                    child_dispatch_arms.append(
                        rust_string(name) + '=>{'
                        'let __prog=program.expect("verified");'
                        'let __decl=&__prog.functions[name];'
                        'let mut __tas:Vec<Type>=Vec::with_capacity(type_args.len());'
                        'for __ta in type_args{__tas.push(Type::parse(__ta.as_str().unwrap_or("")).ok_or_else(||primordial_native::diagnostic::Diagnostic::new("E_HOST_VALUE","Invalid child type argument"))?);}'
                        'let __sub:HashMap<String,Type>=__decl.type_params.iter().cloned().zip(__tas.iter().cloned()).collect();'
                        'let mut __vals:Vec<Val>=Vec::with_capacity(__decl.members.len());'
                        'for (__i,__m) in __decl.members.iter().enumerate(){__vals.push(value::from_json(&args[__i],&__m.ty.as_ref().unwrap().substitute(&__sub),__prog,&__decl.at,0,true)?);}'
                        'let mut ctx=primordial_native::cli::start_context(__prog,options,host)?;'
                        'let __res=f_' + str(index) + '(&mut ctx,&__tas,&__vals,root_frame,0)?;'
                        'value::validate(&__res,&__decl.result.as_ref().unwrap().substitute(&__sub),__prog,&__decl.at,0)?;'
                        'Ok(value::to_json(&__res))}'
                    )
        # Emit type definitions AFTER functions so all transitively-used structs/enums are registered.
        type_defs = self.emit_type_definitions()
        spans = ','.join(
            'Span{module:Cow::Borrowed(' + rust_string(s['module']) + '),line:' + str(s['line']) + ',column:' + str(s['column']) + ',offset:' + str(s['offset']) + '}'
            for s in self.spans
        )
        fuel_consts = [
            'static FUEL_G' + str(i) + ':[u32;' + str(len(grp)) + ']=[' + ','.join(str(x) for x in grp) + '];'
            for i, grp in enumerate(self.fuel_groups)
        ]
        byte_consts = [
            'static BYTE_MAP_' + str(i) + ':[u8;256]=[' + ','.join(str(x) for x in tbl) + '];'
            for i, tbl in enumerate(self.byte_tables)
        ]
        types = rust_vec(rust_type(json.loads(key)) for key in self.types)
        type_lists = rust_vec(rust_vec(rust_type(t) for t in json.loads(key)) for key in self.type_lists)
        names = rust_vec('Arc::from(' + rust_string(name) + ')' for name in self.names)
        metadata = json.dumps(self.ir, ensure_ascii=True, sort_keys=True, separators=(',', ':'))
        modules_meta = ','.join(
            '(' + rust_string(m['name']) + ',' + str(len(m['source'].encode('utf-8'))) + ','
            + rust_string(hashlib.sha256(m['source'].encode('utf-8')).hexdigest()) + ')'
            for m in self.ir['modules']
        )
        child_dispatch_fn = (
            ['fn dispatch_child<\'a>(program:Option<&\'a VerifiedProgram>,name:&str,type_args:&[Json],args:&[Json],root_frame:&Frame<\'_>,options:&BTreeMap<String,String>,host:Option<&\'a mut dyn Host>)->NResult<Json>{match name{'
             + ','.join(child_dispatch_arms + ['_=>primordial_native::diagnostic::fail("E_CALL","No compiled child target")']) + '}}']
            if child_dispatch_arms else []
        )
        meta_static = (
            'static META:ProgramMeta=ProgramMeta{'
            'ir:' + rust_string(metadata) + ','
            'semantics:' + rust_string(self.ir['semantics']) + ','
            'closure_hash:' + rust_string(self.ir['closure_hash']) + ','
            'entry_module:' + rust_string(self.ir['entry_module']) + ','
            'has_externs:' + ('true' if self.ir['externs'] else 'false') + ','
            'modules:&[' + modules_meta + '],'
            'entries:&[' + ','.join(entry_metas) + '],'
            'child_dispatch:' + ('Some(dispatch_child)' if child_dispatch_arms else 'None')
            + '};'
        )
        erased_fn = (
            ['fn dispatch_erased(ctx:&mut Context,name:&str,args:&[Val])->NResult<Val>{match name{'
             + ','.join(erased_dispatch_arms + ['_=>primordial_native::diagnostic::fail("E_ENTRY","No compiled entry")']) + '}}']
            if erased_dispatch_arms else []
        )
        entry_fn = 'primordial_native::cli::main_entry_deep' if self.large_stack else 'primordial_native::cli::main_entry'
        return '\n'.join([
            '#![allow(unused_variables,unused_mut,unused_imports,dead_code,non_camel_case_types)]',
            'use std::{borrow::Cow,collections::{HashMap,BTreeMap},sync::{Arc,LazyLock}};',
            'use primordial_native::serde_json::{self,Value as Json};',
            'use primordial_native::{cli::{ProgramMeta,EntryMeta},value::{self,Val,Value,TextValue},typed::{self,TypedList,TypedListBuilder,OpaqueHandle,PoolElem},execution::{self,Context,Frame,Host},types::Type,ir::Span,verify::VerifiedProgram,diagnostic::NResult};',
            'static SPANS:[Span;' + str(len(self.spans)) + ']=[' + spans + '];',
            meta_static,
            *fuel_consts,
            *byte_consts,
            'static TYPES:LazyLock<Vec<Type>>=LazyLock::new(||' + types + ');',
            'static TYPE_ARGS:LazyLock<Vec<Vec<Type>>>=LazyLock::new(||' + type_lists + ');',
            'static NAMES:LazyLock<Vec<Arc<str>>>=LazyLock::new(||' + names + ');',
            *type_defs,
            *functions,
            *erased_fn,
            *child_dispatch_fn,
            'fn dispatch<\'a>(program:Option<&\'a VerifiedProgram>,name:&str,inputs:&Json,options:&BTreeMap<String,String>,host:Option<&\'a mut dyn Host>)->NResult<Json>{match name{'
            + ','.join(typed_dispatch_arms + ['_=>primordial_native::diagnostic::fail("E_ENTRY","No compiled entry")']) + '}}',
            'fn main(){std::process::exit(' + entry_fn + '(&META,' + ('Some(' + rust_string(self.entry_path) + ')' if self.entry_path is not None else 'None') + ',dispatch));}',
        ]) + '\n'


STAGING_IGNORE = ('target', '__pycache__')


def runtime_hash(root):
    """Content hash of the runtime crate: Cargo.toml, Cargo.lock and every .rs file that staging copies.

    Directories in STAGING_IGNORE are skipped exactly as `copytree` skips them below; a `target/` left by
    `cargo check` inside the resource root holds build-script output (`out/bindgen.rs`) that would otherwise
    make the staged copy's hash differ from the root's and fail every compile with E_NATIVE_RESOURCES.
    """
    def staged(p):
        return p.is_file() and not set(p.relative_to(root).parts[:-1]) & set(STAGING_IGNORE)
    return hashlib.sha256(b''.join(
        str(p.relative_to(root)).encode()+b'\0'+p.read_bytes()
        for p in sorted(root.rglob('*')) if staged(p) and (p.suffix=='.rs' or p.name in {'Cargo.toml','Cargo.lock'})
    )).hexdigest()


def path_remap(root, stage):
    """Absolute build paths that rustc would otherwise embed, mapped to fixed names.

    Covers the native runtime sources, the generated program's staging directory and
    the Cargo registry source cache, in both given and resolved spellings. Paths the
    toolchain embedded when it was built (/rustc/<commit>, a Homebrew Cellar) are not
    under this compiler's control and remain a documented reproducibility limit.
    """
    registry = Path(os.environ.get('CARGO_HOME') or Path.home()/'.cargo')/'registry'/'src'
    remap = {}
    for source, mapped in ((Path(root), '/primordial-build/native_src'), (Path(stage), '/primordial-build/program'),
                           (registry, '/primordial-build/registry')):
        for spelling in {str(source), str(source.resolve())}:
            remap[spelling] = mapped
    return dict(sorted(remap.items()))


def reported_remap(remap):
    """The remap table as the compile result reports it: home-relative spellings.

    The flags handed to rustc need the exact absolute prefixes; the receipt does not.
    A prefix under the invoking user's home directory (the default Cargo registry, a
    checkout, a target directory) is reported with that directory written as `~`, so
    `compile --json` does not print the user's home path. Nothing else is altered.
    """
    home = Path.home()
    prefixes = sorted({str(home), str(home.resolve())}, key=len, reverse=True)
    reported = {}
    for spelling, mapped in remap.items():
        for prefix in prefixes:
            if spelling == prefix or spelling.startswith(prefix.rstrip('/') + '/'):
                spelling = '~' + spelling[len(prefix):]
                break
        reported[spelling] = mapped
    return dict(sorted(reported.items()))


def notices_path(output):
    """The third-party notice bundle directory paired with a binary: `<output>.notices/`."""
    output = Path(output)
    return output.with_name(output.name + '.notices')


def tree_hash(root):
    """Content hash of a directory tree: sorted relative paths, NUL, file bytes (as runtime_hash)."""
    root = Path(root)
    return hashlib.sha256(b''.join(
        str(p.relative_to(root)).encode()+b'\0'+p.read_bytes() for p in sorted(root.rglob('*')) if p.is_file()
    )).hexdigest()


def write_notices(bundle):
    """Write the third-party notice bundle a compiled binary owes, deterministically.

    `notices.build_bundle` does the work (owner decision 2026-10-27: written by default). Its
    JSON record names the bundle's absolute path; that one field is rewritten to `.` (the
    bundle directory itself) so the bundle depends on the toolchain and dependency graph
    only, never on the root or the output name. Nothing else is altered. An incomplete
    bundle is a recorded status, not a failure.

    The exclusive `mkdir` here is the claim on the directory, and the only directory this
    function ever removes is the one that `mkdir` created: a directory that appeared since
    the pre-build check is refused with `E_HOST_IO` and left exactly as found
    (validation/compile_hardening_scrutiny_r1 D8). `build_bundle` refuses an existing output,
    so it builds into a staging child of the claimed directory, whose contents are then moved
    up one level; the layout it produces is unchanged.
    """
    from .notices import build_bundle
    bundle = Path(bundle)
    try:
        bundle.mkdir()
    except FileExistsError as exc:
        raise Diagnostic('E_HOST_IO', 'Notice bundle output already exists') from exc
    try:
        staging = bundle/'.staging'
        summary = build_bundle(staging)
        for child in sorted(staging.iterdir()):
            child.rename(bundle/child.name)
        staging.rmdir()
        record = bundle/'third-party-notices.json'
        data = json.loads(record.read_text(encoding='utf-8'))
        data['output'] = '.'
        record.write_text(json.dumps(data, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    except BaseException:
        shutil.rmtree(bundle, ignore_errors=True)
        raise
    return {'path': str(bundle), 'status': summary['status'], 'sha256': tree_hash(bundle),
            'packages': len(summary['packages']), 'unresolved': len(summary['unresolved'])}


def compile_program(program, output, *, entry_path=None, emit_ir=None, emit_rust=None, notices=True):
    output = Path(output)
    bundle = notices_path(output) if notices else None
    paths = [output, *[Path(p) for p in (emit_ir, emit_rust) if p is not None]]
    claimed = paths + ([bundle] if bundle is not None else [])
    if len({p.resolve() for p in claimed}) != len(claimed):
        raise Diagnostic('E_HOST_IO', 'Native output paths must be distinct')
    if any(p.exists() or p.is_symlink() for p in claimed):
        raise Diagnostic('E_HOST_IO', 'Native output already exists')
    if any(not p.parent.is_dir() for p in claimed):
        raise Diagnostic('E_HOST_IO', 'Native output parent does not exist')
    _, cleared = cargo_environment()
    raw = encode(program)
    verdict = verify_bytes(raw)
    ir = json.loads(raw)
    source = Emitter(ir, entry_path).emit()
    root = resource_root()
    runtime_digest = runtime_hash(root)
    with build_lock() as target:
        # The program workspace lives at a fixed place inside the target root and holds its
        # own copy of the runtime sources. Cargo hashes a path dependency's location into
        # symbol metadata unless it is inside the workspace root, so building against the
        # installed resource directory would make binaries differ between checkouts.
        stage = target/'program-build'
        stage.mkdir(exist_ok=True)
        runtime_copy = stage/'native_src'
        if not runtime_copy.is_dir() or runtime_hash(runtime_copy) != runtime_digest:
            shutil.rmtree(runtime_copy, ignore_errors=True)
            shutil.copytree(root, runtime_copy, ignore=shutil.ignore_patterns(*STAGING_IGNORE), copy_function=shutil.copy2)
            if runtime_hash(runtime_copy) != runtime_digest:
                raise Diagnostic('E_NATIVE_RESOURCES', 'Native runtime resources could not be staged intact')
        (stage/'src').mkdir(exist_ok=True)
        (stage/'src/main.rs').write_text(source, encoding='utf-8')
        dep_spec = 'primordial-native={path="native_src"}' if ir['externs'] else 'primordial-native={path="native_src",default-features=false}'
        manifest = '[package]\nname="primordial-program"\nversion="0.0.0"\nedition="2021"\n[workspace]\n[dependencies]\n' + dep_spec + '\n' + release_manifest_profile()
        (stage/'Cargo.toml').write_text(manifest)
        # Resolve only the already-pinned, offline available dependency graph.
        shutil.copyfile(runtime_copy/'Cargo.lock', stage/'Cargo.lock')
        cargo(['generate-lockfile', '--offline', '--manifest-path', str(stage/'Cargo.toml')], cwd=stage)
        remap = path_remap(root, stage)
        rustflags = ['--remap-path-prefix=' + source + '=' + mapped for source, mapped in remap.items()]
        built = cargo(['build', '--offline', '--locked', '--release', '--manifest-path', str(stage/'Cargo.toml'), '--target-dir', str(target),
                       ARTIFACT_REPORT, *release_profile_config(), *build_config()], cwd=stage, rustflags=rustflags)
        if runtime_hash(root) != runtime_digest:
            raise Diagnostic('E_NATIVE_RESOURCES', 'Native runtime resources changed during compilation; rebuild from a stable snapshot')
        binary = built_executable(built.stdout, 'primordial-program', target)
        with output.open('xb') as dest, binary.open('rb') as src:
            shutil.copyfileobj(src, dest)
        output.chmod(0o755)
    if emit_ir:
        with Path(emit_ir).open('xb') as file:
            file.write(raw)
    if emit_rust:
        with Path(emit_rust).open('x', encoding='utf-8') as file:
            file.write(source)
    notice_bundle = None
    if bundle is not None:
        try:
            notice_bundle = write_notices(bundle)
        except BaseException:
            # Keep compile's property that a refused build leaves no output behind. The bundle
            # directory is write_notices' own: it removed one it created and leaves alone one
            # that was already there, so only this compile's files are unlinked here.
            for path in paths:
                path.unlink(missing_ok=True)
            raise
    return {'status': 'compiled', 'output': str(output), 'format': verdict['format'],
            'closure_hash': ir['closure_hash'], 'semantics': ir['semantics'],
            # The entry path is embedded in the generated main (lock.rs' E_LOCK_ENTRY statement), so it is a
            # binary-identity input: the same file compiled under another --root is another binary.
            'entry_path': entry_path,
            'backend': 'rust-aot-typed-1',
            'binary_sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
            'ir_sha256': hashlib.sha256(raw).hexdigest(),
            'generated_source_sha256': hashlib.sha256(source.encode('utf-8')).hexdigest(),
            'runtime_sources_sha256': runtime_digest, 'path_remap': reported_remap(remap),
            'rustflags_channel': RUSTFLAGS_CHANNEL, 'cleared_environment': cleared,
            'release_profile': dict(RELEASE_PROFILE), 'notices': notice_bundle,
            'toolchain': subprocess.run(['rustc','--version'],capture_output=True,text=True,check=True).stdout.strip()}
