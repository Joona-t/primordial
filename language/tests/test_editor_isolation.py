# SPDX-License-Identifier: AGPL-3.0-or-later
"""L1 regressions using actual framed subprocesses and live filesystem mutations."""
import json
import os
from pathlib import Path
import selectors
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[2]
ENV = dict(os.environ, PYTHONPATH=str(ROOT/'language'))


class Wire:
    def __init__(self, root, label, rooted=True):
        argv = [sys.executable, '-m', 'primordial', 'lsp']
        if rooted:
            argv += ['--root', str(root)]
        self.proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, bufsize=0, env=ENV)
        self.label, self.sent, self.received = label, bytearray(), bytearray()
        self.buffer, self.events, self.mutations = bytearray(), [], []
        self.identifier = 100

    def send(self, method, params=None, identifier=None):
        value = {'jsonrpc': '2.0', 'method': method, 'params': params or {}}
        if identifier is not None:
            value['id'] = identifier
        # ASCII escapes carry invalid source scalars through valid JSON transport.
        body = json.dumps(value, ensure_ascii=True).encode('utf-8')
        raw = f'Content-Length: {len(body)}\r\n\r\n'.encode()+body
        self.sent.extend(raw)
        view = memoryview(raw)
        while view:
            written = self.proc.stdin.write(view)
            view = view[written:]
        self.proc.stdin.flush()

    def receive(self):
        deadline = time.monotonic()+8
        while True:
            split = self.buffer.find(b'\r\n\r\n')
            if split >= 0:
                header = self.buffer[:split].decode('ascii')
                length = int(dict(line.split(': ', 1) for line in header.split('\r\n'))['Content-Length'])
                if len(self.buffer) >= split+4+length:
                    value = json.loads(self.buffer[split+4:split+4+length])
                    del self.buffer[:split+4+length]
                    self.events.append(value)
                    return value
            with selectors.DefaultSelector() as selector:
                selector.register(self.proc.stdout, selectors.EVENT_READ)
                if not selector.select(max(0, deadline-time.monotonic())):
                    raise AssertionError('LSP response timed out')
            raw = os.read(self.proc.stdout.fileno(), 65536)
            if not raw:
                raise AssertionError('Unexpected LSP EOF')
            self.received.extend(raw)
            self.buffer.extend(raw)

    def until(self, identifier):
        while True:
            value = self.receive()
            if value.get('id') == identifier:
                return value

    def call(self, method, params=None):
        self.identifier += 1
        self.send(method, params, self.identifier)
        return self.until(self.identifier)

    def open(self, path, source, version=1):
        self.send('textDocument/didOpen', {'textDocument': {'uri': path.as_uri(), 'text': source, 'version': version, 'languageId': 'primordial'}})

    def change(self, path, source, version):
        self.send('textDocument/didChange', {'textDocument': {'uri': path.as_uri(), 'version': version}, 'contentChanges': [{'text': source}]})

    def close_doc(self, path):
        self.send('textDocument/didClose', {'textDocument': {'uri': path.as_uri()}})

    def hover(self, path, source, word):
        return self.call('textDocument/hover', {'textDocument': {'uri': path.as_uri()}, 'position': {'line': 0, 'character': source.index(word)}}).get('result')

    def diagnostics(self, path):
        return [item['params'] for item in self.events if item.get('method') == 'textDocument/publishDiagnostics' and item['params']['uri'] == path.as_uri()]

    def close(self):
        try:
            self.call('shutdown')
            self.send('exit')
            self.proc.stdin.close()
            self.proc.wait(timeout=8)
            stderr = self.proc.stderr.read().decode()
            if self.proc.returncode != 0 or stderr:
                raise AssertionError((self.proc.returncode, stderr))
        finally:
            if self.proc.poll() is None:
                self.proc.kill()
                self.proc.wait(timeout=8)
            if os.environ.get('EDITOR_REPAIR_EVIDENCE'):
                output = Path(os.environ['EDITOR_REPAIR_EVIDENCE'])
                output.mkdir(parents=True, exist_ok=True)
                (output/f'{self.label}-input.bin').write_bytes(self.sent)
                (output/f'{self.label}-output.bin').write_bytes(self.received)
                (output/f'{self.label}.json').write_text(json.dumps({'events': self.events, 'filesystem_mutations': self.mutations, 'exit': self.proc.returncode}, indent=2)+'\n')
            for stream in [self.proc.stdin, self.proc.stdout, self.proc.stderr]:
                stream.close()


