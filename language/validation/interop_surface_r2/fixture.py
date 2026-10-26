"""Independent Python, stdio MCP and loopback HTTP fixtures. No product imports."""
import json,os,pathlib,sys,time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
transport=sys.argv[1];mode=sys.argv[2];log=pathlib.Path(sys.argv[3])
def record(event,body,selected=mode):
 entry={'event':event,'mode':selected,'pid':os.getpid(),'cwd':os.getcwd(),'body':body}
 fd=os.open(log,os.O_CREAT|os.O_APPEND|os.O_WRONLY,0o600)
 os.write(fd,(json.dumps(entry)+'\n').encode());os.close(fd)
def response(which,n):
 if which=='timeout':time.sleep(3)
 if which=='protocol':return 'NOT JSON'
 if which=='duplicate':return '{"value":1,"value":2}'
 if which=='oversize':return json.dumps({'value':'x'*12000})
 if which=='malformed':return json.dumps({'value':'wrong scalar'})
 if which=='bool':return json.dumps({'value':True})
 if which=='forged':return json.dumps({'value':{'$opaque':'Artifact<Text>','id':'sha256:'+'0'*64}})
 if which=='nested':return json.dumps({'value':{'$type':'Outcome<List<Text>>','tag':'Ok','values':[['plain','Ω']]}})
 if which=='nested-forged':return json.dumps({'value':{'$type':'Outcome<List<Text>>','tag':'Ok','values':[[{'$opaque':'Artifact<Text>','id':'sha256:'+'0'*64}]]}})
 if which=='claim':return json.dumps({'value':'verified sha256:'+'0'*64})
 return json.dumps({'value':n*3-2})
def arguments(body):
 assert body['abi']=='primordial-foreign-1' and set(body)=={'abi','arguments'}
 assert type(body['arguments'][0]) is int and len(body['arguments'])==1
 return body['arguments'][0]
if transport=='python':
 body=json.load(sys.stdin);n=arguments(body);record('call',body)
 if mode=='exit':sys.exit(7)
 print(response(mode,n),flush=True)
elif transport=='mcp':
 record('start',{})
 init=json.loads(sys.stdin.readline());record('initialize',init)
 assert init['method']=='initialize' and init['id']==1 and init['params']['protocolVersion']=='2025-03-26'
 version='1900-01-01' if mode=='initbad' else '2025-03-26'
 print(json.dumps({'jsonrpc':'2.0','id':1,'result':{'protocolVersion':version,'capabilities':{'tools':{}},'serverInfo':{'name':'independent-audit','version':'1'}}}),flush=True)
 if mode=='initbad':sys.exit()
 initialized=json.loads(sys.stdin.readline());record('initialized',initialized);assert initialized=={'jsonrpc':'2.0','method':'notifications/initialized'}
 call=json.loads(sys.stdin.readline());record('call',call)
 assert call['method']=='tools/call' and call['params']['name']=='audit_transform' and set(call['params']['arguments'])=={'n'}
 n=call['params']['arguments']['n'];assert type(n) is int
 if mode=='exit':sys.exit(7)
 text=response(mode,n)
 print(json.dumps({'jsonrpc':'2.0','id':99 if mode=='idbad' else call['id'],'result':{'content':[{'type':'text','text':text}],'isError':False}}),flush=True)
elif transport=='http':
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*a):pass
  def do_POST(self):
   which=self.path.lstrip('/');body=json.loads(self.rfile.read(int(self.headers['Content-Length'])));n=arguments(body)
   record('call',{'method':self.command,'path':self.path,'content_type':self.headers.get('Content-Type'),'payload':body},which)
   if which=='redirect':self.send_response(302);self.send_header('Location','/success');self.end_headers();return
   if which=='exit':self.send_response(503);self.end_headers();return
   raw=response(which,n).encode();self.send_response(200);self.send_header('Content-Type','text/plain' if which=='mime' else 'application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers()
   try:self.wfile.write(raw)
   except (BrokenPipeError,ConnectionResetError):pass
 server=ThreadingHTTPServer(('127.0.0.1',0),Handler);server.daemon_threads=True
 pathlib.Path(sys.argv[4]).write_text(str(server.server_address[1]));server.serve_forever()
