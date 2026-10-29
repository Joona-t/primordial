# SPDX-License-Identifier: Apache-2.0
"""Dedicated interruption probe (VAL-D-CONTRACTS): SIGINT and SIGKILL to `contract approve` while its Lean child is
running on a 128-case obligation. Records whether an approval was written, whether a primordial-proof-* temp dir
remains, and whether the Lean child survives: checked at once and again after a 0.5 s grace, with its ps state (a Z
is a zombie not yet reaped, not a running process). Usage: interrupt_probe_r3.py <python> <label> (after
contracts_probe_r3.py, which leaves root/, authority/ and specs/big.json)."""
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

PY, LABEL = sys.argv[1], sys.argv[2]
HOME = os.path.expanduser('~')
LANG = Path(HOME) / 'Documents/primordial/language'
LEAN = '/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean'
WORK = Path('/private/tmp/tooling_hardening_revalidation_r3/contracts') / LABEL
TMP = WORK / 'tmp-interrupt'
TMP.mkdir(exist_ok=True)
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
ENV.update(PYTHONPATH=str(LANG), TMPDIR=str(TMP), PRIMORDIAL_CARGO_TARGET_DIR='/private/tmp/primordial-native-readiness/target')
SRC, ROOT, AUTH, SPEC = WORK / 'root/r3.prm', WORK / 'root', WORK / 'authority', WORK / 'specs/big.json'
log = []
rows = []


def say(line):
    log.append(line)
    print(line, flush=True)


def ps_state(pid):
    out = subprocess.run(['ps', '-p', str(pid), '-o', 'pid=,stat=,command='], capture_output=True, text=True).stdout.strip()
    return out[:80] if out else ''


for sig, runs in ((signal.SIGINT, 6), (signal.SIGKILL, 3)):
    for i in range(runs):
        name = f'{sig.name.lower()}-{i}'
        before = set(os.listdir(TMP))
        p = subprocess.Popen([PY, '-m', 'primordial', 'contract', 'approve', str(SRC), '--spec', str(SPEC), '--root', str(ROOT), '--lean', LEAN, '--json',
                              '--authority-dir', str(AUTH), '--approval-name', name], cwd=str(WORK), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        child, deadline = None, time.time() + 30
        while child is None and time.time() < deadline:
            for line in subprocess.run(['ps', '-axo', 'pid,ppid,command'], capture_output=True, text=True).stdout.splitlines():
                parts = line.split(None, 2)
                if len(parts) == 3 and parts[1] == str(p.pid) and 'Obligation.lean' in parts[2]:
                    child = int(parts[0])
            if child is None:
                time.sleep(0.01)
        if child is not None:
            time.sleep(0.05)
            still = ps_state(child)
            if still:
                p.send_signal(sig)
            else:
                say(f'    {name}: lean child {child} already gone before the signal (race); run discarded')
                p.communicate(timeout=60)
                continue
        out, err = p.communicate(timeout=60)
        at_once = ps_state(child) if child else ''
        time.sleep(0.5)
        later = ps_state(child) if child else ''
        if later and ' Z' not in later and not later.split()[1].startswith('Z'):
            subprocess.run(['kill', '-9', str(child)])
        leftover = sorted(set(os.listdir(TMP)) - before)
        approval = (AUTH / (name + '.json')).exists()
        row = {'run': name, 'child': child, 'rc': p.returncode, 'approval_written': approval, 'temp_left': leftover,
               'lean_at_once': at_once, 'lean_after_0.5s': later, 'stderr_tail': err.strip().splitlines()[-1][:100] if err.strip() else ''}
        rows.append(row)
        say(f"    {name}: child={child} rc={p.returncode} approval={approval} temp_left={leftover} lean_at_once={at_once!r} lean_after_0.5s={later!r} {row['stderr_tail']}")

sigint = [r for r in rows if r['run'].startswith('sigint')]
sigkill = [r for r in rows if r['run'].startswith('sigkill')]
ok_int = all(not r['approval_written'] and not r['temp_left'] and r['rc'] != 0 for r in sigint) and len(sigint) >= 5
orphans_int = [r['run'] for r in sigint if r['lean_after_0.5s'] and not r['lean_after_0.5s'].split()[1].startswith('Z')]
ok_kill = all(not r['approval_written'] for r in sigkill)
say(f"RESULT SIGINT {len(sigint)} runs: no approval and no temp dir in all = {ok_int}; lean still running after 0.5 s in: {orphans_int}")
say(f"RESULT SIGKILL {len(sigkill)} runs: no approval = {ok_kill}; temp dirs left: {[r['temp_left'] for r in sigkill]}; lean after 0.5 s: {[r['lean_after_0.5s'] for r in sigkill]}")
lane = LANG / 'validation/tooling_hardening_revalidation_r3'
(lane / 'logs' / f'interrupt-{LABEL}.log').write_text('\n'.join(log).replace(HOME, '~') + '\n')
(lane / 'results' / f'interrupt-{LABEL}.json').write_text(json.dumps(rows, indent=1).replace(HOME, '~') + '\n')
