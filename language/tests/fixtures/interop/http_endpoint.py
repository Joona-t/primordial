# SPDX-License-Identifier: AGPL-3.0-or-later
"""Executable loopback-only HTTP fixture; no external endpoint or credentials."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import time
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_POST(self):
        with Path(sys.argv[1]).open('a') as log: log.write(self.path+'\n')
        request=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        assert request['abi']=='primordial-foreign-1'
        value=request['arguments'][0]
        code=200
        if value=='timeout': time.sleep(2)
        if value=='exit': code=500
        if value=='redirect':
            self.send_response(307); self.send_header('Location','/escaped'); self.end_headers(); return
        if value=='malformed': value=3
        elif value=='forged': value={'$opaque':'Artifact<Text>','id':'sha256:'+'0'*64,'verified':True}
        elif isinstance(value,str) and value not in {'protocol','oversize'}: value='observed:'+value
        body=b'not-json' if value=='protocol' else b'x'*200000 if value=='oversize' else json.dumps({'value':value}).encode()
        self.send_response(code); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(body))); self.end_headers()
        try: self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError): pass
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
print(server.server_address[1],flush=True)
server.serve_forever()
