# SPDX-License-Identifier: Apache-2.0
"""boundary_r1 repair 3: malformed host-JSON inputs through the three real CLIs.

Builds the files itself, compiles main.prm natively, runs the native binary, the reference on
Python 3.11 and the reference on Python 3.15 on each file, and writes one JSON line per run plus
an agreement line per shape. Usage: python3.11 -I malformed_probe.py <language dir> <out.jsonl> <label>
"""
import json, os, subprocess, sys, time
from pathlib import Path
LANGUAGE = Path(sys.argv[1]).resolve(); OUT = Path(sys.argv[2]); LABEL = sys.argv[3]
PY311 = os.path.expanduser('~/.local/bin/python3.11'); PY315 = str(LANGUAGE.parent / '.venv' / 'bin' / 'python')
WORK = Path('/private/tmp/boundary_r1_repair_3/probe') / LABEL; WORK.mkdir(parents=True, exist_ok=True)
ENV = {**os.environ, 'PRIMORDIAL_CARGO_TARGET_DIR': '/private/tmp/primordial-native-readiness/target'}
main = WORK / 'main.prm'; main.write_text('module main;\ntask main(x:Text)->I64 effects[]{return text_len(x);}\n')
binary = WORK / 'native'
if not binary.exists():
    r = subprocess.run([PY311, '-m', 'primordial', 'compile', str(main), '--json', '--output', str(binary)], cwd=LANGUAGE, env=ENV, capture_output=True, text=True)
    (WORK / 'compile.json').write_text(r.stdout); assert r.returncode == 0, r.stdout + r.stderr
def nest(d): return '{"x":' + '[' * d + ']' * d + '}'
SHAPES = {
    'nan': '{"x":NaN}', 'infinity': '{"x":Infinity}', 'neg-infinity': '{"x":-Infinity}', 'exp999': '{"x":1e999}',
    'lone-surrogate': '{"x":"\\ud800"}', 'lone-low-surrogate': '{"x":"\\udc00"}', 'surrogate-pair': '{"x":"\\ud83d\\ude00"}',
    'surrogate-key': '{"\\ud800":"a"}', 'float': '{"x":1.5}', 'nest-990': nest(990), 'nest-1000': nest(1000), 'nest-2048': nest(2048),
    'nest-2049': nest(2049), 'nest-100k': nest(100000), 'nest-1m': nest(1000000), 'dup-key': '{"x":"a","x":"bb"}',
    'string-with-brackets': '{"x":"[[[[[{{{{{"}', 'escaped-quote-brackets': '{"x":"\\"[[[[\\\\"}', 'trailing': '{"x":"a"} x',
    'bigint-10k': '{"x":' + '1' * 10000 + '}', 'small': '{"x":"aaaaa"}',
}
def run(cmd, cwd=None):
    t0 = time.perf_counter(); p = subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True, text=True, timeout=300)
    out = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else ''
    try: doc = json.loads(out)
    except ValueError: doc = {'unparsed': out[:200]}
    d = doc.get('diagnostic') or {}
    return {'status': doc.get('status'), 'code': d.get('code'), 'message': d.get('message'), 'value': doc.get('value'), 'exit': p.returncode,
            'stderr': p.stderr[-300:], 'seconds': round(time.perf_counter() - t0, 3)}
lines = []
for name, text in SHAPES.items():
    f = WORK / (name + '.json'); f.write_text(text)
    rows = {'native': run([str(binary), '--json', '--input-file', str(f)]),
            'py311': run([PY311, '-m', 'primordial', 'run', str(main), '--json', '--input-file', str(f)], cwd=LANGUAGE),
            'py315': run([PY315, '-m', 'primordial', 'run', str(main), '--json', '--input-file', str(f)], cwd=LANGUAGE)}
    key = lambda r: (r['status'], r['code'], r['message'], r['value'], r['exit'])
    agree = key(rows['native']) == key(rows['py311']) == key(rows['py315'])
    tb = any('Traceback' in r['stderr'] for r in rows.values())
    lines.append(json.dumps({'shape': name, 'bytes': len(text), 'engines_agree': agree, 'traceback': tb, **rows}))
    print('%-24s agree=%-5s native=%s/%s  py311=%s/%s  py315=%s/%s' % (name, agree, rows['native']['status'], rows['native']['code'],
          rows['py311']['status'], rows['py311']['code'], rows['py315']['status'], rows['py315']['code']))
OUT.write_text('\n'.join(lines) + '\n')
print('agree', sum(json.loads(l)['engines_agree'] for l in lines), '/', len(lines), 'tracebacks', sum(json.loads(l)['traceback'] for l in lines))
