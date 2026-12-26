# SPDX-License-Identifier: AGPL-3.0-or-later
"""Bounded dependency-free LSP stdio server backed by the production checker."""
import json
from pathlib import Path
import sys
from urllib.parse import urlparse, unquote
from .frontend import Diagnostic
from .general import lex
from .general.checker import resolve_path
from .general.model import Expr
from .formatter import check_text, format_source
from .diagnostics import lsp_diagnostic, token_end, utf16_offset, utf16_position

MAX_MESSAGE = 8 * 1048576


class FramingError(ValueError):
    pass


def read_message(stream):
    headers = {}
    count = 0
    while True:
        line = stream.readline(8193)
        if not line:
            if count:
                raise FramingError('Truncated headers')
            return None
        count += len(line)
        if count > 8192 or not line.endswith(b'\r\n'):
            raise FramingError('Invalid or oversized header')
        if line == b'\r\n':
            break
        try:
            key, value = line[:-2].decode('ascii').split(':', 1)
        except (UnicodeError, ValueError) as exc:
            raise FramingError('Invalid header') from exc
        key = key.lower()
        if key in headers:
            raise FramingError('Duplicate header')
        headers[key] = value.strip()
    length = headers.get('content-length', '')
    if not length.isascii() or not length.isdecimal() or len(length) > 8:
        raise FramingError('Missing or invalid Content-Length')
    length = int(length)
    if length > MAX_MESSAGE:
        raise FramingError('Message exceeds 8 MiB')
    body = stream.read(length)
    if len(body) != length:
        raise FramingError('Truncated message body')
    return body


def write_message(stream, value):
    body = json.dumps(value, ensure_ascii=True, separators=(',', ':'), allow_nan=False).encode('utf-8')
    stream.write(f'Content-Length: {len(body)}\r\n\r\n'.encode('ascii') + body)
    stream.flush()


def uri_path(uri):
    if not isinstance(uri, str):
        raise ValueError('Document URI must be text')
    parsed = urlparse(uri)
    if parsed.scheme != 'file' or parsed.netloc not in {'', 'localhost'} or parsed.query or parsed.fragment:
        raise ValueError('Only local file URIs are supported')
    # A symlink loop is OSError(ELOOP) on every supported Python (RuntimeError before 3.13 otherwise); the
    # server answers it like any other OSError instead of dying.
    return resolve_path(unquote(parsed.path))


def signature(decl):
    params = ', '.join(f'{name}: {typ}' for name, typ in decl.members)
    generics = '<' + ', '.join(decl.type_params) + '>' if decl.type_params else ''
    if decl.kind in {'fn', 'task'}:
        effects = ' effects [' + ', '.join(sorted(decl.effects)) + ']' if decl.kind == 'task' else ''
        return f'{decl.kind} {decl.name}{generics}({params}) -> {decl.result}{effects}'
    return f'{decl.kind} {decl.name}{generics}'


