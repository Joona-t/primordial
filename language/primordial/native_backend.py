"""Direct Rust AOT emission after independent executable-representation checking."""
from importlib.resources import files
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from .frontend import Diagnostic
from .general_ir import encode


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


def cargo(args, cwd=None):
    reserve()
    if not shutil.which('cargo'):
        raise Diagnostic('E_NATIVE_TOOLCHAIN', 'Cargo and a Rust toolchain are required')
    try:
        result = subprocess.run(['cargo', *args], cwd=cwd, capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired as exc:
        raise Diagnostic('E_NATIVE_BUILD', 'Native build exceeded 300 seconds') from exc
    reserve()
    if result.returncode:
        raise Diagnostic('E_NATIVE_BUILD', result.stderr[-12000:])
    return result


def checker_binary():
    root = resource_root()
    cargo(['build', '--offline', '--locked', '--manifest-path', str(root/'Cargo.toml'),
           '--target-dir', str(target_root()), '--bin', 'primordial-native-checker'])
    return target_root()/'debug'/'primordial-native-checker'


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


def rust_type(typ):
    return 'Type::new('+rust_string(typ['name'])+',vec!['+','.join(rust_type(t) for t in typ['args'])+'])'


class Emitter:
    def __init__(self, ir):
        self.ir = ir
        declarations = [d for d in ir['declarations'] if d['kind'] in {'fn', 'task'}]
        self.functions = {d['module']+'::'+d['name']: (i, d) for i, d in enumerate(sorted(declarations, key=lambda d: (d['module'], d['name'])))}
        self.spans = []
        self.counter = 0

    def fresh(self):
        self.counter += 1
        return 'v'+str(self.counter)

    def at(self, span):
        if span not in self.spans:
            self.spans.append(span)
        return '&SPANS['+str(self.spans.index(span))+']'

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
            result = 'value::list(vec!['+','.join(ev(child) for child in children)+'])'
        elif kind == 'record':
            fields = []
            for name, child in zip(data['fields'], children):
                fields.append('('+rust_string(name)+'.into(),'+ev(child)+')')
            result = 'Arc::new(Value::Record('+rust_type(node['type'])+'.substitute(&sub),BTreeMap::from(['+','.join(fields)+'])))'
        elif kind == 'field':
            result = 'value::field(&'+ev(children[0])+','+rust_string(data)+')'
        elif kind == 'index':
            a, b = ev(children[0]), ev(children[1])
            result = 'execution::index(&'+a+',&'+b+','+at+')?'
        elif kind == 'unary':
            result = 'execution::unary('+rust_string(data)+',&'+ev(children[0])+','+at+')?'
        elif kind == 'binary':
            a = ev(children[0])
            if data == '&&':
                result = 'if value::as_bool(&'+a+'){'+self.expr(children[1],env,effects)+'}else{value::boolean(false)}'
            elif data == '||':
                result = 'if value::as_bool(&'+a+'){value::boolean(true)}else{'+self.expr(children[1],env,effects)+'}'
            else:
                b = ev(children[1])
                result = 'execution::binary('+rust_string(data)+',&'+a+',&'+b+','+at+')?'
        elif kind == 'if':
            cond = ev(children[0])
            result = 'if value::as_bool(&'+cond+'){'+self.expr(children[1],env,effects)+'}else{'+self.expr(children[2],env,effects)+'}'
        elif kind == 'match':
            val = ev(children[0])
            tag, payload = self.fresh(), self.fresh()
            lines.append('let ('+tag+','+payload+')=value::match_parts(&'+val+');')
            arms = []
            for pattern, body in zip(data, children[1:]):
                scope = dict(env)
                bindings = []
                for index, name in enumerate(pattern['bindings']):
                    local = self.fresh()
                    bindings.append('let '+local+'='+payload+'['+str(index)+'].clone();')
                    scope[name] = local
                arms.append(rust_string(pattern['name'].split('::')[-1])+'=>{'+''.join(bindings)+self.expr(body,scope,effects)+'}')
            arms.append('_=>return primordial_native::diagnostic::fail_at("E_INTERNAL","Missing checked match arm",'+at+')')
            result = 'match '+tag+'.as_str(){'+','.join(arms)+'}'
        elif kind == 'call':
            args = [ev(child) for child in children]
            tas = 'vec!['+','.join(rust_type(t)+'.substitute(&sub)' for t in data['type_args'])+']'
            addr = self.fresh()
            lines.append('let '+addr+'=execution::address(path,&mut counts,'+at+');')
            callkind, name = data['resolved']
            if callkind == 'function':
                result = 'f_'+str(self.functions[name][0])+'(ctx,&'+tas+',&['+','.join(args)+'],&'+addr+',depth+1)?'
            elif callkind == 'constructor':
                result = 'value::tagged('+rust_type(node['type'])+'.substitute(&sub),'+rust_string(name.split('::')[-1])+',vec!['+','.join(args)+'])'
            else:
                result = 'ctx.intrinsic('+rust_string(name)+',&['+','.join(args)+'],&'+tas+',&'+rust_type(node['type'])+'.substitute(&sub),'+at+',&'+addr+',&['+','.join(rust_string(e)+'.into()' for e in effects)+'])?'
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
            sub = ','.join('('+rust_string(param)+'.into(),types['+str(i)+'].clone())' for i, param in enumerate(decl['type_params']))
            body = self.expr(decl['body'], env, decl['effects'])
            functions.append('fn f_'+str(index)+'(ctx:&mut Context,types:&[Type],args:&[Val],path:&str,depth:usize)->NResult<Val>{ctx.enter(depth,'+at+')?;let sub:HashMap<String,Type>=HashMap::from(['+sub+']);let mut counts:HashMap<String,usize>=HashMap::new();'+''.join(bindings)+'Ok('+body+')}')
            if not decl['type_params']:
                dispatch.append(rust_string(name)+'=>f_'+str(index)+'(ctx,&[],args,&format!("entry:{name}"),0)')
        spans = ','.join('Span{module:'+rust_string(s['module'])+'.into(),line:'+str(s['line'])+',column:'+str(s['column'])+',offset:'+str(s['offset'])+'}' for s in self.spans)
        metadata = json.dumps(self.ir, ensure_ascii=True, sort_keys=True, separators=(',', ':'))
        return '\n'.join([
            '#![allow(unused_variables,unused_mut)]',
            'use std::{collections::{HashMap,BTreeMap},sync::{Arc,LazyLock}};',
            'use primordial_native::{value::{self,Val,Value},execution::{self,Context},types::Type,ir::Span,diagnostic::NResult};',
            'static SPANS:LazyLock<Vec<Span>>=LazyLock::new(||vec!['+spans+']);',
            *functions,
            'fn dispatch(ctx:&mut Context,name:&str,args:&[Val])->NResult<Val>{match name{'+','.join(dispatch+['_=>primordial_native::diagnostic::fail("E_ENTRY","No compiled entry")'])+'}}',
            'fn main(){std::process::exit(primordial_native::cli::main_entry('+rust_string(metadata)+',dispatch));}',
        ])+'\n'


def runtime_hash(root):
    return hashlib.sha256(b''.join(
        str(p.relative_to(root)).encode()+b'\0'+p.read_bytes()
        for p in sorted(root.rglob('*')) if p.is_file() and (p.suffix=='.rs' or p.name in {'Cargo.toml','Cargo.lock'})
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


def compile_program(program, output, *, emit_ir=None, emit_rust=None):
    output = Path(output)
    paths = [output, *[Path(p) for p in (emit_ir, emit_rust) if p is not None]]
    if len({p.resolve() for p in paths}) != len(paths):
        raise Diagnostic('E_HOST_IO', 'Native output paths must be distinct')
    if any(p.exists() or p.is_symlink() for p in paths):
        raise Diagnostic('E_HOST_IO', 'Native output already exists')
    if any(not p.parent.is_dir() for p in paths):
        raise Diagnostic('E_HOST_IO', 'Native output parent does not exist')
    raw = encode(program)
    verdict = verify_bytes(raw)
    ir = json.loads(raw)
    source = Emitter(ir).emit()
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
            shutil.copytree(root, runtime_copy, ignore=shutil.ignore_patterns('target', '__pycache__'), copy_function=shutil.copy2)
            if runtime_hash(runtime_copy) != runtime_digest:
                raise Diagnostic('E_NATIVE_RESOURCES', 'Native runtime resources could not be staged intact')
        (stage/'src').mkdir(exist_ok=True)
        (stage/'src/main.rs').write_text(source, encoding='utf-8')
        manifest = '[package]\nname="primordial-program"\nversion="0.0.0"\nedition="2021"\n[workspace]\n[dependencies]\nprimordial-native={path="native_src"}\n[profile.release]\ndebug=0\nincremental=false\n'
        (stage/'Cargo.toml').write_text(manifest)
        # Resolve only the already-pinned, offline available dependency graph.
        shutil.copyfile(runtime_copy/'Cargo.lock', stage/'Cargo.lock')
        cargo(['generate-lockfile', '--offline', '--manifest-path', str(stage/'Cargo.toml')])
        remap = path_remap(root, stage)
        rustflags = ['--remap-path-prefix=' + source + '=' + mapped for source, mapped in remap.items()]
        cargo(['build', '--offline', '--locked', '--release', '--manifest-path', str(stage/'Cargo.toml'), '--target-dir', str(target),
               '--config', 'build.rustflags=' + json.dumps(rustflags)])
        if runtime_hash(root) != runtime_digest:
            raise Diagnostic('E_NATIVE_RESOURCES', 'Native runtime resources changed during compilation; rebuild from a stable snapshot')
        binary = target/'release'/'primordial-program'
        with output.open('xb') as dest, binary.open('rb') as src:
            shutil.copyfileobj(src, dest)
        output.chmod(0o755)
    if emit_ir:
        with Path(emit_ir).open('xb') as file:
            file.write(raw)
    if emit_rust:
        with Path(emit_rust).open('x', encoding='utf-8') as file:
            file.write(source)
    return {'status': 'compiled', 'output': str(output), 'format': verdict['format'],
            'closure_hash': ir['closure_hash'], 'semantics': ir['semantics'],
            'backend': 'rust-aot-erased-1',
            'binary_sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
            'ir_sha256': hashlib.sha256(raw).hexdigest(),
            'generated_source_sha256': hashlib.sha256(source.encode('utf-8')).hexdigest(),
            'runtime_sources_sha256': runtime_digest, 'path_remap': reported_remap(remap),
            'toolchain': subprocess.run(['rustc','--version'],capture_output=True,text=True,check=True).stdout.strip()}
