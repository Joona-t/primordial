"""Validator's independent paired timing rerun (bench_scrutiny_r1, VAL-C-BENCH).

Written separately from benchmarks/run.py. For each named case: 3 warm-up pairs
then 20 measured pairs, alternating order each pair, a fresh process per run,
CPU (user+sys) and peak RSS from os.wait4, wall from perf_counter_ns, 60 s
watchdog. Every run's output is checked against run-1's goldens.json (which the
validator recomputed independently) with a STRICT comparison (ints must be ints,
not bools or floats). Durable runs get a fresh store; the verification run's
stores are kept for inspection. Compares the resulting distributions with the
samples recorded in run-1/report.json.
"""
import argparse, json, math, os, random, sqlite3, statistics, subprocess, sys, threading, time
from pathlib import Path

LANG = Path('~/Documents/primordial/language')
RUN1 = LANG / 'reports' / 'benchmarks_r1' / 'run-1'
SCRATCH = Path('/private/tmp/benchmarks_revalidation_r1')
PRIM = {f: SCRATCH / 'scratch' / 'bin' / 'root-a' / f for f in ('ints', 'lists', 'text', 'durable')}
RUST = {f: SCRATCH / 'scratch' / 'baseline-target' / 'release' / ('bench-' + f) for f in PRIM}
CAPS = LANG / 'benchmarks' / 'workloads' / 'capabilities.json'
FUEL = '1000000000000'


