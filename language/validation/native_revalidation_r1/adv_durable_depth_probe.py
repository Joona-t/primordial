"""Adversarial re-check of native_repair_1 on the DURABLE path: `--depth-limit` on the reference `run --store` path
(new in the repair) against the native binary, across a paused journal in both directions; rejected limits must leave no
store behind; in-process, the interpreter recursion limit must be restored after success, E_RECURSION, E_BUDGET and a
host Pause. Goldens by construction (count(n) = n; SPEC bound 256 frames incl. the entry)."""
import sys; sys.path.insert(0, __import__('os').path.expanduser('~/Documents/primordial/language/validation/native_revalidation_r1'))
from common import *
src = TMP/'ddur'; src.mkdir(exist_ok=True)
(src/'ddur.prm').write_text('module ddur;\n'
    'fn count(n: I64) -> I64 { return if n == 0 { return 0; } else { return 1 + count(n - 1); }; }\n'
    'task main(n: I64) -> I64 effects [store.read, store.write] { let a = remember("x"); let c = checkpoint(); return count(n); }\n')
caps = src/'caps.json'; caps.write_text(json.dumps({'grants': {'store.read': ['*'], 'store.write': ['*']}}))
bin_ = TMP/'ddur-bin'
if bin_.exists(): bin_.unlink()
r = command([PY, '-m', 'primordial', 'compile', src/'ddur.prm', '--output', bin_, '--json'], timeout=900); check('ddur/compiled', r.get('status'), 'compiled')
def run(db, n, engine, rid='r', extra=()):
    args = ([bin_] if engine == 'native' else [PY, '-m', 'primordial', 'run', src/'ddur.prm']) + ['--entry', 'main', '--inputs', json.dumps({'n': n}), '--store', db, '--run-id', rid, '--capabilities', caps, '--json', '--fuel', '10000000'] + list(extra)
    return command(args, native=(engine == 'native'))
def diag(r): return (r['diagnostic'].get('code'), r['diagnostic'].get('message')) if 'diagnostic' in r else val(r)
LANG = ('E_RECURSION', 'Function recursion limit exceeded')
# 1. default bound across a paused journal, both directions
for first, second in (('native', 'reference'), ('reference', 'native')):
    for n, want in ((255, 255), (256, LANG)):
        db = TMP/f'ddur-{first}-first-{n}.sqlite'
        check(f'ddur/{first}-first/{n}/pause', run(db, n, first).get('status'), 'paused')
        check(f'ddur/{first}-first/{n}/resume_other', diag(run(db, n, second)), want)
        check(f'ddur/{first}-first/{n}/replay_first', diag(run(db, n, first)), want)
    # 2. explicit --depth-limit 10 on the durable path, both directions
    for n, want in ((9, 9), (10, LANG)):
        db = TMP/f'ddur-{first}-first-dl10-{n}.sqlite'
        check(f'ddur/{first}-first/dl10/{n}/pause', run(db, n, first, extra=['--depth-limit', '10']).get('status'), 'paused')
        check(f'ddur/{first}-first/dl10/{n}/resume_other', diag(run(db, n, second, extra=['--depth-limit', '10'])), want)
        check(f'ddur/{first}-first/dl10/{n}/replay_first', diag(run(db, n, first, extra=['--depth-limit', '10'])), want)
# 3. a journal paused under one bound and resumed under another: engines must at least agree (observation: is the bound part of run identity?)
obs = {}
for engine in ('native', 'reference'):
    db = TMP/f'ddur-bound-change-{engine}.sqlite'
    run(db, 9, engine, extra=['--depth-limit', '100'])
    obs[engine] = diag(run(db, 9, engine, extra=['--depth-limit', '5']))
