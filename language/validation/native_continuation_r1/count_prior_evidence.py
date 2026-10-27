"""Recount the earlier audits' raw assertions and list every retained mismatch, from the raw JSON files."""
import json, pathlib
root = pathlib.Path("~/Documents/primordial/language/validation").expanduser()
def items(obj):
    if isinstance(obj, dict) and 'checks' in obj: obj = obj['checks']
    return obj if isinstance(obj, list) else []
report = {}
for lane, files in {
    'native_scrutiny': ['core-results.json','ir-results.json','durable-results.json','transport-results.json','apps-results.json','host-results.json','followup-results.json','final-results.json','synthetic-results.json'],
    'native_surface': ['pure-checks.json','app-checks.json','ir-checks.json','durable-checks.json','foreign-checks.json','http-confirm-checks.json','host-checks.json','supplement-checks.json','interaction-checks.json','mailbox-checks.json','final-checks.json','closing-checks.json'],
}.items():
    total = 0; mism = []
    per = {}
    for f in files:
        p = root/lane/f
        if not p.exists(): per[f] = 'MISSING'; continue
        data = json.load(open(p))
        rows = items(data)
        n = len(rows); total += n
        bad = [r.get('name') for r in rows if not (r.get('passed') if 'passed' in r else r.get('pass'))]
        per[f] = {'count': n, 'mismatches': bad}
        mism += [(f, b) for b in bad]
    report[lane] = {'total': total, 'mismatch_count': len(mism), 'mismatches': mism, 'files': per}
    print(lane, 'total', total, 'mismatches', len(mism))
    for f, b in mism: print('   ', f, b)
json.dump(report, open(root/'native_continuation_r1'/'prior-evidence-recount.json','w'), indent=2)