def measure(cmd, timeout=60):
    done = {'killed': False}
    with open(os.devnull, 'wb') as devnull:
        start = time.perf_counter_ns()
        proc = subprocess.Popen(cmd, stdin=devnull, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        def kill():
            done['killed'] = True
            try: proc.kill()
            except OSError: pass
        timer = threading.Timer(timeout, kill); timer.start()
        out, err = proc.communicate()  # reaps? no: communicate waits; so use wait4 after? communicate calls wait().
        timer.cancel()
    # communicate() already reaped the child, so rusage must come from RUSAGE_CHILDREN deltas; instead redo properly:
    raise RuntimeError('unused')


def measure4(cmd, out_path, timeout=60):
    """Fresh process; rusage of exactly this child via os.wait4."""
    state = {'killed': False}
    with open(out_path, 'wb') as out, open(os.devnull, 'rb') as devnull:
        start = time.perf_counter_ns()
        proc = subprocess.Popen(cmd, stdin=devnull, stdout=out, stderr=subprocess.STDOUT)
        def kill():
            state['killed'] = True
            try: proc.kill()
            except OSError: pass
        timer = threading.Timer(timeout, kill); timer.start()
        _, status, ru = os.wait4(proc.pid, 0)
        wall = (time.perf_counter_ns() - start) / 1e9
        timer.cancel()
    proc.returncode = os.waitstatus_to_exitcode(status)
    return {'cpu_user': ru.ru_utime, 'cpu_sys': ru.ru_stime, 'cpu': ru.ru_utime + ru.ru_stime, 'wall': wall,
            'rss': ru.ru_maxrss, 'exit': proc.returncode, 'killed': state['killed']}


def strict_equal(a, b):
    if type(a) is bool or type(b) is bool:
        return type(a) is type(b) and a == b
    if isinstance(a, int) and isinstance(b, int):
        return a == b
    if isinstance(a, (float,)) or isinstance(b, (float,)):
        return False
    if isinstance(a, str) or isinstance(b, str):
        return type(a) is type(b) and a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(strict_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(strict_equal(a[k], b[k]) for k in a)
    return a == b


def extract(out_bytes, family):
    text = out_bytes.decode('utf-8', 'replace').strip()
    try:
        obj = json.loads(text.splitlines()[-1])
    except Exception:
        return ('unparseable', text[:200])
    if obj.get('status') != 'complete':
        return ('error', (obj.get('diagnostic') or {}).get('code'))
    v = obj['result'] if 'result' in obj else obj.get('value')
    if family == 'lists' or family == 'text':
        if isinstance(v, dict) and 'fields' in v:
            v = v['fields']
        return ('complete', v)
    if family == 'durable':
        if isinstance(v, dict) and v.get('tag') == 'Ok':
            items = v['values'][0]
            return ('complete', [i['id'] if isinstance(i, dict) else i for i in items])
        return ('complete-err', v)
    return ('complete', v)


def check(out_bytes, family, golden):
    kind, v = extract(out_bytes, family)
    if golden['status'] == 'error':
        return kind == 'error' and v == golden['code'], '%s/%s' % (kind, v)
    return kind == 'complete' and strict_equal(v, golden['value']), kind


def inspect_store(path, golden_store, expected_ids):
    db = sqlite3.connect('file:%s?mode=ro' % path, uri=True)
    try:
        facts = {
            'artifacts': db.execute('select count(*) from artifacts').fetchone()[0],
            'events': db.execute('select count(*) from g_events').fetchone()[0],
            'intents': db.execute('select count(*) from g_intents').fetchone()[0],
            'outbox_texts': [r[0] for r in db.execute('select text from g_outbox order by rowid')],
        }
        ids = {r[0] for r in db.execute('select id from artifacts')}
        # independent integrity: every stored artifact id must equal sha256 of its canonical body
        import hashlib
        bad = 0
        for aid, body in db.execute('select id, body from artifacts'):
            if 'sha256:' + hashlib.sha256(body.encode('utf-8')).hexdigest() != aid:
                bad += 1
        ops = [r[0] for r in db.execute('select op from g_events order by rowid')]
        intent_bytes = db.execute('select coalesce(sum(length(identity)),0) from g_intents').fetchone()[0]
        run_identity_bytes = db.execute('select coalesce(sum(length(identity)),0) from g_runs').fetchone()[0]
        journal = db.execute('pragma journal_mode').fetchone()[0]
        provider = db.execute('select count(*) from g_provider_receipts').fetchone()[0]
        outbox_art = [r[0] for r in db.execute('select artifact from g_outbox order by rowid')]
    finally:
        db.close()
    return {'facts_equal_golden': facts == golden_store, 'derived_ids_in_store': set(expected_ids) <= ids,
            'outbox_artifacts_equal_expected': outbox_art == list(expected_ids),
            'artifact_hash_mismatches': bad, 'op_sequence_per_event_ok': ops == ['remember', 'derive', 'compact', 'recover', 'publish'] * (len(ops) // 5),
            'g_intents_identity_bytes': intent_bytes, 'g_runs_identity_bytes': run_identity_bytes,
            'provider_receipts': provider, 'journal_mode': journal, 'file_bytes': os.path.getsize(path)}


def pct(v, p):
    s = sorted(v); k = max(1, math.ceil(p / 100 * len(s))); return s[min(k, len(s)) - 1]


def boot_ratio(c, b, seed, n=1000):
    rng = random.Random(seed); out = []
    idx = range(len(c))
    for _ in range(n):
        pick = [rng.randrange(len(c)) for _ in idx]
        out.append(sum(c[i] for i in pick) / sum(b[i] for i in pick))
    out.sort()
    return pct(out, 2.5), pct(out, 97.5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cases', required=True)
    ap.add_argument('--pairs', type=int, default=20)
    ap.add_argument('--warmups', type=int, default=3)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    stores = SCRATCH / 'stores'; stores.mkdir(exist_ok=True)
    goldens = {c['id']: c for c in json.load(open(RUN1 / 'goldens.json'))}
    rep = {c['id']: c for c in json.load(open(RUN1 / 'report.json'))['cases']}
    summary = {}
    for cid in a.cases.split(','):
        g = goldens[cid]; fam = g['family']; size = g['size']
        inp = RUN1 / 'inputs' / (cid + '.json')
        samples = {'primordial': [], 'rust': []}; warm = {'primordial': [], 'rust': []}
        failures = []
        store_info = {}
        def cmd_for(who, tag):
            exe = PRIM[fam] if who == 'primordial' else RUST[fam]
            c = [str(exe), '--json', '--input-file', str(inp)]
            if who == 'primordial': c += ['--fuel', FUEL]
            st = None
            if fam == 'durable':
                st = stores / ('%s-%s-%s.sqlite' % (cid, who, tag))
                if st.exists(): st.unlink()
                c += ['--store', str(st), '--run-id', 'bench', '--capabilities', str(CAPS), '--max-calls', str(size + 1)]
            return c, st
        # verification run first (kept stores)
        for who in ('primordial', 'rust'):
            c, st = cmd_for(who, 'verify')
            op = out / ('%s-%s-verify.out' % (cid, who))
            s = measure4(c, op)
            ok, why = check(op.read_bytes(), fam, g['golden'])
            if not ok: failures.append((who, 'verify', why))
            if fam == 'durable' and st and st.exists():
                store_info[who] = inspect_store(st, g['golden']['store'], g['golden']['value'])
                store_info[who]['kept_store'] = str(st)
        total = a.warmups + a.pairs
        for pair in range(total):
            order = ('primordial', 'rust') if pair % 2 == 0 else ('rust', 'primordial')
            for who in order:
                tag = ('m%02d' if pair >= a.warmups else 'w%02d') % pair
                c, st = cmd_for(who, tag)
                op = out / ('tmp-%s.out' % who)
                s = measure4(c, op)
                ok, why = check(op.read_bytes(), fam, g['golden'])
                s.update({'ok': ok, 'pair': pair, 'measured': pair >= a.warmups, 'who': who, 'case': cid})
                if not ok: failures.append((who, tag, why))
                if st and st.exists(): st.unlink()
                (samples if pair >= a.warmups else warm)[who].append(s)
                with open(out / 'samples.jsonl', 'a') as h: h.write(json.dumps(s) + '\n')
        res = {'failures': failures, 'store': store_info, 'n_pairs': a.pairs, 'warmups': a.warmups}
        for who in ('primordial', 'rust'):
            cpu = [s['cpu'] for s in samples[who]]; wall = [s['wall'] for s in samples[who]]; rss = [s['rss'] for s in samples[who]]
            r1 = [s['cpu'] for s in rep[cid]['timing'][who]['samples']]
            res[who] = {'cpu_p50': pct(cpu, 50), 'cpu_p95': pct(cpu, 95), 'cpu_mean': statistics.mean(cpu), 'cpu_var': statistics.variance(cpu),
                        'cpu_min': min(cpu), 'cpu_max': max(cpu), 'wall_p50': pct(wall, 50), 'wall_p95': pct(wall, 95), 'rss_p50': pct(rss, 50), 'rss_max': max(rss),
                        'run1_cpu_p50': pct(r1, 50), 'run1_cpu_mean': statistics.mean(r1), 'run1_cpu_min': min(r1), 'run1_cpu_max': max(r1),
                        'mine_within_run1_minmax': sum(1 for x in cpu if min(r1) <= x <= max(r1)) / len(cpu),
                        'all_ok': all(s['ok'] for s in samples[who]), 'exit_codes': sorted(set(s['exit'] for s in samples[who])),
                        'any_killed': any(s['killed'] for s in samples[who]), 'rss_over_512MiB': any(s['rss'] > 512 * 1048576 for s in samples[who])}
        pc = [s['cpu'] for s in samples['primordial']]; rc = [s['cpu'] for s in samples['rust']]
        lo, hi = boot_ratio(pc, rc, seed=7)
        lo2, hi2 = boot_ratio(pc, rc, seed=26026)
        r1r = rep[cid]['timing']['ratio']['cpu']
        res['cpu_ratio'] = {'point': statistics.mean(pc) / statistics.mean(rc), 'boot95_seed7': [lo, hi], 'boot95_seed26026': [lo2, hi2],
                            'run1_point': r1r['point'], 'run1_interval': [r1r['low'], r1r['high']],
                            'intervals_overlap': not (hi < r1r['low'] or lo > r1r['high'])}
        pw = [s['wall'] for s in samples['primordial']]; rw = [s['wall'] for s in samples['rust']]
        res['wall_ratio_point'] = statistics.mean(pw) / statistics.mean(rw)
        summary[cid] = res
        print(json.dumps({cid: {k: res[k] for k in ('cpu_ratio', 'failures')}}, indent=None))
        sys.stdout.flush()
    json.dump(summary, open(out / 'summary.json', 'w'), indent=1, default=str)
    print('written', out / 'summary.json')


if __name__ == '__main__':
    main()
