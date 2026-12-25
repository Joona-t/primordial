"""Replay exact historical L1 frames, replacing only temporary root URI strings."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
OLD = ROOT/'language/validation/editor_scrutiny_r1'
OUT = Path(__file__).resolve().parent


def decode(raw):
    messages = []
    while raw:
        header, raw = raw.split(b'\r\n\r\n', 1)
        count = int(dict(line.split(b': ', 1) for line in header.split(b'\r\n'))[b'Content-Length'])
        messages.append(json.loads(raw[:count]))
        raw = raw[count:]
    return messages


def frame(message):
    raw = json.dumps(message, ensure_ascii=False).encode()
    return f'Content-Length: {len(raw)}\r\n\r\n'.encode()+raw


checks = []
for mode in ['missing', 'directory']:
    messages = decode((OLD/f'admission-{mode}-input.bin').read_bytes())
    old_uri = next(m['params']['textDocument']['uri'] for m in messages if m['method']=='textDocument/didOpen')
    prefix = old_uri.rsplit('/', 1)[0]
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        def replace(value):
            if isinstance(value, str):
                return root.as_uri()+value[len(prefix):] if value.startswith(prefix) else value
            if isinstance(value, list):
                return [replace(item) for item in value]
            if isinstance(value, dict):
                return {key: replace(item) for key, item in value.items()}
            return value
        messages = replace(messages)
        source = next(m['params']['textDocument']['text'] for m in messages if m['method']=='textDocument/didOpen')
        (root/'main.prm').write_text(source)
        (root/'dep.prm').write_text('module dep; fn value()->I64{return 7;}')
        raw = b''.join(frame(message) for message in messages)
        child = subprocess.run([sys.executable, '-m', 'primordial', 'lsp', '--root', folder], input=raw, capture_output=True, env=dict(os.environ,PYTHONPATH=str(ROOT/'language')), timeout=15)
        replies = decode(child.stdout)
        (OUT/f'exact-admission-{mode}-input.bin').write_bytes(raw)
        (OUT/f'exact-admission-{mode}-output.bin').write_bytes(child.stdout)
        observed = {reply['id']:reply for reply in replies if 'id' in reply}
        assert child.returncode==0 and child.stderr==b''
        assert observed[2]['result']['contents']['value']=='I64'
        assert observed[3]['result']['contents']['value']=='I64'
        assert not any(reply['params']['diagnostics'] for reply in replies if reply.get('method')=='textDocument/publishDiagnostics')
        assert any(reply.get('method')=='window/logMessage' for reply in replies)
        checks.append({'mode':mode, 'exit':child.returncode, 'original_before_hover':observed[2]['result'], 'original_after_hover':observed[3]['result'], 'unrelated_diagnostics':[], 'rejected_admission':True})
(OUT/'exact-admission-results.json').write_text(json.dumps(checks,indent=2)+'\n')
print('Exact original admission sessions: 2 passed; only temporary URI roots replaced.')
