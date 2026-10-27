"""Validator recomputation (benchmarks_revalidation_r1) of every published statistic in a
schema-2 report.json produced by the repaired harness, from its raw samples, plus a
distribution comparison with run-1 (reports/benchmarks_r1/run-1/report.json).

Checks: 20 measured + 3 warm-up per candidate per timed valid case; strict alternation;
all runs ok; no timeouts; exit codes; summaries (cpu, wall, rss, kernel_cpu, kernel_wall,
startup_cpu_inproc, derived_kernel_cpu) reproduced to 1e-9; paired bootstrap intervals
(seed 26026, by-index resampling) reproduced for cpu/wall/rss/kernel_cpu/kernel_wall;
classification; all four geometric means; failed cases absent from aggregates; kernel
figures consistent with the wait4 figures (startup+kernel <= cpu, kernel_wall <= wall);
every measured run carries a timing line; wording. Then: per case, my p50s against run-1's
and whether the CPU-ratio intervals overlap.
Usage: recompute_stats2.py <report.json> <samples.jsonl> <report.md> <run1 report.json>
"""
import json, math, random, statistics, sys
from collections import Counter
rep = json.load(open(sys.argv[1]))
lines = [json.loads(l) for l in open(sys.argv[2])]
md = open(sys.argv[3]).read()
run1 = json.load(open(sys.argv[4]))
print('schema:', rep['schema'], 'mode:', rep['mode'], 'seed:', rep['seed'], 'pairs/warmups:', rep['configuration']['pairs'], rep['configuration']['warmups'])
print('samples.jsonl lines:', len(lines))
print('by tag kind:', Counter(('verify' if l['tag'] == 'verify' else l['tag'][0]) for l in lines))
print('by who:', Counter(l['who'] for l in lines))
print('not ok in samples.jsonl:', [(l['case'], l['who'], l['tag'], l['reason'][:120]) for l in lines if not l['ok']])
print('timed_out:', sum(l['timed_out'] for l in lines), 'over_rss:', sum(l['over_rss_budget'] for l in lines))
print('exit codes:', Counter(l['exit'] for l in lines))
cand_ok = [l for l in lines if l['who'] in ('primordial', 'rust') and l['ok']]
print('ok candidate runs:', len(cand_ok), 'with timing line:', sum(1 for l in cand_ok if l['timing_measured']),
      'without:', sorted(Counter((l['case'], l['who']) for l in cand_ok if not l['timing_measured']).items()))
print('reference runs with a timing line:', sum(1 for l in lines if l['who'] == 'reference' and l['timing_measured']))


def pct(s, p):
    s = sorted(s); k = max(1, math.ceil(p / 100 * len(s))); return s[min(k, len(s)) - 1]


def boot_same(c, b, seed=26026, n=1000):
    rng = random.Random(seed); out = []
    for _ in range(n):
        tc = tb = 0.0
        for _ in range(len(c)):
            i = rng.randrange(len(c)); tc += c[i]; tb += b[i]
        out.append(tc / tb if tb > 0 else float('inf'))
    out.sort(); return pct(out, 2.5), pct(out, 97.5)


def boot_indep(c, b, seed=99, n=4000):
    rng = random.Random(seed); out = []
    idx = list(range(len(c)))
    for _ in range(n):
        pick = rng.choices(idx, k=len(c))
        out.append(statistics.fmean(c[i] for i in pick) / statistics.fmean(b[i] for i in pick))
    out.sort(); return pct(out, 2.5), pct(out, 97.5)


def close(a, b):
    if a is None or b is None:
        return a is None and b is None
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)


problems = []
compute, durable, kcompute, kdurable = [], [], [], []
run1_cases = {c['id']: c for c in run1['cases']}
startup_p50 = {}
for case in rep['cases']:
    if case.get('startup') and case.get('valid') and case.get('timing'):
        for who in ('primordial', 'rust'):
            startup_p50[(case['family'], who)] = pct([x['cpu'] for x in case['timing'][who]['samples']], 50)
