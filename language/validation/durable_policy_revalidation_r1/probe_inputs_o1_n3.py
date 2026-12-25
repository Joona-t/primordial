# SPDX-License-Identifier: Apache-2.0
"""O1 + N3 revalidation: rejected --fuel/--depth-limit/--inputs/--run-id (and host budgets) leave no store on either
engine, with and without --lock; the corrected invocation under the same id completes; an existing store keeps its bytes
and identity rows; both engines name the same diagnostic code."""
import json, shutil, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harness import *

CASE = SCRATCH / 'inputs_o1_n3'
shutil.rmtree(CASE, ignore_errors=True); CASE.mkdir()
GOOD = '{"text": "a"}'
OPAQUE = json.dumps({"text": {"$opaque": "Artifact<Text>", "ref": "sha256:" + "0" * 64}})
(CASE / 'notutf8.json').write_bytes(b'\xff\xfe{"text": "a"}')
(CASE / 'big.json').write_bytes(b'{"text": "' + b'a' * (16 * 1048576) + b'"}')

def ref(run_id, store, *extra, lock=True, inputs=GOOD, interpreter=PY):
    a = ['run', 'main.prm'] + (['--lock', 'primordial.lock'] if lock else [])
    if inputs is not None: a += ['--inputs', inputs]
    return a + ['--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json', *extra]

def nat(run_id, store, *extra, lock=True, inputs=GOOD):
    a = ['native'] + (['--lock', 'primordial.lock'] if lock else [])
    if inputs is not None: a += ['--inputs', inputs]
    return a + ['--store', str(store), '--run-id', run_id, '--capabilities', 'caps.json', *extra]

# (tag, expected code or None=record, extra args, inputs, run_id)
CASES = [
    ('fuel 0', 'E_BUDGET', ('--fuel', '0'), GOOD, 'job'),
    ('fuel -3', 'E_BUDGET', ('--fuel', '-3'), GOOD, 'job'),
    ('fuel abc', None, ('--fuel', 'abc'), GOOD, 'job'),
    ('depth 0', 'E_BUDGET', ('--depth-limit', '0'), GOOD, 'job'),
    ('depth 257', 'E_BUDGET', ('--depth-limit', '257'), GOOD, 'job'),
    ('depth -1', 'E_BUDGET', ('--depth-limit', '-1'), GOOD, 'job'),
    ('max-calls -1', None, ('--max-calls', '-1'), GOOD, 'job'),
    ('max-output-bytes -1', None, ('--max-output-bytes', '-1'), GOOD, 'job'),
    ('timeout 0', None, ('--timeout', '0'), GOOD, 'job'),
    ('timeout nan', None, ('--timeout', 'nan'), GOOD, 'job'),
    ('timeout inf', None, ('--timeout', 'inf'), GOOD, 'job'),
    ('run id with space', 'E_RUN_ID', (), GOOD, 'bad id'),
    ('run id 129 chars', 'E_RUN_ID', (), GOOD, 'a' * 129),
    ('run id leading dash', 'E_RUN_ID', (), GOOD, '-x'),
    ('inputs text:5', 'E_INPUT_TYPE', (), '{"text": 5}', 'job'),
    ('inputs extra field', 'E_INPUT', (), '{"text": "a", "extra": 1}', 'job'),
    ('inputs {}', 'E_INPUT', (), '{}', 'job'),
    ('inputs []', 'E_INPUT', (), '[]', 'job'),
    ('inputs text:null', 'E_INPUT_TYPE', (), '{"text": null}', 'job'),
    ('inputs text:["a"]', 'E_INPUT_TYPE', (), '{"text": ["a"]}', 'job'),
    ('inputs opaque handle', None, (), OPAQUE, 'job'),
    ('inputs not json', 'E_INPUT', (), 'not json', 'job'),
    ('inputs NaN literal', None, (), '{"text": NaN}', 'job'),
    ('inputs 17 MiB text', None, (), None, 'job'),  # via --input-file big.json
    ('input-file not utf-8', None, (), None, 'job'),
    ('input-file missing', None, (), None, 'job'),
    ('entry missing', None, ('--entry', 'nope'), GOOD, 'job'),
    ('fuel 0 + bad run id (order observation)', None, ('--fuel', '0'), GOOD, 'bad id'),
    ('fuel 0 + bad inputs (order observation)', None, ('--fuel', '0'), '{"text": 5}', 'job'),
    ('bad inputs + bad run id (order observation)', None, (), '{"text": 5}', 'bad id'),
]
codes = {}
for i, (tag, expected, extra, inputs, run_id) in enumerate(CASES):
    extra = list(extra)
    if tag.startswith('inputs 17 MiB'): extra += ['--input-file', str(CASE / 'big.json')]
    if tag.startswith('input-file not utf-8'): extra += ['--input-file', str(CASE / 'notutf8.json')]
    if tag.startswith('input-file missing'): extra += ['--input-file', str(CASE / 'absent.json')]
    row = {}
    for engine in ('reference', 'native'):
        for lock in (True, False):
            d = CASE / f'c{i}-{engine}-{"lock" if lock else "nolock"}'; d.mkdir(); st = d / 'store.sqlite'
            argv = (ref if engine == 'reference' else nat)(run_id, st, *extra, lock=lock, inputs=inputs)
            exp = {'returncode': 1, 'store_exists_after': False, 'dir_unchanged': True}
            if expected: exp['code'] = expected
            r = run(f'I{i} {tag} [{engine}, {"lock" if lock else "no lock"}] fresh path', argv, store=st, watch_dir=d, expect=exp)
            row[(engine, lock)] = r['code']
            if lock and expected not in ('E_RUN_ID',) and r['returncode'] == 1 and not st.exists() and run_id == 'job' and tag not in ('fuel 0 + bad inputs (order observation)',):
                ok = run(f'I{i} {tag} [{engine}] corrected invocation under the same id', (ref if engine == 'reference' else nat)('job', st), store=st, expect={'returncode': 0, 'status': 'complete'})
    codes[tag] = row
    check(f'I{i} {tag}: both engines, with and without lock, name one code', len(set(row.values())) == 1 and None not in row.values(), {str(k): v for k, v in row.items()})
