"""Independent, synchronized two-process budget admission audit.

Uses source-level structured children and real local provider subprocesses. No
live service, credential inspection, product code injection, or store rewriting.
"""
import json,os,pathlib,subprocess,sys,tempfile,time,sqlite3,hashlib,traceback
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parents[2]
TMP=pathlib.Path(tempfile.mkdtemp(prefix='primordial-r2-process-budgets-'))
ENV={'PATH':os.environ['PATH'],'PYTHONPATH':str(ROOT/'language')}
source=TMP/'source.prm';source.write_text('''module budget;
task main() -> I64 effects [store.read,store.write,model.call,task.spawn,task.join] {
 let a=remember("shared evidence");let first=spawn_derive(a);let second=spawn_derive(a);
 let left=await_derive(first);let right=await_derive(second);return 2;
}''')
fixture=TMP/'provider_fixture.py';fixture.write_text('''import os,sys,json,time,pathlib
root=pathlib.Path(sys.argv[1]);label=sys.argv[2];prompt=sys.stdin.read()
record={'pid':os.getpid(),'parent':os.getppid(),'prompt':prompt,'label':label}
fd=os.open(root/'launches.jsonl',os.O_CREAT|os.O_WRONLY|os.O_APPEND,0o600);os.write(fd,(json.dumps(record)+'\\n').encode());os.close(fd)
(root/('provider-'+label+'.json')).write_text(json.dumps(record))
if label=='B':
 end=time.monotonic()+10
 while not (root/'release-B').exists():
  if time.monotonic()>end:raise RuntimeError('bounded B fixture gate expired')
  time.sleep(.01)
print(json.dumps({'result':'12345678','subtype':'success','session_id':'local-fixture-'+label}))
''')
host=TMP/'host.py';host.write_text('''import os,sys,json,pathlib,time
from primordial.general import load
from primordial.general_runtime import execute_general,runtime_intrinsics
from primordial.capabilities import Capabilities
from primordial.concurrency import Budget
from primordial.providers import LocalCLIProvider
from primordial.frontend import Diagnostic
root=pathlib.Path(sys.argv[1]);label=sys.argv[2];calls=int(sys.argv[3]);output=int(sys.argv[4]);source=sys.argv[5];fixture=sys.argv[6]
effects=['store.read','store.write','model.call','task.spawn','task.join'];seen=False;spawned=0
def wait(path):
 end=time.monotonic()+10
 while not path.exists():
  if time.monotonic()>end:raise RuntimeError('bounded host gate expired '+str(path))
  time.sleep(.01)
def fault(phase,address):
 global seen,spawned
 if label=='A' and phase=='after_commit' and not seen:
  seen=True;(root/'A-ready').write_text(str(os.getpid()));wait(root/'release-A')
 if label=='B' and phase=='after_spawn' and not seen:
  seen=True;wait(root/'provider-B.json');(root/'B-ready').write_text(str(os.getpid()));wait(root/'release-B')
 if label=='A' and phase=='after_spawn' and output==8:
  spawned+=1
  if spawned==2:
   (root/'A-second-ready').write_text(str(os.getpid()));wait(root/'release-A-await')
adapter=LocalCLIProvider([sys.executable,fixture,str(root),label],identity='independent-r2-local-fixture-v1',timeout=12,max_output=4096)
try:
 result=execute_general(load(source,intrinsics=runtime_intrinsics()),{},root/'store.db','same',Capabilities.unrestricted_names(effects),adapter=adapter,budget=Budget(calls=calls,output_bytes=output,seconds=20),fault=fault)
 print(json.dumps({'pid':os.getpid(),'result':result}))
except Diagnostic as e:print(json.dumps({'pid':os.getpid(),'error':e.as_dict()}));sys.exit(1)
''')
def wait_file(path):
 end=time.monotonic()+8
 while not path.exists():
  if time.monotonic()>end:raise AssertionError('fixture gate not reached: '+str(path))
  time.sleep(.01)
