"""Checked, comment-preserving canonical whitespace for both source grammars."""
from .frontend import Diagnostic, check as check_legacy
from .general import check_source, lex, load
from .diagnostics import token_end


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


def pieces(source):
    """Use the real lexer for tokens; retain otherwise discarded comment trivia."""
    result = []
    cursor = 0
    for token in lex(source):
        gap = source[cursor:token.offset]
        for line in gap.split('\n'):
            if '#' in line:
                result.append(('comment', line[line.index('#'):].removesuffix('\r')))
        if token.kind == 'eof':
            break
        end = token_end(source, token.offset)
        result.append((token.kind, source[token.offset:end]))
        cursor = end
    return result


def format_source(source, path=None, root=None, overrides=None, registry=None):
    check_text(source, path, root, overrides, registry)
    stream = pieces(source)
    lines, current, depth = [], '', 0
    previous = ''

    def flush():
        nonlocal current
        if current:
            lines.append('    ' * depth + current)
            current = ''

    for kind, value in stream:
        if kind == 'comment':
            flush()
            lines.append('    ' * depth + value)
            previous = ''
        elif value == '{':
            current = current.rstrip() + (' ' if current else '') + '{'
            flush()
            depth += 1
            previous = '{'
        elif value == '}':
            flush()
            depth -= 1
            current = '}'
            previous = '}'
        elif value == ';':
            current = current.rstrip() + ';'
            flush()
            previous = ';'
        elif value == ',':
            current = current.rstrip() + ', '
            previous = ','
        else:
            if previous == '}' and value not in {')', ']', '.', '::', 'else'}:
                flush()
            tight = value in {')', ']', '.', '::', ':'} or previous in {'(', '[', '.', '::', '..'}
            if value in {'(', '['} and previous not in {'=', 'return', '=>', 'effects', 'match', 'if'}:
                tight = True
            if current and not current.endswith(' ') and not tight:
                current += ' '
            current += value
            previous = value
    flush()
    result = '\n'.join(lines) + '\n'
    # Check lexeme identity, not a heuristic AST equality, and check again through
    # the production checker. No expression/escape/comment rewriting is permitted.
    if pieces(result) != stream:
        raise Diagnostic('E_FORMAT_INTERNAL', 'Formatter changed the token/comment stream')
    check_text(result, path, root, overrides, registry)
    return result
