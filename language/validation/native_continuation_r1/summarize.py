"""Summarize every *-checks.json of this lane: counts, failures, native (PATH=/nonexistent) command counts."""
import json, pathlib, collections
out = pathlib.Path('~/Documents/primordial/language/validation/native_continuation_r1').expanduser()
summary = {}
total = failed = 0
for p in sorted(out.glob('*-checks*.json')):
    rows = json.load(open(p)); bad = [r['name'] for r in rows if not r['pass']]
    summary[p.name] = {'checks': len(rows), 'failed': bad}; total += len(rows); failed += len(bad)
cmds = [json.loads(l) for l in open(out/'commands.jsonl')]
kinds = collections.Counter('native(PATH=/nonexistent)' if c['native_python_absent'] else ('reference-cli' if '-m' in c['argv'] and 'primordial' in c['argv'] else 'other') for c in cmds)
summary['_totals'] = {'checks': total, 'failed': failed, 'commands': len(cmds), 'by_kind': dict(kinds)}
json.dump(summary, open(out/'summary.json', 'w'), indent=1)
print(json.dumps(summary, indent=1))
