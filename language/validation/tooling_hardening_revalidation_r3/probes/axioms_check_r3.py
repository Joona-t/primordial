# SPDX-License-Identifier: Apache-2.0
"""Re-proves every TRUE spec of contracts_probe_r3.py and checks the result's `axiom_output`: exactly `cases` lines,
each `depends on axioms: [propext]` or `[]`, never sorryAx or another axiom (the first probe's axiom check keyed the
wrong field). Usage: axioms_check_r3.py <python> <label> <specs-dir> <root-dir>"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

PY, LABEL, SPECS, ROOT = sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
HOME = os.path.expanduser('~')
LANG = Path(HOME) / 'Documents/primordial/language'
LEAN = '/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean'
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
ENV.update(PYTHONPATH=str(LANG), PRIMORDIAL_CARGO_TARGET_DIR='/private/tmp/primordial-native-readiness/target')
TRUE = ['neg_abs_unary_minus_under_if', 'clamp_nested_if', 'and_as_nested_if', 'or_as_nested_if', 'not_as_ne', 'imported_call_then_let_chain',
        'outcome_with_guard', 'text_select_on_bool_with_lengths', 'ne_chain_three_inputs', 'let_threaded_sum']
log = []
allok = True
for name in TRUE + ['inventory']:
    if name == 'inventory':
        src, root, spec = LANG / 'apps/inventory.prm', LANG / 'apps', LANG / 'proofs/examples/inventory-reserve.json'
    else:
        src, root, spec = ROOT / 'r3.prm', ROOT, SPECS / (name + '.json')
    p = subprocess.run([PY, '-m', 'primordial', 'contract', 'prove', str(src), '--root', str(root), '--spec', str(spec), '--lean', LEAN, '--json'], capture_output=True, text=True, env=ENV, timeout=300)
    d = json.loads(p.stdout)
    lines = [l for l in d.get('axiom_output', '').splitlines() if l.strip()]
    kinds = sorted({re.sub(r"^'[^']*' depends on axioms: ", '', l) for l in lines})
    ok = d.get('status') == 'proved' and len(lines) == d.get('cases') and all(k in ('[propext]', '[]') for k in kinds) and 'sorry' not in d.get('axiom_output', '')
    allok &= ok
    line = f"{'PASS' if ok else 'FAIL'}  AX {name}: {d.get('status')} cases={d.get('cases')} axiom lines={len(lines)} kinds={kinds} proof_sha256={d.get('proof_sha256', '')[:16]}"
    log.append(line)
    print(line, flush=True)
print('SUMMARY axioms', LABEL, 'all ok' if allok else 'FAIL present')
log.append('SUMMARY axioms ' + LABEL + (' all ok' if allok else ' FAIL present'))
(LANG / 'validation/tooling_hardening_revalidation_r3/logs' / f'axioms-{LABEL}.log').write_text('\n'.join(log).replace(HOME, '~') + '\n')
