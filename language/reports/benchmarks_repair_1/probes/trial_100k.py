"""Scratch trial (NOT protocol evidence): with the --input-file bound alone raised to 64 MiB in a
copy of language/, do the protocol's 100k compute cases complete, equal the goldens, and at what cost?"""
import json, os, subprocess, sys, time, resource
from pathlib import Path
T = Path('/private/tmp/benchmarks_repair_1/trial'); RUN1 = Path('~/Documents/primordial/language/reports/benchmarks_r1/run-1')
RUST = Path('/private/tmp/benchmarks_repair_1/baseline-target/release'); FUEL = '1000000000000'
goldens = {c['id']: c for c in json.load(open(RUN1 / 'goldens.json'))}
def typed(v):
    if isinstance(v, bool): return ('bool', v)
    if isinstance(v, int): return ('int', v)
    if isinstance(v, float): return ('float', v)
    if isinstance(v, str): return ('str', v)
    if v is None: return ('null',)
    if isinstance(v, list): return ('list', tuple(typed(x) for x in v))
    if isinstance(v, dict): return ('dict', tuple(sorted((k, typed(x)) for k, x in v.items())))
def plain(v):
    if isinstance(v, dict):
        if '$type' in v and 'fields' in v: return {k: plain(x) for k, x in v['fields'].items()}
        return {k: plain(x) for k, x in v.items() if k != '$type'}
    return [plain(x) for x in v] if isinstance(v, list) else v
def measure(cmd, timeout=60):
    import tempfile, threading
    with tempfile.TemporaryFile() as out_f, tempfile.TemporaryFile() as err_f:
        t0 = time.perf_counter_ns(); p = subprocess.Popen(cmd, stdout=out_f, stderr=err_f, stdin=subprocess.DEVNULL)
        state = {'killed': False}
        def kill():
            state['killed'] = True
            try: p.kill()
            except OSError: pass
        timer = threading.Timer(timeout, kill); timer.start()
        _, st, ru = os.wait4(p.pid, 0); timer.cancel(); wall = (time.perf_counter_ns() - t0) / 1e9
        out_f.seek(0); err_f.seek(0); out, err = out_f.read(), err_f.read()
    return out, err, os.waitstatus_to_exitcode(st), ru.ru_utime + ru.ru_stime, wall, ru.ru_maxrss, state['killed']
print('== correctness (strict) and in-process timing, trial native binaries, 100k inputs ==')
for fam in ('ints', 'lists', 'text'):
    cid = f'{fam}-n100000'; inp = RUN1 / 'inputs' / f'{cid}.json'
    out, err, code, cpu, wall, rss, killed = measure([str(T / 'bin' / fam), '--json', '--input-file', str(inp), '--fuel', FUEL, '--timing'])
    o = json.loads(out.decode().strip().splitlines()[-1]); g = goldens[cid]['golden']
    ok = o.get('status') == 'complete' and typed(plain(o['value'])) == typed(g['value']) and code == 0
    tl = [l for l in err.decode().splitlines() if l.startswith('{"timing"')]; t = json.loads(tl[-1])['timing'] if tl else {}
    print(f"{cid:14s} golden_equal={ok} exit={code} killed={killed} wait4_cpu={cpu:.3f}s wall={wall:.3f}s rss={rss/1048576:.1f}MiB "
          f"inproc startup={t.get('startup_cpu_seconds', float('nan')):.4f} kernel_cpu={t.get('kernel_cpu_seconds', float('nan')):.3f} kernel_wall={t.get('kernel_wall_seconds', float('nan')):.3f}")
print('== 5 paired runs (alternating), wait4 CPU seconds: trial native vs rust baseline ==')
for fam in ('ints', 'lists', 'text'):
    inp = RUN1 / 'inputs' / f'{fam}-n100000.json'; cs, bs, rc, rb = [], [], [], []
    for i in range(5):
        order = [('prim', [str(T / 'bin' / fam), '--json', '--input-file', str(inp), '--fuel', FUEL, '--timing']),
                 ('rust', [str(RUST / f'bench-{fam}'), '--json', '--input-file', str(inp), '--timing'])]
        if i % 2: order.reverse()
        for who, cmd in order:
            out, err, code, cpu, wall, rss, killed = measure(cmd); assert code == 0, (who, out[:200], err[:200])
            (cs if who == 'prim' else bs).append(cpu); (rc if who == 'prim' else rb).append(rss)
    med = lambda xs: sorted(xs)[len(xs) // 2]
    print(f"{fam}-n100000: primordial cpu p50={med(cs):.4f} (min {min(cs):.4f} max {max(cs):.4f}) rss p50={med(rc)/1048576:.1f}MiB | "
          f"rust cpu p50={med(bs):.4f} (min {min(bs):.4f} max {max(bs):.4f}) rss p50={med(rb)/1048576:.1f}MiB | ratio of p50s={med(cs)/med(bs):.1f}x")
print('== boundary probes on the trial native ints binary ==')
for f in ('/private/tmp/bench_scrutiny_r1/probes/boundary-1048576.json', '/private/tmp/bench_scrutiny_r1/probes/boundary-1048577.json'):
    if Path(f).exists():
        out, err, code, *_ = measure([str(T / 'bin' / 'ints'), '--json', '--input-file', f, '--fuel', FUEL])
        print(f"{Path(f).name}: exit={code} {out.decode()[:90]}")
big = Path('/private/tmp/benchmarks_repair_1/probes/over-64MiB.json'); big.write_bytes(b'{"values":[' + b'1,' * (33 * 1048576) + b'1]}')
out, err, code, *_ = measure([str(T / 'bin' / 'ints'), '--json', '--input-file', str(big), '--fuel', FUEL]); print(f"{big.stat().st_size}-byte file: exit={code} {out.decode()[:120]}"); big.unlink()
caps = Path('/private/tmp/benchmarks_repair_1/probes/caps-1MiB+1.json'); caps.write_bytes(b'{"grants":{}, "pad":"' + b'x' * 1048560 + b'"}')
out, err, code, *_ = measure([str(T / 'bin' / 'ints'), '--json', '--inputs', '{"values":[1]}', '--store', '/private/tmp/benchmarks_repair_1/probes/caps.sqlite', '--run-id', 'r', '--capabilities', str(caps)])
print(f"capabilities file of {caps.stat().st_size} bytes (config bound unchanged): exit={code} {out.decode()[:120]}"); caps.unlink()
print('== reference interpreter (trial copy) on ints-n100000, 120 s cap ==')
out, err, code, cpu, wall, rss, killed = measure(['~/.local/bin/python3.11', '-m', 'primordial', 'run', 'benchmarks/workloads/ints.prm', '--json', '--input-file', str(RUN1 / 'inputs' / 'ints-n100000.json'), '--fuel', FUEL], timeout=120)
if killed: print(f"reference: killed after 120 s (cpu so far {cpu:.1f}s, rss {rss/1048576:.0f} MiB)")
else:
    o = json.loads(out.decode().strip().splitlines()[-1]); print(f"reference: exit={code} status={o.get('status')} golden_equal={o.get('value') == goldens['ints-n100000']['golden']['value'] and type(o.get('value')) is int} cpu={cpu:.1f}s wall={wall:.1f}s rss={rss/1048576:.0f}MiB")
