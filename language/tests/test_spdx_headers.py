# SPDX-License-Identifier: AGPL-3.0-or-later
"""Every Python, Rust, and Lean source under language/ carries the SPDX header (owner dual-license decision 2026-12-26);
LICENSE is the byte-exact GNU AGPL-3.0 text and NOTICE carries the confirmed copyright line. The scope is the
tool's own, so the guard and the tool cannot drift; validation/ and reports/ are evidence and are excluded."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE / 'tools'))
import spdx_headers  # noqa: E402  (language/tools/spdx_headers.py)

LICENSE_SHA256 = '0d96a4ff68ad6d4b6f1f30f713b18d5184912ba8dd389f86aa7710db079abcb0'
COPYRIGHT_LINE = 'Copyright 2026 Joona Tyrninoksa'
PY_HEADER = '# SPDX-License-Identifier: AGPL-3.0-or-later'
RS_HEADER = '// SPDX-License-Identifier: AGPL-3.0-or-later'
LEAN_HEADER = '-- SPDX-License-Identifier: AGPL-3.0-or-later'


class SpdxHeaderTests(unittest.TestCase):
    def test_every_source_file_in_scope_carries_the_header(self):
        report = spdx_headers.run(LANGUAGE, 'check')
        offending = [entry['path'] + ' (' + entry['reason'] + ')'
                     for key in ('missing', 'refused', 'misplaced') for entry in report[key]]
        self.assertEqual([], offending, 'files without the SPDX header on the required line:\n' + '\n'.join(offending))
        self.assertTrue(report['compliant'])
        self.assertEqual(report['scanned'], report['ok'])

    def test_scope_covers_the_decided_groups_and_excludes_evidence(self):
        sources = [p.relative_to(LANGUAGE).as_posix() for p in spdx_headers.iter_sources(LANGUAGE)]
        self.assertGreaterEqual(len(sources), 100, sources)
        required = [
            'primordial/__init__.py', 'primordial/__main__.py', 'primordial/native_src/src/lib.rs',
            'primordial/native_src/src/bin/checker.rs', 'tests/test_spdx_headers.py', 'tests/test_core.py',
            'tests/fixtures/interop/python_endpoint.py', 'tests/fixtures/interop/rust/src/main.rs',
            'tests/native_durable/harness.rs', 'tests/native_durable/run.py', 'benchmarks/run.py',
            'benchmarks/baseline/src/common.rs', 'benchmarks/baseline/src/bin/ints.rs', 'proofs/check.py',
            'proofs/Core.lean', 'proofs/Authority.lean', 'proofs/Durability.lean',
            'proofs/Swarm.lean', 'proofs/CoreExamples.lean', 'primordial/proof_resources/ContractModel.lean',
            'native/checker.rs', 'bench.py', 'tools/spdx_headers.py',
        ]
        if (LANGUAGE / 'live-trials' / 'run_trial.py').is_file():
            required.append('live-trials/run_trial.py')
        for item in required:
            self.assertIn(item, sources, item)
        for path in sources:
            parts = path.split('/')
            self.assertFalse(parts[0] in ('validation', 'reports'), path)
            self.assertNotIn('__pycache__', parts, path)
            self.assertNotIn('target', parts, path)
            self.assertTrue(path.endswith(('.py', '.rs', '.lean')), path)
        # Evidence trees are excluded (and verified directly when present in a checkout).
        self.assertIn('validation', spdx_headers.EXCLUDED_DIRS)
        self.assertIn('reports', spdx_headers.EXCLUDED_DIRS)
        self.assertFalse(spdx_headers.in_scope(LANGUAGE / 'validation' / 'dummy.py', LANGUAGE))
        if (LANGUAGE / 'validation').is_dir() and any((LANGUAGE / 'validation').rglob('*.py')):
            self.assertFalse(spdx_headers.in_scope(next((LANGUAGE / 'validation').rglob('*.py')), LANGUAGE))
        self.assertFalse(spdx_headers.in_scope(LANGUAGE / 'LICENSE', LANGUAGE))

    def test_header_position_is_line_one_or_after_a_shebang(self):
        shebangs = 0
        for path in spdx_headers.iter_sources(LANGUAGE):
            lines = path.read_text(encoding='utf-8').splitlines()
            if path.suffix == '.rs':
                self.assertEqual(RS_HEADER, lines[0], path)
            elif path.suffix == '.lean':
                self.assertEqual(LEAN_HEADER, lines[0], path)
            elif lines[0].startswith('#!'):
                shebangs += 1
                self.assertEqual(PY_HEADER, lines[1], path)
            else:
                self.assertEqual(PY_HEADER, lines[0], path)
            self.assertNotIn('Copyright', '\n'.join(lines[:3]), path.as_posix() + ': NOTICE carries the copyright line')
        min_shebangs = 3 if (LANGUAGE / 'live-trials' / 'run_trial.py').is_file() else 2
        self.assertGreaterEqual(shebangs, min_shebangs, 'proofs/check.py and tests/native_durable/run.py (plus live-trials/run_trial.py when present) keep their shebangs')

    def test_tool_check_mode_through_the_real_command(self):
        process = subprocess.run([sys.executable, str(LANGUAGE / 'tools' / 'spdx_headers.py'), '--check', '--json'],
                                 capture_output=True, text=True, timeout=120)
        self.assertEqual(0, process.returncode, process.stdout + process.stderr)
        report = json.loads(process.stdout)
        self.assertEqual('check', report['mode'])
        self.assertTrue(report['compliant'])
        self.assertEqual([], report['missing'])
        self.assertEqual(report['scanned'], report['ok'])
        self.assertEqual({'.py': PY_HEADER, '.rs': RS_HEADER, '.lean': LEAN_HEADER}, report['header'])

    def test_apply_is_idempotent_positional_and_refuses_what_it_would_break(self):
        with tempfile.TemporaryDirectory(prefix='primordial-spdx-') as folder:
            root = Path(folder)
            (root / 'primordial').mkdir()
            (root / 'validation' / 'lane').mkdir(parents=True)
            (root / 'primordial' / '__pycache__').mkdir()
            files = {
                'primordial/plain.py': b'"""Doc."""\nVALUE = 1\n',
                'primordial/script.py': b'#!/usr/bin/env python3\n"""Doc."""\nimport sys\n',
                'primordial/crlf.py': b'"""Doc."""\r\nVALUE = 1\r\n',
                'primordial/noeol.rs': b'fn main() {}',
                'primordial/lib.rs': b'//! Module doc.\n#![forbid(unsafe_code)]\npub fn f() {}\n',
                'primordial/model.lean': b'import Init\ntheorem ok : True := trivial\n',
                'primordial/coded.py': b'# -*- coding: utf-8 -*-\n"""Doc."""\n',
                'primordial/done.py': PY_HEADER.encode() + b'\n"""Already compliant."""\n',
                'primordial/elsewhere.py': b'"""Doc."""\n# SPDX-License-Identifier: MIT\n',
                'primordial/other.rs': b'// SPDX-License-Identifier: MIT\nfn main() {}\n',
                'validation/lane/evidence.py': b'print(1)\n',
                'primordial/__pycache__/cached.py': b'print(1)\n',
                'primordial/notes.md': b'# not source\n',
            }
            for name, data in files.items():
                (root / name).write_bytes(data)
            before = spdx_headers.run(root, 'check')
            self.assertEqual(sorted(e['path'] for e in before['missing']),
                             ['primordial/crlf.py', 'primordial/lib.rs', 'primordial/model.lean', 'primordial/noeol.rs', 'primordial/plain.py', 'primordial/script.py'])
            self.assertEqual(['primordial/coded.py'], [e['path'] for e in before['refused']])
            self.assertEqual(['primordial/elsewhere.py', 'primordial/other.rs'], sorted(e['path'] for e in before['misplaced']))
            self.assertFalse(before['compliant'])
            self.assertEqual(10, before['scanned'], 'validation/, __pycache__/ and non-source files are not scanned')

            first = spdx_headers.run(root, 'apply')
            self.assertEqual(sorted(before_missing['path'] for before_missing in before['missing']), sorted(first['added']))
            self.assertEqual((root / 'primordial' / 'plain.py').read_bytes(), PY_HEADER.encode() + b'\n' + files['primordial/plain.py'])
            self.assertEqual((root / 'primordial' / 'script.py').read_bytes(),
                             b'#!/usr/bin/env python3\n' + PY_HEADER.encode() + b'\n"""Doc."""\nimport sys\n')
            self.assertEqual((root / 'primordial' / 'crlf.py').read_bytes(), PY_HEADER.encode() + b'\r\n' + files['primordial/crlf.py'])
            self.assertEqual((root / 'primordial' / 'noeol.rs').read_bytes(), RS_HEADER.encode() + b'\nfn main() {}')
            self.assertEqual((root / 'primordial' / 'lib.rs').read_bytes(), RS_HEADER.encode() + b'\n' + files['primordial/lib.rs'])
            self.assertEqual((root / 'primordial' / 'model.lean').read_bytes(), LEAN_HEADER.encode() + b'\n' + files['primordial/model.lean'])
            for untouched in ('primordial/coded.py', 'primordial/done.py', 'primordial/elsewhere.py', 'primordial/other.rs',
                              'validation/lane/evidence.py', 'primordial/__pycache__/cached.py', 'primordial/notes.md'):
                self.assertEqual(files[untouched], (root / untouched).read_bytes(), untouched)

            snapshot = {name: (root / name).read_bytes() for name in files}
            second = spdx_headers.run(root, 'apply')
            self.assertEqual([], second['added'], 'second apply must change nothing')
            self.assertEqual(snapshot, {name: (root / name).read_bytes() for name in files})
            self.assertEqual(['primordial/coded.py'], [e['path'] for e in second['refused']])
            self.assertFalse(second['compliant'], 'refused and misplaced files keep the tree non-compliant')
            # The shebang-and-header file is still a valid module whose docstring survives the comment.
            namespace = {}
            exec(compile((root / 'primordial' / 'script.py').read_bytes(), 'script.py', 'exec'), namespace)
            self.assertEqual('Doc.', namespace['__doc__'])

    def test_license_text_and_notice_copyright_line(self):
        digest = hashlib.sha256((LANGUAGE / 'LICENSE').read_bytes()).hexdigest()
        self.assertEqual(LICENSE_SHA256, digest, 'language/LICENSE must stay the byte-exact GNU AGPL-3.0 text')
        notice = (LANGUAGE / 'NOTICE').read_text(encoding='utf-8').splitlines()
        self.assertIn(COPYRIGHT_LINE, notice, 'NOTICE must carry the owner-confirmed copyright line')
        self.assertEqual('Primordial language implementation', notice[0])


if __name__ == '__main__':
    unittest.main()
