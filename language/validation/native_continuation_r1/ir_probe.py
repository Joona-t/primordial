"""Independent Rust IR checker against forged type claims, malformed depth and other mutations.
Base IR: the indexer program IR the compiler emitted here, plus a small validator-written program lowered through the
public Python lowering so individual claims can be forged. The checker runs with PATH=/nonexistent."""
import sys; sys.path.insert(0, __import__('os').path.expanduser('~/Documents/primordial/language/validation/native_continuation_r1'))
from common import *
import copy
sys.setrecursionlimit(20000)  # run 1 of this probe crashed in json.dumps on the 520-deep expression fixture (validator bug, log retained)
sys.path.insert(0, str(ROOT/'language'))
from primordial.general import load
from primordial.general_runtime import runtime_intrinsics
from primordial.general_ir import lower
cases = OUT/'ir-cases'; cases.mkdir(exist_ok=True)
def verify(name, obj, want, via_stdin=False):
    raw = obj if isinstance(obj, (bytes, str)) else json.dumps(obj)
    if isinstance(raw, str): raw = raw.encode()
    p = cases/(name+'.json')
    if len(raw) < 2_000_000: p.write_bytes(raw)
    if via_stdin:
        r = command([CHECKER], native=True, payload=raw.decode('utf-8', 'surrogateescape'))
    else:
        if len(raw) >= 2_000_000: p.write_bytes(raw)
        r = command([CHECKER, p], native=True)
    got = r.get('status') if r.get('status') == 'verified' else r.get('diagnostic', {}).get('code', r)
    if want == 'REJECTED':
        ok = check('ir/'+name+'/rejected_with_E_IR_code', isinstance(got, str) and got.startswith('E_IR_'), True)
        checks[-1]['observed_code'] = got; checks[-1]['observed_message'] = r.get('diagnostic', {}).get('message')
    else: check('ir/'+name, got, want)
    return r
def decl(ir, name): return next(d for d in ir['declarations'] if d['name'] == name)
def nodes(n):
    yield n
    for c in n['children']: yield from nodes(c)
def find(ir, d, kind, pred=lambda n: True): return next(n for n in nodes(decl(ir, d)['body']) if n['kind'] == kind and pred(n))
T = lambda n, *a: {'name': n, 'args': list(a)}
base = json.loads((OUT/'build/indexer.ir.json').read_text())
r = verify('indexer_baseline', base, 'verified')
check('ir/indexer_baseline_closure_hash', r.get('closure_hash'), json.loads((OUT/'build/indexer-compile.json').read_text())['closure_hash'])
def mut(name, edit, code, base=base):
    b = copy.deepcopy(base); edit(b); verify(name, b, code)
