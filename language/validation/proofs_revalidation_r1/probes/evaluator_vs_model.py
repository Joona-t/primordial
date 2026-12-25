import os; HOME = os.path.expanduser('~')  # home path kept out of the repository
"""Compare the Python reference evaluator with the Lean Core/ContractModel semantics on
specific points: lexical scoping, fresh call environments, fuel vs depth limits, literal
ranges, checked arithmetic, short-circuit, equality typing. Independent of the receipts."""
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, HOME + '/Documents/primordial/language')
from primordial.general import load, evaluate
from primordial.frontend import Diagnostic

tmp = Path('/private/tmp/proofs_revalidation_r1/eval'); tmp.mkdir(parents=True, exist_ok=True)
out = []
def prog(text, name='p'):
    p = tmp / (name + '.prm'); p.write_text(text); return load(p)
def run(label, text, entry, inputs, **kw):
    try:
        v = evaluate(prog(text, label), entry=entry, inputs=inputs, **kw); r = {'value': v}
    except Diagnostic as e:
        r = {'diagnostic': e.code, 'message': e.message}
    except Exception as e:
        r = {'python_exception': type(e).__name__, 'message': str(e)}
    out.append({'probe': label, 'entry': entry, 'inputs': inputs, **kw, 'result': r}); print(label, r)

# 1 lexical scoping: let shadows parameter; rhs sees the outer binding (Lean letE: rhs in env, body in v::env)
run('shadow_rhs_sees_outer', 'module p; fn main(x: I64) -> I64 { let x = x; return x; }', 'main', {'x': 7})
run('shadow_nested', 'module p; fn main(x: I64) -> I64 { let y = x; let x = 100; let z = y; return z; }', 'main', {'x': 7})
# 2 fresh call environment: callee cannot see caller locals (Lean: eval fuel p [v] fn.body)
run('callee_fresh_env_typecheck', 'module p; fn g(a: I64) -> I64 { return secret; } fn main(x: I64) -> I64 { let secret = x; return g(x); }', 'main', {'x': 7})
# 3 recursion: Lean gives .exhausted; Python has two distinct resource stops
run('loop_default_limits', 'module p; fn loop(v: I64) -> I64 { return loop(v); } fn main(v: I64) -> I64 { return loop(v); }', 'main', {'v': 0})
run('loop_small_budget', 'module p; fn loop(v: I64) -> I64 { return loop(v); } fn main(v: I64) -> I64 { return loop(v); }', 'main', {'v': 0}, budget=20)
run('loop_depth_vs_budget_depth5', 'module p; fn loop(v: I64) -> I64 { return loop(v); } fn main(v: I64) -> I64 { return loop(v); }', 'main', {'v': 0}, budget=100000, depth_limit=5)
# 4 fuel accounting: how many fuel units does a trivial program consume? (Lean: depth; Python: global counter)
for b in (1, 2, 3, 4, 5):
    run('fuel_identity_budget_%d' % b, 'module p; fn main(x: I64) -> I64 { return x; }', 'main', {'x': 1}, budget=b)
for b in (3, 4, 5, 6, 7, 8, 9, 10, 11, 12):
    run('fuel_call_chain_budget_%d' % b, 'module p; fn id(x: I64) -> I64 { return x; } fn main(x: I64) -> I64 { return id(id(x)); }', 'main', {'x': 1}, budget=b)
