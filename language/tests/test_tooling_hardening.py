# SPDX-License-Identifier: AGPL-3.0-or-later
"""Lane tooling_hardening_r1: the LSP server survives symlink loops in document and root URIs on every supported
Python (3.11/3.12 raise RuntimeError from Path.resolve, 3.13+ OSError or nothing), and the tooling modules use the
one canonical resolver instead of a bare Path.resolve(strict=True)."""
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))
from primordial.lsp import read_message

ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
ENV['PYTHONPATH'] = str(LANGUAGE)
SOURCE = 'module main; fn main(x: I64) -> I64 { return x; }'


def frame(value):
    body = json.dumps(value).encode('utf-8')
    return f'Content-Length: {len(body)}\r\n\r\n'.encode() + body


def request(method, params=None, identifier=None):
    data = {'jsonrpc': '2.0', 'method': method, 'params': params or {}}
    if identifier is not None:
        data['id'] = identifier
    return data


def session(messages, *root_args):
    proc = subprocess.run([sys.executable, '-m', 'primordial', 'lsp', *root_args], input=b''.join(frame(x) for x in messages),
                          capture_output=True, env=ENV, timeout=30)
    replies, stream = [], io.BytesIO(proc.stdout)
    try:
        while True:
            raw = read_message(stream)
            if raw is None:
                break
            replies.append(json.loads(raw))
    except ValueError:
        pass  # a CLI diagnostic (plain JSON, not framed) ends the stream
    return proc, replies


def loop_resolves_here():
    """True on Pythons whose non-strict Path.resolve tolerates a self-referential symlink (3.13+)."""
    with tempfile.TemporaryDirectory() as folder:
        loop = Path(folder) / 'loop'
        loop.symlink_to('loop')
        try:
            loop.resolve()
            return True
        except (RuntimeError, OSError):
            return False


class LspSymlinkLoopTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='primordial-lsp-loop-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.doc = self.root / 'main.prm'
        self.doc.write_text(SOURCE)
        self.loop = self.root / 'loop.prm'
        self.loop.symlink_to('loop.prm')

    def test_loop_document_uri_is_answered_and_the_server_keeps_serving(self):
        messages = [request('initialize', {'rootUri': self.root.as_uri()}, 1), request('initialized'),
                    request('textDocument/didOpen', {'textDocument': {'uri': self.loop.as_uri(), 'version': 1, 'languageId': 'primordial', 'text': 'module loop;'}}),
                    request('textDocument/hover', {'textDocument': {'uri': self.loop.as_uri()}, 'position': {'line': 0, 'character': 0}}, 2),
                    request('textDocument/didOpen', {'textDocument': {'uri': self.doc.as_uri(), 'version': 1, 'languageId': 'primordial', 'text': SOURCE}}),
                    request('textDocument/hover', {'textDocument': {'uri': self.doc.as_uri()}, 'position': {'line': 0, 'character': SOURCE.index('x: I64')}}, 3),
                    request('shutdown', {}, 4), request('exit')]
        proc, replies = session(messages, '--root', str(self.root))
        self.assertEqual(b'', proc.stderr, 'a symlink loop must not surface as a Python traceback')
        self.assertEqual(0, proc.returncode)
        indexed = {x['id']: x for x in replies if 'id' in x}
        self.assertIn('capabilities', indexed[1]['result'])
        logged = [x['params']['message'] for x in replies if x.get('method') == 'window/logMessage']
        self.assertTrue(any(m.startswith('textDocument/didOpen:') for m in logged), logged)
        self.assertIn('error', indexed[2], 'hover on the never-admitted loop document is an error reply')
        self.assertEqual(-32602, indexed[2]['error']['code'])
        self.assertEqual('x: I64', indexed[3]['result']['contents']['value'], 'the server still serves the next document')
        self.assertIsNone(indexed[4]['result'])
        published = [x['params']['uri'] for x in replies if x.get('method') == 'textDocument/publishDiagnostics']
        self.assertNotIn(self.loop.as_uri(), published, 'a document that was never admitted gets no diagnostics')
        self.assertIn(self.doc.as_uri(), published)

    def test_loop_root_is_refused_or_contained_without_traceback(self):
        tolerant = loop_resolves_here()
        loop_dir = self.root / 'loopdir'
        loop_dir.symlink_to('loopdir')
        # --root on the command line
        proc, replies = session([request('initialize', {}, 1), request('initialized'),
                                 request('textDocument/didOpen', {'textDocument': {'uri': self.doc.as_uri(), 'version': 1, 'languageId': 'primordial', 'text': SOURCE}}),
                                 request('shutdown', {}, 2), request('exit')], '--root', str(loop_dir))
        self.assertNotIn(b'Traceback', proc.stderr, 'a symlink loop must not surface as a Python traceback')
        if tolerant:
            self.assertEqual((0, b''), (proc.returncode, proc.stderr))
            self.assertEqual([1, 2], sorted(x['id'] for x in replies if 'id' in x))
        else:
            # The CLI's own text-mode diagnostic (the lsp command has no --json): the same OSError path as any other host error.
            self.assertEqual(1, proc.returncode)
            self.assertTrue(proc.stderr.startswith(b'E_HOST_IO'), proc.stderr)
            self.assertEqual(b'', proc.stdout, 'no server started')
        # rootUri in initialize
        proc, replies = session([request('initialize', {'rootUri': loop_dir.as_uri()}, 1), request('shutdown', {}, 2), request('exit')])
        self.assertEqual(b'', proc.stderr, 'a symlink loop must not surface as a Python traceback')
        indexed = {x['id']: x for x in replies if 'id' in x}
        self.assertEqual({1, 2}, set(indexed))
        if tolerant:
            self.assertIn('result', indexed[1])
            self.assertEqual(0, proc.returncode)
        else:
            self.assertEqual(-32602, indexed[1]['error']['code'])
            self.assertIn('loop', indexed[1]['error']['message'].lower())
            self.assertEqual(-32002, indexed[2]['error']['code'], 'the server stayed uninitialized and alive')
            self.assertEqual(1, proc.returncode, 'exit without a completed shutdown is 1, as for every uninitialized server')


