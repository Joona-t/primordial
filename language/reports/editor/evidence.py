"""Reproduce retained editor surface evidence; no providers or source execution effects."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'language/tests'))
sys.path.insert(0, str(ROOT/'language'))
from test_editor import SOURCE, ENV, frame, request, session
from primordial.formatter import format_source
from primordial.general import check_source, evaluate
from primordial.diagnostics import utf16_position

OUT = ROOT/'language/reports/editor'
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder)/'main.prm'
    path.write_text(SOURCE)
    uri = path.as_uri()
    changed = SOURCE.replace('twice(text_len(s))', 'twice("bad")')
    messages = [request('initialize', {'rootUri': Path(folder).as_uri()}, 1), request('initialized'),
                request('textDocument/didOpen', {'textDocument': {'uri': uri, 'version': 1, 'text': SOURCE}}),
                request('textDocument/hover', {'textDocument': {'uri': uri}, 'position': utf16_position(SOURCE, SOURCE.index('twice(text'))}, 2),
                request('textDocument/didChange', {'textDocument': {'uri': uri, 'version': 2}, 'contentChanges': [{'text': changed}]}),
                request('textDocument/didChange', {'textDocument': {'uri': uri, 'version': 3}, 'contentChanges': [{'text': SOURCE}]}),
                request('textDocument/didClose', {'textDocument': {'uri': uri}}),
                request('unsupported', {}, 3), request('shutdown', {}, 4), request('exit')]
    proc, replies = session(messages, folder)
    (OUT/'lsp-input.txt').write_bytes(b''.join(frame(x) for x in messages))
    (OUT/'lsp-output.txt').write_bytes(proc.stdout)
    (OUT/'lsp-replies.json').write_text(json.dumps(replies, indent=2)+'\n')
    results = {'lsp_exit': proc.returncode, 'lsp_stderr': proc.stderr.decode(), 'commands': []}
    for command in [
        ['fmt', str(path), '--json'], ['fmt', str(path), '--check', '--json'],
        ['fmt', str(path), '--write', '--json'], ['fmt', str(path), '--check', '--json'],
        ['check', str(path), '--json'], ['run', str(path), '--json']]:
        child = subprocess.run([sys.executable, '-m', 'primordial', *command], env=ENV, text=True, capture_output=True, timeout=20)
        results['commands'].append({'argv': command, 'exit': child.returncode, 'stdout': child.stdout, 'stderr': child.stderr})
    path.write_text(changed)
    child = subprocess.run([sys.executable, '-m', 'primordial', 'check', str(path), '--json'], env=ENV, text=True, capture_output=True, timeout=20)
    results['unicode_diagnostic'] = json.loads(child.stdout)
    expected = format_source(SOURCE)
    assert expected == format_source(expected)
    results['before_after_value'] = [evaluate(check_source(x)) for x in [SOURCE, expected]]
    assert results['before_after_value'] == [2, 2]
    assert proc.returncode == 0 and proc.stderr == b''
    assert [x['exit'] for x in results['commands']] == [0, 1, 0, 0, 0, 0]
    (OUT/'surface-results.json').write_text(json.dumps(results, indent=2)+'\n')
    print(json.dumps({'lsp_exit': proc.returncode, 'cli_cases': len(results['commands']), 'before_after_value': results['before_after_value']}))

# Insert a Unicode comment at every lexical boundary of a checked generic program.
from primordial.formatter import pieces
base = 'module main; record Pair<T>{first:T,second:T} fn identity<T>(x:T)->T{return x;} task main()->I64 effects[]{let x:Pair<I64>=Pair<I64>{first:1,second:2};return if x.first<x.second{return identity<I64>(x.second);}else{return 0;};}'
tokens = [value for kind, value in pieces(base) if kind != 'comment']
for index in range(len(tokens) + 1):
    source = ' '.join(tokens[:index]) + f' # boundary {index} 🌋\n' + ' '.join(tokens[index:])
    result = format_source(source)
    assert format_source(result) == result
    assert evaluate(check_source(result)) == 2
(OUT/'comment-boundary-corpus.json').write_text(json.dumps({'count': len(tokens) + 1, 'expected': 2, 'all_idempotent_and_semantics_preserved': True}, indent=2)+'\n')
