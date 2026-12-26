# SPDX-License-Identifier: AGPL-3.0-or-later
"""Host-approved contracts and kernel-checked, explicitly finite obligations.

Source/contract data never becomes Python or Lean source verbatim. The small Lean
translator admits only audited constructors; everything else fails closed.
"""
import hashlib
import hmac
import itertools
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile

from .frontend import Diagnostic
from .general import load, evaluate
from .general.checker import resolve_existing
from .general.evaluator import validate_value
from .general.model import I64_MIN, I64_MAX

SCHEMA = 'primordial-contract-1'
APPROVAL = 'primordial-contract-approval-1'
LEAN_VERSION = '4.35.0'
LIMIT = 262144
PROOFS = Path(__file__).resolve().parent / 'proof_resources'
OPS = {'add': '+', 'sub': '-', 'mul': '*', 'eq': '==', 'ne': '!=',
       'lt': '<', 'le': '<=', 'gt': '>', 'ge': '>='}
OP_IDS = {v: i for i, v in enumerate(('+', '-', '*', '==', '!=', '<', '<=', '>', '>='))}


def error(code, message):
    raise Diagnostic(code, message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_bytes(path, limit=LIMIT):
    with Path(path).open('rb') as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        error('E_CONTRACT_LIMIT', 'Contract artifact exceeds size limit')
    return raw


def read_json(path):
    raw = read_bytes(path)
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                error('E_CONTRACT_SCHEMA', 'Duplicate JSON key')
            result[key] = value
        return result
    try:
        value = json.loads(raw, object_pairs_hook=pairs,
                           parse_constant=lambda _: error('E_CONTRACT_SCHEMA', 'Non-finite JSON'))
    except (ValueError, UnicodeError, RecursionError) as exc:
        error('E_CONTRACT_SCHEMA', 'Invalid contract JSON: ' + str(exc))
    return value, raw


def keys(value, required, optional=()):
    if type(value) is not dict or not set(required) <= set(value) or set(value) - set(required) - set(optional):
        error('E_CONTRACT_SCHEMA', 'Unexpected or missing contract fields')


def scalar(value):
    if value is None or type(value) is bool:
        return
    if type(value) is int and I64_MIN <= value <= I64_MAX:
        return
    if type(value) is str:
        try:
            if len(value.encode('utf-8')) <= 4096:
                return
        except UnicodeError:
            pass
    error('E_CONTRACT_SCHEMA', 'Expected bounded I64, Bool, Text or Unit scalar')


def validate_term(term, names, depth=0):
    if depth > 32:
        error('E_CONTRACT_LIMIT', 'Contract expression depth exceeds 32')
    if type(term) is not dict:
        scalar(term)
        return
    if set(term) == {'input'}:
        if type(term['input']) is not str or term['input'] not in names:
            error('E_CONTRACT_SCHEMA', 'Unknown contract input')
        return
    if set(term) == {'ok'}:
        validate_term(term['ok'], names, depth + 1)
        return
    if set(term) == {'err'} and type(term['err']) is str:
        scalar(term['err'])
        return
    if set(term) == {'if', 'then', 'else'}:
        for value in term.values():
            validate_term(value, names, depth + 1)
        return
    if set(term) == {'op', 'args'} and type(term['op']) is str and term['op'] in OPS:
        if type(term['args']) is not list or len(term['args']) != 2:
            error('E_CONTRACT_SCHEMA', 'Binary predicate requires two arguments')
        for value in term['args']:
            validate_term(value, names, depth + 1)
        return
    error('E_CONTRACT_SCHEMA', 'Unsupported contract expression')


def validate_refinement(refinement, ty):
    if type(refinement) is not dict:
        error('E_CONTRACT_SCHEMA', 'Refinement must be an object')
    if ty.name == 'I64':
        keys(refinement, (), ('min', 'max'))
        for value in refinement.values():
            if type(value) is not int or not I64_MIN <= value <= I64_MAX:
                error('E_CONTRACT_SCHEMA', 'Refinement bound must be I64')
        if refinement.get('min', I64_MIN) > refinement.get('max', I64_MAX):
            error('E_CONTRACT_SCHEMA', 'Empty integer refinement')
    elif ty.name == 'Text':
        keys(refinement, (), ('min_length', 'max_length'))
        for value in refinement.values():
            if type(value) is not int or not 0 <= value <= 4096:
                error('E_CONTRACT_SCHEMA', 'Text refinement bound must be 0..4096')
        if refinement.get('min_length', 0) > refinement.get('max_length', 4096):
            error('E_CONTRACT_SCHEMA', 'Empty text refinement')
    elif ty.name == 'Outcome' and len(ty.args) == 1:
        keys(refinement, (), ('ok',))
        if 'ok' in refinement:
            validate_refinement(refinement['ok'], ty.args[0])
    elif ty.name in {'Bool', 'Unit'}:
        keys(refinement, ())
    else:
        error('E_CONTRACT_UNSUPPORTED', 'Contracts support scalars and Outcome of scalars')


def refined(value, refinement, ty):
    if ty.name == 'I64':
        return refinement.get('min', I64_MIN) <= value <= refinement.get('max', I64_MAX)
    if ty.name == 'Text':
        return refinement.get('min_length', 0) <= len(value) <= refinement.get('max_length', 4096)
    if ty.name == 'Outcome' and value['tag'] == 'Ok' and 'ok' in refinement:
        return refined(value['values'][0], refinement['ok'], ty.args[0])
    return True


def outcome(tag, value, ty):
    return {'$type': str(ty), 'tag': tag, 'values': [value]}


def term_value(term, inputs, result_type):
    if type(term) is not dict:
        return term
    if 'input' in term:
        return inputs[term['input']]
    if 'ok' in term:
        if result_type.name != 'Outcome':
            error('E_CONTRACT_SCHEMA', 'Ok requires Outcome result')
        return outcome('Ok', term_value(term['ok'], inputs, result_type.args[0]), result_type)
    if 'err' in term:
        if result_type.name != 'Outcome':
            error('E_CONTRACT_SCHEMA', 'Err requires Outcome result')
        return outcome('Err', term['err'], result_type)
    if 'if' in term:
        condition = term_value(term['if'], inputs, result_type)
        if type(condition) is not bool:
            error('E_CONTRACT_PREDICATE', 'Contract condition must be Bool')
        return term_value(term['then'] if condition else term['else'], inputs, result_type)
    a, b = [term_value(x, inputs, result_type) for x in term['args']]
    op = term['op']
    if op in {'eq', 'ne'}:
        equal = type(a) is type(b) and a == b
        return equal if op == 'eq' else not equal
    if type(a) is not int or type(b) is not int:
        error('E_CONTRACT_PREDICATE', 'Arithmetic/order predicates require I64')
    if op in {'lt', 'le', 'gt', 'ge'}:
        return {'lt': a < b, 'le': a <= b, 'gt': a > b, 'ge': a >= b}[op]
    value = {'add': lambda: a + b, 'sub': lambda: a - b, 'mul': lambda: a * b}[op]()
    if not I64_MIN <= value <= I64_MAX:
        error('E_CONTRACT_PREDICATE', 'Contract arithmetic overflow')
    return value


def prepare(source, root, spec_path):
    # A symlink loop is OSError(ELOOP) on every supported Python here (RuntimeError before 3.13 otherwise).
    root = resolve_existing(root)
    source = resolve_existing(source)
    spec_path = resolve_existing(spec_path)
    if not source.is_relative_to(root):
        error('E_CONTRACT_SCOPE', 'Program must be inside implementation root')
    # Load once: proof and approval are bound to this exact in-memory closure.
    from .general_runtime import runtime_intrinsics
    program = load(source, root=root, intrinsics=runtime_intrinsics())
    spec, raw = read_json(spec_path)
    keys(spec, ('schema', 'entry', 'inputs', 'output', 'expected'), ('proof',))
    if spec['schema'] != SCHEMA or type(spec['entry']) is not str:
        error('E_CONTRACT_SCHEMA', 'Unsupported contract schema or entry')
    name = spec['entry'] if '::' in spec['entry'] else program.entry_module + '::' + spec['entry']
    fn = program.functions.get(name)
    if not fn or fn.kind != 'fn' or fn.effects or fn.type_params:
        error('E_CONTRACT_UNSUPPORTED', 'Contract entry must be a nongeneric pure function')
    keys(spec['inputs'], [n for n, _ in fn.members])
    for parameter, ty in fn.members:
        if ty.name not in {'I64', 'Bool', 'Text', 'Unit'}:
            error('E_CONTRACT_UNSUPPORTED', 'Contract inputs must be scalar')
        validate_refinement(spec['inputs'][parameter], ty)
    validate_refinement(spec['output'], fn.result)
    validate_term(spec['expected'], set(spec['inputs']))
    if 'proof' in spec:
        keys(spec['proof'], ('kind', 'domains'))
        if spec['proof']['kind'] != 'finite':
            error('E_CONTRACT_UNSUPPORTED', 'Only explicit finite obligations are supported')
        domains = spec['proof']['domains']
        keys(domains, list(spec['inputs']))
        count = 1
        for parameter, ty in fn.members:
            domain = domains[parameter]
            if type(domain) is not list or not domain or len(domain) > 128:
                error('E_CONTRACT_SCHEMA', 'Proof domains must be nonempty lists of at most 128 values')
            count *= len(domain)
            for value in domain:
                scalar(value)
                validate_value(value, ty, program, allow_opaque=False)
                if not refined(value, spec['inputs'][parameter], ty):
                    error('E_REFINEMENT', 'Proof domain violates input refinement')
            if len({canonical(v) for v in domain}) != len(domain):
                error('E_CONTRACT_SCHEMA', 'Duplicate proof domain value')
        if count > 128:
            error('E_CONTRACT_LIMIT', 'Finite proof product exceeds 128 cases')
    return program, fn, name, spec, digest(raw), root


def lean_string(value):
    return '(String.ofList [' + ','.join('(Char.ofNat ' + str(ord(c)) + ')' for c in value) + '])'


def lean_value(value):
    if value is None:
        return 'V.unit'
    if type(value) is bool:
        return '(V.bool ' + str(value).lower() + ')'
    if type(value) is int:
        return '(V.int (' + str(value) + ' : Int))'
    if type(value) is str:
        return '(V.text ' + lean_string(value) + ')'
    error('E_CONTRACT_UNSUPPORTED', 'Cannot translate non-scalar literal')


class Translator:
    """Total call-graph translator, independent of runtime output evaluation."""
    def __init__(self, program):
        self.program = program
        self.names = {name: 'f' + str(i) for i, name in enumerate(sorted(program.functions))}
        self.done = set()
        self.active = set()
        self.definitions = []
        self.counter = 0

    def fresh(self):
        self.counter += 1
        return 'v' + str(self.counter)

    def function(self, name):
        if name in self.active:
            error('E_CONTRACT_RECURSION', 'Finite proof translation requires an acyclic call graph')
        if name in self.done:
            return self.names[name]
        fn = self.program.functions[name]
        if fn.kind != 'fn' or fn.effects or fn.type_params:
            error('E_CONTRACT_UNSUPPORTED', 'Proof calls must be nongeneric and pure')
        self.active.add(name)
        env = {n: self.fresh() for n, _ in fn.members}
        body = self.expr(fn.body, env)
        args = ''.join(' (' + env[n] + ' : V)' for n, _ in fn.members)
        self.definitions.append('def ' + self.names[name] + args + ' : V := ' + body)
        self.active.remove(name)
        self.done.add(name)
        return self.names[name]

    def seq(self, values, finish):
        names = [self.fresh() for _ in values]
        result = finish(names)
        for name, value in reversed(list(zip(names, values))):
            result = '(bind ' + value + ' (fun ' + name + ' => ' + result + '))'
        return result

    def expr(self, node, env):
        if node.kind == 'literal':
            return lean_value(node.value)
        if node.kind == 'name':
            return env[node.value]
        if node.kind == 'block':
            local = dict(env)
            bindings = []
            for name, _, value, _ in node.value:
                translated = self.expr(value, local)
                new = self.fresh()
                bindings.append((new, translated))
                local[name] = new
            body = self.expr(node.args[0], local)
            for name, value in reversed(bindings):
                body = '(bind ' + value + ' (fun ' + name + ' => ' + body + '))'
            return body
        if node.kind == 'if':
            c, y, n = [self.expr(x, env) for x in node.args]
            return '(select ' + c + ' (fun _ => ' + y + ') (fun _ => ' + n + '))'
        if node.kind == 'unary' and node.value in {'-', '!'}:
            value = self.expr(node.args[0], env)
            return self.seq([value], lambda ns: '(unary ' + str(0 if node.value == '-' else 1) + ' ' + ns[0] + ')')
        if node.kind == 'binary':
            a, b = [self.expr(x, env) for x in node.args]
            if node.value in {'&&', '||'}:
                return '(' + ('both' if node.value == '&&' else 'either') + ' ' + a + ' (fun _ => ' + b + '))'
            if node.value not in OP_IDS or (node.value in {'<', '<=', '>', '>='} and node.args[0].typ.name != 'I64'):
                error('E_CONTRACT_UNSUPPORTED', 'Unsupported proof binary operation')
            return self.seq([a, b], lambda ns: '(binary ' + str(OP_IDS[node.value]) + ' ' + ' '.join(ns) + ')')
        if node.kind == 'call':
            kind, name = node.resolved
            args = [self.expr(x, env) for x in node.args]
            if kind == 'function':
                target = self.function(name)
                return self.seq(args, lambda ns: '(' + target + ' ' + ' '.join(ns) + ')')
            if kind == 'constructor' and node.typ.name == 'Outcome' and name in {'Ok', 'Err'}:
                if name == 'Ok':
                    return self.seq(args, lambda ns: '(V.ok ' + ns[0] + ')')
                return self.seq(args, lambda ns: '(match ' + ns[0] + ' with | .text s => .err s | _ => .fault)')
        error('E_CONTRACT_UNSUPPORTED', 'Unsupported proof expression: ' + node.kind)

    def term(self, term, env):
        if type(term) is not dict:
            return lean_value(term)
        if 'input' in term:
            return env[term['input']]
        if 'ok' in term:
            return '(V.ok ' + self.term(term['ok'], env) + ')'
        if 'err' in term:
            return '(V.err ' + lean_string(term['err']) + ')'
        if 'if' in term:
            return '(select ' + self.term(term['if'], env) + ' (fun _ => ' + self.term(term['then'], env) + ') (fun _ => ' + self.term(term['else'], env) + '))'
        return self.seq([self.term(x, env) for x in term['args']],
                        lambda ns: '(binary ' + str(OP_IDS[OPS[term['op']]]) + ' ' + ' '.join(ns) + ')')


def lean_refinement(value, refinement, ty):
    if ty.name == 'I64':
        low = refinement.get('min', I64_MIN)
        high = refinement.get('max', I64_MAX)
        return '(match ' + value + ' with | .int n => decide ((' + str(low) + ' : Int) ≤ n ∧ n ≤ (' + str(high) + ' : Int)) | _ => false)'
    if ty.name == 'Text':
        low = refinement.get('min_length', 0)
        high = refinement.get('max_length', 4096)
        return '(match ' + value + ' with | .text s => decide (' + str(low) + ' ≤ s.length ∧ s.length ≤ ' + str(high) + ') | _ => false)'
    if ty.name == 'Outcome':
        child = lean_refinement('v', refinement.get('ok', {}), ty.args[0])
        return '(match ' + value + ' with | .ok v => ' + child + ' | .err _ => true | _ => false)'
    constructor = 'bool _' if ty.name == 'Bool' else 'unit'
    return '(match ' + value + ' with | .' + constructor + ' => true | _ => false)'


def proof_source(program, fn, name, spec):
    if 'proof' not in spec:
        error('E_CONTRACT_PROOF', 'Specification has no finite proof obligation')
    translator = Translator(program)
    target = translator.function(name)
    parameters = [n for n, _ in fn.members]
    env = {n: 'x' + str(i) for i, n in enumerate(parameters)}
    expected = translator.term(spec['expected'], env)
    header = read_bytes(PROOFS / 'ContractModel.lean').decode('utf-8')
    # Generated binders may legitimately be unused (constant expected term, ignored parameter, unused let).
    # Only the unusedVariables linter is silenced, inside the hashed source; -DwarningAsError stays on the
    # command line for every other warning, and the kernel verdict on each `decide` is untouched.
    lines = [header, 'namespace PrimordialContract',
             'set_option linter.unusedVariables false',
             'set_option maxRecDepth 4096', 'set_option maxHeartbeats 8000000',
             *translator.definitions,
             'def expected' + ''.join(' (' + env[n] + ' : V)' for n in parameters) + ' : V := ' + expected,
             'def outputRefinement (result : V) : Bool := ' + lean_refinement('result', spec['output'], fn.result)]
    products = itertools.product(*(spec['proof']['domains'][n] for n in parameters))
    count = 0
    for count, values in enumerate(products, 1):
        args = ' '.join(lean_value(v) for v in values)
        # Every assertion reduces the generated body, never a host-computed result.
        lines.append('theorem obligation_' + str(count) + ' : (satisfies (' + target + ' ' + args + ') (expected ' + args + ') && outputRefinement (' + target + ' ' + args + ')) = true := by decide')
        lines.append('#print axioms obligation_' + str(count))
    lines.append('end PrimordialContract')
    return '\n'.join(lines) + '\n', count


def run_lean(lean, source, expected_count):
    raw_lean = Path(os.path.abspath(lean))
    lean = resolve_existing(lean)
    if lean.name in {'elan', 'elan-init'}:
        try:
            elan_cmd = shutil.which('elan') or str(raw_lean.with_name('elan'))
            which = subprocess.run([elan_cmd, 'which', 'lean'], capture_output=True, text=True, timeout=10)
            if which.returncode == 0 and which.stdout.strip():
                lean = resolve_existing(Path(which.stdout.strip()))
            else:
                lean = raw_lean
        except (subprocess.TimeoutExpired, OSError):
            lean = raw_lean
    try:
        version = subprocess.run([str(lean), '--version'], capture_output=True, text=True, timeout=10)
    except (subprocess.TimeoutExpired, OSError) as exc:
        error('E_PROOF_TOOL', str(exc))
    if version.returncode or not re.search(r'\bversion 4\.(3[5-9]|[4-9]\d)\.\d+\b', version.stdout):
        error('E_PROOF_TOOL', 'Lean 4.35.0+ is required')
    with tempfile.TemporaryDirectory(prefix='primordial-proof-') as tmp:
        path = Path(tmp) / 'Obligation.lean'
        path.write_text(source, encoding='utf-8')
        try:
            result = subprocess.run([str(lean), '-DwarningAsError=true', str(path)],
                                    cwd=tmp, capture_output=True, text=True, timeout=60,
                                    env={k: v for k, v in os.environ.items() if k not in {'LEAN_PATH', 'LEAN_SRC_PATH'}})
        except subprocess.TimeoutExpired:
            error('E_PROOF_TIMEOUT', 'Proof checker exceeded 60 seconds')
    output = result.stdout + result.stderr
    dependencies = re.findall(r"'PrimordialContract\.obligation_\d+' (?:does not depend on any axioms|depends on axioms: \[([^\]]*)\])", output)
    if result.returncode or len(dependencies) != expected_count:
        # Lean's linter notes name themselves; a lint promoted by -DwarningAsError is not a kernel verdict.
        what = ('Lean rejected the generated source on a linter promoted to an error (not a kernel verdict): '
                if 'linter can be disabled' in output else 'Lean rejected the finite obligation: ')
        error('E_CONTRACT_PROOF', what + output[:12000])
    for deps in dependencies:
        if any(x.strip() not in {'propext', 'Quot.sound', 'Classical.choice'} for x in deps.split(',') if x.strip()):
            error('E_PROOF_AXIOM', 'Unexpected theorem axiom: ' + deps)
    return {'toolchain': version.stdout.strip(), 'lean_sha256': digest(lean.read_bytes()),
            'proof_sha256': digest(source.encode()), 'cases': expected_count,
            'axiom_output': output, 'scope': 'exact finite input product only'}


def verifier_identity():
    # Bind generator + formal model + checker/evaluator, preventing stale approval
    # across an implementation-only edit to the verification machinery itself.
    base = Path(__file__).resolve().parent
    paths = [Path(__file__), base / 'general/model.py', base / 'general/parser.py',
             base / 'general/checker.py', base / 'general/evaluator.py',
             PROOFS / 'ContractModel.lean']
    return digest(canonical({p.name if p.parent == PROOFS else str(p.relative_to(base)): digest(p.read_bytes()) for p in paths}))


def authority_path(directory, root=None):
    directory = resolve_existing(directory)
    if not directory.is_dir() or directory.stat().st_mode & 0o077:
        error('E_CONTRACT_AUTHORITY', 'Authority directory must be private (0700)')
    if root is not None and (directory.is_relative_to(root) or root.is_relative_to(directory)):
        error('E_CONTRACT_AUTHORITY', 'Authority directory must be outside and separate from implementation root')
    key = directory / 'signing.key'
    if key.is_symlink() or not key.is_file() or key.stat().st_mode & 0o077:
        error('E_CONTRACT_AUTHORITY', 'Signing key must be a private regular file (0600)')
    secret = read_bytes(key, 32)
    if len(secret) != 32:
        error('E_CONTRACT_AUTHORITY', 'Invalid signing key')
    return directory, secret


def initialize_authority(directory):
    directory = Path(directory)
    directory.mkdir(mode=0o700, parents=False, exist_ok=False)
    fd = os.open(directory / 'signing.key', os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(secrets.token_bytes(32))
        stream.flush()
        os.fsync(stream.fileno())
    return {'status': 'authority_created', 'directory': str(directory.resolve())}


def approval_path(directory, name):
    if type(name) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', name):
        error('E_CONTRACT_AUTHORITY', 'Approval name must be a simple identifier')
    return directory / (name + '.json')


def expected_binding(program, spec_hash):
    return {'schema': APPROVAL, 'semantics': program.semantics,
            'program_hash': program.closure_hash, 'spec_hash': spec_hash,
            'verifier_hash': verifier_identity()}


def prove(source, root, spec_path, lean):
    program, fn, name, spec, _, _ = prepare(source, root, spec_path)
    text, count = proof_source(program, fn, name, spec)
    result = run_lean(lean, text, count)
    # Check refinement and predicate typing on every admitted domain point too.
    for values in itertools.product(*(spec['proof']['domains'][n] for n, _ in fn.members)):
        inputs = dict(zip((n for n, _ in fn.members), values))
        wanted = term_value(spec['expected'], inputs, fn.result)
        validate_value(wanted, fn.result, program, allow_opaque=False)
        if not refined(wanted, spec['output'], fn.result):
            error('E_REFINEMENT', 'Expected proof result violates output refinement')
    return {**result, 'status': 'proved', 'generated_source': text}


def approve(source, root, spec_path, authority, approval_name, lean=None):
    program, fn, name, spec, spec_hash, root = prepare(source, root, spec_path)
    directory, secret = authority_path(authority, root)
    proof = None
    if 'proof' in spec:
        if lean is None:
            error('E_PROOF_TOOL', 'Proof-bearing approval requires explicit pinned Lean path')
        # Reuse exact prepared in-memory source/spec rather than rereading mutable files.
        text, count = proof_source(program, fn, name, spec)
        proof = run_lean(lean, text, count)
        for values in itertools.product(*(spec['proof']['domains'][n] for n, _ in fn.members)):
            wanted = term_value(spec['expected'], dict(zip((n for n, _ in fn.members), values)), fn.result)
            validate_value(wanted, fn.result, program, allow_opaque=False)
            if not refined(wanted, spec['output'], fn.result):
                error('E_REFINEMENT', 'Proof result violates output refinement')
    payload = {**expected_binding(program, spec_hash), 'proof': proof}
    envelope = {'payload': payload, 'signature': hmac.new(secret, canonical(payload), hashlib.sha256).hexdigest()}
    path = approval_path(directory, approval_name)
    # No silent approval replacement. A new host decision gets a new explicit name.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(canonical(envelope) + b'\n')
        stream.flush()
        os.fsync(stream.fileno())
    return {'status': 'approved', 'approval': str(path), 'binding': payload}


def check_contract(source, root, spec_path, authority, approval_name, inputs, lean=None):
    program, fn, name, spec, spec_hash, root = prepare(source, root, spec_path)
    directory, secret = authority_path(authority, root)
    path = approval_path(directory, approval_name)
    if path.is_symlink():
        error('E_CONTRACT_AUTHORITY', 'Approval must not be a symlink')
    envelope, _ = read_json(path)
    keys(envelope, ('payload', 'signature'))
    if type(envelope['signature']) is not str or not re.fullmatch(r'[0-9a-f]{64}', envelope['signature']) or not hmac.compare_digest(envelope['signature'], hmac.new(secret, canonical(envelope['payload']), hashlib.sha256).hexdigest()):
        error('E_CONTRACT_APPROVAL', 'Approval signature mismatch')
    payload = envelope['payload']
    keys(payload, ('schema', 'semantics', 'program_hash', 'spec_hash', 'verifier_hash', 'proof'))
    for key, value in expected_binding(program, spec_hash).items():
        if payload[key] != value:
            error('E_CONTRACT_APPROVAL', 'Approval does not match current ' + key)
    if 'proof' in spec:
        if type(payload['proof']) is not dict:
            error('E_CONTRACT_APPROVAL', 'Missing approved proof metadata')
        if lean is None:
            error('E_PROOF_TOOL', 'Proof-bearing check requires explicit pinned Lean path')
        text, count = proof_source(program, fn, name, spec)
        checked_proof = run_lean(lean, text, count)
        if payload['proof'] is None or any(payload['proof'].get(k) != checked_proof[k] for k in ('proof_sha256', 'lean_sha256', 'cases')):
            error('E_CONTRACT_APPROVAL', 'Approved proof identity mismatch')
    elif payload['proof'] is not None:
        error('E_CONTRACT_APPROVAL', 'Unexpected approved proof')
    keys(inputs, [n for n, _ in fn.members])
    for parameter, ty in fn.members:
        validate_value(inputs[parameter], ty, program, allow_opaque=False)
        if not refined(inputs[parameter], spec['inputs'][parameter], ty):
            error('E_REFINEMENT', 'Input violates refinement: ' + parameter)
    value = evaluate(program, entry=name, inputs=inputs)
    if not refined(value, spec['output'], fn.result):
        error('E_REFINEMENT', 'Output violates refinement')
    wanted = term_value(spec['expected'], inputs, fn.result)
    validate_value(wanted, fn.result, program, allow_opaque=False)
    if canonical(value) != canonical(wanted):
        error('E_CONTRACT_POST', 'Result violates approved postcondition')
    covered = 'proof' in spec and all(any(canonical(inputs[n]) == canonical(v) for v in spec['proof']['domains'][n]) for n, _ in fn.members)
    return {'status': 'contract_checked', 'value': value, 'program_hash': program.closure_hash,
            'spec_hash': spec_hash, 'proof_applies_to_input': covered,
            'proof_scope': 'exact finite input product only' if 'proof' in spec else None}
