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
        expected = '# heading\nmodule main;\ntask main() -> I64 effects [] {\n    let x = 1;\n    # keep\n    return x + 2;\n}\n'
        self.assertEqual(format_source(source), expected)
        self.assertEqual(format_source(expected), expected)
        self.assertEqual(evaluate(check_source(source)), evaluate(check_source(expected)))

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