# 5 literal range: Lean Core admits every Int literal; the source frontend?
run('literal_i64_max', 'module p; fn main(x: I64) -> I64 { return 9223372036854775807; }', 'main', {'x': 0})
run('literal_i64_max_plus_1', 'module p; fn main(x: I64) -> I64 { return 9223372036854775808; }', 'main', {'x': 0})
run('literal_i64_min_as_unary', 'module p; fn main(x: I64) -> I64 { return -9223372036854775808; }', 'main', {'x': 0})
# 6 checked arithmetic (ContractModel.checked): overflow faults in both
run('add_overflow', 'module p; fn main(x: I64) -> I64 { return x + 1; }', 'main', {'x': 9223372036854775807})
run('neg_min_overflow', 'module p; fn main(x: I64) -> I64 { return -x; }', 'main', {'x': -9223372036854775808})
run('mul_overflow', 'module p; fn main(x: I64) -> I64 { return x * x; }', 'main', {'x': 4294967296})
run('sub_no_overflow_min', 'module p; fn main(x: I64) -> I64 { return x - 0; }', 'main', {'x': -9223372036854775808})
# 7 short-circuit laziness (ContractModel both/either): rhs overflow unreached
run('and_short_circuit', 'module p; fn main(x: I64) -> Bool { return false && x + 1 == 0; }', 'main', {'x': 9223372036854775807})
run('or_short_circuit', 'module p; fn main(x: I64) -> Bool { return true || x + 1 == 0; }', 'main', {'x': 9223372036854775807})
run('and_rhs_evaluated_when_true', 'module p; fn main(x: I64) -> Bool { return true && x + 1 == 0; }', 'main', {'x': 9223372036854775807})
# 8 unused let binding that faults: Lean bind is strict; Python?
run('unused_let_faults', 'module p; fn main(x: I64) -> I64 { let dead = x + 1; return x; }', 'main', {'x': 9223372036854775807})
# 9 unused argument faulting: Lean seq binds args strictly
run('unused_arg_faults', 'module p; fn k(a: I64, b: I64) -> I64 { return a; } fn main(x: I64) -> I64 { return k(x, x + 1); }', 'main', {'x': 9223372036854775807})
# 10 equality on non-I64 types permitted by checker? (Lean binary 3 compares any V)
run('eq_text', 'module p; fn main(x: Text) -> Bool { return x == "a"; }', 'main', {'x': 'a'})
run('eq_bool', 'module p; fn main(x: Bool) -> Bool { return x == true; }', 'main', {'x': False})
run('eq_outcome', 'module p; fn main(x: I64) -> Bool { return Ok<I64>(x) == Ok<I64>(1); }', 'main', {'x': 1})
run('lt_text_checker', 'module p; fn main(x: Text) -> Bool { return x < "b"; }', 'main', {'x': 'a'})
# 11 Text length: Python len() counts code points; Lean String.length counts chars
run('text_len_astral', 'module p; fn main(x: Text) -> I64 { return text_len(x); }', 'main', {'x': '🜂é'})
# 12 if with Bool condition only (Lean select faults on non-bool)
run('if_non_bool_condition', 'module p; fn main(x: I64) -> I64 { return if x { return 1; } else { return 0; }; }', 'main', {'x': 1})
# 13 integer division (not in ContractModel): translator must reject; evaluator semantics for record
run('div_trunc', 'module p; fn main(x: I64) -> I64 { return x / 2; }', 'main', {'x': -7})
run('mod_trunc', 'module p; fn main(x: I64) -> I64 { return x % 2; }', 'main', {'x': -7})

# 14 separate function/variable namespaces (Lean: functions indexed by Nat, variables by de Bruijn index)
run('let_shadows_function_name', 'module p; fn identity(v: I64) -> I64 { return v; } fn main(x: I64) -> I64 { let identity = x; return identity(x); }', 'main', {'x': 5})
# 15 unused parameter in callee; call with faulting arg (strict argument evaluation)
run('callee_ignores_arg_but_arg_faults', 'module p; fn k(a: I64) -> I64 { return 1; } fn main(x: I64) -> I64 { return k(x + 1); }', 'main', {'x': 9223372036854775807})
# 16 branch arms are blocks: binding inside an arm is not visible after it
run('arm_binding_not_visible_outside', 'module p; fn main(x: Bool) -> I64 { let r = if x { let inner = 1; return inner; } else { return 0; }; return inner; }', 'main', {'x': True})
# 17 nested call depth vs Lean fuel: 3 nested identity calls
run('fuel_call_chain3_budget_14', 'module p; fn id(x: I64) -> I64 { return x; } fn main(x: I64) -> I64 { return id(id(id(x))); }', 'main', {'x': 1}, budget=14)
run('fuel_call_chain3_budget_15', 'module p; fn id(x: I64) -> I64 { return x; } fn main(x: I64) -> I64 { return id(id(id(x))); }', 'main', {'x': 1}, budget=15)
json.dump(out, open(HOME + '/Documents/primordial/language/validation/proofs_revalidation_r1/evaluator-vs-model.json', 'w'), indent=1)
