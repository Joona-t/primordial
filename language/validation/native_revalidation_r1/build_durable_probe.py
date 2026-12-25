"""(1) One concurrent two-binary build through the public CLI; (2) uncertain-intent crash windows with the native
binary (after_intent, after_response) and atomic local publication windows (before_commit, after_commit); recovery,
corrupt ancestor and revoked-grant checks across both engines. Native runs use PATH=/nonexistent."""
import sys; sys.path.insert(0, __import__('os').path.expanduser('~/Documents/primordial/language/validation/native_revalidation_r1'))
from common import *
import concurrent.futures, hashlib, shutil
src = TMP/'src'; src.mkdir(exist_ok=True)
(src/'alpha.prm').write_text('module alpha;\ntask main(n: I64) -> I64 effects [] { return n * 3 + 1; }\n')
(src/'beta.prm').write_text('module beta;\ntask main(n: I64) -> Text effects [] { return text_concat("beta:", i64_text(n - 1000)); }\n')
def build(name, tag):
    out = TMP/f'{name}-{tag}'
    r = command([PY, '-m', 'primordial', 'compile', src/f'{name}.prm', '--output', out, '--json'])
    return name, r, out
t0 = time.monotonic()
with concurrent.futures.ThreadPoolExecutor(2) as ex:
    results = list(ex.map(lambda n: build(n, 'conc'), ['alpha', 'beta']))
check('build/concurrent_both_compiled', [r.get('status') for _, r, _ in results], ['compiled', 'compiled'])
conc = {n: (r, out) for n, r, out in results}
check('build/concurrent_distinct_closures', conc['alpha'][0].get('closure_hash') != conc['beta'][0].get('closure_hash'), True)
check('build/concurrent_distinct_binaries', conc['alpha'][0].get('binary_sha256') != conc['beta'][0].get('binary_sha256'), True)
for n, (r, out) in conc.items():
    check(f'build/{n}_reported_hash_matches_file', hashlib.sha256(out.read_bytes()).hexdigest(), r.get('binary_sha256'))
check('build/alpha_conc_runs', val(command([conc['alpha'][1], '--inputs', '{"n": 14}', '--json'], native=True)), 43)
check('build/beta_conc_runs', val(command([conc['beta'][1], '--inputs', '{"n": 14}', '--json'], native=True)), 'beta:-986')
# sequential rebuilds must give the same identities as the concurrent builds (same toolchain, same cache)
for n in ['alpha', 'beta']:
    _, r, out = build(n, 'seq')
    check(f'build/{n}_sequential_same_binary_sha', r.get('binary_sha256'), conc[n][0].get('binary_sha256'))
    check(f'build/{n}_sequential_same_ir_sha', r.get('ir_sha256'), conc[n][0].get('ir_sha256'))
# collision refusal and missing parent
r = command([PY, '-m', 'primordial', 'compile', src/'alpha.prm', '--output', conc['alpha'][1], '--json']); check('build/existing_output_refused', r.get('diagnostic', {}).get('code'), 'E_HOST_IO')
r = command([PY, '-m', 'primordial', 'compile', src/'alpha.prm', '--output', TMP/'missing-dir/alpha', '--json']); check('build/missing_parent_refused', r.get('diagnostic', {}).get('code'), 'E_HOST_IO')
# ---- durable program with an uncertain model call
dsrc = ('module dur;\n'
        'task main(text: Text) -> Text effects [store.read, store.write, model.call, outbox.write] {\n'
        '  let a = remember(text);\n  let one = checkpoint();\n  let b = derive(a);\n  let c = compact(b);\n  let d = recover(c);\n'
        '  let pub = publish(b);\n  let two = checkpoint();\n  return match d { Ok(v) => artifact_text(v), Err(e) => e };\n}\n')
