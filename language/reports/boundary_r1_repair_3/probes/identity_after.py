# SPDX-License-Identifier: Apache-2.0
"""boundary_r1_repair_3 (copied from repair 2, round name, scratch path and one added check): after the protocol rerun, check that the republished report pins what the
tree builds today and that the published copies equal the evidence run. Run from language/ with
PRIMORDIAL_CARGO_TARGET_DIR set; python3.11 -I probes/identity_after.py <evidence protocol-run dir>."""
import hashlib, json, os, subprocess, sys, re
from pathlib import Path

LANGUAGE = Path.cwd()
evidence = Path(sys.argv[1])
scratch = Path('/private/tmp/boundary_r1_repair_3/identity')
scratch.mkdir(parents=True, exist_ok=True)
HOME_MARK = '/' + 'Users/'  # the pattern the published files must not contain
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
out = {"checks": []}
def check(name, ok, detail):
    out["checks"].append({"check": name, "ok": bool(ok), "detail": detail})

published = json.loads((LANGUAGE / 'benchmarks/report.json').read_text())
prim = published['candidates']['primordial']
for name in ('report.json', 'report.md'):
    check('published %s == evidence' % name, sha(LANGUAGE / 'benchmarks' / name) == sha(evidence / name),
          {"published": sha(LANGUAGE / 'benchmarks' / name), "evidence": sha(evidence / name)})
    text = (LANGUAGE / 'benchmarks' / name).read_text()
    check('no home path in published %s' % name, HOME_MARK not in text, text.count(HOME_MARK))
check('run_flags carry --lock', '--lock' in prim['run_flags'], prim['run_flags'])
md = (LANGUAGE / 'benchmarks/report.md').read_text()
check('report.md lockfile sentence names both engines', 'both engines mint a new durable run identity only under `--lock`' in md and 'because it mints' not in md, [l for l in md.splitlines() if 'only under' in l])
check('identity agrees across roots', prim['identity_agrees'], prim['identity_note'])
check('30/30 valid', all(c['valid'] for c in published['cases']) and len(published['cases']) == 30,
      {"cases": len(published['cases']), "invalid": [c['id'] for c in published['cases'] if not c['valid']]})
check('gate FAIL stated, no parity claim', published['gate']['status'] == 'FAIL' and not published['gate'].get('parity_claimed'),
      published['gate'])
for family in ('ints', 'lists', 'text', 'durable'):
    binary = scratch / family
    if binary.exists():
        binary.unlink()
    done = subprocess.run([sys.executable, '-m', 'primordial', 'compile', 'benchmarks/workloads/%s.prm' % family, '--json',
                           '--output', str(binary)], cwd=LANGUAGE, capture_output=True, text=True, timeout=1800, env=dict(os.environ))
    receipt = json.loads(done.stdout.strip().splitlines()[-1])
    check('fresh compile %s == pinned binary' % family, receipt.get('binary_sha256') == prim['workloads'][family]['binary_sha256'],
          {"now": receipt.get('binary_sha256'), "pinned": prim['workloads'][family]['binary_sha256'], "status": receipt.get('status')})
    check('fresh compile %s runtime sources == pinned' % family, receipt.get('runtime_sources_sha256') == prim['runtime_sources_sha256'],
          {"now": receipt.get('runtime_sources_sha256'), "pinned": prim['runtime_sources_sha256']})
rust = published['candidates']['rust']
for rel, pinned in rust['source_sha256'].items():
    check('baseline source %s == pinned' % rel, sha(LANGUAGE / 'benchmarks/baseline' / rel) == pinned, pinned)
check('Cargo.lock == pinned', sha(LANGUAGE / 'benchmarks/baseline/Cargo.lock') == rust['cargo_lock_sha256'], rust['cargo_lock_sha256'])
out["ok"] = all(c["ok"] for c in out["checks"])
out["summary"] = "%d checks, %d problems" % (len(out["checks"]), sum(not c["ok"] for c in out["checks"]))
print(json.dumps(out, indent=1).replace(os.path.expanduser("~"), '~'))
