"""Independent actual-process checks for repaired durable admission, using typed source."""
import os,sys,json,tempfile,subprocess,time
from pathlib import Path
LANG=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LANG))
from primordial.general import check_source
from primordial.general_runtime import runtime_intrinsics,execute_general,inspect_general,GeneralStore
from primordial.capabilities import Capabilities
from primordial.concurrency import Budget
from primordial.providers import OfflineProvider,ProviderResult
ROOT=Path(tempfile.mkdtemp(prefix='scrutiny-r2-processes-'))
SRC='''module main; task main()->I64 effects[store.read,store.write,model.call,task.spawn,task.join]{
let a=remember("éééé");let first=spawn_derive(a);let second=spawn_derive(a);
let one=await_derive(first);let two=await_derive(second);return 2;}'''
WORKER=r'''
import os,sys,time,json
from pathlib import Path
from primordial.general import check_source
from primordial.general_runtime import *
from primordial.providers import OfflineProvider,ProviderResult
from primordial.capabilities import Capabilities
from primordial.concurrency import Budget
root=Path(sys.argv[1]);label=sys.argv[2];calls=int(sys.argv[3]);output=int(sys.argv[4])
def wait(name):
 stop=time.monotonic()+5
 while not (root/name).exists():
  if time.monotonic()>stop:raise RuntimeError('barrier timeout: '+name)
  time.sleep(.003)
class Fixture(OfflineProvider):
 identity='scrutiny-r2-process-fixture'
 def derive(self,text,**kw):
  fd=os.open(root/'launches.jsonl',os.O_WRONLY|os.O_APPEND|os.O_CREAT,0o600)
  os.write(fd,(json.dumps({'pid':os.getpid(),'label':label,'input_utf8_bytes':len(text.encode())})+'\n').encode());os.close(fd)
  if label=='B':(root/'b_started').touch();wait('release_b')
  return ProviderResult(text)
def fault(phase,address):
 if label=='A' and phase=='after_commit' and not (root/'a_ready').exists():
  (root/'a_ready').touch();wait('release_a')
 if label=='B' and phase=='after_spawn' and not (root/'release_b').exists():wait('b_started');wait('release_b')
try:
 result=execute_general(check_source((root/'main.prm').read_text(),intrinsics=runtime_intrinsics()),{},root/'store.sqlite','same',Capabilities.unrestricted_names(['store.read','store.write','model.call','task.spawn','task.join']),adapter=Fixture(),budget=Budget(calls=calls,output_bytes=output,seconds=10),fault=fault)
except Exception as e:result={'error':getattr(e,'code',type(e).__name__),'detail':str(e)}
print(json.dumps({'pid':os.getpid(),'result':result}))
'''
# WORKER is raw, so the emitted Python string must use a newline escape, not literal backslash-n.
WORKER=WORKER.replace("+'\\\\n'","+'\\n'")
env={'PATH':os.environ['PATH'],'PYTHONPATH':str(LANG)}
records=[]
def wait_marker(root,name):
 stop=time.monotonic()+5
 while not (root/name).exists():
  assert time.monotonic()<stop,'barrier timeout: '+name
  time.sleep(.003)
for label,calls,output in [('call-cap',1,64),('output-cap',2,8)]:
 root=ROOT/label;root.mkdir();(root/'main.prm').write_text(SRC);processes=[]
 try:
  a=subprocess.Popen([sys.executable,'-c',WORKER,str(root),'A',str(calls),str(output)],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);processes.append(a)
  wait_marker(root,'a_ready')
  b=subprocess.Popen([sys.executable,'-c',WORKER,str(root),'B',str(calls),str(output)],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);processes.append(b)
  wait_marker(root,'b_started');(root/'release_a').touch()
  aout,aerr=a.communicate(timeout=5);assert a.returncode==0 and not aerr,(aout,aerr)
  (root/'release_b').touch()
  bout,berr=b.communicate(timeout=5);assert b.returncode==0 and not berr,(bout,berr)
  ar,br=json.loads(aout),json.loads(bout);assert ar['pid']!=br['pid']
  state=inspect_general(root/'store.sqlite','same')
  launches=[json.loads(line) for line in (root/'launches.jsonl').read_text().splitlines()]
  store=GeneralStore(root/'store.sqlite')
  byte_sizes=[len(store.load(json.loads(e['result'])['id'])['text'].encode()) for e in state['events'] if e['op']=='derive'];store.close()
  assert len(launches)==calls and len(state['intents'])==calls,(launches,state)
  assert sum(byte_sizes)<=output and all(n==8 for n in byte_sizes),byte_sizes
  if calls==2:assert byte_sizes==[8],byte_sizes
  assert len(state['provider_uncertain'])==calls-len(byte_sizes),state['provider_uncertain']
  before=(root/'launches.jsonl').read_bytes()
  class NeverCalled(OfflineProvider):
   identity='scrutiny-r2-process-fixture'
   def __init__(self):self.calls=0
   def derive(self,text,**kw):self.calls+=1;return ProviderResult('RETRY IS A FAILURE')
  adapter=NeverCalled()
  replay=execute_general(check_source(SRC,intrinsics=runtime_intrinsics()),{},root/'store.sqlite','same',Capabilities.unrestricted_names(['store.read','store.write','model.call','task.spawn','task.join']),adapter=adapter,budget=Budget(calls=calls,output_bytes=output))
  assert adapter.calls==0 and before==(root/'launches.jsonl').read_bytes()
  after=inspect_general(root/'store.sqlite','same')
  assert after['intents']==state['intents'] and after['provider_uncertain']==state['provider_uncertain']
  records.append({'case':label,'configured_calls':calls,'configured_committed_output_bytes':output,'processes':[ar,br],'launches':launches,'durable_intents':len(state['intents']),'committed_output_sizes':byte_sizes,'uncertain_count':len(state['provider_uncertain']),'replay_calls':adapter.calls,'replay_status':replay['status'],'intents_and_uncertainty_preserved':True})
 finally:
  (root/'release_a').touch();(root/'release_b').touch()
  for p in processes:
   if p.poll() is None:p.kill()
   p.communicate(timeout=5)
print(json.dumps({'status':'passed','records':records,'fixture_root':str(ROOT)},indent=2))
