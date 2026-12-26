# SPDX-License-Identifier: AGPL-3.0-or-later
"""Versioned diagnostic views; source coordinates count Unicode scalars."""
import json
import re

SCHEMA = 'primordial-diagnostic-1'


def scalar_offset(source, line, column):
    lines = source.split('\n')
    if line < 1 or line > len(lines) or column < 1:
        return None
    return sum(len(x) + 1 for x in lines[:line - 1]) + min(column - 1, len(lines[line - 1]))


def scalar_position(source, offset):
    offset = max(0, min(offset, len(source)))
    line = source.count('\n', 0, offset) + 1
    start = source.rfind('\n', 0, offset) + 1
    return {'line': line, 'column': offset - start + 1, 'offset': offset}


def token_end(source, offset):
    if offset >= len(source):
        return offset
    rest = source[offset:]
    if rest.startswith('"'):
        try:
            _, length = json.JSONDecoder().raw_decode(rest)
            return offset + length
        except ValueError:
            return offset + 1
    match = re.match(r'[A-Za-z_][A-Za-z_0-9]*|[0-9]+|->|=>|::|\.\.|==|!=|<=|>=|&&|\|\|', rest)
    return offset + (len(match.group()) if match else 1)


def diagnostic_dict(error, source=None, source_id=None):
    source = source if source is not None else getattr(error, 'source_text', None)
    source_id = source_id if source_id is not None else getattr(error, 'source_id', None)
    span = None
    if source is not None and error.line > 0 and error.column > 0:
        offset = scalar_offset(source, error.line, error.column)
        if offset is not None:
            span = {'start': scalar_position(source, offset),
                    'end': scalar_position(source, token_end(source, offset))}
    return {'schema': SCHEMA, 'code': error.code, 'message': error.message,
            'severity': 'error', 'line': error.line, 'column': error.column,
            'module': getattr(error, 'module', None) or None, 'source': source_id,
            'span': span}


def utf16_position(source, offset):
    pos = scalar_position(source, offset)
    start = offset - pos['column'] + 1
    return {'line': pos['line'] - 1,
            'character': len(source[start:offset].encode('utf-16-le')) // 2}


def utf16_offset(source, position):
    if not isinstance(position, dict):
        raise ValueError('Position must be an object')
    line, character = position.get('line'), position.get('character')
    if type(line) is not int or type(character) is not int or line < 0 or character < 0:
        raise ValueError('Position requires nonnegative integer line/character')
    lines = source.split('\n')
    if line >= len(lines):
        raise ValueError('Position line outside document')
    text = lines[line].removesuffix('\r')
    units = 0
    for index, char in enumerate(text):
        if units == character:
            return sum(len(x) + 1 for x in lines[:line]) + index
        units += 2 if ord(char) > 0xffff else 1
        if units > character:
            raise ValueError('Position splits a UTF-16 surrogate pair')
    if units != character:
        raise ValueError('Position character outside line')
    return sum(len(x) + 1 for x in lines[:line]) + len(text)


def lsp_diagnostic(error, source, source_id=None):
    data = diagnostic_dict(error, source, source_id)
    span = data['span']
    zero = {'line': 0, 'character': 0}
    location = ({'start': utf16_position(source, span['start']['offset']),
                 'end': utf16_position(source, span['end']['offset'])} if span else
                {'start': zero, 'end': zero})
    return {'range': location, 'severity': 1, 'code': error.code,
            'source': 'primordial', 'message': error.message, 'data': data}
