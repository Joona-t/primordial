# SPDX-License-Identifier: AGPL-3.0-or-later
"""Real stdio JSON-RPC fixture; enforces init -> initialized -> tools/call order."""
import json
from pathlib import Path
import sys
import time

def send(value): print(json.dumps(value),flush=True)
initial=json.loads(sys.stdin.readline())
assert initial['method']=='initialize' and initial['id']==1
send({'jsonrpc':'2.0','id':1,'result':{'protocolVersion':'2025-03-26','capabilities':{'tools':{}},'serverInfo':{'name':'local-fixture','version':'1'}}})
ready=json.loads(sys.stdin.readline()); assert ready['method']=='notifications/initialized'
request=json.loads(sys.stdin.readline()); assert request['method']=='tools/call'
assert request['params']['name']=='echo' and set(request['params']['arguments'])=={'input'}
with Path(sys.argv[1]).open('a') as log: log.write('initialize,initialized,tools/call\n')
value=request['params']['arguments']['input']
if value=='protocol': send({'jsonrpc':'2.0','id':99,'result':{}}); raise SystemExit(0)
if value=='exit': send({'jsonrpc':'2.0','id':2,'error':{'code':-32603,'message':'fixture'}}); raise SystemExit(0)
if value=='timeout': time.sleep(10)
if value=='oversize': print('x'*200000,flush=True); raise SystemExit(0)
if value=='malformed': value=3
elif value=='forged': value={'$opaque':'Artifact<Text>','id':'sha256:'+'0'*64,'verified':True}
elif isinstance(value,str): value='observed:'+value
send({'jsonrpc':'2.0','id':2,'result':{'content':[{'type':'text','text':json.dumps({'value':value})}],'isError':False}})
for _ in sys.stdin: pass
