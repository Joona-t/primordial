# SPDX-License-Identifier: Apache-2.0
"""Interrupting `contract approve` while the pinned Lean runs (lane tooling_hardening_revalidation_r2).

The round-2 contracts probe saw one SIGINT delivered while a `lean … Obligation.lean` child was listed, after which
the approve process exited 0 and wrote its approval; this probe repeats the experiment with timing, records the
`ps` line that triggered the signal, the child's state at signal time and the outcome, for SIGINT (N times) and
SIGKILL (M times), on a 128-case obligation. Usage: interrupt_probe_r2.py <python> <label> [sigint_runs] [sigkill_runs]
"""
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

PY, LABEL = sys.argv[1], sys.argv[2]
N_INT = int(sys.argv[3]) if len(sys.argv) > 3 else 6
N_KILL = int(sys.argv[4]) if len(sys.argv) > 4 else 3
HOME = os.path.expanduser('~')
REPO = Path(HOME) / 'Documents/primordial'
LANG = REPO / 'language'
LANE = LANG / 'validation/tooling_hardening_revalidation_r2'
LEAN = Path(os.environ.get('PRIMORDIAL_LEAN', '/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean'))
WORK = Path('/private/tmp/tooling_hardening_revalidation_r2/interrupt') / LABEL
if WORK.exists():
    shutil.rmtree(WORK)
WORK.mkdir(parents=True)
TMP = WORK / 'tmp'
TMP.mkdir()
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME', 'LEAN_PATH', 'LEAN_SRC_PATH'}}
ENV.update(PYTHONPATH=str(LANG), TMPDIR=str(TMP))
MAX = 9223372036854775807
root = WORK / 'root'
root.mkdir()
(root / 'p.prm').write_text('module p;\nfn f(x: I64, y: I64) -> I64 { let unused = y * 2; let w = x + 1; return w - 1; }\nfn main(x: I64) -> I64 { return x; }\n')
spec = root / 'big.json'
spec.write_text(json.dumps({'schema': 'primordial-contract-1', 'entry': 'f', 'inputs': {'x': {}, 'y': {}}, 'output': {}, 'expected': {'input': 'x'},
                            'proof': {'kind': 'finite', 'domains': {'x': list(range(16)), 'y': list(range(8))}}}))
authority = WORK / 'authority'
subprocess.run([PY, '-m', 'primordial', 'contract', 'init-authority', '--authority-dir', str(authority), '--json'], env=ENV, capture_output=True)
results = {'interpreter': subprocess.run([PY, '--version'], capture_output=True, text=True).stdout.strip(), 'runs': []}
log = []


def say(line):
    log.append(line)
    print(line, flush=True)


def ps_lines(pid):
    out = subprocess.run(['ps', '-axo', 'pid,ppid,stat,command'], capture_output=True, text=True).stdout.splitlines()[1:]
    return [l for l in out if l.split()[1] == str(pid) and 'Obligation.lean' in l]


def temp_dirs():
    return sorted(p.name for p in TMP.iterdir() if p.name.startswith('primordial-proof-'))


# control: how long does the obligation take uninterrupted?
t0 = time.monotonic()
ctl = subprocess.run([PY, '-m', 'primordial', 'contract', 'prove', str(root / 'p.prm'), '--root', str(root), '--spec', str(spec), '--lean', str(LEAN), '--json'], env=ENV, capture_output=True, text=True)
elapsed = time.monotonic() - t0
body = json.loads(ctl.stdout) if ctl.stdout.startswith('{') else {}
say(f"control prove: status={body.get('status')} cases={body.get('cases')} in {elapsed:.2f}s")
results['control'] = {'status': body.get('status'), 'cases': body.get('cases'), 'seconds': round(elapsed, 2)}

for sig, count in ((signal.SIGINT, N_INT), (signal.SIGKILL, N_KILL)):
    for i in range(count):
        name = f'{sig.name}-{i}'
        before = temp_dirs()
        proc = subprocess.Popen([PY, '-m', 'primordial', 'contract', 'approve', str(root / 'p.prm'), '--root', str(root), '--spec', str(spec), '--lean', str(LEAN),
                                 '--authority-dir', str(authority), '--approval-name', name, '--json'], env=ENV, cwd=str(WORK), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        start = time.monotonic()
        seen, seen_at, line = None, None, None
        while time.monotonic() - start < 60:
            lines = ps_lines(proc.pid)
            if lines:
                seen, seen_at, line = True, time.monotonic() - start, lines[0]
                break
            if proc.poll() is not None:
                break
            time.sleep(0.02)
        # let Lean work a little, then interrupt in the middle of its run
        if seen:
            time.sleep(min(0.4, max(0.05, elapsed / 4)))
        still = ps_lines(proc.pid)
        sent_at = time.monotonic() - start
        proc.send_signal(sig)
        out, err = proc.communicate(timeout=120)
        done_at = time.monotonic() - start
        time.sleep(0.3)
        orphans = [l for l in subprocess.run(['ps', '-axo', 'pid,ppid,stat,command'], capture_output=True, text=True).stdout.splitlines()[1:] if 'Obligation.lean' in l and str(TMP) in l]
        leftover = sorted(set(temp_dirs()) - set(before))
        approval = (authority / (name + '.json')).exists()
        try:
            status = json.loads(out).get('status')
        except ValueError:
            status = None
        record = {'signal': sig.name, 'run': i, 'lean_seen_at_s': round(seen_at, 3) if seen_at else None, 'lean_still_listed_at_signal': bool(still), 'signal_sent_at_s': round(sent_at, 3),
                  'exit': proc.returncode, 'finished_at_s': round(done_at, 3), 'stdout_status': status, 'approval_written': approval, 'leftover_temp_dirs': leftover,
                  'orphan_lean_after': len(orphans), 'stderr_tail': err.strip()[-200:].replace(HOME, '~'), 'ps_line': (line or '')[:120].replace(HOME, '~')}
        results['runs'].append(record)
        say(json.dumps(record, ensure_ascii=False))
        for o in orphans:
            try:
                os.kill(int(o.split()[0]), signal.SIGKILL)
            except OSError:
                pass

ints = [r for r in results['runs'] if r['signal'] == 'SIGINT']
kills = [r for r in results['runs'] if r['signal'] == 'SIGKILL']
results['summary'] = {
    'sigint_runs': len(ints),
    'sigint_with_lean_listed_at_signal': sum(1 for r in ints if r['lean_still_listed_at_signal']),
    'sigint_exit0_and_approved': sum(1 for r in ints if r['exit'] == 0 and r['approval_written']),
    'sigint_interrupted_no_approval': sum(1 for r in ints if r['exit'] != 0 and not r['approval_written']),
    'sigint_leftover_dirs': sum(len(r['leftover_temp_dirs']) for r in ints),
    'sigkill_runs': len(kills), 'sigkill_approved': sum(1 for r in kills if r['approval_written']), 'sigkill_leftover_dirs': sum(len(r['leftover_temp_dirs']) for r in kills),
    'sigkill_orphan_lean': sum(r['orphan_lean_after'] for r in kills)}
say('SUMMARY ' + json.dumps(results['summary']))
(LANE / 'results' / f'{LABEL}.json').write_text(json.dumps(results, indent=1, ensure_ascii=False).replace(HOME, '~'))
(LANE / 'logs' / f'{LABEL}.log').write_text('\n'.join(log).replace(HOME, '~') + '\n')
