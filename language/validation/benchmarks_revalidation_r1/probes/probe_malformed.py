"""Validator: malformed / adversarial inputs to both candidates; compare behaviour and exit codes.
Equivalent-work baselines should refuse the same shapes with a structured error, exit 1."""
import json, subprocess, os
P = '/private/tmp/benchmarks_revalidation_r1/scratch/bin/checkout'; R = '/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release'
D = '/private/tmp/benchmarks_revalidation_r1/probes/malformed'; os.makedirs(D, exist_ok=True)
MAXI = 2**63-1
cases = {
 'ints': [('float', '{"values":[1.5,2]}'), ('bool', '{"values":[true,1]}'), ('string', '{"values":["1",2]}'), ('missing-key', '{"nums":[1]}'),
          ('not-json', '{"values":[1,'), ('beyond-i64', '{"values":[%d]}' % (MAXI+1)), ('neg-beyond-i64', '{"values":[%d]}' % (-(2**63)-1)),
          ('null-value', '{"values":[null]}'), ('top-level-array', '[1,2]'), ('dup-key', '{"values":[1],"values":[2,3]}'), ('exponent', '{"values":[1e3]}'),
          ('neg-zero', '{"values":[-0]}'), ('nan', '{"values":[NaN]}'), ('max-i64-ok', '{"values":[%d,0]}' % MAXI)],
 'lists': [('float', '{"values":[3.0]}'), ('missing', '{}'), ('i64min', '{"values":[%d]}' % (-(2**63)))],
 'text': [('ids-texts-mismatch', '{"ids":["a"],"texts":["x","y"],"query":"x"}'), ('query-not-text', '{"ids":[],"texts":[],"query":7}'),
          ('texts-not-list', '{"ids":[],"texts":"x","query":"x"}'), ('unpaired-surrogate', '{"ids":["a"],"texts":["\\ud800 forge"],"query":"forge"}'),
          ('lone-DEL-and-NEL', '{"ids":["a","b"],"texts":["forge\\u0085forge","forge\\u00a0forge"],"query":"forge"}'), ('empty-query', '{"ids":["a"],"texts":[" forge  "],"query":""}')],
}
for fam, items in cases.items():
    for name, body in items:
        path = os.path.join(D, '%s-%s.json' % (fam, name)); open(path, 'w').write(body)
        row = {}
        for who, cmd in (('primordial', [P + '/' + fam, '--json', '--input-file', path, '--fuel', '1000000000000']), ('rust', [R + '/bench-' + fam, '--json', '--input-file', path])):
            d = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            try:
                o = json.loads(d.stdout.strip().splitlines()[-1])
                summary = o.get('status') + ':' + (o.get('diagnostic', {}).get('code') if o.get('status') == 'error' else json.dumps(o.get('value', o.get('result')))[:80])
            except Exception:
                summary = 'UNPARSEABLE:' + (d.stdout + d.stderr)[:100].replace('\n', ' ')
            row[who] = (summary, d.returncode)
        same = row['primordial'][0].split(':')[0] == row['rust'][0].split(':')[0] and row['primordial'][1] == row['rust'][1]
        print('%-6s %-20s primordial=%-45s exit=%d | rust=%-45s exit=%d | same-status=%s' % (fam, name, row['primordial'][0][:45], row['primordial'][1], row['rust'][0][:45], row['rust'][1], same))
