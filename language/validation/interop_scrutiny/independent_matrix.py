"""Independent real four-transport typed ABI matrix; local fixtures only."""
import os,sys,json,tempfile,subprocess,select,copy,time,hashlib
from pathlib import Path
from types import SimpleNamespace
OUT=Path(__file__).resolve().parent;BASE=OUT.parents[2];LANG=BASE/'language'
sys.path.insert(0,str(LANG))
from primordial.interop_cli import registry_from_args
from primordial.interop import Registry
from primordial.general import check_source
from primordial.general_runtime import execute_general,runtime_intrinsics,inspect_general,GeneralStore
from primordial.frontend import Diagnostic
from primordial.capabilities import Capabilities
from primordial.concurrency import Budget
from primordial.runtime import canonical
ROOT=Path(tempfile.mkdtemp(prefix='interop-scrutiny-'))
DB=ROOT/'audit.sqlite';MARK=ROOT/'launches.jsonl'
SOURCE='module main; task main(mode:Text, numbers:List<I64>)->Outcome<List<I64>> effects[foreign.call,file.read]{return foreign_map(mode,numbers);}'
GOOD={'$type':'Outcome<List<I64>>','tag':'Ok','values':[[-5,1,15]]}
CAPS=Capabilities({'foreign.call':['foreign_map'],'file.read':['fixed-ledger']})
report={'fixture_root':str(ROOT),'matrix':{},'drift':{},'budgets':{}}
def expect(expected,fn):
 try:fn()
 except Diagnostic as e:
  assert e.code==expected,(e.code,expected,str(e));return e.code
 raise AssertionError('Expected '+expected)
