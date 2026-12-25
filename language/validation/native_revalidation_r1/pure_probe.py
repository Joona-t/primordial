"""Fresh reference/native parity probe on a validator-written program: checked I64 arithmetic at the boundaries,
Unicode scalar semantics, list bounds, nested matches and list patterns, generics with expanding recursion,
a second module, fuel and depth limits. Goldens are computed here in Python from the SPEC-v1 semantics,
not taken from either engine. Native runs with PATH=/nonexistent."""
import sys; sys.path.insert(0, __import__('os').path.expanduser('~/Documents/primordial/language/validation/native_revalidation_r1'))
from common import *
src = TMP/'pure'; src.mkdir(exist_ok=True)
(src/'helper.prm').write_text('''module helper;
record Pair<T> { first: T, second: T }
union Tree<T> { Leaf, Node(T, List<Tree<T>>) }
fn depth<T>(t: Tree<T>) -> I64 {
  return match t { Leaf() => 0, Node(v, kids) => 1 + max_depth<T>(kids) };
}
fn max_depth<T>(ts: List<Tree<T>>) -> I64 {
  return match ts { [] => 0, [h, ..rest] => bigger(depth<T>(h), max_depth<T>(rest)) };
}
fn bigger(a: I64, b: I64) -> I64 { return if a > b { return a; } else { return b; }; }
fn wrap<T>(xs: List<T>, n: I64) -> I64 {
  return if n <= 0 { return list_len<T>(xs); } else { return wrap<List<T>>([xs], n - 1); };
}
fn swap<T>(p: Pair<T>) -> Pair<T> { return Pair<T> { first: p.second, second: p.first }; }
''')
(src/'pure.prm').write_text('''module pure;
import helper;
union Op { Add, Sub, Mul, Div, Rem, Neg }
fn apply(op: Op, a: I64, b: I64) -> I64 {
  return match op { Add() => a + b, Sub() => a - b, Mul() => a * b, Div() => a / b, Rem() => a % b, Neg() => -a };
}
task arith(op: Op, a: I64, b: I64) -> I64 effects [] { return apply(op, a, b); }
task compare(a: Text, b: Text) -> List<Bool> effects [] { return [a < b, a == b, a > b, a <= b, a >= b, a != b]; }
task textinfo(t: Text) -> List<I64> effects [] { return [text_len(t), list_len<Text>(text_split(t, " ")), text_len(text_concat(t, t))]; }
task bounds(xs: List<I64>, i: I64) -> I64 effects [] { return xs[i]; }
task safe_get(xs: List<I64>, i: I64) -> Outcome<I64> effects [] { return list_get<I64>(xs, i); }
task shortcircuit(a: Bool, xs: List<I64>) -> Bool effects [] { return a || xs[99] == 0; }
task shortcircuit_and(a: Bool, xs: List<I64>) -> Bool effects [] { return a && xs[99] == 0; }
task nested(o: Outcome<Outcome<List<I64>>>) -> I64 effects [] {
  return match o { Err(e) => -1, Ok(inner) => match inner { Err(e) => -2, Ok(xs) => match xs { [] => 0, [h, ..t] => h * 100 + list_len<I64>(t) } } };
}
task tree(t: helper::Tree<Text>) -> I64 effects [] { return helper::depth<Text>(t); }
task expand(n: I64) -> I64 effects [] { return helper::wrap<I64>([1, 2, 3], n); }
task pair(p: helper::Pair<Text>) -> helper::Pair<Text> effects [] { return helper::swap<Text>(p); }
fn count(n: I64) -> I64 { return if n == 0 { return 0; } else { return 1 + count(n - 1); }; }
task recurse(n: I64) -> I64 effects [] { return count(n); }
task parse(t: Text) -> Outcome<I64> effects [] { return parse_i64(t); }
''')
bin_ = TMP/'pure-bin'
for stale in (bin_, OUT/'build/pure.ir.json', OUT/'build/pure.rs'):
    if stale.exists(): stale.unlink()  # the compiler refuses existing outputs; run 1 (retained log) used code names from memory instead of SPEC-v1.md 98/101/105
