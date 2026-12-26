# SPDX-License-Identifier: AGPL-3.0-or-later
"""Harness correctness for VAL-C-BENCH at tiny sizes: goldens, input determinism,
output normalization, type-strict golden comparison, in-process timing capture,
process measurement, baseline source discipline and report schema. No Cargo, no
native compilation, no timing claims. The measured protocol runs are separate
evidence (reports/benchmarks_r1/, reports/benchmarks_repair_1/)."""
import importlib.util
import json
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

LANGUAGE = Path(__file__).resolve().parents[1]
BENCH = LANGUAGE / 'benchmarks'


def load(name):
    spec = importlib.util.spec_from_file_location('primordial_bench_' + name, BENCH / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


goldens = load('goldens')
report = load('report')
harness = load('run')

I64_MAX, I64_MIN = goldens.I64_MAX, goldens.I64_MIN
# Independently computed with the reference runtime on 2026-10-27 (two-event chain).
REFERENCE_IDS = ['sha256:bff05ed4cfeac9580d47bb23f0568ad93b0826c2d3826815fce6013c20199dee',
                 'sha256:ce8ff6d79fee0db825921c8713600e8b0a2a5e9eb3b25be61cdbe1428f038580']


class InputTests(unittest.TestCase):
    def test_generation_is_deterministic_and_seeded(self):
        first = goldens.catalog('tiny')
        second = goldens.catalog('tiny')
        self.assertEqual([c['input_bytes'] for c in first], [c['input_bytes'] for c in second])
        self.assertEqual([c['input_sha256'] for c in first], [c['input_sha256'] for c in second])
        for case in first:
            self.assertEqual(hashlib.sha256(case['input_bytes']).hexdigest(), case['input_sha256'])
        self.assertEqual(goldens.SEED, 26026)
        self.assertNotEqual(goldens.generate_ints(8), goldens.generate_ints(8, 'lists'))

    def test_catalog_covers_protocol_families_and_edge_cases(self):
        cases = goldens.catalog('tiny')
        ids = {c['id'] for c in cases}
        for family in goldens.FAMILIES:
            self.assertTrue(any(c['family'] == family and c['timed'] and not c['startup'] for c in cases))
            self.assertIn(family + '-startup', ids)
            self.assertIn(family + '-empty', ids)
        for required in ('ints-negative', 'ints-overflow-max', 'ints-overflow-min', 'lists-overflow-map',
                         'text-whitespace', 'text-unicode', 'durable-unicode'):
            self.assertIn(required, ids)
        self.assertEqual(len(ids), len(cases))
        self.assertEqual(goldens.PROTOCOL_SIZES['ints'], (1000, 10000, 100000))
        self.assertEqual(goldens.PROTOCOL_SIZES['durable'], (10, 100, 1000))

    def test_timed_integer_inputs_cannot_overflow(self):
        values = goldens.generate_ints(32)
        self.assertTrue(all(abs(v) <= 2 ** 40 for v in values))
        self.assertEqual(goldens.golden_ints(values)['status'], 'complete')

    def test_text_inputs_contain_unicode_and_separators(self):
        data = goldens.generate_text(16)
        joined = ''.join(data['texts'])
        self.assertTrue(any(ord(ch) > 0xFFFF for ch in joined))
        self.assertTrue(any(sep in joined for sep in ('\t', '\n', '\r\n')))
        self.assertEqual(data['query'], '🜂')


class GoldenTests(unittest.TestCase):
    def test_checked_integer_fold(self):
        self.assertEqual(goldens.golden_ints([]), {'status': 'complete', 'value': 0})
        self.assertEqual(goldens.golden_ints([-5, -1, -3]), {'status': 'complete', 'value': -9})
        self.assertEqual(goldens.golden_ints([I64_MAX, 1]), {'status': 'error', 'code': 'E_OVERFLOW'})
        self.assertEqual(goldens.golden_ints([I64_MIN, -1]), {'status': 'error', 'code': 'E_OVERFLOW'})
        self.assertEqual(goldens.golden_ints([I64_MAX - 1, 1, -1, I64_MIN + 1])['value'], -1)

    def test_filter_map_reduce(self):
        self.assertEqual(goldens.golden_lists([1, 2, 3, -4, 5, 6]), {'status': 'complete', 'value': {'kept': 4, 'total': 4}})
        self.assertEqual(goldens.golden_lists([-3, -6, 0]), {'status': 'complete', 'value': {'kept': 0, 'total': 0}})
        self.assertEqual(goldens.golden_lists([I64_MAX]), {'status': 'error', 'code': 'E_OVERFLOW'})
        self.assertEqual(goldens.golden_lists([2 ** 62, 2 ** 62, 2 ** 62]), {'status': 'error', 'code': 'E_OVERFLOW'})

    def test_tokenizer_and_summary(self):
        self.assertEqual(goldens.tokens('a\tb\n\nc  d\x0b e\x0cf'), ['a', 'b', 'c', 'd', 'e', 'f'])
        self.assertEqual(goldens.tokens('  '), [])
        self.assertEqual(len('🜂é'), 2)
        summary = goldens.golden_text(['r1', 'r2', 'r3'], ['forge, forgery', 'x forge', ''], 'forge')['value']
        self.assertEqual(summary, {'records': 3, 'tokens': 4, 'scalars': 21, 'matches': 1, 'first_match': 'r2', 'longest': 2})

    def test_canonical_escaping_matches_json_dumps(self):
        text = 'q"b\\s\x7fé\U0001F702\n\t\x01'
        value = {'text': text, 'sources': []}
        self.assertEqual(goldens.canonical(value), json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True))
        self.assertIn('\\ud83d\\udf02', goldens.canonical(value))
        self.assertIn('\\u007f', goldens.canonical(value))

    def test_durable_chain_ids_match_reference_runtime(self):
        golden = goldens.golden_durable(['one two three', 'four 🜂 five'])
        self.assertEqual(golden['value'], REFERENCE_IDS)
        self.assertEqual(golden['store'], {'artifacts': 4, 'events': 10, 'intents': 2, 'outbox_texts': ['one two three', 'four 🜂 five']})
        long = 'x' * 300
        prefix_golden = goldens.golden_durable([long])
        self.assertEqual(prefix_golden['store']['outbox_texts'], ['x' * 240])