def db_state(path):
 with sqlite3.connect(path) as c:
  intents=c.execute('select address from g_intents').fetchall()
  events=c.execute("select address,result from g_events where op='derive'").fetchall()
  output=sum(len(json.loads(c.execute('select body from artifacts where id=?',(json.loads(r)['id'],)).fetchone()[0])['text'].encode()) for _,r in events)
  done={a for a,_ in events}
  return {'intents':len(intents),'committed_results':len(events),'committed_utf8_bytes':output,'pending':[a for a, in intents if a not in done]}
def run_case(name,calls,cap):
 case=TMP/name;case.mkdir();commands=[];processes=[]
 def launch(label):
  args=[sys.executable,str(host),str(case),label,str(calls),str(cap),str(source),str(fixture)];commands.append(args)
  p=subprocess.Popen(args,cwd=TMP,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);processes.append(p);return p
 try:
  a=launch('A');wait_file(case/'A-ready')
  b=launch('B');wait_file(case/'B-ready');wait_file(case/'provider-B.json')
  # Both hosts already initialized against zero prior intents before B launched.
  (case/'release-A').write_text('go')
  if name=='output':
   # Keep A from recording failed awaits. B must await its own actual provider
   # response/commit attempt, rather than returning a cached error and cancelling.
   wait_file(case/'A-second-ready');end=time.monotonic()+8
   while db_state(case/'store.db')['committed_results']!=1:
    if time.monotonic()>end:raise AssertionError('A output did not commit')
    time.sleep(.01)
   midway=db_state(case/'store.db');(case/'release-B').write_text('go');bo,be=b.communicate(timeout=12)
   (case/'release-A-await').write_text('go');ao,ae=a.communicate(timeout=12)
  else:
   ao,ae=a.communicate(timeout=12);midway=db_state(case/'store.db')
   (case/'release-B').write_text('go');bo,be=b.communicate(timeout=12)
  final=db_state(case/'store.db');providers=[json.loads(line) for line in (case/'launches.jsonl').read_text().splitlines()]
  replay=launch('REPLAY');ro,re=replay.communicate(timeout=12)
  after=db_state(case/'store.db');after_providers=[json.loads(line) for line in (case/'launches.jsonl').read_text().splitlines()]
  evidence={'case':name,'caps':{'calls':calls,'committed_output_bytes':cap,'provider_read_bytes':4096},'commands':commands,'host_pids':[a.pid,b.pid],
   'A':{'rc':a.returncode,'stdout':ao,'stderr':ae},'B':{'rc':b.returncode,'stdout':bo,'stderr':be},'midway':midway,'final':final,'providers':providers,
   'replay':{'rc':replay.returncode,'stdout':ro,'stderr':re},'after_replay':after,'provider_count_after_replay':len(after_providers)}
  (OUT/(name+'-observation.json')).write_text(json.dumps(evidence,indent=2))
  assert a.pid!=b.pid and a.returncode==b.returncode==replay.returncode==0,evidence
  assert all(json.loads(t)['result']['result']==2 for t in [ao,bo,ro]),evidence
  assert len(providers)==len(after_providers) and final==after,evidence
  for p in providers:
   try:os.kill(p['pid'],0)
   except ProcessLookupError:pass
   else:raise AssertionError('provider not reaped '+str(p))
  if name=='calls':
   assert final['intents']==1 and len(providers)==1 and final['committed_results']<=1,evidence
   assert len(final['pending'])==1-final['committed_results'],evidence
   assert midway['intents']==1 and midway['committed_results']==0,evidence
  else:
   assert len(providers)==2 and final['intents']==2 and final['committed_results']==1 and final['committed_utf8_bytes']==8 and len(final['pending'])==1,evidence
  return evidence
 finally:
  for p in processes:
   if p.poll() is None:p.kill();p.wait()
results=[]
for name,calls,cap in [('calls',1,64),('output',2,8)]:
 try:results.append({'name':name,'passed':True,'evidence':run_case(name,calls,cap)})
 except Exception as e:results.append({'name':name,'passed':False,'error':repr(e),'traceback':traceback.format_exc()})
(OUT/'process-budget-results.json').write_text(json.dumps({'tmp':str(TMP),'results':results},indent=2));print(json.dumps(results,indent=2))
