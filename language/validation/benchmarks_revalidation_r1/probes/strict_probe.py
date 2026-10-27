"""Validator probe (benchmarks_revalidation_r1): adversarial inputs to the repaired harness
functions `normalize`, `typed`, `strict_equal`, `golden_comparable` and `parse_timing`
(benchmarks/run.py, imported read-only). Earlier finding: `==` accepted true/42.0 for 1/42.
Usage: strict_probe.py <language dir>
"""
import importlib.util, json, math, sys
from pathlib import Path
LANG = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location('bench_run', LANG / 'benchmarks' / 'run.py')
run = importlib.util.module_from_spec(spec); spec.loader.exec_module(run)
G = lambda v: {'status': 'complete', 'value': v}
cases = [
    ('true vs 1', run.normalize(b'{"status":"complete","value":true}'), G(1), False),
    ('false vs 0', run.normalize(b'{"status":"complete","value":false}'), G(0), False),
    ('42.0 vs 42', run.normalize(b'{"status":"complete","value":42.0}'), G(42), False),
    ('4.2e1 vs 42', run.normalize(b'{"status":"complete","value":4.2e1}'), G(42), False),
    ('-0.0 vs 0', run.normalize(b'{"status":"complete","value":-0.0}'), G(0), False),
    ('-0 vs 0 (JSON -0 is int 0)', run.normalize(b'{"status":"complete","value":-0}'), G(0), True),
    ('"42" vs 42', run.normalize(b'{"status":"complete","value":"42"}'), G(42), False),
    ('null vs 0', run.normalize(b'{"status":"complete","value":null}'), G(0), False),
    ('[] vs {}', run.normalize(b'{"status":"complete","value":[]}'), G({}), False),
    ('big int exact', run.normalize(b'{"status":"complete","value":-192113392586885}'), G(-192113392586885), True),
    ('big int off by one', run.normalize(b'{"status":"complete","value":-192113392586884}'), G(-192113392586885), False),
    ('2^63 as float 9.223372036854776e18 vs int 2^63-1', run.normalize(b'{"status":"complete","value":9.223372036854776e18}'), G(2**63 - 1), False),
    ('nested kept 4.0', run.normalize(b'{"status":"complete","value":{"kept":4.0,"total":4}}'), G({'kept': 4, 'total': 4}), False),
    ('nested bool total', run.normalize(b'{"status":"complete","value":{"kept":4,"total":true}}'), G({'kept': 4, 'total': 1}), False),
    ('extra key', run.normalize(b'{"status":"complete","value":{"kept":4,"total":4,"x":0}}'), G({'kept': 4, 'total': 4}), False),
    ('missing key', run.normalize(b'{"status":"complete","value":{"kept":4}}'), G({'kept': 4, 'total': 4}), False),
    ('$type stripped (primordial record)', run.normalize(b'{"status":"complete","value":{"$type":"lists::Reduction","fields":{"kept":4,"total":4}}}'), G({'kept': 4, 'total': 4}), True),
    ('list [1,2.0] vs [1,2]', run.normalize(b'{"status":"complete","value":[1,2.0]}'), G([1, 2]), False),
    ('list [1,true] vs [1,1]', run.normalize(b'{"status":"complete","value":[1,true]}'), G([1, 1]), False),
    ('durable ids list exact', run.normalize(b'{"status":"complete","result":{"tag":"Ok","values":[[{"$opaque":"Artifact<Text>","id":"sha256:aa"}]]}}'), G(['sha256:aa']), True),
    ('durable Err vs Ok', run.normalize(b'{"status":"complete","result":{"tag":"Err","values":["x"]}}'), G(['sha256:aa']), False),
    ('error code vs complete', run.normalize(b'{"status":"error","diagnostic":{"code":"E_OVERFLOW"}}'), G(0), False),
    ('error code match', run.normalize(b'{"status":"error","diagnostic":{"code":"E_OVERFLOW"}}'), {'status': 'error', 'code': 'E_OVERFLOW'}, True),
    ('error code mismatch', run.normalize(b'{"status":"error","diagnostic":{"code":"E_LIMIT"}}'), {'status': 'error', 'code': 'E_OVERFLOW'}, False),
    ('status complete but exit mismatch handled elsewhere (same value)', run.normalize(b'{"status":"complete","value":7}'), G(7), True),
    ('text summary first_match "" vs null', run.normalize(b'{"status":"complete","value":{"records":1,"tokens":1,"scalars":1,"matches":0,"first_match":null,"longest":1}}'),
     G({'records': 1, 'tokens': 1, 'scalars': 1, 'matches': 0, 'first_match': '', 'longest': 1}), False),
    ('NaN float vs int', run.normalize(b'{"status":"complete","value":NaN}'), G(0), False),
    ('Infinity vs int', run.normalize(b'{"status":"complete","value":Infinity}'), G(0), False),
    ('leading junk line then good JSON (last line wins)', run.normalize(b'garbage\n{"status":"complete","value":7}'), G(7), True),
    ('timing line on stdout last (must not pass)', run.normalize(b'{"status":"complete","value":7}\n{"timing":{"schema":"primordial-timing-1"}}'), G(7), False),
]
problems = []
for name, observed, expected, want in cases:
    got = run.strict_equal(observed, expected)
    flag = 'ok' if got == want else 'UNEXPECTED'
    if got != want:
        problems.append(name)
    print('%-60s strict_equal=%-5s expected=%-5s %s   (python == says %s)' % (name, got, want, flag, observed == expected))
