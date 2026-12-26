# SPDX-License-Identifier: AGPL-3.0-or-later
"""Versioned native representation; independent Rust validation is mandatory.

Python serializes the checked reference AST but is not the IR validity oracle.
No serialized type or resolved call is accepted without native derivation.
"""
import json
from .frontend import Diagnostic
from .general.model import SEMANTICS

FORMAT = 'primordial-ir-1'
MAX_IR_BYTES = 64 * 1048576


def type_data(typ):
    return {'name': typ.name, 'args': [type_data(arg) for arg in typ.args]}


def span(token):
    return {'module': token.module, 'line': token.line, 'column': token.column, 'offset': token.offset}


def node(expr):
    kind = expr.kind
    children = []
    data = None
    if kind in {'literal', 'name', 'field', 'unary', 'binary'}:
        data = expr.value
        children = [node(arg) for arg in expr.args]
    elif kind in {'list', 'index', 'if'}:
        children = [node(arg) for arg in expr.args]
    elif kind == 'block':
        data = [{'name': name, 'annotation': type_data(ann) if ann else None, 'at': span(token)}
                for name, ann, _, token in expr.value]
        children = [node(value) for _, _, value, _ in expr.value]+[node(expr.args[0])]
    elif kind == 'record':
        data = {'name': expr.typ.name, 'type_args': [type_data(t) for t in expr.typ.args],
                'fields': [name for name, _ in expr.args]}
        children = [node(arg) for _, arg in expr.args]
    elif kind == 'call':
        data = {'name': expr.value[0], 'type_args': [type_data(t) for t in expr.value[1]],
                'resolved': list(expr.resolved)}
        children = [node(arg) for arg in expr.args]
    elif kind == 'spawn':
        data = {'name': expr.value[0], 'callee': expr.resolved[1],
                'type_args': [type_data(t) for t in expr.value[1]], 'has_scope': bool(expr.value[2])}
        children = [node(arg) for arg in expr.args]
    elif kind == 'match':
        data = [{'kind': pat.kind, 'name': pat.name, 'bindings': list(pat.bindings), 'at': span(pat.token)}
                for pat, _ in expr.value]
        children = [node(expr.args[0])]+[node(body) for _, body in expr.value]
    else:
        raise Diagnostic('E_IR_OPCODE', 'Unknown general syntax node')
    return {'kind': kind, 'at': span(expr.token), 'type': type_data(expr.typ),
            'data': data, 'children': children}


def lower(program):
    declarations = []
    for _, module in sorted(program.modules.items()):
        for declaration in module.declarations:
            declarations.append({
                'module': declaration.module, 'kind': declaration.kind, 'name': declaration.name,
                'type_params': list(declaration.type_params),
                'members': [{'name': name, 'type': None if declaration.kind == 'union' else type_data(typ),
                             'payload': [type_data(t) for t in typ] if declaration.kind == 'union' else None}
                            for name, typ in declaration.members],
                'result': type_data(declaration.result) if declaration.result else None,
                'effects': sorted(declaration.effects), 'body': node(declaration.body) if declaration.body else None,
                'at': span(declaration.token),
            })
    externs = [{'name': name, 'params': [type_data(t) for t in spec.params],
                'result': type_data(spec.result), 'type_params': list(spec.type_params),
                'effects': sorted(spec.effects)}
               for name, spec in sorted(program.intrinsics.items()) if name.startswith('foreign_')]
    return {'format': FORMAT, 'semantics': SEMANTICS, 'entry_module': program.entry_module,
            'closure_hash': program.closure_hash,
            'modules': [{'name': name, 'imports': list(module.imports), 'source': module.source}
                        for name, module in sorted(program.modules.items())],
            'declarations': declarations, 'externs': externs}


def encode(program):
    raw = json.dumps(lower(program), ensure_ascii=True, sort_keys=True, separators=(',', ':')).encode('utf-8')
    if len(raw) > MAX_IR_BYTES:
        raise Diagnostic('E_IR_LIMIT', 'General representation exceeds 64 MiB')
    return raw
