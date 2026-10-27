"""Exact recursion-depth boundary on both engines for the validator program pure.prm (task recurse(n) -> count(n), a
plain self-recursive function): the smallest n at which each engine stops with E_RECURSION, found by bisection."""
import sys; sys.path.insert(0, __import__('os').path.expanduser('~/Documents/primordial/language/validation/native_revalidation_r1'))
from common import *
src = TMP/'pure'; bin_ = TMP/'pure-bin'
def run(n, engine, extra=()):
    args = ([bin_] if engine == 'native' else [PY, '-m', 'primordial', 'run', src/'pure.prm', '--root', src]) + ['--entry', 'recurse', '--inputs', json.dumps({'n': n}), '--json', '--fuel', '10000000'] + list(extra)
    return val(command(args, native=(engine == 'native')))
out = {}
for engine in ('native', 'reference'):
    lo, hi = 1, 400  # recurse(lo) must succeed, recurse(hi) must fail
    assert run(lo, engine) == lo, engine
    assert run(hi, engine) == 'E_RECURSION', (engine, run(hi, engine))
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if run(mid, engine) == mid: lo = mid
        else: hi = mid
    out[engine] = {'largest_ok_n': lo, 'smallest_failing_n': hi, 'failing_value': run(hi, engine)}
    print(engine, out[engine], flush=True)
check('depth/native_boundary', out['native']['smallest_failing_n'], 256)  # expected from SPEC: depth limit 256 counts function frames; recurse + count(255) = 256 frames
check('depth/reference_boundary', out['reference']['smallest_failing_n'], 256)
check('depth/engines_agree_on_boundary', out['native']['smallest_failing_n'], out['reference']['smallest_failing_n'])
# explicit native depth limits
for d in (1, 2, 10, 256):
    check(f'depth/native_depth_limit_{d}_fails_at_{d}', run(d, 'native', ['--depth-limit', str(d)]), 'E_RECURSION')
    check(f'depth/native_depth_limit_{d}_ok_at_{d-1}' if d > 1 else 'depth/native_depth_limit_1_ok_at_0', run(d - 1, 'native', ['--depth-limit', str(d)]), d - 1)
check('depth/native_depth_limit_257_rejected', run(1, 'native', ['--depth-limit', '257']), 'E_BUDGET')
check('depth/native_depth_limit_0_rejected', run(1, 'native', ['--depth-limit', '0']), 'E_BUDGET')
checks.append({'name': 'depth/boundaries', 'actual': out, 'expected': 'equal', 'pass': out['native']['smallest_failing_n'] == out['reference']['smallest_failing_n']})
save('depth-checks')