print()
print('## parse_timing adversarial')
pt = run.parse_timing
tests = [
    ('two timing lines (last wins?)', b'{"timing":{"schema":"primordial-timing-1","startup_cpu_seconds":1,"kernel_cpu_seconds":1,"kernel_wall_seconds":1}}\n{"timing":{"schema":"primordial-timing-1","startup_cpu_seconds":2,"kernel_cpu_seconds":2,"kernel_wall_seconds":2}}\n'),
    ('negative kernel', b'{"timing":{"schema":"primordial-timing-1","startup_cpu_seconds":0.1,"kernel_cpu_seconds":-5,"kernel_wall_seconds":1}}\n'),
    ('NaN literal', b'{"timing":{"schema":"primordial-timing-1","startup_cpu_seconds":NaN,"kernel_cpu_seconds":NaN,"kernel_wall_seconds":NaN}}\n'),
    ('Infinity literal', b'{"timing":{"schema":"primordial-timing-1","startup_cpu_seconds":0,"kernel_cpu_seconds":Infinity,"kernel_wall_seconds":0}}\n'),
    ('null (engine clock failure)', b'{"timing":{"schema":"primordial-timing-1","startup_cpu_seconds":null,"kernel_cpu_seconds":null,"kernel_wall_seconds":null}}\n'),
    ('missing keys', b'{"timing":{"schema":"primordial-timing-1"}}\n'),
    ('leading space', b' {"timing":{"schema":"primordial-timing-1","startup_cpu_seconds":1,"kernel_cpu_seconds":1,"kernel_wall_seconds":1}}\n'),
    ('schema 2', b'{"timing":{"schema":"primordial-timing-2","startup_cpu_seconds":1,"kernel_cpu_seconds":1,"kernel_wall_seconds":1}}\n'),
    ('timing not a dict', b'{"timing":[1,2,3]}\n'),
    ('invalid utf-8 then line', b'\xff\xfe\n{"timing":{"schema":"primordial-timing-1","startup_cpu_seconds":1,"kernel_cpu_seconds":1,"kernel_wall_seconds":1}}\n'),
]
for name, raw in tests:
    try:
        t, rest = pt(raw)
        print('%-32s ->' % name, t, '| rest=%r' % rest[:40])
    except Exception as e:
        print('%-32s -> EXCEPTION %r' % (name, e))
        problems.append('parse_timing raised on ' + name)
print()
print('## summarize/percentile with NaN (would a NaN timing field poison a summary silently?)')
import importlib
spec2 = importlib.util.spec_from_file_location('bench_report', LANG / 'benchmarks' / 'report.py')
rep = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(rep)
s = rep.summarize([0.1, float('nan'), 0.3])
print('summarize([0.1, nan, 0.3]) ->', s)
print('paired_bootstrap with nan ->', rep.paired_bootstrap([1.0, float('nan')], [1.0, 1.0]))
print()
print('PROBLEMS:', problems if problems else 'none')