rows = []
for case in rep['cases']:
    t = case.get('timing')
    if not t:
        if case['timed'] and case['valid']:
            problems.append(('no timing for valid timed case', case['id']))
        continue
    for who in ('primordial', 'rust'):
        s = t[who]['samples']; w = t[who]['warmup_samples']
        if len(s) != 20 or len(w) != 3:
            problems.append(('sample count', case['id'], who, len(s), len(w)))
        if not all(x['ok'] for x in s + w):
            problems.append(('not ok sample', case['id'], who))
        if any(x['timed_out'] for x in s + w):
            problems.append(('timeout', case['id'], who))
        if any(x['exit'] != 0 for x in s + w):
            problems.append(('nonzero exit', case['id'], who))
        if not all(x['timing_measured'] for x in s):
            problems.append(('measured run without timing line', case['id'], who, sum(1 for x in s if not x['timing_measured'])))
        for x in s:
            if x['timing_measured']:
                if x['startup_cpu_inproc'] + x['kernel_cpu'] > x['cpu'] + 1e-3:
                    problems.append(('inproc startup+kernel exceeds wait4 cpu', case['id'], who, x['tag'], x['startup_cpu_inproc'] + x['kernel_cpu'], x['cpu']))
                if x['kernel_wall'] > x['wall']:
                    problems.append(('kernel wall exceeds process wall', case['id'], who, x['tag']))
                if x['kernel_cpu'] < 0 or x['kernel_wall'] < 0 or x['startup_cpu_inproc'] < 0:
                    problems.append(('negative in-process figure', case['id'], who, x['tag']))
        for metric in ('cpu', 'wall', 'rss', 'cpu_user', 'cpu_sys', 'kernel_cpu', 'kernel_wall', 'startup_cpu_inproc'):
            v = [x[metric] for x in s if x.get(metric) is not None]
            summ = t[who][metric]
            if not v:
                if summ['n'] != 0:
                    problems.append(('summary n for empty metric', case['id'], who, metric))
                continue
            mine = {'n': len(v), 'mean': sum(v) / len(v), 'variance': statistics.variance(v) if len(v) > 1 else 0.0, 'p50': pct(v, 50), 'p95': pct(v, 95), 'min': min(v), 'max': max(v)}
            for k, val in mine.items():
                if not close(val, summ[k]):
                    problems.append(('summary mismatch', case['id'], who, metric, k, val, summ[k]))
            if metric in ('kernel_cpu', 'kernel_wall', 'startup_cpu_inproc'):
                if summ.get('unmeasured_runs') != sum(1 for x in s if x.get(metric) is None):
                    problems.append(('unmeasured_runs count', case['id'], who, metric))
                if 'measured in-process' not in summ.get('source', ''):
                    problems.append(('source label', case['id'], who, metric))
        # derived kernel cpu
        sp = startup_p50.get((case['family'], who))
        if sp is not None:
            d = [max(0.0, x['cpu'] - sp) for x in s]
            dk = t[who].get('derived_kernel_cpu')
            if not dk or not close(dk['p50'], pct(d, 50)) or not close(dk['mean'], sum(d) / len(d)) or 'derived' not in dk.get('derived_from', ''):
                problems.append(('derived kernel cpu', case['id'], who))
    pairs = {}
    for who in ('primordial', 'rust'):
        for x in t[who]['samples'] + t[who]['warmup_samples']:
            pairs.setdefault(x['pair'], {})[who] = x['order']
    for p, o in pairs.items():
        exp = {'primordial': 0, 'rust': 1} if p % 2 == 0 else {'primordial': 1, 'rust': 0}
        if o != exp:
            problems.append(('alternation', case['id'], p, o))
    if sorted(pairs) != list(range(23)):
        problems.append(('pair indices', case['id'], sorted(pairs)))
    for who in ('primordial', 'rust'):
        js = [l for l in lines if l['case'] == case['id'] and l['who'] == who and l['tag'].startswith('m')]
        rj = t[who]['samples']
        if [round(x['cpu'], 9) for x in js] != [round(x['cpu'], 9) for x in rj]:
            problems.append(('jsonl/report cpu mismatch', case['id'], who))
        if [x.get('kernel_cpu') for x in js] != [x.get('kernel_cpu') for x in rj]:
            problems.append(('jsonl/report kernel_cpu mismatch', case['id'], who))
    for metric in ('cpu', 'wall', 'rss', 'kernel_cpu', 'kernel_wall'):
        cc = [x.get(metric) for x in t['primordial']['samples']]; bb = [x.get(metric) for x in t['rust']['samples']]
        both = [(c, b) for c, b in zip(cc, bb) if c is not None and b is not None]
        cc = [c for c, _ in both]; bb = [b for _, b in both]
        r = t['ratio'][metric]
        if not cc:
            if r['point'] is not None or r['classification'] != 'unmeasurable':
                problems.append(('ratio for empty metric', case['id'], metric))
            continue
        point = (sum(cc) / len(cc)) / (sum(bb) / len(bb))
        lo, hi = boot_same(cc, bb)
        if not (close(point, r['point']) and close(lo, r['low']) and close(hi, r['high'])) or r['pairs'] != len(cc):
            problems.append(('ratio/bootstrap not reproduced', case['id'], metric, (point, lo, hi), (r['point'], r['low'], r['high'])))
        cls = 'provisional meaningful difference' if ((lo > 1 or hi < 1) and abs(point - 1) > 0.05) else 'inconclusive'
        if cls != r['classification']:
            problems.append(('classification', case['id'], metric, cls, r['classification']))
    c = [x['cpu'] for x in t['primordial']['samples']]; b = [x['cpu'] for x in t['rust']['samples']]
    kc = [x['kernel_cpu'] for x in t['primordial']['samples'] if x.get('kernel_cpu') is not None]
    kb = [x['kernel_cpu'] for x in t['rust']['samples'] if x.get('kernel_cpu') is not None]
    lo2, hi2 = boot_indep(c, b)
    r1 = run1_cases.get(case['id'], {}).get('timing', {})
    r1r = r1.get('ratio', {}).get('cpu', {}) if r1 else {}
    overlap = None
    if r1r:
        overlap = not (t['ratio']['cpu']['high'] < r1r['low'] or t['ratio']['cpu']['low'] > r1r['high'])
    rows.append((case['id'], t, r1, r1r, overlap))
    print('%-18s cpu ratio %.3f [%.3f, %.3f]  indep-boot(seed99,4000) [%.3f, %.3f]  kernel cpu ratio %s  kernel wall ratio %s  run-1 %s overlap=%s' % (
        case['id'], t['ratio']['cpu']['point'], t['ratio']['cpu']['low'], t['ratio']['cpu']['high'], lo2, hi2,
        ('%.3f [%.3f, %.3f] (k=%d)' % (t['ratio']['kernel_cpu']['point'], t['ratio']['kernel_cpu']['low'], t['ratio']['kernel_cpu']['high'], t['ratio']['kernel_cpu']['pairs'])) if t['ratio']['kernel_cpu']['point'] is not None else 'n/a',
        ('%.3f [%.3f, %.3f]' % (t['ratio']['kernel_wall']['point'], t['ratio']['kernel_wall']['low'], t['ratio']['kernel_wall']['high'])) if t['ratio']['kernel_wall']['point'] is not None else 'n/a',
        ('%.3f [%.3f, %.3f]' % (r1r['point'], r1r['low'], r1r['high'])) if r1r else 'n/a', overlap))
    if case['valid'] and case['timed'] and not case['startup']:
        (compute if case['family'] in ('ints', 'lists', 'text') else durable).append((case['id'], c, b))
        (kcompute if case['family'] in ('ints', 'lists', 'text') else kdurable).append((case['id'], kc, kb))


