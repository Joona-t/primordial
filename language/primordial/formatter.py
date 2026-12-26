# SPDX-License-Identifier: AGPL-3.0-or-later
"""Checked, comment-preserving canonical layout for both source grammars.

The canonical layout is the one SPEC-v1, the README and the shipped programs are written
in (design/editor.md): two-space indentation; every block multi-line with `{` closing the
opening line and `}` on its own line (`} else {`); one match arm per line; record and union
declarations and record literals on one line with spaces inside the braces; generic
brackets tight (`List<I64>`, `Ok<I64>(1)`); calls and indexing tight; unary `-`/`!` tight;
binary operators, `->`, `=>`, `=` and `:`'s right side spaced; one blank line between
top-level declarations (comments attach to what follows them); no other blank lines.
Bracket roles come from the real parser, not from a heuristic over the token stream.
"""
from .frontend import Diagnostic, check as check_legacy
from .general import check_source, lex, load
from .general.parser import KEYWORDS, Parser
from .diagnostics import token_end

DECLARATIONS = {'record', 'union', 'fn', 'task'}
LINE_STARTERS = DECLARATIONS | {'let', 'return', 'import', 'module'}
BINARY = {'->', '=>', '=', '==', '!=', '<', '>', '<=', '>=', '&&', '||', '+', '-', '*', '/', '%'}


def check_text(source, path=None, root=None, overrides=None, registry=None):
    try:
        general = lex(source)[0].value == 'module'
        if not general:
            return check_legacy(source)
    except Diagnostic as exc:
        exc.source_text = source
        exc.source_id = str(path) if path else None
        raise
    from .general_runtime import runtime_intrinsics
    if path is None:
        return check_source(source, intrinsics=runtime_intrinsics(registry=registry) if registry is not None else runtime_intrinsics())
    sources = dict(overrides or {})
    from pathlib import Path
    sources[Path(path).resolve()] = source
    return load(path, root=root, intrinsics=runtime_intrinsics(registry=registry) if registry is not None else runtime_intrinsics(), source_overrides=sources)


def annotated_pieces(source):
    """Use the real lexer for tokens; retain otherwise discarded comment trivia. Yields (kind, text, offset)."""
    result = []
    cursor = 0
    for token in lex(source):
        gap = source[cursor:token.offset]
        for line in gap.split('\n'):
            if '#' in line:
                result.append(('comment', line[line.index('#'):].removesuffix('\r'), None))
        if token.kind == 'eof':
            break
        end = token_end(source, token.offset)
        result.append((token.kind, source[token.offset:end], token.offset))
        cursor = end
    return result


def pieces(source):
    return [(kind, text) for kind, text, _ in annotated_pieces(source)]


def layout_hints(source):
    """Bracket roles by offset from the general parser; a v0.1 workflow has only blocks."""
    if lex(source)[0].value != 'module':
        return {}
    parser = Parser(source)
    parser.parse()
    return dict(parser.layout)


