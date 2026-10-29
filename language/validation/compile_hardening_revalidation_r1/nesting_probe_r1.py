"""Independent nesting-bound probe: own shapes, binary search for the largest accepted depth per interpreter,
boundary diagnostics compared across interpreters, far-past depths checked for explicit (not backstop) rejection."""
import json, os, subprocess, sys, tempfile, hashlib
from pathlib import Path
LANG = os.path.expanduser('~/Documents/primordial/language')
PY311 = os.path.expanduser('~/.local/bin/python3.11')
PY315 = os.path.expanduser('~/Documents/primordial/.venv/bin/python')
OUT = Path('/private/tmp/compile_hardening_scrutiny_r1/revalidation_r1/nesting')
OUT.mkdir(exist_ok=True)
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
ENV['PYTHONPATH'] = LANG
ENV['PRIMORDIAL_CARGO_TARGET_DIR'] = '/private/tmp/primordial-native-readiness/target'

def program(kind, n):
    head = 'module main;\nfn g<T>(x:T)->T{return x;}\n'
    if kind == 'sub_right':      # 1-(1-(1-(...)))  binary spine nested on the right through parentheses
        body, typ = '1-(' * n + '1' + ')' * n, 'I64'
    elif kind == 'match':        # match nested in the true arm
        body, typ = 'match true {true => ' * n + '1' + ', false => 0}' * n, 'I64'
    elif kind == 'if_let':       # if whose block binds the inner expression with let
        body, typ = 'if true {let a = ' * n + '1' + '; return a;} else {return 0;}' * n, 'I64'
    elif kind == 'index_right':  # xs[xs[xs[...0...]]] with a flat List<I64> type
        return head + 'task main(xs:List<I64>)->I64 effects[]{return ' + 'xs[' * n + '0' + ']' * n + ';}\n'
    elif kind == 'mul_paren':    # ((((1)*1)*1)*1): parentheses recursion on a left spine
        body, typ = '(' * n + '1' + ')*1' * n, 'I64'
    elif kind == 'flat_lets':    # breadth, not depth: n lets in one block
        lets = ''.join(f'let x{i} = {"1" if i == 0 else f"x{i-1}+1"};' for i in range(n))
        return head + 'task main()->I64 effects[]{' + lets + f'return x{n-1};}}\n'
    elif kind == 'type_record':
        return head + 'record R{f:' + 'List<' * n + 'I64' + '>' * n + '}\ntask main()->I64 effects[]{return 1;}\n'
    elif kind == 'type_let':
        return head + 'task main()->I64 effects[]{let v:' + 'List<' * n + 'I64' + '>' * n + ' = ' + '[' * n + ']' * n + ';return 1;}\n'
    elif kind == 'type_generic_call':
        body, typ = 'g<' + 'List<' * n + 'I64' + '>' * n + '>(' + '[' * n + ']' * n + ')', 'List<' * n + 'I64' + '>' * n
    else:
        raise ValueError(kind)
    return head + 'task main()->' + typ + ' effects[]{return ' + body + ';}\n'

def check(py, kind, n, workdir):
    path = workdir / f'{kind}-{n}.prm'
    path.write_text(program(kind, n))
    p = subprocess.run([py, '-m', 'primordial', 'check', str(path), '--json'], env=ENV, capture_output=True, text=True, timeout=120)
    try:
        data = json.loads(p.stdout)
    except ValueError:
        data = {'raw_stdout': p.stdout[-500:]}
    return p.returncode, data, p.stderr[-800:]

def summary(code, data, err):
    if code == 0:
        return {'exit': 0, 'status': data.get('status')}
    d = data.get('diagnostic', data)
    return {'exit': code, 'code': d.get('code'), 'message': d.get('message'), 'line': d.get('line'), 'column': d.get('column'),
            'module': d.get('module'), 'span': d.get('span'), 'stderr': err}

def main():
    shapes = ['sub_right', 'match', 'if_let', 'index_right', 'mul_paren', 'type_record', 'type_let', 'type_generic_call']
    results = {}
    with tempfile.TemporaryDirectory(dir='/private/tmp/compile_hardening_scrutiny_r1/revalidation_r1') as td:
        wd = Path(td)
        for kind in shapes:
            results[kind] = {}
            for label, py in (('py311', PY311), ('py315', PY315)):
                lo, hi = 1, 700   # largest accepted n in [lo, hi): assume 1 accepted, 700 rejected
                c, _, _ = check(py, kind, hi, wd)
                assert c != 0, (kind, hi, 'expected rejection at 700')
                while hi - lo > 1:
                    mid = (lo + hi) // 2
                    c, _, _ = check(py, kind, mid, wd)
                    if c == 0: lo = mid
                    else: hi = mid
                at = summary(*check(py, kind, lo, wd))
                past = summary(*check(py, kind, lo + 1, wd))
                far = {n: summary(*check(py, kind, n, wd)) for n in (700, 1500)}
                results[kind][label] = {'largest_accepted': lo, 'at_bound': at, 'one_past': past, 'far_past': far}
                print(kind, label, 'largest accepted', lo, '| one past:', past.get('code'), past.get('message'), 'span' if past.get('span') else 'NO SPAN', flush=True)
            a, b = results[kind]['py311'], results[kind]['py315']
            results[kind]['interpreters_agree'] = (a == b)
            if a != b: print('  DISAGREE', json.dumps(a), json.dumps(b))
        # breadth: 3000 flat lets must pass on both
        results['flat_lets_3000'] = {label: summary(*check(py, 'flat_lets', 3000, wd)) for label, py in (('py311', PY311), ('py315', PY315))}
        print('flat_lets 3000:', results['flat_lets_3000'])
    (OUT / 'nesting_results.json').write_text(json.dumps(results, indent=1))

if __name__ == '__main__':
    main()