def geo_same(pairs, seed=26026, n=1000):
    usable = [(cid, c, b) for cid, c, b in pairs if c and b and sum(b) > 0 and sum(c) > 0]
    point = math.exp(sum(math.log(sum(c) / sum(b)) for _, c, b in usable) / len(usable))
    rng = random.Random(seed); means = []
    for _ in range(n):
        logs = 0.0
        for _, c, b in usable:
            tc = tb = 0.0
            for _ in range(len(c)):
                i = rng.randrange(len(c)); tc += c[i]; tb += b[i]
            logs += math.log(tc / tb)
        means.append(math.exp(logs / len(usable)))
    means.sort(); return point, pct(means, 2.5), pct(means, 97.5), [cid for cid, _, _ in usable]


for name, pairs, key in (('compute', compute, 'compute_geomean_cpu_ratio'), ('durable', durable, 'durable_geomean_cpu_ratio'),
                         ('compute kernel', kcompute, 'compute_geomean_kernel_cpu_ratio'), ('durable kernel', kdurable, 'durable_geomean_kernel_cpu_ratio')):
    agg = rep['aggregates'][key]
    if not pairs:
        print(name, 'no pairs; report:', agg['point']); continue
    point, lo, hi, cases = geo_same(pairs)
    ok = close(point, agg['point']) and close(lo, agg['low']) and close(hi, agg['high'])
    print('%s geomean mine %.4f [%.4f, %.4f] report %.4f [%.4f, %.4f] cases=%s reproduced=%s' % (name, point, lo, hi, agg['point'], agg['low'], agg['high'], agg['cases'], ok))
    if not ok:
        problems.append(('geomean', name))
    if agg['cases'] != cases:
        problems.append(('geomean case set', name, agg['cases'], cases))
