# SPDX-License-Identifier: AGPL-3.0-or-later
"""Host input file boundary: 16 MiB in both engines, through the real CLI.

Owner decision 2026-10-27 (ops/decisions/owner-decisions-2026-10-27.md, "Host input
boundary"): a `--input-file` of exactly 16 x 1048576 bytes is accepted and one byte
more is E_LIMIT, with the same code and message in the Python reference CLI and the
native binary, before any store is opened. Configuration files keep their 1 MiB
bound. Cargo is required to build the native binary; its absence is a refusal, not
a skip, as in the other native tests."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from primordial.capabilities import Capabilities, HOST_CONFIG_FILE_LIMIT, HOST_INPUT_FILE_LIMIT, JSON_NESTING_LIMIT, parse_inputs, read_input_file
from primordial.frontend import Diagnostic
from primordial.general import load
from primordial.native_backend import compile_program

LANGUAGE = Path(__file__).resolve().parents[1]
LIMIT = 16 * 1048576
ENVELOPE = b'{"x":""}'
MESSAGE = 'Host input file exceeds 16 MiB'
SOURCE = 'module main;\ntask main(x:Text)->I64 effects[]{return text_len(x);}\n'


def write_input(path, total):
    """A JSON object {"x":"aaa..."} of exactly `total` bytes; the task returns the text length."""
    body = ENVELOPE[:6] + b'a' * (total - len(ENVELOPE)) + ENVELOPE[6:]
    assert len(body) == total
    path.write_bytes(body)
    return total - len(ENVELOPE)


class InputBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if shutil.which('cargo') is None:
            raise RuntimeError('The host input boundary test drives the native CLI; Cargo absence is a refusal, not a skip')
        cls.temp = tempfile.TemporaryDirectory(prefix='primordial-input-boundary-')
        cls.root = Path(cls.temp.name)
        cls.source = cls.root / 'main.prm'
        cls.source.write_text(SOURCE)
        cls.binary = cls.root / 'native'
        compile_program(load(cls.source), cls.binary)
        cls.exact, cls.over = cls.root / 'exact.json', cls.root / 'over.json'
        cls.exact_length = write_input(cls.exact, LIMIT)
        write_input(cls.over, LIMIT + 1)
        cls.broken = cls.root / 'broken.json'
        cls.broken.write_bytes(b'{"x":"\xff"}')
        # Both engines mint a new durable identity only under a verified lock (owner decision 2026-10-27);
        # one lockfile serves the reference CLI and the native binary built from the same source.
        cls.lock = cls.root / 'main.lock'
        locked = subprocess.run([sys.executable, '-m', 'primordial', 'lock', str(cls.source), '--json', '--output', str(cls.lock)],
                                cwd=LANGUAGE, capture_output=True, text=True, timeout=120)
        if locked.returncode != 0 or json.loads(locked.stdout.strip().splitlines()[-1]).get('status') != 'created':
            raise RuntimeError('lockfile for the reference durable probes was not created: %s %s' % (locked.stdout, locked.stderr))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def native(self, *args):
        proc = subprocess.run([str(self.binary), '--json', *args], capture_output=True, text=True, timeout=120,
                              env={**os.environ, 'PATH': '/nonexistent'})
        self.assertEqual(proc.stderr, '')
        return json.loads(proc.stdout), proc.returncode

    def reference(self, *args):
        proc = subprocess.run([sys.executable, '-m', 'primordial', 'run', str(self.source), '--json', *args],
                              cwd=LANGUAGE, capture_output=True, text=True, timeout=300,
                              env={k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONHOME')})
        self.assertEqual(proc.stderr, '', proc.stderr)
        return json.loads(proc.stdout.strip().splitlines()[-1]), proc.returncode

    def test_native_accepts_exactly_16_mib_and_refuses_one_more_byte(self):
        self.assertEqual(HOST_INPUT_FILE_LIMIT, LIMIT)
        accepted, code = self.native('--input-file', str(self.exact))
        self.assertEqual((accepted['status'], accepted['value'], code), ('complete', self.exact_length, 0), accepted)
        refused, code = self.native('--input-file', str(self.over))
        self.assertEqual((refused['status'], refused['diagnostic']['code'], refused['diagnostic']['message'], code),
                         ('error', 'E_LIMIT', MESSAGE, 1), refused)
        # Refused before any store exists: no file is created for a durable invocation.
        store = self.root / 'refused.sqlite'
        refused, code = self.native('--input-file', str(self.over), '--store', str(store), '--run-id', 'r')
        self.assertEqual((refused['diagnostic']['code'], refused['diagnostic']['message'], code), ('E_LIMIT', MESSAGE, 1))
        self.assertFalse(store.exists())

    def test_reference_cli_agrees_with_the_native_binary_byte_for_byte(self):
        native_ok, native_ok_exit = self.native('--input-file', str(self.exact))
        native_err, native_err_exit = self.native('--input-file', str(self.over))
        reference_ok, reference_ok_exit = self.reference('--input-file', str(self.exact))
        self.assertEqual((reference_ok.get('status'), reference_ok.get('value'), reference_ok_exit),
                         (native_ok['status'], native_ok['value'], native_ok_exit),
                         'reference CLI differs from native on a 16 MiB input file: %s. If this is E_LIMIT "Source exceeds 1 MiB", '
                         '__main__.py still reads --input-file through read_source; the owner decision needs '
                         'capabilities.read_input_file there (patch: reports/boundary_r1/main-input-file.patch)' % reference_ok)
        reference_err, reference_err_exit = self.reference('--input-file', str(self.over))
        self.assertEqual((reference_err.get('status'), reference_err['diagnostic']['code'], reference_err['diagnostic']['message'],
                          reference_err_exit),
                         (native_err['status'], native_err['diagnostic']['code'], native_err['diagnostic']['message'], native_err_exit),
                         'reference CLI and native binary disagree one byte over the 16 MiB bound: %s' % reference_err)
        self.assertEqual(reference_err['diagnostic']['message'], MESSAGE)

    def test_both_engines_refuse_a_non_utf8_input_file_with_e_encoding(self):
        # Encoding is judged before JSON syntax in both engines (boundary_scrutiny_r1 found native
        # answering E_INPUT here while the reference answered E_ENCODING).
        native_err, native_exit = self.native('--input-file', str(self.broken))
        reference_err, reference_exit = self.reference('--input-file', str(self.broken))
        self.assertEqual((native_err['status'], native_err['diagnostic']['code'], native_err['diagnostic']['message'], native_exit),
                         ('error', 'E_ENCODING', 'Input file must be valid UTF-8', 1), native_err)
        self.assertEqual((reference_err['status'], reference_err['diagnostic']['code'], reference_err['diagnostic']['message'], reference_exit),
                         (native_err['status'], native_err['diagnostic']['code'], native_err['diagnostic']['message'], native_exit), reference_err)

    def test_configuration_files_keep_their_one_mib_bound(self):
        # Only the input-file bound moved: a capabilities file one byte over 1 MiB is still refused as before,
        # and one of exactly 1 MiB (valid JSON padded with whitespace) is still read.
        small = self.root / 'small.json'
        small.write_bytes(b'{"x":"a"}')
        exact_config, over_config = self.root / 'caps-exact.json', self.root / 'caps-over.json'
        body = b'{"grants":{}}'
        exact_config.write_bytes(body + b' ' * (1048576 - len(body)))
        over_config.write_bytes(body + b' ' * (1048577 - len(body)))
        store = self.root / 'config.sqlite'
        refused, code = self.native('--input-file', str(small), '--store', str(store), '--run-id', 'c', '--capabilities', str(over_config),
                                    '--lock', str(self.lock))
        self.assertEqual((refused['diagnostic']['code'], refused['diagnostic']['message'], code), ('E_LIMIT', 'Host file exceeds 1 MiB', 1))
        self.assertFalse(store.exists())
        accepted, code = self.native('--input-file', str(small), '--store', str(store), '--run-id', 'c', '--capabilities', str(exact_config),
                                     '--lock', str(self.lock))
        self.assertEqual((accepted['status'], code), ('complete', 0), accepted)
        # The reference CLI: same code, same message (boundary_scrutiny_r1 found "Host configuration exceeds1MiB"),
        # refused before the store exists, and the exact-size file accepted.
        self.assertEqual(HOST_CONFIG_FILE_LIMIT, 1048576)
        reference_store = self.root / 'config-reference.sqlite'
        reference_refused, code = self.reference('--input-file', str(small), '--store', str(reference_store), '--run-id', 'c',
                                                 '--capabilities', str(over_config), '--lock', str(self.lock))
        self.assertEqual((reference_refused['status'], reference_refused['diagnostic']['code'], reference_refused['diagnostic']['message'], code),
                         ('error', refused['diagnostic']['code'], refused['diagnostic']['message'], 1), reference_refused)
        self.assertFalse(reference_store.exists())
        reference_accepted, code = self.reference('--input-file', str(small), '--store', str(reference_store), '--run-id', 'c',
                                                  '--capabilities', str(exact_config), '--lock', str(self.lock))
        self.assertEqual((reference_accepted['status'], code), ('complete', 0), reference_accepted)

    def test_capabilities_reader_and_input_reader_bounds(self):
        big = self.root / 'resources' / 'big.bin'
        big.parent.mkdir()
        big.write_bytes(b'z' * (17 * 1048576))
        caps = Capabilities({'file.read': {'big'}}, {'big': 'big.bin'}, big.parent)
        self.assertEqual(len(caps.read_file('big')), HOST_INPUT_FILE_LIMIT + 1, 'the default reads limit + 1 bytes; callers judge the length')
        self.assertEqual(len(caps.read_file('big', limit=1048576)), 1048577)
        text = read_input_file(self.exact)
        self.assertEqual(len(text.encode('utf-8')), LIMIT)
        with self.assertRaises(Diagnostic) as got:
            read_input_file(self.over)
        self.assertEqual((got.exception.code, got.exception.message), ('E_LIMIT', MESSAGE))
        with self.assertRaises(Diagnostic) as got:
            read_input_file(self.broken)
        self.assertEqual((got.exception.code, got.exception.message), ('E_ENCODING', 'Input file must be valid UTF-8'))

    def test_symlink_loop_in_a_file_resource_is_oserror_not_runtimeerror(self):
        # Python 3.11/3.12 raise RuntimeError from Path.resolve(strict=True) on a loop; the host maps it to
        # OSError(ELOOP) so read_text yields Err E_FILE_READ on every supported interpreter.
        root = self.root / 'loops'
        root.mkdir()
        (root / 'loop').symlink_to('loop')
        caps = Capabilities({'file.read': {'loop'}}, {'loop': 'loop'}, root)
        with self.assertRaises(OSError):
            caps.file_path('loop')
        with self.assertRaises(OSError):
            caps.read_file('loop')


    def nested(self, depth):
        return '{"x":' + '[' * depth + ']' * depth + '}'

    def test_parse_inputs_is_as_strict_as_the_native_codec(self):
        # boundary_revalidation_r2: the reference accepted NaN/Infinity/1e999 and lone surrogates and refused nesting at
        # the interpreter's recursion limit, so the engines named the same input differently. One parser, the native rules.
        self.assertEqual(JSON_NESTING_LIMIT, 2048)
        self.assertEqual(parse_inputs('{"x":"a","x":"bb"}'), {'x': 'bb'}, 'duplicate keys keep the last value, as codec::parse_inputs does')
        self.assertEqual(parse_inputs('{"x":1.5,"y":"\\ud83d\\ude00","z":"[[[{{{"}'), {'x': 1.5, 'y': '\U0001F600', 'z': '[[[{{{'})
        self.assertEqual(parse_inputs('{"x":"\\"[[[[\\\\"}'), {'x': '"[[[[\\'})
        # 2048 open containers including the outer object are accepted on every interpreter; 2049 are refused.
        node, depth = parse_inputs(self.nested(JSON_NESTING_LIMIT - 1))['x'], 1
        while node:
            node, depth = node[0], depth + 1
        self.assertEqual(depth, JSON_NESTING_LIMIT - 1)
        # boundary_revalidation_r3 residual lows: an integer literal beyond f64 is non-finite to serde_json (E_INPUT on native),
        # `-0` is the float -0.0 to it (E_INPUT_TYPE for an I64 on native); the reference reads both the same way now.
        self.assertEqual(parse_inputs('{"n":-0}'), {'n': -0.0})
        self.assertIsInstance(parse_inputs('{"n":-0}')['n'], float)
        self.assertEqual(parse_inputs('{"n":0}'), {'n': 0})
        self.assertIsInstance(parse_inputs('{"n":' + '9' * 20 + '}')['n'], float, 'beyond u64, serde_json parses an f64')
        self.assertEqual(parse_inputs('{"n":' + str(2 ** 64 - 1) + ',"m":' + str(-(2 ** 63)) + '}'), {'n': 2 ** 64 - 1, 'm': -(2 ** 63)})
        for text in (self.nested(JSON_NESTING_LIMIT), self.nested(100000), '{"x":NaN}', '{"x":Infinity}', '{"x":-Infinity}', '{"x":1e999}',
                     '{"x":-1e999}', '{"x":[1e999]}', '{"x":"\\ud800"}', '{"x":"\\udfff"}', '{"\\ud800":"a"}', '{"x":["a",{"k":"\\ud800"}]}',
                     '{"x":"a"} x', '{"x":', '', '{"x":"\\ud83d"}', '{"x":' + '9' * 309 + '}', '{"x":' + '9' * 400 + '}', '{"x":-' + '9' * 4300 + '}',
                     '{"x":' + '9' * 5000 + '}'):
            with self.assertRaises(Diagnostic, msg=text[:40]) as got:
                parse_inputs(text)
            self.assertEqual((got.exception.code, got.exception.message), ('E_INPUT', 'Inputs must be valid JSON'), text[:40])

    def test_malformed_json_inputs_answer_alike_in_both_engines(self):
        # Through the real CLIs: same status, code, message, value and exit on every shape, on this interpreter and native.
        shapes = {'nan': '{"x":NaN}', 'infinity': '{"x":Infinity}', 'negative-infinity': '{"x":-Infinity}', 'exponent': '{"x":1e999}',
                  'lone-surrogate': '{"x":"\\ud800"}', 'surrogate-key': '{"\\ud800":"a"}', 'nest-1000': self.nested(1000),
                  'nest-2047': self.nested(JSON_NESTING_LIMIT - 1), 'nest-2048': self.nested(JSON_NESTING_LIMIT),
                  'nest-100k': self.nested(100000),
                  'bigint-20': '{"x":' + '9' * 20 + '}', 'bigint-309': '{"x":' + '9' * 309 + '}', 'bigint-400': '{"x":' + '9' * 400 + '}',
                  'bigint-5000': '{"x":' + '9' * 5000 + '}', 'minus-zero': '{"x":-0}',
                  'duplicate-key': '{"x":"a","x":"bb"}'}  # last: the assertion after the loop reads its value
        expected = {'nan': 'E_INPUT', 'infinity': 'E_INPUT', 'negative-infinity': 'E_INPUT', 'exponent': 'E_INPUT', 'lone-surrogate': 'E_INPUT',
                    'surrogate-key': 'E_INPUT', 'nest-1000': 'E_INPUT_TYPE', 'nest-2047': 'E_INPUT_TYPE', 'nest-2048': 'E_INPUT',
                    'nest-100k': 'E_INPUT', 'duplicate-key': None,
                    # boundary_revalidation_r3 lows: 309-4300 digits were E_INPUT on native and E_INPUT_TYPE on the reference.
                    'bigint-20': 'E_INPUT_TYPE', 'bigint-309': 'E_INPUT', 'bigint-400': 'E_INPUT', 'bigint-5000': 'E_INPUT', 'minus-zero': 'E_INPUT_TYPE'}

        def shape(doc, code):
            diagnostic = doc.get('diagnostic') or {}
            return (doc.get('status'), diagnostic.get('code'), diagnostic.get('message'), doc.get('value'), code)

        for name, text in shapes.items():
            path = self.root / ('shape-%s.json' % name)
            path.write_text(text)
            native, native_exit = self.native('--input-file', str(path))
            reference, reference_exit = self.reference('--input-file', str(path))
            self.assertEqual(shape(reference, reference_exit), shape(native, native_exit), name)
            self.assertEqual((native['status'], (native.get('diagnostic') or {}).get('code'), native_exit),
                             ('complete', None, 0) if expected[name] is None else ('error', expected[name], 1), name)
        self.assertEqual(native['value'], 2, 'the duplicate key kept its last value "bb" on both engines')
        # Inline --inputs goes through the same parser on both engines.
        native, native_exit = self.native('--inputs', '{"x":1e999}')
        reference, reference_exit = self.reference('--inputs', '{"x":1e999}')
        self.assertEqual(shape(reference, reference_exit), shape(native, native_exit))
        self.assertEqual((native['diagnostic']['code'], native['diagnostic']['message']), ('E_INPUT', 'Inputs must be valid JSON'))

    def test_minus_zero_for_an_i64_parameter_answers_alike_in_both_engines(self):
        """boundary_revalidation_r3: `{"n":-0}` completed (0) on the reference and was E_INPUT_TYPE on native, the one shape where
        the reference accepted what native refused. serde_json keeps `-0` as the float -0.0 and cannot see the literal's text
        inside the codec, so the reference now reads it the same way; `0` and `-1` complete on both."""
        source = self.root / 'int.prm'
        source.write_text('module main;\ntask main(n:I64)->I64 effects[]{return n+1;}\n')
        binary = self.root / 'int-native'
        compile_program(load(source), binary)

        def both(text):
            native = subprocess.run([str(binary), '--json', '--inputs', text], capture_output=True, text=True, timeout=120)
            reference = subprocess.run([sys.executable, '-m', 'primordial', 'run', str(source), '--json', '--inputs', text], cwd=LANGUAGE,
                                       capture_output=True, text=True, timeout=300,
                                       env={k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONHOME')})
            self.assertEqual(('', ''), (native.stderr, reference.stderr))
            shape = lambda proc: (json.loads(proc.stdout.strip().splitlines()[-1]), proc.returncode)
            n, r = shape(native), shape(reference)
            self.assertEqual((r[0].get('status'), (r[0].get('diagnostic') or {}).get('code'), (r[0].get('diagnostic') or {}).get('message'), r[0].get('value'), r[1]),
                             (n[0].get('status'), (n[0].get('diagnostic') or {}).get('code'), (n[0].get('diagnostic') or {}).get('message'), n[0].get('value'), n[1]), text)
            return n[0], n[1]

        body, code = both('{"n":-0}')
        self.assertEqual((body['status'], body['diagnostic']['code'], code), ('error', 'E_INPUT_TYPE', 1))
        body, code = both('{"n":0}')
        self.assertEqual((body['status'], body['value'], code), ('complete', 1, 0))
        self.assertEqual(both('{"n":-1}')[0]['value'], 0)
        self.assertEqual(both('{"n":' + str(2 ** 63 - 1) + '}')[0]['status'], 'error', 'I64 MAX + 1 overflows on both, one shape')


if __name__ == '__main__':
    unittest.main()