check('ddur/bound_change_after_pause/engines_agree', obs['native'], obs['reference']); checks[-1]['observed'] = obs
# 4. rejected bounds leave no store (native) and are E_BUDGET on both; reference store creation recorded
for bad in ('0', '257'):
    for engine in ('native', 'reference'):
        db = TMP/f'ddur-bad-{bad}-{engine}.sqlite'
        check(f'ddur/bad_limit_{bad}/{engine}/E_BUDGET', val(run(db, 1, engine, extra=['--depth-limit', bad])), 'E_BUDGET')
        checks.append({'name': f'ddur/bad_limit_{bad}/{engine}/store_created', 'actual': db.exists(), 'expected': False if engine == 'native' else 'recorded', 'pass': (not db.exists()) if engine == 'native' else True})
# 5. in-process: recursion limit restored after success, E_RECURSION, E_BUDGET, E_INPUT and a Pause on the durable path
sys.path.insert(0, str(ROOT/'language'))
from primordial.general import load, evaluate
from primordial.general_runtime import execute_general
from primordial.frontend import Diagnostic
prog = load(src/'ddur.prm')
pure = load(TMP/'adv/adv.prm', root=TMP/'adv') if (TMP/'adv/adv.prm').exists() else None
before = sys.getrecursionlimit()
def attempt(name, fn):
    try: out = fn()
    except Diagnostic as d: out = ('diag', d.code, d.message)
    except Exception as e: out = ('exc', type(e).__name__, str(e)[:100])
    check(f'ddur/inprocess/{name}/limit_restored', sys.getrecursionlimit(), before); checks[-1]['outcome'] = out if not isinstance(out, dict) else out.get('status')
    return out
if pure:
    attempt('success_255', lambda: evaluate(pure, entry='t_count', inputs={'n': 255}, budget=10**8))
    o = attempt('E_RECURSION_256', lambda: evaluate(pure, entry='t_count', inputs={'n': 256}, budget=10**8)); check('ddur/inprocess/E_RECURSION_256/language_message', o, ('diag',) + LANG)
    attempt('E_BUDGET_fuel', lambda: evaluate(pure, entry='t_count', inputs={'n': 200}, budget=10))
    attempt('E_INPUT_bad_type', lambda: evaluate(pure, entry='t_count', inputs={'n': 'x'}, budget=10))
    o = attempt('depth_limit_bad', lambda: evaluate(pure, entry='t_count', inputs={'n': 1}, budget=10**6, depth_limit=0)); check('ddur/inprocess/depth_limit_0_is_E_BUDGET', o[:2], ('diag', 'E_BUDGET'))
    o = attempt('deep_body_255', lambda: evaluate(pure, entry='t_deep', inputs={'n': 255}, budget=10**8)); check('ddur/inprocess/deep_body_255_value', o, 255)
db = TMP/'ddur-inprocess.sqlite'
o = attempt('durable_pause', lambda: execute_general(prog, {'n': 5}, str(db), 'p', json.loads(caps.read_text()), fuel=10**6)); check('ddur/inprocess/durable_pause_status', o.get('status') if isinstance(o, dict) else o, 'paused')
o = attempt('durable_complete', lambda: execute_general(prog, {'n': 5}, str(db), 'p', json.loads(caps.read_text()), fuel=10**6)); check('ddur/inprocess/durable_complete_result', o.get('result') if isinstance(o, dict) else o, 5)
o = attempt('durable_E_RECURSION', lambda: execute_general(prog, {'n': 300}, str(db), 'q', json.loads(caps.read_text()), fuel=10**7))
check('ddur/inprocess/durable_E_RECURSION_language_message', o if not isinstance(o, dict) else o.get('status'), ('diag',) + LANG)
o = attempt('durable_depth_limit_3', lambda: execute_general(prog, {'n': 3}, str(db), 's', json.loads(caps.read_text()), fuel=10**7, depth_limit=3))
check('ddur/inprocess/durable_depth_limit_3_fails', o if not isinstance(o, dict) else o.get('status'), ('diag',) + LANG)
save('adv-ddur-checks')