class Server:
    def __init__(self, output, root=None, registry=None):
        self.output = output
        self.root = resolve_path(root) if root else None
        self.registry = registry
        self.documents = {}
        self.programs = {}
        self.initialized = False
        self.shutdown = False

    def send(self, method, params):
        write_message(self.output, {'jsonrpc': '2.0', 'method': method, 'params': params})

    def checked_path(self, uri):
        path = uri_path(uri)
        if self.root:
            try:
                path.relative_to(self.root)
            except ValueError as exc:
                raise ValueError('Document escapes workspace root') from exc
        return path

    def existing_document_path(self, uri):
        path = self.checked_path(uri)
        if not path.is_file():
            raise Diagnostic('E_IMPORT', 'Document must be an existing regular file')
        return path

    def document_paths(self):
        """Classify open paths without letting one stale path abort the refresh."""
        paths, errors, owners = {}, {}, {}
        for uri in self.documents:
            try:
                path = self.existing_document_path(uri)
                paths[uri] = path
                owners.setdefault(path, []).append(uri)
            except (Diagnostic, OSError, ValueError) as exc:
                errors[uri] = exc if isinstance(exc, Diagnostic) else Diagnostic('E_IMPORT', str(exc))
        # Filesystem changes can create aliases after the original admission.
        for uris in owners.values():
            if len(uris) > 1:
                for uri in uris:
                    paths.pop(uri)
                    errors[uri] = Diagnostic('E_IMPORT', 'Open documents now alias the same file')
        return paths, errors

    def overlays(self, entry_path, paths=None):
        paths = self.document_paths()[0] if paths is None else paths
        root = self.root or entry_path.parent
        return {path: self.documents[uri]['text'] for uri, path in paths.items()
                if path.is_relative_to(root)}

    def refresh(self):
        self.programs.clear()
        diagnostics = {uri: [] for uri in self.documents}
        paths, path_errors = self.document_paths()
        for uri, doc in self.documents.items():
            try:
                if uri in path_errors:
                    raise path_errors[uri]
                path = paths[uri]
                program = check_text(doc['text'], path, self.root, self.overlays(path, paths), self.registry)
                self.programs[uri] = program
            except (Diagnostic, OSError) as exc:
                if not isinstance(exc, Diagnostic):
                    exc = Diagnostic('E_HOST_IO', str(exc))
                source_uri = uri
                if getattr(exc, 'source_id', None):
                    target_path = resolve_path(exc.source_id)
                    candidate = next((open_uri for open_uri, open_path in paths.items()
                                      if open_path == target_path), None)
                    if candidate is not None:
                        source_uri = candidate
                text = self.documents[source_uri]['text']
                # Imported errors never claim an unrelated entry-source span.
                if source_uri == uri and getattr(exc, 'source_id', None) and resolve_path(exc.source_id) != paths.get(uri):
                    text = getattr(exc, 'source_text', '')
                    diagnostic = lsp_diagnostic(exc, text, Path(exc.source_id).as_uri())
                    diagnostic['range'] = {'start': {'line': 0, 'character': 0}, 'end': {'line': 0, 'character': 0}}
                    diagnostic['message'] = f'{exc.module}: {exc.message}'
                else:
                    diagnostic = lsp_diagnostic(exc, text, source_uri)
                if diagnostic not in diagnostics[source_uri]:
                    diagnostics[source_uri].append(diagnostic)
        for uri, items in diagnostics.items():
            self.send('textDocument/publishDiagnostics', {'uri': uri, 'version': self.documents[uri]['version'], 'diagnostics': items})

    def module_uri(self, program, module):
        if module == program.entry_module:
            for uri, candidate in self.programs.items():
                if candidate is program:
                    return uri
        return (self.root.joinpath(*module.split('.')).with_suffix('.prm')).as_uri() if self.root else None

    def symbols(self, uri):
        program = self.programs.get(uri)
        if not program or not hasattr(program, 'modules'):
            return [], []
        entries, completions = [], []
        source = self.documents[uri]['text']
        module = program.entry_module
        tokens = lex(source)
        by_offset = {token.offset: i for i, token in enumerate(tokens)}
        declarations = {**program.types, **program.functions}

        def declaration_location(decl):
            target_uri = self.module_uri(program, decl.module)
            if not target_uri or decl.module not in program.modules:
                return None
            target_source = program.modules[decl.module].source
            ts = lex(target_source)
            idx = next((i for i, t in enumerate(ts) if t.offset == decl.token.offset), None)
            if idx is None or idx + 1 >= len(ts):
                return None
            start = ts[idx + 1].offset
            return {'uri': target_uri, 'range': {'start': utf16_position(target_source, start), 'end': utf16_position(target_source, token_end(target_source, start))}}

        def add(offset, text, definition=None):
            entries.append({'start': offset, 'end': token_end(source, offset), 'text': text, 'definition': definition})

        def local_location(offset):
            return {'uri': uri, 'range': {'start': utf16_position(source, offset), 'end': utf16_position(source, token_end(source, offset))}}

        def walk(expr, scope):
            if not isinstance(expr, Expr):
                return
            if expr.kind == 'block':
                scope = dict(scope)
                for name, _, value, token in expr.value:
                    walk(value, scope)
                    scope[name] = local_location(token.offset)
                    add(token.offset, f'{name}: {value.typ}', scope[name])
                walk(expr.args[0], scope)
                return
            if expr.kind == 'match':
                walk(expr.args[0], scope)
                for pattern, body in expr.value:
                    inner = dict(scope)
                    index = by_offset.get(pattern.token.offset, 0)
                    end = next((i for i in range(index, len(tokens)) if tokens[i].value == '=>'), index)
                    for name in pattern.bindings:
                        token = next((t for t in tokens[index:end] if t.value == name), None)
                        if token:
                            inner[name] = local_location(token.offset)
                    walk(body, inner)
                return
            target = scope.get(expr.value) if expr.kind == 'name' else None
            if expr.kind == 'call' and expr.resolved and expr.resolved[0] == 'function':
                target = declaration_location(program.functions[expr.resolved[1]])
            elif expr.kind == 'spawn' and expr.resolved and expr.resolved[0] == 'task_spawn':
                target = declaration_location(program.functions[expr.resolved[1]])
            add(expr.token.offset, str(expr.typ), target)
            for arg in expr.args:
                walk(arg[1] if isinstance(arg, tuple) else arg, scope)

        visible = {module, *program.modules[module].imports}
        for name, decl in declarations.items():
            if decl.module not in visible:
                continue
            label = decl.name if decl.module == module else name
            completions.append({'label': label, 'kind': 3 if decl.kind in {'fn', 'task'} else 7, 'detail': signature(decl)})
            if decl.module != module:
                continue
            index = by_offset[decl.token.offset]
            add(tokens[index + 1].offset, signature(decl), declaration_location(decl))
            if decl.body:
                scope = {}
                header = tokens[index + 2:by_offset[decl.body.token.offset]]
                for param, typ in decl.members:
                    token = next((t for i, t in enumerate(header[:-1]) if t.value == param and header[i + 1].value == ':'), None)
                    if token:
                        scope[param] = local_location(token.offset)
                        add(token.offset, f'{param}: {typ}', scope[param])
                walk(decl.body, scope)
        for name, item in program.intrinsics.items():
            completions.append({'label': name, 'kind': 3, 'detail': f'({", ".join(map(str, item.params))}) -> {item.result}'})
        return entries, completions

    def handle(self, method, params):
        if method == 'initialize':
            if self.initialized:
                raise ValueError('Already initialized')
            if self.root is None and params.get('rootUri'):
                self.root = uri_path(params['rootUri'])
            self.initialized = True
            return {'capabilities': {'positionEncoding': 'utf-16', 'textDocumentSync': {'openClose': True, 'change': 2}, 'hoverProvider': True, 'completionProvider': {}, 'definitionProvider': True, 'documentFormattingProvider': True}, 'serverInfo': {'name': 'primordial', 'version': '1'}}
        if not self.initialized:
            raise ProtocolError(-32002, 'Server not initialized')
        if self.shutdown:
            raise ValueError('Server has shut down')
        if method == 'shutdown':
            self.shutdown = True
            return None
        if method in {'initialized', '$/cancelRequest', '$/setTrace'}:
            return None
        supported = {'textDocument/didOpen', 'textDocument/didChange', 'textDocument/didClose', 'textDocument/hover', 'textDocument/completion', 'textDocument/definition', 'textDocument/formatting'}
        if method not in supported:
            raise ProtocolError(-32601, 'Method not found')
        doc = params['textDocument']
        uri = doc['uri']
        # Closing a previously admitted URI must remain possible after deletion or
        # a symlink retarget. Closing grants no access to its current filesystem path.
        if method == 'textDocument/didClose' and isinstance(uri, str) and uri in self.documents:
            del self.documents[uri]
            self.programs.pop(uri, None)
            self.send('textDocument/publishDiagnostics', {'uri': uri, 'diagnostics': []})
            self.refresh()
            return None
        self.checked_path(uri)
        if method == 'textDocument/didOpen':
            path = self.existing_document_path(uri)
            if uri in self.documents or path in self.document_paths()[0].values() or type(doc['version']) is not int or not isinstance(doc['text'], str):
                raise ValueError('Invalid document or duplicate open')
            if len(doc['text'].encode('utf-8')) > 1048576:
                raise ValueError('Document exceeds 1 MiB')
            self.documents[uri] = {'text': doc['text'], 'version': doc['version']}
            self.refresh()
            return None
        if uri not in self.documents:
            raise ValueError('Document is not open')
        source = self.documents[uri]['text']
        if method == 'textDocument/didChange':
            if type(doc['version']) is not int or doc['version'] <= self.documents[uri]['version']:
                raise ValueError('Document version must increase')
            changes = params['contentChanges']
            if not isinstance(changes, list) or not changes:
                raise ValueError('contentChanges must be nonempty')
            for change in changes:
                text = change['text']
                if not isinstance(text, str):
                    raise ValueError('Change text must be a string')
                if 'range' in change:
                    start = utf16_offset(source, change['range']['start'])
                    end = utf16_offset(source, change['range']['end'])
                    if end < start:
                        raise ValueError('Reversed edit range')
                    if 'rangeLength' in change and change['rangeLength'] != len(source[start:end].encode('utf-16-le')) // 2:
                        raise ValueError('rangeLength does not match UTF-16 range')
                    source = source[:start] + text + source[end:]
                else:
                    source = text
                if len(source.encode('utf-8')) > 1048576:
                    raise ValueError('Document exceeds 1 MiB')
            self.documents[uri] = {'text': source, 'version': doc['version']}
            self.refresh()
            return None
        if method == 'textDocument/formatting':
            path = self.existing_document_path(uri)
            result = format_source(source, path, self.root, self.overlays(path), self.registry)
            return [{'range': {'start': {'line': 0, 'character': 0}, 'end': utf16_position(source, len(source))}, 'newText': result}]
        offset = utf16_offset(source, params['position'])
        entries, completions = self.symbols(uri)
        if method == 'textDocument/completion':
            return {'isIncomplete': False, 'items': completions}
        matches = [entry for entry in entries if entry['start'] <= offset < entry['end']]
        entry = matches[-1] if matches else None
        if method == 'textDocument/definition':
            return entry['definition'] if entry else None
        if not entry:
            return None
        return {'contents': {'kind': 'plaintext', 'value': entry['text']}, 'range': {'start': utf16_position(source, entry['start']), 'end': utf16_position(source, entry['end'])}}


