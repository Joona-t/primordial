"""Validator recomputation of every published statistic from the raw samples in report.json.

Two checks: (1) exact reproduction of report.py's arithmetic from the samples using a
re-implementation written here (nearest-rank percentiles, sample variance, paired
bootstrap by index with random.Random(26026).randrange); (2) an independent bootstrap
(different RNG seed and resampling code path) to see the intervals are not an artifact
of one seed. Also checks protocol structure: 20 measured + 3 warm-up per candidate per
timed valid case, strict alternation of order between pairs, all runs ok, no timeouts,
exit codes, RSS budget flags, samples.jsonl line count and agreement with report.json.
"""
import json, math, random, statistics, sys
from pathlib import Path
LANG = Path('~/Documents/primordial/language')
rep = json.load(open(LANG / 'benchmarks' / 'report.json'))
lines = [json.loads(l) for l in open(LANG / 'reports' / 'benchmarks_r1' / 'run-1' / 'samples.jsonl')]
print('samples.jsonl lines:', len(lines))
from collections import Counter
print('by tag kind:', Counter(('verify' if l['tag']=='verify' else l['tag'][0]) for l in lines))
print('by who:', Counter(l['who'] for l in lines))
print('not ok in samples.jsonl:', [(l['case'], l['who'], l['tag'], l['reason']) for l in lines if not l['ok']])
print('timed_out:', sum(l['timed_out'] for l in lines), 'over_rss:', sum(l['over_rss_budget'] for l in lines))
print('exit codes:', Counter(l['exit'] for l in lines))

def pct(s, p):
    s = sorted(s); k = max(1, math.ceil(p/100*len(s))); return s[min(k, len(s))-1]

def boot_same(c, b, seed=26026, n=1000):
    rng = random.Random(seed); out = []
    for _ in range(n):
        tc = tb = 0.0
        for _ in range(len(c)):
            i = rng.randrange(len(c)); tc += c[i]; tb += b[i]
        out.append(tc/tb)
    out.sort(); return pct(out, 2.5), pct(out, 97.5)

def boot_indep(c, b, seed=99, n=4000):
    rng = random.Random(seed); out = []
    idx = list(range(len(c)))
    for _ in range(n):
        pick = rng.choices(idx, k=len(c))
        out.append(statistics.fmean(c[i] for i in pick)/statistics.fmean(b[i] for i in pick))
    out.sort(); return pct(out, 2.5), pct(out, 97.5)