for f in rep['failures']:
    for key in ('compute_geomean_cpu_ratio', 'durable_geomean_cpu_ratio', 'compute_geomean_kernel_cpu_ratio', 'durable_geomean_kernel_cpu_ratio'):
        if f['id'] in rep['aggregates'][key]['cases']:
            problems.append(('failed case aggregated', f['id']))
for phrase in ('No parity claim is made', 'provisional and unratified', 'Failed cases (none hidden)', 'never aggregated',
               'kernel CPU p50 (measured)', 'measured-kernel', 'labelled derived', 'measured inside each process'):
    if phrase not in md:
        problems.append(('wording missing', phrase))
if '/Users/' in md or '/Users/' in json.dumps(rep):
    problems.append(('home path leaked',))
print('cases valid:', sum(c['valid'] for c in rep['cases']), 'of', len(rep['cases']), 'failed:', [(f['id'], f['reasons']) for f in rep['failures']])
print('identity agrees:', rep['candidates']['primordial']['identity_agrees'], rep['candidates']['primordial']['identity_note'])
print()
print('## distributions vs run-1 (CPU p50 s; RSS p50 MiB; kernel = measured in-process)')
print('| case | cand | my CPU p50 / min-max | run-1 CPU p50 / min-max | my inside run-1 min-max | my kernel CPU p50 | my startup-inproc p50 | derived kernel p50 | kernel wall p50 | RSS p50 mine / run-1 |')
for cid, t, r1, r1r, overlap in rows:
    for who in ('primordial', 'rust'):
        s = t[who]['samples']; cpu = [x['cpu'] for x in s]
        r1s = [x['cpu'] for x in r1[who]['samples']] if r1 else []
        inside = sum(1 for x in cpu if r1s and min(r1s) <= x <= max(r1s)) / len(cpu) if r1s else None
        print('| %s | %s | %.5f / %.5f-%.5f | %s | %s | %s | %s | %s | %s | %.1f / %s |' % (
            cid, who, pct(cpu, 50), min(cpu), max(cpu),
            ('%.5f / %.5f-%.5f' % (pct(r1s, 50), min(r1s), max(r1s))) if r1s else 'n/a',
            ('%d %%' % round(100 * inside)) if inside is not None else 'n/a',
            '%.5f' % t[who]['kernel_cpu']['p50'] if t[who]['kernel_cpu']['p50'] is not None else 'n/a',
            '%.5f' % t[who]['startup_cpu_inproc']['p50'] if t[who]['startup_cpu_inproc']['p50'] is not None else 'n/a',
            '%.5f' % t[who]['derived_kernel_cpu']['p50'] if t[who].get('derived_kernel_cpu') else 'n/a',
            '%.5f' % t[who]['kernel_wall']['p50'] if t[who]['kernel_wall']['p50'] is not None else 'n/a',
            pct([x['rss'] for x in s], 50) / 1048576, ('%.1f' % (pct([x['rss'] for x in r1[who]['samples']], 50) / 1048576)) if r1 else 'n/a'))
print()
print('PROBLEMS:', problems if problems else 'none')
