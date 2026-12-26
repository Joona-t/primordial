# SPDX-License-Identifier: AGPL-3.0-or-later
"""Compile hardening: operator rustc flags cleared and recorded, default notice bundle, explicit nesting bound.

Repair round 1 (validation/compile_hardening_scrutiny_r1): operator profile overrides cleared, recorded and
pinned (D7); the bundle directory is owned by the compile that created it (D8).
Repair round 2 (validation/compile_hardening_revalidation_r1): the artifact is the one Cargo reports for this
build, never an assumed path, and `CARGO_BUILD_TARGET` is cleared and recorded (D10).
Repair round 3 (validation/compile_hardening_revalidation_r2): `CARGO_INCREMENTAL` / `CARGO_BUILD_INCREMENTAL` are
cleared and recorded and `build.incremental=false` is pinned through --config (D11); the type nesting bound applies to
inferred types as well as annotations, so check, run and the native checker agree (D12).

Design: design/compile-hardening.md. Every native assertion runs the real backend and CLI; Cargo
absence is an error, not a skip.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))
from primordial.frontend import Diagnostic
from primordial.general import check_source, evaluate, load
from primordial.general.parser import MAX_NESTING, MAX_TYPE_NESTING
from primordial.general_ir import encode
from primordial import native_backend
from primordial.native_backend import (ARTIFACT_REPORT, CLEARED_VARIABLES, RELEASE_PROFILE, RUSTFLAGS_CHANNEL, built_executable,
                                       cargo_environment, compile_program, notices_path, tree_hash, write_notices)
from primordial.distribution_cli import configure_compile, notices_enabled

EXPLICIT = 'Source nesting exceeds ' + str(MAX_NESTING)
EXPLICIT_TYPE = 'Type nesting exceeds ' + str(MAX_TYPE_NESTING)
TINY ='module main;\ntask main()->I64 effects[]{return 41+1;}\n'


def shape(kind, n):
    """A general program whose body nests `n` levels in one syntactic shape; the task type follows the shape."""
    if kind == 'paren':
        body, typ = '(' * n + '1' + ')' * n, 'I64'
    elif kind == 'neg':
        body, typ = '-(' * n + '1' + ')' * n, 'I64'
    elif kind == 'not':
        body, typ = '!' * n + 'true', 'Bool'
    elif kind == 'call':
        body, typ = 'f(' * n + '1' + ')' * n, 'I64'
    elif kind == 'list':
        body, typ = '[' * n + '1' + ']' * n, 'List<' * n + 'I64' + '>' * n
    elif kind == 'if':
        body, typ = ''.join('if true {return ' for _ in range(n)) + '1' + ''.join(';} else {return 0;}' for _ in range(n)), 'I64'
    elif kind == 'spine':
        body, typ = '+'.join(['1'] * n), 'I64'
    elif kind == 'index':
        body, typ = 'xs' + '[0]' * n, 'I64'
    else:
        raise ValueError(kind)
    params = '(xs:' + 'List<' * n + 'I64' + '>' * n + ')' if kind == 'index' else '()'
    return 'module main;\nfn f(x:I64)->I64{return x;}\ntask main' + params + '->' + typ + ' effects[]{return ' + body + ';}\n'


def host_triple():
    """The toolchain's host triple, from `rustc -vV`; the same rustc the backend's `toolchain` field reports."""
    verbose = subprocess.run(['rustc', '-vV'], capture_output=True, text=True, check=True, timeout=60).stdout
    return next(line.split(':', 1)[1].strip() for line in verbose.splitlines() if line.startswith('host:'))


def cli_env(extra=None):
    environment = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
    environment['PYTHONPATH'] = str(LANGUAGE)
    environment.update(extra or {})
    return environment


def interpreters():
    """Every distinct interpreter on this host that imports the package: the running one plus well-known names."""
    candidates = [sys.executable, shutil.which('python3.11'), shutil.which('python3'), str(LANGUAGE.parent / '.venv' / 'bin' / 'python')]
    found = {}
    for candidate in candidates:
        if not candidate or not Path(candidate).is_file():
            continue
        real = os.path.realpath(candidate)
        if real in found:
            continue
        probe = subprocess.run([candidate, '-c', 'import primordial'], env=cli_env(), capture_output=True, timeout=60)
        if probe.returncode == 0:
            found[real] = candidate
    return list(found.values())


class NestingBoundTests(unittest.TestCase):
    def check_cli(self, python, source, command='check', extra_args=(), extra_env=None, timeout=120):
        with tempfile.TemporaryDirectory(prefix='primordial-nesting-') as td:
            path = Path(td) / 'main.prm'
            path.write_text(source)
            process = subprocess.run([python, '-m', 'primordial', command, str(path), '--json', *extra_args], cwd=td,
                                     env=cli_env(extra_env), capture_output=True, text=True, timeout=timeout)
            self.assertEqual('', process.stderr, 'a nesting rejection is a diagnostic, never a traceback: ' + process.stderr[-800:])
            return json.loads(process.stdout)

    def outcome(self, source):
        try:
            check_source(source)
        except Diagnostic as error:
            return error.code, error.message, error.line, error.column
        return 'ok'

    def test_bound_is_the_language_constant(self):
        self.assertEqual(256, MAX_NESTING, 'SPEC-v1 aligns the expression nesting bound with the 256 call-depth constant')

    def test_tree_depth_spine_and_parser_recursion_each_fire_at_the_constant(self):
        """A left spine recurses almost nothing in the parser; parentheses build almost no tree. Each bound fires at 256."""
        # `1+1+...+1` with n terms is a binary spine of depth n under the body block: n = 255 is depth 256.
        self.assertEqual('ok', self.outcome(shape('spine', MAX_NESTING - 1)))
        code, message, line, column = self.outcome(shape('spine', MAX_NESTING))
        self.assertEqual(('E_LIMIT', EXPLICIT), (code, message))
        self.assertTrue(line > 0 and column > 0, 'the rejection carries a source span')
        # `(((1)))` with n parentheses is n + 1 nested parser expressions and a tree of depth 2.
        self.assertEqual('ok', self.outcome(shape('paren', MAX_NESTING - 1)))
        code, message, line, column = self.outcome(shape('paren', MAX_NESTING))
        self.assertEqual(('E_LIMIT', EXPLICIT), (code, message))
        self.assertTrue(line > 0 and column > 0)

    def test_every_shape_rejects_explicitly_before_any_host_backstop(self):
        """For each shape the largest accepted depth lies in [MAX_NESTING/2 - 2, MAX_NESTING] and the next depth is the explicit E_LIMIT."""
        for kind in ('paren', 'neg', 'not', 'call', 'list', 'if', 'spine', 'index'):
            with self.subTest(shape=kind):
                low, high = 1, 2 * MAX_NESTING + 8
                self.assertEqual('ok', self.outcome(shape(kind, low)))
                self.assertNotEqual('ok', self.outcome(shape(kind, high)))
                while high - low > 1:
                    mid = (low + high) // 2
                    if self.outcome(shape(kind, mid)) == 'ok':
                        low = mid
                    else:
                        high = mid
                self.assertGreaterEqual(low, MAX_NESTING // 2 - 2, kind + ' accepts far less than the documented bound')
                self.assertLessEqual(low, MAX_NESTING, kind + ' accepts more than the documented bound')
                # The list and index shapes carry an equally deep type annotation, whose own bound (128) fires first.
                explicit = EXPLICIT_TYPE if kind in {'list', 'index'} else EXPLICIT
                rejected = self.outcome(shape(kind, high))
                self.assertEqual(('E_LIMIT', explicit), rejected[:2], (kind, high, rejected))
                self.assertTrue(rejected[2] > 0 and rejected[3] > 0, (kind, rejected))
                # Well past the bound an explicit check still fires first; neither RecursionError backstop is reached.
                for n in (high + 1, 2 * MAX_NESTING, 2 * MAX_NESTING + 300):
                    self.assertEqual(('E_LIMIT', explicit), self.outcome(shape(kind, n))[:2], (kind, n))

    def test_type_nesting_bound_matches_the_native_checker(self):
        """Type annotations nest at most 128 levels, the native checker's own bound; the IR at 128 passes that checker."""
        def typed(n):
            return 'module main;\ntask main(xs:' + 'List<' * n + 'I64' + '>' * n + ')->I64 effects[]{return 1;}\n'
        self.assertEqual('ok', self.outcome(typed(MAX_TYPE_NESTING)))
        code, message, line, column = self.outcome(typed(MAX_TYPE_NESTING + 1))
        self.assertEqual(('E_LIMIT', EXPLICIT_TYPE), (code, message))
        self.assertTrue(line > 0 and column > 0)
        for n in (2 * MAX_TYPE_NESTING, 4 * MAX_TYPE_NESTING + 200):
            self.assertEqual(('E_LIMIT', EXPLICIT_TYPE), self.outcome(typed(n))[:2], n)
        # A speculative `name<...>` that fails to parse as type arguments leaves the bound intact afterwards.
        self.assertEqual('ok', self.outcome('module main;\ntask main(a:I64,b:I64)->Bool effects[]{let x = a < b; return x && (1 < 2);}\n'))
        with tempfile.TemporaryDirectory(prefix='primordial-type-nesting-') as td:
            path = Path(td) / 'ir.json'
            path.write_bytes(encode(check_source(typed(MAX_TYPE_NESTING))))
            verdict = subprocess.run([sys.executable, '-m', 'primordial', 'verify', str(path), '--json'],
                                     env=cli_env(), capture_output=True, text=True, timeout=120)
            self.assertEqual(0, verdict.returncode, verdict.stdout + verdict.stderr)
            self.assertEqual('primordial-ir-1', json.loads(verdict.stdout)['format'])

    def test_explicit_type_argument_beyond_the_bound_is_e_limit_not_e_parse(self):
        """compile_hardening_revalidation_r3 (low): `id<List<...129...>>(xs)` was `E_PARSE "Expected expression"` because the
        speculative `name<` parse swallowed the bound's Diagnostic and rewound to read `<` as a comparison. The bound's own
        refusal now propagates with its span; 128 parses and checks, and a real comparison still parses."""
        def generic(n):
            deep = 'List<' * n + 'I64' + '>' * n
            return ('module main;\nfn id<T>(x:T)->T{return x;}\ntask main(xs:' + deep + ')->I64 effects[]{let y = id<' + deep
                    + '>(xs); return 1;}\n')
        self.assertEqual('ok', self.outcome(generic(MAX_TYPE_NESTING)))
        code, message, line, column = self.outcome(generic(MAX_TYPE_NESTING + 1))
        self.assertEqual(('E_LIMIT', EXPLICIT_TYPE), (code, message))
        self.assertTrue(line > 0 and column > 0, 'the refusal carries the type argument\'s span')
        # The annotation at 128 is fine and only the type argument is too deep: still the bound's refusal.
        narrow = 'List<' * MAX_TYPE_NESTING + 'I64' + '>' * MAX_TYPE_NESTING
        wide = 'List<' * (MAX_TYPE_NESTING + 1) + 'I64' + '>' * (MAX_TYPE_NESTING + 1)
        only_argument = ('module main;\nfn id<T>(x:T)->T{return x;}\ntask main(xs:' + narrow + ')->I64 effects[]{let y = id<' + wide
                         + '>(xs); return 1;}\n')
        self.assertEqual(('E_LIMIT', EXPLICIT_TYPE), self.outcome(only_argument)[:2])
        for python in interpreters():
            self.assertEqual(('E_LIMIT', EXPLICIT_TYPE), tuple(self.check_cli(python, generic(MAX_TYPE_NESTING + 1))['diagnostic'][k] for k in ('code', 'message')), python)
        self.assertEqual('ok', self.outcome('module main;\ntask main(a:I64,b:I64)->Bool effects[]{let x = a < b; return x && (1 < 2);}\n'))

    def test_inferred_type_nesting_is_bounded_like_annotations(self):
        """D12: a type the checker infers, with no annotation anywhere near it, obeys the same 128 bound as an annotation.

        Before the repair `[[[…]]]` 129 deep passed `check` and ran on both interpreters while `compile` was refused by the
        native checker (`E_IR_LIMIT "Type nesting exceeds128"`). Three inferred shapes: a bare list literal, an at-bound
        annotated parameter wrapped one more level by a literal, and a generic call whose result type is one level deeper
        than its explicit type argument. At the bound the IR passes the native checker; one past it `check` and `run` refuse
        on every interpreter with the annotation's own code and message, a span, and an empty stderr.
        """
        def literal(n):
            return 'module main;\ntask main()->I64 effects[]{let v = ' + '[' * n + '1' + ']' * n + ';return 1;}\n'

        def wrapped(n):
            deep = 'List<' * MAX_TYPE_NESTING + 'I64' + '>' * MAX_TYPE_NESTING
            return 'module main;\ntask main(xs:' + deep + ')->I64 effects[]{let v = ' + '[' * n + 'xs' + ']' * n + ';return 1;}\n'

        def generic(n):
            arg = 'List<' * n + 'I64' + '>' * n
            return ('module main;\nfn w<T>(x:T)->List<T>{return [x];}\n'
                    'task main(xs:' + arg + ')->I64 effects[]{let v = w<' + arg + '>(xs);return 1;}\n')
        self.assertEqual('ok', self.outcome(literal(MAX_TYPE_NESTING)))
        self.assertEqual('ok', self.outcome(wrapped(0)))
        self.assertEqual('ok', self.outcome(generic(MAX_TYPE_NESTING - 1)), 'type argument 127 deep, result 128 deep')
        for name, source in (('list literal', literal(MAX_TYPE_NESTING + 1)), ('deep list literal', literal(2 * MAX_TYPE_NESTING - 2)),
                             ('wrapped parameter', wrapped(1)), ('generic result', generic(MAX_TYPE_NESTING))):
            with self.subTest(name):
                code, message, line, column = self.outcome(source)
                self.assertEqual(('E_LIMIT', EXPLICIT_TYPE), (code, message))
                self.assertTrue(line > 0 and column > 0)
        # Parsing precedes checking: from 255 unannotated brackets on, the parser's own source bound (256, counted with the
        # enclosing block) fires first, so the type bound owns 129..254 and the source bound everything deeper. Measured, not assumed.
        self.assertEqual(('E_LIMIT', EXPLICIT), self.outcome(literal(2 * MAX_TYPE_NESTING))[:2])
        pythons = interpreters()
        self.assertIn(os.path.realpath(sys.executable), [os.path.realpath(p) for p in pythons])
        for python in pythons:
            for command in ('check', 'run'):
                result = self.check_cli(python, literal(MAX_TYPE_NESTING + 1), command=command)
                self.assertEqual('error', result['status'], (python, command, result))
                self.assertEqual(('E_LIMIT', EXPLICIT_TYPE), (result['diagnostic']['code'], result['diagnostic']['message']), (python, command, result))
                self.assertIsNotNone(result['diagnostic']['span'], result)
            self.assertEqual(1, self.check_cli(python, literal(MAX_TYPE_NESTING), command='run')['value'], 'at the bound the program runs')
        with tempfile.TemporaryDirectory(prefix='primordial-inferred-type-') as td:
            path = Path(td) / 'ir.json'
            path.write_bytes(encode(check_source(literal(MAX_TYPE_NESTING))))
            verdict = subprocess.run([sys.executable, '-m', 'primordial', 'verify', str(path), '--json'],
                                     env=cli_env(), capture_output=True, text=True, timeout=120)
            self.assertEqual(0, verdict.returncode, 'the native checker accepts the inferred type at the bound: ' + verdict.stdout + verdict.stderr)
            self.assertEqual('primordial-ir-1', json.loads(verdict.stdout)['format'])

    def test_same_program_is_rejected_identically_by_every_interpreter(self):
        pythons = interpreters()
        self.assertIn(os.path.realpath(sys.executable), [os.path.realpath(p) for p in pythons])
        for kind, n in (('spine', MAX_NESTING), ('paren', MAX_NESTING), ('neg', MAX_NESTING), ('if', MAX_NESTING), ('list', 2 * MAX_NESTING)):
            with self.subTest(shape=kind, python_count=len(pythons)):
                source = shape(kind, n)
                results = [self.check_cli(python, source) for python in pythons]
                for result in results:
                    self.assertEqual('E_LIMIT', result['diagnostic']['code'], result)
                    self.assertEqual(EXPLICIT_TYPE if kind == 'list' else EXPLICIT, result['diagnostic']['message'], result)
                    self.assertIsNotNone(result['diagnostic']['span'], result)
                # `source` names each run's temporary file; everything else (code, message, line, column, module, span) must agree.
                self.assertEqual(1, len({json.dumps({k: v for k, v in r['diagnostic'].items() if k != 'source'}, sort_keys=True) for r in results}),
                                 'interpreters disagree: ' + json.dumps(results))
                # The in-process API and the CLI agree on the same program.
                code, message, line, column = self.outcome(source)
                self.assertEqual((code, message), (results[0]['diagnostic']['code'], results[0]['diagnostic']['message']))
                self.assertEqual((line, column), (results[0]['diagnostic']['line'], results[0]['diagnostic']['column']))

    def test_depth_at_the_bound_checks_compiles_runs_and_passes_the_native_checker(self):
        """Programs at the bound (tree depth 256) go through check, IR encoding, the native checker, Cargo and both engines."""
        source = ('module main;\n'
                  'fn f(x:I64)->I64{return x;}\n'
                  'task spine()->I64 effects[]{return ' + '+'.join(['1'] * (MAX_NESTING - 1)) + ';}\n'
                  'task nested()->I64 effects[]{return ' + ''.join('if true {return ' for _ in range(MAX_NESTING // 2 - 1))
                  + '7' + ''.join(';} else {return 0;}' for _ in range(MAX_NESTING // 2 - 1)) + ';}\n'
                  'task calls()->I64 effects[]{return ' + 'f(' * (MAX_NESTING - 2) + '3' + ')' * (MAX_NESTING - 2) + ';}\n')
        with tempfile.TemporaryDirectory(prefix='primordial-nesting-native-') as td:
            root = Path(td)
            (root / 'main.prm').write_text(source)
            program = load(root / 'main.prm')
            result = compile_program(program, root / 'deep', emit_ir=root / 'deep.ir.json', notices=False)
            self.assertEqual('compiled', result['status'])
            verdict = subprocess.run([sys.executable, '-m', 'primordial', 'verify', str(root / 'deep.ir.json'), '--json'],
                                     env=cli_env(), capture_output=True, text=True, timeout=120)
            self.assertEqual(0, verdict.returncode, verdict.stdout + verdict.stderr)
            self.assertEqual('primordial-ir-1', json.loads(verdict.stdout)['format'])
            ir = json.loads((root / 'deep.ir.json').read_text())

            def depth(node):
                stack, deepest = [(node, 1)], 0
                while stack:
                    current, n = stack.pop()
                    deepest = max(deepest, n)
                    stack.extend((child, n + 1) for child in current['children'])
                return deepest
            depths = {d['name']: depth(d['body']) for d in ir['declarations'] if d['kind'] in {'fn', 'task'}}
            self.assertEqual(MAX_NESTING, depths['spine'], depths)
            self.assertLessEqual(max(depths.values()), MAX_NESTING, 'the frontend never emits IR deeper than its bound')
            for entry, want in (('spine', MAX_NESTING - 1), ('nested', 7), ('calls', 3)):
                native = subprocess.run([str(root / 'deep'), '--entry', entry, '--json'], capture_output=True, text=True, timeout=60,
                                        env={**os.environ, 'PATH': '/nonexistent'})
                self.assertEqual(0, native.returncode, native.stdout + native.stderr)
                self.assertEqual(want, json.loads(native.stdout)['value'])
                self.assertEqual(want, evaluate(program, entry=entry))

    def test_native_checker_bound_is_512_and_documented_as_the_wider_one(self):
        """The native checker's depth bound (512) is wider than the frontend's; IR deepened past 512 by hand is E_IR_LIMIT."""
        source = 'module main;\ntask main()->Bool effects[]{return ' + '!' * 200 + 'true;}\n'
        with tempfile.TemporaryDirectory(prefix='primordial-nesting-ir-') as td:
            root = Path(td)
            (root / 'main.prm').write_text(source)
            ir = json.loads(encode(load(root / 'main.prm')))
            body = next(d for d in ir['declarations'] if d['name'] == 'main')['body']

            def innermost(node):
                while node['children']:
                    node = node['children'][0]
                return node

            original = json.dumps(body['children'][0])

            def deepen(grafts):
                """Graft `grafts` copies of the original 200-deep chain under the leaf: depth 1 + 200 * (grafts + 1) + 1."""
                document = json.loads(json.dumps(ir))
                chain = next(d for d in document['declarations'] if d['name'] == 'main')['body']['children'][0]
                leaf = innermost(chain)
                for _ in range(grafts):
                    graft = json.loads(original)
                    leaf['kind'], leaf['data'], leaf['children'], leaf['type'] = graft['kind'], graft['data'], graft['children'], graft['type']
                    leaf = innermost(graft)
                return document

            def verify(document):
                path = root / 'spliced.json'
                path.write_text(json.dumps(document, sort_keys=True))
                process = subprocess.run([sys.executable, '-m', 'primordial', 'verify', str(path), '--json'],
                                         env=cli_env(), capture_output=True, text=True, timeout=120)
                path.unlink()
                return process.returncode, json.loads(process.stdout)
            # The test's own JSON handling of documents deeper than the frontend ever emits needs a taller host stack;
            # this is test scaffolding, not product behaviour.
            limit = sys.getrecursionlimit()
            sys.setrecursionlimit(max(limit, 20000))
            try:
                code, verdict = verify(json.loads(json.dumps(ir)))
                self.assertEqual(0, code, verdict)
                # One graft: depth 402, between the frontend bound and the native bound; the native checker accepts it.
                code, verdict = verify(deepen(1))
                self.assertEqual(0, code, 'depth 402 is accepted by the native checker: ' + json.dumps(verdict))
                # Two grafts: depth 602 > 512; the native checker refuses with its own code.
                code, verdict = verify(deepen(2))
                self.assertEqual(1, code, verdict)
                self.assertEqual('E_IR_LIMIT', verdict['diagnostic']['code'], verdict)
                self.assertEqual('Expression resource bound exceeded', verdict['diagnostic']['message'], verdict)
            finally:
                sys.setrecursionlimit(limit)


class RustflagsAndNoticesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if shutil.which('cargo') is None:
            raise RuntimeError('Compile hardening tests require Cargo; absence is not a skip')
        cls.temp = tempfile.TemporaryDirectory(prefix='primordial-compile-hardening-')
        cls.root = Path(cls.temp.name)
        (cls.root / 'tiny.prm').write_text(TINY)
        cls.program = check_source(TINY)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_cargo_environment_clears_every_rustc_flag_spelling_and_records_names_only(self):
        operator = {'PATH': '/usr/bin', 'RUSTFLAGS': '--cap-lints=warn', 'CARGO_ENCODED_RUSTFLAGS': 'secret-value',
                    'CARGO_BUILD_RUSTFLAGS': '-Cdebuginfo=2', 'CARGO_TARGET_AARCH64_APPLE_DARWIN_RUSTFLAGS': '-Ctarget-cpu=native',
                    'CARGO_TARGET_DIR': '/elsewhere', 'RUSTFLAGS_EXTRA': 'kept', 'CARGO_HOME': '/home/x/.cargo'}
        env, cleared = cargo_environment(['--remap-path-prefix=/a=/b', '--remap-path-prefix=/c=/d'], environ=operator)
        self.assertEqual(['CARGO_BUILD_RUSTFLAGS', 'CARGO_ENCODED_RUSTFLAGS', 'CARGO_TARGET_AARCH64_APPLE_DARWIN_RUSTFLAGS', 'RUSTFLAGS'], cleared)
        self.assertEqual('--remap-path-prefix=/a=/b\x1f--remap-path-prefix=/c=/d', env[RUSTFLAGS_CHANNEL])
        self.assertEqual({'PATH', 'CARGO_TARGET_DIR', 'RUSTFLAGS_EXTRA', 'CARGO_HOME', RUSTFLAGS_CHANNEL}, set(env))
        self.assertNotIn('secret-value', json.dumps(cleared))
        env, cleared = cargo_environment(environ={'PATH': '/usr/bin'})
        self.assertEqual(([], {'PATH': '/usr/bin'}), (cleared, env), 'without flags nothing is added')

    def test_cargo_environment_clears_profile_overrides_and_records_names_only(self):
        """D7: CARGO_PROFILE_<profile>_<key> variables are cleared and named like the rustc-flag spellings."""
        operator = {'PATH': '/usr/bin', 'CARGO_PROFILE_RELEASE_OPT_LEVEL': '1', 'CARGO_PROFILE_DEV_DEBUG': '2',
                    'CARGO_PROFILE_RELEASE_PACKAGE_AHASH_OPT_LEVEL': '0', 'CARGO_PROFILES': 'kept', 'CARGO_HOME': '/home/x/.cargo'}
        env, cleared = cargo_environment(environ=operator)
        self.assertEqual(['CARGO_PROFILE_DEV_DEBUG', 'CARGO_PROFILE_RELEASE_OPT_LEVEL', 'CARGO_PROFILE_RELEASE_PACKAGE_AHASH_OPT_LEVEL'], cleared)
        self.assertEqual({'PATH', 'CARGO_PROFILES', 'CARGO_HOME'}, set(env))
        self.assertTrue(all(CLEARED_VARIABLES.match(name) for name in cleared))
        for key in RELEASE_PROFILE:
            self.assertIn('profile.release.' + key + '=', ' '.join(native_backend.release_profile_config()), 'every pinned key reaches the command line')
        self.assertEqual(['[profile.release]'] + [k + '=' + native_backend.toml_value(v) for k, v in RELEASE_PROFILE.items()],
                         native_backend.release_manifest_profile().splitlines(), 'the manifest and the --config pins come from one table')

    def test_cargo_environment_clears_incremental_spellings_and_pins_build_incremental(self):
        """D11: CARGO_INCREMENTAL and CARGO_BUILD_INCREMENTAL outrank `profile.release.incremental`; both are cleared and
        named, and `build.incremental=false` is pinned through --config, which outranks a config file's `[build]` table."""
        operator = {'PATH': '/usr/bin', 'CARGO_INCREMENTAL': '1', 'CARGO_BUILD_INCREMENTAL': 'true', 'CARGO_INCREMENTAL_EXTRA': 'kept',
                    'CARGO_BUILD_JOBS': '2', 'CARGO_HOME': '/home/x/.cargo'}
        env, cleared = cargo_environment(environ=operator)
        self.assertEqual(['CARGO_BUILD_INCREMENTAL', 'CARGO_INCREMENTAL'], cleared)
        self.assertEqual({'PATH', 'CARGO_INCREMENTAL_EXTRA', 'CARGO_BUILD_JOBS', 'CARGO_HOME'}, set(env), 'only the two spellings are cleared')
        self.assertTrue(all(CLEARED_VARIABLES.match(name) for name in cleared))
        self.assertEqual({'incremental': False}, native_backend.BUILD_CONFIG)
        self.assertEqual(['--config', 'build.incremental=false'], native_backend.build_config())
        self.assertFalse(RELEASE_PROFILE['incremental'], 'the build key and the profile key pin the same answer')

    def test_operator_profile_overrides_do_not_change_the_binary_and_are_recorded(self):
        """D7: profile variables and [profile.release] tables in config files Cargo can see leave the binary unchanged.

        Three channels: `CARGO_PROFILE_RELEASE_*` in the environment (cleared and recorded), a `.cargo/config.toml` in the
        operator's cwd (no longer on Cargo's search path, which starts at the staged manifest), and a `.cargo/config.toml`
        above the target root (on the search path: only the `--config` pins stop it). The last needs its own target
        directory, so it is a cold build. D11 adds the incremental channels to each: `CARGO_INCREMENTAL` and
        `CARGO_BUILD_INCREMENTAL` in the environment (cleared and recorded) and `[build] incremental = true` in both config
        files (pinned off by `--config build.incremental=false`); before the repair each of them changed the binary.
        """
        # The CLI builds below embed the entry path `tiny.prm` for the binary's lock check (native_perf repair 2), so the
        # clean library build names the same path: like for like, the only variable is the operator environment.
        clean = compile_program(self.program, self.root / 'tiny-profile-clean', entry_path='tiny.prm', notices=False)
        self.assertEqual(RELEASE_PROFILE, clean['release_profile'])
        override = '[profile.release]\nopt-level = 1\ndebug = 2\nlto = true\ncodegen-units = 1\npanic = "abort"\nstrip = "none"\nsplit-debuginfo = "packed"\n[build]\nrustflags = ["-Cdebuginfo=2"]\nincremental = true\n'
        work = self.root / 'profile-work'
        (work / '.cargo').mkdir(parents=True)
        (work / 'tiny.prm').write_text(TINY)
        (work / '.cargo' / 'config.toml').write_text(override)
        variables = {'CARGO_PROFILE_RELEASE_OPT_LEVEL': '1', 'CARGO_PROFILE_RELEASE_DEBUG': '2', 'CARGO_PROFILE_RELEASE_LTO': 'fat',
                     'CARGO_INCREMENTAL': '1', 'CARGO_BUILD_INCREMENTAL': 'true'}
        process = subprocess.run([sys.executable, '-m', 'primordial', 'compile', 'tiny.prm', '--output', 'tiny-profile', '--json'],
                                 cwd=work, env=cli_env(variables), capture_output=True, text=True, timeout=900)
        self.assertEqual(0, process.returncode, process.stdout + process.stderr)
        result = json.loads(process.stdout)
        self.assertEqual(clean['binary_sha256'], result['binary_sha256'], 'neither the variables nor the cwd config file change the binary')
        expected = sorted({k for k in os.environ if CLEARED_VARIABLES.match(k)} | set(variables))
        self.assertEqual(expected, result['cleared_environment'], result)
        self.assertNotIn('fat', json.dumps(result['cleared_environment']), 'names only, never values')
        self.assertEqual(RELEASE_PROFILE, result['release_profile'])
        self.assertNotIn(b'/.cargo/registry', (work / 'tiny-profile').read_bytes())
        # A config file Cargo does see: the target root's ancestor. Fresh target, cold build, same binary.
        above = self.root / 'profile-above'
        (above / '.cargo').mkdir(parents=True)
        (above / '.cargo' / 'config.toml').write_text(override)
        (above / 'tiny.prm').write_text(TINY)
        process = subprocess.run([sys.executable, '-m', 'primordial', 'compile', 'tiny.prm', '--output', 'tiny-above', '--no-notices', '--json'],
                                 cwd=above, env=cli_env({'PRIMORDIAL_CARGO_TARGET_DIR': str(above / 'target')}), capture_output=True, text=True, timeout=1800)
        self.assertEqual(0, process.returncode, process.stdout + process.stderr)
        result = json.loads(process.stdout)
        self.assertTrue((above / 'target' / 'program-build' / 'Cargo.toml').is_file(), 'the build ran under the directory holding the config file')
        self.assertEqual(clean['binary_sha256'], result['binary_sha256'], 'a [profile.release] table above the build is overridden by the pins')
        self.assertEqual(sorted(k for k in os.environ if CLEARED_VARIABLES.match(k)), result['cleared_environment'])
        # Cargo creates `<target>/release/incremental/` in every layout; an incremental build is what leaves entries inside it
        # (the validator's probe found `primordial_program-…` there). Pinned off, the directory stays empty after a cold build.
        self.assertEqual([], sorted(p.name for p in (above / 'target' / 'release' / 'incremental').iterdir()),
                         '[build] incremental = true above the build is pinned off: no incremental artifacts')

    def test_operator_rustflags_do_not_reach_the_binary_and_are_recorded(self):
        """Two roots, four operator spellings between them: identical binaries and bundles, remap intact, names recorded."""
        results, binaries, bundles = {}, {}, {}
        settings = {
            'alpha': {'RUSTFLAGS': '--cap-lints=warn', 'CARGO_BUILD_RUSTFLAGS': '-Cdebuginfo=0'},
            'beta': {'CARGO_ENCODED_RUSTFLAGS': '--cap-lints=warn', 'CARGO_TARGET_AARCH64_APPLE_DARWIN_RUSTFLAGS': '--cap-lints=warn',
                     'CARGO_TARGET_X86_64_UNKNOWN_LINUX_GNU_RUSTFLAGS': '--cap-lints=warn'},
        }
        for name, variables in settings.items():
            root = self.root / name
            root.mkdir()
            shutil.copytree(LANGUAGE / 'apps', root / 'apps', ignore=shutil.ignore_patterns('__pycache__', '*.sqlite*'))
            process = subprocess.run([sys.executable, '-m', 'primordial', 'compile', 'apps/indexer.prm', '--output', 'indexer', '--json'],
                                     cwd=root, env=cli_env(variables), capture_output=True, text=True, timeout=900)
            self.assertEqual(0, process.returncode, process.stdout + process.stderr)
            result = json.loads(process.stdout)
            self.assertEqual('compiled', result['status'])
            self.assertEqual(sorted(variables), result['cleared_environment'], result)
            self.assertEqual(RUSTFLAGS_CHANNEL, result['rustflags_channel'])
            for value in variables.values():
                self.assertNotIn(value, json.dumps(result), 'values are never recorded')
            binary = (root / 'indexer').read_bytes()
            self.assertEqual(result['binary_sha256'], hashlib.sha256(binary).hexdigest())
            self.assertNotIn(b'/.cargo/registry', binary, 'the registry path must be remapped despite operator flags')
            self.assertNotIn(str(root).encode(), binary)
            self.assertIn('/primordial-build/registry', result['path_remap'].values())
            results[name], binaries[name] = result, result['binary_sha256']
            bundle = root / 'indexer.notices'
            self.assertTrue(bundle.is_dir())
            self.assertEqual('indexer.notices', result['notices']['path'], 'reported as the output was given (relative to the cwd)')
            self.assertEqual(tree_hash(bundle), result['notices']['sha256'])
            bundles[name] = result['notices']['sha256']
        self.assertEqual(1, len(set(binaries.values())), binaries)
        self.assertEqual(1, len(set(bundles.values())), bundles)
        self.assertEqual(results['alpha']['path_remap'], results['beta']['path_remap'])

    def test_default_notice_bundle_is_written_beside_the_binary_and_recorded(self):
        output = self.root / 'tiny-default'
        result = compile_program(self.program, output)
        bundle = notices_path(output)
        self.assertEqual(output.parent / 'tiny-default.notices', bundle)
        self.assertTrue((bundle / 'THIRD-PARTY-NOTICES.md').is_file())
        record = json.loads((bundle / 'third-party-notices.json').read_text())
        self.assertEqual('.', record['output'], 'the recorded location is the bundle itself: independent of root and output name')
        self.assertIn(record['status'], {'complete', 'incomplete'})
        self.assertEqual(result['notices'], {'path': str(bundle), 'status': record['status'], 'sha256': tree_hash(bundle),
                                             'packages': len(record['packages']), 'unresolved': len(record['unresolved'])})
        self.assertTrue(result['notices']['packages'] > 50, result['notices'])
        self.assertFalse((bundle / '.staging').exists(), 'the staging child is gone once the bundle is in place')
        self.assertEqual(sorted(k for k in os.environ if CLEARED_VARIABLES.match(k)), result['cleared_environment'])
        for crate in record['packages']:
            for file in crate['files']:
                copied = bundle / (crate['name'] + '-' + crate['version']) / file['path']
                self.assertEqual(file['sha256'], hashlib.sha256(copied.read_bytes()).hexdigest(), file)
        # The same program compiled again to another name yields the same bundle hash: the bundle does not depend on the output path.
        again = compile_program(self.program, self.root / 'tiny-again')
        self.assertEqual(result['notices']['sha256'], again['notices']['sha256'])
        self.assertEqual(result['binary_sha256'], again['binary_sha256'])

    def test_no_notices_skips_the_bundle_and_records_null(self):
        output = self.root / 'tiny-silent'
        result = compile_program(self.program, output, notices=False)
        self.assertTrue(output.is_file())
        self.assertFalse(notices_path(output).exists())
        self.assertIsNone(result['notices'])
        parser = argparse.ArgumentParser()
        configure_compile(parser)
        self.assertTrue(notices_enabled(parser.parse_args([])), 'the bundle is on by default')
        self.assertFalse(notices_enabled(parser.parse_args(['--no-notices'])))
        self.assertTrue(notices_enabled(argparse.Namespace()), 'a parser without the option keeps the default')

    def test_existing_bundle_directory_is_refused_before_any_build(self):
        output = self.root / 'tiny-collision'
        notices_path(output).mkdir()
        (notices_path(output) / 'keep.txt').write_text('operator data\n')
        with self.assertRaises(Diagnostic) as caught:
            compile_program(self.program, output)
        self.assertEqual(('E_HOST_IO', 'Native output already exists'), (caught.exception.code, caught.exception.message))
        self.assertFalse(output.exists(), 'no binary is written when the bundle location is taken')
        self.assertEqual('operator data\n', (notices_path(output) / 'keep.txt').read_text(), 'the existing directory is untouched')
        with self.assertRaises(Diagnostic) as caught:
            compile_program(self.program, output, emit_ir=notices_path(self.root / 'tiny-other'))
        self.assertEqual('E_HOST_IO', caught.exception.code)

    def test_bundle_directory_appearing_during_the_build_is_refused_and_left_intact(self):
        """D8: the pre-build check passed, then the directory appeared before the bundle was written.

        compile refuses with E_HOST_IO, removes the binary it wrote, and neither deletes nor adds to a directory it
        did not create. The rival is simulated inside the build lock, where the validator's probe created it.
        """
        output = self.root / 'tiny-race'
        rival = notices_path(output)
        real_lock = native_backend.build_lock

        @contextmanager
        def lock_then_rival():
            with real_lock() as target:
                rival.mkdir()
                (rival / 'keep.txt').write_text('operator data\n')
                (rival / 'sub').mkdir()
                (rival / 'sub' / 'more.txt').write_text('more operator data\n')
                yield target
        with mock.patch.object(native_backend, 'build_lock', lock_then_rival):
            with self.assertRaises(Diagnostic) as caught:
                compile_program(self.program, output, emit_ir=self.root / 'tiny-race.ir.json')
        self.assertEqual(('E_HOST_IO', 'Notice bundle output already exists'), (caught.exception.code, caught.exception.message))
        self.assertFalse(output.exists(), 'the binary this compile wrote is removed')
        self.assertFalse((self.root / 'tiny-race.ir.json').exists(), 'so is the emitted IR')
        self.assertEqual({'keep.txt', 'sub'}, {p.name for p in rival.iterdir()}, 'nothing removed, nothing added')
        self.assertEqual('operator data\n', (rival / 'keep.txt').read_text())
        self.assertEqual('more operator data\n', (rival / 'sub' / 'more.txt').read_text())
        with self.assertRaises(Diagnostic) as caught:
            write_notices(rival)
        self.assertEqual('E_HOST_IO', caught.exception.code)
        self.assertEqual('operator data\n', (rival / 'keep.txt').read_text(), 'write_notices alone leaves a foreign directory as found')

    def test_failed_bundle_write_removes_only_what_this_compile_created(self):
        """When the bundle builder fails after creating files, the claimed directory, the binary and emitted files go."""
        output = self.root / 'tiny-broken-bundle'

        def broken(path, **kwargs):
            Path(path).mkdir()
            (Path(path) / 'partial.txt').write_text('partial\n')
            raise Diagnostic('E_HOST_IO', 'simulated bundle failure')
        with mock.patch('primordial.notices.build_bundle', broken):
            with self.assertRaises(Diagnostic) as caught:
                compile_program(self.program, output, emit_rust=self.root / 'tiny-broken.rs')
        self.assertEqual('simulated bundle failure', caught.exception.message)
        self.assertFalse(output.exists())
        self.assertFalse(notices_path(output).exists(), 'the directory this compile created is removed with its partial content')
        self.assertFalse((self.root / 'tiny-broken.rs').exists())

    def test_cli_compile_writes_the_bundle_by_default(self):
        process = subprocess.run([sys.executable, '-m', 'primordial', 'compile', 'tiny.prm', '--output', 'tiny-cli', '--json'],
                                 cwd=self.root, env=cli_env(), capture_output=True, text=True, timeout=900)
        self.assertEqual(0, process.returncode, process.stdout + process.stderr)
        result = json.loads(process.stdout)
        self.assertTrue((self.root / 'tiny-cli.notices' / 'THIRD-PARTY-NOTICES.md').is_file())
        self.assertEqual('tiny-cli.notices', result['notices']['path'], 'the bundle path is reported as the output was given')
        self.assertEqual('tiny-cli', result['output'])
        self.assertEqual(tree_hash(self.root / 'tiny-cli.notices'), result['notices']['sha256'])
        self.assertIn('cleared_environment', result)
        run = subprocess.run([str(self.root / 'tiny-cli'), '--json'], capture_output=True, text=True, timeout=60, env={**os.environ, 'PATH': '/nonexistent'})
        self.assertEqual(42, json.loads(run.stdout)['value'])
        # Owner decision 2026-10-27: `--no-notices` is the one way to skip the bundle, and the CLI accepts it.
        silent = subprocess.run([sys.executable, '-m', 'primordial', 'compile', 'tiny.prm', '--output', 'tiny-cli-silent', '--no-notices', '--json'],
                                cwd=self.root, env=cli_env(), capture_output=True, text=True, timeout=900)
        self.assertEqual(0, silent.returncode, silent.stdout + silent.stderr)
        quiet = json.loads(silent.stdout)
        self.assertIsNone(quiet['notices'], quiet)
        self.assertFalse((self.root / 'tiny-cli-silent.notices').exists(), 'no bundle is written with --no-notices')
        self.assertTrue((self.root / 'tiny-cli-silent').is_file())
        self.assertEqual(result['binary_sha256'], quiet['binary_sha256'], 'the flag changes the bundle, not the binary')

    def test_cargo_environment_clears_the_build_target_variable_and_records_its_name_only(self):
        """D10: CARGO_BUILD_TARGET selects the triple and with it the artifact's directory; it is cleared and named."""
        operator = {'PATH': '/usr/bin', 'CARGO_BUILD_TARGET': 'x86_64-unknown-linux-gnu', 'CARGO_BUILD_TARGET_DIR': '/elsewhere',
                    'CARGO_TARGET_DIR': '/elsewhere', 'CARGO_HOME': '/home/x/.cargo'}
        env, cleared = cargo_environment(environ=operator)
        self.assertEqual(['CARGO_BUILD_TARGET'], cleared)
        self.assertEqual({'PATH', 'CARGO_BUILD_TARGET_DIR', 'CARGO_TARGET_DIR', 'CARGO_HOME'}, set(env), 'target-dir spellings are overridden by --target-dir, not cleared')
        self.assertNotIn('x86_64-unknown-linux-gnu', json.dumps(cleared))

    def test_built_executable_is_the_one_cargo_reports_and_nothing_else(self):
        """D10: the artifact path comes from Cargo's `compiler-artifact` report for the named binary, under the target directory."""
        target = self.root / 'report-target'
        inside = target / 'some-triple' / 'release' / 'primordial-program'
        inside.parent.mkdir(parents=True)
        inside.write_bytes(b'built')
        outside = self.root / 'not-the-target' / 'primordial-program'
        outside.parent.mkdir()
        outside.write_bytes(b'elsewhere')

        def artifact(name, kind, executable, fresh=False):
            return json.dumps({'reason': 'compiler-artifact', 'package_id': 'path+file:///stage#' + name + '@0.0.0',
                               'target': {'kind': kind, 'name': name, 'src_path': '/stage/src/main.rs'},
                               'executable': None if executable is None else str(executable), 'fresh': fresh})
        library = artifact('primordial-program', ['lib'], None)
        other = artifact('primordial-native-checker', ['bin'], inside)
        finished = json.dumps({'reason': 'build-finished', 'success': True})
        report = '\n'.join([library, other, artifact('primordial-program', ['bin'], inside, fresh=True), finished, ''])
        self.assertEqual(inside, built_executable(report, 'primordial-program', target), 'the bin unit of the named target, fresh or rebuilt')
        self.assertEqual(inside, built_executable(report, 'primordial-native-checker', target))
        self.assertIn('json-render-diagnostics', ARTIFACT_REPORT, 'rustc diagnostics stay on stderr for E_NATIVE_BUILD')
        for name, bad in [('no executable reported', '\n'.join([library, finished])),
                          ('two executables reported', '\n'.join([artifact('primordial-program', ['bin'], inside)] * 2)),
                          ('outside the target directory', artifact('primordial-program', ['bin'], outside)),
                          ('reported but absent', artifact('primordial-program', ['bin'], target / 'release' / 'primordial-program')),
                          ('not JSON', 'Compiling primordial-program v0.0.0')]:
            with self.subTest(name):
                with self.assertRaises(Diagnostic) as got:
                    built_executable(bad, 'primordial-program', target)
                self.assertEqual('E_NATIVE_BUILD', got.exception.code, got.exception.message)

    def test_build_target_settings_never_yield_a_stale_binary(self):
        """D10: a target triple from the environment or a config file no longer makes compile copy the previous program's binary.

        Variable spelling on the shared cache: `CARGO_BUILD_TARGET` is cleared and named, and the binary is the clean host
        build. Config spelling in a fresh target root: `[build] target = <host>` in a `.cargo/config.toml` above the target
        root (on Cargo's search path, so it does take effect and moves the artifact into `<target>/<host>/`), with the
        previous program's real binary planted at the formerly assumed `<target>/release/primordial-program`. The compile
        must succeed from an empty cache (the checker is found too), produce the new program's binary and leave the decoy.
        """
        seven = 'module main;\ntask main()->I64 effects[]{return 7;}\n'
        clean = compile_program(check_source(seven), self.root / 'seven-clean', entry_path='seven.prm', notices=False)
        host = host_triple()
        work = self.root / 'build-target-variable'
        work.mkdir()
        (work / 'seven.prm').write_text(seven)
        process = subprocess.run([sys.executable, '-m', 'primordial', 'compile', 'seven.prm', '--output', 'seven', '--no-notices', '--json'],
                                 cwd=work, env=cli_env({'CARGO_BUILD_TARGET': host}), capture_output=True, text=True, timeout=900)
        self.assertEqual(0, process.returncode, process.stdout + process.stderr)
        result = json.loads(process.stdout)
        self.assertEqual(sorted({k for k in os.environ if CLEARED_VARIABLES.match(k)} | {'CARGO_BUILD_TARGET'}), result['cleared_environment'], result)
        self.assertNotIn(host, json.dumps(result['cleared_environment']), 'names only, never values')
        self.assertEqual(clean['binary_sha256'], result['binary_sha256'], 'the variable is cleared: the host build, not a stale one')
        self.assertEqual(clean['closure_hash'], result['closure_hash'])
        run = subprocess.run([str(work / 'seven')], capture_output=True, text=True, timeout=60, env={**os.environ, 'PATH': '/nonexistent'})
        self.assertEqual(7, json.loads(run.stdout)['value'], run.stdout + run.stderr)
        # Config spelling, fresh target, cold build, decoy at the assumed path.
        above = self.root / 'build-target-config'
        (above / '.cargo').mkdir(parents=True)
        (above / '.cargo' / 'config.toml').write_text('[build]\ntarget = "' + host + '"\n')
        (above / 'seven.prm').write_text(seven)
        target = above / 'target'
        decoy = target / 'release' / 'primordial-program'
        decoy.parent.mkdir(parents=True)
        decoy_bytes = (self.root / 'tiny-decoy').read_bytes() if (self.root / 'tiny-decoy').exists() else None
        if decoy_bytes is None:
            compile_program(self.program, self.root / 'tiny-decoy', notices=False)
            decoy_bytes = (self.root / 'tiny-decoy').read_bytes()
        decoy.write_bytes(decoy_bytes)
        process = subprocess.run([sys.executable, '-m', 'primordial', 'compile', 'seven.prm', '--output', 'seven', '--no-notices', '--json'],
                                 cwd=above, env=cli_env({'PRIMORDIAL_CARGO_TARGET_DIR': str(target)}), capture_output=True, text=True, timeout=1800)
        self.assertEqual(0, process.returncode, process.stdout + process.stderr)
        result = json.loads(process.stdout)
        self.assertEqual('compiled', result['status'])
        self.assertEqual(clean['closure_hash'], result['closure_hash'])
        binary = (above / 'seven').read_bytes()
        self.assertEqual(hashlib.sha256(binary).hexdigest(), result['binary_sha256'])
        self.assertNotEqual(hashlib.sha256(decoy_bytes).hexdigest(), result['binary_sha256'], 'not the previous program\'s binary')
        self.assertEqual(decoy_bytes, decoy.read_bytes(), 'the decoy at the assumed path is untouched: Cargo built elsewhere')
        self.assertTrue((target / host / 'release' / 'primordial-program').is_file(), 'the config file took effect and the artifact was read from where Cargo put it')
        self.assertEqual(sorted(k for k in os.environ if CLEARED_VARIABLES.match(k)), result['cleared_environment'], 'a config file is not an environment variable')
        run = subprocess.run([str(above / 'seven')], capture_output=True, text=True, timeout=60, env={**os.environ, 'PATH': '/nonexistent'})
        self.assertEqual(7, json.loads(run.stdout)['value'], run.stdout + run.stderr)
        self.assertEqual(clean['closure_hash'], json.loads(run.stdout)['closure_hash'])


if __name__ == '__main__':
    unittest.main()
