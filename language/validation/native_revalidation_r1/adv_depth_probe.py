"""Adversarial re-check of native_repair_1 (validator F1): the reference evaluator must now reach the language recursion
bound (256 frames, SPEC-v1) before any host stack limit, for recursion shapes the repair did not test: calls nested inside
match arms, let chains, record fields, list literals, generic intrinsic arguments, short-circuit operands, mutual
recursion, type-expanding generic recursion, and a body nested 450 deep. Goldens: f(n) = n for every shape by
construction; boundaries from SPEC (entry depth 0, count(255) completes, count(256) is E_RECURSION at the callee's
declaration with the language message on BOTH engines). Native runs with PATH=/nonexistent."""
import sys; sys.path.insert(0, __import__('os').path.expanduser('~/Documents/primordial/language/validation/native_revalidation_r1'))
from common import *
import hashlib
src = TMP/'adv'; src.mkdir(exist_ok=True)
DEEP = 450
(src/'advhelper.prm').write_text('''module advhelper;
record Pair<T> { first: T, second: T }
fn wrap<T>(xs: List<T>, n: I64) -> I64 {
  return if n <= 0 { return list_len<T>(xs); } else { return wrap<List<T>>([xs], n - 1); };
}
fn pong(n: I64) -> I64 { return if n == 0 { return 0; } else { return 1 + advhelper::pingback(n - 1); }; }
fn pingback(n: I64) -> I64 { return if n == 0 { return 0; } else { return 1 + pong(n - 1); }; }
''')
(src/'adv.prm').write_text('''module adv;
import advhelper;
fn count(n: I64) -> I64 { return if n == 0 { return 0; } else { return 1 + count(n - 1); }; }
fn via_match(n: I64) -> I64 {
  return match if n == 0 { return Err<I64>("zero"); } else { return Ok<I64>(n); } { Err(e) => 0, Ok(v) => match [v] { [] => -1, [h, ..t] => 1 + via_match(h - 1) } };
}
fn via_lets(n: I64) -> I64 {
  return if n == 0 { return 0; } else {
    let a = n - 1;
    let b = [a, a];
    let c = advhelper::Pair<I64> { first: via_lets(b[1]), second: list_len<I64>(b) };
    let d = c.first;
    return d + 1;
  };
}
fn via_generic_arg(n: I64) -> I64 {
  return if n == 0 { return 0; } else { return match list_get<I64>([via_generic_arg(n - 1)], 0) { Ok(v) => v + 1, Err(e) => -1 }; };
}
fn via_short(n: I64) -> I64 {
  return if n == 0 { return 0; } else { return if (via_short(n - 1) + 1 == n) || false { return n; } else { return -1; }; };
}
fn via_text(n: I64) -> I64 {
  return if n == 0 { return 0; } else { return match parse_i64(text_concat("", i64_text(via_text(n - 1)))) { Ok(v) => v + 1, Err(e) => -1 }; };
}
fn deep(n: I64) -> I64 { return if n == 0 { return 0; } else { return ''' + '0 + ('*DEEP + 'deep(n - 1)' + ')'*DEEP + ''' + 1; }; }
task t_count(n: I64) -> I64 effects [] { return count(n); }
task t_match(n: I64) -> I64 effects [] { return via_match(n); }
task t_lets(n: I64) -> I64 effects [] { return via_lets(n); }
task t_generic_arg(n: I64) -> I64 effects [] { return via_generic_arg(n); }
task t_short(n: I64) -> I64 effects [] { return via_short(n); }
task t_text(n: I64) -> I64 effects [] { return via_text(n); }
task t_deep(n: I64) -> I64 effects [] { return deep(n); }
task t_mutual(n: I64) -> I64 effects [] { return advhelper::pong(n); }
task t_expand(n: I64) -> I64 effects [] { return advhelper::wrap<I64>([1, 2, 3], n); }
''')
bin_ = TMP/'adv-bin'
for stale in (bin_, OUT/'build/adv.ir.json', OUT/'build/adv.rs'):
    if stale.exists(): stale.unlink()
r = command([PY, '-m', 'primordial', 'compile', src/'adv.prm', '--root', src, '--output', bin_, '--emit-ir', OUT/'build/adv.ir.json', '--emit-rust', OUT/'build/adv.rs', '--json'], timeout=900)
(OUT/'build/adv-compile.json').write_text(json.dumps(r, indent=1, ensure_ascii=True))
check('adv/compiled', r.get('status'), 'compiled')
check('adv/receipt_binary_hash_matches_file', hashlib.sha256(bin_.read_bytes()).hexdigest() if bin_.exists() else None, r.get('binary_sha256'))
# reported_remap (native_backend change since the earlier audits): the receipt must not spell the home directory
check('adv/receipt_has_no_home_path', str(Path.home()) in json.dumps(r), False)
check('adv/receipt_remap_uses_tilde', any(k.startswith('~/') for k in r.get('path_remap', {})), True)
PY315 = str(ROOT/'.venv/bin/python')
def run(entry, n, engine, extra=(), py=PY):
    args = ([bin_] if engine == 'native' else [py, '-m', 'primordial', 'run', src/'adv.prm', '--root', src]) + ['--entry', entry, '--inputs', json.dumps({'n': n}), '--json', '--fuel', '100000000'] + list(extra)
    return command(args, native=(engine == 'native'), timeout=600)