class ProtocolError(Exception):
    def __init__(self, code, message):
        self.code, self.message = code, message


def serve(root=None, registry=None, input_stream=None, output_stream=None):
    incoming = input_stream or sys.stdin.buffer
    outgoing = output_stream or sys.stdout.buffer
    server = Server(outgoing, root, registry)

    def error(identifier, code, message):
        write_message(outgoing, {'jsonrpc': '2.0', 'id': identifier, 'error': {'code': code, 'message': message}})

    while True:
        try:
            raw = read_message(incoming)
        except FramingError as exc:
            error(None, -32700, str(exc))
            return 1
        if raw is None:
            return 0 if server.shutdown else 1
        try:
            message = json.loads(raw.decode('utf-8'), parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Invalid JSON constant')))
        except (ValueError, UnicodeError, RecursionError):
            error(None, -32700, 'Parse error')
            continue
        if not isinstance(message, dict) or message.get('jsonrpc') != '2.0' or not isinstance(message.get('method'), str) or ('id' in message and type(message['id']) not in {str, int, type(None)}):
            error(None, -32600, 'Invalid Request')
            continue
        identifier = message.get('id')
        method = message['method']
        if method == 'exit' and 'id' not in message:
            return 0 if server.shutdown else 1
        try:
            params = message.get('params', {})
            if not isinstance(params, dict):
                raise ValueError('Parameters must be an object')
            result = server.handle(method, params)
            if 'id' in message:
                write_message(outgoing, {'jsonrpc': '2.0', 'id': identifier, 'result': result})
        except (KeyError, ValueError, TypeError, UnicodeError, Diagnostic, OSError, RecursionError, ProtocolError) as exc:
            code = exc.code if isinstance(exc, ProtocolError) else -32602
            if 'id' in message:
                error(identifier, code, str(exc))
            else:
                server.send('window/logMessage', {'type': 1, 'message': f'{method}: {exc}'})