class EditorIsolationTests(unittest.TestCase):
    def wire(self, root, label, rooted=True):
        wire = Wire(root, label, rooted)
        self.addCleanup(wire.close)
        self.assertIn('result', wire.call('initialize'))
        return wire

    def assert_usable(self, wire, path, source, word):
        hover = wire.hover(path, source, word)
        self.assertIsNotNone(hover)
        self.assertEqual(hover['contents']['value'], 'I64')
        self.assertEqual(wire.diagnostics(path)[-1]['diagnostics'], [])

    def test_original_initial_admission_frames(self):
        # Same ordered operations/source/positions as scrutiny r1 raw admission
        # sessions, with fresh temporary URIs and equivalent numeric request IDs.
        for mode in ['missing', 'directory']:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                main = root/'main.prm'
                source = 'module main; import dep; task main()->I64 effects[]{return dep::value();}'
                main.write_text(source)
                (root/'dep.prm').write_text('module dep; fn value()->I64{return 7;}')
                wire = self.wire(root, f'admission-{mode}')
                wire.open(main, source)
                self.assert_usable(wire, main, source, 'dep::')
                invalid = root/'absent.prm' if mode == 'missing' else root
                wire.open(invalid, 'module absent; task main()->I64 effects[]{return 1;}')
                self.assert_usable(wire, main, source, 'dep::')
                self.assertEqual(wire.diagnostics(invalid), [])
                self.assertTrue(any(e.get('method') == 'window/logMessage' for e in wire.events))
                # Rejected admission did not occupy the URI or reserve version1.
                if mode == 'missing':
                    invalid.write_text('module absent; task main()->I64 effects[]{return 1;}')
                    wire.open(invalid, invalid.read_text())
                    self.assert_usable(wire, invalid, invalid.read_text(), '1;')
                wire.close()
                self._cleanups.pop()

    def test_original_deleted_directory_lifecycle(self):
        for mode in ['delete', 'directory']:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                main, other = root/'main.prm', root/'other.prm'
                good = 'module main; task main()->I64 effects[]{return 17;}'
                aux = 'module other; task main()->I64 effects[]{return 23;}'
                main.write_text(good)
                other.write_text(aux)
                wire = self.wire(root, f'original-lifecycle-{mode}')
                wire.open(main, good)
                wire.open(other, aux)
                self.assert_usable(wire, main, good, '17')
                other.unlink()
                if mode == 'directory':
                    other.mkdir()
                wire.mutations.append({'action': mode, 'path': str(other), 'after_reply': wire.identifier})
                wire.change(main, good, 2)
                self.assert_usable(wire, main, good, '17')
                self.assertIsNone(wire.hover(other, aux, '23'))
                self.assertEqual(wire.diagnostics(other)[-1]['diagnostics'][0]['code'], 'E_IMPORT')
                wire.close_doc(other)
                self.assert_usable(wire, main, good, '17')
                self.assertEqual(wire.diagnostics(other)[-1]['diagnostics'], [])
                wire.close()
                self._cleanups.pop()

    def test_dependants_fail_restore_overlay_and_close_uses_disk(self):
        for mode in ['delete', 'directory']:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                main, caller, dep = root/'main.prm', root/'caller.prm', root/'dep.prm'
                good = 'module main; task main()->I64 effects[]{return 17;}'
                call = 'module caller; import dep; task main()->I64 effects[]{return dep::value();}'
                overlay = 'module dep; fn value()->I64{return 23;}'
                main.write_text(good)
                caller.write_text(call)
                dep.write_text(overlay)
                wire = self.wire(root, f'dependent-lifecycle-{mode}')
                for path, text in [(main, good), (caller, call), (dep, overlay)]:
                    wire.open(path, text)
                self.assert_usable(wire, caller, call, 'dep::')
                dep.unlink()
                if mode == 'directory':
                    dep.mkdir()
                wire.mutations.append({'action': mode, 'path': str(dep), 'after_reply': wire.identifier})
                wire.change(main, good, 2)
                self.assert_usable(wire, main, good, '17')
                self.assertIsNone(wire.hover(caller, call, 'dep::'))
                self.assertTrue(wire.diagnostics(caller)[-1]['diagnostics'])
                if mode == 'directory':
                    dep.rmdir()
                dep.write_text('module dep; fn value()->Text{return "disk";}')
                wire.mutations.append({'action': 'restore-with-different-disk-type', 'path': str(dep), 'after_reply': wire.identifier})
                wire.change(main, good, 3)
                # Still-open original I64 buffer must be restored, not discarded.
                self.assert_usable(wire, caller, call, 'dep::')
                self.assertEqual(wire.diagnostics(dep)[-1]['diagnostics'], [])
                wire.close_doc(dep)
                self.assertIsNone(wire.hover(caller, call, 'dep::'))
                self.assertTrue(wire.diagnostics(caller)[-1]['diagnostics'])
                self.assert_usable(wire, main, good, '17')
                dep.write_text(overlay)
                wire.change(main, good, 4)
                self.assert_usable(wire, caller, call, 'dep::')
                wire.close()
                self._cleanups.pop()

    def test_invalid_text_admission_and_edits_are_atomic(self):
        for kind, invalid in [('size', ' ' * 1048577), ('unicode', '\ud800')]:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                main, other = root/'main.prm', root/'other.prm'
                good = 'module main; task main()->I64 effects[]{return 17;}'
                aux = 'module other; task main()->I64 effects[]{return 23;}'
                main.write_text(good)
                other.write_text(aux)
                wire = self.wire(root, f'invalid-text-{kind}')
                wire.open(main, good)
                self.assert_usable(wire, main, good, '17')
                wire.open(other, invalid)
                self.assert_usable(wire, main, good, '17')
                self.assertEqual(wire.diagnostics(other), [])
                wire.open(other, aux, 1)
                self.assert_usable(wire, other, aux, '23')
                wire.change(other, invalid, 2)
                self.assert_usable(wire, main, good, '17')
                self.assert_usable(wire, other, aux, '23')
                self.assertEqual(wire.diagnostics(other)[-1]['version'], 1)
                wire.change(other, aux, 2)
                self.assert_usable(wire, other, aux, '23')
                self.assertEqual(wire.diagnostics(other)[-1]['version'], 2)
                wire.close()
                self._cleanups.pop()

    def test_no_workspace_root_keeps_independent_package_roots(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            a, b = root/'a', root/'b'
            a.mkdir()
            b.mkdir()
            main, other = a/'main.prm', b/'other.prm'
            good = 'module main; task main()->I64 effects[]{return 17;}'
            aux = 'module other; task main()->I64 effects[]{return 23;}'
            main.write_text(good)
            other.write_text(aux)
            wire = self.wire(root, 'independent-package-roots', rooted=False)
            wire.open(main, good)
            wire.open(other, aux)
            self.assert_usable(wire, main, good, '17')
            self.assert_usable(wire, other, aux, '23')
            other.unlink()
            wire.change(main, good, 2)
            self.assert_usable(wire, main, good, '17')
            wire.close()
            self._cleanups.pop()


if __name__ == '__main__':
    unittest.main()