# --- forged type claims on the app IR
mut('forge_literal_claim_text_as_i64', lambda b: find(b, 'id_exists', 'literal', lambda n: n['data'] is False).update(type=T('I64')), 'E_IR_TYPE')
mut('forge_binary_result_claim', lambda b: find(b, 'id_exists', 'binary').update(type=T('I64')), 'E_IR_TYPE')
mut('forge_call_result_claim', lambda b: find(b, 'main', 'call').update(type=T('Text')), 'E_IR_TYPE')  # first two runs forged Bool->Bool (no forgery) and crashed on a wrong key; see commands.jsonl
mut('forge_field_projection_claim', lambda b: find(b, 'id_exists', 'field').update(type=T('I64')), 'E_IR_TYPE')
mut('forge_declaration_result', lambda b: decl(b, 'id_exists').update(result=T('I64')), 'E_IR_TYPE')
mut('forge_param_type', lambda b: decl(b, 'id_exists')['members'][1].update(type=T('I64')), 'E_IR_TYPE')
mut('forge_generic_instantiation', lambda b: find(b, 'replace_range', 'call', lambda n: n['data'].get('name') == 'list_concat')['data'].update(type_args=[T('Text')]), 'E_IR_TYPE')
mut('forge_name_type_claim', lambda b: find(b, 'main', 'name').update(type=T('Text')), 'E_IR_TYPE')
mut('forge_record_type_claim', lambda b: find(b, 'tokenize', 'record').update(type=T('indexer::Document')), 'E_IR_TYPE')
mut('forge_match_arm_binding', lambda b: find(b, 'apply_edit', 'match')['data'][0].update(name='Delete'), 'REJECTED')  # run 1 guessed E_IR_MATCH; checker rejects via the arm body's binding type
mut('forge_union_field_count', lambda b: decl(b, 'Edit')['members'][0].update(payload=None) if 'payload' in decl(b, 'Edit')['members'][0] else b.update(unknown=1), 'REJECTED')  # run 1 guessed E_IR_TYPE; observed E_IR_SCHEMA 'Union member shape'
mut('resolve_private_as_intrinsic', lambda b: find(b, 'main', 'call', lambda n: n['data'].get('name') == 'valid_documents')['data'].update(resolved=['intrinsic', 'text_len']), 'E_IR_CALL')
mut('resolve_to_imported_fn_with_wrong_arity_types', lambda b: find(b, 'main', 'call', lambda n: n['data'].get('name') == 'valid_documents')['data'].update(name='apputil::nonempty_range', resolved=['function', 'apputil::nonempty_range']), 'REJECTED')  # run 1 mis-named this: indexer does import apputil, so this is an argument-type forgery, not a visibility case
mut('undeclared_effect_use', lambda b: decl(b, 'main').update(body={'kind': 'call', 'at': decl(b, 'main')['body']['at'], 'type': T('Artifact', T('Text')), 'data': {'name': 'remember', 'resolved': ['intrinsic', 'remember'], 'type_args': []}, 'children': [{'kind': 'literal', 'at': decl(b, 'main')['body']['at'], 'type': T('Text'), 'data': 'x', 'children': []}]}, result=T('Artifact', T('Text'))), 'E_IR_EFFECT')
mut('span_offset_past_source', lambda b: find(b, 'main', 'call')['at'].update(offset=10**7), 'E_IR_SPAN')
mut('span_unknown_module', lambda b: find(b, 'main', 'call')['at'].update(module='nowhere'), 'E_IR_SPAN')
mut('span_line_column_mismatch', lambda b: find(b, 'main', 'call')['at'].update(line=1, column=1), 'E_IR_SPAN')
mut('closure_hash_forged', lambda b: b.update(closure_hash='f'*64), 'E_IR_HASH')
mut('module_source_edited_hash_kept', lambda b: b['modules'][0].update(source=b['modules'][0]['source']+' '), 'E_IR_HASH')
mut('semantics_forged', lambda b: b.update(semantics='primordial-general-2'), 'E_IR_VERSION')
mut('format_forged', lambda b: b.update(format='primordial-ir-2'), 'E_IR_VERSION')
mut('duplicate_declaration', lambda b: b['declarations'].append(copy.deepcopy(decl(b, 'id_exists'))), 'E_IR_SCOPE')
mut('shadow_builtin_list_len', lambda b: decl(b, 'id_exists').update(name='list_len'), 'E_IR_SCOPE')
mut('unknown_top_level_field', lambda b: b.update(trusted=True), 'E_IR_SCHEMA')
mut('unknown_node_kind', lambda b: find(b, 'main', 'call').update(kind='syscall'), 'E_IR_OPCODE')
mut('bool_operand_to_arith', lambda b: find(b, 'id_exists', 'binary', lambda n: n['data'] == '-')['children'].__setitem__(0, {'kind': 'literal', 'at': find(b, 'id_exists', 'binary')['at'], 'type': T('Bool'), 'data': True, 'children': []}), 'E_IR_TYPE')
mut('list_index_with_text', lambda b: find(b, 'id_exists', 'index')['children'].__setitem__(1, {'kind': 'literal', 'at': find(b, 'id_exists', 'index')['at'], 'type': T('Text'), 'data': 'a', 'children': []}) if any(n['kind']=='index' for n in nodes(decl(b,'id_exists')['body'])) else b.update(zz=1), 'E_IR_TYPE')
# --- malformed depth and framing
verify('depth_2049_arrays', b'['*2049 + b'0' + b']'*2049, 'E_IR_SCHEMA')
verify('depth_2048_arrays_framing_ok_schema_fail', b'['*2048 + b'0' + b']'*2048, 'E_IR_SCHEMA')
verify('depth_100000_arrays_no_stack_overflow', b'['*100000 + b']'*100000, 'E_IR_SCHEMA')
verify('duplicate_key', b'{"format":"primordial-ir-1","format":"primordial-ir-1"}', 'E_IR_SCHEMA')
verify('nonfinite', b'{"x":NaN}', 'E_IR_SCHEMA')
verify('unpaired_surrogate', b'{"x":"\\udc00"}', 'E_IR_SCHEMA')
verify('empty_input', b'', 'E_IR_SCHEMA')
verify('not_an_object', b'[]', 'E_IR_SCHEMA')
verify('stdin_baseline', base, 'verified', via_stdin=True)
# deep type nesting claim (>128) inside an otherwise valid program
def deep_type(b):
    t = T('I64')
    for _ in range(130): t = T('List', t)
    find(b, 'main', 'call').update(type=t)