# existing store: bytes unchanged, g_runs unchanged, on both engines
for engine in ('reference', 'native'):
    st = CASE / f'existing-{engine}.sqlite'
    run(f'E0 {engine}: mint ok', (ref if engine == 'reference' else nat)('ok', st), store=st, expect={'returncode': 0, 'status': 'complete'})
    for i, (tag, expected, extra, inputs, run_id) in enumerate(CASES):
        if inputs is None or 'observation' in tag: continue
        rid = run_id if run_id != 'job' else 'new'
        r = run(f'E{i} {tag} [{engine}] existing store', (ref if engine == 'reference' else nat)(rid, st, *extra, inputs=inputs), store=st,
                expect={'returncode': 1, 'bytes_unchanged': True, 'sidecars_after': []} | ({'code': expected} if expected else {}))
    db = sqlite3.connect(st); ids = [x[0] for x in db.execute('SELECT id FROM g_runs')]; db.close()
    check(f'E {engine}: g_runs still exactly [ok]', ids == ['ok'], ids)
# Python 3.15 spot checks
for tag, extra, inputs, expected in (('fuel 0', ['--fuel', '0'], GOOD, 'E_BUDGET'), ('text:5', [], '{"text": 5}', 'E_INPUT_TYPE'), ('[]', [], '[]', 'E_INPUT')):
    d = CASE / ('py315-' + tag.replace(' ', '_').replace(':', '')); d.mkdir(); st = d / 's.sqlite'
    run(f'P py3.15 {tag} fresh path', ref('job', st, *extra, inputs=inputs, interpreter=PY315), interpreter=PY315, store=st, watch_dir=d, expect={'returncode': 1, 'code': expected, 'store_exists_after': False, 'dir_unchanged': True})
# cross-engine: a reference rejection then native corrected (and vice versa) under the same id
d = CASE / 'cross'; d.mkdir(); st = d / 's.sqlite'
run('X1 reference text:5 fresh', ref('job', st, inputs='{"text": 5}'), store=st, expect={'returncode': 1, 'code': 'E_INPUT_TYPE', 'store_exists_after': False})
run('X1 native corrected same id', nat('job', st), store=st, expect={'returncode': 0, 'status': 'complete'})
run('X1 reference resumes what native minted (no lock)', ref('job', st, lock=False), store=st, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True})
st2 = d / 's2.sqlite'
run('X2 native text:5 fresh', nat('job', st2, inputs='{"text": 5}'), store=st2, expect={'returncode': 1, 'code': 'E_INPUT_TYPE', 'store_exists_after': False})
run('X2 reference corrected same id', ref('job', st2), store=st2, expect={'returncode': 0, 'status': 'complete'})
run('X2 native resumes (no lock)', nat('job', st2, lock=False), store=st2, expect={'returncode': 0, 'status': 'complete', 'bytes_unchanged': True})
print('\nCODE TABLE'); [print(f'  {t:45s} ref/lock={v[("reference", True)]!s:16s} ref/nolock={v[("reference", False)]!s:16s} nat/lock={v[("native", True)]!s:16s} nat/nolock={v[("native", False)]!s}') for t, v in codes.items()]
RESULTS.append({'label': 'code table', 'verdict': 'NOTE', 'detail': json.dumps({t: {str(k): v for k, v in row.items()} for t, row in codes.items()})})
save('inputs_o1_n3_results.json')
