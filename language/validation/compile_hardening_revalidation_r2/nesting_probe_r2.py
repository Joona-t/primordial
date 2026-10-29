"""Round-2 nesting-bound probe with shapes not used by the lane or by round 1: unary spines with and without
parentheses, nested generic calls, nested list literals, alternating if/parentheses, right-nested && through
parentheses, left-nested indexing, and a type annotation on a fn parameter. For each shape and interpreter: binary
search for the largest accepted depth, the diagnostic one past it, and far-past depths (700, 2000) which must be the
explicit E_LIMIT with a span and an empty stderr (never a RecursionError backstop). Both interpreters must agree."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
LANG = os.path.expanduser('~/Documents/primordial/language')
PY311 = os.path.expanduser('~/.local/bin/python3.11')
PY315 = os.path.expanduser('~/Documents/primordial/.venv/bin/python')
OUT = Path('/private/tmp/compile_hardening_scrutiny_r1/revalidation_r2/nesting'); OUT.mkdir(exist_ok=True)
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
ENV['PYTHONPATH'] = LANG
ENV['PRIMORDIAL_CARGO_TARGET_DIR'] = '/private/tmp/primordial-native-readiness/target'

def program(kind, n):
    head = 'module main;\nfn g<T>(x:T)->T{return x;}\nfn h(x:I64)->I64{return x;}\n'
    if kind == 'neg_paren':        # -(-(-(1)))
        body, typ = '-(' * n + '1' + ')' * n, 'I64'
    elif kind == 'not_chain':      # !!!!true  (unary spine, no parentheses)
        body, typ = '!' * n + 'true', 'Bool'
    elif kind == 'call_nested':    # h(h(h(1))) (non-generic; g needs explicit type args)
        body, typ = 'h(' * n + '1' + ')' * n, 'I64'
    elif kind == 'list_nested':    # [[[[1]]]] bound to a let without annotation
        return head + 'task main()->I64 effects[]{let v = ' + '[' * n + '1' + ']' * n + ';return 1;}\n'
    elif kind == 'if_paren_alt':   # if true {return ( if true {return ( ... );} else {return 0;} );} else {return 0;}
        body, typ = 'if true {return (' * n + '1' + ');} else {return 0;}' * n, 'I64'
    elif kind == 'and_right':      # true && (true && (true && ...))
        body, typ = 'true && (' * n + 'true' + ')' * n, 'Bool'
    elif kind == 'index_left':     # xs[0][0][0]... on List<List<...<I64>>>
        return head + 'task main(xs:' + 'List<' * n + 'I64' + '>' * n + ')->I64 effects[]{return xs' + '[0]' * n + ';}\n'
    elif kind == 'type_fn_param':  # fn h(x: List<List<...>>) -> I64
        return head + 'fn h(x:' + 'List<' * n + 'I64' + '>' * n + ')->I64{return 1;}\ntask main()->I64 effects[]{return 1;}\n'
    else:
        raise ValueError(kind)
    return head + 'task main()->' + typ + ' effects[]{return ' + body + ';}\n'

def check(py, kind, n, workdir):
    path = workdir / f'{kind}-{n}.prm'
    path.write_text(program(kind, n))
    p = subprocess.run([py, '-m', 'primordial', 'check', str(path), '--json'], env=ENV, capture_output=True, text=True, timeout=300)
    try:
        data = json.loads(p.stdout)
    except ValueError:
        data = {'raw_stdout': p.stdout[-500:]}
    return p.returncode, data, p.stderr[-800:]

def summary(code, data, err):
    if code == 0:
        return {'exit': 0, 'status': data.get('status'), 'stderr_empty': err == ''}
    d = data.get('diagnostic', data)
    return {'exit': code, 'code': d.get('code'), 'message': d.get('message'), 'line': d.get('line'), 'column': d.get('column'),
            'module': d.get('module'), 'span': d.get('span'), 'stderr_empty': err == '', 'stderr': err[-300:]}

def main():
    shapes = ['neg_paren', 'not_chain', 'call_nested', 'list_nested', 'if_paren_alt', 'and_right', 'index_left', 'type_fn_param']
    results = {}
    with tempfile.TemporaryDirectory(dir='/private/tmp/compile_hardening_scrutiny_r1/revalidation_r2') as td:
        wd = Path(td)
        for kind in shapes:
            results[kind] = {}
            for label, py in (('py311', PY311), ('py315', PY315)):
                lo, hi = 1, 700
                c, d0, e0 = check(py, kind, hi, wd)
                assert c != 0, (kind, hi, 'expected rejection at 700', d0)
                c, d1, e1 = check(py, kind, lo, wd)
                if c != 0:
                    print(kind, label, 'SHAPE INVALID at depth 1 (probe error, not a product finding):', summary(c, d1, e1), flush=True)
                    results[kind][label] = {'shape_invalid_at_1': summary(c, d1, e1)}
                    continue
                while hi - lo > 1:
                    mid = (lo + hi) // 2
                    c, _, _ = check(py, kind, mid, wd)
                    if c == 0: lo = mid
                    else: hi = mid
                at = summary(*check(py, kind, lo, wd))
                past = summary(*check(py, kind, lo + 1, wd))
                far = {n: summary(*check(py, kind, n, wd)) for n in (700, 2000)}
                results[kind][label] = {'largest_accepted': lo, 'at_bound': at, 'one_past': past, 'far_past': far}
                print(kind, label, 'largest accepted', lo, '| one past:', past.get('code'), past.get('message'),
                      'span' if past.get('span') else 'NO SPAN', '| far:', {n: (f.get('code'), f.get('message'), f.get('stderr_empty')) for n, f in far.items()}, flush=True)
            a, b = results[kind]['py311'], results[kind]['py315']
            results[kind]['interpreters_agree'] = (a == b)
            if a != b: print('  DISAGREE', json.dumps(a), json.dumps(b))
    (OUT / 'nesting_results_r2.json').write_text(json.dumps(results, indent=1))
    print('all shapes agree across interpreters:', all(results[k]['interpreters_agree'] for k in shapes))

if __name__ == '__main__':
    main()
