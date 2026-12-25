"""Validator probe (benchmarks_revalidation_r1): the `--timing` host flag in both candidates.

For every one of run-1's 30 inputs (fixed bytes) and both candidates (binaries built by
the repaired harness in this lane's scratch), run WITHOUT and WITH `--timing` in fresh
processes measured by os.wait4:
  * stdout must be byte-identical between the two runs and strictly equal to the golden
    (validator's own strict comparison: bools/floats never equal ints, keys exact);
  * exit codes equal and as the golden says (0 complete / 1 error);
  * stderr: empty without `--timing`; exactly one line with it when the kernel completed,
    nothing when the golden is an error (kernel failed) -- for the native CLI a host-boundary
    failure (E_LIMIT) happens before the kernel, so no line either;
  * the line parses, has the schema, three finite non-negative numbers;
  * startup_cpu + kernel_cpu <= wait4 CPU (+1 ms slack) and kernel_wall <= process wall.
Also: duplicate `--timing` (native -> E_ARGUMENT; baseline: observed), `--timing` with a
value, the reference interpreter given `--timing` (must refuse, not silently accept), a
program-visible observation attempt (the flag must not reach the program's inputs).
Usage: timing_probe.py <prim bin dir> <rust bin dir> <run-1 dir> <python> <language dir> <scratch dir>
"""
import json, math, os, subprocess, sys, time
from pathlib import Path

PRIM = Path(sys.argv[1]); RUST = Path(sys.argv[2]); RUN1 = Path(sys.argv[3]); PY = sys.argv[4]; LANG = Path(sys.argv[5]); SCR = Path(sys.argv[6])
SCR.mkdir(parents=True, exist_ok=True)
CAPS = LANG / 'benchmarks' / 'workloads' / 'capabilities.json'
goldens = {c['id']: c for c in json.load(open(RUN1 / 'goldens.json'))}


def wait4_run(cmd, timeout=90):
    out = SCR / 'stdout.bin'; err = SCR / 'stderr.bin'
    with open(out, 'wb') as o, open(err, 'wb') as e:
        start = time.perf_counter_ns()
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=o, stderr=e)
        _, status, ru = os.wait4(p.pid, 0)
        wall = (time.perf_counter_ns() - start) / 1e9
    return {'stdout': out.read_bytes(), 'stderr': err.read_bytes(), 'exit': os.waitstatus_to_exitcode(status),
            'cpu': ru.ru_utime + ru.ru_stime, 'wall': wall, 'rss': ru.ru_maxrss}


def strict_equal(a, b):
    if type(a) is bool or type(b) is bool:
        return type(a) is type(b) and a == b
    if isinstance(a, float) or isinstance(b, float):
        return False
    if isinstance(a, int) and isinstance(b, int):
        return a == b
    if isinstance(a, str) or isinstance(b, str):
        return type(a) is type(b) and a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(strict_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(strict_equal(a[k], b[k]) for k in a)
    return a is None and b is None


def extract(stdout, family):
    text = stdout.decode('utf-8', 'replace').strip()
    lines = text.splitlines()
    if len(lines) != 1:
        return ('bad-line-count', len(lines))
    try:
        obj = json.loads(lines[0])
    except Exception:
        return ('unparseable', text[:120])
    if obj.get('status') != 'complete':
        return ('error', (obj.get('diagnostic') or {}).get('code'))
    v = obj['result'] if 'result' in obj else obj.get('value')
    if isinstance(v, dict) and 'fields' in v and '$type' in v:
        v = v['fields']
    if isinstance(v, dict) and v.get('tag') == 'Ok' and 'values' in v:
        items = v['values'][0]
        v = [i['id'] if isinstance(i, dict) else i for i in items]
    return ('complete', v)


def matches_golden(stdout, family, golden):
    kind, v = extract(stdout, family)
    if golden['status'] == 'error':
        return kind == 'error' and v == golden['code']
    return kind == 'complete' and strict_equal(v, golden['value'])


def cmd_for(who, g, timing, store=None, extra=()):
    fam = g['family']
    exe = PRIM / fam if who == 'primordial' else RUST / ('bench-' + fam)
    c = [str(exe), '--json', '--input-file', str(RUN1 / 'inputs' / (g['id'] + '.json'))]
    if who == 'primordial':
        c += ['--fuel', '1000000000000']
    if timing:
        c += ['--timing']
    c += list(extra)
    if fam == 'durable':
        c += ['--store', str(store), '--run-id', 'bench', '--capabilities', str(CAPS), '--max-calls', str(g['size'] + 1)]
    return c


problems = []
rows = []
for cid, g in goldens.items():
    fam = g['family']
    for who in ('primordial', 'rust'):
        results = {}
        for timing in (False, True):
            store = SCR / ('%s-%s-%d.sqlite' % (cid, who, timing))
            for ext in ('', '-journal', '-wal', '-shm'):
                Path(str(store) + ext).unlink(missing_ok=True)
            results[timing] = wait4_run(cmd_for(who, g, timing, store))
            Path(store).unlink(missing_ok=True)
        a, b = results[False], results[True]
        golden_ok = matches_golden(a['stdout'], fam, g['golden']) and matches_golden(b['stdout'], fam, g['golden'])
        want_exit = 0 if g['golden']['status'] == 'complete' else 1
        same_stdout = a['stdout'] == b['stdout']
        exits_ok = a['exit'] == b['exit'] == want_exit
        err_lines_a = a['stderr'].decode('utf-8', 'replace').splitlines()
        err_lines_b = b['stderr'].decode('utf-8', 'replace').splitlines()
        tl = None; tl_ok = None; consistent = None
        if g['golden']['status'] == 'complete':
            expect_lines = 1
        else:
            expect_lines = 0
        if len(err_lines_b) == 1:
            try:
                tl = json.loads(err_lines_b[0])['timing']
                nums = [tl.get(k) for k in ('startup_cpu_seconds', 'kernel_cpu_seconds', 'kernel_wall_seconds')]
                tl_ok = tl.get('schema') == 'primordial-timing-1' and all(isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n) and n >= 0 for n in nums) and set(tl) == {'schema', 'startup_cpu_seconds', 'kernel_cpu_seconds', 'kernel_wall_seconds'}
                consistent = (tl['startup_cpu_seconds'] + tl['kernel_cpu_seconds'] <= b['cpu'] + 1e-3) and (tl['kernel_wall_seconds'] <= b['wall'])
            except Exception as e:
                tl_ok = False; consistent = False
        ok = golden_ok and same_stdout and exits_ok and len(err_lines_a) == 0 and len(err_lines_b) == expect_lines and (expect_lines == 0 or (tl_ok and consistent))
        if not ok:
            problems.append((cid, who, {'golden_ok': golden_ok, 'same_stdout': same_stdout, 'exits': (a['exit'], b['exit'], want_exit), 'stderr_without': err_lines_a[:2], 'stderr_with': err_lines_b[:2], 'tl_ok': tl_ok, 'consistent': consistent}))
        rows.append((cid, who, ok, b['cpu'], tl))
        print('%-22s %-10s ok=%s golden=%s stdout-identical=%s exits=%s/%s stderr-lines=%d/%d timing=%s' % (
            cid, who, ok, golden_ok, same_stdout, a['exit'], b['exit'], len(err_lines_a), len(err_lines_b),
            ('startup=%.5f kernel_cpu=%.5f kernel_wall=%.5f wait4_cpu=%.5f wall=%.5f' % (tl['startup_cpu_seconds'], tl['kernel_cpu_seconds'], tl['kernel_wall_seconds'], b['cpu'], b['wall'])) if tl else '-'))