def render(stream, hints):
    lines, stack = [], []
    state = {'current': '', 'depth': 0}
    previous = {'kind': None, 'text': None, 'generic': False, 'unary': False, 'close': None}

    def flush():
        # `rstrip`: the `,` branch appends its separating space before the next token is seen, so a comment
        # that follows a comma inside a bracket would otherwise end the line with a trailing space (P1 of
        # `validation/simplicity_revalidation_r2`); no other branch leaves one.
        if state['current']:
            lines.append('  ' * state['depth'] + state['current'].rstrip())
            state['current'] = ''

    def blank_before_top_level():
        if lines and lines[-1] != '' and not lines[-1].lstrip().startswith('#'):
            lines.append('')

    def operand_end():
        if previous['kind'] in {'integer', 'string'}:
            return True
        if previous['kind'] == 'identifier':
            return previous['text'] not in KEYWORDS or previous['text'] in {'true', 'false', 'unit'}
        return previous['text'] in {')', ']'} or (previous['text'] == '}' and previous['close'] == 'record')

    def callable_end():
        if previous['generic']:
            return previous['text'] == '>'
        return operand_end() and previous['kind'] not in {'integer', 'string'} and previous['text'] not in {'true', 'false', 'unit'}

    def tight_left(text):
        if not state['current'] or state['current'].endswith(' '):
            return True
        if previous['unary'] or previous['text'] in {'(', '[', '.', '::', '..'} or (previous['generic'] and previous['text'] == '<'):
            return True
        if previous['text'] == '{' and previous['close'] == 'open' and text == '}':
            return True
        return text in {')', ']', '.', '::', ':', ';', ','} or (text in {'<', '>', '>='} and hints_generic)

    def emit(text, tight):
        if not tight and state['current'] and not state['current'].endswith(' '):
            state['current'] += ' '
        state['current'] += text

    def remember(kind, text, generic=False, unary=False, close=None):
        previous.update(kind=kind, text=text, generic=generic, unary=unary, close=close)

    for kind, text, offset in stream:
        hints_generic = kind != 'string' and text in {'<', '>', '>='} and hints.get(offset) == 'generic'
        if kind == 'comment':
            flush()
            if state['depth'] == 0 and not stack:
                blank_before_top_level()
            lines.append('  ' * state['depth'] + text)
            remember(None, None)
            continue
        if kind == 'string':
            emit(text, tight_left(text))
            remember(kind, text)
            continue
        if text == '{':
            role = hints.get(offset, 'block')
            if role in {'decl', 'record'}:
                emit('{', False)
                stack.append(role)
                remember(kind, '{', close='open')
            else:
                emit('{', False)
                flush()
                state['depth'] += 1
                stack.append(role)
                remember(kind, '{')
            continue
        if text == '}':
            role = stack.pop()
            if role in {'decl', 'record'}:
                emit('}', previous['text'] == '{' and previous['close'] == 'open')
                remember(kind, '}', close=role)
                if role == 'decl':
                    flush()
            else:
                flush()
                state['depth'] -= 1
                state['current'] = '}'
                remember(kind, '}', close=role)
            continue
        if text == ';':
            state['current'] = state['current'].rstrip() + ';'
            flush()
            remember(kind, ';')
            continue
        if text == ',':
            state['current'] = state['current'].rstrip() + ','
            if stack and stack[-1] == 'match':
                flush()
            else:
                state['current'] += ' '
            remember(kind, ',')
            continue
        if previous['text'] == '}' and previous['close'] in {'block', 'match'} and text in LINE_STARTERS:
            flush()
        if kind == 'identifier' and text in DECLARATIONS and not stack:
            flush()
            blank_before_top_level()
        if text in {'(', '['}:
            # Tight after a callable or operand (call, index), after `spawn` for `spawn(scope)`, and wherever
            # `tight_left` already says so: after a unary operator (`-(x + 1)`, `!(b)`) or another opening bracket.
            emit(text, ((callable_end() or previous['text'] == 'spawn') if text == '(' else operand_end() or callable_end()) or tight_left(text))
            stack.append('paren')
            remember(kind, text)
            continue
        if text in {')', ']'}:
            stack.pop()
            emit(text, True)
            remember(kind, text)
            continue
        if hints_generic:
            if text == '<':
                stack.append('generic')
                emit('<', True)
                remember(kind, '<', generic=True)
            else:
                stack.pop()
                emit(text, True)
                remember(kind, text, generic=True)
                if text == '>=':
                    remember(kind, '=')
            continue
        if text in {'-', '!'} and (text == '!' or not operand_end()):
            emit(text, tight_left(text))
            remember(kind, text, unary=True)
            continue
        if text in {'.', '::', '..'}:
            emit(text, True)
            remember(kind, text)
            continue
        if text == ':':
            emit(':', True)
            remember(kind, ':')
            continue
        emit(text, tight_left(text))
        remember(kind, text)
    flush()
    return '\n'.join(lines) + '\n'


def format_source(source, path=None, root=None, overrides=None, registry=None):
    check_text(source, path, root, overrides, registry)
    stream = annotated_pieces(source)
    result = render(stream, layout_hints(source))
    # Check lexeme identity, not a heuristic AST equality, and check again through
    # the production checker. No expression/escape/comment rewriting is permitted.
    if pieces(result) != [(kind, text) for kind, text, _ in stream]:
        raise Diagnostic('E_FORMAT_INTERNAL', 'Formatter changed the token/comment stream')
    check_text(result, path, root, overrides, registry)
    return result
