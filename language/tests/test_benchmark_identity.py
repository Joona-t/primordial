# SPDX-License-Identifier: AGPL-3.0-or-later
"""Stale-identity guard for the published benchmark report (VAL-C-BENCH).

`benchmarks/report.json` records what was built: the content hash of the native runtime
crate, the IR and generated Rust of every workload, the Rust baseline sources and the
release profile. This file recomputes each of those from the tree it lives in and fails
when any differs from the published value, naming the stale file set and the command
that republishes. No Cargo, no Rust toolchain: hashes and the Python emitter only.

Why content, not mtimes: mtimes do not survive clones and checkouts. Why this exists:
five times across rounds 2 and 3 a lane edited `primordial/native_src/` or
`native_backend.py` after the protocol run that published the report, so the report
described binaries no longer buildable from the tree (VALIDATION.md, "Open defects after
round 3"). The republish command, run from `language/`:

    PRIMORDIAL_CARGO_TARGET_DIR=<shared target> PYTHONPATH=. python3.11 benchmarks/run.py \
        --out reports/<lane>/protocol-run --scratch /private/tmp/<lane>/protocol-scratch \
        --fresh-root-targets --publish benchmarks
"""
import hashlib
import json
from pathlib import Path
import sys
import unittest

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))
from primordial import native_backend  # noqa: E402
from primordial import general_runtime  # noqa: E402
from primordial.general import load  # noqa: E402
from primordial.general_ir import encode  # noqa: E402
from primordial.lockfile import resolve_root  # noqa: E402

BENCH = LANGUAGE / 'benchmarks'
REPORT_JSON = BENCH / 'report.json'
REPORT_MD = BENCH / 'report.md'
PENDING = BENCH / 'PENDING_REPUBLISH.json'
PENDING_BANNER = 'PENDING REPUBLISH'
NATIVE_SRC = LANGUAGE / 'primordial' / 'native_src'
BACKEND = LANGUAGE / 'primordial' / 'native_backend.py'
BASELINE = BENCH / 'baseline'
WORKLOADS = BENCH / 'workloads'
REPUBLISH = ('PRIMORDIAL_CARGO_TARGET_DIR=<shared target> PYTHONPATH=. python3.11 benchmarks/run.py '
             '--out reports/<lane>/protocol-run --scratch /private/tmp/<lane>/protocol-scratch '
             '--fresh-root-targets --publish benchmarks   (from language/)')


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stale_message(file_set, rows):
    """One message: the stale file set, each recorded/current pair, the republish command."""
    lines = ['benchmarks/report.json is stale: it describes binaries not buildable from this tree.',
             'Stale file set: ' + file_set]
    for name, recorded, current in rows:
        lines.append('  %s: published %s, tree %s' % (name, recorded, current))
    lines.append('Republish from a fresh protocol run, last, after every native/backend edit:')
    lines.append('  ' + REPUBLISH)
    return '\n'.join(lines)


def tree_identity():
    """The two hashes a pending-republish declaration pins: the runtime crate and the backend module."""
    return {'runtime_sources_sha256': native_backend.runtime_hash(NATIVE_SRC),
            'native_backend_sha256': sha256_file(BACKEND)}


def pending_declaration():
    """A committed, visible declaration that the published report is stale on purpose (owner,
    2026-11-04: "no waits"): native edits may land before the next quiet-host publish as long as
    the declaration names this exact tree and report.md carries the banner. It is deleted by the
    next `run.py --publish`. A declaration for another tree, or one left behind after a publish,
    fails the guard like silent staleness did."""
    if not PENDING.exists():
        return None
    with PENDING.open(encoding='utf-8') as handle:
        declaration = json.load(handle)
    if declaration.get('tree') != tree_identity():
        raise AssertionError('benchmarks/PENDING_REPUBLISH.json declares a different tree than this one: '
                             're-declare it (tree hashes %s) or republish' % tree_identity())
    if PENDING_BANNER not in REPORT_MD.read_text(encoding='utf-8'):
        raise AssertionError('benchmarks/PENDING_REPUBLISH.json exists but benchmarks/report.md carries no '
                             '"%s" banner: the published page must say it is stale' % PENDING_BANNER)
    return declaration


def regenerate(family, entry):
    """IR bytes, generated Rust and entry path for a workload, exactly as `compile` derives them."""
    source = WORKLOADS / ('%s.prm' % family)
    program = load(source, root=None, intrinsics=general_runtime.runtime_intrinsics())
    _, _, entry_path = resolve_root(source, None)
    raw = encode(program)
    generated = native_backend.Emitter(json.loads(raw), entry_path).emit()
    return {'source_sha256': sha256_file(source), 'entry_path': entry_path,
            'closure_hash': json.loads(raw)['closure_hash'], 'ir_sha256': hashlib.sha256(raw).hexdigest(),
            'generated_source_sha256': hashlib.sha256(generated.encode('utf-8')).hexdigest()}