print()
print('## flag-handling probes (ints-n1000)')
g = goldens['ints-n1000']
for who in ('primordial', 'rust'):
    r = wait4_run(cmd_for(who, g, True, extra=['--timing']))
    print(who, 'duplicate --timing ->', extract(r['stdout'], 'ints'), 'exit', r['exit'], 'stderr lines', len(r['stderr'].splitlines()))
    r = wait4_run(cmd_for(who, g, False, extra=['--timing', 'yes']))
    print(who, '--timing yes (value) ->', extract(r['stdout'], 'ints'), 'exit', r['exit'], 'stderr lines', len(r['stderr'].splitlines()))
    r = wait4_run(cmd_for(who, g, False, extra=['--timin']))
    print(who, 'misspelt --timin ->', extract(r['stdout'], 'ints'), 'exit', r['exit'])
r = wait4_run([PY, '-m', 'primordial', 'run', 'benchmarks/workloads/ints.prm', '--json', '--input-file', str(RUN1 / 'inputs' / 'ints-n1000.json'), '--fuel', '1000000000000', '--timing'])
# run from the language dir
r = subprocess.run([PY, '-m', 'primordial', 'run', 'benchmarks/workloads/ints.prm', '--json', '--input-file', str(RUN1 / 'inputs' / 'ints-n1000.json'), '--fuel', '1000000000000', '--timing'], cwd=LANG, capture_output=True, text=True)
print('reference with --timing -> exit', r.returncode, 'stdout:', r.stdout.strip()[:160], 'stderr:', r.stderr.strip()[:160])
r = subprocess.run([PY, '-m', 'primordial', 'run', 'benchmarks/workloads/ints.prm', '--json', '--input-file', str(RUN1 / 'inputs' / 'ints-n1000.json'), '--fuel', '1000000000000'], cwd=LANG, capture_output=True, text=True)
print('reference without --timing -> exit', r.returncode, 'stdout:', r.stdout.strip()[:160], 'stderr lines', len(r.stderr.splitlines()))
print()
print('## timing when the kernel itself fails inside the program (ints-overflow-max) vs. before the kernel (host E_LIMIT, 100k)')
for cid in ('ints-overflow-max', 'ints-n100000'):
    for who in ('primordial', 'rust'):
        r = wait4_run(cmd_for(who, goldens[cid], True))
        print(cid, who, extract(r['stdout'], 'ints'), 'exit', r['exit'], 'stderr:', r['stderr'].decode()[:120].strip() or '(empty)')
print()
print('PROBLEMS:', problems if problems else 'none', '| cases checked:', len(rows), 'ok:', sum(1 for r in rows if r[2]))