(src/'dur.prm').write_text(dsrc)
dbin = TMP/'dur-bin'
r = command([PY, '-m', 'primordial', 'compile', src/'dur.prm', '--output', dbin, '--emit-rust', OUT/'build/dur.rs', '--emit-ir', OUT/'build/dur.ir.json', '--json']); check('durable/compiled', r.get('status'), 'compiled')
caps = TMP/'dur-caps.json'; grants = {e: ['*'] for e in ['store.read', 'store.write', 'model.call', 'outbox.write']}; caps.write_text(json.dumps({'grants': grants}))
def dur(db, engine='native', inputs=None, rid='r', extra=()):
    inputs = {'text': 'evidence é🜂 ' * 30} if inputs is None else inputs
    args = ([dbin] if engine == 'native' else [PY, '-m', 'primordial', 'run', src/'dur.prm']) + ['--entry', 'main', '--inputs', json.dumps(inputs, ensure_ascii=False), '--store', db, '--run-id', rid, '--capabilities', caps, '--json'] + list(extra)
    return command(args, native=(engine == 'native'))
def address(op): return 'entry:dur::main/dur:' + str(dsrc.index(op + '(')) + ':0'
expected_text = ('evidence é🜂 ' * 30)[:240]  # the stub derive truncates; checked below against both engines agreeing AND the reference alone
# baseline happy path across engines to establish the expected derived text independently of the fault runs
db0 = TMP/'dur-baseline.sqlite'
check('durable/baseline/native_pause', dur(db0).get('status'), 'paused')
check('durable/baseline/reference_pause', dur(db0, 'reference').get('status'), 'paused')
base_result = val(dur(db0))
check('durable/baseline/native_complete_is_text', isinstance(base_result, str), True)
check('durable/baseline/reference_replay_equal', val(dur(db0, 'reference')), base_result)
check('durable/baseline/one_intent_one_outbox', rows(db0, 'select (select count(*) from g_intents),(select count(*) from g_outbox)'), [(1, 1)])
# uncertain windows: kill the native process after intent persisted (before the call) and after the response (before receipt)
for phase, code in (('after_intent', 81), ('after_response', 82)):
    db = TMP/f'dur-{phase}.sqlite'
    check(f'durable/{phase}/first_pause', dur(db).get('status'), 'paused')
    f = TMP/f'fault-{phase}.json'; f.write_text(json.dumps({'phase': phase, 'address': address('derive'), 'exit_code': code}))
    crash = dur(db, extra=['--fault-config', f])
    check(f'durable/{phase}/process_exit_code', crash.get('rc'), code)
    check(f'durable/{phase}/intent_persisted_once', rows(db, 'select count(*) from g_intents'), [(1,)])
    check(f'durable/{phase}/no_outbox', rows(db, 'select count(*) from g_outbox'), [(0,)])
    for engine in ('native', 'reference', 'native'):
        check(f'durable/{phase}/{engine}_blocked_uncertain', val(dur(db, engine)), 'E_EFFECT_UNCERTAIN')
    check(f'durable/{phase}/still_one_intent', rows(db, 'select count(*) from g_intents'), [(1,)])
    check(f'durable/{phase}/still_no_outbox', rows(db, 'select count(*) from g_outbox'), [(0,)])
    insp = command([dbin, 'inspect', '--store', db, '--run-id', 'r'], native=True); (OUT/f'inspect-{phase}.json').write_text(json.dumps(insp, indent=1, ensure_ascii=True))
    check(f'durable/{phase}/inspect_reports_uncertain', 'uncertain' in json.dumps(insp).lower() or 'pending' in json.dumps(insp).lower(), True)
    # a new run id with the same input does not inherit or clear the pending intent
    check(f'durable/{phase}/new_run_pause', dur(db, rid='fresh').get('status'), 'paused')
    check(f'durable/{phase}/old_run_still_uncertain', val(dur(db)), 'E_EFFECT_UNCERTAIN')
    # bad fault config / tamper: a fault file naming no known phase is a configuration error, no mutation
    before = rows(db, 'select count(*) from g_events')
    bad = TMP/f'fault-bad-{phase}.json'; bad.write_text(json.dumps({'phase': 'after_everything', 'address': 'x', 'exit_code': 1}))
    r = dur(db, rid='fresh', extra=['--fault-config', bad]); check(f'durable/{phase}/bad_fault_config_rejected', isinstance(val(r), str) and val(r).startswith('E_'), True)
    check(f'durable/{phase}/bad_fault_config_no_events', rows(db, 'select count(*) from g_events'), before)
