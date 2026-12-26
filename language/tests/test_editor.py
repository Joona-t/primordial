# SPDX-License-Identifier: AGPL-3.0-or-later
"""Editor contracts through real CLI and framed stdio subprocesses."""
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from primordial.frontend import Diagnostic
from primordial.general import check_source, evaluate, load
from primordial.formatter import format_source
from primordial.diagnostics import diagnostic_dict, lsp_diagnostic, utf16_offset, utf16_position
from primordial.lsp import read_message

ROOT = Path(__file__).resolve().parents[2]
ENV = dict(os.environ, PYTHONPATH=str(ROOT / 'language'))
SOURCE = 'module main; fn twice(x:I64)->I64{return x*2;} task main()->I64 effects[]{let s="🌋";return twice(text_len(s));}'


def frame(value):
    body = json.dumps(value, ensure_ascii=False).encode('utf-8')
    return f'Content-Length: {len(body)}\r\n\r\n'.encode() + body


def request(method, params=None, identifier=None):
    data = {'jsonrpc': '2.0', 'method': method, 'params': params or {}}
    if identifier is not None:
        data['id'] = identifier
    return data


def session(messages, root, suffix=b''):
    proc = subprocess.run([sys.executable, '-m', 'primordial', 'lsp', '--root', str(root)],
                          input=b''.join(frame(x) if isinstance(x, dict) else x for x in messages) + suffix,
                          capture_output=True, env=ENV, timeout=20)
    data, stream = [], io.BytesIO(proc.stdout)
    while True:
        raw = read_message(stream)
        if raw is None:
            break
        data.append(json.loads(raw))
    return proc, data