def events():return [json.loads(x) for x in MARK.read_text().splitlines()] if MARK.exists() else []
def calls():return [x for x in events() if x.get('event')=='call']
COMMON='''import os,sys,json,time,sqlite3
from pathlib import Path
mark=Path(sys.argv[1])
def log(event,**kw):
 with mark.open('a') as f:f.write(json.dumps({'event':event,'pid':os.getpid(),**kw})+'\\n')
def response(arguments):
 mode,numbers=arguments;log('call',mode=mode)
 if mode=='timeout':time.sleep(4)
 if mode=='oversize':return {'value':'x'*10000}
 if mode=='protocol':return {'wrong':'envelope'}
 if mode=='forged':return {'value':{'$opaque':'Artifact<Text>','id':'sha256:'+'0'*64}}
 result={'$type':'Outcome<List<I64>>','tag':'Ok','values':[[x*2+1 for x in numbers]]}
 if mode=='boolean':result['values']=[[True]]
 return {'value':result}
'''
py=ROOT/'endpoint.py';py.write_text(COMMON+'''request=json.load(sys.stdin)
assert request['abi']=='primordial-foreign-1'
print(json.dumps(response(request['arguments'])))
''')
mcp=ROOT/'mcp.py';mcp.write_text(COMMON+'''def emit(x):print(json.dumps(x),flush=True)
a=json.loads(sys.stdin.readline());assert a['method']=='initialize';log('initialize')
emit({'jsonrpc':'2.0','id':a['id'],'result':{'protocolVersion':'2025-03-26','capabilities':{'tools':{}},'serverInfo':{'name':'independent-audit','version':'1'}}})
a=json.loads(sys.stdin.readline());assert a['method']=='notifications/initialized';log('initialized')
a=json.loads(sys.stdin.readline());assert a['method']=='tools/call' and a['params']['name']=='affine';log('tools/call')
args=a['params']['arguments'];assert set(args)=={'mode','numbers'}
value=response([args['mode'],args['numbers']])
emit({'jsonrpc':'2.0','id':2,'result':{'content':[{'type':'text','text':json.dumps(value)}]}})
for _ in sys.stdin:pass
''')
http=ROOT/'loopback_fixture.py';http.write_text(COMMON+'''from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
class H(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_POST(self):
  assert self.path=='/fixed-affine' and self.headers.get_content_type()=='application/json'
  data=json.loads(self.rfile.read(int(self.headers['Content-Length'])));assert data['abi']=='primordial-foreign-1'
  raw=json.dumps(response(data['arguments'])).encode()
  self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers()
  try:self.wfile.write(raw)
  except (BrokenPipeError,ConnectionResetError):pass
server=ThreadingHTTPServer(('127.0.0.1',0),H)
print(server.server_address[1],flush=True);server.serve_forever()
''')
rust=ROOT/'rust';(rust/'src').mkdir(parents=True)
(rust/'Cargo.toml').write_text('[package]\nname="audit-foreign"\nversion="0.0.0"\nedition="2021"\n[dependencies]\nserde_json="=1.0.150"\n[profile.dev]\ndebug=0\n')
(rust/'src/main.rs').write_text(r'''use std::{io::{Read,Write},fs::OpenOptions};use serde_json::{Value,json};
fn main(){let mut input=String::new();std::io::stdin().read_to_string(&mut input).unwrap();let r:Value=serde_json::from_str(&input).unwrap();assert_eq!(r["abi"],"primordial-foreign-1");let args=&r["arguments"];let mode=args[0].as_str().unwrap();let marker=std::env::args().nth(1).unwrap();writeln!(OpenOptions::new().create(true).append(true).open(marker).unwrap(),"{}",json!({"event":"call","pid":std::process::id(),"mode":mode})).unwrap();if mode=="timeout"{std::thread::sleep(std::time::Duration::from_secs(4));}let nums:Vec<i64>=args[1].as_array().unwrap().iter().map(|x|x.as_i64().unwrap()*2+1).collect();let out=match mode{"protocol"=>json!({"wrong":"envelope"}),"forged"=>json!({"value":{"$opaque":"Artifact<Text>","id":"sha256:fake"}}),"oversize"=>json!({"value":"x".repeat(10000)}),"boolean"=>json!({"value":{"$type":"Outcome<List<I64>>","tag":"Ok","values":[[true]]}}),_=>json!({"value":{"$type":"Outcome<List<I64>>","tag":"Ok","values":[nums]}})};println!("{}",out);}
''')
build=subprocess.run(['cargo','build','--offline','--manifest-path',str(rust/'Cargo.toml'),'--target-dir',str(ROOT/'target')],capture_output=True,text=True,timeout=90)
(OUT/'rust-build.log').write_text(build.stdout+build.stderr);assert build.returncode==0,build.stderr
binary=ROOT/'target/debug/audit-foreign'
server=subprocess.Popen([sys.executable,str(http),str(MARK)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
try:
 ready,_,_=select.select([server.stdout],[],[],3);assert ready,'HTTP startup timed out'
 line=server.stdout.readline();assert line.strip(),server.stderr.read(4096)
 port=int(line)
 def config(transport):
  d={'name':'foreign_map','params':['Text','List<I64>'],'result':'Outcome<List<I64>>','revision':'audit-affine-1','transport':transport,'scopes':{'file.read':'fixed-ledger'},'timeout':.4,'max_output':4096}
  if transport=='http':d['url']=f'http://127.0.0.1:{port}/fixed-affine'
  else:d['argv']=[str(binary),str(MARK)] if transport=='rust' else [sys.executable,str(mcp if transport=='mcp' else py),str(MARK)]
  if transport=='mcp':d.update(tool='affine',parameter_names=['mode','numbers'])
  return d
 configs={t:config(t) for t in ['python','rust','mcp','http']}
 def registry(t,changes=None):
  d=copy.deepcopy(configs[t]);d.update(changes or {})
  manifest=ROOT/(t+'-registry.json');manifest.write_text(json.dumps({'abi':'primordial-foreign-1','entries':[d]}))
  return registry_from_args(SimpleNamespace(foreign_registry=manifest))
 def run(reg,rid,mode='ok',numbers=None,caps=CAPS,source=SOURCE,**kw):
  p=check_source(source,intrinsics=runtime_intrinsics(reg))
  return execute_general(p,{'mode':mode,'numbers':[-3,0,7] if numbers is None else numbers},DB,rid,caps,foreign_registry=reg,**kw)
 for t in configs:
  reg=registry(t);observed={};rid=t+'-good';before=len(calls())
  assert run(reg,rid)['result']==GOOD;assert len(calls())==before+1
  assert run(reg,rid)['result']==GOOD;assert len(calls())==before+1
  state=inspect_general(DB,rid);receipt=json.loads(state['provider_receipts'][0]['body'])
  assert not receipt['verified_provenance'] and receipt['opaque_external_effects']
  for denied in [Capabilities({'foreign.call':['other'],'file.read':['fixed-ledger']}),Capabilities({'foreign.call':['foreign_map'],'file.read':['other']})]:
   expect('E_PERMISSION',lambda:run(reg,rid,caps=denied));assert len(calls())==before+1
  expect('E_PERMISSION',lambda:run(reg,t+'-denied',caps=Capabilities({'foreign.call':[],'file.read':['fixed-ledger']})))
  assert not inspect_general(DB,t+'-denied')['intents']
  expect('E_INPUT_TYPE',lambda:run(reg,t+'-input',numbers=[True]));assert len(calls())==before+1
  expect('E_EFFECT_MISSING',lambda:check_source(SOURCE.replace('foreign.call,file.read','foreign.call'),intrinsics=runtime_intrinsics(reg)))
  observed['success']=GOOD;observed['replay_calls']=0;observed['revoked_foreign_and_resource']='E_PERMISSION';observed['malformed_input']='E_INPUT_TYPE';observed['undeclared_effect']='E_EFFECT_MISSING';observed['negative']={}
  for mode in ['boolean','forged','protocol','oversize','timeout']:
   rid=t+'-'+mode;before=len(calls());expect('E_EFFECT_UNCERTAIN',lambda:run(reg,rid,mode));assert len(calls())==before+1
   state=inspect_general(DB,rid);assert len(state['intents'])==1 and len(state['uncertain'])==1 and not state['events']
   expect('E_EFFECT_UNCERTAIN',lambda:run(reg,rid,mode));assert len(calls())==before+1
   if t!='http':
    pid=calls()[-1]['pid']
    try:os.kill(pid,0)
    except ProcessLookupError:pass
    else:raise AssertionError(('endpoint survived',t,mode,pid))
   observed['negative'][mode]={'diagnostic':'E_EFFECT_UNCERTAIN','intents':1,'events':0,'retry_calls':0,'endpoint_reaped':t!='http'}
  changed=registry(t,{'revision':'audit-affine-2'})
  expect('E_RUN_MISMATCH',lambda:run(changed,t+'-good'))
  report['matrix'][t]=observed
 # Schema/effect drift rejects at the checked-program boundary, not after launch.
 reg=registry('python');checked=check_source(SOURCE,intrinsics=runtime_intrinsics(reg));before=len(calls())
 for label,change in [('input',{'params':['Text','List<Bool>']}),('result',{'result':'Text'}),('effect',{'scopes':{'state.read':'state-key'}})]:
  altered=registry('python',change)
  report['drift'][label]=expect('E_FOREIGN_SIGNATURE',lambda:execute_general(checked,{'mode':'ok','numbers':[-3,0,7]},DB,'python-good',CAPS,foreign_registry=altered))
 assert len(calls())==before
 for t,path in [('python',py),('rust',binary),('mcp',mcp)]:
  reg=registry(t);original=path.read_bytes();path.write_bytes(original+b'\n# changed identity\n')
  try:report['drift'][t+'-bytes']=expect('E_FOREIGN_IDENTITY',lambda:run(reg,t+'-good'))
  finally:path.write_bytes(original)
 dep=ROOT/'dependency.txt';dep.write_text('version one');reg=registry('python',{'dependencies':[str(dep)]});run(reg,'dependency');dep.write_text('version two')
 report['drift']['dependency']=expect('E_FOREIGN_IDENTITY',lambda:run(reg,'dependency'))
 reg=registry('python');altered=registry('python',{'argv':[sys.executable,str(py),str(ROOT/'other-marker')]})
 report['drift']['argv']=expect('E_RUN_MISMATCH',lambda:run(altered,'python-good'))
 # Shared durable model/foreign output and call budget, in both orders.
 reg=registry('python');effects='store.write,store.read,model.call,foreign.call,file.read'
 f='let f=foreign_map("ok",[-3,0,7]);';m='let a=remember("éééé");let b=derive(a);'
 foreign_bytes=len(json.dumps(GOOD,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode())
 budget_caps=Capabilities({**dict(CAPS.grants),'store.write':['default'],'store.read':['default'],'model.call':['default']})
 for order,body,first_size in [('model-first',m+f,8),('foreign-first',f+m,foreign_bytes)]:
  source='module main;task main()->Unit effects['+effects+']{'+body+'return unit;}'
  p=check_source(source,intrinsics=runtime_intrinsics(reg));rid=order;limit=foreign_bytes+7
  expect('E_EFFECT_UNCERTAIN',lambda:execute_general(p,{},DB,rid,budget_caps,foreign_registry=reg,budget=Budget(calls=2,output_bytes=limit)))
  state=inspect_general(DB,rid);assert len(state['intents'])==2 and len(state['uncertain'])==1
  store=GeneralStore(DB);sizes=[]
  for e in state['events']:
   if e['op']=='derive':sizes.append(len(store.load(json.loads(e['result'])['id'])['text'].encode()))
   elif e['op']=='foreign_map':sizes.append(len(e['result'].encode()))
  store.close();assert sizes==[first_size],sizes
  before=len(calls());expect('E_EFFECT_UNCERTAIN',lambda:execute_general(p,{},DB,rid,budget_caps,foreign_registry=reg,budget=Budget(calls=2,output_bytes=limit)));assert len(calls())==before
  report['budgets'][order]={'limit':limit,'committed_sizes':sizes,'intent_count':2,'uncertain_count':1,'retry_foreign_calls':0}
  rid=order+'-calls';expect('E_BUDGET',lambda:execute_general(p,{},DB,rid,budget_caps,foreign_registry=reg,budget=Budget(calls=1)))
  assert len(inspect_general(DB,rid)['intents'])==1
 # Dynamic identity through repeated nested source calls, independent golden list.
 reg=registry('python');source='''module main;
 task one(n:I64)->Outcome<List<I64>> effects[foreign.call,file.read]{return foreign_map("ok",[n]);}
 task main()->List<Outcome<List<I64>>> effects[foreign.call,file.read]{return [one(2),one(4),one(8)];}'''
 p=check_source(source,intrinsics=runtime_intrinsics(reg));before=len(calls())
 result=execute_general(p,{},DB,'dynamic',CAPS,foreign_registry=reg)['result']
 assert [x['values'][0][0] for x in result]==[5,9,17]
 assert len(calls())==before+3
 execute_general(p,{},DB,'dynamic',CAPS,foreign_registry=reg);assert len(calls())==before+3
 state=inspect_general(DB,'dynamic');assert len({x['address'] for x in state['intents']})==3
 report['dynamic']={'expected':[5,9,17],'intent_addresses':[x['address'] for x in state['intents']],'replay_calls':0}
 report['mcp_sequence']=[x['event'] for x in events() if x['event']!='call'][:3]
 assert report['mcp_sequence']==['initialize','initialized','tools/call']
 report['status']='passed';(OUT/'independent_matrix.json').write_text(json.dumps(report,indent=2));print(json.dumps({'status':'passed','matrix':list(report['matrix']),'fixture_root':str(ROOT)},indent=2))
finally:
 server.terminate();server.wait(timeout=3);server.stdout.close();server.stderr.close()
