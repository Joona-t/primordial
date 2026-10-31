"""Micro-harness for iteration (not the protocol): fresh process per run, CPU from wait4, kernel timing from --timing stderr."""
import json, os, subprocess, sys, statistics, time, tempfile, shutil
from pathlib import Path
SCR = Path('/private/tmp/arena_r1')
INPUTS = SCR / 'inputs'
LOCKS = SCR / 'locks'
CAPS = '/private/tmp/arena_r1/tree/language/benchmarks/workloads/capabilities.json'
FUEL = '1000000000000'

def run(cmd, cwd):
    out = tempfile.NamedTemporaryFile(delete=False); err = tempfile.NamedTemporaryFile(delete=False)
    t0 = time.perf_counter_ns()
    pid = subprocess.Popen(cmd, cwd=cwd, stdout=out, stderr=err).pid
    _, status, ru = os.wait4(pid, 0)
    wall = (time.perf_counter_ns() - t0) / 1e9
    out.close(); err.close()
    stdout = Path(out.name).read_bytes(); stderr = Path(err.name).read_text()
    os.unlink(out.name); os.unlink(err.name)
    kernel = None
    for line in stderr.splitlines():
        if line.startswith('{"timing"'):
            kernel = json.loads(line)['timing']['kernel_cpu_seconds']
    return {'cpu': ru.ru_utime + ru.ru_stime, 'wall': wall, 'rss': ru.ru_maxrss, 'kernel': kernel, 'rc': os.waitstatus_to_exitcode(status), 'stdout': stdout}

def case_cmd(binary, case, who='prim', store=None):
    family = case.split('-')[0]
    inp = str(INPUTS / (case + '.json'))
    if who == 'prim':
        cmd = [binary, '--json', '--input-file', inp, '--fuel', FUEL, '--lock', str(LOCKS / (family + '.lock')), '--timing']
    else:
        cmd = [binary, '--json', '--input-file', inp, '--timing']
    if family == 'durable':
        size = int(case.split('-n')[1]) if '-n' in case else 0
        cmd += ['--store', str(store), '--run-id', 'bench', '--capabilities', CAPS, '--max-calls', str(size + 1)]
    return cmd

sys.path.insert(0, '/private/tmp/arena_r1/tree/language/benchmarks')
import run as harness
def check_golden(case, stdout):
    golden = json.loads((INPUTS / (case + '.golden.json')).read_text())
    return harness.strict_equal(harness.normalize(stdout), golden)

def main():
    binary, cases, n = sys.argv[1], sys.argv[2].split(','), int(sys.argv[3])
    who = sys.argv[4] if len(sys.argv) > 4 else 'prim'
    stores = SCR / 'stores'; stores.mkdir(exist_ok=True)
    for case in cases:
        samples = []
        ok = None
        for i in range(n + 1):
            store = stores / f'{case}-{i}.sqlite'
            if store.exists(): store.unlink()
            r = run(case_cmd(binary, case, who, store), str(SCR))
            if i == 0:
                ok = check_golden(case, r['stdout']) if case.split('-')[0] != 'durable' else (r['rc'] == 0)
                continue  # warmup
            samples.append(r)
        cpu = sorted(s['cpu'] for s in samples); kern = sorted(s['kernel'] or float('nan') for s in samples)
        p50 = lambda xs: xs[len(xs)//2]
        print(f"{case:16s} n={n} golden={ok} rc={samples[-1]['rc']} cpu_p50={p50(cpu):.4f} cpu_min={cpu[0]:.4f} kernel_p50={p50(kern):.4f} kernel_min={kern[0]:.4f} rss_p50={p50(sorted(s['rss'] for s in samples))/1048576:.1f}MiB")

if __name__ == '__main__':
    main()
