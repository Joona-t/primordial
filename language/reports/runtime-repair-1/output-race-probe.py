import sys,json,tempfile,threading
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'language'))
from primordial.general import check_source
from primordial.general_runtime import execute_general,runtime_intrinsics,inspect_general
from primordial.capabilities import Capabilities
from primordial.concurrency import Budget
from primordial.providers import OfflineProvider,ProviderResult
root=Path(tempfile.mkdtemp(prefix='runtime-scrutiny-race-'))
src='''module main; task main() -> I64 effects [store.read,store.write,model.call,task.spawn,task.join] {
 let a=remember("evidence");let x=spawn_derive(a);let y=spawn_derive(a);
 let rx=await_derive(x);let ry=await_derive(y);return 2;
}'''
p=check_source(src,intrinsics=runtime_intrinsics())
caps=Capabilities.unrestricted_names(['store.read','store.write','model.call','task.spawn','task.join'])
a_ready=threading.Event();a_go=threading.Event();b_first=threading.Event();b_go=threading.Event();seen=[];lock=threading.Lock()
class Adapter(OfflineProvider):
 identity='audit-local-fixture-v1'
 def __init__(self,label): self.label=label
 def derive(self,text,**kw):
  with lock: seen.append(self.label)
  if self.label=='B':
   b_first.set();assert b_go.wait(5)
  return ProviderResult(text)
def fault_a(phase,address):
 if phase=='after_commit' and not a_ready.is_set():
  a_ready.set();assert a_go.wait(5)
def fault_b(phase,address):
 if phase=='after_spawn' and not b_go.is_set():
  assert b_first.wait(5);assert b_go.wait(5)
results={}
def runner(label,fault):
 try:results[label]=execute_general(p,{},root/'store.sqlite','same',caps,adapter=Adapter(label),budget=Budget(calls=2,output_bytes=8),fault=fault)
 except Exception as e:results[label]={'error':getattr(e,'code',type(e).__name__),'detail':str(e)}
a=threading.Thread(target=runner,args=('A',fault_a));a.start();assert a_ready.wait(5)
b=threading.Thread(target=runner,args=('B',fault_b));b.start();assert b_first.wait(5)
a_go.set();a.join(5);b_go.set();b.join(5)
state=inspect_general(root/'store.sqlite','same')
from primordial.general_runtime import GeneralStore
store=GeneralStore(root/'store.sqlite')
outputs=[len(store.load(json.loads(e['result'])['id'])['text'].encode('utf-8')) for e in state['events'] if e['op']=='derive']
store.close()
print(json.dumps({'calls':seen,'committed_output_bytes':sum(outputs),'configured_output_limit':8,'outputs':outputs,'results':results},indent=2))
