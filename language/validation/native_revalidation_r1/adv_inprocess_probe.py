"""Supersedes the in-process section of adv_durable_depth_probe.py, whose four in-process checks failed on a validator API
misuse (a dict was passed where execute_general needs a Capabilities object; retained in adv-ddur-checks.json).
(1) interpreter recursion limit restored after success, E_RECURSION, E_BUDGET, E_INPUT, a durable Pause, completion;
(2) a run id whose first attempt was rejected for an out-of-range --depth-limit: what the store holds and whether the same
run id with the same inputs can proceed on both engines (observation following adv-ddur-checks' store_created rows)."""
import sys; sys.path.insert(0, __import__('os').path.expanduser('~/Documents/primordial/language/validation/native_revalidation_r1'))
from common import *
sys.path.insert(0, str(ROOT/'language'))
from primordial.general import load, evaluate
from primordial.general_runtime import execute_general
from primordial.capabilities import Capabilities
from primordial.frontend import Diagnostic
src = TMP/'ddur'; prog = load(src/'ddur.prm'); pure = load(TMP/'adv/adv.prm', root=TMP/'adv')
caps_obj = Capabilities(grants={'store.read': ['*'], 'store.write': ['*']})
LANG = ('E_RECURSION', 'Function recursion limit exceeded')
before = sys.getrecursionlimit()
def attempt(name, fn):
    try: out = fn()
    except Diagnostic as d: out = ('diag', d.code, d.message)
    except Exception as e: out = ('exc', type(e).__name__, str(e)[:100])
    check(f'inproc/{name}/limit_restored', sys.getrecursionlimit(), before); checks[-1]['outcome'] = out if not isinstance(out, dict) else {k: out.get(k) for k in ('status', 'result')}
    return out
check('inproc/success_255', attempt('success_255', lambda: evaluate(pure, entry='t_count', inputs={'n': 255}, budget=10**8)), 255)
check('inproc/E_RECURSION_256', attempt('E_RECURSION_256', lambda: evaluate(pure, entry='t_count', inputs={'n': 256}, budget=10**8)), ('diag',) + LANG)
check('inproc/E_BUDGET_fuel', attempt('E_BUDGET_fuel', lambda: evaluate(pure, entry='t_count', inputs={'n': 200}, budget=10))[:2], ('diag', 'E_BUDGET'))
check('inproc/E_INPUT_bad_type', attempt('E_INPUT_bad_type', lambda: evaluate(pure, entry='t_count', inputs={'n': 'x'}, budget=10))[:2], ('diag', 'E_INPUT_TYPE'))
check('inproc/depth_limit_0_is_E_BUDGET', attempt('depth_limit_bad', lambda: evaluate(pure, entry='t_count', inputs={'n': 1}, budget=10**6, depth_limit=0))[:2], ('diag', 'E_BUDGET'))
check('inproc/deep_body_255', attempt('deep_body_255', lambda: evaluate(pure, entry='t_deep', inputs={'n': 255}, budget=10**8)), 255)
check('inproc/deep_body_256', attempt('deep_body_256', lambda: evaluate(pure, entry='t_deep', inputs={'n': 256}, budget=10**8)), ('diag',) + LANG)
db = TMP/'ddur-inprocess.sqlite'
o = attempt('durable_pause', lambda: execute_general(prog, {'n': 5}, str(db), 'p', caps_obj, fuel=10**6)); check('inproc/durable_pause_status', o.get('status') if isinstance(o, dict) else o, 'paused')
o = attempt('durable_complete', lambda: execute_general(prog, {'n': 5}, str(db), 'p', caps_obj, fuel=10**6)); check('inproc/durable_complete_result', o.get('result') if isinstance(o, dict) else o, 5)
o = attempt('durable_E_RECURSION_pause', lambda: execute_general(prog, {'n': 300}, str(db), 'q', caps_obj, fuel=10**7)); check('inproc/durable_E_RECURSION_first_pauses', o.get('status') if isinstance(o, dict) else o, 'paused')
o = attempt('durable_E_RECURSION', lambda: execute_general(prog, {'n': 300}, str(db), 'q', caps_obj, fuel=10**7)); check('inproc/durable_E_RECURSION_language_message', o if not isinstance(o, dict) else o.get('status'), ('diag',) + LANG)
o = attempt('durable_depth_limit_3_pause', lambda: execute_general(prog, {'n': 3}, str(db), 's', caps_obj, fuel=10**7, depth_limit=3))
o = attempt('durable_depth_limit_3', lambda: execute_general(prog, {'n': 3}, str(db), 's', caps_obj, fuel=10**7, depth_limit=3)); check('inproc/durable_depth_limit_3_fails', o if not isinstance(o, dict) else o.get('status'), ('diag',) + LANG)
o = attempt('durable_depth_limit_4_pause', lambda: execute_general(prog, {'n': 3}, str(db), 't', caps_obj, fuel=10**7, depth_limit=4))
o = attempt('durable_depth_limit_4', lambda: execute_general(prog, {'n': 3}, str(db), 't', caps_obj, fuel=10**7, depth_limit=4)); check('inproc/durable_depth_limit_4_completes', o.get('result') if isinstance(o, dict) else o, 3)
# (2) rejected --depth-limit on the CLI durable path leaves a g_runs row (seen in adv-ddur-checks); same run id, same inputs afterwards?
bin_ = TMP/'ddur-bin'; capsf = src/'caps.json'
def run(db, n, engine, rid='r', extra=()):
    args = ([bin_] if engine == 'native' else [PY, '-m', 'primordial', 'run', src/'ddur.prm']) + ['--entry', 'main', '--inputs', json.dumps({'n': n}), '--store', db, '--run-id', rid, '--capabilities', capsf, '--json'] + list(extra)
    return command(args, native=(engine == 'native'))
for engine in ('native', 'reference'):
    db = TMP/f'ddur-rejected-then-valid-{engine}.sqlite'
    check(f'inproc/rejected_limit/{engine}/E_BUDGET', val(run(db, 1, engine, extra=['--depth-limit', '0'])), 'E_BUDGET')
    checks.append({'name': f'inproc/rejected_limit/{engine}/store_rows', 'actual': {'g_runs': rows(db, 'select count(*) from g_runs')[0][0], 'g_events': rows(db, 'select count(*) from g_events')[0][0], 'artifacts': rows(db, 'select count(*) from artifacts')[0][0]} if db.exists() else 'no store', 'expected': 'recorded', 'pass': True})
    check(f'inproc/rejected_limit/{engine}/same_id_same_input_pauses', run(db, 1, engine).get('status'), 'paused')
    check(f'inproc/rejected_limit/{engine}/then_completes_other_engine', val(run(db, 1, 'reference' if engine == 'native' else 'native')), 1)
    check(f'inproc/rejected_limit/{engine}/fuel0_also_E_BUDGET', val(run(db, 1, engine, rid='f', extra=['--fuel', '0'])), 'E_BUDGET')
    check(f'inproc/rejected_limit/{engine}/fuel0_left_run_row', rows(db, "select count(*) from g_runs where run_id='f'" ) if 'run_id' in [c[1] for c in rows(db, 'pragma table_info(g_runs)')] else rows(db, 'select count(*) from g_runs'), [(1,)] if 'run_id' in [c[1] for c in rows(db, 'pragma table_info(g_runs)')] else [(2,)])
save('adv-inprocess-checks')