r = command([PY, '-m', 'primordial', 'compile', src/'pure.prm', '--root', src, '--output', bin_, '--emit-ir', OUT/'build/pure.ir.json', '--emit-rust', OUT/'build/pure.rs', '--json'])
check('pure/compiled', r.get('status'), 'compiled')
def run(entry, inputs, engine, extra=()):
    inp = json.dumps(inputs, ensure_ascii=False)
    args = ([bin_] if engine == 'native' else [PY, '-m', 'primordial', 'run', src/'pure.prm', '--root', src]) + ['--entry', entry, '--inputs', inp, '--json'] + list(extra)
    return command(args, native=(engine == 'native'))
def both(name, entry, inputs, want, extra=()):
    for e in ('native', 'reference'):
        check(f'pure/{name}/{e}', val(run(entry, inputs, e, extra)), want)
def op(t): return union('pure::Op', t)
MAX, MIN = 2**63-1, -2**63
# checked arithmetic goldens from the surface catalog
for name, o, a, b, want in [('max_plus_1', 'Add', MAX, 1, 'E_OVERFLOW'), ('min_minus_1', 'Sub', MIN, 1, 'E_OVERFLOW'), ('min_div_neg1', 'Div', MIN, -1, 'E_OVERFLOW'),
                            ('min_rem_neg1', 'Rem', MIN, -1, 'E_OVERFLOW'), ('div_zero', 'Div', 7, 0, 'E_DIV_ZERO'), ('rem_zero', 'Rem', 7, 0, 'E_DIV_ZERO'),
                            ('neg7_div_3', 'Div', -7, 3, -2), ('neg7_rem_3', 'Rem', -7, 3, -1), ('7_div_neg3', 'Div', 7, -3, -2), ('7_rem_neg3', 'Rem', 7, -3, 1),
                            ('mul_overflow', 'Mul', 2**32, 2**31, 'E_OVERFLOW'), ('mul_edge_ok', 'Mul', -(2**31), 2**32, MIN), ('neg_min', 'Neg', MIN, 0, 'E_OVERFLOW'),
                            ('neg_ok', 'Neg', MAX, 0, -MAX), ('max_plus_0', 'Add', MAX, 0, MAX), ('min_sub_0', 'Sub', MIN, 0, MIN)]:
    both('arith/'+name, 'arith', {'op': op(o), 'a': a, 'b': b}, want)
both('arith/out_of_range_input', 'arith', {'op': op('Add'), 'a': MAX+1, 'b': 0}, 'E_INPUT_TYPE')
both('arith/float_input', 'arith', {'op': op('Add'), 'a': 1.0, 'b': 0}, 'E_INPUT_TYPE')
both('arith/bool_input', 'arith', {'op': op('Add'), 'a': True, 'b': 0}, 'E_INPUT_TYPE')
both('arith/unknown_variant', 'arith', {'op': union('pure::Op', 'Pow'), 'a': 1, 'b': 0}, 'E_INPUT_TYPE')
both('arith/wrong_union_type', 'arith', {'op': union('helper::Tree<Text>', 'Leaf'), 'a': 1, 'b': 0}, 'E_INPUT_TYPE')
# Unicode: scalar comparisons by code point, lengths in scalars, not UTF-16 or bytes
def cmp(a, b): return [a < b, a == b, a > b, a <= b, a >= b, a != b]
for name, a, b in [('astral_vs_bmp', '🜂', '￿'), ('e_acute_forms', 'é', 'é'), ('empty_vs_space', '', ' '), ('prefix', 'ab', 'abc'), ('equal', 'x🜂', 'x🜂'), ('surrogate_order_trap', '\U0001F702', '\U00010000')]:
    both('unicode/cmp/'+name, 'compare', {'a': a, 'b': b}, cmp(a, b))
for name, t in [('astral', '🜂🜂 x'), ('combining', 'é é'), ('empty', ''), ('spaces_only', '   '), ('nbsp', 'a b c')]:
    both('unicode/len/'+name, 'textinfo', {'t': t}, [len(t), len(t.split(' ')), 2*len(t)])