class PublishedIdentityTests(unittest.TestCase):
    """Key paths in report.json are given in full so a reader can check them by hand."""

    @classmethod
    def setUpClass(cls):
        with REPORT_JSON.open(encoding='utf-8') as handle:
            cls.report = json.load(handle)
        cls.prim = cls.report['candidates']['primordial']
        cls.rust = cls.report['candidates']['rust']

    def check(self, file_set, rows):
        stale = [(name, recorded, current) for name, recorded, current in rows if recorded != current]
        if stale:
            declaration = pending_declaration()
            if declaration is not None:
                self.skipTest('stale by declaration (benchmarks/PENDING_REPUBLISH.json, %s): %s'
                              % (declaration.get('declared_utc'), declaration.get('reason')))
            self.fail(stale_message(file_set, stale))

    def test_pending_declaration_is_absent_when_the_publish_is_current(self):
        # A declaration that outlives its publish would hide the next real staleness.
        if PENDING.exists():
            current = (self.prim['runtime_sources_sha256'] == native_backend.runtime_hash(NATIVE_SRC)
                       and self.prim.get('native_backend_sha256') == sha256_file(BACKEND))
            self.assertFalse(current, 'benchmarks/PENDING_REPUBLISH.json is left over: the publish is current, delete it')
            pending_declaration()

    def test_runtime_crate_matches_published_identity(self):
        # candidates.primordial.runtime_sources_sha256 == native_backend.runtime_hash(native_src):
        # Cargo.toml, Cargo.lock and every .rs under primordial/native_src/ (STAGING_IGNORE skipped).
        self.check('language/primordial/native_src/{Cargo.toml,Cargo.lock,src/**/*.rs}',
                   [('candidates.primordial.runtime_sources_sha256', self.prim['runtime_sources_sha256'],
                     native_backend.runtime_hash(NATIVE_SRC))])

    def test_workload_ir_and_generated_rust_match_published_identity(self):
        # candidates.primordial.workloads.<family>.{source_sha256,entry_path,closure_hash,ir_sha256,
        # generated_source_sha256}: the frontend (parser, checker, IR encoder) and the emitter in
        # native_backend.py are rerun on benchmarks/workloads/<family>.prm; no Cargo involved.
        rows = []
        for family, entry in sorted(self.prim['workloads'].items()):
            current = regenerate(family, entry)
            for key, value in current.items():
                rows.append(('candidates.primordial.workloads.%s.%s' % (family, key), entry.get(key), value))
        self.check('language/benchmarks/workloads/*.prm, language/primordial/native_backend.py (Emitter), '
                   'language/primordial/general*.py (frontend and IR)', rows)

    def test_release_profile_matches_published_receipt(self):
        # candidates.primordial.workloads.<family>.receipts.<timed_root>.{release_profile,rustflags_channel}
        # are the build settings native_backend.py hands to Cargo; a profile edit changes every binary.
        rows = []
        for family, entry in sorted(self.prim['workloads'].items()):
            receipt = entry['receipts'][entry['timed_root']]
            prefix = 'candidates.primordial.workloads.%s.receipts.%s.' % (family, entry['timed_root'])
            rows.append((prefix + 'release_profile', receipt.get('release_profile'), dict(native_backend.RELEASE_PROFILE)))
            rows.append((prefix + 'rustflags_channel', receipt.get('rustflags_channel'), native_backend.RUSTFLAGS_CHANNEL))
        self.check('language/primordial/native_backend.py (RELEASE_PROFILE, RUSTFLAGS_CHANNEL)', rows)

    def test_native_backend_module_matches_published_identity(self):
        # candidates.primordial.native_backend_sha256 == sha256(primordial/native_backend.py), recorded by
        # run.py since 2026-10-31. It covers what the checks above cannot regenerate: the staging manifest,
        # Cargo arguments and the remap table. A report published before that date lacks the key.
        recorded = self.prim.get('native_backend_sha256')
        if recorded is None:
            self.skipTest('report predates candidates.primordial.native_backend_sha256; the next republish '
                          'records it (run.py compile_primordial). Until then the module hash is unguarded.')
        self.check('language/primordial/native_backend.py',
                   [('candidates.primordial.native_backend_sha256', recorded, sha256_file(BACKEND))])

    def test_rust_baselines_match_published_identity(self):
        # candidates.rust.{cargo_toml_sha256,cargo_lock_sha256,source_sha256[<path>]} over benchmarks/baseline/.
        rows = [('candidates.rust.cargo_toml_sha256', self.rust['cargo_toml_sha256'], sha256_file(BASELINE / 'Cargo.toml')),
                ('candidates.rust.cargo_lock_sha256', self.rust['cargo_lock_sha256'], sha256_file(BASELINE / 'Cargo.lock'))]
        current = {str(p.relative_to(BASELINE)): sha256_file(p) for p in sorted(BASELINE.glob('src/**/*.rs'))}
        rows.append(('candidates.rust.source_sha256 (file set)', sorted(self.rust['source_sha256']), sorted(current)))
        for rel, digest in sorted(self.rust['source_sha256'].items()):
            rows.append(('candidates.rust.source_sha256[%s]' % rel, digest, current.get(rel)))
        self.check('language/benchmarks/baseline/{Cargo.toml,Cargo.lock,src/**/*.rs}', rows)

    def test_published_run_agreed_across_roots(self):
        # A report whose own identity check disagreed must never be the published one.
        self.assertTrue(self.prim['identity_agrees'], self.prim.get('identity_note'))
        for family, entry in sorted(self.prim['workloads'].items()):
            self.assertTrue(entry['identity_agrees'], family)
            self.assertEqual(set(entry['binary_sha256_by_root'].values()), {entry['binary_sha256']}, family)

    def test_report_markdown_is_from_the_same_run(self):
        # report.md is a rendering of report.json: it must carry the same runtime hash and binary hashes.
        text = REPORT_MD.read_text(encoding='utf-8')
        missing = [name for name, digest in
                   [('runtime_sources_sha256', self.prim['runtime_sources_sha256'])]
                   + [('%s.binary_sha256' % f, e['binary_sha256']) for f, e in sorted(self.prim['workloads'].items())]
                   if digest not in text]
        self.assertEqual(missing, [], 'benchmarks/report.md does not match report.json (%s); publish both from '
                                      'one run: %s' % (', '.join(missing), REPUBLISH))


if __name__ == '__main__':
    unittest.main()