class NormalizationTests(unittest.TestCase):
    def test_primordial_and_rust_envelopes_normalize_alike(self):
        prim = b'{"status":"complete","value":{"$type":"lists::Reduction","fields":{"kept":4,"total":4}}}'
        rust = b'{"baseline":"rust-baseline-1","status":"complete","value":{"kept":4,"total":4}}'
        self.assertEqual(harness.normalize(prim), harness.normalize(rust))
        prim_durable = (b'{"result":{"$type":"Outcome<List<Artifact<Text>>>","tag":"Ok","values":[[{"$opaque":"Artifact<Text>",'
                        b'"id":"sha256:aa"}]]},"run_id":"r","status":"complete"}')
        rust_durable = b'{"status":"complete","value":{"tag":"Ok","values":[["sha256:aa"]]}}'
        self.assertEqual(harness.normalize(prim_durable), {'status': 'complete', 'value': ['sha256:aa']})
        self.assertEqual(harness.normalize(prim_durable), harness.normalize(rust_durable))
        error = b'{"status":"error","diagnostic":{"code":"E_OVERFLOW","message":"x"}}'
        self.assertEqual(harness.normalize(error), {'status': 'error', 'code': 'E_OVERFLOW'})
        self.assertEqual(harness.normalize(b'')['code'], 'E_NO_OUTPUT')
        self.assertEqual(harness.normalize(b'not json')['code'], 'E_UNPARSEABLE_OUTPUT')

    def test_strict_comparison_rejects_bool_and_float_for_int(self):
        # Python == treats True as 1 and 42.0 as 42 (bench_scrutiny_r1 finding 5); the harness must not.
        self.assertEqual(harness.normalize(b'{"status":"complete","value":true}'), {'status': 'complete', 'value': True})
        self.assertTrue(harness.normalize(b'{"status":"complete","value":true}') == {'status': 'complete', 'value': 1})
        self.assertFalse(harness.strict_equal(harness.normalize(b'{"status":"complete","value":true}'), {'status': 'complete', 'value': 1}))
        self.assertFalse(harness.strict_equal(harness.normalize(b'{"status":"complete","value":42.0}'), {'status': 'complete', 'value': 42}))
        self.assertFalse(harness.strict_equal({'kept': 4.0, 'total': True}, {'kept': 4, 'total': 1}))
        self.assertFalse(harness.strict_equal([1, 2.0], [1, 2]))
        self.assertFalse(harness.strict_equal({'status': 'complete', 'value': '1'}, {'status': 'complete', 'value': 1}))
        self.assertTrue(harness.strict_equal(harness.normalize(b'{"status":"complete","value":42}'), {'status': 'complete', 'value': 42}))
        self.assertTrue(harness.strict_equal({'a': [1, {'b': 'x'}], 'c': None}, {'c': None, 'a': [1, {'b': 'x'}]}))
        self.assertFalse(harness.strict_equal({'a': 1}, {'a': 1, 'b': 2}))
        golden = goldens.golden_durable(['a'])
        self.assertTrue(harness.strict_equal({'status': 'complete', 'value': golden['value']}, harness.golden_comparable({'golden': golden})))

    def test_parse_timing_line(self):
        line = (b'{"timing":{"schema":"primordial-timing-1","startup_cpu_seconds":0.0021,'
                b'"kernel_cpu_seconds":0.0070,"kernel_wall_seconds":0.0072}}\n')
        timing, rest = harness.parse_timing(line)
        self.assertEqual(timing, {'kernel_cpu': 0.0070, 'kernel_wall': 0.0072, 'startup_cpu': 0.0021})
        self.assertEqual(rest, '')
        timing, rest = harness.parse_timing(b'warning: something\n' + line + b'trailing\n')
        self.assertEqual(timing['kernel_cpu'], 0.0070)
        self.assertEqual(rest, 'warning: something\ntrailing')
        self.assertEqual(harness.parse_timing(b''), (None, ''))
        self.assertEqual(harness.parse_timing(b'{"timing":{"schema":"other","kernel_cpu_seconds":1}}\n')[0], None)
        self.assertEqual(harness.parse_timing(b'{"timing":not json\n')[0], None)
        timing, _ = harness.parse_timing(b'{"timing":{"schema":"primordial-timing-1","startup_cpu_seconds":null,'
                                         b'"kernel_cpu_seconds":true,"kernel_wall_seconds":"1"}}\n')
        self.assertEqual(timing, {'kernel_cpu': None, 'kernel_wall': None, 'startup_cpu': None})

    def test_parse_timing_rejects_negative_nan_and_infinite_fields(self):
        # benchmarks_revalidation_r1 finding 6: a non-finite or negative figure must never reach a summary.
        for bad in ('-0.001', '-1', 'NaN', 'Infinity', '-Infinity', '1e999'):
            line = ('{"timing":{"schema":"primordial-timing-1","startup_cpu_seconds":0.001,'
                    '"kernel_cpu_seconds":%s,"kernel_wall_seconds":0.002}}\n' % bad).encode()
            timing, rest = harness.parse_timing(line)
            self.assertEqual(timing, {'kernel_cpu': None, 'kernel_wall': 0.002, 'startup_cpu': 0.001}, bad)
            self.assertEqual(rest, '')
        timing, _ = harness.parse_timing(b'{"timing":{"schema":"primordial-timing-1","startup_cpu_seconds":0,'
                                         b'"kernel_cpu_seconds":0,"kernel_wall_seconds":0.0}}\n')
        self.assertEqual(timing, {'kernel_cpu': 0, 'kernel_wall': 0.0, 'startup_cpu': 0})

    def test_host_boundary_limitation_states_sixteen_mib(self):
        text = ' '.join(harness.STATIC_LIMITATIONS)
        self.assertIn('16 MiB', text)
        self.assertNotIn('above 1 MiB', text)
        self.assertIn('fresh Cargo target', harness.FRESH_TARGETS_LIMITATION)
        self.assertIn('share the Cargo target cache', harness.SHARED_CACHE_LIMITATION)

    def test_candidate_commands_request_timing_and_reference_does_not(self):
        h = harness.Harness.__new__(harness.Harness)
        h.rust_bins = {'ints': Path('/bin/rust-ints')}
        h.prim_bins = {'ints': Path('/bin/prim-ints')}
        h.locks = {'ints': Path('/tmp/out/locks/ints.lock')}
        h.out = Path('/tmp/out')
        h.python = sys.executable
        h.args = type('Args', (), {'fuel': '7'})()
        case = {'family': 'ints', 'input_file': '/tmp/in.json', 'size': 1}
        for who in (harness.CANDIDATE, harness.BASELINE):
            cmd, _ = h.command(case, who, None)
            self.assertIn('--timing', cmd)
            self.assertIn('--json', cmd)
        cmd, _ = h.command(case, harness.BASELINE, None)
        self.assertNotIn('--lock', cmd, 'the Rust baselines are not Primordial programs and take no lock')
        # Owner decision 2026-10-27: both Primordial engines mint a new durable identity only with --lock,
        # so the reference and the compiled candidate are handed the same workload lock.
        for who in (harness.REFERENCE, harness.CANDIDATE):
            cmd, _ = h.command(case, who, None)
            self.assertEqual(cmd[cmd.index('--lock') + 1], '/tmp/out/locks/ints.lock')
        self.assertNotIn('--timing', h.command(case, harness.REFERENCE, None)[0])

    def test_golden_comparable_forms(self):
        case = {'golden': {'status': 'error', 'code': 'E_OVERFLOW'}}
        self.assertEqual(harness.golden_comparable(case), {'status': 'error', 'code': 'E_OVERFLOW'})
        case = {'golden': goldens.golden_durable(['a'])}
        self.assertEqual(harness.golden_comparable(case)['value'], goldens.golden_durable(['a'])['value'])

    def test_store_check_detects_mismatch(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'store.sqlite'
            db = sqlite3.connect(path)
            db.executescript('CREATE TABLE artifacts(id TEXT, body TEXT); CREATE TABLE g_events(run TEXT); '
                             'CREATE TABLE g_intents(run TEXT); CREATE TABLE g_outbox(run TEXT, text TEXT);'
                             "INSERT INTO artifacts VALUES ('a','b'); INSERT INTO g_outbox VALUES ('r','hello');")
            db.commit()
            db.close()
            ok, _ = harness.check_store(path, {'artifacts': 1, 'events': 0, 'intents': 0, 'outbox_texts': ['hello']})
            self.assertTrue(ok)
            ok, reason = harness.check_store(path, {'artifacts': 2, 'events': 0, 'intents': 0, 'outbox_texts': ['hello']})
            self.assertFalse(ok)
            self.assertIn('differ', reason)
            ok, reason = harness.check_store(Path(temp) / 'missing.sqlite', {})
            self.assertFalse(ok)


class BaselineSourceTests(unittest.TestCase):
    """The protocol requires checked arithmetic in the baselines; release builds wrap
    silently on `+=` (bench_scrutiny_r1 finding 2). Source discipline is checked here
    because no input under the host boundary can overflow the text counters at run time."""
    BIN = BENCH / 'baseline' / 'src' / 'bin'

    def test_no_compound_or_wrapping_arithmetic_in_baselines(self):
        import re
        compound = re.compile(r'[-+*]=(?!=)')
        for source in sorted(self.BIN.glob('*.rs')) + [BENCH / 'baseline' / 'src' / 'common.rs']:
            text = source.read_text(encoding='utf-8')
            code = '\n'.join(line.split('//')[0] for line in text.splitlines())
            self.assertIsNone(compound.search(code), '%s uses a compound assignment operator' % source.name)
            for forbidden in ('wrapping_', 'unchecked_', 'saturating_', 'overflowing_'):
                self.assertNotIn(forbidden, code, '%s uses %s' % (source.name, forbidden))
            self.assertNotRegex(code, r'\bas i64\b', '%s casts a length with `as i64` instead of common::count' % source.name)
        text_rs = (self.BIN / 'text.rs').read_text(encoding='utf-8')
        self.assertEqual(text_rs.count('common::checked_add('), 4)
        for name in ('ints.rs', 'lists.rs'):
            self.assertIn('checked_', (self.BIN / name).read_text(encoding='utf-8'))
        toml = (BENCH / 'baseline' / 'Cargo.toml').read_text(encoding='utf-8')
        self.assertNotIn('overflow-checks = false', toml)

    def test_baseline_timing_is_opt_in_and_shared(self):
        common = (BENCH / 'baseline' / 'src' / 'common.rs').read_text(encoding='utf-8')
        self.assertIn('"--timing"', common)
        self.assertIn('CLOCK_PROCESS_CPUTIME_ID', common)
        self.assertIn('primordial-timing-1', common)
        for name in ('ints.rs', 'lists.rs', 'text.rs', 'durable.rs'):
            source = (self.BIN / name).read_text(encoding='utf-8')
            self.assertIn('common::timing_start(&options)', source, name)
            self.assertIn('common::timing_report(timing)', source, name)
        native = (LANGUAGE / 'primordial' / 'native_src' / 'src' / 'cli.rs').read_text(encoding='utf-8')
        self.assertIn('"--timing"', native)
        self.assertIn('primordial-timing-1', native)

    def test_baseline_argument_and_admission_discipline_match_the_product(self):
        # benchmarks_revalidation_r1 findings 5 and 7: duplicate options refused like the native CLI;
        # declared-effect admission before the store with the product's E_PERMISSION vocabulary.
        common = (BENCH / 'baseline' / 'src' / 'common.rs').read_text(encoding='utf-8')
        self.assertEqual(common.count('error("E_ARGUMENT", "Duplicate option")'), 2,
                         'both the flag and the valued-option branch refuse repeats')
        durable = (self.BIN / 'durable.rs').read_text(encoding='utf-8')
        self.assertIn('"Host has not granted: {}"', durable)
        self.assertIn('"Host did not grant {} on default"', durable)
        self.assertLess(durable.index('admit_declared(&grants);'), durable.index('Connection::open(store)'),
                        'declared-effect admission must precede the store open')
        for source in sorted(self.BIN.glob('*.rs')) + [BENCH / 'baseline' / 'src' / 'common.rs']:
            self.assertNotIn('E_CAPABILITY', source.read_text(encoding='utf-8'), source.name)


class MeasurementTests(unittest.TestCase):
    def test_measure_reports_cpu_wall_rss_and_exit(self):
        with tempfile.TemporaryDirectory() as temp:
            out, err = Path(temp) / 'out', Path(temp) / 'err'
            sample = harness.measure([sys.executable, '-c', 'import sys; print("hi"); sys.exit(3)'], temp, None, out, err, 30)
            self.assertEqual(sample['exit'], 3)
            self.assertFalse(sample['timed_out'])
            self.assertGreater(sample['wall'], 0)
            self.assertGreater(sample['rss'], 1024 * 1024)
            self.assertGreaterEqual(sample['cpu'], 0)
            self.assertEqual(out.read_text().strip(), 'hi')

    def test_measure_kills_on_timeout(self):
        with tempfile.TemporaryDirectory() as temp:
            out, err = Path(temp) / 'out', Path(temp) / 'err'
            sample = harness.measure([sys.executable, '-c', 'import time; time.sleep(30)'], temp, None, out, err, 1)
            self.assertTrue(sample['timed_out'])
            self.assertLess(sample['wall'], 10)
            self.assertNotEqual(sample['exit'], 0)


def synthetic_run():
    cases = []
    for case in goldens.catalog('tiny'):
        entry = {k: v for k, v in case.items() if k != 'input_bytes'}
        entry.update({'correctness': {'primordial': {'ok': True, 'reason': 'matches golden'}, 'rust': {'ok': True, 'reason': 'matches golden'}},
                      'valid': True, 'failure_reasons': [], 'input_path': 'inputs/%s.json' % case['id']})
        if case['timed']:
            scale = 0.001 if case['startup'] else 0.01 * (case['size'] or 1)

            def samples(factor):
                return [{'cpu_user': scale * factor * (1 + 0.01 * i), 'cpu_sys': 0.0005, 'cpu': scale * factor * (1 + 0.01 * i) + 0.0005,
                         'wall': scale * factor * 1.1, 'rss': 8 * 1048576 * factor, 'exit': 0, 'timed_out': False,
                         'kernel_cpu': None if i == 4 else scale * factor * 0.9, 'kernel_wall': None if i == 4 else scale * factor * 0.95,
                         'startup_cpu_inproc': None if i == 4 else 0.0008, 'timing_measured': i != 4,
                         'ok': True, 'reason': 'matches golden', 'over_rss_budget': False, 'pair': i, 'order': i % 2, 'measured': True}
                        for i in range(5)]
            entry['timing'] = {'primordial': {'samples': samples(3.0), 'warmup_samples': []},
                               'rust': {'samples': samples(1.0), 'warmup_samples': []}}
        cases.append(entry)
    cases[0]['valid'] = False
    cases[0]['failure_reasons'] = ['rust: output differs (synthetic)']
    cases[0]['correctness']['rust'] = {'ok': False, 'reason': 'output differs (synthetic)'}
    return {'mode': 'tiny', 'seed': goldens.SEED, 'configuration': {'pairs': 5, 'warmups': 1, 'timeout_seconds': 60, 'fuel': '1'},
            'host': {'description': 'synthetic'}, 'candidates': {'primordial': {'workloads': {}}, 'rust': {}}, 'limitations': ['synthetic'],
            'cases': cases}


class ReportTests(unittest.TestCase):
    def test_summary_statistics(self):
        summary = report.summarize([3, 1, 2, 10, 4])
        self.assertEqual(summary['p50'], 3)
        self.assertEqual(summary['p95'], 10)
        self.assertAlmostEqual(summary['mean'], 4.0)
        self.assertAlmostEqual(summary['variance'], 12.5)
        self.assertEqual(report.summarize([])['n'], 0)
        self.assertEqual(report.percentile([1, 2, 3, 4], 50), 2)
        self.assertEqual(report.percentile([1, 2, 3, 4], 95), 4)

    def test_paired_bootstrap_is_seeded_and_brackets_point(self):
        a = [2.0, 2.1, 1.9, 2.2, 2.0, 2.1]
        b = [1.0, 1.1, 0.9, 1.0, 1.0, 1.1]
        first = report.paired_bootstrap(a, b)
        second = report.paired_bootstrap(a, b)
        self.assertEqual(first, second)
        self.assertEqual(first['resamples'], 1000)
        self.assertEqual(first['seed'], 26026)
        self.assertLessEqual(first['low'], first['point'])
        self.assertLessEqual(first['point'], first['high'])
        self.assertEqual(report.classify(first), 'provisional meaningful difference')
        self.assertEqual(report.classify({'point': 1.02, 'low': 0.98, 'high': 1.05}), 'inconclusive')
        self.assertEqual(report.classify({'point': 1.03, 'low': 1.01, 'high': 1.05}), 'inconclusive')
        self.assertEqual(report.classify(report.paired_bootstrap([], [])), 'unmeasurable')

    def test_geometric_mean_excludes_nothing_silently(self):
        pairs = [('a', [2.0] * 4, [1.0] * 4), ('b', [8.0] * 4, [1.0] * 4)]
        geo = report.geometric_mean_bootstrap(pairs)
        self.assertAlmostEqual(geo['point'], 4.0)
        self.assertEqual(geo['cases'], ['a', 'b'])
        self.assertEqual(report.geometric_mean_bootstrap([])['point'], None)

    def test_report_schema_and_wording(self):
        built, text = report.build(synthetic_run())
        for key in ('schema', 'generated', 'claims', 'host', 'candidates', 'configuration', 'cases', 'aggregates', 'failures', 'limitations'):
            self.assertIn(key, built)
        self.assertEqual(built['schema'], report.SCHEMA)
        self.assertFalse(built['claims']['parity_claimed'])
        self.assertIn('unratified', built['claims']['roadmap_threshold']['status'])
        failed = built['cases'][0]
        self.assertFalse(failed['valid'])
        self.assertEqual(built['failures'][0]['id'], failed['id'])
        self.assertNotIn(failed['id'], built['aggregates']['compute_geomean_cpu_ratio']['cases'])
        self.assertIn(failed['id'], text)
        timed = next(c for c in built['cases'] if c['valid'] and c['timed'] and not c['startup'] and c['family'] == 'ints')
        for who in ('primordial', 'rust'):
            for metric in ('cpu', 'wall', 'rss'):
                self.assertEqual(timed['timing'][who][metric]['n'], 5)
            self.assertEqual(len(timed['timing'][who]['samples']), 5)
            # measured kernel: 4 of 5 synthetic runs reported a timing line; the 5th is counted, not dropped
            for metric in ('kernel_cpu', 'kernel_wall'):
                self.assertEqual(timed['timing'][who][metric]['n'], 4)
                self.assertEqual(timed['timing'][who][metric]['unmeasured_runs'], 1)
                self.assertIn('measured in-process', timed['timing'][who][metric]['source'])
            self.assertIn('derived', timed['timing'][who]['derived_kernel_cpu']['derived_from'])
        self.assertAlmostEqual(timed['timing']['ratio']['cpu']['point'], 3.0, delta=0.05)
        self.assertEqual(timed['timing']['ratio']['cpu']['classification'], 'provisional meaningful difference')
        self.assertEqual(timed['timing']['ratio']['kernel_cpu']['pairs'], 4)
        self.assertAlmostEqual(timed['timing']['ratio']['kernel_cpu']['point'], 3.0, delta=0.05)
        self.assertAlmostEqual(timed['timing']['ratio']['kernel_wall']['point'], 3.0, delta=0.05)
        geo = built['aggregates']['compute_geomean_cpu_ratio']
        self.assertAlmostEqual(geo['point'], 3.0, delta=0.05)
        self.assertTrue(all(not c.startswith('durable') for c in geo['cases']))
        self.assertTrue(built['aggregates']['durable_geomean_cpu_ratio']['cases'])
        kgeo = built['aggregates']['compute_geomean_kernel_cpu_ratio']
        self.assertAlmostEqual(kgeo['point'], 3.0, delta=0.05)
        self.assertEqual(kgeo['cases'], geo['cases'])
        self.assertTrue(built['aggregates']['durable_geomean_kernel_cpu_ratio']['cases'])
        for word in ('provisional', 'unratified', 'No parity claim', 'Failed cases (none hidden)', 'Limitations',
                     'kernel CPU p50 (measured)', 'measured-kernel', 'labelled derived', 'Gate verdict'):
            self.assertIn(word, text)

    def test_gate_reports_fail_honestly_and_pass_only_inside_the_provisional_bounds(self):
        # Owner, 2026-10-27: keep 1.25x, report FAIL honestly while the gap stands.
        built, text = report.build(synthetic_run())
        gate = built['gate']
        self.assertEqual(gate['status'], 'FAIL')
        self.assertEqual(gate['target'], 'VAL-C-BENCH')
        self.assertFalse(gate['parity_claimed'])
        self.assertIn('unratified', gate['threshold']['status'])
        self.assertEqual(gate['failed_cases'], [built['cases'][0]['id']])
        joined = ' '.join(gate['reasons'])
        self.assertIn(built['cases'][0]['id'], joined)
        self.assertIn('geometric-mean CPU ratio', joined)
        self.assertIn('per-case bound', joined)
        self.assertIn('**VAL-C-BENCH: FAIL.**', text)
        self.assertIn('1.25x', text)
        self.assertIn('No parity claim', text.split('## Gate verdict')[1])
        # Every case valid and every ratio at 1.0: PASS, scoped as a measurement verdict only.
        run = synthetic_run()
        run['cases'][0].update({'valid': True, 'failure_reasons': []})
        run['cases'][0]['correctness']['rust'] = {'ok': True, 'reason': 'matches golden'}
        for case in run['cases']:
            for who in ('primordial', 'rust'):
                for sample in case.get('timing', {}).get(who, {}).get('samples', []):
                    sample['cpu'] = 0.01
                    sample['kernel_cpu'] = 0.009 if sample['kernel_cpu'] is not None else None
        built, text = report.build(run)
        self.assertEqual(built['gate']['status'], 'PASS')
        self.assertEqual(built['gate']['reasons'], [])
        self.assertIn('not an acceptance', built['gate']['scope'])
        self.assertIn('**VAL-C-BENCH: PASS.**', text)
        # A clean run whose geometric mean sits above 1.25x still fails.
        for case in run['cases']:
            for sample in case.get('timing', {}).get('primordial', {}).get('samples', []):
                sample['cpu'] = 0.015
        built, _ = report.build(run)
        self.assertEqual(built['gate']['status'], 'FAIL')
        self.assertEqual(len(built['gate']['reasons']), 1)
        self.assertIn('above the provisional 1.25x', built['gate']['reasons'][0])

    def test_report_survives_missing_kernel_timing_entirely(self):
        run = synthetic_run()
        for case in run['cases']:
            for who in ('primordial', 'rust'):
                for sample in case.get('timing', {}).get(who, {}).get('samples', []):
                    sample.update({'kernel_cpu': None, 'kernel_wall': None, 'startup_cpu_inproc': None, 'timing_measured': False})
        built, text = report.build(run)
        timed = next(c for c in built['cases'] if c['valid'] and c['timed'] and not c['startup'])
        self.assertEqual(timed['timing']['primordial']['kernel_cpu']['n'], 0)
        self.assertEqual(timed['timing']['ratio']['kernel_cpu']['classification'], 'unmeasurable')
        self.assertIsNone(built['aggregates']['compute_geomean_kernel_cpu_ratio']['point'])
        self.assertAlmostEqual(built['aggregates']['compute_geomean_cpu_ratio']['point'], 3.0, delta=0.05)
        self.assertIn('n/a', text)
        json.dumps(built)

    def test_write_produces_files(self):
        with tempfile.TemporaryDirectory() as temp:
            built = report.write(synthetic_run(), Path(temp) / 'report.json', Path(temp) / 'report.md')
            reloaded = json.loads((Path(temp) / 'report.json').read_text(encoding='utf-8'))
            self.assertEqual(reloaded['schema'], built['schema'])
            self.assertTrue((Path(temp) / 'report.md').read_text(encoding='utf-8').startswith('# VAL-C-BENCH report'))


if __name__ == '__main__':
    unittest.main()