both('unicode/text_is_not_bytes', 'textinfo', {'t': 'ü'}, [1, 1, 2])
# list bounds
both('list/index_ok', 'bounds', {'xs': [10, 20, 30], 'i': 2}, 30)
both('list/index_past_end', 'bounds', {'xs': [10, 20, 30], 'i': 3}, 'E_BOUNDS')
both('list/index_negative', 'bounds', {'xs': [10, 20, 30], 'i': -1}, 'E_BOUNDS')
both('list/index_empty', 'bounds', {'xs': [], 'i': 0}, 'E_BOUNDS')
both('list/safe_get_ok', 'safe_get', {'xs': [5], 'i': 0}, union('Outcome<I64>', 'Ok', 5))
both('list/safe_get_err', 'safe_get', {'xs': [5], 'i': 1}, union('Outcome<I64>', 'Err', 'List index out of bounds'))
both('list/short_circuit_or_skips_failure', 'shortcircuit', {'a': True, 'xs': []}, True)
both('list/short_circuit_or_evaluates_failure', 'shortcircuit', {'a': False, 'xs': []}, 'E_BOUNDS')
both('list/short_circuit_and_skips_failure', 'shortcircuit_and', {'a': False, 'xs': []}, False)
both('list/heterogeneous_input_rejected', 'bounds', {'xs': [1, 'two'], 'i': 0}, 'E_INPUT_TYPE')
# nested matches and list patterns
O = lambda tag, *v: union('Outcome<Outcome<List<I64>>>', tag, *v)
I = lambda tag, *v: union('Outcome<List<I64>>', tag, *v)
both('match/err_outer', 'nested', {'o': O('Err', 'x')}, -1)
both('match/err_inner', 'nested', {'o': O('Ok', I('Err', 'y'))}, -2)
both('match/empty_list', 'nested', {'o': O('Ok', I('Ok', []))}, 0)
both('match/head_tail', 'nested', {'o': O('Ok', I('Ok', [7, 1, 2, 3]))}, 703)
both('match/head_overflow', 'nested', {'o': O('Ok', I('Ok', [MAX]))}, 'E_OVERFLOW')
# generics: recursive generic union across a module boundary; type-expanding generic recursion
def leaf(): return union('helper::Tree<Text>', 'Leaf')
def node(v, kids): return union('helper::Tree<Text>', 'Node', v, kids)
both('generic/tree_leaf', 'tree', {'t': leaf()}, 0)
both('generic/tree_depth3', 'tree', {'t': node('a', [leaf(), node('b', [node('c🜂', [])]), node('d', [leaf()])])}, 3)
both('generic/tree_wrong_payload', 'tree', {'t': node(5, [])}, 'E_INPUT_TYPE')
both('generic/expanding_0', 'expand', {'n': 0}, 3)
both('generic/expanding_1', 'expand', {'n': 1}, 1)
both('generic/expanding_40', 'expand', {'n': 40}, 1)
both('generic/pair_swap', 'pair', {'p': rec('helper::Pair<Text>', first='x', second='y🜂')}, rec('helper::Pair<Text>', first='y🜂', second='x'))
both('generic/pair_missing_field', 'pair', {'p': rec('helper::Pair<Text>', first='x')}, 'E_INPUT_TYPE')
both('generic/pair_extra_field', 'pair', {'p': rec('helper::Pair<Text>', first='x', second='y', third='z')}, 'E_INPUT_TYPE')
# fuel and depth: both engines must fail identically at the same budget, and succeed identically above it
both('budget/recurse_100_default_depth', 'recurse', {'n': 100}, 100)
both('budget/recurse_200_default_depth_SEE_depth_probe', 'recurse', {'n': 200}, 200)  # reference on Python 3.11 is expected to diverge here; depth_probe.py bisects the exact boundary
both('budget/recurse_300_exceeds_default_depth_256', 'recurse', {'n': 300}, 'E_RECURSION')
check('budget/native_depth_limit_1000_rejected', val(run('recurse', {'n': 300}, 'native', ['--depth-limit', '1000'])), 'E_BUDGET')  # the reference CLI has no --depth-limit flag (usage error observed in run 1)
both('budget/fuel_exhaustion', 'recurse', {'n': 100}, 'E_BUDGET', extra=['--fuel', '50'])
both('budget/fuel_zero', 'recurse', {'n': 1}, 'E_BUDGET', extra=['--fuel', '0'])
both('budget/fuel_negative', 'recurse', {'n': 1}, 'E_BUDGET', extra=['--fuel', '-5'])
# exact fuel boundary: find the smallest fuel that lets recurse(3) finish on the reference, then native must agree at F and F-1
F = None
for f in range(1, 400):
    if val(run('recurse', {'n': 3}, 'reference', ['--fuel', str(f)])) == 3: F = f; break
