"""Independent actual CLI/process/protocol interoperability audit."""
import os,sys,json,pathlib,tempfile,subprocess,sqlite3,time,hashlib,shutil,traceback
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parents[2];TMP=pathlib.Path(tempfile.mkdtemp(prefix='primordial-interop-audit-'))
ENV={'PATH':os.environ['PATH'],'PYTHONPATH':str(ROOT/'language')};RESULTS=[];COMMANDS=[]
def save(name,text):
 p=TMP/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text);return p
fixture=TMP/'fixture.py';shutil.copy2(OUT/'fixture.py',fixture);rust=TMP/'fixture-rust'
def command(args,env=ENV,timeout=20):
 p=subprocess.run(list(map(str,args)),cwd=TMP,env=env,capture_output=True,text=True,timeout=timeout)
 COMMANDS.append({'args':list(map(str,args)),'rc':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
 try:body=json.loads(p.stdout)
 except ValueError:body={'raw':p.stdout}
 return p.returncode,body
def cli(*args):return command([sys.executable,'-m','primordial',*args,'--json'])
def ok(r):assert r[0]==0,r;return r[1]
def bad(r,code=None):
 assert r[0]==1 and 'diagnostic' in r[1],r
 if code:assert r[1]['diagnostic']['code']==code,(code,r)
 return r[1]
def table(db,sql,args=()):
 with sqlite3.connect(db) as c:return c.execute(sql,args).fetchall()
def snapshot(db):
 with sqlite3.connect(db) as c:return '\n'.join(c.iterdump())
def logrows(path):return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
def calls(log):return sum(x['event']=='call' for x in logrows(log))
def audit(name,transport,fn):
 try:details=fn();RESULTS.append({'name':name,'transport':transport,'passed':True,'details':details})
 except Exception as e:RESULTS.append({'name':name,'transport':transport,'passed':False,'error':repr(e),'traceback':traceback.format_exc()})
 (OUT/'results.json').write_text(json.dumps({'tmp':str(TMP),'results':RESULTS},indent=2));(OUT/'commands.json').write_text(json.dumps(COMMANDS,indent=2));print(name,transport,RESULTS[-1]['passed'],flush=True)
build=command(['rustc','--edition=2021','-D','warnings',str(OUT/'fixture.rs'),'-o',rust]);assert build[0]==0,build
http_log=TMP/'http.jsonl';portfile=TMP/'http-port';serverstderr=(OUT/'http-server-stderr.log').open('w')
server=subprocess.Popen([sys.executable,str(fixture),'http','server',str(http_log),str(portfile)],cwd=TMP,env=ENV,stdout=subprocess.DEVNULL,stderr=serverstderr)
end=time.monotonic()+5
while not portfile.exists():
 if server.poll() is not None or time.monotonic()>end:raise RuntimeError('HTTP loopback startup failed; see http-server-stderr.log')
 time.sleep(.01)
port=int(portfile.read_text())
source=save('main.prm','module abi; task main(x: I64) -> I64 effects [foreign.call] {return foreign_apply(x);}')
scoped=save('scoped.prm','module abi; task main(x: I64) -> I64 effects [foreign.call,state.read] {return foreign_apply(x);}')
caps=save('caps.json',json.dumps({'grants':{'foreign.call':['foreign_apply']}}))
def config(t,mode,tag,**changes):
 log=TMP/(tag+'.jsonl') if t!='http' else http_log
 c={'name':'foreign_apply','params':['I64'],'result':'I64','revision':'independent-v1','transport':t,'timeout':1,'max_output':1024}
 if t=='rust':c['argv']=[str(rust),mode,str(log)]
 elif t in ['python','mcp']:c['argv']=[sys.executable,str(fixture),t,mode,str(log)]
 else:c['url']='http://127.0.0.1:'+str(port)+'/'+mode
 if t=='mcp':c.update(tool='audit_transform',parameter_names=['n'])
 c.update(changes);return c,log
def registry(tag,c):return save(tag+'.registry.json',json.dumps({'abi':'primordial-foreign-1','entries':[c]}))
def run(src,db,reg,inputs=None,cap=caps,extra=(),rid='same'):
 return cli('run',src,'--store',db,'--run-id',rid,'--foreign-registry',reg,'--capabilities',cap,'--inputs',json.dumps({'x':21} if inputs is None else inputs),*extra)
def inspect(db):return ok(cli('runtime-inspect','--store',db,'--run-id','same'))
def matrix(t):
 evid=[]
 for mode in ['success','malformed','bool','forged','protocol','duplicate','timeout','oversize','exit']+(['initbad','idbad'] if t=='mcp' else [])+(['mime','redirect'] if t=='http' else []):
  tag=t+'-'+mode;c,log=config(t,mode,tag);reg=registry(tag,c);db=TMP/(tag+'.db');before=calls(log)
  first=run(source,db,reg)
  if mode=='success':assert ok(first)['result']==61,first
  else:bad(first,'E_EFFECT_UNCERTAIN')
  state=inspect(db);assert len(state['intents'])==1 and len(state['uncertain'])==(0 if mode=='success' else 1),state
  assert len(state['provider_receipts'])==int(mode=='success'),state
  if mode=='success':
   receipt=json.loads(state['provider_receipts'][0]['body']);assert receipt['verified_provenance'] is False and receipt['opaque_external_effects'] is True and receipt['kind']=='foreign-observation',receipt
  retry=run(source,db,reg)
  if mode=='success':assert ok(retry)['result']==61
  else:bad(retry,'E_EFFECT_UNCERTAIN')
  count=calls(log)-before;assert count==(0 if mode=='initbad' else 1),(t,mode,count)
  assert table(db,'select count(*) from artifacts')==[(0,)],'foreign response manufactured evidence'
  if t=='mcp':
   methods=[r['event'] for r in logrows(log)];expected=['start','initialize'] if mode=='initbad' else ['start','initialize','initialized','call'];assert methods==expected,(methods,expected)
  if t!='http':
   for r in logrows(log):
    try:os.kill(r['pid'],0)
    except ProcessLookupError:pass
    else:raise AssertionError('fixture process alive')
  evid.append({'mode':mode,'first':first,'calls':count,'uncertain':state['uncertain']})
 return evid
def authority(t):
 c,log=config(t,'success',t+'-authority');reg=registry(t+'-authority',c);db=TMP/(t+'-authority.db');before=calls(log)
 denied=save(t+'-deny.json',json.dumps({'grants':{'foreign.call':['other']}}))
 bad(run(source,db,reg,cap=denied),'E_PERMISSION');assert calls(log)==before and not inspect(db)['intents']
 wrong=run(source,TMP/(t+'-badinput.db'),reg,inputs={'x':True});bad(wrong);assert calls(log)==before
 undeclared=save(t+'-undeclared.prm','module denied; task main(x: I64) -> I64 effects [] {return foreign_apply(x);}')
 bad(run(undeclared,TMP/(t+'-undeclared.db'),reg));assert calls(log)==before
 assert ok(run(source,db,reg))['result']==61
 assert ok(run(source,TMP/(t+'-negative.db'),reg,inputs={'x':-4}))['result']==-14;before=calls(log);snap=snapshot(db)
 bad(run(source,db,reg,cap=denied),'E_PERMISSION');assert calls(log)==before and snapshot(db)==snap
 extra=dict(c,scopes={'state.read':'account-a'});reg2=registry(t+'-extra',extra);allowed=save(t+'-extra-ok.json',json.dumps({'grants':{'foreign.call':['foreign_apply'],'state.read':['account-a']}}));refused=save(t+'-extra-bad.json',json.dumps({'grants':{'foreign.call':['foreign_apply'],'state.read':['account-b']}}));db2=TMP/(t+'-extra.db')
 bad(run(scoped,db2,reg2,cap=refused),'E_PERMISSION');assert calls(log)==before
 assert ok(run(scoped,db2,reg2,cap=allowed))['result']==61;before=calls(log);bad(run(scoped,db2,reg2,cap=refused),'E_PERMISSION');assert calls(log)==before
 return {'negative_input':wrong,'grant_denial_replay_revocation_extra_scope':'reject before invocation','declared_effects':'checker rejects omitted effect','golden_negative':-14}
def drift(t):
 c,log=config(t,'success',t+'-drift');reg=registry(t+'-drift',c);db=TMP/(t+'-drift.db');ok(run(source,db,reg));before=calls(log);snap=snapshot(db);evid=[]
 for label,changes in [('revision',{'revision':'changed'}),('bound',{'max_output':1001}),('schema',{'result':'Bool'})]+([('url',{'url':c['url'].replace('/success','/different')})] if t=='http' else [('argv',{'argv':c['argv']+['changed-host-argument']})]):
  changed=dict(c,**changes);r=run(source,db,registry(t+'-drift-'+label,changed));bad(r);assert calls(log)==before and snapshot(db)==snap;evid.append({'change':label,'rejected':r})
 if t!='http':
  path=rust if t=='rust' else fixture;old=path.read_bytes();path.write_bytes(old+(b'\x00' if t=='rust' else b'\n# independently changed pinned code\n'))
  try:r=run(source,db,reg);bad(r,'E_RUN_MISMATCH');assert calls(log)==before and snapshot(db)==snap;evid.append({'change':'executable-or-script-bytes','rejected':r})
  finally:path.write_bytes(old)
 return evid
def schemas(t):
 out=[]
 for mode,typ in [('nested','Outcome<List<Text>>'),('nested-forged','Outcome<List<Text>>'),('claim','Text')]:
  c,log=config(t,mode,t+'-'+mode,result=typ);reg=registry(t+'-'+mode,c);src=save(t+'-'+mode+'.prm','module plain; task main(x: I64) -> '+typ+' effects [foreign.call] {return foreign_apply(x);}')
  db=TMP/(t+'-'+mode+'.db');r=run(src,db,reg)
  if mode=='nested':assert ok(r)['result']=={'$type':typ,'tag':'Ok','values':[['plain','Ω']]}
  elif mode=='claim':assert ok(r)['result']=='verified sha256:'+'0'*64
  else:bad(r,'E_EFFECT_UNCERTAIN')
  assert table(db,'select count(*) from artifacts')==[(0,)];out.append({'mode':mode,'result':r})
 c,log=config(t,'success',t+'-forbidden-schema',result='Outcome<Artifact<Text>>');before=calls(log)
 bad(run(source,TMP/(t+'-forbidden-schema.db'),registry(t+'-forbidden-schema',c)),'E_FOREIGN_CONFIG');assert calls(log)==before
 return out
crashsrc=save('crash.prm','module crash; task main(x: I64) -> I64 effects [store.write,foreign.call] {let a=remember("anchor");return foreign_apply(x);}')
crashcaps=save('crash-caps.json',json.dumps({'grants':{'foreign.call':['foreign_apply'],'store.write':['*']}}))
driver=save('crash_driver.py','''import sys,json,os
from primordial.interop import Registry
from primordial.general import load
from primordial.general_runtime import execute_general,runtime_intrinsics
from primordial.capabilities import Capabilities
from primordial.frontend import Diagnostic
c=json.load(open(sys.argv[1]));registry=Registry(json.load(open(c['registry']))['entries']);p=load(c['source'],intrinsics=runtime_intrinsics(registry))
def fault(phase,address):
 if phase==c['phase'] and ':'+str(c['offset'])+':' in address:os._exit(79)
try:print(json.dumps(execute_general(p,{'x':21},c['db'],'same',Capabilities({'foreign.call':['foreign_apply'],'store.write':['*']}),foreign_registry=registry,fault=fault)))
except Diagnostic as e:print(json.dumps({'diagnostic':e.as_dict()}));sys.exit(1)
''')
def crashes(t):
 records=[]
 for label,phase,op,initial,pending in [('before-intent','after_commit','remember',0,False),('after-intent','after_intent','foreign_apply',0,True),('after-response','after_response','foreign_apply',1,True),('before-commit','before_commit','foreign_apply',1,True),('after-commit','after_commit','foreign_apply',1,False)]:
  tag=t+'-crash-'+label;c,log=config(t,'success',tag);reg=registry(tag,c);db=TMP/(tag+'.db');before=calls(log)
  cfg=save(tag+'.json',json.dumps({'source':str(crashsrc),'registry':str(reg),'db':str(db),'phase':phase,'offset':crashsrc.read_text().index(op+'(')}));first=command([sys.executable,driver,cfg]);assert first[0]==79,first;assert calls(log)-before==initial
  state=inspect(db);assert len(state['uncertain'])==int(pending),state
  resumed=run(crashsrc,db,reg,cap=crashcaps)
  if pending:bad(resumed,'E_EFFECT_UNCERTAIN');assert calls(log)-before==initial
  else:assert ok(resumed)['result']==61;assert calls(log)-before==1
  records.append({'window':label,'exit':79,'initial_calls':initial,'resume':resumed,'calls':calls(log)-before})
 return records
def budgets(t):
 c,log=config(t,'success',t+'-budget');reg=registry(t+'-budget',c);out=[]
 effect='store.read,store.write,model.call,foreign.call';cap=save(t+'-budget-cap.json',json.dumps({'grants':{x:['*'] for x in effect.split(',')}}))
 for first in ['model','foreign']:
  model='let a=remember("abc");let b=derive(a);';foreign='let n=foreign_apply(x);'
  src=save(t+'-budget-'+first+'.prm','module shared; task main(x: I64) -> I64 effects ['+effect+'] {'+(model+foreign if first=='model' else foreign+model)+'return n;}')
  before=calls(log);db=TMP/(t+'-callcap-'+first+'.db');r=run(src,db,reg,cap=cap,extra=('--max-calls','1'));bad(r,'E_BUDGET');state=inspect(db);assert len(state['intents'])==1 and calls(log)-before==int(first=='foreign'),state
  out.append({'kind':'call','first':first,'response':r,'intents':1})
  before=calls(log);db=TMP/(t+'-outcap-'+first+'.db');r=run(src,db,reg,cap=cap,extra=('--max-output-bytes','4'));bad(r,'E_EFFECT_UNCERTAIN');state=inspect(db);assert len(state['intents'])==2 and len(state['uncertain'])==1 and calls(log)-before==1,state
  count=calls(log);bad(run(src,db,reg,cap=cap,extra=('--max-output-bytes','4')),'E_EFFECT_UNCERTAIN');assert calls(log)==count
  out.append({'kind':'retained-output','first':first,'response':r,'uncertain':state['uncertain']})
 return out
try:
 for t in ['python','rust','mcp','http']:
  for name,fn in [('matrix',matrix),('authority',authority),('drift',drift),('schemas',schemas),('crashes',crashes),('shared-model-foreign-budgets',budgets)]:audit(name,t,lambda t=t,fn=fn:fn(t))
finally:
 server.terminate();server.wait(timeout=5);serverstderr.close()
 (OUT/'manifest.json').write_text(json.dumps({'tmp':str(TMP),'python':sys.version,'rust_binary_sha256':hashlib.sha256(rust.read_bytes()).hexdigest(),'http_port':port,'http_server_pid':server.pid,'http_server_reaped':server.poll() is not None},indent=2))
print(json.dumps(RESULTS,indent=2))
