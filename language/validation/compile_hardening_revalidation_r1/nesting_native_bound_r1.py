import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, '/private/tmp/compile_hardening_scrutiny_r1/revalidation_r1')
from nesting_probe_r1 import ENV, PY311
sys.setrecursionlimit(20000)
WD = Path('/private/tmp/compile_hardening_scrutiny_r1/revalidation_r1/nesting-native')
doc = json.loads((WD / 'bang.ir.json').read_text())
body = next(d for d in doc['declarations'] if d['name'] == 'main')['body']
unary = body['children'][0]; leaf = unary['children'][0]
def deepened(total_depth):
    k = total_depth - 2
    d = json.loads(json.dumps(doc)); b = next(x for x in d['declarations'] if x['name'] == 'main')['body']
    node = json.loads(json.dumps(leaf))
    for _ in range(k): node = {**json.loads(json.dumps(unary)), 'children': [node]}
    b['children'] = [node]; return d
checker = Path(ENV['PRIMORDIAL_CARGO_TARGET_DIR']) / 'debug' / 'primordial-native-checker'
def ok(depth):
    raw = json.dumps(deepened(depth), sort_keys=True).encode()
    p = subprocess.run([str(checker)], input=raw, capture_output=True, timeout=60)
    return p.returncode == 0, json.loads(p.stdout)
lo, hi = 513, 1000
while hi - lo > 1:
    mid = (lo + hi) // 2
    lo, hi = (mid, hi) if ok(mid)[0] else (lo, mid)
out = {'largest_accepted_ir_depth': lo, 'at': ok(lo)[1], 'one_past': ok(lo + 1)[1]}
# depth as counted by the checker: body block = 1, each unary = +1, literal = +1 (my count). Also count nodes excluding the block/literal.
out['note'] = 'my depth count: block(1) + unary chain + literal(1)'
print(json.dumps(out, indent=1))
Path('/private/tmp/compile_hardening_scrutiny_r1/revalidation_r1/nesting/native_checker_bound.json').write_text(json.dumps(out, indent=1))