check('budget/reference_minimal_fuel_found', F is not None, True)
if F:
    check('budget/native_succeeds_at_F', val(run('recurse', {'n': 3}, 'native', ['--fuel', str(F)])), 3)
    check('budget/native_fails_at_F_minus_1', val(run('recurse', {'n': 3}, 'native', ['--fuel', str(F-1)])), 'E_BUDGET')
    check('budget/reference_fails_at_F_minus_1', val(run('recurse', {'n': 3}, 'reference', ['--fuel', str(F-1)])), 'E_BUDGET')
    checks.append({'name': 'budget/minimal_fuel_value', 'actual': F, 'expected': F, 'pass': True})
# parse_i64 boundary texts
for name, t, want in [('max', str(MAX), union('Outcome<I64>', 'Ok', MAX)), ('min', str(MIN), union('Outcome<I64>', 'Ok', MIN)), ('max_plus_1', str(MAX+1), None), ('plus_sign', '+1', None),
                      ('leading_zero', '01', None), ('neg_zero', '-0', union('Outcome<I64>', 'Ok', 0)), ('space', ' 1', None), ('empty', '', None), ('unicode_digit', '١', None)]:
    for e in ('native', 'reference'):
        got = val(run('parse', {'t': t}, e))
        ok = (got == want) if want is not None else (isinstance(got, dict) and got.get('tag') == 'Err')
        checks.append({'name': f'pure/parse/{name}/{e}', 'actual': got, 'expected': want or 'Err(*)', 'pass': ok}); print(('PASS ' if ok else 'FAIL ') + f'pure/parse/{name}/{e}')
# both engines must agree byte-for-byte on parse Err text too
for t in [str(MAX+1), '+1', '01', ' 1', '', '١']:
    check(f'pure/parse_err_text_parity/{t!r}', val(run('parse', {'t': t}, 'native')), val(run('parse', {'t': t}, 'reference')))
# wrong entry / missing input / unknown flag diagnostics
both('cli/unknown_entry', 'nope', {}, 'E_ENTRY')
both('cli/missing_input', 'arith', {'op': op('Add'), 'a': 1}, 'E_INPUT')
r = command([bin_, '--entry', 'arith', '--inputs', '{', '--json'], native=True); check('cli/native_malformed_json', val(r), 'E_INPUT')
r = command([bin_, '--entry', 'arith', '--inputs', '{}', '--bogus', '--json'], native=True); check('cli/native_unknown_flag', val(r), 'E_ARGUMENT')
# duplicate object keys on the CLI input surface: last key wins on both engines (native-input-boundaries decision)
for e in ('native', 'reference'):
    args = ([bin_] if e == 'native' else [PY, '-m', 'primordial', 'run', src/'pure.prm', '--root', src]) + ['--entry', 'textinfo', '--inputs', '{"t": "ab", "t": "xyz"}', '--json']
    check(f'cli/last_key_wins/{e}', val(command(args, native=(e == 'native'))), [3, 1, 6])
# null input envelope maps to the empty default input on both engines (earlier audits' corrected oracle)
for e in ('native', 'reference'):
    args = ([bin_] if e == 'native' else [PY, '-m', 'primordial', 'run', src/'pure.prm', '--root', src]) + ['--entry', 'textinfo', '--inputs', 'null', '--json']
    check(f'cli/null_envelope_is_missing_input/{e}', val(command(args, native=(e == 'native'))), 'E_INPUT')
save('pure-checks')
