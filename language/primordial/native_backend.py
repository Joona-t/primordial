# SPDX-License-Identifier: Apache-2.0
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


def mentions(typ, params):
    """Whether an IR type mentions any of the enclosing function's type parameters."""
    return typ['name'] in params or any(mentions(t, params) for t in typ['args'])


class Emitter:
    def __init__(self, ir, entry_path=None):
        self.ir = ir
        # The entry source path relative to the package root, as `compile` resolved it; the binary's
        # --lock check makes the reference's E_LOCK_ENTRY statement with it (lock.rs). None for a program
        # compiled through the library without a source path.
        self.entry_path = entry_path
        declarations = [d for d in ir['declarations'] if d['kind'] in {'fn', 'task'}]
        self.functions = {d['module']+'::'+d['name']: (i, d) for i, d in enumerate(sorted(declarations, key=lambda d: (d['module'], d['name'])))}
        self.spans = []
        self.counter = 0
        # Closed (parameter-free) instantiated types and type-argument lists, in first-use order,
        # emitted once as static tables; a non-generic function's types are all closed, so its calls
        # take `&TYPES[k]` / `&TYPE_ARGS[k]` instead of building and substituting a Type each time.
        self.types = []
        self.type_lists = []
        self.params = []
        # Record field names, emitted once as a static table of shared strings.
        self.names = []
        # Call-occurrence counters of the function being emitted: one plain integer local per
        # distinct call site (module, scalar offset), the key the reference's address() uses.
        self.sites = {}

    def fresh(self):
        self.counter += 1
        return 'v'+str(self.counter)

    def at(self, span):
        if span not in self.spans:
            self.spans.append(span)
        return '&SPANS['+str(self.spans.index(span))+']'

    def typ(self, typ):
        """An owned instantiated Type: a static clone when closed, substituted otherwise."""
        if mentions(typ, self.params):
            return rust_type(typ)+'.substitute(&sub)'
        key = json.dumps(typ, sort_keys=True)
        if key not in self.types:
            self.types.append(key)
        return 'TYPES['+str(self.types.index(key))+'].clone()'

    def typ_ref(self, typ):
        """A borrowed instantiated Type (no allocation when closed)."""
        owned = self.typ(typ)
        return '&'+owned[:-len('.clone()')] if owned.endswith('.clone()') and owned.startswith('TYPES[') else '&'+owned

    def type_list(self, typs):
        """A borrowed instantiated type-argument list (`&[Type]`), static when every type is closed."""
        if any(mentions(t, self.params) for t in typs):
            return '&'+rust_vec(rust_type(t)+'.substitute(&sub)' for t in typs)
        key = json.dumps(typs, sort_keys=True)
        if key not in self.type_lists:
            self.type_lists.append(key)
        return '&TYPE_ARGS['+str(self.type_lists.index(key))+']'

    def expr(self, node, env, effects):
        kind, data, children = node['kind'], node['data'], node['children']
        at = self.at(node['at'])
        lines = ['ctx.spend('+at+')?;']
        def ev(child, scope=env):
            name = self.fresh()
            lines.append('let '+name+'='+self.expr(child, scope, effects)+';')
            return name
        if kind == 'literal':
            if data is None: result = 'value::unit()'
            elif type(data) is bool: result = 'value::boolean('+str(data).lower()+')'
            elif type(data) is int: result = 'value::integer('+str(data)+'i64)'
            else: result = 'value::text('+rust_string(data)+')'
        elif kind == 'name':
            result = env[data]+'.clone()'
        elif kind == 'block':
            scope = dict(env)
            for binding, child in zip(data, children):
                scope[binding['name']] = ev(child, scope)
            result = self.expr(children[-1], scope, effects)
        elif kind == 'list':
            result = 'value::list('+rust_vec(ev(child) for child in children)+')'
        elif kind == 'record':
            fields = []
            for name, child in zip(data['fields'], children):
                if name not in self.names:
                    self.names.append(name)
                fields.append('(NAMES['+str(self.names.index(name))+'].clone(),'+ev(child)+')')
            result = 'value::record('+self.typ(node['type'])+',BTreeMap::from(['+','.join(fields)+']))'
        elif kind == 'field':
            result = 'value::field(&'+ev(children[0])+','+rust_string(data)+')'
        elif kind == 'index':
            a, b = ev(children[0]), ev(children[1])
            result = 'execution::index(&'+a+',&'+b+','+at+')?'
        elif kind == 'unary':
            result = 'execution::unary(execution::UnOp::'+UNARY_OPS[data]+',&'+ev(children[0])+','+at+')?'
        elif kind == 'binary':
            a = ev(children[0])
            if data == '&&':
                result = 'if value::as_bool(&'+a+'){'+self.expr(children[1],env,effects)+'}else{value::boolean(false)}'
            elif data == '||':
                result = 'if value::as_bool(&'+a+'){value::boolean(true)}else{'+self.expr(children[1],env,effects)+'}'
            else:
                b = ev(children[1])
                result = 'execution::binary(execution::BinOp::'+BINARY_OPS[data]+',&'+a+',&'+b+','+at+')?'
        elif kind == 'if':
            cond = ev(children[0])
            result = 'if value::as_bool(&'+cond+'){'+self.expr(children[1],env,effects)+'}else{'+self.expr(children[2],env,effects)+'}'
        elif kind == 'match':
            val = ev(children[0])
            arms = []
            for pattern, body in zip(data, children[1:]):
                scope = dict(env)
                bindings = []
                for index, name in enumerate(pattern['bindings']):
                    local = self.fresh()
                    bindings.append('let '+local+'=value::match_payload(&'+val+','+str(index)+');')
                    scope[name] = local
                arms.append(rust_string(pattern['name'].split('::')[-1])+'=>{'+''.join(bindings)+self.expr(body,scope,effects)+'}')
            arms.append('_=>return primordial_native::diagnostic::fail_at("E_INTERNAL","Missing checked match arm",'+at+')')
            result = 'match value::match_tag(&'+val+'){'+','.join(arms)+'}'
        elif kind == 'call':
            args = [ev(child) for child in children]
            tas = self.type_list(data['type_args'])
            # The occurrence number is taken after the arguments are evaluated, as the reference does,
            # and the address itself stays a stack frame until a host needs the string.
            site = (node['at']['module'], node['at']['offset'])
            if site not in self.sites:
                self.sites[site] = 'c'+str(len(self.sites))
            count = self.sites[site]
            addr = self.fresh()
            lines.append('let '+addr+'=Frame::Call{parent:path,at:'+at+',n:'+count+'};'+count+'+=1;')
            callkind, name = data['resolved']
            if callkind == 'function':
                result = 'f_'+str(self.functions[name][0])+'(ctx,'+tas+',&['+','.join(args)+'],&'+addr+',depth+1)?'
            elif callkind == 'constructor':
                result = 'value::tagged('+self.typ(node['type'])+','+rust_string(name.split('::')[-1])+','+rust_vec(args)+')'
            else:
                result = 'ctx.intrinsic('+rust_string(name)+',&['+','.join(args)+'],'+tas+','+self.typ_ref(node['type'])+','+at+',&'+addr+',&['+','.join(rust_string(e)+'.into()' for e in effects)+'])?'
        else:
            raise Diagnostic('E_IR_OPCODE', 'Unrecognized checked native node')
        return '{'+''.join(lines)+result+'}'

    def emit(self):
        functions = []
        dispatch = []
        for name, (index, decl) in self.functions.items():
            at = self.at(decl['at'])
            bindings = []
            env = {}
            for i, member in enumerate(decl['members']):
                var = self.fresh()
                bindings.append('let '+var+'=args['+str(i)+'].clone();')
                env[member['name']] = var
            # The substitution map exists only in generic functions; a closed function's types come
            # from the static tables and never substitute.
            self.params = list(decl['type_params'])
            sub = 'let sub:HashMap<String,Type>=HashMap::from(['+','.join('('+rust_string(param)+'.into(),types['+str(i)+'].clone())' for i, param in enumerate(decl['type_params']))+']);' if decl['type_params'] else ''
            self.sites = {}
            body = self.expr(decl['body'], env, decl['effects'])
            counters = ''.join('let mut '+count+':usize=0;' for count in self.sites.values())
            functions.append('fn f_'+str(index)+'(ctx:&mut Context,types:&[Type],args:&[Val],path:&Frame,depth:usize)->NResult<Val>{ctx.enter(depth,'+at+')?;'+sub+counters+''.join(bindings)+'Ok('+body+')}')
            if not decl['type_params']:
                dispatch.append(rust_string(name)+'=>f_'+str(index)+'(ctx,&[],args,&Frame::Root(name),0)')
        spans = ','.join('Span{module:Cow::Borrowed('+rust_string(s['module'])+'),line:'+str(s['line'])+',column:'+str(s['column'])+',offset:'+str(s['offset'])+'}' for s in self.spans)
        types = rust_vec(rust_type(json.loads(key)) for key in self.types)
        type_lists = rust_vec(rust_vec(rust_type(t) for t in json.loads(key)) for key in self.type_lists)
        names = rust_vec('Arc::from('+rust_string(name)+')' for name in self.names)
        metadata = json.dumps(self.ir, ensure_ascii=True, sort_keys=True, separators=(',', ':'))
        return '\n'.join([
            '#![allow(unused_variables,unused_mut)]',
            'use std::{borrow::Cow,collections::{HashMap,BTreeMap},sync::{Arc,LazyLock}};',
            'use primordial_native::{value::{self,Val,Value},execution::{self,Context,Frame},types::Type,ir::Span,diagnostic::NResult};',
            'static SPANS:[Span;'+str(len(self.spans))+']=['+spans+'];',
            'static TYPES:LazyLock<Vec<Type>>=LazyLock::new(||'+types+');',
            'static TYPE_ARGS:LazyLock<Vec<Vec<Type>>>=LazyLock::new(||'+type_lists+');',
            'static NAMES:LazyLock<Vec<Arc<str>>>=LazyLock::new(||'+names+');',
            *functions,
            'fn dispatch(ctx:&mut Context,name:&str,args:&[Val])->NResult<Val>{match name{'+','.join(dispatch+['_=>primordial_native::diagnostic::fail("E_ENTRY","No compiled entry")'])+'}}',
            'fn main(){std::process::exit(primordial_native::cli::main_entry('+rust_string(metadata)+','+('Some('+rust_string(self.entry_path)+')' if self.entry_path is not None else 'None')+',dispatch));}',
        ])+'\n'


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
        manifest = '[package]\nname="primordial-program"\nversion="0.0.0"\nedition="2021"\n[workspace]\n[dependencies]\nprimordial-native={path="native_src"}\n' + release_manifest_profile()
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
            'backend': 'rust-aot-erased-1',
            'binary_sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
            'ir_sha256': hashlib.sha256(raw).hexdigest(),
            'generated_source_sha256': hashlib.sha256(source.encode('utf-8')).hexdigest(),
            'runtime_sources_sha256': runtime_digest, 'path_remap': reported_remap(remap),
            'rustflags_channel': RUSTFLAGS_CHANNEL, 'cleared_environment': cleared,
            'release_profile': dict(RELEASE_PROFILE), 'notices': notice_bundle,
            'toolchain': subprocess.run(['rustc','--version'],capture_output=True,text=True,check=True).stdout.strip()}