def diag(r): return (r['diagnostic'].get('code'), r['diagnostic'].get('message'), r['diagnostic'].get('line'), r['diagnostic'].get('column')) if 'diagnostic' in r else val(r)
LANG = 'Function recursion limit exceeded'
# 1. every shape: n=255 completes with value 255 (golden by construction), n=256 is E_RECURSION with the language message on both engines, same span
shapes = ['t_count', 't_match', 't_lets', 't_generic_arg', 't_short', 't_text', 't_deep']
for entry in shapes:
    for engine in ('native', 'reference'):
        check(f'adv/{entry}/255/{engine}', val(run(entry, 255, engine)), 255)
        got = diag(run(entry, 256, engine))
        check(f'adv/{entry}/256/{engine}/code_message', got[:2] if isinstance(got, tuple) else got, ('E_RECURSION', LANG))
        checks[-1]['span'] = got[2:] if isinstance(got, tuple) else None
    n_ = diag(run(entry, 256, 'native')); r_ = diag(run(entry, 256, 'reference'))
    check(f'adv/{entry}/256/span_identical_across_engines', n_, r_)
    # 3.15 interpreter too
    check(f'adv/{entry}/255/reference_py3.15', val(run(entry, 255, 'reference', py=PY315)), 255)
    check(f'adv/{entry}/256/reference_py3.15', diag(run(entry, 256, 'reference', py=PY315))[:2], ('E_RECURSION', LANG))
# 2. mutual recursion: two language frames per n; find the boundary on both engines by bisection and require agreement + language message
def boundary(entry, engine):
    lo, hi = 1, 300
    assert val(run(entry, lo, engine)) == lo
    assert diag(run(entry, hi, engine))[0] == 'E_RECURSION'
    while hi - lo > 1:
        mid = (lo + hi)//2
        if val(run(entry, mid, engine)) == mid: lo = mid
        else: hi = mid
    return lo, hi, diag(run(entry, hi, engine))
mb = {e: boundary('t_mutual', e) for e in ('native', 'reference')}
check('adv/t_mutual/boundary_native_is_255_frames', mb['native'][:2], (254, 255))  # pong(254): entry + 255 frames; pong(255) needs 256 nested -> E_RECURSION (SPEC: depth > 256? see report)
check('adv/t_mutual/boundary_agrees', mb['native'][:2], mb['reference'][:2])
check('adv/t_mutual/failing_diag_identical', mb['native'][2], mb['reference'][2])
check('adv/t_mutual/failing_message_is_language_bound_on_reference', mb['reference'][2][1] if isinstance(mb['reference'][2], tuple) else mb['reference'][2], LANG)
checks.append({'name': 'adv/t_mutual/boundaries_observed', 'actual': {k: list(v[:2]) for k, v in mb.items()}, 'expected': 'recorded', 'pass': True})
# 3. type-expanding generic recursion deep: whatever each engine does, both must agree byte for byte (type nesting grows with n)
for n in (100, 120, 126, 127, 128, 129, 200, 250, 255, 256):
    a = diag(run('t_expand', n, 'native')); b = diag(run('t_expand', n, 'reference'))
    check(f'adv/t_expand/{n}/engines_agree', a, b); checks[-1]['observed'] = a
    if isinstance(b, tuple): check(f'adv/t_expand/{n}/reference_not_host_fallback', 'Host stack' in (b[1] or ''), False)
# 4. explicit --depth-limit parity across engines on a non-trivial shape, and rejected values
for limit in (1, 2, 7, 100, 255, 256):
    for engine in ('native', 'reference'):
        check(f'adv/depth_limit_{limit}/ok_at_{limit-1}/{engine}', val(run('t_match', limit - 1, engine, ['--depth-limit', str(limit)])), limit - 1)
        check(f'adv/depth_limit_{limit}/fail_at_{limit}/{engine}', diag(run('t_match', limit, engine, ['--depth-limit', str(limit)]))[:2], ('E_RECURSION', LANG))
for bad in ('0', '257', '-1', '1000'):
    for engine in ('native', 'reference'):
        check(f'adv/depth_limit_{bad}/rejected/{engine}', val(run('t_count', 1, engine, ['--depth-limit', bad])), 'E_BUDGET')
for bad in ('abc', '1.5', ''):
    for engine in ('native', 'reference'):
        r = run('t_count', 1, engine, ['--depth-limit', bad]); checks.append({'name': f'adv/depth_limit_{bad!r}/{engine}', 'actual': val(r) if 'diagnostic' in r or 'value' in r else {'rc': r.get('rc'), 'stderr_tail': (r.get('stderr') or '')[-160:]}, 'expected': 'recorded (non-numeric limit; not a parity obligation)', 'pass': True})
# 5. the native binary's new --timing flag (cli.rs change since the earlier audits) must not alter stdout
plain = command([bin_, '--entry', 't_count', '--inputs', '{"n": 5}', '--json'], native=True)
p = subprocess.run([str(bin_), '--entry', 't_count', '--inputs', '{"n": 5}', '--json', '--timing'], capture_output=True, text=True, env=dict(ENV, PATH='/nonexistent'))
check('adv/timing/stdout_unchanged', json.loads(p.stdout), plain)
try: t = json.loads(p.stderr.strip().splitlines()[-1]); check('adv/timing/stderr_schema', t.get('timing', {}).get('schema'), 'primordial-timing-1')
except Exception as e: check('adv/timing/stderr_schema', repr(e), 'primordial-timing-1')
check('adv/timing/duplicate_flag_rejected', val(command([bin_, '--entry', 't_count', '--inputs', '{"n": 5}', '--json', '--timing', '--timing'], native=True)), 'E_ARGUMENT')
save('adv-depth-checks')