class CanonicalResolverTests(unittest.TestCase):
    def test_tooling_modules_use_the_shared_resolver(self):
        """general/checker.py owns the one mapping of a symlink loop to OSError(ELOOP); no owned module re-implements it."""
        offenders = {}
        for name in ('interop.py', 'providers.py', 'contracts.py', 'lsp.py', 'trace.py'):
            text = (LANGUAGE / 'primordial' / name).read_text(encoding='utf-8')
            hits = re.findall(r'\.resolve\(strict=True\)', text)
            if hits:
                offenders[name] = len(hits)
        self.assertEqual({}, offenders)
        lsp = (LANGUAGE / 'primordial' / 'lsp.py').read_text(encoding='utf-8')
        self.assertNotRegex(lsp, r'\)\.resolve\(\)', 'the LSP maps URIs and roots through resolve_path only')
        # Repair round 1 (scrutiny L1): the three CLI-reachable store/root sites outside the lane's original files.
        for name in ('general_runtime.py', 'runtime.py', 'capabilities.py'):
            module = (LANGUAGE / 'primordial' / name).read_text(encoding='utf-8')
            self.assertNotRegex(module, r'\.resolve\(', name + ' resolves host paths through general.checker only')



class StoreAndRootSymlinkLoopTests(unittest.TestCase):
    """Repair round 1 (scrutiny L1): `runtime-inspect --store <loop>` and `inspect --store <loop>` are E_HOST_IO on every
    supported Python, and a capabilities root that is a symlink loop is accepted lazily like an absent root (as the
    native engine does) with every file read under it failing closed; none of the three is a traceback."""
    READER = 'module main; task main() -> Outcome<Text> effects [file.read] { return read_text("data"); }'

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='primordial-store-loop-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.loop = self.root / 'loop'
        self.loop.symlink_to('loop')
        self.loop_dir = self.root / 'loopdir'
        self.loop_dir.symlink_to('loopdir')

    def cli(self, *args):
        return subprocess.run([sys.executable, '-m', 'primordial', *args], cwd=self.root, env=ENV, capture_output=True, text=True, timeout=120)

    def test_store_loops_are_e_host_io_on_both_inspect_commands(self):
        for command, run in (('runtime-inspect', 'add-1'), ('inspect', 'x')):
            with self.subTest(command=command):
                proc = self.cli(command, '--store', str(self.loop), '--run-id', run, '--json')
                self.assertEqual((1, ''), (proc.returncode, proc.stderr), 'a symlink loop must not surface as a Python traceback')
                diagnostic = json.loads(proc.stdout)['diagnostic']
                self.assertEqual('E_HOST_IO', diagnostic['code'])
                # 3.11/3.12: the resolver names the loop; 3.13+ tolerates it and sqlite refuses the path. Same code either way.
                self.assertTrue('loop' in diagnostic['message'].lower() or 'unable to open database file' in diagnostic['message'], diagnostic['message'])
                self.assertFalse(self.loop.exists(), 'nothing was created at the loop')

    def test_capabilities_root_loop_is_accepted_lazily_and_every_read_under_it_fails_closed(self):
        from primordial.capabilities import Capabilities
        caps = Capabilities({'file.read': {'data'}}, {'data': 'x.txt'}, self.loop_dir)
        self.assertTrue(caps.root.is_absolute() and caps.root.name == 'loopdir', 'the loop root is kept as an absolute path on every interpreter')
        with self.assertRaises(OSError):
            caps.file_path('data')
        with self.assertRaises(OSError):
            caps.read_file('data')
        # Through the CLI: a loop root behaves exactly like an absent root (the control), on 3.11 as on 3.13+.
        reader = self.root / 'reader.prm'
        reader.write_text(self.READER)
        lock = self.root / 'reader.lock'
        locked = self.cli('lock', str(reader), '--root', str(self.root), '--output', str(lock), '--json')
        self.assertEqual(0, locked.returncode, locked.stderr)
        results = {}
        for name, root in (('loop', self.loop_dir), ('absent', self.root / 'absent')):
            caps_file = self.root / (name + '.json')
            caps_file.write_text(json.dumps({'grants': {'file.read': ['data']}, 'files': {'data': 'x.txt'}, 'root': str(root)}))
            proc = self.cli('run', str(reader), '--lock', str(lock), '--inputs', '{}', '--store', str(self.root / (name + '.sqlite')),
                            '--run-id', 'r-' + name, '--capabilities', str(caps_file), '--json')
            self.assertEqual((0, ''), (proc.returncode, proc.stderr), name)
            results[name] = json.loads(proc.stdout)
            self.assertEqual(('complete', 'Err', ['E_FILE_READ']), (results[name]['status'], results[name]['result']['tag'], results[name]['result']['values']), name)
        self.assertEqual(results['absent']['result'], results['loop']['result'])


if __name__ == '__main__':
    unittest.main()