problems = []
compute, durable = [], []
for case in rep['cases']:
    t = case.get('timing')
    if not t: 
        if case['timed'] and case['valid']: problems.append(('no timing for valid timed case', case['id']))
        continue
    for who in ('primordial', 'rust'):
        s = t[who]['samples']; w = t[who]['warmup_samples']
        if len(s) != 20 or len(w) != 3: problems.append(('sample count', case['id'], who, len(s), len(w)))
        if not all(x['ok'] for x in s + w): problems.append(('not ok sample', case['id'], who))
        if any(x['timed_out'] for x in s + w): problems.append(('timeout', case['id'], who))
        if any(x['exit'] != 0 for x in s + w): problems.append(('nonzero exit', case['id'], who))
        for metric in ('cpu', 'wall', 'rss'):
            v = [x[metric] for x in s]
            summ = t[who][metric]
            mine = {'n': len(v), 'mean': sum(v)/len(v), 'variance': statistics.variance(v), 'p50': pct(v, 50), 'p95': pct(v, 95), 'min': min(v), 'max': max(v)}
            for k, val in mine.items():
                if not math.isclose(val, summ[k], rel_tol=1e-9, abs_tol=1e-12): problems.append(('summary mismatch', case['id'], who, metric, k, val, summ[k]))
    # alternation check
    pairs = {}
    for who in ('primordial', 'rust'):
        for x in t[who]['samples'] + t[who]['warmup_samples']:
            pairs.setdefault(x['pair'], {})[who] = x['order']
    for p, o in pairs.items():
        exp = {'primordial': 0, 'rust': 1} if p % 2 == 0 else {'primordial': 1, 'rust': 0}
        if o != exp: problems.append(('alternation', case['id'], p, o))
    if sorted(pairs) != list(range(23)): problems.append(('pair indices', case['id'], sorted(pairs)))
    # samples.jsonl agreement
    for who in ('primordial', 'rust'):
        js = [l for l in lines if l['case'] == case['id'] and l['who'] == who and l['tag'].startswith('m')]
        rj = t[who]['samples']
        if [round(x['cpu'], 9) for x in js] != [round(x['cpu'], 9) for x in rj]: problems.append(('jsonl/report cpu mismatch', case['id'], who))
    c = [x['cpu'] for x in t['primordial']['samples']]; b = [x['cpu'] for x in t['rust']['samples']]
    for metric in ('cpu', 'wall', 'rss'):
        cc = [x[metric] for x in t['primordial']['samples']]; bb = [x[metric] for x in t['rust']['samples']]
        r = t['ratio'][metric]
        point = (sum(cc)/20)/(sum(bb)/20)
        lo, hi = boot_same(cc, bb)
        if not (math.isclose(point, r['point'], rel_tol=1e-9) and math.isclose(lo, r['low'], rel_tol=1e-9) and math.isclose(hi, r['high'], rel_tol=1e-9)):
            problems.append(('ratio/bootstrap not reproduced', case['id'], metric, (point, lo, hi), (r['point'], r['low'], r['high'])))
        cls = 'provisional meaningful difference' if ((lo > 1 or hi < 1) and abs(point-1) > 0.05) else 'inconclusive'
        if cls != r['classification']: problems.append(('classification', case['id'], metric, cls, r['classification']))
    lo2, hi2 = boot_indep(c, b)
    print('%-18s cpu ratio %.3f  report [%.3f, %.3f]  independent-boot(seed99,4000) [%.3f, %.3f]' % (case['id'], t['ratio']['cpu']['point'], t['ratio']['cpu']['low'], t['ratio']['cpu']['high'], lo2, hi2))
    if case['valid'] and case['timed'] and not case['startup']:
        (compute if case['family'] in ('ints', 'lists', 'text') else durable).append((case['id'], c, b))

def geo_same(pairs, seed=26026, n=1000):
    point = math.exp(sum(math.log(sum(c)/sum(b)) for _, c, b in pairs)/len(pairs))
    rng = random.Random(seed); means = []
    for _ in range(n):
        logs = 0.0
        for _, c, b in pairs:
            tc = tb = 0.0
            for _ in range(len(c)):
                i = rng.randrange(len(c)); tc += c[i]; tb += b[i]
            logs += math.log(tc/tb)
        means.append(math.exp(logs/len(pairs)))
    means.sort(); return point, pct(means, 2.5), pct(means, 97.5)

for name, pairs, key in (('compute', compute, 'compute_geomean_cpu_ratio'), ('durable', durable, 'durable_geomean_cpu_ratio')):
    point, lo, hi = geo_same(pairs)
    agg = rep['aggregates'][key]
    ok = math.isclose(point, agg['point'], rel_tol=1e-9) and math.isclose(lo, agg['low'], rel_tol=1e-9) and math.isclose(hi, agg['high'], rel_tol=1e-9)
    print('%s geomean mine %.4f [%.4f, %.4f] report %.4f [%.4f, %.4f] cases=%s reproduced=%s' % (name, point, lo, hi, agg['point'], agg['low'], agg['high'], agg['cases'], ok))
    if not ok: problems.append(('geomean', name))
    if set(agg['cases']) != {p[0] for p in pairs}: problems.append(('geomean case set', name, agg['cases']))
# failed cases must not appear in aggregates
for f in rep['failures']:
    for key in ('compute_geomean_cpu_ratio', 'durable_geomean_cpu_ratio'):
        if f['id'] in rep['aggregates'][key]['cases']: problems.append(('failed case aggregated', f['id']))
# wording
md = (LANG / 'benchmarks' / 'report.md').read_text()
for phrase in ('No parity claim is made', 'provisional and unratified', 'Failed cases (none hidden)', 'never aggregated'):
    if phrase not in md: problems.append(('wording missing', phrase))
print('cases valid:', sum(c['valid'] for c in rep['cases']), 'failed:', [f['id'] for f in rep['failures']])
print('PROBLEMS:', problems if problems else 'none')