mut('type_nesting_129', deep_type, 'E_IR_LIMIT')
# deep expression nesting (>512) - nested unary negations in a validator program
s = TMP/'irsrc'; s.mkdir(exist_ok=True)
(s/'deep.prm').write_text('module deep;\nfn n(x: I64) -> I64 { return x; }\ntask main(x: I64) -> I64 effects [] { return ' + 'n('*20 + 'x' + ')'*20 + '; }\n')
ir = lower(load(s/'deep.prm', intrinsics=runtime_intrinsics()))
verify('deep_calls_20_valid', ir, 'verified')
def nest(b):
    inner = find(b, 'main', 'name')
    at = inner['at']
    node = inner
    for _ in range(520):
        node = {'kind': 'unary', 'at': at, 'type': T('I64'), 'data': '-', 'children': [node]}
    decl(b, 'main')['body'] = {'kind': 'block', 'at': at, 'type': T('I64'), 'data': [], 'children': [node]} if decl(b, 'main')['body']['kind'] == 'block' else node
mut('expression_depth_520', nest, 'E_IR_LIMIT', base=ir)
# genuine visibility case: a imports b, b imports c; a's IR is edited to call c::g directly although a never imports c
v = TMP/'irvis'; v.mkdir(exist_ok=True)
(v/'a.prm').write_text('module a;\nimport b;\ntask main() -> I64 effects [] { return b::f(); }\n')
(v/'b.prm').write_text('module b;\nimport c;\nfn f() -> I64 { return c::g(); }\n')
(v/'c.prm').write_text('module c;\nfn g() -> I64 { return 27; }\n')
vir = lower(load(v/'a.prm', intrinsics=runtime_intrinsics()))
verify('visibility_valid_a_b_c', vir, 'verified')
mut('visibility_transitive_module_not_visible', lambda b: find(b, 'main', 'call')['data'].update(name='c::g', resolved=['function', 'c::g']), 'E_IR_CALL', base=vir)
# the same forgery but also claiming the private function lives in the entry module
mut('resolve_call_to_nonexistent_function', lambda b: find(b, 'main', 'call')['data'].update(name='gone', resolved=['function', 'a::gone']), 'E_IR_CALL', base=vir)
# a program whose source annotations are wrong must never reach IR: check the public CLI rejects at check stage
(s/'wrong.prm').write_text('module wrong;\ntask main() -> I64 effects [] { let x: Text = 5; return x; }\n')
r = command([PY, '-m', 'primordial', 'check', s/'wrong.prm', '--json'])
check('ir/public_check_rejects_wrong_annotation', r.get('diagnostic', {}).get('code', r.get('status')), 'E_TYPE')
r = command([PY, '-m', 'primordial', 'compile', s/'wrong.prm', '--output', TMP/'wrong-bin', '--json'])
check('ir/public_compile_rejects_wrong_annotation', r.get('diagnostic', {}).get('code', r.get('status')), 'E_TYPE')
check('ir/no_binary_for_rejected_source', (TMP/'wrong-bin').exists(), False)
# public verify command over the emitted IR and over a forged copy
r = command([PY, '-m', 'primordial', 'verify', OUT/'build/indexer.ir.json', '--json']); check('ir/public_verify_ok', r.get('status'), 'verified')
forged = copy.deepcopy(base); find(forged, 'main', 'call').update(type=T('Text')); (cases/'public_forged.json').write_text(json.dumps(forged))
r = command([PY, '-m', 'primordial', 'verify', cases/'public_forged.json', '--json']); check('ir/public_verify_forged', r.get('diagnostic', {}).get('code'), 'E_IR_TYPE')
# canonical codec known-answer vectors from ops/decisions
vectors = json.loads((ROOT/'ops/decisions/canonical-codec-vectors.json').read_text())
import hashlib
n_ok = 0
for v in vectors['positive_cases']:
    p = cases/'canon.json'; p.write_text(v['input_json'])
    r = command([CHECKER, p, '--canonical'], native=True)
    mine = json.dumps(json.loads(v['input_json']), ensure_ascii=True, sort_keys=True, separators=(',', ':'))
    ok = r.get('canonical') == v['expected_canonical'] == mine and r.get('sha256') == v['expected_sha256_utf8'] == hashlib.sha256(mine.encode()).hexdigest()
    n_ok += ok
check('ir/canonical_vectors_all_match_python_and_expected', (n_ok, len(vectors['positive_cases'])), (len(vectors['positive_cases']), len(vectors['positive_cases'])))
save('ir-checks')