class FormatterTests(unittest.TestCase):
    def test_exact_fixture_idempotence_and_evaluation(self):
        source = '# heading\nmodule main;task main()->I64 effects[]{let x=1;# keep\nreturn x+2;}'
        expected = '# heading\nmodule main;\n\ntask main() -> I64 effects [] {\n  let x = 1;\n  # keep\n  return x + 2;\n}\n'
        self.assertEqual(format_source(source), expected)
        self.assertEqual(format_source(expected), expected)
        self.assertEqual(evaluate(check_source(source)), evaluate(check_source(expected)))

    def test_canonical_layout_is_the_documented_one(self):
        """SPEC-v1 "Syntax and concept inventory" and design/editor.md: two-space indentation, multi-line blocks, one match
        arm per line, one-line declarations and record literals, tight generics/calls/indexing/unary operators, spaced
        binary operators, one blank line between top-level declarations (simplicity_r1 F7)."""
        source = ('module main;# top\nrecord Pair<T>{a:T,b:T}\nunion Shape{Dot,Box(I64,I64)}\n'
                  'fn pick<T>(p:Pair<T>,first:Bool)->T{return if first{return p.a;}else{return p.b;};}\n'
                  '# about main\ntask main(xs:List<I64>,s:Shape)->I64 effects[]{let p:Pair<I64> =Pair<I64>{a:-1,b:2*-3};'
                  'let n:I64=match xs{[]=>0,[h,..t]=>h-list_len<I64>(t)};'
                  'return match s{Dot()=>{let k:I64=pick<I64>(p,!false);return k+n;},Box(w,h)=>(w+h)*xs[0]-n};}')
        expected = ('module main;\n'
                    '\n'
                    '# top\n'
                    'record Pair<T> { a: T, b: T }\n'
                    '\n'
                    'union Shape { Dot, Box(I64, I64) }\n'
                    '\n'
                    'fn pick<T>(p: Pair<T>, first: Bool) -> T {\n'
                    '  return if first {\n'
                    '    return p.a;\n'
                    '  } else {\n'
                    '    return p.b;\n'
                    '  };\n'
                    '}\n'
                    '\n'
                    '# about main\n'
                    'task main(xs: List<I64>, s: Shape) -> I64 effects [] {\n'
                    '  let p: Pair<I64> = Pair<I64> { a: -1, b: 2 * -3 };\n'
                    '  let n: I64 = match xs {\n'
                    '    [] => 0,\n'
                    '    [h, ..t] => h - list_len<I64>(t)\n'
                    '  };\n'
                    '  return match s {\n'
                    '    Dot() => {\n'
                    '      let k: I64 = pick<I64>(p, !false);\n'
                    '      return k + n;\n'
                    '    },\n'
                    '    Box(w, h) => (w + h) * xs[0] - n\n'
                    '  };\n'
                    '}\n')
        self.assertEqual(expected, format_source(source))
        self.assertEqual(expected, format_source(expected), 'canonical form is a fixed point')
        inputs = {'xs': [4, 5], 's': {'$type': 'main::Shape', 'tag': 'Box', 'values': [1, 2]}}
        self.assertEqual(evaluate(check_source(source), inputs=inputs), evaluate(check_source(expected), inputs=inputs))
        # `a < b` is a comparison and `f<T>` a generic bracket; the parser, not a heuristic, tells them apart.
        self.assertEqual('module main;\n\ntask main(a: I64, b: I64) -> Bool effects [] {\n  return a < b && b > a;\n}\n',
                         format_source('module main;task main(a:I64,b:I64)->Bool effects[]{return a<b&&b>a;}'))
        # The one spelling kept as written (SPEC-v1): a generic close glued to `=` is the single token `>=`, and the
        # formatter never splits or merges tokens, so `List<I64>= []` stays while `List<I64> = []` is the canonical form.
        glued = 'module main;\n\ntask main() -> I64 effects [] {\n  let x: List<I64>= [];\n  return list_len<I64>(x);\n}\n'
        self.assertEqual(glued, format_source('module main;task main()->I64 effects[]{let x:List<I64>=[];return list_len<I64>(x);}'))
        self.assertEqual(glued.replace('>= [', '> = ['), format_source(glued.replace('>= [', '> = [')))
        # A bracket after a unary operator or another opening bracket is tight too: `-(x + 1)`, `!(b)`, `[[1], [2]]`,
        # `f([1])`, `((x))` (simplicity_revalidation_r1 N1/N2 rendered `- (x + 1)` and `[ [1], [2]]`).
        tight = ('module main;\n\ntask main(x: I64, b: Bool) -> I64 effects [] {\n'
                 '  let xs: List<List<I64>> = [[1], [2, 3]];\n'
                 '  let ys: List<List<List<I64>>> = [[[1]]];\n'
                 '  let n: I64 = -(x + 1) + list_len<I64>([x]) * ((x));\n'
                 '  return if !(b && true) {\n    return n;\n  } else {\n    return list_len<List<List<I64>>>(ys) - -xs[1][0];\n  };\n}\n')
        spaced = tight.replace('-(', '- (').replace('!(', '! (').replace('[[', '[ [ ').replace('([', '( [').replace('((', '( (')
        self.assertNotEqual(tight, spaced)
        self.assertEqual(tight, format_source(tight), 'tight brackets are a fixed point')
        self.assertEqual(tight, format_source(spaced))
        for inputs in ({'x': 4, 'b': True}, {'x': 4, 'b': False}):
            self.assertEqual(evaluate(check_source(spaced), inputs=inputs), evaluate(check_source(tight), inputs=inputs))

    def test_shipped_sources_and_documented_examples_are_canonical(self):
        """Every shipped .prm, the SPEC-v1 syntax inventory and the README durable program pass `fmt --check` (simplicity_r1 F7)."""
        language = ROOT / 'language'
        shipped = [(language / 'examples' / 'general' / 'collections.prm', None), (language / 'examples' / 'remembrance.prm', None)]
        shipped += [(path, language / 'apps') for path in sorted((language / 'apps').glob('*.prm'))]
        self.assertEqual(4, len(shipped) - 2, 'the four application modules are covered')
        for path, root in shipped:
            with self.subTest(file=path.relative_to(ROOT).as_posix()):
                args = [sys.executable, '-m', 'primordial', 'fmt', str(path), '--check', '--json'] + (['--root', str(root)] if root else [])
                process = subprocess.run(args, env=ENV, text=True, capture_output=True, timeout=60)
                self.assertEqual(0, process.returncode, process.stdout + process.stderr)
                self.assertFalse(json.loads(process.stdout)['changed'])

        def fenced_blocks(text):
            blocks, inside, current = [], False, []
            for line in text.splitlines():
                if line.startswith('```'):
                    if inside:
                        blocks.append('\n'.join(current) + '\n')
                        current = []
                    inside = not inside
                elif inside:
                    current.append(line)
            return blocks
        spec_example = fenced_blocks((language / 'SPEC-v1.md').read_text(encoding='utf-8'))[0]
        self.assertTrue(spec_example.startswith('module example;'), spec_example)
        readme = (language / 'README.md').read_text(encoding='utf-8')
        notes = next(block for block in fenced_blocks(readme[readme.index('`notes.prm`:'):]) if block.startswith('module notes;'))
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'utilities.prm').write_text('module utilities;\n\nfn one() -> I64 {\n  return 1;\n}\n')
            (root / 'example.prm').write_text(spec_example)
            self.assertEqual(spec_example, format_source(spec_example, root / 'example.prm', root), 'SPEC-v1 syntax inventory is canonical')
            self.assertEqual(notes, format_source(notes), 'README notes.prm is canonical')

    def test_general_semantic_corpus(self):
        expressions = [('1 + 2*3', 'I64'), ('-7 / -3', 'I64'),
                       ('if true {return 3;}else{return 4;}', 'I64'),
                       ('match [2,3] {[]=>0,[h,..t]=>h+list_len<I64>(t)}', 'I64'),
                       ('match Ok<I64>(3) {Ok(x)=>x,Err(e)=>0}', 'I64'),
                       ('"#🌋\\n\\\""', 'Text')]
        for expression, typ in expressions:
            with self.subTest(expression=expression):
                source = f'module main;task main()->{typ} effects[]{{return {expression};}}'
                formatted = format_source(source)
                self.assertEqual(format_source(formatted), formatted)
                self.assertEqual(evaluate(check_source(source)), evaluate(check_source(formatted)))
        source = 'module main;task main()->I64 effects[]{let x:List<I64>=[];return list_len<I64>(x);}'
        self.assertEqual(evaluate(check_source(format_source(source))), 0)

    def test_legacy_comment_string_and_malformed(self):
        source = 'task main effects [store.write] {let x=remember("#🌋");# retain\nreturn x;}'
        formatted = format_source(source)
        self.assertIn('"#🌋"', formatted)
        self.assertIn('# retain', formatted)
        self.assertEqual(format_source(formatted), formatted)
        for source in ['module main; fn f(x:I64)', 'module main;task main()->I64 effects[]{return "bad";}']:
            with self.assertRaises(Diagnostic):
                format_source(source)

    def test_comment_after_a_comma_inside_a_bracket_leaves_no_trailing_space(self):
        """simplicity_revalidation_r2 P1: the `,` branch appends its separating space before the next token is seen, so a
        comment following the comma inside a list (or call) bracket ended the line with a trailing space, and that text
        was the fixed point `fmt --check` demanded. `flush` now strips it; the layout is otherwise unchanged."""
        source = 'module probe;\n\ntask main() -> I64 effects [] {\n  let xs: List<List<I64>> = [[1], # one\n  [2]];\n  return list_len<List<I64>>(xs) + f(1, # two\n  2);\n}\n\nfn f(a: I64, b: I64) -> I64 {\n  return a + b;\n}\n'
        formatted = format_source(source)
        self.assertEqual(formatted.split('\n')[3:6], ['  let xs: List<List<I64>> = [[1],', '  # one', '  [2]];'])
        self.assertIn('  return list_len<List<I64>>(xs) + f(1,\n  # two\n  2);', formatted)
        self.assertFalse([line for line in formatted.split('\n') if line != line.rstrip()], 'no line ends with whitespace')
        self.assertEqual(format_source(formatted), formatted)
        self.assertNotEqual(format_source(source), source, 'the comment moves to its own line, so the source is not canonical')

    def test_cli_write_check_stdout_and_error(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'main.prm'
            path.write_text(SOURCE)
            def cli(*args):
                return subprocess.run([sys.executable, '-m', 'primordial', 'fmt', str(path), *args], env=ENV, text=True, capture_output=True, timeout=20)
            first = cli('--check', '--json')
            self.assertEqual(first.returncode, 1)
            self.assertEqual(json.loads(first.stdout)['diagnostic']['code'], 'E_FORMAT')
            formatted = cli().stdout
            self.assertEqual(cli('--write').returncode, 0)
            self.assertEqual(path.read_text(), formatted)
            self.assertEqual(cli('--check').returncode, 0)
            path.write_text('module main; task main()->I64 effects[]{return "x";}')
            before = path.read_bytes()
            error = cli('--write', '--json')
            self.assertEqual(error.returncode, 1)
            self.assertEqual(json.loads(error.stdout)['diagnostic']['code'], 'E_TYPE')
            self.assertEqual(path.read_bytes(), before)


class DiagnosticTests(unittest.TestCase):
    def test_unicode_scalar_and_utf16(self):
        source = 'x🌋z\nend'
        self.assertEqual(utf16_position(source, 2), {'line': 0, 'character': 3})
        self.assertEqual(utf16_offset(source, {'line': 0, 'character': 3}), 2)
        with self.assertRaises(ValueError):
            utf16_offset(source, {'line': 0, 'character': 2})
        error = Diagnostic('E_TYPE', 'fixture', 1, 3)
        data = diagnostic_dict(error, source, 'file:///main.prm')
        self.assertEqual(data['span']['start']['offset'], 2)
        self.assertEqual(lsp_diagnostic(error, source)['range']['start']['character'], 3)
        self.assertIsNone(Diagnostic('E_CAPABILITY', 'host').as_dict()['span'])

    def test_every_code_the_python_package_raises_is_registered(self):
        """design/editor/diagnostic-codes.json must list every code literal the implementation raises as a Diagnostic."""
        registry_path = ROOT / 'language' / 'design' / 'editor' / 'diagnostic-codes.json'
        registry = json.loads(registry_path.read_text(encoding='utf-8'))
        self.assertEqual('primordial-diagnostic-1', registry['schema'])
        codes = registry['codes']
        self.assertEqual(sorted(codes), list(codes), 'registry is kept sorted so additions are reviewable')
        self.assertTrue(all(isinstance(category, str) and category for category in codes.values()), 'every code names its category')
        pattern = re.compile(r"""(?:Diagnostic|fail|error)\(\s*['"](E_[A-Z0-9_]+)['"]""")
        raised = {}
        for path in sorted((ROOT / 'language' / 'primordial').rglob('*.py')):
            for code in pattern.findall(path.read_text(encoding='utf-8')):
                raised.setdefault(code, path.relative_to(ROOT).as_posix())
        self.assertTrue(raised, 'the scan must find emission sites')
        for required in ('E_NATIVE_BUILD', 'E_NATIVE_RESOURCES', 'E_NATIVE_CHECKER', 'E_PACKAGE_INPUT', 'E_MIGRATION_BACKUP', 'E_LOCK_MISSING'):
            self.assertIn(required, raised, required + ' is expected to be raised by the implementation')
        unregistered = {code: where for code, where in raised.items() if code not in codes}
        self.assertEqual({}, unregistered, 'raised but unregistered diagnostic codes')
        # The native checker and runtime forward their own codes verbatim (native_backend.run_checker, cli.rs);
        # every "E_…" string literal in the Rust sources must be registered too (validation/native_continuation_r1 F2).
        rust_pattern = re.compile(r'"(E_[A-Z0-9_]+)"')
        emitted = {}
        for path in sorted((ROOT / 'language' / 'primordial' / 'native_src' / 'src').rglob('*.rs')):
            for code in rust_pattern.findall(path.read_text(encoding='utf-8')):
                emitted.setdefault(code, path.relative_to(ROOT).as_posix())
        for required in ('E_IR_SCHEMA', 'E_IR_VERSION', 'E_IR_HASH', 'E_IR_MODULE', 'E_IR_SCOPE', 'E_IR_TYPE', 'E_IR_CALL',
                         'E_IR_EFFECT', 'E_IR_FIELDS', 'E_IR_MATCH', 'E_IR_EXHAUSTIVE', 'E_IR_EXTERN', 'E_IR_SPAN',
                         'E_IR_VALUE', 'E_IR_LIMIT', 'E_IR_OPCODE', 'E_NATIVE_PANIC'):
            self.assertIn(required, emitted, required + ' is expected to be emitted by the Rust sources')
        unregistered_rust = {code: where for code, where in emitted.items() if code not in codes}
        self.assertEqual({}, unregistered_rust, 'Rust-emitted but unregistered diagnostic codes')

    def test_cli_codes_spans_and_runtime(self):
        fixtures = [('"🌋" + 1', 'E_TYPE'), ('missing', 'E_UNBOUND'), ('1 / 0', 'E_DIV_ZERO'), ('9223372036854775807 + 1', 'E_OVERFLOW')]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'main.prm'
            for expression, code in fixtures:
                source = f'module main; task main()->I64 effects[]{{return {expression};}}'
                path.write_text(source)
                proc = subprocess.run([sys.executable, '-m', 'primordial', 'run', str(path), '--json'], env=ENV, text=True, capture_output=True)
                data = json.loads(proc.stdout)['diagnostic']
                self.assertEqual(proc.returncode, 1)
                self.assertEqual(data['schema'], 'primordial-diagnostic-1')
                self.assertEqual(data['code'], code)
                self.assertIsNotNone(data['span'])
                self.assertEqual(data['span']['start']['line'], data['line'])
                self.assertEqual(data['span']['start']['column'], data['column'])

    def test_cli_syntax_encoding_effect_and_authority(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'main.prm'
            fixtures = [
                (b'module main; fn f(x:I64)', ['check'], 'E_PARSE', True),
                (b'\xff', ['check'], 'E_ENCODING', False),
                (b'module main; task main()->Artifact<Text> effects[]{return remember("x");}', ['check'], 'E_EFFECT_MISSING', True),
                (b'module main; task main()->Artifact<Text> effects[store.write]{return remember("x");}', ['run', '--store', str(Path(folder)/'state.db'), '--run-id', 'denied'], 'E_PERMISSION', False),
            ]
            for source, command, code, span in fixtures:
                path.write_bytes(source)
                proc = subprocess.run([sys.executable, '-m', 'primordial', command[0], str(path), *command[1:], '--json'], env=ENV, capture_output=True, text=True)
                self.assertEqual(proc.returncode, 1, proc.stderr)
                data = json.loads(proc.stdout)['diagnostic']
                self.assertEqual(data['code'], code)
                self.assertEqual(data['span'] is not None, span)
                self.assertIn('module', data)

    def test_overlay_root_identity_and_imports(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as outside:
            root = Path(folder)
            path, dep = root/'main.prm', root/'dep.prm'
            path.write_text('module main;import dep;task main()->I64 effects[]{return dep::f();}')
            dep.write_text('module dep;fn f()->I64{return 1;}')
            replacement = 'module dep;fn f()->I64{return 9;}'
            self.assertEqual(evaluate(load(path, source_overrides={dep: replacement})), 9)
            other = Path(outside)/'bad.prm'
            other.write_text('module bad;')
            for overrides in [{other: 'module bad;'}, {root/'absent.prm': 'module absent;'}, {root: 'module directory;'}, {dep: replacement, str(dep): replacement}]:
                with self.assertRaises(Diagnostic) as error:
                    load(path, source_overrides=overrides)
                self.assertEqual(error.exception.code, 'E_IMPORT')
            (root/'escape.prm').symlink_to(other)
            with self.assertRaises(Diagnostic):
                load(path, source_overrides={root/'escape.prm': 'module bad;'})
            with self.assertRaises(Diagnostic) as error:
                load(path, source_overrides={dep: 'module changed;'})
            self.assertEqual(error.exception.code, 'E_IMPORT')
            with self.assertRaises(Diagnostic) as error:
                load(path, source_overrides={dep: '\ud800'})
            self.assertEqual(error.exception.code, 'E_ENCODING')


class LspTests(unittest.TestCase):
    def test_real_lifecycle_unicode_help_repair_and_close(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'main.prm'
            path.write_text(SOURCE)
            uri = path.as_uri()
            offset = SOURCE.index('twice(text')
            changed = SOURCE.replace('twice(text_len(s))', 'twice("bad")')
            messages = [request('initialize', {'rootUri': Path(folder).as_uri()}, 1), request('initialized'),
                        request('textDocument/didOpen', {'textDocument': {'uri': uri, 'version': 1, 'languageId': 'primordial', 'text': SOURCE}}),
                        request('textDocument/hover', {'textDocument': {'uri': uri}, 'position': utf16_position(SOURCE, offset)}, 2),
                        request('textDocument/definition', {'textDocument': {'uri': uri}, 'position': utf16_position(SOURCE, offset)}, 3),
                        request('textDocument/completion', {'textDocument': {'uri': uri}, 'position': utf16_position(SOURCE, offset)}, 4),
                        request('textDocument/didChange', {'textDocument': {'uri': uri, 'version': 2}, 'contentChanges': [{'text': changed}]}),
                        request('textDocument/didChange', {'textDocument': {'uri': uri, 'version': 3}, 'contentChanges': [{'text': SOURCE}]}),
                        request('textDocument/formatting', {'textDocument': {'uri': uri}, 'options': {}}, 5),
                        request('textDocument/didClose', {'textDocument': {'uri': uri}}),
                        request('unknown/method', {}, 6), request('shutdown', {}, 7), request('exit')]
            proc, replies = session(messages, folder)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stderr, b'')
            indexed = {x['id']: x for x in replies if 'id' in x}
            self.assertEqual(indexed[1]['result']['capabilities']['positionEncoding'], 'utf-16')
            self.assertEqual(indexed[2]['result']['contents']['value'], 'I64')
            self.assertEqual(indexed[3]['result']['uri'], uri)
            self.assertIn('twice', [x['label'] for x in indexed[4]['result']['items']])
            self.assertEqual(indexed[5]['result'][0]['newText'], format_source(SOURCE))
            self.assertEqual(indexed[6]['error']['code'], -32601)
            diagnostics = [x['params'] for x in replies if x.get('method') == 'textDocument/publishDiagnostics']
            self.assertEqual([bool(x['diagnostics']) for x in diagnostics], [False, True, False, False])
            item = diagnostics[1]['diagnostics'][0]
            self.assertEqual(item['code'], 'E_TYPE')
            self.assertEqual(item['range']['start'], utf16_position(changed, changed.index('"bad"')))
            self.assertEqual(path.read_text(), SOURCE)
            path.write_text(changed)
            cli = subprocess.run([sys.executable, '-m', 'primordial', 'check', str(path), '--json'], env=ENV, text=True, capture_output=True)
            cli_data = json.loads(cli.stdout)['diagnostic']
            for key in ['schema', 'code', 'line', 'column', 'span', 'module']:
                self.assertEqual(item['data'][key], cli_data[key])

    def test_imported_unsaved_changes_and_close_restore_disk(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            main, dep = root/'main.prm', root/'dep.prm'
            main.write_text('module main;import dep;task main()->I64 effects[]{return dep::f();}')
            dep.write_text('module dep;fn f()->I64{return 1;}')
            messages = [request('initialize', {}, 1)]
            for path in [main, dep]:
                messages.append(request('textDocument/didOpen', {'textDocument': {'uri': path.as_uri(), 'version': 1, 'text': path.read_text()}}))
            messages += [request('textDocument/didChange', {'textDocument': {'uri': dep.as_uri(), 'version': 2}, 'contentChanges': [{'text': 'module dep;fn f()->I64{return "bad";}'}]}),
                         request('textDocument/didClose', {'textDocument': {'uri': dep.as_uri()}}),
                         request('textDocument/hover', {'textDocument': {'uri': main.as_uri()}, 'position': utf16_position(main.read_text(), main.read_text().index('dep::'))}, 2),
                         request('shutdown', {}, 3), request('exit')]
            proc, replies = session(messages, folder)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            errors = [x['params'] for x in replies if x.get('method') == 'textDocument/publishDiagnostics' and x['params']['diagnostics']]
            self.assertTrue(errors)
            self.assertEqual(errors[0]['uri'], dep.as_uri())
            self.assertEqual(errors[0]['diagnostics'][0]['code'], 'E_TYPE')
            hover = next(x for x in replies if x.get('id') == 2)
            self.assertEqual(hover['result']['contents']['value'], 'I64')
            self.assertEqual(dep.read_text(), 'module dep;fn f()->I64{return 1;}')

    def test_incremental_edit_and_invalid_surrogate_range(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'main.prm'
            path.write_text(SOURCE)
            uri = path.as_uri()
            start = SOURCE.index('🌋')
            position = utf16_position(SOURCE, start)
            split = dict(position, character=position['character'] + 1)
            valid_range = {'start': position, 'end': dict(position, character=position['character'] + 2)}
            messages = [request('initialize', {}, 1), request('textDocument/didOpen', {'textDocument': {'uri': uri, 'version': 1, 'text': SOURCE}}),
                        request('textDocument/didChange', {'textDocument': {'uri': uri, 'version': 2}, 'contentChanges': [{'range': {'start': split, 'end': split}, 'text': 'x'}]}),
                        request('textDocument/didChange', {'textDocument': {'uri': uri, 'version': 2}, 'contentChanges': [{'range': valid_range, 'rangeLength': 2, 'text': 'ok'}]}),
                        request('shutdown', {}, 2), request('exit')]
            proc, replies = session(messages, folder)
            self.assertEqual(proc.returncode, 0)
            self.assertTrue(any(x.get('method') == 'window/logMessage' for x in replies))
            self.assertEqual([x['params']['version'] for x in replies if x.get('method') == 'textDocument/publishDiagnostics'], [1, 2])

    def test_malformed_protocol_and_lifecycle(self):
        with tempfile.TemporaryDirectory() as folder:
            for raw in [b'Content-Length: 9\r\n\r\n{}', b'Content-Length: nope\r\n\r\n', b'Content-Length: 9000000\r\n\r\n', b'Content-Length: 2\r\nContent-Length: 2\r\n\r\n{}']:
                proc, replies = session([], folder, raw)
                self.assertEqual(proc.returncode, 1)
                self.assertEqual(replies[0]['error']['code'], -32700)
            messages = [b'Content-Length: 1\r\n\r\n{', request('textDocument/hover', {}, 1), {'jsonrpc': '1.0', 'method': 'initialize'}, request('initialize', {}, 2), request('textDocument/hover', {}, 3), request('shutdown', {}, 4), request('exit')]
            proc, replies = session(messages, folder)
            self.assertEqual(proc.returncode, 0)
            self.assertEqual([x['error']['code'] for x in replies if 'error' in x], [-32700, -32002, -32600, -32602])
            proc, _ = session([request('exit')], folder)
            self.assertEqual(proc.returncode, 1)


if __name__ == '__main__':
    unittest.main()