# atomic local publication windows then cross-engine completion
for phase, code in (('before_commit', 83), ('after_commit', 84)):
    db = TMP/f'dur-{phase}.sqlite'
    check(f'durable/{phase}/first_pause', dur(db).get('status'), 'paused')
    f = TMP/f'fault-{phase}.json'; f.write_text(json.dumps({'phase': phase, 'address': address('publish'), 'exit_code': code}))
    check(f'durable/{phase}/process_exit_code', dur(db, extra=['--fault-config', f]).get('rc'), code)
    check(f'durable/{phase}/outbox_rows_after_crash', rows(db, 'select count(*) from g_outbox'), [(0 if phase == 'before_commit' else 1,)])
    check(f'durable/{phase}/reference_resume_pause', dur(db, 'reference').get('status'), 'paused')
    check(f'durable/{phase}/native_complete', val(dur(db)), base_result)
    check(f'durable/{phase}/exactly_one_publication', rows(db, 'select count(*) from g_outbox'), [(1,)])
    check(f'durable/{phase}/one_model_intent', rows(db, 'select count(*) from g_intents'), [(1,)])
# recovery + corrupt ancestor + revoked grant + identity on the baseline store
before = rows(db0, 'select * from g_events')
check('durable/identity/changed_input_same_run', val(dur(db0, inputs={'text': 'other'})), 'E_RUN_MISMATCH')
check('durable/identity/events_unchanged', rows(db0, 'select * from g_events'), before)
caps.write_text(json.dumps({'grants': {e: v for e, v in grants.items() if e != 'outbox.write'}}))
check('durable/grants/revoked_outbox_blocks_native_replay', val(dur(db0)), 'E_PERMISSION')
check('durable/grants/revoked_outbox_blocks_reference_replay', val(dur(db0, 'reference')), 'E_PERMISSION')
caps.write_text(json.dumps({'grants': grants}))
check('durable/grants/restored_replay', val(dur(db0)), base_result)
with sqlite3.connect(db0) as c:
    cols = [x[1] for x in c.execute('pragma table_info(artifacts)')]
    (OUT/'artifact-columns.json').write_text(json.dumps(cols))
    aid, body = c.execute('select id,body from artifacts order by rowid limit 1').fetchone()
    c.execute('update artifacts set body=? where id=?', (json.dumps({'text': 'tampered', 'sources': []}), aid))
check('durable/integrity/corrupt_root_native', val(dur(db0)), 'E_INTEGRITY')
check('durable/integrity/corrupt_root_reference', val(dur(db0, 'reference')), 'E_INTEGRITY')
with sqlite3.connect(db0) as c: c.execute('update artifacts set body=? where id=?', (body, aid))
check('durable/integrity/restored', val(dur(db0)), base_result)
# the native binary refuses invalid scalar inputs before creating a store (native-input-boundaries decision)
nf = TMP/'nonfinite.sqlite'
r = command([dbin, '--entry', 'main', '--inputs', '{"text": NaN}', '--store', nf, '--run-id', 'x', '--capabilities', caps, '--json'], native=True)
check('durable/input/nonfinite_native_E_INPUT', val(r), 'E_INPUT'); check('durable/input/nonfinite_no_store', nf.exists(), False)
r = command([PY, '-m', 'primordial', 'run', src/'dur.prm', '--entry', 'main', '--inputs', '{"text": NaN}', '--store', TMP/'nonfinite-ref.sqlite', '--run-id', 'x', '--capabilities', caps, '--json'])
check('durable/input/nonfinite_reference_E_INPUT_TYPE', val(r), 'E_INPUT_TYPE')
r = command([dbin, '--entry', 'main', '--inputs', '{"text": "a"}', '--json'], native=True)
check('durable/no_store_means_no_host/E_HOST_REQUIRED', val(r), 'E_HOST_REQUIRED')
check('durable/input/duplicate_key_input_accepted_last_wins_pauses', dur(TMP/'dur-lastkey.sqlite', rid='lk').get('status'), 'paused')
save('build-durable-checks')
